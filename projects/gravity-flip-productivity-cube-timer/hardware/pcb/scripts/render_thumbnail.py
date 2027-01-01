#!/usr/bin/env python3
"""
StudyFocus Flip — Real 3D CAD Mesh Studio Renderer.

Loads the actual generated `hardware/cad/studyfocus-cube.glb` and renders a
2x-supersampled Phong-shaded 3/4 isometric studio PNG (`cube-render.png`) with
matte charcoal shell, anodized amber display ring, ivory engraved numerals,
and glowing 1.28" circular OLED countdown face.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw


def rot_x(deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=np.float64)


def rot_y(deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=np.float64)


def rot_z(deg: float) -> np.ndarray:
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=np.float64)


def render_cube_rgba(glb_path: Path, out_png: Path, size: int = 900) -> None:
    scene = trimesh.load(glb_path)

    # Camera rotation: show +Z circular OLED (front-left), +Y ("5" top), +X ("10" right)
    # First rotate around Y by -34 deg (brings +X into view on right), then around X by +26 deg (brings +Y into view on top)
    R = rot_x(26.0) @ rot_y(-34.0)

    # Light directions in view space (unit vectors pointing toward lights)
    key_light = np.array([-0.45, 0.72, 0.53], dtype=np.float64)
    key_light /= np.linalg.norm(key_light)
    fill_light = np.array([0.65, 0.25, 0.71], dtype=np.float64)
    fill_light /= np.linalg.norm(fill_light)
    rim_light = np.array([0.15, -0.55, 0.82], dtype=np.float64)
    rim_light /= np.linalg.norm(rim_light)
    view_dir = np.array([0.0, 0.0, 1.0], dtype=np.float64)

    # Material palette (base RGB, specular weight, shininess, ambient)
    mat_style = {
        "body": (np.array([42.0, 47.0, 55.0]), 0.18, 22.0, 0.30),
        "lid": (np.array([48.0, 53.0, 62.0]), 0.16, 20.0, 0.30),
        "bezel_ring": (np.array([238.0, 142.0, 42.0]), 0.55, 48.0, 0.35),
        "oled_lens": (np.array([12.0, 16.0, 22.0]), 0.80, 90.0, 0.45),
        "usbc_metal": (np.array([196.0, 204.0, 214.0]), 0.75, 64.0, 0.35),
        "inlays": (np.array([245.0, 241.0, 232.0]), 0.10, 14.0, 0.52),
    }

    # Supersample 2x for crisp anti-aliased edges
    ss = 2
    W = size * ss
    H = size * ss
    zbuf = np.full((H, W), -1e9, dtype=np.float32)
    color = np.zeros((H, W, 4), dtype=np.uint8)

    # Perspective camera parameters (model is in meters, +/-0.028m)
    cam_dist = 0.24
    focal = W * 2.55

    def project(pts3: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        z_cam = cam_dist - pts3[:, 2]
        sx = (pts3[:, 0] / z_cam) * focal + W * 0.5
        sy = (-pts3[:, 1] / z_cam) * focal + H * 0.5
        return sx, sy, pts3[:, 2]

    # Collect all triangles across scene geometries
    for name, geom in scene.geometry.items():
        base_rgb, spec_w, shininess, ambient = mat_style.get(
            name, (np.array([180.0, 180.0, 180.0]), 0.2, 24.0, 0.3)
        )
        verts = (geom.vertices @ R.T)
        faces = geom.faces
        v0 = verts[faces[:, 0]]
        v1 = verts[faces[:, 1]]
        v2 = verts[faces[:, 2]]

        normals = np.cross(v1 - v0, v2 - v0)
        nlen = np.linalg.norm(normals, axis=1, keepdims=True)
        valid = (nlen[:, 0] > 1e-12)
        v0, v1, v2, normals, nlen = v0[valid], v1[valid], v2[valid], normals[valid], nlen[valid]
        normals = normals / nlen

        # Backface culling in perspective space (eye at (0, 0, cam_dist))
        centers = (v0 + v1 + v2) / 3.0
        to_eye = np.array([0.0, 0.0, cam_dist]) - centers
        front = np.einsum("ij,ij->i", normals, to_eye) > 0.0
        v0, v1, v2, normals = v0[front], v1[front], v2[front], normals[front]

        # Project vertices
        x0, y0, z0 = project(v0)
        x1, y1, z1 = project(v1)
        x2, y2, z2 = project(v2)

        # Compute per-triangle Phong shading
        d_key = np.clip(normals @ key_light, 0.0, 1.0)
        d_fill = np.clip(normals @ fill_light, 0.0, 1.0)
        d_rim = np.clip(normals @ rim_light, 0.0, 1.0)

        half_key = key_light + view_dir
        half_key /= np.linalg.norm(half_key)
        spec = (np.clip(normals @ half_key, 0.0, 1.0) ** shininess) * spec_w

        # Slight warm/cool studio bounce tint
        shade = ambient + 0.72 * d_key + 0.28 * d_fill + 0.14 * d_rim
        tri_rgb = np.clip(
            base_rgb[None, :] * shade[:, None] + spec[:, None] * np.array([255.0, 248.0, 238.0])[None, :],
            0,
            255,
        ).astype(np.uint8)

        # Rasterize each triangle into z-buffer
        for i in range(len(v0)):
            ax, ay, az = x0[i], y0[i], z0[i]
            bx, by, bz = x1[i], y1[i], z1[i]
            cx, cy, cz = x2[i], y2[i], z2[i]

            minx = max(0, math.floor(min(ax, bx, cx)))
            maxx = min(W - 1, math.ceil(max(ax, bx, cx)))
            miny = max(0, math.floor(min(ay, by, cy)))
            maxy = min(H - 1, math.ceil(max(ay, by, cy)))
            if minx > maxx or miny > maxy:
                continue

            denom = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(denom) < 1e-6:
                continue

            xs = np.arange(minx, maxx + 1, dtype=np.float32) + 0.5
            ys = np.arange(miny, maxy + 1, dtype=np.float32) + 0.5
            gx, gy = np.meshgrid(xs, ys)

            w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / denom
            w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / denom
            w2 = 1.0 - w0 - w1

            inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not np.any(inside):
                continue

            z_interp = w0 * az + w1 * bz + w2 * cz
            sub_z = zbuf[miny : maxy + 1, minx : maxx + 1]
            mask = inside & (z_interp > sub_z)
            if np.any(mask):
                sub_z[mask] = z_interp[mask]
                sub_c = color[miny : maxy + 1, minx : maxx + 1]
                sub_c[mask, 0] = tri_rgb[i, 0]
                sub_c[mask, 1] = tri_rgb[i, 1]
                sub_c[mask, 2] = tri_rgb[i, 2]
                sub_c[mask, 3] = 255

    # Project crisp glowing circular OLED progress arc & "25:00" onto the +Z OLED plane (z = +0.0273m)
    oled_tex_size = 512
    oled_img = Image.new("RGBA", (oled_tex_size, oled_tex_size), (0, 0, 0, 0))
    od = ImageDraw.Draw(oled_img)
    oled_tex_size // 2
    # Background dark OLED circle
    od.ellipse((14, 14, oled_tex_size - 14, oled_tex_size - 14), fill=(11, 15, 22, 255))
    # Subtle track ring
    od.arc((36, 36, oled_tex_size - 36, oled_tex_size - 36), 0, 360, fill=(35, 45, 62, 255), width=22)
    # Glowing amber 75% focus progress ring
    od.arc((36, 36, oled_tex_size - 36, oled_tex_size - 36), -90, 185, fill=(242, 150, 48, 255), width=22)
    # Crisp geometric vector "25:00" + "FOCUS" bar inside OLED (font-independent sharp strokes)
    digits = {
        "2": [[(0.05, 0.05), (0.95, 0.05), (0.95, 0.48), (0.05, 0.52), (0.05, 0.95), (0.95, 0.95)]],
        "5": [[(0.95, 0.05), (0.05, 0.05), (0.05, 0.48), (0.95, 0.48), (0.95, 0.95), (0.05, 0.95)]],
        "0": [[(0.08, 0.05), (0.92, 0.05), (0.92, 0.95), (0.08, 0.95), (0.08, 0.05)]],
    }
    x_cursor = 92
    dw, dh = 54, 108
    y_top = 198
    for ch in "25:00":
        if ch == ":":
            od.ellipse((x_cursor + 6, y_top + 26, x_cursor + 20, y_top + 40), fill=(242, 150, 48, 255))
            od.ellipse((x_cursor + 6, y_top + 70, x_cursor + 20, y_top + 84), fill=(242, 150, 48, 255))
            x_cursor += 32
        else:
            for stroke in digits[ch]:
                pts = [(x_cursor + px * dw, y_top + py * dh) for px, py in stroke]
                od.line(pts, fill=(248, 250, 252, 255), width=15, joint="curve")
            x_cursor += dw + 18
    # Small status accent pill below countdown
    od.rounded_rectangle((176, 342, 336, 372), radius=15, fill=(242, 150, 48, 48), outline=(242, 150, 48, 220), width=3)
    od.ellipse((202, 351, 214, 363), fill=(16, 185, 129, 255))
    od.line([(228, 357), (310, 357)], fill=(226, 232, 240, 220), width=6)

    # Map OLED texture onto the +Z disk (radius 0.0158m at z = 0.0273m) using homography-free pixel sampling
    # Inverse project pixels inside bounding box of projected OLED circle
    r_oled = 0.0158
    z_oled = 0.02725
    ring_pts = np.array([
        [r_oled * math.cos(t), r_oled * math.sin(t), z_oled]
        for t in np.linspace(0, 2 * math.pi, 32, endpoint=False)
    ])
    rx, ry, _ = project(ring_pts @ R.T)
    minx = max(0, math.floor(rx.min()) - 2)
    maxx = min(W - 1, math.ceil(rx.max()) + 2)
    miny = max(0, math.floor(ry.min()) - 2)
    maxy = min(H - 1, math.ceil(ry.max()) + 2)

    # Plane in view space: n_view = R @ [0,0,1], p0_view = R @ [0,0,z_oled]
    n_v = R @ np.array([0.0, 0.0, 1.0])
    p0_v = R @ np.array([0.0, 0.0, z_oled])
    eye = np.array([0.0, 0.0, cam_dist])
    oled_arr = np.asarray(oled_img)

    xs = (np.arange(minx, maxx + 1, dtype=np.float64) + 0.5 - W * 0.5) / focal
    ys = -((np.arange(miny, maxy + 1, dtype=np.float64) + 0.5 - H * 0.5) / focal)
    gx, gy = np.meshgrid(xs, ys)
    # Ray direction from eye: (gx, gy, -1)
    rdx, rdy, rdz = gx, gy, -np.ones_like(gx)
    denom = rdx * n_v[0] + rdy * n_v[1] + rdz * n_v[2]
    num = np.dot(p0_v - eye, n_v)
    t = num / denom
    hit_x = eye[0] + t * rdx
    hit_y = eye[1] + t * rdy
    hit_z = eye[2] + t * rdz

    # Transform back to local cube coordinates via R.T
    # local_u = (R.T @ hit)_x, local_v = (R.T @ hit)_y
    local_u = R[0, 0] * hit_x + R[1, 0] * hit_y + R[2, 0] * hit_z
    local_v = R[0, 1] * hit_x + R[1, 1] * hit_y + R[2, 1] * hit_z
    dist_sq = local_u * local_u + local_v * local_v
    in_disk = dist_sq <= (r_oled * r_oled)

    tu = np.clip(((local_u / r_oled) * 0.5 + 0.5) * (oled_tex_size - 1), 0, oled_tex_size - 1).astype(np.int32)
    tv = np.clip(((-local_v / r_oled) * 0.5 + 0.5) * (oled_tex_size - 1), 0, oled_tex_size - 1).astype(np.int32)

    sub_c = color[miny : maxy + 1, minx : maxx + 1]
    sampled = oled_arr[tv, tu]
    blend_mask = in_disk & (sampled[:, :, 3] > 20)
    sub_c[blend_mask, :3] = sampled[blend_mask, :3]
    sub_c[blend_mask, 3] = 255

    # Downsample 2x with Lanczos for smooth anti-aliased studio render
    img_hi = Image.fromarray(color, mode="RGBA")
    img_out = img_hi.resize((size, size), Image.Resampling.LANCZOS)

    # Subtle glass sheen over OLED
    img_out.save(out_png)
    print(f"Rendered 3D CAD cube studio PNG: {out_png} ({size}x{size})")


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    glb_path = repo_root / "hardware" / "cad" / "studyfocus-cube.glb"
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else repo_root / "hardware" / "cad" / "cube-render.png"
    render_cube_rgba(glb_path, out_png, size=900)
    return 0


if __name__ == "__main__":
    sys.exit(main())
