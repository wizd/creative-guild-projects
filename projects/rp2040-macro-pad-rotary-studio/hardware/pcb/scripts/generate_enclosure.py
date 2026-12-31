#!/usr/bin/env python3
"""
MacroDeck (rp2040-macro-pad-rotary-studio) Watertight 3D Enclosure & Assembly Generator.

Generates mathematically guaranteed 2-manifold watertight CAD meshes in pure Python:
  - hardware/enclosure/macrodeck_plate.stl & .glb      (1.5mm minimalist MX switch plate)
  - hardware/enclosure/macrodeck_case_bottom.stl & .glb (6-deg ergonomic angled bottom case)
  - hardware/enclosure/macrodeck_assembly.glb           (multi-material 3D preview assembly)

All coordinates synchronize directly with hardware/manufacturing/board_model.json.
"""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOARD_MODEL_PATH = ROOT / "hardware" / "manufacturing" / "board_model.json"
ENC_DIR = ROOT / "hardware" / "enclosure"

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
    length = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if length < 1e-12:
        return (0.0, 0.0, 1.0)
    return (v[0] / length, v[1] / length, v[2] / length)


def qvec(v: Vec3) -> Vec3:
    return (round(v[0], 5), round(v[1], 5), round(v[2], 5))


def emit_quad(tris: list[Tri], p0: Vec3, p1: Vec3, p2: Vec3, p3: Vec3) -> None:
    """Emit quad (p0,p1,p2,p3) CCW looking from outside as two triangles."""
    a, b, c, d = qvec(p0), qvec(p1), qvec(p2), qvec(p3)
    if a != b and b != c and a != c:
        tris.append((a, b, c))
    if a != c and c != d and a != d:
        tris.append((a, c, d))


def emit_vertical_wall(
    tris: list[Tri],
    ax: float, ay: float, a_lo: float, a_hi: float, a_stops: list[float],
    bx: float, by: float, b_lo: float, b_hi: float, b_stops: list[float],
) -> None:
    """
    Emit a T-junction-free vertical wall from corner A(a_lo..a_hi) to corner B(b_lo..b_hi),
    hitting EVERY intermediate Z stop present on either vertical corner so neighboring
    perpendicular walls share exact vertices and edges (strictly 2-manifold watertight).
    """
    eps = 1e-6
    az = [z for z in a_stops if a_lo - eps <= z <= a_hi + eps]
    bz = [z for z in b_stops if b_lo - eps <= z <= b_hi + eps]
    if not az or az[0] > a_lo + eps:
        az.insert(0, a_lo)
    if az[-1] < a_hi - eps:
        az.append(a_hi)
    if not bz or bz[0] > b_lo + eps:
        bz.insert(0, b_lo)
    if bz[-1] < b_hi - eps:
        bz.append(b_hi)

    # Walk both sorted Z lists monotonically from bottom to top, triangulating the strip
    ia, ib = 0, 0
    while ia < len(az) - 1 or ib < len(bz) - 1:
        pa = qvec((ax, ay, az[ia]))
        pb = qvec((bx, by, bz[ib]))
        if ia == len(az) - 1:
            pb_next = qvec((bx, by, bz[ib + 1]))
            if pa != pb and pb != pb_next and pa != pb_next:
                tris.append((pa, pb, pb_next))
            ib += 1
        elif ib == len(bz) - 1:
            pa_next = qvec((ax, ay, az[ia + 1]))
            if pa != pb and pb != pa_next and pa != pa_next:
                tris.append((pa, pb, pa_next))
            ia += 1
        else:
            # Advance whichever side has smaller normalized progress to keep well-shaped tris
            ta = (az[ia + 1] - a_lo) / max(a_hi - a_lo, 1e-6)
            tb = (bz[ib + 1] - b_lo) / max(b_hi - b_lo, 1e-6)
            if ta <= tb:
                pa_next = qvec((ax, ay, az[ia + 1]))
                if pa != pb and pb != pa_next and pa != pa_next:
                    tris.append((pa, pb, pa_next))
                ia += 1
            else:
                pb_next = qvec((bx, by, bz[ib + 1]))
                if pa != pb and pb != pb_next and pa != pb_next:
                    tris.append((pa, pb, pb_next))
                ib += 1


def build_column_mesh(
    xs: list[float],
    ys: list[float],
    cell_z: dict[tuple[int, int], tuple[float, float, float, float]],
) -> list[Tri]:
    """
    Build a strictly watertight 2-manifold mesh over a rectilinear XY grid.
    cell_z[(ix, iy)] = (z_bot_y0, z_bot_y1, z_top_y0, z_top_y1)
    where y0 = ys[iy], y1 = ys[iy+1].
    Corner Z-stop collection guarantees zero T-junctions even where 3-4 distinct heights meet.
    """
    tris: list[Tri] = []
    nx = len(xs) - 1
    ny = len(ys) - 1

    def get_z(ix: int, iy: int) -> tuple[float, float, float, float] | None:
        if 0 <= ix < nx and 0 <= iy < ny:
            return cell_z.get((ix, iy))
        return None

    # Pre-collect all distinct Z heights at every grid vertex (gx, gy)
    corner_z: dict[tuple[int, int], list[float]] = {}
    for gx in range(len(xs)):
        for gy in range(len(ys)):
            zs: set[float] = set()
            for dx, dy in [(-1, -1), (0, -1), (-1, 0), (0, 0)]:
                c = get_z(gx + dx, gy + dy)
                if c is not None:
                    zb0, zb1, zt0, zt1 = c
                    if dy == -1:  # vertex is at cell's y1 edge
                        zs.add(round(zb1, 5))
                        zs.add(round(zt1, 5))
                    else:  # vertex is at cell's y0 edge
                        zs.add(round(zb0, 5))
                        zs.add(round(zt0, 5))
            corner_z[(gx, gy)] = sorted(zs)

    for ix in range(nx):
        x0, x1 = xs[ix], xs[ix + 1]
        for iy in range(ny):
            z = get_z(ix, iy)
            if z is None:
                continue
            zb0, zb1, zt0, zt1 = z
            y0, y1 = ys[iy], ys[iy + 1]

            # Top face (+Z outward) & Bottom face (-Z outward)
            emit_quad(tris, (x0, y0, zt0), (x1, y0, zt0), (x1, y1, zt1), (x0, y1, zt1))
            emit_quad(tris, (x0, y0, zb0), (x0, y1, zb1), (x1, y1, zb1), (x1, y0, zb0))

            s00 = corner_z[(ix, iy)]
            s10 = corner_z[(ix + 1, iy)]
            s01 = corner_z[(ix, iy + 1)]
            s11 = corner_z[(ix + 1, iy + 1)]

            # Left wall (-X outward): A=(x0, y1), B=(x0, y0)
            n_left = get_z(ix - 1, iy)
            if n_left is None:
                emit_vertical_wall(tris, x0, y1, zb1, zt1, s01, x0, y0, zb0, zt0, s00)
            else:
                nb0, nb1, nt0, nt1 = n_left
                if zt0 > nt0 + 1e-6 or zt1 > nt1 + 1e-6:
                    emit_vertical_wall(tris, x0, y1, nt1, zt1, s01, x0, y0, nt0, zt0, s00)
                if zb0 < nb0 - 1e-6 or zb1 < nb1 - 1e-6:
                    emit_vertical_wall(tris, x0, y1, zb1, nb1, s01, x0, y0, zb0, nb0, s00)

            # Right wall (+X outward): A=(x1, y0), B=(x1, y1)
            n_right = get_z(ix + 1, iy)
            if n_right is None:
                emit_vertical_wall(tris, x1, y0, zb0, zt0, s10, x1, y1, zb1, zt1, s11)
            else:
                nb0, nb1, nt0, nt1 = n_right
                if zt0 > nt0 + 1e-6 or zt1 > nt1 + 1e-6:
                    emit_vertical_wall(tris, x1, y0, nt0, zt0, s10, x1, y1, nt1, zt1, s11)
                if zb0 < nb0 - 1e-6 or zb1 < nb1 - 1e-6:
                    emit_vertical_wall(tris, x1, y0, zb0, nb0, s10, x1, y1, zb1, nb1, s11)

            # Rear/Top-edge wall (-Y outward): A=(x0, y0), B=(x1, y0)
            n_back = get_z(ix, iy - 1)
            if n_back is None:
                emit_vertical_wall(tris, x0, y0, zb0, zt0, s00, x1, y0, zb0, zt0, s10)
            else:
                _, nb1, _, nt1 = n_back
                if zt0 > nt1 + 1e-6:
                    emit_vertical_wall(tris, x0, y0, nt1, zt0, s00, x1, y0, nt1, zt0, s10)
                if zb0 < nb1 - 1e-6:
                    emit_vertical_wall(tris, x0, y0, zb0, nb1, s00, x1, y0, zb0, nb1, s10)

            # Front/Bottom-edge wall (+Y outward): A=(x1, y1), B=(x0, y1)
            n_front = get_z(ix, iy + 1)
            if n_front is None:
                emit_vertical_wall(tris, x1, y1, zb1, zt1, s11, x0, y1, zb1, zt1, s01)
            else:
                nb0, _, nt0, _ = n_front
                if zt1 > nt0 + 1e-6:
                    emit_vertical_wall(tris, x1, y1, nt0, zt1, s11, x0, y1, nt0, zt1, s01)
                if zb1 < nb0 - 1e-6:
                    emit_vertical_wall(tris, x1, y1, zb1, nb0, s11, x0, y1, zb1, nb0, s01)

    return tris


def unique_sorted(vals: list[float]) -> list[float]:
    cleaned = sorted({round(v, 4) for v in vals})
    out: list[float] = []
    for v in cleaned:
        if not out or abs(v - out[-1]) > 1e-3:
            out.append(v)
    return out


def generate_switch_plate(model: dict) -> list[Tri]:
    """1.5mm thick minimalist switch plate matching exact PCB geometry."""
    bw = model["board"]["width_mm"]
    bh = model["board"]["height_mm"]
    cutouts: list[tuple[float, float, float, float]] = []

    # 12x 14.0x14.0mm standard MX switch cutouts
    for ky in model["key_grid"]["rows_y_mm"]:
        for kx in model["key_grid"]["cols_x_mm"]:
            cutouts.append((kx - 7.0, ky - 7.0, kx + 7.0, ky + 7.0))

    # 2x EC11 rotary encoder shaft openings (7.8x7.8mm clearance)
    for enc in model["encoders"]:
        ex, ey = enc["x_mm"], enc["y_mm"]
        cutouts.append((ex - 3.9, ey - 3.9, ex + 3.9, ey + 3.9))

    # 0.91" OLED viewport window (26x9mm)
    oled = model["oled"]
    cx, cy = oled["center_x_mm"], oled["center_y_mm"]
    cutouts.append((cx - 13.0, cy - 4.5, cx + 13.0, cy + 4.5))

    # 4x M2.5 mounting holes (2.8x2.8mm clearance)
    for hx, hy in model["mounting_holes_mm"]:
        cutouts.append((hx - 1.4, hy - 1.4, hx + 1.4, hy + 1.4))

    xs = [0.0, bw]
    ys = [0.0, bh]
    for x0, y0, x1, y1 in cutouts:
        xs.extend([x0, x1])
        ys.extend([y0, y1])
    xs = unique_sorted(xs)
    ys = unique_sorted(ys)

    cell_z: dict[tuple[int, int], tuple[float, float, float, float]] = {}
    plate_t = 1.5
    for ix in range(len(xs) - 1):
        mx = 0.5 * (xs[ix] + xs[ix + 1])
        for iy in range(len(ys) - 1):
            my = 0.5 * (ys[iy] + ys[iy + 1])
            inside_cut = any(x0 < mx < x1 and y0 < my < y1 for x0, y0, x1, y1 in cutouts)
            if not inside_cut:
                cell_z[(ix, iy)] = (0.0, 0.0, plate_t, plate_t)

    return build_column_mesh(xs, ys, cell_z)


def generate_angled_case(model: dict) -> list[Tri]:
    """
    Ergonomic 6-degree sloped desktop bottom case:
      - Outer footprint: 110.4 x 94.4 mm (3.2mm solid perimeter wall + 0.2mm PCB clearance)
      - Internal PCB tray: 104.4 x 88.4 mm
      - 6-degree typing angle: higher at rear (y=0, USB-C edge), lower at front (y=bh)
      - 4 corner M2.5 heat-set standoffs + rear USB-C cutout aligned with J1
    """
    bw = model["board"]["width_mm"]
    bh = model["board"]["height_mm"]
    wall = 3.0
    clear = 0.2
    margin = wall + clear  # 3.2mm around PCB [0..bw] x [0..bh]

    slope = math.tan(math.radians(6.0))
    # Rear is y = -margin (highest), Front is y = bh + margin (lowest)
    y_max = bh + margin

    def z_lip(y: float) -> float:
        # Front lip height 12.0mm, rises toward rear at 6 degrees (~21.9mm at rear)
        return round(12.0 + (y_max - y) * slope, 5)

    def z_floor(y: float) -> float:
        # Bottom floor is flat at z=0; cavity floor is sloped 3.2mm thick at front
        return round(3.2 + max(0.0, (y_max - y) * slope * 0.55), 5)

    def z_standoff(y: float) -> float:
        # Standoffs support PCB underside 4.2mm below top lip
        return round(z_lip(y) - 4.2, 5)

    def z_usbc_sill(y: float) -> float:
        # USB-C slot cutout in rear wall down to PCB top + plug clearance
        return round(z_lip(y) - 6.8, 5)

    usb_x = model["usb_c"]["x_mm"]
    usb_half_w = 6.2  # 12.4mm wide cable housing clearance

    xs = [-margin, -clear, bw + clear, bw + margin, usb_x - usb_half_w, usb_x + usb_half_w]
    ys = [-margin, -clear, bh + clear, bh + margin]
    standoff_boxes: list[tuple[float, float, float, float]] = []
    for hx, hy in model["mounting_holes_mm"]:
        box = (hx - 2.6, hy - 2.6, hx + 2.6, hy + 2.6)
        standoff_boxes.append(box)
        xs.extend([box[0], box[2]])
        ys.extend([box[1], box[3]])

    xs = unique_sorted(xs)
    ys = unique_sorted(ys)

    cell_z: dict[tuple[int, int], tuple[float, float, float, float]] = {}
    for ix in range(len(xs) - 1):
        mx = 0.5 * (xs[ix] + xs[ix + 1])
        for iy in range(len(ys) - 1):
            y0, y1 = ys[iy], ys[iy + 1]
            my = 0.5 * (y0 + y1)
            in_cavity = (-clear < mx < bw + clear) and (-clear < my < bh + clear)
            in_usbc_slot = (my < -clear) and (usb_x - usb_half_w < mx < usb_x + usb_half_w)
            in_standoff = any(x0 < mx < x1 and sy0 < my < sy1 for x0, sy0, x1, sy1 in standoff_boxes)

            if in_usbc_slot:
                cell_z[(ix, iy)] = (0.0, 0.0, z_usbc_sill(y0), z_usbc_sill(y1))
            elif not in_cavity:
                cell_z[(ix, iy)] = (0.0, 0.0, z_lip(y0), z_lip(y1))
            elif in_standoff:
                cell_z[(ix, iy)] = (0.0, 0.0, z_standoff(y0), z_standoff(y1))
            else:
                cell_z[(ix, iy)] = (0.0, 0.0, z_floor(y0), z_floor(y1))

    return build_column_mesh(xs, ys, cell_z)


def make_box_tris(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> list[Tri]:
    tris: list[Tri] = []
    emit_quad(tris, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))  # +Z
    emit_quad(tris, (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0))  # -Z
    emit_quad(tris, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))  # -Y
    emit_quad(tris, (x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1))  # +Y
    emit_quad(tris, (x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1))  # -X
    emit_quad(tris, (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))  # +X
    return tris


def make_keycap_tris(cx: float, cy: float, z_base: float) -> list[Tri]:
    """Sculpted trapezoidal 1U DSA/XDA keycap (18.0mm base -> 13.4mm top, 8.2mm tall)."""
    bw, tw, h = 9.0, 6.7, 8.2
    b = [(cx - bw, cy - bw, z_base), (cx + bw, cy - bw, z_base), (cx + bw, cy + bw, z_base), (cx - bw, cy + bw, z_base)]
    t = [(cx - tw, cy - tw, z_base + h), (cx + tw, cy - tw, z_base + h), (cx + tw, cy + tw, z_base + h), (cx - tw, cy + tw, z_base + h)]
    tris: list[Tri] = []
    emit_quad(tris, t[0], t[1], t[2], t[3])  # top
    emit_quad(tris, b[0], b[3], b[2], b[1])  # bottom
    for i in range(4):
        j = (i + 1) % 4
        emit_quad(tris, b[i], b[j], t[j], t[i])
    return tris


def make_cylinder_tris(cx: float, cy: float, z0: float, z1: float, radius: float, segs: int = 28) -> list[Tri]:
    tris: list[Tri] = []
    ring_b = [(cx + radius * math.cos(2 * math.pi * i / segs), cy + radius * math.sin(2 * math.pi * i / segs), z0) for i in range(segs)]
    ring_t = [(cx + radius * math.cos(2 * math.pi * i / segs), cy + radius * math.sin(2 * math.pi * i / segs), z1) for i in range(segs)]
    ct = qvec((cx, cy, z1))
    cb = qvec((cx, cy, z0))
    for i in range(segs):
        j = (i + 1) % segs
        emit_quad(tris, ring_b[i], ring_b[j], ring_t[j], ring_t[i])
        tris.append((ct, qvec(ring_t[i]), qvec(ring_t[j])))
        tris.append((cb, qvec(ring_b[j]), qvec(ring_b[i])))
    return tris


def tilt_tris(tris: list[Tri], bh: float, deg: float = 6.0, z_lift: float = 0.0) -> list[Tri]:
    """Rotate local flat PCB-frame geometry to match the 6-deg sloped case plane."""
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    y_pivot = bh + 3.2

    def xform(p: Vec3) -> Vec3:
        x, y, z = p
        dy = y_pivot - y
        # Lift around front edge pivot
        y_new = y_pivot - (dy * c - z * s)
        z_new = 12.0 + z_lift + (dy * s + z * c)
        return qvec((x, y_new, z_new))

    return [(xform(a), xform(b), xform(d)) for a, b, d in tris]


def write_binary_stl(path: Path, tris: list[Tri], header_text: str) -> None:
    hdr = header_text.encode("ascii", errors="ignore")[:80].ljust(80, b" ")
    buf = bytearray()
    buf.extend(hdr)
    buf.extend(struct.pack("<I", len(tris)))
    for a, b, c in tris:
        n = norm(cross(sub(b, a), sub(c, a)))
        buf.extend(struct.pack("<12fH", n[0], n[1], n[2], a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2], 0))
    path.write_bytes(bytes(buf))


def write_glb(path: Path, parts: list[tuple[str, list[Tri], list[float], float, float]]) -> None:
    """
    Write a valid glTF 2.0 binary (.glb) file with multiple PBR materials.
    Each part: (name, tris, baseColorFactor RGBA, metallicFactor, roughnessFactor).
    Converts CAD mm (Z-up) to glTF meters (Y-up) centered around origin.
    """
    scale = 0.001  # mm -> m
    # Compute global center for clean framing
    all_pts = [p for _, tris, _, _, _ in parts for t in tris for p in t]
    cx = 0.5 * (min(p[0] for p in all_pts) + max(p[0] for p in all_pts))
    cy = 0.5 * (min(p[1] for p in all_pts) + max(p[1] for p in all_pts))
    min_z = min(p[2] for p in all_pts)

    bin_chunks = bytearray()
    buffer_views = []
    accessors = []
    materials = []
    primitives = []

    def pad4(b: bytearray) -> None:
        rem = len(b) % 4
        if rem:
            b.extend(b"\x00" * (4 - rem))

    for mat_idx, (name, tris, rgba, metal, rough) in enumerate(parts):
        materials.append({
            "name": name,
            "pbrMetallicRoughness": {
                "baseColorFactor": rgba,
                "metallicFactor": metal,
                "roughnessFactor": rough,
            },
        })
        pos_bytes = bytearray()
        nrm_bytes = bytearray()
        mn = [1e9, 1e9, 1e9]
        mx = [-1e9, -1e9, -1e9]

        for a, b, c in tris:
            n_cad = norm(cross(sub(b, a), sub(c, a)))
            # CAD (x, y, z) -> glTF Y-up: (x - cx, z - min_z, y - cy)
            n_gltf = (n_cad[0], n_cad[2], n_cad[1])
            # Coordinate transform flips handedness (swap y<->z), so reverse tri winding (a, c, b)
            for p in (a, c, b):
                gx = (p[0] - cx) * scale
                gy = (p[2] - min_z) * scale
                gz = (p[1] - cy) * scale
                mn[0], mn[1], mn[2] = min(mn[0], gx), min(mn[1], gy), min(mn[2], gz)
                mx[0], mx[1], mx[2] = max(mx[0], gx), max(mx[1], gy), max(mx[2], gz)
                pos_bytes.extend(struct.pack("<3f", gx, gy, gz))
                nrm_bytes.extend(struct.pack("<3f", n_gltf[0], n_gltf[1], n_gltf[2]))

        vcount = len(tris) * 3
        pad4(bin_chunks)
        pos_off = len(bin_chunks)
        bin_chunks.extend(pos_bytes)
        pos_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": pos_off, "byteLength": len(pos_bytes), "target": 34962})
        pos_acc = len(accessors)
        accessors.append({
            "bufferView": pos_bv, "componentType": 5126, "count": vcount, "type": "VEC3",
            "min": [round(x, 6) for x in mn], "max": [round(x, 6) for x in mx],
        })

        pad4(bin_chunks)
        nrm_off = len(bin_chunks)
        bin_chunks.extend(nrm_bytes)
        nrm_bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": nrm_off, "byteLength": len(nrm_bytes), "target": 34962})
        nrm_acc = len(accessors)
        accessors.append({"bufferView": nrm_bv, "componentType": 5126, "count": vcount, "type": "VEC3"})

        primitives.append({"attributes": {"POSITION": pos_acc, "NORMAL": nrm_acc}, "material": mat_idx, "mode": 4})

    pad4(bin_chunks)
    gltf = {
        "asset": {"version": "2.0", "generator": "MacroDeck Enclosure Generator v1.0 (MIT)"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "MacroDeck", "mesh": 0}],
        "meshes": [{"name": "MacroDeckMesh", "primitives": primitives}],
        "materials": materials,
        "buffers": [{"byteLength": len(bin_chunks)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_chunks)
    out = bytearray()
    out.extend(struct.pack("<4sII", b"glTF", 2, total_len))
    out.extend(struct.pack("<I4s", len(json_bytes), b"JSON"))
    out.extend(json_bytes)
    out.extend(struct.pack("<I4s", len(bin_chunks), b"BIN\x00"))
    out.extend(bin_chunks)
    path.write_bytes(bytes(out))


def main() -> None:
    ENC_DIR.mkdir(parents=True, exist_ok=True)
    model = json.loads(BOARD_MODEL_PATH.read_text(encoding="utf-8"))
    bw = model["board"]["width_mm"]
    bh = model["board"]["height_mm"]

    plate_tris = generate_switch_plate(model)
    case_tris = generate_angled_case(model)

    write_binary_stl(ENC_DIR / "macrodeck_plate.stl", plate_tris, "MacroDeck v1.0 Switch Plate 1.5mm MIT")
    write_glb(ENC_DIR / "macrodeck_plate.glb", [("SwitchPlate", plate_tris, [0.18, 0.20, 0.24, 1.0], 0.65, 0.35)])

    write_binary_stl(ENC_DIR / "macrodeck_case_bottom.stl", case_tris, "MacroDeck v1.0 6-deg Angled Case MIT")
    write_glb(ENC_DIR / "macrodeck_case_bottom.glb", [("AngledCase", case_tris, [0.10, 0.11, 0.14, 1.0], 0.30, 0.55)])

    # Full multi-material 3D assembly preview for guild.vcorp.ai
    pcb_tris = tilt_tris(make_box_tris(0.0, 0.0, -4.2, bw, bh, -2.6), bh)
    plate_tilted = tilt_tris(plate_tris, bh, z_lift=-0.2)
    keycaps_tris: list[Tri] = []
    rgb_tris: list[Tri] = []
    for ky in model["key_grid"]["rows_y_mm"]:
        for kx in model["key_grid"]["cols_x_mm"]:
            keycaps_tris.extend(make_keycap_tris(kx, ky, 2.2))
            rgb_tris.extend(make_box_tris(kx - 7.8, ky - 7.8, 1.35, kx + 7.8, ky + 7.8, 2.15))
    knobs_tris: list[Tri] = []
    for enc in model["encoders"]:
        knobs_tris.extend(make_cylinder_tris(enc["x_mm"], enc["y_mm"], 1.5, 15.5, 7.5, segs=32))
    oled_bezel = tilt_tris(make_box_tris(38.0, 11.5, 0.8, 66.0, 22.5, 2.6), bh)
    oled_screen = tilt_tris(make_box_tris(39.5, 13.0, 2.6, 64.5, 21.0, 3.0), bh)

    write_glb(
        ENC_DIR / "macrodeck_assembly.glb",
        [
            ("AnodizedCase", case_tris, [0.09, 0.10, 0.13, 1.0], 0.55, 0.40),
            ("SwitchPlate", plate_tilted, [0.16, 0.18, 0.22, 1.0], 0.70, 0.30),
            ("MatteBlackPCB", pcb_tris, [0.05, 0.06, 0.07, 1.0], 0.15, 0.70),
            ("PBTKeycaps", tilt_tris(keycaps_tris, bh), [0.14, 0.16, 0.20, 1.0], 0.05, 0.65),
            ("RGBUnderglow", tilt_tris(rgb_tris, bh), [0.00, 0.85, 0.95, 1.0], 0.10, 0.20),
            ("AluminumKnobs", tilt_tris(knobs_tris, bh), [0.58, 0.62, 0.68, 1.0], 0.90, 0.22),
            ("OLEDBezel", oled_bezel, [0.04, 0.04, 0.05, 1.0], 0.10, 0.35),
            ("OLEDScreen", oled_screen, [0.08, 0.82, 0.96, 1.0], 0.05, 0.15),
        ],
    )
    print(f"Generated 3D enclosure meshes: plate={len(plate_tris)} tris, case={len(case_tris)} tris, assembly=8 materials.")


if __name__ == "__main__":
    main()
