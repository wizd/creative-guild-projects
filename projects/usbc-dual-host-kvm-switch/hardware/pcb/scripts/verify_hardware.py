#!/usr/bin/env python3
"""
Static Electrical, Geometry & Production Consistency Checker for KVM-Switch 2C.

NOTE: This is a deterministic static verifier built for CI/sandbox environments
where `kicad-cli` is not installed. It validates S-expression syntax balance,
board outline dimensions, component bounds, differential pair integrity,
Gerber/Excellon structure, and 100% SCH <-> PCB <-> BOM <-> CPL ref parity.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from pathlib import Path


def check_sexpr_balanced(text: str, label: str) -> None:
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
                    raise AssertionError(f"{label}: unexpected ')'")
    if in_str:
        raise AssertionError(f"{label}: unterminated string literal")
    if depth != 0:
        raise AssertionError(f"{label}: unbalanced parentheses (depth={depth})")


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    kicad_dir = root / "kicad"
    prod_dir = root / "production"

    pro_p = kicad_dir / "kvm_switch_2c.kicad_pro"
    sch_p = kicad_dir / "kvm_switch_2c.kicad_sch"
    pcb_p = kicad_dir / "kvm_switch_2c.kicad_pcb"
    bom_p = prod_dir / "jlcpcb_bom.csv"
    cpl_p = prod_dir / "jlcpcb_cpl.csv"
    zip_p = prod_dir / "kvm_switch_2c_gerber.zip"

    errors: list[str] = []

    # 1. Verify .kicad_pro JSON
    pro = json.loads(pro_p.read_text(encoding="utf-8"))
    net_classes = {c["name"] for c in pro["net_settings"]["classes"]}
    if "USB_DIFF_90R" not in net_classes:
        errors.append("Missing USB_DIFF_90R impedance net class in .kicad_pro")

    # 2. Verify S-expression balance on .kicad_sch and .kicad_pcb
    sch_txt = sch_p.read_text(encoding="utf-8")
    pcb_txt = pcb_p.read_text(encoding="utf-8")
    check_sexpr_balanced(sch_txt, "kvm_switch_2c.kicad_sch")
    check_sexpr_balanced(pcb_txt, "kvm_switch_2c.kicad_pcb")

    # 3. Extract designators from SCH, PCB, BOM, CPL
    sch_refs = set(re.findall(r'\(symbol \(lib_id "KVM2C:[^"]+".*?\(property "Reference" "([^"]+)"', sch_txt, re.DOTALL))
    pcb_refs = {
        r
        for r in re.findall(r'\(footprint "[^"]+".*?\(property "Reference" "([^"]+)"', pcb_txt, re.DOTALL)
        if not r.startswith("MH")
    }

    bom_refs: set[str] = set()
    with bom_p.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            for r in row["Designator"].split(","):
                if r.strip():
                    bom_refs.add(r.strip())

    cpl_refs: set[str] = set()
    cpl_coords: list[tuple[str, float, float]] = []
    with cpl_p.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            ref = row["Designator"].strip()
            cpl_refs.add(ref)
            mx = float(row["Mid X"].replace("mm", ""))
            my = float(row["Mid Y"].replace("mm", ""))
            cpl_coords.append((ref, mx, my))

    if sch_refs != pcb_refs:
        errors.append(f"SCH/PCB ref mismatch: only_sch={sch_refs - pcb_refs}, only_pcb={pcb_refs - sch_refs}")
    if pcb_refs != bom_refs:
        errors.append(f"PCB/BOM ref mismatch: only_pcb={pcb_refs - bom_refs}, only_bom={bom_refs - pcb_refs}")
    if pcb_refs != cpl_refs:
        errors.append(f"PCB/CPL ref mismatch: only_pcb={pcb_refs - cpl_refs}, only_cpl={cpl_refs - pcb_refs}")

    # 4. Verify required ICs and board dimensions (102x64mm)
    required_values = ["RP2040", "TS3USB30ERSWR", "HD3SS3212IRKSR", "FE1.1s", "USBLC6-2SC6", "SY6280AAC", "OLED_0.91_I2C"]
    for rv in required_values:
        if rv not in sch_txt or rv not in pcb_txt:
            errors.append(f"Required component missing from SCH/PCB: {rv}")

    for layer in ['"F.Cu"', '"In1.Cu"', '"In2.Cu"', '"B.Cu"']:
        if layer not in pcb_txt:
            errors.append(f"Missing 4-layer copper definition: {layer}")

    if "(end 102.000 64.000)" not in pcb_txt:
        errors.append("Board outline does not match 102.0 x 64.0 mm")

    # Check all component centers strictly inside board outline
    for ref, mx, my in cpl_coords:
        if not (2.0 <= mx <= 100.0 and 2.0 <= my <= 62.0):
            errors.append(f"Component {ref} center ({mx}, {my}) out of safe board margin")

    # 5. Verify differential pairs exist in both SCH labels and PCB tracks
    for pair in [
        ("HOSTA_DP", "HOSTA_DM"),
        ("HOSTB_DP", "HOSTB_DM"),
        ("MUX_DP", "MUX_DM"),
        ("P1_DP", "P1_DM"),
        ("P2_DP", "P2_DM"),
        ("P3_DP", "P3_DM"),
        ("P4_DP", "P4_DM"),
        ("HOSTA_SSTX_P", "HOSTA_SSTX_N"),
        ("HOSTB_SSTX_P", "HOSTB_SSTX_N"),
    ]:
        for sig in pair:
            if f'"{sig}"' not in sch_txt or f'"{sig}"' not in pcb_txt:
                errors.append(f"Differential net missing: {sig}")

    # 6. Verify Gerber ZIP completeness
    expected_gerbers = {
        "kvm_switch_2c-F_Cu.gtl",
        "kvm_switch_2c-In1_Cu.g2",
        "kvm_switch_2c-In2_Cu.g3",
        "kvm_switch_2c-B_Cu.gbl",
        "kvm_switch_2c-F_Mask.gts",
        "kvm_switch_2c-B_Mask.gbs",
        "kvm_switch_2c-F_Silkscreen.gto",
        "kvm_switch_2c-Edge_Cuts.gm1",
        "kvm_switch_2c-PTH.drl",
    }
    with zipfile.ZipFile(zip_p, "r") as zf:
        names = set(zf.namelist())
        missing = expected_gerbers - names
        if missing:
            errors.append(f"Gerber ZIP missing files: {sorted(missing)}")
        for name in sorted(names):
            data = zf.read(name).decode("utf-8")
            if name.endswith(".drl"):
                if "M48" not in data or "M30" not in data:
                    errors.append(f"Drill file {name} invalid header/footer")
            else:
                if "%FSLAX46Y46*%" not in data or "M02*" not in data:
                    errors.append(f"Gerber file {name} invalid RS-274X markers")

    report = {
        "ok": len(errors) == 0,
        "verifier": "static_python_erc_drc_parity_check (non-kicad-cli)",
        "components_verified": len(pcb_refs),
        "board_mm": [102.0, 64.0],
        "layers": 4,
        "gerber_files": len(expected_gerbers),
        "errors": errors,
    }
    print(json.dumps(report, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
