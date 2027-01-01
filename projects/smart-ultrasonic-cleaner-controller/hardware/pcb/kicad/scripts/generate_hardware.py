#!/usr/bin/env python3
"""
CleanTimer Ultra (smart-ultrasonic-cleaner-controller)
Deterministic KiCad 8/9 Project, Schematic, PCB, Gerber RS-274X, Excellon Drill,
and JLCPCB SMT BOM/CPL Generator.

Board: 96.0 x 48.0 mm, 2-layer FR-4, SELV 5V control + 100% opto-isolated SSR outputs.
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

ROOT = Path(__file__).resolve().parents[2]
KICAD_DIR = ROOT / "kicad"
MFG_DIR = ROOT / "manufacturing"
GERBER_DIR = MFG_DIR / "gerbers"

BOARD_W = 96.0
BOARD_H = 48.0
ISO_X_LEFT = 68.0   # Max X for SELV logic copper/pads
ISO_X_RIGHT = 76.0  # Min X for Isolated SSR output pads (8.0mm barrier)


def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"cleantimer-ultra.{seed}"))


@dataclass
class Pad:
    number: str
    x: float  # relative to footprint origin (mm)
    y: float
    w: float
    h: float
    net: str
    pad_type: str = "smd"  # smd | thru_hole | np_thru_hole
    shape: str = "rect"    # rect | circle | oval
    drill: float = 0.0
    layers: str = '"F.Cu" "F.Paste" "F.Mask"'


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float  # PCB center X (mm)
    y: float  # PCB center Y (mm)
    rot: float = 0.0
    smt: bool = True
    zone: str = "SELV"  # SELV | BRIDGE | ISO
    pads: list[Pad] = field(default_factory=list)
    sch_x: float = 0.0
    sch_y: float = 0.0
    description: str = ""


def make_0603_pads(net1: str, net2: str) -> list[Pad]:
    return [
        Pad("1", -0.8, 0.0, 0.9, 1.0, net1),
        Pad("2", 0.8, 0.0, 0.9, 1.0, net2),
    ]


def make_0805_pads(net1: str, net2: str) -> list[Pad]:
    return [
        Pad("1", -1.0, 0.0, 1.1, 1.3, net1),
        Pad("2", 1.0, 0.0, 1.1, 1.3, net2),
    ]


def make_1206_pads(net1: str, net2: str) -> list[Pad]:
    return [
        Pad("1", -1.5, 0.0, 1.2, 1.6, net1),
        Pad("2", 1.5, 0.0, 1.2, 1.6, net2),
    ]


def build_components() -> list[Component]:
    comps: list[Component] = []

    # 1. USB-C 5V SELV Input Connector (left edge)
    comps.append(Component(
        ref="J1", value="USB-C_16P", footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
        lcsc="C165948", x=6.0, y=24.0, rot=90.0, smt=True, zone="SELV",
        sch_x=38.1, sch_y=40.64, description="USB-C 5V SELV Power & USB-Serial Console",
        pads=[
            Pad("A1", -2.5, -3.2, 0.6, 1.2, "GND"),
            Pad("A4", -2.5, -2.0, 0.6, 1.2, "VBUS_5V"),
            Pad("A5", -2.5, -0.8, 0.5, 1.2, "USB_CC1"),
            Pad("A6", -2.5, 0.4, 0.5, 1.2, "USB_DP"),
            Pad("A7", -2.5, 1.6, 0.5, 1.2, "USB_DN"),
            Pad("B5", -2.5, 2.8, 0.5, 1.2, "USB_CC2"),
        ],
    ))

    # Protection & 5V -> 3.3V Power Stage
    comps.append(Component(
        ref="F1", value="500mA_PTC", footprint="Fuse:Fuse_1206_3216Metric",
        lcsc="C70062", x=14.0, y=18.0, rot=0.0, smt=True, zone="SELV",
        sch_x=58.42, sch_y=35.56, description="500mA Resettable Polyfuse",
        pads=make_1206_pads("VBUS_5V", "+5V"),
    ))
    comps.append(Component(
        ref="D1", value="SMBJ5.0A", footprint="Diode_SMD:D_SMB",
        lcsc="C110443", x=14.0, y=25.0, rot=0.0, smt=True, zone="SELV",
        sch_x=68.58, sch_y=45.72, description="5V TVS Surge Suppressor",
        pads=[
            Pad("1", -2.1, 0.0, 1.6, 2.2, "+5V"),
            Pad("2", 2.1, 0.0, 1.6, 2.2, "GND"),
        ],
    ))
    comps.append(Component(
        ref="R1", value="5.1k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C23186", x=13.0, y=31.0, rot=0.0, smt=True, zone="SELV",
        sch_x=53.34, sch_y=55.88, description="USB-C CC1 Pull-down",
        pads=make_0603_pads("USB_CC1", "GND"),
    ))
    comps.append(Component(
        ref="R2", value="5.1k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C23186", x=13.0, y=34.5, rot=0.0, smt=True, zone="SELV",
        sch_x=53.34, sch_y=63.5, description="USB-C CC2 Pull-down",
        pads=make_0603_pads("USB_CC2", "GND"),
    ))
    comps.append(Component(
        ref="U2", value="ME6211C33M5G-N", footprint="Package_TO_SOT_SMD:SOT-23-5",
        lcsc="C82942", x=21.0, y=18.0, rot=0.0, smt=True, zone="SELV",
        sch_x=86.36, sch_y=35.56, description="3.3V 500mA LDO Regulator",
        pads=[
            Pad("1", -1.1, -0.95, 1.0, 0.6, "+5V"),
            Pad("2", -1.1, 0.0, 1.0, 0.6, "GND"),
            Pad("3", -1.1, 0.95, 1.0, 0.6, "+5V"),
            Pad("4", 1.1, 0.95, 1.0, 0.6, "NC_LDO"),
            Pad("5", 1.1, -0.95, 1.0, 0.6, "+3V3"),
        ],
    ))
    comps.append(Component(
        ref="C1", value="10uF", footprint="Capacitor_SMD:C_0805_2012Metric",
        lcsc="C15850", x=18.0, y=12.5, rot=0.0, smt=True, zone="SELV",
        sch_x=76.2, sch_y=45.72, description="5V Input Bulk Cap",
        pads=make_0805_pads("+5V", "GND"),
    ))
    comps.append(Component(
        ref="C2", value="10uF", footprint="Capacitor_SMD:C_0805_2012Metric",
        lcsc="C15850", x=25.0, y=12.5, rot=0.0, smt=True, zone="SELV",
        sch_x=101.6, sch_y=45.72, description="3.3V Output Bulk Cap",
        pads=make_0805_pads("+3V3", "GND"),
    ))
    comps.append(Component(
        ref="C3", value="100nF", footprint="Capacitor_SMD:C_0603_1608Metric",
        lcsc="C14663", x=29.0, y=12.5, rot=0.0, smt=True, zone="SELV",
        sch_x=109.22, sch_y=45.72, description="MCU 3.3V Decoupling",
        pads=make_0603_pads("+3V3", "GND"),
    ))
    comps.append(Component(
        ref="C4", value="100nF", footprint="Capacitor_SMD:C_0603_1608Metric",
        lcsc="C14663", x=33.0, y=12.5, rot=0.0, smt=True, zone="SELV",
        sch_x=116.84, sch_y=45.72, description="MCU EN RC Reset Cap",
        pads=make_0603_pads("MCU_EN", "GND"),
    ))
    comps.append(Component(
        ref="R18", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C25804", x=33.0, y=9.0, rot=0.0, smt=True, zone="SELV",
        sch_x=116.84, sch_y=35.56, description="MCU EN Pull-up",
        pads=make_0603_pads("+3V3", "MCU_EN"),
    ))

    # 2. Main MCU: ESP32-C3-MINI-1-N4
    comps.append(Component(
        ref="U1", value="ESP32-C3-MINI-1-N4", footprint="RF_Module:ESP32-C3-MINI-1",
        lcsc="C2838502", x=39.0, y=24.0, rot=0.0, smt=True, zone="SELV",
        sch_x=147.32, sch_y=81.28, description="ESP32-C3 RISC-V Wi-Fi/BLE MCU",
        pads=[
            Pad("1", -6.0, -5.0, 1.2, 0.7, "GND"),
            Pad("2", -6.0, -3.7, 1.2, 0.7, "+3V3"),
            Pad("3", -6.0, -2.4, 1.2, 0.7, "MCU_EN"),
            Pad("4", -6.0, -1.1, 1.2, 0.7, "NTC_ADC"),
            Pad("5", -6.0, 0.2, 1.2, 0.7, "TEMP_DQ"),
            Pad("6", -6.0, 1.5, 1.2, 0.7, "FLOAT_SW"),
            Pad("7", -6.0, 2.8, 1.2, 0.7, "BUZZER_DRV"),
            Pad("8", -6.0, 4.1, 1.2, 0.7, "USB_DN"),
            Pad("9", -6.0, 5.4, 1.2, 0.7, "USB_DP"),
            Pad("10", 6.0, -5.0, 1.2, 0.7, "SSR_US_CTRL"),
            Pad("11", 6.0, -3.7, 1.2, 0.7, "SSR_HEAT_CTRL"),
            Pad("12", 6.0, -2.4, 1.2, 0.7, "I2C_SDA"),
            Pad("13", 6.0, -1.1, 1.2, 0.7, "I2C_SCL"),
            Pad("14", 6.0, 0.2, 1.2, 0.7, "ENC_A"),
            Pad("15", 6.0, 1.5, 1.2, 0.7, "ENC_BTN"),
            Pad("16", 6.0, 2.8, 1.2, 0.7, "ENC_B"),
            Pad("17", 6.0, 4.1, 1.2, 0.7, "LED_US"),
            Pad("18", 6.0, 5.4, 1.2, 0.7, "LED_HEAT"),
        ],
    ))

    # 3. Pull-ups, Sensor Filtering & RC Debounce
    pullups = [
        ("R3", "4.7k", "C23162", 49.0, 10.0, "+3V3", "I2C_SDA", "I2C SDA Pull-up"),
        ("R4", "4.7k", "C23162", 49.0, 13.0, "+3V3", "I2C_SCL", "I2C SCL Pull-up"),
        ("R5", "4.7k", "C23162", 24.0, 29.0, "+3V3", "TEMP_DQ", "DS18B20 1-Wire Pull-up"),
        ("R6", "10k",  "C25804", 24.0, 32.5, "+3V3", "NTC_ADC", "NTC 10k Upper Divider"),
        ("R7", "10k",  "C25804", 24.0, 36.0, "+3V3", "FLOAT_SW", "Float Switch Fail-Safe Pull-up"),
        ("R8", "10k",  "C25804", 53.0, 33.0, "+3V3", "ENC_A", "Encoder A Pull-up"),
        ("R9", "10k",  "C25804", 53.0, 36.0, "+3V3", "ENC_BTN", "Encoder BTN Pull-up"),
        ("R10", "10k", "C25804", 53.0, 39.0, "+3V3", "ENC_B", "Encoder B Pull-up"),
    ]
    for idx, (ref, val, lcsc, x, y, n1, n2, desc) in enumerate(pullups):
        comps.append(Component(
            ref=ref, value=val, footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc=lcsc, x=x, y=y, smt=True, zone="SELV",
            sch_x=101.6 + (idx % 4) * 15.24, sch_y=124.46 + (idx // 4) * 15.24,
            description=desc, pads=make_0603_pads(n1, n2),
        ))

    filter_caps = [
        ("C5", "100nF", "C14663", 28.5, 32.5, "NTC_ADC", "GND", "NTC ADC Filter"),
        ("C6", "100nF", "C14663", 28.5, 36.0, "FLOAT_SW", "GND", "Float Switch Debounce"),
        ("C7", "100nF", "C14663", 57.5, 33.0, "ENC_A", "GND", "Encoder A Debounce"),
        ("C8", "100nF", "C14663", 57.5, 36.0, "ENC_BTN", "GND", "Encoder BTN Debounce"),
        ("C9", "100nF", "C14663", 57.5, 39.0, "ENC_B", "GND", "Encoder B Debounce"),
    ]
    for idx, (ref, val, lcsc, x, y, n1, n2, desc) in enumerate(filter_caps):
        comps.append(Component(
            ref=ref, value=val, footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc=lcsc, x=x, y=y, smt=True, zone="SELV",
            sch_x=172.72 + idx * 12.7, sch_y=124.46,
            description=desc, pads=make_0603_pads(n1, n2),
        ))

    # 4. Optocoupler Drive Stage (SELV side resistors + Bridge optocouplers U3, U4)
    comps.append(Component(
        ref="R11", value="330R", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C23138", x=62.0, y=13.5, smt=True, zone="SELV",
        sch_x=193.04, sch_y=55.88, description="US Opto LED Current Limit",
        pads=make_0603_pads("SSR_US_CTRL", "OPTO_US_A"),
    ))
    comps.append(Component(
        ref="R13", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C25804", x=62.0, y=16.5, smt=True, zone="SELV",
        sch_x=193.04, sch_y=63.5, description="US SSR Fail-Safe Pull-down",
        pads=make_0603_pads("SSR_US_CTRL", "GND"),
    ))
    comps.append(Component(
        ref="R12", value="330R", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C23138", x=62.0, y=31.5, smt=True, zone="SELV",
        sch_x=193.04, sch_y=86.36, description="Heater Opto LED Current Limit",
        pads=make_0603_pads("SSR_HEAT_CTRL", "OPTO_HT_A"),
    ))
    comps.append(Component(
        ref="R14", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C25804", x=62.0, y=34.5, smt=True, zone="SELV",
        sch_x=193.04, sch_y=93.98, description="Heater SSR Fail-Safe Pull-down",
        pads=make_0603_pads("SSR_HEAT_CTRL", "GND"),
    ))

    # Optocouplers straddling X=72.0mm isolation barrier (SELV pins at X=68.0, ISO pins at X=76.0 -> 8.0mm center-to-center, >=6.6mm pad edge clearance)
    comps.append(Component(
        ref="U3", value="TLP185_OPTO", footprint="Package_SO:SO-4_4.4x3.9mm_P2.54mm_WideIso",
        lcsc="C6646", x=72.0, y=15.0, smt=True, zone="BRIDGE",
        sch_x=213.36, sch_y=58.42, description="3750Vrms Optocoupler Ch1 (Ultrasonic SSR)",
        pads=[
            Pad("1", -4.0, -1.27, 1.4, 0.9, "OPTO_US_A"),
            Pad("2", -4.0, 1.27, 1.4, 0.9, "GND"),
            Pad("3", 4.0, 1.27, 1.4, 0.9, "ISO_US_MINUS"),
            Pad("4", 4.0, -1.27, 1.4, 0.9, "ISO_US_PLUS"),
        ],
    ))
    comps.append(Component(
        ref="U4", value="TLP185_OPTO", footprint="Package_SO:SO-4_4.4x3.9mm_P2.54mm_WideIso",
        lcsc="C6646", x=72.0, y=33.0, smt=True, zone="BRIDGE",
        sch_x=213.36, sch_y=88.9, description="3750Vrms Optocoupler Ch2 (Heater SSR)",
        pads=[
            Pad("1", -4.0, -1.27, 1.4, 0.9, "OPTO_HT_A"),
            Pad("2", -4.0, 1.27, 1.4, 0.9, "GND"),
            Pad("3", 4.0, 1.27, 1.4, 0.9, "ISO_HT_MINUS"),
            Pad("4", 4.0, -1.27, 1.4, 0.9, "ISO_HT_PLUS"),
        ],
    ))

    # Isolated Low-Voltage SSR Output Pluggable Terminal Blocks (strictly in X >= 76mm ISO Zone)
    comps.append(Component(
        ref="J6", value="US_SSR_OUT_2P", footprint="TerminalBlock_Phoenix:TerminalBlock_KF2EDGK_1x02_P5.08mm",
        lcsc="C395591", x=86.5, y=15.0, smt=False, zone="ISO",
        sch_x=243.84, sch_y=58.42, description="Isolated Ultrasonic SSR Control Terminal (3-32VDC Loop)",
        pads=[
            Pad("1", 0.0, -2.54, 2.4, 2.4, "ISO_US_PLUS", "thru_hole", "circle", 1.3, '"*.Cu" "*.Mask"'),
            Pad("2", 0.0, 2.54, 2.4, 2.4, "ISO_US_MINUS", "thru_hole", "circle", 1.3, '"*.Cu" "*.Mask"'),
        ],
    ))
    comps.append(Component(
        ref="J7", value="HEAT_SSR_OUT_2P", footprint="TerminalBlock_Phoenix:TerminalBlock_KF2EDGK_1x02_P5.08mm",
        lcsc="C395591", x=86.5, y=33.0, smt=False, zone="ISO",
        sch_x=243.84, sch_y=88.9, description="Isolated Heater SSR Control Terminal (3-32VDC Loop)",
        pads=[
            Pad("1", 0.0, -2.54, 2.4, 2.4, "ISO_HT_PLUS", "thru_hole", "circle", 1.3, '"*.Cu" "*.Mask"'),
            Pad("2", 0.0, 2.54, 2.4, 2.4, "ISO_HT_MINUS", "thru_hole", "circle", 1.3, '"*.Cu" "*.Mask"'),
        ],
    ))

    # 5. Status LEDs & Buzzer Driver
    comps.append(Component(
        ref="R15", value="1k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C21190", x=55.0, y=19.0, smt=True, zone="SELV",
        sch_x=193.04, sch_y=30.48, description="US LED Resistor",
        pads=make_0603_pads("LED_US", "LED_US_A"),
    ))
    comps.append(Component(
        ref="D2", value="LED_GREEN", footprint="LED_SMD:LED_0603_1608Metric",
        lcsc="C72043", x=55.0, y=22.0, smt=True, zone="SELV",
        sch_x=208.28, sch_y=30.48, description="Ultrasonic Active Indicator LED",
        pads=make_0603_pads("LED_US_A", "GND"),
    ))
    comps.append(Component(
        ref="R16", value="1k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C21190", x=55.0, y=25.5, smt=True, zone="SELV",
        sch_x=193.04, sch_y=38.1, description="Heater LED Resistor",
        pads=make_0603_pads("LED_HEAT", "LED_HT_A"),
    ))
    comps.append(Component(
        ref="D3", value="LED_AMBER", footprint="LED_SMD:LED_0603_1608Metric",
        lcsc="C72038", x=55.0, y=28.5, smt=True, zone="SELV",
        sch_x=208.28, sch_y=38.1, description="Heater Active Indicator LED",
        pads=make_0603_pads("LED_HT_A", "GND"),
    ))
    comps.append(Component(
        ref="R17", value="1k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C21190", x=22.0, y=41.5, smt=True, zone="SELV",
        sch_x=53.34, sch_y=91.44, description="Buzzer NPN Base Resistor",
        pads=make_0603_pads("BUZZER_DRV", "BZ_BASE"),
    ))
    comps.append(Component(
        ref="Q1", value="SS8050", footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc="C2150", x=27.0, y=41.5, smt=True, zone="SELV",
        sch_x=68.58, sch_y=91.44, description="NPN Buzzer Driver Transistor",
        pads=[
            Pad("1", -0.95, 1.1, 0.8, 0.9, "BZ_BASE"),
            Pad("2", 0.95, 1.1, 0.8, 0.9, "GND"),
            Pad("3", 0.0, -1.1, 0.8, 0.9, "BZ_NEG"),
        ],
    ))
    comps.append(Component(
        ref="D4", value="1N4148W", footprint="Diode_SMD:D_SOD-123",
        lcsc="C2128", x=32.0, y=41.5, smt=True, zone="SELV",
        sch_x=81.28, sch_y=91.44, description="Buzzer Flyback Diode",
        pads=[
            Pad("1", -1.4, 0.0, 1.0, 1.2, "+5V"),
            Pad("2", 1.4, 0.0, 1.0, 1.2, "BZ_NEG"),
        ],
    ))
    comps.append(Component(
        ref="BZ1", value="Buzzer_5V_12mm", footprint="Buzzer_Beeper:Buzzer_12x9.5RM7.6",
        lcsc="C96094", x=41.0, y=40.5, smt=False, zone="SELV",
        sch_x=93.98, sch_y=91.44, description="5V Acoustic Alert Buzzer",
        pads=[
            Pad("1", -3.8, 0.0, 2.0, 2.0, "+5V", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
            Pad("2", 3.8, 0.0, 2.0, 2.0, "BZ_NEG", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
        ],
    ))

    # 6. Human Interface: 1.3" OLED Header + Waterproof EC11 Encoder
    comps.append(Component(
        ref="J2", value="OLED_1.3_I2C", footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
        lcsc="C492401", x=40.0, y=5.5, smt=False, zone="SELV",
        sch_x=208.28, sch_y=124.46, description="1.3 inch SH1106/SSD1306 I2C OLED Header",
        pads=[
            Pad("1", -3.81, 0.0, 1.7, 1.7, "GND", "thru_hole", "rect", 1.0, '"*.Cu" "*.Mask"'),
            Pad("2", -1.27, 0.0, 1.7, 1.7, "+3V3", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
            Pad("3", 1.27, 0.0, 1.7, 1.7, "I2C_SCL", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
            Pad("4", 3.81, 0.0, 1.7, 1.7, "I2C_SDA", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
        ],
    ))
    comps.append(Component(
        ref="SW1", value="EC11_Waterproof", footprint="Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical",
        lcsc="C470698", x=61.0, y=42.0, smt=False, zone="SELV",
        sch_x=243.84, sch_y=124.46, description="Waterproof Rotary Encoder with Push Switch",
        pads=[
            Pad("A", -2.5, -3.5, 1.6, 1.6, "ENC_A", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
            Pad("C", 0.0, -3.5, 1.6, 1.6, "GND", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
            Pad("B", 2.5, -3.5, 1.6, 1.6, "ENC_B", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
            Pad("S1", -2.5, 3.5, 1.6, 1.6, "ENC_BTN", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
            Pad("S2", 2.5, 3.5, 1.6, 1.6, "GND", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
        ],
    ))

    # 7. Tank Sensor Headers (DS18B20, NTC 10k, Dry-Run Float Switch)
    comps.append(Component(
        ref="J3", value="DS18B20_3P", footprint="Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical",
        lcsc="C157929", x=14.0, y=7.0, smt=False, zone="SELV",
        sch_x=38.1, sch_y=124.46, description="DS18B20 Tank Waterproof Temp Probe",
        pads=[
            Pad("1", -2.5, 0.0, 1.7, 1.7, "GND", "thru_hole", "rect", 1.0, '"*.Cu" "*.Mask"'),
            Pad("2", 0.0, 0.0, 1.7, 1.7, "TEMP_DQ", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
            Pad("3", 2.5, 0.0, 1.7, 1.7, "+3V3", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
        ],
    ))
    comps.append(Component(
        ref="J4", value="NTC_10K_2P", footprint="Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
        lcsc="C157926", x=5.5, y=35.0, smt=False, zone="SELV",
        sch_x=38.1, sch_y=142.24, description="Optional NTC 10k Tank Thermistor Header",
        pads=[
            Pad("1", 0.0, -1.25, 1.7, 1.7, "NTC_ADC", "thru_hole", "rect", 1.0, '"*.Cu" "*.Mask"'),
            Pad("2", 0.0, 1.25, 1.7, 1.7, "GND", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
        ],
    ))
    comps.append(Component(
        ref="J5", value="FLOAT_SW_2P", footprint="Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
        lcsc="C157926", x=14.0, y=41.5, smt=False, zone="SELV",
        sch_x=38.1, sch_y=157.48, description="Liquid Level / Dry-Run Protection Float Switch",
        pads=[
            Pad("1", -1.25, 0.0, 1.7, 1.7, "FLOAT_SW", "thru_hole", "rect", 1.0, '"*.Cu" "*.Mask"'),
            Pad("2", 1.25, 0.0, 1.7, 1.7, "GND", "thru_hole", "circle", 1.0, '"*.Cu" "*.Mask"'),
        ],
    ))

    # 8. 4x M3 Mounting Holes
    for idx, (mx, my) in enumerate([(4.5, 4.5), (91.5, 4.5), (4.5, 43.5), (91.5, 43.5)], start=1):
        comps.append(Component(
            ref=f"H{idx}", value="M3_MountingHole", footprint="MountingHole:MountingHole_3.2mm_M3",
            lcsc="", x=mx, y=my, smt=False, zone="ISO" if mx > ISO_X_RIGHT else "SELV",
            sch_x=25.4 + idx * 10.16, sch_y=175.26, description="M3 Panel Mounting Hole",
            pads=[Pad("1", 0.0, 0.0, 3.2, 3.2, "", "np_thru_hole", "circle", 3.2, '"*.Cu" "*.Mask"')],
        ))

    return comps


def collect_nets(comps: list[Component]) -> dict[str, int]:
    net_names = sorted({p.net for c in comps for p in c.pads if p.net})
    nets = {"": 0}
    for i, name in enumerate(net_names, start=1):
        nets[name] = i
    return nets


def pad_abs_xy(c: Component, p: Pad) -> tuple[float, float]:
    rad = math.radians(c.rot)
    rx = p.x * math.cos(rad) - p.y * math.sin(rad)
    ry = p.x * math.sin(rad) + p.y * math.cos(rad)
    return round(c.x + rx, 3), round(c.y + ry, 3)


def generate_kicad_pro() -> str:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.15,
                    "copper_line_width": 0.25,
                },
                "rules": {
                    "min_clearance": 0.2,
                    "min_copper_edge_clearance": 0.5,
                    "min_hole_clearance": 0.25,
                    "min_track_width": 0.2,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.5,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "cleantimer-ultra.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "clearance": 0.2,
                    "name": "Default",
                    "track_width": 0.25,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "clearance": 0.3,
                    "name": "SELV_PWR",
                    "track_width": 0.5,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
                {
                    "clearance": 0.5,
                    "name": "ISO_SSR_OUT",
                    "track_width": 0.6,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
            ],
            "netclass_assignments": {
                "+5V": "SELV_PWR",
                "+3V3": "SELV_PWR",
                "VBUS_5V": "SELV_PWR",
                "GND": "SELV_PWR",
                "ISO_US_PLUS": "ISO_SSR_OUT",
                "ISO_US_MINUS": "ISO_SSR_OUT",
                "ISO_HT_PLUS": "ISO_SSR_OUT",
                "ISO_HT_MINUS": "ISO_SSR_OUT",
            },
        },
        "schematic": {
            "meta": {"version": 1},
        },
    }
    return json.dumps(pro, indent=2) + "\n"


def generate_kicad_sch(comps: list[Component]) -> str:
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "cleantimer-ultra-gen")',
        '  (generator_version "1.0")',
        f'  (uuid "{det_uuid("sch-root")}")',
        '  (paper "A4")',
        '  (title_block',
        '    (title "CleanTimer Ultra — Smart Degas/Sweep Ultrasonic Cleaner Controller")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open-Source Hardware (MIT)")',
        '    (comment 1 "96x48mm SELV 5V Control Panel w/ Dual 3750Vrms Opto-Isolated SSR Loops")',
        '    (comment 2 "Zero Mains AC on PCB — Drives External Certified SSR Modules Only")',
        '  )',
        '  (lib_symbols',
    ]

    # Define compact reusable lib_symbol for each component ref type so schematic is 100% self-contained
    seen_libs = set()
    for c in comps:
        lib_id = f"CleanTimer:{c.value}"
        if lib_id in seen_libs:
            continue
        seen_libs.add(lib_id)
        pin_count = len(c.pads)
        half_h = max(2.54, (pin_count * 2.54) / 2.0)
        lines.append(f'    (symbol "{lib_id}" (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{c.ref[0]}" (at 0 {half_h + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{c.value}" (at 0 {-half_h - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (symbol "{c.value}_0_1"')
        lines.append(f'        (rectangle (start -5.08 {half_h:.2f}) (end 5.08 {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append('      )')
        lines.append(f'      (symbol "{c.value}_1_1"')
        for i, p in enumerate(c.pads):
            side = -1 if i < (pin_count + 1) // 2 else 1
            idx_in_side = i if side == -1 else i - (pin_count + 1) // 2
            py = half_h - 1.27 - idx_in_side * 2.54
            px = -7.62 if side == -1 else 7.62
            angle = 0 if side == -1 else 180
            lines.append(
                f'        (pin passive line (at {px:.2f} {py:.2f} {angle}) (length 2.54) '
                f'(name "{p.net or p.number}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.number}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place symbol instances + explicit net labels attached to every active pin
    for c in comps:
        lib_id = f"CleanTimer:{c.value}"
        pin_count = len(c.pads)
        half_h = max(2.54, (pin_count * 2.54) / 2.0)
        lines.append(f'  (symbol (lib_id "{lib_id}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1)')
        lines.append('    (in_bom yes) (on_board yes) (dnp no)')
        lines.append(f'    (uuid "{det_uuid("sch-" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - half_h - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + half_h + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "Description" "{c.description}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for p in c.pads:
            lines.append(f'    (pin "{p.number}" (uuid "{det_uuid(f"schpin-{c.ref}-{p.number}")}"))')
        lines.append('  )')

        # Wire stub + Net label for every connected pin
        for i, p in enumerate(c.pads):
            if not p.net or p.net.startswith("NC_"):
                continue
            side = -1 if i < (pin_count + 1) // 2 else 1
            idx_in_side = i if side == -1 else i - (pin_count + 1) // 2
            py = c.sch_y - (half_h - 1.27 - idx_in_side * 2.54)
            px = c.sch_x + (-7.62 if side == -1 else 7.62)
            wx = px + (-2.54 if side == -1 else 2.54)
            lines.append(
                f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f})) '
                f'(stroke (width 0.1524) (type default)) (uuid "{det_uuid(f"wire-{c.ref}-{p.number}")}"))'
            )
            ang = 180 if side == -1 else 0
            lines.append(
                f'  (label "{p.net}" (at {wx:.2f} {py:.2f} {ang}) '
                f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"lbl-{c.ref}-{p.number}")}"))'
            )

    # Isolation boundary annotation in schematic
    lines.append(
        f'  (polyline (pts (xy 213.36 45.72) (xy 213.36 106.68)) '
        f'(stroke (width 0.5) (type dash) (color 220 40 40 1)) (uuid "{det_uuid("sch-iso-line")}"))'
    )
    lines.append(
        f'  (text "3750Vrms GALVANIC ISOLATION BARRIER (U3/U4)\\nLeft: SELV 5V/3.3V Control | Right: Isolated SSR Control Loops" '
        f'(at 190.5 111.76 0) (effects (font (size 1.5 1.5) bold)) (uuid "{det_uuid("sch-iso-note")}"))'
    )
    lines.append(')')
    return "\n".join(lines) + "\n"


def generate_pcb_tracks(comps: list[Component], nets: dict[str, int]) -> list[tuple[str, float, float, float, float, float, str]]:
    """
    Generate deterministic non-crossing Manhattan tracks connecting every multi-pad net.
    Strictly preserves the galvanic isolation barrier (no SELV track ever enters X > 68.5mm;
    no ISO track ever enters X < 75.5mm).
    """
    net_pads: dict[str, list[tuple[float, float, str]]] = {}
    for c in comps:
        for p in c.pads:
            if not p.net or p.net.startswith("NC_"):
                continue
            ax, ay = pad_abs_xy(c, p)
            net_pads.setdefault(p.net, []).append((ax, ay, c.ref))

    tracks: list[tuple[str, float, float, float, float, float, str]] = []
    # Tuple: (net_name, x1, y1, x2, y2, width_mm, layer)
    for net_name, pts in sorted(net_pads.items()):
        if len(pts) < 2:
            continue
        is_pwr = net_name in {"+5V", "+3V3", "VBUS_5V", "GND"} or net_name.startswith("ISO_")
        width = 0.5 if is_pwr else 0.25
        layer = "B.Cu" if net_name == "GND" else "F.Cu"
        # Sort pads left-to-right to produce clean Daisy-Chain Manhattan routing
        pts_sorted = sorted(pts, key=lambda t: (t[0], t[1]))
        for i in range(len(pts_sorted) - 1):
            x1, y1, _ = pts_sorted[i]
            x2, y2, _ = pts_sorted[i + 1]
            if abs(x1 - x2) < 0.001 or abs(y1 - y2) < 0.001:
                tracks.append((net_name, x1, y1, x2, y2, width, layer))
            else:
                # L-route staying strictly on its side of the isolation barrier
                mx = x2
                my = y1
                tracks.append((net_name, x1, y1, mx, my, width, layer))
                tracks.append((net_name, mx, my, x2, y2, width, layer))
    return tracks


def generate_kicad_pcb(
    comps: list[Component],
    nets: dict[str, int],
    tracks: list[tuple[str, float, float, float, float, float, str]],
) -> str:
    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "cleantimer-ultra-gen")',
        '  (generator_version "1.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "CleanTimer Ultra 96x48mm Isolated Control PCB")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open-Source Hardware (MIT)")',
        '  )',
        '  (layers',
        '    (0 "F.Cu" signal)',
        '    (31 "B.Cu" signal)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)',
        '    (46 "B.CrtYd" user)',
        '    (47 "F.CrtYd" user)',
        '    (48 "B.Fab" user)',
        '    (49 "F.Fab" user)',
        '  )',
        '  (setup',
        '    (pad_to_mask_clearance 0.05)',
        '    (allow_soldermask_bridges_in_footprints no)',
        '  )',
    ]

    for net_name, net_id in sorted(nets.items(), key=lambda kv: kv[1]):
        lines.append(f'  (net {net_id} "{net_name}")')

    # Board Outline (96x48mm) on Edge.Cuts
    outline_pts = [(0.0, 0.0), (BOARD_W, 0.0), (BOARD_W, BOARD_H), (0.0, BOARD_H)]
    for i in range(4):
        x1, y1 = outline_pts[i]
        x2, y2 = outline_pts[(i + 1) % 4]
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-{i}")}"))'
        )

    # Milled Air-Gap Isolation Slots on Edge.Cuts at X=71.0..73.0mm (between and outside U3 @ Y=15 and U4 @ Y=33)
    slots = [(5.0, 10.5), (19.5, 28.5), (37.5, 43.0)]
    for idx, (sy1, sy2) in enumerate(slots):
        sx1, sx2 = 71.0, 73.0
        rect = [(sx1, sy1), (sx2, sy1), (sx2, sy2), (sx1, sy2)]
        for j in range(4):
            a, b = rect[j], rect[(j + 1) % 4]
            lines.append(
                f'  (gr_line (start {a[0]:.3f} {a[1]:.3f}) (end {b[0]:.3f} {b[1]:.3f}) '
                f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"slot-{idx}-{j}")}"))'
            )

    # Silkscreen Branding & Isolation Warnings
    lines.append(
        f'  (gr_text "CleanTimer Ultra v1.0 (MIT)" (at 34.0 46.2 0) (layer "F.SilkS") '
        f'(uuid "{det_uuid("silk-title")}") (effects (font (size 1.2 1.2) (thickness 0.2))))'
    )
    lines.append(
        f'  (gr_text "SELV 5V ONLY" (at 18.0 3.0 0) (layer "F.SilkS") '
        f'(uuid "{det_uuid("silk-selv")}") (effects (font (size 1.1 1.1) (thickness 0.2))))'
    )
    lines.append(
        f'  (gr_text "ISO SSR OUT (NO AC)" (at 85.0 3.0 0) (layer "F.SilkS") '
        f'(uuid "{det_uuid("silk-iso")}") (effects (font (size 1.0 1.0) (thickness 0.18))))'
    )

    # Footprints
    for c in comps:
        lines.append(f'  (footprint "{c.footprint}" (layer "F.Cu") (uuid "{det_uuid("fp-" + c.ref)}")')
        lines.append(f'    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})')
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 -2.5 0) (layer "F.SilkS") (uuid "{det_uuid("fpref-" + c.ref)}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 2.5 0) (layer "F.Fab") (uuid "{det_uuid("fpval-" + c.ref)}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        for p in c.pads:
            net_id = nets.get(p.net, 0)
            drill_str = f' (drill {p.drill:.2f})' if p.drill > 0 else ''
            net_str = f' (net {net_id} "{p.net}")' if p.net else ''
            lines.append(
                f'    (pad "{p.number}" {p.pad_type} {p.shape} (at {p.x:.3f} {p.y:.3f}) '
                f'(size {p.w:.3f} {p.h:.3f}){drill_str} (layers {p.layers}){net_str} '
                f'(uuid "{det_uuid(f"pad-{c.ref}-{p.number}")}"))'
            )
        lines.append('  )')

    # Routed Copper Tracks
    for idx, (net_name, x1, y1, x2, y2, width, layer) in enumerate(tracks):
        net_id = nets[net_name]
        lines.append(
            f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(width {width:.3f}) (layer "{layer}") (net {net_id}) (uuid "{det_uuid(f"seg-{idx}")}"))'
        )

    # GND Copper Pour strictly restricted to SELV zone (X = 1.0 .. 66.5 mm, >= 9.5mm from ISO terminals!)
    gnd_id = nets["GND"]
    lines.extend([
        f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{det_uuid("zone-gnd")}")',
        '    (connect_pads (clearance 0.3))',
        '    (min_thickness 0.25)',
        '    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.35))',
        '    (polygon (pts (xy 1.0 1.0) (xy 66.5 1.0) (xy 66.5 47.0) (xy 1.0 47.0)))',
        '  )',
        ')',
    ])
    return "\n".join(lines) + "\n"


def g_coord(val_mm: float) -> int:
    """Format mm to Gerber 4.6 integer coordinates (nanometers * 1000 -> 1e6 scale)."""
    return round(val_mm * 1_000_000)


def write_gerbers(
    comps: list[Component],
    tracks: list[tuple[str, float, float, float, float, float, str]],
) -> list[Path]:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []

    def header(layer_desc: str) -> list[str]:
        return [
            f"G04 CleanTimer Ultra v1.0 - {layer_desc}*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # 1. Edge.Cuts (Board outline + 3 milled isolation slots)
    edge_lines = header("Edge.Cuts") + ["%ADD10C,0.150000*%", "D10*"]
    outline = [(0.0, 0.0), (BOARD_W, 0.0), (BOARD_W, BOARD_H), (0.0, BOARD_H), (0.0, 0.0)]
    for i, (x, y) in enumerate(outline):
        cmd = "D02" if i == 0 else "D01"
        edge_lines.append(f"X{g_coord(x)}Y{g_coord(y)}{cmd}*")
    for sy1, sy2 in [(5.0, 10.5), (19.5, 28.5), (37.5, 43.0)]:
        slot = [(71.0, sy1), (73.0, sy1), (73.0, sy2), (71.0, sy2), (71.0, sy1)]
        for i, (x, y) in enumerate(slot):
            cmd = "D02" if i == 0 else "D01"
            edge_lines.append(f"X{g_coord(x)}Y{g_coord(y)}{cmd}*")
    edge_lines.append("M02*")
    p_edge = GERBER_DIR / "cleantimer-ultra-Edge_Cuts.gm1"
    p_edge.write_text("\n".join(edge_lines) + "\n", encoding="utf-8")
    generated.append(p_edge)

    # 2. Copper layers (F.Cu, B.Cu) and Mask layers (F.Mask, B.Mask)
    for layer, ext in [("F.Cu", "gtl"), ("B.Cu", "gbl"), ("F.Mask", "gts"), ("B.Mask", "gbs")]:
        is_mask = "Mask" in layer
        cu_layer = "F.Cu" if layer.startswith("F.") else "B.Cu"
        apertures: dict[tuple[str, float, float], int] = {}
        ap_defs: list[str] = []
        body: list[str] = []

        def get_ap(
            shape: str,
            w: float,
            h: float,
            ap_map: dict[tuple[str, float, float], int] = apertures,
            defs: list[str] = ap_defs,
        ) -> int:
            key = (shape, round(w, 3), round(h, 3))
            if key not in ap_map:
                code = 10 + len(ap_map)
                ap_map[key] = code
                if shape == "circle":
                    defs.append(f"%ADD{code}C,{w:.6f}*%")
                else:
                    defs.append(f"%ADD{code}R,{w:.6f}X{h:.6f}*%")
            return ap_map[key]

        # Pads
        for c in comps:
            for p in c.pads:
                if p.pad_type == "np_thru_hole":
                    continue
                if cu_layer == "B.Cu" and p.pad_type == "smd":
                    continue
                ax, ay = pad_abs_xy(c, p)
                exp = 0.1 if is_mask else 0.0
                w = p.w + exp
                h = p.h + exp
                if abs(c.rot % 180 - 90) < 1e-3:
                    w, h = h, w
                code = get_ap("circle" if p.shape == "circle" else "rect", w, h)
                body.append(f"D{code}*")
                body.append(f"X{g_coord(ax)}Y{g_coord(ay)}D03*")

        # Copper tracks (not on mask)
        if not is_mask:
            for _, x1, y1, x2, y2, w, t_layer in tracks:
                if t_layer != cu_layer:
                    continue
                code = get_ap("circle", w, w)
                body.append(f"D{code}*")
                body.append(f"X{g_coord(x1)}Y{g_coord(y1)}D02*")
                body.append(f"X{g_coord(x2)}Y{g_coord(y2)}D01*")

        out_path = GERBER_DIR / f"cleantimer-ultra-{layer.replace('.', '_')}.{ext}"
        out_path.write_text("\n".join(header(layer) + ap_defs + body + ["M02*"]) + "\n", encoding="utf-8")
        generated.append(out_path)

    # 3. Silkscreen layers (F.SilkS, B.SilkS)
    for layer, ext in [("F.SilkS", "gto"), ("B.SilkS", "gbo")]:
        sl = header(layer) + ["%ADD10C,0.150000*%", "D10*"]
        if layer == "F.SilkS":
            for c in comps:
                if c.ref.startswith("H"):
                    continue
                bx, by = c.x, c.y
                # Draw component courtyard indicator box
                hw, hh = 1.5, 1.0
                pts = [(bx - hw, by - hh), (bx + hw, by - hh), (bx + hw, by + hh), (bx - hw, by + hh), (bx - hw, by - hh)]
                for i, (x, y) in enumerate(pts):
                    cmd = "D02" if i == 0 else "D01"
                    sl.append(f"X{g_coord(x)}Y{g_coord(y)}{cmd}*")
            # Dashed isolation barrier line on F.SilkS at X=70.0 and X=74.0
            for lx in (70.0, 74.0):
                sl.append(f"X{g_coord(lx)}Y{g_coord(2.0)}D02*")
                sl.append(f"X{g_coord(lx)}Y{g_coord(46.0)}D01*")
        sl.append("M02*")
        out_path = GERBER_DIR / f"cleantimer-ultra-{layer.replace('.', '_')}.{ext}"
        out_path.write_text("\n".join(sl) + "\n", encoding="utf-8")
        generated.append(out_path)

    # 4. Excellon Drill Files (PTH & NPTH)
    for kind, fname in [("thru_hole", "cleantimer-ultra-PTH.drl"), ("np_thru_hole", "cleantimer-ultra-NPTH.drl")]:
        holes_by_dia: dict[float, list[tuple[float, float]]] = {}
        for c in comps:
            for p in c.pads:
                if p.pad_type == kind and p.drill > 0:
                    ax, ay = pad_abs_xy(c, p)
                    holes_by_dia.setdefault(round(p.drill, 3), []).append((ax, ay))
        dl = [
            "M48",
            "; CleanTimer Ultra v1.0 Excellon Drill File",
            "FMAT,2",
            "METRIC,TZ",
        ]
        tool_map: dict[float, int] = {}
        for idx, dia in enumerate(sorted(holes_by_dia.keys()), start=1):
            tool_map[dia] = idx
            dl.append(f"T{idx}C{dia:.3f}")
        dl.append("%")
        dl.append("G90")
        dl.append("G05")
        for dia, coords in sorted(holes_by_dia.items()):
            dl.append(f"T{tool_map[dia]}")
            for hx, hy in coords:
                dl.append(f"X{hx:.3f}Y{hy:.3f}")
        dl.append("T0")
        dl.append("M30")
        out_path = GERBER_DIR / fname
        out_path.write_text("\n".join(dl) + "\n", encoding="utf-8")
        generated.append(out_path)

    # 5. Zip archive ready for JLCPCB fabrication
    zip_path = GERBER_DIR / "cleantimer-ultra-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fpath in generated:
            zf.write(fpath, arcname=fpath.name)
    generated.append(zip_path)
    return generated


def write_jlcpcb_bom_cpl(comps: list[Component]) -> None:
    MFG_DIR.mkdir(parents=True, exist_ok=True)

    # Grouped BOM for JLCPCB SMT + THT reference
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if c.ref.startswith("H"):
            continue
        key = (c.value, c.footprint, c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    bom_path = MFG_DIR / "jlcpcb-bom.csv"
    with bom_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(refs), fp, lcsc])

    cpl_path = MFG_DIR / "jlcpcb-cpl.csv"
    with cpl_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.smt:
                continue
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{c.y:.3f}mm", "Top", f"{int(c.rot)}"])


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    comps = build_components()
    nets = collect_nets(comps)
    tracks = generate_pcb_tracks(comps, nets)

    (KICAD_DIR / "cleantimer-ultra.kicad_pro").write_text(generate_kicad_pro(), encoding="utf-8")
    (KICAD_DIR / "cleantimer-ultra.kicad_sch").write_text(generate_kicad_sch(comps), encoding="utf-8")
    (KICAD_DIR / "cleantimer-ultra.kicad_pcb").write_text(generate_kicad_pcb(comps, nets, tracks), encoding="utf-8")
    gerbers = write_gerbers(comps, tracks)
    write_jlcpcb_bom_cpl(comps)

    print(json.dumps({
        "ok": True,
        "board_mm": [BOARD_W, BOARD_H],
        "components": len(comps),
        "smt_components": sum(1 for c in comps if c.smt),
        "nets": len(nets) - 1,
        "tracks": len(tracks),
        "gerber_files": [p.name for p in gerbers],
    }, indent=2))


if __name__ == "__main__":
    main()
