#!/usr/bin/env python3
"""Deterministic KiCad 8 schematic generator for Maker Guild #27 Smart Doorbell.

Generates:
  - hardware/kicad/guild-doorbell.kicad_sch  (self-contained KiCad 8 S-expression schematic)
  - hardware/kicad/guild-doorbell.kicad_pro  (KiCad 8 project metadata)
  - hardware/kicad/sym-lib-table
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KICAD_DIR = ROOT / "kicad"

# Deterministic UUID namespace for reproducible commits
NS = uuid.UUID("72a1c4b0-4e92-48a1-9b30-270020261231")


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(NS, key))


@dataclass(frozen=True)
class PinDef:
    number: str
    name: str
    side: str   # "L" or "R"
    offset_y: float  # relative to symbol center (KiCad Y-up inside lib_symbol)
    etype: str = "bidirectional"


@dataclass
class BoxSymbol:
    lib_id: str
    ref_prefix: str
    half_w: float
    half_h: float
    pins: list[PinDef]
    pin_len: float = 2.54


def fmt(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".") or "0"


def make_box_lib_symbol(sym: BoxSymbol) -> str:
    w, h, plen = sym.half_w, sym.half_h, sym.pin_len
    lines = [
        f'    (symbol "{sym.lib_id}" (in_bom yes) (on_board yes)',
        f'      (property "Reference" "{sym.ref_prefix}" (at 0 {fmt(h + 2.54)} 0) (effects (font (size 1.27 1.27))))',
        f'      (property "Value" "{sym.lib_id.split(":")[-1]}" (at 0 {fmt(-h - 2.54)} 0) (effects (font (size 1.27 1.27))))',
        '      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        '      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        f'      (symbol "{sym.lib_id.split(":")[-1]}_0_1"',
        f'        (rectangle (start {fmt(-w)} {fmt(h)}) (end {fmt(w)} {fmt(-h)}) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        f'      (symbol "{sym.lib_id.split(":")[-1]}_1_1"',
    ]
    for p in sym.pins:
        if p.side == "L":
            px, angle = -w - plen, 0
        else:
            px, angle = w + plen, 180
        lines.append(
            f'        (pin {p.etype} line (at {fmt(px)} {fmt(p.offset_y)} {angle}) (length {fmt(plen)}) '
            f'(name "{p.name}" (effects (font (size 1.016 1.016)))) '
            f'(number "{p.number}" (effects (font (size 1.016 1.016)))))'
        )
    lines.append("      )")
    lines.append("    )")
    return "\n".join(lines)


def make_power_lib_symbol(name: str, is_gnd: bool = False) -> str:
    short = name.split(":")[-1]
    if is_gnd:
        body = (
            f'      (symbol "{short}_0_1"\n'
            '        (polyline (pts (xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) (xy 0 -1.27)) '
            '(stroke (width 0.254) (type default)) (fill (type none)))\n'
            "      )"
        )
        pin = f'        (pin power_in line (at 0 0 270) (length 0) (name "{short}" (effects (font (size 1.27 1.27)) hide)) (number "1" (effects (font (size 1.27 1.27)) hide)))'
    else:
        body = (
            f'      (symbol "{short}_0_1"\n'
            '        (polyline (pts (xy -0.762 1.27) (xy 0 2.54) (xy 0.762 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
            '        (polyline (pts (xy 0 0) (xy 0 2.54)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
            "      )"
        )
        pin = f'        (pin power_in line (at 0 0 90) (length 0) (name "{short}" (effects (font (size 1.27 1.27)) hide)) (number "1" (effects (font (size 1.27 1.27)) hide)))'
    return "\n".join([
        f'    (symbol "{name}" (power) (pin_numbers hide) (pin_names (offset 0) hide) (in_bom yes) (on_board yes)',
        '      (property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.27 1.27)) hide))',
        f'      (property "Value" "{short}" (at 0 {fmt(-3.81 if is_gnd else 3.556)} 0) (effects (font (size 1.27 1.27))))',
        '      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        '      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        body,
        f'      (symbol "{short}_1_1"',
        pin,
        "      )",
        "    )",
    ])


def build_symbols() -> dict[str, BoxSymbol]:
    return {
        "Guild:ESP32_CAM_AIThinker": BoxSymbol(
            "Guild:ESP32_CAM_AIThinker", "U", 15.24, 17.78, [
                PinDef("1", "5V", "L", 12.70, "power_in"),
                PinDef("2", "GND", "L", 10.16, "power_in"),
                PinDef("3", "IO12_BCLK", "L", 5.08),
                PinDef("4", "IO13_WS", "L", 2.54),
                PinDef("5", "IO15_SDCMD", "L", -2.54),
                PinDef("6", "IO14_SDCLK", "L", -5.08),
                PinDef("7", "IO2_SDD0", "L", -7.62),
                PinDef("8", "IO4_FLASH", "L", -10.16),
                PinDef("9", "3V3_OUT", "R", 12.70, "power_out"),
                PinDef("10", "IO16_PSRAM", "R", 10.16, "no_connect"),
                PinDef("11", "IO0_XCLK", "R", 7.62, "no_connect"),
                PinDef("12", "U0R_IO3_DIN", "R", 2.54),
                PinDef("13", "U0T_IO1_DOUT", "R", 0.00),
                PinDef("14", "IO26_SIOD", "R", -5.08),
                PinDef("15", "IO27_SIOC", "R", -7.62),
                PinDef("16", "GND2", "R", -12.70, "power_in"),
            ],
        ),
        "Guild:AW9523B": BoxSymbol(
            "Guild:AW9523B", "U", 12.70, 17.78, [
                PinDef("1", "VCC", "L", 12.70, "power_in"),
                PinDef("2", "SDA", "L", 7.62),
                PinDef("3", "SCL", "L", 5.08),
                PinDef("4", "RSTN", "L", 2.54, "input"),
                PinDef("5", "AD0", "L", -2.54, "input"),
                PinDef("6", "AD1", "L", -5.08, "input"),
                PinDef("7", "P1_0_BTN", "L", -7.62, "input"),
                PinDef("8", "P1_1_PIR", "L", -10.16, "input"),
                PinDef("9", "P1_2_AMPSD", "L", -12.70, "output"),
                PinDef("10", "GND", "L", -15.24, "power_in"),
                PinDef("11", "P0_0_LED1", "R", 12.70, "output"),
                PinDef("12", "P0_1_LED2", "R", 10.16, "output"),
                PinDef("13", "P0_2_LED3", "R", 7.62, "output"),
                PinDef("14", "P0_3_LED4", "R", 5.08, "output"),
                PinDef("15", "P0_4_LED5", "R", 2.54, "output"),
                PinDef("16", "P0_5_LED6", "R", 0.00, "output"),
                PinDef("17", "P0_6_LED7", "R", -2.54, "output"),
                PinDef("18", "P0_7_LED8", "R", -5.08, "output"),
            ],
        ),
        "Guild:MAX98357A": BoxSymbol(
            "Guild:MAX98357A", "U", 10.16, 10.16, [
                PinDef("1", "VDD", "L", 7.62, "power_in"),
                PinDef("2", "BCLK", "L", 2.54, "input"),
                PinDef("3", "LRCLK", "L", 0.00, "input"),
                PinDef("4", "DIN", "L", -2.54, "input"),
                PinDef("5", "SD_MODE", "L", -5.08, "input"),
                PinDef("6", "GND", "L", -7.62, "power_in"),
                PinDef("7", "GAIN", "R", 5.08, "input"),
                PinDef("8", "OUTP", "R", 0.00, "output"),
                PinDef("9", "OUTN", "R", -2.54, "output"),
            ],
        ),
        "Guild:INMP441": BoxSymbol(
            "Guild:INMP441", "U", 8.89, 8.89, [
                PinDef("1", "VDD", "L", 5.08, "power_in"),
                PinDef("2", "GND", "L", 2.54, "power_in"),
                PinDef("3", "L_R", "L", -2.54, "input"),
                PinDef("4", "SCK", "R", 5.08, "input"),
                PinDef("5", "WS", "R", 2.54, "input"),
                PinDef("6", "SD", "R", -2.54, "output"),
            ],
        ),
        "Guild:ME6211C33": BoxSymbol(
            "Guild:ME6211C33", "U", 7.62, 6.35, [
                PinDef("1", "VIN", "L", 2.54, "power_in"),
                PinDef("3", "EN", "L", 0.00, "input"),
                PinDef("2", "GND", "L", -2.54, "power_in"),
                PinDef("5", "VOUT", "R", 2.54, "power_out"),
            ],
        ),
        "Guild:USB_C_5V_Breakout": BoxSymbol(
            "Guild:USB_C_5V_Breakout", "J", 8.89, 6.35, [
                PinDef("1", "VBUS_5V", "R", 2.54, "power_out"),
                PinDef("2", "GND", "R", -2.54, "power_in"),
            ],
        ),
        "Guild:AM312_PIR": BoxSymbol(
            "Guild:AM312_PIR", "U", 7.62, 6.35, [
                PinDef("1", "VDD", "L", 2.54, "power_in"),
                PinDef("2", "GND", "L", -2.54, "power_in"),
                PinDef("3", "OUT", "R", 0.00, "output"),
            ],
        ),
        "Guild:Speaker_1508": BoxSymbol(
            "Guild:Speaker_1508", "LS", 6.35, 5.08, [
                PinDef("1", "SPK+", "L", 2.54, "passive"),
                PinDef("2", "SPK-", "L", -2.54, "passive"),
            ],
        ),
        "Guild:SW_Tactile": BoxSymbol(
            "Guild:SW_Tactile", "SW", 5.08, 3.81, [
                PinDef("1", "A", "L", 0.00, "passive"),
                PinDef("2", "B", "R", 0.00, "passive"),
            ],
        ),
        "Guild:LED_0603": BoxSymbol(
            "Guild:LED_0603", "D", 3.81, 2.54, [
                PinDef("1", "A", "L", 0.00, "passive"),
                PinDef("2", "K", "R", 0.00, "passive"),
            ],
        ),
        "Guild:TVS_SMBJ5V0": BoxSymbol(
            "Guild:TVS_SMBJ5V0", "D", 5.08, 2.54, [
                PinDef("1", "K", "L", 0.00, "passive"),
                PinDef("2", "A", "R", 0.00, "passive"),
            ],
        ),
        "Guild:R_Small": BoxSymbol(
            "Guild:R_Small", "R", 3.81, 1.27, [
                PinDef("1", "1", "L", 0.00, "passive"),
                PinDef("2", "2", "R", 0.00, "passive"),
            ],
        ),
        "Guild:C_Small": BoxSymbol(
            "Guild:C_Small", "C", 3.81, 1.27, [
                PinDef("1", "1", "L", 0.00, "passive"),
                PinDef("2", "2", "R", 0.00, "passive"),
            ],
        ),
    }


class SchematicBuilder:
    def __init__(self, symbols: dict[str, BoxSymbol]) -> None:
        self.symbols = symbols
        self.instances: list[str] = []
        self.wires: list[str] = []
        self.labels: list[str] = []
        self.no_connects: list[str] = []
        self.texts: list[str] = []
        self.pwr_idx = 0

    def pin_xy(self, lib_id: str, cx: float, cy: float, pin_num: str) -> tuple[float, float]:
        sym = self.symbols[lib_id]
        for p in sym.pins:
            if p.number == pin_num:
                dx = (-sym.half_w - sym.pin_len) if p.side == "L" else (sym.half_w + sym.pin_len)
                # KiCad schematic sheet Y increases downward while lib_symbol Y increases upward
                return round(cx + dx, 2), round(cy - p.offset_y, 2)
        raise KeyError(f"{lib_id} missing pin {pin_num}")

    def add_component(self, lib_id: str, ref: str, val: str, fp: str, x: float, y: float) -> None:
        sym = self.symbols[lib_id]
        uid = det_uuid(f"sym:{ref}")
        pins_str = "\n".join(
            f'    (pin "{p.number}" (uuid "{det_uuid(f"pin:{ref}:{p.number}")}"))'
            for p in sym.pins
        )
        self.instances.append(
            f'  (symbol (lib_id "{lib_id}") (at {fmt(x)} {fmt(y)} 0) (unit 1)\n'
            f'    (in_bom yes) (on_board yes) (dnp no) (uuid "{uid}")\n'
            f'    (property "Reference" "{ref}" (at {fmt(x)} {fmt(y - sym.half_h - 2.54)} 0) (effects (font (size 1.27 1.27))))\n'
            f'    (property "Value" "{val}" (at {fmt(x)} {fmt(y + sym.half_h + 2.54)} 0) (effects (font (size 1.27 1.27))))\n'
            f'    (property "Footprint" "{fp}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'    (property "Datasheet" "" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'{pins_str}\n'
            "  )"
        )

    def add_power(self, pwr_name: str, x: float, y: float) -> None:
        self.pwr_idx += 1
        ref = f"#PWR{self.pwr_idx:03d}"
        uid = det_uuid(f"pwr:{ref}:{x}:{y}")
        self.instances.append(
            f'  (symbol (lib_id "power:{pwr_name}") (at {fmt(x)} {fmt(y)} 0) (unit 1)\n'
            f'    (in_bom yes) (on_board yes) (dnp no) (uuid "{uid}")\n'
            f'    (property "Reference" "{ref}" (at {fmt(x)} {fmt(y + 3.81)} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'    (property "Value" "{pwr_name}" (at {fmt(x)} {fmt(y - 2.54)} 0) (effects (font (size 1.27 1.27))))\n'
            f'    (property "Footprint" "" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'    (property "Datasheet" "" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.27 1.27)) hide))\n'
            f'    (pin "1" (uuid "{det_uuid(f"pwrpin:{ref}")}"))\n'
            "  )"
        )

    def wire(self, x1: float, y1: float, x2: float, y2: float) -> None:
        uid = det_uuid(f"w:{x1}:{y1}:{x2}:{y2}:{len(self.wires)}")
        self.wires.append(
            f'  (wire (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)})) '
            f'(stroke (width 0) (type default)) (uuid "{uid}"))'
        )

    def net_label(self, name: str, x: float, y: float, direction: str = "R") -> None:
        uid = det_uuid(f"lbl:{name}:{x}:{y}:{len(self.labels)}")
        justify = "right bottom" if direction == "L" else "left bottom"
        self.labels.append(
            f'  (label "{name}" (at {fmt(x)} {fmt(y)} 0) (fields_autoplaced) '
            f'(effects (font (size 1.27 1.27)) (justify {justify})) (uuid "{uid}"))'
        )

    def stub_net(self, x: float, y: float, direction: str, net_name: str, length: float = 5.08) -> None:
        dx = -length if direction == "L" else length
        nx = round(x + dx, 2)
        self.wire(x, y, nx, y)
        if net_name in ("+5V", "+3V3", "GND"):
            self.add_power(net_name, nx, y)
        else:
            self.net_label(net_name, nx, y, direction)

    def add_nc(self, x: float, y: float) -> None:
        uid = det_uuid(f"nc:{x}:{y}")
        self.no_connects.append(f'  (no_connect (at {fmt(x)} {fmt(y)}) (uuid "{uid}"))')

    def add_note(self, text: str, x: float, y: float) -> None:
        uid = det_uuid(f"txt:{x}:{y}:{text[:20]}")
        esc = text.replace("\\", "\\\\").replace('"', '\\"')
        self.texts.append(
            f'  (text "{esc}" (exclude_from_sim no) (at {fmt(x)} {fmt(y)} 0) '
            f'(effects (font (size 1.524 1.524)) (justify left top)) (uuid "{uid}"))'
        )


def generate() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    symbols = build_symbols()
    b = SchematicBuilder(symbols)

    # ---- Section 1: Power Supply (USB-C 5V -> TVS + Bulk Caps + ME6211C33 3.3V LDO) ----
    b.add_note("1. POWER INPUT (12x15.5mm USB-C Breakout) & CLEAN 3.3V LDO", 15.24, 15.24)
    b.add_component("Guild:USB_C_5V_Breakout", "J4", "USB-C_5V_CC5k1", "Module:USB-C-12x15.5mm", 33.02, 38.10)
    b.stub_net(*b.pin_xy("Guild:USB_C_5V_Breakout", 33.02, 38.10, "1"), "R", "+5V")
    b.stub_net(*b.pin_xy("Guild:USB_C_5V_Breakout", 33.02, 38.10, "2"), "R", "GND")

    b.add_component("Guild:TVS_SMBJ5V0", "D9", "SMBJ5.0A", "Diode_SMD:D_SMB", 81.28, 27.94)
    b.stub_net(*b.pin_xy("Guild:TVS_SMBJ5V0", 81.28, 27.94, "1"), "L", "+5V")
    b.stub_net(*b.pin_xy("Guild:TVS_SMBJ5V0", 81.28, 27.94, "2"), "R", "GND")

    b.add_component("Guild:C_Small", "C1", "470uF_10V", "Capacitor_Tantalum_SMD:CP_EIA-7343-31", 81.28, 43.18)
    b.stub_net(*b.pin_xy("Guild:C_Small", 81.28, 43.18, "1"), "L", "+5V")
    b.stub_net(*b.pin_xy("Guild:C_Small", 81.28, 43.18, "2"), "R", "GND")

    b.add_component("Guild:C_Small", "C2", "100uF_10V", "Capacitor_SMD:C_1206_3216Metric", 81.28, 55.88)
    b.stub_net(*b.pin_xy("Guild:C_Small", 81.28, 55.88, "1"), "L", "+5V")
    b.stub_net(*b.pin_xy("Guild:C_Small", 81.28, 55.88, "2"), "R", "GND")

    b.add_component("Guild:ME6211C33", "U5", "ME6211C33M5G", "Package_TO_SOT_SMD:SOT-23-5", 132.08, 38.10)
    b.stub_net(*b.pin_xy("Guild:ME6211C33", 132.08, 38.10, "1"), "L", "+5V")
    b.stub_net(*b.pin_xy("Guild:ME6211C33", 132.08, 38.10, "3"), "L", "+5V")
    b.stub_net(*b.pin_xy("Guild:ME6211C33", 132.08, 38.10, "2"), "L", "GND")
    b.stub_net(*b.pin_xy("Guild:ME6211C33", 132.08, 38.10, "5"), "R", "+3V3")

    b.add_component("Guild:C_Small", "C3", "10uF_0603", "Capacitor_SMD:C_0603_1608Metric", 172.72, 35.56)
    b.stub_net(*b.pin_xy("Guild:C_Small", 172.72, 35.56, "1"), "L", "+3V3")
    b.stub_net(*b.pin_xy("Guild:C_Small", 172.72, 35.56, "2"), "R", "GND")

    # ---- Section 2: Main Controller (AI-Thinker ESP32-CAM 40.5x27mm) ----
    b.add_note("2. AI-THINKER ESP32-CAM (40.5x27mm, OV2640 + 4MB PSRAM + 1-bit SDMMC)", 15.24, 73.66)
    ux, uy = 66.04, 106.68
    b.add_component("Guild:ESP32_CAM_AIThinker", "U1", "ESP32-CAM_OV2640", "Module:AI-Thinker-ESP32-CAM", ux, uy)
    b.stub_net(*b.pin_xy("Guild:ESP32_CAM_AIThinker", ux, uy, "1"), "L", "+5V")
    b.stub_net(*b.pin_xy("Guild:ESP32_CAM_AIThinker", ux, uy, "2"), "L", "GND")
    b.stub_net(*b.pin_xy("Guild:ESP32_CAM_AIThinker", ux, uy, "3"), "L", "I2S_BCLK")
    b.stub_net(*b.pin_xy("Guild:ESP32_CAM_AIThinker", ux, uy, "4"), "L", "I2S_WS")
    # Onboard 1-bit SDMMC pins & onboard Flash LED
    for pnum in ("5", "6", "7", "8", "9", "10", "11"):
        b.add_nc(*b.pin_xy("Guild:ESP32_CAM_AIThinker", ux, uy, pnum))
    b.stub_net(*b.pin_xy("Guild:ESP32_CAM_AIThinker", ux, uy, "12"), "R", "IO3_U0R")
    b.stub_net(*b.pin_xy("Guild:ESP32_CAM_AIThinker", ux, uy, "13"), "R", "IO1_U0T")
    b.stub_net(*b.pin_xy("Guild:ESP32_CAM_AIThinker", ux, uy, "14"), "R", "I2C_SDA")
    b.stub_net(*b.pin_xy("Guild:ESP32_CAM_AIThinker", ux, uy, "15"), "R", "I2C_SCL")
    b.stub_net(*b.pin_xy("Guild:ESP32_CAM_AIThinker", ux, uy, "16"), "R", "GND")

    # Boot-strap protection & UART-flashing series isolation resistors
    b.add_component("Guild:R_Small", "R1", "10k_MTDI_PD", "Resistor_SMD:R_0603_1608Metric", 142.24, 88.90)
    b.stub_net(*b.pin_xy("Guild:R_Small", 142.24, 88.90, "1"), "L", "I2S_BCLK")
    b.stub_net(*b.pin_xy("Guild:R_Small", 142.24, 88.90, "2"), "R", "GND")

    b.add_component("Guild:R_Small", "R2", "470R_TX_ISO", "Resistor_SMD:R_0603_1608Metric", 142.24, 104.14)
    b.stub_net(*b.pin_xy("Guild:R_Small", 142.24, 104.14, "1"), "L", "IO1_U0T")
    b.stub_net(*b.pin_xy("Guild:R_Small", 142.24, 104.14, "2"), "R", "I2S_DOUT")

    b.add_component("Guild:R_Small", "R3", "1k_RX_ISO", "Resistor_SMD:R_0603_1608Metric", 142.24, 119.38)
    b.stub_net(*b.pin_xy("Guild:R_Small", 142.24, 119.38, "1"), "L", "IO3_U0R")
    b.stub_net(*b.pin_xy("Guild:R_Small", 142.24, 119.38, "2"), "R", "I2S_DIN")

    # ---- Section 3: Full-Duplex I2S Audio (MAX98357A Speaker Amp + INMP441 Mic) ----
    b.add_note("3. FULL-DUPLEX I2S AUDIO (MAX98357A + 1508 SPEAKER + INMP441 MIC)", 15.24, 144.78)
    mx, my = 60.96, 175.26
    b.add_component("Guild:MAX98357A", "U3", "MAX98357AETE+T", "Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm", mx, my)
    b.stub_net(*b.pin_xy("Guild:MAX98357A", mx, my, "1"), "L", "+5V")
    b.stub_net(*b.pin_xy("Guild:MAX98357A", mx, my, "2"), "L", "I2S_BCLK")
    b.stub_net(*b.pin_xy("Guild:MAX98357A", mx, my, "3"), "L", "I2S_WS")
    b.stub_net(*b.pin_xy("Guild:MAX98357A", mx, my, "4"), "L", "I2S_DOUT")
    b.stub_net(*b.pin_xy("Guild:MAX98357A", mx, my, "5"), "L", "AMP_SD_MODE")
    b.stub_net(*b.pin_xy("Guild:MAX98357A", mx, my, "6"), "L", "GND")
    b.stub_net(*b.pin_xy("Guild:MAX98357A", mx, my, "7"), "R", "AMP_GAIN_SET")
    b.stub_net(*b.pin_xy("Guild:MAX98357A", mx, my, "8"), "R", "SPK_P")
    b.stub_net(*b.pin_xy("Guild:MAX98357A", mx, my, "9"), "R", "SPK_N")

    b.add_component("Guild:R_Small", "R7", "100k_GAIN6dB", "Resistor_SMD:R_0603_1608Metric", 129.54, 160.02)
    b.stub_net(*b.pin_xy("Guild:R_Small", 129.54, 160.02, "1"), "L", "AMP_GAIN_SET")
    b.stub_net(*b.pin_xy("Guild:R_Small", 129.54, 160.02, "2"), "R", "+5V")

    b.add_component("Guild:R_Small", "R8", "10k_SD_PD", "Resistor_SMD:R_0603_1608Metric", 129.54, 187.96)
    b.stub_net(*b.pin_xy("Guild:R_Small", 129.54, 187.96, "1"), "L", "AMP_SD_MODE")
    b.stub_net(*b.pin_xy("Guild:R_Small", 129.54, 187.96, "2"), "R", "GND")

    b.add_component("Guild:Speaker_1508", "LS1", "SPK_15x8x4_8R_1W", "Connector_JST:JST_SH_SM02B-SRSS-TB", 167.64, 175.26)
    b.stub_net(*b.pin_xy("Guild:Speaker_1508", 167.64, 175.26, "1"), "L", "SPK_P")
    b.stub_net(*b.pin_xy("Guild:Speaker_1508", 167.64, 175.26, "2"), "L", "SPK_N")

    b.add_component("Guild:C_Small", "C4", "100nF_AMP", "Capacitor_SMD:C_0603_1608Metric", 129.54, 203.20)
    b.stub_net(*b.pin_xy("Guild:C_Small", 129.54, 203.20, "1"), "L", "+5V")
    b.stub_net(*b.pin_xy("Guild:C_Small", 129.54, 203.20, "2"), "R", "GND")

    ix, iy = 60.96, 226.06
    b.add_component("Guild:INMP441", "U4", "INMP441_I2S_MIC", "Module:INMP441-MEMS", ix, iy)
    b.stub_net(*b.pin_xy("Guild:INMP441", ix, iy, "1"), "L", "+3V3")
    b.stub_net(*b.pin_xy("Guild:INMP441", ix, iy, "2"), "L", "GND")
    b.stub_net(*b.pin_xy("Guild:INMP441", ix, iy, "3"), "L", "GND")  # Left channel
    b.stub_net(*b.pin_xy("Guild:INMP441", ix, iy, "4"), "R", "I2S_BCLK")
    b.stub_net(*b.pin_xy("Guild:INMP441", ix, iy, "5"), "R", "I2S_WS")
    b.stub_net(*b.pin_xy("Guild:INMP441", ix, iy, "6"), "R", "I2S_DIN")

    b.add_component("Guild:C_Small", "C5", "100nF_MIC", "Capacitor_SMD:C_0603_1608Metric", 129.54, 226.06)
    b.stub_net(*b.pin_xy("Guild:C_Small", 129.54, 226.06, "1"), "L", "+3V3")
    b.stub_net(*b.pin_xy("Guild:C_Small", 129.54, 226.06, "2"), "R", "GND")

    # ---- Section 4: 46x32mm Custom Button/Ring-LED Daughterboard (AW9523B + 8 LEDs + Button + PIR) ----
    b.add_note("4. 46x32mm R7 BUTTON/RING PCB (AW9523B 0x58 + 8x Ø23mm LEDs + SW1 + AM312 PIR)", 208.28, 15.24)
    ax, ay = 251.46, 81.28
    b.add_component("Guild:AW9523B", "U2", "AW9523B_QFN24", "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm", ax, ay)
    b.stub_net(*b.pin_xy("Guild:AW9523B", ax, ay, "1"), "L", "+3V3")
    b.stub_net(*b.pin_xy("Guild:AW9523B", ax, ay, "2"), "L", "I2C_SDA")
    b.stub_net(*b.pin_xy("Guild:AW9523B", ax, ay, "3"), "L", "I2C_SCL")
    b.stub_net(*b.pin_xy("Guild:AW9523B", ax, ay, "4"), "L", "AW_RSTN")
    b.stub_net(*b.pin_xy("Guild:AW9523B", ax, ay, "5"), "L", "GND")
    b.stub_net(*b.pin_xy("Guild:AW9523B", ax, ay, "6"), "L", "GND")
    b.stub_net(*b.pin_xy("Guild:AW9523B", ax, ay, "7"), "L", "BTN_RING")
    b.stub_net(*b.pin_xy("Guild:AW9523B", ax, ay, "8"), "L", "PIR_TRIG")
    b.stub_net(*b.pin_xy("Guild:AW9523B", ax, ay, "9"), "L", "AMP_SD_MODE")
    b.stub_net(*b.pin_xy("Guild:AW9523B", ax, ay, "10"), "L", "GND")
    for idx in range(8):
        b.stub_net(*b.pin_xy("Guild:AW9523B", ax, ay, str(11 + idx)), "R", f"LED{idx + 1}_K")

    b.add_component("Guild:R_Small", "R6", "10k_RSTN", "Resistor_SMD:R_0603_1608Metric", 236.22, 33.02)
    b.stub_net(*b.pin_xy("Guild:R_Small", 236.22, 33.02, "1"), "L", "+3V3")
    b.stub_net(*b.pin_xy("Guild:R_Small", 236.22, 33.02, "2"), "R", "AW_RSTN")

    b.add_component("Guild:C_Small", "C6", "100nF_AW", "Capacitor_SMD:C_0603_1608Metric", 287.02, 33.02)
    b.stub_net(*b.pin_xy("Guild:C_Small", 287.02, 33.02, "1"), "L", "+3V3")
    b.stub_net(*b.pin_xy("Guild:C_Small", 287.02, 33.02, "2"), "R", "GND")

    # 8x Ring LEDs on Ø23mm distribution circle (Anode -> +3V3, Cathode -> AW9523B constant-current sink)
    for idx in range(8):
        ly = round(48.26 + idx * 13.97, 2)
        lx = 330.20
        b.add_component("Guild:LED_0603", f"D{idx + 1}", "LED_0603_ICEBLUE", "LED_SMD:LED_0603_1608Metric", lx, ly)
        b.stub_net(*b.pin_xy("Guild:LED_0603", lx, ly, "1"), "L", "+3V3")
        b.stub_net(*b.pin_xy("Guild:LED_0603", lx, ly, "2"), "R", f"LED{idx + 1}_K")

    # Center 6x6x4.3mm Doorbell Tactile Switch + Pull-up + 100nF HW Debounce
    b.add_note("5. CENTER BUTTON (6x6x4.3mm) & AM312 PIR SENSOR", 208.28, 165.10)
    b.add_component("Guild:SW_Tactile", "SW1", "SW_6x6x4.3mm", "Button_Switch_SMD:SW_SPST_CK_RS282G05A3", 243.84, 182.88)
    b.stub_net(*b.pin_xy("Guild:SW_Tactile", 243.84, 182.88, "1"), "L", "BTN_RING")
    b.stub_net(*b.pin_xy("Guild:SW_Tactile", 243.84, 182.88, "2"), "R", "GND")

    b.add_component("Guild:R_Small", "R4", "10k_BTN_PU", "Resistor_SMD:R_0603_1608Metric", 243.84, 200.66)
    b.stub_net(*b.pin_xy("Guild:R_Small", 243.84, 200.66, "1"), "L", "+3V3")
    b.stub_net(*b.pin_xy("Guild:R_Small", 243.84, 200.66, "2"), "R", "BTN_RING")

    b.add_component("Guild:C_Small", "C7", "100nF_DEB", "Capacitor_SMD:C_0603_1608Metric", 307.34, 200.66)
    b.stub_net(*b.pin_xy("Guild:C_Small", 307.34, 200.66, "1"), "L", "BTN_RING")
    b.stub_net(*b.pin_xy("Guild:C_Small", 307.34, 200.66, "2"), "R", "GND")

    # AM312 Mini PIR Motion Sensor + Pull-down
    b.add_component("Guild:AM312_PIR", "U6", "AM312_PIR_3V3", "Connector_JST:JST_SH_SM03B-SRSS-TB", 243.84, 226.06)
    b.stub_net(*b.pin_xy("Guild:AM312_PIR", 243.84, 226.06, "1"), "L", "+3V3")
    b.stub_net(*b.pin_xy("Guild:AM312_PIR", 243.84, 226.06, "2"), "L", "GND")
    b.stub_net(*b.pin_xy("Guild:AM312_PIR", 243.84, 226.06, "3"), "R", "PIR_TRIG")

    b.add_component("Guild:R_Small", "R5", "100k_PIR_PD", "Resistor_SMD:R_0603_1608Metric", 307.34, 226.06)
    b.stub_net(*b.pin_xy("Guild:R_Small", 307.34, 226.06, "1"), "L", "PIR_TRIG")
    b.stub_net(*b.pin_xy("Guild:R_Small", 307.34, 226.06, "2"), "R", "GND")

    # Assemble KiCad 8 .kicad_sch document
    lib_syms_blocks = [make_box_lib_symbol(s) for s in symbols.values()]
    lib_syms_blocks.append(make_power_lib_symbol("power:+5V", False))
    lib_syms_blocks.append(make_power_lib_symbol("power:+3V3", False))
    lib_syms_blocks.append(make_power_lib_symbol("power:GND", True))

    sch_uuid = det_uuid("sheet:root")
    sch_text = "\n".join([
        '(kicad_sch (version 20231120) (generator "guild_doorbell_sch") (generator_version "8.0")',
        f'  (uuid "{sch_uuid}")',
        '  (paper "A3")',
        "  (title_block",
        '    (title "Maker Guild #27 Smart Doorbell (ESP32-CAM + AW9523B + Full-Duplex I2S + PIR)")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Maker Guild Project #27")',
        '    (comment 1 "Enclosure ref: 20261231-498eb507 (40.5x27mm CAM, 46x32mm R7 Button PCB, 15x8x4mm SPK)")',
        '    (comment 2 "Zero-conflict pinout: 1-bit SDMMC + I2S0(12/13/1/3) + Shared I2C(26/27)->AW9523B(0x58)")',
        "  )",
        "  (lib_symbols",
        *lib_syms_blocks,
        "  )",
        *b.texts,
        *b.wires,
        *b.labels,
        *b.no_connects,
        *b.instances,
        "  (sheet_instances",
        '    (path "/" (page "1"))',
        "  )",
        ")",
        "",
    ])

    (KICAD_DIR / "guild-doorbell.kicad_sch").write_text(sch_text, encoding="utf-8")

    # KiCad 8 project file
    pro = {
        "board": {"design_settings": {"defaults": {"board_outline_line_width": 0.1}}},
        "meta": {"filename": "guild-doorbell.kicad_pro", "version": 1},
        "schematic": {
            "drawing": {"default_line_thickness": 6.0, "default_text_size": 50.0},
            "legacy_lib_dir": "",
            "legacy_lib_list": [],
        },
        "sheets": [[sch_uuid, "Root"]],
    }
    (KICAD_DIR / "guild-doorbell.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")

    (KICAD_DIR / "sym-lib-table").write_text(
        "(sym_lib_table\n  (version 7)\n)\n", encoding="utf-8"
    )
    print(f"Generated {KICAD_DIR / 'guild-doorbell.kicad_sch'} ({len(sch_text)} bytes)")


if __name__ == "__main__":
    generate()
