#!/usr/bin/env python3
"""
Watertight 2-Manifold Mesh & GLB Integrity Verifier for KVM-Switch 2C Enclosure.
Checks:
  - Binary STL triangle count, zero degenerate triangles
  - Exact closed 2-manifold edge pairing (every undirected edge shared by 2 opposite half-edges)
  - Positive signed volume (outward normals)
  - Exact bounding box dimensions (mm)
  - Valid glTF 2.0 binary (.glb) header, JSON chunk, BIN chunk, and mesh/material counts
"""

from __future__ import annotations

import json
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path


def verify_stl(path: Path, expected_size: tuple[float, float, float]) -> dict:
    data = path.read_bytes()
    assert len(data) >= 84, f"{path.name}: STL too small"
    tri_count = struct.unpack_from("<I", data, 80)[0]
    assert len(data) == 84 + tri_count * 50, f"{path.name}: byte length mismatch"

    edge_counts: dict[tuple, int] = defaultdict(int)
    directed_edges: dict[tuple, int] = defaultdict(int)
    degenerate = 0
    signed_vol = 0.0
    bmin = [1e9, 1e9, 1e9]
    bmax = [-1e9, -1e9, -1e9]

    def q(v: tuple[float, float, float]) -> tuple[int, int, int]:
        return (round(v[0] * 10000), round(v[1] * 10000), round(v[2] * 10000))

    off = 84
    for _ in range(tri_count):
        vals = struct.unpack_from("<12fH", data, off)
        off += 50
        v0 = (vals[3], vals[4], vals[5])
        v1 = (vals[6], vals[7], vals[8])
        v2 = (vals[9], vals[10], vals[11])
        for v in (v0, v1, v2):
            for ax in range(3):
                bmin[ax] = min(bmin[ax], v[ax])
                bmax[ax] = max(bmax[ax], v[ax])
        # Area check
        ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
        vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
        cx, cy, cz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        if math.sqrt(cx * cx + cy * cy + cz * cz) < 1e-9:
            degenerate += 1
        # Signed volume contribution
        signed_vol += (
            v0[0] * (v1[1] * v2[2] - v1[2] * v2[1])
            - v0[1] * (v1[0] * v2[2] - v1[2] * v2[0])
            + v0[2] * (v1[0] * v2[1] - v1[1] * v2[0])
        ) / 6.0

        p0, p1, p2 = q(v0), q(v1), q(v2)
        for a, b in ((p0, p1), (p1, p2), (p2, p0)):
            edge_counts[(a, b) if a < b else (b, a)] += 1
            directed_edges[(a, b)] += 1

    non_manifold = sum(1 for c in edge_counts.values() if c != 2)
    winding_mismatch = sum(
        1 for (a, b), c in directed_edges.items() if c != 1 or directed_edges.get((b, a), 0) != 1
    )
    size = (round(bmax[0] - bmin[0], 3), round(bmax[1] - bmin[1], 3), round(bmax[2] - bmin[2], 3))

    ok = (
        degenerate == 0
        and non_manifold == 0
        and winding_mismatch == 0
        and signed_vol > 0.0
        and all(abs(size[i] - expected_size[i]) <= 0.05 for i in range(3))
    )
    return {
        "file": path.name,
        "ok": ok,
        "triangles": tri_count,
        "degenerate": degenerate,
        "non_manifold_edges": non_manifold,
        "winding_mismatches": winding_mismatch,
        "volume_cm3": round(signed_vol / 1000.0, 3),
        "bbox_mm": list(size),
        "expected_mm": list(expected_size),
    }


def verify_glb(path: Path) -> dict:
    data = path.read_bytes()
    magic, version, length = struct.unpack_from("<III", data, 0)
    assert magic == 0x46546C67, "Invalid GLB magic"
    assert version == 2, "GLB version != 2"
    assert length == len(data), "GLB total length mismatch"
    jlen, jtype = struct.unpack_from("<II", data, 12)
    assert jtype == 0x4E4F534A, "First chunk not JSON"
    gltf = json.loads(data[20 : 20 + jlen].decode("utf-8"))
    blen, btype = struct.unpack_from("<II", data, 20 + jlen)
    assert btype == 0x004E4942, "Second chunk not BIN"
    assert blen >= gltf["buffers"][0]["byteLength"], "BIN chunk smaller than buffer"
    return {
        "file": path.name,
        "ok": True,
        "size_bytes": len(data),
        "meshes": len(gltf["meshes"]),
        "materials": len(gltf["materials"]),
        "nodes": len(gltf["nodes"]),
    }


def main() -> int:
    root = Path(__file__).resolve().parent
    results = [
        verify_stl(root / "kvm_switch_2c_bottom_tray.stl", (108.0, 70.0, 14.0)),
        verify_stl(root / "kvm_switch_2c_top_shell.stl", (108.0, 70.0, 8.0)),
        verify_stl(root / "kvm_switch_2c_button_cap.stl", (23.6, 23.6, 12.6)),
        verify_stl(root / "kvm_switch_2c_assembly.stl", (108.0, 70.0, 24.6)),
    ]
    glb_res = verify_glb(root / "kvm_switch_2c_assembly.glb")
    all_ok = all(r["ok"] for r in results) and glb_res["ok"]
    print(json.dumps({"ok": all_ok, "stl": results, "glb": glb_res}, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
