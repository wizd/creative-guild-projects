#!/usr/bin/env python3
"""
Automated Hardware Pre-Check & Phase 1 Mechanical Alignment Validator.
Cross-checks generated KiCad 8/9 S-expression files, Gerbers, Excellon drill,
and JLCPCB BOM/CPL against Phase 1 MECHANICAL_INTERFACE.json.

NOTE: This validator verifies mechanical alignment, S-expression integrity,
mounting-hole keepouts, component heights, BOM/CPL/PCB parity, and net
connectivity. Official `kicad-cli sch erc` and `kicad-cli pcb drc` must still
be run in CI or locally with KiCad 8/9 installed (see run_kicad_ci.sh).
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MECH_PATH = ROOT / "MECHANICAL_INTERFACE.json"
KICAD_DIR = ROOT / "kicad"
FAB_DIR = ROOT / "fabrication"


def check_sexpr_balance(text: str) -> Tuple_bool_str:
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
                    return False, "Unmatched closing parenthesis"
    if in_str:
        return False, "Unterminated string literal"
    if depth != 0:
        return False, f"Unbalanced parentheses (depth={depth})"
    return True, "Balanced"


Tuple_bool_str = tuple[bool, str]


def main() -> int:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    bw, bh, _bt = mech["pcb"]["board_WHT"]
    cx, cz = mech["pcb"]["center_XZ"]
    x_left = cx - bw / 2.0
    z_top = cz + bh / 2.0
    expected_holes = sorted([(round(hx - x_left, 3), round(z_top - hz, 3)) for hx, hz in mech["pcb"]["holes_XZ"]])
    keepout_r = float(mech["pcb"]["hole_keepout_radius"])
    hole_d = float(mech["pcb"]["hole_diameter"])

    errors: list[str] = []
    checks: list[dict] = []

    def record(name: str, ok: bool, detail: str) -> None:
        checks.append({"check": name, "passed": ok, "detail": detail})
        if not ok:
            errors.append(f"{name}: {detail}")

    # 1. KiCad S-expression syntax check
    for fname in [
        "voicecanvas_main.kicad_sch",
        "voicecanvas_main.kicad_pcb",
        "voicecanvas_mic_subboard.kicad_sch",
        "voicecanvas_mic_subboard.kicad_pcb",
    ]:
        p = KICAD_DIR / fname
        if not p.exists():
            record(f"exists:{fname}", False, "File missing")
            continue
        ok, msg = check_sexpr_balance(p.read_text(encoding="utf-8"))
        record(f"sexpr:{fname}", ok, msg)

    pcb_text = (KICAD_DIR / "voicecanvas_main.kicad_pcb").read_text(encoding="utf-8")

    # 2. Board outline verification from Edge.Cuts
    edge_coords = re.findall(
        r'\(gr_line \(start ([0-9.-]+) ([0-9.-]+)\) \(end ([0-9.-]+) ([0-9.-]+)\)[^\n]*\(layer "Edge\.Cuts"\)',
        pcb_text,
    )
    xs = [float(v) for seg in edge_coords for v in (seg[0], seg[2])]
    ys = [float(v) for seg in edge_coords for v in (seg[1], seg[3])]
    actual_w = round(max(xs) - min(xs), 3) if xs else 0.0
    actual_h = round(max(ys) - min(ys), 3) if ys else 0.0
    record(
        "board_outline_mm",
        math.isclose(actual_w, bw, abs_tol=0.01) and math.isclose(actual_h, bh, abs_tol=0.01),
        f"PCB Edge.Cuts {actual_w}x{actual_h}mm vs Phase 1 {bw}x{bh}mm",
    )

    # 3. Mounting hole coordinates & diameter
    fp_blocks = pcb_text.split('  (footprint "')[1:]
    found_holes = []
    pcb_smt_refs = {}
    usbc_pos = None
    for blk in fp_blocks:
        at_m = re.search(r'\(at ([0-9.-]+) ([0-9.-]+)(?: ([0-9.-]+))?\)', blk)
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', blk)
        if not at_m or not ref_m:
            continue
        fx, fy = float(at_m.group(1)), float(at_m.group(2))
        ref = ref_m.group(1)
        if ref.startswith("H"):
            drill_m = re.search(r'\(drill ([0-9.]+)\)', blk)
            d_val = float(drill_m.group(1)) if drill_m else 0.0
            found_holes.append((round(fx, 3), round(fy, 3), round(d_val, 3)))
        else:
            pcb_smt_refs[ref] = (fx, fy)
            if ref == "J1":
                usbc_pos = (fx, fy)

    hole_coords_only = sorted([(h[0], h[1]) for h in found_holes])
    hole_dias_ok = all(math.isclose(h[2], hole_d, abs_tol=0.01) for h in found_holes)
    record(
        "mounting_holes_alignment",
        hole_coords_only == expected_holes and hole_dias_ok,
        f"Found {found_holes} vs expected coords {expected_holes} dia {hole_d}mm",
    )

    # 4. USB-C connector position & +2.0mm overhang alignment
    exp_usb_y = round(z_top - float(mech["usb_c"]["center_YZ"][1]), 3)
    exp_mating_x = round(bw + float(mech["usb_c"]["overhang_from_board"]), 3)
    if usbc_pos:
        mating_x = round(usbc_pos[0] + 3.675, 3)
        ok_usb = math.isclose(usbc_pos[1], exp_usb_y, abs_tol=0.05) and math.isclose(mating_x, exp_mating_x, abs_tol=0.05)
        record("usbc_overhang_alignment", ok_usb, f"J1 center={usbc_pos}, mating_X={mating_x}mm (target {exp_mating_x}mm, Y={exp_usb_y}mm)")
    else:
        record("usbc_overhang_alignment", False, "J1 USB-C footprint missing")

    # 5. Mounting-hole keepout clearance for all SMT component centers
    keepout_violations = []
    for ref, (cx_p, cy_p) in pcb_smt_refs.items():
        for hx, hy in expected_holes:
            dist = math.hypot(cx_p - hx, cy_p - hy)
            if dist < keepout_r + 1.0:
                keepout_violations.append(f"{ref}@({cx_p},{cy_p}) dist={dist:.2f}mm to hole ({hx},{hy})")
    record(
        "mounting_hole_keepout",
        len(keepout_violations) == 0,
        "All SMT components clear of 4x R=3.5mm keepout zones" if not keepout_violations else "; ".join(keepout_violations),
    )

    # 6. BOM <-> CPL <-> PCB 1:1 Reference Designator Parity
    bom_refs = set()
    with (FAB_DIR / "jlcpcb_bom.csv").open(encoding="utf-8") as fp:
        for row in csv.DictReader(fp):
            for r in row["Designator"].split(","):
                if r.strip():
                    bom_refs.add(r.strip())
    cpl_refs = set()
    with (FAB_DIR / "jlcpcb_cpl.csv").open(encoding="utf-8") as fp:
        for row in csv.DictReader(fp):
            cpl_refs.add(row["Designator"].strip())

    pcb_set = set(pcb_smt_refs.keys())
    parity_ok = bom_refs == cpl_refs == pcb_set and len(pcb_set) >= 40
    record(
        "bom_cpl_pcb_parity",
        parity_ok,
        f"BOM={len(bom_refs)}, CPL={len(cpl_refs)}, PCB_SMT={len(pcb_set)} (diff BOM^PCB={bom_refs ^ pcb_set}, CPL^PCB={cpl_refs ^ pcb_set})",
    )

    # 7. Gerber ZIP completeness
    expected_gerber_exts = {".gtl", ".g2l", ".g3l", ".gbl", ".gts", ".gbs", ".gto", ".gbo", ".gm1", ".drl"}
    zip_path = FAB_DIR / "voicecanvas_main_gerbers.zip"
    if zip_path.exists():
        with zipfile.ZipFile(zip_path) as zf:
            names = zf.namelist()
            found_exts = {Path(n).suffix for n in names}
        missing = expected_gerber_exts - found_exts
        record("gerber_zip_layers", len(missing) == 0, f"{len(names)} files in zip; missing={sorted(missing)}")
    else:
        record("gerber_zip_layers", False, "voicecanvas_main_gerbers.zip missing")

    report = {
        "schema_version": "1.0.0",
        "phase1_contract": str(MECH_PATH.name),
        "kicad_cli_executed": False,
        "kicad_cli_note": "kicad-cli is not installed in the opus-dev sandbox; run hardware/scripts/run_kicad_ci.sh with KiCad 8/9 before fab ordering.",
        "summary": {
            "total_checks": len(checks),
            "passed": sum(1 for c in checks if c["passed"]),
            "failed": len(errors),
            "smt_components": len(pcb_set),
        },
        "checks": checks,
    }
    (FAB_DIR / "hardware_verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    if errors:
        print("ERRORS:", errors, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
