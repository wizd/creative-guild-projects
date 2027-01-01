#!/usr/bin/env python3
"""Static S-expression ERC & DRC verification for FindTag BLE KiCad 8/9 hardware files.

Note: Runs independently by parsing the generated .kicad_sch, .kicad_pcb, Gerber ZIP,
and JLCPCB BOM/CPL files. Does NOT invoke kicad-cli (unavailable in opus-dev sandbox).
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KICAD_DIR = ROOT / "kicad"
PROD_DIR = ROOT / "production"

BOARD_CX = 100.0
BOARD_CY = 100.0
BOARD_RADIUS = 17.0
MIN_TRACK_WIDTH = 0.15
MIN_VIA_DIAM = 0.50
MIN_VIA_DRILL = 0.25
MIN_EDGE_CLEARANCE = 0.30
MIN_PAD_CLEARANCE = 0.12
RF_KEEPOUT_Y = 89.5


def parse_sexpr(text: str) -> list:
    tokens = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+', text)
    stack: list[list] = [[]]
    for tok in tokens:
        if tok == "(":
            node: list = []
            stack[-1].append(node)
            stack.append(node)
        elif tok == ")":
            if len(stack) == 1:
                raise ValueError("Unbalanced closing parenthesis in KiCad S-expression")
            stack.pop()
        elif tok.startswith('"') and tok.endswith('"'):
            stack[-1].append(tok[1:-1])
        else:
            stack[-1].append(tok)
    if len(stack) != 1:
        raise ValueError("Unbalanced opening parenthesis in KiCad S-expression")
    return stack[0][0]


def child_nodes(node: list, tag: str) -> list[list]:
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == tag]


def first_child(node: list, tag: str) -> list | None:
    for c in node[1:]:
        if isinstance(c, list) and c and c[0] == tag:
            return c
    return None


def verify_erc(sch_path: Path) -> tuple[list[str], dict]:
    errors: list[str] = []
    tree = parse_sexpr(sch_path.read_text(encoding="utf-8"))
    if tree[0] != "kicad_sch":
        errors.append("Root token is not kicad_sch")

    refs: dict[str, dict] = {}
    for sym in child_nodes(tree, "symbol"):
        props = {}
        for p in child_nodes(sym, "property"):
            if len(p) >= 3:
                props[p[1]] = p[2]
        ref = props.get("Reference", "")
        if not ref:
            errors.append("Symbol missing Reference property")
            continue
        if ref in refs:
            errors.append(f"Duplicate schematic designator: {ref}")
        if not props.get("Value"):
            errors.append(f"{ref}: missing Value property")
        if not props.get("Footprint"):
            errors.append(f"{ref}: missing Footprint property")
        refs[ref] = props

    net_pins: dict[str, set[str]] = defaultdict(set)
    for lbl in child_nodes(tree, "global_label"):
        net_name = lbl[1]
        pin_ref = ""
        for p in child_nodes(lbl, "property"):
            if len(p) >= 3 and p[1] == "PinRef":
                pin_ref = p[2]
        net_pins[net_name].add(pin_ref or f"label@{len(net_pins[net_name])}")

    for required_net in ("VDD", "GND", "VBAT_RAW", "RF_ANT_PIN", "RF_IFA_FEED", "BUZZ_PWM", "BTN_USER", "LED_STAT", "SWDIO", "SWCLK"):
        if required_net not in net_pins:
            errors.append(f"Missing critical schematic net: {required_net}")

    for net_name, pins in sorted(net_pins.items()):
        if len(pins) < 2:
            errors.append(f"Single-pin / floating net detected: {net_name} ({sorted(pins)})")

    return errors, {"symbol_count": len(refs), "net_count": len(net_pins), "refs": sorted(refs.keys())}


def verify_drc(pcb_path: Path, sch_refs: list[str]) -> tuple[list[str], dict]:
    errors: list[str] = []
    tree = parse_sexpr(pcb_path.read_text(encoding="utf-8"))
    if tree[0] != "kicad_pcb":
        errors.append("Root token is not kicad_pcb")

    # Board outline check
    circles = child_nodes(tree, "gr_circle")
    edge_ok = False
    for circ in circles:
        lyr = first_child(circ, "layer")
        if lyr and lyr[1] == "Edge.Cuts":
            ctr = first_child(circ, "center")
            end = first_child(circ, "end")
            if ctr and end:
                r = math.hypot(float(end[1]) - float(ctr[1]), float(end[2]) - float(ctr[2]))
                if abs(r - BOARD_RADIUS) < 0.01:
                    edge_ok = True
    if not edge_ok:
        errors.append("Missing 34.0mm circular Edge.Cuts outline")

    pcb_refs: set[str] = set()
    pads_by_layer: dict[str, list[dict]] = defaultdict(list)
    bodies_by_layer: dict[str, list[dict]] = defaultdict(list)

    for fp in child_nodes(tree, "footprint"):
        at = first_child(fp, "at")
        lyr_node = first_child(fp, "layer")
        fp_layer = lyr_node[1] if lyr_node else "F.Cu"
        fx, fy = float(at[1]), float(at[2])
        ref = ""
        for p in child_nodes(fp, "property"):
            if len(p) >= 3 and p[1] == "Reference":
                ref = p[2]
        if ref and not ref.startswith("H"):
            pcb_refs.add(ref)

        rect = first_child(fp, "fp_rect")
        if rect and ref and not ref.startswith("H"):
            st = first_child(rect, "start")
            en = first_child(rect, "end")
            bw = abs(float(en[1]) - float(st[1]))
            bh = abs(float(en[2]) - float(st[2]))
            bodies_by_layer[fp_layer].append({"ref": ref, "x": fx, "y": fy, "w": bw, "h": bh})
            body_r = math.hypot(abs(fx - BOARD_CX) + bw / 2.0, abs(fy - BOARD_CY) + bh / 2.0)
            if ref != "BT1" and body_r > BOARD_RADIUS - 0.25:
                errors.append(f"Component body edge overhang: {ref} reaches r={body_r:.2f}mm")

        for pad in child_nodes(fp, "pad"):
            pad_type = pad[2]
            pat = first_child(pad, "at")
            psz = first_child(pad, "size")
            plyrs = first_child(pad, "layers")
            pnet = first_child(pad, "net")
            px, py = fx + float(pat[1]), fy + float(pat[2])
            pw, ph = float(psz[1]), float(psz[2])
            net_name = pnet[2] if pnet and len(pnet) >= 3 else ""

            # Edge clearance check (every corner of pad must lie within R - MIN_EDGE_CLEARANCE)
            max_r = math.hypot(abs(px - BOARD_CX) + pw / 2.0, abs(py - BOARD_CY) + ph / 2.0)
            if pad_type == "smd" and max_r > BOARD_RADIUS - MIN_EDGE_CLEARANCE:
                errors.append(
                    f"Pad edge clearance violation: {ref}.{pad[1]} reaches r={max_r:.2f}mm (limit {BOARD_RADIUS - MIN_EDGE_CLEARANCE:.2f}mm)"
                )

            # RF antenna keepout check (no SMD pads allowed in y < 89.5mm)
            if pad_type == "smd" and (py - ph / 2.0) < RF_KEEPOUT_Y:
                errors.append(f"RF antenna keepout violation by pad {ref}.{pad[1]} at y={py - ph/2.0:.2f}mm < {RF_KEEPOUT_Y}mm")

            if pad_type == "smd" and plyrs:
                for tok in plyrs[1:]:
                    if tok in ("F.Cu", "B.Cu"):
                        pads_by_layer[tok].append(
                            {"ref": ref, "num": pad[1], "x": px, "y": py, "w": pw, "h": ph, "net": net_name}
                        )

    # Check component body-to-body mechanical clearance on same side
    for lyr, bodies in bodies_by_layer.items():
        for i in range(len(bodies)):
            a = bodies[i]
            for j in range(i + 1, len(bodies)):
                b = bodies[j]
                dx = max(0.0, abs(a["x"] - b["x"]) - (a["w"] + b["w"]) / 2.0)
                dy = max(0.0, abs(a["y"] - b["y"]) - (a["h"] + b["h"]) / 2.0)
                if dx == 0.0 and dy == 0.0:
                    errors.append(f"Component body overlap on {lyr}: {a['ref']} overlaps {b['ref']}")

    # Check pad-to-pad clearance on same copper layer for different nets
    for lyr, pads in pads_by_layer.items():
        for i in range(len(pads)):
            a = pads[i]
            for j in range(i + 1, len(pads)):
                b = pads[j]
                if a["ref"] == b["ref"] or (a["net"] and a["net"] == b["net"]):
                    continue
                dx = max(0.0, abs(a["x"] - b["x"]) - (a["w"] + b["w"]) / 2.0)
                dy = max(0.0, abs(a["y"] - b["y"]) - (a["h"] + b["h"]) / 2.0)
                dist = math.hypot(dx, dy)
                if dist < MIN_PAD_CLEARANCE:
                    errors.append(
                        f"Pad clearance violation on {lyr}: {a['ref']}.{a['num']}({a['net']}) vs {b['ref']}.{b['num']}({b['net']}) gap={dist:.3f}mm"
                    )

    # Tracks
    segments = child_nodes(tree, "segment")
    for idx, seg in enumerate(segments):
        w = float(first_child(seg, "width")[1])
        if w < MIN_TRACK_WIDTH - 1e-6:
            errors.append(f"Track #{idx} width {w:.3f}mm < min {MIN_TRACK_WIDTH:.3f}mm")

    # Vias
    vias = child_nodes(tree, "via")
    for idx, via in enumerate(vias):
        vat = first_child(via, "at")
        vx, vy = float(vat[1]), float(vat[2])
        vsz = float(first_child(via, "size")[1])
        vdr = float(first_child(via, "drill")[1])
        if vsz < MIN_VIA_DIAM - 1e-6:
            errors.append(f"Via #{idx} diameter {vsz:.3f}mm < {MIN_VIA_DIAM:.3f}mm")
        if vdr < MIN_VIA_DRILL - 1e-6:
            errors.append(f"Via #{idx} drill {vdr:.3f}mm < {MIN_VIA_DRILL:.3f}mm")
        if vy < RF_KEEPOUT_Y:
            errors.append(f"Via #{idx} violates RF keepout zone at y={vy:.2f}mm")
        if math.hypot(vx - BOARD_CX, vy - BOARD_CY) + vsz / 2.0 > BOARD_RADIUS - MIN_EDGE_CLEARANCE:
            errors.append(f"Via #{idx} too close to board edge")

    # Cross-check schematic vs PCB components (ANT1 is PCB trace feature)
    expected_pcb = {r for r in sch_refs if r != "ANT1"}
    missing = expected_pcb - pcb_refs
    extra = pcb_refs - expected_pcb
    if missing:
        errors.append(f"Components in schematic missing on PCB: {sorted(missing)}")
    if extra:
        errors.append(f"Components on PCB missing in schematic: {sorted(extra)}")

    return errors, {
        "footprint_count": len(pcb_refs),
        "track_count": len(segments),
        "via_count": len(vias),
        "top_pads": len(pads_by_layer["F.Cu"]),
        "bot_pads": len(pads_by_layer["B.Cu"]),
    }


def verify_production_bundle() -> tuple[list[str], dict]:
    errors: list[str] = []
    zip_path = PROD_DIR / "findtag-ble-gerber.zip"
    if not zip_path.exists():
        return ["Missing findtag-ble-gerber.zip"], {}

    required_files = {
        "findtag-ble-F_Cu.gtl",
        "findtag-ble-B_Cu.gbl",
        "findtag-ble-F_Mask.gts",
        "findtag-ble-B_Mask.gbs",
        "findtag-ble-F_Silkscreen.gto",
        "findtag-ble-B_Silkscreen.gbo",
        "findtag-ble-F_Paste.gtp",
        "findtag-ble-B_Paste.gbp",
        "findtag-ble-Edge_Cuts.gm1",
        "findtag-ble-PTH.drl",
        "findtag-ble-NPTH.drl",
    }
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
        missing = required_files - names
        if missing:
            errors.append(f"Gerber ZIP missing files: {sorted(missing)}")
        for name in sorted(names):
            data = zf.read(name).decode("utf-8")
            if name.endswith(".drl"):
                if "M48" not in data or "M30" not in data:
                    errors.append(f"Invalid Excellon drill syntax in {name}")
            else:
                if "%FSLAX46Y46*%" not in data or "M02*" not in data:
                    errors.append(f"Invalid RS-274X Gerber syntax in {name}")

    bom_path = PROD_DIR / "jlcpcb-bom.csv"
    cpl_path = PROD_DIR / "jlcpcb-cpl.csv"
    bom_refs: set[str] = set()
    cpl_refs: set[str] = set()
    with bom_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())
    with cpl_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.add(row["Designator"].strip())
    if bom_refs != cpl_refs:
        errors.append(f"JLCPCB BOM vs CPL mismatch: bom-cpl={sorted(bom_refs - cpl_refs)}, cpl-bom={sorted(cpl_refs - bom_refs)}")

    return errors, {
        "gerber_files": len(names),
        "gerber_zip_bytes": zip_path.stat().st_size,
        "jlcpcb_smt_parts": len(cpl_refs),
    }


def main() -> int:
    erc_errors, erc_stats = verify_erc(KICAD_DIR / "findtag-ble.kicad_sch")
    drc_errors, drc_stats = verify_drc(KICAD_DIR / "findtag-ble.kicad_pcb", erc_stats.get("refs", []))
    prod_errors, prod_stats = verify_production_bundle()

    report = {
        "ok": not (erc_errors or drc_errors or prod_errors),
        "checker": "verify_kicad_erc_drc.py (Python S-expression static ERC/DRC verifier; kicad-cli not installed in sandbox)",
        "erc": {"error_count": len(erc_errors), "errors": erc_errors, "stats": erc_stats},
        "drc": {"error_count": len(drc_errors), "errors": drc_errors, "stats": drc_stats},
        "production": {"error_count": len(prod_errors), "errors": prod_errors, "stats": prod_stats},
    }
    (PROD_DIR / "erc-drc-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
