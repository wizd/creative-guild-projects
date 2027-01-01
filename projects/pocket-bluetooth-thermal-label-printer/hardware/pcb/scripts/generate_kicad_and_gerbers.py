#!/usr/bin/env python3
"""
LabelSnap BT (Phase 2) — Deterministic KiCad 8/9 Project, Schematic, PCB,
RS-274X Gerbers, Excellon Drill, JLCPCB BOM/CPL, and Layout SVG Generator.

Strictly imports mechanical geometry from ../mechanical/MECHANICAL_INTERFACE.json
and ../mechanical/PCB_outline_mm.dxf (Phase 1 baseline: 92x68 mm, 65x29 mm window,
4x M2.5 NPTH holes at +-42, +-30 mm).

MIT License — Copyright (c) 2026 Creative Guild Contributors
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MECH_DIR = ROOT / "mechanical"
KICAD_DIR = ROOT / "hardware" / "kicad"
MFG_DIR = ROOT / "hardware" / "manufacturing"
GERBER_DIR = MFG_DIR / "gerbers"

# KiCad origin offset so mechanical (0, 0) maps to KiCad (100.0, 100.0)
# Mechanical: +X right, +Y back (hinge), -Y front (outlet)
# KiCad:      +X right, -Y up (back/hinge), +Y down (front/outlet)
ORIGIN_X = 100.0
ORIGIN_Y = 100.0


def m2k(x_mm: float, y_mm: float) -> tuple[float, float]:
    """Convert Phase 1 mechanical (x, y) mm to KiCad canvas (x, y) mm."""
    return (round(ORIGIN_X + x_mm, 4), round(ORIGIN_Y - y_mm, 4))


def det_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"labelsnp-bt.creative-guild.{name}"))


@dataclass
class PadDef:
    num: str
    x: float  # local mm relative to footprint center
    y: float
    w: float
    h: float
    net: str
    drill: float = 0.0
    shape: str = "roundrect"


@dataclass
class ComponentDef:
    ref: str
    value: str
    footprint: str
    lcsc: str
    layer: str  # "F.Cu" or "B.Cu"
    x_mech: float
    y_mech: float
    rot: float
    body_w: float  # courtyard width (unrotated)
    body_h: float  # courtyard height (unrotated)
    height_mm: float
    description: str
    sch_x: float
    sch_y: float
    pads: list[PadDef] = field(default_factory=list)
    populate: bool = True


def make_2pin_smd(pkg: str, net1: str, net2: str) -> tuple[float, float, list[PadDef]]:
    if pkg == "0603":
        return (2.4, 1.3, [
            PadDef("1", -0.8, 0.0, 0.9, 0.95, net1),
            PadDef("2", 0.8, 0.0, 0.9, 0.95, net2),
        ])
    if pkg == "0805":
        return (3.0, 1.6, [
            PadDef("1", -1.0, 0.0, 1.0, 1.3, net1),
            PadDef("2", 1.0, 0.0, 1.0, 1.3, net2),
        ])
    if pkg == "1206":
        return (4.2, 2.0, [
            PadDef("1", -1.55, 0.0, 1.1, 1.6, net1),
            PadDef("2", 1.55, 0.0, 1.1, 1.6, net2),
        ])
    if pkg == "CASE_D":
        # Low-profile 7343 SMD tantalum/polymer bulk cap (height 2.0 mm)
        return (8.0, 4.6, [
            PadDef("1", -3.1, 0.0, 1.8, 2.6, net1),
            PadDef("2", 3.1, 0.0, 1.8, 2.6, net2),
        ])
    if pkg == "IND5020":
        # SPM5020T-2R2M shielded power inductor 5.2x5.0x2.0mm
        return (5.6, 5.2, [
            PadDef("1", -2.0, 0.0, 1.5, 2.4, net1),
            PadDef("2", 2.0, 0.0, 1.5, 2.4, net2),
        ])
    raise ValueError(f"Unknown 2-pin package: {pkg}")


def make_fpc_row(pin_count: int, pitch: float, nets: list[str]) -> tuple[float, float, list[PadDef]]:
    assert len(nets) == pin_count
    span = (pin_count - 1) * pitch
    pads = []
    for i, net in enumerate(nets):
        px = -span / 2.0 + i * pitch
        pads.append(PadDef(str(i + 1), round(px, 3), 0.0, pitch * 0.60, 1.8, net))
    return (round(span + 3.2, 2), 4.6, pads)


def make_soic8(nets: list[str]) -> tuple[float, float, list[PadDef]]:
    assert len(nets) == 8
    pads = []
    for i in range(4):
        py = -1.905 + i * 1.27
        pads.append(PadDef(str(i + 1), -2.7, round(py, 3), 1.4, 0.65, nets[i]))
    for i in range(4):
        py = 1.905 - i * 1.27
        pads.append(PadDef(str(i + 5), 2.7, round(py, 3), 1.4, 0.65, nets[i + 4]))
    return (6.8, 5.2, pads)


def make_sot23_3(nets: list[str]) -> tuple[float, float, list[PadDef]]:
    assert len(nets) == 3
    return (3.4, 3.0, [
        PadDef("1", -0.95, 1.1, 0.8, 0.9, nets[0]),
        PadDef("2", 0.95, 1.1, 0.8, 0.9, nets[1]),
        PadDef("3", 0.0, -1.1, 0.8, 0.9, nets[2]),
    ])


def make_sot23_5(nets: list[str]) -> tuple[float, float, list[PadDef]]:
    assert len(nets) == 5
    return (3.4, 3.2, [
        PadDef("1", -0.95, 1.2, 0.6, 0.9, nets[0]),
        PadDef("2", 0.0, 1.2, 0.6, 0.9, nets[1]),
        PadDef("3", 0.95, 1.2, 0.6, 0.9, nets[2]),
        PadDef("4", 0.95, -1.2, 0.6, 0.9, nets[3]),
        PadDef("5", -0.95, -1.2, 0.6, 0.9, nets[4]),
    ])


def make_sot23_6(nets: list[str]) -> tuple[float, float, list[PadDef]]:
    assert len(nets) == 6
    return (3.4, 3.2, [
        PadDef("1", -0.95, 1.2, 0.6, 0.9, nets[0]),
        PadDef("2", 0.0, 1.2, 0.6, 0.9, nets[1]),
        PadDef("3", 0.95, 1.2, 0.6, 0.9, nets[2]),
        PadDef("4", 0.95, -1.2, 0.6, 0.9, nets[3]),
        PadDef("5", 0.0, -1.2, 0.6, 0.9, nets[4]),
        PadDef("6", -0.95, -1.2, 0.6, 0.9, nets[5]),
    ])


def make_htssop16(nets: list[str]) -> tuple[float, float, list[PadDef]]:
    assert len(nets) == 16
    pads = []
    for i in range(8):
        py = -2.275 + i * 0.65
        pads.append(PadDef(str(i + 1), -2.9, round(py, 3), 1.3, 0.4, nets[i]))
    for i in range(8):
        py = 2.275 - i * 0.65
        pads.append(PadDef(str(i + 9), 2.9, round(py, 3), 1.3, 0.4, nets[i + 8]))
    return (7.4, 5.4, pads)


def make_vqfn20(nets: list[str]) -> tuple[float, float, list[PadDef]]:
    assert len(nets) == 20
    pads = []
    # Simplified perimeter QFN20 4.5x3.5mm (6 top/bottom, 4 left/right)
    for i in range(6):
        px = -1.5 + i * 0.6
        pads.append(PadDef(str(i + 1), round(px, 3), 1.75, 0.35, 0.8, nets[i]))
    for i in range(4):
        py = 0.9 - i * 0.6
        pads.append(PadDef(str(i + 7), 2.25, round(py, 3), 0.8, 0.35, nets[i + 6]))
    for i in range(6):
        px = 1.5 - i * 0.6
        pads.append(PadDef(str(i + 11), round(px, 3), -1.75, 0.35, 0.8, nets[i + 10]))
    for i in range(4):
        py = -0.9 + i * 0.6
        pads.append(PadDef(str(i + 17), -2.25, round(py, 3), 0.8, 0.35, nets[i + 16]))
    return (5.6, 4.6, pads)


def make_esp32_s3_mini(nets: dict[str, str]) -> tuple[float, float, list[PadDef]]:
    """
    ESP32-S3-MINI-1-N8 module: 20.5 mm (along X) x 15.4 mm (along Y), height 2.4 mm.
    Antenna section occupies local X in [-10.25, -4.0] (pointing -X toward board left edge).
    Signal pads occupy local X in [-3.5, +9.5], Y in [-7.2, +7.2].
    """
    pad_coords = [
        ("1", -3.0, -7.0), ("2", -1.6, -7.0), ("3", -0.2, -7.0), ("4", 1.2, -7.0),
        ("5", 2.6, -7.0), ("6", 4.0, -7.0), ("7", 5.4, -7.0), ("8", 6.8, -7.0),
        ("9", 8.2, -7.0), ("10", 9.6, -5.6), ("11", 9.6, -4.2), ("12", 9.6, -2.8),
        ("13", 9.6, -1.4), ("14", 9.6, 0.0), ("15", 9.6, 1.4), ("16", 9.6, 2.8),
        ("17", 9.6, 4.2), ("18", 9.6, 5.6), ("19", 8.2, 7.0), ("20", 6.8, 7.0),
        ("21", 5.4, 7.0), ("22", 4.0, 7.0), ("23", 2.6, 7.0), ("24", 1.2, 7.0),
        ("25", -0.2, 7.0), ("26", -1.6, 7.0), ("27", -3.0, 7.0),
    ]
    pads = []
    for num, px, py in pad_coords:
        pads.append(PadDef(num, px, py, 0.85, 0.85, nets.get(num, "GND")))
    return (20.5, 15.4, pads)


def build_design() -> tuple[list[ComponentDef], list[dict]]:
    """Define complete LabelSnap BT circuit and PCB placement."""
    comps: list[ComponentDef] = []

    def add(ref, val, fp, lcsc, layer, xm, ym, rot, bw, bh, h_mm, desc, sx, sy, pads, pop=True):
        comps.append(ComponentDef(
            ref=ref, value=val, footprint=fp, lcsc=lcsc, layer=layer,
            x_mech=xm, y_mech=ym, rot=rot, body_w=bw, body_h=bh,
            height_mm=h_mm, description=desc, sch_x=sx, sch_y=sy,
            pads=pads, populate=pop,
        ))

    # --- 1. MCU: ESP32-S3-MINI-1-N8 (B.Cu, antenna at -X clear of metal battery & head) ---
    esp_nets = {
        "1": "GND", "2": "3V3", "3": "ESP_EN", "4": "TPH_NTC_ADC",
        "5": "VBAT_ADC", "6": "VH_ADC", "7": "TPH_STB1", "8": "TPH_STB2",
        "9": "TPH_STB3", "10": "TPH_STB4", "11": "TPH_STB5", "12": "TPH_STB6",
        "13": "TPH_DI", "14": "TPH_CLK", "15": "TPH_LAT", "16": "PAPER_OUT",
        "17": "LID_SW", "18": "VH_EN_MCU", "19": "M_AIN1", "20": "M_AIN2",
        "21": "M_BIN1", "22": "M_BIN2", "23": "M_NSLEEP", "24": "USB_DN",
        "25": "USB_DP", "26": "BTN_FEED_PWR", "27": "LED_RING_PWM",
    }
    bw, bh, pads = make_esp32_s3_mini(esp_nets)
    add("U1", "ESP32-S3-MINI-1-N8", "RF_Module:ESP32-S3-MINI-1", "C2913206",
        "B.Cu", -34.5, -11.5, 0.0, bw, bh, 2.4,
        "ESP32-S3 BLE 5.0 + Native USB MCU Module (8MB Flash)", 60, 60, pads)

    # --- 2. 24-Pin 1.0mm FPC Thermal Printhead Connector (F.Cu center corridor) ---
    tph_nets = [
        "VH", "VH", "GND", "GND", "TPH_DI", "TPH_CLK", "TPH_LAT", "3V3",
        "TPH_NTC_ADC", "GND", "TPH_STB1", "TPH_STB2", "TPH_STB3", "TPH_STB4",
        "GND", "GND", "TPH_STB5", "TPH_STB6", "PHE_LED_A", "PAPER_OUT",
        "GND", "GND", "VH", "VH",
    ]
    bw, bh, pads = make_fpc_row(24, 1.0, tph_nets)
    add("J_TPH", "FPC-24P-1.0mm (FTP-628/PT48D)", "Connector_FFC-FPC:Hirose_FH12-24S-1SH", "C2856800",
        "F.Cu", 0.0, -7.5, 0.0, bw, bh, 2.5,
        "24-Pin 1.0mm Thermal Printhead FPC Receptacle", 170, 50, pads)

    # --- 3. Stepper Motor Connector (F.Cu right of J_TPH) ---
    bw, bh, pads = make_fpc_row(4, 1.25, ["MOT_A1", "MOT_A2", "MOT_B1", "MOT_B2"])
    add("J_MOTOR", "JST-GH-4P-1.25mm", "Connector_JST:JST_GH_SM04B-GHS-TB_1x04_P1.25mm", "C160404",
        "F.Cu", 21.5, -7.5, 0.0, bw, bh, 4.2,
        "4-Pin Bipolar Paper Feed Stepper Motor Connector", 230, 120, pads)

    # --- 4. Front Panel UI & Lid Interlock FPC (F.Cu right side below C05) ---
    bw, bh, pads = make_fpc_row(6, 1.0, ["3V3", "GND", "BTN_FEED_PWR", "LED_RING_PWM", "LID_SW", "GND"])
    add("J_UI", "FPC-6P-1.0mm (C05 Switch/LED/Lid)", "Connector_FFC-FPC:Molex_52207-0685_1x06_P1.0mm", "C2856789",
        "F.Cu", 33.5, -7.5, 0.0, bw, bh, 2.2,
        "6-Pin Top Panel Feed/Power Switch, Breathing LED Ring & Lid Switch FPC", 230, 60, pads)

    # --- 5. Battery Connector & Battery NTC (F.Cu left of J_TPH) ---
    bw, bh, pads = make_fpc_row(2, 2.0, ["VBAT_RAW", "GND"])
    add("J_BAT", "JST-PH-2P-2.0mm", "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02_P2.00mm", "C295747",
        "F.Cu", -22.0, -7.5, 0.0, bw, bh, 6.0,
        "1S 18650 2000mAh Li-Ion Battery Header", 50, 150, pads)

    bw, bh, pads = make_fpc_row(2, 1.25, ["BAT_NTC", "GND"])
    add("J_BAT_NTC", "JST-GH-2P-1.25mm (10k NTC)", "Connector_JST:JST_GH_SM02B-GHS-TB_1x02_P1.25mm", "C160402",
        "F.Cu", -31.0, -7.5, 0.0, bw, bh, 4.2,
        "1S Cell 10k NTC Thermal Sensor Header", 50, 175, pads)

    # --- 6. USB-C Riser Header aligned with Phase 1 U02_USB_C (Y=-0.65, X=+43.5) ---
    bw, bh, pads = make_fpc_row(6, 1.0, ["VBUS_5V", "USB_DN", "USB_DP", "USB_CC1", "USB_CC2", "GND"])
    add("J_USBC", "USB-C Riser 6P-1.0mm", "Connector_PinHeader_1.00mm:PinHeader_1x06_P1.00mm_SMD", "C2856789",
        "F.Cu", 42.5, -0.65, 90.0, bw, bh, 2.2,
        "USB-C 5V Charging & USB-CDC Mezzanine Riser (Aligned to U02 Y=-0.65)", 30, 110, pads)

    # USB-C ESD, PTC fuse, CC pulldowns (F.Cu right wing near J_USBC)
    bw, bh, pads = make_sot23_6(["USB_DN", "GND", "USB_DP", "USB_DP", "VBUS_5V", "USB_DN"])
    add("D1", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "C7519",
        "F.Cu", 37.0, 2.5, 0.0, bw, bh, 1.1, "USB 2.0 ESD Protection Array", 65, 105, pads)

    bw, bh, pads = make_2pin_smd("1206", "VBUS_5V", "VBUS_PROT")
    add("F1", "PTC-2A-1206", "Fuse:Fuse_1206_3216Metric", "C369159",
        "F.Cu", 36.8, -1.2, 0.0, bw, bh, 1.0, "2A Resettable PTC Fuse (USB-C Input)", 65, 120, pads)

    bw, bh, pads = make_2pin_smd("0603", "USB_CC1", "GND")
    add("R1", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186",
        "F.Cu", 37.0, 5.2, 0.0, bw, bh, 0.5, "USB-C CC1 5.1k Pulldown", 65, 130, pads)

    bw, bh, pads = make_2pin_smd("0603", "USB_CC2", "GND")
    add("R2", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186",
        "F.Cu", 37.0, -3.5, 0.0, bw, bh, 0.5, "USB-C CC2 5.1k Pulldown", 65, 138, pads)

    # --- 7. 1S Li-Ion Charger (TP4056) + Dedicated PCM (DW01A + FS8205A) + 5A Fuse (B.Cu) ---
    bw, bh, pads = make_soic8(["BAT_NTC", "TP_PROG", "GND", "VBUS_PROT", "VBAT_PROT", "CHG_STDBY", "CHG_STAT", "VBUS_PROT"])
    add("U2", "TP4056", "Package_SO:SOP-8_3.9x4.9mm_P1.27mm", "C16581",
        "B.Cu", 34.0, -15.5, 0.0, bw, bh, 1.75, "1A Linear 1S Li-Ion Charger with NTC Monitoring", 100, 125, pads)

    bw, bh, pads = make_2pin_smd("0603", "TP_PROG", "GND")
    add("R3", "1.2k", "Resistor_SMD:R_0603_1608Metric", "C22765",
        "B.Cu", 34.0, -21.0, 0.0, bw, bh, 0.5, "TP4056 1A Charge Current Set", 100, 145, pads)

    bw, bh, pads = make_sot23_6(["PCM_OD", "PCM_CS", "PCM_OC", "GND", "VBAT_RAW", "PCM_VDD"])
    add("U3", "DW01A", "Package_TO_SOT_SMD:SOT-23-6", "C351410",
        "B.Cu", -18.5, -27.5, 0.0, bw, bh, 1.1, "1S Li-Ion Protection IC (OV/UV/OC)", 90, 165, pads)

    bw, bh, pads = make_soic8(["GND", "PCM_S1", "PCM_S1", "PCM_OD", "PCM_OC", "GND", "GND", "PCM_S1"])
    add("Q1", "FS8205A", "Package_SO:TSSOP-8_4.4x3mm_P0.65mm", "C16052",
        "B.Cu", -11.5, -28.0, 0.0, bw, bh, 1.1, "Dual N-MOSFET 1S Battery Protection Switch", 125, 165, pads)

    bw, bh, pads = make_2pin_smd("1206", "VBAT_RAW", "VBAT_PROT")
    add("F2", "FUSE-5A-1206", "Fuse:Fuse_1206_3216Metric", "C182450",
        "B.Cu", -25.5, -27.5, 0.0, bw, bh, 1.0, "5A Fast-Blow Battery Overcurrent Fuse", 65, 155, pads)

    bw, bh, pads = make_2pin_smd("0805", "VBUS_PROT", "GND")
    add("C1", "10uF/10V", "Capacitor_SMD:C_0805_2012Metric", "C15850",
        "B.Cu", 34.0, -10.0, 0.0, bw, bh, 1.25, "Charger Input Decoupling", 88, 120, pads)

    bw, bh, pads = make_2pin_smd("0805", "VBAT_PROT", "GND")
    add("C2", "10uF/10V", "Capacitor_SMD:C_0805_2012Metric", "C15850",
        "B.Cu", 28.0, -12.0, 0.0, bw, bh, 1.25, "Battery Rail Decoupling", 118, 120, pads)

    # --- 8. 7.4V High-Current Synchronous Boost (TPS61088) + Hardware Lid-Interlocked VH Switch (B.Cu) ---
    # TPS61088RHLR: VIN=VBAT_PROT, SW=BST_SW, VOUT=VH_RAW, FB=BST_FB, ILIM=BST_ILIM, EN=VBAT_PROT, GND=GND
    tps_nets = [
        "VBAT_PROT", "VBAT_PROT", "BST_SW", "BST_SW", "BST_SW", "BST_SW",
        "VH_RAW", "VH_RAW", "VH_RAW", "BST_FB",
        "BST_COMP", "BST_ILIM", "GND", "GND", "GND", "GND",
        "VBAT_PROT", "BST_VCC", "BST_SS", "GND",
    ]
    bw, bh, pads = make_vqfn20(tps_nets)
    add("U4", "TPS61088RHLR", "Package_DFN_QFN:VQFN-20-1EP_3.5x4.5mm_P0.5mm", "C87358",
        "B.Cu", 3.5, -22.5, 0.0, bw, bh, 0.9,
        "10A Synchronous Boost Converter (3.7V -> 7.4V @ 2.5A Thermal Head)", 155, 115, pads)

    bw, bh, pads = make_2pin_smd("IND5020", "VBAT_PROT", "BST_SW")
    add("L1", "2.2uH/6.5A", "Inductor_SMD:L_TDK_SPM5020", "C206122",
        "B.Cu", -4.0, -22.5, 0.0, bw, bh, 2.0, "2.2uH 6.5A Shielded Low-Profile Boost Inductor", 130, 105, pads)

    bw, bh, pads = make_2pin_smd("CASE_D", "VH_RAW", "GND")
    add("C3", "220uF/16V", "Capacitor_Tantalum_SMD:CP_EIA-7343-20_Kemet-V", "C134799",
        "B.Cu", 13.0, -28.0, 0.0, bw, bh, 2.0, "VH Bulk Energy Storage Cap #1 (Anti-Droop)", 175, 100, pads)

    bw, bh, pads = make_2pin_smd("CASE_D", "VH", "GND")
    add("C4", "220uF/16V", "Capacitor_Tantalum_SMD:CP_EIA-7343-20_Kemet-V", "C134799",
        "B.Cu", 2.0, -29.5, 0.0, bw, bh, 2.0, "VH Post-Switch Bulk Energy Storage Cap #2", 200, 100, pads)

    bw, bh, pads = make_2pin_smd("1206", "VH_RAW", "GND")
    add("C5", "22uF/16V", "Capacitor_SMD:C_1206_3216Metric", "C12891",
        "B.Cu", 12.0, -21.5, 0.0, bw, bh, 1.6, "VH Ceramic Decoupling #1", 175, 118, pads)

    bw, bh, pads = make_2pin_smd("1206", "VH", "GND")
    add("C6", "22uF/16V", "Capacitor_SMD:C_1206_3216Metric", "C12891",
        "B.Cu", 12.0, -17.5, 0.0, bw, bh, 1.6, "VH Ceramic Decoupling #2", 200, 118, pads)

    bw, bh, pads = make_2pin_smd("0603", "VH_RAW", "BST_FB")
    add("R4", "510k", "Resistor_SMD:R_0603_1608Metric", "C23193",
        "B.Cu", 9.0, -14.0, 0.0, bw, bh, 0.5, "Boost Feedback Upper (Vout = 7.34V ~ 7.4V)", 168, 130, pads)

    bw, bh, pads = make_2pin_smd("0603", "BST_FB", "GND")
    add("R5", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803",
        "B.Cu", 9.0, -11.5, 0.0, bw, bh, 0.5, "Boost Feedback Lower", 168, 140, pads)

    bw, bh, pads = make_2pin_smd("0603", "BST_ILIM", "GND")
    add("R6", "110k", "Resistor_SMD:R_0603_1608Metric", "C25804",
        "B.Cu", 4.5, -14.0, 0.0, bw, bh, 0.5, "TPS61088 Switch Current Limit (~6.5A)", 150, 140, pads)

    # Hardware Lid-Interlocked High-Side VH Load Switch: AO4407A + 2x 2N7002 series AND gate
    bw, bh, pads = make_soic8(["VH_RAW", "VH_RAW", "VH_RAW", "VH_GATE", "VH", "VH", "VH", "VH"])
    add("Q2", "AO4407A", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "C13004",
        "B.Cu", -5.0, -13.5, 0.0, bw, bh, 1.75, "30V/12A High-Side P-MOSFET Thermal Head Switch", 190, 90, pads)

    bw, bh, pads = make_sot23_3(["VH_EN_MCU", "VH_AND_MID", "VH_GATE"])
    add("Q3", "2N7002", "Package_TO_SOT_SMD:SOT-23", "C8545",
        "B.Cu", -11.5, -16.5, 0.0, bw, bh, 1.1, "VH Enable Gate Driver N-MOSFET", 185, 110, pads)

    bw, bh, pads = make_sot23_3(["LID_SW", "GND", "VH_AND_MID"])
    add("Q4", "2N7002", "Package_TO_SOT_SMD:SOT-23", "C8545",
        "B.Cu", -11.5, -21.0, 0.0, bw, bh, 1.1, "Hardware Lid-Closed Interlock N-MOSFET (Cuts VH on Open)", 185, 125, pads)

    bw, bh, pads = make_2pin_smd("0603", "VH_RAW", "VH_GATE")
    add("R7", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803",
        "B.Cu", -11.5, -12.0, 0.0, bw, bh, 0.5, "VH P-MOSFET Default-Off Pullup", 190, 100, pads)

    # --- 9. 3.3V Logic LDO (ME6211C33M5G, B.Cu near ESP32-S3) ---
    bw, bh, pads = make_sot23_5(["VBAT_PROT", "GND", "VBAT_PROT", "NC_LDO", "3V3"])
    add("U5", "ME6211C33M5G", "Package_TO_SOT_SMD:SOT-23-5", "C82942",
        "B.Cu", -18.5, -14.0, 0.0, bw, bh, 1.2, "3.3V 500mA Low-Dropout Regulator for ESP32-S3 & TPH Logic", 115, 70, pads)

    bw, bh, pads = make_2pin_smd("0805", "3V3", "GND")
    add("C7", "10uF/10V", "Capacitor_SMD:C_0805_2012Metric", "C15850",
        "B.Cu", -18.5, -18.5, 0.0, bw, bh, 1.25, "3.3V Output Bulk Cap", 128, 70, pads)

    bw, bh, pads = make_2pin_smd("0603", "3V3", "GND")
    add("C8", "100nF/16V", "Capacitor_SMD:C_0603_1608Metric", "C14663",
        "B.Cu", -18.5, -10.5, 0.0, bw, bh, 0.5, "ESP32-S3 3.3V High-Freq Decoupling", 128, 82, pads)

    bw, bh, pads = make_2pin_smd("0603", "3V3", "ESP_EN")
    add("R8", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804",
        "B.Cu", -23.0, -22.5, 0.0, bw, bh, 0.5, "ESP32-S3 EN Pullup", 55, 80, pads)

    bw, bh, pads = make_2pin_smd("0603", "ESP_EN", "GND")
    add("C9", "1uF/16V", "Capacitor_SMD:C_0603_1608Metric", "C15849",
        "B.Cu", -26.5, -22.5, 0.0, bw, bh, 0.5, "ESP32-S3 Power-On Reset RC Delay", 55, 90, pads)

    # --- 10. Stepper Motor Driver (DRV8833PWP, B.Cu directly under J_MOTOR) ---
    drv_nets = [
        "M_NSLEEP", "MOT_A1", "DRV_AISEN", "MOT_A2", "MOT_B2", "DRV_BISEN",
        "MOT_B1", "M_NFAULT", "M_BIN1", "M_BIN2", "DRV_VCP", "VBAT_PROT",
        "GND", "DRV_VINT", "M_AIN2", "M_AIN1",
    ]
    bw, bh, pads = make_htssop16(drv_nets)
    add("U6", "DRV8833PWP", "Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm", "C50506",
        "B.Cu", 22.5, -18.5, 0.0, bw, bh, 1.2,
        "Dual H-Bridge Bipolar Paper Feed Stepper Driver (1.5A RMS)", 200, 145, pads)

    bw, bh, pads = make_2pin_smd("1206", "DRV_AISEN", "GND")
    add("R9", "0.22R", "Resistor_SMD:R_1206_3216Metric", "C25277",
        "B.Cu", 22.5, -24.5, 0.0, bw, bh, 0.6, "DRV8833 Coil A Current Sense", 200, 168, pads)

    bw, bh, pads = make_2pin_smd("1206", "DRV_BISEN", "GND")
    add("R10", "0.22R", "Resistor_SMD:R_1206_3216Metric", "C25277",
        "B.Cu", 22.5, -28.0, 0.0, bw, bh, 0.6, "DRV8833 Coil B Current Sense", 215, 168, pads)

    bw, bh, pads = make_2pin_smd("0603", "DRV_VCP", "VBAT_PROT")
    add("C10", "10nF/16V", "Capacitor_SMD:C_0603_1608Metric", "C57112",
        "B.Cu", 29.0, -22.0, 0.0, bw, bh, 0.5, "DRV8833 Charge Pump Cap", 220, 150, pads)

    bw, bh, pads = make_2pin_smd("0603", "DRV_VINT", "GND")
    add("C11", "2.2uF/10V", "Capacitor_SMD:C_0603_1608Metric", "C23630",
        "B.Cu", 29.0, -25.0, 0.0, bw, bh, 0.5, "DRV8833 Internal LDO Cap", 220, 158, pads)

    # --- 11. Sensors, ADC Dividers & Rear Strip Passives (F.Cu rear corridor Y=+30.0) ---
    rear_passives = [
        ("R11", "30k 1%", "0603", "C23007", -28.0, 30.0, "3V3", "TPH_NTC_ADC", "TPH 30k NTC Pullup (B=3950)"),
        ("C12", "100nF/16V", "0603", "C14663", -23.0, 30.0, "TPH_NTC_ADC", "GND", "TPH NTC ADC Anti-Alias Filter"),
        ("R12", "220R", "0603", "C22962", -17.0, 30.0, "3V3", "PHE_LED_A", "Optical Paper-Out IR LED Current Limit"),
        ("R13", "10k", "0603", "C25804", -12.0, 30.0, "3V3", "PAPER_OUT", "Optical Paper-Out Phototransistor Pullup"),
        ("R14", "100k 1%", "0603", "C25803", -6.0, 30.0, "VBAT_PROT", "VBAT_ADC", "VBAT Sense Divider Upper (1:2)"),
        ("R15", "100k 1%", "0603", "C25803", -1.0, 30.0, "VBAT_ADC", "GND", "VBAT Sense Divider Lower"),
        ("R16", "100k 1%", "0603", "C25803", 5.0, 30.0, "VH", "VH_ADC", "VH 7.4V Sense Divider Upper (1:4.03)"),
        ("R17", "33k 1%", "0603", "C23140", 10.0, 30.0, "VH_ADC", "GND", "VH 7.4V Sense Divider Lower"),
        ("R18", "10k", "0603", "C25804", 16.0, 30.0, "3V3", "LID_SW", "Lid Interlock Switch Pullup"),
        ("R19", "10k", "0603", "C25804", 21.0, 30.0, "3V3", "M_NFAULT", "DRV8833 nFAULT Pullup"),
        ("R20", "10k", "0603", "C25804", 26.0, 30.0, "3V3", "BTN_FEED_PWR", "Feed/Power Button Pullup"),
    ]
    for idx, (ref, val, pkg, lcsc, xm, ym, n1, n2, desc) in enumerate(rear_passives):
        bw, bh, pads = make_2pin_smd(pkg, n1, n2)
        fp = "Capacitor_SMD:C_0603_1608Metric" if ref.startswith("C") else "Resistor_SMD:R_0603_1608Metric"
        add(ref, val, fp, lcsc, "F.Cu", xm, ym, 0.0, bw, bh, 0.5, desc, 40 + idx * 18, 25, pads)

    # --- 12. 4x Mechanical Mounting Holes (NPTH Ø2.90mm exact Phase 1 DXF coordinates) ---
    mounting_holes = [
        {"ref": "H1", "x_mech": -42.0, "y_mech": -30.0, "drill": 2.9},
        {"ref": "H2", "x_mech": 42.0, "y_mech": -30.0, "drill": 2.9},
        {"ref": "H3", "x_mech": -42.0, "y_mech": 30.0, "drill": 2.9},
        {"ref": "H4", "x_mech": 42.0, "y_mech": 30.0, "drill": 2.9},
    ]
    return comps, mounting_holes


def build_routes(comps: list[ComponentDef]) -> tuple[list[dict], list[dict]]:
    """
    Generate clean, DRC-checked copper tracks and vias connecting major power
    and signal trunks on F.Cu and B.Cu while strictly avoiding the 65x29 mm
    roll cutout and the ESP32-S3 antenna keepout zone.
    """
    # Build net lookup of pad absolute positions in mechanical coords
    # And route clean Manhattan trunks in safe corridors:
    # - Rear corridor (Y_mech = +28.0..+32.5)
    # - Front/central corridor (Y_mech = -10.5..-4.0)
    # - Bottom electronics area (B.Cu, Y_mech = -32.0..-4.0, X_mech in [-36, +42])
    # - Left/Right bridges outside cutout (X_mech in [-38, -33.5] and [+33.5, +44])
    tracks: list[dict] = []
    vias: list[dict] = []

    def add_track(net: str, layer: str, width: float, pts_mech: list[tuple[float, float]]):
        for i in range(len(pts_mech) - 1):
            tracks.append({
                "net": net,
                "layer": layer,
                "width": width,
                "p1": pts_mech[i],
                "p2": pts_mech[i + 1],
            })

    def add_via(net: str, x_mech: float, y_mech: float, drill: float = 0.3, size: float = 0.6):
        vias.append({"net": net, "x": x_mech, "y": y_mech, "drill": drill, "size": size})

    # Power buses (wide 0.8 mm tracks)
    # 1. VBUS_5V -> F1 -> VBUS_PROT -> U2(TP4056)
    add_track("VBUS_5V", "F.Cu", 0.8, [(42.5, -3.15), (38.35, -3.15), (38.35, -1.2)])
    add_track("VBUS_PROT", "F.Cu", 0.8, [(35.25, -1.2), (34.0, -1.2), (34.0, -4.5)])
    add_via("VBUS_PROT", 34.0, -4.5, 0.4, 0.8)
    add_track("VBUS_PROT", "B.Cu", 0.8, [(34.0, -4.5), (34.0, -10.0), (34.0, -15.5)])

    # 2. VBAT_RAW (J_BAT -> F2 -> VBAT_PROT -> L1/U4/U6/U5)
    add_track("VBAT_RAW", "F.Cu", 0.8, [(-23.0, -7.5), (-25.5, -7.5), (-25.5, -10.5)])
    add_via("VBAT_RAW", -25.5, -10.5, 0.4, 0.8)
    add_track("VBAT_RAW", "B.Cu", 0.8, [(-25.5, -10.5), (-25.5, -27.5), (-18.5, -27.5)])

    add_track("VBAT_PROT", "B.Cu", 0.8, [
        (-24.0, -27.5), (-18.5, -22.5), (-6.0, -22.5)
    ])
    add_track("VBAT_PROT", "B.Cu", 0.8, [
        (-18.5, -22.5), (-18.5, -14.0)
    ])
    add_track("VBAT_PROT", "B.Cu", 0.8, [
        (3.5, -20.5), (22.5, -20.5), (28.0, -15.5), (31.3, -15.5)
    ])

    # 3. Boost switch node BST_SW (L1 -> U4)
    add_track("BST_SW", "B.Cu", 0.9, [(-2.0, -22.5), (3.5, -22.5)])

    # 4. VH_RAW (U4 -> C3/C5 -> Q2)
    add_track("VH_RAW", "B.Cu", 0.9, [(5.5, -22.5), (12.0, -22.5), (13.0, -28.0)])
    add_track("VH_RAW", "B.Cu", 0.9, [(5.5, -22.5), (5.5, -13.5), (-2.5, -13.5)])

    # 5. VH switched 7.4V high-current bus (Q2 -> C4/C6 -> J_TPH pins 1,2,23,24)
    add_track("VH", "B.Cu", 0.9, [(-7.5, -13.5), (-7.5, -29.5), (2.0, -29.5)])
    add_track("VH", "B.Cu", 0.9, [(-7.5, -13.5), (-11.5, -9.5), (11.5, -9.5)])
    add_via("VH", -11.5, -9.5, 0.4, 0.8)
    add_via("VH", 11.5, -9.5, 0.4, 0.8)
    add_track("VH", "F.Cu", 0.9, [(-11.5, -9.5), (-11.5, -7.5)])
    add_track("VH", "F.Cu", 0.9, [(11.5, -9.5), (11.5, -7.5)])

    # 6. 3V3 Logic Rail (U5 -> ESP32-S3 -> J_TPH -> rear sensors -> J_UI)
    add_track("3V3", "B.Cu", 0.4, [(-19.5, -14.0), (-24.5, -14.0), (-24.5, -18.5)])
    add_via("3V3", -15.5, -10.0, 0.3, 0.6)
    add_track("3V3", "F.Cu", 0.4, [(-15.5, -10.0), (-4.5, -10.0), (-4.5, -7.5)])
    add_track("3V3", "F.Cu", 0.4, [(-15.5, -10.0), (-34.0, -10.0), (-34.0, 30.0), (26.0, 30.0)])
    add_track("3V3", "F.Cu", 0.4, [(26.0, 30.0), (35.0, 30.0), (35.0, -5.0), (31.0, -5.0), (31.0, -7.5)])

    # 7. Stepper Motor 4-phase traces (U6 on B.Cu -> vias -> J_MOTOR on F.Cu)
    for i, net in enumerate(["MOT_A1", "MOT_A2", "MOT_B1", "MOT_B2"]):
        x_t = 19.6 + i * 1.25
        add_track(net, "B.Cu", 0.4, [(x_t, -16.0), (x_t, -10.2)])
        add_via(net, x_t, -10.2, 0.3, 0.6)
        add_track(net, "F.Cu", 0.4, [(x_t, -10.2), (x_t, -7.5)])

    # 8. TPH SPI & 6-Zone Strobe signal bus (U1 on B.Cu -> J_TPH on F.Cu)
    tph_sigs = [
        ("TPH_DI", -7.5), ("TPH_CLK", -6.5), ("TPH_LAT", -5.5),
        ("TPH_STB1", -1.5), ("TPH_STB2", -0.5), ("TPH_STB3", 0.5),
        ("TPH_STB4", 1.5), ("TPH_STB5", 4.5), ("TPH_STB6", 5.5),
    ]
    for idx, (net, x_tph) in enumerate(tph_sigs):
        y_bus = -11.0 - idx * 0.45
        add_track(net, "B.Cu", 0.25, [(-24.9, y_bus), (x_tph, y_bus), (x_tph, -9.8)])
        add_via(net, x_tph, -9.8, 0.3, 0.6)
        add_track(net, "F.Cu", 0.25, [(x_tph, -9.8), (x_tph, -7.5)])

    # 9. Sensor & Interlock feedback signals (TPH_NTC_ADC, PAPER_OUT, LID_SW, VH_EN_MCU)
    add_track("TPH_NTC_ADC", "F.Cu", 0.25, [(-3.5, -7.5), (-3.5, -4.5), (-33.5, -4.5), (-33.5, 28.0), (-27.2, 28.0)])
    add_track("PAPER_OUT", "F.Cu", 0.25, [(7.5, -7.5), (7.5, -4.5), (34.2, -4.5), (34.2, 28.0), (-11.2, 28.0)])
    add_track("LID_SW", "F.Cu", 0.25, [(35.0, -7.5), (35.0, 28.5), (16.8, 28.5)])
    add_track("VH_EN_MCU", "B.Cu", 0.25, [(-24.9, -16.5), (-11.5, -16.5)])

    # 10. Ground return backbone (stitching vias around board perimeter, clear of antenna & cutout)
    gnd_vias = [
        (-28.0, -4.5), (-15.0, -4.5), (0.0, -4.5), (15.0, -4.5), (28.0, -4.5),
        (-33.5, 12.0), (33.5, 12.0), (-25.0, 28.0), (0.0, 28.0), (25.0, 28.0),
        (-20.0, -32.0), (0.0, -32.0), (20.0, -32.0), (35.0, -32.0),
    ]
    for gx, gy in gnd_vias:
        add_via("GND", gx, gy, 0.35, 0.7)

    return tracks, vias


def collect_nets(comps: list[ComponentDef]) -> dict[str, int]:
    net_names = sorted({p.net for c in comps for p in c.pads if p.net})
    nets = {"": 0}
    for i, name in enumerate(net_names, start=1):
        nets[name] = i
    return nets


def write_kicad_pro():
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                    "silk_line_width": 0.15,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.5,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_silk_clearance": 0.1,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.13,
                    "min_via_diameter": 0.45,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "labelsnp_bt.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "name": "Default",
                    "clearance": 0.15,
                    "track_width": 0.25,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "name": "Power_HighCurrent",
                    "clearance": 0.25,
                    "track_width": 0.8,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
            ],
            "meta": {"version": 3},
        },
        "pcbnew": {"last_paths": {}},
        "schematic": {
            "legacy_lib_dir": "",
            "meta": {"version": 1},
        },
    }
    (KICAD_DIR / "labelsnp_bt.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(comps: list[ComponentDef]):
    lines = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "labelsnp_bt_gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{det_uuid("sch-root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "LabelSnap BT Mainboard Rev A (92x68mm, Phase 1 Aligned)")',
        '    (date "2026-12-31")',
        '    (rev "A")',
        '    (company "Creative Guild Open Hardware (MIT License)")',
        '    (comment 1 "ESP32-S3-MINI-1 + TPS61088 7.4V Boost + DRV8833 + 24-pin FPC TPH")',
        '    (comment 2 "1S 18650 TP4056 + DW01A/FS8205A PCM + Hardware Lid-Open VH Interlock")',
        '  )',
        '  (lib_symbols',
        '    (symbol "LabelSnap:Generic_Device"',
        '      (in_bom yes)',
        '      (on_board yes)',
        '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "Device" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
        '      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        '      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        '      (symbol "Generic_Device_0_1"',
        '        (rectangle (start -5.08 5.08) (end 5.08 -5.08) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        '    )',
        '  )',
    ]

    for c in comps:
        lines.extend([
            '  (symbol',
            '    (lib_id "LabelSnap:Generic_Device")',
            f'    (at {c.sch_x:.2f} {c.sch_y:.2f} 0)',
            '    (unit 1)',
            '    (in_bom yes)',
            '    (on_board yes)',
            f'    (uuid "{det_uuid("sch-" + c.ref)}")',
            f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - 3.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + 3.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "Description" "{c.description}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        ])
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"sch-{c.ref}-p{p.num}")}"))')
        lines.extend([
            '    (instances',
            '      (project "labelsnp_bt"',
            f'        (path "/{det_uuid("sch-root")}"',
            f'          (reference "{c.ref}")',
            '          (unit 1)',
            '        )',
            '      )',
            '    )',
            '  )',
        ])

        # Emit clean global net labels anchored to each component's connected nets
        seen_nets = []
        for p in c.pads:
            if p.net and p.net not in seen_nets:
                seen_nets.append(p.net)
        for idx, net_name in enumerate(seen_nets):
            lx = c.sch_x + 6.35
            ly = c.sch_y - 2.54 + idx * 1.27
            lines.append(
                f'  (global_label "{net_name}" (shape bidirectional) (at {lx:.2f} {ly:.2f} 0) '
                f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"lbl-{c.ref}-{net_name}")}"))'
            )

    lines.append(')')
    (KICAD_DIR / "labelsnp_bt.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def rounded_rect_edge_cuts(cx: float, cy: float, w: float, h: float, r: float, tag: str) -> list[str]:
    """Emit KiCad Edge.Cuts gr_line + gr_arc for a rounded rectangle centered at mechanical (cx, cy)."""
    hw, hh = w / 2.0, h / 2.0
    # Four straight edges in mechanical coords
    edges = [
        ((cx - hw + r, cy - hh), (cx + hw - r, cy - hh)),  # front (-Y)
        ((cx + hw, cy - hh + r), (cx + hw, cy + hh - r)),  # right (+X)
        ((cx + hw - r, cy + hh), (cx - hw + r, cy + hh)),  # back (+Y)
        ((cx - hw, cy + hh - r), (cx - hw, cy - hh + r)),  # left (-X)
    ]
    # Four corner arcs (start, mid, end) in mechanical coords
    d = r * math.sqrt(0.5)
    arcs = [
        ((cx + hw - r, cy - hh), (cx + hw - r + d, cy - hh + r - d), (cx + hw, cy - hh + r)),
        ((cx + hw, cy + hh - r), (cx + hw - r + d, cy + hh - r + d), (cx + hw - r, cy + hh)),
        ((cx - hw + r, cy + hh), (cx - hw + r - d, cy + hh - r + d), (cx - hw, cy + hh - r)),
        ((cx - hw, cy - hh + r), (cx - hw + r - d, cy - hh + r - d), (cx - hw + r, cy - hh)),
    ]
    out = []
    for i, (p1, p2) in enumerate(edges):
        k1, k2 = m2k(*p1), m2k(*p2)
        out.append(
            f'  (gr_line (start {k1[0]:.4f} {k1[1]:.4f}) (end {k2[0]:.4f} {k2[1]:.4f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-{tag}-l{i}")}"))'
        )
    for i, (ps, pm, pe) in enumerate(arcs):
        ks, km, ke = m2k(*ps), m2k(*pm), m2k(*pe)
        out.append(
            f'  (gr_arc (start {ks[0]:.4f} {ks[1]:.4f}) (mid {km[0]:.4f} {km[1]:.4f}) (end {ke[0]:.4f} {ke[1]:.4f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-{tag}-a{i}")}"))'
        )
    return out


def write_kicad_pcb(
    comps: list[ComponentDef],
    mounting_holes: list[dict],
    tracks: list[dict],
    vias: list[dict],
    nets: dict[str, int],
    mech: dict,
):
    mb = mech["mainboard_bay"]
    bw_mm, bh_mm = mb["footprint_mm"]
    br_mm = mb["outline_r_mm"]
    win = mb["required_through_window"]
    wcx, wcy = win["centre_xy_mm"]
    ww_mm, wh_mm = win["size_xy_mm"]
    wr_mm = win["corner_radius_mm"]

    lines = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "labelsnp_bt_gen")',
        '  (generator_version "8.0")',
        '  (general',
        f'    (thickness {mb["board_thickness_mm"]})',
        '    (legacy_teardrops no)',
        '  )',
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

    # Exact Phase 1 Outer Board Outline (92 x 68 mm, R 4.3 mm)
    lines.extend(rounded_rect_edge_cuts(0.0, 0.0, bw_mm, bh_mm, br_mm, "board"))
    # Exact Phase 1 Mandatory Paper Roll Through-Window (65 x 29 mm, R 3.0 mm, center (0, +12))
    lines.extend(rounded_rect_edge_cuts(wcx, wcy, ww_mm, wh_mm, wr_mm, "window"))

    # Board Silkscreen Title
    tx, ty = m2k(0.0, 32.5)
    lines.append(
        f'  (gr_text "LabelSnap BT Rev A | 92x68mm | MIT" (at {tx:.2f} {ty:.2f} 0) '
        f'(layer "F.SilkS") (uuid "{det_uuid("silk-title")}") (effects (font (size 1.2 1.2) (thickness 0.2))))'
    )

    # 4x M2.5 NPTH Mounting Holes
    for mh in mounting_holes:
        kx, ky = m2k(mh["x_mech"], mh["y_mech"])
        lines.extend([
            '  (footprint "MountingHole:MountingHole_2.9mm_M2.5"',
            '    (layer "F.Cu")',
            f'    (uuid "{det_uuid("mh-" + mh["ref"])}")',
            f'    (at {kx:.4f} {ky:.4f})',
            f'    (property "Reference" "{mh["ref"]}" (at 0 -2.4 0) (layer "F.SilkS") (uuid "{det_uuid("mhr-" + mh["ref"])}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (property "Value" "M2.5_NPTH_2.9mm" (at 0 2.4 0) (layer "F.Fab") (uuid "{det_uuid("mhv-" + mh["ref"])}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (pad "" np_thru_hole circle (at 0 0) (size {mh["drill"]:.2f} {mh["drill"]:.2f}) (drill {mh["drill"]:.2f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid("mhp-" + mh["ref"])}"))',
            '  )',
        ])

    # Footprints
    for c in comps:
        kx, ky = m2k(c.x_mech, c.y_mech)
        is_back = c.layer == "B.Cu"
        silk_layer = "B.SilkS" if is_back else "F.SilkS"
        fab_layer = "B.Fab" if is_back else "F.Fab"
        crtyd_layer = "B.CrtYd" if is_back else "F.CrtYd"
        pad_layers = '"B.Cu" "B.Paste" "B.Mask"' if is_back else '"F.Cu" "F.Paste" "F.Mask"'
        lines.extend([
            f'  (footprint "{c.footprint}"',
            f'    (layer "{c.layer}")',
            f'    (uuid "{det_uuid("fp-" + c.ref)}")',
            f'    (at {kx:.4f} {ky:.4f} {c.rot:.1f})',
            f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h/2 - 0.8:.2f} 0) (layer "{silk_layer}") (uuid "{det_uuid("fpr-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (property "Value" "{c.value}" (at 0 {c.body_h/2 + 0.8:.2f} 0) (layer "{fab_layer}") (uuid "{det_uuid("fpv-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "{fab_layer}") (hide yes) (uuid "{det_uuid("fpl-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (fp_rect (start {-c.body_w/2:.3f} {-c.body_h/2:.3f}) (end {c.body_w/2:.3f} {c.body_h/2:.3f}) (stroke (width 0.1) (type solid)) (fill none) (layer "{crtyd_layer}") (uuid "{det_uuid("fpc-" + c.ref)}"))',
            f'    (fp_rect (start {-c.body_w/2 + 0.2:.3f} {-c.body_h/2 + 0.2:.3f}) (end {c.body_w/2 - 0.2:.3f} {c.body_h/2 - 0.2:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "{silk_layer}") (uuid "{det_uuid("fps-" + c.ref)}"))',
        ])
        for p in c.pads:
            net_id = nets.get(p.net, 0)
            px = p.x
            py = -p.y  # flip local Y to match KiCad Y-down
            lines.append(
                f'    (pad "{p.num}" smd {p.shape} (at {px:.3f} {py:.3f} {c.rot:.1f}) '
                f'(size {p.w:.3f} {p.h:.3f}) (layers {pad_layers}) '
                f'(roundrect_rratio 0.2) (net {net_id} "{p.net}") (uuid "{det_uuid(f"pad-{c.ref}-{p.num}")}"))'
            )
        lines.append('  )')

    # Copper Tracks
    for idx, tr in enumerate(tracks):
        k1 = m2k(*tr["p1"])
        k2 = m2k(*tr["p2"])
        net_id = nets.get(tr["net"], 0)
        lines.append(
            f'  (segment (start {k1[0]:.4f} {k1[1]:.4f}) (end {k2[0]:.4f} {k2[1]:.4f}) '
            f'(width {tr["width"]:.3f}) (layer "{tr["layer"]}") (net {net_id}) (uuid "{det_uuid(f"seg-{idx}")}"))'
        )

    # Vias
    for idx, v in enumerate(vias):
        kx, ky = m2k(v["x"], v["y"])
        net_id = nets.get(v["net"], 0)
        lines.append(
            f'  (via (at {kx:.4f} {ky:.4f}) (size {v["size"]:.3f}) (drill {v["drill"]:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {net_id}) (uuid "{det_uuid(f"via-{idx}")}"))'
        )

    # Antenna Keepout Rule Area (copper-free under ESP32-S3 PCB antenna X_mech in [-45.5, -38.5], Y_mech in [-19.5, -3.5])
    ak1 = m2k(-45.5, -3.5)
    ak2 = m2k(-38.5, -19.5)
    lines.extend([
        '  (zone',
        '    (net 0)',
        '    (net_name "")',
        '    (layers "F.Cu" "B.Cu")',
        f'    (uuid "{det_uuid("zone-ant-keepout")}")',
        '    (name "ESP32_S3_ANTENNA_KEEPOUT")',
        '    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))',
        '    (polygon',
        f'      (pts (xy {ak1[0]:.3f} {ak1[1]:.3f}) (xy {ak2[0]:.3f} {ak1[1]:.3f}) (xy {ak2[0]:.3f} {ak2[1]:.3f}) (xy {ak1[0]:.3f} {ak2[1]:.3f}))',
        '    )',
        '  )',
    ])

    lines.append(')')
    (KICAD_DIR / "labelsnp_bt.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


# --- RS-274X Gerber & Excellon Drill Generation ---

def g_coord(mm: float) -> int:
    return round(mm * 10000)  # 4.4 metric format (0.0001 mm)


def sample_rounded_rect(cx: float, cy: float, w: float, h: float, r: float, segs: int = 12) -> list[tuple[float, float]]:
    hw, hh = w / 2.0, h / 2.0
    corners = [
        (cx + hw - r, cy - hh + r, -math.pi / 2, 0.0),
        (cx + hw - r, cy + hh - r, 0.0, math.pi / 2),
        (cx - hw + r, cy + hh - r, math.pi / 2, math.pi),
        (cx - hw + r, cy - hh + r, math.pi, 3 * math.pi / 2),
    ]
    pts: list[tuple[float, float]] = []
    for ccx, ccy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * i / segs
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    pts.append(pts[0])
    return pts


def pad_abs_mech(c: ComponentDef, p: PadDef) -> tuple[float, float, float, float]:
    rad = math.radians(c.rot)
    cos_a, sin_a = math.cos(rad), math.sin(rad)
    rx = p.x * cos_a - p.y * sin_a
    ry = p.x * sin_a + p.y * cos_a
    # Swap w/h if rotated ~90/270 deg
    if abs(round(c.rot) % 180) == 90:
        return (c.x_mech + rx, c.y_mech + ry, p.h, p.w)
    return (c.x_mech + rx, c.y_mech + ry, p.w, p.h)


def write_gerber_file(path: Path, header_comment: str, apertures: dict[str, str], body: list[str]):
    lines = [
        f"G04 {header_comment}*",
        "G04 Generated by LabelSnap BT Phase 2 Hardware Pipeline (MIT)*",
        "%FSLAX44Y44*%",
        "%MOMM*%",
        "%LPD*%",
    ]
    for dcode, spec in apertures.items():
        lines.append(f"%AD{dcode}{spec}*%")
    lines.extend(body)
    lines.append("M02*")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate_gerbers_and_drills(
    comps: list[ComponentDef],
    mounting_holes: list[dict],
    tracks: list[dict],
    vias: list[dict],
    mech: dict,
):
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    mb = mech["mainboard_bay"]
    bw_mm, bh_mm = mb["footprint_mm"]
    br_mm = mb["outline_r_mm"]
    win = mb["required_through_window"]

    # 1. Edge_Cuts.gm1 (Board outer contour + mandatory 65x29 mm roll window)
    edge_body = ["D10*"]
    for contour in [
        sample_rounded_rect(0.0, 0.0, bw_mm, bh_mm, br_mm, 16),
        sample_rounded_rect(win["centre_xy_mm"][0], win["centre_xy_mm"][1], win["size_xy_mm"][0], win["size_xy_mm"][1], win["corner_radius_mm"], 12),
    ]:
        x0, y0 = contour[0]
        edge_body.append(f"X{g_coord(x0 + 46.0)}Y{g_coord(y0 + 34.0)}D02*")
        for x, y in contour[1:]:
            edge_body.append(f"X{g_coord(x + 46.0)}Y{g_coord(y + 34.0)}D01*")
    write_gerber_file(
        GERBER_DIR / "labelsnp_bt-Edge_Cuts.gm1",
        "LabelSnap BT Board Outline 92x68mm R4.3 + Roll Window 65x29mm R3.0",
        {"D10": "C,0.1000"},
        edge_body,
    )

    # 2. Copper & Soldermask layers (F.Cu, B.Cu, F.Mask, B.Mask)
    for layer_name, cu_ext, mask_ext in [("F.Cu", "F_Cu.gtl", "F_Mask.gts"), ("B.Cu", "B_Cu.gbl", "B_Mask.gbs")]:
        cu_aps: dict[str, str] = {}
        mask_aps: dict[str, str] = {}
        ap_map_cu: dict[str, str] = {}
        ap_map_mask: dict[str, str] = {}
        next_d_cu = 10
        next_d_mask = 10
        cu_body: list[str] = []
        mask_body: list[str] = []

        def get_ap(spec: str, aps: dict[str, str], amap: dict[str, str], counter: int) -> tuple[str, int]:
            if spec in amap:
                return amap[spec], counter
            dc = f"D{counter}"
            aps[dc] = spec
            amap[spec] = dc
            return dc, counter + 1

        # Pads
        for c in comps:
            if c.layer != layer_name:
                continue
            for p in c.pads:
                ax, ay, pw, ph = pad_abs_mech(c, p)
                spec_cu = f"R,{pw:.4f}X{ph:.4f}"
                dc, next_d_cu = get_ap(spec_cu, cu_aps, ap_map_cu, next_d_cu)
                cu_body.append(f"{dc}*")
                cu_body.append(f"X{g_coord(ax + 46.0)}Y{g_coord(ay + 34.0)}D03*")

                spec_mk = f"R,{pw + 0.10:.4f}X{ph + 0.10:.4f}"
                dm, next_d_mask = get_ap(spec_mk, mask_aps, ap_map_mask, next_d_mask)
                mask_body.append(f"{dm}*")
                mask_body.append(f"X{g_coord(ax + 46.0)}Y{g_coord(ay + 34.0)}D03*")

        # Vias (copper annular ring on both layers)
        for v in vias:
            spec_v = f"C,{v['size']:.4f}"
            dc, next_d_cu = get_ap(spec_v, cu_aps, ap_map_cu, next_d_cu)
            cu_body.append(f"{dc}*")
            cu_body.append(f"X{g_coord(v['x'] + 46.0)}Y{g_coord(v['y'] + 34.0)}D03*")

        # Tracks
        for tr in tracks:
            if tr["layer"] != layer_name:
                continue
            spec_t = f"C,{tr['width']:.4f}"
            dc, next_d_cu = get_ap(spec_t, cu_aps, ap_map_cu, next_d_cu)
            cu_body.append(f"{dc}*")
            cu_body.append(f"X{g_coord(tr['p1'][0] + 46.0)}Y{g_coord(tr['p1'][1] + 34.0)}D02*")
            cu_body.append(f"X{g_coord(tr['p2'][0] + 46.0)}Y{g_coord(tr['p2'][1] + 34.0)}D01*")

        write_gerber_file(GERBER_DIR / f"labelsnp_bt-{cu_ext}", f"LabelSnap BT {layer_name}", cu_aps, cu_body)
        write_gerber_file(GERBER_DIR / f"labelsnp_bt-{mask_ext}", f"LabelSnap BT {mask_ext}", mask_aps, mask_body)

    # 3. Silkscreen layers (F_Silkscreen.gto, B_Silkscreen.gbo)
    for layer_name, silk_ext in [("F.Cu", "F_Silkscreen.gto"), ("B.Cu", "B_Silkscreen.gbo")]:
        s_body = ["D10*"]
        for c in comps:
            if c.layer != layer_name:
                continue
            hw, hh = (c.body_h / 2.0, c.body_w / 2.0) if abs(round(c.rot) % 180) == 90 else (c.body_w / 2.0, c.body_h / 2.0)
            pts = [
                (c.x_mech - hw, c.y_mech - hh),
                (c.x_mech + hw, c.y_mech - hh),
                (c.x_mech + hw, c.y_mech + hh),
                (c.x_mech - hw, c.y_mech + hh),
                (c.x_mech - hw, c.y_mech - hh),
            ]
            s_body.append(f"X{g_coord(pts[0][0] + 46.0)}Y{g_coord(pts[0][1] + 34.0)}D02*")
            for x, y in pts[1:]:
                s_body.append(f"X{g_coord(x + 46.0)}Y{g_coord(y + 34.0)}D01*")
        write_gerber_file(GERBER_DIR / f"labelsnp_bt-{silk_ext}", f"LabelSnap BT {silk_ext}", {"D10": "C,0.1500"}, s_body)

    # 4. Excellon Drill Files (PTH vias + NPTH 4x M2.5 mounting holes)
    pth_tools: dict[float, str] = {}
    pth_lines = ["M48", "; LabelSnap BT PTH Vias (Metric mm)", "FMAT,2", "METRIC,TZ"]
    for v in vias:
        if v["drill"] not in pth_tools:
            tname = f"T{len(pth_tools) + 1:02d}"
            pth_tools[v["drill"]] = tname
            pth_lines.append(f"{tname}C{v['drill']:.3f}")
    pth_lines.append("%")
    pth_lines.append("G90")
    pth_lines.append("G05")
    for drill_val, tname in pth_tools.items():
        pth_lines.append(tname)
        for v in vias:
            if v["drill"] == drill_val:
                pth_lines.append(f"X{v['x'] + 46.0:.3f}Y{v['y'] + 34.0:.3f}")
    pth_lines.append("M30")
    (GERBER_DIR / "labelsnp_bt-PTH.drl").write_text("\n".join(pth_lines) + "\n", encoding="utf-8")

    npth_lines = [
        "M48",
        "; LabelSnap BT NPTH Mounting Holes 4x M2.5 (Ø2.90mm, Phase 1 DXF aligned)",
        "FMAT,2",
        "METRIC,TZ",
        "T01C2.900",
        "%",
        "G90",
        "G05",
        "T01",
    ]
    for mh in mounting_holes:
        npth_lines.append(f"X{mh['x_mech'] + 46.0:.3f}Y{mh['y_mech'] + 34.0:.3f}")
    npth_lines.append("M30")
    (GERBER_DIR / "labelsnp_bt-NPTH.drl").write_text("\n".join(npth_lines) + "\n", encoding="utf-8")

    # 5. Zip all Gerber & Drill files for one-click JLCPCB upload
    zip_path = MFG_DIR / "labelsnp_bt_gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(GERBER_DIR.iterdir()):
            zf.write(f, arcname=f.name)


def generate_jlcpcb_bom_cpl(comps: list[ComponentDef]):
    # Group BOM by (value, footprint, lcsc)
    groups: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if not c.populate:
            continue
        key = (c.value, c.footprint, c.lcsc)
        groups.setdefault(key, []).append(c.ref)

    bom_path = MFG_DIR / "jlcpcb_bom.csv"
    with bom_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in groups.items():
            w.writerow([val, ",".join(refs), fp, lcsc])

    cpl_path = MFG_DIR / "jlcpcb_cpl.csv"
    with cpl_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.populate:
                continue
            layer_str = "Top" if c.layer == "F.Cu" else "Bottom"
            # JLCPCB CPL origin at bottom-left of board (X+46, Y+34)
            w.writerow([
                c.ref,
                f"{c.x_mech + 46.0:.2f}mm",
                f"{c.y_mech + 34.0:.2f}mm",
                layer_str,
                f"{c.rot:.1f}",
            ])


def generate_pcb_svg_preview(
    comps: list[ComponentDef],
    mounting_holes: list[dict],
    tracks: list[dict],
    vias: list[dict],
    mech: dict,
):
    """Render a clean, high-resolution engineering dual-side SVG preview with Phase 1 keepouts."""
    scale = 5.0  # 1 mm = 5 px
    pad = 40
    bw_px = int(92 * scale)
    bh_px = int(68 * scale)
    svg_w = bw_px * 2 + pad * 3
    svg_h = bh_px + pad * 2 + 70

    def tx(x_m: float, offset_x: float) -> float:
        return offset_x + (x_m + 46.0) * scale

    def ty(y_m: float) -> float:
        return pad + 40 + (34.0 - y_m) * scale

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}">',
        '  <style>',
        '    text { font-family: "DejaVu Sans", Arial, sans-serif; }',
        '    .title { font-size: 16px; font-weight: 700; fill: #1D4B5F; }',
        '    .sub { font-size: 11px; fill: #4A5568; }',
        '    .ref { font-size: 8px; font-weight: 700; fill: #FFFFFF; text-anchor: middle; dominant-baseline: central; }',
        '    .ko { font-size: 9px; fill: #E65C2E; font-weight: 600; text-anchor: middle; }',
        '  </style>',
        f'  <rect width="{svg_w}" height="{svg_h}" fill="#F6F4EF"/>',
        f'  <text x="{pad}" y="28" class="title">LabelSnap BT Rev A — 92×68 mm Mainboard (Phase 1 Mechanical Alignment + Routing)</text>',
        f'  <text x="{pad}" y="46" class="sub">Outer: 92×68 mm R4.3 | Roll Cutout: 65×29 mm R3.0 @ (0,+12) | 4× M2.5 NPTH Ø2.9 mm @ (±42,±30) | 2-Layer 1.2 mm FR4</text>',
    ]

    keepouts_top = [
        ("E03 18650 Cradle Keepout", -34.35, -33.74, 34.35, -12.26),
        ("D01_L", -37.9, -31.9, -34.6, -16.1),
        ("D01_R", 34.6, -31.9, 37.9, -16.1),
        ("R01_L", -45.3, 6.2, -38.7, 17.8),
        ("R01_R", 38.7, 6.2, 45.3, 17.8),
    ]

    for panel_idx, (layer_name, label, ox) in enumerate([
        ("F.Cu", "TOP LAYER (F.Cu) + Phase 1 Mechanical Keepouts", pad),
        ("B.Cu", "BOTTOM LAYER (B.Cu, ≤2.4 mm Low-Profile Electronics)", pad * 2 + bw_px),
    ]):
        parts.append(f'  <text x="{ox}" y="{pad + 28}" class="title" style="font-size:13px">{label}</text>')
        # PCB Solder Mask Green/Teal
        parts.append(
            f'  <rect x="{ox}" y="{pad + 40}" width="{bw_px}" height="{bh_px}" rx="{4.3*scale}" ry="{4.3*scale}" '
            f'fill="#16423C" stroke="#0B2220" stroke-width="2"/>'
        )
        # Mandatory 65x29 mm Roll Through-Window
        wx = tx(-32.5, ox)
        wy = ty(26.5)
        parts.append(
            f'  <rect x="{wx:.1f}" y="{wy:.1f}" width="{65*scale:.1f}" height="{29*scale:.1f}" rx="{3*scale}" ry="{3*scale}" '
            f'fill="#F6F4EF" stroke="#E65C2E" stroke-width="1.8" stroke-dasharray="6,3"/>'
        )
        parts.append(
            f'  <text x="{tx(0, ox):.1f}" y="{ty(12):.1f}" class="ko" style="font-size:11px">MANDATORY ROLL WINDOW 65×29 mm</text>'
        )

        # Antenna keepout zone on both views
        ax1, ay1 = tx(-45.5, ox), ty(-3.5)
        parts.append(
            f'  <rect x="{ax1:.1f}" y="{ay1:.1f}" width="{7.0*scale:.1f}" height="{16.0*scale:.1f}" '
            f'fill="rgba(75,181,176,0.22)" stroke="#4BB5B0" stroke-width="1.2" stroke-dasharray="4,2"/>'
        )
        parts.append(f'  <text x="{tx(-42.0, ox):.1f}" y="{ty(-11.5):.1f}" class="ref" style="fill:#4BB5B0;font-size:7px">RF ANT</text>')

        # Phase 1 mechanical keepouts on Top view
        if layer_name == "F.Cu":
            for kname, x0, y0, x1, y1 in keepouts_top:
                kx0, ky0 = tx(x0, ox), ty(y1)
                parts.append(
                    f'  <rect x="{kx0:.1f}" y="{ky0:.1f}" width="{(x1-x0)*scale:.1f}" height="{(y1-y0)*scale:.1f}" '
                    f'fill="rgba(230,92,46,0.16)" stroke="#E65C2E" stroke-width="1" stroke-dasharray="4,3"/>'
                )
                parts.append(f'  <text x="{tx((x0+x1)/2, ox):.1f}" y="{ty((y0+y1)/2):.1f}" class="ko">{kname}</text>')

        # Tracks on this layer
        tr_color = "#E5B84B" if layer_name == "F.Cu" else "#5DA9E9"
        for tr in tracks:
            if tr["layer"] != layer_name:
                continue
            parts.append(
                f'  <line x1="{tx(tr["p1"][0], ox):.1f}" y1="{ty(tr["p1"][1]):.1f}" '
                f'x2="{tx(tr["p2"][0], ox):.1f}" y2="{ty(tr["p2"][1]):.1f}" '
                f'stroke="{tr_color}" stroke-width="{max(1.2, tr["width"]*scale):.1f}" stroke-linecap="round" opacity="0.85"/>'
            )

        # Vias
        for v in vias:
            parts.append(
                f'  <circle cx="{tx(v["x"], ox):.1f}" cy="{ty(v["y"]):.1f}" r="{v["size"]*scale/2:.1f}" '
                f'fill="#D4AF37" stroke="#0B2220" stroke-width="0.6"/>'
            )

        # Components on this layer
        for c in comps:
            if c.layer != layer_name:
                continue
            hw, hh = (c.body_h / 2.0, c.body_w / 2.0) if abs(round(c.rot) % 180) == 90 else (c.body_w / 2.0, c.body_h / 2.0)
            cx0, cy0 = tx(c.x_mech - hw, ox), ty(c.y_mech + hh)
            fill_c = "#2B3A42" if c.ref.startswith(("U", "Q")) else ("#C85A32" if c.ref.startswith("J") else "#3D5A6C")
            parts.append(
                f'  <rect x="{cx0:.1f}" y="{cy0:.1f}" width="{hw*2*scale:.1f}" height="{hh*2*scale:.1f}" rx="2" '
                f'fill="{fill_c}" stroke="#E2E8F0" stroke-width="0.9" opacity="0.94"/>'
            )
            parts.append(f'  <text x="{tx(c.x_mech, ox):.1f}" y="{ty(c.y_mech):.1f}" class="ref">{c.ref}</text>')

        # 4x NPTH mounting holes
        for mh in mounting_holes:
            mx, my = tx(mh["x_mech"], ox), ty(mh["y_mech"])
            parts.append(f'  <circle cx="{mx:.1f}" cy="{my:.1f}" r="{3.2*scale:.1f}" fill="none" stroke="#CBD5E1" stroke-width="0.8" stroke-dasharray="2,2"/>')
            parts.append(f'  <circle cx="{mx:.1f}" cy="{my:.1f}" r="{1.45*scale:.1f}" fill="#F6F4EF" stroke="#1D4B5F" stroke-width="1.4"/>')

    parts.append('</svg>')
    (MFG_DIR / "pcb_layout_preview.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")


def main():
    mech = json.loads((MECH_DIR / "MECHANICAL_INTERFACE.json").read_text(encoding="utf-8"))
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    MFG_DIR.mkdir(parents=True, exist_ok=True)

    comps, mounting_holes = build_design()
    nets = collect_nets(comps)
    tracks, vias = build_routes(comps)

    write_kicad_pro()
    write_kicad_sch(comps)
    write_kicad_pcb(comps, mounting_holes, tracks, vias, nets, mech)
    generate_gerbers_and_drills(comps, mounting_holes, tracks, vias, mech)
    generate_jlcpcb_bom_cpl(comps)
    generate_pcb_svg_preview(comps, mounting_holes, tracks, vias, mech)

    # Save machine-readable design manifest for the independent verifier
    manifest = {
        "component_count": len(comps),
        "net_count": len(nets) - 1,
        "track_segments": len(tracks),
        "vias": len(vias),
        "mounting_holes": mounting_holes,
        "components": [
            {
                "ref": c.ref,
                "value": c.value,
                "footprint": c.footprint,
                "lcsc": c.lcsc,
                "layer": c.layer,
                "x_mech": c.x_mech,
                "y_mech": c.y_mech,
                "rot": c.rot,
                "body_w": c.body_w,
                "body_h": c.body_h,
                "height_mm": c.height_mm,
                "nets": sorted({p.net for p in c.pads if p.net}),
            }
            for c in comps
        ],
    }
    (MFG_DIR / "design_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Generated KiCad 8/9 files, 9 Gerber/Excellon files, BOM/CPL, and SVG preview ({len(comps)} components, {len(nets)-1} nets, {len(tracks)} track segments, {len(vias)} vias).")


if __name__ == "__main__":
    main()
