#!/usr/bin/env python3
"""Deterministic KiCad 8 schematic & BOM generator for GROW-02 Remote Garden Waterer.

Generates:
  - hardware/kicad/grow02_controller.kicad_pro
  - hardware/kicad/grow02_controller.kicad_sch       (Root hierarchical sheet)
  - hardware/kicad/sheet_mcu_power.kicad_sch         (ESP32-WROOM-32E + Solar 12V->3.3V + USB-C + ADC1)
  - hardware/kicad/sheet_valve_driver.kicad_sch      (4-Ch AOD4184A MOSFET Solenoid Driver + Flyback)
  - hardware/bom/BOM.csv                             (LCSC/JLCPCB-ready electronic BOM)
"""

from __future__ import annotations

import csv
import json
import uuid
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
KICAD_DIR = ROOT_DIR / "hardware" / "kicad"
BOM_DIR = ROOT_DIR / "hardware" / "bom"

NS_UUID = uuid.UUID("9b051176-2026-4c28-9202-000000000001")


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(NS_UUID, key))


@dataclass(frozen=True)
class PinDef:
    num: str
    name: str
    x: float
    y: float
    angle: int = 0
    length: float = 2.54
    ptype: str = "passive"


@dataclass(frozen=True)
class SymDef:
    lib_id: str
    ref_prefix: str
    w: float
    h: float
    pins: tuple[PinDef, ...]
    is_power: bool = False


@dataclass(frozen=True)
class CompInst:
    ref: str
    value: str
    lib_id: str
    footprint: str
    lcsc: str
    mpn: str
    desc: str
    unit_cny: float
    x: float
    y: float
    angle: int = 0
    sheet: str = "sheet_mcu_power"
    # Net label attached to each pin number
    pin_nets: tuple[tuple[str, str], ...] = ()


def build_symbol_defs() -> dict[str, SymDef]:
    """Reusable KiCad 8 library symbol definitions with exact grid-aligned pins (2.54mm)."""
    return {
        "Device:R": SymDef(
            "Device:R", "R", 2.54, 5.08,
            (PinDef("1", "~", 0, 3.81, 270, 1.27), PinDef("2", "~", 0, -3.81, 90, 1.27)),
        ),
        "Device:C": SymDef(
            "Device:C", "C", 2.54, 5.08,
            (PinDef("1", "~", 0, 3.81, 270, 1.27), PinDef("2", "~", 0, -3.81, 90, 1.27)),
        ),
        "Device:C_Polarized": SymDef(
            "Device:C_Polarized", "C", 3.81, 5.08,
            (PinDef("1", "+", 0, 3.81, 270, 1.27), PinDef("2", "-", 0, -3.81, 90, 1.27)),
        ),
        "Device:L": SymDef(
            "Device:L", "L", 7.62, 2.54,
            (PinDef("1", "1", -5.08, 0, 0, 1.27), PinDef("2", "2", 5.08, 0, 180, 1.27)),
        ),
        "Device:Polyfuse": SymDef(
            "Device:Polyfuse", "F", 7.62, 2.54,
            (PinDef("1", "~", -5.08, 0, 0, 1.27), PinDef("2", "~", 5.08, 0, 180, 1.27)),
        ),
        "Device:D_Schottky": SymDef(
            "Device:D_Schottky", "D", 5.08, 2.54,
            (PinDef("1", "K", -3.81, 0, 0, 1.27), PinDef("2", "A", 3.81, 0, 180, 1.27)),
        ),
        "Device:D_TVS": SymDef(
            "Device:D_TVS", "D", 2.54, 5.08,
            (PinDef("1", "K", 0, 3.81, 270, 1.27), PinDef("2", "A", 0, -3.81, 90, 1.27)),
        ),
        "Device:LED": SymDef(
            "Device:LED", "LED", 2.54, 5.08,
            (PinDef("1", "K", 0, -3.81, 90, 1.27), PinDef("2", "A", 0, 3.81, 270, 1.27)),
        ),
        "Switch:SW_Push": SymDef(
            "Switch:SW_Push", "SW", 5.08, 2.54,
            (PinDef("1", "1", -3.81, 0, 0, 1.27), PinDef("2", "2", 3.81, 0, 180, 1.27)),
        ),
        "Transistor_FET:Q_NMOS_GDS": SymDef(
            "Transistor_FET:Q_NMOS_GDS", "Q", 5.08, 7.62,
            (
                PinDef("1", "G", -5.08, 0, 0, 2.54, "input"),
                PinDef("2", "D", 2.54, 5.08, 270, 2.54, "passive"),
                PinDef("3", "S", 2.54, -5.08, 90, 2.54, "passive"),
            ),
        ),
        "Transistor_FET:Q_PMOS_GSD": SymDef(
            "Transistor_FET:Q_PMOS_GSD", "Q", 5.08, 7.62,
            (
                PinDef("1", "G", -5.08, 0, 0, 2.54, "input"),
                PinDef("2", "S", 2.54, 5.08, 270, 2.54, "passive"),
                PinDef("3", "D", 2.54, -5.08, 90, 2.54, "passive"),
            ),
        ),
        "Transistor_BJT:MMBT3904": SymDef(
            "Transistor_BJT:MMBT3904", "Q", 5.08, 7.62,
            (
                PinDef("1", "B", -5.08, 0, 0, 2.54, "input"),
                PinDef("2", "E", 2.54, -5.08, 90, 2.54, "passive"),
                PinDef("3", "C", 2.54, 5.08, 270, 2.54, "passive"),
            ),
        ),
        "Connector:Conn_01x02": SymDef(
            "Connector:Conn_01x02", "J", 5.08, 7.62,
            (
                PinDef("1", "Pin_1", 5.08, 1.27, 180, 2.54),
                PinDef("2", "Pin_2", 5.08, -1.27, 180, 2.54),
            ),
        ),
        "Connector:Conn_01x04": SymDef(
            "Connector:Conn_01x04", "J", 5.08, 12.7,
            (
                PinDef("1", "Pin_1", 5.08, 3.81, 180, 2.54),
                PinDef("2", "Pin_2", 5.08, 1.27, 180, 2.54),
                PinDef("3", "Pin_3", 5.08, -1.27, 180, 2.54),
                PinDef("4", "Pin_4", 5.08, -3.81, 180, 2.54),
            ),
        ),
        "Connector:Conn_01x06": SymDef(
            "Connector:Conn_01x06", "J", 5.08, 17.78,
            (
                PinDef("1", "Pin_1", 5.08, 6.35, 180, 2.54),
                PinDef("2", "Pin_2", 5.08, 3.81, 180, 2.54),
                PinDef("3", "Pin_3", 5.08, 1.27, 180, 2.54),
                PinDef("4", "Pin_4", 5.08, -1.27, 180, 2.54),
                PinDef("5", "Pin_5", 5.08, -3.81, 180, 2.54),
                PinDef("6", "Pin_6", 5.08, -6.35, 180, 2.54),
            ),
        ),
        "Connector:USB_C_Receptacle_USB2.0_16P": SymDef(
            "Connector:USB_C_Receptacle_USB2.0_16P", "J", 12.7, 20.32,
            (
                PinDef("A1", "GND", 8.89, -7.62, 180, 2.54, "power_in"),
                PinDef("A4", "VBUS", 8.89, 7.62, 180, 2.54, "power_out"),
                PinDef("A5", "CC1", 8.89, 5.08, 180, 2.54, "bidirectional"),
                PinDef("B5", "CC2", 8.89, 2.54, 180, 2.54, "bidirectional"),
                PinDef("A6", "D+", 8.89, 0.0, 180, 2.54, "bidirectional"),
                PinDef("A7", "D-", 8.89, -2.54, 180, 2.54, "bidirectional"),
                PinDef("S1", "SHIELD", 8.89, -5.08, 180, 2.54, "passive"),
            ),
        ),
        "Regulator_Switching:AP63203WU": SymDef(
            "Regulator_Switching:AP63203WU", "U", 15.24, 15.24,
            (
                PinDef("1", "FB", 10.16, -2.54, 180, 2.54, "input"),
                PinDef("2", "EN", -10.16, -2.54, 0, 2.54, "input"),
                PinDef("3", "VIN", -10.16, 5.08, 0, 2.54, "power_in"),
                PinDef("4", "GND", 0.0, -10.16, 90, 2.54, "power_in"),
                PinDef("5", "SW", 10.16, 5.08, 180, 2.54, "power_out"),
                PinDef("6", "BST", 10.16, 0.0, 180, 2.54, "passive"),
            ),
        ),
        "Interface_USB:CH340C": SymDef(
            "Interface_USB:CH340C", "U", 17.78, 22.86,
            (
                PinDef("1", "GND", -11.43, -7.62, 0, 2.54, "power_in"),
                PinDef("2", "TXD", 11.43, 7.62, 180, 2.54, "output"),
                PinDef("3", "RXD", 11.43, 5.08, 180, 2.54, "input"),
                PinDef("4", "V3", -11.43, 2.54, 0, 2.54, "power_out"),
                PinDef("5", "UD+", -11.43, -2.54, 0, 2.54, "bidirectional"),
                PinDef("6", "UD-", -11.43, -5.08, 0, 2.54, "bidirectional"),
                PinDef("13", "DTR#", 11.43, 0.0, 180, 2.54, "output"),
                PinDef("14", "RTS#", 11.43, -2.54, 180, 2.54, "output"),
                PinDef("16", "VCC", -11.43, 7.62, 0, 2.54, "power_in"),
            ),
        ),
        "RF_Module:ESP32-WROOM-32E": SymDef(
            "RF_Module:ESP32-WROOM-32E", "U", 27.94, 48.26,
            (
                PinDef("1", "GND", -16.51, -20.32, 0, 2.54, "power_in"),
                PinDef("2", "3V3", -16.51, 20.32, 0, 2.54, "power_in"),
                PinDef("3", "EN", -16.51, 15.24, 0, 2.54, "input"),
                PinDef("4", "SENSOR_VP/IO36", -16.51, 10.16, 0, 2.54, "input"),
                PinDef("5", "SENSOR_VN/IO39", -16.51, 7.62, 0, 2.54, "input"),
                PinDef("6", "IO34", -16.51, 5.08, 0, 2.54, "input"),
                PinDef("7", "IO35", -16.51, 2.54, 0, 2.54, "input"),
                PinDef("8", "IO32/VBAT", -16.51, -2.54, 0, 2.54, "input"),
                PinDef("9", "IO33/BTN", -16.51, -5.08, 0, 2.54, "bidirectional"),
                PinDef("10", "IO25/SENS_EN", -16.51, -10.16, 0, 2.54, "output"),
                PinDef("11", "IO26/VALVE1", 16.51, 15.24, 180, 2.54, "output"),
                PinDef("12", "IO27/VALVE2", 16.51, 12.70, 180, 2.54, "output"),
                PinDef("16", "IO13/RAIN", -16.51, -15.24, 0, 2.54, "input"),
                PinDef("25", "IO0/BOOT", 16.51, -15.24, 180, 2.54, "bidirectional"),
                PinDef("30", "IO18/VALVE3", 16.51, 10.16, 180, 2.54, "output"),
                PinDef("31", "IO19/VALVE4", 16.51, 7.62, 180, 2.54, "output"),
                PinDef("33", "IO21/SDA", 16.51, 0.0, 180, 2.54, "bidirectional"),
                PinDef("34", "RXD0/IO3", 16.51, -7.62, 180, 2.54, "input"),
                PinDef("35", "TXD0/IO1", 16.51, -10.16, 180, 2.54, "output"),
                PinDef("36", "IO22/SCL", 16.51, -2.54, 180, 2.54, "bidirectional"),
                PinDef("37", "IO23/LED", 16.51, 2.54, 180, 2.54, "output"),
            ),
        ),
    }


def build_components() -> list[CompInst]:
    """Single source of truth for all schematic symbols and electronic BOM items."""
    comps: list[CompInst] = [
        # =================== SHEET 1: MCU & SOLAR POWER (28x51mm carrier) ===================
        # --- 12V Input, Protection & Low-Iq Buck ---
        CompInst(
            "J1", "DC_12V_IN", "Connector:Conn_01x02", "Connector_BarrelJack:BarrelJack_PanelMount_8mm",
            "C431234", "DC-022B-8mm", "12V DC Panel Barrel Jack (GROW-02 R1 Ø8.4mm port)", 1.20,
            22.86, 38.1, 0, "sheet_mcu_power",
            (("1", "+12V_RAW"), ("2", "GND")),
        ),
        CompInst(
            "F1", "3A_16V_PTC", "Device:Polyfuse", "Fuse:Fuse_1812_4532Metric",
            "C70072", "SMD1812P300TF/16", "Resettable PTC Fuse 3A 16V 1812", 0.45,
            55.88, 35.56, 0, "sheet_mcu_power",
            (("1", "+12V_RAW"), ("2", "+12V_FUSED")),
        ),
        CompInst(
            "D5", "SS54", "Device:D_Schottky", "Diode_SMD:D_SMC",
            "C22452", "SS54", "Schottky Reverse-Polarity Diode 40V 5A SMC", 0.32,
            88.90, 35.56, 180, "sheet_mcu_power",
            (("2", "+12V_FUSED"), ("1", "+12V_PROT")),
        ),
        CompInst(
            "D6", "SMBJ15A", "Device:D_TVS", "Diode_SMD:D_SMB",
            "C115091", "SMBJ15A", "TVS Surge Protection Diode 15V 600W SMB", 0.38,
            106.68, 45.72, 0, "sheet_mcu_power",
            (("1", "+12V_PROT"), ("2", "GND")),
        ),
        CompInst(
            "C1", "47uF_25V", "Device:C_Polarized", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm",
            "C134799", "ECA-1EM470", "12V Input Bulk Electrolytic Capacitor 47uF 25V", 0.25,
            124.46, 45.72, 0, "sheet_mcu_power",
            (("1", "+12V_PROT"), ("2", "GND")),
        ),
        CompInst(
            "C2", "100nF_50V", "Device:C", "Capacitor_SMD:C_0603_1608Metric",
            "C14663", "CL10B104KB8NNNC", "12V Input Ceramic Decoupling Capacitor 100nF 50V", 0.02,
            142.24, 45.72, 0, "sheet_mcu_power",
            (("1", "+12V_PROT"), ("2", "GND")),
        ),
        CompInst(
            "D8", "SS34", "Device:D_Schottky", "Diode_SMD:D_SMA",
            "C8678", "SS34", "USB 5V OR-ing Schottky Diode 40V 3A SMA", 0.16,
            165.10, 30.48, 180, "sheet_mcu_power",
            (("2", "+5V_USB"), ("1", "+VIN_BUCK")),
        ),
        CompInst(
            "D9", "SS34", "Device:D_Schottky", "Diode_SMD:D_SMA",
            "C8678", "SS34", "12V Buck OR-ing Schottky Diode 40V 3A SMA", 0.16,
            165.10, 45.72, 180, "sheet_mcu_power",
            (("2", "+12V_PROT"), ("1", "+VIN_BUCK")),
        ),
        CompInst(
            "C6", "10uF_25V", "Device:C", "Capacitor_SMD:C_0805_2012Metric",
            "C15850", "CL21A106KAYNNNE", "Buck Input Ceramic Capacitor 10uF 25V 0805", 0.08,
            187.96, 45.72, 0, "sheet_mcu_power",
            (("1", "+VIN_BUCK"), ("2", "GND")),
        ),
        CompInst(
            "U2", "AP63203WU-7", "Regulator_Switching:AP63203WU", "Package_TO_SOT_SMD:TSOT-23-6",
            "C2071856", "AP63203WU-7", "3.8-32V to 3.3V 2A Low-Iq (22uA) Buck Regulator", 2.40,
            218.44, 43.18, 0, "sheet_mcu_power",
            (("1", "+3V3"), ("2", "+VIN_BUCK"), ("3", "+VIN_BUCK"), ("4", "GND"), ("5", "BUCK_SW"), ("6", "BUCK_BST")),
        ),
        CompInst(
            "C3", "100nF_25V", "Device:C", "Capacitor_SMD:C_0603_1608Metric",
            "C14663", "CL10B104KB8NNNC", "Buck Bootstrap Capacitor 100nF 0603", 0.02,
            246.38, 55.88, 0, "sheet_mcu_power",
            (("1", "BUCK_BST"), ("2", "BUCK_SW")),
        ),
        CompInst(
            "L1", "4.7uH_3A", "Device:L", "Inductor_SMD:L_4020",
            "C167220", "NR4018T4R7M", "Shielded Power Inductor 4.7uH 3A SMD", 0.65,
            264.16, 38.1, 0, "sheet_mcu_power",
            (("1", "BUCK_SW"), ("2", "+3V3")),
        ),
        CompInst(
            "C4", "22uF_10V", "Device:C", "Capacitor_SMD:C_0805_2012Metric",
            "C45783", "CL21A226MPQNNNE", "3.3V Buck Output Ceramic Capacitor 22uF 10V", 0.12,
            292.10, 45.72, 0, "sheet_mcu_power",
            (("1", "+3V3"), ("2", "GND")),
        ),
        CompInst(
            "C5", "22uF_10V", "Device:C", "Capacitor_SMD:C_0805_2012Metric",
            "C45783", "CL21A226MPQNNNE", "3.3V Buck Output Ceramic Capacitor 22uF 10V", 0.12,
            309.88, 45.72, 0, "sheet_mcu_power",
            (("1", "+3V3"), ("2", "GND")),
        ),

        # --- ESP32-WROOM-32E MCU Core ---
        CompInst(
            "U1", "ESP32-WROOM-32E-N4", "RF_Module:ESP32-WROOM-32E", "RF_Module:ESP32-WROOM-32",
            "C701341", "ESP32-WROOM-32E-N4", "ESP32 WiFi/BT Dual-Core MCU Module 4MB Flash", 14.50,
            203.2, 132.08, 0, "sheet_mcu_power",
            (
                ("1", "GND"), ("2", "+3V3"), ("3", "ESP_EN"),
                ("4", "SOIL_ADC_1"), ("5", "SOIL_ADC_2"), ("6", "SOIL_ADC_3"), ("7", "SOIL_ADC_4"),
                ("8", "VBAT_ADC"), ("9", "BTN_WAKE_CFG"), ("10", "SENSOR_PWR_EN"),
                ("11", "VALVE_1_OUT"), ("12", "VALVE_2_OUT"), ("16", "RAIN_SENSE"),
                ("25", "ESP_IO0"), ("30", "VALVE_3_OUT"), ("31", "VALVE_4_OUT"),
                ("33", "I2C_SDA"), ("34", "UART_RXD0"), ("35", "UART_TXD0"),
                ("36", "I2C_SCL"), ("37", "LED_STATUS"),
            ),
        ),
        CompInst(
            "C7", "10uF_10V", "Device:C", "Capacitor_SMD:C_0805_2012Metric",
            "C15850", "CL21A106KAYNNNE", "ESP32 3.3V Bulk Decoupling 10uF", 0.08,
            152.4, 96.52, 0, "sheet_mcu_power",
            (("1", "+3V3"), ("2", "GND")),
        ),
        CompInst(
            "C8", "100nF", "Device:C", "Capacitor_SMD:C_0603_1608Metric",
            "C14663", "CL10B104KB8NNNC", "ESP32 3.3V High-Freq Decoupling 100nF", 0.02,
            165.1, 96.52, 0, "sheet_mcu_power",
            (("1", "+3V3"), ("2", "GND")),
        ),
        CompInst(
            "R1", "10k", "Device:R", "Resistor_SMD:R_0603_1608Metric",
            "C25804", "0603WAF1002T5E", "ESP32 EN Pull-up Resistor 10k 0603", 0.01,
            152.4, 114.3, 0, "sheet_mcu_power",
            (("1", "+3V3"), ("2", "ESP_EN")),
        ),
        CompInst(
            "C9", "1uF", "Device:C", "Capacitor_SMD:C_0603_1608Metric",
            "C15849", "CL10A105KB8NNNC", "ESP32 EN Power-On Reset Delay Cap 1uF", 0.02,
            165.1, 114.3, 0, "sheet_mcu_power",
            (("1", "ESP_EN"), ("2", "GND")),
        ),
        CompInst(
            "SW1", "SW_RESET", "Switch:SW_Push", "Button_Switch_SMD:SW_SPST_TL3342",
            "C318884", "TS-1187A-B-A-B", "Tactile Reset Switch SMD", 0.15,
            139.7, 114.3, 0, "sheet_mcu_power",
            (("1", "ESP_EN"), ("2", "GND")),
        ),
        CompInst(
            "SW2", "SW_WAKE_CFG", "Switch:SW_Push", "Button_Switch_SMD:SW_SPST_TL3342",
            "C318884", "TS-1187A-B-A-B", "EXT0 Deep-Sleep Wake & 3s WiFi Config Button", 0.15,
            139.7, 144.78, 0, "sheet_mcu_power",
            (("1", "BTN_WAKE_CFG"), ("2", "GND")),
        ),
        CompInst(
            "R2", "10k", "Device:R", "Resistor_SMD:R_0603_1608Metric",
            "C25804", "0603WAF1002T5E", "Wake Button Pull-up Resistor 10k", 0.01,
            154.94, 144.78, 0, "sheet_mcu_power",
            (("1", "+3V3"), ("2", "BTN_WAKE_CFG")),
        ),
        CompInst(
            "C10", "100nF", "Device:C", "Capacitor_SMD:C_0603_1608Metric",
            "C14663", "CL10B104KB8NNNC", "Wake Button Hardware Debounce 100nF", 0.02,
            167.64, 144.78, 0, "sheet_mcu_power",
            (("1", "BTN_WAKE_CFG"), ("2", "GND")),
        ),
        CompInst(
            "R3", "1k", "Device:R", "Resistor_SMD:R_0603_1608Metric",
            "C21190", "0603WAF1001T5E", "Status LED Current Limiting Resistor 1k", 0.01,
            259.08, 127.0, 0, "sheet_mcu_power",
            (("1", "LED_STATUS"), ("2", "LED_STAT_A")),
        ),
        CompInst(
            "D7", "LED_GREEN", "Device:LED", "LED_SMD:LED_0805_2012Metric",
            "C2297", "17-215/G6C-BM1N2B/3T", "System/WiFi Status LED Green 0805 (lid visible)", 0.08,
            274.32, 127.0, 0, "sheet_mcu_power",
            (("2", "LED_STAT_A"), ("1", "GND")),
        ),

        # --- USB-C + CH340C Auto-Reset (VBUS-Powered, 0uA Deep Sleep Draw) ---
        CompInst(
            "J2", "USB-C_16P", "Connector:USB_C_Receptacle_USB2.0_16P", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            "C165948", "TYPE-C-31-M-12", "USB-C 16P Receptacle (wires to GROW-02 R1 panel USB-C)", 0.85,
            27.94, 210.82, 0, "sheet_mcu_power",
            (("A1", "GND"), ("A4", "+5V_USB"), ("A5", "USB_CC1"), ("B5", "USB_CC2"), ("A6", "USB_DP"), ("A7", "USB_DM"), ("S1", "GND")),
        ),
        CompInst(
            "R4", "5.1k", "Device:R", "Resistor_SMD:R_0603_1608Metric",
            "C23186", "0603WAF5101T5E", "USB-C CC1 Pulldown 5.1k", 0.01,
            53.34, 200.66, 0, "sheet_mcu_power",
            (("1", "USB_CC1"), ("2", "GND")),
        ),
        CompInst(
            "R5", "5.1k", "Device:R", "Resistor_SMD:R_0603_1608Metric",
            "C23186", "0603WAF5101T5E", "USB-C CC2 Pulldown 5.1k", 0.01,
            66.04, 200.66, 0, "sheet_mcu_power",
            (("1", "USB_CC2"), ("2", "GND")),
        ),
        CompInst(
            "U3", "CH340C", "Interface_USB:CH340C", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
            "C84681", "CH340C", "USB-to-UART Bridge IC (VBUS-only powered, 0uA in sleep)", 2.20,
            96.52, 210.82, 0, "sheet_mcu_power",
            (
                ("1", "GND"), ("2", "UART_RXD0"), ("3", "UART_TXD0"), ("4", "CH340_V3"),
                ("5", "USB_DP"), ("6", "USB_DM"), ("13", "USB_DTR"), ("14", "USB_RTS"), ("16", "+5V_USB"),
            ),
        ),
        CompInst(
            "C18", "100nF", "Device:C", "Capacitor_SMD:C_0603_1608Metric",
            "C14663", "CL10B104KB8NNNC", "CH340C V3 Internal Regulator Decoupling 100nF", 0.02,
            78.74, 226.06, 0, "sheet_mcu_power",
            (("1", "CH340_V3"), ("2", "GND")),
        ),
        CompInst(
            "R6", "10k", "Device:R", "Resistor_SMD:R_0603_1608Metric",
            "C25804", "0603WAF1002T5E", "Auto-Reset Q7 Base Resistor 10k", 0.01,
            132.08, 203.2, 0, "sheet_mcu_power",
            (("1", "USB_RTS"), ("2", "Q7_B")),
        ),
        CompInst(
            "Q7", "MMBT3904", "Transistor_BJT:MMBT3904", "Package_TO_SOT_SMD:SOT-23",
            "C20526", "MMBT3904", "ESP32 Auto-Reset NPN Transistor (EN)", 0.06,
            149.86, 203.2, 0, "sheet_mcu_power",
            (("1", "Q7_B"), ("2", "USB_DTR"), ("3", "ESP_EN")),
        ),
        CompInst(
            "R7", "10k", "Device:R", "Resistor_SMD:R_0603_1608Metric",
            "C25804", "0603WAF1002T5E", "Auto-Reset Q8 Base Resistor 10k", 0.01,
            132.08, 223.52, 0, "sheet_mcu_power",
            (("1", "USB_DTR"), ("2", "Q8_B")),
        ),
        CompInst(
            "Q8", "MMBT3904", "Transistor_BJT:MMBT3904", "Package_TO_SOT_SMD:SOT-23",
            "C20526", "MMBT3904", "ESP32 Auto-Reset NPN Transistor (IO0)", 0.06,
            149.86, 223.52, 0, "sheet_mcu_power",
            (("1", "Q8_B"), ("2", "USB_RTS"), ("3", "ESP_IO0")),
        ),

        # --- Switched 3.3V Soil Sensor Power Gate + 4-Ch RC ADC1 Filters ---
        CompInst(
            "R8", "100k", "Device:R", "Resistor_SMD:R_0603_1608Metric",
            "C25803", "0603WAF1003T5E", "Sensor Power Enable Pulldown 100k", 0.01,
            25.4, 101.6, 0, "sheet_mcu_power",
            (("1", "SENSOR_PWR_EN"), ("2", "GND")),
        ),
        CompInst(
            "Q5", "2N7002", "Transistor_FET:Q_NMOS_GDS", "Package_TO_SOT_SMD:SOT-23",
            "C8545", "2N7002", "Sensor High-Side Switch Driver N-MOSFET SOT-23", 0.08,
            43.18, 101.6, 0, "sheet_mcu_power",
            (("1", "SENSOR_PWR_EN"), ("2", "SENS_PGATE"), ("3", "GND")),
        ),
        CompInst(
            "R9", "100k", "Device:R", "Resistor_SMD:R_0603_1608Metric",
            "C25803", "0603WAF1003T5E", "P-MOSFET Gate Pull-up 100k (default OFF)", 0.01,
            60.96, 93.98, 0, "sheet_mcu_power",
            (("1", "+3V3"), ("2", "SENS_PGATE")),
        ),
        CompInst(
            "Q6", "AO3401A", "Transistor_FET:Q_PMOS_GSD", "Package_TO_SOT_SMD:SOT-23",
            "C15127", "AO3401A", "High-Side Sensor Power Load Switch P-MOSFET 30V 4A", 0.14,
            78.74, 101.6, 0, "sheet_mcu_power",
            (("1", "SENS_PGATE"), ("2", "+3V3"), ("3", "+3V3_SENS")),
        ),
        CompInst(
            "J3", "SOIL_SENSORS_4CH", "Connector:Conn_01x06", "Connector_JST:JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical",
            "C158037", "B6B-XH-A", "4-Channel Capacitive Soil Sensor Header (XH2.54 6P)", 0.35,
            25.4, 144.78, 0, "sheet_mcu_power",
            (("1", "+3V3_SENS"), ("2", "GND"), ("3", "SOIL_RAW_1"), ("4", "SOIL_RAW_2"), ("5", "SOIL_RAW_3"), ("6", "SOIL_RAW_4")),
        ),
        CompInst("R10", "1k", "Device:R", "Resistor_SMD:R_0603_1608Metric", "C21190", "0603WAF1001T5E", "Soil Ch1 ADC RC Filter Resistor 1k", 0.01, 55.88, 129.54, 0, "sheet_mcu_power", (("1", "SOIL_RAW_1"), ("2", "SOIL_ADC_1"))),
        CompInst("C11", "100nF", "Device:C", "Capacitor_SMD:C_0603_1608Metric", "C14663", "CL10B104KB8NNNC", "Soil Ch1 ADC Filter Cap 100nF", 0.02, 71.12, 129.54, 0, "sheet_mcu_power", (("1", "SOIL_ADC_1"), ("2", "GND"))),
        CompInst("R11", "1k", "Device:R", "Resistor_SMD:R_0603_1608Metric", "C21190", "0603WAF1001T5E", "Soil Ch2 ADC RC Filter Resistor 1k", 0.01, 55.88, 144.78, 0, "sheet_mcu_power", (("1", "SOIL_RAW_2"), ("2", "SOIL_ADC_2"))),
        CompInst("C12", "100nF", "Device:C", "Capacitor_SMD:C_0603_1608Metric", "C14663", "CL10B104KB8NNNC", "Soil Ch2 ADC Filter Cap 100nF", 0.02, 71.12, 144.78, 0, "sheet_mcu_power", (("1", "SOIL_ADC_2"), ("2", "GND"))),
        CompInst("R12", "1k", "Device:R", "Resistor_SMD:R_0603_1608Metric", "C21190", "0603WAF1001T5E", "Soil Ch3 ADC RC Filter Resistor 1k", 0.01, 55.88, 160.02, 0, "sheet_mcu_power", (("1", "SOIL_RAW_3"), ("2", "SOIL_ADC_3"))),
        CompInst("C13", "100nF", "Device:C", "Capacitor_SMD:C_0603_1608Metric", "C14663", "CL10B104KB8NNNC", "Soil Ch3 ADC Filter Cap 100nF", 0.02, 71.12, 160.02, 0, "sheet_mcu_power", (("1", "SOIL_ADC_3"), ("2", "GND"))),
        CompInst("R13", "1k", "Device:R", "Resistor_SMD:R_0603_1608Metric", "C21190", "0603WAF1001T5E", "Soil Ch4 ADC RC Filter Resistor 1k", 0.01, 55.88, 175.26, 0, "sheet_mcu_power", (("1", "SOIL_RAW_4"), ("2", "SOIL_ADC_4"))),
        CompInst("C14", "100nF", "Device:C", "Capacitor_SMD:C_0603_1608Metric", "C14663", "CL10B104KB8NNNC", "Soil Ch4 ADC Filter Cap 100nF", 0.02, 71.12, 175.26, 0, "sheet_mcu_power", (("1", "SOIL_ADC_4"), ("2", "GND"))),

        # --- Battery Divider, Rain Input, I2C Expansion, Inter-Board Header ---
        CompInst("R14", "100k_1%", "Device:R", "Resistor_SMD:R_0603_1608Metric", "C25803", "0603WAF1003T5E", "VBAT 12V Divider Top Resistor 100k 1%", 0.01, 342.90, 35.56, 0, "sheet_mcu_power", (("1", "+12V_PROT"), ("2", "VBAT_ADC"))),
        CompInst("R15", "22k_1%", "Device:R", "Resistor_SMD:R_0603_1608Metric", "C31850", "0603WAF2202T5E", "VBAT 12V Divider Bottom Resistor 22k 1%", 0.01, 342.90, 55.88, 0, "sheet_mcu_power", (("1", "VBAT_ADC"), ("2", "GND"))),
        CompInst("C15", "100nF", "Device:C", "Capacitor_SMD:C_0603_1608Metric", "C14663", "CL10B104KB8NNNC", "VBAT ADC Smoothing Capacitor 100nF", 0.02, 365.76, 55.88, 0, "sheet_mcu_power", (("1", "VBAT_ADC"), ("2", "GND"))),

        CompInst("J4", "RAIN_SENSE", "Connector:Conn_01x02", "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical", "C157990", "B2B-XH-A", "Optional Rain/Float Dry-Contact Sensor Header", 0.18, 327.66, 101.6, 0, "sheet_mcu_power", (("1", "RAIN_SENSE"), ("2", "GND"))),
        CompInst("R16", "10k", "Device:R", "Resistor_SMD:R_0603_1608Metric", "C25804", "0603WAF1002T5E", "Rain Sensor Pull-up Resistor 10k", 0.01, 355.60, 101.6, 0, "sheet_mcu_power", (("1", "+3V3"), ("2", "RAIN_SENSE"))),

        CompInst("J5", "I2C_EXP", "Connector:Conn_01x04", "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "C158012", "B4B-XH-A", "I2C Expansion Header (DS3231 / BME280 / INA219)", 0.25, 327.66, 144.78, 0, "sheet_mcu_power", (("1", "+3V3"), ("2", "GND"), ("3", "I2C_SDA"), ("4", "I2C_SCL"))),
        CompInst("R17", "4.7k", "Device:R", "Resistor_SMD:R_0603_1608Metric", "C23162", "0603WAF4701T5E", "I2C SDA Pull-up Resistor 4.7k", 0.01, 355.60, 139.7, 0, "sheet_mcu_power", (("1", "+3V3"), ("2", "I2C_SDA"))),
        CompInst("R18", "4.7k", "Device:R", "Resistor_SMD:R_0603_1608Metric", "C23162", "0603WAF4701T5E", "I2C SCL Pull-up Resistor 4.7k", 0.01, 375.92, 139.7, 0, "sheet_mcu_power", (("1", "+3V3"), ("2", "I2C_SCL"))),

        CompInst("J6", "TO_VALVE_DRV", "Connector:Conn_01x06", "Connector_JST:JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical", "C158037", "B6B-XH-A", "Inter-Board Harness to 4-Ch Valve Driver Board", 0.35, 335.28, 198.12, 0, "sheet_mcu_power", (("1", "+12V_PROT"), ("2", "GND"), ("3", "VALVE_1_OUT"), ("4", "VALVE_2_OUT"), ("5", "VALVE_3_OUT"), ("6", "VALVE_4_OUT"))),

        # =================== SHEET 2: 4-CH SOLENOID VALVE DRIVER (50x36mm board) ===================
        CompInst("J7", "FROM_MCU_BOARD", "Connector:Conn_01x06", "Connector_JST:JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical", "C158037", "B6B-XH-A", "Inter-Board Input from MCU Carrier Board", 0.35, 27.94, 48.26, 0, "sheet_valve_driver", (("1", "+12V_PROT"), ("2", "GND"), ("3", "VALVE_1_OUT"), ("4", "VALVE_2_OUT"), ("5", "VALVE_3_OUT"), ("6", "VALVE_4_OUT"))),
        CompInst("C16", "470uF_25V", "Device:C_Polarized", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", "C134832", "ECA-1EM471", "12V Solenoid Surge Bulk Capacitor 470uF 25V", 0.45, 58.42, 48.26, 0, "sheet_valve_driver", (("1", "+12V_PROT"), ("2", "GND"))),
        CompInst("C17", "100nF_50V", "Device:C", "Capacitor_SMD:C_0603_1608Metric", "C14663", "CL10B104KB8NNNC", "12V Driver Board High-Freq Decoupling 100nF", 0.02, 76.2, 48.26, 0, "sheet_valve_driver", (("1", "+12V_PROT"), ("2", "GND"))),
    ]

    # Add 4 identical low-side MOSFET solenoid channels (2x2 grid on Sheet 2)
    ch_origins = [(27.94, 101.6), (160.02, 101.6), (27.94, 160.02), (160.02, 160.02)]
    for ch in range(1, 5):
        ox, oy = ch_origins[ch - 1]
        gate_in = f"VALVE_{ch}_OUT"
        gate_n = f"V{ch}_GATE"
        drain_n = f"VALVE_{ch}_DRAIN"
        led_n = f"V{ch}_LED_A"
        comps.extend([
            CompInst(f"R{18 + ch}", "100R", "Device:R", "Resistor_SMD:R_0603_1608Metric", "C22775", "0603WAF1000T5E", f"Ch{ch} MOSFET Gate Series Resistor 100R", 0.01, ox, oy, 0, "sheet_valve_driver", (("1", gate_in), ("2", gate_n))),
            CompInst(f"R{22 + ch}", "100k", "Device:R", "Resistor_SMD:R_0603_1608Metric", "C25803", "0603WAF1003T5E", f"Ch{ch} MOSFET Gate Pulldown 100k (Fail-Safe OFF)", 0.01, ox + 17.78, oy + 12.7, 0, "sheet_valve_driver", (("1", gate_n), ("2", "GND"))),
            CompInst(f"Q{ch}", "AOD4184A", "Transistor_FET:Q_NMOS_GDS", "Package_TO_SOT_SMD:TO-252-2", "C79563", "AOD4184A", f"Ch{ch} Low-Side Solenoid N-MOSFET 40V 50A DPAK", 0.55, ox + 40.64, oy, 0, "sheet_valve_driver", (("1", gate_n), ("2", drain_n), ("3", "GND"))),
            CompInst(f"D{ch}", "SS34", "Device:D_Schottky", "Diode_SMD:D_SMA", "C8678", "SS34", f"Ch{ch} Solenoid Flyback Schottky Diode 40V 3A SMA", 0.16, ox + 66.04, oy - 7.62, 0, "sheet_valve_driver", (("1", "+12V_PROT"), ("2", drain_n))),
            CompInst(f"R{26 + ch}", "2.2k", "Device:R", "Resistor_SMD:R_0603_1608Metric", "C4190", "0603WAF2201T5E", f"Ch{ch} Active LED Current Resistor 2.2k (12V)", 0.01, ox + 66.04, oy + 12.7, 0, "sheet_valve_driver", (("1", "+12V_PROT"), ("2", led_n))),
            CompInst(f"LED{ch}", "LED_BLUE", "Device:LED", "LED_SMD:LED_0805_2012Metric", "C2293", "17-215/BHC-AN1P2/3T", f"Ch{ch} Valve Active Indicator LED Blue 0805 (lid visible)", 0.08, ox + 83.82, oy + 12.7, 0, "sheet_valve_driver", (("2", led_n), ("1", drain_n))),
            CompInst(f"J{7 + ch}", f"VALVE_{ch}_12V", "Connector:Conn_01x02", "TerminalBlock_Phoenix:TerminalBlock_bornier-2_P5.08mm", "C8465", "KF301-5.0-2P", f"Ch{ch} 12V Solenoid Valve Terminal Block 5.08mm 2P", 0.42, ox + 104.14, oy, 0, "sheet_valve_driver", (("1", "+12V_PROT"), ("2", drain_n))),
        ])

    return comps


def emit_lib_symbol(sd: SymDef) -> str:
    hw, hh = sd.w / 2.0, sd.h / 2.0
    lines = [
        f'    (symbol "{sd.lib_id}" (in_bom yes) (on_board yes)',
        f'      (property "Reference" "{sd.ref_prefix}" (at 0 {hh + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
        f'      (property "Value" "{sd.lib_id.split(":")[-1]}" (at 0 {-hh - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
        f'      (symbol "{sd.lib_id}_0_1"',
        f'        (rectangle (start {-hw:.2f} {hh:.2f}) (end {hw:.2f} {-hh:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        f'      (symbol "{sd.lib_id}_1_1"',
    ]
    for p in sd.pins:
        lines.append(
            f'        (pin {p.ptype} line (at {p.x:.2f} {p.y:.2f} {p.angle}) (length {p.length:.2f}) '
            f'(name "{p.name}" (effects (font (size 1.0 1.0)))) '
            f'(number "{p.num}" (effects (font (size 1.0 1.0)))))'
        )
    lines.extend(["      )", "    )"])
    return "\n".join(lines)


def pin_world_pos(comp: CompInst, p: PinDef) -> tuple[float, float]:
    # KiCad schematic coordinates: Y increases downward; symbol local Y is upward -> subtract p.y
    if comp.angle == 0:
        return round(comp.x + p.x, 2), round(comp.y - p.y, 2)
    if comp.angle == 180:
        return round(comp.x - p.x, 2), round(comp.y + p.y, 2)
    if comp.angle == 90:
        return round(comp.x - p.y, 2), round(comp.y - p.x, 2)
    return round(comp.x + p.y, 2), round(comp.y + p.x, 2)


def emit_sheet(
    sheet_key: str,
    title: str,
    paper: str,
    comps: list[CompInst],
    sym_defs: dict[str, SymDef],
    notes: list[tuple[float, float, str]],
) -> str:
    used_libs = sorted({c.lib_id for c in comps})
    out: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "grow02_gen_kicad")',
        '  (generator_version "1.0")',
        f'  (uuid "{det_uuid("sheet:" + sheet_key)}")',
        f'  (paper "{paper}")',
        '  (title_block',
        f'    (title "{title}")',
        '    (date "2026-12-31")',
        '    (rev "R1.0")',
        '    (company "Maker Guild #28 - GROW-02")',
        '    (comment 1 "MIT License - Aligned with GROW-02 R1 Enclosure (20261231-0cae89b6)")',
        '  )',
        '  (lib_symbols',
    ]
    for lib_id in used_libs:
        out.append(emit_lib_symbol(sym_defs[lib_id]))
    out.append('  )')

    # Place symbols and connect each pin with a short stub wire + global_label (ERC clean & crystal clear!)
    for c in comps:
        sd = sym_defs[c.lib_id]
        pin_map = dict(c.pin_nets)
        out.extend([
            f'  (symbol (lib_id "{c.lib_id}") (at {c.x:.2f} {c.y:.2f} {c.angle}) (unit 1)',
            '    (in_bom yes) (on_board yes) (dnp no)',
            f'    (uuid "{det_uuid(sheet_key + ":sym:" + c.ref)}")',
            f'    (property "Reference" "{c.ref}" (at {c.x:.2f} {c.y - sd.h/2 - 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {c.x:.2f} {c.y + sd.h/2 + 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {c.x:.2f} {c.y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {c.x:.2f} {c.y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "MPN" "{c.mpn}" (at {c.x:.2f} {c.y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "Description" "{c.desc}" (at {c.x:.2f} {c.y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        ])
        for p in sd.pins:
            out.append(f'    (pin "{p.num}" (uuid "{det_uuid(sheet_key + ":pin:" + c.ref + ":" + p.num)}"))')
        out.append('  )')

        for p in sd.pins:
            net = pin_map.get(p.num)
            if not net:
                continue
            wx, wy = pin_world_pos(c, p)
            # Extend stub 2.54mm outward from pin
            eff_ang = (p.angle + c.angle) % 360
            dx, dy = 0.0, 0.0
            lbl_ang = 0
            if eff_ang == 0:
                dx, lbl_ang = -2.54, 180
            elif eff_ang == 180:
                dx, lbl_ang = 2.54, 0
            elif eff_ang == 270:
                dy, lbl_ang = -2.54, 90
            elif eff_ang == 90:
                dy, lbl_ang = 2.54, 270
            ex, ey = round(wx + dx, 2), round(wy + dy, 2)
            out.append(
                f'  (wire (pts (xy {wx:.2f} {wy:.2f}) (xy {ex:.2f} {ey:.2f})) '
                f'(stroke (width 0.1524) (type default)) '
                f'(uuid "{det_uuid(sheet_key + ":wire:" + c.ref + ":" + p.num)}"))'
            )
            out.append(
                f'  (global_label "{net}" (shape bidirectional) (at {ex:.2f} {ey:.2f} {lbl_ang}) '
                f'(effects (font (size 1.0 1.0))) '
                f'(uuid "{det_uuid(sheet_key + ":lbl:" + c.ref + ":" + p.num)}"))'
            )

    for idx, (nx, ny, text) in enumerate(notes):
        out.append(
            f'  (text "{text}" (at {nx:.2f} {ny:.2f} 0) '
            f'(effects (font (size 2.0 2.0) bold) (justify left)) '
            f'(uuid "{det_uuid(sheet_key + ":note:" + str(idx))}"))'
        )

    out.append(')')
    return "\n".join(out) + "\n"


def emit_root_sheet() -> str:
    """Hierarchical root sheet linking Sheet 1 (MCU/Power) and Sheet 2 (4-Ch Valve Driver)."""
    bus = ["+12V_PROT", "GND", "VALVE_1_OUT", "VALVE_2_OUT", "VALVE_3_OUT", "VALVE_4_OUT"]
    out = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "grow02_gen_kicad")',
        '  (generator_version "1.0")',
        f'  (uuid "{det_uuid("sheet:root")}")',
        '  (paper "A4")',
        '  (title_block',
        '    (title "GROW-02 Remote Garden Waterer - Top-Level Architecture")',
        '    (date "2026-12-31")',
        '    (rev "R1.0")',
        '    (company "Maker Guild #28 - GROW-02")',
        '    (comment 1 "Board 1: MCU/Solar Carrier (28x51mm, 22x45mm holes)")',
        '    (comment 2 "Board 2: 4-Ch MOSFET Valve Driver (50x36mm, 44x30mm holes)")',
        '  )',
        '  (lib_symbols)',
        # Sheet 1 block
        '  (sheet (at 30.48 50.8) (size 81.28 76.2)',
        '    (stroke (width 0.254) (type solid))',
        '    (fill (color 223 242 239 1.0))',
        f'    (uuid "{det_uuid("root:sheet1")}")',
        '    (property "Sheetname" "MCU & Solar Power (28x51mm)" (at 30.48 48.26 0) (effects (font (size 1.5 1.5) bold) (justify left)))',
        '    (property "Sheetfile" "sheet_mcu_power.kicad_sch" (at 30.48 129.54 0) (effects (font (size 1.27 1.27)) (justify left)))',
    ]
    for i, sig in enumerate(bus):
        py = 60.96 + i * 10.16
        out.append(
            f'    (pin "{sig}" output (at 111.76 {py:.2f} 0) '
            f'(effects (font (size 1.27 1.27)) (justify right)) '
            f'(uuid "{det_uuid("root:s1pin:" + sig)}"))'
        )
    out.append('  )')

    # Sheet 2 block
    out.extend([
        '  (sheet (at 177.8 50.8) (size 81.28 76.2)',
        '    (stroke (width 0.254) (type solid))',
        '    (fill (color 224 242 254 1.0))',
        f'    (uuid "{det_uuid("root:sheet2")}")',
        '    (property "Sheetname" "4-Ch Solenoid Driver (50x36mm)" (at 177.8 48.26 0) (effects (font (size 1.5 1.5) bold) (justify left)))',
        '    (property "Sheetfile" "sheet_valve_driver.kicad_sch" (at 177.8 129.54 0) (effects (font (size 1.27 1.27)) (justify left)))',
    ])
    for i, sig in enumerate(bus):
        py = 60.96 + i * 10.16
        out.append(
            f'    (pin "{sig}" input (at 177.8 {py:.2f} 180) '
            f'(effects (font (size 1.27 1.27)) (justify left)) '
            f'(uuid "{det_uuid("root:s2pin:" + sig)}"))'
        )
    out.append('  )')

    # Inter-sheet wires + labels
    for i, sig in enumerate(bus):
        py = 60.96 + i * 10.16
        out.append(
            f'  (wire (pts (xy 111.76 {py:.2f}) (xy 177.80 {py:.2f})) '
            f'(stroke (width 0.254) (type default)) '
            f'(uuid "{det_uuid("root:wire:" + sig)}"))'
        )
        out.append(
            f'  (label "{sig}" (at 144.78 {py - 1.27:.2f} 0) '
            f'(effects (font (size 1.27 1.27))) '
            f'(uuid "{det_uuid("root:lbl:" + sig)}"))'
        )

    out.extend([
        f'  (text "GROW-02 Remote Garden Waterer - Dual-Board Modular Architecture" (at 30.48 25.4 0) (effects (font (size 2.5 2.5) bold) (justify left)) (uuid "{det_uuid("root:t1")}"))',
        f'  (text "Enclosure Fitment: GROW-02 R1 (120x80x50mm IP54 DIN Box, 20261231-0cae89b6)" (at 30.48 33.02 0) (effects (font (size 1.6 1.6)) (justify left)) (uuid "{det_uuid("root:t2")}"))',
        f'  (text "Inter-board Harness: JST-XH 6-Pin (J6 <-> J7) carrying +12V_PROT, GND, VALVE_1..4_OUT" (at 30.48 147.32 0) (effects (font (size 1.5 1.5)) (justify left)) (uuid "{det_uuid("root:t3")}"))',
        f'  (text "Solar Low-Power Budget: Deep Sleep ~40-150uA (AP63203 Iq=22uA, CH340C VBUS-only, AO3401A gated sensors)" (at 30.48 157.48 0) (effects (font (size 1.5 1.5)) (justify left)) (uuid "{det_uuid("root:t4")}"))',
        ')',
    ])
    return "\n".join(out) + "\n"


def emit_project_file() -> str:
    proj = {
        "board": {"design_settings": {"defaults": {"board_outline_line_width": 0.1}}},
        "meta": {"filename": "grow02_controller.kicad_pro", "version": 1},
        "net_settings": {"classes": [{"name": "Default", "clearance": 0.2, "track_width": 0.25}, {"name": "Power_12V", "clearance": 0.35, "track_width": 1.2}]},
        "schematic": {"legacy_lib_dir": "", "meta": {"version": 1}},
        "sheets": [
            [det_uuid("sheet:root"), "Root"],
            [det_uuid("sheet:sheet_mcu_power"), "MCU & Solar Power (28x51mm)"],
            [det_uuid("sheet:sheet_valve_driver"), "4-Ch Solenoid Driver (50x36mm)"],
        ],
    }
    return json.dumps(proj, indent=2) + "\n"


def write_bom_csv(comps: list[CompInst]) -> None:
    BOM_DIR.mkdir(parents=True, exist_ok=True)
    grouped: dict[tuple[str, str, str, str, str, float], list[str]] = {}
    for c in comps:
        key = (c.value, c.footprint, c.lcsc, c.mpn, c.desc, c.unit_cny)
        grouped.setdefault(key, []).append(c.ref)

    with (BOM_DIR / "BOM.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Qty", "Value", "Footprint", "MPN", "LCSC_Part", "Description", "Unit_CNY", "Ext_CNY", "Board"])
        for (val, fp, lcsc, mpn, desc, price), refs in sorted(grouped.items(), key=lambda kv: kv[1][0]):
            boards = sorted({c.sheet.replace("sheet_", "") for c in comps if c.ref in refs})
            qty = len(refs)
            w.writerow([
                ",".join(refs),
                qty,
                val,
                fp,
                mpn,
                lcsc,
                desc,
                f"{price:.2f}",
                f"{price * qty:.2f}",
                "+".join(boards),
            ])


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    sym_defs = build_symbol_defs()
    comps = build_components()

    mcu_comps = [c for c in comps if c.sheet == "sheet_mcu_power"]
    drv_comps = [c for c in comps if c.sheet == "sheet_valve_driver"]

    (KICAD_DIR / "grow02_controller.kicad_pro").write_text(emit_project_file(), encoding="utf-8")
    (KICAD_DIR / "grow02_controller.kicad_sch").write_text(emit_root_sheet(), encoding="utf-8")

    mcu_notes = [
        (20.32, 17.78, "1. 12V SOLAR INPUT, SURGE/REVERSE PROTECTION & LOW-Iq 3.3V BUCK (AP63203WU-7)"),
        (20.32, 81.28, "2. GATED 3.3V SOIL SENSOR POWER & 4-CH RC-FILTERED ADC1 INPUTS"),
        (142.24, 81.28, "3. ESP32-WROOM-32E CORE, RESET & EXT0 WAKE/CFG BUTTON"),
        (20.32, 190.50, "4. USB-C PROGRAMMING & CH340C AUTO-RESET (VBUS-ONLY, 0uA SLEEP)"),
        (332.74, 17.78, "5. VBAT 12V SENSE"),
        (322.58, 86.36, "6. RAIN, I2C & VALVE BUS"),
    ]
    (KICAD_DIR / "sheet_mcu_power.kicad_sch").write_text(
        emit_sheet("sheet_mcu_power", "GROW-02 Sheet 1 - MCU & Solar Power Carrier (28x51mm)", "A3", mcu_comps, sym_defs, mcu_notes),
        encoding="utf-8",
    )

    drv_notes = [
        (20.32, 20.32, "1. INTER-BOARD INPUT (J7) & 12V SOLENOID BULK CAPACITANCE (50x36mm, 44x30mm HOLES)"),
        (20.32, 81.28, "2. CHANNEL 1 (V1) LOW-SIDE MOSFET DRIVER"),
        (152.40, 81.28, "3. CHANNEL 2 (V2) LOW-SIDE MOSFET DRIVER"),
        (20.32, 142.24, "4. CHANNEL 3 (V3) LOW-SIDE MOSFET DRIVER (AUX EXPANSION)"),
        (152.40, 142.24, "5. CHANNEL 4 (V4) LOW-SIDE MOSFET DRIVER (AUX EXPANSION)"),
    ]
    (KICAD_DIR / "sheet_valve_driver.kicad_sch").write_text(
        emit_sheet("sheet_valve_driver", "GROW-02 Sheet 2 - 4-Ch Solenoid MOSFET Driver (50x36mm)", "A4", drv_comps, sym_defs, drv_notes),
        encoding="utf-8",
    )

    write_bom_csv(comps)
    total_cny = sum(c.unit_cny for c in comps)
    print(f"Generated 3 KiCad 8 schematics + project + BOM.csv ({len(comps)} components, est. ¥{total_cny:.2f})")


if __name__ == "__main__":
    main()
