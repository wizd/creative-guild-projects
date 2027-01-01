#!/usr/bin/env python3
"""Verify watertightness, 2-manifold topology, outward normals, bounding boxes, and GLB validity."""

from __future__ import annotations

import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STL_DIR = ROOT / "stl"
GLB_PATH = ROOT / "glb" / "fm_link_car_assembly.glb"


def quant(v: tuple[float, float, float]) -> tuple[int, int, int]:
    return (round(v[0] * 10000), round(v[1] * 10000), round(v[2] * 10000))


def verify_stl(path: Path, expected_dims: tuple[float, float, float], tol: float = 0.2) -> dict:
    data = path.read_bytes()
    if len(data) < 84:
        raise ValueError(f"{path.name}: file too short")
    tri_count = struct.unpack("<I", data[80:84])[0]
    expected_size = 84 + tri_count * 50
    if len(data) != expected_size:
        raise ValueError(f"{path.name}: size mismatch ({len(data)} != {expected_size})")

    directed_edges: Counter[tuple[tuple[int, int, int], tuple[int, int, int]]] = Counter()
    min_v = [math.inf, math.inf, math.inf]
    max_v = [-math.inf, -math.inf, -math.inf]
    signed_vol6 = 0.0
    degenerate = 0

    for i in range(tri_count):
        off = 84 + i * 50
        vals = struct.unpack("<12fH", data[off : off + 50])
        if any(not math.isfinite(x) for x in vals[:12]):
            raise ValueError(f"{path.name}: NaN/Inf at triangle {i}")
        a = (vals[3], vals[4], vals[5])
        b = (vals[6], vals[7], vals[8])
        c = (vals[9], vals[10], vals[11])
        for p in (a, b, c):
            for k in range(3):
                min_v[k] = min(min_v[k], p[k])
                max_v[k] = max(max_v[k], p[k])
        # Area check
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        cx, cy, cz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        if math.sqrt(cx * cx + cy * cy + cz * cz) < 1e-9:
            degenerate += 1
        # Signed volume * 6
        signed_vol6 += (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            + a[1] * (b[2] * c[0] - b[0] * c[2])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        )
        qa, qb, qc = quant(a), quant(b), quant(c)
        directed_edges[(qa, qb)] += 1
        directed_edges[(qb, qc)] += 1
        directed_edges[(qc, qa)] += 1

    boundary_edges = 0
    non_manifold_edges = 0
    for (u, v), cnt in directed_edges.items():
        if cnt != 1:
            non_manifold_edges += 1
        if directed_edges.get((v, u), 0) != cnt:
            boundary_edges += 1

    dims = tuple(round(max_v[k] - min_v[k], 3) for k in range(3))
    volume_cm3 = round(signed_vol6 / 6000.0, 3)

    errors: list[str] = []
    if degenerate > 0:
        errors.append(f"degenerate triangles: {degenerate}")
    if boundary_edges > 0:
        errors.append(f"open boundary edges: {boundary_edges}")
    if non_manifold_edges > 0:
        errors.append(f"non-manifold edges: {non_manifold_edges}")
    if volume_cm3 <= 0:
        errors.append(f"inverted normals / non-positive volume: {volume_cm3} cm3")
    for k, axis in enumerate(("X", "Y", "Z")):
        if abs(dims[k] - expected_dims[k]) > tol:
            errors.append(f"{axis} dimension {dims[k]}mm != expected {expected_dims[k]}mm")

    return {
        "file": path.name,
        "triangles": tri_count,
        "dims_mm": {"x": dims[0], "y": dims[1], "z": dims[2]},
        "volume_cm3": volume_cm3,
        "watertight": boundary_edges == 0 and non_manifold_edges == 0,
        "errors": errors,
    }


def verify_glb(path: Path) -> dict:
    raw = path.read_bytes()
    magic, version, length = struct.unpack("<4sII", raw[:12])
    if magic != b"glTF" or version != 2 or length != len(raw):
        raise ValueError(f"{path.name}: invalid GLB header")
    json_len, json_type = struct.unpack("<I4s", raw[12:20])
    if json_type != b"JSON":
        raise ValueError(f"{path.name}: missing JSON chunk")
    doc = json.loads(raw[20 : 20 + json_len].decode("utf-8"))
    bin_off = 20 + json_len
    bin_len, bin_type = struct.unpack("<I4s", raw[bin_off : bin_off + 8])
    if bin_type != b"BIN\x00" or bin_off + 8 + bin_len != len(raw):
        raise ValueError(f"{path.name}: invalid BIN chunk")
    return {
        "file": path.name,
        "size_bytes": len(raw),
        "meshes": [m["name"] for m in doc.get("meshes", [])],
        "materials": len(doc.get("materials", [])),
        "valid_gltf2": True,
    }


def main() -> int:
    specs = [
        ("fm_link_top_shell.stl", (78.0, 54.0, 14.0)),
        ("fm_link_bottom_shell.stl", (78.0, 54.0, 12.0)),
        ("fm_link_rotary_knob.stl", (24.0, 24.0, 14.0)),
        ("fm_link_vent_mag_mount.stl", (56.0, 38.0, 28.0)),
    ]
    results = [verify_stl(STL_DIR / name, dims) for name, dims in specs]
    glb_info = verify_glb(GLB_PATH)
    all_errors = [e for r in results for e in r["errors"]]
    summary = {
        "stl_parts": results,
        "glb_assembly": glb_info,
        "status": "PASS" if not all_errors else "FAIL",
    }
    print(json.dumps(summary, indent=2))
    return 0 if not all_errors else 1


if __name__ == "__main__":
    sys.exit(main())
