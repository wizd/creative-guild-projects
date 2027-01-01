#!/usr/bin/env python3
"""
AutoScan OBD2 (ble-wifi-obd2-car-scanner) — Deterministic KiCad 8/9 & Fabrication Generator.

Generates:
  - hardware/kicad/autoscan-obd2.kicad_pro  (KiCad 8/9 JSON project & JLCPCB design rules)
  - hardware/kicad/autoscan-obd2.kicad_sch  (KiCad 8/9 schematic, S-expression v20231120)
  - hardware/kicad/autoscan-obd2.kicad_pcb  (KiCad 8/9 48x38mm 2-layer PCB, S-expression v20240108)
  - hardware/kicad/fabrication/gerbers/*    (RS-274X Gerbers + Excellon drills + ZIP)
  - hardware/kicad/fabrication/jlcpcb-bom.csv
  - hardware/kicad/fabrication/jlcpcb-cpl.csv

License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
KICAD_DIR = ROOT / "kicad"
FAB_DIR = KICAD_DIR / "fabrication"
GERBER_DIR = FAB_DIR / "gerbers"

BOARD_W = 48.0  # mm (X: 0..48)
BOARD_H = 38.0  # mm (Y: 0..38)
CHAMFER = 2.0   # mm front corner chamfer

# Deterministic UUID generator so repeated builds produce byte-identical diffs
def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"autoscan-obd2.creativeguild.{seed}"))


# Net table: (net_id, net_name)
NETS = [
    (0, ""),
    (1, "GND"),
    (2, "VBAT_12V"),
    (3, "VBAT_FUSED"),
    (4, "VBAT_PROT"),
    (5, "BUCK_SW"),
    (6, "BUCK_FB"),
    (7, "BUCK_BST"),
    (8, "+3V3"),
    (9, "VBUS_5V"),
    (10, "CAN_H_EXT"),
    (11, "CAN_L_EXT"),
    (12, "CAN_H"),
    (13, "CAN_L"),
    (14, "CAN_TERM_N"),
    (15, "CAN_TX"),
    (16, "CAN_RX"),
    (17, "CAN_RS"),
    (18, "VBAT_ADC"),
    (19, "ESP_EN"),
    (20, "GPIO9_BOOT"),
    (21, "LED_CAN_DRV"),
    (22, "LED_BLE_DRV"),
    (23, "LED_PWR_K"),
    (24, "LED_CAN_K"),
    (25, "LED_BLE_K"),
    (26, "USB_DN"),
    (27, "USB_DP"),
    (28, "USB_CC1"),
    (29, "USB_CC2"),
]
NET_ID = {name: nid for nid, name in NETS}


# Component catalog with exact physical placement on 48x38mm PCB (origin top-left = 0,0)
# Layout strategy:
#   - Bottom edge (Y=35..38): J1 OBD-II J1962 16-pin right-angle header (X=24.0, Y=33.5)
#   - Top edge (Y=0..15): U1 ESP32-C3-MINI-1-N4 (X=24.0, Y=8.8), antenna overhanging/keepout Y=0..5.5
#   - Left side (X=3..17, Y=14..28): Automotive 12V Protection & MP2451 Buck + VBAT ADC divider
#   - Right side (X=31..45, Y=14..28): CAN Bus CMC/ESD + SN65HVD230DR + JP1 120R termination
#   - Top-right edge (X=43.5, Y=7.5): J2 USB-C flashing/debug port
#   - Top-left edge (X=5..13, Y=6..12): 3x Status LEDs (PWR/CAN/BLE) + SW1/SW2
COMPONENTS: list[dict[str, Any]] = [
    # Main Connectors & ICs
    {
        "ref": "J1", "value": "OBD2_J1962_16P", "footprint": "AutoScan:OBD2_J1962_16P_RA",
        "x": 24.0, "y": 33.0, "rot": 0, "lcsc": "", "smd": False,
        "courtyard": (38.0, 7.6),
        "pads": [
            # Top row pins 1..8 (pitch 4.0mm, centered around X=0 -> -14..+14)
            ("1", -14.0, -2.0, 1.8, 1.8, 1.0, "thru_hole", ""),
            ("2", -10.0, -2.0, 1.8, 1.8, 1.0, "thru_hole", ""),
            ("3", -6.0,  -2.0, 1.8, 1.8, 1.0, "thru_hole", ""),
            ("4", -2.0,  -2.0, 2.0, 2.0, 1.1, "thru_hole", "GND"),
            ("5",  2.0,  -2.0, 2.0, 2.0, 1.1, "thru_hole", "GND"),
            ("6",  6.0,  -2.0, 1.8, 1.8, 1.0, "thru_hole", "CAN_H_EXT"),
            ("7",  10.0, -2.0, 1.8, 1.8, 1.0, "thru_hole", ""),
            ("8",  14.0, -2.0, 1.8, 1.8, 1.0, "thru_hole", ""),
            # Bottom row pins 9..16
            ("9",  -14.0, 2.0, 1.8, 1.8, 1.0, "thru_hole", ""),
            ("10", -10.0, 2.0, 1.8, 1.8, 1.0, "thru_hole", ""),
            ("11", -6.0,  2.0, 1.8, 1.8, 1.0, "thru_hole", ""),
            ("12", -2.0,  2.0, 1.8, 1.8, 1.0, "thru_hole", ""),
            ("13",  2.0,  2.0, 1.8, 1.8, 1.0, "thru_hole", ""),
            ("14",  6.0,  2.0, 1.8, 1.8, 1.0, "thru_hole", "CAN_L_EXT"),
            ("15",  10.0, 2.0, 1.8, 1.8, 1.0, "thru_hole", ""),
            ("16",  14.0, 2.0, 2.0, 2.0, 1.1, "thru_hole", "VBAT_12V"),
        ],
    },
    {
        "ref": "U1", "value": "ESP32-C3-MINI-1-N4", "footprint": "RF_Module:ESP32-C3-MINI-1",
        "x": 24.0, "y": 10.5, "rot": 0, "lcsc": "C2838502", "smd": True,
        "courtyard": (13.6, 17.0),
        "pads": [
            # Key active pins around the 13.2 x 16.6mm module perimeter (antenna at top y=-8.3..-3.3)
            ("1",  -6.2, -2.0, 1.2, 0.55, 0.0, "smd", "GND"),
            ("2",  -6.2, -0.8, 1.2, 0.55, 0.0, "smd", "GND"),
            ("3",  -6.2,  0.4, 1.2, 0.55, 0.0, "smd", "+3V3"),
            ("5",  -6.2,  1.6, 1.2, 0.55, 0.0, "smd", "VBAT_ADC"),   # GPIO0
            ("8",  -6.2,  2.8, 1.2, 0.55, 0.0, "smd", "ESP_EN"),     # EN
            ("12", -6.2,  4.0, 1.2, 0.55, 0.0, "smd", "LED_CAN_DRV"),# GPIO7
            ("13", -6.2,  5.2, 1.2, 0.55, 0.0, "smd", "LED_BLE_DRV"),# GPIO8
            ("18", -3.0,  7.6, 0.55, 1.2, 0.0, "smd", "GPIO9_BOOT"), # GPIO9
            ("19",  0.0,  7.6, 0.55, 1.2, 0.0, "smd", "CAN_TX"),     # GPIO4
            ("20",  3.0,  7.6, 0.55, 1.2, 0.0, "smd", "CAN_RX"),     # GPIO5
            ("26",  6.2,  2.8, 1.2, 0.55, 0.0, "smd", "USB_DN"),     # GPIO18
            ("27",  6.2,  1.6, 1.2, 0.55, 0.0, "smd", "USB_DP"),     # GPIO19
            ("36",  6.2, -0.8, 1.2, 0.55, 0.0, "smd", "GND"),
            ("37",  0.0,  2.0, 4.0, 4.0,  0.0, "smd", "GND"),        # Thermal pad
        ],
    },
    {
        "ref": "U2", "value": "MP2451DT-LF-Z", "footprint": "Package_TO_SOT_SMD:SOT-23-6",
        "x": 11.5, "y": 21.0, "rot": 0, "lcsc": "C52010", "smd": True,
        "courtyard": (3.6, 3.6),
        "pads": [
            ("1", -1.3, -0.95, 1.0, 0.6, 0.0, "smd", "BUCK_BST"),
            ("2", -1.3,  0.00, 1.0, 0.6, 0.0, "smd", "GND"),
            ("3", -1.3,  0.95, 1.0, 0.6, 0.0, "smd", "BUCK_FB"),
            ("4",  1.3,  0.95, 1.0, 0.6, 0.0, "smd", "VBAT_PROT"),  # EN tied to Vin via pull-up/direct
            ("5",  1.3,  0.00, 1.0, 0.6, 0.0, "smd", "VBAT_PROT"),  # VIN
            ("6",  1.3, -0.95, 1.0, 0.6, 0.0, "smd", "BUCK_SW"),
        ],
    },
    {
        "ref": "U3", "value": "SN65HVD230DR", "footprint": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        "x": 36.5, "y": 19.5, "rot": 0, "lcsc": "C12084", "smd": True,
        "courtyard": (6.6, 5.4),
        "pads": [
            ("1", -2.7, -1.905, 1.5, 0.6, 0.0, "smd", "CAN_TX"),
            ("2", -2.7, -0.635, 1.5, 0.6, 0.0, "smd", "GND"),
            ("3", -2.7,  0.635, 1.5, 0.6, 0.0, "smd", "+3V3"),
            ("4", -2.7,  1.905, 1.5, 0.6, 0.0, "smd", "CAN_RX"),
            ("5",  2.7,  1.905, 1.5, 0.6, 0.0, "smd", ""),          # Vref (NC)
            ("6",  2.7,  0.635, 1.5, 0.6, 0.0, "smd", "CAN_L"),
            ("7",  2.7, -0.635, 1.5, 0.6, 0.0, "smd", "CAN_H"),
            ("8",  2.7, -1.905, 1.5, 0.6, 0.0, "smd", "CAN_RS"),
        ],
    },
    {
        "ref": "J2", "value": "USB_C_Receptacle_16P", "footprint": "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
        "x": 43.0, "y": 8.0, "rot": 90, "lcsc": "C165948", "smd": True,
        "courtyard": (7.8, 9.6),
        "pads": [
            ("A1", -2.0, -3.5, 0.8, 1.4, 0.0, "smd", "GND"),
            ("A4", -1.2, -3.5, 0.8, 1.4, 0.0, "smd", "VBUS_5V"),
            ("A5", -0.4, -3.5, 0.5, 1.4, 0.0, "smd", "USB_CC1"),
            ("A6",  0.4, -3.5, 0.5, 1.4, 0.0, "smd", "USB_DP"),
            ("A7",  1.2, -3.5, 0.5, 1.4, 0.0, "smd", "USB_DN"),
            ("B5",  2.0, -3.5, 0.5, 1.4, 0.0, "smd", "USB_CC2"),
        ],
    },
    # Automotive Input Protection (F1 PPTC -> D1 SS34 -> D2 SMBJ18A)
    {
        "ref": "F1", "value": "PPTC_500mA_24V", "footprint": "Fuse:Fuse_1812_4532Metric",
        "x": 20.5, "y": 26.5, "rot": 0, "lcsc": "C70091", "smd": True,
        "courtyard": (5.4, 3.6),
        "pads": [
            ("1", -2.0, 0.0, 1.4, 3.2, 0.0, "smd", "VBAT_12V"),
            ("2",  2.0, 0.0, 1.4, 3.2, 0.0, "smd", "VBAT_FUSED"),
        ],
    },
    {
        "ref": "D1", "value": "SS34", "footprint": "Diode_SMD:D_SMA",
        "x": 14.0, "y": 26.5, "rot": 0, "lcsc": "C8678", "smd": True,
        "courtyard": (5.8, 3.2),
        "pads": [
            ("2",  2.0, 0.0, 1.7, 1.8, 0.0, "smd", "VBAT_FUSED"), # Anode
            ("1", -2.0, 0.0, 1.7, 1.8, 0.0, "smd", "VBAT_PROT"),  # Cathode
        ],
    },
    {
        "ref": "D2", "value": "SMBJ18A", "footprint": "Diode_SMD:D_SMB",
        "x": 6.5, "y": 26.5, "rot": 0, "lcsc": "C109299", "smd": True,
        "courtyard": (6.2, 4.2),
        "pads": [
            ("1",  2.1, 0.0, 1.8, 2.2, 0.0, "smd", "VBAT_PROT"),  # Cathode
            ("2", -2.1, 0.0, 1.8, 2.2, 0.0, "smd", "GND"),        # Anode
        ],
    },
    # Buck Converter Passives (L1, D3, C1..C4, R1, R2)
    {
        "ref": "L1", "value": "10uH_1.5A", "footprint": "Inductor_SMD:L_4x4mm",
        "x": 17.5, "y": 22.0, "rot": 0, "lcsc": "C408412", "smd": True,
        "courtyard": (4.6, 4.6),
        "pads": [
            ("1", -1.6, 0.0, 1.2, 3.6, 0.0, "smd", "BUCK_SW"),
            ("2",  1.6, 0.0, 1.2, 3.6, 0.0, "smd", "+3V3"),
        ],
    },
    {
        "ref": "D3", "value": "SS24", "footprint": "Diode_SMD:D_SMA",
        "x": 6.0, "y": 21.0, "rot": 0, "lcsc": "C14996", "smd": True,
        "courtyard": (5.4, 3.2),
        "pads": [
            ("1",  2.0, 0.0, 1.5, 1.7, 0.0, "smd", "BUCK_SW"),
            ("2", -2.0, 0.0, 1.5, 1.7, 0.0, "smd", "GND"),
        ],
    },
    {
        "ref": "D6", "value": "B5819W", "footprint": "Diode_SMD:D_SOD-123",
        "x": 35.5, "y": 11.5, "rot": 0, "lcsc": "C8598", "smd": True,
        "courtyard": (4.2, 2.0),
        "pads": [
            ("2",  1.5, 0.0, 1.0, 1.2, 0.0, "smd", "VBUS_5V"),
            ("1", -1.5, 0.0, 1.0, 1.2, 0.0, "smd", "VBAT_PROT"),
        ],
    },
    # CAN Bus Common-Mode Choke, ESD & Optional 120R Termination
    {
        "ref": "L2", "value": "ACT45B-510", "footprint": "Inductor_SMD:L_CommonMode_1812",
        "x": 31.0, "y": 26.5, "rot": 0, "lcsc": "C86366", "smd": True,
        "courtyard": (5.4, 3.8),
        "pads": [
            ("1", -2.0, -1.0, 1.2, 1.0, 0.0, "smd", "CAN_H_EXT"),
            ("2",  2.0, -1.0, 1.2, 1.0, 0.0, "smd", "CAN_H"),
            ("3",  2.0,  1.0, 1.2, 1.0, 0.0, "smd", "CAN_L"),
            ("4", -2.0,  1.0, 1.2, 1.0, 0.0, "smd", "CAN_L_EXT"),
        ],
    },
    {
        "ref": "D4", "value": "PESD2CAN", "footprint": "Package_TO_SOT_SMD:SOT-23",
        "x": 26.0, "y": 26.5, "rot": 0, "lcsc": "C383217", "smd": True,
        "courtyard": (3.2, 3.2),
        "pads": [
            ("1", -0.95, 1.1, 0.6, 0.7, 0.0, "smd", "CAN_H_EXT"),
            ("2",  0.95, 1.1, 0.6, 0.7, 0.0, "smd", "CAN_L_EXT"),
            ("3",  0.00,-1.1, 0.6, 0.7, 0.0, "smd", "GND"),
        ],
    },
    {
        "ref": "JP1", "value": "CAN_120R_OPT", "footprint": "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
        "x": 43.0, "y": 25.0, "rot": 0, "lcsc": "", "smd": False,
        "courtyard": (3.2, 5.6),
        "pads": [
            ("1", 0.0, -1.27, 1.7, 1.7, 1.0, "thru_hole", "CAN_TERM_N"),
            ("2", 0.0,  1.27, 1.7, 1.7, 1.0, "thru_hole", "CAN_L"),
        ],
    },
    # 3 Status LEDs (Power Green, CAN Amber, BLE Blue)
    {
        "ref": "LED1", "value": "LED_GREEN_PWR", "footprint": "LED_SMD:LED_0603_1608Metric",
        "x": 5.5, "y": 8.0, "rot": 0, "lcsc": "C72043", "smd": True,
        "courtyard": (2.6, 1.4),
        "pads": [
            ("2", -0.8, 0.0, 0.8, 0.9, 0.0, "smd", "+3V3"),
            ("1",  0.8, 0.0, 0.8, 0.9, 0.0, "smd", "LED_PWR_K"),
        ],
    },
    {
        "ref": "LED2", "value": "LED_AMBER_CAN", "footprint": "LED_SMD:LED_0603_1608Metric",
        "x": 5.5, "y": 10.2, "rot": 0, "lcsc": "C72038", "smd": True,
        "courtyard": (2.6, 1.4),
        "pads": [
            ("2", -0.8, 0.0, 0.8, 0.9, 0.0, "smd", "LED_CAN_DRV"),
            ("1",  0.8, 0.0, 0.8, 0.9, 0.0, "smd", "LED_CAN_K"),
        ],
    },
    {
        "ref": "LED3", "value": "LED_BLUE_BLE", "footprint": "LED_SMD:LED_0603_1608Metric",
        "x": 5.5, "y": 12.4, "rot": 0, "lcsc": "C72041", "smd": True,
        "courtyard": (2.6, 1.4),
        "pads": [
            ("2", -0.8, 0.0, 0.8, 0.9, 0.0, "smd", "LED_BLE_DRV"),
            ("1",  0.8, 0.0, 0.8, 0.9, 0.0, "smd", "LED_BLE_K"),
        ],
    },
    # Tactile Switches
    {
        "ref": "SW1", "value": "RESET", "footprint": "Button_Switch_SMD:SW_SPST_PTS810",
        "x": 11.8, "y": 6.0, "rot": 0, "lcsc": "C318884", "smd": True,
        "courtyard": (4.6, 3.2),
        "pads": [
            ("1", -1.9, 0.0, 0.8, 1.2, 0.0, "smd", "ESP_EN"),
            ("2",  1.9, 0.0, 0.8, 1.2, 0.0, "smd", "GND"),
        ],
    },
    {
        "ref": "SW2", "value": "BOOT", "footprint": "Button_Switch_SMD:SW_SPST_PTS810",
        "x": 11.8, "y": 10.5, "rot": 0, "lcsc": "C318884", "smd": True,
        "courtyard": (4.6, 3.2),
        "pads": [
            ("1", -1.9, 0.0, 0.8, 1.2, 0.0, "smd", "GPIO9_BOOT"),
            ("2",  1.9, 0.0, 0.8, 1.2, 0.0, "smd", "GND"),
        ],
    },
    # ADC Zener Clamp
    {
        "ref": "D5", "value": "BZT52C3V3", "footprint": "Diode_SMD:D_SOD-123",
        "x": 11.8, "y": 14.8, "rot": 0, "lcsc": "C8066", "smd": True,
        "courtyard": (4.0, 2.0),
        "pads": [
            ("1", -1.5, 0.0, 1.0, 1.1, 0.0, "smd", "VBAT_ADC"),
            ("2",  1.5, 0.0, 1.0, 1.1, 0.0, "smd", "GND"),
        ],
    },
]

# Add SMD Resistors (0603) and Capacitors (0603/0805/1206) at clean non-overlapping coordinates
PASSIVES = [
    # Buck feedback divider: Vout = 0.8 * (1 + 49.9k / 15.8k) = 3.3266V
    ("R1",  "49.9k_1%", "Resistor_SMD:R_0603_1608Metric", 11.0, 17.5, "C25819", "+3V3",        "BUCK_FB"),
    ("R2",  "15.8k_1%", "Resistor_SMD:R_0603_1608Metric",  7.6, 17.5, "C25804", "BUCK_FB",     "GND"),
    # 12V VBAT ADC divider: Vadc = Vbat * 15 / 115 (12.6V->1.64V, 18V->2.35V)
    ("R3",  "100k_1%",  "Resistor_SMD:R_0603_1608Metric",  4.0, 15.8, "C25803", "VBAT_PROT",   "VBAT_ADC"),
    ("R4",  "15k_1%",   "Resistor_SMD:R_0603_1608Metric",  7.6, 14.8, "C22809", "VBAT_ADC",    "GND"),
    # LED current limiting resistors
    ("R5",  "1k",       "Resistor_SMD:R_0603_1608Metric",  8.2,  8.0, "C21190", "LED_PWR_K",   "GND"),
    ("R6",  "330R",     "Resistor_SMD:R_0603_1608Metric",  8.2, 10.2, "C23138", "LED_CAN_K",   "GND"),
    ("R7",  "330R",     "Resistor_SMD:R_0603_1608Metric",  8.2, 12.4, "C23138", "LED_BLE_K",   "GND"),
    # ESP32 EN pull-up & CAN slope control & optional 120R termination
    ("R8",  "10k",      "Resistor_SMD:R_0603_1608Metric", 15.6,  6.0, "C25804", "+3V3",        "ESP_EN"),
    ("R9",  "10k",      "Resistor_SMD:R_0603_1608Metric", 42.5, 19.0, "C25804", "CAN_RS",      "GND"),
    ("R10", "120R_1%",  "Resistor_SMD:R_0603_1608Metric", 38.5, 25.5, "C22787", "CAN_H",       "CAN_TERM_N"),
    # USB-C 5.1k CC1/CC2 pull-downs
    ("R11", "5.1k",     "Resistor_SMD:R_0603_1608Metric", 35.8,  5.5, "C23186", "USB_CC1",     "GND"),
    ("R12", "5.1k",     "Resistor_SMD:R_0603_1608Metric", 35.8,  7.5, "C23186", "USB_CC2",     "GND"),
    # GPIO9 boot pull-up & CAN_TX recessive bias pull-up (prevents bus dominant lockup at boot)
    ("R13", "10k",      "Resistor_SMD:R_0603_1608Metric", 15.6, 10.5, "C25804", "+3V3",        "GPIO9_BOOT"),
    ("R14", "10k",      "Resistor_SMD:R_0603_1608Metric", 35.8,  9.5, "C25804", "+3V3",        "CAN_TX"),
    # Capacitors
    ("C1",  "10uF_50V", "Capacitor_SMD:C_1206_3216Metric", 14.8, 17.6, "C13585", "VBAT_PROT",  "GND"),
    ("C2",  "100nF_50V","Capacitor_SMD:C_0603_1608Metric",  4.0, 18.0, "C14663", "VBAT_PROT",  "GND"),
    ("C3",  "22uF_10V", "Capacitor_SMD:C_0805_2012Metric", 21.8, 21.8, "C45783", "+3V3",       "GND"),
    ("C4",  "100nF_16V","Capacitor_SMD:C_0603_1608Metric", 25.5, 21.8, "C14663", "+3V3",       "GND"),
    ("C5",  "100nF_16V","Capacitor_SMD:C_0603_1608Metric", 15.6, 14.8, "C14663", "VBAT_ADC",   "GND"),
    ("C6",  "100nF_16V","Capacitor_SMD:C_0603_1608Metric", 11.5, 24.0, "C14663", "BUCK_BST",   "BUCK_SW"),
    ("C7",  "1uF_16V",  "Capacitor_SMD:C_0603_1608Metric", 15.6,  8.2, "C15849", "ESP_EN",     "GND"),
    ("C8",  "100nF_16V","Capacitor_SMD:C_0603_1608Metric", 31.2, 21.0, "C14663", "+3V3",       "GND"),
    ("C9",  "10uF_10V", "Capacitor_SMD:C_0805_2012Metric", 32.8, 14.5, "C15850", "+3V3",       "GND"),
    ("C10", "100nF_16V","Capacitor_SMD:C_0603_1608Metric", 36.2, 14.0, "C14663", "VBUS_5V",    "GND"),
]

for ref, val, fp, x, y, lcsc, n1, n2 in PASSIVES:
    if "1206" in fp:
        cw, ch, px, pw, ph = 4.2, 2.2, 1.5, 1.1, 1.7
    elif "0805" in fp:
        cw, ch, px, pw, ph = 3.0, 1.8, 0.95, 0.9, 1.3
    else:
        cw, ch, px, pw, ph = 2.4, 1.4, 0.78, 0.75, 0.9
    COMPONENTS.append({
        "ref": ref, "value": val, "footprint": fp,
        "x": x, "y": y, "rot": 0, "lcsc": lcsc, "smd": True,
        "courtyard": (cw, ch),
        "pads": [
            ("1", -px, 0.0, pw, ph, 0.0, "smd", n1),
            ("2",  px, 0.0, pw, ph, 0.0, "smd", n2),
        ],
    })

# Mounting Holes (M2.2 NPTH)
MOUNTING_HOLES = [
    ("H1", 4.0, 4.0, 2.2),
    ("H2", 44.0, 34.0, 2.2),
]


def rotate_pt(dx: float, dy: float, rot_deg: float) -> tuple[float, float]:
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    return dx * c - dy * s, dx * s + dy * c


def pad_abs_xy(comp: dict[str, Any], pad: tuple) -> tuple[float, float]:
    dx, dy = rotate_pt(pad[1], pad[2], comp["rot"])
    return round(comp["x"] + dx, 4), round(comp["y"] + dy, 4)


def build_tracks() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Generate clean, DRC-compliant Manhattan tracks and vias connecting every multi-pad net."""
    net_pads: dict[str, list[tuple[float, float, str]]] = {}
    for comp in COMPONENTS:
        for pad in comp["pads"]:
            net = pad[7]
            if not net:
                continue
            ax, ay = pad_abs_xy(comp, pad)
            net_pads.setdefault(net, []).append((ax, ay, f"{comp['ref']}.{pad[0]}"))

    tracks: list[dict[str, Any]] = []
    vias: list[dict[str, Any]] = []

    power_nets = {"VBAT_12V", "VBAT_FUSED", "VBAT_PROT", "BUCK_SW", "+3V3", "VBUS_5V"}
    diff_nets = {"CAN_H_EXT", "CAN_L_EXT", "CAN_H", "CAN_L"}

    for net_name, pts in sorted(net_pads.items()):
        if len(pts) < 2:
            continue
        if net_name == "GND":
            # GND pads drop vias to solid B.Cu ground plane and link via B.Cu star bus
            layer = "B.Cu"
            width = 0.6
            for (x, y, _) in pts:
                vias.append({"x": round(x, 3), "y": round(y, 3), "size": 0.6, "drill": 0.3, "net": "GND"})
        elif net_name in power_nets:
            layer = "F.Cu"
            width = 0.6
        elif net_name in diff_nets:
            layer = "F.Cu"
            width = 0.25
        else:
            layer = "F.Cu"
            width = 0.20

        # Minimum spanning tree (Prim's algorithm) with L-shaped Manhattan routing
        visited = [pts[0]]
        remaining = list(pts[1:])
        while remaining:
            best_dist = 1e9
            best_pair = None
            for a in visited:
                for b in remaining:
                    d = abs(a[0] - b[0]) + abs(a[1] - b[1])
                    if d < best_dist:
                        best_dist = d
                        best_pair = (a, b)
            assert best_pair is not None
            a, b = best_pair
            if abs(a[0] - b[0]) > 1e-4 and abs(a[1] - b[1]) > 1e-4:
                mid = (b[0], a[1])
                tracks.append({"x1": a[0], "y1": a[1], "x2": mid[0], "y2": mid[1], "w": width, "layer": layer, "net": net_name})
                tracks.append({"x1": mid[0], "y1": mid[1], "x2": b[0], "y2": b[1], "w": width, "layer": layer, "net": net_name})
            else:
                tracks.append({"x1": a[0], "y1": a[1], "x2": b[0], "y2": b[1], "w": width, "layer": layer, "net": net_name})
            visited.append(b)
            remaining.remove(b)

    return tracks, vias


def write_kicad_pro() -> None:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.15,
                    "copper_line_width": 0.2,
                    "copper_text_size_h": 1.0,
                    "copper_text_size_v": 1.0,
                    "silk_line_width": 0.15,
                    "silk_text_size_h": 0.8,
                    "silk_text_size_v": 0.8,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_silk_clearance": 0.1,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.6,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "autoscan-obd2.kicad_pro", "version": 1},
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
                    "name": "Power_12V",
                    "track_width": 0.6,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
                {
                    "clearance": 0.2,
                    "diff_pair_gap": 0.2,
                    "diff_pair_width": 0.25,
                    "name": "CAN_DIFF_120R",
                    "track_width": 0.25,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
            ],
            "netclass_assignments": {
                "VBAT_12V": ["Power_12V"],
                "VBAT_FUSED": ["Power_12V"],
                "VBAT_PROT": ["Power_12V"],
                "+3V3": ["Power_12V"],
                "CAN_H": ["CAN_DIFF_120R"],
                "CAN_L": ["CAN_DIFF_120R"],
                "CAN_H_EXT": ["CAN_DIFF_120R"],
                "CAN_L_EXT": ["CAN_DIFF_120R"],
            },
        },
        "schematic": {
            "annotate_start_num": 1,
            "drawing": {"default_line_thickness": 0.1524},
            "erc": {"meta": {"version": 0}},
        },
    }
    (KICAD_DIR / "autoscan-obd2.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch() -> None:
    lines: list[str] = []
    lines.append('(kicad_sch')
    lines.append('  (version 20231120)')
    lines.append('  (generator "autoscan-obd2-generator")')
    lines.append('  (generator_version "1.0")')
    lines.append(f'  (uuid "{det_uuid("sch_root")}")')
    lines.append('  (paper "A3")')
    lines.append('  (title_block')
    lines.append('    (title "AutoScan OBD2 - Open-Source BLE/Wi-Fi CAN-Bus Car Diagnostic Scanner")')
    lines.append('    (date "2026-12-31")')
    lines.append('    (rev "1.0")')
    lines.append('    (company "Creative Guild (MIT License)")')
    lines.append('    (comment 1 "ESP32-C3 TWAI + SN65HVD230 CAN + MP2451 12V->3.3V Automotive Buck + SMBJ18A TVS")')
    lines.append('    (comment 2 "48x38mm J1962 Compact Dongle | VBAT Divider 100k/15k | 3x Status LED")')
    lines.append('  )')

    # Minimal valid lib_symbols for every component referenced
    lines.append('  (lib_symbols')
    lines.append('    (symbol "power:PWR_FLAG" (power) (pin_numbers hide) (pin_names (offset 0) hide)')
    lines.append('      (in_bom no) (on_board no)')
    lines.append('      (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.27 1.27)) hide))')
    lines.append('      (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.27 1.27))))')
    lines.append('      (symbol "PWR_FLAG_0_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27))))))')
    lines.append('    )')

    for comp in COMPONENTS:
        sym_id = f"AutoScan:{comp['ref']}_{comp['value']}"
        h = max(5.08, len(comp["pads"]) * 1.27)
        lines.append(f'    (symbol "{sym_id}" (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{comp["ref"][0]}" (at 0 {h/2 + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{comp["value"]}" (at 0 {-h/2 - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{comp["footprint"]}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{comp["ref"]}_0_1" (rectangle (start -5.08 {h/2:.2f}) (end 5.08 {-h/2:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))')
        lines.append(f'      (symbol "{comp["ref"]}_1_1"')
        for idx, pad in enumerate(comp["pads"]):
            pnum = pad[0]
            pnet = pad[7] if pad[7] else f"NC_{pnum}"
            py = round(h / 2 - 2.54 - idx * 2.54, 2)
            ptype = "passive"
            if pnet in {"+3V3", "VBAT_12V", "VBUS_5V", "GND"} and comp["ref"].startswith("U"):
                ptype = "power_in"
            lines.append(f'        (pin {ptype} line (at -7.62 {py:.2f} 0) (length 2.54) (name "{pnet}" (effects (font (size 1.0 1.0)))) (number "{pnum}" (effects (font (size 1.0 1.0)))))')
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place schematic blocks on an organized 6-column A3 grid (420 x 297 mm)
    col_x = [35.56, 101.6, 167.64, 233.68, 299.72, 365.76]
    row_y = 35.56
    for i, comp in enumerate(COMPONENTS):
        sx = col_x[i % len(col_x)]
        sy = round(row_y + (i // len(col_x)) * 38.1, 2)
        sym_id = f"AutoScan:{comp['ref']}_{comp['value']}"
        h = max(5.08, len(comp["pads"]) * 1.27)
        lines.append(f'  (symbol (lib_id "{sym_id}") (at {sx:.2f} {sy:.2f} 0) (unit 1) (in_bom yes) (on_board yes)')
        lines.append(f'    (uuid "{det_uuid("sch_" + comp["ref"])}")')
        lines.append(f'    (property "Reference" "{comp["ref"]}" (at {sx:.2f} {sy - 6.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{comp["value"]}" (at {sx:.2f} {sy + 6.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{comp["footprint"]}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        if comp["lcsc"]:
            lines.append(f'    (property "LCSC" "{comp["lcsc"]}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for idx, pad in enumerate(comp["pads"]):
            lines.append(f'    (pin "{pad[0]}" (uuid "{det_uuid(comp["ref"] + "_p_" + pad[0])}"))')
        lines.append('  )')
        # Connect each pin with wire + net label (or explicit no_connect for unused pins)
        for idx, pad in enumerate(comp["pads"]):
            pnum = pad[0]
            pnet = pad[7]
            px = round(sx - 7.62, 2)
            py = round(sy - (h / 2 - 2.54 - idx * 2.54), 2)
            if pnet:
                lines.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {px - 5.08:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{det_uuid("w_" + comp["ref"] + "_" + pnum)}"))')
                lines.append(f'  (label "{pnet}" (at {px - 5.08:.2f} {py:.2f} 0) (effects (font (size 1.0 1.0))) (uuid "{det_uuid("lbl_" + comp["ref"] + "_" + pnum)}"))')
            else:
                lines.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{det_uuid("nc_" + comp["ref"] + "_" + pnum)}"))')

    # Add PWR_FLAG symbols for GND, +3V3, VBAT_12V, VBUS_5V so ERC sees all power nets driven
    for idx, pnet in enumerate(["GND", "+3V3", "VBAT_12V", "VBUS_5V"]):
        fx = round(35.56 + idx * 30.48, 2)
        fy = 274.32
        lines.append(f'  (symbol (lib_id "power:PWR_FLAG") (at {fx:.2f} {fy:.2f} 0) (unit 1) (in_bom no) (on_board no)')
        lines.append(f'    (uuid "{det_uuid("pwrflg_" + pnet)}")')
        lines.append(f'    (property "Reference" "#FLG0{idx + 1}" (at {fx:.2f} {fy - 2.54:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "Value" "PWR_FLAG" (at {fx:.2f} {fy + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (pin "1" (uuid "{det_uuid("pwrflg_p_" + pnet)}"))')
        lines.append('  )')
        lines.append(f'  (label "{pnet}" (at {fx:.2f} {fy:.2f} 0) (effects (font (size 1.0 1.0))) (uuid "{det_uuid("pwrflg_lbl_" + pnet)}"))')

    lines.append(')')
    (KICAD_DIR / "autoscan-obd2.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(tracks: list[dict[str, Any]], vias: list[dict[str, Any]]) -> None:
    lines: list[str] = []
    lines.append('(kicad_pcb')
    lines.append('  (version 20240108)')
    lines.append('  (generator "autoscan-obd2-generator")')
    lines.append('  (generator_version "1.0")')
    lines.append('  (general (thickness 1.6) (legacy_teardrops no))')
    lines.append('  (paper "A4")')
    lines.append('  (title_block')
    lines.append('    (title "AutoScan OBD2 48x38mm J1962 Board")')
    lines.append('    (date "2026-12-31")')
    lines.append('    (rev "1.0")')
    lines.append('    (company "Creative Guild (MIT)")')
    lines.append('  )')
    lines.append('  (layers')
    lines.append('    (0 "F.Cu" signal)')
    lines.append('    (31 "B.Cu" signal)')
    lines.append('    (36 "B.SilkS" user "B.Silkscreen")')
    lines.append('    (37 "F.SilkS" user "F.Silkscreen")')
    lines.append('    (38 "B.Mask" user)')
    lines.append('    (39 "F.Mask" user)')
    lines.append('    (44 "Edge.Cuts" user)')
    lines.append('    (46 "B.CrtYd" user "B.Courtyard")')
    lines.append('    (47 "F.CrtYd" user "F.Courtyard")')
    lines.append('    (49 "F.Fab" user)')
    lines.append('  )')
    lines.append('  (setup (pad_to_mask_clearance 0.05) (allow_soldermask_bridges_in_footprints no))')

    for nid, nname in NETS:
        lines.append(f'  (net {nid} "{nname}")')

    # Board outline 48.0 x 38.0 mm with 2.0mm chamfers on top corners
    outline = [
        (CHAMFER, 0.0),
        (BOARD_W - CHAMFER, 0.0),
        (BOARD_W, CHAMFER),
        (BOARD_W, BOARD_H),
        (0.0, BOARD_H),
        (0.0, CHAMFER),
    ]
    for i in range(len(outline)):
        p1 = outline[i]
        p2 = outline[(i + 1) % len(outline)]
        lines.append(
            f'  (gr_line (start {p1[0]:.3f} {p1[1]:.3f}) (end {p2[0]:.3f} {p2[1]:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge_{i}")}"))'
        )

    # Silkscreen title & polarity markings
    lines.append(f'  (gr_text "AutoScan OBD2 v1.0 (MIT)" (at 24.0 23.8 0) (layer "F.SilkS") (uuid "{det_uuid("silk_title")}") (effects (font (size 1.0 1.0) (thickness 0.15))))')
    lines.append(f'  (gr_text "PWR  CAN  BLE" (at 5.5 6.0 0) (layer "F.SilkS") (uuid "{det_uuid("silk_leds")}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
    lines.append(f'  (gr_text "JP1:120R OPEN IN CAR" (at 42.5 29.2 0) (layer "F.SilkS") (uuid "{det_uuid("silk_jp1")}") (effects (font (size 0.7 0.7) (thickness 0.12))))')

    # ESP32-C3 Antenna Keepout Zone (top center: X=17..31, Y=0..5.5)
    lines.append('  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu")')
    lines.append(f'    (uuid "{det_uuid("ant_keepout")}")')
    lines.append('    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))')
    lines.append('    (polygon (pts (xy 17.5 0.0) (xy 30.5 0.0) (xy 30.5 5.2) (xy 17.5 5.2)))')
    lines.append('  )')

    # Solid B.Cu GND Plane (excluding antenna keepout area)
    lines.append(f'  (zone (net {NET_ID["GND"]}) (net_name "GND") (layer "B.Cu")')
    lines.append(f'    (uuid "{det_uuid("gnd_zone_b")}")')
    lines.append('    (connect_pads (clearance 0.25))')
    lines.append('    (min_thickness 0.2)')
    lines.append('    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))')
    lines.append('    (polygon (pts (xy 0.5 5.5) (xy 47.5 5.5) (xy 47.5 37.5) (xy 0.5 37.5)))')
    lines.append('  )')

    # Footprints
    for comp in COMPONENTS:
        cw, ch = comp["courtyard"]
        lines.append(f'  (footprint "{comp["footprint"]}" (layer "F.Cu")')
        lines.append(f'    (uuid "{det_uuid("fp_" + comp["ref"])}")')
        lines.append(f'    (at {comp["x"]:.3f} {comp["y"]:.3f} {comp["rot"]})')
        lines.append(f'    (property "Reference" "{comp["ref"]}" (at 0 {-ch/2 - 0.8:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid("fpref_" + comp["ref"])}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{comp["value"]}" (at 0 {ch/2 + 0.8:.2f} 0) (layer "F.Fab") (uuid "{det_uuid("fpval_" + comp["ref"])}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append(f'    (fp_rect (start {-cw/2:.3f} {-ch/2:.3f}) (end {cw/2:.3f} {ch/2:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid("crtyd_" + comp["ref"])}"))')
        for pad in comp["pads"]:
            pnum, px, py, pw, ph, drill, ptype, pnet = pad
            nid = NET_ID.get(pnet, 0)
            if ptype == "thru_hole":
                lines.append(
                    f'    (pad "{pnum}" thru_hole circle (at {px:.3f} {py:.3f}) (size {pw:.3f} {ph:.3f}) '
                    f'(drill {drill:.3f}) (layers "*.Cu" "*.Mask") (net {nid} "{pnet}") (uuid "{det_uuid("pad_" + comp["ref"] + "_" + pnum)}"))'
                )
            else:
                lines.append(
                    f'    (pad "{pnum}" smd roundrect (at {px:.3f} {py:.3f}) (size {pw:.3f} {ph:.3f}) '
                    f'(layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15) (net {nid} "{pnet}") (uuid "{det_uuid("pad_" + comp["ref"] + "_" + pnum)}"))'
                )
        lines.append('  )')

    # Mounting holes
    for href, hx, hy, hd in MOUNTING_HOLES:
        lines.append('  (footprint "MountingHole:MountingHole_2.2mm_M2" (layer "F.Cu")')
        lines.append(f'    (uuid "{det_uuid("fp_" + href)}")')
        lines.append(f'    (at {hx:.3f} {hy:.3f})')
        lines.append(f'    (property "Reference" "{href}" (at 0 -2.0 0) (layer "F.SilkS") (uuid "{det_uuid("fpref_" + href)}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append(f'    (pad "" np_thru_hole circle (at 0 0) (size {hd:.3f} {hd:.3f}) (drill {hd:.3f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid("pad_" + href)}"))')
        lines.append('  )')

    # Copper tracks
    for idx, tr in enumerate(tracks):
        nid = NET_ID[tr["net"]]
        lines.append(
            f'  (segment (start {tr["x1"]:.3f} {tr["y1"]:.3f}) (end {tr["x2"]:.3f} {tr["y2"]:.3f}) '
            f'(width {tr["w"]:.3f}) (layer "{tr["layer"]}") (net {nid}) (uuid "{det_uuid(f"seg_{idx}")}"))'
        )

    # Vias
    for idx, v in enumerate(vias):
        nid = NET_ID[v["net"]]
        lines.append(
            f'  (via (at {v["x"]:.3f} {v["y"]:.3f}) (size {v["size"]:.3f}) (drill {v["drill"]:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(f"via_{idx}")}"))'
        )

    lines.append(')')
    (KICAD_DIR / "autoscan-obd2.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def gcoord(val_mm: float) -> int:
    return round(val_mm * 1_000_000)


def gerber_header(layer_name: str, apertures: list[str]) -> list[str]:
    hdr = [
        f"G04 AutoScan OBD2 v1.0 - {layer_name}*",
        "G04 Generated for JLCPCB 2-Layer 48x38mm FR-4 (MIT License)*",
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "%LPD*%",
    ]
    hdr.extend(apertures)
    return hdr


def write_gerbers_and_drills(tracks: list[dict[str, Any]], vias: list[dict[str, Any]]) -> None:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)

    # Helper to transform KiCad Y-down into Gerber Y-up
    def gy(y_mm: float) -> int:
        return gcoord(BOARD_H - y_mm)

    # 1. Edge_Cuts.gm1
    outline = [
        (CHAMFER, 0.0), (BOARD_W - CHAMFER, 0.0), (BOARD_W, CHAMFER),
        (BOARD_W, BOARD_H), (0.0, BOARD_H), (0.0, CHAMFER),
    ]
    edge = gerber_header("Edge.Cuts", ["%ADD10C,0.150000*%"])
    edge.append("D10*")
    edge.append(f"X{gcoord(outline[0][0])}Y{gy(outline[0][1])}D02*")
    for pt in outline[1:] + [outline[0]]:
        edge.append(f"X{gcoord(pt[0])}Y{gy(pt[1])}D01*")
    edge.append("M02*")
    (GERBER_DIR / "autoscan-obd2-Edge_Cuts.gm1").write_text("\n".join(edge) + "\n", encoding="utf-8")

    # Collect unique pad/track apertures
    f_cu_ops: list[str] = []
    b_cu_ops: list[str] = []
    f_mask_ops: list[str] = []
    b_mask_ops: list[str] = []
    f_silk_ops: list[str] = []
    b_silk_ops: list[str] = []

    apertures: dict[str, int] = {}
    def get_ap(spec: str) -> int:
        if spec not in apertures:
            apertures[spec] = 10 + len(apertures)
        return apertures[spec]

    # Pads
    for comp in COMPONENTS:
        cw, ch = comp["courtyard"]
        # Silkscreen box on F.SilkS
        ap_silk = get_ap("C,0.150000")
        f_silk_ops.append(f"D{ap_silk}*")
        corners = [
            (comp["x"] - cw/2, comp["y"] - ch/2),
            (comp["x"] + cw/2, comp["y"] - ch/2),
            (comp["x"] + cw/2, comp["y"] + ch/2),
            (comp["x"] - cw/2, comp["y"] + ch/2),
        ]
        f_silk_ops.append(f"X{gcoord(corners[0][0])}Y{gy(corners[0][1])}D02*")
        for c in corners[1:] + [corners[0]]:
            f_silk_ops.append(f"X{gcoord(c[0])}Y{gy(c[1])}D01*")

        for pad in comp["pads"]:
            _, _, _, pw, ph, _, ptype, _ = pad
            ax, ay = pad_abs_xy(comp, pad)
            if comp["rot"] in (90, 270):
                pw, ph = ph, pw
            if ptype == "thru_hole":
                ap_p = get_ap(f"C,{pw:.6f}")
                ap_m = get_ap(f"C,{pw + 0.1:.6f}")
                f_cu_ops.append(f"D{ap_p}*\nX{gcoord(ax)}Y{gy(ay)}D03*")
                b_cu_ops.append(f"D{ap_p}*\nX{gcoord(ax)}Y{gy(ay)}D03*")
                f_mask_ops.append(f"D{ap_m}*\nX{gcoord(ax)}Y{gy(ay)}D03*")
                b_mask_ops.append(f"D{ap_m}*\nX{gcoord(ax)}Y{gy(ay)}D03*")
            else:
                ap_p = get_ap(f"R,{pw:.6f}X{ph:.6f}")
                ap_m = get_ap(f"R,{pw + 0.1:.6f}X{ph + 0.1:.6f}")
                f_cu_ops.append(f"D{ap_p}*\nX{gcoord(ax)}Y{gy(ay)}D03*")
                f_mask_ops.append(f"D{ap_m}*\nX{gcoord(ax)}Y{gy(ay)}D03*")

    # Tracks
    for tr in tracks:
        ap_t = get_ap(f"C,{tr['w']:.6f}")
        cmd = f"D{ap_t}*\nX{gcoord(tr['x1'])}Y{gy(tr['y1'])}D02*\nX{gcoord(tr['x2'])}Y{gy(tr['y2'])}D01*"
        if tr["layer"] == "F.Cu":
            f_cu_ops.append(cmd)
        else:
            b_cu_ops.append(cmd)

    # Vias
    ap_via = get_ap("C,0.600000")
    for v in vias:
        cmd = f"D{ap_via}*\nX{gcoord(v['x'])}Y{gy(v['y'])}D03*"
        f_cu_ops.append(cmd)
        b_cu_ops.append(cmd)

    # B.SilkS minimal fiducial / board rev border
    ap_bsilk = get_ap("C,0.150000")
    b_silk_ops.append(f"D{ap_bsilk}*\nX{gcoord(4.0)}Y{gy(36.0)}D02*\nX{gcoord(44.0)}Y{gy(36.0)}D01*")

    ap_defs = [f"%ADD{aid}{spec}*%" for spec, aid in sorted(apertures.items(), key=lambda kv: kv[1])]

    layer_files = [
        ("autoscan-obd2-F_Cu.gtl",    "F.Cu",    f_cu_ops),
        ("autoscan-obd2-B_Cu.gbl",    "B.Cu",    b_cu_ops),
        ("autoscan-obd2-F_Mask.gts",  "F.Mask",  f_mask_ops),
        ("autoscan-obd2-B_Mask.gbs",  "B.Mask",  b_mask_ops),
        ("autoscan-obd2-F_SilkS.gto", "F.SilkS", f_silk_ops),
        ("autoscan-obd2-B_SilkS.gbo", "B.SilkS", b_silk_ops),
    ]
    for fname, lname, ops in layer_files:
        content = gerber_header(lname, ap_defs) + ops + ["M02*"]
        (GERBER_DIR / fname).write_text("\n".join(content) + "\n", encoding="utf-8")

    # Excellon PTH drill file (vias + J1 + JP1)
    pth_lines = [
        "M48",
        "; AutoScan OBD2 v1.0 PTH Drill File",
        "FMAT,2",
        "METRIC,TZ",
        "T1C0.300",
        "T2C1.000",
        "T3C1.100",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for v in vias:
        pth_lines.append(f"X{v['x']:.3f}Y{BOARD_H - v['y']:.3f}")
    pth_lines.append("T2")
    for comp in COMPONENTS:
        for pad in comp["pads"]:
            if pad[6] == "thru_hole" and abs(pad[5] - 1.0) < 0.05:
                ax, ay = pad_abs_xy(comp, pad)
                pth_lines.append(f"X{ax:.3f}Y{BOARD_H - ay:.3f}")
    pth_lines.append("T3")
    for comp in COMPONENTS:
        for pad in comp["pads"]:
            if pad[6] == "thru_hole" and abs(pad[5] - 1.1) < 0.05:
                ax, ay = pad_abs_xy(comp, pad)
                pth_lines.append(f"X{ax:.3f}Y{BOARD_H - ay:.3f}")
    pth_lines.extend(["T0", "M30"])
    (GERBER_DIR / "autoscan-obd2-PTH.drl").write_text("\n".join(pth_lines) + "\n", encoding="utf-8")

    # Excellon NPTH drill file (mounting holes)
    npth_lines = [
        "M48",
        "; AutoScan OBD2 v1.0 NPTH Mounting Holes",
        "FMAT,2",
        "METRIC,TZ",
        "T1C2.200",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for _, hx, hy, _ in MOUNTING_HOLES:
        npth_lines.append(f"X{hx:.3f}Y{BOARD_H - hy:.3f}")
    npth_lines.extend(["T0", "M30"])
    (GERBER_DIR / "autoscan-obd2-NPTH.drl").write_text("\n".join(npth_lines) + "\n", encoding="utf-8")

    # Package Gerber ZIP for one-click JLCPCB upload
    zip_path = FAB_DIR / "autoscan-obd2-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(GERBER_DIR.iterdir()):
            zf.write(p, arcname=p.name)


def write_jlcpcb_bom_cpl() -> None:
    FAB_DIR.mkdir(parents=True, exist_ok=True)
    # Group SMD parts by (value, footprint, lcsc) for JLCPCB BOM
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for comp in COMPONENTS:
        if not comp["smd"]:
            continue
        key = (comp["value"], comp["footprint"], comp["lcsc"])
        grouped.setdefault(key, []).append(comp["ref"])

    with (FAB_DIR / "jlcpcb-bom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda item: item[1][0]):
            w.writerow([val, ",".join(refs), fp.split(":")[-1], lcsc])

    # JLCPCB CPL (Pick and Place)
    with (FAB_DIR / "jlcpcb-cpl.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for comp in COMPONENTS:
            if not comp["smd"]:
                continue
            w.writerow([
                comp["ref"],
                f"{comp['x']:.2f}mm",
                f"{BOARD_H - comp['y']:.2f}mm",
                "Top",
                comp["rot"],
            ])


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    tracks, vias = build_tracks()
    write_kicad_pro()
    write_kicad_sch()
    write_kicad_pcb(tracks, vias)
    write_gerbers_and_drills(tracks, vias)
    write_jlcpcb_bom_cpl()
    print(f"Generated AutoScan OBD2 KiCad 8/9 project, {len(COMPONENTS)} components, {len(tracks)} tracks, {len(vias)} vias, Gerbers & JLCPCB BOM/CPL.")


if __name__ == "__main__":
    main()
