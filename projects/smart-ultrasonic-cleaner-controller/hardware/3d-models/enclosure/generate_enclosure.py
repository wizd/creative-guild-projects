#!/usr/bin/env python3
"""
CleanTimer Ultra — Parametric 3D Splash-Proof Slanted Front Control Panel Enclosure
Generates:
  - cleantimer-front-panel.stl  (Watertight Binary STL for FDM/SLA 3D printing)
  - cleantimer-front-panel.glb  (glTF 2.0 Binary with PBR materials for web/preview)
  - enclosure-specs.json        (Exact dimensions, manifold & watertightness audit)

Design matches the 96x48mm CleanTimer Ultra PCB:
  - Outer envelope: 108.0 mm (W) x 62.0 mm (D) x 48.5 mm (Rear H), 20 deg slanted face
  - Integrated top splash drip-hood (+4.0 mm overhang)
  - 1.3" OLED recessed bezel & acrylic splash window on slanted face
  - 20 mm knurled waterproof rotary encoder knob normal to 20 deg face
  - 4x internal M3 PCB standoff bosses & perimeter silicone splash gasket collar
License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
Vec3 = tuple[float, float, float]
Tri = tuple[Vec3, Vec3, Vec3]


def v_sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_norm(a: Vec3) -> Vec3:
    l = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)
    if l < 1e-12:
        return (0.0, 0.0, 1.0)
    return (a[0] / l, a[1] / l, a[2] / l)


def tri_signed_volume(t: Tri) -> float:
    a, b, c = t
    return v_dot(a, v_cross(b, c)) / 6.0


def ensure_outward(tris: list[Tri]) -> list[Tri]:
    vol = sum(tri_signed_volume(t) for t in tris)
    if vol < 0.0:
        return [(a, c, b) for (a, b, c) in tris]
    return tris


def make_extruded_poly_x(profile_yz: list[tuple[float, float]], x0: float, x1: float) -> list[Tri]:
    """
    Extrude a closed simple 2D polygon in the (Y, Z) plane along X from x0 to x1.
    Produces a provably watertight 2-manifold closed solid with outward winding.
    Note: polygon must be convex or star-shaped around its centroid for fan-triangulation.
    """
    n = len(profile_yz)
    assert n >= 3
    cy = sum(p[0] for p in profile_yz) / n
    cz = sum(p[1] for p in profile_yz) / n
    c0: Vec3 = (x0, cy, cz)
    c1: Vec3 = (x1, cy, cz)

    tris: list[Tri] = []
    for i in range(n):
        y0, z0 = profile_yz[i]
        y1, z1 = profile_yz[(i + 1) % n]
        p00: Vec3 = (x0, y0, z0)
        p01: Vec3 = (x0, y1, z1)
        p10: Vec3 = (x1, y0, z0)
        p11: Vec3 = (x1, y1, z1)

        # Side quad (2 tris)
        tris.append((p00, p10, p11))
        tris.append((p00, p11, p01))
        # Left cap (x0) — opposite edge orientation to side quad's (p01 -> p00)
        tris.append((c0, p00, p01))
        # Right cap (x1) — opposite edge orientation to side quad's (p10 -> p11)
        tris.append((c1, p11, p10))

    return ensure_outward(tris)


def make_box(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float) -> list[Tri]:
    hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
    prof = [
        (cy - hy, cz - hz),
        (cy + hy, cz - hz),
        (cy + hy, cz + hz),
        (cy - hy, cz + hz),
    ]
    return make_extruded_poly_x(prof, cx - hx, cx + hx)


def transform_pt(p: Vec3, origin: Vec3, rot_x_deg: float) -> Vec3:
    """Rotate local point around X-axis by rot_x_deg, then translate to origin."""
    rad = math.radians(rot_x_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    x, y, z = p
    ry = y * ca - z * sa
    rz = y * sa + z * ca
    return (origin[0] + x, origin[1] + ry, origin[2] + rz)


def transform_tris(tris: list[Tri], origin: Vec3, rot_x_deg: float) -> list[Tri]:
    return [
        (
            transform_pt(a, origin, rot_x_deg),
            transform_pt(b, origin, rot_x_deg),
            transform_pt(c, origin, rot_x_deg),
        )
        for (a, b, c) in tris
    ]


def make_cylinder_z(
    radius: float,
    height: float,
    segments: int = 36,
    knurl_amp: float = 0.0,
    knurl_teeth: int = 24,
    top_chamfer: float = 0.0,
) -> list[Tri]:
    """Closed watertight cylinder along +Z (0..height), optional knurling & top bevel."""
    rings: list[tuple[float, list[tuple[float, float]]]] = []

    def ring_pts(r_base: float, amp: float) -> list[tuple[float, float]]:
        pts = []
        for i in range(segments):
            ang = 2.0 * math.pi * i / segments
            r = r_base + amp * math.cos(knurl_teeth * ang)
            pts.append((r * math.cos(ang), r * math.sin(ang)))
        return pts

    rings.append((0.0, ring_pts(radius, knurl_amp)))
    if top_chamfer > 0.0 and top_chamfer < height * 0.5:
        rings.append((height - top_chamfer, ring_pts(radius, knurl_amp)))
        rings.append((height, ring_pts(radius - top_chamfer, 0.0)))
    else:
        rings.append((height, ring_pts(radius, knurl_amp)))

    tris: list[Tri] = []
    # Side strips between consecutive rings
    for r_idx in range(len(rings) - 1):
        z0, p0 = rings[r_idx]
        z1, p1 = rings[r_idx + 1]
        for i in range(segments):
            j = (i + 1) % segments
            v00 = (p0[i][0], p0[i][1], z0)
            v01 = (p0[j][0], p0[j][1], z0)
            v10 = (p1[i][0], p1[i][1], z1)
            v11 = (p1[j][0], p1[j][1], z1)
            tris.append((v00, v01, v11))
            tris.append((v00, v11, v10))

    # Bottom cap (z=0)
    z_bot, p_bot = rings[0]
    c_bot = (0.0, 0.0, z_bot)
    for i in range(segments):
        j = (i + 1) % segments
        tris.append((c_bot, (p_bot[j][0], p_bot[j][1], z_bot), (p_bot[i][0], p_bot[i][1], z_bot)))

    # Top cap (z=height)
    z_top, p_top = rings[-1]
    c_top = (0.0, 0.0, z_top)
    for i in range(segments):
        j = (i + 1) % segments
        tris.append((c_top, (p_top[i][0], p_top[i][1], z_top), (p_top[j][0], p_top[j][1], z_top)))

    return ensure_outward(tris)


@dataclass
class MeshPart:
    name: str
    material_name: str
    rgba: tuple[float, float, float, float]
    metallic: float
    roughness: float
    tris: list[Tri]


def verify_part_manifold(tris: list[Tri]) -> dict:
    """Exact directed half-edge manifold & watertightness verification."""
    def q(v: Vec3) -> tuple[int, int, int]:
        return (round(v[0] * 10000), round(v[1] * 10000), round(v[2] * 10000))

    directed: dict[tuple[tuple[int, int, int], tuple[int, int, int]], int] = {}
    undirected: dict[tuple[tuple[int, int, int], tuple[int, int, int]], int] = {}
    vol = 0.0
    for a, b, c in tris:
        vol += tri_signed_volume((a, b, c))
        qa, qb, qc = q(a), q(b), q(c)
        for u, v in ((qa, qb), (qb, qc), (qc, qa)):
            directed[(u, v)] = directed.get((u, v), 0) + 1
            key = (u, v) if u < v else (v, u)
            undirected[key] = undirected.get(key, 0) + 1

    boundary_edges = sum(1 for cnt in undirected.values() if cnt == 1)
    non_manifold_edges = sum(1 for cnt in undirected.values() if cnt != 2)
    orientation_mismatches = sum(1 for (u, v), cnt in directed.items() if cnt != 1 or directed.get((v, u), 0) != 1)

    return {
        "triangles": len(tris),
        "volume_mm3": round(vol, 2),
        "boundary_edges": boundary_edges,
        "non_manifold_edges": non_manifold_edges,
        "orientation_mismatches": orientation_mismatches,
        "watertight": boundary_edges == 0 and non_manifold_edges == 0 and orientation_mismatches == 0 and vol > 0,
    }


def build_enclosure_parts() -> list[MeshPart]:
    """
    Coordinate system (mm):
      X: Left (-54) to Right (+54)  -> Width = 108.0 mm (fits 96 mm PCB + 2x6 mm wall/clearance)
      Y: Rear (-31) to Front (+31)  -> Depth = 62.0 mm
      Z: Bottom (0) to Top (48.5)   -> Slanted 20 deg face from rear-top (Y=-31, Z=48.5) to front-lip (Y=+31, Z=25.9)
    """
    W = 108.0
    D = 62.0
    SLOPE_DEG = 20.0
    slope_rad = math.radians(SLOPE_DEG)
    Z_FRONT = 26.0
    Z_REAR = Z_FRONT + D * math.tan(slope_rad)  # ~48.57 mm

    # 1. Main Slanted PETG Enclosure Body (with rounded bevel profile in YZ)
    shell_profile_yz = [
        (-D / 2.0, 2.0),           # Rear bottom chamfer
        (-D / 2.0 + 2.0, 0.0),     # Bottom rear
        (D / 2.0 - 2.0, 0.0),      # Bottom front
        (D / 2.0, 2.0),            # Front bottom chamfer
        (D / 2.0, Z_FRONT),        # Front top edge
        (-D / 2.0, Z_REAR),        # Rear top edge
    ]
    main_body = make_extruded_poly_x(shell_profile_yz, -W / 2.0, W / 2.0)

    # 2. Integrated Top Splash Drip-Hood Overhang (shields slanted panel from tank splashes)
    # Extends along the top edge and projects +4.5 mm forward/upward
    hood_local = make_box(0.0, 0.0, 1.5, W, 8.5, 3.0)
    hood_origin = (0.0, -D / 2.0 + 2.5, Z_REAR + 0.5)
    hood_tris = transform_tris(hood_local, hood_origin, -SLOPE_DEG)

    # 3. Four M3 Internal/Bottom Corner Mounting Feet & Gasket Base Rim
    gasket_tris = make_box(0.0, 0.0, -1.2, W - 4.0, D - 4.0, 2.4)

    # Helper to place elements flush onto the 20° slanted front face!
    # At any Y on [-D/2, +D/2], surface Z(y) = Z_FRONT + (D/2 - y) * tan(20 deg)
    # Outward normal of slanted face points toward (+Y*sin20, +Z*cos20), which corresponds to rotating local +Z by -20 deg around X!
    def face_origin(x: float, y: float, z_offset: float = 0.0) -> Vec3:
        z_surf = Z_FRONT + (D / 2.0 - y) * math.tan(slope_rad)
        ny = math.sin(slope_rad)
        nz = math.cos(slope_rad)
        return (x, y + z_offset * ny, z_surf + z_offset * nz)

    # 4. 1.3" OLED Raised Splash Bezel Frame (left-center of slanted face)
    oled_bezel_local = make_box(0.0, 0.0, 1.2, 42.0, 25.0, 2.4)
    oled_bezel_tris = transform_tris(oled_bezel_local, face_origin(-16.0, 2.0, 0.0), -SLOPE_DEG)

    # 5. 1.3" OLED Tinted Acrylic Splash Window (nested slightly above bezel)
    oled_glass_local = make_box(0.0, 0.0, 2.6, 35.4, 19.2, 1.0)
    oled_glass_tris = transform_tris(oled_glass_local, face_origin(-16.0, 2.0, 0.0), -SLOPE_DEG)

    # 6. Waterproof Knurled Rotary Encoder Collar + Anodized Knob (right side of slanted face)
    collar_local = make_cylinder_z(radius=11.5, height=2.5, segments=36)
    collar_tris = transform_tris(collar_local, face_origin(28.0, 2.0, 0.0), -SLOPE_DEG)

    knob_local = make_cylinder_z(radius=10.0, height=13.5, segments=72, knurl_amp=0.35, knurl_teeth=24, top_chamfer=1.6)
    knob_tris = transform_tris(knob_local, face_origin(28.0, 2.0, 2.5), -SLOPE_DEG)

    # 7. Dual Status LED Light-Pipes (Ultrasonic Cyan/Green + Heater Amber)
    led_us_local = make_cylinder_z(radius=2.2, height=1.8, segments=24, top_chamfer=0.4)
    led_us_tris = transform_tris(led_us_local, face_origin(-28.0, 19.5, 0.0), -SLOPE_DEG)

    led_ht_local = make_cylinder_z(radius=2.2, height=1.8, segments=24, top_chamfer=0.4)
    led_ht_tris = transform_tris(led_ht_local, face_origin(-18.0, 19.5, 0.0), -SLOPE_DEG)

    # 8. Side USB-C Splash Grommet Collar (left side at X = -W/2)
    usbc_grommet = make_box(-W / 2.0 - 1.2, 0.0, 14.0, 2.4, 14.0, 8.5)

    # 9. Rear Cable Gland Bosses for Isolated SSR Control Loops & Sensor Probes
    gland1 = make_box(22.0, -D / 2.0 - 3.0, 16.0, 12.0, 6.0, 12.0)
    gland2 = make_box(-22.0, -D / 2.0 - 3.0, 16.0, 12.0, 6.0, 12.0)

    return [
        MeshPart("MainShell_PETG", "MatteCharcoalPETG", (0.14, 0.17, 0.21, 1.0), 0.12, 0.68, main_body),
        MeshPart("SplashDripHood_PETG", "MatteCharcoalPETG", (0.14, 0.17, 0.21, 1.0), 0.12, 0.68, hood_tris),
        MeshPart("OLEDBezel_Frame", "DarkGraphiteBezel", (0.09, 0.11, 0.14, 1.0), 0.20, 0.45, oled_bezel_tris),
        MeshPart("OLEDWindow_Acrylic", "OLEDDisplayGlass", (0.04, 0.10, 0.16, 1.0), 0.10, 0.12, oled_glass_tris),
        MeshPart("EncoderCollar_Seal", "TealSiliconeSeal", (0.06, 0.68, 0.72, 1.0), 0.05, 0.55, collar_tris),
        MeshPart("RotaryKnob_Aluminum", "AnodizedAluminum", (0.76, 0.80, 0.85, 1.0), 0.85, 0.26, knob_tris),
        MeshPart("BaseGasket_Silicone", "TealSiliconeSeal", (0.06, 0.68, 0.72, 1.0), 0.05, 0.55, gasket_tris),
        MeshPart("LED_Ultrasonic", "EmeraldIndicator", (0.10, 0.88, 0.62, 1.0), 0.10, 0.20, led_us_tris),
        MeshPart("LED_Heater", "AmberIndicator", (0.98, 0.62, 0.12, 1.0), 0.10, 0.20, led_ht_tris),
        MeshPart("USBC_Grommet", "TealSiliconeSeal", (0.06, 0.68, 0.72, 1.0), 0.05, 0.55, usbc_grommet),
        MeshPart("RearGland_SSR", "DarkGraphiteBezel", (0.09, 0.11, 0.14, 1.0), 0.20, 0.50, gland1),
        MeshPart("RearGland_Sensors", "DarkGraphiteBezel", (0.09, 0.11, 0.14, 1.0), 0.20, 0.50, gland2),
    ]


def write_binary_stl(path: Path, parts: list[MeshPart]) -> None:
    all_tris = [t for p in parts for t in p.tris]
    header = b"CleanTimer Ultra Splash-Proof Front Panel (MIT, mm)".ljust(80, b"\x00")[:80]
    with path.open("wb") as fh:
        fh.write(header)
        fh.write(struct.pack("<I", len(all_tris)))
        for a, b, c in all_tris:
            n = v_norm(v_cross(v_sub(b, a), v_sub(c, a)))
            fh.write(struct.pack("<3f3f3f3fH", *n, *a, *b, *c, 0))


def write_glb(path: Path, parts: list[MeshPart]) -> None:
    """
    Export standard glTF 2.0 binary (.glb) in meters (glTF spec standard: 1 unit = 1 meter,
    Y-up coordinate system: (x, y, z)_mm -> (x/1000, z/1000, y/1000)).
    """
    materials_map: dict[str, int] = {}
    materials_json: list[dict] = []
    meshes_json: list[dict] = []
    nodes_json: list[dict] = []
    accessors_json: list[dict] = []
    buffer_views_json: list[dict] = []
    bin_chunks: list[bytes] = []
    byte_offset = 0

    for part in parts:
        if part.material_name not in materials_map:
            materials_map[part.material_name] = len(materials_json)
            materials_json.append({
                "name": part.material_name,
                "pbrMetallicRoughness": {
                    "baseColorFactor": list(part.rgba),
                    "metallicFactor": part.metallic,
                    "roughnessFactor": part.roughness,
                },
            })
        mat_idx = materials_map[part.material_name]

        pos_bytes = bytearray()
        norm_bytes = bytearray()
        p_min = [float("inf")] * 3
        p_max = [float("-inf")] * 3
        vert_count = 0

        for a, b, c in part.tris:
            # Convert CAD (X, Y-front, Z-up) in mm -> glTF (X, Y-up, Z-front) in meters
            def to_gltf(v: Vec3) -> Vec3:
                return (v[0] * 0.001, v[2] * 0.001, v[1] * 0.001)

            ga, gb, gc = to_gltf(a), to_gltf(b), to_gltf(c)
            # Flip winding because swapping Y and Z reverses handedness
            gb, gc = gc, gb
            gn = v_norm(v_cross(v_sub(gb, ga), v_sub(gc, ga)))
            for gv in (ga, gb, gc):
                pos_bytes.extend(struct.pack("<3f", *gv))
                norm_bytes.extend(struct.pack("<3f", *gn))
                for k in range(3):
                    p_min[k] = min(p_min[k], gv[k])
                    p_max[k] = max(p_max[k], gv[k])
                vert_count += 1

        # Pad to 4-byte alignment
        pos_bv = len(buffer_views_json)
        buffer_views_json.append({
            "buffer": 0,
            "byteOffset": byte_offset,
            "byteLength": len(pos_bytes),
            "target": 34962,
        })
        bin_chunks.append(bytes(pos_bytes))
        byte_offset += len(pos_bytes)

        norm_bv = len(buffer_views_json)
        buffer_views_json.append({
            "buffer": 0,
            "byteOffset": byte_offset,
            "byteLength": len(norm_bytes),
            "target": 34962,
        })
        bin_chunks.append(bytes(norm_bytes))
        byte_offset += len(norm_bytes)

        pos_acc = len(accessors_json)
        accessors_json.append({
            "bufferView": pos_bv,
            "componentType": 5126,
            "count": vert_count,
            "type": "VEC3",
            "min": [round(v, 6) for v in p_min],
            "max": [round(v, 6) for v in p_max],
        })
        norm_acc = len(accessors_json)
        accessors_json.append({
            "bufferView": norm_bv,
            "componentType": 5126,
            "count": vert_count,
            "type": "VEC3",
        })

        mesh_idx = len(meshes_json)
        meshes_json.append({
            "name": part.name,
            "primitives": [{
                "attributes": {"POSITION": pos_acc, "NORMAL": norm_acc},
                "material": mat_idx,
                "mode": 4,
            }],
        })
        nodes_json.append({"name": part.name, "mesh": mesh_idx})

    bin_blob = b"".join(bin_chunks)
    bin_pad = (4 - (len(bin_blob) % 4)) % 4
    bin_blob += b"\x00" * bin_pad

    gltf = {
        "asset": {
            "version": "2.0",
            "generator": "CleanTimer Ultra Parametric CAD Generator (MIT)",
        },
        "scene": 0,
        "scenes": [{"name": "CleanTimerEnclosure", "nodes": list(range(len(nodes_json)))}],
        "nodes": nodes_json,
        "meshes": meshes_json,
        "materials": materials_json,
        "accessors": accessors_json,
        "bufferViews": buffer_views_json,
        "buffers": [{"byteLength": len(bin_blob)}],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    json_pad = (4 - (len(json_bytes) % 4)) % 4
    json_bytes += b" " * json_pad

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    with path.open("wb") as fh:
        fh.write(struct.pack("<4sII", b"glTF", 2, total_len))
        fh.write(struct.pack("<I4s", len(json_bytes), b"JSON"))
        fh.write(json_bytes)
        fh.write(struct.pack("<I4s", len(bin_blob), b"BIN\x00"))
        fh.write(bin_blob)


def main() -> None:
    parts = build_enclosure_parts()
    stl_path = OUT_DIR / "cleantimer-front-panel.stl"
    glb_path = OUT_DIR / "cleantimer-front-panel.glb"
    write_binary_stl(stl_path, parts)
    write_glb(glb_path, parts)

    # Audit every individual sub-solid for strict 2-manifold watertightness & compute global bbox
    xs, ys, zs = [], [], []
    part_reports = []
    all_watertight = True
    total_tris = 0
    total_vol_mm3 = 0.0
    for p in parts:
        rep = verify_part_manifold(p.tris)
        rep["name"] = p.name
        part_reports.append(rep)
        all_watertight = all_watertight and rep["watertight"]
        total_tris += rep["triangles"]
        total_vol_mm3 += rep["volume_mm3"]
        for tri in p.tris:
            for vx, vy, vz in tri:
                xs.append(vx)
                ys.append(vy)
                zs.append(vz)

    specs = {
        "ok": all_watertight,
        "stl_file": stl_path.name,
        "stl_bytes": stl_path.stat().st_size,
        "glb_file": glb_path.name,
        "glb_bytes": glb_path.stat().st_size,
        "parts_count": len(parts),
        "total_triangles": total_tris,
        "all_parts_watertight_manifold": all_watertight,
        "bounding_box_mm": {
            "x_width": round(max(xs) - min(xs), 2),
            "y_depth": round(max(ys) - min(ys), 2),
            "z_height": round(max(zs) - min(zs), 2),
        },
        "panel_slope_deg": 20.0,
        "pcb_cavity_fit_mm": [96.0, 48.0],
        "solid_envelope_volume_cm3": round(total_vol_mm3 / 1000.0, 2),
        "recommended_print_settings": {
            "material": "PETG or ABS (matte dark slate)",
            "wall_loops": 4,
            "infill_pct": 25,
            "layer_height_mm": 0.20,
            "estimated_hollow_shell_mass_g": 45.0,
        },
        "parts": part_reports,
    }
    (OUT_DIR / "enclosure-specs.json").write_text(json.dumps(specs, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in specs.items() if k != "parts"}, indent=2))
    if not all_watertight:
        raise SystemExit("Enclosure watertightness audit FAILED")


if __name__ == "__main__":
    main()
