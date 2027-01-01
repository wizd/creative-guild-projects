#!/usr/bin/env python3
"""Deterministic generator for MemoFrame WiFi 90x60mm KiCad 8/9 carrier board,
RS-274X Gerber + Excellon drill files, JLC SMT BOM/CPL, and PCB SVG previews.

Reads Phase 1 MECHANICAL_INTERFACE.json so all board dimensions, mounting holes,
USB-C power axis, and Z-height constraints stay 100% locked to the 3D enclosure.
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
MECH_PATH = ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
HW_DIR = ROOT / "hardware"
KICAD_DIR = HW_DIR / "kicad"
MFG_DIR = HW_DIR / "manufacturing"
GERBER_DIR = MFG_DIR / "gerber"
RENDER_DIR = HW_DIR / "renders"

# Deterministic UUID namespace so regenerated KiCad files are byte-stable
UUID_NS = uuid.UUID("92a1e4d0-6b80-4f33-9b1c-7e8a92c00092")


def det_uuid(tag: str) -> str:
    return str(uuid.uuid5(UUID_NS, tag))


@dataclass
class PadDef:
    num: str
    dx: float
    dy: float
    w: float
    h: float
    net: str
    pad_type: str = "smd"  # smd | thru_hole | np_thru_hole
    drill: float = 0.0
    shape: str = "roundrect"  # roundrect | rect | circle


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    desc: str
    x: float
    y: float
    rot: float
    height_mm: float
    layer: str = "Top"
    sch_x: float = 0.0
    sch_y: float = 0.0
    pads: list[PadDef] = field(default_factory=list)
    body_w: float = 2.0
    body_h: float = 1.4
    in_bom: bool = True

    def world_pads(self) -> list[tuple[PadDef, float, float, float, float]]:
        rad = math.radians(self.rot)
        c, s = math.cos(rad), math.sin(rad)
        out = []
        for p in self.pads:
            wx = round(self.x + p.dx * c - p.dy * s, 4)
            wy = round(self.y + p.dx * s + p.dy * c, 4)
            # Swap bounding box dimensions on 90/270 deg rotation
            if abs(self.rot % 180) > 45:
                pw, ph = p.h, p.w
            else:
                pw, ph = p.w, p.h
            out.append((p, wx, wy, pw, ph))
        return out


@dataclass
class Trace:
    net: str
    layer: str  # F.Cu | B.Cu
    width: float
    points: list[tuple[float, float]]


@dataclass
class Via:
    net: str
    x: float
    y: float
    size: float = 0.6
    drill: float = 0.3


def smd_0603_pads(net1: str, net2: str) -> list[PadDef]:
    return [
        PadDef("1", -0.8, 0.0, 0.85, 0.95, net1),
        PadDef("2", 0.8, 0.0, 0.85, 0.95, net2),
    ]


def smd_0805_pads(net1: str, net2: str) -> list[PadDef]:
    return [
        PadDef("1", -1.0, 0.0, 1.0, 1.3, net1),
        PadDef("2", 1.0, 0.0, 1.0, 1.3, net2),
    ]


def smd_1812_pads(net1: str, net2: str) -> list[PadDef]:
    return [
        PadDef("1", -2.1, 0.0, 1.3, 3.2, net1),
        PadDef("2", 2.1, 0.0, 1.3, 3.2, net2),
    ]


def sot23_5_pads(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -0.95, 1.1, 0.6, 0.9, nets[0]),
        PadDef("2", 0.0, 1.1, 0.6, 0.9, nets[1]),
        PadDef("3", 0.95, 1.1, 0.6, 0.9, nets[2]),
        PadDef("4", 0.95, -1.1, 0.6, 0.9, nets[3]),
        PadDef("5", -0.95, -1.1, 0.6, 0.9, nets[4]),
    ]


def sot23_3_pads(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -0.95, 1.05, 0.65, 0.9, nets[0]),
        PadDef("2", 0.95, 1.05, 0.65, 0.9, nets[1]),
        PadDef("3", 0.0, -1.05, 0.65, 0.9, nets[2]),
    ]


def msop8_pads(nets: list[str]) -> list[PadDef]:
    pads = []
    for i in range(4):
        dx = -0.975 + i * 0.65
        pads.append(PadDef(str(i + 1), dx, 2.0, 0.4, 1.1, nets[i]))
    for i in range(4):
        dx = 0.975 - i * 0.65
        pads.append(PadDef(str(i + 5), dx, -2.0, 0.4, 1.1, nets[i + 4]))
    return pads


def jst_sh_pads(nets: list[str], pitch: float = 1.0) -> list[PadDef]:
    n = len(nets)
    start = -((n - 1) * pitch) / 2.0
    pads = [
        PadDef(str(i + 1), round(start + i * pitch, 3), 0.0, 0.6, 1.55, net)
        for i, net in enumerate(nets)
    ]
    return pads


def header_2x20_pads(nets: dict[int, str]) -> list[PadDef]:
    # 2x20 2.54mm SMD low-profile Raspberry Pi / ESP32 carrier header
    # Pins 1..40: odd pins on row y=+1.27, even pins on row y=-1.27
    pads = []
    for col in range(20):
        dx = round(-24.13 + col * 2.54, 3)
        odd = col * 2 + 1
        even = col * 2 + 2
        pads.append(PadDef(str(odd), dx, 1.6, 1.2, 2.1, nets.get(odd, f"NC_H{odd}")))
        pads.append(PadDef(str(even), dx, -1.6, 1.2, 2.1, nets.get(even, f"NC_H{even}")))
    return pads


def usbc_power_pads() -> list[PadDef]:
    # Simplified 6-pin power+CC USB-C SMD receptacle footprint (power-only SELV 5V/3A)
    return [
        PadDef("A1", -3.2, -1.4, 0.8, 1.4, "GND"),
        PadDef("A4", -1.9, -1.4, 0.8, 1.4, "VBUS_5V"),
        PadDef("A5", -0.6, -1.4, 0.55, 1.4, "USB_CC1"),
        PadDef("B5", 0.6, -1.4, 0.55, 1.4, "USB_CC2"),
        PadDef("B4", 1.9, -1.4, 0.8, 1.4, "VBUS_5V"),
        PadDef("B1", 3.2, -1.4, 0.8, 1.4, "GND"),
    ]


def bh1750_pads() -> list[PadDef]:
    return [
        PadDef("1", -0.9, -0.95, 0.55, 0.7, "3V3"),
        PadDef("2", 0.0, -0.95, 0.55, 0.7, "GND"),
        PadDef("3", 0.9, -0.95, 0.55, 0.7, "GND"),
        PadDef("4", 0.9, 0.95, 0.55, 0.7, "I2C_SDA"),
        PadDef("5", 0.0, 0.95, 0.55, 0.7, "3V3"),
        PadDef("6", -0.9, 0.95, 0.55, 0.7, "I2C_SCL"),
    ]


def build_design(mech: dict) -> tuple[float, float, list[Component], list[Trace], list[Via], list[str]]:
    mb = mech["mainboard"]
    p4_opt = next(o for o in mb["options"] if "90" in str(o["outline"]))
    rpi_opt = next(o for o in mb["options"] if "Zero" in o["name"])

    board_w, board_h = float(p4_opt["outline"][0]), float(p4_opt["outline"][1])
    cx_g, cy_g = float(mb["centre_xy"][0]), float(mb["centre_xy"][1])
    hole_dia = float(mb["hole_diameter"])

    def g2pcb(gx: float, gy: float) -> tuple[float, float]:
        # Top component side facing display: +X right, +Y down (KiCad origin top-left)
        return (round(gx - (cx_g - board_w / 2.0), 3), round((cy_g + board_h / 2.0) - gy, 3))

    usb_global_x = float(mech["interfaces"]["usb_c"]["lower_rear"]["centre_xy"][0])
    usb_pcb_x = round(usb_global_x - (cx_g - board_w / 2.0), 3)  # 20.0 mm

    components: list[Component] = []

    # 1. Mechanical mounting holes (exact match to MECHANICAL_INTERFACE.json)
    for idx, (gx, gy) in enumerate(p4_opt["holes_xy"], start=1):
        px, py = g2pcb(gx, gy)
        components.append(
            Component(
                ref=f"H{idx}",
                value="M2.5_NPTH_2.84mm",
                footprint="MountingHole:MountingHole_2.84mm_M2.5",
                lcsc="",
                desc="Carrier M2.5 mounting hole (82x52mm pattern)",
                x=px,
                y=py,
                rot=0,
                height_mm=0.0,
                pads=[PadDef("1", 0.0, 0.0, hole_dia, hole_dia, "", "np_thru_hole", hole_dia, "circle")],
                body_w=5.3,
                body_h=5.3,
                in_bom=False,
            )
        )

    for idx, (gx, gy) in enumerate(rpi_opt["holes_xy"], start=5):
        px, py = g2pcb(gx, gy)
        components.append(
            Component(
                ref=f"H{idx}",
                value="RPi_M2.5_NPTH_2.84mm",
                footprint="MountingHole:MountingHole_2.84mm_M2.5",
                lcsc="",
                desc="RPi Zero 2W compatible M2.5 mounting hole (58x23mm pattern)",
                x=px,
                y=py,
                rot=0,
                height_mm=0.0,
                pads=[PadDef("1", 0.0, 0.0, hole_dia, hole_dia, "", "np_thru_hole", hole_dia, "circle")],
                body_w=5.3,
                body_h=5.3,
                in_bom=False,
            )
        )

    # 2. Power Input & SELV 5V/3A Protection (bottom-left zone near X=20mm)
    components.extend([
        Component(
            ref="J1", value="USB_C_5V_3A", footprint="Connector_USB:USB_C_Receptacle_PowerOnly_6P",
            lcsc="C165948", desc="USB-C 5V/3A low-profile power receptacle (SELV only)",
            x=usb_pcb_x, y=55.8, rot=0, height_mm=3.2, sch_x=38.1, sch_y=45.72,
            pads=usbc_power_pads(), body_w=8.9, body_h=7.3,
        ),
        Component(
            ref="R1", value="5.1k", footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C23186", desc="USB-C CC1 5.1k pull-down (5V SELV request)",
            x=15.0, y=50.5, rot=0, height_mm=0.55, sch_x=58.42, sch_y=60.96,
            pads=smd_0603_pads("USB_CC1", "GND"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="R2", value="5.1k", footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C23186", desc="USB-C CC2 5.1k pull-down (5V SELV request)",
            x=25.0, y=50.5, rot=0, height_mm=0.55, sch_x=58.42, sch_y=71.12,
            pads=smd_0603_pads("USB_CC2", "GND"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="F1", value="3A_PTC", footprint="Fuse:Fuse_1812_4532Metric",
            lcsc="C369159", desc="3.0A 6V resettable polyfuse",
            x=10.0, y=45.0, rot=90, height_mm=1.2, sch_x=66.04, sch_y=38.1,
            pads=smd_1812_pads("VBUS_5V", "VBUS_FUSED"), body_w=4.5, body_h=3.2,
        ),
        Component(
            ref="D1", value="SMBJ5.0A", footprint="Diode_SMD:D_SMB",
            lcsc="C85364", desc="5V unidirectional TVS diode ESD/surge clamp",
            x=10.0, y=35.5, rot=90, height_mm=2.3, sch_x=78.74, sch_y=50.8,
            pads=[PadDef("1", -2.15, 0.0, 1.5, 2.2, "VBUS_FUSED"), PadDef("2", 2.15, 0.0, 1.5, 2.2, "GND")],
            body_w=4.6, body_h=3.6,
        ),
        Component(
            ref="U2", value="SY6280AAC", footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C20612", desc="Current-limited power distribution switch (reverse-block)",
            x=24.0, y=45.0, rot=0, height_mm=1.45, sch_x=96.52, sch_y=38.1,
            pads=sot23_5_pads(["5V_RAW", "GND", "ILIM_SET", "VBUS_FUSED", "VBUS_FUSED"]),
            body_w=3.0, body_h=2.8,
        ),
        Component(
            ref="R3", value="2.4k", footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C22959", desc="SY6280 current limit set resistor (~2.8A)",
            x=24.0, y=40.0, rot=0, height_mm=0.55, sch_x=96.52, sch_y=55.88,
            pads=smd_0603_pads("ILIM_SET", "GND"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="L1", value="4.7uH_3.5A", footprint="Inductor_SMD:L_4x4mm",
            lcsc="C408335", desc="4.7uH 3.5A shielded power filter inductor",
            x=32.5, y=45.0, rot=0, height_mm=2.0, sch_x=116.84, sch_y=38.1,
            pads=[PadDef("1", -1.6, 0.0, 1.3, 3.6, "5V_RAW"), PadDef("2", 1.6, 0.0, 1.3, 3.6, "5V_SYS")],
            body_w=4.0, body_h=4.0,
        ),
        Component(
            ref="C1", value="22uF_10V", footprint="Capacitor_SMD:C_0805_2012Metric",
            lcsc="C45783", desc="22uF 10V input bulk decoupling MLCC",
            x=32.5, y=51.5, rot=0, height_mm=1.35, sch_x=109.22, sch_y=50.8,
            pads=smd_0805_pads("5V_RAW", "GND"), body_w=2.0, body_h=1.25,
        ),
        Component(
            ref="C2", value="22uF_10V", footprint="Capacitor_SMD:C_0805_2012Metric",
            lcsc="C45783", desc="22uF 10V filtered 5V_SYS bulk MLCC",
            x=39.5, y=45.0, rot=90, height_mm=1.35, sch_x=127.0, sch_y=50.8,
            pads=smd_0805_pads("5V_SYS", "GND"), body_w=2.0, body_h=1.25,
        ),
        Component(
            ref="U1", value="AP2112K-3.3", footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C51118", desc="3.3V 600mA low-noise LDO for logic and BH1750",
            x=46.5, y=45.0, rot=0, height_mm=1.45, sch_x=147.32, sch_y=38.1,
            pads=sot23_5_pads(["5V_SYS", "GND", "5V_SYS", "NC_U1", "3V3"]),
            body_w=3.0, body_h=2.8,
        ),
        Component(
            ref="C7", value="4.7uF_10V", footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc="C19666", desc="LDO input decoupling capacitor",
            x=46.5, y=50.5, rot=0, height_mm=0.9, sch_x=139.7, sch_y=50.8,
            pads=smd_0603_pads("5V_SYS", "GND"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="C8", value="4.7uF_10V", footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc="C19666", desc="LDO 3.3V output capacitor",
            x=53.0, y=45.0, rot=90, height_mm=0.9, sch_x=157.48, sch_y=50.8,
            pads=smd_0603_pads("3V3", "GND"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="D2", value="LED_GREEN", footprint="LED_SMD:LED_0603_1608Metric",
            lcsc="C2297", desc="3.3V power status indicator LED",
            x=53.0, y=51.5, rot=0, height_mm=0.8, sch_x=170.18, sch_y=50.8,
            pads=smd_0603_pads("LED_A", "GND"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="R11", value="2.2k", footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C4190", desc="Power LED current-limit resistor",
            x=53.0, y=55.0, rot=0, height_mm=0.55, sch_x=170.18, sch_y=38.1,
            pads=smd_0603_pads("3V3", "LED_A"), body_w=1.6, body_h=0.8,
        ),
    ])

    # 3. 40-pin Host Interface Header (RPi Zero 2W / ESP32-S3/P4 low-profile SMD)
    host_nets = {
        1: "3V3", 2: "5V_SYS", 3: "I2C_SDA", 4: "5V_SYS", 5: "I2C_SCL", 6: "GND",
        9: "GND", 11: "SW_FAV", 12: "PWM_BL_IN", 13: "SW_NEXT", 14: "GND",
        17: "3V3", 20: "GND", 25: "GND", 30: "GND", 32: "AUDIO_IN", 34: "GND", 39: "GND",
    }
    components.append(
        Component(
            ref="J2", value="HOST_40P_LOWPROFILE", footprint="Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_SMD_LowProfile",
            lcsc="C2847463", desc="Low-profile 2x20 SMD header for RPi Zero 2W / ESP32 carrier",
            x=45.0, y=28.0, rot=0, height_mm=4.3, sch_x=110.0, sch_y=105.0,
            pads=header_2x20_pads(host_nets), body_w=51.0, body_h=5.2,
        )
    )

    # 4. BH1750 Ambient Light Sensor (on-board optional U3 + remote probe header J3 to rear aperture)
    components.extend([
        Component(
            ref="U3", value="BH1750FVI", footprint="Sensor_Optical:ROHM_WSOF6I",
            lcsc="C78960", desc="BH1750 I2C ambient light sensor (on-board option)",
            x=70.0, y=10.5, rot=0, height_mm=1.1, sch_x=195.58, sch_y=86.36,
            pads=bh1750_pads(), body_w=3.0, body_h=1.6,
        ),
        Component(
            ref="J3", value="JST_SH_4P_BH1750", footprint="Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
            lcsc="C160404", desc="Remote BH1750 ambient probe header (routes to rear window [77,50])",
            x=81.0, y=12.5, rot=90, height_mm=2.9, sch_x=220.98, sch_y=86.36,
            pads=jst_sh_pads(["3V3", "GND", "I2C_SDA", "I2C_SCL"]), body_w=6.0, body_h=4.3,
        ),
        Component(
            ref="R4", value="4.7k", footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C23162", desc="I2C SDA pull-up resistor",
            x=63.0, y=12.0, rot=0, height_mm=0.55, sch_x=180.34, sch_y=78.74,
            pads=smd_0603_pads("3V3", "I2C_SDA"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="R5", value="4.7k", footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C23162", desc="I2C SCL pull-up resistor",
            x=63.0, y=15.5, rot=0, height_mm=0.55, sch_x=180.34, sch_y=88.9,
            pads=smd_0603_pads("3V3", "I2C_SCL"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="C3", value="100nF", footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc="C14663", desc="BH1750 local 3.3V decoupling capacitor",
            x=70.0, y=15.5, rot=0, height_mm=0.8, sch_x=195.58, sch_y=101.6,
            pads=smd_0603_pads("3V3", "GND"), body_w=1.6, body_h=0.8,
        ),
    ])

    # 5. PWM Smooth Backlight Dimming Circuit (right mid zone)
    components.extend([
        Component(
            ref="Q1", value="AO3400A", footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C20917", desc="Low-Rds(on) N-MOSFET for 25kHz flicker-free PWM backlight dimming",
            x=74.0, y=28.0, rot=0, height_mm=1.15, sch_x=195.58, sch_y=132.08,
            pads=sot23_3_pads(["PWM_GATE", "GND", "BL_PWM_OUT"]), body_w=2.9, body_h=2.4,
        ),
        Component(
            ref="R6", value="100R", footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C22775", desc="MOSFET gate current-limiting resistor",
            x=66.0, y=35.5, rot=0, height_mm=0.55, sch_x=177.8, sch_y=132.08,
            pads=smd_0603_pads("PWM_BL_IN", "PWM_GATE"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="R7", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C25804", desc="Backlight fail-safe off gate pull-down",
            x=74.0, y=34.5, rot=0, height_mm=0.55, sch_x=187.96, sch_y=144.78,
            pads=smd_0603_pads("PWM_GATE", "GND"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="C9", value="100nF", footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc="C14663", desc="PWM slew-rate smoothing capacitor",
            x=79.5, y=34.5, rot=0, height_mm=0.8, sch_x=205.74, sch_y=144.78,
            pads=smd_0603_pads("BL_PWM_OUT", "GND"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="J4", value="JST_SH_4P_BL", footprint="Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
            lcsc="C160404", desc="Display backlight 5V + PWM dimming header",
            x=84.5, y=28.0, rot=90, height_mm=2.9, sch_x=220.98, sch_y=132.08,
            pads=jst_sh_pads(["5V_SYS", "BL_PWM_OUT", "3V3", "GND"]), body_w=6.0, body_h=4.3,
        ),
    ])

    # 6. 1W Class-D Chime Audio Amplifier (bottom-right zone)
    components.extend([
        Component(
            ref="U4", value="NS4150B", footprint="Package_SO:MSOP-8_3x3mm_P0.65mm",
            lcsc="C199473", desc="1W mono Class-D notification chime amplifier",
            x=64.0, y=46.5, rot=0, height_mm=1.1, sch_x=195.58, sch_y=172.72,
            pads=msop8_pads(["3V3", "GND", "AUD_AMP_IN", "GND", "SPK_P", "5V_SYS", "GND", "SPK_N"]),
            body_w=3.0, body_h=3.0,
        ),
        Component(
            ref="C10", value="1uF", footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc="C15849", desc="Audio AC coupling capacitor",
            x=58.5, y=41.0, rot=0, height_mm=0.8, sch_x=172.72, sch_y=172.72,
            pads=smd_0603_pads("AUDIO_IN", "AUD_RC"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="R8", value="20k", footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C4184", desc="Class-D amplifier gain-setting resistor (limits output to ~1W)",
            x=58.5, y=46.5, rot=0, height_mm=0.55, sch_x=182.88, sch_y=172.72,
            pads=smd_0603_pads("AUD_RC", "AUD_AMP_IN"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="C11", value="10uF_10V", footprint="Capacitor_SMD:C_0805_2012Metric",
            lcsc="C15850", desc="Audio amplifier 5V local decoupling capacitor",
            x=64.0, y=54.0, rot=0, height_mm=1.25, sch_x=195.58, sch_y=187.96,
            pads=smd_0805_pads("5V_SYS", "GND"), body_w=2.0, body_h=1.25,
        ),
        Component(
            ref="J5", value="JST_GH_2P_SPK", footprint="Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
            lcsc="C160402", desc="8-ohm 1W cavity speaker header",
            x=81.0, y=46.5, rot=90, height_mm=2.9, sch_x=220.98, sch_y=172.72,
            pads=jst_sh_pads(["SPK_P", "SPK_N"], pitch=1.25), body_w=4.5, body_h=4.2,
        ),
    ])

    # 7. Two Top-Edge Physical Tactile Buttons (Favorite & Next) + RC Debounce + External Breakout
    components.extend([
        Component(
            ref="SW1", value="SW_FAV_TACT", footprint="Button_Switch_SMD:SW_SPST_TS1185A_Side",
            lcsc="C318884", desc="Top physical Favorite / Heart Receipt tactile switch",
            x=30.0, y=3.5, rot=0, height_mm=2.5, sch_x=45.72, sch_y=142.24,
            pads=[PadDef("1", -2.2, 0.0, 1.1, 1.3, "SW_FAV"), PadDef("2", 2.2, 0.0, 1.1, 1.3, "GND")],
            body_w=4.5, body_h=2.8,
        ),
        Component(
            ref="SW2", value="SW_NEXT_TACT", footprint="Button_Switch_SMD:SW_SPST_TS1185A_Side",
            lcsc="C318884", desc="Top physical Next Photo tactile switch",
            x=58.0, y=3.5, rot=0, height_mm=2.5, sch_x=45.72, sch_y=167.64,
            pads=[PadDef("1", -2.2, 0.0, 1.1, 1.3, "SW_NEXT"), PadDef("2", 2.2, 0.0, 1.1, 1.3, "GND")],
            body_w=4.5, body_h=2.8,
        ),
        Component(
            ref="R9", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C25804", desc="SW_FAV pull-up resistor",
            x=26.0, y=10.0, rot=0, height_mm=0.55, sch_x=63.5, sch_y=137.16,
            pads=smd_0603_pads("3V3", "SW_FAV"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="C12", value="100nF", footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc="C14663", desc="SW_FAV hardware debounce capacitor",
            x=34.0, y=10.0, rot=0, height_mm=0.8, sch_x=63.5, sch_y=147.32,
            pads=smd_0603_pads("SW_FAV", "GND"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="R10", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C25804", desc="SW_NEXT pull-up resistor",
            x=54.0, y=10.0, rot=0, height_mm=0.55, sch_x=63.5, sch_y=162.56,
            pads=smd_0603_pads("3V3", "SW_NEXT"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="C13", value="100nF", footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc="C14663", desc="SW_NEXT hardware debounce capacitor",
            x=46.0, y=10.0, rot=0, height_mm=0.8, sch_x=63.5, sch_y=172.72,
            pads=smd_0603_pads("SW_NEXT", "GND"), body_w=1.6, body_h=0.8,
        ),
        Component(
            ref="J6", value="JST_SH_3P_BTN", footprint="Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal",
            lcsc="C160403", desc="External enclosure button harness header",
            x=45.0, y=55.5, rot=0, height_mm=2.9, sch_x=81.28, sch_y=154.94,
            pads=jst_sh_pads(["SW_FAV", "SW_NEXT", "GND"]), body_w=5.0, body_h=4.3,
        ),
    ])

    # Helper to look up pad world coordinates cleanly
    pad_xy: dict[tuple[str, str], tuple[float, float]] = {}
    for comp in components:
        for p, wx, wy, _, _ in comp.world_pads():
            pad_xy[(comp.ref, p.num)] = (wx, wy)

    # 8. Clean 2-layer Manhattan routing (0.6mm power, 0.25mm signals, B.Cu for crossings & GND pour)
    traces: list[Trace] = [
        # USB-C CC pull-downs
        Trace("USB_CC1", "F.Cu", 0.25, [pad_xy[("J1", "A5")], (19.4, 52.0), (14.2, 52.0), pad_xy[("R1", "1")]]),
        Trace("USB_CC2", "F.Cu", 0.25, [pad_xy[("J1", "B5")], (20.6, 52.0), (24.2, 52.0), pad_xy[("R2", "1")]]),
        # VBUS 5V_USB -> F1 -> D1 -> U2
        Trace("VBUS_5V", "F.Cu", 0.6, [pad_xy[("J1", "B4")], (21.9, 53.3), (18.1, 53.3), pad_xy[("J1", "A4")]]),
        Trace("VBUS_5V", "F.Cu", 0.6, [pad_xy[("J1", "A4")], (18.1, 53.3), (10.0, 53.3), (10.0, 47.1), pad_xy[("F1", "2")]]),
        Trace("VBUS_FUSED", "F.Cu", 0.6, [pad_xy[("F1", "1")], (10.0, 42.9), (10.0, 33.35), pad_xy[("D1", "1")]]),
        Trace("VBUS_FUSED", "B.Cu", 0.6, [(10.0, 42.9), (10.0, 45.5), (24.95, 45.5), pad_xy[("U2", "4")], pad_xy[("U2", "5")]]),
        # U2 ILIM & 5V_RAW -> L1 -> 5V_SYS
        Trace("ILIM_SET", "F.Cu", 0.25, [pad_xy[("U2", "3")], (27.5, 46.1), (27.5, 40.0), pad_xy[("R3", "1")]]),
        Trace("5V_RAW", "F.Cu", 0.6, [pad_xy[("U2", "1")], (23.05, 48.0), (30.9, 48.0), pad_xy[("L1", "1")]]),
        Trace("5V_RAW", "F.Cu", 0.5, [(30.9, 48.0), (31.5, 48.0), pad_xy[("C1", "1")]]),
        Trace("5V_SYS", "F.Cu", 0.6, [pad_xy[("L1", "2")], (34.1, 44.0), pad_xy[("C2", "1")]]),
        Trace("5V_SYS", "F.Cu", 0.6, [pad_xy[("C2", "1")], (45.55, 44.0), pad_xy[("U1", "1")]]),
        Trace("5V_SYS", "F.Cu", 0.4, [pad_xy[("U1", "1")], (45.55, 48.5), (47.45, 48.5), pad_xy[("U1", "3")]]),
        Trace("5V_SYS", "F.Cu", 0.4, [(45.55, 48.5), pad_xy[("C7", "1")]]),
        # 5V_SYS trunk on B.Cu to Host J2(2,4), Display BL J4(1), Audio U4(6) & C11
        Trace("5V_SYS", "B.Cu", 0.6, [(39.5, 44.0), (39.5, 36.0), (22.14, 36.0), (22.14, 26.4), pad_xy[("J2", "2")], pad_xy[("J2", "4")]]),
        Trace("5V_SYS", "B.Cu", 0.6, [(39.5, 36.0), (63.025, 36.0), (63.025, 44.5), pad_xy[("U4", "6")]]),
        Trace("5V_SYS", "B.Cu", 0.5, [(63.025, 44.5), (63.0, 54.0), pad_xy[("C11", "1")]]),
        Trace("5V_SYS", "B.Cu", 0.6, [(63.025, 36.0), (84.5, 36.0), (84.5, 26.5), pad_xy[("J4", "1")]]),
        # 3V3 rail from U1(5) -> C8 -> R11 -> Host J2 -> BH1750 -> Pull-ups -> U4(1)
        Trace("3V3", "F.Cu", 0.4, [pad_xy[("U1", "5")], (45.55, 42.5), (53.0, 42.5), pad_xy[("C8", "1")]]),
        Trace("3V3", "F.Cu", 0.3, [pad_xy[("C8", "1")], (50.5, 44.2), (50.5, 55.0), pad_xy[("R11", "1")]]),
        Trace("LED_A", "F.Cu", 0.25, [pad_xy[("R11", "2")], (55.5, 55.0), (55.5, 51.5), (52.2, 53.2), pad_xy[("D2", "1")]]),
        Trace("3V3", "B.Cu", 0.4, [(53.0, 42.5), (53.0, 21.0), (20.87, 21.0), pad_xy[("J2", "1")]]),
        Trace("3V3", "B.Cu", 0.35, [(41.19, 21.0), pad_xy[("J2", "17")]]),
        Trace("3V3", "B.Cu", 0.35, [(53.0, 21.0), (62.2, 21.0), (62.2, 15.5), pad_xy[("R5", "1")], pad_xy[("R4", "1")]]),
        Trace("3V3", "B.Cu", 0.35, [(62.2, 12.0), (69.1, 12.0), (69.1, 9.55), pad_xy[("U3", "1")], pad_xy[("U3", "5")]]),
        Trace("3V3", "B.Cu", 0.35, [(69.1, 12.0), (69.1, 15.5), pad_xy[("C3", "1")]]),
        Trace("3V3", "B.Cu", 0.35, [(69.1, 9.55), (81.0, 9.55), pad_xy[("J3", "1")]]),
        Trace("3V3", "B.Cu", 0.3, [(25.2, 21.0), (25.2, 10.0), pad_xy[("R9", "1")]]),
        Trace("3V3", "B.Cu", 0.3, [(53.2, 21.0), (53.2, 10.0), pad_xy[("R10", "1")]]),
        Trace("3V3", "B.Cu", 0.3, [(53.0, 42.5), (63.025, 42.5), (63.025, 48.5), pad_xy[("U4", "1")]]),
        Trace("3V3", "B.Cu", 0.3, [(81.0, 9.55), (87.5, 9.55), (87.5, 28.5), pad_xy[("J4", "3")]]),
        # I2C SDA / SCL
        Trace("I2C_SDA", "F.Cu", 0.25, [pad_xy[("J2", "3")], (23.41, 22.5), (63.8, 22.5), (63.8, 12.0), pad_xy[("R4", "2")]]),
        Trace("I2C_SDA", "F.Cu", 0.25, [pad_xy[("R4", "2")], (70.9, 12.0), pad_xy[("U3", "4")], (77.5, 11.45), (77.5, 13.0), pad_xy[("J3", "3")]]),
        Trace("I2C_SCL", "F.Cu", 0.25, [pad_xy[("J2", "5")], (25.95, 24.0), (63.8, 24.0), (63.8, 15.5), pad_xy[("R5", "2")]]),
        Trace("I2C_SCL", "F.Cu", 0.25, [pad_xy[("R5", "2")], (67.2, 15.5), (67.2, 11.45), pad_xy[("U3", "6")], (67.2, 14.0), (81.0, 14.0), pad_xy[("J3", "4")]]),
        # PWM Backlight Dimming
        Trace("PWM_BL_IN", "F.Cu", 0.25, [pad_xy[("J2", "12")], (33.57, 33.5), (65.2, 33.5), pad_xy[("R6", "1")]]),
        Trace("PWM_GATE", "F.Cu", 0.25, [pad_xy[("R6", "2")], (73.05, 35.5), pad_xy[("R7", "1")], pad_xy[("Q1", "1")]]),
        Trace("BL_PWM_OUT", "F.Cu", 0.35, [pad_xy[("Q1", "3")], (74.0, 26.95), (78.7, 26.95), (78.7, 34.5), pad_xy[("C9", "1")]]),
        Trace("BL_PWM_OUT", "F.Cu", 0.35, [(78.7, 26.95), (82.0, 26.95), (82.0, 27.5), pad_xy[("J4", "2")]]),
        # Audio 1W Chime Amplifier
        Trace("AUDIO_IN", "F.Cu", 0.25, [pad_xy[("J2", "32")], (58.97, 34.0), (57.7, 34.0), pad_xy[("C10", "1")]]),
        Trace("AUD_RC", "F.Cu", 0.25, [pad_xy[("C10", "2")], (59.3, 43.5), (57.7, 43.5), pad_xy[("R8", "1")]]),
        Trace("AUD_AMP_IN", "F.Cu", 0.25, [pad_xy[("R8", "2")], (64.325, 46.5), pad_xy[("U4", "3")]]),
        Trace("SPK_P", "F.Cu", 0.4, [pad_xy[("U4", "5")], (64.975, 45.2), (77.5, 45.2), (77.5, 45.875), pad_xy[("J5", "1")]]),
        Trace("SPK_N", "F.Cu", 0.4, [pad_xy[("U4", "8")], (63.025, 44.5), (67.5, 44.5), (67.5, 47.2), (77.5, 47.2), pad_xy[("J5", "2")]]),
        # Physical Buttons SW1 (FAV) & SW2 (NEXT)
        Trace("SW_FAV", "F.Cu", 0.25, [pad_xy[("SW1", "1")], (27.8, 10.0), pad_xy[("R9", "2")], (33.2, 10.0), pad_xy[("C12", "1")]]),
        Trace("SW_FAV", "F.Cu", 0.25, [pad_xy[("C12", "1")], (33.2, 18.0), (33.57, 18.0), pad_xy[("J2", "11")]]),
        Trace("SW_FAV", "B.Cu", 0.25, [(33.57, 29.6), (33.57, 55.5), (44.0, 55.5), pad_xy[("J6", "1")]]),
        Trace("SW_NEXT", "F.Cu", 0.25, [pad_xy[("SW2", "1")], (55.8, 10.0), pad_xy[("R10", "2")], (45.2, 10.0), pad_xy[("C13", "1")]]),
        Trace("SW_NEXT", "F.Cu", 0.25, [pad_xy[("C13", "1")], (36.11, 10.0), (36.11, 29.6), pad_xy[("J2", "13")]]),
        Trace("SW_NEXT", "B.Cu", 0.25, [(36.11, 29.6), (36.11, 53.5), (45.0, 53.5), pad_xy[("J6", "2")]]),
    ]

    # Stitching & layer-transition vias
    vias: list[Via] = [
        Via("VBUS_FUSED", 10.0, 42.9),
        Via("VBUS_FUSED", 24.95, 43.9),
        Via("5V_SYS", 39.5, 44.0),
        Via("5V_SYS", 22.14, 26.4),
        Via("5V_SYS", 63.025, 44.5),
        Via("5V_SYS", 84.5, 26.5),
        Via("3V3", 53.0, 42.5),
        Via("3V3", 20.87, 29.6),
        Via("3V3", 41.19, 29.6),
        Via("3V3", 62.2, 12.0),
        Via("3V3", 69.1, 9.55),
        Via("3V3", 81.0, 11.0),
        Via("3V3", 25.2, 10.0),
        Via("3V3", 53.2, 10.0),
        Via("3V3", 63.025, 48.5),
        Via("3V3", 84.5, 28.5),
        Via("SW_FAV", 33.57, 29.6),
        Via("SW_FAV", 44.0, 55.5),
        Via("SW_NEXT", 36.11, 29.6),
        Via("SW_NEXT", 45.0, 55.5),
        # Dedicated GND stitching vias around USB-C, LDO, Host, Audio, and corners
        Via("GND", 16.8, 54.4), Via("GND", 23.2, 54.4), Via("GND", 12.5, 35.5),
        Via("GND", 24.0, 47.5), Via("GND", 34.5, 51.5), Via("GND", 46.5, 47.5),
        Via("GND", 27.2, 26.4), Via("GND", 45.0, 26.4), Via("GND", 68.5, 26.4),
        Via("GND", 64.0, 48.5), Via("GND", 75.0, 31.0), Via("GND", 32.2, 3.5),
        Via("GND", 60.2, 3.5), Via("GND", 46.0, 55.5), Via("GND", 81.0, 12.0),
    ]

    net_set = {""}
    for c in components:
        for p in c.pads:
            net_set.add(p.net)
    nets = [""] + sorted(n for n in net_set if n)
    return board_w, board_h, components, traces, vias, nets


def write_kicad_pro() -> None:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.25},
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_track_width": 0.2,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.5,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "memoframe-carrier.kicad_pro", "version": 1},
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
                    "name": "Power_5V_3A",
                    "track_width": 0.6,
                    "via_diameter": 0.7,
                    "via_drill": 0.35,
                },
            ]
        },
        "schematic": {
            "legacy_lib_dir": "",
            "meta": {"version": 1},
        },
    }
    (KICAD_DIR / "memoframe-carrier.kicad_pro").write_text(
        json.dumps(pro, indent=2) + "\n", encoding="utf-8"
    )


def write_kicad_sch(components: list[Component]) -> None:
    lines: list[str] = [
        "(kicad_sch",
        "  (version 20231120)",
        '  (generator "memoframe-kicad-gen")',
        '  (generator_version "1.0.0")',
        f'  (uuid "{det_uuid("sch-root")}")',
        '  (paper "A3")',
        "  (title_block",
        '    (title "MemoFrame WiFi 90x60mm Expansion Carrier Board")',
        '    (date "2026-12-31")',
        '    (rev "1.0.0")',
        '    (company "Creative Guild Contributors (MIT License)")',
        '    (comment 1 "SELV 5V/3A max USB-C input with dual 5.1k CC pull-downs (no PD HV)")',
        '    (comment 2 "BH1750 ambient light + AO3400A PWM backlight + NS4150B 1W chime + 2x Tactile SW")',
        '    (comment 3 "Aligned to Phase 1 MECHANICAL_INTERFACE.json (82x52mm + 58x23mm RPi Zero 2W)")',
        "  )",
        "  (lib_symbols",
    ]

    # Emit one minimal generic lib_symbol per unique component pin count
    emitted_libs: set[str] = set()
    for comp in components:
        if not comp.in_bom:
            continue
        lib_id = f"MemoFrame:{comp.ref}_Sym"
        if lib_id in emitted_libs:
            continue
        emitted_libs.add(lib_id)
        n = len(comp.pads)
        half_h = max(2.54, ((n + 1) // 2) * 2.54)
        lines.extend([
            f'    (symbol "{lib_id}" (in_bom yes) (on_board yes)',
            '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Value" "{comp.value}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
            f'      (symbol "{comp.ref}_Sym_0_1"',
            f"        (rectangle (start -5.08 {half_h:.2f}) (end 5.08 {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))",
            "      )",
            f'      (symbol "{comp.ref}_Sym_1_1"',
        ])
        for i, p in enumerate(comp.pads):
            side = -1 if i % 2 == 0 else 1
            row = i // 2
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

    # Emit schematic symbol instances + net labels directly on every pin
    for comp in components:
        if not comp.in_bom:
            continue
        sx, sy = comp.sch_x, comp.sch_y
        n = len(comp.pads)
        half_h = max(2.54, ((n + 1) // 2) * 2.54)
        lines.extend([
            f'  (symbol (lib_id "MemoFrame:{comp.ref}_Sym") (at {sx:.2f} {sy:.2f} 0) (unit 1)',
            "    (in_bom yes) (on_board yes) (dnp no)",
            f'    (uuid "{det_uuid("sch-sym-" + comp.ref)}")',
            f'    (property "Reference" "{comp.ref}" (at {sx:.2f} {sy - half_h - 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{comp.value}" (at {sx:.2f} {sy + half_h + 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{comp.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "LCSC" "{comp.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "Height_mm" "{comp.height_mm:.2f}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        ])
        for p in comp.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"sch-pin-{comp.ref}-{p.num}")}"))')
        lines.append("  )")

        # Attach wire stub + global net label for every connected pin
        for i, p in enumerate(comp.pads):
            if not p.net or p.net.startswith("NC_"):
                continue
            side = -1 if i % 2 == 0 else 1
            row = i // 2
            py = round(sy - (half_h - 2.54 - row * 2.54), 2)
            px = round(sx + (-7.62 if side == -1 else 7.62), 2)
            wx = round(px + (-2.54 if side == -1 else 2.54), 2)
            lbl_ang = 180 if side == -1 else 0
            lines.append(
                f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{det_uuid(f"wire-{comp.ref}-{p.num}")}"))'
            )
            lines.append(
                f'  (global_label "{p.net}" (shape passive) (at {wx:.2f} {py:.2f} {lbl_ang}) '
                f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"glbl-{comp.ref}-{p.num}")}"))'
            )

    lines.append(")")
    (KICAD_DIR / "memoframe-carrier.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(
    board_w: float,
    board_h: float,
    components: list[Component],
    traces: list[Trace],
    vias: list[Via],
    nets: list[str],
) -> None:
    net_id = {name: i for i, name in enumerate(nets)}
    lines: list[str] = [
        "(kicad_pcb",
        "  (version 20240108)",
        '  (generator "memoframe-kicad-gen")',
        '  (generator_version "1.0.0")',
        "  (general",
        "    (thickness 1.2)",
        "    (legacy_teardrops no)",
        "  )",
        '  (paper "A4")',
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
        "    (allow_soldermask_bridges_in_footprints no)",
        "    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000))",
        "  )",
    ]

    for i, name in enumerate(nets):
        lines.append(f'  (net {i} "{name}")')

    # Board outline: 90.0 x 60.0 mm rectangle on Edge.Cuts
    edges = [
        ((0.0, 0.0), (board_w, 0.0)),
        ((board_w, 0.0), (board_w, board_h)),
        ((board_w, board_h), (0.0, board_h)),
        ((0.0, board_h), (0.0, 0.0)),
    ]
    for idx, ((x1, y1), (x2, y2)) in enumerate(edges):
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-{idx}")}"))'
        )

    # Silkscreen board title & safety notice
    lines.extend([
        f'  (gr_text "MemoFrame WiFi Carrier v1.0 (MIT)" (at 45.0 19.0 0) (layer "F.SilkS") (uuid "{det_uuid("silk-1")}") (effects (font (size 1.4 1.4) (thickness 0.2))))',
        f'  (gr_text "5V/3A SELV ONLY - MAX TOP H=5.5mm" (at 45.0 38.0 0) (layer "F.SilkS") (uuid "{det_uuid("silk-2")}") (effects (font (size 1.1 1.1) (thickness 0.18))))',
        f'  (gr_text "SW1:FAV" (at 30.0 7.2 0) (layer "F.SilkS") (uuid "{det_uuid("silk-3")}") (effects (font (size 1.0 1.0) (thickness 0.15))))',
        f'  (gr_text "SW2:NEXT" (at 58.0 7.2 0) (layer "F.SilkS") (uuid "{det_uuid("silk-4")}") (effects (font (size 1.0 1.0) (thickness 0.15))))',
        f'  (gr_text "BH1750 I2C" (at 78.5 7.5 0) (layer "F.SilkS") (uuid "{det_uuid("silk-5")}") (effects (font (size 0.9 0.9) (thickness 0.15))))',
        f'  (gr_text "1W SPK" (at 81.0 52.0 0) (layer "F.SilkS") (uuid "{det_uuid("silk-6")}") (effects (font (size 0.9 0.9) (thickness 0.15))))',
    ])

    # Footprints
    for comp in components:
        lines.extend([
            f'  (footprint "{comp.footprint}" (layer "F.Cu")',
            f'    (uuid "{det_uuid("fp-" + comp.ref)}")',
            f"    (at {comp.x:.3f} {comp.y:.3f} {comp.rot:.1f})",
            f'    (property "Reference" "{comp.ref}" (at 0 {-comp.body_h / 2 - 1.2:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid("fpref-" + comp.ref)}") (effects (font (size 0.9 0.9) (thickness 0.15))))',
            f'    (property "Value" "{comp.value}" (at 0 {comp.body_h / 2 + 1.2:.2f} 0) (layer "F.Fab") (uuid "{det_uuid("fpval-" + comp.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "Height_mm" "{comp.height_mm:.2f}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{det_uuid("fph-" + comp.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        ])
        bw, bh = comp.body_w / 2.0, comp.body_h / 2.0
        lines.append(
            f'    (fp_rect (start {-bw:.2f} {-bh:.2f}) (end {bw:.2f} {bh:.2f}) '
            f'(stroke (width 0.12) (type solid)) (fill none) (layer "F.Fab") (uuid "{det_uuid("fpbox-" + comp.ref)}"))'
        )
        for p in comp.pads:
            nid = net_id.get(p.net, 0)
            if p.pad_type == "np_thru_hole":
                lines.append(
                    f'    (pad "" np_thru_hole circle (at {p.dx:.3f} {p.dy:.3f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") '
                    f'(uuid "{det_uuid(f"pad-{comp.ref}-{p.num}")}"))'
                )
            else:
                net_expr = f'(net {nid} "{p.net}")' if p.net else ""
                lines.append(
                    f'    (pad "{p.num}" smd {p.shape} (at {p.dx:.3f} {p.dy:.3f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (layers "F.Cu" "F.Paste" "F.Mask") '
                    f'(roundrect_rratio 0.15) {net_expr} '
                    f'(uuid "{det_uuid(f"pad-{comp.ref}-{p.num}")}"))'
                )
        lines.append("  )")

    # Copper traces
    seg_idx = 0
    for tr in traces:
        nid = net_id[tr.net]
        for (x1, y1), (x2, y2) in zip(tr.points, tr.points[1:], strict=False):
            if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
                continue
            lines.append(
                f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
                f'(width {tr.width:.3f}) (layer "{tr.layer}") (net {nid}) '
                f'(uuid "{det_uuid(f"seg-{seg_idx}")}"))'
            )
            seg_idx += 1

    # Vias
    for idx, v in enumerate(vias):
        nid = net_id[v.net]
        lines.append(
            f'  (via (at {v.x:.3f} {v.y:.3f}) (size {v.size:.3f}) (drill {v.drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(f"via-{idx}")}"))'
        )

    # Bottom GND copper pour zone (0.5mm pullback from board edge)
    gnd_id = net_id["GND"]
    lines.extend([
        f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{det_uuid("zone-gnd")}")',
        "    (hatch edge 0.5)",
        "    (connect_pads (clearance 0.25))",
        "    (min_thickness 0.2)",
        "    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.35))",
        "    (polygon (pts",
        f"      (xy 0.500 0.500) (xy {board_w - 0.5:.3f} 0.500) (xy {board_w - 0.5:.3f} {board_h - 0.5:.3f}) (xy 0.500 {board_h - 0.5:.3f})",
        "    ))",
        "  )",
        ")",
    ])
    (KICAD_DIR / "memoframe-carrier.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _gcoord(val_mm: float) -> int:
    # Gerber 4.6 mm format (value * 1_000_000)
    return round(val_mm * 1_000_000)


def write_gerbers(
    board_w: float,
    board_h: float,
    components: list[Component],
    traces: list[Trace],
    vias: list[Via],
) -> None:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)

    def header(layer_title: str) -> list[str]:
        return [
            f"G04 MemoFrame WiFi 90x60mm Carrier v1.0 - {layer_title}*",
            "G04 MIT License - Creative Guild Contributors*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # Helper: flip Y so Gerber uses standard bottom-left origin (+Y up)
    def gy(y: float) -> float:
        return round(board_h - y, 4)

    # 1. Edge_Cuts.gm1
    edge = header("Edge.Cuts") + [
        "%ADD10C,0.100000*%",
        "D10*",
        f"X{_gcoord(0)}Y{_gcoord(0)}D02*",
        f"X{_gcoord(board_w)}Y{_gcoord(0)}D01*",
        f"X{_gcoord(board_w)}Y{_gcoord(board_h)}D01*",
        f"X{_gcoord(0)}Y{_gcoord(board_h)}D01*",
        f"X{_gcoord(0)}Y{_gcoord(0)}D01*",
        "M02*",
    ]
    (GERBER_DIR / "memoframe-carrier-Edge_Cuts.gm1").write_text("\n".join(edge) + "\n", encoding="utf-8")

    # Collect unique aperture sizes for copper & mask
    def emit_copper_layer(filename: str, layer_name: str, include_smd: bool) -> None:
        apertures: dict[tuple[str, float, float], int] = {}
        next_d = 10

        def get_ap(kind: str, w: float, h: float = 0.0) -> int:
            nonlocal next_d
            key = (kind, round(w, 4), round(h, 4))
            if key not in apertures:
                apertures[key] = next_d
                next_d += 1
            return apertures[key]

        ops: list[str] = []
        if include_smd:
            for c in components:
                for p, wx, wy, pw, ph in c.world_pads():
                    if p.pad_type != "smd":
                        continue
                    d = get_ap("R", pw, ph)
                    ops.append(f"D{d}*")
                    ops.append(f"X{_gcoord(wx)}Y{_gcoord(gy(wy))}D03*")
        for v in vias:
            d = get_ap("C", v.size)
            ops.append(f"D{d}*")
            ops.append(f"X{_gcoord(v.x)}Y{_gcoord(gy(v.y))}D03*")
        for tr in traces:
            if tr.layer != layer_name:
                continue
            d = get_ap("C", tr.width)
            ops.append(f"D{d}*")
            for idx, (x, y) in enumerate(tr.points):
                cmd = "D02" if idx == 0 else "D01"
                ops.append(f"X{_gcoord(x)}Y{_gcoord(gy(y))}{cmd}*")

        out = header(layer_name)
        for (kind, w, h), dcode in apertures.items():
            if kind == "C":
                out.append(f"%ADD{dcode}C,{w:.6f}*%")
            else:
                out.append(f"%ADD{dcode}R,{w:.6f}X{h:.6f}*%")
        out.extend(ops)
        out.append("M02*")
        (GERBER_DIR / filename).write_text("\n".join(out) + "\n", encoding="utf-8")

    emit_copper_layer("memoframe-carrier-F_Cu.gtl", "F.Cu", include_smd=True)
    emit_copper_layer("memoframe-carrier-B_Cu.gbl", "B.Cu", include_smd=False)

    # Solder masks (expanded by 0.1mm over SMD pads)
    def emit_mask(filename: str, include_smd: bool) -> None:
        apertures: dict[tuple[float, float], int] = {}
        next_d = 10
        ops: list[str] = []
        if include_smd:
            for c in components:
                for p, wx, wy, pw, ph in c.world_pads():
                    if p.pad_type != "smd":
                        continue
                    key = (round(pw + 0.1, 4), round(ph + 0.1, 4))
                    if key not in apertures:
                        apertures[key] = next_d
                        next_d += 1
                    ops.append(f"D{apertures[key]}*")
                    ops.append(f"X{_gcoord(wx)}Y{_gcoord(gy(wy))}D03*")
        out = header(filename)
        for (w, h), dcode in apertures.items():
            out.append(f"%ADD{dcode}R,{w:.6f}X{h:.6f}*%")
        out.extend(ops)
        out.append("M02*")
        (GERBER_DIR / filename).write_text("\n".join(out) + "\n", encoding="utf-8")

    emit_mask("memoframe-carrier-F_Mask.gts", include_smd=True)
    emit_mask("memoframe-carrier-B_Mask.gbs", include_smd=False)

    # Silkscreens (component courtyard outlines)
    silk = header("F.SilkS") + ["%ADD10C,0.120000*%", "D10*"]
    for c in components:
        if not c.in_bom:
            continue
        x1, x2 = c.x - c.body_w / 2.0, c.x + c.body_w / 2.0
        y1, y2 = gy(c.y + c.body_h / 2.0), gy(c.y - c.body_h / 2.0)
        silk.extend([
            f"X{_gcoord(x1)}Y{_gcoord(y1)}D02*",
            f"X{_gcoord(x2)}Y{_gcoord(y1)}D01*",
            f"X{_gcoord(x2)}Y{_gcoord(y2)}D01*",
            f"X{_gcoord(x1)}Y{_gcoord(y2)}D01*",
            f"X{_gcoord(x1)}Y{_gcoord(y1)}D01*",
        ])
    silk.append("M02*")
    (GERBER_DIR / "memoframe-carrier-F_Silkscreen.gto").write_text("\n".join(silk) + "\n", encoding="utf-8")

    bsilk = header("B.SilkS") + ["%ADD10C,0.150000*%", "D10*", "M02*"]
    (GERBER_DIR / "memoframe-carrier-B_Silkscreen.gbo").write_text("\n".join(bsilk) + "\n", encoding="utf-8")

    # Excellon PTH (vias) & NPTH (mounting holes)
    pth = ["M48", "; MemoFrame WiFi PTH Drill (Vias)", "METRIC,TZ", "T1C0.300", "%", "T1"]
    for v in vias:
        pth.append(f"X{v.x:.3f}Y{gy(v.y):.3f}")
    pth.append("M30")
    (GERBER_DIR / "memoframe-carrier-PTH.drl").write_text("\n".join(pth) + "\n", encoding="utf-8")

    npth = ["M48", "; MemoFrame WiFi NPTH Drill (M2.5 Mounting Holes)", "METRIC,TZ", "T1C2.840", "%", "T1"]
    for c in components:
        for p, wx, wy, _, _ in c.world_pads():
            if p.pad_type == "np_thru_hole":
                npth.append(f"X{wx:.3f}Y{gy(wy):.3f}")
    npth.append("M30")
    (GERBER_DIR / "memoframe-carrier-NPTH.drl").write_text("\n".join(npth) + "\n", encoding="utf-8")

    # Zip archive ready for JLCPCB upload
    zip_path = MFG_DIR / "memoframe-carrier-gerber.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(GERBER_DIR.iterdir()):
            if f.is_file():
                zf.write(f, arcname=f.name)


def write_jlc_bom_cpl(board_h: float, components: list[Component]) -> None:
    MFG_DIR.mkdir(parents=True, exist_ok=True)
    # Grouped BOM per JLCPCB format
    groups: dict[tuple[str, str, str], list[str]] = {}
    for c in components:
        if not c.in_bom:
            continue
        key = (c.value, c.footprint, c.lcsc)
        groups.setdefault(key, []).append(c.ref)

    with (MFG_DIR / "jlc-bom.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity", "Max Height (mm)"])
        height_map = {(c.value, c.footprint, c.lcsc): c.height_mm for c in components if c.in_bom}
        for (val, fp, lcsc), refs in sorted(groups.items(), key=lambda item: item[1][0]):
            w.writerow([val, ",".join(refs), fp, lcsc, len(refs), f"{height_map[(val, fp, lcsc)]:.2f}"])

    # JLCPCB Pick & Place CPL (origin bottom-left, +Y up)
    with (MFG_DIR / "jlc-cpl.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in components:
            if not c.in_bom:
                continue
            mid_y = round(board_h - c.y, 3)
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{mid_y:.3f}mm", c.layer, f"{c.rot:.1f}"])


def write_pcb_svg(
    board_w: float,
    board_h: float,
    components: list[Component],
    traces: list[Trace],
    vias: list[Via],
) -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    scale = 10.0  # 10 px per mm -> 900x600 board inside 1060x760 canvas
    pad = 80.0
    w_px = board_w * scale + pad * 2
    h_px = board_h * scale + pad * 2

    def render_side(side: str, out_path: Path) -> None:
        is_top = side == "top"
        bg_pcb = "#164A37" if is_top else "#113A2B"
        cu_color = "#D99B26" if is_top else "#4B86B4"
        alt_cu = "#3C6E96" if is_top else "#A8741E"

        def tx(x: float) -> float:
            return pad + (x if is_top else (board_w - x)) * scale

        def ty(y: float) -> float:
            return pad + y * scale

        s = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_px:.0f}" height="{h_px:.0f}" viewBox="0 0 {w_px:.0f} {h_px:.0f}">',
            '  <rect width="100%" height="100%" fill="#F6F3EC"/>',
            f'  <text x="{pad:.0f}" y="38" font-family="Inter,system-ui,sans-serif" font-size="22" font-weight="700" fill="#1F2933">MemoFrame WiFi · 90 × 60 mm Expansion Carrier Board ({ "Top (F.Cu)" if is_top else "Bottom (B.Cu GND Pour)" })</text>',
            f'  <text x="{pad:.0f}" y="62" font-family="monospace" font-size="13" fill="#52606D">Aligned to Phase 1 MECHANICAL_INTERFACE.json | 82×52 mm Carrier + 58×23 mm RPi Zero 2W | SELV 5V/3A | Max H ≤ 5.5 mm | MIT</text>',
            f'  <rect x="{pad:.1f}" y="{pad:.1f}" width="{board_w * scale:.1f}" height="{board_h * scale:.1f}" rx="18" fill="{bg_pcb}" stroke="#D4AF37" stroke-width="2.5"/>',
        ]
        # Dimension annotations
        s.append(f'  <line x1="{pad:.1f}" y1="{pad + board_h * scale + 28:.1f}" x2="{pad + board_w * scale:.1f}" y2="{pad + board_h * scale + 28:.1f}" stroke="#3E4C59" stroke-width="1.5"/>')
        s.append(f'  <text x="{pad + board_w * scale / 2:.1f}" y="{pad + board_h * scale + 48:.1f}" text-anchor="middle" font-family="monospace" font-size="14" fill="#1F2933">90.00 mm (Outer M2.5 Pitch: 82.00 mm | RPi Pitch: 58.00 mm)</text>')
        s.append(f'  <line x1="{pad + board_w * scale + 26:.1f}" y1="{pad:.1f}" x2="{pad + board_w * scale + 26:.1f}" y2="{pad + board_h * scale:.1f}" stroke="#3E4C59" stroke-width="1.5"/>')
        s.append(f'  <text x="{pad + board_w * scale + 44:.1f}" y="{pad + board_h * scale / 2:.1f}" text-anchor="middle" font-family="monospace" font-size="14" fill="#1F2933" transform="rotate(90 {pad + board_w * scale + 44:.1f} {pad + board_h * scale / 2:.1f})">60.00 mm (52.00 / 23.00 mm)</text>')

        # Traces (other layer faint, active layer bright)
        for tr in traces:
            active = (tr.layer == "F.Cu" and is_top) or (tr.layer == "B.Cu" and not is_top)
            pts = " ".join(f"{tx(x):.1f},{ty(y):.1f}" for x, y in tr.points)
            col = cu_color if active else alt_cu
            op = "0.92" if active else "0.28"
            s.append(f'  <polyline points="{pts}" fill="none" stroke="{col}" stroke-opacity="{op}" stroke-width="{max(2.0, tr.width * scale):.1f}" stroke-linecap="round" stroke-linejoin="round"/>')

        # Vias
        for v in vias:
            s.append(f'  <circle cx="{tx(v.x):.1f}" cy="{ty(v.y):.1f}" r="{v.size * scale / 2:.1f}" fill="#D4AF37"/>')
            s.append(f'  <circle cx="{tx(v.x):.1f}" cy="{ty(v.y):.1f}" r="{v.drill * scale / 2:.1f}" fill="#0F172A"/>')

        # Components & holes
        for c in components:
            if not c.in_bom:
                # Mounting hole with M2.5 keepout ring
                s.append(f'  <circle cx="{tx(c.x):.1f}" cy="{ty(c.y):.1f}" r="{2.8 * scale:.1f}" fill="none" stroke="#CBD2D9" stroke-dasharray="4 3" stroke-width="1.2"/>')
                s.append(f'  <circle cx="{tx(c.x):.1f}" cy="{ty(c.y):.1f}" r="{1.42 * scale:.1f}" fill="#F6F3EC" stroke="#D4AF37" stroke-width="2"/>')
                s.append(f'  <text x="{tx(c.x):.1f}" y="{ty(c.y) - 18:.1f}" text-anchor="middle" font-family="monospace" font-size="10" fill="#E4E7EB">{c.ref}</text>')
                continue
            if not is_top:
                continue
            bw, bh = c.body_w * scale, c.body_h * scale
            s.append(f'  <rect x="{tx(c.x) - bw / 2:.1f}" y="{ty(c.y) - bh / 2:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2.5" fill="#1F2933" fill-opacity="0.88" stroke="#E2E8F0" stroke-width="1.1"/>')
            for p, wx, wy, pw, ph in c.world_pads():
                s.append(f'  <rect x="{tx(wx) - pw * scale / 2:.1f}" y="{ty(wy) - ph * scale / 2:.1f}" width="{pw * scale:.1f}" height="{ph * scale:.1f}" rx="1.2" fill="#E6B84C"/>')
            s.append(f'  <text x="{tx(c.x):.1f}" y="{ty(c.y) - bh / 2 - 4:.1f}" text-anchor="middle" font-family="monospace" font-size="10" font-weight="600" fill="#FFFFFF">{c.ref}</text>')

        if not is_top:
            s.append(f'  <text x="{pad + board_w * scale / 2:.1f}" y="{pad + board_h * scale / 2:.1f}" text-anchor="middle" font-family="Inter,system-ui,sans-serif" font-size="20" font-weight="600" fill="#A7F3D0" fill-opacity="0.55">SOLID GND COPPER POUR · SINGLE-SIDED SMD (BACK HEIGHT = 0.0 mm ≤ 1.5 mm)</text>')

        s.append("</svg>")
        out_path.write_text("\n".join(s) + "\n", encoding="utf-8")

    render_side("top", RENDER_DIR / "pcb-top.svg")
    render_side("bottom", RENDER_DIR / "pcb-bottom.svg")


def main() -> None:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    MFG_DIR.mkdir(parents=True, exist_ok=True)
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    RENDER_DIR.mkdir(parents=True, exist_ok=True)

    board_w, board_h, components, traces, vias, nets = build_design(mech)
    write_kicad_pro()
    write_kicad_sch(components)
    write_kicad_pcb(board_w, board_h, components, traces, vias, nets)
    write_gerbers(board_w, board_h, components, traces, vias)
    write_jlc_bom_cpl(board_h, components)
    write_pcb_svg(board_w, board_h, components, traces, vias)

    bom_count = sum(1 for c in components if c.in_bom)
    hole_count = sum(1 for c in components if not c.in_bom)
    print(
        json.dumps(
            {
                "ok": True,
                "board_mm": [board_w, board_h],
                "components": bom_count,
                "mounting_holes": hole_count,
                "nets": len(nets) - 1,
                "traces": len(traces),
                "vias": len(vias),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
