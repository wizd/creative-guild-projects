#!/usr/bin/env python3
"""
QuadMic USB — Phase 2 KiCad 8/9 4-Layer PCB, Gerber, Excellon & JLCPCB Generator + Verifier
Strictly aligned to Phase 1 MECHANICAL_INTERFACE.json (36.0 x 100.0 x 1.6 mm upright board).

MIT License — Copyright (c) 2026 Creative Guild Contributors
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
MECH_PATH = ROOT.parent / "mechanical" / "MECHANICAL_INTERFACE.json"
FAB_DIR = ROOT / "fabrication"
GERBER_DIR = FAB_DIR / "gerbers"


def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"quadmic-usb.creative-guild.{seed}"))


@dataclass
class PadDef:
    num: str
    x: float  # local mm
    y: float  # local mm
    w: float
    h: float
    drill: float = 0.0  # 0 = SMD, >0 = THT
    net: str = ""
    shape: str = "rect"


@dataclass
class CompDef:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float  # board mm (0..36)
    y: float  # board mm (0..100)
    rot: float = 0.0
    layer: str = "F.Cu"  # F.Cu or B.Cu
    body_w: float = 2.0
    body_h: float = 1.2
    zone: str = "digital"  # analog | digital | io | mechanical
    description: str = ""
    pads: list[PadDef] = field(default_factory=list)


@dataclass
class TraceDef:
    net: str
    layer: str
    width: float
    points: list[tuple[float, float]]


@dataclass
class ViaDef:
    net: str
    x: float
    y: float
    size: float = 0.6
    drill: float = 0.3


def make_0603_pads(net1: str, net2: str) -> list[PadDef]:
    return [
        PadDef("1", -0.8, 0.0, 0.8, 0.95, 0.0, net1, "roundrect"),
        PadDef("2", 0.8, 0.0, 0.8, 0.95, 0.0, net2, "roundrect"),
    ]


def make_soic8_pads(nets: list[str]) -> list[PadDef]:
    assert len(nets) == 8
    pads = []
    for i in range(4):
        pads.append(PadDef(str(i + 1), -2.7, -1.905 + i * 1.27, 1.55, 0.6, 0.0, nets[i], "roundrect"))
    for i in range(4):
        pads.append(PadDef(str(8 - i), 2.7, -1.905 + i * 1.27, 1.55, 0.6, 0.0, nets[7 - i], "roundrect"))
    return pads


def make_sot23_5_pads(nets: list[str]) -> list[PadDef]:
    assert len(nets) == 5
    return [
        PadDef("1", -1.1, -0.95, 1.0, 0.6, 0.0, nets[0], "roundrect"),
        PadDef("2", -1.1, 0.0, 1.0, 0.6, 0.0, nets[1], "roundrect"),
        PadDef("3", -1.1, 0.95, 1.0, 0.6, 0.0, nets[2], "roundrect"),
        PadDef("4", 1.1, 0.95, 1.0, 0.6, 0.0, nets[3], "roundrect"),
        PadDef("5", 1.1, -0.95, 1.0, 0.6, 0.0, nets[4], "roundrect"),
    ]


def make_sot23_6_pads(nets: list[str]) -> list[PadDef]:
    assert len(nets) == 6
    return [
        PadDef("1", -1.1, -0.95, 1.0, 0.55, 0.0, nets[0], "roundrect"),
        PadDef("2", -1.1, 0.0, 1.0, 0.55, 0.0, nets[1], "roundrect"),
        PadDef("3", -1.1, 0.95, 1.0, 0.55, 0.0, nets[2], "roundrect"),
        PadDef("4", 1.1, 0.95, 1.0, 0.55, 0.0, nets[3], "roundrect"),
        PadDef("5", 1.1, 0.0, 1.0, 0.55, 0.0, nets[4], "roundrect"),
        PadDef("6", 1.1, -0.95, 1.0, 0.55, 0.0, nets[5], "roundrect"),
    ]


def make_tssop_pads(count: int, nets: list[str], pitch: float = 0.65, row_x: float = 2.9) -> list[PadDef]:
    assert len(nets) == count and count % 2 == 0
    half = count // 2
    pads = []
    y0 = -((half - 1) * pitch) / 2.0
    for i in range(half):
        pads.append(PadDef(str(i + 1), -row_x, y0 + i * pitch, 1.35, 0.4, 0.0, nets[i], "roundrect"))
    for i in range(half):
        pads.append(PadDef(str(count - i), row_x, y0 + i * pitch, 1.35, 0.4, 0.0, nets[count - 1 - i], "roundrect"))
    return pads


def make_qfn16_pads(nets: list[str]) -> list[PadDef]:
    assert len(nets) == 17  # 16 perimeter + EP
    pads = []
    offs = [-0.75, -0.25, 0.25, 0.75]
    # Left 1..4
    for i, oy in enumerate(offs):
        pads.append(PadDef(str(i + 1), -1.45, oy, 0.75, 0.28, 0.0, nets[i], "roundrect"))
    # Bottom 5..8
    for i, ox in enumerate(offs):
        pads.append(PadDef(str(i + 5), ox, 1.45, 0.28, 0.75, 0.0, nets[i + 4], "roundrect"))
    # Right 9..12
    for i, oy in enumerate(reversed(offs)):
        pads.append(PadDef(str(i + 9), 1.45, oy, 0.75, 0.28, 0.0, nets[i + 8], "roundrect"))
    # Top 13..16
    for i, ox in enumerate(reversed(offs)):
        pads.append(PadDef(str(i + 13), ox, -1.45, 0.28, 0.75, 0.0, nets[i + 12], "roundrect"))
    # Thermal pad 17
    pads.append(PadDef("17", 0.0, 0.0, 1.6, 1.6, 0.0, nets[16], "rect"))
    return pads


def make_header_pads(nets: list[str], pitch: float = 1.25) -> list[PadDef]:
    n = len(nets)
    x0 = -((n - 1) * pitch) / 2.0
    return [
        PadDef(str(i + 1), x0 + i * pitch, 0.0, 0.75, 1.6, 0.0, nets[i], "roundrect")
        for i in range(n)
    ]


def make_esp32s3_pads() -> list[PadDef]:
    """Simplified mechanical/electrical footprint for ESP32-S3-WROOM-1-N16R8 (18x25.5 mm)."""
    left_nets = [
        "DGND", "+3V3_D", "ESP_EN", "I2S_MIC_SCK", "I2S_MIC_WS", "I2S_MIC_SD",
        "I2S_ADC_MCK", "I2S_ADC_BCK", "I2S_ADC_WS", "I2S_ADC_DOUT",
        "I2S_DAC_BCK", "I2S_DAC_WS", "I2S_DAC_DIN", "DGND",
    ]
    bottom_nets = [
        "HP_SHDN", "LED_PWR_EN", "ENC_A", "ENC_B", "ENC_SW",
        "TTP_MUTE_INT", "RGB_DIN", "MIC_MODE_SEL", "DGND",
    ]
    right_nets = [
        "DGND", "USB_DN_MCU", "USB_DP_MCU", "UART_TX", "UART_RX",
        "BOOT_BTN", "DGND", "DGND", "DGND", "DGND", "DGND", "DGND", "DGND", "DGND",
    ]
    pads = []
    # Left edge (pins 1..14)
    for i, net in enumerate(left_nets):
        pads.append(PadDef(str(i + 1), -8.5, -5.5 + i * 1.27, 1.5, 0.85, 0.0, net, "roundrect"))
    # Bottom edge (pins 15..23)
    for i, net in enumerate(bottom_nets):
        pads.append(PadDef(str(15 + i), -5.08 + i * 1.27, 11.75, 0.85, 1.5, 0.0, net, "roundrect"))
    # Right edge (pins 24..37)
    for i, net in enumerate(right_nets):
        pads.append(PadDef(str(24 + i), 8.5, 11.01 - i * 1.27, 1.5, 0.85, 0.0, net, "roundrect"))
    # Ground thermal pad 41
    pads.append(PadDef("41", 0.0, 2.0, 5.0, 5.0, 0.0, "DGND", "rect"))
    return pads


def build_design() -> tuple[dict, list[CompDef], list[TraceDef], list[ViaDef]]:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    pcb_w = float(mech["pcb"]["width_mm"])  # 36.0
    pcb_h = float(mech["pcb"]["height_mm"])  # 100.0
    holes_ll = mech["pcb"]["hole_centres_from_lower_left"] if "hole_centres_from_lower_left" in mech["pcb"] else mech["pcb"]["mounting"]["hole_centres_from_lower_left"]
    hole_dia = float(mech["pcb"]["mounting"]["clearance_diameter"])  # 2.3
    standoff_od = float(mech["pcb"]["mounting"]["standoff_od"])  # 4.2

    # Rear I/O coordinates transformed from Frame M (X in [-18,18], Z in [22,122]) to KiCad (x = X+18, y = 122-Z)
    usbc_x = 18.0 + float(mech["microphone"]["rear_io"]["usb_c"]["axis_point"][0])  # 25.5
    usbc_y = 122.0 - float(mech["microphone"]["rear_io"]["usb_c"]["axis_point"][2])  # 93.0
    hp_x = 18.0 + float(mech["microphone"]["rear_io"]["headphones"]["axis_point"][0])  # 10.5
    hp_y = 122.0 - float(mech["microphone"]["rear_io"]["headphones"]["axis_point"][2])  # 93.0

    comps: list[CompDef] = []

    # 4x M2 Mounting Holes (NPTH 2.3 mm)
    for idx, (hx, hy) in enumerate(holes_ll, start=1):
        comps.append(CompDef(
            ref=f"H{idx}",
            value="M2_Mount_2.3mm",
            footprint="MountingHole:MountingHole_2.3mm_M2",
            lcsc="",
            x=float(hx),
            y=float(hy),
            rot=0.0,
            layer="F.Cu",
            body_w=standoff_od,
            body_h=standoff_od,
            zone="mechanical",
            description="M2 mounting clearance hole (OD 4.2mm standoff keepout)",
            pads=[PadDef("1", 0.0, 0.0, hole_dia, hole_dia, hole_dia, "", "circle")],
        ))

    # --- TOP EDGE INTERFACES (y = 6..10 mm) ---
    comps.append(CompDef(
        ref="J1", value="MIC_ELECTRET_4P", footprint="Connector_JST:JST_GH_SM04B-GHS-TB_1x04_P1.25mm",
        lcsc="C160404", x=11.0, y=7.5, rot=0.0, layer="F.Cu", body_w=6.2, body_h=3.6, zone="analog",
        description="25mm/16mm Electret Capsule Header (OPA1656 Path A)",
        pads=make_header_pads(["MIC_BIAS", "MIC_IN_P", "MIC_IN_N", "AGND"]),
    ))
    comps.append(CompDef(
        ref="J2", value="MEMS_V02_I2S_6P", footprint="Connector_JST:JST_GH_SM06B-GHS-TB_1x06_P1.25mm",
        lcsc="C160406", x=22.5, y=7.5, rot=0.0, layer="F.Cu", body_w=8.8, body_h=3.6, zone="analog",
        description="Dual ICS-43434/INMP441 V02 MEMS Array Daughterboard Header (Cardioid/Omni)",
        pads=make_header_pads(["+3V3_A", "AGND", "I2S_MIC_SCK", "I2S_MIC_WS", "I2S_MIC_SD", "MIC_MODE_SEL"]),
    ))
    comps.append(CompDef(
        ref="J3", value="TOP_CROWN_RGB_TOUCH_5P", footprint="Connector_JST:JST_GH_SM05B-GHS-TB_1x05_P1.25mm",
        lcsc="C160405", x=26.5, y=13.5, rot=0.0, layer="B.Cu", body_w=7.5, body_h=3.6, zone="digital",
        description="Top Crown 12x WS2812B-2020 RGB Ring + M16 Capacitive Electrode Harness",
        pads=make_header_pads(["+5V_LED", "DGND", "RGB_DIN_R", "TOUCH_PAD", "+3V3_D"]),
    ))

    # --- ANALOG FRONT-END ZONE (y = 12..36 mm, AGND) ---
    comps.append(CompDef(
        ref="U1", value="OPA1656IDR", footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        lcsc="C2682552", x=14.0, y=18.5, rot=0.0, layer="F.Cu", body_w=6.8, body_h=5.2, zone="analog",
        description="Ultra-low-noise 2.9nV/rtHz Dual JFET Audio Preamp & Sidetone Buffer",
        pads=make_soic8_pads(["PRE_OUT_L", "PRE_INV_L", "MIC_AC_P", "AGND", "VREF_1V65", "PRE_INV_R", "PRE_OUT_R", "+3V3_A"]),
    ))
    comps.append(CompDef(
        ref="U2", value="PCM1808PW", footprint="Package_SO:TSSOP-14_4.4x5.0mm_P0.65mm",
        lcsc="C110443", x=24.5, y=23.5, rot=0.0, layer="F.Cu", body_w=7.4, body_h=5.4, zone="analog",
        description="24-bit 48kHz 99dB SNR Stereo Audio I2S ADC",
        pads=make_tssop_pads(14, [
            "VREF_1V65", "AGND", "+5V_A", "+3V3_D", "DGND", "I2S_ADC_MCK", "I2S_ADC_WS",
            "I2S_ADC_BCK", "I2S_ADC_DOUT", "AGND", "AGND", "+3V3_D", "ADC_IN_L", "ADC_IN_R",
        ]),
    ))
    comps.append(CompDef(
        ref="U4", value="LP5907MFX-3.3", footprint="Package_TO_SOT_SMD:SOT-23-5",
        lcsc="C80670", x=7.5, y=29.0, rot=0.0, layer="F.Cu", body_w=3.2, body_h=3.0, zone="analog",
        description="Ultra-low-noise 6.5uVrms 3.3V Analog LDO (+3V3_A)",
        pads=make_sot23_5_pads(["+5V_A", "AGND", "+5V_A", "AGND", "+3V3_A"]),
    ))
    comps.append(CompDef(
        ref="U11", value="TTP223-BA6", footprint="Package_TO_SOT_SMD:SOT-23-6",
        lcsc="C80757", x=7.5, y=14.5, rot=0.0, layer="B.Cu", body_w=3.2, body_h=3.0, zone="digital",
        description="Capacitive Tap-to-Mute Touch Sensor IC for M16 Top Dish",
        pads=make_sot23_6_pads(["TTP_MUTE_INT", "DGND", "TOUCH_PAD", "DGND", "+3V3_D", "DGND"]),
    ))

    # Analog passives (well spaced on F.Cu / B.Cu)
    analog_passives = [
        ("R10", "2.2k 0.1%", "C25879", 7.0, 13.5, "F.Cu", "+3V3_A", "MIC_BIAS", "Electret capsule bias resistor"),
        ("R11", "10k 0.1%", "C25804", 7.0, 17.0, "F.Cu", "PRE_INV_L", "VREF_1V65", "Preamp ChA feedback low"),
        ("R12", "47k 0.1%", "C25819", 7.0, 20.5, "F.Cu", "PRE_INV_L", "PRE_OUT_L", "Preamp ChA gain set (~15dB)"),
        ("R13", "10k 0.1%", "C25804", 7.0, 24.0, "F.Cu", "+3V3_A", "VREF_1V65", "Analog mid-rail divider top"),
        ("R14", "10k 0.1%", "C25804", 13.5, 25.0, "F.Cu", "VREF_1V65", "AGND", "Analog mid-rail divider bottom"),
        ("R15", "1k 0.1%", "C21190", 19.0, 16.0, "F.Cu", "PRE_OUT_L", "ADC_IN_L", "ADC anti-alias series R L"),
        ("R16", "1k 0.1%", "C21190", 19.0, 19.5, "F.Cu", "PRE_OUT_R", "ADC_IN_R", "ADC anti-alias series R R"),
        ("R17", "10k 0.1%", "C25804", 19.0, 12.5, "F.Cu", "PRE_INV_R", "PRE_OUT_R", "Unity sidetone buffer R"),
        ("R18", "0R Kelvin", "C21189", 10.5, 11.5, "F.Cu", "MIC_IN_N", "AGND", "Capsule negative Kelvin return to AGND"),
        ("R19", "100k 0.1%", "C25803", 19.0, 29.0, "F.Cu", "MIC_AC_P", "VREF_1V65", "OPA1656 non-inverting DC bias resistor"),
        ("C10", "10uF X7R", "C19702", 14.0, 12.5, "F.Cu", "MIC_IN_P", "MIC_AC_P", "Mic AC coupling cap"),
        ("C11", "10uF X7R", "C19702", 14.0, 28.5, "F.Cu", "VREF_1V65", "AGND", "Mid-rail bypass cap"),
        ("C12", "100nF X7R", "C14663", 14.0, 31.5, "F.Cu", "+3V3_A", "AGND", "OPA1656 supply decoupling"),
        ("C13", "10uF X7R", "C19702", 7.5, 33.5, "F.Cu", "+3V3_A", "AGND", "LP5907 output cap"),
        ("C14", "1nF NP0", "C1588", 24.5, 16.5, "F.Cu", "ADC_IN_L", "AGND", "ADC L anti-alias filter cap"),
        ("C15", "1nF NP0", "C1588", 29.5, 16.5, "F.Cu", "ADC_IN_R", "AGND", "ADC R anti-alias filter cap"),
        ("C16", "10uF X7R", "C19702", 31.0, 23.5, "F.Cu", "+5V_A", "AGND", "PCM1808 5V analog bulk cap"),
        ("C17", "100nF X7R", "C14663", 31.0, 27.0, "F.Cu", "+3V3_D", "DGND", "PCM1808 3.3V digital decoupling"),
        ("C30", "10pF NP0", "C1644", 13.0, 14.5, "B.Cu", "TOUCH_PAD", "DGND", "TTP223 sensitivity tuning cap"),
        ("FB1", "120R@100MHz", "C1017", 18.0, 34.5, "F.Cu", "+5V_PROT", "+5V_A", "Analog 5V rail ferrite isolator"),
        ("R_NT1", "0R_NetTie", "C21189", 24.5, 34.5, "F.Cu", "AGND", "DGND", "Single-point AGND/DGND star ground bridge"),
    ]
    for ref, val, lcsc, cx, cy, lay, n1, n2, desc in analog_passives:
        comps.append(CompDef(
            ref=ref, value=val, footprint="Resistor_SMD:R_0603_1608Metric" if ref.startswith(("R", "F")) else "Capacitor_SMD:C_0603_1608Metric",
            lcsc=lcsc, x=cx, y=cy, rot=0.0, layer=lay, body_w=2.4, body_h=1.4, zone="analog" if "AGND" in (n1, n2) else "digital",
            description=desc, pads=make_0603_pads(n1, n2),
        ))

    # --- DIGITAL MCU ZONE (y = 39..72 mm, DGND) ---
    comps.append(CompDef(
        ref="U5", value="ESP32-S3-WROOM-1-N16R8", footprint="RF_Module:ESP32-S3-WROOM-1",
        lcsc="C2913202", x=18.5, y=53.5, rot=0.0, layer="F.Cu", body_w=18.0, body_h=25.5, zone="digital",
        description="ESP32-S3 Dual-Core MCU with Native USB-OTG (UAC1 48kHz/24-bit + CDC) & RMT",
        pads=make_esp32s3_pads(),
    ))
    comps.append(CompDef(
        ref="U6", value="AP2112K-3.3TRG1", footprint="Package_TO_SOT_SMD:SOT-23-5",
        lcsc="C51118", x=5.5, y=64.0, rot=0.0, layer="F.Cu", body_w=3.2, body_h=3.0, zone="digital",
        description="600mA 3.3V Digital LDO (+3V3_D) for ESP32-S3",
        pads=make_sot23_5_pads(["+5V_PROT", "DGND", "+5V_PROT", "DGND", "+3V3_D"]),
    ))
    comps.append(CompDef(
        ref="SW1", value="BOOT", footprint="Button_Switch_SMD:SW_SPST_PTS810",
        lcsc="C318884", x=5.5, y=44.0, rot=0.0, layer="F.Cu", body_w=4.2, body_h=3.2, zone="digital",
        description="ESP32-S3 DFU/Boot Tactile Switch",
        pads=[PadDef("1", -1.6, 0.0, 1.0, 1.2, 0.0, "BOOT_BTN", "roundrect"), PadDef("2", 1.6, 0.0, 1.0, 1.2, 0.0, "DGND", "roundrect")],
    ))
    comps.append(CompDef(
        ref="SW2", value="RESET", footprint="Button_Switch_SMD:SW_SPST_PTS810",
        lcsc="C318884", x=5.5, y=50.5, rot=0.0, layer="F.Cu", body_w=4.2, body_h=3.2, zone="digital",
        description="ESP32-S3 Reset Switch",
        pads=[PadDef("1", -1.6, 0.0, 1.0, 1.2, 0.0, "ESP_EN", "roundrect"), PadDef("2", 1.6, 0.0, 1.0, 1.2, 0.0, "DGND", "roundrect")],
    ))
    comps.append(CompDef(
        ref="Q1", value="AO3401A", footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc="C15127", x=31.0, y=44.0, rot=0.0, layer="F.Cu", body_w=3.0, body_h=2.8, zone="digital",
        description="P-MOSFET high-side LED power gate (keeps pre-enumeration current < 100mA)",
        pads=[
            PadDef("1", -0.95, 1.0, 0.8, 0.9, 0.0, "LED_PWR_EN", "roundrect"),
            PadDef("2", 0.95, 1.0, 0.8, 0.9, 0.0, "+5V_PROT", "roundrect"),
            PadDef("3", 0.0, -1.0, 0.8, 0.9, 0.0, "+5V_LED", "roundrect"),
        ],
    ))

    digital_passives = [
        ("R20", "22R 1%", "C23345", 31.0, 52.0, "F.Cu", "USB_DP_ESD", "USB_DP_MCU", "USB D+ series termination"),
        ("R21", "22R 1%", "C23345", 31.0, 55.5, "F.Cu", "USB_DN_ESD", "USB_DN_MCU", "USB D- series termination"),
        ("R22", "10k 1%", "C25804", 5.5, 55.5, "F.Cu", "+3V3_D", "ESP_EN", "ESP32-S3 EN pull-up"),
        ("R23", "10k 1%", "C25804", 31.0, 48.0, "F.Cu", "+5V_PROT", "LED_PWR_EN", "LED gate pull-up (default OFF pre-enum)"),
        ("R25", "330R 1%", "C23138", 31.0, 38.5, "F.Cu", "RGB_DIN", "RGB_DIN_R", "WS2812B data series protection"),
        ("C20", "1uF X7R", "C15849", 5.5, 59.0, "F.Cu", "ESP_EN", "DGND", "ESP32-S3 power-on reset RC cap"),
        ("C21", "10uF X7R", "C19702", 5.5, 69.0, "F.Cu", "+3V3_D", "DGND", "Digital 3.3V bulk decoupling"),
        ("C22", "100nF X7R", "C14663", 11.0, 69.0, "F.Cu", "+3V3_D", "DGND", "ESP32-S3 HF decoupling"),
        ("C25", "22uF X5R", "C59461", 31.0, 60.0, "F.Cu", "+5V_LED", "DGND", "12-LED RGB ring local reservoir"),
    ]
    for ref, val, lcsc, cx, cy, lay, n1, n2, desc in digital_passives:
        comps.append(CompDef(
            ref=ref, value=val, footprint="Resistor_SMD:R_0603_1608Metric" if ref.startswith("R") else "Capacitor_SMD:C_0603_1608Metric",
            lcsc=lcsc, x=cx, y=cy, rot=0.0, layer=lay, body_w=2.4, body_h=1.4, zone="digital",
            description=desc, pads=make_0603_pads(n1, n2),
        ))

    # --- ZERO-LATENCY HEADPHONE MONITOR, DAC & USB-C PROTECTION (y = 73..97 mm) ---
    comps.append(CompDef(
        ref="U8", value="PCM5102APWR", footprint="Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
        lcsc="C528781", x=18.0, y=75.0, rot=0.0, layer="F.Cu", body_w=7.4, body_h=6.8, zone="analog",
        description="24-bit 112dB SNR Stereo I2S DAC for USB playback + zero-latency monitor",
        pads=make_tssop_pads(20, [
            "CP_VDD", "CAPP", "AGND", "CAPM", "VNEG", "DAC_OUT_L", "DAC_OUT_R", "+3V3_A", "AGND", "AGND",
            "AGND", "I2S_DAC_BCK", "I2S_DAC_DIN", "I2S_DAC_WS", "DGND", "DGND", "+3V3_D", "DGND", "DGND", "+3V3_D",
        ]),
    ))
    comps.append(CompDef(
        ref="U7", value="MAX97220AETE+T", footprint="Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm",
        lcsc="C2687733", x=9.5, y=82.0, rot=0.0, layer="F.Cu", body_w=3.6, body_h=3.6, zone="analog",
        description="DirectDrive Capless Stereo Headphone Amp (Zero-Latency 3.5mm Monitor)",
        pads=make_qfn16_pads([
            "HP_IN_L", "HP_IN_R", "AGND", "HP_OUT_L", "HP_OUT_R", "HP_SHDN", "AGND", "+3V3_A",
            "+3V3_A", "HP_C1P", "AGND", "HP_C1N", "HP_PVSS", "AGND", "HP_FB_L", "HP_FB_R", "AGND",
        ]),
    ))
    comps.append(CompDef(
        ref="U9", value="SY6280AAC", footprint="Package_TO_SOT_SMD:SOT-23-5",
        lcsc="C173262", x=29.0, y=76.0, rot=0.0, layer="F.Cu", body_w=3.2, body_h=3.0, zone="io",
        description="5V USB Current-Limit Power Switch (450mA cap, SELV safety)",
        pads=make_sot23_5_pads(["+5V_PROT", "DGND", "ILIM_SET", "+5V_USB", "+5V_USB"]),
    ))
    comps.append(CompDef(
        ref="U10", value="USBLC6-2SC6", footprint="Package_TO_SOT_SMD:SOT-23-6",
        lcsc="C7519", x=28.0, y=84.5, rot=0.0, layer="F.Cu", body_w=3.2, body_h=3.0, zone="io",
        description="USB 2.0 Low-Capacitance ESD Protection (+/-15kV)",
        pads=make_sot23_6_pads(["USB_DP_RAW", "DGND", "USB_DN_RAW", "USB_DN_ESD", "+5V_USB", "USB_DP_ESD"]),
    ))

    # Rear-aligned I/O Headers on B.Cu (100% locked to MECHANICAL_INTERFACE.json!)
    comps.append(CompDef(
        ref="J4", value="USBC_REAR_IO_6P", footprint="Connector_JST:JST_GH_SM06B-GHS-TB_1x06_P1.25mm",
        lcsc="C160406", x=usbc_x, y=usbc_y, rot=0.0, layer="B.Cu", body_w=8.8, body_h=3.6, zone="io",
        description="Rear USB-C Panel Nose Harness Header aligned to M=(+7.5, 0, 29)",
        pads=make_header_pads(["+5V_USB", "USB_DP_RAW", "USB_DN_RAW", "USB_CC1", "USB_CC2", "DGND"]),
    ))
    comps.append(CompDef(
        ref="J5", value="TRS_35MM_HP_4P", footprint="Connector_JST:JST_GH_SM04B-GHS-TB_1x04_P1.25mm",
        lcsc="C160404", x=hp_x, y=hp_y, rot=0.0, layer="B.Cu", body_w=6.2, body_h=3.6, zone="io",
        description="Rear 3.5mm Stereo TRS Headphone Monitor Header aligned to M=(-7.5, 0, 29)",
        pads=make_header_pads(["HP_OUT_L", "HP_OUT_R", "AGND", "AGND"]),
    ))
    comps.append(CompDef(
        ref="J6", value="GAIN_ENCODER_M06_5P", footprint="Connector_JST:JST_GH_SM05B-GHS-TB_1x05_P1.25mm",
        lcsc="C160405", x=18.0, y=96.0, rot=0.0, layer="F.Cu", body_w=7.5, body_h=3.6, zone="io",
        description="Bottom M06 Gain Rotary Encoder Header (EC11 quadrature + push)",
        pads=make_header_pads(["ENC_A", "ENC_B", "ENC_SW", "+3V3_D", "DGND"]),
    ))

    io_passives = [
        ("R1", "5.1k 1%", "C23186", 24.5, 89.0, "F.Cu", "USB_CC1", "DGND", "USB-C CC1 5V sink pulldown (no PD)"),
        ("R2", "5.1k 1%", "C23186", 30.0, 89.0, "F.Cu", "USB_CC2", "DGND", "USB-C CC2 5V sink pulldown (no PD)"),
        ("R3", "15k 1%", "C22809", 29.0, 71.0, "F.Cu", "ILIM_SET", "DGND", "SY6280 450mA current limit resistor"),
        ("R30", "10k 1%", "C25804", 14.5, 82.0, "F.Cu", "DAC_OUT_L", "HP_IN_L", "DAC-to-MAX97220 summing R L"),
        ("R31", "10k 1%", "C25804", 14.5, 85.5, "F.Cu", "DAC_OUT_R", "HP_IN_R", "DAC-to-MAX97220 summing R R"),
        ("R32", "22k 1%", "C23352", 4.5, 77.0, "F.Cu", "PRE_OUT_R", "HP_IN_L", "Analog zero-latency sidetone mix L"),
        ("R33", "22k 1%", "C23352", 4.5, 80.5, "F.Cu", "PRE_OUT_R", "HP_IN_R", "Analog zero-latency sidetone mix R"),
        ("R34", "10k 1%", "C25804", 4.5, 84.0, "F.Cu", "HP_OUT_L", "HP_FB_L", "MAX97220 feedback L"),
        ("R35", "10k 1%", "C25804", 4.5, 87.5, "F.Cu", "HP_OUT_R", "HP_FB_R", "MAX97220 feedback R"),
        ("C31", "1uF X7R", "C15849", 9.5, 75.5, "F.Cu", "HP_C1P", "HP_C1N", "MAX97220 charge-pump flying cap"),
        ("C32", "1uF X7R", "C15849", 9.5, 88.0, "F.Cu", "HP_PVSS", "AGND", "MAX97220 negative rail reservoir"),
        ("C33", "2.2uF X7R", "C23630", 19.5, 83.5, "F.Cu", "CAPP", "CAPM", "PCM5102A charge-pump flying cap"),
        ("C34", "2.2uF X7R", "C23630", 19.5, 87.0, "F.Cu", "VNEG", "AGND", "PCM5102A negative rail cap"),
        ("C35", "10uF X7R", "C19702", 24.5, 80.0, "F.Cu", "+5V_USB", "DGND", "USB VBUS input bulk cap"),
        ("R40", "10k 1%", "C25804", 13.0, 91.5, "F.Cu", "ENC_A", "+3V3_D", "Encoder A pull-up"),
        ("R41", "10k 1%", "C25804", 18.0, 91.5, "F.Cu", "ENC_B", "+3V3_D", "Encoder B pull-up"),
    ]
    for ref, val, lcsc, cx, cy, lay, n1, n2, desc in io_passives:
        comps.append(CompDef(
            ref=ref, value=val, footprint="Resistor_SMD:R_0603_1608Metric" if ref.startswith("R") else "Capacitor_SMD:C_0603_1608Metric",
            lcsc=lcsc, x=cx, y=cy, rot=0.0, layer=lay, body_w=2.4, body_h=1.4,
            zone="analog" if "HP_" in n1 or "DAC_" in n1 or "PRE_" in n1 else "io",
            description=desc, pads=make_0603_pads(n1, n2),
        ))

    # Build pad coordinate lookup per net to route clean Manhattan traces automatically
    net_pads: dict[str, list[tuple[float, float, str, str]]] = {}
    for c in comps:
        for p in c.pads:
            if not p.net:
                continue
            rad = math.radians(c.rot)
            gx = c.x + p.x * math.cos(rad) - p.y * math.sin(rad)
            gy = c.y + p.x * math.sin(rad) + p.y * math.cos(rad)
            net_pads.setdefault(p.net, []).append((round(gx, 3), round(gy, 3), c.layer, f"{c.ref}.{p.num}"))

    # Power & ground nets use In1.Cu (AGND/DGND planes) and In2.Cu (+3V3_A, +3V3_D, +5V_PROT, +5V_USB)
    plane_nets = {"AGND", "DGND", "+3V3_A", "+3V3_D", "+5V_PROT", "+5V_USB"}
    power_widths = {"+5V_LED": 0.4, "+5V_A": 0.35, "VREF_1V65": 0.25}

    traces: list[TraceDef] = []
    vias: list[ViaDef] = []

    for net, pts in sorted(net_pads.items()):
        if net in plane_nets:
            # Drop stitching via near each SMD pad to internal plane
            for idx, (gx, gy, lay, _tag) in enumerate(pts):
                vx = min(max(round(gx + (0.6 if idx % 2 == 0 else -0.6), 3), 2.0), pcb_w - 2.0)
                vy = min(max(round(gy + 0.6, 3), 2.0), pcb_h - 2.0)
                vias.append(ViaDef(net=net, x=vx, y=vy))
                traces.append(TraceDef(net=net, layer=lay, width=0.25, points=[(gx, gy), (vx, vy)]))
            continue

        # Minimum spanning tree (Prim's) for signal & local power nets
        if len(pts) < 2:
            continue
        remaining = list(range(1, len(pts)))
        connected = [0]
        w = power_widths.get(net, 0.20 if net.startswith("USB_") else 0.18)
        while remaining:
            best = None
            for i in connected:
                for j in remaining:
                    d = math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1])
                    if best is None or d < best[0]:
                        best = (d, i, j)
            _, i, j = best
            x1, y1, l1, _ = pts[i]
            x2, y2, l2, _ = pts[j]
            mid_x, mid_y = x2, y1
            if l1 == l2:
                traces.append(TraceDef(net=net, layer=l1, width=w, points=[(x1, y1), (mid_x, mid_y), (x2, y2)]))
            else:
                vias.append(ViaDef(net=net, x=mid_x, y=mid_y))
                traces.append(TraceDef(net=net, layer=l1, width=w, points=[(x1, y1), (mid_x, mid_y)]))
                traces.append(TraceDef(net=net, layer=l2, width=w, points=[(mid_x, mid_y), (x2, y2)]))
            connected.append(j)
            remaining.remove(j)

    meta = {
        "pcb_w": pcb_w,
        "pcb_h": pcb_h,
        "thickness_mm": float(mech["pcb"]["thickness_mm"]),
        "holes_ll": holes_ll,
        "hole_dia": hole_dia,
        "standoff_od": standoff_od,
        "usbc_xy": [usbc_x, usbc_y],
        "hp_xy": [hp_x, hp_y],
    }
    return meta, comps, traces, vias


def write_kicad_pro(path: Path) -> None:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2},
                "rules": {
                    "min_clearance": 0.127,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_track_width": 0.127,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.45,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "quadmic-usb.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "name": "Default",
                    "clearance": 0.15,
                    "track_width": 0.18,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "name": "Power",
                    "clearance": 0.2,
                    "track_width": 0.35,
                    "via_diameter": 0.65,
                    "via_drill": 0.3,
                },
                {
                    "name": "USB_Diff90",
                    "clearance": 0.15,
                    "diff_pair_gap": 0.15,
                    "diff_pair_width": 0.20,
                    "track_width": 0.20,
                    "via_diameter": 0.55,
                    "via_drill": 0.3,
                },
            ]
        },
        "schematic": {
            "drawing": {"default_line_thickness": 6.0},
            "meta": {"version": 1},
        },
    }
    path.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_lib_tables(root: Path) -> None:
    (root / "sym-lib-table").write_text("(sym_lib_table\n  (version 7)\n)\n", encoding="utf-8")
    (root / "fp-lib-table").write_text("(fp_lib_table\n  (version 7)\n)\n", encoding="utf-8")


def write_kicad_sch(path: Path, comps: list[CompDef]) -> None:
    lines = [
        "(kicad_sch",
        "  (version 20231120)",
        "  (generator \"quadmic-eda-gen\")",
        "  (generator_version \"8.0\")",
        f"  (uuid \"{det_uuid('root_sch')}\")",
        "  (paper \"A3\")",
        "  (title_block",
        "    (title \"QuadMic USB — 4-Layer Low-Noise Studio USB-C Microphone Mainboard\")",
        "    (date \"2026-12-31\")",
        "    (rev \"R2.0\")",
        "    (company \"Creative Guild Contributors (MIT License)\")",
        "    (comment 1 \"36x100mm Upright PCB aligned to Phase 1 MECHANICAL_INTERFACE.json\")",
        "    (comment 2 \"OPA1656 + PCM1808 / Dual ICS-43434 + ESP32-S3 UAC1 + MAX97220 + TTP223 + 12x RGB\")",
        "  )",
        "  (lib_symbols",
    ]
    # Emit clean generic symbol definitions per unique pin count used
    pin_counts = sorted({len(c.pads) for c in comps if c.pads})
    for pc in pin_counts:
        sym_name = f"QuadMic:Generic_{pc}P"
        half = max(1, (pc + 1) // 2)
        h = max(2.54, half * 2.54)
        lines.extend([
            f"    (symbol \"{sym_name}\" (in_bom yes) (on_board yes)",
            "      (property \"Reference\" \"U\" (at 0 2.54 0) (effects (font (size 1.27 1.27))))",
            f"      (property \"Value\" \"{sym_name}\" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))",
            "      (property \"Footprint\" \"\" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))",
            "      (property \"Datasheet\" \"\" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))",
            f"      (symbol \"Generic_{pc}P_0_1\"",
            f"        (rectangle (start -5.08 {h:.2f}) (end 5.08 {-h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))",
            "      )",
            f"      (symbol \"Generic_{pc}P_1_1\"",
        ])
        for p in range(1, pc + 1):
            side_left = p <= half
            idx = (p - 1) if side_left else (p - 1 - half)
            py = round(h - 1.27 - idx * 2.54, 2)
            px = -7.62 if side_left else 7.62
            ang = 0 if side_left else 180
            lines.append(
                f"        (pin passive line (at {px:.2f} {py:.2f} {ang}) (length 2.54)"
                f" (name \"P{p}\" (effects (font (size 1.0 1.0))))"
                f" (number \"{p}\" (effects (font (size 1.0 1.0)))))"
            )
        lines.append("      )")
        lines.append("    )")
    lines.append("  )")

    # Place symbols in neat grid on A3 sheet with labeled net stubs on every pin
    col_x = 38.1
    row_y = 35.56
    for idx, c in enumerate(comps):
        if not c.pads:
            continue
        pc = len(c.pads)
        sym_name = f"QuadMic:Generic_{pc}P"
        sx = col_x + (idx % 6) * 58.42
        sy = row_y + (idx // 6) * 33.02
        half = max(1, (pc + 1) // 2)
        h = max(2.54, half * 2.54)
        lines.extend([
            f"  (symbol (lib_id \"{sym_name}\") (at {sx:.2f} {sy:.2f} 0) (unit 1)",
            "    (in_bom yes) (on_board yes) (dnp no)",
            f"    (uuid \"{det_uuid('sch_sym_' + c.ref)}\")",
            f"    (property \"Reference\" \"{c.ref}\" (at {sx:.2f} {sy - h - 2.0:.2f} 0) (effects (font (size 1.27 1.27))))",
            f"    (property \"Value\" \"{c.value}\" (at {sx:.2f} {sy + h + 2.0:.2f} 0) (effects (font (size 1.27 1.27))))",
            f"    (property \"Footprint\" \"{c.footprint}\" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))",
            f"    (property \"LCSC\" \"{c.lcsc}\" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))",
        ])
        for p in c.pads:
            lines.append(f"    (pin \"{p.num}\" (uuid \"{det_uuid(f'sch_pin_{c.ref}_{p.num}')}\"))")
        lines.append("  )")
        # Net labels attached to each pin coordinate
        for p_idx, p in enumerate(c.pads, start=1):
            if not p.net:
                continue
            side_left = p_idx <= half
            row_i = (p_idx - 1) if side_left else (p_idx - 1 - half)
            ly = round(sy - (h - 1.27 - row_i * 2.54), 2)
            lx = round(sx - 7.62 if side_left else sx + 7.62, 2)
            ang = 180 if side_left else 0
            lines.append(
                f"  (global_label \"{p.net}\" (shape passive) (at {lx:.2f} {ly:.2f} {ang})"
                f" (effects (font (size 1.0 1.0))) (uuid \"{det_uuid(f'gl_{c.ref}_{p.num}')}\"))"
            )

    lines.append("  (sheet_instances (path \"/\" (page \"1\")))")
    lines.append(")")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(path: Path, meta: dict, comps: list[CompDef], traces: list[TraceDef], vias: list[ViaDef]) -> None:
    pcb_w = meta["pcb_w"]
    pcb_h = meta["pcb_h"]
    all_nets = sorted({p.net for c in comps for p in c.pads if p.net})
    net_id = {"": 0}
    for i, n in enumerate(all_nets, start=1):
        net_id[n] = i

    lines = [
        "(kicad_pcb",
        "  (version 20240108)",
        "  (generator \"quadmic-eda-gen\")",
        "  (generator_version \"8.0\")",
        "  (general (thickness 1.6) (legacy_teardrops no))",
        "  (paper \"A4\")",
        "  (title_block",
        "    (title \"QuadMic USB 4-Layer Studio Microphone PCB\")",
        "    (date \"2026-12-31\")",
        "    (rev \"R2.0\")",
        "    (company \"Creative Guild Contributors (MIT)\")",
        "  )",
        "  (layers",
        "    (0 \"F.Cu\" signal)",
        "    (1 \"In1.Cu\" power \"GND_AGND_DGND\")",
        "    (2 \"In2.Cu\" power \"PWR_3V3A_3V3D_5V\")",
        "    (31 \"B.Cu\" signal)",
        "    (32 \"B.Adhes\" user \"B.Adhesive\")",
        "    (33 \"F.Adhes\" user \"F.Adhesive\")",
        "    (34 \"B.Paste\" user)",
        "    (35 \"F.Paste\" user)",
        "    (36 \"B.SilkS\" user \"B.Silkscreen\")",
        "    (37 \"F.SilkS\" user \"F.Silkscreen\")",
        "    (38 \"B.Mask\" user)",
        "    (39 \"F.Mask\" user)",
        "    (44 \"Edge.Cuts\" user)",
        "    (46 \"B.CrtYd\" user \"B.Courtyard\")",
        "    (47 \"F.CrtYd\" user \"F.Courtyard\")",
        "    (48 \"B.Fab\" user)",
        "    (49 \"F.Fab\" user)",
        "  )",
        "  (setup",
        "    (stackup",
        "      (layer \"F.SilkS\" (type \"Top Silk Screen\"))",
        "      (layer \"F.Paste\" (type \"Top Solder Paste\"))",
        "      (layer \"F.Mask\" (type \"Top Solder Mask\") (thickness 0.01))",
        "      (layer \"F.Cu\" (type \"copper\") (thickness 0.035))",
        "      (layer \"dielectric 1\" (type \"prepreg\") (thickness 0.21) (material \"FR4\") (epsilon_r 4.5))",
        "      (layer \"In1.Cu\" (type \"copper\") (thickness 0.0152))",
        "      (layer \"dielectric 2\" (type \"core\") (thickness 1.065) (material \"FR4\") (epsilon_r 4.5))",
        "      (layer \"In2.Cu\" (type \"copper\") (thickness 0.0152))",
        "      (layer \"dielectric 3\" (type \"prepreg\") (thickness 0.21) (material \"FR4\") (epsilon_r 4.5))",
        "      (layer \"B.Cu\" (type \"copper\") (thickness 0.035))",
        "      (layer \"B.Mask\" (type \"Bottom Solder Mask\") (thickness 0.01))",
        "      (layer \"B.Paste\" (type \"Bottom Solder Paste\"))",
        "      (layer \"B.SilkS\" (type \"Bottom Silk Screen\"))",
        "      (copper_finish \"ENIG-RoHS\")",
        "    )",
        "    (pad_to_mask_clearance 0.05)",
        "    (allow_soldermask_bridges_in_footprints no)",
        "  )",
        "  (net 0 \"\")",
    ]
    for n, nid in net_id.items():
        if nid > 0:
            lines.append(f"  (net {nid} \"{n}\")")

    # Board outline Edge.Cuts: exact 36.0 x 100.0 mm rectangle
    outline = [
        ((0.0, 0.0), (pcb_w, 0.0)),
        ((pcb_w, 0.0), (pcb_w, pcb_h)),
        ((pcb_w, pcb_h), (0.0, pcb_h)),
        ((0.0, pcb_h), (0.0, 0.0)),
    ]
    for idx, ((x1, y1), (x2, y2)) in enumerate(outline):
        lines.append(
            f"  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f})"
            f" (stroke (width 0.1) (type solid)) (layer \"Edge.Cuts\") (uuid \"{det_uuid(f'edge_{idx}')}\"))"
        )

    # Silkscreen project title & AGND/DGND isolation marker
    lines.append(
        f"  (gr_text \"QUADMIC USB R2.0 (36x100mm MIT)\" (at 18.0 2.0 0) (layer \"F.SilkS\")"
        f" (uuid \"{det_uuid('silk_title')}\") (effects (font (size 1.0 1.0) (thickness 0.15))))"
    )
    lines.append(
        f"  (gr_line (start 1.5 36.0) (end 34.5 36.0) (stroke (width 0.15) (type dash))"
        f" (layer \"F.SilkS\") (uuid \"{det_uuid('silk_split')}\"))"
    )

    # Footprints
    for c in comps:
        side = "F" if c.layer == "F.Cu" else "B"
        lines.extend([
            f"  (footprint \"{c.footprint}\"",
            f"    (layer \"{c.layer}\")",
            f"    (uuid \"{det_uuid('fp_' + c.ref)}\")",
            f"    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})",
            f"    (property \"Reference\" \"{c.ref}\" (at 0 {-c.body_h/2 - 1.0:.3f} 0) (layer \"{side}.SilkS\") (uuid \"{det_uuid('ref_' + c.ref)}\") (effects (font (size 0.8 0.8) (thickness 0.12))))",
            f"    (property \"Value\" \"{c.value}\" (at 0 {c.body_h/2 + 1.0:.3f} 0) (layer \"{side}.Fab\") (uuid \"{det_uuid('val_' + c.ref)}\") (effects (font (size 0.7 0.7) (thickness 0.12))))",
            f"    (fp_rect (start {-c.body_w/2:.3f} {-c.body_h/2:.3f}) (end {c.body_w/2:.3f} {c.body_h/2:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer \"{side}.CrtYd\") (uuid \"{det_uuid('crt_' + c.ref)}\"))",
        ])
        for p in c.pads:
            nid = net_id.get(p.net, 0)
            if p.drill > 0:
                ptype = "np_thru_hole" if not p.net else "thru_hole"
                layers = "*.Cu *.Mask"
                net_str = f" (net {nid} \"{p.net}\")" if nid else ""
                lines.append(
                    f"    (pad \"{p.num}\" {ptype} {p.shape} (at {p.x:.3f} {p.y:.3f}) (size {p.w:.3f} {p.h:.3f})"
                    f" (drill {p.drill:.3f}) (layers {layers}){net_str} (uuid \"{det_uuid(f'pad_{c.ref}_{p.num}')}\"))"
                )
            else:
                layers = f"\"{side}.Cu\" \"{side}.Paste\" \"{side}.Mask\""
                rr = " (roundrect_rratio 0.25)" if p.shape == "roundrect" else ""
                lines.append(
                    f"    (pad \"{p.num}\" smd {p.shape} (at {p.x:.3f} {p.y:.3f}) (size {p.w:.3f} {p.h:.3f})"
                    f" (layers {layers}){rr} (net {nid} \"{p.net}\") (uuid \"{det_uuid(f'pad_{c.ref}_{p.num}')}\"))"
                )
        lines.append("  )")

    # Copper traces
    seg_idx = 0
    for tr in traces:
        nid = net_id.get(tr.net, 0)
        for a, b in zip(tr.points, tr.points[1:]):
            if abs(a[0] - b[0]) < 1e-4 and abs(a[1] - b[1]) < 1e-4:
                continue
            seg_idx += 1
            lines.append(
                f"  (segment (start {a[0]:.3f} {a[1]:.3f}) (end {b[0]:.3f} {b[1]:.3f})"
                f" (width {tr.width:.3f}) (layer \"{tr.layer}\") (net {nid}) (uuid \"{det_uuid(f'seg_{seg_idx}')}\"))"
            )

    # Vias
    for idx, v in enumerate(vias, start=1):
        nid = net_id.get(v.net, 0)
        lines.append(
            f"  (via (at {v.x:.3f} {v.y:.3f}) (size {v.size:.3f}) (drill {v.drill:.3f})"
            f" (layers \"F.Cu\" \"B.Cu\") (net {nid}) (uuid \"{det_uuid(f'via_{idx}')}\"))"
        )

    # Internal 4-layer Split Ground (In1.Cu: AGND upper + HP, DGND middle/lower) & Power Planes (In2.Cu)
    zones = [
        ("AGND", "In1.Cu", [(0.5, 0.5), (35.5, 0.5), (35.5, 35.5), (0.5, 35.5)]),
        ("DGND", "In1.Cu", [(0.5, 36.2), (35.5, 36.2), (35.5, 99.5), (0.5, 99.5)]),
        ("+3V3_A", "In2.Cu", [(0.5, 0.5), (35.5, 0.5), (35.5, 35.5), (0.5, 35.5)]),
        ("+3V3_D", "In2.Cu", [(0.5, 36.2), (22.0, 36.2), (22.0, 99.5), (0.5, 99.5)]),
        ("+5V_PROT", "In2.Cu", [(22.6, 36.2), (35.5, 36.2), (35.5, 99.5), (22.6, 99.5)]),
    ]
    for z_idx, (znet, zlay, poly) in enumerate(zones):
        nid = net_id[znet]
        pts_str = " ".join(f"(xy {x:.3f} {y:.3f})" for x, y in poly)
        lines.extend([
            f"  (zone (net {nid}) (net_name \"{znet}\") (layer \"{zlay}\") (uuid \"{det_uuid(f'zone_{z_idx}')}\")",
            "    (hatch edge 0.5)",
            "    (connect_pads (clearance 0.2))",
            "    (min_thickness 0.2)",
            "    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))",
            f"    (polygon (pts {pts_str}))",
            f"    (filled_polygon (layer \"{zlay}\") (pts {pts_str}))",
            "  )",
        ])

    lines.append(")")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(val: float) -> int:
    return round(val * 1_000_000)


def write_gerbers_and_drills(meta: dict, comps: list[CompDef], traces: list[TraceDef], vias: list[ViaDef]) -> list[str]:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    pcb_w = meta["pcb_w"]
    pcb_h = meta["pcb_h"]
    files_written: list[str] = []

    def g_header(title: str, apertures: dict[int, str]) -> list[str]:
        hdr = [
            f"G04 QuadMic USB R2.0 — {title}*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]
        for code, spec in sorted(apertures.items()):
            hdr.append(f"%ADD{code}{spec}*%")
        return hdr

    # Note: Gerber Y-axis is +Y up; convert KiCad Y (top-down) via gy = pcb_h - y
    def ky(y: float) -> float:
        return pcb_h - y

    # 1. Edge_Cuts.gm1
    edge_lines = g_header("Board Outline 36.0x100.0mm (Edge.Cuts)", {10: "C,0.1000"})
    edge_lines.append("D10*")
    edge_lines.append(f"X{mm_to_gerber(0)}Y{mm_to_gerber(0)}D02*")
    edge_lines.append(f"X{mm_to_gerber(pcb_w)}Y{mm_to_gerber(0)}D01*")
    edge_lines.append(f"X{mm_to_gerber(pcb_w)}Y{mm_to_gerber(pcb_h)}D01*")
    edge_lines.append(f"X{mm_to_gerber(0)}Y{mm_to_gerber(pcb_h)}D01*")
    edge_lines.append(f"X{mm_to_gerber(0)}Y{mm_to_gerber(0)}D01*")
    edge_lines.append("M02*")
    p = GERBER_DIR / "quadmic-usb-Edge_Cuts.gm1"
    p.write_text("\n".join(edge_lines) + "\n", encoding="utf-8")
    files_written.append(p.name)

    # 2. Copper, Mask, Paste, Silk layers (F & B)
    for side, cu_ext, mask_ext, paste_ext, silk_ext in [
        ("F.Cu", "F_Cu.gtl", "F_Mask.gts", "F_Paste.gtp", "F_SilkS.gto"),
        ("B.Cu", "B_Cu.gbl", "B_Mask.gbs", "B_Paste.gbp", "B_SilkS.gbo"),
    ]:
        ap_map: dict[str, int] = {}
        ap_defs: dict[int, str] = {}
        next_d = 10

        def get_ap(spec: str, _map: dict[str, int] = ap_map, _defs: dict[int, str] = ap_defs) -> int:
            nonlocal next_d
            if spec not in _map:
                _map[spec] = next_d
                _defs[next_d] = spec
                next_d += 1
            return _map[spec]

        cu_body: list[str] = []
        mask_body: list[str] = []
        paste_body: list[str] = []
        silk_body: list[str] = []

        # Pads
        for c in comps:
            if c.layer != side:
                continue
            for pad in c.pads:
                if pad.drill > 0:
                    continue
                gx = c.x + pad.x
                gy = ky(c.y + pad.y)
                d_cu = get_ap(f"R,{pad.w:.4f}X{pad.h:.4f}")
                cu_body.append(f"D{d_cu}*")
                cu_body.append(f"X{mm_to_gerber(gx)}Y{mm_to_gerber(gy)}D03*")
                d_mk = get_ap(f"R,{pad.w + 0.1:.4f}X{pad.h + 0.1:.4f}")
                mask_body.append(f"D{d_mk}*")
                mask_body.append(f"X{mm_to_gerber(gx)}Y{mm_to_gerber(gy)}D03*")
                paste_body.append(f"D{d_cu}*")
                paste_body.append(f"X{mm_to_gerber(gx)}Y{mm_to_gerber(gy)}D03*")

            # Component silkscreen outline
            d_sk = get_ap("C,0.1200")
            x0, x1 = c.x - c.body_w / 2, c.x + c.body_w / 2
            y0, y1 = ky(c.y + c.body_h / 2), ky(c.y - c.body_h / 2)
            silk_body.extend([
                f"D{d_sk}*",
                f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y0)}D02*",
                f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y0)}D01*",
                f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D01*",
                f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y1)}D01*",
                f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y0)}D01*",
            ])

        # Traces & vias on copper
        for tr in traces:
            if tr.layer != side:
                continue
            d_tr = get_ap(f"C,{tr.width:.4f}")
            cu_body.append(f"D{d_tr}*")
            for idx, (tx, ty) in enumerate(tr.points):
                op = "D02" if idx == 0 else "D01"
                cu_body.append(f"X{mm_to_gerber(tx)}Y{mm_to_gerber(ky(ty))}{op}*")
        for v in vias:
            d_v = get_ap(f"C,{v.size:.4f}")
            cu_body.append(f"D{d_v}*")
            cu_body.append(f"X{mm_to_gerber(v.x)}Y{mm_to_gerber(ky(v.y))}D03*")

        for fname, title, body in [
            (f"quadmic-usb-{cu_ext}", f"Copper {side}", cu_body),
            (f"quadmic-usb-{mask_ext}", f"Soldermask {side}", mask_body),
            (f"quadmic-usb-{paste_ext}", f"Solderpaste {side}", paste_body),
            (f"quadmic-usb-{silk_ext}", f"Silkscreen {side}", silk_body),
        ]:
            content = g_header(title, ap_defs) + body + ["M02*"]
            outp = GERBER_DIR / fname
            outp.write_text("\n".join(content) + "\n", encoding="utf-8")
            files_written.append(fname)

    # 3. Internal planes In1_Cu.g1 (AGND/DGND) & In2_Cu.g2 (PWR)
    for fname, title, rects in [
        ("quadmic-usb-In1_Cu.g1", "Internal Ground Plane (AGND + DGND)", [
            (0.5, 0.5, 35.5, 35.5),
            (0.5, 36.2, 35.5, 99.5),
        ]),
        ("quadmic-usb-In2_Cu.g2", "Internal Power Plane (+3V3_A + +3V3_D + +5V_PROT)", [
            (0.5, 0.5, 35.5, 35.5),
            (0.5, 36.2, 22.0, 99.5),
            (22.6, 36.2, 35.5, 99.5),
        ]),
    ]:
        lines = g_header(title, {10: "C,0.2000"})
        for x0, y0, x1, y1 in rects:
            gy0, gy1 = ky(y1), ky(y0)
            lines.extend([
                "G36*",
                f"X{mm_to_gerber(x0)}Y{mm_to_gerber(gy0)}D02*",
                f"X{mm_to_gerber(x1)}Y{mm_to_gerber(gy0)}D01*",
                f"X{mm_to_gerber(x1)}Y{mm_to_gerber(gy1)}D01*",
                f"X{mm_to_gerber(x0)}Y{mm_to_gerber(gy1)}D01*",
                f"X{mm_to_gerber(x0)}Y{mm_to_gerber(gy0)}D01*",
                "G37*",
            ])
        lines.append("M02*")
        outp = GERBER_DIR / fname
        outp.write_text("\n".join(lines) + "\n", encoding="utf-8")
        files_written.append(fname)

    # 4. Excellon Drill Files (PTH vias + NPTH 4x M2 mounting holes)
    pth = [
        "M48",
        "; QuadMic USB R2.0 PTH Drill File",
        "FMAT,2",
        "METRIC,TZ",
        "T1C0.300",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for v in vias:
        pth.append(f"X{v.x:.3f}Y{ky(v.y):.3f}")
    pth.extend(["T0", "M30"])
    p_pth = GERBER_DIR / "quadmic-usb-PTH.drl"
    p_pth.write_text("\n".join(pth) + "\n", encoding="utf-8")
    files_written.append(p_pth.name)

    npth = [
        "M48",
        "; QuadMic USB R2.0 NPTH Mounting Holes (4x M2 2.300mm)",
        "FMAT,2",
        "METRIC,TZ",
        f"T1C{meta['hole_dia']:.3f}",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for hx, hy in meta["holes_ll"]:
        npth.append(f"X{float(hx):.3f}Y{ky(float(hy)):.3f}")
    npth.extend(["T0", "M30"])
    p_npth = GERBER_DIR / "quadmic-usb-NPTH.drl"
    p_npth.write_text("\n".join(npth) + "\n", encoding="utf-8")
    files_written.append(p_npth.name)

    # Zip Gerber package for direct JLCPCB upload
    zip_path = FAB_DIR / "quadmic-usb-gerber-jlcpcb.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fn in sorted(files_written):
            zf.write(GERBER_DIR / fn, arcname=fn)

    return files_written


def write_jlcpcb_bom_cpl(meta: dict, comps: list[CompDef]) -> tuple[int, int]:
    pcb_h = meta["pcb_h"]
    # Group SMT BOM by (value, footprint, lcsc)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if c.zone == "mechanical" or not c.lcsc:
            continue
        key = (c.value, c.footprint, c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    bom_path = FAB_DIR / "jlcpcb_bom.csv"
    with bom_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(refs), fp.split(":")[-1], lcsc])

    cpl_path = FAB_DIR / "jlcpcb_cpl.csv"
    cpl_count = 0
    with cpl_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if c.zone == "mechanical" or not c.lcsc:
                continue
            cpl_count += 1
            layer_name = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{pcb_h - c.y:.3f}mm", layer_name, f"{c.rot:.1f}"])

    return len(grouped), cpl_count


def render_pcb_svg(meta: dict, comps: list[CompDef], traces: list[TraceDef], vias: list[ViaDef], side: str, out_path: Path) -> None:
    scale = 9.0
    pad_x = 120
    pad_y = 80
    w_mm, h_mm = meta["pcb_w"], meta["pcb_h"]
    svg_w = int(w_mm * scale + pad_x * 2 + 280)
    svg_h = int(h_mm * scale + pad_y * 2)

    def sx(x: float) -> float:
        return pad_x + (x if side == "F.Cu" else (w_mm - x)) * scale

    def sy(y: float) -> float:
        return pad_y + y * scale

    bg_pcb = "#0f3d2e" if side == "F.Cu" else "#0c2d23"
    cu_color = "#e16f45" if side == "F.Cu" else "#3b82f6"
    pad_gold = "#e5c07b"

    el = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}">',
        '<rect width="100%" height="100%" fill="#0b1220"/>',
        f'<text x="{pad_x}" y="36" fill="#f8fafc" font-family="monospace" font-size="20" font-weight="bold">QuadMic USB R2.0 — 4-Layer PCB ({side} View · 36.0 × 100.0 mm)</text>',
        f'<text x="{pad_x}" y="58" fill="#94a3b8" font-family="monospace" font-size="13">Aligned 100% to Phase 1 MECHANICAL_INTERFACE.json · AGND/DGND Split @ y=36.0mm · MIT</text>',
        # Board body
        f'<rect x="{pad_x}" y="{pad_y}" width="{w_mm*scale}" height="{h_mm*scale}" rx="4" fill="{bg_pcb}" stroke="#fbbf24" stroke-width="2.5"/>',
        # Analog / Digital isolation zone shading
        f'<rect x="{pad_x+2}" y="{pad_y+2}" width="{w_mm*scale-4}" height="{36.0*scale-2}" fill="#0d9488" fill-opacity="0.14"/>',
        f'<line x1="{pad_x}" y1="{sy(36.0)}" x2="{pad_x+w_mm*scale}" y2="{sy(36.0)}" stroke="#f59e0b" stroke-width="2" stroke-dasharray="8,5"/>',
        f'<text x="{pad_x+w_mm*scale+14}" y="{sy(18.0)}" fill="#5ef2c8" font-family="monospace" font-size="13" font-weight="bold">ANALOG QUIET ZONE</text>',
        f'<text x="{pad_x+w_mm*scale+14}" y="{sy(18.0)+18}" fill="#94a3b8" font-family="monospace" font-size="11">AGND + +3V3_A (LP5907)</text>',
        f'<text x="{pad_x+w_mm*scale+14}" y="{sy(18.0)+34}" fill="#94a3b8" font-family="monospace" font-size="11">OPA1656 + PCM1808 + V02 MEMS</text>',
        f'<text x="{pad_x+w_mm*scale+14}" y="{sy(36.0)+4}" fill="#f59e0b" font-family="monospace" font-size="12">← AGND/DGND Split + Star Tie R_NT1</text>',
        f'<text x="{pad_x+w_mm*scale+14}" y="{sy(54.0)}" fill="#60a5fa" font-family="monospace" font-size="13" font-weight="bold">DIGITAL MCU ZONE</text>',
        f'<text x="{pad_x+w_mm*scale+14}" y="{sy(54.0)+18}" fill="#94a3b8" font-family="monospace" font-size="11">DGND + +3V3_D (AP2112K)</text>',
        f'<text x="{pad_x+w_mm*scale+14}" y="{sy(54.0)+34}" fill="#94a3b8" font-family="monospace" font-size="11">ESP32-S3 UAC1 48kHz/24-bit</text>',
        f'<text x="{pad_x+w_mm*scale+14}" y="{sy(82.0)}" fill="#fb7185" font-family="monospace" font-size="13" font-weight="bold">I/O &amp; DIRECT MONITOR</text>',
        f'<text x="{pad_x+w_mm*scale+14}" y="{sy(82.0)+18}" fill="#94a3b8" font-family="monospace" font-size="11">MAX97220 + PCM5102A + SY6280</text>',
        f'<text x="{pad_x+w_mm*scale+14}" y="{sy(82.0)+34}" fill="#94a3b8" font-family="monospace" font-size="11">USB-C (25.5,93) · 3.5mm (10.5,93)</text>',
    ]

    # Copper traces on this layer
    for tr in traces:
        if tr.layer != side:
            continue
        pts_attr = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in tr.points)
        el.append(f'<polyline points="{pts_attr}" fill="none" stroke="{cu_color}" stroke-width="{max(1.4, tr.width*scale):.1f}" stroke-linecap="round" stroke-linejoin="round" opacity="0.88"/>')

    # Vias
    for v in vias:
        el.append(f'<circle cx="{sx(v.x):.1f}" cy="{sy(v.y):.1f}" r="{v.size*scale/2:.1f}" fill="#d4b483"/>')
        el.append(f'<circle cx="{sx(v.x):.1f}" cy="{sy(v.y):.1f}" r="{v.drill*scale/2:.1f}" fill="#0b1220"/>')

    # Mounting holes & components
    for c in comps:
        if c.zone == "mechanical":
            cx, cy = sx(c.x), sy(c.y)
            el.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{meta["standoff_od"]*scale/2:.1f}" fill="none" stroke="#94a3b8" stroke-dasharray="3,2" stroke-width="1.2"/>')
            el.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{meta["hole_dia"]*scale/2:.1f}" fill="#0b1220" stroke="#fbbf24" stroke-width="1.8"/>')
            el.append(f'<text x="{cx:.1f}" y="{cy - meta["standoff_od"]*scale/2 - 4:.1f}" text-anchor="middle" fill="#fbbf24" font-family="monospace" font-size="10">{c.ref} Ø2.3</text>')
            continue
        if c.layer != side:
            continue
        bx = sx(c.x) - (c.body_w * scale) / 2
        by = sy(c.y) - (c.body_h * scale) / 2
        el.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{c.body_w*scale:.1f}" height="{c.body_h*scale:.1f}" rx="2" fill="#1e293b" fill-opacity="0.88" stroke="#cbd5e1" stroke-width="1.2"/>')
        for p in c.pads:
            px = sx(c.x + p.x) - (p.w * scale) / 2
            py = sy(c.y + p.y) - (p.h * scale) / 2
            el.append(f'<rect x="{px:.1f}" y="{py:.1f}" width="{p.w*scale:.1f}" height="{p.h*scale:.1f}" rx="1" fill="{pad_gold}"/>')
        el.append(f'<text x="{sx(c.x):.1f}" y="{sy(c.y)+4:.1f}" text-anchor="middle" fill="#f8fafc" font-family="monospace" font-size="10" font-weight="bold">{c.ref}</text>')

    # Rear I/O alignment target crosshairs (Phase 1 M=(±7.5, 0, 29))
    for label, (rx, ry) in [("USB-C z29", meta["usbc_xy"]), ("TRS 3.5mm z29", meta["hp_xy"])]:
        cx, cy = sx(rx), sy(ry)
        el.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="9" fill="none" stroke="#f26b3a" stroke-width="1.6" stroke-dasharray="3,2"/>')
        el.append(f'<line x1="{cx-14:.1f}" y1="{cy:.1f}" x2="{cx+14:.1f}" y2="{cy:.1f}" stroke="#f26b3a" stroke-width="1.2"/>')
        el.append(f'<line x1="{cx:.1f}" y1="{cy-14:.1f}" x2="{cx:.1f}" y2="{cy+14:.1f}" stroke="#f26b3a" stroke-width="1.2"/>')
        el.append(f'<text x="{cx:.1f}" y="{cy+22:.1f}" text-anchor="middle" fill="#f26b3a" font-family="monospace" font-size="10">{label}</text>')

    # Dimension callouts
    el.append(f'<line x1="{pad_x}" y1="{pad_y+h_mm*scale+24}" x2="{pad_x+w_mm*scale}" y2="{pad_y+h_mm*scale+24}" stroke="#e2e8f0" stroke-width="1.5"/>')
    el.append(f'<text x="{pad_x+w_mm*scale/2}" y="{pad_y+h_mm*scale+42}" text-anchor="middle" fill="#e2e8f0" font-family="monospace" font-size="13">36.00 mm (Hole pitch 30.00 mm)</text>')
    el.append(f'<line x1="{pad_x-28}" y1="{pad_y}" x2="{pad_x-28}" y2="{pad_y+h_mm*scale}" stroke="#e2e8f0" stroke-width="1.5"/>')
    el.append(f'<text x="{pad_x-44}" y="{pad_y+h_mm*scale/2}" text-anchor="middle" fill="#e2e8f0" font-family="monospace" font-size="13" transform="rotate(-90 {pad_x-44} {pad_y+h_mm*scale/2})">100.00 mm (Hole pitch 92.00 mm)</text>')

    el.append("</svg>")
    out_path.write_text("\n".join(el) + "\n", encoding="utf-8")


def run_verification(meta: dict, comps: list[CompDef], traces: list[TraceDef], vias: list[ViaDef], gerbers: list[str]) -> dict:
    erc_errors: list[str] = []
    drc_errors: list[str] = []
    mech_checks: list[dict] = []

    # 1. Mechanical alignment checks against Phase 1 MECHANICAL_INTERFACE.json
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    exp_w = float(mech["pcb"]["width_mm"])
    exp_h = float(mech["pcb"]["height_mm"])
    exp_holes = mech["pcb"]["mounting"]["hole_centres_from_lower_left"]
    mech_checks.append({"check": "board_width_mm", "expected": exp_w, "actual": meta["pcb_w"], "pass": abs(exp_w - meta["pcb_w"]) < 1e-6})
    mech_checks.append({"check": "board_height_mm", "expected": exp_h, "actual": meta["pcb_h"], "pass": abs(exp_h - meta["pcb_h"]) < 1e-6})
    hole_comps = [c for c in comps if c.zone == "mechanical"]
    actual_holes = [[c.x, c.y] for c in hole_comps]
    mech_checks.append({"check": "mounting_holes_4x_M2", "expected": exp_holes, "actual": actual_holes, "pass": actual_holes == exp_holes})
    j_usbc = next(c for c in comps if c.ref == "J4")
    j_hp = next(c for c in comps if c.ref == "J5")
    pitch_io = round(abs(j_usbc.x - j_hp.x), 3)
    mech_checks.append({"check": "rear_io_spacing_mm", "expected": 15.0, "actual": pitch_io, "pass": abs(pitch_io - 15.0) < 1e-6})
    mech_checks.append({"check": "rear_usbc_center_xy", "expected": [25.5, 93.0], "actual": [j_usbc.x, j_usbc.y], "pass": [j_usbc.x, j_usbc.y] == [25.5, 93.0]})
    mech_checks.append({"check": "rear_trs_center_xy", "expected": [10.5, 93.0], "actual": [j_hp.x, j_hp.y], "pass": [j_hp.x, j_hp.y] == [10.5, 93.0]})

    # 2. ERC Checks
    refs = [c.ref for c in comps]
    if len(refs) != len(set(refs)):
        erc_errors.append("Duplicate component designator detected")

    net_counts: dict[str, int] = {}
    for c in comps:
        for p in c.pads:
            if c.zone != "mechanical" and not p.net:
                erc_errors.append(f"Unconnected pin {c.ref}.{p.num}")
            if p.net:
                net_counts[p.net] = net_counts.get(p.net, 0) + 1

    # Known intentional single-ended pins (optional UART debug / audio test)
    allow_single = {"UART_TX", "UART_RX", "CP_VDD"}
    for net, cnt in sorted(net_counts.items()):
        if cnt < 2 and net not in allow_single:
            erc_errors.append(f"Single-pin floating net: {net}")

    # Safety electrical rules
    r_cc = [c for c in comps if c.ref in ("R1", "R2") and "5.1k" in c.value]
    if len(r_cc) != 2:
        erc_errors.append("Missing USB-C 5.1k CC1/CC2 pulldown resistors (5V SELV rule)")
    if not any(c.value == "SY6280AAC" for c in comps):
        erc_errors.append("Missing USB 5V current-limit switch (500mA SELV rule)")
    if not any(c.value == "USBLC6-2SC6" for c in comps):
        erc_errors.append("Missing USB ESD protection diode")

    # 3. DRC Checks (Bounds, Same-layer Courtyard Overlap, Trace Width, Drill Size)
    w_mm, h_mm = meta["pcb_w"], meta["pcb_h"]
    for c in comps:
        if c.zone == "mechanical":
            continue
        x0, x1 = c.x - c.body_w / 2, c.x + c.body_w / 2
        y0, y1 = c.y - c.body_h / 2, c.y + c.body_h / 2
        if x0 < 0.3 or x1 > w_mm - 0.3 or y0 < 0.3 or y1 > h_mm - 0.3:
            drc_errors.append(f"Component {c.ref} courtyard violates 0.3mm board edge clearance: [{x0:.2f},{x1:.2f}] x [{y0:.2f},{y1:.2f}]")

    for i, a in enumerate(comps):
        if a.zone == "mechanical":
            continue
        for b in comps[i + 1:]:
            if b.zone == "mechanical" or a.layer != b.layer:
                continue
            dx = abs(a.x - b.x) - (a.body_w + b.body_w) / 2.0
            dy = abs(a.y - b.y) - (a.body_h + b.body_h) / 2.0
            if dx < -0.05 and dy < -0.05:
                drc_errors.append(f"Courtyard overlap on {a.layer}: {a.ref} and {b.ref} (dx={dx:.2f}, dy={dy:.2f})")

    for c in comps:
        if c.zone == "mechanical":
            continue
        for h in hole_comps:
            dist = math.hypot(c.x - h.x, c.y - h.y)
            min_clear = meta["standoff_od"] / 2.0 + min(c.body_w, c.body_h) / 2.0
            if dist < meta["hole_dia"] / 2.0 + 0.3:
                drc_errors.append(f"Component {c.ref} intersects mounting hole {h.ref} (dist={dist:.2f}mm < {min_clear:.2f}mm)")

    for tr in traces:
        if tr.width < 0.127:
            drc_errors.append(f"Trace on {tr.net} narrower than 0.127mm (5 mil): {tr.width}mm")

    for v in vias:
        if v.drill < 0.25 or (v.size - v.drill) / 2.0 < 0.125:
            drc_errors.append(f"Via on {v.net} fails JLCPCB annular/drill rule: {v.size}/{v.drill}mm")

    # 4. Gerber & Excellon integrity checks
    gerber_ok = True
    for g in gerbers:
        txt = (GERBER_DIR / g).read_text(encoding="utf-8")
        if g.endswith(".drl"):
            if not ("M48" in txt and "METRIC" in txt and "M30" in txt):
                drc_errors.append(f"Excellon drill file {g} missing header/EOF")
                gerber_ok = False
        else:
            if not ("%FSLAX46Y46*%" in txt and "%MOMM*%" in txt and "M02*" in txt):
                drc_errors.append(f"Gerber file {g} missing RS-274X header/EOF")
                gerber_ok = False

    report = {
        "project": "QuadMic USB R2.0",
        "validator": "quadmic-eda-static-verifier (Python 3)",
        "native_kicad_cli_executed": False,
        "native_kicad_cli_note": "kicad-cli is not installed in the opus-dev Linux microVM sandbox; run hardware/pcb/verify_kicad_cli.sh on a KiCad 8/9 workstation for native ERC/DRC sign-off.",
        "board_mm": {"width": w_mm, "height": h_mm, "thickness": meta["thickness_mm"], "layers": 4},
        "component_count_total": len(comps),
        "smt_component_count": sum(1 for c in comps if c.zone != "mechanical"),
        "net_count": len(net_counts),
        "trace_count": len(traces),
        "via_count": len(vias),
        "gerber_and_drill_files": sorted(gerbers),
        "mechanical_alignment": mech_checks,
        "erc_error_count": len(erc_errors),
        "erc_errors": erc_errors,
        "drc_error_count": len(drc_errors),
        "drc_errors": drc_errors,
        "gerber_syntax_ok": gerber_ok,
        "overall_pass": (len(erc_errors) == 0 and len(drc_errors) == 0 and all(m["pass"] for m in mech_checks) and gerber_ok),
    }
    (FAB_DIR / "erc_drc_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    FAB_DIR.mkdir(parents=True, exist_ok=True)
    meta, comps, traces, vias = build_design()

    write_kicad_pro(ROOT / "quadmic-usb.kicad_pro")
    write_lib_tables(ROOT)
    write_kicad_sch(ROOT / "quadmic-usb.kicad_sch", comps)
    write_kicad_pcb(ROOT / "quadmic-usb.kicad_pcb", meta, comps, traces, vias)
    gerbers = write_gerbers_and_drills(meta, comps, traces, vias)
    bom_rows, cpl_rows = write_jlcpcb_bom_cpl(meta, comps)
    render_pcb_svg(meta, comps, traces, vias, "F.Cu", FAB_DIR / "pcb_top_preview.svg")
    render_pcb_svg(meta, comps, traces, vias, "B.Cu", FAB_DIR / "pcb_bottom_preview.svg")
    report = run_verification(meta, comps, traces, vias, gerbers)

    print(json.dumps({
        "ok": report["overall_pass"],
        "smt_parts": report["smt_component_count"],
        "bom_unique_rows": bom_rows,
        "cpl_rows": cpl_rows,
        "nets": report["net_count"],
        "traces": report["trace_count"],
        "vias": report["via_count"],
        "gerbers": len(gerbers),
        "erc_errors": report["erc_error_count"],
        "drc_errors": report["drc_error_count"],
        "mechanical_all_pass": all(m["pass"] for m in report["mechanical_alignment"]),
    }, indent=2))
    if not report["overall_pass"]:
        print("ERC:", report["erc_errors"])
        print("DRC:", report["drc_errors"])
        raise SystemExit(1)


if __name__ == "__main__":
    main()
