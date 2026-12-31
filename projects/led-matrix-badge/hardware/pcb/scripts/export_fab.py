#!/usr/bin/env python3
"""导出嘉立创生产文件：export_fab.py <hardware 目录>

产出 fab/：gerber.zip（Gerber + 钻孔）、bom.csv、cpl.csv、cost.csv、schematic.pdf。需要 kicad-cli 与 pcbnew。
"""
import csv
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

import pcbnew
from parts import CIRCUIT, PARTS, N

HW = Path(sys.argv[1]).resolve()
PCB, FAB = HW / "kicad/led-badge.kicad_pcb", HW / "fab"
USD_CNY = 7.1
part_of = {ref: key for ref, key, *_ in CIRCUIT} | {f"D{i + 1}": "LED" for i in range(N * N)}


def cli(*a):
    subprocess.run(["kicad-cli", *map(str, a)], check=True, stdout=subprocess.DEVNULL)


def natural(ref):
    m = re.match(r"([A-Z]+)(\d+)", ref)
    return m[1], int(m[2])


def write_csv(name, header, rows):
    with open(FAB / name, "w", newline="", encoding="utf-8-sig") as f:   # BOM 头让 Excel 正确识别中文
        csv.writer(f).writerows([header, *rows])


shutil.rmtree(FAB, ignore_errors=True)
FAB.mkdir()
with tempfile.TemporaryDirectory() as tmp:
    layers = "F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"
    cli("pcb", "export", "gerbers", "--layers", layers, "--subtract-soldermask", "--no-netlist", "-o", tmp, PCB)
    cli("pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--excellon-units", "mm", "-o", f"{tmp}/", PCB)
    with zipfile.ZipFile(FAB / "gerber.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(Path(tmp).iterdir()):
            if f.suffix != ".gbrjob":
                z.writestr(zipfile.ZipInfo(f.name, (2026, 12, 31, 0, 0, 0)), f.read_bytes())
cli("sch", "export", "pdf", "-o", FAB / "schematic.pdf", HW / "kicad/led-badge.kicad_sch")

board = pcbnew.LoadBoard(str(PCB))
origin = board.GetDesignSettings().GetAuxOrigin()
groups, cpl = defaultdict(list), []
for fp in sorted(board.GetFootprints(), key=lambda f: natural(f.GetReference())):
    ref = fp.GetReference()
    key = part_of[ref]
    if not PARTS[key][4]:
        continue
    groups[key].append(ref)
    boxes = [p.GetBoundingBox() for p in fp.Pads() if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH and p.IsOnCopperLayer()]
    x = (min(b.GetLeft() for b in boxes) + max(b.GetRight() for b in boxes)) / 2
    y = (min(b.GetTop() for b in boxes) + max(b.GetBottom() for b in boxes)) / 2
    bottom, angle = fp.IsFlipped(), fp.GetOrientationDegrees()
    # 嘉立创背面角度从背面看，先镜像再加修正角
    rot = ((180 - angle if bottom else angle) + PARTS[key][8]) % 360
    cpl.append([ref, f"{pcbnew.ToMM(x - origin.x):.4f}mm", f"{pcbnew.ToMM(origin.y - y):.4f}mm", "Bottom" if bottom else "Top", f"{rot:g}"])
write_csv("cpl.csv", ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"], cpl)

rows, cost, total = [], [], 0
for key in sorted(groups, key=lambda k: natural(groups[k][0])):
    _, _, fp, value, lcsc, mpn, usd, basic, _ = PARTS[key]
    refs = groups[key]
    rows.append([value, ",".join(refs), fp.split(":")[1], lcsc, mpn])
    cny = usd * len(refs) * USD_CNY
    total += cny
    cost.append([value, mpn, lcsc, "基础库" if basic else "扩展库", len(refs), f"{usd:.4f}", f"{cny:.2f}"])
write_csv("bom.csv", ["Comment", "Designator", "Footprint", "LCSC Part #", "MPN"], rows)
write_csv("cost.csv", ["器件", "型号", "LCSC", "库类型", "单板数量", "单价 USD", f"单板小计 CNY（汇率 {USD_CNY}）"], cost + [["合计", "", "", "", "", "", f"{total:.2f}"]])
print(f"贴片 {len(cpl)} 颗，{len(rows)} 种料，器件合计 ¥{total:.2f}")
