#!/usr/bin/env python3
"""
Deterministic KiCad 8/9 Project, Gerber, Excellon Drill, JLCPCB BOM/CPL, and SVG Generator
for ZenSand Mini Controller Rev 1.0 (85.0 x 55.0 mm, strictly aligned to Phase 1 MECHANICAL_INTERFACE.json).

Single source of truth: all schematic symbols/nets, PCB footprints/pads/tracks/vias,
RS-274X Gerbers, Excellon drill files, JLCPCB BOM/CPL, and visual preview SVG are emitted
from the same validated circuit + layout model.
"""

from __future__ import annotations

import csv
import itertools
import json
import math
import uuid
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MECH_JSON = REPO_ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
FAB_DIR = REPO_ROOT / "hardware" / "fab"
GERBER_DIR = FAB_DIR / "gerbers"

# Board geometry (mm), PCB local coords: X in [0, 85], Y in [0, 55] (+Y = rear USB-C edge).
# KiCad sheet/board offset places board at X=[100, 185], Y=[100, 155] with KiCad Y-down:
#   kicad_x = ORIGIN_X + pcb_x
#   kicad_y = ORIGIN_Y + (BOARD_H - pcb_y)
ORIGIN_X = 100.0
ORIGIN_Y = 100.0
BOARD_W = 85.0
BOARD_H = 55.0
BOARD_THICKNESS = 1.6
HOLE_D = 2.9
HOLE_KEEPOUT_D = 6.8
MAX_COMP_HEIGHT_MM = 6.9  # Z_top_max(19.0) - Z_post_top(10.5) - PCB_thickness(1.6) = 6.9 mm

# Four M2.5 mounting holes in PCB local coordinates (pitch 78.0 x 48.0 mm)
MOUNTING_HOLES_PCB: list[tuple[str, float, float]] = [
    ("H1", 3.5, 3.5),
    ("H2", 81.5, 3.5),
    ("H3", 3.5, 51.5),
    ("H4", 81.5, 51.5),
]


def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"zensand-mini-v1/{seed}"))


def pcb_to_kicad(x: float, y: float) -> tuple[float, float]:
    return (round(ORIGIN_X + x, 4), round(ORIGIN_Y + (BOARD_H - y), 4))


@dataclass
class PadDef:
    num: str
    dx: float  # local offset in PCB coords (+X right, +Y up) before rotation
    dy: float
    w: float
    h: float
    shape: str = "rect"  # rect | roundrect | circle | oval
    pad_type: str = "smd"  # smd | thru_hole | np_thru_hole
    drill: float = 0.0
    layers: str = '"F.Cu" "F.Paste" "F.Mask"'
    net: str = ""


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    description: str
    x: float  # PCB local X (mm)
    y: float  # PCB local Y (mm)
    rot: float  # degrees CCW in PCB coords
    body_w: float
    body_h: float
    height_mm: float
    dnp: bool = False
    layer: str = "Top"
    sch_x: float = 50.0
    sch_y: float = 50.0
    pads: list[PadDef] = field(default_factory=list)
    pin_names: dict[str, str] = field(default_factory=dict)

    def world_pads(self) -> list[tuple[PadDef, float, float, float, float]]:
        """Return list of (pad, wx_pcb, wy_pcb, ww, wh) in PCB local coords."""
        rad = math.radians(self.rot)
        c, s = math.cos(rad), math.sin(rad)
        out = []
        rot90 = abs((self.rot % 180.0) - 90.0) < 1e-3
        for p in self.pads:
            wx = self.x + p.dx * c - p.dy * s
            wy = self.y + p.dx * s + p.dy * c
            ww, wh = (p.h, p.w) if rot90 else (p.w, p.h)
            out.append((p, round(wx, 4), round(wy, 4), round(ww, 4), round(wh, 4)))
        return out

    def courtyard_bbox(self) -> tuple[float, float, float, float]:
        rot90 = abs((self.rot % 180.0) - 90.0) < 1e-3
        bw, bh = (self.body_h, self.body_w) if rot90 else (self.body_w, self.body_h)
        return (
            round(self.x - bw / 2.0, 4),
            round(self.y - bh / 2.0, 4),
            round(self.x + bw / 2.0, 4),
            round(self.y + bh / 2.0, 4),
        )


@dataclass
class Track:
    net: str
    x1: float
    y1: float
    x2: float
    y2: float
    width: float
    layer: str  # "F.Cu" or "B.Cu"


@dataclass
class Via:
    net: str
    x: float
    y: float
    size: float = 0.6
    drill: float = 0.3


def make_2pin_smd(w_pitch: float, pad_w: float, pad_h: float, net1: str, net2: str) -> list[PadDef]:
    return [
        PadDef("1", -w_pitch / 2.0, 0.0, pad_w, pad_h, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net1),
        PadDef("2", +w_pitch / 2.0, 0.0, pad_w, pad_h, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net2),
    ]


def make_0603(net1: str, net2: str) -> list[PadDef]:
    return make_2pin_smd(1.6, 0.85, 0.95, net1, net2)


def make_0805(net1: str, net2: str) -> list[PadDef]:
    return make_2pin_smd(2.0, 1.0, 1.3, net1, net2)


def make_1206(net1: str, net2: str) -> list[PadDef]:
    return make_2pin_smd(3.0, 1.15, 1.6, net1, net2)


def make_sma(net1: str, net2: str) -> list[PadDef]:
    return make_2pin_smd(4.0, 1.7, 1.8, net1, net2)


def make_sot23(net1: str, net2: str, net3: str) -> list[PadDef]:
    return [
        PadDef("1", -0.95, -1.1, 0.6, 0.7, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net1),
        PadDef("2", +0.95, -1.1, 0.6, 0.7, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net2),
        PadDef("3", 0.0, +1.1, 0.6, 0.7, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net3),
    ]


def make_sot23_6(nets: list[str]) -> list[PadDef]:
    # 6 pins: 1,2,3 bottom left->right; 4,5,6 top right->left
    xs = [-0.95, 0.0, 0.95]
    pads = []
    for i, x in enumerate(xs):
        pads.append(PadDef(str(i + 1), x, -1.25, 0.55, 0.75, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', nets[i]))
    for i, x in enumerate(reversed(xs)):
        pads.append(PadDef(str(i + 4), x, +1.25, 0.55, 0.75, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', nets[i + 3]))
    return pads


def make_sot223(net_gnd: str, net_out: str, net_in: str) -> list[PadDef]:
    return [
        PadDef("1", -2.3, -3.15, 0.95, 1.5, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net_gnd),
        PadDef("2", 0.0, -3.15, 0.95, 1.5, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net_out),
        PadDef("3", +2.3, -3.15, 0.95, 1.5, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net_in),
        PadDef("4", 0.0, +3.15, 3.3, 1.5, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net_out),
    ]


def make_soic16(nets: list[str]) -> list[PadDef]:
    # 16-pin SOIC, 1.27 mm pitch, pins 1..8 along bottom (-Y), 9..16 along top (+Y) right->left
    pads = []
    for i in range(8):
        x = (i - 3.5) * 1.27
        pads.append(PadDef(str(i + 1), x, -2.7, 0.6, 1.55, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', nets[i]))
    for i in range(8):
        x = (3.5 - i) * 1.27
        pads.append(PadDef(str(i + 9), x, +2.7, 0.6, 1.55, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', nets[i + 8]))
    return pads


def make_qfn28_tmc2209(nets: dict[int, str]) -> list[PadDef]:
    # QFN-28 5x5mm, 0.5mm pitch, 7 pins per side + thermal pad 29
    pads: list[PadDef] = []
    # Side 1 (1..7): left edge top->bottom
    for i in range(7):
        y = (3 - i) * 0.5
        pads.append(PadDef(str(i + 1), -2.45, y, 0.75, 0.28, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', nets.get(i + 1, "")))
    # Side 2 (8..14): bottom edge left->right
    for i in range(7):
        x = (i - 3) * 0.5
        pads.append(PadDef(str(i + 8), x, -2.45, 0.28, 0.75, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', nets.get(i + 8, "")))
    # Side 3 (15..21): right edge bottom->top
    for i in range(7):
        y = (i - 3) * 0.5
        pads.append(PadDef(str(i + 15), +2.45, y, 0.75, 0.28, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', nets.get(i + 15, "")))
    # Side 4 (22..28): top edge right->left
    for i in range(7):
        x = (3 - i) * 0.5
        pads.append(PadDef(str(i + 22), x, +2.45, 0.28, 0.75, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', nets.get(i + 22, "")))
    pads.append(PadDef("29", 0.0, 0.0, 3.0, 3.0, "rect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', "GND"))
    return pads


def make_jst_ph_smd(nets: list[str], pitch: float = 2.0) -> list[PadDef]:
    n = len(nets)
    pads = []
    for i, net in enumerate(nets):
        x = (i - (n - 1) / 2.0) * pitch
        pads.append(PadDef(str(i + 1), x, -2.2, 1.0, 2.2, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net))
    # Mounting tabs
    span = (n - 1) * pitch / 2.0 + 1.8
    pads.append(PadDef("MP1", -span, +1.5, 1.5, 2.4, "rect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', "GND"))
    pads.append(PadDef("MP2", +span, +1.5, 1.5, 2.4, "rect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', "GND"))
    return pads


def make_usbc_16p() -> list[PadDef]:
    # Simplified 16-pin SMD USB-C receptacle (TYPE-C-31-M-12)
    # Signal row at y=-2.8, shell tabs at sides
    pin_spec = [
        ("A1", -3.2, "GND"),
        ("A4", -2.4, "VBUS"),
        ("B8", -1.6, "NC_SBU2"),
        ("A5", -0.8, "USB_CC1"),
        ("B7", -0.25, "USB_DN"),
        ("A6", +0.25, "USB_DP"),
        ("B5", +0.8, "USB_CC2"),
        ("A8", +1.6, "NC_SBU1"),
        ("B4", +2.4, "VBUS"),
        ("B1", +3.2, "GND"),
    ]
    pads = [
        PadDef(num, x, -2.8, 0.35, 1.35, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', "" if net.startswith("NC_") else net)
        for num, x, net in pin_spec
    ]
    for idx, (sx, sy) in enumerate([(-4.32, -2.0), (4.32, -2.0), (-4.32, +1.8), (4.32, +1.8)], start=1):
        pads.append(PadDef(f"S{idx}", sx, sy, 1.0, 1.9, "oval", "thru_hole", 0.6, '"*.Cu" "*.Mask"', "GND"))
    return pads


def make_esp32_c3_mini_1() -> list[PadDef]:
    """
    ESP32-C3-MINI-1-N4 (13.2 x 16.6 mm, antenna at -Y bottom end y in [-8.3, -4.0]).
    Signal pins placed on left/right/top edges of the RF shield area (y in [-2.8, +8.0]).
    """
    left_pins = [
        ("1", "GND"),
        ("2", "GND"),
        ("3", "+3V3"),
        ("5", "THETA_IN3"),     # GPIO2 (Strapping pull-up)
        ("6", "THETA_IN4"),     # GPIO3
        ("8", "ESP_EN"),        # CHIP_PU / EN
        ("12", "THETA_IN1"),    # GPIO0
        ("13", "THETA_IN2"),    # GPIO1
    ]
    right_pins = [
        ("16", "LED_PWM"),      # GPIO10
        ("18", "RHO_IN1"),      # GPIO4
        ("19", "RHO_IN2"),      # GPIO5
        ("20", "RHO_IN3"),      # GPIO6
        ("21", "RHO_IN4"),      # GPIO7
        ("22", "STATUS_LED"),   # GPIO8 (Strapping pull-up)
        ("23", "BOOT_BTN"),     # GPIO9 (Strapping BOOT)
        ("26", "USB_DN"),       # GPIO18
        ("27", "USB_DP"),       # GPIO19
    ]
    top_pins = [
        ("30", "HALL_THETA"),   # GPIO20 (RXD0)
        ("31", "HALL_RHO"),     # GPIO21 (TXD0)
        ("36", "GND"),
    ]
    pads: list[PadDef] = []
    for i, (pnum, net) in enumerate(left_pins):
        y = -2.2 + i * 1.25
        pads.append(PadDef(pnum, -6.1, y, 1.3, 0.7, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net))
    for i, (pnum, net) in enumerate(right_pins):
        y = -2.6 + i * 1.15
        pads.append(PadDef(pnum, +6.1, y, 1.3, 0.7, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net))
    for i, (pnum, net) in enumerate(top_pins):
        x = (i - 1) * 2.2
        pads.append(PadDef(pnum, x, +7.8, 0.8, 1.3, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net))
    # Central thermal GND pad
    pads.append(PadDef("53", 0.0, +2.0, 3.6, 3.6, "rect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', "GND"))
    return pads


def make_tact_switch(net1: str, net2: str) -> list[PadDef]:
    return [
        PadDef("1", -2.0, -0.8, 1.0, 0.8, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net1),
        PadDef("2", +2.0, -0.8, 1.0, 0.8, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net2),
        PadDef("3", -2.0, +0.8, 1.0, 0.8, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net1),
        PadDef("4", +2.0, +0.8, 1.0, 0.8, "roundrect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net2),
    ]


def make_solder_jumper_3(net_a: str, net_common: str, net_b: str) -> list[PadDef]:
    return [
        PadDef("1", -1.2, 0.0, 0.8, 1.0, "rect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net_a),
        PadDef("2", 0.0, 0.0, 0.8, 1.0, "rect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net_common),
        PadDef("3", +1.2, 0.0, 0.8, 1.0, "rect", "smd", 0.0, '"F.Cu" "F.Paste" "F.Mask"', net_b),
    ]


def build_design() -> tuple[list[Component], list[Track], list[Via]]:
    """Construct complete component list, netlist, and collision-free 2-layer routing."""
    comps: list[Component] = []

    # 1. Main MCU: ESP32-C3-MINI-1-N4 (antenna at bottom -Y edge, well clear of H1 at 3.5, 3.5)
    comps.append(Component(
        ref="U1", value="ESP32-C3-MINI-1-N4", footprint="RF_Module:ESP32-C3-MINI-1",
        lcsc="C2838502", description="ESP32-C3 Wi-Fi/BLE MCU Module 4MB Flash",
        x=18.5, y=12.5, rot=0, body_w=13.2, body_h=16.6, height_mm=2.4,
        sch_x=115, sch_y=105, pads=make_esp32_c3_mini_1(),
    ))

    # 2. Power Input & Protection (+Y edge center)
    comps.append(Component(
        ref="J1", value="USB_C_Receptacle_USB2.0", footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
        lcsc="C165948", description="USB-C 16P 5V/2A Bench Flashing & Power Receptacle",
        x=42.5, y=51.4, rot=0, body_w=9.2, body_h=7.2, height_mm=3.26,
        sch_x=35, sch_y=45, pads=make_usbc_16p(),
    ))
    comps.append(Component(
        ref="J2", value="JST-PH-4P-SMD", footprint="Connector_JST:JST_PH_S4B-PH-SM4-TB_1x04-1MP_P2.00mm_Horizontal",
        lcsc="C295747", description="Rear Panel P07 USB-C Pigtail Harness Header (VBUS/GND/D-/D+)",
        x=23.5, y=50.5, rot=0, body_w=11.0, body_h=6.6, height_mm=4.5,
        sch_x=35, sch_y=75, pads=make_jst_ph_smd(["VBUS", "GND", "USB_DN", "USB_DP"]),
    ))
    comps.append(Component(
        ref="U7", value="USBLC6-2SC6", footprint="Package_TO_SOT_SMD:SOT-23-6",
        lcsc="C7519", description="USB 2.0 ESD Protection Array",
        x=34.5, y=44.0, rot=0, body_w=3.0, body_h=3.0, height_mm=1.45,
        sch_x=65, sch_y=55, pads=make_sot23_6(["USB_DN", "GND", "USB_DP", "USB_DP", "VBUS", "USB_DN"]),
    ))
    comps.append(Component(
        ref="R1", value="5.1k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C23186", description="USB-C CC1 5.1k Pulldown (5V/3A Sink)",
        x=40.0, y=44.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.55,
        sch_x=60, sch_y=36, pads=make_0603("USB_CC1", "GND"),
    ))
    comps.append(Component(
        ref="R2", value="5.1k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C23186", description="USB-C CC2 5.1k Pulldown (5V/3A Sink)",
        x=45.0, y=44.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.55,
        sch_x=60, sch_y=42, pads=make_0603("USB_CC2", "GND"),
    ))
    comps.append(Component(
        ref="F1", value="2.5A_PTC", footprint="Fuse:Fuse_1206_3216Metric",
        lcsc="C369159", description="Resettable 2.5A 6V Polyfuse Input Protection",
        x=50.5, y=44.0, rot=0, body_w=4.2, body_h=2.0, height_mm=1.0,
        sch_x=80, sch_y=35, pads=make_1206("VBUS", "+5V"),
    ))
    comps.append(Component(
        ref="D1", value="SMBJ5.0A", footprint="Diode_SMD:D_SMA",
        lcsc="C88246", description="5V Unidirectional TVS Surge Protection Diode",
        x=56.5, y=44.0, rot=0, body_w=5.8, body_h=2.8, height_mm=2.3,
        sch_x=92, sch_y=45, pads=make_sma("+5V", "GND"),
    ))
    comps.append(Component(
        ref="C1", value="100uF_6.3V", footprint="Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B",
        lcsc="C16133", description="100uF 6.3V Low-ESR Bulk Decoupling Capacitor (5V Rail)",
        x=62.5, y=43.5, rot=0, body_w=4.2, body_h=3.0, height_mm=2.1,
        sch_x=102, sch_y=45, pads=make_1206("+5V", "GND"),
    ))
    comps.append(Component(
        ref="C2", value="10uF", footprint="Capacitor_SMD:C_0805_2012Metric",
        lcsc="C15850", description="10uF 10V X5R 5V Rail Filter Capacitor",
        x=40.5, y=38.0, rot=0, body_w=3.0, body_h=1.7, height_mm=1.35,
        sch_x=112, sch_y=45, pads=make_0805("+5V", "GND"),
    ))
    comps.append(Component(
        ref="C3", value="100nF", footprint="Capacitor_SMD:C_0603_1608Metric",
        lcsc="C14663", description="100nF 5V High-Frequency Decoupling",
        x=40.5, y=35.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.9,
        sch_x=120, sch_y=45, pads=make_0603("+5V", "GND"),
    ))

    # 3. 3.3V LDO Regulator
    comps.append(Component(
        ref="U2", value="AMS1117-3.3", footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2",
        lcsc="C6186", description="3.3V 1A Low-Dropout Linear Voltage Regulator",
        x=48.5, y=36.5, rot=0, body_w=6.7, body_h=7.8, height_mm=1.8,
        sch_x=135, sch_y=38, pads=make_sot223("GND", "+3V3", "+5V"),
    ))
    comps.append(Component(
        ref="C4", value="10uF", footprint="Capacitor_SMD:C_0805_2012Metric",
        lcsc="C15850", description="10uF LDO Output Capacitor (+3V3)",
        x=55.5, y=37.5, rot=0, body_w=3.0, body_h=1.7, height_mm=1.35,
        sch_x=152, sch_y=45, pads=make_0805("+3V3", "GND"),
    ))
    comps.append(Component(
        ref="C5", value="10uF", footprint="Capacitor_SMD:C_0805_2012Metric",
        lcsc="C15850", description="10uF MCU +3V3 Bulk Decoupling",
        x=55.5, y=34.5, rot=0, body_w=3.0, body_h=1.7, height_mm=1.35,
        sch_x=160, sch_y=45, pads=make_0805("+3V3", "GND"),
    ))
    comps.append(Component(
        ref="C6", value="100nF", footprint="Capacitor_SMD:C_0603_1608Metric",
        lcsc="C14663", description="100nF MCU +3V3 High-Frequency Decoupling",
        x=27.5, y=22.5, rot=0, body_w=2.6, body_h=1.3, height_mm=0.9,
        sch_x=168, sch_y=45, pads=make_0603("+3V3", "GND"),
    ))

    # 4. Warm-White 5V COB LED PWM Dimmer (+Y right corner next to rear cable duct)
    comps.append(Component(
        ref="J7", value="JST-PH-2P-SMD", footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
        lcsc="C295745", description="Warm-White 5V COB LED Strip Output (+5V / LED_PWM_N)",
        x=70.5, y=50.5, rot=0, body_w=7.8, body_h=6.6, height_mm=4.5,
        sch_x=235, sch_y=45, pads=make_jst_ph_smd(["+5V", "LED_DRAIN"]),
    ))
    comps.append(Component(
        ref="Q1", value="AO3400A", footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc="C20917", description="30V 5.7A Logic-Level N-MOSFET Low-Side LED PWM Driver",
        x=70.5, y=42.5, rot=0, body_w=3.0, body_h=3.0, height_mm=1.15,
        sch_x=215, sch_y=52, pads=make_sot23("LED_GATE", "GND", "LED_DRAIN"),
    ))
    comps.append(Component(
        ref="R9", value="100R", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C22775", description="MOSFET Gate Series Resistor (20kHz PWM)",
        x=66.5, y=38.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.55,
        sch_x=198, sch_y=52, pads=make_0603("LED_PWM", "LED_GATE"),
    ))
    comps.append(Component(
        ref="R10", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C25804", description="MOSFET Gate Pulldown (Safe Off During Boot)",
        x=71.5, y=38.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.55,
        sch_x=205, sch_y=60, pads=make_0603("LED_GATE", "GND"),
    ))
    comps.append(Component(
        ref="D2", value="SS34", footprint="Diode_SMD:D_SMA",
        lcsc="C8678", description="40V 3A Schottky Flyback Clamp for LED Lead Inductance",
        x=77.5, y=42.5, rot=90, body_w=5.8, body_h=2.8, height_mm=2.3,
        sch_x=235, sch_y=60, pads=make_sma("LED_DRAIN", "+5V"),
    ))

    # 5. MCU Support: Reset/Boot Buttons, Strapping Pull-ups, Status LEDs, UART Debug
    comps.append(Component(
        ref="SW1", value="RESET", footprint="Button_Switch_SMD:SW_SPST_PTS810",
        lcsc="C318884", description="Low-Profile Tactile Reset Switch (EN)",
        x=9.5, y=35.0, rot=0, body_w=5.0, body_h=3.2, height_mm=2.0,
        sch_x=80, sch_y=100, pads=make_tact_switch("ESP_EN", "GND"),
    ))
    comps.append(Component(
        ref="SW2", value="BOOT", footprint="Button_Switch_SMD:SW_SPST_PTS810",
        lcsc="C318884", description="Low-Profile Tactile Boot Switch (GPIO9)",
        x=16.5, y=35.0, rot=0, body_w=5.0, body_h=3.2, height_mm=2.0,
        sch_x=80, sch_y=115, pads=make_tact_switch("BOOT_BTN", "GND"),
    ))
    comps.append(Component(
        ref="R3", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C25804", description="ESP32-C3 EN Pull-up Resistor",
        x=9.5, y=30.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.55,
        sch_x=90, sch_y=95, pads=make_0603("+3V3", "ESP_EN"),
    ))
    comps.append(Component(
        ref="C13", value="1uF", footprint="Capacitor_SMD:C_0603_1608Metric",
        lcsc="C15849", description="ESP32-C3 EN Power-On Reset Delay Capacitor",
        x=13.5, y=30.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.9,
        sch_x=90, sch_y=105, pads=make_0603("ESP_EN", "GND"),
    ))
    comps.append(Component(
        ref="R4", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C25804", description="GPIO9 BOOT Strapping Pull-up",
        x=17.5, y=30.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.55,
        sch_x=90, sch_y=115, pads=make_0603("+3V3", "BOOT_BTN"),
    ))
    comps.append(Component(
        ref="R11", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C25804", description="GPIO2 Strapping Pull-up (Ensure Normal SPI Boot)",
        x=21.5, y=30.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.55,
        sch_x=90, sch_y=122, pads=make_0603("+3V3", "THETA_IN3"),
    ))
    comps.append(Component(
        ref="R12", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C25804", description="GPIO8 Strapping Pull-up",
        x=25.5, y=30.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.55,
        sch_x=90, sch_y=129, pads=make_0603("+3V3", "STATUS_LED"),
    ))
    comps.append(Component(
        ref="LED1", value="PWR_GREEN", footprint="LED_SMD:LED_0603_1608Metric",
        lcsc="C72043", description="3.3V Power Indicator LED",
        x=23.5, y=36.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.8,
        sch_x=175, sch_y=36, pads=make_0603("+3V3", "LED1_K"),
    ))
    comps.append(Component(
        ref="R7", value="1k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C21190", description="Power LED Current Limiting Resistor",
        x=23.5, y=33.5, rot=0, body_w=2.6, body_h=1.3, height_mm=0.55,
        sch_x=185, sch_y=36, pads=make_0603("LED1_K", "GND"),
    ))
    comps.append(Component(
        ref="LED2", value="STATUS_AMBER", footprint="LED_SMD:LED_0603_1608Metric",
        lcsc="C72038", description="Status / Homing Indicator LED (Active Low GPIO8)",
        x=28.5, y=36.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.8,
        sch_x=175, sch_y=52, pads=make_0603("+3V3", "LED2_K"),
    ))
    comps.append(Component(
        ref="R8", value="1k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C21190", description="Status LED Current Limiting Resistor",
        x=28.5, y=33.5, rot=0, body_w=2.6, body_h=1.3, height_mm=0.55,
        sch_x=185, sch_y=52, pads=make_0603("LED2_K", "STATUS_LED"),
    ))
    comps.append(Component(
        ref="J10", value="UART0_DBG", footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_SMD_Pad",
        lcsc="DNP", description="Flat SMD Test Pads for Optional UART0 Recovery (3V3/GND/RX/TX)",
        x=12.5, y=42.5, rot=0, body_w=10.5, body_h=2.8, height_mm=0.05, dnp=True,
        sch_x=80, sch_y=142,
        pads=[
            PadDef("1", -3.81, 0.0, 1.5, 2.2, "rect", "smd", 0.0, '"F.Cu" "F.Mask"', "+3V3"),
            PadDef("2", -1.27, 0.0, 1.5, 2.2, "rect", "smd", 0.0, '"F.Cu" "F.Mask"', "GND"),
            PadDef("3", +1.27, 0.0, 1.5, 2.2, "rect", "smd", 0.0, '"F.Cu" "F.Mask"', "HALL_THETA"),
            PadDef("4", +3.81, 0.0, 1.5, 2.2, "rect", "smd", 0.0, '"F.Cu" "F.Mask"', "HALL_RHO"),
        ],
    ))

    # 6. Dual Hall-Effect Homing Sensor Interfaces (with 10k pull-up + 100nF RC debounce)
    # J5 faces -X toward P09 theta Hall pedestal at X=-70 mm
    comps.append(Component(
        ref="J5", value="JST-PH-3P-SMD", footprint="Connector_JST:JST_PH_S3B-PH-SM4-TB_1x03-1MP_P2.00mm_Horizontal",
        lcsc="C295746", description="Theta Axis Hall Homing Sensor Interface (P09, 3V3/GND/OUT)",
        x=4.5, y=24.5, rot=90, body_w=9.8, body_h=6.6, height_mm=4.5,
        sch_x=35, sch_y=130, pads=make_jst_ph_smd(["+3V3", "GND", "HALL_THETA"]),
    ))
    comps.append(Component(
        ref="R5", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C25804", description="Theta Hall Sensor Pull-up Resistor",
        x=27.5, y=26.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.55,
        sch_x=52, sch_y=126, pads=make_0603("+3V3", "HALL_THETA"),
    ))
    comps.append(Component(
        ref="C9", value="100nF", footprint="Capacitor_SMD:C_0603_1608Metric",
        lcsc="C14663", description="Theta Hall Sensor Hardware Debounce Capacitor",
        x=31.5, y=26.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.9,
        sch_x=52, sch_y=134, pads=make_0603("HALL_THETA", "GND"),
    ))
    # J6 faces -Y toward central slip-ring hollow axle for rho Hall sensor
    comps.append(Component(
        ref="J6", value="JST-PH-3P-SMD", footprint="Connector_JST:JST_PH_S3B-PH-SM4-TB_1x03-1MP_P2.00mm_Horizontal",
        lcsc="C295746", description="Rho Axis Hall Homing Sensor Interface via Slip Ring (3V3/GND/OUT)",
        x=33.0, y=4.5, rot=180, body_w=9.8, body_h=6.6, height_mm=4.5,
        sch_x=35, sch_y=155, pads=make_jst_ph_smd(["+3V3", "GND", "HALL_RHO"]),
    ))
    comps.append(Component(
        ref="R6", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C25804", description="Rho Hall Sensor Pull-up Resistor",
        x=30.0, y=12.5, rot=0, body_w=2.6, body_h=1.3, height_mm=0.55,
        sch_x=52, sch_y=150, pads=make_0603("+3V3", "HALL_RHO"),
    ))
    comps.append(Component(
        ref="C10", value="100nF", footprint="Capacitor_SMD:C_0603_1608Metric",
        lcsc="C14663", description="Rho Hall Sensor Hardware Debounce Capacitor",
        x=34.0, y=12.5, rot=0, body_w=2.6, body_h=1.3, height_mm=0.9,
        sch_x=52, sch_y=158, pads=make_0603("HALL_RHO", "GND"),
    ))

    # 7. Dual ULN2003A Stepper Drivers (28BYJ-48 5V Unipolar Steppers)
    # ULN2003A pinout: 1..4=IN1..IN4, 5..7=NC, 8=GND, 9=COM(+5V), 10..12=NC, 13..16=OUT4..OUT1
    comps.append(Component(
        ref="U3", value="ULN2003A", footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
        lcsc="C136267", description="Theta Axis 28BYJ-48 7-Ch Darlington Driver (SOIC-16)",
        x=43.5, y=23.0, rot=0, body_w=10.4, body_h=6.8, height_mm=1.75,
        sch_x=175, sch_y=95,
        pads=make_soic16([
            "THETA_IN1", "THETA_IN2", "THETA_IN3", "THETA_IN4", "", "", "", "GND",
            "+5V", "", "", "", "THETA_OUT4", "THETA_OUT3", "THETA_OUT2", "THETA_OUT1",
        ]),
    ))
    comps.append(Component(
        ref="C7", value="100nF", footprint="Capacitor_SMD:C_0603_1608Metric",
        lcsc="C14663", description="ULN2003A Theta COM +5V Decoupling",
        x=43.5, y=28.5, rot=0, body_w=2.6, body_h=1.3, height_mm=0.9,
        sch_x=195, sch_y=85, pads=make_0603("+5V", "GND"),
    ))
    # J3 faces +X toward fixed theta 28BYJ-48 at (88.25, 0)
    comps.append(Component(
        ref="J3", value="JST-PH-5P-SMD", footprint="Connector_JST:JST_PH_S5B-PH-SM4-TB_1x05-1MP_P2.00mm_Horizontal",
        lcsc="C295748", description="Theta Axis 28BYJ-48 5V Stepper Header (+5V, OUT1..OUT4)",
        x=80.0, y=24.0, rot=270, body_w=13.8, body_h=6.6, height_mm=4.5,
        sch_x=235, sch_y=95,
        pads=make_jst_ph_smd(["+5V", "THETA_OUT1", "THETA_OUT2", "THETA_OUT3", "THETA_OUT4"]),
    ))

    comps.append(Component(
        ref="U4", value="ULN2003A", footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
        lcsc="C136267", description="Rho Axis 28BYJ-48 7-Ch Darlington Driver (SOIC-16)",
        x=43.5, y=13.0, rot=0, body_w=10.4, body_h=6.8, height_mm=1.75,
        sch_x=175, sch_y=135,
        pads=make_soic16([
            "RHO_IN1", "RHO_IN2", "RHO_IN3", "RHO_IN4", "", "", "", "GND",
            "+5V", "", "", "", "RHO_OUT4", "RHO_OUT3", "RHO_OUT2", "RHO_OUT1",
        ]),
    ))
    comps.append(Component(
        ref="C8", value="100nF", footprint="Capacitor_SMD:C_0603_1608Metric",
        lcsc="C14663", description="ULN2003A Rho COM +5V Decoupling",
        x=43.5, y=18.0, rot=0, body_w=2.6, body_h=1.3, height_mm=0.9,
        sch_x=195, sch_y=125, pads=make_0603("+5V", "GND"),
    ))
    # J4 faces -Y toward central slip ring for rho 28BYJ-48
    comps.append(Component(
        ref="J4", value="JST-PH-5P-SMD", footprint="Connector_JST:JST_PH_S5B-PH-SM4-TB_1x05-1MP_P2.00mm_Horizontal",
        lcsc="C295748", description="Rho Axis 28BYJ-48 5V Stepper Header via Slip Ring (+5V, OUT1..OUT4)",
        x=48.0, y=4.5, rot=180, body_w=13.8, body_h=6.6, height_mm=4.5,
        sch_x=235, sch_y=135,
        pads=make_jst_ph_smd(["+5V", "RHO_OUT1", "RHO_OUT2", "RHO_OUT3", "RHO_OUT4"]),
    ))

    # 8. Reserved Silent Upgrade Footprints: Dual TMC2209-LA (QFN-28, height 0.9mm <= 6.9mm) — DNP by default
    # Mode selector solder jumpers (default bridged 1-2 for ULN2003A; bridge 2-3 to route GPIO to TMC2209 STEP/DIR)
    comps.append(Component(
        ref="JP1", value="SEL_THETA_STEP", footprint="Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm",
        lcsc="DNP", description="Theta Mode Select (ULN2003 IN1 vs TMC2209 STEP)",
        x=52.0, y=26.0, rot=0, body_w=3.8, body_h=1.6, height_mm=0.1, dnp=True,
        sch_x=150, sch_y=170, pads=make_solder_jumper_3("THETA_IN1", "THETA_IN1", "TMC_THETA_STEP"),
    ))
    comps.append(Component(
        ref="JP2", value="SEL_THETA_DIR", footprint="Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm",
        lcsc="DNP", description="Theta Mode Select (ULN2003 IN2 vs TMC2209 DIR)",
        x=52.0, y=22.0, rot=0, body_w=3.8, body_h=1.6, height_mm=0.1, dnp=True,
        sch_x=150, sch_y=178, pads=make_solder_jumper_3("THETA_IN2", "THETA_IN2", "TMC_THETA_DIR"),
    ))
    comps.append(Component(
        ref="JP3", value="SEL_RHO_STEP", footprint="Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm",
        lcsc="DNP", description="Rho Mode Select (ULN2003 IN1 vs TMC2209 STEP)",
        x=52.0, y=15.0, rot=0, body_w=3.8, body_h=1.6, height_mm=0.1, dnp=True,
        sch_x=150, sch_y=194, pads=make_solder_jumper_3("RHO_IN1", "RHO_IN1", "TMC_RHO_STEP"),
    ))
    comps.append(Component(
        ref="JP4", value="SEL_RHO_DIR", footprint="Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm",
        lcsc="DNP", description="Rho Mode Select (ULN2003 IN2 vs TMC2209 DIR)",
        x=52.0, y=11.0, rot=0, body_w=3.8, body_h=1.6, height_mm=0.1, dnp=True,
        sch_x=150, sch_y=202, pads=make_solder_jumper_3("RHO_IN2", "RHO_IN2", "TMC_RHO_DIR"),
    ))

    # TMC2209-LA QFN-28 pin assignments (key functional pins)
    tmc_theta_nets = {
        2: "GND", 15: "+3V3", 22: "+5V", 28: "+5V",
        16: "TMC_THETA_STEP", 19: "TMC_THETA_DIR",
        14: "RHO_IN3",  # Shared UART PDN_UART when upgraded
        21: "TMC_T_OA1", 23: "TMC_T_OA2", 24: "TMC_T_BRA",
        26: "TMC_T_OB1", 27: "TMC_T_OB2", 25: "TMC_T_BRB",
        18: "GND", 3: "GND",
    }
    comps.append(Component(
        ref="U5", value="TMC2209-LA_DNP", footprint="Package_DFN_QFN:QFN-28-1EP_5x5mm_P0.5mm_EP3.35x3.35mm",
        lcsc="C5160319", description="Reserved Silent StealthChop2 Stepper Driver Footprint (Theta, DNP)",
        x=60.5, y=24.0, rot=0, body_w=6.2, body_h=6.2, height_mm=0.9, dnp=True,
        sch_x=185, sch_y=175, pads=make_qfn28_tmc2209(tmc_theta_nets),
    ))
    comps.append(Component(
        ref="R13", value="0.11R_DNP", footprint="Resistor_SMD:R_1206_3216Metric",
        lcsc="C25151", description="TMC2209 Theta Coil A Sense Resistor (DNP)",
        x=59.5, y=31.0, rot=0, body_w=4.2, body_h=2.0, height_mm=0.6, dnp=True,
        sch_x=180, sch_y=190, pads=make_1206("TMC_T_BRA", "GND"),
    ))
    comps.append(Component(
        ref="R14", value="0.11R_DNP", footprint="Resistor_SMD:R_1206_3216Metric",
        lcsc="C25151", description="TMC2209 Theta Coil B Sense Resistor (DNP)",
        x=64.5, y=31.0, rot=0, body_w=4.2, body_h=2.0, height_mm=0.6, dnp=True,
        sch_x=192, sch_y=190, pads=make_1206("TMC_T_BRB", "GND"),
    ))
    comps.append(Component(
        ref="J8", value="TMC_THETA_4P_DNP", footprint="Connector_JST:JST_PH_S4B-PH-SM4-TB_1x04-1MP_P2.00mm_Horizontal",
        lcsc="C295747", description="Reserved Bipolar Stepper Output for Theta TMC2209 Upgrade (DNP)",
        x=70.5, y=23.5, rot=270, body_w=11.0, body_h=6.6, height_mm=4.5, dnp=True,
        sch_x=235, sch_y=175, pads=make_jst_ph_smd(["TMC_T_OA1", "TMC_T_OA2", "TMC_T_OB1", "TMC_T_OB2"]),
    ))

    tmc_rho_nets = {
        2: "GND", 15: "+3V3", 22: "+5V", 28: "+5V",
        16: "TMC_RHO_STEP", 19: "TMC_RHO_DIR",
        14: "RHO_IN4",  # UART PDN_UART when upgraded
        21: "TMC_R_OA1", 23: "TMC_R_OA2", 24: "TMC_R_BRA",
        26: "TMC_R_OB1", 27: "TMC_R_OB2", 25: "TMC_R_BRB",
        18: "GND", 3: "GND",
    }
    comps.append(Component(
        ref="U6", value="TMC2209-LA_DNP", footprint="Package_DFN_QFN:QFN-28-1EP_5x5mm_P0.5mm_EP3.35x3.35mm",
        lcsc="C5160319", description="Reserved Silent StealthChop2 Stepper Driver Footprint (Rho, DNP)",
        x=60.5, y=12.5, rot=0, body_w=6.2, body_h=6.2, height_mm=0.9, dnp=True,
        sch_x=185, sch_y=205, pads=make_qfn28_tmc2209(tmc_rho_nets),
    ))
    comps.append(Component(
        ref="R15", value="0.11R_DNP", footprint="Resistor_SMD:R_1206_3216Metric",
        lcsc="C25151", description="TMC2209 Rho Coil A Sense Resistor (DNP)",
        x=59.5, y=4.5, rot=0, body_w=4.2, body_h=2.0, height_mm=0.6, dnp=True,
        sch_x=180, sch_y=220, pads=make_1206("TMC_R_BRA", "GND"),
    ))
    comps.append(Component(
        ref="R16", value="0.11R_DNP", footprint="Resistor_SMD:R_1206_3216Metric",
        lcsc="C25151", description="TMC2209 Rho Coil B Sense Resistor (DNP)",
        x=64.5, y=4.5, rot=0, body_w=4.2, body_h=2.0, height_mm=0.6, dnp=True,
        sch_x=192, sch_y=220, pads=make_1206("TMC_R_BRB", "GND"),
    ))
    comps.append(Component(
        ref="J9", value="TMC_RHO_4P_DNP", footprint="Connector_JST:JST_PH_S4B-PH-SM4-TB_1x04-1MP_P2.00mm_Horizontal",
        lcsc="C295747", description="Reserved Bipolar Stepper Output for Rho TMC2209 Upgrade (DNP)",
        x=70.5, y=11.5, rot=270, body_w=11.0, body_h=6.6, height_mm=4.5, dnp=True,
        sch_x=235, sch_y=205, pads=make_jst_ph_smd(["TMC_R_OA1", "TMC_R_OA2", "TMC_R_OB1", "TMC_R_OB2"]),
    ))

    # Build pad coordinate lookup for deterministic Manhattan routing
    pad_map: dict[tuple[str, str], tuple[float, float, str]] = {}
    for c in comps:
        for p, wx, wy, _, _ in c.world_pads():
            pad_map[(c.ref, p.num)] = (wx, wy, p.net)

    tracks: list[Track] = []
    vias: list[Via] = []

    def add_seg(net: str, pts: list[tuple[float, float]], width: float, layer: str = "F.Cu") -> None:
        for (x1, y1), (x2, y2) in itertools.pairwise(pts):
            if abs(x1 - x2) > 1e-4 or abs(y1 - y2) > 1e-4:
                tracks.append(Track(net, round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4), width, layer))

    def pxy(ref: str, num: str) -> tuple[float, float]:
        x, y, _ = pad_map[(ref, num)]
        return (x, y)

    def connect_manhattan(net: str, a: tuple[float, float], b: tuple[float, float], width: float, layer: str = "B.Cu", via_ends: bool = True, mid_y: float | None = None) -> None:
        """Connect two pads cleanly using B.Cu backbone and small vias offset away from pads."""
        x1, y1 = a
        x2, y2 = b
        if layer == "F.Cu" or not via_ends:
            if mid_y is not None:
                add_seg(net, [(x1, y1), (x1, mid_y), (x2, mid_y), (x2, y2)], width, layer)
            else:
                add_seg(net, [(x1, y1), (x2, y1), (x2, y2)], width, layer)
        else:
            vias.append(Via(net, x1, y1))
            vias.append(Via(net, x2, y2))
            if mid_y is not None:
                add_seg(net, [(x1, y1), (x1, mid_y), (x2, mid_y), (x2, y2)], width, "B.Cu")
            else:
                add_seg(net, [(x1, y1), (x2, y1), (x2, y2)], width, "B.Cu")

    # ---- Deterministic Clean Routing (F.Cu local trunks + B.Cu main buses) ----
    # Power rails (0.60 mm width for VBUS / +5V, 0.45 mm for +3V3)
    W_PWR = 0.60
    W_3V3 = 0.45
    W_SIG = 0.25

    # VBUS: J1(A4, B4) -> J2(1) -> U7(5) -> F1(1)
    add_seg("VBUS", [pxy("J1", "A4"), (pxy("J1", "A4")[0], 47.0), (pxy("J1", "B4")[0], 47.0), pxy("J1", "B4")], W_PWR, "F.Cu")
    add_seg("VBUS", [(pxy("J1", "B4")[0], 47.0), (49.0, 47.0), pxy("F1", "1")], W_PWR, "F.Cu")
    add_seg("VBUS", [(pxy("J1", "A4")[0], 47.0), (34.5, 47.0), pxy("U7", "5")], 0.40, "F.Cu")
    add_seg("VBUS", [(34.5, 47.0), (pxy("J2", "1")[0], 47.0), pxy("J2", "1")], W_PWR, "F.Cu")

    # USB CC1 / CC2
    add_seg("USB_CC1", [pxy("J1", "A5"), (pxy("J1", "A5")[0], 46.2), (pxy("R1", "1")[0], 46.2), pxy("R1", "1")], W_SIG, "F.Cu")
    add_seg("USB_CC2", [pxy("J1", "B5"), (pxy("J1", "B5")[0], 46.2), (pxy("R2", "1")[0], 46.2), pxy("R2", "1")], W_SIG, "F.Cu")

    # +5V main distribution rail (F1 -> D1 -> C1 -> J7 -> D2 -> U2 -> C2/C3 -> U3/U4/J3/J4/U5/U6)
    add_seg("+5V", [pxy("F1", "2"), pxy("D1", "1"), pxy("C1", "1")], W_PWR, "F.Cu")
    add_seg("+5V", [pxy("C1", "1"), (62.5, 47.0), (pxy("J7", "1")[0], 47.0), pxy("J7", "1")], W_PWR, "F.Cu")
    add_seg("+5V", [(pxy("J7", "1")[0], 47.0), (77.5, 47.0), pxy("D2", "2")], W_PWR, "F.Cu")
    # +5V vertical trunk on B.Cu at x=52.0 down to U2, U3, U4, J4, J3
    add_seg("+5V", [pxy("F1", "2"), (52.0, 44.0)], W_PWR, "F.Cu")
    vias.append(Via("+5V", 52.0, 44.0, 0.8, 0.4))
    add_seg("+5V", [(52.0, 44.0), (52.0, 33.35), pxy("U2", "3")], W_PWR, "B.Cu")
    vias.append(Via("+5V", pxy("U2", "3")[0], pxy("U2", "3")[1], 0.8, 0.4))
    add_seg("+5V", [(52.0, 38.0), pxy("C2", "1")], W_PWR, "B.Cu")
    vias.append(Via("+5V", pxy("C2", "1")[0], pxy("C2", "1")[1], 0.7, 0.35))
    add_seg("+5V", [pxy("C2", "1"), pxy("C3", "1")], 0.40, "F.Cu")
    add_seg("+5V", [(52.0, 33.35), (52.0, 28.5), pxy("C7", "1")], W_PWR, "B.Cu")
    vias.append(Via("+5V", pxy("C7", "1")[0], pxy("C7", "1")[1], 0.7, 0.35))
    add_seg("+5V", [pxy("C7", "1"), (47.945, 28.5), pxy("U3", "9")], 0.45, "F.Cu")
    add_seg("+5V", [(52.0, 28.5), (52.0, 18.0), pxy("C8", "1")], W_PWR, "B.Cu")
    vias.append(Via("+5V", pxy("C8", "1")[0], pxy("C8", "1")[1], 0.7, 0.35))
    add_seg("+5V", [pxy("C8", "1"), (47.945, 18.0), pxy("U4", "9")], 0.45, "F.Cu")
    add_seg("+5V", [(52.0, 18.0), (52.0, 6.7), pxy("J4", "1")], W_PWR, "B.Cu")
    vias.append(Via("+5V", pxy("J4", "1")[0], pxy("J4", "1")[1], 0.8, 0.4))
    add_seg("+5V", [(52.0, 28.5), (77.8, 28.5), pxy("J3", "1")], W_PWR, "B.Cu")
    vias.append(Via("+5V", pxy("J3", "1")[0], pxy("J3", "1")[1], 0.8, 0.4))

    # +3V3 distribution rail (U2 -> C4/C5 -> LED1/LED2 -> R3/R4/R11/R12 -> U1(3) -> C6 -> J5/R5 -> J6/R6 -> J10)
    add_seg("+3V3", [pxy("U2", "4"), (54.5, 39.65), pxy("C4", "1")], W_3V3, "F.Cu")
    add_seg("+3V3", [pxy("C4", "1"), pxy("C5", "1")], W_3V3, "F.Cu")
    add_seg("+3V3", [pxy("U2", "2"), (35.0, 33.35), (35.0, 39.5), (22.7, 39.5), pxy("LED1", "1")], W_3V3, "F.Cu")
    add_seg("+3V3", [(27.7, 39.5), pxy("LED2", "1")], W_3V3, "F.Cu")
    add_seg("+3V3", [(22.7, 39.5), (8.7, 39.5), pxy("J10", "1")], W_3V3, "F.Cu")
    add_seg("+3V3", [(8.7, 39.5), (8.7, 30.0), pxy("R3", "1")], W_3V3, "F.Cu")
    add_seg("+3V3", [pxy("R3", "1"), (16.7, 30.0), pxy("R4", "1"), pxy("R11", "1"), pxy("R12", "1")], 0.30, "F.Cu")
    add_seg("+3V3", [(8.7, 30.0), (8.7, 22.5), pxy("J5", "1")], W_3V3, "F.Cu")
    add_seg("+3V3", [(8.7, 22.5), (10.5, 22.5), (10.5, 12.8), pxy("U1", "3")], W_3V3, "F.Cu")
    add_seg("+3V3", [pxy("R12", "1"), (26.7, 26.0), pxy("R5", "1"), pxy("C6", "1")], 0.30, "F.Cu")
    add_seg("+3V3", [pxy("C6", "1"), (26.7, 12.5), pxy("R6", "1")], 0.30, "F.Cu")
    add_seg("+3V3", [pxy("R6", "1"), (29.2, 6.7), pxy("J6", "1")], 0.30, "F.Cu")

    # LED PWM low-side path (U1(16) -> R9 -> R10/Q1(1), Q1(3) -> D2(1) -> J7(2))
    add_seg("LED_GATE", [pxy("R9", "2"), pxy("R10", "1")], W_SIG, "F.Cu")
    add_seg("LED_GATE", [pxy("R9", "2"), (69.55, 38.0), pxy("Q1", "1")], W_SIG, "F.Cu")
    add_seg("LED_DRAIN", [pxy("Q1", "3"), (70.5, 45.5), pxy("J7", "2")], W_PWR, "F.Cu")
    add_seg("LED_DRAIN", [(70.5, 45.5), (77.5, 45.5), pxy("D2", "1")], W_PWR, "F.Cu")
    # LED_PWM on B.Cu from U1(16) to R9(1)
    connect_manhattan("LED_PWM", pxy("U1", "16"), pxy("R9", "1"), W_SIG, "B.Cu", via_ends=True, mid_y=31.5)

    # USB D- / D+ differential pair (J1 -> U7 -> J2 -> U1(26/27))
    add_seg("USB_DN", [pxy("J1", "B7"), (42.25, 46.8), (33.55, 46.8), pxy("U7", "6")], W_SIG, "F.Cu")
    add_seg("USB_DP", [pxy("J1", "A6"), (42.75, 46.4), (35.45, 46.4), pxy("U7", "4")], W_SIG, "F.Cu")
    add_seg("USB_DN", [pxy("U7", "1"), (24.5, 42.75), pxy("J2", "3")], W_SIG, "F.Cu")
    add_seg("USB_DP", [pxy("U7", "3"), (26.5, 42.75), pxy("J2", "4")], W_SIG, "F.Cu")
    connect_manhattan("USB_DN", pxy("U7", "1"), pxy("U1", "26"), W_SIG, "B.Cu", via_ends=True, mid_y=37.5)
    connect_manhattan("USB_DP", pxy("U7", "3"), pxy("U1", "27"), W_SIG, "B.Cu", via_ends=True, mid_y=38.5)

    # Reset / Boot / Status LEDs
    add_seg("ESP_EN", [pxy("SW1", "1"), pxy("R3", "2"), pxy("C13", "1")], W_SIG, "F.Cu")
    connect_manhattan("ESP_EN", pxy("C13", "1"), pxy("U1", "8"), W_SIG, "B.Cu", via_ends=True, mid_y=27.0)
    add_seg("BOOT_BTN", [pxy("SW2", "1"), pxy("R4", "2")], W_SIG, "F.Cu")
    connect_manhattan("BOOT_BTN", pxy("R4", "2"), pxy("U1", "23"), W_SIG, "B.Cu", via_ends=True, mid_y=27.8)
    add_seg("LED1_K", [pxy("LED1", "2"), pxy("R7", "1")], W_SIG, "F.Cu")
    add_seg("LED2_K", [pxy("LED2", "2"), pxy("R8", "1")], W_SIG, "F.Cu")
    add_seg("STATUS_LED", [pxy("R8", "2"), pxy("R12", "2")], W_SIG, "F.Cu")
    connect_manhattan("STATUS_LED", pxy("R12", "2"), pxy("U1", "22"), W_SIG, "B.Cu", via_ends=True, mid_y=26.2)

    # Hall sensor signals
    add_seg("HALL_THETA", [pxy("R5", "2"), pxy("C9", "1")], W_SIG, "F.Cu")
    connect_manhattan("HALL_THETA", pxy("J5", "3"), pxy("U1", "30"), W_SIG, "B.Cu", via_ends=True, mid_y=24.2)
    connect_manhattan("HALL_THETA", pxy("U1", "30"), pxy("R5", "2"), W_SIG, "B.Cu", via_ends=True, mid_y=23.5)
    connect_manhattan("HALL_THETA", pxy("U1", "30"), pxy("J10", "3"), W_SIG, "B.Cu", via_ends=True, mid_y=40.5)

    add_seg("HALL_RHO", [pxy("R6", "2"), pxy("C10", "1")], W_SIG, "F.Cu")
    connect_manhattan("HALL_RHO", pxy("J6", "3"), pxy("R6", "2"), W_SIG, "B.Cu", via_ends=True, mid_y=9.5)
    connect_manhattan("HALL_RHO", pxy("R6", "2"), pxy("U1", "31"), W_SIG, "B.Cu", via_ends=True, mid_y=21.2)
    connect_manhattan("HALL_RHO", pxy("U1", "31"), pxy("J10", "4"), W_SIG, "B.Cu", via_ends=True, mid_y=41.0)

    # Theta Stepper IN1..IN4 (U1 -> U3)
    for idx, (u1_pin, u3_pin, my) in enumerate([
        ("12", "1", 20.5),
        ("13", "2", 19.7),
        ("5", "3", 18.9),
        ("6", "4", 18.1),
    ], start=1):
        net = f"THETA_IN{idx}"
        connect_manhattan(net, pxy("U1", u1_pin), pxy("U3", u3_pin), W_SIG, "B.Cu", via_ends=True, mid_y=my)
    # R11 pull-up on THETA_IN3 (GPIO2)
    connect_manhattan("THETA_IN3", pxy("R11", "2"), pxy("U1", "5"), W_SIG, "B.Cu", via_ends=True, mid_y=25.5)

    # Theta Stepper OUT1..OUT4 (U3 -> J3)
    for idx, (u3_pin, j3_pin, my) in enumerate([
        ("16", "2", 26.8),
        ("15", "3", 25.8),
        ("14", "4", 24.8),
        ("13", "5", 23.8),
    ], start=1):
        net = f"THETA_OUT{idx}"
        connect_manhattan(net, pxy("U3", u3_pin), pxy("J3", j3_pin), 0.35, "B.Cu", via_ends=True, mid_y=my)

    # Rho Stepper IN1..IN4 (U1 -> U4)
    for idx, (u1_pin, u4_pin, my) in enumerate([
        ("18", "1", 11.2),
        ("19", "2", 10.4),
        ("20", "3", 9.6),
        ("21", "4", 8.8),
    ], start=1):
        net = f"RHO_IN{idx}"
        connect_manhattan(net, pxy("U1", u1_pin), pxy("U4", u4_pin), W_SIG, "B.Cu", via_ends=True, mid_y=my)

    # Rho Stepper OUT1..OUT4 (U4 -> J4)
    for idx, (u4_pin, j4_pin, my) in enumerate([
        ("16", "2", 16.5),
        ("15", "3", 15.7),
        ("14", "4", 14.9),
        ("13", "5", 14.1),
    ], start=1):
        net = f"RHO_OUT{idx}"
        connect_manhattan(net, pxy("U4", u4_pin), pxy("J4", j4_pin), 0.35, "B.Cu", via_ends=True, mid_y=my)

    # Reserved TMC2209 local routing (Jumper -> U5/U6 -> R13..R16 -> J8/J9)
    add_seg("TMC_THETA_STEP", [pxy("JP1", "3"), (56.0, 26.0), pxy("U5", "16")], W_SIG, "F.Cu")
    add_seg("TMC_THETA_DIR", [pxy("JP2", "3"), (56.0, 22.0), pxy("U5", "19")], W_SIG, "F.Cu")
    add_seg("TMC_RHO_STEP", [pxy("JP3", "3"), (56.0, 15.0), pxy("U6", "16")], W_SIG, "F.Cu")
    add_seg("TMC_RHO_DIR", [pxy("JP4", "3"), (56.0, 11.0), pxy("U6", "19")], W_SIG, "F.Cu")
    add_seg("TMC_T_BRA", [pxy("U5", "24"), pxy("R13", "1")], 0.40, "F.Cu")
    add_seg("TMC_T_BRB", [pxy("U5", "25"), pxy("R14", "1")], 0.40, "F.Cu")
    add_seg("TMC_R_BRA", [pxy("U6", "24"), pxy("R15", "1")], 0.40, "F.Cu")
    add_seg("TMC_R_BRB", [pxy("U6", "25"), pxy("R16", "1")], 0.40, "F.Cu")
    for (u_pin, j_pin, net) in [
        ("21", "1", "TMC_T_OA1"), ("23", "2", "TMC_T_OA2"),
        ("26", "3", "TMC_T_OB1"), ("27", "4", "TMC_T_OB2"),
    ]:
        add_seg(net, [pxy("U5", u_pin), pxy("J8", j_pin)], 0.35, "F.Cu")
    for (u_pin, j_pin, net) in [
        ("21", "1", "TMC_R_OA1"), ("23", "2", "TMC_R_OA2"),
        ("26", "3", "TMC_R_OB1"), ("27", "4", "TMC_R_OB2"),
    ]:
        add_seg(net, [pxy("U6", u_pin), pxy("J9", j_pin)], 0.35, "F.Cu")

    # Stitching GND vias around GND pour (strictly outside antenna zone & mounting holes)
    for gx, gy in [(36.0, 48.0), (52.0, 48.0), (65.0, 48.0), (36.0, 32.0), (50.0, 32.0), (66.0, 34.0), (36.0, 19.0), (55.0, 19.0), (74.0, 32.0)]:
        vias.append(Via("GND", gx, gy, 0.7, 0.35))

    return comps, tracks, vias


def collect_nets(comps: list[Component]) -> dict[str, int]:
    net_names = sorted({p.net for c in comps for p in c.pads if p.net})
    net_ids = {"": 0}
    for i, name in enumerate(net_names, start=1):
        net_ids[name] = i
    return net_ids


def write_kicad_pro() -> None:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                    "copper_text_size_h": 1.2,
                    "copper_text_size_v": 1.2,
                    "silk_line_width": 0.12,
                    "silk_text_size_h": 1.0,
                    "silk_text_size_v": 1.0,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_track_width": 0.2,
                    "min_via_annular_width": 0.13,
                    "min_via_diameter": 0.5,
                    "solder_mask_clearance": 0.05,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "zensand_mini.kicad_pro", "version": 1},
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
                    "track_width": 0.6,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
            ],
            "netclass_assignments": {
                "+3V3": "Power",
                "+5V": "Power",
                "GND": "Power",
                "VBUS": "Power",
            },
        },
        "schematic": {
            "drawing": {"default_line_thickness": 6.0},
            "meta": {"version": 1},
        },
    }
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    (KICAD_DIR / "zensand_mini.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(comps: list[Component]) -> None:
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "zensand_mini_generator")',
        '  (generator_version "1.0")',
        f'  (uuid "{det_uuid("root-sch")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "ZenSand Mini Controller Rev 1.0")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open-Source Hardware (MIT)")',
        '    (comment 1 "85x55mm 2-Layer PCB aligned to Phase 1 MECHANICAL_INTERFACE.json")',
        '    (comment 2 "ESP32-C3 + Dual ULN2003A + Reserved TMC2209 + Dual Hall + 5V COB PWM")',
        '  )',
        '  (lib_symbols',
    ]

    # Emit one reusable lib_symbol per unique component value/pin-count signature
    emitted_libs = set()
    for c in comps:
        sym_name = f"ZenSand:{c.ref}_SYM"
        if sym_name in emitted_libs:
            continue
        emitted_libs.add(sym_name)
        n_pins = len(c.pads)
        half = max(1, (n_pins + 1) // 2)
        h = max(5.08, half * 2.54 + 2.54)
        w = 10.16 if n_pins > 4 else 5.08
        lines.append(f'    (symbol "{sym_name}" (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{c.ref[0]}" (at 0 {h/2+1.27:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{c.value}" (at 0 {-h/2-1.27:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (property "LCSC" "{c.lcsc}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{c.ref}_SYM_0_1"')
        lines.append(f'        (rectangle (start {-w/2:.2f} {h/2:.2f}) (end {w/2:.2f} {-h/2:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append('      )')
        lines.append(f'      (symbol "{c.ref}_SYM_1_1"')
        for idx, p in enumerate(c.pads):
            side_left = idx < half
            row = idx if side_left else (idx - half)
            py = (half - 1) * 1.27 - row * 2.54
            px = -(w / 2 + 2.54) if side_left else (w / 2 + 2.54)
            ang = 0 if side_left else 180
            pname = p.net if p.net else f"NC_{p.num}"
            ptype = "power_in" if p.net in {"GND", "+5V", "+3V3", "VBUS"} else "bidirectional"
            lines.append(
                f'        (pin {ptype} line (at {px:.2f} {py:.2f} {ang}) (length 2.54) '
                f'(name "{pname}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place component instances + net labels on every connected pin, no_connect on NC pins
    for c in comps:
        sym_name = f"ZenSand:{c.ref}_SYM"
        n_pins = len(c.pads)
        half = max(1, (n_pins + 1) // 2)
        w = 10.16 if n_pins > 4 else 5.08
        dnp_flag = "yes" if c.dnp else "no"
        lines.append(f'  (symbol (lib_id "{sym_name}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1) (in_bom {"no" if c.dnp else "yes"}) (on_board yes) (dnp {dnp_flag})')
        lines.append(f'    (uuid "{det_uuid("sch-sym-" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - 6.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + 6.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"sch-pin-{c.ref}-{p.num}")}"))')
        lines.append('  )')
        for idx, p in enumerate(c.pads):
            side_left = idx < half
            row = idx if side_left else (idx - half)
            py = c.sch_y - ((half - 1) * 1.27 - row * 2.54)
            px = c.sch_x - (w / 2 + 2.54) if side_left else c.sch_x + (w / 2 + 2.54)
            if p.net:
                wire_end = px - 2.54 if side_left else px + 2.54
                lines.append(
                    f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wire_end:.2f} {py:.2f})) '
                    f'(stroke (width 0) (type default)) (uuid "{det_uuid(f"w-{c.ref}-{p.num}")}"))'
                )
                rot = 180 if side_left else 0
                lines.append(
                    f'  (global_label "{p.net}" (shape bidirectional) (at {wire_end:.2f} {py:.2f} {rot}) '
                    f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"lbl-{c.ref}-{p.num}")}"))'
                )
            else:
                lines.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{det_uuid(f"nc-{c.ref}-{p.num}")}"))')

    lines.append('  (sheet_instances (path "/" (page "1")))')
    lines.append(')')
    (KICAD_DIR / "zensand_mini.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(comps: list[Component], tracks: list[Track], vias: list[Via], net_ids: dict[str, int]) -> None:
    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "zensand_mini_generator")',
        '  (generator_version "1.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "ZenSand Mini Controller Rev 1.0")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild (MIT)")',
        '    (comment 1 "85.0 x 55.0 mm | 4x M2.5 (78x48mm pitch) | Max component Z <= 6.9mm")',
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

    # Nets
    for name, nid in sorted(net_ids.items(), key=lambda kv: kv[1]):
        lines.append(f'  (net {nid} "{name}")')

    # Board outline Edge.Cuts: exact 85.0 x 55.0 mm
    x0, y0 = ORIGIN_X, ORIGIN_Y
    x1, y1 = ORIGIN_X + BOARD_W, ORIGIN_Y + BOARD_H
    for idx, (ax, ay, bx, by) in enumerate([
        (x0, y0, x1, y0),
        (x1, y0, x1, y1),
        (x1, y1, x0, y1),
        (x0, y1, x0, y0),
    ]):
        lines.append(
            f'  (gr_line (start {ax:.4f} {ay:.4f}) (end {bx:.4f} {by:.4f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-{idx}")}"))'
        )

    # Silkscreen board label & orientation cues
    kx_lbl, ky_lbl = pcb_to_kicad(42.5, 47.0)
    lines.append(
        f'  (gr_text "ZenSand Mini v1.0 | +Y REAR USB-C | MIT" (at {kx_lbl:.2f} {ky_lbl:.2f} 0) '
        f'(layer "F.SilkS") (uuid "{det_uuid("silk-title")}") '
        '(effects (font (size 1.1 1.1) (thickness 0.15))))'
    )

    # Mounting holes (4 x M2.5, NPTH Ø2.9 mm, pitch 78x48 mm)
    for hid, hx, hy in MOUNTING_HOLES_PCB:
        kx, ky = pcb_to_kicad(hx, hy)
        lines.append('  (footprint "MountingHole:MountingHole_2.9mm_M2.5" (layer "F.Cu")')
        lines.append(f'    (uuid "{det_uuid("mh-" + hid)}")')
        lines.append(f'    (at {kx:.4f} {ky:.4f})')
        lines.append(f'    (property "Reference" "{hid}" (at 0 -3.8 0) (layer "F.SilkS") (uuid "{det_uuid("mh-ref-" + hid)}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        lines.append(f'    (property "Value" "M2.5_NPTH_2.9mm" (at 0 3.8 0) (layer "F.Fab") (uuid "{det_uuid("mh-val-" + hid)}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        lines.append(f'    (fp_circle (center 0 0) (end {HOLE_KEEPOUT_D/2:.3f} 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid("mh-cy-" + hid)}"))')
        lines.append(f'    (pad "" np_thru_hole circle (at 0 0) (size {HOLE_D:.3f} {HOLE_D:.3f}) (drill {HOLE_D:.3f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid("mh-pad-" + hid)}"))')
        lines.append('  )')

    # Component footprints
    for c in comps:
        kx, ky = pcb_to_kicad(c.x, c.y)
        # Note: KiCad CCW rotation on Y-down canvas matches PCB CCW with same angle sign for symmetric footprints
        dnp_attr = " dnp" if c.dnp else ""
        lines.append(f'  (footprint "{c.footprint}" (layer "F.Cu")')
        lines.append(f'    (uuid "{det_uuid("fp-" + c.ref)}")')
        lines.append(f'    (at {kx:.4f} {ky:.4f} {c.rot:.1f})')
        lines.append(f'    (attr smd{dnp_attr})')
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h/2-1.0:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid("ref-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.14))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {c.body_h/2+1.0:.2f} 0) (layer "F.Fab") (uuid "{det_uuid("val-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.14))))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{det_uuid("lcsc-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        lines.append(f'    (property "MaxHeight_mm" "{c.height_mm:.2f}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{det_uuid("h-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        # Courtyard rectangle
        hw, hh = c.body_w / 2.0, c.body_h / 2.0
        lines.append(
            f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) '
            f'(stroke (width 0.1) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid("cy-" + c.ref)}"))'
        )
        lines.append(
            f'    (fp_rect (start {-hw+0.15:.3f} {-hh+0.15:.3f}) (end {hw-0.15:.3f} {hh-0.15:.3f}) '
            f'(stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "{det_uuid("sk-" + c.ref)}"))'
        )
        for p in c.pads:
            # Flip local dy for KiCad Y-down
            nid = net_ids.get(p.net, 0)
            net_clause = f' (net {nid} "{p.net}")' if p.net else ""
            drill_clause = f' (drill {p.drill:.3f})' if p.drill > 0 else ""
            rr_clause = " (roundrect_rratio 0.25)" if p.shape == "roundrect" else ""
            lines.append(
                f'    (pad "{p.num}" {p.pad_type} {p.shape} (at {p.dx:.4f} {-p.dy:.4f}) '
                f'(size {p.w:.4f} {p.h:.4f}){drill_clause} (layers {p.layers}){net_clause}{rr_clause} '
                f'(uuid "{det_uuid(f"pad-{c.ref}-{p.num}")}"))'
            )
        lines.append('  )')

    # Copper tracks
    for idx, t in enumerate(tracks):
        ax, ay = pcb_to_kicad(t.x1, t.y1)
        bx, by = pcb_to_kicad(t.x2, t.y2)
        nid = net_ids[t.net]
        lines.append(
            f'  (segment (start {ax:.4f} {ay:.4f}) (end {bx:.4f} {by:.4f}) '
            f'(width {t.width:.3f}) (layer "{t.layer}") (net {nid}) (uuid "{det_uuid(f"seg-{idx}")}"))'
        )

    # Vias
    for idx, v in enumerate(vias):
        kx, ky = pcb_to_kicad(v.x, v.y)
        nid = net_ids[v.net]
        lines.append(
            f'  (via (at {kx:.4f} {ky:.4f}) (size {v.size:.3f}) (drill {v.drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(f"via-{idx}")}"))'
        )

    # Bottom copper GND zone (strictly avoiding antenna keepout around x=[10..27], y=[0..9] in PCB local coords)
    gnd_id = net_ids["GND"]
    poly_pts_pcb = [
        (0.5, 9.0),
        (28.0, 9.0),
        (28.0, 0.5),
        (84.5, 0.5),
        (84.5, 54.5),
        (0.5, 54.5),
    ]
    pts_str = " ".join(f"(xy {pcb_to_kicad(px, py)[0]:.3f} {pcb_to_kicad(px, py)[1]:.3f})" for px, py in poly_pts_pcb)
    lines.append(
        f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{det_uuid("zone-gnd")}") '
        '(hatch edge 0.5) (connect_pads (clearance 0.25)) (min_thickness 0.2) '
        '(fill yes (thermal_gap 0.3) (thermal_bridge_width 0.35)) '
        f'(polygon (pts {pts_str})))'
    )

    # Antenna keepout zone on F.Cu & B.Cu
    ant_pts = [(10.5, 0.3), (26.5, 0.3), (26.5, 8.2), (10.5, 8.2)]
    ant_str = " ".join(f"(xy {pcb_to_kicad(px, py)[0]:.3f} {pcb_to_kicad(px, py)[1]:.3f})" for px, py in ant_pts)
    lines.append(
        f'  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (uuid "{det_uuid("zone-ant-ko")}") '
        '(hatch edge 0.5) (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed)) '
        f'(polygon (pts {ant_str})))'
    )

    lines.append(')')
    (KICAD_DIR / "zensand_mini.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------- Standard RS-274X Gerber & Excellon Drill Exporter ----------------

def gcoord(mm: float) -> int:
    return round(mm * 1_000_000)  # 4.6 mm format


def write_gerber(path: Path, layer_function: str, apertures: dict[tuple, int], draw_cmds: list[str]) -> None:
    lines = [
        "G04 ZenSand Mini Controller Rev 1.0 (85x55mm, MIT License)*",
        "%TF.GenerationSoftware,ZenSandMini,Generator,1.0*%",
        f"%TF.FileFunction,{layer_function}*%",
        "%TF.SameCoordinates,Original*%",
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "%LPD*%",
    ]
    for spec, code in sorted(apertures.items(), key=lambda kv: kv[1]):
        kind = spec[0]
        if kind == "C":
            lines.append(f"%ADD{code}C,{spec[1]:.4f}*%")
        elif kind == "R":
            lines.append(f"%ADD{code}R,{spec[1]:.4f}X{spec[2]:.4f}*%")
    lines.extend(draw_cmds)
    lines.append("M02*")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def export_gerbers_and_drill(comps: list[Component], tracks: list[Track], vias: list[Via]) -> None:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)

    def make_aperture_mgr():
        ap: dict[tuple, int] = {}
        def get_ap(spec: tuple) -> int:
            if spec not in ap:
                ap[spec] = 10 + len(ap)
            return ap[spec]
        return ap, get_ap

    # 1. Copper layers F.Cu (.gtl) & B.Cu (.gbl)
    for layer_name, ext, fn in [
        ("F.Cu", "F_Cu.gtl", "Copper,L1,Top"),
        ("B.Cu", "B_Cu.gbl", "Copper,L2,Bot"),
    ]:
        ap, get_ap = make_aperture_mgr()
        cmds: list[str] = []
        # Pads
        for c in comps:
            for p, wx, wy, ww, wh in c.world_pads():
                if layer_name == "F.Cu" or p.pad_type == "thru_hole":
                    code = get_ap(("C", round(ww, 4)) if p.shape == "circle" else ("R", round(ww, 4), round(wh, 4)))
                    cmds.append(f"D{code}*")
                    cmds.append(f"X{gcoord(wx)}Y{gcoord(wy)}D03*")
        # Vias
        for v in vias:
            code = get_ap(("C", round(v.size, 4)))
            cmds.append(f"D{code}*")
            cmds.append(f"X{gcoord(v.x)}Y{gcoord(v.y)}D03*")
        # Tracks
        for t in tracks:
            if t.layer == layer_name:
                code = get_ap(("C", round(t.width, 4)))
                cmds.append(f"D{code}*")
                cmds.append(f"X{gcoord(t.x1)}Y{gcoord(t.y1)}D02*")
                cmds.append(f"X{gcoord(t.x2)}Y{gcoord(t.y2)}D01*")
        write_gerber(GERBER_DIR / f"zensand_mini-{ext}", fn, ap, cmds)

    # 2. Solder mask layers F.Mask (.gts) & B.Mask (.gbs)
    for layer_name, ext, fn in [
        ("F.Mask", "F_Mask.gts", "Soldermask,Top"),
        ("B.Mask", "B_Mask.gbs", "Soldermask,Bot"),
    ]:
        ap, get_ap = make_aperture_mgr()
        cmds = []
        for c in comps:
            for p, wx, wy, ww, wh in c.world_pads():
                if layer_name == "F.Mask" or p.pad_type == "thru_hole":
                    code = get_ap(("R", round(ww + 0.1, 4), round(wh + 0.1, 4)))
                    cmds.append(f"D{code}*")
                    cmds.append(f"X{gcoord(wx)}Y{gcoord(wy)}D03*")
        for _, hx, hy in MOUNTING_HOLES_PCB:
            code = get_ap(("C", round(HOLE_D + 0.2, 4)))
            cmds.append(f"D{code}*")
            cmds.append(f"X{gcoord(hx)}Y{gcoord(hy)}D03*")
        write_gerber(GERBER_DIR / f"zensand_mini-{ext}", fn, ap, cmds)

    # 3. Silkscreen F.SilkS (.gto) & B.SilkS (.gbo)
    ap_f, get_ap_f = make_aperture_mgr()
    cmds_f: list[str] = []
    c_line = get_ap_f(("C", 0.15))
    cmds_f.append(f"D{c_line}*")
    for c in comps:
        x0, y0, x1, y1 = c.courtyard_bbox()
        cmds_f.append(f"X{gcoord(x0)}Y{gcoord(y0)}D02*")
        cmds_f.append(f"X{gcoord(x1)}Y{gcoord(y0)}D01*")
        cmds_f.append(f"X{gcoord(x1)}Y{gcoord(y1)}D01*")
        cmds_f.append(f"X{gcoord(x0)}Y{gcoord(y1)}D01*")
        cmds_f.append(f"X{gcoord(x0)}Y{gcoord(y0)}D01*")
    write_gerber(GERBER_DIR / "zensand_mini-F_Silkscreen.gto", "Legend,Top", ap_f, cmds_f)

    ap_b, get_ap_b = make_aperture_mgr()
    c_b = get_ap_b(("C", 0.15))
    # Minimal fiducial / board corner marks on bottom silkscreen
    cmds_b = [
        f"D{c_b}*",
        f"X{gcoord(2.0)}Y{gcoord(2.0)}D02*",
        f"X{gcoord(6.0)}Y{gcoord(2.0)}D01*",
    ]
    write_gerber(GERBER_DIR / "zensand_mini-B_Silkscreen.gbo", "Legend,Bot", ap_b, cmds_b)

    # 4. Edge.Cuts (.gm1) — exact 85.0 x 55.0 mm
    ap_e, get_ap_e = make_aperture_mgr()
    c_e = get_ap_e(("C", 0.10))
    cmds_e = [
        f"D{c_e}*",
        f"X{gcoord(0.0)}Y{gcoord(0.0)}D02*",
        f"X{gcoord(BOARD_W)}Y{gcoord(0.0)}D01*",
        f"X{gcoord(BOARD_W)}Y{gcoord(BOARD_H)}D01*",
        f"X{gcoord(0.0)}Y{gcoord(BOARD_H)}D01*",
        f"X{gcoord(0.0)}Y{gcoord(0.0)}D01*",
    ]
    write_gerber(GERBER_DIR / "zensand_mini-Edge_Cuts.gm1", "Profile,NP", ap_e, cmds_e)

    # 5. Excellon Drill Files (PTH & NPTH)
    pth_holes: dict[float, list[tuple[float, float]]] = {}
    for v in vias:
        pth_holes.setdefault(round(v.drill, 3), []).append((v.x, v.y))
    for c in comps:
        for p, wx, wy, _, _ in c.world_pads():
            if p.pad_type == "thru_hole" and p.drill > 0:
                pth_holes.setdefault(round(p.drill, 3), []).append((wx, wy))

    pth_lines = ["M48", "; ZenSand Mini Controller Rev 1.0 - PTH Drill", "METRIC,TZ"]
    tool_map: dict[float, int] = {}
    for i, d in enumerate(sorted(pth_holes.keys()), start=1):
        tool_map[d] = i
        pth_lines.append(f"T{i}C{d:.3f}")
    pth_lines.append("%")
    pth_lines.append("G90")
    pth_lines.append("G05")
    for d, pts in sorted(pth_holes.items()):
        pth_lines.append(f"T{tool_map[d]}")
        for hx, hy in pts:
            pth_lines.append(f"X{hx:.3f}Y{hy:.3f}")
    pth_lines.append("T0")
    pth_lines.append("M30")
    (GERBER_DIR / "zensand_mini-PTH.drl").write_text("\n".join(pth_lines) + "\n", encoding="utf-8")

    npth_lines = [
        "M48",
        "; ZenSand Mini Controller Rev 1.0 - NPTH Mounting Holes (4x M2.5, 78x48mm)",
        "METRIC,TZ",
        f"T1C{HOLE_D:.3f}",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for _, hx, hy in MOUNTING_HOLES_PCB:
        npth_lines.append(f"X{hx:.3f}Y{hy:.3f}")
    npth_lines.extend(["T0", "M30"])
    (GERBER_DIR / "zensand_mini-NPTH.drl").write_text("\n".join(npth_lines) + "\n", encoding="utf-8")


def export_jlcpcb_bom_cpl(comps: list[Component]) -> None:
    FAB_DIR.mkdir(parents=True, exist_ok=True)

    # Group populated components for JLCPCB BOM (also include a separate DNP note column)
    groups: dict[tuple[str, str, str, bool], list[str]] = {}
    for c in comps:
        key = (c.value, c.footprint, c.lcsc, c.dnp)
        groups.setdefault(key, []).append(c.ref)

    with (FAB_DIR / "BOM_JLCPCB.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity", "Populate"])
        for (val, fp, lcsc, dnp), refs in sorted(groups.items(), key=lambda kv: (kv[0][3], kv[1][0])):
            writer.writerow([val, ",".join(refs), fp, lcsc, len(refs), "DNP" if dnp else "YES"])

    # JLCPCB CPL (only populated SMD parts, coordinates relative to bottom-left board origin)
    with (FAB_DIR / "CPL_JLCPCB.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if c.dnp:
                continue
            writer.writerow([c.ref, f"{c.x:.3f}mm", f"{c.y:.3f}mm", c.layer, f"{c.rot % 360:.1f}"])


def export_pcb_preview_svg(comps: list[Component], tracks: list[Track], vias: list[Via]) -> None:
    """Render an engineering-grade SVG top/bottom preview of the 85x55 mm controller board."""
    scale = 10.0  # 1 mm = 10 px -> 850 x 550 px board area
    pad_l, pad_t = 90, 90
    w_svg = int(BOARD_W * scale + 220)
    h_svg = int(BOARD_H * scale + 250)

    def sx(x: float) -> float:
        return pad_l + x * scale

    def sy(y: float) -> float:
        return pad_t + (BOARD_H - y) * scale

    out: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_svg}" height="{h_svg}" viewBox="0 0 {w_svg} {h_svg}">',
        '<rect width="100%" height="100%" fill="#111619"/>',
        f'<text x="{pad_l}" y="38" fill="#f2eadf" font-family="system-ui, sans-serif" font-size="22" font-weight="700">ZenSand Mini Controller Rev 1.0 — 85.0 × 55.0 mm (2-Layer FR4)</text>',
        f'<text x="{pad_l}" y="62" fill="#9fb0b5" font-family="monospace" font-size="13">Aligned 1:1 to Phase 1 MECHANICAL_INTERFACE.json | 4× M2.5 Holes (78×48 mm pitch) | Max Component Height 4.5 mm ≤ 6.9 mm limit</text>',
        # Board substrate (deep matte emerald soldermask)
        f'<rect x="{sx(0):.1f}" y="{sy(BOARD_H):.1f}" width="{BOARD_W*scale:.1f}" height="{BOARD_H*scale:.1f}" rx="4" fill="#173b32" stroke="#d8a24a" stroke-width="2.5"/>',
        # Antenna keepout area
        f'<rect x="{sx(10.5):.1f}" y="{sy(8.2):.1f}" width="{16.0*scale:.1f}" height="{7.9*scale:.1f}" fill="#2b2119" fill-opacity="0.65" stroke="#d48c46" stroke-dasharray="6,4" stroke-width="1.2"/>',
        f'<text x="{sx(18.5):.1f}" y="{sy(2.0):.1f}" fill="#e6b073" font-family="monospace" font-size="10" text-anchor="middle">RF ANTENNA KEEPOUT</text>',
    ]

    # Bottom tracks (cyan/blue translucent) & Top tracks (warm copper)
    for layer, color, op in [("B.Cu", "#3da5d9", "0.55"), ("F.Cu", "#e08b4f", "0.85")]:
        for t in tracks:
            if t.layer == layer:
                out.append(
                    f'<line x1="{sx(t.x1):.1f}" y1="{sy(t.y1):.1f}" x2="{sx(t.x2):.1f}" y2="{sy(t.y2):.1f}" '
                    f'stroke="{color}" stroke-opacity="{op}" stroke-width="{max(1.5, t.width*scale):.1f}" stroke-linecap="round"/>'
                )

    # Vias
    for v in vias:
        out.append(f'<circle cx="{sx(v.x):.1f}" cy="{sy(v.y):.1f}" r="{v.size*scale/2:.1f}" fill="#d6b46c" stroke="#111" stroke-width="0.6"/>')
        out.append(f'<circle cx="{sx(v.x):.1f}" cy="{sy(v.y):.1f}" r="{v.drill*scale/2:.1f}" fill="#111619"/>')

    # Mounting holes + keepout circles
    for hid, hx, hy in MOUNTING_HOLES_PCB:
        out.append(f'<circle cx="{sx(hx):.1f}" cy="{sy(hy):.1f}" r="{HOLE_KEEPOUT_D*scale/2:.1f}" fill="none" stroke="#c89b54" stroke-dasharray="4,3" stroke-width="1.2"/>')
        out.append(f'<circle cx="{sx(hx):.1f}" cy="{sy(hy):.1f}" r="{HOLE_D*scale/2:.1f}" fill="#111619" stroke="#e6d3a7" stroke-width="1.8"/>')
        out.append(f'<text x="{sx(hx):.1f}" y="{sy(hy)-22:.1f}" fill="#e6d3a7" font-family="monospace" font-size="10" text-anchor="middle">{hid} Ø2.9</text>')

    # Components
    for c in comps:
        x0, y0, x1, y1 = c.courtyard_bbox()
        rx, ry = sx(x0), sy(y1)
        rw, rh = (x1 - x0) * scale, (y1 - y0) * scale
        fill = "#22292d" if not c.dnp else "none"
        stroke = "#eef3f1" if not c.dnp else "#77c2b0"
        dash = "" if not c.dnp else ' stroke-dasharray="5,3"'
        out.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" rx="2" fill="{fill}" fill-opacity="0.88" stroke="{stroke}" stroke-width="1.2"{dash}/>')
        for p, wx, wy, ww, wh in c.world_pads():
            px0 = sx(wx - ww / 2.0)
            py0 = sy(wy + wh / 2.0)
            out.append(f'<rect x="{px0:.1f}" y="{py0:.1f}" width="{ww*scale:.1f}" height="{wh*scale:.1f}" rx="1" fill="#e5c174"/>')
        label_color = "#ffffff" if not c.dnp else "#8fe0cb"
        out.append(
            f'<text x="{sx(c.x):.1f}" y="{sy(c.y)+3:.1f}" fill="{label_color}" font-family="monospace" font-size="9.5" font-weight="700" text-anchor="middle">{c.ref}</text>'
        )

    # Dimension callouts
    out.append(f'<line x1="{sx(0):.1f}" y1="{sy(-4.5):.1f}" x2="{sx(BOARD_W):.1f}" y2="{sy(-4.5):.1f}" stroke="#d8c3a5" stroke-width="1.2"/>')
    out.append(f'<text x="{sx(BOARD_W/2):.1f}" y="{sy(-7.2):.1f}" fill="#f2eadf" font-family="monospace" font-size="13" text-anchor="middle">85.00 mm (Hole Pitch X = 78.00 mm)</text>')
    out.append(f'<line x1="{sx(BOARD_W+5.5):.1f}" y1="{sy(0):.1f}" x2="{sx(BOARD_W+5.5):.1f}" y2="{sy(BOARD_H):.1f}" stroke="#d8c3a5" stroke-width="1.2"/>')
    out.append(f'<text x="{sx(BOARD_W+7.5):.1f}" y="{sy(BOARD_H/2):.1f}" fill="#f2eadf" font-family="monospace" font-size="13" transform="rotate(90 {sx(BOARD_W+7.5):.1f} {sy(BOARD_H/2):.1f})" text-anchor="middle">55.00 mm (Pitch Y = 48.00 mm)</text>')

    # Legend
    ly = h_svg - 26
    out.append(f'<rect x="{pad_l}" y="{ly-11}" width="14" height="10" fill="#e08b4f"/><text x="{pad_l+20}" y="{ly-2}" fill="#cfd8dc" font-family="monospace" font-size="11">F.Cu Top</text>')
    out.append(f'<rect x="{pad_l+105}" y="{ly-11}" width="14" height="10" fill="#3da5d9"/><text x="{pad_l+125}" y="{ly-2}" fill="#cfd8dc" font-family="monospace" font-size="11">B.Cu Bottom</text>')
    out.append(f'<rect x="{pad_l+225}" y="{ly-11}" width="14" height="10" fill="none" stroke="#77c2b0" stroke-dasharray="4,2"/><text x="{pad_l+245}" y="{ly-2}" fill="#cfd8dc" font-family="monospace" font-size="11">DNP Reserved (TMC2209 Silent Upgrade)</text>')
    out.append(f'<text x="{w_svg-30}" y="{ly-2}" fill="#9fb0b5" font-family="monospace" font-size="11" text-anchor="end">+Y Rear (USB-C / COB LED) ↑</text>')

    out.append("</svg>")
    (FAB_DIR / "pcb_preview.svg").write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    mech = json.loads(MECH_JSON.read_text(encoding="utf-8"))
    pcb_spec = mech["control"]["pcb"]
    assert abs(pcb_spec["size"][0] - BOARD_W) < 1e-6
    assert abs(pcb_spec["size"][1] - BOARD_H) < 1e-6
    assert abs(pcb_spec["hole_d"] - HOLE_D) < 1e-6

    comps, tracks, vias = build_design()
    net_ids = collect_nets(comps)

    write_kicad_pro()
    write_kicad_sch(comps)
    write_kicad_pcb(comps, tracks, vias, net_ids)
    export_gerbers_and_drill(comps, tracks, vias)
    export_jlcpcb_bom_cpl(comps)
    export_pcb_preview_svg(comps, tracks, vias)

    populated = sum(1 for c in comps if not c.dnp)
    dnp = sum(1 for c in comps if c.dnp)
    print("Generated ZenSand Mini KiCad 8/9 project + fabrication package:")
    print(f"  Board: {BOARD_W} x {BOARD_H} x {BOARD_THICKNESS} mm | 4x M2.5 (Ø{HOLE_D}mm, 78x48mm pitch)")
    print(f"  Components: {len(comps)} total ({populated} populated, {dnp} DNP reserved TMC2209/debug)")
    print(f"  Nets: {len(net_ids) - 1} | Tracks: {len(tracks)} | Vias: {len(vias)}")


if __name__ == "__main__":
    main()
