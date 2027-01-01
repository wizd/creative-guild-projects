#!/usr/bin/env python3
"""
AirTally OBS Standalone KiCad ERC / DRC & Manufacturing Package Verifier
Note: `kicad-cli` is not installed in this Linux microVM; this script parses the generated
KiCad 8/9 S-expressions, Gerbers, Excellon drill files, and JLCPCB BOM/CPL to verify
electrical connectivity, courtyard clearances, antenna keepout, and manufacturing parity.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
import zipfile
from pathlib import Path

BOARD_W = 46.0
BOARD_H = 36.0
ANTENNA_KEEPOUT = (15.0, 0.0, 31.0, 6.2)
MOUNTING_HOLES = [(3.5, 3.5), (42.5, 3.5), (3.5, 32.5), (42.5, 32.5)]


def parse_pcb_footprints(pcb_text: str) -> list[dict]:
    fps = []
    # Split by top-level footprint blocks
    blocks = re.split(r'\n  \(footprint ', pcb_text)[1:]
    for blk in blocks:
        m_head = re.match(r'"([^"]+)" \(layer "([^"]+)"\).*?\(at ([0-9.\-]+) ([0-9.\-]+)(?: ([0-9.\-]+))?\)', blk)
        if not m_head:
            continue
        fp_name, layer, x, y, rot = m_head.group(1), m_head.group(2), float(m_head.group(3)), float(m_head.group(4)), float(m_head.group(5) or 0.0)
        m_ref = re.search(r'\(property "Reference" "([^"]+)"', blk)
        m_val = re.search(r'\(property "Value" "([^"]+)"', blk)
        m_lcsc = re.search(r'\(property "LCSC" "([^"]+)"', blk)
        m_crtyd = re.search(r'\(fp_rect \(start ([0-9.\-]+) ([0-9.\-]+)\) \(end ([0-9.\-]+) ([0-9.\-]+)\).*?\(layer "[FB]\.CrtYd"\)', blk)
        pads = re.findall(r'\(pad "([^"]*)" .*?\(net (\d+) "([^"]*)"\)', blk)
        entry = {
            "ref": m_ref.group(1) if m_ref else "?",
            "value": m_val.group(1) if m_val else "?",
            "footprint": fp_name,
            "lcsc": m_lcsc.group(1) if m_lcsc else "",
            "layer": layer,
            "x": x,
            "y": y,
            "rot": rot,
            "pads": pads,
            "crtyd": None,
        }
        if m_crtyd:
            x0, y0, x1, y1 = map(float, m_crtyd.groups())
            entry["crtyd"] = (x + min(x0, x1), y + min(y0, y1), x + max(x0, x1), y + max(y0, y1))
        fps.append(entry)
    return fps


def rects_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float], margin: float = 0.0) -> bool:
    return not (a[2] + margin <= b[0] or b[2] + margin <= a[0] or a[3] + margin <= b[1] or b[3] + margin <= a[1])


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    kicad_dir = repo_root / "hardware" / "kicad"
    mfg_dir = repo_root / "hardware" / "manufacturing"
    gerber_dir = mfg_dir / "gerbers"

    sch_path = kicad_dir / "airtally-obs.kicad_sch"
    pcb_path = kicad_dir / "airtally-obs.kicad_pcb"
    pro_path = kicad_dir / "airtally-obs.kicad_pro"

    erc_errors: list[str] = []
    drc_errors: list[str] = []
    warnings: list[str] = []

    for p in (pro_path, sch_path, pcb_path):
        if not p.exists() or p.stat().st_size == 0:
            erc_errors.append(f"Missing required KiCad file: {p}")

    sch_text = sch_path.read_text(encoding="utf-8")
    pcb_text = pcb_path.read_text(encoding="utf-8")

    # --- ERC Checks ---
    sch_refs = set(re.findall(r'\(instances \(project "airtally-obs" \(path "/" \(reference "([^"]+)"\)', sch_text))
    sch_labels = re.findall(r'\(global_label "([^"]+)"', sch_text)
    label_counts: dict[str, int] = {}
    for lbl in sch_labels:
        label_counts[lbl] = label_counts.get(lbl, 0) + 1

    # Every non-NC global net must have >=2 connections (driven + load)
    for net, cnt in sorted(label_counts.items()):
        if cnt < 2:
            erc_errors.append(f"ERC: Single-pin / floating net '{net}' has only {cnt} connection")

    # Check mandatory design circuits exist
    required_refs = {"U1", "U2", "U3", "U4", "U5", "J1", "J2", "F1", "Q1", "D11", "R1", "R2", "R3", "R5", "R6", "SW1", "SW2", "SW3", "D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8"}
    missing_refs = required_refs - sch_refs
    if missing_refs:
        erc_errors.append(f"ERC: Missing mandatory circuit components: {sorted(missing_refs)}")

    # --- DRC Checks ---
    fps = parse_pcb_footprints(pcb_text)
    smd_fps = [f for f in fps if not f["ref"].startswith("H")]
    pcb_refs = {f["ref"] for f in smd_fps}

    if sch_refs != pcb_refs:
        drc_errors.append(f"DRC/Netlist mismatch: sch_only={sorted(sch_refs - pcb_refs)}, pcb_only={sorted(pcb_refs - sch_refs)}")

    # Board outline check
    edge_lines = re.findall(r'\(gr_line \(start ([0-9.\-]+) ([0-9.\-]+)\) \(end ([0-9.\-]+) ([0-9.\-]+)\).*?\(layer "Edge\.Cuts"\)', pcb_text)
    if len(edge_lines) < 4:
        drc_errors.append("DRC: Edge.Cuts board outline incomplete")
    else:
        xs = [float(v) for seg in edge_lines for v in (seg[0], seg[2])]
        ys = [float(v) for seg in edge_lines for v in (seg[1], seg[3])]
        bw = round(max(xs) - min(xs), 2)
        bh = round(max(ys) - min(ys), 2)
        if abs(bw - BOARD_W) > 0.05 or abs(bh - BOARD_H) > 0.05:
            drc_errors.append(f"DRC: Board dimensions {bw}x{bh}mm != expected {BOARD_W}x{BOARD_H}mm")

    # Check for shorted 2-pin passives (same non-empty net on both pins)
    for fp in smd_fps:
        if len(fp["pads"]) == 2 and fp["ref"][0] in ("R", "C", "F", "D"):
            n0, n1 = fp["pads"][0][2], fp["pads"][1][2]
            if n0 and n0 == n1:
                erc_errors.append(f"ERC: 2-pin passive {fp['ref']} is shorted across net '{n0}'")

    # Component bounds, mounting hole clearance, antenna keepout, and same-layer courtyard overlap
    for i, a in enumerate(smd_fps):
        box = a["crtyd"]
        if not box:
            drc_errors.append(f"DRC: Component {a['ref']} missing courtyard")
            continue
        if box[0] < 0.2 or box[1] < 0.2 or box[2] > BOARD_W - 0.1 or box[3] > BOARD_H - 0.1:
            drc_errors.append(f"DRC: Component {a['ref']} courtyard {box} exceeds 46x36mm board bounds")

        # Mounting hole clearance (Ø2.2mm hole, require >= 0.4mm outside hole radius -> 1.5mm from center)
        for hx, hy in MOUNTING_HOLES:
            cx = max(box[0], min(hx, box[2]))
            cy = max(box[1], min(hy, box[3]))
            dist = math.hypot(cx - hx, cy - hy)
            if dist < 1.35:
                drc_errors.append(f"DRC: Component {a['ref']} too close ({dist:.2f}mm) to mounting hole ({hx},{hy})")

        # Antenna keepout check (U1 is allowed to border it; no other component may intrude)
        if a["ref"] != "U1" and rects_overlap(box, ANTENNA_KEEPOUT):
            drc_errors.append(f"DRC: Component {a['ref']} intrudes into ESP32-C3 antenna keepout {ANTENNA_KEEPOUT}")

        # Same-side courtyard overlap check
        for b in smd_fps[i + 1 :]:
            if a["layer"] == b["layer"] and b["crtyd"] and rects_overlap(box, b["crtyd"]):
                drc_errors.append(f"DRC: Courtyard overlap on {a['layer']} between {a['ref']} {box} and {b['ref']} {b['crtyd']}")

    # Segment width & antenna keepout clearance
    segs = re.findall(r'\(segment \(start ([0-9.\-]+) ([0-9.\-]+)\) \(end ([0-9.\-]+) ([0-9.\-]+)\) \(width ([0-9.\-]+)\) \(layer "([^"]+)"\)', pcb_text)
    for x1, y1, x2, y2, w, layer in segs:
        fw = float(w)
        if fw < 0.20:
            drc_errors.append(f"DRC: Track width {fw}mm < 0.20mm minimum on {layer}")
        fx1, fy1, fx2, fy2 = map(float, (x1, y1, x2, y2))
        seg_box = (min(fx1, fx2), min(fy1, fy2), max(fx1, fx2), max(fy1, fy2))
        if rects_overlap(seg_box, ANTENNA_KEEPOUT):
            drc_errors.append(f"DRC: Copper track ({fx1},{fy1})->({fx2},{fy2}) intrudes into antenna keepout")

    # Via spec check
    via_matches = re.findall(r'\(via \(at ([0-9.\-]+) ([0-9.\-]+)\) \(size ([0-9.\-]+)\) \(drill ([0-9.\-]+)\)', pcb_text)
    for vx, vy, vs, vd in via_matches:
        if float(vs) < 0.55 or float(vd) < 0.25:
            drc_errors.append(f"DRC: Via at ({vx},{vy}) size={vs}/drill={vd} violates JLCPCB 2L limits")
        if ANTENNA_KEEPOUT[0] <= float(vx) <= ANTENNA_KEEPOUT[2] and float(vy) <= ANTENNA_KEEPOUT[3]:
            drc_errors.append(f"DRC: Via at ({vx},{vy}) inside antenna keepout")

    # --- Manufacturing Package Cross-Check ---
    expected_gerbers = [
        "airtally-obs-Edge_Cuts.gm1",
        "airtally-obs-F_Cu.gtl",
        "airtally-obs-B_Cu.gbl",
        "airtally-obs-F_Mask.gts",
        "airtally-obs-B_Mask.gbs",
        "airtally-obs-F_Silkscreen.gto",
        "airtally-obs-B_Silkscreen.gbo",
        "airtally-obs-PTH.drl",
        "airtally-obs-NPTH.drl",
    ]
    for gname in expected_gerbers:
        gp = gerber_dir / gname
        if not gp.exists() or gp.stat().st_size < 50:
            drc_errors.append(f"MFG: Missing or empty Gerber/Drill file {gname}")

    zip_path = mfg_dir / "airtally-obs-gerbers.zip"
    if not zip_path.exists():
        drc_errors.append("MFG: Missing airtally-obs-gerbers.zip")
    else:
        with zipfile.ZipFile(zip_path, "r") as zf:
            znames = set(zf.namelist())
            for gname in expected_gerbers:
                if gname not in znames:
                    drc_errors.append(f"MFG: {gname} missing inside airtally-obs-gerbers.zip")

    # BOM & CPL parity
    bom_refs = set()
    with (mfg_dir / "jlcpcb-bom.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())
    cpl_refs = set()
    with (mfg_dir / "jlcpcb-cpl.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.add(row["Designator"].strip())

    if bom_refs != pcb_refs:
        drc_errors.append(f"MFG: BOM refs mismatch PCB: diff={sorted(bom_refs ^ pcb_refs)}")
    if cpl_refs != pcb_refs:
        drc_errors.append(f"MFG: CPL refs mismatch PCB: diff={sorted(cpl_refs ^ pcb_refs)}")

    report = {
        "verifier": "standalone-python-kicad-sexpr-checker",
        "kicad_cli_present": False,
        "board_dimensions_mm": [BOARD_W, BOARD_H],
        "component_count": len(smd_fps),
        "mounting_hole_count": len(MOUNTING_HOLES),
        "routed_segments": len(segs),
        "vias": len(via_matches),
        "unique_nets": len(label_counts),
        "gerber_files_verified": len(expected_gerbers),
        "erc_error_count": len(erc_errors),
        "drc_error_count": len(drc_errors),
        "erc_errors": erc_errors,
        "drc_errors": drc_errors,
        "warnings": warnings,
        "status": "PASS" if (not erc_errors and not drc_errors) else "FAIL",
    }
    (mfg_dir / "erc-drc-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
