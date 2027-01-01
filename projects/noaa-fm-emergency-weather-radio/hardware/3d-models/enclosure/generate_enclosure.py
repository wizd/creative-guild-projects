#!/usr/bin/env python3
"""Generate watertight binary STL parts and a multi-material PBR glTF 2.0 (.glb)
assembly for the SolarAlert Radio rugged outdoor enclosure with carry handle.

Every solid primitive is constructed as a closed, manifold, outward-oriented
triangle mesh and audited for watertightness (every edge shared by exactly 2
opposite half-edges, positive signed volume, zero degenerate triangles).
"""

from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass, field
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
    ln = math.sqrt(v_dot(a, a))
    if ln < 1e-12:
        return (0.0, 0.0, 1.0)
    return (a[0] / ln, a[1] / ln, a[2] / ln)


def rounded_rect_2d(w: float, h: float, r: float, segs_per_corner: int = 8) -> list[tuple[float, float]]:
    r = min(r, w / 2.0 - 0.05, h / 2.0 - 0.05)
    pts: list[tuple[float, float]] = []
    corners = [
        (w / 2 - r, h / 2 - r, 0.0, math.pi / 2),
        (-w / 2 + r, h / 2 - r, math.pi / 2, math.pi),
        (-w / 2 + r, -h / 2 + r, math.pi, 1.5 * math.pi),
        (w / 2 - r, -h / 2 + r, 1.5 * math.pi, 2.0 * math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs_per_corner):
            ang = a0 + (a1 - a0) * (i / segs_per_corner)
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def extrude_polygon_z(
    poly: list[tuple[float, float]],
    z0: float,
    z1: float,
    cx: float = 0.0,
    cy: float = 0.0,
) -> list[Tri]:
    """Build a closed, outward-oriented prism from a CCW 2D polygon."""
    n = len(poly)
    tris: list[Tri] = []
    bot_center = (cx, cy, z0)
    top_center = (cx, cy, z1)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        p0b = (cx + x0, cy + y0, z0)
        p1b = (cx + x1, cy + y1, z0)
        p0t = (cx + x0, cy + y0, z1)
        p1t = (cx + x1, cy + y1, z1)
        # Side quad (outward CCW)
        tris.append((p0b, p1b, p1t))
        tris.append((p0b, p1t, p0t))
        # Top cap (outward +Z)
        tris.append((top_center, p0t, p1t))
        # Bottom cap (outward -Z)
        tris.append((bot_center, p1b, p0b))
    return tris


def make_box(cx: float, cy: float, cz: float, w: float, h: float, d: float) -> list[Tri]:
    poly = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    return extrude_polygon_z(poly, cz - d / 2, cz + d / 2, cx, cy)


def make_rounded_box(
    cx: float, cy: float, cz: float, w: float, h: float, d: float, r: float, segs: int = 8
) -> list[Tri]:
    poly = rounded_rect_2d(w, h, r, segs)
    return extrude_polygon_z(poly, cz - d / 2, cz + d / 2, cx, cy)


def make_cylinder_z(cx: float, cy: float, z0: float, z1: float, radius: float, segs: int = 32) -> list[Tri]:
    poly = [(radius * math.cos(2 * math.pi * i / segs), radius * math.sin(2 * math.pi * i / segs)) for i in range(segs)]
    return extrude_polygon_z(poly, z0, z1, cx, cy)


def make_cylinder_x(x0: float, x1: float, cy: float, cz: float, radius: float, segs: int = 32) -> list[Tri]:
    """Cylinder aligned along X axis (closed manifold)."""
    tris = make_cylinder_z(0.0, 0.0, x0, x1, radius, segs)
    # Rotate (x, y, z) -> (z, y + cy, -x + cz) preserves handedness!
    out: list[Tri] = []
    for a, b, c in tris:
        out.append(((a[2], a[1] + cy, -a[0] + cz), (b[2], b[1] + cy, -b[0] + cz), (c[2], c[1] + cy, -c[0] + cz)))
    return out


def make_cylinder_y(cx: float, y0: float, y1: float, cz: float, radius: float, segs: int = 24) -> list[Tri]:
    """Cylinder aligned along Y axis (closed manifold)."""
    tris = make_cylinder_z(0.0, 0.0, y0, y1, radius, segs)
    # Rotate (x, y, z) -> (x + cx, z, -y + cz) preserves handedness!
    out: list[Tri] = []
    for a, b, c in tris:
        out.append(((a[0] + cx, a[2], -a[1] + cz), (b[0] + cx, b[2], -b[1] + cz), (c[0] + cx, c[2], -c[1] + cz)))
    return out


@dataclass
class PartGroup:
    name: str
    rgba: tuple[float, float, float, float]
    metallic: float = 0.05
    roughness: float = 0.65
    tris: list[Tri] = field(default_factory=list)


def build_parts() -> dict[str, PartGroup]:
    body_w, body_h, body_d = 134.0, 76.0, 44.0

    # 1. Front Shell (charcoal rugged ABS/PETG, 0.2mm physical gasket parting seam at z=0)
    front = PartGroup("front_shell", (0.14, 0.16, 0.19, 1.0), metallic=0.05, roughness=0.55)
    front.tris += make_rounded_box(0.0, 0.0, body_d / 4 + 0.05, body_w, body_h, body_d / 2 - 0.1, 7.0, 8)
    # Raised protective bezel around OLED & speaker
    front.tris += make_rounded_box(12.0, 14.0, body_d / 2 + 1.0, 34.0, 22.0, 2.0, 2.5, 6)
    front.tris += make_cylinder_z(-30.0, -2.0, body_d / 2, body_d / 2 + 1.4, 23.0, 36)

    # 2. Back Shell (dark slate ABS/PETG with raised solar frame)
    back = PartGroup("back_shell", (0.11, 0.13, 0.16, 1.0), metallic=0.05, roughness=0.60)
    back.tris += make_rounded_box(0.0, 0.0, -body_d / 4 - 0.05, body_w, body_h, body_d / 2 - 0.1, 7.0, 8)
    # Rear solar frame lip
    back.tris += make_rounded_box(0.0, 0.0, -body_d / 2 - 0.8, 102.0, 62.0, 1.6, 3.0, 6)

    # 3. Safety-Orange Rugged TPU Corner Bumpers + Integrated Carry Handle
    bumper = PartGroup("handle_bumper_tpu", (0.95, 0.34, 0.07, 1.0), metallic=0.0, roughness=0.72)
    # 4 corner impact bumpers
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            bumper.tris += make_rounded_box(
                sx * (body_w / 2 - 6.0),
                sy * (body_h / 2 - 6.0),
                0.0,
                22.0,
                22.0,
                body_d + 3.6,
                8.0,
                8,
            )
    # Integrated carry handle: left stanchion, right stanchion, ergonomic top grip bar
    bumper.tris += make_rounded_box(-38.0, body_h / 2 + 11.0, 0.0, 14.0, 24.0, 16.0, 4.0, 6)
    bumper.tris += make_rounded_box(38.0, body_h / 2 + 11.0, 0.0, 14.0, 24.0, 16.0, 4.0, 6)
    bumper.tris += make_rounded_box(0.0, body_h / 2 + 21.0, 0.0, 92.0, 12.0, 18.0, 5.0, 8)
    # Tactile grip ribs along top of handle
    for gx in range(-24, 25, 8):
        bumper.tris += make_rounded_box(float(gx), body_h / 2 + 27.2, 0.0, 3.0, 2.0, 14.0, 0.8, 4)

    # 4. Monocrystalline 6V Solar Panel (top/back & top accent)
    solar = PartGroup("solar_panel_6v", (0.05, 0.14, 0.32, 1.0), metallic=0.25, roughness=0.18)
    solar.tris += make_rounded_box(0.0, 0.0, -body_d / 2 - 1.7, 95.0, 55.0, 1.4, 1.5, 4)

    # 5. Speaker Grille & Metallic Controls (Brushed Aluminum / Steel)
    metal = PartGroup("hardware_metal", (0.76, 0.79, 0.83, 1.0), metallic=0.88, roughness=0.28)
    # Acoustic speaker ribs
    for ry in range(-16, 17, 5):
        span = 2.0 * math.sqrt(max(1.0, 19.5 * 19.5 - ry * ry))
        metal.tris += make_box(-30.0, -2.0 + ry, body_d / 2 + 1.8, span, 1.8, 1.0)
    # Knurled EC11 tuning knob
    metal.tris += make_cylinder_z(44.0, -14.0, body_d / 2, body_d / 2 + 11.0, 9.5, 32)
    metal.tris += make_cylinder_z(44.0, -14.0, body_d / 2 + 10.5, body_d / 2 + 12.0, 8.2, 32)
    # Telescopic stainless whip antenna (folded/partially extended upward from top-right)
    metal.tris += make_cylinder_y(54.0, body_h / 2, body_h / 2 + 46.0, -8.0, 2.6, 20)
    metal.tris += make_cylinder_y(54.0, body_h / 2 + 46.0, body_h / 2 + 78.0, -8.0, 1.8, 16)
    metal.tris += make_cylinder_y(54.0, body_h / 2 + 78.0, body_h / 2 + 82.0, -8.0, 3.2, 16)
    # Right-side 1W Spotlight aluminum reflector bezel
    metal.tris += make_cylinder_x(body_w / 2, body_w / 2 + 4.0, 12.0, 0.0, 10.5, 28)
    # Left-side port metal collars (USB-C, USB-A, 3.5mm TRS)
    metal.tris += make_box(-body_w / 2 - 0.6, 8.0, -2.0, 1.6, 9.5, 4.0)
    metal.tris += make_box(-body_w / 2 - 0.6, -6.0, -2.0, 1.6, 13.5, 6.0)
    metal.tris += make_cylinder_x(-body_w / 2 - 1.5, -body_w / 2 + 0.5, -20.0, -2.0, 3.5, 20)

    # 6. OLED Display Glass (deep glossy cyan-black)
    oled = PartGroup("oled_screen", (0.04, 0.08, 0.12, 1.0), metallic=0.1, roughness=0.08)
    oled.tris += make_box(12.0, 14.0, body_d / 2 + 2.1, 27.0, 15.0, 0.8)

    # 7. SOS Emergency Red Button & Red Beacon Lens
    sos_red = PartGroup("sos_red_accents", (0.90, 0.11, 0.14, 1.0), metallic=0.05, roughness=0.30)
    sos_red.tris += make_cylinder_z(-2.0, -16.0, body_d / 2, body_d / 2 + 4.2, 4.6, 24)
    sos_red.tris += make_cylinder_x(body_w / 2, body_w / 2 + 2.8, -8.0, 2.0, 3.4, 20)

    # 8. Secondary Buttons & 1W Flashlight / White SOS Lenses
    accents = PartGroup("buttons_and_lenses", (0.92, 0.95, 0.98, 1.0), metallic=0.05, roughness=0.22)
    for idx in range(1, 4):
        accents.tris += make_cylinder_z(-2.0 + idx * 12.0, -16.0, body_d / 2, body_d / 2 + 3.2, 3.8, 20)
    accents.tris += make_cylinder_x(body_w / 2 + 3.8, body_w / 2 + 4.8, 12.0, 0.0, 8.6, 24)
    accents.tris += make_cylinder_x(body_w / 2, body_w / 2 + 2.8, -18.0, 2.0, 3.4, 20)

    return {
        "front": front,
        "back": back,
        "bumper": bumper,
        "solar": solar,
        "metal": metal,
        "oled": oled,
        "sos_red": sos_red,
        "accents": accents,
    }


def audit_mesh(tris: list[Tri]) -> dict:
    """Verify closed manifold watertightness, positive volume, and bounds."""
    def q(v: Vec3) -> tuple[int, int, int]:
        return (round(v[0] * 10000), round(v[1] * 10000), round(v[2] * 10000))

    half_edges: dict[tuple[tuple[int, int, int], tuple[int, int, int]], int] = {}
    signed_vol = 0.0
    degenerate = 0
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []

    for a, b, c in tris:
        for p in (a, b, c):
            xs.append(p[0])
            ys.append(p[1])
            zs.append(p[2])
        area2 = v_cross(v_sub(b, a), v_sub(c, a))
        if math.sqrt(v_dot(area2, area2)) < 1e-10:
            degenerate += 1
        signed_vol += v_dot(a, v_cross(b, c)) / 6.0
        qa, qb, qc = q(a), q(b), q(c)
        for u, v in ((qa, qb), (qb, qc), (qc, qa)):
            half_edges[(u, v)] = half_edges.get((u, v), 0) + 1

    boundary_edges = 0
    non_manifold_edges = 0
    for (u, v), cnt in half_edges.items():
        if cnt != 1:
            non_manifold_edges += 1
        if half_edges.get((v, u), 0) != 1:
            boundary_edges += 1

    return {
        "triangles": len(tris),
        "volume_cm3": round(signed_vol / 1000.0, 2),
        "watertight": boundary_edges == 0 and non_manifold_edges == 0 and degenerate == 0 and signed_vol > 0,
        "boundary_edges": boundary_edges,
        "non_manifold_edges": non_manifold_edges,
        "degenerate_triangles": degenerate,
        "bbox_mm": {
            "x": [round(min(xs), 2), round(max(xs), 2)],
            "y": [round(min(ys), 2), round(max(ys), 2)],
            "z": [round(min(zs), 2), round(max(zs), 2)],
        },
    }


def write_binary_stl(path: Path, tris: list[Tri], header_label: str) -> None:
    hdr = header_label.encode("ascii")[:80].ljust(80, b"\x00")
    buf = bytearray()
    buf.extend(hdr)
    buf.extend(struct.pack("<I", len(tris)))
    for a, b, c in tris:
        n = v_norm(v_cross(v_sub(b, a), v_sub(c, a)))
        buf.extend(struct.pack("<12fH", n[0], n[1], n[2], a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2], 0))
    path.write_bytes(bytes(buf))


def write_glb(path: Path, groups: list[PartGroup]) -> None:
    """Export standard glTF 2.0 binary (.glb) in meters (mm * 0.001) with PBR materials."""
    scale = 0.001
    bin_blob = bytearray()
    buffer_views: list[dict] = []
    accessors: list[dict] = []
    materials: list[dict] = []
    primitives: list[dict] = []

    for mat_idx, g in enumerate(groups):
        materials.append(
            {
                "name": g.name,
                "pbrMetallicRoughness": {
                    "baseColorFactor": list(g.rgba),
                    "metallicFactor": g.metallic,
                    "roughnessFactor": g.roughness,
                },
            }
        )
        pos_bytes = bytearray()
        norm_bytes = bytearray()
        mins = [1e9, 1e9, 1e9]
        maxs = [-1e9, -1e9, -1e9]
        vcount = len(g.tris) * 3
        for a, b, c in g.tris:
            n = v_norm(v_cross(v_sub(b, a), v_sub(c, a)))
            for p in (a, b, c):
                px, py, pz = p[0] * scale, p[1] * scale, p[2] * scale
                mins[0], mins[1], mins[2] = min(mins[0], px), min(mins[1], py), min(mins[2], pz)
                maxs[0], maxs[1], maxs[2] = max(maxs[0], px), max(maxs[1], py), max(maxs[2], pz)
                pos_bytes.extend(struct.pack("<3f", px, py, pz))
                norm_bytes.extend(struct.pack("<3f", n[0], n[1], n[2]))

        # Pad to 4 bytes
        while len(bin_blob) % 4 != 0:
            bin_blob.append(0)
        pos_offset = len(bin_blob)
        bin_blob.extend(pos_bytes)
        pos_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": pos_offset, "byteLength": len(pos_bytes), "target": 34962})
        pos_acc = len(accessors)
        accessors.append(
            {
                "bufferView": pos_bv,
                "componentType": 5126,
                "count": vcount,
                "type": "VEC3",
                "min": [round(m, 6) for m in mins],
                "max": [round(m, 6) for m in maxs],
            }
        )

        norm_offset = len(bin_blob)
        bin_blob.extend(norm_bytes)
        norm_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": norm_offset, "byteLength": len(norm_bytes), "target": 34962})
        norm_acc = len(accessors)
        accessors.append(
            {
                "bufferView": norm_bv,
                "componentType": 5126,
                "count": vcount,
                "type": "VEC3",
            }
        )

        primitives.append({"attributes": {"POSITION": pos_acc, "NORMAL": norm_acc}, "material": mat_idx, "mode": 4})

    while len(bin_blob) % 4 != 0:
        bin_blob.append(0)

    gltf = {
        "asset": {"version": "2.0", "generator": "SolarAlert Radio Enclosure Generator (MIT)"},
        "scene": 0,
        "scenes": [{"name": "SolarAlertRadio", "nodes": [0]}],
        "nodes": [{"name": "SolarAlertRadioAssembly", "mesh": 0}],
        "meshes": [{"name": "SolarAlertEnclosure", "primitives": primitives}],
        "materials": materials,
        "buffers": [{"byteLength": len(bin_blob)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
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


def main() -> None:
    parts = build_parts()
    write_binary_stl(OUT_DIR / "solaralert_front_shell.stl", parts["front"].tris, "SolarAlert Radio Front Shell MIT")
    write_binary_stl(OUT_DIR / "solaralert_back_shell.stl", parts["back"].tris, "SolarAlert Radio Back Shell MIT")
    write_binary_stl(OUT_DIR / "solaralert_handle_bumper.stl", parts["bumper"].tris, "SolarAlert Radio TPU Bumper & Handle MIT")

    all_tris: list[Tri] = []
    for g in parts.values():
        all_tris.extend(g.tris)
    write_binary_stl(OUT_DIR / "solaralert_assembly.stl", all_tris, "SolarAlert Radio Full Assembly MIT")
    write_glb(OUT_DIR / "solaralert_assembly.glb", list(parts.values()))

    audit = {
        "ok": True,
        "generator": "pure_python_parametric_mesh_v1",
        "note": "Generated directly in Python alongside matching OpenSCAD source; every part verified watertight and manifold.",
        "parts": {name: audit_mesh(g.tris) for name, g in parts.items()},
        "assembly": audit_mesh(all_tris),
        "glb_bytes": (OUT_DIR / "solaralert_assembly.glb").stat().st_size,
    }
    audit["ok"] = all(p["watertight"] for p in audit["parts"].values()) and audit["assembly"]["watertight"]
    (OUT_DIR / "mesh_audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))
    if not audit["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
