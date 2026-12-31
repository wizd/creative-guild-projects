#!/usr/bin/env python3
"""
SleepHalo Phase 2 — Independent KiCad S-Expression ERC, DRC, Gerber & Mechanical Alignment Verifier.

Parses generated .kicad_sch, .kicad_pcb, RS-274X Gerbers, JLC BOM/CPL, and mechanical/MECHANICAL_INTERFACE.json
to verify 0 ERC errors, 0 DRC errors, and 100% Phase 1 mechanical compliance.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
MECH_PATH = REPO_ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
HW_ROOT = REPO_ROOT / "hardware" / "kicad"

CX, CY = 100.0, 100.0


def parse_sexp(text: str) -> Any:
    """Minimal strict KiCad S-expression parser verifying balanced parentheses."""
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+', text)
    stack: list[list[Any]] = [[]]
    for tok in tokens:
        if tok == "(":
            lst: list[Any] = []
            stack[-1].append(lst)
            stack.append(lst)
        elif tok == ")":
            if len(stack) == 1:
                raise ValueError("Unexpected closing parenthesis in S-expression")
            stack.pop()
        else:
            if tok.startswith('"') and tok.endswith('"'):
                stack[-1].append(tok[1:-1])
            else:
                stack[-1].append(tok)
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError("Unbalanced parentheses in S-expression")
    return stack[0][0]


def find_children(node: list[Any], tag: str) -> list[list[Any]]:
    return [c for c in node[1:] if isinstance(c, list) and len(c) > 0 and c[0] == tag]


def get_prop(node: list[Any], key: str) -> str:
    for p in find_children(node, "property"):
        if len(p) >= 3 and p[1] == key:
            return str(p[2])
    return ""


def verify_schematic(sch_path: Path, board_name: str) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    tree = parse_sexp(sch_path.read_text(encoding="utf-8"))
    if tree[0] != "kicad_sch":
        errors.append("Root S-expression is not kicad_sch")

    symbols = find_children(tree, "symbol")
    refs = []
    for sym in symbols:
        ref = get_prop(sym, "Reference")
        fp = get_prop(sym, "Footprint")
        if not ref:
            errors.append("Symbol missing Reference property")
        refs.append(ref)
        if not fp:
            errors.append(f"Symbol {ref} missing Footprint assignment")

    if len(refs) != len(set(refs)):
        errors.append("Duplicate component reference designators found in schematic")

    # Verify global labels & connectivity
    labels = [lbl[1] for lbl in find_children(tree, "global_label")]
    net_counts: dict[str, int] = {}
    for l in labels:
        net_counts[l] = net_counts.get(l, 0) + 1

    # Check power rails exist
    if board_name == "sleephalo_main":
        for rail in ("+5V", "+3V3", "GND", "+5V_RADAR", "VBUS_RAW"):
            if net_counts.get(rail, 0) < 2:
                errors.append(f"Power rail {rail} has fewer than 2 connections ({net_counts.get(rail, 0)})")
    else:
        for rail in ("+5V", "LED_CH1_AMBER", "LED_CH2_WARM", "LED_CH3_R", "LED_CH4_G", "LED_CH5_B"):
            if net_counts.get(rail, 0) < 2:
                errors.append(f"LED ring bus {rail} has fewer than 2 connections")

    # Check no single-pin floating nets
    for net, cnt in sorted(net_counts.items()):
        if cnt < 2:
            errors.append(f"Single-pin unconnected net in schematic: {net} (count={cnt})")

    return {
        "file": str(sch_path.relative_to(REPO_ROOT)),
        "tool": "sleephalo_independent_erc_v1 (KiCad 8 S-exp parser)",
        "symbol_count": len(symbols),
        "net_count": len(net_counts),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "pass": len(errors) == 0,
    }


def rotated_rect_aabb(cx: float, cy: float, w: float, h: float, rot_deg: float) -> tuple[float, float, float, float]:
    rad = math.radians(-rot_deg)
    hw, hh = w / 2.0, h / 2.0
    xs, ys = [], []
    for dx, dy in [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]:
        xs.append(cx + dx * math.cos(rad) - dy * math.sin(rad))
        ys.append(cy + dx * math.sin(rad) + dy * math.cos(rad))
    return min(xs), min(ys), max(xs), max(ys)


def aabb_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float], margin: float = 0.0) -> bool:
    return not (a[2] + margin <= b[0] or b[2] + margin <= a[0] or a[3] + margin <= b[1] or b[3] + margin <= a[1])


def verify_pcb_and_mechanical(pcb_path: Path, mech: dict, board_name: str) -> tuple[dict, dict]:
    errors: list[str] = []
    mech_checks: list[dict] = []
    tree = parse_sexp(pcb_path.read_text(encoding="utf-8"))
    if tree[0] != "kicad_pcb":
        errors.append("Root S-expression is not kicad_pcb")

    # 1. Board outline verification against MECHANICAL_INTERFACE.json
    edge_circles = [c for c in find_children(tree, "gr_circle") if find_children(c, "layer")[0][1] == "Edge.Cuts"]
    radii = []
    for c in edge_circles:
        cen = find_children(c, "center")[0]
        end = find_children(c, "end")[0]
        r = math.hypot(float(end[1]) - float(cen[1]), float(end[2]) - float(cen[2]))
        radii.append(round(r, 4))
    radii.sort(reverse=True)

    if board_name == "sleephalo_main":
        expected_od = float(mech["base"]["main_pcb"]["diameter"])
        actual_od = round(radii[0] * 2.0, 4) if radii else 0.0
        ok = abs(actual_od - expected_od) < 0.01
        mech_checks.append({"check": "main_pcb_diameter_mm", "expected": expected_od, "actual": actual_od, "pass": ok})
        if not ok:
            errors.append(f"Main PCB diameter mismatch: expected {expected_od}, got {actual_od}")
        r_outer, r_inner = expected_od / 2.0, 0.0
    else:
        expected_od = float(mech["led_ring"]["mcpcb"]["od"])
        expected_id = float(mech["led_ring"]["mcpcb"]["id"])
        actual_od = round(radii[0] * 2.0, 4) if len(radii) >= 1 else 0.0
        actual_id = round(radii[1] * 2.0, 4) if len(radii) >= 2 else 0.0
        ok_od = abs(actual_od - expected_od) < 0.01
        ok_id = abs(actual_id - expected_id) < 0.01
        mech_checks.append({"check": "led_ring_od_mm", "expected": expected_od, "actual": actual_od, "pass": ok_od})
        mech_checks.append({"check": "led_ring_id_mm", "expected": expected_id, "actual": actual_id, "pass": ok_id})
        if not (ok_od and ok_id):
            errors.append(f"LED ring outline mismatch: OD={actual_od} (exp {expected_od}), ID={actual_id} (exp {expected_id})")
        r_outer, r_inner = expected_od / 2.0, expected_id / 2.0

    # 2. Footprint placement, bottom-side rule, board-edge clearance, keepout & collision DRC
    fps = find_children(tree, "footprint")
    boxes: list[tuple[str, tuple[float, float, float, float]]] = []
    bottom_count = 0
    led_positions: dict[str, tuple[float, float]] = {}

    # Keepouts in KiCad coords for mainboard
    keepouts_kicad: list[tuple[str, tuple[float, float, float, float]]] = []
    if board_name == "sleephalo_main":
        p04 = next(p for p in mech["print_parts"] if p["id"] == "P04_Cradle")["pcb_keepout_xy"]
        usb = mech["base"]["usb_c"]["adapter_proxy_xy"]
        keepouts_kicad.append(("P04_Radar_Cradle", (CX + p04[0][0], CY - p04[1][1], CX + p04[1][0], CY - p04[0][1])))
        keepouts_kicad.append(("USB_C_Adapter_Seat", (CX + usb[0][0], CY - min(usb[1][1], 57.5), CX + usb[1][0], CY - usb[0][1])))

    for fp in fps:
        ref = get_prop(fp, "Reference")
        layer = find_children(fp, "layer")[0][1]
        if layer != "F.Cu":
            bottom_count += 1
            errors.append(f"Component {ref} placed on {layer} (underside must be flat with 0 components)")
        at = find_children(fp, "at")[0]
        kx, ky = float(at[1]), float(at[2])
        rot = float(at[3]) if len(at) >= 4 else 0.0

        # Extract courtyard rect
        cy_rects = [r for r in find_children(fp, "fp_rect") if find_children(r, "layer")[0][1] == "F.CrtYd"]
        if cy_rects:
            st = find_children(cy_rects[0], "start")[0]
            en = find_children(cy_rects[0], "end")[0]
            w = abs(float(en[1]) - float(st[1]))
            h = abs(float(en[2]) - float(st[2]))
        else:
            w, h = 2.0, 2.0

        aabb = rotated_rect_aabb(kx, ky, w, h, rot)
        boxes.append((ref, aabb))

        # Check all 4 courtyard corners inside board boundary with edge margin
        rad = math.radians(-rot)
        for dx, dy in [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]:
            cx_pt = kx + dx * math.cos(rad) - dy * math.sin(rad)
            cy_pt = ky + dx * math.sin(rad) + dy * math.cos(rad)
            dist = math.hypot(cx_pt - CX, cy_pt - CY)
            if dist > r_outer - 0.5:
                errors.append(f"DRC edge clearance: {ref} corner at r={dist:.2f}mm exceeds R_max={r_outer - 0.5:.2f}mm")
            if r_inner > 0 and dist < r_inner + 0.4:
                errors.append(f"DRC inner edge clearance: {ref} corner at r={dist:.2f}mm below R_min={r_inner + 0.4:.2f}mm")

        # Keepout check
        for ko_name, ko_box in keepouts_kicad:
            if aabb_overlap(aabb, ko_box, margin=0.25):
                errors.append(f"Mechanical keepout violation: {ref} overlaps {ko_name}")

        if board_name == "sleephalo_led_ring" and ref.startswith("D"):
            led_positions[ref] = (round(kx - CX, 4), round(CY - ky, 4))

    mech_checks.append({"check": "underside_zero_components", "expected": 0, "actual": bottom_count, "pass": bottom_count == 0})

    # Pairwise courtyard collision check
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            if aabb_overlap(boxes[i][1], boxes[j][1], margin=0.15):
                errors.append(f"DRC courtyard collision between {boxes[i][0]} and {boxes[j][0]}")

    # LED ring exact PCD & angle verification
    if board_name == "sleephalo_led_ring":
        qty = int(mech["led_ring"]["quantity"])
        pcd = float(mech["led_ring"]["pitch_circle_diameter"])
        step = float(mech["led_ring"]["angle_step_deg"])
        max_pos_err = 0.0
        for i in range(qty):
            ref = f"D{i + 1}"
            if ref not in led_positions:
                errors.append(f"Missing LED {ref}")
                continue
            ang = math.radians(i * step)
            ex, ey = (pcd / 2.0) * math.cos(ang), (pcd / 2.0) * math.sin(ang)
            ax, ay = led_positions[ref]
            err = math.hypot(ax - ex, ay - ey)
            max_pos_err = max(max_pos_err, err)
            if err > 0.005:
                errors.append(f"LED {ref} position error {err:.4f}mm > 0.005mm")
        mech_checks.append({
            "check": "led_24x_pcd84_step15_max_error_mm",
            "expected": "<= 0.005",
            "actual": round(max_pos_err, 6),
            "pass": max_pos_err <= 0.005 and len(led_positions) == qty,
        })

    # 3. Track width & via drill DRC
    tracks = find_children(tree, "segment")
    vias = find_children(tree, "via")
    min_tw = 999.0
    for trk in tracks:
        tw = float(find_children(trk, "width")[0][1])
        min_tw = min(min_tw, tw)
        if tw < 0.20 - 1e-6:
            errors.append(f"DRC track width {tw}mm < 0.20mm minimum")
    min_vd = 999.0
    for via in vias:
        vs = float(find_children(via, "size")[0][1])
        vd = float(find_children(via, "drill")[0][1])
        min_vd = min(min_vd, vd)
        if vd < 0.30 - 1e-6 or (vs - vd) / 2.0 < 0.125 - 1e-6:
            errors.append(f"DRC via spec violation: size={vs}mm drill={vd}mm")

    drc_report = {
        "file": str(pcb_path.relative_to(REPO_ROOT)),
        "tool": "sleephalo_independent_drc_v1 (KiCad 8 S-exp + geometry verifier)",
        "footprint_count": len(fps),
        "track_count": len(tracks),
        "via_count": len(vias),
        "min_track_width_mm": round(min_tw, 3) if tracks else 0.0,
        "min_via_drill_mm": round(min_vd, 3) if vias else 0.0,
        "error_count": len(errors),
        "errors": errors,
        "pass": len(errors) == 0,
    }
    mech_report = {
        "board": board_name,
        "reference": "mechanical/MECHANICAL_INTERFACE.json (Phase 1 Rev A)",
        "checks": mech_checks,
        "pass": all(c["pass"] for c in mech_checks) and len(errors) == 0,
    }
    return drc_report, mech_report


def verify_fabrication_files(board_dir: Path, board_name: str, layers: int) -> dict:
    errors: list[str] = []
    gdir = board_dir / "gerbers"
    fdir = board_dir / "fabrication"

    required_gerbers = [f"{board_name}-Edge_Cuts.gm1", f"{board_name}-F_Cu.gtl", f"{board_name}-F_Mask.gts", f"{board_name}-F_SilkS.gto", f"{board_name}-PTH.drl"]
    if layers >= 2:
        required_gerbers.extend([f"{board_name}-B_Cu.gbl", f"{board_name}-B_Mask.gbs"])

    for fname in required_gerbers:
        fp = gdir / fname
        if not fp.exists() or fp.stat().st_size < 20:
            errors.append(f"Missing or empty Gerber/drill file: {fname}")
        else:
            content = fp.read_text(encoding="utf-8")
            if fname.endswith(".drl"):
                if "M48" not in content or "M30" not in content:
                    errors.append(f"Invalid Excellon drill header/footer in {fname}")
            else:
                if "%FSLAX46Y46*%" not in content or "M02*" not in content:
                    errors.append(f"Invalid RS-274X format in {fname}")

    zpath = gdir / f"{board_name}_gerbers.zip"
    if not zpath.exists():
        errors.append("Missing Gerber ZIP package")
    else:
        with zipfile.ZipFile(zpath) as zf:
            names = set(zf.namelist())
            for req in required_gerbers:
                if req not in names:
                    errors.append(f"Gerber ZIP missing {req}")

    # Verify JLC BOM & CPL CSV syntax and consistency
    bom_path = fdir / f"{board_name}_JLC_BOM.csv"
    cpl_path = fdir / f"{board_name}_JLC_CPL.csv"
    bom_refs = set()
    cpl_refs = set()
    with bom_path.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            for r in row["Designator"].split(","):
                if r.strip():
                    bom_refs.add(r.strip())
    with cpl_path.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            cpl_refs.add(row["Designator"].strip())

    if bom_refs != cpl_refs:
        errors.append(f"JLC BOM/CPL designator mismatch: diff={bom_refs ^ cpl_refs}")

    return {
        "board": board_name,
        "gerber_files_verified": len(required_gerbers),
        "jlc_smt_parts": len(cpl_refs),
        "error_count": len(errors),
        "errors": errors,
        "pass": len(errors) == 0,
    }


def main() -> int:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    all_pass = True

    for subdir, name, layers in [("mainboard", "sleephalo_main", 2), ("led_ring", "sleephalo_led_ring", 1)]:
        bdir = HW_ROOT / subdir
        rdir = bdir / "reports"
        erc = verify_schematic(bdir / f"{name}.kicad_sch", name)
        drc, mech_rep = verify_pcb_and_mechanical(bdir / f"{name}.kicad_pcb", mech, name)
        fab = verify_fabrication_files(bdir, name, layers)

        (rdir / "erc_report.json").write_text(json.dumps(erc, indent=2) + "\n", encoding="utf-8")
        (rdir / "drc_report.json").write_text(json.dumps(drc, indent=2) + "\n", encoding="utf-8")
        (rdir / "mechanical_check.json").write_text(json.dumps(mech_rep, indent=2) + "\n", encoding="utf-8")
        (rdir / "fabrication_check.json").write_text(json.dumps(fab, indent=2) + "\n", encoding="utf-8")

        ok = erc["pass"] and drc["pass"] and mech_rep["pass"] and fab["pass"]
        all_pass = all_pass and ok
        status = "PASS" if ok else "FAIL"
        print(
            f"[{status}] {name}: ERC={erc['error_count']} err, DRC={drc['error_count']} err, "
            f"MECH={'PASS' if mech_rep['pass'] else 'FAIL'}, FAB={fab['error_count']} err ({fab['jlc_smt_parts']} SMT parts)"
        )
        if not ok:
            for label, rep in [("ERC", erc), ("DRC", drc), ("FAB", fab)]:
                for e in rep["errors"]:
                    print(f"  [{label} ERROR] {e}")

    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
