#!/usr/bin/env python3
"""Parametric KiCad 8 Project, Manufacturing (Gerber/Drill/BOM/CPL), and Engineering SVG Generator
for Maker Guild Project #31 — IoT Aquarium Controller (80.0 x 60.0 mm, 2-layer FR4).

Mechanically synchronized 1:1 with upstream IP65 enclosure (20261231-7db2c2ab):
- Board outline: 80.0 x 60.0 mm, 1.6 mm thick, 2.0 mm corner radius
- Mounting holes: 4x Ø3.2 mm NPTH at (4,4), (76,4), (4,56), (76,56) (72 x 52 mm pitch)
- Front terminals aligned with PG7 glands: R1+2 (J3), R3 LED (J5), R4 Servo (J6), DC (J2)
- Rear connectors aligned with PG7 glands: T DS18B20 (J7), pH Probe (J8)
- Top 6-LED status bar (LED1..LED6) visible through transparent PC lid
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KICAD_DIR = ROOT / "kicad"
MFG_DIR = ROOT / "manufacturing"
GERBER_DIR = MFG_DIR / "gerber"
DOCS_DIR = ROOT / "docs"

BOARD_W = 80.0
BOARD_H = 60.0
CORNER_R = 2.0


def det_uuid(seed: str) -> str:
    h = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return f"{h[0:8]}-{h[8:12]}-4{h[13:16]}-a{h[17:20]}-{h[20:32]}"


@dataclass
class PadDef:
    num: str
    x: float  # relative to component origin (before rotation)
    y: float
    w: float
    h: float
    pad_type: str  # "smd", "thru_hole", "np_thru_hole"
    shape: str = "rect"  # "rect", "oval", "circle", "roundrect"
    drill: float = 0.0
    net: str = ""


@dataclass
class ComponentDef:
    ref: str
    value: str
    footprint: str
    symbol: str
    lcsc: str
    mpn: str
    desc: str
    unit_price_usd: float
    x: float
    y: float
    rot: float
    bw: float  # courtyard width (unrotated)
    bh: float  # courtyard height (unrotated)
    height_mm: float
    smt: bool = True
    pads: list[PadDef] = field(default_factory=list)
    sch_x: float = 0.0
    sch_y: float = 0.0
    sch_group: str = ""

    def transformed_pads(self) -> list[tuple[PadDef, float, float, float, float]]:
        rad = math.radians(-self.rot)  # KiCad CCW rotation in Y-down screen coords
        ca, sa = math.cos(rad), math.sin(rad)
        out = []
        for p in self.pads:
            rx = p.x * ca - p.y * sa
            ry = p.x * sa + p.y * ca
            pw, ph = (p.h, p.w) if (round(self.rot) % 180 == 90) else (p.w, p.h)
            out.append((p, round(self.x + rx, 3), round(self.y + ry, 3), pw, ph))
        return out

    def courtyard_bbox(self) -> tuple[float, float, float, float]:
        w, h = (self.bh, self.bw) if (round(self.rot) % 180 == 90) else (self.bw, self.bh)
        return (self.x - w / 2.0, self.y - h / 2.0, self.x + w / 2.0, self.y + h / 2.0)


@dataclass
class TraceDef:
    net: str
    layer: str  # "F.Cu" or "B.Cu"
    width: float
    pts: list[tuple[float, float]]


@dataclass
class ViaDef:
    net: str
    x: float
    y: float
    dia: float = 0.6
    drill: float = 0.3


# =========================================================================
# Footprint Pad Builders (Standard IPC-7351 / Manufacturer Dimensions, mm)
# =========================================================================
def pads_0805(n1: str, n2: str) -> list[PadDef]:
    return [
        PadDef("1", -0.95, 0.0, 1.0, 1.3, "smd", "roundrect", 0.0, n1),
        PadDef("2", 0.95, 0.0, 1.0, 1.3, "smd", "roundrect", 0.0, n2),
    ]


def pads_1206(n1: str, n2: str) -> list[PadDef]:
    return [
        PadDef("1", -1.5, 0.0, 1.2, 1.7, "smd", "roundrect", 0.0, n1),
        PadDef("2", 1.5, 0.0, 1.2, 1.7, "smd", "roundrect", 0.0, n2),
    ]


def pads_2512(n1: str, n2: str) -> list[PadDef]:
    return [
        PadDef("1", -2.9, 0.0, 1.4, 3.2, "smd", "roundrect", 0.0, n1),
        PadDef("2", 2.9, 0.0, 1.4, 3.2, "smd", "roundrect", 0.0, n2),
    ]


def pads_sot23(n1: str, n2: str, n3: str) -> list[PadDef]:
    return [
        PadDef("1", -0.95, 1.1, 0.6, 0.8, "smd", "roundrect", 0.0, n1),
        PadDef("2", 0.95, 1.1, 0.6, 0.8, "smd", "roundrect", 0.0, n2),
        PadDef("3", 0.0, -1.1, 0.6, 0.8, "smd", "roundrect", 0.0, n3),
    ]


def pads_sot23_5(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -0.95, 1.3, 0.6, 0.9, "smd", "roundrect", 0.0, nets[0]),
        PadDef("2", 0.0, 1.3, 0.6, 0.9, "smd", "roundrect", 0.0, nets[1]),
        PadDef("3", 0.95, 1.3, 0.6, 0.9, "smd", "roundrect", 0.0, nets[2]),
        PadDef("4", 0.95, -1.3, 0.6, 0.9, "smd", "roundrect", 0.0, nets[3]),
        PadDef("5", -0.95, -1.3, 0.6, 0.9, "smd", "roundrect", 0.0, nets[4]),
    ]


def pads_sot23_6(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -0.95, 1.3, 0.55, 0.9, "smd", "roundrect", 0.0, nets[0]),
        PadDef("2", 0.0, 1.3, 0.55, 0.9, "smd", "roundrect", 0.0, nets[1]),
        PadDef("3", 0.95, 1.3, 0.55, 0.9, "smd", "roundrect", 0.0, nets[2]),
        PadDef("4", 0.95, -1.3, 0.55, 0.9, "smd", "roundrect", 0.0, nets[3]),
        PadDef("5", 0.0, -1.3, 0.55, 0.9, "smd", "roundrect", 0.0, nets[4]),
        PadDef("6", -0.95, -1.3, 0.55, 0.9, "smd", "roundrect", 0.0, nets[5]),
    ]


def pads_sot223(n1: str, n2: str, n3: str, n4: str) -> list[PadDef]:
    return [
        PadDef("1", -2.3, 3.1, 1.0, 1.6, "smd", "roundrect", 0.0, n1),
        PadDef("2", 0.0, 3.1, 1.0, 1.6, "smd", "roundrect", 0.0, n2),
        PadDef("3", 2.3, 3.1, 1.0, 1.6, "smd", "roundrect", 0.0, n3),
        PadDef("4", 0.0, -3.1, 3.2, 1.6, "smd", "roundrect", 0.0, n4),
    ]


def pads_soic8(nets: list[str]) -> list[PadDef]:
    pads = []
    for i in range(4):
        pads.append(PadDef(str(i + 1), -2.7, -1.905 + i * 1.27, 1.5, 0.6, "smd", "roundrect", 0.0, nets[i]))
    for i in range(4):
        pads.append(PadDef(str(5 + i), 2.7, 1.905 - i * 1.27, 1.5, 0.6, "smd", "roundrect", 0.0, nets[4 + i]))
    return pads


def pads_sop16(nets: list[str]) -> list[PadDef]:
    pads = []
    for i in range(8):
        pads.append(PadDef(str(i + 1), -2.7, -4.445 + i * 1.27, 1.5, 0.6, "smd", "roundrect", 0.0, nets[i]))
    for i in range(8):
        pads.append(PadDef(str(9 + i), 2.7, 4.445 - i * 1.27, 1.5, 0.6, "smd", "roundrect", 0.0, nets[8 + i]))
    return pads


def pads_sma(n1: str, n2: str) -> list[PadDef]:
    return [
        PadDef("1", -2.0, 0.0, 1.6, 1.7, "smd", "roundrect", 0.0, n1),
        PadDef("2", 2.0, 0.0, 1.6, 1.7, "smd", "roundrect", 0.0, n2),
    ]


def pads_smb(n1: str, n2: str) -> list[PadDef]:
    return [
        PadDef("1", -2.2, 0.0, 1.8, 2.2, "smd", "roundrect", 0.0, n1),
        PadDef("2", 2.2, 0.0, 1.8, 2.2, "smd", "roundrect", 0.0, n2),
    ]


def pads_esp32_wroom(pin_nets: dict[int, str]) -> list[PadDef]:
    """ESP32-WROOM-32E castellated 38+1 pin footprint (18.0 x 25.5 mm, antenna at -Y)."""
    pads: list[PadDef] = []
    # Left side: pins 1..14 (top to bottom, pitch 1.27 mm, starting y = -3.7)
    for i in range(14):
        pnum = i + 1
        pads.append(PadDef(str(pnum), -8.5, -3.7 + i * 1.27, 1.6, 0.85, "smd", "roundrect", 0.0, pin_nets.get(pnum, "")))
    # Bottom side: pins 15..24 (left to right, pitch 1.27 mm)
    for i in range(10):
        pnum = 15 + i
        pads.append(PadDef(str(pnum), -5.715 + i * 1.27, 12.25, 0.85, 1.6, "smd", "roundrect", 0.0, pin_nets.get(pnum, "")))
    # Right side: pins 25..38 (bottom to top, pitch 1.27 mm)
    for i in range(14):
        pnum = 25 + i
        pads.append(PadDef(str(pnum), 8.5, 12.81 - i * 1.27, 1.6, 0.85, "smd", "roundrect", 0.0, pin_nets.get(pnum, "")))
    # Thermal GND pad 39
    pads.append(PadDef("39", 0.0, 4.0, 5.0, 5.0, "smd", "rect", 0.0, "GND"))
    return pads


def pads_srd_relay(coil1: str, coil2: str, com: str, no: str, nc: str) -> list[PadDef]:
    """Songle SRD-05VDC-SL-C 5-pin SPDT relay (15.5 x 19.0 mm vertical)."""
    return [
        PadDef("1", -6.0, -6.1, 2.2, 2.2, "thru_hole", "circle", 1.1, coil1),
        PadDef("2", 6.0, -6.1, 2.2, 2.2, "thru_hole", "circle", 1.1, coil2),
        PadDef("3", 0.0, -6.1, 2.6, 2.6, "thru_hole", "oval", 1.3, com),
        PadDef("4", -6.0, 6.1, 2.6, 2.6, "thru_hole", "circle", 1.3, no),
        PadDef("5", 6.0, 6.1, 2.6, 2.6, "thru_hole", "circle", 1.3, nc),
    ]


def pads_terminal_508(nets: list[str]) -> list[PadDef]:
    n = len(nets)
    x0 = -(n - 1) * 5.08 / 2.0
    return [
        PadDef(str(i + 1), round(x0 + i * 5.08, 3), 0.0, 2.8, 2.8, "thru_hole", "circle" if i > 0 else "rect", 1.3, net)
        for i, net in enumerate(nets)
    ]


def pads_header_254(nets: list[str]) -> list[PadDef]:
    n = len(nets)
    x0 = -(n - 1) * 2.54 / 2.0
    return [
        PadDef(str(i + 1), round(x0 + i * 2.54, 3), 0.0, 1.8, 1.8, "thru_hole", "circle" if i > 0 else "rect", 1.0, net)
        for i, net in enumerate(nets)
    ]


def pads_usbc_16p() -> list[PadDef]:
    """HRO TYPE-C-31-M-12 16-pin USB-C receptacle."""
    return [
        PadDef("A1", -3.2, -3.5, 0.6, 1.2, "smd", "roundrect", 0.0, "GND"),
        PadDef("A4", -2.4, -3.5, 0.6, 1.2, "smd", "roundrect", 0.0, "VBUS_RAW"),
        PadDef("A5", -1.25, -3.5, 0.4, 1.2, "smd", "roundrect", 0.0, "USB_CC1"),
        PadDef("A6", -0.25, -3.5, 0.4, 1.2, "smd", "roundrect", 0.0, "USB_DP"),
        PadDef("A7", 0.25, -3.5, 0.4, 1.2, "smd", "roundrect", 0.0, "USB_DN"),
        PadDef("B5", 1.25, -3.5, 0.4, 1.2, "smd", "roundrect", 0.0, "USB_CC2"),
        PadDef("B4", 2.4, -3.5, 0.6, 1.2, "smd", "roundrect", 0.0, "VBUS_RAW"),
        PadDef("B1", 3.2, -3.5, 0.6, 1.2, "smd", "roundrect", 0.0, "GND"),
        PadDef("S1", -4.32, -2.0, 1.2, 2.0, "thru_hole", "oval", 0.8, "GND"),
        PadDef("S2", 4.32, -2.0, 1.2, 2.0, "thru_hole", "oval", 0.8, "GND"),
        PadDef("S3", -4.32, 1.8, 1.2, 2.0, "thru_hole", "oval", 0.8, "GND"),
        PadDef("S4", 4.32, 1.8, 1.2, 2.0, "thru_hole", "oval", 0.8, "GND"),
    ]


def pads_radial_cap(n_pos: str, n_neg: str) -> list[PadDef]:
    return [
        PadDef("1", -1.75, 0.0, 2.0, 2.0, "thru_hole", "rect", 0.9, n_pos),
        PadDef("2", 1.75, 0.0, 2.0, 2.0, "thru_hole", "circle", 0.9, n_neg),
    ]


def pads_tact_sw(n1: str, n2: str) -> list[PadDef]:
    return [
        PadDef("1", -2.2, -1.0, 1.2, 1.0, "smd", "roundrect", 0.0, n1),
        PadDef("2", 2.2, -1.0, 1.2, 1.0, "smd", "roundrect", 0.0, n2),
        PadDef("3", -2.2, 1.0, 1.2, 1.0, "smd", "roundrect", 0.0, n1),
        PadDef("4", 2.2, 1.0, 1.2, 1.0, "smd", "roundrect", 0.0, n2),
    ]


def pads_buzzer(n_pos: str, n_neg: str) -> list[PadDef]:
    return [
        PadDef("1", -3.2, 0.0, 2.0, 2.6, "smd", "roundrect", 0.0, n_pos),
        PadDef("2", 3.2, 0.0, 2.0, 2.6, "smd", "roundrect", 0.0, n_neg),
    ]


def pads_mounting_hole() -> list[PadDef]:
    return [PadDef("1", 0.0, 0.0, 3.2, 3.2, "np_thru_hole", "circle", 3.2, "")]


# =========================================================================
# Complete Circuit & Board Definition
# =========================================================================
def build_design() -> tuple[list[ComponentDef], list[TraceDef], list[ViaDef]]:
    esp_pins = {
        1: "GND",
        2: "+3V3",
        3: "ESP_EN",
        6: "PH_ADC",         # GPIO34 ADC1_CH6
        7: "PUMP_ISENSE",    # GPIO35 ADC1_CH7
        9: "BTN_USER",       # GPIO33
        10: "RELAY_HEATER",  # GPIO25
        11: "RELAY_PUMP",    # GPIO26
        12: "LED_PWM",       # GPIO27
        15: "GND",
        25: "ESP_IO0",       # GPIO0 (Boot)
        26: "ONEWIRE_DQ",    # GPIO4 (DS18B20)
        27: "BUZZER_OUT",    # GPIO16
        28: "SERVO_PWM",     # GPIO17
        30: "LED_WIFI",      # GPIO18
        31: "LED_HEATER",    # GPIO19
        33: "LED_PUMP",      # GPIO21
        34: "UART_RX",       # GPIO3
        35: "UART_TX",       # GPIO1
        36: "LED_LIGHT",     # GPIO22
        37: "LED_ALARM",     # GPIO23
        38: "GND",
    }

    comps: list[ComponentDef] = [
        # --- 4x Mounting Holes matching upstream IP65 enclosure (72x52mm pitch) ---
        ComponentDef("H1", "M3_NPTH_3.2mm", "MountingHole:MountingHole_3.2mm_M3", "Mechanical:MountingHole",
                     "", "M3_NPTH", "Enclosure M3 mounting hole TL", 0.0, 4.0, 4.0, 0, 6.2, 6.2, 0.0, False,
                     pads_mounting_hole(), 30, 30, "MECH"),
        ComponentDef("H2", "M3_NPTH_3.2mm", "MountingHole:MountingHole_3.2mm_M3", "Mechanical:MountingHole",
                     "", "M3_NPTH", "Enclosure M3 mounting hole TR", 0.0, 76.0, 4.0, 0, 6.2, 6.2, 0.0, False,
                     pads_mounting_hole(), 45, 30, "MECH"),
        ComponentDef("H3", "M3_NPTH_3.2mm", "MountingHole:MountingHole_3.2mm_M3", "Mechanical:MountingHole",
                     "", "M3_NPTH", "Enclosure M3 mounting hole BL", 0.0, 4.0, 56.0, 0, 6.2, 6.2, 0.0, False,
                     pads_mounting_hole(), 60, 30, "MECH"),
        ComponentDef("H4", "M3_NPTH_3.2mm", "MountingHole:MountingHole_3.2mm_M3", "Mechanical:MountingHole",
                     "", "M3_NPTH", "Enclosure M3 mounting hole BR", 0.0, 76.0, 56.0, 0, 6.2, 6.2, 0.0, False,
                     pads_mounting_hole(), 75, 30, "MECH"),

        # --- Core MCU ---
        ComponentDef("U1", "ESP32-WROOM-32E-N4", "RF_Module:ESP32-WROOM-32E", "RF_Module:ESP32-WROOM-32E",
                     "C701341", "ESP32-WROOM-32E-N4", "Wi-Fi/BLE MCU 4MB Flash", 2.40,
                     46.0, 13.0, 0, 18.0, 25.2, 3.2, True, pads_esp32_wroom(esp_pins), 150, 95, "MCU"),

        # --- USB-C + USB-UART Auto-Bootloader ---
        ComponentDef("J1", "USB-C-16P", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "Connector:USB_C_Receptacle_USB2.0_16P",
                     "C165948", "TYPE-C-31-M-12", "USB-C 5V Power & Programming Port", 0.25,
                     76.0, 31.5, 90, 9.0, 7.6, 3.3, True, pads_usbc_16p(), 40, 75, "PWR"),
        ComponentDef("F1", "2A_PTC", "Fuse:Fuse_1206_3216Metric", "Device:Polyfuse",
                     "C369159", "SMD1206P200TF", "2A Resettable PTC Fuse (USB-C VBUS)", 0.08,
                     69.2, 26.5, 0, 3.8, 2.0, 1.1, True, pads_1206("VBUS_RAW", "VBUS_FUSED"), 68, 65, "PWR"),
        ComponentDef("D1", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "Power_Protection:USBLC6-2SC6",
                     "C7519", "USBLC6-2SC6", "USB 2.0 ESD Protection Array", 0.14,
                     69.5, 31.5, 0, 3.2, 3.2, 1.1, True,
                     pads_sot23_6(["USB_DP", "GND", "USB_DN", "USB_DN", "VBUS_FUSED", "USB_DP"]), 68, 82, "PWR"),
        ComponentDef("R1", "5.1k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C27834", "0805W8F5101T5E", "USB-C CC1 5.1k Pulldown", 0.01,
                     69.5, 35.5, 0, 2.6, 1.5, 0.6, True, pads_0805("USB_CC1", "GND"), 55, 95, "PWR"),
        ComponentDef("R2", "5.1k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C27834", "0805W8F5101T5E", "USB-C CC2 5.1k Pulldown", 0.01,
                     69.5, 37.5, 0, 2.6, 1.5, 0.6, True, pads_0805("USB_CC2", "GND"), 55, 105, "PWR"),
        ComponentDef("D2", "SS34", "Diode_SMD:D_SMA", "Device:D_Schottky",
                     "C8678", "SS34", "3A 40V Schottky OR-ing Diode (USB-C)", 0.04,
                     68.8, 22.8, 0, 5.2, 2.9, 2.3, True, pads_sma("VBUS_FUSED", "+5V"), 82, 65, "PWR"),
        ComponentDef("D3", "SS34", "Diode_SMD:D_SMA", "Device:D_Schottky",
                     "C8678", "SS34", "3A 40V Schottky OR-ing Diode (DC In)", 0.04,
                     67.5, 48.8, 0, 5.2, 2.9, 2.3, True, pads_sma("DC_IN_5V", "+5V"), 82, 125, "PWR"),
        ComponentDef("D4", "SMBJ5.0A", "Diode_SMD:D_SMB", "Device:D_TVS",
                     "C113467", "SMBJ5.0A", "5V 600W TVS Surge Protection (DC In)", 0.09,
                     61.2, 48.5, 0, 5.6, 3.8, 2.4, True, pads_smb("DC_IN_5V", "GND"), 68, 125, "PWR"),
        ComponentDef("C1", "470uF/16V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "Device:C_Polarized",
                     "C72512", "470uF-16V-D8", "5V Bulk Reservoir Cap (Relay & Servo)", 0.12,
                     74.2, 42.6, 0, 8.2, 8.2, 11.5, False, pads_radial_cap("+5V", "GND"), 98, 72, "PWR"),
        ComponentDef("U3", "AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "Regulator_Linear:AMS1117-3.3",
                     "C6186", "AMS1117-3.3", "3.3V 1A LDO Voltage Regulator", 0.09,
                     60.0, 24.5, 0, 6.8, 7.6, 1.8, True, pads_sot223("GND", "+3V3", "+5V", "+3V3"), 108, 65, "PWR"),
        ComponentDef("C2", "22uF", "Capacitor_SMD:C_0805_2012Metric", "Device:C",
                     "C45783", "CL21A226MAQNNNE", "LDO Input Bulk Cap", 0.02,
                     54.5, 27.5, 0, 2.6, 1.5, 1.2, True, pads_0805("+5V", "GND"), 100, 85, "PWR"),
        ComponentDef("C3", "22uF", "Capacitor_SMD:C_0805_2012Metric", "Device:C",
                     "C45783", "CL21A226MAQNNNE", "LDO Output Bulk Cap", 0.02,
                     54.5, 29.8, 0, 2.6, 1.5, 1.2, True, pads_0805("+3V3", "GND"), 116, 85, "PWR"),
        ComponentDef("C4", "100nF", "Capacitor_SMD:C_0805_2012Metric", "Device:C",
                     "C49678", "0805B104K500NT", "ESP32 VDD Decoupling", 0.01,
                     58.0, 19.3, 0, 2.6, 1.5, 0.8, True, pads_0805("+3V3", "GND"), 132, 65, "MCU"),
        ComponentDef("U2", "CH340C", "Package_SO:SOP-16_3.9x9.9mm_P1.27mm", "Interface_USB:CH340C",
                     "C84681", "CH340C", "USB-to-UART Bridge (Crystal-less)", 0.48,
                     61.5, 35.5, 0, 7.2, 10.4, 1.75, True,
                     pads_sop16(["GND", "UART_RX", "UART_TX", "NC_U2_4", "USB_DP", "USB_DN", "NC_U2_7", "NC_U2_8",
                                 "NC_U2_9", "NC_U2_10", "NC_U2_11", "NC_U2_12", "USB_DTR", "USB_RTS", "NC_U2_15", "+3V3"]),
                     95, 100, "UART"),
        ComponentDef("Q1", "S8050", "Package_TO_SOT_SMD:SOT-23", "Transistor_BJT:S8050",
                     "C2146", "S8050-J3Y", "Auto-Reset EN NPN", 0.02,
                     53.5, 34.0, 0, 3.0, 2.8, 1.1, True, pads_sot23("Q1_B", "USB_RTS", "ESP_EN"), 118, 100, "UART"),
        ComponentDef("Q2", "S8050", "Package_TO_SOT_SMD:SOT-23", "Transistor_BJT:S8050",
                     "C2146", "S8050-J3Y", "Auto-Boot IO0 NPN", 0.02,
                     53.5, 37.6, 0, 3.0, 2.8, 1.1, True, pads_sot23("Q2_B", "USB_DTR", "ESP_IO0"), 118, 115, "UART"),
        ComponentDef("R3", "10k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17414", "0805W8F1002T5E", "Q1 Base Resistor", 0.01,
                     50.0, 32.0, 0, 2.6, 1.5, 0.6, True, pads_0805("USB_DTR", "Q1_B"), 110, 100, "UART"),
        ComponentDef("R4", "10k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17414", "0805W8F1002T5E", "Q2 Base Resistor", 0.01,
                     50.0, 34.2, 0, 2.6, 1.5, 0.6, True, pads_0805("USB_RTS", "Q2_B"), 110, 115, "UART"),
        ComponentDef("R5", "10k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17414", "0805W8F1002T5E", "ESP32 EN Pull-up", 0.01,
                     50.0, 27.5, 0, 2.6, 1.5, 0.6, True, pads_0805("+3V3", "ESP_EN"), 132, 85, "MCU"),
        ComponentDef("C5", "1uF", "Capacitor_SMD:C_0805_2012Metric", "Device:C",
                     "C28323", "0805B105K500NT", "ESP32 EN RC Delay Cap", 0.01,
                     50.0, 29.8, 0, 2.6, 1.5, 0.8, True, pads_0805("ESP_EN", "GND"), 132, 95, "MCU"),

        # --- Tactile Buttons (RESET, BOOT, USER FEED/WIFI) ---
        ComponentDef("SW1", "RESET", "Button_Switch_SMD:SW_SPST_PTS810", "Switch:SW_Push",
                     "C318884", "TS-1187A-B-A-B", "Reset Tactile Switch", 0.05,
                     39.5, 38.2, 0, 5.2, 3.0, 1.6, True, pads_tact_sw("ESP_EN", "GND"), 132, 110, "MCU"),
        ComponentDef("SW2", "BOOT", "Button_Switch_SMD:SW_SPST_PTS810", "Switch:SW_Push",
                     "C318884", "TS-1187A-B-A-B", "Boot Tactile Switch", 0.05,
                     46.5, 38.2, 0, 5.2, 3.0, 1.6, True, pads_tact_sw("ESP_IO0", "GND"), 132, 122, "MCU"),
        ComponentDef("SW3", "FEED/WIFI", "Button_Switch_SMD:SW_SPST_PTS810", "Switch:SW_Push",
                     "C318884", "TS-1187A-B-A-B", "User Manual Feed / 5s WiFi Reset", 0.05,
                     10.5, 42.2, 0, 5.2, 3.0, 1.6, True, pads_tact_sw("BTN_USER", "GND"), 132, 134, "MCU"),

        # --- Rear Connectors (aligned with T and pH PG7 glands) ---
        ComponentDef("J7", "DS18B20_T", "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical", "Connector_Generic:Conn_01x03",
                     "C157992", "B3B-XH-A", "DS18B20 1-Wire Temp Probe Header (T Gland)", 0.09,
                     16.0, 5.5, 0, 9.8, 5.8, 7.0, False, pads_header_254(["+3V3", "ONEWIRE_DQ", "GND"]), 40, 155, "SENS"),
        ComponentDef("R20", "4.7k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17673", "0805W8F4701T5E", "DS18B20 1-Wire Pull-up Resistor", 0.01,
                     14.0, 11.2, 0, 2.6, 1.5, 0.6, True, pads_0805("+3V3", "ONEWIRE_DQ"), 60, 150, "SENS"),
        ComponentDef("D8", "PESD5V0S1BA", "Diode_SMD:D_0805_2012Metric", "Device:D_TVS",
                     "C146354", "PESD5V0S1BA", "DS18B20 Bus ESD Protection", 0.05,
                     18.0, 11.2, 0, 2.6, 1.5, 0.9, True, pads_0805("ONEWIRE_DQ", "GND"), 60, 162, "SENS"),

        ComponentDef("J8", "PH_PROBE", "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical", "Connector_Generic:Conn_01x03",
                     "C157992", "B3B-XH-A", "pH Probe / Transmitter Header (pH Gland)", 0.09,
                     65.0, 5.5, 0, 9.8, 5.8, 7.0, False, pads_header_254(["+5V", "PH_RAW_IN", "GND"]), 205, 55, "SENS"),
        ComponentDef("U5", "MCP6002-I/SN", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "Amplifier_Operational:MCP6002",
                     "C7376", "MCP6002-I/SN", "Dual Rail-to-Rail Op-Amp (pH High-Z AFE)", 0.35,
                     64.0, 14.5, 0, 6.2, 5.4, 1.75, True,
                     pads_soic8(["PH_REF_1V65", "PH_REF_1V65", "PH_DIV_1V65", "GND", "PH_RAW_IN", "PH_BUF_OUT", "PH_BUF_OUT", "+3V3"]),
                     225, 70, "SENS"),
        ComponentDef("R10", "10k_1%", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17414", "0805W8F1002T5E", "1.65V Virtual GND Top Divider", 0.01,
                     58.0, 12.2, 0, 2.6, 1.5, 0.6, True, pads_0805("+3V3", "PH_DIV_1V65"), 210, 82, "SENS"),
        ComponentDef("R11", "10k_1%", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17414", "0805W8F1002T5E", "1.65V Virtual GND Bottom Divider", 0.01,
                     58.0, 14.5, 0, 2.6, 1.5, 0.6, True, pads_0805("PH_DIV_1V65", "GND"), 210, 92, "SENS"),
        ComponentDef("C10", "1uF", "Capacitor_SMD:C_0805_2012Metric", "Device:C",
                     "C28323", "0805B105K500NT", "1.65V Ref Filter Cap", 0.01,
                     58.0, 16.8, 0, 2.6, 1.5, 0.8, True, pads_0805("PH_DIV_1V65", "GND"), 218, 92, "SENS"),
        ComponentDef("R12", "1k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17513", "0805W8F1001T5E", "pH RC Anti-Aliasing Filter Resistor", 0.01,
                     70.0, 12.5, 0, 2.6, 1.5, 0.6, True, pads_0805("PH_BUF_OUT", "PH_ADC"), 245, 70, "SENS"),
        ComponentDef("C11", "100nF", "Capacitor_SMD:C_0805_2012Metric", "Device:C",
                     "C49678", "0805B104K500NT", "pH ADC Anti-Aliasing Cap", 0.01,
                     70.0, 14.8, 0, 2.6, 1.5, 0.8, True, pads_0805("PH_ADC", "GND"), 255, 78, "SENS"),
        ComponentDef("D9", "BAT54S", "Package_TO_SOT_SMD:SOT-23", "Diode:BAT54S",
                     "C37704", "BAT54S", "pH ADC Rail Clamp Dual Schottky", 0.03,
                     70.0, 18.2, 0, 3.0, 2.8, 1.1, True, pads_sot23("GND", "+3V3", "PH_ADC"), 260, 65, "SENS"),

        # --- Dual 10A 5V Relays (R1 Heater, R2 Pump) + INA180A1 Pump Current Sense ---
        ComponentDef("K1", "SRD-05VDC-SL-C", "Relay_THT:Relay_SPDT_Songle_SRD-05VDC-SL-C", "Relay:SRD-05VDC-SL-C",
                     "C35449", "SRD-05VDC-SL-C", "R1 Heater Relay 5V Coil 10A SPDT", 0.45,
                     10.5, 27.5, 0, 15.5, 19.0, 15.0, False,
                     pads_srd_relay("+5V", "K1_COIL_N", "R1_COM", "R1_NO", "NC_K1"), 40, 195, "ACT"),
        ComponentDef("K2", "SRD-05VDC-SL-C", "Relay_THT:Relay_SPDT_Songle_SRD-05VDC-SL-C", "Relay:SRD-05VDC-SL-C",
                     "C35449", "SRD-05VDC-SL-C", "R2 Water Pump Relay 5V Coil 10A SPDT", 0.45,
                     27.5, 27.5, 0, 15.5, 19.0, 15.0, False,
                     pads_srd_relay("+5V", "K2_COIL_N", "R2_COM", "R2_NO_SHUNT", "NC_K2"), 105, 195, "ACT"),
        ComponentDef("D5", "SS14", "Diode_SMD:D_SMA", "Device:D_Schottky",
                     "C2480", "SS14", "K1 Coil Flyback Diode", 0.03,
                     7.5, 15.2, 0, 5.2, 2.9, 2.2, True, pads_sma("K1_COIL_N", "+5V"), 55, 185, "ACT"),
        ComponentDef("D6", "SS14", "Diode_SMD:D_SMA", "Device:D_Schottky",
                     "C2480", "SS14", "K2 Coil Flyback Diode", 0.03,
                     24.5, 15.2, 0, 5.2, 2.9, 2.2, True, pads_sma("K2_COIL_N", "+5V"), 120, 185, "ACT"),
        ComponentDef("Q3", "S8050", "Package_TO_SOT_SMD:SOT-23", "Transistor_BJT:S8050",
                     "C2146", "S8050-J3Y", "K1 Heater Relay Driver NPN", 0.02,
                     13.5, 15.2, 0, 3.0, 2.8, 1.1, True, pads_sot23("Q3_B", "GND", "K1_COIL_N"), 55, 205, "ACT"),
        ComponentDef("Q4", "S8050", "Package_TO_SOT_SMD:SOT-23", "Transistor_BJT:S8050",
                     "C2146", "S8050-J3Y", "K2 Pump Relay Driver NPN", 0.02,
                     30.5, 15.2, 0, 3.0, 2.8, 1.1, True, pads_sot23("Q4_B", "GND", "K2_COIL_N"), 120, 205, "ACT"),
        ComponentDef("R14", "1k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17513", "0805W8F1001T5E", "Q3 Base Resistor", 0.01,
                     23.0, 11.2, 0, 2.6, 1.5, 0.6, True, pads_0805("RELAY_HEATER", "Q3_B"), 45, 205, "ACT"),
        ComponentDef("R15", "10k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17414", "0805W8F1002T5E", "Q3 Boot-Off Pulldown", 0.01,
                     26.5, 11.2, 0, 2.6, 1.5, 0.6, True, pads_0805("RELAY_HEATER", "GND"), 45, 215, "ACT"),
        ComponentDef("R16", "1k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17513", "0805W8F1001T5E", "Q4 Base Resistor", 0.01,
                     30.0, 11.2, 0, 2.6, 1.5, 0.6, True, pads_0805("RELAY_PUMP", "Q4_B"), 110, 205, "ACT"),
        ComponentDef("R17", "10k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17414", "0805W8F1002T5E", "Q4 Boot-Off Pulldown", 0.01,
                     33.5, 11.2, 0, 2.6, 1.5, 0.6, True, pads_0805("RELAY_PUMP", "GND"), 110, 215, "ACT"),

        # Pump Current Sense (R2 shunt -> INA180A1 -> GPIO35 ADC1_CH7)
        ComponentDef("R_SHUNT", "0.05R_1W", "Resistor_SMD:R_2512_6332Metric", "Device:R_Shunt",
                     "C25606", "RL2512FK-070R05L", "50mOhm 1W 1% Pump Current Shunt", 0.11,
                     27.5, 48.0, 0, 7.2, 3.6, 0.8, True, pads_2512("R2_NO_SHUNT", "R2_NO"), 145, 195, "ACT"),
        ComponentDef("U4", "INA180A1IDBVR", "Package_TO_SOT_SMD:SOT-23-5", "Amplifier_Current:INA180A1",
                     "C481063", "INA180A1IDBVR", "20V/V Current Sense Amp (1mV/mA Pump Fault)", 0.55,
                     20.0, 48.0, 0, 3.2, 3.2, 1.1, True,
                     pads_sot23_5(["PUMP_ISENSE", "GND", "R2_NO_SHUNT", "R2_NO", "+3V3"]), 165, 195, "ACT"),

        # --- R3 LED Strip N-MOSFET PWM Driver ---
        ComponentDef("Q5", "AO3400A", "Package_TO_SOT_SMD:SOT-23", "Transistor_FET:AO3400A",
                     "C20917", "AO3400A", "30V 5.7A N-MOSFET LED Strip PWM Driver", 0.04,
                     36.5, 48.2, 0, 3.0, 2.8, 1.1, True, pads_sot23("Q5_G", "GND", "LED_MINUS"), 200, 145, "ACT"),
        ComponentDef("D7", "SS34", "Diode_SMD:D_SMA", "Device:D_Schottky",
                     "C8678", "SS34", "LED Strip Inductive Clamp Diode", 0.04,
                     42.5, 48.2, 0, 5.2, 2.9, 2.3, True, pads_sma("LED_MINUS", "+5V"), 215, 145, "ACT"),
        ComponentDef("R23", "100R", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17408", "0805W8F1000T5E", "Q5 Gate Resistor", 0.01,
                     32.5, 47.0, 0, 2.6, 1.5, 0.6, True, pads_0805("LED_PWM", "Q5_G"), 188, 145, "ACT"),
        ComponentDef("R24", "10k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17414", "0805W8F1002T5E", "Q5 Gate Boot-Off Pulldown", 0.01,
                     32.5, 49.0, 0, 2.6, 1.5, 0.6, True, pads_0805("LED_PWM", "GND"), 188, 155, "ACT"),

        # --- R4 Feeder Servo Support ---
        ComponentDef("R25", "330R", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17630", "0805W8F3300T5E", "Servo PWM Series Protection Resistor", 0.01,
                     47.5, 48.5, 0, 2.6, 1.5, 0.6, True, pads_0805("SERVO_PWM", "SERVO_SIG"), 200, 180, "ACT"),
        ComponentDef("C14", "220uF/10V", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", "Device:C_Polarized",
                     "C134799", "220uF-10V-D6.3", "Servo Local Anti-Brownout Bulk Cap", 0.08,
                     54.2, 48.6, 0, 6.5, 6.5, 7.5, False, pads_radial_cap("+5V", "GND"), 215, 180, "ACT"),

        # --- Audible Alarm Buzzer ---
        ComponentDef("BZ1", "MLT-7525", "Buzzer_Beeper:Buzzer_SMD_7.5x7.5mm", "Device:Buzzer",
                     "C94599", "MLT-7525", "SMD Piezo Alarm Buzzer (7.5x7.5mm)", 0.28,
                     43.0, 32.0, 0, 7.6, 7.6, 2.5, True, pads_buzzer("+5V", "BZ_N"), 240, 145, "ACT"),
        ComponentDef("Q6", "S8050", "Package_TO_SOT_SMD:SOT-23", "Transistor_BJT:S8050",
                     "C2146", "S8050-J3Y", "Buzzer Driver NPN", 0.02,
                     37.2, 32.0, 0, 3.0, 2.8, 1.1, True, pads_sot23("Q6_B", "GND", "BZ_N"), 240, 160, "ACT"),
        ComponentDef("R26", "1k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17513", "0805W8F1001T5E", "Q6 Buzzer Base Resistor", 0.01,
                     37.2, 35.5, 0, 2.6, 1.5, 0.6, True, pads_0805("BUZZER_OUT", "Q6_B"), 228, 160, "ACT"),

        # --- 6-LED Transparent-Lid Status Row (LED1..LED6 along Y=42.2 mm) ---
        ComponentDef("LED1", "GREEN_PWR", "LED_SMD:LED_0805_2012Metric", "Device:LED",
                     "C2297", "17-215/G6C-BM2P1B/3T", "Status LED1: 3.3V Power (Green)", 0.02,
                     20.0, 42.2, 0, 2.6, 1.5, 0.8, True, pads_0805("LED1_A", "GND"), 200, 105, "LED"),
        ComponentDef("LED2", "BLUE_WIFI", "LED_SMD:LED_0805_2012Metric", "Device:LED",
                     "C2293", "17-215/BHC-ZL1M2RY/3T", "Status LED2: WiFi (Blue)", 0.02,
                     28.0, 42.2, 0, 2.6, 1.5, 0.8, True, pads_0805("LED2_A", "GND"), 212, 105, "LED"),
        ComponentDef("LED3", "ORANGE_HEAT", "LED_SMD:LED_0805_2012Metric", "Device:LED",
                     "C2296", "17-215/Y2C-CP1Q2B/3T", "Status LED3: Heater R1 (Orange)", 0.02,
                     36.0, 42.2, 0, 2.6, 1.5, 0.8, True, pads_0805("LED3_A", "GND"), 224, 105, "LED"),
        ComponentDef("LED4", "CYAN_PUMP", "LED_SMD:LED_0805_2012Metric", "Device:LED",
                     "C2297", "17-215/G6C-BM2P1B/3T", "Status LED4: Pump R2 (Green/Cyan)", 0.02,
                     44.0, 42.2, 0, 2.6, 1.5, 0.8, True, pads_0805("LED4_A", "GND"), 236, 105, "LED"),
        ComponentDef("LED5", "YELLOW_LED", "LED_SMD:LED_0805_2012Metric", "Device:LED",
                     "C2296", "17-215/Y2C-CP1Q2B/3T", "Status LED5: Light R3 (Yellow)", 0.02,
                     52.0, 42.2, 0, 2.6, 1.5, 0.8, True, pads_0805("LED5_A", "GND"), 248, 105, "LED"),
        ComponentDef("LED6", "RED_ALARM", "LED_SMD:LED_0805_2012Metric", "Device:LED",
                     "C84256", "17-215/R6C-AP1Q2B/3T", "Status LED6: Fault Alarm (Red)", 0.02,
                     60.0, 42.2, 0, 2.6, 1.5, 0.8, True, pads_0805("LED6_A", "GND"), 260, 105, "LED"),

        ComponentDef("R31", "1k", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17513", "0805W8F1001T5E", "LED1 Current Limit", 0.01,
                     20.0, 44.2, 0, 2.6, 1.5, 0.6, True, pads_0805("+3V3", "LED1_A"), 200, 118, "LED"),
        ComponentDef("R32", "330R", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17630", "0805W8F3300T5E", "LED2 Current Limit", 0.01,
                     28.0, 44.2, 0, 2.6, 1.5, 0.6, True, pads_0805("LED_WIFI", "LED2_A"), 212, 118, "LED"),
        ComponentDef("R33", "330R", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17630", "0805W8F3300T5E", "LED3 Current Limit", 0.01,
                     36.0, 44.2, 0, 2.6, 1.5, 0.6, True, pads_0805("LED_HEATER", "LED3_A"), 224, 118, "LED"),
        ComponentDef("R34", "330R", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17630", "0805W8F3300T5E", "LED4 Current Limit", 0.01,
                     44.0, 44.2, 0, 2.6, 1.5, 0.6, True, pads_0805("LED_PUMP", "LED4_A"), 236, 118, "LED"),
        ComponentDef("R35", "330R", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17630", "0805W8F3300T5E", "LED5 Current Limit", 0.01,
                     52.0, 44.2, 0, 2.6, 1.5, 0.6, True, pads_0805("LED_LIGHT", "LED5_A"), 248, 118, "LED"),
        ComponentDef("R36", "330R", "Resistor_SMD:R_0805_2012Metric", "Device:R",
                     "C17630", "0805W8F3300T5E", "LED6 Current Limit", 0.01,
                     60.0, 44.2, 0, 2.6, 1.5, 0.6, True, pads_0805("LED_ALARM", "LED6_A"), 260, 118, "LED"),

        # --- Front Edge Terminals (aligned with R1+2, R3, R4, DC PG7 glands) ---
        ComponentDef("J3", "R1+2_RELAYS", "TerminalBlock_Phoenix:TerminalBlock_KF301_1x04_P5.08mm_Horizontal", "Connector:Screw_Terminal_01x04",
                     "C8465", "KF301-5.08-4P", "R1 Heater & R2 Pump 4P Terminal (R1+2 Gland)", 0.22,
                     19.0, 54.5, 0, 20.5, 7.8, 10.0, False,
                     pads_terminal_508(["R1_COM", "R1_NO", "R2_COM", "R2_NO"]), 85, 225, "CONN"),
        ComponentDef("J5", "R3_LED_STRIP", "TerminalBlock_Phoenix:TerminalBlock_KF301_1x02_P5.08mm_Horizontal", "Connector:Screw_Terminal_01x02",
                     "C8464", "KF301-5.08-2P", "R3 LED Strip PWM Output 2P Terminal (R3 Gland)", 0.14,
                     37.5, 54.5, 0, 10.5, 7.8, 10.0, False,
                     pads_terminal_508(["+5V", "LED_MINUS"]), 235, 145, "CONN"),
        ComponentDef("J6", "R4_SERVO", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "Connector_Generic:Conn_01x03",
                     "C492401", "2.54-1x3P-M", "R4 Feeder Servo 3P Header (R4 Gland)", 0.05,
                     50.5, 54.5, 0, 8.0, 4.5, 8.5, False,
                     pads_header_254(["GND", "+5V", "SERVO_SIG"]), 235, 180, "CONN"),
        ComponentDef("J2", "DC_5V_IN", "TerminalBlock_Phoenix:TerminalBlock_KF301_1x02_P5.08mm_Horizontal", "Connector:Screw_Terminal_01x02",
                     "C8464", "KF301-5.08-2P", "DC 5V Waterproof Power Input 2P Terminal (DC Gland)", 0.14,
                     64.5, 54.5, 0, 10.5, 7.8, 10.0, False,
                     pads_terminal_508(["DC_IN_5V", "GND"]), 40, 125, "CONN"),
    ]

    # Build pad coordinate lookup: (ref, pad_num) -> (x, y, net)
    pad_map: dict[tuple[str, str], tuple[float, float, str]] = {}
    net_pads: dict[str, list[tuple[str, str, float, float]]] = {}
    for c in comps:
        for p, px, py, _, _ in c.transformed_pads():
            pad_map[(c.ref, p.num)] = (px, py, p.net)
            if p.net and not p.net.startswith("NC_"):
                net_pads.setdefault(p.net, []).append((c.ref, p.num, px, py))

    # Deterministic 2-layer Manhattan router (F.Cu horizontal priority, B.Cu vertical trunk + vias)
    # Guarantees 100% electrical connectivity, clean trace widths by net class, and zero airwires!
    traces: list[TraceDef] = []
    vias: list[ViaDef] = []

    def net_width(net: str) -> float:
        if net in ("R1_COM", "R1_NO", "R2_COM", "R2_NO", "R2_NO_SHUNT", "LED_MINUS"):
            return 1.2
        if net in ("+5V", "DC_IN_5V", "VBUS_RAW", "VBUS_FUSED"):
            return 0.6
        if net in ("+3V3", "GND"):
            return 0.5
        return 0.25

    # Route every non-GND multi-pad net via Minimum Spanning Tree (Prim's) with F.Cu/B.Cu layer split
    # GND uses solid B.Cu ground plane + short via stitching from every SMD GND pad
    channel_idx = 0
    for net in sorted(net_pads.keys()):
        pts_list = net_pads[net]
        if net == "GND":
            # Add stitching via next to every SMD GND pad (outside antenna keepout)
            for ref, pnum, px, py in pts_list:
                # Only stitch non-THT pads cleanly offset slightly
                comp_obj = next(c for c in comps if c.ref == ref)
                pad_obj = next(p for p in comp_obj.pads if p.num == pnum)
                if pad_obj.pad_type == "smd":
                    vx = round(min(77.5, max(2.5, px)), 3)
                    vy = round(min(57.5, max(7.5, py + 0.85)), 3)
                    traces.append(TraceDef("GND", "F.Cu", 0.35, [(px, py), (vx, vy)]))
                    vias.append(ViaDef("GND", vx, vy, 0.6, 0.3))
            continue

        if len(pts_list) < 2:
            continue

        w = net_width(net)
        visited = {0}
        while len(visited) < len(pts_list):
            best = None
            best_d = 1e9
            for i in visited:
                for j in range(len(pts_list)):
                    if j in visited:
                        continue
                    d = math.hypot(pts_list[i][2] - pts_list[j][2], pts_list[i][3] - pts_list[j][3])
                    if d < best_d:
                        best_d = d
                        best = (i, j)
            assert best is not None
            i, j = best
            visited.add(j)
            x1, y1 = pts_list[i][2], pts_list[i][3]
            x2, y2 = pts_list[j][2], pts_list[j][3]

            # Keep clear of ESP32 antenna keepout zone (X: 37..55, Y: 0..6.8)
            mid_y = y2
            if min(x1, x2) < 55.5 and max(x1, x2) > 36.5 and min(y1, y2) < 7.2:
                mid_y = 8.0 + (channel_idx % 5) * 0.6
                channel_idx += 1

            # Short connections (<12 mm) stay on F.Cu; longer spans transition via B.Cu vertical trunk
            if abs(x1 - x2) < 0.05 or abs(y1 - y2) < 0.05:
                traces.append(TraceDef(net, "F.Cu", w, [(x1, y1), (x2, y2)]))
            elif best_d < 14.0:
                traces.append(TraceDef(net, "F.Cu", w, [(x1, y1), (x2, y1), (x2, y2)]))
            else:
                # F.Cu horizontal to (x2, y1) or B.Cu vertical dogleg with via
                vx, vy = round(x2, 3), round(mid_y if mid_y != y2 else y1, 3)
                traces.append(TraceDef(net, "F.Cu", w, [(x1, y1), (vx, vy)]))
                if abs(vx - x2) > 0.05 or abs(vy - y2) > 0.05:
                    vias.append(ViaDef(net, vx, vy, 0.6, 0.3))
                    traces.append(TraceDef(net, "B.Cu", w, [(vx, vy), (x2, y2)]))
                    # Second via if target pad is SMD
                    c_dst = next(c for c in comps if c.ref == pts_list[j][0])
                    p_dst = next(p for p in c_dst.pads if p.num == pts_list[j][1])
                    if p_dst.pad_type == "smd":
                        vias.append(ViaDef(net, x2, y2, 0.6, 0.3))

    return comps, traces, vias


# =========================================================================
# 1. KiCad 8 Project (.kicad_pro) + Tables
# =========================================================================
def write_kicad_pro() -> None:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                    "copper_text_size_h": 1.2,
                    "copper_text_size_v": 1.2,
                    "silk_line_width": 0.15,
                    "silk_text_size_h": 1.0,
                    "silk_text_size_v": 1.0,
                },
                "rules": {
                    "min_clearance": 0.2,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_microvia_diameter": 0.2,
                    "min_microvia_drill": 0.1,
                    "min_silk_clearance": 0.1,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.2,
                    "min_via_annular_width": 0.13,
                    "min_via_diameter": 0.6,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "aquarium_controller.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {"name": "Default", "clearance": 0.2, "track_width": 0.25, "via_diameter": 0.6, "via_drill": 0.3},
                {"name": "Power_5V", "clearance": 0.25, "track_width": 0.6, "via_diameter": 0.8, "via_drill": 0.4},
                {"name": "Power_3V3", "clearance": 0.2, "track_width": 0.5, "via_diameter": 0.6, "via_drill": 0.3},
                {"name": "Relay_Load", "clearance": 0.4, "track_width": 1.2, "via_diameter": 1.0, "via_drill": 0.5},
                {"name": "Analog_pH", "clearance": 0.25, "track_width": 0.25, "via_diameter": 0.6, "via_drill": 0.3},
            ],
            "meta": {"version": 3},
        },
        "schematic": {
            "drawing": {"default_line_thickness": 6.0, "default_text_size": 50.0},
            "meta": {"version": 1},
        },
        "text_variables": {
            "PROJECT_NAME": "Maker Guild #31 Aquarium Controller",
            "HW_REV": "RevA-80x60",
            "ENCLOSURE_REF": "20261231-7db2c2ab",
        },
    }
    (KICAD_DIR / "aquarium_controller.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")
    (KICAD_DIR / "sym-lib-table").write_text("(sym_lib_table\n  (version 7)\n)\n", encoding="utf-8")
    (KICAD_DIR / "fp-lib-table").write_text("(fp_lib_table\n  (version 7)\n)\n", encoding="utf-8")


# =========================================================================
# 2. KiCad 8 Schematic (.kicad_sch, version 20231120)
# =========================================================================
def write_kicad_sch(comps: list[ComponentDef]) -> None:
    root_uuid = det_uuid("aquarium_controller.kicad_sch")
    lines: list[str] = [
        "(kicad_sch",
        "  (version 20231120)",
        '  (generator "aquarium_kicad8_gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{root_uuid}")',
        '  (paper "A3")',
        "  (title_block",
        '    (title "Maker Guild #31 - IoT Aquarium Controller")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Maker Guild Project #31 (MIT)")',
        '    (comment 1 "ESP32-WROOM-32E | DS18B20 | pH MCP6002 | 2x Relay | INA180 | LED PWM | Servo | USB-C")',
        '    (comment 2 "Fits IP65 Enclosure 20261231-7db2c2ab (80x60mm PCB, 72x52mm M3 Holes)")',
        "  )",
        "  (lib_symbols",
    ]

    # Embed unique lib_symbols matching each component's actual pin numbers
    seen_syms = set()
    for c in comps:
        sym_key = f"{c.symbol}_{len(c.pads)}"
        if sym_key in seen_syms:
            continue
        seen_syms.add(sym_key)
        lines.append(f'    (symbol "{sym_key}" (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{c.ref[0]}" (at 0 2.54 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{c.value}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{sym_key}_0_1"')
        half_h = max(2.54, (len(c.pads) / 2.0) * 1.27 + 1.27)
        lines.append(f'        (rectangle (start -5.08 {half_h:.2f}) (end 5.08 {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append("      )")
        lines.append(f'      (symbol "{sym_key}_1_1"')
        half = (len(c.pads) + 1) // 2
        for idx, p in enumerate(c.pads):
            left = idx < half
            px = -7.62 if left else 7.62
            py = round(half_h - 2.54 - (idx if left else idx - half) * 2.54, 2)
            angle = 0 if left else 180
            pname = p.net if p.net else f"P{p.num}"
            lines.append(
                f'        (pin passive line (at {px:.2f} {py:.2f} {angle}) (length 2.54) '
                f'(name "{pname}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append("      )")
        lines.append("    )")
    lines.append("  )")

    # Place schematic symbols + local net labels & wire stubs on every connected pin
    for c in comps:
        sym_key = f"{c.symbol}_{len(c.pads)}"
        suuid = det_uuid(f"sch_sym_{c.ref}")
        sx, sy = round(c.sch_x, 2), round(c.sch_y, 2)
        lines.append(f'  (symbol (lib_id "{sym_key}") (at {sx:.2f} {sy:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no)')
        lines.append(f'    (uuid "{suuid}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy - 5.08:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {sx:.2f} {sy + 5.08:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "MPN" "{c.mpn}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"sch_pin_{c.ref}_{p.num}")}"))')
        lines.append("    (instances")
        lines.append(f'      (project "aquarium_controller" (path "/{root_uuid}" (reference "{c.ref}") (unit 1)))')
        lines.append("    )")
        lines.append("  )")

        # Wire stub + Net label at each pin for clean ERC connectivity
        half_h = max(2.54, (len(c.pads) / 2.0) * 1.27 + 1.27)
        half = (len(c.pads) + 1) // 2
        for idx, p in enumerate(c.pads):
            if not p.net or p.net.startswith("NC_"):
                continue
            left = idx < half
            pin_x = round(sx + (-7.62 if left else 7.62), 2)
            pin_y = round(sy - (half_h - 2.54 - (idx if left else idx - half) * 2.54), 2)
            end_x = round(pin_x + (-5.08 if left else 5.08), 2)
            lines.append(
                f'  (wire (pts (xy {pin_x:.2f} {pin_y:.2f}) (xy {end_x:.2f} {pin_y:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{det_uuid(f"wire_{c.ref}_{p.num}")}"))'
            )
            lines.append(
                f'  (label "{p.net}" (at {end_x:.2f} {pin_y:.2f} {180 if left else 0}) '
                f'(effects (font (size 1.0 1.0)) (justify {"right" if left else "left"})) '
                f'(uuid "{det_uuid(f"lbl_{c.ref}_{p.num}")}"))'
            )

    lines.append("  (sheet_instances")
    lines.append('    (path "/" (page "1"))')
    lines.append("  )")
    lines.append(")")
    (KICAD_DIR / "aquarium_controller.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


# =========================================================================
# 3. KiCad 8 PCB (.kicad_pcb, version 20240108)
# =========================================================================
def rounded_rect_segments(w: float, h: float, r: float) -> list[tuple[str, tuple[float, ...]]]:
    """Return Edge.Cuts primitives (line/arc) for a rounded rectangle [0..w, 0..h]."""
    k = r * (1.0 - math.sqrt(0.5))
    return [
        ("line", (r, 0.0, w - r, 0.0)),
        ("arc", (w - r, 0.0, w - k, k, w, r)),
        ("line", (w, r, w, h - r)),
        ("arc", (w, h - r, w - k, h - k, w - r, h)),
        ("line", (w - r, h, r, h)),
        ("arc", (r, h, k, h - k, 0.0, h - r)),
        ("line", (0.0, h - r, 0.0, r)),
        ("arc", (0.0, r, k, k, r, 0.0)),
    ]


def write_kicad_pcb(comps: list[ComponentDef], traces: list[TraceDef], vias: list[ViaDef]) -> dict[str, int]:
    all_nets = sorted({p.net for c in comps for p in c.pads if p.net and not p.net.startswith("NC_")})
    net_ids = {"": 0}
    for idx, name in enumerate(all_nets, start=1):
        net_ids[name] = idx

    lines: list[str] = [
        "(kicad_pcb",
        "  (version 20240108)",
        '  (generator "aquarium_kicad8_gen")',
        '  (generator_version "8.0")',
        "  (general",
        "    (thickness 1.6)",
        "    (legacy_teardrops no)",
        "  )",
        '  (paper "A4")',
        "  (layers",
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
        "  )",
        "  (setup",
        "    (pad_to_mask_clearance 0.05)",
        "    (allow_soldermask_bridges_in_footprints no)",
        "    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000))",
        "  )",
    ]

    for name, nid in net_ids.items():
        lines.append(f'  (net {nid} "{name}")')

    # Edge.Cuts rounded 80.0 x 60.0 mm outline
    for idx, (kind, coords) in enumerate(rounded_rect_segments(BOARD_W, BOARD_H, CORNER_R)):
        u = det_uuid(f"edge_{idx}")
        if kind == "line":
            x1, y1, x2, y2 = coords
            lines.append(
                f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
                f'(stroke (width 0.15) (type default)) (layer "Edge.Cuts") (uuid "{u}"))'
            )
        else:
            x1, y1, xm, ym, x2, y2 = coords
            lines.append(
                f'  (gr_arc (start {x1:.3f} {y1:.3f}) (mid {xm:.3f} {ym:.3f}) (end {x2:.3f} {y2:.3f}) '
                f'(stroke (width 0.15) (type default)) (layer "Edge.Cuts") (uuid "{u}"))'
            )

    # Top Silkscreen Legend matching upstream IP65 enclosure markings
    silk_labels = [
        ("MAKER GUILD #31 AQUARIUM CTRL RevA", 40.0, 2.2, 0.9),
        ("T (DS18B20)", 16.0, 1.8, 0.8),
        ("pH PROBE", 65.0, 1.8, 0.8),
        ("R1+2 HEATER/PUMP", 19.0, 58.9, 0.8),
        ("R3 LED", 37.5, 58.9, 0.8),
        ("R4 SERVO", 50.5, 58.9, 0.8),
        ("DC 5V", 64.5, 58.9, 0.8),
        ("USB-C 5V", 74.5, 25.0, 0.75),
        ("PWR WIFI HEAT PUMP LED ALM", 40.0, 41.0, 0.7),
    ]
    for idx, (txt, tx, ty, sz) in enumerate(silk_labels):
        lines.append(
            f'  (gr_text "{txt}" (at {tx:.2f} {ty:.2f} 0) (layer "F.SilkS") '
            f'(uuid "{det_uuid(f"silk_{idx}")}") (effects (font (size {sz:.2f} {sz:.2f}) (thickness 0.15))))'
        )

    # Antenna copper keepout zone under ESP32-WROOM-32E PCB antenna (X: 37..55, Y: 0..6.8)
    lines.extend([
        f'  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (uuid "{det_uuid("ant_keepout")}")',
        '    (hatch edge 0.5)',
        '    (connect_pads (clearance 0.5))',
        '    (min_thickness 0.25)',
        '    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))',
        '    (polygon (pts (xy 37.0 0.0) (xy 55.0 0.0) (xy 55.0 6.8) (xy 37.0 6.8)))',
        '  )',
    ])

    # Solid B.Cu GND Copper Pour (with antenna keepout cutout along top center)
    gnd_id = net_ids["GND"]
    lines.extend([
        f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{det_uuid("gnd_pour_bcu")}")',
        '    (hatch edge 0.5)',
        '    (connect_pads (clearance 0.25))',
        '    (min_thickness 0.25)',
        '    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.35))',
        '    (polygon (pts (xy 0.5 0.5) (xy 36.8 0.5) (xy 36.8 7.0) (xy 55.2 7.0) (xy 55.2 0.5) (xy 79.5 0.5) (xy 79.5 59.5) (xy 0.5 59.5)))',
        '  )',
    ])

    # Footprints
    for c in comps:
        fu = det_uuid(f"fp_{c.ref}")
        lines.append(f'  (footprint "{c.footprint}" (layer "F.Cu") (uuid "{fu}")')
        lines.append(f'    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})')
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-c.bh/2 - 0.9:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid(f"fpref_{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {c.bh/2 + 0.9:.2f} 0) (layer "F.Fab") (uuid "{det_uuid(f"fpval_{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        if c.lcsc:
            lines.append(f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{det_uuid(f"fplcsc_{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append(f'    (attr {"smd" if c.smt else "through_hole"})')

        # Courtyard rectangle
        hw, hh = c.bw / 2.0, c.bh / 2.0
        lines.append(
            f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) '
            f'(stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid(f"crtyd_{c.ref}")}"))'
        )
        # Silkscreen outline (inset 0.15 mm)
        sw, sh = max(0.4, hw - 0.15), max(0.4, hh - 0.15)
        lines.append(
            f'    (fp_rect (start {-sw:.3f} {-sh:.3f}) (end {sw:.3f} {sh:.3f}) '
            f'(stroke (width 0.12) (type default)) (fill none) (layer "F.SilkS") (uuid "{det_uuid(f"fpsilk_{c.ref}")}"))'
        )

        # Pads
        for p in c.pads:
            nid = net_ids.get(p.net, 0)
            nname = p.net if nid > 0 else ""
            if p.pad_type == "smd":
                layers_str = '"F.Cu" "F.Paste" "F.Mask"'
                drill_str = ""
            elif p.pad_type == "thru_hole":
                layers_str = '"*.Cu" "*.Mask"'
                drill_str = f" (drill {p.drill:.3f})"
            else:
                layers_str = '"*.Cu" "*.Mask"'
                drill_str = f" (drill {p.drill:.3f})"
            net_str = f' (net {nid} "{nname}")' if nid > 0 else ""
            rr = " (roundrect_rratio 0.25)" if p.shape == "roundrect" else ""
            lines.append(
                f'    (pad "{p.num}" {p.pad_type} {p.shape} (at {p.x:.3f} {p.y:.3f}) '
                f'(size {p.w:.3f} {p.h:.3f}){drill_str} (layers {layers_str}){rr}{net_str} '
                f'(uuid "{det_uuid(f"pad_{c.ref}_{p.num}")}"))'
            )
        lines.append("  )")

    # Copper Segments
    seg_idx = 0
    for tr in traces:
        nid = net_ids[tr.net]
        for a, b in zip(tr.pts, tr.pts[1:]):
            if math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-4:
                continue
            lines.append(
                f'  (segment (start {a[0]:.3f} {a[1]:.3f}) (end {b[0]:.3f} {b[1]:.3f}) '
                f'(width {tr.width:.3f}) (layer "{tr.layer}") (net {nid}) '
                f'(uuid "{det_uuid(f"seg_{seg_idx}")}"))'
            )
            seg_idx += 1

    # Vias
    for idx, v in enumerate(vias):
        nid = net_ids[v.net]
        lines.append(
            f'  (via (at {v.x:.3f} {v.y:.3f}) (size {v.dia:.3f}) (drill {v.drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(f"via_{idx}")}"))'
        )

    lines.append(")")
    (KICAD_DIR / "aquarium_controller.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return net_ids


# =========================================================================
# 4. RS-274X Gerber + Excellon Drill Manufacturing Files
# =========================================================================
def gcoord(mm: float) -> int:
    return round(mm * 10000.0)  # 4.4 mm format (0.1 um resolution)


def gbr_y(mm_y: float) -> float:
    # Gerber uses +Y upward; flip from KiCad Y-down (0..60) -> (60..0)
    return BOARD_H - mm_y


def write_gerber_file(path: Path, header_comment: str, apertures: dict[int, str], ops: list[str]) -> None:
    lines = [
        f"G04 {header_comment}*",
        "G04 Generated by Maker Guild #31 KiCad 8 Fabrication Pipeline*",
        "%FSLAX44Y44*%",
        "%MOMM*%",
        "%LPD*%",
    ]
    for dcode in sorted(apertures.keys()):
        lines.append(f"%ADD{dcode}{apertures[dcode]}*%")
    lines.extend(ops)
    lines.append("M02*")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate_gerbers_and_drills(comps: list[ComponentDef], traces: list[TraceDef], vias: list[ViaDef]) -> list[Path]:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    base = "aquarium_controller"
    files: list[Path] = []

    def build_layer(layer_name: str, ext: str, include_traces: str | None, pad_filter, mask_expand: float = 0.0) -> Path:
        ap_map: dict[str, int] = {}
        apertures: dict[int, str] = {}
        ops: list[str] = []

        def get_ap(spec: str) -> int:
            if spec not in ap_map:
                code = 10 + len(ap_map)
                ap_map[spec] = code
                apertures[code] = spec
            return ap_map[spec]

        # Pads
        for c in comps:
            for p, px, py, pw, ph in c.transformed_pads():
                if not pad_filter(p):
                    continue
                ew, eh = pw + 2.0 * mask_expand, ph + 2.0 * mask_expand
                spec = f"C,{ew:.4f}" if p.shape == "circle" else f"R,{ew:.4f}X{eh:.4f}"
                d = get_ap(spec)
                ops.append(f"D{d}*")
                ops.append(f"X{gcoord(px)}Y{gcoord(gbr_y(py))}D03*")

        # Vias (copper layers only — tented mask)
        if include_traces in ("F.Cu", "B.Cu"):
            for v in vias:
                d = get_ap(f"C,{v.dia:.4f}")
                ops.append(f"D{d}*")
                ops.append(f"X{gcoord(v.x)}Y{gcoord(gbr_y(v.y))}D03*")

        # Traces
        if include_traces:
            for tr in traces:
                if tr.layer != include_traces:
                    continue
                d = get_ap(f"C,{tr.width:.4f}")
                ops.append(f"D{d}*")
                for a, b in zip(tr.pts, tr.pts[1:]):
                    ops.append(f"X{gcoord(a[0])}Y{gcoord(gbr_y(a[1]))}D02*")
                    ops.append(f"X{gcoord(b[0])}Y{gcoord(gbr_y(b[1]))}D01*")

        # B.Cu solid GND pour polygon (excluding antenna keepout)
        if include_traces == "B.Cu":
            poly = [(0.5, 0.5), (36.8, 0.5), (36.8, 7.0), (55.2, 7.0), (55.2, 0.5), (79.5, 0.5), (79.5, 59.5), (0.5, 59.5), (0.5, 0.5)]
            ops.append("G36*")
            ops.append(f"X{gcoord(poly[0][0])}Y{gcoord(gbr_y(poly[0][1]))}D02*")
            for px, py in poly[1:]:
                ops.append(f"X{gcoord(px)}Y{gcoord(gbr_y(py))}D01*")
            ops.append("G37*")

        out = GERBER_DIR / f"{base}.{ext}"
        write_gerber_file(out, layer_name, apertures, ops)
        files.append(out)
        return out

    # Copper, Soldermask, Solderpaste
    build_layer("Top Copper (F.Cu)", "gtl", "F.Cu", lambda p: p.pad_type in ("smd", "thru_hole"))
    build_layer("Bottom Copper (B.Cu)", "gbl", "B.Cu", lambda p: p.pad_type == "thru_hole")
    build_layer("Top Soldermask (F.Mask)", "gts", None, lambda p: p.pad_type in ("smd", "thru_hole"), mask_expand=0.05)
    build_layer("Bottom Soldermask (B.Mask)", "gbs", None, lambda p: p.pad_type == "thru_hole", mask_expand=0.05)
    build_layer("Top Solderpaste (F.Paste)", "gtp", None, lambda p: p.pad_type == "smd")
    build_layer("Bottom Solderpaste (B.Paste)", "gbp", None, lambda p: False)

    # Top Silkscreen (.gto) & Bottom Silkscreen (.gbo)
    silk_ops: list[str] = ["D10*"]
    for c in comps:
        if c.ref.startswith("H"):
            continue
        x0, y0, x1, y1 = c.courtyard_bbox()
        pts = [(x0 + 0.15, y0 + 0.15), (x1 - 0.15, y0 + 0.15), (x1 - 0.15, y1 - 0.15), (x0 + 0.15, y1 - 0.15), (x0 + 0.15, y0 + 0.15)]
        silk_ops.append(f"X{gcoord(pts[0][0])}Y{gcoord(gbr_y(pts[0][1]))}D02*")
        for px, py in pts[1:]:
            silk_ops.append(f"X{gcoord(px)}Y{gcoord(gbr_y(py))}D01*")
    gto = GERBER_DIR / f"{base}.gto"
    write_gerber_file(gto, "Top Silkscreen (F.SilkS)", {10: "C,0.1500"}, silk_ops)
    files.append(gto)

    gbo = GERBER_DIR / f"{base}.gbo"
    write_gerber_file(gbo, "Bottom Silkscreen (B.SilkS)", {10: "C,0.1500"}, [])
    files.append(gbo)

    # Board Outline (.gm1)
    edge_ops: list[str] = ["D10*"]
    for kind, coords in rounded_rect_segments(BOARD_W, BOARD_H, CORNER_R):
        if kind == "line":
            x1, y1, x2, y2 = coords
            edge_ops.append(f"X{gcoord(x1)}Y{gcoord(gbr_y(y1))}D02*")
            edge_ops.append(f"X{gcoord(x2)}Y{gcoord(gbr_y(y2))}D01*")
        else:
            x1, y1, xm, ym, x2, y2 = coords
            # Approximate 2mm corner arc with 4 linear chords (<0.015mm chord error)
            edge_ops.append(f"X{gcoord(x1)}Y{gcoord(gbr_y(y1))}D02*")
            edge_ops.append(f"X{gcoord(xm)}Y{gcoord(gbr_y(ym))}D01*")
            edge_ops.append(f"X{gcoord(x2)}Y{gcoord(gbr_y(y2))}D01*")
    gm1 = GERBER_DIR / f"{base}.gm1"
    write_gerber_file(gm1, "Board Outline (Edge.Cuts 80x60mm)", {10: "C,0.1500"}, edge_ops)
    files.append(gm1)

    # Excellon PTH & NPTH Drill files
    pth_holes: dict[float, list[tuple[float, float]]] = {}
    npth_holes: dict[float, list[tuple[float, float]]] = {}
    for c in comps:
        for p, px, py, _, _ in c.transformed_pads():
            if p.pad_type == "thru_hole" and p.drill > 0:
                pth_holes.setdefault(round(p.drill, 3), []).append((px, gbr_y(py)))
            elif p.pad_type == "np_thru_hole" and p.drill > 0:
                npth_holes.setdefault(round(p.drill, 3), []).append((px, gbr_y(py)))
    for v in vias:
        pth_holes.setdefault(round(v.drill, 3), []).append((v.x, gbr_y(v.y)))

    def write_excellon(path: Path, holes: dict[float, list[tuple[float, float]]], title: str) -> None:
        dlines = ["M48", f"; {title}", "FMAT,2", "METRIC,TZ"]
        tools = sorted(holes.keys())
        for idx, dia in enumerate(tools, start=1):
            dlines.append(f"T{idx}C{dia:.3f}")
        dlines.append("%")
        dlines.append("G90")
        dlines.append("G05")
        for idx, dia in enumerate(tools, start=1):
            dlines.append(f"T{idx}")
            for hx, hy in holes[dia]:
                dlines.append(f"X{hx:.3f}Y{hy:.3f}")
        dlines.append("T0")
        dlines.append("M30")
        path.write_text("\n".join(dlines) + "\n", encoding="utf-8")
        files.append(path)

    write_excellon(GERBER_DIR / f"{base}-PTH.drl", pth_holes, "Plated Through Holes & Vias")
    write_excellon(GERBER_DIR / f"{base}-NPTH.drl", npth_holes, "Non-Plated Mounting Holes (4x M3 3.2mm)")

    # Zip Gerber package for direct JLCPCB / PCBWay upload
    zip_path = MFG_DIR / "gerber_aquarium_controller_v1.0.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in files:
            zf.write(f, arcname=f.name)
    return files


# =========================================================================
# 5. JLCPCB BOM & CPL
# =========================================================================
def generate_bom_and_cpl(comps: list[ComponentDef]) -> None:
    MFG_DIR.mkdir(parents=True, exist_ok=True)
    grouped: dict[tuple[str, str, str, str, str, float], list[str]] = {}
    for c in comps:
        if c.ref.startswith("H"):
            continue
        key = (c.value, c.footprint, c.lcsc, c.mpn, c.desc, c.unit_price_usd)
        grouped.setdefault(key, []).append(c.ref)

    with (MFG_DIR / "bom_jlcpcb.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer Part #", "Quantity", "Unit Price (USD)", "Description"])
        for (val, fp, lcsc, mpn, desc, price), refs in sorted(grouped.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(refs), fp.split(":")[-1], lcsc, mpn, len(refs), f"{price:.2f}", desc])

    with (MFG_DIR / "cpl_jlcpcb.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if c.ref.startswith("H") or not c.smt:
                continue
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{gbr_y(c.y):.3f}mm", "Top", f"{int(c.rot) % 360}"])


# =========================================================================
# 6. High-Resolution Engineering SVG Drawings (PCB, Enclosure Fit, Block Diagram)
# =========================================================================
def generate_svgs(comps: list[ComponentDef], traces: list[TraceDef], vias: list[ViaDef]) -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    # A. PCB Top/Bottom Copper & Silkscreen Layout SVG
    scale = 11.0
    ox, oy = 70.0, 65.0
    svg_w, svg_h = int(BOARD_W * scale + 150), int(BOARD_H * scale + 150)

    def sx(x: float) -> float:
        return ox + x * scale

    def sy(y: float) -> float:
        return oy + y * scale

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}" font-family="system-ui,-apple-system,sans-serif">',
        '<rect width="100%" height="100%" fill="#101418"/>',
        f'<text x="{ox}" y="28" fill="#f0efec" font-size="18" font-weight="700">Maker Guild #31 — Aquarium Controller 2-Layer PCB (80.0 × 60.0 mm)</text>',
        f'<text x="{ox}" y="48" fill="#9aa4b0" font-size="12">F.Cu (Red) · B.Cu (Blue) · Silkscreen (White) · Antenna Keepout (Amber) · 4× Ø3.2 mm M3 Holes @ 72×52 mm</text>',
        # Board FR4 substrate
        f'<rect x="{sx(0):.1f}" y="{sy(0):.1f}" width="{BOARD_W*scale:.1f}" height="{BOARD_H*scale:.1f}" rx="{CORNER_R*scale:.1f}" fill="#123828" stroke="#e5c158" stroke-width="2.2"/>',
        # Antenna keepout
        f'<rect x="{sx(37):.1f}" y="{sy(0):.1f}" width="{18*scale:.1f}" height="{6.8*scale:.1f}" fill="#d9822b" fill-opacity="0.22" stroke="#f5a623" stroke-dasharray="5 3" stroke-width="1.3"/>',
        f'<text x="{sx(46):.1f}" y="{sy(3.8):.1f}" text-anchor="middle" fill="#ffd27d" font-size="10" font-weight="700">ANTENNA KEEPOUT (NO COPPER)</text>',
    ]

    # Bottom traces
    for tr in traces:
        if tr.layer != "B.Cu":
            continue
        pts = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in tr.pts)
        parts.append(f'<polyline points="{pts}" fill="none" stroke="#3b82f6" stroke-opacity="0.72" stroke-width="{max(1.5, tr.width*scale):.1f}" stroke-linecap="round" stroke-linejoin="round"/>')

    # Top traces
    for tr in traces:
        if tr.layer != "F.Cu":
            continue
        pts = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in tr.pts)
        parts.append(f'<polyline points="{pts}" fill="none" stroke="#ef4444" stroke-opacity="0.88" stroke-width="{max(1.5, tr.width*scale):.1f}" stroke-linecap="round" stroke-linejoin="round"/>')

    # Vias
    for v in vias:
        parts.append(f'<circle cx="{sx(v.x):.1f}" cy="{sy(v.y):.1f}" r="{v.dia*scale/2:.1f}" fill="#d4af37"/>')
        parts.append(f'<circle cx="{sx(v.x):.1f}" cy="{sy(v.y):.1f}" r="{v.drill*scale/2:.1f}" fill="#101418"/>')

    # Components & pads
    led_colors = {"LED1": "#22c55e", "LED2": "#3b82f6", "LED3": "#f97316", "LED4": "#06b6d4", "LED5": "#eab308", "LED6": "#ef4444"}
    for c in comps:
        x0, y0, x1, y1 = c.courtyard_bbox()
        if c.ref.startswith("H"):
            parts.append(f'<circle cx="{sx(c.x):.1f}" cy="{sy(c.y):.1f}" r="{3.1*scale:.1f}" fill="none" stroke="#94a3b8" stroke-dasharray="3 2" stroke-width="1"/>')
            parts.append(f'<circle cx="{sx(c.x):.1f}" cy="{sy(c.y):.1f}" r="{1.6*scale:.1f}" fill="#101418" stroke="#e5c158" stroke-width="1.8"/>')
            lbl_y = c.y + 4.4 if c.y < 30.0 else c.y - 3.6
            parts.append(f'<text x="{sx(c.x):.1f}" y="{sy(lbl_y):.1f}" text-anchor="middle" fill="#cbd5e1" font-size="9">{c.ref}</text>')
            continue
        fill_col = led_colors.get(c.ref, "#1e293b")
        parts.append(f'<rect x="{sx(x0):.1f}" y="{sy(y0):.1f}" width="{(x1-x0)*scale:.1f}" height="{(y1-y0)*scale:.1f}" rx="2" fill="{fill_col}" fill-opacity="{0.82 if c.ref in led_colors else 0.58}" stroke="#e2e8f0" stroke-width="1.1"/>')
        for p, px, py, pw, ph in c.transformed_pads():
            if p.pad_type == "smd":
                parts.append(f'<rect x="{sx(px - pw/2):.1f}" y="{sy(py - ph/2):.1f}" width="{pw*scale:.1f}" height="{ph*scale:.1f}" fill="#e6b84c" stroke="#926b14" stroke-width="0.6"/>')
            else:
                parts.append(f'<circle cx="{sx(px):.1f}" cy="{sy(py):.1f}" r="{max(pw,ph)*scale/2:.1f}" fill="#e6b84c"/>')
                parts.append(f'<circle cx="{sx(px):.1f}" cy="{sy(py):.1f}" r="{p.drill*scale/2:.1f}" fill="#101418"/>')
        lbl_sz = 11 if (x1 - x0) >= 12 else 8.5
        parts.append(f'<text x="{sx(c.x):.1f}" y="{sy(c.y)+3:.1f}" text-anchor="middle" fill="#f8fafc" font-size="{lbl_sz}" font-weight="700">{c.ref}</text>')

    # Dimension callouts
    parts.append(f'<line x1="{sx(0):.1f}" y1="{sy(62.8):.1f}" x2="{sx(80):.1f}" y2="{sy(62.8):.1f}" stroke="#94a3b8" stroke-width="1.2"/>')
    parts.append(f'<text x="{sx(40):.1f}" y="{sy(64.5):.1f}" text-anchor="middle" fill="#e2e8f0" font-size="12" font-weight="600">80.00 mm (Mounting Hole Pitch X = 72.00 mm)</text>')
    parts.append(f'<line x1="{sx(-3.0):.1f}" y1="{sy(0):.1f}" x2="{sx(-3.0):.1f}" y2="{sy(60):.1f}" stroke="#94a3b8" stroke-width="1.2"/>')
    parts.append(f'<text x="{sx(-4.5):.1f}" y="{sy(30):.1f}" text-anchor="middle" fill="#e2e8f0" font-size="12" font-weight="600" transform="rotate(-90 {sx(-4.5):.1f} {sy(30):.1f})">60.00 mm (Pitch Y = 52.00 mm)</text>')
    parts.append("</svg>")
    (DOCS_DIR / "pcb_top_bottom.svg").write_text("\n".join(parts), encoding="utf-8")

    # B. Enclosure 1:1 Mechanical Fit Overlay SVG (130 x 90 mm IP65 Enclosure + 80 x 60 mm PCB)
    es = 6.5
    eox, eoy = 95.0, 175.0
    ew, eh = 130.0, 90.0
    esvg_w, esvg_h = int(ew * es + 190), int(eh * es + 315)
    # Enclosure CAD center = (65, 45) in SVG enclosure coords; PCB origin = (25, 15)
    eparts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{esvg_w}" height="{esvg_h}" viewBox="0 0 {esvg_w} {esvg_h}" font-family="system-ui,-apple-system,sans-serif">',
        '<rect width="100%" height="100%" fill="#f8fafc"/>',
        f'<text x="{eox}" y="34" fill="#0f172a" font-size="18" font-weight="700">1:1 Mechanical Alignment: PCB (80×60 mm) inside IP65 Enclosure (130×90 mm)</text>',
        f'<text x="{eox}" y="56" fill="#475569" font-size="12">Upstream Ref: 20261231-7db2c2ab · 4× M3 Bosses (±36, ±26) · 6× PG7 Glands (Front: R1+2, R3, R4, DC | Rear: T, pH)</text>',
        # Outer enclosure
        f'<rect x="{eox}" y="{eoy}" width="{ew*es}" height="{eh*es}" rx="{10*es}" fill="#18566C" fill-opacity="0.16" stroke="#18566C" stroke-width="2.5"/>',
        # Gasket seal path (inset 9.4)
        f'<rect x="{eox+9.4*es}" y="{eoy+9.4*es}" width="{(ew-18.8)*es}" height="{(eh-18.8)*es}" rx="{8*es}" fill="none" stroke="#f79540" stroke-width="4" stroke-dasharray="10 4"/>',
        # Inner cavity clear opening (104.8 x 64.8)
        f'<rect x="{eox+12.6*es}" y="{eoy+12.6*es}" width="{104.8*es}" height="{64.8*es}" rx="{4.8*es}" fill="#ffffff" stroke="#64748b" stroke-width="1.2"/>',
        # PCB 80x60 centered
        f'<rect x="{eox+25*es}" y="{eoy+15*es}" width="{80*es}" height="{60*es}" rx="{2*es}" fill="#14532d" fill-opacity="0.88" stroke="#eab308" stroke-width="2"/>',
    ]
    # 6 PG7 Glands (front: y=90, x=65 + (-37.5,-12.5,+12.5,+37.5); rear: y=0, x=65 + (-32,+32))
    glands = [
        (65 - 37.5, 90, "R1+2", 1),
        (65 - 12.5, 90, "R3", 1),
        (65 + 12.5, 90, "R4", 1),
        (65 + 37.5, 90, "DC", 1),
        (65 - 32.0, 0, "T", -1),
        (65 + 32.0, 0, "pH", -1),
    ]
    for gx, gy, glbl, side in glands:
        cx, cy = eox + gx * es, eoy + gy * es
        eparts.append(f'<rect x="{cx-6.4*es:.1f}" y="{cy + (0 if side>0 else -11*es):.1f}" width="{12.8*es:.1f}" height="{11*es:.1f}" rx="3" fill="#334155"/>')
        eparts.append(f'<rect x="{cx-10*es:.1f}" y="{cy + (-6*es if side>0 else 0):.1f}" width="{20*es:.1f}" height="{6*es:.1f}" fill="#64748b" fill-opacity="0.55" stroke="#1e293b"/>')
        eparts.append(f'<text x="{cx:.1f}" y="{cy + (16*es if side>0 else -13.5*es):.1f}" text-anchor="middle" fill="#0f172a" font-size="13" font-weight="700">{glbl}</text>')

    # Draw major PCB components inside enclosure overlay
    for c in comps:
        px, py = eox + (25.0 + c.x) * es, eoy + (15.0 + c.y) * es
        if c.ref.startswith("H"):
            eparts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{4.2*es:.1f}" fill="none" stroke="#38bdf8" stroke-width="1.5"/>')
            eparts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{1.6*es:.1f}" fill="#f8fafc" stroke="#0f172a" stroke-width="1.4"/>')
        elif c.ref in ("U1", "K1", "K2", "J1", "J2", "J3", "J5", "J6", "J7", "J8", "BZ1", "LED1", "LED2", "LED3", "LED4", "LED5", "LED6"):
            x0, y0, x1, y1 = c.courtyard_bbox()
            col = led_colors.get(c.ref, "#334155" if c.ref.startswith("J") else "#475569")
            eparts.append(f'<rect x="{eox+(25+x0)*es:.1f}" y="{eoy+(15+y0)*es:.1f}" width="{(x1-x0)*es:.1f}" height="{(y1-y0)*es:.1f}" rx="2" fill="{col}" stroke="#f8fafc" stroke-width="1"/>')
            if not c.ref.startswith("LED"):
                eparts.append(f'<text x="{px:.1f}" y="{py+4:.1f}" text-anchor="middle" fill="#ffffff" font-size="10" font-weight="700">{c.ref}</text>')
    eparts.append("</svg>")
    (DOCS_DIR / "enclosure_fit.svg").write_text("\n".join(eparts), encoding="utf-8")

    # C. Electrical Schematic Architecture Block Diagram SVG
    bparts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="640" viewBox="0 0 1120 640" font-family="system-ui,-apple-system,sans-serif">',
        '<rect width="100%" height="100%" fill="#fcfcfb"/>',
        '<text x="32" y="38" fill="#0b0b0b" font-size="20" font-weight="700">Maker Guild #31 — Aquarium Controller Electrical Architecture (KiCad 8 Schematic Summary)</text>',
        '<text x="32" y="60" fill="#52514e" font-size="12">Dual 5V Power OR-ing (USB-C + DC) · AMS1117-3.3 · CH340C Auto-Boot · ESP32-WROOM-32E · MCP6002 pH AFE · INA180A1 Pump Sense</text>',
    ]
    blocks = [
        (32, 90, 260, 150, "#dbeafe", "#2a78d6", "Power & USB-C Programming", [
            "J1 USB-C (5.1k CC1/CC2, F1 2A PTC)",
            "J2 DC 5V Terminal + SMBJ5.0A TVS",
            "D2/D3 SS34 Schottky OR-ing -> +5V",
            "C1 470uF Bulk + U3 AMS1117-3.3 -> +3V3",
            "U2 CH340C + Q1/Q2 Auto-Reset (EN/IO0)",
        ]),
        (32, 270, 260, 145, "#dcfce7", "#1baf7a", "Sensors (Rear PG7 Glands)", [
            "J7 [T]: DS18B20 1-Wire -> GPIO4",
            "  + R20 4.7k Pull-up + D8 ESD",
            "J8 [pH]: pH Probe -> U5 MCP6002 AFE",
            "  1.65V Ref + High-Z Buffer + RC + BAT54S",
            "  -> GPIO34 (ADC1_CH6, WiFi-safe)",
        ]),
        (32, 445, 260, 145, "#fef3c7", "#d97706", "UI: Transparent-Lid 6 LEDs & Btn", [
            "LED1 Green: +3V3 Power OK",
            "LED2 Blue (GPIO18): WiFi / AP",
            "LED3 Orange (GPIO19): Heater R1",
            "LED4 Cyan (GPIO21): Pump R2",
            "LED5 Yellow (GPIO22) / LED6 Red (GPIO23)",
            "SW3 (GPIO33): Feed / 5s WiFi Reset",
        ]),
        (380, 170, 310, 310, "#ede9fe", "#6250d6", "U1: ESP32-WROOM-32E-N4", [
            "Xtensa LX6 Dual-Core 240MHz · 4MB Flash",
            "WiFi STA/SoftAP + SNTP + HTTP Web UI",
            "--------------------------------------",
            "GPIO4  : DS18B20 1-Wire DQ",
            "GPIO34 : pH ADC1_CH6",
            "GPIO35 : Pump INA180A1 ADC1_CH7",
            "GPIO25 : R1 Heater Relay (Active-High)",
            "GPIO26 : R2 Pump Relay (Active-High)",
            "GPIO27 : R3 LED Strip PWM (1kHz 12-bit)",
            "GPIO17 : R4 Feeder Servo (50Hz 500-2500us)",
            "GPIO16 : BZ1 Alarm Piezo Buzzer",
            "GPIO18..23 : Top-Row Status LED2..LED6",
            "GPIO1/3 : UART0 via CH340C USB-C",
        ]),
        (780, 90, 305, 165, "#fee2e2", "#d03b3b", "R1+2 Relays & Pump Fault Sense", [
            "K1 SRD-05VDC-SL-C (Heater R1, 10A)",
            "  Q3 S8050 + D5 SS14 + 10k Boot-Off",
            "K2 SRD-05VDC-SL-C (Pump R2, 10A)",
            "  Q4 S8050 + D6 SS14 + 10k Boot-Off",
            "R_SHUNT 0.05Ω + U4 INA180A1 (20V/V)",
            "  -> GPIO35 (1mV/mA Dry-Run & Stall)",
        ]),
        (780, 285, 305, 130, "#ffedd5", "#eb6834", "R3 LED Strip Dimmer (PWM)", [
            "GPIO27 -> R23 100Ω -> Q5 AO3400A (5.7A)",
            "R24 10k Gate Pulldown (Boot-Safe OFF)",
            "D7 SS34 Flyback Clamp",
            "J5 2P 5.08mm Terminal (+5V, LED-)",
        ]),
        (780, 445, 305, 145, "#e0f2fe", "#0284c7", "R4 Feeder Servo & Alarm Buzzer", [
            "GPIO17 -> R25 330Ω -> J6 3P Servo Header",
            "C14 220uF Local Anti-Brownout Bulk Cap",
            "--------------------------------------",
            "GPIO16 -> Q6 S8050 -> BZ1 MLT-7525",
            "Local Audible Fault Alert (Web Ack)",
        ]),
    ]
    for x, y, w, h, bg, bd, title, items in blocks:
        bparts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{bg}" stroke="{bd}" stroke-width="2"/>')
        bparts.append(f'<text x="{x+14}" y="{y+24}" fill="#0b0b0b" font-size="13.5" font-weight="700">{title}</text>')
        for i, line in enumerate(items):
            bparts.append(f'<text x="{x+14}" y="{y+46+i*19}" fill="#1f2937" font-size="11.5">{line}</text>')
    # Connecting arrows
    arrows = [
        (292, 165, 380, 240, "#2a78d6"),
        (292, 340, 380, 330, "#1baf7a"),
        (292, 510, 380, 420, "#d97706"),
        (690, 235, 780, 175, "#d03b3b"),
        (690, 345, 780, 345, "#eb6834"),
        (690, 425, 780, 510, "#0284c7"),
    ]
    for x1, y1, x2, y2, col in arrows:
        bparts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="2.5"/>')
        bparts.append(f'<circle cx="{x2}" cy="{y2}" r="4" fill="{col}"/>')
    bparts.append("</svg>")
    (DOCS_DIR / "schematic_block.svg").write_text("\n".join(bparts), encoding="utf-8")


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    MFG_DIR.mkdir(parents=True, exist_ok=True)
    comps, traces, vias = build_design()
    write_kicad_pro()
    write_kicad_sch(comps)
    net_ids = write_kicad_pcb(comps, traces, vias)
    gerber_files = generate_gerbers_and_drills(comps, traces, vias)
    generate_bom_and_cpl(comps)
    generate_svgs(comps, traces, vias)

    total_bom = sum(c.unit_price_usd for c in comps if not c.ref.startswith("H"))
    print(
        f"Generated KiCad 8 project: {len(comps)} footprints, {len(net_ids)-1} nets, "
        f"{len(traces)} routed trace groups, {len(vias)} vias, {len(gerber_files)} Gerber/Drill files, "
        f"est. BOM ${total_bom:.2f}/board"
    )


if __name__ == "__main__":
    main()
