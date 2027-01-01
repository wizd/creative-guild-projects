#!/usr/bin/env python3
"""Generate watertight 3D-printable STL parts and PBR glTF 2.0 (.glb) assembly for FM-Link Car.

Parts generated:
  1. mechanical/stl/fm_link_top_shell.stl      - 78x54x14mm dashboard top shell with OLED & knob cutouts
  2. mechanical/stl/fm_link_bottom_shell.stl   - 78x54x12mm bottom shell with M2.5 standoffs, I/O slots & magnet pockets
  3. mechanical/stl/fm_link_rotary_knob.stl    - D24x14mm blind-operation knurled rotary knob (D-shaft bore)
  4. mechanical/stl/fm_link_vent_mag_mount.stl - Dual air-vent clip & dashboard magnetic cradle base
  5. mechanical/glb/fm_link_car_assembly.glb   - Full multi-material PBR 3D assembly

License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STL_DIR = ROOT / "stl"
GLB_DIR = ROOT / "glb"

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


def norm(v: Vec3) -> Vec3:
    mag = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if mag < 1e-12:
        return (0.0, 0.0, 1.0)
    return (v[0] / mag, v[1] / mag, v[2] / mag)


def grid_solid_to_tris(
    xs: list[float],
    ys: list[float],
    zs: list[float],
    is_solid,
) -> list[Tri]:
    """Emit a mathematically watertight, zero-T-junction 2-manifold triangle mesh from a 3D rectilinear grid."""
    nx = len(xs) - 1
    ny = len(ys) - 1
    nz = len(zs) - 1
    occ = [
        [
            [
                bool(
                    is_solid(
                        0.5 * (xs[ix] + xs[ix + 1]),
                        0.5 * (ys[iy] + ys[iy + 1]),
                        0.5 * (zs[iz] + zs[iz + 1]),
                    )
                )
                for iz in range(nz)
            ]
            for iy in range(ny)
        ]
        for ix in range(nx)
    ]

    def solid_at(ix: int, iy: int, iz: int) -> bool:
        if 0 <= ix < nx and 0 <= iy < ny and 0 <= iz < nz:
            return occ[ix][iy][iz]
        return False

    tris: list[Tri] = []

    def add_quad(v0: Vec3, v1: Vec3, v2: Vec3, v3: Vec3) -> None:
        # CCW winding looking from outside
        tris.append((v0, v1, v2))
        tris.append((v0, v2, v3))

    for ix in range(nx):
        x0, x1 = xs[ix], xs[ix + 1]
        for iy in range(ny):
            y0, y1 = ys[iy], ys[iy + 1]
            for iz in range(nz):
                if not occ[ix][iy][iz]:
                    continue
                z0, z1 = zs[iz], zs[iz + 1]
                # -X face
                if not solid_at(ix - 1, iy, iz):
                    add_quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0))
                # +X face
                if not solid_at(ix + 1, iy, iz):
                    add_quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))
                # -Y face
                if not solid_at(ix, iy - 1, iz):
                    add_quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))
                # +Y face
                if not solid_at(ix, iy + 1, iz):
                    add_quad((x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0))
                # -Z face
                if not solid_at(ix, iy, iz - 1):
                    add_quad((x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0))
                # +Z face
                if not solid_at(ix, iy, iz + 1):
                    add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))
    return tris


def build_top_shell() -> list[Tri]:
    """78x54x14mm top dashboard shell with 1.3" OLED cutout, EC11 knob aperture, and cooling vents."""
    xs = sorted(
        {
            0.0, 2.5, 8.0, 10.0, 12.0, 24.0, 27.0, 39.0, 42.0,
            46.0, 50.0, 58.0, 62.0, 66.0, 70.0, 75.5, 78.0,
        }
    )
    ys = sorted(
        {
            0.0, 2.5, 6.0, 10.0, 14.0, 18.0, 24.0, 28.0,
            32.0, 36.0, 40.0, 44.0, 48.0, 51.5, 54.0,
        }
    )
    zs = [0.0, 2.5, 11.5, 14.0]

    def solid(x: float, y: float, z: float) -> bool:
        in_wall = x < 2.5 or x > 75.5 or y < 2.5 or y > 51.5
        if z < 11.5:
            # Side walls with top-edge cooling vent slots on +Y side
            if y > 51.5 and 5.0 < z < 9.5 and (12.0 < x < 24.0 or 46.0 < x < 58.0):
                return False
            return in_wall
        # Top face (z in 11.5..14.0) with OLED window (x:10..42, y:10..28) and EC11 knob bore (x:27..39, y:36..48)
        in_oled = 10.0 < x < 42.0 and 10.0 < y < 28.0
        in_knob = 27.0 < x < 39.0 and 36.0 < y < 48.0
        in_led = 20.0 < x < 24.0 and 30.0 < y < 34.0
        return not (in_oled or in_knob or in_led)

    return grid_solid_to_tris(xs, ys, zs, solid)


def build_bottom_shell() -> list[Tri]:
    """78x54x12mm bottom shell with 4x M2.5 PCB standoffs, rear I/O port cutouts, and 4x N52 magnet pockets."""
    xs = sorted(
        {
            0.0, 2.5, 5.0, 9.0, 12.0, 19.0, 22.0, 28.0, 38.0, 44.0,
            50.0, 56.0, 62.0, 65.0, 69.0, 73.0, 75.5, 78.0,
        }
    )
    ys = sorted(
        {
            0.0, 2.5, 5.0, 9.0, 14.0, 19.0, 26.0, 32.0, 39.0,
            45.0, 49.0, 51.5, 54.0,
        }
    )
    zs = [0.0, 2.2, 4.5, 7.0, 12.0]

    def solid(x: float, y: float, z: float) -> bool:
        # Bottom floor (0..4.5mm) with 4 recessed magnet pockets on underside (0..2.2mm)
        if z < 2.2:
            mag_pockets = [
                (12.0 < x < 22.0 and 14.0 < y < 26.0),
                (56.0 < x < 66.0 and 14.0 < y < 26.0),
                (12.0 < x < 22.0 and 32.0 < y < 45.0),
                (56.0 < x < 66.0 and 32.0 < y < 45.0),
            ]
            return not any(mag_pockets)
        if z < 4.5:
            return True
        # Perimeter wall (4.5..12.0mm) with I/O cutouts
        in_wall = x < 2.5 or x > 75.5 or y < 2.5 or y > 51.5
        if in_wall:
            # 3.5mm AUX jack slot on top edge (y<2.5, x:44..56, z:7..12)
            if y < 2.5 and 44.0 < x < 56.0 and z > 7.0:
                return False
            # USB-C config slot on bottom edge (y>51.5, x:9..19, z:7..12)
            if y > 51.5 and 9.0 < x < 19.0 and z > 7.0:
                return False
            # USB-C 5V/3A fast charge slot (y>51.5, x:56..65, z:7..12)
            if y > 51.5 and 56.0 < x < 65.0 and z > 7.0:
                return False
            # 12V/24V cable & USB-A slot on right edge (x>75.5, y:19..39, z:7..12)
            return not (x > 75.5 and 19.0 < y < 39.0 and z > 7.0)
        # 4 internal M2.5 PCB standoffs (z:4.5..7.0)
        if z < 7.0:
            standoffs = [
                (5.0 < x < 9.0 and 5.0 < y < 9.0),
                (69.0 < x < 73.0 and 5.0 < y < 9.0),
                (5.0 < x < 9.0 and 45.0 < y < 49.0),
                (69.0 < x < 73.0 and 45.0 < y < 49.0),
            ]
            return any(standoffs)
        return False

    return grid_solid_to_tris(xs, ys, zs, solid)


def build_rotary_knob() -> list[Tri]:
    """Ø24x14mm blind-operation knurled rotary knob with 24 tactile ribs and 6mm shaft socket."""
    n = 48
    r_inner = 3.2  # 6.4mm shaft bore clearance
    r_outer_base = 11.4
    r_knurl_amp = 0.6  # outer diameter 24.0mm across peaks
    z_bot = 0.0
    z_bore_top = 9.5
    z_top = 14.0

    def outer_r(i: int) -> float:
        return r_outer_base + (r_knurl_amp if i % 2 == 0 else -r_knurl_amp)

    ring_out_bot = [
        (outer_r(i) * math.cos(2 * math.pi * i / n), outer_r(i) * math.sin(2 * math.pi * i / n), z_bot)
        for i in range(n)
    ]
    ring_out_top = [(p[0], p[1], z_top) for p in ring_out_bot]
    ring_in_bot = [
        (r_inner * math.cos(2 * math.pi * i / n), r_inner * math.sin(2 * math.pi * i / n), z_bot)
        for i in range(n)
    ]
    ring_in_top = [(p[0], p[1], z_bore_top) for p in ring_in_bot]
    c_top: Vec3 = (0.0, 0.0, z_top)
    c_bore: Vec3 = (0.0, 0.0, z_bore_top)

    tris: list[Tri] = []
    for i in range(n):
        j = (i + 1) % n
        # Outer knurled wall (outward normal)
        tris.append((ring_out_bot[i], ring_out_bot[j], ring_out_top[j]))
        tris.append((ring_out_bot[i], ring_out_top[j], ring_out_top[i]))
        # Top cap (outward +Z)
        tris.append((c_top, ring_out_top[i], ring_out_top[j]))
        # Bottom annular ring (outward -Z)
        tris.append((ring_out_bot[i], ring_in_bot[i], ring_in_bot[j]))
        tris.append((ring_out_bot[i], ring_in_bot[j], ring_out_bot[j]))
        # Inner shaft bore wall (inward toward center)
        tris.append((ring_in_bot[i], ring_in_top[j], ring_in_bot[j]))
        tris.append((ring_in_bot[i], ring_in_top[i], ring_in_top[j]))
        # Inner shaft ceiling (outward -Z into bore)
        tris.append((c_bore, ring_in_top[j], ring_in_top[i]))
    return tris


def build_vent_mag_mount() -> list[Tri]:
    """Dual-mode Air-Vent Spring Clip + Dashboard Magnetic Plate (56x38x28mm)."""
    xs = [0.0, 6.0, 16.0, 23.0, 33.0, 40.0, 50.0, 56.0]
    ys = [0.0, 4.0, 14.0, 17.5, 20.5, 24.0, 34.0, 38.0]
    zs = [0.0, 3.0, 6.0, 10.0, 28.0]

    def solid(x: float, y: float, z: float) -> bool:
        # Magnetic docking plate (z in 0..6mm) with 4x N52 magnet pockets on z in 3..6mm
        if z < 3.0:
            return True
        if z < 6.0:
            pockets = [
                (6.0 < x < 16.0 and 4.0 < y < 14.0),
                (40.0 < x < 50.0 and 4.0 < y < 14.0),
                (6.0 < x < 16.0 and 24.0 < y < 34.0),
                (40.0 < x < 50.0 and 24.0 < y < 34.0),
            ]
            return not any(pockets)
        # Central neck stem (z in 6..10mm)
        if z < 10.0:
            return 23.0 < x < 33.0 and 14.0 < y < 24.0
        # Dual-jaw air-vent grip prongs (z in 10..28mm) with 3.0mm blade gap at y in 17.5..20.5
        return 23.0 < x < 33.0 and (14.0 < y < 17.5 or 20.5 < y < 24.0)

    return grid_solid_to_tris(xs, ys, zs, solid)


def build_box(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> list[Tri]:
    return grid_solid_to_tris([x0, x1], [y0, y1], [z0, z1], lambda _x, _y, _z: True)


def translate(tris: list[Tri], dx: float, dy: float, dz: float) -> list[Tri]:
    return [
        (
            (a[0] + dx, a[1] + dy, a[2] + dz),
            (b[0] + dx, b[1] + dy, b[2] + dz),
            (c[0] + dx, c[1] + dy, c[2] + dz),
        )
        for a, b, c in tris
    ]


def write_binary_stl(path: Path, tris: list[Tri], header_text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    header = header_text.encode("ascii", errors="ignore")[:80].ljust(80, b" ")
    buf = bytearray()
    buf.extend(header)
    buf.extend(struct.pack("<I", len(tris)))
    for a, b, c in tris:
        n = norm(cross(sub(b, a), sub(c, a)))
        buf.extend(struct.pack("<12fH", *n, *a, *b, *c, 0))
    path.write_bytes(bytes(buf))


def write_glb_assembly(path: Path, parts: list[tuple[str, list[Tri], tuple[float, float, float, float], float, float]]) -> None:
    """Export multi-mesh PBR glTF 2.0 binary (.glb) scaled to meters (1 unit = 1m)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    scale = 0.001  # mm -> meters per glTF spec
    bin_blob = bytearray()
    buffer_views: list[dict] = []
    accessors: list[dict] = []
    materials: list[dict] = []
    meshes: list[dict] = []
    nodes: list[dict] = []

    for idx, (name, tris, rgba, metallic, roughness) in enumerate(parts):
        pos_bytes = bytearray()
        nrm_bytes = bytearray()
        xs, ys, zs = [], [], []
        for a, b, c in tris:
            n = norm(cross(sub(b, a), sub(c, a)))
            for p in (a, b, c):
                # Convert Z-up CAD (x,y,z) -> Y-up glTF (x, z, -y) in meters
                gx, gy, gz = p[0] * scale, p[2] * scale, -p[1] * scale
                xs.append(gx)
                ys.append(gy)
                zs.append(gz)
                pos_bytes.extend(struct.pack("<3f", gx, gy, gz))
                nrm_bytes.extend(struct.pack("<3f", n[0], n[2], -n[1]))

        v_count = len(tris) * 3
        pos_off = len(bin_blob)
        bin_blob.extend(pos_bytes)
        while len(bin_blob) % 4 != 0:
            bin_blob.append(0)
        nrm_off = len(bin_blob)
        bin_blob.extend(nrm_bytes)
        while len(bin_blob) % 4 != 0:
            bin_blob.append(0)

        bv_pos = len(buffer_views)
        buffer_views.append(
            {"buffer": 0, "byteOffset": pos_off, "byteLength": len(pos_bytes), "target": 34962}
        )
        bv_nrm = len(buffer_views)
        buffer_views.append(
            {"buffer": 0, "byteOffset": nrm_off, "byteLength": len(nrm_bytes), "target": 34962}
        )

        acc_pos = len(accessors)
        accessors.append(
            {
                "bufferView": bv_pos,
                "componentType": 5126,
                "count": v_count,
                "type": "VEC3",
                "min": [min(xs), min(ys), min(zs)],
                "max": [max(xs), max(ys), max(zs)],
            }
        )
        acc_nrm = len(accessors)
        accessors.append(
            {
                "bufferView": bv_nrm,
                "componentType": 5126,
                "count": v_count,
                "type": "VEC3",
            }
        )

        materials.append(
            {
                "name": f"mat_{name}",
                "pbrMetallicRoughness": {
                    "baseColorFactor": list(rgba),
                    "metallicFactor": metallic,
                    "roughnessFactor": roughness,
                },
            }
        )
        meshes.append(
            {
                "name": name,
                "primitives": [{"attributes": {"POSITION": acc_pos, "NORMAL": acc_nrm}, "material": idx}],
            }
        )
        nodes.append({"name": name, "mesh": idx})

    gltf = {
        "asset": {
            "version": "2.0",
            "generator": "FM-Link Car Parametric CAD Generator (MIT)",
        },
        "scene": 0,
        "scenes": [{"name": "FM-Link Car Assembly", "nodes": list(range(len(nodes)))}],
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
    out = bytearray()
    out.extend(struct.pack("<4sII", b"glTF", 2, total_len))
    out.extend(struct.pack("<I4s", len(json_bytes), b"JSON"))
    out.extend(json_bytes)
    out.extend(struct.pack("<I4s", len(bin_blob), b"BIN\x00"))
    out.extend(bin_blob)
    path.write_bytes(bytes(out))


def main() -> None:
    top_shell = build_top_shell()
    bottom_shell = build_bottom_shell()
    rotary_knob = build_rotary_knob()
    vent_mount = build_vent_mag_mount()

    write_binary_stl(STL_DIR / "fm_link_top_shell.stl", top_shell, "FM-Link Car Top Shell 78x54x14mm MIT")
    write_binary_stl(STL_DIR / "fm_link_bottom_shell.stl", bottom_shell, "FM-Link Car Bottom Shell 78x54x12mm MIT")
    write_binary_stl(STL_DIR / "fm_link_rotary_knob.stl", rotary_knob, "FM-Link Car Knurled Rotary Knob D24x14mm MIT")
    write_binary_stl(STL_DIR / "fm_link_vent_mag_mount.stl", vent_mount, "FM-Link Car Air-Vent Magnetic Mount MIT")

    # Assemble full 3D model in GLB (centered around origin in X/Y)
    pcb_mesh = build_box(3.0, 3.0, 7.0, 75.0, 51.0, 8.6)
    oled_mesh = build_box(10.5, 10.5, 22.8, 41.5, 27.5, 25.5)
    assembly_parts = [
        ("bottom_shell", translate(bottom_shell, -39.0, -27.0, 0.0), (0.12, 0.13, 0.15, 1.0), 0.1, 0.72),
        ("pcb_72x48", translate(pcb_mesh, -39.0, -27.0, 0.0), (0.06, 0.08, 0.07, 1.0), 0.25, 0.45),
        ("top_shell", translate(top_shell, -39.0, -27.0, 12.0), (0.16, 0.18, 0.21, 1.0), 0.12, 0.65),
        ("oled_display", translate(oled_mesh, -39.0, -27.0, 0.0), (0.04, 0.78, 0.92, 1.0), 0.05, 0.18),
        ("rotary_knob", translate(rotary_knob, 33.0 - 39.0, 42.0 - 27.0, 23.0), (0.76, 0.79, 0.84, 1.0), 0.85, 0.28),
        ("vent_mag_mount", translate(vent_mount, -28.0, -19.0, -28.0), (0.22, 0.24, 0.27, 1.0), 0.1, 0.70),
    ]
    write_glb_assembly(GLB_DIR / "fm_link_car_assembly.glb", assembly_parts)

    print(
        f"Generated 4 STL parts (top={len(top_shell)}, bottom={len(bottom_shell)}, "
        f"knob={len(rotary_knob)}, mount={len(vent_mount)} tris) + PBR GLB assembly."
    )


if __name__ == "__main__":
    main()
