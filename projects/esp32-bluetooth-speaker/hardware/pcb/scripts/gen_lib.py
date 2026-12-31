#!/usr/bin/env python3
"""Generate the project symbol library and the two project footprints."""
import os
import re
from pathlib import Path

import kisym as K

Q = K.Q


def prop(name, val, x, y, hide=False):
    e = ["effects", ["font", ["size", "1.27", "1.27"]]]
    if hide:
        e.append("hide")
    return ["property", Q(name), Q(val), ["at", str(x), str(y), "0"], e]


def ic(name, desc, fp, w, h, pin_defs):
    """pin_defs: (number, name, type, side, offset)"""
    font = ["effects", ["font", ["size", "1.27", "1.27"]]]
    s = ["symbol", Q(name), ["in_bom", "yes"], ["on_board", "yes"],
         prop("Reference", "U", -w / 2, h / 2 + 1.27), prop("Value", name, w / 4, h / 2 + 1.27),
         prop("Footprint", fp, 0, 0, True), prop("Datasheet", "~", 0, 0, True),
         prop("ki_description", desc, 0, 0, True),
         ["symbol", Q(name + "_0_1"),
          ["rectangle", ["start", str(-w / 2), str(h / 2)], ["end", str(w / 2), str(-h / 2)],
           ["stroke", ["width", "0.254"], ["type", "default"]], ["fill", ["type", "background"]]]]]
    body = ["symbol", Q(name + "_1_1")]
    for num, pname, typ, side, off in pin_defs:
        L = 2.54
        at = {"L": (-w / 2 - L, off, 0), "R": (w / 2 + L, off, 180),
              "T": (off, h / 2 + L, 270), "B": (off, -h / 2 - L, 90)}[side]
        body.append(["pin", typ, "line", ["at"] + [f"{v:g}" for v in at], ["length", f"{L:g}"],
                     ["name", Q(pname), font], ["number", Q(num), font]])
    s.append(body)
    return s


def power(name):
    src = K.dump(K.load("power:VCC")).replace('"VCC', f'"{name}')
    s = K.parse(src)
    return s


def ch340():
    s = K.parse(K.dump(K.load("Interface_USB:CH340C")).replace('"CH340C', '"CH340C_3V3'))
    for unit in K.children(s, "symbol"):
        for p in K.children(unit, "pin"):
            if K.child(p, "number")[1] == "4":
                p[1] = "passive"  # V3 is tied to VCC when the chip runs from 3.3 V
    return s


def max98357():
    s = K.parse(K.dump(K.load("Audio:MAX98357A")))
    for unit in K.children(s, "symbol"):
        for p in K.children(unit, "pin"):
            if K.child(p, "number")[1] == "17":
                p[1] = "passive"  # exposed pad, library type "unspecified" trips ERC
    return s


def main():
    os.makedirs(os.path.join(K.HW, "lib", "BTSpeaker.pretty"), exist_ok=True)
    syms = [
        ic("TP4056", "1A linear Li-ion charger, ESOP-8", "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm", 15.24, 12.7,
           [("4", "VCC", "power_in", "L", 3.81), ("8", "CE", "input", "L", 1.27), ("1", "TEMP", "input", "L", -1.27),
            ("2", "PROG", "passive", "L", -3.81), ("5", "BAT", "power_out", "R", 3.81),
            ("7", "~{CHRG}", "open_collector", "R", 0), ("6", "~{STDBY}", "open_collector", "R", -2.54),
            ("3", "GND", "power_in", "B", -2.54), ("9", "EP", "passive", "B", 2.54)]),
        ic("DW01A", "1-cell Li-ion protection IC, SOT-23-6", "Package_TO_SOT_SMD:SOT-23-6", 12.7, 10.16,
           [("5", "VCC", "passive", "L", 2.54), ("6", "GND", "passive", "L", -2.54), ("4", "TD", "no_connect", "L", 0),
            ("1", "OD", "output", "R", 2.54), ("3", "OC", "output", "R", 0), ("2", "CS", "input", "R", -2.54)]),
        ic("FS8205A", "Dual N-MOS with common drain, SOT-23-6 (1 S1, 2/5 D, 3 S2, 4 G2, 6 G1)", "Package_TO_SOT_SMD:SOT-23-6", 12.7, 10.16,
           [("1", "S1", "passive", "L", 2.54), ("6", "G1", "input", "L", -2.54), ("3", "S2", "passive", "R", 2.54),
            ("4", "G2", "input", "R", -2.54), ("2", "D", "passive", "B", -1.27), ("5", "D", "passive", "B", 1.27)]),
        ch340(), max98357(), power("VSYS"), power("VBAT"), power("+3V3A"),
    ]
    lib = ["kicad_symbol_lib", ["version", "20220914"], ["generator", "btspeaker_gen"]] + syms
    with open(K.PROJLIB, "w", encoding="utf-8") as f:
        f.write(K.dump(lib) + "\n")

    # ESP32-WROOM-32E shares the 32D land pattern; widen the thermal vias from
    # 0.2 mm to 0.3 mm drill so the board stays in the standard-price process.
    src = Path(os.path.join(K.FPDIR, "RF_Module.pretty", "ESP32-WROOM-32D.kicad_mod")).read_text(encoding="utf-8")
    src = src.replace('"ESP32-WROOM-32D"', '"ESP32-WROOM-32E"').replace("(drill 0.2)", "(drill 0.3)")
    src = re.sub(r"\(size 0\.6 0\.6\) \(drill 0\.3\)", "(size 0.6 0.6) (drill 0.3)", src)
    with open(os.path.join(K.HW, "lib", "BTSpeaker.pretty", "ESP32-WROOM-32E.kicad_mod"), "w", encoding="utf-8") as f:
        f.write(src)

    name = "SW_Slide_SS-12D00_P2.50mm"
    lines = [f'(footprint "{name}" (version 20221018) (generator btspeaker_gen)', '  (layer "F.Cu")',
             '  (descr "Vertical slide switch SS-12D00, 3 pins 2.50 mm pitch, body 8.8x3.9 mm. Also accepts a 1x3 2.54 mm header")',
             "  (attr through_hole)",
             '  (fp_text reference "REF**" (at 0 -3) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
             f'  (fp_text value "{name}" (at 0 3) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    for layer, hx, hy, w in (("F.SilkS", 4.5, 2.05, 0.12), ("F.Fab", 4.4, 1.95, 0.1), ("F.CrtYd", 4.65, 2.2, 0.05)):
        lines.append(f'  (fp_rect (start {-hx} {-hy}) (end {hx} {hy}) (stroke (width {w}) (type solid)) (fill none) (layer "{layer}"))')
    for i, x in enumerate((-2.5, 0, 2.5), 1):
        shape = "rect" if i == 1 else "circle"
        lines.append(f'  (pad "{i}" thru_hole {shape} (at {x} 0) (size 1.7 1.7) (drill 1) (layers "*.Cu" "*.Mask"))')
    lines.append(")")
    with open(os.path.join(K.HW, "lib", "BTSpeaker.pretty", name + ".kicad_mod"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("library written")


if __name__ == "__main__":
    main()
