#!/usr/bin/env python3
"""
PocketSynth Automated EDA Verification Suite (S-Expression ERC + Geometric DRC + Gerber/BOM/CPL Audit)
Parses the actual generated KiCad 8 .kicad_sch, .kicad_pcb, RS-274X Gerbers, Excellon drill, and JLCPCB CSVs.
Note: Complements (does not replace) native `kicad-cli sch erc` / `kicad-cli pcb drc` when KiCad is installed.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KICAD_DIR = ROOT / "kicad"
MFG_DIR = ROOT / "manufacturing"
GERBER_DIR = MFG_DIR / "gerbers"


def check_sexpr_balanced(text: str, filename: str) -> list[str]:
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
        if not in_str:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    return [f"{filename}: unmatched closing parenthesis"]
    if depth != 0 or in_str:
        return [f"{filename}: unbalanced S-expression (depth={depth}, in_str={in_str})"]
    return []


def verify_schematic(sch_path: Path) -> dict:
    text = sch_path.read_text(encoding="utf-8")
    errors = check_sexpr_balanced(text, sch_path.name)

    # Filter out template single-letter refs inside lib_symbols
    lib_end = text.find("\n  )\n  (symbol (lib_id")
    body = text[lib_end:] if lib_end > 0 else text
    inst_refs = re.findall(r'\(property "Reference" "([^"]+)"', body)
    inst_vals = re.findall(r'\(property "Value" "([^"]+)"', body)
    global_labels = re.findall(r'\(global_label "([^"]+)"', body)
    no_connects = re.findall(r'\(no_connect ', body)

    # ERC checks
    seen = set()
    dup_refs = []
    for r in inst_refs:
        if r in seen:
            dup_refs.append(r)
        seen.add(r)
    if dup_refs:
        errors.append(f"Duplicate schematic references: {dup_refs}")

    if len(inst_refs) != len(inst_vals):
        errors.append(f"Mismatch between references ({len(inst_refs)}) and values ({len(inst_vals)})")

    # Check single-pin floating nets (every signal label must connect >= 2 pins)
    net_counts = defaultdict(int)
    for lbl in global_labels:
        net_counts[lbl] += 1
    floating_nets = [n for n, cnt in net_counts.items() if cnt < 2]
    if floating_nets:
        errors.append(f"Floating single-pin schematic nets (ERC): {floating_nets}")

    # Mandatory subsystem presence
    required_refs = {"U1", "U2", "U3", "U4", "U5", "U6", "U7", "U8", "J1", "J2", "J3", "J4", "RV1", "RV2", "SW1", "SW16", "SW20", "SW21", "LED1", "LED16"}
    missing = sorted(required_refs - set(inst_refs))
    if missing:
        errors.append(f"Missing critical schematic components: {missing}")

    return {
        "file": str(sch_path.relative_to(ROOT)),
        "component_count": len(inst_refs),
        "net_count": len(net_counts),
        "pin_connections": len(global_labels),
        "explicit_no_connects": len(no_connects),
        "erc_errors": len(errors),
        "errors": errors,
    }


def verify_pcb(pcb_path: Path) -> dict:
    text = pcb_path.read_text(encoding="utf-8")
    errors = check_sexpr_balanced(text, pcb_path.name)

    # Parse nets
    nets = dict(re.findall(r'\(net (\d+) "([^"]*)"\)', text))

    # Parse Edge.Cuts segments
    edges = re.findall(
        r'\(gr_line \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\).*?\(layer "Edge\.Cuts"\)',
        text,
    )
    if len(edges) < 4:
        errors.append(f"Board outline has too few Edge.Cuts segments ({len(edges)})")
    else:
        xs = [float(e[0]) for e in edges] + [float(e[2]) for e in edges]
        ys = [float(e[1]) for e in edges] + [float(e[3]) for e in edges]
        bw, bh = max(xs) - min(xs), max(ys) - min(ys)
        if abs(bw - 125.0) > 0.2 or abs(bh - 72.0) > 0.2:
            errors.append(f"Board dimensions {bw:.2f}x{bh:.2f}mm deviate from 125x72mm target")
        # Check closure
        for i in range(len(edges)):
            x2, y2 = float(edges[i][2]), float(edges[i][3])
            nx1, ny1 = float(edges[(i + 1) % len(edges)][0]), float(edges[(i + 1) % len(edges)][1])
            if math.hypot(x2 - nx1, y2 - ny1) > 0.05:
                errors.append(f"Edge.Cuts outline gap at segment {i}")

    # Parse tracks & check min track width >= 0.15 mm and within board bounds
    segs = re.findall(
        r'\(segment \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\) \(width ([-\d.]+)\) \(layer "([^"]+)"\) \(net (\d+)\)',
        text,
    )
    min_width = 999.0
    net_edges: dict[int, list[tuple[tuple[float, float], tuple[float, float]]]] = defaultdict(list)
    for sx1, sy1, sx2, sy2, sw, _, snet in segs:
        x1, y1, x2, y2, w, nid = float(sx1), float(sy1), float(sx2), float(sy2), float(sw), int(snet)
        min_width = min(min_width, w)
        if w < 0.15:
            errors.append(f"Track width {w}mm < 0.15mm minimum DRC rule")
        for px, py in ((x1, y1), (x2, y2)):
            if px < 0.2 or px > 124.8 or py < 0.2 or py > 71.8:
                errors.append(f"Track endpoint ({px},{py}) violates 0.2mm board edge clearance")
        net_edges[nid].append(((round(x1, 2), round(y1, 2)), (round(x2, 2), round(y2, 2))))

    # Parse vias & check min via diameter / drill / annular ring
    vias = re.findall(r'\(via \(at ([-\d.]+) ([-\d.]+)\) \(size ([-\d.]+)\) \(drill ([-\d.]+)\)', text)
    for vx, vy, vsize, vdrill in vias:
        sz, dr = float(vsize), float(vdrill)
        annular = (sz - dr) / 2.0
        if dr < 0.25 or annular < 0.125:
            errors.append(f"Via at ({vx},{vy}) fails DRC: size={sz}, drill={dr}, annular={annular:.3f}")

    # Parse footprints & check all within board bounds and no same-side mechanical courtyard overlaps for large ICs/UI controls
    fp_blocks = text.split("\n  (footprint ")[1:]
    fp_count = len(fp_blocks)
    net_pad_pts: dict[int, set[tuple[float, float]]] = defaultdict(set)
    ui_boxes: list[tuple[str, str, float, float, float, float]] = []

    for blk in fp_blocks:
        m_at = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', blk)
        m_layer = re.search(r'\(layer "([^"]+)"\)', blk)
        m_ref = re.search(r'\(property "Reference" "([^"]+)"', blk)
        if not (m_at and m_layer and m_ref):
            continue
        fx, fy, frot = float(m_at.group(1)), float(m_at.group(2)), float(m_at.group(3) or 0.0)
        flayer, fref = m_layer.group(1), m_ref.group(1)
        if fx < 0 or fx > 125.0 or fy < 0 or fy > 72.0:
            errors.append(f"Component {fref} center ({fx},{fy}) outside board")

        rad = math.radians(frot)
        for pm in re.finditer(r'\(pad "[^"]+" \w+ \w+ \(at ([-\d.]+) ([-\d.]+)\).*?\(net (\d+) "([^"]*)"\)', blk):
            px, py, nid = float(pm.group(1)), float(pm.group(2)), int(pm.group(3))
            if nid > 0:
                ax = round(fx + px * math.cos(rad) - py * math.sin(rad), 2)
                ay = round(fy + px * math.sin(rad) + py * math.cos(rad), 2)
                net_pad_pts[nid].add((ax, ay))

        # Check front-side switches/knobs/jacks don't collide
        if flayer == "F.Cu" and fref.startswith(("SW", "RV", "J", "LED")):
            m_rect = re.search(r'\(fp_rect \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\)', blk)
            if m_rect:
                x0, y0 = fx + float(m_rect.group(1)), fy + float(m_rect.group(2))
                x1, y1 = fx + float(m_rect.group(3)), fy + float(m_rect.group(4))
                ui_boxes.append((fref, flayer, min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))

    # Courtyard collision check on F.Cu controls
    for i in range(len(ui_boxes)):
        r1, _, ax0, ay0, ax1, ay1 = ui_boxes[i]
        for j in range(i + 1, len(ui_boxes)):
            r2, _, bx0, by0, bx1, by1 = ui_boxes[j]
            if ax0 < bx1 - 0.05 and ax1 > bx0 + 0.05 and ay0 < by1 - 0.05 and ay1 > by0 + 0.05:
                errors.append(f"Front courtyard collision between {r1} and {r2}")

    # Verify routing connectivity (BFS per net across track endpoints)
    unrouted_nets = []
    for nid, pads in net_pad_pts.items():
        if len(pads) < 2:
            continue
        adj: dict[tuple[float, float], list[tuple[float, float]]] = defaultdict(list)
        for p1, p2 in net_edges.get(nid, []):
            adj[p1].append(p2)
            adj[p2].append(p1)
        # Snap pads to nearest track node within 0.05mm
        nodes = list(adj.keys())
        if not nodes:
            unrouted_nets.append(nets.get(str(nid), str(nid)))
            continue
        start = nodes[0]
        visited = {start}
        q = [start]
        while q:
            cur = q.pop()
            for nb in adj[cur]:
                if nb not in visited:
                    visited.add(nb)
                    q.append(nb)
        # Check every pad is within 0.05mm of a visited node
        for pad in pads:
            if not any(math.hypot(pad[0] - v[0], pad[1] - v[1]) <= 0.05 for v in visited):
                unrouted_nets.append(nets.get(str(nid), str(nid)))
                break

    if unrouted_nets:
        errors.append(f"Unrouted PCB nets ({len(unrouted_nets)}): {unrouted_nets[:10]}")

    return {
        "file": str(pcb_path.relative_to(ROOT)),
        "board_size_mm": [125.0, 72.0],
        "footprint_count": fp_count,
        "net_count": len(nets) - 1,
        "track_segments": len(segs),
        "via_count": len(vias),
        "min_track_width_mm": min_width,
        "unrouted_nets": len(unrouted_nets),
        "drc_errors": len(errors),
        "errors": errors,
    }


def verify_manufacturing() -> dict:
    errors = []
    expected_gerbers = [
        "pocketsynth-F_Cu.gtl",
        "pocketsynth-B_Cu.gbl",
        "pocketsynth-F_Mask.gts",
        "pocketsynth-B_Mask.gbs",
        "pocketsynth-F_SilkS.gto",
        "pocketsynth-B_SilkS.gbo",
        "pocketsynth-Edge_Cuts.gm1",
        "pocketsynth-PTH.drl",
    ]
    for fname in expected_gerbers:
        p = GERBER_DIR / fname
        if not p.exists() or p.stat().st_size < 100:
            errors.append(f"Missing or empty Gerber/drill file: {fname}")
        else:
            txt = p.read_text(encoding="utf-8")
            if fname.endswith(".drl"):
                if "M48" not in txt or "M30" not in txt:
                    errors.append(f"Invalid Excellon format in {fname}")
            else:
                if "%FSLAX46Y46*%" not in txt or "M02*" not in txt:
                    errors.append(f"Invalid RS-274X header/footer in {fname}")

    zip_path = MFG_DIR / "pocketsynth-gerbers.zip"
    if not zip_path.exists():
        errors.append("Missing pocketsynth-gerbers.zip")
    else:
        with zipfile.ZipFile(zip_path) as zf:
            names = set(zf.namelist())
            for fname in expected_gerbers:
                if fname not in names:
                    errors.append(f"Zip archive missing {fname}")

    bom_rows = list(csv.DictReader((MFG_DIR / "jlcpcb-bom.csv").open(encoding="utf-8")))
    cpl_rows = list(csv.DictReader((MFG_DIR / "jlcpcb-cpl.csv").open(encoding="utf-8")))
    bom_qty = sum(int(r["Quantity"]) for r in bom_rows)
    if bom_qty != len(cpl_rows):
        errors.append(f"BOM total quantity ({bom_qty}) != CPL placement count ({len(cpl_rows)})")

    return {
        "gerber_files": len(expected_gerbers),
        "bom_line_items": len(bom_rows),
        "bom_total_parts": bom_qty,
        "cpl_placements": len(cpl_rows),
        "mfg_errors": len(errors),
        "errors": errors,
    }


def main() -> None:
    sch_res = verify_schematic(KICAD_DIR / "pocketsynth.kicad_sch")
    pcb_res = verify_pcb(KICAD_DIR / "pocketsynth.kicad_pcb")
    mfg_res = verify_manufacturing()

    report = {
        "verifier": "pocketsynth_eda_verifier_v1",
        "native_kicad_cli_available": False,
        "note": "Verified via S-expression schematic ERC, geometric PCB DRC, net-graph routing continuity, and RS-274X/Excellon/BOM/CPL checks. Run `kicad-cli sch erc` and `kicad-cli pcb drc` in KiCad 8/9 before mass fabrication.",
        "schematic": sch_res,
        "pcb": pcb_res,
        "manufacturing": mfg_res,
        "total_errors": sch_res["erc_errors"] + pcb_res["drc_errors"] + mfg_res["mfg_errors"],
    }

    out_path = MFG_DIR / "eda-verification.json"
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if report["total_errors"] > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
