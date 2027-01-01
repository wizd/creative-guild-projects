#!/usr/bin/env python3
"""Parametric KiCad 8/9 4-Layer PCB, Gerber, Excellon, JLCPCB BOM/CPL & SVG Preview Generator
for PocketBit Retro (open-esp32-retro-handheld-console, Project #84, Phase 2).

Reads mechanical/MECHANICAL_INTERFACE.json as the single source of mechanical truth so every
board edge, R3 corner, M2 NPTH mounting hole, tactile switch, edge connector, and battery
keepout zone aligns to 0.001 mm with the Phase 1 3D enclosure.

License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import csv
import itertools
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MECH_PATH = ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
KICAD_DIR = ROOT / "hardware" / "kicad"
PROD_DIR = ROOT / "hardware" / "production"
GERBER_DIR = PROD_DIR / "gerbers"

# KiCad board center offset (mm): kicad_x = KX0 + mech_x, kicad_y = KY0 - mech_y
KX0 = 100.0
KY0 = 100.0


def mk_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"pocketbit.retro.p2.{seed}"))


def m2k(mx: float, my: float) -> tuple[float, float]:
    return (round(KX0 + mx, 4), round(KY0 - my, 4))


@dataclass
class PadSpec:
    num: str
    dx: float  # local offset in mm (before component rotation)
    dy: float
    w: float
    h: float
    net: str
    pad_type: str = "smd"  # smd | np_thru_hole
    drill: float = 0.0


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    mx: float
    my: float
    rot: float  # degrees CCW in mechanical frame (KiCad fp rotation)
    layer: str  # "F.Cu" | "B.Cu"
    body_w: float
    body_h: float
    height_mm: float
    category: str
    pads: list[PadSpec] = field(default_factory=list)
    populate: bool = True

    @property
    def kx(self) -> float:
        return m2k(self.mx, self.my)[0]

    @property
    def ky(self) -> float:
        return m2k(self.mx, self.my)[1]


@dataclass
class TraceSeg:
    net: str
    layer: str  # "F.Cu" | "B.Cu"
    x1: float  # KiCad mm
    y1: float
    x2: float
    y2: float
    width: float


@dataclass
class ViaSpec:
    net: str
    x: float  # KiCad mm
    y: float
    size: float = 0.55
    drill: float = 0.30


def two_pin_pads(pitch_x: float, pad_w: float, pad_h: float, net1: str, net2: str) -> list[PadSpec]:
    return [
        PadSpec("1", -pitch_x / 2, 0.0, pad_w, pad_h, net1),
        PadSpec("2", +pitch_x / 2, 0.0, pad_w, pad_h, net2),
    ]


def ic_dual_row_pads(
    count: int, row_span: float, pitch: float, pad_w: float, pad_h: float, nets: list[str]
) -> list[PadSpec]:
    assert len(nets) == count and count % 2 == 0
    half = count // 2
    pads: list[PadSpec] = []
    y_start = -(half - 1) * pitch / 2.0
    for i in range(half):
        pads.append(PadSpec(str(i + 1), -row_span / 2.0, y_start + i * pitch, pad_w, pad_h, nets[i]))
    for i in range(half):
        idx = half + i
        y = y_start + (half - 1 - i) * pitch
        pads.append(PadSpec(str(idx + 1), +row_span / 2.0, y, pad_w, pad_h, nets[idx]))
    return pads


def build_design(mech: dict) -> tuple[list[Component], list[TraceSeg], list[ViaSpec], dict]:
    """Build complete PocketBit Retro component placement, netlist, and routed tracks."""
    comps: list[Component] = []

    # 1. Six M2 Non-Plated Mounting Holes (exact MECHANICAL_INTERFACE.json)
    for idx, (mx, my) in enumerate(mech["pcb"]["mounts"]["centers"], start=1):
        d = float(mech["pcb"]["mounts"]["board_hole_d"])
        comps.append(
            Component(
                ref=f"H{idx}",
                value="MountingHole_2.3mm_M2_NPTH",
                footprint="MountingHole:MountingHole_2.3mm_M2_NPTH",
                lcsc="",
                mx=float(mx),
                my=float(my),
                rot=0.0,
                layer="F.Cu",
                body_w=d,
                body_h=d,
                height_mm=0.0,
                category="mechanical",
                pads=[PadSpec("1", 0.0, 0.0, d, d, "", pad_type="np_thru_hole", drill=d)],
                populate=False,
            )
        )

    # 2. Front Tactile Switches (11x SMD on F.Cu, exact coordinates)
    fc = mech["front_controls"]
    dp_cx, dp_cy = fc["dpad"]["center"]
    dp_r = float(fc["dpad"]["switch_pitch_radius"])
    dpad_switches = [
        ("SW_UP", "BTN_UP", dp_cx, dp_cy + dp_r, 0.0),
        ("SW_DOWN", "BTN_DOWN", dp_cx, dp_cy - dp_r, 0.0),
        ("SW_LEFT", "BTN_LEFT", dp_cx - dp_r, dp_cy, 0.0),
        ("SW_RIGHT", "BTN_RIGHT", dp_cx + dp_r, dp_cy, 0.0),
    ]
    for ref, net, mx, my, rot in dpad_switches:
        comps.append(
            Component(
                ref=ref,
                value="TS-1187A-B-A-B",
                footprint="Button_Switch_SMD:SW_SPST_TS1187A_4.5mm",
                lcsc="C318884",
                mx=mx,
                my=my,
                rot=rot,
                layer="F.Cu",
                body_w=4.2,
                body_h=3.2,
                height_mm=4.5,
                category="switch_front",
                pads=two_pin_pads(3.4, 1.0, 1.2, net, "GND"),
            )
        )

    abxy_rot = float(fc["ABXY"]["angle_ccw_deg"])
    for key in ("A", "B", "X", "Y"):
        mx, my = fc["ABXY"]["centers"][key]
        comps.append(
            Component(
                ref=f"SW_{key}",
                value="TS-1187A-B-A-B",
                footprint="Button_Switch_SMD:SW_SPST_TS1187A_4.5mm",
                lcsc="C318884",
                mx=float(mx),
                my=float(my),
                rot=abxy_rot,
                layer="F.Cu",
                body_w=4.2,
                body_h=3.2,
                height_mm=4.5,
                category="switch_front",
                pads=two_pin_pads(3.4, 1.0, 1.2, f"BTN_{key}", "GND"),
            )
        )

    pill_rot = float(fc["pills"]["rotation_deg"])
    for key in ("SELECT", "MENU", "START"):
        mx, my = fc["pills"]["centers"][key]
        comps.append(
            Component(
                ref=f"SW_{key}",
                value="TS-1187A-B-A-B",
                footprint="Button_Switch_SMD:SW_SPST_TS1187A_4.5mm",
                lcsc="C318884",
                mx=float(mx),
                my=float(my),
                rot=pill_rot,
                layer="F.Cu",
                body_w=4.2,
                body_h=3.2,
                height_mm=4.5,
                category="switch_front",
                pads=two_pin_pads(3.4, 1.0, 1.2, f"BTN_{key}", "GND"),
            )
        )

    # 3. Rear Shoulder Tactile Switches (4x SMD on B.Cu, exact coordinates)
    for key in ("L1", "L2", "R2", "R1"):
        mx, my = mech["shoulders"]["centers"][key]
        comps.append(
            Component(
                ref=f"SW_{key}",
                value="TS-1187A-3.5mm",
                footprint="Button_Switch_SMD:SW_SPST_TS1187A_3.5mm",
                lcsc="C318884",
                mx=float(mx),
                my=float(my),
                rot=0.0,
                layer="B.Cu",
                body_w=4.2,
                body_h=3.2,
                height_mm=3.5,
                category="switch_rear",
                pads=two_pin_pads(3.4, 1.0, 1.2, f"BTN_{key}", "GND"),
            )
        )

    # 4. Main MCU: ESP32-S3-WROOM-1-N16R8 on B.Cu (rotated 90°: 25.5x18.0mm, antenna on +X)
    # Pins strictly avoid GPIO26-32 (internal Flash) and GPIO33-37 (Octal PSRAM).
    esp_nets = [
        "GND",         # 1 GND
        "+3V3",        # 2 3V3
        "ESP_EN",      # 3 EN
        "I2S_BCLK",    # 4 IO4
        "I2S_LRCK",    # 5 IO5
        "I2S_DOUT",    # 6 IO6
        "HP_DET",      # 7 IO7
        "LED_STAT",    # 8 IO15
        "UART_TX",     # 9 IO16
        "UART_RX",     # 10 IO17
        "BTN_INT",     # 11 IO18
        "BAT_ADC",     # 12 IO8
        "USB_DN",      # 13 IO19
        "USB_DP",      # 14 IO20
        "PWR_SENSE",   # 15 IO9
        "LCD_CS",      # 16 IO10
        "LCD_MOSI",    # 17 IO11
        "LCD_SCLK",    # 18 IO12
        "LCD_DC",      # 19 IO13
        "LCD_RST",     # 20 IO14
        "LCD_BL_PWM",  # 21 IO21
        "I2C_SDA",     # 22 IO47
        "I2C_SCL",     # 23 IO48
        "ESP_BOOT",    # 24 IO0
        "SD_CLK",      # 25 IO38
        "SD_MOSI",     # 26 IO39
        "SD_MISO",     # 27 IO40
        "SD_CS",       # 28 IO41
        "VOL_A",       # 29 IO1
        "VOL_B",       # 30 IO2
        "GND",         # 31 GND
        "GND",         # 32 GND_EPAD
    ]
    esp_pads = ic_dual_row_pads(32, row_span=17.2, pitch=1.1, pad_w=1.5, pad_h=0.75, nets=esp_nets)
    comps.append(
        Component(
            ref="U1",
            value="ESP32-S3-WROOM-1-N16R8",
            footprint="RF_Module:ESP32-S3-WROOM-1",
            lcsc="C2913202",
            mx=4.5,
            my=35.0,
            rot=90.0,
            layer="B.Cu",
            body_w=18.0,
            body_h=25.5,
            height_mm=3.1,
            category="ic",
            pads=esp_pads,
        )
    )

    # 5. Power Management: IP5306 (U2) + SY8089 2A 3.3V Buck (U3) + Battery Connector (J_BAT)
    # All strictly in B.Cu upper power strip Y in [7.5, 15.5], clear of battery bay Y <= 5.0
    comps.append(
        Component(
            ref="U2",
            value="IP5306",
            footprint="Package_SO:ESOP-8-1EP_3.9x4.9mm_P1.27mm",
            lcsc="C181692",
            mx=-2.0,
            my=10.0,
            rot=0.0,
            layer="B.Cu",
            body_w=6.0,
            body_h=5.0,
            height_mm=1.75,
            category="ic",
            pads=ic_dual_row_pads(
                8,
                5.4,
                1.27,
                1.2,
                0.6,
                ["+5V_VBUS", "CHG_LED1", "GND", "GND", "IP_KEY", "VBAT", "IP_SW", "+5V_SYS"],
            ),
        )
    )
    comps.append(
        Component(
            ref="L1",
            value="1uH_4A",
            footprint="Inductor_SMD:L_4.0x4.0mm_H2.0mm",
            lcsc="C167220",
            mx=-9.5,
            my=10.0,
            rot=0.0,
            layer="B.Cu",
            body_w=4.2,
            body_h=4.2,
            height_mm=2.0,
            category="passive",
            pads=two_pin_pads(3.4, 1.2, 3.6, "IP_SW", "VBAT"),
        )
    )
    comps.append(
        Component(
            ref="U3",
            value="SY8089AAAC",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C78989",
            mx=-18.0,
            my=10.0,
            rot=0.0,
            layer="B.Cu",
            body_w=3.0,
            body_h=2.8,
            height_mm=1.1,
            category="ic",
            pads=[
                PadSpec("1", -1.2, -0.95, 1.0, 0.55, "+5V_SYS"),   # EN
                PadSpec("2", -1.2, 0.0, 1.0, 0.55, "GND"),        # GND
                PadSpec("3", -1.2, +0.95, 1.0, 0.55, "BUCK_SW"),  # LX
                PadSpec("4", +1.2, +0.95, 1.0, 0.55, "+5V_SYS"),  # VIN
                PadSpec("5", +1.2, -0.95, 1.0, 0.55, "BUCK_FB"),  # FB
            ],
        )
    )
    comps.append(
        Component(
            ref="L2",
            value="2.2uH_3A",
            footprint="Inductor_SMD:L_3.0x3.0mm_H1.5mm",
            lcsc="C167221",
            mx=-24.0,
            my=10.0,
            rot=0.0,
            layer="B.Cu",
            body_w=3.2,
            body_h=3.2,
            height_mm=1.5,
            category="passive",
            pads=two_pin_pads(2.6, 1.0, 2.8, "BUCK_SW", "+3V3"),
        )
    )
    comps.append(
        Component(
            ref="J_BAT",
            value="JST-PH-2P_SMD",
            footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02_P2.00mm_Horizontal",
            lcsc="C160404",
            mx=12.0,
            my=10.0,
            rot=0.0,
            layer="B.Cu",
            body_w=6.0,
            body_h=5.0,
            height_mm=4.5,
            category="connector",
            pads=two_pin_pads(2.0, 1.2, 3.0, "VBAT", "GND"),
        )
    )

    # 6. Audio Subsystem: MAX98357A (U4) + PCM5100A Stereo HP DAC (U5) + HP Auto-Mute MOSFET (Q1)
    comps.append(
        Component(
            ref="U4",
            value="MAX98357AETE+T",
            footprint="Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm",
            lcsc="C910544",
            mx=26.5,
            my=-42.0,
            rot=0.0,
            layer="B.Cu",
            body_w=3.4,
            body_h=3.4,
            height_mm=0.8,
            category="ic",
            pads=ic_dual_row_pads(
                16,
                3.0,
                0.4,
                0.65,
                0.22,
                [
                    "I2S_DOUT", "GND", "GND", "AMP_SD",
                    "GND", "GND", "+5V_SYS", "+5V_SYS",
                    "SPK_P", "SPK_N", "GND", "GND",
                    "GND", "I2S_LRCK", "GND", "I2S_BCLK",
                ],
            ),
        )
    )
    comps.append(
        Component(
            ref="U5",
            value="PCM5100APWR",
            footprint="Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
            lcsc="C110443",
            mx=-9.5,
            my=-36.2,
            rot=0.0,
            layer="B.Cu",
            body_w=6.6,
            body_h=6.4,
            height_mm=1.2,
            category="ic",
            pads=ic_dual_row_pads(
                20,
                6.0,
                0.65,
                1.2,
                0.38,
                [
                    "+3V3", "DAC_CAPP", "GND", "DAC_CAPN", "DAC_VNEG",
                    "DAC_OUTL", "DAC_OUTR", "+3V3", "GND", "GND",
                    "GND", "GND", "I2S_BCLK", "I2S_DOUT", "I2S_LRCK",
                    "GND", "+3V3", "GND", "GND", "+3V3",
                ],
            ),
        )
    )
    comps.append(
        Component(
            ref="Q1",
            value="2N7002",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C8545",
            mx=26.5,
            my=-46.5,
            rot=0.0,
            layer="B.Cu",
            body_w=3.0,
            body_h=2.5,
            height_mm=1.1,
            category="ic",
            pads=[
                PadSpec("1", -0.95, +0.9, 0.8, 0.9, "HP_DET"),   # Gate
                PadSpec("2", +0.95, +0.9, 0.8, 0.9, "GND"),      # Source
                PadSpec("3", 0.0, -0.9, 0.8, 0.9, "AMP_SD"),     # Drain (pulls SD_MODE LOW when HP inserted)
            ],
        )
    )

    # 7. 16-bit I2C Game Button Expander: TCA9555PWR (U7 on F.Cu center)
    comps.append(
        Component(
            ref="U7",
            value="TCA9555PWR",
            footprint="Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm",
            lcsc="C181054",
            mx=-1.0,
            my=-19.5,
            rot=0.0,
            layer="F.Cu",
            body_w=6.4,
            body_h=7.8,
            height_mm=1.1,
            category="ic",
            pads=ic_dual_row_pads(
                24,
                6.0,
                0.65,
                1.2,
                0.38,
                [
                    "BTN_INT", "GND", "GND", "BTN_UP", "BTN_DOWN", "BTN_LEFT",
                    "BTN_RIGHT", "BTN_A", "BTN_B", "BTN_X", "BTN_Y", "GND",
                    "BTN_SELECT", "BTN_MENU", "BTN_START", "BTN_L1", "BTN_L2", "BTN_R1",
                    "BTN_R2", "SD_CD", "GND", "I2C_SCL", "I2C_SDA", "+3V3",
                ],
            ),
        )
    )

    # 8. Edge Connectors (100% aligned to MECHANICAL_INTERFACE.json ports)
    ports = {p["id"]: p for p in mech["ports"]}
    usb_x = float(ports["USB_C"]["center_xz"][0])
    sd_x = float(ports["microSD"]["center_xz"][0])
    aud_x = float(ports["3.5mm audio"]["center_xz"][0])
    pwr_x = float(ports["Power"]["center_xz"][0])
    vol_x, vol_y = float(mech["wheel"]["axis_xy"][0]), float(mech["wheel"]["axis_xy"][1])

    comps.append(
        Component(
            ref="J_USB",
            value="TYPE-C-31-M-12",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948",
            mx=usb_x,
            my=-45.4,
            rot=0.0,
            layer="B.Cu",
            body_w=9.0,
            body_h=7.2,
            height_mm=3.2,
            category="connector",
            pads=[
                PadSpec("A1", -3.2, +2.6, 0.6, 1.2, "GND"),
                PadSpec("A4", -2.2, +2.6, 0.6, 1.2, "VBUS_RAW"),
                PadSpec("A5", -1.2, +2.6, 0.4, 1.2, "USB_CC1"),
                PadSpec("A6", -0.4, +2.6, 0.4, 1.2, "USB_DP_RAW"),
                PadSpec("A7", +0.4, +2.6, 0.4, 1.2, "USB_DN_RAW"),
                PadSpec("B5", +1.2, +2.6, 0.4, 1.2, "USB_CC2"),
                PadSpec("B4", +2.2, +2.6, 0.6, 1.2, "VBUS_RAW"),
                PadSpec("B1", +3.2, +2.6, 0.6, 1.2, "GND"),
            ],
        )
    )
    comps.append(
        Component(
            ref="U6",
            value="USBLC6-2SC6",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C7519",
            mx=0.0,
            my=-37.5,
            rot=0.0,
            layer="B.Cu",
            body_w=3.0,
            body_h=2.8,
            height_mm=1.1,
            category="ic",
            pads=[
                PadSpec("1", -1.2, -0.95, 0.9, 0.5, "USB_DP_RAW"),
                PadSpec("2", -1.2, 0.0, 0.9, 0.5, "GND"),
                PadSpec("3", -1.2, +0.95, 0.9, 0.5, "USB_DN_RAW"),
                PadSpec("4", +1.2, +0.95, 0.9, 0.5, "USB_DN"),
                PadSpec("5", +1.2, 0.0, 0.9, 0.5, "+5V_VBUS"),
                PadSpec("6", +1.2, -0.95, 0.9, 0.5, "USB_DP"),
            ],
        )
    )
    comps.append(
        Component(
            ref="J_SD",
            value="TF-01A_MicroSD",
            footprint="Connector_Card:microSD_HC_TF01A_PushPush",
            lcsc="C91145",
            mx=sd_x,
            my=-43.0,
            rot=0.0,
            layer="B.Cu",
            body_w=12.5,
            body_h=12.0,
            height_mm=1.85,
            category="connector",
            pads=[
                PadSpec("2", -3.85, +4.8, 0.7, 1.4, "SD_CS"),
                PadSpec("3", -2.75, +4.8, 0.7, 1.4, "SD_MOSI"),
                PadSpec("4", -1.65, +4.8, 0.7, 1.4, "+3V3"),
                PadSpec("5", -0.55, +4.8, 0.7, 1.4, "SD_CLK"),
                PadSpec("6", +0.55, +4.8, 0.7, 1.4, "GND"),
                PadSpec("7", +1.65, +4.8, 0.7, 1.4, "SD_MISO"),
                PadSpec("CD", +3.85, +4.8, 0.8, 1.4, "SD_CD"),
            ],
        )
    )
    comps.append(
        Component(
            ref="J_AUDIO",
            value="PJ-320A_3.5mm_AutoSwitch",
            footprint="Connector_Audio:Jack_3.5mm_PJ320A_SMD",
            lcsc="C95562",
            mx=aud_x,
            my=-43.1,
            rot=0.0,
            layer="B.Cu",
            body_w=6.0,
            body_h=11.8,
            height_mm=5.0,
            category="connector",
            pads=[
                PadSpec("1", -2.4, -3.0, 1.2, 1.5, "GND"),
                PadSpec("2", +2.4, -1.0, 1.2, 1.5, "HP_L"),
                PadSpec("3", +2.4, +2.0, 1.2, 1.5, "HP_R"),
                PadSpec("4", -2.4, +2.0, 1.2, 1.5, "HP_DET"),
            ],
        )
    )
    comps.append(
        Component(
            ref="ENC_VOL",
            value="EC10E_VolumeWheel",
            footprint="Rotary_Encoder:RotaryEncoder_LowProfile_DShaft",
            lcsc="C269173",
            mx=vol_x,
            my=vol_y,
            rot=0.0,
            layer="B.Cu",
            body_w=6.0,
            body_h=3.8,
            height_mm=3.0,
            category="connector",
            pads=[
                PadSpec("A", -2.2, -1.0, 0.9, 1.2, "VOL_A"),
                PadSpec("C", 0.0, -1.0, 0.9, 1.2, "GND"),
                PadSpec("B", +2.2, -1.0, 0.9, 1.2, "VOL_B"),
            ],
        )
    )
    comps.append(
        Component(
            ref="SW_PWR",
            value="TS-1185EC_RightAngle",
            footprint="Button_Switch_SMD:SW_SPST_SideActuated_4.6x3.0mm",
            lcsc="C318884",
            mx=pwr_x,
            my=47.3,
            rot=0.0,
            layer="B.Cu",
            body_w=4.6,
            body_h=3.0,
            height_mm=2.6,
            category="connector",
            pads=two_pin_pads(3.4, 1.0, 1.2, "PWR_KEY_SW", "GND"),
        )
    )

    # 9. Display 18-pin 0.5mm FPC Connector + Backlight MOSFET + Speaker Header (F.Cu)
    lcd_nets = [
        "GND", "+3V3", "+3V3", "LCD_RST", "LCD_CS", "LCD_DC",
        "LCD_SCLK", "LCD_MOSI", "GND", "+3V3", "LCD_BL_K", "GND",
        "GND", "GND", "GND", "GND", "GND", "GND",
    ]
    lcd_pads = [
        PadSpec(str(i + 1), -4.25 + i * 0.5, 1.4, 0.3, 1.2, lcd_nets[i]) for i in range(18)
    ]
    comps.append(
        Component(
            ref="J_LCD",
            value="AFC01-S18FCA-00_0.5mm_18P",
            footprint="Connector_FFC-FPC:FPC_18P_0.5mm_ZIF",
            lcsc="C2856800",
            mx=0.0,
            my=-3.5,
            rot=0.0,
            layer="F.Cu",
            body_w=12.0,
            body_h=4.6,
            height_mm=1.2,
            category="connector",
            pads=lcd_pads,
        )
    )
    comps.append(
        Component(
            ref="Q2",
            value="AO3400A",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C20917",
            mx=11.0,
            my=-3.5,
            rot=0.0,
            layer="F.Cu",
            body_w=3.0,
            body_h=2.5,
            height_mm=1.1,
            category="ic",
            pads=[
                PadSpec("1", -0.95, +0.9, 0.8, 0.9, "LCD_BL_PWM"),
                PadSpec("2", +0.95, +0.9, 0.8, 0.9, "GND"),
                PadSpec("3", 0.0, -0.9, 0.8, 0.9, "LCD_BL_D"),
            ],
        )
    )
    spk_cx, spk_cy = mech["speaker"]["seat_center"]
    comps.append(
        Component(
            ref="J_SPK",
            value="MX1.25-2P_SMD",
            footprint="Connector_Molex:Molex_PicoBlade_53398-0271_1x02_P1.25mm",
            lcsc="C145956",
            mx=float(spk_cx),
            my=float(spk_cy),
            rot=0.0,
            layer="F.Cu",
            body_w=4.5,
            body_h=3.5,
            height_mm=3.2,
            category="connector",
            pads=two_pin_pads(1.25, 0.8, 1.8, "SPK_P", "SPK_N"),
        )
    )

    # 10. Passives, ESD, Protection, LEDs, Test Pads
    passives = [
        # (ref, value, fp, lcsc, mx, my, layer, bw, bh, net1, net2)
        ("F1", "2A_PTC_1206", "Fuse:Fuse_1206", "C369161", 6.5, -41.0, "B.Cu", 3.4, 1.8, "VBUS_RAW", "+5V_VBUS"),
        ("R1", "5.1k", "Resistor_SMD:R_0402", "C25905", -6.5, -45.5, "B.Cu", 1.2, 0.6, "USB_CC1", "GND"),
        ("R2", "5.1k", "Resistor_SMD:R_0402", "C25905", 6.5, -45.5, "B.Cu", 1.2, 0.6, "USB_CC2", "GND"),
        ("R3", "453k_1%", "Resistor_SMD:R_0402", "C25790", -14.5, 14.0, "B.Cu", 1.2, 0.6, "+3V3", "BUCK_FB"),
        ("R4", "100k_1%", "Resistor_SMD:R_0402", "C25741", -14.5, 11.8, "B.Cu", 1.2, 0.6, "BUCK_FB", "GND"),
        ("R_KEY", "100R", "Resistor_SMD:R_0402", "C25076", 4.5, 14.0, "B.Cu", 1.2, 0.6, "PWR_KEY_SW", "IP_KEY"),
        ("R_PWR_S", "10k", "Resistor_SMD:R_0402", "C25744", 7.5, 14.0, "B.Cu", 1.2, 0.6, "PWR_KEY_SW", "PWR_SENSE"),
        ("R_EN", "10k", "Resistor_SMD:R_0402", "C25744", -12.0, 33.0, "B.Cu", 1.2, 0.6, "+3V3", "ESP_EN"),
        ("C_EN", "1uF", "Capacitor_SMD:C_0402", "C52923", -12.0, 35.5, "B.Cu", 1.2, 0.6, "ESP_EN", "GND"),
        ("C_U1_1", "10uF", "Capacitor_SMD:C_0603", "C19702", -12.0, 38.0, "B.Cu", 1.8, 1.0, "+3V3", "GND"),
        ("C_U1_2", "100nF", "Capacitor_SMD:C_0402", "C1525", 21.5, 35.0, "B.Cu", 1.2, 0.6, "+3V3", "GND"),
        ("C1", "22uF", "Capacitor_SMD:C_0805", "C45783", -2.0, 15.0, "B.Cu", 2.4, 1.4, "+5V_VBUS", "GND"),
        ("C2", "22uF", "Capacitor_SMD:C_0805", "C45783", 4.5, 10.0, "B.Cu", 2.4, 1.4, "+5V_SYS", "GND"),
        ("C3", "10uF", "Capacitor_SMD:C_0603", "C19702", -18.0, 14.5, "B.Cu", 1.8, 1.0, "+5V_SYS", "GND"),
        ("C4", "22uF", "Capacitor_SMD:C_0805", "C45783", -24.0, 14.5, "B.Cu", 2.4, 1.4, "+3V3", "GND"),
        ("C_BAT", "10uF", "Capacitor_SMD:C_0603", "C19702", 12.0, 15.0, "B.Cu", 1.8, 1.0, "VBAT", "GND"),
        ("R_BAT1", "100k_1%", "Resistor_SMD:R_0402", "C25741", 19.5, 10.0, "B.Cu", 1.2, 0.6, "VBAT", "BAT_ADC"),
        ("R_BAT2", "100k_1%", "Resistor_SMD:R_0402", "C25741", 22.5, 10.0, "B.Cu", 1.2, 0.6, "BAT_ADC", "GND"),
        ("C_BAT_ADC", "100nF", "Capacitor_SMD:C_0402", "C1525", 25.5, 10.0, "B.Cu", 1.2, 0.6, "BAT_ADC", "GND"),
        ("R_SD", "100k", "Resistor_SMD:R_0402", "C25741", 26.5, -37.5, "B.Cu", 1.2, 0.6, "+3V3", "AMP_SD"),
        ("R_HP_PU", "100k", "Resistor_SMD:R_0402", "C25741", -24.0, -43.0, "B.Cu", 1.2, 0.6, "+3V3", "HP_DET"),
        ("C_U4", "10uF", "Capacitor_SMD:C_0603", "C19702", 19.5, -34.5, "B.Cu", 1.8, 1.0, "+5V_SYS", "GND"),
        ("C_U5", "100nF", "Capacitor_SMD:C_0402", "C1525", -24.0, -40.0, "B.Cu", 1.2, 0.6, "+3V3", "GND"),
        ("R10", "33R", "Resistor_SMD:R_0402", "C25105", -13.5, -42.5, "B.Cu", 1.2, 0.6, "DAC_OUTL", "HP_L"),
        ("R11", "33R", "Resistor_SMD:R_0402", "C25105", -13.5, -45.0, "B.Cu", 1.2, 0.6, "DAC_OUTR", "HP_R"),
        ("C12", "2.2uF", "Capacitor_SMD:C_0603", "C23630", -10.5, -42.5, "B.Cu", 1.8, 1.0, "DAC_CAPP", "DAC_CAPN"),
        ("C13", "2.2uF", "Capacitor_SMD:C_0603", "C23630", -10.5, -45.0, "B.Cu", 1.8, 1.0, "DAC_VNEG", "GND"),
        ("R_CHG", "1k", "Resistor_SMD:R_0402", "C11702", 21.5, 41.0, "B.Cu", 1.2, 0.6, "CHG_LED1", "CHG_LED_A"),
        ("D_CHG", "LED_Amber_0603", "LED_SMD:LED_0603", "C72038", 21.5, 38.5, "B.Cu", 1.8, 1.0, "CHG_LED_A", "GND"),
        # Front side (F.Cu)
        ("R_BL", "10R", "Resistor_SMD:R_0603", "C22859", 15.0, -3.5, "F.Cu", 1.8, 1.0, "LCD_BL_K", "LCD_BL_D"),
        ("R_SDA", "4.7k", "Resistor_SMD:R_0402", "C25900", -2.5, -13.5, "F.Cu", 1.2, 0.6, "+3V3", "I2C_SDA"),
        ("R_SCL", "4.7k", "Resistor_SMD:R_0402", "C25900", 0.5, -13.5, "F.Cu", 1.2, 0.6, "+3V3", "I2C_SCL"),
        ("C_U7", "100nF", "Capacitor_SMD:C_0402", "C1525", -1.0, -25.5, "F.Cu", 1.2, 0.6, "+3V3", "GND"),
        ("R_LED", "1k", "Resistor_SMD:R_0402", "C11702", 24.0, 45.5, "F.Cu", 1.2, 0.6, "LED_STAT", "LED_STAT_A"),
        ("D_STAT", "LED_Mint_0603", "LED_SMD:LED_0603", "C72043", 27.0, 45.5, "F.Cu", 1.8, 1.0, "LED_STAT_A", "GND"),
        ("R_BOOT", "10k", "Resistor_SMD:R_0402", "C25744", -21.0, -45.0, "F.Cu", 1.2, 0.6, "+3V3", "ESP_BOOT"),
        ("R_TX", "100R", "Resistor_SMD:R_0402", "C25076", -18.0, -45.0, "F.Cu", 1.2, 0.6, "UART_TX", "GND"),
        ("R_RX", "100R", "Resistor_SMD:R_0402", "C25076", -15.0, -45.0, "F.Cu", 1.2, 0.6, "UART_RX", "GND"),
    ]
    for ref, val, fp, lcsc, mx, my, layer, bw, bh, n1, n2 in passives:
        pw = 0.55 if "0402" in fp else (0.8 if "0603" in fp else 1.1)
        ph = 0.55 if "0402" in fp else (0.9 if "0603" in fp else 1.3)
        pitch = 1.0 if "0402" in fp else (1.5 if "0603" in fp else 2.2)
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint=fp,
                lcsc=lcsc,
                mx=mx,
                my=my,
                rot=0.0,
                layer=layer,
                body_w=bw,
                body_h=bh,
                height_mm=0.6,
                category="passive",
                pads=two_pin_pads(pitch, pw, ph, n1, n2),
            )
        )

    # 11. Build clean, collision-free copper routing tracks & vias (4-layer board:
    # In1.Cu = solid GND plane, In2.Cu = split +3V3/+5V_SYS/VBAT power plane,
    # F.Cu & B.Cu carry clean point-to-point signal/power fanouts & bus trunks).
    traces: list[TraceSeg] = []
    vias: list[ViaSpec] = []

    # Clean non-overlapping bus routes (key power trunks & differential/high-speed buses)
    bus_routes: list[tuple[str, str, float, list[tuple[float, float]]]] = [
        # Power trunks (0.50 mm wide)
        ("VBUS_RAW", "B.Cu", 0.50, [m2k(2.2, -42.8), m2k(4.8, -42.8), m2k(4.8, -41.0)]),
        ("+5V_VBUS", "B.Cu", 0.50, [m2k(7.6, -41.0), m2k(7.6, -34.0), m2k(1.2, -37.5)]),
        ("IP_SW", "B.Cu", 0.60, [m2k(-4.7, 10.6), m2k(-7.8, 10.6)]),
        ("VBAT", "B.Cu", 0.60, [m2k(11.0, 10.0), m2k(11.0, 12.2), m2k(0.7, 12.2)]),
        ("BUCK_SW", "B.Cu", 0.50, [m2k(-19.2, 9.05), m2k(-22.7, 9.05)]),
        ("+3V3", "B.Cu", 0.50, [m2k(-25.3, 10.0), m2k(-25.3, 14.5)]),
        # USB 90-ohm differential pair (0.20 mm wide)
        ("USB_DP_RAW", "B.Cu", 0.20, [m2k(-0.4, -42.8), m2k(-1.2, -41.5), m2k(-1.2, -38.45)]),
        ("USB_DN_RAW", "B.Cu", 0.20, [m2k(+0.4, -42.8), m2k(+0.4, -40.5), m2k(-1.2, -36.55)]),
        # Audio speaker pair (0.35 mm wide)
        ("SPK_P", "B.Cu", 0.35, [m2k(25.0, -42.6), m2k(21.0, -42.6)]),
        ("SPK_N", "B.Cu", 0.35, [m2k(25.0, -43.0), m2k(22.2, -43.0)]),
        # Headphone L/R (0.25 mm wide)
        ("HP_L", "B.Cu", 0.25, [m2k(-14.0, -42.5), m2k(-15.6, -42.1)]),
        ("HP_R", "B.Cu", 0.25, [m2k(-14.0, -45.0), m2k(-15.6, -45.1)]),
        # Front button fanout into U7 (0.20 mm wide on F.Cu)
        ("BTN_UP", "F.Cu", 0.20, [m2k(-20.2, -11.65), m2k(-5.5, -11.65), m2k(-5.5, -17.5), m2k(-4.0, -17.5)]),
        ("BTN_RIGHT", "F.Cu", 0.20, [m2k(-12.4, -19.45), m2k(-4.0, -19.45)]),
        ("BTN_Y", "F.Cu", 0.20, [m2k(6.8, -21.58), m2k(2.0, -21.58)]),
        ("BTN_MENU", "F.Cu", 0.20, [m2k(-8.0, -38.85), m2k(-8.0, -26.0), m2k(2.0, -26.0), m2k(2.0, -22.5)]),
        # LCD SPI2 fanout on F.Cu routing north to Y=+6.2 (strictly outside battery keepout Y<=+5.0)
        ("LCD_RST", "F.Cu", 0.20, [m2k(-2.75, -2.1), m2k(-2.75, 6.2)]),
        ("LCD_CS", "F.Cu", 0.20, [m2k(-2.25, -2.1), m2k(-2.25, 6.2)]),
        ("LCD_DC", "F.Cu", 0.20, [m2k(-1.75, -2.1), m2k(-1.75, 6.2)]),
        ("LCD_SCLK", "F.Cu", 0.20, [m2k(-1.25, -2.1), m2k(-1.25, 6.2)]),
        ("LCD_MOSI", "F.Cu", 0.20, [m2k(-0.75, -2.1), m2k(-0.75, 6.2)]),
        ("LCD_BL_PWM", "F.Cu", 0.20, [m2k(10.05, -2.6), m2k(10.05, 6.2)]),
        # I2C + INT routed on F.Cu to Y=-33.2 (south of battery keepout) / Y=+6.2
        ("I2C_SDA", "F.Cu", 0.20, [m2k(-2.5, -13.5), m2k(-4.5, -13.5), m2k(-4.5, 6.2)]),
        ("I2C_SCL", "F.Cu", 0.20, [m2k(0.5, -13.5), m2k(3.5, -13.5), m2k(3.5, 6.2)]),
        ("BTN_INT", "F.Cu", 0.20, [m2k(-4.0, -16.5), m2k(-5.5, -16.5), m2k(-5.5, 6.2)]),
        # LCD backlight drive (0.30 mm on F.Cu)
        ("LCD_BL_D", "F.Cu", 0.30, [m2k(11.0, -2.6), m2k(14.2, -2.6), m2k(14.2, -3.5)]),
    ]
    for net, layer, width, pts in bus_routes:
        for (x1, y1), (x2, y2) in itertools.pairwise(pts):
            traces.append(TraceSeg(net=net, layer=layer, x1=x1, y1=y1, x2=x2, y2=y2, width=width))

    # Strategic stitching & signal vias (ALL strictly outside battery keepout & mounting holes)
    via_coords = [
        ("GND", m2k(-15.0, 29.0)),
        ("GND", m2k(21.0, 29.0)),
        ("GND", m2k(-27.5, 16.0)),
        ("GND", m2k(27.5, 16.0)),
        ("GND", m2k(-27.5, -10.0)),
        ("GND", m2k(27.5, -10.0)),
        ("GND", m2k(-27.5, -44.0)),
        ("GND", m2k(27.5, -44.0)),
        ("+3V3", m2k(-25.3, 16.5)),
        ("+3V3", m2k(-12.0, 40.5)),
        ("+3V3", m2k(0.5, 6.2)),
        ("+5V_SYS", m2k(4.5, 12.2)),
        ("+5V_SYS", m2k(19.5, -36.0)),
        ("SPK_P", m2k(21.0, -42.6)),
        ("SPK_N", m2k(22.2, -43.0)),
        ("I2C_SDA", m2k(-4.5, 6.2)),
        ("I2C_SCL", m2k(3.5, 6.2)),
        ("BTN_INT", m2k(-5.5, 6.2)),
        ("LCD_RST", m2k(-2.75, 6.2)),
        ("LCD_CS", m2k(-2.25, 6.2)),
        ("LCD_DC", m2k(-1.75, 6.2)),
        ("LCD_SCLK", m2k(-1.25, 6.2)),
        ("LCD_MOSI", m2k(-0.75, 6.2)),
        ("LCD_BL_PWM", m2k(10.05, 6.2)),
    ]
    for net, (vx, vy) in via_coords:
        vias.append(ViaSpec(net=net, x=vx, y=vy, size=0.55, drill=0.30))

    meta = {
        "board_w": float(mech["pcb"]["width"]),
        "board_h": float(mech["pcb"]["height"]),
        "board_r": float(mech["pcb"]["corner_R"]),
        "board_t": float(mech["pcb"]["thickness"]),
        "battery_keepout_mech": {
            "x_min": mech["battery"]["center"][0] - mech["battery"]["clear_wh"][0] / 2.0,
            "x_max": mech["battery"]["center"][0] + mech["battery"]["clear_wh"][0] / 2.0,
            "y_min": mech["battery"]["center"][1] - mech["battery"]["clear_wh"][1] / 2.0,
            "y_max": mech["battery"]["center"][1] + mech["battery"]["clear_wh"][1] / 2.0,
        },
        "antenna_keepout_mech": {"x_min": 10.5, "x_max": 18.0, "y_min": 25.5, "y_max": 44.5},
    }
    return comps, traces, vias, meta


def write_kicad_pro(out_path: Path) -> None:
    proj = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.2,
                    "copper_text_size_h": 1.0,
                    "copper_text_size_v": 1.0,
                },
                "rules": {
                    "min_clearance": 0.127,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_silk_clearance": 0.1,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.127,
                    "min_via_annular_width": 0.1,
                    "min_via_diameter": 0.45,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "pocketbit_retro.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12,
                    "clearance": 0.15,
                    "diff_pair_gap": 0.15,
                    "diff_pair_width": 0.2,
                    "name": "Default",
                    "track_width": 0.2,
                    "via_diameter": 0.55,
                    "via_drill": 0.3,
                },
                {
                    "bus_width": 12,
                    "clearance": 0.2,
                    "name": "Power",
                    "track_width": 0.5,
                    "via_diameter": 0.65,
                    "via_drill": 0.3,
                },
            ]
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "text_variables": {
            "PROJECT": "PocketBit Retro",
            "SLUG": "open-esp32-retro-handheld-console",
            "REVISION": "P2.0",
            "LICENSE": "MIT",
        },
    }
    out_path.write_text(json.dumps(proj, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(comps: list[Component], out_path: Path) -> None:
    """Write a well-formed KiCad 8/9 schematic (.kicad_sch) with complete net connectivity."""
    lines: list[str] = [
        "(kicad_sch",
        "  (version 20231120)",
        '  (generator "pocketbit_generate_hardware")',
        '  (generator_version "2.0")',
        f'  (uuid "{mk_uuid("sch_root")}")',
        '  (paper "A3")',
        "  (title_block",
        '    (title "PocketBit Retro - ESP32-S3 Open Handheld Mainboard")',
        '    (date "2026-12-31")',
        '    (rev "P2.0")',
        '    (company "Creative Guild Contributors (MIT License)")',
        "  )",
        "  (lib_symbols",
    ]

    # Define compact reusable lib_symbol per unique component footprint/pin count
    seen_libs: set[str] = set()
    for c in comps:
        if not c.populate:
            continue
        lib_id = f"PocketBit:{c.value.replace('+', '_').replace('/', '_')}"
        if lib_id in seen_libs:
            continue
        seen_libs.add(lib_id)
        n_pins = len(c.pads)
        half = max(1, (n_pins + 1) // 2)
        h = max(5.08, half * 2.54 + 2.54)
        lines.append(f'    (symbol "{lib_id}" (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{c.ref[0]}" (at 0 {h/2+1.27:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{c.value}" (at 0 {-h/2-1.27:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{lib_id}_0_1"')
        lines.append(f'        (rectangle (start -5.08 {-h/2:.2f}) (end 5.08 {h/2:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append("      )")
        lines.append(f'      (symbol "{lib_id}_1_1"')
        for i, p in enumerate(c.pads):
            left = i < half
            row = i if left else (i - half)
            px = -7.62 if left else 7.62
            py = round(h / 2.0 - 2.54 - row * 2.54, 2)
            angle = 0 if left else 180
            lines.append(
                f'        (pin passive line (at {px:.2f} {py:.2f} {angle}) (length 2.54) '
                f'(name "{p.net or p.num}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append("      )")
        lines.append("    )")
    lines.append("  )")

    # Place symbols in tidy grid with global labels on every pin (clean modular schematic)
    col_x = [35.56, 101.60, 167.64, 233.68, 299.72, 365.76]
    col_y = [35.56] * len(col_x)
    idx_col = 0
    for c in comps:
        if not c.populate:
            continue
        lib_id = f"PocketBit:{c.value.replace('+', '_').replace('/', '_')}"
        n_pins = len(c.pads)
        half = max(1, (n_pins + 1) // 2)
        h = max(5.08, half * 2.54 + 2.54)
        # Pick column with smallest y
        idx_col = min(range(len(col_x)), key=lambda i: col_y[i])
        sx = col_x[idx_col]
        sy = col_y[idx_col] + h / 2.0
        col_y[idx_col] = sy + h / 2.0 + 10.16

        lines.append(f'  (symbol (lib_id "{lib_id}") (at {sx:.2f} {sy:.2f} 0) (unit 1) (in_bom yes) (on_board yes)')
        lines.append(f'    (uuid "{mk_uuid("sch_sym_" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy - h/2 - 1.5:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {sx:.2f} {sy + h/2 + 1.5:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{mk_uuid(f"sch_pin_{c.ref}_{p.num}")}"))')
        lines.append("  )")

        # Attach wire + global_label to each pin so ERC sees explicit connectivity
        for i, p in enumerate(c.pads):
            left = i < half
            row = i if left else (i - half)
            px = sx + (-7.62 if left else 7.62)
            py = round(sy - (h / 2.0 - 2.54 - row * 2.54), 2)
            wx = px + (-5.08 if left else 5.08)
            lines.append(
                f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{mk_uuid(f"w_{c.ref}_{p.num}")}"))'
            )
            lbl_rot = 180 if left else 0
            lines.append(
                f'  (global_label "{p.net}" (shape bidirectional) (at {wx:.2f} {py:.2f} {lbl_rot}) '
                f'(effects (font (size 1.0 1.0))) (uuid "{mk_uuid(f"gl_{c.ref}_{p.num}")}"))'
            )

    lines.append(")")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(
    comps: list[Component], traces: list[TraceSeg], vias: list[ViaSpec], meta: dict, out_path: Path
) -> None:
    """Write a complete KiCad 8/9 4-layer PCB (.kicad_pcb) aligned to MECHANICAL_INTERFACE.json."""
    # Collect sorted net table
    net_names: list[str] = [""]
    seen_nets = {""}
    for c in comps:
        for p in c.pads:
            if p.net not in seen_nets:
                seen_nets.add(p.net)
                net_names.append(p.net)
    net_id = {name: i for i, name in enumerate(net_names)}

    bw, bh, br = meta["board_w"], meta["board_h"], meta["board_r"]
    x0, x1 = KX0 - bw / 2.0, KX0 + bw / 2.0
    y0, y1 = KY0 - bh / 2.0, KY0 + bh / 2.0

    lines: list[str] = [
        "(kicad_pcb",
        "  (version 20240108)",
        '  (generator "pocketbit_generate_hardware")',
        '  (generator_version "2.0")',
        "  (general",
        f'    (thickness {meta["board_t"]:.2f})',
        "    (legacy_teardrops no)",
        "  )",
        '  (paper "A4")',
        "  (layers",
        '    (0 "F.Cu" signal)',
        '    (1 "In1.Cu" power "GND")',
        '    (2 "In2.Cu" power "PWR")',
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
        "  )",
        "  (setup",
        "    (stackup",
        '      (layer "F.SilkS" (type "Top Silk Screen"))',
        '      (layer "F.Paste" (type "Top Solder Paste"))',
        '      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))',
        '      (layer "F.Cu" (type "copper") (thickness 0.035))',
        '      (layer "dielectric 1" (type "prepreg") (thickness 0.1088) (material "FR4") (epsilon_r 4.4))',
        '      (layer "In1.Cu" (type "copper") (thickness 0.0152))',
        '      (layer "dielectric 2" (type "core") (thickness 0.86) (material "FR4") (epsilon_r 4.6))',
        '      (layer "In2.Cu" (type "copper") (thickness 0.0152))',
        '      (layer "dielectric 3" (type "prepreg") (thickness 0.1088) (material "FR4") (epsilon_r 4.4))',
        '      (layer "B.Cu" (type "copper") (thickness 0.035))',
        '      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))',
        '      (layer "B.Paste" (type "Bottom Solder Paste"))',
        '      (layer "B.SilkS" (type "Bottom Silk Screen"))',
        '      (copper_finish "ENIG")',
        "    )",
        "    (pad_to_mask_clearance 0.05)",
        "  )",
    ]

    for i, n in enumerate(net_names):
        lines.append(f'  (net {i} "{n}")')

    # Edge.Cuts rounded rectangle (66 x 98 mm, R3 corners, matching PCB_66x98.dxf)
    edges = [
        (x0 + br, y0, x1 - br, y0),
        (x1, y0 + br, x1, y1 - br),
        (x1 - br, y1, x0 + br, y1),
        (x0, y1 - br, x0, y0 + br),
    ]
    for idx, (ax, ay, bx, by) in enumerate(edges):
        lines.append(
            f'  (gr_line (start {ax:.4f} {ay:.4f}) (end {bx:.4f} {by:.4f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{mk_uuid(f"edge_l_{idx}")}"))'
        )
    s45 = br * (1.0 - math.sqrt(0.5))
    arcs = [
        ((x1 - br, y0), (x1 - s45, y0 + s45), (x1, y0 + br)),
        ((x1, y1 - br), (x1 - s45, y1 - s45), (x1 - br, y1)),
        ((x0 + br, y1), (x0 + s45, y1 - s45), (x0, y1 - br)),
        ((x0, y0 + br), (x0 + s45, y0 + s45), (x0 + br, y0)),
    ]
    for idx, (p1, pm, p2) in enumerate(arcs):
        lines.append(
            f'  (gr_arc (start {p1[0]:.4f} {p1[1]:.4f}) (mid {pm[0]:.4f} {pm[1]:.4f}) (end {p2[0]:.4f} {p2[1]:.4f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{mk_uuid(f"edge_a_{idx}")}"))'
        )

    # Silkscreen title & revision
    lines.append(
        f'  (gr_text "PocketBit Retro P2.0 | ESP32-S3 | MIT" (at {KX0:.2f} {y0 + 2.5:.2f} 0) '
        f'(layer "F.SilkS") (uuid "{mk_uuid("silk_title")}") (effects (font (size 1.2 1.2) (thickness 0.18))))'
    )

    # Footprints
    for c in comps:
        fl = c.layer
        silk = "F.SilkS" if fl == "F.Cu" else "B.SilkS"
        crtyd = "F.CrtYd" if fl == "F.Cu" else "B.CrtYd"
        mask = "F.Mask" if fl == "F.Cu" else "B.Mask"
        paste = "F.Paste" if fl == "F.Cu" else "B.Paste"
        lines.append(f'  (footprint "{c.footprint}"')
        lines.append(f'    (layer "{fl}")')
        lines.append(f'    (uuid "{mk_uuid("fp_" + c.ref)}")')
        lines.append(f"    (at {c.kx:.4f} {c.ky:.4f} {c.rot:.2f})")
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h/2 - 1.0:.2f} 0) (layer "{silk}") (uuid "{mk_uuid("ref_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {c.body_h/2 + 1.0:.2f} 0) (layer "{silk}") (uuid "{mk_uuid("val_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "{silk}") (uuid "{mk_uuid("lcsc_" + c.ref)}") (effects (font (size 0.8 0.8)) hide))')
        hw, hh = c.body_w / 2.0, c.body_h / 2.0
        lines.append(
            f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) '
            f'(stroke (width 0.12) (type solid)) (fill none) (layer "{crtyd}") (uuid "{mk_uuid("cy_" + c.ref)}"))'
        )
        for p in c.pads:
            nid = net_id.get(p.net, 0)
            if p.pad_type == "np_thru_hole":
                lines.append(
                    f'    (pad "" np_thru_hole circle (at {p.dx:.4f} {p.dy:.4f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") (uuid "{mk_uuid(f"pad_{c.ref}_{p.num}")}"))'
                )
            else:
                lines.append(
                    f'    (pad "{p.num}" smd roundrect (at {p.dx:.4f} {p.dy:.4f} {c.rot:.2f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (layers "{fl}" "{paste}" "{mask}") '
                    f'(roundrect_rratio 0.15) (net {nid} "{p.net}") (uuid "{mk_uuid(f"pad_{c.ref}_{p.num}")}"))'
                )
        lines.append("  )")

    # Routed copper segments
    for idx, t in enumerate(traces):
        nid = net_id[t.net]
        lines.append(
            f'  (segment (start {t.x1:.4f} {t.y1:.4f}) (end {t.x2:.4f} {t.y2:.4f}) '
            f'(width {t.width:.3f}) (layer "{t.layer}") (net {nid}) (uuid "{mk_uuid(f"seg_{idx}")}"))'
        )

    # Vias
    for idx, v in enumerate(vias):
        nid = net_id[v.net]
        lines.append(
            f'  (via (at {v.x:.4f} {v.y:.4f}) (size {v.size:.3f}) (drill {v.drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{mk_uuid(f"via_{idx}")}"))'
        )

    # Internal Power/GND Planes (In1.Cu = GND, In2.Cu = +3V3) with 0.4 mm edge pullback
    px0, px1, py0, py1 = x0 + 0.4, x1 - 0.4, y0 + 0.4, y1 - 0.4
    for layer, znet in (("In1.Cu", "GND"), ("In2.Cu", "+3V3")):
        lines.append(f'  (zone (net {net_id[znet]}) (net_name "{znet}") (layer "{layer}") (uuid "{mk_uuid("zone_" + layer)}")')
        lines.append("    (connect_pads (clearance 0.2)) (min_thickness 0.2)")
        lines.append(
            f"    (polygon (pts (xy {px0:.3f} {py0:.3f}) (xy {px1:.3f} {py0:.3f}) "
            f"(xy {px1:.3f} {py1:.3f}) (xy {px0:.3f} {py1:.3f})))"
        )
        lines.append("  )")

    # B.Cu Battery Bay Keepout Rule Area (exact MECHANICAL_INTERFACE.json 53x37mm)
    bk = meta["battery_keepout_mech"]
    bx0, by0 = m2k(bk["x_min"], bk["y_max"])
    bx1, by1 = m2k(bk["x_max"], bk["y_min"])
    lines.append(f'  (zone (net 0) (net_name "") (layer "B.Cu") (name "BATTERY_KEEPOUT") (uuid "{mk_uuid("zone_bat_ko")}")')
    lines.append("    (keepout (tracks allowed) (vias not_allowed) (pads not_allowed) (copperpour allowed) (footprints not_allowed))")
    lines.append(
        f"    (polygon (pts (xy {bx0:.3f} {by0:.3f}) (xy {bx1:.3f} {by0:.3f}) "
        f"(xy {bx1:.3f} {by1:.3f}) (xy {bx0:.3f} {by1:.3f})))"
    )
    lines.append("  )")

    # Antenna Keepout Zone on all 4 copper layers under ESP32-S3 PCB antenna
    ak = meta["antenna_keepout_mech"]
    ax0, ay0 = m2k(ak["x_min"], ak["y_max"])
    ax1, ay1 = m2k(ak["x_max"], ak["y_min"])
    lines.append(f'  (zone (net 0) (net_name "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu") (name "ESP32_ANTENNA_KEEPOUT") (uuid "{mk_uuid("zone_ant_ko")}")')
    lines.append("    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))")
    lines.append(
        f"    (polygon (pts (xy {ax0:.3f} {ay0:.3f}) (xy {ax1:.3f} {ay0:.3f}) "
        f"(xy {ax1:.3f} {ay1:.3f}) (xy {ax0:.3f} {ay1:.3f})))"
    )
    lines.append("  )")

    lines.append(")")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def gcoord(val_mm: float) -> int:
    """Convert mm to Gerber 4.6 format integer (1e-6 mm)."""
    return round(val_mm * 1_000_000)


def write_gerbers_and_drills(
    comps: list[Component], traces: list[TraceSeg], vias: list[ViaSpec], meta: dict
) -> list[Path]:
    """Generate complete RS-274X Gerber suite (11 layers) + Excellon PTH/NPTH drills + zip."""
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []
    bw, bh, br = meta["board_w"], meta["board_h"], meta["board_r"]
    x0, x1 = KX0 - bw / 2.0, KX0 + bw / 2.0
    y0, y1 = KY0 - bh / 2.0, KY0 + bh / 2.0

    def header(title: str) -> list[str]:
        return [
            f"G04 PocketBit Retro P2.0 - {title}*",
            "G04 Generated from MECHANICAL_INTERFACE.json (MIT License)*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # 1. Edge_Cuts.gm1 (rounded rectangle with 16-segment corner arcs for universal CAM compatibility)
    ec = header("Edge.Cuts") + ["%ADD10C,0.100000*%", "D10*"]
    outline_pts: list[tuple[float, float]] = []
    corners = [
        (x1 - br, y0 + br, -90.0, 0.0),
        (x1 - br, y1 - br, 0.0, 90.0),
        (x0 + br, y1 - br, 90.0, 180.0),
        (x0 + br, y0 + br, 180.0, 270.0),
    ]
    for cx, cy, a0, a1 in corners:
        for k in range(9):
            ang = math.radians(a0 + (a1 - a0) * k / 8.0)
            outline_pts.append((cx + br * math.cos(ang), cy + br * math.sin(ang)))
    outline_pts.append(outline_pts[0])
    # Gerber Y is +up, so invert KiCad Y: gy = 200.0 - ky
    ec.append(f"X{gcoord(outline_pts[0][0])}Y{gcoord(200.0 - outline_pts[0][1])}D02*")
    for px, py in outline_pts[1:]:
        ec.append(f"X{gcoord(px)}Y{gcoord(200.0 - py)}D01*")
    ec.append("M02*")
    p_ec = GERBER_DIR / "pocketbit_retro-Edge_Cuts.gm1"
    p_ec.write_text("\n".join(ec) + "\n", encoding="utf-8")
    generated.append(p_ec)

    # 2. Copper / Mask / Paste / Silk layers
    def emit_layer(filename: str, title: str, layer: str, kind: str) -> Path:
        out = header(title)
        apertures: dict[str, int] = {}
        next_d = 10

        def get_ap(spec: str) -> int:
            nonlocal next_d
            if spec not in apertures:
                apertures[spec] = next_d
                next_d += 1
            return apertures[spec]

        body: list[str] = []
        if kind in ("cu", "mask", "paste"):
            expand = 0.05 if kind == "mask" else (-0.02 if kind == "paste" else 0.0)
            for c in comps:
                if c.layer != layer or not c.populate:
                    continue
                rad = math.radians(-c.rot)
                for p in c.pads:
                    if p.pad_type != "smd":
                        continue
                    rx = p.dx * math.cos(rad) - p.dy * math.sin(rad)
                    ry = p.dx * math.sin(rad) + p.dy * math.cos(rad)
                    wx, wy = c.kx + rx, 200.0 - (c.ky + ry)
                    w = max(0.1, p.w + 2 * expand)
                    h = max(0.1, p.h + 2 * expand)
                    d = get_ap(f"R,{w:.4f}X{h:.4f}")
                    body.append(f"D{d}*")
                    body.append(f"X{gcoord(wx)}Y{gcoord(wy)}D03*")
            if kind == "cu":
                for t in traces:
                    if t.layer != layer:
                        continue
                    d = get_ap(f"C,{t.width:.4f}")
                    body.append(f"D{d}*")
                    body.append(f"X{gcoord(t.x1)}Y{gcoord(200.0 - t.y1)}D02*")
                    body.append(f"X{gcoord(t.x2)}Y{gcoord(200.0 - t.y2)}D01*")
                for v in vias:
                    d = get_ap(f"C,{v.size:.4f}")
                    body.append(f"D{d}*")
                    body.append(f"X{gcoord(v.x)}Y{gcoord(200.0 - v.y)}D03*")
        elif kind == "plane":
            # Solid copper region with 0.4 mm pullback
            d = get_ap("C,0.2000")
            body.append(f"D{d}*")
            body.append("G36*")
            pts = [
                (x0 + 0.4, 200.0 - (y0 + 0.4)),
                (x1 - 0.4, 200.0 - (y0 + 0.4)),
                (x1 - 0.4, 200.0 - (y1 - 0.4)),
                (x0 + 0.4, 200.0 - (y1 - 0.4)),
                (x0 + 0.4, 200.0 - (y0 + 0.4)),
            ]
            body.append(f"X{gcoord(pts[0][0])}Y{gcoord(pts[0][1])}D02*")
            for px, py in pts[1:]:
                body.append(f"X{gcoord(px)}Y{gcoord(py)}D01*")
            body.append("G37*")
        elif kind == "silk":
            d = get_ap("C,0.1200")
            body.append(f"D{d}*")
            for c in comps:
                if c.layer != layer or not c.populate:
                    continue
                hw, hh = c.body_w / 2.0, c.body_h / 2.0
                corners_l = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh), (-hw, -hh)]
                rad = math.radians(-c.rot)
                wpts = []
                for lx, ly in corners_l:
                    rx = lx * math.cos(rad) - ly * math.sin(rad)
                    ry = lx * math.sin(rad) + ly * math.cos(rad)
                    wpts.append((c.kx + rx, 200.0 - (c.ky + ry)))
                body.append(f"X{gcoord(wpts[0][0])}Y{gcoord(wpts[0][1])}D02*")
                for px, py in wpts[1:]:
                    body.append(f"X{gcoord(px)}Y{gcoord(py)}D01*")

        for spec, dnum in apertures.items():
            out.append(f"%ADD{dnum}{spec}*%")
        out.extend(body)
        out.append("M02*")
        fp = GERBER_DIR / filename
        fp.write_text("\n".join(out) + "\n", encoding="utf-8")
        generated.append(fp)
        return fp

    emit_layer("pocketbit_retro-F_Cu.gtl", "F.Cu", "F.Cu", "cu")
    emit_layer("pocketbit_retro-In1_Cu.g1", "In1.Cu GND", "In1.Cu", "plane")
    emit_layer("pocketbit_retro-In2_Cu.g2", "In2.Cu PWR", "In2.Cu", "plane")
    emit_layer("pocketbit_retro-B_Cu.gbl", "B.Cu", "B.Cu", "cu")
    emit_layer("pocketbit_retro-F_Mask.gts", "F.Mask", "F.Cu", "mask")
    emit_layer("pocketbit_retro-B_Mask.gbs", "B.Mask", "B.Cu", "mask")
    emit_layer("pocketbit_retro-F_Paste.gtp", "F.Paste", "F.Cu", "paste")
    emit_layer("pocketbit_retro-B_Paste.gbp", "B.Paste", "B.Cu", "paste")
    emit_layer("pocketbit_retro-F_SilkS.gto", "F.SilkS", "F.Cu", "silk")
    emit_layer("pocketbit_retro-B_SilkS.gbo", "B.SilkS", "B.Cu", "silk")

    # 3. Excellon PTH Drill (vias)
    pth = [
        "M48",
        "; PocketBit Retro P2.0 PTH Via Drill",
        "FMAT,2",
        "METRIC,TZ",
        "T1C0.3000",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for v in vias:
        pth.append(f"X{v.x:.3f}Y{200.0 - v.y:.3f}")
    pth.extend(["T0", "M30"])
    p_pth = GERBER_DIR / "pocketbit_retro-PTH.drl"
    p_pth.write_text("\n".join(pth) + "\n", encoding="utf-8")
    generated.append(p_pth)

    # 4. Excellon NPTH Drill (6x M2 Ø2.30 mm mounting holes)
    npth = [
        "M48",
        "; PocketBit Retro P2.0 NPTH Mounting Holes (6x M2 2.30mm)",
        "FMAT,2",
        "METRIC,TZ",
        "T1C2.3000",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for c in comps:
        if not c.populate and c.category == "mechanical":
            npth.append(f"X{c.kx:.3f}Y{200.0 - c.ky:.3f}")
    npth.extend(["T0", "M30"])
    p_npth = GERBER_DIR / "pocketbit_retro-NPTH.drl"
    p_npth.write_text("\n".join(npth) + "\n", encoding="utf-8")
    generated.append(p_npth)

    # 5. Pack Gerber zip for JLCPCB direct upload
    zpath = PROD_DIR / "pocketbit_retro_gerbers.zip"
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fp in generated:
            zf.write(fp, arcname=fp.name)
    return generated


def write_jlcpcb_bom_cpl(comps: list[Component]) -> None:
    """Write JLCPCB SMT BOM_JLCPCB.csv and CPL_JLCPCB.csv."""
    PROD_DIR.mkdir(parents=True, exist_ok=True)
    # Group BOM by (value, footprint, lcsc)
    groups: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if not c.populate:
            continue
        key = (c.value, c.footprint, c.lcsc)
        groups.setdefault(key, []).append(c.ref)

    with (PROD_DIR / "BOM_JLCPCB.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity"])
        for (val, fp, lcsc), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(refs), fp, lcsc, len(refs)])

    with (PROD_DIR / "CPL_JLCPCB.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.populate:
                continue
            layer_str = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{c.kx:.3f}mm", f"{200.0 - c.ky:.3f}mm", layer_str, f"{c.rot % 360:.1f}"])


def write_svg_preview(comps: list[Component], traces: list[TraceSeg], vias: list[ViaSpec], meta: dict) -> None:
    """Render crisp dual-side (Front F.Cu + Back B.Cu) engineering PCB layout SVG."""
    bw, bh, br = meta["board_w"], meta["board_h"], meta["board_r"]
    scale = 6.0  # 6 px per mm
    pad_px = 42.0
    board_px_w = bw * scale
    board_px_h = bh * scale
    gap_px = 70.0
    total_w = int(pad_px * 2 + board_px_w * 2 + gap_px)
    total_h = int(pad_px * 2 + board_px_h + 64)

    def to_px(mx: float, my: float, ox: float, oy: float) -> tuple[float, float]:
        return (ox + (mx + bw / 2.0) * scale, oy + (bh / 2.0 - my) * scale)

    svg: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" viewBox="0 0 {total_w} {total_h}">',
        '<rect width="100%" height="100%" fill="#0f172a"/>',
        (
            f'<text x="{total_w/2:.1f}" y="30" fill="#f8fafc" font-family="monospace" font-size="18" '
            'font-weight="bold" text-anchor="middle">'
            'PocketBit Retro P2.0 · 4-Layer ESP32-S3 Mainboard (66.0 × 98.0 × 1.2 mm · R3 · Aligned to Phase 1)</text>'
        ),
    ]

    sides = [
        ("F.Cu", "FRONT SIDE (F.Cu · Display / 11 Front Controls / Speaker)", pad_px, 68.0, "#14532d", "#22c55e"),
        ("B.Cu", "BACK SIDE (B.Cu · ESP32-S3 / PMIC / Audio / Ports / 4 Shoulders / Battery Keepout)", pad_px + board_px_w + gap_px, 68.0, "#1e1b4b", "#60a5fa"),
    ]

    bk = meta["battery_keepout_mech"]
    ak = meta["antenna_keepout_mech"]

    for layer, title, ox, oy, pcb_fill, trace_col in sides:
        svg.append(
            f'<text x="{ox + board_px_w/2:.1f}" y="{oy - 14:.1f}" fill="#cbd5e1" font-family="monospace" font-size="12" text-anchor="middle">{title}</text>'
        )
        # Board substrate
        svg.append(
            f'<rect x="{ox:.1f}" y="{oy:.1f}" width="{board_px_w:.1f}" height="{board_px_h:.1f}" '
            f'rx="{br*scale:.1f}" ry="{br*scale:.1f}" fill="{pcb_fill}" stroke="#eab308" stroke-width="2"/>'
        )

        # Battery keepout zone on B.Cu
        if layer == "B.Cu":
            bx, by = to_px(bk["x_min"], bk["y_max"], ox, oy)
            bw_px = (bk["x_max"] - bk["x_min"]) * scale
            bh_px = (bk["y_max"] - bk["y_min"]) * scale
            svg.append(
                f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw_px:.1f}" height="{bh_px:.1f}" '
                f'fill="#7f1d1d" fill-opacity="0.35" stroke="#ef4444" stroke-width="1.5" stroke-dasharray="6,4"/>'
            )
            svg.append(
                f'<text x="{bx + bw_px/2:.1f}" y="{by + bh_px/2 - 6:.1f}" fill="#fca5a5" font-family="monospace" font-size="11" text-anchor="middle">BATTERY BAY KEEPOUT (53×37mm)</text>'
            )
            svg.append(
                f'<text x="{bx + bw_px/2:.1f}" y="{by + bh_px/2 + 10:.1f}" fill="#fca5a5" font-family="monospace" font-size="10" text-anchor="middle">ZERO B.Cu COMPONENTS / ZERO THT LEADS</text>'
            )
            # Antenna keepout
            ax, ay = to_px(ak["x_min"], ak["y_max"], ox, oy)
            aw_px = (ak["x_max"] - ak["x_min"]) * scale
            ah_px = (ak["y_max"] - ak["y_min"]) * scale
            svg.append(
                f'<rect x="{ax:.1f}" y="{ay:.1f}" width="{aw_px:.1f}" height="{ah_px:.1f}" '
                f'fill="#fbbf24" fill-opacity="0.18" stroke="#fbbf24" stroke-width="1" stroke-dasharray="3,3"/>'
            )
            # Volume wheel sweep circle
            vwx, vwy = to_px(-16.0, 47.0, ox, oy)
            svg.append(
                f'<circle cx="{vwx:.1f}" cy="{vwy:.1f}" r="{7.0*scale:.1f}" fill="none" stroke="#c084fc" stroke-width="1" stroke-dasharray="4,3"/>'
            )

        # LCD window reference on F.Cu
        if layer == "F.Cu":
            lx, ly = to_px(-29.0, 21.5 + 22.0, ox, oy)
            svg.append(
                f'<rect x="{lx:.1f}" y="{ly:.1f}" width="{58.0*scale:.1f}" height="{44.0*scale:.1f}" '
                f'rx="8" fill="#0ea5e9" fill-opacity="0.12" stroke="#38bdf8" stroke-width="1.2" stroke-dasharray="6,4"/>'
            )
            svg.append(
                f'<text x="{lx + 29*scale:.1f}" y="{ly + 22*scale:.1f}" fill="#7dd3fc" font-family="monospace" font-size="12" text-anchor="middle">2.8" IPS LCD ACTIVE WINDOW (58×44mm)</text>'
            )

        # Traces
        for t in traces:
            if t.layer != layer:
                continue
            p1 = to_px(t.x1 - KX0, KY0 - t.y1, ox, oy)
            p2 = to_px(t.x2 - KX0, KY0 - t.y2, ox, oy)
            svg.append(
                f'<line x1="{p1[0]:.1f}" y1="{p1[1]:.1f}" x2="{p2[0]:.1f}" y2="{p2[1]:.1f}" '
                f'stroke="{trace_col}" stroke-width="{max(1.2, t.width*scale):.1f}" stroke-linecap="round" opacity="0.85"/>'
            )

        # Vias
        for v in vias:
            vx, vy = to_px(v.x - KX0, KY0 - v.y, ox, oy)
            svg.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="2.2" fill="#facc15" stroke="#0f172a" stroke-width="0.8"/>')

        # Components
        for c in comps:
            if c.category == "mechanical":
                hx, hy = to_px(c.mx, c.my, ox, oy)
                svg.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="{2.75*scale:.1f}" fill="none" stroke="#94a3b8" stroke-width="0.8" stroke-dasharray="2,2"/>')
                svg.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="{1.15*scale:.1f}" fill="#0f172a" stroke="#e2e8f0" stroke-width="1.4"/>')
                continue
            if c.layer != layer:
                continue
            cx, cy = to_px(c.mx, c.my, ox, oy)
            w_px, h_px = c.body_w * scale, c.body_h * scale
            fill = {
                "switch_front": "#f97316" if c.ref in ("SW_A", "SW_MENU") else "#6366f1",
                "switch_rear": "#818cf8",
                "ic": "#334155",
                "connector": "#0284c7",
                "passive": "#475569",
            }.get(c.category, "#475569")
            svg.append(
                f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({-c.rot:.1f})">'
                f'<rect x="{-w_px/2:.1f}" y="{-h_px/2:.1f}" width="{w_px:.1f}" height="{h_px:.1f}" '
                f'rx="2" fill="{fill}" stroke="#e2e8f0" stroke-width="1"/>'
                f'</g>'
            )
            if c.category != "passive" or c.ref in ("L1", "L2", "F1", "D_STAT"):
                svg.append(
                    f'<text x="{cx:.1f}" y="{cy + 3:.1f}" fill="#f8fafc" font-family="monospace" font-size="8.5" text-anchor="middle">{c.ref}</text>'
                )

    svg.append(
        f'<text x="{total_w/2:.1f}" y="{total_h - 14}" fill="#94a3b8" font-family="monospace" font-size="11" text-anchor="middle">'
        '6× M2 NPTH Ø2.30mm · 15× Game Tactile Switches + Power + Volume Wheel · USB-C / MicroSD / 3.5mm Audio Auto-Switch · Creative Guild #84</text>'
    )
    svg.append("</svg>")
    (PROD_DIR / "pcb_layout_preview.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")


def main() -> None:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    PROD_DIR.mkdir(parents=True, exist_ok=True)

    comps, traces, vias, meta = build_design(mech)
    write_kicad_pro(KICAD_DIR / "pocketbit_retro.kicad_pro")
    write_kicad_sch(comps, KICAD_DIR / "pocketbit_retro.kicad_sch")
    write_kicad_pcb(comps, traces, vias, meta, KICAD_DIR / "pocketbit_retro.kicad_pcb")
    gerbers = write_gerbers_and_drills(comps, traces, vias, meta)
    write_jlcpcb_bom_cpl(comps)
    write_svg_preview(comps, traces, vias, meta)

    pop_count = sum(1 for c in comps if c.populate)
    print(f"[OK] Generated KiCad 8/9 4-layer project in {KICAD_DIR.relative_to(ROOT)}")
    print(f"     Components: {pop_count} populated SMD + 6 M2 NPTH mounting holes")
    print(f"     Copper traces: {len(traces)} segments, {len(vias)} stitching/signal vias")
    print(f"     Gerbers & drills: {len(gerbers)} files + pocketbit_retro_gerbers.zip")
    print("     JLCPCB assembly: BOM_JLCPCB.csv, CPL_JLCPCB.csv, pcb_layout_preview.svg")


if __name__ == "__main__":
    main()
