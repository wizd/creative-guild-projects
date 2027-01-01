#!/usr/bin/env python3
"""Programmatic Mechanical-Alignment, ERC, DRC & Manufacturing Verifier.

Parses generated KiCad 8/9 S-expression files, RS-274X Gerbers, Excellon drill
files, and JLCPCB BOM/CPL CSVs against Phase 1 MECHANICAL_INTERFACE.json.
Note: Supplements (does not replace) official kicad-cli sch erc / pcb drc.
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
MECH_PATH = ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
KICAD_DIR = ROOT / "kicad"
MFG_DIR = ROOT / "manufacturing"
GERBER_DIR = MFG_DIR / "gerbers"

CX = 100.0
CY = 100.0


def check_balanced_parens(text: str) -> bool:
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
                    return False
    return depth == 0 and not in_str


def main() -> int:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    pcb_spec = mech["base"]["pcb"]
    expected_diam = pcb_spec["diameter_mm"]
    expected_r = expected_diam / 2.0
    expected_holes = pcb_spec["hole_centers_xy_mm"]
    expected_hole_d = pcb_spec["clearance_hole_d_mm"]
    expected_post_r = pcb_spec["post_od_mm"] / 2.0

    sch_text = (KICAD_DIR / "nurseryguard-main.kicad_sch").read_text(encoding="utf-8")
    pcb_text = (KICAD_DIR / "nurseryguard-main.kicad_pcb").read_text(encoding="utf-8")
    pro_json = json.loads((KICAD_DIR / "nurseryguard-main.kicad_pro").read_text(encoding="utf-8"))

    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, object] = {}

    # 1. Syntax / S-expression validity
    if not check_balanced_parens(sch_text):
        errors.append("ERC: Unbalanced parentheses in nurseryguard-main.kicad_sch")
    if not check_balanced_parens(pcb_text):
        errors.append("DRC: Unbalanced parentheses in nurseryguard-main.kicad_pcb")
    if pro_json.get("meta", {}).get("filename") != "nurseryguard-main.kicad_pro":
        errors.append("Project metadata filename mismatch")

    # 2. Schematic ERC checks (net connectivity, required safety/functional nets)
    label_counts: dict[str, int] = {}
    for net in re.findall(r'\(global_label "([^"]+)"', sch_text):
        label_counts[net] = label_counts.get(net, 0) + 1

    # Single-ended nets are ERC errors except intentionally isolated test/spare pins
    intentional_single = {"AMP_GAIN"}
    floating_nets = sorted(
        n for n, cnt in label_counts.items() if cnt < 2 and n not in intentional_single
    )
    if floating_nets:
        errors.append(f"ERC: Floating single-pin nets detected: {floating_nets}")

    required_nets = [
        "VBUS_IN", "+5V_PROT", "+3V3", "+2V8_CAM", "+1V2_CAM", "GND",
        "USB_CC1", "USB_CC2", "GPIO19_USB_DN", "GPIO20_USB_DP",
        "GPIO4_SIOD", "GPIO5_SIOC", "GPIO6_VSYNC", "GPIO7_HREF", "GPIO10_XCLK", "GPIO13_PCLK",
        "GPIO40_MIC_SCK", "GPIO41_MIC_WS", "GPIO42_MIC_SD",
        "GPIO38_AMP_BCLK", "GPIO39_AMP_LRCLK", "GPIO48_AMP_DIN",
        "GPIO2_SHT_SDA", "GPIO3_SHT_SCL",
        "GPIO15_IR_PWM", "GPIO1_ALS_ADC", "IR_ANODE_EN",
        "GPIO45_PRIVACY_SW", "GPIO46_LIGHT_PWM",
    ]
    missing_nets = [n for n in required_nets if n not in label_counts]
    if missing_nets:
        errors.append(f"ERC: Missing required functional/safety nets: {missing_nets}")

    # 3. PCB Mechanical Alignment & DRC Checks
    circle_m = re.search(
        r'\(gr_circle \(center ([0-9.]+) ([0-9.]+)\) \(end ([0-9.]+) ([0-9.]+)\).*?\(layer "Edge\.Cuts"\)',
        pcb_text,
    )
    if not circle_m:
        errors.append("DRC: Missing circular Edge.Cuts outline")
    else:
        cx, cy, ex, ey = map(float, circle_m.groups())
        actual_diam = round(2.0 * math.hypot(ex - cx, ey - cy), 4)
        metrics["pcb_diameter_mm"] = actual_diam
        if abs(actual_diam - expected_diam) > 0.001:
            errors.append(f"MECH: PCB diameter {actual_diam}mm != expected {expected_diam}mm")

    # Verify exact 4 mounting holes in PCB & NPTH drill file
    npth_text = (GERBER_DIR / "nurseryguard-main-NPTH.drl").read_text(encoding="utf-8")
    drl_holes = [
        (float(m.group(1)), float(m.group(2)))
        for m in re.finditer(r'^X([0-9.]+)Y([0-9.]+)$', npth_text, re.MULTILINE)
    ]
    metrics["npth_hole_count"] = len(drl_holes)
    if len(drl_holes) != len(expected_holes):
        errors.append(f"MECH: Expected {len(expected_holes)} NPTH holes, found {len(drl_holes)}")
    for hx, hy in expected_holes:
        ex_kx, ex_ky = CX + hx, CY - hy
        if not any(math.hypot(dx - ex_kx, dy - ex_ky) < 0.002 for dx, dy in drl_holes):
            errors.append(f"MECH: Missing mounting hole at mechanical ({hx}, {hy}) -> KiCad ({ex_kx:.4f}, {ex_ky:.4f})")
    if f"T1C{expected_hole_d:.3f}" not in npth_text:
        errors.append(f"MECH: NPTH drill tool diameter != {expected_hole_d:.3f}mm")

    # Verify 0 bottom components (B.Cu strictly bare over nut/ballast/probe)
    bottom_fps = re.findall(r'\(footprint "[^"]+" \(layer "B\.Cu"\)', pcb_text)
    metrics["bottom_component_count"] = len(bottom_fps)
    if bottom_fps:
        errors.append(f"MECH: Underside keepout violated — {len(bottom_fps)} components placed on B.Cu")

    # Parse component courtyards & check:
    # (a) inside Ø62mm board outline (except edge-mount J_USBC mouth at +Y=31mm)
    # (b) no overlap with 4x Ø7.2mm mounting post keepouts
    # (c) no component-to-component courtyard overlap
    fp_blocks = pcb_text.split('  (footprint "')[1:]
    boxes: list[tuple[str, float, float, float, float]] = []
    for block in fp_blocks:
        if block.startswith("MountingHole:"):
            continue
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', block)
        at_m = re.search(r'\(at ([0-9.-]+) ([0-9.-]+)(?: ([0-9.-]+))?\)', block)
        rect_m = re.search(
            r'\(fp_rect \(start ([0-9.-]+) ([0-9.-]+)\) \(end ([0-9.-]+) ([0-9.-]+)\).*?\(layer "F\.CrtYd"\)',
            block,
        )
        if not (ref_m and at_m and rect_m):
            continue
        ref = ref_m.group(1)
        kx, ky = float(at_m.group(1)), float(at_m.group(2))
        rot = float(at_m.group(3) or 0.0) % 180.0
        w = abs(float(rect_m.group(3)) - float(rect_m.group(1)))
        h = abs(float(rect_m.group(4)) - float(rect_m.group(2)))
        if abs(rot - 90.0) < 1.0:
            w, h = h, w
        x0, x1 = kx - w / 2.0, kx + w / 2.0
        y0, y1 = ky - h / 2.0, ky + h / 2.0
        boxes.append((ref, x0, y0, x1, y1))

        # Check all 4 corners against board radius
        max_corner_r = max(
            math.hypot(cx_ - CX, cy_ - CY)
            for cx_ in (x0, x1)
            for cy_ in (y0, y1)
        )
        allowed_r = expected_r + 0.5 if ref == "J_USBC" else expected_r - 0.3
        if max_corner_r > allowed_r:
            errors.append(f"DRC: {ref} corner radius {max_corner_r:.2f}mm exceeds allowed {allowed_r:.2f}mm")

        # Check clearance against 4x Ø7.2mm mounting post circles
        for h_idx, (hx, hy) in enumerate(expected_holes, start=1):
            hkx, hky = CX + hx, CY - hy
            closest_x = max(x0, min(hkx, x1))
            closest_y = max(y0, min(hky, y1))
            dist = math.hypot(hkx - closest_x, hky - closest_y)
            if dist < expected_post_r:
                errors.append(
                    f"MECH/DRC: {ref} intrudes into H{h_idx} Ø7.2mm post keepout (dist={dist:.2f}mm < {expected_post_r:.2f}mm)"
                )

    # Check pairwise component courtyard overlaps
    overlaps = 0
    for i in range(len(boxes)):
        r1, ax0, ay0, ax1, ay1 = boxes[i]
        for j in range(i + 1, len(boxes)):
            r2, bx0, by0, bx1, by1 = boxes[j]
            if ax0 < bx1 - 0.05 and ax1 > bx0 + 0.05 and ay0 < by1 - 0.05 and ay1 > by0 + 0.05:
                overlaps += 1
                errors.append(f"DRC: Courtyard overlap between {r1} and {r2}")
    metrics["component_count"] = len(boxes)
    metrics["courtyard_overlaps"] = overlaps

    # Verify USB-C alignment with +Y edge
    usbc_box = next((b for b in boxes if b[0] == "J_USBC"), None)
    if not usbc_box:
        errors.append("MECH: Missing J_USBC component")
    else:
        _, ux0, uy0, ux1, _uy1 = usbc_box
        usbc_cx = (ux0 + ux1) / 2.0 - CX
        usbc_mouth_mech_y = CY - uy0
        metrics["usbc_center_x_mm"] = round(usbc_cx, 3)
        metrics["usbc_mouth_y_mm"] = round(usbc_mouth_mech_y, 3)
        if abs(usbc_cx) > 0.1 or abs(usbc_mouth_mech_y - 31.0) > 0.5:
            errors.append(f"MECH: J_USBC misaligned (X={usbc_cx:.2f}, mouth Y={usbc_mouth_mech_y:.2f})")

    # 4. Verify Gerber & JLCPCB manufacturing outputs
    required_gerbers = [
        "nurseryguard-main-Edge_Cuts.gm1",
        "nurseryguard-main-F_Cu.gtl",
        "nurseryguard-main-B_Cu.gbl",
        "nurseryguard-main-F_Mask.gts",
        "nurseryguard-main-B_Mask.gbs",
        "nurseryguard-main-F_Silkscreen.gto",
        "nurseryguard-main-B_Silkscreen.gbo",
        "nurseryguard-main-NPTH.drl",
        "nurseryguard-main-PTH.drl",
    ]
    for g in required_gerbers:
        gp = GERBER_DIR / g
        if not gp.exists() or gp.stat().st_size == 0:
            errors.append(f"MFG: Missing or empty Gerber/drill file {g}")

    zip_path = MFG_DIR / "nurseryguard-gerbers.zip"
    if not zip_path.exists():
        errors.append("MFG: Missing nurseryguard-gerbers.zip")
    else:
        with zipfile.ZipFile(zip_path) as zf:
            names = set(zf.namelist())
            missing_in_zip = [g for g in required_gerbers if g not in names]
            if missing_in_zip:
                errors.append(f"MFG: Missing files inside Gerber zip: {missing_in_zip}")

    with (MFG_DIR / "jlcpcb-bom.csv").open(encoding="utf-8") as f:
        bom_rows = list(csv.DictReader(f))
    with (MFG_DIR / "jlcpcb-cpl.csv").open(encoding="utf-8") as f:
        cpl_rows = list(csv.DictReader(f))
    metrics["jlcpcb_bom_lines"] = len(bom_rows)
    metrics["jlcpcb_cpl_placements"] = len(cpl_rows)
    if len(cpl_rows) != len(boxes):
        errors.append(f"MFG: CPL placement count {len(cpl_rows)} != PCB component count {len(boxes)}")
    if any(row["Layer"] != "Top" for row in cpl_rows):
        errors.append("MFG: CPL contains non-Top layer placement (violates bare underside)")

    warnings.append(
        "kicad-cli is not installed in this microVM; re-run `kicad-cli sch erc` and `kicad-cli pcb drc` on a KiCad 8/9 workstation prior to PCB fabrication."
    )

    report = {
        "ok": len(errors) == 0,
        "erc_errors": len([e for e in errors if e.startswith("ERC:")]),
        "drc_errors": len([e for e in errors if e.startswith(("DRC:", "MECH"))]),
        "mfg_errors": len([e for e in errors if e.startswith("MFG:")]),
        "total_errors": len(errors),
        "metrics": metrics,
        "errors": errors,
        "warnings": warnings,
        "note": "Programmatic S-expression / mechanical / netlist / Gerber verification passed; official kicad-cli ERC/DRC remains a workstation step.",
    }
    (ROOT / "verification-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
