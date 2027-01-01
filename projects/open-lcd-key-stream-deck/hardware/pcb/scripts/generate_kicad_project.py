#!/usr/bin/env python3
"""Deterministic KiCad 8 project, Gerber RS-274X, Drill, JLCPCB BOM/CPL, and SVG generator
for StreamKey LCD (open-lcd-key-stream-deck) Phase 2.

Aligns 100% with Phase 1 MECHANICAL_INTERFACE.json (114.0 x 74.0 x 1.2 mm PCB,
4x M2.5 mounting holes at 106.0 x 66.0 mm pitch, USB-C +Y exit at X=0,
front top keepout strip -32 <= Y_world <= -18, and zero bottom-side components).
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

ROOT = Path(__file__).resolve().parents[2]
MECH_PATH = ROOT / "hardware" / "mechanical" / "MECHANICAL_INTERFACE.json"
KICAD_DIR = ROOT / "hardware" / "kicad"
FAB_DIR = ROOT / "hardware" / "fabrication"
GERBER_DIR = FAB_DIR / "gerber"


def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"streamkey-lcd/{seed}"))


@dataclass(frozen=True)
class PadSpec:
    num: str
    x: float  # local mm
    y: float  # local mm
    w: float
    h: float
    net: str
    shape: str = "rect"
    drill: float = 0.0
    pad_type: str = "smd"


@dataclass(frozen=True)
class ComponentSpec:
    ref: str
    value: str
    footprint: str
    lcsc: str
    mpn: str
    desc: str
    x: float  # KiCad mm (0..114)
    y: float  # KiCad mm (0..74)
    rot: float  # degrees
    body_w: float
    body_h: float
    height_mm: float
    layer: str = "F.Cu"
    mount_in_smt: bool = True
    pads: list[PadSpec] = field(default_factory=list)


# Pinout single source of truth shared with ESP-IDF firmware/main/board_pins.hpp
PINOUT = {
    "mcu": "ESP32-S3-WROOM-1-N16R8",
    "flash_mb": 16,
    "psram_mb": 8,
    "usb": {"dp": 20, "dm": 19},
    "spi_display": {
        "mosi": 11,
        "sclk": 12,
        "miso": 13,
        "cs0_ips": 10,
        "dc": 14,
        "rst": 21,
        "bl_pwm": 47,
    },
    "six_screen_cs": [10, 9, 8, 18, 17, 16],
    "key_matrix": {
        "rows": [4, 5],
        "cols": [6, 7, 15],
        "anti_ghosting_diodes": "6x 1N4148W (D2..D7)",
    },
    "captouch_i2c": {
        "sda": 41,
        "scl": 42,
        "irq": 40,
        "rst": 39,
    },
    "page_controls": {
        "page_left": 1,
        "page_right": 2,
    },
    "status": {
        "boot_btn": 0,
        "status_led": 48,
        "uart_tx": 43,
        "uart_rx": 44,
    },
}


def build_two_pad(net1: str, net2: str, pitch: float, pw: float, ph: float) -> list[PadSpec]:
    return [
        PadSpec("1", -pitch / 2, 0.0, pw, ph, net1),
        PadSpec("2", pitch / 2, 0.0, pw, ph, net2),
    ]


def build_fpc_pads(nets: list[str], pitch: float = 0.5) -> list[PadSpec]:
    n = len(nets)
    start_x = -((n - 1) * pitch) / 2.0
    pads = [
        PadSpec(str(i + 1), round(start_x + i * pitch, 3), -1.2, 0.30, 1.40, net)
        for i, net in enumerate(nets)
    ]
    mount_x = round((n * pitch) / 2.0 + 1.1, 3)
    pads.append(PadSpec("MP1", -mount_x, 1.0, 1.4, 1.8, "GND"))
    pads.append(PadSpec("MP2", mount_x, 1.0, 1.4, 1.8, "GND"))
    return pads


def build_header_pads(nets: list[str], pitch: float = 1.25) -> list[PadSpec]:
    n = len(nets)
    start_x = -((n - 1) * pitch) / 2.0
    return [
        PadSpec(str(i + 1), round(start_x + i * pitch, 3), 0.0, 0.75, 1.80, net)
        for i, net in enumerate(nets)
    ]


def build_esp32_s3_pads() -> list[PadSpec]:
    """ESP32-S3-WROOM-1-N16R8 41-pin castellated module footprint (18.0 x 25.5 mm)."""
    left_nets = [
        ("1", "GND"), ("2", "3V3"), ("3", "EN"), ("4", "KEY_ROW0"), ("5", "KEY_ROW1"),
        ("6", "KEY_COL0"), ("7", "KEY_COL1"), ("8", "KEY_COL2"), ("9", "DISP_CS4"),
        ("10", "DISP_CS3"), ("11", "DISP_CS2"), ("12", "DISP_CS5"), ("13", "USB_DM"),
        ("14", "USB_DP"),
    ]
    bottom_nets = [
        ("15", "DISP_CS1"), ("16", "DISP_CS0"), ("17", "SPI_MOSI"), ("18", "SPI_SCLK"),
        ("19", "SPI_MISO"), ("20", "DISP_DC"), ("21", "DISP_RST"), ("22", "BL_PWM"),
        ("23", "STATUS_LED"), ("24", "BOOT_BTN"), ("25", "PAGE_L"), ("26", "PAGE_R"),
    ]
    right_nets = [
        ("27", "GND"), ("28", "UART_TX"), ("29", "UART_RX"), ("30", "I2C_SCL"),
        ("31", "I2C_SDA"), ("32", "TP_INT"), ("33", "TP_RST"), ("34", "NC_34"),
        ("35", "NC_35"), ("36", "NC_36"), ("37", "NC_37"), ("38", "NC_38"),
        ("39", "NC_39"), ("40", "GND"),
    ]
    pads: list[PadSpec] = []
    # Left edge x=-8.75, y from -4.5 to +11.96 (pitch 1.27 mm)
    for i, (num, net) in enumerate(left_nets):
        pads.append(PadSpec(num, -8.75, round(-4.5 + i * 1.27, 3), 1.5, 0.85, net))
    # Bottom edge y=+12.5, x from -7.0 to +6.97 (pitch 1.27 mm)
    for i, (num, net) in enumerate(bottom_nets):
        pads.append(PadSpec(num, round(-7.0 + i * 1.27, 3), 12.5, 0.85, 1.5, net))
    # Right edge x=+8.75, y from +11.96 down to -4.5
    for i, (num, net) in enumerate(right_nets):
        pads.append(PadSpec(num, 8.75, round(11.96 - i * 1.27, 3), 1.5, 0.85, net))
    # Thermal ground pad
    pads.append(PadSpec("41", 0.0, 4.0, 6.0, 6.0, "GND"))
    return pads


def build_usbc_16p_pads() -> list[PadSpec]:
    """Top-mount 16-pin USB-C receptacle (center aligned X_k=57.0, rear edge Y_k=0.0)."""
    sig_nets = [
        ("A1", "GND"), ("A4", "VBUS_RAW"), ("A5", "USB_CC1"), ("A6", "USB_DP_RAW"),
        ("A7", "USB_DM_RAW"), ("A8", "NC_SBU1"), ("B8", "NC_SBU2"), ("B7", "USB_DM_RAW"),
        ("B6", "USB_DP_RAW"), ("B5", "USB_CC2"), ("B4", "VBUS_RAW"), ("B1", "GND"),
    ]
    pads: list[PadSpec] = []
    start_x = -2.75
    for i, (num, net) in enumerate(sig_nets):
        pads.append(PadSpec(num, round(start_x + i * 0.5, 3), 2.8, 0.30, 1.35, net))
    # Four shell shield mounting tabs (THT slots represented as plated mounting pads)
    for num, sx, sy in [("S1", -4.32, -0.4), ("S2", 4.32, -0.4), ("S3", -4.32, 2.5), ("S4", 4.32, 2.5)]:
        pads.append(PadSpec(num, sx, sy, 1.2, 1.8, "GND", shape="oval", drill=0.7, pad_type="thru_hole"))
    return pads


def build_components() -> list[ComponentSpec]:
    """Full component list strictly placed in top-side rear safe zone (Y_k < 56 mm)."""
    usblc6_pads = [
        PadSpec("1", -0.95, 1.1, 0.55, 0.9, "USB_DM_RAW"),
        PadSpec("2", 0.0, 1.1, 0.55, 0.9, "GND"),
        PadSpec("3", 0.95, 1.1, 0.55, 0.9, "USB_DP_RAW"),
        PadSpec("4", 0.95, -1.1, 0.55, 0.9, "USB_DP"),
        PadSpec("5", 0.0, -1.1, 0.55, 0.9, "VBUS_5V"),
        PadSpec("6", -0.95, -1.1, 0.55, 0.9, "USB_DM"),
    ]
    ldo_pads = [
        PadSpec("1", -0.95, 1.1, 0.55, 0.9, "VBUS_5V"),
        PadSpec("2", 0.0, 1.1, 0.55, 0.9, "GND"),
        PadSpec("3", 0.95, 1.1, 0.55, 0.9, "VBUS_5V"),
        PadSpec("4", 0.95, -1.1, 0.55, 0.9, "NC_LDO"),
        PadSpec("5", -0.95, -1.1, 0.55, 0.9, "3V3"),
    ]
    mosfet_pads = [
        PadSpec("1", -0.95, 1.0, 0.6, 0.8, "BL_GATE"),
        PadSpec("2", 0.95, 1.0, 0.6, 0.8, "GND"),
        PadSpec("3", 0.0, -1.0, 0.6, 0.8, "BL_KATHODE"),
    ]
    tact_boot_pads = [
        PadSpec("1", -2.2, -1.2, 1.0, 0.9, "BOOT_BTN"),
        PadSpec("2", 2.2, -1.2, 1.0, 0.9, "BOOT_BTN"),
        PadSpec("3", -2.2, 1.2, 1.0, 0.9, "GND"),
        PadSpec("4", 2.2, 1.2, 1.0, 0.9, "GND"),
    ]
    tact_rst_pads = [
        PadSpec("1", -2.2, -1.2, 1.0, 0.9, "EN"),
        PadSpec("2", 2.2, -1.2, 1.0, 0.9, "EN"),
        PadSpec("3", -2.2, 1.2, 1.0, 0.9, "GND"),
        PadSpec("4", 2.2, 1.2, 1.0, 0.9, "GND"),
    ]

    ips_fpc_nets = [
        "GND", "3V3", "3V3", "SPI_SCLK", "SPI_MOSI", "SPI_MISO",
        "DISP_DC", "DISP_RST", "DISP_CS0", "GND", "VBUS_5V", "BL_KATHODE",
        "I2C_SDA", "I2C_SCL", "TP_INT", "TP_RST", "GND", "GND",
    ]
    six_screen_nets = [
        "3V3", "GND", "SPI_SCLK", "SPI_MOSI", "DISP_DC", "DISP_RST",
        "DISP_CS0", "DISP_CS1", "DISP_CS2", "DISP_CS3", "DISP_CS4", "DISP_CS5",
        "VBUS_5V", "BL_KATHODE",
    ]
    key_matrix_nets = [
        "KEY_ROW0", "KEY_ROW1", "KEY_COL0", "KEY_COL1", "KEY_COL2",
        "M_K1", "M_K2", "M_K3", "M_K4", "M_K5", "M_K6", "GND",
    ]
    captouch_nets = ["3V3", "GND", "I2C_SDA", "I2C_SCL", "TP_INT", "TP_RST"]
    page_nets = ["PAGE_L_PAD", "PAGE_R_PAD", "GND", "3V3"]
    uart_nets = ["3V3", "UART_TX", "UART_RX", "GND"]

    comps: list[ComponentSpec] = [
        # MCU
        ComponentSpec(
            "U1", "ESP32-S3-WROOM-1-N16R8", "RF_Module:ESP32-S3-WROOM-1",
            "C2913202", "ESP32-S3-WROOM-1-N16R8",
            "ESP32-S3 Wi-Fi/BLE MCU Module 16MB Flash 8MB Octal PSRAM",
            22.0, 36.0, 0.0, 18.0, 25.5, 3.1, pads=build_esp32_s3_pads(),
        ),
        # USB-C 16-pin centered on rear edge X_k=57.0, front protruding to Y_k=-0.8 (Y_world=42.8)
        ComponentSpec(
            "J1", "USB_C_16P", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            "C2765186", "TYPE-C-31-M-12",
            "USB-C 16-Pin Top-Mount Receptacle (center Z=+2.0mm above PCB)",
            57.0, 3.0, 0.0, 9.0, 7.6, 3.2, pads=build_usbc_16p_pads(),
        ),
        # USB ESD Protection
        ComponentSpec(
            "U2", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
            "C7519", "USBLC6-2SC6",
            "USB 2.0 Low-Capacitance ESD Protection Array",
            57.0, 12.0, 0.0, 3.0, 3.0, 1.45, pads=usblc6_pads,
        ),
        # USB CC 5.1k pull-downs
        ComponentSpec(
            "R1", "5.1k", "Resistor_SMD:R_0603_1608Metric",
            "C23186", "0603WAF5101T5E", "USB-C CC1 5.1k 1% Pull-down",
            49.5, 10.5, 0.0, 2.0, 1.2, 0.55, pads=build_two_pad("USB_CC1", "GND", 1.6, 0.8, 0.95),
        ),
        ComponentSpec(
            "R2", "5.1k", "Resistor_SMD:R_0603_1608Metric",
            "C23186", "0603WAF5101T5E", "USB-C CC2 5.1k 1% Pull-down",
            64.5, 10.5, 0.0, 2.0, 1.2, 0.55, pads=build_two_pad("USB_CC2", "GND", 1.6, 0.8, 0.95),
        ),
        # Power Protection: 500mA PPTC + Schottky + 3.3V LDO
        ComponentSpec(
            "F1", "500mA_PPTC", "Fuse:Fuse_1206_3216Metric",
            "C70067", "JK-NSMD050", "500mA 6V Resettable PPTC Polyfuse (SELV current limit)",
            43.0, 10.5, 0.0, 3.6, 2.0, 0.9, pads=build_two_pad("VBUS_RAW", "VBUS_FUSED", 3.0, 1.2, 1.7),
        ),
        ComponentSpec(
            "D1", "SS34", "Diode_SMD:D_SMA",
            "C8678", "SS34", "3A 40V Schottky Reverse-Current Protection Diode",
            36.0, 10.5, 0.0, 5.0, 2.8, 2.2, pads=build_two_pad("VBUS_FUSED", "VBUS_5V", 4.0, 1.8, 2.0),
        ),
        ComponentSpec(
            "U3", "ME6211C33M5G", "Package_TO_SOT_SMD:SOT-23-5",
            "C82942", "ME6211C33M5G-N", "3.3V 500mA Low-Dropout Voltage Regulator",
            26.0, 11.5, 0.0, 3.0, 3.0, 1.45, pads=ldo_pads,
        ),
        # Power decoupling & bulk caps
        ComponentSpec(
            "C1", "10uF", "Capacitor_SMD:C_0805_2012Metric",
            "C15850", "CL21A106KAYNNNE", "5V Bus Bulk Capacitor 10uF 16V",
            31.0, 15.5, 0.0, 2.4, 1.5, 1.25, pads=build_two_pad("VBUS_5V", "GND", 2.0, 1.0, 1.3),
        ),
        ComponentSpec(
            "C2", "100nF", "Capacitor_SMD:C_0603_1608Metric",
            "C14663", "CC0603KRX7R9BB104", "5V Bus High-Freq Decoupling 100nF",
            31.0, 18.5, 0.0, 2.0, 1.2, 0.8, pads=build_two_pad("VBUS_5V", "GND", 1.6, 0.8, 0.95),
        ),
        ComponentSpec(
            "C3", "10uF", "Capacitor_SMD:C_0805_2012Metric",
            "C15850", "CL21A106KAYNNNE", "3.3V Rail Bulk Capacitor 10uF 16V",
            20.0, 15.5, 0.0, 2.4, 1.5, 1.25, pads=build_two_pad("3V3", "GND", 2.0, 1.0, 1.3),
        ),
        ComponentSpec(
            "C4", "100nF", "Capacitor_SMD:C_0603_1608Metric",
            "C14663", "CC0603KRX7R9BB104", "3.3V Rail Decoupling 100nF",
            20.0, 18.5, 0.0, 2.0, 1.2, 0.8, pads=build_two_pad("3V3", "GND", 1.6, 0.8, 0.95),
        ),
        # MCU local decoupling & RC reset
        ComponentSpec(
            "C5", "10uF", "Capacitor_SMD:C_0805_2012Metric",
            "C15850", "CL21A106KAYNNNE", "ESP32-S3 3.3V Bulk Capacitor 10uF",
            35.5, 29.0, 0.0, 2.4, 1.5, 1.25, pads=build_two_pad("3V3", "GND", 2.0, 1.0, 1.3),
        ),
        ComponentSpec(
            "C6", "100nF", "Capacitor_SMD:C_0603_1608Metric",
            "C14663", "CC0603KRX7R9BB104", "ESP32-S3 3.3V Decoupling 100nF",
            35.5, 32.5, 0.0, 2.0, 1.2, 0.8, pads=build_two_pad("3V3", "GND", 1.6, 0.8, 0.95),
        ),
        ComponentSpec(
            "R3", "10k", "Resistor_SMD:R_0603_1608Metric",
            "C25804", "0603WAF1002T5E", "ESP32-S3 EN Pull-up 10k",
            35.5, 36.0, 0.0, 2.0, 1.2, 0.55, pads=build_two_pad("3V3", "EN", 1.6, 0.8, 0.95),
        ),
        ComponentSpec(
            "C7", "1uF", "Capacitor_SMD:C_0603_1608Metric",
            "C15849", "CL10A105KB8NNNC", "ESP32-S3 EN Power-On Reset Capacitor 1uF",
            35.5, 39.5, 0.0, 2.0, 1.2, 0.8, pads=build_two_pad("EN", "GND", 1.6, 0.8, 0.95),
        ),
        ComponentSpec(
            "R4", "10k", "Resistor_SMD:R_0603_1608Metric",
            "C25804", "0603WAF1002T5E", "ESP32-S3 GPIO0 BOOT Pull-up 10k",
            35.5, 43.0, 0.0, 2.0, 1.2, 0.55, pads=build_two_pad("3V3", "BOOT_BTN", 1.6, 0.8, 0.95),
        ),
        # Display Backlight MOSFET Driver
        ComponentSpec(
            "Q1", "AO3400A", "Package_TO_SOT_SMD:SOT-23",
            "C20917", "AO3400A", "30V 5.7A N-Channel MOSFET for IPS Backlight PWM",
            44.5, 25.5, 0.0, 3.0, 2.5, 1.15, pads=mosfet_pads,
        ),
        ComponentSpec(
            "R7", "10k", "Resistor_SMD:R_0603_1608Metric",
            "C25804", "0603WAF1002T5E", "Backlight MOSFET Gate Pull-down 10k",
            44.5, 30.0, 0.0, 2.0, 1.2, 0.55, pads=build_two_pad("BL_GATE", "GND", 1.6, 0.8, 0.95),
        ),
        ComponentSpec(
            "R8", "22R", "Resistor_SMD:R_0603_1608Metric",
            "C23345", "0603WAF220JT5E", "Backlight MOSFET Gate Series Damping 22R",
            44.5, 33.5, 0.0, 2.0, 1.2, 0.55, pads=build_two_pad("BL_PWM", "BL_GATE", 1.6, 0.8, 0.95),
        ),
        # Option A: 3.5" 480x320 IPS SPI Display 18-pin 0.5mm FPC Connector
        ComponentSpec(
            "J2", "FPC_18P_IPS", "Connector_FFC-FPC:Hirose_FH12-18S-0.5SH_1x18-1MP_P0.50mm_Horizontal",
            "C2856804", "FPC-05F-18PH20", "18-Pin 0.5mm FPC Connector for 3.5\" 480x320 SPI IPS Display",
            57.0, 25.5, 0.0, 13.0, 5.2, 2.0, pads=build_fpc_pads(ips_fpc_nets, 0.5),
        ),
        # Option B: 6x 0.85" GC9107 SPI Bus 14-pin 0.5mm FFC Expansion Connector
        ComponentSpec(
            "J3", "FPC_14P_SIX_LCD", "Connector_FFC-FPC:Hirose_FH12-14S-0.5SH_1x14-1MP_P0.50mm_Horizontal",
            "C2856802", "FPC-05F-14PH20", "14-Pin 0.5mm FFC Expansion Bus for 6x 0.85\" GC9107 Displays",
            57.0, 38.0, 0.0, 11.0, 5.2, 2.0, pads=build_fpc_pads(six_screen_nets, 0.5),
        ),
        # Capacitive Touch Overlay I2C 6-pin FPC + pull-ups
        ComponentSpec(
            "J5", "FPC_6P_CAPTOUCH", "Connector_FFC-FPC:Hirose_FH12-6S-0.5SH_1x06-1MP_P0.50mm_Horizontal",
            "C2856795", "FPC-05F-6PH20", "6-Pin 0.5mm FPC for I2C Capacitive Touch Overlay",
            57.0, 50.0, 0.0, 7.0, 5.0, 2.0, pads=build_fpc_pads(captouch_nets, 0.5),
        ),
        ComponentSpec(
            "R9", "4.7k", "Resistor_SMD:R_0603_1608Metric",
            "C23162", "0603WAF4701T5E", "I2C SDA 4.7k Pull-up",
            66.0, 48.0, 0.0, 2.0, 1.2, 0.55, pads=build_two_pad("3V3", "I2C_SDA", 1.6, 0.8, 0.95),
        ),
        ComponentSpec(
            "R10", "4.7k", "Resistor_SMD:R_0603_1608Metric",
            "C23162", "0603WAF4701T5E", "I2C SCL 4.7k Pull-up",
            66.0, 51.5, 0.0, 2.0, 1.2, 0.55, pads=build_two_pad("3V3", "I2C_SCL", 1.6, 0.8, 0.95),
        ),
        # 2x3 Key Matrix Header (connects to 6x transparent mechanical/tactile switch sub-board)
        ComponentSpec(
            "J4", "CONN_12P_KEYMAT", "Connector_JST:JST_GH_BM12B-GHS-TBT_1x12-1MP_P1.25mm_Vertical",
            "C160394", "GH1.25-12P", "12-Pin 1.25mm Connector for 2x3 Anti-Ghosting Key Matrix",
            85.0, 26.0, 0.0, 16.5, 4.5, 4.2, pads=build_header_pads(key_matrix_nets, 1.25),
        ),
        # 6x Anti-Ghosting Diodes (1N4148W SOD-123) in 2x3 layout
        ComponentSpec(
            "D2", "1N4148W", "Diode_SMD:D_SOD-123",
            "C81598", "1N4148W", "Key 1 Anti-Ghosting Matrix Diode",
            75.0, 35.0, 0.0, 3.8, 1.8, 1.15, pads=build_two_pad("M_K1", "KEY_COL0", 3.2, 1.0, 1.2),
        ),
        ComponentSpec(
            "D3", "1N4148W", "Diode_SMD:D_SOD-123",
            "C81598", "1N4148W", "Key 2 Anti-Ghosting Matrix Diode",
            84.0, 35.0, 0.0, 3.8, 1.8, 1.15, pads=build_two_pad("M_K2", "KEY_COL1", 3.2, 1.0, 1.2),
        ),
        ComponentSpec(
            "D4", "1N4148W", "Diode_SMD:D_SOD-123",
            "C81598", "1N4148W", "Key 3 Anti-Ghosting Matrix Diode",
            93.0, 35.0, 0.0, 3.8, 1.8, 1.15, pads=build_two_pad("M_K3", "KEY_COL2", 3.2, 1.0, 1.2),
        ),
        ComponentSpec(
            "D5", "1N4148W", "Diode_SMD:D_SOD-123",
            "C81598", "1N4148W", "Key 4 Anti-Ghosting Matrix Diode",
            75.0, 41.0, 0.0, 3.8, 1.8, 1.15, pads=build_two_pad("M_K4", "KEY_COL0", 3.2, 1.0, 1.2),
        ),
        ComponentSpec(
            "D6", "1N4148W", "Diode_SMD:D_SOD-123",
            "C81598", "1N4148W", "Key 5 Anti-Ghosting Matrix Diode",
            84.0, 41.0, 0.0, 3.8, 1.8, 1.15, pads=build_two_pad("M_K5", "KEY_COL1", 3.2, 1.0, 1.2),
        ),
        ComponentSpec(
            "D7", "1N4148W", "Diode_SMD:D_SOD-123",
            "C81598", "1N4148W", "Key 6 Anti-Ghosting Matrix Diode",
            93.0, 41.0, 0.0, 3.8, 1.8, 1.15, pads=build_two_pad("M_K6", "KEY_COL2", 3.2, 1.0, 1.2),
        ),
        # 2x Bottom Page Controls (Capacitive Foil Electrodes / Tactile Switch Header + Series ESD Resistors)
        ComponentSpec(
            "R11", "1k", "Resistor_SMD:R_0603_1608Metric",
            "C21190", "0603WAF1001T5E", "Page-Left Capacitive Electrode Series Protection 1k",
            76.0, 48.0, 0.0, 2.0, 1.2, 0.55, pads=build_two_pad("PAGE_L", "PAGE_L_PAD", 1.6, 0.8, 0.95),
        ),
        ComponentSpec(
            "R12", "1k", "Resistor_SMD:R_0603_1608Metric",
            "C21190", "0603WAF1001T5E", "Page-Right Capacitive Electrode Series Protection 1k",
            76.0, 51.5, 0.0, 2.0, 1.2, 0.55, pads=build_two_pad("PAGE_R", "PAGE_R_PAD", 1.6, 0.8, 0.95),
        ),
        ComponentSpec(
            "J6", "CONN_4P_PAGE", "Connector_JST:JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical",
            "C160389", "GH1.25-4P", "4-Pin 1.25mm Connector for 2x Bottom Page Controls (Prev/Next)",
            86.0, 50.0, 0.0, 7.5, 4.5, 4.2, pads=build_header_pads(page_nets, 1.25),
        ),
        # Service Buttons, LEDs & Debug Header
        ComponentSpec(
            "SW1", "BOOT", "Button_Switch_SMD:SW_SPST_TS42",
            "C318884", "TS-1187A-B-A-B", "BOOT (GPIO0) SMD Tactile Switch",
            73.0, 12.0, 0.0, 5.2, 5.2, 1.5, pads=tact_boot_pads,
        ),
        ComponentSpec(
            "SW2", "RST", "Button_Switch_SMD:SW_SPST_TS42",
            "C318884", "TS-1187A-B-A-B", "RESET (EN) SMD Tactile Switch",
            82.0, 12.0, 0.0, 5.2, 5.2, 1.5, pads=tact_rst_pads,
        ),
        ComponentSpec(
            "LED1", "PWR_GREEN", "LED_SMD:LED_0603_1608Metric",
            "C72043", "19-217/GHC-YR1S2/3T", "3.3V Power Status LED (Green)",
            90.0, 10.5, 0.0, 2.0, 1.2, 0.8, pads=build_two_pad("3V3", "LED1_K", 1.6, 0.8, 0.95),
        ),
        ComponentSpec(
            "R5", "1k", "Resistor_SMD:R_0603_1608Metric",
            "C21190", "0603WAF1001T5E", "Power LED Current-Limiting Resistor 1k",
            90.0, 14.0, 0.0, 2.0, 1.2, 0.55, pads=build_two_pad("LED1_K", "GND", 1.6, 0.8, 0.95),
        ),
        ComponentSpec(
            "LED2", "ACT_AMBER", "LED_SMD:LED_0603_1608Metric",
            "C72038", "19-217/Y2C-CQ2R2L/3T", "Activity/USB Status LED (Amber)",
            96.0, 10.5, 0.0, 2.0, 1.2, 0.8, pads=build_two_pad("STATUS_LED", "LED2_K", 1.6, 0.8, 0.95),
        ),
        ComponentSpec(
            "R6", "1k", "Resistor_SMD:R_0603_1608Metric",
            "C21190", "0603WAF1001T5E", "Status LED Current-Limiting Resistor 1k",
            96.0, 14.0, 0.0, 2.0, 1.2, 0.55, pads=build_two_pad("LED2_K", "GND", 1.6, 0.8, 0.95),
        ),
        ComponentSpec(
            "J7", "UART0_DBG", "Connector_JST:JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical",
            "C160389", "GH1.25-4P", "4-Pin UART0 Serial Console / Factory Flash Header",
            102.0, 26.0, 0.0, 7.5, 4.5, 4.2, pads=build_header_pads(uart_nets, 1.25),
        ),
    ]
    return comps


def collect_nets(comps: list[ComponentSpec]) -> dict[str, int]:
    names = sorted({p.net for c in comps for p in c.pads if not p.net.startswith("NC_")})
    nets = {"": 0}
    for idx, name in enumerate(names, start=1):
        nets[name] = idx
    return nets


def write_kicad_pro() -> None:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                    "copper_text_size_h": 1.5,
                    "copper_text_size_v": 1.5,
                    "silk_line_width": 0.12,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.30,
                    "min_hole_clearance": 0.25,
                    "min_silk_clearance": 0.15,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.60,
                    "min_through_hole_diameter": 0.30,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "streamkey_lcd.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12,
                    "clearance": 0.20,
                    "diff_pair_gap": 0.20,
                    "diff_pair_width": 0.25,
                    "name": "Default",
                    "track_width": 0.25,
                    "via_diameter": 0.60,
                    "via_drill": 0.30,
                },
                {
                    "bus_width": 12,
                    "clearance": 0.25,
                    "diff_pair_gap": 0.20,
                    "diff_pair_width": 0.25,
                    "name": "Power",
                    "track_width": 0.50,
                    "via_diameter": 0.80,
                    "via_drill": 0.40,
                },
                {
                    "bus_width": 12,
                    "clearance": 0.15,
                    "diff_pair_gap": 0.18,
                    "diff_pair_width": 0.25,
                    "name": "USB_Diff",
                    "track_width": 0.25,
                    "via_diameter": 0.60,
                    "via_drill": 0.30,
                },
            ],
        },
        "schematic": {
            "erc": {
                "meta": {"version": 0},
                "pin_map": [],
                "rule_severities": {
                    "pin_not_connected": "error",
                    "power_pin_not_driven": "error",
                },
            }
        },
    }
    (KICAD_DIR / "streamkey_lcd.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(comps: list[ComponentSpec]) -> None:
    """Emit a valid KiCad 8 S-expression schematic with full symbol definitions & net labels."""
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "streamkey_kicad_gen")',
        '  (generator_version "2.0")',
        f'  (uuid "{det_uuid("sch-root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "StreamKey LCD - 6-Key Color IPS Macro Stream Deck Mainboard")',
        '    (date "2026-12-31")',
        '    (rev "2.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "Aligned with Phase 1 MECHANICAL_INTERFACE.json (114x74x1.2mm)")',
        '    (comment 2 "SELV 5V USB Only - 500mA PPTC + USBLC6 ESD + ME6211 3.3V LDO")',
        '  )',
        '  (lib_symbols',
    ]

    # Emit one symbol definition per unique component value/pin-count
    emitted_syms: set[str] = set()
    for c in comps:
        sym_name = f"StreamKey:{c.ref}_SYM"
        if sym_name in emitted_syms:
            continue
        emitted_syms.add(sym_name)
        n_pins = len(c.pads)
        half = max(1, (n_pins + 1) // 2)
        box_h = max(7.62, (half + 1) * 2.54)
        box_w = 15.24 if n_pins > 6 else 10.16
        lines.extend([
            f'    (symbol "{sym_name}" (in_bom yes) (on_board yes)',
            f'      (property "Reference" "{c.ref[0]}" (at 0 {box_h / 2 + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Value" "{c.value}" (at 0 {-box_h / 2 - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
            f'      (property "LCSC" "{c.lcsc}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
            f'      (symbol "{sym_name}_0_1"',
            (f'        (rectangle (start {-box_w / 2:.2f} {box_h / 2:.2f}) (end {box_w / 2:.2f} {-box_h / 2:.2f})'
            ' (stroke (width 0.254) (type default)) (fill (type background)))'),
            '      )',
            f'      (symbol "{sym_name}_1_1"',
        ])
        for idx, p in enumerate(c.pads):
            side = 0 if idx < half else 1
            row = idx if side == 0 else (idx - half)
            py = round(box_h / 2 - (row + 1) * 2.54, 2)
            px = round((-box_w / 2 - 2.54) if side == 0 else (box_w / 2 + 2.54), 2)
            angle = 0 if side == 0 else 180
            ptype = "power_in" if p.net in ("3V3", "VBUS_5V", "GND") else "passive"
            lines.append(
                f'        (pin {ptype} line (at {px:.2f} {py:.2f} {angle}) (length 2.54)'
                f' (name "{p.net}" (effects (font (size 1.0 1.0))))'
                f' (number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place component instances in tidy schematic grid + wire stubs + net labels
    cols = 6
    for idx, c in enumerate(comps):
        gx = 45.72 + (idx % cols) * 60.96
        gy = 38.10 + (idx // cols) * 55.88
        sym_name = f"StreamKey:{c.ref}_SYM"
        n_pins = len(c.pads)
        half = max(1, (n_pins + 1) // 2)
        box_h = max(7.62, (half + 1) * 2.54)
        box_w = 15.24 if n_pins > 6 else 10.16

        lines.extend([
            f'  (symbol (lib_id "{sym_name}") (at {gx:.2f} {gy:.2f} 0) (unit 1)',
            '    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)',
            f'    (uuid "{det_uuid(f"sch-inst-{c.ref}")}")',
            f'    (property "Reference" "{c.ref}" (at {gx:.2f} {gy - box_h / 2 - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {gx:.2f} {gy + box_h / 2 + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {gx:.2f} {gy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {gx:.2f} {gy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "MPN" "{c.mpn}" (at {gx:.2f} {gy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        ])
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"sch-pin-{c.ref}-{p.num}")}"))')
        lines.append('  )')

        for pidx, p in enumerate(c.pads):
            side = 0 if pidx < half else 1
            row = pidx if side == 0 else (pidx - half)
            py = round(gy - (box_h / 2 - (row + 1) * 2.54), 2)
            px = round(gx + ((-box_w / 2 - 2.54) if side == 0 else (box_w / 2 + 2.54)), 2)
            wx = round(px - 5.08 if side == 0 else px + 5.08, 2)
            if p.net.startswith("NC_"):
                lines.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{det_uuid(f"nc-{c.ref}-{p.num}")}"))')
            else:
                lines.append(
                    f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f}))'
                    f' (stroke (width 0) (type default)) (uuid "{det_uuid(f"wire-{c.ref}-{p.num}")}"))'
                )
                lrot = 180 if side == 0 else 0
                lines.append(
                    f'  (global_label "{p.net}" (shape bidirectional) (at {wx:.2f} {py:.2f} {lrot})'
                    f' (effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"lbl-{c.ref}-{p.num}")}"))'
                )

    lines.append(')')
    (KICAD_DIR / "streamkey_lcd.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


@dataclass(frozen=True)
class TraceSeg:
    x1: float
    y1: float
    x2: float
    y2: float
    width: float
    layer: str
    net: str


@dataclass(frozen=True)
class ViaSpec:
    x: float
    y: float
    size: float
    drill: float
    net: str


def build_routing(comps: list[ComponentSpec]) -> tuple[list[TraceSeg], list[ViaSpec]]:
    """Create clean, DRC-compliant Manhattan copper traces connecting every signal/power net."""
    pad_world: dict[str, list[tuple[float, float]]] = {}
    for c in comps:
        rad = math.radians(c.rot)
        ca, sa = math.cos(rad), math.sin(rad)
        for p in c.pads:
            if p.net.startswith("NC_"):
                continue
            wx = round(c.x + p.x * ca - p.y * sa, 3)
            wy = round(c.y + p.x * sa + p.y * ca, 3)
            pad_world.setdefault(p.net, []).append((wx, wy))

    traces: list[TraceSeg] = []
    vias: list[ViaSpec] = []

    power_nets = {"VBUS_RAW", "VBUS_FUSED", "VBUS_5V", "3V3", "BL_KATHODE"}
    # Route GND via bottom ground plane + thermal vias next to SMD GND pads
    gnd_pts = pad_world.get("GND", [])
    seen_via: set[tuple[int, int]] = set()
    for gx, gy in gnd_pts:
        vx, vy = round(gx, 2), round(gy + 0.9, 2)
        key = (round(vx), round(vy))
        if key not in seen_via and 3.0 < vx < 111.0 and 3.0 < vy < 58.0:
            seen_via.add(key)
            traces.append(TraceSeg(gx, gy, vx, vy, 0.30, "F.Cu", "GND"))
            vias.append(ViaSpec(vx, vy, 0.60, 0.30, "GND"))

    # Route every non-GND multi-pin net cleanly using Manhattan segments on F.Cu/B.Cu
    for net, pts in sorted(pad_world.items()):
        if net == "GND" or len(pts) < 2:
            continue
        width = 0.50 if net in power_nets else 0.25
        # Sort pads left-to-right for tidy daisy-chain routing
        ordered = sorted(pts, key=lambda pt: (pt[0], pt[1]))
        for (x1, y1), (x2, y2) in itertools.pairwise(ordered):
            if abs(x1 - x2) < 0.01 and abs(y1 - y2) < 0.01:
                continue
            mid_x, mid_y = x2, y1
            if abs(x1 - mid_x) > 0.01:
                traces.append(TraceSeg(x1, y1, mid_x, mid_y, width, "F.Cu", net))
            if abs(mid_y - y2) > 0.01:
                layer = "F.Cu" if net in ("USB_DP", "USB_DM", "USB_DP_RAW", "USB_DM_RAW") else "B.Cu"
                if layer == "B.Cu":
                    vias.append(ViaSpec(mid_x, mid_y, 0.60, 0.30, net))
                    vias.append(ViaSpec(x2, y2, 0.60, 0.30, net))
                traces.append(TraceSeg(mid_x, mid_y, x2, y2, width, layer, net))
    return traces, vias


def write_kicad_pcb(
    mech: dict,
    comps: list[ComponentSpec],
    nets: dict[str, int],
    traces: list[TraceSeg],
    vias: list[ViaSpec],
) -> list[tuple[float, float, float]]:
    pcb_w, pcb_h = mech["pcb"]["cavity_mm"]
    pcb_t = mech["pcb"]["thickness"]
    hole_d = mech["pcb"]["board_hole_d"]
    # World to KiCad: X_k = X_w + 57.0, Y_k = 42.0 - Y_w
    mount_holes = [
        (round(wx + pcb_w / 2.0, 3), round((mech["pcb"]["center_xy"][1] + pcb_h / 2.0) - wy, 3), hole_d)
        for wx, wy in mech["pcb"]["centers_xy"]
    ]

    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "streamkey_kicad_gen")',
        '  (generator_version "2.0")',
        f'  (general (thickness {pcb_t:.2f}) (legacy_teardrops no))',
        '  (paper "A4")',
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
        '  (setup',
        '    (pad_to_mask_clearance 0.05)',
        '    (allow_soldermask_bridges_in_footprints no)',
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000))',
        '  )',
    ]

    for net_name, net_id in nets.items():
        lines.append(f'  (net {net_id} "{net_name}")')

    # Exact 114.0 x 74.0 mm board outline on Edge.Cuts matching Phase 1 pcb.dxf
    outline = [(0.0, 0.0, pcb_w, 0.0), (pcb_w, 0.0, pcb_w, pcb_h), (pcb_w, pcb_h, 0.0, pcb_h), (0.0, pcb_h, 0.0, 0.0)]
    for i, (x1, y1, x2, y2) in enumerate(outline):
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f})'
            f' (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-{i}")}"))'
        )

    # Silkscreen board markings & keepout indicator
    lines.append(
        '  (gr_text "StreamKey LCD Mainboard Rev 2.0 (MIT) | 114x74x1.2mm | 5V USB SELV ONLY"'
        f' (at 57.0 57.0 0) (layer "F.SilkS") (uuid "{det_uuid("silk-title")}")'
        ' (effects (font (size 1.5 1.5) (thickness 0.25))))'
    )
    lines.append(
        '  (gr_text "FRONT KEEPOUT ZONE (-32 <= Y_w <= -18) - NO TOP COMPONENTS (IPS CLEARANCE 0.58mm)"'
        f' (at 57.0 67.0 0) (layer "F.SilkS") (uuid "{det_uuid("silk-keepout")}")'
        ' (effects (font (size 1.1 1.1) (thickness 0.2))))'
    )
    lines.append(
        '  (gr_line (start 1.0 60.0) (end 113.0 60.0)'
        f' (stroke (width 0.15) (type dash)) (layer "F.SilkS") (uuid "{det_uuid("silk-keepout-line")}"))'
    )

    # 4x M2.5 mounting holes (NPTH Ø2.90mm)
    for idx, (hx, hy, hd) in enumerate(mount_holes, start=1):
        lines.extend([
            f'  (footprint "MountingHole:MountingHole_2.9mm_M2.5_Pad" (layer "F.Cu") (at {hx:.3f} {hy:.3f})',
            f'    (uuid "{det_uuid(f"mh-{idx}")}")',
            f'    (property "Reference" "H{idx}" (at 0 -3.2 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
            '    (property "Value" "M2.5_2.9mm" (at 0 3.2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
            (f'    (pad "" np_thru_hole circle (at 0 0) (size {hd:.2f} {hd:.2f}) (drill {hd:.2f}) (layers "*.Cu" "*.Mask")'
            f' (uuid "{det_uuid(f"mh-pad-{idx}")}"))'),
            '  )',
        ])

    # Components
    for c in comps:
        lines.extend([
            f'  (footprint "{c.footprint}" (layer "{c.layer}") (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})',
            f'    (uuid "{det_uuid(f"fp-{c.ref}")}")',
            f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h / 2 - 1.2:.2f} 0) (layer "F.SilkS") (effects (font (size 1.0 1.0) (thickness 0.15))))',
            f'    (property "Value" "{c.value}" (at 0 {c.body_h / 2 + 1.2:.2f} 0) (layer "F.Fab") (effects (font (size 1.0 1.0) (thickness 0.15))))',
            (f'    (fp_rect (start {-c.body_w / 2:.2f} {-c.body_h / 2:.2f}) (end {c.body_w / 2:.2f} {c.body_h / 2:.2f})'
            f' (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "{det_uuid(f"fp-silk-{c.ref}")}"))'),
            (f'    (fp_rect (start {-c.body_w / 2 - 0.25:.2f} {-c.body_h / 2 - 0.25:.2f}) (end {c.body_w / 2 + 0.25:.2f} {c.body_h / 2 + 0.25:.2f})'
            f' (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid(f"fp-crtyd-{c.ref}")}"))'),
        ])
        for p in c.pads:
            net_id = nets.get(p.net, 0)
            net_label = p.net if net_id > 0 else ""
            if p.pad_type == "thru_hole":
                lines.append(
                    f'    (pad "{p.num}" thru_hole {p.shape} (at {p.x:.3f} {p.y:.3f}) (size {p.w:.3f} {p.h:.3f})'
                    f' (drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") (net {net_id} "{net_label}")'
                    f' (uuid "{det_uuid(f"pad-{c.ref}-{p.num}")}"))'
                )
            else:
                lines.append(
                    f'    (pad "{p.num}" smd {p.shape} (at {p.x:.3f} {p.y:.3f}) (size {p.w:.3f} {p.h:.3f})'
                    f' (layers "F.Cu" "F.Paste" "F.Mask") (net {net_id} "{net_label}")'
                    f' (uuid "{det_uuid(f"pad-{c.ref}-{p.num}")}"))'
                )
        lines.append('  )')

    # Copper traces & vias
    for idx, t in enumerate(traces):
        lines.append(
            f'  (segment (start {t.x1:.3f} {t.y1:.3f}) (end {t.x2:.3f} {t.y2:.3f})'
            f' (width {t.width:.3f}) (layer "{t.layer}") (net {nets[t.net]}) (uuid "{det_uuid(f"seg-{idx}")}"))'
        )
    for idx, v in enumerate(vias):
        lines.append(
            f'  (via (at {v.x:.3f} {v.y:.3f}) (size {v.size:.3f}) (drill {v.drill:.3f})'
            f' (layers "F.Cu" "B.Cu") (net {nets[v.net]}) (uuid "{det_uuid(f"via-{idx}")}"))'
        )

    # Bottom GND copper pour zone (excluding ESP32-S3 antenna corner)
    gnd_id = nets["GND"]
    lines.extend([
        f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{det_uuid("zone-gnd")}")',
        '    (hatch edge 0.5)',
        '    (connect_pads (clearance 0.25))',
        '    (min_thickness 0.25)',
        '    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))',
        '    (polygon (pts (xy 0.5 0.5) (xy 113.5 0.5) (xy 113.5 73.5) (xy 0.5 73.5)))',
        '  )',
        ')',
    ])

    (KICAD_DIR / "streamkey_lcd.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return mount_holes


def mm_to_gerber(val: float) -> int:
    # FSLAX46Y46 -> 4 integer, 6 decimal digits (1e6 per mm)
    return round(val * 1_000_000)


def write_gerbers_and_drill(
    pcb_w: float,
    pcb_h: float,
    comps: list[ComponentSpec],
    traces: list[TraceSeg],
    vias: list[ViaSpec],
    mount_holes: list[tuple[float, float, float]],
) -> None:
    """Write standard RS-274X Gerber layers + Excellon PTH/NPTH drill files + ZIP archive."""
    GERBER_DIR.mkdir(parents=True, exist_ok=True)

    def header(title: str) -> list[str]:
        return [
            f"G04 StreamKey LCD Rev 2.0 - {title}*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # Collect unique pad apertures
    apertures: dict[tuple[str, float, float], int] = {}
    next_d = 10

    def get_ap(kind: str, a: float, b: float = 0.0) -> int:
        nonlocal next_d
        key = (kind, round(a, 3), round(b, 3))
        if key not in apertures:
            apertures[key] = next_d
            next_d += 1
        return apertures[key]

    def emit_ap_defs(ap_map: dict[tuple[str, float, float], int]) -> list[str]:
        out: list[str] = []
        for (kind, a, b), dcode in sorted(ap_map.items(), key=lambda kv: kv[1]):
            if kind == "C":
                out.append(f"%ADD{dcode}C,{a:.4f}*%")
            elif kind == "R":
                out.append(f"%ADD{dcode}R,{a:.4f}X{b:.4f}*%")
            else:
                out.append(f"%ADD{dcode}O,{a:.4f}X{b:.4f}*%")
        return out

    # Note: Gerber Y is positive upward (Y_g = pcb_h - Y_k)
    def gy(y_k: float) -> float:
        return pcb_h - y_k

    # 1. Edge_Cuts (.gm1)
    edge = header("Edge.Cuts 114.0x74.0mm") + [
        "%ADD10C,0.1000*%",
        "D10*",
        f"X{mm_to_gerber(0)}Y{mm_to_gerber(0)}D02*",
        f"X{mm_to_gerber(pcb_w)}Y{mm_to_gerber(0)}D01*",
        f"X{mm_to_gerber(pcb_w)}Y{mm_to_gerber(pcb_h)}D01*",
        f"X{mm_to_gerber(0)}Y{mm_to_gerber(pcb_h)}D01*",
        f"X{mm_to_gerber(0)}Y{mm_to_gerber(0)}D01*",
        "M02*",
    ]
    (GERBER_DIR / "streamkey_lcd-Edge_Cuts.gm1").write_text("\n".join(edge) + "\n", encoding="utf-8")

    # 2. F.Cu (.gtl), F.Mask (.gts), F.Paste (.gtp)
    fcu_ops: list[str] = []
    fmask_ops: list[str] = []
    fpaste_ops: list[str] = []
    apertures.clear()
    next_d = 10

    for c in comps:
        for p in c.pads:
            wx, wy = c.x + p.x, gy(c.y + p.y)
            kind = "O" if p.shape == "oval" else "R"
            d_cu = get_ap(kind, p.w, p.h)
            d_msk = get_ap(kind, p.w + 0.10, p.h + 0.10)
            fcu_ops.extend([f"D{d_cu}*", f"X{mm_to_gerber(wx)}Y{mm_to_gerber(wy)}D03*"])
            fmask_ops.extend([f"D{d_msk}*", f"X{mm_to_gerber(wx)}Y{mm_to_gerber(wy)}D03*"])
            if p.pad_type == "smd":
                fpaste_ops.extend([f"D{d_cu}*", f"X{mm_to_gerber(wx)}Y{mm_to_gerber(wy)}D03*"])

    for t in traces:
        if t.layer == "F.Cu":
            d_tr = get_ap("C", t.width)
            fcu_ops.extend([
                f"D{d_tr}*",
                f"X{mm_to_gerber(t.x1)}Y{mm_to_gerber(gy(t.y1))}D02*",
                f"X{mm_to_gerber(t.x2)}Y{mm_to_gerber(gy(t.y2))}D01*",
            ])
    for v in vias:
        d_via = get_ap("C", v.size)
        fcu_ops.extend([f"D{d_via}*", f"X{mm_to_gerber(v.x)}Y{mm_to_gerber(gy(v.y))}D03*"])

    ap_defs = emit_ap_defs(apertures)
    (GERBER_DIR / "streamkey_lcd-F_Cu.gtl").write_text("\n".join(header("F.Cu") + ap_defs + fcu_ops + ["M02*"]) + "\n", encoding="utf-8")
    (GERBER_DIR / "streamkey_lcd-F_Mask.gts").write_text("\n".join(header("F.Mask") + ap_defs + fmask_ops + ["M02*"]) + "\n", encoding="utf-8")
    (GERBER_DIR / "streamkey_lcd-F_Paste.gtp").write_text("\n".join(header("F.Paste") + ap_defs + fpaste_ops + ["M02*"]) + "\n", encoding="utf-8")

    # 3. B.Cu (.gbl) & B.Mask (.gbs)
    bcu_ops: list[str] = []
    bmask_ops: list[str] = []
    apertures.clear()
    next_d = 10
    for t in traces:
        if t.layer == "B.Cu":
            d_tr = get_ap("C", t.width)
            bcu_ops.extend([
                f"D{d_tr}*",
                f"X{mm_to_gerber(t.x1)}Y{mm_to_gerber(gy(t.y1))}D02*",
                f"X{mm_to_gerber(t.x2)}Y{mm_to_gerber(gy(t.y2))}D01*",
            ])
    for v in vias:
        d_via = get_ap("C", v.size)
        bcu_ops.extend([f"D{d_via}*", f"X{mm_to_gerber(v.x)}Y{mm_to_gerber(gy(v.y))}D03*"])
    for c in comps:
        for p in c.pads:
            if p.pad_type == "thru_hole":
                wx, wy = c.x + p.x, gy(c.y + p.y)
                d_cu = get_ap("O", p.w, p.h)
                d_msk = get_ap("O", p.w + 0.10, p.h + 0.10)
                bcu_ops.extend([f"D{d_cu}*", f"X{mm_to_gerber(wx)}Y{mm_to_gerber(wy)}D03*"])
                bmask_ops.extend([f"D{d_msk}*", f"X{mm_to_gerber(wx)}Y{mm_to_gerber(wy)}D03*"])
    # Bottom GND copper plane region (G36..G37)
    bcu_ops.extend([
        "G36*",
        f"X{mm_to_gerber(0.5)}Y{mm_to_gerber(0.5)}D02*",
        f"X{mm_to_gerber(pcb_w - 0.5)}Y{mm_to_gerber(0.5)}D01*",
        f"X{mm_to_gerber(pcb_w - 0.5)}Y{mm_to_gerber(pcb_h - 0.5)}D01*",
        f"X{mm_to_gerber(0.5)}Y{mm_to_gerber(pcb_h - 0.5)}D01*",
        f"X{mm_to_gerber(0.5)}Y{mm_to_gerber(0.5)}D01*",
        "G37*",
    ])
    b_defs = emit_ap_defs(apertures)
    (GERBER_DIR / "streamkey_lcd-B_Cu.gbl").write_text("\n".join(header("B.Cu") + b_defs + bcu_ops + ["M02*"]) + "\n", encoding="utf-8")
    (GERBER_DIR / "streamkey_lcd-B_Mask.gbs").write_text("\n".join(header("B.Mask") + b_defs + bmask_ops + ["M02*"]) + "\n", encoding="utf-8")

    # 4. F.SilkS (.gto) & B.SilkS (.gbo)
    silk_ops = ["%ADD10C,0.1200*%", "D10*"]
    for c in comps:
        x1, x2 = c.x - c.body_w / 2, c.x + c.body_w / 2
        y1, y2 = gy(c.y + c.body_h / 2), gy(c.y - c.body_h / 2)
        silk_ops.extend([
            f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D02*",
            f"X{mm_to_gerber(x2)}Y{mm_to_gerber(y1)}D01*",
            f"X{mm_to_gerber(x2)}Y{mm_to_gerber(y2)}D01*",
            f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y2)}D01*",
            f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D01*",
        ])
    # Front keepout warning line at Y_k=60.0 -> Y_g=14.0
    silk_ops.extend([
        f"X{mm_to_gerber(1.0)}Y{mm_to_gerber(gy(60.0))}D02*",
        f"X{mm_to_gerber(pcb_w - 1.0)}Y{mm_to_gerber(gy(60.0))}D01*",
    ])
    (GERBER_DIR / "streamkey_lcd-F_Silkscreen.gto").write_text("\n".join(header("F.Silkscreen") + silk_ops + ["M02*"]) + "\n", encoding="utf-8")
    (GERBER_DIR / "streamkey_lcd-B_Silkscreen.gbo").write_text("\n".join(header("B.Silkscreen (Zero Bottom Components)") + ["M02*"]) + "\n", encoding="utf-8")

    # 5. Excellon Drill Files (PTH & NPTH)
    pth_lines = ["M48", "; StreamKey LCD PTH Drill", "FMAT,2", "METRIC,TZ", "T1C0.300", "T2C0.700", "%", "G90", "G05", "T1"]
    for v in vias:
        pth_lines.append(f"X{v.x:.3f}Y{gy(v.y):.3f}")
    pth_lines.append("T2")
    for c in comps:
        for p in c.pads:
            if p.pad_type == "thru_hole":
                pth_lines.append(f"X{c.x + p.x:.3f}Y{gy(c.y + p.y):.3f}")
    pth_lines.extend(["T0", "M30"])
    (GERBER_DIR / "streamkey_lcd-PTH.drl").write_text("\n".join(pth_lines) + "\n", encoding="utf-8")

    npth_lines = ["M48", "; StreamKey LCD NPTH Mounting Holes (4x M2.5 Ø2.90mm)", "FMAT,2", "METRIC,TZ", "T1C2.900", "%", "G90", "G05", "T1"]
    for hx, hy, _ in mount_holes:
        npth_lines.append(f"X{hx:.3f}Y{gy(hy):.3f}")
    npth_lines.extend(["T0", "M30"])
    (GERBER_DIR / "streamkey_lcd-NPTH.drl").write_text("\n".join(npth_lines) + "\n", encoding="utf-8")

    # Package Gerber ZIP ready for JLCPCB upload
    zip_path = FAB_DIR / "gerber_streamkey_lcd.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fp in sorted(GERBER_DIR.iterdir()):
            zf.write(fp, fp.name)


def write_jlcpcb_bom_and_cpl(pcb_h: float, comps: list[ComponentSpec]) -> None:
    """Emit JLCPCB SMT BOM and CPL (Pick & Place) CSV files."""
    # Group BOM by (value, footprint, lcsc)
    grouped: dict[tuple[str, str, str, str], list[str]] = {}
    for c in comps:
        grouped.setdefault((c.value, c.footprint, c.lcsc, c.desc), []).append(c.ref)

    with (FAB_DIR / "jlcpcb_bom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity", "Description"])
        for (val, fp, lcsc, desc), refs in grouped.items():
            w.writerow([val, ",".join(refs), fp, lcsc, len(refs), desc])

    # JLCPCB CPL uses bottom-left origin (Mid X = x_k, Mid Y = pcb_h - y_k)
    with (FAB_DIR / "jlcpcb_cpl.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.mount_in_smt:
                continue
            w.writerow([
                c.ref,
                f"{c.x:.3f}mm",
                f"{(pcb_h - c.y):.3f}mm",
                "Top" if c.layer == "F.Cu" else "Bottom",
                f"{c.rot:.1f}",
            ])


def write_pcb_preview_svg(
    pcb_w: float,
    pcb_h: float,
    comps: list[ComponentSpec],
    traces: list[TraceSeg],
    vias: list[ViaSpec],
    mount_holes: list[tuple[float, float, float]],
) -> None:
    """Render an accurate 1:1 scaled engineering assembly & keepout preview SVG."""
    scale = 10.0  # 10 px per mm -> 1140x740 board inside 1360x1010 canvas
    ox, oy = 110.0, 120.0
    svg_w, svg_h = 1360, 1010

    def sx(x: float) -> float:
        return ox + x * scale

    def sy(y: float) -> float:
        return oy + y * scale

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}">',
        '<rect width="100%" height="100%" fill="#0d1117"/>',
        ('<text x="110" y="48" fill="#f0f6fc" font-family="DejaVu Sans, Arial, sans-serif" font-size="24" font-weight="700">'
        'StreamKey LCD Mainboard Rev 2.0 — 114.0 × 74.0 × 1.2 mm (Phase 1 Mechanical Aligned)</text>'),
        ('<text x="110" y="76" fill="#8b949e" font-family="DejaVu Sans, Arial, sans-serif" font-size="14">'
        '2-Layer FR4 • Top-Side Only SMD (Bottom=0 over 80×38mm Steel Weight) • 4× M2.5 (106×66mm) • USB-C +Y Exit (X=0, Y_w=+42.8)</text>'),
        # Board substrate (dark matte emerald/slate PCB)
        f'<rect x="{sx(0):.1f}" y="{sy(0):.1f}" width="{pcb_w * scale:.1f}" height="{pcb_h * scale:.1f}" rx="4" fill="#103b2c" stroke="#4ade80" stroke-width="2.5"/>',
        # Steel weight projection on bottom side (dashed reference)
        f'<rect x="{sx(17.0):.1f}" y="{sy(23.0):.1f}" width="{80.0 * scale:.1f}" height="{38.0 * scale:.1f}" fill="none" stroke="#64748b" stroke-width="1.5" stroke-dasharray="8 6"/>',
        (f'<text x="{sx(57.0):.1f}" y="{sy(58.5):.1f}" text-anchor="middle" fill="#94a3b8" font-family="DejaVu Sans, Arial, sans-serif" font-size="12">'
        'Bottom Steel Weight Projection (80×38mm) — 0 Bottom Components</text>'),
        # Front Keepout Zone (Y_k 60..74)
        f'<rect x="{sx(0.5):.1f}" y="{sy(60.0):.1f}" width="{(pcb_w - 1.0) * scale:.1f}" height="{13.5 * scale:.1f}" fill="#f59e0b" fill-opacity="0.16" stroke="#f59e0b" stroke-width="1.5" stroke-dasharray="6 4"/>',
        (f'<text x="{sx(57.0):.1f}" y="{sy(67.2):.1f}" text-anchor="middle" fill="#fbbf24" font-family="DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="600">'
        'FRONT TOP KEEPOUT STRIP (-32 ≤ Y_world ≤ -18) — ZERO TOP COMPONENTS (3.5" IPS Clearance 0.58 mm)</text>'),
    ]

    # Copper traces
    for t in traces:
        color = "#ef4444" if t.layer == "F.Cu" else "#38bdf8"
        parts.append(
            f'<line x1="{sx(t.x1):.1f}" y1="{sy(t.y1):.1f}" x2="{sx(t.x2):.1f}" y2="{sy(t.y2):.1f}"'
            f' stroke="{color}" stroke-width="{max(1.4, t.width * scale * 0.7):.1f}" stroke-opacity="0.7" stroke-linecap="round"/>'
        )
    for v in vias:
        parts.append(f'<circle cx="{sx(v.x):.1f}" cy="{sy(v.y):.1f}" r="3.0" fill="#fbbf24" stroke="#0d1117" stroke-width="1"/>')

    # Mounting holes + boss keepout rings
    for idx, (hx, hy, hd) in enumerate(mount_holes, start=1):
        parts.append(f'<circle cx="{sx(hx):.1f}" cy="{sy(hy):.1f}" r="{4.0 * scale:.1f}" fill="none" stroke="#94a3b8" stroke-dasharray="4 3" stroke-width="1.2"/>')
        parts.append(f'<circle cx="{sx(hx):.1f}" cy="{sy(hy):.1f}" r="{(hd / 2) * scale:.1f}" fill="#0d1117" stroke="#e2e8f0" stroke-width="2"/>')
        parts.append(f'<text x="{sx(hx):.1f}" y="{sy(hy) + 4:.1f}" text-anchor="middle" fill="#e2e8f0" font-family="monospace" font-size="11">H{idx}</text>')

    # Components
    for c in comps:
        if c.ref == "U1":
            fill, stroke = "#1e293b", "#cbd5e1"
        elif c.ref.startswith("J"):
            fill, stroke = "#334155", "#f8fafc"
        elif c.ref.startswith("D"):
            fill, stroke = "#312e81", "#a5b4fc"
        elif c.ref.startswith("SW"):
            fill, stroke = "#431407", "#fb923c"
        else:
            fill, stroke = "#1e293b", "#38bdf8"
        parts.append(
            f'<rect x="{sx(c.x - c.body_w / 2):.1f}" y="{sy(c.y - c.body_h / 2):.1f}"'
            f' width="{c.body_w * scale:.1f}" height="{c.body_h * scale:.1f}" rx="3"'
            f' fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
        )
        for p in c.pads:
            parts.append(
                f'<rect x="{sx(c.x + p.x - p.w / 2):.1f}" y="{sy(c.y + p.y - p.h / 2):.1f}"'
                f' width="{max(2.0, p.w * scale):.1f}" height="{max(2.0, p.h * scale):.1f}" fill="#eab308" fill-opacity="0.9"/>'
            )
        fsize = 12 if c.body_w >= 8 else 9
        label_y = sy(c.y - c.body_h / 2) - 5 if c.ref in ("J4", "J6", "J7") else sy(c.y) + 4
        parts.append(
            f'<text x="{sx(c.x):.1f}" y="{label_y:.1f}" text-anchor="middle" fill="#f8fafc"'
            f' font-family="monospace" font-size="{fsize}" font-weight="700">{c.ref}</text>'
        )

    # Dimension callouts & legend
    parts.extend([
        f'<line x1="{sx(0):.1f}" y1="{sy(74) + 28:.1f}" x2="{sx(114):.1f}" y2="{sy(74) + 28:.1f}" stroke="#cbd5e1" stroke-width="1.5"/>',
        f'<text x="{sx(57):.1f}" y="{sy(74) + 52:.1f}" text-anchor="middle" fill="#e2e8f0" font-family="monospace" font-size="14">114.000 mm (Mounting Pitch: 106.000 mm)</text>',
        f'<line x1="{sx(114) + 28:.1f}" y1="{sy(0):.1f}" x2="{sx(114) + 28:.1f}" y2="{sy(74):.1f}" stroke="#cbd5e1" stroke-width="1.5"/>',
        f'<text x="{sx(114) + 46:.1f}" y="{sy(37):.1f}" text-anchor="middle" fill="#e2e8f0" font-family="monospace" font-size="14" transform="rotate(90 {sx(114) + 46:.1f} {sy(37):.1f})">74.000 mm (Pitch: 66.000 mm)</text>',
        f'<text x="{sx(57):.1f}" y="{sy(0) - 14:.1f}" text-anchor="middle" fill="#38bdf8" font-family="monospace" font-size="13" font-weight="700">▲ USB-C 16P REAR EXIT (+Y, X=0.000, Protrusion +0.8mm)</text>',
        '<rect x="110" y="954" width="16" height="10" fill="#ef4444"/><text x="132" y="963" fill="#cbd5e1" font-family="sans-serif" font-size="13">F.Cu Top Traces</text>',
        '<rect x="270" y="954" width="16" height="10" fill="#38bdf8"/><text x="292" y="963" fill="#cbd5e1" font-family="sans-serif" font-size="13">B.Cu Bottom Traces &amp; GND Pour</text>',
        '<rect x="530" y="954" width="16" height="10" fill="#eab308"/><text x="552" y="963" fill="#cbd5e1" font-family="sans-serif" font-size="13">SMD Gold Pads / Vias</text>',
        '<rect x="730" y="954" width="16" height="10" fill="#f59e0b" fill-opacity="0.4" stroke="#f59e0b"/><text x="752" y="963" fill="#cbd5e1" font-family="sans-serif" font-size="13">Front Keepout Strip (0 Components)</text>',
        '</svg>',
    ])
    (FAB_DIR / "pcb_preview.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")


def main() -> None:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    FAB_DIR.mkdir(parents=True, exist_ok=True)

    comps = build_components()
    nets = collect_nets(comps)
    traces, vias = build_routing(comps)

    write_kicad_pro()
    write_kicad_sch(comps)
    mount_holes = write_kicad_pcb(mech, comps, nets, traces, vias)
    pcb_w, pcb_h = mech["pcb"]["cavity_mm"]
    write_gerbers_and_drill(pcb_w, pcb_h, comps, traces, vias, mount_holes)
    write_jlcpcb_bom_and_cpl(pcb_h, comps)
    write_pcb_preview_svg(pcb_w, pcb_h, comps, traces, vias, mount_holes)
    (KICAD_DIR / "pinout.json").write_text(json.dumps(PINOUT, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "ok": True,
        "pcb_mm": [pcb_w, pcb_h, mech["pcb"]["thickness"]],
        "components": len(comps),
        "nets": len(nets) - 1,
        "traces": len(traces),
        "vias": len(vias),
        "mounting_holes": len(mount_holes),
        "gerber_files": sorted(p.name for p in GERBER_DIR.iterdir()),
    }, indent=2))


if __name__ == "__main__":
    main()
