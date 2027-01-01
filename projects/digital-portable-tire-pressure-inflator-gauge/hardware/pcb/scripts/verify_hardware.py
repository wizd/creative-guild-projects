#!/usr/bin/env python3
"""Automated Hardware Engineering Verifier for AirGauge Tire Phase 2.

Performs real geometric, mechanical, electrical (ERC-like), layout (DRC-like),
and manufacturing (Gerber/Excellon/JLCPCB BOM & CPL) cross-checks against:
  - mechanical/MECHANICAL_INTERFACE.json
  - mechanical/pcb_layout.dxf
  - hardware/airgauge_pcb/airgauge_tire.kicad_sch
  - hardware/airgauge_pcb/airgauge_tire.kicad_pcb
  - hardware/airgauge_pcb/manufacturing/*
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
MECH_JSON = ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
PCB_DIR = ROOT / "hardware" / "airgauge_pcb"
MFG_DIR = PCB_DIR / "manufacturing"
GERBER_DIR = MFG_DIR / "gerbers"

BOARD_W = 52.0
BOARD_H = 78.0


def parse_pcb_footprints(pcb_text: str) -> list[dict]:
    fps: list[dict] = []
    # Split top-level (footprint ...) blocks
    blocks = re.split(r"\n  \(footprint ", pcb_text)[1:]
    for blk in blocks:
        layer_m = re.search(r'\(layer "([^"]+)"\)', blk)
        at_m = re.search(r"\(at ([\d.-]+) ([\d.-]+)(?: [\d.-]+)?\)", blk)
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', blk)
        val_m = re.search(r'\(property "Value" "([^"]+)"', blk)
        lcsc_m = re.search(r'\(property "LCSC" "([^"]*)"', blk)
        crtyd_m = re.search(r'\(fp_rect \(start ([\d.-]+) ([\d.-]+)\) \(end ([\d.-]+) ([\d.-]+)\)[^\n]*\(layer "[FB]\.CrtYd"\)', blk)
        if not (layer_m and at_m and ref_m):
            continue
        kx, ky = float(at_m.group(1)), float(at_m.group(2))
        x_dxf, y_dxf = round(kx, 3), round(BOARD_H - ky, 3)
        bw = bh = 0.0
        if crtyd_m:
            bw = abs(float(crtyd_m.group(3)) - float(crtyd_m.group(1)))
            bh = abs(float(crtyd_m.group(4)) - float(crtyd_m.group(2)))
        pads = re.findall(r'\(pad "([^"]*)" (smd|np_thru_hole|thru_hole) \w+ \(at ([\d.-]+) ([\d.-]+)\) \(size ([\d.-]+) ([\d.-]+)\)(?: \(drill ([\d.-]+)\))?', blk)
        fps.append({
            "ref": ref_m.group(1),
            "value": val_m.group(1) if val_m else "",
            "lcsc": lcsc_m.group(1) if lcsc_m else "",
            "layer": layer_m.group(1),
            "kx": kx,
            "ky": ky,
            "x_dxf": x_dxf,
            "y_dxf": y_dxf,
            "bw": bw,
            "bh": bh,
            "pads": pads,
        })
    return fps


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    summary: dict[str, object] = {}

    mech = json.loads(MECH_JSON.read_text(encoding="utf-8"))
    pcb_text = (PCB_DIR / "airgauge_tire.kicad_pcb").read_text(encoding="utf-8")
    sch_text = (PCB_DIR / "airgauge_tire.kicad_sch").read_text(encoding="utf-8")
    pro_json = json.loads((PCB_DIR / "airgauge_tire.kicad_pro").read_text(encoding="utf-8"))

    # 1. Check S-expression parenthesis balance on .kicad_sch and .kicad_pcb
    for name, txt in [("airgauge_tire.kicad_sch", sch_text), ("airgauge_tire.kicad_pcb", pcb_text)]:
        depth = 0
        in_str = False
        for ch in txt:
            if ch == '"':
                in_str = not in_str
            elif not in_str:
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth < 0:
                        errors.append(f"{name}: unbalanced closing parenthesis")
                        break
        if depth != 0:
            errors.append(f"{name}: unbalanced parentheses (final depth={depth})")

    # 2. Check Board Outline vs Phase 1 MECHANICAL_INTERFACE.json (52.0 x 78.0 mm)
    expected_w, expected_h = mech["upper_chamber"]["pcb"]["size_uvd"][0], mech["upper_chamber"]["pcb"]["size_uvd"][1]
    edge_lines = re.findall(r'\(gr_line \(start ([\d.-]+) ([\d.-]+)\) \(end ([\d.-]+) ([\d.-]+)\)[^\n]*\(layer "Edge\.Cuts"\)', pcb_text)
    if len(edge_lines) != 4:
        errors.append(f"Edge.Cuts expected 4 segments, got {len(edge_lines)}")
    else:
        xs = [float(v) for seg in edge_lines for v in (seg[0], seg[2])]
        ys = [float(v) for seg in edge_lines for v in (seg[1], seg[3])]
        w_got = max(xs) - min(xs)
        h_got = max(ys) - min(ys)
        if abs(w_got - expected_w) > 1e-4 or abs(h_got - expected_h) > 1e-4:
            errors.append(f"Board size mismatch: got {w_got}x{h_got}, expected {expected_w}x{expected_h}")
        summary["board_size_mm"] = [w_got, h_got]

    fps = parse_pcb_footprints(pcb_text)
    fp_by_ref = {f["ref"]: f for f in fps}
    summary["footprint_count"] = len(fps)

    # 3. Check 4x NPTH Mounting Holes exact match to Phase 1
    expected_holes = mech["upper_chamber"]["pcb"]["centers_pcb_xy_lower_left"]
    expected_dia = mech["upper_chamber"]["pcb"]["NPTH_dia"]
    for idx, (ex, ey) in enumerate(expected_holes, start=1):
        ref = f"H{idx}"
        if ref not in fp_by_ref:
            errors.append(f"Missing mounting hole {ref}")
            continue
        f = fp_by_ref[ref]
        err_dist = math.hypot(f["x_dxf"] - ex, f["y_dxf"] - ey)
        if err_dist > 1e-3:
            errors.append(f"{ref} position mismatch: got ({f['x_dxf']}, {f['y_dxf']}), expected ({ex}, {ey})")
        if not f["pads"] or abs(float(f["pads"][0][6]) - expected_dia) > 1e-3:
            errors.append(f"{ref} NPTH drill mismatch: expected Ø{expected_dia}mm")

    # 4. Check 4x Tactile Switches exact match to Phase 1 keypad centers
    sw_map = {"SW1": "minus", "SW2": "plus", "SW3": "mode", "SW4": "power"}
    mech_sw = {b["part"]: b["pcb_xy_lower_left"] for b in mech["keypad"]["buttons"]}
    for ref, part in sw_map.items():
        if ref not in fp_by_ref:
            errors.append(f"Missing tactile switch {ref} ({part})")
            continue
        f = fp_by_ref[ref]
        ex, ey = mech_sw[part]
        err_dist = math.hypot(f["x_dxf"] - ex, f["y_dxf"] - ey)
        if err_dist > 1e-3:
            errors.append(f"{ref} ({part}) center mismatch: got ({f['x_dxf']}, {f['y_dxf']}), expected ({ex}, {ey})")
        if f["layer"] != "F.Cu":
            errors.append(f"{ref} must be on F.Cu (user keypad side), got {f['layer']}")

    # 5. DRC Courtyard & Board-Boundary Clearance Check (same-side non-overlap)
    for f in fps:
        if f["ref"].startswith("H"):
            continue
        x0, x1 = f["x_dxf"] - f["bw"] / 2, f["x_dxf"] + f["bw"] / 2
        y0, y1 = f["y_dxf"] - f["bh"] / 2, f["y_dxf"] + f["bh"] / 2
        margin = 0.25
        if x0 < margin or x1 > BOARD_W - margin or y0 < margin or y1 > BOARD_H - margin:
            errors.append(f"DRC boundary violation: {f['ref']} ({f['layer']}) box [{x0:.2f}..{x1:.2f}, {y0:.2f}..{y1:.2f}] outside board margin")

    overlap_count = 0
    for i in range(len(fps)):
        a = fps[i]
        for j in range(i + 1, len(fps)):
            b = fps[j]
            # Check mounting hole boss keepout against BOTH sides (boss OD 7mm on B.Cu, screw head 4.4mm on F.Cu)
            if a["ref"].startswith("H") or b["ref"].startswith("H"):
                hole, comp = (a, b) if a["ref"].startswith("H") else (b, a)
                if comp["ref"].startswith("H"):
                    continue
                keepout_r = 3.55 if comp["layer"] == "B.Cu" else 2.35
                dx = max(abs(hole["x_dxf"] - comp["x_dxf"]) - comp["bw"] / 2, 0.0)
                dy = max(abs(hole["y_dxf"] - comp["y_dxf"]) - comp["bh"] / 2, 0.0)
                if math.hypot(dx, dy) < keepout_r:
                    errors.append(f"DRC mounting hole keepout clash: {comp['ref']} ({comp['layer']}) too close to {hole['ref']}")
                    overlap_count += 1
                continue

            if a["layer"] != b["layer"]:
                continue
            dx = abs(a["x_dxf"] - b["x_dxf"]) - (a["bw"] + b["bw"]) / 2
            dy = abs(a["y_dxf"] - b["y_dxf"]) - (a["bh"] + b["bh"]) / 2
            if dx < 0.05 and dy < 0.05:
                errors.append(
                    f"DRC courtyard overlap on {a['layer']}: {a['ref']} @({a['x_dxf']},{a['y_dxf']}) "
                    f"vs {b['ref']} @({b['x_dxf']},{b['y_dxf']}) [gap dx={dx:.2f}, dy={dy:.2f}]"
                )
                overlap_count += 1
    summary["courtyard_overlaps"] = overlap_count

    # 6. ERC Net Connectivity & Power Flag Check
    sch_labels = re.findall(r'\(label "([^"]+)"', sch_text)
    label_counts: dict[str, int] = {}
    for lbl in sch_labels:
        label_counts[lbl] = label_counts.get(lbl, 0) + 1
    # Every signal/power net must appear >=2 times (connected to at least 2 pins/flags) unless intentionally NC/Aux
    allow_single = {"ADC_RDY", "BUZZER_CTRL", "AUX_LED", "EXP_INT"}
    dangling = [net for net, cnt in label_counts.items() if cnt < 2 and net not in allow_single]
    if dangling:
        errors.append(f"ERC dangling single-pin nets: {dangling}")
    if "PWR_FLAG" not in sch_text:
        errors.append("ERC missing PWR_FLAG symbols on power rails")
    summary["schematic_nets"] = len(label_counts)

    # 7. High-current 30A track width check
    segs = re.findall(r'\(segment \(start [\d.-]+ [\d.-]+\) \(end [\d.-]+ [\d.-]+\) \(width ([\d.]+)\) \(layer "([^"]+)"\) \(net (\d+)\)', pcb_text)
    net_id_to_name = {int(nid): nname for nid, nname in re.findall(r'\(net (\d+) "([^"]*)"\)', pcb_text)}
    power_widths = [float(w) for w, _, nid in segs if net_id_to_name.get(int(nid)) in ("+12V_BAT", "PUMP_DRAIN")]
    if not power_widths or min(power_widths) < 2.5:
        errors.append(f"DRC 30A motor path trace width too narrow: {power_widths}")
    summary["routed_segments"] = len(segs)
    summary["min_30a_track_mm"] = min(power_widths) if power_widths else 0.0

    # 8. Gerber, Excellon & JLCPCB BOM/CPL Cross-Check
    required_gerbers = [
        "airgauge_tire-Edge_Cuts.gm1",
        "airgauge_tire-F_Cu.gtl",
        "airgauge_tire-B_Cu.gbl",
        "airgauge_tire-Top_Mask.gts",
        "airgauge_tire-Bot_Mask.gbs",
        "airgauge_tire-Top_Silkscreen.gto",
        "airgauge_tire-Bot_Silkscreen.gbo",
        "airgauge_tire-Top_Paste.gtp",
        "airgauge_tire-Bot_Paste.gbp",
        "airgauge_tire-NPTH.drl",
        "airgauge_tire-PTH.drl",
    ]
    for gf in required_gerbers:
        p = GERBER_DIR / gf
        if not p.exists() or p.stat().st_size < 50:
            errors.append(f"Missing or empty manufacturing file: {gf}")

    zip_path = MFG_DIR / "airgauge_tire_gerbers.zip"
    if not zip_path.exists():
        errors.append("Missing airgauge_tire_gerbers.zip")
    else:
        with zipfile.ZipFile(zip_path) as zf:
            znames = set(zf.namelist())
            missing_in_zip = set(required_gerbers) - znames
            if missing_in_zip:
                errors.append(f"Gerber zip missing: {sorted(missing_in_zip)}")

    # Cross-check JLCPCB BOM & CPL against PCB footprints (excluding DNP mounting holes)
    bom_refs: set[str] = set()
    with open(MFG_DIR / "jlcpcb_bom.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())
            if not row["LCSC Part #"].startswith("C"):
                errors.append(f"JLCPCB BOM missing valid LCSC part # for {row['Designator']}")

    cpl_refs: set[str] = set()
    with open(MFG_DIR / "jlcpcb_cpl.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.add(row["Designator"].strip())

    pcb_pop_refs = {f["ref"] for f in fps if not f["ref"].startswith("H")}
    if bom_refs != pcb_pop_refs:
        errors.append(f"BOM vs PCB designator mismatch: diff={bom_refs ^ pcb_pop_refs}")
    if cpl_refs != pcb_pop_refs:
        errors.append(f"CPL vs PCB designator mismatch: diff={cpl_refs ^ pcb_pop_refs}")

    summary["populated_components"] = len(pcb_pop_refs)
    summary["netclasses"] = len(pro_json["net_settings"]["classes"])
    summary["errors"] = errors
    summary["warnings"] = warnings
    summary["status"] = "PASS" if not errors else "FAIL"

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
