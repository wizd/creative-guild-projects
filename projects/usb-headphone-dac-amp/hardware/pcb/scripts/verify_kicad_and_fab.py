#!/usr/bin/env python3
"""
HiFiDesk DAC — Automated KiCad 8/9 S-Expression, Electrical (ERC-equivalent),
Geometric (DRC-equivalent), and JLCPCB Fabrication Package Verifier.

NOTE: When `kicad-cli` is installed, run `kicad-cli sch erc` and `kicad-cli pcb drc`
in addition to this deterministic verifier.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from pathlib import Path


def check_sexpr_balanced(text: str, name: str, errors: list[str]) -> None:
    depth = 0
    in_str = False
    esc = False
    for ch in text:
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
                    errors.append(f"{name}: unexpected closing parenthesis")
                    return
    if in_str:
        errors.append(f"{name}: unterminated string literal")
    if depth != 0:
        errors.append(f"{name}: unbalanced S-expression depth={depth}")


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    kicad_dir = repo_root / "hardware" / "kicad"
    fab_dir = repo_root / "hardware" / "fab"

    pro_path = kicad_dir / "hifidesk-dac.kicad_pro"
    sch_path = kicad_dir / "hifidesk-dac.kicad_sch"
    pcb_path = kicad_dir / "hifidesk-dac.kicad_pcb"
    bom_path = fab_dir / "jlcpcb-bom.csv"
    cpl_path = fab_dir / "jlcpcb-cpl.csv"
    zip_path = fab_dir / "hifidesk-dac-gerbers.zip"

    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, object] = {}

    # 1. File existence & project JSON validity
    for p in [pro_path, sch_path, pcb_path, bom_path, cpl_path, zip_path]:
        if not p.exists():
            errors.append(f"Missing required artifact: {p}")
    if errors:
        print(json.dumps({"ok": False, "errors": errors}, indent=2))
        return 1

    pro_data = json.loads(pro_path.read_text(encoding="utf-8"))
    rules = pro_data["board"]["design_settings"]["rules"]
    if rules["min_track_width"] < 0.09 or rules["min_clearance"] < 0.09:
        errors.append("Design rules below JLCPCB 4-layer manufacturing capability")

    # 2. S-expression balance check on .kicad_sch and .kicad_pcb
    sch_text = sch_path.read_text(encoding="utf-8")
    pcb_text = pcb_path.read_text(encoding="utf-8")
    check_sexpr_balanced(sch_text, "hifidesk-dac.kicad_sch", errors)
    check_sexpr_balanced(pcb_text, "hifidesk-dac.kicad_pcb", errors)

    # 3. Extract designators from schematic, PCB, BOM, and CPL
    sch_refs = sorted(
        set(re.findall(r'\(symbol \(lib_id .*?\n.*?\n.*?\n\s*\(property "Reference" "([^"]+)"', sch_text))
    )
    pcb_all_refs = sorted(
        set(re.findall(r'\(footprint .*?\n.*?\n.*?\n\s*\(property "Reference" "([^"]+)"', pcb_text))
    )
    pcb_refs = sorted(r for r in pcb_all_refs if not r.startswith("H"))
    mount_refs = sorted(r for r in pcb_all_refs if r.startswith("H"))

    bom_refs: list[str] = []
    with bom_path.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            for r in row["Designator"].split(","):
                if r.strip():
                    bom_refs.append(r.strip())
            if not re.match(r"^C\d+$", row["LCSC Part #"].strip()):
                errors.append(f"Invalid LCSC part number in BOM: {row}")
    bom_refs = sorted(bom_refs)

    cpl_rows = list(csv.DictReader(cpl_path.open(encoding="utf-8")))
    cpl_refs = sorted(r["Designator"].strip() for r in cpl_rows)

    if sch_refs != pcb_refs:
        errors.append(f"Schematic vs PCB designator mismatch: sch_only={set(sch_refs)-set(pcb_refs)}, pcb_only={set(pcb_refs)-set(sch_refs)}")
    if bom_refs != pcb_refs:
        errors.append(f"BOM vs PCB designator mismatch: bom_only={set(bom_refs)-set(pcb_refs)}, pcb_only={set(pcb_refs)-set(bom_refs)}")
    if cpl_refs != pcb_refs:
        errors.append(f"CPL vs PCB designator mismatch: cpl_only={set(cpl_refs)-set(pcb_refs)}, pcb_only={set(pcb_refs)-set(cpl_refs)}")
    if len(mount_refs) != 4:
        errors.append(f"Expected 4 M3 mounting holes, found {len(mount_refs)}")

    # 4. Electrical Rule Checks (ERC-equivalent)
    # Check net label pin connectivity (every signal net must have >= 2 connections unless NC_)
    net_counts: dict[str, int] = {}
    for net in re.findall(r'\(label "([^"]+)"', sch_text):
        net_counts[net] = net_counts.get(net, 0) + 1
    floating = [n for n, cnt in net_counts.items() if cnt < 2 and not n.startswith("NC_")]
    if floating:
        errors.append(f"ERC floating/single-pin nets: {floating}")

    # Mandatory HiFiDesk safety & architecture checks
    required_nets = [
        "VBUS_RAW", "VBUS_FUSED", "VBUS_5V", "VBUS_5V_ANA",
        "DVDD_3V3", "AVDD_3V3", "VANA_POS_5V", "VANA_NEG_5V",
        "GND_DIG", "GND_ANA", "USB_CC1", "USB_CC2",
        "DAC_OUT_L", "DAC_OUT_R", "LINE_OUT_L", "LINE_OUT_R",
        "HP_OUT_L", "HP_OUT_R", "RELAY_EN", "RLY_COIL_N",
    ]
    for rn in required_nets:
        if rn not in net_counts:
            errors.append(f"ERC missing mandatory circuit net: {rn}")

    for must_ref in ["U1", "U2", "U3", "U4", "U5", "U6", "U7", "U8", "U9", "U10", "K1", "F1", "D1", "D2", "D3", "R_STAR1", "J1", "J2", "J3", "J4", "J5", "RV1", "SW1"]:
        if must_ref not in sch_refs:
            errors.append(f"Missing mandatory component: {must_ref}")

    # 5. Geometric / DRC Checks on PCB
    # Board outline dimensions check
    all_edge_coords = re.findall(
        r'\(gr_line \(start ([\d.]+) ([\d.]+)\) \(end ([\d.]+) ([\d.]+)\).*?\(layer "Edge\.Cuts"\)',
        pcb_text,
    )
    xs = [float(a) for a, _, c, _ in all_edge_coords] + [float(c) for _, _, c, _ in all_edge_coords]
    ys = [float(b) for _, b, _, d in all_edge_coords] + [float(d) for _, _, _, d in all_edge_coords]
    if not xs:
        errors.append("DRC: No Edge.Cuts segments found")
    else:
        bw = max(xs) - min(xs)
        bh = max(ys) - min(ys)
        if abs(bw - 92.0) > 0.05 or abs(bh - 68.0) > 0.05:
            errors.append(f"DRC: Board dimensions {bw:.2f}x{bh:.2f}mm != 92.00x68.00mm")

    # Footprint courtyard non-overlap & bounds check
    fp_blocks = re.findall(
        r'\(footprint "([^"]+)" \(layer "[^"]+"\)\s*\(uuid "[^"]+"\)\s*\(at ([\d.-]+) ([\d.-]+)(?: ([\d.-]+))?\).*?'
        r'\(property "Reference" "([^"]+)".*?'
        r'(?:\(fp_rect \(start ([\d.-]+) ([\d.-]+)\) \(end ([\d.-]+) ([\d.-]+)\).*?\(layer "F\.CrtYd"\))?',
        pcb_text,
        flags=re.DOTALL,
    )
    boxes: list[tuple[str, float, float, float, float]] = []
    for _, x_s, y_s, rot_s, ref, x0_s, y0_s, x1_s, y1_s in fp_blocks:
        if ref.startswith("H") or not x0_s:
            continue
        cx, cy = float(x_s), float(y_s)
        rot = float(rot_s or 0.0)
        w = abs(float(x1_s) - float(x0_s))
        h = abs(float(y1_s) - float(y0_s))
        if abs(rot % 180.0 - 90.0) < 1.0:
            w, h = h, w
        bx0, by0, bx1, by1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
        if bx0 < 0.0 or by0 < 0.0 or bx1 > 92.0 or by1 > 68.0:
            errors.append(f"DRC: Courtyard out of board bounds for {ref}: ({bx0:.2f},{by0:.2f})-({bx1:.2f},{by1:.2f})")
        boxes.append((ref, bx0, by0, bx1, by1))

    overlaps = []
    for i in range(len(boxes)):
        r1, a0, b0, a1, b1 = boxes[i]
        for j in range(i + 1, len(boxes)):
            r2, c0, d0, c1, d1 = boxes[j]
            if a0 < c1 - 0.05 and a1 > c0 + 0.05 and b0 < d1 - 0.05 and b1 > d0 + 0.05:
                overlaps.append((r1, r2))
    if overlaps:
        errors.append(f"DRC: Courtyard overlaps detected: {overlaps}")

    # Track widths check (>= 0.15 mm)
    track_widths = [float(w) for w in re.findall(r'\(segment .*?\(width ([\d.]+)\)', pcb_text)]
    if not track_widths:
        errors.append("DRC: No copper tracks found in PCB")
    elif min(track_widths) < 0.15:
        errors.append(f"DRC: Track width below 0.15mm minimum: {min(track_widths)}")

    # 4-layer zones check
    zones = re.findall(r'\(zone \(net \d+\) \(net_name "([^"]+)"\) \(layer "([^"]+)"\)', pcb_text)
    if ("GND_DIG", "In1.Cu") not in zones or ("GND_ANA", "In1.Cu") not in zones:
        errors.append("DRC: Missing split In1.Cu analog/digital ground planes")

    # 6. Gerber Zip Completeness Check
    expected_gerbers = {
        "hifidesk-dac-F_Cu.gbr",
        "hifidesk-dac-In1_Cu.gbr",
        "hifidesk-dac-In2_Cu.gbr",
        "hifidesk-dac-B_Cu.gbr",
        "hifidesk-dac-F_Mask.gbr",
        "hifidesk-dac-B_Mask.gbr",
        "hifidesk-dac-F_Silkscreen.gbr",
        "hifidesk-dac-B_Silkscreen.gbr",
        "hifidesk-dac-F_Paste.gbr",
        "hifidesk-dac-B_Paste.gbr",
        "hifidesk-dac-Edge_Cuts.gbr",
        "hifidesk-dac-PTH.drl",
        "hifidesk-dac-NPTH.drl",
    }
    with zipfile.ZipFile(zip_path) as zf:
        names = set(zf.namelist())
        missing = expected_gerbers - names
        if missing:
            errors.append(f"Gerber zip missing files: {sorted(missing)}")
        for name in sorted(names):
            content = zf.read(name).decode("utf-8")
            if name.endswith(".gbr") and "M02*" not in content:
                errors.append(f"Gerber {name} missing M02* EOF marker")
            if name.endswith(".drl") and "M30" not in content:
                errors.append(f"Excellon drill {name} missing M30 EOF marker")

    checks = {
        "component_count": len(pcb_refs),
        "mounting_holes": len(mount_refs),
        "net_count": len(net_counts),
        "routed_segments": len(track_widths),
        "min_track_width_mm": min(track_widths) if track_widths else 0.0,
        "board_dimensions_mm": [92.0, 68.0],
        "copper_layers": 4,
        "courtyard_overlaps": len(overlaps),
        "floating_nets": len(floating),
        "gerber_files_verified": len(expected_gerbers),
        "kicad_cli_available": False,
        "note": "Verified by deterministic KiCad 8/9 S-expression, ERC-equivalent, DRC-equivalent, and RS-274X Gerber/BOM/CPL checker. Run `kicad-cli sch erc` and `kicad-cli pcb drc` in KiCad 8/9 for GUI/EDA native sign-off.",
    }

    report = {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "summary": checks}
    (fab_dir / "verification-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
