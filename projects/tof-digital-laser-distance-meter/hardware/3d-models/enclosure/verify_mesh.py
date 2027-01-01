#!/usr/bin/env python3
"""Strict manifold, watertightness, volume, dimension, and glTF 2.0 verifier for LaserTape Mini."""

from __future__ import annotations

import json
import struct
import sys
from collections import Counter
from pathlib import Path

ENC_DIR = Path(__file__).resolve().parent


def read_binary_stl(path: Path) -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    data = path.read_bytes()
    tri_count = struct.unpack_from("<I", data, 80)[0]
    expected_len = 84 + tri_count * 50
    if len(data) != expected_len:
        raise ValueError(f"{path.name}: byte length {len(data)} != expected {expected_len}")

    vert_map: dict[tuple[float, float, float], int] = {}
    verts: list[tuple[float, float, float]] = []
    tris: list[tuple[int, int, int]] = []

    offset = 84
    for _ in range(tri_count):
        vals = struct.unpack_from("<12fH", data, offset)
        offset += 50
        tri_idx: list[int] = []
        for k in range(3):
            pt = (round(vals[3 + k * 3], 4), round(vals[4 + k * 3], 4), round(vals[5 + k * 3], 4))
            idx = vert_map.get(pt)
            if idx is None:
                idx = len(verts)
                vert_map[pt] = idx
                verts.append(pt)
            tri_idx.append(idx)
        tris.append((tri_idx[0], tri_idx[1], tri_idx[2]))
    return verts, tris


def analyze_stl(path: Path) -> dict:
    verts, tris = read_binary_stl(path)
    directed = Counter()
    signed_vol = 0.0
    for a, b, c in tris:
        for u, v in ((a, b), (b, c), (c, a)):
            directed[(u, v)] += 1
        p0, p1, p2 = verts[a], verts[b], verts[c]
        signed_vol += (
            p0[0] * (p1[1] * p2[2] - p1[2] * p2[1])
            + p0[1] * (p1[2] * p2[0] - p1[0] * p2[2])
            + p0[2] * (p1[0] * p2[1] - p1[1] * p2[0])
        ) / 6.0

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

    xs = [p[0] for p in verts]
    ys = [p[1] for p in verts]
    zs = [p[2] for p in verts]
    bbox = [
        round(max(xs) - min(xs), 3),
        round(max(ys) - min(ys), 3),
        round(max(zs) - min(zs), 3),
    ]
    return {
        "file": path.name,
        "vertices": len(verts),
        "triangles": len(tris),
        "boundary_edges": boundary,
        "non_manifold_edges": non_manifold,
        "watertight": boundary == 0 and non_manifold == 0,
        "volume_cm3": round(signed_vol / 1000.0, 3),
        "bbox_mm": bbox,
    }


def verify_glb(path: Path) -> dict:
    data = path.read_bytes()
    magic, version, total_len = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67 or version != 2 or total_len != len(data):
        raise ValueError(f"{path.name}: invalid glTF 2.0 header")
    json_len, json_type = struct.unpack_from("<II", data, 12)
    if json_type != 0x4E4F534A:
        raise ValueError(f"{path.name}: missing JSON chunk")
    gltf = json.loads(data[20 : 20 + json_len].decode("utf-8"))
    return {
        "file": path.name,
        "bytes": len(data),
        "gltf_version": gltf["asset"]["version"],
        "nodes": [n["name"] for n in gltf["nodes"]],
        "materials": len(gltf["materials"]),
        "meshes": len(gltf["meshes"]),
    }


def main() -> None:
    errors: list[str] = []
    stl_reports = []
    for fname in [
        "lasertape-mini-bottom.stl",
        "lasertape-mini-top.stl",
        "lasertape-mini-buttons.stl",
    ]:
        rep = analyze_stl(ENC_DIR / fname)
        stl_reports.append(rep)
        if not rep["watertight"]:
            errors.append(f"{fname}: not watertight (boundary={rep['boundary_edges']}, non_manifold={rep['non_manifold_edges']})")
        if rep["volume_cm3"] <= 0:
            errors.append(f"{fname}: non-positive volume ({rep['volume_cm3']} cm3)")

    # Verify outer dimensions of bottom + top assembly (88.0 x 42.0 x 16.5 mm)
    if stl_reports[0]["bbox_mm"] != [88.0, 42.0, 10.0]:
        errors.append(f"Bottom shell bbox mismatch: {stl_reports[0]['bbox_mm']}")
    if stl_reports[1]["bbox_mm"] != [88.0, 42.0, 6.5]:
        errors.append(f"Top shell bbox mismatch: {stl_reports[1]['bbox_mm']}")

    glb_report = verify_glb(ENC_DIR / "lasertape-mini-assembly.glb")
    if glb_report["meshes"] < 6:
        errors.append("GLB assembly missing expected sub-meshes")

    summary = {
        "ok": len(errors) == 0,
        "assembly_envelope_mm": [88.0, 42.0, 16.5],
        "stls": stl_reports,
        "glb": glb_report,
        "errors": errors,
    }
    print(json.dumps(summary, indent=2))
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
