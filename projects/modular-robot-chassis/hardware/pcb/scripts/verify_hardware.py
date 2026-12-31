#!/usr/bin/env python3
"""Independent ERC, geometric PCB DRC, Firmware Pin-Sync, BOM/CPL, and Gerber verifier
for Maker Guild #32 R150 Motor Driver PCB (KiCad 8).
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
import zipfile
from pathlib import Path


def check_balanced_sexpr(text: str, name: str) -> list[str]:
    errs: list[str] = []
    depth = 0
    in_str = False
    esc = False
    for ch in text:
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    errs.append(f"{name}: unbalanced closing parenthesis")
                    return errs
    if in_str or depth != 0:
        errs.append(f"{name}: unclosed string or parenthesis (depth={depth})")
    return errs


def segs_intersect(
    a1: tuple[float, float], a2: tuple[float, float],
    b1: tuple[float, float], b2: tuple[float, float],
) -> bool:
    """Return True if two closed line segments intersect."""
    def ccw(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    # Quick AABB reject
    if max(a1[0], a2[0]) < min(b1[0], b2[0]) - 1e-6 or max(b1[0], b2[0]) < min(a1[0], a2[0]) - 1e-6:
        return False
    if max(a1[1], a2[1]) < min(b1[1], b2[1]) - 1e-6 or max(b1[1], b2[1]) < min(a1[1], a2[1]) - 1e-6:
        return False

    d1, d2 = ccw(a1, a2, b1), ccw(a1, a2, b2)
    d3, d4 = ccw(b1, b2, a1), ccw(b1, b2, a2)
    if ((d1 > 1e-6 and d2 < -1e-6) or (d1 < -1e-6 and d2 > 1e-6)) and (
        (d3 > 1e-6 and d4 < -1e-6) or (d3 < -1e-6 and d4 > 1e-6)
    ):
        return True
    # Collinear overlap check
    return bool(abs(d1) < 1e-06 and abs(d2) < 1e-06 and abs(d3) < 1e-06 and abs(d4) < 1e-06)


def main() -> int:
    repo = Path(__file__).resolve().parents[2]
    kicad_dir = repo / "hardware" / "kicad"
    fab_dir = repo / "hardware" / "fab"
    board_h = repo / "firmware" / "main" / "board_config.h"

    errors: list[str] = []
    warnings: list[str] = []

    # 1. Validate KiCad 8 project files
    pro_path = kicad_dir / "r150_motor_board.kicad_pro"
    sch_path = kicad_dir / "r150_motor_board.kicad_sch"
    pcb_path = kicad_dir / "r150_motor_board.kicad_pcb"

    pro_data = json.loads(pro_path.read_text(encoding="utf-8"))
    if pro_data.get("meta", {}).get("version") != 1:
        errors.append("Invalid .kicad_pro version")

    sch_txt = sch_path.read_text(encoding="utf-8")
    pcb_txt = pcb_path.read_text(encoding="utf-8")
    errors.extend(check_balanced_sexpr(sch_txt, sch_path.name))
    errors.extend(check_balanced_sexpr(pcb_txt, pcb_path.name))

    if "(version 20231120)" not in sch_txt:
        errors.append("Schematic missing KiCad 8 version 20231120")
    if "(version 20240108)" not in pcb_txt:
        errors.append("PCB missing KiCad 8 version 20240108")

    # 2. Parse PCB footprints, courtyards, pads, segments, vias, nets
    nets: dict[int, str] = {}
    for m in re.finditer(r'\(net (\d+) "([^"]*)"\)', pcb_txt):
        nets[int(m.group(1))] = m.group(2)

    fp_blocks = pcb_txt.split('  (footprint ')[1:]
    footprints: dict[str, dict] = {}
    net_pin_counts: dict[str, int] = {}
    esp32_pin_to_net: dict[str, str] = {}

    for blk in fp_blocks:
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', blk)
        at_m = re.search(r'\(at ([\-\d.]+) ([\-\d.]+)(?: ([\-\d.]+))?\)', blk)
        cy_m = re.search(r'\(fp_rect \(start ([\-\d.]+) ([\-\d.]+)\) \(end ([\-\d.]+) ([\-\d.]+)\)[^)]*\(stroke[^)]*\(width[^)]*\)\s*\(type[^)]*\)\)\s*\(fill none\)\s*\(layer "F\.CrtYd"\)', blk)
        if not ref_m or not at_m:
            errors.append("Malformed footprint block in PCB")
            continue
        ref = ref_m.group(1)
        x, y = float(at_m.group(1)), float(at_m.group(2))
        rot = float(at_m.group(3) or 0.0)
        if ref in footprints:
            errors.append(f"Duplicate PCB reference designator: {ref}")
        w = h = 2.0
        if cy_m:
            w = abs(float(cy_m.group(3)) - float(cy_m.group(1)))
            h = abs(float(cy_m.group(4)) - float(cy_m.group(2)))
            if round(rot) % 180 == 90:
                w, h = h, w
        footprints[ref] = {"x": x, "y": y, "rot": rot, "w": w, "h": h}

        for pm in re.finditer(r'\(pad "([^"]+)".*?\(net (\d+) "([^"]*)"\)', blk):
            pnum, _, net_name = pm.group(1), int(pm.group(2)), pm.group(3)
            if net_name:
                net_pin_counts[net_name] = net_pin_counts.get(net_name, 0) + 1
                if ref == "U1":
                    esp32_pin_to_net[pnum] = net_name

    # Check single-pin floating nets (ERC)
    floating = [n for n, cnt in net_pin_counts.items() if cnt < 2]
    if floating:
        errors.append(f"ERC single-pin floating nets: {floating}")

    # Check R150 M3 mounting holes (80.0 x 60.0 mm pitch)
    expected_holes = {"H1": (4.0, 4.0), "H2": (84.0, 4.0), "H3": (4.0, 64.0), "H4": (84.0, 64.0)}
    for href, (ex, ey) in expected_holes.items():
        if href not in footprints:
            errors.append(f"Missing mounting hole {href}")
        else:
            fx, fy = footprints[href]["x"], footprints[href]["y"]
            if math.hypot(fx - ex, fy - ey) > 0.01:
                errors.append(f"{href} misaligned: ({fx},{fy}) != ({ex},{ey})")

    # Check all components inside board boundary & zero courtyard overlaps
    refs = sorted(footprints.keys())
    for ref in refs:
        fp = footprints[ref]
        if fp["x"] - fp["w"] / 2 < -0.5 or fp["x"] + fp["w"] / 2 > 88.5 or fp["y"] - fp["h"] / 2 < -0.5 or fp["y"] + fp["h"] / 2 > 68.5:
            errors.append(f"DRC boundary: {ref} courtyard extends outside 88x68 mm board")

    overlaps: list[str] = []
    for i in range(len(refs)):
        a = footprints[refs[i]]
        for j in range(i + 1, len(refs)):
            b = footprints[refs[j]]
            ox = (a["w"] + b["w"]) / 2.0 - abs(a["x"] - b["x"])
            oy = (a["h"] + b["h"]) / 2.0 - abs(a["y"] - b["y"])
            if ox > 0.05 and oy > 0.05:
                overlaps.append(f"{refs[i]}<->{refs[j]} ({ox:.2f}x{oy:.2f}mm)")
    if overlaps:
        errors.append(f"DRC courtyard overlaps ({len(overlaps)}): {', '.join(overlaps[:10])}")

    # 3. Check segments & vias (widths, drills, same-layer different-net shorts)
    segs: list[tuple[float, float, float, float, float, str, int]] = []
    for sm in re.finditer(
        r'\(segment \(start ([\-\d.]+) ([\-\d.]+)\) \(end ([\-\d.]+) ([\-\d.]+)\) \(width ([\d.]+)\) \(layer "([^"]+)"\) \(net (\d+)\)',
        pcb_txt,
    ):
        x1, y1, x2, y2, w, lay, nid = (
            float(sm.group(1)), float(sm.group(2)), float(sm.group(3)), float(sm.group(4)),
            float(sm.group(5)), sm.group(6), int(sm.group(7)),
        )
        if w < 0.20 - 1e-6:
            errors.append(f"DRC min track width violation: {w} mm on net {nets.get(nid)}")
        segs.append((x1, y1, x2, y2, w, lay, nid))

    vias_count = 0
    for vm in re.finditer(r'\(via \(at ([\-\d.]+) ([\-\d.]+)\) \(size ([\d.]+)\) \(drill ([\d.]+)\)', pcb_txt):
        vias_count += 1
        sz, dr = float(vm.group(3)), float(vm.group(4))
        if dr < 0.30 - 1e-6:
            errors.append(f"DRC min via drill violation: {dr} mm")
        if (sz - dr) / 2.0 < 0.15 - 1e-6:
            errors.append(f"DRC min via annular ring violation: size={sz} drill={dr}")

    # Same-layer different-net track crossing check
    shorts = 0
    by_layer: dict[str, list[tuple[float, float, float, float, int]]] = {"F.Cu": [], "B.Cu": []}
    for x1, y1, x2, y2, _, lay, nid in segs:
        by_layer.setdefault(lay, []).append((x1, y1, x2, y2, nid))
    for lay, lsegs in by_layer.items():
        for i in range(len(lsegs)):
            a = lsegs[i]
            for j in range(i + 1, len(lsegs)):
                b = lsegs[j]
                if a[4] == b[4]:
                    continue
                if segs_intersect((a[0], a[1]), (a[2], a[3]), (b[0], b[1]), (b[2], b[3])):
                    shorts += 1
                    if shorts <= 5:
                        errors.append(f"DRC short on {lay}: net {nets.get(a[4])} crosses {nets.get(b[4])}")

    # 4. Firmware board_config.h <-> ESP32-WROOM-32E U1 pin synchronization check
    board_txt = board_h.read_text(encoding="utf-8")
    fw_pins: dict[str, int] = {}
    for pm in re.finditer(r"#define\s+(PIN_[A-Z0-9_]+)\s+(\d+)", board_txt):
        fw_pins[pm.group(1)] = int(pm.group(2))

    # Map ESP32-WROOM-32E module pin number -> GPIO number
    esp_pin_to_gpio = {
        "4": 36, "5": 39, "6": 34, "7": 35, "8": 32, "9": 33,
        "10": 25, "11": 26, "12": 27, "13": 14, "14": 12, "16": 13,
        "23": 15, "24": 2, "25": 0, "26": 4, "27": 16, "28": 17,
        "29": 5, "30": 18, "31": 19, "33": 21, "34": 3, "35": 1,
        "36": 22, "37": 23,
    }
    gpio_to_pcb_net = {esp_pin_to_gpio[p]: n for p, n in esp32_pin_to_net.items() if p in esp_pin_to_gpio}

    expected_fw_sync = {
        "PIN_MOTOR_L_IN1": "M_L_IN1",
        "PIN_MOTOR_L_IN2": "M_L_IN2",
        "PIN_MOTOR_R_IN1": "M_R_IN1",
        "PIN_MOTOR_R_IN2": "M_R_IN2",
        "PIN_MOTOR_NSLEEP": "M_NSLEEP",
        "PIN_MOTOR_NFAULT": "M_NFAULT",
        "PIN_ENC_L_A": "ENC_L_A",
        "PIN_ENC_L_B": "ENC_L_B",
        "PIN_ENC_R_A": "ENC_R_A",
        "PIN_ENC_R_B": "ENC_R_B",
        "PIN_SONAR_TRIG": "SONAR_TRIG",
        "PIN_SONAR_ECHO": "SONAR_ECHO",
        "PIN_VBAT_ADC": "VBAT_ADC",
        "PIN_I2C_SDA": "I2C_SDA",
        "PIN_I2C_SCL": "I2C_SCL",
        "PIN_SPI_SCK": "SPI_SCK",
        "PIN_SPI_MISO": "SPI_MISO",
        "PIN_SPI_MOSI": "SPI_MOSI",
        "PIN_SPI_CS": "SPI_CS",
        "PIN_UART_EXP_TX": "UART2_TX",
        "PIN_UART_EXP_RX": "UART2_RX",
        "PIN_STATUS_LED": "STATUS_LED",
        "PIN_BUZZER_DRV": "BUZZER_DRV",
    }
    for macro, expected_net in expected_fw_sync.items():
        gpio = fw_pins.get(macro)
        actual_net = gpio_to_pcb_net.get(gpio) if gpio is not None else None
        if actual_net != expected_net:
            errors.append(f"Pin-sync mismatch: {macro}=GPIO{gpio} -> PCB has '{actual_net}', expected '{expected_net}'")

    # 5. BOM <-> CPL <-> PCB cross-check
    bom_refs = set()
    with (fab_dir / "bom_jlcpcb.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if not re.match(r"^C\d+$", row["LCSC Part #"].strip()):
                errors.append(f"Invalid LCSC part # for {row['Designator']}: {row['LCSC Part #']}")
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())

    cpl_refs = set()
    with (fab_dir / "cpl_jlcpcb.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            cpl_refs.add(row["Designator"].strip())

    pcb_bom_refs = {r for r in footprints if not r.startswith("H")}
    if bom_refs != cpl_refs or bom_refs != pcb_bom_refs:
        errors.append(
            f"BOM/CPL/PCB designator mismatch: bom={len(bom_refs)} cpl={len(cpl_refs)} pcb={len(pcb_bom_refs)}"
        )

    # 6. Gerber ZIP & RS-274X / Excellon format validation
    zip_path = fab_dir / "r150_gerbers.zip"
    if not zip_path.exists():
        errors.append("Missing r150_gerbers.zip")
    else:
        with zipfile.ZipFile(zip_path) as zf:
            names = set(zf.namelist())
            required = {
                "r150_motor_board-F_Cu.gtl",
                "r150_motor_board-B_Cu.gbl",
                "r150_motor_board-F_Mask.gts",
                "r150_motor_board-B_Mask.gbs",
                "r150_motor_board-F_Silkscreen.gto",
                "r150_motor_board-B_Silkscreen.gbo",
                "r150_motor_board-Edge_Cuts.gm1",
                "r150_motor_board-PTH.drl",
            }
            missing = required - names
            if missing:
                errors.append(f"Gerber ZIP missing files: {sorted(missing)}")
            for fname in sorted(names):
                txt = zf.read(fname).decode("utf-8")
                if fname.endswith(".drl"):
                    if "M48" not in txt or "M30" not in txt:
                        errors.append(f"Invalid Excellon drill file: {fname}")
                else:
                    if "%FSLAX46Y46*%" not in txt or "M02*" not in txt:
                        errors.append(f"Invalid RS-274X Gerber file: {fname}")

    report = {
        "ok": len(errors) == 0,
        "footprints": len(footprints),
        "bom_components": len(bom_refs),
        "nets": len(nets) - 1,
        "track_segments": len(segs),
        "vias": vias_count,
        "fw_pin_sync_checked": len(expected_fw_sync),
        "errors": errors,
        "warnings": warnings,
    }
    print(json.dumps(report, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
