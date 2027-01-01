#!/usr/bin/env python3
"""
Static KiCad 8/9 S-Expression Syntax, ERC, DRC & Fabrication Consistency Verifier.

NOTE: Since `kicad-cli` is not installed in this Linux microVM, this script performs
a strict deterministic static ERC/DRC audit directly on the generated .kicad_pro,
.kicad_sch, .kicad_pcb, Gerber RS-274X, Excellon drill, and JLCPCB BOM/CPL files.
"""

import csv
import json
import math
import os
import re
import sys

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
KICAD_DIR = os.path.join(BASE, "kicad")
MFG_DIR = os.path.join(BASE, "manufacturing")


def check_sexpr_balance(path: str):
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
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
        else:
            if ch == '"':
                in_str = True
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    return False, f"Unmatched ')' at offset {i}"
    if in_str:
        return False, "Unterminated string literal"
    if depth != 0:
        return False, f"Unclosed parentheses: depth={depth}"
    return True, text


def main():
    errors = []
    warnings = []

    pro_path = os.path.join(KICAD_DIR, "soundcalm_mini.kicad_pro")
    sch_path = os.path.join(KICAD_DIR, "soundcalm_mini.kicad_sch")
    pcb_path = os.path.join(KICAD_DIR, "soundcalm_mini.kicad_pcb")

    # 1. Project JSON check
    with open(pro_path, "r", encoding="utf-8") as f:
        pro = json.load(f)
    rules = pro["board"]["design_settings"]["rules"]

    # 2. S-Expression balance checks
    ok_sch, sch_text = check_sexpr_balance(sch_path)
    if not ok_sch:
        errors.append(f"SCH syntax error: {sch_text}")
    ok_pcb, pcb_text = check_sexpr_balance(pcb_path)
    if not ok_pcb:
        errors.append(f"PCB syntax error: {pcb_text}")

    # 3. ERC Checks on Schematic (exclude template inside lib_symbols)
    sch_instances_text = sch_text.split("(symbol (lib_id", 1)[1] if "(symbol (lib_id" in sch_text else sch_text
    sch_refs = re.findall(r'\(property\s+"Reference"\s+"([^"]+)"', sch_instances_text)
    if len(sch_refs) != len(set(sch_refs)):
        errors.append("ERC: Duplicate component references in schematic")
    sch_labels = re.findall(r'\(global_label\s+"([^"]+)"', sch_text)
    label_counts = {}
    for lb in sch_labels:
        label_counts[lb] = label_counts.get(lb, 0) + 1
    for net_name, cnt in label_counts.items():
        if cnt < 2:
            errors.append(f"ERC: Single-pin dangling net '{net_name}' (count={cnt})")
    for required_pwr in ["GND", "VBUS_5V", "VBUS_PROT", "VBAT", "VSYS", "+3V3"]:
        if label_counts.get(required_pwr, 0) < 2:
            errors.append(f"ERC: Missing or disconnected power net '{required_pwr}'")

    # 4. DRC Checks on PCB
    circle_m = re.search(
        r'\(gr_circle\s+\(center\s+([\d.-]+)\s+([\d.-]+)\)\s+\(end\s+([\d.-]+)\s+([\d.-]+)\).*?\(layer\s+"Edge\.Cuts"\)',
        pcb_text,
    )
    if not circle_m:
        errors.append("DRC: Missing circular Edge.Cuts outline")
        cx, cy, radius = 100.0, 100.0, 44.0
    else:
        cx, cy, ex, ey = map(float, circle_m.groups())
        radius = math.hypot(ex - cx, ey - cy)
        if abs(radius * 2.0 - 88.0) > 0.05:
            errors.append(f"DRC: Board diameter {radius*2:.3f}mm != 88.0mm")

    # Parse footprints & pads
    pcb_refs = []
    all_pads = []
    fp_blocks = re.split(r'\n  \(footprint\s+', pcb_text)[1:]
    for blk in fp_blocks:
        blk = blk.split("\n  (segment ")[0].split("\n  (via ")[0].split("\n  (zone ")[0]
        ref = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', blk).group(1)
        pcb_refs.append(ref)
        at_m = re.search(r'\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+([\d.-]+))?\)', blk)
        fx, fy, frot = float(at_m.group(1)), float(at_m.group(2)), float(at_m.group(3) or 0.0)
        for pm in re.finditer(
            r'\(pad\s+"([^"]+)"\s+(smd|thru_hole)\s+(\w+)\s+\(at\s+([\d.-]+)\s+([\d.-]+)\)\s+\(size\s+([\d.-]+)\s+([\d.-]+)\)(?:\s+\(drill\s+([\d.-]+)\))?.*?\(net\s+(\d+)\s+"([^"]*)"\)',
            blk,
        ):
            pnum, _ptype, _shape, px, py, pw, ph, _drill, nid, nname = pm.groups()
            ang = math.radians(frot)
            px_f, py_f = float(px), float(py)
            wx = fx + px_f * math.cos(ang) - py_f * math.sin(ang)
            wy = fy + px_f * math.sin(ang) + py_f * math.cos(ang)
            pw_f, ph_f = float(pw), float(ph)
            dist_center = math.hypot(wx - cx, wy - cy)
            pad_outer_r = dist_center + 0.5 * math.hypot(pw_f, ph_f)
            # Edge connectors (J1 USB-C, J2 3.5mm TRS) may sit near edge; internal pads keep >=0.5mm clearance
            edge_limit = radius if ref in {"J1", "J2"} else radius - rules["min_copper_edge_clearance"]
            if pad_outer_r > edge_limit + 0.1:
                errors.append(f"DRC: Pad {ref}.{pnum} exceeds circular edge clearance ({pad_outer_r:.2f} > {edge_limit:.2f}mm)")
            all_pads.append((ref, pnum, wx, wy, pw_f, ph_f, int(nid), nname))

    # Schematic vs PCB ref parity
    if set(sch_refs) != set(pcb_refs):
        errors.append(f"ERC/PCB mismatch: sch={set(sch_refs) - set(pcb_refs)}, pcb={set(pcb_refs) - set(sch_refs)}")

    # Inter-component pad clearance check (different nets must not overlap or violate min_clearance=0.15mm)
    min_clr = rules["min_clearance"]
    for i in range(len(all_pads)):
        r1, p1, x1, y1, w1, h1, n1, _ = all_pads[i]
        for j in range(i + 1, len(all_pads)):
            r2, p2, x2, y2, w2, h2, n2, _ = all_pads[j]
            if n1 == n2:
                continue
            dx = abs(x1 - x2) - 0.5 * (w1 + w2)
            dy = abs(y1 - y2) - 0.5 * (h1 + h2)
            gap = max(dx, dy)
            if gap < min_clr - 0.01:
                errors.append(f"DRC: Pad clearance violation between {r1}.{p1} and {r2}.{p2} (gap={gap:.3f}mm < {min_clr}mm)")

    # Track width & Via annular ring checks
    min_w = rules["min_track_width"]
    seg_count = 0
    for sm in re.finditer(r'\(segment\s+.*?\(width\s+([\d.-]+)\)', pcb_text):
        seg_count += 1
        w = float(sm.group(1))
        if w < min_w - 1e-6:
            errors.append(f"DRC: Track width {w}mm < {min_w}mm")

    via_count = 0
    for vm in re.finditer(r'\(via\s+\(at\s+([\d.-]+)\s+([\d.-]+)\)\s+\(size\s+([\d.-]+)\)\s+\(drill\s+([\d.-]+)\)', pcb_text):
        via_count += 1
        vx, vy, vsz, vdr = map(float, vm.groups())
        annular = (vsz - vdr) / 2.0
        if annular < rules["min_via_annular_width"] - 1e-6:
            errors.append(f"DRC: Via annular width {annular:.3f}mm < {rules['min_via_annular_width']}mm")
        if math.hypot(vx - cx, vy - cy) + vsz / 2.0 > radius - rules["min_copper_edge_clearance"]:
            errors.append(f"DRC: Via at ({vx},{vy}) violates board edge clearance")

    # 5. Gerber, Excellon, JLCPCB BOM/CPL checks
    expected_gerbers = [
        "soundcalm_mini-F_Cu.gtl",
        "soundcalm_mini-B_Cu.gbl",
        "soundcalm_mini-F_Mask.gts",
        "soundcalm_mini-B_Mask.gbs",
        "soundcalm_mini-F_SilkS.gto",
        "soundcalm_mini-B_SilkS.gbo",
        "soundcalm_mini-Edge_Cuts.gm1",
        "soundcalm_mini.drl",
    ]
    for gf in expected_gerbers:
        gp = os.path.join(MFG_DIR, "gerber", gf)
        if not os.path.isfile(gp) or os.path.getsize(gp) < 40:
            errors.append(f"FAB: Missing or empty Gerber/Drill file {gf}")
        else:
            with open(gp, "r", encoding="utf-8") as f:
                content = f.read()
            if gf.endswith(".drl"):
                if "M48" not in content or "M30" not in content:
                    errors.append(f"FAB: Invalid Excellon syntax in {gf}")
            else:
                if "%MOMM*%" not in content or "M02*" not in content:
                    errors.append(f"FAB: Invalid RS-274X syntax in {gf}")

    bom_refs = set()
    with open(os.path.join(MFG_DIR, "jlcpcb_bom.csv"), "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())
    cpl_refs = set()
    with open(os.path.join(MFG_DIR, "jlcpcb_cpl.csv"), "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.add(row["Designator"].strip())

    elec_pcb_refs = {r for r in pcb_refs if not r.startswith("H")}
    if bom_refs != elec_pcb_refs or cpl_refs != elec_pcb_refs:
        errors.append(f"FAB: BOM/CPL mismatch with PCB electrical refs (bom={len(bom_refs)}, cpl={len(cpl_refs)}, pcb={len(elec_pcb_refs)})")

    report = {
        "ok": len(errors) == 0,
        "erc_errors": len([e for e in errors if e.startswith("ERC")]),
        "drc_errors": len([e for e in errors if e.startswith("DRC")]),
        "fab_errors": len([e for e in errors if e.startswith("FAB")]),
        "total_errors": len(errors),
        "warnings": warnings,
        "errors": errors,
        "stats": {
            "board_diameter_mm": round(radius * 2.0, 2),
            "schematic_components": len(sch_refs),
            "pcb_footprints": len(pcb_refs),
            "electrical_nets": len(label_counts),
            "pads_checked": len(all_pads),
            "routed_segments": seg_count,
            "vias": via_count,
            "gerber_files_verified": len(expected_gerbers),
        },
        "note": "Static S-expression ERC/DRC audit (kicad-cli not present in microVM); run `kicad-cli sch erc` and `kicad-cli pcb drc` locally before mass fabrication.",
    }
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
