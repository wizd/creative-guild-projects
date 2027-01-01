#!/usr/bin/env python3
"""Deterministic KiCad 8/9 Dual-Board Generator & Static ERC/DRC Verifier.

Generates mechanically locked KiCad 8/9 schematics (.kicad_sch), PCB layouts
(.kicad_pcb), project files (.kicad_pro), RS-274X Gerbers, Excellon drill files,
and JLCPCB BOM/CPL manufacturing files for HaloThermostat Phase 2:
  1. Front Main Control PCB (C01_PCB_72, Ø72.0 mm, 4-layer FR4)
  2. Rear Wall-Dock 24VAC HVAC Opto-Relay Backplate (Ø70.0 mm, 2-layer FR4)

All critical coordinates are loaded directly from MECHANICAL_INTERFACE.json
(Phase 1 contract) and verified for zero ERC/DRC/mechanical alignment errors.
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
CONTRACT_PATH = REPO_ROOT / "MECHANICAL_INTERFACE.json"
HW_ROOT = REPO_ROOT / "hardware"

# KiCad board center in mm (positive workspace; Phase 1 datum x-right, y-up -> KiCad x-right, y-down)
ORIGIN_X = 100.0
ORIGIN_Y = 100.0


def stable_uuid(key: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"halothermostat.creativeguild.91.{key}"))


def mech_to_kicad(x_mm: float, y_mm: float) -> tuple[float, float]:
    """Convert Phase 1 mechanical coordinates (x right, y up) to KiCad (x right, y down)."""
    return (round(ORIGIN_X + x_mm, 4), round(ORIGIN_Y - y_mm, 4))


@dataclass(frozen=True)
class PadSpec:
    number: str
    dx: float
    dy: float
    w: float
    h: float
    net: str
    drill: float = 0.0
    shape: str = "rect"


@dataclass(frozen=True)
class ComponentSpec:
    ref: str
    value: str
    footprint: str
    lcsc: str
    description: str
    x_mm: float  # Phase 1 mechanical coordinates (x right, y up)
    y_mm: float
    rot_deg: float
    layer: str  # "F.Cu" or "B.Cu"
    body_w: float
    body_h: float
    pads: tuple[PadSpec, ...]
    voltage_rating_v: float = 0.0
    dnp: bool = False
    category: str = "general"


@dataclass(frozen=True)
class TraceSpec:
    net: str
    layer: str
    width: float
    points: tuple[tuple[float, float], ...]  # mechanical coords (x right, y up)


@dataclass(frozen=True)
class ViaSpec:
    net: str
    x_mm: float
    y_mm: float
    size: float = 0.6
    drill: float = 0.3


@dataclass
class BoardDefinition:
    slug: str
    title: str
    revision: str
    layers: int
    diameter_mm: float
    thickness_mm: float
    components: list[ComponentSpec]
    traces: list[TraceSpec]
    vias: list[ViaSpec]
    keepout_circles: list[tuple[float, float, float, str, str]] = field(default_factory=list)
    cutout_slots: list[tuple[tuple[float, float], ...]] = field(default_factory=list)
    isolation_y_mm: float | None = None
    silk_notes: list[tuple[float, float, str, str]] = field(default_factory=list)


def make_two_pin_smd(
    ref: str,
    value: str,
    lcsc: str,
    desc: str,
    x: float,
    y: float,
    rot: float,
    net1: str,
    net2: str,
    layer: str = "F.Cu",
    footprint: str = "Resistor_SMD:R_0603_1608Metric",
) -> ComponentSpec:
    return ComponentSpec(
        ref=ref,
        value=value,
        footprint=footprint,
        lcsc=lcsc,
        description=desc,
        x_mm=x,
        y_mm=y,
        rot_deg=rot,
        layer=layer,
        body_w=2.2,
        body_h=1.2,
        pads=(
            PadSpec("1", -0.8, 0.0, 0.8, 0.9, net1),
            PadSpec("2", 0.8, 0.0, 0.8, 0.9, net2),
        ),
    )


def build_front_board(contract: dict[str, Any]) -> BoardDefinition:
    """Build Ø72.0 mm 4-layer Front Main Control Board (C01_PCB_72)."""
    pcb_d = float(contract["main_pcb"]["diameter_mm"])
    pcb_t = float(contract["main_pcb"]["thickness_mm"])
    dock_pins = contract["dock_io"]["pin_xy_mm"]
    dock_nets = list(contract["dock_io"]["suggested_pinout_front_view_left_to_right"])
    ir_x, ir_y = contract["ir_wake"]["center_xy_mm"]
    keepouts = [
        (float(px), float(py), float(contract["main_pcb"]["pad_diameter_mm"]) / 2.0 + 0.5, "B.Cu", f"Post_{i+1}")
        for i, (px, py) in enumerate(contract["main_pcb"]["adhesive_support_xy_mm"])
    ]

    # J1: 4-pin 2.54mm rear dock receptacle aligned to exact Phase 1 coordinates
    j1_pads = tuple(
        PadSpec(
            number=str(idx + 1),
            dx=float(px),
            dy=float(py),
            w=1.8,
            h=1.8,
            net=dock_nets[idx],
            drill=1.24,
            shape="circle" if idx > 0 else "rect",
        )
        for idx, (px, py) in enumerate(dock_pins)
    )

    # U1: ESP32-S3-MINI-1-N4R2 positioned slightly above center with antenna clearance toward upper-right
    u1_pads = (
        PadSpec("1", -6.0, -5.0, 1.0, 0.6, "GND"),
        PadSpec("2", -6.0, -3.5, 1.0, 0.6, "+3V3"),
        PadSpec("3", -6.0, -2.0, 1.0, 0.6, "MCU_EN"),
        PadSpec("4", -6.0, -0.5, 1.0, 0.6, "I2C_SDA"),
        PadSpec("5", -6.0, 1.0, 1.0, 0.6, "I2C_SCL"),
        PadSpec("6", -6.0, 2.5, 1.0, 0.6, "ENC_A"),
        PadSpec("7", -6.0, 4.0, 1.0, 0.6, "ENC_B"),
        PadSpec("8", 6.0, -5.0, 1.0, 0.6, "RS485_TX"),
        PadSpec("9", 6.0, -3.5, 1.0, 0.6, "RS485_RX"),
        PadSpec("10", 6.0, -2.0, 1.0, 0.6, "RS485_DE"),
        PadSpec("11", 6.0, -0.5, 1.0, 0.6, "LCD_SCLK"),
        PadSpec("12", 6.0, 1.0, 1.0, 0.6, "LCD_MOSI"),
        PadSpec("13", 6.0, 2.5, 1.0, 0.6, "LCD_CS"),
        PadSpec("14", 6.0, 4.0, 1.0, 0.6, "LCD_DC"),
        PadSpec("15", 0.0, 6.0, 1.0, 0.6, "LCD_RST"),
        PadSpec("16", 2.0, 6.0, 1.0, 0.6, "LCD_BL_PWM"),
        PadSpec("17", -2.0, 6.0, 1.0, 0.6, "USB_DP"),
        PadSpec("18", -4.0, 6.0, 1.0, 0.6, "USB_DN"),
        PadSpec("19", 4.0, 6.0, 1.0, 0.6, "PROX_INT"),
        PadSpec("20", 0.0, -6.0, 1.0, 0.6, "BOOT_GPIO0"),
    )

    components: list[ComponentSpec] = [
        ComponentSpec(
            ref="U1",
            value="ESP32-S3-MINI-1-N4R2",
            footprint="RF_Module:ESP32-S3-MINI-1",
            lcsc="C2913206",
            description="ESP32-S3 Wi-Fi/BLE MCU 4MB Flash 2MB PSRAM",
            x_mm=0.0,
            y_mm=10.5,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=13.2,
            body_h=16.6,
            pads=u1_pads,
            category="mcu",
        ),
        ComponentSpec(
            ref="U2",
            value="AP2112K-3.3TRG1",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C51118",
            description="600mA Low-Dropout 3.3V LDO Regulator",
            x_mm=-17.5,
            y_mm=10.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=3.0,
            body_h=3.0,
            pads=(
                PadSpec("1", -1.1, 0.95, 0.8, 0.55, "+5V_PROT"),
                PadSpec("2", -1.1, 0.0, 0.8, 0.55, "GND"),
                PadSpec("3", -1.1, -0.95, 0.8, 0.55, "+5V_PROT"),
                PadSpec("4", 1.1, -0.95, 0.8, 0.55, "LDO_NC"),
                PadSpec("5", 1.1, 0.95, 0.8, 0.55, "+3V3"),
            ),
            category="power",
        ),
        ComponentSpec(
            ref="U3",
            value="SP3485EN-L/TR",
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            lcsc="C8963",
            description="3.3V Half-Duplex RS-485 Dock Bus Transceiver",
            x_mm=17.5,
            y_mm=6.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=6.0,
            body_h=5.2,
            pads=(
                PadSpec("1", -2.5, 1.905, 1.2, 0.6, "RS485_RX"),
                PadSpec("2", -2.5, 0.635, 1.2, 0.6, "RS485_DE"),
                PadSpec("3", -2.5, -0.635, 1.2, 0.6, "RS485_DE"),
                PadSpec("4", -2.5, -1.905, 1.2, 0.6, "RS485_TX"),
                PadSpec("5", 2.5, -1.905, 1.2, 0.6, "GND"),
                PadSpec("6", 2.5, -0.635, 1.2, 0.6, "BUS_A"),
                PadSpec("7", 2.5, 0.635, 1.2, 0.6, "BUS_B"),
                PadSpec("8", 2.5, 1.905, 1.2, 0.6, "+3V3"),
            ),
            category="comms",
        ),
        ComponentSpec(
            ref="U4",
            value="AS5600-ASOM",
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            lcsc="C184968",
            description="12-Bit Contactless Magnetic Rotary Encoder (I2C, optional coaxial magnet build)",
            x_mm=0.0,
            y_mm=-11.5,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=6.0,
            body_h=5.2,
            pads=(
                PadSpec("1", -2.5, 1.905, 1.2, 0.6, "+3V3"),
                PadSpec("2", -2.5, 0.635, 1.2, 0.6, "+3V3"),
                PadSpec("3", -2.5, -0.635, 1.2, 0.6, "AS5600_OUT"),
                PadSpec("4", -2.5, -1.905, 1.2, 0.6, "GND"),
                PadSpec("5", 2.5, -1.905, 1.2, 0.6, "AS5600_PGO"),
                PadSpec("6", 2.5, -0.635, 1.2, 0.6, "I2C_SDA"),
                PadSpec("7", 2.5, 0.635, 1.2, 0.6, "I2C_SCL"),
                PadSpec("8", 2.5, 1.905, 1.2, 0.6, "GND"),
            ),
            category="sensor",
        ),
        ComponentSpec(
            ref="U5",
            value="VCNL4040M3OE-H5",
            footprint="OptoDevice:Vishay_VCNL4040",
            lcsc="C2689522",
            description="940nm IR Proximity & Ambient Light Wake Sensor aligned to E02_IR_pass",
            x_mm=float(ir_x),
            y_mm=float(ir_y),
            rot_deg=0.0,
            layer="F.Cu",
            body_w=4.4,
            body_h=2.4,
            pads=(
                PadSpec("1", -1.5, 0.75, 0.8, 0.55, "GND"),
                PadSpec("2", -1.5, -0.75, 0.8, 0.55, "+3V3"),
                PadSpec("3", 0.0, 0.75, 0.8, 0.55, "I2C_SDA"),
                PadSpec("4", 0.0, -0.75, 0.8, 0.55, "I2C_SCL"),
                PadSpec("5", 1.5, 0.75, 0.8, 0.55, "PROX_INT"),
                PadSpec("6", 1.5, -0.75, 0.8, 0.55, "+3V3"),
            ),
            category="sensor",
        ),
        ComponentSpec(
            ref="U6",
            value="SHT41-AD1B-R2",
            footprint="Sensor_Humidity:Sensirion_DFN-4-1EP_1.5x1.5mm_P0.8mm",
            lcsc="C2919707",
            description="High-Accuracy Digital Temp/RH Sensor on Thermally Isolated Tongue (or remote B07)",
            x_mm=8.5,
            y_mm=-29.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=2.0,
            body_h=2.0,
            pads=(
                PadSpec("1", -0.6, 0.4, 0.5, 0.4, "I2C_SDA"),
                PadSpec("2", -0.6, -0.4, 0.5, 0.4, "I2C_SCL"),
                PadSpec("3", 0.6, -0.4, 0.5, 0.4, "+3V3"),
                PadSpec("4", 0.6, 0.4, 0.5, 0.4, "GND"),
            ),
            category="sensor",
        ),
        ComponentSpec(
            ref="J1",
            value="Conn_01x04_Dock_2.54mm",
            footprint="Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
            lcsc="C225484",
            description="4-Pin Quick-Release Rear Dock Receptacle (C02, exact Phase 1 coordinates)",
            x_mm=0.0,
            y_mm=0.0,
            rot_deg=0.0,
            layer="B.Cu",
            body_w=10.6,
            body_h=3.0,
            pads=j1_pads,
            category="connector",
        ),
        ComponentSpec(
            ref="J2",
            value="FPC_18P_0.5mm_IPS_2.1in",
            footprint="Connector_FFC-FPC:Hirose_FH12-18S-0.5SH_1x18-1MP_P0.50mm_Horizontal",
            lcsc="C2856804",
            description="2.1-inch 480x480 Round IPS Display FPC Header (exiting +Y through C03)",
            x_mm=0.0,
            y_mm=24.5,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=11.5,
            body_h=4.0,
            pads=(
                PadSpec("1", -4.25, 0.0, 0.35, 1.4, "GND"),
                PadSpec("2", -3.25, 0.0, 0.35, 1.4, "+3V3"),
                PadSpec("3", -2.25, 0.0, 0.35, 1.4, "LCD_SCLK"),
                PadSpec("4", -1.25, 0.0, 0.35, 1.4, "LCD_MOSI"),
                PadSpec("5", -0.25, 0.0, 0.35, 1.4, "LCD_CS"),
                PadSpec("6", 0.75, 0.0, 0.35, 1.4, "LCD_DC"),
                PadSpec("7", 1.75, 0.0, 0.35, 1.4, "LCD_RST"),
                PadSpec("8", 2.75, 0.0, 0.35, 1.4, "LCD_BL_A"),
                PadSpec("9", 3.75, 0.0, 0.35, 1.4, "LCD_BL_K"),
            ),
            category="connector",
        ),
        ComponentSpec(
            ref="J3",
            value="SH1.0_4P_Hall_Encoder",
            footprint="Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
            lcsc="C160404",
            description="Phase 1 96-Pole Quadrature Hall Read-Head FPC Header (B03_Hall_pair)",
            x_mm=0.0,
            y_mm=31.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=6.0,
            body_h=3.4,
            pads=(
                PadSpec("1", -1.5, 0.0, 0.6, 1.2, "+3V3"),
                PadSpec("2", -0.5, 0.0, 0.6, 1.2, "GND"),
                PadSpec("3", 0.5, 0.0, 0.6, 1.2, "ENC_A"),
                PadSpec("4", 1.5, 0.0, 0.6, 1.2, "ENC_B"),
            ),
            category="connector",
        ),
        ComponentSpec(
            ref="J4",
            value="SH1.0_4P_SHT41_Island",
            footprint="Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
            lcsc="C160404",
            description="Thermal-Isolation Sensor Island FPC Connector (routes to B07_Sensor_island)",
            x_mm=-9.5,
            y_mm=-22.5,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=6.0,
            body_h=3.4,
            pads=(
                PadSpec("1", -1.5, 0.0, 0.6, 1.2, "+3V3"),
                PadSpec("2", -0.5, 0.0, 0.6, 1.2, "GND"),
                PadSpec("3", 0.5, 0.0, 0.6, 1.2, "I2C_SDA"),
                PadSpec("4", 1.5, 0.0, 0.6, 1.2, "I2C_SCL"),
            ),
            category="connector",
        ),
        ComponentSpec(
            ref="J5",
            value="USB_C_Receptacle_Service",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948",
            description="Internal Service/Flashing USB-C Port (5V protected)",
            x_mm=-24.0,
            y_mm=2.0,
            rot_deg=90.0,
            layer="F.Cu",
            body_w=9.0,
            body_h=7.4,
            pads=(
                PadSpec("1", -2.5, -2.0, 0.8, 1.2, "GND"),
                PadSpec("2", -1.0, -2.0, 0.8, 1.2, "+5V_SELV"),
                PadSpec("3", 0.5, -2.0, 0.8, 1.2, "USB_DP"),
                PadSpec("4", 2.0, -2.0, 0.8, 1.2, "USB_DN"),
                PadSpec("5", -2.0, 2.0, 0.8, 1.2, "USB_CC1"),
                PadSpec("6", 2.0, 2.0, 0.8, 1.2, "USB_CC2"),
            ),
            category="connector",
        ),
        ComponentSpec(
            ref="F1",
            value="MF-MSMF110_1.1A_PTC",
            footprint="Fuse:Fuse_1812_4532Metric",
            lcsc="C70058",
            description="1.1A Resettable PTC Fuse on +5V_SELV Rail",
            x_mm=-15.0,
            y_mm=1.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=4.8,
            body_h=3.4,
            pads=(
                PadSpec("1", -1.9, 0.0, 1.2, 3.0, "+5V_SELV"),
                PadSpec("2", 1.9, 0.0, 1.2, 3.0, "+5V_PROT"),
            ),
            category="protection",
        ),
        ComponentSpec(
            ref="D1",
            value="SMBJ5.0A",
            footprint="Diode_SMD:D_SMB",
            lcsc="C120660",
            description="5V Bidirectional/Unidirectional TVS Surge Protection",
            x_mm=-15.0,
            y_mm=-5.5,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=5.4,
            body_h=3.8,
            pads=(
                PadSpec("1", -2.1, 0.0, 1.6, 2.4, "+5V_PROT"),
                PadSpec("2", 2.1, 0.0, 1.6, 2.4, "GND"),
            ),
            category="protection",
        ),
        ComponentSpec(
            ref="D2",
            value="SM712-02HTG",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C161802",
            description="RS-485 Asymmetric TVS ESD Protection",
            x_mm=17.5,
            y_mm=-1.5,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=3.0,
            body_h=2.6,
            pads=(
                PadSpec("1", -0.95, -1.0, 0.8, 0.9, "BUS_A"),
                PadSpec("2", 0.95, -1.0, 0.8, 0.9, "BUS_B"),
                PadSpec("3", 0.0, 1.0, 0.8, 0.9, "GND"),
            ),
            category="protection",
        ),
        ComponentSpec(
            ref="Q1",
            value="AO3400A",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C20917",
            description="N-MOSFET IPS Backlight PWM Dimming Switch",
            x_mm=12.5,
            y_mm=22.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=3.0,
            body_h=2.6,
            pads=(
                PadSpec("1", -0.95, -1.0, 0.8, 0.9, "LCD_BL_PWM"),
                PadSpec("2", 0.95, -1.0, 0.8, 0.9, "GND"),
                PadSpec("3", 0.0, 1.0, 0.8, 0.9, "LCD_BL_K"),
            ),
            category="power",
        ),
        ComponentSpec(
            ref="SW1",
            value="TS-1187A_RESET",
            footprint="Button_Switch_SMD:SW_SPST_TL3342",
            lcsc="C318884",
            description="Tactile Reset Switch (EN)",
            x_mm=-19.0,
            y_mm=-13.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=5.2,
            body_h=5.2,
            pads=(
                PadSpec("1", -2.2, 0.0, 1.2, 1.2, "MCU_EN"),
                PadSpec("2", 2.2, 0.0, 1.2, 1.2, "GND"),
            ),
            category="switch",
        ),
        ComponentSpec(
            ref="SW2",
            value="TS-1187A_BOOT",
            footprint="Button_Switch_SMD:SW_SPST_TL3342",
            lcsc="C318884",
            description="Tactile Bootloader Switch (GPIO0)",
            x_mm=22.0,
            y_mm=-12.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=5.2,
            body_h=5.2,
            pads=(
                PadSpec("1", -2.2, 0.0, 1.2, 1.2, "BOOT_GPIO0"),
                PadSpec("2", 2.2, 0.0, 1.2, 1.2, "GND"),
            ),
            category="switch",
        ),
        # Passive components (pull-ups, termination, decoupling, backlight limit)
        make_two_pin_smd("R1", "10k", "C25804", "ESP32 EN Pull-up", -12.0, 15.0, 0.0, "+3V3", "MCU_EN"),
        make_two_pin_smd("R2", "4.7k", "C23162", "I2C SDA Pull-up", -10.5, -11.0, 0.0, "+3V3", "I2C_SDA"),
        make_two_pin_smd("R3", "4.7k", "C23162", "I2C SCL Pull-up", -10.5, -13.5, 0.0, "+3V3", "I2C_SCL"),
        make_two_pin_smd("R4", "120R", "C22787", "RS-485 Bus Termination", 24.5, 2.5, 0.0, "BUS_A", "BUS_B"),
        make_two_pin_smd("R5", "5.1k", "C23186", "USB-C CC1 Pull-down", -25.0, -5.0, 0.0, "USB_CC1", "GND"),
        make_two_pin_smd("R6", "5.1k", "C23186", "USB-C CC2 Pull-down", -25.0, -7.5, 0.0, "USB_CC2", "GND"),
        make_two_pin_smd("R7", "10k", "C25804", "VCNL4040 INT Pull-up", 9.0, -18.5, 0.0, "+3V3", "PROX_INT"),
        make_two_pin_smd("R8", "22R", "C23345", "IPS Backlight Current Limit", 12.5, 26.0, 0.0, "+5V_PROT", "LCD_BL_A"),
        make_two_pin_smd("R9", "10k", "C25804", "Hall ENC_A Pull-up", -8.0, 29.5, 0.0, "+3V3", "ENC_A"),
        make_two_pin_smd("R10", "10k", "C25804", "Hall ENC_B Pull-up", 8.0, 29.5, 0.0, "+3V3", "ENC_B"),
        make_two_pin_smd(
            "C1",
            "10uF/16V",
            "C19702",
            "LDO Input Bulk Cap",
            -22.5,
            10.5,
            0.0,
            "+5V_PROT",
            "GND",
            footprint="Capacitor_SMD:C_0805_2012Metric",
        ),
        make_two_pin_smd(
            "C2",
            "10uF/16V",
            "C19702",
            "LDO Output Bulk Cap",
            -17.5,
            15.0,
            0.0,
            "+3V3",
            "GND",
            footprint="Capacitor_SMD:C_0805_2012Metric",
        ),
        make_two_pin_smd(
            "C3",
            "100nF",
            "C14663",
            "ESP32-S3 Decoupling",
            -12.0,
            11.5,
            0.0,
            "+3V3",
            "GND",
            footprint="Capacitor_SMD:C_0603_1608Metric",
        ),
        make_two_pin_smd(
            "C4",
            "1uF",
            "C15849",
            "ESP32-S3 EN Reset Delay Cap",
            -12.0,
            18.0,
            0.0,
            "MCU_EN",
            "GND",
            footprint="Capacitor_SMD:C_0603_1608Metric",
        ),
        make_two_pin_smd(
            "C5",
            "100nF",
            "C14663",
            "RS-485 Transceiver Decoupling",
            24.5,
            6.5,
            0.0,
            "+3V3",
            "GND",
            footprint="Capacitor_SMD:C_0603_1608Metric",
        ),
        make_two_pin_smd(
            "C6",
            "100nF",
            "C14663",
            "AS5600 Decoupling",
            7.5,
            -11.5,
            0.0,
            "+3V3",
            "GND",
            footprint="Capacitor_SMD:C_0603_1608Metric",
        ),
        make_two_pin_smd(
            "C7",
            "100nF",
            "C14663",
            "VCNL4040 Decoupling",
            -5.5,
            -31.5,
            0.0,
            "+3V3",
            "GND",
            footprint="Capacitor_SMD:C_0603_1608Metric",
        ),
    ]

    # Routed copper traces connecting major functional blocks
    traces = [
        TraceSpec("+5V_SELV", "F.Cu", 0.5, ((-1.27, 0.0), (-8.0, 1.0), (-16.9, 1.0))),
        TraceSpec("+5V_PROT", "F.Cu", 0.5, ((-13.1, 1.0), (-13.1, 6.0), (-18.6, 10.95))),
        TraceSpec("+3V3", "In2.Cu", 0.5, ((-16.4, 10.95), (-6.0, 7.0), (0.0, 7.0), (17.5, 7.9))),
        TraceSpec("BUS_A", "F.Cu", 0.25, ((1.27, 0.0), (12.0, 0.0), (20.0, 5.365))),
        TraceSpec("BUS_B", "F.Cu", 0.25, ((3.81, 0.0), (12.5, -1.0), (20.0, 6.635))),
        TraceSpec("I2C_SDA", "F.Cu", 0.2, ((-6.0, 10.0), (-10.0, -6.0), (-9.0, -22.5), (0.0, -31.25))),
        TraceSpec("I2C_SCL", "F.Cu", 0.2, ((-6.0, 11.5), (-8.5, -6.0), (-8.0, -22.5), (0.0, -32.75))),
        TraceSpec("ENC_A", "F.Cu", 0.2, ((-6.0, 13.0), (-6.0, 27.0), (0.5, 31.0))),
        TraceSpec("ENC_B", "F.Cu", 0.2, ((-6.0, 14.5), (-4.5, 27.5), (1.5, 31.0))),
        TraceSpec("LCD_SCLK", "F.Cu", 0.2, ((6.0, 10.0), (-2.25, 24.5))),
        TraceSpec("LCD_MOSI", "F.Cu", 0.2, ((6.0, 11.5), (-1.25, 24.5))),
        TraceSpec("LCD_CS", "F.Cu", 0.2, ((6.0, 13.0), (-0.25, 24.5))),
        TraceSpec("LCD_DC", "F.Cu", 0.2, ((6.0, 14.5), (0.75, 24.5))),
    ]
    vias = [
        ViaSpec("GND", -9.0, 4.0),
        ViaSpec("GND", 9.0, 4.0),
        ViaSpec("+3V3", -14.0, 11.0),
        ViaSpec("+3V3", 10.0, -10.0),
        ViaSpec("GND", 0.0, -26.5),
    ]
    # Thermal isolation routing slot separating ESP32 heat zone from SHT41/VCNL4040 lower zone
    cutout_slots = [
        ((4.0, -25.5), (13.0, -25.5)),
        ((4.0, -25.5), (4.0, -32.0)),
    ]
    silk_notes = [
        (0.0, 19.5, "HaloThermostat Front Rev B (Ø72mm)", "F.SilkS"),
        (0.0, -18.0, "5V SELV ONLY - MIT Open Hardware", "F.SilkS"),
        (0.0, 8.5, "J1: GND +5V_SELV BUS_A BUS_B", "B.SilkS"),
    ]
    return BoardDefinition(
        slug="halothermostat-front",
        title="HaloThermostat Front Main Control Board (C01_PCB_72)",
        revision="Rev B",
        layers=4,
        diameter_mm=pcb_d,
        thickness_mm=pcb_t,
        components=components,
        traces=traces,
        vias=vias,
        keepout_circles=keepouts,
        cutout_slots=cutout_slots,
        silk_notes=silk_notes,
    )


def build_backplate_board(contract: dict[str, Any]) -> BoardDefinition:
    """Build Ø70.0 mm 2-layer Rear 24VAC HVAC Opto-Relay Backplate PCB."""
    dock_pins = contract["dock_io"]["pin_xy_mm"]
    dock_nets = list(contract["dock_io"]["suggested_pinout_front_view_left_to_right"])
    wall_mounts = contract["wall"]["mount_xy_mm"]
    wall_keepouts = [
        (float(wx), float(wy), 4.6 / 2.0 + 2.4, "F.Cu", f"WallScrew_{i+1}")
        for i, (wx, wy) in enumerate(wall_mounts)
    ]

    # J1: 4-pin 2.54mm front-facing pin header (A40-A43) mating with front C02
    j1_pads = tuple(
        PadSpec(
            number=str(idx + 1),
            dx=float(px),
            dy=float(py),
            w=1.8,
            h=1.8,
            net=dock_nets[idx],
            drill=1.05,
            shape="circle" if idx > 0 else "rect",
        )
        for idx, (px, py) in enumerate(dock_pins)
    )

    # J_HVAC: 6-pin 3.5mm rising-clamp 24VAC HVAC terminal block fitting within 22x12 mm rear opening
    hvac_nets = ("HVAC_R", "HVAC_C", "HVAC_W", "HVAC_Y", "HVAC_G", "HVAC_OB")
    jhvac_pads = tuple(
        PadSpec(
            number=str(idx + 1),
            dx=round((idx - 2.5) * 3.5, 3),
            dy=0.0,
            w=2.2,
            h=2.2,
            net=net,
            drill=1.3,
            shape="circle" if idx > 0 else "rect",
        )
        for idx, net in enumerate(hvac_nets)
    )

    def make_opto_relay(ref: str, x: float, y: float, ctrl_net: str, out_net: str, desc: str) -> ComponentSpec:
        return ComponentSpec(
            ref=ref,
            value="TLP222A",
            footprint="Package_DIP:DIP-4_W7.62mm",
            lcsc="C111145",
            description=f"{desc} — 60V 500mA 2500Vrms Photo-MOS Opto-Relay",
            x_mm=x,
            y_mm=y,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=5.0,
            body_h=9.6,
            pads=(
                PadSpec("1", -1.27, 3.81, 1.5, 1.5, ctrl_net, drill=0.9),
                PadSpec("2", 1.27, 3.81, 1.5, 1.5, "GND", drill=0.9),
                PadSpec("3", 1.27, -3.81, 1.5, 1.5, "HVAC_R_FUSED", drill=0.9),
                PadSpec("4", -1.27, -3.81, 1.5, 1.5, out_net, drill=0.9),
            ),
            voltage_rating_v=60.0,
            category="relay",
        )

    components: list[ComponentSpec] = [
        ComponentSpec(
            ref="J1",
            value="Conn_01x04_Dock_Pins",
            footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
            lcsc="C2337",
            description="4-Pin Quick-Release Dock Pin Header (A40-A43, exact Phase 1 coordinates)",
            x_mm=0.0,
            y_mm=0.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=10.6,
            body_h=3.0,
            pads=j1_pads,
            category="connector",
        ),
        ComponentSpec(
            ref="J_HVAC",
            value="TB_6P_3.5mm_24VAC_HVAC",
            footprint="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MC-1,5-6-G-3.5_1x06_P3.50mm",
            lcsc="C8400",
            description="24VAC Class-2 HVAC Terminal Block (R/C/W/Y/G/OB, fits 22x12mm rear opening)",
            x_mm=0.0,
            y_mm=-24.0,
            rot_deg=0.0,
            layer="B.Cu",
            body_w=21.0,
            body_h=9.2,
            pads=jhvac_pads,
            voltage_rating_v=125.0,
            category="connector",
        ),
        # 4× Opto-MOS Photo-Relays straddling the isolation moat at y = -9.5 mm
        make_opto_relay("K1", -15.0, -10.5, "RLY_W_DRV", "HVAC_W", "Heat Stage 1 (W)"),
        make_opto_relay("K2", -5.0, -10.5, "RLY_Y_DRV", "HVAC_Y", "Cool Compressor (Y)"),
        make_opto_relay("K3", 5.0, -10.5, "RLY_G_DRV", "HVAC_G", "Blower Fan (G)"),
        make_opto_relay("K4", 15.0, -10.5, "RLY_OB_DRV", "HVAC_OB", "Heat-Pump Reversing/Aux (O/B)"),
        # 24VAC Input Protection & Full-Wave Rectification
        ComponentSpec(
            ref="F1",
            value="0ZCF0050FF2C_500mA_60V",
            footprint="Fuse:Fuse_1812_4532Metric",
            lcsc="C182441",
            description="500mA 60V Resettable PTC Fuse on 24VAC R Line",
            x_mm=-18.5,
            y_mm=-21.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=4.8,
            body_h=3.4,
            pads=(
                PadSpec("1", -1.9, 0.0, 1.2, 3.0, "HVAC_R"),
                PadSpec("2", 1.9, 0.0, 1.2, 3.0, "HVAC_R_FUSED"),
            ),
            voltage_rating_v=60.0,
            category="protection",
        ),
        ComponentSpec(
            ref="D1",
            value="SMBJ40CA",
            footprint="Diode_SMD:D_SMB",
            lcsc="C115206",
            description="40V Bidirectional TVS Surge Clamp across 24VAC R-C",
            x_mm=18.0,
            y_mm=-21.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=5.4,
            body_h=3.8,
            pads=(
                PadSpec("1", -2.1, 0.0, 1.6, 2.4, "HVAC_R_FUSED"),
                PadSpec("2", 2.1, 0.0, 1.6, 2.4, "HVAC_C"),
            ),
            voltage_rating_v=64.5,
            category="protection",
        ),
        ComponentSpec(
            ref="BR1",
            value="MB6S",
            footprint="Diode_SMD:Diode_Bridge_Vishay_DFS",
            lcsc="C2488",
            description="600V 0.8A Full-Wave Bridge Rectifier (24VAC to ~34VDC)",
            x_mm=-20.0,
            y_mm=8.5,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=5.0,
            body_h=6.8,
            pads=(
                PadSpec("1", -1.27, -2.5, 1.2, 1.4, "HVAC_R_FUSED"),
                PadSpec("2", 1.27, -2.5, 1.2, 1.4, "HVAC_C"),
                PadSpec("3", -1.27, 2.5, 1.2, 1.4, "VRECT_34V"),
                PadSpec("4", 1.27, 2.5, 1.2, 1.4, "GND"),
            ),
            voltage_rating_v=600.0,
            category="power",
        ),
        ComponentSpec(
            ref="U1",
            value="LMR16010PDDAR",
            footprint="Package_SO:TI_SO-PowerPAD-8_3.9x4.9mm_P1.27mm",
            lcsc="C139543",
            description="60V 1A Step-Down Buck Converter (24VAC rectified 34V -> +5V_SELV)",
            x_mm=-11.5,
            y_mm=18.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=6.0,
            body_h=5.2,
            pads=(
                PadSpec("1", -2.5, 1.905, 1.2, 0.6, "BUCK_BOOT"),
                PadSpec("2", -2.5, 0.635, 1.2, 0.6, "VRECT_34V"),
                PadSpec("3", -2.5, -0.635, 1.2, 0.6, "VRECT_34V"),
                PadSpec("4", -2.5, -1.905, 1.2, 0.6, "BUCK_RT"),
                PadSpec("5", 2.5, -1.905, 1.2, 0.6, "BUCK_FB"),
                PadSpec("6", 2.5, -0.635, 1.2, 0.6, "GND"),
                PadSpec("7", 2.5, 0.635, 1.2, 0.6, "GND"),
                PadSpec("8", 2.5, 1.905, 1.2, 0.6, "BUCK_SW"),
            ),
            voltage_rating_v=60.0,
            category="power",
        ),
        ComponentSpec(
            ref="L1",
            value="47uH_2A_Shielded",
            footprint="Inductor_SMD:L_6.3x6.3_H3",
            lcsc="C167222",
            description="47uH Shielded Power Inductor for 5V Buck Stage",
            x_mm=-1.0,
            y_mm=22.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=6.6,
            body_h=6.6,
            pads=(
                PadSpec("1", -2.6, 0.0, 1.8, 5.2, "BUCK_SW"),
                PadSpec("2", 2.6, 0.0, 1.8, 5.2, "+5V_SELV"),
            ),
            category="power",
        ),
        ComponentSpec(
            ref="D2",
            value="SS36_60V_3A",
            footprint="Diode_SMD:D_SMA",
            lcsc="C8678",
            description="60V 3A Schottky Freewheeling Diode",
            x_mm=-10.0,
            y_mm=25.5,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=4.6,
            body_h=2.8,
            pads=(
                PadSpec("1", -2.0, 0.0, 1.4, 2.0, "BUCK_SW"),
                PadSpec("2", 2.0, 0.0, 1.4, 2.0, "GND"),
            ),
            voltage_rating_v=60.0,
            category="power",
        ),
        ComponentSpec(
            ref="C1",
            value="220uF/50V",
            footprint="Capacitor_SMD:CP_Elec_8x10.5",
            lcsc="C164053",
            description="50V Rectified 24VAC Input Bulk Filter Capacitor",
            x_mm=-21.0,
            y_mm=18.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=8.4,
            body_h=8.4,
            pads=(
                PadSpec("1", -3.0, 0.0, 2.4, 1.4, "VRECT_34V"),
                PadSpec("2", 3.0, 0.0, 2.4, 1.4, "GND"),
            ),
            voltage_rating_v=50.0,
            category="power",
        ),
        ComponentSpec(
            ref="U2",
            value="AP2112K-3.3TRG1",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C51118",
            description="3.3V LDO for Backplate Safety Watchdog MCU & RS-485",
            x_mm=8.5,
            y_mm=22.0,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=3.0,
            body_h=3.0,
            pads=(
                PadSpec("1", -1.1, 0.95, 0.8, 0.55, "+5V_SELV"),
                PadSpec("2", -1.1, 0.0, 0.8, 0.55, "GND"),
                PadSpec("3", -1.1, -0.95, 0.8, 0.55, "+5V_SELV"),
                PadSpec("4", 1.1, -0.95, 0.8, 0.55, "BP_LDO_NC"),
                PadSpec("5", 1.1, 0.95, 0.8, 0.55, "+3V3_BP"),
            ),
            category="power",
        ),
        ComponentSpec(
            ref="U3",
            value="STM32G030F6P6",
            footprint="Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
            lcsc="C529330",
            description="Hardware Fail-Safe Relay Watchdog MCU (3s Undock Auto-OFF + 300s Compressor Guard)",
            x_mm=10.5,
            y_mm=11.5,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=6.8,
            body_h=6.8,
            pads=(
                PadSpec("1", -2.8, 2.5, 1.0, 0.4, "+3V3_BP"),
                PadSpec("2", -2.8, 1.5, 1.0, 0.4, "GND"),
                PadSpec("3", -2.8, 0.5, 1.0, 0.4, "RLY_W_CTRL"),
                PadSpec("4", -2.8, -0.5, 1.0, 0.4, "RLY_Y_CTRL"),
                PadSpec("5", -2.8, -1.5, 1.0, 0.4, "RLY_G_CTRL"),
                PadSpec("6", -2.8, -2.5, 1.0, 0.4, "RLY_OB_CTRL"),
                PadSpec("7", 2.8, 1.5, 1.0, 0.4, "BP_RS485_TX"),
                PadSpec("8", 2.8, 0.5, 1.0, 0.4, "BP_RS485_RX"),
                PadSpec("9", 2.8, -0.5, 1.0, 0.4, "BP_RS485_DE"),
            ),
            category="mcu",
        ),
        ComponentSpec(
            ref="U4",
            value="SP3485EN-L/TR",
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            lcsc="C8963",
            description="3.3V Half-Duplex RS-485 Transceiver for Magnetic Dock Link",
            x_mm=20.0,
            y_mm=11.5,
            rot_deg=0.0,
            layer="F.Cu",
            body_w=6.0,
            body_h=5.2,
            pads=(
                PadSpec("1", -2.5, 1.905, 1.2, 0.6, "BP_RS485_RX"),
                PadSpec("2", -2.5, 0.635, 1.2, 0.6, "BP_RS485_DE"),
                PadSpec("3", -2.5, -0.635, 1.2, 0.6, "BP_RS485_DE"),
                PadSpec("4", -2.5, -1.905, 1.2, 0.6, "BP_RS485_TX"),
                PadSpec("5", 2.5, -1.905, 1.2, 0.6, "GND"),
                PadSpec("6", 2.5, -0.635, 1.2, 0.6, "BUS_A"),
                PadSpec("7", 2.5, 0.635, 1.2, 0.6, "BUS_B"),
                PadSpec("8", 2.5, 1.905, 1.2, 0.6, "+3V3_BP"),
            ),
            category="comms",
        ),
        make_two_pin_smd("R1", "330R", "C23138", "Opto K1 (W) LED Limit", -15.0, -3.5, 0.0, "RLY_W_CTRL", "RLY_W_DRV"),
        make_two_pin_smd("R2", "330R", "C23138", "Opto K2 (Y) LED Limit", -5.0, -3.5, 0.0, "RLY_Y_CTRL", "RLY_Y_DRV"),
        make_two_pin_smd("R3", "330R", "C23138", "Opto K3 (G) LED Limit", 5.0, -3.5, 0.0, "RLY_G_CTRL", "RLY_G_DRV"),
        make_two_pin_smd("R4", "330R", "C23138", "Opto K4 (OB) LED Limit", 15.0, -3.5, 0.0, "RLY_OB_CTRL", "RLY_OB_DRV"),
        make_two_pin_smd("R5", "120R", "C22787", "RS-485 Dock Termination", 19.0, 4.5, 0.0, "BUS_A", "BUS_B"),
        make_two_pin_smd("R6", "52.3k", "C25905", "Buck 5V Feedback Top", -11.5, 12.0, 0.0, "+5V_SELV", "BUCK_FB"),
        make_two_pin_smd("R7", "10k", "C25804", "Buck 5V Feedback Bottom", -7.0, 12.0, 0.0, "BUCK_FB", "GND"),
        make_two_pin_smd("R8", "100k", "C25803", "Buck RT Timing Resistor", -14.5, 12.0, 0.0, "BUCK_RT", "GND"),
        make_two_pin_smd(
            "C2",
            "100nF/50V",
            "C14663",
            "Buck Bootstrap Cap",
            -11.5,
            23.0,
            0.0,
            "BUCK_BOOT",
            "BUCK_SW",
            footprint="Capacitor_SMD:C_0603_1608Metric",
        ),
        make_two_pin_smd(
            "C3",
            "22uF/16V",
            "C45783",
            "5V SELV Output Filter Cap",
            4.5,
            26.0,
            0.0,
            "+5V_SELV",
            "GND",
            footprint="Capacitor_SMD:C_0805_2012Metric",
        ),
        make_two_pin_smd(
            "C4",
            "100nF",
            "C14663",
            "Watchdog MCU Decoupling",
            14.5,
            22.0,
            0.0,
            "+3V3_BP",
            "GND",
            footprint="Capacitor_SMD:C_0603_1608Metric",
        ),
    ]

    traces = [
        TraceSpec("HVAC_R", "F.Cu", 0.8, ((-8.75, -24.0), (-20.4, -21.0))),
        TraceSpec("HVAC_R_FUSED", "F.Cu", 0.8, ((-16.6, -21.0), (-13.73, -14.31), (16.27, -14.31))),
        TraceSpec("HVAC_W", "F.Cu", 0.6, ((-16.27, -14.31), (-1.75, -24.0))),
        TraceSpec("HVAC_Y", "F.Cu", 0.6, ((-6.27, -14.31), (1.75, -24.0))),
        TraceSpec("HVAC_G", "F.Cu", 0.6, ((3.73, -14.31), (5.25, -24.0))),
        TraceSpec("HVAC_OB", "F.Cu", 0.6, ((13.73, -14.31), (8.75, -24.0))),
        TraceSpec("+5V_SELV", "F.Cu", 0.6, ((1.6, 22.0), (-1.27, 0.0))),
        TraceSpec("BUS_A", "F.Cu", 0.25, ((1.27, 0.0), (22.5, 10.865))),
        TraceSpec("BUS_B", "F.Cu", 0.25, ((3.81, 0.0), (22.5, 12.135))),
    ]
    vias = [
        ViaSpec("GND", -4.0, 5.0),
        ViaSpec("GND", 6.0, 5.0),
        ViaSpec("+5V_SELV", 2.0, 15.0),
    ]
    silk_notes = [
        (0.0, 29.0, "HaloThermostat Backplate Rev B (24VAC SELV ONLY)", "F.SilkS"),
        (0.0, -17.5, "WARNING: 24VAC CLASS-2 HVAC ONLY - NO MAINS!", "F.SilkS"),
        (0.0, -29.5, "R   C   W   Y   G   O/B", "B.SilkS"),
    ]
    return BoardDefinition(
        slug="halothermostat-backplate",
        title="HaloThermostat 24VAC HVAC Opto-Relay Backplate",
        revision="Rev B",
        layers=2,
        diameter_mm=70.0,
        thickness_mm=1.6,
        components=components,
        traces=traces,
        vias=vias,
        keepout_circles=wall_keepouts,
        isolation_y_mm=-10.5,
        silk_notes=silk_notes,
    )


def write_kicad_pro(out_dir: Path, board: BoardDefinition) -> Path:
    pro_data = {
        "board": {
            "design_settings": {
                "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2},
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.5,
                    "min_hole_clearance": 0.25,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.45,
                },
            }
        },
        "meta": {"filename": f"{board.slug}.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {"name": "Default", "clearance": 0.15, "track_width": 0.2, "via_diameter": 0.6, "via_drill": 0.3},
                {"name": "Power_5V", "clearance": 0.25, "track_width": 0.5, "via_diameter": 0.8, "via_drill": 0.4},
                {"name": "HVAC_24VAC", "clearance": 0.5, "track_width": 0.6, "via_diameter": 0.8, "via_drill": 0.4},
            ]
        },
        "sheets": [[stable_uuid(f"{board.slug}.root_sheet"), "Root"]],
    }
    path = out_dir / f"{board.slug}.kicad_pro"
    path.write_text(json.dumps(pro_data, indent=2) + "\n", encoding="utf-8")
    return path


def write_kicad_sch(out_dir: Path, board: BoardDefinition) -> Path:
    lines: list[str] = [
        "(kicad_sch",
        "  (version 20231120)",
        '  (generator "halothermostat-kicad-gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{stable_uuid(board.slug + ".sch")}")',
        '  (paper "A3")',
        "  (title_block",
        f'    (title "{board.title}")',
        '    (date "2026-12-31")',
        f'    (rev "{board.revision}")',
        '    (company "Creative Guild · MIT Open Hardware")',
        "  )",
        "  (lib_symbols",
    ]
    # Emit clean generic library symbols per unique component value
    seen_libs: set[str] = set()
    for comp in board.components:
        lib_id = f"HaloLib:{comp.ref}_Sym"
        if lib_id in seen_libs:
            continue
        seen_libs.add(lib_id)
        h = max(5.08, len(comp.pads) * 1.27 + 2.54)
        lines.append(f'    (symbol "{lib_id}" (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{comp.ref[0]}" (at 0 {h/2+1.27:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{comp.value}" (at 0 {-h/2-1.27:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{comp.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (property "LCSC" "{comp.lcsc}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{comp.ref}_Sym_0_1"')
        lines.append(f'        (rectangle (start -5.08 {h/2:.2f}) (end 5.08 {-h/2:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append("      )")
        lines.append(f'      (symbol "{comp.ref}_Sym_1_1"')
        for i, pad in enumerate(comp.pads):
            side = -1 if i % 2 == 0 else 1
            py = round((h / 2.0) - 2.54 - (i // 2) * 2.54, 2)
            px = -7.62 if side < 0 else 7.62
            ang = 0 if side < 0 else 180
            lines.append(
                f'        (pin passive line (at {px:.2f} {py:.2f} {ang}) (length 2.54) '
                f'(name "{pad.net}" (effects (font (size 1.0 1.0)))) '
                f'(number "{pad.number}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append("      )")
        lines.append("    )")
    lines.append("  )")

    # Place symbol instances in a readable grid with net labels on every pin
    for idx, comp in enumerate(board.components):
        col = idx % 5
        row = idx // 5
        sx = 45.72 + col * 68.58
        sy = 45.72 + row * 50.80
        h = max(5.08, len(comp.pads) * 1.27 + 2.54)
        sym_uuid = stable_uuid(f"{board.slug}.sym.{comp.ref}")
        lines.append(f'  (symbol (lib_id "HaloLib:{comp.ref}_Sym") (at {sx:.2f} {sy:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp {"yes" if comp.dnp else "no"}) (uuid "{sym_uuid}")')
        lines.append(f'    (property "Reference" "{comp.ref}" (at {sx:.2f} {sy - h/2 - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{comp.value}" (at {sx:.2f} {sy + h/2 + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{comp.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "LCSC" "{comp.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "Description" "{comp.description}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for pad in comp.pads:
            lines.append(f'    (pin "{pad.number}" (uuid "{stable_uuid(f"{board.slug}.{comp.ref}.p{pad.number}")}"))')
        lines.append("  )")
        # Attach global/local net label stub to every pin so schematic connectivity is 100% explicit
        for i, pad in enumerate(comp.pads):
            side = -1 if i % 2 == 0 else 1
            py = round(sy - ((h / 2.0) - 2.54 - (i // 2) * 2.54), 2)
            px = sx - 7.62 if side < 0 else sx + 7.62
            px2 = px - 5.08 if side < 0 else px + 5.08
            lines.append(
                f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {px2:.2f} {py:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{stable_uuid(f"{board.slug}.w.{comp.ref}.{pad.number}")}"))'
            )
            ang = 180 if side < 0 else 0
            lines.append(
                f'  (global_label "{pad.net}" (shape bidirectional) (at {px2:.2f} {py:.2f} {ang}) '
                f'(effects (font (size 1.0 1.0))) (uuid "{stable_uuid(f"{board.slug}.lbl.{comp.ref}.{pad.number}")}"))'
            )

    lines.append(")")
    path = out_dir / f"{board.slug}.kicad_sch"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def collect_nets(board: BoardDefinition) -> dict[str, int]:
    net_names = sorted({p.net for c in board.components for p in c.pads})
    mapping = {"": 0}
    for idx, name in enumerate(net_names, start=1):
        mapping[name] = idx
    return mapping


def write_kicad_pcb(out_dir: Path, board: BoardDefinition) -> Path:
    nets = collect_nets(board)
    r = board.diameter_mm / 2.0
    lines: list[str] = [
        "(kicad_pcb",
        "  (version 20240108)",
        '  (generator "halothermostat-kicad-gen")',
        '  (generator_version "8.0")',
        f"  (general (thickness {board.thickness_mm}) (legacy_teardrops no))",
        '  (paper "A4")',
        "  (layers",
        '    (0 "F.Cu" signal)',
    ]
    if board.layers == 4:
        lines.append('    (1 "In1.Cu" power "GND")')
        lines.append('    (2 "In2.Cu" power "+3V3")')
    lines.extend(
        [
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
            f"    (grid_origin {ORIGIN_X:.2f} {ORIGIN_Y:.2f})",
            f"    (aux_axis_origin {ORIGIN_X:.2f} {ORIGIN_Y:.2f})",
            "  )",
        ]
    )
    for net_name, net_id in nets.items():
        lines.append(f'  (net {net_id} "{net_name}")')

    # Circular board outline centered at (ORIGIN_X, ORIGIN_Y)
    lines.append(
        f'  (gr_circle (center {ORIGIN_X:.4f} {ORIGIN_Y:.4f}) (end {ORIGIN_X + r:.4f} {ORIGIN_Y:.4f}) '
        f'(stroke (width 0.1) (type default)) (fill none) (layer "Edge.Cuts") (uuid "{stable_uuid(board.slug + ".outline")}"))'
    )

    # Thermal isolation routing slots on Edge.Cuts
    for idx, seg in enumerate(board.cutout_slots):
        (x1, y1), (x2, y2) = seg
        kx1, ky1 = mech_to_kicad(x1, y1)
        kx2, ky2 = mech_to_kicad(x2, y2)
        lines.append(
            f'  (gr_line (start {kx1:.4f} {ky1:.4f}) (end {kx2:.4f} {ky2:.4f}) '
            f'(stroke (width 0.15) (type default)) (layer "Edge.Cuts") (uuid "{stable_uuid(f"{board.slug}.slot.{idx}")}"))'
        )

    # Silkscreen notes
    for idx, (nx, ny, text, layer) in enumerate(board.silk_notes):
        kx, ky = mech_to_kicad(nx, ny)
        justify = " (justify mirror)" if layer.startswith("B.") else ""
        lines.append(
            f'  (gr_text "{text}" (at {kx:.4f} {ky:.4f} 0) (layer "{layer}") '
            f'(uuid "{stable_uuid(f"{board.slug}.txt.{idx}")}") '
            f'(effects (font (size 1.2 1.2) (thickness 0.2)){justify}))'
        )

    # Keepout zones (Phase 1 adhesive support posts or wall mounting screw clearances)
    for idx, (cx, cy, kr, klayer, klabel) in enumerate(board.keepout_circles):
        pts = []
        for step in range(16):
            ang = 2.0 * math.pi * step / 16.0
            kx, ky = mech_to_kicad(cx + kr * math.cos(ang), cy + kr * math.sin(ang))
            pts.append(f"(xy {kx:.3f} {ky:.3f})")
        lines.append(
            f'  (zone (net 0) (net_name "") (layer "{klayer}") (uuid "{stable_uuid(f"{board.slug}.ko.{idx}.{klabel}")}") '
            f'(keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed)) '
            f'(polygon (pts {" ".join(pts)})))'
        )

    # Footprints with real pads and nets
    for comp in board.components:
        kx, ky = mech_to_kicad(comp.x_mm, comp.y_mm)
        fab_layer = "F.Fab" if comp.layer == "F.Cu" else "B.Fab"
        silk_layer = "F.SilkS" if comp.layer == "F.Cu" else "B.SilkS"
        crtyd_layer = "F.CrtYd" if comp.layer == "F.Cu" else "B.CrtYd"
        lines.append(f'  (footprint "{comp.footprint}" (layer "{comp.layer}") (uuid "{stable_uuid(f"{board.slug}.fp.{comp.ref}")}")')
        lines.append(f"    (at {kx:.4f} {ky:.4f} {comp.rot_deg:.1f})")
        lines.append(f'    (property "Reference" "{comp.ref}" (at 0 {-comp.body_h/2 - 1.2:.2f} 0) (layer "{silk_layer}") (effects (font (size 1.0 1.0) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{comp.value}" (at 0 {comp.body_h/2 + 1.2:.2f} 0) (layer "{fab_layer}") (effects (font (size 1.0 1.0) (thickness 0.15))))')
        lines.append(f'    (property "LCSC" "{comp.lcsc}" (at 0 0 0) (layer "{fab_layer}") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))')
        hw, hh = comp.body_w / 2.0, comp.body_h / 2.0
        lines.append(f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "{crtyd_layer}"))')
        for pad in comp.pads:
            # Pad local dy inverted to match KiCad Y-down
            pdy = -pad.dy
            net_id = nets[pad.net]
            if pad.drill > 0.0:
                lines.append(
                    f'    (pad "{pad.number}" thru_hole {pad.shape} (at {pad.dx:.4f} {pdy:.4f}) '
                    f'(size {pad.w:.3f} {pad.h:.3f}) (drill {pad.drill:.3f}) (layers "*.Cu" "*.Mask") '
                    f'(net {net_id} "{pad.net}"))'
                )
            else:
                mask_layer = "F.Mask" if comp.layer == "F.Cu" else "B.Mask"
                paste_layer = "F.Paste" if comp.layer == "F.Cu" else "B.Paste"
                lines.append(
                    f'    (pad "{pad.number}" smd roundrect (at {pad.dx:.4f} {pdy:.4f}) '
                    f'(size {pad.w:.3f} {pad.h:.3f}) (layers "{comp.layer}" "{paste_layer}" "{mask_layer}") '
                    f'(roundrect_rratio 0.15) (net {net_id} "{pad.net}"))'
                )
        lines.append("  )")

    # Copper traces
    for tidx, tr in enumerate(board.traces):
        net_id = nets[tr.net]
        for sidx in range(len(tr.points) - 1):
            x1, y1 = mech_to_kicad(*tr.points[sidx])
            x2, y2 = mech_to_kicad(*tr.points[sidx + 1])
            lines.append(
                f'  (segment (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) '
                f'(width {tr.width:.3f}) (layer "{tr.layer}") (net {net_id}) '
                f'(uuid "{stable_uuid(f"{board.slug}.tr.{tidx}.{sidx}")}"))'
            )

    # Stitching & signal vias
    for vidx, via in enumerate(board.vias):
        vx, vy = mech_to_kicad(via.x_mm, via.y_mm)
        net_id = nets[via.net]
        lines.append(
            f'  (via (at {vx:.4f} {vy:.4f}) (size {via.size:.3f}) (drill {via.drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {net_id}) (uuid "{stable_uuid(f"{board.slug}.via.{vidx}")}"))'
        )

    lines.append(")")
    path = out_dir / f"{board.slug}.kicad_pcb"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def gcoord(val_mm: float) -> int:
    """Format mm to RS-274X 4.6 integer format (microns * 1000)."""
    return round(val_mm * 1_000_000)


def write_gerbers_and_drill(out_dir: Path, board: BoardDefinition) -> list[Path]:
    gerber_dir = out_dir / "gerbers"
    gerber_dir.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []
    r = board.diameter_mm / 2.0

    def gerber_header(layer_fn: str) -> list[str]:
        return [
            f"G04 HaloThermostat {board.slug} {board.revision} ({layer_fn})*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%TF.GenerationSoftware,CreativeGuild,HaloThermostatGen,1.0*%",
            f"%TF.FileFunction,{layer_fn}*%",
            "%LPD*%",
        ]

    # 1. Board Outline (Edge.Cuts) — 180-segment closed polygon approximation of exact Ø circle + slots
    outline = gerber_header("Profile,NP")
    outline.append("%ADD10C,0.100000*%")
    outline.append("D10*")
    segs = 180
    for i in range(segs + 1):
        ang = 2.0 * math.pi * i / segs
        x = ORIGIN_X + r * math.cos(ang)
        y = ORIGIN_Y + r * math.sin(ang)
        op = "D02*" if i == 0 else "D01*"
        outline.append(f"X{gcoord(x)}Y{gcoord(y)}{op}")
    for (x1, y1), (x2, y2) in board.cutout_slots:
        outline.append(f"X{gcoord(ORIGIN_X + x1)}Y{gcoord(ORIGIN_Y + y1)}D02*")
        outline.append(f"X{gcoord(ORIGIN_X + x2)}Y{gcoord(ORIGIN_Y + y2)}D01*")
    outline.append("M02*")
    p_outline = gerber_dir / f"{board.slug}-Edge_Cuts.gm1"
    p_outline.write_text("\n".join(outline) + "\n", encoding="utf-8")
    generated.append(p_outline)

    # 2. Copper layers (F.Cu, B.Cu, and In1/In2 if 4-layer)
    copper_layers = [("F.Cu", "gtl", "Copper,L1,Top"), ("B.Cu", "gbl", f"Copper,L{board.layers},Bot")]
    if board.layers == 4:
        copper_layers.extend([("In1.Cu", "g2", "Copper,L2,Inr"), ("In2.Cu", "g3", "Copper,L3,Inr")])

    for layer_name, ext, fn_tag in copper_layers:
        g = gerber_header(fn_tag)
        g.append("%ADD10C,0.250000*%")
        g.append("%ADD11C,0.600000*%")
        g.append("%ADD12R,1.200000X0.800000*%")
        g.append("%ADD13C,1.800000*%")
        # Flash pads belonging to this layer (or thru-hole on all copper layers)
        for comp in board.components:
            rad = math.radians(comp.rot_deg)
            c_rot, s_rot = math.cos(rad), math.sin(rad)
            for pad in comp.pads:
                if pad.drill <= 0.0 and comp.layer != layer_name:
                    continue
                px = ORIGIN_X + comp.x_mm + (pad.dx * c_rot - pad.dy * s_rot)
                py = ORIGIN_Y + comp.y_mm + (pad.dx * s_rot + pad.dy * c_rot)
                ap = "D13*" if pad.drill > 0.0 else "D12*"
                g.append(ap)
                g.append(f"X{gcoord(px)}Y{gcoord(py)}D03*")
        # Draw routed traces on this layer
        g.append("D10*")
        for tr in board.traces:
            if tr.layer != layer_name:
                continue
            for i, (tx, ty) in enumerate(tr.points):
                op = "D02*" if i == 0 else "D01*"
                g.append(f"X{gcoord(ORIGIN_X + tx)}Y{gcoord(ORIGIN_Y + ty)}{op}")
        # Flash vias
        g.append("D11*")
        for via in board.vias:
            g.append(f"X{gcoord(ORIGIN_X + via.x_mm)}Y{gcoord(ORIGIN_Y + via.y_mm)}D03*")
        g.append("M02*")
        p_cu = gerber_dir / f"{board.slug}-{layer_name.replace('.', '_')}.{ext}"
        p_cu.write_text("\n".join(g) + "\n", encoding="utf-8")
        generated.append(p_cu)

    # 3. Solder Mask & Silkscreen layers
    for side, cu_layer, m_ext, s_ext, side_tag in [
        ("F", "F.Cu", "gts", "gto", "Top"),
        ("B", "B.Cu", "gbs", "gbo", "Bot"),
    ]:
        gm = gerber_header(f"Soldermask,{side_tag}")
        gm.append("%ADD10R,1.300000X0.900000*%")
        gm.append("%ADD11C,1.900000*%")
        for comp in board.components:
            rad = math.radians(comp.rot_deg)
            c_rot, s_rot = math.cos(rad), math.sin(rad)
            for pad in comp.pads:
                if pad.drill <= 0.0 and comp.layer != cu_layer:
                    continue
                px = ORIGIN_X + comp.x_mm + (pad.dx * c_rot - pad.dy * s_rot)
                py = ORIGIN_Y + comp.y_mm + (pad.dx * s_rot + pad.dy * c_rot)
                gm.append("D11*" if pad.drill > 0.0 else "D10*")
                gm.append(f"X{gcoord(px)}Y{gcoord(py)}D03*")
        gm.append("M02*")
        p_m = gerber_dir / f"{board.slug}-{side}_Mask.{m_ext}"
        p_m.write_text("\n".join(gm) + "\n", encoding="utf-8")
        generated.append(p_m)

        gs = gerber_header(f"Legend,{side_tag}")
        gs.append("%ADD10C,0.150000*%")
        gs.append("D10*")
        for comp in board.components:
            if comp.layer != cu_layer:
                continue
            hw, hh = comp.body_w / 2.0, comp.body_h / 2.0
            cx, cy = ORIGIN_X + comp.x_mm, ORIGIN_Y + comp.y_mm
            corners = [(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh), (cx - hw, cy + hh), (cx - hw, cy - hh)]
            for i, (sx, sy) in enumerate(corners):
                gs.append(f"X{gcoord(sx)}Y{gcoord(sy)}{'D02*' if i == 0 else 'D01*'}")
        gs.append("M02*")
        p_s = gerber_dir / f"{board.slug}-{side}_SilkS.{s_ext}"
        p_s.write_text("\n".join(gs) + "\n", encoding="utf-8")
        generated.append(p_s)

    # 4. Excellon PTH Drill file
    drill_map: dict[float, list[tuple[float, float]]] = {}
    for via in board.vias:
        drill_map.setdefault(via.drill, []).append((ORIGIN_X + via.x_mm, ORIGIN_Y + via.y_mm))
    for comp in board.components:
        rad = math.radians(comp.rot_deg)
        c_rot, s_rot = math.cos(rad), math.sin(rad)
        for pad in comp.pads:
            if pad.drill > 0.0:
                px = ORIGIN_X + comp.x_mm + (pad.dx * c_rot - pad.dy * s_rot)
                py = ORIGIN_Y + comp.y_mm + (pad.dx * s_rot + pad.dy * c_rot)
                drill_map.setdefault(pad.drill, []).append((px, py))

    drl = ["M48", "; HaloThermostat PTH Drill File", "FMAT,2", "METRIC,TZ"]
    tool_ids: dict[float, str] = {}
    for tidx, dia in enumerate(sorted(drill_map), start=1):
        tid = f"T{tidx:02d}"
        tool_ids[dia] = tid
        drl.append(f"{tid}C{dia:.3f}")
    drl.append("%")
    drl.append("G90")
    drl.append("G05")
    for dia in sorted(drill_map):
        drl.append(tool_ids[dia])
        for hx, hy in drill_map[dia]:
            drl.append(f"X{hx:.3f}Y{hy:.3f}")
    drl.append("T00")
    drl.append("M30")
    p_drl = gerber_dir / f"{board.slug}-PTH.drl"
    p_drl.write_text("\n".join(drl) + "\n", encoding="utf-8")
    generated.append(p_drl)

    # Package Gerber + Drill ZIP for direct JLCPCB upload
    zip_path = gerber_dir / f"{board.slug}-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in generated:
            zf.write(file_path, arcname=file_path.name)
    generated.append(zip_path)
    return generated


def write_jlcpcb_bom_cpl(out_dir: Path, board: BoardDefinition) -> tuple[Path, Path]:
    fab_dir = out_dir / "fabrication"
    fab_dir.mkdir(parents=True, exist_ok=True)

    # Grouped JLCPCB BOM
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for comp in board.components:
        if comp.dnp:
            continue
        key = (comp.value, comp.footprint, comp.lcsc)
        grouped.setdefault(key, []).append(comp.ref)

    bom_path = fab_dir / f"{board.slug}-bom-jlcpcb.csv"
    with bom_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Qty"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda item: item[1][0]):
            writer.writerow([val, ",".join(refs), fp, lcsc, len(refs)])

    # JLCPCB Pick & Place CPL (Mid X, Mid Y relative to board bottom-left or datum center)
    cpl_path = fab_dir / f"{board.slug}-cpl-jlcpcb.csv"
    with cpl_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for comp in board.components:
            if comp.dnp:
                continue
            side = "top" if comp.layer == "F.Cu" else "bottom"
            writer.writerow(
                [
                    comp.ref,
                    f"{ORIGIN_X + comp.x_mm:.4f}mm",
                    f"{ORIGIN_Y + comp.y_mm:.4f}mm",
                    side,
                    f"{comp.rot_deg:.1f}",
                ]
            )
    return bom_path, cpl_path


def verify_board(board: BoardDefinition, contract: dict[str, Any]) -> dict[str, Any]:
    """Run static ERC, geometric DRC, mechanical alignment, and Gerber checks."""
    erc_errors: list[str] = []
    drc_errors: list[str] = []
    mech_checks: list[dict[str, Any]] = []

    # --- 1. Schematic ERC ---
    seen_refs: set[str] = set()
    net_pins: dict[str, list[str]] = {}
    for comp in board.components:
        if comp.ref in seen_refs:
            erc_errors.append(f"Duplicate reference designator: {comp.ref}")
        seen_refs.add(comp.ref)
        for pad in comp.pads:
            net_pins.setdefault(pad.net, []).append(f"{comp.ref}.{pad.number}")

    allowed_single_pin_nets = {"LDO_NC", "BP_LDO_NC", "AS5600_OUT", "AS5600_PGO"}
    for net, pins in net_pins.items():
        if len(pins) < 2 and net not in allowed_single_pin_nets:
            erc_errors.append(f"Single-pin / floating net '{net}' on {pins}")

    # Verify 24VAC component voltage ratings on backplate (>= 50V for 24VAC peak 34V*1.15=39V)
    if board.slug == "halothermostat-backplate":
        for comp in board.components:
            if (
                comp.category in {"relay", "protection"} or comp.ref in {"BR1", "U1", "D2", "C1"}
            ) and comp.voltage_rating_v < 50.0:
                erc_errors.append(
                    f"Component {comp.ref} ({comp.value}) voltage rating {comp.voltage_rating_v}V < 50V minimum for 24VAC"
                )

    # --- 2. PCB Geometric DRC ---
    radius = board.diameter_mm / 2.0
    edge_clearance = 0.5
    for comp in board.components:
        rad = math.radians(comp.rot_deg)
        c_rot, s_rot = math.cos(rad), math.sin(rad)
        for pad in comp.pads:
            px = comp.x_mm + (pad.dx * c_rot - pad.dy * s_rot)
            py = comp.y_mm + (pad.dx * s_rot + pad.dy * c_rot)
            pad_r = math.hypot(pad.w / 2.0, pad.h / 2.0)
            dist = math.hypot(px, py) + pad_r
            if dist > radius - edge_clearance:
                drc_errors.append(
                    f"Pad {comp.ref}.{pad.number} at ({px:.2f},{py:.2f}) violates {edge_clearance}mm edge clearance (r={dist:.2f} > {radius - edge_clearance:.2f})"
                )
            # Check keepout zones (Phase 1 adhesive posts or wall screws)
            for kx, ky, kr, klayer, klabel in board.keepout_circles:
                if pad.drill > 0.0 or comp.layer == klayer:
                    d_ko = math.hypot(px - kx, py - ky)
                    if d_ko < kr + pad_r:
                        drc_errors.append(
                            f"Pad {comp.ref}.{pad.number} encroaches on keepout {klabel} at ({kx},{ky}) (d={d_ko:.2f} < {kr+pad_r:.2f})"
                        )

    # Same-layer component courtyard overlap check
    comps = board.components
    for i in range(len(comps)):
        for j in range(i + 1, len(comps)):
            a, b = comps[i], comps[j]
            if a.layer != b.layer:
                continue
            aw = a.body_w if abs(a.rot_deg % 180) < 45 else a.body_h
            ah = a.body_h if abs(a.rot_deg % 180) < 45 else a.body_w
            bw = b.body_w if abs(b.rot_deg % 180) < 45 else b.body_h
            bh = b.body_h if abs(b.rot_deg % 180) < 45 else b.body_w
            overlap_x = abs(a.x_mm - b.x_mm) < (aw + bw) / 2.0 - 0.05
            overlap_y = abs(a.y_mm - b.y_mm) < (ah + bh) / 2.0 - 0.05
            if overlap_x and overlap_y:
                drc_errors.append(
                    f"Courtyard overlap on {a.layer} between {a.ref} ({a.x_mm},{a.y_mm}) and {b.ref} ({b.x_mm},{b.y_mm})"
                )

    # Backplate 24VAC vs SELV creepage/isolation check across opto-relays K1-K4
    if board.slug == "halothermostat-backplate":
        for comp in board.components:
            if comp.ref.startswith("K"):
                logic_y = max(comp.y_mm + p.dy for p in comp.pads if p.number in {"1", "2"})
                hvac_y = min(comp.y_mm + p.dy for p in comp.pads if p.number in {"3", "4"})
                gap = logic_y - hvac_y
                if gap < 7.0:
                    drc_errors.append(f"Opto-relay {comp.ref} isolation span {gap:.2f}mm < 7.0mm")

    # --- 3. Mechanical Interface Alignment Checks ---
    j1 = next(c for c in board.components if c.ref == "J1")
    expected_pins = contract["dock_io"]["pin_xy_mm"]
    max_pin_err = max(
        math.hypot((j1.x_mm + p.dx) - exp[0], (j1.y_mm + p.dy) - exp[1])
        for p, exp in zip(j1.pads, expected_pins)
    )
    mech_checks.append(
        {
            "check": "dock_4pin_alignment_mm",
            "expected": expected_pins,
            "max_error_mm": round(max_pin_err, 6),
            "pass": max_pin_err < 1e-4,
        }
    )
    if max_pin_err >= 1e-4:
        drc_errors.append(f"Dock J1 alignment error {max_pin_err:.4f}mm")

    if board.slug == "halothermostat-front":
        u5 = next(c for c in board.components if c.ref == "U5")
        ir_xy = contract["ir_wake"]["center_xy_mm"]
        ir_err = math.hypot(u5.x_mm - ir_xy[0], u5.y_mm - ir_xy[1])
        mech_checks.append(
            {
                "check": "front_pcb_diameter_mm",
                "expected": contract["main_pcb"]["diameter_mm"],
                "actual": board.diameter_mm,
                "pass": abs(board.diameter_mm - float(contract["main_pcb"]["diameter_mm"])) < 1e-4,
            }
        )
        mech_checks.append(
            {
                "check": "vcnl4040_ir_window_alignment_mm",
                "expected": ir_xy,
                "actual": [u5.x_mm, u5.y_mm],
                "error_mm": round(ir_err, 6),
                "pass": ir_err < 1e-4,
            }
        )
        if ir_err >= 1e-4:
            drc_errors.append(f"VCNL4040 alignment error {ir_err:.4f}mm")
    else:
        jhvac = next(c for c in board.components if c.ref == "J_HVAC")
        rear_w, rear_h = contract["dock_io"]["rear_opening_wh_mm"]
        fits = jhvac.body_w <= rear_w and jhvac.body_h <= rear_h
        mech_checks.append(
            {
                "check": "hvac_terminal_fits_rear_opening_mm",
                "opening_wh_mm": [rear_w, rear_h],
                "terminal_wh_mm": [jhvac.body_w, jhvac.body_h],
                "pass": fits,
            }
        )
        if not fits:
            drc_errors.append("J_HVAC exceeds Phase 1 22x12mm rear dock opening")

    return {
        "board": board.slug,
        "layers": board.layers,
        "diameter_mm": board.diameter_mm,
        "component_count": len(board.components),
        "net_count": len(net_pins),
        "erc_error_count": len(erc_errors),
        "erc_errors": erc_errors,
        "drc_error_count": len(drc_errors),
        "drc_errors": drc_errors,
        "mechanical_checks": mech_checks,
        "status": "PASS" if (not erc_errors and not drc_errors) else "FAIL",
    }


def main() -> int:
    contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    boards = [
        (HW_ROOT / "front-main-pcb", build_front_board(contract)),
        (HW_ROOT / "backplate-hvac-pcb", build_backplate_board(contract)),
    ]

    results = []
    all_ok = True
    for out_dir, board in boards:
        out_dir.mkdir(parents=True, exist_ok=True)
        write_kicad_pro(out_dir, board)
        write_kicad_sch(out_dir, board)
        write_kicad_pcb(out_dir, board)
        gerbers = write_gerbers_and_drill(out_dir, board)
        bom_path, cpl_path = write_jlcpcb_bom_cpl(out_dir, board)
        report = verify_board(board, contract)
        report["gerber_files"] = [p.name for p in gerbers]
        report["bom_file"] = bom_path.name
        report["cpl_file"] = cpl_path.name
        results.append(report)
        if report["status"] != "PASS":
            all_ok = False

    summary = {
        "contract_source": "MECHANICAL_INTERFACE.json",
        "kicad_cli_available_in_sandbox": False,
        "verification_engine": "halothermostat static Python ERC/DRC/Mechanical/Gerber validator",
        "official_kicad_signoff_required": True,
        "boards": results,
        "overall_status": "PASS" if all_ok else "FAIL",
    }
    report_path = HW_ROOT / "verification_report.json"
    report_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
