#!/usr/bin/env python3
"""
ZeroVault USB — Parametric Manifold3D CAD Generator for 3D-Printable Enclosure,
Protective Sliding Cap, and Multi-Material PBR Web Preview (.glb / .stl).

All cutouts align exactly with the 68.0 x 26.0 mm KiCad PCB coordinates:
  - USB-C Male Plug:   X = -6.7 .. +6.4 mm, Y = 13.0 mm
  - 0.96" OLED Glass:  center (25.85, 13.0), active window 25.6 x 14.0 mm
  - 5-Way Nav Switch:  center (45.5, 13.0), aperture D = 10.6 mm
  - Physical Confirm:  center (55.5, 13.0), aperture D = 6.8 mm
  - Status LED:        center (55.5, 5.8), aperture D = 2.2 mm
  - Lanyard Eyelet:    center (63.0, 13.0), through-hole D = 4.0 mm
  - BOOTSEL Pinhole:   center (34.5, 19.2), bottom access D = 1.8 mm

Outputs (hardware/mechanical/):
  - zerovault-body-bottom.stl   (watertight, 3D-printable)
  - zerovault-body-top.stl      (watertight, 3D-printable)
  - zerovault-slider-cap.stl    (watertight, 3D-printable)
  - zerovault-assembly.stl      (combined solid mesh)
  - zerovault-usb.glb           (multi-material PBR glTF 2.0 for guild.vcorp.ai 3D viewer)
  - mesh-qa-report.json         (watertightness, manifold, volume & dimension verification)
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import manifold3d as m3d
import numpy as np
import trimesh

REPO_ROOT = Path(__file__).resolve().parents[2]
MECH_DIR = REPO_ROOT / "hardware" / "mechanical"

# Exact PCB & Enclosure dimensions (mm)
PCB_W = 68.0
PCB_H = 26.0
PCB_T = 1.6

# Enclosure outer body (centered in Y at 13.0, X from -1.8 to 69.8 => 71.6 mm long)
BODY_X0 = -1.8
BODY_X1 = 69.8
BODY_LEN = BODY_X1 - BODY_X0  # 71.6 mm
BODY_Y0 = -2.1
BODY_Y1 = 28.1
BODY_WID = BODY_Y1 - BODY_Y0  # 30.2 mm
BODY_R = 3.6

BOT_Z0 = 0.0
BOT_Z1 = 7.2   # bottom shell height (7.2 mm)
TOP_Z0 = 7.2
TOP_Z1 = 12.6  # top shell height (5.4 mm), total body thickness = 12.6 mm
WALL = 1.8

PCB_Z0 = 5.0   # PCB bottom face (leaves 3.6 mm below PCB for CR1220 + RP2040)
PCB_Z1 = PCB_Z0 + PCB_T  # 6.6 mm

OLED_CX, OLED_CY = 25.85, 13.0
NAV_CX, NAV_CY = 45.5, 13.0
CONF_CX, CONF_CY = 55.5, 13.0
LED_CX, LED_CY = 55.5, 5.8
LAN_CX, LAN_CY = 63.0, 13.0
BOOT_CX, BOOT_CY = 34.5, 19.2


def rounded_rect_cs(x0: float, y0: float, x1: float, y1: float, r: float, segs: int = 12) -> m3d.CrossSection:
    r = min(r, (x1 - x0) / 2.0 - 1e-3, (y1 - y0) / 2.0 - 1e-3)
    pts = []
    corners = [
        (x1 - r, y0 + r, -math.pi / 2, 0.0),
        (x1 - r, y1 - r, 0.0, math.pi / 2),
        (x0 + r, y1 - r, math.pi / 2, math.pi),
        (x0 + r, y0 + r, math.pi, 3 * math.pi / 2),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * i / segs
            pts.append([cx + r * math.cos(a), cy + r * math.sin(a)])
    return m3d.CrossSection([pts])


def extrude_rr(x0: float, y0: float, x1: float, y1: float, r: float, z0: float, z1: float) -> m3d.Manifold:
    cs = rounded_rect_cs(x0, y0, x1, y1, r)
    return m3d.Manifold.extrude(cs, z1 - z0).translate([0.0, 0.0, z0])


def box(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> m3d.Manifold:
    return m3d.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(cx: float, cy: float, z0: float, z1: float, d: float, segs: int = 40) -> m3d.Manifold:
    return m3d.Manifold.cylinder(z1 - z0, d / 2.0, d / 2.0, segs).translate([cx, cy, z0])


def to_trimesh(m: m3d.Manifold, rgba: tuple[int, int, int, int], metallic: float = 0.1, roughness: float = 0.5) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float64)
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=tris, process=False)
    material = trimesh.visual.material.PBRMaterial(
        baseColorFactor=[rgba[0] / 255.0, rgba[1] / 255.0, rgba[2] / 255.0, rgba[3] / 255.0],
        metallicFactor=metallic,
        roughnessFactor=roughness,
    )
    tm.visual = trimesh.visual.TextureVisuals(material=material)
    return tm


def build_bottom_shell() -> m3d.Manifold:
    outer = extrude_rr(BODY_X0, BODY_Y0, BODY_X1, BODY_Y1, BODY_R, BOT_Z0, BOT_Z1)

    # Internal electronics cavity (below PCB)
    cavity = extrude_rr(0.4, 0.4, 59.6, 25.6, 1.8, 1.4, BOT_Z1 + 0.5)
    # PCB shelf pocket (68.6 x 26.6 mm starting at Z=PCB_Z0)
    pcb_pocket = extrude_rr(-0.3, -0.3, 68.3, 26.3, 2.5, PCB_Z0, BOT_Z1 + 0.5)
    # USB-C front pass-through slot
    usb_slot = box(BODY_X0 - 1.0, 8.2, 3.2, 1.5, 17.8, BOT_Z1 + 0.5)
    # Lanyard through-hole
    lanyard = cyl(LAN_CX, LAN_CY, BOT_Z0 - 0.5, BOT_Z1 + 0.5, 4.0)
    # Recessed BOOTSEL pinhole on bottom floor
    bootsel = cyl(BOOT_CX, BOOT_CY, BOT_Z0 - 0.5, 2.0, 1.8)

    # External sliding rail guide channels on both long sides (left 22 mm)
    rail_l = box(BODY_X0 - 0.5, BODY_Y0 - 0.2, 4.8, 22.0, BODY_Y0 + 0.9, 6.4)
    rail_r = box(BODY_X0 - 0.5, BODY_Y1 - 0.9, 4.8, 22.0, BODY_Y1 + 0.2, 6.4)

    shell = outer - cavity - pcb_pocket - usb_slot - lanyard - bootsel - rail_l - rail_r

    # Add 4 internal PCB support bosses at corners (clear of bottom components)
    for bx, by in [(3.5, 2.2), (3.5, 23.8), (58.0, 2.2), (58.0, 23.8)]:
        shell = shell + cyl(bx, by, 1.2, PCB_Z0, 3.0)
    # Lanyard reinforcement boss
    shell = shell + (cyl(LAN_CX, LAN_CY, 1.2, PCB_Z0, 7.2) - cyl(LAN_CX, LAN_CY, BOT_Z0 - 0.5, BOT_Z1 + 0.5, 4.0))
    return shell


def build_top_shell() -> m3d.Manifold:
    outer = extrude_rr(BODY_X0, BODY_Y0, BODY_X1, BODY_Y1, BODY_R, TOP_Z0, TOP_Z1)
    # Subtle top chamfer lip using a slightly inset upper cap
    inner_cav = extrude_rr(0.1, 0.1, 59.8, 25.9, 2.0, TOP_Z0 - 0.5, TOP_Z1 - 1.6)
    usb_slot = box(BODY_X0 - 1.0, 8.2, TOP_Z0 - 0.5, 1.5, 17.8, TOP_Z0 + 2.4)

    # OLED bezel cutout + outer stepped chamfer
    oled_cut = box(OLED_CX - 12.8, OLED_CY - 7.0, TOP_Z0 - 0.5, OLED_CX + 12.8, OLED_CY + 7.0, TOP_Z1 + 0.5)
    oled_bevel = box(OLED_CX - 13.6, OLED_CY - 7.8, TOP_Z1 - 0.65, OLED_CX + 13.6, OLED_CY + 7.8, TOP_Z1 + 0.5)

    # 5-way navigation switch circular aperture
    nav_cut = cyl(NAV_CX, NAV_CY, TOP_Z0 - 0.5, TOP_Z1 + 0.5, 10.6)
    # Dedicated physical Confirm key aperture + recessed finger guard ring
    conf_cut = cyl(CONF_CX, CONF_CY, TOP_Z0 - 0.5, TOP_Z1 + 0.5, 6.8)
    conf_recess = cyl(CONF_CX, CONF_CY, TOP_Z1 - 0.6, TOP_Z1 + 0.5, 8.4)
    # Status LED aperture
    led_cut = cyl(LED_CX, LED_CY, TOP_Z0 - 0.5, TOP_Z1 + 0.5, 2.2)
    # Lanyard through-hole
    lanyard = cyl(LAN_CX, LAN_CY, TOP_Z0 - 0.5, TOP_Z1 + 0.5, 4.0)

    # Side rail upper channels for sliding cap
    rail_l = box(BODY_X0 - 0.5, BODY_Y0 - 0.2, 7.6, 22.0, BODY_Y0 + 0.9, 9.2)
    rail_r = box(BODY_X0 - 0.5, BODY_Y1 - 0.9, 7.6, 22.0, BODY_Y1 + 0.2, 9.2)

    shell = outer - inner_cav - usb_slot - oled_cut - oled_bevel - nav_cut - conf_cut - conf_recess - led_cut - lanyard - rail_l - rail_r

    # Add tactile alignment collar around Confirm button so users feel it by touch in the dark
    collar = cyl(CONF_CX, CONF_CY, TOP_Z1 - 0.1, TOP_Z1 + 0.65, 9.2) - cyl(CONF_CX, CONF_CY, TOP_Z0, TOP_Z1 + 1.0, 7.2)
    return shell + collar


def build_slider_cap(slide_offset_x: float = 0.0) -> m3d.Manifold:
    """
    Protective USB-C sliding cap that covers the protruding USB-C male plug.
    In closed state (slide_offset_x=0): spans X = -12.6 .. +11.0 mm.
    """
    cap_x0 = -12.6
    cap_x1 = 11.0
    cap_y0 = BODY_Y0 - 1.4  # -3.5 mm (1.4 mm side walls around body)
    cap_y1 = BODY_Y1 + 1.4  # 29.5 mm
    cap_z0 = BOT_Z0 - 1.2
    cap_z1 = TOP_Z1 + 1.2

    outer = extrude_rr(cap_x0, cap_y0, cap_x1, cap_y1, 4.4, cap_z0, cap_z1)
    # Hollow pocket opening to the right (+X) to slide over body & USB-C plug
    body_clear = extrude_rr(BODY_X0 - 0.25, BODY_Y0 - 0.25, cap_x1 + 2.0, BODY_Y1 + 0.25, BODY_R + 0.2, BOT_Z0 - 0.25, TOP_Z1 + 0.25)
    usb_pocket = box(cap_x0 + 2.2, 6.2, 2.2, BODY_X0 + 1.0, 19.8, 10.6)

    cap = outer - body_clear - usb_pocket

    # Internal sliding rail tongues matching body grooves
    t1 = box(0.0, BODY_Y0 - 0.3, 5.0, 9.5, BODY_Y0 + 0.7, 6.2)
    t2 = box(0.0, BODY_Y1 - 0.7, 5.0, 9.5, BODY_Y1 + 0.3, 6.2)
    cap = cap + t1 + t2

    # Tactile machined grip ribs on top & bottom surfaces
    for rx in (-8.5, -5.5, -2.5, 0.5, 3.5, 6.5):
        rib_top = box(rx, 4.5, cap_z1 - 0.1, rx + 1.2, 21.5, cap_z1 + 0.45)
        rib_bot = box(rx, 4.5, cap_z0 - 0.45, rx + 1.2, 21.5, cap_z0 + 0.1)
        cap = cap + rib_top + rib_bot

    if slide_offset_x != 0.0:
        cap = cap.translate([slide_offset_x, 0.0, 0.0])
    return cap


def build_internal_electronics() -> dict[str, tuple[m3d.Manifold, tuple[int, int, int, int], float, float]]:
    """Build internal PCB, OLED, USB-C metal plug, 5-way thumbstick, Confirm keycap, and LED for GLB preview."""
    parts = {}

    # 1. PCB (68 x 26 x 1.6 mm matte black) with lanyard hole
    pcb = extrude_rr(0.0, 0.0, PCB_W, PCB_H, 2.5, PCB_Z0, PCB_Z1) - cyl(LAN_CX, LAN_CY, PCB_Z0 - 0.5, PCB_Z1 + 0.5, 3.5)
    parts["pcb_substrate"] = (pcb, (22, 26, 32, 255), 0.15, 0.6)

    # 2. Gold Lanyard Ring Accent
    lan_ring = cyl(LAN_CX, LAN_CY, TOP_Z1 - 0.2, TOP_Z1 + 0.12, 6.4) - cyl(LAN_CX, LAN_CY, TOP_Z0, TOP_Z1 + 1.0, 4.0)
    parts["lanyard_ring_gold"] = (lan_ring, (212, 175, 55, 255), 0.88, 0.22)

    # 3. USB-C Male Plug (protruding left: X = -7.0 .. +5.5 mm, Y = 8.8 .. 17.2 mm, Z = 5.0 .. 7.5 mm)
    usbc_shell = extrude_rr(-7.0, 8.85, 5.5, 17.15, 1.1, 4.7, 7.25) - extrude_rr(-7.5, 9.3, -0.5, 16.7, 0.7, 5.15, 6.8)
    usbc_tongue = box(-6.2, 9.7, 5.75, 0.0, 16.3, 6.2)
    parts["usbc_plug_steel"] = (usbc_shell, (198, 204, 212, 255), 0.92, 0.20)
    parts["usbc_contact_gold"] = (usbc_tongue, (224, 184, 72, 255), 0.85, 0.25)

    # 4. 0.96" OLED Glass Panel + Emissive Active Screen Area
    oled_glass = box(OLED_CX - 13.3, OLED_CY - 9.2, PCB_Z1 + 0.2, OLED_CX + 13.3, OLED_CY + 9.2, TOP_Z1 - 0.55)
    parts["oled_glass"] = (oled_glass, (10, 14, 20, 255), 0.1, 0.08)

    # Crisp OLED UI elements raised subtly by 0.05 mm inside the active viewport so pure-GLB viewers also see UI graphics
    oled_active = box(OLED_CX - 11.8, OLED_CY - 5.9, TOP_Z1 - 0.58, OLED_CX + 11.8, OLED_CY + 5.9, TOP_Z1 - 0.48)
    parts["oled_screen_bg"] = (oled_active, (6, 18, 28, 255), 0.05, 0.12)

    # Header bar + TOTP progress bar + lock icon bars in cyan-emerald
    ui_bar_top = box(OLED_CX - 10.6, OLED_CY + 3.4, TOP_Z1 - 0.49, OLED_CX + 10.6, OLED_CY + 4.7, TOP_Z1 - 0.42)
    ui_totp_1 = box(OLED_CX - 10.2, OLED_CY - 1.4, TOP_Z1 - 0.49, OLED_CX - 1.2, OLED_CY + 1.8, TOP_Z1 - 0.42)
    ui_totp_2 = box(OLED_CX + 1.2, OLED_CY - 1.4, TOP_Z1 - 0.49, OLED_CX + 10.2, OLED_CY + 1.8, TOP_Z1 - 0.42)
    ui_prog = box(OLED_CX - 10.6, OLED_CY - 4.7, TOP_Z1 - 0.49, OLED_CX + 4.5, OLED_CY - 3.6, TOP_Z1 - 0.42)
    parts["oled_ui_cyan"] = (ui_bar_top + ui_totp_1 + ui_totp_2 + ui_prog, (56, 232, 205, 255), 0.0, 0.2)

    # 5. 5-Way Navigation Thumbstick Cap (anodized aluminum silver/titanium)
    nav_stem = cyl(NAV_CX, NAV_CY, PCB_Z1, TOP_Z1 + 1.2, 4.4)
    nav_dish = cyl(NAV_CX, NAV_CY, TOP_Z1 + 0.6, TOP_Z1 + 2.3, 9.6) - cyl(NAV_CX, NAV_CY, TOP_Z1 + 1.85, TOP_Z1 + 2.8, 6.2)
    # Cross directional notches
    nav_cross = (
        box(NAV_CX - 3.8, NAV_CY - 0.45, TOP_Z1 + 2.0, NAV_CX + 3.8, NAV_CY + 0.45, TOP_Z1 + 2.45)
        + box(NAV_CX - 0.45, NAV_CY - 3.8, TOP_Z1 + 2.0, NAV_CX + 0.45, NAV_CY + 3.8, TOP_Z1 + 2.45)
    )
    parts["nav_5way_titanium"] = (nav_stem + nav_dish + nav_cross, (164, 174, 188, 255), 0.85, 0.28)

    # 6. Signature Physical Confirm Keycap (Safety Amber-Orange anodized keycap)
    conf_cap = cyl(CONF_CX, CONF_CY, PCB_Z1, TOP_Z1 + 1.75, 6.2)
    parts["confirm_btn_amber"] = (conf_cap, (245, 158, 11, 255), 0.45, 0.30)

    # 7. Emerald Status LED Lens
    led_lens = cyl(LED_CX, LED_CY, PCB_Z1, TOP_Z1 + 0.25, 1.9)
    parts["status_led_green"] = (led_lens, (16, 235, 145, 255), 0.1, 0.15)

    return parts


def qa_mesh(name: str, tm: trimesh.Trimesh) -> dict:
    bounds = tm.bounds.tolist()
    extents = tm.extents.tolist()
    return {
        "part": name,
        "vertices": len(tm.vertices),
        "faces": len(tm.faces),
        "is_watertight": bool(tm.is_watertight),
        "is_winding_consistent": bool(tm.is_winding_consistent),
        "volume_mm3": round(float(tm.volume), 2),
        "extents_mm": [round(v, 3) for v in extents],
        "bounds_mm": [[round(v, 3) for v in b] for b in bounds],
    }


def main():
    MECH_DIR.mkdir(parents=True, exist_ok=True)

    bot_m = build_bottom_shell()
    top_m = build_top_shell()
    cap_closed_m = build_slider_cap(slide_offset_x=0.0)
    cap_preview_m = build_slider_cap(slide_offset_x=-14.0)  # Slid forward to showcase USB-C plug in 3D preview

    bot_tm = to_trimesh(bot_m, (30, 34, 42, 255), metallic=0.18, roughness=0.45)
    top_tm = to_trimesh(top_m, (38, 44, 54, 255), metallic=0.20, roughness=0.42)
    cap_print_tm = to_trimesh(cap_closed_m, (56, 65, 80, 255), metallic=0.25, roughness=0.38)
    cap_prev_tm = to_trimesh(cap_preview_m, (56, 65, 80, 255), metallic=0.25, roughness=0.38)

    # Export 3D-printable STLs
    bot_tm.export(MECH_DIR / "zerovault-body-bottom.stl")
    top_tm.export(MECH_DIR / "zerovault-body-top.stl")
    cap_print_tm.export(MECH_DIR / "zerovault-slider-cap.stl")

    # Combined solid STL assembly
    assy_m = bot_m + top_m + cap_preview_m
    assy_tm = to_trimesh(assy_m, (42, 48, 58, 255), metallic=0.2, roughness=0.45)
    assy_tm.export(MECH_DIR / "zerovault-assembly.stl")

    # Build multi-material PBR Scene for GLB (centered near origin in meters/mm scaled nicely for web 3D viewers)
    scene = trimesh.Scene()
    center_shift = np.array([-34.0, -13.0, -6.3], dtype=np.float64)

    def add_centered(name: str, tm: trimesh.Trimesh):
        c = tm.copy()
        c.apply_translation(center_shift)
        # Convert mm -> meters (standard glTF unit) or keep mm? glTF 2.0 spec uses meters; scale 0.001
        c.apply_scale(0.001)
        scene.add_geometry(c, node_name=name, geom_name=name)

    add_centered("body_bottom", bot_tm)
    add_centered("body_top", top_tm)
    add_centered("slider_cap", cap_prev_tm)

    for pname, (pm, rgba, met, rough) in build_internal_electronics().items():
        add_centered(pname, to_trimesh(pm, rgba, metallic=met, roughness=rough))

    glb_path = MECH_DIR / "zerovault-usb.glb"
    scene.export(glb_path, file_type="glb")

    qa = {
        "cad_engine": "manifold3d + trimesh",
        "glb_file": "zerovault-usb.glb",
        "glb_bytes": glb_path.stat().st_size,
        "printable_parts": [
            qa_mesh("zerovault-body-bottom.stl", bot_tm),
            qa_mesh("zerovault-body-top.stl", top_tm),
            qa_mesh("zerovault-slider-cap.stl", cap_print_tm),
        ],
    }
    all_ok = all(p["is_watertight"] and p["is_winding_consistent"] and p["volume_mm3"] > 0 for p in qa["printable_parts"])
    qa["all_printable_stls_watertight"] = all_ok

    (MECH_DIR / "mesh-qa-report.json").write_text(json.dumps(qa, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(qa, indent=2))
    if not all_ok:
        raise SystemExit("ERROR: One or more STL meshes failed watertight QA!")


if __name__ == "__main__":
    main()
