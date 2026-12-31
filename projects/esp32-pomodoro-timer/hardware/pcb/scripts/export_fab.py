"""Write BOM.csv / CPL.csv (JLCPCB format) and BOM_full.csv. Run with KiCad 7's python."""
import csv
import re
from pathlib import Path

import pcbnew
from design import KINDS, PARTS

HW = Path(__file__).resolve().parent.parent
CNY = 6.675  # USD -> CNY, 2026-12-31
# KiCad and JLCPCB disagree on the zero orientation of some packages.
# Values from github.com/matthewlai/JLCKicadTools cpl_rotations_db.csv.
ROTATION = [("SOT-23", -90), ("SOIC-", 270), ("USB_C_Receptacle_HRO", 180)]
# Not on the PCB, or bought outside LCSC: rough retail estimates, not quotes.
EXTRAS = [("OLED1", "0.96in SSD1306 I2C module, GND-VCC-SCL-SDA", 8.0), ("SW1", "EC11 encoder 20P/20 detent", 1.5),
          ("KNOB", "15 mm knob for 6 mm D-shaft", 0.5)]


def natural(ref):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", ref)]


def write(name, header, rows):
    with open(HW / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


groups = {}
for ref, kind in PARTS.items():
    groups.setdefault(kind, []).append(ref)
bom, full, smt_total, hand_total = [], [], 0.0, 0.0
for kind, refs in groups.items():
    value, fp, mpn, lcsc, usd, assembly = KINDS[kind]
    if assembly == "NONE" or usd is None:
        continue
    refs = ",".join(sorted(refs, key=natural))
    n = refs.count(",") + 1
    fp = fp.split(":")[1]
    if assembly == "SMT":
        bom.append((value, refs, fp, lcsc))
        smt_total += n * usd
    else:
        hand_total += n * usd
    full.append((refs, n, value, mpn, lcsc, fp, assembly, f"{usd * CNY:.3f}", f"{n * usd * CNY:.2f}"))
full += [(ref, 1, name, "", "", "", "HAND", f"{cny:.2f}", f"{cny:.2f}") for ref, name, cny in EXTRAS]
write("BOM.csv", ("Comment", "Designator", "Footprint", "JLCPCB Part #"), bom)
write("BOM_full.csv", ("Designator", "Qty", "Value", "MPN", "LCSC", "Footprint", "Assembly", "Unit CNY", "Total CNY"), full)

board = pcbnew.LoadBoard(str(HW / "pomodoro.kicad_pcb"))
origin = board.GetDesignSettings().GetAuxOrigin()
rows = []
for fp in sorted(board.GetFootprints(), key=lambda f: natural(f.GetReference())):
    if KINDS[PARTS[fp.GetReference()]][5] != "SMT":
        continue
    name = str(fp.GetFPID().GetLibItemName())
    extra = next((r for prefix, r in ROTATION if name.startswith(prefix)), 0)
    pos = fp.GetPosition() - origin
    rows.append((fp.GetReference(), f"{pos.x / 1e6:.3f}mm", f"{-pos.y / 1e6:.3f}mm", "Top",
                 f"{(fp.GetOrientationDegrees() + extra) % 360:.0f}"))
write("CPL.csv", ("Designator", "Mid X", "Mid Y", "Layer", "Rotation"), rows)
assert len(rows) == sum(r[1].count(",") + 1 for r in bom)
extras = sum(e[2] for e in EXTRAS)
print(f"{len(rows)} SMT placements, {len(bom)} BOM lines; SMT {smt_total * CNY:.2f} + hand {hand_total * CNY:.2f} "
      f"+ modules {extras:.2f} = CNY {(smt_total + hand_total) * CNY + extras:.2f} (excl. PCB/assembly/battery)")
