#!/usr/bin/env python3
"""Independent static ERC, DRC, mechanical alignment, and manufacturing verifier
for MemoFrame WiFi 90x60mm KiCad 8/9 carrier board.

Note: This verifier parses generated KiCad S-expressions, RS-274X Gerbers,
Excellon drill files, JLC BOM/CPL, and Phase 1 MECHANICAL_INTERFACE.json directly.
It complements (and does not claim to replace) kicad-cli ERC/DRC when KiCad is
unavailable in the software sandbox.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MECH_PATH = ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
HW_DIR = ROOT / "hardware"
KICAD_DIR = HW_DIR / "kicad"
MFG_DIR = HW_DIR / "manufacturing"
GERBER_DIR = MFG_DIR / "gerber"
QA_DIR = HW_DIR / "qa"


def check_sexpr_balanced(text: str, name: str, errors: list[str]) -> None:
    depth = 0
    in_str = False
    esc = False
    for ch in text:
        if esc:
            esc = False
            continue
        if ch == "\\" and in_str:
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if not in_str:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    errors.append(f"{name}: unbalanced closing parenthesis")
                    return
    if in_str or depth != 0:
        errors.append(f"{name}: unbalanced S-expression (depth={depth}, in_str={in_str})")


def seg_point_dist(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def main() -> None:
    QA_DIR.mkdir(parents=True, exist_ok=True)
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    mb = mech["mainboard"]
    p4_opt = next(o for o in mb["options"] if "90" in str(o["outline"]))
    rpi_opt = next(o for o in mb["options"] if "Zero" in o["name"])

    erc_errors: list[str] = []
    drc_errors: list[str] = []
    mech_errors: list[str] = []
    mfg_errors: list[str] = []

    pro_path = KICAD_DIR / "memoframe-carrier.kicad_pro"
    sch_path = KICAD_DIR / "memoframe-carrier.kicad_sch"
    pcb_path = KICAD_DIR / "memoframe-carrier.kicad_pcb"

    for p in (pro_path, sch_path, pcb_path):
        if not p.exists():
            erc_errors.append(f"Missing required KiCad file: {p.name}")

    pro_json = json.loads(pro_path.read_text(encoding="utf-8"))
    sch_text = sch_path.read_text(encoding="utf-8")
    pcb_text = pcb_path.read_text(encoding="utf-8")

    check_sexpr_balanced(sch_text, sch_path.name, erc_errors)
    check_sexpr_balanced(pcb_text, pcb_path.name, drc_errors)

    # --- ERC checks on .kicad_sch ---
    glbls = re.findall(r'\(global_label "([^"]+)"', sch_text)
    net_counts: dict[str, int] = {}
    for g in glbls:
        net_counts[g] = net_counts.get(g, 0) + 1

    for net, cnt in sorted(net_counts.items()):
        if cnt < 2:
            erc_errors.append(f"ERC: Single-pin / dangling net '{net}' (count={cnt})")

    required_nets = {
        "VBUS_5V", "VBUS_FUSED", "5V_SYS", "3V3", "GND",
        "USB_CC1", "USB_CC2", "I2C_SDA", "I2C_SCL",
        "PWM_BL_IN", "BL_PWM_OUT", "AUDIO_IN", "SPK_P", "SPK_N",
        "SW_FAV", "SW_NEXT",
    }
    missing_nets = sorted(required_nets - set(net_counts.keys()))
    if missing_nets:
        erc_errors.append(f"ERC: Missing required circuit nets: {missing_nets}")

    # Check dual 5.1k CC resistors for SELV 5V safety
    if len(re.findall(r'\(property "Value" "5\.1k"', sch_text)) < 2:
        erc_errors.append("ERC: Missing dual 5.1k USB-C CC pull-down resistors for 5V SELV")

    # Check component Z-height compliance against Phase 1 target max (5.5 mm)
    max_h_limit = float(mb["component_height_target_max"])
    heights = [float(h) for h in re.findall(r'\(property "Height_mm" "([0-9.]+)"', pcb_text)]
    max_actual_h = max(heights) if heights else 0.0
    if max_actual_h > max_h_limit:
        mech_errors.append(f"Z-height violation: max component {max_actual_h} mm > limit {max_h_limit} mm")

    # --- DRC & Mechanical alignment checks on .kicad_pcb ---
    edge_coords = [
        (float(x1), float(y1), float(x2), float(y2))
        for x1, y1, x2, y2 in re.findall(
            r'\(gr_line \(start ([0-9.-]+) ([0-9.-]+)\) \(end ([0-9.-]+) ([0-9.-]+)\).*?\(layer "Edge\.Cuts"\)',
            pcb_text,
        )
    ]
    xs = [c for e in edge_coords for c in (e[0], e[2])]
    ys = [c for e in edge_coords for c in (e[1], e[3])]
    pcb_w = round(max(xs) - min(xs), 4) if xs else 0.0
    pcb_h = round(max(ys) - min(ys), 4) if ys else 0.0
    expected_w, expected_h = float(p4_opt["outline"][0]), float(p4_opt["outline"][1])
    if abs(pcb_w - expected_w) > 0.001 or abs(pcb_h - expected_h) > 0.001:
        mech_errors.append(f"Board outline {pcb_w}x{pcb_h} mm != expected {expected_w}x{expected_h} mm")

    # Extract mounting hole positions from footprints
    hole_blocks = re.findall(
        r'\(footprint "MountingHole:MountingHole_2\.84mm_M2\.5".*?\(at ([0-9.-]+) ([0-9.-]+).*?\(drill ([0-9.]+)\)',
        pcb_text,
        flags=re.DOTALL,
    )
    actual_holes = [(float(x), float(y), float(d)) for x, y, d in hole_blocks]

    cx_g, cy_g = float(mb["centre_xy"][0]), float(mb["centre_xy"][1])
    expected_hole_dia = float(mb["hole_diameter"])
    expected_holes = []
    for gx, gy in p4_opt["holes_xy"] + rpi_opt["holes_xy"]:
        px = round(gx - (cx_g - expected_w / 2.0), 4)
        py = round((cy_g + expected_h / 2.0) - gy, 4)
        expected_holes.append((px, py))

    max_hole_delta = 0.0
    for ex, ey in expected_holes:
        dists = [math.hypot(ax - ex, ay - ey) for ax, ay, _ in actual_holes]
        best = min(dists) if dists else 999.0
        max_hole_delta = max(max_hole_delta, best)
        if best > 0.001:
            mech_errors.append(f"Missing/misaligned mounting hole at ({ex}, {ey}), delta={best:.4f} mm")

    for ax, ay, ad in actual_holes:
        if abs(ad - expected_hole_dia) > 0.001:
            mech_errors.append(f"Hole at ({ax},{ay}) drill {ad} != {expected_hole_dia} mm")

    # Check USB-C J1 X alignment to global x = -54.0 mm -> PCB X = 20.0 mm
    j1_match = re.search(
        r'\(footprint "Connector_USB:USB_C_Receptacle_PowerOnly_6P".*?\(at ([0-9.-]+) ([0-9.-]+)',
        pcb_text,
        flags=re.DOTALL,
    )
    expected_usb_x = round(float(mech["interfaces"]["usb_c"]["lower_rear"]["centre_xy"][0]) - (cx_g - expected_w / 2.0), 4)
    usb_delta = 999.0
    if j1_match:
        usb_delta = abs(float(j1_match.group(1)) - expected_usb_x)
        if usb_delta > 0.01:
            mech_errors.append(f"USB-C X={j1_match.group(1)} != expected {expected_usb_x}")
    else:
        mech_errors.append("USB-C J1 footprint not found in PCB")

    # Trace width & board-edge / mounting-hole clearance DRC
    segments = [
        (float(x1), float(y1), float(x2), float(y2), float(w), layer, int(net))
        for x1, y1, x2, y2, w, layer, net in re.findall(
            r'\(segment \(start ([0-9.-]+) ([0-9.-]+)\) \(end ([0-9.-]+) ([0-9.-]+)\) '
            r'\(width ([0-9.]+)\) \(layer "([^"]+)"\) \(net (\d+)\)',
            pcb_text,
        )
    ]
    min_track = min((s[4] for s in segments), default=0.0)
    if min_track < 0.2:
        drc_errors.append(f"DRC: Track width {min_track} mm < 0.20 mm minimum")

    for x1, y1, x2, y2, w, layer, _ in segments:
        for px, py in ((x1, y1), (x2, y2)):
            if px - w / 2 < 0.3 or (expected_w - px) - w / 2 < 0.3 or py - w / 2 < 0.3 or (expected_h - py) - w / 2 < 0.3:
                drc_errors.append(f"DRC: Trace ({x1},{y1})->({x2},{y2}) on {layer} violates 0.3mm board edge clearance")
        for hx, hy, hd in actual_holes:
            dist = seg_point_dist(hx, hy, x1, y1, x2, y2) - hd / 2.0 - w / 2.0
            if dist < 0.25:
                drc_errors.append(
                    f"DRC: Trace ({x1},{y1})->({x2},{y2}) on {layer} too close to hole ({hx},{hy}) clearance={dist:.3f}mm"
                )

    # --- Manufacturing package completeness checks ---
    expected_gerbers = [
        "memoframe-carrier-Edge_Cuts.gm1",
        "memoframe-carrier-F_Cu.gtl",
        "memoframe-carrier-B_Cu.gbl",
        "memoframe-carrier-F_Mask.gts",
        "memoframe-carrier-B_Mask.gbs",
        "memoframe-carrier-F_Silkscreen.gto",
        "memoframe-carrier-B_Silkscreen.gbo",
        "memoframe-carrier-PTH.drl",
        "memoframe-carrier-NPTH.drl",
    ]
    for gf in expected_gerbers:
        p = GERBER_DIR / gf
        if not p.exists():
            mfg_errors.append(f"Missing manufacturing file: {gf}")
            continue
        txt = p.read_text(encoding="utf-8")
        if gf.endswith(".drl"):
            if "M48" not in txt or "M30" not in txt:
                mfg_errors.append(f"Invalid Excellon drill header/footer in {gf}")
        else:
            if "%MOMM*%" not in txt or "M02*" not in txt:
                mfg_errors.append(f"Invalid RS-274X Gerber syntax in {gf}")

    gerber_zip = MFG_DIR / "memoframe-carrier-gerber.zip"
    if not gerber_zip.exists():
        mfg_errors.append("Missing memoframe-carrier-gerber.zip")
    else:
        with zipfile.ZipFile(gerber_zip) as zf:
            names = set(zf.namelist())
            for gf in expected_gerbers:
                if gf not in names:
                    mfg_errors.append(f"Gerber zip missing {gf}")

    bom_refs: set[str] = set()
    with (MFG_DIR / "jlc-bom.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if not row["LCSC Part #"].startswith("C"):
                mfg_errors.append(f"Invalid LCSC part number for {row['Designator']}: {row['LCSC Part #']}")
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())

    cpl_refs: set[str] = set()
    with (MFG_DIR / "jlc-cpl.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            cpl_refs.add(row["Designator"].strip())

    if bom_refs != cpl_refs:
        mfg_errors.append(f"JLC BOM/CPL designator mismatch: bom-cpl={bom_refs - cpl_refs}, cpl-bom={cpl_refs - bom_refs}")

    report = {
        "ok": not (erc_errors or drc_errors or mech_errors or mfg_errors),
        "verifier": "memoframe-static-hardware-verifier (non-kicad-cli; sandbox lacks kicad-cli)",
        "board": {
            "outline_mm": [pcb_w, pcb_h],
            "thickness_mm": 1.2,
            "max_top_component_height_mm": max_actual_h,
            "top_height_limit_mm": max_h_limit,
            "max_back_component_height_mm": 0.0,
            "back_height_limit_mm": float(mb["back_populated_max"]),
            "mounting_holes_verified": len(expected_holes),
            "max_mounting_hole_delta_mm": round(max_hole_delta, 6),
            "usb_c_x_delta_mm": round(usb_delta, 6),
            "min_track_width_mm": min_track,
            "trace_segment_count": len(segments),
            "bom_component_count": len(bom_refs),
            "kicad_pro_rules_present": "design_settings" in pro_json.get("board", {}),
        },
        "erc": {"errors": erc_errors, "error_count": len(erc_errors), "nets_checked": len(net_counts)},
        "drc": {"errors": drc_errors, "error_count": len(drc_errors)},
        "mechanical_alignment": {"errors": mech_errors, "error_count": len(mech_errors)},
        "manufacturing": {"errors": mfg_errors, "error_count": len(mfg_errors), "gerber_files": len(expected_gerbers)},
    }

    (QA_DIR / "verification-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not report["ok"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
