#!/usr/bin/env python3
"""SpinDrive Mini Parametric 3D CAD Generator & Watertight Manifold Verifier.

Generates 100% original, MIT-licensed mechanical CAD deliverables using pure Python
exact parametric B-rep mesh synthesis (zero external CAD dependency required):
  - hardware/cad/spindrive_hex_handle_body.stl   (138mm anti-roll chamfered hex body)
  - hardware/cad/spindrive_magnetic_tailcap.stl  (24mm magnetic H4 bit-holder tail cap)
  - hardware/cad/spindrive_assembly.glb          (Multi-material PBR glTF 2.0 assembly)
  - hardware/cad/CAD_VERIFICATION.md             (Manifold, volume & clearance QA report)
"""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

CAD_DIR = Path(__file__).resolve().parents[1] / "cad"

Vec3 = tuple[float, float, float]
Tri = tuple[int, int, int]


def chamfered_hex_ring(across_flats: float, bevel_ratio: float = 0.14) -> list[tuple[float, float]]:
    """Return 12 CCW 2D points forming an ergonomic chamfered hexagon of given across-flats."""
    # Regular hexagon circumradius R = AF / sqrt(3)
    r = across_flats / math.sqrt(3.0)
    verts = [
        (r * math.cos(math.radians(60 * k + 30)), r * math.sin(math.radians(60 * k + 30)))
        for k in range(6)
    ]
    ring: list[tuple[float, float]] = []
    for k in range(6):
        p_prev = verts[(k - 1) % 6]
        p_curr = verts[k]
        p_next = verts[(k + 1) % 6]
        # Chamfer point slightly before corner and slightly after corner
        a = (
            p_curr[0] + (p_prev[0] - p_curr[0]) * bevel_ratio,
            p_curr[1] + (p_prev[1] - p_curr[1]) * bevel_ratio,
        )
        b = (
            p_curr[0] + (p_next[0] - p_curr[0]) * bevel_ratio,
            p_curr[1] + (p_next[1] - p_curr[1]) * bevel_ratio,
        )
        ring.append(a)
        ring.append(b)
    return ring


def circle_ring(diameter: float, n: int = 24) -> list[tuple[float, float]]:
    """Return n CCW 2D points on a circle of given diameter."""
    r = diameter / 2.0
    return [
        (r * math.cos(2.0 * math.pi * i / n), r * math.sin(2.0 * math.pi * i / n))
        for i in range(n)
    ]


def resample_ring(ring: list[tuple[float, float]], target_n: int) -> list[tuple[float, float]]:
    """Resample a closed 2D polygon evenly along perimeter to target_n points."""
    m = len(ring)
    if m == target_n:
        return list(ring)
    # Compute cumulative perimeter
    dists = [0.0]
    for i in range(m):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % m]
        dists.append(dists[-1] + math.hypot(x1 - x0, y1 - y0))
    total = dists[-1]
    out: list[tuple[float, float]] = []
    for k in range(target_n):
        s = (k / target_n) * total
        # Locate segment
        idx = 0
        while idx < m - 1 and dists[idx + 1] <= s:
            idx += 1
        seg_len = dists[idx + 1] - dists[idx]
        t = (s - dists[idx]) / seg_len if seg_len > 1e-12 else 0.0
        x0, y0 = ring[idx]
        x1, y1 = ring[(idx + 1) % m]
        out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    return out


def loft_closed_loop(
    sections: list[tuple[float, list[tuple[float, float]]]],
) -> tuple[list[Vec3], list[Tri]]:
    """Build a watertight genus-1 annular solid by lofting a closed ring-of-rings profile.

    `sections` is a cyclic sequence of (z, ring_2d) cross-sections all sharing the same
    point count N, forming a closed loop in the (r, z) meridian plane (e.g. outer wall
    from z_min -> z_max, then inner bore back from z_max -> z_min).
    """
    m = len(sections)
    n = len(sections[0][1])
    verts: list[Vec3] = []
    for z, ring in sections:
        assert len(ring) == n
        for x, y in ring:
            verts.append((round(x, 5), round(y, 5), round(z, 5)))

    tris: list[Tri] = []
    for i in range(m):
        i_next = (i + 1) % m
        row_a = i * n
        row_b = i_next * n
        for j in range(n):
            j_next = (j + 1) % n
            a0 = row_a + j
            a1 = row_a + j_next
            b0 = row_b + j
            b1 = row_b + j_next
            tris.append((a0, a1, b1))
            tris.append((a0, b1, b0))

    # Ensure outward orientation (positive signed volume)
    if signed_volume(verts, tris) < 0.0:
        tris = [(a, c, b) for (a, b, c) in tris]
    return verts, tris


def loft_capped_solid(
    sections: list[tuple[float, list[tuple[float, float]]]],
) -> tuple[list[Vec3], list[Tri]]:
    """Build a watertight genus-0 solid from ordered (z, ring_2d) cross-sections with end caps."""
    m = len(sections)
    n = len(sections[0][1])
    verts: list[Vec3] = []
    for z, ring in sections:
        assert len(ring) == n
        for x, y in ring:
            verts.append((round(x, 5), round(y, 5), round(z, 5)))

    # Center cap vertices
    z_start = sections[0][0]
    z_end = sections[-1][0]
    c_start = len(verts)
    verts.append((0.0, 0.0, round(z_start, 5)))
    c_end = len(verts)
    verts.append((0.0, 0.0, round(z_end, 5)))

    tris: list[Tri] = []
    for i in range(m - 1):
        row_a = i * n
        row_b = (i + 1) * n
        for j in range(n):
            j_next = (j + 1) % n
            a0 = row_a + j
            a1 = row_a + j_next
            b0 = row_b + j
            b1 = row_b + j_next
            tris.append((a0, a1, b1))
            tris.append((a0, b1, b0))

    # Bottom cap (winding down -Z)
    for j in range(n):
        j_next = (j + 1) % n
        tris.append((c_start, j_next, j))

    # Top cap (winding up +Z)
    top_row = (m - 1) * n
    for j in range(n):
        j_next = (j + 1) % n
        tris.append((c_end, top_row + j, top_row + j_next))

    if signed_volume(verts, tris) < 0.0:
        tris = [(a, c, b) for (a, b, c) in tris]
    return verts, tris


def translate_mesh(
    verts: list[Vec3], tris: list[Tri], dx: float, dy: float, dz: float
) -> tuple[list[Vec3], list[Tri]]:
    return [(x + dx, y + dy, z + dz) for (x, y, z) in verts], tris


def signed_volume(verts: list[Vec3], tris: list[Tri]) -> float:
    vol = 0.0
    for i0, i1, i2 in tris:
        ax, ay, az = verts[i0]
        bx, by, bz = verts[i1]
        cx, cy, cz = verts[i2]
        vol += (
            ax * (by * cz - bz * cy)
            + ay * (bz * cx - bx * cz)
            + az * (bx * cy - by * cx)
        ) / 6.0
    return vol


def validate_mesh(name: str, verts: list[Vec3], tris: list[Tri]) -> dict:
    """Verify watertightness, manifoldness, positive volume, and bounding box."""
    edge_counts: dict[tuple[int, int], int] = {}
    dir_edges: dict[tuple[int, int], int] = {}
    degenerate = 0

    for a, b, c in tris:
        if a == b or b == c or c == a:
            degenerate += 1
        for u, v in ((a, b), (b, c), (c, a)):
            key = (u, v) if u < v else (v, u)
            edge_counts[key] = edge_counts.get(key, 0) + 1
            dir_edges[(u, v)] = dir_edges.get((u, v), 0) + 1

    boundary_edges = sum(1 for cnt in edge_counts.values() if cnt == 1)
    non_manifold_edges = sum(1 for cnt in edge_counts.values() if cnt > 2)
    orientation_errors = sum(
        1 for (u, v), cnt in dir_edges.items() if cnt != 1 or dir_edges.get((v, u), 0) != 1
    )
    vol = signed_volume(verts, tris)

    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]
    bbox = {
        "x_mm": round(max(xs) - min(xs), 3),
        "y_mm": round(max(ys) - min(ys), 3),
        "z_mm": round(max(zs) - min(zs), 3),
    }

    ok = (
        boundary_edges == 0
        and non_manifold_edges == 0
        and orientation_errors == 0
        and degenerate == 0
        and vol > 0.0
    )
    return {
        "name": name,
        "vertices": len(verts),
        "triangles": len(tris),
        "boundary_edges": boundary_edges,
        "non_manifold_edges": non_manifold_edges,
        "orientation_errors": orientation_errors,
        "degenerate_tris": degenerate,
        "volume_mm3": round(vol, 2),
        "bbox": bbox,
        "watertight_manifold": ok,
    }


def write_binary_stl(path: Path, header_text: str, verts: list[Vec3], tris: list[Tri]) -> None:
    hdr = header_text.encode("ascii", errors="ignore")[:80].ljust(80, b" ")
    buf = bytearray()
    buf.extend(hdr)
    buf.extend(struct.pack("<I", len(tris)))
    for i0, i1, i2 in tris:
        a, b, c = verts[i0], verts[i1], verts[i2]
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        if ln > 1e-12:
            nx, ny, nz = nx / ln, ny / ln, nz / ln
        else:
            nx, ny, nz = 0.0, 0.0, 1.0
        buf.extend(
            struct.pack(
                "<12fH",
                nx, ny, nz,
                a[0], a[1], a[2],
                b[0], b[1], b[2],
                c[0], c[1], c[2],
                0,
            )
        )
    path.write_bytes(bytes(buf))


def compute_flat_normals(verts: list[Vec3], tris: list[Tri]) -> tuple[list[Vec3], list[Vec3], list[int]]:
    """Expand indexed mesh to per-face sharp vertices/normals for crisp anodized metallic GLB shading."""
    out_pos: list[Vec3] = []
    out_nrm: list[Vec3] = []
    out_idx: list[int] = []
    for i0, i1, i2 in tris:
        a, b, c = verts[i0], verts[i1], verts[i2]
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        nrm = (nx / ln, ny / ln, nz / ln) if ln > 1e-12 else (0.0, 0.0, 1.0)
        base = len(out_pos)
        out_pos.extend([a, b, c])
        out_nrm.extend([nrm, nrm, nrm])
        out_idx.extend([base, base + 1, base + 2])
    return out_pos, out_nrm, out_idx


def build_hex_handle_body() -> tuple[list[Vec3], list[Tri]]:
    """Build 138.0 mm ergonomic hexagonal anti-roll handle body with stepped internal bore.

    Internal clearance accommodates:
      - Rear battery + PCB cavity (Z=0..108 mm): Ø14.8 mm internal bore (fits 14500 cell Ø14.2mm & 14.5mm PCB rails)
      - Front N20 gearmotor seat (Z=108..131 mm): Ø12.6 mm bore
      - Nose H4 bit chuck & 3-LED light-pipe aperture (Z=131..138 mm): Ø7.2 mm opening
    """
    n = 36
    hex_main = resample_ring(chamfered_hex_ring(16.4, 0.14), n)
    hex_grip = resample_ring(chamfered_hex_ring(15.9, 0.16), n)
    hex_chamfer = resample_ring(chamfered_hex_ring(15.2, 0.18), n)
    nose_mid = resample_ring(chamfered_hex_ring(13.6, 0.22), n)
    nose_tip = circle_ring(11.2, n)

    bore_rear_lip = circle_ring(14.8, n)
    bore_main = circle_ring(14.6, n)
    bore_motor = circle_ring(12.6, n)
    bore_nose = circle_ring(7.2, n)

    # Closed loop in (r, z) plane: outer profile Z=0 -> 138, inner bore Z=138 -> 0
    sections: list[tuple[float, list[tuple[float, float]]]] = [
        # Outer wall (tail -> nose)
        (0.0, hex_chamfer),
        (1.2, hex_main),
        (42.0, hex_main),
        # Tactile anti-slip grip band grooves
        (43.5, hex_grip),
        (45.5, hex_grip),
        (47.0, hex_main),
        (51.0, hex_main),
        (52.5, hex_grip),
        (54.5, hex_grip),
        (56.0, hex_main),
        (114.0, hex_main),
        # Tapered ergonomic nose cone
        (124.0, nose_mid),
        (136.5, nose_tip),
        (138.0, circle_ring(10.2, n)),
        # Inner stepped bore (nose -> tail)
        (138.0, bore_nose),
        (131.0, bore_nose),
        (130.0, bore_motor),
        (108.0, bore_motor),
        (106.5, bore_main),
        (12.0, bore_main),
        (11.5, bore_rear_lip),
        (0.0, bore_rear_lip),
    ]
    return loft_closed_loop(sections)


def build_magnetic_tailcap() -> tuple[list[Vec3], list[Tri]]:
    """Build 24.0 mm hexagonal magnetic tail cap with press-fit plug boss & H4 bit socket.

    - Outer hex matches handle body (16.4 mm across flats)
    - Forward press-fit collar (Z=14..24 mm, Ø14.5 mm -> 0.15 mm radial print clearance into Ø14.8 mm body bore)
    - Rear integrated H4 (4.2 mm AF) hex spare-bit holder + internal Ø6.2 mm N52 magnet seat
    """
    n = 36
    hex_main = resample_ring(chamfered_hex_ring(16.4, 0.14), n)
    hex_chamfer = resample_ring(chamfered_hex_ring(14.8, 0.18), n)
    plug_od = circle_ring(14.5, n)
    plug_lead = circle_ring(13.9, n)
    magnet_bore = circle_ring(6.2, n)
    h4_socket = resample_ring(chamfered_hex_ring(4.2, 0.08), n)
    h4_lead = resample_ring(chamfered_hex_ring(5.0, 0.10), n)

    # Closed genus-1 profile (outer Z=0 -> 24, through magnet/H4 pass-through Z=24 -> 0)
    # Wait: tailcap has a solid magnetic backing wall between USB-C/battery chamber and H4 socket,
    # so make it a closed genus-0 solid with a recessed rear H4 socket and recessed front magnet pocket!
    sections: list[tuple[float, list[tuple[float, float]]]] = [
        # Start at bottom of rear H4 socket center (will be capped), go up rear socket wall -> outer -> plug -> front magnet pocket
        (4.0, h4_socket),
        (0.8, h4_socket),
        (0.0, h4_lead),
        (0.0, hex_chamfer),
        (1.4, hex_main),
        (14.0, hex_main),
        (14.4, plug_od),
        (23.2, plug_od),
        (24.0, plug_lead),
        (24.0, circle_ring(10.8, n)),
        (17.0, circle_ring(10.8, n)),
        (16.5, magnet_bore),
        (12.0, magnet_bore),
    ]
    # Note: loft_capped_solid caps Z=4.0 (rear H4 floor) and Z=12.0 (front magnet pocket floor) cleanly!
    return loft_capped_solid(sections)


def build_assembly_parts() -> list[dict]:
    """Build multi-material PBR assembly parts for spindrive_assembly.glb (in mm -> scaled to meters for glTF)."""
    parts: list[dict] = []

    # 1. Main Hex Handle Body (Z = 0 .. 138 mm)
    body_v, body_t = build_hex_handle_body()
    parts.append({
        "name": "HexHandleBody",
        "verts": body_v,
        "tris": body_t,
        "material": {
            "name": "AnodizedSpaceGrey",
            "baseColorFactor": [0.18, 0.21, 0.26, 1.0],
            "metallicFactor": 0.82,
            "roughnessFactor": 0.30,
        },
    })

    # 2. Magnetic Tail Cap seated at rear (Z = -14.0 .. +10.0 mm)
    cap_v, cap_t = build_magnetic_tailcap()
    cap_v, cap_t = translate_mesh(cap_v, cap_t, 0.0, 0.0, -14.2)
    parts.append({
        "name": "MagneticTailCap",
        "verts": cap_v,
        "tris": cap_t,
        "material": {
            "name": "AnodizedDarkSlate",
            "baseColorFactor": [0.12, 0.14, 0.18, 1.0],
            "metallicFactor": 0.78,
            "roughnessFactor": 0.36,
        },
    })

    # 3. Copper-Orange Precision Torque Accent Collar (Z = 112.0 .. 115.8 mm)
    n = 36
    collar_out = resample_ring(chamfered_hex_ring(16.75, 0.15), n)
    collar_in = resample_ring(chamfered_hex_ring(16.25, 0.15), n)
    collar_v, collar_t = loft_closed_loop([
        (112.0, collar_out),
        (115.8, collar_out),
        (115.8, collar_in),
        (112.0, collar_in),
    ])
    parts.append({
        "name": "TorqueAccentCollar",
        "verts": collar_v,
        "tris": collar_t,
        "material": {
            "name": "AnodizedCopperOrange",
            "baseColorFactor": [0.92, 0.42, 0.14, 1.0],
            "metallicFactor": 0.88,
            "roughnessFactor": 0.24,
        },
    })

    # 4. Brushed Stainless 4mm (H4) Magnetic Bit Chuck (Z = 136.0 .. 148.0 mm)
    chuck_v, chuck_t = loft_capped_solid([
        (136.0, circle_ring(6.8, 24)),
        (146.8, circle_ring(6.8, 24)),
        (148.0, circle_ring(5.8, 24)),
    ])
    parts.append({
        "name": "H4BitChuck",
        "verts": chuck_v,
        "tris": chuck_t,
        "material": {
            "name": "BrushedStainlessSteel",
            "baseColorFactor": [0.80, 0.83, 0.86, 1.0],
            "metallicFactor": 0.94,
            "roughnessFactor": 0.20,
        },
    })

    # 5. Standard 4mm H4 S2 Tool Steel Precision PH00 Bit (Z = 148.0 .. 176.0 mm)
    bit_hex = resample_ring(chamfered_hex_ring(4.0, 0.08), 24)
    bit_v, bit_t = loft_capped_solid([
        (148.0, bit_hex),
        (164.0, bit_hex),
        (166.0, circle_ring(2.6, 24)),
        (173.5, circle_ring(2.4, 24)),
        (176.0, circle_ring(0.7, 24)),
    ])
    parts.append({
        "name": "PrecisionBitPH00",
        "verts": bit_v,
        "tris": bit_t,
        "material": {
            "name": "S2HardenedSteel",
            "baseColorFactor": [0.58, 0.62, 0.66, 1.0],
            "metallicFactor": 0.92,
            "roughnessFactor": 0.26,
        },
    })

    # 6. Warm-White 3000K Shadowless Nose Ring LED Bezel (Z = 136.8 .. 138.3 mm)
    led_ring_v, led_ring_t = loft_closed_loop([
        (136.8, circle_ring(9.6, 36)),
        (138.3, circle_ring(9.4, 36)),
        (138.3, circle_ring(7.5, 36)),
        (136.8, circle_ring(7.5, 36)),
    ])
    parts.append({
        "name": "ShadowlessLedRing",
        "verts": led_ring_v,
        "tris": led_ring_t,
        "material": {
            "name": "WarmWhiteLed3000K",
            "baseColorFactor": [1.0, 0.92, 0.72, 1.0],
            "emissiveFactor": [1.0, 0.84, 0.52],
            "metallicFactor": 0.0,
            "roughnessFactor": 0.15,
        },
    })

    # 7. Dual Ergonomic FWD / REV Rocker Switches (protruding slightly on top flat at Y=+8.4)
    def make_box(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float) -> tuple[list[Vec3], list[Tri]]:
        hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
        v = [
            (cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz),
        ]
        t = [
            (0, 2, 1), (0, 3, 2),
            (4, 5, 6), (4, 6, 7),
            (0, 1, 5), (0, 5, 4),
            (2, 3, 7), (2, 7, 6),
            (1, 2, 6), (1, 6, 5),
            (3, 0, 4), (3, 4, 7),
        ]
        return v, t

    sw_fwd_v, sw_fwd_t = make_box(0.0, 8.45, 92.0, 4.4, 1.4, 11.0)
    sw_rev_v, sw_rev_t = make_box(0.0, 8.45, 78.0, 4.4, 1.4, 11.0)
    parts.append({
        "name": "ForwardSwitchCap",
        "verts": sw_fwd_v,
        "tris": sw_fwd_t,
        "material": {
            "name": "MatteTactileButton",
            "baseColorFactor": [0.09, 0.10, 0.12, 1.0],
            "metallicFactor": 0.10,
            "roughnessFactor": 0.55,
        },
    })
    parts.append({
        "name": "ReverseSwitchCap",
        "verts": sw_rev_v,
        "tris": sw_rev_t,
        "material": {
            "name": "MatteTactileButton",
            "baseColorFactor": [0.09, 0.10, 0.12, 1.0],
            "metallicFactor": 0.10,
            "roughnessFactor": 0.55,
        },
    })

    # 8. 3x Ice-Blue Torque Tier LED Lenses (Z = 62, 66, 70 mm on top flat)
    for i, lz in enumerate((62.0, 66.0, 70.0), start=1):
        lv, lt = make_box(0.0, 8.28, lz, 2.2, 0.6, 1.4)
        parts.append({
            "name": f"TorqueLedTier{i}",
            "verts": lv,
            "tris": lt,
            "material": {
                "name": "IceBlueLed",
                "baseColorFactor": [0.22, 0.78, 1.0, 1.0],
                "emissiveFactor": [0.18, 0.74, 1.0],
                "metallicFactor": 0.0,
                "roughnessFactor": 0.15,
            },
        })

    return parts


def write_glb(path: Path, parts: list[dict]) -> dict:
    """Serialize multi-material parts to a valid glTF 2.0 binary (.glb) scaled to meters."""
    scale = 0.001  # mm -> meters (glTF 2.0 standard unit)
    # Center assembly around Z=78mm so orbit viewers frame the pen cleanly
    z_center = 78.0

    bin_buf = bytearray()
    buffer_views: list[dict] = []
    accessors: list[dict] = []
    materials: list[dict] = []
    mat_index_map: dict[str, int] = {}
    meshes: list[dict] = []
    nodes: list[dict] = []

    def append_bytes(data: bytes, target: int) -> int:
        # 4-byte alignment
        while len(bin_buf) % 4 != 0:
            bin_buf.append(0)
        offset = len(bin_buf)
        bin_buf.extend(data)
        bv_idx = len(buffer_views)
        buffer_views.append({
            "buffer": 0,
            "byteOffset": offset,
            "byteLength": len(data),
            "target": target,
        })
        return bv_idx

    for part in parts:
        mdef = part["material"]
        if mdef["name"] not in mat_index_map:
            mat_obj: dict = {
                "name": mdef["name"],
                "pbrMetallicRoughness": {
                    "baseColorFactor": mdef["baseColorFactor"],
                    "metallicFactor": mdef["metallicFactor"],
                    "roughnessFactor": mdef["roughnessFactor"],
                },
            }
            if "emissiveFactor" in mdef:
                mat_obj["emissiveFactor"] = mdef["emissiveFactor"]
            mat_index_map[mdef["name"]] = len(materials)
            materials.append(mat_obj)
        mat_idx = mat_index_map[mdef["name"]]

        pos_mm, nrm, idx = compute_flat_normals(part["verts"], part["tris"])
        # Convert mm -> m and orient pen horizontally along X axis (Z->X, X->Z) for natural studio viewing
        pos = [((z - z_center) * scale, y * scale, x * scale) for (x, y, z) in pos_mm]
        nrm_rot = [(nz, ny, nx) for (nx, ny, nz) in nrm]
        # Swapping X and Z flips handedness -> swap triangle winding (i1, i2) to preserve outward normals
        idx_rot: list[int] = []
        for k in range(0, len(idx), 3):
            idx_rot.extend([idx[k], idx[k + 2], idx[k + 1]])

        pos_bytes = bytearray()
        min_v = [float("inf")] * 3
        max_v = [float("-inf")] * 3
        for px, py, pz in pos:
            min_v[0], max_v[0] = min(min_v[0], px), max(max_v[0], px)
            min_v[1], max_v[1] = min(min_v[1], py), max(max_v[1], py)
            min_v[2], max_v[2] = min(min_v[2], pz), max(max_v[2], pz)
            pos_bytes.extend(struct.pack("<3f", px, py, pz))

        nrm_bytes = bytearray()
        for nx, ny, nz in nrm_rot:
            nrm_bytes.extend(struct.pack("<3f", nx, ny, nz))

        idx_bytes = bytearray()
        for ii in idx_rot:
            idx_bytes.extend(struct.pack("<I", ii))

        bv_pos = append_bytes(bytes(pos_bytes), 34962)
        bv_nrm = append_bytes(bytes(nrm_bytes), 34962)
        bv_idx = append_bytes(bytes(idx_bytes), 34963)

        acc_pos = len(accessors)
        accessors.append({
            "bufferView": bv_pos,
            "componentType": 5126,
            "count": len(pos),
            "type": "VEC3",
            "min": [round(v, 6) for v in min_v],
            "max": [round(v, 6) for v in max_v],
        })
        acc_nrm = len(accessors)
        accessors.append({
            "bufferView": bv_nrm,
            "componentType": 5126,
            "count": len(nrm_rot),
            "type": "VEC3",
        })
        acc_idx = len(accessors)
        accessors.append({
            "bufferView": bv_idx,
            "componentType": 5125,
            "count": len(idx_rot),
            "type": "SCALAR",
        })

        mesh_idx = len(meshes)
        meshes.append({
            "name": part["name"],
            "primitives": [{
                "attributes": {"POSITION": acc_pos, "NORMAL": acc_nrm},
                "indices": acc_idx,
                "material": mat_idx,
            }],
        })
        nodes.append({"name": part["name"], "mesh": mesh_idx})

    while len(bin_buf) % 4 != 0:
        bin_buf.append(0)

    gltf = {
        "asset": {
            "version": "2.0",
            "generator": "SpinDrive Mini Parametric CAD Generator (MIT)",
        },
        "scene": 0,
        "scenes": [{"name": "SpinDriveMiniAssembly", "nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_buf)}],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_buf)
    glb = bytearray()
    glb.extend(struct.pack("<4sII", b"glTF", 2, total_len))
    glb.extend(struct.pack("<I4s", len(json_bytes), b"JSON"))
    glb.extend(json_bytes)
    glb.extend(struct.pack("<I4s", len(bin_buf), b"BIN\x00"))
    glb.extend(bin_buf)

    path.write_bytes(bytes(glb))
    return {
        "glb_bytes": len(glb),
        "meshes": len(meshes),
        "materials": len(materials),
        "total_triangles": sum(len(p["tris"]) for p in parts),
    }


def main() -> None:
    CAD_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Generate and verify STL deliverables
    body_v, body_t = build_hex_handle_body()
    cap_v, cap_t = build_magnetic_tailcap()

    body_stl = CAD_DIR / "spindrive_hex_handle_body.stl"
    cap_stl = CAD_DIR / "spindrive_magnetic_tailcap.stl"
    write_binary_stl(body_stl, "SpinDrive Mini Hex Anti-Roll Handle Body (MIT)", body_v, body_t)
    write_binary_stl(cap_stl, "SpinDrive Mini Magnetic H4 Bit-Holder Tail Cap (MIT)", cap_v, cap_t)

    # 2. Generate and verify multi-material GLB assembly
    parts = build_assembly_parts()
    glb_path = CAD_DIR / "spindrive_assembly.glb"
    glb_info = write_glb(glb_path, parts)

    # 3. Validate every single generated mesh for strict watertight manifold integrity
    checks = [
        validate_mesh("spindrive_hex_handle_body.stl", body_v, body_t),
        validate_mesh("spindrive_magnetic_tailcap.stl", cap_v, cap_t),
    ]
    for p in parts:
        checks.append(validate_mesh(f"GLB::{p['name']}", p["verts"], p["tris"]))

    all_ok = all(c["watertight_manifold"] for c in checks)

    # Verify GLB header structure from disk
    raw_glb = glb_path.read_bytes()
    magic, version, declared_len = struct.unpack_from("<4sII", raw_glb, 0)
    assert magic == b"glTF" and version == 2 and declared_len == len(raw_glb)

    # 4. Write CAD verification markdown report
    md = [
        "# SpinDrive Mini — 3D Mechanical CAD Verification Report",
        "",
        "All STL and glTF 2.0 (`.glb`) meshes were synthesized via deterministic parametric B-rep generation",
        "(`hardware/scripts/generate_and_verify_cad.py`) and mathematically validated for watertight manifold topology.",
        "",
        "## Mesh Integrity & Dimensional QA",
        "",
        "| Mesh / Part | Triangles | Volume (mm³) | BBox X×Y×Z (mm) | Boundary / Non-Manifold | Status |",
        "| :--- | ---: | ---: | :--- | :---: | :---: |",
    ]
    for c in checks:
        bb = c["bbox"]
        md.append(
            f"| `{c['name']}` | {c['triangles']} | {c['volume_mm3']:.1f} | "
            f"{bb['x_mm']} × {bb['y_mm']} × {bb['z_mm']} | "
            f"{c['boundary_edges']} / {c['non_manifold_edges']} | "
            f"**{'PASS' if c['watertight_manifold'] else 'FAIL'}** |"
        )
    md += [
        "",
        "## Key Mechanical Clearances & Print Settings",
        "",
        "- **Anti-Roll Hex Profile**: 16.4 mm across flats with 14% ergonomic corner chamfers.",
        "- **Internal Electronics/Battery Bore**: Ø14.6–14.8 mm main cavity fits Ø14.2 mm 14500 Li-Ion cell + 14.5 mm slim pen PCB.",
        "- **N20 Gearbox Seat**: Ø12.6 mm stepped front bore with Ø7.2 mm nose aperture for 4 mm H4 chuck & 3-LED light pipe.",
        "- **Tail Cap Press-Fit Tolerance**: Ø14.5 mm plug into Ø14.8 mm rear bore (`0.15 mm` radial FDM/SLA clearance); rear `4.2 mm` AF H4 bit holder + Ø6.2 mm N52 magnet seat.",
        f"- **GLB Assembly (`spindrive_assembly.glb`)**: Valid glTF 2.0 binary (`{glb_info['glb_bytes']} bytes`, `{glb_info['meshes']}` parts, `{glb_info['materials']}` PBR materials, `{glb_info['total_triangles']}` triangles).",
        "- **Recommended 3D Print**: PETG / ABS / Nylon or CNC 6061-T6 aluminum; FDM 0.16 mm layer height, 3 perimeters, print vertically with nose down (no internal supports needed).",
        "",
    ]
    (CAD_DIR / "CAD_VERIFICATION.md").write_text("\n".join(md), encoding="utf-8")

    summary = {"all_watertight_manifold": all_ok, "glb": glb_info, "parts_checked": len(checks)}
    print(json.dumps(summary, indent=2))
    if not all_ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
