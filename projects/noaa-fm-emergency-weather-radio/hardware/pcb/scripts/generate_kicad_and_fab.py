#!/usr/bin/env python3
"""Generate KiCad 8/9 project, schematic, PCB (112x64mm), RS-274X Gerbers,
Excellon drill, and JLCPCB BOM/CPL for SolarAlert Radio.

100% original MIT open-source design for Creative Guild Project #77.
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

BOARD_W = 112.0
BOARD_H = 64.0
CORNER_R = 4.0

ROOT = Path(__file__).resolve().parents[1]
KICAD_DIR = ROOT / "kicad"
FAB_DIR = KICAD_DIR / "fab"
GERBER_DIR = FAB_DIR / "gerbers"


def stable_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"solaralert.radio.{seed}"))


@dataclass(frozen=True)
class PadDef:
    num: str
    x: float
    y: float
    w: float
    h: float
    drill: float = 0.0  # 0 => SMD, >0 => THT
    net: str = ""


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
    body_w: float = 4.0
    body_h: float = 3.0
    pads: list[PadDef] = field(default_factory=list)
    jlc_smt: bool = True
    description: str = ""


def make_smd_2pin(w: float, h: float, pitch: float, n1: str, n2: str) -> list[PadDef]:
    return [
        PadDef("1", -pitch / 2, 0.0, w, h, 0.0, n1),
        PadDef("2", pitch / 2, 0.0, w, h, 0.0, n2),
    ]


def make_tht_row(
    nets: list[str], pitch: float = 2.54, drill: float = 0.9, pad: float = 1.65
) -> list[PadDef]:
    n = len(nets)
    x0 = -((n - 1) * pitch) / 2.0
    return [PadDef(str(i + 1), x0 + i * pitch, 0.0, pad, pad, drill, net) for i, net in enumerate(nets)]


def make_dual_row_smd(
    left_nets: list[str],
    right_nets: list[str],
    pitch: float = 1.27,
    row_span: float = 5.4,
    pad_w: float = 1.4,
    pad_h: float = 0.65,
) -> list[PadDef]:
    pads: list[PadDef] = []
    n_left = len(left_nets)
    y0_l = -((n_left - 1) * pitch) / 2.0
    for i, net in enumerate(left_nets):
        pads.append(PadDef(str(i + 1), -row_span / 2.0, y0_l + i * pitch, pad_w, pad_h, 0.0, net))
    n_right = len(right_nets)
    y0_r = ((n_right - 1) * pitch) / 2.0
    for i, net in enumerate(right_nets):
        pads.append(
            PadDef(str(n_left + i + 1), row_span / 2.0, y0_r - i * pitch, pad_w, pad_h, 0.0, net)
        )
    return pads


def build_components() -> list[Component]:
    comps: list[Component] = [
        # --- MCU: ESP32-C3-WROOM-02 (Top-Center-Left, antenna near top edge) ---
        Component(
            ref="U1",
            value="ESP32-C3-WROOM-02-N4",
            footprint="RF_Module:ESP32-C3-WROOM-02",
            lcsc="C2934560",
            x=44.0,
            y=15.0,
            rot=0.0,
            layer="F.Cu",
            body_w=18.0,
            body_h=20.0,
            pads=make_dual_row_smd(
                [
                    "GND",
                    "+3V3",
                    "MCU_EN",
                    "NTC_SENSE",
                    "VBAT_SENSE",
                    "AUDIO_ALERT_ADC",
                    "AMP_SHDN_N",
                    "I2C_SDA",
                    "I2C_SCL",
                ],
                [
                    "RADIO_RST_N",
                    "LED_SPOT_PWM",
                    "LED_SOS_RED",
                    "BTN_SOS_BOOT",
                    "LED_SOS_WHT",
                    "USB_D_N",
                    "USB_D_P",
                    "ENC_A",
                    "ENC_B",
                ],
                pitch=1.5,
                row_span=17.2,
                pad_w=1.8,
                pad_h=0.9,
            ),
            description="ESP32-C3 RISC-V 4MB Flash MCU Module",
        ),
        # --- RF Receiver 1: Si4735-D60 (FM 64-108MHz / AM / SW) ---
        Component(
            ref="U2",
            value="Si4735-D60-GU",
            footprint="Package_SO:SSOP-24_3.9x8.7mm_P0.635mm",
            lcsc="C519621",
            x=72.0,
            y=16.0,
            rot=0.0,
            layer="F.Cu",
            body_w=6.2,
            body_h=9.0,
            pads=make_dual_row_smd(
                [
                    "GND",
                    "RF_FM_IN",
                    "RF_GND",
                    "RF_AM_IN",
                    "RADIO_RST_N",
                    "I2C_SCL",
                    "I2C_SDA",
                    "+3V3",
                ],
                [
                    "XTAL_32K_A",
                    "XTAL_32K_B",
                    "AUDIO_R",
                    "AUDIO_L",
                    "GND",
                    "+3V3",
                    "GND",
                    "SI4735_SEN",
                ],
                pitch=0.8,
                row_span=5.6,
                pad_w=1.2,
                pad_h=0.42,
            ),
            description="FM/AM/SW Digital Broadcast Radio IC (I2C 0x11)",
        ),
        # --- RF Receiver 2: Si4707-B20 (NOAA WB 162.400-162.550MHz & SAME) ---
        Component(
            ref="U3",
            value="Si4707-B20-GM",
            footprint="Package_DFN_QFN:QFN-20-1EP_3x3mm_P0.5mm_EP1.65x1.65mm",
            lcsc="C519622",
            x=86.0,
            y=16.0,
            rot=0.0,
            layer="F.Cu",
            body_w=4.4,
            body_h=4.4,
            pads=make_dual_row_smd(
                [
                    "RF_WB_IN",
                    "RF_GND",
                    "RADIO_RST_N",
                    "I2C_SCL",
                    "I2C_SDA",
                    "+3V3",
                ],
                [
                    "XTAL_32K_A",
                    "XTAL_32K_B",
                    "AUDIO_R",
                    "AUDIO_L",
                    "GND",
                    "SI4707_SEN",
                ],
                pitch=0.65,
                row_span=3.6,
                pad_w=0.85,
                pad_h=0.35,
            ),
            description="NOAA 7-Ch Weather Band & SAME/1050Hz Receiver (I2C 0x63)",
        ),
        # --- Audio Amp: PAM8403DR 3W Class-D ---
        Component(
            ref="U4",
            value="PAM8403DR",
            footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
            lcsc="C113367",
            x=78.0,
            y=43.0,
            rot=0.0,
            layer="F.Cu",
            body_w=6.2,
            body_h=10.2,
            pads=make_dual_row_smd(
                [
                    "SPK_P",
                    "GND",
                    "SPK_N",
                    "VBAT",
                    "AMP_SHDN_N",
                    "VBAT",
                    "AUDIO_L_AC",
                    "GND",
                ],
                [
                    "AUDIO_R_AC",
                    "GND",
                    "GND",
                    "AMP_SHDN_N",
                    "VBAT",
                    "GND",
                    "HP_R",
                    "HP_L",
                ],
                pitch=1.27,
                row_span=5.4,
                pad_w=1.45,
                pad_h=0.6,
            ),
            description="3W Class-D Clear Voice Audio Amplifier",
        ),
        # --- Solar MPPT Charger: CN3791 (6V Solar Panel -> 1S Li-ion) ---
        Component(
            ref="U5",
            value="CN3791",
            footprint="Package_SO:SSOP-10_3.9x4.9mm_P1.0mm",
            lcsc="C174717",
            x=21.0,
            y=15.0,
            rot=0.0,
            layer="F.Cu",
            body_w=6.0,
            body_h=5.4,
            pads=make_dual_row_smd(
                ["VSOLAR_PROT", "MPPT_SET", "GND", "CHRG_STAT", "NTC_SENSE"],
                ["VBAT_CHG", "CS_SOLAR", "DRV_SOLAR", "VSOLAR_PROT", "GND"],
                pitch=1.0,
                row_span=5.4,
                pad_w=1.35,
                pad_h=0.55,
            ),
            description="6V Solar Panel MPPT 1S Li-ion Trickle/CC-CV Charger",
        ),
        # --- USB-C Charger + 5V Emergency Powerbank Boost: IP5306 ---
        Component(
            ref="U6",
            value="IP5306",
            footprint="Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm",
            lcsc="C181692",
            x=21.0,
            y=32.0,
            rot=0.0,
            layer="F.Cu",
            body_w=6.0,
            body_h=5.2,
            pads=make_dual_row_smd(
                ["VBUS_5V", "GND", "PB_KEY", "VOUT_5V"],
                ["VBAT", "SW_BOOST", "VOUT_5V", "GND"],
                pitch=1.27,
                row_span=5.4,
                pad_w=1.45,
                pad_h=0.65,
            ),
            description="USB-C Fast Charge + 5V/2A Emergency Powerbank Boost PMIC",
        ),
        # --- 18650 Battery Protection: DW01A + FS8205A ---
        Component(
            ref="U7",
            value="DW01A",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C14213",
            x=21.0,
            y=47.0,
            rot=0.0,
            layer="F.Cu",
            body_w=3.2,
            body_h=3.0,
            pads=make_dual_row_smd(
                ["PROT_OD", "PROT_CS", "PROT_OC"],
                ["VBAT_CELL_N", "VBAT", "GND"],
                pitch=0.95,
                row_span=2.7,
                pad_w=0.9,
                pad_h=0.5,
            ),
            description="1S Li-ion Overcharge/Overdischarge Protection IC",
        ),
        Component(
            ref="Q1",
            value="FS8205A",
            footprint="Package_SO:TSSOP-8_4.4x3mm_P0.65mm",
            lcsc="C16095",
            x=30.0,
            y=47.0,
            rot=0.0,
            layer="F.Cu",
            body_w=4.4,
            body_h=3.2,
            pads=make_dual_row_smd(
                ["VBAT_CELL_N", "VBAT_CELL_N", "PROT_OD", "GND"],
                ["PROT_OC", "GND", "PROT_CS", "VBAT_CELL_N"],
                pitch=0.65,
                row_span=3.8,
                pad_w=1.0,
                pad_h=0.38,
            ),
            description="Dual N-Ch MOSFET for 18650 Protection",
        ),
        # --- Ultra-Low-Iq 3.3V System LDO ---
        Component(
            ref="U8",
            value="ME6211C33M5G-N",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C82942",
            x=32.0,
            y=29.0,
            rot=0.0,
            layer="F.Cu",
            body_w=3.2,
            body_h=3.0,
            pads=make_dual_row_smd(
                ["VBAT", "GND", "VBAT"],
                ["+3V3", "+3V3"],
                pitch=0.95,
                row_span=2.7,
                pad_w=0.9,
                pad_h=0.5,
            ),
            description="3.3V 500mA Low-Iq LDO Regulator",
        ),
        # --- USB ESD Protection ---
        Component(
            ref="U9",
            value="USBLC6-2SC6",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C7519",
            x=13.0,
            y=26.0,
            rot=0.0,
            layer="F.Cu",
            body_w=3.2,
            body_h=3.0,
            pads=make_dual_row_smd(
                ["USB_D_N", "GND", "USB_D_P"],
                ["USB_D_P", "VBUS_5V", "USB_D_N"],
                pitch=0.95,
                row_span=2.7,
                pad_w=0.9,
                pad_h=0.5,
            ),
            description="USB-C Data & VBUS ESD Diode Array",
        ),
        # --- LED MOSFET Drivers (Spotlight 1W + Red SOS + White SOS) ---
        Component(
            ref="Q2",
            value="AO3400A",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C20917",
            x=96.0,
            y=27.0,
            rot=0.0,
            layer="F.Cu",
            body_w=3.0,
            body_h=2.8,
            pads=make_dual_row_smd(["LED_SPOT_PWM", "GND"], ["LED_SPOT_K"], pitch=1.9, row_span=2.4, pad_w=0.9, pad_h=0.6),
            description="1W Spotlight N-MOSFET Driver",
        ),
        Component(
            ref="Q3",
            value="AO3400A",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C20917",
            x=96.0,
            y=35.0,
            rot=0.0,
            layer="F.Cu",
            body_w=3.0,
            body_h=2.8,
            pads=make_dual_row_smd(["LED_SOS_RED", "GND"], ["LED_SOS_R_K"], pitch=1.9, row_span=2.4, pad_w=0.9, pad_h=0.6),
            description="Red SOS LED Driver",
        ),
        Component(
            ref="Q4",
            value="AO3400A",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C20917",
            x=96.0,
            y=43.0,
            rot=0.0,
            layer="F.Cu",
            body_w=3.0,
            body_h=2.8,
            pads=make_dual_row_smd(["LED_SOS_WHT", "GND"], ["LED_SOS_W_K"], pitch=1.9, row_span=2.4, pad_w=0.9, pad_h=0.6),
            description="White SOS LED Driver",
        ),
        # --- External Connectors (Edge-placed) ---
        Component(
            ref="J1",
            value="USB-C-16P",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948",
            x=5.0,
            y=23.0,
            rot=90.0,
            layer="F.Cu",
            body_w=9.0,
            body_h=7.5,
            pads=make_dual_row_smd(
                ["GND", "VBUS_5V", "CC1", "USB_D_P", "USB_D_N", "CC2"],
                ["GND", "VBUS_5V", "GND", "GND"],
                pitch=1.0,
                row_span=5.2,
                pad_w=1.2,
                pad_h=0.55,
            ),
            description="USB-C 5V Input & ESP32-C3 Flashing Port",
        ),
        Component(
            ref="J2",
            value="USB-A-5V-OUT",
            footprint="Connector_USB:USB_A_Horizontal_EmergencyOut",
            lcsc="C46416",
            x=6.0,
            y=41.0,
            rot=90.0,
            layer="F.Cu",
            body_w=12.0,
            body_h=7.0,
            pads=make_tht_row(["VOUT_5V", "GND", "GND", "GND"], pitch=2.0, drill=0.9, pad=1.6),
            jlc_smt=False,
            description="5V Reverse Emergency Powerbank Output",
        ),
        Component(
            ref="J3",
            value="PJ-320A-3.5mm-TRS",
            footprint="Connector_Audio:Jack_3.5mm_PJ320A_Horizontal",
            lcsc="C95562",
            x=5.5,
            y=53.0,
            rot=0.0,
            layer="F.Cu",
            body_w=9.0,
            body_h=6.0,
            pads=make_tht_row(["HP_ANT_GND", "HP_L", "HP_R"], pitch=2.5, drill=1.0, pad=1.7),
            jlc_smt=False,
            description="3.5mm Headphone & FM Wire Antenna Multiplex Jack",
        ),
        Component(
            ref="J4",
            value="JST-PH-2P-SOLAR",
            footprint="Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
            lcsc="C131337",
            x=16.0,
            y=6.5,
            rot=0.0,
            layer="F.Cu",
            body_w=6.0,
            body_h=4.5,
            pads=make_tht_row(["VSOLAR_IN", "GND"], pitch=2.0, drill=0.85, pad=1.5),
            jlc_smt=False,
            description="6V Solar Panel Input Header",
        ),
        Component(
            ref="J5",
            value="OLED-I2C-4P",
            footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
            lcsc="C2337",
            x=54.0,
            y=35.0,
            rot=0.0,
            layer="F.Cu",
            body_w=10.5,
            body_h=2.8,
            pads=make_tht_row(["GND", "+3V3", "I2C_SCL", "I2C_SDA"], pitch=2.54, drill=1.0, pad=1.7),
            jlc_smt=False,
            description="0.96in SSD1306 I2C OLED Header",
        ),
        Component(
            ref="J6",
            value="JST-PH-2P-SPK",
            footprint="Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
            lcsc="C131337",
            x=78.0,
            y=55.0,
            rot=0.0,
            layer="F.Cu",
            body_w=6.0,
            body_h=4.5,
            pads=make_tht_row(["SPK_P", "SPK_N"], pitch=2.0, drill=0.85, pad=1.5),
            jlc_smt=False,
            description="3W 4Ohm Waterproof Speaker Connector",
        ),
        # --- Antennas & Crystal ---
        Component(
            ref="ANT1",
            value="WHIP-ANT-PAD",
            footprint="Connector_Wire:SolderWirePad_1x01_SMD_3x3mm",
            lcsc="",
            x=86.0,
            y=6.0,
            rot=0.0,
            layer="F.Cu",
            body_w=3.5,
            body_h=3.5,
            pads=[PadDef("1", 0.0, 0.0, 3.0, 3.0, 1.8, "RF_ANT_NODE")],
            jlc_smt=False,
            description="Telescopic FM/NOAA Whip Antenna Lug",
        ),
        Component(
            ref="L_AM",
            value="AM-FERRITE-BAR",
            footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
            lcsc="",
            x=70.0,
            y=6.5,
            rot=0.0,
            layer="F.Cu",
            body_w=5.5,
            body_h=2.8,
            pads=make_tht_row(["RF_AM_IN", "RF_GND"], pitch=2.54, drill=1.0, pad=1.7),
            jlc_smt=False,
            description="AM Medium-Wave Ferrite Rod Coil Header",
        ),
        Component(
            ref="Y1",
            value="32.768kHz",
            footprint="Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm",
            lcsc="C32346",
            x=79.5,
            y=23.5,
            rot=0.0,
            layer="F.Cu",
            body_w=3.4,
            body_h=1.7,
            pads=make_smd_2pin(1.0, 1.4, 2.5, "XTAL_32K_A", "XTAL_32K_B"),
            description="32.768kHz Reference Crystal for Si4735/Si4707",
        ),
        # --- Battery Holder (Back Side B.Cu for 18650 clearance) ---
        Component(
            ref="BT1",
            value="18650-HOLDER",
            footprint="Battery:BatteryHolder_18650_THT_76x21mm",
            lcsc="C70377",
            x=56.0,
            y=48.0,
            rot=0.0,
            layer="B.Cu",
            body_w=76.0,
            body_h=21.0,
            pads=[
                PadDef("1", -36.0, 0.0, 3.2, 3.2, 1.5, "VBAT"),
                PadDef("2", 36.0, 0.0, 3.2, 3.2, 1.5, "VBAT_CELL_N"),
            ],
            jlc_smt=False,
            description="Single-Cell 18650 Battery Holder (Rear Mount)",
        ),
        # --- User Controls (Buttons + EC11 Rotary Encoder) ---
        Component(
            ref="ENC1",
            value="EC11-TUNING",
            footprint="Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical",
            lcsc="C470687",
            x=101.0,
            y=53.0,
            rot=0.0,
            layer="F.Cu",
            body_w=12.0,
            body_h=12.0,
            pads=[
                PadDef("A", -2.5, -5.0, 1.8, 1.8, 1.0, "ENC_A"),
                PadDef("C", 0.0, -5.0, 1.8, 1.8, 1.0, "GND"),
                PadDef("B", 2.5, -5.0, 1.8, 1.8, 1.0, "ENC_B"),
                PadDef("S1", -2.5, 5.0, 1.8, 1.8, 1.0, "PB_KEY"),
                PadDef("S2", 2.5, 5.0, 1.8, 1.8, 1.0, "GND"),
            ],
            jlc_smt=False,
            description="EC11 Frequency Tuning Encoder w/ Push Switch",
        ),
        Component(
            ref="SW1",
            value="BTN-SOS",
            footprint="Button_Switch_SMD:SW_SPST_TL3342",
            lcsc="C318884",
            x=44.0,
            y=54.0,
            rot=0.0,
            layer="F.Cu",
            body_w=5.4,
            body_h=5.4,
            pads=make_smd_2pin(1.2, 1.4, 4.6, "BTN_SOS_BOOT", "GND"),
            description="Dedicated SOS Panic / Boot Tactile Button",
        ),
        # --- Power & Lighting Diodes / LEDs ---
        Component(
            ref="D1",
            value="SS34",
            footprint="Diode_SMD:D_SMA",
            lcsc="C8678",
            x=28.0,
            y=8.0,
            rot=0.0,
            layer="F.Cu",
            body_w=4.5,
            body_h=2.7,
            pads=make_smd_2pin(1.5, 1.8, 4.0, "VSOLAR_IN", "VSOLAR_PROT"),
            description="Solar Panel Reverse-Blocking Schottky Diode",
        ),
        Component(
            ref="D2",
            value="LED-1W-SPOT-6000K",
            footprint="LED_SMD:LED_Cree-XP-G_3.45x3.45mm",
            lcsc="C114587",
            x=105.0,
            y=23.0,
            rot=0.0,
            layer="F.Cu",
            body_w=3.6,
            body_h=3.6,
            pads=make_smd_2pin(1.2, 2.8, 2.4, "VBAT", "LED_SPOT_K"),
            description="1W Cool-White Emergency Spotlight LED",
        ),
        Component(
            ref="D3",
            value="LED-SOS-RED",
            footprint="LED_SMD:LED_2835_Metric",
            lcsc="C125107",
            x=105.0,
            y=33.0,
            rot=0.0,
            layer="F.Cu",
            body_w=3.0,
            body_h=3.6,
            pads=make_smd_2pin(1.1, 2.4, 2.2, "LED_SOS_R_A", "LED_SOS_R_K"),
            description="High-Brightness Red Morse SOS Beacon LED",
        ),
        Component(
            ref="D4",
            value="LED-SOS-WHITE",
            footprint="LED_SMD:LED_2835_Metric",
            lcsc="C125108",
            x=105.0,
            y=41.0,
            rot=0.0,
            layer="F.Cu",
            body_w=3.0,
            body_h=3.6,
            pads=make_smd_2pin(1.1, 2.4, 2.2, "LED_SOS_W_A", "LED_SOS_W_K"),
            description="High-Brightness White Morse SOS Beacon LED",
        ),
        # --- Inductors (Boost + MPPT + FM Headphone Choke) ---
        Component(
            ref="L1",
            value="4.7uH-3A",
            footprint="Inductor_SMD:L_6.3x6.3_H3",
            lcsc="C167220",
            x=12.0,
            y=15.0,
            rot=0.0,
            layer="F.Cu",
            body_w=6.5,
            body_h=6.5,
            pads=make_smd_2pin(2.0, 5.2, 5.0, "DRV_SOLAR", "CS_SOLAR"),
            description="CN3791 Solar Buck MPPT Power Inductor",
        ),
        Component(
            ref="L2",
            value="2.2uH-4A",
            footprint="Inductor_SMD:L_6.3x6.3_H3",
            lcsc="C167218",
            x=13.0,
            y=35.0,
            rot=0.0,
            layer="F.Cu",
            body_w=6.5,
            body_h=6.5,
            pads=make_smd_2pin(2.0, 5.2, 5.0, "SW_BOOST", "VBAT"),
            description="IP5306 5V Emergency Boost Power Inductor",
        ),
        Component(
            ref="L3",
            value="100nH-RF",
            footprint="Inductor_SMD:L_0603_1608Metric",
            lcsc="C14330",
            x=15.0,
            y=53.0,
            rot=0.0,
            layer="F.Cu",
            body_w=1.8,
            body_h=1.0,
            pads=make_smd_2pin(0.8, 0.9, 1.5, "HP_ANT_GND", "GND"),
            description="FM Headphone Shield RF Isolation Choke",
        ),
        # --- Key Resistors & Capacitors (0603/0805 Basic LCSC Parts) ---
        Component("R1", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186", 13.0, 21.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "CC1", "GND"), True, "USB-C CC1 Rd"),
        Component("R2", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186", 13.0, 23.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "CC2", "GND"), True, "USB-C CC2 Rd"),
        Component("R3", "0.24R-1W", "Resistor_SMD:R_1206_3216Metric", "C25077", 29.0, 15.0, 0.0, "F.Cu", 3.4, 1.8, make_smd_2pin(1.2, 1.6, 2.8, "CS_SOLAR", "VBAT_CHG"), True, "CN3791 500mA Charge Sense"),
        Component("R4", "330k", "Resistor_SMD:R_0603_1608Metric", "C23137", 29.0, 19.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "VSOLAR_PROT", "MPPT_SET"), True, "MPPT 5.4V Upper Divider"),
        Component("R5", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 29.0, 21.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "MPPT_SET", "GND"), True, "MPPT 5.4V Lower Divider"),
        Component("R6", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 38.0, 31.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "VBAT", "VBAT_SENSE"), True, "VBAT ADC Upper Divider"),
        Component("R7", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 38.0, 33.5, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "VBAT_SENSE", "GND"), True, "VBAT ADC Lower Divider"),
        Component("R8", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162", 59.0, 18.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "+3V3", "I2C_SDA"), True, "I2C SDA Pull-up"),
        Component("R9", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162", 59.0, 20.5, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "+3V3", "I2C_SCL"), True, "I2C SCL Pull-up"),
        Component("R10", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 32.5, 12.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "+3V3", "MCU_EN"), True, "ESP32-C3 EN Pull-up"),
        Component("R11", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 65.0, 23.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "SI4735_SEN", "GND"), True, "Si4735 I2C Addr 0x11 Strap"),
        Component("R12", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 89.0, 23.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "+3V3", "SI4707_SEN"), True, "Si4707 I2C Addr 0x63 Strap"),
        Component("R13", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 33.0, 21.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "+3V3", "NTC_SENSE"), True, "NTC Pull-up Resistor"),
        Component("TH1", "10k-NTC-3950", "Resistor_SMD:R_0603_1608Metric", "C13564", 33.0, 23.5, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "NTC_SENSE", "GND"), True, "18650 Battery Thermal NTC"),
        Component("R14", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 66.0, 35.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "+3V3", "AUDIO_ALERT_ADC"), True, "1050Hz ADC Bias Upper"),
        Component("R15", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 66.0, 37.5, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "AUDIO_ALERT_ADC", "GND"), True, "1050Hz ADC Bias Lower"),
        Component("R16", "22R-0805", "Resistor_SMD:R_0805_2012Metric", "C17560", 101.0, 33.0, 0.0, "F.Cu", 2.2, 1.4, make_smd_2pin(1.0, 1.2, 1.9, "VBAT", "LED_SOS_R_A"), True, "Red SOS LED Current Limit"),
        Component("R17", "15R-0805", "Resistor_SMD:R_0805_2012Metric", "C17471", 101.0, 41.0, 0.0, "F.Cu", 2.2, 1.4, make_smd_2pin(1.0, 1.2, 1.9, "VBAT", "LED_SOS_W_A"), True, "White SOS LED Current Limit"),
        Component("R18", "0R-JUMPER", "Resistor_SMD:R_0805_2012Metric", "C17477", 29.0, 25.0, 0.0, "F.Cu", 2.2, 1.4, make_smd_2pin(1.0, 1.2, 1.9, "VBAT_CHG", "VBAT"), True, "Solar Charge Rail Link"),
        Component("R19", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 25.0, 21.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "+3V3", "CHRG_STAT"), True, "CN3791 Charge Status Pull-up"),
        # --- Decoupling, AC Coupling & RF Matching Capacitors ---
        Component("C1", "10uF-16V", "Capacitor_SMD:C_0805_2012Metric", "C15850", 21.0, 9.0, 0.0, "F.Cu", 2.2, 1.4, make_smd_2pin(1.0, 1.2, 1.9, "VSOLAR_PROT", "GND"), True, "Solar MPPT Input Cap"),
        Component("C2", "22uF-10V", "Capacitor_SMD:C_0805_2012Metric", "C45783", 21.0, 24.0, 0.0, "F.Cu", 2.2, 1.4, make_smd_2pin(1.0, 1.2, 1.9, "VBUS_5V", "GND"), True, "USB-C VBUS Bulk Cap"),
        Component("C3", "22uF-10V", "Capacitor_SMD:C_0805_2012Metric", "C45783", 21.0, 40.0, 0.0, "F.Cu", 2.2, 1.4, make_smd_2pin(1.0, 1.2, 1.9, "VOUT_5V", "GND"), True, "5V Powerbank Output Cap"),
        Component("C4", "10uF-10V", "Capacitor_SMD:C_0805_2012Metric", "C15850", 36.0, 26.5, 0.0, "F.Cu", 2.2, 1.4, make_smd_2pin(1.0, 1.2, 1.9, "+3V3", "GND"), True, "3.3V Rail Bulk Cap"),
        Component("C5", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 44.0, 28.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "+3V3", "GND"), True, "ESP32-C3 Decoupling"),
        Component("C6", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 72.0, 24.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "+3V3", "GND"), True, "Si4735 Decoupling"),
        Component("C7", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 86.0, 24.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "+3V3", "GND"), True, "Si4707 Decoupling"),
        Component("C8", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 78.0, 10.5, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "RF_ANT_NODE", "RF_FM_IN"), True, "FM Whip Coupling Cap"),
        Component("C9", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 86.0, 10.5, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "RF_ANT_NODE", "RF_WB_IN"), True, "NOAA WB Whip Coupling Cap"),
        Component("C10", "47pF-NP0", "Capacitor_SMD:C_0603_1608Metric", "C1671", 22.0, 53.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "HP_ANT_GND", "RF_FM_IN"), True, "3.5mm Headphone FM Antenna Tap"),
        Component("C11", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 72.0, 32.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "AUDIO_L", "AUDIO_L_AC"), True, "Left Audio AC Coupling"),
        Component("C12", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 76.0, 32.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "AUDIO_R", "AUDIO_R_AC"), True, "Right Audio AC Coupling"),
        Component("C13", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 68.0, 32.0, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "AUDIO_L", "AUDIO_ALERT_ADC"), True, "1050Hz Goertzel Audio Tap Cap"),
        Component("C14", "10uF-10V", "Capacitor_SMD:C_0805_2012Metric", "C15850", 86.0, 43.0, 0.0, "F.Cu", 2.2, 1.4, make_smd_2pin(1.0, 1.2, 1.9, "VBAT", "GND"), True, "PAM8403 Audio Bulk Cap"),
        Component("R20", "0R-RFGND", "Resistor_SMD:R_0603_1608Metric", "C21189", 72.0, 10.5, 0.0, "F.Cu", 1.8, 1.0, make_smd_2pin(0.8, 0.9, 1.5, "RF_GND", "GND"), True, "RF Island Star-Ground Bridge"),
    ]
    return comps


def collect_nets(comps: list[Component]) -> dict[str, int]:
    net_names: set[str] = set()
    for c in comps:
        for p in c.pads:
            if p.net:
                net_names.add(p.net)
    ordered = sorted(net_names)
    return {name: idx + 1 for idx, name in enumerate(ordered)}


def transform_pad(c: Component, p: PadDef) -> tuple[float, float]:
    rad = math.radians(c.rot)
    rx = p.x * math.cos(rad) - p.y * math.sin(rad)
    ry = p.x * math.sin(rad) + p.y * math.cos(rad)
    return round(c.x + rx, 4), round(c.y + ry, 4)


def build_routes(comps: list[Component], net_ids: dict[str, int]) -> tuple[list[dict], list[dict]]:
    """Build clean Manhattan PCB trace segments & vias connecting every net."""
    net_points: dict[str, list[tuple[float, float, str]]] = {}
    for c in comps:
        for p in c.pads:
            if not p.net:
                continue
            gx, gy = transform_pad(c, p)
            net_points.setdefault(p.net, []).append((gx, gy, c.layer))

    power_nets = {"GND", "VBAT", "+3V3", "VBUS_5V", "VOUT_5V", "VSOLAR_IN", "VSOLAR_PROT", "VBAT_CHG", "SW_BOOST", "DRV_SOLAR", "CS_SOLAR", "SPK_P", "SPK_N"}
    segments: list[dict] = []
    vias: list[dict] = []

    for net, pts in sorted(net_points.items()):
        if len(pts) < 2 or net == "GND":
            # GND uses solid B.Cu copper pour + stitching vias near GND pads
            if net == "GND":
                seen_vias: set[tuple[int, int]] = set()
                for x, y, _ in pts:
                    key = (round(x), round(y))
                    if key not in seen_vias:
                        seen_vias.add(key)
                        vx = min(max(x + 0.8, 3.0), BOARD_W - 3.0)
                        vy = min(max(y + 0.8, 3.0), BOARD_H - 3.0)
                        vias.append({"x": round(vx, 3), "y": round(vy, 3), "size": 0.6, "drill": 0.3, "net": net_ids[net], "net_name": net})
            continue

        # Minimum spanning tree (Prim's) for short tidy Manhattan routing
        width = 0.50 if net in power_nets else 0.25
        remaining = list(pts)
        connected = [remaining.pop(0)]
        while remaining:
            best_i = 0
            best_c = connected[0]
            best_d = 1e9
            for i, cand in enumerate(remaining):
                for cur in connected:
                    d = abs(cand[0] - cur[0]) + abs(cand[1] - cur[1])
                    if d < best_d:
                        best_d = d
                        best_i = i
                        best_c = cur
            nxt = remaining.pop(best_i)
            x1, y1, l1 = best_c
            x2, y2, l2 = nxt
            mid_x, mid_y = x2, y1
            if abs(x2 - x1) > 0.01:
                segments.append({"x1": x1, "y1": y1, "x2": mid_x, "y2": mid_y, "w": width, "layer": "F.Cu", "net": net_ids[net], "net_name": net})
            if abs(y2 - y1) > 0.01:
                segments.append({"x1": mid_x, "y1": mid_y, "x2": x2, "y2": y2, "w": width, "layer": "B.Cu" if l2 == "B.Cu" else "F.Cu", "net": net_ids[net], "net_name": net})
            if l1 != l2:
                vias.append({"x": round(mid_x, 3), "y": round(mid_y, 3), "size": 0.65, "drill": 0.35, "net": net_ids[net], "net_name": net})
            connected.append(nxt)

    return segments, vias


def write_kicad_pro(path: Path) -> None:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.15,
                    "copper_line_width": 0.25,
                    "silk_line_width": 0.15,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.5,
                    "min_hole_clearance": 0.25,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.45,
                },
            }
        },
        "meta": {"filename": "solaralert-radio.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "clearance": 0.15,
                    "name": "Default",
                    "track_width": 0.25,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "clearance": 0.2,
                    "name": "Power",
                    "track_width": 0.5,
                    "via_diameter": 0.7,
                    "via_drill": 0.35,
                },
            ]
        },
        "pcbnew": {"last_paths": {"netlist": ""}},
        "schematic": {
            "annotate_start_num": 1,
            "legacy_lib_dir": "",
            "meta": {"version": 1},
        },
    }
    path.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(path: Path, comps: list[Component]) -> None:
    lines: list[str] = [
        "(kicad_sch",
        "  (version 20231120)",
        '  (generator "solaralert_kicad_gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{stable_uuid("sch-root")}")',
        '  (paper "A3")',
        "  (title_block",
        '    (title "SolarAlert Radio - FM/AM/NOAA Emergency Weather Radio & SOS Beacon")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open-Source Hardware (MIT)")',
        '    (comment 1 "112x64mm 2-Layer Rugged Mainboard | ESP32-C3 + Si4735 + Si4707 + CN3791 + IP5306")',
        "  )",
        "  (lib_symbols",
    ]

    # Emit one reusable lib_symbol per unique component footprint/pin-count signature
    emitted_libs: set[str] = set()
    for c in comps:
        lib_id = f"SolarAlert:{c.ref}_SYM"
        if lib_id in emitted_libs:
            continue
        emitted_libs.add(lib_id)
        pin_count = len(c.pads)
        half_h = max(3.81, ((pin_count + 1) // 2) * 2.54 / 2.0 + 1.27)
        lines.append(f'    (symbol "{lib_id}" (in_bom yes) (on_board yes)')
        lines.append('      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{c.value}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{c.ref}_SYM_0_1"')
        lines.append(f"        (rectangle (start -5.08 {half_h:.2f}) (end 5.08 {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))")
        lines.append("      )")
        lines.append(f'      (symbol "{c.ref}_SYM_1_1"')
        for idx, p in enumerate(c.pads):
            side = -1 if idx < (pin_count + 1) // 2 else 1
            row = idx if side == -1 else idx - (pin_count + 1) // 2
            py = round(half_h - 2.54 - row * 2.54, 2)
            px = -7.62 if side == -1 else 7.62
            angle = 0 if side == -1 else 180
            lines.append(
                f'        (pin passive line (at {px:.2f} {py:.2f} {angle}) (length 2.54) '
                f'(name "{p.net or p.num}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append("      )")
        lines.append("    )")
    lines.append("  )")

    # Place schematic instances in an organized grid with global net labels wired to each pin
    cols = 6
    x_step, y_step = 62.0, 44.0
    for idx, c in enumerate(comps):
        col = idx % cols
        row = idx // cols
        sx = 35.0 + col * x_step
        sy = 35.0 + row * y_step
        lib_id = f"SolarAlert:{c.ref}_SYM"
        pin_count = len(c.pads)
        half_h = max(3.81, ((pin_count + 1) // 2) * 2.54 / 2.0 + 1.27)

        lines.append(f'  (symbol (lib_id "{lib_id}") (at {sx:.2f} {sy:.2f} 0) (unit 1) (in_bom yes) (on_board yes)')
        lines.append(f'    (uuid "{stable_uuid("sch-sym-" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy - half_h - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {sx:.2f} {sy + half_h + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{stable_uuid(f"pin-{c.ref}-{p.num}")}"))')
        lines.append("  )")

        for pidx, p in enumerate(c.pads):
            if not p.net:
                continue
            side = -1 if pidx < (pin_count + 1) // 2 else 1
            prow = pidx if side == -1 else pidx - (pin_count + 1) // 2
            py = round(sy - (half_h - 2.54 - prow * 2.54), 2)
            px = round(sx + (-7.62 if side == -1 else 7.62), 2)
            lx = round(px + (-5.08 if side == -1 else 5.08), 2)
            rot = 180 if side == -1 else 0
            lines.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {lx:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{stable_uuid(f"wire-{c.ref}-{p.num}")}"))')
            lines.append(f'  (global_label "{p.net}" (shape bidirectional) (at {lx:.2f} {py:.2f} {rot}) (effects (font (size 1.0 1.0))) (uuid "{stable_uuid(f"lbl-{c.ref}-{p.num}")}"))')

    lines.append(")")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(path: Path, comps: list[Component], net_ids: dict[str, int], segments: list[dict], vias: list[dict]) -> None:
    lines: list[str] = [
        "(kicad_pcb",
        "  (version 20240108)",
        '  (generator "solaralert_kicad_gen")',
        '  (generator_version "8.0")',
        "  (general (thickness 1.6) (legacy_teardrops no))",
        '  (paper "A4")',
        "  (title_block",
        '    (title "SolarAlert Radio Mainboard 112x64mm")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild MIT Open Hardware")',
        "  )",
        "  (layers",
        '    (0 "F.Cu" signal)',
        '    (31 "B.Cu" signal)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)',
        '    (46 "B.CrtYd" user "B.Courtyard")',
        '    (47 "F.CrtYd" user "F.Courtyard")',
        "  )",
        "  (setup (pad_to_mask_clearance 0.05) (allow_soldermask_bridges_in_footprints no))",
        '  (net 0 "")',
    ]
    for net, nid in sorted(net_ids.items(), key=lambda kv: kv[1]):
        lines.append(f'  (net {nid} "{net}")')

    # Ruggedized 112x64mm rounded-corner board outline on Edge.Cuts
    r = CORNER_R
    w, h = BOARD_W, BOARD_H
    outline_lines = [
        (r, 0.0, w - r, 0.0),
        (w, r, w, h - r),
        (w - r, h, r, h),
        (0.0, h - r, 0.0, r),
    ]
    for idx, (x1, y1, x2, y2) in enumerate(outline_lines):
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{stable_uuid(f"edge-l-{idx}")}"))'
        )
    # 4 corner arcs (start, mid, end)
    diag = r * (1.0 - math.sqrt(2.0) / 2.0)
    corner_arcs = [
        ((w - r, 0.0), (w - diag, diag), (w, r)),
        ((w, h - r), (w - diag, h - diag), (w - r, h)),
        ((r, h), (diag, h - diag), (0.0, h - r)),
        ((0.0, r), (diag, diag), (r, 0.0)),
    ]
    for idx, (s, m, e) in enumerate(corner_arcs):
        lines.append(
            f'  (gr_arc (start {s[0]:.3f} {s[1]:.3f}) (mid {m[0]:.3f} {m[1]:.3f}) (end {e[0]:.3f} {e[1]:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{stable_uuid(f"edge-a-{idx}")}"))'
        )

    # 4x M3 rugged mounting holes (NPTH 3.2mm)
    mounting_holes = [(5.5, 5.5), (BOARD_W - 5.5, 5.5), (5.5, BOARD_H - 5.5), (BOARD_W - 5.5, BOARD_H - 5.5)]
    for idx, (hx, hy) in enumerate(mounting_holes, start=1):
        lines.append(f'  (footprint "MountingHole:MountingHole_3.2mm_M3" (layer "F.Cu") (at {hx:.2f} {hy:.2f}) (uuid "{stable_uuid(f"mh-{idx}")}")')
        lines.append(f'    (property "Reference" "H{idx}" (at 0 -3.2 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append('    (property "Value" "M3_HOLE" (at 0 3.2 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.15)) hide))')
        lines.append('    (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask"))')
        lines.append("  )")

    # Silkscreen title on top
    lines.append(
        f'  (gr_text "SOLARALERT RADIO REV1.0 | ESP32-C3 + Si4735 + Si4707 | MIT OPEN HARDWARE" '
        f'(at 56.0 60.5 0) (layer "F.SilkS") (uuid "{stable_uuid("silk-title")}") '
        f'(effects (font (size 1.0 1.0) (thickness 0.15))))'
    )

    # Footprints
    for c in comps:
        silk_layer = "F.SilkS" if c.layer == "F.Cu" else "B.SilkS"
        mask_layer = "F.Mask" if c.layer == "F.Cu" else "B.Mask"
        crtyd_layer = "F.CrtYd" if c.layer == "F.Cu" else "B.CrtYd"
        bw, bh = c.body_w / 2.0, c.body_h / 2.0
        lines.append(
            f'  (footprint "{c.footprint}" (layer "{c.layer}") (at {c.x:.3f} {c.y:.3f} {c.rot:.1f}) '
            f'(uuid "{stable_uuid("fp-" + c.ref)}")'
        )
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-bh - 1.1:.2f} 0) (layer "{silk_layer}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {bh + 1.1:.2f} 0) (layer "{silk_layer}") (effects (font (size 0.8 0.8) (thickness 0.15)) hide))')
        lines.append(f'    (fp_rect (start {-bw:.2f} {-bh:.2f}) (end {bw:.2f} {bh:.2f}) (stroke (width 0.12) (type solid)) (fill none) (layer "{silk_layer}"))')
        lines.append(f'    (fp_rect (start {-bw - 0.25:.2f} {-bh - 0.25:.2f}) (end {bw + 0.25:.2f} {bh + 0.25:.2f}) (stroke (width 0.05) (type solid)) (fill none) (layer "{crtyd_layer}"))')
        for p in c.pads:
            nid = net_ids.get(p.net, 0)
            net_clause = f'(net {nid} "{p.net}")' if nid else '(net 0 "")'
            if p.drill > 0:
                lines.append(
                    f'    (pad "{p.num}" thru_hole circle (at {p.x:.3f} {p.y:.3f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") {net_clause})'
                )
            else:
                lines.append(
                    f'    (pad "{p.num}" smd roundrect (at {p.x:.3f} {p.y:.3f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (layers "{c.layer}" "{mask_layer}") (roundrect_rratio 0.15) {net_clause})'
                )
        lines.append("  )")

    # Copper traces
    for idx, s in enumerate(segments):
        lines.append(
            f'  (segment (start {s["x1"]:.3f} {s["y1"]:.3f}) (end {s["x2"]:.3f} {s["y2"]:.3f}) '
            f'(width {s["w"]:.3f}) (layer "{s["layer"]}") (net {s["net"]}) (uuid "{stable_uuid(f"seg-{idx}")}"))'
        )

    # Vias
    for idx, v in enumerate(vias):
        lines.append(
            f'  (via (at {v["x"]:.3f} {v["y"]:.3f}) (size {v["size"]:.3f}) (drill {v["drill"]:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {v["net"]}) (uuid "{stable_uuid(f"via-{idx}")}"))'
        )

    # Solid GND Copper Zone on B.Cu
    gnd_id = net_ids["GND"]
    lines.append(
        f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{stable_uuid("zone-gnd-b")}") '
        f'(connect_pads (clearance 0.2)) (min_thickness 0.2) '
        f'(polygon (pts (xy 0.6 0.6) (xy {BOARD_W - 0.6:.2f} 0.6) (xy {BOARD_W - 0.6:.2f} {BOARD_H - 0.6:.2f}) (xy 0.6 {BOARD_H - 0.6:.2f}))))'
    )

    lines.append(")")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(val: float) -> int:
    return round(val * 1_000_000)


def write_gerbers_and_drill(comps: list[Component], segments: list[dict], vias: list[dict]) -> None:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)

    def header(title: str) -> list[str]:
        return [
            f"G04 SolarAlert Radio RS-274X Gerber - {title}*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # Collect pads by layer
    for layer_name, fname in [("F.Cu", "solaralert-radio-F_Cu.gtl"), ("B.Cu", "solaralert-radio-B_Cu.gbl")]:
        out = header(layer_name)
        apertures: dict[tuple[str, float, float], int] = {}
        next_d = 10

        def get_ap(
            shape: str,
            w: float,
            h: float,
            ap_map: dict[tuple[str, float, float], int] = apertures,
            out_buf: list[str] = out,
        ) -> int:
            nonlocal next_d
            key = (shape, round(w, 3), round(h, 3))
            if key not in ap_map:
                ap_map[key] = next_d
                if shape == "C":
                    out_buf.append(f"%ADD{next_d}C,{key[1]:.4f}*%")
                else:
                    out_buf.append(f"%ADD{next_d}R,{key[1]:.4f}X{key[2]:.4f}*%")
                next_d += 1
            return ap_map[key]

        body: list[str] = []
        # Pads
        for c in comps:
            for p in c.pads:
                if p.drill > 0 or c.layer == layer_name:
                    gx, gy = transform_pad(c, p)
                    # Gerber Y is bottom-up; convert from KiCad top-down
                    gy_g = BOARD_H - gy
                    if p.drill > 0:
                        dcode = get_ap("C", p.w, p.w)
                    else:
                        pw, ph = (p.h, p.w) if int(c.rot) % 180 == 90 else (p.w, p.h)
                        dcode = get_ap("R", pw, ph)
                    body.append(f"D{dcode}*")
                    body.append(f"X{mm_to_gerber(gx)}Y{mm_to_gerber(gy_g)}D03*")
        # Vias
        for v in vias:
            dcode = get_ap("C", v["size"], v["size"])
            body.append(f"D{dcode}*")
            body.append(f"X{mm_to_gerber(v['x'])}Y{mm_to_gerber(BOARD_H - v['y'])}D03*")
        # Traces
        for s in segments:
            if s["layer"] != layer_name:
                continue
            dcode = get_ap("C", s["w"], s["w"])
            body.append(f"D{dcode}*")
            body.append(f"X{mm_to_gerber(s['x1'])}Y{mm_to_gerber(BOARD_H - s['y1'])}D02*")
            body.append(f"X{mm_to_gerber(s['x2'])}Y{mm_to_gerber(BOARD_H - s['y2'])}D01*")

        out.extend(body)
        out.append("M02*")
        (GERBER_DIR / fname).write_text("\n".join(out) + "\n", encoding="utf-8")

    # Solder masks (expanded +0.1mm over copper pads)
    for layer_name, fname in [("F.Cu", "solaralert-radio-F_Mask.gts"), ("B.Cu", "solaralert-radio-B_Mask.gbs")]:
        out = header(f"{layer_name} Mask")
        apertures = {}
        next_d = 10
        body = []
        for c in comps:
            for p in c.pads:
                if p.drill > 0 or c.layer == layer_name:
                    gx, gy = transform_pad(c, p)
                    gy_g = BOARD_H - gy
                    shape = "C" if p.drill > 0 else "R"
                    pw, ph = (p.h, p.w) if int(c.rot) % 180 == 90 else (p.w, p.h)
                    key = (shape, round(pw + 0.1, 3), round(ph + 0.1, 3))
                    if key not in apertures:
                        apertures[key] = next_d
                        if shape == "C":
                            out.append(f"%ADD{next_d}C,{key[1]:.4f}*%")
                        else:
                            out.append(f"%ADD{next_d}R,{key[1]:.4f}X{key[2]:.4f}*%")
                        next_d += 1
                    body.append(f"D{apertures[key]}*")
                    body.append(f"X{mm_to_gerber(gx)}Y{mm_to_gerber(gy_g)}D03*")
        out.extend(body)
        out.append("M02*")
        (GERBER_DIR / fname).write_text("\n".join(out) + "\n", encoding="utf-8")

    # Silkscreens (component courtyard outlines)
    for layer_name, fname in [("F.Cu", "solaralert-radio-F_SilkS.gto"), ("B.Cu", "solaralert-radio-B_SilkS.gbo")]:
        out = header(f"{layer_name} Silkscreen")
        out.append("%ADD10C,0.1500*%")
        out.append("D10*")
        for c in comps:
            if c.layer != layer_name:
                continue
            bw, bh = c.body_w / 2.0, c.body_h / 2.0
            x0, x1 = c.x - bw, c.x + bw
            y0, y1 = BOARD_H - (c.y + bh), BOARD_H - (c.y - bh)
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
            out.append(f"X{mm_to_gerber(pts[0][0])}Y{mm_to_gerber(pts[0][1])}D02*")
            for px, py in pts[1:]:
                out.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D01*")
        out.append("M02*")
        (GERBER_DIR / fname).write_text("\n".join(out) + "\n", encoding="utf-8")

    # Edge.Cuts (exact 112x64mm chamfered/rounded polygon approximation)
    out = header("Edge.Cuts")
    out.append("%ADD10C,0.1500*%")
    out.append("D10*")
    r = CORNER_R
    poly: list[tuple[float, float]] = []
    # Trace rounded corners with 8 segments each
    corners = [
        (BOARD_W - r, r, -90, 0),
        (BOARD_W - r, BOARD_H - r, 0, 90),
        (r, BOARD_H - r, 90, 180),
        (r, r, 180, 270),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(9):
            ang = math.radians(a0 + (a1 - a0) * i / 8.0)
            poly.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    poly.append(poly[0])
    out.append(f"X{mm_to_gerber(poly[0][0])}Y{mm_to_gerber(poly[0][1])}D02*")
    for px, py in poly[1:]:
        out.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D01*")
    out.append("M02*")
    (GERBER_DIR / "solaralert-radio-Edge_Cuts.gm1").write_text("\n".join(out) + "\n", encoding="utf-8")

    # Excellon Drill File (.drl)
    drills: dict[float, list[tuple[float, float]]] = {}
    for c in comps:
        for p in c.pads:
            if p.drill > 0:
                gx, gy = transform_pad(c, p)
                drills.setdefault(round(p.drill, 3), []).append((gx, BOARD_H - gy))
    for v in vias:
        drills.setdefault(round(v["drill"], 3), []).append((v["x"], BOARD_H - v["y"]))
    for hx, hy in [(5.5, 5.5), (BOARD_W - 5.5, 5.5), (5.5, BOARD_H - 5.5), (BOARD_W - 5.5, BOARD_H - 5.5)]:
        drills.setdefault(3.2, []).append((hx, BOARD_H - hy))

    drl = ["M48", "; SolarAlert Radio Excellon Drill File (Metric)", "METRIC,TZ"]
    tool_map: dict[float, int] = {}
    for idx, d in enumerate(sorted(drills.keys()), start=1):
        tool_map[d] = idx
        drl.append(f"T{idx}C{d:.3f}")
    drl.append("%")
    drl.append("G90")
    drl.append("G05")
    for d, coords in sorted(drills.items()):
        drl.append(f"T{tool_map[d]}")
        for x, y in coords:
            drl.append(f"X{x:.3f}Y{y:.3f}")
    drl.append("T0")
    drl.append("M30")
    (GERBER_DIR / "solaralert-radio.drl").write_text("\n".join(drl) + "\n", encoding="utf-8")

    # Zip all Gerbers + Drill for direct JLCPCB upload
    zip_path = FAB_DIR / "solaralert-radio-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(GERBER_DIR.iterdir()):
            zf.write(f, arcname=f.name)


def write_jlc_bom_cpl(comps: list[Component]) -> None:
    FAB_DIR.mkdir(parents=True, exist_ok=True)
    # Group BOM rows by (value, footprint, lcsc)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if not c.jlc_smt:
            continue
        key = (c.value, c.footprint, c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    with (FAB_DIR / "bom_jlc.csv").open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        writer.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp_name, lcsc), refs in sorted(grouped.items(), key=lambda x: x[1][0]):
            writer.writerow([val, ",".join(refs), fp_name, lcsc])

    with (FAB_DIR / "cpl_jlc.csv").open("w", newline="", encoding="utf-8") as fp:
        writer = csv.writer(fp)
        writer.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.jlc_smt:
                continue
            layer = "Top" if c.layer == "F.Cu" else "Bottom"
            writer.writerow([c.ref, f"{c.x:.3f}mm", f"{BOARD_H - c.y:.3f}mm", layer, f"{int(c.rot)}"])


def write_lib_tables() -> None:
    (KICAD_DIR / "sym-lib-table").write_text("(sym_lib_table\n  (version 7)\n)\n", encoding="utf-8")
    (KICAD_DIR / "fp-lib-table").write_text("(fp_lib_table\n  (version 7)\n)\n", encoding="utf-8")


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    comps = build_components()
    net_ids = collect_nets(comps)
    segments, vias = build_routes(comps, net_ids)

    write_kicad_pro(KICAD_DIR / "solaralert-radio.kicad_pro")
    write_kicad_sch(KICAD_DIR / "solaralert-radio.kicad_sch", comps)
    write_kicad_pcb(KICAD_DIR / "solaralert-radio.kicad_pcb", comps, net_ids, segments, vias)
    write_lib_tables()
    write_gerbers_and_drill(comps, segments, vias)
    write_jlc_bom_cpl(comps)

    print(
        json.dumps(
            {
                "ok": True,
                "board_mm": [BOARD_W, BOARD_H],
                "components": len(comps),
                "smt_components": sum(1 for c in comps if c.jlc_smt),
                "nets": len(net_ids),
                "segments": len(segments),
                "vias": len(vias),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
