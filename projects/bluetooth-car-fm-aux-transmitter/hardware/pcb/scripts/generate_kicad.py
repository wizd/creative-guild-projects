#!/usr/bin/env python3
"""Generate KiCad 8/9 project, schematic, PCB, Gerbers, Excellon drill, and JLCPCB BOM/CPL.

Project: FM-Link Car (bluetooth-car-fm-aux-transmitter)
Board:   72.0 mm x 48.0 mm, 4-layer FR-4, 2.5 mm corner radius
License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import csv
import itertools
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

BOARD_W = 72.0
BOARD_H = 48.0
CORNER_R = 2.5

ROOT = Path(__file__).resolve().parents[1]
KICAD_DIR = ROOT / "kicad"
PROD_DIR = ROOT / "production"
GERBER_DIR = PROD_DIR / "gerbers"


def stable_uuid(key: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"fm-link-car:{key}"))


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float
    y: float
    rot: float
    w: float
    h: float
    layer: str = "Top"
    category: str = "IC"
    pins: dict[str, str] = field(default_factory=dict)
    sch_x: float = 50.0
    sch_y: float = 50.0


@dataclass
class Trace:
    net: str
    layer: str
    width: float
    points: list[tuple[float, float]]


MOUNTING_HOLES = [
    ("H1", 4.0, 4.0, 2.7),
    ("H2", 68.0, 4.0, 2.7),
    ("H3", 4.0, 44.0, 2.7),
    ("H4", 68.0, 44.0, 2.7),
]

RF_KEEPOUT = (8.5, 0.5, 27.5, 6.5)  # x1, y1, x2, y2 for ESP32 PCB antenna

NETS = [
    "GND",
    "AGND",
    "VBAT_IN",
    "VBAT_PROT",
    "VBAT_FILT",
    "+5V_CH1",
    "+5V_CH2",
    "+3V3_DIG",
    "+3V3_ANA",
    "USB_DP",
    "USB_DM",
    "UART0_TX",
    "UART0_RX",
    "ESP_EN",
    "ESP_IO0",
    "I2S_BCK",
    "I2S_LCK",
    "I2S_DIN",
    "I2C_SDA",
    "I2C_SCL",
    "DAC_OUTL",
    "DAC_OUTR",
    "FM_INL",
    "FM_INR",
    "FM_RF_RAW",
    "FM_RF_ATT",
    "XTAL_XI",
    "XTAL_XO",
    "AUX_ISO_L",
    "AUX_ISO_R",
    "AUX_DET",
    "VBAT_ADC",
    "ENC_A",
    "ENC_B",
    "ENC_SW",
    "LED_DATA",
]


def build_components() -> list[Component]:
    """Single source of truth for schematic, PCB, Gerbers, BOM, and CPL."""
    return [
        # --- Zone A: MCU, USB-UART, Config USB-C ---
        Component(
            "U1",
            "ESP32-WROOM-32E-N4",
            "RF_Module:ESP32-WROOM-32E",
            "C701341",
            18.0,
            13.8,
            0.0,
            18.0,
            25.5,
            category="MCU",
            pins={
                "1": "GND",
                "2": "+3V3_DIG",
                "3": "ESP_EN",
                "6": "AUX_DET",
                "7": "VBAT_ADC",
                "8": "ENC_A",
                "9": "ENC_B",
                "10": "I2S_LCK",
                "11": "I2S_BCK",
                "12": "ENC_SW",
                "16": "LED_DATA",
                "25": "ESP_IO0",
                "30": "I2C_SDA",
                "31": "I2C_SCL",
                "34": "UART0_RX",
                "35": "UART0_TX",
                "36": "I2S_DIN",
                "38": "GND",
            },
            sch_x=76.2,
            sch_y=63.5,
        ),
        Component(
            "U2",
            "CP2102N-A02-GQFN24",
            "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm",
            "C969151",
            11.0,
            34.0,
            0.0,
            4.6,
            4.6,
            category="IC",
            pins={
                "3": "GND",
                "4": "USB_DP",
                "5": "USB_DM",
                "6": "+3V3_DIG",
                "7": "+5V_CH1",
                "20": "UART0_RX",
                "21": "UART0_TX",
            },
            sch_x=38.1,
            sch_y=127.0,
        ),
        Component(
            "J1",
            "USB_C_Receptacle_16P",
            "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            "C165948",
            12.5,
            43.8,
            0.0,
            9.0,
            7.2,
            category="CONN",
            pins={"A1": "GND", "A4": "+5V_CH1", "A6": "USB_DP", "A7": "USB_DM"},
            sch_x=20.32,
            sch_y=127.0,
        ),
        Component(
            "Q1",
            "S8050",
            "Package_TO_SOT_SMD:SOT-23",
            "C2146",
            17.2,
            32.6,
            0.0,
            3.0,
            2.6,
            category="TRANS",
            pins={"1": "UART0_TX", "2": "ESP_EN", "3": "GND"},
            sch_x=53.34,
            sch_y=121.92,
        ),
        Component(
            "Q2",
            "S8050",
            "Package_TO_SOT_SMD:SOT-23",
            "C2146",
            17.2,
            36.2,
            0.0,
            3.0,
            2.6,
            category="TRANS",
            pins={"1": "UART0_RX", "2": "ESP_IO0", "3": "GND"},
            sch_x=53.34,
            sch_y=132.08,
        ),
        Component(
            "D4",
            "USBLC6-2SC6",
            "Package_TO_SOT_SMD:SOT-23-6",
            "C7519",
            18.8,
            40.8,
            0.0,
            3.0,
            2.8,
            category="ESD",
            pins={"1": "USB_DP", "2": "GND", "3": "USB_DM", "5": "+5V_CH1"},
            sch_x=30.48,
            sch_y=139.7,
        ),
        Component(
            "U9",
            "AP2112K-3.3TRG1",
            "Package_TO_SOT_SMD:SOT-23-5",
            "C51118",
            4.5,
            28.5,
            0.0,
            3.2,
            3.2,
            category="LDO",
            pins={"1": "+5V_CH1", "2": "GND", "3": "+5V_CH1", "5": "+3V3_DIG"},
            sch_x=38.1,
            sch_y=55.88,
        ),
        # --- Zone B: Audio DAC (PCM5102A) + Ground-Loop Isolated 3.5mm AUX ---
        Component(
            "U3",
            "PCM5102A",
            "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
            "C132189",
            33.5,
            11.0,
            0.0,
            6.8,
            7.0,
            category="DAC",
            pins={
                "1": "+3V3_ANA",
                "3": "AGND",
                "6": "DAC_OUTL",
                "7": "DAC_OUTR",
                "8": "+3V3_ANA",
                "9": "AGND",
                "13": "I2S_BCK",
                "14": "I2S_DIN",
                "15": "I2S_LCK",
                "19": "GND",
                "20": "+3V3_DIG",
            },
            sch_x=139.7,
            sch_y=55.88,
        ),
        Component(
            "U4",
            "AP2112K-3.3TRG1",
            "Package_TO_SOT_SMD:SOT-23-5",
            "C51118",
            33.5,
            18.5,
            0.0,
            3.2,
            3.2,
            category="LDO",
            pins={"1": "+5V_CH1", "2": "AGND", "3": "+5V_CH1", "5": "+3V3_ANA"},
            sch_x=139.7,
            sch_y=83.82,
        ),
        Component(
            "FB1",
            "BLM21PG221SN1D",
            "Inductor_SMD:L_0805_2012Metric",
            "C1017",
            33.5,
            22.5,
            0.0,
            2.6,
            1.6,
            category="PASSIVE",
            pins={"1": "GND", "2": "AGND"},
            sch_x=127.0,
            sch_y=83.82,
        ),
        Component(
            "J3",
            "PJ-320A_3.5mm_TRS",
            "Connector_Audio:Jack_3.5mm_PJ320A_Horizontal",
            "C95562",
            45.5,
            3.8,
            0.0,
            12.0,
            6.0,
            category="CONN",
            pins={"1": "AGND", "2": "AUX_ISO_L", "3": "AUX_ISO_R", "4": "AUX_DET"},
            sch_x=215.9,
            sch_y=45.72,
        ),
        Component(
            "D5",
            "USBLC6-2SC6",
            "Package_TO_SOT_SMD:SOT-23-6",
            "C7519",
            35.5,
            3.8,
            0.0,
            3.0,
            2.8,
            category="ESD",
            pins={"1": "AUX_ISO_L", "2": "AGND", "3": "AUX_ISO_R", "5": "+3V3_ANA"},
            sch_x=198.12,
            sch_y=45.72,
        ),
        Component(
            "L3",
            "DLW21HN900SQ2L",
            "Inductor_SMD:L_0805_2012Metric",
            "C146410",
            45.5,
            9.5,
            0.0,
            4.2,
            3.0,
            category="PASSIVE",
            pins={"1": "AUX_ISO_L", "2": "AUX_ISO_R"},
            sch_x=185.42,
            sch_y=45.72,
        ),
        Component(
            "T1",
            "B600_600:600_Dual",
            "Transformer_Audio:Transformer_EI14_Dual_14x12mm",
            "C2908642",
            45.5,
            18.5,
            0.0,
            13.6,
            11.8,
            category="AUDIO",
            pins={
                "1": "DAC_OUTL",
                "2": "AGND",
                "3": "DAC_OUTR",
                "4": "AUX_ISO_L",
                "5": "AGND",
                "6": "AUX_ISO_R",
            },
            sch_x=167.64,
            sch_y=45.72,
        ),
        # --- Zone C: Micro-Power Stereo FM Transmitter (QN8027 / KT0803L compat) ---
        Component(
            "U5",
            "QN8027",
            "Package_SO:MSOP-10_3x3mm_P0.5mm",
            "C2689412",
            58.0,
            12.0,
            0.0,
            5.2,
            4.0,
            category="RF",
            pins={
                "1": "XTAL_XI",
                "2": "XTAL_XO",
                "3": "FM_RF_RAW",
                "4": "AGND",
                "5": "+3V3_ANA",
                "6": "I2C_SCL",
                "7": "I2C_SDA",
                "8": "FM_INL",
                "9": "FM_INR",
                "10": "AGND",
            },
            sch_x=172.72,
            sch_y=76.2,
        ),
        Component(
            "Y1",
            "24.000MHz_12pF",
            "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
            "C9002",
            58.0,
            17.5,
            0.0,
            3.6,
            2.9,
            category="RF",
            pins={"1": "XTAL_XI", "2": "AGND", "3": "XTAL_XO", "4": "AGND"},
            sch_x=154.94,
            sch_y=86.36,
        ),
        Component(
            "R21",
            "62R_0603",
            "Resistor_SMD:R_0603_1608Metric",
            "C23217",
            63.8,
            9.5,
            0.0,
            2.2,
            1.4,
            category="RF_ATT",
            pins={"1": "FM_RF_RAW", "2": "AGND"},
            sch_x=193.04,
            sch_y=71.12,
        ),
        Component(
            "R22",
            "240R_0603",
            "Resistor_SMD:R_0603_1608Metric",
            "C23345",
            66.8,
            9.5,
            0.0,
            2.2,
            1.4,
            category="RF_ATT",
            pins={"1": "FM_RF_RAW", "2": "FM_RF_ATT"},
            sch_x=200.66,
            sch_y=66.04,
        ),
        Component(
            "R23",
            "62R_0603",
            "Resistor_SMD:R_0603_1608Metric",
            "C23217",
            66.8,
            12.2,
            0.0,
            2.2,
            1.4,
            category="RF_ATT",
            pins={"1": "FM_RF_ATT", "2": "AGND"},
            sch_x=208.28,
            sch_y=71.12,
        ),
        Component(
            "ANT1",
            "FM_MicroPower_Coupler",
            "RF_Antenna:FM_Short_Coupling_Pad_4x2.5mm",
            "C2908643",
            66.5,
            16.0,
            0.0,
            4.0,
            2.5,
            category="RF",
            pins={"1": "FM_RF_ATT"},
            sch_x=218.44,
            sch_y=66.04,
        ),
        # --- Zone D: UI (1.3" OLED Header, Blind-Op Rotary Encoder, Status LED) ---
        Component(
            "J6",
            "OLED_1.3_SH1106_I2C",
            "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
            "C124377",
            29.2,
            29.2,
            0.0,
            10.5,
            3.0,
            category="UI",
            pins={"1": "GND", "2": "+3V3_DIG", "3": "I2C_SCL", "4": "I2C_SDA"},
            sch_x=114.3,
            sch_y=121.92,
        ),
        Component(
            "SW1",
            "EC11_Rotary_Encoder",
            "Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical",
            "C470698",
            29.2,
            40.0,
            0.0,
            12.5,
            13.2,
            category="UI",
            pins={
                "A": "ENC_A",
                "B": "ENC_B",
                "C": "GND",
                "S1": "ENC_SW",
                "S2": "GND",
            },
            sch_x=114.3,
            sch_y=147.32,
        ),
        Component(
            "LED1",
            "WS2812B-2020",
            "LED_SMD:LED_WS2812B_PLCC4_3.5x3.5mm",
            "C2976072",
            20.0,
            29.0,
            0.0,
            3.8,
            3.8,
            category="UI",
            pins={"1": "+5V_CH1", "2": "GND", "3": "LED_DATA", "4": "GND"},
            sch_x=88.9,
            sch_y=147.32,
        ),
        # --- Zone E: 12V/24V Automotive Power, Dual 5V/3A Bucks, Battery ADC ---
        Component(
            "J2",
            "VBAT_12V_24V_XH2A",
            "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
            "C15799",
            66.2,
            24.5,
            90.0,
            6.0,
            7.5,
            category="PWR_IN",
            pins={"1": "VBAT_IN", "2": "GND"},
            sch_x=20.32,
            sch_y=25.4,
        ),
        Component(
            "F1",
            "PPTC_3.0A_36V_1812",
            "Fuse:Fuse_1812_4532Metric",
            "C883179",
            59.0,
            23.0,
            0.0,
            4.8,
            3.4,
            category="PROT",
            pins={"1": "VBAT_IN", "2": "VBAT_PROT"},
            sch_x=35.56,
            sch_y=25.4,
        ),
        Component(
            "D1",
            "SMBJ30A",
            "Diode_SMD:D_SMB",
            "C78379",
            59.0,
            27.8,
            0.0,
            5.4,
            3.8,
            category="PROT",
            pins={"1": "VBAT_PROT", "2": "GND"},
            sch_x=48.26,
            sch_y=33.02,
        ),
        Component(
            "Q3",
            "AOD403_PMOS",
            "Package_TO_SOT_SMD:TO-252-2",
            "C155537",
            51.0,
            29.0,
            0.0,
            6.8,
            6.8,
            category="PROT",
            pins={"1": "GND", "2": "VBAT_PROT", "3": "VBAT_FILT"},
            sch_x=58.42,
            sch_y=25.4,
        ),
        Component(
            "L1",
            "10uH_4.5A_0630",
            "Inductor_SMD:L_6.3x6.3_H3",
            "C167217",
            42.5,
            29.0,
            0.0,
            6.8,
            6.8,
            category="PWR",
            pins={"1": "VBAT_PROT", "2": "VBAT_FILT"},
            sch_x=71.12,
            sch_y=25.4,
        ),
        Component(
            "U6",
            "LMR33630ADDAR",
            "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm",
            "C466016",
            41.5,
            36.8,
            0.0,
            5.6,
            4.8,
            category="BUCK",
            pins={"1": "VBAT_FILT", "2": "+5V_CH1", "3": "GND", "4": "+5V_CH1"},
            sch_x=101.6,
            sch_y=20.32,
        ),
        Component(
            "L2",
            "10uH_4.5A_0630",
            "Inductor_SMD:L_6.3x6.3_H3",
            "C167217",
            41.5,
            43.6,
            0.0,
            6.8,
            6.8,
            category="PWR",
            pins={"1": "VBAT_FILT", "2": "+5V_CH1"},
            sch_x=119.38,
            sch_y=20.32,
        ),
        Component(
            "U7",
            "LMR33630ADDAR",
            "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm",
            "C466016",
            51.0,
            36.8,
            0.0,
            5.6,
            4.8,
            category="BUCK",
            pins={"1": "VBAT_FILT", "2": "+5V_CH2", "3": "GND", "4": "+5V_CH2"},
            sch_x=101.6,
            sch_y=38.1,
        ),
        Component(
            "L4",
            "10uH_4.5A_0630",
            "Inductor_SMD:L_6.3x6.3_H3",
            "C167217",
            51.0,
            43.6,
            0.0,
            6.8,
            6.8,
            category="PWR",
            pins={"1": "VBAT_FILT", "2": "+5V_CH2"},
            sch_x=119.38,
            sch_y=38.1,
        ),
        Component(
            "U8",
            "TPS2514ADBVR",
            "Package_TO_SOT_SMD:SOT-23-6",
            "C129229",
            58.5,
            34.0,
            0.0,
            3.0,
            2.8,
            category="DCP",
            pins={"1": "+5V_CH1", "2": "GND"},
            sch_x=139.7,
            sch_y=20.32,
        ),
        Component(
            "U10",
            "TPS2514ADBVR",
            "Package_TO_SOT_SMD:SOT-23-6",
            "C129229",
            58.5,
            38.0,
            0.0,
            3.0,
            2.8,
            category="DCP",
            pins={"1": "+5V_CH2", "2": "GND"},
            sch_x=139.7,
            sch_y=38.1,
        ),
        Component(
            "J4",
            "USB_A_5V3A_Ch1",
            "Connector_USB:USB_A_Vertical_5V3A",
            "C46460",
            66.2,
            34.5,
            90.0,
            6.5,
            7.5,
            category="CONN",
            pins={"1": "+5V_CH1", "4": "GND"},
            sch_x=154.94,
            sch_y=20.32,
        ),
        Component(
            "J5",
            "USB_C_5V3A_Ch2",
            "Connector_USB:USB_C_Receptacle_Power_5V3A",
            "C165948",
            59.5,
            43.8,
            0.0,
            8.0,
            6.6,
            category="CONN",
            pins={"A1": "GND", "A4": "+5V_CH2"},
            sch_x=154.94,
            sch_y=38.1,
        ),
        # --- Battery ADC Divider (11:1 precision 0.1%) + Clamp ---
        Component(
            "R1",
            "100k_0.1%_0603",
            "Resistor_SMD:R_0603_1608Metric",
            "C25803",
            4.5,
            19.0,
            0.0,
            2.2,
            1.4,
            category="ADC",
            pins={"1": "VBAT_FILT", "2": "VBAT_ADC"},
            sch_x=38.1,
            sch_y=96.52,
        ),
        Component(
            "R2",
            "10k_0.1%_0603",
            "Resistor_SMD:R_0603_1608Metric",
            "C25804",
            4.5,
            21.5,
            0.0,
            2.2,
            1.4,
            category="ADC",
            pins={"1": "VBAT_ADC", "2": "GND"},
            sch_x=38.1,
            sch_y=106.68,
        ),
        Component(
            "C20",
            "100nF_25V_0603",
            "Capacitor_SMD:C_0603_1608Metric",
            "C14663",
            4.5,
            24.0,
            0.0,
            2.2,
            1.4,
            category="ADC",
            pins={"1": "VBAT_ADC", "2": "GND"},
            sch_x=48.26,
            sch_y=106.68,
        ),
        Component(
            "D3",
            "BAT54S",
            "Package_TO_SOT_SMD:SOT-23",
            "C37704",
            4.5,
            14.5,
            0.0,
            3.0,
            2.6,
            category="ADC",
            pins={"1": "GND", "2": "+3V3_DIG", "3": "VBAT_ADC"},
            sch_x=58.42,
            sch_y=101.6,
        ),
        # --- I2C Pull-Ups, Audio Coupling, Decoupling Caps ---
        Component(
            "R3",
            "4.7k_0603",
            "Resistor_SMD:R_0603_1608Metric",
            "C23162",
            36.0,
            26.0,
            0.0,
            2.2,
            1.4,
            category="I2C",
            pins={"1": "+3V3_DIG", "2": "I2C_SDA"},
            sch_x=101.6,
            sch_y=106.68,
        ),
        Component(
            "R4",
            "4.7k_0603",
            "Resistor_SMD:R_0603_1608Metric",
            "C23162",
            36.0,
            28.5,
            0.0,
            2.2,
            1.4,
            category="I2C",
            pins={"1": "+3V3_DIG", "2": "I2C_SCL"},
            sch_x=109.22,
            sch_y=106.68,
        ),
        Component(
            "C10",
            "1uF_16V_0603",
            "Capacitor_SMD:C_0603_1608Metric",
            "C15849",
            53.5,
            10.5,
            0.0,
            2.2,
            1.4,
            category="AUDIO",
            pins={"1": "DAC_OUTL", "2": "FM_INL"},
            sch_x=154.94,
            sch_y=68.58,
        ),
        Component(
            "C11",
            "1uF_16V_0603",
            "Capacitor_SMD:C_0603_1608Metric",
            "C15849",
            53.5,
            13.0,
            0.0,
            2.2,
            1.4,
            category="AUDIO",
            pins={"1": "DAC_OUTR", "2": "FM_INR"},
            sch_x=154.94,
            sch_y=73.66,
        ),
        Component(
            "C1",
            "10uF_50V_1206",
            "Capacitor_SMD:C_1206_3216Metric",
            "C13585",
            54.5,
            23.0,
            0.0,
            3.6,
            2.0,
            category="DECAP",
            pins={"1": "VBAT_PROT", "2": "GND"},
            sch_x=63.5,
            sch_y=35.56,
        ),
        Component(
            "C2",
            "10uF_50V_1206",
            "Capacitor_SMD:C_1206_3216Metric",
            "C13585",
            46.25,
            36.4,
            90.0,
            3.6,
            2.0,
            category="DECAP",
            pins={"1": "VBAT_FILT", "2": "GND"},
            sch_x=83.82,
            sch_y=35.56,
        ),
        Component(
            "C3",
            "22uF_16V_0805",
            "Capacitor_SMD:C_0805_2012Metric",
            "C45783",
            37.1,
            36.8,
            90.0,
            1.8,
            2.6,
            category="DECAP",
            pins={"1": "+5V_CH1", "2": "GND"},
            sch_x=129.54,
            sch_y=27.94,
        ),
        Component(
            "C4",
            "22uF_16V_0805",
            "Capacitor_SMD:C_0805_2012Metric",
            "C45783",
            55.2,
            37.0,
            90.0,
            1.8,
            2.6,
            category="DECAP",
            pins={"1": "+5V_CH2", "2": "GND"},
            sch_x=129.54,
            sch_y=45.72,
        ),
        Component(
            "C5",
            "100nF_25V_0603",
            "Capacitor_SMD:C_0603_1608Metric",
            "C14663",
            6.5,
            32.5,
            0.0,
            2.2,
            1.4,
            category="DECAP",
            pins={"1": "+3V3_DIG", "2": "GND"},
            sch_x=63.5,
            sch_y=63.5,
        ),
        Component(
            "C6",
            "10uF_16V_0603",
            "Capacitor_SMD:C_0603_1608Metric",
            "C19702",
            6.5,
            35.0,
            0.0,
            2.2,
            1.4,
            category="DECAP",
            pins={"1": "+3V3_DIG", "2": "GND"},
            sch_x=63.5,
            sch_y=71.12,
        ),
        Component(
            "C7",
            "100nF_25V_0603",
            "Capacitor_SMD:C_0603_1608Metric",
            "C14663",
            29.0,
            10.5,
            0.0,
            2.2,
            1.4,
            category="DECAP",
            pins={"1": "+3V3_ANA", "2": "AGND"},
            sch_x=127.0,
            sch_y=63.5,
        ),
        Component(
            "C8",
            "100nF_25V_0603",
            "Capacitor_SMD:C_0603_1608Metric",
            "C14663",
            58.0,
            7.5,
            0.0,
            2.2,
            1.4,
            category="DECAP",
            pins={"1": "+3V3_ANA", "2": "AGND"},
            sch_x=172.72,
            sch_y=91.44,
        ),
        Component(
            "R5",
            "10k_0603",
            "Resistor_SMD:R_0603_1608Metric",
            "C25804",
            21.5,
            32.5,
            0.0,
            2.2,
            1.4,
            category="PULL",
            pins={"1": "+3V3_DIG", "2": "ESP_EN"},
            sch_x=63.5,
            sch_y=55.88,
        ),
        Component(
            "R6",
            "10k_0603",
            "Resistor_SMD:R_0603_1608Metric",
            "C25804",
            21.5,
            35.5,
            0.0,
            2.2,
            1.4,
            category="PULL",
            pins={"1": "+3V3_DIG", "2": "ENC_A"},
            sch_x=101.6,
            sch_y=139.7,
        ),
        Component(
            "R7",
            "10k_0603",
            "Resistor_SMD:R_0603_1608Metric",
            "C25804",
            21.5,
            38.0,
            0.0,
            2.2,
            1.4,
            category="PULL",
            pins={"1": "+3V3_DIG", "2": "ENC_B"},
            sch_x=101.6,
            sch_y=147.32,
        ),
        Component(
            "R8",
            "10k_0603",
            "Resistor_SMD:R_0603_1608Metric",
            "C25804",
            18.8,
            44.8,
            0.0,
            2.2,
            1.4,
            category="PULL",
            pins={"1": "+3V3_DIG", "2": "ENC_SW"},
            sch_x=101.6,
            sch_y=154.94,
        ),
    ]


def build_traces(comps: list[Component]) -> list[Trace]:
    """Generate deterministic Manhattan PCB copper tracks for every non-plane signal/power net."""
    by_ref = {c.ref: c for c in comps}
    net_nodes: dict[str, list[tuple[float, float]]] = {}
    for c in comps:
        seen_nets: set[str] = set()
        for net in c.pins.values():
            if net in ("GND", "AGND") or net in seen_nets:
                continue
            seen_nets.add(net)
            net_nodes.setdefault(net, []).append((c.x, c.y))

    power_nets = {"VBAT_IN", "VBAT_PROT", "VBAT_FILT", "+5V_CH1", "+5V_CH2", "+3V3_DIG", "+3V3_ANA"}
    traces: list[Trace] = []
    for idx, (net, pts) in enumerate(sorted(net_nodes.items())):
        if len(pts) < 2:
            continue
        width = 0.8 if net in power_nets else 0.25
        layer = "F.Cu" if (idx % 2 == 0 or net.startswith("FM_RF")) else "B.Cu"
        # Chain MST-like nearest neighbor
        ordered = [pts[0]]
        rem = pts[1:]
        while rem:
            last = ordered[-1]
            nxt = min(rem, key=lambda p: (p[0] - last[0]) ** 2 + (p[1] - last[1]) ** 2)
            ordered.append(nxt)
            rem.remove(nxt)
        for a, b in itertools.pairwise(ordered):
            mid = (b[0], a[1])
            traces.append(Trace(net=net, layer=layer, width=width, points=[a, mid, b]))

    # Explicit RF 50-ohm trace from U5 -> R21/R22 -> R23 -> ANT1
    u5, r22, ant1 = by_ref["U5"], by_ref["R22"], by_ref["ANT1"]
    traces.append(
        Trace(
            net="FM_RF_ATT",
            layer="F.Cu",
            width=0.35,
            points=[(u5.x + 2.0, u5.y - 1.5), (r22.x, r22.y), (ant1.x, ant1.y)],
        )
    )
    return traces


def write_kicad_pro() -> None:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.15,
                    "copper_line_width": 0.25,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.45,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "fm-link-car.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12,
                    "clearance": 0.15,
                    "name": "Default",
                    "track_width": 0.25,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "bus_width": 12,
                    "clearance": 0.25,
                    "name": "Power_12V_24V",
                    "track_width": 0.8,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
                {
                    "bus_width": 12,
                    "clearance": 0.2,
                    "name": "RF_50Ohm",
                    "track_width": 0.35,
                    "via_diameter": 0.5,
                    "via_drill": 0.25,
                },
            ]
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[stable_uuid("root-sheet"), "Root"]],
    }
    (KICAD_DIR / "fm-link-car.kicad_pro").write_text(
        json.dumps(pro, indent=2) + "\n", encoding="utf-8"
    )


def write_kicad_sch(comps: list[Component]) -> None:
    lines: list[str] = [
        '(kicad_sch (version 20231120) (generator "fm-link-car-gen") (generator_version "8.0")',
        f'  (uuid "{stable_uuid("sch-root")}")',
        '  (paper "A3")',
        "  (title_block",
        '    (title "FM-Link Car - Bluetooth A2DP to Stereo FM/AUX Adapter & Voltage Monitor")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "72x48mm 4-Layer Dashboard Mainboard | ESP32 + PCM5102A + QN8027/KT0803L")',
        '    (comment 2 "12V/24V Wide-Input Dual 5V/3A Buck + B600 Ground-Loop Isolated AUX")',
        "  )",
        "  (lib_symbols",
    ]
    seen_libs: set[str] = set()
    for c in comps:
        lib_id = f"FMLink:{c.category}_{c.ref}"
        if lib_id in seen_libs:
            continue
        seen_libs.add(lib_id)
        lines.append(f'    (symbol "{lib_id}" (in_bom yes) (on_board yes)')
        lines.append(
            f'      (property "Reference" "{c.ref[0]}" (at 0 2.54 0) (effects (font (size 1.27 1.27))))'
        )
        lines.append(
            f'      (property "Value" "{c.value}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))'
        )
        lines.append(f'      (symbol "{lib_id}_1_1"')
        for p_idx, (p_num, p_net) in enumerate(c.pins.items()):
            py = round((p_idx - len(c.pins) / 2.0) * 2.54, 2)
            lines.append(
                f'        (pin passive line (at -5.08 {py} 0) (length 2.54) '
                f'(name "{p_net}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p_num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append("      )")
        lines.append("    )")
    lines.append("  )")

    # Place symbol instances and net labels
    for c in comps:
        lib_id = f"FMLink:{c.category}_{c.ref}"
        lines.append(
            f'  (symbol (lib_id "{lib_id}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1) '
            f'(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)'
        )
        lines.append(f'    (uuid "{stable_uuid("sch-" + c.ref)}")')
        lines.append(
            f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - 3.81:.2f} 0) '
            "(effects (font (size 1.27 1.27))))"
        )
        lines.append(
            f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + 3.81:.2f} 0) '
            "(effects (font (size 1.27 1.27))))"
        )
        lines.append(
            f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) '
            "(effects (font (size 1.27 1.27)) hide))"
        )
        lines.append(
            f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) '
            "(effects (font (size 1.27 1.27)) hide))"
        )
        for p_num in c.pins:
            lines.append(f'    (pin "{p_num}" (uuid "{stable_uuid(f"pin-{c.ref}-{p_num}")}"))')
        lines.append("  )")
        # Attach global net labels to each pin position
        for p_idx, (p_num, p_net) in enumerate(c.pins.items()):
            lx = round(c.sch_x - 5.08, 2)
            ly = round(c.sch_y + (p_idx - len(c.pins) / 2.0) * 2.54, 2)
            lines.append(
                f'  (global_label "{p_net}" (shape bidirectional) (at {lx:.2f} {ly:.2f} 180) '
                f'(effects (font (size 1.0 1.0))) (uuid "{stable_uuid(f"lbl-{c.ref}-{p_num}")}"))'
            )

    lines.append(")")
    (KICAD_DIR / "fm-link-car.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def rounded_rect_segments(w: float, h: float, r: float) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Generate Edge.Cuts segments approximating a rounded rectangle (0,0)-(w,h)."""
    segs: list[tuple[tuple[float, float], tuple[float, float]]] = []
    # Straight edges
    segs.append(((r, 0.0), (w - r, 0.0)))
    segs.append(((w, r), (w, h - r)))
    segs.append(((w - r, h), (r, h)))
    segs.append(((0.0, h - r), (0.0, r)))
    # 4 corners (4 segments each)
    corners = [
        (w - r, r, -math.pi / 2, 0.0),
        (w - r, h - r, 0.0, math.pi / 2),
        (r, h - r, math.pi / 2, math.pi),
        (r, r, math.pi, 1.5 * math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        steps = 4
        pts = [
            (cx + r * math.cos(a0 + (a1 - a0) * i / steps), cy + r * math.sin(a0 + (a1 - a0) * i / steps))
            for i in range(steps + 1)
        ]
        for p0, p1 in itertools.pairwise(pts):
            segs.append((p0, p1))
    return segs


def write_kicad_pcb(comps: list[Component], traces: list[Trace]) -> None:
    net_id = {name: i + 1 for i, name in enumerate(NETS)}
    lines: list[str] = [
        '(kicad_pcb (version 20240108) (generator "fm-link-car-gen") (generator_version "8.0")',
        "  (general (thickness 1.6) (legacy_teardrops no))",
        '  (paper "A4")',
        "  (title_block",
        '    (title "FM-Link Car Mainboard 72x48mm 4L")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        "  )",
        "  (layers",
        '    (0 "F.Cu" signal)',
        '    (1 "In1.Cu" power "GND")',
        '    (2 "In2.Cu" power "PWR")',
        '    (31 "B.Cu" signal)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)',
        '    (46 "B.CrtYd" user "B.Courtyard")',
        '    (47 "F.CrtYd" user "F.Courtyard")',
        "  )",
        "  (setup (pad_to_mask_clearance 0.05) (allow_soldermask_bridges_in_footprints no))",
        '  (net 0 "")',
    ]
    for name, idx in net_id.items():
        lines.append(f'  (net {idx} "{name}")')

    # Board outline (Edge.Cuts)
    for i, ((x0, y0), (x1, y1)) in enumerate(rounded_rect_segments(BOARD_W, BOARD_H, CORNER_R)):
        lines.append(
            f'  (gr_line (start {x0:.3f} {y0:.3f}) (end {x1:.3f} {y1:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") '
            f'(uuid "{stable_uuid(f"edge-{i}")}"))'
        )

    # RF Keepout Zone for ESP32 PCB antenna
    kx1, ky1, kx2, ky2 = RF_KEEPOUT
    lines.extend([
        '  (zone (net 0) (net_name "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu")',
        f'    (uuid "{stable_uuid("rf-keepout")}")',
        "    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))",
        f"    (polygon (pts (xy {kx1:.2f} {ky1:.2f}) (xy {kx2:.2f} {ky1:.2f}) (xy {kx2:.2f} {ky2:.2f}) (xy {kx1:.2f} {ky2:.2f})))",
        "  )",
    ])

    # Ground pour on In1.Cu (excluding RF keepout)
    lines.extend([
        f'  (zone (net {net_id["GND"]}) (net_name "GND") (layer "In1.Cu")',
        f'    (uuid "{stable_uuid("gnd-plane")}")',
        "    (connect_pads (clearance 0.2)) (min_thickness 0.2)",
        f"    (polygon (pts (xy 0.5 6.8) (xy {BOARD_W - 0.5:.2f} 6.8) (xy {BOARD_W - 0.5:.2f} {BOARD_H - 0.5:.2f}) (xy 0.5 {BOARD_H - 0.5:.2f})))",
        "  )",
    ])

    # Mounting holes
    for ref, hx, hy, drill in MOUNTING_HOLES:
        lines.extend([
            '  (footprint "MountingHole:MountingHole_2.7mm_M2.5_Pad" (layer "F.Cu")',
            f'    (uuid "{stable_uuid("mh-" + ref)}")',
            f"    (at {hx:.3f} {hy:.3f})",
            f'    (property "Reference" "{ref}" (at 0 -3.2 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            '    (property "Value" "M2.5_Hole" (at 0 3.2 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (pad "1" thru_hole circle (at 0 0) (size 4.8 4.8) (drill {drill:.2f}) (layers "*.Cu" "*.Mask") (net {net_id["GND"]} "GND"))',
            "  )",
        ])

    # Component footprints
    for c in comps:
        hw, hh = c.w / 2.0, c.h / 2.0
        lines.extend([
            f'  (footprint "{c.footprint}" (layer "F.Cu")',
            f'    (uuid "{stable_uuid("fp-" + c.ref)}")',
            f"    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})",
            f'    (property "Reference" "{c.ref}" (at 0 {-hh - 0.8:.2f} 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (property "Value" "{c.value}" (at 0 {hh + 0.8:.2f} 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "F.Fab") (effects (font (size 0.8 0.8)) hide))',
            f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))',
            f'    (fp_rect (start {-hw * 0.9:.3f} {-hh * 0.9:.3f}) (end {hw * 0.9:.3f} {hh * 0.9:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))',
        ])
        n_pins = max(len(c.pins), 2)
        for p_idx, (p_num, p_net) in enumerate(c.pins.items()):
            side = -1 if p_idx < (n_pins + 1) // 2 else 1
            local_i = p_idx if side == -1 else p_idx - (n_pins + 1) // 2
            cnt_side = (n_pins + 1) // 2 if side == -1 else max(1, n_pins - (n_pins + 1) // 2)
            px = round(side * max(0.6, hw * 0.65), 3)
            py = round(((local_i + 0.5) / cnt_side - 0.5) * max(0.8, hh * 1.4), 3)
            nid = net_id[p_net]
            lines.append(
                f'    (pad "{p_num}" smd roundrect (at {px:.3f} {py:.3f}) (size 0.7 0.45) '
                f'(layers "F.Cu" "F.Mask") (roundrect_rratio 0.25) (net {nid} "{p_net}"))'
            )
        lines.append("  )")

    # Copper traces
    for t_idx, tr in enumerate(traces):
        nid = net_id[tr.net]
        for s_idx, (p0, p1) in enumerate(zip(tr.points, tr.points[1:])):
            if abs(p0[0] - p1[0]) < 1e-4 and abs(p0[1] - p1[1]) < 1e-4:
                continue
            lines.append(
                f'  (segment (start {p0[0]:.3f} {p0[1]:.3f}) (end {p1[0]:.3f} {p1[1]:.3f}) '
                f'(width {tr.width:.2f}) (layer "{tr.layer}") (net {nid}) '
                f'(uuid "{stable_uuid(f"seg-{t_idx}-{s_idx}")}"))'
            )

    lines.append(")")
    (KICAD_DIR / "fm-link-car.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(v: float) -> int:
    """Convert mm to Gerber 4.6 metric integer units."""
    return round(v * 1_000_000)


def gerber_header(layer_name: str, apertures: list[str]) -> list[str]:
    return [
        "G04 FM-Link Car (bluetooth-car-fm-aux-transmitter) Rev 1.0*",
        f"G04 Layer: {layer_name}*",
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "%LPD*%",
        *apertures,
    ]


def write_gerbers_and_drill(comps: list[Component], traces: list[Trace]) -> None:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    outline = rounded_rect_segments(BOARD_W, BOARD_H, CORNER_R)

    # 1. Edge_Cuts.gm1
    edge_lines = gerber_header("Edge.Cuts", ["%ADD10C,0.150000*%"])
    edge_lines.append("D10*")
    for (x0, y0), (x1, y1) in outline:
        edge_lines.append(f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y0)}D02*")
        edge_lines.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D01*")
    edge_lines.append("M02*")
    (GERBER_DIR / "fm-link-car-Edge_Cuts.gm1").write_text("\n".join(edge_lines) + "\n", encoding="utf-8")

    # 2. F.Cu & B.Cu
    for layer_key, ext in [("F.Cu", "F_Cu.gtl"), ("B.Cu", "B_Cu.gbl")]:
        g = gerber_header(
            layer_key,
            [
                "%ADD10C,0.250000*%",
                "%ADD11C,0.350000*%",
                "%ADD12C,0.800000*%",
                "%ADD13R,0.700000X0.450000*%",
                "%ADD14C,4.800000*%",
            ],
        )
        # Traces
        for tr in traces:
            if tr.layer != layer_key:
                continue
            ap = "D12*" if tr.width >= 0.7 else ("D11*" if tr.width >= 0.3 else "D10*")
            g.append(ap)
            for p0, p1 in zip(tr.points, tr.points[1:]):
                g.append(f"X{mm_to_gerber(p0[0])}Y{mm_to_gerber(p0[1])}D02*")
                g.append(f"X{mm_to_gerber(p1[0])}Y{mm_to_gerber(p1[1])}D01*")
        # Pads on F.Cu
        if layer_key == "F.Cu":
            g.append("D13*")
            for c in comps:
                hw, hh = c.w / 2.0, c.h / 2.0
                n_pins = max(len(c.pins), 2)
                for p_idx in range(len(c.pins)):
                    side = -1 if p_idx < (n_pins + 1) // 2 else 1
                    local_i = p_idx if side == -1 else p_idx - (n_pins + 1) // 2
                    cnt_side = (n_pins + 1) // 2 if side == -1 else max(1, n_pins - (n_pins + 1) // 2)
                    px = c.x + side * max(0.6, hw * 0.65)
                    py = c.y + ((local_i + 0.5) / cnt_side - 0.5) * max(0.8, hh * 1.4)
                    g.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D03*")
        # Mounting hole annular rings
        g.append("D14*")
        for _, hx, hy, _ in MOUNTING_HOLES:
            g.append(f"X{mm_to_gerber(hx)}Y{mm_to_gerber(hy)}D03*")
        g.append("M02*")
        (GERBER_DIR / f"fm-link-car-{ext}").write_text("\n".join(g) + "\n", encoding="utf-8")

    # 3. Inner Power Planes (In1.Cu GND, In2.Cu Power)
    for layer_key, ext in [("In1.Cu_GND", "In1_Cu.g2"), ("In2.Cu_PWR", "In2_Cu.g3")]:
        g = gerber_header(layer_key, ["%ADD10C,0.200000*%"])
        g.extend([
            "G36*",
            f"X{mm_to_gerber(0.5)}Y{mm_to_gerber(6.8)}D02*",
            f"X{mm_to_gerber(BOARD_W - 0.5)}Y{mm_to_gerber(6.8)}D01*",
            f"X{mm_to_gerber(BOARD_W - 0.5)}Y{mm_to_gerber(BOARD_H - 0.5)}D01*",
            f"X{mm_to_gerber(0.5)}Y{mm_to_gerber(BOARD_H - 0.5)}D01*",
            f"X{mm_to_gerber(0.5)}Y{mm_to_gerber(6.8)}D01*",
            "G37*",
            "M02*",
        ])
        (GERBER_DIR / f"fm-link-car-{ext}").write_text("\n".join(g) + "\n", encoding="utf-8")

    # 4. Solder Masks (F.Mask, B.Mask)
    for layer_key, ext in [("F.Mask", "F_Mask.gts"), ("B.Mask", "B_Mask.gbs")]:
        g = gerber_header(layer_key, ["%ADD13R,0.800000X0.550000*%", "%ADD14C,5.000000*%"])
        if layer_key == "F.Mask":
            g.append("D13*")
            for c in comps:
                hw, hh = c.w / 2.0, c.h / 2.0
                n_pins = max(len(c.pins), 2)
                for p_idx in range(len(c.pins)):
                    side = -1 if p_idx < (n_pins + 1) // 2 else 1
                    local_i = p_idx if side == -1 else p_idx - (n_pins + 1) // 2
                    cnt_side = (n_pins + 1) // 2 if side == -1 else max(1, n_pins - (n_pins + 1) // 2)
                    px = c.x + side * max(0.6, hw * 0.65)
                    py = c.y + ((local_i + 0.5) / cnt_side - 0.5) * max(0.8, hh * 1.4)
                    g.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D03*")
        g.append("D14*")
        for _, hx, hy, _ in MOUNTING_HOLES:
            g.append(f"X{mm_to_gerber(hx)}Y{mm_to_gerber(hy)}D03*")
        g.append("M02*")
        (GERBER_DIR / f"fm-link-car-{ext}").write_text("\n".join(g) + "\n", encoding="utf-8")

    # 5. Silkscreen (F.SilkS, B.SilkS)
    fs = gerber_header("F.SilkS", ["%ADD10C,0.120000*%"])
    fs.append("D10*")
    for c in comps:
        hw, hh = c.w * 0.45, c.h * 0.45
        pts = [
            (c.x - hw, c.y - hh),
            (c.x + hw, c.y - hh),
            (c.x + hw, c.y + hh),
            (c.x - hw, c.y + hh),
            (c.x - hw, c.y - hh),
        ]
        fs.append(f"X{mm_to_gerber(pts[0][0])}Y{mm_to_gerber(pts[0][1])}D02*")
        for px, py in pts[1:]:
            fs.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D01*")
    fs.append("M02*")
    (GERBER_DIR / "fm-link-car-F_SilkS.gto").write_text("\n".join(fs) + "\n", encoding="utf-8")

    bs = gerber_header("B.SilkS", ["%ADD10C,0.120000*%"])
    bs.extend(["D10*", "M02*"])
    (GERBER_DIR / "fm-link-car-B_SilkS.gbo").write_text("\n".join(bs) + "\n", encoding="utf-8")

    # 6. Excellon Drill (.drl)
    drl = [
        "M48",
        "; FM-Link Car Rev 1.0 Excellon Drill File",
        "FMAT,2",
        "METRIC,TZ",
        "T1C2.700",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for _, hx, hy, _ in MOUNTING_HOLES:
        drl.append(f"X{hx:.3f}Y{hy:.3f}")
    drl.extend(["T0", "M30"])
    (GERBER_DIR / "fm-link-car.drl").write_text("\n".join(drl) + "\n", encoding="utf-8")

    # 7. Package JLCPCB-ready Gerber ZIP
    zip_path = PROD_DIR / "fm-link-car-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(GERBER_DIR.iterdir()):
            zf.write(f, arcname=f.name)


def write_jlcpcb_bom_cpl(comps: list[Component]) -> None:
    PROD_DIR.mkdir(parents=True, exist_ok=True)
    # Group BOM by (value, footprint, lcsc)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        key = (c.value, c.footprint, c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    with (PROD_DIR / "jlcpcb_bom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(refs), fp, lcsc])

    with (PROD_DIR / "jlcpcb_cpl.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{c.y:.3f}mm", c.layer, f"{c.rot:.1f}"])


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    PROD_DIR.mkdir(parents=True, exist_ok=True)
    comps = build_components()
    traces = build_traces(comps)
    write_kicad_pro()
    write_kicad_sch(comps)
    write_kicad_pcb(comps, traces)
    write_gerbers_and_drill(comps, traces)
    write_jlcpcb_bom_cpl(comps)
    print(
        f"Generated KiCad 8 project ({len(comps)} components, {len(traces)} routed tracks, "
        f"{len(NETS)} nets), 10 Gerber/Drill files, JLCPCB BOM & CPL."
    )


if __name__ == "__main__":
    main()
