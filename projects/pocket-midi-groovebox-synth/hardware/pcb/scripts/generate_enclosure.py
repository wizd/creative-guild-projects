#!/usr/bin/env python3
"""
PocketSynth 3D Enclosure & PBR Assembly Generator (Watertight Binary STL + glTF 2.0 .glb)
100% original procedural CAD matching hardware/kicad/pocketsynth.kicad_pcb (125.0 x 72.0 mm).
Zero external dependencies (pure Python stdlib).
"""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENC_DIR = ROOT / "enclosure"

BOARD_W = 125.0
BOARD_H = 72.0
WALL = 2.0
CASE_W = BOARD_W + 2 * WALL  # 129.0 mm
CASE_H = BOARD_H + 2 * WALL  # 76.0 mm
CASE_Z = 14.5                # Total pocket thickness ~14.5 mm (plus keycaps/knobs)

Vec3 = tuple[float, float, float]
Tri = tuple[Vec3, Vec3, Vec3]


def sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def normalize(v: Vec3) -> Vec3:
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l < 1e-12:
        return (0.0, 0.0, 1.0)
    return (v[0] / l, v[1] / l, v[2] / l)


def add_box(tris: list[Tri], x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> None:
    """Append a watertight, outward-facing axis-aligned box (12 triangles)."""
    if x1 <= x0 or y1 <= y0 or z1 <= z0:
        return
    p000 = (x0, y0, z0)
    p100 = (x1, y0, z0)
    p110 = (x1, y1, z0)
    p010 = (x0, y1, z0)
    p001 = (x0, y0, z1)
    p101 = (x1, y0, z1)
    p111 = (x1, y1, z1)
    p011 = (x0, y1, z1)
    # 6 faces, CCW outward
    faces = [
        (p000, p010, p110, p100),  # -Z bottom
        (p001, p101, p111, p011),  # +Z top
        (p000, p100, p101, p001),  # -Y front
        (p110, p010, p011, p111),  # +Y back
        (p010, p000, p001, p011),  # -X left
        (p100, p110, p111, p101),  # +X right
    ]
    for a, b, c, d in faces:
        tris.append((a, b, c))
        tris.append((a, c, d))


def add_beveled_cap(
    tris: list[Tri], cx: float, cy: float, z0: float, w: float, h: float, height: float, bevel: float = 0.7
) -> None:
    """Watertight frustum keycap (slightly tapered top for ergonomic tactile feel)."""
    hw0, hh0 = w / 2.0, h / 2.0
    hw1, hh1 = max(0.5, hw0 - bevel), max(0.5, hh0 - bevel)
    z1 = z0 + height
    b0 = (cx - hw0, cy - hh0, z0)
    b1 = (cx + hw0, cy - hh0, z0)
    b2 = (cx + hw0, cy + hh0, z0)
    b3 = (cx - hw0, cy + hh0, z0)
    t0 = (cx - hw1, cy - hh1, z1)
    t1 = (cx + hw1, cy - hh1, z1)
    t2 = (cx + hw1, cy + hh1, z1)
    t3 = (cx - hw1, cy + hh1, z1)
    faces = [
        (b0, b3, b2, b1),  # bottom
        (t0, t1, t2, t3),  # top
        (b0, b1, t1, t0),  # -Y
        (b1, b2, t2, t1),  # +X
        (b2, b3, t3, t2),  # +Y
        (b3, b0, t0, t3),  # -X
    ]
    for a, b, c, d in faces:
        tris.append((a, b, c))
        tris.append((a, c, d))


def add_cylinder(
    tris: list[Tri], cx: float, cy: float, z0: float, z1: float, r_bot: float, r_top: float | None = None, segs: int = 28
) -> None:
    """Watertight cylinder or cone frustum along Z axis."""
    if r_top is None:
        r_top = r_bot
    bot_c = (cx, cy, z0)
    top_c = (cx, cy, z1)
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * ((i + 1) % segs) / segs
        b0 = (cx + r_bot * math.cos(a0), cy + r_bot * math.sin(a0), z0)
        b1 = (cx + r_bot * math.cos(a1), cy + r_bot * math.sin(a1), z0)
        t0 = (cx + r_top * math.cos(a0), cy + r_top * math.sin(a0), z1)
        t1 = (cx + r_top * math.cos(a1), cy + r_top * math.sin(a1), z1)
        # Bottom cap (CCW looking from -Z -> reverse)
        tris.append((bot_c, b1, b0))
        # Top cap
        tris.append((top_c, t0, t1))
        # Side quad
        tris.append((b0, b1, t1))
        tris.append((b0, t1, t0))


def add_knurled_knob(tris: list[Tri], cx: float, cy: float, z0: float, radius: float = 6.8, height: float = 10.5) -> None:
    """Watertight ribbed/knurled rotary synth knob with beveled crown."""
    add_cylinder(tris, cx, cy, z0, z0 + height - 1.2, radius, radius * 0.96, segs=32)
    add_cylinder(tris, cx, cy, z0 + height - 1.2, z0 + height, radius * 0.96, radius * 0.80, segs=32)
    # 16 subtle grip flutes around perimeter
    flutes = 16
    for i in range(flutes):
        ang = 2.0 * math.pi * i / flutes
        fx = cx + (radius - 0.15) * math.cos(ang)
        fy = cy + (radius - 0.15) * math.sin(ang)
        add_cylinder(tris, fx, fy, z0 + 0.8, z0 + height - 1.8, 0.45, 0.42, segs=8)


def add_plate_with_rect_cutouts(
    tris: list[Tri],
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    z0: float,
    z1: float,
    cutouts: list[tuple[float, float, float, float]],
) -> None:
    """
    Build a watertight extruded plate with exact rectangular cutouts via 2D X/Y grid decomposition.
    Every non-cutout cell is emitted as a watertight sub-box (manifold & 3D-printable).
    """
    xs = sorted({x0, x1} | {max(x0, min(x1, c[0])) for c in cutouts} | {max(x0, min(x1, c[2])) for c in cutouts})
    ys = sorted({y0, y1} | {max(y0, min(y1, c[1])) for c in cutouts} | {max(y0, min(y1, c[3])) for c in cutouts})

    for ix in range(len(xs) - 1):
        cx0, cx1 = xs[ix], xs[ix + 1]
        if cx1 - cx0 < 1e-4:
            continue
        mx = 0.5 * (cx0 + cx1)
        for iy in range(len(ys) - 1):
            cy0, cy1 = ys[iy], ys[iy + 1]
            if cy1 - cy0 < 1e-4:
                continue
            my = 0.5 * (cy0 + cy1)
            inside_cut = any(c[0] <= mx <= c[2] and c[1] <= my <= c[3] for c in cutouts)
            if not inside_cut:
                add_box(tris, cx0, cy0, z0, cx1, cy1, z1)


def pcb_to_cad_y(pcb_y: float) -> float:
    """Convert KiCad top-down Y (0..72) to right-handed CAD bottom-up Y (0..72)."""
    return BOARD_H - pcb_y


def build_parts() -> dict[str, tuple[list[Tri], tuple[float, float, float, float], float, float]]:
    """
    Construct all PocketSynth 3D parts in millimeter coordinates (origin at PCB lower-left (0,0,0)).
    Returns dict: part_name -> (triangles, baseColorRGBA, metallic, roughness)
    """
    # 1. Bottom Case (129 x 76 x 12.5 mm shell, walls around 125x72 PCB, cutouts on top/back edge y=72)
    bottom_tris: list[Tri] = []
    # Base floor (-2..127, -2..74, z=-10.5..-8.5)
    add_box(bottom_tris, -WALL, -WALL, -10.5, BOARD_W + WALL, BOARD_H + WALL, -8.5)
    # Left wall, Right wall, Front (-Y) wall
    add_box(bottom_tris, -WALL, -WALL, -8.5, 0.0, BOARD_H + WALL, 2.0)
    add_box(bottom_tris, BOARD_W, -WALL, -8.5, BOARD_W + WALL, BOARD_H + WALL, 2.0)
    add_box(bottom_tris, 0.0, -WALL, -8.5, BOARD_W, 0.0, 2.0)
    # Back (+Y, PCB top edge y=0 in KiCad -> y=72 in CAD) wall with cutouts for USB-C (x=18.5), PWR SW (x=35.5), 3.5mm TRS (x=106.0)
    back_slots = [
        (13.5, 23.5),   # USB-C slot (10mm wide)
        (31.0, 40.0),   # Power slide switch slot (9mm wide)
        (101.5, 110.5), # 3.5mm TRS headphone jack slot (9mm wide)
    ]
    cur_x = 0.0
    for sx0, sx1 in back_slots:
        if sx0 > cur_x:
            add_box(bottom_tris, cur_x, BOARD_H, -8.5, sx0, BOARD_H + WALL, 2.0)
        # Lower sill under connector
        add_box(bottom_tris, sx0, BOARD_H, -8.5, sx1, BOARD_H + WALL, -3.0)
        cur_x = sx1
    if cur_x < BOARD_W:
        add_box(bottom_tris, cur_x, BOARD_H, -8.5, BOARD_W, BOARD_H + WALL, 2.0)

    # 4 internal M2.5 PCB standoffs
    for mx, my_pcb in [(5.0, 5.0), (120.0, 5.0), (5.0, 67.0), (120.0, 67.0)]:
        add_cylinder(bottom_tris, mx, pcb_to_cad_y(my_pcb), -8.5, -1.6, 3.0, 2.8, segs=18)

    # 2. Top Anodized Faceplate (129 x 76 x 2.0 mm, z=2.0..4.0) with exact cutouts
    cutouts: list[tuple[float, float, float, float]] = []
    # 1.3" OLED window (centered at PCB x=52.0, y=22.0 -> CAD y=50.0)
    oled_cx, oled_cy = 52.0, pcb_to_cad_y(22.0)
    cutouts.append((oled_cx - 17.5, oled_cy - 10.5, oled_cx + 17.5, oled_cy + 10.5))
    # 16 Step key cutouts
    for i in range(16):
        kx = 15.25 + (i % 8) * 13.5
        ky = pcb_to_cad_y(46.5 if i < 8 else 60.0)
        cutouts.append((kx - 5.2, ky - 4.3, kx + 5.2, ky + 4.3))
        # LED hole above each step key
        ly = pcb_to_cad_y(41.2 if i < 8 else 54.7)
        cutouts.append((kx - 1.3, ly - 1.0, kx + 1.3, ly + 1.0))
    # 4 Function keys cutouts
    for fx, fy_pcb in [(13.5, 16.5), (24.5, 16.5), (13.5, 27.5), (24.5, 27.5)]:
        fy = pcb_to_cad_y(fy_pcb)
        cutouts.append((fx - 4.4, fy - 4.0, fx + 4.4, fy + 4.0))
    # 2 Potentiometer shaft openings
    for px in (88.0, 110.0):
        py = pcb_to_cad_y(22.5)
        cutouts.append((px - 4.2, py - 4.2, px + 4.2, py + 4.2))

    top_plate_tris: list[Tri] = []
    add_plate_with_rect_cutouts(top_plate_tris, -WALL, -WALL, BOARD_W + WALL, BOARD_H + WALL, 2.0, 4.0, cutouts)

    # 3. PCB Substrate (125 x 72 x 1.6 mm, z=-1.6..0.0)
    pcb_tris: list[Tri] = []
    add_box(pcb_tris, 0.0, 0.0, -1.6, BOARD_W, BOARD_H, 0.0)

    # 4. OLED Glass & Active Waveform Display
    oled_glass_tris: list[Tri] = []
    add_box(oled_glass_tris, oled_cx - 17.2, oled_cy - 10.2, 0.2, oled_cx + 17.2, oled_cy + 10.2, 3.6)

    oled_glow_tris: list[Tri] = []
    # Draw crisp stylized synthesizer waveform bars + 16-step status bar on OLED face (z=3.6..3.85)
    for b in range(18):
        bx = oled_cx - 14.5 + b * 1.65
        amp = 2.0 + 4.2 * abs(math.sin(b * 0.55 + 0.4))
        add_box(oled_glow_tris, bx, oled_cy + 0.5 - amp * 0.5, 3.6, bx + 1.05, oled_cy + 0.5 + amp * 0.5, 3.85)
    # Bottom progress bar on OLED
    for s in range(16):
        sx = oled_cx - 14.5 + s * 1.85
        sh = 1.6 if s in (0, 3, 4, 6, 8, 10, 12, 14) else 0.7
        add_box(oled_glow_tris, sx, oled_cy - 8.2, 3.6, sx + 1.25, oled_cy - 8.2 + sh, 3.85)

    # 5. Step Keycaps (Beat-1/5/9/13 accent graphite vs standard charcoal) + Function Keys
    keycap_main_tris: list[Tri] = []
    keycap_accent_tris: list[Tri] = []
    play_key_tris: list[Tri] = []
    led_amber_tris: list[Tri] = []
    led_cyan_tris: list[Tri] = []

    for i in range(16):
        kx = 15.25 + (i % 8) * 13.5
        ky = pcb_to_cad_y(46.5 if i < 8 else 60.0)
        target = keycap_accent_tris if (i % 4 == 0) else keycap_main_tris
        add_beveled_cap(target, kx, ky, 1.5, 9.4, 7.6, 4.6, bevel=0.8)
        # LED light-pipe sitting flush at top plate surface
        ly = pcb_to_cad_y(41.2 if i < 8 else 54.7)
        led_target = led_amber_tris if (i % 4 == 0) else led_cyan_tris
        add_box(led_target, kx - 1.1, ly - 0.8, 1.2, kx + 1.1, ly + 0.8, 4.35)

    # 4 Function keys: PLAY (Coral Orange), TRK/SHIFT/PAT (Graphite Accent)
    for idx, (fx, fy_pcb) in enumerate([(13.5, 16.5), (24.5, 16.5), (13.5, 27.5), (24.5, 27.5)]):
        fy = pcb_to_cad_y(fy_pcb)
        target = play_key_tris if idx == 0 else keycap_accent_tris
        add_beveled_cap(target, fx, fy, 1.5, 8.0, 7.2, 4.6, bevel=0.7)

    # 6. 2 Knurled Machined Rotary Knobs (Filter Cutoff & Resonance) + Orange Indicator Stripes
    knob_metal_tris: list[Tri] = []
    knob_ind_tris: list[Tri] = []
    for px, ang_deg in [(88.0, -35.0), (110.0, 25.0)]:
        py = pcb_to_cad_y(22.5)
        add_knurled_knob(knob_metal_tris, px, py, 4.2, radius=6.8, height=10.5)
        # Indicator notch bar on top of knob
        rad = math.radians(ang_deg + 90.0)
        ix = px + 3.2 * math.cos(rad)
        iy = py + 3.2 * math.sin(rad)
        add_cylinder(knob_ind_tris, ix, iy, 14.4, 14.95, 0.75, 0.75, segs=12)

    # 7. Metallic Hardware Details (M2.5 hex screws, USB-C shell, 3.5mm TRS collar)
    metal_hw_tris: list[Tri] = []
    for mx, my_pcb in [(5.0, 5.0), (120.0, 5.0), (5.0, 67.0), (120.0, 67.0)]:
        add_cylinder(metal_hw_tris, mx, pcb_to_cad_y(my_pcb), 3.9, 4.5, 2.2, 2.0, segs=18)
    # USB-C metallic shell peeking at back edge
    add_box(metal_hw_tris, 14.0, BOARD_H - 1.5, -2.5, 23.0, BOARD_H + 1.8, 1.1)
    # 3.5mm headphone TRS collar
    add_cylinder(metal_hw_tris, 106.0, BOARD_H + 0.5, -2.8, 1.6, 3.0, 3.0, segs=20)
    # Power switch slider tab
    add_box(play_key_tris, 33.5, BOARD_H, -2.2, 37.5, BOARD_H + 3.0, 0.8)

    return {
        "BottomCase": (bottom_tris, (0.10, 0.12, 0.16, 1.0), 0.15, 0.58),
        "TopFaceplate": (top_plate_tris, (0.18, 0.21, 0.26, 1.0), 0.65, 0.34),
        "PCB": (pcb_tris, (0.07, 0.09, 0.11, 1.0), 0.10, 0.65),
        "OLEDGlass": (oled_glass_tris, (0.03, 0.04, 0.06, 1.0), 0.10, 0.08),
        "OLEDGraphics": (oled_glow_tris, (0.16, 0.92, 0.78, 1.0), 0.0, 0.25),
        "StepKeysMain": (keycap_main_tris, (0.22, 0.25, 0.31, 1.0), 0.05, 0.45),
        "StepKeysAccent": (keycap_accent_tris, (0.31, 0.35, 0.42, 1.0), 0.05, 0.42),
        "PlayKeyOrange": (play_key_tris, (0.98, 0.35, 0.21, 1.0), 0.05, 0.38),
        "LEDAmber": (led_amber_tris, (1.0, 0.65, 0.12, 1.0), 0.0, 0.20),
        "LEDCyan": (led_cyan_tris, (0.15, 0.90, 0.80, 1.0), 0.0, 0.20),
        "RotaryKnobs": (knob_metal_tris, (0.64, 0.69, 0.76, 1.0), 0.88, 0.24),
        "KnobIndicators": (knob_ind_tris, (0.98, 0.35, 0.21, 1.0), 0.0, 0.30),
        "MetalHardware": (metal_hw_tris, (0.76, 0.80, 0.85, 1.0), 0.92, 0.22),
    }


def write_binary_stl(path: Path, tris: list[Tri], header_text: str) -> dict:
    header = header_text.encode("ascii", errors="ignore")[:80].ljust(80, b"\x00")
    buf = bytearray(header)
    buf += struct.pack("<I", len(tris))
    min_v = [1e9, 1e9, 1e9]
    max_v = [-1e9, -1e9, -1e9]
    degen = 0
    for a, b, c in tris:
        n = cross(sub(b, a), sub(c, a))
        area2 = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
        if area2 < 1e-9:
            degen += 1
        nn = normalize(n)
        buf += struct.pack("<3f3f3f3fH", *nn, *a, *b, *c, 0)
        for v in (a, b, c):
            for k in range(3):
                min_v[k] = min(min_v[k], v[k])
                max_v[k] = max(max_v[k], v[k])
    path.write_bytes(buf)
    return {
        "file": path.name,
        "triangles": len(tris),
        "degenerate_triangles": degen,
        "size_bytes": len(buf),
        "bbox_min_mm": [round(x, 2) for x in min_v],
        "bbox_max_mm": [round(x, 2) for x in max_v],
        "dimensions_mm": [round(max_v[k] - min_v[k], 2) for k in range(3)],
    }


def write_glb(path: Path, parts: dict[str, tuple[list[Tri], tuple[float, float, float, float], float, float]]) -> dict:
    """
    Write a standards-compliant glTF 2.0 binary (.glb) with Y-up convention in meters (centered at origin).
    CAD (x, y, z) in mm -> glTF Y-up meters: (x - cx, z - cz, -(y - cy)) * 0.001
    """
    cx, cy, cz = BOARD_W / 2.0, BOARD_H / 2.0, 0.0
    scale = 0.001  # mm -> meters per glTF 2.0 spec

    def to_gltf(v: Vec3) -> Vec3:
        return ((v[0] - cx) * scale, (v[2] - cz) * scale, -(v[1] - cy) * scale)

    bin_blob = bytearray()
    buffer_views = []
    accessors = []
    materials = []
    meshes = []
    nodes = []
    total_tris = 0

    for idx, (name, (tris, rgba, metallic, roughness)) in enumerate(parts.items()):
        if not tris:
            continue
        total_tris += len(tris)
        emissive = [0.0, 0.0, 0.0]
        if name in ("OLEDGraphics", "LEDAmber", "LEDCyan"):
            emissive = [rgba[0] * 0.85, rgba[1] * 0.85, rgba[2] * 0.85]

        materials.append(
            {
                "name": name,
                "pbrMetallicRoughness": {
                    "baseColorFactor": [round(c, 4) for c in rgba],
                    "metallicFactor": metallic,
                    "roughnessFactor": roughness,
                },
                "emissiveFactor": [round(e, 4) for e in emissive],
            }
        )

        pos_bytes = bytearray()
        norm_bytes = bytearray()
        pmin = [1e9, 1e9, 1e9]
        pmax = [-1e9, -1e9, -1e9]

        for a, b, c in tris:
            ga, gb, gc = to_gltf(a), to_gltf(b), to_gltf(c)
            n = normalize(cross(sub(gb, ga), sub(gc, ga)))
            for v in (ga, gb, gc):
                pos_bytes += struct.pack("<3f", *v)
                norm_bytes += struct.pack("<3f", *n)
                for k in range(3):
                    pmin[k] = min(pmin[k], v[k])
                    pmax[k] = max(pmax[k], v[k])

        # Align to 4 bytes
        while len(bin_blob) % 4 != 0:
            bin_blob += b"\x00"
        pos_offset = len(bin_blob)
        bin_blob += pos_bytes
        pos_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": pos_offset, "byteLength": len(pos_bytes), "target": 34962})

        norm_offset = len(bin_blob)
        bin_blob += norm_bytes
        norm_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": norm_offset, "byteLength": len(norm_bytes), "target": 34962})

        vcount = len(tris) * 3
        pos_acc = len(accessors)
        accessors.append(
            {
                "bufferView": pos_bv,
                "componentType": 5126,
                "count": vcount,
                "type": "VEC3",
                "min": [round(x, 6) for x in pmin],
                "max": [round(x, 6) for x in pmax],
            }
        )
        norm_acc = len(accessors)
        accessors.append({"bufferView": norm_bv, "componentType": 5126, "count": vcount, "type": "VEC3"})

        mesh_idx = len(meshes)
        meshes.append(
            {
                "name": name,
                "primitives": [{"attributes": {"POSITION": pos_acc, "NORMAL": norm_acc}, "material": len(materials) - 1}],
            }
        )
        nodes.append({"name": name, "mesh": mesh_idx})

    while len(bin_blob) % 4 != 0:
        bin_blob += b"\x00"

    gltf = {
        "asset": {"version": "2.0", "generator": "PocketSynth Procedural CAD (Creative Guild MIT)"},
        "scene": 0,
        "scenes": [{"name": "PocketSynthAssembly", "nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_blob)}],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    glb = bytearray()
    glb += struct.pack("<4sII", b"glTF", 2, total_len)
    glb += struct.pack("<II", len(json_bytes), 0x4E4F534A)  # JSON
    glb += json_bytes
    glb += struct.pack("<II", len(bin_blob), 0x004E4942)    # BIN
    glb += bin_blob
    path.write_bytes(glb)

    return {
        "file": path.name,
        "format": "glTF 2.0 binary (.glb)",
        "meshes": len(meshes),
        "materials": len(materials),
        "total_triangles": total_tris,
        "size_bytes": len(glb),
    }


def main() -> None:
    ENC_DIR.mkdir(parents=True, exist_ok=True)
    parts = build_parts()

    top_meta = write_binary_stl(
        ENC_DIR / "pocketsynth-top-plate.stl",
        parts["TopFaceplate"][0],
        "PocketSynth Top Faceplate 129x76x2mm (Creative Guild MIT)",
    )
    bot_meta = write_binary_stl(
        ENC_DIR / "pocketsynth-bottom-case.stl",
        parts["BottomCase"][0],
        "PocketSynth Bottom Case 129x76x12.5mm (Creative Guild MIT)",
    )
    keycaps_all = (
        parts["StepKeysMain"][0]
        + parts["StepKeysAccent"][0]
        + parts["PlayKeyOrange"][0]
        + parts["RotaryKnobs"][0]
    )
    key_meta = write_binary_stl(
        ENC_DIR / "pocketsynth-keycap-set.stl",
        keycaps_all,
        "PocketSynth Keycaps + 2 Knurled Rotary Knobs (Creative Guild MIT)",
    )
    glb_meta = write_glb(ENC_DIR / "pocketsynth-assembly.glb", parts)

    report = {
        "generator": "pocketsynth_procedural_cad_v1",
        "units_stl": "millimeters",
        "units_glb": "meters (glTF 2.0 Y-up)",
        "pcb_fit_mm": [BOARD_W, BOARD_H],
        "outer_enclosure_mm": [CASE_W, CASE_H, CASE_Z],
        "stls": [top_meta, bot_meta, key_meta],
        "glb": glb_meta,
    }
    (ENC_DIR / "enclosure-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
