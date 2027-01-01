#!/usr/bin/env python3
"""
Parametric Watertight 3D Enclosure Generator (STL + PBR GLB) for KVM-Switch 2C.

Generates strictly watertight 2-manifold meshes aligned to the 102x64mm PCB:
  - kvm_switch_2c_top_shell.stl    (Chamfered aluminum-style top cover w/ OLED, button & LED cutouts)
  - kvm_switch_2c_bottom_tray.stl  (Base tray w/ M2.5 standoffs & exact rear/front USB I/O cutouts)
  - kvm_switch_2c_button_cap.stl   (Ergonomic chamfered mechanical switch keycap)
  - kvm_switch_2c_assembly.stl     (Full combined STL)
  - kvm_switch_2c_assembly.glb     (glTF 2.0 binary with PBR materials for web 3D viewers)

License: MIT (Copyright 2026 Creative Guild Contributors)
100% independent original geometry.
"""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

# Outer enclosure dimensions (mm), centered around PCB (0..102, 0..64) shifted by +3mm wall
# Enclosure spans X: [0, 108], Y: [0, 70], Z: [0, 22]
# PCB sits at X: [3, 105], Y: [3, 67], Z: [4.5, 6.1]
OUTER_X = 108.0
OUTER_Y = 70.0
TOTAL_Z = 22.0
WALL = 3.0
SPLIT_Z = 14.0  # Bottom tray: 0..14mm, Top shell: 14..22mm


def build_watertight_grid_solid(
    xs: list[float],
    ys: list[float],
    zs: list[float],
    solid_fn,
    vertex_transform=None,
) -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    """
    Build a strictly watertight 2-manifold triangle mesh from a non-uniform
    Cartesian grid (xs, ys, zs) and occupancy predicate solid_fn(cx, cy, cz).
    Adjacent solid cells share exact vertex indices -> guaranteed zero T-junctions
    and exact paired half-edges.
    """
    nx, ny, nz = len(xs) - 1, len(ys) - 1, len(zs) - 1
    occ = [
        [
            [
                bool(solid_fn(0.5 * (xs[i] + xs[i + 1]), 0.5 * (ys[j] + ys[j + 1]), 0.5 * (zs[k] + zs[k + 1])))
                for k in range(nz)
            ]
            for j in range(ny)
        ]
        for i in range(nx)
    ]

    vmap: dict[tuple[int, int, int], int] = {}
    verts: list[tuple[float, float, float]] = []
    tris: list[tuple[int, int, int]] = []

    def get_v(i: int, j: int, k: int) -> int:
        key = (i, j, k)
        idx = vmap.get(key)
        if idx is None:
            p = (xs[i], ys[j], zs[k])
            if vertex_transform is not None:
                p = vertex_transform(p)
            idx = len(verts)
            verts.append(p)
            vmap[key] = idx
        return idx

    def add_quad(a: int, b: int, c: int, d: int) -> None:
        # CCW winding looking from outside
        tris.append((a, b, c))
        tris.append((a, c, d))

    def is_solid(i: int, j: int, k: int) -> bool:
        if 0 <= i < nx and 0 <= j < ny and 0 <= k < nz:
            return occ[i][j][k]
        return False

    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                if not occ[i][j][k]:
                    continue
                # -X face
                if not is_solid(i - 1, j, k):
                    add_quad(get_v(i, j, k), get_v(i, j, k + 1), get_v(i, j + 1, k + 1), get_v(i, j + 1, k))
                # +X face
                if not is_solid(i + 1, j, k):
                    add_quad(get_v(i + 1, j, k), get_v(i + 1, j + 1, k), get_v(i + 1, j + 1, k + 1), get_v(i + 1, j, k + 1))
                # -Y face
                if not is_solid(i, j - 1, k):
                    add_quad(get_v(i, j, k), get_v(i + 1, j, k), get_v(i + 1, j, k + 1), get_v(i, j, k + 1))
                # +Y face
                if not is_solid(i, j + 1, k):
                    add_quad(get_v(i, j + 1, k), get_v(i, j + 1, k + 1), get_v(i + 1, j + 1, k + 1), get_v(i + 1, j + 1, k))
                # -Z face
                if not is_solid(i, j, k - 1):
                    add_quad(get_v(i, j, k), get_v(i, j + 1, k), get_v(i + 1, j + 1, k), get_v(i + 1, j, k))
                # +Z face
                if not is_solid(i, j, k + 1):
                    add_quad(get_v(i, j, k + 1), get_v(i + 1, j, k + 1), get_v(i + 1, j + 1, k + 1), get_v(i, j + 1, k + 1))

    return verts, tris


def unique_sorted(vals: list[float]) -> list[float]:
    cleaned = sorted({round(v, 4) for v in vals})
    return cleaned


def build_bottom_tray() -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    """
    Bottom anodized tray (108 x 70 x 14 mm):
      - Base floor Z: [0, 2.5]
      - Perimeter walls Z: [2.5, 14.0] with exact cutouts for:
        Rear wall (Y in [0, 3]):
          J1 Host A USB-C:  X [16.0, 26.0], Z [5.5, 10.5]  (PCB X=18 -> +3=21)
          J2 Host B USB-C:  X [40.0, 50.0], Z [5.5, 10.5]  (PCB X=42 -> +3=45)
          J3 Aux 5V USB-C:  X [66.0, 76.0], Z [5.5, 10.5]  (PCB X=68 -> +3=71)
          J4 3.5mm Remote:  X [88.0, 94.0], Z [5.5, 11.5]  (PCB X=88 -> +3=91)
        Front wall (Y in [67, 70]):
          J5 USB-A Port 1:  X [11.5, 26.5], Z [5.5, 12.5]  (PCB X=16 -> +3=19)
          J6 USB-A Port 2:  X [34.5, 49.5], Z [5.5, 12.5]  (PCB X=39 -> +3=42)
          J7 USB-A Port 3:  X [57.5, 72.5], Z [5.5, 12.5]  (PCB X=62 -> +3=65)
          J8 USB-C Port 4:  X [83.0, 93.0], Z [5.5, 10.5]  (PCB X=85 -> +3=88)
      - 4x internal M2.5 PCB standoffs at (7,7), (101,7), (7,63), (101,63), Z: [2.5, 4.5]
    """
    xs = unique_sorted([
        0.0, 3.0, 5.0, 9.0, 11.5, 16.0, 26.0, 26.5, 34.5, 40.0, 49.5, 50.0,
        57.5, 66.0, 72.5, 76.0, 83.0, 88.0, 93.0, 94.0, 99.0, 103.0, 105.0, 108.0,
    ])
    ys = unique_sorted([0.0, 3.0, 5.0, 9.0, 61.0, 65.0, 67.0, 70.0])
    zs = unique_sorted([0.0, 2.5, 4.5, 5.5, 10.5, 11.5, 12.5, 14.0])

    rear_cutouts = [
        (16.0, 26.0, 5.5, 10.5),
        (40.0, 50.0, 5.5, 10.5),
        (66.0, 76.0, 5.5, 10.5),
        (88.0, 94.0, 5.5, 11.5),
    ]
    front_cutouts = [
        (11.5, 26.5, 5.5, 12.5),
        (34.5, 49.5, 5.5, 12.5),
        (57.5, 72.5, 5.5, 12.5),
        (83.0, 93.0, 5.5, 10.5),
    ]
    standoffs = [(5.0, 9.0, 5.0, 9.0), (99.0, 103.0, 5.0, 9.0), (5.0, 9.0, 61.0, 65.0), (99.0, 103.0, 61.0, 65.0)]

    def solid(x: float, y: float, z: float) -> bool:
        if z < 2.5:
            return True
        # Standoffs
        if z < 4.5:
            for x0, x1, y0, y1 in standoffs:
                if x0 < x < x1 and y0 < y < y1:
                    return True
        # Outer walls
        in_wall = (x < 3.0 or x > 105.0 or y < 3.0 or y > 67.0)
        if not in_wall:
            return False
        # Rear cutouts
        if y < 3.0:
            for x0, x1, z0, z1 in rear_cutouts:
                if x0 < x < x1 and z0 < z < z1:
                    return False
        # Front cutouts
        if y > 67.0:
            for x0, x1, z0, z1 in front_cutouts:
                if x0 < x < x1 and z0 < z < z1:
                    return False
        return True

    return build_watertight_grid_solid(xs, ys, zs, solid)


def build_top_shell() -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    """
    Top anodized aluminum-style shell (108 x 70 x 8 mm, Z: [14.0, 22.0]):
      - 45-degree chamfer along all 4 upper perimeter edges (2.0 mm bevel)
      - 0.91" OLED recessed window cutout: X [12.0, 38.0], Y [28.0, 40.0]
      - Large tactile switch button cutout: X [48.0, 70.0], Y [20.0, 42.0]
      - 3x LED lightpipe apertures:
          LED1 (Host A Amber): X [49.5, 52.5], Y [13.5, 16.5]
          LED2 (Host B Cyan):  X [57.5, 60.5], Y [13.5, 16.5]
          LED3 (Fault Red):    X [65.5, 68.5], Y [13.5, 16.5]
      - Side wall skirt Z: [14.0, 19.0], top deck Z: [19.0, 22.0]
    """
    xs = unique_sorted([
        0.0, 2.0, 3.0, 12.0, 38.0, 48.0, 49.5, 52.5, 57.5, 60.5, 65.5, 68.5, 70.0, 105.0, 106.0, 108.0,
    ])
    ys = unique_sorted([
        0.0, 2.0, 3.0, 13.5, 16.5, 20.0, 28.0, 40.0, 42.0, 67.0, 68.0, 70.0,
    ])
    zs = unique_sorted([14.0, 19.0, 20.0, 22.0])

    cutouts = [
        (12.0, 38.0, 28.0, 40.0),   # 0.91" OLED viewing window
        (48.0, 70.0, 20.0, 42.0),   # Mechanical switch cap opening
        (49.5, 52.5, 13.5, 16.5),   # Host A LED
        (57.5, 60.5, 13.5, 16.5),   # Host B LED
        (65.5, 68.5, 13.5, 16.5),   # Fault LED
    ]

    def solid(x: float, y: float, z: float) -> bool:
        # Chamfered top ring: omit the outer 2mm x 2mm upper corner ring (Z > 20)
        if z > 20.0 and (x < 2.0 or x > 106.0 or y < 2.0 or y > 68.0):
            return False
        if z < 19.0:
            # Perimeter skirt only
            return x < 3.0 or x > 105.0 or y < 3.0 or y > 67.0
        # Top deck with cutouts
        for x0, x1, y0, y1 in cutouts:
            if x0 < x < x1 and y0 < y < y1:
                return False
        return True

    def bevel_transform(p: tuple[float, float, float]) -> tuple[float, float, float]:
        x, y, z = p
        # Create crisp 1.2mm chamfer on the top outer lip
        if abs(z - 22.0) < 1e-4:
            if abs(x - 2.0) < 1e-4:
                x = 2.6
            elif abs(x - 106.0) < 1e-4:
                x = 105.4
            if abs(y - 2.0) < 1e-4:
                y = 2.6
            elif abs(y - 68.0) < 1e-4:
                y = 67.4
        return (x, y, z)

    return build_watertight_grid_solid(xs, ys, zs, solid, vertex_transform=bevel_transform)


def build_button_cap() -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    """
    Ergonomic mechanical switch cap centered at X=59.0, Y=31.0:
      - Retention flange inside shell: 23.6 x 23.6 mm, Z: [17.5, 19.0]
      - Plunger stem pressing SW1: 6.0 x 6.0 mm, Z: [12.0, 17.5]
      - Visible cap body protruding above top shell: 20.8 x 20.8 mm, Z: [19.0, 23.8]
      - Chamfered top tactile bevel: Z: [23.8, 24.6]
    """
    cx, cy = 59.0, 31.0
    xs = unique_sorted([cx - 11.8, cx - 10.4, cx - 9.2, cx - 3.0, cx + 3.0, cx + 9.2, cx + 10.4, cx + 11.8])
    ys = unique_sorted([cy - 11.8, cy - 10.4, cy - 9.2, cy - 3.0, cy + 3.0, cy + 9.2, cy + 10.4, cy + 11.8])
    zs = unique_sorted([12.0, 17.5, 19.0, 23.8, 24.6])

    def solid(x: float, y: float, z: float) -> bool:
        dx, dy = abs(x - cx), abs(y - cy)
        if z < 17.5:
            return dx < 3.0 and dy < 3.0
        if z < 19.0:
            return dx < 11.8 and dy < 11.8
        if z < 23.8:
            return dx < 10.4 and dy < 10.4
        return dx < 9.2 and dy < 9.2

    return build_watertight_grid_solid(xs, ys, zs, solid)


def make_box(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float):
    """Simple watertight box helper for visual assembly accessories (OLED, ports, LEDs, PCB)."""
    return build_watertight_grid_solid([x0, x1], [y0, y1], [z0, z1], lambda _x, _y, _z: True)


def write_binary_stl(path: Path, parts: list[tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]]) -> None:
    total_tris = sum(len(tris) for _, tris in parts)
    header = b"KVM-Switch 2C Open-Source Hardware Enclosure (MIT) - Creative Guild".ljust(80, b"\x00")[:80]
    with path.open("wb") as fh:
        fh.write(header)
        fh.write(struct.pack("<I", total_tris))
        for verts, tris in parts:
            for a, b, c in tris:
                va, vb, vc = verts[a], verts[b], verts[c]
                ux, uy, uz = vb[0] - va[0], vb[1] - va[1], vb[2] - va[2]
                vx, vy, vz = vc[0] - va[0], vc[1] - va[1], vc[2] - va[2]
                nx = uy * vz - uz * vy
                ny = uz * vx - ux * vz
                nz = ux * vy - uy * vx
                ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
                fh.write(
                    struct.pack(
                        "<12fH",
                        nx / ln, ny / ln, nz / ln,
                        va[0], va[1], va[2],
                        vb[0], vb[1], vb[2],
                        vc[0], vc[1], vc[2],
                        0,
                    )
                )


def write_glb(
    path: Path,
    named_meshes: list[tuple[str, list[tuple[float, float, float]], list[tuple[int, int, int]], dict]],
) -> None:
    """
    Export multi-material PBR glTF 2.0 binary (.glb).
    Converts CAD Z-up (mm) to glTF Y-up (meters) centered at origin for standard 3D viewers.
    """
    bin_chunks = bytearray()
    buffer_views = []
    accessors = []
    materials = []
    meshes = []
    nodes = []

    cx, cy, cz = OUTER_X / 2.0, OUTER_Y / 2.0, TOTAL_Z / 2.0
    scale = 0.001  # mm -> meters

    def append_bytes(data: bytes, target: int) -> int:
        # 4-byte alignment
        while len(bin_chunks) % 4 != 0:
            bin_chunks.append(0)
        offset = len(bin_chunks)
        bin_chunks.extend(data)
        bv_idx = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data), "target": target})
        return bv_idx

    for idx, (name, verts, tris, mat) in enumerate(named_meshes):
        # Expand per-triangle flat normals for crisp CNC machined shading
        pos_data = bytearray()
        nrm_data = bytearray()
        idx_data = bytearray()
        pmin = [1e9, 1e9, 1e9]
        pmax = [-1e9, -1e9, -1e9]

        v_out = 0
        for a, b, c in tris:
            pts = []
            for vi in (a, b, c):
                x, y, z = verts[vi]
                # CAD (X right, Y front, Z up) -> glTF (X right, Y up, Z front)
                gx = (x - cx) * scale
                gy = (z - cz) * scale
                gz = (y - cy) * scale
                pts.append((gx, gy, gz))
                pmin[0] = min(pmin[0], gx)
                pmin[1] = min(pmin[1], gy)
                pmin[2] = min(pmin[2], gz)
                pmax[0] = max(pmax[0], gx)
                pmax[1] = max(pmax[1], gy)
                pmax[2] = max(pmax[2], gz)

            # Note: swapping Y and Z flips handedness, so reverse winding (0, 2, 1) to preserve outward normals
            p0, p1, p2 = pts[0], pts[2], pts[1]
            ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
            vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            nx, ny, nz = nx / ln, ny / ln, nz / ln

            for pt in (p0, p1, p2):
                pos_data.extend(struct.pack("<3f", pt[0], pt[1], pt[2]))
                nrm_data.extend(struct.pack("<3f", nx, ny, nz))
            idx_data.extend(struct.pack("<3I", v_out, v_out + 1, v_out + 2))
            v_out += 3

        bv_pos = append_bytes(bytes(pos_data), 34962)
        bv_nrm = append_bytes(bytes(nrm_data), 34962)
        bv_idx = append_bytes(bytes(idx_data), 34963)

        acc_pos = len(accessors)
        accessors.append({
            "bufferView": bv_pos, "componentType": 5126, "count": v_out, "type": "VEC3",
            "min": [round(v, 6) for v in pmin], "max": [round(v, 6) for v in pmax],
        })
        acc_nrm = len(accessors)
        accessors.append({"bufferView": bv_nrm, "componentType": 5126, "count": v_out, "type": "VEC3"})
        acc_idx = len(accessors)
        accessors.append({"bufferView": bv_idx, "componentType": 5125, "count": v_out, "type": "SCALAR"})

        mat_idx = len(materials)
        materials.append({"name": f"mat_{name}", **mat})

        meshes.append({
            "name": name,
            "primitives": [{
                "attributes": {"POSITION": acc_pos, "NORMAL": acc_nrm},
                "indices": acc_idx,
                "material": mat_idx,
            }],
        })
        nodes.append({"name": name, "mesh": idx})

    while len(bin_chunks) % 4 != 0:
        bin_chunks.append(0)

    gltf = {
        "asset": {"version": "2.0", "generator": "KVM-Switch 2C Parametric Enclosure Generator (MIT)"},
        "scene": 0,
        "scenes": [{"name": "KVM_Switch_2C_Assembly", "nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_chunks)}],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_chunks)
    with path.open("wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, total_len))
        fh.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        fh.write(json_bytes)
        fh.write(struct.pack("<II", len(bin_chunks), 0x004E4942))
        fh.write(bin_chunks)


def main() -> None:
    out_dir = Path(__file__).resolve().parent

    bottom = build_bottom_tray()
    top = build_top_shell()
    button = build_button_cap()

    write_binary_stl(out_dir / "kvm_switch_2c_bottom_tray.stl", [bottom])
    write_binary_stl(out_dir / "kvm_switch_2c_top_shell.stl", [top])
    write_binary_stl(out_dir / "kvm_switch_2c_button_cap.stl", [button])
    write_binary_stl(out_dir / "kvm_switch_2c_assembly.stl", [bottom, top, button])

    # Visual assembly parts for GLB (anodized aluminum look + OLED glass + metallic USB ports + glowing LEDs)
    pcb = make_box(3.2, 3.2, 4.5, 104.8, 66.8, 6.1)
    oled_glass = make_box(12.2, 28.2, 18.8, 37.8, 39.8, 21.6)
    led_a = make_box(49.7, 13.7, 18.8, 52.3, 16.3, 21.8)
    led_b = make_box(57.7, 13.7, 18.8, 60.3, 16.3, 21.8)
    led_f = make_box(65.7, 13.7, 18.8, 68.3, 16.3, 21.8)

    # Metallic front USB-A / USB-C shields + rear USB-C shields
    port_boxes = [
        # Front 3x USB-A shields & 1x USB-C shield
        make_box(12.0, 62.0, 6.0, 26.0, 69.5, 12.2),
        make_box(35.0, 62.0, 6.0, 49.0, 69.5, 12.2),
        make_box(58.0, 62.0, 6.0, 72.0, 69.5, 12.2),
        make_box(83.5, 62.5, 6.0, 92.5, 69.5, 10.0),
        # Rear Host A, Host B, Aux 5V USB-C shields
        make_box(16.5, 0.5, 6.0, 25.5, 7.5, 10.0),
        make_box(40.5, 0.5, 6.0, 49.5, 7.5, 10.0),
        make_box(66.5, 0.5, 6.0, 75.5, 7.5, 10.0),
    ]
    # Merge port shields into one mesh
    all_port_v: list[tuple[float, float, float]] = []
    all_port_t: list[tuple[int, int, int]] = []
    for pv, pt in port_boxes:
        off = len(all_port_v)
        all_port_v.extend(pv)
        all_port_t.extend((a + off, b + off, c + off) for a, b, c in pt)

    # Blue USB 3.0 tongues inside the 3 front USB-A ports
    tongue_boxes = [
        make_box(13.2, 66.0, 9.2, 24.8, 69.2, 11.2),
        make_box(36.2, 66.0, 9.2, 47.8, 69.2, 11.2),
        make_box(59.2, 66.0, 9.2, 70.8, 69.2, 11.2),
    ]
    all_t_v: list[tuple[float, float, float]] = []
    all_t_t: list[tuple[int, int, int]] = []
    for tv, tt in tongue_boxes:
        off = len(all_t_v)
        all_t_v.extend(tv)
        all_t_t.extend((a + off, b + off, c + off) for a, b, c in tt)

    named_meshes = [
        ("Bottom_Tray_Anodized_Al", bottom[0], bottom[1], {
            "pbrMetallicRoughness": {"baseColorFactor": [0.16, 0.18, 0.21, 1.0], "metallicFactor": 0.78, "roughnessFactor": 0.34},
        }),
        ("Top_Shell_Anodized_Al", top[0], top[1], {
            "pbrMetallicRoughness": {"baseColorFactor": [0.22, 0.25, 0.29, 1.0], "metallicFactor": 0.82, "roughnessFactor": 0.28},
        }),
        ("Mechanical_Switch_Cap", button[0], button[1], {
            "pbrMetallicRoughness": {"baseColorFactor": [0.92, 0.42, 0.14, 1.0], "metallicFactor": 0.25, "roughnessFactor": 0.35},
        }),
        ("OLED_091_Display_Glass", oled_glass[0], oled_glass[1], {
            "pbrMetallicRoughness": {"baseColorFactor": [0.03, 0.05, 0.08, 1.0], "metallicFactor": 0.10, "roughnessFactor": 0.08},
            "emissiveFactor": [0.04, 0.24, 0.34],
        }),
        ("LED_Host_A_Amber", led_a[0], led_a[1], {
            "pbrMetallicRoughness": {"baseColorFactor": [1.0, 0.68, 0.12, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.2},
            "emissiveFactor": [1.0, 0.62, 0.08],
        }),
        ("LED_Host_B_Cyan", led_b[0], led_b[1], {
            "pbrMetallicRoughness": {"baseColorFactor": [0.12, 0.42, 0.52, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.25},
            "emissiveFactor": [0.04, 0.22, 0.28],
        }),
        ("LED_Fault_Off", led_f[0], led_f[1], {
            "pbrMetallicRoughness": {"baseColorFactor": [0.22, 0.10, 0.10, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.3},
        }),
        ("USB_Metallic_Shields", all_port_v, all_port_t, {
            "pbrMetallicRoughness": {"baseColorFactor": [0.76, 0.79, 0.83, 1.0], "metallicFactor": 0.92, "roughnessFactor": 0.22},
        }),
        ("USB3_Blue_Insulators", all_t_v, all_t_t, {
            "pbrMetallicRoughness": {"baseColorFactor": [0.06, 0.34, 0.76, 1.0], "metallicFactor": 0.05, "roughnessFactor": 0.42},
        }),
        ("PCB_4Layer_FR4", pcb[0], pcb[1], {
            "pbrMetallicRoughness": {"baseColorFactor": [0.05, 0.24, 0.14, 1.0], "metallicFactor": 0.15, "roughnessFactor": 0.55},
        }),
    ]
    write_glb(out_dir / "kvm_switch_2c_assembly.glb", named_meshes)

    print(
        json.dumps(
            {
                "ok": True,
                "outer_mm": [OUTER_X, OUTER_Y, TOTAL_Z],
                "parts": {
                    "bottom_tray_tris": len(bottom[1]),
                    "top_shell_tris": len(top[1]),
                    "button_cap_tris": len(button[1]),
                    "glb_meshes": len(named_meshes),
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
