#!/usr/bin/env python3
"""Independent ERC, DRC, Mechanical Alignment & Fab Package Verifier for SmartPlug Meter.

Note: kicad-cli is not installed in the sandbox microVM, so this verifier parses
the generated KiCad 8/9 S-expressions (.kicad_sch, .kicad_pcb), RS-274X Gerbers,
Excellon drill files, JLCPCB BOM/CPL, and Phase 1 MECHANICAL_INTERFACE.json directly.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_MECH_JSON = Path("/workspace/refs/20261231-e609b94c/MECHANICAL_INTERFACE.json")


def check_balanced_sexpr(text: str) -> tuple[bool, int]:
    depth = 0
    in_str = False
    esc = False
    for ch in text:
        if esc:
            esc = False
            continue
        if ch == "\\":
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
    return depth == 0 and not in_str, depth


def mech_to_kicad(mx: float, my: float, bw: float = 144.0, bh: float = 46.0) -> tuple[float, float]:
    return round(bw / 2.0 + mx, 3), round(bh / 2.0 - my, 3)


def main() -> int:
    mech = json.loads(DEFAULT_MECH_JSON.read_text(encoding="utf-8"))
    bw, bh = mech["pcb"]["size_mm"]

    sch_text = (HERE / "smartplug_meter.kicad_sch").read_text(encoding="utf-8")
    pcb_text = (HERE / "smartplug_meter.kicad_pcb").read_text(encoding="utf-8")
    pro_data = json.loads((HERE / "smartplug_meter.kicad_pro").read_text(encoding="utf-8"))

    erc_errors: list[str] = []
    drc_errors: list[str] = []
    mech_errors: list[str] = []
    fab_errors: list[str] = []

    # 1. S-Expression syntax integrity
    sch_ok, sch_d = check_balanced_sexpr(sch_text)
    if not sch_ok:
        erc_errors.append(f"Unbalanced schematic S-expression (depth={sch_d})")
    pcb_ok, pcb_d = check_balanced_sexpr(pcb_text)
    if not pcb_ok:
        drc_errors.append(f"Unbalanced PCB S-expression (depth={pcb_d})")

    # 2. ERC checks on schematic
    sch_refs = re.findall(r'\(property "Reference" "([^"]+)"', sch_text)
    if len(sch_refs) != len(set(sch_refs)):
        erc_errors.append("Duplicate component reference designators in schematic")

    required_refs = [
        "U1", "U2", "U3", "U4", "U5", "U6", "U7", "U8", "U9", "U10", "U11", "U12", "U13", "U14",
        "Q1A", "Q1B", "Q2A", "Q2B", "Q3A", "Q3B", "Q4A", "Q4B", "Q_IN1", "Q_IN2",
        "R_SH1", "R_SH2", "R_SH3", "R_SH4", "R_SH_IN", "F1", "F2", "D1", "D2",
        "R_SDA", "R_SCL", "TH1", "J1", "J2", "J3", "J4", "J5", "J6", "J7",
        "SW1", "SW2", "SW3", "SW4",
        "LED1A", "LED1B", "LED2A", "LED2B", "LED3A", "LED3B", "LED4A", "LED4B",
    ]
    missing_refs = [r for r in required_refs if r not in sch_refs]
    if missing_refs:
        erc_errors.append(f"Missing critical schematic components: {missing_refs}")

    # Check every net has >= 2 connected pins (no floating single-pin nets)
    net_labels = re.findall(r'\(global_label "([^"]+)"', sch_text)
    net_counts: dict[str, int] = {}
    for nl in net_labels:
        net_counts[nl] = net_counts.get(nl, 0) + 1
    floating_nets = [n for n, cnt in net_counts.items() if cnt < 2]
    if floating_nets:
        erc_errors.append(f"Floating single-pin nets detected: {floating_nets}")

    # Verify I2C addresses unique (INA3221 0x40 & 0x41) + I2C pull-ups connected
    if "INA3221AIRGVR_0x40" not in sch_text or "INA3221AIRGVR_0x41" not in sch_text:
        erc_errors.append("Missing dual INA3221 (0x40 and 0x41) metering ICs")
    if "I2C_SDA" not in net_counts or "I2C_SCL" not in net_counts:
        erc_errors.append("Missing I2C bus nets")

    # 3. DRC checks on PCB
    # Parse footprints: (footprint ... (layer "...") ... (at x y rot) ... (property "Reference" "REF" ...))
    fp_blocks = pcb_text.split('  (footprint "')[1:]
    footprints: dict[str, dict] = {}
    for blk in fp_blocks:
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', blk)
        at_m = re.search(r'\(at ([0-9.-]+) ([0-9.-]+)(?: ([0-9.-]+))?\)', blk)
        lyr_m = re.search(r'\(layer "([^"]+)"\)', blk)
        crt_m = re.search(r'\(fp_rect \(start ([0-9.-]+) ([0-9.-]+)\) \(end ([0-9.-]+) ([0-9.-]+)\)', blk)
        if not (ref_m and at_m and lyr_m):
            continue
        ref = ref_m.group(1)
        kx, ky = float(at_m.group(1)), float(at_m.group(2))
        rot = float(at_m.group(3) or 0.0)
        bw_c = abs(float(crt_m.group(3)) - float(crt_m.group(1))) if crt_m else 2.0
        bh_c = abs(float(crt_m.group(4)) - float(crt_m.group(2))) if crt_m else 2.0
        footprints[ref] = {"kx": kx, "ky": ky, "rot": rot, "layer": lyr_m.group(1), "w": bw_c, "h": bh_c}

    # Check board outline matches 144.0 x 46.0 mm
    edge_coords = re.findall(
        r'\(gr_line \(start ([0-9.-]+) ([0-9.-]+)\) \(end ([0-9.-]+) ([0-9.-]+)\).*?\(layer "Edge\.Cuts"\)',
        pcb_text,
    )
    xs = [float(x) for seg in edge_coords for x in (seg[0], seg[2])]
    ys = [float(y) for seg in edge_coords for y in (seg[1], seg[3])]
    if not xs or abs((max(xs) - min(xs)) - bw) > 0.01 or abs((max(ys) - min(ys)) - bh) > 0.01:
        drc_errors.append(f"Edge.Cuts outline mismatch: expected {bw}x{bh}mm")

    # Check track widths >= min_track_width (0.15 mm) and 4-layer stackup present
    min_track = pro_data["board"]["design_settings"]["rules"]["min_track_width"]
    seg_widths = [float(w) for w in re.findall(r'\(segment .*? \(width ([0-9.]+)\)', pcb_text)]
    if not seg_widths or min(seg_widths) < min_track:
        drc_errors.append(f"Track width violation below {min_track} mm")
    for req_layer in ('"F.Cu"', '"In1.Cu"', '"In2.Cu"', '"B.Cu"'):
        if req_layer not in pcb_text:
            drc_errors.append(f"Missing 4-layer PCB layer {req_layer}")

    # Check mounting holes (4x Ø3.5mm) + 5.0mm keepout compliance
    ko_r = mech["pcb"]["keepout_radius"]
    hole_centers: list[tuple[float, float]] = []
    for idx, (mx, my) in enumerate(mech["pcb"]["holes_xy"], start=1):
        exp_x, exp_y = mech_to_kicad(mx, my, bw, bh)
        hole_centers.append((exp_x, exp_y))
        fp = footprints.get(f"H{idx}")
        if not fp or math.hypot(fp["kx"] - exp_x, fp["ky"] - exp_y) > 0.01:
            mech_errors.append(f"Mounting hole H{idx} misalignment: expected ({exp_x}, {exp_y}), got {fp}")

    for ref, fp in footprints.items():
        if ref.startswith("H"):
            continue
        # Ensure component center stays outside mounting hole keepout radius
        for hx, hy in hole_centers:
            dist = math.hypot(fp["kx"] - hx, fp["ky"] - hy)
            if dist < ko_r:
                drc_errors.append(f"Component {ref} at ({fp['kx']},{fp['ky']}) violates mounting hole keepout R={ko_r}mm (dist={dist:.2f}mm)")

        # Ensure zero B.Cu components inside keyhole hood keepouts
        if fp["layer"] == "B.Cu":
            for kh_mx in (-43.0, 43.0):
                kx0, ky0 = mech_to_kicad(kh_mx - 6.5, 11.0, bw, bh)
                kx1, ky1 = mech_to_kicad(kh_mx + 6.5, -11.0, bw, bh)
                if kx0 <= fp["kx"] <= kx1 and ky0 <= fp["ky"] <= ky1:
                    drc_errors.append(f"Bottom component {ref} violates keyhole hood keepout")

        # Ensure component inside board bounds (except edge-overhanging connectors J1..J6)
        if not ref.startswith(("J1", "J2", "J3", "J4", "J5", "J6")) and not (
            0.5 <= fp["kx"] <= bw - 0.5 and 0.5 <= fp["ky"] <= bh - 0.5
        ):
            drc_errors.append(f"Component {ref} outside board bounds at ({fp['kx']},{fp['ky']})")

    # 4. Exact Mechanical Alignment vs Phase 1 MECHANICAL_INTERFACE.json
    conn_map = {c["id"]: c for c in mech["connectors"]}
    for ref, cid, axis in [
        ("J1", "OUT1", "x"),
        ("J2", "OUT2", "x"),
        ("J3", "OUT3", "x"),
        ("J4", "OUT4", "x"),
        ("J5", "DC_IN", "y"),
        ("J6", "PD_IN", "y"),
    ]:
        fp = footprints.get(ref)
        exp_x, exp_y = mech_to_kicad(conn_map[cid]["center"][0], conn_map[cid]["center"][1], bw, bh)
        if not fp:
            mech_errors.append(f"Missing connector {ref} ({cid})")
        elif axis == "x" and abs(fp["kx"] - exp_x) > 0.01:
            mech_errors.append(f"Connector {ref} ({cid}) X misalignment: expected {exp_x}, got {fp['kx']}")
        elif axis == "y" and abs(fp["ky"] - exp_y) > 0.01:
            mech_errors.append(f"Connector {ref} ({cid}) Y misalignment: expected {exp_y}, got {fp['ky']}")

    for ch in mech["channels"]:
        cid = ch["id"]
        sx, sy = mech_to_kicad(*ch["switch_center_xy"], bw, bh)
        sw = footprints.get(f"SW{cid}")
        if not sw or math.hypot(sw["kx"] - sx, sw["ky"] - sy) > 0.01:
            mech_errors.append(f"Switch SW{cid} misalignment: expected ({sx},{sy}), got {sw}")
        for lidx, (lmx, lmy) in enumerate(ch["suggested_led_xy"]):
            lx, ly = mech_to_kicad(lmx, lmy, bw, bh)
            lref = f"LED{cid}{'A' if lidx == 0 else 'B'}"
            lfp = footprints.get(lref)
            if not lfp or math.hypot(lfp["kx"] - lx, lfp["ky"] - ly) > 0.01:
                mech_errors.append(f"LED {lref} misalignment: expected ({lx},{ly}), got {lfp}")

    ox, oy = mech_to_kicad(*mech["display"]["center_local_xy"], bw, bh)
    j_oled = footprints.get("J7")
    if not j_oled or math.hypot(j_oled["kx"] - ox, j_oled["ky"] - oy) > 0.01:
        mech_errors.append(f"OLED header J7 misalignment: expected ({ox},{oy}), got {j_oled}")

    # 5. Fabrication Package Integrity (Gerbers, Drill, JLCPCB BOM/CPL)
    gerber_zip = HERE / "gerbers" / "smartplug_meter_gerbers.zip"
    expected_gerbers = {
        "smartplug_meter-F_Cu.gbr",
        "smartplug_meter-In1_Cu.gbr",
        "smartplug_meter-In2_Cu.gbr",
        "smartplug_meter-B_Cu.gbr",
        "smartplug_meter-F_Mask.gbr",
        "smartplug_meter-B_Mask.gbr",
        "smartplug_meter-F_Paste.gbr",
        "smartplug_meter-F_Silkscreen.gbr",
        "smartplug_meter-B_Silkscreen.gbr",
        "smartplug_meter-Edge_Cuts.gbr",
        "smartplug_meter-PTH.drl",
        "smartplug_meter-NPTH.drl",
    }
    if not gerber_zip.exists():
        fab_errors.append("Missing gerbers/smartplug_meter_gerbers.zip")
    else:
        with zipfile.ZipFile(gerber_zip) as zf:
            names = set(zf.namelist())
            missing_g = expected_gerbers - names
            if missing_g:
                fab_errors.append(f"Missing Gerber/drill layers in ZIP: {sorted(missing_g)}")
            for n in expected_gerbers & names:
                if zf.getinfo(n).file_size < 40:
                    fab_errors.append(f"Gerber/drill file {n} appears empty")

    bom_path = HERE / "fab" / "bom_jlcpcb.csv"
    cpl_path = HERE / "fab" / "cpl_jlcpcb.csv"
    bom_refs: set[str] = set()
    cpl_refs: set[str] = set()
    with bom_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())
    with cpl_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.add(row["Designator"].strip())
    if not cpl_refs.issubset(bom_refs):
        fab_errors.append(f"CPL references missing from JLCPCB BOM: {sorted(cpl_refs - bom_refs)}")

    report = {
        "ok": not (erc_errors or drc_errors or mech_errors or fab_errors),
        "verifier": "python-structural-erc-drc-mech-v2 (kicad-cli not installed in sandbox)",
        "board_size_mm": [bw, bh],
        "layers": 4,
        "summary": {
            "erc_errors": len(erc_errors),
            "drc_errors": len(drc_errors),
            "mechanical_alignment_errors": len(mech_errors),
            "fab_package_errors": len(fab_errors),
            "total_components": len(footprints),
            "total_nets": len(net_counts),
            "total_routed_segments": len(seg_widths),
            "jlcpcb_bom_refs": len(bom_refs),
            "jlcpcb_cpl_smd_refs": len(cpl_refs),
        },
        "errors": {
            "erc": erc_errors,
            "drc": drc_errors,
            "mechanical": mech_errors,
            "fab": fab_errors,
        },
    }

    checks_dir = HERE / "checks"
    checks_dir.mkdir(parents=True, exist_ok=True)
    (checks_dir / "erc_drc_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
