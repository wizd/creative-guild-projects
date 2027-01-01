#!/usr/bin/env python3
"""Parametric 3D keyring snap-fit enclosure generator for FindTag BLE (STL + PBR GLB).

Generates watertight closed manifold meshes (pure Python 3 stdlib, deterministic):
  - hardware/enclosure/findtag-top-shell.stl
  - hardware/enclosure/findtag-bottom-shell.stl
  - hardware/enclosure/findtag-assembled.stl
  - hardware/enclosure/findtag-enclosure.glb (glTF 2.0 binary with PBR materials)
  - hardware/enclosure/mesh-qa-report.json (topology, watertightness & dimensional QA)

License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import json
import math
import struct
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "enclosure"

Vec3 = tuple[float, float, float]
Tri = tuple[int, int, int]


class Mesh:
    """Indexed triangle mesh with strict outward winding and topology checks."""

    def __init__(self, name: str, material_index: int = 0) -> None:
        self.name = name
        self.material_index = material_index
        self.verts: list[Vec3] = []
        self.tris: list[Tri] = []

    def add_vert(self, x: float, y: float, z: float) -> int:
        idx = len(self.verts)
        self.verts.append((float(x), float(y), float(z)))
        return idx

    def add_tri(self, a: int, b: int, c: int) -> None:
        if a != b and b != c and c != a:
            self.tris.append((a, b, c))

    def signed_volume(self) -> float:
        vol6 = 0.0
        for a, b, c in self.tris:
            ax, ay, az = self.verts[a]
            bx, by, bz = self.verts[b]
            cx, cy, cz = self.verts[c]
            vol6 += ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx)
        return vol6 / 6.0

    def ensure_outward(self) -> None:
        if self.signed_volume() < 0.0:
            self.tris = [(a, c, b) for a, b, c in self.tris]

    def merge(self, other: Mesh) -> None:
        off = len(self.verts)
        self.verts.extend(other.verts)
        self.tris.extend((a + off, b + off, c + off) for a, b, c in other.tris)

    def translate(self, dx: float, dy: float, dz: float) -> Mesh:
        self.verts = [(x + dx, y + dy, z + dz) for x, y, z in self.verts]
        return self

    def qa_metrics(self) -> dict:
        directed = Counter()
        undirected = Counter()
        degenerate = 0
        for a, b, c in self.tris:
            ax, ay, az = self.verts[a]
            bx, by, bz = self.verts[b]
            cx, cy, cz = self.verts[c]
            ux, uy, uz = bx - ax, by - ay, bz - az
            vx, vy, vz = cx - ax, cy - ay, cz - az
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            if (nx * nx + ny * ny + nz * nz) < 1e-14:
                degenerate += 1
            for u, v in ((a, b), (b, c), (c, a)):
                directed[(u, v)] += 1
                undirected[(min(u, v), max(u, v))] += 1

        boundary = sum(1 for cnt in undirected.values() if cnt == 1)
        non_manifold = sum(1 for cnt in undirected.values() if cnt > 2)
        orientation_mismatch = sum(
            1 for (u, v), cnt in directed.items() if cnt != 1 or directed[(v, u)] != 1
        )
        xs = [v[0] for v in self.verts]
        ys = [v[1] for v in self.verts]
        zs = [v[2] for v in self.verts]
        return {
            "name": self.name,
            "vertices": len(self.verts),
            "triangles": len(self.tris),
            "boundary_edges": boundary,
            "non_manifold_edges": non_manifold,
            "orientation_mismatches": orientation_mismatch,
            "degenerate_triangles": degenerate,
            "watertight": boundary == 0 and non_manifold == 0 and orientation_mismatch == 0,
            "volume_cm3": round(self.signed_volume() / 1000.0, 4),
            "bbox_mm": {
                "size_x": round(max(xs) - min(xs), 3),
                "size_y": round(max(ys) - min(ys), 3),
                "size_z": round(max(zs) - min(zs), 3),
                "min": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
                "max": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
            },
        }


def make_revolved_solid(
    name: str,
    profile_rz: list[tuple[float, float]],
    segments: int = 72,
    material_index: int = 0,
) -> Mesh:
    """Create a watertight solid of revolution from a closed (r, z) profile.

    Points with r == 0 are welded into single axis pole vertices; all other points form rings.
    Profile must start and end at r == 0 (axis poles) or form a closed non-zero torus loop.
    """
    m = Mesh(name, material_index=material_index)
    is_closed_torus = all(r > 1e-6 for r, _ in profile_rz)

    if is_closed_torus:
        rings: list[list[int]] = []
        for r, z in profile_rz:
            ring = []
            for s in range(segments):
                ang = 2.0 * math.pi * s / segments
                ring.append(m.add_vert(r * math.cos(ang), r * math.sin(ang), z))
            rings.append(ring)
        n_prof = len(rings)
        for i in range(n_prof):
            r0 = rings[i]
            r1 = rings[(i + 1) % n_prof]
            for s in range(segments):
                sn = (s + 1) % segments
                m.add_tri(r0[s], r0[sn], r1[sn])
                m.add_tri(r0[s], r1[sn], r1[s])
    else:
        # Profile starts at bottom/inner pole (r=0) and ends at top/outer pole (r=0)
        assert profile_rz[0][0] == 0.0 and profile_rz[-1][0] == 0.0
        pole_start = m.add_vert(0.0, 0.0, profile_rz[0][1])
        rings = []
        for r, z in profile_rz[1:-1]:
            ring = []
            for s in range(segments):
                ang = 2.0 * math.pi * s / segments
                ring.append(m.add_vert(r * math.cos(ang), r * math.sin(ang), z))
            rings.append(ring)
        pole_end = m.add_vert(0.0, 0.0, profile_rz[-1][1])

        # Start cap fan
        first_ring = rings[0]
        for s in range(segments):
            sn = (s + 1) % segments
            m.add_tri(pole_start, first_ring[sn], first_ring[s])

        # Intermediate quad strips
        for i in range(len(rings) - 1):
            r0 = rings[i]
            r1 = rings[i + 1]
            for s in range(segments):
                sn = (s + 1) % segments
                m.add_tri(r0[s], r0[sn], r1[sn])
                m.add_tri(r0[s], r1[sn], r1[s])

        # End cap fan
        last_ring = rings[-1]
        for s in range(segments):
            sn = (s + 1) % segments
            m.add_tri(last_ring[s], last_ring[sn], pole_end)

    m.ensure_outward()
    return m


def make_box(
    name: str,
    cx: float,
    cy: float,
    cz: float,
    sx: float,
    sy: float,
    sz: float,
    material_index: int = 0,
) -> Mesh:
    m = Mesh(name, material_index=material_index)
    hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
    pts = [
        (cx - hx, cy - hy, cz - hz),
        (cx + hx, cy - hy, cz - hz),
        (cx + hx, cy + hy, cz - hz),
        (cx - hx, cy + hy, cz - hz),
        (cx - hx, cy - hy, cz + hz),
        (cx + hx, cy - hy, cz + hz),
        (cx + hx, cy + hy, cz + hz),
        (cx - hx, cy + hy, cz + hz),
    ]
    for p in pts:
        m.add_vert(*p)
    faces = [
        (0, 2, 1), (0, 3, 2),  # -Z
        (4, 5, 6), (4, 6, 7),  # +Z
        (0, 1, 5), (0, 5, 4),  # -Y
        (2, 3, 7), (2, 7, 6),  # +Y
        (0, 4, 7), (0, 7, 3),  # -X
        (1, 2, 6), (1, 6, 5),  # +X
    ]
    for a, b, c in faces:
        m.add_tri(a, b, c)
    m.ensure_outward()
    return m


def make_cylinder(
    name: str,
    cx: float,
    cy: float,
    z0: float,
    z1: float,
    radius: float,
    segments: int = 24,
    material_index: int = 0,
) -> Mesh:
    m = make_revolved_solid(
        name,
        [(0.0, z0), (radius, z0), (radius, z1), (0.0, z1)],
        segments=segments,
        material_index=material_index,
    )
    return m.translate(cx, cy, 0.0)


def build_top_shell() -> tuple[Mesh, Mesh, Mesh]:
    """Top pebble dome shell + integral keyring eyelet torus + tactile center button cap."""
    # Pebble top shell profile: outer R=19.3mm (Ø38.6mm), inner cavity R=17.2mm (Ø34.4mm for Ø34.0mm PCB)
    # Wall thickness: radial 2.1mm, top crown 1.4mm (z=2.4..3.8mm)
    top_profile = [
        (0.0, 2.40),     # inner ceiling center
        (16.60, 2.40),   # inner ceiling flat
        (17.20, 2.00),   # inner chamfer
        (17.20, 0.00),   # inner snap skirt
        (17.95, 0.00),   # mating step inner
        (17.95, -0.55),  # interlocking lip down into bottom shell
        (18.55, -0.55),  # lip bottom
        (18.55, 0.00),   # outer parting line
        (19.30, 0.00),   # outer wall start
        (19.30, 1.35),   # outer side wall
        (18.85, 2.35),   # smooth pebble shoulder 1
        (17.65, 3.15),   # smooth pebble shoulder 2
        (15.20, 3.60),   # crown blend
        (10.00, 3.76),   # gentle dome
        (0.0, 3.80),     # top pole
    ]
    top_body = make_revolved_solid("FindTag_TopShell", top_profile, segments=72, material_index=0)

    # Integral keyring lanyard eyelet loop positioned at +Y (Ø4.8mm inner hole, Ø9.6mm outer boss)
    eyelet_profile = [
        (2.40, -1.60),   # inner hole lower edge (Ø4.8mm)
        (4.20, -1.60),   # outer bottom chamfer
        (4.80, -0.90),   # outer rim lower
        (4.80, 0.90),    # outer rim upper
        (4.20, 1.60),    # outer top chamfer
        (2.40, 1.60),    # inner hole upper edge
    ]
    eyelet = make_revolved_solid("FindTag_KeyringEyelet", eyelet_profile, segments=48, material_index=3)
    eyelet.translate(0.0, 21.4, 0.0)

    # Bridge collar connecting disc outer wall (y=18.5) to eyelet (y=21.4)
    collar = make_box("FindTag_EyeletBridge", 0.0, 18.6, 0.0, 7.6, 3.4, 3.0, material_index=0)
    top_body.merge(collar)

    # 4 internal snap-fit cantilever clips around inner cavity (90 deg spacing, offset 45 deg)
    for deg in (45, 135, 225, 315):
        rad = math.radians(deg)
        r_clip = 16.85
        clip = make_box(
            f"SnapClip_{deg}",
            r_clip * math.cos(rad),
            r_clip * math.sin(rad),
            -0.45,
            1.1,
            1.1,
            1.6,
            material_index=0,
        )
        top_body.merge(clip)

    # Tactile center button cap (distinct signal-orange PBR material sitting proud of z=3.80 crown)
    btn_profile = [
        (0.0, 3.74),
        (5.50, 3.74),
        (5.50, 4.10),
        (5.15, 4.30),
        (0.0, 4.36),
    ]
    button_cap = make_revolved_solid("FindTag_ButtonCap", btn_profile, segments=48, material_index=2)

    # 6 micro acoustic grille bezel bosses around piezo zone (right-lower quadrant on top face)
    for idx in range(6):
        ang = math.radians(idx * 60.0)
        bx = 7.8 + 2.4 * math.cos(ang)
        by = -5.8 + 2.4 * math.sin(ang)
        port_ring = make_cylinder(f"AcousticPort_{idx}", bx, by, 3.50, 3.84, 0.48, segments=16, material_index=1)
        top_body.merge(port_ring)

    return top_body, eyelet, button_cap


def build_bottom_shell() -> tuple[Mesh, Mesh]:
    """Bottom pebble shell with PCB seating shelf, CR2032 pocket, and 2 locating pins."""
    bot_profile = [
        (0.0, -3.80),    # bottom outer pole
        (10.00, -3.76),  # gentle lower dome
        (15.20, -3.60),  # lower blend
        (17.65, -3.15),  # lower shoulder 2
        (18.85, -2.35),  # lower shoulder 1
        (19.30, -1.35),  # lower side wall
        (19.30, 0.00),   # parting line outer
        (18.60, 0.00),   # recess for top interlocking lip
        (18.60, -0.60),  # recess floor
        (17.85, -0.60),  # recess inner step
        (17.85, 0.00),   # inner wall rim
        (17.20, 0.00),   # PCB clearance bore (Ø34.4mm)
        (17.20, -1.40),  # PCB seating shelf edge
        (15.60, -1.40),  # PCB ledge
        (15.60, -2.40),  # CR2032 cavity wall (Ø31.2mm)
        (0.0, -2.40),    # inner floor center (1.4mm bottom wall)
    ]
    bot_body = make_revolved_solid("FindTag_BottomShell", bot_profile, segments=72, material_index=1)

    # 2 PCB locating pins mating with Ø1.6mm NPTH holes at x = +/- 14.6mm
    for side_name, px in (("L", -14.6), ("R", 14.6)):
        pin = make_cylinder(f"LocatingPin_{side_name}", px, 0.0, -2.40, -0.20, 0.72, segments=20, material_index=1)
        bot_body.merge(pin)

    # Internal Ø34.0mm × 1.0mm PCB reference disc (emerald solder mask for GLB assembly)
    pcb_disc = make_cylinder("FindTag_PCB_34mm", 0.0, 0.0, -1.10, -0.10, 17.0, segments=64, material_index=4)
    return bot_body, pcb_disc


def write_binary_stl(path: Path, meshes: list[Mesh]) -> None:
    total_tris = sum(len(m.tris) for m in meshes)
    header = b"FindTag BLE Open-Source Enclosure (MIT, Creative Guild #65)".ljust(80, b"\x00")[:80]
    buf = bytearray(header)
    buf += struct.pack("<I", total_tris)
    for m in meshes:
        for a, b, c in m.tris:
            ax, ay, az = m.verts[a]
            bx, by, bz = m.verts[b]
            cx, cy, cz = m.verts[c]
            ux, uy, uz = bx - ax, by - ay, bz - az
            vx, vy, vz = cx - ax, cy - ay, cz - az
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            nlen = math.hypot(nx, ny, nz) or 1.0
            nx, ny, nz = nx / nlen, ny / nlen, nz / nlen
            buf += struct.pack("<12fH", nx, ny, nz, ax, ay, az, bx, by, bz, cx, cy, cz, 0)
    path.write_bytes(bytes(buf))


def compute_smooth_normals(mesh: Mesh) -> list[Vec3]:
    accum = [[0.0, 0.0, 0.0] for _ in mesh.verts]
    for a, b, c in mesh.tris:
        ax, ay, az = mesh.verts[a]
        bx, by, bz = mesh.verts[b]
        cx, cy, cz = mesh.verts[c]
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        for idx in (a, b, c):
            accum[idx][0] += nx
            accum[idx][1] += ny
            accum[idx][2] += nz
    out: list[Vec3] = []
    for nx, ny, nz in accum:
        nlen = math.hypot(nx, ny, nz) or 1.0
        out.append((nx / nlen, ny / nlen, nz / nlen))
    return out


def write_glb(path: Path, meshes: list[Mesh]) -> dict:
    """Export standards-compliant glTF 2.0 binary (.glb) in meters with PBR materials."""
    # Convert mm -> meters and orient Y-up (glTF convention: X=X, Y=Z_cad, Z=-Y_cad)
    scale = 0.001

    materials = [
        {
            "name": "PebbleMatteWhite",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.95, 0.96, 0.98, 1.0],
                "metallicFactor": 0.02,
                "roughnessFactor": 0.36,
            },
        },
        {
            "name": "SlateNavyBottom",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.11, 0.16, 0.25, 1.0],
                "metallicFactor": 0.08,
                "roughnessFactor": 0.45,
            },
        },
        {
            "name": "SignalOrangeButton",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.98, 0.42, 0.15, 1.0],
                "metallicFactor": 0.15,
                "roughnessFactor": 0.28,
            },
        },
        {
            "name": "BrushedAluminumEyelet",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.78, 0.82, 0.87, 1.0],
                "metallicFactor": 0.88,
                "roughnessFactor": 0.24,
            },
        },
        {
            "name": "EmeraldFR4PCB",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.06, 0.35, 0.24, 1.0],
                "metallicFactor": 0.15,
                "roughnessFactor": 0.40,
            },
        },
    ]

    bin_blob = bytearray()
    buffer_views = []
    accessors = []
    gltf_meshes = []
    nodes = []

    def append_chunk(raw: bytes, target: int) -> int:
        while len(bin_blob) % 4 != 0:
            bin_blob.append(0)
        offset = len(bin_blob)
        bin_blob.extend(raw)
        bv_idx = len(buffer_views)
        buffer_views.append(
            {"buffer": 0, "byteOffset": offset, "byteLength": len(raw), "target": target}
        )
        return bv_idx

    for m in meshes:
        # Transform CAD (mm, Z-up) -> glTF (m, Y-up)
        pos_list = [(x * scale, z * scale, -y * scale) for x, y, z in m.verts]
        raw_norms = compute_smooth_normals(m)
        norm_list = [(nx, nz, -ny) for nx, ny, nz in raw_norms]

        pos_bytes = bytearray()
        norm_bytes = bytearray()
        min_p = [float("inf")] * 3
        max_p = [float("-inf")] * 3
        for p, n in zip(pos_list, norm_list):
            pos_bytes += struct.pack("<3f", *p)
            norm_bytes += struct.pack("<3f", *n)
            for k in range(3):
                min_p[k] = min(min_p[k], p[k])
                max_p[k] = max(max_p[k], p[k])

        idx_bytes = bytearray()
        for a, b, c in m.tris:
            idx_bytes += struct.pack("<3I", a, b, c)

        bv_pos = append_chunk(bytes(pos_bytes), 34962)
        bv_norm = append_chunk(bytes(norm_bytes), 34962)
        bv_idx = append_chunk(bytes(idx_bytes), 34963)

        acc_pos = len(accessors)
        accessors.append(
            {
                "bufferView": bv_pos,
                "componentType": 5126,
                "count": len(pos_list),
                "type": "VEC3",
                "min": [round(v, 6) for v in min_p],
                "max": [round(v, 6) for v in max_p],
            }
        )
        acc_norm = len(accessors)
        accessors.append(
            {
                "bufferView": bv_norm,
                "componentType": 5126,
                "count": len(norm_list),
                "type": "VEC3",
            }
        )
        acc_idx = len(accessors)
        accessors.append(
            {
                "bufferView": bv_idx,
                "componentType": 5125,
                "count": len(m.tris) * 3,
                "type": "SCALAR",
            }
        )

        mesh_idx = len(gltf_meshes)
        gltf_meshes.append(
            {
                "name": m.name,
                "primitives": [
                    {
                        "attributes": {"POSITION": acc_pos, "NORMAL": acc_norm},
                        "indices": acc_idx,
                        "material": m.material_index,
                    }
                ],
            }
        )
        nodes.append({"name": m.name, "mesh": mesh_idx})

    while len(bin_blob) % 4 != 0:
        bin_blob.append(0)

    gltf_doc = {
        "asset": {
            "version": "2.0",
            "generator": "FindTag BLE Parametric Enclosure Generator (MIT)",
        },
        "scene": 0,
        "scenes": [{"name": "FindTagBLE_Assembly", "nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": gltf_meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_blob)}],
    }

    json_bytes = json.dumps(gltf_doc, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    glb = bytearray()
    glb += struct.pack("<3I", 0x46546C67, 2, total_len)  # 'glTF', version 2
    glb += struct.pack("<2I", len(json_bytes), 0x4E4F534A)  # JSON chunk
    glb += json_bytes
    glb += struct.pack("<2I", len(bin_blob), 0x004E4942)  # BIN chunk
    glb += bin_blob
    path.write_bytes(bytes(glb))
    return {"bytes": len(glb), "nodes": len(nodes), "materials": len(materials)}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    top_body, eyelet, button_cap = build_top_shell()
    bot_body, pcb_disc = build_bottom_shell()

    top_stl_meshes = [top_body, eyelet, button_cap]
    bot_stl_meshes = [bot_body]
    all_meshes = [top_body, bot_body, button_cap, eyelet, pcb_disc]

    write_binary_stl(OUT_DIR / "findtag-top-shell.stl", top_stl_meshes)
    write_binary_stl(OUT_DIR / "findtag-bottom-shell.stl", bot_stl_meshes)
    write_binary_stl(OUT_DIR / "findtag-assembled.stl", [top_body, bot_body, button_cap, eyelet])
    glb_info = write_glb(OUT_DIR / "findtag-enclosure.glb", all_meshes)

    qa_parts = [m.qa_metrics() for m in all_meshes]
    all_watertight = all(p["watertight"] and p["degenerate_triangles"] == 0 for p in qa_parts)

    report = {
        "ok": all_watertight,
        "overall_dimensions_mm": {
            "disc_diameter": 38.6,
            "length_with_keyring_eyelet": 45.5,
            "thickness": 7.6,
            "pcb_cavity_diameter": 34.4,
            "pcb_target_diameter": 34.0,
            "keyring_hole_diameter": 4.8,
            "wall_thickness_nominal": 1.4,
        },
        "glb": glb_info,
        "parts": qa_parts,
    }
    (OUT_DIR / "mesh-qa-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not all_watertight:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
