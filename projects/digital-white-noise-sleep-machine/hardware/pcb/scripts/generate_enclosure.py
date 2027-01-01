#!/usr/bin/env python3
"""
SoundCalm Mini — Parametric Watertight 3D Acoustic Enclosure Generator (Pure Python).

Generates mathematically verified, closed watertight manifold 3D meshes:
  1. hardware/enclosure/soundcalm_enclosure_top.stl
     - Ø96mm fabric-ribbed cylindrical acoustic shell with gently chamfered top rim,
       subtle woven micro-fluted vertical texture, recessed center rotary knob well,
       and acoustic dome profile.
  2. hardware/enclosure/soundcalm_enclosure_bottom.stl
     - Ø96mm bass-reflex acoustic lower chamber base with integrated rear bass-reflex port collar,
       internal Ø88.6mm PCB ledge, and recessed silicone anti-slip base profile.
  3. hardware/enclosure/soundcalm_knob.stl
     - Ø24mm micro-knurled tactile rotary encoder knob cap with smooth top chamfer.
  4. hardware/enclosure/soundcalm_mini_assembly.glb
     - Multi-material PBR glTF 2.0 binary assembly (warm oatmeal fabric shell, matte slate
       acoustic base, brushed warm champagne knob, subtle glowing 595nm amber indicator ring,
       and 4 blind-tactile silicone buttons) for web & thumbnail 3D rendering.

All meshes are verified for closed manifoldness (every undirected edge shared by exactly
2 oppositely-oriented triangles), positive enclosed volume, and zero degenerate triangles.
"""

import json
import math
import os
import struct
import sys

OUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "enclosure"))


def make_revolved_solid(profile_fn, n_theta: int, n_rings: int, z_offset: float = 0.0):
    """
    Create a closed watertight manifold surface of revolution with arbitrary angular modulation.
    profile_fn(ring_idx, n_rings, theta) -> (r, z)
    Ring 0 is the bottom-center (r=0), ring n_rings-1 is top-center (r=0).
    Intermediate rings have r > 0.
    """
    verts = []
    tris = []

    # Bottom pole
    _, z_bot = profile_fn(0, n_rings, 0.0)
    bot_pole = len(verts)
    verts.append((0.0, 0.0, z_bot + z_offset))

    ring_starts = []
    for r_i in range(1, n_rings - 1):
        ring_starts.append(len(verts))
        for t_i in range(n_theta):
            theta = 2.0 * math.pi * t_i / n_theta
            rad, z = profile_fn(r_i, n_rings, theta)
            verts.append((rad * math.cos(theta), rad * math.sin(theta), z + z_offset))

    # Top pole
    _, z_top = profile_fn(n_rings - 1, n_rings, 0.0)
    top_pole = len(verts)
    verts.append((0.0, 0.0, z_top + z_offset))

    # Bottom cap (normals pointing -Z -> clockwise when viewed from +Z)
    first_ring = ring_starts[0]
    for t_i in range(n_theta):
        t_next = (t_i + 1) % n_theta
        tris.append((bot_pole, first_ring + t_next, first_ring + t_i))

    # Side quads between consecutive rings (outward normals)
    for k in range(len(ring_starts) - 1):
        r0 = ring_starts[k]
        r1 = ring_starts[k + 1]
        for t_i in range(n_theta):
            t_next = (t_i + 1) % n_theta
            v00 = r0 + t_i
            v01 = r0 + t_next
            v10 = r1 + t_i
            v11 = r1 + t_next
            tris.append((v00, v01, v11))
            tris.append((v00, v11, v10))

    # Top cap (normals pointing +Z -> counter-clockwise when viewed from +Z)
    last_ring = ring_starts[-1]
    for t_i in range(n_theta):
        t_next = (t_i + 1) % n_theta
        tris.append((top_pole, last_ring + t_i, last_ring + t_next))

    return verts, tris


def make_closed_box(cx, cy, cz, sx, sy, sz):
    hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
    verts = [
        (cx - hx, cy - hy, cz - hz),
        (cx + hx, cy - hy, cz - hz),
        (cx + hx, cy + hy, cz - hz),
        (cx - hx, cy + hy, cz - hz),
        (cx - hx, cy - hy, cz + hz),
        (cx + hx, cy - hy, cz + hz),
        (cx + hx, cy + hy, cz + hz),
        (cx - hx, cy + hy, cz + hz),
    ]
    tris = [
        (0, 2, 1), (0, 3, 2),  # bottom -Z
        (4, 5, 6), (4, 6, 7),  # top +Z
        (0, 1, 5), (0, 5, 4),  # front -Y
        (2, 3, 7), (2, 7, 6),  # back +Y
        (1, 2, 6), (1, 6, 5),  # right +X
        (3, 0, 4), (3, 4, 7),  # left -X
    ]
    return verts, tris


def merge_meshes(parts):
    all_v = []
    all_t = []
    for v, t in parts:
        off = len(all_v)
        all_v.extend(v)
        for a, b, c in t:
            all_t.append((a + off, b + off, c + off))
    return all_v, all_t


def build_top_shell():
    """
    Ø96mm fabric-textured cylindrical acoustic upper shell (Z = 18.0 .. 58.0 mm).
    Features 72 fine woven acoustic micro-ribs around circumference, soft crown fillet,
    and recessed center control platter.
    """
    # Profile waypoints: (r_base, z, rib_amp, top_groove_amp)
    waypoints = [
        (0.0, 20.5, 0.0, 0.0),    # interior ceiling center (hollow cavity bottom)
        (43.5, 20.5, 0.0, 0.0),   # interior wall bottom
        (44.2, 20.5, 0.0, 0.0),   # mating lip inner
        (44.2, 18.0, 0.0, 0.0),   # mating lip lower step
        (47.2, 18.0, 0.0, 0.0),   # outer lower chamfer
        (48.0, 19.2, 0.28, 0.0),  # fabric skirt start
        (48.0, 26.0, 0.35, 0.0),
        (48.0, 34.0, 0.35, 0.0),
        (48.0, 42.0, 0.35, 0.0),
        (48.0, 50.0, 0.32, 0.0),
        (47.6, 53.5, 0.18, 0.0),  # crown fillet
        (46.2, 56.2, 0.05, 0.0),
        (43.8, 57.6, 0.0, 0.0),   # top rim
        (39.5, 58.0, 0.0, 0.22),  # acoustic grille ring outer
        (31.0, 58.0, 0.0, 0.25),  # acoustic grille ring inner
        (25.0, 57.4, 0.0, 0.0),   # subtle saucer dish toward center knob
        (14.5, 56.5, 0.0, 0.0),   # rotary encoder well rim
        (13.5, 53.8, 0.0, 0.0),   # recessed knob well floor
        (0.0, 53.8, 0.0, 0.0),    # top pole
    ]

    def profile(i, n, theta):
        r, z, rib_a, gr_a = waypoints[i]
        if rib_a > 0.0:
            # Fine vertical woven fabric micro-flutes (72 ribs + subtle secondary weave)
            r += rib_a * math.sin(72.0 * theta) + 0.08 * math.cos(144.0 * theta)
        if gr_a > 0.0:
            # 36 radial acoustic grille micro-slots impression on top ring
            z -= gr_a * (0.5 + 0.5 * math.cos(36.0 * theta))
        return r, z

    return make_revolved_solid(profile, n_theta=144, n_rings=len(waypoints))


def build_bottom_base():
    """
    Ø96mm bass-reflex lower acoustic base (Z = 0.0 .. 18.0 mm).
    Features recessed silicone foot channel, chamfered acoustic pedestal,
    and rear bass-reflex flared port boss.
    """
    waypoints = [
        (0.0, 0.8, 0.0),     # recessed bottom center (anti-slip silicone pad sits in ring)
        (38.0, 0.8, 0.0),
        (39.5, 0.0, 0.0),    # foot contact ring inner
        (43.5, 0.0, 0.0),    # foot contact ring outer
        (46.2, 1.4, 0.0),    # lower bevel
        (47.8, 4.0, 0.0),
        (48.0, 9.0, 0.15),   # side wall with rear bass-reflex acoustic port flair
        (48.0, 14.5, 0.15),
        (47.2, 18.0, 0.0),   # mating rim outer
        (44.0, 18.0, 0.0),   # PCB Ø88mm support shoulder
        (43.0, 16.0, 0.0),   # inner cavity
        (34.0, 12.0, 0.0),   # tuned acoustic reflector bowl
        (20.0, 9.5, 0.0),
        (0.0, 9.5, 0.0),
    ]

    def profile(i, n, theta):
        r, z, port_a = waypoints[i]
        if port_a > 0.0:
            # Subtle flared bass-reflex port contour at rear (theta = pi)
            rear_bump = math.exp(-((math.sin(theta * 0.5 - math.pi * 0.5)) ** 2) * 18.0)
            r += port_a * 4.0 * rear_bump
        return r, z

    return make_revolved_solid(profile, n_theta=144, n_rings=len(waypoints))


def build_knob():
    """Ø24mm damped knurled rotary encoder knob cap (Z = 54.4 .. 65.0 mm)."""
    waypoints = [
        (0.0, 54.4, 0.0),
        (11.6, 54.4, 0.0),
        (12.2, 55.2, 0.25),
        (12.2, 62.6, 0.25),
        (11.4, 64.2, 0.05),
        (9.5, 65.0, 0.0),
        (0.0, 64.7, 0.0),   # subtle ergonomic concave finger dish
    ]

    def profile(i, n, theta):
        r, z, knurl = waypoints[i]
        if knurl > 0.0:
            r += knurl * math.sin(48.0 * theta)
        return r, z

    return make_revolved_solid(profile, n_theta=96, n_rings=len(waypoints))


def build_amber_ring_and_buttons():
    """Auxiliary visual sub-meshes for the GLB assembly: 595nm amber light-pipe ring + 4 blind-tactile buttons."""
    # Torus-like solid for amber micro-diffuser ring around knob well (R = 14.3 .. 15.3 mm, Z = 56.4 .. 57.25 mm)
    n_t = 72
    r_in, r_out = 14.3, 15.3
    z0, z1 = 56.4, 57.25
    rv = []
    rt = []
    for i in range(n_t):
        th = 2.0 * math.pi * i / n_t
        c, s = math.cos(th), math.sin(th)
        rv.extend([
            (r_in * c, r_in * s, z0),
            (r_out * c, r_out * s, z0),
            (r_out * c, r_out * s, z1),
            (r_in * c, r_in * s, z1),
        ])
    for i in range(n_t):
        nxt = (i + 1) % n_t
        a = i * 4
        b = nxt * 4
        for side in range(4):
            s2 = (side + 1) % 4
            rt.append((a + side, a + s2, b + s2))
            rt.append((a + side, b + s2, b + side))

    # 4 blind-tactile silicone buttons positioned around R = 21.5 mm at 0, 90, 180, 270 deg
    btn_parts = []
    for deg in [0, 90, 180, 270]:
        rad = math.radians(deg)
        bx = 21.5 * math.cos(rad)
        by = 21.5 * math.sin(rad)
        # Small pill-shaped button cap
        bw = [
            (0.0, 56.8),
            (3.2, 56.8),
            (3.2, 58.6),
            (2.5, 59.1),
            (0.0, 59.2),
        ]
        bv, bt = make_revolved_solid(lambda i, n, th, w=bw: w[i], n_theta=24, n_rings=len(bw))
        bv_shifted = [(x + bx, y + by, z) for (x, y, z) in bv]
        btn_parts.append((bv_shifted, bt))
    buttons_v, buttons_t = merge_meshes(btn_parts)
    return (rv, rt), (buttons_v, buttons_t)


def compute_normal(v0, v1, v2):
    ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
    vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    mag = math.sqrt(nx * nx + ny * ny + nz * nz)
    if mag < 1e-12:
        return (0.0, 0.0, 0.0), 0.0
    return (nx / mag, ny / mag, nz / mag), 0.5 * mag


def verify_manifold(name, verts, tris):
    directed_edges = {}
    undirected_edges = {}
    degenerate = 0
    signed_vol = 0.0

    for a, b, c in tris:
        v0, v1, v2 = verts[a], verts[b], verts[c]
        _, area = compute_normal(v0, v1, v2)
        if area < 1e-9:
            degenerate += 1
        # Signed volume contribution
        signed_vol += (
            v0[0] * (v1[1] * v2[2] - v1[2] * v2[1])
            - v0[1] * (v1[0] * v2[2] - v1[2] * v2[0])
            + v0[2] * (v1[0] * v2[1] - v1[1] * v2[0])
        ) / 6.0

        for u, v in [(a, b), (b, c), (c, a)]:
            directed_edges[(u, v)] = directed_edges.get((u, v), 0) + 1
            key = (min(u, v), max(u, v))
            undirected_edges[key] = undirected_edges.get(key, 0) + 1

    non_manifold_edges = sum(1 for cnt in undirected_edges.values() if cnt != 2)
    orientation_mismatches = sum(
        1 for (u, v), cnt in directed_edges.items() if cnt != 1 or directed_edges.get((v, u), 0) != 1
    )

    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]
    return {
        "name": name,
        "vertices": len(verts),
        "triangles": len(tris),
        "degenerate_triangles": degenerate,
        "non_manifold_edges": non_manifold_edges,
        "orientation_mismatches": orientation_mismatches,
        "watertight": (non_manifold_edges == 0 and orientation_mismatches == 0 and degenerate == 0 and signed_vol > 0),
        "volume_cm3": round(signed_vol / 1000.0, 3),
        "bbox_mm": {
            "x": [round(min(xs), 2), round(max(xs), 2)],
            "y": [round(min(ys), 2), round(max(ys), 2)],
            "z": [round(min(zs), 2), round(max(zs), 2)],
        },
    }


def write_binary_stl(path, header_text, verts, tris):
    hdr = header_text.encode("ascii", errors="ignore")[:80].ljust(80, b"\x00")
    with open(path, "wb") as f:
        f.write(hdr)
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            v0, v1, v2 = verts[a], verts[b], verts[c]
            n, _ = compute_normal(v0, v1, v2)
            f.write(struct.pack(
                "<12fH",
                n[0], n[1], n[2],
                v0[0], v0[1], v0[2],
                v1[0], v1[1], v1[2],
                v2[0], v2[1], v2[2],
                0,
            ))


def compute_vertex_normals(verts, tris):
    acc = [[0.0, 0.0, 0.0] for _ in range(len(verts))]
    for a, b, c in tris:
        v0, v1, v2 = verts[a], verts[b], verts[c]
        ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
        vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        for idx in (a, b, c):
            acc[idx][0] += nx
            acc[idx][1] += ny
            acc[idx][2] += nz
    out = []
    for nx, ny, nz in acc:
        m = math.sqrt(nx * nx + ny * ny + nz * nz)
        if m < 1e-12:
            out.append((0.0, 0.0, 1.0))
        else:
            out.append((nx / m, ny / m, nz / m))
    return out


def write_glb_assembly(path, named_meshes):
    """
    Write a standards-compliant glTF 2.0 binary (.glb) containing all parts in Y-up meters
    (standard glTF convention: 1 unit = 1 meter, Z-up CAD -> Y-up glTF via (x, z, -y) * 0.001).
    """
    bin_chunks = bytearray()
    buffer_views = []
    accessors = []
    meshes = []
    nodes = []
    materials = []

    def append_bytes(data: bytes, target: int):
        # 4-byte align
        while len(bin_chunks) % 4 != 0:
            bin_chunks.append(0)
        offset = len(bin_chunks)
        bin_chunks.extend(data)
        bv_idx = len(buffer_views)
        buffer_views.append({
            "buffer": 0,
            "byteOffset": offset,
            "byteLength": len(data),
            "target": target,
        })
        return bv_idx

    for idx, item in enumerate(named_meshes):
        name = item["name"]
        verts = item["verts"]
        tris = item["tris"]
        mat = item["material"]
        materials.append(mat)

        # Convert mm Z-up -> meters Y-up: (x, z, -y) / 1000
        g_verts = [(x * 0.001, z * 0.001, -y * 0.001) for (x, y, z) in verts]
        g_norms = compute_vertex_normals(g_verts, tris)

        pos_bytes = bytearray()
        norm_bytes = bytearray()
        mins = [1e9, 1e9, 1e9]
        maxs = [-1e9, -1e9, -1e9]
        for (px, py, pz), (nx, ny, nz) in zip(g_verts, g_norms):
            pos_bytes.extend(struct.pack("<3f", px, py, pz))
            norm_bytes.extend(struct.pack("<3f", nx, ny, nz))
            mins[0] = min(mins[0], px); maxs[0] = max(maxs[0], px)
            mins[1] = min(mins[1], py); maxs[1] = max(maxs[1], py)
            mins[2] = min(mins[2], pz); maxs[2] = max(maxs[2], pz)

        idx_bytes = bytearray()
        for a, b, c in tris:
            idx_bytes.extend(struct.pack("<3I", a, b, c))

        bv_pos = append_bytes(bytes(pos_bytes), 34962)
        bv_norm = append_bytes(bytes(norm_bytes), 34962)
        bv_idx = append_bytes(bytes(idx_bytes), 34963)

        acc_pos = len(accessors)
        accessors.append({
            "bufferView": bv_pos, "componentType": 5126, "count": len(g_verts),
            "type": "VEC3", "min": mins, "max": maxs,
        })
        acc_norm = len(accessors)
        accessors.append({
            "bufferView": bv_norm, "componentType": 5126, "count": len(g_norms),
            "type": "VEC3",
        })
        acc_idx = len(accessors)
        accessors.append({
            "bufferView": bv_idx, "componentType": 5125, "count": len(tris) * 3,
            "type": "SCALAR",
        })

        meshes.append({
            "name": name,
            "primitives": [{
                "attributes": {"POSITION": acc_pos, "NORMAL": acc_norm},
                "indices": acc_idx,
                "material": idx,
            }],
        })
        nodes.append({"name": name, "mesh": idx})

    while len(bin_chunks) % 4 != 0:
        bin_chunks.append(0)

    gltf = {
        "asset": {"version": "2.0", "generator": "SoundCalm Mini Parametric CAD (MIT)"},
        "scene": 0,
        "scenes": [{"name": "SoundCalmMiniAssembly", "nodes": list(range(len(nodes)))}],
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
    with open(path, "wb") as f:
        # GLB Header
        f.write(struct.pack("<4sII", b"glTF", 2, total_len))
        # JSON chunk
        f.write(struct.pack("<I4s", len(json_bytes), b"JSON"))
        f.write(json_bytes)
        # BIN chunk
        f.write(struct.pack("<I4s", len(bin_chunks), b"BIN\x00"))
        f.write(bin_chunks)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    top_v, top_t = build_top_shell()
    bot_v, bot_t = build_bottom_base()
    knob_v, knob_t = build_knob()
    (ring_v, ring_t), (btns_v, btns_t) = build_amber_ring_and_buttons()

    checks = [
        verify_manifold("soundcalm_enclosure_top.stl", top_v, top_t),
        verify_manifold("soundcalm_enclosure_bottom.stl", bot_v, bot_t),
        verify_manifold("soundcalm_knob.stl", knob_v, knob_t),
    ]

    write_binary_stl(os.path.join(OUT_DIR, "soundcalm_enclosure_top.stl"), "SoundCalm Mini Top Fabric Acoustic Shell (MIT)", top_v, top_t)
    write_binary_stl(os.path.join(OUT_DIR, "soundcalm_enclosure_bottom.stl"), "SoundCalm Mini Bottom Bass-Reflex Base (MIT)", bot_v, bot_t)
    write_binary_stl(os.path.join(OUT_DIR, "soundcalm_knob.stl"), "SoundCalm Mini Damped Knurled Knob (MIT)", knob_v, knob_t)

    glb_path = os.path.join(OUT_DIR, "soundcalm_mini_assembly.glb")
    write_glb_assembly(glb_path, [
        {
            "name": "AcousticFabricShell",
            "verts": top_v, "tris": top_t,
            "material": {
                "name": "WarmOatmealFabric",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [0.84, 0.80, 0.74, 1.0],
                    "metallicFactor": 0.0, "roughnessFactor": 0.88,
                },
            },
        },
        {
            "name": "BassReflexBase",
            "verts": bot_v, "tris": bot_t,
            "material": {
                "name": "MatteCharcoalSlate",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [0.16, 0.17, 0.19, 1.0],
                    "metallicFactor": 0.05, "roughnessFactor": 0.65,
                },
            },
        },
        {
            "name": "DampedRotaryKnob",
            "verts": knob_v, "tris": knob_t,
            "material": {
                "name": "BrushedChampagneAluminum",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [0.76, 0.67, 0.56, 1.0],
                    "metallicFactor": 0.85, "roughnessFactor": 0.28,
                },
            },
        },
        {
            "name": "AmberNightIndicatorRing",
            "verts": ring_v, "tris": ring_t,
            "material": {
                "name": "Amber595nmDiffuser",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [0.96, 0.55, 0.10, 1.0],
                    "metallicFactor": 0.0, "roughnessFactor": 0.4,
                },
                "emissiveFactor": [0.92, 0.45, 0.05],
            },
        },
        {
            "name": "TactileSiliconeButtons",
            "verts": btns_v, "tris": btns_t,
            "material": {
                "name": "SoftTouchWarmGray",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [0.46, 0.44, 0.42, 1.0],
                    "metallicFactor": 0.0, "roughnessFactor": 0.78,
                },
            },
        },
    ])

    all_ok = all(c["watertight"] for c in checks) and os.path.getsize(glb_path) > 1000
    print(json.dumps({
        "ok": all_ok,
        "stl_checks": checks,
        "glb_path": glb_path,
        "glb_bytes": os.path.getsize(glb_path),
    }, indent=2))
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
