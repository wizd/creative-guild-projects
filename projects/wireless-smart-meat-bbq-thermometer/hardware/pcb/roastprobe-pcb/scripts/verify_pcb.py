#!/usr/bin/env python3
"""
RoastProbe BLE (#85) — Programmatic Mechanical Alignment, Static ERC, Static DRC,
and Manufacturing Package Verifier.

Verifies generated KiCad 8 files, Gerbers, Excellon drill, and JLCPCB BOM/CPL
directly against Phase 1 MECHANICAL_INTERFACE.json.
Note: Static programmatic verification complements — and does NOT claim to replace —
native `kicad-cli sch erc` / `kicad-cli pcb drc` execution on a machine with KiCad 8/9 installed.

License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
PCB_DIR = Path(__file__).resolve().parents[1]
MECH_JSON = REPO_ROOT / "MECHANICAL_INTERFACE.json"
SCH_PATH = PCB_DIR / "roastprobe-ble.kicad_sch"
PCB_PATH = PCB_DIR / "roastprobe-ble.kicad_pcb"
PRO_PATH = PCB_DIR / "roastprobe-ble.kicad_pro"
MFG_DIR = PCB_DIR / "manufacturing"
GERBER_DIR = MFG_DIR / "gerbers"
REPORT_PATH = PCB_DIR / "verification" / "pcb_check_report.json"

CX = 100.0
CY = 100.0


def parse_pcb_footprints(pcb_text: str) -> list[dict]:
    blocks = re.split(r"\n  \(footprint ", pcb_text)[1:]
    fps = []
    for blk in blocks:
        layer_m = re.search(r'\(layer "([^"]+)"\)', blk)
        at_m = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', blk)
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', blk)
        val_m = re.search(r'\(property "Value" "([^"]+)"', blk)
        lcsc_m = re.search(r'\(property "LCSC" "([^"]*)"', blk)
        cy_m = re.search(r'\(fp_rect \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\)', blk)
        attr_m = re.search(r'\(attr ([^)]+)\)', blk)
        pads = []
        for pm in re.finditer(
            r'\(pad "([^"]*)" (\w+) (\w+) \(at ([-\d.]+) ([-\d.]+)\) \(size ([-\d.]+) ([-\d.]+)\)(?: \(drill ([-\d.]+)\))?',
            blk,
        ):
            pads.append({
                "num": pm.group(1),
                "type": pm.group(2),
                "dx": float(pm.group(4)),
                "dy": float(pm.group(5)),
                "w": float(pm.group(6)),
                "h": float(pm.group(7)),
                "drill": float(pm.group(8)) if pm.group(8) else 0.0,
            })
        if not (layer_m and at_m and ref_m):
            continue
        x, y = float(at_m.group(1)), float(at_m.group(2))
        u, v = round(x - CX, 4), round(CY - y, 4)
        bw = (float(cy_m.group(3)) - float(cy_m.group(1))) if cy_m else 0.0
        bh = (float(cy_m.group(4)) - float(cy_m.group(2))) if cy_m else 0.0
        fps.append({
            "ref": ref_m.group(1),
            "value": val_m.group(1) if val_m else "",
            "lcsc": lcsc_m.group(1) if lcsc_m else "",
            "layer": layer_m.group(1),
            "u": u,
            "v": v,
            "rot": float(at_m.group(3)) if at_m.group(3) else 0.0,
            "bw": round(bw, 4),
            "bh": round(bh, 4),
            "dnp": bool(attr_m and "dnp" in attr_m.group(1)),
            "pads": pads,
        })
    return fps


def rect_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float], margin: float = 0.0) -> bool:
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    return not (ax1 + margin <= bx0 or bx1 + margin <= ax0 or ay1 + margin <= by0 or by1 + margin <= ay0)


def main() -> int:
    mech = json.loads(MECH_JSON.read_text(encoding="utf-8"))
    pcb_text = PCB_PATH.read_text(encoding="utf-8")
    sch_text = SCH_PATH.read_text(encoding="utf-8")
    pro_data = json.loads(PRO_PATH.read_text(encoding="utf-8"))

    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, dict] = {}

    fps = parse_pcb_footprints(pcb_text)
    fp_by_ref = {f["ref"]: f for f in fps}

    # --- 1. Board Outline vs MECHANICAL_INTERFACE.json ---
    ec_lines = re.findall(r'\(gr_line \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\).*?\(layer "Edge\.Cuts"\)', pcb_text)
    ec_arcs = re.findall(r'\(gr_arc \(start ([-\d.]+) ([-\d.]+)\) \(mid ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\).*?\(layer "Edge\.Cuts"\)', pcb_text)
    xs = [float(v) for seg in ec_lines for v in (seg[0], seg[2])] + [float(v) for arc in ec_arcs for v in (arc[0], arc[2], arc[4])]
    ys = [float(v) for seg in ec_lines for v in (seg[1], seg[3])] + [float(v) for arc in ec_arcs for v in (arc[1], arc[3], arc[5])]
    board_w = round(max(xs) - min(xs), 4)
    board_h = round(max(ys) - min(ys), 4)
    exp_w, exp_h, _ = mech["pcb"]["recommended_board_mm"]
    cav_w, cav_h = mech["pcb"]["cavity_mm"]
    if abs(board_w - exp_w) > 0.01 or abs(board_h - exp_h) > 0.01:
        errors.append(f"Board outline mismatch: got {board_w}x{board_h}, expected {exp_w}x{exp_h}")
    if len(ec_lines) != 4 or len(ec_arcs) != 4:
        errors.append(f"Edge.Cuts must be closed rounded rectangle (4 lines + 4 arcs), got {len(ec_lines)} lines, {len(ec_arcs)} arcs")
    checks["board_outline"] = {
        "actual_mm": [board_w, board_h],
        "expected_mm": [exp_w, exp_h],
        "cavity_mm": [cav_w, cav_h],
        "per_side_clearance_mm": [round((cav_w - board_w) / 2, 3), round((cav_h - board_h) / 2, 3)],
        "pass": abs(board_w - exp_w) <= 0.01 and abs(board_h - exp_h) <= 0.01,
    }

    # --- 2. 4x M2.5 Mounting Holes & 8.0mm Keepout ---
    exp_bosses = mech["pcb"]["boss_centers_uv"]
    exp_hole_d = float(mech["pcb"]["board_hole_diameter"])
    ko_r = float(mech["pcb"]["mount_keepout_diameter"]) / 2.0
    hole_errs = []
    for idx, (bu, bv) in enumerate(exp_bosses, start=1):
        h = fp_by_ref.get(f"H{idx}")
        if not h:
            hole_errs.append(f"Missing H{idx}")
            continue
        dist = math.hypot(h["u"] - bu, h["v"] - bv)
        drill = h["pads"][0]["drill"] if h["pads"] else 0.0
        if dist > 0.005:
            hole_errs.append(f"H{idx} offset {dist:.4f}mm")
        if abs(drill - exp_hole_d) > 0.01:
            hole_errs.append(f"H{idx} drill {drill} != {exp_hole_d}")
        for other in fps:
            if other["ref"].startswith("H"):
                continue
            # Check bounding box distance to mounting hole center
            cx = min(max(bu, other["u"] - other["bw"] / 2), other["u"] + other["bw"] / 2)
            cy = min(max(bv, other["v"] - other["bh"] / 2), other["v"] + other["bh"] / 2)
            d_comp = math.hypot(cx - bu, cy - bv)
            if d_comp < ko_r:
                hole_errs.append(f"{other['ref']} intrudes H{idx} 8mm keepout (dist={d_comp:.2f}mm)")
    errors.extend(hole_errs)
    checks["mounting_holes"] = {"count": len(exp_bosses), "hole_mm": exp_hole_d, "keepout_mm": ko_r * 2, "errors": hole_errs, "pass": not hole_errs}

    # --- 3. Buttons, Probe Jacks, USB-C Alignment ---
    align_errs = []
    sw_map = {item["function"]: item["center_uv"] for item in mech["buttons"]["items"]}
    for ref, fn in [("SW1", "target_minus"), ("SW2", "target_plus"), ("SW3", "meat_preset")]:
        f = fp_by_ref.get(ref)
        eu, ev = sw_map[fn]
        if not f or math.hypot(f["u"] - eu, f["v"] - ev) > 0.005 or f["layer"] != "F.Cu":
            align_errs.append(f"{ref} ({fn}) misaligned vs ({eu}, {ev})")
    for ref, idx in [("J2", 0), ("J3", 1)]:
        f = fp_by_ref.get(ref)
        eu = mech["probe_ports"]["centers_uvd"][idx][0]
        ev = mech["probe_ports"]["socket_center_vd"][0]
        if not f or math.hypot(f["u"] - eu, f["v"] - ev) > 0.005:
            align_errs.append(f"{ref} misaligned vs ({eu}, {ev})")
    j1 = fp_by_ref.get("J1")
    gb0, gb1 = mech["usb_c"]["board_gauge_bounds"]
    if not j1:
        align_errs.append("Missing USB-C J1")
    else:
        if not (gb0[0] <= j1["u"] - j1["bw"] / 2 and j1["u"] + j1["bw"] / 2 <= gb1[0] + 0.1 and gb0[1] <= j1["v"] - j1["bh"] / 2 and j1["v"] + j1["bh"] / 2 <= gb1[1]):
            align_errs.append(f"J1 USB-C bounds exceed Phase 1 board_gauge_bounds {gb0}..{gb1}")
    errors.extend(align_errs)
    checks["mechanical_alignment"] = {"errors": align_errs, "pass": not align_errs}

    # --- 4. B.Cu Underside Keepout Zone (Stand Stop Bridge) ---
    ko = mech["pcb"]["underside_keepout"]
    ko_rect = (float(ko["u"][0]), float(ko["v"][0]), float(ko["u"][1]), float(ko["v"][1]))
    ko_errs = []
    for f in fps:
        if f["layer"] == "B.Cu":
            frect = (f["u"] - f["bw"] / 2, f["v"] - f["bh"] / 2, f["u"] + f["bw"] / 2, f["v"] + f["bh"] / 2)
            if rect_overlap(frect, ko_rect, margin=0.25):
                ko_errs.append(f"B.Cu component {f['ref']} overlaps underside stand bridge keepout")
    for vm in re.finditer(r'\(via \(at ([-\d.]+) ([-\d.]+)\)', pcb_text):
        vu, vv = float(vm.group(1)) - CX, CY - float(vm.group(2))
        if ko_rect[0] - 0.5 <= vu <= ko_rect[2] + 0.5 and ko_rect[1] - 0.5 <= vv <= ko_rect[3] + 0.5:
            ko_errs.append(f"Via at ({vu:.2f},{vv:.2f}) intrudes B.Cu underside keepout")
    errors.extend(ko_errs)
    checks["underside_keepout"] = {"zone_uv": ko_rect, "errors": ko_errs, "pass": not ko_errs}

    # --- 4b. Tall Component Clearance vs 2.13" OLED Module Envelope (d=15..20 -> 1.4mm under-display clearance) ---
    disp_cu, disp_cv = mech["display"]["center_uv"]
    disp_mw, disp_mh, _ = mech["display"]["module_gauge_mm"]
    oled_rect = (disp_cu - disp_mw / 2, disp_cv - disp_mh / 2, disp_cu + disp_mw / 2, disp_cv + disp_mh / 2)
    tall_refs = {"U1", "U3", "U4", "BZ1", "J5", "SW1", "SW2", "SW3", "J1", "J2", "J3"}
    oled_errs = []
    for f in fps:
        if f["layer"] == "F.Cu" and f["ref"] in tall_refs:
            frect = (f["u"] - f["bw"] / 2, f["v"] - f["bh"] / 2, f["u"] + f["bw"] / 2, f["v"] + f["bh"] / 2)
            if rect_overlap(frect, oled_rect, margin=0.0):
                oled_errs.append(f"Tall F.Cu component {f['ref']} (>1.4mm) intrudes 2.13\" OLED module envelope {oled_rect}")
    errors.extend(oled_errs)
    checks["oled_height_clearance"] = {"module_envelope_uv": oled_rect, "errors": oled_errs, "pass": not oled_errs}

    # --- 5. Courtyard Overlap & Board Boundary DRC ---
    drc_errs = []
    half_w, half_h = exp_w / 2.0, exp_h / 2.0
    edge_connectors = {"J1", "J2", "J3"}
    non_mech = [f for f in fps if not f["ref"].startswith("H")]
    for f in non_mech:
        if f["ref"] in edge_connectors:
            # Edge-mount connectors may overhang their mating edge up to 0.35mm; verify all solder pads stay strictly inside board
            for p in f["pads"]:
                rad = math.radians(-f["rot"])
                rdx = p["dx"] * math.cos(rad) - p["dy"] * math.sin(rad)
                rdy = p["dx"] * math.sin(rad) + p["dy"] * math.cos(rad)
                pu, pv = f["u"] + rdx, f["v"] - rdy
                if abs(pu) > half_w - 0.25 or abs(pv) > half_h - 0.25:
                    drc_errs.append(f"Edge connector {f['ref']} pad {p['num']} too close to board edge ({pu:.2f}, {pv:.2f})")
            continue
        if f["u"] - f["bw"] / 2 < -half_w + 0.2 or f["u"] + f["bw"] / 2 > half_w - 0.2:
            drc_errs.append(f"{f['ref']} exceeds board X bounds")
        if f["v"] - f["bh"] / 2 < -half_h + 0.2 or f["v"] + f["bh"] / 2 > half_h - 0.2:
            drc_errs.append(f"{f['ref']} exceeds board Y bounds")
    for i in range(len(non_mech)):
        for j in range(i + 1, len(non_mech)):
            a, b = non_mech[i], non_mech[j]
            if a["layer"] != b["layer"]:
                continue
            ra = (a["u"] - a["bw"] / 2, a["v"] - a["bh"] / 2, a["u"] + a["bw"] / 2, a["v"] + a["bh"] / 2)
            rb = (b["u"] - b["bw"] / 2, b["v"] - b["bh"] / 2, b["u"] + b["bw"] / 2, b["v"] + b["bh"] / 2)
            if rect_overlap(ra, rb, margin=0.0):
                drc_errs.append(f"Courtyard overlap on {a['layer']}: {a['ref']} <-> {b['ref']}")
    # Track width check
    min_w = float(pro_data["board"]["design_settings"]["rules"]["min_track_width"])
    seg_widths = [float(w) for w in re.findall(r'\(segment .*?\(width ([-\d.]+)\)', pcb_text)]
    if not seg_widths or min(seg_widths) < min_w:
        drc_errs.append(f"Track width violation: min={min(seg_widths) if seg_widths else 0} < {min_w}")
    errors.extend(drc_errs)
    checks["static_drc"] = {
        "component_count": len(non_mech),
        "segment_count": len(seg_widths),
        "min_track_width_mm": min(seg_widths) if seg_widths else 0.0,
        "errors": drc_errs,
        "pass": not drc_errs,
    }

    # --- 6. Static ERC (Schematic net connectivity & PCB/BOM sync) ---
    erc_errs = []
    sch_labels = re.findall(r'\(global_label "([^"]+)"', sch_text)
    net_counts: dict[str, int] = {}
    for lbl in sch_labels:
        net_counts[lbl] = net_counts.get(lbl, 0) + 1
    for net, cnt in sorted(net_counts.items()):
        if cnt < 2:
            erc_errs.append(f"Single-pin floating net in schematic: {net}")
    for req_rail in ("GND", "VBUS_RAW", "VBUS_5V", "VSYS", "VCC_3V3", "VREF_2V5"):
        if net_counts.get(req_rail, 0) < 2:
            erc_errs.append(f"Power rail {req_rail} under-connected ({net_counts.get(req_rail, 0)} pins)")
    # Verify BOM & CPL files
    bom_rows = list(csv.DictReader((MFG_DIR / "bom_jlcpcb.csv").open(encoding="utf-8")))
    cpl_rows = list(csv.DictReader((MFG_DIR / "cpl_jlcpcb.csv").open(encoding="utf-8")))
    bom_refs = {r.strip() for row in bom_rows for r in row["Designator"].split(",") if r.strip()}
    pcb_non_mech_refs = {f["ref"] for f in non_mech}
    if bom_refs != pcb_non_mech_refs:
        erc_errs.append(f"BOM/PCB ref mismatch: diff={bom_refs ^ pcb_non_mech_refs}")
    for row in bom_rows:
        if not re.match(r"^C\d+$", row["LCSC Part #"]):
            erc_errs.append(f"Invalid LCSC Part # on {row['Designator']}: {row['LCSC Part #']}")
    errors.extend(erc_errs)
    checks["static_erc"] = {
        "unique_nets": len(net_counts),
        "bom_line_items": len(bom_rows),
        "cpl_populated_parts": len(cpl_rows),
        "errors": erc_errs,
        "pass": not erc_errs,
    }

    # --- 7. Gerber & Excellon Drill Syntax Check ---
    mfg_errs = []
    req_gerbers = [
        "roastprobe-ble-F_Cu.gtl",
        "roastprobe-ble-B_Cu.gbl",
        "roastprobe-ble-F_Mask.gts",
        "roastprobe-ble-B_Mask.gbs",
        "roastprobe-ble-F_Silkscreen.gto",
        "roastprobe-ble-B_Silkscreen.gbo",
        "roastprobe-ble-Edge_Cuts.gm1",
    ]
    for fn in req_gerbers:
        p = GERBER_DIR / fn
        if not p.exists():
            mfg_errs.append(f"Missing Gerber {fn}")
            continue
        txt = p.read_text(encoding="utf-8")
        if "%FSLAX46Y46*%" not in txt or "%MOMM*%" not in txt or "M02*" not in txt:
            mfg_errs.append(f"Invalid RS-274X framing in {fn}")
    drl_p = GERBER_DIR / "roastprobe-ble-drill.drl"
    if not drl_p.exists():
        mfg_errs.append("Missing Excellon drill file")
    else:
        dtxt = drl_p.read_text(encoding="utf-8")
        if "M48" not in dtxt or "METRIC" not in dtxt or "T2C2.9000" not in dtxt or "M30" not in dtxt:
            mfg_errs.append("Invalid Excellon drill framing or missing 2.9mm M2.5 tool")
    errors.extend(mfg_errs)
    checks["gerber_and_drill"] = {"gerber_files": len(req_gerbers), "drill_present": drl_p.exists(), "errors": mfg_errs, "pass": not mfg_errs}

    report = {
        "project": mech["project"],
        "verification_engine": "static_programmatic_python_verifier_v1",
        "kicad_cli_executed": False,
        "kicad_cli_note": "kicad-cli is not installed in the opus-dev sandbox; run `kicad-cli sch erc` and `kicad-cli pcb drc` locally on KiCad 8/9 before fab ordering.",
        "summary": {
            "passed": len(errors) == 0,
            "error_count": len(errors),
            "warning_count": len(warnings),
        },
        "checks": checks,
        "errors": errors,
        "warnings": warnings,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report["summary"], indent=2))
    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1
    print("ALL PROGRAMMATIC PCB ALIGNMENT, STATIC ERC, STATIC DRC, AND GERBER CHECKS PASSED (0 ERRORS).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
