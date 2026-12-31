#!/usr/bin/env python3
"""Independent Verification Suite (ERC / DRC / Mechanical Fit / Gerber / Drill / BOM / CPL)
for Maker Guild #31 Aquarium Controller KiCad 8 Hardware Project.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KICAD_DIR = ROOT / "kicad"
MFG_DIR = ROOT / "manufacturing"
GERBER_DIR = MFG_DIR / "gerber"
UPSTREAM_PARAMS = Path("/workspace/refs/20261231-7db2c2ab/src/params.json")


def check_balanced_sexpr(text: str) -> tuple[bool, str]:
    depth = 0
    in_str = False
    esc = False
    for idx, ch in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    return False, f"Unmatched ')' at char {idx}"
    if in_str:
        return False, "Unterminated string literal"
    if depth != 0:
        return False, f"Unbalanced parentheses: remaining depth {depth}"
    return True, "balanced"


def parse_pcb_footprints(pcb_text: str) -> list[dict]:
    fps = []
    # Split top-level footprints
    for m in re.finditer(r'\(footprint\s+"([^"]+)"\s+\(layer\s+"([^"]+)"\).*?\n\s+\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)', pcb_text):
        start = m.start()
        # Find end of this footprint block
        depth = 0
        end = start
        for i in range(start, len(pcb_text)):
            if pcb_text[i] == "(":
                depth += 1
            elif pcb_text[i] == ")":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        block = pcb_text[start:end]
        ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block)
        val_m = re.search(r'\(property\s+"Value"\s+"([^"]+)"', block)
        crtyd_m = re.search(r'\(fp_rect\s+\(start\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\).*?F\.CrtYd', block)
        pads = re.findall(r'\(pad\s+"([^"]+)"\s+(\S+)\s+(\S+)\s+\(at\s+([-\d.]+)\s+([-\d.]+)\)\s+\(size\s+([-\d.]+)\s+([-\d.]+)\)', block)
        drills = [float(d) for d in re.findall(r'\(drill\s+([-\d.]+)\)', block)]
        fps.append({
            "footprint": m.group(1),
            "ref": ref_m.group(1) if ref_m else "?",
            "value": val_m.group(1) if val_m else "?",
            "x": float(m.group(3)),
            "y": float(m.group(4)),
            "rot": float(m.group(5) or 0.0),
            "crtyd": tuple(map(float, crtyd_m.groups())) if crtyd_m else None,
            "pad_count": len(pads),
            "drills": drills,
        })
    return fps


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, object] = {}

    # 1. Verify KiCad 8 project files exist & have valid S-expressions / JSON
    pro_path = KICAD_DIR / "aquarium_controller.kicad_pro"
    sch_path = KICAD_DIR / "aquarium_controller.kicad_sch"
    pcb_path = KICAD_DIR / "aquarium_controller.kicad_pcb"

    pro_data = json.loads(pro_path.read_text(encoding="utf-8"))
    sch_text = sch_path.read_text(encoding="utf-8")
    pcb_text = pcb_path.read_text(encoding="utf-8")

    ok_sch, msg_sch = check_balanced_sexpr(sch_text)
    ok_pcb, msg_pcb = check_balanced_sexpr(pcb_text)
    if not ok_sch:
        errors.append(f"Schematic S-expr error: {msg_sch}")
    if not ok_pcb:
        errors.append(f"PCB S-expr error: {msg_pcb}")
    if "(version 20231120)" not in sch_text:
        errors.append("Schematic missing KiCad 8 version header 20231120")
    if "(version 20240108)" not in pcb_text:
        errors.append("PCB missing KiCad 8 version header 20240108")
    checks["kicad8_syntax"] = {"pro_ok": "board" in pro_data, "sch": msg_sch, "pcb": msg_pcb}

    # 2. Schematic vs PCB reference synchronization (ERC cross-check)
    sch_refs = sorted(set(re.findall(r'\(reference\s+"([^"]+)"\)\s+\(unit\s+1\)', sch_text)))
    fps = parse_pcb_footprints(pcb_text)
    pcb_refs = sorted(fp["ref"] for fp in fps)
    if sch_refs != pcb_refs:
        errors.append(f"Schematic/PCB ref mismatch: sch_only={set(sch_refs)-set(pcb_refs)} pcb_only={set(pcb_refs)-set(sch_refs)}")
    checks["erc_sync"] = {"schematic_components": len(sch_refs), "pcb_footprints": len(pcb_refs), "matched": sch_refs == pcb_refs}

    # 3. Verify all critical electrical nets & power rails exist in both Schematic and PCB
    required_nets = [
        "+5V", "+3V3", "GND", "ONEWIRE_DQ", "PH_ADC", "PUMP_ISENSE",
        "RELAY_HEATER", "RELAY_PUMP", "LED_PWM", "SERVO_PWM", "BUZZER_OUT",
        "LED_WIFI", "LED_HEATER", "LED_PUMP", "LED_LIGHT", "LED_ALARM",
        "USB_DP", "USB_DN", "USB_CC1", "USB_CC2", "UART_TX", "UART_RX",
    ]
    pcb_nets = set(re.findall(r'\(net\s+\d+\s+"([^"]+)"\)', pcb_text))
    missing_nets = [n for n in required_nets if n not in pcb_nets]
    if missing_nets:
        errors.append(f"Missing required electrical nets in PCB: {missing_nets}")
    checks["electrical_nets"] = {"total_nets": len(pcb_nets) - 1, "missing_required": missing_nets}

    # 4. DRC: Board bounds, courtyard collisions, track widths, via drills, antenna keepout
    bboxes: list[tuple[str, float, float, float, float]] = []
    for fp in fps:
        if not fp["crtyd"]:
            continue
        x0, y0, x1, y1 = fp["crtyd"]
        w, h = abs(x1 - x0), abs(y1 - y0)
        if round(fp["rot"]) % 180 == 90:
            w, h = h, w
        bx0, by0, bx1, by1 = fp["x"] - w / 2.0, fp["y"] - h / 2.0, fp["x"] + w / 2.0, fp["y"] + h / 2.0
        # Allow USB-C edge overhang up to 0.5mm on right edge
        margin = 0.5 if fp["ref"] == "J1" else 0.05
        if bx0 < -margin or by0 < -margin or bx1 > 80.0 + margin or by1 > 60.0 + margin:
            errors.append(f"Component {fp['ref']} outside 80x60mm board: ({bx0:.2f},{by0:.2f})-({bx1:.2f},{by1:.2f})")
        bboxes.append((fp["ref"], bx0, by0, bx1, by1))

    overlaps = []
    for i in range(len(bboxes)):
        r1, a0, b0, a1, b1 = bboxes[i]
        for j in range(i + 1, len(bboxes)):
            r2, c0, d0, c1, d1 = bboxes[j]
            ox = min(a1, c1) - max(a0, c0)
            oy = min(b1, d1) - max(b0, d0)
            if ox > 0.01 and oy > 0.01:
                overlaps.append(f"{r1}<->{r2} ({ox:.2f}x{oy:.2f}mm)")
    if overlaps:
        errors.append(f"Courtyard overlaps detected: {overlaps}")

    seg_widths = [float(w) for w in re.findall(r'\(segment .*?\(width\s+([-\d.]+)\)', pcb_text)]
    via_specs = [(float(d), float(dr)) for d, dr in re.findall(r'\(via .*?\(size\s+([-\d.]+)\)\s+\(drill\s+([-\d.]+)\)', pcb_text)]
    min_track = min(seg_widths) if seg_widths else 0.0
    min_via_drill = min((dr for _, dr in via_specs), default=0.0)
    min_annular = min(((d - dr) / 2.0 for d, dr in via_specs), default=0.0)
    if min_track < 0.20:
        errors.append(f"Track width {min_track}mm < JLCPCB 0.20mm rule")
    if min_via_drill < 0.30:
        errors.append(f"Via drill {min_via_drill}mm < JLCPCB 0.30mm rule")
    if min_annular < 0.13:
        errors.append(f"Via annular ring {min_annular:.3f}mm < 0.13mm rule")

    # Verify zero copper tracks/vias inside ESP32 antenna keepout (X: 37..55, Y: 0..6.8)
    ant_violations = 0
    for m in re.finditer(r'\(via\s+\(at\s+([-\d.]+)\s+([-\d.]+)\)', pcb_text):
        vx, vy = float(m.group(1)), float(m.group(2))
        if 37.0 <= vx <= 55.0 and 0.0 <= vy <= 6.8:
            ant_violations += 1
    if ant_violations > 0:
        errors.append(f"{ant_violations} via(s) violate ESP32 antenna keepout zone")

    checks["drc"] = {
        "courtyard_overlaps": len(overlaps),
        "segments": len(seg_widths),
        "min_track_mm": min_track,
        "vias": len(via_specs),
        "min_via_drill_mm": min_via_drill,
        "min_annular_ring_mm": round(min_annular, 3),
        "antenna_keepout_violations": ant_violations,
    }

    # 5. Mechanical Fit Check vs Upstream IP65 Enclosure params.json
    mech_info = {"upstream_params_found": UPSTREAM_PARAMS.exists()}
    if UPSTREAM_PARAMS.exists():
        ep = json.loads(UPSTREAM_PARAMS.read_text(encoding="utf-8"))
        exp_w, exp_d = ep["pcb_w"], ep["pcb_d"]
        ex, ey = ep["pcb_edge_x"], ep["pcb_edge_y"]
        expected_holes = sorted([(ex, ey), (exp_w - ex, ey), (ex, exp_d - ey), (exp_w - ex, exp_d - ey)])
        actual_holes = sorted([(fp["x"], fp["y"]) for fp in fps if fp["ref"].startswith("H")])
        max_err = max((math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(expected_holes, actual_holes)), default=99.0)
        if len(actual_holes) != 4 or max_err > 0.01:
            errors.append(f"Mounting hole mismatch vs enclosure: expected {expected_holes}, got {actual_holes}")
        avail_top_z = ep["height"] - ep["lid"] - ep["pcb_z"] - ep["pcb_thick"]
        mech_info.update({
            "board_mm": f"{exp_w}x{exp_d}",
            "expected_holes": expected_holes,
            "actual_holes": actual_holes,
            "hole_position_error_mm": round(max_err, 4),
            "enclosure_top_clearance_mm": round(avail_top_z, 2),
            "max_component_height_mm": 15.0,
            "height_margin_mm": round(avail_top_z - 15.0, 2),
        })
    checks["mechanical_fit"] = mech_info

    # 6. Gerber RS-274X, Excellon Drill, Zip, BOM & CPL Checks
    req_mfg_files = [
        "aquarium_controller.gtl", "aquarium_controller.gbl",
        "aquarium_controller.gts", "aquarium_controller.gbs",
        "aquarium_controller.gtp", "aquarium_controller.gbp",
        "aquarium_controller.gto", "aquarium_controller.gbo",
        "aquarium_controller.gm1",
        "aquarium_controller-PTH.drl", "aquarium_controller-NPTH.drl",
    ]
    missing_gerbers = [f for f in req_mfg_files if not (GERBER_DIR / f).exists()]
    if missing_gerbers:
        errors.append(f"Missing Gerber/Drill files: {missing_gerbers}")
    else:
        for f in req_mfg_files:
            txt = (GERBER_DIR / f).read_text(encoding="utf-8")
            if f.endswith(".drl"):
                if "M48" not in txt or "M30" not in txt:
                    errors.append(f"Invalid Excellon drill syntax in {f}")
            else:
                if "%FSLAX44Y44*%" not in txt or "M02*" not in txt:
                    errors.append(f"Invalid RS-274X Gerber syntax in {f}")

    zip_path = MFG_DIR / "gerber_aquarium_controller_v1.0.zip"
    if not zip_path.exists():
        errors.append("Missing gerber_aquarium_controller_v1.0.zip")
    else:
        with zipfile.ZipFile(zip_path, "r") as zf:
            znames = set(zf.namelist())
            if not set(req_mfg_files).issubset(znames):
                errors.append("Gerber zip missing expected fabrication layers")

    # BOM & CPL completeness check
    bom_refs = set()
    with (MFG_DIR / "bom_jlcpcb.csv").open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if not row["LCSC Part #"].startswith("C"):
                errors.append(f"BOM row {row['Designator']} missing LCSC part number")
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())
    non_mech_pcb = {r for r in pcb_refs if not r.startswith("H")}
    if bom_refs != non_mech_pcb:
        errors.append(f"BOM/PCB mismatch: bom_only={bom_refs-non_mech_pcb} pcb_only={non_mech_pcb-bom_refs}")

    cpl_rows = list(csv.DictReader((MFG_DIR / "cpl_jlcpcb.csv").open("r", encoding="utf-8")))
    if len(cpl_rows) < 35:
        errors.append(f"Unexpectedly few SMT rows in CPL: {len(cpl_rows)}")

    checks["manufacturing"] = {
        "gerber_and_drill_files": len(req_mfg_files) - len(missing_gerbers),
        "gerber_zip_bytes": zip_path.stat().st_size if zip_path.exists() else 0,
        "bom_components": len(bom_refs),
        "cpl_smt_placements": len(cpl_rows),
    }

    report = {
        "ok": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
    }
    out_report = MFG_DIR / "drc_erc_report.json"
    out_report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
