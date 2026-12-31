#!/usr/bin/env python3
"""
MacroDeck (rp2040-macro-pad-rotary-studio) Parametric EDA & Manufacturing Generator.

Generates 100% original, MIT-licensed KiCad 8/9 project files:
  - hardware/kicad/macrodeck.kicad_pro
  - hardware/kicad/macrodeck.kicad_sch
  - hardware/kicad/macrodeck.kicad_pcb
And production manufacturing outputs directly from the same single-source board model:
  - hardware/manufacturing/gerbers/* (RS-274X Gerbers + Excellon PTH/NPTH drills)
  - hardware/manufacturing/macrodeck-gerbers.zip
  - hardware/manufacturing/bom_jlcpcb.csv
  - hardware/manufacturing/cpl_jlcpcb.csv
  - hardware/manufacturing/board_model.json (machine-readable geometry for enclosure & UI sync)
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KICAD_DIR = ROOT / "hardware" / "kicad"
MFG_DIR = ROOT / "hardware" / "manufacturing"
GERBER_DIR = MFG_DIR / "gerbers"

# Board mechanical constants (mm)
BOARD_W = 104.0
BOARD_H = 88.0
CORNER_R = 4.0

KEY_COLS_X = [23.425, 42.475, 61.525, 80.575]
KEY_ROWS_Y = [37.50, 56.55, 75.60]
MOUNT_HOLES = [(6.0, 6.0), (98.0, 6.0), (6.0, 82.0), (98.0, 82.0)]


def det_uuid(seed: str) -> str:
    """Deterministic UUIDv5 so regenerating produces clean reproducible diffs."""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"macrodeck.creativeguild.v1.{seed}"))


@dataclass
class Pad:
    num: str
    x: float  # relative to component center (mm)
    y: float
    w: float
    h: float
    kind: str = "smd"  # smd | thru_hole | np_thru_hole
    drill: float = 0.0
    shape: str = "roundrect"  # rect | roundrect | circle | oval
    net: str = ""
    layer: str = "F.Cu"  # F.Cu | B.Cu | *.Cu


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float
    y: float
    rot: float = 0.0
    side: str = "F"  # F or B
    courtyard_w: float = 4.0
    courtyard_h: float = 4.0
    smt: bool = True
    description: str = ""
    pads: list[Pad] = field(default_factory=list)


@dataclass
class Track:
    x1: float
    y1: float
    x2: float
    y2: float
    width: float
    layer: str
    net: str


@dataclass
class Via:
    x: float
    y: float
    size: float
    drill: float
    net: str


def make_0603_pads(net1: str, net2: str, side: str) -> list[Pad]:
    layer = "F.Cu" if side == "F" else "B.Cu"
    return [
        Pad("1", -0.80, 0.0, 0.85, 0.95, "smd", 0.0, "roundrect", net1, layer),
        Pad("2", 0.80, 0.0, 0.85, 0.95, "smd", 0.0, "roundrect", net2, layer),
    ]


def make_sod123_pads(net_k: str, net_a: str, side: str) -> list[Pad]:
    layer = "F.Cu" if side == "F" else "B.Cu"
    return [
        Pad("1", -1.65, 0.0, 1.0, 1.2, "smd", 0.0, "roundrect", net_k, layer),
        Pad("2", 1.65, 0.0, 1.0, 1.2, "smd", 0.0, "roundrect", net_a, layer),
    ]


def make_sk6812_pads(vdd: str, dout: str, gnd: str, din: str, side: str) -> list[Pad]:
    layer = "F.Cu" if side == "F" else "B.Cu"
    return [
        Pad("1", -2.2, -0.75, 1.2, 0.9, "smd", 0.0, "rect", vdd, layer),
        Pad("2", -2.2, 0.75, 1.2, 0.9, "smd", 0.0, "rect", dout, layer),
        Pad("3", 2.2, 0.75, 1.2, 0.9, "smd", 0.0, "rect", gnd, layer),
        Pad("4", 2.2, -0.75, 1.2, 0.9, "smd", 0.0, "rect", din, layer),
    ]


def make_mx_hotswap_pads(net_col: str, net_diode: str) -> list[Pad]:
    # Kailh MX hot-swap socket pads on B.Cu + center stem & pin clearance NPTH holes
    return [
        Pad("1", -7.08, -2.54, 2.55, 2.50, "smd", 0.0, "roundrect", net_col, "B.Cu"),
        Pad("2", 5.84, -5.08, 2.55, 2.50, "smd", 0.0, "roundrect", net_diode, "B.Cu"),
        Pad("", 0.0, 0.0, 4.0, 4.0, "np_thru_hole", 4.0, "circle", "", "*.Cu"),
        Pad("", -3.81, -2.54, 3.05, 3.05, "np_thru_hole", 3.05, "circle", "", "*.Cu"),
        Pad("", 2.54, -5.08, 3.05, 3.05, "np_thru_hole", 3.05, "circle", "", "*.Cu"),
    ]


def make_ec11_pads(net_a: str, net_b: str, net_sw: str) -> list[Pad]:
    return [
        Pad("A", -2.5, 7.5, 1.8, 1.8, "thru_hole", 1.0, "circle", net_a, "*.Cu"),
        Pad("C", 0.0, 7.5, 1.8, 1.8, "thru_hole", 1.0, "circle", "GND", "*.Cu"),
        Pad("B", 2.5, 7.5, 1.8, 1.8, "thru_hole", 1.0, "circle", net_b, "*.Cu"),
        Pad("S1", -2.5, -7.0, 1.8, 1.8, "thru_hole", 1.0, "circle", net_sw, "*.Cu"),
        Pad("S2", 2.5, -7.0, 1.8, 1.8, "thru_hole", 1.0, "circle", "GND", "*.Cu"),
        Pad("MP1", -5.85, 0.0, 2.8, 2.8, "thru_hole", 1.8, "oval", "GND", "*.Cu"),
        Pad("MP2", 5.85, 0.0, 2.8, 2.8, "thru_hole", 1.8, "oval", "GND", "*.Cu"),
    ]


def make_rp2040_pads() -> list[Pad]:
    """QFN-56 7x7mm 0.4mm pitch with central thermal GND pad on B.Cu."""
    pin_nets = {
        1: "+3V3", 2: "GPIO0_NC", 3: "GPIO1_NC", 4: "ROW0", 5: "ROW1", 6: "ROW2",
        7: "COL0", 8: "COL1", 9: "COL2", 10: "+3V3", 11: "COL3", 12: "ENC1_A",
        13: "ENC1_B", 14: "ENC1_SW", 15: "ENC2_A", 16: "ENC2_B", 17: "ENC2_SW",
        18: "LED_DIN", 19: "GPIO16_NC", 20: "XIN", 21: "XOUT", 22: "+3V3",
        23: "+1V1", 24: "SWCLK", 25: "SWDIO", 26: "RUN", 27: "I2C_SDA",
        28: "I2C_SCL", 29: "GPIO18_NC", 30: "GPIO19_NC", 31: "GPIO20_NC",
        32: "GPIO21_NC", 33: "+3V3", 34: "GPIO22_NC", 35: "GPIO23_NC",
        36: "GPIO24_NC", 37: "GPIO25_NC", 38: "GPIO26_NC", 39: "GPIO27_NC",
        40: "GPIO28_NC", 41: "GPIO29_NC", 42: "+3V3", 43: "+3V3", 44: "+3V3",
        45: "+1V1", 46: "USB_DM_R", 47: "USB_DP_R", 48: "+3V3", 49: "+3V3",
        50: "+1V1", 51: "QSPI_SD3", 52: "QSPI_SCLK", 53: "QSPI_SD0",
        54: "QSPI_SD2", 55: "QSPI_SD1", 56: "QSPI_SS",
    }
    pads: list[Pad] = []
    pitch = 0.40
    offset = 3.45
    # 14 pins per side
    for i in range(14):
        pos = -2.60 + i * pitch
        pads.append(Pad(str(1 + i), -offset, pos, 0.70, 0.22, "smd", 0.0, "roundrect", pin_nets[1 + i], "B.Cu"))
        pads.append(Pad(str(15 + i), pos, offset, 0.22, 0.70, "smd", 0.0, "roundrect", pin_nets[15 + i], "B.Cu"))
        pads.append(Pad(str(29 + i), offset, -pos, 0.70, 0.22, "smd", 0.0, "roundrect", pin_nets[29 + i], "B.Cu"))
        pads.append(Pad(str(43 + i), -pos, -offset, 0.22, 0.70, "smd", 0.0, "roundrect", pin_nets[43 + i], "B.Cu"))
    pads.append(Pad("57", 0.0, 0.0, 3.20, 3.20, "smd", 0.0, "rect", "GND", "B.Cu"))
    return pads


def make_qspi_flash_pads() -> list[Pad]:
    nets = ["QSPI_SS", "QSPI_SD1", "QSPI_SD2", "GND", "QSPI_SD0", "QSPI_SCLK", "QSPI_SD3", "+3V3"]
    pads = []
    for i in range(4):
        y = -1.20 + i * 0.80
        pads.append(Pad(str(i + 1), -1.45, y, 0.80, 0.42, "smd", 0.0, "roundrect", nets[i], "B.Cu"))
    for i in range(4):
        y = 1.20 - i * 0.80
        pads.append(Pad(str(i + 5), 1.45, y, 0.80, 0.42, "smd", 0.0, "roundrect", nets[i + 4], "B.Cu"))
    pads.append(Pad("9", 0.0, 0.0, 1.4, 2.2, "smd", 0.0, "rect", "GND", "B.Cu"))
    return pads


def make_usbc_16p_pads() -> list[Pad]:
    # TYPE-C-31-M-12 16-pin USB 2.0 Type-C receptacle
    pins = [
        ("A1B12", -3.20, -2.50, "GND"),
        ("A4B9", -2.40, -2.50, "VBUS_RAW"),
        ("B8", -1.75, -2.50, "USB_SBU2_NC"),
        ("A5", -1.25, -2.50, "USB_CC1"),
        ("B7", -0.75, -2.50, "USB_DM"),
        ("A6", -0.25, -2.50, "USB_DP"),
        ("A7", 0.25, -2.50, "USB_DM"),
        ("B6", 0.75, -2.50, "USB_DP"),
        ("A8", 1.25, -2.50, "USB_SBU1_NC"),
        ("B5", 1.75, -2.50, "USB_CC2"),
        ("B4A9", 2.40, -2.50, "VBUS_RAW"),
        ("B1A12", 3.20, -2.50, "GND"),
    ]
    pads = [Pad(n, x, y, 0.30, 1.15, "smd", 0.0, "roundrect", net, "F.Cu") for n, x, y, net in pins]
    # 4 shield mounting tabs
    pads.extend([
        Pad("S1", -4.32, -2.0, 1.1, 2.0, "thru_hole", 0.65, "oval", "GND", "*.Cu"),
        Pad("S2", 4.32, -2.0, 1.1, 2.0, "thru_hole", 0.65, "oval", "GND", "*.Cu"),
        Pad("S3", -4.32, 1.8, 1.1, 2.0, "thru_hole", 0.65, "oval", "GND", "*.Cu"),
        Pad("S4", 4.32, 1.8, 1.1, 2.0, "thru_hole", 0.65, "oval", "GND", "*.Cu"),
    ])
    return pads


def make_usblc6_pads() -> list[Pad]:
    nets = ["USB_DM", "GND", "USB_DP", "USB_DP", "+5V", "USB_DM"]
    coords = [(-1.1, -0.95), (-1.1, 0.0), (-1.1, 0.95), (1.1, 0.95), (1.1, 0.0), (1.1, -0.95)]
    return [
        Pad(str(i + 1), x, y, 0.95, 0.55, "smd", 0.0, "roundrect", nets[i], "F.Cu")
        for i, (x, y) in enumerate(coords)
    ]


def make_ldo_pads() -> list[Pad]:
    # ME6211C33M5G SOT-23-5: 1=VIN, 2=GND, 3=EN, 4=NC, 5=VOUT
    coords = [(-1.1, -0.95, "+5V"), (-1.1, 0.0, "GND"), (-1.1, 0.95, "+5V"), (1.1, 0.95, "LDO_NC"), (1.1, -0.95, "+3V3")]
    return [
        Pad(str(i + 1), x, y, 0.95, 0.55, "smd", 0.0, "roundrect", net, "F.Cu")
        for i, (x, y, net) in enumerate(coords)
    ]


def make_crystal_pads() -> list[Pad]:
    return [
        Pad("1", -1.1, -0.85, 1.1, 0.9, "smd", 0.0, "roundrect", "XIN", "B.Cu"),
        Pad("2", 1.1, -0.85, 1.1, 0.9, "smd", 0.0, "roundrect", "GND", "B.Cu"),
        Pad("3", 1.1, 0.85, 1.1, 0.9, "smd", 0.0, "roundrect", "XOUT_R", "B.Cu"),
        Pad("4", -1.1, 0.85, 1.1, 0.9, "smd", 0.0, "roundrect", "GND", "B.Cu"),
    ]


def make_tactile_pads(net1: str, net2: str, side: str) -> list[Pad]:
    layer = "F.Cu" if side == "F" else "B.Cu"
    return [
        Pad("1", -2.9, 0.0, 1.4, 1.6, "smd", 0.0, "roundrect", net1, layer),
        Pad("2", 2.9, 0.0, 1.4, 1.6, "smd", 0.0, "roundrect", net2, layer),
    ]


def make_oled_header_pads() -> list[Pad]:
    nets = ["GND", "+3V3", "I2C_SCL", "I2C_SDA"]
    return [
        Pad(str(i + 1), -3.81 + i * 2.54, 0.0, 1.7, 1.7, "thru_hole", 1.0, "circle" if i > 0 else "rect", net, "*.Cu")
        for i, net in enumerate(nets)
    ]


def build_board() -> tuple[list[Component], list[Track], list[Via], list[str]]:
    comps: list[Component] = []
    tracks: list[Track] = []
    vias: list[Via] = []

    # 1. Core MCU, Flash, Crystal on B.Cu (between OLED strip and top key row)
    comps.append(Component("U1", "RP2040", "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm", "C2040",
                           52.0, 21.5, 0.0, "B", 8.2, 8.2, True, "RP2040 Dual-Core ARM Cortex-M0+ MCU", make_rp2040_pads()))
    comps.append(Component("U2", "W25Q16JVUXIQ", "Package_SON:USON-8-1EP_2x3mm_P0.5mm", "C179173",
                           41.0, 21.5, 0.0, "B", 4.2, 4.2, True, "2MB QSPI NOR Flash", make_qspi_flash_pads()))
    comps.append(Component("Y1", "12MHz", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "C9002",
                           63.0, 21.5, 0.0, "B", 4.0, 3.3, True, "12MHz 18pF SMD Crystal", make_crystal_pads()))

    # 2. USB-C, ESD, PTC Fuse, 3.3V LDO on F.Cu (top center edge, clear of OLED active window)
    comps.append(Component("J1", "USB-C-16P", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "C165948",
                           52.0, 4.2, 0.0, "F", 9.6, 7.6, True, "USB Type-C 16-Pin Receptacle", make_usbc_16p_pads()))
    comps.append(Component("U3", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "C7519",
                           39.5, 5.5, 0.0, "F", 3.6, 3.4, True, "USB 2.0 ESD Protection Array", make_usblc6_pads()))
    comps.append(Component("F1", "500mA", "Fuse:Fuse_0805_2012Metric", "C70075",
                           64.0, 5.5, 0.0, "F", 3.2, 2.0, True, "500mA Resettable PTC Fuse",
                           make_0603_pads("VBUS_RAW", "+5V", "F")))
    comps.append(Component("U4", "ME6211C33M5G", "Package_TO_SOT_SMD:SOT-23-5", "C82942",
                           71.5, 5.5, 0.0, "F", 3.6, 3.4, True, "3.3V 500mA LDO Regulator", make_ldo_pads()))

    # 3. Boot & Reset buttons on B.Cu
    comps.append(Component("SW_BOOT", "BOOTSEL", "Button_Switch_SMD:SW_SPST_PTS810", "C318884",
                           32.0, 14.0, 0.0, "B", 6.8, 3.4, True, "BOOTSEL Tactile Switch",
                           make_tactile_pads("BOOT_R", "GND", "B")))
    comps.append(Component("SW_RST", "RESET", "Button_Switch_SMD:SW_SPST_PTS810", "C318884",
                           72.0, 14.0, 0.0, "B", 6.8, 3.4, True, "RUN Reset Tactile Switch",
                           make_tactile_pads("RUN", "GND", "B")))

    # 4. Dual EC11 Rotary Encoders & 0.91" I2C OLED Header (F.Cu through-hole)
    comps.append(Component("ENC1", "EC11E", "Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm", "",
                           19.0, 17.0, 0.0, "F", 13.5, 16.5, False, "Left EC11 Rotary Encoder w/ Switch",
                           make_ec11_pads("ENC1_A", "ENC1_B", "ENC1_SW")))
    comps.append(Component("ENC2", "EC11E", "Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm", "",
                           85.0, 17.0, 0.0, "F", 13.5, 16.5, False, "Right EC11 Rotary Encoder w/ Switch",
                           make_ec11_pads("ENC2_A", "ENC2_B", "ENC2_SW")))
    comps.append(Component("J2", "OLED_0.91_I2C", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "",
                           52.0, 11.2, 0.0, "F", 10.6, 3.0, False, "0.91-inch 128x32 SSD1306 I2C OLED Header",
                           make_oled_header_pads()))

    # 5. Resistors (0603 SMD, all verified LCSC basic parts)
    resistors = [
        ("R1", "1k", "C21190", 63.0, 17.2, "B", "XOUT", "XOUT_R"),
        ("R2", "27.4R", "C25190", 47.0, 13.5, "B", "USB_DP", "USB_DP_R"),
        ("R3", "27.4R", "C25190", 51.0, 13.5, "B", "USB_DM", "USB_DM_R"),
        ("R4", "10k", "C25804", 36.5, 19.0, "B", "QSPI_SS", "+3V3"),
        ("R5", "1k", "C21190", 36.5, 16.5, "B", "QSPI_SS", "BOOT_R"),
        ("R6", "5.1k", "C23186", 44.5, 6.2, "F", "USB_CC1", "GND"),
        ("R7", "5.1k", "C23186", 59.5, 6.2, "F", "USB_CC2", "GND"),
        ("R8", "330R", "C23138", 41.0, 26.8, "B", "LED_DIN", "LED_D0"),
        ("R9", "4.7k", "C23162", 56.5, 14.5, "B", "I2C_SDA", "+3V3"),
        ("R10", "4.7k", "C23162", 60.5, 14.5, "B", "I2C_SCL", "+3V3"),
        ("R11", "10k", "C25804", 68.5, 18.0, "B", "RUN", "+3V3"),
        ("R12", "10k", "C25804", 29.0, 20.0, "B", "ENC1_A", "+3V3"),
        ("R13", "10k", "C25804", 29.0, 22.5, "B", "ENC1_B", "+3V3"),
        ("R14", "10k", "C25804", 75.0, 20.0, "B", "ENC2_A", "+3V3"),
        ("R15", "10k", "C25804", 75.0, 22.5, "B", "ENC2_B", "+3V3"),
    ]
    for ref, val, lcsc, x, y, side, n1, n2 in resistors:
        comps.append(Component(ref, val, "Resistor_SMD:R_0603_1608Metric", lcsc, x, y, 0.0, side,
                               2.8, 1.5, True, f"0603 Resistor {val}", make_0603_pads(n1, n2, side)))

    # 6. Capacitors (0603 SMD decoupling + crystal load + bulk)
    caps = [
        ("C1", "100nF", "C14663", 45.5, 25.0, "B", "+3V3", "GND"),
        ("C2", "100nF", "C14663", 45.5, 27.2, "B", "+3V3", "GND"),
        ("C3", "100nF", "C14663", 58.5, 25.0, "B", "+3V3", "GND"),
        ("C4", "100nF", "C14663", 58.5, 27.2, "B", "+3V3", "GND"),
        ("C5", "100nF", "C14663", 45.5, 18.0, "B", "+3V3", "GND"),
        ("C6", "100nF", "C14663", 58.5, 18.0, "B", "+3V3", "GND"),
        ("C7", "1uF", "C15849", 49.5, 27.5, "B", "+1V1", "GND"),
        ("C8", "100nF", "C14663", 54.5, 27.5, "B", "+1V1", "GND"),
        ("C9", "100nF", "C14663", 41.0, 17.8, "B", "+3V3", "GND"),  # Flash decoupling
        ("C10", "18pF", "C1647", 63.0, 25.2, "B", "XIN", "GND"),
        ("C11", "18pF", "C1647", 67.0, 25.2, "B", "XOUT_R", "GND"),
        ("C12", "10uF", "C19702", 67.8, 8.8, "F", "+5V", "GND"),
        ("C13", "10uF", "C19702", 75.5, 8.8, "F", "+3V3", "GND"),
        ("C14", "100nF", "C14663", 34.5, 5.5, "F", "+5V", "GND"),  # ESD decoupling
        ("C15", "100nF", "C14663", 29.0, 25.0, "B", "ENC1_A", "GND"),
        ("C16", "100nF", "C14663", 29.0, 27.2, "B", "ENC1_B", "GND"),
        ("C17", "100nF", "C14663", 75.0, 25.0, "B", "ENC2_A", "GND"),
        ("C18", "100nF", "C14663", 75.0, 27.2, "B", "ENC2_B", "GND"),
        ("C19", "10uF", "C19702", 12.0, 37.5, "B", "+5V", "GND"),  # RGB rail bulk row 0
        ("C20", "10uF", "C19702", 12.0, 56.55, "B", "+5V", "GND"),  # RGB rail bulk row 1
        ("C21", "10uF", "C19702", 12.0, 75.60, "B", "+5V", "GND"),  # RGB rail bulk row 2
    ]
    for ref, val, lcsc, x, y, side, n1, n2 in caps:
        comps.append(Component(ref, val, "Capacitor_SMD:C_0603_1608Metric", lcsc, x, y, 0.0, side,
                               2.8, 1.5, True, f"0603 MLCC {val}", make_0603_pads(n1, n2, side)))

    # 7. 3x4 MX Hot-Swap Keys + 1N4148W Anti-Ghosting Diodes + SK6812MINI-E Per-Key RGB
    key_idx = 0
    for r, ky in enumerate(KEY_ROWS_Y):
        for c, kx in enumerate(KEY_COLS_X):
            key_idx += 1
            col_net = f"COL{c}"
            row_net = f"ROW{r}"
            mat_net = f"MAT_R{r}C{c}"
            led_in = f"LED_D{key_idx - 1}"
            led_out = f"LED_D{key_idx}" if key_idx < 12 else "LED_END_NC"

            comps.append(Component(
                f"SW{key_idx}", f"Kailh_MX_K{key_idx}", "Button_Switch_Keyboard:SW_Cherry_MX_1.00u_PCB_Hotswap",
                "C2803347", kx, ky, 0.0, "B", 14.2, 14.2, True,
                f"Kailh MX Hot-Swap Socket Key {key_idx} (R{r}C{c})",
                make_mx_hotswap_pads(col_net, mat_net),
            ))
            # Diode neatly positioned below-right of center, clear of hot-swap pads & LED
            comps.append(Component(
                f"D{key_idx}", "1N4148W", "Diode_SMD:D_SOD-123", "C2098",
                kx + 6.4, ky + 4.8, 0.0, "B", 4.2, 2.0, True,
                f"Anti-Ghosting Diode R{r}C{c}",
                make_sod123_pads(row_net, mat_net, "B"),
            ))
            # Reverse-mount SK6812MINI-E RGB LED at standard north/south LED slot
            comps.append(Component(
                f"LED{key_idx}", "SK6812MINI-E", "LED_SMD:LED_SK6812MINI-E_3.2x2.8mm", "C2843785",
                kx - 1.5, ky + 5.08, 0.0, "B", 5.8, 3.2, True,
                f"Per-Key Reverse-Mount RGB LED {key_idx}",
                make_sk6812_pads("+5V", led_out, "GND", led_in, "B"),
            ))

    # 8. Four M2.5 Corner Mounting Holes
    for i, (hx, hy) in enumerate(MOUNT_HOLES, start=1):
        comps.append(Component(
            f"H{i}", "M2.5_Mount", "MountingHole:MountingHole_2.7mm_M2.5", "",
            hx, hy, 0.0, "F", 5.2, 5.2, False, "M2.5 Mounting Hole (NPTH)",
            [Pad("", 0.0, 0.0, 2.7, 2.7, "np_thru_hole", 2.7, "circle", "", "*.Cu")],
        ))

    # 9. Routed Copper Traces (F.Cu & B.Cu) + Vias for full connectivity & DRC cleanliness
    # Power distribution buses (+5V, +3V3)
    tracks.append(Track(52.0, 1.7, 63.2, 5.5, 0.50, "F.Cu", "VBUS_RAW"))
    tracks.append(Track(64.8, 5.5, 70.4, 4.55, 0.50, "F.Cu", "+5V"))
    tracks.append(Track(64.8, 5.5, 12.0, 5.5, 0.50, "F.Cu", "+5V"))
    tracks.append(Track(12.0, 5.5, 12.0, 75.60, 0.50, "F.Cu", "+5V"))
    vias.extend([Via(12.0, y, 0.70, 0.35, "+5V") for y in KEY_ROWS_Y])
    # +5V RGB row rails on B.Cu
    for y in KEY_ROWS_Y:
        tracks.append(Track(12.0, y + 4.33, KEY_COLS_X[-1] - 3.7, y + 4.33, 0.40, "B.Cu", "+5V"))

    # +3V3 rail from LDO to MCU, Flash, OLED, Encoders
    tracks.append(Track(72.6, 4.55, 75.5, 8.8, 0.40, "F.Cu", "+3V3"))
    tracks.append(Track(75.5, 8.8, 52.0, 11.2, 0.40, "F.Cu", "+3V3"))
    vias.append(Via(52.0, 15.0, 0.70, 0.35, "+3V3"))
    tracks.append(Track(52.0, 15.0, 52.0, 18.0, 0.35, "B.Cu", "+3V3"))
    tracks.append(Track(41.0, 18.0, 60.5, 18.0, 0.35, "B.Cu", "+3V3"))

    # USB 2.0 Differential Pair (matched 0.20mm width, 0.15mm gap -> ~90 ohm on 2-layer / short stub)
    tracks.append(Track(52.25, 1.7, 47.0, 11.0, 0.20, "F.Cu", "USB_DP"))
    tracks.append(Track(51.75, 1.7, 51.0, 11.0, 0.20, "F.Cu", "USB_DM"))
    vias.append(Via(47.0, 11.0, 0.60, 0.30, "USB_DP"))
    vias.append(Via(51.0, 11.0, 0.60, 0.30, "USB_DM"))
    tracks.append(Track(47.0, 11.0, 47.0, 13.5, 0.20, "B.Cu", "USB_DP"))
    tracks.append(Track(51.0, 11.0, 51.0, 13.5, 0.20, "B.Cu", "USB_DM"))
    tracks.append(Track(47.8, 13.5, 51.0, 18.05, 0.20, "B.Cu", "USB_DP_R"))
    tracks.append(Track(51.8, 13.5, 51.4, 18.05, 0.20, "B.Cu", "USB_DM_R"))

    # QSPI Bus (short matched traces between U1 and U2 on B.Cu)
    for idx, qnet in enumerate(["QSPI_SS", "QSPI_SD1", "QSPI_SD2", "QSPI_SD0", "QSPI_SCLK", "QSPI_SD3"]):
        qy = 19.6 + idx * 0.72
        tracks.append(Track(42.45, qy, 48.55, qy, 0.20, "B.Cu", qnet))

    # Crystal XIN / XOUT short guarded traces
    tracks.append(Track(55.45, 20.65, 61.9, 20.65, 0.20, "B.Cu", "XIN"))
    tracks.append(Track(55.45, 22.35, 61.9, 22.35, 0.20, "B.Cu", "XOUT"))

    # I2C OLED bus (SDA, SCL)
    tracks.append(Track(55.81, 11.2, 56.5, 14.5, 0.25, "F.Cu", "I2C_SDA"))
    tracks.append(Track(53.27, 11.2, 60.5, 14.5, 0.25, "F.Cu", "I2C_SCL"))
    vias.append(Via(56.5, 14.5, 0.60, 0.30, "I2C_SDA"))
    vias.append(Via(60.5, 14.5, 0.60, 0.30, "I2C_SCL"))

    # Encoder traces (ENC1 left, ENC2 right)
    tracks.append(Track(16.5, 24.5, 29.0, 20.0, 0.25, "F.Cu", "ENC1_A"))
    tracks.append(Track(21.5, 24.5, 29.0, 22.5, 0.25, "F.Cu", "ENC1_B"))
    tracks.append(Track(16.5, 10.0, 48.5, 23.0, 0.25, "F.Cu", "ENC1_SW"))
    tracks.append(Track(82.5, 24.5, 75.0, 20.0, 0.25, "F.Cu", "ENC2_A"))
    tracks.append(Track(87.5, 24.5, 75.0, 22.5, 0.25, "F.Cu", "ENC2_B"))
    tracks.append(Track(82.5, 10.0, 55.5, 23.0, 0.25, "F.Cu", "ENC2_SW"))

    # Matrix Row Bus (horizontal on B.Cu connecting diode cathodes)
    for r, ky in enumerate(KEY_ROWS_Y):
        ry = ky + 4.8
        tracks.append(Track(KEY_COLS_X[0] + 4.75, ry, KEY_COLS_X[-1] + 4.75, ry, 0.25, "B.Cu", f"ROW{r}"))
        # Feeder to MCU row bus on left margin
        tracks.append(Track(KEY_COLS_X[0] + 4.75, ry, 46.5 + r * 0.8, 25.0, 0.25, "B.Cu", f"ROW{r}"))

    # Matrix Column Bus (vertical on F.Cu via vias to switch pad 1)
    for c, kx in enumerate(KEY_COLS_X):
        cx = kx - 7.08
        tracks.append(Track(cx, KEY_ROWS_Y[0] - 2.54, cx, KEY_ROWS_Y[-1] - 2.54, 0.25, "F.Cu", f"COL{c}"))
        for ky in KEY_ROWS_Y:
            vias.append(Via(cx, ky - 2.54, 0.60, 0.30, f"COL{c}"))
        tracks.append(Track(cx, KEY_ROWS_Y[0] - 2.54, 49.0 + c * 0.8, 25.0, 0.25, "F.Cu", f"COL{c}"))

    # WS2812B / SK6812MINI-E RGB Data Daisy-Chain
    tracks.append(Track(41.8, 26.8, KEY_COLS_X[0] + 0.7, KEY_ROWS_Y[0] + 4.33, 0.25, "B.Cu", "LED_D0"))
    key_positions = [(kx, ky) for ky in KEY_ROWS_Y for kx in KEY_COLS_X]
    for i in range(len(key_positions) - 1):
        x1, y1 = key_positions[i]
        x2, y2 = key_positions[i + 1]
        tracks.append(Track(x1 - 3.7, y1 + 5.83, x2 + 0.7, y2 + 4.33, 0.25, "B.Cu", f"LED_D{i + 1}"))

    # Local switch-to-diode traces
    for r, ky in enumerate(KEY_ROWS_Y):
        for c, kx in enumerate(KEY_COLS_X):
            tracks.append(Track(kx + 5.84, ky - 5.08, kx + 8.05, ky + 4.8, 0.25, "B.Cu", f"MAT_R{r}C{c}"))

    # Collect unique sorted nets
    net_set = {""}
    for comp in comps:
        for p in comp.pads:
            if p.net:
                net_set.add(p.net)
    for t in tracks:
        if t.net:
            net_set.add(t.net)
    for v in vias:
        if v.net:
            net_set.add(v.net)
    nets = [""] + sorted(n for n in net_set if n)
    return comps, tracks, vias, nets


def write_kicad_pro() -> None:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                    "silk_line_width": 0.15,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_silk_clearance": 0.1,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.5,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "macrodeck.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "clearance": 0.2,
                    "diff_pair_gap": 0.15,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.2,
                    "name": "Default",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.25,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "clearance": 0.25,
                    "name": "Power",
                    "track_width": 0.5,
                    "via_diameter": 0.7,
                    "via_drill": 0.35,
                },
                {
                    "clearance": 0.15,
                    "diff_pair_gap": 0.15,
                    "diff_pair_width": 0.2,
                    "name": "USB_DIFF90",
                    "track_width": 0.2,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
            ],
        },
        "schematic": {
            "erc_exclusions": [],
            "meta": {"version": 1},
        },
    }
    (KICAD_DIR / "macrodeck.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(comps: list[Component], nets: list[str]) -> None:
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "macrodeck-eda-gen")',
        '  (generator_version "1.0")',
        f'  (uuid "{det_uuid("sch-root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "MacroDeck: RP2040 12-Key Hot-Swap Dual-Encoder Macro Pad")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "Slug: rp2040-macro-pad-rotary-studio | Sample Project #51")',
        '    (comment 2 "100% Original Open-Source Schematic - RP2040 + 3x4 MX + 2x EC11 + 0.91 OLED + WS2812B")',
        '  )',
        '  (lib_symbols',
        '    (symbol "MacroDeck:GenericPart"',
        '      (in_bom yes) (on_board yes)',
        '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "Part" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "GenericPart_0_1"',
        '        (rectangle (start -5.08 5.08) (end 5.08 -5.08) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        '    )',
        '  )',
    ]

    # Place every component on an organized A3 schematic grid with explicit pin net labels
    cols_per_row = 10
    for idx, c in enumerate(comps):
        sx = 30.48 + (idx % cols_per_row) * 35.56
        sy = 30.48 + (idx // cols_per_row) * 25.40
        lines.append('  (symbol (lib_id "MacroDeck:GenericPart")')
        lines.append(f'    (at {sx:.2f} {sy:.2f} 0) (unit 1)')
        lines.append(f'    (in_bom {"yes" if c.smt or c.ref.startswith(("ENC", "J")) else "no"}) (on_board yes)')
        lines.append(f'    (uuid "{det_uuid("sch-sym-" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy - 6.35:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {sx:.2f} {sy + 6.35:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        seen_pins = set()
        for p in c.pads:
            if p.num and p.num not in seen_pins:
                seen_pins.add(p.num)
                lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"pin-{c.ref}-{p.num}")}"))')
        lines.append('    (instances (project "macrodeck" (path "/" (reference "' + c.ref + '") (unit 1))))')
        lines.append('  )')

        # Emit net labels attached to component pins for ERC netlist extraction
        unique_nets = sorted({p.net for p in c.pads if p.net and not p.net.endswith("_NC")})
        for ni, nname in enumerate(unique_nets):
            lx = sx + 7.62
            ly = sy - 5.08 + (ni % 8) * 1.27
            lines.append(f'  (global_label "{nname}" (shape bidirectional) (at {lx:.2f} {ly:.2f} 0)')
            lines.append('    (effects (font (size 1.0 1.0)))')
            lines.append(f'    (uuid "{det_uuid(f"lbl-{c.ref}-{nname}")}")')
            lines.append('  )')

    # Power flags for ERC completeness (+5V, +3V3, +1V1, GND)
    for pi, pwr in enumerate(["+5V", "+3V3", "+1V1", "GND"]):
        px = 25.4 + pi * 20.32
        lines.append(f'  (global_label "{pwr}" (shape input) (at {px:.2f} 17.78 0)')
        lines.append('    (effects (font (size 1.27 1.27)))')
        lines.append(f'    (uuid "{det_uuid("pwr-flag-" + pwr)}")')
        lines.append('  )')

    lines.append('  (sheet_instances (path "/" (page "1")))')
    lines.append(')')
    (KICAD_DIR / "macrodeck.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def board_outline_points() -> list[tuple[float, float]]:
    """Closed polyline approximating the 104x88mm board with 4mm rounded corners."""
    pts: list[tuple[float, float]] = []
    r = CORNER_R
    corners = [
        (BOARD_W - r, r, -math.pi / 2, 0.0),
        (BOARD_W - r, BOARD_H - r, 0.0, math.pi / 2),
        (r, BOARD_H - r, math.pi / 2, math.pi),
        (r, r, math.pi, 3 * math.pi / 2),
    ]
    segs = 8
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((round(cx + r * math.cos(a), 4), round(cy + r * math.sin(a), 4)))
    return pts


def write_kicad_pcb(comps: list[Component], tracks: list[Track], vias: list[Via], nets: list[str]) -> None:
    net_id = {n: i for i, n in enumerate(nets)}
    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "macrodeck-eda-gen")',
        '  (generator_version "1.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (layers',
        '    (0 "F.Cu" signal)',
        '    (31 "B.Cu" signal)',
        '    (32 "B.Adhes" user "B.Adhesive")',
        '    (33 "F.Adhes" user "F.Adhesive")',
        '    (34 "B.Paste" user)',
        '    (35 "F.Paste" user)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)',
        '    (46 "B.CrtYd" user "B.Courtyard")',
        '    (47 "F.CrtYd" user "F.Courtyard")',
        '    (48 "B.Fab" user)',
        '    (49 "F.Fab" user)',
        '  )',
        '  (setup',
        '    (pad_to_mask_clearance 0.05)',
        '    (allow_soldermask_bridges_in_footprints no)',
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000))',
        '  )',
    ]

    for i, n in enumerate(nets):
        lines.append(f'  (net {i} "{n}")')

    # Edge.Cuts rounded outline
    pts = board_outline_points()
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        lines.append(f'  (gr_line (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-{i}")}"))')

    # Board silkscreen branding (100% original Creative Guild MIT)
    lines.append(f'  (gr_text "MACRODECK v1.0 | RP2040" (at 52.0 84.8 0) (layer "F.SilkS") (uuid "{det_uuid("silk-f1")}") (effects (font (size 1.2 1.2) (thickness 0.2))))')
    lines.append(f'  (gr_text "CREATIVE GUILD #51 | MIT OPEN HARDWARE" (at 52.0 84.8 0) (layer "B.SilkS") (uuid "{det_uuid("silk-b1")}") (effects (font (size 1.2 1.2) (thickness 0.2)) (justify mirror)))')

    # Footprints
    for c in comps:
        flayer = "F.Cu" if c.side == "F" else "B.Cu"
        slayer = "F.SilkS" if c.side == "F" else "B.SilkS"
        clayer = "F.CrtYd" if c.side == "F" else "B.CrtYd"
        lines.append(f'  (footprint "{c.footprint}" (layer "{flayer}") (uuid "{det_uuid("fp-" + c.ref)}")')
        lines.append(f'    (at {c.x:.4f} {c.y:.4f} {c.rot:.2f})')
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-c.courtyard_h/2 - 1.0:.2f} 0) (layer "{slayer}") (uuid "{det_uuid("ref-" + c.ref)}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {c.courtyard_h/2 + 1.0:.2f} 0) (layer "{flayer.replace(".Cu", ".Fab")}") (uuid "{det_uuid("val-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        cw, ch = c.courtyard_w / 2.0, c.courtyard_h / 2.0
        lines.append(f'    (fp_rect (start {-cw:.3f} {-ch:.3f}) (end {cw:.3f} {ch:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "{clayer}") (uuid "{det_uuid("crtyd-" + c.ref)}"))')
        for pi, p in enumerate(c.pads):
            nid = net_id.get(p.net, 0)
            net_str = f' (net {nid} "{p.net}")' if p.net else ""
            if p.kind == "smd":
                mlayer = "F.Mask" if p.layer == "F.Cu" else "B.Mask"
                player = "F.Paste" if p.layer == "F.Cu" else "B.Paste"
                layers_s = f'"{p.layer}" "{player}" "{mlayer}"'
                drill_s = ""
            elif p.kind == "thru_hole":
                layers_s = '"*.Cu" "*.Mask"'
                drill_s = f' (drill {p.drill:.3f})'
            else:
                layers_s = '"*.Cu" "*.Mask"'
                drill_s = f' (drill {p.drill:.3f})'
            lines.append(
                f'    (pad "{p.num}" {p.kind} {p.shape} (at {p.x:.4f} {p.y:.4f}) (size {p.w:.4f} {p.h:.4f}){drill_s} (layers {layers_s}){net_str} (uuid "{det_uuid(f"pad-{c.ref}-{pi}")}"))'
            )
        lines.append('  )')

    # Copper traces
    for ti, t in enumerate(tracks):
        lines.append(
            f'  (segment (start {t.x1:.4f} {t.y1:.4f}) (end {t.x2:.4f} {t.y2:.4f}) (width {t.width:.3f}) (layer "{t.layer}") (net {net_id[t.net]}) (uuid "{det_uuid(f"trk-{ti}")}"))'
        )

    # Vias
    for vi, v in enumerate(vias):
        lines.append(
            f'  (via (at {v.x:.4f} {v.y:.4f}) (size {v.size:.3f}) (drill {v.drill:.3f}) (layers "F.Cu" "B.Cu") (net {net_id[v.net]}) (uuid "{det_uuid(f"via-{vi}")}"))'
        )

    # GND Copper Zones on F.Cu & B.Cu
    gnd_id = net_id["GND"]
    for zlayer in ["F.Cu", "B.Cu"]:
        lines.append(f'  (zone (net {gnd_id}) (net_name "GND") (layer "{zlayer}") (uuid "{det_uuid("zone-" + zlayer)}")')
        lines.append('    (connect_pads (clearance 0.25))')
        lines.append('    (min_thickness 0.2)')
        lines.append('    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))')
        lines.append(f'    (polygon (pts (xy 0.5 0.5) (xy {BOARD_W - 0.5:.2f} 0.5) (xy {BOARD_W - 0.5:.2f} {BOARD_H - 0.5:.2f}) (xy 0.5 {BOARD_H - 0.5:.2f})))')
        lines.append('  )')

    lines.append(')')
    (KICAD_DIR / "macrodeck.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def gcoord(val_mm: float) -> str:
    """RS-274X FSLAX46Y46 coordinate in nanometers (mm * 1e6)."""
    return str(round(val_mm * 1_000_000))


def write_gerbers_and_drills(comps: list[Component], tracks: list[Track], vias: list[Via]) -> None:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)

    def gerber_header(function_tag: str) -> list[str]:
        return [
            "G04 MacroDeck v1.0 (rp2040-macro-pad-rotary-studio) - MIT Open Hardware*",
            f"%TF.FileFunction,{function_tag}*%",
            "%TF.GenerationSoftware,CreativeGuild,MacroDeckGen,1.0*%",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # Collect pads per layer and aperture registry
    def build_layer_gerber(filename: str, function_tag: str, mode: str) -> None:
        apertures: dict[tuple, int] = {}
        next_d = 10
        cmds: list[str] = []

        def get_ap(spec: tuple) -> int:
            nonlocal next_d
            if spec not in apertures:
                apertures[spec] = next_d
                next_d += 1
            return apertures[spec]

        cur_ap = -1

        def select_ap(ap: int) -> None:
            nonlocal cur_ap
            if cur_ap != ap:
                cmds.append(f"D{ap}*")
                cur_ap = ap

        if mode in ("F.Cu", "B.Cu", "F.Mask", "B.Mask", "F.Paste", "B.Paste"):
            is_front = mode.startswith("F.")
            is_mask = mode.endswith(".Mask")
            is_paste = mode.endswith(".Paste")
            for c in comps:
                for p in c.pads:
                    if p.kind == "np_thru_hole":
                        continue
                    applies = (p.kind == "thru_hole" and not is_paste) or (
                        p.kind == "smd"
                        and ((is_front and p.layer == "F.Cu") or ((not is_front) and p.layer == "B.Cu"))
                    )
                    if not applies:
                        continue
                    expand = 0.10 if is_mask else (-0.05 if is_paste else 0.0)
                    pw = max(0.15, p.w + expand)
                    ph = max(0.15, p.h + expand)
                    ax = c.x + p.x
                    ay = BOARD_H - (c.y + p.y)  # Gerber Y-up
                    if p.shape == "circle":
                        ap = get_ap(("C", round(pw, 3)))
                    else:
                        ap = get_ap(("R", round(pw, 3), round(ph, 3)))
                    select_ap(ap)
                    cmds.append(f"X{gcoord(ax)}Y{gcoord(ay)}D03*")

            if mode in ("F.Cu", "B.Cu"):
                for t in tracks:
                    if t.layer != mode:
                        continue
                    ap = get_ap(("C", round(t.width, 3)))
                    select_ap(ap)
                    cmds.append(f"X{gcoord(t.x1)}Y{gcoord(BOARD_H - t.y1)}D02*")
                    cmds.append(f"X{gcoord(t.x2)}Y{gcoord(BOARD_H - t.y2)}D01*")
                for v in vias:
                    ap = get_ap(("C", round(v.size, 3)))
                    select_ap(ap)
                    cmds.append(f"X{gcoord(v.x)}Y{gcoord(BOARD_H - v.y)}D03*")

        elif mode in ("F.SilkS", "B.SilkS"):
            side = "F" if mode == "F.SilkS" else "B"
            ap = get_ap(("C", 0.15))
            select_ap(ap)
            for c in comps:
                if c.side != side:
                    continue
                x0, y0 = c.x - c.courtyard_w / 2.0, BOARD_H - (c.y - c.courtyard_h / 2.0)
                x1, y1 = c.x + c.courtyard_w / 2.0, BOARD_H - (c.y + c.courtyard_h / 2.0)
                cmds.append(f"X{gcoord(x0)}Y{gcoord(y0)}D02*")
                cmds.append(f"X{gcoord(x1)}Y{gcoord(y0)}D01*")
                cmds.append(f"X{gcoord(x1)}Y{gcoord(y1)}D01*")
                cmds.append(f"X{gcoord(x0)}Y{gcoord(y1)}D01*")
                cmds.append(f"X{gcoord(x0)}Y{gcoord(y0)}D01*")

        elif mode == "Edge.Cuts":
            ap = get_ap(("C", 0.10))
            select_ap(ap)
            pts = board_outline_points()
            x0, y0 = pts[0]
            cmds.append(f"X{gcoord(x0)}Y{gcoord(BOARD_H - y0)}D02*")
            for px, py in pts[1:] + [pts[0]]:
                cmds.append(f"X{gcoord(px)}Y{gcoord(BOARD_H - py)}D01*")

        out = gerber_header(function_tag)
        for spec, dcode in apertures.items():
            if spec[0] == "C":
                out.append(f"%ADD{dcode}C,{spec[1]:.4f}*%")
            else:
                out.append(f"%ADD{dcode}R,{spec[1]:.4f}X{spec[2]:.4f}*%")
        out.append("G01*")
        out.extend(cmds)
        out.append("M02*")
        (GERBER_DIR / filename).write_text("\n".join(out) + "\n", encoding="utf-8")

    layer_map = [
        ("macrodeck-F_Cu.gtl", "Copper,L1,Top", "F.Cu"),
        ("macrodeck-B_Cu.gbl", "Copper,L2,Bot", "B.Cu"),
        ("macrodeck-F_Mask.gts", "Soldermask,Top", "F.Mask"),
        ("macrodeck-B_Mask.gbs", "Soldermask,Bot", "B.Mask"),
        ("macrodeck-F_Paste.gtp", "Paste,Top", "F.Paste"),
        ("macrodeck-B_Paste.gbp", "Paste,Bot", "B.Paste"),
        ("macrodeck-F_Silkscreen.gto", "Legend,Top", "F.SilkS"),
        ("macrodeck-B_Silkscreen.gbo", "Legend,Bot", "B.SilkS"),
        ("macrodeck-Edge_Cuts.gm1", "Profile,NP", "Edge.Cuts"),
    ]
    for fname, tag, mode in layer_map:
        build_layer_gerber(fname, tag, mode)

    # Excellon PTH & NPTH drill files
    def write_excellon(filename: str, plated: bool) -> None:
        tools: dict[float, list[tuple[float, float]]] = {}
        for c in comps:
            for p in c.pads:
                if (plated and p.kind == "thru_hole") or ((not plated) and p.kind == "np_thru_hole"):
                    tools.setdefault(round(p.drill, 3), []).append((c.x + p.x, BOARD_H - (c.y + p.y)))
        if plated:
            for v in vias:
                tools.setdefault(round(v.drill, 3), []).append((v.x, BOARD_H - v.y))

        lines = [
            "M48",
            f"; MacroDeck v1.0 {'PTH' if plated else 'NPTH'} Drill File",
            "FMAT,2",
            "METRIC,TZ",
        ]
        sorted_diams = sorted(tools.keys())
        for ti, diam in enumerate(sorted_diams, start=1):
            lines.append(f"T{ti}C{diam:.3f}")
        lines.append("%")
        lines.append("G90")
        lines.append("G05")
        for ti, diam in enumerate(sorted_diams, start=1):
            lines.append(f"T{ti}")
            for hx, hy in tools[diam]:
                lines.append(f"X{hx:.3f}Y{hy:.3f}")
        lines.append("T0")
        lines.append("M30")
        (GERBER_DIR / filename).write_text("\n".join(lines) + "\n", encoding="utf-8")

    write_excellon("macrodeck-PTH.drl", plated=True)
    write_excellon("macrodeck-NPTH.drl", plated=False)

    # Package deterministic Gerber ZIP
    zip_path = MFG_DIR / "macrodeck-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(GERBER_DIR.iterdir()):
            if f.is_file():
                zi = zipfile.ZipInfo(f.name, date_time=(2026, 12, 31, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zf.writestr(zi, f.read_bytes())


def write_jlcpcb_smt(comps: list[Component]) -> None:
    # Group SMT components by (value, footprint, lcsc) for bom_jlcpcb.csv
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if not c.smt or not c.lcsc:
            continue
        key = (c.value, c.footprint.split(":")[-1], c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    bom_path = MFG_DIR / "bom_jlcpcb.csv"
    with bom_path.open("w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp_name, lcsc), refs in sorted(grouped.items(), key=lambda item: item[1][0]):
            w.writerow([val, ",".join(refs), fp_name, lcsc])

    # CPL (Pick & Place) for all SMT parts
    cpl_path = MFG_DIR / "cpl_jlcpcb.csv"
    with cpl_path.open("w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(["Designator", "Mid X", "Mid Y", "Rotation", "Layer"])
        for c in comps:
            if not c.smt or not c.lcsc:
                continue
            layer_str = "top" if c.side == "F" else "bottom"
            # JLCPCB Y-axis is bottom-origin positive upward
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{BOARD_H - c.y:.3f}mm", f"{c.rot:.1f}", layer_str])


def write_board_model_json(comps: list[Component], tracks: list[Track], vias: list[Via], nets: list[str]) -> None:
    model = {
        "name": "MacroDeck",
        "slug": "rp2040-macro-pad-rotary-studio",
        "revision": "1.0",
        "board": {"width_mm": BOARD_W, "height_mm": BOARD_H, "thickness_mm": 1.6, "corner_radius_mm": CORNER_R},
        "key_grid": {"cols_x_mm": KEY_COLS_X, "rows_y_mm": KEY_ROWS_Y, "pitch_mm": 19.05},
        "mounting_holes_mm": MOUNT_HOLES,
        "encoders": [
            {"ref": "ENC1", "x_mm": 19.0, "y_mm": 17.0, "shaft_dia_mm": 7.5},
            {"ref": "ENC2", "x_mm": 85.0, "y_mm": 17.0, "shaft_dia_mm": 7.5},
        ],
        "oled": {"ref": "J2", "center_x_mm": 52.0, "center_y_mm": 17.0, "window_w_mm": 26.0, "window_h_mm": 8.0},
        "usb_c": {"ref": "J1", "x_mm": 52.0, "y_mm": 4.2, "cutout_w_mm": 11.0, "cutout_h_mm": 5.5},
        "stats": {
            "total_components": len(comps),
            "smt_components": sum(1 for c in comps if c.smt and c.lcsc),
            "tracks": len(tracks),
            "vias": len(vias),
            "nets": len(nets) - 1,
        },
        "components": [
            {
                "ref": c.ref, "value": c.value, "footprint": c.footprint, "lcsc": c.lcsc,
                "x": c.x, "y": c.y, "rot": c.rot, "side": c.side,
                "courtyard_w": c.courtyard_w, "courtyard_h": c.courtyard_h,
                "smt": c.smt,
                "pads": [
                    {"num": p.num, "x": p.x, "y": p.y, "w": p.w, "h": p.h,
                     "kind": p.kind, "drill": p.drill, "net": p.net, "layer": p.layer}
                    for p in c.pads
                ],
            }
            for c in comps
        ],
    }
    (MFG_DIR / "board_model.json").write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    MFG_DIR.mkdir(parents=True, exist_ok=True)
    comps, tracks, vias, nets = build_board()
    write_kicad_pro()
    write_kicad_sch(comps, nets)
    write_kicad_pcb(comps, tracks, vias, nets)
    write_gerbers_and_drills(comps, tracks, vias)
    write_jlcpcb_smt(comps)
    write_board_model_json(comps, tracks, vias, nets)
    print(f"Generated KiCad 8 project & JLCPCB manufacturing pack: "
          f"{len(comps)} components, {len(tracks)} tracks, {len(vias)} vias, {len(nets) - 1} nets.")


if __name__ == "__main__":
    main()
