#!/usr/bin/env python3
"""
Parametric KiCad 8/9 Hardware & Manufacturing Generator for VoiceCanvas (#61)
Reads hardware/MECHANICAL_INTERFACE.json (Phase 1 single source of truth) and
generates:
  - hardware/kicad/voicecanvas_main.{kicad_pro,kicad_sch,kicad_pcb}
  - hardware/kicad/voicecanvas_mic_subboard.{kicad_pro,kicad_sch,kicad_pcb}
  - hardware/fabrication/gerbers/*.{gtl,g2l,g3l,gbl,gts,gbs,gto,gbo,gm1} + .drl
  - hardware/fabrication/voicecanvas_main_gerbers.zip
  - hardware/fabrication/jlcpcb_bom.csv & jlcpcb_cpl.csv
  - hardware/renders/pcb_layout.svg
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MECH_PATH = ROOT / "MECHANICAL_INTERFACE.json"
KICAD_DIR = ROOT / "kicad"
FAB_DIR = ROOT / "fabrication"
GERBER_DIR = FAB_DIR / "gerbers"
RENDER_DIR = ROOT / "renders"

NAMESPACE = uuid.UUID("7f4c9a12-61b2-4e8a-9c3d-1029384756ab")


def det_uuid(tag: str) -> str:
    return str(uuid.uuid5(NAMESPACE, tag))


@dataclass
class Pad:
    num: str
    x: float
    y: float
    w: float
    h: float
    net: str = ""
    pad_type: str = "smd"  # smd | thru_hole | np_thru_hole
    shape: str = "roundrect"  # roundrect | rect | circle | oval
    drill: float = 0.0
    layers: str = '"F.Cu" "F.Paste" "F.Mask"'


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
    height_mm: float = 1.0
    body_w: float = 2.0
    body_h: float = 1.2
    sch_x: float = 0.0
    sch_y: float = 0.0
    symbol: str = "Device:R"
    description: str = ""
    dnp: bool = False
    pads: list[Pad] = field(default_factory=list)


def make_0603_pads(net1: str, net2: str) -> list[Pad]:
    return [
        Pad("1", -0.8, 0.0, 0.9, 1.0, net1),
        Pad("2", 0.8, 0.0, 0.9, 1.0, net2),
    ]


def make_sot23_3_pads(n1: str, n2: str, n3: str) -> list[Pad]:
    return [
        Pad("1", -0.95, 1.1, 0.6, 0.7, n1),
        Pad("2", 0.95, 1.1, 0.6, 0.7, n2),
        Pad("3", 0.0, -1.1, 0.6, 0.7, n3),
    ]


def make_sot23_5_pads(nets: list[str]) -> list[Pad]:
    return [
        Pad("1", -0.95, 1.1, 0.6, 0.7, nets[0]),
        Pad("2", 0.0, 1.1, 0.6, 0.7, nets[1]),
        Pad("3", 0.95, 1.1, 0.6, 0.7, nets[2]),
        Pad("4", 0.95, -1.1, 0.6, 0.7, nets[3]),
        Pad("5", -0.95, -1.1, 0.6, 0.7, nets[4]),
    ]


def make_sot23_6_pads(nets: list[str]) -> list[Pad]:
    return [
        Pad("1", -0.95, 1.1, 0.55, 0.7, nets[0]),
        Pad("2", 0.0, 1.1, 0.55, 0.7, nets[1]),
        Pad("3", 0.95, 1.1, 0.55, 0.7, nets[2]),
        Pad("4", 0.95, -1.1, 0.55, 0.7, nets[3]),
        Pad("5", 0.0, -1.1, 0.55, 0.7, nets[4]),
        Pad("6", -0.95, -1.1, 0.55, 0.7, nets[5]),
    ]


def make_soic8_pads(nets: list[str]) -> list[Pad]:
    pads = []
    for i in range(4):
        pads.append(Pad(str(i + 1), -2.7, -1.905 + i * 1.27, 1.5, 0.6, nets[i]))
    for i in range(4):
        pads.append(Pad(str(8 - i), 2.7, -1.905 + i * 1.27, 1.5, 0.6, nets[7 - i]))
    return pads


def make_sod123_pads(net_k: str, net_a: str) -> list[Pad]:
    return [
        Pad("1", -1.65, 0.0, 0.9, 1.2, net_k),
        Pad("2", 1.65, 0.0, 0.9, 1.2, net_a),
    ]


def make_jst_pads(count: int, pitch: float, nets: list[str]) -> list[Pad]:
    pads = []
    start = -((count - 1) * pitch) / 2.0
    for i in range(count):
        pads.append(Pad(str(i + 1), round(start + i * pitch, 3), -1.4, pitch * 0.55, 1.5, nets[i]))
    # Mechanical anchor tabs
    span = ((count - 1) * pitch) / 2.0 + 1.4
    pads.append(Pad("MP1", -round(span, 3), 0.9, 1.2, 1.6, "GND"))
    pads.append(Pad("MP2", round(span, 3), 0.9, 1.2, 1.6, "GND"))
    return pads


def make_fpc24_pads(nets: list[str]) -> list[Pad]:
    pads = []
    pitch = 0.5
    start = -((24 - 1) * pitch) / 2.0
    for i in range(24):
        pads.append(Pad(str(i + 1), round(start + i * pitch, 3), -1.8, 0.3, 1.3, nets[i]))
    pads.append(Pad("MP1", -7.2, 1.4, 1.4, 2.0, "GND"))
    pads.append(Pad("MP2", 7.2, 1.4, 1.4, 2.0, "GND"))
    return pads


def make_usbc_16p_pads() -> list[Pad]:
    # 16-pin SMD USB-C receptacle (TYPE-C-31-M-12) oriented with front mating edge toward +X (rot=90)
    pin_defs = [
        ("A1B12", -3.2, -2.6, 0.6, 1.1, "GND"),
        ("A4B9", -2.4, -2.6, 0.5, 1.1, "VBUS"),
        ("B8", -1.75, -2.6, 0.3, 1.1, "NC_SBU2"),
        ("A5", -1.25, -2.6, 0.3, 1.1, "USB_CC1"),
        ("B7", -0.75, -2.6, 0.3, 1.1, "USB_DN"),
        ("A6", -0.25, -2.6, 0.3, 1.1, "USB_DP"),
        ("A7", 0.25, -2.6, 0.3, 1.1, "USB_DN"),
        ("B6", 0.75, -2.6, 0.3, 1.1, "USB_DP"),
        ("A8", 1.25, -2.6, 0.3, 1.1, "NC_SBU1"),
        ("B5", 1.75, -2.6, 0.3, 1.1, "USB_CC2"),
        ("B4A9", 2.4, -2.6, 0.5, 1.1, "VBUS"),
        ("B1A12", 3.2, -2.6, 0.6, 1.1, "GND"),
    ]
    pads = [Pad(p, x, y, w, h, n) for p, x, y, w, h, n in pin_defs]
    # 4 shield mounting tabs
    pads.extend([
        Pad("S1", -4.32, -1.6, 1.0, 1.8, "GND", "thru_hole", "oval", 0.6, '"*.Cu" "*.Mask"'),
        Pad("S2", 4.32, -1.6, 1.0, 1.8, "GND", "thru_hole", "oval", 0.6, '"*.Cu" "*.Mask"'),
        Pad("S3", -4.32, 1.6, 1.0, 1.8, "GND", "thru_hole", "oval", 0.6, '"*.Cu" "*.Mask"'),
        Pad("S4", 4.32, 1.6, 1.0, 1.8, "GND", "thru_hole", "oval", 0.6, '"*.Cu" "*.Mask"'),
    ])
    return pads


def make_esp32s3_wroom_pads() -> list[Pad]:
    # ESP32-S3-WROOM-1-N16R8: 18.0 x 25.5 mm, antenna on -Y (top) 7mm region, 41 pins
    left_nets = [
        "GND", "+3V3", "ESP_EN", "RTC_INT", "PTT_BTN", "I2S_SCK", "I2S_WS",
        "EPD_PWR_EN", "MIC_PWR_EN", "I2S_SD", "I2C_SDA", "I2C_SCL", "USB_DN", "USB_DP",
    ]
    bottom_nets = [
        "BAT_ADC", "LED_STAT", "EPD_CS", "EPD_MOSI", "EPD_SCLK",
        "EPD_DC", "EPD_RST", "EPD_BUSY", "ESP_BOOT", "GND", "GND", "GND", "GND",
    ]
    right_nets = [
        "GND", "UART0_TX", "UART0_RX", "NC_IO1", "NC_IO2", "NC_IO3", "NC_IO4",
        "NC_IO5", "NC_IO6", "NC_IO7", "NC_IO8", "NC_IO9", "NC_IO10", "GND",
    ]
    pads: list[Pad] = []
    # Left 1..14 along x = -8.75, y = -3.75 .. +12.1
    for i, net in enumerate(left_nets):
        pads.append(Pad(str(i + 1), -8.75, round(-4.5 + i * 1.27, 3), 1.5, 0.85, net))
    # Bottom 15..27 along y = +12.5, x = -7.62 .. +7.62
    for i, net in enumerate(bottom_nets):
        pads.append(Pad(str(15 + i), round(-7.62 + i * 1.27, 3), 12.5, 0.85, 1.5, net))
    # Right 28..41 along x = +8.75, y = +12.01 .. -4.5
    for i, net in enumerate(right_nets):
        pads.append(Pad(str(28 + i), 8.75, round(12.01 - i * 1.27, 3), 1.5, 0.85, net))
    # Central thermal GND pad
    pads.append(Pad("42", 0.0, 4.0, 4.8, 4.8, "GND"))
    return pads


def build_mainboard_design(mech: dict) -> tuple[float, float, list[tuple[float, float]], list[Component]]:
    bw, bh, _ = mech["pcb"]["board_WHT"]
    cx, cz = mech["pcb"]["center_XZ"]
    hole_d = float(mech["pcb"]["hole_diameter"])
    # Convert enclosure XZ to KiCad XY (top-left origin on F.Cu)
    x_left = cx - bw / 2.0  # 58.5 - 42.5 = 16.0
    z_top = cz + bh / 2.0   # 0 + 30.0 = 30.0
    holes = [(round(hx - x_left, 3), round(z_top - hz, 3)) for hx, hz in mech["pcb"]["holes_XZ"]]

    usb_y = round(z_top - float(mech["usb_c"]["center_YZ"][1]), 3)  # 30.0
    usb_overhang = float(mech["usb_c"]["overhang_from_board"])      # 2.0
    # USB-C body depth ~7.35mm; front face at X = bw + usb_overhang = 87.0 -> center X = 87.0 - 3.675 = 83.325
    usbc_x = round(bw + usb_overhang - 3.675, 3)

    fpc24_nets = [
        "NC_FPC1", "EPD_GDR", "EPD_RESE", "EPD_VGL", "EPD_VSH2", "EPD_TSCL", "EPD_TSDA",
        "EPD_BS1", "EPD_BUSY", "EPD_RST", "EPD_DC", "EPD_CS", "EPD_SCLK", "EPD_MOSI",
        "EPD_VDDIO", "EPD_VCI", "GND", "EPD_VDD", "EPD_VPP", "EPD_VSH", "EPD_PREVGH",
        "EPD_VSL", "EPD_PREVGL", "EPD_VCOM",
    ]

    comps: list[Component] = [
        # 4x Mechanical Mounting Holes (aligned 100% to Phase 1)
        *[
            Component(
                ref=f"H{idx + 1}",
                value="M2.5_NPTH_2.9mm",
                footprint="MountingHole:MountingHole_2.9mm_M2.5",
                lcsc="",
                x=hx,
                y=hy,
                height_mm=0.0,
                body_w=6.4,
                body_h=6.4,
                sch_x=30 + idx * 15,
                sch_y=180,
                symbol="Mechanical:MountingHole",
                description="M2.5 mounting hole (Ø2.9mm NPTH, R=3.5mm keepout)",
                dnp=True,
                pads=[Pad("1", 0.0, 0.0, hole_d, hole_d, "", "np_thru_hole", "circle", hole_d, '"*.Cu" "*.Mask"')],
            )
            for idx, (hx, hy) in enumerate(holes)
        ],
        # U1: ESP32-S3-WROOM-1-N16R8 (18 x 25.5 x 3.1 mm, <= 3.3 mm front height limit!)
        Component(
            ref="U1",
            value="ESP32-S3-WROOM-1-N16R8",
            footprint="RF_Module:ESP32-S3-WROOM-1",
            lcsc="C2913202",
            x=55.0,
            y=18.5,
            rot=0.0,
            height_mm=3.1,
            body_w=18.0,
            body_h=25.5,
            sch_x=135,
            sch_y=85,
            symbol="RF_Module:ESP32-S3-WROOM-1",
            description="ESP32-S3 Wi-Fi/BLE MCU Module, 16MB Flash, 8MB Octal PSRAM",
            pads=make_esp32s3_wroom_pads(),
        ),
        # J1: USB-C 16-pin low-profile receptacle at +X edge (overhang = 2.0 mm -> mating X = 87.0 mm)
        Component(
            ref="J1",
            value="TYPE-C-31-M-12",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948",
            x=usbc_x,
            y=usb_y,
            rot=90.0,
            height_mm=3.16,
            body_w=8.94,
            body_h=7.35,
            sch_x=35,
            sch_y=40,
            symbol="Connector:USB_C_Receptacle_USB2.0",
            description="USB Type-C 16-pin SMD Receptacle (H=3.16mm)",
            pads=make_usbc_16p_pads(),
        ),
        # U5: USB ESD Protection
        Component(
            ref="U5",
            value="USBLC6-2SC6",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C7519",
            x=73.5,
            y=30.0,
            rot=0.0,
            height_mm=1.45,
            body_w=2.9,
            body_h=2.8,
            sch_x=65,
            sch_y=40,
            symbol="Power_Protection:USBLC6-2SC6",
            description="USB 2.0 ESD Protection Diode Array SOT-23-6",
            pads=make_sot23_6_pads(["USB_DN", "GND", "USB_DP", "USB_DP", "VBUS", "USB_DN"]),
        ),
        # U3: LiPo Charger (MCP73831T-2ACI/OT, 500mA, SOT-23-5, H=1.45mm)
        Component(
            ref="U3",
            value="MCP73831T-2ACI/OT",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C424093",
            x=71.0,
            y=41.5,
            rot=0.0,
            height_mm=1.45,
            body_w=2.9,
            body_h=2.8,
            sch_x=85,
            sch_y=45,
            symbol="Battery_Management:MCP73831-2-OT",
            description="1S LiPo Linear Charge Management Controller 500mA",
            pads=make_sot23_5_pads(["CHG_STAT", "GND", "VBAT", "VBUS", "CHG_PROG"]),
        ),
        # Q4: Power-path PMOS (SI2301CDS) + D4 Schottky (SS34/MBR0530)
        Component(
            ref="Q4",
            value="SI2301CDS",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C10487",
            x=62.5,
            y=43.5,
            rot=0.0,
            height_mm=1.12,
            body_w=2.9,
            body_h=2.4,
            sch_x=105,
            sch_y=40,
            symbol="Device:Q_PMOS_GSD",
            description="P-Channel MOSFET Power-Path Switch 20V 2.3A SOT-23",
            pads=make_sot23_3_pads("VBUS", "VSYS", "VBAT"),
        ),
        Component(
            ref="D4",
            value="MBR0530",
            footprint="Diode_SMD:D_SOD-123",
            lcsc="C20549",
            x=67.0,
            y=37.0,
            rot=0.0,
            height_mm=1.25,
            body_w=3.7,
            body_h=1.6,
            sch_x=105,
            sch_y=30,
            symbol="Device:D_Schottky",
            description="Schottky Barrier Diode 30V 0.5A SOD-123 (Power-Path)",
            pads=make_sod123_pads("VSYS", "VBUS"),
        ),
        # U2: Ultra-Low-Iq 1A 3.3V LDO (XC6220B331MR-G, Iq=8uA, SOT-25)
        Component(
            ref="U2",
            value="XC6220B331MR-G",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C86534",
            x=52.5,
            y=43.5,
            rot=0.0,
            height_mm=1.45,
            body_w=2.9,
            body_h=2.8,
            sch_x=130,
            sch_y=35,
            symbol="Regulator_Linear:XC6220B331MR",
            description="Ultra-Low-Iq 8uA 1A 3.3V LDO Voltage Regulator SOT-23-5",
            pads=make_sot23_5_pads(["VSYS", "GND", "VSYS", "NC_LDO4", "+3V3"]),
        ),
        # U4: PCF8563T Ultra-Low-Power RTC (0.25uA standby, SOIC-8, H=1.75mm)
        Component(
            ref="U4",
            value="PCF8563T",
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            lcsc="C7440",
            x=34.0,
            y=16.0,
            rot=0.0,
            height_mm=1.75,
            body_w=6.0,
            body_h=4.9,
            sch_x=85,
            sch_y=90,
            symbol="Timer_RTC:PCF8563T",
            description="I2C Real-Time Clock/Calendar 0.25uA Wake Timer SOIC-8",
            pads=make_soic8_pads(["RTC_OSCI", "RTC_OSCO", "RTC_INT", "GND", "I2C_SDA", "I2C_SCL", "NC_CLKOUT", "+3V3"]),
        ),
        # Y1: 32.768kHz Crystal (3215 SMD, H=0.9mm)
        Component(
            ref="Y1",
            value="32.768kHz_12.5pF",
            footprint="Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm",
            lcsc="C32346",
            x=26.5,
            y=16.0,
            rot=90.0,
            height_mm=0.9,
            body_w=3.2,
            body_h=1.5,
            sch_x=65,
            sch_y=90,
            symbol="Device:Crystal",
            description="32.768kHz ±20ppm 12.5pF SMD Crystal 3215",
            pads=[Pad("1", -1.25, 0.0, 0.9, 1.4, "RTC_OSCI"), Pad("2", 1.25, 0.0, 0.9, 1.4, "RTC_OSCO")],
        ),
        # J2: Battery Connector (JST-GH 2-pin 1.25mm right-angle, top-left toward battery +Z wire exit)
        Component(
            ref="J2",
            value="SM02B-GHS-TB",
            footprint="Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
            lcsc="C160390",
            x=12.0,
            y=14.0,
            rot=270.0,
            height_mm=2.9,
            body_w=5.75,
            body_h=4.25,
            sch_x=35,
            sch_y=70,
            symbol="Connector:Conn_01x02_Pin",
            description="JST-GH 2-pin 1.25mm Horizontal Battery Connector (1S 3.7V LiPo)",
            pads=make_jst_pads(2, 1.25, ["VBAT", "GND"]),
        ),
        # J3: 24-pin 0.5mm E-Ink FPC Bottom-Contact ZIF (left-bottom facing -X toward Phase 1 FPC corridor)
        Component(
            ref="J3",
            value="AFC01-S24FCA-00",
            footprint="Connector_FFC-FPC:Hirose_FH12-24S-0.5SH_1x24-1MP_P0.50mm_Horizontal",
            lcsc="C2856800",
            x=11.5,
            y=37.5,
            rot=270.0,
            height_mm=2.0,
            body_w=16.5,
            body_h=5.2,
            sch_x=220,
            sch_y=120,
            symbol="Connector:Conn_01x24_FPC",
            description="24-Pin 0.5mm Pitch FPC ZIF Connector for 7.3-inch Spectra 6 E-Ink",
            pads=make_fpc24_pads(fpc24_nets),
        ),
        # J5: PTT Switch Header (JST-SH 2-pin 1.0mm, directly above Phase 1 PTT switch at enc X=32 -> pcb X=16)
        Component(
            ref="J5",
            value="SM02B-SRSS-TB",
            footprint="Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal",
            lcsc="C160402",
            x=16.0,
            y=52.0,
            rot=180.0,
            height_mm=2.9,
            body_w=5.0,
            body_h=4.3,
            sch_x=35,
            sch_y=125,
            symbol="Connector:Conn_01x02_Pin",
            description="JST-SH 2-pin 1.0mm Push-To-Talk Switch Connector",
            pads=make_jst_pads(2, 1.0, ["PTT_BTN", "GND"]),
        ),
        # J4: INMP441 I2S Mic Sub-Board Header (JST-SH 6-pin 1.0mm, bottom edge toward acoustic grille)
        Component(
            ref="J4",
            value="SM06B-SRSS-TB",
            footprint="Connector_JST:JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal",
            lcsc="C160406",
            x=32.0,
            y=52.0,
            rot=180.0,
            height_mm=2.9,
            body_w=9.0,
            body_h=4.3,
            sch_x=35,
            sch_y=150,
            symbol="Connector:Conn_01x06_Pin",
            description="JST-SH 6-pin 1.0mm INMP441 I2S MEMS Microphone Sub-board Header",
            pads=make_jst_pads(6, 1.0, ["VDD_MIC", "GND", "I2S_SCK", "I2S_WS", "I2S_SD", "GND"]),
        ),
        # Q1: E-Ink High-Side Power Gate PMOS (SI2301CDS)
        Component(
            ref="Q1",
            value="SI2301CDS",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C10487",
            x=24.5,
            y=28.0,
            rot=0.0,
            height_mm=1.12,
            body_w=2.9,
            body_h=2.4,
            sch_x=175,
            sch_y=70,
            symbol="Device:Q_PMOS_GSD",
            description="E-Ink Power-Gating PMOS (cuts boost leakage in deep sleep)",
            pads=make_sot23_3_pads("EPD_PWR_EN", "+3V3", "EPD_VCI"),
        ),
        # Q2: Microphone High-Side Power Gate PMOS (SI2301CDS)
        Component(
            ref="Q2",
            value="SI2301CDS",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C10487",
            x=39.0,
            y=45.0,
            rot=0.0,
            height_mm=1.12,
            body_w=2.9,
            body_h=2.4,
            sch_x=75,
            sch_y=150,
            symbol="Device:Q_PMOS_GSD",
            description="INMP441 Power-Gating PMOS (0uA mic sleep current)",
            pads=make_sot23_3_pads("MIC_PWR_EN", "+3V3", "VDD_MIC"),
        ),
        # E-Ink Boost Converter Stage (L1, Q3, D1, D2, D3)
        Component(
            ref="L1",
            value="10uH_1.5A",
            footprint="Inductor_SMD:L_Taiyo-Yuden_NR-3015",
            lcsc="C167220",
            x=21.5,
            y=35.5,
            rot=0.0,
            height_mm=1.5,
            body_w=3.2,
            body_h=3.2,
            sch_x=175,
            sch_y=105,
            symbol="Device:L",
            description="10uH 1.5A Shielded SMD Power Inductor NR3015 (H=1.5mm)",
            pads=[Pad("1", -1.2, 0.0, 1.0, 2.7, "EPD_VCI"), Pad("2", 1.2, 0.0, 1.0, 2.7, "EPD_SW")],
        ),
        Component(
            ref="Q3",
            value="AO3400A",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C20917",
            x=27.5,
            y=35.5,
            rot=0.0,
            height_mm=1.12,
            body_w=2.9,
            body_h=2.4,
            sch_x=185,
            sch_y=115,
            symbol="Device:Q_NMOS_GSD",
            description="N-Channel MOSFET 30V 5.7A SOT-23 (E-Ink Boost Switch)",
            pads=make_sot23_3_pads("EPD_GDR", "EPD_RESE", "EPD_SW"),
        ),
        Component(
            ref="D1",
            value="MBR0530",
            footprint="Diode_SMD:D_SOD-123",
            lcsc="C20549",
            x=22.0,
            y=41.0,
            rot=0.0,
            height_mm=1.25,
            body_w=3.7,
            body_h=1.6,
            sch_x=195,
            sch_y=100,
            symbol="Device:D_Schottky",
            description="Schottky Diode 30V 0.5A SOD-123 (PREVGH Rectifier)",
            pads=make_sod123_pads("EPD_PREVGH", "EPD_SW"),
        ),
        Component(
            ref="D2",
            value="MBR0530",
            footprint="Diode_SMD:D_SOD-123",
            lcsc="C20549",
            x=28.0,
            y=41.0,
            rot=0.0,
            height_mm=1.25,
            body_w=3.7,
            body_h=1.6,
            sch_x=195,
            sch_y=115,
            symbol="Device:D_Schottky",
            description="Schottky Diode 30V 0.5A SOD-123 (PREVGL Charge Pump)",
            pads=make_sod123_pads("GND", "EPD_CP_NEG"),
        ),
        Component(
            ref="D3",
            value="MBR0530",
            footprint="Diode_SMD:D_SOD-123",
            lcsc="C20549",
            x=34.0,
            y=41.0,
            rot=0.0,
            height_mm=1.25,
            body_w=3.7,
            body_h=1.6,
            sch_x=195,
            sch_y=130,
            symbol="Device:D_Schottky",
            description="Schottky Diode 30V 0.5A SOD-123 (PREVGL Clamp)",
            pads=make_sod123_pads("EPD_CP_NEG", "EPD_PREVGL"),
        ),
        # Debug/Flashing micro tactile switches & status LED
        Component(
            ref="SW1",
            value="RESET_SW",
            footprint="Button_Switch_SMD:SW_SPST_PTS810",
            lcsc="C318884",
            x=72.0,
            y=13.0,
            rot=0.0,
            height_mm=2.5,
            body_w=4.2,
            body_h=3.2,
            sch_x=110,
            sch_y=70,
            symbol="Switch:SW_Push",
            description="Low-Profile SMD Tactile Switch (EN/Reset, H=2.5mm)",
            pads=[Pad("1", -1.9, 0.0, 1.0, 1.2, "ESP_EN"), Pad("2", 1.9, 0.0, 1.0, 1.2, "GND")],
        ),
        Component(
            ref="SW2",
            value="BOOT_SW",
            footprint="Button_Switch_SMD:SW_SPST_PTS810",
            lcsc="C318884",
            x=72.0,
            y=19.5,
            rot=0.0,
            height_mm=2.5,
            body_w=4.2,
            body_h=3.2,
            sch_x=110,
            sch_y=85,
            symbol="Switch:SW_Push",
            description="Low-Profile SMD Tactile Switch (GPIO0 Boot, H=2.5mm)",
            pads=[Pad("1", -1.9, 0.0, 1.0, 1.2, "ESP_BOOT"), Pad("2", 1.9, 0.0, 1.0, 1.2, "GND")],
        ),
        Component(
            ref="LED1",
            value="AMBER_0603",
            footprint="LED_SMD:LED_0603_1608Metric",
            lcsc="C72038",
            x=68.5,
            y=50.0,
            rot=0.0,
            height_mm=0.8,
            body_w=1.6,
            body_h=0.8,
            sch_x=155,
            sch_y=155,
            symbol="Device:LED",
            description="0603 Warm Amber Status LED",
            pads=make_0603_pads("LED_STAT_R", "GND"),
        ),
    ]

    # Resistors (0603 SMD, H=0.55mm)
    resistors = [
        ("R1", "5.1k", "C23186", 76.5, 24.5, "USB_CC1", "GND", "USB-C CC1 5.1kΩ Pull-Down"),
        ("R2", "5.1k", "C23186", 76.5, 35.5, "USB_CC2", "GND", "USB-C CC2 5.1kΩ Pull-Down"),
        ("R3", "2.0k", "C22975", 75.5, 42.5, "CHG_PROG", "GND", "MCP73831 500mA Charge Current Set"),
        ("R4", "10k", "C25804", 66.0, 47.0, "VBUS", "GND", "Power-Path PMOS Gate Pull-Down"),
        ("R5", "10k", "C25804", 43.0, 12.0, "+3V3", "ESP_EN", "ESP32-S3 EN Pull-Up"),
        ("R6", "10k", "C25804", 43.0, 15.0, "+3V3", "ESP_BOOT", "ESP32-S3 GPIO0 Boot Pull-Up"),
        ("R7", "4.7k", "C23162", 39.5, 12.0, "+3V3", "I2C_SDA", "I2C SDA Pull-Up"),
        ("R8", "4.7k", "C23162", 39.5, 15.0, "+3V3", "I2C_SCL", "I2C SCL Pull-Up"),
        ("R9", "100k", "C25803", 39.5, 18.0, "+3V3", "RTC_INT", "PCF8563 /INT Open-Drain Pull-Up"),
        ("R10", "100k", "C25803", 21.5, 51.0, "+3V3", "PTT_BTN", "PTT Button Pull-Up"),
        ("R11", "100k", "C25803", 28.5, 28.0, "+3V3", "EPD_PWR_EN", "EPD Power-Gate Pull-Up (Default Off)"),
        ("R12", "100k", "C25803", 43.0, 45.0, "+3V3", "MIC_PWR_EN", "Mic Power-Gate Pull-Up (Default Off)"),
        ("R13", "0.47R_1%", "C25120", 31.5, 35.5, "EPD_RESE", "GND", "E-Ink Boost Current Sense 0.47Ω 1%"),
        ("R14", "1M", "C22935", 19.0, 14.0, "VBAT", "BAT_ADC", "Battery ADC Upper Divider 1MΩ (<2uA)"),
        ("R15", "1M", "C22935", 19.0, 17.0, "BAT_ADC", "GND", "Battery ADC Lower Divider 1MΩ"),
        ("R16", "1k", "C21190", 64.5, 50.0, "LED_STAT", "LED_STAT_R", "Status LED Current Limiting 1kΩ"),
        ("R17", "0R", "C21189", 18.5, 31.5, "EPD_BS1", "GND", "E-Ink 4-Wire SPI Mode Select (BS1=GND)"),
    ]
    for idx, (ref, val, lcsc, x, y, n1, n2, desc) in enumerate(resistors):
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc=lcsc,
                x=x,
                y=y,
                height_mm=0.55,
                body_w=1.6,
                body_h=0.8,
                sch_x=30 + (idx % 6) * 25,
                sch_y=195 + (idx // 6) * 15,
                symbol="Device:R",
                description=desc,
                pads=make_0603_pads(n1, n2),
            )
        )

    # Capacitors (0603 SMD, H=0.9mm)
    caps = [
        ("C1", "10uF_10V", "C19702", 71.0, 37.5, "VBUS", "GND", "USB VBUS Input Bulk Cap"),
        ("C2", "10uF_10V", "C19702", 62.5, 48.0, "VBAT", "GND", "LiPo Battery Decoupling"),
        ("C3", "10uF_10V", "C19702", 57.0, 43.5, "VSYS", "GND", "LDO Input Bulk Cap"),
        ("C4", "22uF_10V", "C59461", 48.0, 43.5, "+3V3", "GND", "3.3V Rail Bulk Cap (Wi-Fi TX Peak)"),
        ("C5", "22uF_10V", "C59461", 48.0, 46.5, "+3V3", "GND", "3.3V Rail Secondary Bulk Cap"),
        ("C6", "100nF_16V", "C14663", 43.0, 21.5, "+3V3", "GND", "ESP32-S3 VDD Decoupling"),
        ("C7", "1uF_16V", "C15849", 43.0, 24.5, "ESP_EN", "GND", "ESP32-S3 EN Reset RC Delay"),
        ("C8", "100nF_16V", "C14663", 34.0, 11.5, "+3V3", "GND", "PCF8563 RTC Decoupling"),
        ("C9", "12pF_50V", "C1642", 26.5, 12.0, "RTC_OSCI", "GND", "32.768kHz Crystal Load Cap"),
        ("C10", "12pF_50V", "C1642", 26.5, 20.0, "RTC_OSCO", "GND", "32.768kHz Crystal Load Cap"),
        ("C11", "100nF_16V", "C14663", 19.0, 20.0, "BAT_ADC", "GND", "Battery ADC RC Filter"),
        ("C12", "100nF_16V", "C14663", 21.5, 48.0, "PTT_BTN", "GND", "PTT Hardware Debounce Cap"),
        ("C13", "1uF_16V", "C15849", 21.5, 24.5, "EPD_VCI", "GND", "E-Ink VCI Decoupling"),
        ("C14", "1uF_16V", "C15849", 25.5, 24.5, "EPD_VDD", "GND", "E-Ink Internal Logic VDD Cap"),
        ("C15", "1uF_50V", "C15850", 22.0, 44.5, "EPD_PREVGH", "GND", "E-Ink +15V..+20V Boost Cap 50V X7R"),
        ("C16", "1uF_50V", "C15850", 28.0, 44.5, "EPD_SW", "EPD_CP_NEG", "E-Ink Charge Pump Flying Cap 50V"),
        ("C17", "1uF_50V", "C15850", 34.0, 44.5, "EPD_PREVGL", "GND", "E-Ink -15V..-20V Boost Cap 50V X7R"),
        ("C18", "1uF_50V", "C15850", 17.5, 44.5, "EPD_VSH", "GND", "E-Ink VSH Source Cap 50V"),
        ("C19", "1uF_50V", "C15850", 17.5, 41.5, "EPD_VSL", "GND", "E-Ink VSL Source Cap 50V"),
        ("C20", "1uF_50V", "C15850", 17.5, 38.5, "EPD_VCOM", "GND", "E-Ink VCOM Stabilization Cap 50V"),
        ("C21", "1uF_50V", "C15850", 17.5, 35.5, "EPD_VGL", "GND", "E-Ink VGL Gate Cap 50V"),
        ("C22", "100nF_16V", "C14663", 39.0, 49.0, "VDD_MIC", "GND", "Mic Rail Decoupling"),
    ]
    for idx, (ref, val, lcsc, x, y, n1, n2, desc) in enumerate(caps):
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint="Capacitor_SMD:C_0603_1608Metric",
                lcsc=lcsc,
                x=x,
                y=y,
                height_mm=0.9,
                body_w=1.6,
                body_h=0.8,
                sch_x=30 + (idx % 6) * 25,
                sch_y=240 + (idx // 6) * 15,
                symbol="Device:C",
                description=desc,
                pads=make_0603_pads(n1, n2),
            )
        )

    return bw, bh, holes, comps


def rotate_point(x: float, y: float, deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return round(x * c - y * s, 4), round(x * s + y * c, 4)


def pad_world_xy(comp: Component, pad: Pad) -> tuple[float, float]:
    # KiCad footprint rotation is counter-clockwise in screen-down Y coordinates
    dx, dy = rotate_point(pad.x, pad.y, -comp.rot)
    return round(comp.x + dx, 4), round(comp.y + dy, 4)


def collect_nets(comps: list[Component]) -> dict[str, int]:
    names = sorted({p.net for c in comps for p in c.pads if p.net})
    net_map = {"": 0}
    for idx, name in enumerate(names, start=1):
        net_map[name] = idx
    return net_map


def build_routes(comps: list[Component], net_map: dict[str, int]) -> tuple[list[dict], list[dict]]:
    """Build clean Manhattan PCB segments + vias for all non-plane nets (GND/3V3 use In1/In2 planes via stitching vias)."""
    by_net: dict[str, list[tuple[float, float, str]]] = {}
    for comp in comps:
        for pad in comp.pads:
            if not pad.net or pad.net.startswith("NC_"):
                continue
            wx, wy = pad_world_xy(comp, pad)
            by_net.setdefault(pad.net, []).append((wx, wy, f"{comp.ref}.{pad.num}"))

    segments: list[dict] = []
    vias: list[dict] = []

    for net_name, pts in sorted(by_net.items()):
        net_id = net_map[net_name]
        if net_name in ("GND", "+3V3"):
            # Drop stitching/fanout via near each pad to internal solid plane (In1.Cu=GND, In2.Cu=+3V3)
            for idx, (x, y, _) in enumerate(pts):
                vx = round(min(max(x + (0.6 if idx % 2 == 0 else -0.6), 2.0), 83.0), 3)
                vy = round(min(max(y + 0.6, 2.0), 58.0), 3)
                segments.append({"x1": x, "y1": y, "x2": vx, "y2": vy, "w": 0.25, "layer": "F.Cu", "net": net_id})
                vias.append({"x": vx, "y": vy, "size": 0.5, "drill": 0.25, "net": net_id})
            continue

        if len(pts) < 2:
            continue

        # Minimum spanning tree (Prim's) for clean short routing
        width = 0.4 if net_name in ("VBUS", "VBAT", "VSYS", "EPD_VCI", "EPD_SW", "VDD_MIC") else 0.2
        used = {0}
        while len(used) < len(pts):
            best = None
            best_d = 1e9
            for u in used:
                for v in range(len(pts)):
                    if v in used:
                        continue
                    d = abs(pts[u][0] - pts[v][0]) + abs(pts[u][1] - pts[v][1])
                    if d < best_d:
                        best_d = d
                        best = (u, v)
            assert best is not None
            u, v = best
            used.add(v)
            x1, y1, _ = pts[u]
            x2, y2, _ = pts[v]
            # Manhattan L-route: horizontal on F.Cu, vertical on B.Cu if long to avoid crossings
            if abs(x1 - x2) > 0.05 and abs(y1 - y2) > 0.05:
                mx, my = x2, y1
                if best_d > 14.0:
                    segments.append({"x1": x1, "y1": y1, "x2": mx, "y2": my, "w": width, "layer": "F.Cu", "net": net_id})
                    vias.append({"x": mx, "y": my, "size": 0.5, "drill": 0.25, "net": net_id})
                    segments.append({"x1": mx, "y1": my, "x2": x2, "y2": y2, "w": width, "layer": "B.Cu", "net": net_id})
                    vias.append({"x": x2, "y": y2, "size": 0.5, "drill": 0.25, "net": net_id})
                else:
                    segments.append({"x1": x1, "y1": y1, "x2": mx, "y2": my, "w": width, "layer": "F.Cu", "net": net_id})
                    segments.append({"x1": mx, "y1": my, "x2": x2, "y2": y2, "w": width, "layer": "F.Cu", "net": net_id})
            else:
                segments.append({"x1": x1, "y1": y1, "x2": x2, "y2": y2, "w": width, "layer": "F.Cu", "net": net_id})

    return segments, vias


def write_kicad_pro(path: Path, name: str) -> None:
    proj = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.2,
                    "silk_line_width": 0.12,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.1,
                    "min_via_diameter": 0.45,
                    "min_through_hole_diameter": 0.25,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": f"{name}.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "clearance": 0.15,
                    "name": "Default",
                    "track_width": 0.2,
                    "via_diameter": 0.5,
                    "via_drill": 0.25,
                },
                {
                    "clearance": 0.2,
                    "name": "Power",
                    "track_width": 0.4,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
            ]
        },
        "schematic": {"drawing": {"default_line_thickness": 6.0}},
    }
    path.write_text(json.dumps(proj, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(path: Path, title: str, comps: list[Component]) -> None:
    lines = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "voicecanvas_parametric_kicad")',
        '  (generator_version "1.0")',
        f'  (uuid "{det_uuid(title + ":sch")}")',
        '  (paper "A3")',
        '  (title_block',
        f'    (title "{title}")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild - MIT License")',
        '    (comment 1 "Project #61 VoiceCanvas (ai-voice-canvas-epaper-frame)")',
        '    (comment 2 "Aligned 100% to Phase 1 MECHANICAL_INTERFACE.json")',
        '  )',
        '  (lib_symbols',
    ]

    # Emit minimal valid KiCad 8 lib_symbol definitions per unique symbol used
    seen_syms: dict[str, list[Pad]] = {}
    for c in comps:
        if c.symbol not in seen_syms:
            seen_syms[c.symbol] = c.pads

    for sym_name, pads in sorted(seen_syms.items()):
        pin_count = max(1, len(pads))
        box_h = max(5.08, ((pin_count + 1) // 2) * 2.54)
        lines.extend([
            f'    (symbol "{sym_name}" (in_bom yes) (on_board yes)',
            '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Value" "{sym_name.split(":")[-1]}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
            f'      (symbol "{sym_name.split(":")[-1]}_0_1"',
            f'        (rectangle (start -5.08 {-box_h / 2:.2f}) (end 5.08 {box_h / 2:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))',
            '      )',
            f'      (symbol "{sym_name.split(":")[-1]}_1_1"',
        ])
        for idx, p in enumerate(pads):
            side = -1 if idx % 2 == 0 else 1
            px = -7.62 if side == -1 else 7.62
            py = round(-box_h / 2.0 + 1.27 + (idx // 2) * 2.54, 2)
            angle = 0 if side == -1 else 180
            pin_label = p.net if p.net else f"P{p.num}"
            lines.append(
                f'        (pin passive line (at {px:.2f} {py:.2f} {angle}) (length 2.54) '
                f'(name "{pin_label}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.extend(['      )', '    )'])

    lines.append('  )')

    # Place symbol instances and attach global net labels to every connected pin
    for c in comps:
        suuid = det_uuid(f"{title}:sym:{c.ref}")
        in_bom = "no" if c.dnp else "yes"
        lines.extend([
            f'  (symbol (lib_id "{c.symbol}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1)',
            f'    (exclude_from_sim no) (in_bom {in_bom}) (on_board yes) (dnp {"yes" if c.dnp else "no"})',
            f'    (uuid "{suuid}")',
            f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - 3.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + 3.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y + 5.0:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y + 6.5:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
            f'    (property "Description" "{c.description}" (at {c.sch_x:.2f} {c.sch_y + 8.0:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
        ])
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"{title}:pin:{c.ref}:{p.num}")}"))')
        lines.append('  )')

        box_h = max(5.08, ((max(1, len(c.pads)) + 1) // 2) * 2.54)
        for idx, p in enumerate(c.pads):
            if not p.net or p.net.startswith("NC_"):
                continue
            side = -1 if idx % 2 == 0 else 1
            lx = c.sch_x + (-7.62 if side == -1 else 7.62)
            ly = round(c.sch_y + (-box_h / 2.0 + 1.27 + (idx // 2) * 2.54), 2)
            ang = 180 if side == -1 else 0
            lines.append(
                f'  (global_label "{p.net}" (shape bidirectional) (at {lx:.2f} {ly:.2f} {ang}) '
                f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"{title}:lbl:{c.ref}:{p.num}")}"))'
            )

    lines.append(')')
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(
    path: Path,
    title: str,
    bw: float,
    bh: float,
    thickness: float,
    holes: list[tuple[float, float]],
    hole_keepout_r: float,
    comps: list[Component],
    net_map: dict[str, int],
    segments: list[dict],
    vias: list[dict],
    four_layer: bool = True,
) -> None:
    lines = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "voicecanvas_parametric_kicad")',
        '  (generator_version "1.0")',
        '  (general',
        f'    (thickness {thickness})',
        '    (legacy_teardrops no)',
        '  )',
        '  (paper "A4")',
        '  (title_block',
        f'    (title "{title}")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild - MIT License")',
        '  )',
        '  (layers',
        '    (0 "F.Cu" signal)',
    ]
    if four_layer:
        lines.extend([
            '    (1 "In1.Cu" power "GND")',
            '    (2 "In2.Cu" power "+3V3")',
        ])
    lines.extend([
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
        '  )',
    ])

    for name, nid in sorted(net_map.items(), key=lambda kv: kv[1]):
        lines.append(f'  (net {nid} "{name}")')

    # Board outline on Edge.Cuts (exact bw x bh)
    outline_pts = [(0.0, 0.0), (bw, 0.0), (bw, bh), (0.0, bh)]
    for i in range(4):
        x1, y1 = outline_pts[i]
        x2, y2 = outline_pts[(i + 1) % 4]
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"{title}:edge:{i}")}"))'
        )

    # Silkscreen title
    lines.append(
        f'  (gr_text "VoiceCanvas Rev1.0 (MIT)" (at {bw / 2:.2f} {bh - 2.2:.2f} 0) '
        f'(layer "F.SilkS") (uuid "{det_uuid(title + ":silk")}") (effects (font (size 1.0 1.0) (thickness 0.15))))'
    )

    # Mounting hole keepout zones (R = hole_keepout_r)
    for idx, (hx, hy) in enumerate(holes):
        poly_pts = []
        for k in range(12):
            ang = 2 * math.pi * k / 12.0
            px = round(hx + hole_keepout_r * math.cos(ang), 3)
            py = round(hy + hole_keepout_r * math.sin(ang), 3)
            poly_pts.append(f'(xy {px} {py})')
        lines.extend([
            f'  (zone (net 0) (net_name "") (layers "F&B.Cu") (uuid "{det_uuid(f"{title}:keepout:{idx}")}")',
            '    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed))',
            f'    (polygon (pts {" ".join(poly_pts)}))',
            '  )',
        ])

    # ESP32-S3 PCB antenna keepout zone on all 4 copper layers (top of U1: X in [46, 64], Y in [0, 12.5])
    if four_layer:
        lines.extend([
            f'  (zone (net 0) (net_name "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu") (uuid "{det_uuid(title + ":rfkeepout")}")',
            '    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed))',
            '    (polygon (pts (xy 46.0 0.0) (xy 64.0 0.0) (xy 64.0 12.5) (xy 46.0 12.5)))',
            '  )',
            # In1.Cu solid GND plane
            f'  (zone (net {net_map["GND"]}) (net_name "GND") (layer "In1.Cu") (uuid "{det_uuid(title + ":plane_gnd")}")',
            '    (connect_pads (clearance 0.2)) (min_thickness 0.2)',
            '    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))',
            f'    (polygon (pts (xy 0.5 0.5) (xy {bw - 0.5:.2f} 0.5) (xy {bw - 0.5:.2f} {bh - 0.5:.2f}) (xy 0.5 {bh - 0.5:.2f})))',
            '  )',
            # In2.Cu +3V3 plane
            f'  (zone (net {net_map["+3V3"]}) (net_name "+3V3") (layer "In2.Cu") (uuid "{det_uuid(title + ":plane_3v3")}")',
            '    (connect_pads (clearance 0.2)) (min_thickness 0.2)',
            '    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))',
            f'    (polygon (pts (xy 1.0 1.0) (xy {bw - 1.0:.2f} 1.0) (xy {bw - 1.0:.2f} {bh - 1.0:.2f}) (xy 1.0 {bh - 1.0:.2f})))',
            '  )',
        ])

    # Footprints
    for c in comps:
        fuuid = det_uuid(f"{title}:fp:{c.ref}")
        lines.extend([
            f'  (footprint "{c.footprint}"',
            f'    (layer "{c.layer}")',
            f'    (uuid "{fuuid}")',
            f'    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})',
            f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h / 2 - 1.0:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid(title + ":ref:" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "Value" "{c.value}" (at 0 {c.body_h / 2 + 1.0:.2f} 0) (layer "F.Fab") (uuid "{det_uuid(title + ":val:" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (fp_rect (start {-c.body_w / 2:.3f} {-c.body_h / 2:.3f}) (end {c.body_w / 2:.3f} {c.body_h / 2:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.Fab") (uuid "{det_uuid(title + ":fab:" + c.ref)}"))',
            f'    (fp_rect (start {-c.body_w / 2 - 0.25:.3f} {-c.body_h / 2 - 0.25:.3f}) (end {c.body_w / 2 + 0.25:.3f} {c.body_h / 2 + 0.25:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid(title + ":crt:" + c.ref)}"))',
        ])
        for p in c.pads:
            nid = net_map.get(p.net, 0)
            net_expr = f' (net {nid} "{p.net}")' if nid else ''
            drill_expr = f' (drill {p.drill:.3f})' if p.drill > 0 else ''
            rr_expr = ' (roundrect_rratio 0.2)' if p.shape == 'roundrect' else ''
            lines.append(
                f'    (pad "{p.num}" {p.pad_type} {p.shape} (at {p.x:.3f} {p.y:.3f}) '
                f'(size {p.w:.3f} {p.h:.3f}){drill_expr} (layers {p.layers}){rr_expr}{net_expr} '
                f'(uuid "{det_uuid(f"{title}:pad:{c.ref}:{p.num}")}"))'
            )
        lines.append('  )')

    # Copper track segments & vias
    for idx, seg in enumerate(segments):
        lines.append(
            f'  (segment (start {seg["x1"]:.3f} {seg["y1"]:.3f}) (end {seg["x2"]:.3f} {seg["y2"]:.3f}) '
            f'(width {seg["w"]:.3f}) (layer "{seg["layer"]}") (net {seg["net"]}) '
            f'(uuid "{det_uuid(f"{title}:seg:{idx}")}"))'
        )
    for idx, via in enumerate(vias):
        lines.append(
            f'  (via (at {via["x"]:.3f} {via["y"]:.3f}) (size {via["size"]:.3f}) (drill {via["drill"]:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {via["net"]}) (uuid "{det_uuid(f"{title}:via:{idx}")}"))'
        )

    lines.append(')')
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(v: float) -> int:
    # FSLAX46Y46 (mm, 4.6 format -> multiply by 1e6)
    return round(v * 1_000_000)


def write_gerbers_and_drill(
    bw: float,
    bh: float,
    comps: list[Component],
    segments: list[dict],
    vias: list[dict],
) -> None:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    header = [
        "G04 VoiceCanvas Rev1.0 - Generated from MECHANICAL_INTERFACE.json*",
        "%TF.GenerationSoftware,VoiceCanvas,ParametricKiCad,1.0*%",
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "%LPD*%",
    ]

    # 1. Edge_Cuts.gm1
    edge_lines = header + [
        "%TF.FileFunction,Profile,NP*%",
        "%ADD10C,0.100000*%",
        "D10*",
        f"X{mm_to_gerber(0)}Y{mm_to_gerber(0)}D02*",
        f"X{mm_to_gerber(bw)}Y{mm_to_gerber(0)}D01*",
        f"X{mm_to_gerber(bw)}Y{mm_to_gerber(bh)}D01*",
        f"X{mm_to_gerber(0)}Y{mm_to_gerber(bh)}D01*",
        f"X{mm_to_gerber(0)}Y{mm_to_gerber(0)}D01*",
        "M02*",
    ]
    (GERBER_DIR / "voicecanvas_main-Edge_Cuts.gm1").write_text("\n".join(edge_lines) + "\n", encoding="utf-8")

    # 2. Copper layers (F.Cu, B.Cu, In1.Cu, In2.Cu)
    def write_copper_layer(filename: str, layer_name: str, file_func: str) -> None:
        apertures: dict[str, int] = {}
        next_d = 10
        body: list[str] = []

        def get_ap(spec: str) -> int:
            nonlocal next_d
            if spec not in apertures:
                apertures[spec] = next_d
                next_d += 1
            return apertures[spec]

        # Pads on this layer
        for c in comps:
            for p in c.pads:
                if p.pad_type == "np_thru_hole":
                    continue
                if layer_name == "F.Cu" or p.pad_type == "thru_hole":
                    wx, wy = pad_world_xy(c, p)
                    # Gerber Y is bottom-up: y_gerb = bh - wy
                    gy = bh - wy
                    pw, ph = (p.h, p.w) if int(c.rot) % 180 == 90 else (p.w, p.h)
                    spec = f"C,{pw:.6f}" if p.shape == "circle" else f"R,{pw:.6f}X{ph:.6f}"
                    dcode = get_ap(spec)
                    body.append(f"D{dcode}*")
                    body.append(f"X{mm_to_gerber(wx)}Y{mm_to_gerber(gy)}D03*")

        # Track segments on this layer
        for seg in segments:
            if seg["layer"] != layer_name:
                continue
            dcode = get_ap(f"C,{seg['w']:.6f}")
            body.append(f"D{dcode}*")
            body.append(f"X{mm_to_gerber(seg['x1'])}Y{mm_to_gerber(bh - seg['y1'])}D02*")
            body.append(f"X{mm_to_gerber(seg['x2'])}Y{mm_to_gerber(bh - seg['y2'])}D01*")

        # Via annular rings
        for via in vias:
            dcode = get_ap(f"C,{via['size']:.6f}")
            body.append(f"D{dcode}*")
            body.append(f"X{mm_to_gerber(via['x'])}Y{mm_to_gerber(bh - via['y'])}D03*")

        # Solid plane fill outline for internal layers
        if layer_name in ("In1.Cu", "In2.Cu"):
            margin = 0.5 if layer_name == "In1.Cu" else 1.0
            dcode = get_ap("C,0.200000")
            body.extend([
                f"D{dcode}*",
                "G36*",
                f"X{mm_to_gerber(margin)}Y{mm_to_gerber(margin)}D02*",
                f"X{mm_to_gerber(bw - margin)}Y{mm_to_gerber(margin)}D01*",
                f"X{mm_to_gerber(bw - margin)}Y{mm_to_gerber(bh - margin)}D01*",
                f"X{mm_to_gerber(margin)}Y{mm_to_gerber(bh - margin)}D01*",
                f"X{mm_to_gerber(margin)}Y{mm_to_gerber(margin)}D01*",
                "G37*",
            ])

        ap_defs = [f"%ADD{code}{spec}*%" for spec, code in sorted(apertures.items(), key=lambda kv: kv[1])]
        out = header + [f"%TF.FileFunction,{file_func}*%"] + ap_defs + body + ["M02*"]
        (GERBER_DIR / filename).write_text("\n".join(out) + "\n", encoding="utf-8")

    write_copper_layer("voicecanvas_main-F_Cu.gtl", "F.Cu", "Copper,L1,Top")
    write_copper_layer("voicecanvas_main-In1_Cu.g2l", "In1.Cu", "Copper,L2,Inr")
    write_copper_layer("voicecanvas_main-In2_Cu.g3l", "In2.Cu", "Copper,L3,Inr")
    write_copper_layer("voicecanvas_main-B_Cu.gbl", "B.Cu", "Copper,L4,Bot")

    # 3. Solder Mask & Silkscreen
    for suffix, func, is_top in [
        ("F_Mask.gts", "Soldermask,Top", True),
        ("B_Mask.gbs", "Soldermask,Bot", False),
    ]:
        ap_lines = ["%ADD10C,0.600000*%"]
        body = ["D10*"]
        for c in comps:
            for p in c.pads:
                if p.pad_type == "np_thru_hole":
                    continue
                if is_top or p.pad_type == "thru_hole":
                    wx, wy = pad_world_xy(c, p)
                    body.append(f"X{mm_to_gerber(wx)}Y{mm_to_gerber(bh - wy)}D03*")
        out = header + [f"%TF.FileFunction,{func}*%"] + ap_lines + body + ["M02*"]
        (GERBER_DIR / f"voicecanvas_main-{suffix}").write_text("\n".join(out) + "\n", encoding="utf-8")

    # Silkscreen component boxes on F.SilkS
    silk_body = ["%ADD10C,0.120000*%", "D10*"]
    for c in comps:
        if c.dnp:
            continue
        x1, y1 = c.x - c.body_w / 2, bh - (c.y - c.body_h / 2)
        x2, y2 = c.x + c.body_w / 2, bh - (c.y + c.body_h / 2)
        silk_body.extend([
            f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D02*",
            f"X{mm_to_gerber(x2)}Y{mm_to_gerber(y1)}D01*",
            f"X{mm_to_gerber(x2)}Y{mm_to_gerber(y2)}D01*",
            f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y2)}D01*",
            f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D01*",
        ])
    (GERBER_DIR / "voicecanvas_main-F_Silkscreen.gto").write_text(
        "\n".join(header + ["%TF.FileFunction,Legend,Top*%"] + silk_body + ["M02*"]) + "\n", encoding="utf-8"
    )
    (GERBER_DIR / "voicecanvas_main-B_Silkscreen.gbo").write_text(
        "\n".join(header + ["%TF.FileFunction,Legend,Bot*%", "M02*"]) + "\n", encoding="utf-8"
    )

    # 4. Excellon Drill file
    drills_by_size: dict[float, list[tuple[float, float]]] = {}
    for c in comps:
        for p in c.pads:
            if p.drill > 0:
                wx, wy = pad_world_xy(c, p)
                drills_by_size.setdefault(round(p.drill, 3), []).append((wx, bh - wy))
    for v in vias:
        drills_by_size.setdefault(round(v["drill"], 3), []).append((v["x"], bh - v["y"]))

    drl = ["M48", "; VoiceCanvas Rev1.0 Excellon Drill", "FMAT,2", "METRIC,TZ"]
    tool_ids: dict[float, int] = {}
    for idx, d in enumerate(sorted(drills_by_size.keys()), start=1):
        tool_ids[d] = idx
        drl.append(f"T{idx}C{d:.3f}")
    drl.append("%")
    for d, pts in sorted(drills_by_size.items()):
        drl.append(f"T{tool_ids[d]}")
        for x, y in pts:
            drl.append(f"X{x:.3f}Y{y:.3f}")
    drl.append("M30")
    (GERBER_DIR / "voicecanvas_main.drl").write_text("\n".join(drl) + "\n", encoding="utf-8")

    # Package Gerber ZIP
    zip_path = FAB_DIR / "voicecanvas_main_gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(GERBER_DIR.iterdir()):
            zf.write(f, arcname=f.name)


def write_jlcpcb_bom_cpl(bh: float, comps: list[Component]) -> None:
    # Group SMT BOM by (value, footprint, lcsc)
    groups: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if c.dnp:
            continue
        key = (c.value, c.footprint, c.lcsc)
        groups.setdefault(key, []).append(c.ref)

    with (FAB_DIR / "jlcpcb_bom.csv").open("w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(["Comment", "Designator", "Footprint", "JLCPCB Part #"])
        for (val, fp_name, lcsc), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(refs), fp_name, lcsc])

    with (FAB_DIR / "jlcpcb_cpl.csv").open("w", newline="", encoding="utf-8") as fp:
        w = csv.writer(fp)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if c.dnp:
                continue
            # JLCPCB uses bottom-left origin in mm
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{bh - c.y:.3f}mm", "Top" if c.layer == "F.Cu" else "Bottom", f"{c.rot:.1f}"])


def build_mic_subboard() -> None:
    # Compact 14.0 x 5.2 x 1.0 mm INMP441 bottom-port I2S MEMS daughterboard
    # Fits cleanly inside Phase 1 acoustic_gauge_XYZ: [16, 5.6, 6] mm
    bw, bh = 14.0, 5.2
    inmp_pads = [
        Pad("1", -1.4, -1.1, 0.7, 0.55, "I2S_SCK"),
        Pad("2", -1.4, 0.0, 0.7, 0.55, "I2S_WS"),
        Pad("3", -1.4, 1.1, 0.7, 0.55, "GND"),
        Pad("4", 1.4, 1.1, 0.7, 0.55, "I2S_SD"),
        Pad("5", 1.4, 0.0, 0.7, 0.55, "VDD_MIC"),
        Pad("6", 1.4, -1.1, 0.7, 0.55, "GND"),
        Pad("AP", 0.0, 0.0, 1.4, 1.4, "", "np_thru_hole", "circle", 1.2, '"*.Cu" "*.Mask"'),
    ]
    comps = [
        Component(
            ref="U1",
            value="INMP441ACEZ-R7",
            footprint="Sensor_Audio:InvenSense_INMP441_4.72x3.76mm",
            lcsc="C110373",
            x=4.2,
            y=2.6,
            height_mm=1.0,
            body_w=4.72,
            body_h=3.76,
            sch_x=70,
            sch_y=60,
            symbol="Sensor_Audio:INMP441",
            description="Omnidirectional Bottom-Port I2S Digital MEMS Microphone",
            pads=inmp_pads,
        ),
        Component(
            ref="C1",
            value="100nF_16V",
            footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc="C14663",
            x=8.2,
            y=1.4,
            height_mm=0.9,
            body_w=1.6,
            body_h=0.8,
            sch_x=100,
            sch_y=45,
            symbol="Device:C",
            description="INMP441 Local Decoupling Cap",
            pads=make_0603_pads("VDD_MIC", "GND"),
        ),
        Component(
            ref="J1",
            value="SM06B-SRSS-TB",
            footprint="Connector_JST:JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal",
            lcsc="C160406",
            x=11.4,
            y=2.6,
            rot=90.0,
            height_mm=2.9,
            body_w=9.0,
            body_h=4.3,
            sch_x=130,
            sch_y=60,
            symbol="Connector:Conn_01x06_Pin",
            description="JST-SH 6-pin 1.0mm Cable Header to VoiceCanvas Mainboard",
            pads=make_jst_pads(6, 1.0, ["VDD_MIC", "GND", "I2S_SCK", "I2S_WS", "I2S_SD", "GND"]),
        ),
    ]
    net_map = collect_nets(comps)
    segs, vias = build_routes(comps, net_map)
    write_kicad_pro(KICAD_DIR / "voicecanvas_mic_subboard.kicad_pro", "voicecanvas_mic_subboard")
    write_kicad_sch(KICAD_DIR / "voicecanvas_mic_subboard.kicad_sch", "VoiceCanvas INMP441 Mic Sub-Board", comps)
    write_kicad_pcb(
        KICAD_DIR / "voicecanvas_mic_subboard.kicad_pcb",
        "VoiceCanvas INMP441 Mic Sub-Board",
        bw,
        bh,
        1.0,
        [],
        0.0,
        comps,
        net_map,
        segs,
        vias,
        four_layer=False,
    )


def render_pcb_svg(
    bw: float,
    bh: float,
    holes: list[tuple[float, float]],
    keepout_r: float,
    comps: list[Component],
    segments: list[dict],
    vias: list[dict],
) -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    scale = 10.0  # 10 px per mm -> 850 x 600 board + margins
    pad_l, pad_t = 90.0, 90.0
    svg_w, svg_h = 1160, 820

    def tx(x: float) -> float:
        return pad_l + x * scale

    def ty(y: float) -> float:
        return pad_t + y * scale

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}">',
        '<rect width="100%" height="100%" fill="#161412"/>',
        '<style>text{font-family:Inter,system-ui,sans-serif;fill:#EFECE6;} .sub{fill:#A8A29A;font-size:13px;} .ref{font-size:10px;font-weight:700;fill:#FFF9EB;text-anchor:middle;} .dim{font-size:12px;fill:#E5C826;text-anchor:middle;}</style>',
        '<text x="90" y="42" font-size="22" font-weight="700">VoiceCanvas Rev1.0 — 85×60mm 4-Layer Controller PCB</text>',
        '<text x="90" y="64" class="sub">Aligned 100% to Phase 1 MECHANICAL_INTERFACE.json · ESP32-S3-WROOM-1-N16R8 · Spectra 6 24P FPC · PCF8563 RTC · INMP441 I2S · H_max=3.16mm ≤ 3.3mm</text>',
        # PCB Substrate (matte forest/charcoal solder mask)
        f'<rect x="{tx(0)}" y="{ty(0)}" width="{bw * scale}" height="{bh * scale}" rx="8" fill="#1D4D38" stroke="#E5C826" stroke-width="2.5"/>',
        # Phase 1 safe component zone (69x44mm centered -> 8..77, 8..52)
        f'<rect x="{tx(8)}" y="{ty(8)}" width="{69 * scale}" height="{44 * scale}" fill="none" stroke="#6EE7B7" stroke-width="1.2" stroke-dasharray="6 4" opacity="0.55"/>',
        f'<text x="{tx(9.2)}" y="{ty(10.2)}" font-size="11" fill="#6EE7B7" opacity="0.85">Phase 1 Safe Component Zone (69×44mm, H_front ≤ 3.3mm)</text>',
        # RF Antenna keepout
        f'<rect x="{tx(46)}" y="{ty(0)}" width="{18 * scale}" height="{12.5 * scale}" fill="#DC2626" fill-opacity="0.18" stroke="#F87171" stroke-dasharray="4 3"/>',
        f'<text x="{tx(55)}" y="{ty(4.0)}" font-size="10" fill="#FCA5A5" text-anchor="middle">RF ANTENNA KEEPOUT</text>',
    ]

    # Copper routes
    for seg in segments:
        col = "#D97706" if seg["layer"] == "F.Cu" else "#38BDF8"
        parts.append(
            f'<line x1="{tx(seg["x1"]):.1f}" y1="{ty(seg["y1"]):.1f}" x2="{tx(seg["x2"]):.1f}" y2="{ty(seg["y2"]):.1f}" '
            f'stroke="{col}" stroke-width="{max(1.2, seg["w"] * scale * 0.65):.1f}" stroke-linecap="round" opacity="0.72"/>'
        )
    for v in vias:
        parts.append(f'<circle cx="{tx(v["x"]):.1f}" cy="{ty(v["y"]):.1f}" r="2.5" fill="#FDE68A" stroke="#1F2937" stroke-width="0.8"/>')

    # Mounting holes & keepouts
    for idx, (hx, hy) in enumerate(holes):
        parts.append(f'<circle cx="{tx(hx)}" cy="{ty(hy)}" r="{keepout_r * scale}" fill="#F59E0B" fill-opacity="0.14" stroke="#F59E0B" stroke-dasharray="3 3"/>')
        parts.append(f'<circle cx="{tx(hx)}" cy="{ty(hy)}" r="{1.45 * scale}" fill="#161412" stroke="#E5E7EB" stroke-width="2"/>')
        parts.append(f'<text x="{tx(hx)}" y="{ty(hy) + 3.5}" font-size="9" fill="#E5E7EB" text-anchor="middle">H{idx + 1}</text>')

    # Components
    for c in comps:
        if c.dnp:
            continue
        w, h = (c.body_h, c.body_w) if int(c.rot) % 180 == 90 else (c.body_w, c.body_h)
        fill = "#27272A"
        if c.ref == "U1":
            fill = "#3F3F46"
        elif c.ref.startswith("J"):
            fill = "#52525B"
        elif c.ref.startswith("L"):
            fill = "#44403C"
        elif c.ref.startswith("C"):
            fill = "#92400E"
        elif c.ref.startswith("R"):
            fill = "#1E293B"
        parts.append(
            f'<rect x="{tx(c.x - w / 2):.1f}" y="{ty(c.y - h / 2):.1f}" width="{w * scale:.1f}" height="{h * scale:.1f}" '
            f'rx="2" fill="{fill}" stroke="#D6D3D1" stroke-width="1"/>'
        )
        # Pads
        for p in c.pads:
            wx, wy = pad_world_xy(c, p)
            pw, ph = (p.h, p.w) if int(c.rot) % 180 == 90 else (p.w, p.h)
            parts.append(
                f'<rect x="{tx(wx - pw / 2):.1f}" y="{ty(wy - ph / 2):.1f}" width="{max(2.0, pw * scale):.1f}" '
                f'height="{max(2.0, ph * scale):.1f}" fill="#FBBF24" opacity="0.9"/>'
            )
        if c.ref in ("U1", "U2", "U3", "U4", "U5", "J1", "J2", "J3", "J4", "J5", "L1", "Q1", "Q2", "Q3", "Q4", "Y1", "SW1", "SW2"):
            parts.append(f'<text x="{tx(c.x):.1f}" y="{ty(c.y) + 3.5:.1f}" class="ref">{c.ref}</text>')

    # Dimension callouts
    parts.extend([
        # Width 85.0 mm
        f'<line x1="{tx(0)}" y1="{ty(bh) + 28}" x2="{tx(bw)}" y2="{ty(bh) + 28}" stroke="#E5C826" stroke-width="1.4"/>',
        f'<text x="{tx(bw / 2)}" y="{ty(bh) + 46}" class="dim">85.00 mm (Hole Pitch X = 77.00 mm, USB-C Overhang +2.00 mm at X=87.00 mm)</text>',
        # Height 60.0 mm
        f'<line x1="{tx(0) - 28}" y1="{ty(0)}" x2="{tx(0) - 28}" y2="{ty(bh)}" stroke="#E5C826" stroke-width="1.4"/>',
        f'<text x="{tx(0) - 42}" y="{ty(bh / 2)}" class="dim" transform="rotate(-90 {tx(0) - 42} {ty(bh / 2)})">60.00 mm (Hole Pitch Z = 52.00 mm)</text>',
        # Right-side callout panel
        '<rect x="975" y="90" width="164" height="600" rx="8" fill="#211E1B" stroke="#3F3A34"/>',
        '<text x="990" y="120" font-size="13" font-weight="700">Key Blocks</text>',
        '<text x="990" y="148" class="sub">U1 ESP32-S3</text>',
        '<text x="990" y="166" class="sub">16MB/8MB PSRAM</text>',
        '<text x="990" y="200" class="sub">U4 PCF8563 RTC</text>',
        '<text x="990" y="218" class="sub">0.25µA Wakeup</text>',
        '<text x="990" y="252" class="sub">J3 24P 0.5mm</text>',
        '<text x="990" y="270" class="sub">Spectra 6 FPC</text>',
        '<text x="990" y="304" class="sub">J1 USB-C 16P</text>',
        '<text x="990" y="322" class="sub">+2mm overhang</text>',
        '<text x="990" y="356" class="sub">J2 LiPo 3000mAh</text>',
        '<text x="990" y="374" class="sub">U3 MCP73831</text>',
        '<text x="990" y="408" class="sub">U2 XC6220 3.3V</text>',
        '<text x="990" y="426" class="sub">Iq=8µA, 1A LDO</text>',
        '<text x="990" y="460" class="sub">J4 INMP441 I2S</text>',
        '<text x="990" y="478" class="sub">J5 PTT Switch</text>',
        '<text x="990" y="518" font-size="12" font-weight="700" fill="#6EE7B7">4-Layer Stack</text>',
        '<text x="990" y="540" class="sub">L1: F.Cu (Sig)</text>',
        '<text x="990" y="558" class="sub">L2: In1 (GND)</text>',
        '<text x="990" y="576" class="sub">L3: In2 (+3V3)</text>',
        '<text x="990" y="594" class="sub">L4: B.Cu (Flat)</text>',
        '<text x="990" y="636" font-size="11" fill="#FDE68A">H_front ≤ 3.16mm</text>',
        '<text x="990" y="654" font-size="11" fill="#FDE68A">H_rear = 0.00mm</text>',
        '</svg>',
    ])
    (RENDER_DIR / "pcb_layout.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")


def main() -> None:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    FAB_DIR.mkdir(parents=True, exist_ok=True)

    bw, bh, holes, comps = build_mainboard_design(mech)
    net_map = collect_nets(comps)
    segments, vias = build_routes(comps, net_map)

    write_kicad_pro(KICAD_DIR / "voicecanvas_main.kicad_pro", "voicecanvas_main")
    write_kicad_sch(KICAD_DIR / "voicecanvas_main.kicad_sch", "VoiceCanvas Mainboard Rev1.0", comps)
    write_kicad_pcb(
        KICAD_DIR / "voicecanvas_main.kicad_pcb",
        "VoiceCanvas Mainboard Rev1.0",
        bw,
        bh,
        float(mech["pcb"]["board_WHT"][2]),
        holes,
        float(mech["pcb"]["hole_keepout_radius"]),
        comps,
        net_map,
        segments,
        vias,
        four_layer=True,
    )
    write_gerbers_and_drill(bw, bh, comps, segments, vias)
    write_jlcpcb_bom_cpl(bh, comps)
    build_mic_subboard()
    render_pcb_svg(bw, bh, holes, float(mech["pcb"]["hole_keepout_radius"]), comps, segments, vias)

    smt_count = sum(1 for c in comps if not c.dnp)
    print(f"Generated KiCad 8/9 mainboard ({bw}x{bh}mm, {smt_count} SMT parts, {len(net_map)-1} nets, {len(segments)} tracks, {len(vias)} vias) + INMP441 mic subboard + Gerbers + JLCPCB BOM/CPL.")


if __name__ == "__main__":
    main()
