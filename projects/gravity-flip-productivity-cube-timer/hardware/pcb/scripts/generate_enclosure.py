#!/usr/bin/env python3
"""
StudyFocus Flip — Parametric 56x56x56mm Chamfered 6-Face Embossed Cube Enclosure
CAD Generator (Watertight STL + Multi-Material glTF 2.0 GLB).

Uses exact CSG booleans via `manifold3d` + `shapely` + `trimesh`.
Outputs:
  - hardware/cad/studyfocus-body.stl
  - hardware/cad/studyfocus-lid.stl
  - hardware/cad/studyfocus-cube-assembly.stl
  - hardware/cad/studyfocus-cube.glb
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import manifold3d as m3d
import numpy as np
import shapely.geometry as sg
import shapely.ops as so
import trimesh

CUBE_SIZE = 56.0      # mm outer dimension
CHAMFER = 4.0         # mm 45-deg edge chamfer
WALL = 4.0            # mm nominal wall thickness (inner cavity 48x48mm)
LID_THICK = 3.2       # mm rear -Z cover thickness
PCB_MOUNT_OFFSET = 18.0  # matches 44x44mm PCB holes at (4,4)..(40,40)
ENGRAVE_DEPTH = 0.9   # mm crisp tactile numeral relief


def manifold_to_trimesh(mf: m3d.Manifold) -> trimesh.Trimesh:
    mesh = mf.to_mesh()
    verts = np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3]
    faces = np.asarray(mesh.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    return tm


def make_chamfered_cube(size: float, chamfer: float) -> m3d.Manifold:
    """Create an exact analytically chamfered cube via intersection of rotated boxes."""
    base = m3d.Manifold.cube([size, size, size], center=True)
    # Distance from center to a 45-deg chamfered edge plane:
    # Plane x + y = size - chamfer => normal (1/sqrt2, 1/sqrt2, 0), half-width d = (size - chamfer) / sqrt(2)
    d = (size - chamfer) / math.sqrt(2.0)
    big = size * 2.0

    # Cut all 4 edges parallel to Z
    cut_z = m3d.Manifold.cube([2.0 * d, 2.0 * d, big], center=True).rotate([0, 0, 45])
    # Cut all 4 edges parallel to X
    cut_x = m3d.Manifold.cube([big, 2.0 * d, 2.0 * d], center=True).rotate([45, 0, 0])
    # Cut all 4 edges parallel to Y
    cut_y = m3d.Manifold.cube([2.0 * d, big, 2.0 * d], center=True).rotate([0, 45, 0])

    return base ^ cut_z ^ cut_x ^ cut_y


def digit_strokes(ch: str) -> list[list[tuple[float, float]]]:
    """Clean minimalist industrial geometric vector strokes in normalized [0..1] x [0..1.5] box."""
    strokes: dict[str, list[list[tuple[float, float]]]] = {
        "0": [[(0.15, 0.0), (0.85, 0.0), (1.0, 0.2), (1.0, 1.3), (0.85, 1.5), (0.15, 1.5), (0.0, 1.3), (0.0, 0.2), (0.15, 0.0)]],
        "1": [[(0.25, 1.2), (0.55, 1.5), (0.55, 0.0)], [(0.2, 0.0), (0.9, 0.0)]],
        "2": [[(0.05, 1.25), (0.2, 1.5), (0.85, 1.5), (1.0, 1.25), (1.0, 0.95), (0.0, 0.0), (1.0, 0.0)]],
        "4": [[(0.8, 0.0), (0.8, 1.5), (0.0, 0.5), (1.0, 0.5)]],
        "5": [[(0.95, 1.5), (0.05, 1.5), (0.05, 0.85), (0.8, 0.85), (1.0, 0.65), (1.0, 0.2), (0.8, 0.0), (0.15, 0.0), (0.0, 0.15)]],
        "6": [
            [(0.95, 1.35), (0.75, 1.5), (0.2, 1.5), (0.0, 1.2), (0.0, 0.2), (0.2, 0.0), (0.8, 0.0), (1.0, 0.2), (1.0, 0.65), (0.8, 0.85), (0.0, 0.85)]
        ],
    }
    return strokes[ch]


def text_to_manifold(text: str, height_mm: float, stroke_mm: float, depth_mm: float) -> m3d.Manifold:
    """Convert numeric string to a clean 3D extruded Manifold centered at (0, 0, z in [0, depth])."""
    scale = height_mm / 1.5
    char_w = 1.0 * scale
    gap = 0.38 * scale
    total_w = len(text) * char_w + (len(text) - 1) * gap

    polys = []
    for i, ch in enumerate(text):
        x_off = -total_w / 2.0 + i * (char_w + gap)
        for pts in digit_strokes(ch):
            scaled = [(x_off + px * scale, (py - 0.75) * scale) for px, py in pts]
            line = sg.LineString(scaled)
            polys.append(line.buffer(stroke_mm / 2.0, cap_style="round", join_style="round"))

    merged = so.unary_union(polys)
    geoms = list(merged.geoms) if hasattr(merged, "geoms") else [merged]

    cross_polys: list[np.ndarray] = []
    for poly in geoms:
        if not isinstance(poly, sg.Polygon) or poly.is_empty:
            continue
        ext = np.asarray(poly.exterior.coords[:-1], dtype=np.float64)
        if not poly.exterior.is_ccw:
            ext = ext[::-1]
        cross_polys.append(ext)
        for interior in poly.interiors:
            hole = np.asarray(interior.coords[:-1], dtype=np.float64)
            if interior.is_ccw:
                hole = hole[::-1]
            cross_polys.append(hole)

    cs = m3d.CrossSection(cross_polys)
    return m3d.Manifold.extrude(cs, depth_mm)


def build_enclosure() -> dict[str, m3d.Manifold]:
    half = CUBE_SIZE / 2.0  # 28.0 mm
    inner = CUBE_SIZE - 2.0 * WALL  # 48.0 mm

    outer_cube = make_chamfered_cube(CUBE_SIZE, CHAMFER)

    # Rear lid split plane at z = -half + LID_THICK = -24.8mm
    split_z = -half + LID_THICK
    body_cutter = m3d.Manifold.cube([CUBE_SIZE + 4, CUBE_SIZE + 4, CUBE_SIZE], center=True).translate([0, 0, split_z + CUBE_SIZE / 2.0])
    lid_cutter = m3d.Manifold.cube([CUBE_SIZE + 4, CUBE_SIZE + 4, CUBE_SIZE], center=True).translate([0, 0, split_z - CUBE_SIZE / 2.0])

    body_solid = outer_cube ^ body_cutter
    lid_solid = outer_cube ^ lid_cutter

    # Hollow interior cavity for 44x44mm PCB + 600mAh LiPo + Display + LRA
    cavity = m3d.Manifold.cube([inner, inner, inner + 4.0], center=True).translate([0, 0, -2.0])
    body = body_solid - cavity

    # Add 4 internal M2.5 PCB mounting standoffs (aligned to 44x44mm PCB holes at +/-18mm)
    standoff_h = 18.0
    standoff_z = half - WALL - standoff_h / 2.0
    for sx in (-PCB_MOUNT_OFFSET, PCB_MOUNT_OFFSET):
        for sy in (-PCB_MOUNT_OFFSET, PCB_MOUNT_OFFSET):
            boss = m3d.Manifold.cylinder(standoff_h, 3.0, 3.0, 24, center=True).translate([sx, sy, standoff_z])
            hole = m3d.Manifold.cylinder(standoff_h + 2.0, 1.35, 1.35, 20, center=True).translate([sx, sy, standoff_z])
            body = (body + boss) - hole

    # Add inner alignment lip on lid
    lid_lip_outer = m3d.Manifold.cube([inner - 0.5, inner - 0.5, 2.2], center=True).translate([0, 0, split_z + 1.1])
    lid_lip_inner = m3d.Manifold.cube([inner - 4.5, inner - 4.5, 3.0], center=True).translate([0, 0, split_z + 1.1])
    lid = lid_solid + (lid_lip_outer - lid_lip_inner)

    # 4x M2.5 countersunk screw holes on the -Z lid
    for sx in (-PCB_MOUNT_OFFSET, PCB_MOUNT_OFFSET):
        for sy in (-PCB_MOUNT_OFFSET, PCB_MOUNT_OFFSET):
            thru = m3d.Manifold.cylinder(LID_THICK + 6.0, 1.35, 1.35, 20, center=True).translate([sx, sy, split_z])
            cbore = m3d.Manifold.cylinder(1.8, 2.6, 2.6, 20, center=True).translate([sx, sy, -half + 0.9])
            lid = lid - thru - cbore

    # +Z Display circular window (1.28" circular OLED: Ø32.4mm active + Ø35.6mm outer bevel step)
    oled_window = m3d.Manifold.cylinder(WALL + 4.0, 16.2, 16.2, 64, center=True).translate([0, 0, half - WALL / 2.0])
    oled_bevel = m3d.Manifold.cylinder(1.4, 17.8, 16.6, 64, center=True).translate([0, 0, half - 0.65])
    body = body - oled_window - oled_bevel

    # -Y USB-C port slot (aligned near rear PCB plane z = -12mm, centered x = 0)
    usbc_slot = m3d.Manifold.cube([9.8, WALL + 4.0, 4.0], center=True).translate([0, -half + WALL / 2.0, -14.0])
    body = body - usbc_slot

    # -X Hardware Mute Slide Switch cutout
    mute_slot = m3d.Manifold.cube([WALL + 4.0, 6.2, 3.0], center=True).translate([-half + WALL / 2.0, 4.0, -14.0])
    body = body - mute_slot

    # +X Subtle buzzer acoustic vents (3 pill slits)
    for dy in (-4.0, 0.0, 4.0):
        vent = m3d.Manifold.cube([WALL + 4.0, 1.4, 7.0], center=True).translate([half - WALL / 2.0, dy, -14.0])
        body = body - vent

    # Engrave 6-face numerals & collect inlay meshes for GLB visual contrast
    inlays: list[m3d.Manifold] = []

    def apply_face_numeral(
        target: m3d.Manifold,
        label: str,
        height_mm: float,
        stroke_mm: float,
        rot_deg: list[float],
        translate_mm: list[float],
    ) -> m3d.Manifold:
        raw = text_to_manifold(label, height_mm, stroke_mm, ENGRAVE_DEPTH + 0.6)
        # Raw sits in z in [0, depth+0.6]; center at z = -0.3 so engraving cuts ENGRAVE_DEPTH into face
        positioned = raw.translate([0, 0, -ENGRAVE_DEPTH]).rotate(rot_deg).translate(translate_mm)
        inlay_raw = text_to_manifold(label, height_mm, stroke_mm * 0.92, 0.45)
        inlay_pos = inlay_raw.translate([0, 0, -ENGRAVE_DEPTH + 0.05]).rotate(rot_deg).translate(translate_mm)
        inlays.append(inlay_pos)
        return target - positioned

    # 4 side faces (large bold architectural numbers, right-side-up when viewing the cube)
    # +Y = "5" (top face, upright when facing +Z front)
    body = apply_face_numeral(body, "5", 22.0, 3.2, [-90, 0, 0], [0, half, 0.0])
    # +X = "10" (right face, upright horizontal with +Y up)
    body = apply_face_numeral(body, "10", 19.0, 2.8, [0, 90, 0], [half, 4.0, 2.0])
    # -Y = "15" (bottom face)
    body = apply_face_numeral(body, "15", 19.0, 2.8, [90, 0, 0], [0, -half, 4.0])
    # -X = "25" (left face, upright horizontal with +Y up)
    body = apply_face_numeral(body, "25", 19.0, 2.8, [0, -90, 0], [-half, 2.0, 2.0])
    # +Z = "45" (engraved cleanly on the bezel rim above circular OLED)
    body = apply_face_numeral(body, "45", 5.8, 1.05, [0, 0, 0], [0, 20.6, half])
    # -Z (lid) = "60"
    lid = apply_face_numeral(lid, "60", 20.0, 2.9, [0, 180, 0], [0, 0, -half])

    # Decorative hardware parts for multi-material GLB preview
    bezel_ring = (
        m3d.Manifold.cylinder(1.1, 17.7, 17.7, 64, center=True)
        - m3d.Manifold.cylinder(1.6, 16.25, 16.25, 64, center=True)
    ).translate([0, 0, half - 0.7])

    oled_lens = m3d.Manifold.cylinder(0.8, 16.2, 16.2, 64, center=True).translate([0, 0, half - 1.3])
    usbc_metal = m3d.Manifold.cube([8.9, 2.0, 3.2], center=True).translate([0, -half + 2.2, -14.0])

    # Combine inlays
    all_inlays = inlays[0]
    for item in inlays[1:]:
        all_inlays = all_inlays + item

    assembly = body + lid

    return {
        "body": body,
        "lid": lid,
        "assembly": assembly,
        "bezel_ring": bezel_ring,
        "oled_lens": oled_lens,
        "usbc_metal": usbc_metal,
        "inlays": all_inlays,
    }


def export_glb(parts: dict[str, trimesh.Trimesh], out_path: Path) -> None:
    scene = trimesh.Scene()

    materials = {
        "body": trimesh.visual.material.PBRMaterial(
            name="MatteCharcoal",
            baseColorFactor=[38, 42, 48, 255],
            metallicFactor=0.08,
            roughnessFactor=0.72,
        ),
        "lid": trimesh.visual.material.PBRMaterial(
            name="MatteSlateLid",
            baseColorFactor=[48, 53, 60, 255],
            metallicFactor=0.08,
            roughnessFactor=0.75,
        ),
        "bezel_ring": trimesh.visual.material.PBRMaterial(
            name="AnodizedAmber",
            baseColorFactor=[242, 148, 46, 255],
            metallicFactor=0.65,
            roughnessFactor=0.32,
        ),
        "oled_lens": trimesh.visual.material.PBRMaterial(
            name="SmokedOLEDGlass",
            baseColorFactor=[14, 18, 24, 255],
            metallicFactor=0.15,
            roughnessFactor=0.08,
        ),
        "usbc_metal": trimesh.visual.material.PBRMaterial(
            name="BrushedSteel",
            baseColorFactor=[192, 198, 206, 255],
            metallicFactor=0.88,
            roughnessFactor=0.28,
        ),
        "inlays": trimesh.visual.material.PBRMaterial(
            name="EngravedIvory",
            baseColorFactor=[242, 238, 228, 255],
            metallicFactor=0.0,
            roughnessFactor=0.55,
        ),
    }

    for name in ("body", "lid", "bezel_ring", "oled_lens", "usbc_metal", "inlays"):
        mesh = parts[name].copy()
        # Scale mm -> meters for glTF 2.0 standard units (56mm = 0.056m)
        mesh.apply_scale(0.001)
        mesh.visual = trimesh.visual.TextureVisuals(material=materials[name])
        scene.add_geometry(mesh, node_name=name, geom_name=name)

    scene.export(out_path)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    cad_dir = repo_root / "hardware" / "cad"
    cad_dir.mkdir(parents=True, exist_ok=True)

    raw_parts = build_enclosure()
    meshes = {k: manifold_to_trimesh(v) for k, v in raw_parts.items()}

    body_path = cad_dir / "studyfocus-body.stl"
    lid_path = cad_dir / "studyfocus-lid.stl"
    asm_path = cad_dir / "studyfocus-cube-assembly.stl"
    glb_path = cad_dir / "studyfocus-cube.glb"

    meshes["body"].export(body_path)
    meshes["lid"].export(lid_path)
    meshes["assembly"].export(asm_path)
    export_glb(meshes, glb_path)

    # Verify watertightness & dimensions
    stats = {}
    ok = True
    for key, p in [("body", body_path), ("lid", lid_path), ("assembly", asm_path)]:
        reloaded = trimesh.load(p)
        extents = [round(float(x), 3) for x in reloaded.extents]
        wt = bool(reloaded.is_watertight)
        vol_cm3 = round(float(reloaded.volume) / 1000.0, 2)
        stats[key] = {
            "file": p.name,
            "bytes": p.stat().st_size,
            "triangles": len(reloaded.faces),
            "extents_mm": extents,
            "watertight": wt,
            "volume_cm3": vol_cm3,
        }
        if not wt:
            ok = False

    asm_ext = stats["assembly"]["extents_mm"]
    if any(abs(v - CUBE_SIZE) > 0.05 for v in asm_ext):
        ok = False

    # Verify GLB loads cleanly and stays strictly within 56x56x56mm
    glb_scene = trimesh.load(glb_path)
    glb_ext = [round(float(x), 5) for x in glb_scene.extents]
    if any(abs(v - CUBE_SIZE / 1000.0) > 0.0005 for v in glb_ext):
        ok = False
    stats["glb"] = {
        "file": glb_path.name,
        "bytes": glb_path.stat().st_size,
        "geometries": len(glb_scene.geometry),
        "extents_m": glb_ext,
    }

    report = {"ok": ok, "cube_size_mm": CUBE_SIZE, "chamfer_mm": CHAMFER, "parts": stats}
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
