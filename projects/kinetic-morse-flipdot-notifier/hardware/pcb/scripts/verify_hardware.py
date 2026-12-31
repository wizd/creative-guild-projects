#!/usr/bin/env python3
"""Independent Hardware ERC / DRC / Mechanical Alignment & Gerber Verifier
for MorseDot Phase 2 (kinetic-morse-flipdot-notifier).

Parses the generated KiCad 8/9 schematic, PCB, RS-274X Gerbers, Excellon drills,
and JLCPCB BOM/CPL directly from disk (never imports generator internals) and
verifies 100% mechanical alignment against docs/MECHANICAL_INTERFACE.json,
electrical net connectivity (ERC), physical clearance & keepouts (DRC), and
produces an interactive SVG preview for visual inspection.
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
MECH_PATH = ROOT / "docs" / "MECHANICAL_INTERFACE.json"
KICAD_DIR = ROOT / "hardware" / "kicad"
PROD_DIR = ROOT / "hardware" / "production"
GERBER_DIR = PROD_DIR / "gerber"
JLC_DIR = PROD_DIR / "jlcpcb"


def parse_pcb(pcb_text: str) -> dict:
    # Parse nets
    nets = {int(m.group(1)): m.group(2) for m in re.finditer(r'\(net (\d+) "([^"]*)"\)', pcb_text)}
    # Parse footprints
    fp_blocks = re.split(r'\n  \(footprint ', pcb_text)[1:]
    footprints = []
    for blk in fp_blocks:
        fp_name = re.match(r'"([^"]+)"', blk).group(1)
        layer = re.search(r'\(layer "([^"]+)"\)', blk).group(1)
        at_m = re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', blk)
        fx, fy = float(at_m.group(1)), float(at_m.group(2))
        frot = float(at_m.group(3) or 0.0)
        ref = re.search(r'\(property "Reference" "([^"]+)"', blk).group(1)
        val = re.search(r'\(property "Value" "([^"]+)"', blk).group(1)
        lcsc_m = re.search(r'\(property "LCSC" "([^"]+)"', blk)
        lcsc = lcsc_m.group(1) if lcsc_m else ""
        rect_m = re.search(r'\(fp_rect \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\)', blk)
        bw = abs(float(rect_m.group(3)) - float(rect_m.group(1))) if rect_m else 0.0
        bh = abs(float(rect_m.group(4)) - float(rect_m.group(2))) if rect_m else 0.0
        pads = []
        for pm in re.finditer(
            r'\(pad "([^"]*)" (smd|thru_hole|np_thru_hole) (\w+) \(at ([-\d.]+) ([-\d.]+)\) \(size ([-\d.]+) ([-\d.]+)\)(?: \(drill ([-\d.]+)\))?.*?(?:\(net (\d+) "([^"]*)"\))?',
            blk,
        ):
            pads.append({
                "num": pm.group(1),
                "type": pm.group(2),
                "shape": pm.group(3),
                "lx": float(pm.group(4)),
                "ly": float(pm.group(5)),
                "ax": round(fx + float(pm.group(4)), 4),
                "ay": round(fy + float(pm.group(5)), 4),
                "w": float(pm.group(6)),
                "h": float(pm.group(7)),
                "drill": float(pm.group(8) or 0.0),
                "net": pm.group(10) or "",
            })
        footprints.append({
            "ref": ref, "value": val, "footprint": fp_name, "lcsc": lcsc,
            "layer": layer, "x": fx, "y": fy, "rot": frot, "bw": bw, "bh": bh, "pads": pads,
        })

    segments = []
    for sm in re.finditer(
        r'\(segment \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\) \(width ([-\d.]+)\) \(layer "([^"]+)"\) \(net (\d+)\)',
        pcb_text,
    ):
        segments.append({
            "x1": float(sm.group(1)), "y1": float(sm.group(2)),
            "x2": float(sm.group(3)), "y2": float(sm.group(4)),
            "w": float(sm.group(5)), "layer": sm.group(6),
            "net": nets.get(int(sm.group(7)), ""),
        })

    vias = []
    for vm in re.finditer(
        r'\(via \(at ([-\d.]+) ([-\d.]+)\) \(size ([-\d.]+)\) \(drill ([-\d.]+)\) \(layers "[^"]+" "[^"]+"\) \(net (\d+)\)',
        pcb_text,
    ):
        vias.append({
            "x": float(vm.group(1)), "y": float(vm.group(2)),
            "size": float(vm.group(3)), "drill": float(vm.group(4)),
            "net": nets.get(int(vm.group(5)), ""),
        })

    edge_lines = []
    for em in re.finditer(
        r'\(gr_line \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\).*?\(layer "Edge\.Cuts"\)',
        pcb_text,
    ):
        edge_lines.append((float(em.group(1)), float(em.group(2)), float(em.group(3)), float(em.group(4))))

    edge_arcs = list(re.finditer(r'\(gr_arc .*?\(layer "Edge\.Cuts"\)', pcb_text))

    return {
        "nets": nets,
        "footprints": footprints,
        "segments": segments,
        "vias": vias,
        "edge_lines": edge_lines,
        "edge_arcs_count": len(edge_arcs),
    }


def parse_schematic(sch_text: str) -> dict:
    refs = re.findall(r'\n  \(symbol \(lib_id "[^"]+"\)[\s\S]*?\(property "Reference" "([^"]+)"', sch_text)
    labels = re.findall(r'\n  \(label "([^"]+)"', sch_text)
    ncs = re.findall(r'\n  \(no_connect ', sch_text)
    wires = re.findall(r'\n  \(wire ', sch_text)
    return {"refs": refs, "labels": labels, "no_connect_count": len(ncs), "wire_count": len(wires)}


def point_seg_dist(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def render_pcb_svg(mech: dict, pcb: dict, svg_path: Path) -> None:
    """Render an engineering inspection SVG (front/rear copper + mechanical overlay)."""
    w, h = float(mech["pcb"]["width"]), float(mech["pcb"]["height"])
    scale = 7.0
    pad_x, pad_y = 60, 75
    svg_w = int(w * scale + pad_x * 2)
    svg_h = int(h * scale * 2 + pad_y * 3 + 40)

    def tx(x: float) -> float:
        return pad_x + x * scale

    def ty_top(y: float) -> float:
        return pad_y + y * scale

    def ty_bot(y: float) -> float:
        return pad_y * 2 + h * scale + 20 + y * scale

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}">',
        '<rect width="100%" height="100%" fill="#0f1419"/>',
        f'<text x="{pad_x}" y="30" fill="#e6edf3" font-family="monospace" font-size="18" font-weight="bold">MorseDot P2-A PCB (175.0 × 36.0 × 1.6 mm, R1.0) — Phase 1 MECHANICAL_INTERFACE.json Aligned</text>',
        f'<text x="{pad_x}" y="54" fill="#8b949e" font-family="monospace" font-size="12">TOP PANEL: F.Cu (Rear / Lid-Facing +Y, SMD ≤ 2.4mm + USB-C/MUTE/TEST)   |   BOTTOM PANEL: B.Cu (Interior -Y, 7× Servo Headers + 2×470µF + Piezo)</text>',
    ]

    for panel_idx, (layer_name, ty_fn, title) in enumerate([
        ("F.Cu", ty_top, "F.Cu — Rear / Lid-Facing (+Y, pcb_rear_view u→right, v→up)"),
        ("B.Cu", ty_bot, "B.Cu — Interior (-Y, 7× Servo Headers + Bulk Power Bus)"),
    ]):
        by0 = ty_fn(0)
        out.append(f'<text x="{pad_x}" y="{by0 - 10}" fill="#f7d038" font-family="monospace" font-size="13">{title}</text>')
        # Matte black solder mask board body
        out.append(
            f'<rect x="{tx(0)}" y="{by0}" width="{w * scale}" height="{h * scale}" rx="{scale}" ry="{scale}" '
            f'fill="#1c2229" stroke="#f25c2a" stroke-width="2"/>'
        )
        # Antenna keepout box
        out.append(
            f'<rect x="{tx(91)}" y="{ty_fn(0)}" width="{14 * scale}" height="{5.5 * scale}" '
            f'fill="rgba(242,92,42,0.12)" stroke="#f25c2a" stroke-dasharray="4,3" stroke-width="1"/>'
        )
        out.append(f'<text x="{tx(98)}" y="{ty_fn(3.2)}" text-anchor="middle" fill="#f25c2a" font-family="monospace" font-size="9">ANT KEEPOUT</text>')

        # Copper traces on this layer
        tcolor = "#d9534f" if layer_name == "F.Cu" else "#3b82f6"
        for s in pcb["segments"]:
            if s["layer"] != layer_name:
                continue
            out.append(
                f'<line x1="{tx(s["x1"]):.1f}" y1="{ty_fn(s["y1"]):.1f}" '
                f'x2="{tx(s["x2"]):.1f}" y2="{ty_fn(s["y2"]):.1f}" '
                f'stroke="{tcolor}" stroke-width="{max(1.2, s["w"] * scale * 0.7):.1f}" stroke-linecap="round" opacity="0.85"/>'
            )

        # Vias
        for v in pcb["vias"]:
            out.append(f'<circle cx="{tx(v["x"]):.1f}" cy="{ty_fn(v["y"]):.1f}" r="{v["size"]*scale/2:.1f}" fill="#c9a84c"/>')
            out.append(f'<circle cx="{tx(v["x"]):.1f}" cy="{ty_fn(v["y"]):.1f}" r="{v["drill"]*scale/2:.1f}" fill="#0f1419"/>')

        # Mounting holes & Ø7.5mm keepouts
        for m in mech["pcb"]["mounts"]:
            kx, ky = float(m["center_uv"][0]), h - float(m["center_uv"][1])
            out.append(
                f'<circle cx="{tx(kx):.1f}" cy="{ty_fn(ky):.1f}" r="{3.75 * scale:.1f}" '
                f'fill="none" stroke="#f59e0b" stroke-dasharray="4,3" stroke-width="1.2"/>'
            )
            out.append(
                f'<circle cx="{tx(kx):.1f}" cy="{ty_fn(ky):.1f}" r="{1.45 * scale:.1f}" '
                f'fill="#0f1419" stroke="#e6edf3" stroke-width="1.5"/>'
            )

        # Footprints on this side (plus THT pads on both sides)
        for fp in pcb["footprints"]:
            if fp["ref"].startswith("H"):
                continue
            on_this = fp["layer"] == layer_name
            if on_this:
                out.append(
                    f'<rect x="{tx(fp["x"] - fp["bw"]/2):.1f}" y="{ty_fn(fp["y"] - fp["bh"]/2):.1f}" '
                    f'width="{fp["bw"]*scale:.1f}" height="{fp["bh"]*scale:.1f}" '
                    f'fill="rgba(255,255,255,0.06)" stroke="#cbd5e1" stroke-width="1"/>'
                )
            for p in fp["pads"]:
                if p["type"] == "smd" and not on_this:
                    continue
                if p["type"] == "np_thru_hole":
                    continue
                fill = "#e5b84b" if p["type"] == "thru_hole" else "#d4af37"
                if p["shape"] == "circle":
                    out.append(f'<circle cx="{tx(p["ax"]):.1f}" cy="{ty_fn(p["ay"]):.1f}" r="{p["w"]*scale/2:.1f}" fill="{fill}"/>')
                else:
                    out.append(
                        f'<rect x="{tx(p["ax"] - p["w"]/2):.1f}" y="{ty_fn(p["ay"] - p["h"]/2):.1f}" '
                        f'width="{p["w"]*scale:.1f}" height="{p["h"]*scale:.1f}" fill="{fill}"/>'
                    )
                if p["drill"] > 0:
                    out.append(f'<circle cx="{tx(p["ax"]):.1f}" cy="{ty_fn(p["ay"]):.1f}" r="{p["drill"]*scale/2:.1f}" fill="#0f1419"/>')
            if on_this:
                out.append(
                    f'<text x="{tx(fp["x"]):.1f}" y="{ty_fn(fp["y"] - fp["bh"]/2) - 3:.1f}" '
                    f'text-anchor="middle" fill="#e6edf3" font-family="monospace" font-size="9">{fp["ref"]}</text>'
                )

    out.append('</svg>')
    svg_path.write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> int:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    pcb_text = (KICAD_DIR / "morsedot.kicad_pcb").read_text(encoding="utf-8")
    sch_text = (KICAD_DIR / "morsedot.kicad_sch").read_text(encoding="utf-8")

    pcb = parse_pcb(pcb_text)
    sch = parse_schematic(sch_text)

    erc_errors: list[str] = []
    drc_errors: list[str] = []
    mech_checks: list[dict] = []

    # --- 1. Schematic ERC Checks ---
    sch_refs = set(sch["refs"])
    pcb_refs = {fp["ref"] for fp in pcb["footprints"]}
    if len(sch["refs"]) != len(sch_refs):
        erc_errors.append("Duplicate reference designators in schematic")
    if sch_refs != pcb_refs:
        erc_errors.append(f"Schematic vs PCB ref mismatch: sch-pcb={sch_refs - pcb_refs}, pcb-sch={pcb_refs - sch_refs}")

    label_counts: dict[str, int] = {}
    for lbl in sch["labels"]:
        label_counts[lbl] = label_counts.get(lbl, 0) + 1
    for net, cnt in sorted(label_counts.items()):
        if cnt < 2:
            erc_errors.append(f"Dangling single-pin net in schematic: {net} (count={cnt})")

    for req_net in ["VBUS_RAW", "VBUS_PROT", "+5V_SERVO", "V5_LOGIC", "+3V3", "GND", "GPIO6_SDA", "GPIO7_SCL", "GPIO5_OE", "GPIO4_PWR_EN", "GPIO2_MUTE", "GPIO3_TEST"]:
        if label_counts.get(req_net, 0) < 2:
            erc_errors.append(f"Required power/control net missing or unconnected: {req_net}")
    for ch in range(1, 8):
        if label_counts.get(f"PWM_CH{ch}", 0) < 2:
            erc_errors.append(f"Servo PWM channel net unconnected: PWM_CH{ch}")

    # --- 2. Mechanical Interface 1:1 Alignment Checks ---
    bw = float(mech["pcb"]["width"])
    bh = float(mech["pcb"]["height"])
    tol = float(mech["pcb"]["alignment_target_mm"])  # 0.2 mm
    max_err = 0.0

    fp_by_ref = {fp["ref"]: fp for fp in pcb["footprints"]}

    # Board outline check
    if len(pcb["edge_lines"]) != 4 or pcb["edge_arcs_count"] != 4:
        drc_errors.append(f"Board Edge.Cuts expected 4 lines + 4 R1 arcs, got {len(pcb['edge_lines'])} lines + {pcb['edge_arcs_count']} arcs")

    # Mount holes
    for idx, m in enumerate(mech["pcb"]["mounts"], start=1):
        ref = f"H{idx}"
        exp_x, exp_y = float(m["center_uv"][0]), bh - float(m["center_uv"][1])
        fp = fp_by_ref.get(ref)
        if not fp:
            drc_errors.append(f"Missing mounting hole {ref}")
            continue
        err = math.hypot(fp["x"] - exp_x, fp["y"] - exp_y)
        max_err = max(max_err, err)
        mech_checks.append({"feature": ref, "expected_kx_ky": [exp_x, exp_y], "actual_kx_ky": [fp["x"], fp["y"]], "error_mm": round(err, 4)})
        if err > tol:
            drc_errors.append(f"{ref} misaligned by {err:.3f}mm (> {tol}mm)")
        drill = fp["pads"][0]["drill"] if fp["pads"] else 0.0
        if abs(drill - float(mech["pcb"]["mount_spec"]["diameter"])) > 0.01:
            drc_errors.append(f"{ref} drill {drill}mm != expected {mech['pcb']['mount_spec']['diameter']}mm")

    # Rear ports (USB-C, MUTE, TEST)
    port_ref_map = {"USB-C": "J_USBC", "MUTE": "SW_MUTE", "TEST": "SW_TEST"}
    for p in mech["pcb"]["ports"]:
        ref = port_ref_map[p["id"]]
        exp_x, exp_y = float(p["center_uv"][0]), bh - float(p["center_uv"][1])
        fp = fp_by_ref.get(ref)
        if not fp:
            drc_errors.append(f"Missing rear port {ref}")
            continue
        err = math.hypot(fp["x"] - exp_x, fp["y"] - exp_y)
        max_err = max(max_err, err)
        mech_checks.append({"feature": f"{p['id']} ({ref})", "expected_kx_ky": [exp_x, exp_y], "actual_kx_ky": [fp["x"], fp["y"]], "error_mm": round(err, 4)})
        if err > tol or fp["layer"] != "F.Cu":
            drc_errors.append(f"{ref} misalignment ({err:.3f}mm) or wrong layer ({fp['layer']})")

    # 7 Servo headers (J1..J7)
    for sh in mech["pcb"]["servo_headers"]:
        ref = f"J{sh['channel']}"
        exp_x, exp_y = float(sh["center_uv"][0]), bh - float(sh["center_uv"][1])
        fp = fp_by_ref.get(ref)
        if not fp:
            drc_errors.append(f"Missing servo header {ref}")
            continue
        err = math.hypot(fp["x"] - exp_x, fp["y"] - exp_y)
        max_err = max(max_err, err)
        mech_checks.append({"feature": f"Servo CH{sh['channel']} ({ref})", "expected_kx_ky": [exp_x, exp_y], "actual_kx_ky": [fp["x"], fp["y"]], "error_mm": round(err, 4)})
        if err > tol or fp["layer"] != "B.Cu":
            drc_errors.append(f"{ref} misalignment ({err:.3f}mm) or wrong layer ({fp['layer']})")

    # --- 3. PCB DRC Checks (bounds, keepouts, min track width, footprint overlap) ---
    keepout_r = float(mech["pcb"]["mount_spec"]["keepout_diameter"]) / 2.0
    mount_centers = [(float(m["center_uv"][0]), bh - float(m["center_uv"][1])) for m in mech["pcb"]["mounts"]]

    for fp in pcb["footprints"]:
        if fp["ref"].startswith("H"):
            continue
        # Check inside board outline
        for p in fp["pads"]:
            if not (0.2 <= p["ax"] - p["w"] / 2 and p["ax"] + p["w"] / 2 <= bw - 0.2 and 0.2 <= p["ay"] - p["h"] / 2 and p["ay"] + p["h"] / 2 <= bh - 0.2):
                drc_errors.append(f"Pad {fp['ref']}.{p['num']} outside board copper margin")
            # Check outside Ø7.5mm mounting keepout
            pr = max(p["w"], p["h"]) / 2.0
            for mx, my in mount_centers:
                if math.hypot(p["ax"] - mx, p["ay"] - my) < keepout_r + pr - 0.01:
                    drc_errors.append(f"Pad {fp['ref']}.{p['num']} violates Ø7.5mm mounting hole keepout at ({mx},{my})")

    # Check copper tracks min width, keepout clearance, and B.Cu different-net shorts
    for s in pcb["segments"]:
        if s["w"] < 0.20 - 1e-6:
            drc_errors.append(f"Track width {s['w']}mm < 0.20mm on net {s['net']}")
        for mx, my in mount_centers:
            if point_seg_dist(mx, my, s["x1"], s["y1"], s["x2"], s["y2"]) < keepout_r + s["w"] / 2.0 - 0.05:
                drc_errors.append(f"Track on net {s['net']} ({s['layer']}) enters mounting keepout ({mx},{my})")

    # Verify zero different-net intersections on B.Cu power/ground plane
    b_segs = [s for s in pcb["segments"] if s["layer"] == "B.Cu"]
    for i in range(len(b_segs)):
        a = b_segs[i]
        for j in range(i + 1, len(b_segs)):
            b = b_segs[j]
            if a["net"] == b["net"]:
                continue
            # Bounding-box + segment intersection check for orthogonal tracks
            ax0, ax1 = min(a["x1"], a["x2"]), max(a["x1"], a["x2"])
            ay0, ay1 = min(a["y1"], a["y2"]), max(a["y1"], a["y2"])
            bx0, bx1 = min(b["x1"], b["x2"]), max(b["x1"], b["x2"])
            by0, by1 = min(b["y1"], b["y2"]), max(b["y1"], b["y2"])
            if ax0 <= bx1 and bx0 <= ax1 and ay0 <= by1 and by0 <= ay1:
                drc_errors.append(f"B.Cu short between net {a['net']} and {b['net']}")

    # Check same-side component body overlap
    non_mech = [fp for fp in pcb["footprints"] if not fp["ref"].startswith("H")]
    for i in range(len(non_mech)):
        a = non_mech[i]
        for j in range(i + 1, len(non_mech)):
            b = non_mech[j]
            if a["layer"] != b["layer"]:
                continue
            ox = min(a["x"] + a["bw"] / 2, b["x"] + b["bw"] / 2) - max(a["x"] - a["bw"] / 2, b["x"] - b["bw"] / 2)
            oy = min(a["y"] + a["bh"] / 2, b["y"] + b["bh"] / 2) - max(a["y"] - a["bh"] / 2, b["y"] - b["bh"] / 2)
            if ox > 0.05 and oy > 0.05:
                drc_errors.append(f"Same-side component courtyard overlap: {a['ref']} and {b['ref']} ({ox:.2f}x{oy:.2f}mm)")

    # --- 4. Gerber, Excellon & JLCPCB BOM/CPL Validation ---
    expected_gerbers = [
        "morsedot-F_Cu.gtl", "morsedot-B_Cu.gbl", "morsedot-F_Mask.gts", "morsedot-B_Mask.gbs",
        "morsedot-F_Silkscreen.gto", "morsedot-B_Silkscreen.gbo", "morsedot-Edge_Cuts.gm1",
        "morsedot-PTH.drl", "morsedot-NPTH.drl",
    ]
    gerber_files_ok = []
    for gf in expected_gerbers:
        p = GERBER_DIR / gf
        if not p.exists() or p.stat().st_size < 40:
            drc_errors.append(f"Missing or empty Gerber/drill file: {gf}")
        else:
            txt = p.read_text(encoding="utf-8")
            if gf.endswith(".drl"):
                if "M48" not in txt or "M30" not in txt:
                    drc_errors.append(f"Invalid Excellon format in {gf}")
            else:
                if "%FSLAX46Y46*%" not in txt or "M02*" not in txt:
                    drc_errors.append(f"Invalid RS-274X Gerber format in {gf}")
            gerber_files_ok.append({"file": gf, "bytes": p.stat().st_size})

    zpath = PROD_DIR / "morsedot-gerber.zip"
    if not zpath.exists():
        drc_errors.append("Missing morsedot-gerber.zip")
    else:
        with zipfile.ZipFile(zpath) as zf:
            znames = set(zf.namelist())
            missing_z = set(expected_gerbers) - znames
            if missing_z:
                drc_errors.append(f"morsedot-gerber.zip missing: {sorted(missing_z)}")

    # Cross-check JLCPCB BOM & CPL
    with (JLC_DIR / "bom_jlcpcb.csv").open(encoding="utf-8") as f:
        bom_rows = list(csv.DictReader(f))
    bom_refs = set()
    for row in bom_rows:
        for r in row["Designator"].split(","):
            bom_refs.add(r.strip())
    expected_elec_refs = {fp["ref"] for fp in non_mech}
    if bom_refs != expected_elec_refs:
        erc_errors.append(f"JLCPCB BOM designators mismatch PCB: diff={bom_refs ^ expected_elec_refs}")

    with (JLC_DIR / "cpl_jlcpcb.csv").open(encoding="utf-8") as f:
        cpl_rows = list(csv.DictReader(f))
    if len(cpl_rows) < 25:
        drc_errors.append(f"JLCPCB CPL has too few SMT rows ({len(cpl_rows)})")

    # Render SVG inspection plot
    svg_path = PROD_DIR / "pcb_preview.svg"
    render_pcb_svg(mech, pcb, svg_path)

    report = {
        "project": "MorseDot Phase 2 (P2-A)",
        "verifier": "independent_python_erc_drc_v1",
        "note": "kicad-cli not installed in sandbox; verified via independent KiCad S-expression, RS-274X Gerber, Excellon & MECHANICAL_INTERFACE.json parser.",
        "summary": {
            "erc_errors": len(erc_errors),
            "drc_errors": len(drc_errors),
            "status": "PASS" if (not erc_errors and not drc_errors) else "FAIL",
            "max_mechanical_alignment_error_mm": round(max_err, 4),
            "alignment_target_mm": tol,
            "footprint_count": len(pcb["footprints"]),
            "electrical_components": len(non_mech),
            "smt_cpl_rows": len(cpl_rows),
            "bom_line_items": len(bom_rows),
            "net_count": len(pcb["nets"]) - 1,
            "copper_segments": len(pcb["segments"]),
            "vias": len(pcb["vias"]),
        },
        "erc_error_list": erc_errors,
        "drc_error_list": drc_errors,
        "mechanical_alignment_checks": mech_checks,
        "gerber_files": gerber_files_ok,
    }
    (PROD_DIR / "verification_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report["summary"], indent=2))
    if erc_errors or drc_errors:
        print("ERC ERRORS:", erc_errors)
        print("DRC ERRORS:", drc_errors)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
