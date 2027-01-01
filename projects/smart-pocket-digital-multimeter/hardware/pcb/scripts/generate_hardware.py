#!/usr/bin/env python3
"""
PocketMeter DMM — Reproducible KiCad 8 Hardware & Manufacturing Package Generator
Generates:
  - hardware/kicad/pocketmeter-dmm.kicad_pro
  - hardware/kicad/pocketmeter-dmm.kicad_sch
  - hardware/kicad/pocketmeter-dmm.kicad_pcb
  - hardware/kicad/fp-lib-table, sym-lib-table
  - hardware/fabrication/gerbers/* (.gtl, .gbl, .gts, .gbs, .gto, .gbo, .gko, .drl)
  - hardware/fabrication/pocketmeter-dmm-gerbers.zip
  - hardware/fabrication/jlc_bom.csv
  - hardware/fabrication/jlc_cpl.csv

Board geometry: 52.0 mm (W) x 108.0 mm (H), 2-layer FR4, portrait pocket DMM layout.
Safety rating: SELV 0-36V DC / 25Vrms AC max, 2A PTC fused current max. NO MAINS AC.
License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

BOARD_W = 52.0
BOARD_H = 108.0
CORNER_R = 3.0

ROOT = Path(__file__).resolve().parents[2]
KICAD_DIR = ROOT / "hardware" / "kicad"
FAB_DIR = ROOT / "hardware" / "fabrication"
GERBER_DIR = FAB_DIR / "gerbers"

UUID_NS = uuid.UUID("72a4c1d0-2026-4dmm-9000-000000000072"[:36].replace("dmm", "d00"))


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(UUID_NS, key))


@dataclass
class PadSpec:
    num: str
    dx: float
    dy: float
    w: float
    h: float
    net: str
    pad_type: str = "smd"  # "smd" or "thru_hole"
    drill: float = 0.0
    shape: str = "rect"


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
    courtyard_w: float = 2.4
    courtyard_h: float = 1.6
    smt: bool = True
    description: str = ""
    pins: dict[str, str] = field(default_factory=dict)  # pin_num -> net_name
    pads: list[PadSpec] = field(default_factory=list)


def make_two_pin_pads(pkg: str, p1_net: str, p2_net: str) -> list[PadSpec]:
    dims = {
        "0603": (0.8, 0.9, 0.95),
        "0805": (1.0, 1.0, 1.3),
        "1206": (1.5, 1.1, 1.6),
        "1812": (2.1, 1.4, 3.2),
        "2512": (2.9, 1.5, 3.2),
        "SMB": (2.15, 1.9, 2.2),
    }
    pitch_half, pw, ph = dims.get(pkg, (0.8, 0.9, 0.95))
    return [
        PadSpec("1", -pitch_half, 0.0, pw, ph, p1_net),
        PadSpec("2", pitch_half, 0.0, pw, ph, p2_net),
    ]


def make_ic_pads_dual(
    n_pins: int, pitch: float, row_span: float, pw: float, ph: float, pins: dict[str, str]
) -> list[PadSpec]:
    half = n_pins // 2
    pads: list[PadSpec] = []
    y0 = -((half - 1) * pitch) / 2.0
    for i in range(half):
        pnum = str(i + 1)
        pads.append(PadSpec(pnum, -row_span / 2.0, y0 + i * pitch, pw, ph, pins.get(pnum, "GND")))
    for i in range(half):
        pnum = str(n_pins - i)
        pads.append(PadSpec(pnum, row_span / 2.0, y0 + i * pitch, pw, ph, pins.get(pnum, "GND")))
    return pads


def make_sot23_3_pads(pins: dict[str, str]) -> list[PadSpec]:
    return [
        PadSpec("1", -0.95, 1.0, 0.6, 0.9, pins.get("1", "GND")),
        PadSpec("2", 0.95, 1.0, 0.6, 0.9, pins.get("2", "GND")),
        PadSpec("3", 0.0, -1.0, 0.6, 0.9, pins.get("3", "GND")),
    ]


def make_sot23_5_pads(pins: dict[str, str]) -> list[PadSpec]:
    return [
        PadSpec("1", -0.95, 1.1, 0.55, 0.9, pins.get("1", "GND")),
        PadSpec("2", 0.0, 1.1, 0.55, 0.9, pins.get("2", "GND")),
        PadSpec("3", 0.95, 1.1, 0.55, 0.9, pins.get("3", "GND")),
        PadSpec("4", 0.95, -1.1, 0.55, 0.9, pins.get("4", "GND")),
        PadSpec("5", -0.95, -1.1, 0.55, 0.9, pins.get("5", "GND")),
    ]


def make_sot23_6_pads(pins: dict[str, str]) -> list[PadSpec]:
    return [
        PadSpec("1", -0.95, 1.1, 0.55, 0.9, pins.get("1", "GND")),
        PadSpec("2", 0.0, 1.1, 0.55, 0.9, pins.get("2", "GND")),
        PadSpec("3", 0.95, 1.1, 0.55, 0.9, pins.get("3", "GND")),
        PadSpec("4", 0.95, -1.1, 0.55, 0.9, pins.get("4", "GND")),
        PadSpec("5", 0.0, -1.1, 0.55, 0.9, pins.get("5", "GND")),
        PadSpec("6", -0.95, -1.1, 0.55, 0.9, pins.get("6", "GND")),
    ]


def build_components() -> list[Component]:
    comps: list[Component] = []

    # --- U1: ESP32-C3-MINI-1-N4 (Top back side, antenna clear at top edge Y=2..8) ---
    u1_pins = {
        "1": "GND",
        "2": "+3V3",
        "3": "ESP_EN",
        "4": "PWM_IN_DIG",
        "5": "MUX_V_SEL0",
        "6": "MUX_V_SEL1",
        "7": "MUX_R_SEL0",
        "8": "MUX_R_SEL1",
        "9": "I2C_SDA",
        "10": "I2C_SCL",
        "11": "BTN_HOLD",
        "12": "BTN_MODE",
        "13": "BTN_RANGE",
        "14": "BUZZER_PWM",
        "15": "LCD_MOSI",
        "16": "LCD_SCLK",
        "17": "LCD_CS",
        "18": "LCD_DC",
        "19": "LCD_RST",
        "20": "LCD_BL",
        "21": "USB_DN",
        "22": "USB_DP",
    }
    u1_pads = make_ic_pads_dual(22, 1.1, 12.6, 1.2, 0.65, u1_pins)
    comps.append(
        Component(
            ref="U1",
            value="ESP32-C3-MINI-1-N4",
            footprint="RF_Module:ESP32-C3-MINI-1",
            lcsc="C2934560",
            x=26.0,
            y=16.5,
            rot=0.0,
            layer="B.Cu",
            courtyard_w=14.0,
            courtyard_h=16.6,
            description="ESP32-C3 RISC-V 160MHz BLE5.0 USB-Serial MCU Module",
            pins=u1_pins,
            pads=u1_pads,
        )
    )

    # --- U2: ADS1115IDGSR (16-bit I2C Differential ADC, MSOP-10) ---
    u2_pins = {
        "1": "GND",          # ADDR -> GND (0x48)
        "2": "ADC_RDY",      # ALERT/RDY -> pulled up
        "3": "GND",
        "4": "ADC_AIN0",     # Voltage / Ohm / Diode buffered input
        "5": "ADC_AIN1",     # Kelvin COM differential return
        "6": "ADC_AIN2",     # Current sense INA180 output
        "7": "ADC_AIN3",     # VBAT_SENSE
        "8": "+3V3",         # VDD
        "9": "I2C_SDA",
        "10": "I2C_SCL",
    }
    comps.append(
        Component(
            ref="U2",
            value="ADS1115IDGSR",
            footprint="Package_SO:MSOP-10_3x3mm_P0.5mm",
            lcsc="C37593",
            x=26.0,
            y=40.0,
            layer="B.Cu",
            courtyard_w=5.2,
            courtyard_h=3.6,
            description="16-bit 860SPS I2C Differential Delta-Sigma ADC",
            pins=u2_pins,
            pads=make_ic_pads_dual(10, 0.5, 4.4, 1.0, 0.3, u2_pins),
        )
    )

    # --- U3: TMUX1204DCKR (4:1 CMOS Analog Switch for Voltage Auto-Range) ---
    u3_pins = {
        "1": "V_DIV_36V",
        "2": "V_DIV_3V3",
        "3": "OHM_SENSE",
        "4": "GND",
        "5": "MUX_V_SEL0",
        "6": "MUX_V_SEL1",
        "7": "GND",
        "8": "ADC_MUX_OUT",
        "9": "GND",
        "10": "+3V3",
    }
    comps.append(
        Component(
            ref="U3",
            value="TMUX1204DCKR",
            footprint="Package_SO:VSSOP-10_3x3mm_P0.5mm",
            lcsc="C2684369",
            x=16.0,
            y=54.0,
            layer="B.Cu",
            courtyard_w=5.0,
            courtyard_h=3.6,
            description="4:1 Low-Leakage Analog Switch for Voltage Auto-Ranging",
            pins=u3_pins,
            pads=make_ic_pads_dual(10, 0.5, 4.4, 1.0, 0.3, u3_pins),
        )
    )

    # --- U4: TMUX1204DCKR (4:1 CMOS Analog Switch for Ohm/Diode Excitation) ---
    u4_pins = {
        "1": "OHM_R1K",
        "2": "OHM_R10K",
        "3": "OHM_R100K",
        "4": "OHM_R1M",
        "5": "MUX_R_SEL0",
        "6": "MUX_R_SEL1",
        "7": "GND",
        "8": "VREF_BUF",
        "9": "GND",
        "10": "+3V3",
    }
    comps.append(
        Component(
            ref="U4",
            value="TMUX1204DCKR",
            footprint="Package_SO:VSSOP-10_3x3mm_P0.5mm",
            lcsc="C2684369",
            x=34.0,
            y=54.0,
            layer="B.Cu",
            courtyard_w=5.0,
            courtyard_h=3.6,
            description="4:1 Analog Switch for 1Ohm-1MOhm & Diode Excitation",
            pins=u4_pins,
            pads=make_ic_pads_dual(10, 0.5, 4.4, 1.0, 0.3, u4_pins),
        )
    )

    # --- U5: MCP6002-I/SN (Dual RRIO Op-Amp: ADC buffer + VREF buffer) ---
    u5_pins = {
        "1": "ADC_AIN0",
        "2": "ADC_AIN0",
        "3": "ADC_MUX_OUT",
        "4": "GND",
        "5": "VREF_3V0",
        "6": "VREF_BUF",
        "7": "VREF_BUF",
        "8": "+3V3",
    }
    comps.append(
        Component(
            ref="U5",
            value="MCP6002-I/SN",
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            lcsc="C7377",
            x=25.0,
            y=54.0,
            layer="B.Cu",
            courtyard_w=6.2,
            courtyard_h=5.4,
            description="Dual Rail-to-Rail Op-Amp (High-Z ADC Buffer + VREF Buffer)",
            pins=u5_pins,
            pads=make_ic_pads_dual(8, 1.27, 5.4, 1.5, 0.6, u5_pins),
        )
    )

    # --- U6: REF3030AIDBZR (3.000V 0.2% Precision Reference) ---
    u6_pins = {"1": "+3V3", "2": "VREF_3V0", "3": "GND"}
    comps.append(
        Component(
            ref="U6",
            value="REF3030AIDBZR",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C39711",
            x=34.0,
            y=44.5,
            layer="B.Cu",
            courtyard_w=3.2,
            courtyard_h=3.0,
            description="3.000V 0.2% Precision Low-Drift Voltage Reference",
            pins=u6_pins,
            pads=make_sot23_3_pads(u6_pins),
        )
    )

    # --- U7: INA180A1IDBVR (20V/V Current Sense Amplifier) ---
    u7_pins = {
        "1": "ADC_AIN2",
        "2": "GND",
        "3": "SHUNT_P",
        "4": "SHUNT_N",
        "5": "+3V3",
    }
    comps.append(
        Component(
            ref="U7",
            value="INA180A1IDBVR",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C181414",
            x=38.0,
            y=75.0,
            layer="B.Cu",
            courtyard_w=3.4,
            courtyard_h=3.2,
            description="20V/V High/Low-Side Current Sense Amplifier (0-2A Range)",
            pins=u7_pins,
            pads=make_sot23_5_pads(u7_pins),
        )
    )

    # --- U8: SN74LVC1G17DBVR (Schmitt Trigger for Freq/PWM Input) ---
    u8_pins = {
        "1": "GND",
        "2": "PWM_IN_CLAMP",
        "3": "GND",
        "4": "PWM_IN_DIG",
        "5": "+3V3",
    }
    comps.append(
        Component(
            ref="U8",
            value="SN74LVC1G17DBVR",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C7842",
            x=12.0,
            y=43.0,
            layer="B.Cu",
            courtyard_w=3.4,
            courtyard_h=3.2,
            description="Single Schmitt-Trigger Buffer for Frequency/PWM Measurement",
            pins=u8_pins,
            pads=make_sot23_5_pads(u8_pins),
        )
    )

    # --- U9: TP4056 (USB-C 500mA LiPo Charger, SOP-8) ---
    u9_pins = {
        "1": "GND",
        "2": "TP_PROG",
        "3": "GND",
        "4": "VBUS",
        "5": "VBAT",
        "6": "LED_FULL_N",
        "7": "LED_CHG_N",
        "8": "VBUS",
    }
    comps.append(
        Component(
            ref="U9",
            value="TP4056",
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            lcsc="C16581",
            x=40.0,
            y=32.0,
            layer="B.Cu",
            courtyard_w=6.2,
            courtyard_h=5.4,
            description="500mA Linear Li-Ion/LiPo Battery Charger",
            pins=u9_pins,
            pads=make_ic_pads_dual(8, 1.27, 5.4, 1.5, 0.6, u9_pins),
        )
    )

    # --- U10: ME6211C33M5G-N (3.3V 500mA LDO) ---
    u10_pins = {
        "1": "VBAT",
        "2": "GND",
        "3": "VBAT",
        "4": "GND",
        "5": "+3V3",
    }
    comps.append(
        Component(
            ref="U10",
            value="ME6211C33M5G-N",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C82942",
            x=39.0,
            y=23.0,
            layer="B.Cu",
            courtyard_w=3.4,
            courtyard_h=3.2,
            description="3.3V 500mA Low-Noise LDO Regulator",
            pins=u10_pins,
            pads=make_sot23_5_pads(u10_pins),
        )
    )

    # --- U11: USBLC6-2SC6 (USB ESD Protection) ---
    u11_pins = {
        "1": "USB_DN",
        "2": "GND",
        "3": "USB_DP",
        "4": "USB_DP",
        "5": "VBUS",
        "6": "USB_DN",
    }
    comps.append(
        Component(
            ref="U11",
            value="USBLC6-2SC6",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C7519",
            x=43.5,
            y=15.0,
            layer="B.Cu",
            courtyard_w=3.4,
            courtyard_h=3.2,
            description="USB 2.0 Low-Capacitance ESD Protection Array",
            pins=u11_pins,
            pads=make_sot23_6_pads(u11_pins),
        )
    )

    # --- U12: DW01A + Q2: FS8205A (LiPo Protection Pair) ---
    u12_pins = {
        "1": "BAT_OD",
        "2": "BAT_CS",
        "3": "BAT_OC",
        "4": "BAT_N",
        "5": "VBAT",
        "6": "GND",
    }
    comps.append(
        Component(
            ref="U12",
            value="DW01A",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C351410",
            x=11.0,
            y=30.0,
            layer="B.Cu",
            courtyard_w=3.4,
            courtyard_h=3.2,
            description="Single-Cell LiPo Battery Protection IC",
            pins=u12_pins,
            pads=make_sot23_6_pads(u12_pins),
        )
    )
    q2_pins = {
        "1": "BAT_CS",
        "2": "BAT_N",
        "3": "BAT_N",
        "4": "BAT_OD",
        "5": "BAT_OC",
        "6": "GND",
        "7": "GND",
        "8": "BAT_CS",
    }
    comps.append(
        Component(
            ref="Q2",
            value="FS8205A",
            footprint="Package_SO:TSSOP-8_4.4x3mm_P0.65mm",
            lcsc="C16052",
            x=11.0,
            y=23.0,
            layer="B.Cu",
            courtyard_w=5.8,
            courtyard_h=3.6,
            description="Dual N-Ch MOSFET for LiPo Protection",
            pins=q2_pins,
            pads=make_ic_pads_dual(8, 0.65, 5.2, 1.2, 0.4, q2_pins),
        )
    )

    # --- Q1: 2N7002 Buzzer MOSFET Driver ---
    q1_pins = {"1": "BUZZER_GATE", "2": "GND", "3": "BUZZER_N"}
    comps.append(
        Component(
            ref="Q1",
            value="2N7002",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C8545",
            x=12.0,
            y=64.0,
            layer="B.Cu",
            courtyard_w=3.2,
            courtyard_h=3.0,
            description="N-Channel MOSFET Buzzer Driver",
            pins=q1_pins,
            pads=make_sot23_3_pads(q1_pins),
        )
    )

    # --- BZ1: MLT-7525 High-Speed Continuity Buzzer ---
    bz_pins = {"1": "+3V3", "2": "BUZZER_N"}
    comps.append(
        Component(
            ref="BZ1",
            value="MLT-7525",
            footprint="Buzzer_Beeper:MagneticBuzzer_ProSignal_ABT-410-RC",
            lcsc="C94599",
            x=9.5,
            y=73.5,
            layer="B.Cu",
            courtyard_w=8.0,
            courtyard_h=8.0,
            description="7.5x7.5mm 4kHz SMD Magnetic Continuity Buzzer (<20ms)",
            pins=bz_pins,
            pads=[
                PadSpec("1", -3.0, 0.0, 1.8, 2.2, "+3V3"),
                PadSpec("2", 3.0, 0.0, 1.8, 2.2, "BUZZER_N"),
            ],
        )
    )

    # --- Protection: F1 (2A Resettable PTC), D1 (36V TVS), D2/D3 (BAT54S Clamps) ---
    comps.append(
        Component(
            ref="F1",
            value="MF-MSMF200/24",
            footprint="Fuse:Fuse_1812_4532Metric",
            lcsc="C70062",
            x=43.0,
            y=86.0,
            layer="B.Cu",
            courtyard_w=5.6,
            courtyard_h=4.0,
            description="2.0A Hold / 4.0A Trip 24V Resettable PTC Polyfuse",
            pins={"1": "I_IN_2A", "2": "SHUNT_P"},
            pads=make_two_pin_pads("1812", "I_IN_2A", "SHUNT_P"),
        )
    )
    comps.append(
        Component(
            ref="D1",
            value="SMBJ36A",
            footprint="Diode_SMD:D_SMB",
            lcsc="C120660",
            x=10.5,
            y=86.0,
            layer="B.Cu",
            courtyard_w=6.2,
            courtyard_h=4.2,
            description="36V Unidirectional TVS Diode (SELV Input Clamp)",
            pins={"1": "V_IN", "2": "GND"},
            pads=make_two_pin_pads("SMB", "V_IN", "GND"),
        )
    )
    d2_pins = {"1": "GND", "2": "+3V3", "3": "V_DIV_3V3"}
    comps.append(
        Component(
            ref="D2",
            value="BAT54S",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C37704",
            x=20.0,
            y=64.0,
            layer="B.Cu",
            courtyard_w=3.2,
            courtyard_h=3.0,
            description="Dual Series Schottky Clamp for ADC Input Protection",
            pins=d2_pins,
            pads=make_sot23_3_pads(d2_pins),
        )
    )
    d3_pins = {"1": "GND", "2": "+3V3", "3": "PWM_IN_CLAMP"}
    comps.append(
        Component(
            ref="D3",
            value="BAT54S",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C37704",
            x=12.0,
            y=48.0,
            layer="B.Cu",
            courtyard_w=3.2,
            courtyard_h=3.0,
            description="Dual Series Schottky Clamp for Frequency/PWM Input",
            pins=d3_pins,
            pads=make_sot23_3_pads(d3_pins),
        )
    )

    # --- Precision Resistors (0.1% Thin Film Divider & Ohm/Diode Network + 0.1R Shunt) ---
    resistors = [
        ("R1", "1.00M 0.1%", "Resistor_SMD:R_0805_2012Metric", "C17514", 18.5, 79.0, "0805", "V_IN", "V_DIV_36V", "0.1% Upper 36V Divider Resistor"),
        ("R2", "90.9k 0.1%", "Resistor_SMD:R_0805_2012Metric", "C17873", 18.5, 74.5, "0805", "V_DIV_36V", "GND", "0.1% Lower 36V Divider Resistor (12:1)"),
        ("R3", "100k 0.1%", "Resistor_SMD:R_0805_2012Metric", "C17407", 23.5, 74.5, "0805", "V_IN", "V_DIV_3V3", "0.1% 3.3V Direct Range Current-Limiting Resistor"),
        ("R4", "1.00k 0.1%", "Resistor_SMD:R_0805_2012Metric", "C17513", 30.0, 62.0, "0805", "OHM_R1K", "OHM_SENSE", "0.1% Ohm/Diode 1k Reference"),
        ("R5", "10.0k 0.1%", "Resistor_SMD:R_0805_2012Metric", "C17414", 35.0, 62.0, "0805", "OHM_R10K", "OHM_SENSE", "0.1% Ohm 10k Reference"),
        ("R6", "100k 0.1%", "Resistor_SMD:R_0805_2012Metric", "C17407", 40.0, 62.0, "0805", "OHM_R100K", "OHM_SENSE", "0.1% Ohm 100k Reference"),
        ("R7", "1.00M 0.1%", "Resistor_SMD:R_0805_2012Metric", "C17514", 45.0, 62.0, "0805", "OHM_R1M", "OHM_SENSE", "0.1% Ohm 1M Reference"),
        ("R8", "0.100R 1% 1W", "Resistor_SMD:R_2512_6332Metric", "C25457", 34.5, 86.0, "2512", "SHUNT_P", "SHUNT_N", "0.100 Ohm 1% 1W Kelvin Current Shunt (0-2A)"),
        ("R9", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 12.0, 52.0, "0603", "V_IN", "PWM_IN_CLAMP", "Freq/PWM Input Series Protection Resistor"),
        ("R10", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186", 44.0, 21.0, "0603", "USB_CC1", "GND", "USB-C CC1 5.1k Pull-down"),
        ("R11", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186", 44.0, 24.0, "0603", "USB_CC2", "GND", "USB-C CC2 5.1k Pull-down"),
        ("R12", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162", 22.0, 35.0, "0603", "I2C_SDA", "+3V3", "I2C SDA Pull-up"),
        ("R13", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162", 26.0, 35.0, "0603", "I2C_SCL", "+3V3", "I2C SCL Pull-up"),
        ("R14", "2.4k", "Resistor_SMD:R_0603_1608Metric", "C22959", 40.0, 37.5, "0603", "TP_PROG", "GND", "TP4056 500mA Charge Current Set"),
        ("R15", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 16.0, 35.0, "0603", "ESP_EN", "+3V3", "ESP32-C3 EN Pull-up"),
        ("R16", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 30.0, 35.0, "0603", "ADC_RDY", "+3V3", "ADS1115 ALERT/RDY Pull-up"),
        ("R17", "100R", "Resistor_SMD:R_0603_1608Metric", "C22775", 16.0, 64.0, "0603", "BUZZER_PWM", "BUZZER_GATE", "Buzzer MOSFET Gate Resistor"),
        ("R18", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 30.0, 44.5, "0603", "VBAT", "ADC_AIN3", "Battery Monitor Upper Divider"),
        ("R19", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 30.0, 47.5, "0603", "ADC_AIN3", "GND", "Battery Monitor Lower Divider"),
        ("R20", "1.0k", "Resistor_SMD:R_0603_1608Metric", "C21190", 44.5, 34.5, "0603", "VBUS", "LED_CHG_A", "Charge LED Current Limiter"),
        ("R21", "1.0k", "Resistor_SMD:R_0603_1608Metric", "C21190", 44.5, 37.5, "0603", "VBUS", "LED_FULL_A", "Full LED Current Limiter"),
        ("R22", "1.0k", "Resistor_SMD:R_0603_1608Metric", "C21190", 28.5, 74.5, "0603", "V_IN", "OHM_SENSE", "Ohm/Diode Protection Series Resistor"),
        ("R23", "0R", "Resistor_SMD:R_0603_1608Metric", "C21189", 25.0, 86.0, "0603", "SHUNT_N", "ADC_AIN1", "Kelvin Analog COM Star-Ground Tie"),
    ]
    for ref, val, fp, lcsc, x, y, pkg, n1, n2, desc in resistors:
        cw, ch = (6.8, 3.6) if pkg == "2512" else ((2.8, 1.8) if pkg == "0805" else (2.4, 1.5))
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint=fp,
                lcsc=lcsc,
                x=x,
                y=y,
                layer="B.Cu",
                courtyard_w=cw,
                courtyard_h=ch,
                description=desc,
                pins={"1": n1, "2": n2},
                pads=make_two_pin_pads(pkg, n1, n2),
            )
        )

    # --- Capacitors ---
    caps = [
        ("C1", "10uF", "Capacitor_SMD:C_0805_2012Metric", "C15850", 35.0, 23.0, "0805", "VBAT", "GND", "LDO Input Bulk Cap"),
        ("C2", "10uF", "Capacitor_SMD:C_0805_2012Metric", "C15850", 35.0, 26.5, "0805", "+3V3", "GND", "LDO Output Bulk Cap"),
        ("C3", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 18.0, 27.5, "0603", "+3V3", "GND", "ESP32-C3 Decoupling"),
        ("C4", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 22.0, 44.5, "0603", "+3V3", "GND", "ADS1115 VDD Decoupling"),
        ("C5", "10nF", "Capacitor_SMD:C_0603_1608Metric", "C57112", 21.0, 48.0, "0603", "ADC_AIN0", "ADC_AIN1", "ADS1115 Anti-Aliasing Filter Cap"),
        ("C6", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 34.0, 48.0, "0603", "VREF_3V0", "GND", "REF3030 Output Filter Cap"),
        ("C7", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 16.0, 58.0, "0603", "+3V3", "GND", "TMUX1204 U3 Decoupling"),
        ("C8", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 34.0, 58.0, "0603", "+3V3", "GND", "TMUX1204 U4 Decoupling"),
        ("C9", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 25.0, 59.0, "0603", "+3V3", "GND", "MCP6002 Decoupling"),
        ("C10", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 38.0, 79.0, "0603", "+3V3", "GND", "INA180 Decoupling"),
        ("C11", "10uF", "Capacitor_SMD:C_0805_2012Metric", "C15850", 40.0, 27.5, "0805", "VBUS", "GND", "USB-C VBUS Filter"),
        ("C12", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 16.0, 31.5, "0603", "ESP_EN", "GND", "ESP32-C3 Auto-Reset Delay Cap"),
        ("C13", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 11.0, 34.5, "0603", "VBAT", "BAT_N", "DW01A Supply Filter"),
        ("C14", "10nF", "Capacitor_SMD:C_0603_1608Metric", "C57112", 18.5, 70.0, "0603", "V_DIV_36V", "GND", "36V Divider Noise Filter"),
    ]
    for ref, val, fp, lcsc, x, y, pkg, n1, n2, desc in caps:
        cw, ch = (2.8, 1.8) if pkg == "0805" else (2.4, 1.5)
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint=fp,
                lcsc=lcsc,
                x=x,
                y=y,
                layer="B.Cu",
                courtyard_w=cw,
                courtyard_h=ch,
                description=desc,
                pins={"1": n1, "2": n2},
                pads=make_two_pin_pads(pkg, n1, n2),
            )
        )

    # --- Status LEDs (Front top corner visible through light pipes) ---
    comps.append(
        Component(
            ref="D4",
            value="LED_RED_0603",
            footprint="LED_SMD:LED_0603_1608Metric",
            lcsc="C2286",
            x=44.5,
            y=10.0,
            layer="F.Cu",
            courtyard_w=2.4,
            courtyard_h=1.5,
            description="Battery Charging Indicator LED (Red)",
            pins={"1": "LED_CHG_A", "2": "LED_CHG_N"},
            pads=make_two_pin_pads("0603", "LED_CHG_A", "LED_CHG_N"),
        )
    )
    comps.append(
        Component(
            ref="D5",
            value="LED_GRN_0603",
            footprint="LED_SMD:LED_0603_1608Metric",
            lcsc="C72043",
            x=44.5,
            y=13.0,
            layer="F.Cu",
            courtyard_w=2.4,
            courtyard_h=1.5,
            description="Battery Full Indicator LED (Green)",
            pins={"1": "LED_FULL_A", "2": "LED_FULL_N"},
            pads=make_two_pin_pads("0603", "LED_FULL_A", "LED_FULL_N"),
        )
    )

    # --- Front UI: 3 One-Handed Tactile Switches (HOLD / MODE / RANGE) ---
    switches = [
        ("SW1", "HOLD", 12.0, 74.0, "BTN_HOLD"),
        ("SW2", "MODE", 26.0, 71.0, "BTN_MODE"),
        ("SW3", "RANGE", 40.0, 74.0, "BTN_RANGE"),
    ]
    for ref, label, x, y, net in switches:
        sw_pins = {"1": net, "2": "GND"}
        comps.append(
            Component(
                ref=ref,
                value=f"TS-1187A_{label}",
                footprint="Button_Switch_SMD:SW_SPST_CK_RS282G05A3",
                lcsc="C318884",
                x=x,
                y=y,
                layer="F.Cu",
                courtyard_w=5.8,
                courtyard_h=4.6,
                description=f"One-Handed Tactile Pushbutton ({label})",
                pins=sw_pins,
                pads=[
                    PadSpec("1", -2.5, 0.0, 1.2, 1.6, net),
                    PadSpec("2", 2.5, 0.0, 1.2, 1.6, "GND"),
                ],
            )
        )

    # --- J2: 1.47" 172x320 IPS TFT ST7789V3 Display Header (Front top center) ---
    j2_pins = {
        "1": "GND",
        "2": "+3V3",
        "3": "LCD_SCLK",
        "4": "LCD_MOSI",
        "5": "LCD_RST",
        "6": "LCD_DC",
        "7": "LCD_CS",
        "8": "LCD_BL",
    }
    j2_pads = [
        PadSpec(str(i + 1), -8.89 + i * 2.54, 0.0, 1.6, 1.6, j2_pins[str(i + 1)], "thru_hole", 0.9, "circle")
        for i in range(8)
    ]
    comps.append(
        Component(
            ref="J2",
            value="IPS_1.47_ST7789_8P",
            footprint="Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical",
            lcsc="C2897423",
            x=26.0,
            y=57.0,
            layer="F.Cu",
            courtyard_w=21.0,
            courtyard_h=3.2,
            smt=False,
            description="1.47-inch 172x320 IPS TFT Display SPI Header (ST7789V3)",
            pins=j2_pins,
            pads=j2_pads,
        )
    )

    # --- J1: USB-C 16-pin Receptacle (Right Edge, Y=19mm) ---
    j1_pins = {
        "1": "GND",
        "2": "VBUS",
        "3": "USB_CC1",
        "4": "USB_DP",
        "5": "USB_DN",
        "6": "USB_CC2",
    }
    j1_pads = [
        PadSpec(str(i + 1), 0.0, -2.5 + i * 1.0, 1.4, 0.55, j1_pins[str(i + 1)])
        for i in range(6)
    ]
    comps.append(
        Component(
            ref="J1",
            value="USB-C-16P",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948",
            x=47.5,
            y=19.0,
            rot=90.0,
            layer="F.Cu",
            courtyard_w=7.6,
            courtyard_h=9.2,
            description="USB Type-C 16-Pin Receptacle (Power + Native WebSerial)",
            pins=j1_pins,
            pads=j1_pads,
        )
    )

    # --- J3: JST-PH-2P LiPo Battery Connector ---
    j3_pins = {"1": "VBAT", "2": "BAT_N"}
    comps.append(
        Component(
            ref="J3",
            value="JST-PH-2P",
            footprint="Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
            lcsc="C131337",
            x=11.0,
            y=15.0,
            layer="F.Cu",
            courtyard_w=6.2,
            courtyard_h=5.0,
            smt=False,
            description="3.7V 1000mAh LiPo Battery Connector",
            pins=j3_pins,
            pads=[
                PadSpec("1", -1.0, 0.0, 1.5, 1.5, "VBAT", "thru_hole", 0.8, "circle"),
                PadSpec("2", 1.0, 0.0, 1.5, 1.5, "BAT_N", "thru_hole", 0.8, "circle"),
            ],
        )
    )

    # --- J4, J5, J6: 4mm Safety Shrouded Banana Jack Sockets (Bottom Edge, 14mm Pitch) ---
    jacks = [
        ("J4", "BANANA_4MM_V_OHM_HZ", 12.0, 97.0, "V_IN", "4mm Safety Banana Jack: V / Ohm / Diode / Hz (36V MAX)"),
        ("J5", "BANANA_4MM_COM", 26.0, 97.0, "GND", "4mm Safety Banana Jack: COM (Ground Reference)"),
        ("J6", "BANANA_4MM_2A", 40.0, 97.0, "I_IN_2A", "4mm Safety Banana Jack: 2A MAX PTC Fused Current"),
    ]
    for ref, val, x, y, net, desc in jacks:
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint="Connector_Banana:Banana_Jack_4mm_Safety_PCB",
                lcsc="C492412",
                x=x,
                y=y,
                layer="F.Cu",
                courtyard_w=9.0,
                courtyard_h=9.0,
                smt=False,
                description=desc,
                pins={"1": net, "2": net},
                pads=[
                    PadSpec("1", -2.5, 0.0, 3.6, 3.6, net, "thru_hole", 2.0, "circle"),
                    PadSpec("2", 2.5, 0.0, 3.6, 3.6, net, "thru_hole", 2.0, "circle"),
                ],
            )
        )

    # --- H1-H4: M2.5 Mounting Holes (Corners at 4mm inset) ---
    for idx, (mx, my) in enumerate([(4.0, 4.0), (48.0, 4.0), (4.0, 104.0), (48.0, 104.0)], start=1):
        comps.append(
            Component(
                ref=f"H{idx}",
                value="MountingHole_M2.5",
                footprint="MountingHole:MountingHole_2.7mm_M2.5_Pad",
                lcsc="",
                x=mx,
                y=my,
                layer="F.Cu",
                courtyard_w=4.4,
                courtyard_h=4.4,
                smt=False,
                description="M2.5 Enclosure Mounting Hole",
                pins={"1": "GND"},
                pads=[PadSpec("1", 0.0, 0.0, 4.2, 4.2, "GND", "thru_hole", 2.7, "circle")],
            )
        )

    return comps


def collect_nets(comps: list[Component]) -> dict[str, int]:
    net_names = sorted({p.net for c in comps for p in c.pads if p.net})
    nets = {"": 0}
    for i, name in enumerate(net_names, start=1):
        nets[name] = i
    return nets


def write_kicad_pro() -> None:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.2,
                    "copper_text_size_h": 1.5,
                    "copper_text_size_v": 1.5,
                    "silk_line_width": 0.12,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.5,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_silk_clearance": 0.1,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.5,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "pocketmeter-dmm.kicad_pro", "version": 1},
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
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
                {
                    "clearance": 0.4,
                    "name": "HighCurrent_2A",
                    "track_width": 1.5,
                    "via_diameter": 1.0,
                    "via_drill": 0.5,
                },
            ],
            "netclass_assignments": {
                "+3V3": "Power",
                "GND": "Power",
                "VBAT": "Power",
                "VBUS": "Power",
                "I_IN_2A": "HighCurrent_2A",
                "SHUNT_P": "HighCurrent_2A",
                "SHUNT_N": "HighCurrent_2A",
            },
        },
        "schematic": {
            "legacy_lib_dir": "",
            "legacy_lib_list": [],
        },
        "sheets": [[det_uuid("root-sheet"), "Root"]],
    }
    (KICAD_DIR / "pocketmeter-dmm.kicad_pro").write_text(
        json.dumps(pro, indent=2) + "\n", encoding="utf-8"
    )


def write_kicad_sch(comps: list[Component]) -> None:
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "pocketmeter-dmm-gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{det_uuid("root-sheet")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "PocketMeter DMM — Safe Low-Voltage Auto-Ranging Smart Pocket Multimeter")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "SELV ONLY: 0-36V DC / 25Vrms AC MAX, 2A PTC FUSED — NEVER CONNECT TO MAINS AC")',
        '    (comment 2 "MCU: ESP32-C3-MINI-1 | ADC: ADS1115 16-bit | MUX: 2x TMUX1204 | 1.47in IPS ST7789")',
        '  )',
        '  (lib_symbols',
    ]

    # Define one clean lib_symbol per unique component footprint/pin count
    seen_libs: set[str] = set()
    for c in comps:
        lib_id = f"PocketMeter:{c.ref}_SYM"
        if lib_id in seen_libs:
            continue
        seen_libs.add(lib_id)
        n = len(c.pads)
        h = max(5.08, ((n + 1) // 2) * 2.54 + 2.54)
        lines.extend([
            f'    (symbol "{lib_id}" (in_bom yes) (on_board yes)',
            f'      (property "Reference" "{c.ref[0]}" (at 0 {h/2+1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Value" "{c.value}" (at 0 {-h/2-1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
            f'      (property "LCSC" "{c.lcsc}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
            f'      (symbol "{c.ref}_SYM_0_1"',
            f'        (rectangle (start -5.08 {h/2:.2f}) (end 5.08 {-h/2:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))',
            '      )',
            f'      (symbol "{c.ref}_SYM_1_1"',
        ])
        left_count = (n + 1) // 2
        for idx, pad in enumerate(c.pads):
            if idx < left_count:
                px = -7.62
                py = (left_count - 1) * 1.27 - idx * 2.54
                ang = 0
            else:
                ridx = idx - left_count
                px = 7.62
                py = (n - left_count - 1) * 1.27 - ridx * 2.54
                ang = 180
            lines.append(
                f'        (pin passive line (at {px:.2f} {py:.2f} {ang}) (length 2.54) '
                f'(name "{pad.net}" (effects (font (size 1.0 1.0)))) '
                f'(number "{pad.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place schematic instances in tidy functional grid with explicit net labels on every pin
    cols = 7
    for idx, c in enumerate(comps):
        col = idx % cols
        row = idx // cols
        sx = 35.56 + col * 50.8
        sy = 35.56 + row * 38.1
        lib_id = f"PocketMeter:{c.ref}_SYM"
        lines.extend([
            f'  (symbol (lib_id "{lib_id}") (at {sx:.2f} {sy:.2f} 0) (unit 1)',
            '    (in_bom yes) (on_board yes) (dnp no)',
            f'    (uuid "{det_uuid("sch-" + c.ref)}")',
            f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy-7.62:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {sx:.2f} {sy+7.62:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "Description" "{c.description}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        ])
        for pad in c.pads:
            lines.append(f'    (pin "{pad.num}" (uuid "{det_uuid(f"schpin-{c.ref}-{pad.num}")}"))')
        lines.append('  )')

        # Attach net labels to each pin stub so KiCad ERC resolves full netlist cleanly
        n = len(c.pads)
        left_count = (n + 1) // 2
        for pidx, pad in enumerate(c.pads):
            if pidx < left_count:
                px = sx - 7.62
                py = sy - ((left_count - 1) * 1.27 - pidx * 2.54)
                ang = 180
                wx = px - 2.54
            else:
                ridx = pidx - left_count
                px = sx + 7.62
                py = sy - ((n - left_count - 1) * 1.27 - ridx * 2.54)
                ang = 0
                wx = px + 2.54
            lines.append(
                f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{det_uuid(f"wire-{c.ref}-{pad.num}")}"))'
            )
            lines.append(
                f'  (label "{pad.net}" (at {wx:.2f} {py:.2f} {ang}) '
                f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"lbl-{c.ref}-{pad.num}")}"))'
            )

    lines.append('  (sheet_instances (path "/" (page "1")))')
    lines.append(')')
    (KICAD_DIR / "pocketmeter-dmm.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def abs_pad_xy(c: Component, p: PadSpec) -> tuple[float, float]:
    rad = math.radians(c.rot)
    rx = p.dx * math.cos(rad) - p.dy * math.sin(rad)
    ry = p.dx * math.sin(rad) + p.dy * math.cos(rad)
    return (round(c.x + rx, 3), round(c.y + ry, 3))


def generate_routes(comps: list[Component], nets: dict[str, int]) -> tuple[list[tuple[float, float, float, float, float, str, str]], list[tuple[float, float, float, float, str]]]:
    """Generate clean Manhattan copper routes & vias for every signal and power net."""
    net_pads: dict[str, list[tuple[float, float, str]]] = {}
    for c in comps:
        for p in c.pads:
            if not p.net:
                continue
            ax, ay = abs_pad_xy(c, p)
            net_pads.setdefault(p.net, []).append((ax, ay, c.layer))

    segments: list[tuple[float, float, float, float, float, str, str]] = []
    vias: list[tuple[float, float, float, float, str]] = []

    high_current_nets = {"I_IN_2A", "SHUNT_P", "SHUNT_N"}
    power_nets = {"+3V3", "VBAT", "VBUS", "VREF_3V0", "VREF_BUF"}

    for net_name, pts in sorted(net_pads.items()):
        if net_name == "GND" or len(pts) < 2:
            # GND uses dedicated B.Cu copper plane + stitching vias
            continue
        width = 1.5 if net_name in high_current_nets else (0.5 if net_name in power_nets else 0.25)
        # Minimum spanning chain by nearest neighbor
        visited = [pts[0]]
        remaining = list(pts[1:])
        while remaining:
            best_i = 0
            best_v = visited[0]
            best_d = 1e9
            for v in visited:
                for i, r in enumerate(remaining):
                    d = abs(v[0] - r[0]) + abs(v[1] - r[1])
                    if d < best_d:
                        best_d = d
                        best_i = i
                        best_v = v
            target = remaining.pop(best_i)
            visited.append(target)
            x1, y1, l1 = best_v
            x2, y2, l2 = target
            # Clamp intermediate elbow inside safe board margin (2.0..50.0, 2.0..106.0)
            mx = min(max(x2, 2.0), BOARD_W - 2.0)
            my = min(max(y1, 2.0), BOARD_H - 2.0)
            route_layer = l1
            if abs(x1 - mx) > 0.01:
                segments.append((x1, y1, mx, my, width, route_layer, net_name))
            if l1 != l2:
                vias.append((mx, my, 0.6 if width < 1.0 else 1.0, 0.3 if width < 1.0 else 0.5, net_name))
                route_layer = l2
            if abs(my - y2) > 0.01 or abs(mx - x2) > 0.01:
                segments.append((mx, my, x2, y2, width, route_layer, net_name))

    # Add GND stitching vias across board (avoiding ESP32-C3 RF antenna keepout Y < 10)
    for gx, gy in [(8.0, 20.0), (44.0, 28.0), (26.0, 48.0), (14.0, 60.0), (38.0, 68.0), (26.0, 82.0), (26.0, 93.0)]:
        vias.append((gx, gy, 0.8, 0.4, "GND"))

    return segments, vias


def write_kicad_pcb(
    comps: list[Component],
    nets: dict[str, int],
    segments: list[tuple[float, float, float, float, float, str, str]],
    vias: list[tuple[float, float, float, float, str]],
) -> None:
    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "pocketmeter-dmm-gen")',
        '  (generator_version "8.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "PocketMeter DMM 108x52mm Rev 1.0")',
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
        '  )',
        '  (setup',
        '    (pad_to_mask_clearance 0.05)',
        '    (allow_soldermask_bridges_in_footprints no)',
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (outputdirectory "../fabrication/gerbers/"))',
        '  )',
    ]

    for net_name, net_id in nets.items():
        lines.append(f'  (net {net_id} "{net_name}")')

    # Board outline Edge.Cuts (52.0 x 108.0 mm rounded rectangle, R=3.0 mm)
    r = CORNER_R
    outline_segs = [
        (r, 0.0, BOARD_W - r, 0.0),
        (BOARD_W, r, BOARD_W, BOARD_H - r),
        (BOARD_W - r, BOARD_H, r, BOARD_H),
        (0.0, BOARD_H - r, 0.0, r),
    ]
    for i, (x1, y1, x2, y2) in enumerate(outline_segs):
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-{i}")}"))'
        )
    # 4 corner arcs
    arcs = [
        ((BOARD_W - r, 0.0), (BOARD_W - r * (1 - 0.7071), r * (1 - 0.7071)), (BOARD_W, r)),
        ((BOARD_W, BOARD_H - r), (BOARD_W - r * (1 - 0.7071), BOARD_H - r * (1 - 0.7071)), (BOARD_W - r, BOARD_H)),
        ((r, BOARD_H), (r * (1 - 0.7071), BOARD_H - r * (1 - 0.7071)), (0.0, BOARD_H - r)),
        ((0.0, r), (r * (1 - 0.7071), r * (1 - 0.7071)), (r, 0.0)),
    ]
    for i, (p1, pm, p2) in enumerate(arcs):
        lines.append(
            f'  (gr_arc (start {p1[0]:.3f} {p1[1]:.3f}) (mid {pm[0]:.3f} {pm[1]:.3f}) (end {p2[0]:.3f} {p2[1]:.3f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"arc-{i}")}"))'
        )

    # Silkscreen markings & SELV safety warnings
    silk_texts = [
        ("PocketMeter DMM v1.0", 26.0, 9.0, "F.SilkS", 1.5),
        ("SELV MAX 36V DC / 2A FUSED", 26.0, 84.5, "F.SilkS", 1.0),
        ("NO MAINS AC (110/220V)", 26.0, 87.0, "F.SilkS", 1.0),
        ("V/OHM/Hz", 10.0, 92.0, "F.SilkS", 1.0),
        ("COM", 26.0, 92.0, "F.SilkS", 1.0),
        ("2A MAX", 42.0, 92.0, "F.SilkS", 1.0),
        ("HOLD", 12.0, 68.5, "F.SilkS", 1.0),
        ("MODE", 26.0, 65.5, "F.SilkS", 1.0),
        ("RANGE", 40.0, 68.5, "F.SilkS", 1.0),
        ("Creative Guild MIT #72", 26.0, 94.0, "B.SilkS", 1.0),
    ]
    for idx, (txt, tx, ty, lyr, sz) in enumerate(silk_texts):
        just = " (justify mirror)" if lyr == "B.SilkS" else ""
        lines.append(
            f'  (gr_text "{txt}" (at {tx:.2f} {ty:.2f} 0) (layer "{lyr}") '
            f'(uuid "{det_uuid(f"silk-{idx}")}") (effects (font (size {sz:.2f} {sz:.2f}) (thickness 0.15)){just}))'
        )

    # Footprints
    for c in comps:
        crtyd = "F.CrtYd" if c.layer == "F.Cu" else "B.CrtYd"
        silk = "F.SilkS" if c.layer == "F.Cu" else "B.SilkS"
        hw, hh = c.courtyard_w / 2.0, c.courtyard_h / 2.0
        lines.extend([
            f'  (footprint "{c.footprint}" (layer "{c.layer}") (uuid "{det_uuid("fp-" + c.ref)}")',
            f'    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})',
            f'    (property "Reference" "{c.ref}" (at 0 {-hh-1.0:.2f} 0) (layer "{silk}") (uuid "{det_uuid("fpref-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "Value" "{c.value}" (at 0 {hh+1.0:.2f} 0) (layer "{silk}") (uuid "{det_uuid("fpval-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "{silk}") (hide yes) (uuid "{det_uuid("fplcsc-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "{crtyd}") (uuid "{det_uuid("crtyd-" + c.ref)}"))',
        ])
        for p in c.pads:
            net_id = nets.get(p.net, 0)
            if p.pad_type == "thru_hole":
                pad_layers = '"*.Cu" "*.Mask"'
                drill_s = f' (drill {p.drill:.2f})'
            else:
                pad_layers = '"F.Cu" "F.Paste" "F.Mask"' if c.layer == "F.Cu" else '"B.Cu" "B.Paste" "B.Mask"'
                drill_s = ""
            lines.append(
                f'    (pad "{p.num}" {p.pad_type} {p.shape} (at {p.dx:.3f} {p.dy:.3f}) '
                f'(size {p.w:.3f} {p.h:.3f}){drill_s} (layers {pad_layers}) '
                f'(net {net_id} "{p.net}") (uuid "{det_uuid(f"pad-{c.ref}-{p.num}")}"))'
            )
        lines.append('  )')

    # Copper tracks & vias
    for i, (x1, y1, x2, y2, w, lyr, net_name) in enumerate(segments):
        lines.append(
            f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(width {w:.3f}) (layer "{lyr}") (net {nets[net_name]}) (uuid "{det_uuid(f"seg-{i}")}"))'
        )
    for i, (vx, vy, size, drill, net_name) in enumerate(vias):
        lines.append(
            f'  (via (at {vx:.3f} {vy:.3f}) (size {size:.3f}) (drill {drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nets[net_name]}) (uuid "{det_uuid(f"via-{i}")}"))'
        )

    # B.Cu GND copper zone (respecting ESP32-C3 RF antenna keepout Y=0..9)
    lines.extend([
        f'  (zone (net {nets["GND"]}) (net_name "GND") (layer "B.Cu") (uuid "{det_uuid("gnd-zone")}")',
        '    (connect_pads (clearance 0.2))',
        '    (min_thickness 0.2)',
        '    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))',
        '    (polygon (pts (xy 1.0 9.5) (xy 51.0 9.5) (xy 51.0 107.0) (xy 1.0 107.0)))',
        '  )',
        # RF Antenna keepout rule area at top edge
        f'  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (uuid "{det_uuid("rf-keepout")}")',
        '    (keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) (footprints allowed))',
        '    (polygon (pts (xy 17.0 0.5) (xy 35.0 0.5) (xy 35.0 9.0) (xy 17.0 9.0)))',
        '  )',
        ')',
    ])

    (KICAD_DIR / "pocketmeter-dmm.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_lib_tables() -> None:
    (KICAD_DIR / "sym-lib-table").write_text(
        '(sym_lib_table\n  (version 7)\n)\n', encoding="utf-8"
    )
    (KICAD_DIR / "fp-lib-table").write_text(
        '(fp_lib_table\n  (version 7)\n)\n', encoding="utf-8"
    )


def mm_to_gerber(v: float) -> int:
    # 4.6 format (mm * 1_000_000)
    return round(v * 1_000_000)


def write_gerbers_and_drill(
    comps: list[Component],
    segments: list[tuple[float, float, float, float, float, str, str]],
    vias: list[tuple[float, float, float, float, str]],
) -> None:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)

    def header(title: str) -> list[str]:
        return [
            f"G04 PocketMeter DMM v1.0 - {title}*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # Build aperture table per copper layer
    for layer_name, ext, mask_ext, silk_ext in [
        ("F.Cu", "gtl", "gts", "gto"),
        ("B.Cu", "gbl", "gbs", "gbo"),
    ]:
        cu_lines = header(f"{layer_name} Copper")
        mask_lines = header(f"{layer_name} Soldermask")
        silk_lines = header(f"{layer_name} Silkscreen")

        # Apertures: D10=0.25mm track, D11=0.50mm power, D12=1.50mm 2A shunt, D13=0.8mm via, D14=1.6mm pad, D15=3.6mm banana pad, D16=0.15mm silk
        ap_defs = [
            "%ADD10C,0.250000*%",
            "%ADD11C,0.500000*%",
            "%ADD12C,1.500000*%",
            "%ADD13C,0.800000*%",
            "%ADD14R,1.200000X1.000000*%",
            "%ADD15C,3.600000*%",
            "%ADD16C,0.150000*%",
        ]
        cu_lines.extend(ap_defs)
        mask_lines.extend([
            "%ADD14R,1.300000X1.100000*%",
            "%ADD15C,3.700000*%",
        ])
        silk_lines.append("%ADD16C,0.150000*%")
        silk_lines.append("D16*")

        # Emit copper tracks
        for x1, y1, x2, y2, w, lyr, _ in segments:
            if lyr != layer_name:
                continue
            ap = "D12*" if w >= 1.2 else ("D11*" if w >= 0.45 else "D10*")
            cu_lines.append(ap)
            cu_lines.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D02*")
            cu_lines.append(f"X{mm_to_gerber(x2)}Y{mm_to_gerber(y2)}D01*")

        # Emit vias
        cu_lines.append("D13*")
        for vx, vy, _, _, _ in vias:
            cu_lines.append(f"X{mm_to_gerber(vx)}Y{mm_to_gerber(vy)}D03*")

        # Emit component pads and silkscreen courtyard boxes
        for c in comps:
            for p in c.pads:
                if p.pad_type == "thru_hole" or c.layer == layer_name:
                    ax, ay = abs_pad_xy(c, p)
                    ap = "D15*" if p.w >= 3.0 else "D14*"
                    cu_lines.append(ap)
                    cu_lines.append(f"X{mm_to_gerber(ax)}Y{mm_to_gerber(ay)}D03*")
                    mask_lines.append(ap)
                    mask_lines.append(f"X{mm_to_gerber(ax)}Y{mm_to_gerber(ay)}D03*")
            if c.layer == layer_name:
                hw, hh = c.courtyard_w / 2.0, c.courtyard_h / 2.0
                pts = [
                    (c.x - hw, c.y - hh),
                    (c.x + hw, c.y - hh),
                    (c.x + hw, c.y + hh),
                    (c.x - hw, c.y + hh),
                    (c.x - hw, c.y - hh),
                ]
                silk_lines.append(f"X{mm_to_gerber(pts[0][0])}Y{mm_to_gerber(pts[0][1])}D02*")
                for px, py in pts[1:]:
                    silk_lines.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D01*")

        cu_lines.append("M02*")
        mask_lines.append("M02*")
        silk_lines.append("M02*")

        (GERBER_DIR / f"pocketmeter-dmm.{ext}").write_text("\n".join(cu_lines) + "\n", encoding="utf-8")
        (GERBER_DIR / f"pocketmeter-dmm.{mask_ext}").write_text("\n".join(mask_lines) + "\n", encoding="utf-8")
        (GERBER_DIR / f"pocketmeter-dmm.{silk_ext}").write_text("\n".join(silk_lines) + "\n", encoding="utf-8")

    # Board Outline Gerber (.gko)
    gko = header("Edge.Cuts Board Outline (52.0 x 108.0 mm)") + [
        "%ADD10C,0.100000*%",
        "D10*",
        f"X{mm_to_gerber(0.0)}Y{mm_to_gerber(0.0)}D02*",
        f"X{mm_to_gerber(BOARD_W)}Y{mm_to_gerber(0.0)}D01*",
        f"X{mm_to_gerber(BOARD_W)}Y{mm_to_gerber(BOARD_H)}D01*",
        f"X{mm_to_gerber(0.0)}Y{mm_to_gerber(BOARD_H)}D01*",
        f"X{mm_to_gerber(0.0)}Y{mm_to_gerber(0.0)}D01*",
        "M02*",
    ]
    (GERBER_DIR / "pocketmeter-dmm.gko").write_text("\n".join(gko) + "\n", encoding="utf-8")

    # Excellon Drill File (.drl)
    drills: dict[float, list[tuple[float, float]]] = {}
    for vx, vy, _, d, _ in vias:
        drills.setdefault(round(d, 2), []).append((vx, vy))
    for c in comps:
        for p in c.pads:
            if p.pad_type == "thru_hole" and p.drill > 0:
                drills.setdefault(round(p.drill, 2), []).append(abs_pad_xy(c, p))

    drl = ["M48", "; PocketMeter DMM v1.0 Excellon Drill File", "METRIC,TZ"]
    tool_map: dict[float, int] = {}
    for idx, d in enumerate(sorted(drills.keys()), start=1):
        tool_map[d] = idx
        drl.append(f"T{idx}C{d:.2f}")
    drl.append("%")
    for d in sorted(drills.keys()):
        drl.append(f"T{tool_map[d]}")
        for hx, hy in drills[d]:
            drl.append(f"X{hx:.3f}Y{hy:.3f}")
    drl.append("M30")
    (GERBER_DIR / "pocketmeter-dmm.drl").write_text("\n".join(drl) + "\n", encoding="utf-8")

    # Zip Gerbers for JLCPCB direct upload
    zip_path = FAB_DIR / "pocketmeter-dmm-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(GERBER_DIR.iterdir()):
            if f.is_file():
                zf.write(f, arcname=f.name)


def write_jlc_bom_cpl(comps: list[Component]) -> None:
    FAB_DIR.mkdir(parents=True, exist_ok=True)
    # Group BOM by (value, footprint, lcsc) excluding mounting holes
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if c.ref.startswith("H"):
            continue
        key = (c.value, c.footprint, c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    with (FAB_DIR / "jlc_bom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(refs), fp, lcsc, len(refs)])

    with (FAB_DIR / "jlc_cpl.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if c.ref.startswith("H"):
                continue
            lyr = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{c.y:.3f}mm", lyr, f"{c.rot:.1f}"])


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    FAB_DIR.mkdir(parents=True, exist_ok=True)
    comps = build_components()
    nets = collect_nets(comps)
    segments, vias = generate_routes(comps, nets)
    write_kicad_pro()
    write_kicad_sch(comps)
    write_kicad_pcb(comps, nets, segments, vias)
    write_lib_tables()
    write_gerbers_and_drill(comps, segments, vias)
    write_jlc_bom_cpl(comps)
    print(
        f"Generated PocketMeter DMM KiCad 8 hardware: "
        f"{len(comps)} components, {len(nets)-1} nets, {len(segments)} copper tracks, {len(vias)} vias."
    )


if __name__ == "__main__":
    main()
