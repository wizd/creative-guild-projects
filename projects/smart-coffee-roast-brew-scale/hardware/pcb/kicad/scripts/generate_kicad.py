#!/usr/bin/env python3
"""
Deterministic KiCad 8/9 Project, Schematic, PCB, Gerber, Drill & JLCPCB BOM/CPL Generator
for BrewFlow Mainboard (70.0 x 45.0 x 1.6 mm), parameterized directly from Phase 1
MECHANICAL_INTERFACE.json.

License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
MECH_PATH = REPO_ROOT / "MECHANICAL_INTERFACE.json"
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
PROD_DIR = KICAD_DIR / "production"
GERBER_DIR = PROD_DIR / "gerbers"

NAMESPACE = uuid.UUID("6b8f2b10-5c74-4e3a-9d1a-000000000063")


def det_uuid(tag: str) -> str:
    return str(uuid.uuid5(NAMESPACE, tag))


@dataclass
class PadDef:
    num: str
    dx: float
    dy: float
    w: float
    h: float
    net: str
    pad_type: str = "smd"  # smd | thru_hole | np_thru_hole
    drill: float = 0.0
    shape: str = "roundrect"


@dataclass
class CompDef:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float  # KiCad X (mm), 0..70
    y: float  # KiCad Y (mm), 0..45 (top=0 rear, bottom=45 front)
    rot: float
    body_w: float
    body_h: float
    height_mm: float
    layer: str = "F.Cu"
    description: str = ""
    symbol_lib: str = "Device:R"
    zone: str = "digital"  # digital | analog | rf | power | io
    pads: list[PadDef] = field(default_factory=list)


def make_2pad(p1_net: str, p2_net: str, pitch: float = 1.6, w: float = 0.9, h: float = 0.95) -> list[PadDef]:
    return [
        PadDef("1", -pitch / 2, 0.0, w, h, p1_net),
        PadDef("2", pitch / 2, 0.0, w, h, p2_net),
    ]


def make_sot23_3(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -0.95, 1.1, 0.6, 0.7, nets[0]),
        PadDef("2", 0.95, 1.1, 0.6, 0.7, nets[1]),
        PadDef("3", 0.0, -1.1, 0.6, 0.7, nets[2]),
    ]


def make_sot23_5(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -1.1, -0.95, 0.6, 0.7, nets[0]),
        PadDef("2", -1.1, 0.0, 0.6, 0.7, nets[1]),
        PadDef("3", -1.1, 0.95, 0.6, 0.7, nets[2]),
        PadDef("4", 1.1, 0.95, 0.6, 0.7, nets[3]),
        PadDef("5", 1.1, -0.95, 0.6, 0.7, nets[4]),
    ]


def make_sot23_6(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -1.1, -0.95, 0.6, 0.65, nets[0]),
        PadDef("2", -1.1, 0.0, 0.6, 0.65, nets[1]),
        PadDef("3", -1.1, 0.95, 0.6, 0.65, nets[2]),
        PadDef("4", 1.1, 0.95, 0.6, 0.65, nets[3]),
        PadDef("5", 1.1, 0.0, 0.6, 0.65, nets[4]),
        PadDef("6", 1.1, -0.95, 0.6, 0.65, nets[5]),
    ]


def make_soic(n: int, nets: list[str], pitch: float = 1.27, span_x: float = 5.4) -> list[PadDef]:
    half = n // 2
    pads = []
    y0 = -((half - 1) * pitch) / 2.0
    for i in range(half):
        pads.append(PadDef(str(i + 1), -span_x / 2, y0 + i * pitch, 1.5, 0.6, nets[i]))
    for i in range(half):
        pads.append(PadDef(str(half + i + 1), span_x / 2, y0 + (half - 1 - i) * pitch, 1.5, 0.6, nets[half + i]))
    return pads


def make_header(n: int, nets: list[str], pitch: float = 1.25, horizontal: bool = True) -> list[PadDef]:
    pads = []
    start = -((n - 1) * pitch) / 2.0
    for i in range(n):
        offset = start + i * pitch
        if horizontal:
            pads.append(PadDef(str(i + 1), offset, 0.0, 0.75, 1.4, nets[i]))
        else:
            pads.append(PadDef(str(i + 1), 0.0, offset, 1.4, 0.75, nets[i]))
    return pads


def build_design() -> tuple[dict, list[CompDef], list[tuple[str, float, float, float, float, float, str]]]:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    bw, bh, _bt = mech["pcb"]["size_mm"]
    assert abs(bw - 70.0) < 1e-6 and abs(bh - 45.0) < 1e-6

    # World -> PCB local -> KiCad top-down
    pcb_y0 = mech["pcb"]["aabb_mm"][0][1]
    usb_local_y = mech["usb_c"]["opening_center_xyz"][1] - pcb_y0  # 36.0 - 15.1 = 20.9
    usb_kicad_y = round(bh - usb_local_y, 3)  # 24.1

    # ESP32-C3-MINI-1-N4 simplified representative castellation/LGA pads for key signals
    esp_pins = [
        ("1", -6.0, -1.5, "DGND"),
        ("2", -6.0, -0.5, "DGND"),
        ("3", -6.0, 0.5, "DVDD_3V3"),
        ("4", -6.0, 1.5, "VBAT_ADC"),     # GPIO0
        ("5", -6.0, 2.5, "HX711_DOUT"),   # GPIO1
        ("6", -6.0, 3.5, "STRAP_GPIO2"),  # GPIO2
        ("7", -6.0, 4.5, "HX711_SCK"),    # GPIO3
        ("8", -6.0, 5.5, "ESP_EN"),       # EN
        ("9", -4.0, 7.5, "TOUCH_TIMER"),  # GPIO4
        ("10", -2.5, 7.5, "TOUCH_TARE"),  # GPIO5
        ("11", -1.0, 7.5, "OLED_SDA"),    # GPIO6
        ("12", 0.5, 7.5, "OLED_SCL"),     # GPIO7
        ("13", 2.0, 7.5, "STAT_LED_N"),   # GPIO8
        ("14", 3.5, 7.5, "BOOT_GPIO9"),   # GPIO9
        ("15", 5.0, 7.5, "OLED_RES"),     # GPIO10
        ("16", 6.0, 5.5, "USB_DN"),       # GPIO18
        ("17", 6.0, 4.5, "USB_DP"),       # GPIO19
        ("18", 6.0, 3.5, "CHG_STAT"),     # GPIO20
        ("19", 6.0, 2.5, "VBUS_DET"),     # GPIO21
        ("20", 6.0, 0.5, "DGND"),
    ]
    esp_pads = [PadDef(n, dx, dy, 0.9, 0.55, net) for n, dx, dy, net in esp_pins]

    # 30-pin 0.5mm FPC ZIF connector for bare 0.96" SSD1306 OLED (I2C mode strapped: BS1=1, BS2=0, BS0=0)
    fpc_nets = [
        "DGND", "OLED_C2P", "OLED_C2N", "OLED_C1P", "OLED_C1N", "DGND",
        "DGND", "DGND", "DVDD_3V3", "DGND", "DVDD_3V3", "DGND",
        "DGND", "OLED_RES", "DGND", "DGND", "DGND", "OLED_SCL",
        "OLED_SDA", "OLED_SDA", "DGND", "DGND", "DGND", "DGND",
        "DGND", "OLED_IREF", "OLED_VCOMH", "OLED_VCC", "DGND", "DGND",
    ]
    fpc_pads = []
    for i, net in enumerate(fpc_nets):
        dx = -7.25 + i * 0.5
        fpc_pads.append(PadDef(str(i + 1), dx, -1.6, 0.3, 1.1, net))

    comps: list[CompDef] = [
        # --- MCU & RF Zone (Rear-Center, antenna flush at Y=0..6.5) ---
        CompDef(
            "U0", "ESP32-C3-MINI-1-N4", "RF_Module:ESP32-C3-MINI-1", "C2838502",
            28.0, 8.8, 0.0, 13.2, 16.6, 2.4,
            description="ESP32-C3 RISC-V 160MHz BLE 5.0 + WiFi 2.4GHz 4MB Flash Module",
            symbol_lib="RF_Module:ESP32-C3-MINI-1", zone="rf", pads=esp_pads,
        ),
        CompDef(
            "SW1", "SW_RST", "Button_Switch_SMD:SW_SPST_PTS810", "C318884",
            41.0, 5.5, 0.0, 4.2, 3.2, 2.5,
            description="Reset tactile switch", zone="digital",
            pads=make_2pad("ESP_EN", "DGND", pitch=3.7, w=1.0, h=1.2),
        ),
        CompDef(
            "SW2", "SW_BOOT", "Button_Switch_SMD:SW_SPST_PTS810", "C318884",
            41.0, 11.5, 0.0, 4.2, 3.2, 2.5,
            description="Bootloader GPIO9 tactile switch", zone="digital",
            pads=make_2pad("BOOT_GPIO9", "DGND", pitch=3.7, w=1.0, h=1.2),
        ),
        CompDef(
            "LED1", "GREEN_0603", "LED_SMD:LED_0603_1608Metric", "C72043",
            47.5, 5.5, 0.0, 1.6, 0.8, 0.8,
            description="Status LED (active low via GPIO8)", zone="digital",
            pads=make_2pad("LED_K", "STAT_LED_N"),
        ),
        CompDef(
            "R11", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190",
            47.5, 8.5, 0.0, 1.6, 0.8, 0.5,
            description="Status LED current limit resistor", zone="digital",
            pads=make_2pad("DVDD_3V3", "LED_K"),
        ),
        CompDef(
            "R12", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804",
            39.0, 16.5, 0.0, 1.6, 0.8, 0.5,
            description="ESP32 EN pull-up", zone="digital",
            pads=make_2pad("DVDD_3V3", "ESP_EN"),
        ),
        CompDef(
            "C12", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849",
            43.0, 16.5, 0.0, 1.6, 0.8, 0.8,
            description="ESP32 EN power-on reset delay cap", zone="digital",
            pads=make_2pad("ESP_EN", "DGND"),
        ),
        CompDef(
            "R13", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804",
            39.0, 19.5, 0.0, 1.6, 0.8, 0.5,
            description="ESP32 GPIO2 boot strap pull-up", zone="digital",
            pads=make_2pad("DVDD_3V3", "STRAP_GPIO2"),
        ),
        CompDef(
            "R14", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804",
            43.0, 19.5, 0.0, 1.6, 0.8, 0.5,
            description="ESP32 GPIO8 boot strap pull-up", zone="digital",
            pads=make_2pad("DVDD_3V3", "STAT_LED_N"),
        ),
        CompDef(
            "R15", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804",
            47.0, 19.5, 0.0, 1.6, 0.8, 0.5,
            description="ESP32 GPIO9 BOOT pull-up", zone="digital",
            pads=make_2pad("DVDD_3V3", "BOOT_GPIO9"),
        ),
        CompDef(
            "C13", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702",
            38.0, 22.5, 0.0, 1.6, 0.8, 0.9,
            description="ESP32 bulk decoupling cap", zone="digital",
            pads=make_2pad("DVDD_3V3", "DGND"),
        ),
        CompDef(
            "C14", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663",
            42.0, 22.5, 0.0, 1.6, 0.8, 0.8,
            description="ESP32 high-freq decoupling cap", zone="digital",
            pads=make_2pad("DVDD_3V3", "DGND"),
        ),

        # --- Isolated Analog Weighing Zone (Left-Center, AGND Plane) ---
        CompDef(
            "J_BAT", "JST-PH-2P-RA", "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", "C131335",
            6.5, 13.0, 90.0, 6.0, 7.9, 4.5,
            description="1S 3.7V 1000mAh protected LiPo battery connector (left beam wire exit)", zone="power",
            pads=make_header(2, ["VBAT", "DGND"], pitch=2.0, horizontal=False),
        ),
        CompDef(
            "J_LC", "JST-PH-4P-RA", "Connector_JST:JST_PH_S4B-PH-SM4-TB_1x04-1MP_P2.00mm_Horizontal", "C131337",
            6.5, 25.5, 90.0, 6.0, 9.9, 4.5,
            description="1kg Wheatstone bridge load cell connector (E+, E-, A-, A+)", zone="analog",
            pads=make_header(4, ["LC_EP", "AGND", "LC_AN", "LC_AP"], pitch=2.0, horizontal=False),
        ),
        CompDef(
            "U3", "RT9013-33GB", "Package_TO_SOT_SMD:SOT-23-5", "C47773",
            15.0, 13.0, 0.0, 2.9, 2.8, 1.1,
            description="Dedicated ultra-low-noise 3.3V Analog LDO for HX711 & bridge", zone="analog",
            pads=make_sot23_5(["VSYS", "AGND", "VSYS", "NC_U3", "AVDD_3V3"]),
        ),
        CompDef(
            "C_ALDO1", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849",
            11.5, 16.5, 0.0, 1.6, 0.8, 0.8,
            description="Analog LDO input cap", zone="analog",
            pads=make_2pad("VSYS", "AGND"),
        ),
        CompDef(
            "C_ALDO2", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702",
            15.5, 16.5, 0.0, 1.6, 0.8, 0.9,
            description="Analog LDO output bulk cap", zone="analog",
            pads=make_2pad("AVDD_3V3", "AGND"),
        ),
        CompDef(
            "R_INA", "100R", "Resistor_SMD:R_0603_1608Metric", "C22775",
            13.0, 21.5, 0.0, 1.6, 0.8, 0.5,
            description="HX711 differential EMI series resistor IN+", zone="analog",
            pads=make_2pad("LC_AP", "HX_INAP"),
        ),
        CompDef(
            "R_INB", "100R", "Resistor_SMD:R_0603_1608Metric", "C22775",
            13.0, 24.5, 0.0, 1.6, 0.8, 0.5,
            description="HX711 differential EMI series resistor IN-", zone="analog",
            pads=make_2pad("LC_AN", "HX_INAN"),
        ),
        CompDef(
            "C_DIFF", "100nF_C0G", "Capacitor_SMD:C_0603_1608Metric", "C14663",
            16.5, 23.0, 90.0, 0.8, 1.6, 0.8,
            description="HX711 differential RC anti-aliasing filter cap", zone="analog",
            pads=make_2pad("HX_INAP", "HX_INAN"),
        ),
        CompDef(
            "C_CM1", "10nF", "Capacitor_SMD:C_0603_1608Metric", "C57112",
            13.0, 27.5, 0.0, 1.6, 0.8, 0.8,
            description="Common-mode EMI filter cap A+", zone="analog",
            pads=make_2pad("HX_INAP", "AGND"),
        ),
        CompDef(
            "C_CM2", "10nF", "Capacitor_SMD:C_0603_1608Metric", "C57112",
            16.5, 27.5, 0.0, 1.6, 0.8, 0.8,
            description="Common-mode EMI filter cap A-", zone="analog",
            pads=make_2pad("HX_INAN", "AGND"),
        ),
        CompDef(
            "U4", "HX711", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "C43656",
            22.5, 24.0, 0.0, 6.2, 10.0, 1.75,
            description="24-bit Load Cell ADC (80Hz high-speed mode via JP1)", zone="analog",
            pads=make_soic(16, [
                "AVDD_3V3",   # 1 VSUP
                "HX_BASE",    # 2 BASE
                "LC_EP",      # 3 AVDD (regulated excitation ~2.75V)
                "HX_VFB",     # 4 VFB
                "AGND",       # 5 AGND
                "HX_VBG",     # 6 VBG
                "HX_INAN",    # 7 INA-
                "HX_INAP",    # 8 INA+
                "AGND",       # 9 INB- (unused tied AGND)
                "AGND",       # 10 INB+ (unused tied AGND)
                "HX711_SCK",  # 11 PD_SCK
                "HX711_DOUT", # 12 DOUT
                "AGND",       # 13 XO (NC/unused)
                "AGND",       # 14 XI (internal osc -> AGND)
                "HX_RATE",    # 15 RATE (JP1: HIGH=80Hz, LOW=10Hz)
                "DVDD_3V3",   # 16 DVDD
            ]),
        ),
        CompDef(
            "Q1", "S8550", "Package_TO_SOT_SMD:SOT-23", "C2146",
            14.5, 32.0, 0.0, 2.9, 2.4, 1.1,
            description="PNP pass transistor for HX711 low-noise bridge excitation regulator", zone="analog",
            pads=make_sot23_3(["HX_BASE", "AVDD_3V3", "LC_EP"]),
        ),
        CompDef(
            "R_FB1", "12k_1%", "Resistor_SMD:R_0603_1608Metric", "C22790",
            19.5, 32.5, 0.0, 1.6, 0.8, 0.5,
            description="HX711 excitation voltage feedback top resistor (~2.75V)", zone="analog",
            pads=make_2pad("LC_EP", "HX_VFB"),
        ),
        CompDef(
            "R_FB2", "10k_1%", "Resistor_SMD:R_0603_1608Metric", "C25804",
            23.5, 32.5, 0.0, 1.6, 0.8, 0.5,
            description="HX711 excitation voltage feedback bottom resistor", zone="analog",
            pads=make_2pad("HX_VFB", "AGND"),
        ),
        CompDef(
            "C_AVDD", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702",
            10.5, 32.0, 0.0, 1.6, 0.8, 0.9,
            description="Regulated bridge excitation filter cap", zone="analog",
            pads=make_2pad("LC_EP", "AGND"),
        ),
        CompDef(
            "C_VBG", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663",
            27.5, 29.0, 0.0, 1.6, 0.8, 0.8,
            description="HX711 bandgap reference bypass cap", zone="analog",
            pads=make_2pad("HX_VBG", "AGND"),
        ),
        CompDef(
            "JP1", "80HZ_SEL", "Jumper:SolderJumper-3_P1.3mm_Bridged23_RoundedPad1.0x1.5mm", "C000000",
            28.5, 24.0, 90.0, 1.8, 4.2, 0.2,
            description="HX711 sample rate jumper: 2-3 bridged = 80Hz (default), 1-2 = 10Hz", zone="analog",
            pads=[
                PadDef("1", 0.0, -1.3, 1.5, 1.0, "AGND"),
                PadDef("2", 0.0, 0.0, 1.5, 1.0, "HX_RATE"),
                PadDef("3", 0.0, 1.3, 1.5, 1.0, "AVDD_3V3"),
            ],
        ),
        CompDef(
            "NT1", "0R_STAR_GND", "Resistor_SMD:R_0603_1608Metric", "C21189",
            29.5, 32.5, 0.0, 1.6, 0.8, 0.5,
            description="Single-point AGND-to-DGND star-ground bridge", zone="analog",
            pads=make_2pad("AGND", "DGND"),
        ),

        # --- Battery & VBUS ADC Monitoring ---
        CompDef(
            "R_BAT1", "100k_1%", "Resistor_SMD:R_0603_1608Metric", "C25803",
            34.0, 26.5, 0.0, 1.6, 0.8, 0.5,
            description="Battery voltage divider top resistor (1%)", zone="digital",
            pads=make_2pad("VBAT", "VBAT_ADC"),
        ),
        CompDef(
            "R_BAT2", "100k_1%", "Resistor_SMD:R_0603_1608Metric", "C25803",
            38.0, 26.5, 0.0, 1.6, 0.8, 0.5,
            description="Battery voltage divider bottom resistor (1%)", zone="digital",
            pads=make_2pad("VBAT_ADC", "DGND"),
        ),
        CompDef(
            "C_BAT", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663",
            42.0, 26.5, 0.0, 1.6, 0.8, 0.8,
            description="Battery ADC anti-aliasing cap", zone="digital",
            pads=make_2pad("VBAT_ADC", "DGND"),
        ),
        CompDef(
            "R_VB1", "100k_1%", "Resistor_SMD:R_0603_1608Metric", "C25803",
            34.0, 29.5, 0.0, 1.6, 0.8, 0.5,
            description="USB VBUS detect divider top resistor", zone="digital",
            pads=make_2pad("VBUS_5V", "VBUS_DET"),
        ),
        CompDef(
            "R_VB2", "100k_1%", "Resistor_SMD:R_0603_1608Metric", "C25803",
            38.0, 29.5, 0.0, 1.6, 0.8, 0.5,
            description="USB VBUS detect divider bottom resistor", zone="digital",
            pads=make_2pad("VBUS_DET", "DGND"),
        ),

        # --- OLED 0.96" Bare FPC + I2C Support (Front Edge Y=35..43) ---
        CompDef(
            "J_OLED_FPC", "FPC-30P-0.5mm", "Connector_FFC-FPC:Hirose_FH12-30S-0.5SH_1x30-1MP_P0.50mm_Horizontal", "C2856812",
            35.0, 41.5, 0.0, 19.5, 4.6, 2.0,
            description="30-pin 0.5mm ZIF connector for bare 0.96 inch SSD1306 OLED FPC", zone="io",
            pads=fpc_pads,
        ),
        CompDef(
            "C_OL1", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849",
            27.5, 36.0, 0.0, 1.6, 0.8, 0.8,
            description="OLED charge pump C1 cap", zone="io",
            pads=make_2pad("OLED_C1P", "OLED_C1N"),
        ),
        CompDef(
            "C_OL2", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849",
            31.5, 36.0, 0.0, 1.6, 0.8, 0.8,
            description="OLED charge pump C2 cap", zone="io",
            pads=make_2pad("OLED_C2P", "OLED_C2N"),
        ),
        CompDef(
            "C_OL3", "2.2uF", "Capacitor_SMD:C_0603_1608Metric", "C23630",
            35.5, 36.0, 0.0, 1.6, 0.8, 0.8,
            description="OLED VCC internal boost output cap", zone="io",
            pads=make_2pad("OLED_VCC", "DGND"),
        ),
        CompDef(
            "C_OL4", "2.2uF", "Capacitor_SMD:C_0603_1608Metric", "C23630",
            39.5, 36.0, 0.0, 1.6, 0.8, 0.8,
            description="OLED VCOMH bypass cap", zone="io",
            pads=make_2pad("OLED_VCOMH", "DGND"),
        ),
        CompDef(
            "R_IREF", "390k", "Resistor_SMD:R_0603_1608Metric", "C23026",
            43.5, 36.0, 0.0, 1.6, 0.8, 0.5,
            description="OLED segment current reference resistor", zone="io",
            pads=make_2pad("OLED_IREF", "DGND"),
        ),
        CompDef(
            "R_SDA", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162",
            34.0, 32.5, 0.0, 1.6, 0.8, 0.5,
            description="I2C SDA 400kHz pull-up", zone="digital",
            pads=make_2pad("DVDD_3V3", "OLED_SDA"),
        ),
        CompDef(
            "R_SCL", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162",
            38.0, 32.5, 0.0, 1.6, 0.8, 0.5,
            description="I2C SCL 400kHz pull-up", zone="digital",
            pads=make_2pad("DVDD_3V3", "OLED_SCL"),
        ),
        CompDef(
            "J_OLED_I2C", "JST-GH-4P", "Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal", "C160404",
            48.5, 41.5, 0.0, 6.2, 4.2, 3.0,
            description="Optional 4-pin I2C OLED / debug expansion header", zone="io",
            pads=make_header(4, ["DVDD_3V3", "DGND", "OLED_SCL", "OLED_SDA"], pitch=1.25, horizontal=True),
        ),

        # --- Dual Capacitive Touch Channels (TTP223 x2) ---
        CompDef(
            "U5", "TTP223-BA6", "Package_TO_SOT_SMD:SOT-23-6", "C80757",
            17.5, 40.5, 0.0, 2.9, 2.8, 1.1,
            description="Capacitive touch IC channel 1 (TIMER left electrode)", zone="io",
            pads=make_sot23_6(["TOUCH_TIMER", "DGND", "TP1_IN", "DGND", "DVDD_3V3", "DGND"]),
        ),
        CompDef(
            "R_T1", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190",
            13.5, 40.5, 0.0, 1.6, 0.8, 0.5,
            description="TIMER touch electrode series ESD/EMI resistor", zone="io",
            pads=make_2pad("PAD_TIMER", "TP1_IN"),
        ),
        CompDef(
            "C_T1", "15pF_NP0", "Capacitor_SMD:C_0603_1608Metric", "C1644",
            21.5, 40.5, 0.0, 1.6, 0.8, 0.8,
            description="TIMER touch sensitivity tuning cap (15pF for 1.2mm PC lens)", zone="io",
            pads=make_2pad("TP1_IN", "DGND"),
        ),
        CompDef(
            "C_TU5", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663",
            17.5, 36.5, 0.0, 1.6, 0.8, 0.8,
            description="TTP223 #1 decoupling cap", zone="io",
            pads=make_2pad("DVDD_3V3", "DGND"),
        ),
        CompDef(
            "J_TOUCH_L", "PAD_TIMER", "Connector_PinHeader_2.00mm:PinHeader_1x02_P2.00mm_Vertical", "C124375",
            10.5, 38.0, 0.0, 2.5, 4.2, 1.5,
            description="Solder pads for left Ø12mm TIMER copper foil electrode + shield", zone="io",
            pads=make_header(2, ["PAD_TIMER", "DGND"], pitch=2.0, horizontal=False),
        ),
        CompDef(
            "U6", "TTP223-BA6", "Package_TO_SOT_SMD:SOT-23-6", "C80757",
            56.5, 40.5, 0.0, 2.9, 2.8, 1.1,
            description="Capacitive touch IC channel 2 (TARE right electrode)", zone="io",
            pads=make_sot23_6(["TOUCH_TARE", "DGND", "TP2_IN", "DGND", "DVDD_3V3", "DGND"]),
        ),
        CompDef(
            "R_T2", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190",
            56.5, 36.5, 0.0, 1.6, 0.8, 0.5,
            description="TARE touch electrode series ESD/EMI resistor", zone="io",
            pads=make_2pad("PAD_TARE", "TP2_IN"),
        ),
        CompDef(
            "C_T2", "15pF_NP0", "Capacitor_SMD:C_0603_1608Metric", "C1644",
            52.5, 36.5, 0.0, 1.6, 0.8, 0.8,
            description="TARE touch sensitivity tuning cap (15pF for 1.2mm PC lens)", zone="io",
            pads=make_2pad("TP2_IN", "DGND"),
        ),
        CompDef(
            "C_TU6", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663",
            48.5, 36.5, 0.0, 1.6, 0.8, 0.8,
            description="TTP223 #2 decoupling cap", zone="io",
            pads=make_2pad("DVDD_3V3", "DGND"),
        ),
        CompDef(
            "J_TOUCH_R", "PAD_TARE", "Connector_PinHeader_2.00mm:PinHeader_1x02_P2.00mm_Vertical", "C124375",
            61.5, 34.5, 0.0, 2.5, 4.2, 1.5,
            description="Solder pads for right Ø12mm TARE copper foil electrode + shield", zone="io",
            pads=make_header(2, ["PAD_TARE", "DGND"], pitch=2.0, horizontal=False),
        ),

        # --- USB-C Interface, LiPo Charger, Power Path & Digital LDO (Right Edge) ---
        CompDef(
            "J_USB", "JST-GH-6P_USBC", "Connector_JST:JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal", "C160406",
            65.0, usb_kicad_y, 90.0, 4.5, 9.2, 3.0,
            description="Flex-tail USB-C receptacle header aligned to +X opening (Y_local=20.9mm)", zone="power",
            pads=make_header(6, ["VBUS_5V", "DGND", "USB_DN_EXT", "USB_DP_EXT", "USB_CC1", "USB_CC2"], pitch=1.25, horizontal=False),
        ),
        CompDef(
            "U7", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "C7519",
            59.0, 21.5, 0.0, 2.9, 2.8, 1.1,
            description="USB 2.0 ESD protection diode array", zone="power",
            pads=make_sot23_6(["USB_DN_EXT", "DGND", "USB_DP_EXT", "USB_DP", "VBUS_5V", "USB_DN"]),
        ),
        CompDef(
            "R_CC1", "5.1k_1%", "Resistor_SMD:R_0603_1608Metric", "C23186",
            59.0, 26.0, 0.0, 1.6, 0.8, 0.5,
            description="USB-C CC1 sink pulldown (5V 500mA-3A request)", zone="power",
            pads=make_2pad("USB_CC1", "DGND"),
        ),
        CompDef(
            "R_CC2", "5.1k_1%", "Resistor_SMD:R_0603_1608Metric", "C23186",
            59.0, 28.5, 0.0, 1.6, 0.8, 0.5,
            description="USB-C CC2 sink pulldown", zone="power",
            pads=make_2pad("USB_CC2", "DGND"),
        ),
        CompDef(
            "U1", "TP4056", "Package_SO:SOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm", "C16581",
            54.5, 13.5, 0.0, 6.0, 5.0, 1.75,
            description="1S LiPo linear charger IC (500mA configured via R_PROG=2.4k)", zone="power",
            pads=make_soic(8, [
                "DGND",      # 1 TEMP (tied GND when no NTC)
                "CHG_PROG",  # 2 PROG
                "DGND",      # 3 GND
                "VBUS_5V",   # 4 VCC
                "VBAT",      # 5 BAT
                "STDBY_N",   # 6 STDBY#
                "CHG_STAT",  # 7 CHRG#
                "VBUS_5V",   # 8 CE
            ]),
        ),
        CompDef(
            "R_PROG", "2.4k_1%", "Resistor_SMD:R_0603_1608Metric", "C22959",
            49.0, 13.5, 0.0, 1.6, 0.8, 0.5,
            description="TP4056 charge current set resistor (500mA = 0.5C for 1000mAh LiPo)", zone="power",
            pads=make_2pad("CHG_PROG", "DGND"),
        ),
        CompDef(
            "C_CHG1", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702",
            54.5, 8.5, 0.0, 1.6, 0.8, 0.9,
            description="TP4056 VBUS input cap", zone="power",
            pads=make_2pad("VBUS_5V", "DGND"),
        ),
        CompDef(
            "C_CHG2", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702",
            59.0, 13.5, 0.0, 1.6, 0.8, 0.9,
            description="TP4056 BAT output cap", zone="power",
            pads=make_2pad("VBAT", "DGND"),
        ),
        CompDef(
            "Q2", "AO3401A", "Package_TO_SOT_SMD:SOT-23", "C15127",
            52.5, 22.0, 0.0, 2.9, 2.4, 1.1,
            description="P-channel MOSFET for automatic USB/LiPo power-path load sharing", zone="power",
            pads=make_sot23_3(["VBUS_5V", "VSYS", "VBAT"]),
        ),
        CompDef(
            "D1", "SS14", "Diode_SMD:D_SOD-123", "C2480",
            52.5, 26.5, 0.0, 2.8, 1.8, 1.2,
            description="Schottky power-path diode from USB VBUS to VSYS", zone="power",
            pads=make_2pad("VBUS_5V", "VSYS", pitch=2.8, w=0.9, h=1.2),
        ),
        CompDef(
            "R_GS", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803",
            48.0, 22.5, 0.0, 1.6, 0.8, 0.5,
            description="Power-path MOSFET gate pulldown when USB unplugged", zone="power",
            pads=make_2pad("VBUS_5V", "DGND"),
        ),
        CompDef(
            "U2", "ME6211C33M5G", "Package_TO_SOT_SMD:SOT-23-5", "C82942",
            47.5, 29.0, 0.0, 2.9, 2.8, 1.1,
            description="Digital 3.3V 500mA LDO for ESP32-C3, OLED & Touch ICs", zone="power",
            pads=make_sot23_5(["VSYS", "DGND", "VSYS", "NC_U2", "DVDD_3V3"]),
        ),
        CompDef(
            "C_DLDO1", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702",
            44.0, 32.0, 0.0, 1.6, 0.8, 0.9,
            description="Digital LDO input cap", zone="power",
            pads=make_2pad("VSYS", "DGND"),
        ),
        CompDef(
            "C_DLDO2", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702",
            48.0, 33.0, 0.0, 1.6, 0.8, 0.9,
            description="Digital LDO output bulk cap", zone="power",
            pads=make_2pad("DVDD_3V3", "DGND"),
        ),
        CompDef(
            "R_STDBY", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804",
            59.0, 16.5, 0.0, 1.6, 0.8, 0.5,
            description="TP4056 STDBY# pull-up to VBUS", zone="power",
            pads=make_2pad("VBUS_5V", "STDBY_N"),
        ),
    ]

    # Build clean Manhattan tracks connecting every multi-pad net (power nets wide 0.5mm, signal 0.25mm)
    net_pads: dict[str, list[tuple[float, float]]] = {}
    for c in comps:
        rad = math.radians(c.rot)
        cr, sr = math.cos(rad), math.sin(rad)
        for p in c.pads:
            if p.net.startswith("NC_"):
                continue
            gx = c.x + p.dx * cr - p.dy * sr
            gy = c.y + p.dx * sr + p.dy * cr
            net_pads.setdefault(p.net, []).append((round(gx, 3), round(gy, 3)))

    power_nets = {"VBUS_5V", "VBAT", "VSYS", "DVDD_3V3", "AVDD_3V3", "LC_EP", "DGND", "AGND"}
    tracks: list[tuple[str, float, float, float, float, float, str]] = []
    # Minimum spanning tree Manhattan routing per net
    for net, pts in sorted(net_pads.items()):
        if len(pts) < 2:
            continue
        width = 0.50 if net in power_nets else 0.25
        layer = "B.Cu" if net in {"DGND", "AGND", "VSYS", "DVDD_3V3"} else "F.Cu"
        # Prim's MST
        visited = {0}
        while len(visited) < len(pts):
            best = None
            for i in visited:
                for j in range(len(pts)):
                    if j in visited:
                        continue
                    d = abs(pts[i][0] - pts[j][0]) + abs(pts[i][1] - pts[j][1])
                    if best is None or d < best[0]:
                        best = (d, i, j)
            _, i, j = best
            visited.add(j)
            x1, y1 = pts[i]
            x2, y2 = pts[j]
            if abs(x1 - x2) > 1e-4 and abs(y1 - y2) > 1e-4:
                tracks.append((net, x1, y1, x2, y1, width, layer))
                tracks.append((net, x2, y1, x2, y2, width, layer))
            elif abs(x1 - x2) > 1e-4 or abs(y1 - y2) > 1e-4:
                tracks.append((net, x1, y1, x2, y2, width, layer))

    return mech, comps, tracks


def write_kicad_pro() -> None:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                    "copper_text_size_h": 1.0,
                    "copper_text_size_v": 1.0,
                    "silk_line_width": 0.12,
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
                "track_widths": [0.0, 0.2, 0.25, 0.5, 0.8],
            },
            "layer_presets": [],
        },
        "meta": {"filename": "brewflow_main.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "clearance": 0.15,
                    "name": "Default",
                    "track_width": 0.25,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "clearance": 0.2,
                    "name": "Power",
                    "track_width": 0.5,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
                {
                    "clearance": 0.2,
                    "name": "Analog",
                    "track_width": 0.25,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
            ]
        },
        "schematic": {
            "legacy_lib_dir": "",
            "meta": {"version": 1},
        },
    }
    (KICAD_DIR / "brewflow_main.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(comps: list[CompDef]) -> None:
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "brewflow_gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{det_uuid("sch-root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "BrewFlow Mainboard Rev 1.0 - ESP32-C3 + HX711 80Hz + OLED + Dual Touch + LiPo")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Contributors (MIT License)")',
        '    (comment 1 "Aligned to Phase 1 MECHANICAL_INTERFACE.json: 70.0 x 45.0 x 1.6 mm")',
        '    (comment 2 "Analog isolation: Dedicated RT9013-33GB LDO + S8550 + AGND star tie NT1")',
        '  )',
        '  (lib_symbols',
        '    (symbol "BrewFlow:GenericPart"',
        '      (in_bom yes) (on_board yes)',
        '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "Part" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "GenericPart_0_1"',
        '        (rectangle (start -5.08 5.08) (end 5.08 -5.08) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        '    )',
        '  )',
    ]

    # Place schematic symbols cleanly in a 5-column functional grid with global labels on every connected pin
    cols = 6
    for idx, c in enumerate(comps):
        col = idx % cols
        row = idx // cols
        sx = 35.56 + col * 58.42
        sy = 30.48 + row * 38.10
        suuid = det_uuid(f"sch-sym-{c.ref}")
        lines.extend([
            f'  (symbol (lib_id "BrewFlow:GenericPart") (at {sx:.2f} {sy:.2f} 0) (unit 1)',
            '    (in_bom yes) (on_board yes) (dnp no)',
            f'    (uuid "{suuid}")',
            f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy - 6.35:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {sx:.2f} {sy + 6.35:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy + 8.89:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy + 10.16:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
            f'    (property "Description" "{c.description}" (at {sx:.2f} {sy + 11.43:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
        ])
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"sch-pin-{c.ref}-{p.num}")}"))')
        lines.append('  )')
        # Add net labels for each unique net on this component
        seen_nets = sorted({p.net for p in c.pads if not p.net.startswith("NC_")})
        for ni, net in enumerate(seen_nets[:8]):
            lx = sx + 7.62
            ly = sy - 5.08 + ni * 2.54
            lines.append(
                f'  (global_label "{net}" (shape bidirectional) (at {lx:.2f} {ly:.2f} 0) '
                f'(effects (font (size 1.0 1.0)) (justify left)) (uuid "{det_uuid(f"glbl-{c.ref}-{net}")}"))'
            )

    lines.extend([
        '  (sheet_instances',
        '    (path "/" (page "1"))',
        '  )',
        ')',
    ])
    (KICAD_DIR / "brewflow_main.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(mech: dict, comps: list[CompDef], tracks: list[tuple[str, float, float, float, float, float, str]]) -> None:
    bw, bh, bt = mech["pcb"]["size_mm"]
    holes = mech["pcb"]["holes_from_lower_left"]
    hole_d = mech["pcb"]["clearance_hole_d"]

    all_nets = sorted({p.net for c in comps for p in c.pads if not p.net.startswith("NC_")})
    net_id_map = {n: i + 1 for i, n in enumerate(all_nets)}

    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "brewflow_gen")',
        '  (generator_version "8.0")',
        f'  (general (thickness {bt:.2f}) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "BrewFlow Mainboard Rev 1.0 (70x45mm)")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Contributors (MIT)")',
        '  )',
        '  (layers',
        '    (0 "F.Cu" signal)',
        '    (31 "B.Cu" signal)',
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
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (outputformat 1) (usegerberprotelextensions yes))',
        '  )',
        '  (net 0 "")',
    ]
    for net, nid in net_id_map.items():
        lines.append(f'  (net {nid} "{net}")')

    # Board outline (Edge.Cuts): exact 70.0 x 45.0 mm rectangle
    lines.extend([
        f'  (gr_rect (start 0.000 0.000) (end {bw:.3f} {bh:.3f}) (stroke (width 0.1) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "{det_uuid("edge-cuts")}"))',
        f'  (gr_text "BrewFlow Rev1.0 MIT 70x45mm" (at 35.0 21.0 0) (layer "F.SilkS") (uuid "{det_uuid("silk-title")}") (effects (font (size 1.2 1.2) (thickness 0.2))))',
        f'  (gr_text "AGND ZONE (80Hz HX711)" (at 18.0 18.8 0) (layer "F.SilkS") (uuid "{det_uuid("silk-agnd")}") (effects (font (size 0.9 0.9) (thickness 0.15))))',
        f'  (gr_text "RF ANT KEEPOUT" (at 28.0 3.2 0) (layer "F.SilkS") (uuid "{det_uuid("silk-rf")}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
    ])

    # 4 Mounting Holes (exact alignment with MECHANICAL_INTERFACE.json holes_from_lower_left)
    for idx, (lx, ly) in enumerate(holes, start=1):
        kx = round(lx, 3)
        ky = round(bh - ly, 3)
        lines.extend([
            f'  (footprint "MountingHole:MountingHole_2.3mm_M2" (layer "F.Cu") (uuid "{det_uuid(f"mh-{idx}")}")',
            f'    (at {kx:.3f} {ky:.3f})',
            f'    (property "Reference" "H{idx}" (at 0 -3.6 0) (layer "F.SilkS") (uuid "{det_uuid(f"mh-ref-{idx}")}") (effects (font (size 1.0 1.0) (thickness 0.15))))',
            f'    (property "Value" "M2_Clearance_2.3mm" (at 0 3.6 0) (layer "F.Fab") (uuid "{det_uuid(f"mh-val-{idx}")}") (effects (font (size 1.0 1.0) (thickness 0.15))))',
            f'    (fp_circle (center 0 0) (end 3.0 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid(f"mh-boss-{idx}")}"))',
            f'    (pad "" np_thru_hole circle (at 0 0) (size {hole_d:.2f} {hole_d:.2f}) (drill {hole_d:.2f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid(f"mh-pad-{idx}")}"))',
            '  )',
        ])

    # RF Antenna Copper Keepout Rule Area (15 x 6.5 mm along rear edge y=0..6.5)
    lines.extend([
        f'  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (uuid "{det_uuid("rf-keepout")}")',
        '    (name "RF_ANTENNA_KEEPOUT")',
        '    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))',
        '    (polygon (pts (xy 20.5 0.0) (xy 35.5 0.0) (xy 35.5 6.5) (xy 20.5 6.5)))',
        '  )',
    ])

    # Isolated AGND Copper Zone (Left-Center Analog Island)
    agnd_id = net_id_map["AGND"]
    lines.extend([
        f'  (zone (net {agnd_id}) (net_name "AGND") (layers "B.Cu") (uuid "{det_uuid("zone-agnd")}")',
        '    (name "AGND_ISLAND")',
        '    (connect_pads (clearance 0.2))',
        '    (min_thickness 0.2)',
        '    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))',
        '    (polygon (pts (xy 2.0 10.0) (xy 29.0 10.0) (xy 29.0 34.5) (xy 2.0 34.5)))',
        '  )',
    ])

    # Digital DGND Copper Pour (Remainder of B.Cu, respecting RF keepout & AGND moat >= 0.8mm)
    dgnd_id = net_id_map["DGND"]
    lines.extend([
        f'  (zone (net {dgnd_id}) (net_name "DGND") (layers "B.Cu") (uuid "{det_uuid("zone-dgnd")}")',
        '    (name "DGND_PLANE")',
        '    (connect_pads (clearance 0.2))',
        '    (min_thickness 0.2)',
        '    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))',
        '    (polygon (pts (xy 30.0 7.0) (xy 69.5 7.0) (xy 69.5 44.5) (xy 2.0 44.5) (xy 2.0 35.5) (xy 30.0 35.5)))',
        '  )',
    ])

    # Component Footprints
    for c in comps:
        lines.extend([
            f'  (footprint "{c.footprint}" (layer "{c.layer}") (uuid "{det_uuid(f"fp-{c.ref}")}")',
            f'    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})',
            f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h / 2 - 0.9:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid(f"fp-ref-{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (property "Value" "{c.value}" (at 0 {c.body_h / 2 + 0.9:.2f} 0) (layer "F.Fab") (uuid "{det_uuid(f"fp-val-{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{det_uuid(f"fp-lcsc-{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (fp_rect (start {-c.body_w / 2:.3f} {-c.body_h / 2:.3f}) (end {c.body_w / 2:.3f} {c.body_h / 2:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid(f"fp-cy-{c.ref}")}"))',
        ])
        for p in c.pads:
            nid = net_id_map.get(p.net, 0)
            net_expr = f'(net {nid} "{p.net}")' if nid else '(net 0 "")'
            lines.append(
                f'    (pad "{p.num}" {p.pad_type} {p.shape} (at {p.dx:.3f} {p.dy:.3f}) '
                f'(size {p.w:.3f} {p.h:.3f}) (layers "F.Cu" "F.Paste" "F.Mask") {net_expr} '
                f'(roundrect_rratio 0.25) (uuid "{det_uuid(f"fp-pad-{c.ref}-{p.num}")}"))'
            )
        lines.append('  )')

    # Routed Copper Tracks
    for idx, (net, x1, y1, x2, y2, width, layer) in enumerate(tracks):
        nid = net_id_map[net]
        lines.append(
            f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(width {width:.2f}) (layer "{layer}") (net {nid}) (uuid "{det_uuid(f"seg-{idx}")}"))'
        )

    lines.append(')')
    (KICAD_DIR / "brewflow_main.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(val: float) -> str:
    return f"{round(val * 1000000):07d}"


def write_gerbers_and_drill(mech: dict, comps: list[CompDef], tracks: list[tuple[str, float, float, float, float, float, str]]) -> None:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    bw, bh, _ = mech["pcb"]["size_mm"]
    holes = mech["pcb"]["holes_from_lower_left"]
    hole_d = mech["pcb"]["clearance_hole_d"]

    def gerber_header(func: str) -> list[str]:
        return [
            "%TF.GenerationSoftware,BrewFlow,generate_kicad.py,1.0*%",
            f"%TF.FileFunction,{func}*%",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # Edge.Cuts (.gm1) — note Gerber Y is bottom-up (same as local_y = bh - kicad_y)
    gm1 = gerber_header("Profile,NP") + [
        "%ADD10C,0.100000*%",
        "D10*",
        f"X{mm_to_gerber(0.0)}Y{mm_to_gerber(0.0)}D02*",
        f"X{mm_to_gerber(bw)}Y{mm_to_gerber(0.0)}D01*",
        f"X{mm_to_gerber(bw)}Y{mm_to_gerber(bh)}D01*",
        f"X{mm_to_gerber(0.0)}Y{mm_to_gerber(bh)}D01*",
        f"X{mm_to_gerber(0.0)}Y{mm_to_gerber(0.0)}D01*",
        "M02*",
    ]
    (GERBER_DIR / "brewflow_main-Edge_Cuts.gm1").write_text("\n".join(gm1) + "\n", encoding="utf-8")

    # Top Copper (.gtl) & Solder Mask (.gts) & Silkscreen (.gto)
    gtl = gerber_header("Copper,L1,Top")
    gts = gerber_header("Soldermask,Top")
    gto = gerber_header("Legend,Top")
    gbl = gerber_header("Copper,L2,Bot")
    gbs = gerber_header("Soldermask,Bot")
    gbo = gerber_header("Legend,Bot")

    apertures: dict[tuple[str, float, float], int] = {}
    next_d = 10

    def get_ap(kind: str, a: float, b: float = 0.0) -> int:
        nonlocal next_d
        key = (kind, round(a, 3), round(b, 3))
        if key not in apertures:
            apertures[key] = next_d
            next_d += 1
        return apertures[key]

    # Collect pad flashes and track draws
    pad_ops: list[tuple[int, float, float]] = []
    for c in comps:
        rad = math.radians(c.rot)
        cr, sr = math.cos(rad), math.sin(rad)
        for p in c.pads:
            gx = c.x + p.dx * cr - p.dy * sr
            gy = bh - (c.y + p.dx * sr + p.dy * cr)
            pw, ph = (p.h, p.w) if abs(c.rot % 180 - 90) < 1 else (p.w, p.h)
            dcode = get_ap("R", pw, ph)
            pad_ops.append((dcode, gx, gy))

    f_tracks = [t for t in tracks if t[6] == "F.Cu"]
    b_tracks = [t for t in tracks if t[6] == "B.Cu"]
    for t in f_tracks + b_tracks:
        get_ap("C", t[5])
    silk_d = get_ap("C", 0.12)

    for (kind, a, b), dcode in apertures.items():
        if kind == "R":
            ap_line = f"%ADD{dcode}R,{a:.6f}X{b:.6f}*%"
        else:
            ap_line = f"%ADD{dcode}C,{a:.6f}*%"
        gtl.append(ap_line)
        gts.append(ap_line)
        gbl.append(ap_line)
        gto.append(ap_line)

    for dcode, gx, gy in pad_ops:
        gtl.append(f"D{dcode}*")
        gtl.append(f"X{mm_to_gerber(gx)}Y{mm_to_gerber(gy)}D03*")
        gts.append(f"D{dcode}*")
        gts.append(f"X{mm_to_gerber(gx)}Y{mm_to_gerber(gy)}D03*")

    for _, x1, y1, x2, y2, w, _ in f_tracks:
        dcode = get_ap("C", w)
        gtl.append(f"D{dcode}*")
        gtl.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(bh - y1)}D02*")
        gtl.append(f"X{mm_to_gerber(x2)}Y{mm_to_gerber(bh - y2)}D01*")

    for _, x1, y1, x2, y2, w, _ in b_tracks:
        dcode = get_ap("C", w)
        gbl.append(f"D{dcode}*")
        gbl.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(bh - y1)}D02*")
        gbl.append(f"X{mm_to_gerber(x2)}Y{mm_to_gerber(bh - y2)}D01*")

    # Component courtyard silkscreen outlines
    gto.append(f"D{silk_d}*")
    for c in comps:
        x0, x1 = c.x - c.body_w / 2, c.x + c.body_w / 2
        y0, y1 = bh - (c.y + c.body_h / 2), bh - (c.y - c.body_h / 2)
        gto.extend([
            f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y0)}D02*",
            f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y0)}D01*",
            f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D01*",
            f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y1)}D01*",
            f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y0)}D01*",
        ])

    for name, buf in [
        ("brewflow_main-F_Cu.gtl", gtl),
        ("brewflow_main-B_Cu.gbl", gbl),
        ("brewflow_main-F_Mask.gts", gts),
        ("brewflow_main-B_Mask.gbs", gbs),
        ("brewflow_main-F_Silkscreen.gto", gto),
        ("brewflow_main-B_Silkscreen.gbo", gbo),
    ]:
        buf.append("M02*")
        (GERBER_DIR / name).write_text("\n".join(buf) + "\n", encoding="utf-8")

    # Excellon NPTH Drill file (.drl) for 4x Ø2.3mm mounting holes
    drl = [
        "M48",
        "; BrewFlow Mainboard Rev 1.0 - NPTH Mounting Holes",
        "FMAT,2",
        "METRIC,TZ",
        f"T1C{hole_d:.3f}",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for lx, ly in holes:
        drl.append(f"X{lx:.3f}Y{ly:.3f}")
    drl.extend(["T0", "M30"])
    (GERBER_DIR / "brewflow_main-NPTH.drl").write_text("\n".join(drl) + "\n", encoding="utf-8")

    # Bundle Gerber ZIP ready for fab inspection / upload
    zip_path = PROD_DIR / "brewflow_main_gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(GERBER_DIR.iterdir()):
            if p.is_file():
                zf.write(p, arcname=p.name)


def write_jlcpcb_bom_cpl(mech: dict, comps: list[CompDef]) -> None:
    PROD_DIR.mkdir(parents=True, exist_ok=True)
    _, bh, _ = mech["pcb"]["size_mm"]

    # JLCPCB BOM (grouped by value + footprint + LCSC)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if c.lcsc == "C000000":  # Solder jumper has no SMT part
            continue
        key = (c.value, c.footprint.split(":")[-1], c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    with (PROD_DIR / "jlcpcb_bom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #（optional）"])
        for (val, fp, lcsc), refs in sorted(grouped.items()):
            w.writerow([val, ",".join(sorted(refs)), fp, lcsc])

    # JLCPCB CPL (Mid X, Mid Y in bottom-left Gerber coordinates)
    with (PROD_DIR / "jlcpcb_cpl.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if c.lcsc == "C000000":
                continue
            mid_y = round(bh - c.y, 3)
            layer_str = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{mid_y:.3f}mm", layer_str, f"{int(c.rot)}"])


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    mech, comps, tracks = build_design()
    write_kicad_pro()
    write_kicad_sch(comps)
    write_kicad_pcb(mech, comps, tracks)
    write_gerbers_and_drill(mech, comps, tracks)
    write_jlcpcb_bom_cpl(mech, comps)
    print(f"Generated KiCad 8/9 project + {len(comps)} components + {len(tracks)} track segments + Gerbers + JLCPCB BOM/CPL.")


if __name__ == "__main__":
    main()
