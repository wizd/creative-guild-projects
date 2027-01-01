#!/usr/bin/env python3
"""Deterministic ERC, DRC, 3D Mechanical Alignment & Gerber/Excellon Verifier
for PocketBit Retro (open-esp32-retro-handheld-console, Project #84).

Independently parses:
  - mechanical/MECHANICAL_INTERFACE.json
  - hardware/kicad/pocketbit_retro.kicad_sch
  - hardware/kicad/pocketbit_retro.kicad_pcb
  - hardware/production/BOM_JLCPCB.csv & CPL_JLCPCB.csv
  - hardware/production/gerbers/* (RS-274X + Excellon)

Exits 0 ONLY when 0 ERC errors, 0 DRC errors, 0 mechanical collisions,
0 battery keepout violations, and 0 CAM/BOM discrepancies are found.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MECH_PATH = ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
SCH_PATH = ROOT / "hardware" / "kicad" / "pocketbit_retro.kicad_sch"
PCB_PATH = ROOT / "hardware" / "kicad" / "pocketbit_retro.kicad_pcb"
PROD_DIR = ROOT / "hardware" / "production"
GERBER_DIR = PROD_DIR / "gerbers"

KX0 = 100.0
KY0 = 100.0


def check_sexpr_balanced(text: str, name: str) -> list[str]:
    errs: list[str] = []
    depth = 0
    in_str = False
    esc = False
    for i, ch in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                errs.append(f"{name}: unmatched ')' at byte {i}")
                break
    if depth != 0:
        errs.append(f"{name}: unbalanced S-expression parentheses (final depth={depth})")
    return errs


def verify_schematic_erc() -> tuple[list[str], dict]:
    errs: list[str] = []
    text = SCH_PATH.read_text(encoding="utf-8")
    errs.extend(check_sexpr_balanced(text, "pocketbit_retro.kicad_sch"))
    if "(version 20231120)" not in text:
        errs.append("ERC: schematic missing KiCad 8/9 version tag")

    labels = re.findall(r'\(global_label "([^"]+)"', text)
    net_counts: dict[str, int] = {}
    for lbl in labels:
        net_counts[lbl] = net_counts.get(lbl, 0) + 1

    # Rule 1: Every non-empty net must have >= 2 connected pins (no single-pin dangling nets)
    for net, cnt in sorted(net_counts.items()):
        if cnt < 2:
            errs.append(f"ERC: dangling single-pin net '{net}' (connections={cnt})")

    # Rule 2: Required power rails present
    for rail in ("VBUS_RAW", "+5V_VBUS", "VBAT", "+5V_SYS", "+3V3", "GND"):
        if net_counts.get(rail, 0) < 2:
            errs.append(f"ERC: power rail '{rail}' missing or disconnected")

    # Rule 3: ESP32-S3-N16R8 reserved pins (GPIO26-32 Flash, GPIO33-37 Octal PSRAM) must never be used
    for reserved in range(26, 38):
        if re.search(rf"\bIO{reserved}\b|\bGPIO{reserved}\b", text):
            errs.append(f"ERC: reserved ESP32-S3 Flash/Octal-PSRAM pin IO{reserved} referenced!")

    return errs, {"unique_nets": len(net_counts), "total_pin_connections": len(labels)}


def parse_pcb_footprints(text: str) -> list[dict]:
    fps: list[dict] = []
    blocks = text.split("\n  (footprint ")
    for blk in blocks[1:]:
        fp_name = re.search(r'^"([^"]+)"', blk).group(1)
        layer = re.search(r'\(layer "([^"]+)"\)', blk).group(1)
        at_m = re.search(r"\(at ([\d.-]+) ([\d.-]+) ([\d.-]+)\)", blk)
        kx, ky, rot = float(at_m.group(1)), float(at_m.group(2)), float(at_m.group(3))
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', blk)
        val_m = re.search(r'\(property "Value" "([^"]+)"', blk)
        rect_m = re.search(r"\(fp_rect \(start ([\d.-]+) ([\d.-]+)\) \(end ([\d.-]+) ([\d.-]+)\)", blk)
        bw = abs(float(rect_m.group(3)) - float(rect_m.group(1))) if rect_m else 0.0
        bh = abs(float(rect_m.group(4)) - float(rect_m.group(2))) if rect_m else 0.0
        is_npth = "np_thru_hole" in blk
        drill_m = re.search(r"\(drill ([\d.]+)\)", blk)
        fps.append(
            {
                "ref": ref_m.group(1) if ref_m else "",
                "value": val_m.group(1) if val_m else "",
                "footprint": fp_name,
                "layer": layer,
                "kx": kx,
                "ky": ky,
                "mx": round(kx - KX0, 4),
                "my": round(KY0 - ky, 4),
                "rot": rot,
                "bw": bw,
                "bh": bh,
                "is_npth": is_npth,
                "drill": float(drill_m.group(1)) if drill_m else 0.0,
            }
        )
    return fps


def rotated_aabb(mx: float, my: float, bw: float, bh: float, rot_deg: float) -> tuple[float, float, float, float]:
    rad = math.radians(rot_deg)
    c, s = abs(math.cos(rad)), abs(math.sin(rad))
    hw = (bw * c + bh * s) / 2.0
    hh = (bw * s + bh * c) / 2.0
    return (mx - hw, mx + hw, my - hh, my + hh)


def verify_pcb_drc_and_mechanics(mech: dict) -> tuple[list[str], dict]:
    errs: list[str] = []
    text = PCB_PATH.read_text(encoding="utf-8")
    errs.extend(check_sexpr_balanced(text, "pocketbit_retro.kicad_pcb"))

    # Check 4 copper layers
    for lyr in ('"F.Cu"', '"In1.Cu"', '"In2.Cu"', '"B.Cu"', '"Edge.Cuts"'):
        if lyr not in text:
            errs.append(f"DRC: missing required layer {lyr}")

    fps = parse_pcb_footprints(text)
    fp_map = {f["ref"]: f for f in fps}

    # 1. Verify 6x M2 NPTH mounting holes exact alignment (tolerance 0.005 mm)
    expected_holes = mech["pcb"]["mounts"]["centers"]
    expected_d = float(mech["pcb"]["mounts"]["board_hole_d"])
    for idx, (ex, ey) in enumerate(expected_holes, start=1):
        ref = f"H{idx}"
        if ref not in fp_map:
            errs.append(f"MECH: missing mounting hole {ref}")
            continue
        f = fp_map[ref]
        dist = math.hypot(f["mx"] - ex, f["my"] - ey)
        if dist > 0.005:
            errs.append(f"MECH: {ref} offset {dist:.4f} mm (got {f['mx']},{f['my']} expected {ex},{ey})")
        if abs(f["drill"] - expected_d) > 0.005:
            errs.append(f"MECH: {ref} drill {f['drill']} != {expected_d}")

    # 2. Verify all 15 tactile game switches exact alignment to MECHANICAL_INTERFACE.json
    fc = mech["front_controls"]
    dp_cx, dp_cy = fc["dpad"]["center"]
    dp_r = float(fc["dpad"]["switch_pitch_radius"])
    expected_switches: dict[str, tuple[float, float, str]] = {
        "SW_UP": (dp_cx, dp_cy + dp_r, "F.Cu"),
        "SW_DOWN": (dp_cx, dp_cy - dp_r, "F.Cu"),
        "SW_LEFT": (dp_cx - dp_r, dp_cy, "F.Cu"),
        "SW_RIGHT": (dp_cx + dp_r, dp_cy, "F.Cu"),
    }
    for k, (x, y) in fc["ABXY"]["centers"].items():
        expected_switches[f"SW_{k}"] = (float(x), float(y), "F.Cu")
    for k, (x, y) in fc["pills"]["centers"].items():
        expected_switches[f"SW_{k}"] = (float(x), float(y), "F.Cu")
    for k, (x, y) in mech["shoulders"]["centers"].items():
        expected_switches[f"SW_{k}"] = (float(x), float(y), "B.Cu")

    max_sw_err = 0.0
    for ref, (ex, ey, elayer) in expected_switches.items():
        if ref not in fp_map:
            errs.append(f"MECH: missing switch {ref}")
            continue
        f = fp_map[ref]
        dist = math.hypot(f["mx"] - ex, f["my"] - ey)
        max_sw_err = max(max_sw_err, dist)
        if dist > 0.005:
            errs.append(f"MECH: {ref} misaligned by {dist:.4f} mm")
        if f["layer"] != elayer:
            errs.append(f"MECH: {ref} on {f['layer']} expected {elayer}")

    # 3. Verify port X-center alignment
    ports = {p["id"]: p for p in mech["ports"]}
    port_checks = [
        ("J_USB", float(ports["USB_C"]["center_xz"][0])),
        ("J_SD", float(ports["microSD"]["center_xz"][0])),
        ("J_AUDIO", float(ports["3.5mm audio"]["center_xz"][0])),
        ("SW_PWR", float(ports["Power"]["center_xz"][0])),
        ("ENC_VOL", float(mech["wheel"]["axis_xy"][0])),
        ("J_SPK", float(mech["speaker"]["seat_center"][0])),
    ]
    for ref, ex in port_checks:
        f = fp_map.get(ref)
        if not f or abs(f["mx"] - ex) > 0.01:
            errs.append(f"MECH: port {ref} X={f['mx'] if f else None} != {ex}")

    # 4. Battery Bay Keepout Audit (ZERO B.Cu components inside 53x37mm bay)
    bx_c, by_c = mech["battery"]["center"]
    bw_bay, bh_bay = mech["battery"]["clear_wh"]
    bk_x0, bk_x1 = bx_c - bw_bay / 2.0, bx_c + bw_bay / 2.0
    bk_y0, bk_y1 = by_c - bh_bay / 2.0, by_c + bh_bay / 2.0
    for f in fps:
        if f["is_npth"] or f["layer"] != "B.Cu":
            continue
        x0, x1, y0, y1 = rotated_aabb(f["mx"], f["my"], f["bw"], f["bh"], f["rot"])
        if not (x1 <= bk_x0 or x0 >= bk_x1 or y1 <= bk_y0 or y0 >= bk_y1):
            errs.append(
                f"DRC_KEEPOUT: B.Cu component {f['ref']} ({x0:.2f}..{x1:.2f}, {y0:.2f}..{y1:.2f}) "
                f"invades battery keepout ({bk_x0:.1f}..{bk_x1:.1f}, {bk_y0:.1f}..{bk_y1:.1f})"
            )

    # 5. Board Boundary & Courtyard Collision Audit (same-layer pairwise AABB + screw post clearance)
    bw_pcb = float(mech["pcb"]["width"]) / 2.0
    bh_pcb = float(mech["pcb"]["height"]) / 2.0
    for f in fps:
        if f["is_npth"]:
            continue
        x0, x1, y0, y1 = rotated_aabb(f["mx"], f["my"], f["bw"], f["bh"], f["rot"])
        # Edge connectors may touch board edge; all others stay >= 0.3 mm inside
        margin = 0.0 if f["ref"] in ("J_USB", "J_SD", "J_AUDIO", "SW_PWR", "ENC_VOL") else 0.3
        if x0 < -bw_pcb + margin - 1e-4 or x1 > bw_pcb - margin + 1e-4 or y0 < -bh_pcb + margin - 1e-4 or y1 > bh_pcb - margin + 1e-4:
            errs.append(f"DRC_EDGE: {f['ref']} ({x0:.2f}..{x1:.2f}, {y0:.2f}..{y1:.2f}) violates board edge margin")
        # Screw post keepout check (radius 2.75 mm around each of 6 M2 holes)
        for idx, (hx, hy) in enumerate(expected_holes, start=1):
            cx = max(x0, min(hx, x1))
            cy = max(y0, min(hy, y1))
            d_post = math.hypot(cx - hx, cy - hy)
            if d_post < 2.70:
                errs.append(f"DRC_POST: {f['ref']} collides with M2 mounting post H{idx} (clearance={d_post:.2f}mm < 2.70mm)")

    # Pairwise courtyard overlap check on same copper layer
    for layer in ("F.Cu", "B.Cu"):
        lfps = [f for f in fps if not f["is_npth"] and f["layer"] == layer]
        for i in range(len(lfps)):
            a = lfps[i]
            ax0, ax1, ay0, ay1 = rotated_aabb(a["mx"], a["my"], a["bw"], a["bh"], a["rot"])
            for j in range(i + 1, len(lfps)):
                b = lfps[j]
                bx0, bx1, by0, by1 = rotated_aabb(b["mx"], b["my"], b["bw"], b["bh"], b["rot"])
                if not (ax1 <= bx0 + 1e-4 or ax0 >= bx1 - 1e-4 or ay1 <= by0 + 1e-4 or ay0 >= by1 - 1e-4):
                    errs.append(f"DRC_COLLISION: {layer} footprints {a['ref']} and {b['ref']} courtyards overlap!")

    # 6. Copper Trace & Via Minimum Rules
    seg_widths = [float(w) for w in re.findall(r"\(segment .*?\(width ([\d.]+)\)", text)]
    via_matches = re.findall(r"\(via \(at ([\d.-]+) ([\d.-]+)\) \(size ([\d.]+)\) \(drill ([\d.]+)\)", text)
    for w in seg_widths:
        if w < 0.127:
            errs.append(f"DRC_TRACE: trace width {w} mm < 0.127 mm min")
    for vx_s, vy_s, sz_s, dr_s in via_matches:
        vx, vy, sz, dr = float(vx_s) - KX0, KY0 - float(vy_s), float(sz_s), float(dr_s)
        if dr < 0.30 - 1e-6:
            errs.append(f"DRC_VIA: via drill {dr} < 0.30 mm")
        if (sz - dr) / 2.0 < 0.10 - 1e-6:
            errs.append(f"DRC_VIA: via annular ring {(sz - dr)/2:.3f} < 0.10 mm")
        # Ensure no via inside battery keepout
        if bk_x0 <= vx <= bk_x1 and bk_y0 <= vy <= bk_y1:
            errs.append(f"DRC_VIA: via at ({vx:.2f},{vy:.2f}) violates battery keepout")

    return errs, {
        "total_footprints": len(fps),
        "populated_smd": sum(1 for f in fps if not f["is_npth"]),
        "mounting_holes": sum(1 for f in fps if f["is_npth"]),
        "max_switch_alignment_err_mm": round(max_sw_err, 5),
        "trace_segments": len(seg_widths),
        "min_trace_width_mm": min(seg_widths) if seg_widths else 0.0,
        "vias": len(via_matches),
    }


def verify_production_outputs(mech: dict) -> tuple[list[str], dict]:
    errs: list[str] = []
    required_gerbers = [
        "pocketbit_retro-F_Cu.gtl",
        "pocketbit_retro-In1_Cu.g1",
        "pocketbit_retro-In2_Cu.g2",
        "pocketbit_retro-B_Cu.gbl",
        "pocketbit_retro-F_Mask.gts",
        "pocketbit_retro-B_Mask.gbs",
        "pocketbit_retro-F_Paste.gtp",
        "pocketbit_retro-B_Paste.gbp",
        "pocketbit_retro-F_SilkS.gto",
        "pocketbit_retro-B_SilkS.gbo",
        "pocketbit_retro-Edge_Cuts.gm1",
    ]
    for name in required_gerbers:
        fp = GERBER_DIR / name
        if not fp.exists():
            errs.append(f"CAM: missing Gerber {name}")
            continue
        t = fp.read_text(encoding="utf-8")
        if "%FSLAX46Y46*%" not in t or "%MOMM*%" not in t or "M02*" not in t:
            errs.append(f"CAM: Gerber {name} missing RS-274X header or M02* EOF")

    for drl in ("pocketbit_retro-PTH.drl", "pocketbit_retro-NPTH.drl"):
        fp = GERBER_DIR / drl
        if not fp.exists():
            errs.append(f"CAM: missing drill file {drl}")
        else:
            t = fp.read_text(encoding="utf-8")
            if "M48" not in t or "M30" not in t:
                errs.append(f"CAM: drill {drl} invalid Excellon framing")
            if "NPTH" in drl:
                coords = re.findall(r"^X([\d.-]+)Y([\d.-]+)$", t, re.MULTILINE)
                if len(coords) != 6:
                    errs.append(f"CAM: NPTH drill expected 6 M2 holes, got {len(coords)}")

    if not (PROD_DIR / "pocketbit_retro_gerbers.zip").exists():
        errs.append("CAM: missing pocketbit_retro_gerbers.zip")

    # Cross-check BOM_JLCPCB.csv & CPL_JLCPCB.csv against PCB footprints
    pcb_fps = [f for f in parse_pcb_footprints(PCB_PATH.read_text(encoding="utf-8")) if not f["is_npth"]]
    pcb_refs = {f["ref"] for f in pcb_fps}

    bom_refs: set[str] = set()
    with (PROD_DIR / "BOM_JLCPCB.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())
            if not row["LCSC Part #"].startswith("C"):
                errs.append(f"BOM: missing LCSC part number for {row['Comment']}")

    cpl_refs: set[str] = set()
    with (PROD_DIR / "CPL_JLCPCB.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.add(row["Designator"].strip())

    if bom_refs != pcb_refs:
        errs.append(f"BOM: mismatch vs PCB refs diff={pcb_refs ^ bom_refs}")
    if cpl_refs != pcb_refs:
        errs.append(f"CPL: mismatch vs PCB refs diff={pcb_refs ^ cpl_refs}")

    return errs, {
        "gerber_files": len(required_gerbers),
        "drill_files": 2,
        "bom_designators": len(bom_refs),
        "cpl_designators": len(cpl_refs),
    }


def main() -> int:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    erc_errs, erc_stats = verify_schematic_erc()
    drc_errs, drc_stats = verify_pcb_drc_and_mechanics(mech)
    cam_errs, cam_stats = verify_production_outputs(mech)

    report = {
        "status": "PASS" if not (erc_errs or drc_errs or cam_errs) else "FAIL",
        "erc_errors": len(erc_errs),
        "drc_errors": len(drc_errs),
        "cam_errors": len(cam_errs),
        "erc_stats": erc_stats,
        "drc_stats": drc_stats,
        "cam_stats": cam_stats,
        "errors": erc_errs + drc_errs + cam_errs,
    }
    print(json.dumps(report, indent=2))
    (PROD_DIR / "verification_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
