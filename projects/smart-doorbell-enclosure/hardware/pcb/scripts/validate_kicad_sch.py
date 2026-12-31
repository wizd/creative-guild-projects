#!/usr/bin/env python3
"""Parse, validate (S-expr + ERC connectivity), and render SVG preview of guild-doorbell.kicad_sch."""

from __future__ import annotations

import html
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCH_PATH = ROOT / "kicad" / "guild-doorbell.kicad_sch"
SVG_OUT = ROOT / "docs" / "schematic-preview.svg"


def tokenize_sexpr(text: str) -> list[str]:
    tokens: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
        elif ch in ("(", ")"):
            tokens.append(ch)
            i += 1
        elif ch == '"':
            j = i + 1
            buf: list[str] = []
            while j < n and text[j] != '"':
                if text[j] == "\\" and j + 1 < n:
                    j += 1
                buf.append(text[j])
                j += 1
            if j >= n:
                raise ValueError("Unterminated string literal in KiCad S-expression")
            tokens.append('"' + "".join(buf) + '"')
            i = j + 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in ("(", ")"):
                j += 1
            tokens.append(text[i:j])
            i = j
    return tokens


def parse_sexpr(text: str) -> list:
    tokens = tokenize_sexpr(text)
    stack: list[list] = [[]]
    for tok in tokens:
        if tok == "(":
            node: list = []
            stack[-1].append(node)
            stack.append(node)
        elif tok == ")":
            if len(stack) == 1:
                raise ValueError("Unexpected closing parenthesis")
            stack.pop()
        else:
            stack[-1].append(tok[1:-1] if tok.startswith('"') else tok)
    if len(stack) != 1:
        raise ValueError("Unclosed parenthesis in S-expression")
    if len(stack[0]) != 1:
        raise ValueError("Expected single root kicad_sch S-expression")
    return stack[0][0]


def child_lists(node: list, tag: str) -> list[list]:
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == tag]


def first_child(node: list, tag: str) -> list | None:
    for c in node[1:]:
        if isinstance(c, list) and c and c[0] == tag:
            return c
    return None


def prop_map(node: list) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in child_lists(node, "property"):
        if len(p) >= 3:
            out[str(p[1])] = str(p[2])
    return out


class UnionFind:
    def __init__(self) -> None:
        self.parent: dict[str, str] = {}

    def find(self, x: str) -> str:
        if x not in self.parent:
            self.parent[x] = x
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: str, b: str) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


def pt_key(x: float, y: float) -> str:
    return f"{round(x, 2):.2f},{round(y, 2):.2f}"


def validate_and_render() -> int:
    raw = SCH_PATH.read_text(encoding="utf-8")
    ast = parse_sexpr(raw)
    assert ast[0] == "kicad_sch", f"Unexpected root tag: {ast[0]}"

    # 1. Check unique UUIDs
    uuids: set[str] = set()
    dup_uuids: list[str] = []

    def walk_uuids(node: list) -> None:
        for item in node[1:]:
            if isinstance(item, list):
                if item and item[0] == "uuid" and len(item) >= 2:
                    u = str(item[1])
                    if u in uuids:
                        dup_uuids.append(u)
                    uuids.add(u)
                else:
                    walk_uuids(item)

    walk_uuids(ast)
    if dup_uuids:
        print(f"ERROR: Duplicate UUIDs found: {dup_uuids}", file=sys.stderr)
        return 1

    # 2. Extract lib_symbols geometry & pins
    lib_node = first_child(ast, "lib_symbols")
    assert lib_node is not None, "Missing lib_symbols section"
    lib_defs: dict[str, dict] = {}
    for sym in child_lists(lib_node, "symbol"):
        lib_id = str(sym[1])
        rect = None
        pins = []
        for sub in child_lists(sym, "symbol"):
            for r in child_lists(sub, "rectangle"):
                st = first_child(r, "start")
                en = first_child(r, "end")
                if st and en:
                    rect = (float(st[1]), float(st[2]), float(en[1]), float(en[2]))
            for p in child_lists(sub, "pin"):
                at = first_child(p, "at")
                nm = first_child(p, "name")
                nu = first_child(p, "number")
                if at and nm and nu:
                    pins.append({
                        "etype": str(p[1]),
                        "x": float(at[1]),
                        "y": float(at[2]),
                        "angle": float(at[3]),
                        "name": str(nm[1]),
                        "number": str(nu[1]),
                    })
        lib_defs[lib_id] = {"rect": rect, "pins": pins, "is_power": first_child(sym, "power") is not None}

    # 3. Build connectivity graph via Union-Find on exact coordinates & named nets
    uf = UnionFind()
    wires = []
    for w in child_lists(ast, "wire"):
        pts = first_child(w, "pts")
        if pts:
            xys = child_lists(pts, "xy")
            if len(xys) == 2:
                x1, y1 = float(xys[0][1]), float(xys[0][2])
                x2, y2 = float(xys[1][1]), float(xys[1][2])
                wires.append((x1, y1, x2, y2))
                uf.union(pt_key(x1, y1), pt_key(x2, y2))

    labels = []
    for lb in child_lists(ast, "label"):
        name = str(lb[1])
        at = first_child(lb, "at")
        assert at is not None
        lx, ly = float(at[1]), float(at[2])
        eff = first_child(lb, "effects")
        jst = first_child(eff, "justify") if eff else None
        align = "right" if (jst and "right" in [str(x) for x in jst[1:]]) else "left"
        labels.append((name, lx, ly, align))
        uf.union(pt_key(lx, ly), f"NET:{name}")

    nc_points: set[str] = set()
    for nc in child_lists(ast, "no_connect"):
        at = first_child(nc, "at")
        if at:
            nc_points.add(pt_key(float(at[1]), float(at[2])))

    components = []
    pin_endpoints: list[tuple[str, str, str, str]] = []  # (ref, pin_num, pin_name, pt_key)
    for inst in child_lists(ast, "symbol"):
        lib_id = str(first_child(inst, "lib_id")[1])
        if lib_id not in lib_defs:
            print(f"ERROR: Instance references missing lib_id {lib_id}", file=sys.stderr)
            return 1
        at = first_child(inst, "at")
        cx, cy = float(at[1]), float(at[2])
        props = prop_map(inst)
        ref, val = props.get("Reference", "?"), props.get("Value", "?")
        ldef = lib_defs[lib_id]
        if ldef["is_power"]:
            uf.union(pt_key(cx, cy), f"NET:{val}")
        else:
            components.append((lib_id, ref, val, cx, cy, ldef))
            for p in ldef["pins"]:
                px = round(cx + p["x"], 2)
                py = round(cy - p["y"], 2)
                pin_endpoints.append((ref, p["number"], p["name"], pt_key(px, py)))

    # 4. Compute resolved netlist & run ERC checks
    nets: dict[str, list[str]] = defaultdict(list)
    root_names: dict[str, str] = {}
    for name, _, _, _ in labels:
        root_names[uf.find(f"NET:{name}")] = name
    for pwr in ("+5V", "+3V3", "GND"):
        root_names[uf.find(f"NET:{pwr}")] = pwr

    unconnected_pins: list[str] = []
    for ref, pnum, pname, pk in pin_endpoints:
        if pk in nc_points:
            continue
        root = uf.find(pk)
        nname = root_names.get(root)
        if not nname:
            unconnected_pins.append(f"{ref}.{pnum}({pname})")
        else:
            nets[nname].append(f"{ref}.{pnum}({pname})")

    # Check power rail isolation (no shorts between +5V, +3V3, GND)
    rail_roots = {r: uf.find(f"NET:{r}") for r in ("+5V", "+3V3", "GND")}
    if len(set(rail_roots.values())) != 3:
        print(f"ERROR: Power rail short detected! {rail_roots}", file=sys.stderr)
        return 1

    # Check single-pin dangling nets
    single_pin_nets = [k for k, v in nets.items() if len(v) < 2]
    required_nets = [
        "+5V", "+3V3", "GND", "I2S_BCLK", "I2S_WS", "I2S_DOUT", "I2S_DIN",
        "I2C_SDA", "I2C_SCL", "BTN_RING", "PIR_TRIG", "AMP_SD_MODE",
        "SPK_P", "SPK_N", *(f"LED{i}_K" for i in range(1, 9)),
    ]
    missing_nets = [n for n in required_nets if n not in nets]

    if unconnected_pins or single_pin_nets or missing_nets:
        print(f"ERC FAILED: unconnected={unconnected_pins}, single={single_pin_nets}, missing={missing_nets}", file=sys.stderr)
        return 1

    # 5. Render clean SVG schematic preview directly from parsed AST
    SVG_OUT.parent.mkdir(parents=True, exist_ok=True)
    scale = 3.55
    vw, vh = int(380 * scale), int(266 * scale)
    svg: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw} {vh}" width="{vw}" height="{vh}" style="background:#f8fafc;font-family:ui-monospace,Consolas,monospace">',
        f'<rect x="8" y="8" width="{vw - 16}" height="{vh - 16}" fill="#ffffff" stroke="#334155" stroke-width="2" rx="4"/>',
        f'<rect x="{vw - 440}" y="{vh - 76}" width="424" height="60" fill="#f1f5f9" stroke="#334155" stroke-width="1.5"/>',
        f'<text x="{vw - 428}" y="{vh - 53}" font-size="13" font-weight="700" fill="#0f172a">Maker Guild #27 Smart Doorbell — KiCad 8 Schematic</text>',
        f'<text x="{vw - 428}" y="{vh - 35}" font-size="11" fill="#334155">ESP32-CAM + AW9523B (46x32mm PCB) + MAX98357A + INMP441 + AM312</text>',
        f'<text x="{vw - 428}" y="{vh - 20}" font-size="10" fill="#64748b">Rev 1.0 | Components: {len(components)} | Nets: {len(nets)} | ERC: 0 Errors</text>',
    ]

    # Section notes
    for txt in child_lists(ast, "text"):
        at = first_child(txt, "at")
        tx, ty = float(at[1]) * scale, float(at[2]) * scale
        svg.append(
            f'<text x="{tx:.1f}" y="{ty:.1f}" font-size="13" font-weight="700" fill="#0369a1">'
            f"{html.escape(str(txt[1]))}</text>"
        )

    # Wires
    for x1, y1, x2, y2 in wires:
        svg.append(
            f'<line x1="{x1 * scale:.1f}" y1="{y1 * scale:.1f}" '
            f'x2="{x2 * scale:.1f}" y2="{y2 * scale:.1f}" stroke="#15803d" stroke-width="1.8"/>'
        )

    # Components
    for lib_id, ref, val, cx, cy, ldef in components:
        r = ldef["rect"]
        if r:
            x1 = (cx + min(r[0], r[2])) * scale
            y1 = (cy - max(r[1], r[3])) * scale
            rw = abs(r[2] - r[0]) * scale
            rh = abs(r[3] - r[1]) * scale
            fill = "#fef9c3" if ref.startswith(("U", "J")) else "#f1f5f9"
            svg.append(
                f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{rw:.1f}" height="{rh:.1f}" '
                f'fill="{fill}" stroke="#991b1b" stroke-width="1.8" rx="2"/>'
            )
            svg.append(
                f'<text x="{cx * scale:.1f}" y="{y1 - 4:.1f}" text-anchor="middle" '
                f'font-size="11" font-weight="700" fill="#0f172a">{html.escape(ref)}</text>'
            )
            svg.append(
                f'<text x="{cx * scale:.1f}" y="{y1 + rh + 12:.1f}" text-anchor="middle" '
                f'font-size="9.5" fill="#475569">{html.escape(val)}</text>'
            )
        for p in ldef["pins"]:
            px = (cx + p["x"]) * scale
            py = (cy - p["y"]) * scale
            is_left = p["x"] < 0
            bx = px + (2.54 * scale if is_left else -2.54 * scale)
            svg.append(f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{bx:.1f}" y2="{py:.1f}" stroke="#991b1b" stroke-width="1.5"/>')
            if len(ldef["pins"]) > 2:
                anchor = "start" if is_left else "end"
                tx = bx + (3 if is_left else -3)
                svg.append(
                    f'<text x="{tx:.1f}" y="{py + 3:.1f}" text-anchor="{anchor}" '
                    f'font-size="8.5" fill="#1e293b">{html.escape(p["name"])}</text>'
                )

    # Labels
    for name, lx, ly, align in labels:
        sx, sy = lx * scale, ly * scale
        bw = len(name) * 5.8 + 8
        rx = (sx - bw - 2) if align == "right" else (sx + 2)
        tx = (sx - 6) if align == "right" else (sx + 6)
        anchor = "end" if align == "right" else "start"
        svg.append(
            f'<rect x="{rx:.1f}" y="{sy - 7:.1f}" width="{bw:.1f}" height="13" '
            f'fill="#ecfdf5" stroke="#16a34a" stroke-width="0.9" rx="2"/>'
        )
        svg.append(
            f'<text x="{tx:.1f}" y="{sy + 2.5:.1f}" text-anchor="{anchor}" '
            f'font-size="8.8" font-weight="600" fill="#14532d">{html.escape(name)}</text>'
        )

    # Power flags
    for inst in child_lists(ast, "symbol"):
        lib_id = str(first_child(inst, "lib_id")[1])
        if lib_defs[lib_id]["is_power"]:
            at = first_child(inst, "at")
            val = prop_map(inst).get("Value", "")
            sx, sy = float(at[1]) * scale, float(at[2]) * scale
            color = "#dc2626" if val.startswith("+") else "#334155"
            svg.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="2.8" fill="{color}"/>')
            svg.append(
                f'<text x="{sx:.1f}" y="{sy - 5:.1f}" text-anchor="middle" font-size="8.5" '
                f'font-weight="700" fill="{color}">{html.escape(val)}</text>'
            )

    svg.append("</svg>\n")
    SVG_OUT.write_text("\n".join(svg), encoding="utf-8")

    print(
        f"KiCad 8 Schematic Validation PASSED: {len(components)} components, "
        f"{len(nets)} verified nets, {len(uuids)} unique UUIDs, 0 ERC errors."
    )
    print(f"Rendered preview SVG: {SVG_OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(validate_and_render())
