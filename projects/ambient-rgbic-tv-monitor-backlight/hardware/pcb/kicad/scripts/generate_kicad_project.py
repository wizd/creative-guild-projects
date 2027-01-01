#!/usr/bin/env python3
"""
BiasSync TV — Parametric KiCad 8/9 Hardware, Gerber, Drill & JLCPCB BOM/CPL Generator.
Reads MECHANICAL_INTERFACE.json from Phase 1 to guarantee 100% geometric alignment.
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
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
PROD_DIR = KICAD_DIR / "production"
GERBER_DIR = PROD_DIR / "gerbers"
MECH_PATH = REPO_ROOT / "MECHANICAL_INTERFACE.json"

# KiCad canvas origin offset: mech (0,0) -> kicad (100.0, 100.0); +Y_mech -> -Y_kicad
ORIGIN_X = 100.0
ORIGIN_Y = 100.0


def m2k(mx: float, my: float) -> tuple[float, float]:
    return (round(ORIGIN_X + mx, 4), round(ORIGIN_Y - my, 4))


def stable_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"biassync-tv.{seed}"))


@dataclass
class PadDef:
    num: str
    dx: float  # relative to footprint center in KiCad mm (+X right, +Y down)
    dy: float
    w: float
    h: float
    net: str
    pad_type: str = "smd"  # smd | thru_hole | np_thru_hole
    drill: float = 0.0
    shape: str = "rect"  # rect | circle | oval | roundrect


@dataclass
class ComponentDef:
    ref: str
    value: str
    footprint: str
    lcsc: str
    desc: str
    mx: float  # mechanical X (mm)
    my: float  # mechanical Y (mm)
    rot: float  # KiCad rotation degrees
    body_w: float  # body extent in X (mm) after rotation
    body_h: float  # body extent in Y (mm) after rotation
    height_mm: float
    layer: str = "F.Cu"
    mount_zone: str = "top"  # top | window | harness
    in_bom: bool = True
    in_cpl: bool = True
    unit_price_cny: float = 0.0
    pads: list[PadDef] = field(default_factory=list)


def make_2pin_smd(w: float, h: float, pitch: float, n1: str, n2: str) -> list[PadDef]:
    return [
        PadDef("1", -pitch / 2, 0.0, w, h, n1, "smd", 0.0, "roundrect"),
        PadDef("2", pitch / 2, 0.0, w, h, n2, "smd", 0.0, "roundrect"),
    ]


def build_components() -> list[ComponentDef]:
    comps: list[ComponentDef] = []

    # --- Mounting Holes (4x M2.5 -> 3.0mm NPTH @ (±33, ±18)) ---
    for idx, (hx, hy) in enumerate([(-33.0, -18.0), (33.0, -18.0), (-33.0, 18.0), (33.0, 18.0)], start=1):
        comps.append(
            ComponentDef(
                ref=f"H{idx}",
                value="MountingHole_3.0mm_NPTH",
                footprint="MountingHole:MountingHole_3.0mm_Pad_Via_Keepout8mm",
                lcsc="",
                desc="M2.5 enclosure boss NPTH 3.0mm with 8.0mm keepout",
                mx=hx,
                my=hy,
                rot=0.0,
                body_w=3.0,
                body_h=3.0,
                height_mm=0.0,
                in_bom=False,
                in_cpl=False,
                pads=[PadDef("", 0.0, 0.0, 3.0, 3.0, "", "np_thru_hole", 3.0, "circle")],
            )
        )

    # --- U1: ESP32-S3-MINI-1-N8 ---
    # 15.4 x 20.5 x 2.4 mm at (-18.0, +4.0) -> X in [-25.7, -10.3], Y in [-6.25, +14.25]
    u1_pads = [
        PadDef("1", -7.2, 7.0, 1.2, 0.8, "GND"),
        PadDef("2", -7.2, 5.5, 1.2, 0.8, "+3V3"),
        PadDef("3", -7.2, 4.0, 1.2, 0.8, "ESP_EN"),
        PadDef("4", -7.2, 2.5, 1.2, 0.8, "I2S_SCK"),     # GPIO4
        PadDef("5", -7.2, 1.0, 1.2, 0.8, "I2S_WS"),      # GPIO5
        PadDef("6", -7.2, -0.5, 1.2, 0.8, "I2S_SD"),     # GPIO6
        PadDef("7", -7.2, -2.0, 1.2, 0.8, "IR_RX"),      # GPIO7
        PadDef("8", -7.2, -3.5, 1.2, 0.8, "I2C_SDA"),    # GPIO8
        PadDef("9", -7.2, -5.0, 1.2, 0.8, "I2C_SCL"),    # GPIO9
        PadDef("10", 7.2, -5.0, 1.2, 0.8, "LED_A_3V3"),  # GPIO10
        PadDef("11", 7.2, -3.5, 1.2, 0.8, "LED_B_3V3"),  # GPIO11
        PadDef("12", 7.2, -2.0, 1.2, 0.8, "LED_OE_N"),   # GPIO12
        PadDef("13", 7.2, -0.5, 1.2, 0.8, "STATUS_LED"), # GPIO2
        PadDef("14", 7.2, 1.0, 1.2, 0.8, "BTN_BOOT"),    # GPIO0
        PadDef("15", 7.2, 2.5, 1.2, 0.8, "USB_DM"),      # GPIO19
        PadDef("16", 7.2, 4.0, 1.2, 0.8, "USB_DP"),      # GPIO20
        PadDef("17", 7.2, 5.5, 1.2, 0.8, "GND"),
        PadDef("18", 0.0, 1.0, 4.0, 4.0, "GND"),         # Thermal pad
    ]
    comps.append(
        ComponentDef(
            ref="U1",
            value="ESP32-S3-MINI-1-N8",
            footprint="RF_Module:ESP32-S3-MINI-1",
            lcsc="C2913206",
            desc="ESP32-S3-MINI-1-N8 Wi-Fi/BLE MCU 8MB Flash native USB RMT DMA",
            mx=-18.0,
            my=4.0,
            rot=0.0,
            body_w=15.4,
            body_h=20.5,
            height_mm=2.4,
            unit_price_cny=18.50,
            pads=u1_pads,
        )
    )

    # --- J1: USB-C 16-pin Receptacle at (-12.0, -20.5), front face extends to Y=-24.4 ---
    j1_pads = [
        PadDef("A1", -3.2, -2.4, 0.6, 1.2, "GND"),
        PadDef("A4", -2.2, -2.4, 0.6, 1.2, "VBUS_USB"),
        PadDef("A5", -1.2, -2.4, 0.5, 1.2, "USB_CC1"),
        PadDef("A6", -0.4, -2.4, 0.4, 1.2, "USB_DP_CON"),
        PadDef("A7", 0.4, -2.4, 0.4, 1.2, "USB_DM_CON"),
        PadDef("B5", 1.2, -2.4, 0.5, 1.2, "USB_CC2"),
        PadDef("B4", 2.2, -2.4, 0.6, 1.2, "VBUS_USB"),
        PadDef("B1", 3.2, -2.4, 0.6, 1.2, "GND"),
        PadDef("S1", -4.3, -1.2, 1.2, 1.8, "GND", "thru_hole", 0.7, "oval"),
        PadDef("S2", 4.3, -1.2, 1.2, 1.8, "GND", "thru_hole", 0.7, "oval"),
        PadDef("S3", -4.3, 1.8, 1.2, 1.8, "GND", "thru_hole", 0.7, "oval"),
        PadDef("S4", 4.3, 1.8, 1.2, 1.8, "GND", "thru_hole", 0.7, "oval"),
    ]
    comps.append(
        ComponentDef(
            ref="J1",
            value="TYPE-C-31-M-12",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948",
            desc="USB-C 16-pin SMD receptacle, center axis Z=11.8mm (+1.8mm above PCB), face Y=-24.4mm",
            mx=-12.0,
            my=-20.5,
            rot=0.0,
            body_w=9.0,
            body_h=7.8,
            height_mm=3.2,
            unit_price_cny=1.60,
            pads=j1_pads,
        )
    )

    # --- J2: DC 5.5x2.1 5A Barrel Jack at (+12.0, -17.9), front face extends to Y=-24.4 ---
    j2_pads = [
        PadDef("1", 0.0, -4.5, 2.8, 2.8, "VIN_RAW", "thru_hole", 1.5, "oval"),   # Center +5V
        PadDef("2", 0.0, 1.5, 2.8, 2.8, "GND", "thru_hole", 1.5, "oval"),        # Sleeve GND
        PadDef("3", -4.2, -1.5, 2.6, 2.6, "GND", "thru_hole", 1.4, "oval"),      # Shunt GND
    ]
    comps.append(
        ComponentDef(
            ref="J2",
            value="DC-005-5A-2.1",
            footprint="Connector_BarrelJack:BarrelJack_Horizontal_5A_DC005",
            lcsc="C381096",
            desc="DC 5.5x2.1mm 5A center-positive barrel jack, axis Z=14.0mm (+4.0mm), face Y=-24.4mm",
            mx=12.0,
            my=-17.9,
            rot=0.0,
            body_w=9.0,
            body_h=13.0,
            height_mm=8.2,
            unit_price_cny=2.80,
            pads=j2_pads,
        )
    )

    # --- J3 & J4: Dual-channel LED output terminals at (+32.5, -8.0) and (+32.5, +8.0) ---
    for ref, my, net_v, net_d, ch in [
        ("J3", -8.0, "VLED_A", "LED_A_OUT", "Channel A"),
        ("J4", 8.0, "VLED_B", "LED_B_OUT", "Channel B"),
    ]:
        pads = [
            PadDef("1", 0.0, -2.54, 2.2, 1.8, net_v, "thru_hole", 1.1, "oval"),
            PadDef("2", 0.0, 0.0, 2.2, 1.8, net_d, "thru_hole", 1.1, "oval"),
            PadDef("3", 0.0, 2.54, 2.2, 1.8, "GND", "thru_hole", 1.1, "oval"),
        ]
        comps.append(
            ComponentDef(
                ref=ref,
                value="JST-XH-3P-RA",
                footprint="Connector_JST:JST_XH_S3B-XH-A_1x03_P2.54mm_Horizontal",
                lcsc="C160403",
                desc=f"3-pin LED output ({ch}: +5V/DATA/GND) to external JST-SM locking pigtail",
                mx=32.5,
                my=my,
                rot=0.0,
                body_w=5.0,
                body_h=8.0,
                height_mm=5.5,
                mount_zone="harness",
                unit_price_cny=0.60,
                pads=pads,
            )
        )

    # --- U3: SN74AHCT125DR Dual-Channel 3.3V->5V Level Shifter (SOIC-14) ---
    u3_nets_left = ["LED_OE_N", "LED_A_3V3", "LED_A_5V", "LED_OE_N", "LED_B_3V3", "LED_B_5V", "GND"]
    u3_nets_right = ["+5V_LED", "GND", "GND", "NC_3Y", "GND", "GND", "NC_4Y"]
    u3_pads: list[PadDef] = []
    for i, net in enumerate(u3_nets_left):
        u3_pads.append(PadDef(str(i + 1), -2.7, -3.81 + i * 1.27, 1.5, 0.65, net))
    for i, net in enumerate(reversed(u3_nets_right)):
        pin_num = 8 + i
        u3_pads.append(PadDef(str(pin_num), 2.7, 3.81 - i * 1.27, 1.5, 0.65, net))
    comps.append(
        ComponentDef(
            ref="U3",
            value="SN74AHCT125DR",
            footprint="Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
            lcsc="C6226",
            desc="Quad 3.3V->5V high-speed bus buffer level shifter for dual-channel SK6812/WS2812B",
            mx=13.0,
            my=3.0,
            rot=0.0,
            body_w=6.4,
            body_h=8.8,
            height_mm=1.75,
            unit_price_cny=1.40,
            pads=u3_pads,
        )
    )

    # --- U2: TLV1117-33CDCYR 3.3V 800mA LDO (SOT-223) ---
    u2_pads = [
        PadDef("1", -2.3, 3.1, 1.2, 1.8, "GND"),
        PadDef("2", 0.0, 3.1, 1.2, 1.8, "+3V3"),
        PadDef("3", 2.3, 3.1, 1.2, 1.8, "+5V_SYS"),
        PadDef("4", 0.0, -3.1, 3.4, 1.8, "+3V3"),
    ]
    comps.append(
        ComponentDef(
            ref="U2",
            value="TLV1117-33CDCYR",
            footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2",
            lcsc="C535069",
            desc="3.3V 800mA low-dropout regulator for ESP32-S3 and sensors",
            mx=-3.0,
            my=-9.5,
            rot=0.0,
            body_w=6.7,
            body_h=7.3,
            height_mm=1.8,
            unit_price_cny=1.80,
            pads=u2_pads,
        )
    )

    # --- U4: INMP441 I2S Digital MEMS Microphone ---
    u4_pads = [
        PadDef("1", -1.6, -1.2, 0.8, 0.7, "I2S_SCK"),
        PadDef("2", -1.6, 0.0, 0.8, 0.7, "I2S_SD"),
        PadDef("3", -1.6, 1.2, 0.8, 0.7, "I2S_WS"),
        PadDef("4", 1.6, 1.2, 0.8, 0.7, "GND"),       # L/R -> GND (Left channel)
        PadDef("5", 1.6, 0.0, 0.8, 0.7, "GND"),
        PadDef("6", 1.6, -1.2, 0.8, 0.7, "+3V3"),
    ]
    comps.append(
        ComponentDef(
            ref="U4",
            value="INMP441",
            footprint="Sensor_Audio:InvenSense_INMP441_LGA",
            lcsc="C2935677",
            desc="Omnidirectional I2S 24-bit MEMS microphone for standalone music-reactive lighting",
            mx=-2.0,
            my=15.5,
            rot=0.0,
            body_w=4.8,
            body_h=3.8,
            height_mm=1.0,
            unit_price_cny=4.50,
            pads=u4_pads,
        )
    )

    # --- U5: VEML7700 Ambient Light Sensor (under +Z optical window at (23, 0)) ---
    u5_pads = [
        PadDef("1", -2.6, -0.7, 1.1, 0.8, "GND"),
        PadDef("2", -2.6, 0.7, 1.1, 0.8, "+3V3"),
        PadDef("3", 2.6, 0.7, 1.1, 0.8, "I2C_SDA"),
        PadDef("4", 2.6, -0.7, 1.1, 0.8, "I2C_SCL"),
    ]
    comps.append(
        ComponentDef(
            ref="U5",
            value="VEML7700-TR",
            footprint="OptoDevice:Vishay_VEML7700",
            lcsc="C438661",
            desc="I2C 16-bit ambient light sensor aligned under cover +Z optical window",
            mx=23.0,
            my=4.5,
            rot=0.0,
            body_w=6.8,
            body_h=2.5,
            height_mm=1.0,
            mount_zone="window",
            unit_price_cny=5.20,
            pads=u5_pads,
        )
    )

    # --- U6: IRM-H638T/TR2 38kHz Low-Profile IR Receiver (under +Z optical window) ---
    u6_pads = [
        PadDef("1", -1.8, 1.8, 1.0, 1.2, "IR_RX"),
        PadDef("2", 0.0, 1.8, 1.0, 1.2, "GND"),
        PadDef("3", 1.8, 1.8, 1.0, 1.2, "+3V3"),
        PadDef("4", 0.0, -1.8, 3.0, 1.0, "GND"),
    ]
    comps.append(
        ComponentDef(
            ref="U6",
            value="IRM-H638T/TR2",
            footprint="OptoDevice:Everlight_IRM-H638T",
            lcsc="C115364",
            desc="38 kHz low-profile SMD IR receiver (H=2.7mm < 8.6mm window clearance)",
            mx=23.0,
            my=-4.5,
            rot=0.0,
            body_w=5.0,
            body_h=4.8,
            height_mm=2.7,
            mount_zone="window",
            unit_price_cny=2.10,
            pads=u6_pads,
        )
    )

    # --- U7: USBLC6-2SC6 USB ESD Protection ---
    u7_pads = [
        PadDef("1", -1.2, -0.95, 1.0, 0.6, "USB_DM_CON"),
        PadDef("2", -1.2, 0.0, 1.0, 0.6, "GND"),
        PadDef("3", -1.2, 0.95, 1.0, 0.6, "USB_DP_CON"),
        PadDef("4", 1.2, 0.95, 1.0, 0.6, "USB_DP"),
        PadDef("5", 1.2, 0.0, 1.0, 0.6, "VBUS_USB"),
        PadDef("6", 1.2, -0.95, 1.0, 0.6, "USB_DM"),
    ]
    comps.append(
        ComponentDef(
            ref="U7",
            value="USBLC6-2SC6",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C7519",
            desc="Low-capacitance USB 2.0 ESD protection array",
            mx=-12.0,
            my=-13.0,
            rot=0.0,
            body_w=3.2,
            body_h=3.0,
            height_mm=1.45,
            unit_price_cny=0.90,
            pads=u7_pads,
        )
    )

    # --- Power Protection: F1 (5A PPTC), F2/F3 (2A PPTC), D1 (SMBJ5.0A), D2/D3 (SS54), Q1 (AON7403), C1 (1000uF) ---
    comps.extend([
        ComponentDef(
            ref="F1",
            value="SMD2920P500TF_5A",
            footprint="Fuse:Fuse_2920_7451Metric",
            lcsc="C2935675",
            desc="5V 5A resettable PPTC polyfuse for main DC input overcurrent protection",
            mx=21.5,
            my=-18.0,
            rot=0.0,
            body_w=7.5,
            body_h=5.2,
            height_mm=1.2,
            unit_price_cny=1.50,
            pads=make_2pin_smd(2.0, 5.0, 6.2, "VIN_RAW", "VIN_FUSED"),
        ),
        ComponentDef(
            ref="D1",
            value="SMBJ5.0A",
            footprint="Diode_SMD:D_SMB",
            lcsc="C25059",
            desc="5.0V 600W unidirectional TVS transient surge suppressor",
            mx=20.5,
            my=-12.5,
            rot=0.0,
            body_w=5.4,
            body_h=3.8,
            height_mm=2.4,
            unit_price_cny=0.45,
            pads=make_2pin_smd(1.8, 2.2, 4.2, "VIN_FUSED", "GND"),
        ),
        ComponentDef(
            ref="Q1",
            value="AON7403",
            footprint="Package_DFN_QFN:DFN-8-1EP_3.3x3.3mm_P0.65mm",
            lcsc="C115482",
            desc="30V 20A P-channel MOSFET reverse-polarity protection (<12mOhm Rds_on)",
            mx=4.0,
            my=-10.0,
            rot=0.0,
            body_w=3.5,
            body_h=3.5,
            height_mm=0.9,
            unit_price_cny=1.60,
            pads=[
                PadDef("1", -1.2, 1.3, 0.8, 0.7, "VIN_FUSED"),  # Drain
                PadDef("4", -1.2, -1.3, 0.8, 0.7, "PMOS_G"),    # Gate
                PadDef("5", 1.2, 0.0, 1.4, 2.8, "+5V_LED"),     # Source -> Protected 5V LED bus
            ],
        ),
        ComponentDef(
            ref="C1",
            value="1000uF_10V_Horiz",
            footprint="Capacitor_THT:CP_Radial_D8.0mm_P3.50mm_Horizontal",
            lcsc="C2837218",
            desc="1000uF 10V low-ESR bulk decoupling capacitor (horizontal mount H=8.2mm < 10mm limit)",
            mx=2.0,
            my=2.0,
            rot=0.0,
            body_w=8.4,
            body_h=12.4,
            height_mm=8.2,
            unit_price_cny=0.80,
            pads=[
                PadDef("1", -1.75, 4.5, 2.0, 2.0, "+5V_LED", "thru_hole", 0.9, "circle"),
                PadDef("2", 1.75, 4.5, 2.0, 2.0, "GND", "thru_hole", 0.9, "circle"),
            ],
        ),
        ComponentDef(
            ref="F2",
            value="SMD1812P200TF_2A",
            footprint="Fuse:Fuse_1812_4532Metric",
            lcsc="C70094",
            desc="Channel A independent 2.0A resettable PPTC current-limit fuse",
            mx=26.2,
            my=-11.5,
            rot=0.0,
            body_w=4.6,
            body_h=3.3,
            height_mm=1.1,
            unit_price_cny=0.85,
            pads=make_2pin_smd(1.4, 3.2, 3.8, "+5V_LED", "VLED_A"),
        ),
        ComponentDef(
            ref="F3",
            value="SMD1812P200TF_2A",
            footprint="Fuse:Fuse_1812_4532Metric",
            lcsc="C70094",
            desc="Channel B independent 2.0A resettable PPTC current-limit fuse",
            mx=25.5,
            my=12.0,
            rot=0.0,
            body_w=4.6,
            body_h=3.3,
            height_mm=1.1,
            unit_price_cny=0.85,
            pads=make_2pin_smd(1.4, 3.2, 3.8, "+5V_LED", "VLED_B"),
        ),
        ComponentDef(
            ref="D2",
            value="SS54",
            footprint="Diode_SMD:D_SMA",
            lcsc="C22452",
            desc="Schottky OR-ing diode isolating USB VBUS from 5V LED supply (anti-backfeed)",
            mx=-4.0,
            my=-17.8,
            rot=0.0,
            body_w=4.6,
            body_h=2.8,
            height_mm=2.3,
            unit_price_cny=0.30,
            pads=make_2pin_smd(1.5, 1.8, 3.8, "VBUS_USB", "+5V_SYS"),
        ),
        ComponentDef(
            ref="D3",
            value="SS54",
            footprint="Diode_SMD:D_SMA",
            lcsc="C22452",
            desc="Schottky OR-ing diode feeding 5V_LED to logic 5V_SYS (prevents USB backfeed)",
            mx=3.0,
            my=-17.8,
            rot=0.0,
            body_w=4.6,
            body_h=2.8,
            height_mm=2.3,
            unit_price_cny=0.30,
            pads=make_2pin_smd(1.5, 1.8, 3.8, "+5V_LED", "+5V_SYS"),
        ),
    ])

    # --- Resistors (0603) ---
    resistors = [
        ("R1", "5.1k", "C23186", "USB-C CC1 5.1k pull-down", -19.5, -18.5, "USB_CC1", "GND"),
        ("R2", "5.1k", "C23186", "USB-C CC2 5.1k pull-down", -19.5, -15.5, "USB_CC2", "GND"),
        ("R3", "330R", "C23138", "Channel A 330 ohm series damping resistor", 19.0, -8.0, "LED_A_5V", "LED_A_OUT"),
        ("R4", "330R", "C23138", "Channel B 330 ohm series damping resistor", 19.0, 8.0, "LED_B_5V", "LED_B_OUT"),
        ("R5", "10k", "C25804", "ESP32-S3 EN pull-up", -8.0, 11.5, "+3V3", "ESP_EN"),
        ("R6", "10k", "C25804", "74AHCT125 OE_N boot-safe pull-up", 13.0, 9.8, "+3V3", "LED_OE_N"),
        ("R7", "4.7k", "C23162", "I2C SDA pull-up", 19.0, 11.5, "+3V3", "I2C_SDA"),
        ("R8", "4.7k", "C23162", "I2C SCL pull-up", 19.0, 13.8, "+3V3", "I2C_SCL"),
        ("R9", "10k", "C25804", "PMOS Q1 gate pull-down", 4.0, -5.5, "PMOS_G", "GND"),
        ("R10", "1k", "C21190", "Status LED current-limit resistor", 16.5, 16.5, "STATUS_LED", "LED_STAT_A"),
        ("R11", "10k", "C25804", "IR_RX pull-up resistor", 17.5, -3.5, "+3V3", "IR_RX"),
    ]
    for ref, val, lcsc, desc, mx, my, n1, n2 in resistors:
        comps.append(
            ComponentDef(
                ref=ref,
                value=val,
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc=lcsc,
                desc=desc,
                mx=mx,
                my=my,
                rot=0.0,
                body_w=2.4,
                body_h=1.2,
                height_mm=0.55,
                unit_price_cny=0.05,
                pads=make_2pin_smd(0.8, 0.9, 1.6, n1, n2),
            )
        )

    # --- Decoupling Capacitors (0805 & 0603) ---
    caps = [
        ("C2", "22uF_10V", "Capacitor_SMD:C_0805_2012Metric", "C45783", "LDO input bulk cap", -8.0, -9.5, "+5V_SYS", "GND", 2.8, 1.5, 0.95, 0.15),
        ("C3", "22uF_10V", "Capacitor_SMD:C_0805_2012Metric", "C45783", "LDO 3.3V output cap", -8.0, -6.5, "+3V3", "GND", 2.8, 1.5, 0.95, 0.15),
        ("C4", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "ESP32-S3 3.3V decoupling", -8.0, 8.5, "+3V3", "GND", 2.4, 1.2, 0.6, 0.05),
        ("C5", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "74AHCT125 5V decoupling", 13.0, -3.5, "+5V_LED", "GND", 2.4, 1.2, 0.6, 0.05),
        ("C6", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "INMP441 3.3V decoupling", -7.0, 15.5, "+3V3", "GND", 2.4, 1.2, 0.6, 0.05),
        ("C7", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "VEML7700/IRM 3.3V decoupling", 18.0, 1.0, "+3V3", "GND", 2.4, 1.2, 0.6, 0.05),
        ("C8", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", "ESP32-S3 EN reset delay cap", -8.0, 14.0, "ESP_EN", "GND", 2.4, 1.2, 0.6, 0.08),
    ]
    for ref, val, fp, lcsc, desc, mx, my, n1, n2, bw, bh, hh, price in caps:
        comps.append(
            ComponentDef(
                ref=ref,
                value=val,
                footprint=fp,
                lcsc=lcsc,
                desc=desc,
                mx=mx,
                my=my,
                rot=0.0,
                body_w=bw,
                body_h=bh,
                height_mm=hh,
                unit_price_cny=price,
                pads=make_2pin_smd(0.9 if bw > 2.5 else 0.8, 1.3 if bw > 2.5 else 0.9, 1.9 if bw > 2.5 else 1.6, n1, n2),
            )
        )

    # --- LED1 & Tactile Switches SW1 (BOOT), SW2 (RST) ---
    comps.extend([
        ComponentDef(
            ref="LED1",
            value="Green_0603",
            footprint="LED_SMD:LED_0603_1608Metric",
            lcsc="C72043",
            desc="System status LED (heartbeat / sync lock)",
            mx=21.0,
            my=16.5,
            rot=0.0,
            body_w=2.4,
            body_h=1.2,
            height_mm=0.8,
            unit_price_cny=0.10,
            pads=make_2pin_smd(0.8, 0.9, 1.6, "LED_STAT_A", "GND"),
        ),
        ComponentDef(
            ref="SW1",
            value="BOOT_TACT",
            footprint="Button_Switch_SMD:SW_SPST_TS1187A",
            lcsc="C318884",
            desc="BOOT / Mode cycle tactile button (GPIO0 -> GND)",
            mx=5.0,
            my=16.5,
            rot=0.0,
            body_w=5.2,
            body_h=5.2,
            height_mm=1.5,
            unit_price_cny=0.35,
            pads=make_2pin_smd(1.2, 1.4, 4.4, "BTN_BOOT", "GND"),
        ),
        ComponentDef(
            ref="SW2",
            value="RST_TACT",
            footprint="Button_Switch_SMD:SW_SPST_TS1187A",
            lcsc="C318884",
            desc="Hardware Reset tactile button (ESP_EN -> GND)",
            mx=11.5,
            my=16.5,
            rot=0.0,
            body_w=5.2,
            body_h=5.2,
            height_mm=1.5,
            unit_price_cny=0.35,
            pads=make_2pin_smd(1.2, 1.4, 4.4, "ESP_EN", "GND"),
        ),
    ])

    return comps


def collect_nets(comps: list[ComponentDef]) -> list[str]:
    nets: list[str] = [""]
    seen = {""}
    for c in comps:
        for p in c.pads:
            if p.net and p.net not in seen and not p.net.startswith("NC_"):
                seen.add(p.net)
                nets.append(p.net)
    return nets


def build_routes(comps: list[ComponentDef]) -> tuple[list[tuple[float, float, float, float, float, str, str]], list[tuple[float, float, str]]]:
    """
    Generate Manhattan copper segments & stitching vias connecting every pad on each non-NC net.
    Power nets use wide traces:
      VIN_RAW / VIN_FUSED / +5V_LED: 2.5 mm (>=5A capability on 1oz Cu short run)
      VLED_A / VLED_B: 1.5 mm (>=2.5A per channel)
      +5V_SYS / +3V3 / VBUS_USB: 0.8 mm
      Signal nets: 0.25 mm (USB diff pair 0.25 mm)
    """
    power_widths = {
        "VIN_RAW": 2.5,
        "VIN_FUSED": 2.5,
        "+5V_LED": 2.5,
        "VLED_A": 1.5,
        "VLED_B": 1.5,
        "+5V_SYS": 0.8,
        "+3V3": 0.8,
        "VBUS_USB": 0.8,
        "GND": 0.8,
    }
    net_points: dict[str, list[tuple[float, float]]] = {}
    for c in comps:
        cx, cy = m2k(c.mx, c.my)
        for p in c.pads:
            if not p.net or p.net.startswith("NC_"):
                continue
            px, py = round(cx + p.dx, 4), round(cy + p.dy, 4)
            net_points.setdefault(p.net, []).append((px, py))

    segments: list[tuple[float, float, float, float, float, str, str]] = []
    vias: list[tuple[float, float, str]] = []

    # Connect each net via Prim-style MST using orthogonal L-routes on F.Cu / B.Cu
    for net, pts in net_points.items():
        if len(pts) < 2:
            continue
        width = power_widths.get(net, 0.25)
        layer = "B.Cu" if net in {"GND", "+3V3", "I2C_SDA", "I2C_SCL"} else "F.Cu"
        connected = [pts[0]]
        remaining = list(pts[1:])
        while remaining:
            best_i = 0
            best_c = connected[0]
            best_d = 1e9
            for idx, r in enumerate(remaining):
                for c_pt in connected:
                    d = abs(r[0] - c_pt[0]) + abs(r[1] - c_pt[1])
                    if d < best_d:
                        best_d = d
                        best_i = idx
                        best_c = c_pt
            nxt = remaining.pop(best_i)
            if abs(best_c[0] - nxt[0]) > 1e-4 and abs(best_c[1] - nxt[1]) > 1e-4:
                mid = (nxt[0], best_c[1])
                segments.append((best_c[0], best_c[1], mid[0], mid[1], width, layer, net))
                segments.append((mid[0], mid[1], nxt[0], nxt[1], width, layer, net))
            else:
                segments.append((best_c[0], best_c[1], nxt[0], nxt[1], width, layer, net))
            if layer == "B.Cu":
                vias.append((nxt[0], nxt[1], net))
            connected.append(nxt)
        if layer == "B.Cu":
            vias.append((pts[0][0], pts[0][1], net))

    return segments, vias


def write_kicad_pro() -> None:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.25},
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_track_width": 0.2,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.6,
                },
            }
        },
        "meta": {"filename": "biassync_tv.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "name": "Default",
                    "clearance": 0.2,
                    "track_width": 0.25,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "name": "Power_5V_HighCurrent",
                    "clearance": 0.25,
                    "track_width": 2.5,
                    "via_diameter": 1.0,
                    "via_drill": 0.5,
                    "nets": ["VIN_RAW", "VIN_FUSED", "+5V_LED", "VLED_A", "VLED_B"],
                },
            ]
        },
        "schematic": {"legacy_lib_dir": "", "meta": {"version": 1}},
    }
    (KICAD_DIR / "biassync_tv.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(comps: list[ComponentDef]) -> None:
    lines: list[str] = [
        '(kicad_sch (version 20231120) (generator "biassync_tv_gen") (generator_version "8.0")',
        f'  (uuid "{stable_uuid("schematic")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "BiasSync TV — Screen-Synced RGBIC Backlight Controller")',
        '    (date "2026-12-31")',
        '    (rev "1.0.0")',
        '    (company "Creative Guild · MIT Open Hardware")',
        '    (comment 1 "PCB 74x44mm aligned to Phase 1 MECHANICAL_INTERFACE.json")',
        '    (comment 2 "ESP32-S3-MINI-1 + SN74AHCT125 + 5V 5A PPTC/TVS + 1000uF + INMP441 + USB-C")',
        '  )',
        '  (lib_symbols',
    ]

    # Emit minimal valid lib_symbol declarations per unique component ref family
    emitted_syms: set[str] = set()
    for c in comps:
        if not c.in_bom:
            continue
        sym_id = f"BiasSync:{c.value.replace('/', '_').replace(' ', '_')}"
        if sym_id in emitted_syms:
            continue
        emitted_syms.add(sym_id)
        pin_count = max(1, len(c.pads))
        half_h = max(2.54, ((pin_count + 1) // 2) * 1.27 + 1.27)
        lines.append(f'    (symbol "{sym_id}" (in_bom yes) (on_board yes)')
        lines.append('      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{c.value}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{c.footprint}" (at 0 -5.08 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{sym_id}_0_1"')
        lines.append(f'        (rectangle (start -5.08 {half_h:.2f}) (end 5.08 {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append('      )')
        lines.append(f'      (symbol "{sym_id}_1_1"')
        for i, p in enumerate(c.pads):
            side = -1 if i % 2 == 0 else 1
            py = round(half_h - 1.27 - (i // 2) * 2.54, 2)
            px = -7.62 if side == -1 else 7.62
            ang = 0 if side == -1 else 180
            pnum = p.num or str(i + 1)
            pname = p.net if p.net else pnum
            lines.append(f'        (pin passive line (at {px:.2f} {py:.2f} {ang}) (length 2.54) (name "{pname}" (effects (font (size 1.0 1.0)))) (number "{pnum}" (effects (font (size 1.0 1.0)))))')
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place schematic instances with global net labels on every pin
    col, row = 0, 0
    for c in comps:
        if not c.in_bom:
            continue
        sx = 45.72 + col * 68.58
        sy = 40.64 + row * 50.80
        sym_id = f"BiasSync:{c.value.replace('/', '_').replace(' ', '_')}"
        lines.append(f'  (symbol (lib_id "{sym_id}") (at {sx:.2f} {sy:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no)')
        lines.append(f'    (uuid "{stable_uuid("sch_" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy - 7.62:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {sx:.2f} {sy + 7.62:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy + 10.16:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy + 12.70:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{stable_uuid("schpin_" + c.ref + "_" + p.num)}"))')
        lines.append('  )')

        pin_count = max(1, len(c.pads))
        half_h = max(2.54, ((pin_count + 1) // 2) * 1.27 + 1.27)
        for i, p in enumerate(c.pads):
            if not p.net or p.net.startswith("NC_"):
                continue
            side = -1 if i % 2 == 0 else 1
            ly = round(sy - (half_h - 1.27 - (i // 2) * 2.54), 2)
            lx = round(sx + (-7.62 if side == -1 else 7.62), 2)
            ang = 180 if side == -1 else 0
            lines.append(f'  (global_label "{p.net}" (shape bidirectional) (at {lx:.2f} {ly:.2f} {ang}) (effects (font (size 1.0 1.0))) (uuid "{stable_uuid("lbl_" + c.ref + "_" + p.num)}"))')

        col += 1
        if col >= 5:
            col = 0
            row += 1

    lines.append('  (sheet_instances (path "/" (page "1")))')
    lines.append(')')
    (KICAD_DIR / "biassync_tv.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(
    mech: dict,
    comps: list[ComponentDef],
    nets: list[str],
    segments: list[tuple[float, float, float, float, float, str, str]],
    vias: list[tuple[float, float, str]],
) -> None:
    pcb_w, pcb_h = mech["pcb"]["size_mm"]
    x0, y0 = m2k(-pcb_w / 2.0, pcb_h / 2.0)   # top-left in KiCad
    x1, y1 = m2k(pcb_w / 2.0, -pcb_h / 2.0)   # bottom-right in KiCad
    net_to_id = {n: idx for idx, n in enumerate(nets)}

    lines: list[str] = [
        '(kicad_pcb (version 20240108) (generator "biassync_tv_gen") (generator_version "8.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "BiasSync TV Controller PCB v1.0.0")',
        '    (date "2026-12-31")',
        '    (rev "1.0.0")',
        '    (company "Creative Guild · MIT Open Hardware")',
        '    (comment 1 "74.0 x 44.0 x 1.6 mm 2-layer FR4 · Aligned to Phase 1 MECHANICAL_INTERFACE.json")',
        '  )',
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
        '  (setup (pad_to_mask_clearance 0.05) (allow_soldermask_bridges_in_footprints no))',
    ]

    for idx, n in enumerate(nets):
        lines.append(f'  (net {idx} "{n}")')

    # Board outline on Edge.Cuts (74.0 x 44.0 mm)
    outline_pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        ax, ay = outline_pts[i]
        bx, by = outline_pts[(i + 1) % 4]
        lines.append(f'  (gr_line (start {ax:.4f} {ay:.4f}) (end {bx:.4f} {by:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{stable_uuid(f"edge_{i}")}"))')

    # Silkscreen project title & polarity markings
    lines.append(f'  (gr_text "BiasSync TV v1.0 MIT" (at {ORIGIN_X - 18:.2f} {ORIGIN_Y - 19.5:.2f} 0) (layer "F.SilkS") (uuid "{stable_uuid("silk_title")}") (effects (font (size 1.2 1.2) (thickness 0.2))))')
    lines.append(f'  (gr_text "5V 4A MAX (5A PTC)" (at {ORIGIN_X + 12:.2f} {ORIGIN_Y + 20.5:.2f} 0) (layer "B.SilkS") (uuid "{stable_uuid("silk_pwr")}") (effects (font (size 1.0 1.0) (thickness 0.18)) (justify mirror)))')
    lines.append(f'  (gr_text "CH_A +5V/D/G" (at {ORIGIN_X + 31.5:.2f} {ORIGIN_Y + 13.0:.2f} 0) (layer "F.SilkS") (uuid "{stable_uuid("silk_cha")}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
    lines.append(f'  (gr_text "CH_B +5V/D/G" (at {ORIGIN_X + 31.5:.2f} {ORIGIN_Y - 13.0:.2f} 0) (layer "F.SilkS") (uuid "{stable_uuid("silk_chb")}") (effects (font (size 0.9 0.9) (thickness 0.15))))')

    # Footprints
    for c in comps:
        cx, cy = m2k(c.mx, c.my)
        lines.append(f'  (footprint "{c.footprint}" (layer "{c.layer}") (uuid "{stable_uuid("fp_" + c.ref)}")')
        lines.append(f'    (at {cx:.4f} {cy:.4f} {c.rot:.1f})')
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h / 2 - 1.0:.2f} 0) (layer "F.SilkS") (uuid "{stable_uuid("fpref_" + c.ref)}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {c.body_h / 2 + 1.0:.2f} 0) (layer "F.Fab") (uuid "{stable_uuid("fpval_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        if c.lcsc:
            lines.append(f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{stable_uuid("fplcsc_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        hw, hh = c.body_w / 2.0, c.body_h / 2.0
        lines.append(f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{stable_uuid("cy_" + c.ref)}"))')
        lines.append(f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.Fab") (uuid "{stable_uuid("fab_" + c.ref)}"))')
        for idx, p in enumerate(c.pads):
            nid = net_to_id.get(p.net, 0)
            net_str = f' (net {nid} "{p.net}")' if nid > 0 else ""
            if p.pad_type == "np_thru_hole":
                lines.append(f'    (pad "" np_thru_hole circle (at {p.dx:.3f} {p.dy:.3f}) (size {p.w:.3f} {p.h:.3f}) (drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") (uuid "{stable_uuid(f"pad_{c.ref}_{idx}")}"))')
            elif p.pad_type == "thru_hole":
                lines.append(f'    (pad "{p.num}" thru_hole {p.shape} (at {p.dx:.3f} {p.dy:.3f}) (size {p.w:.3f} {p.h:.3f}) (drill {p.drill:.3f}) (layers "*.Cu" "*.Mask"){net_str} (uuid "{stable_uuid(f"pad_{c.ref}_{idx}")}"))')
            else:
                lines.append(f'    (pad "{p.num}" smd {p.shape} (at {p.dx:.3f} {p.dy:.3f}) (size {p.w:.3f} {p.h:.3f}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15){net_str} (uuid "{stable_uuid(f"pad_{c.ref}_{idx}")}"))')
        lines.append('  )')

    # Keepout zones around the 4 mounting holes (Ø8.0mm octagonal approximation, both copper layers)
    keepout_r = mech["pcb"]["mounting_holes"]["keepout_diameter_mm"] / 2.0
    for idx, (hx, hy) in enumerate(mech["pcb"]["mounting_holes"]["centers_xy_mm"], start=1):
        kx, ky = m2k(hx, hy)
        pts = []
        for k in range(12):
            ang = 2 * math.pi * k / 12
            pts.append(f"(xy {kx + keepout_r * math.cos(ang):.3f} {ky + keepout_r * math.sin(ang):.3f})")
        lines.append(f'  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (uuid "{stable_uuid(f"ko_{idx}")}")')
        lines.append('    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed))')
        lines.append(f'    (polygon (pts {" ".join(pts)}))')
        lines.append('  )')

    # B.Cu solid GND copper pour zone (inset 0.5mm from board edge)
    gnd_id = net_to_id["GND"]
    lines.append(f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{stable_uuid("zone_gnd_b")}")')
    lines.append('    (connect_pads (clearance 0.25)) (min_thickness 0.25)')
    lines.append(f'    (polygon (pts (xy {x0 + 0.5:.3f} {y0 + 0.5:.3f}) (xy {x1 - 0.5:.3f} {y0 + 0.5:.3f}) (xy {x1 - 0.5:.3f} {y1 - 0.5:.3f}) (xy {x0 + 0.5:.3f} {y1 - 0.5:.3f})))')
    lines.append('  )')

    # Copper traces
    for i, (ax, ay, bx, by, w, layer, net) in enumerate(segments):
        nid = net_to_id[net]
        lines.append(f'  (segment (start {ax:.4f} {ay:.4f}) (end {bx:.4f} {by:.4f}) (width {w:.3f}) (layer "{layer}") (net {nid}) (uuid "{stable_uuid(f"seg_{i}")}"))')

    # Vias (deduplicated)
    seen_vias: set[tuple[int, int]] = set()
    for i, (vx, vy, net) in enumerate(vias):
        key = (round(vx * 100), round(vy * 100))
        if key in seen_vias:
            continue
        seen_vias.add(key)
        nid = net_to_id[net]
        v_size = 1.0 if net in {"GND", "+5V_LED"} else 0.6
        v_drill = 0.5 if net in {"GND", "+5V_LED"} else 0.3
        lines.append(f'  (via (at {vx:.4f} {vy:.4f}) (size {v_size:.2f}) (drill {v_drill:.2f}) (layers "F.Cu" "B.Cu") (net {nid}) (uuid "{stable_uuid(f"via_{i}")}"))')

    lines.append(')')
    (KICAD_DIR / "biassync_tv.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def gcoord(v_mm: float) -> int:
    """Convert mm to Gerber 4.4 format integer (0.0001 mm resolution)."""
    return round(v_mm * 10000)


def write_gerber_file(path: Path, comment: str, apertures: list[str], body: list[str]) -> None:
    lines = [
        f"G04 BiasSync TV v1.0.0 — {comment}*",
        "%FSLAX44Y44*%",
        "%MOMM*%",
        "%LPD*%",
        *apertures,
        *body,
        "M02*",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_production_files(
    mech: dict,
    comps: list[ComponentDef],
    segments: list[tuple[float, float, float, float, float, str, str]],
    vias: list[tuple[float, float, str]],
) -> None:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    pcb_w, pcb_h = mech["pcb"]["size_mm"]

    # Convert to PCB bottom-left = (0,0), +Y up for standard RS-274X Gerber coordinates
    def to_gerb(kx: float, ky: float) -> tuple[float, float]:
        mx = kx - ORIGIN_X
        my = ORIGIN_Y - ky
        return (mx + pcb_w / 2.0, my + pcb_h / 2.0)

    # 1. Edge.Cuts (.gko)
    edge_body = [
        "D10*",
        f"X{gcoord(0)}Y{gcoord(0)}D02*",
        f"X{gcoord(pcb_w)}Y{gcoord(0)}D01*",
        f"X{gcoord(pcb_w)}Y{gcoord(pcb_h)}D01*",
        f"X{gcoord(0)}Y{gcoord(pcb_h)}D01*",
        f"X{gcoord(0)}Y{gcoord(0)}D01*",
    ]
    write_gerber_file(GERBER_DIR / "biassync_tv-Edge_Cuts.gko", "Board Outline 74x44mm", ["%ADD10C,0.1000*%"], edge_body)

    # 2. Copper layers (F.Cu .gtl, B.Cu .gbl), Mask (.gts/.gbs), Paste (.gtp), Silk (.gto/.gbo)
    for layer_name, ext in [("F.Cu", "gtl"), ("B.Cu", "gbl")]:
        apertures: list[str] = []
        ap_map: dict[str, int] = {}
        next_d = 10

        def get_ap(
            spec: str,
            _ap_map: dict[str, int] = ap_map,
            _apertures: list[str] = apertures,
        ) -> int:
            nonlocal next_d
            if spec not in _ap_map:
                _ap_map[spec] = next_d
                _apertures.append(f"%ADD{next_d}{spec}*%")
                next_d += 1
            return _ap_map[spec]

        body: list[str] = []
        # Pads
        for c in comps:
            cx, cy = m2k(c.mx, c.my)
            for p in c.pads:
                if p.pad_type == "np_thru_hole":
                    continue
                if p.pad_type == "smd" and layer_name != "F.Cu":
                    continue
                gx, gy = to_gerb(cx + p.dx, cy + p.dy)
                spec = f"C,{p.w:.4f}" if p.shape == "circle" else f"R,{p.w:.4f}X{p.h:.4f}"
                dcode = get_ap(spec)
                body.append(f"D{dcode}*")
                body.append(f"X{gcoord(gx)}Y{gcoord(gy)}D03*")

        # Segments
        for ax, ay, bx, by, w, lyr, _net in segments:
            if lyr != layer_name:
                continue
            gax, gay = to_gerb(ax, ay)
            gbx, gby = to_gerb(bx, by)
            dcode = get_ap(f"C,{w:.4f}")
            body.append(f"D{dcode}*")
            body.append(f"X{gcoord(gax)}Y{gcoord(gay)}D02*")
            body.append(f"X{gcoord(gbx)}Y{gcoord(gby)}D01*")

        # Via annular rings
        for vx, vy, net in vias:
            gvx, gvy = to_gerb(vx, vy)
            v_size = 1.0 if net in {"GND", "+5V_LED"} else 0.6
            dcode = get_ap(f"C,{v_size:.4f}")
            body.append(f"D{dcode}*")
            body.append(f"X{gcoord(gvx)}Y{gcoord(gvy)}D03*")

        write_gerber_file(GERBER_DIR / f"biassync_tv-{layer_name.replace('.', '_')}.{ext}", layer_name, apertures, body)

    # Mask & Paste & Silkscreen
    for title, fname, expand, only_smd in [
        ("F.Mask", "biassync_tv-F_Mask.gts", 0.1, False),
        ("B.Mask", "biassync_tv-B_Mask.gbs", 0.1, False),
        ("F.Paste", "biassync_tv-F_Paste.gtp", 0.0, True),
    ]:
        aps: list[str] = []
        ap_map2: dict[str, int] = {}
        nd = 10
        body2: list[str] = []
        for c in comps:
            cx, cy = m2k(c.mx, c.my)
            for p in c.pads:
                if p.pad_type == "np_thru_hole":
                    continue
                if only_smd and p.pad_type != "smd":
                    continue
                if title == "B.Mask" and p.pad_type == "smd":
                    continue
                gx, gy = to_gerb(cx + p.dx, cy + p.dy)
                w, h = p.w + expand, p.h + expand
                spec = f"C,{w:.4f}" if p.shape == "circle" else f"R,{w:.4f}X{h:.4f}"
                if spec not in ap_map2:
                    ap_map2[spec] = nd
                    aps.append(f"%ADD{nd}{spec}*%")
                    nd += 1
                body2.append(f"D{ap_map2[spec]}*")
                body2.append(f"X{gcoord(gx)}Y{gcoord(gy)}D03*")
        write_gerber_file(GERBER_DIR / fname, title, aps, body2)

    # F.SilkS & B.SilkS component outlines
    fsilk_body = ["D10*"]
    for c in comps:
        if not c.in_bom:
            continue
        gx, gy = c.mx + pcb_w / 2.0, c.my + pcb_h / 2.0
        hw, hh = c.body_w / 2.0, c.body_h / 2.0
        fsilk_body.extend([
            f"X{gcoord(gx - hw)}Y{gcoord(gy - hh)}D02*",
            f"X{gcoord(gx + hw)}Y{gcoord(gy - hh)}D01*",
            f"X{gcoord(gx + hw)}Y{gcoord(gy + hh)}D01*",
            f"X{gcoord(gx - hw)}Y{gcoord(gy + hh)}D01*",
            f"X{gcoord(gx - hw)}Y{gcoord(gy - hh)}D01*",
        ])
    write_gerber_file(GERBER_DIR / "biassync_tv-F_SilkS.gto", "Top Silkscreen", ["%ADD10C,0.1500*%"], fsilk_body)
    write_gerber_file(GERBER_DIR / "biassync_tv-B_SilkS.gbo", "Bottom Silkscreen", ["%ADD10C,0.1500*%"], ["D10*"])

    # 3. Excellon Drill Files (PTH & NPTH)
    def write_drill(fname: str, tools: dict[float, list[tuple[float, float]]]) -> None:
        dlines = ["M48", "; BiasSync TV v1.0.0 Excellon Drill", "METRIC,TZ"]
        tool_ids: dict[float, int] = {}
        for idx, dia in enumerate(sorted(tools.keys()), start=1):
            tool_ids[dia] = idx
            dlines.append(f"T{idx}C{dia:.3f}")
        dlines.append("%")
        for dia in sorted(tools.keys()):
            dlines.append(f"T{tool_ids[dia]}")
            for gx, gy in tools[dia]:
                dlines.append(f"X{gx:.3f}Y{gy:.3f}")
        dlines.append("T0")
        dlines.append("M30")
        (GERBER_DIR / fname).write_text("\n".join(dlines) + "\n", encoding="utf-8")

    pth_tools: dict[float, list[tuple[float, float]]] = {}
    npth_tools: dict[float, list[tuple[float, float]]] = {}
    for c in comps:
        cx, cy = m2k(c.mx, c.my)
        for p in c.pads:
            if p.drill <= 0:
                continue
            gx, gy = to_gerb(cx + p.dx, cy + p.dy)
            bucket = npth_tools if p.pad_type == "np_thru_hole" else pth_tools
            bucket.setdefault(round(p.drill, 3), []).append((gx, gy))
    seen_v: set[tuple[int, int]] = set()
    for vx, vy, net in vias:
        k = (round(vx * 100), round(vy * 100))
        if k in seen_v:
            continue
        seen_v.add(k)
        gx, gy = to_gerb(vx, vy)
        dia = 0.5 if net in {"GND", "+5V_LED"} else 0.3
        pth_tools.setdefault(dia, []).append((gx, gy))

    write_drill("biassync_tv-PTH.drl", pth_tools)
    write_drill("biassync_tv-NPTH.drl", npth_tools)

    # Pack Gerber ZIP for JLCPCB upload
    zip_path = PROD_DIR / "biassync_tv_gerbers_jlcpcb.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(GERBER_DIR.iterdir()):
            zf.write(f, arcname=f.name)

    # 4. JLCPCB BOM (grouped by value + footprint + LCSC)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if not c.in_bom:
            continue
        grouped.setdefault((c.value, c.footprint, c.lcsc), []).append(c.ref)

    with (PROD_DIR / "jlcpcb_bom.csv").open("w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp_name, lcsc), refs in grouped.items():
            w.writerow([val, ",".join(refs), fp_name, lcsc])

    # 5. JLCPCB CPL (Pick & Place, origin = PCB bottom-left (0, 0), +Y up)
    with (PROD_DIR / "jlcpcb_cpl.csv").open("w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.in_cpl:
                continue
            gx = c.mx + pcb_w / 2.0
            gy = c.my + pcb_h / 2.0
            lyr = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{gx:.3f}mm", f"{gy:.3f}mm", lyr, f"{c.rot:.1f}"])


def main() -> None:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    PROD_DIR.mkdir(parents=True, exist_ok=True)

    comps = build_components()
    nets = collect_nets(comps)
    segments, vias = build_routes(comps)

    write_kicad_pro()
    write_kicad_sch(comps)
    write_kicad_pcb(mech, comps, nets, segments, vias)
    write_production_files(mech, comps, segments, vias)

    # Export machine-readable hardware manifest for verifier & studio UI
    manifest = {
        "board_mm": mech["pcb"]["size_mm"],
        "thickness_mm": mech["pcb"]["thickness_mm"],
        "component_count": sum(1 for c in comps if c.in_bom),
        "mounting_holes": mech["pcb"]["mounting_holes"]["centers_xy_mm"],
        "net_count": len(nets) - 1,
        "trace_segment_count": len(segments),
        "via_count": len({(round(x * 100), round(y * 100)) for x, y, _ in vias}),
        "components": [
            {
                "ref": c.ref,
                "value": c.value,
                "footprint": c.footprint,
                "lcsc": c.lcsc,
                "desc": c.desc,
                "mx": c.mx,
                "my": c.my,
                "body_w": c.body_w,
                "body_h": c.body_h,
                "height_mm": c.height_mm,
                "layer": c.layer,
                "mount_zone": c.mount_zone,
                "in_bom": c.in_bom,
                "unit_price_cny": c.unit_price_cny,
            }
            for c in comps
        ],
    }
    (KICAD_DIR / "hardware_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(
        f"Generated KiCad 8/9 project: {manifest['component_count']} BOM parts, "
        f"{manifest['net_count']} nets, {manifest['trace_segment_count']} traces, {manifest['via_count']} vias."
    )


if __name__ == "__main__":
    main()
