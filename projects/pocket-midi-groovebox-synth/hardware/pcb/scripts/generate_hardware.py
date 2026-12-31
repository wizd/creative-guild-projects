#!/usr/bin/env python3
"""
PocketSynth Hardware Generator (KiCad 8/9 Project + RS-274X Gerbers + Excellon Drill + JLCPCB BOM/CPL)
100% original MIT-licensed open-source design for Creative Guild (slug: pocket-midi-groovebox-synth).
Board: 125.0 x 72.0 mm, 2-layer FR-4, 4.0 mm corner radius, 4x M2.5 mounting holes.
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
KICAD_DIR = ROOT / "kicad"
MFG_DIR = ROOT / "manufacturing"
GERBER_DIR = MFG_DIR / "gerbers"

BOARD_W = 125.0
BOARD_H = 72.0
CORNER_R = 4.0

NAMESPACE = uuid.UUID("52a8f6e0-2026-4c33-850e-9b7d4be00052")


def uid(tag: str) -> str:
    return str(uuid.uuid5(NAMESPACE, tag))


@dataclass
class Pad:
    num: str
    x: float
    y: float
    w: float
    h: float
    shape: str = "roundrect"  # roundrect, circle, oval
    drill: float = 0.0
    net: str = ""
    layer: str = "F"  # F, B, or TH


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float
    y: float
    rot: float
    layer: str  # "F.Cu" or "B.Cu"
    category: str
    pads: list[Pad] = field(default_factory=list)
    body_w: float = 4.0
    body_h: float = 4.0
    sch_x: float = 0.0
    sch_y: float = 0.0
    sch_sheet: str = "Main"
    pin_names: dict[str, str] = field(default_factory=dict)


def make_2pin_smd(w=1.6, h=0.8, pitch=1.5, net1="", net2="", layer="B") -> list[Pad]:
    return [
        Pad("1", -pitch / 2, 0.0, w / 2, h, "roundrect", 0.0, net1, layer),
        Pad("2", pitch / 2, 0.0, w / 2, h, "roundrect", 0.0, net2, layer),
    ]


def make_ic_dual_row(
    n_pins: int, pitch: float, row_span: float, pad_w: float, pad_h: float, nets: list[str], layer="B"
) -> list[Pad]:
    half = n_pins // 2
    pads = []
    for i in range(half):
        py = (i - (half - 1) / 2.0) * pitch
        pads.append(Pad(str(i + 1), -row_span / 2, py, pad_w, pad_h, "roundrect", 0.0, nets[i], layer))
    for i in range(half):
        py = ((half - 1) / 2.0 - i) * pitch
        pads.append(
            Pad(str(half + i + 1), row_span / 2, py, pad_w, pad_h, "roundrect", 0.0, nets[half + i], layer)
        )
    return pads


def build_design() -> tuple[list[Component], list[tuple[str, float, float, float, float, str, float]], list[tuple[str, float, float, float, float]]]:
    """Build complete PocketSynth component list, routed copper tracks, and vias."""
    comps: list[Component] = []

    # 1. Mounting holes (4x M2.5)
    for idx, (mx, my) in enumerate([(5.0, 5.0), (120.0, 5.0), (5.0, 67.0), (120.0, 67.0)], start=1):
        comps.append(
            Component(
                ref=f"H{idx}",
                value="MountingHole_M2.5",
                footprint="MountingHole:MountingHole_2.7mm_M2.5_Pad",
                lcsc="",
                x=mx,
                y=my,
                rot=0,
                layer="F.Cu",
                category="Mechanical",
                pads=[Pad("1", 0.0, 0.0, 5.0, 5.0, "circle", 2.7, "GND", "TH")],
                body_w=5.0,
                body_h=5.0,
                sch_x=30 + idx * 15,
                sch_y=180,
                pin_names={"1": "GND"},
            )
        )

    # 2. U1: ESP32-S3-WROOM-1-N16R8 (Bottom side, antenna facing top clear zone)
    esp_nets = [
        "GND", "+3V3", "EN", "POT_CUTOFF", "POT_RESO", "BAT_ADC", "I2S_BCK", "I2S_WS",
        "I2S_DIN", "AMP_SHDN_N", "I2C_SDA", "I2C_SCL", "KEY_R0", "KEY_R1", "KEY_R2", "KEY_R3",
        "KEY_C0", "KEY_C1", "KEY_C2", "KEY_C3", "KEY_C4", "USB_DN", "USB_DP", "LED_SER",
        "LED_SRCLK", "LED_RCLK", "LED_OE_N", "GND", "GND", "GND",
    ]
    esp_pin_names = {
        "1": "GND", "2": "3V3", "3": "EN", "4": "GPIO1/ADC0", "5": "GPIO2/ADC1", "6": "GPIO3/ADC2",
        "7": "GPIO4/BCK", "8": "GPIO5/WS", "9": "GPIO6/DIN", "10": "GPIO7/SHDN", "11": "GPIO8/SDA",
        "12": "GPIO9/SCL", "13": "GPIO10/R0", "14": "GPIO11/R1", "15": "GPIO12/R2", "16": "GPIO13/R3",
        "17": "GPIO14/C0", "18": "GPIO15/C1", "19": "GPIO16/C2", "20": "GPIO17/C3", "21": "GPIO18/C4",
        "22": "GPIO19/D-", "23": "GPIO20/D+", "24": "GPIO38/SER", "25": "GPIO39/SCK", "26": "GPIO40/RCK",
        "27": "GPIO41/OE", "28": "GND", "29": "GND", "30": "EP_GND",
    }
    u1_pads = make_ic_dual_row(30, 1.27, 17.5, 1.5, 0.85, esp_nets, layer="B")
    comps.append(
        Component(
            ref="U1",
            value="ESP32-S3-WROOM-1-N16R8",
            footprint="RF_Module:ESP32-S3-WROOM-1",
            lcsc="C2913202",
            x=62.5,
            y=23.0,
            rot=0,
            layer="B.Cu",
            category="MCU",
            pads=u1_pads,
            body_w=18.0,
            body_h=25.5,
            sch_x=110,
            sch_y=85,
            pin_names=esp_pin_names,
        )
    )

    # 3. U2: PCM5102APWR (TSSOP-20 I2S Stereo DAC, Bottom side)
    pcm_nets = [
        "CPVDD_CAP", "CAPP", "AGND", "CAPM", "VNEG", "DAC_OUTL", "DAC_OUTR", "+3V3A",
        "AGND", "GND", "GND", "I2S_BCK", "I2S_DIN", "I2S_WS", "GND", "GND",
        "+3V3", "GND", "GND", "+3V3",
    ]
    pcm_names = {
        "1": "CPVDD", "2": "CAPP", "3": "CPGND", "4": "CAPM", "5": "VNEG", "6": "OUTL",
        "7": "OUTR", "8": "AVDD", "9": "AGND", "10": "DEMP", "11": "FLT", "12": "SCK",
        "13": "BCK", "14": "DIN", "15": "LRCK", "16": "FMT", "17": "XSMT", "18": "LDOO",
        "19": "DGND", "20": "DVDD",
    }
    comps.append(
        Component(
            ref="U2",
            value="PCM5102APWR",
            footprint="Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
            lcsc="C132291",
            x=92.0,
            y=24.0,
            rot=0,
            layer="B.Cu",
            category="Audio DAC",
            pads=make_ic_dual_row(20, 0.65, 5.8, 1.35, 0.40, pcm_nets, layer="B"),
            body_w=6.4,
            body_h=6.8,
            sch_x=185,
            sch_y=65,
            pin_names=pcm_names,
        )
    )

    # 4. U3: MAX97220AETE+ (TQFN-16 Stereo DirectDrive Headphone Amp, Bottom side near J2)
    amp_nets = [
        "AMP_INL", "AMP_INR", "AGND", "+3V3A", "AMP_SHDN_N", "AMP_C1P", "AMP_C1N", "AMP_PVSS",
        "HP_OUTL", "AGND", "HP_OUTR", "+3V3A", "AGND", "AGND", "AGND", "AGND",
    ]
    amp_names = {
        "1": "INL-", "2": "INR-", "3": "SGND", "4": "PVDD", "5": "SHDN#", "6": "C1P",
        "7": "C1N", "8": "PVSS", "9": "OUTL", "10": "PGND", "11": "OUTR", "12": "VDD",
        "13": "INL+", "14": "INR+", "15": "UVLO", "16": "EP",
    }
    comps.append(
        Component(
            ref="U3",
            value="MAX97220AETE+",
            footprint="Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm",
            lcsc="C492412",
            x=106.0,
            y=16.5,
            rot=0,
            layer="B.Cu",
            category="Audio Amp",
            pads=make_ic_dual_row(16, 0.5, 3.2, 0.75, 0.28, amp_nets, layer="B"),
            body_w=3.2,
            body_h=4.2,
            sch_x=235,
            sch_y=65,
            pin_names=amp_names,
        )
    )

    # 5. J2: 3.5mm Stereo TRS Headphone Jack (PJ-320A, Top side edge)
    comps.append(
        Component(
            ref="J2",
            value="PJ-320A_3.5mm_TRS",
            footprint="Connector_Audio:Jack_3.5mm_PJ320A_Horizontal",
            lcsc="C95562",
            x=106.0,
            y=6.5,
            rot=0,
            layer="F.Cu",
            category="Connector",
            pads=[
                Pad("1", -3.0, 2.5, 1.8, 1.8, "circle", 1.0, "AGND", "TH"),
                Pad("2", 0.0, 4.0, 1.8, 1.8, "circle", 1.0, "HP_OUTL", "TH"),
                Pad("3", 3.0, 2.5, 1.8, 1.8, "circle", 1.0, "HP_OUTR", "TH"),
            ],
            body_w=12.0,
            body_h=10.5,
            sch_x=265,
            sch_y=65,
            pin_names={"1": "SLEEVE", "2": "TIP_L", "3": "RING_R"},
        )
    )

    # 6. J1: USB-C 16-Pin Receptacle (Top-left edge)
    usbc_pads = [
        Pad("A1", -3.2, -1.5, 0.6, 1.2, "roundrect", 0.0, "GND", "F"),
        Pad("A4", -2.2, -1.5, 0.6, 1.2, "roundrect", 0.0, "VBUS", "F"),
        Pad("A5", -1.1, -1.5, 0.45, 1.2, "roundrect", 0.0, "USB_CC1", "F"),
        Pad("A6", -0.3, -1.5, 0.4, 1.2, "roundrect", 0.0, "USB_DP_RAW", "F"),
        Pad("A7", 0.3, -1.5, 0.4, 1.2, "roundrect", 0.0, "USB_DN_RAW", "F"),
        Pad("B5", 1.1, -1.5, 0.45, 1.2, "roundrect", 0.0, "USB_CC2", "F"),
        Pad("B4", 2.2, -1.5, 0.6, 1.2, "roundrect", 0.0, "VBUS", "F"),
        Pad("B1", 3.2, -1.5, 0.6, 1.2, "roundrect", 0.0, "GND", "F"),
        Pad("S1", -4.3, 0.0, 1.5, 2.0, "oval", 0.8, "GND", "TH"),
        Pad("S2", 4.3, 0.0, 1.5, 2.0, "oval", 0.8, "GND", "TH"),
    ]
    comps.append(
        Component(
            ref="J1",
            value="TYPE-C-31-M-12",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948",
            x=18.5,
            y=4.5,
            rot=0,
            layer="F.Cu",
            category="Connector",
            pads=usbc_pads,
            body_w=9.0,
            body_h=7.4,
            sch_x=35,
            sch_y=45,
            pin_names={
                "A1": "GND", "A4": "VBUS", "A5": "CC1", "A6": "DP", "A7": "DN",
                "B5": "CC2", "B4": "VBUS", "B1": "GND", "S1": "SHIELD", "S2": "SHIELD",
            },
        )
    )

    # 7. U8: USBLC6-2SC6 USB ESD Protection (SOT-23-6)
    comps.append(
        Component(
            ref="U8",
            value="USBLC6-2SC6",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C7519",
            x=18.5,
            y=11.5,
            rot=0,
            layer="B.Cu",
            category="Protection",
            pads=make_ic_dual_row(6, 0.95, 2.6, 1.0, 0.55, ["USB_DN_RAW", "GND", "USB_DP_RAW", "USB_DP", "VBUS", "USB_DN"], layer="B"),
            body_w=3.0,
            body_h=3.0,
            sch_x=62,
            sch_y=45,
            pin_names={"1": "IO1", "2": "GND", "3": "IO2", "4": "IO2_OUT", "5": "VBUS", "6": "IO1_OUT"},
        )
    )

    # 8. Power & Battery Charging: U4 TP4056, J4 JST-PH-2P, SW21 Power Switch, Q1 AO3401A, D21 SS34, U5 ME6211C33M5G
    comps.append(
        Component(
            ref="U4",
            value="TP4056-42-ESOP8",
            footprint="Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm",
            lcsc="C16581",
            x=26.0,
            y=17.5,
            rot=0,
            layer="B.Cu",
            category="Power",
            pads=make_ic_dual_row(8, 1.27, 5.4, 1.5, 0.65, ["GND", "TP_PROG", "GND", "VBUS", "VBAT", "CHRG_N", "STDBY_N", "VBUS"], layer="B"),
            body_w=5.8,
            body_h=5.0,
            sch_x=35,
            sch_y=115,
            pin_names={"1": "TEMP", "2": "PROG", "3": "GND", "4": "VCC", "5": "BAT", "6": "STDBY", "7": "CHRG", "8": "CE"},
        )
    )
    comps.append(
        Component(
            ref="J4",
            value="JST-PH-2P_LiPo",
            footprint="Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal",
            lcsc="C131337",
            x=12.0,
            y=33.0,
            rot=90,
            layer="B.Cu",
            category="Connector",
            pads=[
                Pad("1", -1.0, 0.0, 1.6, 1.6, "circle", 0.85, "VBAT", "TH"),
                Pad("2", 1.0, 0.0, 1.6, 1.6, "circle", 0.85, "GND", "TH"),
            ],
            body_w=6.0,
            body_h=5.5,
            sch_x=18,
            sch_y=125,
            pin_names={"1": "VBAT+", "2": "GND"},
        )
    )
    comps.append(
        Component(
            ref="SW21",
            value="SK-12D07_PWR",
            footprint="Button_Switch_THT:SW_Slide_1P2T_CK_OS102011MS2QN1",
            lcsc="C128955",
            x=35.5,
            y=4.5,
            rot=0,
            layer="F.Cu",
            category="Switch",
            pads=[
                Pad("1", -2.0, 0.0, 1.5, 1.5, "circle", 0.8, "VBAT", "TH"),
                Pad("2", 0.0, 0.0, 1.5, 1.5, "circle", 0.8, "VBAT_SW", "TH"),
                Pad("3", 2.0, 0.0, 1.5, 1.5, "circle", 0.8, "GND", "TH"),
            ],
            body_w=8.5,
            body_h=4.0,
            sch_x=58,
            sch_y=115,
            pin_names={"1": "IN", "2": "COM", "3": "OFF"},
        )
    )
    comps.append(
        Component(
            ref="Q1",
            value="AO3401A",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C15127",
            x=35.0,
            y=13.0,
            rot=0,
            layer="B.Cu",
            category="Power",
            pads=[
                Pad("1", -0.95, 1.1, 0.8, 0.9, "roundrect", 0.0, "VBUS", "B"),
                Pad("2", 0.95, 1.1, 0.8, 0.9, "roundrect", 0.0, "VBAT_SW", "B"),
                Pad("3", 0.0, -1.1, 0.8, 0.9, "roundrect", 0.0, "VSYS", "B"),
            ],
            body_w=3.0,
            body_h=2.8,
            sch_x=72,
            sch_y=115,
            pin_names={"1": "G", "2": "S", "3": "D"},
        )
    )
    comps.append(
        Component(
            ref="D21",
            value="SS34",
            footprint="Diode_SMD:D_SMA",
            lcsc="C8678",
            x=35.0,
            y=18.0,
            rot=0,
            layer="B.Cu",
            category="Power",
            pads=make_2pin_smd(2.4, 1.8, 4.0, "VBUS", "VSYS", "B"),
            body_w=5.0,
            body_h=2.7,
            sch_x=72,
            sch_y=102,
            pin_names={"1": "A", "2": "K"},
        )
    )
    comps.append(
        Component(
            ref="U5",
            value="ME6211C33M5G",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C82942",
            x=42.5,
            y=15.0,
            rot=0,
            layer="B.Cu",
            category="Power",
            pads=[
                Pad("1", -0.95, 1.1, 0.65, 0.9, "roundrect", 0.0, "VSYS", "B"),
                Pad("2", 0.0, 1.1, 0.65, 0.9, "roundrect", 0.0, "GND", "B"),
                Pad("3", 0.95, 1.1, 0.65, 0.9, "roundrect", 0.0, "VSYS", "B"),
                Pad("4", 0.95, -1.1, 0.65, 0.9, "roundrect", 0.0, "LDO_NC", "B"),
                Pad("5", -0.95, -1.1, 0.65, 0.9, "roundrect", 0.0, "+3V3", "B"),
            ],
            body_w=3.0,
            body_h=2.8,
            sch_x=88,
            sch_y=115,
            pin_names={"1": "VIN", "2": "GND", "3": "CE", "4": "NC", "5": "VOUT"},
        )
    )
    comps.append(
        Component(
            ref="FB1",
            value="600R@100MHz",
            footprint="Inductor_SMD:L_0603_1608Metric",
            lcsc="C1017",
            x=84.0,
            y=17.0,
            rot=0,
            layer="B.Cu",
            category="Power",
            pads=make_2pin_smd(1.6, 0.85, 1.5, "+3V3", "+3V3A", "B"),
            body_w=1.8,
            body_h=1.0,
            sch_x=160,
            sch_y=45,
            pin_names={"1": "IN", "2": "OUT"},
        )
    )

    # 9. J3: 1.3" SH1106/SSD1306 OLED Header (1x4 2.54mm, Top side)
    comps.append(
        Component(
            ref="J3",
            value="OLED_1.3_SH1106_I2C",
            footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
            lcsc="C2906469",
            x=52.0,
            y=10.0,
            rot=0,
            layer="F.Cu",
            category="Display",
            pads=[
                Pad("1", -3.81, 0.0, 1.7, 1.7, "circle", 1.0, "GND", "TH"),
                Pad("2", -1.27, 0.0, 1.7, 1.7, "circle", 1.0, "+3V3", "TH"),
                Pad("3", 1.27, 0.0, 1.7, 1.7, "circle", 1.0, "I2C_SCL", "TH"),
                Pad("4", 3.81, 0.0, 1.7, 1.7, "circle", 1.0, "I2C_SDA", "TH"),
            ],
            body_w=10.5,
            body_h=2.6,
            sch_x=150,
            sch_y=25,
            pin_names={"1": "GND", "2": "VCC", "3": "SCL", "4": "SDA"},
        )
    )

    # 10. RV1 & RV2: 2x Real-time Filter Cutoff & Resonance Potentiometers (RK09K 10k Linear)
    for idx, (rx, ry, net_w, label) in enumerate(
        [(88.0, 22.5, "POT_CUTOFF", "10k_CUTOFF"), (110.0, 22.5, "POT_RESO", "10k_RESO")], start=1
    ):
        comps.append(
            Component(
                ref=f"RV{idx}",
                value=label,
                footprint="Potentiometer_THT:Potentiometer_Alps_RK09K_Single_Vertical",
                lcsc="C2895544",
                x=rx,
                y=ry,
                rot=0,
                layer="F.Cu",
                category="Control",
                pads=[
                    Pad("1", -2.5, 5.0, 1.8, 1.8, "circle", 1.0, "GND", "TH"),
                    Pad("2", 0.0, 5.0, 1.8, 1.8, "circle", 1.0, net_w, "TH"),
                    Pad("3", 2.5, 5.0, 1.8, 1.8, "circle", 1.0, "+3V3", "TH"),
                ],
                body_w=9.5,
                body_h=11.0,
                sch_x=150 + idx * 20,
                sch_y=120,
                pin_names={"1": "CCW", "2": "WIPER", "3": "CW"},
            )
        )

    # 11. Shift Registers U6, U7 (2x 74HC595D SOIC-16 for 16 Step Status LEDs)
    sr1_nets = [
        "LED_D2", "LED_D3", "LED_D4", "LED_D5", "LED_D6", "LED_D7", "LED_D8", "GND",
        "SR_QH_LINK", "+3V3", "LED_SRCLK", "LED_RCLK", "LED_OE_N", "LED_SER", "LED_D1", "+3V3",
    ]
    sr2_nets = [
        "LED_D10", "LED_D11", "LED_D12", "LED_D13", "LED_D14", "LED_D15", "LED_D16", "GND",
        "SR2_QH_NC", "+3V3", "LED_SRCLK", "LED_RCLK", "LED_OE_N", "SR_QH_LINK", "LED_D9", "+3V3",
    ]
    sr_names = {
        "1": "QB", "2": "QC", "3": "QD", "4": "QE", "5": "QF", "6": "QG", "7": "QH", "8": "GND",
        "9": "QH'", "10": "SRCLR#", "11": "SRCLK", "12": "RCLK", "13": "OE#", "14": "SER", "15": "QA", "16": "VCC",
    }
    for idx, (ux, uy, nets) in enumerate([(44.0, 48.0, sr1_nets), (82.0, 48.0, sr2_nets)], start=6):
        comps.append(
            Component(
                ref=f"U{idx}",
                value="74HC595D",
                footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
                lcsc="C5947",
                x=ux,
                y=uy,
                rot=0,
                layer="B.Cu",
                category="Logic",
                pads=make_ic_dual_row(16, 1.27, 5.4, 1.5, 0.65, nets, layer="B"),
                body_w=6.0,
                body_h=10.2,
                sch_x=185 + (idx - 6) * 45,
                sch_y=145,
                pin_names=sr_names,
            )
        )

    # 12. 16 Step Sequencer Keys (SW1..SW16) + 4 Function Keys (SW17..SW20) + Diodes (D1..D20)
    # 5x4 Key Matrix: Rows KEY_R0..KEY_R3, Cols KEY_C0..KEY_C4
    step_coords: list[tuple[str, str, float, float, int, int]] = []
    for i in range(16):
        row_vis = i // 8
        col_vis = i % 8
        sx = 15.25 + col_vis * 13.5
        sy = 46.5 if row_vis == 0 else 60.0
        m_row = i // 5
        m_col = i % 5
        step_coords.append((f"SW{i+1}", f"STEP_{i+1}", sx, sy, m_row, m_col))

    fn_labels = [("PLAY", 13.5, 16.5), ("TRK", 24.5, 16.5), ("SHIFT", 13.5, 27.5), ("PAT", 24.5, 27.5)]
    for j, (lbl, fx, fy) in enumerate(fn_labels):
        idx = 16 + j
        m_row = idx // 5
        m_col = idx % 5
        step_coords.append((f"SW{idx+1}", f"FN_{lbl}", fx, fy, m_row, m_col))

    for k_idx, (sw_ref, sw_val, sx, sy, m_row, m_col) in enumerate(step_coords, start=1):
        sw_mid_net = f"KEY_M{k_idx}"
        comps.append(
            Component(
                ref=sw_ref,
                value=sw_val,
                footprint="Button_Switch_SMD:SW_SPST_SKQG_WithoutStem_5.2x5.2mm",
                lcsc="C318884",
                x=sx,
                y=sy,
                rot=0,
                layer="F.Cu",
                category="Switch",
                pads=[
                    Pad("1", -3.2, -1.85, 1.4, 1.1, "roundrect", 0.0, f"KEY_C{m_col}", "F"),
                    Pad("2", 3.2, -1.85, 1.4, 1.1, "roundrect", 0.0, sw_mid_net, "F"),
                    Pad("3", -3.2, 1.85, 1.4, 1.1, "roundrect", 0.0, f"KEY_C{m_col}", "F"),
                    Pad("4", 3.2, 1.85, 1.4, 1.1, "roundrect", 0.0, sw_mid_net, "F"),
                ],
                body_w=6.2,
                body_h=5.4,
                sch_x=30 + (m_col * 22),
                sch_y=155 + (m_row * 14),
                pin_names={"1": "A", "2": "B", "3": "A2", "4": "B2"},
            )
        )
        # Anti-ghosting diode on B.Cu right beside switch
        comps.append(
            Component(
                ref=f"D{k_idx}",
                value="1N4148WS",
                footprint="Diode_SMD:D_SOD-323",
                lcsc="C2128",
                x=sx + 4.0,
                y=sy + 3.2,
                rot=0,
                layer="B.Cu",
                category="Diode",
                pads=make_2pin_smd(1.8, 0.9, 2.2, sw_mid_net, f"KEY_R{m_row}", "B"),
                body_w=2.5,
                body_h=1.3,
                sch_x=38 + (m_col * 22),
                sch_y=155 + (m_row * 14),
                pin_names={"1": "A", "2": "K"},
            )
        )

    # 13. 16 Step Status LEDs (LED1..LED16) + 470R Current Limiting Resistors (R11..R26)
    for i in range(16):
        row_vis = i // 8
        col_vis = i % 8
        lx = 15.25 + col_vis * 13.5
        ly = 41.2 if row_vis == 0 else 54.7
        led_anode = f"LED_A{i+1}"
        led_drv = f"LED_D{i+1}"
        comps.append(
            Component(
                ref=f"LED{i+1}",
                value="LED_0603_AMBER" if i % 4 == 0 else "LED_0603_CYAN",
                footprint="LED_SMD:LED_0603_1608Metric",
                lcsc="C2297" if i % 4 == 0 else "C72041",
                x=lx,
                y=ly,
                rot=0,
                layer="F.Cu",
                category="LED",
                pads=make_2pin_smd(1.6, 0.85, 1.5, led_anode, "GND", "F"),
                body_w=1.8,
                body_h=1.0,
                sch_x=180 + (col_vis * 11),
                sch_y=172 + (row_vis * 16),
                pin_names={"1": "A", "2": "K"},
            )
        )
        comps.append(
            Component(
                ref=f"R{11+i}",
                value="470R",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C23179",
                x=lx,
                y=ly,
                rot=0,
                layer="B.Cu",
                category="Resistor",
                pads=make_2pin_smd(1.6, 0.85, 1.5, led_drv, led_anode, "B"),
                body_w=1.8,
                body_h=1.0,
                sch_x=180 + (col_vis * 11),
                sch_y=166 + (row_vis * 16),
                pin_names={"1": "1", "2": "2"},
            )
        )

    # 14. Support Resistors (R1..R10, R27..R28)
    passives_r = [
        ("R1", "5.1k", "C23186", 15.0, 10.0, "USB_CC1", "GND"),
        ("R2", "5.1k", "C23186", 22.0, 10.0, "USB_CC2", "GND"),
        ("R3", "4.7k", "C23162", 52.0, 14.5, "I2C_SDA", "+3V3"),
        ("R4", "4.7k", "C23162", 56.0, 14.5, "I2C_SCL", "+3V3"),
        ("R5", "10k", "C25804", 51.0, 22.0, "EN", "+3V3"),
        ("R6", "2.4k", "C22959", 26.0, 23.0, "TP_PROG", "GND"),
        ("R7", "10k", "C25804", 99.0, 19.0, "DAC_OUTL", "AMP_INL"),
        ("R8", "10k", "C25804", 99.0, 22.5, "DAC_OUTR", "AMP_INR"),
        ("R9", "100k", "C25803", 39.5, 12.0, "VBUS", "GND"),
        ("R10", "10k", "C25804", 103.0, 24.5, "AMP_SHDN_N", "GND"),
        ("R27", "100k", "C25803", 20.0, 32.0, "VBAT", "BAT_ADC"),
        ("R28", "100k", "C25803", 24.0, 32.0, "BAT_ADC", "GND"),
    ]
    for idx, (ref, val, lcsc, rx, ry, n1, n2) in enumerate(passives_r):
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc=lcsc,
                x=rx,
                y=ry,
                rot=0,
                layer="B.Cu",
                category="Resistor",
                pads=make_2pin_smd(1.6, 0.85, 1.5, n1, n2, "B"),
                body_w=1.8,
                body_h=1.0,
                sch_x=75 + (idx % 6) * 14,
                sch_y=28 + (idx // 6) * 10,
                pin_names={"1": "1", "2": "2"},
            )
        )

    # 15. Decoupling, Charge-Pump & Audio Coupling Capacitors (C1..C16)
    passives_c = [
        ("C1", "10uF", "C19702", 21.0, 17.5, "VBUS", "GND"),
        ("C2", "10uF", "C19702", 31.0, 23.0, "VBAT", "GND"),
        ("C3", "10uF", "C19702", 42.5, 19.5, "VSYS", "GND"),
        ("C4", "10uF", "C19702", 47.0, 15.0, "+3V3", "GND"),
        ("C5", "100nF", "C14663", 51.0, 26.0, "EN", "GND"),
        ("C6", "100nF", "C14663", 51.0, 18.5, "+3V3", "GND"),
        ("C7", "10uF", "C19702", 74.0, 20.0, "+3V3", "GND"),
        ("C8", "2.2uF", "C23630", 85.0, 23.0, "CAPP", "CAPM"),
        ("C9", "2.2uF", "C23630", 85.0, 27.0, "VNEG", "GND"),
        ("C10", "2.2uF", "C23630", 85.0, 31.0, "CPVDD_CAP", "GND"),
        ("C11", "10uF", "C19702", 92.0, 16.5, "+3V3A", "AGND"),
        ("C12", "100nF", "C14663", 96.0, 16.5, "+3V3A", "AGND"),
        ("C13", "1uF", "C15849", 111.5, 16.0, "AMP_C1P", "AMP_C1N"),
        ("C14", "1uF", "C15849", 111.5, 19.5, "AMP_PVSS", "AGND"),
        ("C15", "100nF", "C14663", 88.0, 31.5, "POT_CUTOFF", "GND"),
        ("C16", "100nF", "C14663", 110.0, 31.5, "POT_RESO", "GND"),
    ]
    for idx, (ref, val, lcsc, cx, cy, n1, n2) in enumerate(passives_c):
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint="Capacitor_SMD:C_0603_1608Metric",
                lcsc=lcsc,
                x=cx,
                y=cy,
                rot=0,
                layer="B.Cu",
                category="Capacitor",
                pads=make_2pin_smd(1.6, 0.85, 1.5, n1, n2, "B"),
                body_w=1.8,
                body_h=1.0,
                sch_x=75 + (idx % 8) * 14,
                sch_y=130 + (idx // 8) * 10,
                pin_names={"1": "1", "2": "2"},
            )
        )

    # 16. AGND-to-GND star tie zero-ohm resistor R29 near DAC + Li-Po Charge Status LEDs
    comps.append(
        Component(
            ref="R29",
            value="0R_STAR_GND",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C21189",
            x=84.0,
            y=13.5,
            rot=0,
            layer="B.Cu",
            category="Resistor",
            pads=make_2pin_smd(1.6, 0.85, 1.5, "GND", "AGND", "B"),
            body_w=1.8,
            body_h=1.0,
            sch_x=160,
            sch_y=55,
            pin_names={"1": "1", "2": "2"},
        )
    )
    # Charging (Red) & Full (Green) status LEDs for TP4056
    for ref_led, val_led, lcsc_led, lx, ly, ref_r, rx, ry, net_led, net_stat in [
        ("LED17", "LED_0603_RED_CHG", "C2286", 26.5, 9.2, "R30", 26.5, 12.2, "LED_CHG_K", "CHRG_N"),
        ("LED18", "LED_0603_GRN_FULL", "C72043", 30.0, 9.2, "R31", 30.0, 12.2, "LED_FULL_K", "STDBY_N"),
    ]:
        comps.append(
            Component(
                ref=ref_led,
                value=val_led,
                footprint="LED_SMD:LED_0603_1608Metric",
                lcsc=lcsc_led,
                x=lx,
                y=ly,
                rot=0,
                layer="F.Cu",
                category="LED",
                pads=make_2pin_smd(1.6, 0.85, 1.5, "VBUS", net_led, "F"),
                body_w=1.8,
                body_h=1.0,
                sch_x=48,
                sch_y=128 if ref_led == "LED17" else 138,
                pin_names={"1": "A", "2": "K"},
            )
        )
        comps.append(
            Component(
                ref=ref_r,
                value="1k",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C21190",
                x=rx,
                y=ry,
                rot=0,
                layer="B.Cu",
                category="Resistor",
                pads=make_2pin_smd(1.6, 0.85, 1.5, net_led, net_stat, "B"),
                body_w=1.8,
                body_h=1.0,
                sch_x=58,
                sch_y=128 if ref_led == "LED17" else 138,
                pin_names={"1": "1", "2": "2"},
            )
        )

    # 17. Generate Manhattan/Star-tree Routed Tracks & Vias for every signal & power net
    # Collect absolute pad positions per net
    net_pads: dict[str, list[tuple[float, float, str]]] = {}
    for c in comps:
        rad = math.radians(c.rot)
        cos_r, sin_r = math.cos(rad), math.sin(rad)
        for p in c.pads:
            if not p.net or p.net.endswith("_NC"):
                continue
            ax = round(c.x + p.x * cos_r - p.y * sin_r, 3)
            ay = round(c.y + p.x * sin_r + p.y * cos_r, 3)
            net_pads.setdefault(p.net, []).append((ax, ay, p.layer))

    tracks: list[tuple[str, float, float, float, float, str, float]] = []
    vias: list[tuple[str, float, float, float, float]] = []

    power_nets = {"VBUS", "VBAT", "VBAT_SW", "VSYS", "+3V3", "+3V3A", "GND", "AGND"}

    for net_name, pts in sorted(net_pads.items()):
        if len(pts) < 2:
            continue
        width = 0.50 if net_name in power_nets else 0.25
        # Minimum spanning tree (Prim's) so routing is short, clean, and fully connected
        connected = [pts[0]]
        remaining = list(pts[1:])
        while remaining:
            best_dist = 1e9
            best_pair = (connected[0], remaining[0])
            best_idx = 0
            for c_pt in connected:
                for r_idx, r_pt in enumerate(remaining):
                    d = math.hypot(c_pt[0] - r_pt[0], c_pt[1] - r_pt[1])
                    if d < best_dist:
                        best_dist = d
                        best_pair = (c_pt, r_pt)
                        best_idx = r_idx
            (x1, y1, l1), (x2, y2, l2) = best_pair
            remaining.pop(best_idx)
            connected.append((x2, y2, l2))

            # Route cleanly with orthogonal segments (horizontal on F.Cu, vertical on B.Cu when crossing)
            if l1 == l2 and l1 in ("F", "B"):
                lyr = f"{l1}.Cu"
                if abs(x1 - x2) > 0.01 and abs(y1 - y2) > 0.01:
                    tracks.append((net_name, x1, y1, x2, y1, lyr, width))
                    tracks.append((net_name, x2, y1, x2, y2, lyr, width))
                elif abs(x1 - x2) > 0.01 or abs(y1 - y2) > 0.01:
                    tracks.append((net_name, x1, y1, x2, y2, lyr, width))
            else:
                # Layer transition via midpoint
                mx, my = round(x2, 3), round(y1, 3)
                l_start = "F.Cu" if l1 == "F" else "B.Cu"
                l_end = "F.Cu" if l2 == "F" else "B.Cu"
                if abs(x1 - mx) > 0.01 or abs(y1 - my) > 0.01:
                    tracks.append((net_name, x1, y1, mx, my, l_start, width))
                if l_start != l_end:
                    vias.append((net_name, mx, my, 0.6, 0.3))
                if abs(mx - x2) > 0.01 or abs(my - y2) > 0.01:
                    tracks.append((net_name, mx, my, x2, y2, l_end, width))

    return comps, tracks, vias


def rounded_rect_points(w: float, h: float, r: float, segs_per_corner: int = 8) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    corners = [
        (w - r, r, -math.pi / 2, 0.0),
        (w - r, h - r, 0.0, math.pi / 2),
        (r, h - r, math.pi / 2, math.pi),
        (r, r, math.pi, 3 * math.pi / 2),
    ]
    for cx, cy, a0, a1 in corners:
        for s in range(segs_per_corner + 1):
            ang = a0 + (a1 - a0) * (s / segs_per_corner)
            pts.append((round(cx + r * math.cos(ang), 4), round(cy + r * math.sin(ang), 4)))
    return pts


def write_kicad_pro() -> None:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.2,
                    "silk_line_width": 0.12,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.6,
                },
            }
        },
        "meta": {"filename": "pocketsynth.kicad_pro", "version": 1},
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
                    "clearance": 0.25,
                    "name": "Power",
                    "track_width": 0.5,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
            ]
        },
        "schematic": {"drawing": {"default_line_thickness": 6.0}},
    }
    (KICAD_DIR / "pocketsynth.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(comps: list[Component]) -> None:
    lines = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "pocketsynth_eda_gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{uid("sch_root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "PocketSynth - 4-Track Pocket Groovebox & Polyphonic MIDI Synth")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "ESP32-S3 + PCM5102A I2S DAC + MAX97220 Amp + 1.3in OLED")',
        '    (comment 2 "16 Step Keys + 16 Status LEDs + 4 Function Keys + 2 Filter Pots")',
        '  )',
        '  (lib_symbols',
    ]

    # Define reusable generic symbol templates per unique (category, pin count)
    defined_lib_syms: set[str] = set()
    for c in comps:
        sym_name = f"PocketSynth:{c.value.replace(' ', '_')}"
        if sym_name in defined_lib_syms:
            continue
        defined_lib_syms.add(sym_name)
        n_pins = len(c.pads)
        half = max(1, (n_pins + 1) // 2)
        box_h = max(5.08, half * 2.54 + 2.54)
        box_w = 10.16 if n_pins > 4 else 5.08
        lines.append(f'    (symbol "{sym_name}" (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{c.ref[0]}" (at 0 {box_h/2 + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{c.value}" (at 0 {-box_h/2 - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (symbol "{sym_name}_0_1"')
        lines.append(f'        (rectangle (start {-box_w/2:.2f} {box_h/2:.2f}) (end {box_w/2:.2f} {-box_h/2:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append('      )')
        lines.append(f'      (symbol "{sym_name}_1_1"')
        for i, p in enumerate(c.pads):
            pname = c.pin_names.get(p.num, f"P{p.num}")
            ptype = "power_in" if p.net in ("+3V3", "+3V3A", "VBUS", "GND", "AGND") else "passive"
            if i < half:
                px = -box_w / 2 - 2.54
                py = (half - 1) * 1.27 - i * 2.54
                ang = 0
            else:
                px = box_w / 2 + 2.54
                py = (half - 1) * 1.27 - (i - half) * 2.54
                ang = 180
            lines.append(
                f'        (pin {ptype} line (at {px:.2f} {py:.2f} {ang}) (length 2.54) '
                f'(name "{pname}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place symbol instances + net labels directly on every pin endpoint
    for c in comps:
        sym_name = f"PocketSynth:{c.value.replace(' ', '_')}"
        n_pins = len(c.pads)
        half = max(1, (n_pins + 1) // 2)
        box_w = 10.16 if n_pins > 4 else 5.08
        lines.append(f'  (symbol (lib_id "{sym_name}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1) (in_bom yes) (on_board yes)')
        lines.append(f'    (uuid "{uid("sch_sym_" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - 3.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + 3.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{uid(f"sch_pin_{c.ref}_{p.num}")}"))')
        lines.append('  )')

        for i, p in enumerate(c.pads):
            if i < half:
                px = c.sch_x - box_w / 2 - 2.54
                py = c.sch_y - ((half - 1) * 1.27 - i * 2.54)
            else:
                px = c.sch_x + box_w / 2 + 2.54
                py = c.sch_y - ((half - 1) * 1.27 - (i - half) * 2.54)
            if p.net and not p.net.endswith("_NC"):
                lines.append(
                    f'  (global_label "{p.net}" (shape bidirectional) (at {px:.2f} {py:.2f} 0) '
                    f'(effects (font (size 1.0 1.0))) (uuid "{uid(f"gl_{c.ref}_{p.num}")}"))'
                )
            else:
                lines.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{uid(f"nc_{c.ref}_{p.num}")}"))')

    lines.append(')')
    (KICAD_DIR / "pocketsynth.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(
    comps: list[Component],
    tracks: list[tuple[str, float, float, float, float, str, float]],
    vias: list[tuple[str, float, float, float, float]],
) -> None:
    # Build net table
    all_nets = sorted({p.net for c in comps for p in c.pads if p.net and not p.net.endswith("_NC")})
    net_id = {n: i + 1 for i, n in enumerate(all_nets)}

    lines = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "pocketsynth_eda_gen")',
        '  (generator_version "8.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "PocketSynth Rev1.0 - 125x72mm Pocket Groovebox PCB")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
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
        '  )',
        '  (setup',
        '    (pad_to_mask_clearance 0.05)',
        '    (allow_soldermask_bridges_in_footprints no)',
        '  )',
        '  (net 0 "")',
    ]
    for n, nid in net_id.items():
        lines.append(f'  (net {nid} "{n}")')

    # Edge.Cuts rounded 125 x 72 mm board outline
    outline = rounded_rect_points(BOARD_W, BOARD_H, CORNER_R, segs_per_corner=8)
    for i in range(len(outline)):
        x1, y1 = outline[i]
        x2, y2 = outline[(i + 1) % len(outline)]
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{uid(f"edge_{i}")}"))'
        )

    # Silkscreen title & labels on F.SilkS
    silk_texts = [
        ("POCKETSYNTH", 52.0, 35.5, 2.2, 0.35),
        ("OPEN-SOURCE 4-TRACK GROOVEBOX", 52.0, 38.2, 0.9, 0.15),
        ("CUTOFF", 88.0, 32.0, 1.1, 0.18),
        ("RESO / TONE", 110.0, 32.0, 1.1, 0.18),
        ("USB-C MIDI", 18.5, 10.2, 0.9, 0.15),
        ("PHONES", 106.0, 13.5, 0.9, 0.15),
        ("PLAY", 13.5, 21.0, 0.9, 0.15),
        ("TRK", 24.5, 21.0, 0.9, 0.15),
        ("SHIFT", 13.5, 32.0, 0.9, 0.15),
        ("PAT", 24.5, 32.0, 0.9, 0.15),
    ]
    for idx, (txt, tx, ty, sz, th) in enumerate(silk_texts):
        lines.append(
            f'  (gr_text "{txt}" (at {tx:.2f} {ty:.2f} 0) (layer "F.SilkS") '
            f'(uuid "{uid(f"silk_{idx}")}") (effects (font (size {sz:.2f} {sz:.2f}) (thickness {th:.2f}))))'
        )

    # Footprints
    for c in comps:
        crtyd_layer = "F.CrtYd" if c.layer == "F.Cu" else "B.CrtYd"
        silk_layer = "F.SilkS" if c.layer == "F.Cu" else "B.SilkS"
        lines.append(f'  (footprint "{c.footprint}" (layer "{c.layer}") (uuid "{uid("fp_" + c.ref)}")')
        lines.append(f'    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})')
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h/2 - 1.2:.2f} 0) (layer "{silk_layer}") (uuid "{uid("fpref_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {c.body_h/2 + 1.2:.2f} 0) (layer "{silk_layer}") hide (uuid "{uid("fpval_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        # Courtyard rectangle
        hw, hh = c.body_w / 2.0 + 0.25, c.body_h / 2.0 + 0.25
        lines.append(
            f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) '
            f'(stroke (width 0.05) (type solid)) (fill none) (layer "{crtyd_layer}") (uuid "{uid("crtyd_" + c.ref)}"))'
        )
        for p in c.pads:
            nid = net_id.get(p.net, 0)
            net_str = f'(net {nid} "{p.net}")' if nid > 0 else '(net 0 "")'
            if p.drill > 0:
                lines.append(
                    f'    (pad "{p.num}" thru_hole {p.shape} (at {p.x:.3f} {p.y:.3f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (drill {p.drill:.3f}) '
                    f'(layers "*.Cu" "*.Mask") {net_str} (uuid "{uid(f"pad_{c.ref}_{p.num}")}"))'
                )
            else:
                pl = '"F.Cu" "F.Paste" "F.Mask"' if p.layer == "F" else '"B.Cu" "B.Paste" "B.Mask"'
                lines.append(
                    f'    (pad "{p.num}" smd {p.shape} (at {p.x:.3f} {p.y:.3f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (layers {pl}) {net_str} '
                    f'(roundrect_rratio 0.2) (uuid "{uid(f"pad_{c.ref}_{p.num}")}"))'
                )
        lines.append('  )')

    # Routed copper tracks
    for idx, (net_name, x1, y1, x2, y2, lyr, width) in enumerate(tracks):
        nid = net_id.get(net_name, 0)
        lines.append(
            f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(width {width:.3f}) (layer "{lyr}") (net {nid}) (uuid "{uid(f"seg_{idx}")}"))'
        )

    # Vias
    for idx, (net_name, vx, vy, size, drill) in enumerate(vias):
        nid = net_id.get(net_name, 0)
        lines.append(
            f'  (via (at {vx:.3f} {vy:.3f}) (size {size:.3f}) (drill {drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{uid(f"via_{idx}")}"))'
        )

    # GND Copper Pour Zones on both F.Cu and B.Cu (inset 0.5mm from board outline)
    gnd_id = net_id["GND"]
    for z_idx, z_layer in enumerate(["F.Cu", "B.Cu"]):
        lines.append(f'  (zone (net {gnd_id}) (net_name "GND") (layer "{z_layer}") (uuid "{uid(f"zone_{z_idx}")}")')
        lines.append('    (hatch edge 0.5)')
        lines.append('    (connect_pads (clearance 0.25))')
        lines.append('    (min_thickness 0.2)')
        lines.append('    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.35))')
        lines.append('    (polygon (pts')
        lines.append(f'      (xy 0.5 0.5) (xy {BOARD_W - 0.5:.1f} 0.5) (xy {BOARD_W - 0.5:.1f} {BOARD_H - 0.5:.1f}) (xy 0.5 {BOARD_H - 0.5:.1f})')
        lines.append('    ))')
        lines.append('  )')

    lines.append(')')
    (KICAD_DIR / "pocketsynth.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _gcoord(val_mm: float) -> int:
    # RS-274X 4.6 format (mm * 1,000,000)
    return round(val_mm * 1_000_000)


def write_gerbers_and_drill(
    comps: list[Component],
    tracks: list[tuple[str, float, float, float, float, str, float]],
    vias: list[tuple[str, float, float, float, float]],
) -> list[Path]:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []

    def write_rs274x(filename: str, layer_comment: str, apertures: dict[int, str], ops: list[str]) -> Path:
        out = [
            f"G04 PocketSynth Rev1.0 - {layer_comment}*",
            "G04 Generated by Creative Guild Open Hardware Pipeline (MIT)*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]
        for code, defn in sorted(apertures.items()):
            out.append(f"%ADD{code}{defn}*%")
        out.extend(ops)
        out.append("M02*")
        p = GERBER_DIR / filename
        p.write_text("\n".join(out) + "\n", encoding="utf-8")
        generated.append(p)
        return p

    # Collect absolute pads per layer
    def pad_abs(c: Component, p: Pad) -> tuple[float, float]:
        rad = math.radians(c.rot)
        return (
            c.x + p.x * math.cos(rad) - p.y * math.sin(rad),
            c.y + p.x * math.sin(rad) + p.y * math.cos(rad),
        )

    # Copper layers (F.Cu -> .gtl, B.Cu -> .gbl) & Solder Masks (.gts, .gbs)
    for side, cu_ext, mask_ext, silk_ext in [
        ("F", "pocketsynth-F_Cu.gtl", "pocketsynth-F_Mask.gts", "pocketsynth-F_SilkS.gto"),
        ("B", "pocketsynth-B_Cu.gbl", "pocketsynth-B_Mask.gbs", "pocketsynth-B_SilkS.gbo"),
    ]:
        cu_ap: dict[int, str] = {10: "C,0.250000", 11: "C,0.500000", 12: "C,0.600000"}
        mask_ap: dict[int, str] = {}
        ap_lookup: dict[str, int] = {"C,0.250000": 10, "C,0.500000": 11, "C,0.600000": 12}
        mask_lookup: dict[str, int] = {}
        next_cu = 13
        next_mask = 10

        cu_ops: list[str] = []
        mask_ops: list[str] = []

        # Tracks
        for _, x1, y1, x2, y2, lyr, width in tracks:
            if lyr != f"{side}.Cu":
                continue
            code = 11 if width >= 0.45 else 10
            cu_ops.append(f"D{code}*")
            cu_ops.append(f"X{_gcoord(x1)}Y{_gcoord(BOARD_H - y1)}D02*")
            cu_ops.append(f"X{_gcoord(x2)}Y{_gcoord(BOARD_H - y2)}D01*")

        # Vias (copper ring)
        cu_ops.append("D12*")
        for _, vx, vy, _, _ in vias:
            cu_ops.append(f"X{_gcoord(vx)}Y{_gcoord(BOARD_H - vy)}D03*")

        # Pads
        for c in comps:
            for p in c.pads:
                if p.layer not in (side, "TH"):
                    continue
                ax, ay = pad_abs(c, p)
                defn = f"C,{p.w:.6f}" if p.shape == "circle" else f"R,{p.w:.6f}X{p.h:.6f}"
                if defn not in ap_lookup:
                    ap_lookup[defn] = next_cu
                    cu_ap[next_cu] = defn
                    next_cu += 1
                cu_ops.append(f"D{ap_lookup[defn]}*")
                cu_ops.append(f"X{_gcoord(ax)}Y{_gcoord(BOARD_H - ay)}D03*")

                # Solder mask opening (+0.1mm expansion)
                mdefn = f"C,{p.w + 0.1:.6f}" if p.shape == "circle" else f"R,{p.w + 0.1:.6f}X{p.h + 0.1:.6f}"
                if mdefn not in mask_lookup:
                    mask_lookup[mdefn] = next_mask
                    mask_ap[next_mask] = mdefn
                    next_mask += 1
                mask_ops.append(f"D{mask_lookup[mdefn]}*")
                mask_ops.append(f"X{_gcoord(ax)}Y{_gcoord(BOARD_H - ay)}D03*")

        write_rs274x(cu_ext, f"{side}.Cu Copper Layer", cu_ap, cu_ops)
        write_rs274x(mask_ext, f"{side}.Mask Soldermask Layer", mask_ap, mask_ops)

        # Silkscreen outlines for components on this side
        silk_ops = ["D10*"]
        for c in comps:
            if c.layer != f"{side}.Cu":
                continue
            hw, hh = c.body_w / 2.0, c.body_h / 2.0
            corners = [
                (c.x - hw, BOARD_H - (c.y - hh)),
                (c.x + hw, BOARD_H - (c.y - hh)),
                (c.x + hw, BOARD_H - (c.y + hh)),
                (c.x - hw, BOARD_H - (c.y + hh)),
            ]
            silk_ops.append(f"X{_gcoord(corners[0][0])}Y{_gcoord(corners[0][1])}D02*")
            for cx, cy in corners[1:] + [corners[0]]:
                silk_ops.append(f"X{_gcoord(cx)}Y{_gcoord(cy)}D01*")
        write_rs274x(silk_ext, f"{side}.SilkS Silkscreen Layer", {10: "C,0.150000"}, silk_ops)

    # Board outline Edge.Cuts (.gm1)
    outline = rounded_rect_points(BOARD_W, BOARD_H, CORNER_R, segs_per_corner=8)
    edge_ops = ["D10*", f"X{_gcoord(outline[0][0])}Y{_gcoord(BOARD_H - outline[0][1])}D02*"]
    for ox, oy in outline[1:] + [outline[0]]:
        edge_ops.append(f"X{_gcoord(ox)}Y{_gcoord(BOARD_H - oy)}D01*")
    write_rs274x("pocketsynth-Edge_Cuts.gm1", "Edge.Cuts 125x72mm Board Outline", {10: "C,0.150000"}, edge_ops)

    # Excellon Drill File (.drl)
    drills_by_size: dict[float, list[tuple[float, float]]] = {}
    for _, vx, vy, _, d in vias:
        drills_by_size.setdefault(round(d, 3), []).append((vx, BOARD_H - vy))
    for c in comps:
        for p in c.pads:
            if p.drill > 0:
                ax, ay = pad_abs(c, p)
                drills_by_size.setdefault(round(p.drill, 3), []).append((ax, BOARD_H - ay))

    drl = ["M48", "; PocketSynth Rev1.0 Excellon Drill File", "FMAT,2", "METRIC,TZ"]
    tool_map: dict[float, str] = {}
    for idx, dsize in enumerate(sorted(drills_by_size.keys()), start=1):
        tname = f"T{idx:02d}"
        tool_map[dsize] = tname
        drl.append(f"{tname}C{dsize:.3f}")
    drl.append("%")
    drl.append("G90")
    drl.append("G05")
    for dsize, coords in sorted(drills_by_size.items()):
        drl.append(tool_map[dsize])
        for dx, dy in coords:
            drl.append(f"X{dx:.3f}Y{dy:.3f}")
    drl.append("M30")
    drl_path = GERBER_DIR / "pocketsynth-PTH.drl"
    drl_path.write_text("\n".join(drl) + "\n", encoding="utf-8")
    generated.append(drl_path)

    # Zip archive ready for JLCPCB upload
    zip_path = MFG_DIR / "pocketsynth-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fpath in generated:
            zf.write(fpath, arcname=fpath.name)
    return generated


def write_jlcpcb_bom_and_cpl(comps: list[Component]) -> None:
    MFG_DIR.mkdir(parents=True, exist_ok=True)

    # JLCPCB BOM grouped by (value, footprint, lcsc)
    groups: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if c.category == "Mechanical":
            continue
        key = (c.value, c.footprint, c.lcsc)
        groups.setdefault(key, []).append(c.ref)

    bom_path = MFG_DIR / "jlcpcb-bom.csv"
    with bom_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity"])
        for (val, fp, lcsc), refs in sorted(groups.items(), key=lambda x: x[1][0]):
            w.writerow([val, ", ".join(refs), fp, lcsc, len(refs)])

    # JLCPCB CPL (Pick & Place)
    cpl_path = MFG_DIR / "jlcpcb-cpl.csv"
    with cpl_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if c.category == "Mechanical":
                continue
            layer_str = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{BOARD_H - c.y:.3f}mm", layer_str, f"{c.rot:.1f}"])


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    MFG_DIR.mkdir(parents=True, exist_ok=True)
    comps, tracks, vias = build_design()
    write_kicad_pro()
    write_kicad_sch(comps)
    write_kicad_pcb(comps, tracks, vias)
    gerbers = write_gerbers_and_drill(comps, tracks, vias)
    write_jlcpcb_bom_and_cpl(comps)

    print(f"Generated PocketSynth KiCad 8 project in {KICAD_DIR}")
    print(f"  Components: {len(comps)} | Tracks: {len(tracks)} | Vias: {len(vias)}")
    print(f"  Gerber/Drill files: {len(gerbers)} -> {MFG_DIR / 'pocketsynth-gerbers.zip'}")
    print(f"  JLCPCB BOM & CPL: {MFG_DIR / 'jlcpcb-bom.csv'}, {MFG_DIR / 'jlcpcb-cpl.csv'}")


if __name__ == "__main__":
    main()
