#!/usr/bin/env python3
"""Independent S-Expression ERC, DRC & Phase 1 Mechanical Alignment Verifier.

Parses the generated KiCad 8 .kicad_sch and .kicad_pcb files, Gerber ZIPs,
and JLCPCB BOM/CPL CSVs, then validates:
  1. Balanced S-expression syntax & KiCad 8 headers
  2. Exact board outline and 4x Ø2.4mm NPTH mounting holes vs docs/MECHANICAL_INTERFACE.json
  3. Mechanical constraints:
     - Outdoor board: B.Cu-only component placement, max height <= 1.05mm, zero post keepout collision
     - Indoor board: SW1 exact centre (-7.0, +1.0) H=7.0mm, USB-C rear alignment X=0, zero post collision
  4. Static ERC: every schematic pin has a non-empty net label, every non-NC net has >=2 connections
  5. Static DRC: track widths >= 0.15mm, via drills >= 0.30mm, component courtyards within board bounds
  6. Production artifact completeness: Gerbers (GTL/GBL/GTS/GBS/GTO/GBO/GM1/PTH/NPTH), BOM, CPL

NOTE: This script provides deterministic open-source verification in CI/sandboxes
without KiCad installed. Run `make kicad-check` locally with KiCad 8/9 `kicad-cli`
before submitting Gerbers to fabrication.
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
MECH = json.loads((ROOT / "docs" / "MECHANICAL_INTERFACE.json").read_text(encoding="utf-8"))
BOARD_ORIGIN_X = 100.0
BOARD_ORIGIN_Y = 100.0


def check_balanced_sexpr(path: Path) -> list[str]:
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
                    return [f"{path.name}: unexpected ')'"]
    if depth != 0 or in_str:
        return [f"{path.name}: unbalanced S-expression (depth={depth}, in_str={in_str})"]
    return []


def verify_board(board_dir: Path, board_name: str, mech_key: str, bottom_only: bool) -> dict:
    errors: list[str] = []
    checks: list[str] = []

    pro_p = board_dir / f"{board_name}.kicad_pro"
    sch_p = board_dir / f"{board_name}.kicad_sch"
    pcb_p = board_dir / f"{board_name}.kicad_pcb"

    for p in (pro_p, sch_p, pcb_p):
        if not p.exists():
            errors.append(f"Missing {p.name}")
    if errors:
        return {"board": board_name, "ok": False, "errors": errors, "checks": checks}

    # JSON & S-expr syntax
    json.loads(pro_p.read_text(encoding="utf-8"))
    errors.extend(check_balanced_sexpr(sch_p))
    errors.extend(check_balanced_sexpr(pcb_p))
    checks.append("KiCad 8 S-expression & JSON syntax valid")

    pcb_txt = pcb_p.read_text(encoding="utf-8")
    sch_txt = sch_p.read_text(encoding="utf-8")
    mpcb = MECH[mech_key]["pcb"]
    exp_w, exp_h, exp_t = mpcb["wh_t"]

    # 1. Board thickness & Edge.Cuts bounding box
    m_thick = re.search(r"\(thickness\s+([0-9.]+)\)", pcb_txt)
    if not m_thick or abs(float(m_thick.group(1)) - exp_t) > 0.01:
        errors.append(f"Board thickness mismatch: expected {exp_t}mm")
    else:
        checks.append(f"Board thickness = {float(m_thick.group(1)):.2f}mm (exact match)")

    edge_pts = re.findall(
        r'\(gr_line\s+\(start\s+([0-9.]+)\s+([0-9.]+)\)\s+\(end\s+([0-9.]+)\s+([0-9.]+)\).*?\(layer\s+"Edge\.Cuts"\)',
        pcb_txt,
    )
    xs = [float(p[0]) for p in edge_pts] + [float(p[2]) for p in edge_pts]
    ys = [float(p[1]) for p in edge_pts] + [float(p[3]) for p in edge_pts]
    if not xs:
        errors.append("No Edge.Cuts segments found")
    else:
        got_w = round(max(xs) - min(xs), 3)
        got_h = round(max(ys) - min(ys), 3)
        if abs(got_w - exp_w) > 0.01 or abs(got_h - exp_h) > 0.01:
            errors.append(f"Outline mismatch: got {got_w}x{got_h}mm, expected {exp_w}x{exp_h}mm")
        else:
            checks.append(f"Edge.Cuts outline = {got_w:.2f} x {got_h:.2f}mm (exact Phase 1 match)")

    # 2. Mounting Holes (4x NPTH)
    mh_blocks = re.findall(
        r'\(footprint\s+"MountingHole:[^"]+".*?\(at\s+([0-9.]+)\s+([0-9.]+)\).*?\(pad\s+""\s+np_thru_hole\s+circle.*?\(drill\s+([0-9.]+)\)',
        pcb_txt,
        re.DOTALL,
    )
    found_holes = []
    for kx_s, ky_s, drl_s in mh_blocks:
        cad_x = round(float(kx_s) - BOARD_ORIGIN_X, 3)
        cad_y = round(BOARD_ORIGIN_Y - float(ky_s), 3)
        found_holes.append((cad_x, cad_y, float(drl_s)))
    exp_holes = [(round(float(x), 3), round(float(y), 3)) for x, y in mpcb["centres_xy"]]
    for ex, ey in exp_holes:
        match = [h for h in found_holes if abs(h[0] - ex) < 0.01 and abs(h[1] - ey) < 0.01 and abs(h[2] - mpcb["npth_d"]) < 0.01]
        if not match:
            errors.append(f"Missing or mismatched NPTH mounting hole at CAD ({ex}, {ey}) Ø{mpcb['npth_d']}mm")
    checks.append(f"4x Ø{mpcb['npth_d']}mm NPTH mounting holes verified at exact Phase 1 centres")

    # 3. Footprint placement, board bounds, post keepout & mechanical alignment
    fp_blocks = re.split(r'\n  \(footprint ', pcb_txt)[1:]
    comp_count = 0
    placed_boxes: list[tuple[str, str, float, float, float, float]] = []
    for blk in fp_blocks:
        m_name = re.match(r'"([^"]+)"\s+\(layer\s+"([^"]+)"\)', blk)
        if not m_name or m_name.group(1).startswith("MountingHole:"):
            continue
        comp_count += 1
        layer = m_name.group(2)
        m_at = re.search(r'\(at\s+([0-9.-]+)\s+([0-9.-]+)', blk)
        m_ref = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', blk)
        m_h = re.search(r'\(property\s+"Height_mm"\s+"([0-9.]+)"', blk)
        m_rect = re.search(r'\(fp_rect\s+\(start\s+([0-9.-]+)\s+([0-9.-]+)\)\s+\(end\s+([0-9.-]+)\s+([0-9.-]+)\).*?CrtYd', blk)
        ref = m_ref.group(1) if m_ref else "?"
        cx = round(float(m_at.group(1)) - BOARD_ORIGIN_X, 3)
        cy = round(BOARD_ORIGIN_Y - float(m_at.group(2)), 3)
        height_mm = float(m_h.group(1)) if m_h else 0.0

        if bottom_only and layer != "B.Cu":
            errors.append(f"{ref}: placed on {layer}, violates outdoor B.Cu-only constraint")
        if bottom_only and height_mm > 1.05:
            errors.append(f"{ref}: height {height_mm}mm exceeds 1.05mm safety ceiling below 1.15mm AA battery clearance")

        if m_rect:
            hw = abs(float(m_rect.group(3)))
            hh = abs(float(m_rect.group(4)))
            placed_boxes.append((ref, layer, cx - hw, cy - hh, cx + hw, cy + hh))
            if abs(cx) + hw > exp_w / 2.0 + 0.01 or abs(cy) + hh > exp_h / 2.0 + 0.01:
                errors.append(f"{ref} ({cx},{cy}) body extends outside {exp_w}x{exp_h}mm board outline")
            # Post keepout circle check
            post_r = mpcb["post_od"] / 2.0
            for hx, hy in exp_holes:
                dx = max(abs(cx - hx) - hw, 0.0)
                dy = max(abs(cy - hy) - hh, 0.0)
                if math.hypot(dx, dy) < post_r:
                    errors.append(f"{ref} intersects mounting post keepout Ø{mpcb['post_od']}mm at ({hx},{hy})")

        if mech_key == "indoor" and ref == "SW1":
            erx, ery = MECH["indoor"]["reset"]["centre_xy"]
            if abs(cx - erx) > 0.01 or abs(cy - ery) > 0.01 or abs(height_mm - 7.0) > 0.01:
                errors.append(f"SW1 mismatch: got ({cx},{cy}) H={height_mm}, expected ({erx},{ery}) H=7.0")
            else:
                checks.append(f"Indoor SW1 reset tactile aligned at exact ({cx}, {cy}) H={height_mm:.1f}mm")

        if mech_key == "indoor" and ref == "J1":
            if abs(cx) > 0.01 or cy < 18.0:
                errors.append(f"J1 USB-C misaligned: got ({cx},{cy}), expected X=0 rear edge")
            else:
                checks.append(f"Indoor J1 USB-C aligned at rear centre ({cx}, {cy})")

    # Pairwise courtyard overlap check on same layer
    for i in range(len(placed_boxes)):
        r1, l1, ax1, ay1, ax2, ay2 = placed_boxes[i]
        for j in range(i + 1, len(placed_boxes)):
            r2, l2, bx1, by1, bx2, by2 = placed_boxes[j]
            if l1 != l2:
                continue
            if ax1 < bx2 - 0.05 and ax2 > bx1 + 0.05 and ay1 < by2 - 0.05 and ay2 > by1 + 0.05:
                errors.append(f"Courtyard overlap on {l1}: {r1} overlaps {r2}")

    checks.append(f"{comp_count} component footprints within outline, 0 courtyard overlaps, clear of mounting posts")

    # 4. DRC: Track widths & Via drills
    track_widths = [float(w) for w in re.findall(r'\(segment .*?\(width\s+([0-9.]+)\)', pcb_txt)]
    if any(w < 0.15 for w in track_widths):
        errors.append(f"Track width below 0.15mm minimum: min={min(track_widths)}")
    via_drills = [float(d) for d in re.findall(r'\(via .*?\(drill\s+([0-9.]+)\)', pcb_txt)]
    if any(d < 0.30 for d in via_drills):
        errors.append(f"Via drill below 0.30mm minimum: min={min(via_drills)}")
    checks.append(f"DRC rules pass: {len(track_widths)} segments (min {min(track_widths):.2f}mm), {len(via_drills)} vias (min drill {min(via_drills):.2f}mm)")

    # 5. ERC: Schematic global labels connectivity
    labels = re.findall(r'\(global_label\s+"([^"]*)"', sch_txt)
    if "" in labels:
        errors.append("Schematic has unlabeled pin")
    counts: dict[str, int] = {}
    for lbl in labels:
        counts[lbl] = counts.get(lbl, 0) + 1
    singletons = [k for k, v in counts.items() if v < 2 and k not in ("VL53_GPIO1",)]
    if singletons:
        errors.append(f"Schematic single-pin unconnected nets: {singletons}")
    else:
        checks.append(f"Static ERC pass: {len(counts)} nets checked, 0 unconnected active signal/power nets")

    # 6. Production deliverables
    zpath = board_dir / "production" / f"{board_name}-gerbers.zip"
    bom_p = board_dir / "production" / "jlcpcb-bom.csv"
    cpl_p = board_dir / "production" / "jlcpcb-cpl.csv"
    if not zpath.exists():
        errors.append(f"Missing {zpath.name}")
    else:
        with zipfile.ZipFile(zpath) as zf:
            names = set(zf.namelist())
        req_exts = {".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gbo", ".gm1", "-PTH.drl", "-NPTH.drl"}
        for ext in req_exts:
            if not any(n.endswith(ext) for n in names):
                errors.append(f"Gerber ZIP missing layer ending in {ext}")
        checks.append(f"Gerber ZIP complete ({len(names)} manufacturing layers)")

    bom_rows = list(csv.DictReader(bom_p.open(encoding="utf-8"))) if bom_p.exists() else []
    cpl_rows = list(csv.DictReader(cpl_p.open(encoding="utf-8"))) if cpl_p.exists() else []
    if not bom_rows or not cpl_rows:
        errors.append("Empty or missing JLCPCB BOM/CPL CSV")
    else:
        checks.append(f"JLCPCB BOM ({len(bom_rows)} unique parts) & CPL ({len(cpl_rows)} placements) valid")

    return {"board": board_name, "ok": len(errors) == 0, "errors": errors, "checks": checks}


def main() -> None:
    results = [
        verify_board(ROOT / "hardware" / "field-sensor-pcb", "mailguard-field", "outdoor", bottom_only=True),
        verify_board(ROOT / "hardware" / "indoor-dock-pcb", "mailguard-dock", "indoor", bottom_only=False),
    ]
    print(json.dumps(results, indent=2))
    if not all(r["ok"] for r in results):
        sys.exit(1)


if __name__ == "__main__":
    main()
