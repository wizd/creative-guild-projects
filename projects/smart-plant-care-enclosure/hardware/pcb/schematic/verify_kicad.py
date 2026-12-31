#!/usr/bin/env python3
"""
S-expression parser, ERC checker, and geometric planar single-layer DRC verifier
for Sprout 80 KiCad 7 design files.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent


def parse_sexp(text: str) -> Any:
    tokens: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
        elif c in "()":
            tokens.append(c)
            i += 1
        elif c == '"':
            j = i + 1
            buf: list[str] = []
            while j < n:
                if text[j] == "\\" and j + 1 < n:
                    buf.append(text[j + 1])
                    j += 2
                elif text[j] == '"':
                    break
                else:
                    buf.append(text[j])
                    j += 1
            if j >= n or text[j] != '"':
                raise ValueError("Unterminated string literal in S-expression")
            tokens.append('"' + "".join(buf) + '"')
            i = j + 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in "()":
                j += 1
            tokens.append(text[i:j])
            i = j

    stack: list[list[Any]] = []
    root: Any = None
    for tok in tokens:
        if tok == "(":
            lst: list[Any] = []
            if stack:
                stack[-1].append(lst)
            stack.append(lst)
        elif tok == ")":
            if not stack:
                raise ValueError("Unmatched closing parenthesis")
            done = stack.pop()
            if not stack:
                if root is not None:
                    raise ValueError("Multiple top-level S-expressions")
                root = done
        else:
            if not stack:
                raise ValueError(f"Unexpected token outside S-expression: {tok}")
            stack[-1].append(tok[1:-1] if tok.startswith('"') else tok)

    if stack:
        raise ValueError("Unclosed parenthesis in S-expression")
    return root


def find_children(node: list[Any], tag: str) -> list[list[Any]]:
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == tag]


def _ccw(ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> float:
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def _on_seg(ax: float, ay: float, bx: float, by: float, px: float, py: float, eps: float = 1e-4) -> bool:
    return (
        min(ax, bx) - eps <= px <= max(ax, bx) + eps
        and min(ay, by) - eps <= py <= max(ay, by) + eps
    )


def segments_intersect(
    a: tuple[float, float, float, float], b: tuple[float, float, float, float]
) -> bool:
    ax, ay, bx, by = a
    cx, cy, dx, dy = b
    d1 = _ccw(cx, cy, dx, dy, ax, ay)
    d2 = _ccw(cx, cy, dx, dy, bx, by)
    d3 = _ccw(ax, ay, bx, by, cx, cy)
    d4 = _ccw(ax, ay, bx, by, dx, dy)
    eps = 1e-5
    if ((d1 > eps and d2 < -eps) or (d1 < -eps and d2 > eps)) and (
        (d3 > eps and d4 < -eps) or (d3 < -eps and d4 > eps)
    ):
        return True
    if abs(d1) <= eps and _on_seg(cx, cy, dx, dy, ax, ay):
        return True
    if abs(d2) <= eps and _on_seg(cx, cy, dx, dy, bx, by):
        return True
    if abs(d3) <= eps and _on_seg(ax, ay, bx, by, cx, cy):
        return True
    return abs(d4) <= eps and _on_seg(ax, ay, bx, by, dx, dy)


def main() -> int:
    errors: list[str] = []

    pro = json.loads((BASE / "sprout80_esp32c3.kicad_pro").read_text(encoding="utf-8"))
    if pro.get("meta", {}).get("version") != 1:
        errors.append("Invalid .kicad_pro meta.version")

    sch = parse_sexp((BASE / "sprout80_esp32c3.kicad_sch").read_text(encoding="utf-8"))
    if not isinstance(sch, list) or sch[0] != "kicad_sch":
        errors.append("Schematic root tag is not kicad_sch")
    ver_nodes = find_children(sch, "version")
    if not ver_nodes or ver_nodes[0][1] != "20230121":
        errors.append("Schematic version is not KiCad 7 (20230121)")

    sch_syms = find_children(sch, "symbol")
    sch_refs: set[str] = set()
    for sym in sch_syms:
        for prop in find_children(sym, "property"):
            if len(prop) >= 3 and prop[1] == "Reference":
                sch_refs.add(prop[2])
    labels = {lbl[1] for lbl in find_children(sch, "label") if len(lbl) >= 2}

    pcb = parse_sexp((BASE / "sprout80_esp32c3.kicad_pcb").read_text(encoding="utf-8"))
    if not isinstance(pcb, list) or pcb[0] != "kicad_pcb":
        errors.append("PCB root tag is not kicad_pcb")
    pcb_ver = find_children(pcb, "version")
    if not pcb_ver or pcb_ver[0][1] != "20221018":
        errors.append("PCB version is not KiCad 7 (20221018)")

    pcb_fps = find_children(pcb, "footprint")
    pcb_refs: set[str] = set()
    for fp in pcb_fps:
        for ft in find_children(fp, "fp_text"):
            if len(ft) >= 3 and ft[1] == "reference":
                pcb_refs.add(ft[2])

    segs = find_children(pcb, "segment")
    parsed_segs: list[tuple[int, tuple[float, float, float, float]]] = []
    for seg in segs:
        layer_nodes = find_children(seg, "layer")
        if not layer_nodes or layer_nodes[0][1] != "F.Cu":
            errors.append(f"Non-single-layer copper segment detected: {layer_nodes}")
        start = find_children(seg, "start")[0]
        end = find_children(seg, "end")[0]
        net = int(find_children(seg, "net")[0][1])
        parsed_segs.append(
            (net, (float(start[1]), float(start[2]), float(end[1]), float(end[2])))
        )

    # Geometric planar single-layer DRC: different-net F.Cu tracks must NEVER cross!
    crossings = 0
    for i in range(len(parsed_segs)):
        n1, s1 = parsed_segs[i]
        for j in range(i + 1, len(parsed_segs)):
            n2, s2 = parsed_segs[j]
            if n1 != n2 and segments_intersect(s1, s2):
                crossings += 1
                errors.append(f"F.Cu copper crossing between net {n1} {s1} and net {n2} {s2}")

    jumpers = [
        gl for gl in find_children(pcb, "gr_line")
        if find_children(gl, "layer") and find_children(gl, "layer")[0][1] == "F.Fab"
    ]

    if sch_refs != pcb_refs:
        errors.append(f"Schematic/PCB reference mismatch: {sch_refs ^ pcb_refs}")

    netlist = json.loads((BASE / "netlist.json").read_text(encoding="utf-8"))["nets"]
    for net in netlist:
        if net not in labels:
            errors.append(f"Net '{net}' missing label in .kicad_sch")

    for cc_net, r_ref in [("USB_CC1", "R1"), ("USB_CC2", "R2")]:
        refs = {c["ref"] for c in netlist.get(cc_net, [])}
        if not {"J1", r_ref}.issubset(refs):
            errors.append(f"ERC: USB-C {cc_net} missing {r_ref}")

    pump_ctrl_refs = {c["ref"] for c in netlist.get("PUMP_CTRL", [])}
    if not {"U1", "R10", "R11"}.issubset(pump_ctrl_refs):
        errors.append("ERC: PUMP_CTRL missing MCU/R10/R11 gate pull-down protection")
    if "R11" not in {c["ref"] for c in netlist.get("GND", [])}:
        errors.append("ERC: MOSFET gate pull-down R11 not connected to GND")

    plus5_pairs = {(c["ref"], c["pin_name"]) for c in netlist.get("+5V", [])}
    pump_neg_pairs = {(c["ref"], c["pin_name"]) for c in netlist.get("PUMP_NEG", [])}
    if ("D1", "K") not in plus5_pairs or ("D1", "A") not in pump_neg_pairs:
        errors.append("ERC: Flyback diode D1 polarity error (must be K->+5V, A->PUMP_NEG)")

    soil_pins = {(c["ref"], c["pin"]) for c in netlist.get("SOIL_ADC", [])}
    if ("U1", "12") not in soil_pins:
        errors.append("ERC: SOIL_ADC must connect to ESP32-C3-MINI-1 pin 12 (GPIO0 / ADC1_CH0)")

    def pin_set(net_name: str) -> set[tuple[str, str]]:
        return {(c["ref"], c["pin"]) for c in netlist.get(net_name, [])}

    for a, b in [("+5V", "GND"), ("+3V3", "GND"), ("+5V", "+3V3")]:
        overlap = pin_set(a) & pin_set(b)
        if overlap:
            errors.append(f"ERC SHORT CIRCUIT between {a} and {b}: {overlap}")

    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1

    print(
        f"KiCad 7 verification PASSED: {len(sch_refs)} schematic symbols, "
        f"{len(pcb_fps)} PCB footprints, {len(segs)} planar F.Cu tracks (0 inter-net crossings), "
        f"{len(jumpers)} documented fly-wire jumpers, {len(netlist)} nets, 0 ERC/DRC violations."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
