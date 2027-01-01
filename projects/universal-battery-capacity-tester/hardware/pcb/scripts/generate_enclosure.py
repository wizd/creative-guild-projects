#!/usr/bin/env python3
"""
CellCheck Pro — 15-Degree Tilted Desktop Testing Dock 3D Mesh Generator & Verifier
Project: universal-battery-capacity-tester (Creative Guild Batch 3 #67)
License: MIT (Copyright (c) 2026 Creative Guild Contributors)

Generates watertight manifold 3D geometry (no external dependencies required):
  - hardware/enclosure/cellcheck-pro-dock.stl  (binary STL for 3D printing, 130x92x46mm)
  - hardware/enclosure/cellcheck-pro-dock.glb  (binary glTF 2.0 multi-material PBR assembly)
  - hardware/enclosure/enclosure_metrics.json  (manifoldness, volume, bounding box verification)
"""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENC_DIR = ROOT / "hardware" / "enclosure"

Vec3 = tuple[float, float, float]
Tri = tuple[int, int, int]


class MeshPart:
    def __init__(self, name: str, base_color: tuple[float, float, float, float],
                 metallic: float = 0.05, roughness: float = 0.65):
        self.name = name
        self.base_color = base_color
        self.metallic = metallic
        self.roughness = roughness
        self.verts: list[Vec3] = []
        self.tris: list[Tri] = []

    def add_box(self, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float,
                tilt_deg: float = 0.0, pivot_y: float = 0.0, pivot_z: float = 0.0) -> None:
        """Add an exact watertight closed hexahedron (12 outward-facing CCW triangles)."""
        corners = [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ]
        if abs(tilt_deg) > 1e-6:
            rad = math.radians(tilt_deg)
            c, s = math.cos(rad), math.sin(rad)
            rot_corners = []
            for x, y, z in corners:
                dy, dz = y - pivot_y, z - pivot_z
                ny = pivot_y + dy * c - dz * s
                nz = pivot_z + dy * s + dz * c
                rot_corners.append((x, ny, nz))
            corners = rot_corners

        base = len(self.verts)
        self.verts.extend(corners)
        # 6 faces with strict right-hand outward winding
        faces = [
            (0, 3, 2), (0, 2, 1),  # bottom (-Z)
            (4, 5, 6), (4, 6, 7),  # top (+Z)
            (0, 1, 5), (0, 5, 4),  # front (-Y)
            (2, 3, 7), (2, 7, 6),  # back (+Y)
            (0, 4, 7), (0, 7, 3),  # left (-X)
            (1, 2, 6), (1, 6, 5),  # right (+X)
        ]
        for a, b, c_idx in faces:
            self.tris.append((base + a, base + b, base + c_idx))

    def add_wedge_prism(self, x0: float, x1: float, y0: float, y1: float,
                        z_bot: float, z_front_top: float, z_back_top: float) -> None:
        """Add a watertight trapezoidal sloped wedge prism (ergonomic 15-deg desktop body)."""
        corners = [
            (x0, y0, z_bot), (x1, y0, z_bot), (x1, y1, z_bot), (x0, y1, z_bot),
            (x0, y0, z_front_top), (x1, y0, z_front_top), (x1, y1, z_back_top), (x0, y1, z_back_top),
        ]
        base = len(self.verts)
        self.verts.extend(corners)
        faces = [
            (0, 3, 2), (0, 2, 1),
            (4, 5, 6), (4, 6, 7),
            (0, 1, 5), (0, 5, 4),
            (2, 3, 7), (2, 7, 6),
            (0, 4, 7), (0, 7, 3),
            (1, 2, 6), (1, 6, 5),
        ]
        for a, b, c_idx in faces:
            self.tris.append((base + a, base + b, base + c_idx))

    def add_cylinder(self, cx: float, cy: float, z0: float, z1: float, radius: float,
                     segs: int = 24, axis: str = "z", tilt_deg: float = 0.0,
                     pivot_y: float = 0.0, pivot_z: float = 0.0) -> None:
        """Add a watertight closed cylinder along Z or Y axis with optional X-axis tilt."""
        rad_t = math.radians(tilt_deg)
        ct, st = math.cos(rad_t), math.sin(rad_t)

        def xform(x: float, y: float, z: float) -> Vec3:
            if abs(tilt_deg) < 1e-6:
                return (x, y, z)
            dy, dz = y - pivot_y, z - pivot_z
            return (x, pivot_y + dy * ct - dz * st, pivot_z + dy * st + dz * ct)

        base = len(self.verts)
        if axis == "z":
            c_bot = xform(cx, cy, z0)
            c_top = xform(cx, cy, z1)
            self.verts.append(c_bot)
            self.verts.append(c_top)
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                self.verts.append(xform(cx + radius * math.cos(a), cy + radius * math.sin(a), z0))
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                self.verts.append(xform(cx + radius * math.cos(a), cy + radius * math.sin(a), z1))
        else:  # cylinder lying along Y axis (battery cell!)
            y0_c, y1_c = z0, z1
            c_bot = xform(cx, y0_c, cy)
            c_top = xform(cx, y1_c, cy)
            self.verts.append(c_bot)
            self.verts.append(c_top)
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                self.verts.append(xform(cx + radius * math.cos(a), y0_c, cy - radius * math.sin(a)))
            for i in range(segs):
                a = 2.0 * math.pi * i / segs
                self.verts.append(xform(cx + radius * math.cos(a), y1_c, cy - radius * math.sin(a)))

        bot_center = base
        top_center = base + 1
        bot_ring = base + 2
        top_ring = base + 2 + segs
        for i in range(segs):
            nxt = (i + 1) % segs
            self.tris.append((bot_center, bot_ring + nxt, bot_ring + i))
            self.tris.append((top_center, top_ring + i, top_ring + nxt))
            self.tris.append((bot_ring + i, bot_ring + nxt, top_ring + nxt))
            self.tris.append((bot_ring + i, top_ring + nxt, top_ring + i))


def tri_normal_and_area(v0: Vec3, v1: Vec3, v2: Vec3) -> tuple[Vec3, float]:
    ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
    vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    mag = math.sqrt(nx * nx + ny * ny + nz * nz)
    if mag < 1e-12:
        return ((0.0, 0.0, 1.0), 0.0)
    return ((nx / mag, ny / mag, nz / mag), 0.5 * mag)


def verify_part_manifold(part: MeshPart) -> dict:
    edge_counts: dict[tuple[int, int], int] = {}
    dir_edges: dict[tuple[int, int], int] = {}
    signed_vol = 0.0
    degenerate = 0
    xs, ys, zs = [], [], []
    for x, y, z in part.verts:
        xs.append(x)
        ys.append(y)
        zs.append(z)
    for a, b, c in part.tris:
        v0, v1, v2 = part.verts[a], part.verts[b], part.verts[c]
        _, area = tri_normal_and_area(v0, v1, v2)
        if area < 1e-7:
            degenerate += 1
        # Signed tetrahedron volume
        signed_vol += (
            v0[0] * (v1[1] * v2[2] - v1[2] * v2[1])
            - v0[1] * (v1[0] * v2[2] - v1[2] * v2[0])
            + v0[2] * (v1[0] * v2[1] - v1[1] * v2[0])
        ) / 6.0
        for u, v in ((a, b), (b, c), (c, a)):
            key = (min(u, v), max(u, v))
            edge_counts[key] = edge_counts.get(key, 0) + 1
            dir_edges[(u, v)] = dir_edges.get((u, v), 0) + 1

    non_manifold_edges = sum(1 for cnt in edge_counts.values() if cnt != 2)
    winding_errors = sum(1 for (u, v), cnt in dir_edges.items() if cnt != 1 or dir_edges.get((v, u), 0) != 1)
    return {
        "name": part.name,
        "vertices": len(part.verts),
        "triangles": len(part.tris),
        "volume_mm3": round(signed_vol, 2),
        "degenerate_triangles": degenerate,
        "non_manifold_edges": non_manifold_edges,
        "winding_errors": winding_errors,
        "watertight": non_manifold_edges == 0 and winding_errors == 0 and signed_vol > 0 and degenerate == 0,
        "bbox_mm": {
            "x": [round(min(xs), 2), round(max(xs), 2)],
            "y": [round(min(ys), 2), round(max(ys), 2)],
            "z": [round(min(zs), 2), round(max(zs), 2)],
        },
    }


def build_dock_enclosure() -> list[MeshPart]:
    """Build the 15-degree tilted CellCheck Pro desktop dock + hardware assembly."""
    tilt = 15.0
    tan_t = math.tan(math.radians(tilt))
    # Outer dock footprint: 130mm (X: -65..+65) x 92mm (Y: 0..92)
    # Front base height: 18mm at Y=0 -> Rear height: 18 + 92*tan(15) = 42.65mm at Y=92
    z_front = 18.0
    z_back = z_front + 92.0 * tan_t

    dock = MeshPart("dock_body_charcoal", (0.14, 0.16, 0.20, 1.0), metallic=0.05, roughness=0.72)

    # 1. Main 15-deg sloped chassis wedge (solid printable base)
    dock.add_wedge_prism(-65.0, 65.0, 0.0, 92.0, 2.0, z_front, z_back)

    # 2. Four corner non-slip foot pads (Z=0..2mm)
    for fx in (-56.0, 56.0):
        for fy in (9.0, 83.0):
            dock.add_cylinder(fx, fy, 0.0, 2.0, 5.5, segs=20, axis="z")

    # 3. Perimeter bezel walls around the 118x76mm PCB cavity (tilted at 15 deg, pivot at Y=0, Z=z_front)
    wall_h = 8.5
    # Left & Right walls
    dock.add_box(-65.0, 0.0, z_front, -59.5, 92.0, z_front + wall_h, tilt, 0.0, z_front)
    dock.add_box(59.5, 0.0, z_front, 65.0, 92.0, z_front + wall_h, tilt, 0.0, z_front)
    # Front lip (with angled OLED viewing shelf)
    dock.add_box(-59.5, 0.0, z_front, 59.5, 7.5, z_front + wall_h, tilt, 0.0, z_front)
    # Rear wall (split left/right of USB-C & 4010 fan exhaust slot)
    dock.add_box(-59.5, 84.5, z_front, -22.0, 92.0, z_front + wall_h + 2.5, tilt, 0.0, z_front)
    dock.add_box(22.0, 84.5, z_front, 59.5, 92.0, z_front + wall_h + 2.5, tilt, 0.0, z_front)

    # 4. 4x M3 PCB mounting standoffs matching PCB corners (4,4; 114,4; 4,72; 114,72)
    for sx in (-55.0, 55.0):
        for sy in (11.5, 79.5):
            dock.add_cylinder(sx, sy, z_front, z_front + 3.2, 3.0, segs=16, axis="z",
                              tilt_deg=tilt, pivot_y=0.0, pivot_z=z_front)

    # 5. Battery bay divider ribs separating 4 universal slots (CH1..CH4) on the left/center deck
    for rx in (-57.5, -34.5, -11.5, 11.5, 34.5):
        dock.add_box(rx - 1.0, 11.0, z_front + 3.2, rx + 1.0, 74.0, z_front + 14.0, tilt, 0.0, z_front)

    # 6. Side cooling louver fins along left/right flanks
    for i in range(5):
        ly = 16.0 + i * 13.0
        dock.add_box(-66.4, ly, 6.0 + i * 2.2, -65.0, ly + 8.0, 10.0 + i * 2.2)
        dock.add_box(65.0, ly, 6.0 + i * 2.2, 66.4, ly + 8.0, 10.0 + i * 2.2)

    # --- Visual Assembly Parts for GLB showcase (PCB + Electronics + 4 Battery Cells) ---
    pcb = MeshPart("pcb_fr4_green", (0.06, 0.34, 0.20, 1.0), metallic=0.15, roughness=0.45)
    pcb.add_box(-59.0, 7.5, z_front + 3.2, 59.0, 83.5, z_front + 4.8, tilt, 0.0, z_front)

    oled = MeshPart("oled_1_3_sh1106", (0.05, 0.07, 0.11, 1.0), metallic=0.1, roughness=0.18)
    oled.add_box(37.5, 22.0, z_front + 5.0, 57.5, 58.0, z_front + 8.8, tilt, 0.0, z_front)

    # 4x White Ceramic 1-Ohm 5W Power Resistors at rear thermal zone
    resistors = MeshPart("power_resistors_5w", (0.88, 0.87, 0.84, 1.0), metallic=0.02, roughness=0.75)
    for cx in (-46.0, -23.0, 0.0, 23.0):
        resistors.add_box(cx - 8.5, 74.5, z_front + 4.8, cx + 8.5, 81.0, z_front + 10.5, tilt, 0.0, z_front)

    # Metallic shield (ESP32-C3 + USB-C + spring contacts)
    metal = MeshPart("metal_contacts_shield", (0.76, 0.78, 0.82, 1.0), metallic=0.88, roughness=0.25)
    metal.add_box(39.0, 64.0, z_front + 4.8, 53.0, 79.0, z_front + 7.8, tilt, 0.0, z_front)  # ESP32-C3
    metal.add_box(-5.0, 83.0, z_front + 3.8, 5.0, 91.5, z_front + 7.2, tilt, 0.0, z_front)   # USB-C port
    for cx in (-46.0, -23.0, 0.0, 23.0):
        metal.add_box(cx - 5.0, 12.0, z_front + 4.8, cx + 5.0, 14.5, z_front + 16.0, tilt, 0.0, z_front)
        metal.add_box(cx - 5.0, 69.5, z_front + 4.8, cx + 5.0, 72.0, z_front + 16.0, tilt, 0.0, z_front)

    # 4 Color-Coded Battery Cells matching the validated dataviz palette!
    # CH1: 18650 Li-ion (#2563EB), CH2: AA NiMH (#D97706), CH3: 18650 LiFePO4 (#0D9488), CH4: AA Alkaline (#7C3AED)
    cell_specs = [
        ("cell_ch1_18650_liion", -46.0, 15.5, 68.5, 9.0, (0.145, 0.388, 0.922, 1.0)),
        ("cell_ch2_aa_nimh", -23.0, 18.0, 66.0, 7.1, (0.851, 0.467, 0.024, 1.0)),
        ("cell_ch3_18650_lifepo4", 0.0, 15.5, 68.5, 9.0, (0.051, 0.580, 0.533, 1.0)),
        ("cell_ch4_aa_alkaline", 23.0, 18.0, 66.0, 7.1, (0.486, 0.227, 0.929, 1.0)),
    ]
    cell_parts: list[MeshPart] = []
    for cname, cx, y0, y1, rad, rgba in cell_specs:
        cp = MeshPart(cname, rgba, metallic=0.22, roughness=0.32)
        cp.add_cylinder(cx, z_front + 5.2 + rad, y0, y1, rad, segs=24, axis="y",
                        tilt_deg=tilt, pivot_y=0.0, pivot_z=z_front)
        cell_parts.append(cp)

    return [dock, pcb, oled, resistors, metal] + cell_parts


def write_binary_stl(part: MeshPart, path: Path) -> None:
    header = b"CellCheck Pro 15-deg Desktop Testing Dock - MIT License (Creative Guild)        "[:80]
    with path.open("wb") as f:
        f.write(header)
        f.write(struct.pack("<I", len(part.tris)))
        for a, b, c in part.tris:
            v0, v1, v2 = part.verts[a], part.verts[b], part.verts[c]
            (nx, ny, nz), _ = tri_normal_and_area(v0, v1, v2)
            f.write(struct.pack(
                "<12fH",
                nx, ny, nz,
                v0[0], v0[1], v0[2],
                v1[0], v1[1], v1[2],
                v2[0], v2[1], v2[2],
                0,
            ))


def write_glb(parts: list[MeshPart], path: Path) -> None:
    """Write a standards-compliant glTF 2.0 binary (.glb) with per-part PBR materials (in meters)."""
    scale = 0.001  # mm -> meters per glTF 2.0 specification
    bin_blob = bytearray()
    buffer_views = []
    accessors = []
    materials = []
    meshes = []
    nodes = []

    def pad4(buf: bytearray) -> None:
        while len(buf) % 4 != 0:
            buf.append(0)

    for idx, part in enumerate(parts):
        # Expand flat-shaded per-face vertices so normals are crisp on CAD edges
        pos_data = bytearray()
        norm_data = bytearray()
        idx_data = bytearray()
        min_p = [1e9, 1e9, 1e9]
        max_p = [-1e9, -1e9, -1e9]
        v_cursor = 0
        for a, b, c in part.tris:
            v0, v1, v2 = part.verts[a], part.verts[b], part.verts[c]
            (nx, ny, nz), _ = tri_normal_and_area(v0, v1, v2)
            # Convert CAD Z-up (x, y, z) to glTF Y-up (x, z, -y) in meters
            gn = (nx, nz, -ny)
            for vx, vy, vz in (v0, v1, v2):
                gx, gy, gz = vx * scale, vz * scale, -vy * scale
                pos_data.extend(struct.pack("<3f", gx, gy, gz))
                norm_data.extend(struct.pack("<3f", *gn))
                min_p[0] = min(min_p[0], gx)
                min_p[1] = min(min_p[1], gy)
                min_p[2] = min(min_p[2], gz)
                max_p[0] = max(max_p[0], gx)
                max_p[1] = max(max_p[1], gy)
                max_p[2] = max(max_p[2], gz)
            idx_data.extend(struct.pack("<3I", v_cursor, v_cursor + 1, v_cursor + 2))
            v_cursor += 3

        pad4(bin_blob)
        pos_off = len(bin_blob)
        bin_blob.extend(pos_data)
        pos_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": pos_off, "byteLength": len(pos_data), "target": 34962})
        pos_acc = len(accessors)
        accessors.append({
            "bufferView": pos_bv, "componentType": 5126, "count": v_cursor, "type": "VEC3",
            "min": [round(x, 6) for x in min_p], "max": [round(x, 6) for x in max_p],
        })

        pad4(bin_blob)
        norm_off = len(bin_blob)
        bin_blob.extend(norm_data)
        norm_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": norm_off, "byteLength": len(norm_data), "target": 34962})
        norm_acc = len(accessors)
        accessors.append({
            "bufferView": norm_bv, "componentType": 5126, "count": v_cursor, "type": "VEC3",
        })

        pad4(bin_blob)
        idx_off = len(bin_blob)
        bin_blob.extend(idx_data)
        idx_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": idx_off, "byteLength": len(idx_data), "target": 34963})
        idx_acc = len(accessors)
        accessors.append({
            "bufferView": idx_bv, "componentType": 5125, "count": v_cursor, "type": "SCALAR",
        })

        materials.append({
            "name": part.name,
            "pbrMetallicRoughness": {
                "baseColorFactor": list(part.base_color),
                "metallicFactor": part.metallic,
                "roughnessFactor": part.roughness,
            },
        })
        meshes.append({
            "name": part.name,
            "primitives": [{
                "attributes": {"POSITION": pos_acc, "NORMAL": norm_acc},
                "indices": idx_acc,
                "material": idx,
            }],
        })
        nodes.append({"name": part.name, "mesh": idx})

    pad4(bin_blob)
    gltf = {
        "asset": {"version": "2.0", "generator": "cellcheck-pro-enclosure-gen 1.0"},
        "scene": 0,
        "scenes": [{"name": "CellCheckProAssembly", "nodes": list(range(len(nodes)))}],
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
    with path.open("wb") as f:
        f.write(struct.pack("<3I", 0x46546C67, 2, total_len))  # 'glTF', v2, length
        f.write(struct.pack("<2I", len(json_bytes), 0x4E4F534A))  # JSON chunk
        f.write(json_bytes)
        f.write(struct.pack("<2I", len(bin_blob), 0x004E4942))  # BIN chunk
        f.write(bin_blob)


def main() -> None:
    ENC_DIR.mkdir(parents=True, exist_ok=True)
    parts = build_dock_enclosure()
    dock_only = parts[0]

    stl_path = ENC_DIR / "cellcheck-pro-dock.stl"
    glb_path = ENC_DIR / "cellcheck-pro-dock.glb"
    write_binary_stl(dock_only, stl_path)
    write_glb(parts, glb_path)

    metrics = [verify_part_manifold(p) for p in parts]
    all_watertight = all(m["watertight"] for m in metrics)
    summary = {
        "stl_file": str(stl_path.relative_to(ROOT)),
        "stl_bytes": stl_path.stat().st_size,
        "glb_file": str(glb_path.relative_to(ROOT)),
        "glb_bytes": glb_path.stat().st_size,
        "all_parts_watertight": all_watertight,
        "parts": metrics,
    }
    (ENC_DIR / "enclosure_metrics.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    if not all_watertight:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
