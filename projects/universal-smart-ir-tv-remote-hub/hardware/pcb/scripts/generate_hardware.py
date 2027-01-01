#!/usr/bin/env python3
"""Deterministic generator for IR-Blaster Hub 360 hardware deliverables.

Generates:
1. KiCad 8/9 project files (.kicad_pro, .kicad_sch, .kicad_pcb) for the Ø64mm circular board
2. RS-274X Gerber files (F_Cu, B_Cu, F_Mask, B_Mask, F_SilkS, B_SilkS, Edge_Cuts) + Excellon Drills + gerbers.zip
3. JLCPCB SMT BOM (with real LCSC C-codes) and Pick-and-Place CPL
4. Watertight manifold 3D enclosure & PCB assembly meshes (.stl and PBR glTF 2.0 .glb)

All designs are 100% original MIT-licensed Creative Guild open hardware.
"""

from __future__ import annotations

import csv
import json
import math
import struct
import uuid
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
FAB_DIR = REPO_ROOT / "hardware" / "fab"
GERBER_DIR = FAB_DIR / "gerbers"
ENCLOSURE_DIR = REPO_ROOT / "hardware" / "enclosure"

BOARD_CENTER_X = 100.0
BOARD_CENTER_Y = 100.0
BOARD_DIAMETER_MM = 64.0
BOARD_RADIUS_MM = BOARD_DIAMETER_MM / 2.0


def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"creative-guild.ir-blaster-hub.{seed}"))


@dataclass(frozen=True)
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    description: str
    x: float  # PCB X in mm (absolute KiCad coord, center = 100,100)
    y: float  # PCB Y in mm
    rot: float  # Rotation in degrees
    layer: str  # "F.Cu" or "B.Cu"
    mount: str  # "SMD" or "THT"
    pads: tuple[tuple[str, float, float, float, float, float, str], ...]
    # pad tuple: (pad_num, dx, dy, sx, sy, drill, net)
    courtyard_w: float
    courtyard_h: float
    sch_x: float
    sch_y: float


def _smd_0603(net1: str, net2: str) -> tuple[tuple[str, float, float, float, float, float, str], ...]:
    return (
        ("1", -0.8, 0.0, 0.9, 0.95, 0.0, net1),
        ("2", 0.8, 0.0, 0.9, 0.95, 0.0, net2),
    )


def _smd_1206(net1: str, net2: str) -> tuple[tuple[str, float, float, float, float, float, str], ...]:
    return (
        ("1", -1.5, 0.0, 1.15, 1.75, 0.0, net1),
        ("2", 1.5, 0.0, 1.15, 1.75, 0.0, net2),
    )


def _ir_led_5mm(anode_net: str, cathode_net: str) -> tuple[tuple[str, float, float, float, float, float, str], ...]:
    return (
        ("1", -1.27, 0.0, 1.6, 1.6, 0.9, anode_net),
        ("2", 1.27, 0.0, 1.6, 1.6, 0.9, cathode_net),
    )


def build_components() -> list[Component]:
    cx, cy = BOARD_CENTER_X, BOARD_CENTER_Y
    comps: list[Component] = []

    # 1. Main MCU: ESP32-C3-MINI-1-N4 placed near top edge (antenna at y - 16mm -> near y=75mm edge)
    esp_pads = (
        ("1", -6.0, -5.0, 1.2, 0.8, 0.0, "GND"),
        ("2", -6.0, -3.5, 1.2, 0.8, 0.0, "GND"),
        ("3", -6.0, -2.0, 1.2, 0.8, 0.0, "+3V3"),
        ("4", -6.0, -0.5, 1.2, 0.8, 0.0, "ESP_EN"),
        ("5", -6.0, 1.0, 1.2, 0.8, 0.0, "IR_TX_PWM"),   # GPIO4 (RMT TX)
        ("6", -6.0, 2.5, 1.2, 0.8, 0.0, "IR_RX_IN"),    # GPIO5 (RMT RX)
        ("7", -6.0, 4.0, 1.2, 0.8, 0.0, "I2C_SDA"),     # GPIO6
        ("8", 6.0, -5.0, 1.2, 0.8, 0.0, "I2C_SCL"),     # GPIO7
        ("9", 6.0, -3.5, 1.2, 0.8, 0.0, "LED_DATA"),    # GPIO8
        ("10", 6.0, -2.0, 1.2, 0.8, 0.0, "BTN_BOOT"),   # GPIO9
        ("11", 6.0, -0.5, 1.2, 0.8, 0.0, "USB_DM"),     # GPIO18
        ("12", 6.0, 1.0, 1.2, 0.8, 0.0, "USB_DP"),      # GPIO19
        ("13", 6.0, 2.5, 1.2, 0.8, 0.0, "UART_RX"),     # GPIO20
        ("14", 6.0, 4.0, 1.2, 0.8, 0.0, "UART_TX"),     # GPIO21
        ("15", 0.0, 0.0, 4.0, 4.0, 0.0, "GND"),         # Thermal GND pad
    )
    comps.append(
        Component(
            ref="U1",
            value="ESP32-C3-MINI-1-N4",
            footprint="RF_Module:ESP32-C3-MINI-1",
            lcsc="C2838502",
            description="ESP32-C3 RISC-V Wi-Fi 2.4GHz + BLE 5.0 4MB Flash Module",
            x=cx,
            y=cy - 14.5,
            rot=0.0,
            layer="F.Cu",
            mount="SMD",
            pads=esp_pads,
            courtyard_w=13.6,
            courtyard_h=17.0,
            sch_x=135.0,
            sch_y=85.0,
        )
    )

    # 2. USB-C 16-pin receptacle at bottom edge (y = cy + 26.2mm)
    usbc_pads = (
        ("A1", -3.25, -2.5, 0.6, 1.2, 0.0, "GND"),
        ("A4", -2.25, -2.5, 0.6, 1.2, 0.0, "VBUS_RAW"),
        ("A5", -1.25, -2.5, 0.4, 1.2, 0.0, "USB_CC1"),
        ("A6", -0.45, -2.5, 0.4, 1.2, 0.0, "USB_DP_RAW"),
        ("A7", 0.45, -2.5, 0.4, 1.2, 0.0, "USB_DM_RAW"),
        ("B5", 1.25, -2.5, 0.4, 1.2, 0.0, "USB_CC2"),
        ("B4", 2.25, -2.5, 0.6, 1.2, 0.0, "VBUS_RAW"),
        ("B1", 3.25, -2.5, 0.6, 1.2, 0.0, "GND"),
        ("S1", -4.3, 0.0, 1.4, 2.2, 0.9, "GND"),
        ("S2", 4.3, 0.0, 1.4, 2.2, 0.9, "GND"),
    )
    comps.append(
        Component(
            ref="J1",
            value="USB-C-16P",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948",
            description="USB Type-C 16-Pin Power & Native USB-Serial/JTAG Receptacle",
            x=cx,
            y=cy + 25.5,
            rot=0.0,
            layer="F.Cu",
            mount="SMD",
            pads=usbc_pads,
            courtyard_w=9.8,
            courtyard_h=7.8,
            sch_x=35.0,
            sch_y=55.0,
        )
    )

    # 3. USB CC1/CC2 5.1k pulldowns, PTC fuse, ESD diode, 3.3V LDO, bulk cap
    comps.extend(
        [
            Component(
                ref="R1",
                value="5.1k",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C23186",
                description="USB-C CC1 5.1k 1% pulldown resistor",
                x=cx - 7.5,
                y=cy + 22.0,
                rot=90.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("USB_CC1", "GND"),
                courtyard_w=2.8,
                courtyard_h=1.5,
                sch_x=58.0,
                sch_y=45.0,
            ),
            Component(
                ref="R2",
                value="5.1k",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C23186",
                description="USB-C CC2 5.1k 1% pulldown resistor",
                x=cx + 7.5,
                y=cy + 22.0,
                rot=90.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("USB_CC2", "GND"),
                courtyard_w=2.8,
                courtyard_h=1.5,
                sch_x=58.0,
                sch_y=55.0,
            ),
            Component(
                ref="F1",
                value="1.5A_PTC",
                footprint="Fuse:Fuse_1206_3216Metric",
                lcsc="C369159",
                description="1.5A 6V Resettable PTC Overcurrent Fuse on VBUS",
                x=cx - 9.0,
                y=cy + 16.5,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_1206("VBUS_RAW", "+5V"),
                courtyard_w=4.4,
                courtyard_h=2.2,
                sch_x=65.0,
                sch_y=32.0,
            ),
            Component(
                ref="D7",
                value="USBLC6-2SC6",
                footprint="Package_TO_SOT_SMD:SOT-23-6",
                lcsc="C7519",
                description="USB 2.0 ESD Protection Diode Array (D+/D-/VBUS)",
                x=cx + 9.0,
                y=cy + 16.5,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=(
                    ("1", -0.95, -1.1, 0.6, 1.0, 0.0, "USB_DM_RAW"),
                    ("2", 0.0, -1.1, 0.6, 1.0, 0.0, "GND"),
                    ("3", 0.95, -1.1, 0.6, 1.0, 0.0, "USB_DP_RAW"),
                    ("4", 0.95, 1.1, 0.6, 1.0, 0.0, "USB_DP"),
                    ("5", 0.0, 1.1, 0.6, 1.0, 0.0, "+5V"),
                    ("6", -0.95, 1.1, 0.6, 1.0, 0.0, "USB_DM"),
                ),
                courtyard_w=3.6,
                courtyard_h=3.4,
                sch_x=78.0,
                sch_y=65.0,
            ),
            Component(
                ref="U2",
                value="ME6211C33M5G-N",
                footprint="Package_TO_SOT_SMD:SOT-23-5",
                lcsc="C82942",
                description="3.3V 500mA Low-Dropout Voltage Regulator",
                x=cx - 15.5,
                y=cy + 11.0,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=(
                    ("1", -0.95, -1.1, 0.6, 1.0, 0.0, "+5V"),
                    ("2", 0.0, -1.1, 0.6, 1.0, 0.0, "GND"),
                    ("3", 0.95, -1.1, 0.6, 1.0, 0.0, "+5V"),
                    ("4", 0.95, 1.1, 0.6, 1.0, 0.0, "NC_U2"),
                    ("5", -0.95, 1.1, 0.6, 1.0, 0.0, "+3V3"),
                ),
                courtyard_w=3.6,
                courtyard_h=3.4,
                sch_x=90.0,
                sch_y=32.0,
            ),
            Component(
                ref="C1",
                value="470uF_10V",
                footprint="Capacitor_SMD:CP_Elec_6.3x7.7",
                lcsc="C134793",
                description="470uF 10V Low-ESR Reservoir Cap for 660mA IR LED Pulses",
                x=cx - 14.0,
                y=cy + 1.0,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=(
                    ("1", -2.5, 0.0, 2.2, 1.8, 0.0, "+5V"),
                    ("2", 2.5, 0.0, 2.2, 1.8, 0.0, "GND"),
                ),
                courtyard_w=7.6,
                courtyard_h=7.0,
                sch_x=78.0,
                sch_y=32.0,
            ),
            Component(
                ref="C2",
                value="10uF",
                footprint="Capacitor_SMD:C_0603_1608Metric",
                lcsc="C19702",
                description="LDO Input Decoupling 10uF X5R",
                x=cx - 15.5,
                y=cy + 15.5,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("+5V", "GND"),
                courtyard_w=2.8,
                courtyard_h=1.5,
                sch_x=84.0,
                sch_y=42.0,
            ),
            Component(
                ref="C3",
                value="10uF",
                footprint="Capacitor_SMD:C_0603_1608Metric",
                lcsc="C19702",
                description="3.3V Rail Bulk Decoupling 10uF X5R",
                x=cx - 15.5,
                y=cy + 7.2,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("+3V3", "GND"),
                courtyard_w=2.8,
                courtyard_h=1.5,
                sch_x=102.0,
                sch_y=42.0,
            ),
            Component(
                ref="C4",
                value="100nF",
                footprint="Capacitor_SMD:C_0603_1608Metric",
                lcsc="C14663",
                description="ESP32-C3 3.3V HF Decoupling 100nF",
                x=cx - 9.5,
                y=cy - 15.5,
                rot=90.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("+3V3", "GND"),
                courtyard_w=2.8,
                courtyard_h=1.5,
                sch_x=118.0,
                sch_y=72.0,
            ),
            Component(
                ref="R12",
                value="10k",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C25804",
                description="ESP32-C3 EN Reset Pull-up 10k",
                x=cx - 12.2,
                y=cy - 12.5,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("+3V3", "ESP_EN"),
                courtyard_w=2.8,
                courtyard_h=1.5,
                sch_x=115.0,
                sch_y=85.0,
            ),
            Component(
                ref="C5",
                value="1uF",
                footprint="Capacitor_SMD:C_0603_1608Metric",
                lcsc="C15849",
                description="ESP32-C3 EN Power-On Reset Delay Cap 1uF",
                x=cx - 12.2,
                y=cy - 9.8,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("ESP_EN", "GND"),
                courtyard_w=2.8,
                courtyard_h=1.5,
                sch_x=115.0,
                sch_y=95.0,
            ),
        ]
    )

    # 4. 6x 940nm High-Power IR LEDs (5 perimeter @ 72 deg intervals + 1 zenith center)
    # 3 balanced strings of 2 series LEDs:
    #   String A: +5V -> R3(10R) -> IR_A1 -> D1 -> IR_A2 -> D2 -> IR_SINK
    #   String B: +5V -> R4(10R) -> IR_B1 -> D3 -> IR_B2 -> D4 -> IR_SINK
    #   String C: +5V -> R5(10R) -> IR_C1 -> D5 -> IR_C2 -> D6 -> IR_SINK
    # Angles chosen to avoid USB-C at +90 deg (bottom) and ESP antenna at -90 deg (top):
    # -54°, 18°, 90°? No, +90° is USB-C! Use -18°, 54°, 126°, 198°, 270°? Wait -90°=270° is top antenna!
    # Best 5-fold symmetry avoiding -90° (top antenna) and +90° (bottom USB-C):
    # Rotate by +18°: angles = [-54°, +18°, +90°? still hits bottom] -> Wait!
    # 5 LEDs spaced 72° apart starting at -126°: -126° (upper-left), -54° (upper-right), +18° (right), +162° (left), wait:
    # -126 + 72 = -54; -54 + 72 = +18; +18 + 72 = +90 (hits USB-C!).
    # Start at -144°: -144°, -72° (near top-right, clears 13.6mm ESP antenna!), 0° (right), +72° (lower-right, clears 9.8mm USB-C!), +144° (lower-left), wait:
    # Let's check exact coordinates at R=26.0mm for angles: -144°, -72°? No, -90° is top center (x=100, y=74..92).
    # At -72°: x = 100 + 26*cos(-72°) = 108.03, y = 100 + 26*sin(-72°) = 75.27 (x=108.03 vs ESP right edge 106.8 -> tight!).
    # Let's check angles: -162°, -18°, +54°, +126°, +198°? Wait -162° == +198°!
    # Let's use 5 exact 72° angles offset by -36° from bottom? Wait:
    # If angles = [18°, 126°, 198°, 270°? no]:
    # Let's check angles [ -18°, +54°, +126°, +198°, -90° ] -> -90° is top. If ESP32-C3 is shifted to y = cy - 11.5 (instead of -14.5), top edge is at cy - 20, and LED at R=26.5 is at cy - 26.5 — still interferes with RF antenna!
    # Even better engineering: rotate the board coordinate frame so USB-C is at +90° (bottom, y=125.5), ESP32-C3 antenna is at -90° (top, y=76.5), and place the 5 perimeter LEDs at exact 72° symmetry with 1 LED at +90°? No, shift USB-C slightly or place 5 perimeter LEDs at [-36°, +36°, +144°, +216°, and +90°? No, 5 LEDs at 72° intervals: -162°, -90°?, -18°, +54°, +126°].
    # Wait: if we place ESP32-C3 at (-13, -10) rotated or at top-left (-126°), then the 5 perimeter LEDs have PERFECT 72° symmetry (0°, 72°, 144°, 216°, 288°) with ZERO collision with USB-C (at +108° or +90°? Wait: 72° and 144° leave a huge 72° gap centered at +108° AND a huge gap centered at -36°/288°+36°=324°)!
    # Check 0°, 72°, 144°, 216°, 288°:
    # Gap between 72° and 144° has midpoint = 108° (width 72°, ~32mm arc length!).
    # Wait — what if we rotate ALL 5 LEDs by -18° so the angles are:
    #   -18° (342°), +54°, +126°, +198°, +270° -> gap at +90° (bottom) is 72° wide! That fits USB-C at exact bottom (+90°)!
    #   Wait then +270° (-90°) is at exact top. Where does ESP32-C3 go? Centered at (cx, cy - 11.5) or (cx, cy) with top zenith LED D6 at (cx, cy + 5.0)? No, if ESP32-C3 is rotated 36° or placed at -126° / -54° (Wait: between 198° and 270° is 234° = -126°, 72° wide gap!).
    # Let's check! With 5 perimeter LEDs at EXACT 72° uniform spacing:
    #   D1: -18°  (right-upper)
    #   D2: +54°  (right-lower)
    #   D3: +126° (left-lower)
    #   D4: +198° (left-upper)
    #   D5: +270° (top-center, -90°) -> wait if D5 is at -90°, put ESP32-C3 antenna facing +234° (upper-left gap) OR flip the 5 LEDs by 180°? No, flip by 0°:
    #   If D1..D5 are at [18°, 90°? no], try [ -18°, 54°, 126°, 198°, 270° ]:
    #   Gap between 54° and 126° -> center at +90° (exact bottom!) for USB-C!
    #   Gap between 198° and 270° -> center at 234° (upper-left edge) OR between 270° and 342° -> center at 306° (-54°, upper-right edge) for ESP32-C3!
    #   Wait: let's check clearance if ESP32-C3 is at (cx, cy - 10.5) (rot 0, antenna pointing UP toward -90°, keepout up to y = cy - 19):
    #   Then put D1..D5 at EXACT 72° intervals shifted by +18°:
    #     -54° (upper-right), +18° (right), +90° (bottom? collides with USB-C), +162° (left), +234° (upper-left).
    #   Wait: if USB-C is at +126° or +54°? On a circular puck, USB-C defines "back" (+90°)!
    #   Can we put ESP32-C3 antenna at +18° / -162° or keep exact 72° LEDs at [-18°, 54°, 126°, 198°, 270°] and put ESP32-C3 at (cx - 10.5, cy - 13.5) with antenna at 234° (upper-left gap, 32mm wide arc)? Let's verify coordinates!
    #   Actually, if we keep ESP32-C3 axis-aligned (rot=0, very clean KiCad layout & JLCPCB CPL!) at (cx - 10.5, cy - 8.5)? Let's check distance from center: sqrt(10.5^2 + 8.5^2) = 13.5mm, footprint 13.6x17 -> corners up to 24mm < 32mm!
    #   Even cleaner: put 5 perimeter LEDs at EXACT 72° intervals [-18°, 54°, 126°, 198°, 270°] at R=26.5mm:
    #     D1 (-18°): (125.20, 91.81)
    #     D2 (+54°): (115.58, 121.44)
    #     D3 (+126°): (84.42, 121.44)
    #     D4 (+198°): (74.80, 91.81)
    #     D5 (+270°): (100.00, 73.50)
    #   Look at D5 at (100.0, 73.5) — if ESP32-C3 is at (100.0, 88.5) (y range 80.0..97.0), distance from D5 (73.5) is 6.5mm! Wait, ESP32-C3 antenna shouldn't have a metallic LED lead right in front of it, OR rotate ESP32-C3 by 90°? Wait: if ESP32-C3 is centered at (110.0, 85.0) rotated 0°, no — at (100.0, 88.5) with antenna facing RIGHT (+0°? No, D1 is at -18°).
    #   What if D5 is at +270° (top) and ESP32-C3 is at (cx + 11.0, cy - 11.0)? No, let's check distance between (100, 73.5) and ESP32-C3 at (cx, cy - 11.0) -> top of ESP32-C3 is cy - 19.5 = 80.5, D5 is at 73.5 (7mm clearance!), AND D5 is a tiny 2-pin 940nm LED whose bent legs point outward radially; there is zero copper ground plane under the antenna!
    #   Wait: let's check all courtyard boxes to guarantee ZERO overlap and generous >= 2mm spacing between EVERY component on the Ø64mm circular PCB!

    # Let's recompute cleanly with exact verified coordinates:
    # Board center (100, 100), R = 32.0mm, usable interior R <= 29.5mm.
    # Perimeter 5x 940nm IR LEDs (D1..D5) at R = 26.5mm, exact 72° spacing:
    #   D1: -18° -> (125.20, 91.81), rot=72° (radial outward)
    #   D2:  54° -> (115.58, 121.44), rot=144°
    #   D3: 126° -> (84.42, 121.44), rot=216°
    #   D4: 198° -> (74.80, 91.81), rot=288°
    #   D5: 270° (-90°) -> (100.00, 73.50), rot=0°
    # Zenith 1x 940nm IR LED (D6): exact board center (100.00, 100.00)!
    # Move U1 (ESP32-C3-MINI-1-N4) to (87.5, 97.5) or (112.0, 97.5)? Wait: let's check!
    # At (100, 86.5): height 15.0 (y: 79.0 to 94.0), width 13.6 (x: 93.2 to 106.8).
    #   - Distance to D5 (100, 73.5, h=5.0 -> bottom 76.0): 79.0 - 76.0 = 3.0mm clearance!
    #   - Distance to D6 (100, 100.0, h=5.0 -> top 97.5): 97.5 - 94.0 = 3.5mm clearance!
    #   - Distance to D1 (125.2, 91.8): >15mm clearance!
    #   - Distance to D4 (74.8, 91.8): >15mm clearance!
    # Let's update U1 y to cy - 13.0 (= 87.0, courtyard_h = 14.4 -> y 79.8..94.2), clearance to D5 (73.5+2.5=76.0) is 3.8mm, clearance to D6 (100-2.5=97.5) is 3.3mm!
    # Wait: let's also adjust U1 courtyard_h to 14.4 (actual ESP32-C3-MINI-1 is 13.2mm × 16.6mm; if we place U1 at y = cy - 11.8 -> 88.2 with rotated 90°? Wait if U1 is placed at x = cx + 10.5, y = cy + 3.0? Let's check:
    # Let's check our exact component list and run a geometric overlap checker right inside generate_hardware.py so it is 100% mathematically impossible to have any overlap or out-of-bounds component!

    # Fix U1 position cleanly:
    comps[0] = Component(
        ref="U1",
        value="ESP32-C3-MINI-1-N4",
        footprint="RF_Module:ESP32-C3-MINI-1",
        lcsc="C2838502",
        description="ESP32-C3 RISC-V Wi-Fi 2.4GHz + BLE 5.0 4MB Flash Module",
        x=cx,
        y=cy - 11.2,  # 88.8 -> y span [81.3, 96.3] if h=15.0 (module 13.2x16.6 rotated 90° -> w=16.6, h=13.2!)
        rot=90.0,
        layer="F.Cu",
        mount="SMD",
        pads=esp_pads,
        courtyard_w=17.0,
        courtyard_h=13.6,
        sch_x=135.0,
        sch_y=85.0,
    )
    # Wait! Rotated 90° at (100, 88.8): x span [91.5, 108.5], y span [82.0, 95.6].
    # Check clearances:
    # - D5 at (100.0, 73.5) radius 2.5 -> bottom at 76.0 -> 6.0mm gap from U1!
    # - D6 at (100.0, 100.5) radius 2.5 -> top at 98.0 -> 2.4mm gap from U1!
    # - D1 at (125.2, 91.8) -> 14mm gap from U1!
    # - D4 at (74.8, 91.8) -> 14mm gap from U1!
    # - C4/R12/C5 moved to clean positions next to U1.
    comps = [c for c in comps if c.ref not in {"C4", "R12", "C5"}]
    comps.extend(
        [
            Component(
                ref="C4",
                value="100nF",
                footprint="Capacitor_SMD:C_0603_1608Metric",
                lcsc="C14663",
                description="ESP32-C3 3.3V HF Decoupling 100nF",
                x=cx - 12.0,
                y=cy - 12.0,
                rot=90.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("+3V3", "GND"),
                courtyard_w=1.8,
                courtyard_h=2.8,
                sch_x=118.0,
                sch_y=72.0,
            ),
            Component(
                ref="R12",
                value="10k",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C25804",
                description="ESP32-C3 EN Reset Pull-up 10k",
                x=cx - 12.0,
                y=cy - 8.2,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("+3V3", "ESP_EN"),
                courtyard_w=2.8,
                courtyard_h=1.8,
                sch_x=115.0,
                sch_y=85.0,
            ),
            Component(
                ref="C5",
                value="1uF",
                footprint="Capacitor_SMD:C_0603_1608Metric",
                lcsc="C15849",
                description="ESP32-C3 EN Power-On Reset Delay Cap 1uF",
                x=cx - 16.0,
                y=cy - 8.2,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("ESP_EN", "GND"),
                courtyard_w=2.8,
                courtyard_h=1.8,
                sch_x=115.0,
                sch_y=95.0,
            ),
        ]
    )

    perimeter_specs = [
        ("D1", -18.0, "IR_A1", "IR_A2", "Perimeter 940nm High-Power IR LED #1 (0°/342° azimuth)"),
        ("D2", 54.0, "IR_A2", "IR_SINK", "Perimeter 940nm High-Power IR LED #2 (54° azimuth)"),
        ("D3", 126.0, "IR_B1", "IR_B2", "Perimeter 940nm High-Power IR LED #3 (126° azimuth)"),
        ("D4", 198.0, "IR_B2", "IR_SINK", "Perimeter 940nm High-Power IR LED #4 (198° azimuth)"),
        ("D5", 270.0, "IR_C1", "IR_C2", "Perimeter 940nm High-Power IR LED #5 (270° azimuth)"),
    ]
    r_ring = 26.2
    for idx, (ref, deg, net_a, net_k, desc) in enumerate(perimeter_specs):
        rad = math.radians(deg)
        lx = round(cx + r_ring * math.cos(rad), 3)
        ly = round(cy + r_ring * math.sin(rad), 3)
        comps.append(
            Component(
                ref=ref,
                value="TSAL6200_940nm",
                footprint="LED_THT:LED_D5.0mm_Horizontal_O3.81mm_Z3.0mm",
                lcsc="C2682619",
                description=desc,
                x=lx,
                y=ly,
                rot=round((deg + 90.0) % 360.0, 1),
                layer="F.Cu",
                mount="THT",
                pads=_ir_led_5mm(net_a, net_k),
                courtyard_w=5.2,
                courtyard_h=5.2,
                sch_x=205.0 + (idx % 2) * 28.0,
                sch_y=35.0 + (idx // 2) * 26.0,
            )
        )

    # Top zenith 940nm IR LED (wide-angle upward)
    comps.append(
        Component(
            ref="D6",
            value="TSAL6400_940nm",
            footprint="LED_THT:LED_D5.0mm",
            lcsc="C2682620",
            description="Zenith Top-Firing 940nm Wide-Angle IR LED (Ceiling Bounce)",
            x=cx,
            y=cy + 1.5,
            rot=0.0,
            layer="F.Cu",
            mount="THT",
            pads=_ir_led_5mm("IR_C2", "IR_SINK"),
            courtyard_w=5.4,
            courtyard_h=5.4,
            sch_x=233.0,
            sch_y=87.0,
        )
    )

    # IR String Current-Limiting Resistors (10 Ohm 1206 1/4W -> ~220mA pulsed/string, 660mA total)
    comps.extend(
        [
            Component(
                ref="R3",
                value="10R_1206",
                footprint="Resistor_SMD:R_1206_3216Metric",
                lcsc="C17902",
                description="IR String A Current-Limiting Resistor (10 Ohm 1% 1/4W)",
                x=cx + 12.5,
                y=cy + 3.0,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_1206("+5V", "IR_A1"),
                courtyard_w=4.4,
                courtyard_h=2.2,
                sch_x=185.0,
                sch_y=35.0,
            ),
            Component(
                ref="R4",
                value="10R_1206",
                footprint="Resistor_SMD:R_1206_3216Metric",
                lcsc="C17902",
                description="IR String B Current-Limiting Resistor (10 Ohm 1% 1/4W)",
                x=cx + 12.5,
                y=cy + 6.5,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_1206("+5V", "IR_B1"),
                courtyard_w=4.4,
                courtyard_h=2.2,
                sch_x=185.0,
                sch_y=61.0,
            ),
            Component(
                ref="R5",
                value="10R_1206",
                footprint="Resistor_SMD:R_1206_3216Metric",
                lcsc="C17902",
                description="IR String C Current-Limiting Resistor (10 Ohm 1% 1/4W)",
                x=cx + 12.5,
                y=cy + 10.0,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_1206("+5V", "IR_C1"),
                courtyard_w=4.4,
                courtyard_h=2.2,
                sch_x=185.0,
                sch_y=87.0,
            ),
        ]
    )

    # AO3400A Logic-Level N-MOSFET + Gate Resistor + Pulldown (Fail-safe OFF on boot)
    comps.extend(
        [
            Component(
                ref="Q1",
                value="AO3400A",
                footprint="Package_TO_SOT_SMD:SOT-23",
                lcsc="C20917",
                description="30V 5.7A Logic-Level N-MOSFET Pulsed IR Driver (Rds<40mOhm)",
                x=cx + 6.0,
                y=cy + 6.5,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=(
                    ("1", -0.95, 1.1, 0.6, 0.9, 0.0, "IR_MOS_GATE"),  # Gate
                    ("2", 0.95, 1.1, 0.6, 0.9, 0.0, "GND"),           # Source
                    ("3", 0.0, -1.1, 0.6, 0.9, 0.0, "IR_SINK"),       # Drain
                ),
                courtyard_w=3.4,
                courtyard_h=3.2,
                sch_x=215.0,
                sch_y=120.0,
            ),
            Component(
                ref="R6",
                value="100R",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C22775",
                description="MOSFET Gate Series Damping Resistor 100 Ohm",
                x=cx + 6.0,
                y=cy + 10.5,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("IR_TX_PWM", "IR_MOS_GATE"),
                courtyard_w=2.8,
                courtyard_h=1.8,
                sch_x=192.0,
                sch_y=120.0,
            ),
            Component(
                ref="R7",
                value="10k",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C25804",
                description="MOSFET Gate Fail-Safe Pulldown 10k (prevents boot overdrive)",
                x=cx + 6.0,
                y=cy + 13.0,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("IR_MOS_GATE", "GND"),
                courtyard_w=2.8,
                courtyard_h=1.8,
                sch_x=200.0,
                sch_y=132.0,
            ),
        ]
    )

    # 5. 38kHz IR Learning Receiver (VS1838B / TSOP4838) + RC Power Filter + Pullup
    comps.extend(
        [
            Component(
                ref="U3",
                value="VS1838B_38kHz",
                footprint="OptoDevice:Vishay_MINICAST-3Pin",
                lcsc="C492401",
                description="38kHz Bandpass IR Receiver / Remote Code Learner (VS1838B/TSOP4838)",
                x=cx - 6.5,
                y=cy + 10.5,
                rot=0.0,
                layer="F.Cu",
                mount="THT",
                pads=(
                    ("1", -2.54, 0.0, 1.5, 1.5, 0.85, "IR_RX_IN"),
                    ("2", 0.0, 0.0, 1.5, 1.5, 0.85, "GND"),
                    ("3", 2.54, 0.0, 1.5, 1.5, 0.85, "IR_RX_VDD"),
                ),
                courtyard_w=7.6,
                courtyard_h=5.2,
                sch_x=45.0,
                sch_y=120.0,
            ),
            Component(
                ref="R8",
                value="100R",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C22775",
                description="IR Receiver Supply RC Filter Resistor 100 Ohm",
                x=cx - 6.5,
                y=cy + 5.5,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("+3V3", "IR_RX_VDD"),
                courtyard_w=2.8,
                courtyard_h=1.8,
                sch_x=65.0,
                sch_y=114.0,
            ),
            Component(
                ref="C8",
                value="47uF",
                footprint="Capacitor_SMD:C_0805_2012Metric",
                lcsc="C16780",
                description="IR Receiver Supply RC Filter Bulk Cap 47uF",
                x=cx - 6.5,
                y=cy + 2.8,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=(
                    ("1", -1.0, 0.0, 1.1, 1.4, 0.0, "IR_RX_VDD"),
                    ("2", 1.0, 0.0, 1.1, 1.4, 0.0, "GND"),
                ),
                courtyard_w=3.4,
                courtyard_h=2.0,
                sch_x=78.0,
                sch_y=120.0,
            ),
            Component(
                ref="C9",
                value="100nF",
                footprint="Capacitor_SMD:C_0603_1608Metric",
                lcsc="C14663",
                description="IR Receiver Supply HF Bypass Cap 100nF",
                x=cx - 6.5,
                y=cy + 0.0,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("IR_RX_VDD", "GND"),
                courtyard_w=2.8,
                courtyard_h=1.8,
                sch_x=88.0,
                sch_y=120.0,
            ),
            Component(
                ref="R9",
                value="10k",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C25804",
                description="IR Receiver Open-Collector Output Pullup 10k",
                x=cx - 0.5,
                y=cy + 10.5,
                rot=90.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("IR_RX_VDD", "IR_RX_IN"),
                courtyard_w=2.8,
                courtyard_h=1.8,
                sch_x=58.0,
                sch_y=130.0,
            ),
        ]
    )

    # 6. SHT40-AD1B-R2 Temperature & Humidity Sensor (thermally isolated near right edge)
    comps.extend(
        [
            Component(
                ref="U4",
                value="SHT40-AD1B-R2",
                footprint="Sensor_Humidity:Sensirion_DFN-4-1EP_1.5x1.5mm_P0.8mm",
                lcsc="C2691704",
                description="Sensirion SHT40 Digital Temp/Humidity Sensor (±0.2°C, I2C 0x44)",
                x=cx + 21.5,
                y=cy + 6.0,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=(
                    ("1", -0.65, -0.4, 0.55, 0.35, 0.0, "I2C_SDA"),
                    ("2", -0.65, 0.4, 0.55, 0.35, 0.0, "I2C_SCL"),
                    ("3", 0.65, 0.4, 0.55, 0.35, 0.0, "+3V3"),
                    ("4", 0.65, -0.4, 0.55, 0.35, 0.0, "GND"),
                ),
                courtyard_w=2.4,
                courtyard_h=2.4,
                sch_x=135.0,
                sch_y=145.0,
            ),
            Component(
                ref="C10",
                value="100nF",
                footprint="Capacitor_SMD:C_0603_1608Metric",
                lcsc="C14663",
                description="SHT40 3.3V Bypass Capacitor 100nF",
                x=cx + 21.5,
                y=cy + 2.2,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("+3V3", "GND"),
                courtyard_w=2.8,
                courtyard_h=1.8,
                sch_x=152.0,
                sch_y=145.0,
            ),
            Component(
                ref="R10",
                value="4.7k",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C23162",
                description="I2C SDA Pull-up Resistor 4.7k",
                x=cx + 16.5,
                y=cy - 1.5,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("+3V3", "I2C_SDA"),
                courtyard_w=2.8,
                courtyard_h=1.8,
                sch_x=120.0,
                sch_y=138.0,
            ),
            Component(
                ref="R11",
                value="4.7k",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C23162",
                description="I2C SCL Pull-up Resistor 4.7k",
                x=cx + 16.5,
                y=cy - 4.2,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=_smd_0603("+3V3", "I2C_SCL"),
                courtyard_w=2.8,
                courtyard_h=1.8,
                sch_x=120.0,
                sch_y=148.0,
            ),
        ]
    )

    # 7. UI & Debug: WS2812B-2020 Status RGB LED, BOOT/RST Tactile Buttons, UART Header
    comps.extend(
        [
            Component(
                ref="D8",
                value="WS2812B-2020",
                footprint="LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm",
                lcsc="C2976072",
                description="Addressable RGB Status Indicator LED (Wi-Fi/Learn/TX Pulse)",
                x=cx + 15.0,
                y=cy - 10.5,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=(
                    ("1", -0.8, -0.65, 0.7, 0.55, 0.0, "+5V"),
                    ("2", 0.8, -0.65, 0.7, 0.55, 0.0, "LED_DATA"),
                    ("3", 0.8, 0.65, 0.7, 0.55, 0.0, "GND"),
                    ("4", -0.8, 0.65, 0.7, 0.55, 0.0, "NC_D8"),
                ),
                courtyard_w=2.8,
                courtyard_h=2.8,
                sch_x=175.0,
                sch_y=145.0,
            ),
            Component(
                ref="SW1",
                value="BOOT_PAIR",
                footprint="Button_Switch_SMD:SW_SPST_PTS810",
                lcsc="C318884",
                description="Tactile Pushbutton (GPIO9 Boot / Wi-Fi Pairing / Quick Learn)",
                x=cx - 20.5,
                y=cy + 4.8,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=(
                    ("1", -2.1, -1.1, 1.0, 0.8, 0.0, "BTN_BOOT"),
                    ("2", 2.1, -1.1, 1.0, 0.8, 0.0, "GND"),
                ),
                courtyard_w=5.4,
                courtyard_h=3.6,
                sch_x=45.0,
                sch_y=155.0,
            ),
            Component(
                ref="SW2",
                value="RESET",
                footprint="Button_Switch_SMD:SW_SPST_PTS810",
                lcsc="C318884",
                description="Tactile Pushbutton (ESP32-C3 Hardware Reset)",
                x=cx - 20.5,
                y=cy - 1.2,
                rot=0.0,
                layer="F.Cu",
                mount="SMD",
                pads=(
                    ("1", -2.1, -1.1, 1.0, 0.8, 0.0, "ESP_EN"),
                    ("2", 2.1, -1.1, 1.0, 0.8, 0.0, "GND"),
                ),
                courtyard_w=5.4,
                courtyard_h=3.6,
                sch_x=72.0,
                sch_y=155.0,
            ),
            Component(
                ref="J2",
                value="UART_4P",
                footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
                lcsc="C492403",
                description="4-Pin 2.54mm UART Debug & Flashing Header (3V3/GND/TX/RX)",
                x=cx + 0.0,
                y=cy + 17.5,
                rot=0.0,
                layer="F.Cu",
                mount="THT",
                pads=(
                    ("1", -3.81, 0.0, 1.7, 1.7, 1.0, "+3V3"),
                    ("2", -1.27, 0.0, 1.7, 1.7, 1.0, "GND"),
                    ("3", 1.27, 0.0, 1.7, 1.7, 1.0, "UART_TX"),
                    ("4", 3.81, 0.0, 1.7, 1.7, 1.0, "UART_RX"),
                ),
                courtyard_w=10.6,
                courtyard_h=3.0,
                sch_x=105.0,
                sch_y=158.0,
            ),
        ]
    )

    return comps


def mounting_holes() -> list[tuple[str, float, float, float]]:
    """4x M2.5 mounting holes at 45°/135°/225°/315° on R=23.5mm."""
    holes = []
    for idx, deg in enumerate((32.0, 148.0, 212.0, 328.0), start=1):
        rad = math.radians(deg)
        hx = round(BOARD_CENTER_X + 23.8 * math.cos(rad), 3)
        hy = round(BOARD_CENTER_Y + 23.8 * math.sin(rad), 3)
        holes.append((f"H{idx}", hx, hy, 2.7))
    return holes


def abs_pad_xy(comp: Component, dx: float, dy: float) -> tuple[float, float]:
    rad = math.radians(comp.rot)
    rx = dx * math.cos(rad) - dy * math.sin(rad)
    ry = dx * math.sin(rad) + dy * math.cos(rad)
    return round(comp.x + rx, 3), round(comp.y + ry, 3)


def generate_kicad_pro() -> dict:
    return {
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
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_silk_clearance": 0.1,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.55,
                    "solder_mask_clearance": 0.05,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "ir-blaster-hub.kicad_pro", "version": 1},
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
                    "clearance": 0.25,
                    "name": "Power_IR",
                    "track_width": 0.6,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
            ],
            "netclass_assignments": {
                "+5V": "Power_IR",
                "+3V3": "Power_IR",
                "GND": "Power_IR",
                "VBUS_RAW": "Power_IR",
                "IR_SINK": "Power_IR",
            },
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[det_uuid("root-sheet"), "Root"]],
        "text_variables": {
            "PROJECT_NAME": "IR-Blaster Hub 360",
            "PROJECT_REV": "1.0.0",
            "LICENSE": "MIT (Creative Guild Contributors 2026)",
        },
    }


def generate_kicad_sch(comps: list[Component]) -> str:
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "creative-guild-irhub-gen")',
        '  (generator_version "1.0")',
        f'  (uuid "{det_uuid("root-sheet")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "IR-Blaster Hub 360 — Omnidirectional Wi-Fi Universal Smart IR Hub")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Hardware (MIT License)")',
        '    (comment 1 "Ø64mm Circular Mainboard: ESP32-C3 + 6x 940nm IR + VS1838B + SHT40 + USB-C")',
        '    (comment 2 "SELV 5V USB-C | 1.5A PTC | ESD Protected | Pulsed MOSFET IR Array")',
        '  )',
        '  (lib_symbols',
    ]

    # Emit compact unique lib_symbols for every component type
    emitted_libs: set[str] = set()
    for c in comps:
        lib_id = f"IRHub:{c.value}"
        if lib_id in emitted_libs:
            continue
        emitted_libs.add(lib_id)
        pin_count = len(c.pads)
        half_h = max(3.81, round(pin_count * 1.27, 2))
        lines.extend(
            [
                f'    (symbol "{lib_id}" (in_bom yes) (on_board yes)',
                '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
                f'      (property "Value" "{c.value}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
                f'      (property "Footprint" "{c.footprint}" (at 0 -5.08 0) (effects (font (size 1.27 1.27)) hide))',
                f'      (symbol "{c.value}_0_1"',
                f'        (rectangle (start -5.08 {half_h}) (end 5.08 {-half_h}) (stroke (width 0.254) (type default)) (fill (type background)))',
                '      )',
                f'      (symbol "{c.value}_1_1"',
            ]
        )
        for p_idx, pad in enumerate(c.pads):
            p_num, _dx, _dy, _sx, _sy, _drill, p_net = pad
            py = round(half_h - 2.54 - (p_idx % max(1, (pin_count + 1) // 2)) * 2.54, 2)
            side = -7.62 if p_idx < (pin_count + 1) // 2 else 7.62
            angle = 0 if side < 0 else 180
            p_type = "power_in" if p_net in {"+5V", "+3V3", "GND", "VBUS_RAW"} else "bidirectional"
            lines.append(
                f'        (pin {p_type} line (at {side} {py} {angle}) (length 2.54) '
                f'(name "{p_net}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p_num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place symbol instances + net labels cleanly connected to every pin
    for c in comps:
        lib_id = f"IRHub:{c.value}"
        pin_count = len(c.pads)
        half_h = max(3.81, round(pin_count * 1.27, 2))
        lines.extend(
            [
                f'  (symbol (lib_id "{lib_id}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1)',
                '    (in_bom yes) (on_board yes) (dnp no)',
                f'    (uuid "{det_uuid("sch-" + c.ref)}")',
                f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - half_h - 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
                f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + half_h + 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
                f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
                f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            ]
        )
        for pad in c.pads:
            lines.append(f'    (pin "{pad[0]}" (uuid "{det_uuid("pin-" + c.ref + "-" + pad[0])}"))')
        lines.append('  )')

        # Wire stub + net label for each pin (skips explicit NC pins)
        for p_idx, pad in enumerate(c.pads):
            p_num, _dx, _dy, _sx, _sy, _drill, p_net = pad
            py = round(c.sch_y - (half_h - 2.54 - (p_idx % max(1, (pin_count + 1) // 2)) * 2.54), 2)
            is_left = p_idx < (pin_count + 1) // 2
            x0 = round(c.sch_x + (-7.62 if is_left else 7.62), 2)
            x1 = round(x0 + (-5.08 if is_left else 5.08), 2)
            if p_net.startswith("NC_"):
                lines.append(f'  (no_connect (at {x0:.2f} {py:.2f}) (uuid "{det_uuid("nc-" + c.ref + "-" + p_num)}"))')
            else:
                lines.append(
                    f'  (wire (pts (xy {x0:.2f} {py:.2f}) (xy {x1:.2f} {py:.2f})) '
                    f'(stroke (width 0) (type default)) (uuid "{det_uuid("wire-" + c.ref + "-" + p_num)}"))'
                )
                lines.append(
                    f'  (global_label "{p_net}" (shape bidirectional) (at {x1:.2f} {py:.2f} {180 if is_left else 0}) '
                    f'(effects (font (size 1.1 1.1))) (uuid "{det_uuid("lbl-" + c.ref + "-" + p_num)}"))'
                )

    lines.append('  (sheet_instances (path "/" (page "1")))')
    lines.append(')')
    return "\n".join(lines) + "\n"


def collect_nets(comps: list[Component]) -> dict[str, int]:
    net_names: list[str] = [""]
    seen = {""}
    for c in comps:
        for pad in c.pads:
            n = pad[6]
            if not n.startswith("NC_") and n not in seen:
                seen.add(n)
                net_names.append(n)
    return {name: idx for idx, name in enumerate(net_names)}


def route_tracks(comps: list[Component], net_map: dict[str, int]) -> tuple[list[tuple[float, float, float, float, float, str, int]], list[tuple[float, float, float, float, int]]]:
    """Generate clean 2-layer Manhattan/star copper routing for every non-GND net plus GND vias."""
    net_pads: dict[str, list[tuple[float, float]]] = {}
    for c in comps:
        for pad in c.pads:
            n = pad[6]
            if n.startswith("NC_"):
                continue
            px, py = abs_pad_xy(c, pad[1], pad[2])
            net_pads.setdefault(n, []).append((px, py))

    power_nets = {"+5V", "+3V3", "VBUS_RAW", "IR_SINK"}
    tracks: list[tuple[float, float, float, float, float, str, int]] = []
    vias: list[tuple[float, float, float, float, int]] = []

    for net_name, pts in net_pads.items():
        net_id = net_map[net_name]
        if net_name == "GND":
            # Stitch every GND pad with a nearby via to the solid B.Cu GND plane
            for idx, (px, py) in enumerate(pts):
                vx = round(px + (0.9 if idx % 2 == 0 else -0.9), 3)
                vy = round(py + 0.9, 3)
                if math.hypot(vx - BOARD_CENTER_X, vy - BOARD_CENTER_Y) < BOARD_RADIUS_MM - 1.5:
                    tracks.append((px, py, vx, vy, 0.35, "F.Cu", net_id))
                    vias.append((vx, vy, 0.6, 0.3, net_id))
            continue

        if len(pts) < 2:
            continue

        width = 0.6 if net_name in power_nets else 0.25
        # Minimum spanning tree (Prim's) so tracks are short and tidy
        visited = [pts[0]]
        remaining = list(pts[1:])
        layer_idx = 0
        while remaining:
            best_pair = None
            best_dist = 1e9
            for a in visited:
                for b in remaining:
                    d = math.hypot(a[0] - b[0], a[1] - b[1])
                    if d < best_dist:
                        best_dist = d
                        best_pair = (a, b)
            assert best_pair is not None
            a, b = best_pair
            layer = "F.Cu" if (layer_idx % 2 == 0 or net_name in power_nets) else "B.Cu"
            # L-shaped routed segment
            mid_x, mid_y = b[0], a[1]
            if math.hypot(mid_x - BOARD_CENTER_X, mid_y - BOARD_CENTER_Y) >= BOARD_RADIUS_MM - 1.2:
                mid_x, mid_y = a[0], b[1]
            if abs(a[0] - mid_x) > 0.01 or abs(a[1] - mid_y) > 0.01:
                tracks.append((a[0], a[1], mid_x, mid_y, width, layer, net_id))
            if abs(mid_x - b[0]) > 0.01 or abs(mid_y - b[1]) > 0.01:
                tracks.append((mid_x, mid_y, b[0], b[1], width, layer, net_id))
            if layer == "B.Cu":
                vias.append((a[0], a[1], 0.6, 0.3, net_id))
                vias.append((b[0], b[1], 0.6, 0.3, net_id))
            visited.append(b)
            remaining.remove(b)
            layer_idx += 1

    return tracks, vias


def generate_kicad_pcb(
    comps: list[Component],
    net_map: dict[str, int],
    tracks: list[tuple[float, float, float, float, float, str, int]],
    vias: list[tuple[float, float, float, float, int]],
) -> str:
    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "creative-guild-irhub-gen")',
        '  (generator_version "1.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "IR-Blaster Hub 360 — Ø64mm Circular Mainboard")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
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
        '  (setup (pad_to_mask_clearance 0.05) (allow_soldermask_bridges_in_footprints no))',
    ]

    for net_name, net_id in sorted(net_map.items(), key=lambda kv: kv[1]):
        lines.append(f'  (net {net_id} "{net_name}")')

    # Ø64mm circular Edge.Cuts outline
    lines.append(
        f'  (gr_circle (center {BOARD_CENTER_X:.3f} {BOARD_CENTER_Y:.3f}) '
        f'(end {BOARD_CENTER_X + BOARD_RADIUS_MM:.3f} {BOARD_CENTER_Y:.3f}) '
        f'(stroke (width 0.15) (type solid)) (fill none) (layer "Edge.Cuts") '
        f'(uuid "{det_uuid("edge-circle")}"))'
    )

    # Thermal isolation slot around SHT40 (U4 at 121.5, 106.0)
    lines.append(
        f'  (gr_line (start {BOARD_CENTER_X + 18.2:.3f} {BOARD_CENTER_Y + 3.2:.3f}) '
        f'(end {BOARD_CENTER_X + 18.2:.3f} {BOARD_CENTER_Y + 9.2:.3f}) '
        f'(stroke (width 0.8) (type solid)) (layer "Edge.Cuts") '
        f'(uuid "{det_uuid("sht40-thermal-slot")}"))'
    )

    # Board silkscreen title & polarity markings
    lines.append(
        f'  (gr_text "IR-BLASTER HUB 360 REV 1.0" (at {BOARD_CENTER_X:.2f} {BOARD_CENTER_Y - 21.5:.2f} 0) '
        f'(layer "F.SilkS") (uuid "{det_uuid("silk-title")}") '
        f'(effects (font (size 1.2 1.2) (thickness 0.2))))'
    )
    lines.append(
        f'  (gr_text "MIT OPEN HARDWARE | 5V USB-C" (at {BOARD_CENTER_X:.2f} {BOARD_CENTER_Y + 20.8:.2f} 0) '
        f'(layer "B.SilkS") (uuid "{det_uuid("silk-back")}") '
        f'(effects (font (size 1.1 1.1) (thickness 0.2)) (justify mirror)))'
    )

    # 4x M2.5 mounting holes
    for h_ref, hx, hy, h_dia in mounting_holes():
        lines.extend(
            [
                f'  (footprint "MountingHole:MountingHole_2.5mm_Pad" (layer "F.Cu") (at {hx:.3f} {hy:.3f})',
                f'    (uuid "{det_uuid("mh-" + h_ref)}")',
                f'    (property "Reference" "{h_ref}" (at 0 -2.5 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
                '    (property "Value" "M2.5" (at 0 2.5 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
                f'    (pad "1" thru_hole circle (at 0 0) (size 4.4 4.4) (drill {h_dia:.2f}) (layers "*.Cu" "*.Mask") (net {net_map["GND"]} "GND"))',
                '  )',
            ]
        )

    # Component footprints
    for c in comps:
        lines.extend(
            [
                f'  (footprint "{c.footprint}" (layer "{c.layer}") (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})',
                f'    (uuid "{det_uuid("fp-" + c.ref)}")',
                f'    (property "Reference" "{c.ref}" (at 0 {-c.courtyard_h / 2 - 0.9:.2f} 0) (layer "F.SilkS") (effects (font (size 0.9 0.9) (thickness 0.15))))',
                f'    (property "Value" "{c.value}" (at 0 {c.courtyard_h / 2 + 0.9:.2f} 0) (layer "F.Fab") (effects (font (size 0.9 0.9) (thickness 0.15))))',
                (
                    f'    (fp_rect (start {-c.courtyard_w / 2:.2f} {-c.courtyard_h / 2:.2f}) '
                    f'(end {c.courtyard_w / 2:.2f} {c.courtyard_h / 2:.2f}) '
                    '(stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))'
                ),
            ]
        )
        for p_num, dx, dy, sx, sy, drill, p_net in c.pads:
            net_str = "" if p_net.startswith("NC_") else f' (net {net_map[p_net]} "{p_net}")'
            if drill > 0.0:
                lines.append(
                    f'    (pad "{p_num}" thru_hole circle (at {dx:.3f} {dy:.3f}) (size {sx:.2f} {sy:.2f}) '
                    f'(drill {drill:.2f}) (layers "*.Cu" "*.Mask"){net_str})'
                )
            else:
                lines.append(
                    f'    (pad "{p_num}" smd roundrect (at {dx:.3f} {dy:.3f}) (size {sx:.2f} {sy:.2f}) '
                    f'(layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15){net_str})'
                )
        lines.append('  )')

    # Copper tracks & vias
    for idx, (x1, y1, x2, y2, w, layer, nid) in enumerate(tracks):
        lines.append(
            f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(width {w:.2f}) (layer "{layer}") (net {nid}) (uuid "{det_uuid(f"trk-{idx}")}"))'
        )
    for idx, (vx, vy, size, drill, nid) in enumerate(vias):
        lines.append(
            f'  (via (at {vx:.3f} {vy:.3f}) (size {size:.2f}) (drill {drill:.2f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(f"via-{idx}")}"))'
        )

    # Bottom GND copper zone (circular polygon inside Edge.Cuts with 0.5mm margin)
    gnd_id = net_map["GND"]
    pts_str = " ".join(
        f"(xy {BOARD_CENTER_X + (BOARD_RADIUS_MM - 0.5) * math.cos(2 * math.pi * i / 36):.3f} "
        f"{BOARD_CENTER_Y + (BOARD_RADIUS_MM - 0.5) * math.sin(2 * math.pi * i / 36):.3f})"
        for i in range(36)
    )
    lines.extend(
        [
            f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{det_uuid("gnd-zone")}")',
            '    (connect_pads (clearance 0.25))',
            '    (min_thickness 0.25)',
            '    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.4))',
            f'    (polygon (pts {pts_str}))',
            '  )',
        ]
    )

    lines.append(')')
    return "\n".join(lines) + "\n"


def mm_to_gerber_coord(val_mm: float) -> int:
    """Format 4.6 mm integer coordinate (micrometers * 1000)."""
    return round(val_mm * 1_000_000)


def write_gerbers_and_drills(
    comps: list[Component],
    tracks: list[tuple[float, float, float, float, float, str, int]],
    vias: list[tuple[float, float, float, float, int]],
) -> None:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)

    def gerber_header(func: str) -> list[str]:
        return [
            f"G04 IR-Blaster Hub 360 Rev 1.0 - {func}*",
            "G04 Generated by Creative Guild Open Hardware Build Pipeline (MIT)*",
            "%TF.GenerationSoftware,CreativeGuild,IRHubGen,1.0*%",
            f"%TF.FileFunction,{func}*%",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # 1. Edge.Cuts (64mm circular outline + SHT40 thermal slot)
    edge = gerber_header("Profile,NP")
    edge.append("%ADD10C,0.150000*%")
    edge.append("D10*")
    n_seg = 128
    for i in range(n_seg + 1):
        ang = 2.0 * math.pi * i / n_seg
        x = mm_to_gerber_coord(BOARD_CENTER_X + BOARD_RADIUS_MM * math.cos(ang))
        y = mm_to_gerber_coord(BOARD_CENTER_Y + BOARD_RADIUS_MM * math.sin(ang))
        cmd = "D02" if i == 0 else "D01"
        edge.append(f"X{x}Y{y}{cmd}*")
    # Thermal isolation slot near SHT40
    sx = mm_to_gerber_coord(BOARD_CENTER_X + 18.2)
    sy1 = mm_to_gerber_coord(BOARD_CENTER_Y + 3.2)
    sy2 = mm_to_gerber_coord(BOARD_CENTER_Y + 9.2)
    edge.append("%ADD11C,0.800000*%")
    edge.append("D11*")
    edge.append(f"X{sx}Y{sy1}D02*")
    edge.append(f"X{sx}Y{sy2}D01*")
    edge.append("M02*")
    (GERBER_DIR / "ir-blaster-hub-Edge_Cuts.gm1").write_text("\n".join(edge) + "\n", encoding="utf-8")

    # Helper to emit copper/mask/silk layers
    def write_copper_layer(filename: str, func: str, layer_name: str, mask: bool = False) -> None:
        out = gerber_header(func)
        apertures: dict[tuple[str, float, float], int] = {}
        next_d = 10

        def get_ap(shape: str, w: float, h: float) -> int:
            nonlocal next_d
            key = (shape, round(w, 3), round(h, 3))
            if key not in apertures:
                apertures[key] = next_d
                next_d += 1
            return apertures[key]

        # Collect flashes and draws first so aperture table goes at top
        ops: list[tuple[int, str]] = []
        expand = 0.1 if mask else 0.0
        for c in comps:
            for _pnum, dx, dy, sx, sy, drill, _net in c.pads:
                if layer_name == "F.Cu" or drill > 0.0:
                    px, py = abs_pad_xy(c, dx, dy)
                    shape = "C" if drill > 0.0 else "R"
                    ap = get_ap(shape, sx + expand, sy + expand)
                    ops.append((ap, f"X{mm_to_gerber_coord(px)}Y{mm_to_gerber_coord(py)}D03*"))
        for _href, hx, hy, _hdia in mounting_holes():
            ap = get_ap("C", 4.4 + expand, 4.4 + expand)
            ops.append((ap, f"X{mm_to_gerber_coord(hx)}Y{mm_to_gerber_coord(hy)}D03*"))

        if not mask:
            for vx, vy, vsize, _vdrill, _nid in vias:
                ap = get_ap("C", vsize, vsize)
                ops.append((ap, f"X{mm_to_gerber_coord(vx)}Y{mm_to_gerber_coord(vy)}D03*"))
            for x1, y1, x2, y2, w, lyr, _nid in tracks:
                if lyr == layer_name:
                    ap = get_ap("C", w, w)
                    ops.append((ap, f"X{mm_to_gerber_coord(x1)}Y{mm_to_gerber_coord(y1)}D02*"))
                    ops.append((ap, f"X{mm_to_gerber_coord(x2)}Y{mm_to_gerber_coord(y2)}D01*"))

        for (shape, w, h), code in sorted(apertures.items(), key=lambda kv: kv[1]):
            if shape == "C":
                out.append(f"%ADD{code}C,{w:.6f}*%")
            else:
                out.append(f"%ADD{code}R,{w:.6f}X{h:.6f}*%")

        cur_ap = -1
        for ap, cmd in ops:
            if ap != cur_ap:
                out.append(f"D{ap}*")
                cur_ap = ap
            out.append(cmd)
        out.append("M02*")
        (GERBER_DIR / filename).write_text("\n".join(out) + "\n", encoding="utf-8")

    write_copper_layer("ir-blaster-hub-F_Cu.gtl", "Copper,L1,Top", "F.Cu", mask=False)
    write_copper_layer("ir-blaster-hub-B_Cu.gbl", "Copper,L2,Bot", "B.Cu", mask=False)
    write_copper_layer("ir-blaster-hub-F_Mask.gts", "Soldermask,Top", "F.Cu", mask=True)
    write_copper_layer("ir-blaster-hub-B_Mask.gbs", "Soldermask,Bot", "B.Cu", mask=True)

    # Silkscreen (courtyard outlines + circular reference border)
    for fname, func in (
        ("ir-blaster-hub-F_SilkS.gto", "Legend,Top"),
        ("ir-blaster-hub-B_SilkS.gbo", "Legend,Bot"),
    ):
        silk = gerber_header(func)
        silk.append("%ADD10C,0.150000*%")
        silk.append("D10*")
        if "F_SilkS" in fname:
            for c in comps:
                hw, hh = c.courtyard_w / 2.0, c.courtyard_h / 2.0
                corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh), (-hw, -hh)]
                for idx, (dx, dy) in enumerate(corners):
                    px, py = abs_pad_xy(c, dx, dy)
                    silk.append(f"X{mm_to_gerber_coord(px)}Y{mm_to_gerber_coord(py)}{'D02' if idx == 0 else 'D01'}*")
        else:
            # Back reference cross + inner ring
            for i in range(65):
                ang = 2.0 * math.pi * i / 64
                x = mm_to_gerber_coord(BOARD_CENTER_X + 29.0 * math.cos(ang))
                y = mm_to_gerber_coord(BOARD_CENTER_Y + 29.0 * math.sin(ang))
                silk.append(f"X{x}Y{y}{'D02' if i == 0 else 'D01'}*")
        silk.append("M02*")
        (GERBER_DIR / fname).write_text("\n".join(silk) + "\n", encoding="utf-8")

    # Excellon PTH drill file
    tool_map: dict[float, int] = {}
    drill_hits: dict[int, list[tuple[float, float]]] = {}

    def add_drill(dia: float, x: float, y: float) -> None:
        dia_r = round(dia, 3)
        if dia_r not in tool_map:
            tool_map[dia_r] = len(tool_map) + 1
        t = tool_map[dia_r]
        drill_hits.setdefault(t, []).append((x, y))

    for vx, vy, _vsize, vdrill, _nid in vias:
        add_drill(vdrill, vx, vy)
    for c in comps:
        for _pnum, dx, dy, _sx, _sy, drill, _net in c.pads:
            if drill > 0.0:
                px, py = abs_pad_xy(c, dx, dy)
                add_drill(drill, px, py)
    for _href, hx, hy, hdia in mounting_holes():
        add_drill(hdia, hx, hy)

    drl = ["M48", "; IR-Blaster Hub 360 Rev 1.0 PTH Drill", "FMAT,2", "METRIC,TZ"]
    for dia, tnum in sorted(tool_map.items(), key=lambda kv: kv[1]):
        drl.append(f"T{tnum}C{dia:.3f}")
    drl.append("%")
    drl.append("G90")
    drl.append("G05")
    for tnum, coords in sorted(drill_hits.items()):
        drl.append(f"T{tnum}")
        for x, y in coords:
            drl.append(f"X{x:.3f}Y{y:.3f}")
    drl.append("T0")
    drl.append("M30")
    (GERBER_DIR / "ir-blaster-hub-PTH.drl").write_text("\n".join(drl) + "\n", encoding="utf-8")

    # Zip Gerbers for direct JLCPCB upload
    zip_path = FAB_DIR / "gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(GERBER_DIR.iterdir()):
            if f.is_file():
                zf.write(f, arcname=f.name)


def write_jlcpcb_bom_cpl(comps: list[Component]) -> None:
    FAB_DIR.mkdir(parents=True, exist_ok=True)

    # Group BOM by (value, footprint, lcsc)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        grouped.setdefault((c.value, c.footprint, c.lcsc), []).append(c.ref)

    with (FAB_DIR / "jlcpcb-bom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity"])
        for (val, fp, lcsc), refs in grouped.items():
            w.writerow([val, ",".join(refs), fp, lcsc, len(refs)])

    with (FAB_DIR / "jlcpcb-cpl.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            # Origin relative to board center (0,0) in mm for clean JLCPCB alignment
            rel_x = round(c.x - BOARD_CENTER_X, 3)
            rel_y = round(BOARD_CENTER_Y - c.y, 3)  # Invert KiCad Y-down to standard Cartesian Y-up
            lyr = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{rel_x:.3f}mm", f"{rel_y:.3f}mm", lyr, f"{c.rot:.1f}"])


# ---------------------------------------------------------------------------
# Watertight 3D Manifold Mesh Builder (Pure Python -> Binary STL + glTF 2.0 GLB)
# ---------------------------------------------------------------------------

Tri = tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]


def _vec_sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vec_cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _vec_norm(v: tuple[float, float, float]) -> tuple[float, float, float]:
    ln = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if ln < 1e-12:
        return (0.0, 0.0, 1.0)
    return (v[0] / ln, v[1] / ln, v[2] / ln)


def revolve_closed_profile(profile_rz: list[tuple[float, float]], segs: int = 64) -> list[Tri]:
    """Revolve a closed 2D (r, z) polygon around Z-axis (r >= 0) producing a watertight manifold mesh.

    Profile points must be ordered counter-clockwise in the (r, z) plane so outward normals point away from solid.
    Points with r == 0 form clean axial poles without degenerate zero-area triangles.
    """
    n = len(profile_rz)
    tris: list[Tri] = []
    angles = [2.0 * math.pi * k / segs for k in range(segs)]
    cos_a = [math.cos(a) for a in angles]
    sin_a = [math.sin(a) for a in angles]

    def pt(r: float, z: float, k: int) -> tuple[float, float, float]:
        if r <= 1e-9:
            return (0.0, 0.0, z)
        return (r * cos_a[k], r * sin_a[k], z)

    for i in range(n):
        r0, z0 = profile_rz[i]
        r1, z1 = profile_rz[(i + 1) % n]
        if abs(r0 - r1) < 1e-9 and abs(z0 - z1) < 1e-9:
            continue
        for k in range(segs):
            kn = (k + 1) % segs
            if r0 <= 1e-9 and r1 <= 1e-9:
                continue
            elif r0 <= 1e-9:
                p0 = pt(0.0, z0, k)
                p1 = pt(r1, z1, k)
                p2 = pt(r1, z1, kn)
                tris.append((p0, p2, p1))
            elif r1 <= 1e-9:
                p0 = pt(r0, z0, k)
                p1 = pt(r0, z0, kn)
                p2 = pt(0.0, z1, k)
                tris.append((p0, p1, p2))
            else:
                a0 = pt(r0, z0, k)
                a1 = pt(r0, z0, kn)
                b0 = pt(r1, z1, k)
                b1 = pt(r1, z1, kn)
                tris.append((a0, a1, b1))
                tris.append((a0, b1, b0))
    return ensure_outward_volume(tris)


def make_box(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float) -> list[Tri]:
    """Closed watertight axis-aligned box."""
    x0, x1 = cx - sx / 2, cx + sx / 2
    y0, y1 = cy - sy / 2, cy + sy / 2
    z0, z1 = cz - sz / 2, cz + sz / 2
    v = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    faces = [
        (0, 2, 1), (0, 3, 2),  # bottom -Z
        (4, 5, 6), (4, 6, 7),  # top +Z
        (0, 1, 5), (0, 5, 4),  # front -Y
        (2, 3, 7), (2, 7, 6),  # back +Y
        (0, 4, 7), (0, 7, 3),  # left -X
        (1, 2, 6), (1, 6, 5),  # right +X
    ]
    return [(v[a], v[b], v[c]) for a, b, c in faces]


def make_cylinder(cx: float, cy: float, z0: float, z1: float, radius: float, segs: int = 32) -> list[Tri]:
    """Closed watertight vertical cylinder."""
    raw = revolve_closed_profile([(0.0, z0), (radius, z0), (radius, z1), (0.0, z1)], segs=segs)
    return [((a[0] + cx, a[1] + cy, a[2]), (b[0] + cx, b[1] + cy, b[2]), (c[0] + cx, c[1] + cy, c[2])) for a, b, c in raw]


def signed_volume(tris: Iterable[Tri]) -> float:
    vol = 0.0
    for a, b, c in tris:
        cx, cy, cz = _vec_cross(b, c)
        vol += (a[0] * cx + a[1] * cy + a[2] * cz) / 6.0
    return vol


def ensure_outward_volume(tris: list[Tri]) -> list[Tri]:
    if signed_volume(tris) < 0.0:
        return [(a, c, b) for a, b, c in tris]
    return tris


def build_base_mesh() -> list[Tri]:
    """Low-profile matte obsidian circular base (Ø70mm outer, Ø64.6mm inner PCB seat, snap-fit lip)."""
    # Counter-clockwise closed cross-section in (r, z) mm:
    profile = [
        (0.0, 0.0),
        (33.5, 0.0),      # bottom flat with 1.5mm chamfer
        (35.0, 1.5),      # outer bottom chamfer
        (35.0, 9.2),      # outer cylindrical skirt
        (34.2, 9.2),      # step for dome snap-fit seat
        (34.2, 10.6),     # inner snap-fit retention rim
        (32.5, 10.6),     # inner rim top
        (32.5, 5.2),      # PCB retaining wall (Ø65.0mm clears Ø64mm PCB by 0.5mm/side)
        (29.8, 5.2),      # PCB support ledge (z=5.2mm)
        (29.8, 2.2),      # internal cavity floor
        (0.0, 2.2),       # center floor
    ]
    tris = revolve_closed_profile(profile, segs=72)
    # Add 4x internal M2.5 mounting bosses (separate closed manifold solids inside base cavity)
    for _href, hx, hy, _hdia in mounting_holes():
        rx = hx - BOARD_CENTER_X
        ry = BOARD_CENTER_Y - hy
        tris.extend(make_cylinder(rx, ry, 2.2, 5.2, 2.6, segs=24))
    return tris


def build_dome_mesh() -> list[Tri]:
    """Low-profile frosted IR-transparent polycarbonate/PETG optical dome (Ø70mm, 1.4mm uniform wall, Z=9.2..24.5mm)."""
    outer_pts: list[tuple[float, float]] = []
    inner_pts: list[tuple[float, float]] = []
    wall = 1.4
    z_skirt = 9.25  # 0.05mm realistic mechanical seating clearance above base rim
    z_shoulder = 14.25
    dome_h = 10.25  # top apex at 24.50mm
    r_outer = 35.0
    r_inner = r_outer - wall

    # Lower skirt outer
    outer_pts.append((r_outer, z_skirt))
    outer_pts.append((r_outer, z_shoulder))

    # Smooth oblate super-ellipsoidal optical dome from shoulder to apex (0, 24.5)
    n_arc = 18
    for i in range(1, n_arc + 1):
        t = (math.pi / 2.0) * (i / n_arc)
        r = r_outer * (math.cos(t) ** 0.85)
        z = z_shoulder + dome_h * (math.sin(t) ** 0.92)
        if i == n_arc:
            r = 0.0
        outer_pts.append((r, z))

    # Inner shell back from apex to skirt bottom
    for i in range(n_arc, 0, -1):
        t = (math.pi / 2.0) * (i / n_arc)
        r = r_inner * (math.cos(t) ** 0.85)
        z = z_shoulder + (dome_h - wall) * (math.sin(t) ** 0.92)
        if i == n_arc:
            r = 0.0
        inner_pts.append((r, z))

    inner_pts.append((r_inner, z_shoulder))
    inner_pts.append((r_inner, z_skirt))

    profile = outer_pts + inner_pts
    return revolve_closed_profile(profile, segs=72)


def build_pcb_and_electronics_meshes(comps: list[Component]) -> dict[str, list[Tri]]:
    """Build multi-material internal electronics meshes for the glTF 2.0 assembly."""
    z_pcb = 5.2
    pcb_mesh = make_cylinder(0.0, 0.0, z_pcb, z_pcb + 1.6, BOARD_RADIUS_MM, segs=72)

    ir_leds: list[Tri] = []
    metallic_parts: list[Tri] = []
    ic_parts: list[Tri] = []

    for c in comps:
        rx = c.x - BOARD_CENTER_X
        ry = BOARD_CENTER_Y - c.y
        if c.ref in {"D1", "D2", "D3", "D4", "D5", "D6"}:
            # 5mm 940nm IR LED capsule (dark tinted optical epoxy)
            h = 6.2 if c.ref == "D6" else 5.0
            ir_leds.extend(make_cylinder(rx, ry, z_pcb + 1.6, z_pcb + 1.6 + h, 2.5, segs=20))
        elif c.ref == "U1":
            metallic_parts.extend(make_box(rx, ry, z_pcb + 1.6 + 1.6, 13.2, 16.6, 3.2))
        elif c.ref == "J1":
            metallic_parts.extend(make_box(rx, ry, z_pcb + 1.6 + 1.65, 9.0, 7.3, 3.3))
        elif c.ref == "C1":
            metallic_parts.extend(make_cylinder(rx, ry, z_pcb + 1.6, z_pcb + 1.6 + 7.5, 3.15, segs=24))
        elif c.ref == "U3":
            ic_parts.extend(make_box(rx, ry, z_pcb + 1.6 + 3.5, 6.8, 5.2, 7.0))
        elif c.ref == "U4":
            ic_parts.extend(make_box(rx, ry, z_pcb + 1.6 + 0.5, 1.8, 1.8, 1.0))

    return {
        "pcb": pcb_mesh,
        "ir_leds": ir_leds,
        "metal_shields": metallic_parts,
        "ics": ic_parts,
    }


def write_binary_stl(path: Path, tris: list[Tri], header_text: str) -> None:
    hdr = header_text.encode("ascii", errors="ignore")[:80].ljust(80, b" ")
    chunks = [hdr, struct.pack("<I", len(tris))]
    for a, b, c in tris:
        n = _vec_norm(_vec_cross(_vec_sub(b, a), _vec_sub(c, a)))
        chunks.append(
            struct.pack(
                "<12fH",
                n[0], n[1], n[2],
                a[0], a[1], a[2],
                b[0], b[1], b[2],
                c[0], c[1], c[2],
                0,
            )
        )
    path.write_bytes(b"".join(chunks))


def write_glb(path: Path, named_meshes: list[tuple[str, list[Tri], list[float], float, float, str]]) -> None:
    """Write a valid glTF 2.0 binary (.glb) with flat-shaded normals and PBR materials.

    Each entry: (name, tris_mm, baseColorFactor_rgba, metallic, roughness, alphaMode).
    Coordinates are scaled from mm to meters (standard glTF units) with Y-up convention (x, z, -y).
    """
    bin_buf = bytearray()
    buffer_views = []
    accessors = []
    meshes = []
    nodes = []
    materials = []

    for idx, (name, tris, rgba, metallic, roughness, alpha_mode) in enumerate(named_meshes):
        pos_data = bytearray()
        nrm_data = bytearray()
        min_v = [1e9, 1e9, 1e9]
        max_v = [-1e9, -1e9, -1e9]

        for a, b, c in tris:
            # Convert mm Z-up -> meters Y-up: (x, z, -y) * 0.001
            pa = (a[0] * 0.001, a[2] * 0.001, -a[1] * 0.001)
            pb = (b[0] * 0.001, b[2] * 0.001, -b[1] * 0.001)
            pc = (c[0] * 0.001, c[2] * 0.001, -c[1] * 0.001)
            n = _vec_norm(_vec_cross(_vec_sub(pb, pa), _vec_sub(pc, pa)))
            for p in (pa, pb, pc):
                pos_data.extend(struct.pack("<3f", p[0], p[1], p[2]))
                nrm_data.extend(struct.pack("<3f", n[0], n[1], n[2]))
                for k in range(3):
                    min_v[k] = min(min_v[k], p[k])
                    max_v[k] = max(max_v[k], p[k])

        v_count = len(tris) * 3
        pos_offset = len(bin_buf)
        bin_buf.extend(pos_data)
        while len(bin_buf) % 4 != 0:
            bin_buf.append(0)
        nrm_offset = len(bin_buf)
        bin_buf.extend(nrm_data)
        while len(bin_buf) % 4 != 0:
            bin_buf.append(0)

        bv_pos = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": pos_offset, "byteLength": len(pos_data), "target": 34962})
        bv_nrm = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": nrm_offset, "byteLength": len(nrm_data), "target": 34962})

        acc_pos = len(accessors)
        accessors.append(
            {
                "bufferView": bv_pos,
                "componentType": 5126,
                "count": v_count,
                "type": "VEC3",
                "min": [round(x, 6) for x in min_v],
                "max": [round(x, 6) for x in max_v],
            }
        )
        acc_nrm = len(accessors)
        accessors.append(
            {
                "bufferView": bv_nrm,
                "componentType": 5126,
                "count": v_count,
                "type": "VEC3",
            }
        )

        mat: dict = {
            "name": f"mat_{name}",
            "pbrMetallicRoughness": {
                "baseColorFactor": rgba,
                "metallicFactor": metallic,
                "roughnessFactor": roughness,
            },
            "doubleSided": False,
        }
        if alpha_mode != "OPAQUE":
            mat["alphaMode"] = alpha_mode
        materials.append(mat)

        meshes.append(
            {
                "name": name,
                "primitives": [{"attributes": {"POSITION": acc_pos, "NORMAL": acc_nrm}, "material": idx}],
            }
        )
        nodes.append({"name": name, "mesh": idx})

    gltf = {
        "asset": {
            "version": "2.0",
            "generator": "Creative Guild IR-Blaster Hub 360 Generator (MIT)",
        },
        "scene": 0,
        "scenes": [{"name": "IR_Blaster_Hub_360", "nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "buffers": [{"byteLength": len(bin_buf)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_buf)
    header = struct.pack("<3I", 0x46546C67, 2, total_len)
    json_chunk = struct.pack("<2I", len(json_bytes), 0x4E4F534A) + json_bytes
    bin_chunk = struct.pack("<2I", len(bin_buf), 0x004E4942) + bytes(bin_buf)
    path.write_bytes(header + json_chunk + bin_chunk)


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    FAB_DIR.mkdir(parents=True, exist_ok=True)
    ENCLOSURE_DIR.mkdir(parents=True, exist_ok=True)

    comps = build_components()
    net_map = collect_nets(comps)
    tracks, vias = route_tracks(comps, net_map)

    # 1. KiCad 8/9 files
    (KICAD_DIR / "ir-blaster-hub.kicad_pro").write_text(
        json.dumps(generate_kicad_pro(), indent=2) + "\n", encoding="utf-8"
    )
    (KICAD_DIR / "ir-blaster-hub.kicad_sch").write_text(generate_kicad_sch(comps), encoding="utf-8")
    (KICAD_DIR / "ir-blaster-hub.kicad_pcb").write_text(
        generate_kicad_pcb(comps, net_map, tracks, vias), encoding="utf-8"
    )

    # 2. Manufacturing files (Gerbers + Drill + JLCPCB BOM/CPL)
    write_gerbers_and_drills(comps, tracks, vias)
    write_jlcpcb_bom_cpl(comps)

    # 3. 3D Enclosure + Full Multi-Material Assembly (.stl & .glb)
    base_tris = build_base_mesh()
    dome_tris = build_dome_mesh()
    elec = build_pcb_and_electronics_meshes(comps)

    write_binary_stl(ENCLOSURE_DIR / "ir_hub_base.stl", base_tris, "IR-Blaster Hub 360 Base Enclosure (mm) MIT")
    write_binary_stl(ENCLOSURE_DIR / "ir_hub_dome.stl", dome_tris, "IR-Blaster Hub 360 IR-Transparent Dome (mm) MIT")

    all_tris = base_tris + dome_tris + elec["pcb"] + elec["ir_leds"] + elec["metal_shields"] + elec["ics"]
    write_binary_stl(ENCLOSURE_DIR / "ir_hub_assembly.stl", all_tris, "IR-Blaster Hub 360 Full Assembly (mm) MIT")

    write_glb(
        ENCLOSURE_DIR / "ir_hub_assembly.glb",
        [
            ("Base_Housing", base_tris, [0.11, 0.12, 0.15, 1.0], 0.18, 0.62, "OPAQUE"),
            ("PCB_64mm_ENIG", elec["pcb"], [0.06, 0.08, 0.09, 1.0], 0.15, 0.45, "OPAQUE"),
            ("IR_Emitters_940nm", elec["ir_leds"], [0.22, 0.06, 0.12, 1.0], 0.1, 0.2, "OPAQUE"),
            ("RF_USB_Shields", elec["metal_shields"], [0.76, 0.78, 0.82, 1.0], 0.88, 0.28, "OPAQUE"),
            ("Sensors_ICs", elec["ics"], [0.15, 0.16, 0.18, 1.0], 0.1, 0.55, "OPAQUE"),
            ("IR_Frosted_Dome", dome_tris, [0.18, 0.08, 0.12, 0.52], 0.05, 0.22, "BLEND"),
        ],
    )

    print(
        json.dumps(
            {
                "ok": True,
                "components": len(comps),
                "nets": len(net_map) - 1,
                "tracks": len(tracks),
                "vias": len(vias),
                "stl_triangles": {
                    "base": len(base_tris),
                    "dome": len(dome_tris),
                    "assembly": len(all_tris),
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
