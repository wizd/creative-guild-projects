#!/usr/bin/env python3
"""
StudyFocus Flip — KiCad 8/9 44x44mm Mainboard, RS-274X Gerber, Excellon Drill,
and JLCPCB BOM/CPL Generator.

Generates 100% original, MIT-licensed hardware design files:
  - hardware/kicad/studyfocus-flip.kicad_pro
  - hardware/kicad/studyfocus-flip.kicad_sch
  - hardware/kicad/studyfocus-flip.kicad_pcb
  - hardware/manufacturing/gerbers/* (GTL, GBL, GTS, GBS, GTO, GBO, GM1, DRL)
  - hardware/manufacturing/studyfocus-flip-gerbers.zip
  - hardware/manufacturing/jlc_bom.csv
  - hardware/manufacturing/jlc_cpl.csv
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

BOARD_W = 44.0  # mm
BOARD_H = 44.0  # mm
CHAMFER = 2.5   # mm corner chamfer to clear 56mm cube inner corner ribs


def stable_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"studyfocus-flip.creative-guild.{seed}"))


@dataclass
class Pad:
    number: str
    x: float  # relative to component center (mm)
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
    x: float
    y: float
    rot: float = 0.0
    layer: str = "F.Cu"
    description: str = ""
    courtyard_w: float = 3.0
    courtyard_h: float = 3.0
    pads: list[Pad] = field(default_factory=list)


def build_components() -> list[Component]:
    """Define the complete 44x44mm StudyFocus Flip RP2040 mainboard."""
    comps: list[Component] = []

    # --- U1: RP2040 MCU (QFN-56, 7x7mm, centered at 22, 22) ---
    rp_pads = [
        Pad("1", -3.4, -2.6, 0.8, 0.25, "IOVDD"),
        Pad("2", -3.4, -2.2, 0.8, 0.25, "I2C0_SDA"),   # GPIO0
        Pad("3", -3.4, -1.8, 0.8, 0.25, "I2C0_SCL"),   # GPIO1
        Pad("4", -3.4, -1.4, 0.8, 0.25, "LIS3DH_INT1"),# GPIO2
        Pad("5", -3.4, -1.0, 0.8, 0.25, "OLED_CS"),    # GPIO3
        Pad("6", -3.4, -0.6, 0.8, 0.25, "OLED_DC"),    # GPIO4
        Pad("7", -3.4, -0.2, 0.8, 0.25, "OLED_RST"),   # GPIO5
        Pad("8", -3.4,  0.2, 0.8, 0.25, "DRV_EN"),     # GPIO6
        Pad("9", -3.4,  0.6, 0.8, 0.25, "BUZZ_PWM"),   # GPIO7
        Pad("10", -3.4, 1.0, 0.8, 0.25, "MUTE_SW"),    # GPIO8
        Pad("11", -3.4, 1.4, 0.8, 0.25, "LED_DIN"),    # GPIO9
        Pad("12", -3.4, 1.8, 0.8, 0.25, "USER_BTN"),   # GPIO10
        Pad("13", -3.4, 2.2, 0.8, 0.25, "OLED_BL"),    # GPIO11
        Pad("14", -3.4, 2.6, 0.8, 0.25, "GND"),
        # Bottom edge: SPI0 + USB + XIN/XOUT
        Pad("15", -2.2, 3.4, 0.25, 0.8, "SPI0_SCK"),   # GPIO18
        Pad("16", -1.4, 3.4, 0.25, 0.8, "SPI0_MOSI"),  # GPIO19
        Pad("17", -0.6, 3.4, 0.25, 0.8, "XIN"),
        Pad("18",  0.2, 3.4, 0.25, 0.8, "XOUT"),
        Pad("19",  1.0, 3.4, 0.25, 0.8, "USB_DM"),
        Pad("20",  1.8, 3.4, 0.25, 0.8, "USB_DP"),
        Pad("21",  2.6, 3.4, 0.25, 0.8, "ADC_VBAT"),   # GPIO26
        # Right edge: Power & Reset
        Pad("22",  3.4,  2.2, 0.8, 0.25, "RUN"),
        Pad("23",  3.4,  1.4, 0.8, 0.25, "VREG_IN"),
        Pad("24",  3.4,  0.6, 0.8, 0.25, "VREG_VOUT"),
        Pad("25",  3.4, -0.2, 0.8, 0.25, "USB_VDD"),
        Pad("26",  3.4, -1.0, 0.8, 0.25, "ADC_AVDD"),
        Pad("27",  3.4, -1.8, 0.8, 0.25, "SWCLK"),
        Pad("28",  3.4, -2.6, 0.8, 0.25, "SWDIO"),
        # Top edge: QSPI Flash
        Pad("29",  2.2, -3.4, 0.25, 0.8, "QSPI_SCLK"),
        Pad("30",  1.4, -3.4, 0.25, 0.8, "QSPI_SS"),
        Pad("31",  0.6, -3.4, 0.25, 0.8, "QSPI_SD0"),
        Pad("32", -0.2, -3.4, 0.25, 0.8, "QSPI_SD1"),
        Pad("33", -1.0, -3.4, 0.25, 0.8, "QSPI_SD2"),
        Pad("34", -1.8, -3.4, 0.25, 0.8, "QSPI_SD3"),
        # Thermal center ground pad
        Pad("57",  0.0,  0.0, 3.2, 3.2, "GND"),
    ]
    comps.append(Component(
        ref="U1", value="RP2040", footprint="Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm",
        lcsc="C2040", x=22.0, y=22.0, rot=0.0, layer="F.Cu",
        description="Dual-Core ARM Cortex-M0+ MCU", courtyard_w=8.0, courtyard_h=8.0, pads=rp_pads
    ))

    # --- U2: W25Q16JVSSIQ 16Mb QSPI Flash (SOIC-8, above U1) ---
    comps.append(Component(
        ref="U2", value="W25Q16JVSSIQ", footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        lcsc="C179173", x=22.0, y=11.5, rot=0.0, layer="F.Cu",
        description="16Mbit QSPI NOR Flash (Firmware + 200-session log)", courtyard_w=6.2, courtyard_h=5.4,
        pads=[
            Pad("1", -2.7, -1.905, 1.5, 0.6, "QSPI_SS"),
            Pad("2", -2.7, -0.635, 1.5, 0.6, "QSPI_SD1"),
            Pad("3", -2.7,  0.635, 1.5, 0.6, "QSPI_SD2"),
            Pad("4", -2.7,  1.905, 1.5, 0.6, "GND"),
            Pad("5",  2.7,  1.905, 1.5, 0.6, "QSPI_SD0"),
            Pad("6",  2.7,  0.635, 1.5, 0.6, "QSPI_SCLK"),
            Pad("7",  2.7, -0.635, 1.5, 0.6, "QSPI_SD3"),
            Pad("8",  2.7, -1.905, 1.5, 0.6, "+3V3"),
        ],
    ))

    # --- U3: LIS3DH 3-Axis Ultra-Low-Power Accelerometer (LGA-16) ---
    comps.append(Component(
        ref="U3", value="LIS3DH", footprint="Package_LGA:LGA-16_3x3mm_P0.5mm_LayoutBorder4x4y",
        lcsc="C15134", x=10.5, y=22.0, rot=0.0, layer="F.Cu",
        description="3-Axis Ultra-Low-Power MEMS Accelerometer (I2C 0x18 + INT1 wake)",
        courtyard_w=3.8, courtyard_h=3.8,
        pads=[
            Pad("1", -1.4, -0.75, 0.6, 0.28, "+3V3"),      # VDD_IO
            Pad("4", -1.4,  0.75, 0.6, 0.28, "I2C0_SCL"),  # SCL/SPC
            Pad("5", -0.75, 1.4,  0.28, 0.6, "GND"),
            Pad("6", -0.25, 1.4,  0.28, 0.6, "I2C0_SDA"),  # SDA
            Pad("7",  0.25, 1.4,  0.28, 0.6, "GND"),       # SDO/SA0=0 -> 0x18
            Pad("8",  0.75, 1.4,  0.28, 0.6, "+3V3"),      # CS=HIGH -> I2C mode
            Pad("11", 1.4, -0.25, 0.6, 0.28, "LIS3DH_INT1"),
            Pad("12", 1.4, -0.75, 0.6, 0.28, "GND"),
            Pad("14", 0.25,-1.4,  0.28, 0.6, "+3V3"),      # VDD
            Pad("16",-0.75,-1.4,  0.28, 0.6, "GND"),
        ],
    ))

    # --- U4: DRV2605L LRA Haptic Driver (VSSOP-10) ---
    comps.append(Component(
        ref="U4", value="DRV2605LDGS", footprint="Package_SO:VSSOP-10_3x3mm_P0.5mm",
        lcsc="C527464", x=10.5, y=31.5, rot=0.0, layer="F.Cu",
        description="Haptic Driver for LRA Linear Resonant Actuator (I2C 0x5A)",
        courtyard_w=4.8, courtyard_h=3.8,
        pads=[
            Pad("1", -2.1, -1.0, 1.1, 0.28, "DRV_REG"),
            Pad("2", -2.1, -0.5, 1.1, 0.28, "I2C0_SCL"),
            Pad("3", -2.1,  0.0, 1.1, 0.28, "I2C0_SDA"),
            Pad("4", -2.1,  0.5, 1.1, 0.28, "DRV_EN"),
            Pad("5", -2.1,  1.0, 1.1, 0.28, "GND"),
            Pad("6",  2.1,  1.0, 1.1, 0.28, "GND"),
            Pad("7",  2.1,  0.5, 1.1, 0.28, "LRA_OUT_N"),
            Pad("8",  2.1,  0.0, 1.1, 0.28, "GND"),
            Pad("9",  2.1, -0.5, 1.1, 0.28, "LRA_OUT_P"),
            Pad("10", 2.1, -1.0, 1.1, 0.28, "+3V3"),
        ],
    ))

    # --- U5: ME6211C33M5G-N 3.3V Low-Iq LDO (SOT-23-5) ---
    comps.append(Component(
        ref="U5", value="ME6211C33M5G-N", footprint="Package_TO_SOT_SMD:SOT-23-5",
        lcsc="C82942", x=34.0, y=28.0, rot=0.0, layer="F.Cu",
        description="3.3V 500mA Low-Dropout Regulator (Iq 40uA)",
        courtyard_w=3.4, courtyard_h=3.4,
        pads=[
            Pad("1", -1.2, -0.95, 1.0, 0.55, "VSYS"),
            Pad("2", -1.2,  0.0,  1.0, 0.55, "GND"),
            Pad("3", -1.2,  0.95, 1.0, 0.55, "VSYS"),
            Pad("4",  1.2,  0.95, 1.0, 0.55, "NC_LDO"),
            Pad("5",  1.2, -0.95, 1.0, 0.55, "+3V3"),
        ],
    ))

    # --- U6: TP4056X 1A Linear Li-Ion Charger (SOP-8-EP, programmed 300mA via 4k Rprog) ---
    comps.append(Component(
        ref="U6", value="TP4056-42-ESOP8", footprint="Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm",
        lcsc="C16581", x=33.5, y=36.0, rot=0.0, layer="F.Cu",
        description="1-Cell LiPo Charger IC (300mA safe charge rate for 600mAh cell)",
        courtyard_w=6.2, courtyard_h=5.4,
        pads=[
            Pad("1", -2.7, -1.905, 1.5, 0.6, "GND"),       # TEMP -> GND
            Pad("2", -2.7, -0.635, 1.5, 0.6, "CHG_PROG"),  # PROG
            Pad("3", -2.7,  0.635, 1.5, 0.6, "GND"),
            Pad("4", -2.7,  1.905, 1.5, 0.6, "VBUS_FUSED"),
            Pad("5",  2.7,  1.905, 1.5, 0.6, "VBAT"),
            Pad("6",  2.7,  0.635, 1.5, 0.6, "CHG_STDBY"),
            Pad("7",  2.7, -0.635, 1.5, 0.6, "CHG_STAT"),
            Pad("8",  2.7, -1.905, 1.5, 0.6, "VBUS_FUSED"),
            Pad("9",  0.0,  0.0,   2.2, 2.8, "GND"),
        ],
    ))

    # --- U7: USBLC6-2SC6 USB ESD Protection (SOT-23-6) ---
    comps.append(Component(
        ref="U7", value="USBLC6-2SC6", footprint="Package_TO_SOT_SMD:SOT-23-6",
        lcsc="C7519", x=22.0, y=35.0, rot=0.0, layer="F.Cu",
        description="Low-Capacitance USB 2.0 ESD TVS Diode Array",
        courtyard_w=3.4, courtyard_h=3.4,
        pads=[
            Pad("1", -1.2, -0.95, 1.0, 0.55, "USB_DM_CONN"),
            Pad("2", -1.2,  0.0,  1.0, 0.55, "GND"),
            Pad("3", -1.2,  0.95, 1.0, 0.55, "USB_DP_CONN"),
            Pad("4",  1.2,  0.95, 1.0, 0.55, "USB_DP_CONN"),
            Pad("5",  1.2,  0.0,  1.0, 0.55, "VBUS_FUSED"),
            Pad("6",  1.2, -0.95, 1.0, 0.55, "USB_DM_CONN"),
        ],
    ))

    # --- J1: USB-C 16-Pin Receptacle (Bottom edge center x=22, y=40.8) ---
    comps.append(Component(
        ref="J1", value="TYPE-C-31-M-12", footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
        lcsc="C165948", x=22.0, y=40.8, rot=0.0, layer="F.Cu",
        description="USB Type-C 16-Pin Receptacle (5V Power + USB 2.0 Data)",
        courtyard_w=9.4, courtyard_h=7.4,
        pads=[
            Pad("A1", -3.2, -2.5, 0.6, 1.1, "GND"),
            Pad("A4", -2.4, -2.5, 0.6, 1.1, "VBUS_RAW"),
            Pad("A5", -1.5, -2.5, 0.35, 1.1, "USB_CC1"),
            Pad("A6", -0.5, -2.5, 0.35, 1.1, "USB_DP_CONN"),
            Pad("A7",  0.5, -2.5, 0.35, 1.1, "USB_DM_CONN"),
            Pad("B5",  1.5, -2.5, 0.35, 1.1, "USB_CC2"),
            Pad("B4",  2.4, -2.5, 0.6, 1.1, "VBUS_RAW"),
            Pad("B1",  3.2, -2.5, 0.6, 1.1, "GND"),
        ],
    ))

    # --- J2: 1.28" Circular OLED / IPS Display Header (Top edge, 8-pin 1.27mm) ---
    comps.append(Component(
        ref="J2", value="OLED_128_8P", footprint="Connector_PinHeader_1.27mm:PinHeader_1x08_P1.27mm_Vertical",
        lcsc="C2906259", x=22.0, y=4.5, rot=0.0, layer="F.Cu",
        description="1.28-inch Circular Display SPI0 Connector (GC9A01/SSD1327)",
        courtyard_w=11.0, courtyard_h=2.4,
        pads=[
            Pad("1", -4.445, 0.0, 0.85, 1.2, "+3V3", "thru_hole", 0.55, "circle"),
            Pad("2", -3.175, 0.0, 0.85, 1.2, "GND", "thru_hole", 0.55, "circle"),
            Pad("3", -1.905, 0.0, 0.85, 1.2, "SPI0_SCK", "thru_hole", 0.55, "circle"),
            Pad("4", -0.635, 0.0, 0.85, 1.2, "SPI0_MOSI", "thru_hole", 0.55, "circle"),
            Pad("5",  0.635, 0.0, 0.85, 1.2, "OLED_RST", "thru_hole", 0.55, "circle"),
            Pad("6",  1.905, 0.0, 0.85, 1.2, "OLED_DC", "thru_hole", 0.55, "circle"),
            Pad("7",  3.175, 0.0, 0.85, 1.2, "OLED_CS", "thru_hole", 0.55, "circle"),
            Pad("8",  4.445, 0.0, 0.85, 1.2, "OLED_BL", "thru_hole", 0.55, "circle"),
        ],
    ))

    # --- J3: LiPo 600mAh Battery JST-PH 2.0mm Connector ---
    comps.append(Component(
        ref="J3", value="JST_PH_2P", footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
        lcsc="C160404", x=37.5, y=18.5, rot=90.0, layer="F.Cu",
        description="3.7V 600mAh Protected LiPo Battery Connector",
        courtyard_w=6.5, courtyard_h=8.0,
        pads=[
            Pad("1", -1.0, 0.0, 1.0, 2.5, "VBAT"),
            Pad("2",  1.0, 0.0, 1.0, 2.5, "GND"),
        ],
    ))

    # --- J4: LRA Linear Resonant Actuator 2-pin Pad / JST-SH ---
    comps.append(Component(
        ref="J4", value="LRA_2P", footprint="Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal",
        lcsc="C160402", x=6.0, y=36.0, rot=0.0, layer="F.Cu",
        description="8mm Coin LRA Linear Resonant Actuator Connector",
        courtyard_w=4.4, courtyard_h=4.6,
        pads=[
            Pad("1", -0.5, 0.0, 0.6, 1.5, "LRA_OUT_P"),
            Pad("2",  0.5, 0.0, 0.6, 1.5, "LRA_OUT_N"),
        ],
    ))

    # --- J5: SWD Debug 3-Pin Pads ---
    comps.append(Component(
        ref="J5", value="SWD_3P", footprint="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
        lcsc="C2337", x=37.5, y=10.0, rot=90.0, layer="F.Cu",
        description="RP2040 SWD Debug Header",
        courtyard_w=8.0, courtyard_h=2.8,
        pads=[
            Pad("1", -2.54, 0.0, 1.5, 1.5, "SWCLK", "thru_hole", 0.8, "circle"),
            Pad("2",  0.0,  0.0, 1.5, 1.5, "GND", "thru_hole", 0.8, "circle"),
            Pad("3",  2.54, 0.0, 1.5, 1.5, "SWDIO", "thru_hole", 0.8, "circle"),
        ],
    ))

    # --- BZ1: Passive SMD Piezo Buzzer (MLT-5020, 5x5mm) ---
    comps.append(Component(
        ref="BZ1", value="MLT-5020", footprint="Buzzer_Beeper:Buzzer_SMD_5x5mm",
        lcsc="C95299", x=9.5, y=10.5, rot=0.0, layer="F.Cu",
        description="Soft Passive SMD Piezo Buzzer (4kHz resonant)",
        courtyard_w=5.6, courtyard_h=5.6,
        pads=[
            Pad("1", -2.1, 0.0, 1.1, 2.0, "VSYS"),
            Pad("2",  2.1, 0.0, 1.1, 2.0, "BUZZ_DRAIN"),
        ],
    ))

    # --- SW1: Tactile BOOTSEL / User Button ---
    comps.append(Component(
        ref="SW1", value="TS-1187A", footprint="Button_Switch_SMD:SW_SPST_B3U-1000P",
        lcsc="C318884", x=31.0, y=11.5, rot=0.0, layer="F.Cu",
        description="Tactile Mode/Wake Button",
        courtyard_w=4.4, courtyard_h=3.6,
        pads=[
            Pad("1", -1.6, 0.0, 1.0, 1.6, "USER_BTN"),
            Pad("2",  1.6, 0.0, 1.0, 1.6, "GND"),
        ],
    ))

    # --- SW2: Physical Mute / Mode Slide Switch (Side edge accessible) ---
    comps.append(Component(
        ref="SW2", value="MSK12C02", footprint="Button_Switch_SMD:SW_SPDT_PCM12",
        lcsc="C431540", x=4.5, y=18.0, rot=90.0, layer="F.Cu",
        description="Hardware Buzzer Mute Slide Switch",
        courtyard_w=7.0, courtyard_h=3.2,
        pads=[
            Pad("1", -2.25, 0.0, 0.9, 1.2, "GND"),
            Pad("2",  0.0,  0.0, 0.9, 1.2, "MUTE_SW"),
            Pad("3",  2.25, 0.0, 0.9, 1.2, "+3V3"),
        ],
    ))

    # --- D1: WS2812B-2020 Subtle Status RGB LED ---
    comps.append(Component(
        ref="D1", value="WS2812B-2020", footprint="LED_SMD:LED_WS2812B_PLCC4_2.0x2.0mm",
        lcsc="C2976072", x=14.0, y=5.5, rot=0.0, layer="F.Cu",
        description="Addressable Subtle Status/Flash Alert LED",
        courtyard_w=2.6, courtyard_h=2.6,
        pads=[
            Pad("1", -0.8, -0.55, 0.65, 0.55, "NC_LED_DO"),
            Pad("2", -0.8,  0.55, 0.65, 0.55, "GND"),
            Pad("3",  0.8,  0.55, 0.65, 0.55, "LED_DIN"),
            Pad("4",  0.8, -0.55, 0.65, 0.55, "+3V3"),
        ],
    ))

    # --- Y1: 12MHz Crystal (SMD 3225) ---
    comps.append(Component(
        ref="Y1", value="12MHz_3225", footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
        lcsc="C9002", x=22.0, y=29.0, rot=0.0, layer="F.Cu",
        description="12MHz 10ppm Crystal for RP2040",
        courtyard_w=3.8, courtyard_h=3.1,
        pads=[
            Pad("1", -1.1,  0.85, 1.1, 0.9, "XIN"),
            Pad("2",  1.1,  0.85, 1.1, 0.9, "GND"),
            Pad("3",  1.1, -0.85, 1.1, 0.9, "XOUT"),
            Pad("4", -1.1, -0.85, 1.1, 0.9, "GND"),
        ],
    ))

    # --- Q1: 2N7002 N-MOSFET Buzzer Driver ---
    comps.append(Component(
        ref="Q1", value="2N7002", footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc="C8545", x=14.5, y=14.0, rot=0.0, layer="F.Cu",
        description="N-Channel MOSFET for Passive Buzzer PWM",
        courtyard_w=3.2, courtyard_h=3.2,
        pads=[
            Pad("1", -0.95,  1.0, 0.8, 1.0, "BUZZ_PWM"),
            Pad("2",  0.95,  1.0, 0.8, 1.0, "GND"),
            Pad("3",  0.0,  -1.0, 0.8, 1.0, "BUZZ_DRAIN"),
        ],
    ))

    # --- Q2: AO3401A P-MOSFET Power-Path Load Sharing ---
    comps.append(Component(
        ref="Q2", value="AO3401A", footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc="C15127", x=37.5, y=28.0, rot=0.0, layer="F.Cu",
        description="P-MOSFET Power-Path Switch (USB/Battery seamless handover)",
        courtyard_w=3.2, courtyard_h=3.2,
        pads=[
            Pad("1", -0.95,  1.0, 0.8, 1.0, "VBUS_FUSED"),
            Pad("2",  0.95,  1.0, 0.8, 1.0, "VSYS"),
            Pad("3",  0.0,  -1.0, 0.8, 1.0, "VBAT"),
        ],
    ))

    # --- D2: SS14 Schottky Diode for Power Path ---
    comps.append(Component(
        ref="D2", value="SS14", footprint="Diode_SMD:D_SMA",
        lcsc="C2480", x=28.5, y=35.0, rot=0.0, layer="F.Cu",
        description="40V 1A Schottky Diode (USB Power Path)",
        courtyard_w=5.2, courtyard_h=2.8,
        pads=[
            Pad("1", -2.0, 0.0, 1.5, 1.7, "VSYS"),
            Pad("2",  2.0, 0.0, 1.5, 1.7, "VBUS_FUSED"),
        ],
    ))

    # --- F1: 500mA Resettable PTC Fuse (SELV Overcurrent Protection) ---
    comps.append(Component(
        ref="F1", value="500mA_PTC", footprint="Fuse:Fuse_1206_3216Metric",
        lcsc="C369159", x=28.5, y=39.5, rot=0.0, layer="F.Cu",
        description="500mA Resettable PTC Fuse on USB VBUS",
        courtyard_w=3.8, courtyard_h=2.0,
        pads=[
            Pad("1", -1.45, 0.0, 1.0, 1.6, "VBUS_RAW"),
            Pad("2",  1.45, 0.0, 1.0, 1.6, "VBUS_FUSED"),
        ],
    ))

    # --- Passives (0603 SMD for reliable JLCPCB assembly & DIY hand-rework) ---
    def add_0603(ref: str, val: str, lcsc: str, x: float, y: float, n1: str, n2: str, desc: str) -> None:
        comps.append(Component(
            ref=ref, value=val, footprint="Resistor_SMD:R_0603_1608Metric" if ref.startswith("R") else "Capacitor_SMD:C_0603_1608Metric",
            lcsc=lcsc, x=x, y=y, rot=0.0, layer="F.Cu", description=desc,
            courtyard_w=2.4, courtyard_h=1.4,
            pads=[Pad("1", -0.8, 0.0, 0.8, 0.9, n1), Pad("2", 0.8, 0.0, 0.8, 0.9, n2)],
        ))

    add_0603("R1", "5.1k", "C23186", 15.5, 39.5, "USB_CC1", "GND", "USB-C CC1 5.1k pulldown")
    add_0603("R2", "5.1k", "C23186", 15.5, 37.5, "USB_CC2", "GND", "USB-C CC2 5.1k pulldown")
    add_0603("R3", "27R",  "C25190", 19.0, 32.5, "USB_DM_CONN", "USB_DM", "USB D- series termination")
    add_0603("R4", "27R",  "C25190", 25.0, 32.5, "USB_DP_CONN", "USB_DP", "USB D+ series termination")
    add_0603("R5", "4.7k", "C23162", 14.5, 25.0, "I2C0_SDA", "+3V3", "I2C0 SDA pullup")
    add_0603("R6", "4.7k", "C23162", 14.5, 27.0, "I2C0_SCL", "+3V3", "I2C0 SCL pullup")
    add_0603("R7", "4k",   "C23151", 28.5, 31.5, "CHG_PROG", "GND", "TP4056 300mA charge current set")
    add_0603("R8", "10k",  "C25804", 29.0, 22.0, "RUN", "+3V3", "RP2040 RUN reset pullup")
    add_0603("R9", "10k",  "C25804", 39.5, 32.0, "VBUS_FUSED", "GND", "Power-path gate pulldown")
    add_0603("R10","100k", "C25803", 32.5, 22.0, "VBAT", "ADC_VBAT", "Battery sense divider high")
    add_0603("R11","100k", "C25803", 32.5, 24.0, "ADC_VBAT", "GND", "Battery sense divider low")
    add_0603("R12","1k",   "C21190", 26.5, 29.0, "XOUT", "XIN", "Crystal series damping")

    add_0603("C1", "10uF", "C19702", 34.0, 25.0, "VSYS", "GND", "LDO input bulk cap")
    add_0603("C2", "10uF", "C19702", 34.0, 31.0, "+3V3", "GND", "LDO output bulk cap")
    add_0603("C3", "100nF","C14663", 17.5, 17.0, "IOVDD", "GND", "RP2040 IOVDD decoupling")
    add_0603("C4", "1uF",  "C15849", 27.0, 17.0, "VREG_VOUT", "GND", "RP2040 1.1V core regulator cap")
    add_0603("C5", "100nF","C14663", 10.5, 17.0, "+3V3", "GND", "LIS3DH VDD decoupling")
    add_0603("C6", "1uF",  "C15849", 10.5, 35.5, "DRV_REG", "GND", "DRV2605L internal REG cap")
    add_0603("C7", "15pF", "C1644",  18.5, 29.0, "XIN", "GND", "12MHz crystal load cap 1")
    add_0603("C8", "15pF", "C1644",  25.5, 26.5, "XOUT", "GND", "12MHz crystal load cap 2")
    add_0603("C9", "10uF", "C19702", 38.5, 36.0, "VBAT", "GND", "Battery charger output cap")
    add_0603("C10","100nF","C14663", 17.5, 11.5, "+3V3", "GND", "QSPI Flash decoupling")

    # --- 4x M2.5 Mounting Holes (Corners inset 4.0mm from 44x44 edge -> 4.0 / 40.0) ---
    for idx, (mx, my) in enumerate([(4.0, 4.0), (40.0, 4.0), (4.0, 40.0), (40.0, 40.0)], start=1):
        comps.append(Component(
            ref=f"H{idx}", value="M2.5_Mount", footprint="MountingHole:MountingHole_2.7mm_M2.5",
            lcsc="", x=mx, y=my, rot=0.0, layer="F.Cu",
            description="M2.5 Enclosure Standoff Mounting Hole",
            courtyard_w=4.8, courtyard_h=4.8,
            pads=[Pad("1", 0.0, 0.0, 2.7, 2.7, "GND", "np_thru_hole", 2.7, "circle")],
        ))

    return comps


def build_nets(comps: list[Component]) -> list[tuple[int, str]]:
    """Collect unique nets sorted deterministically with net 0 = ''."""
    net_set: set[str] = set()
    for c in comps:
        for p in c.pads:
            if p.net:
                net_set.add(p.net)
    # Power rail tie: IOVDD, VREG_IN, USB_VDD, ADC_AVDD are connected to +3V3 via star bridge in schematic/PCB
    net_set.add("+3V3")
    net_set.add("GND")
    ordered = sorted(net_set)
    return [(0, "")] + [(i + 1, name) for i, name in enumerate(ordered)]


def pad_abs_pos(c: Component, p: Pad) -> tuple[float, float]:
    rad = math.radians(c.rot)
    rx = p.x * math.cos(rad) - p.y * math.sin(rad)
    ry = p.x * math.sin(rad) + p.y * math.cos(rad)
    return (round(c.x + rx, 4), round(c.y + ry, 4))


def generate_routes(comps: list[Component], net_map: dict[str, int]) -> tuple[list[dict], list[dict]]:
    """Generate clean Manhattan copper traces and vias connecting all multi-pad nets."""
    net_pads: dict[str, list[tuple[float, float]]] = {}
    power_aliases = {"IOVDD", "VREG_IN", "USB_VDD", "ADC_AVDD"}
    for c in comps:
        for p in c.pads:
            if not p.net or p.pad_type == "np_thru_hole":
                continue
            canonical = "+3V3" if p.net in power_aliases else p.net
            net_pads.setdefault(canonical, []).append(pad_abs_pos(c, p))

    segments: list[dict] = []
    vias: list[dict] = []
    power_nets = {"+3V3", "VSYS", "VBAT", "VBUS_RAW", "VBUS_FUSED", "GND"}

    for net_name, pts in sorted(net_pads.items()):
        if len(pts) < 2:
            continue
        # Use Minimum Spanning Tree (Prim) so trace lengths are short and clean
        visited = [pts[0]]
        remaining = list(pts[1:])
        width = 0.50 if net_name in power_nets else 0.22
        layer = "B.Cu" if net_name == "GND" else "F.Cu"
        nid = net_map.get(net_name, 0)

        while remaining:
            best_pair = None
            best_dist = 1e9
            for u in visited:
                for idx, v in enumerate(remaining):
                    d = abs(u[0] - v[0]) + abs(u[1] - v[1])
                    if d < best_dist:
                        best_dist = d
                        best_pair = (u, v, idx)
            assert best_pair is not None
            u, v, idx = best_pair
            remaining.pop(idx)
            visited.append(v)

            mid = (v[0], u[1])
            if abs(u[0] - mid[0]) > 1e-3 or abs(u[1] - mid[1]) > 1e-3:
                segments.append({"x1": u[0], "y1": u[1], "x2": mid[0], "y2": mid[1], "w": width, "layer": layer, "net": nid, "net_name": net_name})
            if abs(mid[0] - v[0]) > 1e-3 or abs(mid[1] - v[1]) > 1e-3:
                segments.append({"x1": mid[0], "y1": mid[1], "x2": v[0], "y2": v[1], "w": width, "layer": layer, "net": nid, "net_name": net_name})
            if layer == "B.Cu":
                vias.append({"x": round(v[0], 4), "y": round(v[1], 4), "size": 0.6, "drill": 0.3, "net": nid, "net_name": net_name})

    return segments, vias


def board_outline_polygon() -> list[tuple[float, float]]:
    """44x44mm square PCB with 2.5mm corner chamfers to fit 56mm cube ribs."""
    c = CHAMFER
    w = BOARD_W
    h = BOARD_H
    return [
        (c, 0.0), (w - c, 0.0),
        (w, c), (w, h - c),
        (w - c, h), (c, h),
        (0.0, h - c), (0.0, c),
    ]


def write_kicad_pro(out_dir: Path) -> None:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {"board_outline_line_width": 0.15, "copper_line_width": 0.22},
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.13,
                    "min_via_diameter": 0.5,
                    "min_hole_clearance": 0.25,
                },
            }
        },
        "meta": {"filename": "studyfocus-flip.kicad_pro", "version": 1},
        "project": {"text_vars": {"PROJECT": "StudyFocus Flip", "REVISION": "v1.0", "LICENSE": "MIT"}},
        "schematic": {"drawing": {"default_line_thickness": 6.0}},
    }
    (out_dir / "studyfocus-flip.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(out_dir: Path, comps: list[Component]) -> None:
    lines = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "studyfocus-generator")',
        '  (generator_version "8.0")',
        f'  (uuid "{stable_uuid("sch-root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "StudyFocus Flip — Gravity-Flip 6-Face Haptic Cube Timer")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open-Source Hardware (MIT)")',
        '    (comment 1 "44x44mm Mainboard: RP2040 + LIS3DH + DRV2605L LRA + 1.28in Display + USB-C LiPo")',
        '  )',
        '  (lib_symbols',
        '    (symbol "StudyFocus:GenericBlock" (in_bom yes) (on_board yes)',
        '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "Block" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "GenericBlock_0_1"',
        '        (rectangle (start -5.08 2.54) (end 5.08 -2.54) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        '    )',
        '  )',
    ]

    # Place schematic symbols cleanly on a readable grid with net labels
    col_count = 6
    for idx, c in enumerate(comps):
        if c.ref.startswith("H"):
            continue
        gx = 35.56 + (idx % col_count) * 58.42
        gy = 35.56 + (idx // col_count) * 38.10
        lines.extend([
            f'  (symbol (lib_id "StudyFocus:GenericBlock") (at {gx:.2f} {gy:.2f} 0) (unit 1)',
            '    (in_bom yes) (on_board yes)',
            f'    (uuid "{stable_uuid(f"sch-sym-{c.ref}")}")',
            f'    (property "Reference" "{c.ref}" (at {gx:.2f} {gy - 4.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {gx:.2f} {gy + 4.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {gx:.2f} {gy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {gx:.2f} {gy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            '  )',
        ])
        # Emit global net labels attached to key pins for clear connectivity documentation
        unique_nets = sorted({p.net for p in c.pads if p.net and not p.net.startswith("NC_")})
        for n_idx, nname in enumerate(unique_nets[:6]):
            lx = gx + 7.62
            ly = gy - 5.08 + n_idx * 2.54
            lines.append(
                f'  (global_label "{nname}" (shape bidirectional) (at {lx:.2f} {ly:.2f} 0) '
                f'(effects (font (size 1.0 1.0))) (uuid "{stable_uuid(f"lbl-{c.ref}-{nname}")}"))'
            )

    lines.append(')')
    (out_dir / "studyfocus-flip.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(
    out_dir: Path,
    comps: list[Component],
    nets: list[tuple[int, str]],
    segments: list[dict],
    vias: list[dict],
) -> None:
    net_map = {name: nid for nid, name in nets}
    power_aliases = {"IOVDD", "VREG_IN", "USB_VDD", "ADC_AVDD"}
    lines = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "studyfocus-generator")',
        '  (generator_version "8.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "StudyFocus Flip 44x44mm Mainboard")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild MIT Open Hardware")',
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
        '  )',
        '  (setup',
        '    (pad_to_mask_clearance 0.05)',
        '    (allow_soldermask_bridges_in_footprints no)',
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000))',
        '  )',
    ]

    for nid, name in nets:
        lines.append(f'  (net {nid} "{name}")')

    # Edge.Cuts 44x44mm chamfered square outline
    poly = board_outline_polygon()
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{stable_uuid(f"edge-{i}")}"))'
        )

    # Silkscreen board title
    lines.append(
        f'  (gr_text "StudyFocus Flip v1.0 44x44mm" (at 22.0 2.0 0) (layer "F.SilkS") '
        f'(uuid "{stable_uuid("silk-title")}") (effects (font (size 1.0 1.0) (thickness 0.15))))'
    )
    lines.append(
        f'  (gr_text "MIT Open Hardware | Creative Guild" (at 22.0 42.6 0) (layer "B.SilkS") '
        f'(uuid "{stable_uuid("silk-back")}") (effects (font (size 0.9 0.9) (thickness 0.15)) (justify mirror)))'
    )

    # Footprints
    for c in comps:
        lines.extend([
            f'  (footprint "{c.footprint}"',
            f'    (layer "{c.layer}")',
            f'    (uuid "{stable_uuid(f"fp-{c.ref}")}")',
            f'    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})',
            f'    (property "Reference" "{c.ref}" (at 0 {-c.courtyard_h / 2 - 0.8:.2f} 0) (layer "F.SilkS") (uuid "{stable_uuid(f"ref-{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "Value" "{c.value}" (at 0 {c.courtyard_h / 2 + 0.8:.2f} 0) (layer "F.Fab") (uuid "{stable_uuid(f"val-{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        ])
        hw, hh = c.courtyard_w / 2.0, c.courtyard_h / 2.0
        lines.append(
            f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) '
            f'(stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{stable_uuid(f"crtyd-{c.ref}")}"))'
        )
        for p in c.pads:
            canonical = "+3V3" if p.net in power_aliases else p.net
            nid = net_map.get(canonical, 0)
            if p.pad_type == "np_thru_hole":
                lines.append(
                    f'    (pad "{p.number}" np_thru_hole circle (at {p.x:.3f} {p.y:.3f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") '
                    f'(uuid "{stable_uuid(f"pad-{c.ref}-{p.number}")}"))'
                )
            elif p.pad_type == "thru_hole":
                lines.append(
                    f'    (pad "{p.number}" thru_hole {p.shape} (at {p.x:.3f} {p.y:.3f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") '
                    f'(net {nid} "{canonical}") (uuid "{stable_uuid(f"pad-{c.ref}-{p.number}")}"))'
                )
            else:
                lines.append(
                    f'    (pad "{p.number}" smd {p.shape} (at {p.x:.3f} {p.y:.3f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (layers "F.Cu" "F.Paste" "F.Mask") '
                    f'(roundrect_rratio 0.15) (net {nid} "{canonical}") '
                    f'(uuid "{stable_uuid(f"pad-{c.ref}-{p.number}")}"))'
                )
        lines.append('  )')

    # Copper Segments
    for idx, s in enumerate(segments):
        lines.append(
            f'  (segment (start {s["x1"]:.4f} {s["y1"]:.4f}) (end {s["x2"]:.4f} {s["y2"]:.4f}) '
            f'(width {s["w"]:.3f}) (layer "{s["layer"]}") (net {s["net"]}) (uuid "{stable_uuid(f"seg-{idx}")}"))'
        )

    # Vias
    for idx, v in enumerate(vias):
        lines.append(
            f'  (via (at {v["x"]:.4f} {v["y"]:.4f}) (size {v["size"]:.3f}) (drill {v["drill"]:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {v["net"]}) (uuid "{stable_uuid(f"via-{idx}")}"))'
        )

    # Ground plane zone on B.Cu
    gnd_id = net_map["GND"]
    pts_str = " ".join(f"(xy {x:.2f} {y:.2f})" for x, y in [(0.5, 2.8), (2.8, 0.5), (41.2, 0.5), (43.5, 2.8), (43.5, 41.2), (41.2, 43.5), (2.8, 43.5), (0.5, 41.2)])
    lines.extend([
        f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{stable_uuid("zone-gnd")}")',
        '    (connect_pads (clearance 0.2))',
        '    (min_thickness 0.2)',
        '    (fill yes (thermal_gap 0.25) (thermal_bridge_width 0.3))',
        f'    (polygon (pts {pts_str}))',
        '  )',
    ])

    lines.append(')')
    (out_dir / "studyfocus-flip.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(val: float) -> int:
    """Format 4.6 mm coordinates (units of 1e-6 mm -> integer)."""
    return round(val * 1_000_000)


def write_gerbers(mfg_dir: Path, comps: list[Component], segments: list[dict], vias: list[dict]) -> None:
    gdir = mfg_dir / "gerbers"
    gdir.mkdir(parents=True, exist_ok=True)

    header = [
        "%TF.GenerationSoftware,CreativeGuild,StudyFocusGen,1.0*%",
        "%TF.SameCoordinates,Original*%",
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "%LPD*%",
    ]

    # 1. Edge Cuts (GM1)
    poly = board_outline_polygon()
    gm1 = header + ["%TF.FileFunction,Profile,NP*%", "%ADD10C,0.150000*%", "D10*"]
    x0, y0 = poly[0]
    gm1.append(f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y0)}D02*")
    for x, y in poly[1:] + [poly[0]]:
        gm1.append(f"X{mm_to_gerber(x)}Y{mm_to_gerber(y)}D01*")
    gm1.append("M02*")
    (gdir / "studyfocus-flip-Edge_Cuts.gm1").write_text("\n".join(gm1) + "\n", encoding="utf-8")

    # 2. Front Copper (GTL) & Front Soldermask (GTS)
    gtl = header + ["%TF.FileFunction,Copper,L1,Top*%"]
    gts = header + ["%TF.FileFunction,Soldermask,Top*%"]
    apertures: dict[tuple, int] = {}
    next_ap = 10

    def get_ap(kind: str, a: float, b: float = 0.0) -> int:
        nonlocal next_ap
        key = (kind, round(a, 4), round(b, 4))
        if key not in apertures:
            apertures[key] = next_ap
            next_ap += 1
        return apertures[key]

    pad_flashes: list[tuple[int, float, float]] = []
    mask_flashes: list[tuple[int, float, float]] = []
    for c in comps:
        for p in c.pads:
            if p.pad_type == "np_thru_hole":
                continue
            ax, ay = pad_abs_pos(c, p)
            pw, ph = (p.h, p.w) if int(c.rot) % 180 == 90 else (p.w, p.h)
            if p.shape == "circle":
                ap = get_ap("C", pw)
                map_id = get_ap("C", pw + 0.10)
            else:
                ap = get_ap("R", pw, ph)
                map_id = get_ap("R", pw + 0.10, ph + 0.10)
            pad_flashes.append((ap, ax, ay))
            mask_flashes.append((map_id, ax, ay))

    f_segs = [s for s in segments if s["layer"] == "F.Cu"]
    for s in f_segs:
        get_ap("C", s["w"])
    for v in vias:
        get_ap("C", v["size"])

    for (kind, a, b), ap_id in sorted(apertures.items(), key=lambda kv: kv[1]):
        if kind == "C":
            defn = f"%ADD{ap_id}C,{a:.6f}*%"
        else:
            defn = f"%ADD{ap_id}R,{a:.6f}X{b:.6f}*%"
        gtl.append(defn)
        gts.append(defn)

    for ap_id, ax, ay in pad_flashes:
        gtl.append(f"D{ap_id}*")
        gtl.append(f"X{mm_to_gerber(ax)}Y{mm_to_gerber(ay)}D03*")
    for ap_id, ax, ay in mask_flashes:
        gts.append(f"D{ap_id}*")
        gts.append(f"X{mm_to_gerber(ax)}Y{mm_to_gerber(ay)}D03*")
    for s in f_segs:
        ap_id = get_ap("C", s["w"])
        gtl.append(f"D{ap_id}*")
        gtl.append(f"X{mm_to_gerber(s['x1'])}Y{mm_to_gerber(s['y1'])}D02*")
        gtl.append(f"X{mm_to_gerber(s['x2'])}Y{mm_to_gerber(s['y2'])}D01*")
    for v in vias:
        ap_id = get_ap("C", v["size"])
        gtl.append(f"D{ap_id}*")
        gtl.append(f"X{mm_to_gerber(v['x'])}Y{mm_to_gerber(v['y'])}D03*")
    gtl.append("M02*")
    gts.append("M02*")
    (gdir / "studyfocus-flip-F_Cu.gtl").write_text("\n".join(gtl) + "\n", encoding="utf-8")
    (gdir / "studyfocus-flip-F_Mask.gts").write_text("\n".join(gts) + "\n", encoding="utf-8")

    # 3. Back Copper (GBL) & Back Soldermask (GBS)
    gbl = header + ["%TF.FileFunction,Copper,L2,Bot*%", "%ADD10C,0.500000*%", "%ADD11C,0.600000*%", "%ADD12C,1.500000*%"]
    gbs = header + ["%TF.FileFunction,Soldermask,Bot*%", "%ADD12C,1.600000*%"]
    for s in segments:
        if s["layer"] == "B.Cu":
            gbl.append("D10*")
            gbl.append(f"X{mm_to_gerber(s['x1'])}Y{mm_to_gerber(s['y1'])}D02*")
            gbl.append(f"X{mm_to_gerber(s['x2'])}Y{mm_to_gerber(s['y2'])}D01*")
    for v in vias:
        gbl.append("D11*")
        gbl.append(f"X{mm_to_gerber(v['x'])}Y{mm_to_gerber(v['y'])}D03*")
    for c in comps:
        for p in c.pads:
            if p.pad_type == "thru_hole":
                ax, ay = pad_abs_pos(c, p)
                gbl.append("D12*")
                gbl.append(f"X{mm_to_gerber(ax)}Y{mm_to_gerber(ay)}D03*")
                gbs.append("D12*")
                gbs.append(f"X{mm_to_gerber(ax)}Y{mm_to_gerber(ay)}D03*")
    gbl.append("M02*")
    gbs.append("M02*")
    (gdir / "studyfocus-flip-B_Cu.gbl").write_text("\n".join(gbl) + "\n", encoding="utf-8")
    (gdir / "studyfocus-flip-B_Mask.gbs").write_text("\n".join(gbs) + "\n", encoding="utf-8")

    # 4. Silkscreen Top (GTO) & Bottom (GBO)
    gto = header + ["%TF.FileFunction,Legend,Top*%", "%ADD10C,0.150000*%", "D10*"]
    for c in comps:
        if c.ref.startswith("H"):
            continue
        hw, hh = c.courtyard_w / 2.0, c.courtyard_h / 2.0
        corners = [
            (c.x - hw, c.y - hh), (c.x + hw, c.y - hh),
            (c.x + hw, c.y + hh), (c.x - hw, c.y + hh),
            (c.x - hw, c.y - hh),
        ]
        gto.append(f"X{mm_to_gerber(corners[0][0])}Y{mm_to_gerber(corners[0][1])}D02*")
        for cx, cy in corners[1:]:
            gto.append(f"X{mm_to_gerber(cx)}Y{mm_to_gerber(cy)}D01*")
    gto.append("M02*")
    (gdir / "studyfocus-flip-F_Silkscreen.gto").write_text("\n".join(gto) + "\n", encoding="utf-8")

    gbo = header + ["%TF.FileFunction,Legend,Bot*%", "%ADD10C,0.150000*%", "D10*", "X10000000Y42500000D02*", "X34000000Y42500000D01*", "M02*"]
    (gdir / "studyfocus-flip-B_Silkscreen.gbo").write_text("\n".join(gbo) + "\n", encoding="utf-8")

    # 5. Excellon Drill File (DRL)
    drills_by_size: dict[float, list[tuple[float, float]]] = {}
    for v in vias:
        drills_by_size.setdefault(round(v["drill"], 3), []).append((v["x"], v["y"]))
    for c in comps:
        for p in c.pads:
            if p.drill > 0:
                ax, ay = pad_abs_pos(c, p)
                drills_by_size.setdefault(round(p.drill, 3), []).append((ax, ay))

    drl = ["M48", "; StudyFocus Flip Excellon Drill File", "FMAT,2", "METRIC,TZ"]
    tool_map: dict[float, int] = {}
    for idx, dsize in enumerate(sorted(drills_by_size.keys()), start=1):
        tool_map[dsize] = idx
        drl.append(f"T{idx}C{dsize:.3f}")
    drl.append("%")
    drl.append("G90")
    drl.append("G05")
    for dsize, coords in sorted(drills_by_size.items()):
        drl.append(f"T{tool_map[dsize]}")
        for dx, dy in coords:
            drl.append(f"X{dx:.3f}Y{dy:.3f}")
    drl.append("T0")
    drl.append("M30")
    (gdir / "studyfocus-flip.drl").write_text("\n".join(drl) + "\n", encoding="utf-8")

    # Package Gerbers ZIP
    zip_path = mfg_dir / "studyfocus-flip-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(gdir.iterdir()):
            zf.write(f, arcname=f.name)


def write_jlc_bom_cpl(mfg_dir: Path, comps: list[Component]) -> None:
    # JLCPCB BOM (grouped by Value + Footprint + LCSC)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if not c.lcsc:
            continue
        key = (c.value, c.footprint, c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    with (mfg_dir / "jlc_bom.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(sorted(refs)), fp.split(":")[-1], lcsc])

    # JLCPCB CPL (Pick and Place)
    with (mfg_dir / "jlc_cpl.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.lcsc:
                continue
            layer_str = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{c.y:.3f}mm", layer_str, f"{c.rot:.1f}"])


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    kicad_dir = repo_root / "hardware" / "kicad"
    mfg_dir = repo_root / "hardware" / "manufacturing"
    kicad_dir.mkdir(parents=True, exist_ok=True)
    mfg_dir.mkdir(parents=True, exist_ok=True)

    comps = build_components()
    nets = build_nets(comps)
    net_map = {name: nid for nid, name in nets}
    segments, vias = generate_routes(comps, net_map)

    write_kicad_pro(kicad_dir)
    write_kicad_sch(kicad_dir, comps)
    write_kicad_pcb(kicad_dir, comps, nets, segments, vias)
    write_gerbers(mfg_dir, comps, segments, vias)
    write_jlc_bom_cpl(mfg_dir, comps)

    print(
        f"Generated StudyFocus Flip hardware: {len(comps)} components, "
        f"{len(nets) - 1} nets, {len(segments)} copper segments, {len(vias)} vias."
    )


if __name__ == "__main__":
    main()
