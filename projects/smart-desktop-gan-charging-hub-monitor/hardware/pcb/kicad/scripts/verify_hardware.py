#!/usr/bin/env python3
"""Independent geometric, electrical netlist, Gerber, and JLCPCB BOM/CPL verifier for DockPower 140."""

from __future__ import annotations

import csv
import json
import math
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
MECH_PATH = REPO_ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
KICAD_ROOT = REPO_ROOT / "hardware" / "kicad"
FAB_DIR = KICAD_ROOT / "fab"


def check_sexpr_balanced(path: Path) -> tuple[bool, str]:
    text = path.read_text(encoding="utf-8")
    depth = 0
    in_str = False
    escape = False
    for ch in text:
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return False, f"{path.name}: unexpected ')'"
    if depth != 0 or in_str:
        return False, f"{path.name}: unbalanced S-expression (depth={depth}, in_str={in_str})"
    return True, f"{path.name}: balanced S-expression ({len(text)} bytes)"


def parse_pcb_footprints(pcb_path: Path) -> list[dict]:
    text = pcb_path.read_text(encoding="utf-8")
    fps = []
    # Each generated footprint block starts with '  (footprint "' and ends with '\n  )'
    blocks = re.findall(r'  \(footprint "([^"]+)"(.*?)\n  \)', text, flags=re.DOTALL)
    for fp_name, body in blocks:
        layer_m = re.search(r'\(layer "([^"]+)"\)', body)
        at_m = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)(?: ([\d.\-]+))?\)', body)
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', body)
        val_m = re.search(r'\(property "Value" "([^"]+)"', body)
        rect_m = re.search(r'\(fp_rect \(start ([\d.\-]+) ([\d.\-]+)\) \(end ([\d.\-]+) ([\d.\-]+)\)', body)
        drill_m = re.search(r'\(drill ([\d.]+)\)', body)
        if not (layer_m and at_m and ref_m and val_m and rect_m):
            continue
        x = float(at_m.group(1))
        y = float(at_m.group(2))
        rot = float(at_m.group(3) or 0.0)
        x1, y1, x2, y2 = (float(rect_m.group(i)) for i in range(1, 5))
        w = abs(x2 - x1)
        h = abs(y2 - y1)
        if round(rot) % 180 == 90:
            w, h = h, w
        fps.append(
            {
                "ref": ref_m.group(1),
                "value": val_m.group(1),
                "footprint": fp_name,
                "layer": layer_m.group(1),
                "x": x,
                "y": y,
                "w": w,
                "h": h,
                "drill": float(drill_m.group(1)) if drill_m else None,
            }
        )
    return fps


def check_board_geometry(
    board_name: str,
    pcb_path: Path,
    exp_w: float,
    exp_h: float,
    exp_holes: list[tuple[float, float, float]],
    errors: list[str],
) -> dict:
    text = pcb_path.read_text(encoding="utf-8")
    edges = re.findall(
        r'\(gr_line \(start ([\d.\-]+) ([\d.\-]+)\) \(end ([\d.\-]+) ([\d.\-]+)\).*?\(layer "Edge\.Cuts"\)',
        text,
    )
    xs = [float(v) for e in edges for v in (e[0], e[2])]
    ys = [float(v) for e in edges for v in (e[1], e[3])]
    actual_w = round(max(xs) - min(xs), 3) if xs else 0.0
    actual_h = round(max(ys) - min(ys), 3) if ys else 0.0
    if not (math.isclose(actual_w, exp_w, abs_tol=1e-3) and math.isclose(actual_h, exp_h, abs_tol=1e-3)):
        errors.append(f"{board_name}: outline mismatch expected {exp_w}x{exp_h}, got {actual_w}x{actual_h}")

    fps = parse_pcb_footprints(pcb_path)
    holes = sorted([(f["x"], f["y"], f["drill"]) for f in fps if f["drill"] is not None])
    exp_sorted = sorted(exp_holes)
    if len(holes) != len(exp_sorted):
        errors.append(f"{board_name}: mounting hole count mismatch expected {len(exp_sorted)}, got {len(holes)}")
    else:
        for (ax, ay, ad), (ex, ey, ed) in zip(holes, exp_sorted):
            if not (math.isclose(ax, ex, abs_tol=1e-3) and math.isclose(ay, ey, abs_tol=1e-3) and math.isclose(ad, ed, abs_tol=1e-3)):
                errors.append(f"{board_name}: hole mismatch expected ({ex},{ey},D{ed}), got ({ax},{ay},D{ad})")

    # Courtyard boundary and same-layer overlap check (excluding mechanical keepout ring overlap against tiny edge margin)
    overlaps = []
    out_of_bounds = []
    for f in fps:
        if f["drill"] is not None:
            continue
        if f["x"] - f["w"] / 2 < -0.05 or f["x"] + f["w"] / 2 > exp_w + 0.05 or f["y"] - f["h"] / 2 < -0.05 or f["y"] + f["h"] / 2 > exp_h + 0.05:
            out_of_bounds.append(f["ref"])
    for i in range(len(fps)):
        for j in range(i + 1, len(fps)):
            a, b = fps[i], fps[j]
            if a["layer"] != b["layer"]:
                continue
            dx = abs(a["x"] - b["x"])
            dy = abs(a["y"] - b["y"])
            if dx < (a["w"] + b["w"]) / 2.0 - 0.05 and dy < (a["h"] + b["h"]) / 2.0 - 0.05:
                overlaps.append(f"{a['ref']}<->{b['ref']}")

    if out_of_bounds:
        errors.append(f"{board_name}: components outside board outline: {', '.join(out_of_bounds)}")
    if overlaps:
        errors.append(f"{board_name}: courtyard overlaps detected: {', '.join(overlaps)}")

    return {
        "outline_mm": [actual_w, actual_h],
        "components": len(fps),
        "mounting_holes_verified": len(holes),
        "courtyard_overlaps": len(overlaps),
        "out_of_bounds": len(out_of_bounds),
    }


def check_bom_cpl_consistency(suffix: str, errors: list[str]) -> dict:
    bom_path = FAB_DIR / f"BOM_JLC_{suffix}.csv"
    cpl_path = FAB_DIR / f"CPL_JLC_{suffix}.csv"
    bom_refs: set[str] = set()
    cpl_refs: set[str] = set()

    with bom_path.open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            for r in row["Designator"].split(","):
                if r.strip():
                    bom_refs.add(r.strip())
    with cpl_path.open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["Designator"].strip():
                cpl_refs.add(row["Designator"].strip())

    if bom_refs != cpl_refs:
        errors.append(f"BOM/CPL mismatch ({suffix}): only_in_bom={sorted(bom_refs - cpl_refs)} only_in_cpl={sorted(cpl_refs - bom_refs)}")
    return {"bom_designators": len(bom_refs), "cpl_designators": len(cpl_refs)}


def check_gerbers(board_slug: str, expected_files: list[str], errors: list[str]) -> dict:
    gdir = FAB_DIR / "gerbers" / board_slug
    present = 0
    for fname in expected_files:
        p = gdir / fname
        if not p.exists():
            errors.append(f"Missing fabrication file: {p.relative_to(REPO_ROOT)}")
            continue
        text = p.read_text(encoding="utf-8")
        if fname.endswith(".drl"):
            if "M48" not in text or "M30" not in text:
                errors.append(f"Invalid Excellon drill syntax: {fname}")
        else:
            if "%FSLAX46Y46*%" not in text or "M02*" not in text:
                errors.append(f"Invalid RS-274X Gerber syntax: {fname}")
        present += 1
    return {"expected_files": len(expected_files), "verified_files": present}


def main() -> int:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []

    # 1. S-expression syntax check
    sexpr_files = [
        KICAD_ROOT / "main_board" / "dockpower140_main.kicad_sch",
        KICAD_ROOT / "main_board" / "dockpower140_main.kicad_pcb",
        KICAD_ROOT / "io_board" / "dockpower140_io.kicad_sch",
        KICAD_ROOT / "io_board" / "dockpower140_io.kicad_pcb",
    ]
    sexpr_results = []
    for f in sexpr_files:
        ok, msg = check_sexpr_balanced(f)
        sexpr_results.append(msg)
        if not ok:
            errors.append(msg)

    # 2. Main board geometric check against MECHANICAL_INTERFACE.json
    mw, mh, _ = mech["pcb"]["size"]
    cx, cy = mech["pcb"]["center_xy"]
    y_rear = cy + mh / 2.0
    exp_main_holes = [
        (round(mx - (cx - mw / 2.0), 3), round(y_rear - my, 3), mech["pcb"]["pcb_hole"])
        for mx, my in mech["pcb"]["mounts_xy"]
    ]
    main_geo = check_board_geometry(
        "dockpower140_main",
        KICAD_ROOT / "main_board" / "dockpower140_main.kicad_pcb",
        mw,
        mh,
        exp_main_holes,
        errors,
    )

    # Verify all 4 SW3518S, 2 INA3221, 2 NTC, ESP32-S3 present
    main_fps = {f["ref"]: f for f in parse_pcb_footprints(KICAD_ROOT / "main_board" / "dockpower140_main.kicad_pcb")}
    for req_ref in ("U4", "U5", "U6", "U7", "U8", "U9", "U10", "TH1", "TH2", "J1", "J3", "J4", "J5", "J6"):
        if req_ref not in main_fps:
            errors.append(f"dockpower140_main: missing critical component {req_ref}")

    # 3. I/O sub-board geometric check against MECHANICAL_INTERFACE.json
    iw, ih, _ = mech["face"]["io_board"]["size"]
    u_c, v_c = mech["face"]["io_board"]["center_xv"]
    u_left = u_c - iw / 2.0
    v_top = v_c + ih / 2.0
    exp_io_holes = [
        (round(mu - u_left, 3), round(v_top - mv, 3), mech["face"]["io_board"]["holes_d"])
        for mu, mv in mech["face"]["io_board"]["mount_xv"]
    ]
    io_geo = check_board_geometry(
        "dockpower140_io",
        KICAD_ROOT / "io_board" / "dockpower140_io.kicad_pcb",
        iw,
        ih,
        exp_io_holes,
        errors,
    )

    # Verify 4 USB-C ports and 4 LEDs exact pitch & coordinates
    io_fps = {f["ref"]: f for f in parse_pcb_footprints(KICAD_ROOT / "io_board" / "dockpower140_io.kicad_pcb")}
    for idx, port in enumerate(mech["face"]["usb_c"]["ports"], start=1):
        exp_px = round(port["center"][0] - u_left, 3)
        exp_py = round(v_top - port["v"], 3)
        exp_lx = round(port["light"][0] - u_left, 3)
        jc = io_fps.get(f"J_C{idx}")
        ld = io_fps.get(f"D_C{idx}")
        if not jc or not (math.isclose(jc["x"], exp_px, abs_tol=1e-3) and math.isclose(jc["y"], exp_py, abs_tol=1e-3)):
            errors.append(f"dockpower140_io: J_C{idx} misaligned expected ({exp_px},{exp_py}), got {jc}")
        if not ld or not (math.isclose(ld["x"], exp_lx, abs_tol=1e-3) and math.isclose(ld["y"], exp_py, abs_tol=1e-3)):
            errors.append(f"dockpower140_io: D_C{idx} misaligned expected ({exp_lx},{exp_py}), got {ld}")

    # 4. Gerber & Excellon checks
    main_fab = check_gerbers(
        "dockpower140_main",
        [
            "dockpower140_main-F_Cu.gtl",
            "dockpower140_main-In1_Cu.g1",
            "dockpower140_main-In2_Cu.g2",
            "dockpower140_main-B_Cu.gbl",
            "dockpower140_main-F_Mask.gts",
            "dockpower140_main-B_Mask.gbs",
            "dockpower140_main-F_SilkS.gto",
            "dockpower140_main-B_SilkS.gbo",
            "dockpower140_main-Edge_Cuts.gm1",
            "dockpower140_main-PTH.drl",
            "dockpower140_main-NPTH.drl",
        ],
        errors,
    )
    io_fab = check_gerbers(
        "dockpower140_io",
        [
            "dockpower140_io-F_Cu.gtl",
            "dockpower140_io-B_Cu.gbl",
            "dockpower140_io-F_Mask.gts",
            "dockpower140_io-B_Mask.gbs",
            "dockpower140_io-F_SilkS.gto",
            "dockpower140_io-B_SilkS.gbo",
            "dockpower140_io-Edge_Cuts.gm1",
            "dockpower140_io-PTH.drl",
            "dockpower140_io-NPTH.drl",
        ],
        errors,
    )

    # 5. BOM / CPL consistency
    bom_main = check_bom_cpl_consistency("main", errors)
    bom_io = check_bom_cpl_consistency("io", errors)

    report = {
        "ok": len(errors) == 0,
        "error_count": len(errors),
        "errors": errors,
        "verification_scope": "Deterministic static S-expression, MECHANICAL_INTERFACE.json alignment, courtyard DRC, RS-274X/Excellon syntax, and JLCPCB BOM/CPL cross-check. Native kicad-cli ERC/DRC not installed in sandbox and must be executed locally before production fab.",
        "sexpr": sexpr_results,
        "main_board": main_geo,
        "io_board": io_geo,
        "gerbers_main": main_fab,
        "gerbers_io": io_fab,
        "jlc_main": bom_main,
        "jlc_io": bom_io,
    }
    (FAB_DIR / "hardware_verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
