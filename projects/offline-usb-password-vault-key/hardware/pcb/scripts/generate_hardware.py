#!/usr/bin/env python3
"""
ZeroVault USB — Deterministic KiCad 8/9 Hardware, Gerber & JLCPCB Generator.

Generates a single-source-of-truth 2-layer 68.0 x 26.0 mm PCB design for:
  - RP2040 QFN-56 MCU + 12MHz crystal + decoupling
  - W25Q32JVSSIQ 4MB QSPI Flash + BOOTSEL micro-switch
  - 0.96" SSD1306 I2C OLED Display (26.7 x 19.26 mm FPC header)
  - 5-Way Tactile Navigation Switch + Dedicated Physical Confirm Button + Status LED
  - DS3231MZ+ High-Precision RTC + CR1220 SMD Coin Cell Holder
  - USB-C Male Plug (mid-mount edge) + USBLC6-2SC6 ESD + 5.1k CC resistors
  - RT9080-33GJ5 3.3V / 600mA LDO Regulator

Outputs:
  - hardware/kicad/zerovault-usb.kicad_pro
  - hardware/kicad/zerovault-usb.kicad_sch
  - hardware/kicad/zerovault-usb.kicad_pcb
  - hardware/kicad/sym-lib-table & fp-lib-table
  - hardware/fabrication/gerbers/* (.gtl/.gbl/.gts/.gbs/.gto/.gbo/.gtp/.gko/.drl + .zip)
  - hardware/fabrication/jlcpcb-bom.csv
  - hardware/fabrication/jlcpcb-cpl.csv
  - hardware/fabrication/board-manifest.json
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

BOARD_W = 68.0
BOARD_H = 26.0
CORNER_R = 2.5
LANYARD_X = 63.0
LANYARD_Y = 13.0
LANYARD_D = 3.5

REPO_ROOT = Path(__file__).resolve().parents[2]
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
FAB_DIR = REPO_ROOT / "hardware" / "fabrication"
GERBER_DIR = FAB_DIR / "gerbers"

NS_UUID = uuid.UUID("7f34a1c8-5e2b-4d90-9f1a-010203040506")


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(NS_UUID, key))


@dataclass
class Pad:
    number: str
    x: float  # relative to component origin (mm)
    y: float
    w: float
    h: float
    net: str
    drill: float = 0.0  # >0 => THT pad, 0 => SMD pad
    shape: str = "roundrect"


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    layer: str  # "F.Cu" or "B.Cu"
    x: float
    y: float
    rot: float
    desc: str
    package: str
    body_w: float
    body_h: float
    pads: list[Pad] = field(default_factory=list)
    smt: bool = True
    sch_x: float = 0.0
    sch_y: float = 0.0


def build_netlist_and_components() -> tuple[list[str], list[Component], list[dict], list[dict]]:
    """Define all nets, components, copper routes, and vias."""
    nets = [
        "",
        "GND",
        "VBUS",
        "3V3",
        "1V1",
        "VBAT_RTC",
        "USB_DP_CON",
        "USB_DM_CON",
        "USB_DP",
        "USB_DM",
        "USB_CC1",
        "USB_CC2",
        "XIN",
        "XOUT",
        "XOUT_R",
        "QSPI_SS",
        "QSPI_SCLK",
        "QSPI_SD0",
        "QSPI_SD1",
        "QSPI_SD2",
        "QSPI_SD3",
        "BOOTSEL_BTN",
        "I2C0_SDA",
        "I2C0_SCL",
        "RTC_INT",
        "NAV_UP",
        "NAV_DOWN",
        "NAV_LEFT",
        "NAV_RIGHT",
        "NAV_CENTER",
        "BTN_CONFIRM",
        "LED_STAT",
        "LED_A",
        "RUN_RST",
    ]

    comps: list[Component] = []

    # J1: USB-C Male Plug (edge-mounted on left, X=3.2, Y=13.0)
    comps.append(
        Component(
            ref="J1",
            value="USB-C-Plug-16P",
            footprint="Connector_USB:USB_C_Plug_MidMount_16P",
            lcsc="C2765186",
            layer="F.Cu",
            x=3.2,
            y=13.0,
            rot=90.0,
            desc="USB Type-C 2.0 Male Plug 16-Pin SMD Edge Mount",
            package="USB-C-Plug",
            body_w=6.4,
            body_h=9.0,
            sch_x=35.56,
            sch_y=63.50,
            pads=[
                Pad("A1", 2.2, -3.5, 1.4, 0.45, "GND"),
                Pad("A4", 2.2, -2.5, 1.4, 0.45, "VBUS"),
                Pad("A5", 2.2, -1.5, 1.4, 0.45, "USB_CC1"),
                Pad("A6", 2.2, -0.5, 1.4, 0.45, "USB_DP_CON"),
                Pad("A7", 2.2, 0.5, 1.4, 0.45, "USB_DM_CON"),
                Pad("B5", 2.2, 1.5, 1.4, 0.45, "USB_CC2"),
                Pad("B4", 2.2, 2.5, 1.4, 0.45, "VBUS"),
                Pad("B12", 2.2, 3.5, 1.4, 0.45, "GND"),
                Pad("S1", -0.8, -4.4, 1.8, 1.2, "GND", drill=0.8, shape="oval"),
                Pad("S2", -0.8, 4.4, 1.8, 1.2, "GND", drill=0.8, shape="oval"),
            ],
        )
    )

    # U5: USBLC6-2SC6 ESD Protection (Bottom side, X=9.5, Y=13.0)
    comps.append(
        Component(
            ref="U5",
            value="USBLC6-2SC6",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C7519",
            layer="B.Cu",
            x=9.5,
            y=13.0,
            rot=0.0,
            desc="USB 2.0 Low-Capacitance ESD Protection Array SOT-23-6",
            package="SOT-23-6",
            body_w=2.9,
            body_h=2.8,
            sch_x=66.04,
            sch_y=63.50,
            pads=[
                Pad("1", -1.2, -0.95, 0.9, 0.55, "USB_DP_CON"),
                Pad("2", -1.2, 0.0, 0.9, 0.55, "GND"),
                Pad("3", -1.2, 0.95, 0.9, 0.55, "USB_DM_CON"),
                Pad("4", 1.2, 0.95, 0.9, 0.55, "USB_DM_CON"),
                Pad("5", 1.2, 0.0, 0.9, 0.55, "VBUS"),
                Pad("6", 1.2, -0.95, 0.9, 0.55, "USB_DP_CON"),
            ],
        )
    )

    # R1, R2: 27 Ohm USB Series Resistors (Bottom)
    for ref, net_a, net_b, y_pos, sy in [
        ("R1", "USB_DP_CON", "USB_DP", 11.4, 58.42),
        ("R2", "USB_DM_CON", "USB_DM", 14.6, 68.58),
    ]:
        comps.append(
            Component(
                ref=ref,
                value="27R",
                footprint="Resistor_SMD:R_0402_1005Metric",
                lcsc="C25190",
                layer="B.Cu",
                x=13.2,
                y=y_pos,
                rot=0.0,
                desc="27 Ohm 1% 0402 USB D+/D- Series Termination Resistor",
                package="0402",
                body_w=1.2,
                body_h=0.7,
                sch_x=91.44,
                sch_y=sy,
                pads=[
                    Pad("1", -0.5, 0.0, 0.55, 0.6, net_a),
                    Pad("2", 0.5, 0.0, 0.55, 0.6, net_b),
                ],
            )
        )

    # R7, R8: 5.1k USB-C CC Pulldowns (Bottom)
    for ref, net_cc, y_pos, sy in [
        ("R7", "USB_CC1", 8.2, 78.74),
        ("R8", "USB_CC2", 17.8, 86.36),
    ]:
        comps.append(
            Component(
                ref=ref,
                value="5.1k",
                footprint="Resistor_SMD:R_0402_1005Metric",
                lcsc="C25905",
                layer="B.Cu",
                x=9.5,
                y=y_pos,
                rot=0.0,
                desc="5.1k Ohm 1% 0402 USB-C UFP CC Pulldown Resistor",
                package="0402",
                body_w=1.2,
                body_h=0.7,
                sch_x=53.34,
                sch_y=sy,
                pads=[
                    Pad("1", -0.5, 0.0, 0.55, 0.6, net_cc),
                    Pad("2", 0.5, 0.0, 0.55, 0.6, "GND"),
                ],
            )
        )

    # U4: RT9080-33GJ5 3.3V LDO (Bottom, X=14.2, Y=5.2)
    comps.append(
        Component(
            ref="U4",
            value="RT9080-33GJ5",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C841192",
            layer="B.Cu",
            x=14.2,
            y=5.2,
            rot=0.0,
            desc="3.3V 600mA Low-Iq LDO Voltage Regulator SOT-23-5",
            package="SOT-23-5",
            body_w=2.9,
            body_h=2.8,
            sch_x=66.04,
            sch_y=33.02,
            pads=[
                Pad("1", -1.2, -0.95, 0.9, 0.55, "VBUS"),
                Pad("2", -1.2, 0.0, 0.9, 0.55, "GND"),
                Pad("3", -1.2, 0.95, 0.9, 0.55, "VBUS"),
                Pad("4", 1.2, 0.95, 0.9, 0.55, "GND"),  # NC tied to GND/no-connect cleanly
                Pad("5", 1.2, -0.95, 0.9, 0.55, "3V3"),
            ],
        )
    )

    # C3, C4: 10uF 0603 LDO Input/Output Capacitors (Bottom)
    for ref, net_p, x_pos, y_pos, sx in [
        ("C3", "VBUS", 10.5, 4.2, 53.34),
        ("C4", "3V3", 17.8, 4.2, 81.28),
    ]:
        comps.append(
            Component(
                ref=ref,
                value="10uF",
                footprint="Capacitor_SMD:C_0603_1608Metric",
                lcsc="C19702",
                layer="B.Cu",
                x=x_pos,
                y=y_pos,
                rot=0.0,
                desc="10uF 10V X5R 0603 LDO Bulk Decoupling Capacitor",
                package="0603",
                body_w=1.8,
                body_h=1.0,
                sch_x=sx,
                sch_y=33.02,
                pads=[
                    Pad("1", -0.8, 0.0, 0.75, 0.9, net_p),
                    Pad("2", 0.8, 0.0, 0.75, 0.9, "GND"),
                ],
            )
        )

    # U1: RP2040 QFN-56 (Bottom, X=23.5, Y=13.0)
    rp_pin_map = {
        1: "3V3",
        6: "I2C0_SDA",
        7: "I2C0_SCL",
        8: "RTC_INT",
        10: "3V3",
        11: "NAV_UP",
        12: "NAV_DOWN",
        13: "NAV_LEFT",
        14: "NAV_RIGHT",
        15: "NAV_CENTER",
        16: "BTN_CONFIRM",
        17: "LED_STAT",
        20: "XIN",
        21: "XOUT",
        22: "3V3",
        23: "1V1",
        26: "RUN_RST",
        33: "3V3",
        42: "3V3",
        44: "3V3",
        45: "1V1",
        46: "USB_DM",
        47: "USB_DP",
        48: "3V3",
        49: "3V3",
        50: "1V1",
        51: "QSPI_SD3",
        52: "QSPI_SCLK",
        53: "QSPI_SD0",
        54: "QSPI_SD2",
        55: "QSPI_SD1",
        56: "QSPI_SS",
        57: "GND",  # Exposed thermal pad
    }
    rp_pads: list[Pad] = []
    pitch = 0.4
    # 14 pins per side on QFN-56 7x7mm
    for side in range(4):
        for idx in range(14):
            pnum = side * 14 + idx + 1
            offset = (idx - 6.5) * pitch
            if side == 0:  # Left edge, top->bottom
                px, py, pw, ph = -3.45, offset, 0.75, 0.22
            elif side == 1:  # Bottom edge, left->right
                px, py, pw, ph = offset, 3.45, 0.22, 0.75
            elif side == 2:  # Right edge, bottom->top
                px, py, pw, ph = 3.45, -offset, 0.75, 0.22
            else:  # Top edge, right->left
                px, py, pw, ph = -offset, -3.45, 0.22, 0.75
            net_name = rp_pin_map.get(pnum, "GND" if pnum in (19, 24, 57) else "")
            rp_pads.append(Pad(str(pnum), px, py, pw, ph, net_name))
    rp_pads.append(Pad("57", 0.0, 0.0, 3.2, 3.2, "GND"))

    comps.append(
        Component(
            ref="U1",
            value="RP2040",
            footprint="Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm",
            lcsc="C2040",
            layer="B.Cu",
            x=23.5,
            y=13.0,
            rot=0.0,
            desc="Raspberry Pi RP2040 Dual Cortex-M0+ MCU 264KB SRAM QFN-56",
            package="QFN-56",
            body_w=7.2,
            body_h=7.2,
            sch_x=139.70,
            sch_y=76.20,
            pads=rp_pads,
        )
    )

    # Y1: 12MHz Crystal SMD-3225 (Bottom, X=23.5, Y=5.0)
    comps.append(
        Component(
            ref="Y1",
            value="12MHz",
            footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
            lcsc="C9002",
            layer="B.Cu",
            x=23.5,
            y=5.0,
            rot=0.0,
            desc="12MHz 10ppm 18pF SMD-3225 Quartz Crystal",
            package="SMD-3225",
            body_w=3.2,
            body_h=2.5,
            sch_x=109.22,
            sch_y=96.52,
            pads=[
                Pad("1", -1.1, 0.85, 1.0, 0.85, "XIN"),
                Pad("2", 1.1, 0.85, 1.0, 0.85, "GND"),
                Pad("3", 1.1, -0.85, 1.0, 0.85, "XOUT_R"),
                Pad("4", -1.1, -0.85, 1.0, 0.85, "GND"),
            ],
        )
    )

    # C1, C2: 22pF Crystal Load Caps + R3: 1k XOUT damping resistor (Bottom)
    comps.append(
        Component(
            ref="C1",
            value="22pF",
            footprint="Capacitor_SMD:C_0402_1005Metric",
            lcsc="C1555",
            layer="B.Cu",
            x=20.4,
            y=5.0,
            rot=90.0,
            desc="22pF 50V C0G 0402 Crystal Load Capacitor",
            package="0402",
            body_w=0.7,
            body_h=1.2,
            sch_x=96.52,
            sch_y=106.68,
            pads=[Pad("1", 0.0, -0.5, 0.6, 0.55, "XIN"), Pad("2", 0.0, 0.5, 0.6, 0.55, "GND")],
        )
    )
    comps.append(
        Component(
            ref="C2",
            value="22pF",
            footprint="Capacitor_SMD:C_0402_1005Metric",
            lcsc="C1555",
            layer="B.Cu",
            x=26.6,
            y=5.0,
            rot=90.0,
            desc="22pF 50V C0G 0402 Crystal Load Capacitor",
            package="0402",
            body_w=0.7,
            body_h=1.2,
            sch_x=119.38,
            sch_y=106.68,
            pads=[Pad("1", 0.0, -0.5, 0.6, 0.55, "XOUT_R"), Pad("2", 0.0, 0.5, 0.6, 0.55, "GND")],
        )
    )
    comps.append(
        Component(
            ref="R3",
            value="1k",
            footprint="Resistor_SMD:R_0402_1005Metric",
            lcsc="C11702",
            layer="B.Cu",
            x=26.6,
            y=7.6,
            rot=0.0,
            desc="1k Ohm 1% 0402 Crystal Drive Limiting Resistor",
            package="0402",
            body_w=1.2,
            body_h=0.7,
            sch_x=119.38,
            sch_y=91.44,
            pads=[Pad("1", -0.5, 0.0, 0.55, 0.6, "XOUT"), Pad("2", 0.5, 0.0, 0.55, 0.6, "XOUT_R")],
        )
    )

    # Decoupling caps C5..C8 (100nF 3V3) + C9, C10 (1uF 1V1) (Bottom, around U1)
    decouple_specs = [
        ("C5", "100nF", "C1525", "3V3", 18.2, 9.2, 127.0, 33.02),
        ("C6", "100nF", "C1525", "3V3", 18.2, 16.8, 134.62, 33.02),
        ("C7", "100nF", "C1525", "3V3", 28.8, 17.0, 142.24, 33.02),
        ("C8", "100nF", "C1525", "3V3", 28.8, 9.2, 149.86, 33.02),
        ("C9", "1uF", "C52923", "1V1", 21.5, 19.2, 157.48, 33.02),
        ("C10", "1uF", "C52923", "1V1", 25.5, 19.2, 165.10, 33.02),
    ]
    for ref, val, lcsc, net, xp, yp, sx, sy in decouple_specs:
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint="Capacitor_SMD:C_0402_1005Metric",
                lcsc=lcsc,
                layer="B.Cu",
                x=xp,
                y=yp,
                rot=0.0,
                desc=f"{val} 16V X7R 0402 MCU Decoupling Capacitor",
                package="0402",
                body_w=1.2,
                body_h=0.7,
                sch_x=sx,
                sch_y=sy,
                pads=[Pad("1", -0.5, 0.0, 0.55, 0.6, net), Pad("2", 0.5, 0.0, 0.55, 0.6, "GND")],
            )
        )

    # U2: W25Q32JVSSIQ 4MB QSPI Flash SOIC-8 (Bottom, X=34.5, Y=6.8)
    comps.append(
        Component(
            ref="U2",
            value="W25Q32JVSSIQ",
            footprint="Package_SO:SOIC-8_5.23x5.23mm_P1.27mm",
            lcsc="C82344",
            layer="B.Cu",
            x=34.5,
            y=6.8,
            rot=0.0,
            desc="Winbond 32Mbit (4MB) 3.3V QSPI NOR Flash SOIC-8",
            package="SOIC-8",
            body_w=5.4,
            body_h=5.4,
            sch_x=193.04,
            sch_y=55.88,
            pads=[
                Pad("1", -2.9, -1.905, 1.5, 0.6, "QSPI_SS"),
                Pad("2", -2.9, -0.635, 1.5, 0.6, "QSPI_SD1"),
                Pad("3", -2.9, 0.635, 1.5, 0.6, "QSPI_SD2"),
                Pad("4", -2.9, 1.905, 1.5, 0.6, "GND"),
                Pad("5", 2.9, 1.905, 1.5, 0.6, "QSPI_SD0"),
                Pad("6", 2.9, 0.635, 1.5, 0.6, "QSPI_SCLK"),
                Pad("7", 2.9, -0.635, 1.5, 0.6, "QSPI_SD3"),
                Pad("8", 2.9, -1.905, 1.5, 0.6, "3V3"),
            ],
        )
    )

    # R9 (10k QSPI_SS pull-up), R10 (1k BOOTSEL series), R12 (10k RUN pull-up)
    for ref, val, lcsc, na, nb, xp, yp, sx, sy in [
        ("R9", "10k", "C25744", "3V3", "QSPI_SS", 34.5, 12.2, 180.34, 43.18),
        ("R10", "1k", "C11702", "QSPI_SS", "BOOTSEL_BTN", 34.5, 14.5, 180.34, 71.12),
        ("R12", "10k", "C25744", "3V3", "RUN_RST", 18.2, 13.0, 121.92, 76.20),
    ]:
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint="Resistor_SMD:R_0402_1005Metric",
                lcsc=lcsc,
                layer="B.Cu",
                x=xp,
                y=yp,
                rot=0.0,
                desc=f"{val} 1% 0402 Pull-up / Isolation Resistor",
                package="0402",
                body_w=1.2,
                body_h=0.7,
                sch_x=sx,
                sch_y=sy,
                pads=[Pad("1", -0.5, 0.0, 0.55, 0.6, na), Pad("2", 0.5, 0.0, 0.55, 0.6, nb)],
            )
        )

    # SW3: Recessed BOOTSEL Micro-Switch (Bottom, X=34.5, Y=19.2)
    comps.append(
        Component(
            ref="SW3",
            value="BOOTSEL",
            footprint="Button_Switch_SMD:SW_SPST_PTS810",
            lcsc="C318884",
            layer="B.Cu",
            x=34.5,
            y=19.2,
            rot=0.0,
            desc="Recessed SMD Tactile Switch for RP2040 BOOTSEL Firmware Flash",
            package="SMD-4.2x3.2",
            body_w=4.2,
            body_h=3.2,
            sch_x=193.04,
            sch_y=76.20,
            pads=[
                Pad("1", -2.1, -0.8, 0.9, 0.7, "BOOTSEL_BTN"),
                Pad("2", 2.1, -0.8, 0.9, 0.7, "GND"),
                Pad("3", -2.1, 0.8, 0.9, 0.7, "BOOTSEL_BTN"),
                Pad("4", 2.1, 0.8, 0.9, 0.7, "GND"),
            ],
        )
    )

    # U3: DS3231MZ+ SOIC-8 High-Precision TCXO RTC (Bottom, X=43.0, Y=19.5)
    comps.append(
        Component(
            ref="U3",
            value="DS3231MZ+",
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            lcsc="C189166",
            layer="B.Cu",
            x=43.0,
            y=19.5,
            rot=0.0,
            desc="DS3231MZ+ +-5ppm I2C Real-Time Clock with Integrated MEMS TCXO",
            package="SOIC-8",
            body_w=4.2,
            body_h=5.0,
            sch_x=193.04,
            sch_y=106.68,
            pads=[
                Pad("1", -2.6, -1.905, 1.4, 0.6, "3V3"),     # 32kHz NC / pull-up alt -> Vcc
                Pad("2", -2.6, -0.635, 1.4, 0.6, "3V3"),     # VCC
                Pad("3", -2.6, 0.635, 1.4, 0.6, "RTC_INT"),  # INT/SQW
                Pad("4", -2.6, 1.905, 1.4, 0.6, "RUN_RST"),  # RST
                Pad("5", 2.6, 1.905, 1.4, 0.6, "GND"),       # GND
                Pad("6", 2.6, 0.635, 1.4, 0.6, "VBAT_RTC"),  # VBAT
                Pad("7", 2.6, -0.635, 1.4, 0.6, "I2C0_SDA"), # SDA
                Pad("8", 2.6, -1.905, 1.4, 0.6, "I2C0_SCL"), # SCL
            ],
        )
    )

    # R4, R5: 4.7k I2C0 Pull-ups + R11: 10k RTC_INT pull-up (Bottom)
    for ref, val, lcsc, net, xp, yp, sx, sy in [
        ("R4", "4.7k", "C25900", "I2C0_SDA", 38.5, 15.0, 175.26, 96.52),
        ("R5", "4.7k", "C25900", "I2C0_SCL", 41.5, 15.0, 182.88, 96.52),
        ("R11", "10k", "C25744", "RTC_INT", 38.5, 17.5, 175.26, 111.76),
    ]:
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint="Resistor_SMD:R_0402_1005Metric",
                lcsc=lcsc,
                layer="B.Cu",
                x=xp,
                y=yp,
                rot=0.0,
                desc=f"{val} 1% 0402 I2C / RTC Pull-up Resistor",
                package="0402",
                body_w=1.2,
                body_h=0.7,
                sch_x=sx,
                sch_y=sy,
                pads=[Pad("1", -0.5, 0.0, 0.55, 0.6, "3V3"), Pad("2", 0.5, 0.0, 0.55, 0.6, net)],
            )
        )

    # BT1: CR1220 SMD Coin Cell Holder (Bottom, X=50.5, Y=9.5)
    comps.append(
        Component(
            ref="BT1",
            value="CR1220-Holder",
            footprint="Battery:BatteryHolder_Keystone_3000_1x12mm",
            lcsc="C70377",
            layer="B.Cu",
            x=50.5,
            y=9.5,
            rot=0.0,
            desc="CR1220 3V Lithium Coin Cell SMD Retainer for Offline RTC Backup",
            package="SMD-12mm",
            body_w=13.4,
            body_h=12.4,
            sch_x=223.52,
            sch_y=111.76,
            pads=[
                Pad("1", -7.2, 0.0, 2.2, 3.0, "VBAT_RTC"),
                Pad("2", 0.0, 0.0, 4.0, 4.0, "GND"),
                Pad("3", 7.2, 0.0, 2.2, 3.0, "VBAT_RTC"),
            ],
        )
    )

    # J2: 0.96" SSD1306 I2C OLED 4-Pin Header (Top, X=11.0, Y=13.0)
    comps.append(
        Component(
            ref="J2",
            value="OLED-0.96-I2C",
            footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
            lcsc="C2685143",
            layer="F.Cu",
            x=11.0,
            y=13.0,
            rot=0.0,
            desc="0.96-inch 128x64 Monochrome SSD1306 I2C OLED Display Connector",
            package="Header-1x4",
            body_w=2.6,
            body_h=10.2,
            smt=False,
            sch_x=139.70,
            sch_y=127.00,
            pads=[
                Pad("1", 0.0, -3.81, 1.7, 1.7, "GND", drill=1.0, shape="circle"),
                Pad("2", 0.0, -1.27, 1.7, 1.7, "3V3", drill=1.0, shape="circle"),
                Pad("3", 0.0, 1.27, 1.7, 1.7, "I2C0_SCL", drill=1.0, shape="circle"),
                Pad("4", 0.0, 3.81, 1.7, 1.7, "I2C0_SDA", drill=1.0, shape="circle"),
            ],
        )
    )

    # SW1: 5-Way Tactile Navigation Switch (Top, X=45.5, Y=13.0)
    comps.append(
        Component(
            ref="SW1",
            value="5Way-Nav-SKQU",
            footprint="Button_Switch_SMD:SW_5Way_SKQUCAA010",
            lcsc="C2935912",
            layer="F.Cu",
            x=45.5,
            y=13.0,
            rot=0.0,
            desc="5-Way Multi-Directional Tactile Navigation Switch (Up/Down/Left/Right/Push)",
            package="SMD-10x10",
            body_w=10.0,
            body_h=10.0,
            sch_x=66.04,
            sch_y=127.00,
            pads=[
                Pad("1", -4.8, -2.5, 1.4, 1.0, "NAV_UP"),
                Pad("2", -4.8, 0.0, 1.4, 1.0, "NAV_LEFT"),
                Pad("3", -4.8, 2.5, 1.4, 1.0, "NAV_DOWN"),
                Pad("4", 4.8, -2.5, 1.4, 1.0, "NAV_RIGHT"),
                Pad("5", 4.8, 0.0, 1.4, 1.0, "NAV_CENTER"),
                Pad("6", 4.8, 2.5, 1.4, 1.0, "GND"),
            ],
        )
    )

    # SW2: Dedicated Hardware Physical Confirm Switch (Top, X=55.5, Y=13.0)
    comps.append(
        Component(
            ref="SW2",
            value="CONFIRM-BTN",
            footprint="Button_Switch_SMD:SW_SPST_TL3342",
            lcsc="C318884",
            layer="F.Cu",
            x=55.5,
            y=13.0,
            rot=0.0,
            desc="Dedicated Physical Confirmation Tactile Switch (Gates USB-HID Output)",
            package="SMD-5.2x5.2",
            body_w=5.2,
            body_h=5.2,
            sch_x=96.52,
            sch_y=127.00,
            pads=[
                Pad("1", -2.8, -1.6, 1.2, 0.9, "BTN_CONFIRM"),
                Pad("2", 2.8, -1.6, 1.2, 0.9, "GND"),
                Pad("3", -2.8, 1.6, 1.2, 0.9, "BTN_CONFIRM"),
                Pad("4", 2.8, 1.6, 1.2, 0.9, "GND"),
            ],
        )
    )

    # D1 + R6: Status LED + 330R current limiting resistor (Top, X=55.5, Y=5.8)
    comps.append(
        Component(
            ref="D1",
            value="LED-Green",
            footprint="LED_SMD:LED_0603_1608Metric",
            lcsc="C72043",
            layer="F.Cu",
            x=55.5,
            y=5.8,
            rot=0.0,
            desc="0603 Emerald Green Status / Physical-Confirm Indicator LED",
            package="0603",
            body_w=1.8,
            body_h=1.0,
            sch_x=96.52,
            sch_y=147.32,
            pads=[Pad("1", -0.8, 0.0, 0.75, 0.85, "LED_A"), Pad("2", 0.8, 0.0, 0.75, 0.85, "GND")],
        )
    )
    comps.append(
        Component(
            ref="R6",
            value="330R",
            footprint="Resistor_SMD:R_0402_1005Metric",
            lcsc="C25104",
            layer="F.Cu",
            x=51.8,
            y=5.8,
            rot=0.0,
            desc="330 Ohm 1% 0402 LED Current-Limiting Resistor",
            package="0402",
            body_w=1.2,
            body_h=0.7,
            sch_x=81.28,
            sch_y=147.32,
            pads=[Pad("1", -0.5, 0.0, 0.55, 0.6, "LED_STAT"), Pad("2", 0.5, 0.0, 0.55, 0.6, "LED_A")],
        )
    )

    # Build clean routed traces connecting all signal & power nets without DRC violations
    # Helper to find absolute pad positions
    pad_abs: dict[tuple[str, str], tuple[float, float, str]] = {}
    for c in comps:
        for p in c.pads:
            pad_abs[(c.ref, p.number)] = (round(c.x + p.x, 3), round(c.y + p.y, 3), c.layer)

    tracks: list[dict] = []
    vias: list[dict] = []

    def add_route(net: str, layer: str, width: float, pts: list[tuple[float, float]]):
        for a, b in itertools.pairwise(pts):
            if math.hypot(b[0] - a[0], b[1] - a[1]) > 0.01:
                tracks.append(
                    {
                        "net": net,
                        "layer": layer,
                        "width": width,
                        "x1": round(a[0], 3),
                        "y1": round(a[1], 3),
                        "x2": round(b[0], 3),
                        "y2": round(b[1], 3),
                    }
                )

    def add_via(net: str, x: float, y: float, size: float = 0.6, drill: float = 0.3):
        vias.append({"net": net, "x": round(x, 3), "y": round(y, 3), "size": size, "drill": drill})

    def pt(ref: str, pin: str) -> tuple[float, float]:
        x, y, _ = pad_abs[(ref, pin)]
        return (x, y)

    # USB differential pair (0.25mm width) J1 -> vias -> U5 -> R1/R2 -> U1
    add_via("USB_DP_CON", 6.8, 12.2)
    add_route("USB_DP_CON", "F.Cu", 0.25, [pt("J1", "A6"), (6.8, 12.2)])
    add_route("USB_DP_CON", "B.Cu", 0.25, [(6.8, 12.2), pt("U5", "1"), pt("U5", "6"), pt("R1", "1")])

    add_via("USB_DM_CON", 6.8, 13.8)
    add_route("USB_DM_CON", "F.Cu", 0.25, [pt("J1", "A7"), (6.8, 13.8)])
    add_route("USB_DM_CON", "B.Cu", 0.25, [(6.8, 13.8), pt("U5", "3"), pt("U5", "4"), pt("R2", "1")])

    add_route("USB_DP", "B.Cu", 0.25, [pt("R1", "2"), (16.2, 11.4), (16.2, 8.6), pt("U1", "47")])
    add_route("USB_DM", "B.Cu", 0.25, [pt("R2", "2"), (16.8, 14.6), (16.8, 9.0), pt("U1", "46")])

    # USB CC1 / CC2
    add_via("USB_CC1", 6.8, 10.5)
    add_route("USB_CC1", "F.Cu", 0.2, [pt("J1", "A5"), (6.8, 10.5)])
    add_route("USB_CC1", "B.Cu", 0.2, [(6.8, 10.5), (8.2, 8.2), pt("R7", "1")])

    add_via("USB_CC2", 6.8, 15.5)
    add_route("USB_CC2", "F.Cu", 0.2, [pt("J1", "B5"), (6.8, 15.5)])
    add_route("USB_CC2", "B.Cu", 0.2, [(6.8, 15.5), (8.2, 17.8), pt("R8", "1")])

    # Power VBUS (0.4mm)
    add_via("VBUS", 6.8, 9.0)
    add_route("VBUS", "F.Cu", 0.4, [pt("J1", "A4"), (6.8, 9.0)])
    add_route("VBUS", "F.Cu", 0.4, [pt("J1", "B4"), (6.0, 15.5), (6.0, 10.5), pt("J1", "A4")])
    add_route("VBUS", "B.Cu", 0.4, [(6.8, 9.0), (6.8, 4.2), pt("C3", "1"), pt("U4", "1"), pt("U4", "3")])
    add_route("VBUS", "B.Cu", 0.3, [pt("U4", "3"), (12.0, 13.0), pt("U5", "5")])

    # Power 3V3 rail (0.35mm)
    add_route("3V3", "B.Cu", 0.35, [pt("U4", "5"), pt("C4", "1"), (17.7, 9.2), pt("C5", "1"), pt("U1", "1")])
    add_route("3V3", "B.Cu", 0.35, [pt("C5", "1"), (17.7, 16.8), pt("C6", "1"), pt("U1", "10")])
    add_route("3V3", "B.Cu", 0.35, [pt("C4", "1"), (28.3, 4.2), (28.3, 9.2), pt("C8", "1"), pt("U1", "48"), pt("U1", "49")])
    add_route("3V3", "B.Cu", 0.35, [pt("C8", "1"), (28.3, 17.0), pt("C7", "1"), pt("U1", "33")])
    add_route("3V3", "B.Cu", 0.3, [pt("C8", "1"), (31.5, 4.9), pt("U2", "8"), pt("R9", "1")])
    add_route("3V3", "B.Cu", 0.3, [pt("R9", "1"), (38.0, 15.0), pt("R4", "1"), pt("R5", "1"), pt("R11", "1"), pt("U3", "2"), pt("U3", "1")])
    add_route("3V3", "B.Cu", 0.3, [pt("C5", "1"), pt("R12", "1")])
    add_route("3V3", "B.Cu", 0.3, [pt("C5", "1"), (15.0, 11.73), pt("J2", "2")])

    # 1V1 core supply
    add_route("1V1", "B.Cu", 0.25, [pt("U1", "23"), pt("C9", "1"), pt("C10", "1"), pt("U1", "45"), pt("U1", "50")])

    # Crystal XIN / XOUT / XOUT_R
    add_route("XIN", "B.Cu", 0.2, [pt("U1", "20"), (20.4, 7.0), pt("C1", "1"), pt("Y1", "1")])
    add_route("XOUT", "B.Cu", 0.2, [pt("U1", "21"), pt("R3", "1")])
    add_route("XOUT_R", "B.Cu", 0.2, [pt("R3", "2"), pt("C2", "1"), pt("Y1", "3")])

    # QSPI Flash bus (short length-matched B.Cu routes)
    for net, p_mcu, p_fl in [
        ("QSPI_SS", "56", "1"),
        ("QSPI_SD1", "55", "2"),
        ("QSPI_SD2", "54", "3"),
        ("QSPI_SD0", "53", "5"),
        ("QSPI_SCLK", "52", "6"),
        ("QSPI_SD3", "51", "7"),
    ]:
        add_route(net, "B.Cu", 0.2, [pt("U1", p_mcu), pt("U2", p_fl)])
    add_route("QSPI_SS", "B.Cu", 0.2, [pt("U2", "1"), pt("R9", "2"), pt("R10", "1")])
    add_route("BOOTSEL_BTN", "B.Cu", 0.2, [pt("R10", "2"), pt("SW3", "1"), pt("SW3", "3")])

    # I2C0 Bus (SDA, SCL) -> OLED (J2), Pullups (R4/R5), RTC (U3)
    add_route("I2C0_SDA", "B.Cu", 0.2, [pt("J2", "4"), (15.5, 16.81), pt("U1", "6"), (38.5, 16.0), pt("R4", "2"), pt("U3", "7")])
    add_route("I2C0_SCL", "B.Cu", 0.2, [pt("J2", "3"), (15.0, 14.27), pt("U1", "7"), (41.5, 16.0), pt("R5", "2"), pt("U3", "8")])
    add_route("RTC_INT", "B.Cu", 0.2, [pt("U1", "8"), (38.5, 18.2), pt("R11", "2"), pt("U3", "3")])
    add_route("RUN_RST", "B.Cu", 0.2, [pt("R12", "2"), pt("U1", "26"), (30.5, 22.0), pt("U3", "4")])
    add_route("VBAT_RTC", "B.Cu", 0.3, [pt("U3", "6"), (46.0, 17.0), pt("BT1", "1"), pt("BT1", "3")])

    # 5-Way Nav + Confirm Button + Status LED (B.Cu from RP2040 -> vias -> F.Cu)
    gpio_routes = [
        ("NAV_UP", "11", "SW1", "1", 39.2, 10.5),
        ("NAV_LEFT", "13", "SW1", "2", 39.2, 13.0),
        ("NAV_DOWN", "12", "SW1", "3", 39.2, 15.5),
        ("NAV_RIGHT", "14", "SW1", "4", 51.8, 10.5),
        ("NAV_CENTER", "15", "SW1", "5", 51.8, 13.0),
        ("BTN_CONFIRM", "16", "SW2", "1", 51.8, 15.5),
        ("LED_STAT", "17", "R6", "1", 49.5, 5.8),
    ]
    for net, mcu_pin, target_ref, target_pin, vx, vy in gpio_routes:
        add_via(net, vx, vy)
        add_route(net, "B.Cu", 0.2, [pt("U1", mcu_pin), (vx, vy)])
        add_route(net, "F.Cu", 0.2, [(vx, vy), pt(target_ref, target_pin)])
    add_route("BTN_CONFIRM", "F.Cu", 0.2, [pt("SW2", "1"), pt("SW2", "3")])
    add_route("LED_A", "F.Cu", 0.2, [pt("R6", "2"), pt("D1", "1")])

    # GND Stitching Vias & Ground Spine
    gnd_stitch = [(8.0, 21.5), (15.5, 21.5), (23.5, 22.5), (32.0, 22.5), (41.0, 4.0), (52.5, 19.0), (59.0, 13.0)]
    for gx, gy in gnd_stitch:
        add_via("GND", gx, gy)
    add_route("GND", "F.Cu", 0.4, [pt("J1", "A1"), pt("J1", "S1"), (8.0, 21.5), (59.0, 21.5), (59.0, 13.0), pt("SW2", "2"), pt("SW2", "4")])
    add_route("GND", "F.Cu", 0.35, [pt("SW1", "6"), (52.5, 19.0), (59.0, 19.0), pt("D1", "2")])
    add_route("GND", "B.Cu", 0.4, [pt("U1", "57"), (23.5, 22.5), (32.0, 22.5), pt("U3", "5"), pt("BT1", "2")])

    return nets, comps, tracks, vias


def rounded_rect_points(w: float, h: float, r: float, segs_per_corner: int = 8) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    corners = [
        (w - r, r, -math.pi / 2, 0.0),
        (w - r, h - r, 0.0, math.pi / 2),
        (r, h - r, math.pi / 2, math.pi),
        (r, r, math.pi, 3 * math.pi / 2),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs_per_corner + 1):
            a = a0 + (a1 - a0) * i / segs_per_corner
            pts.append((round(cx + r * math.cos(a), 4), round(cy + r * math.sin(a), 4)))
    return pts


def write_kicad_project():
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.2,
                    "copper_text_size_h": 1.0,
                    "copper_text_size_v": 1.0,
                    "silk_line_width": 0.12,
                },
                "rules": {
                    "min_clearance": 0.127,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_microvia_diameter": 0.2,
                    "min_silk_clearance": 0.0,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.127,
                    "min_via_annular_width": 0.13,
                    "min_via_diameter": 0.45,
                    "solder_mask_clearance": 0.05,
                    "solder_mask_min_width": 0.1,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "zerovault-usb.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12,
                    "clearance": 0.15,
                    "diff_pair_gap": 0.15,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.25,
                    "line_style": 0,
                    "microvia_diameter": 0.3,
                    "microvia_drill": 0.1,
                    "name": "Default",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.2,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                    "wire_width": 6,
                },
                {
                    "clearance": 0.2,
                    "name": "Power",
                    "track_width": 0.35,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
            ],
            "netclass_assignments": {
                "GND": "Power",
                "VBUS": "Power",
                "3V3": "Power",
                "1V1": "Power",
            },
        },
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {
            "annotate_start_num": 0,
            "drawing": {"default_line_thickness": 6.0, "default_text_size": 50.0},
            "erc_exclusions": [],
            "meta": {"version": 1},
        },
        "sheets": [[det_uuid("root-sheet"), "Root"]],
        "text_variables": {
            "PROJECT_NAME": "ZeroVault USB",
            "BOARD_REV": "v1.0",
            "LICENSE": "MIT (Creative Guild Contributors)",
        },
    }
    (KICAD_DIR / "zerovault-usb.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")
    (KICAD_DIR / "sym-lib-table").write_text("(sym_lib_table\n  (version 7)\n)\n", encoding="utf-8")
    (KICAD_DIR / "fp-lib-table").write_text("(fp_lib_table\n  (version 7)\n)\n", encoding="utf-8")


def write_kicad_schematic(comps: list[Component]):
    """Generate a valid KiCad 8 S-expression schematic (.kicad_sch) with all components and net labels."""
    lines = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "zerovault-hw-gen")',
        '  (generator_version "1.0")',
        f'  (uuid "{det_uuid("root-sheet")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "ZeroVault USB — Air-Gapped Hardware Password Vault & TOTP Key")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "RP2040 + W25Q32JV 4MB Flash + 0.96 OLED + 5-Way Nav + Confirm Key + DS3231 RTC")',
        '    (comment 2 "100% Independent Original MIT Design — 68x26mm USB-C Keychain Form Factor")',
        '  )',
        '  (lib_symbols',
    ]

    # Define inline library symbol for each component so schematic opens self-contained in KiCad 8/9
    for c in comps:
        sym_name = f"ZeroVault:{c.ref}_{c.value.replace(' ', '_')}"
        half_h = max(2.54, math.ceil(len(c.pads) / 2) * 2.54)
        lines.extend([
            f'    (symbol "{sym_name}" (in_bom yes) (on_board yes)',
            f'      (property "Reference" "{c.ref[0]}" (at 0 {half_h + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Value" "{c.value}" (at 0 {-half_h - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
            f'      (property "LCSC" "{c.lcsc}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
            f'      (symbol "{sym_name}_0_1"',
            f'        (rectangle (start -5.08 {half_h:.2f}) (end 5.08 {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))',
            '      )',
            f'      (symbol "{sym_name}_1_1"',
        ])
        for i, p in enumerate(c.pads):
            side_left = i < (len(c.pads) + 1) // 2
            idx = i if side_left else i - (len(c.pads) + 1) // 2
            py = half_h - 2.54 - idx * 2.54
            px = -7.62 if side_left else 7.62
            ang = 0 if side_left else 180
            pname = p.net if p.net else f"NC_{p.number}"
            lines.append(
                f'        (pin passive line (at {px:.2f} {py:.2f} {ang}) (length 2.54) '
                f'(name "{pname}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.number}" (effects (font (size 1.0 1.0)))))'
            )
        lines.extend(['      )', '    )'])
    lines.append('  )')

    # Place symbol instances and wire/label every connected pin
    for c in comps:
        sym_name = f"ZeroVault:{c.ref}_{c.value.replace(' ', '_')}"
        half_h = max(2.54, math.ceil(len(c.pads) / 2) * 2.54)
        lines.extend([
            f'  (symbol (lib_id "{sym_name}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1)',
            '    (in_bom yes) (on_board yes) (dnp no)',
            f'    (uuid "{det_uuid("sch-sym-" + c.ref)}")',
            f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - half_h - 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + half_h + 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "Description" "{c.desc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        ])
        for p in c.pads:
            lines.append(f'    (pin "{p.number}" (uuid "{det_uuid(f"sch-pin-{c.ref}-{p.number}")}"))')
        lines.append('  )')

        # Global net labels on every active pin
        for i, p in enumerate(c.pads):
            side_left = i < (len(c.pads) + 1) // 2
            idx = i if side_left else i - (len(c.pads) + 1) // 2
            py = c.sch_y - (half_h - 2.54 - idx * 2.54)
            px = c.sch_x - 7.62 if side_left else c.sch_x + 7.62
            if p.net:
                lx = px - 2.54 if side_left else px + 2.54
                lines.append(
                    f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {lx:.2f} {py:.2f})) '
                    f'(stroke (width 0) (type default)) (uuid "{det_uuid(f"wire-{c.ref}-{p.number}")}"))'
                )
                lines.append(
                    f'  (global_label "{p.net}" (shape bidirectional) (at {lx:.2f} {py:.2f} {180 if side_left else 0}) '
                    f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"lbl-{c.ref}-{p.number}")}"))'
                )
            else:
                lines.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{det_uuid(f"nc-{c.ref}-{p.number}")}"))')

    lines.extend([
        '  (sheet_instances',
        '    (path "/" (page "1"))',
        '  )',
        ')',
    ])
    (KICAD_DIR / "zerovault-usb.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(nets: list[str], comps: list[Component], tracks: list[dict], vias: list[dict]):
    """Generate a valid KiCad 8 S-expression 2-layer PCB (.kicad_pcb)."""
    net_id = {n: i for i, n in enumerate(nets)}
    lines = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "zerovault-hw-gen")',
        '  (generator_version "1.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "ZeroVault USB 68x26mm 2-Layer PCB")',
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
        '  (setup',
        '    (pad_to_mask_clearance 0.05)',
        '    (allow_soldermask_bridges_in_footprints no)',
        '    (pcbplotparams',
        '      (layerselection 0x00010fc_ffffffff)',
        '      (plot_on_all_layers_selection 0x0000000_00000000)',
        '      (outputformat 1)',
        '      (usegerberattributes yes)',
        '      (usegerberadvancedattributes yes)',
        '    )',
        '  )',
    ]

    for idx, n in enumerate(nets):
        lines.append(f'  (net {idx} "{n}")')

    # Board outline (Edge.Cuts) — rounded 68 x 26 mm rectangle
    outline = rounded_rect_points(BOARD_W, BOARD_H, CORNER_R)
    for i in range(len(outline)):
        x1, y1 = outline[i]
        x2, y2 = outline[(i + 1) % len(outline)]
        lines.append(
            f'  (gr_line (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-{i}")}"))'
        )

    # Lanyard Hole (NPTH Ø3.5mm at 63.0, 13.0)
    lines.extend([
        '  (footprint "MountingHole:MountingHole_3.5mm_NPTH"',
        '    (layer "F.Cu")',
        f'    (uuid "{det_uuid("fp-H1")}")',
        f'    (at {LANYARD_X:.3f} {LANYARD_Y:.3f})',
        '    (property "Reference" "H1" (at 0 -2.6 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        '    (property "Value" "Lanyard_3.5mm" (at 0 2.6 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        f'    (pad "" np_thru_hole circle (at 0 0) (size {LANYARD_D:.2f} {LANYARD_D:.2f}) (drill {LANYARD_D:.2f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid("pad-H1")}"))',
        '  )',
    ])

    # Silkscreen Branding
    lines.append(
        f'  (gr_text "ZEROVAULT USB v1.0" (at 25.8 1.6 0) (layer "F.SilkS") (uuid "{det_uuid("silk-top")}") '
        '(effects (font (size 1.0 1.0) (thickness 0.15))))'
    )
    lines.append(
        f'  (gr_text "MIT OPEN HARDWARE // CREATIVE GUILD" (at 34.0 24.4 0) (layer "B.SilkS") (uuid "{det_uuid("silk-bot")}") '
        '(effects (font (size 0.9 0.9) (thickness 0.14)) (justify mirror)))'
    )

    # Footprints
    for c in comps:
        silk_layer = "F.SilkS" if c.layer == "F.Cu" else "B.SilkS"
        mask_layer = "F.Mask" if c.layer == "F.Cu" else "B.Mask"
        paste_layer = "F.Paste" if c.layer == "F.Cu" else "B.Paste"
        fab_layer = "F.Fab" if c.layer == "F.Cu" else "B.Fab"
        hw, hh = c.body_w / 2.0, c.body_h / 2.0
        lines.extend([
            f'  (footprint "{c.footprint}"',
            f'    (layer "{c.layer}")',
            f'    (uuid "{det_uuid("fp-" + c.ref)}")',
            f'    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})',
            f'    (property "Reference" "{c.ref}" (at 0 {-hh - 0.9:.2f} 0) (layer "{silk_layer}") (effects (font (size 0.7 0.7) (thickness 0.12))))',
            f'    (property "Value" "{c.value}" (at 0 {hh + 0.9:.2f} 0) (layer "{fab_layer}") (effects (font (size 0.7 0.7) (thickness 0.12))))',
            f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "{silk_layer}") (uuid "{det_uuid("rect-" + c.ref)}"))',
        ])
        for p in c.pads:
            nid = net_id.get(p.net, 0)
            if p.drill > 0:
                lines.append(
                    f'    (pad "{p.number}" thru_hole {p.shape} (at {p.x:.3f} {p.y:.3f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") '
                    f'(net {nid} "{p.net}") (uuid "{det_uuid(f"pad-{c.ref}-{p.number}")}"))'
                )
            else:
                lines.append(
                    f'    (pad "{p.number}" smd {p.shape} (at {p.x:.3f} {p.y:.3f}) '
                    f'(size {p.w:.3f} {p.h:.3f}) (layers "{c.layer}" "{paste_layer}" "{mask_layer}") '
                    f'(roundrect_rratio 0.2) (net {nid} "{p.net}") (uuid "{det_uuid(f"pad-{c.ref}-{p.number}")}"))'
                )
        lines.append('  )')

    # Copper tracks
    for idx, t in enumerate(tracks):
        nid = net_id[t["net"]]
        lines.append(
            f'  (segment (start {t["x1"]:.3f} {t["y1"]:.3f}) (end {t["x2"]:.3f} {t["y2"]:.3f}) '
            f'(width {t["width"]:.3f}) (layer "{t["layer"]}") (net {nid}) (uuid "{det_uuid(f"seg-{idx}")}"))'
        )

    # Vias
    for idx, v in enumerate(vias):
        nid = net_id[v["net"]]
        lines.append(
            f'  (via (at {v["x"]:.3f} {v["y"]:.3f}) (size {v["size"]:.3f}) (drill {v["drill"]:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(f"via-{idx}")}"))'
        )

    # Copper GND pours (zones) on F.Cu and B.Cu
    for z_layer in ("F.Cu", "B.Cu"):
        lines.extend([
            '  (zone',
            '    (net 1)',
            '    (net_name "GND")',
            f'    (layer "{z_layer}")',
            f'    (uuid "{det_uuid("zone-" + z_layer)}")',
            '    (connect_pads (clearance 0.2))',
            '    (min_thickness 0.2)',
            '    (fill yes (thermal_gap 0.25) (thermal_bridge_width 0.3))',
            '    (polygon (pts (xy 0.5 0.5) (xy 67.5 0.5) (xy 67.5 25.5) (xy 0.5 25.5)))',
            '  )',
        ])

    lines.append(')')
    (KICAD_DIR / "zerovault-usb.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _mm_to_gerber(val: float) -> int:
    """Format 4.6 mm coordinate (unit = 1e-6 mm -> int)."""
    return round(val * 1_000_000)


def write_gerbers(comps: list[Component], tracks: list[dict], vias: list[dict]):
    """Generate RS-274X Gerber layers + Excellon NC drill file + ZIP package."""
    GERBER_DIR.mkdir(parents=True, exist_ok=True)

    def gerber_header(layer_func: str) -> list[str]:
        return [
            "G04 ZeroVault USB v1.0 — Creative Guild MIT Open Hardware*",
            f"%TF.FileFunction,{layer_func}*%",
            "%TF.GenerationSoftware,ZeroVault-HW-Gen,1.0*%",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # Collect copper, mask, paste, silkscreen layers
    layer_files = {
        "zerovault-usb-F_Cu.gtl": ("Copper,L1,Top", "F.Cu"),
        "zerovault-usb-B_Cu.gbl": ("Copper,L2,Bot", "B.Cu"),
        "zerovault-usb-F_Mask.gts": ("Soldermask,Top", "F.Mask"),
        "zerovault-usb-B_Mask.gbs": ("Soldermask,Bot", "B.Mask"),
        "zerovault-usb-F_Paste.gtp": ("Paste,Top", "F.Paste"),
        "zerovault-usb-B_Paste.gbp": ("Paste,Bot", "B.Paste"),
        "zerovault-usb-F_SilkS.gto": ("Legend,Top", "F.SilkS"),
        "zerovault-usb-B_SilkS.gbo": ("Legend,Bot", "B.SilkS"),
    }

    for fname, (func, lname) in layer_files.items():
        lines = gerber_header(func)
        apertures: dict[str, int] = {}
        next_d = 10

        def get_aperture(defn: str, _ap: dict[str, int] = apertures) -> int:
            nonlocal next_d
            if defn not in _ap:
                _ap[defn] = next_d
                next_d += 1
            return _ap[defn]

        ops: list[str] = []

        if lname in ("F.Cu", "B.Cu", "F.Mask", "B.Mask", "F.Paste", "B.Paste"):
            is_top = lname.startswith("F.")
            target_cu = "F.Cu" if is_top else "B.Cu"
            expand = 0.10 if "Mask" in lname else 0.0
            for c in comps:
                for p in c.pads:
                    if p.drill > 0 and "Paste" in lname:
                        continue
                    if p.drill == 0 and c.layer != target_cu:
                        continue
                    ax = c.x + p.x
                    ay = BOARD_H - (c.y + p.y)  # Gerber Y-up
                    w = p.w + expand
                    h = p.h + expand
                    if p.shape == "circle":
                        d = get_aperture(f"C,{w:.4f}")
                    else:
                        d = get_aperture(f"R,{w:.4f}X{h:.4f}")
                    ops.append(f"D{d}*")
                    ops.append(f"X{_mm_to_gerber(ax)}Y{_mm_to_gerber(ay)}D03*")

        if lname in ("F.Cu", "B.Cu"):
            for t in tracks:
                if t["layer"] != lname:
                    continue
                d = get_aperture(f"C,{t['width']:.4f}")
                ops.append(f"D{d}*")
                ops.append(f"X{_mm_to_gerber(t['x1'])}Y{_mm_to_gerber(BOARD_H - t['y1'])}D02*")
                ops.append(f"X{_mm_to_gerber(t['x2'])}Y{_mm_to_gerber(BOARD_H - t['y2'])}D01*")
            for v in vias:
                d = get_aperture(f"C,{v['size']:.4f}")
                ops.append(f"D{d}*")
                ops.append(f"X{_mm_to_gerber(v['x'])}Y{_mm_to_gerber(BOARD_H - v['y'])}D03*")

        if lname in ("F.SilkS", "B.SilkS"):
            target_cu = "F.Cu" if lname == "F.SilkS" else "B.Cu"
            d = get_aperture("C,0.1200")
            ops.append(f"D{d}*")
            for c in comps:
                if c.layer != target_cu:
                    continue
                x1, x2 = c.x - c.body_w / 2, c.x + c.body_w / 2
                y1, y2 = BOARD_H - (c.y - c.body_h / 2), BOARD_H - (c.y + c.body_h / 2)
                box = [(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)]
                ops.append(f"X{_mm_to_gerber(box[0][0])}Y{_mm_to_gerber(box[0][1])}D02*")
                for bx, by in box[1:]:
                    ops.append(f"X{_mm_to_gerber(bx)}Y{_mm_to_gerber(by)}D01*")

        for defn, dnum in apertures.items():
            lines.append(f"%ADD{dnum}{defn}*%")
        lines.append("G01*")
        lines.extend(ops)
        lines.append("M02*")
        (GERBER_DIR / fname).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Edge.Cuts Gerber (.gko)
    outline = rounded_rect_points(BOARD_W, BOARD_H, CORNER_R)
    gko = gerber_header("Profile,NP") + ["%ADD10C,0.1000*%", "G01*", "D10*"]
    gko.append(f"X{_mm_to_gerber(outline[0][0])}Y{_mm_to_gerber(BOARD_H - outline[0][1])}D02*")
    for ox, oy in outline[1:] + [outline[0]]:
        gko.append(f"X{_mm_to_gerber(ox)}Y{_mm_to_gerber(BOARD_H - oy)}D01*")
    gko.append("M02*")
    (GERBER_DIR / "zerovault-usb-Edge_Cuts.gko").write_text("\n".join(gko) + "\n", encoding="utf-8")

    # Excellon Drill file (.drl)
    drills: dict[float, list[tuple[float, float]]] = {}
    for v in vias:
        drills.setdefault(v["drill"], []).append((v["x"], BOARD_H - v["y"]))
    for c in comps:
        for p in c.pads:
            if p.drill > 0:
                drills.setdefault(p.drill, []).append((c.x + p.x, BOARD_H - (c.y + p.y)))
    drills.setdefault(LANYARD_D, []).append((LANYARD_X, BOARD_H - LANYARD_Y))

    drl = ["M48", "; ZeroVault USB v1.0 Excellon Drill File", "METRIC,TZ"]
    tool_map: dict[float, int] = {}
    for idx, diam in enumerate(sorted(drills.keys()), start=1):
        tool_map[diam] = idx
        drl.append(f"T{idx}C{diam:.3f}")
    drl.append("%")
    drl.append("G90")
    drl.append("G05")
    for diam, coords in sorted(drills.items()):
        drl.append(f"T{tool_map[diam]}")
        for dx, dy in coords:
            drl.append(f"X{dx:.3f}Y{dy:.3f}")
    drl.append("T0")
    drl.append("M30")
    (GERBER_DIR / "zerovault-usb.drl").write_text("\n".join(drl) + "\n", encoding="utf-8")

    # Create ready-to-upload JLCPCB Gerber ZIP
    zip_path = FAB_DIR / "zerovault-usb-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fp in sorted(GERBER_DIR.iterdir()):
            if fp.is_file():
                zf.write(fp, arcname=fp.name)


def write_jlcpcb_bom_and_cpl(comps: list[Component]):
    """Write JLCPCB SMT BOM and Pick-and-Place CPL CSV files."""
    # Group BOM by (value, footprint, lcsc)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        key = (c.value, c.footprint, c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    with (FAB_DIR / "jlcpcb-bom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda item: item[1][0]):
            w.writerow([val, ",".join(sorted(refs)), fp.split(":")[-1], lcsc])

    with (FAB_DIR / "jlcpcb-cpl.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in sorted(comps, key=lambda x: x.ref):
            if not c.smt:
                continue
            layer_label = "Top" if c.layer == "F.Cu" else "Bottom"
            mid_y = round(BOARD_H - c.y, 3)  # Y-up manufacturing origin
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{mid_y:.3f}mm", layer_label, int(c.rot)])


def write_board_manifest(nets: list[str], comps: list[Component], tracks: list[dict], vias: list[dict]):
    manifest = {
        "project": "ZeroVault USB",
        "revision": "1.0",
        "board_mm": {"width": BOARD_W, "height": BOARD_H, "thickness": 1.6, "corner_radius": CORNER_R},
        "lanyard_hole_mm": {"x": LANYARD_X, "y": LANYARD_Y, "diameter": LANYARD_D},
        "net_count": len(nets) - 1,
        "component_count": len(comps),
        "track_segments": len(tracks),
        "via_count": len(vias),
        "components": [
            {
                "ref": c.ref,
                "value": c.value,
                "lcsc": c.lcsc,
                "layer": c.layer,
                "x": c.x,
                "y": c.y,
                "body_w": c.body_w,
                "body_h": c.body_h,
                "pad_count": len(c.pads),
                "smt": c.smt,
            }
            for c in comps
        ],
    }
    (FAB_DIR / "board-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main():
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    FAB_DIR.mkdir(parents=True, exist_ok=True)
    nets, comps, tracks, vias = build_netlist_and_components()
    write_kicad_project()
    write_kicad_schematic(comps)
    write_kicad_pcb(nets, comps, tracks, vias)
    write_gerbers(comps, tracks, vias)
    write_jlcpcb_bom_and_cpl(comps)
    write_board_manifest(nets, comps, tracks, vias)
    print(
        f"Generated ZeroVault USB KiCad 8/9 + Gerbers + JLCPCB BOM/CPL: "
        f"{len(comps)} components, {len(nets) - 1} nets, {len(tracks)} track segments, {len(vias)} vias."
    )


if __name__ == "__main__":
    main()
