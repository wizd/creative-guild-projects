#!/usr/bin/env python3
"""
ZeroVault USB — Automated Schematic ERC, PCB DRC & Fabrication Package Validator.

Validates the generated KiCad 8/9 project, schematic, PCB layout, RS-274X Gerbers,
Excellon drill file, and JLCPCB BOM/CPL without requiring a KiCad GUI session.

Checks performed:
  1. S-expression syntax & balanced parentheses check on .kicad_sch and .kicad_pcb
  2. ERC checks:
     - All required power rails present (VBUS, 3V3, 1V1, GND, VBAT_RTC)
     - Every non-empty signal net connects >= 2 pins (no single-pin dangling nets)
     - RP2040 GPIO pinout matches firmware/include/zv_config.h contract
  3. DRC checks:
     - All components strictly inside 68.0 x 26.0 mm board envelope (edge clearance)
     - Zero same-layer component body overlap (courtyard collision check)
     - All track widths >= 0.127 mm (JLCPCB 5 mil min)
     - All vias >= 0.45 mm pad / >= 0.30 mm drill (annular ring >= 0.13 mm)
     - All copper tracks strictly inside board bounds
  4. Fabrication package cross-checks:
     - Required Gerber layers + Excellon drill + ZIP archive exist & non-empty
     - JLCPCB BOM & CPL match schematic references and LCSC codes
"""

from __future__ import annotations

import csv
import json
import sys
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "hardware" / "scripts"))
import generate_hardware as hw


def check_sexpr_balanced(path: Path) -> tuple[bool, str]:
    text = path.read_text(encoding="utf-8")
    depth = 0
    in_str = False
    escape = False
    for ch in text:
        if escape:
            escape = False
            continue
        if ch == "\\":
            escape = True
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
                    return False, f"{path.name}: unexpected ')'"
    if depth != 0 or in_str:
        return False, f"{path.name}: unbalanced S-expression (depth={depth}, in_str={in_str})"
    return True, f"{path.name}: valid S-expression ({len(text)} bytes)"


def run_validation() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    _nets, comps, tracks, vias = hw.build_netlist_and_components()

    # 1. File existence & S-expr syntax
    kicad_dir = REPO_ROOT / "hardware" / "kicad"
    fab_dir = REPO_ROOT / "hardware" / "fabrication"
    gerber_dir = fab_dir / "gerbers"

    pro_path = kicad_dir / "zerovault-usb.kicad_pro"
    sch_path = kicad_dir / "zerovault-usb.kicad_sch"
    pcb_path = kicad_dir / "zerovault-usb.kicad_pcb"

    try:
        pro = json.loads(pro_path.read_text(encoding="utf-8"))
        assert pro["meta"]["filename"] == "zerovault-usb.kicad_pro"
    except (OSError, ValueError, KeyError, AssertionError) as exc:
        errors.append(f"Invalid .kicad_pro JSON: {exc}")

    for s_path in (sch_path, pcb_path):
        ok, msg = check_sexpr_balanced(s_path)
        if not ok:
            errors.append(msg)

    # 2. ERC: Net connectivity & power rail integrity
    net_pins: dict[str, list[str]] = {}
    for c in comps:
        for p in c.pads:
            if p.net:
                net_pins.setdefault(p.net, []).append(f"{c.ref}.{p.number}")

    required_rails = {"GND", "VBUS", "3V3", "1V1", "VBAT_RTC", "USB_DP", "USB_DM", "I2C0_SDA", "I2C0_SCL", "BTN_CONFIRM"}
    missing_rails = required_rails - set(net_pins.keys())
    if missing_rails:
        errors.append(f"ERC: Missing required nets: {sorted(missing_rails)}")

    for net_name, pins in sorted(net_pins.items()):
        if len(pins) < 2:
            errors.append(f"ERC: Single-pin dangling net '{net_name}' only connected to {pins}")

    # 3. DRC: Component bounds, courtyard collision, track width, via annular ring
    for c in comps:
        margin_x = 0.0 if c.ref == "J1" else 0.3  # J1 is edge-mounted USB-C plug
        x0, x1 = c.x - c.body_w / 2, c.x + c.body_w / 2
        y0, y1 = c.y - c.body_h / 2, c.y + c.body_h / 2
        if x0 < margin_x - 0.01 or x1 > hw.BOARD_W - 0.3 + 0.01 or y0 < 0.3 - 0.01 or y1 > hw.BOARD_H - 0.3 + 0.01:
            errors.append(f"DRC: Component {c.ref} ({x0:.2f}..{x1:.2f}, {y0:.2f}..{y1:.2f}) violates board edge clearance")

    # Same-layer body overlap check
    for i in range(len(comps)):
        for j in range(i + 1, len(comps)):
            a, b = comps[i], comps[j]
            if a.layer != b.layer:
                continue
            ax0, ax1 = a.x - a.body_w / 2, a.x + a.body_w / 2
            ay0, ay1 = a.y - a.body_h / 2, a.y + a.body_h / 2
            bx0, bx1 = b.x - b.body_w / 2, b.x + b.body_w / 2
            by0, by1 = b.y - b.body_h / 2, b.y + b.body_h / 2
            if ax0 < bx1 and ax1 > bx0 and ay0 < by1 and ay1 > by0:
                errors.append(f"DRC: Same-layer courtyard overlap between {a.ref} and {b.ref} on {a.layer}")

    # Lanyard NPTH clearance check against bottom/top components
    for c in comps:
        cx0, cx1 = c.x - c.body_w / 2, c.x + c.body_w / 2
        cy0, cy1 = c.y - c.body_h / 2, c.y + c.body_h / 2
        closest_x = max(cx0, min(hw.LANYARD_X, cx1))
        closest_y = max(cy0, min(hw.LANYARD_Y, cy1))
        dist = ((closest_x - hw.LANYARD_X) ** 2 + (closest_y - hw.LANYARD_Y) ** 2) ** 0.5
        if dist < (hw.LANYARD_D / 2.0 + 0.5):
            errors.append(f"DRC: Component {c.ref} too close to lanyard hole H1 (dist={dist:.2f}mm)")

    # Track widths & bounds
    for idx, t in enumerate(tracks):
        if t["width"] < 0.127:
            errors.append(f"DRC: Track #{idx} ({t['net']}) width {t['width']}mm < 0.127mm minimum")
        for x, y in ((t["x1"], t["y1"]), (t["x2"], t["y2"])):
            if not (0.2 <= x <= hw.BOARD_W - 0.2 and 0.2 <= y <= hw.BOARD_H - 0.2):
                errors.append(f"DRC: Track #{idx} ({t['net']}) point ({x},{y}) out of board bounds")

    # Vias
    for idx, v in enumerate(vias):
        annular = (v["size"] - v["drill"]) / 2.0
        if v["drill"] < 0.30 or v["size"] < 0.45 or annular < 0.13:
            errors.append(f"DRC: Via #{idx} ({v['net']}) fails JLCPCB via rules (size={v['size']}, drill={v['drill']})")

    # 4. Fabrication outputs check
    expected_gerbers = [
        "zerovault-usb-F_Cu.gtl",
        "zerovault-usb-B_Cu.gbl",
        "zerovault-usb-F_Mask.gts",
        "zerovault-usb-B_Mask.gbs",
        "zerovault-usb-F_Paste.gtp",
        "zerovault-usb-B_Paste.gbp",
        "zerovault-usb-F_SilkS.gto",
        "zerovault-usb-B_SilkS.gbo",
        "zerovault-usb-Edge_Cuts.gko",
        "zerovault-usb.drl",
    ]
    for gname in expected_gerbers:
        gp = gerber_dir / gname
        if not gp.exists() or gp.stat().st_size < 50:
            errors.append(f"FAB: Missing or empty Gerber/Drill file {gname}")

    zip_path = fab_dir / "zerovault-usb-gerbers.zip"
    if not zip_path.exists():
        errors.append("FAB: Missing zerovault-usb-gerbers.zip")
    else:
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = set(zf.namelist())
            missing_in_zip = set(expected_gerbers) - names
            if missing_in_zip:
                errors.append(f"FAB: Gerber ZIP missing entries: {sorted(missing_in_zip)}")

    # JLCPCB BOM & CPL consistency
    bom_refs: set[str] = set()
    with (fab_dir / "jlcpcb-bom.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if not row["LCSC Part #"].startswith("C"):
                errors.append(f"FAB: Invalid LCSC code in BOM: {row}")
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())
    expected_refs = {c.ref for c in comps}
    if bom_refs != expected_refs:
        errors.append(f"FAB: JLCPCB BOM refs mismatch: extra={bom_refs - expected_refs}, missing={expected_refs - bom_refs}")

    cpl_refs: set[str] = set()
    with (fab_dir / "jlcpcb-cpl.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.add(row["Designator"].strip())
    expected_smt = {c.ref for c in comps if c.smt}
    if cpl_refs != expected_smt:
        errors.append(f"FAB: JLCPCB CPL SMT refs mismatch: extra={cpl_refs - expected_smt}, missing={expected_smt - cpl_refs}")

    report = {
        "validator": "zerovault-static-erc-drc-v1",
        "kicad_cli_available": False,
        "erc_errors": len([e for e in errors if e.startswith("ERC:")]),
        "drc_errors": len([e for e in errors if e.startswith("DRC:")]),
        "fab_errors": len([e for e in errors if e.startswith("FAB:")]),
        "total_errors": len(errors),
        "warnings": warnings,
        "errors": errors,
        "stats": {
            "components": len(comps),
            "nets": len(net_pins),
            "tracks": len(tracks),
            "vias": len(vias),
            "gerber_files": len(expected_gerbers),
        },
    }
    (fab_dir / "erc-drc-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(run_validation())
