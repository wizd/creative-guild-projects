#!/usr/bin/env python3
"""KiCad 8 Schematic S-Expression Validator, ERC/Connectivity Checker,
BOM Cross-Checker, and SVG Preview Renderer for GUILD 16.
"""
from __future__ import annotations

import csv
import html
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


# ----------------------------------------------------------------------
# Strict S-expression parser for KiCad 8 .kicad_sch files
# ----------------------------------------------------------------------
def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
        elif c in ("(", ")"):
            tokens.append(c)
            i += 1
        elif c == '"':
            j = i + 1
            buf = ['"']
            while j < n:
                ch = text[j]
                if ch == "\\" and j + 1 < n:
                    buf.append(text[j + 1])
                    j += 2
                elif ch == '"':
                    buf.append('"')
                    j += 1
                    break
                else:
                    buf.append(ch)
                    j += 1
            tokens.append("".join(buf))
            i = j
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in ("(", ")"):
                j += 1
            tokens.append(text[i:j])
            i = j
    return tokens


def parse_sexpr(tokens: list[str]) -> Any:
    stack: list[list[Any]] = [[]]
    for tok in tokens:
        if tok == "(":
            node: list[Any] = []
            stack[-1].append(node)
            stack.append(node)
        elif tok == ")":
            if len(stack) == 1:
                raise ValueError("Unexpected closing parenthesis ')'")
            stack.pop()
        else:
            if tok.startswith('"') and tok.endswith('"'):
                stack[-1].append(tok[1:-1])
            else:
                stack[-1].append(tok)
    if len(stack) != 1:
        raise ValueError("Unclosed '(' in S-expression")
    if len(stack[0]) != 1:
        raise ValueError("Expected single top-level S-expression")
    return stack[0][0]


def find_children(node: list[Any], tag: str) -> list[list[Any]]:
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == tag]


def find_one(node: list[Any], tag: str) -> list[Any] | None:
    for c in node[1:]:
        if isinstance(c, list) and c and c[0] == tag:
            return c
    return None


def get_prop(node: list[Any], prop_name: str) -> str:
    for p in find_children(node, "property"):
        if len(p) >= 3 and p[1] == prop_name:
            return str(p[2])
    return ""


def r2(v: float) -> float:
    return round(float(v), 2)


def pt_key(x: float, y: float) -> tuple[int, int]:
    return (round(x * 100), round(y * 100))


def on_segment(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> bool:
    if min(x1, x2) - 0.05 <= px <= max(x1, x2) + 0.05 and min(y1, y2) - 0.05 <= py <= max(y1, y2) + 0.05:
        cross = abs((px - x1) * (y2 - y1) - (py - y1) * (x2 - x1))
        return cross < 0.05
    return False


def validate_and_render(sch_path: Path, bom_path: Path, svg_out: Path) -> int:
    text = sch_path.read_text(encoding="utf-8")
    root = parse_sexpr(tokenize(text))
    errors: list[str] = []

    if root[0] != "kicad_sch":
        errors.append(f"Root tag is '{root[0]}', expected 'kicad_sch'")
    ver_node = find_one(root, "version")
    if not ver_node or ver_node[1] != "20231120":
        errors.append(f"Unexpected KiCad version: {ver_node}")

    # Parse lib_symbols
    lib_syms: dict[str, dict[str, Any]] = {}
    lib_node = find_one(root, "lib_symbols")
    if not lib_node:
        errors.append("Missing (lib_symbols ...)")
        return 1

    for sym in find_children(lib_node, "symbol"):
        lib_id = sym[1]
        is_power = find_one(sym, "power") is not None
        pins: list[dict[str, Any]] = []
        rects: list[tuple[float, float, float, float, str]] = []
        polys: list[list[tuple[float, float]]] = []
        for sub in find_children(sym, "symbol"):
            for pin in find_children(sub, "pin"):
                ptype = pin[1]
                at = find_one(pin, "at")
                length_n = find_one(pin, "length")
                name_n = find_one(pin, "name")
                num_n = find_one(pin, "number")
                pins.append({
                    "type": ptype,
                    "x": float(at[1]),
                    "y": float(at[2]),
                    "angle": float(at[3]) if len(at) > 3 else 0.0,
                    "length": float(length_n[1]) if length_n else 0.0,
                    "name": name_n[1] if name_n else "",
                    "num": num_n[1] if num_n else "",
                })
            for rect in find_children(sub, "rectangle"):
                st = find_one(rect, "start")
                en = find_one(rect, "end")
                fl = find_one(rect, "fill")
                ftype = find_one(fl, "type")[1] if fl and find_one(fl, "type") else "none"
                rects.append((float(st[1]), float(st[2]), float(en[1]), float(en[2]), ftype))
            for pl in find_children(sub, "polyline"):
                pts_n = find_one(pl, "pts")
                if pts_n:
                    polys.append([(float(p[1]), float(p[2])) for p in find_children(pts_n, "xy")])
        lib_syms[lib_id] = {"is_power": is_power, "pins": pins, "rects": rects, "polys": polys}

    # Parse placed symbols, wires, junctions, global labels, graphics
    placed_syms: list[dict[str, Any]] = []
    seen_uuids: set[str] = set()
    bom_refs: dict[str, dict[str, str]] = {}

    def check_uuid(node: list[Any], kind: str) -> None:
        u = find_one(node, "uuid")
        if not u:
            errors.append(f"Missing UUID on {kind}")
            return
        if u[1] in seen_uuids:
            errors.append(f"Duplicate UUID {u[1]} on {kind}")
        seen_uuids.add(u[1])

    check_uuid(root, "kicad_sch")

    for sym in find_children(root, "symbol"):
        check_uuid(sym, "symbol")
        lib_id = find_one(sym, "lib_id")[1]
        at = find_one(sym, "at")
        sx, sy, srot = float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0
        ref = get_prop(sym, "Reference")
        val = get_prop(sym, "Value")
        fp = get_prop(sym, "Footprint")
        lcsc = get_prop(sym, "LCSC")
        in_bom = (find_one(sym, "in_bom") or ["", "yes"])[1] == "yes"

        if lib_id not in lib_syms:
            errors.append(f"Symbol {ref} references undefined lib_id '{lib_id}'")
            continue

        if in_bom and not ref.startswith("#"):
            if ref in bom_refs:
                errors.append(f"Duplicate Reference Designator: {ref}")
            if not fp:
                errors.append(f"Component {ref} ({val}) missing Footprint")
            if not lcsc:
                errors.append(f"Component {ref} ({val}) missing LCSC part number")
            bom_refs[ref] = {"val": val, "fp": fp, "lcsc": lcsc}

        world_pins = []
        rad = math.radians(srot)
        cos_a, sin_a = math.cos(rad), math.sin(rad)
        for p in lib_syms[lib_id]["pins"]:
            # KiCad schematic coordinates: symbol Y+ is upward, sheet Y+ is downward
            lx, ly = p["x"], p["y"]
            rx = lx * cos_a - ly * sin_a
            ry = lx * sin_a + ly * cos_a
            wx, wy = r2(sx + rx), r2(sy - ry)
            world_pins.append({**p, "wx": wx, "wy": wy})

        placed_syms.append({
            "lib_id": lib_id, "ref": ref, "val": val, "x": sx, "y": sy, "rot": srot,
            "in_bom": in_bom, "is_power": lib_syms[lib_id]["is_power"], "pins": world_pins,
        })

    wires: list[tuple[float, float, float, float]] = []
    for w in find_children(root, "wire"):
        check_uuid(w, "wire")
        pts = find_children(find_one(w, "pts"), "xy")
        x1, y1 = r2(float(pts[0][1])), r2(float(pts[0][2]))
        x2, y2 = r2(float(pts[1][1])), r2(float(pts[1][2]))
        wires.append((x1, y1, x2, y2))

    junctions: list[tuple[float, float]] = []
    for j in find_children(root, "junction"):
        check_uuid(j, "junction")
        at = find_one(j, "at")
        junctions.append((r2(float(at[1])), r2(float(at[2]))))

    labels: list[dict[str, Any]] = []
    for gl in find_children(root, "global_label"):
        check_uuid(gl, "global_label")
        at = find_one(gl, "at")
        labels.append({
            "name": gl[1],
            "x": r2(float(at[1])),
            "y": r2(float(at[2])),
            "angle": float(at[3]) if len(at) > 3 else 0.0,
        })

    # ------------------------------------------------------------------
    # Connectivity & Electrical Rule Check (ERC)
    # ------------------------------------------------------------------
    point_deg: dict[tuple[int, int], int] = defaultdict(int)
    pin_points: dict[tuple[int, int], list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    label_points: dict[tuple[int, int], list[str]] = defaultdict(list)

    for s in placed_syms:
        for p in s["pins"]:
            k = pt_key(p["wx"], p["wy"])
            pin_points[k].append((s["ref"], p))
            point_deg[k] += 1

    for lb in labels:
        k = pt_key(lb["x"], lb["y"])
        label_points[k].append(lb["name"])
        point_deg[k] += 1

    for x1, y1, x2, y2 in wires:
        point_deg[pt_key(x1, y1)] += 1
        point_deg[pt_key(x2, y2)] += 1

    # Check floating wire endpoints (degree 1 and not landing on another wire via junction)
    for idx, (x1, y1, x2, y2) in enumerate(wires):
        for ex, ey in ((x1, y1), (x2, y2)):
            k = pt_key(ex, ey)
            if point_deg[k] < 2:
                # Check if it T-connects onto another wire
                on_other = any(
                    oi != idx and on_segment(ex, ey, ox1, oy1, ox2, oy2)
                    for oi, (ox1, oy1, ox2, oy2) in enumerate(wires)
                )
                if not on_other:
                    errors.append(f"Floating wire endpoint at ({ex}, {ey})")

    # Check every symbol pin is connected to at least 1 other pin, wire, or label
    for s in placed_syms:
        for p in s["pins"]:
            k = pt_key(p["wx"], p["wy"])
            if point_deg[k] < 2:
                on_wire = any(on_segment(p["wx"], p["wy"], x1, y1, x2, y2) for x1, y1, x2, y2 in wires)
                if not on_wire:
                    errors.append(f"Unconnected pin: {s['ref']} pin {p['num']} ({p['name']}) at ({p['wx']}, {p['wy']})")

    # Check every global label appears >= 2 times (no orphan net labels)
    lbl_counts: dict[str, int] = defaultdict(int)
    for lb in labels:
        lbl_counts[lb["name"]] += 1
    for lname, cnt in lbl_counts.items():
        if cnt < 2:
            errors.append(f"Orphan global label '{lname}' (only {cnt} occurrence)")

    # Build Union-Find net connectivity to verify power nets have drivers / PWR_FLAG
    parent: dict[str, str] = {}

    def find(a: str) -> str:
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for idx, (x1, y1, x2, y2) in enumerate(wires):
        k1, k2 = f"pt:{pt_key(x1, y1)}", f"pt:{pt_key(x2, y2)}"
        union(k1, k2)
        for jx, jy in junctions:
            if on_segment(jx, jy, x1, y1, x2, y2):
                union(k1, f"pt:{pt_key(jx, jy)}")
        for k in pin_points:
            px, py = k[0] / 100.0, k[1] / 100.0
            if on_segment(px, py, x1, y1, x2, y2):
                union(k1, f"pt:{k}")

    # Connect matching global labels and matching power symbols
    for lb in labels:
        union(f"pt:{pt_key(lb['x'], lb['y'])}", f"gl:{lb['name']}")
    for s in placed_syms:
        if s["is_power"] and s["val"] != "PWR_FLAG":
            p = s["pins"][0]
            union(f"pt:{pt_key(p['wx'], p['wy'])}", f"pwr:{s['val']}")

    # Check every power rail (+5V_IN, +5V, +3V3, VBUS_USB, GND) has a power_out driver
    net_pin_types: dict[str, set[str]] = defaultdict(set)
    for s in placed_syms:
        for p in s["pins"]:
            net_id = find(f"pt:{pt_key(p['wx'], p['wy'])}")
            net_pin_types[net_id].add(p["type"])

    for pwr_rail in ("+5V_IN", "+5V", "+3V3", "VBUS_USB", "GND"):
        nid = find(f"pwr:{pwr_rail}")
        if "power_out" not in net_pin_types[nid]:
            errors.append(f"ERC power_pin_not_driven: power rail '{pwr_rail}' lacks power_out / PWR_FLAG")

    # Cross-check BOM.csv if present
    bom_checked = 0
    if bom_path.exists():
        csv_refs: set[str] = set()
        with bom_path.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("Category", "").strip() == "PCB":
                    for ref in [r.strip() for r in row["Designators"].split(",") if r.strip()]:
                        csv_refs.add(ref)
        missing_in_bom = sorted(set(bom_refs.keys()) - csv_refs)
        extra_in_bom = sorted(csv_refs - set(bom_refs.keys()))
        if missing_in_bom:
            errors.append(f"Schematic components missing from BOM.csv: {missing_in_bom}")
        if extra_in_bom:
            errors.append(f"BOM.csv PCB components not in schematic: {extra_in_bom}")
        bom_checked = len(csv_refs)

    # ------------------------------------------------------------------
    # Render SVG Preview directly from parsed KiCad schematic geometry
    # ------------------------------------------------------------------
    svg_lines: list[str] = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 297" width="1680" height="1188">',
        '  <style>',
        '    .bg { fill: #f8fafc; }',
        '    .border { fill: none; stroke: #1e293b; stroke-width: 0.6; }',
        '    .sec-box { fill: #ffffff; fill-opacity: 0.7; stroke: #2563eb; stroke-width: 0.35; stroke-dasharray: 2 1.5; }',
        '    .sec-title { font-family: sans-serif; font-size: 3.0px; font-weight: bold; fill: #1e3a5f; }',
        '    .wire { stroke: #047857; stroke-width: 0.42; stroke-linecap: round; }',
        '    .junc { fill: #047857; }',
        '    .sym-body { fill: #fef9c3; stroke: #991b1b; stroke-width: 0.38; }',
        '    .sym-line { fill: none; stroke: #991b1b; stroke-width: 0.38; }',
        '    .pin { stroke: #991b1b; stroke-width: 0.32; }',
        '    .pin-lbl { font-family: monospace; font-size: 1.65px; fill: #0f766e; }',
        '    .ref { font-family: sans-serif; font-size: 2.2px; font-weight: bold; fill: #0f172a; }',
        '    .val { font-family: sans-serif; font-size: 1.9px; fill: #334155; }',
        '    .glbl { font-family: monospace; font-size: 2.0px; font-weight: bold; fill: #b45309; }',
        '    .pwr { font-family: monospace; font-size: 1.9px; font-weight: bold; fill: #dc2626; }',
        '    .note { font-family: sans-serif; font-size: 2.1px; fill: #475569; }',
        '    .tb-title { font-family: sans-serif; font-size: 3.6px; font-weight: bold; fill: #0f172a; }',
        '    .tb-sub { font-family: sans-serif; font-size: 2.2px; fill: #334155; }',
        '  </style>',
        '  <rect class="bg" x="0" y="0" width="420" height="297"/>',
        '  <rect class="border" x="8" y="8" width="404" height="281"/>',
    ]

    # Graphic section boxes
    for rect in find_children(root, "rectangle"):
        st, en = find_one(rect, "start"), find_one(rect, "end")
        x1, y1, x2, y2 = float(st[1]), float(st[2]), float(en[1]), float(en[2])
        svg_lines.append(f'  <rect class="sec-box" x="{min(x1,x2)}" y="{min(y1,y2)}" width="{abs(x2-x1)}" height="{abs(y2-y1)}" rx="1.5"/>')

    # Graphic texts
    for txt in find_children(root, "text"):
        at = find_one(txt, "at")
        tx, ty = float(at[1]), float(at[2])
        content = html.escape(txt[1])
        cls = "sec-title" if "1. " in content or "2. " in content or "3. " in content or "4. " in content else "note"
        svg_lines.append(f'  <text class="{cls}" x="{tx}" y="{ty}">{content}</text>')

    # Wires
    for x1, y1, x2, y2 in wires:
        svg_lines.append(f'  <line class="wire" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"/>')

    # Placed symbols
    for s in placed_syms:
        ls = lib_syms[s["lib_id"]]
        sx, sy = s["x"], s["y"]
        for rx1, ry1, rx2, ry2, ftype in ls["rects"]:
            wx1, wy1 = sx + rx1, sy - ry1
            wx2, wy2 = sx + rx2, sy - ry2
            svg_lines.append(
                f'  <rect class="sym-body" x="{min(wx1,wx2):.2f}" y="{min(wy1,wy2):.2f}" '
                f'width="{abs(wx2-wx1):.2f}" height="{abs(wy2-wy1):.2f}"/>'
            )
        for poly in ls["polys"]:
            pts_s = " ".join(f"{sx + px:.2f},{sy - py:.2f}" for px, py in poly)
            svg_lines.append(f'  <polyline class="sym-line" points="{pts_s}"/>')
        for p in s["pins"]:
            rad = math.radians(p["angle"])
            ex = p["wx"] + math.cos(rad) * p["length"]
            ey = p["wy"] - math.sin(rad) * p["length"]
            if p["length"] > 0:
                svg_lines.append(f'  <line class="pin" x1="{p["wx"]:.2f}" y1="{p["wy"]:.2f}" x2="{ex:.2f}" y2="{ey:.2f}"/>')
                if p["name"] not in ("~", "") and not s["is_power"]:
                    anchor = "start" if abs(p["angle"]) < 45 else ("end" if abs(p["angle"] - 180) < 45 else "middle")
                    ox = 0.8 if anchor == "start" else (-0.8 if anchor == "end" else 0.0)
                    oy = 0.6 if anchor in ("start", "end") else (-0.8 if p["angle"] == 90 else 1.8)
                    svg_lines.append(
                        f'  <text class="pin-lbl" x="{ex + ox:.2f}" y="{ey + oy:.2f}" text-anchor="{anchor}">{html.escape(p["name"])}</text>'
                    )

        if s["is_power"]:
            if s["val"] == "PWR_FLAG":
                continue
            py_off = 4.2 if s["val"] == "GND" else -2.2
            svg_lines.append(f'  <text class="pwr" x="{sx:.2f}" y="{sy + py_off:.2f}" text-anchor="middle">{html.escape(s["val"])}</text>')
        else:
            if s["lib_id"] == "RF_Module:ESP32-S3-WROOM-1":
                svg_lines.append(f'  <text class="ref" x="{sx:.2f}" y="{sy - 16.5:.2f}" text-anchor="middle">{html.escape(s["ref"])}</text>')
                svg_lines.append(f'  <text class="val" x="{sx:.2f}" y="{sy + 18.0:.2f}" text-anchor="middle">{html.escape(s["val"])}</text>')
            elif s["lib_id"] in ("Device:C", "Device:C_Polarized", "Device:R_V", "Device:D_TVS", "Device:LED", "Switch:SW_Push"):
                svg_lines.append(f'  <text class="ref" x="{sx + 2.6:.2f}" y="{sy - 0.8:.2f}">{html.escape(s["ref"])}</text>')
                svg_lines.append(f'  <text class="val" x="{sx + 2.6:.2f}" y="{sy + 1.8:.2f}">{html.escape(s["val"])}</text>')
            elif s["lib_id"].startswith(("Regulator_Linear:", "74xGxx:", "Power_Protection:", "Connector")):
                svg_lines.append(f'  <text class="ref" x="{sx:.2f}" y="{sy - 9.0:.2f}" text-anchor="middle">{html.escape(s["ref"])}</text>')
                svg_lines.append(f'  <text class="val" x="{sx:.2f}" y="{sy + 10.5:.2f}" text-anchor="middle">{html.escape(s["val"])}</text>')
            else:
                svg_lines.append(f'  <text class="ref" x="{sx:.2f}" y="{sy - 2.3:.2f}" text-anchor="middle">{html.escape(s["ref"])}</text>')
                svg_lines.append(f'  <text class="val" x="{sx:.2f}" y="{sy + 3.8:.2f}" text-anchor="middle">{html.escape(s["val"])}</text>')

    # Junctions
    for jx, jy in junctions:
        svg_lines.append(f'  <circle class="junc" cx="{jx:.2f}" cy="{jy:.2f}" r="0.8"/>')

    # Global labels
    for lb in labels:
        anchor = "end" if abs(lb["angle"] - 180) < 1 else "start"
        dx = -1.2 if anchor == "end" else 1.2
        svg_lines.append(f'  <rect x="{lb["x"] + (dx - 16 if anchor == "end" else 0.5):.2f}" y="{lb["y"] - 1.5:.2f}" width="16.5" height="3.0" rx="0.6" fill="#fef3c7" stroke="#d97706" stroke-width="0.25"/>')
        svg_lines.append(f'  <text class="glbl" x="{lb["x"] + dx:.2f}" y="{lb["y"] + 0.7:.2f}" text-anchor="{anchor}">{html.escape(lb["name"])}</text>')

    # Title block (bottom-right A3 standard corner)
    svg_lines.extend([
        '  <rect x="260" y="253" width="152" height="36" fill="#ffffff" stroke="#1e293b" stroke-width="0.5"/>',
        '  <line x1="260" y1="266" x2="412" y2="266" stroke="#1e293b" stroke-width="0.3"/>',
        '  <line x1="260" y1="277" x2="412" y2="277" stroke="#1e293b" stroke-width="0.3"/>',
        '  <text class="tb-title" x="264" y="261">GUILD 16 - ESP32-S3 WiFi Pixel Clock Controller</text>',
        '  <text class="tb-sub" x="264" y="272">Maker Guild #23 | ESP32-S3-WROOM-1 + SN74AHCT1G125 + 16x16 WS2812B</text>',
        '  <text class="tb-sub" x="264" y="284">Rev 1.0 | 2026-12-31 | MIT License | Sheet 1/1 (A3) | KiCad 8 Format</text>',
        '</svg>',
    ])

    svg_out.write_text("\n".join(svg_lines), encoding="utf-8")

    print(f"Parsed KiCad 8 schematic: {sch_path.name}")
    print(f"  Symbols (BOM components): {len(bom_refs)}")
    print(f"  Power/Flag symbols:       {sum(1 for s in placed_syms if s['is_power'])}")
    print(f"  Wires:                    {len(wires)}")
    print(f"  Junctions:                {len(junctions)}")
    print(f"  Global labels:            {len(labels)} ({len(lbl_counts)} unique nets)")
    print(f"  BOM.csv PCB cross-check:  {bom_checked} designators")
    print(f"  SVG preview written:      {svg_out}")

    if errors:
        print("\nVALIDATION FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("\nKICAD SCHEMATIC VALIDATION PASSED: 0 errors, 0 floating wires, 0 unconnected pins, 0 ERC power errors.")
    return 0


def main() -> int:
    repo = Path(__file__).resolve().parent.parent
    sch = repo / "hardware" / "kicad" / "guild16_clock.kicad_sch"
    bom = repo / "hardware" / "bom" / "BOM.csv"
    svg = repo / "hardware" / "kicad" / "schematic_preview.svg"
    return validate_and_render(sch, bom, svg)


if __name__ == "__main__":
    sys.exit(main())
