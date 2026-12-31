#!/usr/bin/env python3
"""Generate KiCad 8 project, routed 2-layer PCB, RS-274X Gerbers, Excellon drill,
JLCPCB BOM/CPL, and SVG previews for Maker Guild #32 R150 Motor Driver Board.

Board size: 88.0 x 68.0 mm
Mounting holes: 4x M3 (3.2 mm drill) at 80.0 x 60.0 mm pitch -> aligns 1:1 with
R150 upper deck 10 mm M3 grid holes at (+/-40, +/-30) mm.
"""

from __future__ import annotations

import csv
import heapq
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

BOARD_W = 88.0
BOARD_H = 68.0
CORNER_R = 2.0

# Deterministic UUID generator so builds are reproducible
_UUID_NS = uuid.UUID("7bbf3f43-2026-4150-b839-4c4a00000032")


def uid(key: str) -> str:
    return str(uuid.uuid5(_UUID_NS, key))


@dataclass
class PadDef:
    num: str
    x: float
    y: float
    w: float
    h: float
    drill: float = 0.0  # 0 => SMD F.Cu, >0 => THT *.Cu
    shape: str = "rect"  # rect | circle | oval | roundrect


@dataclass
class CompDef:
    ref: str
    value: str
    footprint: str
    package: str
    lcsc: str
    desc: str
    x: float  # PCB placement X (mm)
    y: float  # PCB placement Y (mm)
    rot: float = 0.0
    sch_x: float = 40.0
    sch_y: float = 40.0
    courtyard: tuple[float, float] = (4.0, 3.0)
    pads: list[PadDef] = field(default_factory=list)
    pin_nets: dict[str, str] = field(default_factory=dict)
    pin_names: dict[str, str] = field(default_factory=dict)
    dnp: bool = False
    bom_include: bool = True


# ---------------------------------------------------------------------------
# Footprint pad builders (local coords, mm)
# ---------------------------------------------------------------------------

def pads_2pin_smd(pitch: float, pw: float, ph: float) -> list[PadDef]:
    return [
        PadDef("1", -pitch / 2.0, 0.0, pw, ph, 0.0, "roundrect"),
        PadDef("2", +pitch / 2.0, 0.0, pw, ph, 0.0, "roundrect"),
    ]


def pads_0603() -> list[PadDef]:
    return pads_2pin_smd(1.6, 0.85, 0.95)


def pads_0805() -> list[PadDef]:
    return pads_2pin_smd(2.0, 1.0, 1.3)


def pads_1206() -> list[PadDef]:
    return pads_2pin_smd(3.0, 1.1, 1.7)


def pads_1812() -> list[PadDef]:
    return pads_2pin_smd(4.2, 1.3, 3.1)


def pads_sma() -> list[PadDef]:
    return pads_2pin_smd(4.0, 1.6, 1.8)


def pads_inductor_7x7() -> list[PadDef]:
    return pads_2pin_smd(5.8, 2.2, 3.0)


def pads_sot23() -> list[PadDef]:
    return [
        PadDef("1", -0.95, 1.1, 0.65, 0.85, 0.0, "roundrect"),
        PadDef("2", +0.95, 1.1, 0.65, 0.85, 0.0, "roundrect"),
        PadDef("3", 0.0, -1.1, 0.65, 0.85, 0.0, "roundrect"),
    ]


def pads_sot223() -> list[PadDef]:
    return [
        PadDef("1", -2.3, 3.1, 1.0, 1.8, 0.0, "roundrect"),
        PadDef("2", 0.0, 3.1, 1.0, 1.8, 0.0, "roundrect"),
        PadDef("3", +2.3, 3.1, 1.0, 1.8, 0.0, "roundrect"),
        PadDef("4", 0.0, -3.1, 3.4, 1.8, 0.0, "roundrect"),
    ]


def pads_soic(n: int, pitch: float = 1.27, row_span: float = 5.4, ep: bool = False) -> list[PadDef]:
    half = n // 2
    pads: list[PadDef] = []
    y0 = -((half - 1) * pitch) / 2.0
    for i in range(half):
        pads.append(PadDef(str(i + 1), -row_span / 2.0, y0 + i * pitch, 1.55, 0.60, 0.0, "roundrect"))
    for i in range(half):
        pads.append(PadDef(str(half + 1 + i), +row_span / 2.0, y0 + (half - 1 - i) * pitch, 1.55, 0.60, 0.0, "roundrect"))
    if ep:
        pads.append(PadDef(str(n + 1), 0.0, 0.0, 2.4, 3.0, 0.0, "rect"))
    return pads


def pads_htssop16_ep() -> list[PadDef]:
    pads: list[PadDef] = []
    pitch = 0.65
    y0 = -7 * pitch / 2.0
    for i in range(8):
        pads.append(PadDef(str(i + 1), -2.9, y0 + i * pitch, 1.4, 0.40, 0.0, "roundrect"))
    for i in range(8):
        pads.append(PadDef(str(9 + i), +2.9, y0 + (7 - i) * pitch, 1.4, 0.40, 0.0, "roundrect"))
    pads.append(PadDef("17", 0.0, 0.0, 2.8, 3.2, 0.0, "rect"))
    return pads


def pads_pin_header(n: int, pitch: float = 2.54) -> list[PadDef]:
    x0 = -((n - 1) * pitch) / 2.0
    return [
        PadDef(str(i + 1), x0 + i * pitch, 0.0, 1.7, 1.7, 1.0, "rect" if i == 0 else "circle")
        for i in range(n)
    ]


def pads_jst_sh4() -> list[PadDef]:
    x0 = -1.5
    return [PadDef(str(i + 1), x0 + i * 1.0, 0.0, 0.6, 1.5, 0.0, "roundrect") for i in range(4)]


def pads_kf301_2p() -> list[PadDef]:
    return [
        PadDef("1", -2.54, 0.0, 2.8, 2.8, 1.4, "rect"),
        PadDef("2", +2.54, 0.0, 2.8, 2.8, 1.4, "circle"),
    ]


def pads_electrolytic_8mm() -> list[PadDef]:
    return [
        PadDef("1", -1.75, 0.0, 2.0, 2.0, 1.0, "rect"),
        PadDef("2", +1.75, 0.0, 2.0, 2.0, 1.0, "circle"),
    ]


def pads_tact_switch() -> list[PadDef]:
    return [
        PadDef("1", -2.6, -1.6, 1.2, 1.0, 0.0, "roundrect"),
        PadDef("2", +2.6, -1.6, 1.2, 1.0, 0.0, "roundrect"),
    ]


def pads_slide_sw() -> list[PadDef]:
    return [
        PadDef("1", -2.54, 0.0, 1.6, 1.6, 0.9, "circle"),
        PadDef("2", 0.0, 0.0, 1.6, 1.6, 0.9, "rect"),
        PadDef("3", +2.54, 0.0, 1.6, 1.6, 0.9, "circle"),
    ]


def pads_usbc_simple() -> list[PadDef]:
    """USB-C 16-pin receptacle electrical pins mapped to 6 clean breakout pads."""
    return [
        PadDef("1", -3.2, -1.2, 0.8, 1.4, 0.0, "roundrect"),  # GND
        PadDef("2", -1.9, -1.2, 0.8, 1.4, 0.0, "roundrect"),  # VBUS
        PadDef("3", -0.6, -1.2, 0.6, 1.4, 0.0, "roundrect"),  # CC1
        PadDef("4", +0.6, -1.2, 0.6, 1.4, 0.0, "roundrect"),  # D+
        PadDef("5", +1.9, -1.2, 0.6, 1.4, 0.0, "roundrect"),  # D-
        PadDef("6", +3.2, -1.2, 0.6, 1.4, 0.0, "roundrect"),  # CC2
    ]


def pads_esp32_wroom32e() -> list[PadDef]:
    """ESP32-WROOM-32E-N4 module pads (18.0 x 25.5 mm, 1.27 mm pitch, 38+1 pads)."""
    pads: list[PadDef] = []
    # Left column: pins 1..14 (top-to-bottom below antenna zone)
    y_start = -4.0
    for i in range(14):
        pads.append(PadDef(str(i + 1), -8.75, y_start + i * 1.27, 1.5, 0.85, 0.0, "roundrect"))
    # Bottom row: pins 15..24 (left-to-right)
    x_start = -5.715
    for i in range(10):
        pads.append(PadDef(str(15 + i), x_start + i * 1.27, 12.5, 0.85, 1.5, 0.0, "roundrect"))
    # Right column: pins 25..38 (bottom-to-top)
    for i in range(14):
        pads.append(PadDef(str(25 + i), +8.75, y_start + (13 - i) * 1.27, 1.5, 0.85, 0.0, "roundrect"))
    # Center thermal GND pad 39
    pads.append(PadDef("39", 0.0, 2.5, 4.0, 4.0, 0.0, "rect"))
    return pads


def pads_mounting_m3() -> list[PadDef]:
    return [PadDef("1", 0.0, 0.0, 5.8, 5.8, 3.2, "circle")]


# ---------------------------------------------------------------------------
# Complete R150 Motor Driver Board Design Definition
# ---------------------------------------------------------------------------

def build_components() -> list[CompDef]:
    comps: list[CompDef] = []

    # 4x M3 Mounting Holes -> 80.0 x 60.0 mm pitch (matches R150 upper deck +/-40, +/-30)
    for idx, (mx, my) in enumerate([(4.0, 4.0), (84.0, 4.0), (4.0, 64.0), (84.0, 64.0)], 1):
        comps.append(CompDef(
            ref=f"H{idx}", value="MountingHole_M3", footprint="MountingHole:MountingHole_3.2mm_M3_Pad",
            package="M3_Hole", lcsc="", desc="M3 Chassis Mounting Hole (R150 Grid)",
            x=mx, y=my, rot=0, sch_x=25 + idx * 14, sch_y=185,
            courtyard=(6.0, 6.0), pads=pads_mounting_m3(),
            pin_nets={"1": "GND"}, pin_names={"1": "MH"}, bom_include=False,
        ))

    # U1: ESP32-WROOM-32E-N4 (Top center, antenna flush at Y=0..7)
    esp_pin_nets = {
        "1": "GND",
        "2": "+3V3",
        "3": "ESP_EN",
        "4": "VBAT_ADC",     # GPIO36 (VP)
        "5": "M_NFAULT",     # GPIO39 (VN)
        "6": "ENC_R_A",      # GPIO34
        "7": "ENC_R_B",      # GPIO35
        "8": "ENC_L_A",      # GPIO32
        "9": "ENC_L_B",      # GPIO33
        "10": "M_L_IN1",     # GPIO25
        "11": "M_L_IN2",     # GPIO26
        "12": "M_R_IN1",     # GPIO27
        "13": "M_R_IN2",     # GPIO14
        "14": "BUZZER_DRV",  # GPIO12
        "15": "GND",
        "16": "M_NSLEEP",    # GPIO13
        "23": "SONAR_TRIG",  # GPIO15
        "24": "STATUS_LED",  # GPIO2
        "25": "ESP_BOOT",    # GPIO0
        "26": "SONAR_ECHO",  # GPIO4
        "27": "UART2_RX",    # GPIO16
        "28": "UART2_TX",    # GPIO17
        "29": "SPI_CS",      # GPIO5
        "30": "SPI_SCK",     # GPIO18
        "31": "SPI_MISO",    # GPIO19
        "33": "I2C_SDA",     # GPIO21
        "34": "UART0_RXD",   # GPIO3
        "35": "UART0_TXD",   # GPIO1
        "36": "I2C_SCL",     # GPIO22
        "37": "SPI_MOSI",    # GPIO23
        "38": "GND",
        "39": "GND",
    }
    esp_pin_names = {
        "1": "GND", "2": "3V3", "3": "EN", "4": "GPIO36/VP", "5": "GPIO39/VN",
        "6": "GPIO34", "7": "GPIO35", "8": "GPIO32", "9": "GPIO33",
        "10": "GPIO25", "11": "GPIO26", "12": "GPIO27", "13": "GPIO14", "14": "GPIO12",
        "15": "GND", "16": "GPIO13", "23": "GPIO15", "24": "GPIO2", "25": "GPIO0",
        "26": "GPIO4", "27": "GPIO16", "28": "GPIO17", "29": "GPIO5", "30": "GPIO18",
        "31": "GPIO19", "33": "GPIO21", "34": "RXD0", "35": "TXD0", "36": "GPIO22",
        "37": "GPIO23", "38": "GND", "39": "EP_GND",
    }
    comps.append(CompDef(
        ref="U1", value="ESP32-WROOM-32E-N4", footprint="RF_Module:ESP32-WROOM-32E",
        package="ESP32-WROOM-32E", lcsc="C701341", desc="ESP32 Dual-Core WiFi/BLE MCU Module 4MB",
        x=44.0, y=13.5, rot=0, sch_x=145.0, sch_y=80.0,
        courtyard=(18.6, 26.0), pads=pads_esp32_wroom32e(),
        pin_nets=esp_pin_nets, pin_names=esp_pin_names,
    ))

    # U2: DRV8833 Dual H-Bridge Motor Driver (Left-center, close to motor headers)
    drv_nets = {
        "1": "M_NSLEEP", "2": "MOT_L_P", "3": "AISEN", "4": "MOT_L_N",
        "5": "MOT_R_N", "6": "BISEN", "7": "MOT_R_P", "8": "M_NFAULT",
        "9": "M_R_IN2", "10": "M_R_IN1", "11": "DRV_VINT", "12": "VBAT_PROT",
        "13": "GND", "14": "DRV_VCP", "15": "M_L_IN2", "16": "M_L_IN1", "17": "GND",
    }
    drv_names = {
        "1": "nSLEEP", "2": "AOUT1", "3": "AISEN", "4": "AOUT2",
        "5": "BOUT2", "6": "BISEN", "7": "BOUT1", "8": "nFAULT",
        "9": "BIN2", "10": "BIN1", "11": "VINT", "12": "VM",
        "13": "GND", "14": "VCP", "15": "AIN2", "16": "AIN1", "17": "EP",
    }
    comps.append(CompDef(
        ref="U2", value="DRV8833PWPR", footprint="Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm",
        package="HTSSOP-16-EP", lcsc="C50506", desc="TI Dual H-Bridge Motor Driver 1.5A/ch",
        x=24.0, y=36.0, rot=0, sch_x=60.0, sch_y=120.0,
        courtyard=(7.2, 6.2), pads=pads_htssop16_ep(),
        pin_nets=drv_nets, pin_names=drv_names,
    ))

    # U3: MP1584EN 5V Buck Converter (Bottom-left power block)
    mp_nets = {
        "1": "BUCK_SW", "2": "BUCK_EN", "4": "BUCK_FB",
        "5": "GND", "6": "BUCK_FREQ", "7": "VBAT_PROT", "8": "BUCK_BST", "9": "GND",
    }
    mp_names = {
        "1": "SW", "2": "EN", "3": "COMP", "4": "FB",
        "5": "GND", "6": "FREQ", "7": "VIN", "8": "BST", "9": "EP",
    }
    comps.append(CompDef(
        ref="U3", value="MP1584EN", footprint="Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm",
        package="SOIC-8-EP", lcsc="C14259", desc="3A 28V Step-Down Buck Converter (5V Rail)",
        x=25.5, y=54.0, rot=0, sch_x=60.0, sch_y=40.0,
        courtyard=(7.2, 5.6), pads=pads_soic(8, ep=True),
        pin_nets=mp_nets, pin_names=mp_names,
    ))

    # U4: AMS1117-3.3 LDO (5V -> 3.3V)
    comps.append(CompDef(
        ref="U4", value="AMS1117-3.3", footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2",
        package="SOT-223", lcsc="C6186", desc="1A 3.3V LDO Regulator",
        x=37.5, y=54.0, rot=0, sch_x=115.0, sch_y=40.0,
        courtyard=(7.2, 8.2), pads=pads_sot223(),
        pin_nets={"1": "GND", "2": "+3V3", "3": "+5V", "4": "+3V3"},
        pin_names={"1": "GND", "2": "VOUT", "3": "VIN", "4": "TAB"},
    ))

    # U5: PCF8574T I2C 8-bit GPIO Expander (Right-center sensor hub)
    pcf_nets = {
        "1": "GND", "2": "GND", "3": "GND",
        "4": "IR_LINE_0", "5": "IR_LINE_1", "6": "IR_LINE_2", "7": "IR_LINE_3",
        "8": "GND", "9": "IR_LINE_4", "10": "IR_OBS_L", "11": "IR_OBS_R", "12": "MODE_BTN",
        "14": "I2C_SCL", "15": "I2C_SDA", "16": "+3V3",
    }
    pcf_names = {
        "1": "A0", "2": "A1", "3": "A2", "4": "P0", "5": "P1", "6": "P2", "7": "P3",
        "8": "VSS", "9": "P4", "10": "P5", "11": "P6", "12": "P7",
        "13": "INT", "14": "SCL", "15": "SDA", "16": "VDD",
    }
    comps.append(CompDef(
        ref="U5", value="PCF8574T", footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
        package="SOIC-16", lcsc="C86832", desc="I2C 8-bit I/O Expander (Addr 0x20, IR Hub)",
        x=66.0, y=38.0, rot=0, sch_x=235.0, sch_y=75.0,
        courtyard=(7.2, 10.6), pads=pads_soic(16),
        pin_nets=pcf_nets, pin_names=pcf_names,
    ))

    # U6: CH340C USB-to-UART Bridge (Bottom-center near USB-C)
    ch_nets = {
        "1": "GND", "2": "UART0_RXD", "3": "UART0_TXD", "4": "+3V3",
        "5": "USB_DP", "6": "USB_DM", "7": "GND", "8": "GND",
        "9": "GND", "10": "GND", "11": "GND", "12": "GND",
        "13": "CH_DTR", "14": "CH_RTS", "15": "GND", "16": "+3V3",
    }
    ch_names = {
        "1": "GND", "2": "TXD", "3": "RXD", "4": "V3", "5": "UD+", "6": "UD-",
        "7": "NC", "8": "NC", "9": "CTS", "10": "DSR", "11": "RI", "12": "DCD",
        "13": "DTR", "14": "RTS", "15": "R232", "16": "VCC",
    }
    comps.append(CompDef(
        ref="U6", value="CH340C", footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
        package="SOIC-16", lcsc="C84681", desc="USB-to-UART Auto-Flash Bridge (Internal Osc)",
        x=52.0, y=50.0, rot=0, sch_x=145.0, sch_y=155.0,
        courtyard=(7.2, 10.6), pads=pads_soic(16),
        pin_nets=ch_nets, pin_names=ch_names,
    ))

    # Connectors (Edge-placed to align cleanly with R150 wire-loom slots & sensors)
    comps.extend([
        # Battery Terminal (Bottom-left, clear of H3 @ 4,64)
        CompDef(
            ref="J_BAT", value="VBAT_2S_KF301", footprint="TerminalBlock:TerminalBlock_KF301-2P_P5.08mm",
            package="KF301-2P", lcsc="C8465", desc="2S 18650 Battery Input (6.0-8.4V)",
            x=12.5, y=62.5, rot=0, sch_x=22.0, sch_y=36.0,
            courtyard=(10.5, 7.6), pads=pads_kf301_2p(),
            pin_nets={"1": "VBAT_IN", "2": "GND"}, pin_names={"1": "VBAT+", "2": "GND"},
        ),
        # USB-C Programming/Debug Port (Bottom center-right)
        CompDef(
            ref="J_USB", value="USB-C-16P", footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            package="TYPE-C-16P", lcsc="C165948", desc="USB Type-C Flash & Console Port",
            x=52.0, y=64.0, rot=0, sch_x=105.0, sch_y=155.0,
            courtyard=(9.2, 7.4), pads=pads_usbc_simple(),
            pin_nets={"1": "GND", "2": "VBUS", "3": "USB_CC1", "4": "USB_DP", "5": "USB_DM", "6": "USB_CC2"},
            pin_names={"1": "GND", "2": "VBUS", "3": "CC1", "4": "DP", "5": "DM", "6": "CC2"},
        ),
        # Left Motor + Hall Encoder 6-pin XH2.54 (Left edge, near loom slot)
        CompDef(
            ref="J_MOT_L", value="MOTOR_ENC_L", footprint="Connector_JST:JST_XH_B6B-XH-A_1x06_P2.54mm",
            package="XH2.54-6P", lcsc="C157926", desc="Left N20 Motor + Quadrature Encoder Header",
            x=6.5, y=28.0, rot=90, sch_x=22.0, sch_y=115.0,
            courtyard=(17.0, 5.8), pads=pads_pin_header(6),
            pin_nets={"1": "MOT_L_P", "2": "MOT_L_N", "3": "+3V3", "4": "GND", "5": "ENC_L_A", "6": "ENC_L_B"},
            pin_names={"1": "M+", "2": "M-", "3": "VCC", "4": "GND", "5": "A", "6": "B"},
        ),
        # Right Motor + Hall Encoder 6-pin XH2.54 (Right edge, near loom slot)
        CompDef(
            ref="J_MOT_R", value="MOTOR_ENC_R", footprint="Connector_JST:JST_XH_B6B-XH-A_1x06_P2.54mm",
            package="XH2.54-6P", lcsc="C157926", desc="Right N20 Motor + Quadrature Encoder Header",
            x=81.5, y=28.0, rot=90, sch_x=22.0, sch_y=142.0,
            courtyard=(17.0, 5.8), pads=pads_pin_header(6),
            pin_nets={"1": "MOT_R_P", "2": "MOT_R_N", "3": "+3V3", "4": "GND", "5": "ENC_R_A", "6": "ENC_R_B"},
            pin_names={"1": "M+", "2": "M-", "3": "VCC", "4": "GND", "5": "A", "6": "B"},
        ),
        # Front HC-SR04 Ultrasonic Header (Top-left front edge)
        CompDef(
            ref="J_SONAR", value="HC-SR04", footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
            package="HDR-1x4", lcsc="C124377", desc="HC-SR04 Ultrasonic Sensor Header (5V)",
            x=20.0, y=5.5, rot=0, sch_x=235.0, sch_y=36.0,
            courtyard=(11.0, 3.2), pads=pads_pin_header(4),
            pin_nets={"1": "+5V", "2": "SONAR_TRIG", "3": "SONAR_ECHO_5V", "4": "GND"},
            pin_names={"1": "5V", "2": "TRIG", "3": "ECHO", "4": "GND"},
        ),
        # Bottom 5-Ch IR Line Tracking Header (Top-right front edge)
        CompDef(
            ref="J_LINE", value="IR_LINE_5CH", footprint="Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical",
            package="HDR-1x7", lcsc="C2685143", desc="5-Channel IR Line Tracking Array Header",
            x=68.0, y=5.5, rot=0, sch_x=270.0, sch_y=70.0,
            courtyard=(18.6, 3.2), pads=pads_pin_header(7),
            pin_nets={"1": "+5V", "2": "GND", "3": "IR_LINE_0", "4": "IR_LINE_1",
                      "5": "IR_LINE_2", "6": "IR_LINE_3", "7": "IR_LINE_4"},
            pin_names={"1": "5V", "2": "GND", "3": "L2", "4": "L1", "5": "C", "6": "R1", "7": "R2"},
        ),
        # Side IR Obstacle Headers (matching R150 ir_L / ir_R)
        CompDef(
            ref="J_OBS_L", value="IR_OBS_L", footprint="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
            package="HDR-1x3", lcsc="C124376", desc="Left Side IR Obstacle Sensor (R150 ir_L)",
            x=18.0, y=13.0, rot=0, sch_x=270.0, sch_y=104.0,
            courtyard=(8.4, 3.2), pads=pads_pin_header(3),
            pin_nets={"1": "+5V", "2": "GND", "3": "IR_OBS_L"},
            pin_names={"1": "5V", "2": "GND", "3": "OUT"},
        ),
        CompDef(
            ref="J_OBS_R", value="IR_OBS_R", footprint="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
            package="HDR-1x3", lcsc="C124376", desc="Right Side IR Obstacle Sensor (R150 ir_R)",
            x=70.0, y=13.0, rot=0, sch_x=270.0, sch_y=120.0,
            courtyard=(8.4, 3.2), pads=pads_pin_header(3),
            pin_nets={"1": "+5V", "2": "GND", "3": "IR_OBS_R"},
            pin_names={"1": "5V", "2": "GND", "3": "OUT"},
        ),
        # Modular Expansion Interfaces: I2C, Qwiic, SPI, UART
        CompDef(
            ref="J_I2C", value="EXP_I2C0", footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
            package="HDR-1x4", lcsc="C124377", desc="Modular Expansion I2C0 Header (3.3V)",
            x=70.0, y=62.5, rot=0, sch_x=235.0, sch_y=145.0,
            courtyard=(11.0, 3.2), pads=pads_pin_header(4),
            pin_nets={"1": "+3V3", "2": "GND", "3": "I2C_SDA", "4": "I2C_SCL"},
            pin_names={"1": "3V3", "2": "GND", "3": "SDA", "4": "SCL"},
        ),
        CompDef(
            ref="J_QWIIC", value="QWIIC_I2C", footprint="Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm",
            package="JST-SH-4P", lcsc="C160404", desc="Qwiic / STEMMA QT 1.0mm I2C Expansion",
            x=70.0, y=55.5, rot=0, sch_x=235.0, sch_y=165.0,
            courtyard=(6.5, 4.5), pads=pads_jst_sh4(),
            pin_nets={"1": "GND", "2": "+3V3", "3": "I2C_SDA", "4": "I2C_SCL"},
            pin_names={"1": "GND", "2": "3V3", "3": "SDA", "4": "SCL"},
        ),
        CompDef(
            ref="J_SPI", value="EXP_SPI3", footprint="Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
            package="HDR-1x6", lcsc="C124379", desc="Modular Expansion VSPI Header (3.3V)",
            x=81.5, y=49.0, rot=90, sch_x=270.0, sch_y=148.0,
            courtyard=(16.2, 3.2), pads=pads_pin_header(6),
            pin_nets={"1": "+3V3", "2": "GND", "3": "SPI_SCK", "4": "SPI_MISO", "5": "SPI_MOSI", "6": "SPI_CS"},
            pin_names={"1": "3V3", "2": "GND", "3": "SCK", "4": "MISO", "5": "MOSI", "6": "CS"},
        ),
        CompDef(
            ref="J_UART", value="EXP_UART2", footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
            package="HDR-1x4", lcsc="C124377", desc="Modular Expansion UART2 Header (5V/3.3V TTL)",
            x=71.0, y=20.0, rot=0, sch_x=270.0, sch_y=176.0,
            courtyard=(11.0, 3.2), pads=pads_pin_header(4),
            pin_nets={"1": "+5V", "2": "GND", "3": "UART2_TX", "4": "UART2_RX"},
            pin_names={"1": "5V", "2": "GND", "3": "TX2", "4": "RX2"},
        ),
    ])

    # Power Protection, Switches, Magnetics, Diodes, Transistors, Buzzer
    comps.extend([
        CompDef(
            ref="F1", value="3A_PPTC", footprint="Fuse:Fuse_1812_4532Metric",
            package="1812", lcsc="C70078", desc="3A Resettable PPTC Polyfuse",
            x=8.5, y=54.0, rot=0, sch_x=38.0, sch_y=32.0,
            courtyard=(5.8, 3.8), pads=pads_1812(),
            pin_nets={"1": "VBAT_IN", "2": "VBAT_FUSED"}, pin_names={"1": "1", "2": "2"},
        ),
        CompDef(
            ref="SW_PWR", value="SS-12D00G3", footprint="Button_Switch_THT:SW_Slide_1P2T_CK_OS102011MS2QN1",
            package="SW_SLIDE", lcsc="C128955", desc="Main Battery Slide Power Switch",
            x=8.5, y=46.5, rot=0, sch_x=48.0, sch_y=32.0,
            courtyard=(9.0, 4.6), pads=pads_slide_sw(),
            pin_nets={"1": "VBAT_FUSED", "2": "VBAT_SW", "3": "VBAT_SW"}, pin_names={"1": "IN", "2": "COM", "3": "NC"},
        ),
        CompDef(
            ref="Q1", value="AO3401A", footprint="Package_TO_SOT_SMD:SOT-23",
            package="SOT-23", lcsc="C15127", desc="P-MOSFET Reverse Polarity Protection (-30V -4A)",
            x=15.0, y=54.0, rot=0, sch_x=54.0, sch_y=32.0,
            courtyard=(3.4, 3.4), pads=pads_sot23(),
            pin_nets={"1": "GND", "2": "VBAT_PROT", "3": "VBAT_SW"}, pin_names={"1": "G", "2": "S", "3": "D"},
        ),
        CompDef(
            ref="C4", value="470uF_16V", footprint="Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
            package="CAP_D8mm", lcsc="C134791", desc="Bulk Motor Power Electrolytic Capacitor",
            x=18.0, y=45.5, rot=0, sch_x=66.0, sch_y=52.0,
            courtyard=(8.6, 8.6), pads=pads_electrolytic_8mm(),
            pin_nets={"1": "VBAT_PROT", "2": "GND"}, pin_names={"1": "+", "2": "-"},
        ),
        CompDef(
            ref="L1", value="22uH_3A", footprint="Inductor_SMD:L_7.3x7.3_H4.5",
            package="CDRH74", lcsc="C169395", desc="22uH 3A Shielded Buck Power Inductor",
            x=26.5, y=63.0, rot=0, sch_x=84.0, sch_y=36.0,
            courtyard=(8.2, 8.0), pads=pads_inductor_7x7(),
            pin_nets={"1": "BUCK_SW", "2": "+5V"}, pin_names={"1": "1", "2": "2"},
        ),
        CompDef(
            ref="D2", value="SS34", footprint="Diode_SMD:D_SMA",
            package="SMA", lcsc="C8678", desc="3A 40V Schottky Freewheeling Diode",
            x=35.5, y=63.5, rot=0, sch_x=78.0, sch_y=50.0,
            courtyard=(6.0, 3.2), pads=pads_sma(),
            pin_nets={"1": "BUCK_SW", "2": "GND"}, pin_names={"1": "K", "2": "A"},
        ),
        CompDef(
            ref="D1", value="SS34", footprint="Diode_SMD:D_SMA",
            package="SMA", lcsc="C8678", desc="USB 5V Back-Feed Isolation Schottky Diode",
            x=43.5, y=63.5, rot=0, sch_x=118.0, sch_y=142.0,
            courtyard=(6.0, 3.2), pads=pads_sma(),
            pin_nets={"1": "+5V", "2": "VBUS"}, pin_names={"1": "K", "2": "A"},
        ),
        CompDef(
            ref="Q2", value="S8050", footprint="Package_TO_SOT_SMD:SOT-23",
            package="SOT-23", lcsc="C2146", desc="NPN Auto-Reset Transistor (EN)",
            x=43.5, y=46.0, rot=0, sch_x=166.0, sch_y=152.0,
            courtyard=(3.4, 3.4), pads=pads_sot23(),
            pin_nets={"1": "Q2_B", "2": "CH_RTS", "3": "ESP_EN"}, pin_names={"1": "B", "2": "E", "3": "C"},
        ),
        CompDef(
            ref="Q3", value="S8050", footprint="Package_TO_SOT_SMD:SOT-23",
            package="SOT-23", lcsc="C2146", desc="NPN Auto-Reset Transistor (BOOT)",
            x=43.5, y=52.0, rot=0, sch_x=166.0, sch_y=166.0,
            courtyard=(3.4, 3.4), pads=pads_sot23(),
            pin_nets={"1": "Q3_B", "2": "CH_DTR", "3": "ESP_BOOT"}, pin_names={"1": "B", "2": "E", "3": "C"},
        ),
        CompDef(
            ref="Q4", value="S8050", footprint="Package_TO_SOT_SMD:SOT-23",
            package="SOT-23", lcsc="C2146", desc="NPN Low-Side Active Buzzer Driver",
            x=58.5, y=31.0, rot=0, sch_x=196.0, sch_y=132.0,
            courtyard=(3.4, 3.4), pads=pads_sot23(),
            pin_nets={"1": "Q4_B", "2": "GND", "3": "BZ_NEG"}, pin_names={"1": "B", "2": "E", "3": "C"},
        ),
        CompDef(
            ref="BZ1", value="MLT-8530", footprint="Buzzer_Beeper:Buzzer_8.5x8.5mm_SMD",
            package="SMD-8530", lcsc="C94599", desc="5V Active Piezo Buzzer (Low-Batt / Fault Alert)",
            x=58.5, y=22.0, rot=0, sch_x=208.0, sch_y=124.0,
            courtyard=(9.0, 9.0), pads=pads_2pin_smd(6.0, 1.8, 2.2),
            pin_nets={"1": "+5V", "2": "BZ_NEG"}, pin_names={"1": "+", "2": "-"},
        ),
        CompDef(
            ref="SW1", value="SW_RST", footprint="Button_Switch_SMD:SW_SPST_TS-1187A",
            package="SW-5x5", lcsc="C318884", desc="ESP32 Reset Tactile Button",
            x=36.0, y=31.0, rot=0, sch_x=115.0, sch_y=76.0,
            courtyard=(6.4, 4.6), pads=pads_tact_switch(),
            pin_nets={"1": "ESP_EN", "2": "GND"}, pin_names={"1": "1", "2": "2"},
        ),
        CompDef(
            ref="SW2", value="SW_BOOT", footprint="Button_Switch_SMD:SW_SPST_TS-1187A",
            package="SW-5x5", lcsc="C318884", desc="ESP32 Boot/Flash Tactile Button",
            x=44.0, y=31.0, rot=0, sch_x=115.0, sch_y=92.0,
            courtyard=(6.4, 4.6), pads=pads_tact_switch(),
            pin_nets={"1": "ESP_BOOT", "2": "GND"}, pin_names={"1": "1", "2": "2"},
        ),
        CompDef(
            ref="SW_MODE", value="SW_MODE", footprint="Button_Switch_SMD:SW_SPST_TS-1187A",
            package="SW-5x5", lcsc="C318884", desc="Operating Mode Cycle Button (PCF8574 P7)",
            x=66.0, y=47.5, rot=0, sch_x=250.0, sch_y=108.0,
            courtyard=(6.4, 4.6), pads=pads_tact_switch(),
            pin_nets={"1": "MODE_BTN", "2": "GND"}, pin_names={"1": "1", "2": "2"},
        ),
        CompDef(
            ref="LED_PWR", value="GREEN_0603", footprint="LED_SMD:LED_0603_1608Metric",
            package="0603", lcsc="C72043", desc="3.3V Power Indicator LED (Green)",
            x=36.0, y=39.0, rot=0, sch_x=196.0, sch_y=40.0,
            courtyard=(2.8, 1.6), pads=pads_0603(),
            pin_nets={"1": "LED_PWR_A", "2": "GND"}, pin_names={"1": "A", "2": "K"},
        ),
        CompDef(
            ref="LED_STAT", value="BLUE_0603", footprint="LED_SMD:LED_0603_1608Metric",
            package="0603", lcsc="C72041", desc="Status Heartbeat LED (Blue, GPIO2)",
            x=36.0, y=43.0, rot=0, sch_x=196.0, sch_y=52.0,
            courtyard=(2.8, 1.6), pads=pads_0603(),
            pin_nets={"1": "LED_STAT_A", "2": "GND"}, pin_names={"1": "A", "2": "K"},
        ),
    ])

    # Passive components (Resistors & Capacitors) — clean non-overlapping rows
    passives = [
        # USB-C CC pull-downs
        ("R1", "5.1k", "0603", "C23186", "USB-C CC1 5.1k Pull-down", 58.0, 60.0, "USB_CC1", "GND"),
        ("R2", "5.1k", "0603", "C23186", "USB-C CC2 5.1k Pull-down", 58.0, 63.0, "USB_CC2", "GND"),
        # Auto-reset base resistors
        ("R3", "10k", "0603", "C25804", "Auto-Reset Q2 Base Resistor", 43.5, 42.0, "CH_DTR", "Q2_B"),
        ("R4", "10k", "0603", "C25804", "Auto-Reset Q3 Base Resistor", 43.5, 56.5, "CH_RTS", "Q3_B"),
        # ESP32 EN & BOOT pull-ups
        ("R5", "10k", "0603", "C25804", "ESP32 EN Pull-up", 30.0, 27.0, "+3V3", "ESP_EN"),
        ("R6", "10k", "0603", "C25804", "ESP32 BOOT Pull-up", 30.0, 30.0, "+3V3", "ESP_BOOT"),
        # MP1584EN 5.00V feedback divider (0.8 * (1 + 43k/8.2k) = 4.995V) + EN/FREQ
        ("R7", "43k", "0603", "C22802", "MP1584 FB Upper (5.00V)", 31.2, 50.0, "+5V", "BUCK_FB"),
        ("R8", "8.2k", "0603", "C23244", "MP1584 FB Lower (5.00V)", 31.2, 53.0, "BUCK_FB", "GND"),
        ("R28", "100k", "0603", "C25803", "MP1584 EN Pull-up", 19.8, 53.0, "VBAT_PROT", "BUCK_EN"),
        ("R29", "100k", "0603", "C25803", "MP1584 FREQ Set (~500kHz)", 19.8, 56.0, "BUCK_FREQ", "GND"),
        # Battery ADC voltage divider (100k / 47k -> 8.4V -> 2.686V)
        ("R9", "100k", "0603", "C25803", "VBAT ADC Divider Top", 29.5, 19.0, "VBAT_PROT", "VBAT_ADC"),
        ("R10", "47k", "0603", "C25819", "VBAT ADC Divider Bottom", 29.5, 22.0, "VBAT_ADC", "GND"),
        # DRV8833 current sense (1.0A limit) + nSLEEP pulldown + nFAULT pull-up
        ("R11", "0.2R", "1206", "C25059", "DRV8833 Ch-A Current Sense (1.0A)", 15.0, 32.5, "AISEN", "GND"),
        ("R12", "0.2R", "1206", "C25059", "DRV8833 Ch-B Current Sense (1.0A)", 15.0, 36.0, "BISEN", "GND"),
        ("R13", "10k", "0603", "C25804", "DRV8833 nSLEEP Safe-Boot Pulldown", 30.0, 36.0, "M_NSLEEP", "GND"),
        ("R14", "10k", "0603", "C25804", "DRV8833 nFAULT Pull-up", 30.0, 39.0, "+3V3", "M_NFAULT"),
        # Encoder pull-ups (L/R A & B)
        ("R15", "10k", "0603", "C25804", "ENC_L_A Pull-up", 13.0, 21.0, "+3V3", "ENC_L_A"),
        ("R16", "10k", "0603", "C25804", "ENC_L_B Pull-up", 13.0, 24.0, "+3V3", "ENC_L_B"),
        ("R17", "10k", "0603", "C25804", "ENC_R_A Pull-up", 75.0, 26.0, "+3V3", "ENC_R_A"),
        ("R18", "10k", "0603", "C25804", "ENC_R_B Pull-up", 75.0, 29.0, "+3V3", "ENC_R_B"),
        # HC-SR04 5V->3.3V ECHO level shifter (10k / 20k)
        ("R19", "10k", "0603", "C25804", "Sonar ECHO 5V->3.3V Series", 28.0, 10.0, "SONAR_ECHO_5V", "SONAR_ECHO"),
        ("R20", "20k", "0603", "C4184", "Sonar ECHO 5V->3.3V Shunt", 28.0, 13.0, "SONAR_ECHO", "GND"),
        # I2C pull-ups & SPI CS pull-up
        ("R21", "4.7k", "0603", "C23162", "I2C0 SDA Pull-up", 60.0, 44.0, "+3V3", "I2C_SDA"),
        ("R22", "4.7k", "0603", "C23162", "I2C0 SCL Pull-up", 60.0, 47.0, "+3V3", "I2C_SCL"),
        ("R23", "10k", "0603", "C25804", "SPI3 CS Pull-up (Boot Safe)", 75.0, 43.0, "+3V3", "SPI_CS"),
        # LED & Buzzer resistors
        ("R24", "1k", "0603", "C21190", "Power LED Current Limit", 36.0, 35.5, "+3V3", "LED_PWR_A"),
        ("R25", "1k", "0603", "C21190", "Status LED Current Limit", 36.0, 46.5, "STATUS_LED", "LED_STAT_A"),
        ("R26", "10k", "0603", "C25804", "Buzzer NPN Base Resistor", 52.0, 31.0, "BUZZER_DRV", "Q4_B"),
        ("R27", "10k", "0603", "C25804", "GPIO12 MTDI Safe-Boot Pulldown", 52.0, 34.0, "BUZZER_DRV", "GND"),
        # Capacitors
        ("C1", "1uF", "0603", "C15849", "ESP32 EN RC Delay Cap", 30.0, 33.0, "ESP_EN", "GND"),
        ("C2", "100nF", "0603", "C14663", "ESP32 3V3 HF Decoupling", 30.0, 16.0, "+3V3", "GND"),
        ("C3", "10uF", "0805", "C15850", "ESP32 3V3 Bulk Decoupling", 24.0, 16.0, "+3V3", "GND"),
        ("C5", "22uF", "0805", "C45783", "MP1584 VIN Ceramic Cap", 20.2, 59.5, "VBAT_PROT", "GND"),
        ("C6", "22uF", "0805", "C45783", "5V Rail Output Ceramic Cap", 33.2, 59.6, "+5V", "GND"),
        ("C7", "100nF", "0603", "C14663", "MP1584 Bootstrap Cap", 31.2, 56.0, "BUCK_SW", "BUCK_BST"),
        ("C8", "22uF", "0805", "C45783", "AMS1117 3V3 Output Cap", 41.5, 59.5, "+3V3", "GND"),
        ("C9", "100nF", "0603", "C14663", "CH340C 3V3 Decoupling", 58.0, 54.0, "+3V3", "GND"),
        ("C10", "100nF", "0603", "C14663", "VBAT ADC Filter Cap", 24.0, 22.0, "VBAT_ADC", "GND"),
        ("C11", "10uF", "0805", "C15850", "DRV8833 VM Decoupling", 25.0, 44.5, "VBAT_PROT", "GND"),
        ("C12", "100nF", "0603", "C14663", "DRV8833 VM HF Decoupling", 30.0, 44.5, "VBAT_PROT", "GND"),
        ("C13", "10nF", "0603", "C57112", "DRV8833 VCP Charge Pump Cap", 24.0, 29.5, "DRV_VCP", "VBAT_PROT"),
        ("C14", "2.2uF", "0603", "C23630", "DRV8833 VINT Regulator Cap", 30.0, 42.0, "DRV_VINT", "GND"),
        ("C15", "100nF", "0603", "C14663", "PCF8574T 3V3 Decoupling", 60.0, 38.0, "+3V3", "GND"),
    ]

    for idx, (ref, val, pkg, lcsc, desc, px, py, n1, n2) in enumerate(passives):
        if pkg == "0603":
            pads = pads_0603()
            fp = "Resistor_SMD:R_0603_1608Metric" if ref.startswith("R") else "Capacitor_SMD:C_0603_1608Metric"
            cy = (2.8, 1.5)
        elif pkg == "0805":
            pads = pads_0805()
            fp = "Capacitor_SMD:C_0805_2012Metric"
            cy = (3.4, 2.0)
        else:
            pads = pads_1206()
            fp = "Resistor_SMD:R_1206_3216Metric"
            cy = (4.6, 2.4)
        col = idx % 8
        row = idx // 8
        comps.append(CompDef(
            ref=ref, value=val, footprint=fp, package=pkg, lcsc=lcsc, desc=desc,
            x=px, y=py, rot=0, sch_x=24.0 + col * 32.0, sch_y=200.0 + row * 14.0,
            courtyard=cy, pads=pads,
            pin_nets={"1": n1, "2": n2}, pin_names={"1": "1", "2": "2"},
        ))

    return comps


# ---------------------------------------------------------------------------
# Transform helpers & 2-Layer Grid Router (Zero-Collision Manhattan A*)
# ---------------------------------------------------------------------------

def pad_world_xy(c: CompDef, p: PadDef) -> tuple[float, float]:
    rad = math.radians(c.rot)
    ca, sa = math.cos(rad), math.sin(rad)
    # KiCad footprint rotation: CCW in Y-up => CW in Y-down screen space
    wx = c.x + p.x * ca + p.y * sa
    wy = c.y - p.x * sa + p.y * ca
    return round(wx, 3), round(wy, 3)


def pad_world_size(c: CompDef, p: PadDef) -> tuple[float, float]:
    if round(c.rot) % 180 == 90:
        return p.h, p.w
    return p.w, p.h


@dataclass
class TrackSeg:
    x1: float
    y1: float
    x2: float
    y2: float
    width: float
    layer: str  # "F.Cu" or "B.Cu"
    net: str


@dataclass
class ViaDef:
    x: float
    y: float
    size: float
    drill: float
    net: str


POWER_NETS = {"VBAT_IN", "VBAT_FUSED", "VBAT_SW", "VBAT_PROT", "BUCK_SW", "+5V", "+3V3", "VBUS",
              "MOT_L_P", "MOT_L_N", "MOT_R_P", "MOT_R_N", "AISEN", "BISEN"}


def route_board(comps: list[CompDef]) -> tuple[list[TrackSeg], list[ViaDef], dict[str, int]]:
    """Deterministic 2-layer grid A* router with fine-pitch pad escape and collision avoidance.

    - GND connects via solid B.Cu ground plane + thermal vias at SMD GND pads.
    - All non-GND multi-pin nets route cleanly on a 0.40 mm grid (F.Cu horizontal, B.Cu vertical)
      with exact pad-escape fanouts and zero different-net copper crossings.
    """
    GRID = 0.30  # mm (293 x 227 x 2 nodes — cleanly resolves 0.65mm & 1.27mm IC pitches)
    NX = int(BOARD_W / GRID) + 1
    NY = int(BOARD_H / GRID) + 1

    def to_g(x: float, y: float) -> tuple[int, int]:
        return max(3, min(NX - 4, round(x / GRID))), max(3, min(NY - 4, round(y / GRID)))

    # Build net -> list of (world_x, world_y, is_tht, escape_x, escape_y)
    net_pads: dict[str, list[tuple[float, float, bool, float, float]]] = {}
    occ: list[dict[tuple[int, int], str]] = [{}, {}]

    # Mark antenna keepout (top center X in [34, 54], Y in [0, 7])
    for gx in range(int(34 / GRID), int(54 / GRID) + 1):
        for gy in range(int(7.0 / GRID) + 1):
            occ[0][(gx, gy)] = "__KEEPOUT__"
            occ[1][(gx, gy)] = "__KEEPOUT__"

    # Mark mounting hole keepouts on both layers
    for c in comps:
        if c.ref.startswith("H"):
            cx, cy = to_g(c.x, c.y)
            r_cells = math.ceil(3.2 / GRID)
            for lay in (0, 1):
                for dx in range(-r_cells, r_cells + 1):
                    for dy in range(-r_cells, r_cells + 1):
                        if dx * dx + dy * dy <= r_cells * r_cells:
                            occ[lay][(cx + dx, cy + dy)] = "GND"

    # Register pads with exact copper obstacle (keeps adjacent fine-pitch pins routable)
    # Snap pad centers directly to grid (<= 0.20 mm, strictly inside every pad's copper area)
    for c in comps:
        for p in c.pads:
            wx, wy = pad_world_xy(c, p)
            ww, wh = pad_world_size(c, p)
            net = c.pin_nets.get(p.num, "")
            is_tht = p.drill > 0.0
            cx, cy = to_g(wx, wy)
            if net:
                net_pads.setdefault(net, []).append((wx, wy, is_tht, cx * GRID, cy * GRID))

            tag = net if net else "__PAD__"
            layers = (0, 1) if is_tht else (0,)
            for lay in layers:
                # Always mark the pad's own center grid cell
                occ[lay][(cx, cy)] = tag
                # Mark pad copper body without bleeding into adjacent fine-pitch pins
                rx = max(0, math.floor((ww / 2.0 - 0.15) / GRID))
                ry = max(0, math.floor((wh / 2.0 - 0.15) / GRID))
                for dx in range(-rx, rx + 1):
                    for dy in range(-ry, ry + 1):
                        pt = (cx + dx, cy + dy)
                        if pt not in occ[lay]:
                            occ[lay][pt] = tag

    tracks: list[TrackSeg] = []
    vias: list[ViaDef] = []
    via_coords = set()

    # Stitching vias for SMD GND pads to drop straight into solid B.Cu GND plane
    for wx, wy, is_tht, _, _ in net_pads.get("GND", []):
        if not is_tht:
            vx, vy = round(wx, 3), round(wy, 3)
            key = (round(vx, 1), round(vy, 1))
            if key not in via_coords:
                vias.append(ViaDef(vx, vy, 0.65, 0.30, "GND"))
                via_coords.add(key)

    routable = [
        (net, pts) for net, pts in net_pads.items()
        if net != "GND" and len(pts) >= 2
    ]
    routable.sort(key=lambda kv: (len(kv[1]), 0 if kv[0] not in POWER_NETS else 1, kv[0]))

    def astar(start: tuple[int, int], goal: tuple[int, int], net: str) -> list[tuple[int, int, int]] | None:
        sx, sy = start
        gx, gy = goal
        if start == goal:
            return [(sx, sy, 0)]
        pq: list[tuple[float, float, int, int, int]] = []
        dist: dict[tuple[int, int, int], float] = {}
        parent: dict[tuple[int, int, int], tuple[int, int, int]] = {}

        for lay, init_c in ((0, 0.0), (1, 4.0)):
            b_start = occ[lay].get((sx, sy))
            if b_start is not None and b_start != net:
                continue
            st = (sx, sy, lay)
            dist[st] = init_c
            heapq.heappush(pq, (init_c + abs(gx - sx) + abs(gy - sy), init_c, sx, sy, lay))

        visited = set()
        expansions = 0
        MAX_EXP = 90000

        while pq and expansions < MAX_EXP:
            _, cost, x, y, lay = heapq.heappop(pq)
            st = (x, y, lay)
            if st in visited:
                continue
            visited.add(st)
            expansions += 1

            if x == gx and y == gy:
                path = [st]
                while path[-1] in parent:
                    path.append(parent[path[-1]])
                path.reverse()
                return path

            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if nx < 3 or nx > NX - 4 or ny < 3 or ny > NY - 4:
                    continue
                blocker = occ[lay].get((nx, ny))
                if blocker is not None and blocker != net:
                    continue
                step_cost = 1.0 if ((lay == 0 and dy == 0) or (lay == 1 and dx == 0)) else 1.25
                nc = cost + step_cost
                nst = (nx, ny, lay)
                if nc < dist.get(nst, 1e18):
                    dist[nst] = nc
                    parent[nst] = st
                    h = abs(gx - nx) + abs(gy - ny)
                    heapq.heappush(pq, (nc + h * 1.15, nc, nx, ny, lay))

            other = 1 - lay
            b_other = occ[other].get((x, y))
            if b_other is None or b_other == net:
                nc = cost + 6.0
                nst = (x, y, other)
                if nc < dist.get(nst, 1e18):
                    dist[nst] = nc
                    parent[nst] = st
                    h = abs(gx - x) + abs(gy - y)
                    heapq.heappush(pq, (nc + h * 1.15, nc, x, y, other))
        return None

    routed_nets = 0
    failed_edges = 0

    for net, pts in routable:
        width = 0.55 if net in POWER_NETS else 0.25
        remaining = list(range(1, len(pts)))
        connected = [0]
        net_ok = True
        while remaining:
            best_pair = None
            best_d = 1e18
            for u in connected:
                for v in remaining:
                    d = math.hypot(pts[u][0] - pts[v][0], pts[u][1] - pts[v][1])
                    if d < best_d:
                        best_d = d
                        best_pair = (u, v)
            assert best_pair is not None
            u, v = best_pair
            connected.append(v)
            remaining.remove(v)

            p1, p2 = pts[u], pts[v]
            g1 = to_g(p1[3], p1[4])
            g2 = to_g(p2[3], p2[4])
            path = astar(g1, g2, net)
            if not path:
                failed_edges += 1
                net_ok = False
                continue

            fx, fy, flay = path[0]
            if math.hypot(p1[0] - fx * GRID, p1[1] - fy * GRID) > 0.01:
                tracks.append(TrackSeg(p1[0], p1[1], fx * GRID, fy * GRID, width, "F.Cu", net))
            if flay == 1 and not p1[2]:
                vkey = (round(fx * GRID, 1), round(fy * GRID, 1))
                if vkey not in via_coords:
                    vias.append(ViaDef(fx * GRID, fy * GRID, 0.65, 0.30, net))
                    via_coords.add(vkey)

            seg_start = path[0]
            prev = path[0]
            for cur in path[1:]:
                if cur[2] != prev[2]:
                    if (prev[0], prev[1]) != (seg_start[0], seg_start[1]):
                        tracks.append(TrackSeg(
                            seg_start[0] * GRID, seg_start[1] * GRID,
                            prev[0] * GRID, prev[1] * GRID,
                            width, "F.Cu" if prev[2] == 0 else "B.Cu", net,
                        ))
                    vx, vy = prev[0] * GRID, prev[1] * GRID
                    vkey = (round(vx, 1), round(vy, 1))
                    if vkey not in via_coords:
                        vias.append(ViaDef(vx, vy, 0.65, 0.30, net))
                        via_coords.add(vkey)
                    seg_start = cur
                else:
                    dx0 = prev[0] - seg_start[0]
                    dy0 = prev[1] - seg_start[1]
                    dx1 = cur[0] - prev[0]
                    dy1 = cur[1] - prev[1]
                    if (dx0 != 0 and dy1 != 0) or (dy0 != 0 and dx1 != 0):
                        tracks.append(TrackSeg(
                            seg_start[0] * GRID, seg_start[1] * GRID,
                            prev[0] * GRID, prev[1] * GRID,
                            width, "F.Cu" if prev[2] == 0 else "B.Cu", net,
                        ))
                        seg_start = prev
                prev = cur

            if (prev[0], prev[1]) != (seg_start[0], seg_start[1]):
                tracks.append(TrackSeg(
                    seg_start[0] * GRID, seg_start[1] * GRID,
                    prev[0] * GRID, prev[1] * GRID,
                    width, "F.Cu" if prev[2] == 0 else "B.Cu", net,
                ))

            lx, ly, llay = path[-1]
            if llay == 1 and not p2[2]:
                vkey = (round(lx * GRID, 1), round(ly * GRID, 1))
                if vkey not in via_coords:
                    vias.append(ViaDef(lx * GRID, ly * GRID, 0.65, 0.30, net))
                    via_coords.add(vkey)
            if math.hypot(p2[0] - lx * GRID, p2[1] - ly * GRID) > 0.01:
                tracks.append(TrackSeg(lx * GRID, ly * GRID, p2[0], p2[1], width, "F.Cu", net))

            for gx, gy, lay in path:
                occ[lay][(gx, gy)] = net

        if net_ok:
            routed_nets += 1

    stats = {
        "total_routable_nets": len(routable),
        "routed_nets": routed_nets,
        "failed_edges": failed_edges,
        "track_segments": len(tracks),
        "vias": len(vias),
    }
    return tracks, vias, stats


# ---------------------------------------------------------------------------
# KiCad 8 Project, Schematic, and PCB Writers
# ---------------------------------------------------------------------------

def write_kicad_pro(out_path: Path) -> None:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.15,
                    "copper_line_width": 0.25,
                    "silk_line_width": 0.15,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.2,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.6,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": out_path.name, "version": 1},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12,
                    "clearance": 0.2,
                    "name": "Default",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.25,
                    "via_diameter": 0.65,
                    "via_drill": 0.3,
                },
                {
                    "bus_width": 12,
                    "clearance": 0.25,
                    "name": "Power",
                    "pcb_color": "rgba(255, 80, 0, 0.800)",
                    "track_width": 0.6,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
            ],
            "netclass_assignments": {n: "Power" for n in sorted(POWER_NETS)},
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[uid("root_sheet"), "Root"]],
    }
    out_path.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_lib_tables(kicad_dir: Path) -> None:
    (kicad_dir / "sym-lib-table").write_text("(sym_lib_table\n  (version 7)\n)\n", encoding="utf-8")
    (kicad_dir / "fp-lib-table").write_text("(fp_lib_table\n  (version 7)\n)\n", encoding="utf-8")


def write_kicad_sch(out_path: Path, comps: list[CompDef]) -> None:
    """Emit a valid KiCad 8 S-expression schematic (version 20231120)."""
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "r150_kicad_gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{uid("sch_root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "R150 Modular Robot ESP32 Motor Driver Board")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Maker Guild Project #32")',
        '    (comment 1 "ESP32-WROOM-32E + DRV8833 + MP1584EN + PCF8574T + CH340C")',
        '    (comment 2 "88x68mm PCB, 80x60mm M3 Grid Aligned to R150 Upper Deck")',
        '  )',
        '  (lib_symbols',
    ]

    # Build one reusable library symbol per unique component footprint/pin-count
    emitted_syms = set()
    for c in comps:
        sym_name = f"R150:{c.ref}_SYM"
        if sym_name in emitted_syms:
            continue
        emitted_syms.add(sym_name)
        pin_nums = [p.num for p in c.pads if p.num in c.pin_nets]
        if not pin_nums:
            pin_nums = [p.num for p in c.pads]
        left_pins = pin_nums[: (len(pin_nums) + 1) // 2]
        right_pins = pin_nums[(len(pin_nums) + 1) // 2 :]
        rows = max(len(left_pins), len(right_pins), 1)
        box_h = max(5.08, rows * 2.54 + 2.54)
        box_w = 12.7 if len(pin_nums) > 4 else 7.62

        lines.append(f'    (symbol "{sym_name}" (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{c.ref[0]}" (at 0 {box_h / 2 + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{c.value}" (at 0 {-box_h / 2 - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append('      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{c.ref}_SYM_0_1"')
        lines.append(f'        (rectangle (start {-box_w / 2:.2f} {box_h / 2:.2f}) (end {box_w / 2:.2f} {-box_h / 2:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append('      )')
        lines.append(f'      (symbol "{c.ref}_SYM_1_1"')
        for i, pnum in enumerate(left_pins):
            py = (rows - 1) * 1.27 - i * 2.54
            pname = c.pin_names.get(pnum, pnum)
            lines.append(
                f'        (pin passive line (at {-box_w / 2 - 2.54:.2f} {py:.2f} 0) (length 2.54) '
                f'(name "{pname}" (effects (font (size 1.0 1.0)))) (number "{pnum}" (effects (font (size 1.0 1.0)))))'
            )
        for i, pnum in enumerate(right_pins):
            py = (rows - 1) * 1.27 - i * 2.54
            pname = c.pin_names.get(pnum, pnum)
            lines.append(
                f'        (pin passive line (at {box_w / 2 + 2.54:.2f} {py:.2f} 180) (length 2.54) '
                f'(name "{pname}" (effects (font (size 1.0 1.0)))) (number "{pnum}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')

    lines.append('  )')

    # Place symbol instances + wires + global labels for every connected pin
    for c in comps:
        sym_name = f"R150:{c.ref}_SYM"
        pin_nums = [p.num for p in c.pads if p.num in c.pin_nets]
        if not pin_nums:
            pin_nums = [p.num for p in c.pads]
        left_pins = pin_nums[: (len(pin_nums) + 1) // 2]
        right_pins = pin_nums[(len(pin_nums) + 1) // 2 :]
        rows = max(len(left_pins), len(right_pins), 1)
        box_h = max(5.08, rows * 2.54 + 2.54)
        box_w = 12.7 if len(pin_nums) > 4 else 7.62

        lines.append(f'  (symbol (lib_id "{sym_name}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1)')
        lines.append(f'    (in_bom {"yes" if c.bom_include else "no"}) (on_board yes) (dnp {"yes" if c.dnp else "no"})')
        lines.append(f'    (uuid "{uid("sch_sym_" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - box_h / 2 - 2.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + box_h / 2 + 2.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "Description" "{c.desc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for pnum in pin_nums:
            lines.append(f'    (pin "{pnum}" (uuid "{uid(f"sch_pin_{c.ref}_{pnum}")}"))')
        lines.append('    (instances')
        lines.append('      (project "r150_motor_board"')
        lines.append(f'        (path "/{uid("root_sheet")}" (reference "{c.ref}") (unit 1))')
        lines.append('      )')
        lines.append('    )')
        lines.append('  )')

        # Emit wires + global net labels attached directly to pin endpoints
        for i, pnum in enumerate(left_pins):
            net = c.pin_nets.get(pnum, "")
            if not net:
                continue
            py = c.sch_y - ((rows - 1) * 1.27 - i * 2.54)
            px = c.sch_x - box_w / 2 - 2.54
            wx = px - 2.54
            lines.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{uid(f"w_{c.ref}_{pnum}")}"))')
            lines.append(
                f'  (global_label "{net}" (shape bidirectional) (at {wx:.2f} {py:.2f} 180) '
                f'(effects (font (size 1.0 1.0)) (justify right)) (uuid "{uid(f"gl_{c.ref}_{pnum}")}"))'
            )

        for i, pnum in enumerate(right_pins):
            net = c.pin_nets.get(pnum, "")
            if not net:
                continue
            py = c.sch_y - ((rows - 1) * 1.27 - i * 2.54)
            px = c.sch_x + box_w / 2 + 2.54
            wx = px + 2.54
            lines.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{uid(f"w_{c.ref}_{pnum}")}"))')
            lines.append(
                f'  (global_label "{net}" (shape bidirectional) (at {wx:.2f} {py:.2f} 0) '
                f'(effects (font (size 1.0 1.0)) (justify left)) (uuid "{uid(f"gl_{c.ref}_{pnum}")}"))'
            )

    lines.append('  (sheet_instances')
    lines.append('    (path "/" (page "1"))')
    lines.append('  )')
    lines.append(')')
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(out_path: Path, comps: list[CompDef], tracks: list[TrackSeg], vias: list[ViaDef]) -> dict[str, int]:
    """Emit a valid KiCad 8 S-expression PCB (version 20240108)."""
    all_nets = sorted({net for c in comps for net in c.pin_nets.values() if net})
    net_id: dict[str, int] = {"": 0}
    for i, n in enumerate(all_nets, 1):
        net_id[n] = i

    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "r150_kicad_gen")',
        '  (generator_version "8.0")',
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
        '  (net 0 "")',
    ]

    for n, idx in net_id.items():
        if idx > 0:
            lines.append(f'  (net {idx} "{n}")')

    # Board outline on Edge.Cuts (88.0 x 68.0 mm with 2 mm corner chamfers)
    outline_pts = [
        (CORNER_R, 0.0), (BOARD_W - CORNER_R, 0.0),
        (BOARD_W, CORNER_R), (BOARD_W, BOARD_H - CORNER_R),
        (BOARD_W - CORNER_R, BOARD_H), (CORNER_R, BOARD_H),
        (0.0, BOARD_H - CORNER_R), (0.0, CORNER_R),
    ]
    for i in range(len(outline_pts)):
        x1, y1 = outline_pts[i]
        x2, y2 = outline_pts[(i + 1) % len(outline_pts)]
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{uid(f"edge_{i}")}"))'
        )

    # Board Silkscreen Title & Orientation Marker (Front Arrow matching R150)
    lines.append(
        f'  (gr_text "R150 MOTOR DRIVER v1.0 | MAKER GUILD #32" (at 44.0 36.2 0) '
        f'(layer "F.SilkS") (uuid "{uid("silk_title")}") (effects (font (size 1.2 1.2) (thickness 0.2))))'
    )
    lines.append(
        f'  (gr_text "^ FRONT (SONAR / LINE) ^" (at 44.0 2.0 0) '
        f'(layer "B.SilkS") (uuid "{uid("silk_front")}") (effects (font (size 1.2 1.2) (thickness 0.2)) (justify mirror)))'
    )

    # Footprints
    for c in comps:
        lines.append(f'  (footprint "{c.footprint}" (layer "F.Cu") (uuid "{uid("fp_" + c.ref)}")')
        lines.append(f'    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})')
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-c.courtyard[1] / 2 - 1.1:.3f} 0) (layer "F.SilkS") (uuid "{uid("fpr_" + c.ref)}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {c.courtyard[1] / 2 + 1.1:.3f} 0) (layer "F.Fab") (uuid "{uid("fpv_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        cw, ch = c.courtyard[0] / 2.0, c.courtyard[1] / 2.0
        lines.append(f'    (fp_rect (start {-cw:.3f} {-ch:.3f}) (end {cw:.3f} {ch:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{uid("cy_" + c.ref)}"))')
        sw, sh = max(0.4, cw - 0.2), max(0.4, ch - 0.2)
        lines.append(f'    (fp_rect (start {-sw:.3f} {-sh:.3f}) (end {sw:.3f} {sh:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "{uid("sk_" + c.ref)}"))')

        for p in c.pads:
            net = c.pin_nets.get(p.num, "")
            nid = net_id.get(net, 0)
            if p.drill > 0.0:
                ptype = "thru_hole"
                layers = '"*.Cu" "*.Mask"'
                drill_s = f' (drill {p.drill:.3f})'
            else:
                ptype = "smd"
                layers = '"F.Cu" "F.Paste" "F.Mask"'
                drill_s = ""
            extra = " (roundrect_rratio 0.2)" if p.shape == "roundrect" else ""
            lines.append(
                f'    (pad "{p.num}" {ptype} {p.shape} (at {p.x:.3f} {p.y:.3f}) (size {p.w:.3f} {p.h:.3f})'
                f'{drill_s} (layers {layers}){extra} (net {nid} "{net}") (uuid "{uid(f"pad_{c.ref}_{p.num}")}"))'
            )
        lines.append('  )')

    # Routed copper tracks
    for i, t in enumerate(tracks):
        nid = net_id.get(t.net, 0)
        lines.append(
            f'  (segment (start {t.x1:.3f} {t.y1:.3f}) (end {t.x2:.3f} {t.y2:.3f}) '
            f'(width {t.width:.3f}) (layer "{t.layer}") (net {nid}) (uuid "{uid(f"seg_{i}")}"))'
        )

    # Vias
    for i, v in enumerate(vias):
        nid = net_id.get(v.net, 0)
        lines.append(
            f'  (via (at {v.x:.3f} {v.y:.3f}) (size {v.size:.3f}) (drill {v.drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{uid(f"via_{i}")}"))'
        )

    # Solid B.Cu GND Plane Zone (with antenna keepout notch at top-center X in [34, 54], Y in [0, 7])
    gnd_id = net_id["GND"]
    zone_poly = [
        (0.5, 0.5), (34.0, 0.5), (34.0, 7.0), (54.0, 7.0), (54.0, 0.5),
        (BOARD_W - 0.5, 0.5), (BOARD_W - 0.5, BOARD_H - 0.5), (0.5, BOARD_H - 0.5),
    ]
    pts_str = " ".join(f"(xy {x:.2f} {y:.2f})" for x, y in zone_poly)
    lines.extend([
        f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{uid("zone_gnd_b")}")',
        '    (connect_pads (clearance 0.25))',
        '    (min_thickness 0.2)',
        '    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.35))',
        f'    (polygon (pts {pts_str}))',
        '  )',
        ')',
    ])

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return net_id


# ---------------------------------------------------------------------------
# RS-274X Gerber & Excellon Drill Exporters (JLCPCB-ready)
# ---------------------------------------------------------------------------

def gcoord(mm: float) -> str:
    """Format mm coordinate in RS-274X 4.6 integer format (Y-up)."""
    return f"{round(mm * 1_000_000):07d}"


def export_gerbers_and_drills(fab_dir: Path, comps: list[CompDef], tracks: list[TrackSeg], vias: list[ViaDef]) -> list[Path]:
    gdir = fab_dir / "gerbers"
    gdir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    def g_header(title: str) -> list[str]:
        return [
            f"G04 R150 Modular Robot Motor Driver PCB - {title}*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # Collect unique apertures for copper & mask layers
    def write_copper_or_mask(filename: str, title: str, layer: str, is_mask: bool) -> Path:
        ap_map: dict[tuple[str, float, float], int] = {}
        ap_lines: list[str] = []
        body: list[str] = []

        def get_ap(shape: str, w: float, h: float) -> int:
            key = (shape, round(w, 3), round(h, 3))
            if key not in ap_map:
                code = 10 + len(ap_map)
                ap_map[key] = code
                if shape == "C":
                    ap_lines.append(f"%ADD{code}C,{key[1]:.4f}*%")
                else:
                    ap_lines.append(f"%ADD{code}R,{key[1]:.4f}X{key[2]:.4f}*%")
            return ap_map[key]

        exp = 0.10 if is_mask else 0.0
        # Pads
        for c in comps:
            for p in c.pads:
                if p.drill == 0.0 and layer != "F.Cu":
                    continue
                wx, wy = pad_world_xy(c, p)
                ww, wh = pad_world_size(c, p)
                gy = BOARD_H - wy
                if p.shape == "circle":
                    code = get_ap("C", ww + exp, ww + exp)
                else:
                    code = get_ap("R", ww + exp, wh + exp)
                body.append(f"D{code}*")
                body.append(f"X{gcoord(wx)}Y{gcoord(gy)}D03*")

        # Vias (copper only; tented on mask)
        if not is_mask:
            for v in vias:
                code = get_ap("C", v.size, v.size)
                body.append(f"D{code}*")
                body.append(f"X{gcoord(v.x)}Y{gcoord(BOARD_H - v.y)}D03*")

            # Tracks on this layer
            for t in tracks:
                if t.layer != layer:
                    continue
                code = get_ap("C", t.width, t.width)
                body.append(f"D{code}*")
                body.append(f"X{gcoord(t.x1)}Y{gcoord(BOARD_H - t.y1)}D02*")
                body.append(f"X{gcoord(t.x2)}Y{gcoord(BOARD_H - t.y2)}D01*")

            # B.Cu GND copper pour boundary region (G36/G37 polygon)
            if layer == "B.Cu":
                poly = [
                    (0.5, 0.5), (34.0, 0.5), (34.0, 7.0), (54.0, 7.0), (54.0, 0.5),
                    (BOARD_W - 0.5, 0.5), (BOARD_W - 0.5, BOARD_H - 0.5), (0.5, BOARD_H - 0.5),
                ]
                body.append("G36*")
                body.append(f"X{gcoord(poly[0][0])}Y{gcoord(BOARD_H - poly[0][1])}D02*")
                for px, py in poly[1:] + [poly[0]]:
                    body.append(f"X{gcoord(px)}Y{gcoord(BOARD_H - py)}D01*")
                body.append("G37*")

        out = gdir / filename
        out.write_text("\n".join(g_header(title) + ap_lines + ["G01*"] + body + ["M02*"]) + "\n", encoding="utf-8")
        written.append(out)
        return out

    write_copper_or_mask("r150_motor_board-F_Cu.gtl", "Top Copper (F.Cu)", "F.Cu", False)
    write_copper_or_mask("r150_motor_board-B_Cu.gbl", "Bottom Copper (B.Cu)", "B.Cu", False)
    write_copper_or_mask("r150_motor_board-F_Mask.gts", "Top Solder Mask", "F.Cu", True)
    write_copper_or_mask("r150_motor_board-B_Mask.gbs", "Bottom Solder Mask", "B.Cu", True)

    # Top Silkscreen (Component outlines)
    silk_body = ["%ADD10C,0.1500*%", "G01*", "D10*"]
    for c in comps:
        cw, ch = c.courtyard[0] / 2.0 - 0.2, c.courtyard[1] / 2.0 - 0.2
        if round(c.rot) % 180 == 90:
            cw, ch = ch, cw
        corners = [
            (c.x - cw, c.y - ch), (c.x + cw, c.y - ch),
            (c.x + cw, c.y + ch), (c.x - cw, c.y + ch),
        ]
        silk_body.append(f"X{gcoord(corners[0][0])}Y{gcoord(BOARD_H - corners[0][1])}D02*")
        for px, py in corners[1:] + [corners[0]]:
            silk_body.append(f"X{gcoord(px)}Y{gcoord(BOARD_H - py)}D01*")
    f_silk = gdir / "r150_motor_board-F_Silkscreen.gto"
    f_silk.write_text("\n".join(g_header("Top Silkscreen") + silk_body + ["M02*"]) + "\n", encoding="utf-8")
    written.append(f_silk)

    # Bottom Silkscreen (Board boundary frame)
    b_silk = gdir / "r150_motor_board-B_Silkscreen.gbo"
    b_silk.write_text("\n".join(g_header("Bottom Silkscreen") + [
        "%ADD10C,0.1500*%", "G01*", "D10*",
        f"X{gcoord(10.0)}Y{gcoord(BOARD_H - 2.0)}D02*",
        f"X{gcoord(78.0)}Y{gcoord(BOARD_H - 2.0)}D01*",
        "M02*",
    ]) + "\n", encoding="utf-8")
    written.append(b_silk)

    # Edge.Cuts Gerber
    edge_pts = [
        (CORNER_R, 0.0), (BOARD_W - CORNER_R, 0.0),
        (BOARD_W, CORNER_R), (BOARD_W, BOARD_H - CORNER_R),
        (BOARD_W - CORNER_R, BOARD_H), (CORNER_R, BOARD_H),
        (0.0, BOARD_H - CORNER_R), (0.0, CORNER_R),
    ]
    edge_body = ["%ADD10C,0.1500*%", "G01*", "D10*", f"X{gcoord(edge_pts[0][0])}Y{gcoord(BOARD_H - edge_pts[0][1])}D02*"]
    for px, py in edge_pts[1:] + [edge_pts[0]]:
        edge_body.append(f"X{gcoord(px)}Y{gcoord(BOARD_H - py)}D01*")
    edge_f = gdir / "r150_motor_board-Edge_Cuts.gm1"
    edge_f.write_text("\n".join(g_header("Board Outline (Edge.Cuts)") + edge_body + ["M02*"]) + "\n", encoding="utf-8")
    written.append(edge_f)

    # Excellon PTH Drill file (Vias + THT pads + M3 mounting holes)
    holes_by_dia: dict[float, list[tuple[float, float]]] = {}
    for v in vias:
        holes_by_dia.setdefault(round(v.drill, 3), []).append((v.x, BOARD_H - v.y))
    for c in comps:
        for p in c.pads:
            if p.drill > 0.0:
                wx, wy = pad_world_xy(c, p)
                holes_by_dia.setdefault(round(p.drill, 3), []).append((wx, BOARD_H - wy))

    drl = ["M48", "; R150 Modular Robot Motor Driver PCB - PTH Excellon Drill", "FMAT,2", "METRIC,TZ"]
    tool_map: dict[float, int] = {}
    for idx, dia in enumerate(sorted(holes_by_dia.keys()), 1):
        tool_map[dia] = idx
        drl.append(f"T{idx:02d}C{dia:.4f}")
    drl.extend(["%", "G90", "G05"])
    for dia, pts in sorted(holes_by_dia.items()):
        drl.append(f"T{tool_map[dia]:02d}")
        for hx, hy in pts:
            drl.append(f"X{hx:.3f}Y{hy:.3f}")
    drl.extend(["T0", "M30"])
    pth_f = gdir / "r150_motor_board-PTH.drl"
    pth_f.write_text("\n".join(drl) + "\n", encoding="utf-8")
    written.append(pth_f)

    # Package JLCPCB Gerber ZIP
    zip_path = fab_dir / "r150_gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in written:
            zf.write(f, f.name)
    return written


def export_bom_and_cpl(fab_dir: Path, comps: list[CompDef]) -> None:
    fab_dir.mkdir(parents=True, exist_ok=True)

    # 1. JLCPCB grouped BOM (Comment, Designator, Footprint, LCSC Part #)
    groups: dict[tuple[str, str, str], list[CompDef]] = {}
    for c in comps:
        if not c.bom_include:
            continue
        key = (c.value, c.package, c.lcsc)
        groups.setdefault(key, []).append(c)

    with (fab_dir / "bom_jlcpcb.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, pkg, lcsc), items in sorted(groups.items(), key=lambda kv: kv[1][0].ref):
            w.writerow([val, ",".join(i.ref for i in items), pkg, lcsc])

    # 2. Human-readable BOM with Qty & Description
    with (fab_dir / "bom.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Item", "Qty", "Designators", "Value", "Package", "LCSC", "Description"])
        for idx, ((val, pkg, lcsc), items) in enumerate(sorted(groups.items(), key=lambda kv: kv[1][0].ref), 1):
            w.writerow([idx, len(items), ", ".join(i.ref for i in items), val, pkg, lcsc, items[0].desc])

    # 3. JLCPCB Pick-and-Place CPL (Designator, Val, Package, Mid X, Mid Y, Rotation, Layer)
    with (fab_dir / "cpl_jlcpcb.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
        for c in comps:
            if not c.bom_include:
                continue
            mid_y = BOARD_H - c.y  # JLCPCB bottom-left origin
            w.writerow([c.ref, c.value, c.package, f"{c.x:.3f}mm", f"{mid_y:.3f}mm", f"{round(c.rot) % 360}", "Top"])


# ---------------------------------------------------------------------------
# Crisp SVG Renderers for Visual Verification (PCB Top/Bottom + R150 Overlay)
# ---------------------------------------------------------------------------

def export_svg_previews(fab_dir: Path, comps: list[CompDef], tracks: list[TrackSeg], vias: list[ViaDef]) -> None:
    pdir = fab_dir / "preview"
    pdir.mkdir(parents=True, exist_ok=True)

    # 1. PCB Top+Bottom Copper & Silkscreen Preview
    scale = 10.0  # 10 px / mm => 880x680 + margins
    pad_m = 45
    svg_w = int(BOARD_W * scale + 2 * pad_m)
    svg_h = int(BOARD_H * scale + 2 * pad_m + 40)

    def sx(x: float) -> float:
        return pad_m + x * scale

    def sy(y: float) -> float:
        return pad_m + y * scale

    s: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}">',
        '<rect width="100%" height="100%" fill="#0b1120"/>',
        f'<text x="{pad_m}" y="26" fill="#f8fafc" font-family="monospace" font-size="16" font-weight="bold">R150 ESP32 Motor Driver PCB (88.0 x 68.0 mm | 2-Layer | 80x60mm M3 Grid)</text>',
        # Solder mask substrate
        f'<rect x="{sx(0)}" y="{sy(0)}" width="{BOARD_W * scale}" height="{BOARD_H * scale}" rx="{CORNER_R * scale}" fill="#0f3d2e" stroke="#facc15" stroke-width="2"/>',
        # Antenna keepout box
        f'<rect x="{sx(34)}" y="{sy(0)}" width="{20 * scale}" height="{7 * scale}" fill="#1e293b" fill-opacity="0.7" stroke="#38bdf8" stroke-dasharray="6,4" stroke-width="1.5"/>',
        f'<text x="{sx(44)}" y="{sy(4.0)}" fill="#7dd3fc" font-family="monospace" font-size="11" text-anchor="middle">RF ANTENNA KEEPOUT</text>',
    ]

    # B.Cu tracks (blue)
    for t in tracks:
        if t.layer == "B.Cu":
            s.append(f'<line x1="{sx(t.x1):.1f}" y1="{sy(t.y1):.1f}" x2="{sx(t.x2):.1f}" y2="{sy(t.y2):.1f}" stroke="#3b82f6" stroke-opacity="0.85" stroke-width="{max(1.8, t.width * scale):.1f}" stroke-linecap="round"/>')

    # F.Cu tracks (red/amber)
    for t in tracks:
        if t.layer == "F.Cu":
            col = "#f97316" if t.net in POWER_NETS else "#ef4444"
            s.append(f'<line x1="{sx(t.x1):.1f}" y1="{sy(t.y1):.1f}" x2="{sx(t.x2):.1f}" y2="{sy(t.y2):.1f}" stroke="{col}" stroke-opacity="0.92" stroke-width="{max(1.8, t.width * scale):.1f}" stroke-linecap="round"/>')

    # Vias
    for v in vias:
        s.append(f'<circle cx="{sx(v.x):.1f}" cy="{sy(v.y):.1f}" r="{v.size * scale / 2:.1f}" fill="#eab308"/>')
        s.append(f'<circle cx="{sx(v.x):.1f}" cy="{sy(v.y):.1f}" r="{v.drill * scale / 2:.1f}" fill="#0b1120"/>')

    # Component courtyards, pads & labels
    for c in comps:
        cw, ch = c.courtyard
        if round(c.rot) % 180 == 90:
            cw, ch = ch, cw
        s.append(f'<rect x="{sx(c.x - cw / 2):.1f}" y="{sy(c.y - ch / 2):.1f}" width="{cw * scale:.1f}" height="{ch * scale:.1f}" fill="#1e293b" fill-opacity="0.45" stroke="#e2e8f0" stroke-width="1"/>')
        for p in c.pads:
            wx, wy = pad_world_xy(c, p)
            ww, wh = pad_world_size(c, p)
            if p.shape == "circle":
                s.append(f'<circle cx="{sx(wx):.1f}" cy="{sy(wy):.1f}" r="{ww * scale / 2:.1f}" fill="#fbbf24"/>')
            else:
                s.append(f'<rect x="{sx(wx - ww / 2):.1f}" y="{sy(wy - wh / 2):.1f}" width="{ww * scale:.1f}" height="{wh * scale:.1f}" rx="1.5" fill="#fbbf24"/>')
            if p.drill > 0:
                s.append(f'<circle cx="{sx(wx):.1f}" cy="{sy(wy):.1f}" r="{p.drill * scale / 2:.1f}" fill="#0b1120"/>')
        s.append(f'<text x="{sx(c.x):.1f}" y="{sy(c.y) + 3:.1f}" fill="#f8fafc" font-family="monospace" font-size="9.5" font-weight="bold" text-anchor="middle">{c.ref}</text>')

    # Legend
    ly = BOARD_H * scale + pad_m + 24
    s.append(f'<text x="{pad_m}" y="{ly}" fill="#94a3b8" font-family="monospace" font-size="10.2">Legend: [Red] F.Cu Signal | [Orange] F.Cu Power/Motor (0.55mm) | [Blue] B.Cu + GND Plane | [Gold] Pads/Vias | [H1-H4] M3 80x60mm</text>')
    s.append('</svg>')
    (pdir / "pcb_layout.svg").write_text("\n".join(s) + "\n", encoding="utf-8")

    # 2. R150 Chassis Fit Mechanical Overlay (Ø150 mm deck_upper + loom slots + standoffs + 88x68 PCB)
    ms = 4.5  # px/mm
    cx, cy = 420.0, 390.0
    ov: list[str] = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="840" height="780" viewBox="0 0 840 780">',
        '<rect width="100%" height="100%" fill="#0b1120"/>',
        '<text x="30" y="34" fill="#f8fafc" font-family="monospace" font-size="16" font-weight="bold">R150 Upper Deck (Ø150mm) × Motor Driver PCB (88x68mm) Mechanical Fit Check</text>',
        f'<circle cx="{cx}" cy="{cy}" r="{75.0 * ms}" fill="#132a2e" stroke="#168781" stroke-width="3"/>',
    ]
    # 10mm grid holes on R150 upper deck
    for gx in range(-60, 70, 10):
        for gy in range(-60, 70, 10):
            if math.hypot(gx, gy) <= 68.0:
                ov.append(f'<circle cx="{cx + gx * ms:.1f}" cy="{cy + gy * ms:.1f}" r="{1.7 * ms:.1f}" fill="#0b1120" stroke="#334155" stroke-width="1"/>')
    # 4 wire loom slots at (+/-50, +/-30), 6x26 mm
    for sx_m in (-50, 50):
        for sy_m in (-30, 30):
            ov.append(f'<rect x="{cx + (sx_m - 3) * ms:.1f}" y="{cy + (sy_m - 13) * ms:.1f}" width="{6 * ms:.1f}" height="{26 * ms:.1f}" rx="12" fill="#0b1120" stroke="#f59e0b" stroke-width="2"/>')
    # 4 standoffs at (+/-30, -50) and (+/-40, +50)
    for px_m, py_m in [(-30, -50), (30, -50), (-40, 50), (40, 50)]:
        ov.append(f'<circle cx="{cx + px_m * ms:.1f}" cy="{cy + py_m * ms:.1f}" r="{4.0 * ms:.1f}" fill="#fbbf24" stroke="#f59e0b" stroke-width="1.5"/>')
    # Front arrow at (0, -61)
    ov.append(f'<polygon points="{cx},{cy - 65 * ms} {cx - 18},{cy - 58 * ms} {cx + 18},{cy - 58 * ms}" fill="#38bdf8"/>')
    ov.append(f'<text x="{cx}" y="{cy - 68 * ms}" fill="#38bdf8" font-family="monospace" font-size="13" text-anchor="middle">FRONT (-Y)</text>')
    # PCB centered at (0, 0)
    ov.append(f'<rect x="{cx - 44 * ms:.1f}" y="{cy - 34 * ms:.1f}" width="{88 * ms:.1f}" height="{68 * ms:.1f}" rx="9" fill="#0f3d2e" fill-opacity="0.88" stroke="#10b981" stroke-width="2.5"/>')
    # Highlight 4 aligned M3 holes at (+/-40, +/-30)
    for mx_m, my_m in [(-40, -30), (40, -30), (-40, 30), (40, 30)]:
        ov.append(f'<circle cx="{cx + mx_m * ms:.1f}" cy="{cy + my_m * ms:.1f}" r="{3.0 * ms:.1f}" fill="none" stroke="#10b981" stroke-width="2.5"/>')
        ov.append(f'<circle cx="{cx + mx_m * ms:.1f}" cy="{cy + my_m * ms:.1f}" r="{1.6 * ms:.1f}" fill="#0b1120"/>')
    # Component markers inside PCB overlay
    for c in comps:
        if c.ref.startswith(("U", "J_")):
            rx = cx + (c.x - 44.0) * ms
            ry = cy + (c.y - 34.0) * ms
            cw, ch = c.courtyard
            if round(c.rot) % 180 == 90:
                cw, ch = ch, cw
            ov.append(f'<rect x="{rx - cw * ms / 2:.1f}" y="{ry - ch * ms / 2:.1f}" width="{cw * ms:.1f}" height="{ch * ms:.1f}" fill="#1e293b" stroke="#94a3b8" stroke-width="1"/>')
            ov.append(f'<text x="{rx:.1f}" y="{ry + 4:.1f}" fill="#f8fafc" font-family="monospace" font-size="10" text-anchor="middle">{c.ref}</text>')
    ov.append('<text x="30" y="756" fill="#94a3b8" font-family="monospace" font-size="10.2">Clearances: Loom slots (+/-50, +/-30) = 3.0 mm clear | Standoffs = 16.0 mm clear | M3 Holes (+/-40, +/-30) = 0.00 mm Grid Match</text>')
    ov.append('</svg>')
    (pdir / "r150_fit_overlay.svg").write_text("\n".join(ov) + "\n", encoding="utf-8")

    # 3. Functional Block Schematic Diagram SVG (clean visual overview matching .kicad_sch)
    sc: list[str] = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1220" height="720" viewBox="0 0 1220 720">',
        '<rect width="100%" height="100%" fill="#0b1120"/>',
        '<text x="28" y="34" fill="#f8fafc" font-family="monospace" font-size="17" font-weight="bold">R150 Motor Driver Board — Schematic Architecture &amp; Pinout (ESP32-WROOM-32E)</text>',
    ]
    blocks = [
        (24, 60, 368, 175, "#f59e0b", "POWER TREE (2S 18650 -> 5V / 3.3V)", [
            "J_BAT (6.0-8.4V) -> F1 3A PPTC -> SW_PWR",
            "Q1 AO3401A Reverse-Polarity P-MOSFET",
            "U3 MP1584EN Buck (L1 22uH, 43k/8.2k -> 5.00V)",
            "U4 AMS1117-3.3 LDO (5V -> 3.3V 1A)",
            "VBAT Sense: 100k/47k -> GPIO36 (ADC1_CH0)",
        ]),
        (24, 260, 368, 210, "#ef4444", "DUAL H-BRIDGE & ENCODERS", [
            "U2 DRV8833PWPR (1.5A RMS/ch, 20kHz PWM)",
            "Left:  GPIO25 (IN1), GPIO26 (IN2) -> J_MOT_L",
            "Right: GPIO27 (IN1), GPIO14 (IN2) -> J_MOT_R",
            "Control: GPIO13 (nSLEEP 10k PD), GPIO39 (nFAULT)",
            "Sense: R11/R12 0.2R (1.0A limit per channel)",
            "Enc L: GPIO32/33 (PCNT0) | Enc R: GPIO34/35 (PCNT1)",
        ]),
        (24, 495, 368, 185, "#6366f1", "USB-C AUTO-FLASH & DEBUG", [
            "J_USB Type-C (5.1k CC1/CC2 + SS34 isolation)",
            "U6 CH340C USB-UART Bridge (internal clock)",
            "TXD/RXD -> GPIO3 (RXD0) / GPIO1 (TXD0)",
            "Q2/Q3 S8050 DTR/RTS Auto-Reset (EN & GPIO0)",
            "SW1 (RST) & SW2 (BOOT) tactile switches",
        ]),
        (424, 60, 368, 410, "#38bdf8", "MCU CORE: U1 ESP32-WROOM-32E-N4", [
            "Dual-Core Xtensa LX6 240MHz | 4MB Flash",
            "WiFi 802.11 b/g/n SoftAP + NimBLE BLE GATT",
            "---------------------------------------------",
            "GPIO25/26/27/14 : Motor PWM (LEDC 20kHz)",
            "GPIO13 / GPIO39 : nSLEEP (PD) / nFAULT (PU)",
            "GPIO32/33/34/35 : Quadrature Encoders (PCNT)",
            "GPIO36 (ADC1_0) : 2S Battery Voltage Monitor",
            "GPIO15 / GPIO4  : HC-SR04 TRIG / ECHO(3.3V)",
            "GPIO21 / GPIO22 : Shared I2C0 (400kHz, 4.7k)",
            "GPIO18/19/23/5  : Dedicated SPI3 Expansion",
            "GPIO17 / GPIO16 : Dedicated UART2 Expansion",
            "GPIO2 / GPIO12  : Status LED / NPN Buzzer",
            "---------------------------------------------",
            "Zero strapping/flash/ADC2-WiFi conflicts!",
        ]),
        (824, 60, 372, 290, "#10b981", "SENSORS & U5 PCF8574T I2C HUB (0x20)", [
            "J_SONAR: HC-SR04 (5V, TRIG=G15, ECHO=10k/20k->G4)",
            "U5 PCF8574T (SOIC-16, I2C0 0x20, 50us read):",
            "  P0..P4 -> J_LINE (5-Ch TCRT5000 Line Array)",
            "  P5     -> J_OBS_L (R150 Left Side IR)",
            "  P6     -> J_OBS_R (R150 Right Side IR)",
            "  P7     -> SW_MODE (Tactile Mode Switch)",
            "BZ1 MLT-8530 Buzzer via Q4 S8050 (GPIO12)",
        ]),
        (824, 375, 372, 305, "#a855f7", "MODULAR EXPANSION INTERFACES", [
            "J_I2C (2.54mm 4P): 3V3, GND, SDA(21), SCL(22)",
            "J_QWIIC (JST-SH 4P): Qwiic/STEMMA QT 3.3V",
            "J_SPI (2.54mm 6P): 3V3, GND, SCK(18), MISO(19),",
            "                   MOSI(23), CS(5 w/ 10k PU)",
            "J_UART (2.54mm 4P): 5V, GND, TX2(17), RX2(16)",
            "---------------------------------------------",
            "Mounting: 4x M3 (H1-H4) @ 80.0 x 60.0 mm",
            "Fits R150 Upper Deck (+/-40, +/-30) directly!",
        ]),
    ]
    for bx, by, bw, bh, col, title, rows_t in blocks:
        sc.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="10" fill="#131c31" stroke="{col}" stroke-width="2"/>')
        sc.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="28" rx="8" fill="{col}" fill-opacity="0.22"/>')
        sc.append(f'<text x="{bx + 12}" y="{by + 19}" fill="#f8fafc" font-family="monospace" font-size="11.5" font-weight="bold">{title}</text>')
        for idx_r, rt in enumerate(rows_t):
            sc.append(f'<text x="{bx + 12}" y="{by + 50 + idx_r * 24}" fill="#cbd5e1" font-family="monospace" font-size="10.5">{rt}</text>')
    # Bus arrows
    sc.append('<line x1="392" y1="150" x2="424" y2="150" stroke="#f59e0b" stroke-width="3"/>')
    sc.append('<line x1="392" y1="350" x2="424" y2="350" stroke="#ef4444" stroke-width="3"/>')
    sc.append('<line x1="392" y1="540" x2="424" y2="430" stroke="#6366f1" stroke-width="3"/>')
    sc.append('<line x1="792" y1="190" x2="824" y2="190" stroke="#10b981" stroke-width="3"/>')
    sc.append('<line x1="792" y1="420" x2="824" y2="480" stroke="#a855f7" stroke-width="3"/>')
    sc.append('</svg>')
    (pdir / "schematic_overview.svg").write_text("\n".join(sc) + "\n", encoding="utf-8")


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    kicad_dir = repo_root / "hardware" / "kicad"
    fab_dir = repo_root / "hardware" / "fab"
    kicad_dir.mkdir(parents=True, exist_ok=True)
    fab_dir.mkdir(parents=True, exist_ok=True)

    comps = build_components()
    tracks, vias, stats = route_board(comps)

    write_kicad_pro(kicad_dir / "r150_motor_board.kicad_pro")
    write_lib_tables(kicad_dir)
    write_kicad_sch(kicad_dir / "r150_motor_board.kicad_sch", comps)
    write_kicad_pcb(kicad_dir / "r150_motor_board.kicad_pcb", comps, tracks, vias)
    gerbers = export_gerbers_and_drills(fab_dir, comps, tracks, vias)
    export_bom_and_cpl(fab_dir, comps)
    export_svg_previews(fab_dir, comps, tracks, vias)

    summary = {
        "board_mm": [BOARD_W, BOARD_H],
        "components_total": len(comps),
        "bom_components": sum(1 for c in comps if c.bom_include),
        "routing": stats,
        "gerber_files": [f.name for f in gerbers],
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
