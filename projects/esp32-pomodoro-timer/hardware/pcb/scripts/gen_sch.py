"""Generate lib/pomodoro.kicad_sym and pomodoro.kicad_sch (KiCad 7 format).

Coordinates are in units of 1.27 mm so every pin lands on KiCad's 50 mil grid.
Usage: python3 gen_sch.py <kicad7 symbols dir>
"""
import itertools
import re
import sys
import uuid
from pathlib import Path

from design import KINDS, PARTS

HW = Path(__file__).resolve().parent.parent
SYMDIR = Path(sys.argv[1])
U = 1.27
NS = uuid.UUID("6f1c8f0e-6d0a-4f53-9b57-504f4d4f444f")
ROOT = str(uuid.uuid5(NS, "root"))


def uid(key):
    return str(uuid.uuid5(NS, key))


def n(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- symbols
def block(text, start):
    depth, i, quoted = 0, start, False
    while True:
        c = text[i]
        if c == '"' and text[i - 1] != "\\":
            quoted = not quoted
        elif not quoted:
            depth += (c == "(") - (c == ")")
            if depth == 0:
                return text[start:i + 1]
        i += 1


def lib_symbol(lib, name, rename=None):
    """Copy a stock symbol into the project library, flattening `extends`."""
    text = (SYMDIR / f"{lib}.kicad_sym").read_text()
    body = block(text, text.index(f'(symbol "{name}"'))
    base = re.search(r'\(extends "([^"]+)"\)', body)
    if base:
        body = block(text, text.index(f'(symbol "{base[1]}"')).replace(f'"{base[1]}', f'"{name}')
    return body.replace(f'"{name}', f'"{rename}') if rename else body


FONT = "(effects (font (size 1.27 1.27)))"
HIDE = "(effects (font (size 1.27 1.27)) hide)"


def box_symbol(name, w, h, pins, prefix="U", desc=""):
    """pins: (number, name, type, side, offset[, hidden]); offset in units, down/right positive."""
    out = [f'(symbol "{name}" (pin_names (offset 0.762)) (in_bom yes) (on_board yes)',
           f'(property "Reference" "{prefix}" (at 0 {n((h + 1.5) * U)} 0) {FONT})',
           f'(property "Value" "{name}" (at 0 {n(-(h + 1.5) * U)} 0) {FONT})',
           f'(property "Footprint" "" (at 0 0 0) {HIDE})',
           f'(property "Datasheet" "" (at 0 0 0) {HIDE})',
           f'(property "ki_description" "{desc}" (at 0 0 0) {HIDE})',
           (f'(symbol "{name}_0_1" (rectangle (start {n(-w * U)} {n(h * U)}) (end {n(w * U)} {n(-h * U)})'
           ' (stroke (width 0.254) (type default)) (fill (type background))))'),
           f'(symbol "{name}_1_1"']
    for num, pname, ptype, side, off, *hidden in pins:
        x, y, a = {"L": (-w - 2, -off, 0), "R": (w + 2, -off, 180),
                   "T": (off, h + 2, 270), "B": (off, -h - 2, 90)}[side]
        out.append(f'(pin {ptype} line (at {n(x * U)} {n(y * U)} {a}) (length 2.54) {"hide" if hidden else ""}'
                   f' (name "{pname}" {FONT}) (number "{num}" {FONT}))')
    return "\n".join(out) + "\n))"


def power_symbol(name):
    return lib_symbol("power", "VCC", name)


NC = [4, 7, 9, 10, 15, 17, 24, 25, 28, 29, 32, 33, 34, 35]
LIB = {
    "R": lib_symbol("Device", "R"), "C": lib_symbol("Device", "C"), "LED": lib_symbol("Device", "LED"),
    "D": lib_symbol("Device", "D"), "D_Schottky": lib_symbol("Device", "D_Schottky"),
    "Buzzer": lib_symbol("Device", "Buzzer"), "SW_Push": lib_symbol("Switch", "SW_Push"),
    "Conn_01x02": lib_symbol("Connector_Generic", "Conn_01x02"),
    "Conn_01x04": lib_symbol("Connector_Generic", "Conn_01x04"),
    "USB_C": lib_symbol("Connector", "USB_C_Receptacle_USB2.0_16P", "USB_C"),
    "USBLC6-2SC6": lib_symbol("Power_Protection", "USBLC6-2SC6"),
    "AO3400A": lib_symbol("Transistor_FET", "AO3400A"), "AO3401A": lib_symbol("Transistor_FET", "AO3401A"),
    "WS2812B": lib_symbol("LED", "WS2812B"), "TestPoint": lib_symbol("Connector", "TestPoint"),
    "MountingHole": lib_symbol("Mechanical", "MountingHole"),
    "GND": lib_symbol("power", "GND"), "+3V3": lib_symbol("power", "+3V3"), "VBUS": lib_symbol("power", "VBUS"),
    "+BATT": lib_symbol("power", "+BATT"), "PWR_FLAG": lib_symbol("power", "PWR_FLAG"),
    "VSYS": power_symbol("VSYS"), "VLED": power_symbol("VLED"),
    "ESP32-C3-MINI-1": box_symbol("ESP32-C3-MINI-1", 14, 24, [
        (3, "3V3", "power_in", "T", 0), (1, "GND", "power_in", "B", 0),
        *[(k, "GND", "passive", "B", 0, 1) for k in [2, 11, 14, *range(36, 54)]],
        (8, "EN", "input", "L", -18), (23, "IO9/BOOT", "bidirectional", "L", -8),
        (5, "IO2", "bidirectional", "L", 0), (22, "IO8", "bidirectional", "L", 8),
        (12, "IO0/ADC", "bidirectional", "L", 14), (13, "IO1", "bidirectional", "L", 17),
        (16, "IO10", "bidirectional", "L", 20),
        (6, "IO3", "bidirectional", "R", -16), (18, "IO4", "bidirectional", "R", -13),
        (19, "IO5/WAKE", "bidirectional", "R", -10), (20, "IO6", "bidirectional", "R", -4),
        (21, "IO7", "bidirectional", "R", -1), (26, "IO18/USB_D-", "bidirectional", "R", 5),
        (27, "IO19/USB_D+", "bidirectional", "R", 8), (30, "IO20/RXD", "bidirectional", "R", 14),
        (31, "IO21/TXD", "bidirectional", "R", 17),
        *[(k, "NC", "no_connect", "L", -16 + i, 1) for i, k in enumerate(NC[:7])],
        *[(k, "NC", "no_connect", "R", -23 + i, 1) for i, k in enumerate(NC[7:])],
    ], desc="Wi-Fi/BLE module, 4 MB flash, PCB antenna"),
    "TP4056": box_symbol("TP4056", 10, 12, [
        (4, "VCC", "power_in", "L", -9), (8, "CE", "input", "L", -5), (1, "TEMP", "input", "L", 9),
        (3, "GND", "power_in", "B", -2), (9, "EP", "passive", "B", 2),
        (5, "BAT", "passive", "R", -9), (2, "PROG", "passive", "R", -3),
        (7, "~{CHRG}", "open_collector", "R", 3), (6, "~{STDBY}", "open_collector", "R", 9)],
        desc="1A linear Li-ion charger"),
    "DW01A": box_symbol("DW01A", 8, 8, [
        (5, "VCC", "passive", "L", -4), (6, "GND", "passive", "L", 4), (1, "OD", "output", "R", -6),
        (3, "OC", "output", "R", -2), (2, "CS", "input", "R", 5), (4, "TD", "no_connect", "L", 0, 1)],
        desc="1-cell Li-ion protection"),
    "FS8205A": box_symbol("FS8205A", 8, 9, [
        (6, "G1", "input", "L", -5), (4, "G2", "input", "L", -1), (1, "S1", "passive", "R", -7),
        (2, "D", "passive", "R", -2), (5, "D", "passive", "R", 2), (3, "S2", "passive", "R", 7)],
        prefix="Q", desc="Dual N-MOSFET, common drain"),
    "ME6211C33": box_symbol("ME6211C33", 7, 5, [
        (1, "VIN", "power_in", "L", -2), (3, "CE", "input", "L", 2), (2, "VSS", "power_in", "B", 0),
        (5, "VOUT", "power_out", "R", -2), (4, "NC", "no_connect", "R", 2, 1)], desc="3.3V 500mA LDO"),
    "EC11": box_symbol("EC11", 6, 6, [
        ("A", "A", "passive", "L", -3), ("B", "B", "passive", "L", 3), ("C", "C", "passive", "B", 0),
        ("MP", "MP", "passive", "B", 3),
        ("S1", "S1", "passive", "R", -3), ("S2", "S2", "passive", "R", 3)], prefix="SW",
        desc="Rotary encoder with push switch"),
}
SYMBOL_OF = {
    "mcu": "ESP32-C3-MINI-1", "charger": "TP4056", "protect": "DW01A", "dualfet": "FS8205A", "ldo": "ME6211C33",
    "esd": "USBLC6-2SC6", "pmos": "AO3401A", "nmos": "AO3400A", "schottky": "D_Schottky", "diode": "D",
    "led_r": "LED", "led_g": "LED", "ws2812": "WS2812B", "buzzer": "Buzzer", "usb": "USB_C", "button": "SW_Push",
    "bat": "Conn_01x02", "oled": "Conn_01x04", "encoder": "EC11", "tp": "TestPoint", "hole": "MountingHole",
}

# ---------------------------------------------------------------- drawing state
out, wires, pin_points = [], [], []
placed = set()
DY = 0  # vertical offset of the row being drawn


def pins_of(sym):
    return [(m[3], float(m[1]), float(m[2])) for m in re.finditer(
        r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) [-\d.]+\).*?\(number "([^"]*)"', LIB[sym], re.DOTALL)]


def sym(ref, x, y, rot=0, mirror="", ref_at=None, val_at=None, justify="left"):
    kind = PARTS[ref]
    value, fp, mpn, lcsc, _, assembly = KINDS[kind]
    name = SYMBOL_OF.get(kind, "R" if ref[0] == "R" else "C")
    placed.add(ref)
    y += DY
    horizontal = rot in (90, 270) or name in ("LED", "D", "D_Schottky", "SW_Push")
    if ref_at is None:
        ref_at, val_at = (((0, -2.2), (0, 2.4)) if horizontal else ((1.6, -1), (1.6, 1)))
        justify = "" if horizontal else "left"
    text_rot = 90 if rot in (90, 270) else 0
    def prop(key, val, at, hide):
        j = f"(justify {justify})" if justify and not hide else ""
        return (f'(property "{key}" "{val}" (at {n((x + at[0]) * U)} {n((y + at[1]) * U)} {text_rot}) '
                f'(effects (font (size 1.27 1.27)) {j} {"hide" if hide else ""}))')
    bom = "no" if assembly == "NONE" else "yes"
    pins = pins_of(name)
    for _, px, py in pins:
        if mirror == "x":
            py = -py
        elif mirror == "y":
            px = -px
        c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[rot]
        pin_points.append((round(x + (px * c - py * s) / U, 3), round(y - (px * s + py * c) / U, 3)))
    out.append(
        f'(symbol (lib_id "pomodoro:{name}") (at {n(x * U)} {n(y * U)} {rot}) {f"(mirror {mirror})" if mirror else ""} '
        f'(unit 1) (in_bom {bom}) (on_board yes) (dnp no) (uuid {uid(ref)})\n'
        + prop("Reference", ref, ref_at, False) + "\n" + prop("Value", value, val_at, False) + "\n"
        + prop("Footprint", fp, (0, 0), True) + "\n" + prop("Datasheet", "", (0, 0), True) + "\n"
        + prop("MPN", mpn, (0, 0), True) + "\n" + prop("LCSC", lcsc, (0, 0), True) + "\n"
        + "\n".join(f'(pin "{p}" (uuid {uid(ref + "." + p)}))' for p, _, _ in pins)
        + f'\n(instances (project "pomodoro" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')


pwr_count = 0


def pwr(name, x, y, rot=0):
    global pwr_count
    pwr_count += 1
    ref = f"#{'FLG' if name == 'PWR_FLAG' else 'PWR'}{pwr_count:03d}"
    dy = {"GND": 5}.get(name, -3.2) * (-1 if rot == 180 else 1)
    dx = {270: -5.5, 90: 5.5}.get(rot, 0) if name == "GND" else 0
    if name == "GND" and rot:
        dy = 0
    y += DY
    pin_points.append((x, y))
    hide = "hide" if name in ("GND", "PWR_FLAG") else ""
    out.append(
        f'(symbol (lib_id "pomodoro:{name}") (at {n(x * U)} {n(y * U)} {rot}) (unit 1) (in_bom yes) (on_board yes) (dnp no) '
        f'(uuid {uid(ref)})\n(property "Reference" "{ref}" (at {n(x * U)} {n(y * U)} 0) {HIDE})\n'
        f'(property "Value" "{name}" (at {n((x + dx) * U)} {n((y + dy) * U)} 0) (effects (font (size 1.27 1.27)) {hide}))\n'
        f'(property "Footprint" "" (at 0 0 0) {HIDE})\n(property "Datasheet" "" (at 0 0 0) {HIDE})\n'
        f'(pin "1" (uuid {uid(ref + ".1")}))\n(instances (project "pomodoro" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')


def wire(*pts):
    for a, b in itertools.pairwise(pts):
        assert a[0] == b[0] or a[1] == b[1], (a, b)
        wires.append(((a[0], a[1] + DY), (b[0], b[1] + DY)))


def label(text, x, y, rot=0):
    y += DY
    just = {0: "left", 90: "left", 180: "right", 270: "right"}[rot]
    out.append(f'(label "{text}" (at {n(x * U)} {n(y * U)} {rot}) (effects (font (size 1.27 1.27)) '
               f'(justify {just} bottom)) (uuid {uid(f"label{text}{x}{y}")}))')


def no_connect(x, y):
    y += DY
    out.append(f'(no_connect (at {n(x * U)} {n(y * U)}) (uuid {uid(f"nc{x}{y}")}))')


def frame(title, x0, y0, x1, y1, note=""):
    y0, y1 = y0 + DY, y1 + DY
    out.append(f'(rectangle (start {n(x0 * U)} {n(y0 * U)}) (end {n(x1 * U)} {n(y1 * U)}) '
               f'(stroke (width 0.2) (type dash) (color 120 120 120 1)) (fill (type none)) (uuid {uid(title)}))')
    text(title, x0 + 1.5, y0 + 3, 2.0, True)
    if note:
        text(note, x0 + 1.5, y1 - 1.2, 1.27)


def text(s, x, y, size=1.27, bold=False):
    out.append(f'(text "{s}" (at {n(x * U)} {n(y * U)} 0) (effects (font (size {size} {size}) {"bold" if bold else ""}) '
               f'(justify left bottom)) (uuid {uid("text" + s)}))')


def on(p, w):
    (x0, y0), (x1, y1) = w
    return min(x0, x1) <= p[0] <= max(x0, x1) and min(y0, y1) <= p[1] <= max(y0, y1)


def split_wires():
    """KiCad only connects at wire ends, so break wires at every pin and T junction."""
    points = {q for w in wires for q in w} | set(pin_points)
    pieces = []
    for w in wires:
        stops = sorted(p for p in points if on(p, w))
        pieces += itertools.pairwise(stops)
    wires[:] = dict.fromkeys(pieces)


def junctions():
    for p in sorted({q for w in wires for q in w} | set(pin_points)):
        ends = sum(p in w for w in wires)
        through = sum(on(p, w) and p not in w for w in wires)
        if ends + 2 * through + pin_points.count(p) >= 3 and ends + through:
            out.append(f'(junction (at {n(p[0] * U)} {n(p[1] * U)}) (diameter 0) (color 0 0 0 0) (uuid {uid(f"j{p}")}))')


# ================================================================ sheet
# ---- USB-C
frame("1. USB-C 输入 / ESD", 9, 10, 106, 72, "CC1/CC2 各自 5.1k 下拉：C-to-C 线也能取电")
sym("J1", 28, 42, ref_at=(-8, -15.5), val_at=(-2, -15.5))
wire((40, 30), (48, 30), (48, 26)); pwr("VBUS", 48, 26)
wire((40, 34), (64, 34)); sym("R1", 64, 37); pwr("GND", 64, 40); label("CC1", 42, 34)
wire((40, 36), (56, 36), (56, 40)); sym("R2", 56, 43); pwr("GND", 56, 46); label("CC2", 42, 36)
wire((40, 40), (44, 40)); wire((40, 42), (44, 42)); wire((44, 40), (44, 42)); wire((44, 40), (46, 40)); label("USB_DN", 45, 40)
wire((40, 44), (44, 44)); wire((40, 46), (44, 46)); wire((44, 44), (44, 46)); wire((44, 46), (46, 46)); label("USB_DP", 45, 46)
no_connect(40, 52); no_connect(40, 54)
wire((22, 60), (22, 63), (28, 63)); wire((28, 60), (28, 63)); pwr("GND", 28, 63)
sym("U5", 82, 54, ref_at=(3, -4.5), val_at=(3, 7.5))
wire((78, 54), (75, 54)); label("USB_DN", 75, 54, 180); wire((78, 56), (75, 56)); label("USB_DP", 75, 56, 180)
wire((86, 54), (89, 54)); label("USB_DN", 89, 54); wire((86, 56), (89, 56)); label("USB_DP", 89, 56)
pwr("VBUS", 82, 50); pwr("GND", 82, 60)

# ---- charger
frame("2. TP4056 充电（500 mA）", 110, 10, 206, 72, "I = 1200 V / R3；电池小于 500 mAh 时把 R3 换成 1200/(0.5C) kΩ")
sym("U2", 150, 40, ref_at=(-10, -13.5), val_at=(-4, -13.5))
pwr("VBUS", 124, 27); wire((124, 27), (124, 31), (138, 31)); sym("C1", 124, 34); pwr("GND", 124, 37)
wire((134, 31), (134, 35), (138, 35)); wire((138, 49), (135, 49), (135, 51)); pwr("GND", 135, 51)
wire((148, 54), (148, 56), (152, 56)); wire((152, 54), (152, 56)); pwr("GND", 148, 56)
pwr("PWR_FLAG", 130, 31)
wire((162, 31), (186, 31)); pwr("+BATT", 172, 31); pwr("PWR_FLAG", 180, 31); sym("C2", 186, 34); pwr("GND", 186, 37)
wire((162, 37), (164, 37)); sym("R3", 167, 37, 90, ref_at=(-2, -2.2), val_at=(2, -2.2), justify=""); pwr("GND", 170, 37, 90)
for ref, res, y in (("D3", "R4", 43), ("D4", "R5", 49)):
    wire((162, y), (167, y)); sym(ref, 170, y, ref_at=(-1.5, -2.4), val_at=(3, -2.4), justify=""); wire((173, y), (177, y)); sym(res, 180, y, 270, ref_at=(-2, -2.2), val_at=(2, -2.2), justify=""); wire((183, y), (196, y))
wire((196, 49), (196, 39)); pwr("VBUS", 196, 39)

# ---- protection
frame("3. 电池接口与过充/过放/短路保护", 210, 10, 321, 72, "J2 第 1 脚为正极。PH2.0 线序各家不同，插入前务必用万用表核对")
sym("J2", 218, 34, mirror="y", ref_at=(2, -3.5), val_at=(2, 5.5))
wire((222, 34), (228, 34), (228, 28)); pwr("+BATT", 228, 28)
wire((222, 36), (226, 36), (226, 44)); label("BATT-", 226, 44, 270)
sym("U3", 262, 38, ref_at=(-8, -9.5), val_at=(-2, -9.5))
pwr("+BATT", 236, 30); wire((236, 30), (236, 34), (238, 34)); sym("R6", 241, 34, 90); wire((244, 34), (252, 34))
sym("C3", 247, 37); wire((247, 40), (247, 42), (252, 42)); wire((247, 42), (243, 42)); label("BATT-", 243, 42, 180)
sym("Q5", 294, 37, ref_at=(-8, -10.5), val_at=(-3, -10.5))
wire((272, 32), (284, 32)); wire((272, 36), (284, 36)); label("DW_OD", 273, 32); label("DW_OC", 273, 36)
wire((272, 43), (275, 43)); sym("R7", 278, 43, 90); wire((281, 43), (283, 43), (283, 46)); pwr("GND", 283, 46)
wire((304, 30), (307, 30)); label("BATT-", 307, 30)
wire((304, 35), (307, 35), (307, 39), (304, 39)); wire((304, 44), (307, 44), (307, 46)); pwr("GND", 307, 46)

# ---- power path
DY = -7
frame("4. 负载共享 + 3.3V LDO + 电池电压采样", 9, 81, 162, 137, "插 USB 时由 VBUS 经 D1 供电、Q1 关断，充电电流不经过负载；拔掉后 Q1 自动接通电池")
pwr("VBUS", 16, 94); wire((16, 94), (22, 94)); sym("D1", 25, 94, 180, ref_at=(0, -2.4), val_at=(0, 2.6), justify="")
wire((28, 94), (74, 94)); pwr("VSYS", 62, 94); pwr("PWR_FLAG", 54, 94)
sym("Q1", 40, 110, mirror="x", ref_at=(4, -1), val_at=(4, 1)); wire((42, 106), (42, 94))
wire((42, 114), (42, 117)); pwr("+BATT", 42, 117, 180)
pwr("VBUS", 27, 106); wire((27, 106), (27, 110), (36, 110)); sym("R8", 27, 113); pwr("GND", 27, 116)
sym("C4", 48, 97); pwr("GND", 48, 100)
sym("U4", 83, 96, ref_at=(-7, -6.5), val_at=(-1, -6.5)); wire((70, 94), (70, 98), (74, 98)); pwr("GND", 83, 103)
wire((92, 94), (118, 94)); pwr("+3V3", 116, 94); sym("C5", 98, 97); pwr("GND", 98, 100); sym("C6", 108, 97); pwr("GND", 108, 100)
pwr("+BATT", 130, 92); sym("R9", 130, 95); wire((130, 98), (130, 102)); sym("R10", 130, 105); pwr("GND", 130, 108)
wire((130, 100), (146, 100)); sym("C10", 141, 103); pwr("GND", 141, 106); label("VBAT_SNS", 146, 100)
pwr("PWR_FLAG", 140, 126); wire((140, 126), (146, 126)); pwr("GND", 146, 126)

# ---- encoder
frame("5. EC11 旋转编码器", 166, 81, 250, 137, "A/B 用 100k 上拉，触点停在闭合位时睡眠漏电仍小于 0.1 mA；ENC_SW 接 IO5（RTC 域），可从深度睡眠唤醒")
sym("SW1", 216, 112, ref_at=(-6, -7.5), val_at=(-1, -7.5))
wire((208, 109), (180, 109)); label("ENC_A", 180, 109, 180); wire((208, 115), (180, 115)); label("ENC_B", 180, 115, 180)
sym("R14", 201, 106); pwr("+3V3", 201, 103); sym("R15", 191, 102); pwr("+3V3", 191, 99); wire((191, 105), (191, 115), (191, 118))
sym("C17", 191, 121); pwr("GND", 191, 124); wire((201, 109), (201, 118)); sym("C16", 201, 121); pwr("GND", 201, 124)
wire((219, 120), (216, 120)); pwr("GND", 216, 120); wire((224, 109), (238, 109)); label("ENC_SW", 238, 109)
sym("R16", 231, 106); pwr("+3V3", 231, 103); sym("C18", 231, 112); pwr("GND", 231, 115); wire((224, 115), (226, 115), (226, 118)); pwr("GND", 226, 118)

# ---- OLED
frame("6. 0.96 寸 SSD1306 OLED（I2C 0x3C）", 254, 81, 321, 137, "脚序 GND-VCC-SCL-SDA。买到 VCC-GND 版本请勿直插")
sym("J3", 308, 110, ref_at=(-1, -4.5), val_at=(-1, 6.5)); wire((304, 108), (300, 108), (300, 105)); pwr("GND", 300, 105, 180)
wire((304, 110), (290, 110), (290, 104)); pwr("+3V3", 290, 104); sym("C19", 283, 113); wire((290, 110), (283, 110)); pwr("GND", 283, 116)
wire((304, 112), (302, 112)); label("I2C_SCL", 302, 112, 180); wire((304, 114), (302, 114)); label("I2C_SDA", 302, 114, 180)
for ref, x, net in (("R17", 262, "I2C_SCL"), ("R18", 271, "I2C_SDA")):
    sym(ref, x, 107); pwr("+3V3", x, 104); wire((x, 110), (x, 112)); label(net, x, 112, 270)

# ---- MCU
DY = -14
frame("7. ESP32-C3-MINI-1", 9, 146, 162, 226, "IO2/IO8/IO9 是启动配置脚：IO2、IO8 上拉，按住 BOOT 上电进入下载模式")
sym("U1", 82, 190, ref_at=(-14, -25.5), val_at=(2, -25.5))
wire((82, 164), (82, 158), (112, 158)); pwr("+3V3", 82, 158); sym("C8", 102, 161); pwr("GND", 102, 164); sym("C7", 112, 161); pwr("GND", 112, 164)
pwr("GND", 82, 216)
wire((66, 172), (34, 172)); sym("SW3", 30, 172); wire((26, 172), (20, 172), (20, 174)); pwr("GND", 20, 174); label("EN", 58, 172)
sym("R11", 52, 169); pwr("+3V3", 52, 166); sym("C9", 42, 175); pwr("GND", 42, 178)
wire((66, 182), (56, 182), (56, 186), (34, 186)); sym("SW2", 30, 186); wire((26, 186), (20, 186), (20, 188)); pwr("GND", 20, 188); label("BOOT", 58, 182)
wire((66, 190), (62, 190)); sym("R12", 59, 190, 90); wire((56, 190), (48, 190)); wire((66, 198), (62, 198)); sym("R13", 59, 198, 90)
wire((56, 198), (48, 198)); wire((48, 198), (48, 190)); wire((48, 194), (42, 194), (42, 192)); pwr("+3V3", 42, 192)
for y, net in ((204, "VBAT_SNS"), (207, "LED_EN"), (210, "BUZZER")):
    wire((66, y), (62, y)); label(net, 62, y, 180)
for y, net in ((174, "ENC_A"), (177, "ENC_B"), (180, "ENC_SW"), (186, "I2C_SDA"), (189, "I2C_SCL"), (195, "USB_DN"), (198, "USB_DP")):
    wire((98, y), (102, y)); label(net, 102, y)
wire((98, 204), (102, 204)); label("LED_DATA", 102, 204); sym("TP1", 128, 206, ref_at=(2, -3), val_at=(2, -1)); pwr("GND", 128, 206)
wire((98, 207), (140, 207)); label("UART_TX", 102, 207); sym("TP2", 140, 207, ref_at=(2, -3), val_at=(2, -1))

# ---- LED ring
frame("8. WS2812B ×4 进度灯环", 166, 146, 321, 190, "睡眠时 Q2 整路断电。VLED 来自 VSYS；V6 版 VIH = 0.55·VDD，3.3V 数据线可直驱")
pwr("VSYS", 200, 153); sym("Q2", 198, 160, mirror="x", ref_at=(4, -1), val_at=(4, 1)); wire((200, 153), (200, 156))
wire((200, 154), (188, 154)); sym("R19", 188, 157, ref_at=(-5, -1), val_at=(-5, 1)); wire((188, 160), (194, 160)); wire((188, 160), (188, 164))
sym("Q3", 186, 168, ref_at=(4, -1), val_at=(4, 1)); pwr("GND", 188, 172); wire((182, 168), (176, 168)); label("LED_EN", 176, 168, 180)
sym("R20", 179, 171, ref_at=(-6, -1), val_at=(-6, 1)); pwr("GND", 179, 174)
wire((200, 164), (211, 164), (211, 156), (314, 156)); pwr("VLED", 214, 156); pwr("PWR_FLAG", 211, 156); sym("C11", 217, 159); pwr("GND", 217, 162)
sym("R23", 218, 172, 90); wire((215, 172), (211, 172)); label("LED_DATA", 211, 172, 180); wire((221, 172), (224, 172))
for i, (ref, cap) in enumerate((("D5", "C12"), ("D6", "C13"), ("D7", "C14"), ("D8", "C15"))):
    x = 230 + 26 * i
    sym(ref, x, 172, ref_at=(1.5, -5.5), val_at=(2, 6)); wire((x, 166), (x, 156)); pwr("GND", x, 178)
    if i < 3:
        wire((x + 6, 172), (x + 20, 172))
    if i < 3:
        sym(cap, x + 11, 159); pwr("GND", x + 11, 162)
sym("C15", 314, 159, ref_at=(1.6, -1), val_at=(1.6, 1)); pwr("GND", 314, 162); no_connect(314, 172)

# ---- buzzer
frame("9. 无源蜂鸣器", 166, 194, 236, 226)
pwr("VSYS", 212, 199); sym("R22", 212, 202); wire((212, 205), (212, 207), (218, 207)); sym("LS1", 220, 209, ref_at=(4, -1), val_at=(4, 1))
wire((218, 211), (212, 211), (212, 214)); sym("Q4", 210, 218, ref_at=(4, -1), val_at=(4, 1)); pwr("GND", 212, 222)
sym("D2", 202, 209, 270, ref_at=(-4, -1), val_at=(-6, 1), justify=""); wire((202, 206), (212, 206)); wire((202, 212), (212, 212))
wire((206, 218), (190, 218)); label("BUZZER", 190, 218, 180); sym("R21", 196, 221); pwr("GND", 196, 224)

# ---- holes
frame("10. 安装孔 M2", 248, 194, 321, 208)
for i in range(4):
    sym(f"H{i + 1}", 268 + 13 * i, 202, ref_at=(2.5, -1), val_at=(2.5, 1))

assert placed == set(PARTS), set(PARTS) ^ placed
split_wires()
junctions()
for a, b in wires:
    out.append(f"(wire (pts (xy {n(a[0] * U)} {n(a[1] * U)}) (xy {n(b[0] * U)} {n(b[1] * U)})) "
               f"(stroke (width 0) (type default)) (uuid {uid(f'w{a}{b}')}))")

(HW / "lib").mkdir(exist_ok=True)
(HW / "lib/pomodoro.kicad_sym").write_text(
    "(kicad_symbol_lib (version 20220914) (generator pomodoro_gen)\n" + "\n".join(LIB.values()) + "\n)\n")
embedded = [s.replace(f'(symbol "{k}"', f'(symbol "pomodoro:{k}"', 1) for k, s in LIB.items()]
(HW / "pomodoro.kicad_sch").write_text(
    f'(kicad_sch (version 20230121) (generator pomodoro_gen)\n(uuid {ROOT})\n(paper "A3")\n'
    '(title_block (title "ESP32-C3 桌面番茄钟") (date "2026-12-31") (rev "1.0") (company "Open hardware")\n'
    '(comment 1 "MIT License"))\n(lib_symbols\n' + "\n".join(embedded) + "\n)\n" + "\n".join(out)
    + '\n(sheet_instances (path "/" (page "1"))))\n')
print(f"{len(placed)} symbols, {len(wires)} wires")
