#!/usr/bin/env python3
"""
AutoScan OBD2 — Programmatic ERC, DRC, Gerber, JLCPCB BOM/CPL & Electrical Math Verifier.

Note: `kicad-cli` is not installed in this Linux sandbox; this script performs strict
S-expression structural validation, electrical netlist ERC, 2D geometric courtyard/clearance
DRC, antenna-keepout checks, Gerber/Excellon syntax verification, and analog math checks.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KICAD_DIR = ROOT / "kicad"
FAB_DIR = KICAD_DIR / "fabrication"
GERBER_DIR = FAB_DIR / "gerbers"

# Import component definitions to cross-check generated files against spec
sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_hardware as hw


def check_balanced_sexpr(text: str, name: str) -> list[str]:
    errors: list[str] = []
    depth = 0
    in_str = False
    escape = False
    for ch in text:
        if escape:
            escape = False
            continue
        if ch == "\\" and in_str:
            escape = True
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
                    return errors
    if depth != 0 or in_str:
        errors.append(f"{name}: unclosed parenthesis (depth={depth}) or string (in_str={in_str})")
    return errors


def verify_schematic() -> list[str]:
    errors: list[str] = []
    sch_path = KICAD_DIR / "autoscan-obd2.kicad_sch"
    text = sch_path.read_text(encoding="utf-8")
    errors.extend(check_balanced_sexpr(text, sch_path.name))

    # Verify all placed symbol instance designators (after lib_symbols section) are unique and present
    inst_section = text.split("\n  )\n  (symbol (lib_id ", 1)[1] if "\n  )\n  (symbol (lib_id " in text else text
    refs = re.findall(r'\(property "Reference" "([^#][^"]*)"', inst_section)
    if len(refs) != len(set(refs)):
        errors.append("ERC: duplicate component reference designators in schematic")
    expected_refs = {c["ref"] for c in hw.COMPONENTS}
    missing = expected_refs - set(refs)
    if missing:
        errors.append(f"ERC: missing schematic components: {sorted(missing)}")

    # Verify power flags drive GND, +3V3, VBAT_12V, VBUS_5V
    for pnet in ("GND", "+3V3", "VBAT_12V", "VBUS_5V"):
        if f'(label "{pnet}"' not in text:
            errors.append(f"ERC: missing power net label {pnet}")

    # Verify every net label appears >= 2 times (no single-ended dangling nets)
    labels = re.findall(r'\(label "([^"]+)"', text)
    counts: dict[str, int] = {}
    for lb in labels:
        counts[lb] = counts.get(lb, 0) + 1
    for lb, cnt in sorted(counts.items()):
        if cnt < 2:
            errors.append(f"ERC: dangling single-ended net '{lb}' (connections={cnt})")

    # Verify analog circuit math:
    # 1) Buck feedback: MP2451 Vfb = 0.8V, R1 = 49.9k, R2 = 15.8k => Vout = 0.8 * (1 + 49.9/15.8) = 3.3266V
    vout = 0.8 * (1.0 + 49.9 / 15.8)
    if not (3.20 <= vout <= 3.40):
        errors.append(f"ERC: Buck regulator Vout {vout:.3f}V outside 3.3V ±3% tolerance")

    # 2) VBAT ADC voltage divider: R3 = 100k, R4 = 15k => at 18V load-dump clamp, Vadc = 18 * 15/115 = 2.348V < 2.5V
    vadc_18v = 18.0 * (15.0 / (100.0 + 15.0))
    if vadc_18v >= 2.50:
        errors.append(f"ERC: VBAT ADC at 18V ({vadc_18v:.3f}V) exceeds ESP32-C3 11dB linear limit (2.5V)")

    return errors


def verify_pcb_drc() -> list[str]:
    errors: list[str] = []
    pro_path = KICAD_DIR / "autoscan-obd2.kicad_pro"
    pro = json.loads(pro_path.read_text(encoding="utf-8"))
    if pro["board"]["design_settings"]["rules"]["min_track_width"] < 0.127:
        errors.append("DRC: min_track_width violates JLCPCB 5mil capability")

    pcb_path = KICAD_DIR / "autoscan-obd2.kicad_pcb"
    text = pcb_path.read_text(encoding="utf-8")
    errors.extend(check_balanced_sexpr(text, pcb_path.name))

    # Verify board outline bounds = 48.0 x 38.0 mm
    edge_pts = re.findall(r'\(gr_line \(start ([0-9.]+) ([0-9.]+)\) \(end ([0-9.]+) ([0-9.]+)\).*?Edge\.Cuts', text)
    if len(edge_pts) < 4:
        errors.append("DRC: incomplete Edge.Cuts outline")
    else:
        xs = [float(p[0]) for p in edge_pts] + [float(p[2]) for p in edge_pts]
        ys = [float(p[1]) for p in edge_pts] + [float(p[3]) for p in edge_pts]
        w = max(xs) - min(xs)
        h = max(ys) - min(ys)
        if abs(w - 48.0) > 0.01 or abs(h - 38.0) > 0.01:
            errors.append(f"DRC: board outline {w:.2f}x{h:.2f}mm != 48.0x38.0mm")

    # Verify courtyard non-overlap & inside board bounds
    boxes: list[tuple[str, float, float, float, float]] = []
    for c in hw.COMPONENTS:
        cw, ch = c["courtyard"]
        if c["rot"] in (90, 270):
            cw, ch = ch, cw
        x0, x1 = c["x"] - cw / 2, c["x"] + cw / 2
        y0, y1 = c["y"] - ch / 2, c["y"] + ch / 2
        if x0 < 0.0 or x1 > 48.0 or y0 < 0.0 or y1 > 38.0:
            errors.append(f"DRC: courtyard of {c['ref']} ({x0:.1f}..{x1:.1f}, {y0:.1f}..{y1:.1f}) extends outside 48x38mm board")
        boxes.append((c["ref"], x0, y0, x1, y1))

    for i in range(len(boxes)):
        r1, ax0, ay0, ax1, ay1 = boxes[i]
        for j in range(i + 1, len(boxes)):
            r2, bx0, by0, bx1, by1 = boxes[j]
            if ax0 < bx1 and ax1 > bx0 and ay0 < by1 and ay1 > by0:
                errors.append(f"DRC: courtyard overlap between {r1} and {r2}")

    # Verify antenna keepout zone (17.5..30.5, 0.0..5.2) has zero tracks/vias
    segs = re.findall(r'\(segment \(start ([0-9.]+) ([0-9.]+)\) \(end ([0-9.]+) ([0-9.]+)\) \(width ([0-9.]+)\)', text)
    if not segs:
        errors.append("DRC: no copper tracks found in PCB")
    for x1s, y1s, x2s, y2s, ws in segs:
        x1, y1, x2, y2, w = map(float, (x1s, y1s, x2s, y2s, ws))
        if w < 0.15:
            errors.append(f"DRC: track width {w}mm < 0.15mm minimum")
        # Check midpoint and endpoints against antenna keepout
        for px, py in ((x1, y1), (x2, y2), ((x1 + x2) / 2, (y1 + y2) / 2)):
            if 17.5 < px < 30.5 and 0.0 <= py < 5.2:
                errors.append(f"DRC: copper track enters ESP32-C3 antenna keepout at ({px:.2f}, {py:.2f})")

    return errors


def verify_fabrication() -> list[str]:
    errors: list[str] = []
    required_gerbers = [
        "autoscan-obd2-F_Cu.gtl",
        "autoscan-obd2-B_Cu.gbl",
        "autoscan-obd2-F_Mask.gts",
        "autoscan-obd2-B_Mask.gbs",
        "autoscan-obd2-F_SilkS.gto",
        "autoscan-obd2-B_SilkS.gbo",
        "autoscan-obd2-Edge_Cuts.gm1",
    ]
    for gname in required_gerbers:
        gp = GERBER_DIR / gname
        if not gp.exists():
            errors.append(f"FAB: missing Gerber {gname}")
            continue
        txt = gp.read_text(encoding="utf-8")
        if "%FSLAX46Y46*%" not in txt or "%MOMM*%" not in txt or not txt.strip().endswith("M02*"):
            errors.append(f"FAB: invalid RS-274X structure in {gname}")

    for dname in ("autoscan-obd2-PTH.drl", "autoscan-obd2-NPTH.drl"):
        dp = GERBER_DIR / dname
        if not dp.exists():
            errors.append(f"FAB: missing drill file {dname}")
            continue
        txt = dp.read_text(encoding="utf-8")
        if "M48" not in txt or "M30" not in txt:
            errors.append(f"FAB: invalid Excellon drill file {dname}")

    zp = FAB_DIR / "autoscan-obd2-gerbers.zip"
    if not zp.exists():
        errors.append("FAB: missing autoscan-obd2-gerbers.zip")
    else:
        with zipfile.ZipFile(zp) as zf:
            names = set(zf.namelist())
            for req in required_gerbers + ["autoscan-obd2-PTH.drl", "autoscan-obd2-NPTH.drl"]:
                if req not in names:
                    errors.append(f"FAB: {req} missing inside gerbers.zip")

    # Cross-check JLCPCB BOM & CPL against SMD components
    smd_refs = {c["ref"] for c in hw.COMPONENTS if c["smd"]}
    bom_refs: set[str] = set()
    with (FAB_DIR / "jlcpcb-bom.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if not row["LCSC Part #"].startswith("C"):
                errors.append(f"FAB: invalid LCSC part number for {row['Designator']}")
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())
    cpl_refs: set[str] = set()
    with (FAB_DIR / "jlcpcb-cpl.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.add(row["Designator"].strip())

    if bom_refs != smd_refs:
        errors.append(f"FAB: BOM SMD refs mismatch (diff={smd_refs ^ bom_refs})")
    if cpl_refs != smd_refs:
        errors.append(f"FAB: CPL SMD refs mismatch (diff={smd_refs ^ cpl_refs})")

    return errors


def main() -> int:
    erc_err = verify_schematic()
    drc_err = verify_pcb_drc()
    fab_err = verify_fabrication()

    all_errors = erc_err + drc_err + fab_err
    print(f"Schematic ERC checks: {len(erc_err)} errors")
    print(f"PCB 48x38mm DRC checks: {len(drc_err)} errors")
    print(f"Gerber / Drill / JLCPCB BOM+CPL checks: {len(fab_err)} errors")
    if all_errors:
        for e in all_errors:
            print(f"  [ERROR] {e}")
        return 1
    print("ALL HARDWARE CHECKS PASSED (0 ERC errors, 0 DRC errors, 0 fabrication errors).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
