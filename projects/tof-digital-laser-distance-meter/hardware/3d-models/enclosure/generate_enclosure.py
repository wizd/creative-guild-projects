#!/usr/bin/env python3
"""Parametric watertight STL & glTF 2.0 (.glb) enclosure generator for LaserTape Mini.

Outer envelope: 88.0 mm (L) x 42.0 mm (W) x 16.5 mm (H)
  - Precision flat vertical reference edge at Y = 0.0 mm
  - Flush rear datum plane at X = 88.0 mm (matches firmware 88.0 mm datum offset)
  - Front optical apertures at X = 0.0 mm (VL53L4CX 940nm ToF + 650nm red aiming laser)
  - Reinforced through-lanyard hole at rear-top corner (X in [81.0, 85.5], Y in [34.0, 38.5])
  - Side USB-C port cutout at X = 88.0 mm / Y in [15.5, 26.5] (aligned with PCB J1)
  - Top 1.14" IPS portrait viewport + 3 tactile button apertures + ruler ticks

Generates strictly 2-manifold watertight binary STLs and a multi-material PBR .glb
using only the Python standard library.
"""

from __future__ import annotations

import json
import math
import struct
from collections import Counter
from collections.abc import Callable
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent

# Master dimensions (mm)
LEN_X = 88.0
WID_Y = 42.0
HGT_Z = 16.5
SPLIT_Z = 10.0  # Bottom shell: 0..10.0, Top shell: 10.0..16.5


def build_rectilinear_mesh(
    xs: list[float],
    ys: list[float],
    zs: list[float],
    is_solid: Callable[[float, float, float], bool],
) -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    """Extract a strictly watertight outward-oriented triangle mesh from a rectilinear solid."""
    nx, ny, nz = len(xs) - 1, len(ys) - 1, len(zs) - 1
    grid = [
        [
            [
                is_solid(
                    0.5 * (xs[i] + xs[i + 1]),
                    0.5 * (ys[j] + ys[j + 1]),
                    0.5 * (zs[k] + zs[k + 1]),
                )
                for k in range(nz)
            ]
            for j in range(ny)
        ]
        for i in range(nx)
    ]

    vert_map: dict[tuple[int, int, int], int] = {}
    verts: list[tuple[float, float, float]] = []
    tris: list[tuple[int, int, int]] = []

    def vid(ix: int, iy: int, iz: int) -> int:
        key = (ix, iy, iz)
        idx = vert_map.get(key)
        if idx is None:
            idx = len(verts)
            vert_map[key] = idx
            verts.append((xs[ix], ys[iy], zs[iz]))
        return idx

    def add_quad(
        p0: tuple[int, int, int],
        p1: tuple[int, int, int],
        p2: tuple[int, int, int],
        p3: tuple[int, int, int],
    ) -> None:
        a, b, c, d = vid(*p0), vid(*p1), vid(*p2), vid(*p3)
        tris.append((a, b, c))
        tris.append((a, c, d))

    def cell(i: int, j: int, k: int) -> bool:
        if 0 <= i < nx and 0 <= j < ny and 0 <= k < nz:
            return grid[i][j][k]
        return False

    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                if not grid[i][j][k]:
                    continue
                # -X face (outward normal -1,0,0)
                if not cell(i - 1, j, k):
                    add_quad((i, j, k), (i, j, k + 1), (i, j + 1, k + 1), (i, j + 1, k))
                # +X face (outward normal +1,0,0)
                if not cell(i + 1, j, k):
                    add_quad((i + 1, j, k), (i + 1, j + 1, k), (i + 1, j + 1, k + 1), (i + 1, j, k + 1))
                # -Y face (outward normal 0,-1,0)
                if not cell(i, j - 1, k):
                    add_quad((i, j, k), (i + 1, j, k), (i + 1, j, k + 1), (i, j, k + 1))
                # +Y face (outward normal 0,+1,0)
                if not cell(i, j + 1, k):
                    add_quad((i, j + 1, k), (i, j + 1, k + 1), (i + 1, j + 1, k + 1), (i + 1, j + 1, k))
                # -Z face (outward normal 0,0,-1)
                if not cell(i, j, k - 1):
                    add_quad((i, j, k), (i, j + 1, k), (i + 1, j + 1, k), (i + 1, j, k))
                # +Z face (outward normal 0,0,+1)
                if not cell(i, j, k + 1):
                    add_quad((i, j, k + 1), (i + 1, j, k + 1), (i + 1, j + 1, k + 1), (i, j + 1, k + 1))

    return verts, tris


def write_binary_stl(
    path: Path,
    verts: list[tuple[float, float, float]],
    tris: list[tuple[int, int, int]],
    header_label: str,
) -> None:
    header = header_label.encode("ascii", errors="ignore")[:80].ljust(80, b"\x00")
    buf = bytearray()
    buf.extend(header)
    buf.extend(struct.pack("<I", len(tris)))
    for i0, i1, i2 in tris:
        v0, v1, v2 = verts[i0], verts[i1], verts[i2]
        ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
        vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        mag = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        buf.extend(
            struct.pack(
                "<12fH",
                nx / mag,
                ny / mag,
                nz / mag,
                v0[0],
                v0[1],
                v0[2],
                v1[0],
                v1[1],
                v1[2],
                v2[0],
                v2[1],
                v2[2],
                0,
            )
        )
    path.write_bytes(bytes(buf))


def _in_lanyard_hole(x: float, y: float) -> bool:
    """Through-hole lanyard slot at rear-top corner (X in 81.0..85.5, Y in 34.0..38.5)."""
    return 81.0 <= x <= 85.5 and 34.0 <= y <= 38.5


def _in_lanyard_boss(x: float, y: float) -> bool:
    """Reinforced solid surround around lanyard hole so cavity does not break into it."""
    return 78.5 <= x <= 88.0 and 31.5 <= y <= 42.0


def build_bottom_shell() -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    xs = [0.0, 2.5, 5.0, 9.0, 76.0, 78.5, 81.0, 85.5, 88.0]
    ys = [0.0, 2.5, 5.0, 9.0, 12.0, 16.0, 22.0, 26.0, 31.5, 34.0, 38.5, 39.5, 42.0]
    zs = [0.0, 2.2, 5.0, 6.2, 8.8, SPLIT_Z]

    def solid(x: float, y: float, z: float) -> bool:
        if _in_lanyard_hole(x, y):
            return False
        # Solid outer floor
        if z < 2.2:
            return True
        # Reinforced lanyard corner block
        if _in_lanyard_boss(x, y):
            return True
        # Outer perimeter walls (2.5 mm thick; Y=0 is precision vertical reference edge)
        on_x_front = x < 2.5
        on_x_rear = x > 85.5
        on_y_wall = y < 2.5 or y > 39.5

        # Front optical aperture cutout (VL53L4CX ToF + 650nm Red Aiming Laser)
        if on_x_front and (12.0 < y < 26.0) and (5.0 < z < 8.8):
            return False
        # Rear USB-C receptacle aperture cutout (aligned with J1 at Y=21mm)
        if on_x_rear and (16.0 < y < 26.0) and (5.0 < z < 8.8):
            return False

        if on_x_front or on_x_rear or on_y_wall:
            return True

        # 4 internal PCB mounting standoffs (aligned with PCB M2.2 holes)
        return (
            z < 5.0
            and (5.0 < x < 9.0 or 76.0 < x < 78.5)
            and (5.0 < y < 9.0 or 31.5 < y < 34.0)
        )

    return build_rectilinear_mesh(xs, ys, zs, solid)


def build_top_shell() -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    xs = [
        0.0,
        2.5,
        12.0,
        42.5,
        48.0,
        54.0,
        58.0,
        64.0,
        68.0,
        74.0,
        78.5,
        81.0,
        85.5,
        88.0,
    ]
    ys = [
        0.0,
        2.5,
        11.5,
        15.0,
        27.0,
        30.5,
        31.5,
        34.0,
        38.5,
        39.5,
        42.0,
    ]
    zs = [SPLIT_Z, 14.3, 15.8, HGT_Z]

    def solid(x: float, y: float, z: float) -> bool:
        if _in_lanyard_hole(x, y):
            return False
        if _in_lanyard_boss(x, y):
            return True
        # Outer perimeter skirt
        on_wall = x < 2.5 or x > 85.5 or y < 2.5 or y > 39.5
        if z < 14.3:
            return on_wall
        # Top deck (z in 14.3..16.5) with cutouts:
        # 1.14" IPS Portrait viewport (30.5 x 19.0 mm)
        if 12.0 < x < 42.5 and 11.5 < y < 30.5:
            return False
        # 3 Tactile button cutouts (Measure / Mode / Datum)
        if 15.0 < y < 27.0 and (
            (48.0 < x < 54.0) or (58.0 < x < 64.0) or (68.0 < x < 74.0)
        ):
            return False
        # Subtle recessed ruler grip groove along Y=0..2.5 edge on top surface (z > 15.8)
        return not (z > 15.8 and y < 2.5 and 12.0 < x < 74.0)

    return build_rectilinear_mesh(xs, ys, zs, solid)


def build_buttons() -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    """3-key tactile button set with anti-drop retaining flange."""
    xs = [47.0, 48.3, 53.7, 55.0, 57.0, 58.3, 63.7, 65.0, 67.0, 68.3, 73.7, 75.0]
    ys = [14.0, 15.3, 26.7, 28.0]
    zs = [12.8, 14.2, 17.4]

    def solid(x: float, y: float, z: float) -> bool:
        # Retaining flange bridge linking 3 keys inside top shell (z in 12.8..14.2)
        if z < 14.2:
            return 47.0 <= x <= 75.0 and 14.0 <= y <= 28.0
        # 3 raised key caps protruding 0.9 mm above top deck
        return 15.3 <= y <= 26.7 and (
            (48.3 <= x <= 53.7) or (58.3 <= x <= 63.7) or (68.3 <= x <= 73.7)
        )

    return build_rectilinear_mesh(xs, ys, zs, solid)


def build_box_mesh(
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
) -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    return build_rectilinear_mesh([x0, x1], [y0, y1], [z0, z1], lambda _x, _y, _z: True)


def write_glb(
    path: Path,
    parts: list[tuple[str, list[tuple[float, float, float]], list[tuple[int, int, int]], list[float], float, float]],
) -> None:
    """Export a valid glTF 2.0 binary (.glb) containing named PBR mesh nodes (coordinates in meters)."""
    bin_blob = bytearray()
    buffer_views: list[dict] = []
    accessors: list[dict] = []
    materials: list[dict] = []
    meshes: list[dict] = []
    nodes: list[dict] = []

    def pad4(buf: bytearray) -> None:
        while len(buf) % 4 != 0:
            buf.append(0)

    for idx, (name, verts, tris, rgba, metallic, roughness) in enumerate(parts):
        # Convert mm -> meters and center around origin for clean 3D viewer framing
        cx, cy, cz = LEN_X * 0.5, WID_Y * 0.5, HGT_Z * 0.5
        # Build flat-shaded vertices per triangle so sharp CAD edges render crisp
        flat_pos: list[tuple[float, float, float]] = []
        flat_norm: list[tuple[float, float, float]] = []
        flat_idx: list[int] = []
        for i0, i1, i2 in tris:
            p0, p1, p2 = verts[i0], verts[i1], verts[i2]
            ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
            vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            mag = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            n = (nx / mag, ny / mag, nz / mag)
            base = len(flat_pos)
            for p in (p0, p1, p2):
                # Map CAD (X, Y, Z) -> glTF Y-up (X, Z, -Y) in meters
                flat_pos.append(((p[0] - cx) * 0.001, (p[2] - cz) * 0.001, -(p[1] - cy) * 0.001))
                flat_norm.append((n[0], n[2], -n[1]))
            flat_idx.extend([base, base + 1, base + 2])

        # Positions buffer
        pad4(bin_blob)
        pos_offset = len(bin_blob)
        for px, py, pz in flat_pos:
            bin_blob.extend(struct.pack("<3f", px, py, pz))
        pos_len = len(bin_blob) - pos_offset
        pos_min = [min(p[a] for p in flat_pos) for a in range(3)]
        pos_max = [max(p[a] for p in flat_pos) for a in range(3)]

        # Normals buffer
        pad4(bin_blob)
        norm_offset = len(bin_blob)
        for nx, ny, nz in flat_norm:
            bin_blob.extend(struct.pack("<3f", nx, ny, nz))
        norm_len = len(bin_blob) - norm_offset

        # Indices buffer (uint32)
        pad4(bin_blob)
        idx_offset = len(bin_blob)
        for k in flat_idx:
            bin_blob.extend(struct.pack("<I", k))
        idx_len = len(bin_blob) - idx_offset

        bv_pos = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": pos_offset, "byteLength": pos_len, "target": 34962})
        bv_norm = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": norm_offset, "byteLength": norm_len, "target": 34962})
        bv_idx = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": idx_offset, "byteLength": idx_len, "target": 34963})

        acc_pos = len(accessors)
        accessors.append(
            {
                "bufferView": bv_pos,
                "componentType": 5126,
                "count": len(flat_pos),
                "type": "VEC3",
                "min": pos_min,
                "max": pos_max,
            }
        )
        acc_norm = len(accessors)
        accessors.append(
            {
                "bufferView": bv_norm,
                "componentType": 5126,
                "count": len(flat_norm),
                "type": "VEC3",
            }
        )
        acc_idx = len(accessors)
        accessors.append(
            {
                "bufferView": bv_idx,
                "componentType": 5125,
                "count": len(flat_idx),
                "type": "SCALAR",
            }
        )

        materials.append(
            {
                "name": f"Mat_{name}",
                "pbrMetallicRoughness": {
                    "baseColorFactor": rgba,
                    "metallicFactor": metallic,
                    "roughnessFactor": roughness,
                },
            }
        )
        meshes.append(
            {
                "name": name,
                "primitives": [
                    {
                        "attributes": {"POSITION": acc_pos, "NORMAL": acc_norm},
                        "indices": acc_idx,
                        "material": idx,
                    }
                ],
            }
        )
        nodes.append({"name": name, "mesh": idx})

    pad4(bin_blob)
    gltf = {
        "asset": {
            "version": "2.0",
            "generator": "LaserTape Mini Parametric Enclosure Generator (MIT)",
        },
        "scene": 0,
        "scenes": [{"name": "LaserTapeMini", "nodes": list(range(len(nodes)))}],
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
    glb.extend(struct.pack("<III", 0x46546C67, 2, total_len))
    glb.extend(struct.pack("<II", len(json_bytes), 0x4E4F534A))
    glb.extend(json_bytes)
    glb.extend(struct.pack("<II", len(bin_blob), 0x004E4942))
    glb.extend(bin_blob)
    path.write_bytes(bytes(glb))


def quick_manifold_check(tris: list[tuple[int, int, int]]) -> tuple[int, int]:
    directed = Counter()
    for a, b, c in tris:
        for u, v in ((a, b), (b, c), (c, a)):
            directed[(u, v)] += 1
    boundary = 0
    non_manifold = 0
    seen: set[tuple[int, int]] = set()
    for (u, v), cnt in directed.items():
        key = (min(u, v), max(u, v))
        if key in seen:
            continue
        seen.add(key)
        rev = directed.get((v, u), 0)
        if cnt == 1 and rev == 1:
            continue
        if cnt + rev == 1:
            boundary += 1
        else:
            non_manifold += 1
    return boundary, non_manifold


def main() -> None:
    bottom_v, bottom_t = build_bottom_shell()
    top_v, top_t = build_top_shell()
    btn_v, btn_t = build_buttons()

    # Visual inserts for full assembly .glb (IPS display glass, front optical window, ruler strip)
    screen_v, screen_t = build_box_mesh(12.2, 42.3, 11.7, 30.3, 14.4, 16.2)
    optic_v, optic_t = build_box_mesh(0.2, 2.3, 12.2, 25.8, 5.2, 8.6)
    ruler_v, ruler_t = build_box_mesh(12.2, 73.8, 0.2, 2.3, 15.85, 16.45)

    write_binary_stl(OUT_DIR / "lasertape-mini-bottom.stl", bottom_v, bottom_t, "LaserTape Mini Bottom Shell 88x42x10mm MIT")
    write_binary_stl(OUT_DIR / "lasertape-mini-top.stl", top_v, top_t, "LaserTape Mini Top Shell 88x42x6.5mm MIT")
    write_binary_stl(OUT_DIR / "lasertape-mini-buttons.stl", btn_v, btn_t, "LaserTape Mini 3-Key Button Set MIT")

    write_glb(
        OUT_DIR / "lasertape-mini-assembly.glb",
        [
            ("BottomShell", bottom_v, bottom_t, [0.11, 0.13, 0.16, 1.0], 0.15, 0.62),
            ("TopShell", top_v, top_t, [0.18, 0.21, 0.25, 1.0], 0.12, 0.55),
            ("Buttons", btn_v, btn_t, [0.95, 0.36, 0.08, 1.0], 0.05, 0.38),
            ("DisplayGlass", screen_v, screen_t, [0.04, 0.06, 0.09, 1.0], 0.20, 0.12),
            ("OpticalWindow", optic_v, optic_t, [0.42, 0.04, 0.07, 1.0], 0.10, 0.15),
            ("VerticalDatumStrip", ruler_v, ruler_t, [0.78, 0.82, 0.87, 1.0], 0.85, 0.25),
        ],
    )

    for label, v, t in [
        ("bottom", bottom_v, bottom_t),
        ("top", top_v, top_t),
        ("buttons", btn_v, btn_t),
    ]:
        b, nm = quick_manifold_check(t)
        print(f"Generated {label}: {len(v)} verts, {len(t)} tris, boundary={b}, non_manifold={nm}")


if __name__ == "__main__":
    main()
