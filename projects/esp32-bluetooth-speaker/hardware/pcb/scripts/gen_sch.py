#!/usr/bin/env python3
"""Draw bt-speaker.kicad_sch from design.py.

Coordinates are in units of 100 mil (G = 2.54 mm). Every pin that is not
explicitly linked by a wire gets a short stub ending in a net label, a power
symbol or a no-connect flag, so the drawing can never silently drop a pin.
"""
import itertools
import os
import uuid

import kisym as K
from design import NC, P

Q = K.Q
G = 2.54
NAME = "bt-speaker"
NS = uuid.UUID("5b0f6c1e-6a55-4d0e-9d6c-0e5b1f7a2026")
ROOT = str(uuid.uuid5(NS, "root"))

POWER = {"GND": "power:GND", "+3V3": "power:+3V3", "VBUS": "power:VBUS",
         "VSYS": "BTSpeaker:VSYS", "VBAT": "BTSpeaker:VBAT", "+3V3A": "BTSpeaker:+3V3A"}

FRAMES = [
    (5, 6, 108, 50, "1  USB-C, ESD, USB-UART and auto-reset"),
    (5, 53, 108, 101, "2  Charger, cell protection and power path"),
    (5, 104, 108, 146, "3  Power switch, 3.3 V rail and voltage sensing"),
    (112, 6, 172, 60, "4  ESP32-WROOM-32E"),
    (176, 6, 228, 60, "5  Buttons, LEDs, buzzer, OLED"),
    (112, 63, 228, 104, "6  PCM5102A DAC and 3.5 mm line output"),
    (112, 107, 228, 143, "7  MAX98357A class-D amplifiers (left / right)"),
]

NOTES = [
    (8, 47, "CH340C runs from 3.3 V (V3 tied to VCC), so TXD is safe for the ESP32."),
    (8, 98.5, "Charge current = 1200 V / R4 = 600 mA.  VBUS present: Q1 off, D1 feeds VSYS, the cell only charges.  VBUS absent: Q1 on, cell feeds VSYS."),
    (8, 143.5, "SW1 only gates the LDO enable; amplifiers fall into shutdown by their internal SD_MODE pull-down. Charging works with the switch off."),
    (115, 57.5, "ESP32 (not S3): A2DP needs Bluetooth Classic, which the ESP32-S3 radio does not have."),
    (115, 101.5, "PCM5102A and both MAX98357A share one I2S bus. SCK low = internal PLL. FMT/FLT/DEMP low = I2S, normal latency, no de-emphasis."),
    (115, 140.5, "SD_MODE: >1.4 V left, 0.77-1.4 V right, <0.16 V shutdown. R18/R19 against the 100k internal pull-down give 3.0 V / 1.1 V. GAIN = VDD -> 6 dB."),
    (179, 57.5, "D3 stops VSYS from back-feeding the MCU while the speaker is switched off."),
]

# ref -> (x, y, rotation)
PLACE = {
    "J1": (16, 24, 0), "R1": (31, 38, 0), "R2": (36, 38, 0), "U9": (43, 24, 0), "U8": (63, 24, 0),
    "C11": (80, 14, 0), "R14": (90, 18, 90), "Q4": (96, 18, 0), "R15": (90, 34, 90), "Q5": (96, 34, 0),
    "U5": (24, 66, 0), "C1": (9, 70, 0), "R4": (15, 74, 0), "C2": (35, 70, 0),
    "J2": (44, 65, 180), "R5": (55, 60, 0), "C3": (55, 68, 0), "U6": (70, 65, 0), "Q6": (95, 65, 0), "R6": (82, 72, 0),
    "D1": (20, 86, 180), "R3": (33, 91, 0), "Q1": (45, 87, 0), "C4": (60, 89, 0),
    "SW1": (18, 116, 180), "U7": (38, 116, 0), "C5": (28, 122, 0), "C6": (50, 120, 0),
    "R8": (66, 114, 0), "R9": (66, 121, 0), "C10": (82, 121, 0), "R10": (88, 114, 0), "R11": (88, 121, 0),
    "TP1": (12, 136, 0), "TP2": (22, 136, 0), "TP3": (32, 136, 0), "TP4": (42, 136, 0), "TP5": (52, 136, 0),
    "H1": (66, 136, 0), "H2": (74, 136, 0), "H3": (82, 136, 0), "H4": (90, 136, 0),
    "U1": (143, 33, 0), "R12": (118, 16, 0), "C9": (118, 25, 0), "R13": (164, 14, 0), "C7": (118, 42, 0), "C8": (125, 42, 0),
    "SW2": (186, 11, 0), "SW3": (186, 15, 0), "SW4": (186, 19, 0), "SW5": (186, 23, 0), "SW6": (186, 27, 0),
    "R25": (184, 33, 90), "D4": (191, 33, 180),
    "R7": (207, 11, 0), "D5": (207, 18, 90), "Q3": (206, 26, 0), "R24": (200, 26, 90),
    "D3": (215, 21.5, 0), "R26": (225, 17, 0),
    "BZ1": (213, 40, 0), "D2": (207, 40, 270), "Q2": (208, 48, 0), "R23": (202, 48, 90),
    "J6": (190, 40, 0), "R16": (182, 50, 0), "R17": (187, 50, 0),
    "FB1": (118, 73, 90), "C12": (124, 95, 0), "C13": (130, 95, 0), "C14": (136, 95, 0), "C15": (142, 95, 0),
    "C16": (148, 95, 0), "U2": (152, 78, 0), "R20": (118, 85, 0), "C17": (161, 78.5, 0), "C18": (168, 87, 0), "C19": (162, 91, 0),
    "R21": (186, 72, 90), "R22": (186, 80, 90), "C20": (193, 76, 0), "C21": (198, 84, 0), "J3": (208, 78, 180),
    "R18": (122, 120, 90), "R19": (122, 128, 90),
    "U3": (145, 120, 0), "U4": (197, 120, 0), "J4": (162, 118, 0), "J5": (214, 118, 0),
    "C22": (128, 134, 0), "C23": (134, 134, 0), "C24": (180, 134, 0), "C25": (186, 134, 0),
}

# (ref, pin, ref, pin): straight or L-shaped wire; optional corner choice "h"/"v"
LINKS = [
    ("R14", "2", "Q4", "1"), ("R15", "2", "Q5", "1"),
    ("R8", "2", "R9", "1"), ("R10", "2", "R11", "1"),
    ("R12", "2", "C9", "1"),
    ("R25", "2", "D4", "2"), ("R7", "2", "D5", "2"), ("D5", "1", "Q3", "3"), ("R24", "2", "Q3", "1"),
    ("R23", "2", "Q2", "1"), ("R5", "2", "C3", "1"), ("Q6", "2", "Q6", "5"),
    ("U2", "2", "C17", "1", "h"), ("U2", "4", "C17", "2", "h"),
    ("D2", "1", "BZ1", "1", "v"), ("D2", "2", "BZ1", "2", "v"),
]
# extra labels on linked nets: net, x, y, angle
TAGS = [
    ("VBAT_SENSE", 66, 117.5, 0, 8), ("VBUS_SENSE", 88, 117.5, 0, 4), ("EN", 118, 20.5, 0, 4),
    ("DW_VCC", 55, 63.5, 0, 3), ("CHRG_N", 207, 21.5, 0, 1),
    ("BAT_D", 94.5, 68, 180, 0), ("VSYS", 207, 37, 90, 0), ("BUZ_N", 208, 41, 0, 0),
]


WIRES = [(207, 38.5, 207, 37)]
STUB = {("U2", "20"): 3, ("U8", "4"): 3, ("J6", "2"): 5}
# manual field positions (reference dx, dy, value dx, dy)
FIELDS = {"U8": (-2.5, -7, 4, -7), "U9": (3, -2.5, 5, 2.5), "FB1": (0, -1.7, 0, 2), "D5": (-2, -0.5, -2.2, 0.5),
          "J6": (0, -3, 1, 4), "D2": (-3, -0.5, -4, 0.5), "D4": (0, -2.2, 0, 1.6)}


def f(v):
    return f"{round(v * G, 4):g}"


def uid(*k):
    return ["uuid", str(uuid.uuid5(NS, "/".join(map(str, k))))]


def eff(size=1.27, just=None, hide=False, bold=False):
    font = ["font", ["size", str(size), str(size)]]
    if bold:
        font.append("bold")
    e = ["effects", font]
    if just:
        e.append(["justify"] + just.split())
    if hide:
        e.append("hide")
    return e


class Sheet:
    def __init__(self):
        self.libsyms, self.items, self.wires, self.pinpts = {}, [], [], []
        self.npwr = 0

    def lib(self, lib_id):
        if lib_id not in self.libsyms:
            s = K.load(lib_id)
            s[1] = Q(lib_id)
            self.libsyms[lib_id] = s
        return self.libsyms[lib_id]

    def symbol(self, lib_id, ref, value, x, y, rot, fields=(), fp="", bom=True, board=True, hide_ref=False, hide_val=False):
        sym = self.lib(lib_id)
        two = len(K.pins(sym)) == 2 and lib_id.startswith("Device:") and "Buzzer" not in lib_id
        ang = "90" if rot in (90, 270) else "0"
        if two and rot in (0,) and not lib_id.endswith((":LED", ":D", ":D_Schottky")) or two and lib_id.endswith((":LED", ":D", ":D_Schottky")) and rot in (90, 270):
            rp, vp, j = (x + 1, y - 0.5), (x + 1, y + 0.5), "left"
        elif two:
            rp, vp, j = (x, y - 1.1), (x, y + 1.2), None
        else:
            pr = {p[1]: p for p in K.children(sym, "property")}
            a = K.child(pr["Reference"], "at")
            b = K.child(pr["Value"], "at")
            dx, dy = K.xform(float(a[1]), float(a[2]), rot)
            ex, ey = K.xform(float(b[1]), float(b[2]), rot)
            rp, vp, j = (x + dx / G, y + dy / G), (x + ex / G, y + ey / G), None
            ang = "0" if rot in (0, 180) else "90"
            jr = K.child(K.child(pr["Reference"], "effects"), "justify")
            if jr and rot == 0:
                j = " ".join(jr[1:])
        if ref in FIELDS:
            o = FIELDS[ref]
            rp, vp, j = (x + o[0], y + o[1]), (x + o[2], y + o[3]), None
        s = ["symbol", ["lib_id", Q(lib_id)], ["at", f(x), f(y), str(rot)], ["unit", "1"],
             ["in_bom", "yes" if bom else "no"], ["on_board", "yes" if board else "no"], ["dnp", "no"], uid("sym", ref),
             ["property", Q("Reference"), Q(ref), ["at", f(rp[0]), f(rp[1]), ang], eff(just=j, hide=hide_ref)],
             ["property", Q("Value"), Q(value), ["at", f(vp[0]), f(vp[1]), ang], eff(just=j, hide=hide_val)],
             ["property", Q("Footprint"), Q(fp), ["at", f(x), f(y), "0"], eff(hide=True)],
             ["property", Q("Datasheet"), Q("~"), ["at", f(x), f(y), "0"], eff(hide=True)]]
        for k, v in fields:
            s.append(["property", Q(k), Q(v), ["at", f(x), f(y), "0"], eff(hide=True)])
        for num in K.pins(sym):
            s.append(["pin", Q(num), uid("pin", ref, num)])
        s.append(["instances", ["project", Q(NAME), ["path", Q("/" + ROOT), ["reference", Q(ref)], ["unit", "1"]]]])
        self.items.append(s)

    def pin(self, ref, num):
        x, y, rot = PLACE[ref]
        px, py, a, _, _ = K.pins(self.lib(P[ref].sym))[num]
        dx, dy = K.xform(px, py, rot)
        out = (a + rot + 180) % 360  # direction pointing away from the body
        return round(x + dx / G, 3), round(y + dy / G, 3), out

    def wire(self, x1, y1, x2, y2):
        if (x1, y1) != (x2, y2):
            self.wires.append(((round(x1, 3), round(y1, 3)), (round(x2, 3), round(y2, 3))))

    def terminal(self, net, x, y, d):
        """Label or power symbol at the end of a stub that runs in direction d."""
        if net in POWER:
            self.npwr += 1
            base = 270 if net == "GND" else 90
            self.symbol(POWER[net], f"#PWR{self.npwr:03d}", net, x, y, (d - base) % 360, hide_ref=True, bom=False, fields=())
            # keep the net name readable next to the symbol
            s = self.items[-1]
            off = {0: (1.2, 0), 180: (-1.2, 0), 90: (0, -1.5), 270: (0, 1.7)}[d]
            v = next(i for i in s if isinstance(i, list) and i[0] == "property" and i[1] == "Value")
            v[3] = ["at", f(x + off[0]), f(y + off[1]), "0" if d in (90, 270) else ("0" if (d - base) % 360 in (0, 180) else "90")]
            v[4] = eff(1.0, just={0: "left", 180: "left"}.get(d))
            if net == "GND":
                v[4] = eff(1.0, hide=True)
            if d in (0, 180) and net != "GND":
                v[3][3] = "90"
        else:
            just = {0: "left bottom", 90: "left bottom", 180: "right bottom", 270: "right bottom"}[d]
            self.items.append(["label", Q(net), ["at", f(x), f(y), str(d)], ["fields_autoplaced"], eff(just=just), uid("lab", net, x, y)])

    def flag(self, net, x, y):
        self.npwr += 1
        self.symbol("power:PWR_FLAG", f"#FLG{self.npwr:03d}", "PWR_FLAG", x, y, 0, hide_ref=True, bom=False)
        self.wire(x, y, x, y + 1)
        self.terminal(net, x, y + 1, 270)

    def split(self):
        """Break wires wherever another wire ends or a pin sits on them."""
        pts = {p for w in self.wires for p in w} | set(self.pinpts)
        out = []
        for a, b in self.wires:
            on = [p for p in pts if (a[0] == b[0] == p[0] and min(a[1], b[1]) <= p[1] <= max(a[1], b[1]))
                  or (a[1] == b[1] == p[1] and min(a[0], b[0]) <= p[0] <= max(a[0], b[0]))]
            on.sort()
            out += list(itertools.pairwise(on))
        self.wires = sorted(set(out))

    def junctions(self):
        pts = {}
        ends = [p for w in self.wires for p in w]
        for p in ends + self.pinpts:
            pts[p] = pts.get(p, 0) + 1
        for (x, y), n in pts.items():
            if n >= 3:
                self.items.append(["junction", ["at", f(x), f(y)], ["diameter", "0"], ["color", "0", "0", "0", "0"], uid("j", x, y)])


def main():
    s = Sheet()
    for ref, p in P.items():
        x, y, rot = PLACE[ref]
        fields = [("MPN", p.mpn), ("LCSC", p.lcsc), ("Description", p.desc)] if p.mpn else []
        s.symbol(p.sym, ref, p.value, x, y, rot, fields, p.fp, bom=bool(p.mpn))
        for n in {s.pin(ref, k)[:2] for k in p.nets}:
            s.pinpts.append(n)

    linked, tagged = set(), {t[0] for t in TAGS}
    for l in LINKS:
        (r1, p1, r2, p2), corner = l[:4], (l[4] if len(l) > 4 else "h")
        assert P[r1].nets[p1] == P[r2].nets[p2], l
        x1, y1, _ = s.pin(r1, p1)
        x2, y2, _ = s.pin(r2, p2)
        if x1 == x2 or y1 == y2:
            s.wire(x1, y1, x2, y2)
        elif corner == "h":
            s.wire(x1, y1, x2, y1)
            s.wire(x2, y1, x2, y2)
        else:
            s.wire(x1, y1, x1, y2)
            s.wire(x1, y2, x2, y2)
        linked |= {(r1, p1), (r2, p2)}
        net = P[r1].nets[p1]
        if net not in tagged and net not in POWER:  # name every internal net
            tagged.add(net)
            s.terminal(net, x1, round((y1 + y2) / 2, 1) if x1 == x2 else y1, 0)

    for w in WIRES:
        s.wire(*w)
    for net, x, y, d, ln in TAGS:
        if ln:
            s.wire(x, y, x + ln, y)
        s.terminal(net, x + ln, y, d)

    done = {s.pin(r, p)[:2] for r, p in linked}
    for ref, p in P.items():
        for num, net in p.nets.items():
            x, y, d = s.pin(ref, num)
            if (x, y) in done:
                continue
            done.add((x, y))
            if net is NC:
                s.items.append(["no_connect", ["at", f(x), f(y)], uid("nc", ref, num)])
                continue
            n = 0 if p.sym == "Connector:TestPoint" else 1
            if p.sym == "Connector:TestPoint":
                d, n = 270, 1
            n = STUB.get((ref, num), n)
            dx, dy = {0: (n, 0), 180: (-n, 0), 90: (0, -n), 270: (0, n)}[d]
            s.wire(x, y, x + dx, y + dy)
            s.terminal(net, x + dx, y + dy, d)

    for i, net in enumerate(("VBUS", "GND", "VSYS", "+3V3A", "BATN")):
        s.flag(net, 72 + i * 7, 91)

    s.split()
    s.junctions()
    for a, b in s.wires:
        s.items.append(["wire", ["pts", ["xy", f(a[0]), f(a[1])], ["xy", f(b[0]), f(b[1])]],
                        ["stroke", ["width", "0"], ["type", "default"]], uid("w", a, b)])
    for x1, y1, x2, y2, t in FRAMES:
        s.items.append(["rectangle", ["start", f(x1), f(y1)], ["end", f(x2), f(y2)],
                        ["stroke", ["width", "0.2"], ["type", "dash"]], ["fill", ["type", "none"]], uid("fr", t)])
        s.items.append(["text", Q(t), ["at", f(x1 + 1), f(y1 + 1.6), "0"], eff(2.2, "left bottom", bold=True), uid("t", t)])
    for x, y, t in NOTES:
        s.items.append(["text", Q(t), ["at", f(x), f(y), "0"], eff(1.4, "left bottom"), uid("n", t)])

    sch = ["kicad_sch", ["version", "20230121"], ["generator", "eeschema"], ["uuid", ROOT], ["paper", Q("A2")],
           ["title_block", ["title", Q("ESP32 Bluetooth Speaker")], ["date", Q("2026-12-31")], ["rev", Q("1.0")],
            ["company", Q("Maker community open hardware - MIT License")],
            ["comment", "1", Q("A2DP sink, PCM5102A line out, 2x MAX98357A, TP4056 charger, 80x50 mm")]],
           ["lib_symbols"] + list(s.libsyms.values())] + s.items + \
          [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]]]
    out = os.path.join(K.HW, NAME + ".kicad_sch")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(K.dump(sch) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
