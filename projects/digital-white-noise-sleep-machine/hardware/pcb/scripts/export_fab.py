#!/usr/bin/env python3
"""
Export RS-274X Gerber files, Excellon drill file, Gerber ZIP archive,
and JLCPCB SMT BOM + CPL directly by parsing hardware/kicad/soundcalm_mini.kicad_pcb.
"""

import csv
import json
import math
import os
import re
import zipfile

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PCB_PATH = os.path.join(BASE, "kicad", "soundcalm_mini.kicad_pcb")
MFG_DIR = os.path.join(BASE, "manufacturing")
GERBER_DIR = os.path.join(MFG_DIR, "gerber")


def mm_to_gerber(v_mm: float) -> int:
    # Format 4.6 mm -> integer units of 1e-6 mm
    return round(v_mm * 1_000_000)


def parse_pcb(pcb_text: str):
    """Parse circle outline, footprints, pads, segments, and vias directly from KiCad PCB S-expression."""
    circle_m = re.search(
        r'\(gr_circle\s+\(center\s+([\d.-]+)\s+([\d.-]+)\)\s+\(end\s+([\d.-]+)\s+([\d.-]+)\).*?\(layer\s+"Edge\.Cuts"\)',
        pcb_text,
    )
    if not circle_m:
        raise ValueError("Missing circular Edge.Cuts outline in PCB")
    cx, cy, ex, ey = map(float, circle_m.groups())
    radius = math.hypot(ex - cx, ey - cy)

    # Parse footprints block by block
    footprints = []
    fp_blocks = re.split(r'\n  \(footprint\s+', pcb_text)[1:]
    for blk in fp_blocks:
        # trim trailing pcb sections if last block
        blk = blk.split("\n  (segment ")[0].split("\n  (via ")[0].split("\n  (zone ")[0]
        fp_name = re.match(r'"([^"]+)"', blk).group(1)
        layer = re.search(r'\(layer\s+"([^"]+)"\)', blk).group(1)
        at_m = re.search(r'\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+([\d.-]+))?\)', blk)
        fx, fy = float(at_m.group(1)), float(at_m.group(2))
        frot = float(at_m.group(3) or 0.0)
        ref = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', blk).group(1)
        val = re.search(r'\(property\s+"Value"\s+"([^"]+)"', blk).group(1)
        lcsc_m = re.search(r'\(property\s+"LCSC"\s+"([^"]*)"', blk)
        lcsc = lcsc_m.group(1) if lcsc_m else ""

        pads = []
        for pm in re.finditer(
            r'\(pad\s+"([^"]+)"\s+(smd|thru_hole)\s+(\w+)\s+\(at\s+([\d.-]+)\s+([\d.-]+)\)\s+\(size\s+([\d.-]+)\s+([\d.-]+)\)(?:\s+\(drill\s+([\d.-]+)\))?.*?\(net\s+(\d+)\s+"([^"]*)"\)',
            blk,
        ):
            pnum, ptype, shape, px, py, pw, ph, drill, net_id, net_name = pm.groups()
            ang = math.radians(frot)
            px_f, py_f = float(px), float(py)
            wx = fx + px_f * math.cos(ang) - py_f * math.sin(ang)
            wy = fy + px_f * math.sin(ang) + py_f * math.cos(ang)
            pads.append({
                "num": pnum, "type": ptype, "shape": shape,
                "wx": wx, "wy": wy, "w": float(pw), "h": float(ph),
                "drill": float(drill) if drill else 0.0,
                "net_id": int(net_id), "net_name": net_name,
            })

        silk_rects = []
        for sm in re.finditer(
            r'\(fp_rect\s+\(start\s+([\d.-]+)\s+([\d.-]+)\)\s+\(end\s+([\d.-]+)\s+([\d.-]+)\).*?\(layer\s+"F\.SilkS"\)',
            blk,
        ):
            x1, y1, x2, y2 = map(float, sm.groups())
            silk_rects.append((fx + x1, fy + y1, fx + x2, fy + y2))

        footprints.append({
            "footprint": fp_name, "layer": layer, "ref": ref, "value": val, "lcsc": lcsc,
            "x": fx, "y": fy, "rot": frot, "pads": pads, "silk_rects": silk_rects,
        })

    segments = []
    for sm in re.finditer(
        r'\(segment\s+\(start\s+([\d.-]+)\s+([\d.-]+)\)\s+\(end\s+([\d.-]+)\s+([\d.-]+)\)\s+\(width\s+([\d.-]+)\)\s+\(layer\s+"([^"]+)"\)\s+\(net\s+(\d+)\)',
        pcb_text,
    ):
        x1, y1, x2, y2, w, lyr, nid = sm.groups()
        segments.append({
            "x1": float(x1), "y1": float(y1), "x2": float(x2), "y2": float(y2),
            "w": float(w), "layer": lyr, "net_id": int(nid),
        })

    vias = []
    for vm in re.finditer(
        r'\(via\s+\(at\s+([\d.-]+)\s+([\d.-]+)\)\s+\(size\s+([\d.-]+)\)\s+\(drill\s+([\d.-]+)\)',
        pcb_text,
    ):
        vx, vy, sz, dr = map(float, vm.groups())
        vias.append({"x": vx, "y": vy, "size": sz, "drill": dr})

    return {"cx": cx, "cy": cy, "radius": radius, "footprints": footprints, "segments": segments, "vias": vias}


def gerber_header(title: str, file_function: str):
    return [
        f"G04 SoundCalm Mini - {title}*",
        f"%TF.FileFunction,{file_function}*%",
        "%TF.GenerationSoftware,CreativeGuild,SoundCalmGerberExport,1.0*%",
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "%LPD*%",
    ]


def write_copper_or_mask_gerber(path, title, file_func, pads, segments, vias, mask_swell=0.0):
    lines = gerber_header(title, file_func)
    apertures = {}
    next_code = 10

    def get_ap(kind, a, b=None):
        nonlocal next_code
        key = (kind, round(a, 4), round(b, 4) if b is not None else None)
        if key not in apertures:
            code = next_code
            next_code += 1
            apertures[key] = code
            if kind == "C":
                lines.append(f"%ADD{code}C,{a:.4f}*%")
            else:
                lines.append(f"%ADD{code}R,{a:.4f}X{b:.4f}*%")
        return apertures[key]

    # Collect aperture definitions first
    ap_cmds = []
    for p in pads:
        w = p["w"] + 2 * mask_swell
        h = p["h"] + 2 * mask_swell
        code = get_ap("C", w) if p["shape"] == "circle" else get_ap("R", w, h)
        ap_cmds.append(f"D{code}*")
        ap_cmds.append(f"X{mm_to_gerber(p['wx'])}Y{mm_to_gerber(p['wy'])}D03*")

    for v in vias:
        if mask_swell == 0.0:  # tented vias on solder mask
            code = get_ap("C", v["size"])
            ap_cmds.append(f"D{code}*")
            ap_cmds.append(f"X{mm_to_gerber(v['x'])}Y{mm_to_gerber(v['y'])}D03*")

    for s in segments:
        code = get_ap("C", s["w"])
        ap_cmds.append(f"D{code}*")
        ap_cmds.append(f"X{mm_to_gerber(s['x1'])}Y{mm_to_gerber(s['y1'])}D02*")
        ap_cmds.append(f"X{mm_to_gerber(s['x2'])}Y{mm_to_gerber(s['y2'])}D01*")

    lines.append("G01*")
    lines.extend(ap_cmds)
    lines.append("M02*")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def write_edge_gerber(path, cx, cy, radius):
    lines = gerber_header("Board Outline Edge.Cuts Ø88mm", "Profile,NP")
    lines.append("%ADD10C,0.1500*%")
    lines.append("D10*")
    lines.append("G01*")
    steps = 144
    for i in range(steps + 1):
        ang = 2.0 * math.pi * i / steps
        x = cx + radius * math.cos(ang)
        y = cy + radius * math.sin(ang)
        op = "D02" if i == 0 else "D01"
        lines.append(f"X{mm_to_gerber(x)}Y{mm_to_gerber(y)}{op}*")
    lines.append("M02*")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def write_silk_gerber(path, title, file_func, footprints):
    lines = gerber_header(title, file_func)
    lines.append("%ADD10C,0.1200*%")
    lines.append("D10*")
    lines.append("G01*")
    for fp in footprints:
        for x1, y1, x2, y2 in fp["silk_rects"]:
            pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)]
            for idx, (x, y) in enumerate(pts):
                lines.append(f"X{mm_to_gerber(x)}Y{mm_to_gerber(y)}{'D02' if idx == 0 else 'D01'}*")
    lines.append("M02*")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def write_excellon_drill(path, footprints, vias):
    holes_by_dia = {}
    for v in vias:
        d = round(v["drill"], 3)
        holes_by_dia.setdefault(d, []).append((v["x"], v["y"]))
    for fp in footprints:
        for p in fp["pads"]:
            if p["drill"] > 0.0:
                d = round(p["drill"], 3)
                holes_by_dia.setdefault(d, []).append((p["wx"], p["wy"]))

    lines = [
        "M48",
        "; SoundCalm Mini Excellon Drill File (Metric)",
        "FMAT,2",
        "METRIC,TZ",
    ]
    tool_map = {}
    for idx, d in enumerate(sorted(holes_by_dia.keys()), start=1):
        tool_map[d] = f"T{idx:02d}"
        lines.append(f"T{idx:02d}C{d:.3f}")
    lines.append("%")
    lines.append("G90")
    lines.append("G05")
    for d in sorted(holes_by_dia.keys()):
        lines.append(tool_map[d])
        for hx, hy in holes_by_dia[d]:
            lines.append(f"X{hx:.3f}Y{hy:.3f}")
    lines.append("T00")
    lines.append("M30")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def export_jlcpcb_bom_cpl(footprints):
    # JLCPCB BOM groups by (Value, Footprint, LCSC Part #)
    grouped = {}
    cpl_rows = []
    for fp in footprints:
        if fp["ref"].startswith("H"):
            continue
        key = (fp["value"], fp["footprint"], fp["lcsc"])
        grouped.setdefault(key, []).append(fp["ref"])
        side = "top" if fp["layer"] == "F.Cu" else "bottom"
        cpl_rows.append({
            "Designator": fp["ref"],
            "Mid X": f"{fp['x']:.3f}mm",
            "Mid Y": f"{fp['y']:.3f}mm",
            "Layer": side,
            "Rotation": f"{fp['rot']:.1f}",
        })

    bom_path = os.path.join(MFG_DIR, "jlcpcb_bom.csv")
    with open(bom_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp_name, lcsc), refs in sorted(grouped.items(), key=lambda item: item[1][0]):
            w.writerow([val, ",".join(refs), fp_name, lcsc])

    cpl_path = os.path.join(MFG_DIR, "jlcpcb_cpl.csv")
    with open(cpl_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writeheader()
        w.writerows(cpl_rows)

    return bom_path, cpl_path, len(grouped), len(cpl_rows)


def main():
    os.makedirs(GERBER_DIR, exist_ok=True)
    with open(PCB_PATH, "r", encoding="utf-8") as f:
        pcb = parse_pcb(f.read())

    f_pads = [p for fp in pcb["footprints"] for p in fp["pads"] if fp["layer"] == "F.Cu" or p["type"] == "thru_hole"]
    b_pads = [p for fp in pcb["footprints"] for p in fp["pads"] if fp["layer"] == "B.Cu" or p["type"] == "thru_hole"]
    f_segs = [s for s in pcb["segments"] if s["layer"] == "F.Cu"]
    b_segs = [s for s in pcb["segments"] if s["layer"] == "B.Cu"]

    gerber_files = [
        ("soundcalm_mini-F_Cu.gtl", lambda p: write_copper_or_mask_gerber(p, "Top Copper", "Copper,L1,Top", f_pads, f_segs, pcb["vias"], 0.0)),
        ("soundcalm_mini-B_Cu.gbl", lambda p: write_copper_or_mask_gerber(p, "Bottom Copper", "Copper,L2,Bot", b_pads, b_segs, pcb["vias"], 0.0)),
        ("soundcalm_mini-F_Mask.gts", lambda p: write_copper_or_mask_gerber(p, "Top Solder Mask", "Soldermask,Top", f_pads, [], [], 0.05)),
        ("soundcalm_mini-B_Mask.gbs", lambda p: write_copper_or_mask_gerber(p, "Bottom Solder Mask", "Soldermask,Bot", b_pads, [], [], 0.05)),
        ("soundcalm_mini-F_SilkS.gto", lambda p: write_silk_gerber(p, "Top Silkscreen", "Legend,Top", pcb["footprints"])),
        ("soundcalm_mini-B_SilkS.gbo", lambda p: write_silk_gerber(p, "Bottom Silkscreen", "Legend,Bot", [])),
        ("soundcalm_mini-Edge_Cuts.gm1", lambda p: write_edge_gerber(p, pcb["cx"], pcb["cy"], pcb["radius"])),
        ("soundcalm_mini.drl", lambda p: write_excellon_drill(p, pcb["footprints"], pcb["vias"])),
    ]

    produced = []
    for fname, fn in gerber_files:
        full = os.path.join(GERBER_DIR, fname)
        fn(full)
        produced.append(fname)

    zip_path = os.path.join(MFG_DIR, "soundcalm_mini_gerber.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in produced:
            zf.write(os.path.join(GERBER_DIR, fname), arcname=fname)

    bom_p, cpl_p, bom_groups, cpl_count = export_jlcpcb_bom_cpl(pcb["footprints"])
    print(json.dumps({
        "ok": True,
        "gerber_files": produced,
        "gerber_zip": zip_path,
        "jlcpcb_bom_groups": bom_groups,
        "jlcpcb_cpl_components": cpl_count,
        "bom_path": bom_p,
        "cpl_path": cpl_p,
    }, indent=2))


if __name__ == "__main__":
    main()
