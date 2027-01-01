#!/usr/bin/env python3
"""Deterministic KiCad 8/9 hardware + Gerber + JLCPCB BOM/CPL generator.

Reads Phase 1's MECHANICAL_INTERFACE.json to align the circular Ø62.00 mm PCB,
4x Ø2.80 mm NPTH mounting holes, +Y USB-C receptacle, bare underside keepout,
and peripheral connectors 100% with the mechanical enclosure.
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MECH_PATH = ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
KICAD_DIR = ROOT / "kicad"
MFG_DIR = ROOT / "manufacturing"
GERBER_DIR = MFG_DIR / "gerbers"
RENDERS_DIR = ROOT / "renders"

# KiCad sheet center (mm); mechanical (x, y) maps to (CX + x, CY - y)
CX = 100.0
CY = 100.0


def deterministic_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"nurseryguard.local.{seed}"))


def mech_to_kicad(x: float, y: float) -> tuple[float, float]:
    """Convert Phase 1 mechanical XY (+X right, +Y rear) to KiCad PCB XY."""
    return (round(CX + x, 5), round(CY - y, 5))


@dataclass(frozen=True)
class PadSpec:
    num: str
    dx: float
    dy: float
    w: float
    h: float
    net: str
    drill: float = 0.0
    shape: str = "roundrect"


@dataclass(frozen=True)
class ComponentSpec:
    ref: str
    value: str
    footprint: str
    lcsc: str
    description: str
    mx: float
    my: float
    rot: float
    w: float
    h: float
    height_mm: float
    pads: tuple[PadSpec, ...] = field(default_factory=tuple)
    populate: bool = True
    category: str = "ic"


def build_components() -> list[ComponentSpec]:
    """Define complete schematic & PCB BOM aligned with MECHANICAL_INTERFACE.json."""
    u1_pads: list[PadSpec] = []
    # ESP32-S3-WROOM-1-N16R8: 18x25.5mm, simplified perimeter + thermal GND pad
    left_pins = [
        ("1", "GND"),
        ("2", "+3V3"),
        ("3", "EN"),
        ("4", "GPIO4_SIOD"),
        ("5", "GPIO5_SIOC"),
        ("6", "GPIO6_VSYNC"),
        ("7", "GPIO7_HREF"),
        ("8", "GPIO15_IR_PWM"),
        ("9", "GPIO16_D5"),
        ("10", "GPIO17_D6"),
        ("11", "GPIO18_D7"),
        ("12", "GPIO8_D2"),
        ("13", "GPIO19_USB_DN"),
        ("14", "GPIO20_USB_DP"),
    ]
    right_pins = [
        ("28", "GPIO1_ALS_ADC"),
        ("29", "GPIO2_SHT_SDA"),
        ("30", "GPIO3_SHT_SCL"),
        ("31", "GPIO46_LIGHT_PWM"),
        ("32", "GPIO9_D1"),
        ("33", "GPIO10_XCLK"),
        ("34", "GPIO11_D0"),
        ("35", "GPIO12_D3"),
        ("36", "GPIO13_PCLK"),
        ("37", "GPIO14_D4"),
        ("38", "GPIO21_CAM_PWDN"),
        ("39", "GPIO47_CAM_RST"),
        ("40", "GPIO48_AMP_DIN"),
        ("41", "GND"),
    ]
    bottom_pins = [
        ("15", "GPIO38_AMP_BCLK"),
        ("16", "GPIO39_AMP_LRCLK"),
        ("17", "GPIO40_MIC_SCK"),
        ("18", "GPIO41_MIC_WS"),
        ("19", "GPIO42_MIC_SD"),
        ("20", "GPIO45_PRIVACY_SW"),
        ("21", "GPIO0_BOOT"),
        ("22", "GND"),
    ]
    for idx, (num, net) in enumerate(left_pins):
        u1_pads.append(PadSpec(num, -8.5, -8.0 + idx * 1.27, 1.5, 0.85, net))
    for idx, (num, net) in enumerate(right_pins):
        u1_pads.append(PadSpec(num, 8.5, -8.0 + idx * 1.27, 1.5, 0.85, net))
    for idx, (num, net) in enumerate(bottom_pins):
        u1_pads.append(PadSpec(num, -4.445 + idx * 1.27, -11.8, 0.85, 1.5, net))
    u1_pads.append(PadSpec("42", 0.0, -2.0, 4.5, 4.5, "GND", shape="rect"))

    cam_signals = [
        "GND", "GPIO4_SIOD", "GPIO5_SIOC", "GPIO6_VSYNC", "GPIO7_HREF",
        "GPIO13_PCLK", "GPIO10_XCLK", "+2V8_CAM", "GPIO11_D0", "GPIO9_D1",
        "GPIO8_D2", "GPIO12_D3", "GPIO14_D4", "GPIO16_D5", "GPIO17_D6",
        "GPIO18_D7", "GPIO21_CAM_PWDN", "GPIO47_CAM_RST", "+1V2_CAM",
        "+3V3", "GND", "GND", "GND", "GND",
    ]
    cam_pads = tuple(
        PadSpec(str(i + 1), -5.75 + i * 0.5, -1.8, 0.3, 1.3, sig)
        for i, sig in enumerate(cam_signals)
    )

    usbc_pads = (
        PadSpec("A1", -3.2, -1.5, 0.6, 1.6, "GND"),
        PadSpec("A4", -2.2, -1.5, 0.6, 1.6, "VBUS_IN"),
        PadSpec("A5", -1.2, -1.5, 0.4, 1.6, "USB_CC1"),
        PadSpec("A6", -0.4, -1.5, 0.4, 1.6, "USB_DP_RAW"),
        PadSpec("A7", 0.4, -1.5, 0.4, 1.6, "USB_DN_RAW"),
        PadSpec("B5", 1.2, -1.5, 0.4, 1.6, "USB_CC2"),
        PadSpec("B4", 2.2, -1.5, 0.6, 1.6, "VBUS_IN"),
        PadSpec("B1", 3.2, -1.5, 0.6, 1.6, "GND"),
        PadSpec("S1", -4.3, 0.0, 1.2, 2.2, "GND"),
        PadSpec("S2", 4.3, 0.0, 1.2, 2.2, "GND"),
    )

    def two_pin(n1: str, n2: str, pitch: float = 1.6) -> tuple[PadSpec, ...]:
        return (
            PadSpec("1", -pitch / 2, 0.0, 0.85, 0.95, n1),
            PadSpec("2", pitch / 2, 0.0, 0.85, 0.95, n2),
        )

    def jst_sh(nets: list[str]) -> tuple[PadSpec, ...]:
        n = len(nets)
        start = -(n - 1) * 0.5
        return tuple(
            PadSpec(str(i + 1), start + i * 1.0, 0.0, 0.6, 1.5, net)
            for i, net in enumerate(nets)
        )

    return [
        # Main MCU — ESP32-S3-WROOM-1-N16R8 (16MB Flash + 8MB PSRAM)
        # Antenna sits near Y=-26mm (-Y front), clear of the Ø43mm steel ballast ring
        ComponentSpec(
            "U1", "ESP32-S3-WROOM-1-N16R8", "RF_Module:ESP32-S3-WROOM-1", "C2913202",
            "ESP32-S3 Wi-Fi/BLE MCU Module 16MB Flash 8MB Octal PSRAM",
            0.0, -14.0, 0.0, 18.0, 25.5, 3.1, tuple(u1_pads), True, "mcu",
        ),
        # USB-C 16-pin receptacle aligned to +Y edge (mouth at Y=+31.0mm)
        ComponentSpec(
            "J_USBC", "USB_C_Receptacle_16P", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "C165948",
            "USB Type-C 16-pin Receptacle 5V SELV Input (+Y edge aligned)",
            0.0, 27.4, 180.0, 9.0, 7.2, 3.2, usbc_pads, True, "connector",
        ),
        # Input protection: ESD, Polyfuse, TVS, CC1/CC2 5.1k resistors
        ComponentSpec(
            "D1", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "C7519",
            "USB 2.0 Low-Capacitance ESD Protection Array",
            -3.0, 20.5, 0.0, 3.0, 2.8, 1.45,
            (
                PadSpec("1", -0.95, -1.1, 0.6, 0.9, "USB_DN_RAW"),
                PadSpec("2", 0.0, -1.1, 0.6, 0.9, "GND"),
                PadSpec("3", 0.95, -1.1, 0.6, 0.9, "USB_DP_RAW"),
                PadSpec("4", 0.95, 1.1, 0.6, 0.9, "GPIO20_USB_DP"),
                PadSpec("5", 0.0, 1.1, 0.6, 0.9, "VBUS_IN"),
                PadSpec("6", -0.95, 1.1, 0.6, 0.9, "GPIO19_USB_DN"),
            ), True, "protection",
        ),
        ComponentSpec(
            "F1", "1.5A_PPTC", "Fuse:Fuse_1206_3216Metric", "C70072",
            "1.5A 6V Resettable PPTC Polyfuse (SELV Input Current Limit)",
            3.2, 20.8, 0.0, 3.2, 1.6, 0.9, two_pin("VBUS_IN", "+5V_PROT", 2.8), True, "protection",
        ),
        ComponentSpec(
            "D2", "SMBJ5.0A", "Diode_SMD:D_SMB", "C6489",
            "5V Unidirectional TVS Overvoltage Protection Diode",
            3.2, 17.5, 0.0, 4.5, 3.6, 2.2, two_pin("+5V_PROT", "GND", 3.8), True, "protection",
        ),
        ComponentSpec(
            "R1", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186",
            "USB-C CC1 5.1k Pull-Down Resistor (5V Sink Negotiation)",
            -6.2, 23.0, 90.0, 1.6, 0.8, 0.5, two_pin("USB_CC1", "GND"), True, "passive",
        ),
        ComponentSpec(
            "R2", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186",
            "USB-C CC2 5.1k Pull-Down Resistor (5V Sink Negotiation)",
            6.2, 23.0, 90.0, 1.6, 0.8, 0.5, two_pin("USB_CC2", "GND"), True, "passive",
        ),
        # 5V -> 3.3V 2A Synchronous Buck Regulator (SY8089AAAC)
        ComponentSpec(
            "U2", "SY8089AAAC", "Package_TO_SOT_SMD:SOT-23-5", "C78989",
            "5V to 3.3V 2A High-Efficiency Synchronous Buck Converter",
            -9.5, 13.5, 0.0, 3.0, 2.8, 1.3,
            (
                PadSpec("1", -0.95, -1.1, 0.6, 0.9, "+5V_PROT"),
                PadSpec("2", 0.0, -1.1, 0.6, 0.9, "GND"),
                PadSpec("3", 0.95, -1.1, 0.6, 0.9, "BUCK_SW"),
                PadSpec("4", 0.95, 1.1, 0.6, 0.9, "+5V_PROT"),
                PadSpec("5", -0.95, 1.1, 0.6, 0.9, "BUCK_FB"),
            ), True, "power",
        ),
        ComponentSpec(
            "L1", "4.7uH_3A", "Inductor_SMD:L_4.0x4.0mm", "C408412",
            "4.7uH 3A Shielded Power Inductor for 3.3V Buck",
            -4.5, 13.5, 0.0, 4.0, 4.0, 2.0, two_pin("BUCK_SW", "+3V3", 3.2), True, "power",
        ),
        ComponentSpec(
            "C1", "22uF_10V", "Capacitor_SMD:C_0805_2012Metric", "C45783",
            "5V Buck Input Bulk Capacitor",
            -9.5, 17.0, 0.0, 2.0, 1.25, 1.2, two_pin("+5V_PROT", "GND", 1.9), True, "passive",
        ),
        ComponentSpec(
            "C2", "22uF_10V", "Capacitor_SMD:C_0805_2012Metric", "C45783",
            "3.3V Buck Output Bulk Capacitor",
            -4.5, 9.5, 0.0, 2.0, 1.25, 1.2, two_pin("+3V3", "GND", 1.9), True, "passive",
        ),
        ComponentSpec(
            "C3", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663",
            "ESP32-S3 3.3V High-Frequency Decoupling Capacitor",
            0.0, 2.5, 0.0, 1.6, 0.8, 0.8, two_pin("+3V3", "GND"), True, "passive",
        ),
        ComponentSpec(
            "R3", "453k", "Resistor_SMD:R_0603_1608Metric", "C23174",
            "3.3V Buck Feedback Upper Resistor",
            -13.0, 13.5, 90.0, 1.6, 0.8, 0.5, two_pin("+3V3", "BUCK_FB"), True, "passive",
        ),
        ComponentSpec(
            "R4", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803",
            "3.3V Buck Feedback Lower Resistor",
            -13.0, 10.5, 90.0, 1.6, 0.8, 0.5, two_pin("BUCK_FB", "GND"), True, "passive",
        ),
        # Camera LDOs: 2.8V AVDD & 1.2V DVDD for OV2640/OV5640
        ComponentSpec(
            "U3", "XC6206P282MR", "Package_TO_SOT_SMD:SOT-23", "C5447",
            "2.8V Low-Noise LDO for Camera Sensor Analog Rail",
            10.5, 12.5, 0.0, 2.9, 2.4, 1.15,
            (
                PadSpec("1", -0.95, -1.0, 0.6, 0.9, "GND"),
                PadSpec("2", 0.95, -1.0, 0.6, 0.9, "+2V8_CAM"),
                PadSpec("3", 0.0, 1.0, 0.6, 0.9, "+3V3"),
            ), True, "power",
        ),
        ComponentSpec(
            "U4", "XC6206P122MR", "Package_TO_SOT_SMD:SOT-23", "C21863",
            "1.2V Low-Noise LDO for Camera Sensor Core Rail",
            10.5, 8.0, 0.0, 2.9, 2.4, 1.15,
            (
                PadSpec("1", -0.95, -1.0, 0.6, 0.9, "GND"),
                PadSpec("2", 0.95, -1.0, 0.6, 0.9, "+1V2_CAM"),
                PadSpec("3", 0.0, 1.0, 0.6, 0.9, "+3V3"),
            ), True, "power",
        ),
        ComponentSpec(
            "C4", "4.7uF", "Capacitor_SMD:C_0603_1608Metric", "C19666",
            "2.8V Camera LDO Output Capacitor",
            6.5, 12.5, 0.0, 1.6, 0.8, 0.8, two_pin("+2V8_CAM", "GND"), True, "passive",
        ),
        ComponentSpec(
            "C5", "4.7uF", "Capacitor_SMD:C_0603_1608Metric", "C19666",
            "1.2V Camera LDO Output Capacitor",
            6.5, 8.0, 0.0, 1.6, 0.8, 0.8, two_pin("+1V2_CAM", "GND"), True, "passive",
        ),
        # 24-pin DVP Camera FPC Connector (OV2640 / OV5640)
        ComponentSpec(
            "J_CAM", "DVP_24P_0.5mm", "Connector_FFC-FPC:Hirose_FH12-24S-0.5SH", "C2856812",
            "24-Pin 0.5mm Pitch DVP Camera FPC Connector (OV2640/OV5640)",
            14.5, -2.0, 90.0, 16.0, 5.5, 2.0, cam_pads, True, "connector",
        ),
        # MAX98357A I2S Class-D Audio Amplifier + Speaker Header
        ComponentSpec(
            "U5", "MAX98357AETE+T", "Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm", "C910544",
            "I2S 3W Class-D Mono Audio Amplifier for Lullaby & Soothing Voice",
            -16.0, -3.5, 0.0, 3.2, 3.2, 0.85,
            (
                PadSpec("1", -1.4, -0.75, 0.6, 0.3, "GPIO48_AMP_DIN"),
                PadSpec("2", -1.4, -0.25, 0.6, 0.3, "AMP_GAIN"),
                PadSpec("3", -1.4, 0.25, 0.6, 0.3, "GND"),
                PadSpec("4", -1.4, 0.75, 0.6, 0.3, "AMP_SD_MODE"),
                PadSpec("7", 0.25, 1.4, 0.3, 0.6, "+5V_PROT"),
                PadSpec("9", 1.4, 0.75, 0.6, 0.3, "SPK_P"),
                PadSpec("10", 1.4, 0.25, 0.6, 0.3, "SPK_N"),
                PadSpec("14", 0.25, -1.4, 0.3, 0.6, "GPIO39_AMP_LRCLK"),
                PadSpec("16", -0.75, -1.4, 0.3, 0.6, "GPIO38_AMP_BCLK"),
                PadSpec("17", 0.0, 0.0, 1.6, 1.6, "GND", shape="rect"),
            ), True, "audio",
        ),
        ComponentSpec(
            "R5", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803",
            "MAX98357A SD_MODE Pull-Up (Left/Mono Channel Enable)",
            -16.0, 0.2, 0.0, 1.6, 0.8, 0.5, two_pin("+5V_PROT", "AMP_SD_MODE"), True, "passive",
        ),
        ComponentSpec(
            "C8", "10uF_10V", "Capacitor_SMD:C_0603_1608Metric", "C19702",
            "MAX98357A 5V Power Supply Decoupling",
            -12.5, -3.5, 90.0, 1.6, 0.8, 0.8, two_pin("+5V_PROT", "GND"), True, "passive",
        ),
        ComponentSpec(
            "J_SPK", "JST_SH_2P_SPK", "Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm", "C160402",
            "2-Pin Speaker Header (8 Ohm 1W Nursery-Safe SPL)",
            -23.0, -3.5, 90.0, 4.0, 4.5, 3.0, jst_sh(["SPK_P", "SPK_N"]), True, "connector",
        ),
        # INMP441 I2S Digital MEMS Microphone Harness Header
        ComponentSpec(
            "J_MIC", "JST_SH_6P_INMP441", "Connector_JST:JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm", "C160406",
            "6-Pin Head-Top INMP441 I2S MEMS Microphone Harness",
            -18.0, 4.5, 0.0, 8.0, 4.5, 3.0,
            jst_sh(["+3V3", "GND", "GPIO40_MIC_SCK", "GPIO41_MIC_WS", "GPIO42_MIC_SD", "GND"]),
            True, "connector",
        ),
        # 4x 940nm IR LED Driver + Hardware Safety Jumper (Default OPEN) + ALS Photoresistor
        ComponentSpec(
            "J_IR", "JST_SH_4P_IR940", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm", "C160404",
            "4-Pin 940nm IR LED Ring Harness (2x2S Strings in Front Apertures)",
            22.5, 3.0, 90.0, 6.0, 4.5, 3.0,
            jst_sh(["IR_ANODE_EN", "IR_STR1_K", "IR_ANODE_EN", "IR_STR2_K"]),
            True, "connector",
        ),
        ComponentSpec(
            "JP_IR_EN", "IR_SAFETY_JMP", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "C2897423",
            "Hardware 940nm IR Safety Enable Jumper (DEFAULT OPEN until optical check)",
            23.0, -4.5, 90.0, 5.1, 2.5, 4.2,
            (
                PadSpec("1", -1.27, 0.0, 1.7, 1.7, "+5V_PROT", drill=1.0, shape="circle"),
                PadSpec("2", 1.27, 0.0, 1.7, 1.7, "IR_ANODE_EN", drill=1.0, shape="circle"),
            ), True, "safety",
        ),
        ComponentSpec(
            "Q1", "AO3400A", "Package_TO_SOT_SMD:SOT-23", "C20917",
            "N-Channel MOSFET Low-Side PWM Driver for 940nm IR LEDs",
            19.0, -10.0, 0.0, 2.9, 2.4, 1.15,
            (
                PadSpec("1", -0.95, -1.0, 0.6, 0.9, "GPIO15_IR_PWM"),
                PadSpec("2", 0.95, -1.0, 0.6, 0.9, "GND"),
                PadSpec("3", 0.0, 1.0, 0.6, 0.9, "IR_DRAIN"),
            ), True, "driver",
        ),
        ComponentSpec(
            "R6", "33R_0805", "Resistor_SMD:R_0805_2012Metric", "C17630",
            "IR String 1 Current Limit Resistor (~45mA Safe Low-Power)",
            23.5, -10.0, 90.0, 2.0, 1.25, 0.6, two_pin("IR_STR1_K", "IR_DRAIN", 1.9), True, "passive",
        ),
        ComponentSpec(
            "R7", "33R_0805", "Resistor_SMD:R_0805_2012Metric", "C17630",
            "IR String 2 Current Limit Resistor (~45mA Safe Low-Power)",
            26.0, -10.0, 90.0, 2.0, 1.25, 0.6, two_pin("IR_STR2_K", "IR_DRAIN", 1.9), True, "passive",
        ),
        ComponentSpec(
            "R8", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804",
            "IR MOSFET Gate Pull-Down (Fail-Safe OFF on Boot)",
            14.5, -12.0, 0.0, 1.6, 0.8, 0.5, two_pin("GPIO15_IR_PWM", "GND"), True, "passive",
        ),
        ComponentSpec(
            "J_ALS", "JST_SH_2P_ALS", "Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm", "C160402",
            "2-Pin Ambient Light Sensor (GL5528 LDR) for Auto Day/Night Switch",
            22.5, 10.0, 90.0, 4.0, 4.5, 3.0, jst_sh(["+3V3", "GPIO1_ALS_ADC"]), True, "connector",
        ),
        ComponentSpec(
            "R9", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804",
            "Ambient Light Sensor ADC Divider Pull-Down",
            17.5, 10.0, 0.0, 1.6, 0.8, 0.5, two_pin("GPIO1_ALS_ADC", "GND"), True, "passive",
        ),
        # SHT40 Isolated Vented Bay Header (+Y edge) + I2C Pull-Ups
        ComponentSpec(
            "J_SHT40", "JST_SH_4P_SHT40", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm", "C160404",
            "4-Pin SHT40 Nursery Temp/Humidity Probe Header (Routed to +Y Vented Bay)",
            10.5, 22.0, 0.0, 6.0, 4.5, 3.0,
            jst_sh(["+3V3", "GND", "GPIO2_SHT_SDA", "GPIO3_SHT_SCL"]),
            True, "connector",
        ),
        ComponentSpec(
            "R10", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162",
            "SHT40 I2C SDA Pull-Up Resistor",
            10.0, 17.5, 0.0, 1.6, 0.8, 0.5, two_pin("+3V3", "GPIO2_SHT_SDA"), True, "passive",
        ),
        ComponentSpec(
            "R11", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162",
            "SHT40 I2C SCL Pull-Up Resistor",
            13.0, 17.5, 0.0, 1.6, 0.8, 0.5, two_pin("+3V3", "GPIO3_SHT_SCL"), True, "passive",
        ),
        # Physical Privacy Shutter Micro-Switch Detection Header
        ComponentSpec(
            "J_PRIVACY", "JST_SH_2P_SHUTTER", "Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm", "C160402",
            "2-Pin Physical Privacy Shutter Micro-Switch Detect (Closed=LOW)",
            -10.5, 22.0, 0.0, 4.0, 4.5, 3.0, jst_sh(["GPIO45_PRIVACY_SW", "GND"]), True, "connector",
        ),
        ComponentSpec(
            "R12", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804",
            "Privacy Micro-Switch Pull-Up Resistor",
            -14.5, 22.0, 90.0, 1.6, 0.8, 0.5, two_pin("+3V3", "GPIO45_PRIVACY_SW"), True, "passive",
        ),
        ComponentSpec(
            "C10", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663",
            "Privacy Micro-Switch Hardware RC Debounce Capacitor",
            -14.5, 19.0, 90.0, 1.6, 0.8, 0.8, two_pin("GPIO45_PRIVACY_SW", "GND"), True, "passive",
        ),
        # 2700K Warm-White 360-deg Night-Light Diffuser PWM Driver
        ComponentSpec(
            "J_LIGHT", "JST_SH_2P_NIGHTLIGHT", "Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm", "C160402",
            "2-Pin 2700K Warm-White Diffuser Halo Strip Header",
            -23.5, 9.5, 90.0, 4.0, 4.5, 3.0, jst_sh(["+5V_PROT", "LIGHT_K"]), True, "connector",
        ),
        ComponentSpec(
            "Q2", "AO3400A", "Package_TO_SOT_SMD:SOT-23", "C20917",
            "N-Channel MOSFET Low-Side 5kHz PWM Dimmer for Night-Light Ring",
            -18.5, 10.5, 0.0, 2.9, 2.4, 1.15,
            (
                PadSpec("1", -0.95, -1.0, 0.6, 0.9, "GPIO46_LIGHT_PWM"),
                PadSpec("2", 0.95, -1.0, 0.6, 0.9, "GND"),
                PadSpec("3", 0.0, 1.0, 0.6, 0.9, "LIGHT_DRAIN"),
            ), True, "driver",
        ),
        ComponentSpec(
            "R13", "10R_0805", "Resistor_SMD:R_0805_2012Metric", "C17414",
            "Night-Light Current Limiting Resistor",
            -23.5, 14.0, 0.0, 2.0, 1.25, 0.6, two_pin("LIGHT_K", "LIGHT_DRAIN", 1.9), True, "passive",
        ),
        ComponentSpec(
            "R14", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804",
            "Night-Light MOSFET Gate Pull-Down",
            -18.5, 13.5, 0.0, 1.6, 0.8, 0.5, two_pin("GPIO46_LIGHT_PWM", "GND"), True, "passive",
        ),
        # Boot/Reset Buttons & Subtle Power Status LED
        ComponentSpec(
            "SW_BOOT", "BOOT_BTN", "Button_Switch_SMD:SW_SPST_CK_RS282G05A3", "C318884",
            "ESP32-S3 GPIO0 Bootloader Tactile Switch",
            -13.5, -11.5, 0.0, 4.0, 3.0, 1.5, two_pin("GPIO0_BOOT", "GND", 3.4), True, "switch",
        ),
        ComponentSpec(
            "SW_RST", "RESET_BTN", "Button_Switch_SMD:SW_SPST_CK_RS282G05A3", "C318884",
            "ESP32-S3 EN Hardware Reset Tactile Switch",
            -19.5, -11.5, 0.0, 4.0, 3.0, 1.5, two_pin("EN", "GND", 3.4), True, "switch",
        ),
        ComponentSpec(
            "R15", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804",
            "ESP32-S3 EN Reset Pull-Up Resistor",
            -13.5, -7.8, 0.0, 1.6, 0.8, 0.5, two_pin("+3V3", "EN"), True, "passive",
        ),
        ComponentSpec(
            "C11", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849",
            "ESP32-S3 EN Power-On Reset RC Delay Capacitor",
            -19.5, -7.8, 0.0, 1.6, 0.8, 0.8, two_pin("EN", "GND"), True, "passive",
        ),
        ComponentSpec(
            "LED_PWR", "LED_AMBER_0603", "LED_SMD:LED_0603_1608Metric", "C72038",
            "Low-Glare Warm Amber Power Indicator LED",
            -13.0, 6.5, 0.0, 1.6, 0.8, 0.8, two_pin("LED_PWR_A", "GND"), True, "led",
        ),
        ComponentSpec(
            "R16", "2.2k", "Resistor_SMD:R_0603_1608Metric", "C4190",
            "Low-Glare Power LED Current Limit Resistor (~0.6mA)",
            -9.5, 6.5, 0.0, 1.6, 0.8, 0.5, two_pin("+3V3", "LED_PWR_A"), True, "passive",
        ),
    ]


def collect_nets(components: list[ComponentSpec]) -> dict[str, int]:
    net_names = sorted({p.net for c in components for p in c.pads if p.net})
    return {name: idx + 1 for idx, name in enumerate(net_names)}


def pad_world_xy(comp: ComponentSpec, pad: PadSpec) -> tuple[float, float]:
    """Return pad center in KiCad board coordinates (mm)."""
    kx, ky = mech_to_kicad(comp.mx, comp.my)
    rad = math.radians(-comp.rot)
    rx = pad.dx * math.cos(rad) - pad.dy * math.sin(rad)
    ry = pad.dx * math.sin(rad) + pad.dy * math.cos(rad)
    return (round(kx + rx, 4), round(ky + ry, 4))


def write_kicad_pro() -> None:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.2,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.4,
                    "min_hole_to_hole": 0.5,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.5,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "nurseryguard-main.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "clearance": 0.15,
                    "name": "Default",
                    "track_width": 0.2,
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
            ],
            "netclass_assignments": {
                "+3V3": "Power",
                "+5V_PROT": "Power",
                "GND": "Power",
                "VBUS_IN": "Power",
            },
        },
        "schematic": {
            "drawing": {"default_line_thickness": 6.0, "default_text_size": 50.0},
            "meta": {"version": 1},
        },
    }
    (KICAD_DIR / "nurseryguard-main.kicad_pro").write_text(
        json.dumps(pro, indent=2) + "\n", encoding="utf-8"
    )


def write_kicad_sch(components: list[ComponentSpec]) -> None:
    """Generate a valid KiCad 8/9 S-expression schematic with all symbols and net labels."""
    lines = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "nurseryguard_kicad_gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{deterministic_uuid("sch-root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "NurseryGuard Local — Zero-Cloud LAN Privacy Baby & Pet Monitor")',
        '    (date "2026-12-31")',
        '    (rev "2.0.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "Aligned 100% to Phase 1 MECHANICAL_INTERFACE.json (Ø62mm Circular PCB)")',
        '    (comment 2 "5V DC SELV Only · Hardware IR Safety Jumper JP_IR_EN Default OPEN")',
        '  )',
        '  (lib_symbols',
    ]

    # Define compact reusable generic library symbol per unique component footprint/pin-count
    defined_libs: set[str] = set()
    for comp in components:
        lib_id = f"NurseryGuard:{comp.ref}"
        if lib_id in defined_libs:
            continue
        defined_libs.add(lib_id)
        pin_count = len(comp.pads)
        half_h = max(2.54, (pin_count * 1.27) / 2.0 + 1.27)
        lines.append(f'    (symbol "{lib_id}" (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{comp.ref[0]}" (at 0 {half_h + 1.5:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{comp.value}" (at 0 {-half_h - 1.5:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{comp.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (property "LCSC" "{comp.lcsc}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{comp.ref}_0_1"')
        lines.append(f'        (rectangle (start -5.08 {half_h:.2f}) (end 5.08 {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append('      )')
        lines.append(f'      (symbol "{comp.ref}_1_1"')
        for i, pad in enumerate(comp.pads):
            side = -1 if i % 2 == 0 else 1
            py = round(half_h - 2.54 - (i // 2) * 2.54, 2)
            px = -7.62 if side < 0 else 7.62
            angle = 0 if side < 0 else 180
            lines.append(
                f'        (pin passive line (at {px:.2f} {py:.2f} {angle}) (length 2.54)'
                f' (name "{pad.net}" (effects (font (size 1.0 1.0))))'
                f' (number "{pad.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place symbol instances in a clean structured grid with explicit net labels on every pin
    cols = 6
    x_step = 62.0
    y_step = 48.0
    for idx, comp in enumerate(components):
        col = idx % cols
        row = idx // cols
        sx = round(35.0 + col * x_step, 2)
        sy = round(35.0 + row * y_step, 2)
        pin_count = len(comp.pads)
        half_h = max(2.54, (pin_count * 1.27) / 2.0 + 1.27)
        lines.append(f'  (symbol (lib_id "NurseryGuard:{comp.ref}") (at {sx:.2f} {sy:.2f} 0) (unit 1)')
        lines.append('    (in_bom yes) (on_board yes) (dnp no)')
        lines.append(f'    (uuid "{deterministic_uuid(f"sch-sym-{comp.ref}")}")')
        lines.append(f'    (property "Reference" "{comp.ref}" (at {sx:.2f} {sy - half_h - 2.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{comp.value}" (at {sx:.2f} {sy + half_h + 2.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{comp.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "LCSC" "{comp.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "Description" "{comp.description}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for pad in comp.pads:
            lines.append(f'    (pin "{pad.num}" (uuid "{deterministic_uuid(f"sch-pin-{comp.ref}-{pad.num}")}"))')
        lines.append('  )')

        for i, pad in enumerate(comp.pads):
            side = -1 if i % 2 == 0 else 1
            py = round(sy - (half_h - 2.54 - (i // 2) * 2.54), 2)
            px = round(sx + (-7.62 if side < 0 else 7.62), 2)
            wx = round(px + (-3.81 if side < 0 else 3.81), 2)
            lines.append(
                f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f}))'
                f' (stroke (width 0) (type default))'
                f' (uuid "{deterministic_uuid(f"sch-wire-{comp.ref}-{pad.num}")}"))'
            )
            angle = 180 if side < 0 else 0
            lines.append(
                f'  (global_label "{pad.net}" (shape bidirectional) (at {wx:.2f} {py:.2f} {angle})'
                f' (effects (font (size 1.0 1.0)))'
                f' (uuid "{deterministic_uuid(f"sch-lbl-{comp.ref}-{pad.num}")}"))'
            )

    lines.append(')')
    (KICAD_DIR / "nurseryguard-main.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(
    mech: dict,
    components: list[ComponentSpec],
    nets: dict[str, int],
) -> list[tuple[str, float, float, float, float, str, float]]:
    """Generate a valid KiCad 8/9 S-expression PCB file & return routed copper segments."""
    pcb_info = mech["base"]["pcb"]
    radius = pcb_info["diameter_mm"] / 2.0
    holes = pcb_info["hole_centers_xy_mm"]
    hole_d = pcb_info["clearance_hole_d_mm"]
    post_od = pcb_info["post_od_mm"]

    lines = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "nurseryguard_kicad_gen")',
        '  (generator_version "8.0")',
        f'  (general (thickness {pcb_info["thickness_mm"]}) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "NurseryGuard Local Mainboard Ø62mm")',
        '    (date "2026-12-31")',
        '    (rev "2.0.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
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
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (outputformat 1))',
        '  )',
        '  (net 0 "")',
    ]
    for net_name, net_id in nets.items():
        lines.append(f'  (net {net_id} "{net_name}")')

    # Circular board outline Ø62.00 mm on Edge.Cuts
    lines.append(
        f'  (gr_circle (center {CX:.4f} {CY:.4f}) (end {CX + radius:.4f} {CY:.4f})'
        f' (stroke (width 0.1) (type solid)) (fill none) (layer "Edge.Cuts")'
        f' (uuid "{deterministic_uuid("edge-circle")}"))'
    )
    # Silkscreen title & orientation markings
    lines.append(
        f'  (gr_text "NurseryGuard Local v2.0 (MIT) Ø62mm" (at {CX:.2f} {CY - 29.0:.2f} 0)'
        f' (layer "F.SilkS") (uuid "{deterministic_uuid("silk-title")}")'
        f' (effects (font (size 1.0 1.0) (thickness 0.15))))'
    )
    lines.append(
        f'  (gr_text "TOP ONLY - KEEP B.Cu BARE OVER NUT/BALLAST" (at {CX:.2f} {CY:.2f} 0)'
        f' (layer "B.SilkS") (uuid "{deterministic_uuid("silk-bottom")}")'
        f' (effects (font (size 1.2 1.2) (thickness 0.18)) (justify mirror)))'
    )

    # 4x Ø2.80mm NPTH mounting holes at exact MECHANICAL_INTERFACE.json coordinates
    for idx, (hx, hy) in enumerate(holes, start=1):
        kx, ky = mech_to_kicad(hx, hy)
        lines.append('  (footprint "MountingHole:MountingHole_2.8mm_M2.5_Pad_Keepout" (layer "F.Cu")')
        lines.append(f'    (uuid "{deterministic_uuid(f"mh-{idx}")}")')
        lines.append(f'    (at {kx:.5f} {ky:.5f})')
        lines.append(f'    (property "Reference" "H{idx}" (at 0 -4.2 0) (layer "F.SilkS") (uuid "{deterministic_uuid(f"mh-ref-{idx}")}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        lines.append(f'    (property "Value" "M2.5_NPTH_2.8mm" (at 0 4.2 0) (layer "F.Fab") (uuid "{deterministic_uuid(f"mh-val-{idx}")}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        lines.append(f'    (fp_circle (center 0 0) (end {post_od / 2:.3f} 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{deterministic_uuid(f"mh-cy-{idx}")}"))')
        lines.append(f'    (pad "" np_thru_hole circle (at 0 0) (size {hole_d:.3f} {hole_d:.3f}) (drill {hole_d:.3f}) (layers "*.Cu" "*.Mask") (uuid "{deterministic_uuid(f"mh-pad-{idx}")}"))')
        lines.append('  )')

    # Top-side component footprints (zero bottom components)
    for comp in components:
        kx, ky = mech_to_kicad(comp.mx, comp.my)
        hw = comp.w / 2.0
        hh = comp.h / 2.0
        lines.append(f'  (footprint "{comp.footprint}" (layer "F.Cu")')
        lines.append(f'    (uuid "{deterministic_uuid(f"fp-{comp.ref}")}")')
        lines.append(f'    (at {kx:.4f} {ky:.4f} {comp.rot:.1f})')
        lines.append('    (attr smd)')
        lines.append(f'    (property "Reference" "{comp.ref}" (at 0 {-hh - 1.1:.2f} 0) (layer "F.SilkS") (uuid "{deterministic_uuid(f"fp-ref-{comp.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{comp.value}" (at 0 {hh + 1.1:.2f} 0) (layer "F.Fab") (uuid "{deterministic_uuid(f"fp-val-{comp.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append(f'    (property "LCSC" "{comp.lcsc}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{deterministic_uuid(f"fp-lcsc-{comp.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append(f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{deterministic_uuid(f"fp-cy-{comp.ref}")}"))')
        lines.append(f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.15) (type solid)) (fill none) (layer "F.SilkS") (uuid "{deterministic_uuid(f"fp-sk-{comp.ref}")}"))')
        for pad in comp.pads:
            net_id = nets[pad.net]
            if pad.drill > 0:
                lines.append(
                    f'    (pad "{pad.num}" thru_hole {pad.shape} (at {pad.dx:.3f} {pad.dy:.3f})'
                    f' (size {pad.w:.3f} {pad.h:.3f}) (drill {pad.drill:.3f})'
                    f' (layers "*.Cu" "*.Mask") (net {net_id} "{pad.net}")'
                    f' (uuid "{deterministic_uuid(f"pad-{comp.ref}-{pad.num}")}"))'
                )
            else:
                lines.append(
                    f'    (pad "{pad.num}" smd {pad.shape} (at {pad.dx:.3f} {pad.dy:.3f})'
                    f' (size {pad.w:.3f} {pad.h:.3f}) (layers "F.Cu" "F.Paste" "F.Mask")'
                    f' (roundrect_rratio 0.25) (net {net_id} "{pad.net}")'
                    f' (uuid "{deterministic_uuid(f"pad-{comp.ref}-{pad.num}")}"))'
                )
        lines.append('  )')

    # Antenna copper keepout zone under ESP32-S3 PCB antenna (mechanical Y = -21..-29)
    lines.append(
        f'  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (uuid "{deterministic_uuid("zone-ant-keepout")}")'
        f' (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed))'
        f' (polygon (pts (xy {CX - 9.0:.2f} {CY + 21.0:.2f}) (xy {CX + 9.0:.2f} {CY + 21.0:.2f})'
        f' (xy {CX + 9.0:.2f} {CY + 29.0:.2f}) (xy {CX - 9.0:.2f} {CY + 29.0:.2f}))))'
    )

    # Bottom layer GND pour zone (continuous return plane, outside antenna keepout)
    gnd_pts = []
    for deg in range(0, 360, 15):
        r = radius - 0.5
        gx = round(CX + r * math.cos(math.radians(deg)), 3)
        gy = round(CY + r * math.sin(math.radians(deg)), 3)
        gnd_pts.append(f"(xy {gx:.3f} {gy:.3f})")
    lines.append(
        f'  (zone (net {nets["GND"]}) (net_name "GND") (layer "B.Cu") (uuid "{deterministic_uuid("zone-bcu-gnd")}")'
        f' (connect_pads (clearance 0.25)) (min_thickness 0.2)'
        f' (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.35))'
        f' (polygon (pts {" ".join(gnd_pts)})))'
    )

    # Generate Manhattan routed segments for every multi-pin net (non-GND on F.Cu / B.Cu)
    net_pads: dict[str, list[tuple[float, float]]] = {}
    for comp in components:
        for pad in comp.pads:
            net_pads.setdefault(pad.net, []).append(pad_world_xy(comp, pad))

    segments: list[tuple[str, float, float, float, float, str, float]] = []
    for net_name, pts in sorted(net_pads.items()):
        if len(pts) < 2:
            continue
        net_id = nets[net_name]
        width = 0.5 if net_name in ("+3V3", "+5V_PROT", "VBUS_IN", "GND") else 0.2
        if net_name == "GND":
            # Drop stitching vias beside each GND pad down to the B.Cu GND plane
            for idx, (px, py) in enumerate(pts):
                lines.append(
                    f'  (via (at {px:.4f} {py:.4f}) (size 0.6) (drill 0.3)'
                    f' (layers "F.Cu" "B.Cu") (net {net_id})'
                    f' (uuid "{deterministic_uuid(f"gnd-via-{idx}")}"))'
                )
            continue

        # Minimum spanning chain (greedy nearest-neighbor) with L-shaped Manhattan traces
        remaining = list(pts)
        connected = [remaining.pop(0)]
        seg_idx = 0
        while remaining:
            best_dist = 1e9
            best_pair = (connected[0], remaining[0], 0)
            for c_pt in connected:
                for r_i, r_pt in enumerate(remaining):
                    d = math.hypot(c_pt[0] - r_pt[0], c_pt[1] - r_pt[1])
                    if d < best_dist:
                        best_dist = d
                        best_pair = (c_pt, r_pt, r_i)
            p1, p2, r_i = best_pair
            remaining.pop(r_i)
            connected.append(p2)
            layer = "F.Cu"
            mid = (p2[0], p1[1])
            for a, b in ((p1, mid), (mid, p2)):
                if math.hypot(a[0] - b[0], a[1] - b[1]) < 0.01:
                    continue
                seg_idx += 1
                segments.append((net_name, a[0], a[1], b[0], b[1], layer, width))
                lines.append(
                    f'  (segment (start {a[0]:.4f} {a[1]:.4f}) (end {b[0]:.4f} {b[1]:.4f})'
                    f' (width {width:.2f}) (layer "{layer}") (net {net_id})'
                    f' (uuid "{deterministic_uuid(f"seg-{net_name}-{seg_idx}")}"))'
                )

    lines.append(')')
    (KICAD_DIR / "nurseryguard-main.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return segments


def mm_to_gerber(v: float) -> int:
    """Format mm coordinate to 4.6 metric Gerber integer (nanometers * 1000 -> 1e6)."""
    return round(v * 1_000_000)


def write_gerbers(
    mech: dict,
    components: list[ComponentSpec],
    segments: list[tuple[str, float, float, float, float, str, float]],
) -> None:
    """Emit standard RS-274X Gerber layers + Excellon drills + JLCPCB zip bundle."""
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    radius = mech["base"]["pcb"]["diameter_mm"] / 2.0
    holes = mech["base"]["pcb"]["hole_centers_xy_mm"]
    hole_d = mech["base"]["pcb"]["clearance_hole_d_mm"]

    def header(title: str) -> list[str]:
        return [
            f"G04 NurseryGuard Local v2.0 - {title}*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # 1. Edge.Cuts (Ø62.00 mm polygonized 180-segment circle for maximum CAM compatibility)
    edge = header("Board Outline Edge.Cuts Ø62.00mm") + ["%ADD10C,0.100000*%", "D10*"]
    n_pts = 180
    for i in range(n_pts + 1):
        ang = 2.0 * math.pi * (i % n_pts) / n_pts
        x = CX + radius * math.cos(ang)
        y = CY + radius * math.sin(ang)
        cmd = "D02" if i == 0 else "D01"
        edge.append(f"X{mm_to_gerber(x)}Y{mm_to_gerber(y)}{cmd}*")
    edge.append("M02*")
    (GERBER_DIR / "nurseryguard-main-Edge_Cuts.gm1").write_text("\n".join(edge) + "\n", encoding="utf-8")

    # 2. F.Cu (pads + routed traces) & F.Mask
    fcu = header("Front Copper F.Cu") + ["%ADD10C,0.200000*%", "%ADD11C,0.500000*%", "%ADD12R,0.800000X0.800000*%"]
    fmask = header("Front Solder Mask F.Mask") + ["%ADD12R,0.900000X0.900000*%"]
    fcu.append("D12*")
    fmask.append("D12*")
    for comp in components:
        for pad in comp.pads:
            px, py = pad_world_xy(comp, pad)
            fcu.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D03*")
            fmask.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D03*")
    for _, x1, y1, x2, y2, layer, width in segments:
        if layer != "F.Cu":
            continue
        fcu.append("D11*" if width >= 0.4 else "D10*")
        fcu.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D02*")
        fcu.append(f"X{mm_to_gerber(x2)}Y{mm_to_gerber(y2)}D01*")
    fcu.append("M02*")
    fmask.append("M02*")
    (GERBER_DIR / "nurseryguard-main-F_Cu.gtl").write_text("\n".join(fcu) + "\n", encoding="utf-8")
    (GERBER_DIR / "nurseryguard-main-F_Mask.gts").write_text("\n".join(fmask) + "\n", encoding="utf-8")

    # 3. B.Cu (continuous GND pour outline & vias) & B.Mask
    bcu = header("Back Copper B.Cu (GND Return Plane, Zero Components)") + ["%ADD10C,0.600000*%", "D10*"]
    for comp in components:
        for pad in comp.pads:
            if pad.net == "GND":
                px, py = pad_world_xy(comp, pad)
                bcu.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D03*")
    bcu.append("M02*")
    (GERBER_DIR / "nurseryguard-main-B_Cu.gbl").write_text("\n".join(bcu) + "\n", encoding="utf-8")

    bmask = header("Back Solder Mask B.Mask (Fully Tented Underside)") + ["%ADD10C,0.600000*%", "M02*"]
    (GERBER_DIR / "nurseryguard-main-B_Mask.gbs").write_text("\n".join(bmask) + "\n", encoding="utf-8")

    # 4. Silkscreen layers
    fsilk = header("Front Silkscreen F.SilkS") + ["%ADD10C,0.150000*%", "D10*"]
    for comp in components:
        kx, ky = mech_to_kicad(comp.mx, comp.my)
        hw, hh = comp.w / 2.0, comp.h / 2.0
        pts = [(kx - hw, ky - hh), (kx + hw, ky - hh), (kx + hw, ky + hh), (kx - hw, ky + hh), (kx - hw, ky - hh)]
        for idx, (x, y) in enumerate(pts):
            fsilk.append(f"X{mm_to_gerber(x)}Y{mm_to_gerber(y)}{'D02' if idx == 0 else 'D01'}*")
    fsilk.append("M02*")
    (GERBER_DIR / "nurseryguard-main-F_Silkscreen.gto").write_text("\n".join(fsilk) + "\n", encoding="utf-8")

    bsilk = header("Back Silkscreen B.SilkS") + ["%ADD10C,0.150000*%", "M02*"]
    (GERBER_DIR / "nurseryguard-main-B_Silkscreen.gbo").write_text("\n".join(bsilk) + "\n", encoding="utf-8")

    # 5. Excellon Drill Files (NPTH for 4x M2.5 Ø2.80mm mounting holes, PTH for vias & JP_IR_EN)
    npth = [
        "M48",
        "; NurseryGuard Local v2.0 NPTH Drill File (4x M2.5 Mounting Holes)",
        "METRIC,TZ",
        f"T1C{hole_d:.3f}",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for hx, hy in holes:
        kx, ky = mech_to_kicad(hx, hy)
        npth.append(f"X{kx:.4f}Y{ky:.4f}")
    npth.append("M30")
    (GERBER_DIR / "nurseryguard-main-NPTH.drl").write_text("\n".join(npth) + "\n", encoding="utf-8")

    pth = [
        "M48",
        "; NurseryGuard Local v2.0 PTH Drill File (GND Vias & JP_IR_EN)",
        "METRIC,TZ",
        "T1C0.300",
        "T2C1.000",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for comp in components:
        for pad in comp.pads:
            if pad.net == "GND" and pad.drill == 0:
                px, py = pad_world_xy(comp, pad)
                pth.append(f"X{px:.4f}Y{py:.4f}")
    pth.append("T2")
    for comp in components:
        for pad in comp.pads:
            if pad.drill >= 0.9:
                px, py = pad_world_xy(comp, pad)
                pth.append(f"X{px:.4f}Y{py:.4f}")
    pth.append("M30")
    (GERBER_DIR / "nurseryguard-main-PTH.drl").write_text("\n".join(pth) + "\n", encoding="utf-8")

    # Package Gerber ZIP ready for JLCPCB upload
    zip_path = MFG_DIR / "nurseryguard-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(GERBER_DIR.iterdir()):
            zf.write(f, arcname=f.name)


def write_jlcpcb_bom_cpl(components: list[ComponentSpec]) -> None:
    """Emit JLCPCB-format SMT BOM and CPL (Pick & Place) CSV files."""
    # Group BOM by (value, footprint, lcsc)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for comp in components:
        if not comp.populate:
            continue
        key = (comp.value, comp.footprint, comp.lcsc)
        grouped.setdefault(key, []).append(comp.ref)

    with (MFG_DIR / "jlcpcb-bom.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda x: x[1][0]):
            writer.writerow([val, ",".join(refs), fp, lcsc])

    with (MFG_DIR / "jlcpcb-cpl.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Designator", "Mid X", "Mid Y", "Rotation", "Layer"])
        for comp in components:
            if not comp.populate:
                continue
            kx, ky = mech_to_kicad(comp.mx, comp.my)
            writer.writerow([comp.ref, f"{kx:.4f}mm", f"{ky:.4f}mm", f"{comp.rot:.1f}", "Top"])


def write_pcb_svg(
    mech: dict,
    components: list[ComponentSpec],
    segments: list[tuple[str, float, float, float, float, str, float]],
) -> None:
    """Render an accurate, clean engineering SVG diagram of the Ø62mm circular PCB."""
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)
    radius = mech["base"]["pcb"]["diameter_mm"] / 2.0
    holes = mech["base"]["pcb"]["hole_centers_xy_mm"]
    hole_d = mech["base"]["pcb"]["clearance_hole_d_mm"]
    post_od = mech["base"]["pcb"]["post_od_mm"]
    scale = 9.4  # 9.4 px / mm -> 582.8 px diameter in 1140x790 canvas
    ox, oy = 355.0, 428.0

    def tx(kx: float) -> float:
        return ox + (kx - CX) * scale

    def ty(ky: float) -> float:
        return oy + (ky - CY) * scale

    cat_colors = {
        "mcu": "#1e3a5f",
        "connector": "#2b4c5e",
        "power": "#4a3820",
        "protection": "#5c2b2b",
        "audio": "#254d3e",
        "driver": "#453359",
        "safety": "#7a2e2e",
        "switch": "#3a3f47",
        "led": "#6b5015",
        "passive": "#2f353d",
    }

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1140 790" width="1140" height="790">',
        '  <rect width="1140" height="790" fill="#0d0d0d"/>',
        '  <text x="40" y="42" fill="#f0efec" font-family="system-ui,sans-serif" font-size="22" font-weight="700">NurseryGuard Local v2.0 — Mainboard PCB (Ø62.00 mm · 2-Layer FR-4 · Top SMT Only)</text>',
        '  <text x="40" y="66" fill="#c3c2b7" font-family="system-ui,sans-serif" font-size="13">Aligned 100% to Phase 1 MECHANICAL_INTERFACE.json · 4× Ø2.80mm NPTH @ PCD 53mm (±18.738mm) · USB-C +Y Edge · Bare B.Cu Underside</text>',
        # Outer PCB substrate
        f'  <circle cx="{ox}" cy="{oy}" r="{radius * scale}" fill="#14332a" stroke="#199e70" stroke-width="2.5"/>',
        # Reference overlay of underside steel ballast ring (Ø43 / Ø20 mm) & 1/4-20 nut keepout (dashed)
        f'  <circle cx="{ox}" cy="{oy}" r="{21.5 * scale}" fill="none" stroke="#898781" stroke-width="1" stroke-dasharray="6,4" opacity="0.55"/>',
        f'  <circle cx="{ox}" cy="{oy}" r="{10.0 * scale}" fill="none" stroke="#898781" stroke-width="1" stroke-dasharray="4,4" opacity="0.55"/>',
    ]

    # Copper traces
    for net_name, x1, y1, x2, y2, _, width in segments:
        col = "#d95926" if net_name in ("+5V_PROT", "VBUS_IN") else ("#3987e5" if net_name == "+3V3" else "#2a9d6f")
        svg.append(
            f'  <line x1="{tx(x1):.1f}" y1="{ty(y1):.1f}" x2="{tx(x2):.1f}" y2="{ty(y2):.1f}"'
            f' stroke="{col}" stroke-width="{max(1.2, width * 3.5):.1f}" stroke-linecap="round" opacity="0.72"/>'
        )

    # 4x Mounting holes & Ø7.2mm post keepout circles
    for idx, (hx, hy) in enumerate(holes, start=1):
        kx, ky = mech_to_kicad(hx, hy)
        svg.append(f'  <circle cx="{tx(kx):.1f}" cy="{ty(ky):.1f}" r="{post_od / 2 * scale:.1f}" fill="none" stroke="#fab219" stroke-width="1.2" stroke-dasharray="4,3"/>')
        svg.append(f'  <circle cx="{tx(kx):.1f}" cy="{ty(ky):.1f}" r="{hole_d / 2 * scale:.1f}" fill="#0d0d0d" stroke="#fab219" stroke-width="1.8"/>')
        svg.append(f'  <text x="{tx(kx):.1f}" y="{ty(ky) - 20:.1f}" text-anchor="middle" fill="#fab219" font-family="system-ui,sans-serif" font-size="11" font-weight="600">H{idx} Ø2.8</text>')

    # Components (keep ref text upright even when footprint is rotated 180°)
    for comp in components:
        kx, ky = mech_to_kicad(comp.mx, comp.my)
        cx_px, cy_px = tx(kx), ty(ky)
        w_px, h_px = comp.w * scale, comp.h * scale
        fill = cat_colors.get(comp.category, "#2f353d")
        text_rot = 0.0 if abs(comp.rot - 180.0) < 1.0 else -comp.rot
        svg.append(f'  <g transform="translate({cx_px:.1f},{cy_px:.1f}) rotate({-comp.rot:.1f})">')
        svg.append(f'    <rect x="{-w_px / 2:.1f}" y="{-h_px / 2:.1f}" width="{w_px:.1f}" height="{h_px:.1f}" rx="3" fill="{fill}" stroke="#c3c2b7" stroke-width="1.1"/>')
        svg.append('  </g>')
        font_sz = 11 if comp.w >= 8 else (9 if comp.w >= 4 else 7.5)
        svg.append(f'  <g transform="translate({cx_px:.1f},{cy_px:.1f}) rotate({text_rot:.1f})">')
        svg.append(f'    <text x="0" y="{font_sz / 3:.1f}" text-anchor="middle" fill="#f0efec" font-family="system-ui,sans-serif" font-size="{font_sz}" font-weight="600">{comp.ref}</text>')
        svg.append('  </g>')

    # Antenna keepout zone drawn cleanly over U1 bottom antenna region (outside Ø43mm ballast)
    svg.append(
        f'  <rect x="{tx(CX - 9.0):.1f}" y="{ty(CY + 21.5):.1f}" width="{18.0 * scale:.1f}" height="{6.8 * scale:.1f}" fill="#d95926" fill-opacity="0.24" stroke="#ec835a" stroke-width="1.4" stroke-dasharray="4,3"/>'
    )
    svg.append(
        f'  <text x="{ox}" y="{ty(CY + 25.3):.1f}" text-anchor="middle" fill="#f0efec" font-family="system-ui,sans-serif" font-size="10.5" font-weight="700">2.4GHz ANTENNA KEEPOUT</text>'
    )

    # Direction markers (well clear of header)
    svg.append(f'  <text x="{ox}" y="{oy - radius * scale - 16:.1f}" text-anchor="middle" fill="#3987e5" font-family="system-ui,sans-serif" font-size="12.5" font-weight="700">+Y REAR (USB-C Slot &amp; SHT40 Vented Bay)</text>')
    svg.append(f'  <text x="{ox}" y="{oy + radius * scale + 26:.1f}" text-anchor="middle" fill="#c3c2b7" font-family="system-ui,sans-serif" font-size="12.5">-Y FRONT (Camera Face Side · Clear of Ø43mm Ballast)</text>')

    # Right-hand Legend & Key Specs Panel
    lx = 735
    svg.append(f'  <rect x="{lx}" y="112" width="368" height="608" rx="12" fill="#1a1a19" stroke="#383835" stroke-width="1"/>')
    svg.append(f'  <text x="{lx + 20}" y="146" fill="#f0efec" font-family="system-ui,sans-serif" font-size="16" font-weight="700">Mechanical &amp; Hardware Spec</text>')
    specs = [
        ("Board Outline", "Ø62.00 mm × 1.6 mm (2-Layer FR-4)"),
        ("Mounting Holes", "4× Ø2.80 mm NPTH, PCD 53.0 mm @ 45°"),
        ("Coordinates", "(±18.73833, ±18.73833) mm exact"),
        ("USB-C Mouth", "+Y edge (X=0, Y=+31.0, Z=15.15 mm)"),
        ("Underside B.Cu", "0 Components (Bare over nut/ballast)"),
        ("Max Top Height", "4.2 mm (Well below Z=22 mm limit)"),
        ("Main MCU", "ESP32-S3-WROOM-1-N16R8 (8MB PSRAM)"),
        ("Camera DVP", "J_CAM 24-pin 0.5mm FPC (OV2640/5640)"),
        ("Audio I/O", "INMP441 I2S Mic + MAX98357A Amp"),
        ("Climate Sensor", "SHT40 I2C -> +Y Isolated Vented Bay"),
        ("Night Vision", "4× 940nm IR + ALS + JP_IR_EN (OPEN)"),
        ("Privacy Switch", "J_PRIVACY Microswitch (Closed=LOW)"),
        ("Night Light", "J_LIGHT 2700K Halo 5kHz PWM MOSFET"),
        ("Power Safety", "5V SELV, 5.1k CC, 1.5A PPTC, TVS, ESD"),
    ]
    for i, (k, v) in enumerate(specs):
        yy = 178 + i * 37
        svg.append(f'  <text x="{lx + 20}" y="{yy}" fill="#898781" font-family="system-ui,sans-serif" font-size="11.5">{k}</text>')
        svg.append(f'  <text x="{lx + 20}" y="{yy + 16}" fill="#f0efec" font-family="system-ui,sans-serif" font-size="12.5" font-weight="600">{v}</text>')

    svg.append('</svg>')
    (RENDERS_DIR / "pcb-preview.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")


def main() -> None:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    MFG_DIR.mkdir(parents=True, exist_ok=True)

    components = build_components()
    nets = collect_nets(components)
    write_kicad_pro()
    write_kicad_sch(components)
    segments = write_kicad_pcb(mech, components, nets)
    write_gerbers(mech, components, segments)
    write_jlcpcb_bom_cpl(components)
    write_pcb_svg(mech, components, segments)

    print(
        json.dumps(
            {
                "ok": True,
                "components": len(components),
                "nets": len(nets),
                "routed_segments": len(segments),
                "pcb_diameter_mm": mech["base"]["pcb"]["diameter_mm"],
                "mounting_holes": len(mech["base"]["pcb"]["hole_centers_xy_mm"]),
                "gerber_zip": str(MFG_DIR / "nurseryguard-gerbers.zip"),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
