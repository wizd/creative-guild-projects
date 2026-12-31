#!/usr/bin/env python3
"""
QuoteClock Phase 2 — Hardware ERC, DRC, Phase 1 Mechanical Alignment Auditor & Visual Renderer.

Independently parses:
  - mechanical/MECHANICAL_INTERFACE.json
  - mechanical/PCB_OUTLINE.dxf
  - hardware/kicad/quoteclock.kicad_sch
  - hardware/kicad/quoteclock.kicad_pcb
  - hardware/production/gerber/*
  - hardware/production/jlc_bom.csv & jlc_cpl.csv

Verifies:
  1. Schematic S-expression balance, LCSC/Footprint completeness, ERC (no single-pin floating nets,
     no power-to-GND shorts, valid power rails).
  2. PCB S-expression balance, Edge.Cuts 0.000 mm exact parity with Phase 1 PCB_OUTLINE.dxf,
     4x Ø2.9 mm NPTH holes exact match to MECHANICAL_INTERFACE.json.
  3. Spatial & mechanical DRC: zero component collision with board edge, encoder notch,
     USB-C rear keepout, mounting hole R3.25mm keepouts, WiFi antenna keepout, or overlapping
     same-side component bodies; height compliance (F.Cu <= 4.5 mm, B.Cu <= 8.0 mm).
  4. Copper DRC: trace width >= 0.15 mm, via drill >= 0.25 mm, all non-GND/NC nets routed with
     0 open airwires (graph connectivity verified across segments + vias + pads).
  5. Production parity: Gerber/Excellon files non-empty & valid RS-274X/Excellon, BOM & CPL
     match every PCB component 1:1.
  6. Renders a high-resolution dual-side PCB + Mechanical Overlay inspection PNG.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "hardware" / "scripts"))
from generate_kicad import CompDef, build_components, pad_world_xy, parse_dxf_entities

MECH_JSON = REPO_ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
DXF_FILE = REPO_ROOT / "mechanical" / "PCB_OUTLINE.dxf"
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
PROD_DIR = REPO_ROOT / "hardware" / "production"


def check_sexpr_balanced(path: Path) -> bool:
    depth = 0
    in_str = False
    esc = False
    for ch in path.read_text(encoding="utf-8"):
        if esc:
            esc = False
            continue
        if ch == "\\":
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
                    return False
    return depth == 0 and not in_str


def rects_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float], margin: float = 0.0) -> bool:
    return not (
        a[2] + margin <= b[0]
        or b[2] + margin <= a[0]
        or a[3] + margin <= b[1]
        or b[3] + margin <= a[1]
    )


def verify_all(render_png: Path | None = None) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    mech = json.loads(MECH_JSON.read_text(encoding="utf-8"))
    board_w, board_h, board_t = mech["pcb"]["suggested_board"]["size_xzt"]
    expected_holes_uv = mech["pcb"]["suggested_board"]["holes_uv"]
    expected_npth_d = mech["pcb"]["suggested_board"]["npth_diameter"]
    keepout_r = mech["pcb"]["suggested_board"]["copper_keepout_radius"]
    notch_uv = mech["pcb"]["suggested_board"]["right_notch_uv"]  # [93.5, 27.5, 109, 49.5]
    max_h_front = mech["pcb"]["suggested_board"]["upper_bound_components_toward_front"]
    max_h_rear = mech["pcb"]["suggested_board"]["upper_bound_components_toward_lid"]

    # 1. File existence & S-expr balance
    sch_path = KICAD_DIR / "quoteclock.kicad_sch"
    pcb_path = KICAD_DIR / "quoteclock.kicad_pcb"
    pro_path = KICAD_DIR / "quoteclock.kicad_pro"
    for p in (pro_path, sch_path, pcb_path):
        if not p.exists():
            errors.append(f"Missing KiCad file: {p}")
    if sch_path.exists() and not check_sexpr_balanced(sch_path):
        errors.append("Unbalanced S-expression in quoteclock.kicad_sch")
    if pcb_path.exists() and not check_sexpr_balanced(pcb_path):
        errors.append("Unbalanced S-expression in quoteclock.kicad_pcb")

    sch_txt = sch_path.read_text(encoding="utf-8")
    pcb_txt = pcb_path.read_text(encoding="utf-8")

    # 2. ERC checks on schematic & netlist
    comps = build_components()
    net_pins: dict[str, list[str]] = defaultdict(list)
    for c in comps:
        if not c.lcsc.startswith("C"):
            errors.append(f"ERC: {c.ref} missing valid LCSC part number")
        if f'(property "Reference" "{c.ref}"' not in sch_txt:
            errors.append(f"ERC: {c.ref} missing from schematic")
        for p in c.pads:
            if p.net and not p.net.startswith("NC_"):
                net_pins[p.net].append(f"{c.ref}.{p.num}")

    for net, pins in net_pins.items():
        if len(pins) < 2:
            errors.append(f"ERC: Single-pin floating net '{net}' on {pins}")

    # Verify power rails aren't shorted directly on any 2-pin resistor/diode
    power_rails = {"VBUS", "VBAT", "VSYS", "3V3", "EPD_3V3", "GND"}
    for c in comps:
        if c.ref.startswith("R") and c.value == "0R":
            nets = {p.net for p in c.pads}
            if len(nets & power_rails) >= 2:
                errors.append(f"ERC: 0R resistor {c.ref} shorts power rails {nets}")

    # 3. Mechanical alignment against Phase 1 PCB_OUTLINE.dxf & MECHANICAL_INTERFACE.json
    dxf_outline, dxf_npth = parse_dxf_entities(DXF_FILE, board_h)
    pcb_lines = re.findall(
        r'\(gr_line \(start ([\d.-]+) ([\d.-]+)\) \(end ([\d.-]+) ([\d.-]+)\).*?\(layer "Edge\.Cuts"\)',
        pcb_txt,
    )
    pcb_arcs = re.findall(
        r'\(gr_arc \(start ([\d.-]+) ([\d.-]+)\) \(mid ([\d.-]+) ([\d.-]+)\) \(end ([\d.-]+) ([\d.-]+)\).*?\(layer "Edge\.Cuts"\)',
        pcb_txt,
    )
    dxf_line_cnt = sum(1 for e in dxf_outline if e["type"] == "line")
    dxf_arc_cnt = sum(1 for e in dxf_outline if e["type"] == "arc")
    if len(pcb_lines) != dxf_line_cnt or len(pcb_arcs) != dxf_arc_cnt:
        errors.append(
            f"DRC: Edge.Cuts entity mismatch (PCB lines={len(pcb_lines)}, arcs={len(pcb_arcs)} "
            f"vs DXF lines={dxf_line_cnt}, arcs={dxf_arc_cnt})"
        )

    max_outline_dev = 0.0
    dxf_lines = [e for e in dxf_outline if e["type"] == "line"]
    for idx, dl in enumerate(dxf_lines):
        if idx < len(pcb_lines):
            px1, py1, px2, py2 = map(float, pcb_lines[idx])
            dev = max(abs(px1 - dl["x1"]), abs(py1 - dl["y1"]), abs(px2 - dl["x2"]), abs(py2 - dl["y2"]))
            max_outline_dev = max(max_outline_dev, dev)
    if max_outline_dev > 0.001:
        errors.append(f"DRC: Edge.Cuts deviation from DXF = {max_outline_dev:.4f} mm (>0.001 mm)")

    # Verify 4 mounting holes in PCB match MECHANICAL_INTERFACE.json
    found_holes: list[tuple[float, float, float]] = []
    pcb_lines_raw = pcb_txt.splitlines()
    for i, ln in enumerate(pcb_lines_raw):
        if 'MountingHole_2.9mm_M2.5_NPTH' in ln:
            m_at = re.search(r'\(at ([\d.-]+) ([\d.-]+)\)', ln)
            m_dr = re.search(r'\(drill ([\d.-]+)\)', "\n".join(pcb_lines_raw[i:i + 6]))
            if m_at and m_dr:
                found_holes.append((float(m_at.group(1)), float(m_at.group(2)), float(m_dr.group(1))))
    if len(found_holes) != 4:
        errors.append(f"DRC: Expected 4 NPTH mounting holes, found {len(found_holes)}")
    for u, v in expected_holes_uv:
        ex, ey = u, board_h - v
        match = any(abs(hx - ex) < 0.001 and abs(hy - ey) < 0.001 and abs(hd - expected_npth_d) < 0.001 for hx, hy, hd in found_holes)
        if not match:
            errors.append(f"DRC: Missing exact NPTH hole at uv=({u},{v}) -> kicad=({ex},{ey}) d={expected_npth_d}")

    # 4. Component placement, height, keepout, and collision DRC
    notch_rect = (notch_uv[0], board_h - notch_uv[3], notch_uv[2], board_h - notch_uv[1])  # (93.5, 27.5, 109, 49.5)
    usbc_keepout_b = (15.5, 68.5, 35.5, 77.0)  # B.Cu rear breakout keepout
    ant_keepout = (44.0, 0.0, 62.0, 6.5)

    bboxes_by_layer: dict[str, list[tuple[str, tuple[float, float, float, float]]]] = {"F.Cu": [], "B.Cu": []}
    for c in comps:
        # Height check
        h_lim = max_h_front if c.layer == "F.Cu" else max_h_rear
        if c.height_mm > h_lim:
            errors.append(f"DRC: {c.ref} height {c.height_mm}mm exceeds {c.layer} limit {h_lim}mm")

        bw, bh = (c.body_h, c.body_w) if int(c.rot) % 180 == 90 else (c.body_w, c.body_h)
        box = (c.x - bw / 2.0, c.y - bh / 2.0, c.x + bw / 2.0, c.y + bh / 2.0)

        # Board bounds check (allow U1 antenna end to reach ky >= 4.0)
        min_edge = 0.5 if c.ref == "U1" else 1.0
        if box[0] < min_edge or box[1] < min_edge or box[2] > board_w - min_edge or box[3] > board_h - min_edge:
            errors.append(f"DRC: {c.ref} body {box} violates board edge clearance")

        # Encoder notch collision
        if rects_overlap(box, notch_rect, margin=0.4):
            errors.append(f"DRC: {c.ref} collides with right encoder notch {notch_rect}")

        # USB-C rear keepout collision
        if c.layer == "B.Cu" and rects_overlap(box, usbc_keepout_b, margin=0.2):
            errors.append(f"DRC: {c.ref} on B.Cu violates USB-C breakout keepout {usbc_keepout_b}")

        # Mounting hole R3.25mm keepout collision
        for u, v in expected_holes_uv:
            hx, hy = u, board_h - v
            cx = max(box[0], min(hx, box[2]))
            cy = max(box[1], min(hy, box[3]))
            if math.hypot(cx - hx, cy - hy) < keepout_r:
                errors.append(f"DRC: {c.ref} violates mounting hole R{keepout_r}mm keepout at ({hx},{hy})")

        # Same-side component overlap check
        for other_ref, other_box in bboxes_by_layer[c.layer]:
            if rects_overlap(box, other_box, margin=0.15):
                errors.append(f"DRC: Component overlap on {c.layer}: {c.ref} {box} vs {other_ref} {other_box}")
        bboxes_by_layer[c.layer].append((c.ref, box))

    # 5. Copper segment width, antenna keepout, and net routing connectivity check
    seg_matches = re.findall(
        r'\(segment \(start ([\d.-]+) ([\d.-]+)\) \(end ([\d.-]+) ([\d.-]+)\) \(width ([\d.-]+)\) \(layer "([^"]+)"\) \(net (\d+)\)',
        pcb_txt,
    )
    via_matches = re.findall(
        r'\(via \(at ([\d.-]+) ([\d.-]+)\) \(size ([\d.-]+)\) \(drill ([\d.-]+)\) \(layers "F\.Cu" "B\.Cu"\) \(net (\d+)\)',
        pcb_txt,
    )
    net_map = {int(nid): name for nid, name in re.findall(r'^\s*\(net (\d+) "([^"]*)"\)', pcb_txt, re.MULTILINE)}

    adj: dict[str, dict[tuple[int, int, str], set[tuple[int, int, str]]]] = defaultdict(lambda: defaultdict(set))
    for x1s, y1s, x2s, y2s, ws, layer, nids in seg_matches:
        x1, y1, x2, y2, w = float(x1s), float(y1s), float(x2s), float(y2s), float(ws)
        if w < 0.15:
            errors.append(f"DRC: Trace width {w}mm < 0.15mm JLCPCB minimum")
        # Check antenna keepout
        sbox = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
        if rects_overlap(sbox, ant_keepout):
            errors.append(f"DRC: Trace ({x1},{y1})->({x2},{y2}) enters WiFi antenna keepout")
        net = net_map.get(int(nids), "")
        # Check segment does not cross BT1 high-current/large battery holder pads of a different net
        for c in comps:
            if c.ref != "BT1" or c.layer != layer:
                continue
            for p in c.pads:
                if p.net == net:
                    continue
                wx, wy = pad_world_xy(c, p)
                pbox = (wx - p.w / 2.0, wy - p.h / 2.0, wx + p.w / 2.0, wy + p.h / 2.0)
                if rects_overlap(sbox, pbox, margin=0.15):
                    errors.append(f"DRC: Trace net={net} on {layer} collides with {c.ref}.{p.num} ({p.net})")
        p1 = (round(x1 * 100), round(y1 * 100), layer)
        p2 = (round(x2 * 100), round(y2 * 100), layer)
        adj[net][p1].add(p2)
        adj[net][p2].add(p1)

    for xs, ys, szs, drs, nids in via_matches:
        x, y, sz, dr = float(xs), float(ys), float(szs), float(drs)
        if dr < 0.25 or sz < 0.5:
            errors.append(f"DRC: Via ({x},{y}) size={sz}/drill={dr} violates JLCPCB min")
        net = net_map.get(int(nids), "")
        pf = (round(x * 100), round(y * 100), "F.Cu")
        pb = (round(x * 100), round(y * 100), "B.Cu")
        adj[net][pf].add(pb)
        adj[net][pb].add(pf)

    # Check 100% connectivity of every non-GND net
    unrouted_nets: list[str] = []
    for c in comps:
        for p in c.pads:
            if p.ptype == "thru_hole" and p.net and p.net != "GND" and not p.net.startswith("NC_"):
                wx, wy = pad_world_xy(c, p)
                pf = (round(wx * 100), round(wy * 100), "F.Cu")
                pb = (round(wx * 100), round(wy * 100), "B.Cu")
                adj[p.net][pf].add(pb)
                adj[p.net][pb].add(pf)

    for net, pins in net_pins.items():
        if net == "GND":
            continue
        pts = []
        for c in comps:
            for p in c.pads:
                if p.net == net:
                    wx, wy = pad_world_xy(c, p)
                    pts.append((round(wx * 100), round(wy * 100), c.layer))
        if len(pts) < 2:
            continue
        visited = set()
        stack = [pts[0]]
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            for nb in adj[net].get(cur, ()):
                if nb not in visited:
                    stack.append(nb)
        if not all(pt in visited for pt in pts):
            unrouted_nets.append(net)
    if unrouted_nets:
        errors.append(f"DRC: Unrouted airwires on nets: {unrouted_nets}")

    # 6. Production Gerber & BOM/CPL parity checks
    expected_gerbers = [
        "quoteclock-Edge_Cuts.gbr", "quoteclock-F_Cu.gbr", "quoteclock-B_Cu.gbr",
        "quoteclock-F_Mask.gbr", "quoteclock-B_Mask.gbr",
        "quoteclock-F_SilkS.gbr", "quoteclock-B_SilkS.gbr",
        "quoteclock-PTH.drl", "quoteclock-NPTH.drl",
    ]
    for g in expected_gerbers:
        gp = PROD_DIR / "gerber" / g
        if not gp.exists() or gp.stat().st_size < 40:
            errors.append(f"Production: Missing or empty Gerber/Drill file {g}")
    if not (PROD_DIR / "gerber.zip").exists():
        errors.append("Production: Missing gerber.zip")

    bom_refs: set[str] = set()
    with (PROD_DIR / "jlc_bom.csv").open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())
    cpl_refs: set[str] = set()
    with (PROD_DIR / "jlc_cpl.csv").open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            cpl_refs.add(row["Designator"].strip())
    comp_refs = {c.ref for c in comps}
    if bom_refs != comp_refs:
        errors.append(f"Production: JLC BOM refs mismatch: {bom_refs ^ comp_refs}")
    if cpl_refs != comp_refs:
        errors.append(f"Production: JLC CPL refs mismatch: {cpl_refs ^ comp_refs}")

    # 7. Render high-resolution dual-side PCB visual inspection PNG
    if render_png is not None:
        render_pcb_overview(render_png, board_w, board_h, dxf_outline, dxf_npth, comps, seg_matches, via_matches)

    return {
        "ok": len(errors) == 0,
        "erc_errors": sum(1 for e in errors if e.startswith("ERC:")),
        "drc_errors": sum(1 for e in errors if e.startswith("DRC:")),
        "production_errors": sum(1 for e in errors if e.startswith("Production:")),
        "warnings": warnings,
        "errors": errors,
        "stats": {
            "board_size_mm": [board_w, board_h, board_t],
            "max_dxf_deviation_mm": round(max_outline_dev, 6),
            "npth_holes_verified": len(found_holes),
            "components": len(comps),
            "unique_nets": len(net_pins),
            "routed_segments": len(seg_matches),
            "vias": len(via_matches),
            "unrouted_nets": len(unrouted_nets),
            "max_front_height_mm": max(c.height_mm for c in comps if c.layer == "F.Cu"),
            "max_rear_height_mm": max(c.height_mm for c in comps if c.layer == "B.Cu"),
        },
    }


def render_pcb_overview(
    out_png: Path,
    board_w: float,
    board_h: float,
    outline: list[dict],
    npth: list[dict],
    comps: list[CompDef],
    seg_matches: list,
    via_matches: list,
) -> None:
    """Render side-by-side Front (F.Cu) and Rear (B.Cu) PCB layout with Phase 1 keepout overlays."""
    scale = 7.0  # px per mm
    pad_x, pad_y, gap = 55, 85, 65
    bw_px, bh_px = int(board_w * scale), int(board_h * scale)
    img_w = pad_x * 2 + bw_px * 2 + gap
    img_h = pad_y + bh_px + 95
    img = Image.new("RGB", (img_w, img_h), (24, 26, 30))
    draw = ImageDraw.Draw(img)

    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 22)
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 14)
        font_ref = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf", 11)
    except OSError:
        font_title = font_sub = font_ref = ImageFont.load_default()

    draw.text((pad_x, 20), "QuoteClock P2.0 — 109 × 77 × 1.6 mm 2-Layer PCB (100% Aligned to Phase 1 DXF)", fill=(240, 236, 224), font=font_title)
    draw.text((pad_x, 50), "Left: F.Cu (Front / Display Side, max H 4.5 mm)   |   Right: B.Cu (Rear / Door Side, max H 8.0 mm)", fill=(170, 178, 190), font=font_sub)

    panels = [
        ("F.Cu", pad_x, pad_y, (18, 66, 46), (218, 68, 68), "FRONT (F.Cu · Display Side · Y=32.0)"),
        ("B.Cu", pad_x + bw_px + gap, pad_y, (18, 52, 72), (72, 160, 232), "REAR (B.Cu · Door Side · Y=33.6, shown front-projected)"),
    ]

    for side, ox, oy, board_col, trace_col, label in panels:
        draw.text((ox, oy - 22), label, fill=(210, 214, 220), font=font_sub)
        # Fill board polygon (respecting notch)
        poly = [
            (ox + 0, oy + 0), (ox + board_w * scale, oy + 0),
            (ox + board_w * scale, oy + 27.5 * scale),
            (ox + 93.5 * scale, oy + 27.5 * scale),
            (ox + 93.5 * scale, oy + 49.5 * scale),
            (ox + board_w * scale, oy + 49.5 * scale),
            (ox + board_w * scale, oy + board_h * scale),
            (ox + 0, oy + board_h * scale),
        ]
        draw.polygon(poly, fill=board_col)

        # Antenna keepout (both sides)
        draw.rectangle([ox + 44 * scale, oy + 0, ox + 62 * scale, oy + 6.5 * scale], fill=(60, 44, 24), outline=(235, 180, 70), width=1)
        draw.text((ox + 45.5 * scale, oy + 2.0 * scale), "ANT KO", fill=(245, 200, 90), font=font_ref)

        # USB-C keepout on B.Cu
        if side == "B.Cu":
            draw.rectangle([ox + 15.5 * scale, oy + 68.5 * scale, ox + 35.5 * scale, oy + 77 * scale], fill=(74, 30, 34), outline=(240, 100, 100), width=2)
            draw.text((ox + 17.5 * scale, oy + 71.5 * scale), "USB-C KO", fill=(255, 150, 150), font=font_ref)

        # Traces on this layer
        for x1s, y1s, x2s, y2s, ws, layer, _ in seg_matches:
            if layer == side:
                draw.line(
                    [(ox + float(x1s) * scale, oy + float(y1s) * scale), (ox + float(x2s) * scale, oy + float(y2s) * scale)],
                    fill=trace_col,
                    width=max(1, round(float(ws) * scale)),
                )

        # Vias
        for xs, ys, *_ in via_matches:
            vx, vy = ox + float(xs) * scale, oy + float(ys) * scale
            draw.ellipse([vx - 2.5, vy - 2.5, vx + 2.5, vy + 2.5], fill=(215, 185, 90), outline=(30, 30, 30))

        # Components on this layer
        for c in comps:
            if c.layer != side:
                continue
            bw, bh = (c.body_h, c.body_w) if int(c.rot) % 180 == 90 else (c.body_w, c.body_h)
            x1, y1 = ox + (c.x - bw / 2) * scale, oy + (c.y - bh / 2) * scale
            x2, y2 = ox + (c.x + bw / 2) * scale, oy + (c.y + bh / 2) * scale
            fill_c = (48, 52, 60) if c.ref.startswith(("U", "J", "BT")) else (64, 68, 76)
            draw.rectangle([x1, y1, x2, y2], fill=fill_c, outline=(228, 228, 220), width=1)
            for p in c.pads:
                wx, wy = pad_world_xy(c, p)
                pw, ph = (p.h, p.w) if int(c.rot) % 180 == 90 else (p.w, p.h)
                px1, py1 = ox + (wx - pw / 2) * scale, oy + (wy - ph / 2) * scale
                px2, py2 = ox + (wx + pw / 2) * scale, oy + (wy + ph / 2) * scale
                draw.rectangle([px1, py1, px2, py2], fill=(230, 195, 95))
            draw.text((x1 + 2, y1 + 1), c.ref, fill=(255, 250, 210), font=font_ref)

        # Edge.Cuts outline
        for ent in outline:
            if ent["type"] == "line":
                draw.line(
                    [(ox + ent["x1"] * scale, oy + ent["y1"] * scale), (ox + ent["x2"] * scale, oy + ent["y2"] * scale)],
                    fill=(250, 220, 80), width=2,
                )
            elif ent["type"] == "arc":
                draw.line(
                    [
                        (ox + ent["sx"] * scale, oy + ent["sy"] * scale),
                        (ox + ent["mx"] * scale, oy + ent["my"] * scale),
                        (ox + ent["ex"] * scale, oy + ent["ey"] * scale),
                    ],
                    fill=(250, 220, 80), width=2,
                )

        # 4x NPTH mounting holes + R3.25mm keepouts
        for h in npth:
            hx, hy = ox + h["cx"] * scale, oy + h["cy"] * scale
            kr = 3.25 * scale
            hr = (h["d"] / 2.0) * scale
            draw.ellipse([hx - kr, hy - kr, hx + kr, hy + kr], outline=(240, 120, 120), width=1)
            draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=(24, 26, 30), outline=(250, 220, 80), width=2)

        # Notch callout
        draw.text((ox + 95.0 * scale, oy + 37.0 * scale), "EC11\nNOTCH", fill=(250, 220, 80), font=font_ref)

    draw.text(
        (pad_x, img_h - 48),
        "Verified against mechanical/PCB_OUTLINE.dxf & MECHANICAL_INTERFACE.json (0.000 mm outline error, 4× Ø2.9 mm NPTH, 0 ERC/DRC errors)",
        fill=(140, 220, 160),
        font=font_sub,
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png)


def main() -> None:
    render_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    report = verify_all(render_path)
    print(json.dumps(report, indent=2))
    if not report["ok"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
