#!/usr/bin/env python3
"""MailGuard Phase 2 Dual-Board KiCad 8/9 Generator.

Generates complete, mechanically aligned KiCad 8 projects (.kicad_pro,
.kicad_sch, .kicad_pcb), RS-274X Gerbers, Excellon drill files, JLCPCB
BOM/CPL production CSVs, and clean SVG visual inspection diagrams for:
  1. Outdoor Sensor PCB (60.0 x 38.0 x 1.0 mm, B.Cu-only low-profile)
  2. Indoor Dock PCB    (48.0 x 48.0 x 1.6 mm, F.Cu+B.Cu)

All outlines, mounting holes, keepouts, and electromechanical coordinates
are loaded directly from docs/MECHANICAL_INTERFACE.json (Phase 1 baseline).
"""

from __future__ import annotations

import csv
import html
import json
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MECH_PATH = ROOT / "docs" / "MECHANICAL_INTERFACE.json"
OUTDOOR_DIR = ROOT / "hardware" / "field-sensor-pcb"
INDOOR_DIR = ROOT / "hardware" / "indoor-dock-pcb"

BOARD_ORIGIN_X = 100.0
BOARD_ORIGIN_Y = 100.0


def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"mailguard.creativeguild.{seed}"))


def cad_to_kicad(cad_x: float, cad_y: float) -> tuple[float, float]:
    """Convert Phase 1 CAD coordinates (+X right, +Y rear) to KiCad (+X right, +Y down)."""
    return (round(BOARD_ORIGIN_X + cad_x, 4), round(BOARD_ORIGIN_Y - cad_y, 4))


@dataclass
class PadSpec:
    num: str
    dx: float
    dy: float
    w: float
    h: float
    net: str
    pad_type: str = "smd"  # smd | thru_hole | np_thru_hole
    drill: float = 0.0
    shape: str = "rect"  # rect | circle | oval


@dataclass
class ComponentSpec:
    ref: str
    value: str
    footprint: str
    lcsc: str
    cad_x: float
    cad_y: float
    rot: float = 0.0
    side: str = "F"  # "F" (F.Cu) or "B" (B.Cu)
    height_mm: float = 0.6
    body_w: float = 2.0
    body_h: float = 1.2
    description: str = ""
    pads: list[PadSpec] = field(default_factory=list)


@dataclass
class TrackSpec:
    net: str
    layer: str  # F.Cu or B.Cu
    width: float
    pts_cad: list[tuple[float, float]]


@dataclass
class ViaSpec:
    net: str
    cad_x: float
    cad_y: float
    size: float = 0.6
    drill: float = 0.3


@dataclass
class BoardSpec:
    name: str
    title: str
    rev: str
    width: float
    height: float
    thickness: float
    mounting_holes_cad: list[tuple[float, float]]
    npth_d: float
    post_od: float
    bottom_only: bool
    components: list[ComponentSpec]
    tracks: list[TrackSpec]
    vias: list[ViaSpec]
    keepout_zones_cad: list[tuple[str, float, float, float, float]]  # label, x1, y1, x2, y2
    nets: list[str] = field(default_factory=list)


def make_2pin_smd(net1: str, net2: str, pitch: float = 1.5, pw: float = 0.7, ph: float = 0.8) -> list[PadSpec]:
    return [
        PadSpec("1", -pitch / 2, 0.0, pw, ph, net1),
        PadSpec("2", pitch / 2, 0.0, pw, ph, net2),
    ]


def make_sot23_3(net1: str, net2: str, net3: str) -> list[PadSpec]:
    return [
        PadSpec("1", -0.95, 1.0, 0.6, 0.7, net1),
        PadSpec("2", 0.95, 1.0, 0.6, 0.7, net2),
        PadSpec("3", 0.0, -1.0, 0.6, 0.7, net3),
    ]


def make_header_smd(nets: list[str], pitch: float = 1.27, pw: float = 0.75, ph: float = 1.5) -> list[PadSpec]:
    n = len(nets)
    start = -((n - 1) * pitch) / 2.0
    return [PadSpec(str(i + 1), round(start + i * pitch, 3), 0.0, pw, ph, net) for i, net in enumerate(nets)]


def make_tact_6x6(net_a: str, net_b: str) -> list[PadSpec]:
    return [
        PadSpec("1", -3.25, -2.25, 1.4, 1.1, net_a),
        PadSpec("2", 3.25, -2.25, 1.4, 1.1, net_a),
        PadSpec("3", -3.25, 2.25, 1.4, 1.1, net_b),
        PadSpec("4", 3.25, 2.25, 1.4, 1.1, net_b),
    ]


def build_outdoor_board(mech: dict) -> BoardSpec:
    opcb = mech["outdoor"]["pcb"]
    w, h, t = opcb["wh_t"]
    holes = [tuple(p) for p in opcb["centres_xy"]]

    # All components on B.Cu ONLY (bottom_only=True), height <= 1.0 mm over AA cells
    comps: list[ComponentSpec] = [
        # Core ultra-low-profile ESP32-C3FH4 bare QFN-32 (0.85 mm height!) in central valley
        ComponentSpec(
            ref="U1", value="ESP32-C3FH4", footprint="Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm",
            lcsc="C2858491", cad_x=3.0, cad_y=0.0, rot=0, side="B", height_mm=0.85, body_w=5.0, body_h=5.0,
            description="ESP32-C3 RISC-V Wi-Fi/BLE/ESP-NOW SoC 4MB Flash QFN-32 (0.85mm)",
            pads=[
                PadSpec("1", -2.4, -1.75, 0.7, 0.28, "3V3"),
                PadSpec("2", -2.4, -1.25, 0.7, 0.28, "RF_ANT"),
                PadSpec("3", -2.4, -0.75, 0.7, 0.28, "3V3"),
                PadSpec("4", -2.4, -0.25, 0.7, 0.28, "BAT_ADC"),
                PadSpec("5", -2.4, 0.25, 0.7, 0.28, "BAT_MEAS_EN_N"),
                PadSpec("6", -2.4, 0.75, 0.7, 0.28, "REED_WAKE"),
                PadSpec("7", -2.4, 1.25, 0.7, 0.28, "VL53_GPIO1"),
                PadSpec("8", -2.4, 1.75, 0.7, 0.28, "EN"),
                PadSpec("9", -1.75, 2.4, 0.28, 0.7, "I2C_SDA"),
                PadSpec("10", -1.25, 2.4, 0.28, 0.7, "I2C_SCL"),
                PadSpec("11", -0.75, 2.4, 0.28, 0.7, "VL53_XSHUT"),
                PadSpec("12", -0.25, 2.4, 0.28, 0.7, "SENS_PWR_EN_N"),
                PadSpec("13", 0.25, 2.4, 0.28, 0.7, "STATUS_LED"),
                PadSpec("14", 0.75, 2.4, 0.28, 0.7, "BOOT_GPIO9"),
                PadSpec("15", 1.25, 2.4, 0.28, 0.7, "3V3"),
                PadSpec("16", 1.75, 2.4, 0.28, 0.7, "GND"),
                PadSpec("17", 2.4, 1.75, 0.7, 0.28, "USB_DN"),
                PadSpec("18", 2.4, 1.25, 0.7, 0.28, "USB_DP"),
                PadSpec("19", 2.4, 0.75, 0.7, 0.28, "XTAL_P"),
                PadSpec("20", 2.4, 0.25, 0.7, 0.28, "XTAL_N"),
                PadSpec("21", 2.4, -0.25, 0.7, 0.28, "3V3"),
                PadSpec("22", 2.4, -0.75, 0.7, 0.28, "GND"),
                PadSpec("33", 0.0, 0.0, 3.2, 3.2, "GND"),
            ],
        ),
        # 40 MHz Crystal (2016 SMD, 0.55 mm height)
        ComponentSpec(
            ref="Y1", value="40MHz_10pF", footprint="Crystal:Crystal_SMD_2016-4Pin_2.0x1.6mm",
            lcsc="C9006", cad_x=9.5, cad_y=0.5, side="B", height_mm=0.55, body_w=2.0, body_h=1.6,
            description="40MHz +/-10ppm crystal for ESP32-C3 RF",
            pads=[
                PadSpec("1", -0.7, -0.5, 0.6, 0.5, "XTAL_P"),
                PadSpec("2", 0.7, -0.5, 0.6, 0.5, "GND"),
                PadSpec("3", 0.7, 0.5, 0.6, 0.5, "XTAL_N"),
                PadSpec("4", -0.7, 0.5, 0.6, 0.5, "GND"),
            ],
        ),
        # TPS63900 ultra-low-Iq (75nA) Buck-Boost converter (WSON-10, 0.80 mm)
        ComponentSpec(
            ref="U2", value="TPS63900DSKR", footprint="Package_SON:WSON-10-1EP_2.5x2.5mm_P0.5mm",
            lcsc="C2891378", cad_x=-10.0, cad_y=0.0, side="B", height_mm=0.80, body_w=2.5, body_h=2.5,
            description="75nA Iq Buck-Boost 1.8-5.5V to 3.3V (2xAA supply)",
            pads=[
                PadSpec("1", -1.1, -1.0, 0.6, 0.28, "VBAT"),
                PadSpec("2", -1.1, -0.5, 0.6, 0.28, "SW1"),
                PadSpec("3", -1.1, 0.0, 0.6, 0.28, "GND"),
                PadSpec("4", -1.1, 0.5, 0.6, 0.28, "SW2"),
                PadSpec("5", -1.1, 1.0, 0.6, 0.28, "3V3"),
                PadSpec("6", 1.1, 1.0, 0.6, 0.28, "3V3"),
                PadSpec("7", 1.1, 0.5, 0.6, 0.28, "CFG1"),
                PadSpec("8", 1.1, 0.0, 0.6, 0.28, "GND"),
                PadSpec("9", 1.1, -0.5, 0.6, 0.28, "VBAT"),
                PadSpec("10", 1.1, -1.0, 0.6, 0.28, "VBAT"),
                PadSpec("11", 0.0, 0.0, 1.3, 1.6, "GND"),
            ],
        ),
        # 2.2 uH Low-profile inductor (2016 SMD, 1.0 mm, in central valley between AA cells)
        ComponentSpec(
            ref="L1", value="2.2uH_1.5A", footprint="Inductor_SMD:L_2016_2016Metric",
            lcsc="C408335", cad_x=-14.5, cad_y=0.0, side="B", height_mm=1.0, body_w=2.0, body_h=1.6,
            description="2.2uH shielded power inductor for TPS63900",
            pads=make_2pin_smd("SW1", "SW2", 1.5, 0.8, 1.4),
        ),
        # P-MOSFET Load Switch for VL53L0X 3V3_SENS (0 uA in sleep)
        ComponentSpec(
            ref="Q1", value="SI2301CDS", footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C10487", cad_x=-4.5, cad_y=-10.5, side="B", height_mm=0.95, body_w=2.9, body_h=2.4,
            description="P-MOSFET high-side load switch for VL53L0X sensor rail",
            pads=make_sot23_3("SENS_PWR_EN_N", "3V3", "3V3_SENS"),
        ),
        # P-MOSFET Load Switch for Battery ADC Divider (0 uA in sleep)
        ComponentSpec(
            ref="Q2", value="SI2301CDS", footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C10487", cad_x=-15.5, cad_y=6.5, side="B", height_mm=0.95, body_w=2.9, body_h=2.4,
            description="P-MOSFET switched battery voltage divider gate",
            pads=make_sot23_3("BAT_MEAS_EN_N", "VBAT", "VBAT_DIV_TOP"),
        ),
        # Power & Decoupling Capacitors (0603, 0.8 mm height)
        ComponentSpec("C1", "22uF_10V", "Capacitor_SMD:C_0603_1608Metric", "C59461", -10.0, 4.0, 0, "B", 0.8, 1.6, 0.8, "VBAT input bulk cap", make_2pin_smd("VBAT", "GND")),
        ComponentSpec("C2", "22uF_10V", "Capacitor_SMD:C_0603_1608Metric", "C59461", -6.0, 4.0, 0, "B", 0.8, 1.6, 0.8, "3V3 output bulk cap", make_2pin_smd("3V3", "GND")),
        ComponentSpec("C3", "10uF_10V", "Capacitor_SMD:C_0603_1608Metric", "C19702", -2.5, 4.0, 0, "B", 0.8, 1.6, 0.8, "ESP32-C3 3V3 decoupling", make_2pin_smd("3V3", "GND")),
        ComponentSpec("C4", "100nF", "Capacitor_SMD:C_0402_1005Metric", "C1525", 1.0, 4.0, 0, "B", 0.5, 1.0, 0.5, "ESP32-C3 HF bypass", make_2pin_smd("3V3", "GND", 1.0, 0.5, 0.6)),
        ComponentSpec("C5", "1uF", "Capacitor_SMD:C_0402_1005Metric", "C52923", -2.5, -4.5, 0, "B", 0.5, 1.0, 0.5, "EN RC reset delay cap", make_2pin_smd("EN", "GND", 1.0, 0.5, 0.6)),
        ComponentSpec("C6", "100nF", "Capacitor_SMD:C_0402_1005Metric", "C1525", -15.5, 10.5, 0, "B", 0.5, 1.0, 0.5, "Battery ADC filter cap", make_2pin_smd("BAT_ADC", "GND", 1.0, 0.5, 0.6)),
        ComponentSpec("C7", "10nF", "Capacitor_SMD:C_0402_1005Metric", "C15195", -9.5, -14.0, 0, "B", 0.5, 1.0, 0.5, "Reed switch debounce cap", make_2pin_smd("REED_WAKE", "GND", 1.0, 0.5, 0.6)),
        ComponentSpec("C8", "10pF", "Capacitor_SMD:C_0402_1005Metric", "C32949", 12.5, -1.0, 0, "B", 0.5, 1.0, 0.5, "40MHz XTAL load cap P", make_2pin_smd("XTAL_P", "GND", 1.0, 0.5, 0.6)),
        ComponentSpec("C9", "10pF", "Capacitor_SMD:C_0402_1005Metric", "C32949", 12.5, 2.0, 0, "B", 0.5, 1.0, 0.5, "40MHz XTAL load cap N", make_2pin_smd("XTAL_N", "GND", 1.0, 0.5, 0.6)),
        ComponentSpec("C10", "4.7uF", "Capacitor_SMD:C_0603_1608Metric", "C19666", -1.5, -10.5, 0, "B", 0.8, 1.6, 0.8, "Switched 3V3_SENS rail bypass", make_2pin_smd("3V3_SENS", "GND")),
        # RF Pi-Matching Network + 2.4GHz PCB Meander Antenna
        ComponentSpec("L2", "2.7nH", "Inductor_SMD:L_0402_1005Metric", "C76821", 15.5, -1.5, 0, "B", 0.5, 1.0, 0.5, "RF matching series inductor", make_2pin_smd("RF_ANT", "ANT_FEED", 1.0, 0.5, 0.6)),
        ComponentSpec("C11", "1.5pF", "Capacitor_SMD:C_0402_1005Metric", "C1550", 15.5, -4.0, 0, "B", 0.5, 1.0, 0.5, "RF matching shunt cap 1", make_2pin_smd("RF_ANT", "GND", 1.0, 0.5, 0.6)),
        ComponentSpec("C12", "1.0pF", "Capacitor_SMD:C_0402_1005Metric", "C1549", 18.0, -4.0, 0, "B", 0.5, 1.0, 0.5, "RF matching shunt cap 2", make_2pin_smd("ANT_FEED", "GND", 1.0, 0.5, 0.6)),
        ComponentSpec("ANT1", "2.4GHz_PCB_IFA", "RF_Antenna:Texas_SWRA117D_2.4GHz_Left", "N/A", 23.0, 0.0, 0, "B", 0.05, 6.0, 15.0, "2.4GHz PCB inverted-F meander antenna", make_2pin_smd("ANT_FEED", "GND", 3.0, 1.0, 1.0)),
        # Resistors (0402, 0.45 mm)
        ComponentSpec("R1", "1M", "Resistor_SMD:R_0402_1005Metric", "C26083", -12.0, -14.0, 0, "B", 0.45, 1.0, 0.5, "Ultra-low-leakage reed pull-up", make_2pin_smd("3V3", "REED_WAKE", 1.0, 0.5, 0.6)),
        ComponentSpec("R2", "10k", "Resistor_SMD:R_0402_1005Metric", "C25744", -2.5, -2.5, 0, "B", 0.45, 1.0, 0.5, "ESP32-C3 EN pull-up", make_2pin_smd("3V3", "EN", 1.0, 0.5, 0.6)),
        ComponentSpec("R3", "10k", "Resistor_SMD:R_0402_1005Metric", "C25744", 5.5, 4.5, 0, "B", 0.45, 1.0, 0.5, "BOOT GPIO9 pull-up", make_2pin_smd("3V3", "BOOT_GPIO9", 1.0, 0.5, 0.6)),
        ComponentSpec("R4", "200k_1%", "Resistor_SMD:R_0402_1005Metric", "C25764", -18.5, 8.5, 0, "B", 0.45, 1.0, 0.5, "Battery divider top 200k", make_2pin_smd("VBAT_DIV_TOP", "BAT_ADC", 1.0, 0.5, 0.6)),
        ComponentSpec("R5", "200k_1%", "Resistor_SMD:R_0402_1005Metric", "C25764", -18.5, 10.5, 0, "B", 0.45, 1.0, 0.5, "Battery divider bottom 200k", make_2pin_smd("BAT_ADC", "GND", 1.0, 0.5, 0.6)),
        ComponentSpec("R6", "4.7k", "Resistor_SMD:R_0402_1005Metric", "C25900", 2.0, -10.5, 0, "B", 0.45, 1.0, 0.5, "I2C SDA pull-up to 3V3_SENS", make_2pin_smd("3V3_SENS", "I2C_SDA", 1.0, 0.5, 0.6)),
        ComponentSpec("R7", "4.7k", "Resistor_SMD:R_0402_1005Metric", "C25900", 4.5, -10.5, 0, "B", 0.45, 1.0, 0.5, "I2C SCL pull-up to 3V3_SENS", make_2pin_smd("3V3_SENS", "I2C_SCL", 1.0, 0.5, 0.6)),
        ComponentSpec("R8", "100k", "Resistor_SMD:R_0402_1005Metric", "C25741", -7.5, -10.5, 0, "B", 0.45, 1.0, 0.5, "Q1 gate pull-up (default OFF in sleep)", make_2pin_smd("3V3", "SENS_PWR_EN_N", 1.0, 0.5, 0.6)),
        ComponentSpec("R9", "100k", "Resistor_SMD:R_0402_1005Metric", "C25741", -12.5, 6.5, 0, "B", 0.45, 1.0, 0.5, "Q2 gate pull-up (default OFF in sleep)", make_2pin_smd("VBAT", "BAT_MEAS_EN_N", 1.0, 0.5, 0.6)),
        ComponentSpec("R10", "51.1k", "Resistor_SMD:R_0402_1005Metric", "C25794", -10.0, -3.5, 0, "B", 0.45, 1.0, 0.5, "TPS63900 CFG1 3.3V output select", make_2pin_smd("CFG1", "GND", 1.0, 0.5, 0.6)),
        ComponentSpec("R11", "1k", "Resistor_SMD:R_0402_1005Metric", "C11702", 8.5, 5.5, 0, "B", 0.45, 1.0, 0.5, "Debug LED current limit", make_2pin_smd("3V3", "LED_A", 1.0, 0.5, 0.6)),
        ComponentSpec("D1", "LED_Green_0603", "LED_SMD:LED_0603_1608Metric", "C72043", 8.5, 8.0, 0, "B", 0.6, 1.6, 0.8, "Low-current debug LED", make_2pin_smd("LED_A", "STATUS_LED")),
        # Interconnects: zero-height SMD solder pads / low-profile FPC pads (0.1mm)
        ComponentSpec(
            ref="J1", value="BAT_2xAA_PADS", footprint="Connector_Wire:SolderWirePad_1x02_P3.81mm_Drill0mm",
            lcsc="N/A", cad_x=-21.0, cad_y=14.0, side="B", height_mm=0.1, body_w=7.5, body_h=3.0,
            description="2xAA series battery wire solder pads (VBAT+, GND)",
            pads=[PadSpec("1", -2.0, 0.0, 2.2, 2.6, "VBAT"), PadSpec("2", 2.0, 0.0, 2.2, 2.6, "GND")],
        ),
        ComponentSpec(
            ref="J3", value="VL53L0X_REED_6P", footprint="Connector_PinHeader_1.27mm:PinHeader_1x06_P1.27mm_Vertical_SMD",
            lcsc="N/A", cad_x=0.0, cad_y=-15.5, side="B", height_mm=0.1, body_w=8.5, body_h=2.5,
            description="6-pin SMD flex/wire pads to vertical VL53L0X daughterboard & external reed",
            pads=make_header_smd(["3V3_SENS", "GND", "I2C_SDA", "I2C_SCL", "VL53_XSHUT", "REED_WAKE"], 1.27, 0.75, 1.8),
        ),
        ComponentSpec(
            ref="SW_REED", value="REED_SMD_OPT", footprint="Switch_Reed:Reed_SMD_10x2.2mm",
            lcsc="C5149257", cad_x=-14.5, cad_y=-16.5, side="B", height_mm=1.0, body_w=10.0, body_h=2.2,
            description="Optional onboard SMD magnetic reed switch pads (front edge)",
            pads=[PadSpec("1", -4.5, 0.0, 1.6, 1.8, "REED_WAKE"), PadSpec("2", 4.5, 0.0, 1.6, 1.8, "GND")],
        ),
        ComponentSpec(
            ref="J4", value="PROG_SWD_USB_6P", footprint="Connector_PinHeader_1.27mm:PinHeader_1x06_P1.27mm_Vertical_SMD",
            lcsc="N/A", cad_x=0.0, cad_y=14.5, side="B", height_mm=0.1, body_w=8.5, body_h=2.5,
            description="6-pin pogo/solder programming pads (3V3, GND, EN, BOOT, USB_DN, USB_DP)",
            pads=make_header_smd(["3V3", "GND", "EN", "BOOT_GPIO9", "USB_DN", "USB_DP"], 1.27, 0.75, 1.8),
        ),
    ]

    tracks: list[TrackSpec] = [
        # Power distribution (0.4 mm wide traces)
        TrackSpec("VBAT", "B.Cu", 0.4, [(-23.0, 14.0), (-23.0, 6.5), (-15.5, 6.5), (-10.0, 4.0), (-10.0, 0.0)]),
        TrackSpec("3V3", "B.Cu", 0.4, [(-10.0, 0.0), (-6.0, 4.0), (-2.5, 4.0), (1.0, 4.0), (3.0, 0.0)]),
        TrackSpec("3V3", "F.Cu", 0.3, [(-4.5, -10.5), (-7.5, -10.5), (-12.0, -14.0)]),
        TrackSpec("3V3_SENS", "B.Cu", 0.35, [(-4.5, -10.5), (-1.5, -10.5), (-3.175, -15.5)]),
        # Buck-boost switch nodes
        TrackSpec("SW1", "B.Cu", 0.4, [(-11.1, 0.5), (-15.25, 0.0)]),
        TrackSpec("SW2", "B.Cu", 0.4, [(-11.1, -0.5), (-13.75, 0.0)]),
        # I2C & sensor control signals (0.2 mm)
        TrackSpec("I2C_SDA", "B.Cu", 0.2, [(1.25, -2.4), (2.0, -10.5), (-0.635, -15.5)]),
        TrackSpec("I2C_SCL", "B.Cu", 0.2, [(1.75, -2.4), (4.5, -10.5), (0.635, -15.5)]),
        TrackSpec("VL53_XSHUT", "B.Cu", 0.2, [(2.25, -2.4), (1.905, -15.5)]),
        TrackSpec("SENS_PWR_EN_N", "B.Cu", 0.2, [(2.75, -2.4), (-4.5, -10.5)]),
        TrackSpec("REED_WAKE", "B.Cu", 0.2, [(0.6, -0.75), (-9.5, -14.0), (-12.0, -14.0), (-14.5, -16.5), (3.175, -15.5)]),
        # Battery sense
        TrackSpec("BAT_MEAS_EN_N", "B.Cu", 0.2, [(0.6, -0.25), (-12.5, 6.5), (-15.5, 6.5)]),
        TrackSpec("BAT_ADC", "B.Cu", 0.2, [(0.6, 0.25), (-15.5, 10.5), (-18.5, 9.5)]),
        # RF 50-ohm feed (0.35 mm)
        TrackSpec("RF_ANT", "B.Cu", 0.35, [(0.6, 1.25), (15.5, -1.5), (15.5, -4.0)]),
        TrackSpec("ANT_FEED", "B.Cu", 0.35, [(16.0, -1.5), (18.0, -4.0), (21.5, 0.0)]),
        # Crystal & programming
        TrackSpec("XTAL_P", "B.Cu", 0.2, [(5.4, -0.75), (8.8, 1.0), (12.5, -1.0)]),
        TrackSpec("XTAL_N", "B.Cu", 0.2, [(5.4, -0.25), (10.2, 0.0), (12.5, 2.0)]),
        TrackSpec("USB_DN", "F.Cu", 0.2, [(5.4, -1.75), (1.905, 14.5)]),
        TrackSpec("USB_DP", "F.Cu", 0.2, [(5.4, -1.25), (3.175, 14.5)]),
        TrackSpec("EN", "F.Cu", 0.2, [(0.6, -1.75), (-2.5, -4.5), (-0.635, 14.5)]),
        TrackSpec("BOOT_GPIO9", "F.Cu", 0.2, [(3.75, -2.4), (5.5, 4.5), (0.635, 14.5)]),
    ]

    vias: list[ViaSpec] = [
        ViaSpec("GND", 3.0, 0.0, 0.6, 0.3),
        ViaSpec("GND", -10.0, 0.0, 0.6, 0.3),
        ViaSpec("3V3", -4.5, -8.5, 0.6, 0.3),
        ViaSpec("USB_DN", 5.5, 8.0, 0.6, 0.3),
        ViaSpec("USB_DP", 7.0, 8.0, 0.6, 0.3),
        ViaSpec("EN", -2.5, 8.0, 0.6, 0.3),
        ViaSpec("BOOT_GPIO9", 4.0, 8.0, 0.6, 0.3),
    ]

    keepouts = [
        ("ANTENNA_KEEPOUT", 20.0, -9.0, 29.5, 9.0),
    ]
    return BoardSpec(
        name="mailguard-field",
        title="MailGuard Outdoor Sensor PCB (60x38x1.0mm, <25uA)",
        rev="1.0",
        width=w, height=h, thickness=t,
        mounting_holes_cad=holes,
        npth_d=opcb["npth_d"],
        post_od=opcb["post_od"],
        bottom_only=True,
        components=comps,
        tracks=tracks,
        vias=vias,
        keepout_zones_cad=keepouts,
    )


def build_indoor_board(mech: dict) -> BoardSpec:
    ipcb = mech["indoor"]["pcb"]
    w, h, t = ipcb["wh_t"]
    holes = [tuple(p) for p in ipcb["centres_xy"]]
    rx, ry = mech["indoor"]["reset"]["centre_xy"]  # [-7, 1]

    comps: list[ComponentSpec] = [
        # ESP32-C3-MINI-1-N4 module (placed in left-rear quadrant, clear of SW1, J1 & servo rail)
        ComponentSpec(
            ref="U1", value="ESP32-C3-MINI-1-N4", footprint="RF_Module:ESP32-C3-MINI-1",
            lcsc="C2838502", cad_x=-11.5, cad_y=11.0, rot=0, side="F", height_mm=2.4, body_w=13.2, body_h=12.0,
            description="ESP32-C3-MINI-1 Wi-Fi/BLE/ESP-NOW 4MB Flash Module",
            pads=[
                PadSpec("1", -6.0, -4.0, 1.2, 0.5, "GND"),
                PadSpec("2", -6.0, -3.2, 1.2, 0.5, "3V3"),
                PadSpec("3", -6.0, -2.4, 1.2, 0.5, "EN"),
                PadSpec("4", -6.0, -1.6, 1.2, 0.5, "BTN_RESET"),
                PadSpec("5", -6.0, -0.8, 1.2, 0.5, "LED_WW_PWM"),
                PadSpec("6", -6.0, 0.0, 1.2, 0.5, "LED_GRN_PWM"),
                PadSpec("7", -6.0, 0.8, 1.2, 0.5, "SERVO_PWM"),
                PadSpec("8", -6.0, 1.6, 1.2, 0.5, "SERVO_PWR_EN"),
                PadSpec("9", 6.0, 1.6, 1.2, 0.5, "BOOT_GPIO9"),
                PadSpec("10", 6.0, 0.8, 1.2, 0.5, "USB_DN"),
                PadSpec("11", 6.0, 0.0, 1.2, 0.5, "USB_DP"),
                PadSpec("12", 6.0, -0.8, 1.2, 0.5, "GND"),
                PadSpec("37", 0.0, 0.0, 4.0, 4.0, "GND"),
            ],
        ),
        # Top Mechanical Reset Tactile Switch — EXACT Phase 1 coordinate (-7.0, +1.0), H=7.0 mm
        ComponentSpec(
            ref="SW1", value="TACT_6x6x7.0mm", footprint="Button_Switch_SMD:SW_SPST_PTS645_6x6x7mm",
            lcsc="C318884", cad_x=float(rx), cad_y=float(ry), rot=0, side="F", height_mm=7.0, body_w=6.0, body_h=6.0,
            description="Top mechanical confirmation reset button (exact Phase 1 (-7,1) H=7.0mm)",
            pads=make_tact_6x6("BTN_RESET", "GND"),
        ),
        # Rear USB-C 5V Power Receptacle (centered X=0, rear lip flush at Y=23.95mm)
        ComponentSpec(
            ref="J1", value="USB_C_Receptacle_Power", footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948", cad_x=0.0, cad_y=20.3, rot=0, side="F", height_mm=3.2, body_w=9.0, body_h=7.3,
            description="USB-C 5V power receptacle (rear aperture aligned X=0)",
            pads=[
                PadSpec("A1", -3.2, -2.8, 0.6, 1.2, "GND"),
                PadSpec("A4", -2.2, -2.8, 0.6, 1.2, "VBUS_RAW"),
                PadSpec("A5", -1.2, -2.8, 0.5, 1.2, "USB_CC1"),
                PadSpec("B5", 1.2, -2.8, 0.5, 1.2, "USB_CC2"),
                PadSpec("B4", 2.2, -2.8, 0.6, 1.2, "VBUS_RAW"),
                PadSpec("B1", 3.2, -2.8, 0.6, 1.2, "GND"),
            ],
        ),
        # Supported USB-C Rear Pigtail / Extension Header (per Phase 1: PCB rear Y=24, mouth Y=31)
        ComponentSpec(
            ref="J1_EXT", value="USB_5V_PIGTAIL_2P", footprint="Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
            lcsc="C157996", cad_x=9.5, cad_y=20.0, side="F", height_mm=5.5, body_w=7.4, body_h=5.7,
            description="Supported 5V rear USB-C pigtail extension header",
            pads=[PadSpec("1", -1.25, 0.0, 1.6, 1.6, "VBUS_RAW", "thru_hole", 0.9, "circle"),
                  PadSpec("2", 1.25, 0.0, 1.6, 1.6, "GND", "thru_hole", 0.9, "circle")],
        ),
        # 1.5A Resettable PPTC Polyfuse + 5V TVS Diode
        ComponentSpec("F1", "PPTC_1.5A_1206", "Fuse:Fuse_1206_3216Metric", "C70072", 3.5, 14.5, 0, "F", 0.9, 3.2, 1.6, "1.5A resettable fuse for 5V input", make_2pin_smd("VBUS_RAW", "5V_PROT", 2.6, 1.1, 1.6)),
        ComponentSpec("D1", "SMBJ5.0A", "Diode_SMD:D_SMB", "C22552", 9.0, 14.5, 0, "F", 2.2, 4.5, 3.6, "5V TVS transient voltage suppressor", make_2pin_smd("5V_PROT", "GND", 3.8, 1.8, 2.2)),
        # AP2112K-3.3 600mA LDO
        ComponentSpec(
            ref="U2", value="AP2112K-3.3TRG1", footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C51118", cad_x=3.0, cad_y=8.5, side="F", height_mm=1.2, body_w=2.9, body_h=2.8,
            description="600mA 3.3V LDO regulator for ESP32-C3",
            pads=[
                PadSpec("1", -0.95, 1.1, 0.6, 0.8, "5V_PROT"),
                PadSpec("2", 0.0, 1.1, 0.6, 0.8, "GND"),
                PadSpec("3", 0.95, 1.1, 0.6, 0.8, "5V_PROT"),
                PadSpec("5", -0.95, -1.1, 0.6, 0.8, "3V3"),
            ],
        ),
        # 470uF Low-ESR Polymer Bulk Cap for Servo Peak/Stall Current (away from servo rail!)
        ComponentSpec(
            ref="C_BULK", value="470uF_10V_LowESR", footprint="Capacitor_SMD:CP_Elec_6.3x5.8",
            lcsc="C134740", cad_x=13.5, cad_y=8.5, side="F", height_mm=5.8, body_w=6.6, body_h=6.6,
            description="470uF bulk reservoir capacitor for micro servo startup surge",
            pads=[PadSpec("1", -2.2, 0.0, 2.4, 1.6, "5V_PROT"), PadSpec("2", 2.2, 0.0, 2.4, 1.6, "GND")],
        ),
        # High-side Servo Power Gate (Q1 SI2301CDS + Q2 2N7002 level shifter + D2 SS34 flyback)
        ComponentSpec("Q1", "SI2301CDS", "Package_TO_SOT_SMD:SOT-23", "C10487", 12.0, -2.5, 0, "F", 1.1, 2.9, 2.4, "High-side P-MOSFET cutting idle servo power", make_sot23_3("SERVO_GATE_N", "5V_PROT", "V_SERVO")),
        ComponentSpec("Q2", "2N7002", "Package_TO_SOT_SMD:SOT-23", "C8545", 7.0, -2.5, 0, "F", 1.1, 2.9, 2.4, "N-MOSFET gate driver for Q1", make_sot23_3("SERVO_PWR_EN", "GND", "SERVO_GATE_N")),
        ComponentSpec("D2", "SS34", "Diode_SMD:D_SMA", "C8678", 16.5, -2.5, 0, "F", 2.1, 4.3, 2.6, "Servo inductive flyback Schottky diode", make_2pin_smd("V_SERVO", "GND", 3.6, 1.6, 1.8)),
        # 3-Pin Flag Servo Header (compatible with 3.7g micro servo & SG90 PWM 50Hz)
        ComponentSpec(
            ref="J2", value="SERVO_3P_PWM", footprint="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
            lcsc="C492401", cad_x=16.0, cad_y=-10.0, side="F", height_mm=6.0, body_w=7.6, body_h=2.5,
            description="3-pin 50Hz PWM servo header (V_SERVO, GND, SERVO_PWM)",
            pads=[
                PadSpec("1", -2.54, 0.0, 1.7, 1.7, "GND", "thru_hole", 1.0, "circle"),
                PadSpec("2", 0.0, 0.0, 1.7, 1.7, "V_SERVO", "thru_hole", 1.0, "circle"),
                PadSpec("3", 2.54, 0.0, 1.7, 1.7, "SERVO_PWM_OUT", "thru_hole", 1.0, "circle"),
            ],
        ),
        # Dual-Color Front LED Drivers (Warm White + Green) + Onboard Bench LEDs + 3-pin Front Header
        ComponentSpec("Q3", "AO3400A", "Package_TO_SOT_SMD:SOT-23", "C20917", -5.5, -13.5, 0, "F", 1.1, 2.9, 2.4, "Low-side PWM N-MOSFET for warm-white/amber LED", make_sot23_3("LED_WW_PWM", "GND", "LED_WW_K")),
        ComponentSpec("Q4", "AO3400A", "Package_TO_SOT_SMD:SOT-23", "C20917", 5.5, -13.5, 0, "F", 1.1, 2.9, 2.4, "Low-side PWM N-MOSFET for green status LED", make_sot23_3("LED_GRN_PWM", "GND", "LED_GRN_K")),
        ComponentSpec("D3", "LED_WarmWhite_0805", "LED_SMD:LED_0805_2012Metric", "C2296", -10.5, -18.5, 0, "F", 0.8, 2.0, 1.25, "Onboard warm-white bench indicator LED", make_2pin_smd("LED_WW_A", "LED_WW_K", 2.0, 0.9, 1.2)),
        ComponentSpec("D4", "LED_Green_0805", "LED_SMD:LED_0805_2012Metric", "C2297", 10.5, -18.5, 0, "F", 0.8, 2.0, 1.25, "Onboard green bench indicator LED", make_2pin_smd("LED_GRN_A", "LED_GRN_K", 2.0, 0.9, 1.2)),
        ComponentSpec(
            ref="J3", value="FRONT_LED_BAR_3P", footprint="Connector_JST:JST_PH_B3B-PH-K_1x03_P2.00mm_Vertical",
            lcsc="C131337", cad_x=0.0, cad_y=-19.5, side="F", height_mm=6.0, body_w=7.9, body_h=4.5,
            description="3-pin front warm-white/green diffuser LED carrier header",
            pads=[
                PadSpec("1", -2.0, 0.0, 1.5, 1.5, "3V3", "thru_hole", 0.8, "circle"),
                PadSpec("2", 0.0, 0.0, 1.5, 1.5, "LED_WW_K", "thru_hole", 0.8, "circle"),
                PadSpec("3", 2.0, 0.0, 1.5, 1.5, "LED_GRN_K", "thru_hole", 0.8, "circle"),
            ],
        ),
        # USB-Serial/JTAG + BOOT Programming Header
        ComponentSpec(
            ref="J4", value="PROG_USB_6P", footprint="Connector_PinHeader_1.27mm:PinHeader_1x06_P1.27mm_Vertical_SMD",
            lcsc="N/A", cad_x=-15.5, cad_y=-8.5, side="F", height_mm=0.2, body_w=8.5, body_h=2.5,
            description="6-pin native USB-Serial/JTAG & BOOT flashing pads",
            pads=make_header_smd(["3V3", "GND", "EN", "BOOT_GPIO9", "USB_DN", "USB_DP"], 1.27, 0.75, 1.8),
        ),
        # Passive components (0603 SMD)
        ComponentSpec("R1", "5.1k_1%", "Resistor_SMD:R_0603_1608Metric", "C23186", -3.5, 15.0, 0, "F", 0.5, 1.6, 0.8, "USB-C CC1 5.1k pull-down", make_2pin_smd("USB_CC1", "GND")),
        ComponentSpec("R2", "5.1k_1%", "Resistor_SMD:R_0603_1608Metric", "C23186", 0.0, 15.0, 0, "F", 0.5, 1.6, 0.8, "USB-C CC2 5.1k pull-down", make_2pin_smd("USB_CC2", "GND")),
        ComponentSpec("R3", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", -16.5, 2.0, 0, "F", 0.5, 1.6, 0.8, "Reset button pull-up", make_2pin_smd("3V3", "BTN_RESET")),
        ComponentSpec("R4", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", -20.5, 3.0, 0, "F", 0.5, 1.6, 0.8, "ESP32-C3 EN pull-up", make_2pin_smd("3V3", "EN")),
        ComponentSpec("R5", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", -16.5, -1.0, 0, "F", 0.5, 1.6, 0.8, "BOOT GPIO9 pull-up", make_2pin_smd("3V3", "BOOT_GPIO9")),
        ComponentSpec("R6", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 9.5, 1.0, 0, "F", 0.5, 1.6, 0.8, "Q1 servo power gate pull-up", make_2pin_smd("5V_PROT", "SERVO_GATE_N")),
        ComponentSpec("R7", "330", "Resistor_SMD:R_0603_1608Metric", "C23138", 12.0, -7.0, 0, "F", 0.5, 1.6, 0.8, "Servo PWM series protection", make_2pin_smd("SERVO_PWM", "SERVO_PWM_OUT")),
        ComponentSpec("R8", "47", "Resistor_SMD:R_0603_1608Metric", "C23182", -10.5, -15.5, 0, "F", 0.5, 1.6, 0.8, "Warm-white LED current limit", make_2pin_smd("3V3", "LED_WW_A")),
        ComponentSpec("R9", "47", "Resistor_SMD:R_0603_1608Metric", "C23182", 10.5, -15.5, 0, "F", 0.5, 1.6, 0.8, "Green LED current limit", make_2pin_smd("3V3", "LED_GRN_A")),
        ComponentSpec("C1", "10uF_10V", "Capacitor_SMD:C_0603_1608Metric", "C19702", 3.0, 4.5, 0, "F", 0.8, 1.6, 0.8, "LDO input decoupling", make_2pin_smd("5V_PROT", "GND")),
        ComponentSpec("C2", "10uF_10V", "Capacitor_SMD:C_0603_1608Metric", "C19702", -0.5, 4.5, 0, "F", 0.8, 1.6, 0.8, "LDO 3V3 output decoupling", make_2pin_smd("3V3", "GND")),
        ComponentSpec("C3", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", -3.5, 4.5, 0, "F", 0.5, 1.6, 0.8, "ESP32-C3 HF bypass", make_2pin_smd("3V3", "GND")),
        ComponentSpec("C4", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", -20.5, 6.0, 0, "F", 0.5, 1.6, 0.8, "EN RC reset cap", make_2pin_smd("EN", "GND")),
        ComponentSpec("C5", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", -13.0, 1.0, 0, "F", 0.5, 1.6, 0.8, "Reset switch RC debounce", make_2pin_smd("BTN_RESET", "GND")),
    ]

    tracks: list[TrackSpec] = [
        # High-current 5V power bus (0.6 mm wide)
        TrackSpec("VBUS_RAW", "F.Cu", 0.6, [(0.0, 19.5), (7.25, 19.5), (2.2, 14.5)]),
        TrackSpec("5V_PROT", "F.Cu", 0.6, [(4.8, 14.5), (9.0, 14.5), (11.3, 8.5), (3.0, 8.5), (12.0, -2.5)]),
        TrackSpec("V_SERVO", "F.Cu", 0.6, [(12.0, -2.5), (16.5, -2.5), (16.0, -10.0)]),
        TrackSpec("3V3", "F.Cu", 0.4, [(2.05, 9.6), (-0.5, 4.5), (-3.5, 4.5), (-15.0, 15.7)]),
        TrackSpec("3V3", "B.Cu", 0.4, [(-0.5, 4.5), (-2.0, -19.5), (-10.5, -15.5), (10.5, -15.5)]),
        # USB CC pull-downs
        TrackSpec("USB_CC1", "F.Cu", 0.25, [(-1.2, 23.3), (-3.5, 15.0)]),
        TrackSpec("USB_CC2", "F.Cu", 0.25, [(1.2, 23.3), (0.0, 15.0)]),
        # Signals
        TrackSpec("BTN_RESET", "F.Cu", 0.25, [(-15.0, 14.1), (-16.5, 2.0), (-13.0, 1.0), (-10.25, 3.25)]),
        TrackSpec("LED_WW_PWM", "B.Cu", 0.25, [(-15.0, 13.3), (-5.5, -13.5)]),
        TrackSpec("LED_GRN_PWM", "B.Cu", 0.25, [(-15.0, 12.5), (5.5, -13.5)]),
        TrackSpec("LED_WW_K", "F.Cu", 0.3, [(-5.5, -12.5), (-9.5, -18.5), (0.0, -19.5)]),
        TrackSpec("LED_GRN_K", "F.Cu", 0.3, [(5.5, -12.5), (9.5, -18.5), (2.0, -19.5)]),
        TrackSpec("SERVO_PWM", "B.Cu", 0.25, [(-15.0, 11.7), (11.25, -7.0)]),
        TrackSpec("SERVO_PWM_OUT", "F.Cu", 0.3, [(12.75, -7.0), (18.54, -10.0)]),
        TrackSpec("SERVO_PWR_EN", "B.Cu", 0.25, [(-15.0, 10.9), (6.05, -3.5)]),
        TrackSpec("SERVO_GATE_N", "F.Cu", 0.25, [(7.0, -1.5), (9.5, 1.0), (11.05, -3.5)]),
        TrackSpec("USB_DN", "B.Cu", 0.2, [(-3.0, 11.7), (-13.6, -8.5)]),
        TrackSpec("USB_DP", "B.Cu", 0.2, [(-3.0, 12.5), (-12.3, -8.5)]),
    ]

    vias: list[ViaSpec] = [
        ViaSpec("GND", -9.0, 12.5, 0.6, 0.3),
        ViaSpec("3V3", -0.5, 4.5, 0.6, 0.3),
        ViaSpec("LED_WW_PWM", -5.5, -11.5, 0.6, 0.3),
        ViaSpec("LED_GRN_PWM", 5.5, -11.5, 0.6, 0.3),
        ViaSpec("SERVO_PWM", 10.5, -7.0, 0.6, 0.3),
        ViaSpec("SERVO_PWR_EN", 5.0, -3.5, 0.6, 0.3),
    ]

    keepouts = [
        ("ESP32_ANTENNA_KEEPOUT", -15.6, 17.5, -2.4, 23.5),
    ]
    return BoardSpec(
        name="mailguard-dock",
        title="MailGuard Indoor Dock PCB (48x48x1.6mm, Flag+LED+USB-C)",
        rev="1.0",
        width=w, height=h, thickness=t,
        mounting_holes_cad=holes,
        npth_d=ipcb["npth_d"],
        post_od=ipcb["post_od"],
        bottom_only=False,
        components=comps,
        tracks=tracks,
        vias=vias,
        keepout_zones_cad=keepouts,
    )


def collect_nets(board: BoardSpec) -> list[str]:
    seen = {"": 0}
    order = [""]
    for c in board.components:
        for p in c.pads:
            if p.net not in seen:
                seen[p.net] = len(order)
                order.append(p.net)
    for tr in board.tracks:
        if tr.net not in seen:
            seen[tr.net] = len(order)
            order.append(tr.net)
    board.nets = order
    return order


def write_kicad_pro(out_dir: Path, board: BoardSpec) -> None:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2, "via_diameter": 0.6, "via_drill": 0.3},
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.45,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": f"{board.name}.kicad_pro", "version": 1},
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
                    "clearance": 0.2,
                    "name": "Power",
                    "track_width": 0.45,
                    "via_diameter": 0.7,
                    "via_drill": 0.35,
                },
            ]
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "text_variables": {"PROJECT": "MailGuard", "REV": board.rev, "LICENSE": "MIT"},
    }
    (out_dir / f"{board.name}.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(out_dir: Path, board: BoardSpec) -> None:
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "mailguard_gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{det_uuid(board.name + ".sch")}")',
        '  (paper "A3")',
        '  (title_block',
        f'    (title "{board.title}")',
        '    (date "2026-12-31")',
        f'    (rev "{board.rev}")',
        '    (company "Creative Guild Contributors (MIT License)")',
        '    (comment 1 "Aligned 1:1 with Phase 1 MECHANICAL_INTERFACE.json")',
        '  )',
        '  (lib_symbols',
    ]

    # Emit one minimal valid lib_symbol per unique component value
    emitted_syms: set[str] = set()
    for c in board.components:
        sym_name = f"MailGuard:{c.ref}_SYM"
        if sym_name in emitted_syms:
            continue
        emitted_syms.add(sym_name)
        n_pins = len(c.pads)
        box_h = max(5.08, (n_pins // 2 + 2) * 2.54)
        lines.extend([
            f'    (symbol "{sym_name}" (in_bom yes) (on_board yes)',
            '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Value" "{c.value}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Footprint" "{c.footprint}" (at 0 -5.08 0) (effects (font (size 1.27 1.27)) hide))',
            '      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
            f'      (symbol "{sym_name}_0_1"',
            f'        (rectangle (start -5.08 {-box_h/2:.2f}) (end 5.08 {box_h/2:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))',
            '      )',
            f'      (symbol "{sym_name}_1_1"',
        ])
        for idx, p in enumerate(c.pads):
            side_left = idx < (n_pins + 1) // 2
            px = -7.62 if side_left else 7.62
            row = idx if side_left else idx - (n_pins + 1) // 2
            py = round(box_h / 2 - 2.54 - row * 2.54, 2)
            angle = 0 if side_left else 180
            lines.append(
                f'        (pin passive line (at {px:.2f} {py:.2f} {angle}) (length 2.54) '
                f'(name "{p.net}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.extend(['      )', '    )'])
    lines.append('  )')

    # Place schematic instances in a clean grid with net labels on every pin
    cols = 5
    for idx, c in enumerate(board.components):
        col = idx % cols
        row = idx // cols
        sx = round(45.72 + col * 68.58, 2)
        sy = round(40.64 + row * 48.26, 2)
        sym_name = f"MailGuard:{c.ref}_SYM"
        n_pins = len(c.pads)
        box_h = max(5.08, (n_pins // 2 + 2) * 2.54)
        lines.extend([
            f'  (symbol (lib_id "{sym_name}") (at {sx:.2f} {sy:.2f} 0) (unit 1)',
            '    (in_bom yes) (on_board yes) (dnp no)',
            f'    (uuid "{det_uuid(board.name + ".sch." + c.ref)}")',
            f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy - box_h/2 - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {sx:.2f} {sy + box_h/2 + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
            f'    (property "Description" "{c.description}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
        ])
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(board.name + ".schpin." + c.ref + "." + p.num)}"))')
        lines.append('  )')

        # Attach global labels + wire stubs for each pin so ERC verifies full net connectivity
        for pidx, p in enumerate(c.pads):
            side_left = pidx < (n_pins + 1) // 2
            pin_x = sx - 7.62 if side_left else sx + 7.62
            stub_x = pin_x - 5.08 if side_left else pin_x + 5.08
            prow = pidx if side_left else pidx - (n_pins + 1) // 2
            pin_y = round(sy - (box_h / 2 - 2.54 - prow * 2.54), 2)
            lbl_ang = 180 if side_left else 0
            lines.append(
                f'  (wire (pts (xy {pin_x:.2f} {pin_y:.2f}) (xy {stub_x:.2f} {pin_y:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{det_uuid(board.name + ".w." + c.ref + "." + p.num)}"))'
            )
            lines.append(
                f'  (global_label "{p.net}" (shape bidirectional) (at {stub_x:.2f} {pin_y:.2f} {lbl_ang}) '
                f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid(board.name + ".gl." + c.ref + "." + p.num)}"))'
            )

    lines.append(')')
    (out_dir / f"{board.name}.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(out_dir: Path, board: BoardSpec) -> None:
    net_map = {name: i for i, name in enumerate(board.nets)}
    x_min, y_max = cad_to_kicad(-board.width / 2, -board.height / 2)
    x_max, y_min = cad_to_kicad(board.width / 2, board.height / 2)

    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "mailguard_gen")',
        '  (generator_version "8.0")',
        f'  (general (thickness {board.thickness:.2f}) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        f'    (title "{board.title}")',
        '    (date "2026-12-31")',
        f'    (rev "{board.rev}")',
        '    (company "Creative Guild Contributors (MIT License)")',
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
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000) (usegerberextensions yes))',
        '  )',
    ]

    for i, name in enumerate(board.nets):
        lines.append(f'  (net {i} "{name}")')

    # Edge.Cuts exact rectangle matching Phase 1 DXF
    corners = [(x_min, y_min), (x_max, y_min), (x_max, y_max), (x_min, y_max)]
    for i in range(4):
        p1, p2 = corners[i], corners[(i + 1) % 4]
        lines.append(
            f'  (gr_line (start {p1[0]:.4f} {p1[1]:.4f}) (end {p2[0]:.4f} {p2[1]:.4f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(board.name + ".edge." + str(i))}"))'
        )

    # Silkscreen identification text
    silk_layer = "B.SilkS" if board.bottom_only else "F.SilkS"
    lines.append(
        f'  (gr_text "MailGuard {board.name.upper()} v{board.rev} MIT" '
        f'(at {BOARD_ORIGIN_X:.2f} {y_min + 2.0:.2f} 0) (layer "{silk_layer}") '
        f'(uuid "{det_uuid(board.name + ".silktitle")}") '
        f'(effects (font (size 1.0 1.0) (thickness 0.15))))'
    )

    # 4x NPTH Mounting Holes matching Phase 1 MECHANICAL_INTERFACE.json
    for idx, (mx, my) in enumerate(board.mounting_holes_cad, start=1):
        kx, ky = cad_to_kicad(mx, my)
        lines.extend([
            f'  (footprint "MountingHole:MountingHole_{board.npth_d:.1f}mm_M2" (layer "F.Cu")',
            f'    (uuid "{det_uuid(board.name + ".mh." + str(idx))}")',
            f'    (at {kx:.4f} {ky:.4f})',
            f'    (property "Reference" "H{idx}" (at 0 -2.2 0) (layer "F.Fab") (uuid "{det_uuid(board.name + ".mhr." + str(idx))}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "Value" "M2_NPTH_{board.npth_d:.1f}mm" (at 0 2.2 0) (layer "F.Fab") (uuid "{det_uuid(board.name + ".mhv." + str(idx))}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (fp_circle (center 0 0) (end {board.post_od / 2:.3f} 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid(board.name + ".mhc." + str(idx))}"))',
            f'    (pad "" np_thru_hole circle (at 0 0) (size {board.npth_d:.3f} {board.npth_d:.3f}) (drill {board.npth_d:.3f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid(board.name + ".mhp." + str(idx))}"))',
            '  )',
        ])

    # Components
    for c in board.components:
        kx, ky = cad_to_kicad(c.cad_x, c.cad_y)
        cu = "F.Cu" if c.side == "F" else "B.Cu"
        mask = "F.Mask" if c.side == "F" else "B.Mask"
        paste = "F.Paste" if c.side == "F" else "B.Paste"
        silk = "F.SilkS" if c.side == "F" else "B.SilkS"
        crtyd = "F.CrtYd" if c.side == "F" else "B.CrtYd"
        fab = "F.Fab" if c.side == "F" else "B.Fab"
        hw, hh = c.body_w / 2.0, c.body_h / 2.0

        lines.extend([
            f'  (footprint "{c.footprint}" (layer "{cu}")',
            f'    (uuid "{det_uuid(board.name + ".fp." + c.ref)}")',
            f'    (at {kx:.4f} {ky:.4f} {c.rot:.1f})',
            f'    (property "Reference" "{c.ref}" (at 0 {-hh - 0.9:.2f} 0) (layer "{silk}") (uuid "{det_uuid(board.name + ".fpr." + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "Value" "{c.value}" (at 0 {hh + 0.9:.2f} 0) (layer "{fab}") (uuid "{det_uuid(board.name + ".fpv." + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "{fab}") (hide yes) (uuid "{det_uuid(board.name + ".fpl." + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "Height_mm" "{c.height_mm:.2f}" (at 0 0 0) (layer "{fab}") (hide yes) (uuid "{det_uuid(board.name + ".fph." + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "{crtyd}") (uuid "{det_uuid(board.name + ".fpc." + c.ref)}"))',
            f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "{silk}") (uuid "{det_uuid(board.name + ".fps." + c.ref)}"))',
        ])
        for p in c.pads:
            nid = net_map[p.net]
            if p.pad_type == "thru_hole":
                layers_str = '"*.Cu" "*.Mask"'
                drill_str = f' (drill {p.drill:.3f})'
            else:
                layers_str = f'"{cu}" "{paste}" "{mask}"'
                drill_str = ""
            lines.append(
                f'    (pad "{p.num}" {p.pad_type} {p.shape} (at {p.dx:.3f} {p.dy:.3f}) '
                f'(size {p.w:.3f} {p.h:.3f}){drill_str} (layers {layers_str}) '
                f'(net {nid} "{p.net}") (uuid "{det_uuid(board.name + ".pad." + c.ref + "." + p.num)}"))'
            )
        lines.append('  )')

    # Routed Copper Tracks
    for tidx, tr in enumerate(board.tracks):
        nid = net_map[tr.net]
        for sidx in range(len(tr.pts_cad) - 1):
            p1 = cad_to_kicad(*tr.pts_cad[sidx])
            p2 = cad_to_kicad(*tr.pts_cad[sidx + 1])
            lines.append(
                f'  (segment (start {p1[0]:.4f} {p1[1]:.4f}) (end {p2[0]:.4f} {p2[1]:.4f}) '
                f'(width {tr.width:.3f}) (layer "{tr.layer}") (net {nid}) '
                f'(uuid "{det_uuid(board.name + ".seg." + str(tidx) + "." + str(sidx))}"))'
            )

    # Vias
    for vidx, v in enumerate(board.vias):
        kx, ky = cad_to_kicad(v.cad_x, v.cad_y)
        nid = net_map[v.net]
        lines.append(
            f'  (via (at {kx:.4f} {ky:.4f}) (size {v.size:.3f}) (drill {v.drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(board.name + ".via." + str(vidx))}"))'
        )

    # Ground Copper Pour Zone (inset 0.5mm from board edge, excluding antenna keepout)
    gnd_id = net_map["GND"]
    pour_layer = "F.Cu" if board.bottom_only else "B.Cu"
    lines.extend([
        f'  (zone (net {gnd_id}) (net_name "GND") (layer "{pour_layer}") (uuid "{det_uuid(board.name + ".gndzone")}")',
        '    (hatch edge 0.5)',
        '    (connect_pads (clearance 0.25))',
        '    (min_thickness 0.2)',
        '    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))',
        '    (polygon (pts',
        f'      (xy {x_min + 0.5:.3f} {y_min + 0.5:.3f}) (xy {x_max - 0.5:.3f} {y_min + 0.5:.3f})',
        f'      (xy {x_max - 0.5:.3f} {y_max - 0.5:.3f}) (xy {x_min + 0.5:.3f} {y_max - 0.5:.3f})',
        '    ))',
        '  )',
    ])

    # Antenna Keepout Zones
    for klabel, kx1, ky1, kx2, ky2 in board.keepout_zones_cad:
        a = cad_to_kicad(kx1, ky2)
        b = cad_to_kicad(kx2, ky1)
        lines.extend([
            f'  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (name "{klabel}") (uuid "{det_uuid(board.name + ".ko." + klabel)}")',
            '    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))',
            '    (polygon (pts',
            f'      (xy {a[0]:.3f} {a[1]:.3f}) (xy {b[0]:.3f} {a[1]:.3f}) (xy {b[0]:.3f} {b[1]:.3f}) (xy {a[0]:.3f} {b[1]:.3f})',
            '    ))',
            '  )',
        ])

    lines.append(')')
    (out_dir / f"{board.name}.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(v: float) -> str:
    return f"{round(v * 10000):06d}"


def write_gerbers_and_drill(out_dir: Path, board: BoardSpec) -> Path:
    gdir = out_dir / "production" / "gerbers"
    gdir.mkdir(parents=True, exist_ok=True)

    # Coordinate frame for Gerber: origin at bottom-left corner of board (0,0) -> (W,H)
    def to_gbr(cad_x: float, cad_y: float) -> tuple[float, float]:
        return (round(cad_x + board.width / 2.0, 4), round(cad_y + board.height / 2.0, 4))

    def header(title: str) -> list[str]:
        return [
            f"G04 MailGuard {board.name} rev {board.rev} - {title}*",
            "%FSLAX44Y44*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # 1. Edge_Cuts (.gm1)
    edge = header("Board Outline Edge.Cuts") + ["%ADD10C,0.1000*%", "D10*"]
    pts = [(0.0, 0.0), (board.width, 0.0), (board.width, board.height), (0.0, board.height), (0.0, 0.0)]
    edge.append(f"X{mm_to_gerber(pts[0][0])}Y{mm_to_gerber(pts[0][1])}D02*")
    for px, py in pts[1:]:
        edge.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D01*")
    edge.append("M02*")
    (gdir / f"{board.name}-Edge_Cuts.gm1").write_text("\n".join(edge) + "\n", encoding="utf-8")

    # 2. Copper & Soldermask & Silkscreen layers
    for side, cu_ext, mask_ext, silk_ext in [
        ("F", "gtl", "gts", "gto"),
        ("B", "gbl", "gbs", "gbo"),
    ]:
        cu_layer = f"{side}.Cu"
        apertures: dict[tuple, int] = {}
        next_d = 10
        cu_cmds: list[str] = []
        mask_cmds: list[str] = []
        silk_cmds: list[str] = []

        def get_ap(kind: str, w: float, h: float = 0.0, aps: dict[tuple, int] = apertures) -> int:
            nonlocal next_d
            key = (kind, round(w, 4), round(h, 4))
            if key not in aps:
                aps[key] = next_d
                next_d += 1
            return aps[key]

        # Pads
        for c in board.components:
            for p in c.pads:
                if c.side != side and p.pad_type != "thru_hole":
                    continue
                gx, gy = to_gbr(c.cad_x + p.dx, c.cad_y - p.dy)
                if p.shape == "circle":
                    d = get_ap("C", p.w)
                else:
                    d = get_ap("R", p.w, p.h)
                cu_cmds.append(f"D{d}*")
                cu_cmds.append(f"X{mm_to_gerber(gx)}Y{mm_to_gerber(gy)}D03*")
                dm = get_ap("C", p.w + 0.1) if p.shape == "circle" else get_ap("R", p.w + 0.1, p.h + 0.1)
                mask_cmds.append(f"D{dm}*")
                mask_cmds.append(f"X{mm_to_gerber(gx)}Y{mm_to_gerber(gy)}D03*")

        # Vias on copper
        for v in board.vias:
            gx, gy = to_gbr(v.cad_x, v.cad_y)
            d = get_ap("C", v.size)
            cu_cmds.append(f"D{d}*")
            cu_cmds.append(f"X{mm_to_gerber(gx)}Y{mm_to_gerber(gy)}D03*")

        # Tracks
        for tr in board.tracks:
            if tr.layer != cu_layer:
                continue
            d = get_ap("C", tr.width)
            cu_cmds.append(f"D{d}*")
            for idx in range(len(tr.pts_cad) - 1):
                x1, y1 = to_gbr(*tr.pts_cad[idx])
                x2, y2 = to_gbr(*tr.pts_cad[idx + 1])
                cu_cmds.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D02*")
                cu_cmds.append(f"X{mm_to_gerber(x2)}Y{mm_to_gerber(y2)}D01*")

        # Silkscreen component outlines
        d_silk = get_ap("C", 0.12)
        silk_cmds.append(f"D{d_silk}*")
        for c in board.components:
            if c.side != side:
                continue
            cx, cy = to_gbr(c.cad_x, c.cad_y)
            hw, hh = c.body_w / 2.0, c.body_h / 2.0
            box = [(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh), (cx - hw, cy + hh), (cx - hw, cy - hh)]
            silk_cmds.append(f"X{mm_to_gerber(box[0][0])}Y{mm_to_gerber(box[0][1])}D02*")
            for bx, by in box[1:]:
                silk_cmds.append(f"X{mm_to_gerber(bx)}Y{mm_to_gerber(by)}D01*")

        ap_defs = []
        for (kind, w, h), code in sorted(apertures.items(), key=lambda kv: kv[1]):
            if kind == "C":
                ap_defs.append(f"%ADD{code}C,{w:.4f}*%")
            else:
                ap_defs.append(f"%ADD{code}R,{w:.4f}X{h:.4f}*%")

        (gdir / f"{board.name}-{side}_Cu.{cu_ext}").write_text(
            "\n".join(header(f"{side}.Cu Copper") + ap_defs + cu_cmds + ["M02*"]) + "\n", encoding="utf-8"
        )
        (gdir / f"{board.name}-{side}_Mask.{mask_ext}").write_text(
            "\n".join(header(f"{side}.Mask Soldermask") + ap_defs + mask_cmds + ["M02*"]) + "\n", encoding="utf-8"
        )
        (gdir / f"{board.name}-{side}_SilkS.{silk_ext}").write_text(
            "\n".join(header(f"{side}.SilkS Silkscreen") + ap_defs + silk_cmds + ["M02*"]) + "\n", encoding="utf-8"
        )

    # 3. Excellon Drill Files (PTH and NPTH)
    pth_tools: dict[float, list[tuple[float, float]]] = {}
    for v in board.vias:
        pth_tools.setdefault(round(v.drill, 3), []).append(to_gbr(v.cad_x, v.cad_y))
    for c in board.components:
        for p in c.pads:
            if p.pad_type == "thru_hole" and p.drill > 0:
                pth_tools.setdefault(round(p.drill, 3), []).append(to_gbr(c.cad_x + p.dx, c.cad_y - p.dy))

    def emit_excellon(path: Path, tools: dict[float, list[tuple[float, float]]], label: str) -> None:
        drl = ["M48", f"; MailGuard {board.name} {label}", "METRIC,TZ", "FMAT,2"]
        ordered = sorted(tools.items())
        for idx, (dia, _) in enumerate(ordered, start=1):
            drl.append(f"T{idx:02d}C{dia:.3f}")
        drl.append("%")
        drl.append("G90")
        drl.append("G05")
        for idx, (_, coords) in enumerate(ordered, start=1):
            drl.append(f"T{idx:02d}")
            for gx, gy in coords:
                drl.append(f"X{gx:.4f}Y{gy:.4f}")
        drl.extend(["T00", "M30"])
        path.write_text("\n".join(drl) + "\n", encoding="utf-8")

    emit_excellon(gdir / f"{board.name}-PTH.drl", pth_tools, "PTH Drill")
    npth_coords = [to_gbr(mx, my) for mx, my in board.mounting_holes_cad]
    emit_excellon(gdir / f"{board.name}-NPTH.drl", {round(board.npth_d, 3): npth_coords}, "NPTH Mounting Holes")

    # Package Gerber ZIP for direct JLCPCB upload
    zpath = out_dir / "production" / f"{board.name}-gerbers.zip"
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(gdir.iterdir()):
            zf.write(f, arcname=f.name)
    return zpath


def write_jlcpcb_bom_cpl(out_dir: Path, board: BoardSpec) -> None:
    pdir = out_dir / "production"
    pdir.mkdir(parents=True, exist_ok=True)

    # Group BOM by (value, footprint, lcsc)
    groups: dict[tuple[str, str, str], list[str]] = {}
    for c in board.components:
        if c.lcsc == "N/A":
            continue
        groups.setdefault((c.value, c.footprint, c.lcsc), []).append(c.ref)

    with (pdir / "jlcpcb-bom.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in groups.items():
            w.writerow([val, ",".join(refs), fp, lcsc])

    with (pdir / "jlcpcb-cpl.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in board.components:
            if c.lcsc == "N/A":
                continue
            mid_x = round(c.cad_x + board.width / 2.0, 3)
            mid_y = round(c.cad_y + board.height / 2.0, 3)
            layer = "Top" if c.side == "F" else "Bottom"
            w.writerow([c.ref, f"{mid_x:.3f}mm", f"{mid_y:.3f}mm", layer, int(c.rot)])


def write_svg_preview(out_dir: Path, board: BoardSpec, filename: str) -> None:
    scale = 12.0
    pad_px = 70.0
    svg_w = int(board.width * scale + pad_px * 2)
    svg_h = int(board.height * scale + pad_px * 2 + 50)

    def sx(cad_x: float) -> float:
        return pad_px + (cad_x + board.width / 2.0) * scale

    def sy(cad_y: float) -> float:
        return pad_px + 30 + (board.height / 2.0 - cad_y) * scale

    title_esc = html.escape(board.title)
    subtitle_esc = html.escape(
        f"Outline {board.width:.1f}x{board.height:.1f}x{board.thickness:.1f}mm | NPTH Ø{board.npth_d:.1f}mm | "
        f"Placement: {'B.Cu ONLY (max H<=1.0mm)' if board.bottom_only else 'F.Cu + B.Cu'} | MIT"
    )
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}">',
        f'  <rect width="{svg_w}" height="{svg_h}" fill="#F7F4EC"/>',
        f'  <text x="{pad_px}" y="30" font-family="ui-sans-serif, system-ui, sans-serif" font-size="16" font-weight="700" fill="#163F3B">{title_esc}</text>',
        f'  <text x="{pad_px}" y="48" font-family="ui-monospace, monospace" font-size="11" fill="#4B5563">{subtitle_esc}</text>',
        # PCB substrate
        f'  <rect x="{pad_px}" y="{pad_px + 30}" width="{board.width * scale}" height="{board.height * scale}" rx="4" fill="#124E48" stroke="#D4A33A" stroke-width="2"/>',
    ]

    # Keepout zones
    for label, x1, y1, x2, y2 in board.keepout_zones_cad:
        rx1, ry1 = sx(x1), sy(y2)
        rw, rh = (x2 - x1) * scale, (y2 - y1) * scale
        out.append(f'  <rect x="{rx1:.1f}" y="{ry1:.1f}" width="{rw:.1f}" height="{rh:.1f}" fill="#D8432E" fill-opacity="0.18" stroke="#D8432E" stroke-dasharray="4,3" stroke-width="1.2"/>')
        out.append(f'  <text x="{rx1 + 4:.1f}" y="{ry1 + 12:.1f}" font-family="monospace" font-size="8" fill="#FCA5A5">{label}</text>')

    # Tracks
    for tr in board.tracks:
        color = "#E06A4B" if tr.layer == "F.Cu" else "#4DB6AC"
        pts = " ".join(f"{sx(px):.1f},{sy(py):.1f}" for px, py in tr.pts_cad)
        out.append(f'  <polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{max(1.4, tr.width * scale * 0.6):.1f}" stroke-opacity="0.85" stroke-linecap="round"/>')

    # Mounting holes & post keepouts
    for idx, (mx, my) in enumerate(board.mounting_holes_cad, start=1):
        cx, cy = sx(mx), sy(my)
        out.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{board.post_od / 2 * scale:.1f}" fill="none" stroke="#FBBF24" stroke-dasharray="3,2" stroke-width="1"/>')
        out.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{board.npth_d / 2 * scale:.1f}" fill="#F7F4EC" stroke="#D4A33A" stroke-width="1.8"/>')
        out.append(f'  <text x="{cx:.1f}" y="{cy + 3:.1f}" text-anchor="middle" font-family="monospace" font-size="8" fill="#163F3B">H{idx}</text>')

    # Components
    for c in board.components:
        cx, cy = sx(c.cad_x), sy(c.cad_y)
        bw, bh = c.body_w * scale, c.body_h * scale
        fill = "#1F2937" if c.ref.startswith(("U", "Q")) else ("#9A5B00" if c.ref.startswith(("J", "SW")) else "#334155")
        out.append(f'  <rect x="{cx - bw/2:.1f}" y="{cy - bh/2:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2" fill="{fill}" stroke="#F3F4F6" stroke-width="1"/>')
        for p in c.pads:
            px, py = sx(c.cad_x + p.dx), sy(c.cad_y - p.dy)
            pw, ph = max(2.0, p.w * scale), max(2.0, p.h * scale)
            out.append(f'  <rect x="{px - pw/2:.1f}" y="{py - ph/2:.1f}" width="{pw:.1f}" height="{ph:.1f}" fill="#E6C267"/>')
        out.append(f'  <text x="{cx:.1f}" y="{cy + 3:.1f}" text-anchor="middle" font-family="monospace" font-size="8.5" font-weight="700" fill="#FFFFFF">{c.ref}</text>')

    # Coordinate axes legend
    out.append(f'  <text x="{pad_px}" y="{svg_h - 14}" font-family="monospace" font-size="10" fill="#374151">CAD Frame: +X Right, +Y Rear (Top), -Y Front (Bottom) | Red=F.Cu Teal=B.Cu YellowDashed=PostKeepout</text>')
    out.append("</svg>")
    (out_dir / filename).write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    outdoor = build_outdoor_board(mech)
    indoor = build_indoor_board(mech)

    for out_dir, board, preview_name in [
        (OUTDOOR_DIR, outdoor, "preview-field.svg"),
        (INDOOR_DIR, indoor, "preview-dock.svg"),
    ]:
        out_dir.mkdir(parents=True, exist_ok=True)
        collect_nets(board)
        write_kicad_pro(out_dir, board)
        write_kicad_sch(out_dir, board)
        write_kicad_pcb(out_dir, board)
        zpath = write_gerbers_and_drill(out_dir, board)
        write_jlcpcb_bom_cpl(out_dir, board)
        write_svg_preview(out_dir, board, preview_name)
        print(
            f"[OK] {board.name}: {board.width}x{board.height}x{board.thickness}mm | "
            f"{len(board.components)} parts | {len(board.nets)-1} nets | "
            f"{len(board.tracks)} tracks | gerbers={zpath.relative_to(ROOT)}"
        )


if __name__ == "__main__":
    main()
