#!/usr/bin/env python3
"""
CleanTimer Ultra — Deterministic KiCad S-Expression ERC/DRC, Galvanic Isolation,
Gerber RS-274X, Excellon Drill, and JLCPCB BOM/CPL Verifier.

NOTE: Runs offline without kicad-cli by parsing the actual .kicad_sch, .kicad_pcb,
.kicad_pro, Gerber, Drill, and CSV manufacturing outputs.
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
KICAD_DIR = ROOT / "kicad"
MFG_DIR = ROOT / "manufacturing"
GERBER_DIR = MFG_DIR / "gerbers"

BOARD_W = 96.0
BOARD_H = 48.0
MIN_ISO_CREEPAGE_MM = 6.0  # Safety margin across optical isolation barrier


def check_balanced_sexpr(text: str, label: str) -> list[str]:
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
                    return [f"{label}: unmatched closing parenthesis"]
    if in_str:
        return [f"{label}: unterminated string literal"]
    if depth != 0:
        return [f"{label}: unbalanced S-expression depth={depth}"]
    return []


def verify_schematic(sch_path: Path) -> tuple[list[str], dict]:
    text = sch_path.read_text(encoding="utf-8")
    errors = check_balanced_sexpr(text, sch_path.name)

    re.findall(r'\(property "Reference" "([^"]+)"', text)
    # Exclude template references inside lib_symbols (single-letter prefixes before instances)
    inst_blocks = text.split("  (symbol (lib_id")[1:]
    inst_refs = []
    for blk in inst_blocks:
        m = re.search(r'\(property "Reference" "([^"]+)"', blk)
        if m:
            inst_refs.append(m.group(1))

    if len(inst_refs) != len(set(inst_refs)):
        errors.append("ERC: duplicate component reference designators detected")

    labels = re.findall(r'\(label "([^"]+)"', text)
    label_counts: dict[str, int] = {}
    for lb in labels:
        label_counts[lb] = label_counts.get(lb, 0) + 1

    single_pin_nets = [n for n, cnt in label_counts.items() if cnt < 2]
    if single_pin_nets:
        errors.append(f"ERC: unconnected single-pin net labels found: {single_pin_nets}")

    # Verify required safety & functional nets exist
    required_nets = {
        "+5V", "+3V3", "GND", "TEMP_DQ", "NTC_ADC", "FLOAT_SW",
        "SSR_US_CTRL", "SSR_HEAT_CTRL", "I2C_SDA", "I2C_SCL",
        "ENC_A", "ENC_B", "ENC_BTN", "BUZZER_DRV",
        "ISO_US_PLUS", "ISO_US_MINUS", "ISO_HT_PLUS", "ISO_HT_MINUS",
    }
    missing = sorted(required_nets - set(label_counts.keys()))
    if missing:
        errors.append(f"ERC: missing required nets: {missing}")

    return errors, {
        "component_instances": len(inst_refs),
        "unique_nets": len(label_counts),
        "erc_errors": len(errors),
    }


def verify_pcb(pcb_path: Path) -> tuple[list[str], dict]:
    text = pcb_path.read_text(encoding="utf-8")
    errors = check_balanced_sexpr(text, pcb_path.name)

    # Parse footprints and absolute pad locations
    fp_blocks = text.split('  (footprint "')[1:]
    selv_pads: list[tuple[str, float, float, float, float]] = []
    iso_pads: list[tuple[str, float, float, float, float]] = []
    all_pads_count = 0

    for blk in fp_blocks:
        m_at = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)(?: ([\d.\-]+))?\)', blk)
        m_ref = re.search(r'\(property "Reference" "([^"]+)"', blk)
        if not m_at or not m_ref:
            continue
        fx, fy = float(m_at.group(1)), float(m_at.group(2))
        rot = float(m_at.group(3) or 0.0)
        ref = m_ref.group(1)
        rad = math.radians(rot)

        for pm in re.finditer(
            r'\(pad "([^"]+)" \S+ \S+ \(at ([\d.\-]+) ([\d.\-]+)\) \(size ([\d.\-]+) ([\d.\-]+)\)([^\n]*)\)',
            blk,
        ):
            pnum = pm.group(1)
            px, py = float(pm.group(2)), float(pm.group(3))
            pw, ph = float(pm.group(4)), float(pm.group(5))
            tail = pm.group(6)
            m_net = re.search(r'\(net \d+ "([^"]*)"\)', tail)
            net = m_net.group(1) if m_net else ""
            ax = fx + px * math.cos(rad) - py * math.sin(rad)
            ay = fy + px * math.sin(rad) + py * math.cos(rad)
            all_pads_count += 1

            # Check inside board boundary
            if not (0.0 <= ax <= BOARD_W and 0.0 <= ay <= BOARD_H):
                errors.append(f"DRC: pad {ref}.{pnum} at ({ax:.2f}, {ay:.2f}) outside 96x48mm outline")

            if net.startswith("ISO_"):
                iso_pads.append((f"{ref}.{pnum}:{net}", ax, ay, pw, ph))
            elif net:
                selv_pads.append((f"{ref}.{pnum}:{net}", ax, ay, pw, ph))

    # Galvanic isolation clearance check between EVERY SELV pad and EVERY ISO pad
    min_edge_gap = float("inf")
    closest_pair = ("", "")
    for s_name, sx, sy, sw, sh in selv_pads:
        for i_name, ix, iy, iw, ih in iso_pads:
            dx = max(0.0, abs(ix - sx) - (sw + iw) / 2.0)
            dy = max(0.0, abs(iy - sy) - (sh + ih) / 2.0)
            gap = math.hypot(dx, dy)
            if gap < min_edge_gap:
                min_edge_gap = gap
                closest_pair = (s_name, i_name)

    if min_edge_gap < MIN_ISO_CREEPAGE_MM:
        errors.append(
            f"DRC ISOLATION: SELV-to-ISO edge clearance {min_edge_gap:.2f}mm < {MIN_ISO_CREEPAGE_MM:.1f}mm "
            f"between {closest_pair[0]} and {closest_pair[1]}"
        )

    # Verify copper segments stay on their side of the isolation barrier and respect minimum trace width
    seg_count = 0
    for sm in re.finditer(
        r'\(segment \(start ([\d.\-]+) ([\d.\-]+)\) \(end ([\d.\-]+) ([\d.\-]+)\) \(width ([\d.\-]+)\) \(layer "([^"]+)"\) \(net (\d+)\)',
        text,
    ):
        seg_count += 1
        x1, y1, x2, y2, w = map(float, sm.groups()[:5])
        if w < 0.2:
            errors.append(f"DRC: track width {w}mm < 0.20mm minimum")
        # No track may cross the milled slot centerline X=72.0mm
        if (x1 < 71.0 and x2 > 73.0) or (x2 < 71.0 and x1 > 73.0):
            errors.append(f"DRC ISOLATION: copper track crosses milled isolation barrier ({x1},{y1})->({x2},{y2})")

    # Verify milled isolation slots exist on Edge.Cuts
    slot_lines = len(re.findall(r'\(gr_line \(start 7[13]\.000', text))
    if slot_lines < 6:
        errors.append("DRC ISOLATION: milled air-gap slots missing on Edge.Cuts")

    return errors, {
        "board_mm": [BOARD_W, BOARD_H],
        "footprints": len(fp_blocks),
        "pads": all_pads_count,
        "tracks": seg_count,
        "min_selv_to_iso_clearance_mm": round(min_edge_gap, 3),
        "closest_isolation_pair": list(closest_pair),
        "drc_errors": len(errors),
    }


def verify_manufacturing() -> tuple[list[str], dict]:
    errors: list[str] = []
    required_gerbers = [
        "cleantimer-ultra-F_Cu.gtl",
        "cleantimer-ultra-B_Cu.gbl",
        "cleantimer-ultra-F_Mask.gts",
        "cleantimer-ultra-B_Mask.gbs",
        "cleantimer-ultra-F_SilkS.gto",
        "cleantimer-ultra-B_SilkS.gbo",
        "cleantimer-ultra-Edge_Cuts.gm1",
        "cleantimer-ultra-PTH.drl",
        "cleantimer-ultra-NPTH.drl",
        "cleantimer-ultra-gerbers.zip",
    ]
    for fn in required_gerbers:
        p = GERBER_DIR / fn
        if not p.exists() or p.stat().st_size == 0:
            errors.append(f"MFG: missing or empty {fn}")
        elif fn.endswith((".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gbo", ".gm1")):
            txt = p.read_text(encoding="utf-8")
            if "%FSLAX46Y46*%" not in txt or "M02*" not in txt:
                errors.append(f"MFG: invalid RS-274X header/footer in {fn}")
        elif fn.endswith(".drl"):
            txt = p.read_text(encoding="utf-8")
            if "M48" not in txt or "M30" not in txt:
                errors.append(f"MFG: invalid Excellon header/footer in {fn}")
        elif fn.endswith(".zip"):
            with zipfile.ZipFile(p, "r") as zf:
                if len(zf.namelist()) < 9:
                    errors.append(f"MFG: zip archive incomplete ({len(zf.namelist())} files)")

    bom_rows = list(csv.DictReader((MFG_DIR / "jlcpcb-bom.csv").open(encoding="utf-8")))
    cpl_rows = list(csv.DictReader((MFG_DIR / "jlcpcb-cpl.csv").open(encoding="utf-8")))
    if not bom_rows or "LCSC Part #" not in bom_rows[0]:
        errors.append("MFG: jlcpcb-bom.csv invalid")
    if not cpl_rows or "Mid X" not in cpl_rows[0]:
        errors.append("MFG: jlcpcb-cpl.csv invalid")

    return errors, {
        "gerber_and_drill_files": len(required_gerbers),
        "jlcpcb_bom_lines": len(bom_rows),
        "jlcpcb_cpl_placements": len(cpl_rows),
    }


def main() -> None:
    pro_path = KICAD_DIR / "cleantimer-ultra.kicad_pro"
    sch_path = KICAD_DIR / "cleantimer-ultra.kicad_sch"
    pcb_path = KICAD_DIR / "cleantimer-ultra.kicad_pcb"

    json.loads(pro_path.read_text(encoding="utf-8"))
    sch_err, sch_stats = verify_schematic(sch_path)
    pcb_err, pcb_stats = verify_pcb(pcb_path)
    mfg_err, mfg_stats = verify_manufacturing()

    all_errors = sch_err + pcb_err + mfg_err
    report = {
        "ok": len(all_errors) == 0,
        "verifier": "cleantimer-sexpr-erc-drc-v1 (offline; kicad-cli unavailable in sandbox)",
        "schematic": sch_stats,
        "pcb": pcb_stats,
        "manufacturing": mfg_stats,
        "errors": all_errors,
    }
    print(json.dumps(report, indent=2))
    if all_errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
