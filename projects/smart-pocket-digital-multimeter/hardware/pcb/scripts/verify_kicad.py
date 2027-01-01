#!/usr/bin/env python3
"""
PocketMeter DMM — Independent KiCad 8 ERC, DRC, Gerber & JLC BOM/CPL Verifier
Parses generated KiCad S-expressions, Gerbers, Excellon drill, and JLCPCB CSVs
to verify structural, electrical, geometric, and manufacturing consistency.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KICAD_DIR = ROOT / "hardware" / "kicad"
FAB_DIR = ROOT / "hardware" / "fabrication"
GERBER_DIR = FAB_DIR / "gerbers"

BOARD_W = 52.0
BOARD_H = 108.0


def check_sexpr_balanced(text: str, name: str) -> list[str]:
    errs: list[str] = []
    depth = 0
    in_str = False
    esc = False
    for i, ch in enumerate(text):
        if esc:
            esc = False
            continue
        if ch == "\\":
            esc = True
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
                errs.append(f"{name}: unmatched ')' at offset {i}")
                return errs
    if in_str:
        errs.append(f"{name}: unterminated string literal")
    if depth != 0:
        errs.append(f"{name}: unbalanced parentheses (final depth={depth})")
    return errs


def verify() -> dict:
    erc_errors: list[str] = []
    drc_errors: list[str] = []
    mfg_errors: list[str] = []

    pro_path = KICAD_DIR / "pocketmeter-dmm.kicad_pro"
    sch_path = KICAD_DIR / "pocketmeter-dmm.kicad_sch"
    pcb_path = KICAD_DIR / "pocketmeter-dmm.kicad_pcb"

    for p in (pro_path, sch_path, pcb_path):
        if not p.exists():
            return {"ok": False, "error": f"Missing {p}"}

    # 1. Project JSON check
    pro = json.loads(pro_path.read_text(encoding="utf-8"))
    assert "net_settings" in pro and "board" in pro

    # 2. Schematic S-expression & ERC check
    sch_text = sch_path.read_text(encoding="utf-8")
    erc_errors.extend(check_sexpr_balanced(sch_text, "pocketmeter-dmm.kicad_sch"))

    sch_refs = re.findall(r'\(symbol \(lib_id "PocketMeter:([A-Za-z0-9_]+)_SYM"\)', sch_text)
    if len(sch_refs) != len(set(sch_refs)):
        erc_errors.append("Duplicate component references in schematic")

    sch_labels = re.findall(r'\(label "([^"]+)"', sch_text)
    label_counts: dict[str, int] = {}
    for lbl in sch_labels:
        label_counts[lbl] = label_counts.get(lbl, 0) + 1

    # Every signal/power net must connect at least 2 pins (no dangling single-pin nets)
    for net, cnt in sorted(label_counts.items()):
        if cnt < 2:
            erc_errors.append(f"ERC: Single-pin dangling net '{net}' (count={cnt})")

    required_power = {"+3V3", "GND", "VBUS", "VBAT", "VREF_3V0"}
    missing_pwr = required_power - set(label_counts.keys())
    if missing_pwr:
        erc_errors.append(f"ERC: Missing required power nets: {sorted(missing_pwr)}")

    required_signals = {
        "I2C_SDA",
        "I2C_SCL",
        "LCD_MOSI",
        "LCD_SCLK",
        "V_IN",
        "V_DIV_36V",
        "V_DIV_3V3",
        "OHM_SENSE",
        "I_IN_2A",
        "SHUNT_P",
        "SHUNT_N",
        "BUZZER_PWM",
        "PWM_IN_DIG",
        "BTN_HOLD",
        "BTN_MODE",
        "BTN_RANGE",
        "USB_DP",
        "USB_DN",
    }
    missing_sig = required_signals - set(label_counts.keys())
    if missing_sig:
        erc_errors.append(f"ERC: Missing required signal nets: {sorted(missing_sig)}")

    # 3. PCB S-expression & DRC check
    pcb_text = pcb_path.read_text(encoding="utf-8")
    drc_errors.extend(check_sexpr_balanced(pcb_text, "pocketmeter-dmm.kicad_pcb"))

    # Parse footprints: ref, x, y, layer, courtyard
    fp_blocks = re.split(r'\n  \(footprint ', pcb_text)[1:]
    pcb_refs: list[str] = []
    boxes_by_layer: dict[str, list[tuple[str, float, float, float, float]]] = {"F.Cu": [], "B.Cu": []}

    for blk in fp_blocks:
        m_lyr = re.search(r'\(layer "([^"]+)"\)', blk)
        m_at = re.search(r'\(at ([-0-9.]+) ([-0-9.]+)(?: ([-0-9.]+))?\)', blk)
        m_ref = re.search(r'\(property "Reference" "([^"]+)"', blk)
        m_rect = re.search(
            r'\(fp_rect \(start ([-0-9.]+) ([-0-9.]+)\) \(end ([-0-9.]+) ([-0-9.]+)\)', blk
        )
        if not (m_lyr and m_at and m_ref and m_rect):
            drc_errors.append("DRC: Malformed footprint block")
            continue
        lyr = m_lyr.group(1)
        x, y = float(m_at.group(1)), float(m_at.group(2))
        rot = float(m_at.group(3) or 0.0)
        ref = m_ref.group(1)
        pcb_refs.append(ref)

        x1, y1, x2, y2 = map(float, m_rect.groups())
        if abs(rot % 180.0 - 90.0) < 1e-3:
            hw, hh = abs(y2 - y1) / 2.0, abs(x2 - x1) / 2.0
        else:
            hw, hh = abs(x2 - x1) / 2.0, abs(y2 - y1) / 2.0

        minx, maxx = x - hw, x + hw
        miny, maxy = y - hh, y + hh

        # Board bounds check (allow USB-C J1 to sit flush at right edge)
        edge_tol = 1.0 if ref == "J1" else 0.0
        if minx < -edge_tol or maxx > BOARD_W + edge_tol or miny < 0.0 or maxy > BOARD_H:
            drc_errors.append(
                f"DRC: Footprint {ref} courtyard ({minx:.2f},{miny:.2f})..({maxx:.2f},{maxy:.2f}) outside {BOARD_W}x{BOARD_H}mm board"
            )
        boxes_by_layer.setdefault(lyr, []).append((ref, minx, miny, maxx, maxy))

    # Check footprint courtyard overlaps on the same copper layer
    for lyr, boxes in boxes_by_layer.items():
        for i in range(len(boxes)):
            r1, ax1, ay1, ax2, ay2 = boxes[i]
            for j in range(i + 1, len(boxes)):
                r2, bx1, by1, bx2, by2 = boxes[j]
                if ax1 < bx2 - 0.05 and ax2 > bx1 + 0.05 and ay1 < by2 - 0.05 and ay2 > by1 + 0.05:
                    drc_errors.append(f"DRC: Courtyard overlap on {lyr}: {r1} <-> {r2}")

    # Check trace widths and track bounds
    segs = re.findall(
        r'\(segment \(start ([-0-9.]+) ([-0-9.]+)\) \(end ([-0-9.]+) ([-0-9.]+)\) \(width ([-0-9.]+)\) \(layer "([^"]+)"\) \(net (\d+)\)',
        pcb_text,
    )
    if len(segs) < 40:
        drc_errors.append(f"DRC: Too few routed copper segments ({len(segs)})")
    for x1, y1, x2, y2, w, lyr, nid in segs:
        fx1, fy1, fx2, fy2, fw = map(float, (x1, y1, x2, y2, w))
        if fw < 0.15:
            drc_errors.append(f"DRC: Trace width {fw}mm < 0.15mm minimum")
        for px, py in ((fx1, fy1), (fx2, fy2)):
            if px < 0.5 or px > BOARD_W - 0.5 or py < 0.5 or py > BOARD_H - 0.5:
                drc_errors.append(f"DRC: Copper track endpoint ({px},{py}) violates 0.5mm edge clearance")

    # Check schematic <-> PCB component parity
    if set(sch_refs) != set(pcb_refs):
        diff1 = sorted(set(sch_refs) - set(pcb_refs))
        diff2 = sorted(set(pcb_refs) - set(sch_refs))
        erc_errors.append(f"ERC/PCB mismatch: only_in_sch={diff1}, only_in_pcb={diff2}")

    # 4. Gerber & Excellon Drill integrity check
    expected_gerbers = [
        "pocketmeter-dmm.gtl",
        "pocketmeter-dmm.gbl",
        "pocketmeter-dmm.gts",
        "pocketmeter-dmm.gbs",
        "pocketmeter-dmm.gto",
        "pocketmeter-dmm.gbo",
        "pocketmeter-dmm.gko",
        "pocketmeter-dmm.drl",
    ]
    for gname in expected_gerbers:
        gp = GERBER_DIR / gname
        if not gp.exists() or gp.stat().st_size < 100:
            mfg_errors.append(f"MFG: Missing or empty fabrication file {gname}")
        else:
            txt = gp.read_text(encoding="utf-8")
            if gname.endswith(".drl"):
                if "M48" not in txt or "M30" not in txt:
                    mfg_errors.append(f"MFG: Invalid Excellon header/footer in {gname}")
            else:
                if "%MOMM*%" not in txt or "M02*" not in txt:
                    mfg_errors.append(f"MFG: Invalid RS-274X header/footer in {gname}")

    zip_path = FAB_DIR / "pocketmeter-dmm-gerbers.zip"
    if not zip_path.exists():
        mfg_errors.append("MFG: Missing pocketmeter-dmm-gerbers.zip")
    else:
        with zipfile.ZipFile(zip_path) as zf:
            names = set(zf.namelist())
            for gname in expected_gerbers:
                if gname not in names:
                    mfg_errors.append(f"MFG: {gname} missing from gerbers zip")

    # 5. JLCPCB BOM & CPL consistency check
    bom_refs: set[str] = set()
    with (FAB_DIR / "jlc_bom.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if not row["LCSC Part #"].startswith("C"):
                mfg_errors.append(f"MFG: Invalid LCSC Part # for {row['Designator']}: {row['LCSC Part #']}")
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())

    cpl_refs: set[str] = set()
    with (FAB_DIR / "jlc_cpl.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.add(row["Designator"].strip())

    non_hole_pcb = {r for r in pcb_refs if not r.startswith("H")}
    if bom_refs != non_hole_pcb:
        mfg_errors.append(f"MFG: BOM vs PCB mismatch: {bom_refs ^ non_hole_pcb}")
    if cpl_refs != non_hole_pcb:
        mfg_errors.append(f"MFG: CPL vs PCB mismatch: {cpl_refs ^ non_hole_pcb}")

    report = {
        "ok": not (erc_errors or drc_errors or mfg_errors),
        "checker": "pocketmeter-dmm-independent-sexpr-verifier (kicad-cli not installed in sandbox)",
        "board_dimensions_mm": {"width": BOARD_W, "height": BOARD_H},
        "counts": {
            "schematic_components": len(sch_refs),
            "pcb_footprints": len(pcb_refs),
            "unique_nets": len(label_counts),
            "routed_segments": len(segs),
            "bom_designators": len(bom_refs),
            "cpl_designators": len(cpl_refs),
            "gerber_files": len(expected_gerbers),
        },
        "erc_error_count": len(erc_errors),
        "drc_error_count": len(drc_errors),
        "mfg_error_count": len(mfg_errors),
        "erc_errors": erc_errors,
        "drc_errors": drc_errors,
        "mfg_errors": mfg_errors,
    }
    (FAB_DIR / "erc_drc_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    res = verify()
    print(json.dumps(res, indent=2))
    sys.exit(0 if res["ok"] else 1)
