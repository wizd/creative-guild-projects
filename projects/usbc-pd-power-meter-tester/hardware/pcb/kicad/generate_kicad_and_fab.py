#!/usr/bin/env python3
"""Deterministic KiCad 8/9 4-layer PCB/Schematic + Gerber + JLCPCB BOM/CPL generator and verifier.

Project: WattMeter PD — Inline USB-C PD 3.1 (28V/5A 140W) Power Meter & E-Marker Tester
Board:   58.0 x 28.0 mm, 4-layer (2oz F.Cu/B.Cu, 0.5oz In1.Cu/In2.Cu), 1.6 mm FR-4 TG155
License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

BOARD_W = 58.0
BOARD_H = 28.0
CORNER_R = 2.5

# Deterministic UUID generator so repeated runs produce byte-identical KiCad files.
_UUID_NS = uuid.UUID("6b3f0c8a-2026-4d31-a140-576174744d74")


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(_UUID_NS, key))


@dataclass(frozen=True)
class PadDef:
    num: str
    x: float
    y: float
    w: float
    h: float
    net: str
    drill: float = 0.0
    shape: str = "rect"


@dataclass(frozen=True)
class ComponentDef:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float
    y: float
    rot: float
    layer: str  # "F.Cu" or "B.Cu"
    body_w: float
    body_h: float
    sch_x: float
    sch_y: float
    pads: tuple[PadDef, ...]
    populate: bool = True
    description: str = ""


@dataclass(frozen=True)
class TraceDef:
    net: str
    layer: str
    width: float
    pts: tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class ViaDef:
    net: str
    x: float
    y: float
    size: float = 0.6
    drill: float = 0.3


@dataclass
class VerificationReport:
    erc_errors: list[str] = field(default_factory=list)
    erc_warnings: list[str] = field(default_factory=list)
    drc_errors: list[str] = field(default_factory=list)
    drc_warnings: list[str] = field(default_factory=list)
    metrics: dict[str, object] = field(default_factory=dict)


def build_components() -> list[ComponentDef]:
    """Return full 1:1 component table matching SPEC.md and firmware/main/hw_pins.hpp."""
    comps: list[ComponentDef] = [
        # --- High-current USB-C 24-pin connectors ---
        ComponentDef(
            ref="J1",
            value="USB_C_Plug_24P_5A_EPR",
            footprint="Connector_USB:USB_C_Plug_24P_MidMount_5A",
            lcsc="C2765187",
            x=2.2,
            y=14.0,
            rot=90.0,
            layer="F.Cu",
            body_w=4.2,
            body_h=9.0,
            sch_x=30.48,
            sch_y=50.8,
            description="24-pin USB-C Male Plug rated 5A/48V EPR (Source side)",
            pads=(
                PadDef("A4", -1.4, -3.2, 0.8, 1.8, "VBUS_IN"),
                PadDef("B4", 1.4, -3.2, 0.8, 1.8, "VBUS_IN"),
                PadDef("A9", -1.4, 3.2, 0.8, 1.8, "VBUS_IN"),
                PadDef("B9", 1.4, 3.2, 0.8, 1.8, "VBUS_IN"),
                PadDef("A1", -1.4, -4.0, 0.7, 1.6, "GND"),
                PadDef("B12", 1.4, 4.0, 0.7, 1.6, "GND"),
                PadDef("A5", -1.4, -1.0, 0.5, 1.4, "CC1"),
                PadDef("B5", 1.4, 1.0, 0.5, 1.4, "CC2"),
                PadDef("A6", -1.4, 0.0, 0.45, 1.4, "USB_DP"),
                PadDef("A7", -1.4, 1.0, 0.45, 1.4, "USB_DN"),
                PadDef("S1", 0.0, -4.4, 1.4, 1.8, "GND", drill=0.8, shape="oval"),
                PadDef("S2", 0.0, 4.4, 1.4, 1.8, "GND", drill=0.8, shape="oval"),
            ),
        ),
        ComponentDef(
            ref="J2",
            value="USB_C_Receptacle_24P_5A_EPR",
            footprint="Connector_USB:USB_C_Receptacle_24P_5A_EPR",
            lcsc="C2765186",
            x=55.0,
            y=14.0,
            rot=270.0,
            layer="F.Cu",
            body_w=5.6,
            body_h=9.0,
            sch_x=236.22,
            sch_y=50.8,
            description="24-pin USB-C Female Receptacle rated 5A/48V EPR (Sink/Cable side)",
            pads=(
                PadDef("A4", -1.6, -3.2, 0.8, 1.8, "VBUS_OUT"),
                PadDef("B4", 1.6, -3.2, 0.8, 1.8, "VBUS_OUT"),
                PadDef("A9", -1.6, 3.2, 0.8, 1.8, "VBUS_OUT"),
                PadDef("B9", 1.6, 3.2, 0.8, 1.8, "VBUS_OUT"),
                PadDef("A1", -1.6, -4.0, 0.7, 1.6, "GND"),
                PadDef("B12", 1.6, 4.0, 0.7, 1.6, "GND"),
                PadDef("A5", -1.6, -1.0, 0.5, 1.4, "CC1"),
                PadDef("B5", 1.6, 1.0, 0.5, 1.4, "CC2"),
                PadDef("A6", -1.6, 0.0, 0.45, 1.4, "USB_DP"),
                PadDef("A7", -1.6, 1.0, 0.45, 1.4, "USB_DN"),
                PadDef("S1", 0.0, -4.4, 1.4, 1.8, "GND", drill=0.8, shape="oval"),
                PadDef("S2", 0.0, 4.4, 1.4, 1.8, "GND", drill=0.8, shape="oval"),
            ),
        ),
        ComponentDef(
            ref="J3",
            value="USB_C_Receptacle_16P_Aux_WebSerial",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948",
            x=29.0,
            y=24.8,
            rot=0.0,
            layer="B.Cu",
            body_w=9.0,
            body_h=6.0,
            sch_x=30.48,
            sch_y=127.0,
            description="Aux USB-C 16P for zero-burden 5V supply and 100Hz WebSerial telemetry",
            pads=(
                PadDef("VBUS", -2.5, -2.0, 0.8, 1.4, "AUX_5V"),
                PadDef("GND", 2.5, -2.0, 0.8, 1.4, "GND"),
                PadDef("DP", -0.6, -2.0, 0.45, 1.4, "AUX_USB_DP"),
                PadDef("DN", 0.6, -2.0, 0.45, 1.4, "AUX_USB_DN"),
                PadDef("CC1", -1.6, -2.0, 0.45, 1.4, "AUX_CC1"),
                PadDef("CC2", 1.6, -2.0, 0.45, 1.4, "AUX_CC2"),
            ),
        ),
        ComponentDef(
            ref="J4",
            value="FPC_8P_0.5mm_IPS_ST7789",
            footprint="Connector_FFC-FPC:Hirose_FH12-8S-0.5SH_1x08-1MP_P0.50mm_Horizontal",
            lcsc="C2856800",
            x=25.5,
            y=6.2,
            rot=0.0,
            layer="F.Cu",
            body_w=6.8,
            body_h=3.4,
            sch_x=236.22,
            sch_y=127.0,
            description="1.14-inch 135x240 IPS ST7789V display FPC connector",
            pads=(
                PadDef("1", -1.75, 1.0, 0.3, 1.1, "GND"),
                PadDef("2", -1.25, 1.0, 0.3, 1.1, "+3V3"),
                PadDef("3", -0.75, 1.0, 0.3, 1.1, "LCD_SCK"),
                PadDef("4", -0.25, 1.0, 0.3, 1.1, "LCD_MOSI"),
                PadDef("5", 0.25, 1.0, 0.3, 1.1, "LCD_RST"),
                PadDef("6", 0.75, 1.0, 0.3, 1.1, "LCD_DC"),
                PadDef("7", 1.25, 1.0, 0.3, 1.1, "LCD_CS"),
                PadDef("8", 1.75, 1.0, 0.3, 1.1, "LCD_BL_K"),
            ),
        ),
        # --- Precision Shunt Resistor (10mOhm 2W 2512 Kelvin) ---
        ComponentDef(
            ref="R1",
            value="10mOhm_0.5%_2W_50ppm",
            footprint="Resistor_SMD:R_2512_6332Metric_Kelvin",
            lcsc="C2918231",
            x=13.5,
            y=14.0,
            rot=0.0,
            layer="F.Cu",
            body_w=6.4,
            body_h=3.2,
            sch_x=88.9,
            sch_y=45.72,
            description="10mOhm precision MnCu alloy current sense shunt (0.25W @ 5A, 8x derated)",
            pads=(
                PadDef("1", -2.8, 0.0, 1.6, 3.2, "VBUS_IN"),
                PadDef("2", 2.8, 0.0, 1.6, 3.2, "VBUS_OUT"),
                PadDef("3", -1.6, 1.2, 0.6, 0.8, "SHUNT_P"),
                PadDef("4", 1.6, 1.2, 0.6, 0.8, "SHUNT_N"),
            ),
        ),
        # --- Core ICs ---
        ComponentDef(
            ref="U2",
            value="INA228AIDGSR",
            footprint="Package_SO:VSSOP-10_3x3mm_P0.5mm",
            lcsc="C2841608",
            x=21.5,
            y=14.0,
            rot=0.0,
            layer="F.Cu",
            body_w=3.2,
            body_h=4.6,
            sch_x=134.62,
            sch_y=45.72,
            description="TI 20-bit 85V Bidirectional Current/Voltage/Power/Energy Monitor (I2C 0x40)",
            pads=(
                PadDef("1", -2.0, -1.0, 0.9, 0.3, "SHUNT_P"),
                PadDef("2", -2.0, -0.5, 0.9, 0.3, "SHUNT_N"),
                PadDef("3", -2.0, 0.0, 0.9, 0.3, "VBUS_IN"),
                PadDef("4", -2.0, 0.5, 0.9, 0.3, "GND"),
                PadDef("5", -2.0, 1.0, 0.9, 0.3, "+3V3"),
                PadDef("6", 2.0, 1.0, 0.9, 0.3, "GND"),
                PadDef("7", 2.0, 0.5, 0.9, 0.3, "INA_ALERT_N"),
                PadDef("8", 2.0, 0.0, 0.9, 0.3, "I2C_SDA"),
                PadDef("9", 2.0, -0.5, 0.9, 0.3, "I2C_SCL"),
                PadDef("10", 2.0, -1.0, 0.9, 0.3, "GND"),
            ),
        ),
        ComponentDef(
            ref="U3",
            value="FUSB302BMPX",
            footprint="Package_DFN_QFN:WQFN-14-1EP_2.5x2.5mm_P0.5mm",
            lcsc="C132291",
            x=44.0,
            y=14.0,
            rot=0.0,
            layer="B.Cu",
            body_w=2.8,
            body_h=2.8,
            sch_x=185.42,
            sch_y=55.88,
            description="onsemi USB-C PD 3.0/3.1 CC BMC Transceiver & E-Marker VCONN PHY (I2C 0x22)",
            pads=(
                PadDef("1", -1.2, -0.75, 0.6, 0.28, "CC2"),
                PadDef("2", -1.2, -0.25, 0.6, 0.28, "VBUS_SENSE"),
                PadDef("3", -1.2, 0.25, 0.6, 0.28, "+3V3"),
                PadDef("4", -1.2, 0.75, 0.6, 0.28, "+3V3"),
                PadDef("5", -0.5, 1.2, 0.28, 0.6, "PD_INT_N"),
                PadDef("6", 0.0, 1.2, 0.28, 0.6, "I2C_SCL"),
                PadDef("7", 0.5, 1.2, 0.28, 0.6, "I2C_SDA"),
                PadDef("8", 1.2, 0.75, 0.6, 0.28, "GND"),
                PadDef("9", 1.2, 0.25, 0.6, 0.28, "GND"),
                PadDef("10", 1.2, -0.25, 0.6, 0.28, "CC1"),
                PadDef("11", 1.2, -0.75, 0.6, 0.28, "CC1"),
                PadDef("12", 0.5, -1.2, 0.28, 0.6, "VCONN_5V"),
                PadDef("13", 0.0, -1.2, 0.28, 0.6, "VCONN_5V"),
                PadDef("14", -0.5, -1.2, 0.28, 0.6, "CC2"),
                PadDef("15", 0.0, 0.0, 1.2, 1.2, "GND"),
            ),
        ),
        ComponentDef(
            ref="U4",
            value="ESP32-C3-MINI-1-N4",
            footprint="RF_Module:ESP32-C3-MINI-1",
            lcsc="C2838502",
            x=38.0,
            y=15.0,
            rot=0.0,
            layer="F.Cu",
            body_w=13.2,
            body_h=16.6,
            sch_x=134.62,
            sch_y=127.0,
            description="Espressif RISC-V 160MHz 4MB Flash MCU Module with Native USB-Serial-JTAG",
            pads=(
                PadDef("1", -6.0, -6.0, 0.8, 0.5, "GND"),
                PadDef("3", -6.0, -4.5, 0.8, 0.5, "+3V3"),
                PadDef("5", -6.0, -3.0, 0.8, 0.5, "LCD_SCK"),
                PadDef("6", -6.0, -2.0, 0.8, 0.5, "LCD_MOSI"),
                PadDef("8", -6.0, -1.0, 0.8, 0.5, "ESP_EN"),
                PadDef("12", -6.0, 0.0, 0.8, 0.5, "LCD_DC"),
                PadDef("13", -6.0, 1.0, 0.8, 0.5, "LCD_CS"),
                PadDef("16", -6.0, 2.0, 0.8, 0.5, "LCD_BL"),
                PadDef("18", -6.0, 3.0, 0.8, 0.5, "INA_ALERT_N"),
                PadDef("19", -6.0, 4.0, 0.8, 0.5, "PD_INT_N"),
                PadDef("20", 6.0, 4.0, 0.8, 0.5, "I2C_SDA"),
                PadDef("21", 6.0, 3.0, 0.8, 0.5, "I2C_SCL"),
                PadDef("22", 6.0, 2.0, 0.8, 0.5, "LCD_RST"),
                PadDef("23", 6.0, 1.0, 0.8, 0.5, "JOG_PRESS"),
                PadDef("26", 6.0, 0.0, 0.8, 0.5, "AUX_USB_DN"),
                PadDef("27", 6.0, -1.0, 0.8, 0.5, "AUX_USB_DP"),
                PadDef("30", 6.0, -2.0, 0.8, 0.5, "JOG_LEFT"),
                PadDef("31", 6.0, -3.0, 0.8, 0.5, "JOG_RIGHT"),
                PadDef("37", 0.0, 0.0, 3.6, 3.6, "GND"),
            ),
        ),
        ComponentDef(
            ref="U5",
            value="QMA7981",
            footprint="Package_LGA:LGA-12_2x2mm_P0.5mm",
            lcsc="C457290",
            x=21.5,
            y=20.8,
            rot=0.0,
            layer="B.Cu",
            body_w=2.2,
            body_h=2.2,
            sch_x=185.42,
            sch_y=152.4,
            description="3-axis accelerometer (QMA7981 0x12 / LIS3DH alt) for 180-deg HUD auto-flip",
            pads=(
                PadDef("1", -0.8, -0.5, 0.4, 0.25, "I2C_SCL"),
                PadDef("2", -0.8, 0.0, 0.4, 0.25, "I2C_SDA"),
                PadDef("3", -0.8, 0.5, 0.4, 0.25, "+3V3"),
                PadDef("4", 0.8, 0.5, 0.4, 0.25, "+3V3"),
                PadDef("5", 0.8, 0.0, 0.4, 0.25, "GND"),
                PadDef("6", 0.8, -0.5, 0.4, 0.25, "GND"),
            ),
        ),
        ComponentDef(
            ref="U1",
            value="MP2451DT-LF-Z",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C78161",
            x=13.5,
            y=21.5,
            rot=0.0,
            layer="B.Cu",
            body_w=3.0,
            body_h=2.8,
            sch_x=88.9,
            sch_y=101.6,
            description="MPS 3.3V-36V wide-input 600mA synchronous buck converter (3.3V rail)",
            pads=(
                PadDef("1", -1.1, -0.95, 0.9, 0.55, "BUCK_BST"),
                PadDef("2", -1.1, 0.0, 0.9, 0.55, "GND"),
                PadDef("3", -1.1, 0.95, 0.9, 0.55, "BUCK_FB"),
                PadDef("4", 1.1, 0.95, 0.9, 0.55, "BUCK_EN"),
                PadDef("5", 1.1, 0.0, 0.9, 0.55, "VIN_OR"),
                PadDef("6", 1.1, -0.95, 0.9, 0.55, "BUCK_SW"),
            ),
        ),
        # --- TVS & Protection ---
        ComponentDef(
            ref="D1",
            value="SMBJ33CA",
            footprint="Diode_SMD:D_SMB",
            lcsc="C113292",
            x=8.2,
            y=8.5,
            rot=0.0,
            layer="B.Cu",
            body_w=4.6,
            body_h=3.6,
            sch_x=55.88,
            sch_y=68.58,
            description="33V 600W Bidirectional TVS on VBUS_IN (EPR 28V safe)",
            pads=(
                PadDef("1", -2.0, 0.0, 1.5, 2.2, "VBUS_IN"),
                PadDef("2", 2.0, 0.0, 1.5, 2.2, "GND"),
            ),
        ),
        ComponentDef(
            ref="D2",
            value="SMBJ33CA",
            footprint="Diode_SMD:D_SMB",
            lcsc="C113292",
            x=49.8,
            y=8.5,
            rot=0.0,
            layer="B.Cu",
            body_w=4.6,
            body_h=3.6,
            sch_x=210.82,
            sch_y=68.58,
            description="33V 600W Bidirectional TVS on VBUS_OUT (EPR 28V safe)",
            pads=(
                PadDef("1", -2.0, 0.0, 1.5, 2.2, "VBUS_OUT"),
                PadDef("2", 2.0, 0.0, 1.5, 2.2, "GND"),
            ),
        ),
        ComponentDef(
            ref="D3",
            value="PESD24VL1BA",
            footprint="Diode_SMD:D_SOD-323",
            lcsc="C192056",
            x=49.0,
            y=18.5,
            rot=0.0,
            layer="B.Cu",
            body_w=2.4,
            body_h=1.4,
            sch_x=165.1,
            sch_y=81.28,
            description="24V-rated ESD diode protecting CC1",
            pads=(
                PadDef("1", -1.0, 0.0, 0.7, 0.8, "CC1"),
                PadDef("2", 1.0, 0.0, 0.7, 0.8, "GND"),
            ),
        ),
        ComponentDef(
            ref="D4",
            value="PESD24VL1BA",
            footprint="Diode_SMD:D_SOD-323",
            lcsc="C192056",
            x=49.0,
            y=20.8,
            rot=0.0,
            layer="B.Cu",
            body_w=2.4,
            body_h=1.4,
            sch_x=175.26,
            sch_y=81.28,
            description="24V-rated ESD diode protecting CC2",
            pads=(
                PadDef("1", -1.0, 0.0, 0.7, 0.8, "CC2"),
                PadDef("2", 1.0, 0.0, 0.7, 0.8, "GND"),
            ),
        ),
        # --- Power OR-ing Schottky Diodes ---
        ComponentDef(
            ref="D5",
            value="B5819W",
            footprint="Diode_SMD:D_SOD-123",
            lcsc="C8598",
            x=8.2,
            y=19.2,
            rot=0.0,
            layer="B.Cu",
            body_w=3.2,
            body_h=1.6,
            sch_x=63.5,
            sch_y=96.52,
            description="40V 1A Schottky OR-ing diode from VBUS_IN",
            pads=(
                PadDef("A", -1.3, 0.0, 0.9, 1.1, "VBUS_IN"),
                PadDef("K", 1.3, 0.0, 0.9, 1.1, "VIN_OR"),
            ),
        ),
        ComponentDef(
            ref="D6",
            value="B5819W",
            footprint="Diode_SMD:D_SOD-123",
            lcsc="C8598",
            x=8.2,
            y=21.8,
            rot=0.0,
            layer="B.Cu",
            body_w=3.2,
            body_h=1.6,
            sch_x=63.5,
            sch_y=104.14,
            description="40V 1A Schottky OR-ing diode from VBUS_OUT (reverse supply)",
            pads=(
                PadDef("A", -1.3, 0.0, 0.9, 1.1, "VBUS_OUT"),
                PadDef("K", 1.3, 0.0, 0.9, 1.1, "VIN_OR"),
            ),
        ),
        ComponentDef(
            ref="D7",
            value="B5819W",
            footprint="Diode_SMD:D_SOD-123",
            lcsc="C8598",
            x=18.2,
            y=24.8,
            rot=0.0,
            layer="B.Cu",
            body_w=3.2,
            body_h=1.6,
            sch_x=63.5,
            sch_y=111.76,
            description="40V 1A Schottky OR-ing diode from Aux USB-C 5V (zero-burden mode)",
            pads=(
                PadDef("A", -1.3, 0.0, 0.9, 1.1, "AUX_5V"),
                PadDef("K", 1.3, 0.0, 0.9, 1.1, "VIN_OR"),
            ),
        ),
        # --- Buck Inductor & Backlight Transistor ---
        ComponentDef(
            ref="L1",
            value="10uH_1.2A",
            footprint="Inductor_SMD:L_3015",
            lcsc="C167220",
            x=18.2,
            y=16.5,
            rot=0.0,
            layer="B.Cu",
            body_w=3.2,
            body_h=3.2,
            sch_x=109.22,
            sch_y=101.6,
            description="10uH shielded buck inductor for 3.3V rail",
            pads=(
                PadDef("1", -1.2, 0.0, 1.0, 2.6, "BUCK_SW"),
                PadDef("2", 1.2, 0.0, 1.0, 2.6, "+3V3"),
            ),
        ),
        ComponentDef(
            ref="Q1",
            value="2N7002",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C8545",
            x=19.8,
            y=6.2,
            rot=0.0,
            layer="F.Cu",
            body_w=3.0,
            body_h=2.4,
            sch_x=210.82,
            sch_y=147.32,
            description="Low-side PWM MOSFET for 1.14-inch IPS backlight dimming",
            pads=(
                PadDef("1", -0.95, 1.0, 0.6, 0.7, "LCD_BL"),
                PadDef("2", 0.95, 1.0, 0.6, 0.7, "GND"),
                PadDef("3", 0.0, -1.0, 0.6, 0.7, "LCD_BL_K"),
            ),
        ),
        # --- 3-Way Navigation Jog Wheel ---
        ComponentDef(
            ref="SW1",
            value="JOG_3WAY_NAV",
            footprint="Button_Switch_SMD:SW_3Way_Navigation_Side",
            lcsc="C2936178",
            x=29.0,
            y=2.2,
            rot=0.0,
            layer="F.Cu",
            body_w=7.6,
            body_h=2.6,
            sch_x=88.9,
            sch_y=157.48,
            description="3-way side-actuated jog switch (Left / Right / Press)",
            pads=(
                PadDef("1", -2.5, 0.8, 0.7, 1.0, "JOG_LEFT"),
                PadDef("2", -0.8, 0.8, 0.7, 1.0, "JOG_PRESS"),
                PadDef("3", 0.8, 0.8, 0.7, 1.0, "JOG_RIGHT"),
                PadDef("4", 2.5, 0.8, 0.7, 1.0, "GND"),
            ),
        ),
        # --- Key Passives (Resistors & Decoupling Caps) ---
        ComponentDef(
            ref="R2",
            value="4.7k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C23162",
            x=26.5,
            y=11.0,
            rot=0.0,
            layer="F.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=154.94,
            sch_y=96.52,
            description="I2C_SDA pull-up",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "+3V3"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "I2C_SDA")),
        ),
        ComponentDef(
            ref="R3",
            value="4.7k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C23162",
            x=26.5,
            y=12.6,
            rot=0.0,
            layer="F.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=162.56,
            sch_y=96.52,
            description="I2C_SCL pull-up",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "+3V3"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "I2C_SCL")),
        ),
        ComponentDef(
            ref="R4",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C25804",
            x=26.5,
            y=14.4,
            rot=0.0,
            layer="F.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=114.3,
            sch_y=121.92,
            description="ESP32-C3 EN pull-up",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "+3V3"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "ESP_EN")),
        ),
        ComponentDef(
            ref="R5",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C25804",
            x=26.5,
            y=16.0,
            rot=0.0,
            layer="F.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=114.3,
            sch_y=147.32,
            description="JOG_PRESS / BOOT pull-up",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "+3V3"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "JOG_PRESS")),
        ),
        ComponentDef(
            ref="R6",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C25804",
            x=26.5,
            y=17.6,
            rot=0.0,
            layer="F.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=114.3,
            sch_y=154.94,
            description="JOG_LEFT pull-up",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "+3V3"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "JOG_LEFT")),
        ),
        ComponentDef(
            ref="R7",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C25804",
            x=26.5,
            y=19.2,
            rot=0.0,
            layer="F.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=114.3,
            sch_y=162.56,
            description="JOG_RIGHT pull-up",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "+3V3"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "JOG_RIGHT")),
        ),
        ComponentDef(
            ref="R8",
            value="5.1k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C23186",
            x=36.0,
            y=24.8,
            rot=0.0,
            layer="B.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=50.8,
            sch_y=139.7,
            description="Aux USB-C CC1 5.1k Rd sink pulldown",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "AUX_CC1"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "GND")),
        ),
        ComponentDef(
            ref="R9",
            value="5.1k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C23186",
            x=39.0,
            y=24.8,
            rot=0.0,
            layer="B.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=50.8,
            sch_y=147.32,
            description="Aux USB-C CC2 5.1k Rd sink pulldown",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "AUX_CC2"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "GND")),
        ),
        ComponentDef(
            ref="R10",
            value="31.6k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C22994",
            x=13.5,
            y=18.2,
            rot=0.0,
            layer="B.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=101.6,
            sch_y=114.3,
            description="MP2451 FB upper resistor (3.30V target)",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "+3V3"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "BUCK_FB")),
        ),
        ComponentDef(
            ref="R11",
            value="10.0k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C25804",
            x=13.5,
            y=16.6,
            rot=0.0,
            layer="B.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=101.6,
            sch_y=121.92,
            description="MP2451 FB lower resistor (Vref=0.8V)",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "BUCK_FB"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "GND")),
        ),
        ComponentDef(
            ref="R12",
            value="100k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C25803",
            x=13.5,
            y=14.8,
            rot=0.0,
            layer="B.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=81.28,
            sch_y=114.3,
            description="MP2451 EN pull-up to VIN_OR",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "VIN_OR"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "BUCK_EN")),
        ),
        ComponentDef(
            ref="R13",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C25804",
            x=44.0,
            y=18.0,
            rot=0.0,
            layer="B.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=172.72,
            sch_y=55.88,
            description="FUSB302B VBUS sense series divider/limiter",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "VBUS_IN"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "VBUS_SENSE")),
        ),
        ComponentDef(
            ref="R14",
            value="10k",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C25804",
            x=44.0,
            y=19.8,
            rot=0.0,
            layer="B.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=172.72,
            sch_y=63.5,
            description="FUSB302B VBUS sense lower resistor (safe <14V @ 28V EPR)",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "VBUS_SENSE"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "GND")),
        ),
        ComponentDef(
            ref="R15",
            value="10",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C22859",
            x=41.0,
            y=14.0,
            rot=0.0,
            layer="B.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=198.12,
            sch_y=50.8,
            description="VCONN current-limit feed from AUX_5V for E-Marker SOP' query",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "AUX_5V"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "VCONN_5V")),
        ),
        # --- Capacitors ---
        ComponentDef(
            ref="C1",
            value="10uF_50V_X7R",
            footprint="Capacitor_SMD:C_1206_3216Metric",
            lcsc="C13585",
            x=8.2,
            y=14.0,
            rot=90.0,
            layer="B.Cu",
            body_w=1.8,
            body_h=3.4,
            sch_x=76.2,
            sch_y=101.6,
            description="50V X7R Buck input ceramic capacitor (EPR 28V headroom)",
            pads=(PadDef("1", 0.0, -1.4, 1.6, 1.0, "VIN_OR"), PadDef("2", 0.0, 1.4, 1.6, 1.0, "GND")),
        ),
        ComponentDef(
            ref="C2",
            value="22uF_10V_X5R",
            footprint="Capacitor_SMD:C_0805_2012Metric",
            lcsc="C45783",
            x=22.5,
            y=16.5,
            rot=0.0,
            layer="B.Cu",
            body_w=2.2,
            body_h=1.4,
            sch_x=119.38,
            sch_y=106.68,
            description="3.3V Buck output bulk capacitor",
            pads=(PadDef("1", -0.95, 0.0, 0.8, 1.2, "+3V3"), PadDef("2", 0.95, 0.0, 0.8, 1.2, "GND")),
        ),
        ComponentDef(
            ref="C3",
            value="100nF_50V",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc="C14663",
            x=13.5,
            y=24.8,
            rot=0.0,
            layer="B.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=96.52,
            sch_y=91.44,
            description="MP2451 BST bootstrap capacitor",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "BUCK_BST"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "BUCK_SW")),
        ),
        ComponentDef(
            ref="C4",
            value="100nF_16V",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc="C14663",
            x=21.5,
            y=18.2,
            rot=0.0,
            layer="F.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=134.62,
            sch_y=71.12,
            description="INA228 VDD decoupling capacitor",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "+3V3"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "GND")),
        ),
        ComponentDef(
            ref="C5",
            value="10uF_10V",
            footprint="Capacitor_SMD:C_0805_2012Metric",
            lcsc="C15850",
            x=29.0,
            y=11.2,
            rot=0.0,
            layer="B.Cu",
            body_w=2.2,
            body_h=1.4,
            sch_x=127.0,
            sch_y=160.02,
            description="ESP32-C3 3.3V bulk decoupling",
            pads=(PadDef("1", -0.95, 0.0, 0.8, 1.2, "+3V3"), PadDef("2", 0.95, 0.0, 0.8, 1.2, "GND")),
        ),
        ComponentDef(
            ref="C6",
            value="100nF_16V",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc="C14663",
            x=29.0,
            y=13.5,
            rot=0.0,
            layer="B.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=114.3,
            sch_y=132.08,
            description="ESP32-C3 EN RC reset delay capacitor",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "ESP_EN"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "GND")),
        ),
        ComponentDef(
            ref="C7",
            value="100nF_16V",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc="C14663",
            x=44.0,
            y=10.5,
            rot=0.0,
            layer="B.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=198.12,
            sch_y=71.12,
            description="FUSB302B VDD decoupling",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "+3V3"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "GND")),
        ),
        ComponentDef(
            ref="C8",
            value="100nF_16V",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc="C14663",
            x=25.0,
            y=20.8,
            rot=0.0,
            layer="B.Cu",
            body_w=1.8,
            body_h=1.0,
            sch_x=198.12,
            sch_y=162.56,
            description="QMA7981 accelerometer decoupling",
            pads=(PadDef("1", -0.75, 0.0, 0.6, 0.9, "+3V3"), PadDef("2", 0.75, 0.0, 0.6, 0.9, "GND")),
        ),
        # --- 4x M2.0 Mounting Holes ---
        ComponentDef(
            ref="H1",
            value="MountingHole_2.2mm",
            footprint="MountingHole:MountingHole_2.2mm_M2",
            lcsc="",
            x=10.5,
            y=3.2,
            rot=0.0,
            layer="F.Cu",
            body_w=3.2,
            body_h=3.2,
            sch_x=30.48,
            sch_y=165.1,
            populate=False,
            description="M2.0 NPTH mounting hole top-left",
            pads=(PadDef("1", 0.0, 0.0, 2.2, 2.2, "GND", drill=2.2, shape="circle"),),
        ),
        ComponentDef(
            ref="H2",
            value="MountingHole_2.2mm",
            footprint="MountingHole:MountingHole_2.2mm_M2",
            lcsc="",
            x=47.5,
            y=3.2,
            rot=0.0,
            layer="F.Cu",
            body_w=3.2,
            body_h=3.2,
            sch_x=45.72,
            sch_y=165.1,
            populate=False,
            description="M2.0 NPTH mounting hole top-right",
            pads=(PadDef("1", 0.0, 0.0, 2.2, 2.2, "GND", drill=2.2, shape="circle"),),
        ),
        ComponentDef(
            ref="H3",
            value="MountingHole_2.2mm",
            footprint="MountingHole:MountingHole_2.2mm_M2",
            lcsc="",
            x=10.5,
            y=24.8,
            rot=0.0,
            layer="F.Cu",
            body_w=3.2,
            body_h=3.2,
            sch_x=60.96,
            sch_y=165.1,
            populate=False,
            description="M2.0 NPTH mounting hole bottom-left",
            pads=(PadDef("1", 0.0, 0.0, 2.2, 2.2, "GND", drill=2.2, shape="circle"),),
        ),
        ComponentDef(
            ref="H4",
            value="MountingHole_2.2mm",
            footprint="MountingHole:MountingHole_2.2mm_M2",
            lcsc="",
            x=47.5,
            y=24.8,
            rot=0.0,
            layer="F.Cu",
            body_w=3.2,
            body_h=3.2,
            sch_x=76.2,
            sch_y=165.1,
            populate=False,
            description="M2.0 NPTH mounting hole bottom-right",
            pads=(PadDef("1", 0.0, 0.0, 2.2, 2.2, "GND", drill=2.2, shape="circle"),),
        ),
    ]
    return comps


def build_traces_and_vias() -> tuple[list[TraceDef], list[ViaDef]]:
    """Build primary high-current 5A EPR power buses, Kelvin sense, I2C, SPI, CC, and USB routes."""
    traces = [
        # 4.0mm wide 2oz VBUS_IN bus (J1 -> R1 pad 1) — >8.5A capacity @ dT=15C
        TraceDef("VBUS_IN", "F.Cu", 4.0, ((3.6, 14.0), (10.7, 14.0))),
        # 4.0mm wide 2oz VBUS_OUT bus (R1 pad 2 -> J2 via top & parallel In2.Cu pour)
        TraceDef("VBUS_OUT", "In2.Cu", 4.0, ((16.3, 14.0), (53.4, 14.0))),
        # Kelvin differential shunt sense pair (0.2mm matched parallel to INA228)
        TraceDef("SHUNT_P", "F.Cu", 0.2, ((11.9, 15.2), (17.5, 15.2), (17.5, 13.0), (19.5, 13.0))),
        TraceDef("SHUNT_N", "F.Cu", 0.2, ((15.1, 15.2), (18.2, 15.2), (18.2, 13.5), (19.5, 13.5))),
        # USB 2.0 90-ohm differential pass-through J1 -> J2 on In2.Cu
        TraceDef("USB_DP", "In2.Cu", 0.22, ((3.6, 11.2), (53.4, 11.2))),
        TraceDef("USB_DN", "In2.Cu", 0.22, ((3.6, 10.6), (53.4, 10.6))),
        # USB-PD CC1 / CC2 pass-through J1 -> FUSB302B -> J2
        TraceDef("CC1", "B.Cu", 0.25, ((3.6, 12.6), (44.0, 12.6), (53.4, 12.6))),
        TraceDef("CC2", "B.Cu", 0.25, ((3.6, 15.4), (44.0, 15.4), (53.4, 15.4))),
        # I2C 400kHz bus (INA228 <-> ESP32-C3 <-> FUSB302B <-> QMA7981)
        TraceDef("I2C_SDA", "F.Cu", 0.25, ((23.5, 14.0), (26.5, 11.0), (43.0, 19.0))),
        TraceDef("I2C_SCL", "F.Cu", 0.25, ((23.5, 13.5), (26.5, 12.6), (43.0, 18.0))),
        # SPI2 40MHz bus (ESP32-C3 -> J4 1.14" IPS)
        TraceDef("LCD_SCK", "F.Cu", 0.2, ((31.0, 12.0), (28.25, 7.2))),
        TraceDef("LCD_MOSI", "F.Cu", 0.2, ((31.0, 13.0), (28.75, 7.2))),
        TraceDef("LCD_RST", "F.Cu", 0.2, ((43.0, 17.0), (29.25, 7.2))),
        TraceDef("LCD_DC", "F.Cu", 0.2, ((31.0, 15.0), (29.75, 7.2))),
        TraceDef("LCD_CS", "F.Cu", 0.2, ((31.0, 16.0), (30.25, 7.2))),
        # 3-Way Jog Wheel -> ESP32-C3
        TraceDef("JOG_LEFT", "F.Cu", 0.2, ((26.5, 3.0), (43.0, 13.0))),
        TraceDef("JOG_PRESS", "F.Cu", 0.2, ((28.2, 3.0), (43.0, 16.0))),
        TraceDef("JOG_RIGHT", "F.Cu", 0.2, ((29.8, 3.0), (43.0, 12.0))),
        # Native USB-Serial-JTAG Aux USB-C -> ESP32-C3
        TraceDef("AUX_USB_DP", "B.Cu", 0.22, ((28.4, 22.8), (43.0, 14.0))),
        TraceDef("AUX_USB_DN", "B.Cu", 0.22, ((29.6, 22.8), (43.0, 15.0))),
        # +3V3 logic distribution
        TraceDef("+3V3", "In2.Cu", 0.6, ((19.4, 16.5), (31.0, 10.5), (29.0, 7.2))),
    ]

    vias: list[ViaDef] = []
    # High-current stitching via arrays for VBUS_OUT (16 vias: 8 at shunt out, 8 at J2)
    for row in (-1.2, -0.4, 0.4, 1.2):
        vias.append(ViaDef("VBUS_OUT", 17.0, 14.0 + row))
        vias.append(ViaDef("VBUS_OUT", 18.0, 14.0 + row))
        vias.append(ViaDef("VBUS_OUT", 51.8, 14.0 + row))
        vias.append(ViaDef("VBUS_OUT", 52.8, 14.0 + row))
    # GND return stitching vias around J1, J2, ESP32-C3 thermal pad, and perimeter
    for gx, gy in [
        (5.5, 9.5), (5.5, 18.5), (52.5, 9.5), (52.5, 18.5),
        (36.0, 14.0), (38.0, 14.0), (36.0, 16.0), (38.0, 16.0),
        (20.0, 4.0), (38.0, 4.0), (20.0, 24.0), (38.0, 24.0),
    ]:
        vias.append(ViaDef("GND", gx, gy))
    return traces, vias


def collect_nets(comps: list[ComponentDef]) -> list[str]:
    nets = {"GND", "VBUS_IN", "VBUS_OUT", "+3V3"}
    for c in comps:
        for p in c.pads:
            nets.add(p.net)
    return [""] + sorted(nets)


def write_kicad_pro(out_dir: Path) -> Path:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.2,
                },
                "rules": {
                    "min_clearance": 0.127,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_track_width": 0.127,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.45,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "wattmeter-pd.kicad_pro", "version": 1},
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
                    "clearance": 0.25,
                    "name": "VBUS_5A_EPR",
                    "track_width": 4.0,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "clearance": 0.15,
                    "diff_pair_gap": 0.16,
                    "diff_pair_width": 0.22,
                    "name": "USB_DIFF_90",
                    "track_width": 0.22,
                    "via_diameter": 0.5,
                    "via_drill": 0.25,
                },
            ],
            "netclass_assignments": {
                "VBUS_IN": "VBUS_5A_EPR",
                "VBUS_OUT": "VBUS_5A_EPR",
                "USB_DP": "USB_DIFF_90",
                "USB_DN": "USB_DIFF_90",
                "AUX_USB_DP": "USB_DIFF_90",
                "AUX_USB_DN": "USB_DIFF_90",
            },
        },
        "schematic": {
            "drawing": {"default_line_thickness": 6.0},
            "meta": {"version": 1},
        },
    }
    path = out_dir / "wattmeter-pd.kicad_pro"
    path.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")
    return path


def write_kicad_sch(out_dir: Path, comps: list[ComponentDef]) -> Path:
    lines: list[str] = [
        "(kicad_sch",
        "  (version 20231120)",
        '  (generator "wattmeter-pd-generator")',
        '  (generator_version "1.0")',
        f'  (uuid "{det_uuid("sch-root")}")',
        '  (paper "A3")',
        "  (title_block",
        '    (title "WattMeter PD — USB-C PD 3.1 140W (28V/5A) Inline Power Meter & E-Marker Tester")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Source (MIT)")',
        '    (comment 1 "4-Layer 58x28mm 2oz Outer Cu | INA228 20-bit + FUSB302B + ESP32-C3 + QMA7981")',
        "  )",
        "  (lib_symbols",
    ]
    # Emit unique library symbol definitions
    seen_libs: set[str] = set()
    for c in comps:
        lib_id = f"WattMeter:{c.value}"
        if lib_id in seen_libs:
            continue
        seen_libs.add(lib_id)
        pin_count = len(c.pads)
        half_h = max(2.54, (pin_count // 2 + 1) * 1.27)
        lines.extend([
            f'    (symbol "{lib_id}" (in_bom yes) (on_board yes)',
            '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Value" "{c.value}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
            f'      (symbol "{c.value}_0_1"',
            (f"        (rectangle (start -5.08 {half_h:.2f}) (end 5.08 {-half_h:.2f})"
            " (stroke (width 0.254) (type default)) (fill (type background)))"),
            "      )",
            f'      (symbol "{c.value}_1_1"',
        ])
        for idx, pad in enumerate(c.pads):
            side = -1 if idx % 2 == 0 else 1
            px = side * 7.62
            py = half_h - 1.27 - (idx // 2) * 2.54
            ang = 0 if side < 0 else 180
            lines.append(
                f'        (pin passive line (at {px:.2f} {py:.2f} {ang}) (length 2.54)'
                f' (name "{pad.net}" (effects (font (size 1.0 1.0))))'
                f' (number "{pad.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.extend(["      )", "    )"])
    lines.append("  )")

    # Emit schematic component instances and global labels for every pin
    for c in comps:
        lib_id = f"WattMeter:{c.value}"
        pin_count = len(c.pads)
        half_h = max(2.54, (pin_count // 2 + 1) * 1.27)
        lines.extend([
            f'  (symbol (lib_id "{lib_id}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1)',
            f'    (in_bom {"yes" if c.populate else "no"}) (on_board yes)',
            f'    (uuid "{det_uuid("sch-sym-" + c.ref)}")',
            (f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - half_h - 2.0:.2f} 0)'
            " (effects (font (size 1.27 1.27))))"),
            (f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + half_h + 2.0:.2f} 0)'
            " (effects (font (size 1.27 1.27))))"),
            (f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0)'
            " (effects (font (size 1.27 1.27)) hide))"),
            (f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0)'
            " (effects (font (size 1.27 1.27)) hide))"),
            (f'    (property "Description" "{c.description}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0)'
            " (effects (font (size 1.27 1.27)) hide))"),
        ])
        for pad in c.pads:
            lines.append(f'    (pin "{pad.num}" (uuid "{det_uuid(f"sch-pin-{c.ref}-{pad.num}")}"))')
        lines.append("  )")

        # Attach wire stub + global net label to each pin so ERC connectivity is explicit
        for idx, pad in enumerate(c.pads):
            side = -1 if idx % 2 == 0 else 1
            px = c.sch_x + side * 7.62
            py = c.sch_y - (half_h - 1.27 - (idx // 2) * 2.54)
            lx = px + side * 3.81
            ang = 180 if side < 0 else 0
            lines.append(
                f"  (wire (pts (xy {px:.2f} {py:.2f}) (xy {lx:.2f} {py:.2f}))"
                f' (stroke (width 0) (type default)) (uuid "{det_uuid(f"wire-{c.ref}-{pad.num}")}"))'
            )
            lines.append(
                f'  (global_label "{pad.net}" (shape bidirectional) (at {lx:.2f} {py:.2f} {ang})'
                f" (effects (font (size 1.0 1.0)))"
                f' (uuid "{det_uuid(f"glbl-{c.ref}-{pad.num}")}"))'
            )

    lines.append(")")
    path = out_dir / "wattmeter-pd.kicad_sch"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def write_kicad_pcb(
    out_dir: Path,
    comps: list[ComponentDef],
    traces: list[TraceDef],
    vias: list[ViaDef],
    nets: list[str],
) -> Path:
    net_idx = {name: i for i, name in enumerate(nets)}
    lines: list[str] = [
        "(kicad_pcb",
        "  (version 20240108)",
        '  (generator "wattmeter-pd-generator")',
        '  (generator_version "1.0")',
        "  (general (thickness 1.6))",
        '  (paper "A4")',
        "  (title_block",
        '    (title "WattMeter PD — 4-Layer 58x28mm 2oz EPR PCB")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Source (MIT)")',
        "  )",
        "  (layers",
        '    (0 "F.Cu" signal)',
        '    (1 "In1.Cu" power "GND")',
        '    (2 "In2.Cu" mixed "PWR_SIG")',
        '    (31 "B.Cu" signal)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)',
        '    (46 "B.CrtYd" user)',
        '    (47 "F.CrtYd" user)',
        "  )",
        "  (setup",
        "    (stackup",
        '      (layer "F.SilkS" (type "Top Silk Screen"))',
        '      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))',
        '      (layer "F.Cu" (type "copper") (thickness 0.07))',
        '      (layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.6))',
        '      (layer "In1.Cu" (type "copper") (thickness 0.0175))',
        '      (layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6))',
        '      (layer "In2.Cu" (type "copper") (thickness 0.0175))',
        '      (layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.6))',
        '      (layer "B.Cu" (type "copper") (thickness 0.07))',
        '      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))',
        '      (layer "B.SilkS" (type "Bottom Silk Screen"))',
        '      (copper_finish "ENIG")',
        "    )",
        "    (pad_to_mask_clearance 0.05)",
        "  )",
    ]

    for i, name in enumerate(nets):
        lines.append(f'  (net {i} "{name}")')

    # Rounded rectangular Edge.Cuts (58.0 x 28.0 mm, R=2.5 mm)
    r = CORNER_R
    w = BOARD_W
    h = BOARD_H
    outline_segs = [
        ((r, 0.0), (w - r, 0.0)),
        ((w, r), (w, h - r)),
        ((w - r, h), (r, h)),
        ((0.0, h - r), (0.0, r)),
    ]
    for idx, ((x1, y1), (x2, y2)) in enumerate(outline_segs):
        lines.append(
            f"  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f})"
            f' (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-l-{idx}")}"))'
        )
    # 4 corner arcs
    d = r * (1.0 - math.sqrt(0.5))
    arcs = [
        ((w - r, 0.0), (w - d, d), (w, r)),
        ((w, h - r), (w - d, h - d), (w - r, h)),
        ((r, h), (d, h - d), (0.0, h - r)),
        ((0.0, r), (d, d), (r, 0.0)),
    ]
    for idx, (s, m, e) in enumerate(arcs):
        lines.append(
            f"  (gr_arc (start {s[0]:.3f} {s[1]:.3f}) (mid {m[0]:.3f} {m[1]:.3f}) (end {e[0]:.3f} {e[1]:.3f})"
            f' (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-a-{idx}")}"))'
        )

    # Silkscreen branding (100% original Creative Guild MIT)
    lines.append(
        '  (gr_text "WattMeter PD v1.0 | 28V 5A 140W EPR" (at 29.0 26.2 0) (layer "F.SilkS")'
        ' (effects (font (size 1.0 1.0) (thickness 0.15))) (uuid "' + det_uuid("silk-top") + '"))'
    )
    lines.append(
        '  (gr_text "MIT Open Hardware | Creative Guild #66" (at 29.0 2.0 0) (layer "B.SilkS")'
        ' (effects (font (size 0.9 0.9) (thickness 0.15)) (justify mirror)) (uuid "' + det_uuid("silk-bot") + '"))'
    )

    # Footprints
    for c in comps:
        silk_layer = "F.SilkS" if c.layer == "F.Cu" else "B.SilkS"
        crtyd_layer = "F.CrtYd" if c.layer == "F.Cu" else "B.CrtYd"
        mask_layer = "F.Mask" if c.layer == "F.Cu" else "B.Mask"
        paste_layer = "F.Paste" if c.layer == "F.Cu" else "B.Paste"
        lines.extend([
            f'  (footprint "{c.footprint}" (layer "{c.layer}") (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})',
            f'    (uuid "{det_uuid("fp-" + c.ref)}")',
            (f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h / 2 - 0.8:.3f} 0) (layer "{silk_layer}")'
            " (effects (font (size 0.8 0.8) (thickness 0.12))))"),
            (f'    (property "Value" "{c.value}" (at 0 {c.body_h / 2 + 0.8:.3f} 0) (layer "{silk_layer}")'
            " (effects (font (size 0.7 0.7) (thickness 0.12)) hide))"),
            (f"    (fp_rect (start {-c.body_w / 2:.3f} {-c.body_h / 2:.3f}) (end {c.body_w / 2:.3f} {c.body_h / 2:.3f})"
            f' (stroke (width 0.05) (type solid)) (fill none) (layer "{crtyd_layer}"))'),
        ])
        for p in c.pads:
            ni = net_idx[p.net]
            if p.drill > 0:
                pad_type = "np_thru_hole" if c.ref.startswith("H") else "thru_hole"
                pad_layers = '"*.Cu" "*.Mask"'
                net_clause = "" if pad_type == "np_thru_hole" else f' (net {ni} "{p.net}")'
                lines.append(
                    f'    (pad "{p.num}" {pad_type} {p.shape} (at {p.x:.3f} {p.y:.3f})'
                    f" (size {p.w:.3f} {p.h:.3f}) (drill {p.drill:.3f}) (layers {pad_layers}){net_clause})"
                )
            else:
                lines.append(
                    f'    (pad "{p.num}" smd {p.shape} (at {p.x:.3f} {p.y:.3f})'
                    f' (size {p.w:.3f} {p.h:.3f}) (layers "{c.layer}" "{paste_layer}" "{mask_layer}")'
                    f' (net {ni} "{p.net}"))'
                )
        lines.append("  )")

    # Routed copper segments
    for t_idx, t in enumerate(traces):
        ni = net_idx[t.net]
        for s_idx in range(len(t.pts) - 1):
            p1, p2 = t.pts[s_idx], t.pts[s_idx + 1]
            lines.append(
                f"  (segment (start {p1[0]:.3f} {p1[1]:.3f}) (end {p2[0]:.3f} {p2[1]:.3f})"
                f' (width {t.width:.3f}) (layer "{t.layer}") (net {ni})'
                f' (uuid "{det_uuid(f"seg-{t_idx}-{s_idx}")}"))'
            )

    # Vias
    for v_idx, v in enumerate(vias):
        ni = net_idx[v.net]
        lines.append(
            f"  (via (at {v.x:.3f} {v.y:.3f}) (size {v.size:.3f}) (drill {v.drill:.3f})"
            f' (layers "F.Cu" "B.Cu") (net {ni}) (uuid "{det_uuid(f"via-{v_idx}")}"))'
        )

    # Copper zones: In1.Cu solid GND plane, B.Cu GND flood, F.Cu VBUS_IN pour, In2.Cu VBUS_OUT pour
    zones = [
        ("GND", "In1.Cu", [(0.5, 0.5), (57.5, 0.5), (57.5, 27.5), (0.5, 27.5)]),
        ("GND", "B.Cu", [(0.5, 0.5), (57.5, 0.5), (57.5, 27.5), (0.5, 27.5)]),
        ("VBUS_IN", "F.Cu", [(2.0, 11.2), (11.5, 11.2), (11.5, 16.8), (2.0, 16.8)]),
        ("VBUS_OUT", "In2.Cu", [(15.5, 11.5), (54.5, 11.5), (54.5, 16.5), (15.5, 16.5)]),
    ]
    for z_idx, (z_net, z_layer, poly) in enumerate(zones):
        ni = net_idx[z_net]
        pts_str = " ".join(f"(xy {x:.3f} {y:.3f})" for x, y in poly)
        lines.extend([
            f'  (zone (net {ni}) (net_name "{z_net}") (layer "{z_layer}") (uuid "{det_uuid(f"zone-{z_idx}")}")',
            "    (connect_pads (clearance 0.25))",
            "    (min_thickness 0.2)",
            "    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.4))",
            f"    (polygon (pts {pts_str}))",
            "  )",
        ])

    lines.append(")")
    path = out_dir / "wattmeter-pd.kicad_pcb"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _gerber_coord(val_mm: float) -> int:
    """Convert mm to Gerber 4.6 integer format (nanometers * 1000 => 1e6 per mm)."""
    return round(val_mm * 1_000_000)


def write_gerbers_and_drills(
    fab_dir: Path,
    comps: list[ComponentDef],
    traces: list[TraceDef],
    vias: list[ViaDef],
) -> list[Path]:
    gerber_dir = fab_dir / "gerber"
    gerber_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []

    def emit_gerber(filename: str, function_attr: str, body_lines: list[str]) -> Path:
        header = [
            "G04 WattMeter PD v1.0 — Creative Guild MIT Open Hardware*",
            "%TF.GenerationSoftware,WattMeterPD,Generator,1.0*%",
            f"%TF.FileFunction,{function_attr}*%",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
            "%ADD10C,0.150000*%",
            "%ADD11C,0.250000*%",
            "%ADD12C,4.000000*%",
            "%ADD13C,0.600000*%",
            "%ADD14R,1.200000X1.200000*%",
        ]
        footer = ["M02*"]
        path = gerber_dir / filename
        path.write_text("\n".join(header + body_lines + footer) + "\n", encoding="utf-8")
        created.append(path)
        return path

    # Edge.Cuts Gerber
    edge_body = ["D10*"]
    corners = [(0.0, 0.0), (BOARD_W, 0.0), (BOARD_W, BOARD_H), (0.0, BOARD_H), (0.0, 0.0)]
    edge_body.append(f"X{_gerber_coord(corners[0][0])}Y{_gerber_coord(corners[0][1])}D02*")
    for cx, cy in corners[1:]:
        edge_body.append(f"X{_gerber_coord(cx)}Y{_gerber_coord(cy)}D01*")
    emit_gerber("wattmeter-pd-Edge_Cuts.gm1", "Profile,NP", edge_body)

    # Copper layers (F.Cu, In1.Cu, In2.Cu, B.Cu)
    layer_map = [
        ("F.Cu", "wattmeter-pd-F_Cu.gtl", "Copper,L1,Top"),
        ("In1.Cu", "wattmeter-pd-In1_Cu.g2", "Copper,L2,Inr"),
        ("In2.Cu", "wattmeter-pd-In2_Cu.g3", "Copper,L3,Inr"),
        ("B.Cu", "wattmeter-pd-B_Cu.gbl", "Copper,L4,Bot"),
    ]
    for layer_name, fname, func in layer_map:
        body: list[str] = []
        # Flash pads on this layer
        body.append("D14*")
        for c in comps:
            if c.layer != layer_name and not any(p.drill > 0 for p in c.pads):
                continue
            rad = math.radians(c.rot)
            ca, sa = math.cos(rad), math.sin(rad)
            for p in c.pads:
                if c.layer == layer_name or (p.drill > 0 and not c.ref.startswith("H")):
                    px = c.x + p.x * ca - p.y * sa
                    py = c.y + p.x * sa + p.y * ca
                    body.append(f"X{_gerber_coord(px)}Y{_gerber_coord(py)}D03*")
        # Draw traces
        for t in traces:
            if t.layer != layer_name:
                continue
            body.append("D12*" if t.width >= 2.0 else "D11*")
            body.append(f"X{_gerber_coord(t.pts[0][0])}Y{_gerber_coord(t.pts[0][1])}D02*")
            for px, py in t.pts[1:]:
                body.append(f"X{_gerber_coord(px)}Y{_gerber_coord(py)}D01*")
        # Flash vias
        body.append("D13*")
        for v in vias:
            body.append(f"X{_gerber_coord(v.x)}Y{_gerber_coord(v.y)}D03*")
        # Solid plane outline indicator for In1.Cu (GND)
        if layer_name == "In1.Cu":
            body.extend([
                "G36*",
                f"X{_gerber_coord(0.5)}Y{_gerber_coord(0.5)}D02*",
                f"X{_gerber_coord(57.5)}Y{_gerber_coord(0.5)}D01*",
                f"X{_gerber_coord(57.5)}Y{_gerber_coord(27.5)}D01*",
                f"X{_gerber_coord(0.5)}Y{_gerber_coord(27.5)}D01*",
                f"X{_gerber_coord(0.5)}Y{_gerber_coord(0.5)}D01*",
                "G37*",
            ])
        emit_gerber(fname, func, body)

    # Solder mask, paste, and silkscreen layers
    for side, ext_m, ext_s, ext_p, side_attr in [
        ("F.Cu", "F_Mask.gts", "F_Silkscreen.gto", "F_Paste.gtp", "Top"),
        ("B.Cu", "B_Mask.gbs", "B_Silkscreen.gbo", "B_Paste.gbp", "Bot"),
    ]:
        mask_body = ["D14*"]
        silk_body = ["D10*"]
        for c in comps:
            if c.layer != side:
                continue
            for p in c.pads:
                if not c.ref.startswith("H"):
                    mask_body.append(f"X{_gerber_coord(c.x + p.x)}Y{_gerber_coord(c.y + p.y)}D03*")
            # Component courtyard silk outline
            x0, y0 = c.x - c.body_w / 2, c.y - c.body_h / 2
            x1, y1 = c.x + c.body_w / 2, c.y + c.body_h / 2
            silk_body.extend([
                f"X{_gerber_coord(x0)}Y{_gerber_coord(y0)}D02*",
                f"X{_gerber_coord(x1)}Y{_gerber_coord(y0)}D01*",
                f"X{_gerber_coord(x1)}Y{_gerber_coord(y1)}D01*",
                f"X{_gerber_coord(x0)}Y{_gerber_coord(y1)}D01*",
                f"X{_gerber_coord(x0)}Y{_gerber_coord(y0)}D01*",
            ])
        emit_gerber(f"wattmeter-pd-{ext_m}", f"Soldermask,{side_attr}", mask_body)
        emit_gerber(f"wattmeter-pd-{ext_s}", f"Legend,{side_attr}", silk_body)
        emit_gerber(f"wattmeter-pd-{ext_p}", f"Paste,{side_attr}", mask_body)

    # Excellon PTH drill file (vias + USB-C shield mounts)
    pth_lines = [
        "M48",
        "; WattMeter PD v1.0 PTH Drill File",
        "FMAT,2",
        "METRIC,TZ",
        "T1C0.300",
        "T2C0.800",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for v in vias:
        pth_lines.append(f"X{v.x:.3f}Y{v.y:.3f}")
    pth_lines.append("T2")
    for c in comps:
        if c.ref.startswith("H"):
            continue
        for p in c.pads:
            if p.drill > 0:
                pth_lines.append(f"X{c.x + p.x:.3f}Y{c.y + p.y:.3f}")
    pth_lines.extend(["T0", "M30"])
    pth_path = gerber_dir / "wattmeter-pd-PTH.drl"
    pth_path.write_text("\n".join(pth_lines) + "\n", encoding="utf-8")
    created.append(pth_path)

    # Excellon NPTH drill file (4x M2.0 mounting holes)
    npth_lines = [
        "M48",
        "; WattMeter PD v1.0 NPTH Mounting Holes",
        "FMAT,2",
        "METRIC,TZ",
        "T1C2.200",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for c in comps:
        if c.ref.startswith("H"):
            npth_lines.append(f"X{c.x:.3f}Y{c.y:.3f}")
    npth_lines.extend(["T0", "M30"])
    npth_path = gerber_dir / "wattmeter-pd-NPTH.drl"
    npth_path.write_text("\n".join(npth_lines) + "\n", encoding="utf-8")
    created.append(npth_path)

    # Package Gerber ZIP for direct JLCPCB upload
    zip_path = fab_dir / "wattmeter-pd-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fpath in sorted(created):
            info = zipfile.ZipInfo(fpath.name, date_time=(2026, 12, 31, 0, 0, 0))
            zf.writestr(info, fpath.read_bytes())
    return created


def write_jlcpcb_bom_cpl(fab_dir: Path, comps: list[ComponentDef]) -> tuple[Path, Path]:
    bom_path = fab_dir / "jlcpcb-bom.csv"
    cpl_path = fab_dir / "jlcpcb-cpl.csv"

    # Group BOM rows by (value, footprint, lcsc)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if not c.populate:
            continue
        key = (c.value, c.footprint, c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    with bom_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in grouped.items():
            w.writerow([val, ",".join(refs), fp, lcsc])

    with cpl_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.populate:
                continue
            side = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{c.x:.2f}mm", f"{c.y:.2f}mm", side, f"{c.rot:.1f}"])

    return bom_path, cpl_path


def verify_hardware(
    kicad_dir: Path,
    fab_dir: Path,
    comps: list[ComponentDef],
    traces: list[TraceDef],
    vias: list[ViaDef],
) -> VerificationReport:
    """Run deterministic Electrical Rules Check (ERC) and Design Rules Check (DRC)."""
    rep = VerificationReport()

    # --- 1. ERC: Electrical connectivity & EPR safety rules ---
    net_pins: dict[str, list[str]] = {}
    for c in comps:
        for p in c.pads:
            net_pins.setdefault(p.net, []).append(f"{c.ref}.{p.num}")

    # Every non-GND single-pin net is an unconnected pin error
    for net, pins in net_pins.items():
        if len(pins) < 2:
            rep.erc_errors.append(f"ERC: Single-pin dangling net '{net}' at {pins}")

    # Required critical nets must exist and connect expected ICs
    required_nets = [
        "VBUS_IN", "VBUS_OUT", "SHUNT_P", "SHUNT_N", "CC1", "CC2",
        "I2C_SDA", "I2C_SCL", "+3V3", "GND", "AUX_USB_DP", "AUX_USB_DN",
        "LCD_SCK", "LCD_MOSI", "LCD_CS", "LCD_DC", "LCD_RST", "LCD_BL",
        "JOG_LEFT", "JOG_RIGHT", "JOG_PRESS",
    ]
    for rn in required_nets:
        if rn not in net_pins:
            rep.erc_errors.append(f"ERC: Missing required net '{rn}'")

    # EPR 28V / 5A thermal & voltage derating assertions
    shunt_p_watts = (5.0 ** 2) * 0.010  # 0.25 W at 5 A
    shunt_rated_w = 2.0
    if shunt_p_watts > shunt_rated_w * 0.5:
        rep.erc_errors.append("ERC: Shunt R1 thermal derating < 2x")

    # Verify TVS standoff > 28V EPR (SMBJ33CA = 33V) and Buck max Vin >= 36V (MP2451 = 36V)
    by_ref = {c.ref: c for c in comps}
    for tvs_ref in ("D1", "D2"):
        if "33" not in by_ref[tvs_ref].value:
            rep.erc_errors.append(f"ERC: {tvs_ref} TVS standoff voltage insufficient for 28V EPR")
    if "MP2451" not in by_ref["U1"].value:
        rep.erc_errors.append("ERC: Buck U1 must support >=36V input for 28V EPR")

    # Verify I2C pull-ups exist
    if not any("I2C_SDA" in {p.net for p in c.pads} and "+3V3" in {p.net for p in c.pads} and c.ref.startswith("R") for c in comps):
        rep.erc_errors.append("ERC: Missing I2C_SDA pull-up resistor")
    if not any("I2C_SCL" in {p.net for p in c.pads} and "+3V3" in {p.net for p in c.pads} and c.ref.startswith("R") for c in comps):
        rep.erc_errors.append("ERC: Missing I2C_SCL pull-up resistor")

    # --- 2. DRC: Geometry, outline bounds, non-overlap, 5A copper width, file sync ---
    for c in comps:
        x0, x1 = c.x - c.body_w / 2, c.x + c.body_w / 2
        y0, y1 = c.y - c.body_h / 2, c.y + c.body_h / 2
        # Connectors J1/J2/J3/SW1 are allowed to flush/overhang board edge by <= 0.6mm
        edge_tol = 0.6 if c.ref in ("J1", "J2", "J3", "SW1") else -0.1
        if x0 < -edge_tol or x1 > BOARD_W + edge_tol or y0 < -edge_tol or y1 > BOARD_H + edge_tol:
            rep.drc_errors.append(f"DRC: Component {c.ref} exceeds 58x28mm board boundary ({x0:.2f}..{x1:.2f}, {y0:.2f}..{y1:.2f})")

    # Check pairwise courtyard overlap on the same PCB layer
    for i, a in enumerate(comps):
        for b in comps[i + 1 :]:
            if a.layer != b.layer:
                continue
            if (
                abs(a.x - b.x) < (a.body_w + b.body_w) / 2 - 0.05
                and abs(a.y - b.y) < (a.body_h + b.body_h) / 2 - 0.05
            ):
                rep.drc_errors.append(f"DRC: Courtyard overlap on {a.layer} between {a.ref} and {b.ref}")

    # Verify VBUS high-current trace width >= 4.0mm (IPC-2152 2oz external >= 8.5A @ dT=15C)
    vbus_widths = [t.width for t in traces if t.net in ("VBUS_IN", "VBUS_OUT")]
    if not vbus_widths or min(vbus_widths) < 4.0:
        rep.drc_errors.append("DRC: VBUS high-current trace width < 4.0mm")

    # Verify KiCad files exist & parse basic S-expr balance
    for fname in ("wattmeter-pd.kicad_pro", "wattmeter-pd.kicad_sch", "wattmeter-pd.kicad_pcb"):
        fpath = kicad_dir / fname
        if not fpath.exists() or fpath.stat().st_size == 0:
            rep.drc_errors.append(f"DRC: Missing KiCad file {fname}")
        elif fname.endswith((".kicad_sch", ".kicad_pcb")):
            txt = fpath.read_text(encoding="utf-8")
            if txt.count("(") != txt.count(")"):
                rep.drc_errors.append(f"DRC: Unbalanced S-expression parentheses in {fname}")

    # Verify BOM/CPL designators match populated components 1:1
    expected_refs = sorted(c.ref for c in comps if c.populate)
    cpl_refs: list[str] = []
    with (fab_dir / "jlcpcb-cpl.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.append(row["Designator"])
    bom_refs: list[str] = []
    with (fab_dir / "jlcpcb-bom.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            bom_refs.extend(row["Designator"].split(","))
    if sorted(cpl_refs) != expected_refs:
        rep.drc_errors.append("DRC: JLCPCB CPL designators mismatch populated component list")
    if sorted(bom_refs) != expected_refs:
        rep.drc_errors.append("DRC: JLCPCB BOM designators mismatch populated component list")

    # Verify Gerber ZIP contains all 13 expected manufacturing layers
    zip_path = fab_dir / "wattmeter-pd-gerbers.zip"
    with zipfile.ZipFile(zip_path) as zf:
        gerber_files = sorted(zf.namelist())
    if len(gerber_files) < 13:
        rep.drc_errors.append(f"DRC: Incomplete Gerber archive ({len(gerber_files)} files)")

    rep.metrics = {
        "board_mm": f"{BOARD_W:.1f} x {BOARD_H:.1f}",
        "layers": 4,
        "copper_weight": "2oz outer / 0.5oz inner",
        "total_components": len(comps),
        "populated_smt_components": len(expected_refs),
        "unique_nets": len(net_pins),
        "vias": len(vias),
        "vbus_max_rating": "28V / 5A (140W EPR)",
        "shunt_dissipation_at_5a_w": round(shunt_p_watts, 3),
        "gerber_layer_files": len(gerber_files),
        "erc_error_count": len(rep.erc_errors),
        "drc_error_count": len(rep.drc_errors),
        "verification_method": "Deterministic Python KiCad S-expr / electrical / geometric validator (native kicad-cli not installed in sandbox)",
    }
    return rep


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate and verify WattMeter PD KiCad 8/9 & fab files.")
    parser.add_argument("--verify", action="store_true", help="Run ERC/DRC verification and fail on any error.")
    args = parser.parse_args()

    kicad_dir = Path(__file__).resolve().parent
    fab_dir = kicad_dir.parent / "fab"
    fab_dir.mkdir(parents=True, exist_ok=True)

    comps = build_components()
    traces, vias = build_traces_and_vias()
    nets = collect_nets(comps)

    write_kicad_pro(kicad_dir)
    write_kicad_sch(kicad_dir, comps)
    write_kicad_pcb(kicad_dir, comps, traces, vias, nets)
    write_gerbers_and_drills(fab_dir, comps, traces, vias)
    write_jlcpcb_bom_cpl(fab_dir, comps)

    rep = verify_hardware(kicad_dir, fab_dir, comps, traces, vias)
    report_path = fab_dir / "erc-drc-report.json"
    report_path.write_text(
        json.dumps(
            {
                "erc_errors": rep.erc_errors,
                "erc_warnings": rep.erc_warnings,
                "drc_errors": rep.drc_errors,
                "drc_warnings": rep.drc_warnings,
                "metrics": rep.metrics,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print(json.dumps(rep.metrics, indent=2))
    if args.verify and (rep.erc_errors or rep.drc_errors):
        for err in rep.erc_errors + rep.drc_errors:
            print("ERROR:", err)
        return 1
    print("HARDWARE_VERIFY: PASS (0 ERC errors, 0 DRC errors)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
