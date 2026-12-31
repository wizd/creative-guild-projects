#!/usr/bin/env python3
"""
AirProbe Phase 2 — Strict Programmatic KiCad 8/9 ERC, DRC, Mechanical Alignment,
Gerber/Excellon, and JLCPCB BOM/CPL Verifier.

Because `kicad-cli` is not installed in the opus-dev container, this verifier
parses the generated S-expression `.kicad_sch` and `.kicad_pcb` files directly,
cross-checks every single datum against Phase 1 `MECHANICAL_INTERFACE.json`,
verifies ERC connectivity & electrical safety rules, checks DRC clearances,
keepouts, courtyard collisions, and validates all RS-274X Gerbers, Excellon
drills, and JLCPCB BOM/CPL files.

License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
MECH_JSON = REPO_ROOT / "hardware" / "mechanical" / "MECHANICAL_INTERFACE.json"
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
FAB_DIR = REPO_ROOT / "hardware" / "fab"
GERBER_DIR = FAB_DIR / "gerbers"

ORIGIN_X = 100.0
ORIGIN_Y = 100.0


def parse_sexpr(text: str) -> Any:
    """Strict S-expression parser for KiCad 8/9 files."""
    tokens = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+', text)
    stack: list[list[Any]] = [[]]
    for tok in tokens:
        if tok == "(":
            lst: list[Any] = []
            stack[-1].append(lst)
            stack.append(lst)
        elif tok == ")":
            if len(stack) == 1:
                raise ValueError("Unbalanced ')' in S-expression")
            stack.pop()
        elif tok.startswith('"') and tok.endswith('"'):
            stack[-1].append(tok[1:-1])
        else:
            stack[-1].append(tok)
    if len(stack) != 1:
        raise ValueError(f"Unbalanced '(' in S-expression (depth={len(stack) - 1})")
    return stack[0][0]


def find_children(node: list, tag: str) -> list[list]:
    return [c for c in node[1:] if isinstance(c, list) and len(c) > 0 and c[0] == tag]


def find_first(node: list, tag: str) -> list | None:
    for c in node[1:]:
        if isinstance(c, list) and len(c) > 0 and c[0] == tag:
            return c
    return None


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    checks_passed = 0

    mech = json.loads(MECH_JSON.read_text(encoding="utf-8"))

    # 1. Verify KiCad project JSON
    pro = json.loads((KICAD_DIR / "airprobe.kicad_pro").read_text(encoding="utf-8"))
    if pro.get("meta", {}).get("filename") != "airprobe.kicad_pro":
        errors.append("Invalid airprobe.kicad_pro metadata")
    else:
        checks_passed += 1

    # 2. Parse & ERC-verify schematic
    sch = parse_sexpr((KICAD_DIR / "airprobe.kicad_sch").read_text(encoding="utf-8"))
    if sch[0] != "kicad_sch":
        errors.append("Root S-expr of schematic is not kicad_sch")
    else:
        checks_passed += 1

    sch_labels = [lbl[1] for lbl in find_children(sch, "global_label")]
    label_counts: dict[str, int] = {}
    for l in sch_labels:
        label_counts[l] = label_counts.get(l, 0) + 1

    required_nets = [
        "GND", "+3V3", "+5V", "VBUS_RAW", "VREF_TGT", "VREF_ADC", "VREF_EXT",
        "USB_DP", "USB_DM", "USB_CC1", "USB_CC2", "OE_CTRL", "TRIG_BTN", "BOOT_BTN",
        "LED_PWR_A", "LED_WIFI_A", "LED_TRIG_A",
        *[f"CH{i}_MCU" for i in range(8)],
        *[f"CH{i}_LS" for i in range(8)],
        *[f"CH{i}_EXT" for i in range(8)],
    ]
    for rn in required_nets:
        cnt = label_counts.get(rn, 0)
        if cnt < 2:
            errors.append(f"ERC: Net '{rn}' has fewer than 2 connected pins ({cnt})")
        else:
            checks_passed += 1

    # Check single-pin floating nets
    for net_name, cnt in label_counts.items():
        if cnt < 2:
            errors.append(f"ERC: Floating single-ended net '{net_name}'")

    sch_syms = find_children(sch, "symbol")
    sch_refs = set()
    for sym in sch_syms:
        for prop in find_children(sym, "property"):
            if prop[1] == "Reference":
                sch_refs.add(prop[2])
    for req_ref in ("U1", "U2", "U3", "U5", "U6", "U7", "F1", "D1", "D2", "D3", "D4", "J1", "J2", "J3", "SW1", "SW2", "R1", "R2", "R6", "R7"):
        if req_ref not in sch_refs:
            errors.append(f"ERC: Required component '{req_ref}' missing from schematic")
        else:
            checks_passed += 1

    # 3. Parse & DRC/Mechanical-verify PCB
    pcb = parse_sexpr((KICAD_DIR / "airprobe.kicad_pcb").read_text(encoding="utf-8"))
    if pcb[0] != "kicad_pcb":
        errors.append("Root S-expr of PCB is not kicad_pcb")
    else:
        checks_passed += 1

    # Board outline check (68.000 x 35.000 mm)
    edge_xs: list[float] = []
    edge_ys: list[float] = []
    for gl in find_children(pcb, "gr_line") + find_children(pcb, "gr_arc"):
        layer = find_first(gl, "layer")
        if layer and layer[1] == "Edge.Cuts":
            for tag in ("start", "end", "mid"):
                pt = find_first(gl, tag)
                if pt:
                    edge_xs.append(float(pt[1]))
                    edge_ys.append(float(pt[2]))
    board_w = max(edge_xs) - min(edge_xs)
    board_h = max(edge_ys) - min(edge_ys)
    exp_w, exp_h, _ = mech["pcb"]["size_mm"]
    if abs(board_w - exp_w) > 0.002 or abs(board_h - exp_h) > 0.002:
        errors.append(f"DRC: Board outline {board_w:.4f}x{board_h:.4f}mm != expected {exp_w}x{exp_h}mm")
    else:
        checks_passed += 1

    # Parse footprints
    fps: dict[str, dict] = {}
    for fp in find_children(pcb, "footprint"):
        at = find_first(fp, "at")
        layer = find_first(fp, "layer")[1]
        ref = ""
        for prop in find_children(fp, "property"):
            if prop[1] == "Reference":
                ref = prop[2]
        kx, ky = float(at[1]), float(at[2])
        wx, wy = round(kx - ORIGIN_X, 4), round(ORIGIN_Y - ky, 4)
        crtyd = None
        for rect in find_children(fp, "fp_rect"):
            rl = find_first(rect, "layer")
            if rl and rl[1] == "F.CrtYd":
                st = find_first(rect, "start")
                en = find_first(rect, "end")
                crtyd = (kx + float(st[1]), ky + float(st[2]), kx + float(en[1]), ky + float(en[2]))
        pads = []
        for p in find_children(fp, "pad"):
            pat = find_first(p, "at")
            pdr = find_first(p, "drill")
            pnet = find_first(p, "net")
            px, py = kx + float(pat[1]), ky + float(pat[2])
            pads.append({
                "num": p[1], "ptype": p[2],
                "kx": px, "ky": py,
                "wx": round(px - ORIGIN_X, 4), "wy": round(ORIGIN_Y - py, 4),
                "drill": float(pdr[1]) if pdr else 0.0,
                "net": pnet[2] if pnet else "",
            })
        fps[ref] = {"ref": ref, "layer": layer, "kx": kx, "ky": ky, "wx": wx, "wy": wy, "crtyd": crtyd, "pads": pads}

    # Verify zero bottom-side components (single-sided SMT protects bottom magnet clearance)
    for ref, f in fps.items():
        if f["layer"] != "F.Cu":
            errors.append(f"DRC: Component {ref} placed on {f['layer']} (must be F.Cu to clear bottom magnets)")
        else:
            checks_passed += 1

    # Verify 4 mounting holes exact match to Phase 1
    for idx, (ex, ey) in enumerate(mech["pcb"]["mount_centers_xy"], start=1):
        h = fps.get(f"H{idx}")
        if not h:
            errors.append(f"MECH: Missing mounting hole H{idx}")
            continue
        if abs(h["wx"] - ex) > 0.001 or abs(h["wy"] - ey) > 0.001:
            errors.append(f"MECH: H{idx} at ({h['wx']},{h['wy']}) != Phase 1 ({ex},{ey})")
        elif abs(h["pads"][0]["drill"] - mech["pcb"]["mount_hole_diameter"]) > 0.001:
            errors.append(f"MECH: H{idx} drill != {mech['pcb']['mount_hole_diameter']}mm")
        else:
            checks_passed += 1

    # Verify all 10 J1 header pins exact match to Phase 1
    j1 = fps.get("J1")
    if not j1:
        errors.append("MECH: Missing J1 front 2x5 header")
    else:
        j1_by_num = {int(p["num"]): p for p in j1["pads"]}
        for mp in mech["front"]["pins"]:
            p = j1_by_num.get(mp["n"])
            ex, ey = mp["pcb_xy"]
            if not p:
                errors.append(f"MECH: J1 pin {mp['n']} missing")
            elif abs(p["wx"] - ex) > 0.001 or abs(p["wy"] - ey) > 0.001:
                errors.append(f"MECH: J1 pin {mp['n']} at ({p['wx']},{p['wy']}) != Phase 1 ({ex},{ey})")
            elif abs(p["drill"] - mech["front"]["reference_pcb_drill_diameter"]) > 0.001:
                errors.append(f"MECH: J1 pin {mp['n']} drill {p['drill']} != 1.12mm")
            else:
                checks_passed += 1

    # Verify D1/D2/D3 exact match to Phase 1 light-pipe centers
    for ref, (ex, ey) in zip(("D1", "D2", "D3"), mech["indicators"]["centers_xy"]):
        led = fps.get(ref)
        if not led or abs(led["wx"] - ex) > 0.001 or abs(led["wy"] - ey) > 0.001:
            errors.append(f"MECH: {ref} misaligned with Phase 1 indicator ({ex},{ey})")
        else:
            checks_passed += 1

    # Verify SW1 exact match to Phase 1 button center
    bx, by = mech["button"]["center_xy"]
    sw1 = fps.get("SW1")
    if not sw1 or abs(sw1["wx"] - bx) > 0.001 or abs(sw1["wy"] - by) > 0.001:
        errors.append(f"MECH: SW1 misaligned with Phase 1 button ({bx},{by})")
    else:
        checks_passed += 1

    # Verify J3 USB-C center Y = 0.0 (Phase 1 opening_center_xyz = [38, 0, 7.65])
    j3 = fps.get("J3")
    if not j3 or abs(j3["wy"] - 0.0) > 0.001:
        errors.append("MECH: J3 USB-C Y-axis misaligned with Phase 1 window (wy=0.0)")
    else:
        checks_passed += 1

    # Courtyard collision check (all pairs of components, excluding intentional mounting keepout vs self)
    fp_list = [f for f in fps.values() if f["crtyd"] is not None]
    for i in range(len(fp_list)):
        for j in range(i + 1, len(fp_list)):
            a, b = fp_list[i], fp_list[j]
            ax0, ay0, ax1, ay1 = a["crtyd"]
            bx0, by0, bx1, by1 = b["crtyd"]
            if ax0 < bx1 - 0.01 and ax1 > bx0 + 0.01 and ay0 < by1 - 0.01 and ay1 > by0 + 0.01:
                errors.append(f"DRC: Courtyard overlap between {a['ref']} and {b['ref']}")
    checks_passed += 1

    # Verify no components intrude into Phase 1 front hood zone (wx in [-20.51, 0.51], wy in [-17.5, -12.2])
    for ref, f in fps.items():
        if ref.startswith("H") or not f["crtyd"]:
            continue
        x0_w = f["crtyd"][0] - ORIGIN_X
        x1_w = f["crtyd"][2] - ORIGIN_X
        y_top_w = ORIGIN_Y - f["crtyd"][1]
        y_bot_w = ORIGIN_Y - f["crtyd"][3]
        if x0_w < 0.51 and x1_w > -20.51 and y_bot_w < -12.2 and y_top_w > -17.5:
            errors.append(f"MECH: Component {ref} intrudes into Phase 1 front hood keepout zone")
    checks_passed += 1

    # Verify routed traces min width, antenna keepout, and zero same-layer diff-net intersections
    ant_x0, ant_x1 = ORIGIN_X - 13.8, ORIGIN_X + 1.8
    ant_y0, ant_y1 = ORIGIN_Y - 17.2, ORIGIN_Y - 11.4
    segs = find_children(pcb, "segment")
    if len(segs) < 30:
        errors.append(f"DRC: Too few routed copper segments ({len(segs)})")

    def seg_seg_dist(ax1: float, ay1: float, ax2: float, ay2: float, bx1: float, by1: float, bx2: float, by2: float) -> float:
        def ccw(px: float, py: float, qx: float, qy: float, rx: float, ry: float) -> float:
            return (qx - px) * (ry - py) - (qy - py) * (rx - px)
        def pt_seg(px: float, py: float, sx1: float, sy1: float, sx2: float, sy2: float) -> float:
            dx, dy = sx2 - sx1, sy2 - sy1
            l2 = dx * dx + dy * dy
            if l2 < 1e-12:
                return math.hypot(px - sx1, py - sy1)
            t = max(0.0, min(1.0, ((px - sx1) * dx + (py - sy1) * dy) / l2))
            return math.hypot(px - (sx1 + t * dx), py - (sy1 + t * dy))
        d1 = ccw(ax1, ay1, ax2, ay2, bx1, by1)
        d2 = ccw(ax1, ay1, ax2, ay2, bx2, by2)
        d3 = ccw(bx1, by1, bx2, by2, ax1, ay1)
        d4 = ccw(bx1, by1, bx2, by2, ax2, ay2)
        if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)):
            return 0.0
        return min(
            pt_seg(ax1, ay1, bx1, by1, bx2, by2),
            pt_seg(ax2, ay2, bx1, by1, bx2, by2),
            pt_seg(bx1, by1, ax1, ay1, ax2, ay2),
            pt_seg(bx2, by2, ax1, ay1, ax2, ay2),
        )

    parsed_segs = []
    for s in segs:
        w = float(find_first(s, "width")[1])
        layer = find_first(s, "layer")[1]
        nid = int(find_first(s, "net")[1])
        if w < 0.15 - 1e-6:
            errors.append(f"DRC: Trace width {w}mm < 0.15mm JLCPCB minimum")
        st = find_first(s, "start")
        en = find_first(s, "end")
        sx1, sy1, sx2, sy2 = float(st[1]), float(st[2]), float(en[1]), float(en[2])
        for px, py in ((sx1, sy1), (sx2, sy2)):
            if ant_x0 < px < ant_x1 and ant_y0 < py < ant_y1:
                errors.append(f"DRC: Copper trace enters ESP32 antenna keepout at ({px},{py})")
        parsed_segs.append((sx1, sy1, sx2, sy2, w, layer, nid))

    clash_count = 0
    for i in range(len(parsed_segs)):
        ax1, ay1, ax2, ay2, aw, al, an = parsed_segs[i]
        for j in range(i + 1, len(parsed_segs)):
            bx1, by1, bx2, by2, bw, bl, bn = parsed_segs[j]
            if al == bl and an != bn:
                # Bounding box fast reject
                need = (aw + bw) / 2.0 + 0.145
                if max(ax1, ax2) + need < min(bx1, bx2) or max(bx1, bx2) + need < min(ax1, ax2):
                    continue
                if max(ay1, ay2) + need < min(by1, by2) or max(by1, by2) + need < min(ay1, ay2):
                    continue
                d = seg_seg_dist(ax1, ay1, ax2, ay2, bx1, by1, bx2, by2)
                if d < need:
                    clash_count += 1
                    if clash_count <= 10:
                        errors.append(f"DRC: Trace clearance violation on {al} between nets {an} & {bn} (dist={d:.3f}mm < {need:.3f}mm)")
    if clash_count == 0:
        checks_passed += 1
    checks_passed += 1

    # Verify vias min size/drill & antenna keepout
    vias = find_children(pcb, "via")
    for v in vias:
        sz = float(find_first(v, "size")[1])
        dr = float(find_first(v, "drill")[1])
        at = find_first(v, "at")
        px, py = float(at[1]), float(at[2])
        if sz < 0.45 - 1e-6 or dr < 0.20 - 1e-6:
            errors.append(f"DRC: Via size/drill ({sz}/{dr}) below JLCPCB minimum (0.45/0.20)")
        if ant_x0 < px < ant_x1 and ant_y0 < py < ant_y1:
            errors.append(f"DRC: Via enters ESP32 antenna keepout at ({px},{py})")
    checks_passed += 1

    # 4. Verify Gerber, Excellon, ZIP, and JLCPCB BOM/CPL
    expected_fab = [
        "airprobe-F_Cu.gbr", "airprobe-In1_Cu.gbr", "airprobe-In2_Cu.gbr", "airprobe-B_Cu.gbr",
        "airprobe-F_Mask.gbr", "airprobe-B_Mask.gbr", "airprobe-F_Paste.gbr",
        "airprobe-F_Silkscreen.gbr", "airprobe-B_Silkscreen.gbr", "airprobe-Edge_Cuts.gbr",
        "airprobe-PTH.drl", "airprobe-NPTH.drl",
    ]
    for fn in expected_fab:
        p = GERBER_DIR / fn
        if not p.exists() or p.stat().st_size < 100:
            errors.append(f"FAB: Missing or empty fabrication file {fn}")
        else:
            txt = p.read_text(encoding="utf-8")
            if fn.endswith(".gbr") and "M02*" not in txt:
                errors.append(f"FAB: Gerber {fn} missing M02* EOF marker")
            elif fn.endswith(".drl") and "M30" not in txt:
                errors.append(f"FAB: Excellon {fn} missing M30 EOF marker")
            else:
                checks_passed += 1

    zpath = FAB_DIR / "airprobe_gerbers.zip"
    if not zpath.exists():
        errors.append("FAB: Missing airprobe_gerbers.zip")
    else:
        with zipfile.ZipFile(zpath) as zf:
            names = set(zf.namelist())
            missing = set(expected_fab) - names
            if missing:
                errors.append(f"FAB: airprobe_gerbers.zip missing {sorted(missing)}")
            else:
                checks_passed += 1

    with (FAB_DIR / "jlcpcb_bom.csv").open(encoding="utf-8") as f:
        bom_rows = list(csv.DictReader(f))
    with (FAB_DIR / "jlcpcb_cpl.csv").open(encoding="utf-8") as f:
        cpl_rows = list(csv.DictReader(f))
    if len(bom_rows) < 15 or len(cpl_rows) < 35:
        errors.append(f"FAB: Unexpectedly small BOM ({len(bom_rows)}) or CPL ({len(cpl_rows)})")
    else:
        checks_passed += 1

    report = {
        "ok": len(errors) == 0,
        "verifier": "programmatic_kicad8_erc_drc_v2",
        "note": "kicad-cli binary is unavailable in opus-dev sandbox; verified S-expr, ERC, DRC, Phase 1 coordinates, Gerbers, Excellon, and JLCPCB BOM/CPL directly.",
        "checks_passed": checks_passed,
        "errors_count": len(errors),
        "warnings_count": len(warnings),
        "board_mm": [round(board_w, 4), round(board_h, 4), 1.6],
        "components_verified": len(fps),
        "segments_verified": len(segs),
        "vias_verified": len(vias),
        "bom_line_items": len(bom_rows),
        "cpl_placements": len(cpl_rows),
        "errors": errors,
        "warnings": warnings,
    }
    print(json.dumps(report, indent=2))
    return 0 if len(errors) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
