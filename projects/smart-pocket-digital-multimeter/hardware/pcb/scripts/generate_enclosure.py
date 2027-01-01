#!/usr/bin/env python3
"""
PocketMeter DMM — Parametric Watertight 3D Enclosure Generator (STL + PBR GLB)
Uses Trimesh + Manifold3D exact boolean CSG to generate manufacturable 3D-printable
clamshell housing, anti-slip TPU bumper, tactile keycaps, and colored GLB assembly.

PCB Envelope: 52.0 x 108.0 x 1.6 mm (aligned 1:1 with KiCad 8 PCB coordinates)
Outer Envelope: 62.0 x 122.0 x 23.5 mm (ergonomic one-handed pocket meter)
License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[2]
ENC_DIR = ROOT / "hardware" / "enclosure"

# Master dimensions (mm), origin at center of PCB XY plane, Z=0 at enclosure mid-split
OUTER_W = 62.0
OUTER_H = 122.0
TOP_H = 10.5
BOT_H = 13.0
WALL = 2.2
CORNER_R = 7.0

PCB_W = 52.0
PCB_H = 108.0
PCB_CLEARANCE = 0.4

# Convert KiCad PCB coords (0..52, 0..108, Y down) to Enclosure coords (centered, Y up)
def pcb_to_enc(kx: float, ky: float) -> tuple[float, float]:
    return (kx - PCB_W / 2.0, PCB_H / 2.0 - ky)


def rounded_box(w: float, h: float, d: float, r: float, sections: int = 24) -> trimesh.Trimesh:
    """Create a watertight Z-extruded rounded rectangle centered at (0, 0, 0)."""
    r = min(r, w / 2.0 - 0.1, h / 2.0 - 0.1)
    cx = w / 2.0 - r
    cy = h / 2.0 - r
    pts = []
    corners = [
        (cx, cy, 0.0, np.pi / 2.0),
        (-cx, cy, np.pi / 2.0, np.pi),
        (-cx, -cy, np.pi, 1.5 * np.pi),
        (cx, -cy, 1.5 * np.pi, 2.0 * np.pi),
    ]
    n_arc = max(4, sections // 4)
    for ox, oy, a0, a1 in corners:
        for a in np.linspace(a0, a1, n_arc, endpoint=False):
            pts.append([ox + r * np.cos(a), oy + r * np.sin(a)])
    poly = trimesh.path.polygons.Polygon(pts)
    mesh = trimesh.creation.extrude_polygon(poly, height=d)
    mesh.apply_translation([0.0, 0.0, -d / 2.0])
    return mesh


def csg_diff(a: trimesh.Trimesh, b: trimesh.Trimesh) -> trimesh.Trimesh:
    return a.difference(b, engine="manifold")


def csg_union(meshes: list[trimesh.Trimesh]) -> trimesh.Trimesh:
    res = meshes[0]
    for m in meshes[1:]:
        res = res.union(m, engine="manifold")
    return res


def make_grip_grooves(z_center: float, z_height: float) -> list[trimesh.Trimesh]:
    grooves: list[trimesh.Trimesh] = []
    for side in (-1.0, 1.0):
        for gy in np.linspace(-30.0, 30.0, 9):
            g = trimesh.creation.cylinder(radius=1.1, height=z_height + 2.0, sections=16)
            g.apply_translation([side * (OUTER_W / 2.0 - 0.2), float(gy), z_center])
            grooves.append(g)
    return grooves


def build_top_shell() -> trimesh.Trimesh:
    # Outer solid Z: [0, TOP_H]
    outer = rounded_box(OUTER_W, OUTER_H, TOP_H, CORNER_R)
    outer.apply_translation([0.0, 0.0, TOP_H / 2.0])

    # Inner hollow cavity leaving WALL on sides and 2.2mm top face
    cav_w = PCB_W + 2 * PCB_CLEARANCE + 2.0
    cav_h = PCB_H + 2 * PCB_CLEARANCE + 2.0
    cav_d = TOP_H - WALL
    cavity = rounded_box(cav_w, cav_h, cav_d + 1.0, CORNER_R - WALL)
    cavity.apply_translation([0.0, 0.0, (cav_d - 1.0) / 2.0])
    shell = csg_diff(outer, cavity)

    # 1.47" IPS Display viewport cutout (centered at X=0, Y=+25mm; active area 22x38mm)
    disp_cut = rounded_box(24.0, 41.0, 6.0, 2.0)
    disp_cut.apply_translation([0.0, 24.5, TOP_H - 1.0])
    # Outer chamfered bezel recess (1.2mm deep)
    disp_bezel = rounded_box(28.5, 45.5, 2.4, 3.0)
    disp_bezel.apply_translation([0.0, 24.5, TOP_H - 0.2])

    cutouts = [disp_cut, disp_bezel]

    # 3 Tactile Button apertures (HOLD, MODE, RANGE) aligned 1:1 with SW1, SW2, SW3
    for kx, ky in [(12.0, 74.0), (26.0, 71.0), (40.0, 74.0)]:
        bx, by = pcb_to_enc(kx, ky)
        btn_hole = trimesh.creation.cylinder(radius=4.1, height=8.0, sections=24)
        btn_hole.apply_translation([bx, by, TOP_H - 1.0])
        cutouts.append(btn_hole)

    # 2 Status LED light-pipe apertures (D4, D5)
    for kx, ky in [(44.5, 10.0), (44.5, 13.0)]:
        lx, ly = pcb_to_enc(kx, ky)
        led_hole = trimesh.creation.cylinder(radius=1.1, height=6.0, sections=16)
        led_hole.apply_translation([lx, ly, TOP_H - 1.0])
        cutouts.append(led_hole)

    # 3 Shrouded 4mm safety banana jack front entry holes aligned 1:1 with J4, J5, J6
    for kx, ky in [(12.0, 97.0), (26.0, 97.0), (40.0, 97.0)]:
        jx, jy = pcb_to_enc(kx, ky)
        jack_hole = trimesh.creation.cylinder(radius=4.4, height=12.0, sections=24)
        jack_hole.apply_translation([jx, jy, TOP_H - 1.5])
        cutouts.append(jack_hole)

    # USB-C upper half cutout on right side wall (aligned with J1 at kx=47.5, ky=19.0)
    _, uy = pcb_to_enc(47.5, 19.0)
    usbc_cut = rounded_box(8.0, 9.6, 4.0, 1.2)
    usbc_cut.apply_translation([OUTER_W / 2.0 - 1.0, uy, 1.2])
    cutouts.append(usbc_cut)

    # Side anti-slip grip grooves
    cutouts.extend(make_grip_grooves(TOP_H / 2.0, TOP_H))

    # Add 4 internal M2.5 screw bosses before cutting screw pilot holes
    bosses = []
    for kx, ky in [(4.0, 4.0), (48.0, 4.0), (4.0, 104.0), (48.0, 104.0)]:
        mx, my = pcb_to_enc(kx, ky)
        boss = trimesh.creation.cylinder(radius=2.9, height=TOP_H - WALL, sections=20)
        boss.apply_translation([mx, my, (TOP_H - WALL) / 2.0])
        bosses.append(boss)
        pilot = trimesh.creation.cylinder(radius=1.35, height=TOP_H - 1.5, sections=16)
        pilot.apply_translation([mx, my, (TOP_H - 1.5) / 2.0])
        cutouts.append(pilot)

    # Add 3 shrouded banana jack raised safety rings on front face (+1.5mm collar)
    for kx, ky in [(12.0, 97.0), (26.0, 97.0), (40.0, 97.0)]:
        jx, jy = pcb_to_enc(kx, ky)
        collar = trimesh.creation.cylinder(radius=6.0, height=2.0, sections=24)
        collar.apply_translation([jx, jy, TOP_H + 0.5])
        bosses.append(collar)

    shell = csg_union([shell, *bosses])
    cut_all = csg_union(cutouts)
    return csg_diff(shell, cut_all)


def build_bottom_shell() -> trimesh.Trimesh:
    # Outer solid Z: [-BOT_H, 0]
    outer = rounded_box(OUTER_W, OUTER_H, BOT_H, CORNER_R)
    outer.apply_translation([0.0, 0.0, -BOT_H / 2.0])

    # Inner cavity (leaves 2.2mm bottom wall + side walls)
    cav_w = PCB_W + 2 * PCB_CLEARANCE + 2.0
    cav_h = PCB_H + 2 * PCB_CLEARANCE + 2.0
    cav_d = BOT_H - WALL
    cavity = rounded_box(cav_w, cav_h, cav_d + 1.0, CORNER_R - WALL)
    cavity.apply_translation([0.0, 0.0, -(cav_d - 1.0) / 2.0])
    shell = csg_diff(outer, cavity)

    # Internal 4x M2.5 PCB standoffs (leaving 9.2mm under-PCB clearance for 603048 LiPo)
    additions = []
    cutouts = []
    for kx, ky in [(4.0, 4.0), (48.0, 4.0), (4.0, 104.0), (48.0, 104.0)]:
        mx, my = pcb_to_enc(kx, ky)
        standoff = trimesh.creation.cylinder(radius=3.1, height=BOT_H - WALL, sections=20)
        standoff.apply_translation([mx, my, -(BOT_H - WALL) / 2.0 - WALL / 2.0])
        additions.append(standoff)
        thru = trimesh.creation.cylinder(radius=1.45, height=BOT_H + 2.0, sections=16)
        thru.apply_translation([mx, my, -BOT_H / 2.0])
        cutouts.append(thru)
        cbore = trimesh.creation.cylinder(radius=2.6, height=3.0, sections=16)
        cbore.apply_translation([mx, my, -BOT_H + 1.0])
        cutouts.append(cbore)

    # Battery bay retention ribs (for 30x48x6mm 603048 LiPo centered at X=0, Y=10)
    for rx in (-16.8, 16.8):
        rib = trimesh.creation.box([1.6, 46.0, 4.0])
        rib.apply_translation([rx, 10.0, -BOT_H + WALL + 2.0])
        additions.append(rib)

    # USB-C lower half cutout on right side wall
    _, uy = pcb_to_enc(47.5, 19.0)
    usbc_cut = rounded_box(8.0, 9.6, 4.2, 1.2)
    usbc_cut.apply_translation([OUTER_W / 2.0 - 1.0, uy, -1.5])
    cutouts.append(usbc_cut)

    # Buzzer acoustic vent slots on rear face aligned with BZ1 (kx=9.5, ky=73.5)
    bx, by = pcb_to_enc(9.5, 73.5)
    for dy in (-3.0, 0.0, 3.0):
        slot = rounded_box(8.0, 1.4, 6.0, 0.6)
        slot.apply_translation([bx, by + dy, -BOT_H + 1.0])
        cutouts.append(slot)

    # Rear ergonomic 45-degree fold-out kickstand recess slot
    kick = rounded_box(28.0, 36.0, 2.2, 3.0)
    kick.apply_translation([0.0, -18.0, -BOT_H + 0.4])
    cutouts.append(kick)

    # Side grip grooves
    cutouts.extend(make_grip_grooves(-BOT_H / 2.0, BOT_H))

    shell = csg_union([shell, *additions])
    cut_all = csg_union(cutouts)
    return csg_diff(shell, cut_all)


def build_buttons() -> list[tuple[str, trimesh.Trimesh, list[int]]]:
    specs = [
        ("btn_hold", 12.0, 74.0, [42, 120, 214, 255]),    # Blue HOLD
        ("btn_mode", 26.0, 71.0, [235, 104, 52, 255]),    # Safety Orange MODE
        ("btn_range", 40.0, 74.0, [27, 175, 122, 255]),   # Aqua RANGE
    ]
    out = []
    for name, kx, ky, rgba in specs:
        bx, by = pcb_to_enc(kx, ky)
        flange = trimesh.creation.cylinder(radius=4.8, height=1.6, sections=24)
        flange.apply_translation([bx, by, TOP_H - WALL - 0.8])
        cap = trimesh.creation.cylinder(radius=3.65, height=4.0, sections=24)
        cap.apply_translation([bx, by, TOP_H - 0.2])
        btn = csg_union([flange, cap])
        out.append((name, btn, rgba))
    return out


def build_bumper() -> trimesh.Trimesh:
    """Protective anti-slip elastomer bumper frame wrapping the perimeter."""
    total_h = TOP_H + BOT_H + 1.6
    z_mid = (TOP_H - BOT_H) / 2.0
    outer = rounded_box(OUTER_W + 4.4, OUTER_H + 4.4, total_h, CORNER_R + 2.0)
    outer.apply_translation([0.0, 0.0, z_mid])

    # Hollow center exposing top screen/buttons/jacks and bottom backplate
    inner_body = rounded_box(OUTER_W + 0.2, OUTER_H + 0.2, TOP_H + BOT_H - 1.2, CORNER_R)
    inner_body.apply_translation([0.0, 0.0, z_mid])
    face_open = rounded_box(OUTER_W - 6.0, OUTER_H - 6.0, total_h + 4.0, CORNER_R - 2.0)
    face_open.apply_translation([0.0, 0.0, z_mid])

    # USB-C port pass-through on right edge
    _, uy = pcb_to_enc(47.5, 19.0)
    usbc_open = rounded_box(10.0, 12.0, 7.0, 1.5)
    usbc_open.apply_translation([OUTER_W / 2.0 + 1.5, uy, 0.0])

    # Grip ribs along bumper sides
    cuts = [inner_body, face_open, usbc_open]
    for side in (-1.0, 1.0):
        for gy in np.linspace(-34.0, 34.0, 11):
            notch = trimesh.creation.cylinder(radius=1.0, height=total_h + 2.0, sections=16)
            notch.apply_translation([side * (OUTER_W / 2.0 + 2.3), float(gy), z_mid])
            cuts.append(notch)

    return csg_diff(outer, csg_union(cuts))


def build_visual_inserts() -> list[tuple[str, trimesh.Trimesh, list[int]]]:
    """Non-printed visual components for realistic GLB preview (PCB, IPS glass, banana jack rings)."""
    inserts = []

    # Internal 108x52x1.6mm matte-green PCB
    pcb = rounded_box(PCB_W, PCB_H, 1.6, 3.0)
    pcb.apply_translation([0.0, 0.0, -0.8])
    inserts.append(("pcb_108x52", pcb, [24, 96, 56, 255]))

    # 1.47" IPS Dark Display Glass sitting inside top viewport
    glass = rounded_box(25.0, 42.0, 1.2, 2.0)
    glass.apply_translation([0.0, 24.5, TOP_H - 1.6])
    inserts.append(("ips_147_glass", glass, [18, 22, 30, 255]))

    # 3x Color-coded 4mm safety banana jack metallic/insulator rings (Red V, Black COM, Amber 2A)
    jack_colors = [
        ("jack_v_ohm_hz", 12.0, 97.0, [208, 59, 59, 255]),
        ("jack_com", 26.0, 97.0, [34, 36, 40, 255]),
        ("jack_2a", 40.0, 97.0, [232, 160, 20, 255]),
    ]
    for name, kx, ky, rgba in jack_colors:
        jx, jy = pcb_to_enc(kx, ky)
        ring_out = trimesh.creation.cylinder(radius=4.35, height=4.0, sections=24)
        ring_in = trimesh.creation.cylinder(radius=2.1, height=6.0, sections=20)
        ring = csg_diff(ring_out, ring_in)
        ring.apply_translation([jx, jy, TOP_H - 1.2])
        inserts.append((name, ring, rgba))

    return inserts


def colorize(mesh: trimesh.Trimesh, rgba: list[int]) -> trimesh.Trimesh:
    m = mesh.copy()
    m.visual.face_colors = np.tile(np.array(rgba, dtype=np.uint8), (len(m.faces), 1))
    return m


def main() -> None:
    ENC_DIR.mkdir(parents=True, exist_ok=True)

    top = build_top_shell()
    bottom = build_bottom_shell()
    buttons = build_buttons()
    bumper = build_bumper()
    visuals = build_visual_inserts()

    btn_combined = csg_union([b for _, b, _ in buttons])

    # Export individual 3D-printable STL files
    top.export(ENC_DIR / "pocketmeter-top-shell.stl")
    bottom.export(ENC_DIR / "pocketmeter-bottom-shell.stl")
    btn_combined.export(ENC_DIR / "pocketmeter-buttons.stl")
    bumper.export(ENC_DIR / "pocketmeter-bumper.stl")

    # Export merged printable assembly STL
    assembly_stl = trimesh.util.concatenate([top, bottom, btn_combined, bumper])
    assembly_stl.export(ENC_DIR / "pocketmeter-dmm-assembly.stl")

    # Export multi-part colored PBR GLB assembly
    scene = trimesh.Scene()
    scene.add_geometry(colorize(top, [46, 50, 58, 255]), node_name="top_shell", geom_name="top_shell")
    scene.add_geometry(colorize(bottom, [38, 42, 49, 255]), node_name="bottom_shell", geom_name="bottom_shell")
    scene.add_geometry(colorize(bumper, [235, 104, 52, 255]), node_name="anti_slip_bumper", geom_name="anti_slip_bumper")
    for name, bmesh, rgba in buttons:
        scene.add_geometry(colorize(bmesh, rgba), node_name=name, geom_name=name)
    for name, vmesh, rgba in visuals:
        scene.add_geometry(colorize(vmesh, rgba), node_name=name, geom_name=name)
    scene.export(ENC_DIR / "pocketmeter-dmm-assembly.glb")

    # QA verification report
    parts_qa = {}
    all_ok = True
    for pname, mesh in [
        ("top_shell", top),
        ("bottom_shell", bottom),
        ("buttons", btn_combined),
        ("anti_slip_bumper", bumper),
    ]:
        wt = bool(mesh.is_watertight)
        vol = round(float(mesh.volume), 2)
        ext = [round(float(v), 2) for v in mesh.extents]
        ok = wt and vol > 0
        all_ok = all_ok and ok
        parts_qa[pname] = {
            "watertight": wt,
            "winding_consistent": bool(mesh.is_winding_consistent),
            "faces": len(mesh.faces),
            "vertices": len(mesh.vertices),
            "volume_mm3": vol,
            "extents_mm": {"x": ext[0], "y": ext[1], "z": ext[2]},
        }

    qa = {
        "ok": all_ok,
        "generator": "trimesh+manifold3d exact CSG",
        "pcb_envelope_mm": [PCB_W, PCB_H, 1.6],
        "outer_envelope_with_bumper_mm": [round(OUTER_W + 4.4, 2), round(OUTER_H + 4.4, 2), round(TOP_H + BOT_H + 1.6, 2)],
        "parts": parts_qa,
    }
    (ENC_DIR / "enclosure_qa_report.json").write_text(json.dumps(qa, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(qa, indent=2))
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
