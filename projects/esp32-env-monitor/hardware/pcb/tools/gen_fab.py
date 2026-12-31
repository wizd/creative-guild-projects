#!/usr/bin/env python3
"""Write the JLCPCB BOM and CPL files. Usage (KiCad 7 python): gen_fab.py <board> <outdir>"""
import csv
import math
import pathlib
import sys

import pcbnew

HAND = {"SW3", "J3"}  # through-hole parts, soldered by hand
# KiCad and LCSC/EasyEDA footprints of the same part differ in zero rotation and origin. The values
# (rotation, dx, dy in the KiCad footprint frame) come from matching the pads of both land patterns
# by function. Parts that are not listed match directly.
JLC = {
    "BME280": (90, 0, 0),
    "AMS1117-3.3": (180, -0.18, 0),
    "USBLC6-2SC6": (270, 0, 0),
    "TYPE-C-31-M-12": (0, 0, -1.575),
}

board = pcbnew.LoadBoard(sys.argv[1])
out = pathlib.Path(sys.argv[2])
origin = board.GetDesignSettings().GetAuxOrigin()
groups, cpl = {}, []
for fp in sorted(board.GetFootprints(), key=lambda f: (f.GetReference().rstrip("0123456789"), int("".join(filter(str.isdigit, f.GetReference()))))):
    ref, props = fp.GetReference(), fp.GetProperties()
    if "LCSC" not in props:
        continue
    mpn, lcsc, pkg = props["MPN"], props["LCSC"], str(fp.GetFPID().GetLibItemName())
    groups.setdefault((lcsc, mpn, pkg, ref in HAND), []).append(ref)
    if ref in HAND:
        continue
    rot, dx, dy = JLC.get(mpn, (0, 0, 0))
    a = math.radians(fp.GetOrientationDegrees())
    x = pcbnew.ToMM(fp.GetPosition().x - origin.x) + dx * math.cos(a) + dy * math.sin(a)
    y = pcbnew.ToMM(fp.GetPosition().y - origin.y) - dx * math.sin(a) + dy * math.cos(a)
    cpl.append([ref, fp.GetValue(), pkg, f"{x:.3f}mm", f"{-y:.3f}mm", f"{(fp.GetOrientationDegrees() + rot) % 360:g}", "Top"])

with open(out / "bom_jlcpcb.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    w.writerows([mpn, ",".join(refs), pkg, lcsc] for (lcsc, mpn, pkg, hand), refs in groups.items() if not hand)
with open(out / "cpl_jlcpcb.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
    w.writerows(cpl)
print(f"{len(cpl)} SMT placements, {sum(1 for k in groups if not k[3])} SMT BOM lines")
