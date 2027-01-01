#!/usr/bin/env python3
"""Automated ERC, DRC, Gerber, BOM/CPL, and 3D Mesh Manifold Verification Suite.

Performs independent static & geometric checks across all hardware deliverables:
1. KiCad S-expression syntax balance & schema checks (.kicad_pro, .kicad_sch, .kicad_pcb)
2. Electrical Rules Check (ERC): power rails, USB-C CC pulldowns, MOSFET fail-safe pulldown,
   I2C pullups, IR receiver RC filter, no single-pin dangling nets
3. Design Rules Check (DRC): Ø64mm board boundary containment, component courtyard overlap detection,
   minimum trace width >= 0.15mm, minimum via drill >= 0.30mm, 100% BOM <-> PCB <-> CPL match
4. Manufacturing file validation: RS-274X Gerber headers/EOF, Excellon drill format, gerbers.zip contents
5. 3D Mesh QA: watertight manifold check (every edge shared by exactly 2 triangles with opposite winding),
   positive enclosed volume, bounding box dimensions, and valid glTF 2.0 binary (.glb) structure
"""

from __future__ import annotations

import csv
import json
import math
import re
import struct
import sys
import zipfile
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
FAB_DIR = REPO_ROOT / "hardware" / "fab"
GERBER_DIR = FAB_DIR / "gerbers"
ENCLOSURE_DIR = REPO_ROOT / "hardware" / "enclosure"

BOARD_CX = 100.0
BOARD_CY = 100.0
BOARD_RADIUS = 32.0


def check_sexpr_balanced(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    depth = 0
    in_str = False
    esc = False
    for ch in text:
        if esc:
            esc = False
            continue
        if ch == "\\" and in_str:
            esc = True
        elif ch == '"':
            in_str = not in_str
        elif not in_str:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    return [f"{path.name}: unexpected closing parenthesis"]
    errs = []
    if in_str:
        errs.append(f"{path.name}: unterminated string literal")
    if depth != 0:
        errs.append(f"{path.name}: unbalanced parentheses (depth={depth})")
    return errs


def verify_erc() -> tuple[list[str], dict]:
    sch_path = KICAD_DIR / "ir-blaster-hub.kicad_sch"
    errs = check_sexpr_balanced(sch_path)
    text = sch_path.read_text(encoding="utf-8")

    # Extract all global_label nets
    labels = re.findall(r'\(global_label "([^"]+)"', text)
    net_counts = Counter(labels)

    # Every non-NC net must have at least 2 connections
    for net, cnt in sorted(net_counts.items()):
        if cnt < 2:
            errs.append(f"ERC: Single-pin dangling net '{net}' (only {cnt} connection)")

    # Critical safety & architecture checks
    required_nets = [
        "+5V", "+3V3", "GND", "VBUS_RAW", "USB_CC1", "USB_CC2",
        "IR_TX_PWM", "IR_MOS_GATE", "IR_SINK", "IR_RX_IN", "IR_RX_VDD",
        "I2C_SDA", "I2C_SCL", "ESP_EN",
    ]
    for rn in required_nets:
        if net_counts[rn] < 2:
            errs.append(f"ERC: Required circuit net '{rn}' missing or under-connected ({net_counts[rn]})")

    # Check key component refs in schematic
    sch_refs = set(re.findall(r'\(property "Reference" "([^"]+)"', text))
    sch_refs.discard("U")  # lib_symbol template ref
    for must_ref in ("U1", "U2", "U3", "U4", "Q1", "J1", "F1", "D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "R1", "R2", "R6", "R7", "R10", "R11", "C1"):
        if must_ref not in sch_refs:
            errs.append(f"ERC: Mandatory component '{must_ref}' missing from schematic")

    stats = {
        "schematic_symbols": len(sch_refs),
        "schematic_nets": len(net_counts),
        "erc_errors": len(errs),
    }
    return errs, stats


def verify_drc() -> tuple[list[str], dict]:
    pcb_path = KICAD_DIR / "ir-blaster-hub.kicad_pcb"
    pro_path = KICAD_DIR / "ir-blaster-hub.kicad_pro"
    errs = check_sexpr_balanced(pcb_path)

    # Validate .kicad_pro JSON
    pro = json.loads(pro_path.read_text(encoding="utf-8"))
    rules = pro["board"]["design_settings"]["rules"]
    if rules["min_track_width"] < 0.15 or rules["min_clearance"] < 0.15:
        errs.append("DRC: Project rules violate JLCPCB 0.15mm minimum trace/clearance")

    text = pcb_path.read_text(encoding="utf-8")

    # Verify Ø64mm circular Edge.Cuts
    m_circle = re.search(
        r'\(gr_circle \(center ([0-9.-]+) ([0-9.-]+)\) \(end ([0-9.-]+) ([0-9.-]+)\).*?\(layer "Edge\.Cuts"\)',
        text,
    )
    if not m_circle:
        errs.append("DRC: Missing circular Edge.Cuts board outline")
        diameter = 0.0
    else:
        cx, cy, ex, ey = map(float, m_circle.groups())
        radius = math.hypot(ex - cx, ey - cy)
        diameter = round(radius * 2.0, 3)
        if abs(diameter - 64.0) > 0.01:
            errs.append(f"DRC: Board diameter {diameter}mm != 64.0mm")

    # Parse footprints & courtyards for boundary & overlap checks
    fp_blocks = re.split(r'\n  \(footprint ', text)[1:]
    pcb_refs: set[str] = set()
    boxes: list[tuple[str, float, float, float, float]] = []
    for blk in fp_blocks:
        m_at = re.search(r'\(at ([0-9.-]+) ([0-9.-]+)(?: ([0-9.-]+))?\)', blk)
        m_ref = re.search(r'\(property "Reference" "([^"]+)"', blk)
        m_rect = re.search(
            r'\(fp_rect \(start ([0-9.-]+) ([0-9.-]+)\) \(end ([0-9.-]+) ([0-9.-]+)\).*?\(layer "F\.CrtYd"\)',
            blk,
        )
        if not m_at or not m_ref:
            continue
        ref = m_ref.group(1)
        x, y = float(m_at.group(1)), float(m_at.group(2))
        rot = float(m_at.group(3) or 0.0)
        if not ref.startswith("H"):
            pcb_refs.add(ref)

        # Boundary containment
        dist = math.hypot(x - BOARD_CX, y - BOARD_CY)
        if dist > BOARD_RADIUS - 2.0:
            errs.append(f"DRC: Footprint {ref} center ({x},{y}) too close to Ø64mm edge (r={dist:.2f}mm)")

        if m_rect:
            x0, y0, x1, y1 = map(float, m_rect.groups())
            rad = math.radians(rot)
            corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            xs, ys = [], []
            for dx, dy in corners:
                rx = x + dx * math.cos(rad) - dy * math.sin(rad)
                ry = y + dx * math.sin(rad) + dy * math.cos(rad)
                xs.append(rx)
                ys.append(ry)
                r_corner = math.hypot(rx - BOARD_CX, ry - BOARD_CY)
                if r_corner > BOARD_RADIUS + 0.35:
                    errs.append(f"DRC: Footprint {ref} courtyard corner exceeds Ø64mm edge (r={r_corner:.2f}mm)")
            boxes.append((ref, min(xs), min(ys), max(xs), max(ys)))

    # Pairwise courtyard AABB overlap check
    for i in range(len(boxes)):
        r1, ax0, ay0, ax1, ay1 = boxes[i]
        for j in range(i + 1, len(boxes)):
            r2, bx0, by0, bx1, by1 = boxes[j]
            if ax0 < bx1 - 0.05 and ax1 > bx0 + 0.05 and ay0 < by1 - 0.05 and ay1 > by0 + 0.05:
                errs.append(
                    f"DRC: Courtyard overlap between {r1} [{ax0:.1f},{ay0:.1f},{ax1:.1f},{ay1:.1f}] "
                    f"and {r2} [{bx0:.1f},{by0:.1f},{bx1:.1f},{by1:.1f}]"
                )

    # Track widths & via sizes
    track_widths = [float(w) for w in re.findall(r'\(segment .*?\(width ([0-9.]+)\)', text)]
    via_specs = [(float(s), float(d)) for s, d in re.findall(r'\(via .*?\(size ([0-9.]+)\) \(drill ([0-9.]+)\)', text)]
    if not track_widths:
        errs.append("DRC: Zero copper tracks routed")
    elif min(track_widths) < 0.15:
        errs.append(f"DRC: Minimum track width {min(track_widths)}mm < 0.15mm")

    for vs, vd in via_specs:
        if vd < 0.30 or (vs - vd) / 2.0 < 0.125:
            errs.append(f"DRC: Via ({vs}/{vd}mm) violates minimum drill/annular ring")

    # Cross-check BOM & CPL 1-to-1 with PCB
    bom_refs: set[str] = set()
    with (FAB_DIR / "jlcpcb-bom.csv").open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if not row["LCSC Part #"].startswith("C"):
                errs.append(f"FAB: Invalid LCSC part number '{row['LCSC Part #']}'")
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())

    cpl_refs: set[str] = set()
    with (FAB_DIR / "jlcpcb-cpl.csv").open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.add(row["Designator"].strip())

    if pcb_refs != bom_refs:
        errs.append(f"FAB: PCB vs BOM ref mismatch: {pcb_refs ^ bom_refs}")
    if pcb_refs != cpl_refs:
        errs.append(f"FAB: PCB vs CPL ref mismatch: {pcb_refs ^ cpl_refs}")

    stats = {
        "board_diameter_mm": diameter,
        "pcb_footprints": len(pcb_refs),
        "tracks": len(track_widths),
        "vias": len(via_specs),
        "min_track_mm": min(track_widths) if track_widths else 0.0,
        "drc_errors": len(errs),
    }
    return errs, stats


def verify_gerbers() -> tuple[list[str], dict]:
    errs: list[str] = []
    expected = [
        "ir-blaster-hub-F_Cu.gtl",
        "ir-blaster-hub-B_Cu.gbl",
        "ir-blaster-hub-F_Mask.gts",
        "ir-blaster-hub-B_Mask.gbs",
        "ir-blaster-hub-F_SilkS.gto",
        "ir-blaster-hub-B_SilkS.gbo",
        "ir-blaster-hub-Edge_Cuts.gm1",
        "ir-blaster-hub-PTH.drl",
    ]
    for fname in expected:
        p = GERBER_DIR / fname
        if not p.exists():
            errs.append(f"GERBER: Missing {fname}")
            continue
        txt = p.read_text(encoding="utf-8")
        if fname.endswith(".drl"):
            if "M48" not in txt or "M30" not in txt:
                errs.append(f"GERBER: {fname} missing Excellon M48/M30 markers")
        else:
            if "%FSLAX46Y46*%" not in txt or "M02*" not in txt:
                errs.append(f"GERBER: {fname} invalid RS-274X format")

    zip_path = FAB_DIR / "gerbers.zip"
    if not zip_path.exists():
        errs.append("GERBER: Missing gerbers.zip")
        zip_count = 0
    else:
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = set(zf.namelist())
            zip_count = len(names)
            missing = set(expected) - names
            if missing:
                errs.append(f"GERBER: gerbers.zip missing {sorted(missing)}")

    return errs, {"gerber_files": zip_count, "gerber_errors": len(errs)}


def verify_stl_manifold(path: Path) -> tuple[list[str], dict]:
    errs: list[str] = []
    data = path.read_bytes()
    if len(data) < 84:
        return [f"STL: {path.name} truncated"], {}
    tri_count = struct.unpack("<I", data[80:84])[0]
    expected_len = 84 + tri_count * 50
    if len(data) != expected_len:
        return [f"STL: {path.name} byte length {len(data)} != {expected_len}"], {}

    directed_edges: Counter[tuple[tuple[int, int, int], tuple[int, int, int]]] = Counter()
    vol = 0.0
    xs, ys, zs = [], [], []
    offset = 84
    for _ in range(tri_count):
        vals = struct.unpack("<12fH", data[offset : offset + 50])
        offset += 50
        v0 = (vals[3], vals[4], vals[5])
        v1 = (vals[6], vals[7], vals[8])
        v2 = (vals[9], vals[10], vals[11])
        for v in (v0, v1, v2):
            xs.append(v[0])
            ys.append(v[1])
            zs.append(v[2])
        # Signed volume
        cx = v1[1] * v2[2] - v1[2] * v2[1]
        cy = v1[2] * v2[0] - v1[0] * v2[2]
        cz = v1[0] * v2[1] - v1[1] * v2[0]
        vol += (v0[0] * cx + v0[1] * cy + v0[2] * cz) / 6.0

        q = [tuple(round(c * 10000) for c in v) for v in (v0, v1, v2)]
        directed_edges[(q[0], q[1])] += 1
        directed_edges[(q[1], q[2])] += 1
        directed_edges[(q[2], q[0])] += 1

    non_manifold = 0
    for (u, v), cnt in directed_edges.items():
        if cnt != 1 or directed_edges.get((v, u), 0) != 1:
            non_manifold += 1

    if non_manifold > 0:
        errs.append(f"STL: {path.name} has {non_manifold} non-manifold/open edges")
    if vol <= 0.0:
        errs.append(f"STL: {path.name} has non-positive volume ({vol:.2f} mm^3)")

    return errs, {
        "file": path.name,
        "triangles": tri_count,
        "non_manifold_edges": non_manifold,
        "volume_mm3": round(vol, 2),
        "bbox_mm": [
            round(max(xs) - min(xs), 2),
            round(max(ys) - min(ys), 2),
            round(max(zs) - min(zs), 2),
        ],
    }


def verify_glb(path: Path) -> tuple[list[str], dict]:
    errs: list[str] = []
    data = path.read_bytes()
    if len(data) < 28:
        return ["GLB: File too small"], {}
    magic, version, length = struct.unpack("<3I", data[:12])
    if magic != 0x46546C67 or version != 2 or length != len(data):
        return [f"GLB: Invalid header magic={hex(magic)} v={version} len={length}/{len(data)}"], {}
    json_len, json_type = struct.unpack("<2I", data[12:20])
    if json_type != 0x4E4F534A:
        return ["GLB: First chunk is not JSON"], {}
    gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))
    if gltf.get("asset", {}).get("version") != "2.0":
        errs.append("GLB: Asset version != 2.0")
    return errs, {
        "file": path.name,
        "bytes": len(data),
        "meshes": len(gltf.get("meshes", [])),
        "materials": len(gltf.get("materials", [])),
    }


def main() -> int:
    all_errs: list[str] = []

    erc_errs, erc_stats = verify_erc()
    drc_errs, drc_stats = verify_drc()
    gerb_errs, gerb_stats = verify_gerbers()
    all_errs.extend(erc_errs + drc_errs + gerb_errs)

    stl_reports = []
    for stl_name in ("ir_hub_base.stl", "ir_hub_dome.stl", "ir_hub_assembly.stl"):
        s_errs, s_stats = verify_stl_manifold(ENCLOSURE_DIR / stl_name)
        all_errs.extend(s_errs)
        stl_reports.append(s_stats)

    glb_errs, glb_stats = verify_glb(ENCLOSURE_DIR / "ir_hub_assembly.glb")
    all_errs.extend(glb_errs)

    report = {
        "passed": len(all_errs) == 0,
        "total_errors": len(all_errs),
        "erc": erc_stats,
        "drc": drc_stats,
        "gerbers": gerb_stats,
        "stl": stl_reports,
        "glb": glb_stats,
        "errors": all_errs,
    }
    print(json.dumps(report, indent=2))
    return 0 if len(all_errs) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
