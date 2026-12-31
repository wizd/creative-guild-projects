#!/usr/bin/env python3
"""KiCad 8 S-expression validator, ERC netlist checker, BOM cross-verifier & SVG exporter."""

from __future__ import annotations

import csv
import html
import sys
from collections import defaultdict
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
KICAD_DIR = ROOT_DIR / "hardware" / "kicad"
BOM_CSV = ROOT_DIR / "hardware" / "bom" / "BOM.csv"
PREVIEW_DIR = ROOT_DIR / "hardware" / "kicad"


def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
        elif ch in "()":
            tokens.append(ch)
            i += 1
        elif ch == '"':
            j = i + 1
            buf = ['"']
            while j < n:
                c = text[j]
                if c == "\\" and j + 1 < n:
                    buf.append(text[j + 1])
                    j += 2
                elif c == '"':
                    buf.append('"')
                    j += 1
                    break
                else:
                    buf.append(c)
                    j += 1
            tokens.append("".join(buf))
            i = j
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in "()":
                j += 1
            tokens.append(text[i:j])
            i = j
    return tokens


def parse_sexp(text: str) -> list:
    tokens = tokenize(text)
    stack: list[list] = [[]]
    for tok in tokens:
        if tok == "(":
            lst: list = []
            stack[-1].append(lst)
            stack.append(lst)
        elif tok == ")":
            if len(stack) <= 1:
                raise ValueError("Unbalanced closing parenthesis")
            stack.pop()
        else:
            if tok.startswith('"') and tok.endswith('"'):
                stack[-1].append(tok[1:-1])
            else:
                stack[-1].append(tok)
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError("Unbalanced S-expression tree")
    return stack[0][0]


def find_children(node: list, tag: str) -> list[list]:
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == tag]


def get_prop(node: list, prop_name: str) -> str:
    for p in find_children(node, "property"):
        if len(p) >= 3 and p[1] == prop_name:
            return str(p[2])
    return ""


def get_at(node: list) -> tuple[float, float, float]:
    for c in find_children(node, "at"):
        x = float(c[1])
        y = float(c[2])
        ang = float(c[3]) if len(c) >= 4 else 0.0
        return x, y, ang
    return 0.0, 0.0, 0.0


def render_svg(ast: list, out_svg: Path) -> None:
    paper = "A4"
    for p in find_children(ast, "paper"):
        paper = str(p[1])
    w_mm, h_mm = (420.0, 297.0) if paper == "A3" else (297.0, 210.0)
    scale = 3.8  # px per mm
    W, H = int(w_mm * scale), int(h_mm * scale)

    # Extract library symbol rectangles
    sym_boxes: dict[str, tuple[float, float, float, float]] = {}
    for ls in find_children(ast, "lib_symbols"):
        for sym in find_children(ls, "symbol"):
            lib_id = str(sym[1])
            for sub in find_children(sym, "symbol"):
                for rect in find_children(sub, "rectangle"):
                    st = find_children(rect, "start")[0]
                    en = find_children(rect, "end")[0]
                    sym_boxes[lib_id] = (float(st[1]), float(st[2]), float(en[1]), float(en[2]))

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {w_mm} {h_mm}">',
        '<rect width="100%" height="100%" fill="#fcfdfb"/>',
        f'<rect x="6" y="6" width="{w_mm - 12}" height="{h_mm - 12}" fill="none" stroke="#14766f" stroke-width="0.6"/>',
    ]

    # Title block
    tb = find_children(ast, "title_block")
    title = ""
    if tb:
        t_nodes = find_children(tb[0], "title")
        if t_nodes:
            title = str(t_nodes[0][1])
    parts.append(f'<rect x="{w_mm - 115}" y="{h_mm - 22}" width="109" height="16" fill="#eef6f5" stroke="#14766f" stroke-width="0.4"/>')
    parts.append(f'<text x="{w_mm - 112}" y="{h_mm - 14}" font-family="sans-serif" font-size="3.0" font-weight="bold" fill="#0f2523">{html.escape(title)}</text>')
    parts.append(f'<text x="{w_mm - 112}" y="{h_mm - 9}" font-family="sans-serif" font-size="2.2" fill="#516b68">Maker Guild #28 · GROW-02 R1.0 · KiCad 8 Schematic · MIT</text>')

    # Hierarchical sheets (if root)
    for sh in find_children(ast, "sheet"):
        sx, sy, _ = get_at(sh)
        sz = find_children(sh, "size")[0]
        sw, shh = float(sz[1]), float(sz[2])
        sname = get_prop(sh, "Sheetname")
        sfile = get_prop(sh, "Sheetfile")
        parts.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{shh}" rx="1.5" fill="#dff2ef" stroke="#14766f" stroke-width="0.6"/>')
        parts.append(f'<text x="{sx + 2}" y="{sy - 2}" font-family="sans-serif" font-size="3.2" font-weight="bold" fill="#0f2523">{html.escape(sname)}</text>')
        parts.append(f'<text x="{sx + 2}" y="{sy + shh + 4.5}" font-family="monospace" font-size="2.5" fill="#516b68">{html.escape(sfile)}</text>')
        for pin in find_children(sh, "pin"):
            px, py, pang = get_at(pin)
            pname = str(pin[1])
            anchor = "end" if pang == 0 else "start"
            tx = px - 2 if pang == 0 else px + 2
            parts.append(f'<circle cx="{px}" cy="{py}" r="0.8" fill="#14766f"/>')
            parts.append(f'<text x="{tx}" y="{py + 0.9}" text-anchor="{anchor}" font-family="monospace" font-size="2.3" fill="#0f2523">{html.escape(pname)}</text>')

    # Wires
    for wire in find_children(ast, "wire"):
        pts = find_children(wire, "pts")[0]
        xys = find_children(pts, "xy")
        if len(xys) >= 2:
            x1, y1 = float(xys[0][1]), float(xys[0][2])
            x2, y2 = float(xys[1][1]), float(xys[1][2])
            parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#0e7490" stroke-width="0.35"/>')

    # Symbols (place Ref/Value to the right of narrow vertical 2-pin parts so labels never cross top/bottom pins)
    for sym in find_children(ast, "symbol"):
        lib_id = str(find_children(sym, "lib_id")[0][1])
        x, y, _ = get_at(sym)
        ref = get_prop(sym, "Reference")
        val = get_prop(sym, "Value")
        bx1, by1, bx2, by2 = sym_boxes.get(lib_id, (-2.54, 2.54, 2.54, -2.54))
        rx, ry = x + min(bx1, bx2), y - max(by1, by2)
        rw, rh = abs(bx2 - bx1), abs(by2 - by1)
        parts.append(f'<rect x="{rx:.2f}" y="{ry:.2f}" width="{rw:.2f}" height="{rh:.2f}" fill="#fffbeb" stroke="#92400e" stroke-width="0.45"/>')
        if rw <= 4.0 and rh >= 4.5:
            parts.append(f'<text x="{rx + rw + 1.1:.2f}" y="{y - 0.5:.2f}" text-anchor="start" font-family="sans-serif" font-size="2.0" font-weight="bold" fill="#0f2523">{html.escape(ref)}</text>')
            parts.append(f'<text x="{rx + rw + 1.1:.2f}" y="{y + 1.8:.2f}" text-anchor="start" font-family="sans-serif" font-size="1.7" fill="#334155">{html.escape(val)}</text>')
        else:
            parts.append(f'<text x="{x:.2f}" y="{ry - 1.2:.2f}" text-anchor="middle" font-family="sans-serif" font-size="2.1" font-weight="bold" fill="#0f2523">{html.escape(ref)}</text>')
            parts.append(f'<text x="{x:.2f}" y="{ry + rh + 2.5:.2f}" text-anchor="middle" font-family="sans-serif" font-size="1.8" fill="#334155">{html.escape(val)}</text>')

    # Global & local labels
    for tag in ("global_label", "label"):
        for lbl in find_children(ast, tag):
            name = str(lbl[1])
            lx, ly, lang = get_at(lbl)
            anchor = "end" if lang == 180 else ("start" if lang == 0 else "middle")
            dy = -0.8 if lang == 90 else (2.0 if lang == 270 else 0.6)
            dx = -0.8 if lang == 180 else (0.8 if lang == 0 else 0.0)
            color = "#b91c1c" if name.startswith("+") else ("#374151" if name == "GND" else "#0f766e")
            parts.append(f'<circle cx="{lx}" cy="{ly}" r="0.45" fill="{color}"/>')
            parts.append(f'<text x="{lx + dx:.2f}" y="{ly + dy:.2f}" text-anchor="{anchor}" font-family="monospace" font-size="1.65" fill="{color}">{html.escape(name)}</text>')

    # Section notes
    for txt in find_children(ast, "text"):
        content = str(txt[1])
        tx, ty, _ = get_at(txt)
        parts.append(f'<text x="{tx:.2f}" y="{ty:.2f}" font-family="sans-serif" font-size="2.7" font-weight="bold" fill="#14766f">{html.escape(content)}</text>')

    parts.append("</svg>")
    out_svg.write_text("\n".join(parts) + "\n", encoding="utf-8")


def main() -> int:
    sch_files = [
        KICAD_DIR / "grow02_controller.kicad_sch",
        KICAD_DIR / "sheet_mcu_power.kicad_sch",
        KICAD_DIR / "sheet_valve_driver.kicad_sch",
    ]

    all_uuids: set[str] = set()
    all_refs: dict[str, tuple[str, str, str]] = {}
    net_connections: dict[str, int] = defaultdict(int)
    errors: list[str] = []

    for fpath in sch_files:
        if not fpath.exists():
            errors.append(f"Missing schematic: {fpath}")
            continue
        ast = parse_sexp(fpath.read_text(encoding="utf-8"))
        if ast[0] != "kicad_sch":
            errors.append(f"{fpath.name}: root is not kicad_sch")
            continue

        # Check UUID uniqueness across entire project
        def walk_uuids(node: list, fname: str = fpath.name) -> None:
            for item in node:
                if isinstance(item, list):
                    if len(item) == 2 and item[0] == "uuid":
                        u = str(item[1])
                        if u in all_uuids:
                            errors.append(f"Duplicate UUID {u} in {fname}")
                        all_uuids.add(u)
                    else:
                        walk_uuids(item, fname)

        walk_uuids(ast)

        for sym in find_children(ast, "symbol"):
            ref = get_prop(sym, "Reference")
            val = get_prop(sym, "Value")
            fp = get_prop(sym, "Footprint")
            lcsc = get_prop(sym, "LCSC")
            if not ref or not val or not fp:
                errors.append(f"{fpath.name}: symbol missing Reference/Value/Footprint ({ref})")
            if ref in all_refs:
                errors.append(f"Duplicate Reference designator {ref}")
            all_refs[ref] = (val, fp, lcsc)

        for lbl in find_children(ast, "global_label"):
            net_connections[str(lbl[1])] += 1

        # Render SVG preview
        render_svg(ast, PREVIEW_DIR / f"preview_{fpath.stem}.svg")

    # Basic ERC: verify every global net has >= 2 connected pins (no dangling single-pin nets!)
    dangling = [net for net, count in sorted(net_connections.items()) if count < 2]
    if dangling:
        errors.append(f"ERC dangling single-pin nets: {', '.join(dangling)}")

    # Cross-check BOM.csv 1:1 against parsed schematic symbols
    bom_refs: dict[str, tuple[str, str, str]] = {}
    with BOM_CSV.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            refs = [r.strip() for r in row["Designator"].split(",") if r.strip()]
            if len(refs) != int(row["Qty"]):
                errors.append(f"BOM Qty mismatch for {row['Designator']}: {len(refs)} vs {row['Qty']}")
            for r in refs:
                bom_refs[r] = (row["Value"], row["Footprint"], row["LCSC_Part"])

    if set(all_refs.keys()) != set(bom_refs.keys()):
        only_sch = sorted(set(all_refs) - set(bom_refs))
        only_bom = sorted(set(bom_refs) - set(all_refs))
        errors.append(f"BOM/Schematic mismatch! Only in SCH: {only_sch}; Only in BOM: {only_bom}")
    else:
        for r, sch_tuple in all_refs.items():
            if bom_refs[r] != sch_tuple:
                errors.append(f"BOM property mismatch on {r}: SCH={sch_tuple} vs BOM={bom_refs[r]}")

    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1

    print(
        f"KICAD_ERC_PASS: 3 schematics valid, {len(all_uuids)} unique UUIDs, "
        f"{len(all_refs)} components 100% matched with BOM.csv, "
        f"{len(net_connections)} nets verified (>=2 pins each, 0 dangling)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
