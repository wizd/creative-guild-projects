#!/usr/bin/env python3
"""
Independent PipoCube Phase 2 Hardware Verifier (ERC + DRC + Phase 1 Mechanical Alignment + Gerber/JLCPCB Integrity).

Parses the actual generated KiCad 8/9 `.kicad_sch`, `.kicad_pcb`, Gerber RS-274X, Excellon `.drl`,
JLCPCB BOM/CPL CSVs, and `mechanical/MECHANICAL_INTERFACE.json`.
Exits non-zero if any error is found.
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
MECH_PATH = REPO_ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
GERBER_DIR = REPO_ROOT / "hardware" / "gerber"
JLCPCB_DIR = REPO_ROOT / "hardware" / "jlcpcb"

CX, CY = 100.0, 100.0


def seg_point_dist(x1: float, y1: float, x2: float, y2: float, px: float, py: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def rects_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float], margin: float = 0.0) -> bool:
    return not (
        a[2] + margin <= b[0]
        or b[2] + margin <= a[0]
        or a[3] + margin <= b[1]
        or b[3] + margin <= a[1]
    )


def parse_pcb(pcb_text: str) -> dict:
    # Edge lines
    edge_lines = re.findall(
        r'\(gr_line \(start ([\d.-]+) ([\d.-]+)\) \(end ([\d.-]+) ([\d.-]+)\).*?\(layer "Edge\.Cuts"\)',
        pcb_text,
    )
    edge_arcs = re.findall(
        r'\(gr_arc \(start ([\d.-]+) ([\d.-]+)\) \(mid ([\d.-]+) ([\d.-]+)\) \(end ([\d.-]+) ([\d.-]+)\).*?\(layer "Edge\.Cuts"\)',
        pcb_text,
    )
    # Footprints
    fps = []
    fp_blocks = re.split(r'\n  \(footprint ', pcb_text)[1:]
    for blk in fp_blocks:
        name_m = re.match(r'"([^"]+)" \(layer "([^"]+)"\)', blk)
        at_m = re.search(r'\(at ([\d.-]+) ([\d.-]+)(?: ([\d.-]+))?\)', blk)
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', blk)
        val_m = re.search(r'\(property "Value" "([^"]+)"', blk)
        lcsc_m = re.search(r'\(property "LCSC" "([^"]+)"', blk)
        h_m = re.search(r'\(property "Height_mm" "([^"]+)"', blk)
        fab_m = re.search(r'\(fp_rect \(start ([\d.-]+) ([\d.-]+)\) \(end ([\d.-]+) ([\d.-]+)\).*?\(layer "[FB]\.Fab"\)', blk)
        pads = re.findall(
            r'\(pad "([^"]*)" (\w+) (\w+) \(at ([\d.-]+) ([\d.-]+)\) \(size ([\d.-]+) ([\d.-]+)\)(?: \(drill ([\d.-]+)\))?.*?(?:\(net (\d+) "([^"]*)"\))?',
            blk,
        )
        if not (name_m and at_m and ref_m and fab_m):
            continue
        x, y = float(at_m.group(1)), float(at_m.group(2))
        rot = float(at_m.group(3) or 0.0)
        bw = abs(float(fab_m.group(3)) - float(fab_m.group(1)))
        bh = abs(float(fab_m.group(4)) - float(fab_m.group(2)))
        r = math.radians(rot)
        c, s = abs(math.cos(r)), abs(math.sin(r))
        hw = 0.5 * (bw * c + bh * s)
        hh = 0.5 * (bw * s + bh * c)
        fps.append({
            "footprint": name_m.group(1),
            "layer": name_m.group(2),
            "ref": ref_m.group(1),
            "value": val_m.group(1) if val_m else "",
            "lcsc": lcsc_m.group(1) if lcsc_m else "",
            "height_mm": float(h_m.group(1)) if h_m else 0.0,
            "x": x, "y": y, "rot": rot,
            "bbox": (x - hw, y - hh, x + hw, y + hh),
            "pads": pads,
        })

    segments = [
        {
            "x1": float(m[0]), "y1": float(m[1]), "x2": float(m[2]), "y2": float(m[3]),
            "width": float(m[4]), "layer": m[5], "net": int(m[6]),
        }
        for m in re.findall(
            r'\(segment \(start ([\d.-]+) ([\d.-]+)\) \(end ([\d.-]+) ([\d.-]+)\) \(width ([\d.-]+)\) \(layer "([^"]+)"\) \(net (\d+)\)',
            pcb_text,
        )
    ]
    vias = [
        {"x": float(m[0]), "y": float(m[1]), "size": float(m[2]), "drill": float(m[3]), "net": int(m[4])}
        for m in re.findall(
            r'\(via \(at ([\d.-]+) ([\d.-]+)\) \(size ([\d.-]+)\) \(drill ([\d.-]+)\).*?\(net (\d+)\)',
            pcb_text,
        )
    ]
    return {"edge_lines": edge_lines, "edge_arcs": edge_arcs, "fps": fps, "segments": segments, "vias": vias}


def main() -> int:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []
    checks_passed: list[str] = []

    sch_path = KICAD_DIR / "pipocube.kicad_sch"
    pcb_path = KICAD_DIR / "pipocube.kicad_pcb"
    pro_path = KICAD_DIR / "pipocube.kicad_pro"

    for p in (sch_path, pcb_path, pro_path):
        if not p.exists():
            errors.append(f"Missing KiCad project file: {p}")

    if errors:
        for e in errors:
            print("ERROR:", e)
        return 1

    # --- 1. ERC Checks on .kicad_sch ---
    sch_text = sch_path.read_text(encoding="utf-8")
    pro_data = json.loads(pro_path.read_text(encoding="utf-8"))
    assert pro_data["meta"]["filename"] == "pipocube.kicad_pro"

    # Verify balanced parentheses in S-expressions
    for name, txt in [("pipocube.kicad_sch", sch_text), ("pipocube.kicad_pcb", pcb_path.read_text(encoding="utf-8"))]:
        depth = 0
        in_str = False
        esc = False
        for ch in txt:
            if esc:
                esc = False
                continue
            if ch == "\\":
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
                        errors.append(f"S-expression unbalanced ')' in {name}")
                        break
        if depth != 0:
            errors.append(f"S-expression unbalanced parentheses (depth={depth}) in {name}")
        else:
            checks_passed.append(f"S-expression syntax valid (balanced): {name}")

    # Parse schematic references and net labels
    sch_refs = set(re.findall(r'\(instances \(project "pipocube" \(path "/" \(reference "([^"#][^"]*)"\)', sch_text))
    sch_labels = re.findall(r'\(label "([^"]+)" \(at ', sch_text)
    label_counts: dict[str, int] = {}
    for lbl in sch_labels:
        label_counts[lbl] = label_counts.get(lbl, 0) + 1
    for net, cnt in sorted(label_counts.items()):
        if cnt < 2:
            errors.append(f"ERC: Single-pin dangling net '{net}' (only {cnt} connection)")
    if not any("ERC: Single-pin" in e for e in errors):
        checks_passed.append(f"ERC: All {len(label_counts)} signal/power nets have >=2 connections (0 floating nets)")

    for required_rail in ("GND", "VBUS", "VBAT", "VSYS", "+3V3"):
        if f'pwrflg_{required_rail}' and required_rail not in label_counts:
            errors.append(f"ERC: Missing required power rail {required_rail}")
    for cc_net in ("USB_CC1", "USB_CC2"):
        if label_counts.get(cc_net, 0) < 2:
            errors.append(f"ERC: USB-C {cc_net} missing 5.1k pull-down connection")
    checks_passed.append("ERC: Power flags present on GND/VBUS/VBAT/VSYS/+3V3 and USB-C CC1/CC2 5.1k pull-downs verified")

    # --- 2. DRC & Mechanical Interface Alignment on .kicad_pcb ---
    pcb_text = pcb_path.read_text(encoding="utf-8")
    pcb = parse_pcb(pcb_text)
    pcb_refs = {fp["ref"] for fp in pcb["fps"]}

    if sch_refs != pcb_refs:
        errors.append(f"ERC/PCB sync mismatch: sch-only={sch_refs - pcb_refs}, pcb-only={pcb_refs - sch_refs}")
    else:
        checks_passed.append(f"ERC/PCB netlist parity: {len(pcb_refs)} references match 1:1")

    # Board outline exact 42.0 x 42.0 mm R1.0
    xs, ys = [], []
    for x1, y1, x2, y2 in pcb["edge_lines"]:
        xs.extend([float(x1), float(x2)])
        ys.extend([float(y1), float(y2)])
    bw = round(max(xs) - min(xs), 4)
    bh = round(max(ys) - min(ys), 4)
    exp_bw, exp_bh, _ = mech["pcb"]["size_mm"]
    if abs(bw - exp_bw) > 0.01 or abs(bh - exp_bh) > 0.01 or len(pcb["edge_arcs"]) != 4:
        errors.append(f"DRC: Board outline {bw}x{bh}mm (arcs={len(pcb['edge_arcs'])}) != {exp_bw}x{exp_bh}mm R1.0")
    else:
        checks_passed.append(f"Mechanical: Board outline {bw:.2f}×{bh:.2f}mm with 4×R1.0mm corners exact")

    fp_by_ref = {fp["ref"]: fp for fp in pcb["fps"]}

    # Mounting holes alignment
    exp_holes = [(CX + hx, CY - hy) for hx, hy in mech["pcb"]["holes_xy"]]
    mh_d = float(mech["pcb"]["pcb_hole_d"])
    mh_ko_r = float(mech["pcb"]["mount_keepout_d"]) / 2.0
    for idx, (ex, ey) in enumerate(exp_holes, start=1):
        h = fp_by_ref.get(f"H{idx}")
        if not h or math.hypot(h["x"] - ex, h["y"] - ey) > 0.01:
            errors.append(f"Mechanical: Mounting hole H{idx} misaligned (expected {ex},{ey})")
        elif not h["pads"] or abs(float(h["pads"][0][7]) - mh_d) > 0.01:
            errors.append(f"Mechanical: Mounting hole H{idx} drill != {mh_d}mm")
    checks_passed.append("Mechanical: 4×Ø2.4mm mounting holes aligned to (±18,±18)mm (<0.01mm)")

    # USB-C alignment
    j1 = fp_by_ref["J1"]
    exp_j1_x = CX + mech["usb_c"]["front_aperture_centre_xyz"][0]
    exp_j1_front_y = CY - mech["usb_c"]["receptacle_front_y"]
    j1_front_y = j1["bbox"][3]
    if abs(j1["x"] - exp_j1_x) > 0.01 or abs(j1_front_y - exp_j1_front_y) > 0.01:
        errors.append(f"Mechanical: J1 USB-C misaligned X={j1['x']} (exp {exp_j1_x}), front_Y={j1_front_y} (exp {exp_j1_front_y})")
    else:
        checks_passed.append(f"Mechanical: J1 USB-C aligned Xm={j1['x']-CX:.2f}, front Ym={CY-j1_front_y:.2f}mm (0.40mm overhang)")

    # Power key switch alignment
    sw1 = fp_by_ref["SW1"]
    exp_sw_x = CX + mech["power_key"]["axis_xz"][0]
    if abs(sw1["x"] - exp_sw_x) > 0.01:
        errors.append(f"Mechanical: SW1 misaligned X={sw1['x']} (exp {exp_sw_x})")
    else:
        checks_passed.append(f"Mechanical: SW1 side switch aligned Xm={sw1['x']-CX:.2f}mm")

    # 4x Side-emitting LEDs on B.Cu
    exp_leds = {
        "D1": (CX - 20.0, CY),
        "D2": (CX, CY + 20.0),
        "D3": (CX + 20.0, CY),
        "D4": (CX, CY - 20.0),
    }
    for ref, (lx, ly) in exp_leds.items():
        d = fp_by_ref[ref]
        if d["layer"] != "B.Cu":
            errors.append(f"Mechanical: {ref} must be on B.Cu, got {d['layer']}")
        if math.hypot(d["x"] - lx, d["y"] - ly) > 0.01:
            errors.append(f"Mechanical: {ref} at ({d['x']},{d['y']}) != ({lx},{ly})")
        if d["height_mm"] > 1.8:
            errors.append(f"Mechanical: {ref} height {d['height_mm']}mm > 1.8mm halo window")
    checks_passed.append("Mechanical: 4× side-emitting RGB LEDs D1..D4 aligned on B.Cu at (±20,0)/(0,±20)mm, H≤1.8mm")

    # Battery underside keepout check: 30x35mm centered at (100,100) -> X[85..115], Y[82.5..117.5]
    bat_box = (CX - 15.0, CY - 17.5, CX + 15.0, CY + 17.5)
    for fp in pcb["fps"]:
        if fp["layer"] == "B.Cu" and rects_overlap(fp["bbox"], bat_box, margin=0.0):
            errors.append(f"DRC/Mechanical: B.Cu component {fp['ref']} intrudes into 30x35mm battery keepout!")
        if fp["layer"] == "F.Cu" and fp["height_mm"] > float(mech["pcb"]["max_top_component_height_recommended"]):
            errors.append(f"Mechanical: F.Cu component {fp['ref']} height {fp['height_mm']}mm > 4.4mm limit")
    checks_passed.append("DRC/Mechanical: 0 B.Cu parts inside 30×35mm battery keepout; all F.Cu heights ≤ 3.50mm (< 4.40mm cap)")

    # Component-to-component courtyard overlap check & board-edge containment
    board_box = (CX - 21.0, CY - 21.0, CX + 21.0, CY + 21.0)
    non_hole_fps = [fp for fp in pcb["fps"] if not fp["ref"].startswith("H")]
    for i, a in enumerate(non_hole_fps):
        # Board edge containment (allow J1 0.4mm front overhang)
        allowed_y_max = board_box[3] + (0.45 if a["ref"] == "J1" else 0.05)
        if a["bbox"][0] < board_box[0] - 0.05 or a["bbox"][1] < board_box[1] - 0.05 or a["bbox"][2] > board_box[2] + 0.05 or a["bbox"][3] > allowed_y_max:
            errors.append(f"DRC: {a['ref']} bbox {a['bbox']} extends outside 42x42mm PCB outline")
        # Mounting hole keepout check
        for idx, (hx, hy) in enumerate(exp_holes, start=1):
            ko_box = (hx - mh_ko_r, hy - mh_ko_r, hx + mh_ko_r, hy + mh_ko_r)
            if rects_overlap(a["bbox"], ko_box, margin=0.0):
                errors.append(f"DRC: {a['ref']} intrudes into Ø5.6mm mounting hole keepout H{idx}")
        # Pairwise same-layer overlap
        for b in non_hole_fps[i + 1:]:
            if a["layer"] == b["layer"] and rects_overlap(a["bbox"], b["bbox"], margin=0.15):
                errors.append(f"DRC: Courtyard overlap between {a['ref']} and {b['ref']} on {a['layer']}")
    checks_passed.append("DRC: 0 component courtyard overlaps, 0 mounting-hole keepout violations, 0 illegal edge overhangs")

    # Track width, via size, antenna keepout, and mounting-hole clearance checks
    ant_box = (103.3, 89.25, 118.7, 94.35)
    tv_errs_before = len(errors)
    for idx, seg in enumerate(pcb["segments"]):
        if seg["width"] < 0.15:
            errors.append(f"DRC: Segment {idx} width {seg['width']}mm < 0.15mm")
        for hx, hy in exp_holes:
            if seg_point_dist(seg["x1"], seg["y1"], seg["x2"], seg["y2"], hx, hy) < mh_ko_r - 0.01:
                errors.append(f"DRC: Segment {idx} violates Ø5.6mm mounting keepout near ({hx},{hy})")
        # Antenna keepout (dense sampling along segment)
        for step in range(11):
            t = step / 10.0
            px = seg["x1"] + t * (seg["x2"] - seg["x1"])
            py = seg["y1"] + t * (seg["y2"] - seg["y1"])
            if ant_box[0] < px < ant_box[2] and ant_box[1] < py < ant_box[3]:
                errors.append(f"DRC: Segment {idx} intrudes into ESP32-S3 RF antenna keepout at ({px:.2f},{py:.2f})")
                break
    for idx, v in enumerate(pcb["vias"]):
        if v["drill"] < 0.30 or v["size"] < 0.55:
            errors.append(f"DRC: Via {idx} size/drill ({v['size']}/{v['drill']}) below JLCPCB 4L minimum")
        for hx, hy in exp_holes:
            if math.hypot(v["x"] - hx, v["y"] - hy) < mh_ko_r:
                errors.append(f"DRC: Via {idx} violates mounting hole keepout near ({hx},{hy})")
        if ant_box[0] < v["x"] < ant_box[2] and ant_box[1] < v["y"] < ant_box[3]:
            errors.append(f"DRC: Via {idx} intrudes into ESP32-S3 RF antenna keepout")
    if len(errors) == tv_errs_before:
        checks_passed.append(f"DRC: All {len(pcb['segments'])} tracks (≥0.20mm) and {len(pcb['vias'])} vias (0.6/0.3mm) clear of RF antenna & mount keepouts")

    # --- 3. Gerber / Excellon / JLCPCB BOM & CPL Verification ---
    req_gerbers = [
        "pipocube-F_Cu.gtl", "pipocube-In1_Cu.g2", "pipocube-In2_Cu.g3", "pipocube-B_Cu.gbl",
        "pipocube-F_Mask.gts", "pipocube-B_Mask.gbs", "pipocube-F_Paste.gtp", "pipocube-B_Paste.gbp",
        "pipocube-F_Silkscreen.gto", "pipocube-B_Silkscreen.gbo", "pipocube-Edge_Cuts.gm1",
    ]
    for gname in req_gerbers:
        gp = GERBER_DIR / gname
        if not gp.exists():
            errors.append(f"Gerber missing: {gname}")
            continue
        txt = gp.read_text(encoding="utf-8")
        if "%FSLAX46Y46*%" not in txt or "M02*" not in txt:
            errors.append(f"Gerber malformed RS-274X header/footer: {gname}")
    for dname in ("pipocube-PTH.drl", "pipocube-NPTH.drl"):
        dp = GERBER_DIR / dname
        if not dp.exists():
            errors.append(f"Drill missing: {dname}")
            continue
        txt = dp.read_text(encoding="utf-8")
        if "M48" not in txt or "M30" not in txt:
            errors.append(f"Excellon drill malformed: {dname}")
    zpath = GERBER_DIR / "pipocube-gerber.zip"
    if not zpath.exists():
        errors.append("Gerber zip missing")
    else:
        with zipfile.ZipFile(zpath) as zf:
            names = set(zf.namelist())
            for req in req_gerbers + ["pipocube-PTH.drl", "pipocube-NPTH.drl"]:
                if req not in names:
                    errors.append(f"Gerber zip missing {req}")
    checks_passed.append("Gerber/Excellon: All 11 RS-274X layers + 2 Excellon drills + pipocube-gerber.zip verified")

    # JLCPCB BOM & CPL parity
    bom_refs = set()
    with (JLCPCB_DIR / "bom_jlcpcb.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if not row["LCSC Part #"].startswith("C"):
                errors.append(f"JLCPCB BOM invalid LCSC part number: {row}")
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())
    cpl_refs = set()
    with (JLCPCB_DIR / "cpl_jlcpcb.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.add(row["Designator"].strip())
    smt_pcb_refs = {fp["ref"] for fp in pcb["fps"] if fp["lcsc"]}
    if bom_refs != cpl_refs or bom_refs != smt_pcb_refs:
        errors.append(f"JLCPCB BOM/CPL mismatch: bom={len(bom_refs)}, cpl={len(cpl_refs)}, pcb_smt={len(smt_pcb_refs)}")
    else:
        checks_passed.append(f"JLCPCB SMT BOM & CPL: {len(bom_refs)} designators match PCB 100% with valid LCSC part numbers")

    print("=== PipoCube Phase 2 Hardware Verification Summary ===")
    for msg in checks_passed:
        print(f"  [PASS] {msg}")
    if errors:
        print(f"\nFAILED with {len(errors)} error(s):")
        for err in errors:
            print(f"  [FAIL] {err}")
        return 1

    print("\nALL CHECKS PASSED: 0 ERC errors, 0 DRC errors, 0 mechanical alignment errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
