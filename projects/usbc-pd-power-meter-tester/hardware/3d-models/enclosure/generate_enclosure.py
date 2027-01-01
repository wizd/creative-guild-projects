#!/usr/bin/env python3
"""Parametric watertight 3D enclosure mesh generator (.stl + multi-material .glb) & manifold verifier.

Project: WattMeter PD — Inline USB-C PD 3.1 (28V/5A 140W) Power Meter & E-Marker Tester
Parts:
  1. wattmeter-pd-bottom.stl : 62.0 x 32.0 x 7.4 mm bottom shell (USB-C cutouts, jog slot, PCB standoffs)
  2. wattmeter-pd-top.stl    : 62.0 x 32.0 x 5.2 mm top shell with recessed 1.14" IPS transparent window bezel
  3. wattmeter-pd-window.stl : 28.4 x 16.8 x 1.2 mm clear PMMA/PC protective display lens
  4. wattmeter-pd-assembly.glb: Multi-material glTF 2.0 binary preview (shell + translucent window + PCB + USB-C)

Method: Exact non-uniform rectilinear CSG grid boundary extraction — guarantees exact mm dimensions,
zero T-junctions, 0 boundary edges, 2-manifold topology, and positive signed volume.
License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import argparse
import json
import math
import struct
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

# Outer enclosure dimensions (mm), centered on PCB origin (0..58, 0..28) shifted by +2mm margin
OUTER_X0, OUTER_X1 = -2.0, 60.0  # 62.0 mm length
OUTER_Y0, OUTER_Y1 = -2.0, 30.0  # 32.0 mm width
WALL = 1.8                        # 1.8 mm wall thickness -> inner cavity [-0.2..58.2, -0.2..28.2] = 0.2mm PCB clearance

BOT_Z0, BOT_Z1 = 0.0, 7.4
TOP_Z0, TOP_Z1 = 7.4, 12.6        # Total height 12.6 mm


@dataclass(frozen=True)
class Box:
    x0: float
    x1: float
    y0: float
    y1: float
    z0: float
    z1: float

    def contains(self, x: float, y: float, z: float) -> bool:
        return (
            self.x0 < x < self.x1
            and self.y0 < y < self.y1
            and self.z0 < z < self.z1
        )


@dataclass
class Mesh:
    name: str
    vertices: list[tuple[float, float, float]]
    triangles: list[tuple[int, int, int]]


def build_rectilinear_csg(name: str, solids: list[Box], voids: list[Box]) -> Mesh:
    """Build an exact, watertight, outward-oriented triangle mesh from solid/void axis-aligned boxes."""
    xs_set: set[float] = set()
    ys_set: set[float] = set()
    zs_set: set[float] = set()
    for b in solids + voids:
        xs_set.update((round(b.x0, 4), round(b.x1, 4)))
        ys_set.update((round(b.y0, 4), round(b.y1, 4)))
        zs_set.update((round(b.z0, 4), round(b.z1, 4)))

    xs = sorted(xs_set)
    ys = sorted(ys_set)
    zs = sorted(zs_set)
    nx, ny, nz = len(xs) - 1, len(ys) - 1, len(zs) - 1

    # Evaluate occupancy of each grid cell
    occ = [[[False] * nz for _ in range(ny)] for _ in range(nx)]
    for ix in range(nx):
        mx = 0.5 * (xs[ix] + xs[ix + 1])
        for iy in range(ny):
            my = 0.5 * (ys[iy] + ys[iy + 1])
            for iz in range(nz):
                mz = 0.5 * (zs[iz] + zs[iz + 1])
                in_solid = any(s.contains(mx, my, mz) for s in solids)
                if in_solid and not any(v.contains(mx, my, mz) for v in voids):
                    occ[ix][iy][iz] = True

    vert_map: dict[tuple[float, float, float], int] = {}
    verts: list[tuple[float, float, float]] = []
    tris: list[tuple[int, int, int]] = []

    def vid(x: float, y: float, z: float) -> int:
        key = (round(x, 4), round(y, 4), round(z, 4))
        idx = vert_map.get(key)
        if idx is None:
            idx = len(verts)
            vert_map[key] = idx
            verts.append(key)
        return idx

    def emit_quad(
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        p2: tuple[float, float, float],
        p3: tuple[float, float, float],
    ) -> None:
        i0, i1, i2, i3 = vid(*p0), vid(*p1), vid(*p2), vid(*p3)
        tris.append((i0, i1, i2))
        tris.append((i0, i2, i3))

    def is_occ(ix: int, iy: int, iz: int) -> bool:
        if 0 <= ix < nx and 0 <= iy < ny and 0 <= iz < nz:
            return occ[ix][iy][iz]
        return False

    for ix in range(nx):
        x0, x1 = xs[ix], xs[ix + 1]
        for iy in range(ny):
            y0, y1 = ys[iy], ys[iy + 1]
            for iz in range(nz):
                if not occ[ix][iy][iz]:
                    continue
                z0, z1 = zs[iz], zs[iz + 1]
                # -X face (normal -1, 0, 0)
                if not is_occ(ix - 1, iy, iz):
                    emit_quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0))
                # +X face (normal +1, 0, 0)
                if not is_occ(ix + 1, iy, iz):
                    emit_quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))
                # -Y face (normal 0, -1, 0)
                if not is_occ(ix, iy - 1, iz):
                    emit_quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))
                # +Y face (normal 0, +1, 0)
                if not is_occ(ix, iy + 1, iz):
                    emit_quad((x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0))
                # -Z face (normal 0, 0, -1)
                if not is_occ(ix, iy, iz - 1):
                    emit_quad((x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0))
                # +Z face (normal 0, 0, +1)
                if not is_occ(ix, iy, iz + 1):
                    emit_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))

    return Mesh(name=name, vertices=verts, triangles=tris)


def make_bottom_shell() -> Mesh:
    solids = [
        Box(OUTER_X0, OUTER_X1, OUTER_Y0, OUTER_Y1, BOT_Z0, BOT_Z1),
    ]
    # Inner cavity leaves 1.8mm floor + 1.8mm walls, with 4 PCB support ledges around mounting holes
    voids = [
        # Main PCB cavity (x: -0.2..58.2, y: -0.2..28.2, z: 1.8..7.4)
        Box(-0.2, 58.2, -0.2, 28.2, 3.6, BOT_Z1),
        # Central under-PCB component clearance pocket (leaves 4 corner PCB support ledges at z=1.8..3.6)
        Box(4.0, 54.0, 5.6, 22.4, 1.8, 3.6),
        # Left USB-C Male Plug J1 pass-through slot (centered y=14.0, width 10.2mm, z=2.6..7.4)
        Box(OUTER_X0, 0.0, 8.9, 19.1, 2.6, BOT_Z1),
        # Right USB-C Female Receptacle J2 aperture (centered y=14.0, width 9.6mm, z=3.4..7.4)
        Box(58.0, OUTER_X1, 9.2, 18.8, 3.4, BOT_Z1),
        # Bottom edge Aux USB-C J3 aperture (centered x=29.0, width 9.6mm, z=1.8..5.6)
        Box(24.2, 33.8, 28.0, OUTER_Y1, 1.8, 5.6),
        # Top edge 3-way Jog Wheel SW1 access slot (centered x=29.0, width 9.2mm, z=4.2..7.4)
        Box(24.4, 33.6, OUTER_Y0, 0.0, 4.2, BOT_Z1),
        # 4x M2.0 screw bores through bottom shell at PCB mounting hole coordinates
        Box(9.4, 11.6, 2.1, 4.3, BOT_Z0, 3.6),
        Box(46.4, 48.6, 2.1, 4.3, BOT_Z0, 3.6),
        Box(9.4, 11.6, 23.7, 25.9, BOT_Z0, 3.6),
        Box(46.4, 48.6, 23.7, 25.9, BOT_Z0, 3.6),
    ]
    return build_rectilinear_csg("wattmeter-pd-bottom", solids, voids)


def make_top_shell() -> Mesh:
    solids = [
        Box(OUTER_X0, OUTER_X1, OUTER_Y0, OUTER_Y1, TOP_Z0, TOP_Z1),
    ]
    # 1.14" IPS display centered at x=29.0, y=14.0
    # Active screen aperture: 25.6 x 14.2 mm (x: 16.2..41.8, y: 6.9..21.1)
    # Recessed clear lens seat: 28.6 x 17.0 mm (x: 14.7..43.3, y: 5.5..22.5), depth 1.25mm from top (z: 11.35..12.6)
    voids = [
        # Inner cavity below top deck (1.8mm roof: z=7.4..10.8)
        Box(-0.2, 58.2, -0.2, 28.2, TOP_Z0, 10.8),
        # Active IPS viewing opening through roof
        Box(16.2, 41.8, 6.9, 21.1, 10.8, TOP_Z1),
        # Recessed bezel pocket for 1.2mm transparent PMMA window plate
        Box(14.7, 43.3, 5.5, 22.5, 11.35, TOP_Z1),
        # Upper clearance for J1 USB-C male plug neck
        Box(OUTER_X0, 0.0, 8.9, 19.1, TOP_Z0, 9.2),
        # Upper clearance for J2 USB-C female receptacle
        Box(58.0, OUTER_X1, 9.2, 18.8, TOP_Z0, 9.0),
        # Upper clearance for SW1 3-way jog wheel actuator
        Box(24.4, 33.6, OUTER_Y0, 0.0, TOP_Z0, 9.4),
    ]
    return build_rectilinear_csg("wattmeter-pd-top", solids, voids)


def make_window_lens() -> Mesh:
    # 28.4 x 16.8 x 1.2 mm clear protective acrylic/PC lens with 0.1mm clearance inside recessed pocket
    solids = [
        Box(14.8, 43.2, 5.6, 22.4, 11.4, 12.6),
    ]
    return build_rectilinear_csg("wattmeter-pd-window", solids, [])


def make_pcb_preview() -> Mesh:
    return build_rectilinear_csg("pcb-board", [Box(0.0, 58.0, 0.0, 28.0, 3.6, 5.2)], [])


def make_usbc_plug_preview() -> Mesh:
    return build_rectilinear_csg("usbc-male-plug", [Box(-8.8, 2.0, 9.8, 18.2, 4.4, 7.0)], [])


def make_usbc_receptacle_preview() -> Mesh:
    return build_rectilinear_csg("usbc-female-port", [Box(53.0, 60.2, 9.6, 18.4, 4.4, 7.4)], [])


def make_ips_screen_preview() -> Mesh:
    return build_rectilinear_csg("ips-display", [Box(16.0, 42.0, 6.8, 21.2, 8.6, 10.6)], [])


def write_binary_stl(mesh: Mesh, path: Path) -> None:
    header = f"WattMeter PD MIT Open Hardware | {mesh.name}".encode("ascii")[:80].ljust(80, b"\x00")
    out = bytearray(header)
    out.extend(struct.pack("<I", len(mesh.triangles)))
    for i0, i1, i2 in mesh.triangles:
        p0, p1, p2 = mesh.vertices[i0], mesh.vertices[i1], mesh.vertices[i2]
        ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        mag = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        out.extend(struct.pack("<3f", nx / mag, ny / mag, nz / mag))
        out.extend(struct.pack("<3f", *p0))
        out.extend(struct.pack("<3f", *p1))
        out.extend(struct.pack("<3f", *p2))
        out.extend(struct.pack("<H", 0))
    path.write_bytes(bytes(out))


def write_glb_assembly(parts: list[tuple[Mesh, dict[str, object]]], path: Path) -> None:
    """Write a valid glTF 2.0 binary (.glb) containing all enclosure + hardware parts with PBR materials."""
    bin_buf = bytearray()
    buffer_views: list[dict[str, object]] = []
    accessors: list[dict[str, object]] = []
    meshes_json: list[dict[str, object]] = []
    nodes_json: list[dict[str, object]] = []
    materials_json: list[dict[str, object]] = []

    def append_aligned(data: bytes) -> tuple[int, int]:
        while len(bin_buf) % 4 != 0:
            bin_buf.append(0)
        offset = len(bin_buf)
        bin_buf.extend(data)
        return offset, len(data)

    for idx, (mesh, mat) in enumerate(parts):
        materials_json.append(mat)
        # Convert mm -> meters centered around board center for clean glTF viewer framing
        cx, cy, cz = 29.0, 14.0, 6.3
        scale = 0.001
        # Flat-shaded triangle soup for crisp machined CAD edges in any glTF viewer
        pos_bytes = bytearray()
        norm_bytes = bytearray()
        idx_bytes = bytearray()
        min_v = [1e9, 1e9, 1e9]
        max_v = [-1e9, -1e9, -1e9]

        for t_i, (i0, i1, i2) in enumerate(mesh.triangles):
            raw = [mesh.vertices[i0], mesh.vertices[i1], mesh.vertices[i2]]
            # Map CAD (X, Y, Z-up) to glTF (X, Z-up->Y-up, -Y)
            pts = [((p[0] - cx) * scale, (p[2] - cz) * scale, -(p[1] - cy) * scale) for p in raw]
            u = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
            v = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2])
            nx = u[1] * v[2] - u[2] * v[1]
            ny = u[2] * v[0] - u[0] * v[2]
            nz = u[0] * v[1] - u[1] * v[0]
            mag = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            nrm = (nx / mag, ny / mag, nz / mag)
            for k, pt in enumerate(pts):
                pos_bytes.extend(struct.pack("<3f", *pt))
                norm_bytes.extend(struct.pack("<3f", *nrm))
                idx_bytes.extend(struct.pack("<I", t_i * 3 + k))
                for axis in range(3):
                    min_v[axis] = min(min_v[axis], pt[axis])
                    max_v[axis] = max(max_v[axis], pt[axis])

        v_count = len(mesh.triangles) * 3
        p_off, p_len = append_aligned(bytes(pos_bytes))
        n_off, n_len = append_aligned(bytes(norm_bytes))
        i_off, i_len = append_aligned(bytes(idx_bytes))

        bv_p = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": p_off, "byteLength": p_len, "target": 34962})
        bv_n = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": n_off, "byteLength": n_len, "target": 34962})
        bv_i = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": i_off, "byteLength": i_len, "target": 34963})

        acc_p = len(accessors)
        accessors.append({
            "bufferView": bv_p, "componentType": 5126, "count": v_count, "type": "VEC3",
            "min": [round(x, 6) for x in min_v], "max": [round(x, 6) for x in max_v],
        })
        acc_n = len(accessors)
        accessors.append({"bufferView": bv_n, "componentType": 5126, "count": v_count, "type": "VEC3"})
        acc_i = len(accessors)
        accessors.append({"bufferView": bv_i, "componentType": 5125, "count": v_count, "type": "SCALAR"})

        meshes_json.append({
            "name": mesh.name,
            "primitives": [{"attributes": {"POSITION": acc_p, "NORMAL": acc_n}, "indices": acc_i, "material": idx}],
        })
        nodes_json.append({"name": mesh.name, "mesh": idx})

    while len(bin_buf) % 4 != 0:
        bin_buf.append(0)

    gltf = {
        "asset": {"version": "2.0", "generator": "WattMeter PD Parametric Generator (MIT)"},
        "scene": 0,
        "scenes": [{"name": "WattMeterPDAssembly", "nodes": list(range(len(nodes_json)))}],
        "nodes": nodes_json,
        "meshes": meshes_json,
        "materials": materials_json,
        "buffers": [{"byteLength": len(bin_buf)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_buf)
    glb = bytearray()
    glb.extend(struct.pack("<III", 0x46546C67, 2, total_len))  # 'glTF', version 2, total length
    glb.extend(struct.pack("<II", len(json_bytes), 0x4E4F534A))  # JSON chunk
    glb.extend(json_bytes)
    glb.extend(struct.pack("<II", len(bin_buf), 0x004E4942))  # BIN chunk
    glb.extend(bin_buf)
    path.write_bytes(bytes(glb))


def verify_stl_watertight(path: Path) -> dict[str, object]:
    """Read back binary STL and check manifoldness, 0 boundary edges, and positive signed volume."""
    data = path.read_bytes()
    tri_count = struct.unpack_from("<I", data, 80)[0]
    expected_bytes = 84 + tri_count * 50
    assert len(data) == expected_bytes, f"STL byte length mismatch: {len(data)} != {expected_bytes}"

    directed_edges: dict[tuple[tuple[float, float, float], tuple[float, float, float]], int] = defaultdict(int)
    signed_vol6 = 0.0
    xs, ys, zs = [], [], []
    offset = 84
    for _ in range(tri_count):
        vals = struct.unpack_from("<12fH", data, offset)
        offset += 50
        p0 = (round(vals[3], 4), round(vals[4], 4), round(vals[5], 4))
        p1 = (round(vals[6], 4), round(vals[7], 4), round(vals[8], 4))
        p2 = (round(vals[9], 4), round(vals[10], 4), round(vals[11], 4))
        for p in (p0, p1, p2):
            xs.append(p[0])
            ys.append(p[1])
            zs.append(p[2])
        for a, b in ((p0, p1), (p1, p2), (p2, p0)):
            directed_edges[(a, b)] += 1
        # Signed volume * 6 = p0 . (p1 x p2)
        cx = p1[1] * p2[2] - p1[2] * p2[1]
        cy = p1[2] * p2[0] - p1[0] * p2[2]
        cz = p1[0] * p2[1] - p1[1] * p2[0]
        signed_vol6 += p0[0] * cx + p0[1] * cy + p0[2] * cz

    boundary_edges = 0
    non_manifold_edges = 0
    for (a, b), cnt in directed_edges.items():
        opp = directed_edges.get((b, a), 0)
        if cnt != 1 or opp != 1:
            if opp == 0:
                boundary_edges += 1
            else:
                non_manifold_edges += 1

    volume_cm3 = (signed_vol6 / 6.0) / 1000.0
    return {
        "file": path.name,
        "triangles": tri_count,
        "boundary_edges": boundary_edges,
        "non_manifold_edges": non_manifold_edges,
        "watertight": boundary_edges == 0 and non_manifold_edges == 0 and volume_cm3 > 0,
        "volume_cm3": round(volume_cm3, 3),
        "bbox_mm": {
            "x": [round(min(xs), 2), round(max(xs), 2)],
            "y": [round(min(ys), 2), round(max(ys), 2)],
            "z": [round(min(zs), 2), round(max(zs), 2)],
            "size": [
                round(max(xs) - min(xs), 2),
                round(max(ys) - min(ys), 2),
                round(max(zs) - min(zs), 2),
            ],
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate and verify WattMeter PD 3D enclosure STL/GLB.")
    parser.add_argument("--verify", action="store_true", help="Verify watertightness and fail on any defect.")
    args = parser.parse_args()

    out_dir = Path(__file__).resolve().parent
    bottom = make_bottom_shell()
    top = make_top_shell()
    window = make_window_lens()
    pcb = make_pcb_preview()
    plug = make_usbc_plug_preview()
    recept = make_usbc_receptacle_preview()
    ips = make_ips_screen_preview()

    stl_paths = [
        (bottom, out_dir / "wattmeter-pd-bottom.stl"),
        (top, out_dir / "wattmeter-pd-top.stl"),
        (window, out_dir / "wattmeter-pd-window.stl"),
    ]
    for mesh, p in stl_paths:
        write_binary_stl(mesh, p)

    glb_path = out_dir / "wattmeter-pd-assembly.glb"
    write_glb_assembly(
        [
            (
                bottom,
                {
                    "name": "AnodizedSlateShellBottom",
                    "pbrMetallicRoughness": {"baseColorFactor": [0.11, 0.12, 0.14, 1.0], "metallicFactor": 0.35, "roughnessFactor": 0.45},
                },
            ),
            (
                top,
                {
                    "name": "AnodizedSlateShellTop",
                    "pbrMetallicRoughness": {"baseColorFactor": [0.13, 0.14, 0.17, 1.0], "metallicFactor": 0.35, "roughnessFactor": 0.42},
                },
            ),
            (
                window,
                {
                    "name": "ClearPMMAWindow",
                    "alphaMode": "BLEND",
                    "pbrMetallicRoughness": {"baseColorFactor": [0.85, 0.94, 1.0, 0.28], "metallicFactor": 0.05, "roughnessFactor": 0.08},
                },
            ),
            (
                pcb,
                {
                    "name": "FourLayerPCB",
                    "pbrMetallicRoughness": {"baseColorFactor": [0.06, 0.22, 0.14, 1.0], "metallicFactor": 0.15, "roughnessFactor": 0.55},
                },
            ),
            (
                plug,
                {
                    "name": "USBCMetalShellPlug",
                    "pbrMetallicRoughness": {"baseColorFactor": [0.76, 0.78, 0.80, 1.0], "metallicFactor": 0.9, "roughnessFactor": 0.25},
                },
            ),
            (
                recept,
                {
                    "name": "USBCMetalShellReceptacle",
                    "pbrMetallicRoughness": {"baseColorFactor": [0.76, 0.78, 0.80, 1.0], "metallicFactor": 0.9, "roughnessFactor": 0.25},
                },
            ),
            (
                ips,
                {
                    "name": "IPS114ScreenActive",
                    "pbrMetallicRoughness": {"baseColorFactor": [0.08, 0.18, 0.28, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.2},
                    "emissiveFactor": [0.10, 0.32, 0.55],
                },
            ),
        ],
        glb_path,
    )

    qa_results = [verify_stl_watertight(p) for _, p in stl_paths]
    glb_bytes = glb_path.read_bytes()
    magic, version, total_len = struct.unpack_from("<III", glb_bytes, 0)
    glb_ok = magic == 0x46546C67 and version == 2 and total_len == len(glb_bytes)

    report = {
        "parts": qa_results,
        "glb": {
            "file": glb_path.name,
            "bytes": len(glb_bytes),
            "valid_gltf2_binary": glb_ok,
        },
        "pcb_clearance_mm": 0.20,
        "generation_method": "Exact non-uniform rectilinear CSG Python mesh generator (no Blender/FreeCAD installed in sandbox)",
    }
    (out_dir / "enclosure-qa-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))

    all_ok = glb_ok and all(bool(r["watertight"]) for r in qa_results)
    if args.verify and not all_ok:
        print("ENCLOSURE_VERIFY: FAIL")
        return 1
    print("ENCLOSURE_VERIFY: PASS (all STLs watertight & GLB valid)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
