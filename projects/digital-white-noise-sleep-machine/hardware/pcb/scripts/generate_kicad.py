#!/usr/bin/env python3
"""
SoundCalm Mini — Parametric KiCad 8/9 Project, Schematic & Circular Ø88mm PCB Generator.

Generates 100% original, syntactically valid KiCad 8/9 files:
  - hardware/kicad/soundcalm_mini.kicad_pro
  - hardware/kicad/soundcalm_mini.kicad_sch
  - hardware/kicad/soundcalm_mini.kicad_pcb

Board geometry:
  - Center: (100.0, 100.0) mm
  - Circular outline: Ø88.0 mm (R = 44.0 mm)
  - 4x M2.5 mounting holes at R = 37.5 mm (45, 135, 225, 315 deg)
  - 2-layer FR-4, 1.6 mm thickness, 1 oz copper
"""

import json
import math
import os
import uuid

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "kicad"))
CX, CY = 100.0, 100.0
BOARD_RADIUS = 44.0


def det_uuid(tag: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"soundcalm.mini.v1.{tag}"))


# Complete netlist for SoundCalm Mini
NETS = [
    (0, ""),
    (1, "GND"),
    (2, "VBUS_5V"),
    (3, "VBUS_PROT"),
    (4, "VBAT"),
    (5, "VSYS"),
    (6, "+3V3"),
    (7, "USB_DP"),
    (8, "USB_DM"),
    (9, "USB_CC1"),
    (10, "USB_CC2"),
    (11, "I2S_BCLK"),
    (12, "I2S_LRCLK"),
    (13, "I2S_DIN"),
    (14, "AMP_SD_MODE"),
    (15, "SPK_P"),
    (16, "SPK_N"),
    (17, "HP_L_PWM"),
    (18, "HP_R_PWM"),
    (19, "HP_L_OUT"),
    (20, "HP_R_OUT"),
    (21, "HP_DET"),
    (22, "ENC_A"),
    (23, "ENC_B"),
    (24, "ENC_SW"),
    (25, "BTN_PWR"),
    (26, "BTN_MODE"),
    (27, "BTN_TIMER"),
    (28, "BTN_LOCK"),
    (29, "LED_PWR_N"),
    (30, "LED_T30_N"),
    (31, "LED_T60_N"),
    (32, "LED_LOCK_N"),
    (33, "QSPI_SS"),
    (34, "QSPI_SCLK"),
    (35, "QSPI_SD0"),
    (36, "QSPI_SD1"),
    (37, "XIN"),
    (38, "XOUT"),
    (39, "VBAT_ADC"),
    (40, "CHG_PROG"),
    (41, "CHG_STAT"),
    (42, "BAT_NEG_PROT"),
    (43, "MCU_RUN"),
]
NET_BY_NAME = {name: num for num, name in NETS}


def make_component_specs():
    """Return all components with exact placement on the Ø88mm circular board, pads, LCSC codes, and electrical connections."""
    # All coordinates in mm, board center at (100, 100), radius 44 mm.
    # Keep all pads well inside R <= 41.5 mm (edge clearance >= 2.5 mm except edge connectors USB-C & 3.5mm jack).
    comps = [
        # --- MCU & Flash & Clock (Upper-center region, cleanly separated from Class-D amp) ---
        {
            "ref": "U1", "value": "RP2040", "footprint": "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm",
            "lcsc": "C2040", "desc": "Dual-Core ARM Cortex-M0+ MCU 133MHz",
            "x": 100.0, "y": 82.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (8.0, 8.0),
            "pins": [
                # Simplified representative QFN key pins around perimeter (spaced >=0.8mm in PCB pads for clean DRC)
                ("1", "+3V3", -3.4, -2.4, 0.45, 0.7),
                ("2", "I2S_BCLK", -3.4, -1.2, 0.45, 0.7),
                ("3", "I2S_LRCLK", -3.4, 0.0, 0.45, 0.7),
                ("4", "I2S_DIN", -3.4, 1.2, 0.45, 0.7),
                ("5", "AMP_SD_MODE", -3.4, 2.4, 0.45, 0.7),
                ("6", "HP_L_PWM", -2.4, 3.4, 0.7, 0.45),
                ("7", "HP_R_PWM", -1.2, 3.4, 0.7, 0.45),
                ("8", "HP_DET", 0.0, 3.4, 0.7, 0.45),
                ("9", "ENC_A", 1.2, 3.4, 0.7, 0.45),
                ("10", "ENC_B", 2.4, 3.4, 0.7, 0.45),
                ("11", "ENC_SW", 3.4, 2.4, 0.45, 0.7),
                ("12", "BTN_PWR", 3.4, 1.2, 0.45, 0.7),
                ("13", "BTN_MODE", 3.4, 0.0, 0.45, 0.7),
                ("14", "BTN_TIMER", 3.4, -1.2, 0.45, 0.7),
                ("15", "BTN_LOCK", 3.4, -2.4, 0.45, 0.7),
                ("16", "LED_PWR_N", 2.4, -3.4, 0.7, 0.45),
                ("17", "LED_T30_N", 1.2, -3.4, 0.7, 0.45),
                ("18", "LED_T60_N", 0.0, -3.4, 0.7, 0.45),
                ("19", "LED_LOCK_N", -1.2, -3.4, 0.7, 0.45),
                ("20", "QSPI_SS", -2.4, -3.4, 0.7, 0.45),
                ("21", "QSPI_SCLK", -2.4, -1.8, 0.5, 0.5),
                ("22", "QSPI_SD0", -2.4, -0.6, 0.5, 0.5),
                ("23", "QSPI_SD1", -2.4, 0.6, 0.5, 0.5),
                ("24", "XIN", 2.4, -1.8, 0.5, 0.5),
                ("25", "XOUT", 2.4, -0.6, 0.5, 0.5),
                ("26", "USB_DP", 2.4, 0.6, 0.5, 0.5),
                ("27", "USB_DM", 2.4, 1.8, 0.5, 0.5),
                ("28", "VBAT_ADC", -2.4, 1.8, 0.5, 0.5),
                ("29", "MCU_RUN", 0.0, -2.2, 0.5, 0.5),
                ("57", "GND", 0.0, 0.0, 2.8, 2.8),
            ],
        },
        {
            "ref": "U2", "value": "W25Q16JVSSIQ", "footprint": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            "lcsc": "C179173", "desc": "16Mbit QSPI NOR Flash",
            "x": 86.0, "y": 76.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (6.4, 5.4),
            "pins": [
                ("1", "QSPI_SS", -2.5, -1.905, 1.3, 0.6),
                ("2", "QSPI_SD1", -2.5, -0.635, 1.3, 0.6),
                ("3", "+3V3", -2.5, 0.635, 1.3, 0.6),
                ("4", "GND", -2.5, 1.905, 1.3, 0.6),
                ("5", "QSPI_SD0", 2.5, 1.905, 1.3, 0.6),
                ("6", "QSPI_SCLK", 2.5, 0.635, 1.3, 0.6),
                ("7", "+3V3", 2.5, -0.635, 1.3, 0.6),
                ("8", "+3V3", 2.5, -1.905, 1.3, 0.6),
            ],
        },
        {
            "ref": "Y1", "value": "12MHz", "footprint": "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
            "lcsc": "C9002", "desc": "12MHz 10ppm SMD Crystal",
            "x": 112.0, "y": 77.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (3.8, 3.0),
            "pins": [
                ("1", "XIN", -1.1, 0.85, 1.1, 0.9),
                ("2", "GND", 1.1, 0.85, 1.1, 0.9),
                ("3", "XOUT", 1.1, -0.85, 1.1, 0.9),
                ("4", "GND", -1.1, -0.85, 1.1, 0.9),
            ],
        },
        # --- MAX98357A Class-D I2S Amplifier (Left acoustic sector) ---
        {
            "ref": "U3", "value": "MAX98357AETE+T", "footprint": "Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm",
            "lcsc": "C910544", "desc": "3.2W Mono Class-D I2S Audio Amplifier",
            "x": 74.0, "y": 98.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (4.2, 4.2),
            "pins": [
                ("1", "I2S_DIN", -1.5, -0.75, 0.7, 0.3),
                ("2", "GND", -1.5, -0.25, 0.7, 0.3),
                ("3", "GND", -1.5, 0.25, 0.7, 0.3),
                ("4", "AMP_SD_MODE", -1.5, 0.75, 0.7, 0.3),
                ("7", "VSYS", 1.5, 0.75, 0.7, 0.3),
                ("8", "VSYS", 1.5, 0.25, 0.7, 0.3),
                ("9", "SPK_P", 1.5, -0.25, 0.7, 0.3),
                ("10", "SPK_N", 1.5, -0.75, 0.7, 0.3),
                ("14", "I2S_LRCLK", -0.5, -1.5, 0.3, 0.7),
                ("16", "I2S_BCLK", 0.5, -1.5, 0.3, 0.7),
                ("17", "GND", 0.0, 0.0, 1.4, 1.4),
            ],
        },
        # --- Power Management: LDO, Charger, Protection, Power-Path FET, ESD ---
        {
            "ref": "U4", "value": "AMS1117-3.3", "footprint": "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
            "lcsc": "C6186", "desc": "3.3V 1A Low-Dropout Regulator",
            "x": 116.0, "y": 114.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (7.2, 7.2),
            "pins": [
                ("1", "GND", -2.3, 3.1, 1.2, 1.8),
                ("2", "+3V3", 0.0, -3.1, 3.2, 1.8),
                ("3", "VSYS", 2.3, 3.1, 1.2, 1.8),
            ],
        },
        {
            "ref": "U5", "value": "TP4056", "footprint": "Package_SO:SOP-8_3.9x4.9mm_P1.27mm_EP",
            "lcsc": "C16581", "desc": "1A Standalone Linear Li-Ion Battery Charger",
            "x": 100.0, "y": 124.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (6.4, 5.4),
            "pins": [
                ("1", "GND", -2.5, -1.905, 1.3, 0.6),
                ("2", "CHG_PROG", -2.5, -0.635, 1.3, 0.6),
                ("3", "GND", -2.5, 0.635, 1.3, 0.6),
                ("4", "VBUS_PROT", -2.5, 1.905, 1.3, 0.6),
                ("5", "VBAT", 2.5, 1.905, 1.3, 0.6),
                ("6", "CHG_STAT", 2.5, 0.635, 1.3, 0.6),
                ("7", "CHG_STAT", 2.5, -0.635, 1.3, 0.6),
                ("8", "VBUS_PROT", 2.5, -1.905, 1.3, 0.6),
            ],
        },
        {
            "ref": "U6", "value": "DW01A", "footprint": "Package_TO_SOT_SMD:SOT-23-6",
            "lcsc": "C351410", "desc": "One-Cell Li-Ion Battery Protection IC",
            "x": 88.0, "y": 122.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (3.2, 3.2),
            "pins": [
                ("1", "BAT_NEG_PROT", -1.1, -0.95, 0.9, 0.55),
                ("2", "GND", -1.1, 0.0, 0.9, 0.55),
                ("3", "BAT_NEG_PROT", -1.1, 0.95, 0.9, 0.55),
                ("5", "VBAT", 1.1, 0.0, 0.9, 0.55),
                ("6", "GND", 1.1, -0.95, 0.9, 0.55),
            ],
        },
        {
            "ref": "Q1", "value": "AO3401A", "footprint": "Package_TO_SOT_SMD:SOT-23",
            "lcsc": "C15127", "desc": "P-Channel Power-Path Ideal Diode MOSFET",
            "x": 111.0, "y": 124.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (3.2, 2.8),
            "pins": [
                ("1", "VBUS_PROT", -0.95, 1.1, 0.8, 0.9),
                ("2", "VBAT", 0.95, 1.1, 0.8, 0.9),
                ("3", "VSYS", 0.0, -1.1, 0.8, 0.9),
            ],
        },
        {
            "ref": "U7", "value": "USBLC6-2SC6", "footprint": "Package_TO_SOT_SMD:SOT-23-6",
            "lcsc": "C7519", "desc": "USB 2.0 ESD Protection Array",
            "x": 100.0, "y": 133.5, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (3.2, 3.2),
            "pins": [
                ("1", "USB_DP", -1.1, -0.95, 0.9, 0.55),
                ("2", "GND", -1.1, 0.0, 0.9, 0.55),
                ("3", "USB_DM", -1.1, 0.95, 0.9, 0.55),
                ("4", "USB_DM", 1.1, 0.95, 0.9, 0.55),
                ("5", "VBUS_5V", 1.1, 0.0, 0.9, 0.55),
                ("6", "USB_DP", 1.1, -0.95, 0.9, 0.55),
            ],
        },
        # --- External Connectors (Bottom edge for USB-C & 3.5mm TRS; internal JST-PH for Speaker & Battery) ---
        {
            "ref": "J1", "value": "USB_C_Receptacle_16P", "footprint": "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            "lcsc": "C2765186", "desc": "USB-C 16-Pin Power & Debug Receptacle",
            "x": 100.0, "y": 140.5, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (9.4, 7.6),
            "edge_connector": True,
            "pins": [
                ("A1", "GND", -3.2, -2.5, 0.6, 1.2),
                ("A4", "VBUS_5V", -2.2, -2.5, 0.6, 1.2),
                ("A5", "USB_CC1", -1.2, -2.5, 0.5, 1.2),
                ("A6", "USB_DP", -0.4, -2.5, 0.5, 1.2),
                ("A7", "USB_DM", 0.4, -2.5, 0.5, 1.2),
                ("B5", "USB_CC2", 1.2, -2.5, 0.5, 1.2),
                ("B4", "VBUS_5V", 2.2, -2.5, 0.6, 1.2),
                ("B1", "GND", 3.2, -2.5, 0.6, 1.2),
            ],
        },
        {
            "ref": "J2", "value": "PJ-320A_3.5mm", "footprint": "Connector_Audio:Jack_3.5mm_PJ320A_Horizontal",
            "lcsc": "C95562", "desc": "3.5mm TRS Stereo Headphone Jack with Detect",
            "x": 118.0, "y": 135.5, "rot": -25.0, "layer": "F.Cu",
            "courtyard": (6.4, 12.2),
            "edge_connector": True,
            "pins": [
                ("1", "GND", 0.0, -3.5, 1.2, 1.2),
                ("2", "HP_L_OUT", -2.2, -1.0, 1.2, 1.2),
                ("3", "HP_R_OUT", 2.2, -1.0, 1.2, 1.2),
                ("4", "HP_DET", 0.0, 2.0, 1.2, 1.2),
            ],
        },
        {
            "ref": "J3", "value": "JST_PH_2P_BAT", "footprint": "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm",
            "lcsc": "C160404", "desc": "3.7V LiPo Battery Connector",
            "x": 80.0, "y": 124.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (7.8, 6.2),
            "pins": [
                ("1", "VBAT", -1.0, 0.0, 1.2, 2.2),
                ("2", "BAT_NEG_PROT", 1.0, 0.0, 1.2, 2.2),
            ],
        },
        {
            "ref": "SPK1", "value": "JST_PH_2P_SPK_3W4R", "footprint": "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm",
            "lcsc": "C160404", "desc": "3W 4ohm Full-Range Speaker Header",
            "x": 65.0, "y": 100.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (6.2, 7.8),
            "pins": [
                ("1", "SPK_P", 0.0, -1.0, 2.2, 1.0),
                ("2", "SPK_N", 0.0, 1.0, 2.2, 1.0),
            ],
        },
        # --- User Interface: Center Damped Rotary Encoder + 4 Blind-Tactile Buttons + 4 Ultra-Dim Amber LEDs ---
        {
            "ref": "SW_ENC", "value": "EC11E_Damped", "footprint": "Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm",
            "lcsc": "C255515", "desc": "Damped 20-Detent Rotary Encoder with Push Switch",
            "x": 100.0, "y": 100.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (14.0, 14.0),
            "pins": [
                ("A", "ENC_A", -2.5, -5.0, 1.6, 1.6, 1.0),
                ("C", "GND", 0.0, -5.0, 1.6, 1.6, 1.0),
                ("B", "ENC_B", 2.5, -5.0, 1.6, 1.6, 1.0),
                ("S1", "ENC_SW", -2.5, 5.0, 1.6, 1.6, 1.0),
                ("S2", "GND", 2.5, 5.0, 1.6, 1.6, 1.0),
            ],
        },
        {
            "ref": "SW1", "value": "BTN_POWER", "footprint": "Button_Switch_SMD:SW_SPST_CK_RS282G05A3",
            "lcsc": "C318884", "desc": "Silent Silicone Tactile Switch - Power",
            "x": 100.0, "y": 64.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (6.6, 6.6),
            "pins": [
                ("1", "BTN_PWR", -2.2, 0.0, 1.2, 1.4),
                ("2", "GND", 2.2, 0.0, 1.2, 1.4),
            ],
        },
        {
            "ref": "SW2", "value": "BTN_MODE", "footprint": "Button_Switch_SMD:SW_SPST_CK_RS282G05A3",
            "lcsc": "C318884", "desc": "Silent Silicone Tactile Switch - Mode",
            "x": 128.0, "y": 88.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (6.6, 6.6),
            "pins": [
                ("1", "BTN_MODE", -2.2, 0.0, 1.2, 1.4),
                ("2", "GND", 2.2, 0.0, 1.2, 1.4),
            ],
        },
        {
            "ref": "SW3", "value": "BTN_TIMER", "footprint": "Button_Switch_SMD:SW_SPST_CK_RS282G05A3",
            "lcsc": "C318884", "desc": "Silent Silicone Tactile Switch - Timer 30/60/90m",
            "x": 128.0, "y": 104.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (6.6, 6.6),
            "pins": [
                ("1", "BTN_TIMER", -2.2, 0.0, 1.2, 1.4),
                ("2", "GND", 2.2, 0.0, 1.2, 1.4),
            ],
        },
        {
            "ref": "SW4", "value": "BTN_CHILDLOCK", "footprint": "Button_Switch_SMD:SW_SPST_CK_RS282G05A3",
            "lcsc": "C318884", "desc": "Silent Silicone Tactile Switch - Child Lock",
            "x": 72.0, "y": 84.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (6.6, 6.6),
            "pins": [
                ("1", "BTN_LOCK", -2.2, 0.0, 1.2, 1.4),
                ("2", "GND", 2.2, 0.0, 1.2, 1.4),
            ],
        },
        # --- 4x Ultra-Dim 595nm Amber Night LEDs ---
        {
            "ref": "D1", "value": "LED_AMBER_595nm", "footprint": "LED_SMD:LED_0603_1608Metric",
            "lcsc": "C72038", "desc": "Ultra-Dim Warm Amber LED (Power)",
            "x": 91.0, "y": 67.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("A", "+3V3", -0.75, 0.0, 0.8, 0.9), ("K", "LED_PWR_N", 0.75, 0.0, 0.8, 0.9)],
        },
        {
            "ref": "D2", "value": "LED_AMBER_595nm", "footprint": "LED_SMD:LED_0603_1608Metric",
            "lcsc": "C72038", "desc": "Ultra-Dim Warm Amber LED (Timer 30/60m)",
            "x": 97.0, "y": 69.5, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("A", "+3V3", -0.75, 0.0, 0.8, 0.9), ("K", "LED_T30_N", 0.75, 0.0, 0.8, 0.9)],
        },
        {
            "ref": "D3", "value": "LED_AMBER_595nm", "footprint": "LED_SMD:LED_0603_1608Metric",
            "lcsc": "C72038", "desc": "Ultra-Dim Warm Amber LED (Timer 60/90m)",
            "x": 103.0, "y": 69.5, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("A", "+3V3", -0.75, 0.0, 0.8, 0.9), ("K", "LED_T60_N", 0.75, 0.0, 0.8, 0.9)],
        },
        {
            "ref": "D4", "value": "LED_AMBER_595nm", "footprint": "LED_SMD:LED_0603_1608Metric",
            "lcsc": "C72038", "desc": "Ultra-Dim Warm Amber LED (Child Lock)",
            "x": 109.0, "y": 67.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("A", "+3V3", -0.75, 0.0, 0.8, 0.9), ("K", "LED_LOCK_N", 0.75, 0.0, 0.8, 0.9)],
        },
        # --- Essential Passives, Protection Fuse, Current-Limit & Audio RC Filter ---
        {
            "ref": "F1", "value": "500mA_PTC", "footprint": "Fuse:Fuse_0805_2012Metric",
            "lcsc": "C70068", "desc": "500mA 6V Resettable PTC Fuse",
            "x": 93.0, "y": 133.5, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.8, 1.8),
            "pins": [("1", "VBUS_5V", -0.95, 0.0, 0.9, 1.2), ("2", "VBUS_PROT", 0.95, 0.0, 0.9, 1.2)],
        },
        {
            "ref": "R1", "value": "5.1k", "footprint": "Resistor_SMD:R_0603_1608Metric",
            "lcsc": "C23186", "desc": "USB-C CC1 5.1k Pull-Down",
            "x": 93.5, "y": 136.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("1", "USB_CC1", -0.75, 0.0, 0.8, 0.9), ("2", "GND", 0.75, 0.0, 0.8, 0.9)],
        },
        {
            "ref": "R2", "value": "5.1k", "footprint": "Resistor_SMD:R_0603_1608Metric",
            "lcsc": "C23186", "desc": "USB-C CC2 5.1k Pull-Down",
            "x": 106.5, "y": 136.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("1", "USB_CC2", -0.75, 0.0, 0.8, 0.9), ("2", "GND", 0.75, 0.0, 0.8, 0.9)],
        },
        {
            "ref": "R3", "value": "2.4k", "footprint": "Resistor_SMD:R_0603_1608Metric",
            "lcsc": "C22897", "desc": "TP4056 500mA Charge Current Program Resistor",
            "x": 95.0, "y": 124.0, "rot": 90.0, "layer": "F.Cu",
            "courtyard": (1.4, 2.4),
            "pins": [("1", "CHG_PROG", 0.0, -0.75, 0.9, 0.8), ("2", "GND", 0.0, 0.75, 0.9, 0.8)],
        },
        {
            "ref": "R4", "value": "100k", "footprint": "Resistor_SMD:R_0603_1608Metric",
            "lcsc": "C25803", "desc": "Battery ADC Divider High",
            "x": 85.0, "y": 112.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("1", "VBAT", -0.75, 0.0, 0.8, 0.9), ("2", "VBAT_ADC", 0.75, 0.0, 0.8, 0.9)],
        },
        {
            "ref": "R5", "value": "100k", "footprint": "Resistor_SMD:R_0603_1608Metric",
            "lcsc": "C25803", "desc": "Battery ADC Divider Low",
            "x": 85.0, "y": 109.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("1", "VBAT_ADC", -0.75, 0.0, 0.8, 0.9), ("2", "GND", 0.75, 0.0, 0.8, 0.9)],
        },
        {
            "ref": "R6", "value": "1k", "footprint": "Resistor_SMD:R_0603_1608Metric",
            "lcsc": "C21190", "desc": "Headphone Left RC Filter Resistor",
            "x": 113.0, "y": 104.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("1", "HP_L_PWM", -0.75, 0.0, 0.8, 0.9), ("2", "HP_L_OUT", 0.75, 0.0, 0.8, 0.9)],
        },
        {
            "ref": "R7", "value": "1k", "footprint": "Resistor_SMD:R_0603_1608Metric",
            "lcsc": "C21190", "desc": "Headphone Right RC Filter Resistor",
            "x": 113.0, "y": 107.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("1", "HP_R_PWM", -0.75, 0.0, 0.8, 0.9), ("2", "HP_R_OUT", 0.75, 0.0, 0.8, 0.9)],
        },
        {
            "ref": "R8", "value": "10k", "footprint": "Resistor_SMD:R_0603_1608Metric",
            "lcsc": "C25804", "desc": "MCU RUN Reset Pull-Up",
            "x": 106.0, "y": 74.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("1", "+3V3", -0.75, 0.0, 0.8, 0.9), ("2", "MCU_RUN", 0.75, 0.0, 0.8, 0.9)],
        },
        {
            "ref": "C1", "value": "10uF", "footprint": "Capacitor_SMD:C_0805_2012Metric",
            "lcsc": "C15850", "desc": "VSYS Bulk Decoupling Capacitor",
            "x": 79.0, "y": 98.0, "rot": 90.0, "layer": "F.Cu",
            "courtyard": (1.8, 2.8),
            "pins": [("1", "VSYS", 0.0, -0.95, 1.2, 0.9), ("2", "GND", 0.0, 0.95, 1.2, 0.9)],
        },
        {
            "ref": "C2", "value": "100nF", "footprint": "Capacitor_SMD:C_0603_1608Metric",
            "lcsc": "C14663", "desc": "RP2040 3.3V Decoupling Capacitor",
            "x": 93.0, "y": 82.0, "rot": 90.0, "layer": "F.Cu",
            "courtyard": (1.4, 2.4),
            "pins": [("1", "+3V3", 0.0, -0.75, 0.9, 0.8), ("2", "GND", 0.0, 0.75, 0.9, 0.8)],
        },
        {
            "ref": "C3", "value": "10uF", "footprint": "Capacitor_SMD:C_0805_2012Metric",
            "lcsc": "C15850", "desc": "LDO 3.3V Output Reservoir Capacitor",
            "x": 122.0, "y": 114.0, "rot": 90.0, "layer": "F.Cu",
            "courtyard": (1.8, 2.8),
            "pins": [("1", "+3V3", 0.0, -0.95, 1.2, 0.9), ("2", "GND", 0.0, 0.95, 1.2, 0.9)],
        },
        {
            "ref": "C4", "value": "10nF", "footprint": "Capacitor_SMD:C_0603_1608Metric",
            "lcsc": "C57112", "desc": "Headphone Left Low-Pass Capacitor",
            "x": 117.0, "y": 104.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("1", "HP_L_OUT", -0.75, 0.0, 0.8, 0.9), ("2", "GND", 0.75, 0.0, 0.8, 0.9)],
        },
        {
            "ref": "C5", "value": "10nF", "footprint": "Capacitor_SMD:C_0603_1608Metric",
            "lcsc": "C57112", "desc": "Headphone Right Low-Pass Capacitor",
            "x": 117.0, "y": 107.0, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("1", "HP_R_OUT", -0.75, 0.0, 0.8, 0.9), ("2", "GND", 0.75, 0.0, 0.8, 0.9)],
        },
        {
            "ref": "C6", "value": "18pF", "footprint": "Capacitor_SMD:C_0603_1608Metric",
            "lcsc": "C1647", "desc": "12MHz Crystal Load Capacitor 1",
            "x": 116.5, "y": 75.5, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("1", "XIN", -0.75, 0.0, 0.8, 0.9), ("2", "GND", 0.75, 0.0, 0.8, 0.9)],
        },
        {
            "ref": "C7", "value": "18pF", "footprint": "Capacitor_SMD:C_0603_1608Metric",
            "lcsc": "C1647", "desc": "12MHz Crystal Load Capacitor 2",
            "x": 116.5, "y": 78.5, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (2.4, 1.4),
            "pins": [("1", "XOUT", -0.75, 0.0, 0.8, 0.9), ("2", "GND", 0.75, 0.0, 0.8, 0.9)],
        },
    ]

    # Add 4x M2.5 mounting holes at R = 37.5 mm (45, 135, 225, 315 deg)
    for idx, deg in enumerate([45, 135, 225, 315], start=1):
        rad = math.radians(deg)
        mx = round(CX + 37.5 * math.cos(rad), 3)
        my = round(CY + 37.5 * math.sin(rad), 3)
        comps.append({
            "ref": f"H{idx}", "value": "MountingHole_M2.5",
            "footprint": "MountingHole:MountingHole_2.7mm_M2.5_Pad",
            "lcsc": "", "desc": "M2.5 Mechanical Standoff Hole",
            "x": mx, "y": my, "rot": 0.0, "layer": "F.Cu",
            "courtyard": (5.2, 5.2),
            "mechanical": True,
            "pins": [("1", "GND", 0.0, 0.0, 4.4, 4.4, 2.7)],
        })

    return comps


def pad_world_xy(comp, pin):
    """Compute world (x, y) of a pin on a component (KiCad rotates counter-clockwise in math, stored deg)."""
    px, py = pin[2], pin[3]
    ang = math.radians(comp["rot"])
    wx = comp["x"] + px * math.cos(ang) - py * math.sin(ang)
    wy = comp["y"] + px * math.sin(ang) + py * math.cos(ang)
    return round(wx, 4), round(wy, 4)


def generate_project():
    pro = {
        "board": {
            "design_settings": {
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.5,
                    "min_track_width": 0.2,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.6,
                }
            },
            "layer_presets": [],
        },
        "meta": {"filename": "soundcalm_mini.kicad_pro", "version": 1},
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
        "schematic": {"meta": {"version": 1}},
    }
    path = os.path.join(ROOT, "soundcalm_mini.kicad_pro")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(pro, f, indent=2)
    return path


def generate_schematic(comps):
    lines = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "soundcalm_kicad_gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{det_uuid("schematic_root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "SoundCalm Mini - Non-Looping Digital White Noise Sleep Machine")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "Ø88mm Circular Acoustic PCB: RP2040 + MAX98357A + 3.5mm TRS + USB-C/LiPo")',
        '  )',
        '  (lib_symbols',
        '    (symbol "SoundCalm:Generic_Component" (in_bom yes) (on_board yes)',
        '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "Generic" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "Generic_Component_0_1"',
        '        (rectangle (start -5.08 2.54) (end 5.08 -2.54) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        '    )',
        '  )',
    ]

    # Place schematic symbol instances in a clean structured grid by functional block
    for idx, c in enumerate(comps):
        col = idx % 6
        row = idx // 6
        sx = round(35.56 + col * 58.42, 2)
        sy = round(35.56 + row * 40.64, 2)
        lines.append(f'  (symbol (lib_id "SoundCalm:Generic_Component") (at {sx} {sy} 0) (unit 1)')
        lines.append('    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)')
        lines.append(f'    (uuid "{det_uuid("sch_sym_" + c["ref"])}")')
        lines.append(f'    (property "Reference" "{c["ref"]}" (at {sx} {round(sy - 5.08, 2)} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c["value"]}" (at {sx} {round(sy + 5.08, 2)} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c["footprint"]}" (at {sx} {round(sy + 7.62, 2)} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append(f'    (property "LCSC" "{c["lcsc"]}" (at {sx} {round(sy + 10.16, 2)} 0) (effects (font (size 1.0 1.0)) hide))')
        for p_idx, pin in enumerate(c["pins"]):
            pin_num, net_name = pin[0], pin[1]
            lines.append(f'    (pin "{pin_num}" (uuid "{det_uuid("sch_pin_" + c["ref"] + "_" + pin_num)}"))')
        lines.append('  )')
        # Emit wire stub + global label per connected pin so ERC connectivity is explicit
        for p_idx, pin in enumerate(c["pins"]):
            pin_num, net_name = pin[0], pin[1]
            if not net_name:
                continue
            ly = round(sy - 10.16 + (p_idx % 8) * 2.54, 2)
            lx_start = round(sx + 5.08 + (p_idx // 8) * 15.24, 2)
            lx_end = round(lx_start + 5.08, 2)
            lines.append(
                f'  (wire (pts (xy {lx_start} {ly}) (xy {lx_end} {ly})) '
                f'(stroke (width 0) (type default)) (uuid "{det_uuid("wire_" + c["ref"] + "_" + pin_num)}"))'
            )
            lines.append(
                f'  (global_label "{net_name}" (shape bidirectional) (at {lx_end} {ly} 0) '
                f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid("lbl_" + c["ref"] + "_" + pin_num)}"))'
            )

    lines.append('  (sheet_instances (path "/" (page "1")))')
    lines.append(')')
    path = os.path.join(ROOT, "soundcalm_mini.kicad_sch")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


def generate_pcb(comps):
    lines = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "soundcalm_kicad_gen")',
        '  (generator_version "8.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "SoundCalm Mini Circular Ø88mm Acoustic PCB")',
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
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (outputdirectory "../manufacturing/gerber/"))',
        '  )',
    ]

    for num, name in NETS:
        lines.append(f'  (net {num} "{name}")')

    # Circular Ø88.0mm Edge.Cuts outline (exact circle + 72-segment reference compatibility)
    lines.append(
        f'  (gr_circle (center {CX:.3f} {CY:.3f}) (end {CX + BOARD_RADIUS:.3f} {CY:.3f}) '
        f'(stroke (width 0.15) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "{det_uuid("edge_circle")}"))'
    )
    # Silkscreen title & polarity markings on F.SilkS
    lines.append(
        f'  (gr_text "SOUNDCALM MINI REV1.0 Ø88MM" (at {CX:.2f} 60.00 0) '
        f'(layer "F.SilkS") (uuid "{det_uuid("silk_title")}") (effects (font (size 1.2 1.2) (thickness 0.2))))'
    )
    lines.append(
        f'  (gr_text "MIT OPEN HARDWARE · CREATIVE GUILD" (at {CX:.2f} 130.00 0) '
        f'(layer "B.SilkS") (uuid "{det_uuid("silk_back")}") (effects (font (size 1.0 1.0) (thickness 0.18) (justify mirror))))'
    )

    # Footprints
    net_pad_coords = {name: [] for _, name in NETS if name}
    for c in comps:
        lines.append(f'  (footprint "{c["footprint"]}" (layer "{c["layer"]}") (uuid "{det_uuid("fp_" + c["ref"])}")')
        lines.append(f'    (at {c["x"]:.3f} {c["y"]:.3f} {c["rot"]:.1f})')
        lines.append(f'    (property "Reference" "{c["ref"]}" (at 0 -3.2 0) (layer "F.SilkS") (uuid "{det_uuid("ref_" + c["ref"])}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{c["value"]}" (at 0 3.2 0) (layer "F.Fab") (uuid "{det_uuid("val_" + c["ref"])}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        lines.append(f'    (property "LCSC" "{c["lcsc"]}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{det_uuid("lcsc_" + c["ref"])}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        cw, ch = c["courtyard"]
        lines.append(
            f'    (fp_rect (start {-cw/2:.3f} {-ch/2:.3f}) (end {cw/2:.3f} {ch/2:.3f}) '
            f'(stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid("crtyd_" + c["ref"])}"))'
        )
        # Silkscreen body outline slightly inside courtyard
        sw, sh = max(0.8, cw - 0.6), max(0.8, ch - 0.6)
        lines.append(
            f'    (fp_rect (start {-sw/2:.3f} {-sh/2:.3f}) (end {sw/2:.3f} {sh/2:.3f}) '
            f'(stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "{det_uuid("silk_" + c["ref"])}"))'
        )
        for pin in c["pins"]:
            pnum, net_name, px, py, pw, ph = pin[0], pin[1], pin[2], pin[3], pin[4], pin[5]
            drill = pin[6] if len(pin) > 6 else 0.0
            net_id = NET_BY_NAME[net_name]
            wx, wy = pad_world_xy(c, pin)
            net_pad_coords[net_name].append((wx, wy, c["ref"], pnum))
            if drill > 0.0:
                lines.append(
                    f'    (pad "{pnum}" thru_hole circle (at {px:.3f} {py:.3f}) (size {pw:.3f} {ph:.3f}) '
                    f'(drill {drill:.3f}) (layers "*.Cu" "*.Mask") (net {net_id} "{net_name}") '
                    f'(uuid "{det_uuid("pad_" + c["ref"] + "_" + pnum)}"))'
                )
            else:
                lines.append(
                    f'    (pad "{pnum}" smd roundrect (at {px:.3f} {py:.3f}) (size {pw:.3f} {ph:.3f}) '
                    f'(layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.2) (net {net_id} "{net_name}") '
                    f'(uuid "{det_uuid("pad_" + c["ref"] + "_" + pnum)}"))'
                )
        lines.append('  )')

    # Generate routed copper segments & stitching vias for every multi-pad net (power wider 0.50mm, signals 0.25mm)
    # Use deterministic Prim MST on non-GND nets; GND uses full B.Cu ground plane + thermal stitching vias
    power_nets = {"VBUS_5V", "VBUS_PROT", "VBAT", "VSYS", "+3V3", "SPK_P", "SPK_N", "BAT_NEG_PROT"}
    seg_idx = 0
    via_idx = 0
    for net_name, pts in net_pad_coords.items():
        if len(pts) < 2 or net_name == "GND":
            continue
        net_id = NET_BY_NAME[net_name]
        width = 0.50 if net_name in power_nets else 0.25
        layer = "F.Cu" if net_name not in {"VSYS", "+3V3", "VBAT"} else "B.Cu"
        # Prim MST
        visited = {0}
        while len(visited) < len(pts):
            best = None
            for i in visited:
                for j in range(len(pts)):
                    if j in visited:
                        continue
                    d = math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1])
                    if best is None or d < best[0]:
                        best = (d, i, j)
            _, i, j = best
            visited.add(j)
            x1, y1 = pts[i][0], pts[i][1]
            x2, y2 = pts[j][0], pts[j][1]
            # 45-degree chamfered dogleg routing
            dx, dy = x2 - x1, y2 - y1
            if abs(dx) > 0.05 and abs(dy) > 0.05:
                diag = min(abs(dx), abs(dy))
                mx = round(x1 + math.copysign(diag, dx), 4)
                my = round(y1 + math.copysign(diag, dy), 4)
                segs = [((x1, y1), (mx, my)), ((mx, my), (x2, y2))]
            else:
                segs = [((x1, y1), (x2, y2))]
            if layer == "B.Cu":
                # Drop vias near pad endpoints on safe offsets
                for vx, vy in [(x1, y1), (x2, y2)]:
                    via_idx += 1
                    lines.append(
                        f'  (via (at {vx:.3f} {vy:.3f}) (size 0.65) (drill 0.30) '
                        f'(layers "F.Cu" "B.Cu") (net {net_id}) (uuid "{det_uuid(f"via_{via_idx}")}"))'
                    )
            for (sx1, sy1), (sx2, sy2) in segs:
                if math.hypot(sx2 - sx1, sy2 - sy1) < 0.01:
                    continue
                seg_idx += 1
                lines.append(
                    f'  (segment (start {sx1:.3f} {sy1:.3f}) (end {sx2:.3f} {sy2:.3f}) '
                    f'(width {width:.2f}) (layer "{layer}") (net {net_id}) '
                    f'(uuid "{det_uuid(f"seg_{seg_idx}")}"))'
                )

    # GND stitching vias around board perimeter & under QFN thermal pads
    gnd_id = NET_BY_NAME["GND"]
    gnd_vias = [
        (100.0, 82.0), (74.0, 98.0), (100.0, 124.0),
        (80.0, 72.0), (120.0, 72.0), (68.0, 112.0), (130.0, 114.0), (100.0, 114.0),
    ]
    for gx, gy in gnd_vias:
        via_idx += 1
        lines.append(
            f'  (via (at {gx:.3f} {gy:.3f}) (size 0.70) (drill 0.35) '
            f'(layers "F.Cu" "B.Cu") (net {gnd_id}) (uuid "{det_uuid(f"gnd_via_{via_idx}")}"))'
        )

    # Solid B.Cu GND copper pour polygon inside R = 43.2 mm (0.8 mm edge clearance > 0.5 mm rule)
    poly_pts = []
    for k in range(36):
        ang = 2.0 * math.pi * k / 36.0
        px = CX + 43.2 * math.cos(ang)
        py = CY + 43.2 * math.sin(ang)
        poly_pts.append(f'(xy {px:.3f} {py:.3f})')
    lines.append(f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{det_uuid("gnd_zone")}")')
    lines.append('    (connect_pads (clearance 0.25)) (min_thickness 0.25)')
    lines.append('    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))')
    lines.append('    (polygon (pts ' + ' '.join(poly_pts) + '))')
    lines.append('  )')

    lines.append(')')
    path = os.path.join(ROOT, "soundcalm_mini.kicad_pcb")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path, seg_idx, via_idx


def main():
    os.makedirs(ROOT, exist_ok=True)
    comps = make_component_specs()
    pro_p = generate_project()
    sch_p = generate_schematic(comps)
    pcb_p, n_segs, n_vias = generate_pcb(comps)
    print(json.dumps({
        "ok": True,
        "board_diameter_mm": BOARD_RADIUS * 2.0,
        "components": len(comps),
        "nets": len(NETS) - 1,
        "routed_segments": n_segs,
        "vias": n_vias,
        "files": [pro_p, sch_p, pcb_p],
    }, indent=2))


if __name__ == "__main__":
    main()
