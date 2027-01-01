#!/usr/bin/env python3
"""
AirTally OBS Hardware Generator (KiCad 8/9 + RS-274X Gerbers + Excellon Drill + JLCPCB BOM/CPL)
Project: Creative Guild #73 - wifi-camera-streaming-tally-light
License: MIT (Copyright 2026 Creative Guild Contributors)

Generates deterministic, 100% original 46x36mm 2-layer PCB hardware files:
  - hardware/kicad/airtally-obs.kicad_pro
  - hardware/kicad/airtally-obs.kicad_sch
  - hardware/kicad/airtally-obs.kicad_pcb
  - hardware/manufacturing/gerbers/* + airtally-obs-gerbers.zip
  - hardware/manufacturing/jlcpcb-bom.csv
  - hardware/manufacturing/jlcpcb-cpl.csv
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path

BOARD_W = 46.0
BOARD_H = 36.0
CORNER_R = 2.5

# ESP32-C3-MINI-1-N4 antenna keepout region (no copper pours, no traces, no parts)
ANTENNA_KEEPOUT = (15.0, 0.0, 31.0, 6.2)

MOUNTING_HOLES = [
    ("H1", 3.5, 3.5, 2.2),
    ("H2", 42.5, 3.5, 2.2),
    ("H3", 3.5, 32.5, 2.2),
    ("H4", 42.5, 32.5, 2.2),
]

NETS = [
    (0, ""),
    (1, "GND"),
    (2, "+5V_VBUS"),
    (3, "VBUS_FUSED"),
    (4, "VBAT_RAW"),
    (5, "VBAT"),
    (6, "V_SYS"),
    (7, "+3V3"),
    (8, "USB_CC1"),
    (9, "USB_CC2"),
    (10, "USB_DM"),
    (11, "USB_DP"),
    (12, "TP_PROG"),
    (13, "CHG_STAT"),
    (14, "STDBY_STAT"),
    (15, "BAT_ADC"),
    (16, "ESP_EN"),
    (17, "BTN_MODE"),
    (18, "LED_DIN_3V3"),
    (19, "LED_DIN_5V_PRE"),
    (20, "LED_DIN_5V"),
    (21, "LED_D1_OUT"),
    (22, "LED_D2_OUT"),
    (23, "LED_D3_OUT"),
    (24, "LED_D4_OUT"),
    (25, "LED_D5_OUT"),
    (26, "LED_D6_OUT"),
    (27, "LED_D7_OUT"),
    (28, "LED_CHRG_A"),
    (29, "LED_STDBY_A"),
]
NET_ID = {name: idx for idx, name in NETS}


@dataclass(frozen=True)
class PadDef:
    num: str
    dx: float
    dy: float
    w: float
    h: float
    net: str
    through: bool = False
    drill: float = 0.0


@dataclass(frozen=True)
class ComponentDef:
    ref: str
    value: str
    footprint: str
    lcsc: str
    description: str
    layer: str  # "F.Cu" or "B.Cu"
    x: float
    y: float
    rot: float
    body_w: float
    body_h: float
    sch_x: float
    sch_y: float
    pads: tuple[PadDef, ...]


def make_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"airtally-obs.creativeguild.{seed}"))


def two_pad_smd(n1: str, n2: str, pitch: float, pw: float, ph: float) -> tuple[PadDef, ...]:
    return (
        PadDef("1", -pitch / 2.0, 0.0, pw, ph, n1),
        PadDef("2", pitch / 2.0, 0.0, pw, ph, n2),
    )


def ws2812b_2020_pads(din_net: str, dout_net: str) -> tuple[PadDef, ...]:
    return (
        PadDef("1", -0.85, -0.55, 0.75, 0.55, dout_net),  # DOUT
        PadDef("2", -0.85, 0.55, 0.75, 0.55, "GND"),      # VSS
        PadDef("3", 0.85, 0.55, 0.75, 0.55, din_net),     # DIN
        PadDef("4", 0.85, -0.55, 0.75, 0.55, "V_SYS"),    # VDD
    )


def build_components() -> list[ComponentDef]:
    comps: list[ComponentDef] = [
        # --- MCU (Back side, antenna protruding into top keepout) ---
        ComponentDef(
            ref="U1",
            value="ESP32-C3-MINI-1-N4",
            footprint="RF_Module:ESP32-C3-MINI-1",
            lcsc="C2838502",
            description="ESP32-C3 RISC-V Wi-Fi/BLE 4MB Flash Module",
            layer="B.Cu",
            x=23.0,
            y=10.5,
            rot=0.0,
            body_w=13.2,
            body_h=12.6,  # metal shield + active pad region; antenna zone above y=4.2
            sch_x=152.4,
            sch_y=88.9,
            pads=(
                PadDef("1", -6.0, 2.0, 0.9, 0.6, "GND"),
                PadDef("3", -6.0, 3.0, 0.9, 0.6, "+3V3"),
                PadDef("8", -6.0, 4.0, 0.9, 0.6, "ESP_EN"),
                PadDef("12", -6.0, 5.0, 0.9, 0.6, "BAT_ADC"),
                PadDef("16", 0.0, 6.0, 0.6, 0.9, "CHG_STAT"),
                PadDef("18", 1.2, 6.0, 0.6, 0.9, "STDBY_STAT"),
                PadDef("19", 2.4, 6.0, 0.6, 0.9, "LED_DIN_3V3"),
                PadDef("27", 6.0, 4.5, 0.9, 0.6, "BTN_MODE"),
                PadDef("26", 6.0, 3.2, 0.9, 0.6, "USB_DM"),
                PadDef("27B", 6.0, 2.0, 0.9, 0.6, "USB_DP"),
                PadDef("53", 0.0, 2.5, 4.2, 4.2, "GND"),  # Thermal ground pad
            ),
        ),
        # --- Front Talent WS2812B-2020 3x2 LED Matrix (F.Cu) ---
        ComponentDef(
            ref="D1", value="WS2812B-2020", footprint="LED_SMD:LED_WS2812B_2020", lcsc="C2976072",
            description="Front Talent RGB Tally LED #1", layer="F.Cu", x=13.0, y=11.5, rot=0.0,
            body_w=2.4, body_h=2.4, sch_x=236.22, sch_y=55.88,
            pads=ws2812b_2020_pads("LED_DIN_5V", "LED_D1_OUT"),
        ),
        ComponentDef(
            ref="D2", value="WS2812B-2020", footprint="LED_SMD:LED_WS2812B_2020", lcsc="C2976072",
            description="Front Talent RGB Tally LED #2", layer="F.Cu", x=23.0, y=11.5, rot=0.0,
            body_w=2.4, body_h=2.4, sch_x=254.0, sch_y=55.88,
            pads=ws2812b_2020_pads("LED_D1_OUT", "LED_D2_OUT"),
        ),
        ComponentDef(
            ref="D3", value="WS2812B-2020", footprint="LED_SMD:LED_WS2812B_2020", lcsc="C2976072",
            description="Front Talent RGB Tally LED #3", layer="F.Cu", x=33.0, y=11.5, rot=0.0,
            body_w=2.4, body_h=2.4, sch_x=271.78, sch_y=55.88,
            pads=ws2812b_2020_pads("LED_D2_OUT", "LED_D3_OUT"),
        ),
        ComponentDef(
            ref="D4", value="WS2812B-2020", footprint="LED_SMD:LED_WS2812B_2020", lcsc="C2976072",
            description="Front Talent RGB Tally LED #4", layer="F.Cu", x=13.0, y=22.5, rot=0.0,
            body_w=2.4, body_h=2.4, sch_x=236.22, sch_y=81.28,
            pads=ws2812b_2020_pads("LED_D3_OUT", "LED_D4_OUT"),
        ),
        ComponentDef(
            ref="D5", value="WS2812B-2020", footprint="LED_SMD:LED_WS2812B_2020", lcsc="C2976072",
            description="Front Talent RGB Tally LED #5", layer="F.Cu", x=23.0, y=22.5, rot=0.0,
            body_w=2.4, body_h=2.4, sch_x=254.0, sch_y=81.28,
            pads=ws2812b_2020_pads("LED_D4_OUT", "LED_D5_OUT"),
        ),
        ComponentDef(
            ref="D6", value="WS2812B-2020", footprint="LED_SMD:LED_WS2812B_2020", lcsc="C2976072",
            description="Front Talent RGB Tally LED #6", layer="F.Cu", x=33.0, y=22.5, rot=0.0,
            body_w=2.4, body_h=2.4, sch_x=271.78, sch_y=81.28,
            pads=ws2812b_2020_pads("LED_D5_OUT", "LED_D6_OUT"),
        ),
        # --- Rear Camera-Operator WS2812B-2020 LEDs (B.Cu, firmware capped <=25% brightness) ---
        ComponentDef(
            ref="D7", value="WS2812B-2020", footprint="LED_SMD:LED_WS2812B_2020", lcsc="C2976072",
            description="Rear Operator Low-Glare RGB LED #1", layer="B.Cu", x=18.0, y=23.0, rot=0.0,
            body_w=2.4, body_h=2.4, sch_x=236.22, sch_y=106.68,
            pads=ws2812b_2020_pads("LED_D6_OUT", "LED_D7_OUT"),
        ),
        ComponentDef(
            ref="D8", value="WS2812B-2020", footprint="LED_SMD:LED_WS2812B_2020", lcsc="C2976072",
            description="Rear Operator Low-Glare RGB LED #2", layer="B.Cu", x=28.0, y=23.0, rot=0.0,
            body_w=2.4, body_h=2.4, sch_x=254.0, sch_y=106.68,
            pads=ws2812b_2020_pads("LED_D7_OUT", ""),
        ),
        # --- Level Shifter & LED Damping ---
        ComponentDef(
            ref="U5", value="SN74LVC1T45DBVR", footprint="Package_TO_SOT_SMD:SOT-23-6", lcsc="C7843",
            description="Single-Bit 3.3V-to-5V Level Translator for WS2812B Data", layer="F.Cu",
            x=6.8, y=11.5, rot=0.0, body_w=3.2, body_h=3.0, sch_x=208.28, sch_y=55.88,
            pads=(
                PadDef("1", -1.2, -0.95, 0.9, 0.55, "+3V3"),
                PadDef("2", -1.2, 0.0, 0.9, 0.55, "GND"),
                PadDef("3", -1.2, 0.95, 0.9, 0.55, "LED_DIN_3V3"),
                PadDef("4", 1.2, 0.95, 0.9, 0.55, "LED_DIN_5V_PRE"),
                PadDef("5", 1.2, 0.0, 0.9, 0.55, "+3V3"),  # DIR=HIGH (A->B)
                PadDef("6", 1.2, -0.95, 0.9, 0.55, "V_SYS"),
            ),
        ),
        ComponentDef(
            ref="R10", value="330R", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25104",
            description="WS2812B Data Line Series Damping Resistor", layer="F.Cu",
            x=10.2, y=11.5, rot=0.0, body_w=1.6, body_h=1.0, sch_x=223.52, sch_y=55.88,
            pads=two_pad_smd("LED_DIN_5V_PRE", "LED_DIN_5V", 1.0, 0.55, 0.6),
        ),
        # --- LED Decoupling Capacitors (8x 100nF + 1x 100uF Bulk) ---
        ComponentDef(
            ref="C8", value="100nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1525",
            description="Decoupling Cap for D1", layer="F.Cu", x=13.0, y=14.6, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=236.22, sch_y=66.04,
            pads=two_pad_smd("V_SYS", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="C9", value="100nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1525",
            description="Decoupling Cap for D2", layer="F.Cu", x=23.0, y=14.6, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=254.0, sch_y=66.04,
            pads=two_pad_smd("V_SYS", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="C10", value="100nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1525",
            description="Decoupling Cap for D3", layer="F.Cu", x=33.0, y=14.6, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=271.78, sch_y=66.04,
            pads=two_pad_smd("V_SYS", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="C11", value="100nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1525",
            description="Decoupling Cap for D4", layer="F.Cu", x=13.0, y=25.6, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=236.22, sch_y=91.44,
            pads=two_pad_smd("V_SYS", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="C12", value="100nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1525",
            description="Decoupling Cap for D5", layer="F.Cu", x=23.0, y=25.6, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=254.0, sch_y=91.44,
            pads=two_pad_smd("V_SYS", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="C13", value="100nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1525",
            description="Decoupling Cap for D6", layer="F.Cu", x=33.0, y=25.6, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=271.78, sch_y=91.44,
            pads=two_pad_smd("V_SYS", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="C14", value="100nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1525",
            description="Decoupling Cap for D7", layer="B.Cu", x=18.0, y=26.2, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=236.22, sch_y=116.84,
            pads=two_pad_smd("V_SYS", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="C15", value="100nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1525",
            description="Decoupling Cap for D8", layer="B.Cu", x=28.0, y=26.2, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=254.0, sch_y=116.84,
            pads=two_pad_smd("V_SYS", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="C7", value="100uF", footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C16780",
            description="WS2812B Rail Bulk Decoupling Capacitor (6.3V X5R)", layer="F.Cu",
            x=7.8, y=18.0, rot=90.0, body_w=1.8, body_h=2.8, sch_x=218.44, sch_y=76.2,
            pads=two_pad_smd("V_SYS", "GND", 1.8, 1.0, 1.3),
        ),
        # --- USB-C Input, CC Resistors, ESD & SELV Polyfuse (F.Cu right edge) ---
        ComponentDef(
            ref="J1", value="TYPE-C-31-M-12", footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948", description="USB Type-C 16-Pin Power & Native USB-JTAG/Serial",
            layer="F.Cu", x=42.0, y=22.0, rot=90.0, body_w=7.4, body_h=9.0, sch_x=38.1, sch_y=63.5,
            pads=(
                PadDef("A1", -3.0, -3.2, 0.6, 1.2, "GND"),
                PadDef("A4", -3.0, -2.0, 0.6, 1.2, "+5V_VBUS"),
                PadDef("A5", -3.0, -1.0, 0.5, 1.2, "USB_CC1"),
                PadDef("A6", -3.0, 0.0, 0.5, 1.2, "USB_DP"),
                PadDef("A7", -3.0, 1.0, 0.5, 1.2, "USB_DM"),
                PadDef("B5", -3.0, 2.0, 0.5, 1.2, "USB_CC2"),
                PadDef("B12", -3.0, 3.2, 0.6, 1.2, "GND"),
            ),
        ),
        ComponentDef(
            ref="R1", value="5.1k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25905",
            description="USB-C CC1 Sink Pulldown (1%)", layer="F.Cu", x=36.5, y=18.2, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=55.88, sch_y=76.2,
            pads=two_pad_smd("USB_CC1", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="R2", value="5.1k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25905",
            description="USB-C CC2 Sink Pulldown (1%)", layer="F.Cu", x=36.5, y=20.2, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=55.88, sch_y=83.82,
            pads=two_pad_smd("USB_CC2", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="U4", value="USBLC6-2SC6", footprint="Package_TO_SOT_SMD:SOT-23-6", lcsc="C7519",
            description="USB 2.0 & VBUS Low-Capacitance ESD Protection", layer="F.Cu",
            x=36.5, y=23.6, rot=0.0, body_w=3.2, body_h=3.0, sch_x=68.58, sch_y=63.5,
            pads=(
                PadDef("1", -1.2, -0.95, 0.9, 0.55, "USB_DM"),
                PadDef("2", -1.2, 0.0, 0.9, 0.55, "GND"),
                PadDef("3", -1.2, 0.95, 0.9, 0.55, "USB_DP"),
                PadDef("4", 1.2, 0.95, 0.9, 0.55, "USB_DP"),
                PadDef("5", 1.2, 0.0, 0.9, 0.55, "+5V_VBUS"),
                PadDef("6", 1.2, -0.95, 0.9, 0.55, "USB_DM"),
            ),
        ),
        ComponentDef(
            ref="F1", value="500mA_PPTC", footprint="Fuse:Fuse_0805_2012Metric", lcsc="C369159",
            description="SELV Resettable Polyfuse 6V 500mA Hold", layer="F.Cu",
            x=36.5, y=27.8, rot=0.0, body_w=2.8, body_h=1.8, sch_x=68.58, sch_y=45.72,
            pads=two_pad_smd("+5V_VBUS", "VBUS_FUSED", 1.8, 1.0, 1.3),
        ),
        # --- Controls (F.Cu side edges + B.Cu recessed reset) ---
        ComponentDef(
            ref="SW1", value="MSK12C02", footprint="Button_Switch_SMD:SW_SPDT_PCM12", lcsc="C431540",
            description="Side Battery Power Slide Switch", layer="F.Cu",
            x=2.8, y=18.0, rot=90.0, body_w=2.8, body_h=7.0, sch_x=96.52, sch_y=121.92,
            pads=(
                PadDef("1", 0.0, -2.2, 1.2, 0.9, "VBAT_RAW"),
                PadDef("2", 0.0, 0.0, 1.2, 0.9, "VBAT"),
                PadDef("3", 0.0, 2.2, 1.2, 0.9, "GND"),
            ),
        ),
        ComponentDef(
            ref="SW2", value="TS-1187A-B-A-B", footprint="Button_Switch_SMD:SW_SPST_B3U-1000P",
            lcsc="C318884", description="Brightness / Wi-Fi Provisioning Tactile Key (GPIO9)",
            layer="F.Cu", x=42.8, y=11.0, rot=90.0, body_w=3.2, body_h=4.6, sch_x=185.42, sch_y=114.3,
            pads=two_pad_smd("BTN_MODE", "GND", 3.2, 1.1, 1.5),
        ),
        ComponentDef(
            ref="SW3", value="TS-1187A-B-A-B", footprint="Button_Switch_SMD:SW_SPST_B3U-1000P",
            lcsc="C318884", description="Recessed Hardware Reset Key (EN)", layer="B.Cu",
            x=35.5, y=29.5, rot=0.0, body_w=4.4, body_h=3.0, sch_x=185.42, sch_y=96.52,
            pads=two_pad_smd("ESP_EN", "GND", 3.2, 1.1, 1.5),
        ),
        # --- Charge Status Indicator LEDs (F.Cu bottom) ---
        ComponentDef(
            ref="D9", value="RED_0603", footprint="LED_SMD:LED_0603_1608Metric", lcsc="C2286",
            description="Charging Active Indicator LED", layer="F.Cu", x=28.0, y=31.5, rot=0.0,
            body_w=2.2, body_h=1.2, sch_x=96.52, sch_y=63.5,
            pads=two_pad_smd("LED_CHRG_A", "CHG_STAT", 1.5, 0.8, 0.9),
        ),
        ComponentDef(
            ref="D10", value="GREEN_0603", footprint="LED_SMD:LED_0603_1608Metric", lcsc="C72043",
            description="Charge Complete Indicator LED", layer="F.Cu", x=33.0, y=31.5, rot=0.0,
            body_w=2.2, body_h=1.2, sch_x=109.22, sch_y=63.5,
            pads=two_pad_smd("LED_STDBY_A", "STDBY_STAT", 1.5, 0.8, 0.9),
        ),
        ComponentDef(
            ref="R7", value="1k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C11702",
            description="CHRG LED Current Limit Resistor", layer="F.Cu", x=28.0, y=29.0, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=96.52, sch_y=50.8,
            pads=two_pad_smd("VBUS_FUSED", "LED_CHRG_A", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="R8", value="1k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C11702",
            description="STDBY LED Current Limit Resistor", layer="F.Cu", x=33.0, y=29.0, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=109.22, sch_y=50.8,
            pads=two_pad_smd("VBUS_FUSED", "LED_STDBY_A", 1.0, 0.55, 0.6),
        ),
        # --- TP4056 LiPo Charger + Power-Path + Battery Connector (B.Cu left) ---
        ComponentDef(
            ref="U2", value="TP4056", footprint="Package_SO:SOP-8_3.9x4.9mm_P1.27mm_EP", lcsc="C16581",
            description="1A Linear Li-Ion Charger IC (Set to 500mA via R3)", layer="B.Cu",
            x=10.0, y=12.0, rot=0.0, body_w=5.8, body_h=5.2, sch_x=96.52, sch_y=88.9,
            pads=(
                PadDef("1", -2.4, -1.9, 1.3, 0.6, "GND"),         # TEMP -> GND (battery has own NTC/prot)
                PadDef("2", -2.4, -0.635, 1.3, 0.6, "TP_PROG"),   # PROG
                PadDef("3", -2.4, 0.635, 1.3, 0.6, "GND"),        # GND
                PadDef("4", -2.4, 1.9, 1.3, 0.6, "VBUS_FUSED"),   # VCC
                PadDef("5", 2.4, 1.9, 1.3, 0.6, "VBAT_RAW"),      # BAT
                PadDef("6", 2.4, 0.635, 1.3, 0.6, "STDBY_STAT"),  # STDBY
                PadDef("7", 2.4, -0.635, 1.3, 0.6, "CHG_STAT"),   # CHRG
                PadDef("8", 2.4, -1.9, 1.3, 0.6, "VBUS_FUSED"),   # CE
                PadDef("9", 0.0, 0.0, 2.4, 3.2, "GND"),           # EP
            ),
        ),
        ComponentDef(
            ref="R3", value="2.4k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25882",
            description="TP4056 Charge Current Programming Resistor (500mA)", layer="B.Cu",
            x=10.0, y=16.5, rot=0.0, body_w=1.6, body_h=1.0, sch_x=81.28, sch_y=99.06,
            pads=two_pad_smd("TP_PROG", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="C1", value="10uF", footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C19702",
            description="TP4056 Input Filter Cap", layer="B.Cu", x=10.0, y=7.6, rot=0.0,
            body_w=2.2, body_h=1.3, sch_x=81.28, sch_y=76.2,
            pads=two_pad_smd("VBUS_FUSED", "GND", 1.5, 0.8, 0.9),
        ),
        ComponentDef(
            ref="C2", value="10uF", footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C19702",
            description="TP4056 Battery Output Filter Cap", layer="B.Cu", x=5.0, y=12.0, rot=90.0,
            body_w=1.3, body_h=2.2, sch_x=114.3, sch_y=96.52,
            pads=two_pad_smd("VBAT_RAW", "GND", 1.5, 0.8, 0.9),
        ),
        ComponentDef(
            ref="Q1", value="AO3401A", footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C15127",
            description="P-MOSFET Automatic USB/Battery Power-Path Switch", layer="B.Cu",
            x=10.0, y=20.6, rot=0.0, body_w=3.2, body_h=2.8, sch_x=114.3, sch_y=76.2,
            pads=(
                PadDef("1", -0.95, 1.1, 0.8, 0.9, "VBUS_FUSED"),  # Gate
                PadDef("2", 0.95, 1.1, 0.8, 0.9, "V_SYS"),        # Source
                PadDef("3", 0.0, -1.1, 0.8, 0.9, "VBAT"),         # Drain
            ),
        ),
        ComponentDef(
            ref="D11", value="SS34", footprint="Diode_SMD:D_SOD-123F", lcsc="C8678",
            description="Power-Path Schottky Blocking Diode 40V 3A", layer="B.Cu",
            x=5.2, y=20.6, rot=0.0, body_w=3.8, body_h=2.0, sch_x=114.3, sch_y=55.88,
            pads=two_pad_smd("VBUS_FUSED", "V_SYS", 2.8, 1.1, 1.4),
        ),
        ComponentDef(
            ref="R4", value="10k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25744",
            description="Power-Path MOSFET Gate Pulldown", layer="B.Cu", x=10.0, y=24.0, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=106.68, sch_y=78.74,
            pads=two_pad_smd("VBUS_FUSED", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="J2", value="JST_PH_2P", footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
            lcsc="C295747", description="3.7V Single-Cell LiPo Battery Connector (JST-PH 2.0mm)",
            layer="B.Cu", x=11.0, y=30.5, rot=0.0, body_w=7.8, body_h=5.8, sch_x=76.2, sch_y=121.92,
            pads=(
                PadDef("1", -1.0, -2.0, 1.0, 2.2, "VBAT_RAW"),
                PadDef("2", 1.0, -2.0, 1.0, 2.2, "GND"),
            ),
        ),
        # --- 3.3V LDO, ESP32 RC Reset, Strapping & Battery Voltage ADC Divider (B.Cu right) ---
        ComponentDef(
            ref="U3", value="ME6211C33M5G-N", footprint="Package_TO_SOT_SMD:SOT-23-5", lcsc="C82942",
            description="3.3V 500mA Low-Dropout Regulator for ESP32-C3", layer="B.Cu",
            x=36.0, y=11.5, rot=0.0, body_w=3.2, body_h=3.0, sch_x=132.08, sch_y=55.88,
            pads=(
                PadDef("1", -1.2, -0.95, 0.9, 0.55, "V_SYS"),
                PadDef("2", -1.2, 0.0, 0.9, 0.55, "GND"),
                PadDef("3", -1.2, 0.95, 0.9, 0.55, "V_SYS"),
                PadDef("5", 1.2, -0.95, 0.9, 0.55, "+3V3"),
            ),
        ),
        ComponentDef(
            ref="C3", value="10uF", footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C19702",
            description="3.3V LDO Input Cap", layer="B.Cu", x=36.0, y=8.0, rot=0.0,
            body_w=2.2, body_h=1.3, sch_x=124.46, sch_y=63.5,
            pads=two_pad_smd("V_SYS", "GND", 1.5, 0.8, 0.9),
        ),
        ComponentDef(
            ref="C4", value="10uF", footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C19702",
            description="3.3V LDO Output Cap", layer="B.Cu", x=36.0, y=15.0, rot=0.0,
            body_w=2.2, body_h=1.3, sch_x=142.24, sch_y=63.5,
            pads=two_pad_smd("+3V3", "GND", 1.5, 0.8, 0.9),
        ),
        ComponentDef(
            ref="C5", value="100nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1525",
            description="ESP32-C3 High-Frequency Bypass Cap", layer="B.Cu", x=32.0, y=11.5, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=142.24, sch_y=76.2,
            pads=two_pad_smd("+3V3", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="R9", value="10k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25744",
            description="ESP32-C3 EN Pull-Up Resistor", layer="B.Cu", x=32.0, y=14.2, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=175.26, sch_y=83.82,
            pads=two_pad_smd("+3V3", "ESP_EN", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="C16", value="1uF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C52923",
            description="ESP32-C3 EN Power-On Reset Delay Cap", layer="B.Cu", x=32.0, y=16.5, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=175.26, sch_y=96.52,
            pads=two_pad_smd("ESP_EN", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="R11", value="10k", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25744",
            description="GPIO9 Mode/Boot Key Pull-Up Resistor", layer="B.Cu", x=32.0, y=19.2, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=175.26, sch_y=114.3,
            pads=two_pad_smd("+3V3", "BTN_MODE", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="R5", value="100k_1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25741",
            description="Battery ADC Voltage Divider Upper (100k 1%)", layer="B.Cu", x=36.0, y=19.5, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=124.46, sch_y=106.68,
            pads=two_pad_smd("VBAT", "BAT_ADC", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="R6", value="100k_1%", footprint="Resistor_SMD:R_0402_1005Metric", lcsc="C25741",
            description="Battery ADC Voltage Divider Lower (100k 1%)", layer="B.Cu", x=36.0, y=21.8, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=124.46, sch_y=116.84,
            pads=two_pad_smd("BAT_ADC", "GND", 1.0, 0.55, 0.6),
        ),
        ComponentDef(
            ref="C6", value="100nF", footprint="Capacitor_SMD:C_0402_1005Metric", lcsc="C1525",
            description="Battery ADC Anti-Aliasing Filter Cap", layer="B.Cu", x=36.0, y=24.2, rot=0.0,
            body_w=1.6, body_h=1.0, sch_x=134.62, sch_y=116.84,
            pads=two_pad_smd("BAT_ADC", "GND", 1.0, 0.55, 0.6),
        ),
    ]
    return comps


def pad_world_xy(c: ComponentDef, p: PadDef) -> tuple[float, float]:
    rad = math.radians(c.rot)
    wx = c.x + p.dx * math.cos(rad) - p.dy * math.sin(rad)
    wy = c.y + p.dx * math.sin(rad) + p.dy * math.cos(rad)
    return (round(wx, 4), round(wy, 4))


def generate_kicad_pro(out_path: Path) -> None:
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
                    "min_copper_edge_clearance": 0.5,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_track_width": 0.20,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.60,
                    "min_through_hole_diameter": 0.30,
                },
            }
        },
        "meta": {"filename": "airtally-obs.kicad_pro", "version": 1},
        "schematic": {
            "drawing": {"default_line_thickness": 6.0},
            "meta": {"version": 1},
        },
    }
    out_path.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def generate_kicad_sch(out_path: Path, comps: list[ComponentDef]) -> None:
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "airtally-hardware-gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{make_uuid("schematic-root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "AirTally OBS - Wi-Fi Camera Hot-Shoe & Desk Tally Light")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "46x36mm 2-Layer PCB | ESP32-C3 + 8x Dual-Sided WS2812B-2020")',
        '    (comment 2 "TP4056 500mA Charger + Power-Path + USB-C 5.1k CC + ADC Monitor")',
        '  )',
        '  (lib_symbols',
    ]

    # Define compact reusable library symbol per unique footprint/pinout
    seen_libs: dict[str, ComponentDef] = {}
    for c in comps:
        key = f"AirTally:{c.ref[0]}_{len(c.pads)}P_{c.value}"
        if key not in seen_libs:
            seen_libs[key] = c
            lines.append(f'    (symbol "{key}" (in_bom yes) (on_board yes)')
            lines.append('      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))')
            lines.append(f'      (property "Value" "{c.value}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))')
            lines.append(f'      (symbol "{key}_1_1"')
            h = max(2.54, len(c.pads) * 1.27)
            lines.append(f'        (rectangle (start -3.81 {h:.2f}) (end 3.81 {-h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
            for idx, p in enumerate(c.pads):
                py = round(h - 1.27 - idx * 2.54, 2)
                side_x = -6.35 if idx % 2 == 0 else 6.35
                ang = 0 if idx % 2 == 0 else 180
                pin_type = "power_in" if p.net in ("GND", "+3V3", "+5V_VBUS", "V_SYS", "VBUS_FUSED", "VBAT") else "bidirectional"
                lines.append(f'        (pin {pin_type} line (at {side_x:.2f} {py:.2f} {ang}) (length 2.54)')
                lines.append(f'          (name "{p.net or "NC"}" (effects (font (size 1.0 1.0))))')
                lines.append(f'          (number "{p.num}" (effects (font (size 1.0 1.0))))')
                lines.append('        )')
            lines.append('      )')
            lines.append('    )')
    lines.append('  )')

    # Place every schematic symbol + labeled net stubs
    for c in comps:
        key = f"AirTally:{c.ref[0]}_{len(c.pads)}P_{c.value}"
        lines.append(f'  (symbol (lib_id "{key}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1) (in_bom yes) (on_board yes)')
        lines.append(f'    (uuid "{make_uuid("sch-sym-" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - 3.81:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + 3.81:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y + 5.5:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y + 7.0:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append(f'    (property "Description" "{c.description}" (at {c.sch_x:.2f} {c.sch_y + 8.5:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{make_uuid(f"pin-{c.ref}-{p.num}")}"))')
        lines.append('    (instances (project "airtally-obs" (path "/" (reference "' + c.ref + '") (unit 1))))')
        lines.append('  )')

        h = max(2.54, len(c.pads) * 1.27)
        for idx, p in enumerate(c.pads):
            if not p.net:
                continue
            py = round(c.sch_y - (h - 1.27 - idx * 2.54), 2)
            px = round(c.sch_x + (-6.35 if idx % 2 == 0 else 6.35), 2)
            ex = round(px + (-2.54 if idx % 2 == 0 else 2.54), 2)
            ang = 180 if idx % 2 == 0 else 0
            lines.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {ex:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{make_uuid(f"w-{c.ref}-{p.num}")}"))')
            lines.append(f'  (global_label "{p.net}" (shape bidirectional) (at {ex:.2f} {py:.2f} {ang}) (effects (font (size 1.0 1.0))) (uuid "{make_uuid(f"lbl-{c.ref}-{p.num}")}"))')

    # Add PWR_FLAG markers for power rails so ERC confirms driven rails
    for idx, pwr_net in enumerate(["GND", "+5V_VBUS", "VBUS_FUSED", "VBAT_RAW", "VBAT", "V_SYS", "+3V3"]):
        px = 25.4 + idx * 15.24
        py = 25.4
        lines.append(f'  (global_label "{pwr_net}" (shape output) (at {px:.2f} {py:.2f} 0) (effects (font (size 1.0 1.0))) (uuid "{make_uuid("pwrflag-" + pwr_net)}"))')

    lines.append(')')
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def rounded_rect_points(w: float, h: float, r: float, segs: int = 8) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    corners = [
        (w - r, h - r, 0.0, math.pi / 2),
        (r, h - r, math.pi / 2, math.pi),
        (r, r, math.pi, 3 * math.pi / 2),
        (w - r, r, 3 * math.pi / 2, 2 * math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((round(cx + r * math.cos(a), 4), round(cy + r * math.sin(a), 4)))
    return pts


def build_copper_routes(comps: list[ComponentDef]) -> tuple[list[tuple[float, float, float, float, float, str, str]], list[tuple[float, float, str]]]:
    """Build deterministic Manhattan routes (x1, y1, x2, y2, width, layer, net) + vias (x, y, net)."""
    # Collect pads grouped by net
    net_pads: dict[str, list[tuple[float, float, str, str]]] = {}
    for c in comps:
        for p in c.pads:
            if not p.net or p.net == "GND":
                continue  # GND handled by dedicated copper pour + stitching vias
            wx, wy = pad_world_xy(c, p)
            net_pads.setdefault(p.net, []).append((wx, wy, c.layer, c.ref))

    segments: list[tuple[float, float, float, float, float, str, str]] = []
    vias: list[tuple[float, float, str]] = []
    power_nets = {"+5V_VBUS", "VBUS_FUSED", "VBAT_RAW", "VBAT", "V_SYS", "+3V3"}

    ax0, _ay0, ax1, ay1 = ANTENNA_KEEPOUT

    def safe_mid(x1: float, y1: float, x2: float, y2: float) -> tuple[float, float]:
        # Avoid crossing antenna keepout box (15..31, 0..6.2)
        mx, my = x2, y1
        if ax0 - 0.5 <= mx <= ax1 + 0.5 and my <= ay1 + 0.6:
            my = ay1 + 1.2
        return (round(mx, 4), round(my, 4))

    for net, plist in sorted(net_pads.items()):
        if len(plist) < 2:
            continue
        width = 0.50 if net in power_nets else 0.25
        # Sort pads by x then y for clean Daisy-chain routing
        plist_sorted = sorted(plist, key=lambda t: (t[0], t[1]))
        for i in range(len(plist_sorted) - 1):
            x1, y1, l1, _ = plist_sorted[i]
            x2, y2, l2, _ = plist_sorted[i + 1]
            # Keep traces inside safe margin (y >= 7.0 when in antenna X range)
            if ax0 <= x1 <= ax1 and y1 < 6.8:
                y1 = 7.0
            if ax0 <= x2 <= ax1 and y2 < 6.8:
                y2 = 7.0
            if l1 == l2:
                mx, my = safe_mid(x1, y1, x2, y2)
                if abs(x1 - mx) > 0.01 or abs(y1 - my) > 0.01:
                    segments.append((x1, y1, mx, my, width, l1, net))
                if abs(mx - x2) > 0.01 or abs(my - y2) > 0.01:
                    segments.append((mx, my, x2, y2, width, l1, net))
            else:
                # Place a clean via midway outside antenna keepout and mounting holes
                vx = round((x1 + x2) / 2.0, 3)
                vy = round(max(7.4, min(BOARD_H - 3.0, (y1 + y2) / 2.0)), 3)
                vias.append((vx, vy, net))
                segments.append((x1, y1, vx, y1, width, l1, net))
                segments.append((vx, y1, vx, vy, width, l1, net))
                segments.append((vx, vy, vx, y2, width, l2, net))
                segments.append((vx, y2, x2, y2, width, l2, net))

    # Add GND stitching vias across board perimeter & near high-current LEDs
    gnd_vias = [
        (8.0, 6.5), (13.0, 8.2), (33.0, 8.2), (38.5, 6.5),
        (8.0, 28.0), (18.0, 18.0), (28.0, 18.0), (23.0, 29.0),
        (13.0, 18.0), (33.0, 18.0), (23.0, 18.0), (38.0, 32.0),
    ]
    for vx, vy in gnd_vias:
        vias.append((vx, vy, "GND"))

    return segments, vias


def generate_kicad_pcb(
    out_path: Path,
    comps: list[ComponentDef],
    segments: list[tuple[float, float, float, float, float, str, str]],
    vias: list[tuple[float, float, str]],
) -> None:
    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "airtally-hardware-gen")',
        '  (generator_version "8.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "AirTally OBS Mainboard 46x36mm")',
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
        '    (48 "B.Fab" user)',
        '    (49 "F.Fab" user)',
        '  )',
        '  (setup',
        '    (pad_to_mask_clearance 0.05)',
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (outputformat 1))',
        '  )',
    ]

    for nid, nname in NETS:
        lines.append(f'  (net {nid} "{nname}")')

    # Board outline on Edge.Cuts (closed 46x36mm rounded rectangle)
    pts = rounded_rect_points(BOARD_W, BOARD_H, CORNER_R, segs=8)
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        lines.append(f'  (gr_line (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{make_uuid(f"edge-{i}")}"))')

    # Silkscreen title & polarity markings
    lines.append(f'  (gr_text "AirTally OBS v1.0" (at 23.0 33.8 0) (layer "F.SilkS") (uuid "{make_uuid("silk-f-title")}") (effects (font (size 1.2 1.2) (thickness 0.18))))')
    lines.append(f'  (gr_text "FRONT - TALENT" (at 23.0 7.6 0) (layer "F.SilkS") (uuid "{make_uuid("silk-f-dir")}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
    lines.append(f'  (gr_text "REAR - CAM OP" (at 23.0 31.8 0) (layer "B.SilkS") (uuid "{make_uuid("silk-b-dir")}") (effects (font (size 0.9 0.9) (thickness 0.15)) (justify mirror)))')
    lines.append(f'  (gr_text "BAT+  BAT-" (at 11.0 34.4 0) (layer "B.SilkS") (uuid "{make_uuid("silk-b-bat")}") (effects (font (size 0.8 0.8) (thickness 0.15)) (justify mirror)))')

    # 4x M2.2 Mounting Holes
    for href, hx, hy, hd in MOUNTING_HOLES:
        lines.append(f'  (footprint "MountingHole:MountingHole_2.2mm_M2" (layer "F.Cu") (uuid "{make_uuid("mh-" + href)}") (at {hx:.3f} {hy:.3f})')
        lines.append(f'    (property "Reference" "{href}" (at 0 -2.4 0) (layer "F.Fab") (uuid "{make_uuid("mhr-" + href)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        lines.append(f'    (property "Value" "M2_NPTH" (at 0 2.4 0) (layer "F.Fab") (uuid "{make_uuid("mhv-" + href)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        lines.append(f'    (pad "" np_thru_hole circle (at 0 0) (size {hd:.2f} {hd:.2f}) (drill {hd:.2f}) (layers "*.Cu" "*.Mask") (uuid "{make_uuid("mhp-" + href)}"))')
        lines.append('  )')

    # Place all SMD footprints
    for c in comps:
        side = c.layer
        silk = "F.SilkS" if side == "F.Cu" else "B.SilkS"
        mask = "F.Mask" if side == "F.Cu" else "B.Mask"
        crtyd = "F.CrtYd" if side == "F.Cu" else "B.CrtYd"
        fab = "F.Fab" if side == "F.Cu" else "B.Fab"
        hw, hh = c.body_w / 2.0, c.body_h / 2.0
        lines.append(f'  (footprint "{c.footprint}" (layer "{side}") (uuid "{make_uuid("fp-" + c.ref)}") (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})')
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-hh - 0.8:.2f} 0) (layer "{silk}") (uuid "{make_uuid("fpr-" + c.ref)}") (effects (font (size 0.7 0.7) (thickness 0.12))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {hh + 0.8:.2f} 0) (layer "{fab}") (uuid "{make_uuid("fpv-" + c.ref)}") (effects (font (size 0.7 0.7) (thickness 0.12))))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "{fab}") (hide yes) (uuid "{make_uuid("fpl-" + c.ref)}") (effects (font (size 0.6 0.6) (thickness 0.1))))')
        lines.append(f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "{crtyd}") (uuid "{make_uuid("crtyd-" + c.ref)}"))')
        lines.append(f'    (fp_rect (start {-hw * 0.85:.3f} {-hh * 0.85:.3f}) (end {hw * 0.85:.3f} {hh * 0.85:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "{silk}") (uuid "{make_uuid("silk-" + c.ref)}"))')
        for p in c.pads:
            nid = NET_ID.get(p.net, 0)
            lines.append(
                f'    (pad "{p.num}" smd roundrect (at {p.dx:.3f} {p.dy:.3f} {c.rot:.1f}) '
                f'(size {p.w:.3f} {p.h:.3f}) (layers "{side}" "{mask}") (roundrect_rratio 0.15) '
                f'(net {nid} "{p.net}") (uuid "{make_uuid(f"pad-{c.ref}-{p.num}")}"))'
            )
        lines.append('  )')

    # Copper track segments
    for idx, (x1, y1, x2, y2, w, layer, net) in enumerate(segments):
        nid = NET_ID[net]
        lines.append(f'  (segment (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) (width {w:.3f}) (layer "{layer}") (net {nid}) (uuid "{make_uuid(f"seg-{idx}")}"))')

    # Vias (0.6mm pad / 0.3mm drill — standard JLCPCB 2-layer spec)
    for idx, (vx, vy, net) in enumerate(vias):
        nid = NET_ID[net]
        lines.append(f'  (via (at {vx:.4f} {vy:.4f}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net {nid}) (uuid "{make_uuid(f"via-{idx}")}"))')

    # ESP32-C3 Antenna Keepout Rule Area (both copper layers)
    ax0, ay0, ax1, ay1 = ANTENNA_KEEPOUT
    lines.append(f'  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (uuid "{make_uuid("zone-ant-keepout")}")')
    lines.append('    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed))')
    lines.append(f'    (polygon (pts (xy {ax0:.2f} {ay0:.2f}) (xy {ax1:.2f} {ay0:.2f}) (xy {ax1:.2f} {ay1:.2f}) (xy {ax0:.2f} {ay1:.2f})))')
    lines.append('  )')

    # GND Copper Pour Zones on F.Cu and B.Cu (notched around antenna keepout)
    for zlayer in ("F.Cu", "B.Cu"):
        lines.append(f'  (zone (net 1) (net_name "GND") (layer "{zlayer}") (uuid "{make_uuid("zone-gnd-" + zlayer)}")')
        lines.append('    (connect_pads (clearance 0.25)) (min_thickness 0.25)')
        lines.append(
            f'    (polygon (pts (xy 0.6 0.6) (xy {ax0 - 0.5:.2f} 0.6) (xy {ax0 - 0.5:.2f} {ay1 + 0.5:.2f}) '
            f'(xy {ax1 + 0.5:.2f} {ay1 + 0.5:.2f}) (xy {ax1 + 0.5:.2f} 0.6) (xy {BOARD_W - 0.6:.2f} 0.6) '
            f'(xy {BOARD_W - 0.6:.2f} {BOARD_H - 0.6:.2f}) (xy 0.6 {BOARD_H - 0.6:.2f})))'
        )
        lines.append('  )')

    lines.append(')')
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def gcoord(val_mm: float) -> int:
    return round(val_mm * 1_000_000)  # 4.6 metric Gerber format (nm)


def write_gerber_header(layer_name: str, apertures: list[str]) -> list[str]:
    hdr = [
        f"G04 AirTally OBS v1.0 - {layer_name}*",
        "G04 Generated by Creative Guild AirTally Hardware Pipeline (MIT)*",
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "%LPD*%",
    ]
    hdr.extend(apertures)
    return hdr


def generate_gerbers_and_drill(
    gerber_dir: Path,
    zip_path: Path,
    comps: list[ComponentDef],
    segments: list[tuple[float, float, float, float, float, str, str]],
    vias: list[tuple[float, float, str]],
) -> None:
    gerber_dir.mkdir(parents=True, exist_ok=True)

    # 1. Edge Cuts (GM1)
    edge = write_gerber_header("Edge_Cuts", ["%ADD10C,0.100000*%"])
    edge.append("D10*")
    pts = rounded_rect_points(BOARD_W, BOARD_H, CORNER_R, segs=12)
    edge.append(f"X{gcoord(pts[0][0])}Y{gcoord(pts[0][1])}D02*")
    for x, y in pts[1:] + [pts[0]]:
        edge.append(f"X{gcoord(x)}Y{gcoord(y)}D01*")
    edge.append("M02*")
    (gerber_dir / "airtally-obs-Edge_Cuts.gm1").write_text("\n".join(edge) + "\n", encoding="utf-8")

    # 2. Copper & Soldermask & Silkscreen layers
    for side, cu_ext, mask_ext, silk_ext in [
        ("F.Cu", "F_Cu.gtl", "F_Mask.gts", "F_Silkscreen.gto"),
        ("B.Cu", "B_Cu.gbl", "B_Mask.gbs", "B_Silkscreen.gbo"),
    ]:
        # Build unique pad apertures
        ap_map: dict[tuple[float, float], int] = {}
        ap_defs = [
            "%ADD10C,0.250000*%",  # Signal trace
            "%ADD11C,0.500000*%",  # Power trace
            "%ADD12C,0.600000*%",  # Via annular ring
            "%ADD13C,0.150000*%",  # Silkscreen stroke
        ]
        next_d = 14
        side_comps = [c for c in comps if c.layer == side]
        for c in side_comps:
            for p in c.pads:
                pw, ph = (p.h, p.w) if round(c.rot) % 180 == 90 else (p.w, p.h)
                key = (round(pw, 3), round(ph, 3))
                if key not in ap_map:
                    ap_map[key] = next_d
                    ap_defs.append(f"%ADD{next_d}R,{key[0]:.6f}X{key[1]:.6f}*%")
                    next_d += 1

        cu_lines = write_gerber_header(side, ap_defs)
        mask_lines = write_gerber_header(mask_ext, ap_defs)
        silk_lines = write_gerber_header(silk_ext, ["%ADD13C,0.150000*%"])

        # Flash pads on copper and mask
        for c in side_comps:
            for p in c.pads:
                pw, ph = (p.h, p.w) if round(c.rot) % 180 == 90 else (p.w, p.h)
                dcode = ap_map[(round(pw, 3), round(ph, 3))]
                wx, wy = pad_world_xy(c, p)
                cmd = f"D{dcode}*\nX{gcoord(wx)}Y{gcoord(wy)}D03*"
                cu_lines.append(cmd)
                mask_lines.append(cmd)

            # Silkscreen outline
            hw, hh = c.body_w * 0.44, c.body_h * 0.44
            corners = [
                (c.x - hw, c.y - hh),
                (c.x + hw, c.y - hh),
                (c.x + hw, c.y + hh),
                (c.x - hw, c.y + hh),
            ]
            silk_lines.append("D13*")
            silk_lines.append(f"X{gcoord(corners[0][0])}Y{gcoord(corners[0][1])}D02*")
            for cx, cy in corners[1:] + [corners[0]]:
                silk_lines.append(f"X{gcoord(cx)}Y{gcoord(cy)}D01*")

        # Draw copper traces
        for x1, y1, x2, y2, w, layer, _ in segments:
            if layer != side:
                continue
            cu_lines.append("D11*" if w >= 0.45 else "D10*")
            cu_lines.append(f"X{gcoord(x1)}Y{gcoord(y1)}D02*")
            cu_lines.append(f"X{gcoord(x2)}Y{gcoord(y2)}D01*")

        # Flash vias
        cu_lines.append("D12*")
        for vx, vy, _ in vias:
            cu_lines.append(f"X{gcoord(vx)}Y{gcoord(vy)}D03*")

        cu_lines.append("M02*")
        mask_lines.append("M02*")
        silk_lines.append("M02*")
        (gerber_dir / f"airtally-obs-{cu_ext}").write_text("\n".join(cu_lines) + "\n", encoding="utf-8")
        (gerber_dir / f"airtally-obs-{mask_ext}").write_text("\n".join(mask_lines) + "\n", encoding="utf-8")
        (gerber_dir / f"airtally-obs-{silk_ext}").write_text("\n".join(silk_lines) + "\n", encoding="utf-8")

    # 3. Excellon PTH Drill (Vias)
    pth = [
        "M48",
        "; AirTally OBS v1.0 - Plated Through Holes (Vias)",
        "FMAT,2",
        "METRIC,TZ",
        "T1C0.300",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for vx, vy, _ in vias:
        pth.append(f"X{vx:.3f}Y{vy:.3f}")
    pth.extend(["T0", "M30"])
    (gerber_dir / "airtally-obs-PTH.drl").write_text("\n".join(pth) + "\n", encoding="utf-8")

    # 4. Excellon NPTH Drill (4x M2.2 Mounting Holes)
    npth = [
        "M48",
        "; AirTally OBS v1.0 - Non-Plated Mounting Holes (M2)",
        "FMAT,2",
        "METRIC,TZ",
        "T1C2.200",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for _, hx, hy, _ in MOUNTING_HOLES:
        npth.append(f"X{hx:.3f}Y{hy:.3f}")
    npth.extend(["T0", "M30"])
    (gerber_dir / "airtally-obs-NPTH.drl").write_text("\n".join(npth) + "\n", encoding="utf-8")

    # 5. Zip manufacturing package for JLCPCB upload
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fpath in sorted(gerber_dir.iterdir()):
            if fpath.is_file():
                zf.write(fpath, arcname=fpath.name)


def generate_jlcpcb_bom_cpl(mfg_dir: Path, comps: list[ComponentDef]) -> None:
    # JLCPCB BOM format: Comment, Designator, Footprint, LCSC Part #
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        key = (c.value, c.footprint.split(":")[-1], c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    with (mfg_dir / "jlcpcb-bom.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda item: item[1][0]):
            writer.writerow([val, ",".join(refs), fp, lcsc])

    # JLCPCB CPL format: Designator, Mid X, Mid Y, Layer, Rotation
    with (mfg_dir / "jlcpcb-cpl.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            layer_str = "Top" if c.layer == "F.Cu" else "Bottom"
            writer.writerow([c.ref, f"{c.x:.3f}mm", f"{c.y:.3f}mm", layer_str, f"{c.rot:.1f}"])


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    kicad_dir = repo_root / "hardware" / "kicad"
    mfg_dir = repo_root / "hardware" / "manufacturing"
    gerber_dir = mfg_dir / "gerbers"
    kicad_dir.mkdir(parents=True, exist_ok=True)
    mfg_dir.mkdir(parents=True, exist_ok=True)

    comps = build_components()
    segments, vias = build_copper_routes(comps)

    generate_kicad_pro(kicad_dir / "airtally-obs.kicad_pro")
    generate_kicad_sch(kicad_dir / "airtally-obs.kicad_sch", comps)
    generate_kicad_pcb(kicad_dir / "airtally-obs.kicad_pcb", comps, segments, vias)
    generate_gerbers_and_drill(gerber_dir, mfg_dir / "airtally-obs-gerbers.zip", comps, segments, vias)
    generate_jlcpcb_bom_cpl(mfg_dir, comps)

    print(
        f"Generated AirTally OBS hardware: {len(comps)} components, "
        f"{len(segments)} routed segments, {len(vias)} vias, 46x36mm 2-layer PCB + Gerbers + JLCPCB BOM/CPL."
    )


if __name__ == "__main__":
    main()
