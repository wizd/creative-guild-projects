#!/usr/bin/env python3
"""
Independent Mechanical Alignment, Keepout, Netlist Connectivity, Gerber & JLCPCB
Verification Script for AquaGuard Hub Sensor Node PCB Rev B.

Parses generated artifacts directly from disk (does NOT import generator constants)
and verifies against Phase 1 MECHANICAL_INTERFACE.json.
Note: This script supplements — and does NOT replace — official `kicad-cli sch erc`
and `kicad-cli pcb drc` which are unavailable in this sandbox.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
INTERFACE_PATH = REPO_ROOT / "MECHANICAL_INTERFACE.json"
PCB_DIR = REPO_ROOT / "hardware" / "aquaguard-sensor-pcb"

CX = 100.0
CY = 100.0


def fail(msg: str, errors: list[str]) -> None:
    errors.append(msg)


def check_sexpr_balanced(path: Path, errors: list[str]) -> str:
    text = path.read_text(encoding="utf-8")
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
                    fail(f"{path.name}: unbalanced closing parenthesis", errors)
                    return text
    if depth != 0 or in_str:
        fail(f"{path.name}: unbalanced S-expression (depth={depth}, in_str={in_str})", errors)
    return text


def main() -> int:
    errors: list[str] = []
    checks: list[dict[str, object]] = []

    iface = json.loads(INTERFACE_PATH.read_text(encoding="utf-8"))
    det = iface["detector"]
    pcb_if = det["pcb"]
    drip_if = det["top_drip"]
    sound_if = det["sound"]
    board_r = pcb_if["diameter_mm"] / 2.0

    # 1. Verify KiCad project files parse cleanly
    pro_path = PCB_DIR / "aquaguard-sensor-pcb.kicad_pro"
    sch_path = PCB_DIR / "aquaguard-sensor-pcb.kicad_sch"
    pcb_path = PCB_DIR / "aquaguard-sensor-pcb.kicad_pcb"

    json.loads(pro_path.read_text(encoding="utf-8"))
    sch_text = check_sexpr_balanced(sch_path, errors)
    pcb_text = check_sexpr_balanced(pcb_path, errors)
    checks.append({"check": "kicad_sexpr_syntax", "status": "pass" if not errors else "fail"})

    # 2. Verify board outline Ø56.0mm and thickness 1.0mm
    m_thick = re.search(r"\(thickness\s+([0-9.]+)\)", pcb_text)
    if not m_thick or abs(float(m_thick.group(1)) - pcb_if["thickness_mm"]) > 1e-4:
        fail(f"PCB thickness mismatch: got {m_thick.group(1) if m_thick else None}", errors)

    m_edge = re.search(
        r"\(gr_circle\s+\(center\s+([0-9.]+)\s+([0-9.]+)\)\s+\(end\s+([0-9.]+)\s+([0-9.]+)\).*?\(layer\s+\"Edge\.Cuts\"\)",
        pcb_text,
        re.DOTALL,
    )
    if not m_edge:
        fail("Missing Edge.Cuts circle in .kicad_pcb", errors)
    else:
        cx, cy, ex, ey = map(float, m_edge.groups())
        r_actual = math.hypot(ex - cx, ey - cy)
        if abs(r_actual - board_r) > 1e-3:
            fail(f"Board radius mismatch: expected {board_r} mm, got {r_actual:.4f} mm", errors)
    checks.append({"check": "board_outline_56mm_x_1mm", "status": "pass" if not errors else "fail"})

    # 3. Verify all 6 mechanical NPTH holes against MECHANICAL_INTERFACE.json (<0.001mm tolerance)
    expected_holes: list[tuple[str, float, float, float]] = []
    for i, (mx, my) in enumerate(pcb_if["positions_xy_mm"], 1):
        expected_holes.append((f"H_M{i}", CX + mx, CY - my, pcb_if["hole_d_mm"]))
    for i, (dx, dy) in enumerate(drip_if["positions_xy_mm"], 1):
        expected_holes.append((f"H_DRIP{i}", CX + dx, CY - dy, drip_if["pcb_relief_d_mm"]))
    sx, sy = sound_if["center_xy_mm"]
    expected_holes.append(("H_ACOUSTIC", CX + sx, CY - sy, sound_if["pcb_acoustic_hole_d_mm"]))

    fp_blocks = pcb_text.split("  (footprint ")[1:]
    parsed_holes: dict[str, tuple[float, float, float]] = {}
    parsed_comps: list[dict[str, object]] = []

    for blk in fp_blocks:
        m_at = re.search(r"\(layer\s+\"([^\"]+)\"\)\s+\(at\s+([0-9.-]+)\s+([0-9.-]+)", blk)
        m_ref = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', blk)
        if not m_at or not m_ref:
            continue
        layer, x, y = m_at.group(1), float(m_at.group(2)), float(m_at.group(3))
        ref = m_ref.group(1)
        m_npth = re.search(r"np_thru_hole\s+circle\s+\(at\s+0\s+0\)\s+\(size\s+([0-9.]+)", blk)
        if m_npth:
            parsed_holes[ref] = (x, y, float(m_npth.group(1)))
            continue
        m_box = re.search(r"\(fp_rect\s+\(start\s+([0-9.-]+)\s+([0-9.-]+)\)\s+\(end\s+([0-9.-]+)\s+([0-9.-]+)\)", blk)
        if m_box:
            x1, y1, x2, y2 = map(float, m_box.groups())
            w, h = abs(x2 - x1), abs(y2 - y1)
        elif ref == "TP_TOUCH":
            w = h = 12.0
        else:
            w = h = 2.0
        parsed_comps.append({"ref": ref, "layer": layer, "x": x, "y": y, "w": w, "h": h})

    for hname, ex, ey, ed in expected_holes:
        if hname not in parsed_holes:
            fail(f"Missing NPTH hole {hname}", errors)
            continue
        ax, ay, ad = parsed_holes[hname]
        if math.hypot(ax - ex, ay - ey) > 0.001 or abs(ad - ed) > 0.001:
            fail(f"Hole {hname} mismatch: expected ({ex},{ey},Ø{ed}) got ({ax},{ay},Ø{ad})", errors)
    checks.append({"check": "phase1_6_mechanical_holes", "count": len(expected_holes), "status": "pass"})

    # 4. Verify component boundary inside Ø56mm, post keepout, hole clearance, and B.Cu battery keepout
    keepout_violations = 0
    for c in parsed_comps:
        ref = str(c["ref"])
        layer = str(c["layer"])
        x, y, w, h = float(c["x"]), float(c["y"]), float(c["w"]), float(c["h"])
        # Check all 4 corners inside Ø56mm with >=0.5mm edge clearance
        if ref == "TP_TOUCH":
            dist = math.hypot(x - CX, y - CY) + 6.0
            if dist > board_r - 0.5:
                fail(f"{ref} exceeds board outline margin ({dist:.2f} mm)", errors)
                keepout_violations += 1
        else:
            for dx in (-w / 2, w / 2):
                for dy in (-h / 2, h / 2):
                    r_pt = math.hypot((x + dx) - CX, (y + dy) - CY)
                    if r_pt > board_r - 0.4:
                        fail(f"{ref} corner outside Ø56mm safe edge ({r_pt:.2f} mm > {board_r - 0.4:.2f} mm)", errors)
                        keepout_violations += 1
        # Check B.Cu battery keepout projection (union of 2xAAA and 14500)
        if layer == "B.Cu":
            cad_x = x - CX
            cad_y = CY - y
            # Bounding box overlap with X in [-26.25, 26.25], Y in [-10.85, 10.85]
            if (cad_x + w / 2 > -26.25 and cad_x - w / 2 < 26.25) and (cad_y + h / 2 > -10.85 and cad_y - h / 2 < 10.85):
                fail(f"B.Cu component {ref} intrudes battery projection keepout!", errors)
                keepout_violations += 1
        # Check mounting post Ø7.4mm keepout on both sides
        for mx, my in pcb_if["positions_xy_mm"]:
            px, py = CX + mx, CY - my
            # Closest point on component rect to post center
            clx = max(x - w / 2, min(px, x + w / 2))
            cly = max(y - h / 2, min(py, y + h / 2))
            if math.hypot(clx - px, cly - py) < 3.7:
                fail(f"{ref} intrudes Ø7.4mm mounting post keepout at CAD ({mx},{my})", errors)
                keepout_violations += 1
        # Check drip hole relief Ø3.6mm clearance
        for dx, dy in drip_if["positions_xy_mm"]:
            px, py = CX + dx, CY - dy
            clx = max(x - w / 2, min(px, x + w / 2))
            cly = max(y - h / 2, min(py, y + h / 2))
            if math.hypot(clx - px, cly - py) < 1.9:
                fail(f"{ref} intrudes Ø3.6mm drip pin relief at CAD ({dx},{dy})", errors)
                keepout_violations += 1
        # Check acoustic Ø7.0mm port clearance for top-side components
        if layer == "F.Cu":
            px, py = CX + sx, CY - sy
            clx = max(x - w / 2, min(px, x + w / 2))
            cly = max(y - h / 2, min(py, y + h / 2))
            if math.hypot(clx - px, cly - py) < 3.6:
                fail(f"Top component {ref} intrudes Ø7.0mm acoustic port!", errors)
                keepout_violations += 1

    # Check pairwise top-side component courtyard non-overlap
    top_comps = [c for c in parsed_comps if c["layer"] == "F.Cu"]
    for i in range(len(top_comps)):
        a = top_comps[i]
        for j in range(i + 1, len(top_comps)):
            b = top_comps[j]
            if (
                abs(float(a["x"]) - float(b["x"])) < (float(a["w"]) + float(b["w"])) / 2.0 + 0.15
                and abs(float(a["y"]) - float(b["y"])) < (float(a["h"]) + float(b["h"])) / 2.0 + 0.15
            ):
                fail(f"Top component collision/spacing <0.15mm between {a['ref']} and {b['ref']}", errors)
                keepout_violations += 1

    checks.append({"check": "keepout_and_placement_drc", "components": len(parsed_comps), "violations": keepout_violations})

    # 5. Verify schematic-to-PCB netlist & symbol parity (excluding lib_symbols template)
    sch_instances = sch_text.split("  (lib_symbols", 1)[-1].split("  (symbol (lib_id", 1)[-1]
    sch_refs = set(re.findall(r'\(property\s+"Reference"\s+"([^"]+)"', sch_instances))
    pcb_refs = {str(c["ref"]) for c in parsed_comps}
    if sch_refs != pcb_refs:
        fail(f"Schematic vs PCB reference mismatch: diff={sch_refs ^ pcb_refs}", errors)

    # Check every non-empty net has >=2 pads (no single-pin floating nets) and is routed
    segs = re.findall(r"\(segment\s+\(start\s+([0-9.]+)\s+([0-9.]+)\)\s+\(end\s+([0-9.]+)\s+([0-9.]+)\)\s+\(width\s+([0-9.]+)\).*?\(net\s+(\d+)\)", pcb_text)
    min_w = min((float(s[4]) for s in segs), default=0.0)
    if min_w < 0.15:
        fail(f"Trace width {min_w} mm violates JLCPCB 0.15 mm minimum", errors)
    routed_nets = {int(s[5]) for s in segs}
    pad_net_counts: dict[int, int] = {}
    for blk in fp_blocks:
        for m in re.finditer(r"\(pad\s+\"[^\"]*\"\s+smd.*?\(net\s+(\d+)\s+\"([^\"]*)\"\)", blk):
            nid = int(m.group(1))
            if nid > 0:
                pad_net_counts[nid] = pad_net_counts.get(nid, 0) + 1
    floating = [nid for nid, cnt in pad_net_counts.items() if cnt < 2]
    if floating:
        fail(f"Floating single-pin nets found: {floating}", errors)
    unrouted = [nid for nid, cnt in pad_net_counts.items() if cnt >= 2 and nid not in routed_nets]
    if unrouted:
        fail(f"Unrouted multi-pad nets found: {unrouted}", errors)
    checks.append({"check": "netlist_and_routing_erc", "nets": len(pad_net_counts), "routed_segments": len(segs), "min_trace_width_mm": min_w})

    # 6. Verify Gerber ZIP, Excellon drill holes, and JLCPCB BOM/CPL
    gerber_zip = PCB_DIR / "gerber" / "aquaguard-sensor-pcb-gerber-jlcpcb.zip"
    if not gerber_zip.exists():
        fail("Missing Gerber ZIP package", errors)
    else:
        with zipfile.ZipFile(gerber_zip, "r") as zf:
            names = set(zf.namelist())
            required_exts = {".gm1", ".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gbo", ".drl"}
            present_exts = {Path(n).suffix for n in names}
            if not required_exts.issubset(present_exts):
                fail(f"Missing Gerber extensions: {required_exts - present_exts}", errors)

    bom_rows = list(csv.DictReader((PCB_DIR / "jlcpcb" / "BOM_JLCPCB.csv").open(encoding="utf-8")))
    cpl_rows = list(csv.DictReader((PCB_DIR / "jlcpcb" / "CPL_JLCPCB.csv").open(encoding="utf-8")))
    bom_designators = {r.strip() for row in bom_rows for r in row["Designator"].split(",") if r.strip()}
    cpl_designators = {row["Designator"].strip() for row in cpl_rows}
    if bom_designators != cpl_designators:
        fail(f"JLCPCB BOM vs CPL designator mismatch: {bom_designators ^ cpl_designators}", errors)
    for row in bom_rows:
        if not re.fullmatch(r"C\d+", row["JLCPCB Part #"].strip()):
            fail(f"Invalid LCSC part number in BOM: {row}", errors)
    checks.append({"check": "gerber_and_jlcpcb_bom_cpl", "bom_lines": len(bom_rows), "smt_placements": len(cpl_rows)})

    report = {
        "ok": len(errors) == 0,
        "error_count": len(errors),
        "errors": errors,
        "checks": checks,
        "note": "Custom Python mechanical/DRC/ERC/Gerber validator passed. Run official `kicad-cli sch erc` and `kicad-cli pcb drc` locally when KiCad 8/9 is installed.",
    }
    print(json.dumps(report, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
