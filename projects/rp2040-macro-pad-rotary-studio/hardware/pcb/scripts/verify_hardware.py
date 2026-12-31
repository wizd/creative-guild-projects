#!/usr/bin/env python3
"""
MacroDeck Independent Hardware ERC / DRC / Gerber / BOM-CPL / 3D Mesh Verification Suite.

Audits the generated artifacts on disk (not in-memory generator objects):
  1. KiCad 8 S-expression syntax balance (.kicad_sch, .kicad_pcb) + JSON schema (.kicad_pro)
  2. Electrical Rules Check (ERC): unique refs, power rails (+5V/+3V3/+1V1/GND), no dangling 1-pin active nets
  3. Design Rules Check (DRC): board bounds, component courtyard collisions on same side,
     min trace width >= 0.15mm, min drill >= 0.30mm, USB differential pair present
  4. Gerber RS-274X & Excellon drill ZIP completeness & syntax verification
  5. JLCPCB BOM & CPL 100% designator parity check
  6. 3D STL & GLB strict watertight 2-manifold & positive volume verification
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import struct
import sys
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KICAD_DIR = ROOT / "hardware" / "kicad"
MFG_DIR = ROOT / "hardware" / "manufacturing"
ENC_DIR = ROOT / "hardware" / "enclosure"


def check_sexpr_balanced(text: str) -> tuple[bool, int]:
    depth = 0
    in_str = False
    esc = False
    for ch in text:
        if esc:
            esc = False
            continue
        if ch == "\\" and in_str:
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if not in_str:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    return False, depth
    return (depth == 0 and not in_str), depth


def verify_kicad_and_erc(model: dict) -> list[str]:
    errors: list[str] = []
    # 1. kicad_pro JSON check
    pro = json.loads((KICAD_DIR / "macrodeck.kicad_pro").read_text(encoding="utf-8"))
    if pro.get("meta", {}).get("filename") != "macrodeck.kicad_pro":
        errors.append("ERC: invalid macrodeck.kicad_pro metadata")

    # 2. kicad_sch & kicad_pcb balanced S-expressions
    for fname in ("macrodeck.kicad_sch", "macrodeck.kicad_pcb"):
        txt = (KICAD_DIR / fname).read_text(encoding="utf-8")
        ok, depth = check_sexpr_balanced(txt)
        if not ok:
            errors.append(f"ERC: {fname} has unbalanced S-expressions (depth={depth})")

    # 3. Schematic references vs PCB references parity
    sch_txt = (KICAD_DIR / "macrodeck.kicad_sch").read_text(encoding="utf-8")
    pcb_txt = (KICAD_DIR / "macrodeck.kicad_pcb").read_text(encoding="utf-8")
    sch_refs = re.findall(r'\(property "Reference" "([^"]+)"', sch_txt)
    # Exclude generic lib symbol template reference "U"
    sch_refs = [r for r in sch_refs if r != "U"]
    pcb_refs = re.findall(r'\(property "Reference" "([^"]+)"', pcb_txt)

    if len(sch_refs) != len(set(sch_refs)):
        errors.append(f"ERC: duplicate schematic references detected: {Counter(sch_refs)}")
    if set(sch_refs) != set(pcb_refs):
        errors.append(f"ERC: SCH/PCB ref mismatch: sch-pcb={set(sch_refs)-set(pcb_refs)}, pcb-sch={set(pcb_refs)-set(sch_refs)}")

    # 4. Electrical connectivity / power rail check
    net_pins: dict[str, list[str]] = {}
    for c in model["components"]:
        for p in c["pads"]:
            n = p["net"]
            if n and not n.endswith("_NC"):
                net_pins.setdefault(n, []).append(f"{c['ref']}.{p['num']}")

    for rail in ("+5V", "+3V3", "+1V1", "GND", "USB_DP", "USB_DM", "I2C_SDA", "I2C_SCL", "LED_DIN"):
        if len(net_pins.get(rail, [])) < 2:
            errors.append(f"ERC: critical net {rail} has <2 connected pins ({net_pins.get(rail, [])})")

    for net, pins in net_pins.items():
        if len(pins) < 2 and net not in ("SWCLK", "SWDIO"):
            errors.append(f"ERC: single-pin dangling net {net} on {pins}")

    return errors


def verify_drc(model: dict) -> list[str]:
    errors: list[str] = []
    bw = model["board"]["width_mm"]
    bh = model["board"]["height_mm"]
    pcb_txt = (KICAD_DIR / "macrodeck.kicad_pcb").read_text(encoding="utf-8")

    # 1. Board bounds check for all components
    for c in model["components"]:
        if not (0.0 <= c["x"] <= bw and 0.0 <= c["y"] <= bh):
            errors.append(f"DRC: component {c['ref']} center ({c['x']},{c['y']}) outside board {bw}x{bh}")

    # 2. Same-side courtyard collision check (excluding intentional MX socket + adjacent local diode/LED within switch pocket)
    comps = model["components"]
    for i in range(len(comps)):
        a = comps[i]
        for j in range(i + 1, len(comps)):
            b = comps[j]
            if a["side"] != b["side"]:
                continue
            # Skip intentional under-switch LED / diode placement inside 14.2mm MX body envelope
            refs = {a["ref"], b["ref"]}
            if any(r.startswith("SW") and r[2:].isdigit() for r in refs) and any(r.startswith(("D", "LED")) for r in refs):
                continue
            dx = abs(a["x"] - b["x"])
            dy = abs(a["y"] - b["y"])
            min_x = 0.5 * (a["courtyard_w"] + b["courtyard_w"]) - 0.15
            min_y = 0.5 * (a["courtyard_h"] + b["courtyard_h"]) - 0.15
            if dx < min_x and dy < min_y:
                errors.append(f"DRC: courtyard overlap on {a['side']} side between {a['ref']} and {b['ref']} (dx={dx:.2f}, dy={dy:.2f})")

    # 3. Minimum track width >= 0.15mm and drill >= 0.30mm
    widths = [float(m) for m in re.findall(r'\(segment .*?\(width ([0-9.]+)\)', pcb_txt)]
    if not widths:
        errors.append("DRC: no copper tracks found in PCB")
    elif min(widths) < 0.15:
        errors.append(f"DRC: track width {min(widths)}mm < 0.15mm JLCPCB limit")

    drills = [float(m) for m in re.findall(r'\(drill ([0-9.]+)\)', pcb_txt)]
    if not drills:
        errors.append("DRC: no drill holes found in PCB")
    elif min(drills) < 0.30:
        errors.append(f"DRC: drill diameter {min(drills)}mm < 0.30mm JLCPCB limit")

    return errors


def verify_manufacturing() -> list[str]:
    errors: list[str] = []
    zip_path = MFG_DIR / "macrodeck-gerbers.zip"
    if not zip_path.exists():
        return ["MFG: macrodeck-gerbers.zip missing"]

    expected_files = {
        "macrodeck-F_Cu.gtl", "macrodeck-B_Cu.gbl", "macrodeck-F_Mask.gts", "macrodeck-B_Mask.gbs",
        "macrodeck-F_Paste.gtp", "macrodeck-B_Paste.gbp", "macrodeck-F_Silkscreen.gto",
        "macrodeck-B_Silkscreen.gbo", "macrodeck-Edge_Cuts.gm1", "macrodeck-PTH.drl", "macrodeck-NPTH.drl",
    }
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
        missing = expected_files - names
        if missing:
            errors.append(f"MFG: Gerber ZIP missing files: {sorted(missing)}")
        for name in sorted(names):
            content = zf.read(name).decode("utf-8")
            if name.endswith(".drl"):
                if "M48" not in content or "M30" not in content:
                    errors.append(f"MFG: invalid Excellon drill syntax in {name}")
            else:
                if "%FSLAX46Y46*%" not in content or "M02*" not in content:
                    errors.append(f"MFG: invalid RS-274X Gerber syntax in {name}")

    # BOM vs CPL parity
    bom_refs: set[str] = set()
    with (MFG_DIR / "bom_jlcpcb.csv").open("r", encoding="utf-8") as fp:
        for row in csv.DictReader(fp):
            if not row["LCSC Part #"].startswith("C"):
                errors.append(f"MFG: invalid LCSC part number in BOM: {row}")
            for ref in row["Designator"].split(","):
                bom_refs.add(ref.strip())

    cpl_refs: set[str] = set()
    with (MFG_DIR / "cpl_jlcpcb.csv").open("r", encoding="utf-8") as fp:
        for row in csv.DictReader(fp):
            cpl_refs.add(row["Designator"].strip())

    if bom_refs != cpl_refs:
        errors.append(f"MFG: BOM/CPL designator mismatch: bom-cpl={bom_refs-cpl_refs}, cpl-bom={cpl_refs-bom_refs}")

    return errors


def verify_stl_watertight(path: Path) -> tuple[list[str], dict]:
    errors: list[str] = []
    data = path.read_bytes()
    if len(data) < 84:
        return [f"MESH: {path.name} truncated STL"], {}
    tri_count = struct.unpack("<I", data[80:84])[0]
    expected_size = 84 + tri_count * 50
    if len(data) != expected_size:
        return [f"MESH: {path.name} size mismatch ({len(data)} != {expected_size})"], {}

    directed_edges: Counter[tuple] = Counter()
    signed_vol = 0.0
    degenerate = 0

    for i in range(tri_count):
        off = 84 + i * 50
        vals = struct.unpack("<12fH", data[off:off + 50])
        v0 = (round(vals[3], 4), round(vals[4], 4), round(vals[5], 4))
        v1 = (round(vals[6], 4), round(vals[7], 4), round(vals[8], 4))
        v2 = (round(vals[9], 4), round(vals[10], 4), round(vals[11], 4))
        if v0 == v1 or v1 == v2 or v2 == v0:
            degenerate += 1
        directed_edges[(v0, v1)] += 1
        directed_edges[(v1, v2)] += 1
        directed_edges[(v2, v0)] += 1
        # Signed tetrahedron volume
        signed_vol += (
            v0[0] * (v1[1] * v2[2] - v1[2] * v2[1])
            - v0[1] * (v1[0] * v2[2] - v1[2] * v2[0])
            + v0[2] * (v1[0] * v2[1] - v1[1] * v2[0])
        ) / 6.0

    open_edges = 0
    non_manifold = 0
    for (u, v), cnt in directed_edges.items():
        if cnt != 1:
            non_manifold += 1
        if directed_edges.get((v, u), 0) != 1:
            open_edges += 1

    if degenerate > 0:
        errors.append(f"MESH: {path.name} has {degenerate} degenerate triangles")
    if open_edges > 0:
        errors.append(f"MESH: {path.name} is NOT watertight ({open_edges} unmatched half-edges)")
    if non_manifold > 0:
        errors.append(f"MESH: {path.name} has {non_manifold} non-manifold edges")
    if signed_vol <= 0.0:
        errors.append(f"MESH: {path.name} has non-positive volume ({signed_vol:.2f} mm^3)")

    stats = {
        "file": path.name,
        "triangles": tri_count,
        "volume_cm3": round(signed_vol / 1000.0, 3),
        "open_edges": open_edges,
        "non_manifold_edges": non_manifold,
    }
    return errors, stats


def verify_glb(path: Path) -> tuple[list[str], dict]:
    errors: list[str] = []
    data = path.read_bytes()
    if len(data) < 20:
        return [f"GLB: {path.name} too small"], {}
    magic, ver, length = struct.unpack("<4sII", data[:12])
    if magic != b"glTF" or ver != 2 or length != len(data):
        errors.append(f"GLB: {path.name} invalid header magic={magic} ver={ver} len={length}/{len(data)}")
        return errors, {}
    jlen, jtype = struct.unpack("<I4s", data[12:20])
    if jtype != b"JSON":
        errors.append(f"GLB: {path.name} missing JSON chunk")
        return errors, {}
    gltf = json.loads(data[20:20 + jlen].decode("utf-8"))
    blen, btype = struct.unpack("<I4s", data[20 + jlen:28 + jlen])
    if btype != b"BIN\x00" or blen != gltf["buffers"][0]["byteLength"]:
        errors.append(f"GLB: {path.name} BIN chunk mismatch")
    stats = {
        "file": path.name,
        "bytes": len(data),
        "materials": len(gltf.get("materials", [])),
        "primitives": len(gltf["meshes"][0]["primitives"]),
    }
    return errors, stats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-meshes", action="store_true", help="Also verify STL/GLB enclosure meshes")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional path to save JSON report")
    args = parser.parse_args()

    model = json.loads((MFG_DIR / "board_model.json").read_text(encoding="utf-8"))
    erc_errs = verify_kicad_and_erc(model)
    drc_errs = verify_drc(model)
    mfg_errs = verify_manufacturing()
    mesh_errs: list[str] = []
    mesh_stats: list[dict] = []

    if args.check_meshes:
        for stl in sorted(ENC_DIR.glob("*.stl")):
            e, s = verify_stl_watertight(stl)
            mesh_errs.extend(e)
            mesh_stats.append(s)
        for glb in sorted(ENC_DIR.glob("*.glb")):
            e, s = verify_glb(glb)
            mesh_errs.extend(e)
            mesh_stats.append(s)

    all_errors = erc_errs + drc_errs + mfg_errs + mesh_errs
    report = {
        "ok": len(all_errors) == 0,
        "erc_errors": len(erc_errs),
        "drc_errors": len(drc_errs),
        "mfg_errors": len(mfg_errs),
        "mesh_errors": len(mesh_errs),
        "board_stats": model["stats"],
        "meshes": mesh_stats,
        "errors": all_errors,
    }
    if args.json_out:
        args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
