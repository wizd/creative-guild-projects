#!/usr/bin/env python3
"""Write fab/: Gerbers + drill (zipped), BOM, CPL, cost table and PDFs. Needs kicad-cli 7."""
import csv
import glob
import json
import os
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

import kisym as K
from design import EXTRAS, P

NAME = "bt-speaker"
FAB = os.path.join(K.HW, "fab")
DOCS = os.path.join(K.HW, "docs")
SCH = os.path.join(K.HW, NAME + ".kicad_sch")
PCB = os.path.join(K.HW, NAME + ".kicad_pcb")
CNY_PER_USD = 6.6621  # ECB reference rate, 2026-12-30
VOLUMES = (1, 10, 100)

# KiCad -> JLCPCB zero orientation, see docs/ordering.md. Unlisted footprints: 0.
ROTATION = [(r"^SOT-23", 270), (r"^SOIC-", 270), (r"^TSSOP-", 270), (r"^TQFN-", 270), (r"^CP_Elec_", 180),
            (r"^ESP32-WROOM", 270), (r"^USB_C_Receptacle_HRO", 180)]


def cli(*args):
    subprocess.run(["kicad-cli", *args], check=True, stdout=subprocess.DEVNULL)


def natural(ref):
    return re.match(r"\D+", ref).group(), int(re.search(r"\d+", ref).group())


def gerbers():
    with tempfile.TemporaryDirectory() as d:
        cli("pcb", "export", "gerbers", "-l", "F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
            "--subtract-soldermask", "-o", d, PCB)
        cli("pcb", "export", "drill", "--excellon-separate-th", "--excellon-oval-format", "route", "-o", d + "/", PCB)
        out = os.path.join(FAB, NAME + "-gerbers.zip")
        files = sorted(glob.glob(d + "/*"))
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for f in files:
                z.write(f, os.path.basename(f))
    return len(files)


def groups():
    out = {}
    for ref, p in P.items():
        if p.mpn:
            out.setdefault((p.lcsc, p.value), []).append(ref)
    return sorted(((sorted(r, key=natural), P[r[0]]) for r in out.values()), key=lambda x: natural(x[0][0]))


def bom():
    smt = hand = 0
    with open(os.path.join(FAB, NAME + "-bom.csv"), "w", newline="", encoding="utf-8") as f, \
            open(os.path.join(FAB, NAME + "-bom-jlcpcb.csv"), "w", newline="", encoding="utf-8") as j:
        w, wj = csv.writer(f), csv.writer(j)
        w.writerow(["Qty", "Designator", "Value", "Description", "Footprint", "MPN", "LCSC", "Assembly"])
        wj.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for refs, p in groups():
            w.writerow([len(refs), " ".join(refs), p.value, p.desc, p.fp.split(":")[1], p.mpn, p.lcsc, "hand" if p.hand else "SMT"])
            if p.hand:
                hand += len(refs)
            else:
                smt += len(refs)
                wj.writerow([p.mpn, ",".join(refs), p.fp.split(":")[1], p.lcsc])
    return smt, hand


def cpl():
    with tempfile.TemporaryDirectory() as d:
        raw = os.path.join(d, "pos.csv")
        cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front", "-o", raw, PCB)
        rows = list(csv.DictReader(Path(raw).read_text(encoding="utf-8").splitlines()))
    n = 0
    with open(os.path.join(FAB, NAME + "-cpl-jlcpcb.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in sorted(rows, key=lambda r: natural(r["Ref"])):
            p = P[r["Ref"]]
            if p.hand or not p.mpn:
                continue
            fp = p.fp.split(":")[1]
            corr = next((a for pat, a in ROTATION if re.match(pat, fp)), 0)
            w.writerow([r["Ref"], f"{float(r['PosX']):.4f}mm", f"{float(r['PosY']):.4f}mm", "Top", f"{(float(r['Rot']) + corr) % 360:g}"])
            n += 1
    return n


def unit_usd(part, qty):
    breaks = part["usd"]
    return [u for q, u in breaks if q <= max(qty, breaks[0][0])][-1]


def savings(parts, totals):
    options = [
        ("U2, J3 and their passives", "U2 FB1 C12 C13 C14 C15 C16 C17 C18 C19 R20 R21 R22 C20 C21 J3",
         "No 3.5 mm line output; the speakers are not affected"),
        ("U8, Q4, Q5, C11, R14, R15", "U8 C11 R14 R15 Q4 Q5",
         "Flash with an external 3.3 V USB-UART adapter: adapter RX to pad 3 of U8, TX to pad 2, IO0 (TP5) low at reset"),
        ("J6", "J6", "No OLED"),
    ]
    rows, left = [], dict(totals)
    for name, refs, effect in options:
        saved = {v: sum(unit_usd(parts[P[r].lcsc], v) for r in refs.split()) * CNY_PER_USD for v in VOLUMES}
        left = {v: left[v] - saved[v] for v in VOLUMES}
        rows.append(f"| {name} | " + " | ".join(f"{saved[v]:.2f}" for v in VOLUMES) + f" | {effect} |")
    rows.append("| **Total with all three left out** | " + " | ".join(f"**{left[v]:.2f}**" for v in VOLUMES) + " | |")
    return ("\n## Getting closer to 60 CNY\n\n| Leave out | " + " | ".join(f"{v} board(s)" for v in VOLUMES) +
            " | Consequence |\n| --- | " + " | ".join("---" for _ in VOLUMES) + " | --- |\n" + "\n".join(rows) +
            "\n\nNo firmware change is needed for any of them. Module, amplifiers and DAC are priced at LCSC list\n"
            "price; other sources were not checked.\n")


def cost():
    db = json.loads(Path(K.HW, "scripts", "prices.json").read_text(encoding="utf-8"))
    parts = db["parts"]
    totals = dict.fromkeys(VOLUMES, 0.0)
    lines = []
    for refs, p in groups():
        cells = []
        for v in VOLUMES:
            qty = len(refs) * v
            c = unit_usd(parts[p.lcsc], qty) * len(refs) * CNY_PER_USD
            totals[v] += c
            cells.append(f"{c:.2f}")
        lines.append(f"| {len(refs)} | {p.mpn} | {p.lcsc} | {parts[p.lcsc]['stock']} | " + " | ".join(cells) + " |")
    head = [f"# Cost per speaker (CNY)\n\nPrices and stock: {db['source']}. Exchange rate {CNY_PER_USD} CNY/USD (ECB, 2026-12-30).",
            "Attrition, assembly fees, extended-part fees, shipping and tax are not included.\n",
            "| Qty | MPN | LCSC | Stock | " + " | ".join(f"{v} board(s)" for v in VOLUMES) + " |",
            "| --- | --- | --- | --- | " + " | ".join("---" for _ in VOLUMES) + " |"]
    extra = sum(c for _, c in EXTRAS)
    tail = ["| | **Parts on the board** | | | " + " | ".join(f"**{totals[v]:.2f}**" for v in VOLUMES) + " |"]
    tail += [f"| | {n} (estimate) | | | " + " | ".join(f"{c:.2f}" for _ in VOLUMES) + " |" for n, c in EXTRAS]
    tail += ["| | **Total** | | | " + " | ".join(f"**{totals[v] + extra:.2f}**" for v in VOLUMES) + " |"]
    with open(os.path.join(DOCS, "cost.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(head + lines + tail) + "\n" + savings(parts, {v: totals[v] + extra for v in VOLUMES}))
    return {v: round(totals[v] + extra, 1) for v in VOLUMES}, {v: round(totals[v], 1) for v in VOLUMES}


def pdfs():
    cli("sch", "export", "pdf", "-o", os.path.join(DOCS, "schematic.pdf"), SCH)
    cli("pcb", "export", "pdf", "-l", "F.Fab,F.Mask,Edge.Cuts", "--black-and-white", "-o", os.path.join(DOCS, "assembly.pdf"), PCB)


if __name__ == "__main__":
    os.makedirs(FAB, exist_ok=True)
    os.makedirs(DOCS, exist_ok=True)
    print("gerber/drill files:", gerbers())
    smt, hand = bom()
    print(f"BOM: {smt} SMT, {hand} hand-soldered")
    print("CPL rows:", cpl())
    print("cost total / board parts:", *cost())
    pdfs()
