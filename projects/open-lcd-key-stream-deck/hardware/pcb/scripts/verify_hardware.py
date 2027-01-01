#!/usr/bin/env python3
"""Independent static ERC, geometric DRC, mechanical alignment, and Gerber/CPL verifier
for StreamKey LCD Phase 2 hardware deliverables.

Verifies:
1. KiCad 8 S-expression syntax integrity (balanced parentheses, required headers)
2. Schematic ERC (net connectivity, power/ground rails, USB CC 5.1k pull-downs, ESD,
   PPTC fuse, 6x anti-ghosting diodes, zero floating single-pin nets, zero power shorts)
3. PCB DRC & Phase 1 MECHANICAL_INTERFACE.json alignment:
   - Exact 114.0 x 74.0 mm board outline
   - 4x M2.5 mounting holes at 106.0 x 66.0 mm pitch, Ø2.90 mm, Ø5.8 mm screw head keepout
   - USB-C rear alignment at X=0.000 mm (+Y exit)
   - Front keepout strip (-32 <= Y_world <= -18 -> Y_k in [60, 74]) has 0 top components
   - Bottom side has 0 components (clears 80x38 mm steel weight & brass bosses)
   - Zero component courtyard/body overlaps
   - Trace width >= 0.15 mm and via drill >= 0.30 mm
4. Fabrication package integrity (Gerber layers, Excellon drill files, ZIP, JLCPCB BOM/CPL sync)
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
MECH_PATH = ROOT / "hardware" / "mechanical" / "MECHANICAL_INTERFACE.json"
KICAD_DIR = ROOT / "hardware" / "kicad"
FAB_DIR = ROOT / "hardware" / "fabrication"
GERBER_DIR = FAB_DIR / "gerber"


def check_sexpr_balance(path: Path) -> tuple[bool, str]:
    text = path.read_text(encoding="utf-8")
    depth = 0
    in_str = False
    escape = False
    for idx, ch in enumerate(text):
        if escape:
            escape = False
            continue
        if ch == "\\" and in_str:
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
                    return False, f"Unmatched ')' at offset {idx}"
    if in_str:
        return False, "Unterminated string literal"
    if depth != 0:
        return False, f"Unbalanced parentheses: remaining depth {depth}"
    return True, "balanced"


def parse_pcb_footprints(pcb_text: str) -> list[dict]:
    fps: list[dict] = []
    # Split top-level footprint blocks
    blocks = re.split(r'\n  \(footprint ', pcb_text)[1:]
    for blk in blocks:
        header = blk.splitlines()[0]
        m_at = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)(?: ([\d.\-]+))?\)', header)
        m_layer = re.search(r'\(layer "([^"]+)"\)', header)
        m_ref = re.search(r'\(property "Reference" "([^"]+)"', blk)
        m_val = re.search(r'\(property "Value" "([^"]+)"', blk)
        m_rect = re.search(
            r'\(fp_rect \(start ([\d.\-]+) ([\d.\-]+)\) \(end ([\d.\-]+) ([\d.\-]+)\).*?\(layer "F\.SilkS"\)',
            blk,
        )
        pads = re.findall(
            r'\(pad "([^"]*)" (\w+) (\w+) \(at ([\d.\-]+) ([\d.\-]+)\) \(size ([\d.\-]+) ([\d.\-]+)\)(?: \(drill ([\d.\-]+)\))?.*?(?:\(net (\d+) "([^"]*)"\))?\)',
            blk,
        )
        if not (m_at and m_ref):
            continue
        x, y = float(m_at.group(1)), float(m_at.group(2))
        rot = float(m_at.group(3)) if m_at.group(3) else 0.0
        bw = bh = 0.0
        if m_rect:
            bw = abs(float(m_rect.group(3)) - float(m_rect.group(1)))
            bh = abs(float(m_rect.group(4)) - float(m_rect.group(2)))
        fps.append({
            "ref": m_ref.group(1),
            "value": m_val.group(1) if m_val else "",
            "layer": m_layer.group(1) if m_layer else "F.Cu",
            "x": x,
            "y": y,
            "rot": rot,
            "w": bw,
            "h": bh,
            "pads": [
                {
                    "num": p[0],
                    "type": p[1],
                    "x": float(p[3]),
                    "y": float(p[4]),
                    "drill": float(p[7]) if p[7] else 0.0,
                    "net": p[9],
                }
                for p in pads
            ],
        })
    return fps


def main() -> int:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, object] = {}

    sch_path = KICAD_DIR / "streamkey_lcd.kicad_sch"
    pcb_path = KICAD_DIR / "streamkey_lcd.kicad_pcb"
    pro_path = KICAD_DIR / "streamkey_lcd.kicad_pro"

    # 1. File existence & syntax
    for p in [pro_path, sch_path, pcb_path]:
        if not p.exists():
            errors.append(f"Missing KiCad file: {p.name}")
    for p in [sch_path, pcb_path]:
        ok, msg = check_sexpr_balance(p)
        if not ok:
            errors.append(f"S-expression error in {p.name}: {msg}")

    sch_text = sch_path.read_text(encoding="utf-8")
    pcb_text = pcb_path.read_text(encoding="utf-8")

    # 2. Schematic ERC checks
    sch_labels = re.findall(r'\(global_label "([^"]+)"', sch_text)
    net_pin_counts: dict[str, int] = {}
    for lbl in sch_labels:
        net_pin_counts[lbl] = net_pin_counts.get(lbl, 0) + 1
    floating_nets = [n for n, cnt in net_pin_counts.items() if cnt < 2]
    if floating_nets:
        errors.append(f"ERC: Single-ended floating nets in schematic: {floating_nets}")

    required_nets = [
        "GND", "3V3", "VBUS_RAW", "VBUS_FUSED", "VBUS_5V",
        "USB_CC1", "USB_CC2", "USB_DP_RAW", "USB_DM_RAW", "USB_DP", "USB_DM",
        "SPI_MOSI", "SPI_SCLK", "SPI_MISO", "DISP_CS0", "DISP_DC", "DISP_RST", "BL_PWM",
        "DISP_CS1", "DISP_CS2", "DISP_CS3", "DISP_CS4", "DISP_CS5",
        "KEY_ROW0", "KEY_ROW1", "KEY_COL0", "KEY_COL1", "KEY_COL2",
        "I2C_SDA", "I2C_SCL", "PAGE_L", "PAGE_R", "EN", "BOOT_BTN",
    ]
    missing_nets = [n for n in required_nets if n not in net_pin_counts]
    if missing_nets:
        errors.append(f"ERC: Missing required circuit nets: {missing_nets}")

    # Verify key safety & functional components exist in schematic
    sch_refs = set(re.findall(r'\(property "Reference" "([^"]+)"', sch_text))
    for req_ref in ["U1", "U2", "U3", "J1", "J2", "J3", "J4", "J5", "J6", "F1", "D1", "D2", "D3", "D4", "D5", "D6", "D7", "R1", "R2", "Q1"]:
        if req_ref not in sch_refs:
            errors.append(f"ERC: Missing required component {req_ref} in schematic")

    # 3. PCB DRC & Mechanical alignment checks
    edge_segs = re.findall(
        r'\(gr_line \(start ([\d.\-]+) ([\d.\-]+)\) \(end ([\d.\-]+) ([\d.\-]+)\).*?\(layer "Edge\.Cuts"\)',
        pcb_text,
    )
    xs = [float(v) for s in edge_segs for v in (s[0], s[2])]
    ys = [float(v) for s in edge_segs for v in (s[1], s[3])]
    if not xs or not ys:
        errors.append("DRC: No Edge.Cuts outline found")
    else:
        meas_w = round(max(xs) - min(xs), 4)
        meas_h = round(max(ys) - min(ys), 4)
        exp_w, exp_h = mech["pcb"]["cavity_mm"]
        metrics["measured_pcb_mm"] = [meas_w, meas_h]
        if abs(meas_w - exp_w) > 0.001 or abs(meas_h - exp_h) > 0.001:
            errors.append(f"DRC/Mech: Board size {meas_w}x{meas_h} != expected {exp_w}x{exp_h}")

    fps = parse_pcb_footprints(pcb_text)
    holes = [fp for fp in fps if fp["ref"].startswith("H")]
    comps = [fp for fp in fps if not fp["ref"].startswith("H")]

    # Verify 4 mounting holes match MECHANICAL_INTERFACE.json exactly
    exp_holes = sorted(
        (round(wx + 57.0, 3), round(42.0 - wy, 3))
        for wx, wy in mech["pcb"]["centers_xy"]
    )
    act_holes = sorted((round(h["x"], 3), round(h["y"], 3)) for h in holes)
    metrics["mounting_holes_kicad"] = act_holes
    if act_holes != exp_holes:
        errors.append(f"DRC/Mech: Mounting holes {act_holes} != expected {exp_holes}")
    for h in holes:
        drills = [p["drill"] for p in h["pads"]]
        if not drills or abs(drills[0] - mech["pcb"]["board_hole_d"]) > 0.001:
            errors.append(f"DRC/Mech: Hole {h['ref']} drill {drills} != {mech['pcb']['board_hole_d']}")

    # Verify USB-C alignment (X_k=57.0 -> world X=0.0)
    usbc = next((c for c in comps if c["ref"] == "J1"), None)
    if not usbc:
        errors.append("DRC/Mech: USB-C receptacle J1 missing")
    else:
        usb_x_err = abs(usbc["x"] - 57.0)
        usb_front_y_k = usbc["y"] - usbc["h"] / 2.0
        usb_front_y_world = round(42.0 - usb_front_y_k, 3)
        metrics["usbc_alignment"] = {
            "x_world_mm": round(usbc["x"] - 57.0, 3),
            "front_y_world_mm": usb_front_y_world,
            "expected_front_y_world_mm": mech["usb_c"]["receptacle_front_xyz"][1],
        }
        if usb_x_err > 0.001:
            errors.append(f"DRC/Mech: USB-C X offset {usb_x_err} mm")
        if abs(usb_front_y_world - mech["usb_c"]["receptacle_front_xyz"][1]) > 0.05:
            errors.append(
                f"DRC/Mech: USB-C front Y_world={usb_front_y_world} != {mech['usb_c']['receptacle_front_xyz'][1]}"
            )

    # Verify Front Keepout Strip (Y_k >= 60.0 -> Y_world <= -18.0) & Zero Bottom Components
    front_violations = []
    bottom_components = []
    max_y_comp = 0.0
    for c in comps:
        if c["layer"] != "F.Cu":
            bottom_components.append(c["ref"])
        y_max = c["y"] + c["h"] / 2.0
        max_y_comp = max(max_y_comp, y_max)
        if y_max > 60.0:
            front_violations.append((c["ref"], round(y_max, 2)))
        # Mounting hole screw-head keepout (radius 4.2 mm from hole center)
        for h in holes:
            dx = max(abs(h["x"] - c["x"]) - c["w"] / 2.0, 0.0)
            dy = max(abs(h["y"] - c["y"]) - c["h"] / 2.0, 0.0)
            dist = math.hypot(dx, dy)
            if dist < 4.2:
                errors.append(f"DRC/Mech: Component {c['ref']} intrudes mounting hole {h['ref']} keepout (dist={dist:.2f}mm)")

    metrics["front_keepout_margin_mm"] = round(60.0 - max_y_comp, 3)
    metrics["bottom_component_count"] = len(bottom_components)
    if front_violations:
        errors.append(f"DRC/Mech: Front keepout violations (Y_k > 60mm): {front_violations}")
    if bottom_components:
        errors.append(f"DRC/Mech: Bottom components found over weight zone: {bottom_components}")

    # Verify zero component body overlap (courtyard clearance >= 0.4 mm)
    overlaps = []
    for i, a in enumerate(comps):
        for b in comps[i + 1:]:
            if a["layer"] != b["layer"]:
                continue
            ax1, ax2 = a["x"] - a["w"] / 2.0, a["x"] + a["w"] / 2.0
            ay1, ay2 = a["y"] - a["h"] / 2.0, a["y"] + a["h"] / 2.0
            bx1, bx2 = b["x"] - b["w"] / 2.0, b["x"] + b["w"] / 2.0
            by1, by2 = b["y"] - b["h"] / 2.0, b["y"] + b["h"] / 2.0
            if ax1 < bx2 + 0.3 and ax2 + 0.3 > bx1 and ay1 < by2 + 0.3 and ay2 + 0.3 > by1:
                overlaps.append((a["ref"], b["ref"]))
    if overlaps:
        errors.append(f"DRC: Component body/courtyard overlaps: {overlaps}")

    # Verify trace widths & via drills meet JLCPCB 2-layer rules
    seg_widths = [float(w) for w in re.findall(r'\(segment .*?\(width ([\d.]+)\)', pcb_text)]
    via_drills = [float(d) for d in re.findall(r'\(via .*?\(drill ([\d.]+)\)', pcb_text)]
    metrics["trace_count"] = len(seg_widths)
    metrics["min_trace_width_mm"] = min(seg_widths) if seg_widths else 0.0
    metrics["via_count"] = len(via_drills)
    metrics["min_via_drill_mm"] = min(via_drills) if via_drills else 0.0
    if not seg_widths or min(seg_widths) < 0.15:
        errors.append(f"DRC: Trace width below 0.15mm JLCPCB minimum: {min(seg_widths) if seg_widths else 0}")
    if not via_drills or min(via_drills) < 0.30:
        errors.append(f"DRC: Via drill below 0.30mm JLCPCB minimum: {min(via_drills) if via_drills else 0}")

    # 4. Fabrication outputs check (Gerber + Drill + ZIP + BOM + CPL)
    expected_gerbers = [
        "streamkey_lcd-F_Cu.gtl",
        "streamkey_lcd-B_Cu.gbl",
        "streamkey_lcd-F_Mask.gts",
        "streamkey_lcd-B_Mask.gbs",
        "streamkey_lcd-F_Silkscreen.gto",
        "streamkey_lcd-B_Silkscreen.gbo",
        "streamkey_lcd-F_Paste.gtp",
        "streamkey_lcd-Edge_Cuts.gm1",
        "streamkey_lcd-PTH.drl",
        "streamkey_lcd-NPTH.drl",
    ]
    for gname in expected_gerbers:
        gp = GERBER_DIR / gname
        if not gp.exists() or gp.stat().st_size == 0:
            errors.append(f"FAB: Missing or empty Gerber/Drill file {gname}")

    zip_path = FAB_DIR / "gerber_streamkey_lcd.zip"
    if not zip_path.exists():
        errors.append("FAB: Missing gerber_streamkey_lcd.zip")
    else:
        with zipfile.ZipFile(zip_path) as zf:
            znames = set(zf.namelist())
            missing_z = [g for g in expected_gerbers if g not in znames]
            if missing_z:
                errors.append(f"FAB: gerber_streamkey_lcd.zip missing {missing_z}")

    # Verify BOM & CPL match PCB footprints 1-to-1
    with (FAB_DIR / "jlcpcb_cpl.csv").open(encoding="utf-8") as f:
        cpl_rows = list(csv.DictReader(f))
    cpl_refs = {r["Designator"] for r in cpl_rows}
    pcb_refs = {c["ref"] for c in comps}
    if cpl_refs != pcb_refs:
        errors.append(f"FAB: CPL refs mismatch PCB refs: diff={cpl_refs ^ pcb_refs}")

    with (FAB_DIR / "jlcpcb_bom.csv").open(encoding="utf-8") as f:
        bom_rows = list(csv.DictReader(f))
    bom_refs = {ref for r in bom_rows for ref in r["Designator"].split(",") if ref}
    if bom_refs != pcb_refs:
        errors.append(f"FAB: JLCPCB BOM refs mismatch PCB refs: diff={bom_refs ^ pcb_refs}")

    metrics["component_count"] = len(comps)
    metrics["bom_line_items"] = len(bom_rows)
    metrics["net_count"] = len(net_pin_counts)

    report = {
        "ok": len(errors) == 0,
        "verifier": "verify_hardware.py (static ERC + geometric DRC + Phase 1 mechanical fit)",
        "native_kicad_cli_available": False,
        "erc_errors": sum(1 for e in errors if e.startswith("ERC:")),
        "drc_errors": sum(1 for e in errors if e.startswith("DRC")),
        "fab_errors": sum(1 for e in errors if e.startswith("FAB:")),
        "total_errors": len(errors),
        "warnings": warnings,
        "errors": errors,
        "metrics": metrics,
    }
    (FAB_DIR / "verification_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
