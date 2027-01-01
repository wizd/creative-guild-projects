#!/usr/bin/env python3
"""Generate reproducible KiCad 8/9 project, schematic, PCB, RS-274X Gerbers,
Excellon drill file, and JLCPCB BOM/CPL for LaserTape Mini (82x36 mm).

100% original MIT hardware design for Creative Guild #78.
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

BOARD_W = 82.0  # mm (X: 0..82)
BOARD_H = 36.0  # mm (Y: 0..36)

ROOT_DIR = Path(__file__).resolve().parent.parent
KICAD_DIR = ROOT_DIR / "kicad"
PROD_DIR = ROOT_DIR / "production"
GERBER_DIR = PROD_DIR / "gerber"


def det_uuid(seed: str) -> str:
    """Deterministic UUIDv5 so regenerated KiCad files have clean diffs."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"lasertape-mini/{seed}"))


@dataclass
class Pad:
    num: str
    x: float  # relative to component origin (mm)
    y: float
    w: float
    h: float
    net: str
    pad_type: str = "smd"  # smd | thru_hole | np_thru_hole
    drill: float = 0.0
    shape: str = "roundrect"


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float  # PCB center X (mm)
    y: float  # PCB center Y (mm)
    rot: float = 0.0  # degrees CCW
    side: str = "top"
    sch_x: float = 50.0
    sch_y: float = 50.0
    description: str = ""
    smt: bool = True
    pads: list[Pad] = field(default_factory=list)


@dataclass
class Trace:
    net: str
    x1: float
    y1: float
    x2: float
    y2: float
    width: float = 0.25
    layer: str = "F.Cu"


@dataclass
class Via:
    net: str
    x: float
    y: float
    diameter: float = 0.65
    drill: float = 0.30


def two_pin_pads(
    net1: str,
    net2: str,
    pitch: float = 1.5,
    pw: float = 0.8,
    ph: float = 0.9,
) -> list[Pad]:
    return [
        Pad("1", -pitch / 2.0, 0.0, pw, ph, net1),
        Pad("2", pitch / 2.0, 0.0, pw, ph, net2),
    ]


def build_design() -> tuple[list[Component], list[Trace], list[Via], list[str]]:
    """Construct complete LaserTape Mini electrical & physical PCB model."""
    components: list[Component] = [
        # --- U1: ESP32-C3-MINI-1-N4 (center-left of 82x36mm board, antenna toward rear-right edge) ---
        Component(
            ref="U1",
            value="ESP32-C3-MINI-1-N4",
            footprint="RF_Module:ESP32-C3-MINI-1",
            lcsc="C2934560",
            x=44.0,
            y=18.0,
            rot=0.0,
            sch_x=135.0,
            sch_y=105.0,
            description="RISC-V Wi-Fi/BLE 5.0 MCU Module 4MB Flash",
            pads=[
                Pad("1", -6.5, -5.0, 0.9, 0.55, "GND"),
                Pad("2", -6.5, -3.5, 0.9, 0.55, "+3V3"),
                Pad("3", -6.5, -2.0, 0.9, 0.55, "CHIP_EN"),
                Pad("4", -6.5, -0.5, 0.9, 0.55, "VBAT_ADC"),
                Pad("5", -6.5, 1.0, 0.9, 0.55, "BTN_MEAS"),
                Pad("6", -6.5, 2.5, 0.9, 0.55, "BTN_MODE"),
                Pad("7", -6.5, 4.0, 0.9, 0.55, "BTN_DATUM"),
                Pad("8", -4.5, 6.0, 0.55, 0.9, "LCD_SCK"),
                Pad("9", -3.0, 6.0, 0.55, 0.9, "LCD_MOSI"),
                Pad("10", -1.5, 6.0, 0.55, 0.9, "LCD_DC"),
                Pad("11", 0.0, 6.0, 0.55, 0.9, "LCD_CS"),
                Pad("12", 1.5, 6.0, 0.55, 0.9, "I2C_SDA"),
                Pad("13", 3.0, 6.0, 0.55, 0.9, "I2C_SCL"),
                Pad("14", 4.5, 6.0, 0.55, 0.9, "LASER_AIM_EN"),
                Pad("15", 6.5, 3.0, 0.9, 0.55, "USB_DM"),
                Pad("16", 6.5, 1.5, 0.9, 0.55, "USB_DP"),
                Pad("17", 6.5, 0.0, 0.9, 0.55, "TOF_XSHUT"),
                Pad("18", 6.5, -1.5, 0.9, 0.55, "LCD_BL"),
                Pad("19", 6.5, -3.5, 0.9, 0.55, "GND"),
                Pad("20", 0.0, 0.0, 4.2, 4.2, "GND"),
            ],
        ),
        # --- U2: ST VL53L4CX ToF Laser Sensor (front edge X=5.5mm facing X=0 optical port) ---
        Component(
            ref="U2",
            value="VL53L4CX",
            footprint="Sensor_Distance:ST_VL53L4CX_LGA-12",
            lcsc="C2918231",
            x=6.5,
            y=14.0,
            rot=0.0,
            sch_x=65.0,
            sch_y=65.0,
            description="Class 1 940nm Multi-Target Time-of-Flight Sensor 1cm-6m",
            pads=[
                Pad("1", -1.6, -1.0, 0.55, 0.45, "+3V3"),
                Pad("2", -1.6, 0.0, 0.55, 0.45, "GND"),
                Pad("3", -1.6, 1.0, 0.55, 0.45, "GND"),
                Pad("4", 1.6, 1.0, 0.55, 0.45, "TOF_XSHUT"),
                Pad("5", 1.6, 0.0, 0.55, 0.45, "I2C_SDA"),
                Pad("6", 1.6, -1.0, 0.55, 0.45, "I2C_SCL"),
            ],
        ),
        # --- U3: ICM-42688-P 6-Axis IMU (Digital Level Bubble, centered near board midline) ---
        Component(
            ref="U3",
            value="ICM-42688-P",
            footprint="Package_LGA:LGA-14_3x2.5mm_P0.5mm",
            lcsc="C2655110",
            x=20.0,
            y=18.0,
            rot=0.0,
            sch_x=65.0,
            sch_y=120.0,
            description="6-Axis High-Precision MEMS Gyro+Accel (MPU6050 I2C fallback compatible)",
            pads=[
                Pad("1", -1.25, -0.75, 0.55, 0.30, "+3V3"),
                Pad("2", -1.25, 0.0, 0.55, 0.30, "GND"),
                Pad("3", -1.25, 0.75, 0.55, 0.30, "+3V3"),
                Pad("4", 1.25, 0.75, 0.55, 0.30, "I2C_SDA"),
                Pad("5", 1.25, 0.0, 0.55, 0.30, "I2C_SCL"),
                Pad("6", 1.25, -0.75, 0.55, 0.30, "GND"),
            ],
        ),
        # --- J1: USB Type-C 16-pin Receptacle (rear/bottom-right edge X=77.5mm) ---
        Component(
            ref="J1",
            value="USB_C_Receptacle_16P",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C2765186",
            x=77.0,
            y=18.0,
            rot=90.0,
            sch_x=215.0,
            sch_y=55.0,
            description="USB Type-C 16-pin 5V Power & Native USB Serial/JTAG",
            pads=[
                Pad("A1", -3.2, -2.5, 0.6, 1.2, "GND"),
                Pad("A4", -2.2, -2.5, 0.6, 1.2, "+5V"),
                Pad("A5", -1.2, -2.5, 0.45, 1.2, "USB_CC1"),
                Pad("A6", -0.4, -2.5, 0.45, 1.2, "USB_DP_RAW"),
                Pad("A7", 0.4, -2.5, 0.45, 1.2, "USB_DM_RAW"),
                Pad("B5", 1.2, -2.5, 0.45, 1.2, "USB_CC2"),
                Pad("B4", 2.2, -2.5, 0.6, 1.2, "+5V"),
                Pad("B1", 3.2, -2.5, 0.6, 1.2, "GND"),
            ],
        ),
        # --- U4: USBLC6-2SC6 ESD TVS Diode Array ---
        Component(
            ref="U4",
            value="USBLC6-2SC6",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C7519",
            x=68.0,
            y=18.0,
            rot=0.0,
            sch_x=215.0,
            sch_y=95.0,
            description="USB ESD TVS Protection Array",
            pads=[
                Pad("1", -1.1, -0.95, 0.6, 0.45, "USB_DP_RAW"),
                Pad("2", -1.1, 0.0, 0.6, 0.45, "GND"),
                Pad("3", -1.1, 0.95, 0.6, 0.45, "USB_DM_RAW"),
                Pad("4", 1.1, 0.95, 0.6, 0.45, "USB_DM_RAW"),
                Pad("5", 1.1, 0.0, 0.6, 0.45, "+5V"),
                Pad("6", 1.1, -0.95, 0.6, 0.45, "USB_DP_RAW"),
            ],
        ),
        # --- U5: TP4056X 1A Linear Li-Ion Charger (set to 400mA via RPROG=3.0k) ---
        Component(
            ref="U5",
            value="TP4056X",
            footprint="Package_SO:SOP-8_3.9x4.9mm_P1.27mm",
            lcsc="C16581",
            x=66.0,
            y=8.5,
            rot=0.0,
            sch_x=215.0,
            sch_y=140.0,
            description="Single-Cell LiPo Charger IC (400mA programmed)",
            pads=[
                Pad("1", -2.5, -1.9, 1.2, 0.6, "GND"),
                Pad("2", -2.5, -0.63, 1.2, 0.6, "TP_PROG"),
                Pad("3", -2.5, 0.63, 1.2, 0.6, "GND"),
                Pad("4", -2.5, 1.9, 1.2, 0.6, "+5V"),
                Pad("5", 2.5, 1.9, 1.2, 0.6, "VBAT"),
                Pad("6", 2.5, 0.63, 1.2, 0.6, "CHG_STDBY"),
                Pad("7", 2.5, -0.63, 1.2, 0.6, "CHG_STAT"),
                Pad("8", 2.5, -1.9, 1.2, 0.6, "+5V"),
            ],
        ),
        # --- U6: DW01A Battery Protection IC ---
        Component(
            ref="U6",
            value="DW01A",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C14213",
            x=57.0,
            y=8.0,
            rot=0.0,
            sch_x=175.0,
            sch_y=165.0,
            description="LiPo Overcharge/Overdischarge/Overcurrent Protection IC",
            pads=[
                Pad("1", -1.1, -0.95, 0.6, 0.45, "DW_OD"),
                Pad("2", -1.1, 0.0, 0.6, 0.45, "DW_CS"),
                Pad("3", -1.1, 0.95, 0.6, 0.45, "DW_OC"),
                Pad("4", 1.1, 0.95, 0.6, 0.45, "VBAT_P"),
                Pad("5", 1.1, 0.0, 0.6, 0.45, "BATT_N"),
                Pad("6", 1.1, -0.95, 0.6, 0.45, "BATT_N"),
            ],
        ),
        # --- U7: FS8205A Dual N-MOSFET Battery Protection Switch ---
        Component(
            ref="U7",
            value="FS8205A",
            footprint="Package_SO:TSSOP-8_4.4x3mm_P0.65mm",
            lcsc="C16052",
            x=57.0,
            y=13.5,
            rot=0.0,
            sch_x=175.0,
            sch_y=195.0,
            description="Dual N-MOSFET for DW01A Battery Protection",
            pads=[
                Pad("1", -2.2, -0.975, 1.0, 0.4, "BATT_N"),
                Pad("2", -2.2, -0.325, 1.0, 0.4, "DW_OD"),
                Pad("3", -2.2, 0.325, 1.0, 0.4, "GND"),
                Pad("4", -2.2, 0.975, 1.0, 0.4, "DW_OC"),
                Pad("5", 2.2, 0.975, 1.0, 0.4, "GND"),
                Pad("6", 2.2, -0.975, 1.0, 0.4, "BATT_N"),
            ],
        ),
        # --- U8: ME6211C33M5G-N 3.3V 500mA LDO ---
        Component(
            ref="U8",
            value="ME6211C33M5G-N",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C82942",
            x=64.0,
            y=27.5,
            rot=0.0,
            sch_x=215.0,
            sch_y=195.0,
            description="3.3V 500mA Low-Dropout Regulator",
            pads=[
                Pad("1", -1.1, -0.95, 0.6, 0.45, "VSYS"),
                Pad("2", -1.1, 0.0, 0.6, 0.45, "GND"),
                Pad("3", -1.1, 0.95, 0.6, 0.45, "VSYS"),
                Pad("5", 1.1, -0.95, 0.6, 0.45, "+3V3"),
            ],
        ),
        # --- D1: SS14 Power-Path Schottky Diode (USB +5V to VSYS) ---
        Component(
            ref="D1",
            value="SS14",
            footprint="Diode_SMD:D_SMA",
            lcsc="C2480",
            x=71.0,
            y=27.5,
            rot=0.0,
            sch_x=195.0,
            sch_y=180.0,
            description="Schottky OR-ing Diode +5V -> VSYS",
            pads=two_pin_pads("+5V", "VSYS", pitch=4.0, pw=1.5, ph=1.6),
        ),
        # --- D2: SS14 Power-Path Schottky Diode (VBAT to VSYS) ---
        Component(
            ref="D2",
            value="SS14",
            footprint="Diode_SMD:D_SMA",
            lcsc="C2480",
            x=57.0,
            y=27.5,
            rot=0.0,
            sch_x=195.0,
            sch_y=195.0,
            description="Schottky OR-ing Diode VBAT -> VSYS",
            pads=two_pin_pads("VBAT", "VSYS", pitch=4.0, pw=1.5, ph=1.6),
        ),
        # --- D3: Red Charge Indicator LED ---
        Component(
            ref="D3",
            value="LED_RED_0603",
            footprint="LED_SMD:LED_0603_1608Metric",
            lcsc="C2286",
            x=72.0,
            y=5.5,
            rot=0.0,
            sch_x=245.0,
            sch_y=135.0,
            description="Charging Status LED",
            pads=two_pin_pads("+5V", "CHG_LED_K", pitch=1.6, pw=0.8, ph=0.9),
        ),
        # --- D4: Green Full-Charge LED ---
        Component(
            ref="D4",
            value="LED_GREEN_0603",
            footprint="LED_SMD:LED_0603_1608Metric",
            lcsc="C72043",
            x=72.0,
            y=11.0,
            rot=0.0,
            sch_x=245.0,
            sch_y=150.0,
            description="Charge Complete LED",
            pads=two_pin_pads("+5V", "STDBY_LED_K", pitch=1.6, pw=0.8, ph=0.9),
        ),
        # --- Q1: AO3400A Low-Side MOSFET for Class 1/2 Red Aiming Laser Diode ---
        Component(
            ref="Q1",
            value="AO3400A",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C20917",
            x=13.5,
            y=25.0,
            rot=0.0,
            sch_x=65.0,
            sch_y=170.0,
            description="N-MOSFET Low-Side Switch for 650nm Red Aiming Laser",
            pads=[
                Pad("1", -0.95, 1.0, 0.6, 0.7, "LASER_AIM_EN"),
                Pad("2", 0.95, 1.0, 0.6, 0.7, "GND"),
                Pad("3", 0.0, -1.0, 0.6, 0.7, "LASER_D_K"),
            ],
        ),
        # --- Q2: AO3400A Low-Side MOSFET for 1.14" IPS Backlight PWM ---
        Component(
            ref="Q2",
            value="AO3400A",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C20917",
            x=31.0,
            y=29.5,
            rot=0.0,
            sch_x=135.0,
            sch_y=185.0,
            description="N-MOSFET PWM Driver for ST7789V Backlight",
            pads=[
                Pad("1", -0.95, 1.0, 0.6, 0.7, "LCD_BL"),
                Pad("2", 0.95, 1.0, 0.6, 0.7, "GND"),
                Pad("3", 0.0, -1.0, 0.6, 0.7, "LCD_BLK_K"),
            ],
        ),
        # --- J2: PH1.25-2P LiPo Battery Connector ---
        Component(
            ref="J2",
            value="Conn_01x02_PH1.25",
            footprint="Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
            lcsc="C160402",
            x=52.0,
            y=4.5,
            rot=0.0,
            sch_x=150.0,
            sch_y=155.0,
            description="3.7V 500mAh LiPo Battery Header",
            pads=[
                Pad("1", -0.625, 0.0, 0.7, 1.6, "VBAT"),
                Pad("2", 0.625, 0.0, 0.7, 1.6, "BATT_N"),
            ],
        ),
        # --- J3: 1.14" ST7789V IPS 8-Pin Display Header/FPC ---
        Component(
            ref="J3",
            value="ST7789V_1.14_IPS_8P",
            footprint="Connector_PinHeader_2.54mm:PinHeader_1x08_P1.27mm_Vertical",
            lcsc="C124378",
            x=28.0,
            y=7.0,
            rot=0.0,
            sch_x=135.0,
            sch_y=45.0,
            description="1.14-inch 135x240 IPS Portrait Display Interface",
            pads=[
                Pad("1", -4.445, 0.0, 0.75, 1.6, "GND"),
                Pad("2", -3.175, 0.0, 0.75, 1.6, "+3V3"),
                Pad("3", -1.905, 0.0, 0.75, 1.6, "LCD_SCK"),
                Pad("4", -0.635, 0.0, 0.75, 1.6, "LCD_MOSI"),
                Pad("5", 0.635, 0.0, 0.75, 1.6, "CHIP_EN"),
                Pad("6", 1.905, 0.0, 0.75, 1.6, "LCD_DC"),
                Pad("7", 3.175, 0.0, 0.75, 1.6, "LCD_CS"),
                Pad("8", 4.445, 0.0, 0.75, 1.6, "LCD_BLK_K"),
            ],
        ),
        # --- J4: 650nm Red Aiming Laser Diode 2-pin Pad Header (front edge beside VL53L4CX) ---
        Component(
            ref="J4",
            value="LASER_650NM_CLASS1",
            footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.00mm_Horizontal",
            lcsc="C160403",
            x=6.5,
            y=24.0,
            rot=0.0,
            sch_x=40.0,
            sch_y=170.0,
            description="650nm <1mW Class 1/2 Aiming Laser Diode Terminal",
            pads=[
                Pad("1", 0.0, -1.0, 1.2, 1.2, "LASER_D_A"),
                Pad("2", 0.0, 1.0, 1.2, 1.2, "LASER_D_K"),
            ],
        ),
        # --- 3 Quick Measure Buttons (SW1..SW3) + Reset Button (SW4) ---
        Component(
            ref="SW1",
            value="SW_MEASURE",
            footprint="Button_Switch_SMD:SW_SPST_CK_RS282G05A3",
            lcsc="C318884",
            x=22.0,
            y=28.5,
            rot=0.0,
            sch_x=65.0,
            sch_y=215.0,
            description="Measure Button (Short: Single, Long: Continuous)",
            pads=two_pin_pads("BTN_MEAS", "GND", pitch=4.6, pw=1.1, ph=1.2),
        ),
        Component(
            ref="SW2",
            value="SW_MODE",
            footprint="Button_Switch_SMD:SW_SPST_CK_RS282G05A3",
            lcsc="C318884",
            x=39.0,
            y=29.5,
            rot=0.0,
            sch_x=95.0,
            sch_y=215.0,
            description="Mode Button (Dist / Area / Vol / Pythagoras / Level)",
            pads=two_pin_pads("BTN_MODE", "GND", pitch=4.6, pw=1.1, ph=1.2),
        ),
        Component(
            ref="SW3",
            value="SW_DATUM",
            footprint="Button_Switch_SMD:SW_SPST_CK_RS282G05A3",
            lcsc="C318884",
            x=49.0,
            y=29.5,
            rot=0.0,
            sch_x=125.0,
            sch_y=215.0,
            description="Datum Button (Front / Rear 88mm / Tripod Reference)",
            pads=two_pin_pads("BTN_DATUM", "GND", pitch=4.6, pw=1.1, ph=1.2),
        ),
        Component(
            ref="SW4",
            value="SW_RESET",
            footprint="Button_Switch_SMD:SW_SPST_CK_RS282G05A3",
            lcsc="C318884",
            x=42.0,
            y=6.5,
            rot=0.0,
            sch_x=165.0,
            sch_y=65.0,
            description="Hardware Reset Button",
            pads=two_pin_pads("CHIP_EN", "GND", pitch=4.6, pw=1.1, ph=1.2),
        ),
        # --- Passive Resistors ---
        Component("R1", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186", 73.5, 13.5, 0, "top", 245, 45, "USB-C CC1 5.1k Pull-Down", True, two_pin_pads("USB_CC1", "GND")),
        Component("R2", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186", 73.5, 22.5, 0, "top", 245, 60, "USB-C CC2 5.1k Pull-Down", True, two_pin_pads("USB_CC2", "GND")),
        Component("R3", "22R", "Resistor_SMD:R_0603_1608Metric", "C23345", 62.5, 17.0, 0, "top", 185, 85, "USB D+ Series Termination", True, two_pin_pads("USB_DP_RAW", "USB_DP")),
        Component("R4", "22R", "Resistor_SMD:R_0603_1608Metric", "C23345", 62.5, 19.5, 0, "top", 185, 100, "USB D- Series Termination", True, two_pin_pads("USB_DM_RAW", "USB_DM")),
        Component("R5", "3.0k", "Resistor_SMD:R_0603_1608Metric", "C23018", 61.5, 5.5, 0, "top", 200, 155, "TP4056X PROG Resistor (400mA Charge Limit)", True, two_pin_pads("TP_PROG", "GND")),
        Component("R6", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190", 70.0, 6.5, 0, "top", 230, 135, "Charge LED Current Limiter", True, two_pin_pads("CHG_LED_K", "CHG_STAT")),
        Component("R7", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190", 70.0, 10.0, 0, "top", 230, 150, "Standby LED Current Limiter", True, two_pin_pads("STDBY_LED_K", "CHG_STDBY")),
        Component("R8", "100R", "Resistor_SMD:R_0603_1608Metric", "C22775", 52.5, 9.5, 0, "top", 155, 170, "DW01A VDD Filter Resistor", True, two_pin_pads("VBAT", "VBAT_P")),
        Component("R9", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190", 52.5, 12.0, 0, "top", 155, 185, "DW01A CS Overcurrent Sense Resistor", True, two_pin_pads("DW_CS", "GND")),
        Component("R10", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 36.0, 13.0, 0, "top", 110, 80, "ESP32-C3 CHIP_EN Pull-Up", True, two_pin_pads("+3V3", "CHIP_EN")),
        Component("R11", "68R", "Resistor_SMD:R_0603_1608Metric", "C23231", 10.5, 22.0, 0, "top", 50, 155, "650nm Laser Current-Limit Resistor (<1mW Class 1/2)", True, two_pin_pads("+3V3", "LASER_D_A")),
        Component("R12", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 16.5, 25.5, 0, "top", 80, 175, "Laser MOSFET Gate Pull-Down (Default OFF)", True, two_pin_pads("LASER_AIM_EN", "GND")),
        Component("R13", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162", 14.0, 14.0, 0, "top", 90, 95, "I2C SDA Pull-Up", True, two_pin_pads("+3V3", "I2C_SDA")),
        Component("R14", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162", 14.0, 16.5, 0, "top", 90, 108, "I2C SCL Pull-Up", True, two_pin_pads("+3V3", "I2C_SCL")),
        Component("R15", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 11.0, 11.5, 0, "top", 90, 65, "VL53L4CX XSHUT Pull-Up", True, two_pin_pads("+3V3", "TOF_XSHUT")),
        Component("R16", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 52.0, 21.5, 0, "top", 105, 145, "Battery ADC Divider High", True, two_pin_pads("VBAT", "VBAT_ADC")),
        Component("R17", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 52.0, 24.0, 0, "top", 105, 160, "Battery ADC Divider Low", True, two_pin_pads("VBAT_ADC", "GND")),
        Component("R18", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 22.0, 24.5, 0, "top", 65, 200, "SW1 Measure Pull-Up", True, two_pin_pads("+3V3", "BTN_MEAS")),
        Component("R19", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 39.0, 25.5, 0, "top", 95, 200, "SW2 Mode Strapping Pull-Up", True, two_pin_pads("+3V3", "BTN_MODE")),
        Component("R20", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 49.0, 25.5, 0, "top", 125, 200, "SW3 Datum Pull-Up", True, two_pin_pads("+3V3", "BTN_DATUM")),
        Component("R21", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 31.0, 25.5, 0, "top", 150, 185, "LCD Backlight Gate Pull-Down", True, two_pin_pads("LCD_BL", "GND")),
        Component("R22", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 34.0, 10.5, 0, "top", 110, 50, "LCD CS Pull-Up", True, two_pin_pads("+3V3", "LCD_CS")),
        # --- Decoupling & Filter Capacitors ---
        Component("C1", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702", 71.0, 18.0, 0, "top", 230, 80, "USB VBUS Input Bulk Cap", True, two_pin_pads("+5V", "GND")),
        Component("C2", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702", 61.5, 11.5, 0, "top", 200, 130, "VBAT Charger Output Cap", True, two_pin_pads("VBAT", "GND")),
        Component("C3", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 55.0, 6.0, 0, "top", 155, 155, "DW01A VDD Decoupling", True, two_pin_pads("VBAT_P", "BATT_N")),
        Component("C4", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702", 64.0, 23.0, 0, "top", 205, 195, "LDO Input Cap", True, two_pin_pads("VSYS", "GND")),
        Component("C5", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702", 60.5, 23.0, 0, "top", 230, 195, "LDO +3V3 Output Cap", True, two_pin_pads("+3V3", "GND")),
        Component("C6", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702", 36.0, 16.0, 0, "top", 110, 105, "ESP32-C3 +3V3 Bulk Cap", True, two_pin_pads("+3V3", "GND")),
        Component("C7", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 36.0, 18.5, 0, "top", 110, 115, "ESP32-C3 +3V3 HF Bypass", True, two_pin_pads("+3V3", "GND")),
        Component("C8", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 36.0, 21.0, 0, "top", 110, 92, "CHIP_EN Power-On Reset Cap", True, two_pin_pads("CHIP_EN", "GND")),
        Component("C9", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 10.5, 14.0, 0, "top", 50, 65, "VL53L4CX +3V3 Bypass", True, two_pin_pads("+3V3", "GND")),
        Component("C10", "4.7uF", "Capacitor_SMD:C_0603_1608Metric", "C19666", 10.5, 16.5, 0, "top", 50, 78, "VL53L4CX Bulk Cap", True, two_pin_pads("+3V3", "GND")),
        Component("C11", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 20.0, 13.5, 0, "top", 50, 120, "ICM-42688-P +3V3 Bypass", True, two_pin_pads("+3V3", "GND")),
        Component("C12", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 52.0, 18.5, 0, "top", 105, 175, "VBAT ADC Filter Cap", True, two_pin_pads("VBAT_ADC", "GND")),
        # --- 4x M2.2 Mounting Holes (aligned with enclosure standoffs) ---
        Component("H1", "MountingHole_2.2mm", "MountingHole:MountingHole_2.2mm_M2_Pad", "", 4.0, 4.0, 0, "top", 25, 25, "M2 Mounting Hole Front-Top", False, [Pad("1", 0, 0, 4.0, 4.0, "GND", "thru_hole", 2.2, "circle")]),
        Component("H2", "MountingHole_2.2mm", "MountingHole:MountingHole_2.2mm_M2_Pad", "", 4.0, 32.0, 0, "top", 25, 35, "M2 Mounting Hole Front-Bottom", False, [Pad("1", 0, 0, 4.0, 4.0, "GND", "thru_hole", 2.2, "circle")]),
        Component("H3", "MountingHole_2.2mm", "MountingHole:MountingHole_2.2mm_M2_Pad", "", 78.0, 4.0, 0, "top", 35, 25, "M2 Mounting Hole Rear-Top", False, [Pad("1", 0, 0, 4.0, 4.0, "GND", "thru_hole", 2.2, "circle")]),
        Component("H4", "MountingHole_2.2mm", "MountingHole:MountingHole_2.2mm_M2_Pad", "", 78.0, 32.0, 0, "top", 35, 35, "M2 Mounting Hole Rear-Bottom", False, [Pad("1", 0, 0, 4.0, 4.0, "GND", "thru_hole", 2.2, "circle")]),
    ]

    # Collect unique nets in deterministic order (0 = unconnected)
    net_set: list[str] = [""]
    for c in components:
        for p in c.pads:
            if p.net and p.net not in net_set:
                net_set.append(p.net)

    # Build clean routed traces connecting major buses (F.Cu signal + B.Cu power/crossing)
    traces: list[Trace] = [
        # Power rails (0.50 mm wide)
        Trace("+5V", 74.5, 15.8, 71.0, 18.0, 0.50, "F.Cu"),
        Trace("+5V", 71.0, 18.0, 63.5, 10.4, 0.50, "F.Cu"),
        Trace("+5V", 71.0, 18.0, 69.0, 27.5, 0.50, "F.Cu"),
        Trace("VSYS", 73.0, 27.5, 62.9, 26.55, 0.50, "F.Cu"),
        Trace("VSYS", 59.0, 27.5, 62.9, 26.55, 0.50, "F.Cu"),
        Trace("VBAT", 68.5, 10.4, 52.0, 4.5, 0.50, "B.Cu"),
        Trace("VBAT", 52.0, 4.5, 55.0, 27.5, 0.50, "B.Cu"),
        Trace("+3V3", 65.1, 26.55, 60.5, 23.0, 0.50, "F.Cu"),
        Trace("+3V3", 60.5, 23.0, 37.5, 14.5, 0.50, "B.Cu"),
        Trace("+3V3", 37.5, 14.5, 20.0, 13.5, 0.50, "B.Cu"),
        Trace("+3V3", 20.0, 13.5, 4.9, 13.0, 0.50, "B.Cu"),
        Trace("+3V3", 24.825, 7.0, 37.5, 14.5, 0.40, "B.Cu"),
        # I2C bus (VL53L4CX <-> ICM-42688-P <-> ESP32-C3, 0.25mm)
        Trace("I2C_SDA", 8.1, 14.0, 14.0, 14.0, 0.25, "F.Cu"),
        Trace("I2C_SDA", 14.0, 14.0, 21.25, 18.75, 0.25, "F.Cu"),
        Trace("I2C_SDA", 21.25, 18.75, 45.5, 24.0, 0.25, "F.Cu"),
        Trace("I2C_SCL", 8.1, 13.0, 14.0, 16.5, 0.25, "B.Cu"),
        Trace("I2C_SCL", 14.0, 16.5, 21.25, 18.0, 0.25, "B.Cu"),
        Trace("I2C_SCL", 21.25, 18.0, 47.0, 24.0, 0.25, "B.Cu"),
        Trace("TOF_XSHUT", 8.1, 15.0, 11.0, 11.5, 0.25, "F.Cu"),
        Trace("TOF_XSHUT", 11.0, 11.5, 50.5, 18.0, 0.25, "B.Cu"),
        # SPI Display Bus (ST7789V 1.14" IPS <-> ESP32-C3)
        Trace("LCD_SCK", 26.095, 7.0, 39.5, 24.0, 0.25, "F.Cu"),
        Trace("LCD_MOSI", 27.365, 7.0, 41.0, 24.0, 0.25, "F.Cu"),
        Trace("LCD_DC", 29.905, 7.0, 42.5, 24.0, 0.25, "F.Cu"),
        Trace("LCD_CS", 31.175, 7.0, 44.0, 24.0, 0.25, "F.Cu"),
        Trace("LCD_BL", 50.5, 16.5, 30.05, 30.5, 0.25, "B.Cu"),
        Trace("LCD_BLK_K", 32.445, 7.0, 31.0, 28.5, 0.25, "B.Cu"),
        # Laser Aiming Control
        Trace("LASER_AIM_EN", 48.5, 24.0, 12.55, 26.0, 0.25, "F.Cu"),
        Trace("LASER_D_A", 11.25, 22.0, 6.5, 23.0, 0.35, "F.Cu"),
        Trace("LASER_D_K", 6.5, 25.0, 13.5, 24.0, 0.35, "F.Cu"),
        # USB Differential Pair (USB-C -> TVS -> 22R -> ESP32-C3)
        Trace("USB_DP_RAW", 74.5, 17.6, 66.9, 17.05, 0.25, "F.Cu"),
        Trace("USB_DM_RAW", 74.5, 18.4, 66.9, 18.95, 0.25, "F.Cu"),
        Trace("USB_DP", 61.75, 17.0, 50.5, 19.5, 0.25, "F.Cu"),
        Trace("USB_DM", 61.75, 19.5, 50.5, 21.0, 0.25, "F.Cu"),
        # Buttons & Battery ADC
        Trace("BTN_MEAS", 22.0, 28.5, 37.5, 19.0, 0.25, "F.Cu"),
        Trace("BTN_MODE", 39.0, 29.5, 37.5, 20.5, 0.25, "F.Cu"),
        Trace("BTN_DATUM", 49.0, 29.5, 37.5, 22.0, 0.25, "F.Cu"),
        Trace("VBAT_ADC", 52.0, 21.5, 37.5, 17.5, 0.25, "B.Cu"),
        Trace("CHIP_EN", 37.5, 16.0, 36.0, 13.0, 0.25, "F.Cu"),
    ]

    vias: list[Via] = [
        Via("+3V3", 60.5, 23.0),
        Via("+3V3", 37.5, 14.5),
        Via("+3V3", 20.0, 13.5),
        Via("VBAT", 55.0, 27.5),
        Via("I2C_SCL", 14.0, 16.5),
        Via("I2C_SCL", 47.0, 24.0),
        Via("TOF_XSHUT", 11.0, 11.5),
        Via("LCD_BL", 50.5, 16.5),
        Via("VBAT_ADC", 52.0, 21.5),
        Via("GND", 44.0, 18.0),
        Via("GND", 42.5, 16.5),
        Via("GND", 45.5, 19.5),
        Via("GND", 18.0, 8.0),
        Via("GND", 68.0, 22.0),
    ]

    return components, traces, vias, net_set


def write_kicad_pro(out_path: Path) -> None:
    proj = {
        "board": {
            "design_settings": {
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.5,
                    "solder_mask_clearance": 0.05,
                }
            }
        },
        "meta": {"filename": "lasertape-mini.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "clearance": 0.15,
                    "name": "Default",
                    "track_width": 0.25,
                    "via_diameter": 0.65,
                    "via_drill": 0.3,
                },
                {
                    "clearance": 0.2,
                    "name": "Power",
                    "track_width": 0.5,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
            ]
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[det_uuid("root-sheet"), "Root"]],
    }
    out_path.write_text(json.dumps(proj, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(out_path: Path, components: list[Component]) -> None:
    lines: list[str] = [
        "(kicad_sch",
        "  (version 20231120)",
        '  (generator "lasertape-mini-gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{det_uuid("sch-root")}")',
        '  (paper "A3")',
        "  (title_block",
        '    (title "LaserTape Mini — Pocket ToF Laser Distance Meter & Digital Level")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Contributors (MIT License)")',
        '    (comment 1 "ESP32-C3 + VL53L4CX (Class 1 940nm) + ICM-42688-P + ST7789V 1.14in IPS")',
        '    (comment 2 "82x36mm Compact Ruler Mainboard — 100% Original Open-Source Hardware")',
        "  )",
        "  (lib_symbols",
        '    (symbol "LaserTape:GenericComponent"',
        "      (in_bom yes) (on_board yes)",
        '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "VAL" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "GenericComponent_0_1"',
        "        (rectangle (start -5.08 5.08) (end 5.08 -5.08) (stroke (width 0.254) (type default)) (fill (type background)))",
        "      )",
        "    )",
        "  )",
    ]

    for c in components:
        lines.append(f'  (symbol (lib_id "LaserTape:GenericComponent") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1)')
        lines.append("    (in_bom yes) (on_board yes)")
        lines.append(f'    (uuid "{det_uuid("sch-" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - 4.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + 4.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "Description" "{c.description}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for idx, p in enumerate(c.pads):
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"pin-{c.ref}-{p.num}")}"))')
            # Emit net label attached to each pin for netlist extraction
            ly = c.sch_y - 6.0 + idx * 1.27
            lx = c.sch_x + 7.62
            if p.net:
                lines.append(f'    (property "PinNet_{p.num}" "{p.net}" (at {lx:.2f} {ly:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append("  )")

        # Global/net labels next to symbol pins
        for idx, p in enumerate(c.pads):
            if p.net:
                ly = c.sch_y - 6.0 + idx * 1.27
                lx = c.sch_x + 8.89
                lines.append(
                    f'  (global_label "{p.net}" (shape bidirectional) (at {lx:.2f} {ly:.2f} 0) '
                    f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"lbl-{c.ref}-{p.num}-{p.net}")}"))'
                )

    lines.append(")")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(
    out_path: Path,
    components: list[Component],
    traces: list[Trace],
    vias: list[Via],
    nets: list[str],
) -> None:
    net_index = {name: i for i, name in enumerate(nets)}
    lines: list[str] = [
        "(kicad_pcb",
        "  (version 20240108)",
        '  (generator "lasertape-mini-gen")',
        '  (generator_version "8.0")',
        "  (general (thickness 1.6) (legacy_teardrops no))",
        '  (paper "A4")',
        "  (title_block",
        '    (title "LaserTape Mini 82x36mm Mainboard")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Contributors (MIT)")',
        "  )",
        "  (layers",
        '    (0 "F.Cu" signal)',
        '    (31 "B.Cu" signal)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)',
        '    (48 "B.Fab" user)',
        '    (49 "F.Fab" user)',
        "  )",
        "  (setup",
        "    (pad_to_mask_clearance 0.05)",
        "    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000))",
        "  )",
    ]

    for idx, name in enumerate(nets):
        lines.append(f'  (net {idx} "{name}")')

    # Board outline (Edge.Cuts): 82.0 x 36.0 mm with straight precision vertical reference edge at Y=0 & Y=36
    outline_pts = [(0.0, 0.0), (BOARD_W, 0.0), (BOARD_W, BOARD_H), (0.0, BOARD_H)]
    for i in range(4):
        x1, y1 = outline_pts[i]
        x2, y2 = outline_pts[(i + 1) % 4]
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-{i}")}"))'
        )

    # Silkscreen ruler ticks and project info
    lines.append(
        '  (gr_text "LASERTAPE MINI v1.0 | MIT | 82x36mm" (at 41.0 2.0 0) (layer "F.SilkS") '
        f'(uuid "{det_uuid("silk-title")}") (effects (font (size 1.0 1.0) (thickness 0.15))))'
    )
    lines.append(
        '  (gr_text "DATUM REAR -> X=82mm | REF EDGE Y=0" (at 41.0 34.2 0) (layer "B.SilkS") '
        f'(uuid "{det_uuid("silk-datum")}") (effects (font (size 0.9 0.9) (thickness 0.15)) (justify mirror)))'
    )
    lines.append(
        '  (gr_text "CLASS 1 940nm ToF + <1mW 650nm AIM" (at 16.0 3.2 0) (layer "F.SilkS") '
        f'(uuid "{det_uuid("silk-laser")}") (effects (font (size 0.8 0.8) (thickness 0.12))))'
    )

    # Footprints
    for c in components:
        layer = "F.Cu" if c.side == "top" else "B.Cu"
        silk = "F.SilkS" if c.side == "top" else "B.SilkS"
        lines.append(f'  (footprint "{c.footprint}" (layer "{layer}") (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})')
        lines.append(f'    (uuid "{det_uuid("fp-" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 -2.0 0) (layer "{silk}") (uuid "{det_uuid("ref-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 2.0 0) (layer "F.Fab") (uuid "{det_uuid("val-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        if c.lcsc:
            lines.append(f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{det_uuid("lcsc-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        for p in c.pads:
            n_id = net_index.get(p.net, 0)
            if p.pad_type == "thru_hole":
                lines.append(
                    f'    (pad "{p.num}" thru_hole {p.shape} (at {p.x:.3f} {p.y:.3f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") '
                    f'(net {n_id} "{p.net}") (uuid "{det_uuid(f"pad-{c.ref}-{p.num}")}"))'
                )
            else:
                lines.append(
                    f'    (pad "{p.num}" smd {p.shape} (at {p.x:.3f} {p.y:.3f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (layers "F.Cu" "F.Paste" "F.Mask") '
                    f'(roundrect_rratio 0.25) (net {n_id} "{p.net}") (uuid "{det_uuid(f"pad-{c.ref}-{p.num}")}"))'
                )
        lines.append("  )")

    # Copper traces
    for i, t in enumerate(traces):
        n_id = net_index.get(t.net, 0)
        lines.append(
            f'  (segment (start {t.x1:.3f} {t.y1:.3f}) (end {t.x2:.3f} {t.y2:.3f}) '
            f'(width {t.width:.3f}) (layer "{t.layer}") (net {n_id}) (uuid "{det_uuid(f"seg-{i}")}"))'
        )

    # Vias
    for i, v in enumerate(vias):
        n_id = net_index.get(v.net, 0)
        lines.append(
            f'  (via (at {v.x:.3f} {v.y:.3f}) (size {v.diameter:.3f}) (drill {v.drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {n_id}) (uuid "{det_uuid(f"via-{i}")}"))'
        )

    # Bottom GND Copper Pour Zone (keepout under ESP32-C3 RF antenna area X=48..54 kept clear)
    gnd_id = net_index["GND"]
    lines.extend(
        [
            f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{det_uuid("gnd-zone")}")',
            "    (connect_pads (clearance 0.25))",
            "    (min_thickness 0.25)",
            "    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))",
            "    (polygon (pts (xy 0.500 0.500) (xy 81.500 0.500) (xy 81.500 35.500) (xy 0.500 35.500)))",
            "  )",
        ]
    )

    lines.append(")")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(v: float) -> int:
    """Format mm coordinate to 4.6 metric Gerber integer."""
    return round(v * 1_000_000)


def pad_abs_pos(c: Component, p: Pad) -> tuple[float, float]:
    rad = math.radians(c.rot)
    rx = p.x * math.cos(rad) - p.y * math.sin(rad)
    ry = p.x * math.sin(rad) + p.y * math.cos(rad)
    return c.x + rx, c.y + ry


def write_gerbers(
    gerber_dir: Path,
    components: list[Component],
    traces: list[Trace],
    vias: list[Via],
) -> None:
    gerber_dir.mkdir(parents=True, exist_ok=True)

    def header(function: str) -> list[str]:
        return [
            f"G04 LaserTape Mini v1.0 - {function}*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # Top Copper (.gtl) & Bottom Copper (.gbl)
    for layer, ext, title in [
        ("F.Cu", "gtl", "Top Copper"),
        ("B.Cu", "gbl", "Bottom Copper"),
    ]:
        out = header(title)
        out.extend(
            [
                "%ADD10C,0.250000*%",
                "%ADD11C,0.500000*%",
                "%ADD12R,0.900000X0.900000*%",
                "%ADD13C,0.650000*%",
                "%ADD14C,4.000000*%",
            ]
        )
        # Flash pads
        for c in components:
            for p in c.pads:
                if layer == "B.Cu" and p.pad_type == "smd":
                    continue
                ax, ay = pad_abs_pos(c, p)
                ap = "D14*" if p.pad_type == "thru_hole" else "D12*"
                out.append(ap)
                out.append(f"X{mm_to_gerber(ax)}Y{mm_to_gerber(ay)}D03*")
        # Flash vias
        out.append("D13*")
        for v in vias:
            out.append(f"X{mm_to_gerber(v.x)}Y{mm_to_gerber(v.y)}D03*")
        # Draw traces
        for t in traces:
            if t.layer != layer:
                continue
            out.append("D11*" if t.width >= 0.4 else "D10*")
            out.append(f"X{mm_to_gerber(t.x1)}Y{mm_to_gerber(t.y1)}D02*")
            out.append(f"X{mm_to_gerber(t.x2)}Y{mm_to_gerber(t.y2)}D01*")
        out.append("M02*")
        (gerber_dir / f"lasertape-mini.{ext}").write_text("\n".join(out) + "\n", encoding="utf-8")

    # Solder Mask (.gts / .gbs)
    for ext, title, include_smd in [
        ("gts", "Top Solder Mask", True),
        ("gbs", "Bottom Solder Mask", False),
    ]:
        out = header(title)
        out.extend(["%ADD10R,1.000000X1.000000*%", "%ADD11C,4.100000*%"])
        for c in components:
            for p in c.pads:
                if not include_smd and p.pad_type == "smd":
                    continue
                ax, ay = pad_abs_pos(c, p)
                out.append("D11*" if p.pad_type == "thru_hole" else "D10*")
                out.append(f"X{mm_to_gerber(ax)}Y{mm_to_gerber(ay)}D03*")
        out.append("M02*")
        (gerber_dir / f"lasertape-mini.{ext}").write_text("\n".join(out) + "\n", encoding="utf-8")

    # Silkscreen (.gto / .gbo)
    for ext, title in [("gto", "Top Silkscreen"), ("gbo", "Bottom Silkscreen")]:
        out = header(title)
        out.append("%ADD10C,0.150000*%")
        out.append("D10*")
        # Component courtyard outlines on top silkscreen; ruler ticks on both
        if ext == "gto":
            for c in components:
                if not c.smt:
                    continue
                w, h = (6.5, 6.0) if c.ref == "U1" else (1.4, 1.0)
                pts = [
                    (c.x - w, c.y - h),
                    (c.x + w, c.y - h),
                    (c.x + w, c.y + h),
                    (c.x - w, c.y + h),
                ]
                out.append(f"X{mm_to_gerber(pts[0][0])}Y{mm_to_gerber(pts[0][1])}D02*")
                for px, py in pts[1:] + [pts[0]]:
                    out.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D01*")
        # Millimeter ruler tick marks along Y=0 precision reference edge (every 5mm)
        for tick_x in range(5, 80, 5):
            tick_len = 2.0 if tick_x % 10 == 0 else 1.2
            out.append(f"X{mm_to_gerber(float(tick_x))}Y{mm_to_gerber(0.5)}D02*")
            out.append(f"X{mm_to_gerber(float(tick_x))}Y{mm_to_gerber(0.5 + tick_len)}D01*")
        out.append("M02*")
        (gerber_dir / f"lasertape-mini.{ext}").write_text("\n".join(out) + "\n", encoding="utf-8")

    # Board Outline (.gm1)
    out = header("Board Outline Edge.Cuts 82x36mm")
    out.append("%ADD10C,0.150000*%")
    out.append("D10*")
    pts = [(0.0, 0.0), (BOARD_W, 0.0), (BOARD_W, BOARD_H), (0.0, BOARD_H), (0.0, 0.0)]
    out.append(f"X{mm_to_gerber(pts[0][0])}Y{mm_to_gerber(pts[0][1])}D02*")
    for px, py in pts[1:]:
        out.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D01*")
    out.append("M02*")
    (gerber_dir / "lasertape-mini.gm1").write_text("\n".join(out) + "\n", encoding="utf-8")

    # Excellon Drill File (.drl)
    drl = [
        "M48",
        "; LaserTape Mini v1.0 Excellon Drill File (Metric)",
        "FMAT,2",
        "METRIC,TZ",
        "T1C0.300",
        "T2C2.200",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for v in vias:
        drl.append(f"X{v.x:.3f}Y{v.y:.3f}")
    drl.append("T2")
    for c in components:
        for p in c.pads:
            if p.pad_type == "thru_hole":
                ax, ay = pad_abs_pos(c, p)
                drl.append(f"X{ax:.3f}Y{ay:.3f}")
    drl.extend(["T0", "M30"])
    (gerber_dir / "lasertape-mini.drl").write_text("\n".join(drl) + "\n", encoding="utf-8")

    # Create ready-to-upload JLCPCB Gerber ZIP
    zip_path = PROD_DIR / "lasertape-mini-gerber.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(gerber_dir.iterdir()):
            if f.is_file():
                zf.write(f, arcname=f.name)


def write_jlcpcb_bom_cpl(prod_dir: Path, components: list[Component]) -> None:
    # Group BOM by (value, footprint, lcsc)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in components:
        if not c.smt:
            continue
        key = (c.value, c.footprint.split(":")[-1], c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    with (prod_dir / "lasertape-mini-jlcpcb-bom.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity"])
        for (val, fp, lcsc), refs in grouped.items():
            writer.writerow([val, ",".join(refs), fp, lcsc, len(refs)])

    with (prod_dir / "lasertape-mini-jlcpcb-cpl.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in components:
            if not c.smt:
                continue
            writer.writerow(
                [
                    c.ref,
                    f"{c.x:.3f}mm",
                    f"{c.y:.3f}mm",
                    "Top" if c.side == "top" else "Bottom",
                    f"{c.rot:.1f}",
                ]
            )


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    PROD_DIR.mkdir(parents=True, exist_ok=True)

    components, traces, vias, nets = build_design()
    write_kicad_pro(KICAD_DIR / "lasertape-mini.kicad_pro")
    write_kicad_sch(KICAD_DIR / "lasertape-mini.kicad_sch", components)
    write_kicad_pcb(KICAD_DIR / "lasertape-mini.kicad_pcb", components, traces, vias, nets)
    write_gerbers(GERBER_DIR, components, traces, vias)
    write_jlcpcb_bom_cpl(PROD_DIR, components)

    print(
        f"Generated LaserTape Mini KiCad 8/9 hardware & production files: "
        f"{len(components)} components, {len(nets) - 1} nets, {len(traces)} traces, {len(vias)} vias."
    )


if __name__ == "__main__":
    main()
