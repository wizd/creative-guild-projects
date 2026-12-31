#!/usr/bin/env python3
"""
Generate KiCad 8 standalone schematic (guild_feeder.kicad_sch) for Maker Guild Project #26:
Pet Automatic Feeder (ESP32-WROOM-32D + SG90 + IR Low-Food Sensor + USB-C 5V/2A).

All coordinates are strictly snapped to KiCad's 1.27 mm / 2.54 mm grid.
All symbols are embedded in (lib_symbols ...) so the file opens cleanly in KiCad 8 without external libs.
"""

from __future__ import annotations

import math
import uuid
from pathlib import Path

ROOT_NS = uuid.UUID("26262626-0026-4026-8026-000000000026")
_uid_counter = 0


def next_uuid(tag: str = "") -> str:
    global _uid_counter
    _uid_counter += 1
    return str(uuid.uuid5(ROOT_NS, f"gf26-{_uid_counter}-{tag}"))


def fmt(v: float) -> str:
    if abs(v - round(v)) < 1e-6:
        return str(round(v))
    return f"{v:.2f}".rstrip("0").rstrip(".")


def ki_pin_world(sx: float, sy: float, rot: float, px: float, py: float) -> tuple[float, float]:
    """Exact KiCad 8 lib->sheet transform (lib Y-up -> CCW rot -> sheet Y-down)."""
    rad = math.radians(rot)
    c = round(math.cos(rad))
    s = round(math.sin(rad))
    rx = px * c - py * s
    ry = px * s + py * c
    return (round(sx + rx, 2), round(sy - ry, 2))


# ---------------------------------------------------------------------------
# Embedded KiCad 8 Library Symbol Definitions (Y-up local coordinate system)
# ---------------------------------------------------------------------------

def build_lib_symbols() -> tuple[str, dict[str, dict[str, tuple[float, float]]]]:
    """Returns (sexpr_text, pin_map[lib_id][pin_num] = (px, py))."""
    pin_map: dict[str, dict[str, tuple[float, float]]] = {}
    blocks: list[str] = []

    def pin_s(etype: str, x: float, y: float, angle: int, length: float, name: str, num: str) -> str:
        return (
            f'        (pin {etype} line (at {fmt(x)} {fmt(y)} {angle}) (length {fmt(length)})\n'
            f'          (name "{name}" (effects (font (size 1.016 1.016))))\n'
            f'          (number "{num}" (effects (font (size 1.016 1.016))))\n'
            f'        )'
        )

    def sym_wrap(lib_id: str, ref_prefix: str, graphics: str, pins: list[str],
                 pin_coords: dict[str, tuple[float, float]], is_power: bool = False,
                 ref_pos: tuple[float, float] = (2.54, 1.27),
                 val_pos: tuple[float, float] = (2.54, -1.27)) -> None:
        pin_map[lib_id] = pin_coords
        pwr_flag = " (power)" if is_power else ""
        hide_ref = " hide" if is_power else ""
        short = lib_id.split(":", 1)[1]
        pin_names_line = " (pin_names (offset 0.508))" if not is_power else " (pin_numbers hide) (pin_names (offset 0) hide)"
        blocks.append(f'''    (symbol "{lib_id}"{pwr_flag}{pin_names_line} (in_bom {"no" if is_power else "yes"}) (on_board {"no" if is_power else "yes"})
      (property "Reference" "{ref_prefix}" (at {fmt(ref_pos[0])} {fmt(ref_pos[1])} 0) (effects (font (size 1.27 1.27)){hide_ref}))
      (property "Value" "{short}" (at {fmt(val_pos[0])} {fmt(val_pos[1])} 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "{short}_0_1"
{graphics}
      )
      (symbol "{short}_1_1"
{chr(10).join(pins)}
      )
    )''')

    # 1. Power symbols (+5V_BUS, +5V_SERVO, +5V_MCU, +3V3, GND)
    for rail in ("+5V_BUS", "+5V_SERVO", "+5V_MCU", "+3V3"):
        gfx = (
            '        (polyline (pts (xy -0.762 1.27) (xy 0 2.54) (xy 0.762 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
            '        (polyline (pts (xy 0 0) (xy 0 2.54)) (stroke (width 0.254) (type default)) (fill (type none)))'
        )
        sym_wrap(
            f"power:{rail}", "#PWR", gfx,
            [pin_s("power_in", 0, 0, 90, 0, rail, "1")],
            {"1": (0, 0)}, is_power=True, ref_pos=(0, -3.81), val_pos=(0, 3.81),
        )

    gnd_gfx = (
        '        (polyline (pts (xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) (xy 0 -1.27)) '
        '(stroke (width 0.254) (type default)) (fill (type none)))'
    )
    sym_wrap(
        "power:GND", "#PWR", gnd_gfx,
        [pin_s("power_in", 0, 0, 270, 0, "GND", "1")],
        {"1": (0, 0)}, is_power=True, ref_pos=(0, -6.35), val_pos=(0, -3.81),
    )

    # 2. Resistor (vertical: pin 1 top (0, 3.81), pin 2 bottom (0, -3.81))
    r_gfx = '        (rectangle (start -1.016 2.54) (end 1.016 -2.54) (stroke (width 0.254) (type default)) (fill (type background)))'
    sym_wrap(
        "GuildFeeder:R", "R", r_gfx,
        [pin_s("passive", 0, 3.81, 270, 1.27, "~", "1"), pin_s("passive", 0, -3.81, 90, 1.27, "~", "2")],
        {"1": (0, 3.81), "2": (0, -3.81)},
    )

    # 3. Ceramic Capacitor (vertical: pin 1 top (0, 3.81), pin 2 bottom (0, -3.81))
    c_gfx = (
        '        (polyline (pts (xy -2.032 0.762) (xy 2.032 0.762)) (stroke (width 0.381) (type default)) (fill (type none)))\n'
        '        (polyline (pts (xy -2.032 -0.762) (xy 2.032 -0.762)) (stroke (width 0.381) (type default)) (fill (type none)))'
    )
    sym_wrap(
        "GuildFeeder:C", "C", c_gfx,
        [pin_s("passive", 0, 3.81, 270, 3.048, "~", "1"), pin_s("passive", 0, -3.81, 90, 3.048, "~", "2")],
        {"1": (0, 3.81), "2": (0, -3.81)},
    )

    # 4. Polarized Electrolytic Capacitor
    cp_gfx = (
        '        (rectangle (start -2.286 1.016) (end 2.286 0.381) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        '        (rectangle (start -2.286 -0.381) (end 2.286 -1.016) (stroke (width 0.254) (type default)) (fill (type outline)))\n'
        '        (polyline (pts (xy -1.778 2.032) (xy -0.762 2.032)) (stroke (width 0.2032) (type default)) (fill (type none)))\n'
        '        (polyline (pts (xy -1.27 1.524) (xy -1.27 2.54)) (stroke (width 0.2032) (type default)) (fill (type none)))'
    )
    sym_wrap(
        "GuildFeeder:C_Polarized", "C", cp_gfx,
        [pin_s("passive", 0, 3.81, 270, 2.794, "+", "1"), pin_s("passive", 0, -3.81, 90, 2.794, "-", "2")],
        {"1": (0, 3.81), "2": (0, -3.81)},
    )

    # 5. Polyfuse (horizontal: pin 1 left (-5.08, 0), pin 2 right (5.08, 0))
    f_gfx = (
        '        (rectangle (start -2.54 1.016) (end 2.54 -1.016) (stroke (width 0.254) (type default)) (fill (type background)))\n'
        '        (polyline (pts (xy -2.032 -1.524) (xy -1.27 -1.524) (xy 1.27 1.524) (xy 2.032 1.524)) (stroke (width 0.254) (type default)) (fill (type none)))'
    )
    sym_wrap(
        "GuildFeeder:Polyfuse", "F", f_gfx,
        [pin_s("passive", -5.08, 0, 0, 2.54, "~", "1"), pin_s("passive", 5.08, 0, 180, 2.54, "~", "2")],
        {"1": (-5.08, 0), "2": (5.08, 0)}, ref_pos=(0, 2.54), val_pos=(0, -2.54),
    )

    # 6. TVS Diode (vertical: pin 1 K top (0, 3.81) to +5V, pin 2 A bottom (0, -3.81) to GND)
    tvs_gfx = (
        '        (polyline (pts (xy -1.27 -1.27) (xy 1.27 -1.27) (xy 0 1.27) (xy -1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        '        (polyline (pts (xy -1.27 1.27) (xy 1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        '        (polyline (pts (xy -1.27 1.27) (xy -1.778 0.762)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        '        (polyline (pts (xy 1.27 1.27) (xy 1.778 1.778)) (stroke (width 0.254) (type default)) (fill (type none)))'
    )
    sym_wrap(
        "GuildFeeder:TVS_Uni", "D", tvs_gfx,
        [pin_s("passive", 0, 3.81, 270, 2.54, "K", "1"), pin_s("passive", 0, -3.81, 90, 2.54, "A", "2")],
        {"1": (0, 3.81), "2": (0, -3.81)},
    )

    # 7. Signal Diode 1N4148 (vertical: pin 1 K top (0, 3.81), pin 2 A bottom (0, -3.81))
    d_gfx = (
        '        (polyline (pts (xy -1.27 -1.27) (xy 1.27 -1.27) (xy 0 1.27) (xy -1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        '        (polyline (pts (xy -1.27 1.27) (xy 1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))'
    )
    sym_wrap(
        "GuildFeeder:D_Signal", "D", d_gfx,
        [pin_s("passive", 0, 3.81, 270, 2.54, "K", "1"), pin_s("passive", 0, -3.81, 90, 2.54, "A", "2")],
        {"1": (0, 3.81), "2": (0, -3.81)},
    )

    # 8. LED (vertical: pin 1 A top (0, 3.81), pin 2 K bottom (0, -3.81))
    led_gfx = (
        '        (polyline (pts (xy -1.27 1.27) (xy 1.27 1.27) (xy 0 -1.27) (xy -1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        '        (polyline (pts (xy -1.27 -1.27) (xy 1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        '        (polyline (pts (xy 1.524 0.508) (xy 2.794 -0.762)) (stroke (width 0.2032) (type default)) (fill (type none)))\n'
        '        (polyline (pts (xy 1.524 -0.254) (xy 2.794 -1.524)) (stroke (width 0.2032) (type default)) (fill (type none)))'
    )
    sym_wrap(
        "GuildFeeder:LED", "D", led_gfx,
        [pin_s("passive", 0, 3.81, 270, 2.54, "A", "1"), pin_s("passive", 0, -3.81, 90, 2.54, "K", "2")],
        {"1": (0, 3.81), "2": (0, -3.81)},
    )

    # 9. Tactile Switch SW_Push (vertical: pin 1 top (0, 3.81), pin 2 bottom (0, -3.81))
    sw_gfx = (
        '        (circle (center 0 1.27) (radius 0.508) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        '        (circle (center 0 -1.27) (radius 0.508) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        '        (polyline (pts (xy 1.524 1.27) (xy 1.524 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        '        (polyline (pts (xy 1.524 0) (xy 2.54 0)) (stroke (width 0.254) (type default)) (fill (type none)))'
    )
    sym_wrap(
        "GuildFeeder:SW_Push", "SW", sw_gfx,
        [pin_s("passive", 0, 3.81, 270, 2.032, "1", "1"), pin_s("passive", 0, -3.81, 90, 2.032, "2", "2")],
        {"1": (0, 3.81), "2": (0, -3.81)},
    )

    # 10. NPN Transistor S8050 (1=B left (-5.08,0), 2=C top (0,5.08), 3=E bottom (0,-5.08))
    q_gfx = (
        '        (circle (center 0 0) (radius 2.794) (stroke (width 0.254) (type default)) (fill (type background)))\n'
        '        (polyline (pts (xy -1.27 1.524) (xy -1.27 -1.524)) (stroke (width 0.508) (type default)) (fill (type none)))\n'
        '        (polyline (pts (xy -1.27 0.762) (xy 0 2.54)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
        '        (polyline (pts (xy -1.27 -0.762) (xy 0 -2.54)) (stroke (width 0.254) (type default)) (fill (type none)))'
    )
    sym_wrap(
        "GuildFeeder:Q_NPN_BCE", "Q", q_gfx,
        [
            pin_s("input", -5.08, 0, 0, 3.81, "B", "1"),
            pin_s("passive", 0, 5.08, 270, 2.54, "C", "2"),
            pin_s("passive", 0, -5.08, 90, 2.54, "E", "3"),
        ],
        {"1": (-5.08, 0), "2": (0, 5.08), "3": (0, -5.08)}, ref_pos=(3.81, 1.27), val_pos=(3.81, -1.27),
    )

    # 11. Active Buzzer (vertical: 1=+ top (0, 5.08), 2=- bottom (0, -5.08))
    bz_gfx = (
        '        (circle (center 0 0) (radius 2.54) (stroke (width 0.254) (type default)) (fill (type background)))\n'
        '        (rectangle (start -1.27 1.27) (end 1.27 -1.27) (stroke (width 0.254) (type default)) (fill (type none)))'
    )
    sym_wrap(
        "GuildFeeder:Buzzer", "BZ", bz_gfx,
        [pin_s("passive", 0, 5.08, 270, 2.54, "+", "1"), pin_s("passive", 0, -5.08, 90, 2.54, "-", "2")],
        {"1": (0, 5.08), "2": (0, -5.08)}, ref_pos=(3.81, 1.27), val_pos=(3.81, -1.27),
    )

    # 12. USB-C Power Panel Receptacle (4 pins on right: VBUS, CC1, CC2, GND)
    usbc_gfx = '        (rectangle (start -5.08 7.62) (end 5.08 -7.62) (stroke (width 0.254) (type default)) (fill (type background)))'
    usbc_pins_def = [
        ("power_out", 10.16, 5.08, "VBUS", "1"),
        ("passive", 10.16, 2.54, "CC1", "2"),
        ("passive", 10.16, 0.0, "CC2", "3"),
        ("power_out", 10.16, -2.54, "GND", "4"),
        ("passive", 10.16, -5.08, "SHIELD", "5"),
    ]
    sym_wrap(
        "GuildFeeder:USB_C_Power_Panel", "J", usbc_gfx,
        [pin_s(et, x, y, 180, 5.08, nm, num) for et, x, y, nm, num in usbc_pins_def],
        {num: (x, y) for _, x, y, _, num in usbc_pins_def},
        ref_pos=(-5.08, 8.89), val_pos=(-5.08, -8.89),
    )

    # 13. Generic Connectors (pins exiting LEFT at x = -7.62)
    def make_conn(lib_id: str, pin_names: list[str]) -> None:
        n = len(pin_names)
        # Keep every pin on exact 2.54mm grid by using step 2.54 starting from y = 0 downward
        y_top = 2.54
        y_bot = -(n) * 2.54
        gfx = f'        (rectangle (start -2.54 {fmt(y_top)}) (end 5.08 {fmt(y_bot)}) (stroke (width 0.254) (type default)) (fill (type background)))'
        p_strs: list[str] = []
        p_map: dict[str, tuple[float, float]] = {}
        for i, nm in enumerate(pin_names):
            py = -i * 2.54
            num = str(i + 1)
            p_strs.append(pin_s("passive", -7.62, py, 0, 5.08, nm, num))
            p_map[num] = (-7.62, py)
        sym_wrap(lib_id, "J", gfx, p_strs, p_map, ref_pos=(-2.54, y_top + 1.27), val_pos=(-2.54, y_bot - 1.27))

    make_conn("GuildFeeder:Conn_SG90_3P", ["GND", "+5V", "PWM"])
    make_conn("GuildFeeder:Conn_IR_4P", ["+3V3", "GND", "DO", "AO"])
    make_conn("GuildFeeder:Conn_BTN_2P", ["BTN", "GND"])

    # 14. ESP32-WROOM-32D 30-Pin DevKit (15 pins left, 15 pins right, exact 2.54mm spacing)
    left_pins = [
        ("1", "EN", "input"),
        ("2", "GPIO36/VP", "input"),
        ("3", "GPIO39/VN", "input"),
        ("4", "GPIO34/IR_AO", "input"),
        ("5", "GPIO35/IR_DO", "input"),
        ("6", "GPIO32", "bidirectional"),
        ("7", "GPIO33", "bidirectional"),
        ("8", "GPIO25/LED_ST", "bidirectional"),
        ("9", "GPIO26/LED_AL", "bidirectional"),
        ("10", "GPIO27/BTN", "bidirectional"),
        ("11", "GPIO14", "bidirectional"),
        ("12", "GPIO12", "bidirectional"),
        ("13", "GPIO13", "bidirectional"),
        ("14", "GND", "power_in"),
        ("15", "VIN_5V", "power_in"),
    ]
    right_pins = [
        ("30", "GPIO23", "bidirectional"),
        ("29", "GPIO22", "bidirectional"),
        ("28", "GPIO1/TX0", "bidirectional"),
        ("27", "GPIO3/RX0", "bidirectional"),
        ("26", "GPIO21", "bidirectional"),
        ("25", "GPIO19/BUZZ", "bidirectional"),
        ("24", "GPIO18/SERVO", "bidirectional"),
        ("23", "GPIO5", "bidirectional"),
        ("22", "GPIO17", "bidirectional"),
        ("21", "GPIO16", "bidirectional"),
        ("20", "GPIO4", "bidirectional"),
        ("19", "GPIO2", "bidirectional"),
        ("18", "GPIO15", "bidirectional"),
        ("17", "GND", "power_in"),
        ("16", "3V3_OUT", "power_out"),
    ]
    esp_gfx = '        (rectangle (start -17.78 20.32) (end 17.78 -20.32) (stroke (width 0.3048) (type default)) (fill (type background)))'
    esp_pins: list[str] = []
    esp_map: dict[str, tuple[float, float]] = {}
    for idx, (num, nm, et) in enumerate(left_pins):
        py = round(17.78 - idx * 2.54, 2)
        esp_pins.append(pin_s(et, -22.86, py, 0, 5.08, nm, num))
        esp_map[num] = (-22.86, py)
    for idx, (num, nm, et) in enumerate(right_pins):
        py = round(17.78 - idx * 2.54, 2)
        esp_pins.append(pin_s(et, 22.86, py, 180, 5.08, nm, num))
        esp_map[num] = (22.86, py)

    sym_wrap(
        "GuildFeeder:ESP32_DevKit_30P", "U", esp_gfx, esp_pins, esp_map,
        ref_pos=(-17.78, 22.86), val_pos=(-17.78, -22.86),
    )

    return "  (lib_symbols\n" + "\n".join(blocks) + "\n  )", pin_map


# ---------------------------------------------------------------------------
# Schematic Builder
# ---------------------------------------------------------------------------

class SchematicBuilder:
    def __init__(self, pin_map: dict[str, dict[str, tuple[float, float]]]) -> None:
        self.pin_map = pin_map
        self.items: list[str] = []
        self.placed_pins: dict[str, dict[str, tuple[float, float]]] = {}
        self.pwr_idx = 0

    def add_box(self, x1: float, y1: float, x2: float, y2: float, title: str) -> None:
        self.items.append(
            f'  (rectangle (start {fmt(x1)} {fmt(y1)}) (end {fmt(x2)} {fmt(y2)})\n'
            f'    (stroke (width 0.254) (type dash) (color 20 107 110 1))\n'
            f'    (fill (type none))\n'
            f'    (uuid "{next_uuid("box")}")\n'
            f'  )'
        )
        self.items.append(
            f'  (text "{title}" (at {fmt(x1 + 2.54)} {fmt(y1 + 3.81)} 0)\n'
            f'    (effects (font (size 2.032 2.032) bold) (justify left top))\n'
            f'    (uuid "{next_uuid("hdr")}")\n'
            f'  )'
        )

    def add_note(self, x: float, y: float, text: str) -> None:
        safe = text.replace('"', "'")
        self.items.append(
            f'  (text "{safe}" (at {fmt(x)} {fmt(y)} 0)\n'
            f'    (effects (font (size 1.27 1.27)) (justify left top))\n'
            f'    (uuid "{next_uuid("note")}")\n'
            f'  )'
        )

    def place(self, lib_id: str, ref: str, val: str, x: float, y: float, rot: float = 0,
              footprint: str = "", lcsc: str = "", dnp: bool = False,
              ref_off: tuple[float, float] = (2.54, -2.54),
              val_off: tuple[float, float] = (2.54, 1.27)) -> dict[str, tuple[float, float]]:
        is_power = lib_id.startswith("power:")
        if is_power:
            self.pwr_idx += 1
            ref = f"#PWR{self.pwr_idx:03d}"
            val = lib_id.split(":", 1)[1]
            ref_hide = " hide"
            val_pos = (x, y - 3.81 if val != "GND" else y + 3.81)
            ref_pos = (x, y + 6.35)
        else:
            ref_hide = ""
            ref_pos = (x + ref_off[0], y + ref_off[1])
            val_pos = (x + val_off[0], y + val_off[1])

        pins_world: dict[str, tuple[float, float]] = {}
        pin_uuid_lines: list[str] = []
        for pnum, (px, py) in self.pin_map[lib_id].items():
            pins_world[pnum] = ki_pin_world(x, y, rot, px, py)
            pin_uuid_lines.append(f'    (pin "{pnum}" (uuid "{next_uuid(ref + "_p" + pnum)}"))')
        self.placed_pins[ref] = pins_world

        dnp_str = " (dnp yes)" if dnp else ""
        in_bom = "no" if is_power else "yes"
        on_board = "no" if is_power else "yes"
        lcsc_prop = (
            f'\n    (property "LCSC" "{lcsc}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide))'
            if lcsc else ""
        )
        self.items.append(
            f'  (symbol (lib_id "{lib_id}") (at {fmt(x)} {fmt(y)} {fmt(rot)}) (unit 1)\n'
            f'    (exclude_from_sim no) (in_bom {in_bom}) (on_board {on_board}){dnp_str}\n'
            f'    (uuid "{next_uuid(ref)}")\n'
            f'    (property "Reference" "{ref}" (at {fmt(ref_pos[0])} {fmt(ref_pos[1])} 0) (effects (font (size 1.27 1.27)){ref_hide}))\n'
            f'    (property "Value" "{val}" (at {fmt(val_pos[0])} {fmt(val_pos[1])} 0) (effects (font (size 1.27 1.27))))\n'
            f'    (property "Footprint" "{footprint}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'    (property "Datasheet" "~" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide)){lcsc_prop}\n'
            + "\n".join(pin_uuid_lines) + "\n"
            f'    (instances (project "guild_feeder" (path "/{next_uuid("inst")}" (reference "{ref}") (unit 1))))\n'
            f'  )'
        )
        return pins_world

    def wire(self, p1: tuple[float, float], p2: tuple[float, float]) -> None:
        if abs(p1[0] - p2[0]) < 1e-4 and abs(p1[1] - p2[1]) < 1e-4:
            return
        self.items.append(
            f'  (wire (pts (xy {fmt(p1[0])} {fmt(p1[1])}) (xy {fmt(p2[0])} {fmt(p2[1])}))\n'
            f'    (stroke (width 0) (type default))\n'
            f'    (uuid "{next_uuid("w")}")\n'
            f'  )'
        )

    def junction(self, pt: tuple[float, float]) -> None:
        self.items.append(
            f'  (junction (at {fmt(pt[0])} {fmt(pt[1])}) (diameter 0) (color 0 0 0 0)\n'
            f'    (uuid "{next_uuid("j")}")\n'
            f'  )'
        )

    def glabel(self, name: str, pt: tuple[float, float], shape: str = "bidirectional", angle: int = 0) -> None:
        justify = "left" if angle == 0 else "right"
        self.items.append(
            f'  (global_label "{name}" (shape {shape}) (at {fmt(pt[0])} {fmt(pt[1])} {angle})\n'
            f'    (effects (font (size 1.27 1.27)) (justify {justify}))\n'
            f'    (uuid "{next_uuid("gl_" + name)}")\n'
            f'  )'
        )

    def label(self, name: str, pt: tuple[float, float], angle: int = 0) -> None:
        self.items.append(
            f'  (label "{name}" (at {fmt(pt[0])} {fmt(pt[1])} {angle})\n'
            f'    (effects (font (size 1.27 1.27)) (justify left bottom))\n'
            f'    (uuid "{next_uuid("lb_" + name)}")\n'
            f'  )'
        )

    def nc(self, pt: tuple[float, float]) -> None:
        self.items.append(
            f'  (no_connect (at {fmt(pt[0])} {fmt(pt[1])}) (uuid "{next_uuid("nc")}"))'
        )

    def pwr(self, rail: str, pt: tuple[float, float]) -> None:
        self.place(f"power:{rail}", "", rail, pt[0], pt[1], 0)


def generate(out_path: Path) -> None:
    lib_sexpr, pin_map = build_lib_symbols()
    b = SchematicBuilder(pin_map)

    # =========================================================================
    # BLOCK 1: USB-C 5V/2A POWER INPUT, PROTECTION & STAR RAIL BRANCHING
    # =========================================================================
    b.add_box(20.32, 22.86, 144.78, 134.62, "1. USB-C 5V/2A Power Input & Star Rail Distribution")

    j1 = b.place("GuildFeeder:USB_C_Power_Panel", "J1", "USB-C_Power_Panel",
                 35.56, 58.42, 0, footprint="Connector_USB:USB_C_PanelMount_14x8",
                 lcsc="TYPE-C-6P-PANEL", ref_off=(-5.08, -10.16), val_off=(-5.08, 10.16))
    # J1 pins: 1=VBUS(45.72,53.34), 2=CC1(45.72,55.88), 3=CC2(45.72,58.42), 4=GND(45.72,60.96), 5=SHIELD(45.72,63.50)

    # VBUS -> F1 (2A PTC) -> +5V_BUS bus bar at y=53.34
    f1 = b.place("GuildFeeder:Polyfuse", "F1", "2A_PTC", 66.04, 53.34, 0,
                 footprint="Fuse:Fuse_1812_4532Metric", lcsc="C369168",
                 ref_off=(-2.54, -3.81), val_off=(-2.54, 3.81))
    b.wire(j1["1"], f1["1"])
    b.label("VBUS_RAW", (50.80, 53.34))

    # Main +5V_BUS horizontal rail: (71.12, 53.34) -> (129.54, 53.34)
    b.wire(f1["2"], (86.36, 53.34))
    b.wire((86.36, 53.34), (104.14, 53.34))
    b.wire((104.14, 53.34), (116.84, 53.34))
    b.wire((116.84, 53.34), (129.54, 53.34))
    b.pwr("+5V_BUS", (86.36, 45.72))
    b.wire((86.36, 45.72), (86.36, 53.34))
    b.junction((86.36, 53.34))

    # D1 SMBJ5.0A TVS across +5V_BUS and GND
    d1 = b.place("GuildFeeder:TVS_Uni", "D1", "SMBJ5.0A", 86.36, 66.04, 0,
                 footprint="Diode_SMD:D_SMB", lcsc="C113517",
                 ref_off=(2.54, -1.27), val_off=(2.54, 1.27))
    b.wire((86.36, 53.34), d1["1"])
    b.wire(d1["2"], (86.36, 76.20))
    b.pwr("GND", (86.36, 76.20))

    # Star branch 1: +5V_SERVO (dedicated rail label connected to +5V_BUS at star point)
    b.wire((104.14, 53.34), (104.14, 45.72))
    b.junction((104.14, 53.34))
    b.pwr("+5V_SERVO", (104.14, 45.72))

    # Star branch 2: +5V_MCU with C3 (100uF) and C4 (100nF)
    b.wire((116.84, 53.34), (116.84, 45.72))
    b.junction((116.84, 53.34))
    b.pwr("+5V_MCU", (116.84, 45.72))

    c3 = b.place("GuildFeeder:C_Polarized", "C3", "100uF_16V", 116.84, 66.04, 0,
                 footprint="Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", lcsc="C134740",
                 ref_off=(2.54, -1.27), val_off=(2.54, 1.27))
    b.wire((116.84, 53.34), c3["1"])
    b.wire(c3["2"], (116.84, 76.20))
    b.pwr("GND", (116.84, 76.20))

    c4 = b.place("GuildFeeder:C", "C4", "100nF", 129.54, 66.04, 0,
                 footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C49678",
                 ref_off=(2.54, -1.27), val_off=(2.54, 1.27))
    b.wire((129.54, 53.34), c4["1"])
    b.wire(c4["2"], (129.54, 76.20))
    b.pwr("GND", (129.54, 76.20))

    # USB-C CC1 & CC2 5.1k pulldowns (R1, R2) + GND/SHIELD
    r1 = b.place("GuildFeeder:R", "R1", "5.1k", 60.96, 86.36, 0,
                 footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C27834",
                 ref_off=(2.54, -1.27), val_off=(2.54, 1.27))
    r2 = b.place("GuildFeeder:R", "R2", "5.1k", 73.66, 86.36, 0,
                 footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C27834",
                 ref_off=(2.54, -1.27), val_off=(2.54, 1.27))
    b.wire(j1["2"], (60.96, 55.88))
    b.wire((60.96, 55.88), r1["1"])
    b.wire(r1["2"], (60.96, 96.52))
    b.pwr("GND", (60.96, 96.52))

    b.wire(j1["3"], (73.66, 58.42))
    b.wire((73.66, 58.42), r2["1"])
    b.wire(r2["2"], (73.66, 96.52))
    b.pwr("GND", (73.66, 96.52))

    # J1 GND & SHIELD -> GND
    b.wire(j1["4"], (50.80, 60.96))
    b.wire((50.80, 60.96), (50.80, 63.50))
    b.wire(j1["5"], (50.80, 63.50))
    b.junction((50.80, 63.50))
    b.wire((50.80, 63.50), (50.80, 76.20))
    b.pwr("GND", (50.80, 76.20))

    b.add_note(25.40, 109.22,
               "Power Note: Use regulated 5V >= 2A USB-C PSU.\\n"
               "R1/R2 (5.1k) enable 5V from USB-C PD bricks.\\n"
               "+5V_SERVO & +5V_MCU star-branch after F1 (2A PTC).")

    # =========================================================================
    # BLOCK 2: ESP32-WROOM-32D 30-PIN DEVKIT (CENTER)
    # =========================================================================
    b.add_box(154.94, 22.86, 264.16, 177.80, "2. ESP32-WROOM-32D Controller (52x29mm Rail)")

    u1 = b.place("GuildFeeder:ESP32_DevKit_30P", "U1", "ESP32-WROOM-32D-30P",
                 208.28, 99.06, 0, footprint="Module:ESP32_DevKit_30P_Narrow",
                 lcsc="C701342 / DevKit-30P", ref_off=(-17.78, -24.13), val_off=(-17.78, 22.86))

    # Left side active nets
    # Pin 4 = GPIO34/IR_AO
    b.wire(u1["4"], (175.26, u1["4"][1]))
    b.glabel("IR_AO", (175.26, u1["4"][1]), "input", 180)
    # Pin 5 = GPIO35/IR_DO
    b.wire(u1["5"], (175.26, u1["5"][1]))
    b.glabel("IR_DO", (175.26, u1["5"][1]), "input", 180)
    # Pin 8 = GPIO25/LED_ST
    b.wire(u1["8"], (175.26, u1["8"][1]))
    b.glabel("LED_STATUS", (175.26, u1["8"][1]), "output", 180)
    # Pin 9 = GPIO26/LED_AL
    b.wire(u1["9"], (175.26, u1["9"][1]))
    b.glabel("LED_ALERT", (175.26, u1["9"][1]), "output", 180)
    # Pin 10 = GPIO27/BTN
    b.wire(u1["10"], (175.26, u1["10"][1]))
    b.glabel("BTN_FEED", (175.26, u1["10"][1]), "input", 180)
    # Pin 14 = GND
    b.wire(u1["14"], (177.80, u1["14"][1]))
    b.wire((177.80, u1["14"][1]), (177.80, 129.54))
    b.pwr("GND", (177.80, 129.54))
    # Pin 15 = VIN_5V
    b.wire(u1["15"], (167.64, u1["15"][1]))
    b.wire((167.64, u1["15"][1]), (167.64, 114.30))
    b.pwr("+5V_MCU", (167.64, 114.30))

    # Right side active nets
    # Pin 25 = GPIO19/BUZZ
    b.wire(u1["25"], (241.30, u1["25"][1]))
    b.glabel("BUZZER_CTRL", (241.30, u1["25"][1]), "output", 0)
    # Pin 24 = GPIO18/SERVO
    b.wire(u1["24"], (241.30, u1["24"][1]))
    b.glabel("SERVO_PWM", (241.30, u1["24"][1]), "output", 0)
    # Pin 17 = GND
    b.wire(u1["17"], (238.76, u1["17"][1]))
    b.wire((238.76, u1["17"][1]), (238.76, 129.54))
    b.pwr("GND", (238.76, 129.54))
    # Pin 16 = 3V3_OUT (regulated 3.3V from ESP32 onboard AMS1117-3.3)
    b.wire(u1["16"], (248.92, u1["16"][1]))
    b.wire((248.92, u1["16"][1]), (248.92, 114.30))
    b.pwr("+3V3", (248.92, 114.30))

    # Explicit No-Connect markers on all unused ESP32 pins (ERC clean)
    used_u1 = {"4", "5", "8", "9", "10", "14", "15", "16", "17", "24", "25"}
    for pnum, pt in u1.items():
        if pnum not in used_u1:
            b.nc(pt)

    b.add_note(160.02, 144.78,
               "Strapping pins (GPIO0/2/5/12/15) left unused.\\n"
               "IR_AO uses ADC1_CH6 (GPIO34): Wi-Fi safe.\\n"
               "IR_DO uses GPIO35 with external 10k pull-up R5.")

    # =========================================================================
    # BLOCK 3: SG90 SERVO GATE INTERFACE (TOP-RIGHT)
    # =========================================================================
    b.add_box(274.32, 22.86, 398.78, 106.68, "3. SG90 Servo Gate Interface (5V Isolated Branch)")

    j2 = b.place("GuildFeeder:Conn_SG90_3P", "J2", "Conn_SG90_3P",
                 378.46, 58.42, 0, footprint="Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical",
                 lcsc="C158012", ref_off=(-2.54, -5.08), val_off=(-2.54, 10.16))
    # J2 pins: 1=GND(370.84,58.42), 2=+5V(370.84,60.96), 3=PWM(370.84,63.50)

    # Pin 1 = GND
    b.wire(j2["1"], (365.76, 58.42))
    b.wire((365.76, 58.42), (365.76, 83.82))
    b.pwr("GND", (365.76, 83.82))

    # Pin 2 = +5V_SERVO rail with C1 (470uF) and C2 (100nF)
    b.wire(j2["2"], (347.98, 60.96))
    b.wire((347.98, 60.96), (332.74, 60.96))
    b.wire((332.74, 60.96), (332.74, 48.26))
    b.pwr("+5V_SERVO", (332.74, 48.26))
    b.junction((332.74, 60.96))
    b.junction((347.98, 60.96))

    c1 = b.place("GuildFeeder:C_Polarized", "C1", "470uF_16V", 332.74, 73.66, 0,
                 footprint="Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", lcsc="C72496",
                 ref_off=(2.54, -1.27), val_off=(2.54, 1.27))
    b.wire((332.74, 60.96), c1["1"])
    b.wire(c1["2"], (332.74, 83.82))
    b.pwr("GND", (332.74, 83.82))

    c2 = b.place("GuildFeeder:C", "C2", "100nF", 347.98, 73.66, 0,
                 footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C49678",
                 ref_off=(2.54, -1.27), val_off=(2.54, 1.27))
    b.wire((347.98, 60.96), c2["1"])
    b.wire(c2["2"], (347.98, 83.82))
    b.pwr("GND", (347.98, 83.82))

    # Pin 3 = SERVO_SIG <- R3 (330R horizontal rot=90) <- SERVO_PWM; plus R4 (10k) pulldown
    r3 = b.place("GuildFeeder:R", "R3", "330", 304.80, 63.50, 90,
                 footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17630",
                 ref_off=(-2.54, -3.81), val_off=(-2.54, 3.81))
    # R3 rot=90: pin 1 left (300.99, 63.50), pin 2 right (308.61, 63.50)
    b.glabel("SERVO_PWM", (289.56, 63.50), "input", 180)
    b.wire((289.56, 63.50), r3["1"])
    b.wire(r3["2"], (317.50, 63.50))
    b.wire((317.50, 63.50), (317.50, 91.44))
    b.wire((317.50, 91.44), (363.22, 91.44))
    b.wire((363.22, 91.44), (363.22, 63.50))
    b.wire((363.22, 63.50), j2["3"])
    b.label("SERVO_SIG", (363.22, 63.50))
    b.junction((317.50, 63.50))

    r4 = b.place("GuildFeeder:R", "R4", "10k", 317.50, 73.66, 0,
                 footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17414",
                 ref_off=(2.54, -1.27), val_off=(2.54, 1.27))
    b.wire((317.50, 63.50), r4["1"])
    b.wire(r4["2"], (317.50, 83.82))
    b.pwr("GND", (317.50, 83.82))

    b.add_note(279.40, 96.52,
               "SG90 50Hz PWM (0 deg=500us closed, 80 deg=1388us open). C1 absorbs stall surge.")

    # =========================================================================
    # BLOCK 4: LOW-FOOD IR SENSOR INTERFACE (MIDDLE-RIGHT, 3.3V DOMAIN)
    # =========================================================================
    b.add_box(274.32, 114.30, 398.78, 193.04, "4. Low-Food IR Sensor (3.3V Safe, DO + ADC1 AO)")

    j3 = b.place("GuildFeeder:Conn_IR_4P", "J3", "Conn_IR_4P",
                 378.46, 144.78, 0, footprint="Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical",
                 lcsc="C158013", ref_off=(-2.54, -5.08), val_off=(-2.54, 12.70))
    # J3 pins: 1=+3V3(370.84,144.78), 2=GND(370.84,147.32), 3=DO(370.84,149.86), 4=AO(370.84,152.40)

    # +3V3 power + C5 decoupling
    b.wire(j3["1"], (355.60, 144.78))
    b.wire((355.60, 144.78), (355.60, 134.62))
    b.pwr("+3V3", (355.60, 134.62))
    b.junction((355.60, 144.78))

    c5 = b.place("GuildFeeder:C", "C5", "100nF", 347.98, 137.16, 0,
                 footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C49678",
                 ref_off=(-6.35, -1.27), val_off=(-6.35, 1.27))
    b.wire((355.60, 134.62), (347.98, 134.62))
    b.junction((355.60, 134.62))
    b.wire((347.98, 134.62), c5["1"])
    b.wire(c5["2"], (347.98, 144.78))
    b.pwr("GND", (347.98, 144.78))

    # J3 Pin 2 = GND
    b.wire(j3["2"], (363.22, 147.32))
    b.wire((363.22, 147.32), (363.22, 165.10))
    b.pwr("GND", (363.22, 165.10))

    # J3 Pin 3 = IR_DO with external R5 (10k) pull-up to +3V3
    b.wire(j3["3"], (320.04, 149.86))
    b.wire((320.04, 149.86), (292.10, 149.86))
    b.glabel("IR_DO", (292.10, 149.86), "output", 180)
    b.junction((320.04, 149.86))

    r5 = b.place("GuildFeeder:R", "R5", "10k", 320.04, 139.70, 0,
                 footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17414",
                 ref_off=(2.54, -1.27), val_off=(2.54, 1.27))
    b.wire(r5["2"], (320.04, 149.86))
    b.wire(r5["1"], (320.04, 132.08))
    b.pwr("+3V3", (320.04, 132.08))

    # J3 Pin 4 = IR_AO_RAW -> R6 (1k) -> IR_AO + C6 (100nF) low-pass filter
    b.wire(j3["4"], (340.36, 152.40))
    b.wire((340.36, 152.40), (340.36, 162.56))
    r6 = b.place("GuildFeeder:R", "R6", "1k", 325.12, 162.56, 90,
                 footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17513",
                 ref_off=(-2.54, -3.81), val_off=(-2.54, 3.81))
    b.wire((340.36, 162.56), r6["2"])
    b.label("IR_AO_RAW", (332.74, 162.56))
    b.wire(r6["1"], (309.88, 162.56))
    b.wire((309.88, 162.56), (292.10, 162.56))
    b.glabel("IR_AO", (292.10, 162.56), "output", 180)
    b.junction((309.88, 162.56))

    c6 = b.place("GuildFeeder:C", "C6", "100nF", 309.88, 172.72, 0,
                 footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C49678",
                 ref_off=(2.54, -1.27), val_off=(2.54, 1.27))
    b.wire((309.88, 162.56), c6["1"])
    b.wire(c6["2"], (309.88, 182.88))
    b.pwr("GND", (309.88, 182.88))

    # =========================================================================
    # BLOCK 5: MANUAL FEED BUTTON & STATUS/ALERT LEDS (BOTTOM-LEFT)
    # =========================================================================
    b.add_box(20.32, 144.78, 144.78, 256.54, "5. Manual Feed Button (SW1/J4) & Status/Alert LEDs")

    # Button circuit on BTN_FEED line at y = 172.72
    b.glabel("BTN_FEED", (30.48, 172.72), "output", 180)
    b.wire((30.48, 172.72), (48.26, 172.72))
    b.wire((48.26, 172.72), (66.04, 172.72))
    b.wire((66.04, 172.72), (83.82, 172.72))
    b.wire((83.82, 172.72), (109.22, 172.72))
    b.junction((48.26, 172.72))
    b.junction((66.04, 172.72))
    b.junction((83.82, 172.72))

    # R7 10k pull-up to +3V3
    r7 = b.place("GuildFeeder:R", "R7", "10k", 48.26, 162.56, 0,
                 footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17414",
                 ref_off=(2.54, -1.27), val_off=(2.54, 1.27))
    b.wire(r7["2"], (48.26, 172.72))
    b.wire(r7["1"], (48.26, 154.94))
    b.pwr("+3V3", (48.26, 154.94))

    # C7 100nF hardware debounce cap
    c7 = b.place("GuildFeeder:C", "C7", "100nF", 66.04, 182.88, 0,
                 footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C49678",
                 ref_off=(2.54, -1.27), val_off=(2.54, 1.27))
    b.wire((66.04, 172.72), c7["1"])
    b.wire(c7["2"], (66.04, 193.04))
    b.pwr("GND", (66.04, 193.04))

    # SW1 onboard tactile switch
    sw1 = b.place("GuildFeeder:SW_Push", "SW1", "Tact_6x6", 83.82, 182.88, 0,
                  footprint="Button_Switch_THT:SW_PUSH_6mm", lcsc="C318884",
                  ref_off=(3.81, -1.27), val_off=(3.81, 1.27))
    b.wire((83.82, 172.72), sw1["1"])
    b.wire(sw1["2"], (83.82, 193.04))
    b.pwr("GND", (83.82, 193.04))

    # J4 optional external panel button header (parallel to SW1)
    j4 = b.place("GuildFeeder:Conn_BTN_2P", "J4", "Conn_BTN_2P",
                 116.84, 172.72, 0, footprint="Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
                 lcsc="C158011", ref_off=(-2.54, -5.08), val_off=(-2.54, 7.62))
    b.wire((109.22, 172.72), j4["1"])
    b.wire(j4["2"], (104.14, 175.26))
    b.wire((104.14, 175.26), (104.14, 193.04))
    b.pwr("GND", (104.14, 193.04))

    # Status LED (D2) driven by LED_STATUS via R8 (330R)
    b.glabel("LED_STATUS", (35.56, 213.36), "input", 180)
    r8 = b.place("GuildFeeder:R", "R8", "330", 53.34, 213.36, 90,
                 footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17630",
                 ref_off=(-2.54, -3.81), val_off=(-2.54, 3.81))
    b.wire((35.56, 213.36), r8["1"])
    d2 = b.place("GuildFeeder:LED", "D2", "LED_Teal", 71.12, 223.52, 0,
                 footprint="LED_SMD:LED_0805_2012Metric", lcsc="C2297",
                 ref_off=(3.81, -1.27), val_off=(3.81, 1.27))
    b.wire(r8["2"], (71.12, 213.36))
    b.wire((71.12, 213.36), d2["1"])
    b.wire(d2["2"], (71.12, 236.22))
    b.pwr("GND", (71.12, 236.22))

    # Alert LED (D3) driven by LED_ALERT via R9 (330R)
    b.glabel("LED_ALERT", (91.44, 213.36), "input", 180)
    r9 = b.place("GuildFeeder:R", "R9", "330", 109.22, 213.36, 90,
                 footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17630",
                 ref_off=(-2.54, -3.81), val_off=(-2.54, 3.81))
    b.wire((91.44, 213.36), r9["1"])
    d3 = b.place("GuildFeeder:LED", "D3", "LED_Amber", 127.00, 223.52, 0,
                 footprint="LED_SMD:LED_0805_2012Metric", lcsc="C2296",
                 ref_off=(3.81, -1.27), val_off=(3.81, 1.27))
    b.wire(r9["2"], (127.00, 213.36))
    b.wire((127.00, 213.36), d3["1"])
    b.wire(d3["2"], (127.00, 236.22))
    b.pwr("GND", (127.00, 236.22))

    # =========================================================================
    # BLOCK 6: OPTIONAL 5V ACTIVE BUZZER STAGE (BOTTOM-RIGHT, DNP/OPTIONAL)
    # =========================================================================
    b.add_box(274.32, 200.66, 398.78, 264.16, "6. Optional 5V Active Buzzer Stage (DNP if Silent)")

    b.glabel("BUZZER_CTRL", (289.56, 238.76), "input", 180)
    r10 = b.place("GuildFeeder:R", "R10", "1k", 307.34, 238.76, 90,
                  footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17513", dnp=True,
                  ref_off=(-2.54, -3.81), val_off=(-2.54, 3.81))
    b.wire((289.56, 238.76), r10["1"])

    q1 = b.place("GuildFeeder:Q_NPN_BCE", "Q1", "S8050", 332.74, 238.76, 0,
                 footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C2146", dnp=True,
                 ref_off=(3.81, -1.27), val_off=(3.81, 1.27))
    b.wire(r10["2"], (320.04, 238.76))
    b.wire((320.04, 238.76), q1["1"])
    b.junction((320.04, 238.76))

    r11 = b.place("GuildFeeder:R", "R11", "10k", 320.04, 248.92, 0,
                  footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17414", dnp=True,
                  ref_off=(-7.62, -1.27), val_off=(-7.62, 1.27))
    b.wire((320.04, 238.76), r11["1"])
    b.wire(r11["2"], (320.04, 256.54))
    b.pwr("GND", (320.04, 256.54))

    # Emitter -> GND
    b.wire(q1["3"], (332.74, 256.54))
    b.pwr("GND", (332.74, 256.54))

    # Collector -> BZ1 (-) & D4 (A); +5V_BUS -> BZ1 (+) & D4 (K)
    bz1 = b.place("GuildFeeder:Buzzer", "BZ1", "Buzzer_5V_Active", 332.74, 220.98, 0,
                  footprint="Buzzer_Beeper:Buzzer_12x9.5RM7.6", lcsc="C95299", dnp=True,
                  ref_off=(-12.70, -1.27), val_off=(-12.70, 1.27))
    d4 = b.place("GuildFeeder:D_Signal", "D4", "1N4148W", 353.06, 220.98, 0,
                 footprint="Diode_SMD:D_SOD-123", lcsc="C81598", dnp=True,
                 ref_off=(2.54, -1.27), val_off=(2.54, 1.27))

    b.wire(q1["2"], bz1["2"])
    b.wire((332.74, 228.60), (353.06, 228.60))
    b.junction((332.74, 228.60))
    b.wire((353.06, 228.60), d4["2"])

    b.wire(bz1["1"], (332.74, 213.36))
    b.wire((332.74, 213.36), (353.06, 213.36))
    b.junction((332.74, 213.36))
    b.wire((353.06, 213.36), d4["1"])
    b.pwr("+5V_BUS", (332.74, 213.36))

    # =========================================================================
    # Assemble KiCad 8 .kicad_sch document
    # =========================================================================
    root_uuid = next_uuid("root_sheet")
    sch = f'''(kicad_sch
  (version 20231120)
  (generator "guild_feeder_gen")
  (generator_version "8.0")
  (uuid "{root_uuid}")
  (paper "A3")
  (title_block
    (title "GuildFeeder #26 - ESP32 Automatic Pet Feeder Controller")
    (date "2026-12-31")
    (rev "1.0")
    (company "Maker Guild Project #26 (MIT License)")
    (comment 1 "Matched to 500mL PETG Enclosure (20261231-bc1aaf00)")
    (comment 2 "ESP32-WROOM-32D 30P + SG90 (5V Isolated) + TCRT5000 IR (3.3V)")
    (comment 3 "Firmware: ESP-IDF 5.x C | Web Control Panel + SoftAP + NTP")
  )
{lib_sexpr}
{chr(10).join(b.items)}
  (sheet_instances
    (path "/"
      (page "1")
    )
  )
)
'''
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(sch, encoding="utf-8")
    print(f"Generated KiCad 8 schematic: {out_path} ({len(sch)} bytes)")


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parents[2]
    generate(repo_root / "hardware" / "kicad" / "guild_feeder.kicad_sch")
