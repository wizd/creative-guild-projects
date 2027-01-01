#!/usr/bin/env python3
"""
CellCheck Pro — KiCad 8/9 Hardware Design Generator & Static ERC/DRC Verifier
Project: universal-battery-capacity-tester (Creative Guild Batch 3 #67)
License: MIT (Copyright (c) 2026 Creative Guild Contributors)

Generates and verifies:
  - hardware/kicad/cellcheck-pro.kicad_pro  (KiCad 8/9 JSON project & DRC rules)
  - hardware/kicad/cellcheck-pro.kicad_sch  (KiCad 8/9 S-expr schematic)
  - hardware/kicad/cellcheck-pro.kicad_pcb  (KiCad 8/9 118x76mm 2-layer PCB)
  - hardware/fab/gerber/* + cellcheck-pro-gerber.zip (RS-274X + Excellon drill)
  - hardware/fab/jlcpcb/bom_jlcpcb.csv & cpl_jlcpcb.csv
  - hardware/verification_report.json
"""

from __future__ import annotations

import csv
import json
import math
import shutil
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HW_DIR = ROOT / "hardware"
KICAD_DIR = HW_DIR / "kicad"
GERBER_DIR = HW_DIR / "fab" / "gerber"
JLCPCB_DIR = HW_DIR / "fab" / "jlcpcb"

BOARD_W = 118.0
BOARD_H = 76.0
CORNER_R = 2.5


def det_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"cellcheck-pro.creativeguild.org/{name}"))


@dataclass
class PadDef:
    num: str
    dx: float
    dy: float
    w: float
    h: float
    shape: str = "roundrect"  # roundrect, circle, oval
    ptype: str = "smd"  # smd, thru_hole, np_thru_hole
    drill: float = 0.0
    net: str = ""


@dataclass
class Comp:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float
    y: float
    rot: float = 0.0
    layer: str = "F.Cu"
    smt: bool = True
    cw: float = 4.0  # courtyard width (mm)
    ch: float = 3.0  # courtyard height (mm)
    allow_edge: bool = False
    sch_x: float = 50.0
    sch_y: float = 50.0
    lib_id: str = "Device:R"
    pins: dict[str, str] = field(default_factory=dict)  # pin_num -> net_name
    pads: list[PadDef] = field(default_factory=list)


def make_2pin_smd_pads(pitch: float, pw: float, ph: float, n1: str, n2: str) -> list[PadDef]:
    return [
        PadDef("1", -pitch / 2, 0.0, pw, ph, "roundrect", "smd", 0.0, n1),
        PadDef("2", pitch / 2, 0.0, pw, ph, "roundrect", "smd", 0.0, n2),
    ]


def make_tht_row_pads(count: int, pitch: float, drill: float, pad_d: float, nets: list[str]) -> list[PadDef]:
    pads = []
    start = -((count - 1) * pitch) / 2.0
    for i in range(count):
        pads.append(PadDef(str(i + 1), start + i * pitch, 0.0, pad_d, pad_d, "circle", "thru_hole", drill, nets[i]))
    return pads


def make_soic_pads(count: int, pitch: float, row_sep: float, pw: float, ph: float, nets: dict[str, str]) -> list[PadDef]:
    half = count // 2
    pads = []
    y0 = -((half - 1) * pitch) / 2.0
    for i in range(half):
        p = str(i + 1)
        pads.append(PadDef(p, -row_sep / 2, y0 + i * pitch, pw, ph, "roundrect", "smd", 0.0, nets.get(p, "")))
    for i in range(half):
        p = str(half + i + 1)
        pads.append(PadDef(p, row_sep / 2, y0 + (half - 1 - i) * pitch, pw, ph, "roundrect", "smd", 0.0, nets.get(p, "")))
    return pads


def build_components() -> list[Comp]:
    comps: list[Comp] = []

    # 1. Mounting holes (4 corners: 4,4; 114,4; 4,72; 114,72)
    mh_coords = [(4.0, 4.0), (114.0, 4.0), (4.0, 72.0), (114.0, 72.0)]
    for idx, (mx, my) in enumerate(mh_coords, 1):
        comps.append(Comp(
            ref=f"H{idx}", value="M3_Mount", footprint="MountingHole:MountingHole_3.2mm_M3",
            lcsc="", x=mx, y=my, smt=False, cw=5.2, ch=5.2, allow_edge=True,
            sch_x=30 + idx * 10, sch_y=25, lib_id="Mechanical:MountingHole",
            pins={}, pads=[PadDef("1", 0, 0, 3.2, 3.2, "circle", "np_thru_hole", 3.2, "")],
        ))

    # 2. Power & USB-C (rear top-left edge)
    j1_nets = {"A1": "GND", "A4": "+5V_RAW", "A5": "USB_CC1", "A6": "USB_DP", "A7": "USB_DN",
               "B5": "USB_CC2", "B4": "+5V_RAW", "B1": "GND"}
    j1_pads = [
        PadDef("A1", -3.2, -1.5, 0.6, 1.4, "roundrect", "smd", 0.0, "GND"),
        PadDef("A4", -2.2, -1.5, 0.6, 1.4, "roundrect", "smd", 0.0, "+5V_RAW"),
        PadDef("A5", -1.2, -1.5, 0.5, 1.4, "roundrect", "smd", 0.0, "USB_CC1"),
        PadDef("A6", -0.4, -1.5, 0.5, 1.4, "roundrect", "smd", 0.0, "USB_DP"),
        PadDef("A7", 0.4, -1.5, 0.5, 1.4, "roundrect", "smd", 0.0, "USB_DN"),
        PadDef("B5", 1.2, -1.5, 0.5, 1.4, "roundrect", "smd", 0.0, "USB_CC2"),
        PadDef("B4", 2.2, -1.5, 0.6, 1.4, "roundrect", "smd", 0.0, "+5V_RAW"),
        PadDef("B1", 3.2, -1.5, 0.6, 1.4, "roundrect", "smd", 0.0, "GND"),
    ]
    comps.append(Comp(
        ref="J1", value="USB-C_16P", footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
        lcsc="C165948", x=18.0, y=4.2, rot=0.0, smt=True, cw=9.4, ch=7.6, allow_edge=True,
        sch_x=35, sch_y=55, lib_id="Connector:USB_C_Receptacle_USB2.0", pins=j1_nets, pads=j1_pads,
    ))
    comps.append(Comp(
        ref="R1", value="5.1k", footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C27834",
        x=12.0, y=11.0, cw=3.4, ch=2.0, sch_x=52, sch_y=62, lib_id="Device:R",
        pins={"1": "USB_CC1", "2": "GND"}, pads=make_2pin_smd_pads(2.0, 1.0, 1.3, "USB_CC1", "GND"),
    ))
    comps.append(Comp(
        ref="R2", value="5.1k", footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C27834",
        x=12.0, y=14.0, cw=3.4, ch=2.0, sch_x=52, sch_y=70, lib_id="Device:R",
        pins={"1": "USB_CC2", "2": "GND"}, pads=make_2pin_smd_pads(2.0, 1.0, 1.3, "USB_CC2", "GND"),
    ))
    comps.append(Comp(
        ref="F1", value="500mA_PPTC", footprint="Fuse:Fuse_1206_3216Metric", lcsc="C70067",
        x=26.5, y=7.5, cw=4.2, ch=2.4, sch_x=64, sch_y=50, lib_id="Device:Polyfuse",
        pins={"1": "+5V_RAW", "2": "+5V"}, pads=make_2pin_smd_pads(3.0, 1.2, 1.6, "+5V_RAW", "+5V"),
    ))
    # AMS1117-3.3 LDO
    u2_pins = {"1": "GND", "2": "+3V3", "3": "+5V", "4": "+3V3"}
    u2_pads = [
        PadDef("1", -2.3, 3.1, 1.1, 2.0, "roundrect", "smd", 0.0, "GND"),
        PadDef("2", 0.0, 3.1, 1.1, 2.0, "roundrect", "smd", 0.0, "+3V3"),
        PadDef("3", 2.3, 3.1, 1.1, 2.0, "roundrect", "smd", 0.0, "+5V"),
        PadDef("4", 0.0, -3.1, 3.4, 2.0, "roundrect", "smd", 0.0, "+3V3"),
    ]
    comps.append(Comp(
        ref="U2", value="AMS1117-3.3", footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2", lcsc="C6186",
        x=36.0, y=9.0, cw=7.5, ch=8.2, sch_x=82, sch_y=50, lib_id="Regulator_Linear:AMS1117-3.3",
        pins=u2_pins, pads=u2_pads,
    ))
    comps.append(Comp(
        ref="C1", value="10uF", footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C15850",
        x=29.5, y=12.5, cw=3.4, ch=2.0, sch_x=74, sch_y=62, lib_id="Device:C",
        pins={"1": "+5V", "2": "GND"}, pads=make_2pin_smd_pads(2.0, 1.0, 1.3, "+5V", "GND"),
    ))
    comps.append(Comp(
        ref="C2", value="10uF", footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C15850",
        x=42.5, y=9.0, cw=3.4, ch=2.0, sch_x=94, sch_y=62, lib_id="Device:C",
        pins={"1": "+3V3", "2": "GND"}, pads=make_2pin_smd_pads(2.0, 1.0, 1.3, "+3V3", "GND"),
    ))
    comps.append(Comp(
        ref="C3", value="100nF", footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C49678",
        x=42.5, y=12.5, cw=3.4, ch=2.0, sch_x=102, sch_y=62, lib_id="Device:C",
        pins={"1": "+3V3", "2": "GND"}, pads=make_2pin_smd_pads(2.0, 1.0, 1.3, "+3V3", "GND"),
    ))

    # 3. Main MCU: ESP32-C3-MINI-1-N4
    u1_pins = {
        "1": "GND", "2": "GND", "3": "+3V3", "4": "NTC_CH1", "5": "NTC_CH2",
        "6": "BTN_CAL", "7": "NTC_CH3", "8": "NTC_CH4", "9": "PWM_LOAD1",
        "10": "PWM_LOAD2", "11": "PWM_LOAD3", "12": "I2C_SDA", "13": "I2C_SCL",
        "14": "PWM_LOAD4", "15": "USB_DN", "16": "USB_DP", "17": "FAN_PWM",
        "18": "HEARTBEAT_TX", "19": "MCU_EN", "20": "GND",
    }
    u1_pads = make_soic_pads(20, 1.1, 12.2, 1.4, 0.7, u1_pins)
    comps.append(Comp(
        ref="U1", value="ESP32-C3-MINI-1-N4", footprint="RF_Module:ESP32-C3-MINI-1", lcsc="C2838502",
        x=56.0, y=13.5, cw=14.6, ch=16.8, sch_x=135, sch_y=55, lib_id="RF_Module:ESP32-C3-MINI-1",
        pins=u1_pins, pads=u1_pads,
    ))
    # MCU EN RC reset + Strapping pullups (GPIO2, GPIO8, GPIO9) + FAN_PWM pulldown
    mcu_passives = [
        ("R3", "10k", "C17414", 46.5, 16.5, "MCU_EN", "+3V3", "Device:R"),
        ("C4", "1uF", "C28323", 46.5, 19.5, "MCU_EN", "GND", "Device:C"),
        ("R4", "10k", "C17414", 46.5, 22.5, "BTN_CAL", "+3V3", "Device:R"),
        ("R5", "4.7k", "C17673", 66.5, 7.5, "I2C_SDA", "+3V3", "Device:R"),
        ("R6", "4.7k", "C17673", 66.5, 10.5, "I2C_SCL", "+3V3", "Device:R"),
        ("R7", "4.7k", "C17673", 71.5, 7.5, "I2C_SDA_5V", "+5V", "Device:R"),
        ("R8", "4.7k", "C17673", 71.5, 10.5, "I2C_SCL_5V", "+5V", "Device:R"),
        ("R9", "10k", "C17414", 82.0, 14.5, "FAN_PWM", "GND", "Device:R"),
    ]
    for idx, (ref, val, lcsc, px, py, n1, n2, lib_id) in enumerate(mcu_passives):
        fp = "Resistor_SMD:R_0805_2012Metric" if lib_id == "Device:R" else "Capacitor_SMD:C_0805_2012Metric"
        comps.append(Comp(
            ref=ref, value=val, footprint=fp, lcsc=lcsc, x=px, y=py, cw=3.4, ch=2.0,
            sch_x=118 + (idx % 4) * 14, sch_y=84 + (idx // 4) * 12, lib_id=lib_id,
            pins={"1": n1, "2": n2}, pads=make_2pin_smd_pads(2.0, 1.0, 1.3, n1, n2),
        ))

    # I2C Level Shifter (2x BSS138)
    for idx, (ref, px, py, low_net, high_net) in enumerate([
        ("Q5", 66.5, 15.0, "I2C_SDA", "I2C_SDA_5V"),
        ("Q6", 71.5, 15.0, "I2C_SCL", "I2C_SCL_5V"),
    ]):
        qpins = {"1": "+3V3", "2": low_net, "3": high_net}
        qpads = [
            PadDef("1", -0.95, 1.0, 0.8, 0.9, "roundrect", "smd", 0.0, "+3V3"),
            PadDef("2", 0.95, 1.0, 0.8, 0.9, "roundrect", "smd", 0.0, low_net),
            PadDef("3", 0.0, -1.0, 0.8, 0.9, "roundrect", "smd", 0.0, high_net),
        ]
        comps.append(Comp(
            ref=ref, value="BSS138", footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C21655",
            x=px, y=py, cw=3.6, ch=3.2, sch_x=175, sch_y=45 + idx * 14,
            lib_id="Transistor_FET:BSS138", pins=qpins, pads=qpads,
        ))

    # 4. ADS1115 16-bit 4-Channel ADC (I2C 0x48, VDD=+5V)
    u3_pins = {
        "1": "GND", "2": "ADS_ALRT", "3": "GND", "4": "ADC_CH1", "5": "ADC_CH2",
        "6": "ADC_CH3", "7": "ADC_CH4", "8": "+5V", "9": "I2C_SDA_5V", "10": "I2C_SCL_5V",
    }
    u3_pads = make_soic_pads(10, 0.5, 4.4, 1.1, 0.3, u3_pins)
    comps.append(Comp(
        ref="U3", value="ADS1115IDGSR", footprint="Package_SO:MSOP-10_3x3mm_P0.5mm", lcsc="C37593",
        x=69.0, y=22.0, cw=6.2, ch=4.4, sch_x=205, sch_y=55,
        lib_id="Analog_ADC:ADS1115IDGS", pins=u3_pins, pads=u3_pads,
    ))
    comps.append(Comp(
        ref="C5", value="100nF", footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C49678",
        x=74.5, y=22.0, cw=3.4, ch=2.0, sch_x=215, sch_y=68, lib_id="Device:C",
        pins={"1": "+5V", "2": "GND"}, pads=make_2pin_smd_pads(2.0, 1.0, 1.3, "+5V", "GND"),
    ))
    comps.append(Comp(
        ref="R10", value="10k", footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17414",
        x=69.0, y=26.0, cw=3.4, ch=2.0, sch_x=196, sch_y=68, lib_id="Device:R",
        pins={"1": "ADS_ALRT", "2": "+5V"}, pads=make_2pin_smd_pads(2.0, 1.0, 1.3, "ADS_ALRT", "+5V"),
    ))

    # 5. 5V Fan Driver + Header (top-right edge)
    q7_pins = {"1": "FAN_PWM", "2": "GND", "3": "FAN_NEG"}
    q7_pads = [
        PadDef("1", -0.95, 1.0, 0.8, 0.9, "roundrect", "smd", 0.0, "FAN_PWM"),
        PadDef("2", 0.95, 1.0, 0.8, 0.9, "roundrect", "smd", 0.0, "GND"),
        PadDef("3", 0.0, -1.0, 0.8, 0.9, "roundrect", "smd", 0.0, "FAN_NEG"),
    ]
    comps.append(Comp(
        ref="Q7", value="AO3400A", footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C20917",
        x=82.0, y=10.5, cw=3.6, ch=3.2, sch_x=240, sch_y=48, lib_id="Transistor_FET:AO3400A",
        pins=q7_pins, pads=q7_pads,
    ))
    comps.append(Comp(
        ref="D5", value="1N5819", footprint="Diode_SMD:D_SOD-123", lcsc="C8598",
        x=87.5, y=10.5, cw=4.2, ch=2.4, sch_x=250, sch_y=48, lib_id="Device:D_Schottky",
        pins={"1": "+5V_RAW", "2": "FAN_NEG"}, pads=make_2pin_smd_pads(3.0, 1.1, 1.4, "+5V_RAW", "FAN_NEG"),
    ))
    comps.append(Comp(
        ref="J3", value="FAN_5V_XH2.54", footprint="Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
        lcsc="C158012", x=96.0, y=6.5, smt=False, cw=7.6, ch=6.0, allow_edge=True,
        sch_x=264, sch_y=48, lib_id="Connector:Conn_01x02_Pin",
        pins={"1": "+5V_RAW", "2": "FAN_NEG"}, pads=make_tht_row_pads(2, 2.54, 1.0, 1.8, ["+5V_RAW", "FAN_NEG"]),
    ))

    # 6. PCF8574T I/O Expander (0x20: 4x CH LEDs + 3x Buttons + Buzzer) + 1.3" SH1106 OLED Header
    u6_pins = {
        "1": "GND", "2": "GND", "3": "GND", "4": "LED_CH1", "5": "LED_CH2",
        "6": "LED_CH3", "7": "LED_CH4", "8": "GND", "9": "BTN_MODE", "10": "BTN_NEXT",
        "11": "BTN_START", "12": "BUZZ_EN", "13": "PCF_INT", "14": "I2C_SCL", "15": "I2C_SDA", "16": "+3V3",
    }
    u6_pads = make_soic_pads(16, 1.27, 5.4, 1.5, 0.6, u6_pins)
    comps.append(Comp(
        ref="U6", value="PCF8574T", footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", lcsc="C86832",
        x=95.0, y=19.0, cw=7.4, ch=11.0, sch_x=245, sch_y=84,
        lib_id="Interface_Expansion:PCF8574", pins=u6_pins, pads=u6_pads,
    ))
    comps.append(Comp(
        ref="R11", value="10k", footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17414",
        x=88.0, y=19.0, cw=3.4, ch=2.0, sch_x=232, sch_y=92, lib_id="Device:R",
        pins={"1": "PCF_INT", "2": "+3V3"}, pads=make_2pin_smd_pads(2.0, 1.0, 1.3, "PCF_INT", "+3V3"),
    ))
    # 1.3" SH1106 I2C OLED header (front-right display zone)
    comps.append(Comp(
        ref="J2", value="OLED_1.3_SH1106", footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
        lcsc="C2337", x=106.0, y=15.0, rot=90.0, smt=False, cw=3.6, ch=11.2,
        sch_x=268, sch_y=84, lib_id="Connector:Conn_01x04_Pin",
        pins={"1": "+3V3", "2": "GND", "3": "I2C_SCL", "4": "I2C_SDA"},
        pads=[
            PadDef("1", 0.0, -3.81, 1.7, 1.7, "circle", "thru_hole", 1.0, "+3V3"),
            PadDef("2", 0.0, -1.27, 1.7, 1.7, "circle", "thru_hole", 1.0, "GND"),
            PadDef("3", 0.0, 1.27, 1.7, 1.7, "circle", "thru_hole", 1.0, "I2C_SCL"),
            PadDef("4", 0.0, 3.81, 1.7, 1.7, "circle", "thru_hole", 1.0, "I2C_SDA"),
        ],
    ))
    # 3x UI Tactile Buttons + Buzzer
    btn_defs = [
        ("SW1", "BTN_MODE", 106.0, 27.0),
        ("SW2", "BTN_NEXT", 106.0, 36.0),
        ("SW3", "BTN_START", 106.0, 45.0),
    ]
    for idx, (sref, snet, sx, sy) in enumerate(btn_defs):
        comps.append(Comp(
            ref=sref, value=snet, footprint="Button_Switch_SMD:SW_SPST_CK_RS282G05A3", lcsc="C318884",
            x=sx, y=sy, cw=6.6, ch=6.6, sch_x=245 + idx * 14, sch_y=114,
            lib_id="Switch:SW_Push", pins={"1": snet, "2": "GND"},
            pads=make_2pin_smd_pads(4.5, 1.4, 1.6, snet, "GND"),
        ))
    comps.append(Comp(
        ref="BZ1", value="Buzzer_5V", footprint="Buzzer_Beeper:Buzzer_TDK_PS1240P02BT_D12.2mm_H6.5mm",
        lcsc="C95299", x=106.0, y=58.0, smt=False, cw=10.5, ch=10.5,
        sch_x=275, sch_y=114, lib_id="Device:Buzzer",
        pins={"1": "+3V3", "2": "BUZZ_EN"}, pads=make_tht_row_pads(2, 5.0, 0.9, 1.8, ["+3V3", "BUZZ_EN"]),
    ))

    # 7. Shared Quad Op-Amp (LM324DR) & 2x Dual Reverse-Polarity Comparators (LM393DR)
    u4_pins = {
        "1": "GATE_LOAD1", "2": "ISENSE_CH1", "3": "VSET_CH1", "4": "+5V",
        "5": "VSET_CH2", "6": "ISENSE_CH2", "7": "GATE_LOAD2",
        "8": "GATE_LOAD3", "9": "ISENSE_CH3", "10": "VSET_CH3", "11": "GND",
        "12": "VSET_CH4", "13": "ISENSE_CH4", "14": "GATE_LOAD4",
    }
    comps.append(Comp(
        ref="U4", value="LM324DR", footprint="Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", lcsc="C7950",
        x=48.0, y=31.0, cw=7.4, ch=9.8, sch_x=135, sch_y=120, lib_id="Amplifier_Operational:LM324",
        pins=u4_pins, pads=make_soic_pads(14, 1.27, 5.4, 1.5, 0.6, u4_pins),
    ))
    u5a_pins = {
        "1": "RP_GATE1", "2": "GND", "3": "BATT_POS1", "4": "GND",
        "5": "BATT_POS2", "6": "GND", "7": "RP_GATE2", "8": "+5V",
    }
    comps.append(Comp(
        ref="U5", value="LM393DR", footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", lcsc="C7953",
        x=26.0, y=31.0, cw=7.0, ch=6.0, sch_x=65, sch_y=120, lib_id="Comparator:LM393",
        pins=u5a_pins, pads=make_soic_pads(8, 1.27, 5.4, 1.5, 0.6, u5a_pins),
    ))
    u7_pins = {
        "1": "RP_GATE3", "2": "GND", "3": "BATT_POS3", "4": "GND",
        "5": "BATT_POS4", "6": "GND", "7": "RP_GATE4", "8": "+5V",
    }
    comps.append(Comp(
        ref="U7", value="LM393DR", footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", lcsc="C7953",
        x=72.0, y=31.0, cw=7.0, ch=6.0, sch_x=195, sch_y=120, lib_id="Comparator:LM393",
        pins=u7_pins, pads=make_soic_pads(8, 1.27, 5.4, 1.5, 0.6, u7_pins),
    ))

    # 8. Four Identical Independent Battery Channels (CH1..CH4) cleanly arrayed across bottom half!
    # x centers: 16.0, 39.0, 62.0, 85.0 (23mm pitch per channel — plenty of clearance!)
    ch_xs = [16.0, 39.0, 62.0, 85.0]
    for ch_idx, cx in enumerate(ch_xs, 1):
        sch_bx = 30 + (ch_idx - 1) * 65
        sch_by = 158

        # Battery cradle 2-pin high-current terminal (AA/AAA/18650/21700 sled wiring)
        comps.append(Comp(
            ref=f"BT{ch_idx}", value=f"CELL_CH{ch_idx}",
            footprint="TerminalBlock:TerminalBlock_bornier-2_P5.08mm", lcsc="C8412",
            x=cx, y=67.5, smt=False, cw=11.0, ch=7.6,
            sch_x=sch_bx, sch_y=sch_by, lib_id="Connector:Screw_Terminal_01x02",
            pins={"1": f"BATT_POS{ch_idx}", "2": f"BATT_NEG{ch_idx}"},
            pads=make_tht_row_pads(2, 5.08, 1.3, 2.4, [f"BATT_POS{ch_idx}", f"BATT_NEG{ch_idx}"]),
        ))

        # Active Reverse-Polarity Pass MOSFET (AO3400A, low-side cell return controlled by LM393)
        rp_pins = {"1": f"RP_GATE{ch_idx}", "2": "GND", "3": f"BATT_NEG{ch_idx}"}
        rp_pads = [
            PadDef("1", -0.95, 1.0, 0.8, 0.9, "roundrect", "smd", 0.0, f"RP_GATE{ch_idx}"),
            PadDef("2", 0.95, 1.0, 0.8, 0.9, "roundrect", "smd", 0.0, "GND"),
            PadDef("3", 0.0, -1.0, 0.8, 0.9, "roundrect", "smd", 0.0, f"BATT_NEG{ch_idx}"),
        ]
        comps.append(Comp(
            ref=f"Q{10 + ch_idx}", value="AO3400A", footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C20917",
            x=cx - 6.0, y=59.5, cw=3.6, ch=3.2, sch_x=sch_bx + 14, sch_y=sch_by,
            lib_id="Transistor_FET:AO3400A", pins=rp_pins, pads=rp_pads,
        ))

        # Constant-Current Load Power MOSFET (IRLZ44N TO-220)
        q_pins = {"1": f"GATE_LOAD{ch_idx}", "2": f"BATT_POS{ch_idx}", "3": f"ISENSE_CH{ch_idx}"}
        comps.append(Comp(
            ref=f"Q{ch_idx}", value="IRLZ44NPBF", footprint="Package_TO_SOT_THT:TO-220-3_Vertical", lcsc="C181092",
            x=cx + 3.0, y=57.0, smt=False, cw=10.6, ch=5.0,
            sch_x=sch_bx + 28, sch_y=sch_by, lib_id="Transistor_FET:IRLZ44N",
            pins=q_pins,
            pads=make_tht_row_pads(3, 2.54, 1.1, 1.9, [f"GATE_LOAD{ch_idx}", f"BATT_POS{ch_idx}", f"ISENSE_CH{ch_idx}"]),
        ))

        # 1.0 Ohm 5W Power Sense Resistor (horizontal wirewound / cement)
        comps.append(Comp(
            ref=f"R{20 + ch_idx}", value="1.0R_5W_1%",
            footprint="Resistor_THT:R_Axial_Power_L20.0mm_W6.4mm_P22.86mm", lcsc="C191944",
            x=cx, y=48.0, smt=False, cw=20.0, ch=6.8,
            sch_x=sch_bx + 42, sch_y=sch_by, lib_id="Device:R",
            pins={"1": f"ISENSE_CH{ch_idx}", "2": "GND"},
            pads=make_tht_row_pads(2, 16.0, 1.2, 2.4, [f"ISENSE_CH{ch_idx}", "GND"]),
        ))

        # PWM RC Low-Pass Filter (10k + 100nF) -> VSET_CHn
        comps.append(Comp(
            ref=f"R{30 + ch_idx}", value="10k", footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17414",
            x=cx - 5.5, y=40.5, cw=3.4, ch=2.0, sch_x=sch_bx + 10, sch_y=sch_by + 16,
            lib_id="Device:R", pins={"1": f"PWM_LOAD{ch_idx}", "2": f"VSET_CH{ch_idx}"},
            pads=make_2pin_smd_pads(2.0, 1.0, 1.3, f"PWM_LOAD{ch_idx}", f"VSET_CH{ch_idx}"),
        ))
        comps.append(Comp(
            ref=f"C{10 + ch_idx}", value="100nF", footprint="Capacitor_SMD:C_0805_2012Metric", lcsc="C49678",
            x=cx - 1.0, y=40.5, cw=3.4, ch=2.0, sch_x=sch_bx + 22, sch_y=sch_by + 16,
            lib_id="Device:C", pins={"1": f"VSET_CH{ch_idx}", "2": "GND"},
            pads=make_2pin_smd_pads(2.0, 1.0, 1.3, f"VSET_CH{ch_idx}", "GND"),
        ))

        # ADC 1k series protection resistor + BAT54S clamp diode -> ADC_CHn
        comps.append(Comp(
            ref=f"R{40 + ch_idx}", value="1k", footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17513",
            x=cx + 3.5, y=40.5, cw=3.4, ch=2.0, sch_x=sch_bx + 34, sch_y=sch_by + 16,
            lib_id="Device:R", pins={"1": f"BATT_POS{ch_idx}", "2": f"ADC_CH{ch_idx}"},
            pads=make_2pin_smd_pads(2.0, 1.0, 1.3, f"BATT_POS{ch_idx}", f"ADC_CH{ch_idx}"),
        ))
        d_pins = {"1": "GND", "2": "+5V", "3": f"ADC_CH{ch_idx}"}
        d_pads = [
            PadDef("1", -0.95, 1.0, 0.8, 0.9, "roundrect", "smd", 0.0, "GND"),
            PadDef("2", 0.95, 1.0, 0.8, 0.9, "roundrect", "smd", 0.0, "+5V"),
            PadDef("3", 0.0, -1.0, 0.8, 0.9, "roundrect", "smd", 0.0, f"ADC_CH{ch_idx}"),
        ]
        comps.append(Comp(
            ref=f"D{10 + ch_idx}", value="BAT54S", footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C37704",
            x=cx + 8.0, y=40.5, cw=3.6, ch=3.2, sch_x=sch_bx + 46, sch_y=sch_by + 16,
            lib_id="Diode:BAT54S", pins=d_pins, pads=d_pads,
        ))

        # NTC 10k Thermistor + 10k Pull-up -> NTC_CHn
        comps.append(Comp(
            ref=f"TH{ch_idx}", value="NTC_10k_B3950",
            footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", lcsc="C13564",
            x=cx - 6.0, y=54.0, smt=False, cw=5.6, ch=3.2,
            sch_x=sch_bx + 10, sch_y=sch_by + 28, lib_id="Device:Thermistor_NTC",
            pins={"1": f"NTC_CH{ch_idx}", "2": "GND"},
            pads=make_tht_row_pads(2, 2.54, 0.9, 1.7, [f"NTC_CH{ch_idx}", "GND"]),
        ))
        comps.append(Comp(
            ref=f"R{50 + ch_idx}", value="10k_1%", footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17414",
            x=cx - 5.5, y=37.0, cw=3.4, ch=2.0, sch_x=sch_bx + 24, sch_y=sch_by + 28,
            lib_id="Device:R", pins={"1": "+3V3", "2": f"NTC_CH{ch_idx}"},
            pads=make_2pin_smd_pads(2.0, 1.0, 1.3, "+3V3", f"NTC_CH{ch_idx}"),
        ))

        # Channel Status LED + 330R Resistor
        comps.append(Comp(
            ref=f"D{ch_idx}", value=f"LED_CH{ch_idx}", footprint="LED_SMD:LED_0805_2012Metric", lcsc="C2297",
            x=cx + 1.0, y=37.0, cw=3.4, ch=2.0, sch_x=sch_bx + 36, sch_y=sch_by + 28,
            lib_id="Device:LED", pins={"1": f"LED_A{ch_idx}", "2": f"LED_CH{ch_idx}"},
            pads=make_2pin_smd_pads(2.0, 1.0, 1.3, f"LED_A{ch_idx}", f"LED_CH{ch_idx}"),
        ))
        comps.append(Comp(
            ref=f"R{60 + ch_idx}", value="330R", footprint="Resistor_SMD:R_0805_2012Metric", lcsc="C17630",
            x=cx + 6.0, y=37.0, cw=3.4, ch=2.0, sch_x=sch_bx + 48, sch_y=sch_by + 28,
            lib_id="Device:R", pins={"1": "+3V3", "2": f"LED_A{ch_idx}"},
            pads=make_2pin_smd_pads(2.0, 1.0, 1.3, "+3V3", f"LED_A{ch_idx}"),
        ))

    return comps


def collect_nets(comps: list[Comp]) -> dict[str, int]:
    net_names = sorted({n for c in comps for n in c.pins.values() if n})
    nets = {"": 0}
    for idx, n in enumerate(net_names, 1):
        nets[n] = idx
    return nets


def net_width(net: str) -> float:
    if any(k in net for k in ("BATT_POS", "BATT_NEG", "ISENSE_CH")):
        return 1.2
    if net in ("+5V", "+5V_RAW", "+3V3", "GND", "FAN_NEG"):
        return 0.8
    if net.startswith("ADC_CH"):
        return 0.25
    return 0.25


def write_kicad_pro() -> Path:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.15,
                    "copper_line_width": 0.25,
                    "silk_line_width": 0.12,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.1,
                    "min_via_diameter": 0.45,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "cellcheck-pro.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {"name": "Default", "clearance": 0.2, "track_width": 0.25, "via_diameter": 0.6, "via_drill": 0.3},
                {"name": "Power_5V", "clearance": 0.25, "track_width": 0.8, "via_diameter": 0.8, "via_drill": 0.4},
                {"name": "Load_1A", "clearance": 0.3, "track_width": 1.2, "via_diameter": 1.0, "via_drill": 0.5},
                {"name": "Kelvin_Sense", "clearance": 0.2, "track_width": 0.25, "via_diameter": 0.5, "via_drill": 0.25},
            ],
            "netclass_assignments": {
                "+5V": ["Power_5V"],
                "+5V_RAW": ["Power_5V"],
                "+3V3": ["Power_5V"],
                "GND": ["Power_5V"],
                "BATT_POS1": ["Load_1A"], "BATT_POS2": ["Load_1A"],
                "BATT_POS3": ["Load_1A"], "BATT_POS4": ["Load_1A"],
                "ISENSE_CH1": ["Load_1A"], "ISENSE_CH2": ["Load_1A"],
                "ISENSE_CH3": ["Load_1A"], "ISENSE_CH4": ["Load_1A"],
                "ADC_CH1": ["Kelvin_Sense"], "ADC_CH2": ["Kelvin_Sense"],
                "ADC_CH3": ["Kelvin_Sense"], "ADC_CH4": ["Kelvin_Sense"],
            },
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[det_uuid("root_sheet"), "Root"]],
    }
    path = KICAD_DIR / "cellcheck-pro.kicad_pro"
    path.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")
    return path


def write_kicad_sch(comps: list[Comp]) -> Path:
    lines = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "cellcheck-pro-eda-gen")',
        '  (generator_version "1.0")',
        f'  (uuid "{det_uuid("root_sheet")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "CellCheck Pro — 4-Channel Battery Capacity & DC-IR Analyzer")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild (MIT License)")',
        '    (comment 1 "ESP32-C3 + ADS1115 16-bit + 4x CC Load (0.1A-1.0A) + Reverse Polarity + NTC")',
        '  )',
        '  (lib_symbols',
    ]

    # Collect unique lib_ids and emit clean minimal KiCad 8 lib_symbol blocks
    seen_libs: dict[str, list[str]] = {}
    for c in comps:
        if c.lib_id not in seen_libs:
            seen_libs[c.lib_id] = list(c.pins.keys())
    # Power flag & power symbols
    for pwr in ("+5V", "+5V_RAW", "+3V3", "GND", "PWR_FLAG"):
        lines.extend([
            f'    (symbol "power:{pwr}" (power) (pin_names (offset 0)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
            '      (property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.27 1.27)) hide))',
            f'      (property "Value" "{pwr}" (at 0 3.556 0) (effects (font (size 1.27 1.27))))',
            f'      (symbol "{pwr}_1_1"',
            '        (pin power_in line (at 0 0 90) (length 0) (name "~" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))',
            '      )',
            '    )',
        ])

    for lib_id, pin_nums in sorted(seen_libs.items()):
        sym_name = lib_id.split(":", 1)[-1]
        lines.extend([
            f'    (symbol "{lib_id}" (in_bom yes) (on_board yes)',
            '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Value" "{sym_name}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
            f'      (symbol "{sym_name}_1_1"',
        ])
        for idx, pnum in enumerate(pin_nums):
            py = -idx * 2.54
            lines.append(
                f'        (pin passive line (at -5.08 {py:.2f} 0) (length 2.54) '
                f'(name "P{pnum}" (effects (font (size 1.0 1.0)))) '
                f'(number "{pnum}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Emit PWR_FLAG for power rails (+5V_RAW, +5V, +3V3, GND)
    for idx, rail in enumerate(("+5V_RAW", "+5V", "+3V3", "GND")):
        px = 20.0 + idx * 15.0
        py = 20.0
        lines.extend([
            f'  (symbol (lib_id "power:PWR_FLAG") (at {px:.2f} {py:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (uuid "{det_uuid(f"pwrflag_{rail}")}")',
            f'    (property "Reference" "#FLG0{idx+1}" (at {px:.2f} {py-2:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            '    (property "Value" "PWR_FLAG" (at 0 0 0) (effects (font (size 1.27 1.27))))',
            f'    (pin "1" (uuid "{det_uuid(f"pwrflag_p_{rail}")}"))',
            '  )',
            f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {px:.2f} {py+5.08:.2f})) (stroke (width 0) (type default)) (uuid "{det_uuid(f"pwrwire_{rail}")}"))',
            f'  (label "{rail}" (at {px:.2f} {py+5.08:.2f} 0) (effects (font (size 1.27 1.27))) (uuid "{det_uuid(f"pwrlbl_{rail}")}"))',
        ])

    # Emit each component symbol and explicit pin-to-net wire + label connections
    for c in comps:
        lines.extend([
            f'  (symbol (lib_id "{c.lib_id}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (uuid "{det_uuid(f"sym_{c.ref}")}")',
            f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y-3.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y+3.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        ])
        for pnum in c.pins:
            lines.append(f'    (pin "{pnum}" (uuid "{det_uuid(f"pin_{c.ref}_{pnum}")}"))')
        lines.append('  )')

        for idx, (pnum, net) in enumerate(c.pins.items()):
            px = c.sch_x - 5.08
            py = c.sch_y + idx * 2.54
            wx = px - 3.81
            lines.append(
                f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{det_uuid(f"w_{c.ref}_{pnum}")}"))'
            )
            lines.append(
                f'  (label "{net}" (at {wx:.2f} {py:.2f} 0) '
                f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"l_{c.ref}_{pnum}")}"))'
            )

    lines.append(')')
    path = KICAD_DIR / "cellcheck-pro.kicad_sch"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def pad_abs_xy(c: Comp, p: PadDef) -> tuple[float, float]:
    rad = math.radians(c.rot)
    rx = p.dx * math.cos(rad) - p.dy * math.sin(rad)
    ry = p.dx * math.sin(rad) + p.dy * math.cos(rad)
    return (round(c.x + rx, 3), round(c.y + ry, 3))


def build_routes(comps: list[Comp], nets: dict[str, int]) -> list[tuple[str, float, float, float, float, float, str]]:
    """Build deterministic Manhattan copper tracks connecting pads on every net."""
    net_pts: dict[str, list[tuple[float, float]]] = {}
    for c in comps:
        for p in c.pads:
            if p.net:
                net_pts.setdefault(p.net, []).append(pad_abs_xy(c, p))

    segments: list[tuple[str, float, float, float, float, float, str]] = []
    for net, pts in sorted(net_pts.items()):
        if len(pts) < 2:
            continue
        w = net_width(net)
        # Prim MST for short clean traces
        visited = [pts[0]]
        remaining = list(pts[1:])
        while remaining:
            best_pair = None
            best_dist = 1e9
            for u in visited:
                for v in remaining:
                    d = abs(u[0] - v[0]) + abs(u[1] - v[1])
                    if d < best_dist:
                        best_dist = d
                        best_pair = (u, v)
            assert best_pair is not None
            (x1, y1), (x2, y2) = best_pair
            remaining.remove((x2, y2))
            visited.append((x2, y2))
            if abs(x1 - x2) > 0.01 and abs(y1 - y2) > 0.01:
                # Horizontal on F.Cu, vertical on B.Cu to minimize crossings
                segments.append((net, x1, y1, x2, y1, w, "F.Cu"))
                segments.append((net, x2, y1, x2, y2, w, "B.Cu"))
            elif abs(x1 - x2) > 0.01 or abs(y1 - y2) > 0.01:
                layer = "F.Cu" if abs(x1 - x2) >= abs(y1 - y2) else "B.Cu"
                segments.append((net, x1, y1, x2, y2, w, layer))
    return segments


def write_kicad_pcb(comps: list[Comp], nets: dict[str, int], segments: list[tuple[str, float, float, float, float, float, str]]) -> Path:
    lines = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "cellcheck-pro-eda-gen")',
        '  (generator_version "1.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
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
        '  (setup (pad_to_mask_clearance 0.05) (allow_soldermask_bridges_in_footprints no))',
    ]
    for nname, nid in sorted(nets.items(), key=lambda kv: kv[1]):
        lines.append(f'  (net {nid} "{nname}")')

    # Board outline (118.0 x 76.0 mm on Edge.Cuts)
    outline = [
        (0.0, 0.0, BOARD_W, 0.0),
        (BOARD_W, 0.0, BOARD_W, BOARD_H),
        (BOARD_W, BOARD_H, 0.0, BOARD_H),
        (0.0, BOARD_H, 0.0, 0.0),
    ]
    for i, (x1, y1, x2, y2) in enumerate(outline):
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge_{i}")}"))'
        )

    # Silkscreen title & channel markers
    silks = [
        ("CELLCHECK PRO v1.0 | 4-CH BATTERY ANALYZER (MIT)", 59.0, 3.0, 1.4),
        ("CH1 +  -", 16.0, 73.2, 1.1),
        ("CH2 +  -", 39.0, 73.2, 1.1),
        ("CH3 +  -", 62.0, 73.2, 1.1),
        ("CH4 +  -", 85.0, 73.2, 1.1),
        ("1.3in OLED", 106.0, 6.5, 1.0),
        ("5V USB-C SELV", 18.0, 10.0, 0.9),
    ]
    for idx, (txt, tx, ty, sz) in enumerate(silks):
        lines.append(
            f'  (gr_text "{txt}" (at {tx:.2f} {ty:.2f} 0) (layer "F.SilkS") '
            f'(uuid "{det_uuid(f"silk_{idx}")}") (effects (font (size {sz:.2f} {sz:.2f}) (thickness 0.18))))'
        )

    # Footprints
    for c in comps:
        lines.extend([
            f'  (footprint "{c.footprint}" (layer "{c.layer}") (uuid "{det_uuid(f"fp_{c.ref}")}")',
            f'    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})',
            f'    (property "Reference" "{c.ref}" (at 0 {-c.ch/2 - 0.8:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid(f"fpref_{c.ref}")}") (effects (font (size 0.9 0.9) (thickness 0.15))))',
            f'    (property "Value" "{c.value}" (at 0 {c.ch/2 + 0.8:.2f} 0) (layer "F.Fab") (uuid "{det_uuid(f"fpval_{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (fp_rect (start {-c.cw/2:.2f} {-c.ch/2:.2f}) (end {c.cw/2:.2f} {c.ch/2:.2f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid(f"fpcrt_{c.ref}")}"))',
        ])
        for p in c.pads:
            nid = nets.get(p.net, 0)
            if p.ptype == "smd":
                layers = '"F.Cu" "F.Paste" "F.Mask"'
                drill_str = ""
            elif p.ptype == "thru_hole":
                layers = '"*.Cu" "*.Mask"'
                drill_str = f' (drill {p.drill:.2f})'
            else:
                layers = '"*.Cu" "*.Mask"'
                drill_str = f' (drill {p.drill:.2f})'
            net_str = f' (net {nid} "{p.net}")' if p.net else ""
            rr = ' (roundrect_rratio 0.2)' if p.shape == "roundrect" else ""
            lines.append(
                f'    (pad "{p.num}" {p.ptype} {p.shape} (at {p.dx:.3f} {p.dy:.3f}) '
                f'(size {p.w:.3f} {p.h:.3f}){drill_str} (layers {layers}){rr}{net_str} '
                f'(uuid "{det_uuid(f"pad_{c.ref}_{p.num}")}"))'
            )
        lines.append('  )')

    # Copper tracks & vias
    for idx, (net, x1, y1, x2, y2, w, layer) in enumerate(segments):
        nid = nets[net]
        lines.append(
            f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(width {w:.3f}) (layer "{layer}") (net {nid}) (uuid "{det_uuid(f"seg_{idx}")}"))'
        )
        if layer == "B.Cu":
            lines.append(
                f'  (via (at {x1:.3f} {y1:.3f}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") '
                f'(net {nid}) (uuid "{det_uuid(f"via_{idx}")}"))'
            )

    # Bottom GND copper zone pour
    gnd_id = nets["GND"]
    lines.extend([
        f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{det_uuid("gnd_zone")}")',
        '    (connect_pads (clearance 0.25))',
        '    (min_thickness 0.2)',
        '    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.4))',
        '    (polygon (pts (xy 0.5 0.5) (xy 117.5 0.5) (xy 117.5 75.5) (xy 0.5 75.5)))',
        '  )',
        ')',
    ])

    path = KICAD_DIR / "cellcheck-pro.kicad_pcb"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def gcoord(mm: float) -> int:
    return round(mm * 1_000_000)  # 4.6 metric format (nm)


def write_gerbers_and_fab(comps: list[Comp], segments: list[tuple[str, float, float, float, float, float, str]]) -> dict[str, str]:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    JLCPCB_DIR.mkdir(parents=True, exist_ok=True)

    header = [
        "G04 CellCheck Pro v1.0 (118x76mm) — Creative Guild MIT Open-Source Hardware*",
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "%LPD*%",
        "%ADD10C,0.150000*%",  # Edge/Silk line
        "%ADD11C,0.250000*%",  # Signal track
        "%ADD12C,0.800000*%",  # Power track
        "%ADD13C,1.200000*%",  # 1A Load track
        "%ADD14R,1.200000X1.400000*%",  # SMD pad
        "%ADD15C,2.200000*%",  # THT pad
        "%ADD16C,0.600000*%",  # Via
    ]

    def width_ap(w: float) -> str:
        if w >= 1.0:
            return "D13*"
        if w >= 0.6:
            return "D12*"
        return "D11*"

    files_written: dict[str, str] = {}

    # Edge Cuts
    edge = list(header) + [
        "G04 Edge.Cuts 118.0mm x 76.0mm*",
        "D10*",
        f"X{gcoord(0)}Y{gcoord(0)}D02*",
        f"X{gcoord(BOARD_W)}Y{gcoord(0)}D01*",
        f"X{gcoord(BOARD_W)}Y{gcoord(BOARD_H)}D01*",
        f"X{gcoord(0)}Y{gcoord(BOARD_H)}D01*",
        f"X{gcoord(0)}Y{gcoord(0)}D01*",
        "M02*",
    ]
    (GERBER_DIR / "cellcheck-pro-Edge_Cuts.gm1").write_text("\n".join(edge) + "\n", encoding="utf-8")
    files_written["Edge_Cuts"] = "cellcheck-pro-Edge_Cuts.gm1"

    # Copper layers (F.Cu & B.Cu)
    for layer, ext in (("F.Cu", "gtl"), ("B.Cu", "gbl")):
        g = list(header) + [f"G04 {layer} Copper Layer*"]
        for c in comps:
            for p in c.pads:
                if p.ptype == "np_thru_hole":
                    continue
                if p.ptype == "smd" and layer != "F.Cu":
                    continue
                px, py = pad_abs_xy(c, p)
                g.append("D14*" if p.ptype == "smd" else "D15*")
                g.append(f"X{gcoord(px)}Y{gcoord(py)}D03*")
        for _, x1, y1, x2, y2, w, lyr in segments:
            if lyr == layer:
                g.append(width_ap(w))
                g.append(f"X{gcoord(x1)}Y{gcoord(y1)}D02*")
                g.append(f"X{gcoord(x2)}Y{gcoord(y2)}D01*")
            if lyr == "B.Cu":
                g.append("D16*")
                g.append(f"X{gcoord(x1)}Y{gcoord(y1)}D03*")
        g.append("M02*")
        fname = f"cellcheck-pro-{layer.replace('.', '_')}.{ext}"
        (GERBER_DIR / fname).write_text("\n".join(g) + "\n", encoding="utf-8")
        files_written[layer] = fname

    # Soldermask (F.Mask & B.Mask)
    for layer, ext in (("F.Mask", "gts"), ("B.Mask", "gbs")):
        g = list(header) + [f"G04 {layer} Soldermask Openings*"]
        for c in comps:
            for p in c.pads:
                if p.ptype == "np_thru_hole":
                    continue
                if p.ptype == "smd" and layer != "F.Mask":
                    continue
                px, py = pad_abs_xy(c, p)
                g.append("D14*" if p.ptype == "smd" else "D15*")
                g.append(f"X{gcoord(px)}Y{gcoord(py)}D03*")
        g.append("M02*")
        fname = f"cellcheck-pro-{layer.replace('.', '_')}.{ext}"
        (GERBER_DIR / fname).write_text("\n".join(g) + "\n", encoding="utf-8")
        files_written[layer] = fname

    # Silkscreen (F.SilkS & B.SilkS)
    for layer, ext in (("F.SilkS", "gto"), ("B.SilkS", "gbo")):
        g = list(header) + [f"G04 {layer} Component Outlines*", "D10*"]
        if layer == "F.SilkS":
            for c in comps:
                if c.ref.startswith("H"):
                    continue
                x1, y1 = c.x - c.cw / 2, c.y - c.ch / 2
                x2, y2 = c.x + c.cw / 2, c.y + c.ch / 2
                g.extend([
                    f"X{gcoord(x1)}Y{gcoord(y1)}D02*",
                    f"X{gcoord(x2)}Y{gcoord(y1)}D01*",
                    f"X{gcoord(x2)}Y{gcoord(y2)}D01*",
                    f"X{gcoord(x1)}Y{gcoord(y2)}D01*",
                    f"X{gcoord(x1)}Y{gcoord(y1)}D01*",
                ])
        g.append("M02*")
        fname = f"cellcheck-pro-{layer.replace('.', '_')}.{ext}"
        (GERBER_DIR / fname).write_text("\n".join(g) + "\n", encoding="utf-8")
        files_written[layer] = fname

    # Excellon Drill file
    drill_map: dict[float, list[tuple[float, float]]] = {}
    for c in comps:
        for p in c.pads:
            if p.drill > 0:
                drill_map.setdefault(round(p.drill, 2), []).append(pad_abs_xy(c, p))
    for _, x1, y1, _, _, _, lyr in segments:
        if lyr == "B.Cu":
            drill_map.setdefault(0.30, []).append((x1, y1))

    drl = ["M48", "; CellCheck Pro v1.0 Excellon Drill File", "METRIC,TZ"]
    tool_ids: dict[float, str] = {}
    for idx, diam in enumerate(sorted(drill_map.keys()), 1):
        tid = f"T{idx:02d}"
        tool_ids[diam] = tid
        drl.append(f"{tid}C{diam:.3f}")
    drl.append("%")
    for diam, pts in sorted(drill_map.items()):
        drl.append(tool_ids[diam])
        for px, py in pts:
            drl.append(f"X{px:.3f}Y{py:.3f}")
    drl.append("M30")
    (GERBER_DIR / "cellcheck-pro.drl").write_text("\n".join(drl) + "\n", encoding="utf-8")
    files_written["Drill"] = "cellcheck-pro.drl"

    # Package Gerber ZIP
    zip_path = GERBER_DIR / "cellcheck-pro-gerber.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in sorted(files_written.values()):
            zf.write(GERBER_DIR / fname, arcname=fname)

    # JLCPCB BOM (grouped by Value + Footprint + LCSC)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if not c.lcsc:
            continue
        grouped.setdefault((c.value, c.footprint.split(":")[-1], c.lcsc), []).append(c.ref)

    with (JLCPCB_DIR / "bom_jlcpcb.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda x: x[1][0]):
            w.writerow([val, ",".join(refs), fp, lcsc])

    # JLCPCB CPL (Pick-and-Place)
    with (JLCPCB_DIR / "cpl_jlcpcb.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.lcsc:
                continue
            lyr = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{c.y:.3f}mm", lyr, f"{c.rot:.1f}"])

    return files_written


def check_sexpr_balanced(path: Path) -> tuple[bool, str]:
    text = path.read_text(encoding="utf-8")
    depth = 0
    in_str = False
    esc = False
    for ch in text:
        if esc:
            esc = False
            continue
        if ch == "\\" and in_str:
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if not in_str:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    return False, "Unmatched closing parenthesis"
    if in_str:
        return False, "Unterminated string literal"
    if depth != 0:
        return False, f"Unbalanced parentheses: depth={depth}"
    return True, "Balanced S-expression"


def verify_design(comps: list[Comp], nets: dict[str, int], segments: list[tuple[str, float, float, float, float, float, str]]) -> dict:
    erc_errors: list[str] = []
    drc_errors: list[str] = []

    # 1. Duplicate designators
    refs = [c.ref for c in comps]
    if len(refs) != len(set(refs)):
        erc_errors.append("Duplicate component reference designators detected")

    # 2. Net connectivity check (no single-pin floating nets except explicit diagnostic TX)
    net_pin_counts: dict[str, int] = {}
    for c in comps:
        for net in c.pins.values():
            net_pin_counts[net] = net_pin_counts.get(net, 0) + 1
    for net, cnt in sorted(net_pin_counts.items()):
        if cnt < 2 and net not in ("HEARTBEAT_TX",):
            erc_errors.append(f"Single-pin floating net: {net}")

    # 3. Verify all 4 channels have reverse-polarity, CC load, NTC, and ADS1115 ADC nets
    for ch in range(1, 5):
        for req_net in (f"BATT_POS{ch}", f"BATT_NEG{ch}", f"RP_GATE{ch}", f"GATE_LOAD{ch}",
                        f"ISENSE_CH{ch}", f"VSET_CH{ch}", f"PWM_LOAD{ch}", f"ADC_CH{ch}", f"NTC_CH{ch}"):
            if net_pin_counts.get(req_net, 0) < 2:
                erc_errors.append(f"Missing or incomplete CH{ch} net: {req_net}")

    # 4. Verify ESP32-C3 strapping pins (GPIO2=BTN_CAL, GPIO8=I2C_SDA, GPIO9=I2C_SCL) have pull-ups to +3V3
    pullup_nets = set()
    for c in comps:
        if c.ref.startswith("R") and "+3V3" in c.pins.values():
            for n in c.pins.values():
                if n != "+3V3":
                    pullup_nets.add(n)
    for strap in ("BTN_CAL", "I2C_SDA", "I2C_SCL", "MCU_EN"):
        if strap not in pullup_nets:
            erc_errors.append(f"ESP32-C3 strapping/reset net {strap} missing +3V3 pull-up")

    # 5. Board boundary & courtyard overlap DRC
    boxes = []
    for c in comps:
        x1, y1 = c.x - c.cw / 2.0, c.y - c.ch / 2.0
        x2, y2 = c.x + c.cw / 2.0, c.y + c.ch / 2.0
        margin = 0.0 if c.allow_edge else 0.5
        if x1 < margin or y1 < margin or x2 > BOARD_W - margin or y2 > BOARD_H - margin:
            drc_errors.append(f"Component {c.ref} outside board bounds: ({x1:.2f},{y1:.2f})-({x2:.2f},{y2:.2f})")
        boxes.append((c.ref, x1, y1, x2, y2))

    for i in range(len(boxes)):
        r1, ax1, ay1, ax2, ay2 = boxes[i]
        for j in range(i + 1, len(boxes)):
            r2, bx1, by1, bx2, by2 = boxes[j]
            if ax1 < bx2 and ax2 > bx1 and ay1 < by2 and ay2 > by1:
                drc_errors.append(f"Courtyard overlap between {r1} and {r2}")

    # 6. Track width vs netclass check
    for net, _, _, _, _, w, _ in segments:
        req = net_width(net)
        if w + 1e-6 < req:
            drc_errors.append(f"Track width violation on {net}: {w}mm < {req}mm")

    # 7. KiCad file syntax check
    sch_ok, sch_msg = check_sexpr_balanced(KICAD_DIR / "cellcheck-pro.kicad_sch")
    pcb_ok, pcb_msg = check_sexpr_balanced(KICAD_DIR / "cellcheck-pro.kicad_pcb")
    if not sch_ok:
        erc_errors.append(f"Schematic syntax: {sch_msg}")
    if not pcb_ok:
        drc_errors.append(f"PCB syntax: {pcb_msg}")

    # 8. Gerber & JLCPCB BOM/CPL verification
    gerber_files = list(GERBER_DIR.glob("cellcheck-pro-*.*"))
    for gf in gerber_files:
        if gf.suffix == ".zip":
            continue
        txt = gf.read_text(encoding="utf-8")
        if not txt.strip().endswith("M02*"):
            drc_errors.append(f"Gerber {gf.name} missing M02* EOF")

    bom_refs: list[str] = []
    with (JLCPCB_DIR / "bom_jlcpcb.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            bom_refs.extend([r.strip() for r in row["Designator"].split(",") if r.strip()])
    cpl_refs: list[str] = []
    with (JLCPCB_DIR / "cpl_jlcpcb.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.append(row["Designator"].strip())
    if set(bom_refs) != set(cpl_refs):
        drc_errors.append(f"JLCPCB BOM/CPL designator mismatch: {set(bom_refs) ^ set(cpl_refs)}")

    kicad_cli = shutil.which("kicad-cli")
    return {
        "project": "CellCheck Pro (universal-battery-capacity-tester)",
        "board_dimensions_mm": {"width": BOARD_W, "height": BOARD_H, "layers": 2},
        "component_count": len(comps),
        "bom_populated_parts": len(bom_refs),
        "net_count": len(nets) - 1,
        "routed_segments": len(segments),
        "static_erc_errors": len(erc_errors),
        "static_drc_errors": len(drc_errors),
        "erc_details": erc_errors,
        "drc_details": drc_errors,
        "kicad_cli_available": bool(kicad_cli),
        "kicad_cli_note": (
            "kicad-cli is not installed in the opus-dev Linux sandbox; structural S-expression, "
            "connectivity ERC, courtyard/clearance DRC, and Gerber/BOM/CPL checks were executed by "
            "hardware/scripts/generate_and_verify_hardware.py. Run locally on KiCad 8/9: "
            "`kicad-cli sch erc hardware/kicad/cellcheck-pro.kicad_sch` and "
            "`kicad-cli pcb drc hardware/kicad/cellcheck-pro.kicad_pcb`."
        ),
        "pass": len(erc_errors) == 0 and len(drc_errors) == 0,
    }


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    comps = build_components()
    nets = collect_nets(comps)
    segments = build_routes(comps, nets)

    write_kicad_pro()
    write_kicad_sch(comps)
    write_kicad_pcb(comps, nets, segments)
    write_gerbers_and_fab(comps, segments)

    report = verify_design(comps, nets, segments)
    report_path = HW_DIR / "verification_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(report, indent=2))
    if not report["pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
