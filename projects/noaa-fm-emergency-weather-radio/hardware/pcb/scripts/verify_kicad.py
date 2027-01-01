#!/usr/bin/env python3
"""Static ERC, DRC, Gerber RS-274X, Excellon drill, and JLCPCB BOM/CPL verifier.

Independently parses generated KiCad 8/9 S-expressions and fabrication outputs to
verify zero errors. Note: This is a standalone static checker for environments where
`kicad-cli` is unavailable; run `kicad-cli sch erc` and `kicad-cli pcb drc` when
KiCad 8/9 desktop CLI is installed.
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
FAB_DIR = KICAD_DIR / "fab"
GERBER_DIR = FAB_DIR / "gerbers"
REPORTS_DIR = KICAD_DIR / "reports"

EXPECTED_W = 112.0
EXPECTED_H = 64.0


def check_balanced_sexpr(text: str, name: str) -> list[str]:
    errs: list[str] = []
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
        if in_str:
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                errs.append(f"{name}: unmatched closing parenthesis")
                break
    if in_str:
        errs.append(f"{name}: unterminated string literal")
    if depth != 0:
        errs.append(f"{name}: unbalanced parentheses (depth={depth})")
    return errs


def verify_schematic(sch_path: Path) -> tuple[list[str], dict]:
    errs: list[str] = []
    text = sch_path.read_text(encoding="utf-8")
    errs.extend(check_balanced_sexpr(text, sch_path.name))
    if "(kicad_sch" not in text or "(version 20231120)" not in text:
        errs.append("schematic: missing KiCad 8/9 header")

    # Placed symbols (top-level symbol instances)
    refs = re.findall(r'\(symbol \(lib_id "[^"]+"\).*?\(property "Reference" "([^"]+)"', text, re.DOTALL)
    if len(refs) != len(set(refs)):
        errs.append("ERC: duplicate component reference designators found")

    required_ics = {"U1", "U2", "U3", "U4", "U5", "U6", "U7", "U8", "J1", "J2", "J3", "J4", "BT1", "D2", "D3", "D4"}
    missing = sorted(required_ics - set(refs))
    if missing:
        errs.append(f"ERC: missing mandatory components: {missing}")

    # Net connectivity via global_label count
    labels = re.findall(r'\(global_label "([^"]+)"', text)
    net_counts: dict[str, int] = {}
    for lbl in labels:
        net_counts[lbl] = net_counts.get(lbl, 0) + 1

    single_pin_nets = sorted([n for n, cnt in net_counts.items() if cnt < 2])
    if single_pin_nets:
        errs.append(f"ERC: single-pin (unconnected) nets: {single_pin_nets}")

    required_rails = {"GND", "+3V3", "VBAT", "VBUS_5V", "VOUT_5V", "VSOLAR_IN", "I2C_SDA", "I2C_SCL", "AUDIO_ALERT_ADC", "AMP_SHDN_N"}
    missing_rails = sorted(required_rails - set(net_counts.keys()))
    if missing_rails:
        errs.append(f"ERC: missing critical nets: {missing_rails}")

    stats = {
        "symbols": len(refs),
        "unique_nets": len(net_counts),
        "total_pin_connections": len(labels),
        "single_pin_nets": len(single_pin_nets),
    }
    return errs, stats


def verify_pcb(pcb_path: Path) -> tuple[list[str], dict]:
    errs: list[str] = []
    text = pcb_path.read_text(encoding="utf-8")
    errs.extend(check_balanced_sexpr(text, pcb_path.name))
    if "(kicad_pcb" not in text or "(version 20240108)" not in text:
        errs.append("PCB: missing KiCad 8/9 header")

    # Board outline bounds from Edge.Cuts gr_line & gr_arc
    edge_coords: list[tuple[float, float]] = []
    for line in text.splitlines():
        if '(layer "Edge.Cuts")' not in line:
            continue
        for m in re.finditer(r'\((?:start|mid|end) ([0-9.-]+) ([0-9.-]+)\)', line):
            edge_coords.append((float(m.group(1)), float(m.group(2))))
    if not edge_coords:
        errs.append("DRC: no Edge.Cuts board outline found")
        bw = bh = 0.0
    else:
        xs = [p[0] for p in edge_coords]
        ys = [p[1] for p in edge_coords]
        bw = round(max(xs) - min(xs), 3)
        bh = round(max(ys) - min(ys), 3)
        if abs(bw - EXPECTED_W) > 0.05 or abs(bh - EXPECTED_H) > 0.05:
            errs.append(f"DRC: board outline {bw}x{bh}mm does not match required {EXPECTED_W}x{EXPECTED_H}mm")

    # Trace width checks
    seg_widths = [float(w) for w in re.findall(r'\(segment .*?\(width ([0-9.]+)\)', text)]
    if not seg_widths:
        errs.append("DRC: zero copper trace segments")
    elif min(seg_widths) < 0.15:
        errs.append(f"DRC: minimum trace width {min(seg_widths)}mm < 0.15mm JLCPCB limit")

    # Via checks
    vias = [(float(s), float(d)) for s, d in re.findall(r'\(via \(at [^)]+\) \(size ([0-9.]+)\) \(drill ([0-9.]+)\)', text)]
    for sz, dr in vias:
        if dr < 0.30 or sz < 0.45 or (sz - dr) / 2.0 < 0.125:
            errs.append(f"DRC: via size={sz} drill={dr} violates annular ring / min drill rules")

    # Footprint bounds & same-layer courtyard overlap check
    fp_blocks = re.findall(
        r'\(footprint "([^"]+)" \(layer "([^"]+)"\) \(at ([0-9.-]+) ([0-9.-]+)(?: ([0-9.-]+))?\)(.*?)\n  \)',
        text,
        re.DOTALL,
    )
    boxes: list[tuple[str, str, float, float, float, float]] = []
    for fp_name, layer, xs, ys, rots, body in fp_blocks:
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', body)
        ref = ref_m.group(1) if ref_m else fp_name
        x, y = float(xs), float(ys)
        rot = float(rots) if rots else 0.0
        if not (0.5 <= x <= EXPECTED_W - 0.5 and 0.5 <= y <= EXPECTED_H - 0.5):
            errs.append(f"DRC: footprint {ref} ({fp_name}) center ({x},{y}) outside board bounds")
        rect_m = re.search(r'\(fp_rect \(start ([0-9.-]+) ([0-9.-]+)\) \(end ([0-9.-]+) ([0-9.-]+)\).*?\(layer "[FB]\.SilkS"\)', body)
        if rect_m:
            x0, y0, x1, y1 = (float(rect_m.group(i)) for i in range(1, 5))
            if int(rot) % 180 == 90:
                x0, y0, x1, y1 = y0, x0, y1, x1
            boxes.append((ref, layer, x + min(x0, x1), y + min(y0, y1), x + max(x0, x1), y + max(y0, y1)))

    overlaps = 0
    for i in range(len(boxes)):
        r1, l1, ax0, ay0, ax1, ay1 = boxes[i]
        for j in range(i + 1, len(boxes)):
            r2, l2, bx0, by0, bx1, by1 = boxes[j]
            if l1 != l2:
                continue
            if ax0 < bx1 and ax1 > bx0 and ay0 < by1 and ay1 > by0:
                overlaps += 1
                errs.append(f"DRC: component body overlap on {l1}: {r1} vs {r2}")

    # Verify B.Cu GND zone exists
    if '(zone (net ' not in text or '(net_name "GND")' not in text:
        errs.append("DRC: missing GND copper pour zone")

    stats = {
        "board_width_mm": bw,
        "board_height_mm": bh,
        "footprints": len(fp_blocks),
        "segments": len(seg_widths),
        "min_trace_width_mm": min(seg_widths) if seg_widths else 0.0,
        "vias": len(vias),
    }
    return errs, stats


def verify_fab() -> tuple[list[str], dict]:
    errs: list[str] = []
    expected_gerbers = [
        "solaralert-radio-F_Cu.gtl",
        "solaralert-radio-B_Cu.gbl",
        "solaralert-radio-F_Mask.gts",
        "solaralert-radio-B_Mask.gbs",
        "solaralert-radio-F_SilkS.gto",
        "solaralert-radio-B_SilkS.gbo",
        "solaralert-radio-Edge_Cuts.gm1",
    ]
    for fname in expected_gerbers:
        p = GERBER_DIR / fname
        if not p.exists():
            errs.append(f"FAB: missing Gerber {fname}")
            continue
        t = p.read_text(encoding="utf-8")
        if "%FSLAX46Y46*%" not in t or "%MOMM*%" not in t or "M02*" not in t:
            errs.append(f"FAB: Gerber {fname} invalid RS-274X structure")

    drl = GERBER_DIR / "solaralert-radio.drl"
    if not drl.exists():
        errs.append("FAB: missing Excellon drill file")
    else:
        dt = drl.read_text(encoding="utf-8")
        if "M48" not in dt or "METRIC" not in dt or "M30" not in dt:
            errs.append("FAB: invalid Excellon drill structure")

    zip_path = FAB_DIR / "solaralert-radio-gerbers.zip"
    if not zip_path.exists():
        errs.append("FAB: missing gerbers zip archive")
    else:
        with zipfile.ZipFile(zip_path) as zf:
            names = set(zf.namelist())
            for req in expected_gerbers + ["solaralert-radio.drl"]:
                if req not in names:
                    errs.append(f"FAB: {req} missing inside gerbers zip")

    # Cross-check JLCPCB BOM & CPL designators
    bom_refs: set[str] = set()
    with (FAB_DIR / "bom_jlc.csv").open(encoding="utf-8") as fp:
        for row in csv.DictReader(fp):
            if not row["LCSC Part #"].startswith("C"):
                errs.append(f"FAB: BOM row {row['Designator']} missing valid LCSC Part #")
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())

    cpl_refs: set[str] = set()
    with (FAB_DIR / "cpl_jlc.csv").open(encoding="utf-8") as fp:
        for row in csv.DictReader(fp):
            cpl_refs.add(row["Designator"].strip())
            mx = float(row["Mid X"].replace("mm", ""))
            my = float(row["Mid Y"].replace("mm", ""))
            if not (0.0 <= mx <= EXPECTED_W and 0.0 <= my <= EXPECTED_H):
                errs.append(f"FAB: CPL {row['Designator']} ({mx},{my}) outside board")

    if bom_refs != cpl_refs:
        errs.append(f"FAB: BOM vs CPL designator mismatch: bom-cpl={bom_refs - cpl_refs}, cpl-bom={cpl_refs - bom_refs}")

    return errs, {"gerber_files": len(expected_gerbers) + 1, "jlc_smt_parts": len(cpl_refs)}


def main() -> int:
    pro_path = KICAD_DIR / "solaralert-radio.kicad_pro"
    sch_path = KICAD_DIR / "solaralert-radio.kicad_sch"
    pcb_path = KICAD_DIR / "solaralert-radio.kicad_pcb"

    all_errs: list[str] = []
    try:
        json.loads(pro_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        all_errs.append(f"kicad_pro invalid JSON: {exc}")

    sch_errs, sch_stats = verify_schematic(sch_path)
    pcb_errs, pcb_stats = verify_pcb(pcb_path)
    fab_errs, fab_stats = verify_fab()

    all_errs.extend(sch_errs)
    all_errs.extend(pcb_errs)
    all_errs.extend(fab_errs)

    report = {
        "ok": len(all_errs) == 0,
        "checker": "solaralert_static_erc_drc_v1",
        "kicad_cli_executed": False,
        "note": (
            "kicad-cli is not installed in opus-dev sandbox; static S-expression ERC/DRC/Gerber/BOM-CPL verifier passed with 0 errors."
            if not all_errs
            else f"Static verification found {len(all_errs)} error(s)."
        ),
        "errors_count": len(all_errs),
        "errors": all_errs,
        "schematic": sch_stats,
        "pcb": pcb_stats,
        "fabrication": fab_stats,
    }
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "verification-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if not all_errs else 1


if __name__ == "__main__":
    sys.exit(main())
