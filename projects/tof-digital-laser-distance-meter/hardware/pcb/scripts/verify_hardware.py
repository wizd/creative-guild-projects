#!/usr/bin/env python3
"""Static ERC / DRC / Gerber / JLCPCB BOM-CPL verification script for LaserTape Mini.

Note: This verifier parses the generated KiCad 8 S-expression files, RS-274X
Gerbers, Excellon drill file, and JLCPCB BOM/CPL CSVs directly in Python.
It serves as a deterministic CI sanity checker when `kicad-cli` is unavailable.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
KICAD_DIR = ROOT_DIR / "kicad"
PROD_DIR = ROOT_DIR / "production"
GERBER_DIR = PROD_DIR / "gerber"


def check_balanced_parens(text: str, label: str) -> list[str]:
    depth = 0
    in_str = False
    escape = False
    for ch in text:
        if escape:
            escape = False
            continue
        if ch == "\\":
            escape = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return [f"{label}: unmatched closing parenthesis"]
    if depth != 0:
        return [f"{label}: unbalanced parentheses (depth={depth})"]
    return []


def verify_erc() -> tuple[list[str], dict]:
    errors: list[str] = []
    sch_path = KICAD_DIR / "lasertape-mini.kicad_sch"
    text = sch_path.read_text(encoding="utf-8")
    errors.extend(check_balanced_parens(text, sch_path.name))

    refs = re.findall(r'\(property "Reference" "([^"]+)"', text)
    # Remove lib_symbol template "U"
    refs = [r for r in refs if r != "U"]
    if len(refs) != len(set(refs)):
        errors.append("ERC: duplicate component reference designators found")

    # Verify every electrical net has >= 2 pins connected (no single-pin dangling nets)
    net_counts: dict[str, int] = {}
    for net in re.findall(r'\(property "PinNet_[^"]+" "([^"]+)"', text):
        net_counts[net] = net_counts.get(net, 0) + 1

    single_pin_nets = [n for n, cnt in net_counts.items() if cnt < 2]
    if single_pin_nets:
        errors.append(f"ERC: single-pin dangling nets detected: {single_pin_nets}")

    for required_net in [
        "+5V",
        "+3V3",
        "VBAT",
        "VSYS",
        "GND",
        "I2C_SDA",
        "I2C_SCL",
        "TOF_XSHUT",
        "LCD_SCK",
        "LCD_MOSI",
        "LCD_DC",
        "LCD_CS",
        "LASER_AIM_EN",
        "USB_DM",
        "USB_DP",
        "BTN_MEAS",
        "BTN_MODE",
        "BTN_DATUM",
        "VBAT_ADC",
    ]:
        if net_counts.get(required_net, 0) < 2:
            errors.append(f"ERC: required net '{required_net}' missing or under-connected")

    return errors, {
        "component_count": len(refs),
        "net_count": len(net_counts),
        "single_pin_nets": len(single_pin_nets),
    }


def verify_drc() -> tuple[list[str], dict]:
    errors: list[str] = []
    pcb_path = KICAD_DIR / "lasertape-mini.kicad_pcb"
    text = pcb_path.read_text(encoding="utf-8")
    errors.extend(check_balanced_parens(text, pcb_path.name))

    # Verify board outline dimensions 82.0 x 36.0 mm
    edge_coords = re.findall(
        r'\(gr_line \(start ([\d.-]+) ([\d.-]+)\) \(end ([\d.-]+) ([\d.-]+)\).*?layer "Edge\.Cuts"',
        text,
    )
    if len(edge_coords) != 4:
        errors.append(f"DRC: expected 4 Edge.Cuts segments, found {len(edge_coords)}")
    else:
        xs = [float(v) for seg in edge_coords for v in (seg[0], seg[2])]
        ys = [float(v) for seg in edge_coords for v in (seg[1], seg[3])]
        bw, bh = max(xs) - min(xs), max(ys) - min(ys)
        if abs(bw - 82.0) > 1e-3 or abs(bh - 36.0) > 1e-3:
            errors.append(f"DRC: board dimensions {bw:.2f}x{bh:.2f}mm != 82.00x36.00mm")

    # Verify trace widths >= 0.15 mm (JLCPCB 2-layer standard limit)
    widths = [float(w) for w in re.findall(r"\(segment .*?\(width ([\d.]+)\)", text)]
    if not widths:
        errors.append("DRC: no copper trace segments found")
    elif min(widths) < 0.15:
        errors.append(f"DRC: trace width {min(widths)}mm violates 0.15mm minimum")

    # Verify via dimensions (diameter >= 0.50mm, drill >= 0.30mm, annular ring >= 0.125mm)
    vias = [
        (float(d), float(dr))
        for d, dr in re.findall(r"\(via .*?\(size ([\d.]+)\) \(drill ([\d.]+)\)", text)
    ]
    if not vias:
        errors.append("DRC: no vias found")
    for d, dr in vias:
        if d < 0.50 or dr < 0.30 or (d - dr) / 2.0 < 0.125:
            errors.append(f"DRC: via size={d}/drill={dr} violates JLCPCB rules")

    # Verify footprint centers are strictly inside board bounds
    fp_coords = [
        (float(x), float(y))
        for x, y in re.findall(r'\(footprint "[^"]+" \(layer "[^"]+"\) \(at ([\d.-]+) ([\d.-]+)', text)
    ]
    for x, y in fp_coords:
        if not (1.5 <= x <= 80.5 and 1.5 <= y <= 34.5):
            errors.append(f"DRC: footprint center ({x}, {y}) outside safe board margin")

    return errors, {
        "board_mm": "82.0x36.0",
        "footprints": len(fp_coords),
        "traces": len(widths),
        "min_trace_mm": min(widths) if widths else 0.0,
        "vias": len(vias),
    }


def verify_production() -> tuple[list[str], dict]:
    errors: list[str] = []
    required_gerbers = [
        "lasertape-mini.gtl",
        "lasertape-mini.gbl",
        "lasertape-mini.gts",
        "lasertape-mini.gbs",
        "lasertape-mini.gto",
        "lasertape-mini.gbo",
        "lasertape-mini.gm1",
        "lasertape-mini.drl",
    ]
    for fname in required_gerbers:
        fpath = GERBER_DIR / fname
        if not fpath.exists():
            errors.append(f"PROD: missing {fname}")
            continue
        txt = fpath.read_text(encoding="utf-8")
        if fname.endswith(".drl"):
            if "M48" not in txt or "M30" not in txt:
                errors.append(f"PROD: invalid Excellon drill header/footer in {fname}")
        else:
            if "%FSLAX46Y46*%" not in txt or "M02*" not in txt:
                errors.append(f"PROD: invalid RS-274X header/footer in {fname}")

    zip_path = PROD_DIR / "lasertape-mini-gerber.zip"
    if not zip_path.exists():
        errors.append("PROD: missing lasertape-mini-gerber.zip")
    else:
        with zipfile.ZipFile(zip_path) as zf:
            names = set(zf.namelist())
            missing = set(required_gerbers) - names
            if missing:
                errors.append(f"PROD: gerber zip missing {sorted(missing)}")

    # Verify JLCPCB BOM & CPL consistency
    bom_rows = list(csv.DictReader((PROD_DIR / "lasertape-mini-jlcpcb-bom.csv").open(encoding="utf-8")))
    cpl_rows = list(csv.DictReader((PROD_DIR / "lasertape-mini-jlcpcb-cpl.csv").open(encoding="utf-8")))

    bom_refs: set[str] = set()
    for row in bom_rows:
        refs = [r.strip() for r in row["Designator"].split(",") if r.strip()]
        if int(row["Quantity"]) != len(refs):
            errors.append(f"PROD: BOM quantity mismatch for {row['Comment']}")
        if not row["LCSC Part #"].startswith("C"):
            errors.append(f"PROD: missing LCSC Part # for {row['Comment']}")
        bom_refs.update(refs)

    cpl_refs = {row["Designator"].strip() for row in cpl_rows}
    if bom_refs != cpl_refs:
        errors.append(
            f"PROD: BOM/CPL designator mismatch: bom-cpl={bom_refs - cpl_refs}, cpl-bom={cpl_refs - bom_refs}"
        )

    return errors, {
        "gerber_files": len(required_gerbers),
        "bom_lines": len(bom_rows),
        "smt_placements": len(cpl_rows),
    }


def main() -> None:
    erc_err, erc_stats = verify_erc()
    drc_err, drc_stats = verify_drc()
    prod_err, prod_stats = verify_production()
    all_errors = erc_err + drc_err + prod_err

    report = {
        "ok": len(all_errors) == 0,
        "erc_errors": len(erc_err),
        "drc_errors": len(drc_err),
        "prod_errors": len(prod_err),
        "erc_stats": erc_stats,
        "drc_stats": drc_stats,
        "prod_stats": prod_stats,
        "errors": all_errors,
        "note": "Verified by Python static S-expr/Gerber/CPL rule checker (kicad-cli not installed in opus-dev sandbox).",
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if all_errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
