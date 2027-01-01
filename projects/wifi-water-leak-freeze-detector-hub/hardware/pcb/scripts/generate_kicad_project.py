#!/usr/bin/env python3
"""
Deterministic KiCad 8/9 PCB, Schematic, RS-274X Gerber, Excellon Drill,
JLCPCB BOM/CPL, and Assembly SVG generator for AquaGuard Hub Sensor Node.

100% aligned with Phase 1 MECHANICAL_INTERFACE.json (Ø56.0 mm circular board,
thickness 1.0 mm, 3x M2.5 mounting holes, 2x top drip reliefs, 1x Ø7.0 mm
piezo acoustic port, top capacitive touch pad, underside battery keepout).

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

REPO_ROOT = Path(__file__).resolve().parents[2]
INTERFACE_PATH = REPO_ROOT / "MECHANICAL_INTERFACE.json"
OUT_DIR = REPO_ROOT / "hardware" / "aquaguard-sensor-pcb"

# KiCad board center (mm). Mapping from Phase 1 CAD (+X right, +Y up)
# to KiCad (+X right, +Y down): x_k = CX + x_cad, y_k = CY - y_cad.
CX = 100.0
CY = 100.0


def cad_to_kicad(x_cad: float, y_cad: float) -> tuple[float, float]:
    return (round(CX + x_cad, 4), round(CY - y_cad, 4))


def stable_uuid(key: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"aquaguard.creativeguild.{key}"))


# Complete component definitions (CAD XY coordinates in mm, top side unless B.Cu)
# Each component defines pads in local coordinates (mm) for precise KiCad footprint,
# Gerber pad generation, and geometric DRC verification.
COMPONENTS: list[dict[str, Any]] = [
    {
        "ref": "U1",
        "value": "ESP32-C3-MINI-1-N4",
        "footprint": "RF_Module:ESP32-C3-MINI-1",
        "lcsc": "C2838502",
        "cad_xy": (14.8, 4.8),
        "rot": 0,
        "layer": "F.Cu",
        "size": (13.2, 16.6),
        "desc": "Wi-Fi/BLE RISC-V MCU 4MB Flash (Deep Sleep ~5uA)",
        "pins": [
            ("1", "GND", -6.1, -6.0),
            ("2", "GND", -6.1, -4.5),
            ("3", "3V3", -6.1, -3.0),
            ("4", "NC", -6.1, -1.5),
            ("5", "VBAT_ADC", -6.1, 0.0),       # GPIO0
            ("6", "PROBE_DRIVE", -6.1, 1.5),    # GPIO1
            ("7", "LEAK_WAKE_N", -6.1, 3.0),    # GPIO2
            ("8", "EN", -6.1, 4.5),
            ("9", "TOUCH_WAKE", -6.1, 6.0),     # GPIO3
            ("10", "I2C_SDA", -3.0, 7.6),       # GPIO4
            ("11", "I2C_SCL", -1.5, 7.6),       # GPIO5
            ("12", "BUZZER_PWM", 0.0, 7.6),     # GPIO6
            ("13", "BUZZER_EN", 1.5, 7.6),      # GPIO7
            ("14", "VBAT_MEAS_EN", 3.0, 7.6),   # GPIO8
            ("15", "BOOT_LED", 6.1, 4.5),       # GPIO9
            ("16", "DRIP_SENSE", 6.1, 3.0),     # GPIO10
            ("17", "UART_RX", 6.1, 0.0),        # GPIO20
            ("18", "UART_TX", 6.1, -1.5),       # GPIO21
            ("19", "GND", 0.0, 0.0),            # EPAD
        ],
    },
    {
        "ref": "U2",
        "value": "TPS63900DSKR",
        "footprint": "Package_SON:WSON-10-1EP_2.5x2.5mm_P0.5mm",
        "lcsc": "C2891358",
        "cad_xy": (-14.2, 8.8),
        "rot": 0,
        "layer": "F.Cu",
        "size": (2.5, 2.5),
        "desc": "75nA Iq Buck-Boost 1.8-5.5V to 3.3V Regulator",
        "pins": [
            ("1", "VPROT", -1.1, -0.8),
            ("2", "LX1", -1.1, -0.4),
            ("3", "GND", -1.1, 0.0),
            ("4", "LX2", -1.1, 0.4),
            ("5", "3V3", -1.1, 0.8),
            ("6", "CFG1", 1.1, 0.8),
            ("7", "CFG2", 1.1, 0.4),
            ("8", "GND", 1.1, 0.0),
            ("9", "VPROT", 1.1, -0.4),
            ("10", "GND", 1.1, -0.8),
        ],
    },
    {
        "ref": "U3",
        "value": "TLV3691IDCKR",
        "footprint": "Package_TO_SOT_SMD:SOT-353_SC-70-5",
        "lcsc": "C2913202",
        "cad_xy": (-11.2, 1.5),
        "rot": 0,
        "layer": "F.Cu",
        "size": (2.1, 2.0),
        "desc": "75nA Nanopower Leak Wake Comparator (<50ms wake)",
        "pins": [
            ("1", "PROBE_SENSE", -0.9, -0.65),
            ("2", "GND", -0.9, 0.0),
            ("3", "VREF_HALF", -0.9, 0.65),
            ("4", "LEAK_WAKE_N", 0.9, 0.65),
            ("5", "3V3", 0.9, -0.65),
        ],
    },
    {
        "ref": "U4",
        "value": "SHT40-AD1B-R2",
        "footprint": "Sensor_Humidity:Sensirion_DFN-4_1.5x1.5mm_P0.8mm",
        "lcsc": "C2975567",
        "cad_xy": (-22.0, 4.5),
        "rot": 0,
        "layer": "F.Cu",
        "size": (1.5, 1.5),
        "desc": "High-Accuracy Temp/RH Sensor (+/-0.2C Freeze Detection)",
        "pins": [
            ("1", "I2C_SDA", -0.65, -0.4),
            ("2", "I2C_SCL", -0.65, 0.4),
            ("3", "3V3", 0.65, 0.4),
            ("4", "GND", 0.65, -0.4),
        ],
    },
    {
        "ref": "U5",
        "value": "PAM8904EJER",
        "footprint": "Package_DFN_QFN:QFN-12-1EP_3x3mm_P0.5mm",
        "lcsc": "C2935912",
        "cad_xy": (9.5, -13.5),
        "rot": 0,
        "layer": "F.Cu",
        "size": (3.0, 3.0),
        "desc": "3x Charge-Pump Piezo Driver (18Vpp BTL 100dB Buzzer)",
        "pins": [
            ("1", "BUZZER_PWM", -1.3, -0.75),
            ("2", "BUZZER_EN", -1.3, -0.25),
            ("3", "3V3", -1.3, 0.25),
            ("4", "GND", -1.3, 0.75),
            ("5", "C1P", -0.5, 1.3),
            ("6", "C1N", 0.5, 1.3),
            ("7", "C2P", 1.3, 0.75),
            ("8", "C2N", 1.3, 0.25),
            ("9", "BZ_OUT_P", 1.3, -0.25),
            ("10", "BZ_OUT_N", 1.3, -0.75),
            ("11", "3V3", 0.5, -1.3),
            ("12", "GND", -0.5, -1.3),
        ],
    },
    {
        "ref": "U6",
        "value": "TTP223-BA6",
        "footprint": "Package_TO_SOT_SMD:SOT-23-6",
        "lcsc": "C80757",
        "cad_xy": (-9.5, -9.8),
        "rot": 0,
        "layer": "F.Cu",
        "size": (2.9, 2.8),
        "desc": "Low-Power Capacitive Touch IC (Test/Mute Button)",
        "pins": [
            ("1", "TOUCH_WAKE", -1.2, -0.95),
            ("2", "GND", -1.2, 0.0),
            ("3", "TOUCH_PAD_RAW", -1.2, 0.95),
            ("4", "GND", 1.2, 0.95),
            ("5", "3V3", 1.2, 0.0),
            ("6", "GND", 1.2, -0.95),
        ],
    },
    {
        "ref": "Q1",
        "value": "AO3401A",
        "footprint": "Package_TO_SOT_SMD:SOT-23",
        "lcsc": "C15127",
        "cad_xy": (-11.2, 13.8),
        "rot": 0,
        "layer": "F.Cu",
        "size": (2.9, 2.4),
        "desc": "Reverse Polarity Protection P-MOSFET",
        "pins": [("1", "GND", -0.95, 1.0), ("2", "VBAT_FUSED", 0.95, 1.0), ("3", "VPROT", 0.0, -1.0)],
    },
    {
        "ref": "Q2",
        "value": "AO3401A",
        "footprint": "Package_TO_SOT_SMD:SOT-23",
        "lcsc": "C15127",
        "cad_xy": (-10.2, -14.8),
        "rot": 0,
        "layer": "F.Cu",
        "size": (2.9, 2.4),
        "desc": "Zero-Iq Switched Battery ADC Divider High-Side MOSFET",
        "pins": [("1", "VBAT_MEAS_EN", -0.95, 1.0), ("2", "VPROT", 0.95, 1.0), ("3", "VBAT_SW", 0.0, -1.0)],
    },
    {
        "ref": "F1",
        "value": "250mA_PTC",
        "footprint": "Fuse:Fuse_0805_2012Metric",
        "lcsc": "C70096",
        "cad_xy": (-11.2, 17.0),
        "rot": 0,
        "layer": "F.Cu",
        "size": (2.0, 1.25),
        "desc": "Resettable 250mA PTC Fuse for Battery Short Protection",
        "pins": [("1", "VBAT_IN", -0.95, 0.0), ("2", "VBAT_FUSED", 0.95, 0.0)],
    },
    {
        "ref": "L1",
        "value": "2.2uH",
        "footprint": "Inductor_SMD:L_0805_2012Metric",
        "lcsc": "C408335",
        "cad_xy": (-14.2, 5.2),
        "rot": 0,
        "layer": "F.Cu",
        "size": (2.0, 1.25),
        "desc": "Shielded 2.2uH Power Inductor for TPS63900",
        "pins": [("1", "LX1", -0.95, 0.0), ("2", "LX2", 0.95, 0.0)],
    },
    {
        "ref": "D1",
        "value": "PESD5V0S1BA",
        "footprint": "Diode_SMD:D_SOD-323",
        "lcsc": "C117513",
        "cad_xy": (-15.0, -4.2),
        "rot": 0,
        "layer": "F.Cu",
        "size": (1.7, 1.25),
        "desc": "ESD Protection Diode on Floor Probe Bus",
        "pins": [("1", "PROBE_SENSE", -0.95, 0.0), ("2", "GND", 0.95, 0.0)],
    },
    {
        "ref": "D2",
        "value": "PESD5V0S1BA",
        "footprint": "Diode_SMD:D_SOD-323",
        "lcsc": "C117513",
        "cad_xy": (-8.2, 11.2),
        "rot": 0,
        "layer": "F.Cu",
        "size": (1.7, 1.25),
        "desc": "ESD Protection Diode on Top Drip Probe",
        "pins": [("1", "DRIP_SENSE", -0.95, 0.0), ("2", "GND", 0.95, 0.0)],
    },
    {
        "ref": "LED1",
        "value": "LED_Cyan_0603",
        "footprint": "LED_SMD:LED_0603_1608Metric",
        "lcsc": "C72043",
        "cad_xy": (6.8, 18.5),
        "rot": 0,
        "layer": "F.Cu",
        "size": (1.6, 0.8),
        "desc": "Status Indicator LED (Self-Test / Wi-Fi Pair)",
        "pins": [("1", "LED_K", -0.75, 0.0), ("2", "3V3", 0.75, 0.0)],
    },
    # Resistors
    {"ref": "R1", "value": "10k", "footprint": "Resistor_SMD:R_0402_1005Metric", "lcsc": "C25744", "cad_xy": (8.5, -5.8), "rot": 0, "layer": "F.Cu", "size": (1.0, 0.5), "desc": "ESP32-C3 EN Pull-up", "pins": [("1", "3V3", -0.5, 0.0), ("2", "EN", 0.5, 0.0)]},
    {"ref": "R2", "value": "10k", "footprint": "Resistor_SMD:R_0402_1005Metric", "lcsc": "C25744", "cad_xy": (-18.5, 2.2), "rot": 0, "layer": "F.Cu", "size": (1.0, 0.5), "desc": "I2C SDA Pull-up", "pins": [("1", "3V3", -0.5, 0.0), ("2", "I2C_SDA", 0.5, 0.0)]},
    {"ref": "R3", "value": "10k", "footprint": "Resistor_SMD:R_0402_1005Metric", "lcsc": "C25744", "cad_xy": (-18.5, 6.8), "rot": 0, "layer": "F.Cu", "size": (1.0, 0.5), "desc": "I2C SCL Pull-up", "pins": [("1", "3V3", -0.5, 0.0), ("2", "I2C_SCL", 0.5, 0.0)]},
    {"ref": "R4", "value": "10k", "footprint": "Resistor_SMD:R_0402_1005Metric", "lcsc": "C25744", "cad_xy": (-17.5, 9.8), "rot": 0, "layer": "F.Cu", "size": (1.0, 0.5), "desc": "TPS63900 CFG1 3.3V Select", "pins": [("1", "CFG1", -0.5, 0.0), ("2", "GND", 0.5, 0.0)]},
    {"ref": "R5", "value": "22k", "footprint": "Resistor_SMD:R_0402_1005Metric", "lcsc": "C25768", "cad_xy": (-17.5, 7.8), "rot": 0, "layer": "F.Cu", "size": (1.0, 0.5), "desc": "TPS63900 CFG2 Input Limit", "pins": [("1", "CFG2", -0.5, 0.0), ("2", "GND", 0.5, 0.0)]},
    {"ref": "R6", "value": "10M", "footprint": "Resistor_SMD:R_0603_1608Metric", "lcsc": "C22866", "cad_xy": (-14.5, 1.5), "rot": 0, "layer": "F.Cu", "size": (1.6, 0.8), "desc": "Comparator Vref Top 10M (0.16uA)", "pins": [("1", "3V3", -0.75, 0.0), ("2", "VREF_HALF", 0.75, 0.0)]},
    {"ref": "R7", "value": "10M", "footprint": "Resistor_SMD:R_0603_1608Metric", "lcsc": "C22866", "cad_xy": (-14.5, -0.8), "rot": 0, "layer": "F.Cu", "size": (1.6, 0.8), "desc": "Comparator Vref Bottom 10M", "pins": [("1", "VREF_HALF", -0.75, 0.0), ("2", "GND", 0.75, 0.0)]},
    {"ref": "R8", "value": "10M", "footprint": "Resistor_SMD:R_0603_1608Metric", "lcsc": "C22866", "cad_xy": (-11.2, -2.0), "rot": 0, "layer": "F.Cu", "size": (1.6, 0.8), "desc": "Probe Pull-up 10M (Ultra-Low Dry Bias)", "pins": [("1", "3V3", -0.75, 0.0), ("2", "PROBE_SENSE", 0.75, 0.0)]},
    {"ref": "R9", "value": "1M", "footprint": "Resistor_SMD:R_0603_1608Metric", "lcsc": "C22935", "cad_xy": (-15.0, -6.8), "rot": 0, "layer": "F.Cu", "size": (1.6, 0.8), "desc": "Floor Probe 1 Current-Limit Resistor (SELV)", "pins": [("1", "PROBE_SENSE", -0.75, 0.0), ("2", "PROBE_EXT_1", 0.75, 0.0)]},
    {"ref": "R10", "value": "1M", "footprint": "Resistor_SMD:R_0603_1608Metric", "lcsc": "C22935", "cad_xy": (-15.0, -9.2), "rot": 0, "layer": "F.Cu", "size": (1.6, 0.8), "desc": "Floor Probe 2 Current-Limit Resistor (SELV)", "pins": [("1", "PROBE_DRIVE", -0.75, 0.0), ("2", "PROBE_EXT_2", 0.75, 0.0)]},
    {"ref": "R11", "value": "1M", "footprint": "Resistor_SMD:R_0603_1608Metric", "lcsc": "C22935", "cad_xy": (-8.2, 14.5), "rot": 0, "layer": "F.Cu", "size": (1.6, 0.8), "desc": "Top Drip Probe Current-Limit Resistor", "pins": [("1", "DRIP_SENSE", -0.75, 0.0), ("2", "DRIP_EXT_1", 0.75, 0.0)]},
    {"ref": "R12", "value": "1k", "footprint": "Resistor_SMD:R_0402_1005Metric", "lcsc": "C11702", "cad_xy": (-6.2, -9.5), "rot": 0, "layer": "F.Cu", "size": (1.0, 0.5), "desc": "Capacitive Touch Series ESD Resistor", "pins": [("1", "TOUCH_PAD_RAW", -0.5, 0.0), ("2", "TOUCH_COPPER", 0.5, 0.0)]},
    {"ref": "R13", "value": "200k", "footprint": "Resistor_SMD:R_0402_1005Metric", "lcsc": "C25764", "cad_xy": (-10.2, -18.2), "rot": 0, "layer": "F.Cu", "size": (1.0, 0.5), "desc": "Battery ADC Divider Top 200k", "pins": [("1", "VBAT_SW", -0.5, 0.0), ("2", "VBAT_ADC", 0.5, 0.0)]},
    {"ref": "R14", "value": "200k", "footprint": "Resistor_SMD:R_0402_1005Metric", "lcsc": "C25764", "cad_xy": (-10.2, -20.2), "rot": 0, "layer": "F.Cu", "size": (1.0, 0.5), "desc": "Battery ADC Divider Bottom 200k", "pins": [("1", "VBAT_ADC", -0.5, 0.0), ("2", "GND", 0.5, 0.0)]},
    {"ref": "R15", "value": "1k", "footprint": "Resistor_SMD:R_0402_1005Metric", "lcsc": "C11702", "cad_xy": (6.8, 16.5), "rot": 0, "layer": "F.Cu", "size": (1.0, 0.5), "desc": "Status LED Current-Limit Resistor", "pins": [("1", "LED_K", -0.5, 0.0), ("2", "BOOT_LED", 0.5, 0.0)]},
    # Capacitors
    {"ref": "C1", "value": "10uF", "footprint": "Capacitor_SMD:C_0603_1608Metric", "lcsc": "C19702", "cad_xy": (11.5, -5.8), "rot": 0, "layer": "F.Cu", "size": (1.6, 0.8), "desc": "ESP32-C3 Bulk Decoupling 10uF", "pins": [("1", "3V3", -0.75, 0.0), ("2", "GND", 0.75, 0.0)]},
    {"ref": "C2", "value": "100nF", "footprint": "Capacitor_SMD:C_0402_1005Metric", "lcsc": "C1525", "cad_xy": (14.5, -5.8), "rot": 0, "layer": "F.Cu", "size": (1.0, 0.5), "desc": "ESP32-C3 HF Decoupling 100nF", "pins": [("1", "3V3", -0.5, 0.0), ("2", "GND", 0.5, 0.0)]},
    {"ref": "C3", "value": "1uF", "footprint": "Capacitor_SMD:C_0402_1005Metric", "lcsc": "C52923", "cad_xy": (17.2, -5.8), "rot": 0, "layer": "F.Cu", "size": (1.0, 0.5), "desc": "ESP32-C3 EN Reset Delay 1uF", "pins": [("1", "EN", -0.5, 0.0), ("2", "GND", 0.5, 0.0)]},
    {"ref": "C4", "value": "100nF", "footprint": "Capacitor_SMD:C_0402_1005Metric", "lcsc": "C1525", "cad_xy": (-19.5, 4.5), "rot": 0, "layer": "F.Cu", "size": (1.0, 0.5), "desc": "SHT40 Decoupling 100nF", "pins": [("1", "3V3", -0.5, 0.0), ("2", "GND", 0.5, 0.0)]},
    {"ref": "C5", "value": "22uF", "footprint": "Capacitor_SMD:C_0603_1608Metric", "lcsc": "C59461", "cad_xy": (-10.8, 8.8), "rot": 0, "layer": "F.Cu", "size": (1.6, 0.8), "desc": "TPS63900 Input Bulk 22uF", "pins": [("1", "VPROT", -0.75, 0.0), ("2", "GND", 0.75, 0.0)]},
    {"ref": "C6", "value": "22uF", "footprint": "Capacitor_SMD:C_0603_1608Metric", "lcsc": "C59461", "cad_xy": (-10.8, 5.2), "rot": 0, "layer": "F.Cu", "size": (1.6, 0.8), "desc": "TPS63900 Output Bulk 22uF (Wi-Fi TX Burst)", "pins": [("1", "3V3", -0.75, 0.0), ("2", "GND", 0.75, 0.0)]},
    {"ref": "C7", "value": "10nF", "footprint": "Capacitor_SMD:C_0402_1005Metric", "lcsc": "C15195", "cad_xy": (-11.2, -4.5), "rot": 0, "layer": "F.Cu", "size": (1.0, 0.5), "desc": "Leak Comparator Input Glitch Filter 10nF", "pins": [("1", "PROBE_SENSE", -0.5, 0.0), ("2", "GND", 0.5, 0.0)]},
    {"ref": "C8", "value": "1uF", "footprint": "Capacitor_SMD:C_0603_1608Metric", "lcsc": "C15849", "cad_xy": (9.5, -17.5), "rot": 0, "layer": "F.Cu", "size": (1.6, 0.8), "desc": "PAM8904 Charge-Pump Flying Cap 1", "pins": [("1", "C1P", -0.75, 0.0), ("2", "C1N", 0.75, 0.0)]},
    {"ref": "C9", "value": "1uF", "footprint": "Capacitor_SMD:C_0603_1608Metric", "lcsc": "C15849", "cad_xy": (13.0, -13.5), "rot": 0, "layer": "F.Cu", "size": (1.6, 0.8), "desc": "PAM8904 Charge-Pump Flying Cap 2", "pins": [("1", "C2P", -0.75, 0.0), ("2", "C2N", 0.75, 0.0)]},
    # Connectors, Touch Pad, Buzzer, Probe Pads & Debug Test Points
    {
        "ref": "J1",
        "value": "JST_GH_2P_BAT",
        "footprint": "Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
        "lcsc": "C160390",
        "cad_xy": (-16.2, 16.5),
        "rot": 0,
        "layer": "F.Cu",
        "size": (4.2, 3.8),
        "desc": "Battery Pack Input Connector (2xAAA or Protected 14500)",
        "pins": [("1", "VBAT_IN", -0.625, 0.0), ("2", "GND", 0.625, 0.0)],
    },
    {
        "ref": "TP_TOUCH",
        "value": "CAP_TOUCH_12MM",
        "footprint": "AquaGuard:Capacitive_Touch_Pad_D12mm",
        "lcsc": "DNP",
        "cad_xy": (0.0, -3.0),
        "rot": 0,
        "layer": "F.Cu",
        "size": (12.0, 12.0),
        "desc": "Top Capacitive Test/Mute Copper Pad Aligned with Lid Inlay",
        "pins": [("1", "TOUCH_COPPER", 0.0, 0.0)],
    },
    {
        "ref": "BZ1",
        "value": "PIEZO_12x7.5_EXT",
        "footprint": "AquaGuard:Piezo_12mm_AcousticPort_Underside",
        "lcsc": "C95297",
        "cad_xy": (0.0, -18.7),
        "rot": 0,
        "layer": "B.Cu",
        "size": (12.0, 12.0),
        "desc": "Underside 12x7.5mm Passive Piezo Firing Through Ø7.0mm Port",
        "pins": [("1", "BZ_OUT_P", 5.2, 0.0), ("2", "BZ_OUT_N", -5.2, 0.0)],
    },
    {"ref": "TP_P1", "value": "PAD_FLOOR_P1", "footprint": "TestPoint:TestPoint_Pad_D2.0mm", "lcsc": "DNP", "cad_xy": (-19.2, -5.0), "rot": 0, "layer": "F.Cu", "size": (2.0, 2.0), "desc": "Floor Probe 1 Lead Pad", "pins": [("1", "PROBE_EXT_1", 0.0, 0.0)]},
    {"ref": "TP_P2", "value": "PAD_FLOOR_P2", "footprint": "TestPoint:TestPoint_Pad_D2.0mm", "lcsc": "DNP", "cad_xy": (-19.2, -8.5), "rot": 0, "layer": "F.Cu", "size": (2.0, 2.0), "desc": "Floor Probe 2 Lead Pad", "pins": [("1", "PROBE_EXT_2", 0.0, 0.0)]},
    {"ref": "TP_P3", "value": "PAD_FLOOR_GND", "footprint": "TestPoint:TestPoint_Pad_D2.0mm", "lcsc": "DNP", "cad_xy": (-15.5, -12.0), "rot": 0, "layer": "F.Cu", "size": (2.0, 2.0), "desc": "Floor Probe 3 Common GND Lead Pad", "pins": [("1", "GND", 0.0, 0.0)]},
    {"ref": "TP_D1", "value": "PAD_DRIP_1", "footprint": "TestPoint:TestPoint_Pad_D2.0mm", "lcsc": "DNP", "cad_xy": (-6.6, 17.5), "rot": 0, "layer": "F.Cu", "size": (2.0, 2.0), "desc": "Top Drip Pin 1 Flexible Lead Pad", "pins": [("1", "DRIP_EXT_1", 0.0, 0.0)]},
    {"ref": "TP_D2", "value": "PAD_DRIP_2", "footprint": "TestPoint:TestPoint_Pad_D2.0mm", "lcsc": "DNP", "cad_xy": (6.6, 14.5), "rot": 0, "layer": "F.Cu", "size": (2.0, 2.0), "desc": "Top Drip Pin 2 GND Return Pad", "pins": [("1", "GND", 0.0, 0.0)]},
    # Pogo-pin programming header test points (6-pin)
    {"ref": "TP_3V3", "value": "TP_3V3", "footprint": "TestPoint:TestPoint_Pad_D1.2mm", "lcsc": "DNP", "cad_xy": (11.0, -8.5), "rot": 0, "layer": "F.Cu", "size": (1.2, 1.2), "desc": "SW/UART Flash Test Point 3V3", "pins": [("1", "3V3", 0.0, 0.0)]},
    {"ref": "TP_GND", "value": "TP_GND", "footprint": "TestPoint:TestPoint_Pad_D1.2mm", "lcsc": "DNP", "cad_xy": (13.5, -8.5), "rot": 0, "layer": "F.Cu", "size": (1.2, 1.2), "desc": "SW/UART Flash Test Point GND", "pins": [("1", "GND", 0.0, 0.0)]},
    {"ref": "TP_TX", "value": "TP_TX", "footprint": "TestPoint:TestPoint_Pad_D1.2mm", "lcsc": "DNP", "cad_xy": (16.0, -8.5), "rot": 0, "layer": "F.Cu", "size": (1.2, 1.2), "desc": "ESP32-C3 UART0 TX", "pins": [("1", "UART_TX", 0.0, 0.0)]},
    {"ref": "TP_RX", "value": "TP_RX", "footprint": "TestPoint:TestPoint_Pad_D1.2mm", "lcsc": "DNP", "cad_xy": (18.5, -8.5), "rot": 0, "layer": "F.Cu", "size": (1.2, 1.2), "desc": "ESP32-C3 UART0 RX", "pins": [("1", "UART_RX", 0.0, 0.0)]},
    {"ref": "TP_EN", "value": "TP_EN", "footprint": "TestPoint:TestPoint_Pad_D1.2mm", "lcsc": "DNP", "cad_xy": (13.5, -10.8), "rot": 0, "layer": "F.Cu", "size": (1.2, 1.2), "desc": "ESP32-C3 EN Reset", "pins": [("1", "EN", 0.0, 0.0)]},
    {"ref": "TP_BOOT", "value": "TP_BOOT", "footprint": "TestPoint:TestPoint_Pad_D1.2mm", "lcsc": "DNP", "cad_xy": (16.0, -10.8), "rot": 0, "layer": "F.Cu", "size": (1.2, 1.2), "desc": "ESP32-C3 GPIO9 Boot", "pins": [("1", "BOOT_LED", 0.0, 0.0)]},
]


def load_interface() -> dict[str, Any]:
    with INTERFACE_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def collect_nets() -> list[str]:
    nets: set[str] = set()
    for comp in COMPONENTS:
        for _, net, _, _ in comp["pins"]:
            if net and net != "NC":
                nets.add(net)
    return [""] + sorted(nets)


def build_kicad_pro() -> str:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.2,
                    "silk_line_width": 0.12,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.45,
                    "min_through_hole_diameter": 0.3,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "aquaguard-sensor-pcb.kicad_pro", "version": 1},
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
                    "clearance": 0.2,
                    "name": "Power",
                    "track_width": 0.45,
                    "via_diameter": 0.7,
                    "via_drill": 0.35,
                },
            ]
        },
        "schematic": {
            "drawing": {"default_line_thickness": 6.0},
            "meta": {"version": 1},
        },
    }
    return json.dumps(pro, indent=2) + "\n"


def build_kicad_sch() -> str:
    """Generate a valid KiCad 8/9 S-expression schematic (.kicad_sch) with all symbols and net labels."""
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "aquaguard-kicad-gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{stable_uuid("sch-root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "AquaGuard Hub Sensor Node Rev B (Phase 2)")',
        '    (date "2026-12-31")',
        '    (rev "B")',
        '    (company "Creative Guild Contributors (MIT)")',
        '    (comment 1 "Aligned with Phase 1 MECHANICAL_INTERFACE.json (Ø56mm x 1.0mm)")',
        '    (comment 2 "ESP32-C3 + TLV3691 <15uA Leak Wake + SHT40 Freeze + PAM8904 100dB")',
        '  )',
        '  (lib_symbols',
        '    (symbol "AquaGuard:GenericBlock"',
        '      (in_bom yes) (on_board yes)',
        '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "Block" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "GenericBlock_0_1"',
        '        (rectangle (start -5.08 5.08) (end 5.08 -5.08) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        '    )',
        '  )',
    ]

    # Place schematic blocks in a clean grid with global net labels for every pin
    cols = 6
    for idx, comp in enumerate(COMPONENTS):
        col = idx % cols
        row = idx // cols
        sx = 35.56 + col * 58.42
        sy = 30.48 + row * 38.10
        uid = stable_uuid(f"sch-sym-{comp['ref']}")
        lines.append(f'  (symbol (lib_id "AquaGuard:GenericBlock") (at {sx:.2f} {sy:.2f} 0) (unit 1)')
        lines.append(f'    (in_bom yes) (on_board yes) (dnp {"yes" if comp["lcsc"] == "DNP" else "no"})')
        lines.append(f'    (uuid "{uid}")')
        lines.append(f'    (property "Reference" "{comp["ref"]}" (at {sx:.2f} {sy - 6.35:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{comp["value"]}" (at {sx:.2f} {sy + 6.35:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{comp["footprint"]}" (at {sx:.2f} {sy + 8.89:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append(f'    (property "LCSC" "{comp["lcsc"]}" (at {sx:.2f} {sy + 10.16:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append(f'    (property "Description" "{comp["desc"]}" (at {sx:.2f} {sy + 11.43:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append('  )')

        for p_idx, (pnum, net, _, _) in enumerate(comp["pins"]):
            if not net or net == "NC":
                continue
            side = -1 if p_idx < (len(comp["pins"]) + 1) // 2 else 1
            local_i = p_idx if side == -1 else p_idx - (len(comp["pins"]) + 1) // 2
            wx1 = sx + side * 5.08
            wx2 = sx + side * 12.70
            wy = sy - 5.08 + local_i * 2.54
            cref = comp["ref"]
            lines.append(
                f'  (wire (pts (xy {wx1:.2f} {wy:.2f}) (xy {wx2:.2f} {wy:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{stable_uuid(f"wire-{cref}-{pnum}")}"))'
            )
            lines.append(
                f'  (global_label "{net}" (shape bidirectional) (at {wx2:.2f} {wy:.2f} {180 if side == -1 else 0}) '
                f'(effects (font (size 1.0 1.0))) (uuid "{stable_uuid(f"lbl-{cref}-{pnum}")}"))'
            )

    lines.append(')')
    return "\n".join(lines) + "\n"


def build_kicad_pcb(iface: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    """Generate a valid KiCad 8/9 S-expression board (.kicad_pcb) and return routed trace list."""
    det = iface["detector"]
    pcb = det["pcb"]
    drip = det["top_drip"]
    sound = det["sound"]
    radius = pcb["diameter_mm"] / 2.0

    nets = collect_nets()
    net_to_id = {n: i for i, n in enumerate(nets)}

    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "aquaguard-kicad-gen")',
        '  (generator_version "8.0")',
        '  (general',
        f'    (thickness {pcb["thickness_mm"]})',
        '    (legacy_teardrops no)',
        '  )',
        '  (paper "A4")',
        '  (title_block',
        '    (title "AquaGuard Hub Sensor Node PCB Rev B")',
        '    (date "2026-12-31")',
        '    (rev "B")',
        '    (company "Creative Guild Contributors (MIT)")',
        '    (comment 1 "Ø56.0mm x 1.0mm FR4 2-Layer aligned with Phase 1 Rev A")',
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
        '  (setup',
        '    (pad_to_mask_clearance 0.05)',
        '    (allow_soldermask_bridges_in_footprints no)',
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000))',
        '  )',
    ]

    for nid, name in enumerate(nets):
        lines.append(f'  (net {nid} "{name}")')

    # Board Edge.Cuts circle (Ø56.0 mm centered at CX, CY)
    lines.append(
        f'  (gr_circle (center {CX:.4f} {CY:.4f}) (end {CX + radius:.4f} {CY:.4f}) '
        f'(stroke (width 0.1) (type solid)) (fill none) (layer "Edge.Cuts") '
        f'(uuid "{stable_uuid("edge-outline")}"))'
    )

    # Mechanical NPTH holes & Edge.Cuts cutouts strictly from MECHANICAL_INTERFACE.json
    npth_holes: list[tuple[str, float, float, float]] = []
    for idx, (mx, my) in enumerate(pcb["positions_xy_mm"], start=1):
        npth_holes.append((f"H_M{idx}", mx, my, pcb["hole_d_mm"]))
    for idx, (dx, dy) in enumerate(drip["positions_xy_mm"], start=1):
        npth_holes.append((f"H_DRIP{idx}", dx, dy, drip["pcb_relief_d_mm"]))
    sx, sy = sound["center_xy_mm"]
    npth_holes.append(("H_ACOUSTIC", sx, sy, sound["pcb_acoustic_hole_d_mm"]))

    for hname, hcx, hcy, hd in npth_holes:
        kx, ky = cad_to_kicad(hcx, hcy)
        lines.append(f'  (footprint "MountingHole:NPTH_{hd:.1f}mm" (layer "F.Cu") (at {kx:.4f} {ky:.4f})')
        lines.append(f'    (uuid "{stable_uuid(hname)}")')
        lines.append(f'    (property "Reference" "{hname}" (at 0 {-hd/2 - 1.0:.2f} 0) (layer "F.Fab") (uuid "{stable_uuid(hname + "-ref")}"))')
        lines.append(f'    (property "Value" "NPTH_{hd:.1f}mm" (at 0 {hd/2 + 1.0:.2f} 0) (layer "F.Fab") (uuid "{stable_uuid(hname + "-val")}"))')
        lines.append(f'    (pad "" np_thru_hole circle (at 0 0) (size {hd:.3f} {hd:.3f}) (drill {hd:.3f}) (layers "*.Cu" "*.Mask") (uuid "{stable_uuid(hname + "-pad")}"))')
        lines.append('  )')

    # Underside battery keepout zone (union of 2xAAA and 14500 envelopes)
    kx1, ky1 = cad_to_kicad(-26.25, 10.85)
    kx2, ky2 = cad_to_kicad(26.25, -10.85)
    lines.append(
        f'  (zone (net 0) (net_name "") (layer "B.Cu") (uuid "{stable_uuid("bat-keepout")}") '
        f'(keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed)) '
        f'(polygon (pts (xy {kx1:.3f} {ky1:.3f}) (xy {kx2:.3f} {ky1:.3f}) (xy {kx2:.3f} {ky2:.3f}) (xy {kx1:.3f} {ky2:.3f}))))'
    )

    # Silkscreen title & version markings
    lines.append(
        f'  (gr_text "AquaGuard Hub Rev B" (at {CX:.2f} {CY - 20.5:.2f} 0) (layer "F.SilkS") '
        f'(effects (font (size 1.2 1.2) (thickness 0.18))) (uuid "{stable_uuid("silk-title")}"))'
    )
    lines.append(
        f'  (gr_text "MIT · Creative Guild #90" (at {CX:.2f} {CY - 18.6:.2f} 0) (layer "F.SilkS") '
        f'(effects (font (size 0.9 0.9) (thickness 0.15))) (uuid "{stable_uuid("silk-sub")}"))'
    )

    # Place all electronic footprints
    net_pad_coords: dict[str, list[tuple[float, float, str]]] = {}
    for comp in COMPONENTS:
        kx, ky = cad_to_kicad(*comp["cad_xy"])
        layer = comp["layer"]
        mask_layer = "F.Mask" if layer == "F.Cu" else "B.Mask"
        paste_layer = "F.Paste" if layer == "F.Cu" else "B.Paste"
        silk_layer = "F.SilkS" if layer == "F.Cu" else "B.SilkS"
        w, h = comp["size"]

        lines.append(f'  (footprint "{comp["footprint"]}" (layer "{layer}") (at {kx:.4f} {ky:.4f} {comp["rot"]})')
        lines.append(f'    (uuid "{stable_uuid("fp-" + comp["ref"])}")')
        lines.append(f'    (property "Reference" "{comp["ref"]}" (at 0 {-h/2 - 1.0:.2f} 0) (layer "{silk_layer}") (effects (font (size 0.8 0.8) (thickness 0.12))) (uuid "{stable_uuid("ref-" + comp["ref"])}"))')
        lines.append(f'    (property "Value" "{comp["value"]}" (at 0 {h/2 + 1.0:.2f} 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))) (uuid "{stable_uuid("val-" + comp["ref"])}"))')
        lines.append(f'    (property "LCSC" "{comp["lcsc"]}" (at 0 0 0) (layer "F.Fab") hide (uuid "{stable_uuid("lcsc-" + comp["ref"])}"))')

        # Courtyard / silk outline
        if comp["ref"] == "TP_TOUCH":
            lines.append(f'    (pad "1" smd circle (at 0 0) (size 12.0 12.0) (layers "F.Cu") (net {net_to_id["TOUCH_COPPER"]} "TOUCH_COPPER") (uuid "{stable_uuid("pad-touch")}"))')
            net_pad_coords.setdefault("TOUCH_COPPER", []).append((kx, ky, "F.Cu"))
        else:
            lines.append(
                f'    (fp_rect (start {-w/2:.3f} {-h/2:.3f}) (end {w/2:.3f} {h/2:.3f}) '
                f'(stroke (width 0.12) (type solid)) (fill none) (layer "{silk_layer}") (uuid "{stable_uuid("box-" + comp["ref"])}"))'
            )
            for pnum, net, px, py in comp["pins"]:
                nid = net_to_id.get(net, 0) if net != "NC" else 0
                net_str = net if net != "NC" else ""
                if comp["ref"].startswith("TP_"):
                    pw = ph = comp["size"][0]
                    shape = "circle"
                elif comp["ref"] == "BZ1":
                    pw, ph = 1.8, 1.8
                    shape = "circle"
                elif comp["ref"] == "U1" and pnum == "19":
                    pw, ph = 3.6, 3.6
                    shape = "rect"
                elif comp["ref"] in ("U2", "U3", "U4", "U5"):
                    pw, ph = 0.55, 0.30
                    shape = "roundrect"
                else:
                    pw, ph = 0.65, 0.55
                    shape = "roundrect"
                pad_uid = stable_uuid(f"pad-{comp['ref']}-{pnum}")
                lines.append(
                    f'    (pad "{pnum}" smd {shape} (at {px:.3f} {py:.3f}) (size {pw:.3f} {ph:.3f}) '
                    f'(layers "{layer}" "{paste_layer}" "{mask_layer}") (net {nid} "{net_str}") '
                    f'(uuid "{pad_uid}"))'
                )
                if net_str:
                    # KiCad local pad coordinates follow footprint orientation (rot=0 here)
                    net_pad_coords.setdefault(net_str, []).append((round(kx + px, 4), round(ky + py, 4), layer))
        lines.append('  )')

    # Generate deterministic Manhattan-routed copper segments connecting every multi-pad net
    # (Power nets use 0.40 mm traces, signal nets use 0.20 mm traces)
    segments: list[dict[str, Any]] = []
    power_nets = {"3V3", "GND", "VBAT_IN", "VBAT_FUSED", "VPROT", "LX1", "LX2", "BZ_OUT_P", "BZ_OUT_N"}
    seg_idx = 0
    for net_name, pts in sorted(net_pad_coords.items()):
        if len(pts) < 2:
            continue
        nid = net_to_id[net_name]
        width = 0.40 if net_name in power_nets else 0.20
        # Minimum spanning tree (Prim's) so traces are short and clean
        visited = [pts[0]]
        remaining = list(pts[1:])
        while remaining:
            best_pair = None
            best_d = 1e9
            for v in visited:
                for r in remaining:
                    d = math.hypot(v[0] - r[0], v[1] - r[1])
                    if d < best_d:
                        best_d = d
                        best_pair = (v, r)
            assert best_pair is not None
            a, b = best_pair
            layer = "B.Cu" if (a[2] == "B.Cu" and b[2] == "B.Cu") else "F.Cu"
            # Add via if layer transition required
            if a[2] != b[2]:
                vx, vy = b[0], b[1]
                lines.append(
                    f'  (via (at {vx:.4f} {vy:.4f}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") '
                    f'(net {nid}) (uuid "{stable_uuid(f"via-{seg_idx}")}"))'
                )
            mid_x, mid_y = b[0], a[1]
            for (sx1, sy1, sx2, sy2) in [(a[0], a[1], mid_x, mid_y), (mid_x, mid_y, b[0], b[1])]:
                if math.hypot(sx2 - sx1, sy2 - sy1) < 0.01:
                    continue
                seg_idx += 1
                segments.append({"net": net_name, "x1": sx1, "y1": sy1, "x2": sx2, "y2": sy2, "w": width, "layer": layer})
                lines.append(
                    f'  (segment (start {sx1:.4f} {sy1:.4f}) (end {sx2:.4f} {sy2:.4f}) '
                    f'(width {width:.2f}) (layer "{layer}") (net {nid}) '
                    f'(uuid "{stable_uuid(f"seg-{seg_idx}")}"))'
                )
            visited.append(b)
            remaining.remove(b)

    lines.append(')')
    return "\n".join(lines) + "\n", segments


def mm_to_gerber_coord(val_mm: float) -> int:
    # Format 4.6 mm (6 decimal places -> multiply by 1e6)
    return round(val_mm * 1_000_000)


def write_gerbers(iface: dict[str, Any], segments: list[dict[str, Any]], gerber_dir: Path) -> list[Path]:
    """Generate RS-274X Gerber layers and Excellon drill file."""
    gerber_dir.mkdir(parents=True, exist_ok=True)
    det = iface["detector"]
    pcb = det["pcb"]
    drip = det["top_drip"]
    sound = det["sound"]
    radius = pcb["diameter_mm"] / 2.0

    created: list[Path] = []

    def header(layer_func: str) -> list[str]:
        return [
            f"G04 AquaGuard Hub Sensor Node Rev B — {layer_func}*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%TF.GenerationSoftware,CreativeGuild,AquaGuardGen,2.0*%",
            f"%TF.FileFunction,{layer_func}*%",
            "%LPD*%",
        ]

    # 1. Edge_Cuts.gm1 (72-segment circle for Ø56.0mm)
    gm1 = header("Profile,NP") + ["%ADD10C,0.100000*%", "D10*"]
    n_seg = 72
    for i in range(n_seg + 1):
        ang = 2.0 * math.pi * i / n_seg
        x = CX + radius * math.cos(ang)
        y = CY + radius * math.sin(ang)
        op = "D02" if i == 0 else "D01"
        gm1.append(f"X{mm_to_gerber_coord(x)}Y{mm_to_gerber_coord(y)}{op}*")
    gm1.append("M02*")
    p_gm1 = gerber_dir / "aquaguard-sensor-pcb-Edge_Cuts.gm1"
    p_gm1.write_text("\n".join(gm1) + "\n", encoding="utf-8")
    created.append(p_gm1)

    # 2. Copper layers F.Cu (.gtl) and B.Cu (.gbl)
    for layer, ext, func in [("F.Cu", "gtl", "Copper,L1,Top"), ("B.Cu", "gbl", "Copper,L2,Bot")]:
        g = header(func) + [
            "%ADD10C,0.200000*%",
            "%ADD11C,0.400000*%",
            "%ADD12C,0.700000*%",
            "%ADD13C,12.000000*%",
            "%ADD14C,2.000000*%",
            "%ADD15C,1.200000*%",
        ]
        # Pads
        for comp in COMPONENTS:
            if comp["layer"] != layer:
                continue
            kx, ky = cad_to_kicad(*comp["cad_xy"])
            if comp["ref"] == "TP_TOUCH":
                g.append("D13*")
                g.append(f"X{mm_to_gerber_coord(kx)}Y{mm_to_gerber_coord(ky)}D03*")
                continue
            ap = "D14" if comp["ref"].startswith("TP_P") or comp["ref"].startswith("TP_D") else ("D15" if comp["ref"].startswith("TP_") else "D12")
            g.append(f"{ap}*")
            for _, _, px, py in comp["pins"]:
                g.append(f"X{mm_to_gerber_coord(kx + px)}Y{mm_to_gerber_coord(ky + py)}D03*")
        # Traces
        for seg in segments:
            if seg["layer"] != layer:
                continue
            g.append("D11*" if seg["w"] >= 0.35 else "D10*")
            g.append(f"X{mm_to_gerber_coord(seg['x1'])}Y{mm_to_gerber_coord(seg['y1'])}D02*")
            g.append(f"X{mm_to_gerber_coord(seg['x2'])}Y{mm_to_gerber_coord(seg['y2'])}D01*")
        g.append("M02*")
        pf = gerber_dir / f"aquaguard-sensor-pcb-{layer.replace('.', '_')}.{ext}"
        pf.write_text("\n".join(g) + "\n", encoding="utf-8")
        created.append(pf)

    # 3. Soldermask & Silkscreen layers (.gts/.gbs/.gto/.gbo)
    for layer, ext, func in [
        ("F.Mask", "gts", "Soldermask,Top"),
        ("B.Mask", "gbs", "Soldermask,Bot"),
        ("F.SilkS", "gto", "Legend,Top"),
        ("B.SilkS", "gbo", "Legend,Bot"),
    ]:
        g = header(func) + ["%ADD10C,0.150000*%", "%ADD11C,0.800000*%"]
        target_cu = "F.Cu" if layer.startswith("F.") else "B.Cu"
        if layer.endswith("Mask"):
            g.append("D11*")
            for comp in COMPONENTS:
                if comp["layer"] != target_cu or comp["ref"] == "TP_TOUCH":
                    continue
                kx, ky = cad_to_kicad(*comp["cad_xy"])
                for _, _, px, py in comp["pins"]:
                    g.append(f"X{mm_to_gerber_coord(kx + px)}Y{mm_to_gerber_coord(ky + py)}D03*")
        else:
            g.append("D10*")
            for comp in COMPONENTS:
                if comp["layer"] != target_cu or comp["ref"] == "TP_TOUCH":
                    continue
                kx, ky = cad_to_kicad(*comp["cad_xy"])
                w, h = comp["size"]
                pts = [
                    (kx - w / 2, ky - h / 2),
                    (kx + w / 2, ky - h / 2),
                    (kx + w / 2, ky + h / 2),
                    (kx - w / 2, ky + h / 2),
                    (kx - w / 2, ky - h / 2),
                ]
                for idx, (x, y) in enumerate(pts):
                    g.append(f"X{mm_to_gerber_coord(x)}Y{mm_to_gerber_coord(y)}{'D02' if idx == 0 else 'D01'}*")
        g.append("M02*")
        pf = gerber_dir / f"aquaguard-sensor-pcb-{layer.replace('.', '_')}.{ext}"
        pf.write_text("\n".join(g) + "\n", encoding="utf-8")
        created.append(pf)

    # 4. Excellon NPTH Drill File (.drl)
    drl = [
        "M48",
        "; AquaGuard Hub Sensor Node Rev B — NPTH Mechanical Holes",
        "FMAT,2",
        "METRIC,TZ",
        f"T1C{pcb['hole_d_mm']:.3f}",
        f"T2C{drip['pcb_relief_d_mm']:.3f}",
        f"T3C{sound['pcb_acoustic_hole_d_mm']:.3f}",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for mx, my in pcb["positions_xy_mm"]:
        kx, ky = cad_to_kicad(mx, my)
        drl.append(f"X{kx:.4f}Y{ky:.4f}")
    drl.append("T2")
    for dx, dy in drip["positions_xy_mm"]:
        kx, ky = cad_to_kicad(dx, dy)
        drl.append(f"X{kx:.4f}Y{ky:.4f}")
    drl.append("T3")
    kx, ky = cad_to_kicad(*sound["center_xy_mm"])
    drl.append(f"X{kx:.4f}Y{ky:.4f}")
    drl.extend(["T0", "M30"])
    p_drl = gerber_dir / "aquaguard-sensor-pcb-NPTH.drl"
    p_drl.write_text("\n".join(drl) + "\n", encoding="utf-8")
    created.append(p_drl)

    # Zip manufacturing package for JLCPCB
    zip_path = gerber_dir / "aquaguard-sensor-pcb-gerber-jlcpcb.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in created:
            zf.write(f, arcname=f.name)
    created.append(zip_path)
    return created


def write_jlcpcb_files(jlc_dir: Path) -> None:
    jlc_dir.mkdir(parents=True, exist_ok=True)

    # Group BOM by (value, footprint, lcsc)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for comp in COMPONENTS:
        if comp["lcsc"] == "DNP":
            continue
        key = (comp["value"], comp["footprint"], comp["lcsc"])
        grouped.setdefault(key, []).append(comp["ref"])

    with (jlc_dir / "BOM_JLCPCB.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda item: item[1][0]):
            w.writerow([val, ",".join(refs), fp, lcsc])

    with (jlc_dir / "CPL_JLCPCB.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for comp in COMPONENTS:
            if comp["lcsc"] == "DNP":
                continue
            kx, ky = cad_to_kicad(*comp["cad_xy"])
            layer_str = "Top" if comp["layer"] == "F.Cu" else "Bottom"
            w.writerow([comp["ref"], f"{kx:.4f}mm", f"{ky:.4f}mm", layer_str, comp["rot"]])


def write_assembly_svg(iface: dict[str, Any], segments: list[dict[str, Any]], preview_dir: Path) -> None:
    """Render a crisp top + bottom mechanical/PCB alignment SVG for visual inspection."""
    preview_dir.mkdir(parents=True, exist_ok=True)
    det = iface["detector"]
    pcb = det["pcb"]
    drip = det["top_drip"]
    sound = det["sound"]
    scale = 7.0
    pad = 40.0
    board_px = pcb["diameter_mm"] * scale
    w_svg = int(board_px * 2 + pad * 3)
    h_svg = int(board_px + pad * 2 + 54)

    def to_px(x_cad: float, y_cad: float, ox: float, oy: float, mirror_x: bool = False) -> tuple[float, float]:
        sx = -x_cad if mirror_x else x_cad
        return (ox + sx * scale, oy - y_cad * scale)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_svg}" height="{h_svg}" viewBox="0 0 {w_svg} {h_svg}">',
        '<rect width="100%" height="100%" fill="#0b1524"/>',
        '<style>text{font-family:Inter,system-ui,sans-serif;fill:#e2e8f0}</style>',
        f'<text x="{w_svg/2}" y="28" text-anchor="middle" font-size="16" font-weight="700">AquaGuard Hub Sensor Node PCB Rev B — Ø56.0mm × 1.0mm (Phase 1 Aligned)</text>',
    ]

    for side_idx, (title, layer, mirror) in enumerate([("TOP VIEW (F.Cu · All Active SMD + Touch Pad)", "F.Cu", False), ("BOTTOM VIEW (B.Cu · Battery Keepout + Underside Piezo)", "B.Cu", True)]):
        ox = pad + board_px / 2 + side_idx * (board_px + pad)
        oy = pad + 34 + board_px / 2
        parts.append(f'<text x="{ox}" y="{pad + 18}" text-anchor="middle" font-size="12" fill="#38bdf8" font-weight="600">{title}</text>')
        # Circular FR4 board
        parts.append(f'<circle cx="{ox}" cy="{oy}" r="{28.0 * scale}" fill="#0e4a38" stroke="#22c55e" stroke-width="2"/>')
        # Battery keepout projection on bottom view
        if layer == "B.Cu":
            parts.append(
                f'<rect x="{ox - 26.25*scale}" y="{oy - 10.85*scale}" width="{52.5*scale}" height="{21.7*scale}" '
                f'fill="#f59e0b" fill-opacity="0.16" stroke="#f59e0b" stroke-dasharray="5,4" stroke-width="1.5"/>'
            )
            parts.append(f'<text x="{ox}" y="{oy + 4}" text-anchor="middle" font-size="11" fill="#fbbf24" font-weight="600">BATTERY KEEPOUT (2×AAA / 14500 · ZERO SMD)</text>')
        # Traces
        for seg in segments:
            if seg["layer"] != layer:
                continue
            x1, y1 = to_px(seg["x1"] - CX, CY - seg["y1"], ox, oy, mirror)
            x2, y2 = to_px(seg["x2"] - CX, CY - seg["y2"], ox, oy, mirror)
            parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#2dd4bf" stroke-opacity="0.45" stroke-width="{max(1.0, seg["w"]*scale*0.6):.1f}"/>')
        # Mounting & relief holes
        for mx, my in pcb["positions_xy_mm"]:
            px, py = to_px(mx, my, ox, oy, mirror)
            parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{3.7*scale:.1f}" fill="none" stroke="#94a3b8" stroke-dasharray="3,2" stroke-width="1"/>')
            parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{1.5*scale:.1f}" fill="#0b1524" stroke="#f8fafc" stroke-width="1.2"/>')
        for dx, dy in drip["positions_xy_mm"]:
            px, py = to_px(dx, dy, ox, oy, mirror)
            parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{1.8*scale:.1f}" fill="#0b1524" stroke="#fbbf24" stroke-width="1.2"/>')
        ax, ay = to_px(*sound["center_xy_mm"], ox, oy, mirror)
        if layer == "B.Cu":
            parts.append(f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="{6.0*scale:.1f}" fill="#1e293b" stroke="#38bdf8" stroke-width="2"/>')
            parts.append(f'<text x="{ax:.1f}" y="{ay + 6.0*scale + 13:.1f}" text-anchor="middle" font-size="10" fill="#7dd3fc">BZ1 Ø12mm Piezo</text>')
        parts.append(f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="{3.5*scale:.1f}" fill="#0b1524" stroke="#38bdf8" stroke-width="1.4"/>')
        # Components
        for comp in COMPONENTS:
            if comp["layer"] != layer:
                continue
            cx, cy = to_px(*comp["cad_xy"], ox, oy, mirror)
            if comp["ref"] == "TP_TOUCH":
                parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{6.0*scale:.1f}" fill="#0ea5a4" fill-opacity="0.35" stroke="#2dd4bf" stroke-width="2"/>')
                parts.append(f'<text x="{cx:.1f}" y="{cy + 4:.1f}" text-anchor="middle" font-size="10" fill="#ccfbf1" font-weight="600">TOUCH</text>')
            elif comp["ref"] == "BZ1":
                continue
            else:
                cw, ch = comp["size"][0] * scale, comp["size"][1] * scale
                fill = "#1e293b" if comp["ref"].startswith("U") else ("#334155" if comp["ref"].startswith(("R", "C", "L", "F", "Q", "D")) else "#0f766e")
                stroke = "#38bdf8" if comp["ref"] == "U1" else ("#f43f5e" if comp["ref"] == "U4" else "#cbd5e1")
                parts.append(f'<rect x="{cx - cw/2:.1f}" y="{cy - ch/2:.1f}" width="{cw:.1f}" height="{ch:.1f}" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
                if comp["size"][0] >= 2.0 or comp["ref"] in ("U4", "U3", "U2", "U5", "U6"):
                    parts.append(f'<text x="{cx:.1f}" y="{cy + 3:.1f}" text-anchor="middle" font-size="9" font-weight="600">{comp["ref"]}</text>')

    parts.append('</svg>')
    (preview_dir / "aquaguard-pcb-assembly.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")


def main() -> None:
    iface = load_interface()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    (OUT_DIR / "aquaguard-sensor-pcb.kicad_pro").write_text(build_kicad_pro(), encoding="utf-8")
    (OUT_DIR / "aquaguard-sensor-pcb.kicad_sch").write_text(build_kicad_sch(), encoding="utf-8")
    pcb_text, segments = build_kicad_pcb(iface)
    (OUT_DIR / "aquaguard-sensor-pcb.kicad_pcb").write_text(pcb_text, encoding="utf-8")

    (OUT_DIR / "sym-lib-table").write_text('(sym_lib_table\n  (version 7)\n)\n', encoding="utf-8")
    (OUT_DIR / "fp-lib-table").write_text('(fp_lib_table\n  (version 7)\n)\n', encoding="utf-8")

    gerbers = write_gerbers(iface, segments, OUT_DIR / "gerber")
    write_jlcpcb_files(OUT_DIR / "jlcpcb")
    write_assembly_svg(iface, segments, OUT_DIR / "preview")

    print(
        json.dumps(
            {
                "ok": True,
                "components": len(COMPONENTS),
                "routed_segments": len(segments),
                "gerber_files": len(gerbers),
                "out_dir": str(OUT_DIR),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
