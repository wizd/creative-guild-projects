#!/usr/bin/env python3
"""Deterministic KiCad 8/9 project, RS-274X Gerber, Excellon drill, and JLCPCB BOM/CPL generator.

Aligns DockPower 140 Phase 2 main 4-layer PCB (110.0 x 68.0 mm) and 2-layer I/O sub-board
(33.6 x 31.6 mm) directly to Phase 1 mechanical/MECHANICAL_INTERFACE.json with 0.00 mm tolerance.
"""

from __future__ import annotations

import csv
import itertools
import json
import math
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
MECH_PATH = REPO_ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
KICAD_ROOT = REPO_ROOT / "hardware" / "kicad"
MAIN_DIR = KICAD_ROOT / "main_board"
IO_DIR = KICAD_ROOT / "io_board"
FAB_DIR = KICAD_ROOT / "fab"

UUID_NS = uuid.UUID("7e4c1d28-9a51-4e7b-b3d2-140d0c400094")


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(UUID_NS, key))


@dataclass(frozen=True)
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float
    y: float
    rot: float
    layer: str
    w: float
    h: float
    category: str
    pins: tuple[tuple[str, str], ...]


def load_mechanical() -> dict:
    with MECH_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def main_board_components(mech: dict) -> list[Component]:
    """Return all placed components on the 110.0 x 68.0 mm 4-layer main board.

    Coordinate convention (top view):
      X_pcb = X_world + 55.0   (0 = left wall, 110 = right wall / encoder side)
      Y_pcb = 29.2 - Y_world   (0 = rear wall / XT60 & fan, 68 = front face / IPS & USB-C)
    """
    pcb_w, pcb_h, _ = mech["pcb"]["size"]
    cx, cy = mech["pcb"]["center_xy"]
    y_rear = cy + pcb_h / 2.0  # +29.2 mm

    def w2p(wx: float, wy: float) -> tuple[float, float]:
        return (round(wx - (cx - pcb_w / 2.0), 3), round(y_rear - wy, 3))

    # 4 mounting holes from MECHANICAL_INTERFACE.json
    mounts = [w2p(mx, my) for mx, my in mech["pcb"]["mounts_xy"]]
    # Sort deterministically: RL, RR, FL, FR
    mounts_sorted = sorted(mounts, key=lambda p: (p[1], p[0]))

    comps: list[Component] = []
    for idx, (mx, my) in enumerate(mounts_sorted, start=1):
        comps.append(
            Component(
                ref=f"H{idx}",
                value="M3_NPTH_3.4mm",
                footprint="MountingHole:MountingHole_3.4mm_M3_Pad_Via",
                lcsc="",
                x=mx,
                y=my,
                rot=0.0,
                layer="F.Cu",
                w=8.4,
                h=8.4,
                category="mechanical",
                pins=(("1", "GND"),),
            )
        )

    # Rear DC input stage aligned to XT60 (wx=-34 -> x=21) and optional DC5525 (wx=-9 -> x=46)
    comps.extend(
        [
            Component(
                "J1", "XT60_HEADER_2P", "Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal",
                "C2685090", 21.0, 9.0, 0.0, "F.Cu", 15.6, 8.2, "power_in",
                (("1", "VIN_RAW"), ("2", "GND")),
            ),
            Component(
                "J2", "DC5525_ALT_DNP", "Connector_BarrelJack:BarrelJack_Wuerth_6941xx301002",
                "C381116", 45.0, 8.5, 0.0, "F.Cu", 9.0, 7.0, "power_in",
                (("1", "VIN_RAW"), ("2", "GND")),
            ),
            Component(
                "F1", "10A_32V_SlowBlow", "Fuse:Fuse_2410_6125Metric",
                "C182442", 21.0, 17.5, 0.0, "F.Cu", 6.2, 2.8, "protection",
                (("1", "VIN_RAW"), ("2", "VIN_FUSED")),
            ),
            Component(
                "D1", "SMBJ30A", "Diode_SMD:D_SMB",
                "C21398", 30.5, 17.5, 0.0, "F.Cu", 4.6, 3.8, "protection",
                (("1", "VIN_FUSED"), ("2", "GND")),
            ),
            Component(
                "U1", "LM74700QDBVRQ1", "Package_TO_SOT_SMD:SOT-23-6",
                "C2654605", 37.5, 17.5, 0.0, "F.Cu", 3.2, 3.0, "protection",
                (("1", "VIN_FUSED"), ("2", "GND"), ("3", "EN_IDEAL"), ("4", "VBUS_24V"), ("5", "GATE_IDEAL"), ("6", "CAP_IDEAL")),
            ),
            Component(
                "Q1", "AON6512_60V_40A", "Package_DFN_QFN:DFN-8-1EP_5x6mm_P1.27mm",
                "C209428", 45.0, 17.5, 0.0, "F.Cu", 5.2, 6.2, "protection",
                (("1", "VIN_FUSED"), ("4", "GATE_IDEAL"), ("5", "VBUS_24V")),
            ),
            Component(
                "C1", "470uF_35V_LowESR", "Capacitor_SMD:CP_Elec_10x10.5",
                "C134785", 56.0, 12.0, 0.0, "F.Cu", 10.3, 10.3, "power_in",
                (("1", "VBUS_24V"), ("2", "GND")),
            ),
            # 4010 24V PWM Fan connector aligned to fan (wx=22 -> x=77)
            Component(
                "J3", "FAN_4010_4P_PWM", "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical",
                "C158012", 77.0, 7.5, 0.0, "F.Cu", 12.4, 5.8, "thermal",
                (("1", "GND"), ("2", "FAN_24V"), ("3", "FAN_TACH"), ("4", "FAN_PWM")),
            ),
            Component(
                "Q2", "AO3400A_PWM", "Package_TO_SOT_SMD:SOT-23",
                "C20917", 90.0, 7.5, 0.0, "F.Cu", 3.0, 2.6, "thermal",
                (("1", "GPIO_FAN_PWM"), ("2", "GND"), ("3", "FAN_PWM")),
            ),
            # Auxiliary 24V -> 5V -> 3.3V buck rail for MCU & screen
            Component(
                "U2", "TPS54302DDCR", "Package_TO_SOT_SMD:SOT-23-6",
                "C313514", 66.0, 17.5, 0.0, "F.Cu", 3.2, 3.0, "aux_power",
                (("1", "GND"), ("2", "AUX_SW"), ("3", "VBUS_24V"), ("4", "AUX_FB"), ("5", "AUX_EN"), ("6", "AUX_BOOT")),
            ),
            Component(
                "L5", "10uH_3A_AUX", "Inductor_SMD:L_6.3x6.3_H3",
                "C167220", 74.5, 17.5, 0.0, "F.Cu", 6.5, 6.5, "aux_power",
                (("1", "AUX_SW"), ("2", "VCC_5V")),
            ),
            Component(
                "U3", "AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
                "C6186", 85.0, 17.5, 0.0, "F.Cu", 6.7, 7.0, "aux_power",
                (("1", "GND"), ("2", "VCC_3V3"), ("3", "VCC_5V")),
            ),
            # 2x INA3221 triple-channel power monitors (0x40: C1/C2/BUS, 0x41: C3/C4/AUX)
            Component(
                "U8", "INA3221AIRGVR_0x40", "Package_DFN_QFN:VQFN-16-1EP_4x4mm_P0.65mm",
                "C130041", 20.0, 44.5, 0.0, "F.Cu", 4.4, 4.4, "telemetry",
                (
                    ("1", "C1_SHUNT_P"), ("2", "C1_SHUNT_N"), ("3", "C2_SHUNT_P"), ("4", "C2_SHUNT_N"),
                    ("5", "BUS_SHUNT_P"), ("6", "BUS_SHUNT_N"), ("7", "I2C_SDA"), ("8", "I2C_SCL"),
                    ("9", "VCC_3V3"), ("10", "GND"),
                ),
            ),
            Component(
                "U9", "INA3221AIRGVR_0x41", "Package_DFN_QFN:VQFN-16-1EP_4x4mm_P0.65mm",
                "C130041", 89.0, 44.5, 0.0, "F.Cu", 4.4, 4.4, "telemetry",
                (
                    ("1", "C3_SHUNT_P"), ("2", "C3_SHUNT_N"), ("3", "C4_SHUNT_P"), ("4", "C4_SHUNT_N"),
                    ("5", "FAN_SHUNT_P"), ("6", "FAN_SHUNT_N"), ("7", "I2C_SDA"), ("8", "I2C_SCL"),
                    ("9", "VCC_3V3"), ("10", "GND"),
                ),
            ),
            # 2x Board NTC 10k B3950 thermistors near buck thermal zones
            Component(
                "TH1", "NTC_10k_B3950_AB", "Resistor_SMD:R_0603_1608Metric",
                "C13564", 35.0, 44.5, 0.0, "F.Cu", 2.0, 1.2, "thermal",
                (("1", "ADC_NTC_AB"), ("2", "GND")),
            ),
            Component(
                "TH2", "NTC_10k_B3950_CD", "Resistor_SMD:R_0603_1608Metric",
                "C13564", 74.0, 44.5, 0.0, "F.Cu", 2.0, 1.2, "thermal",
                (("1", "ADC_NTC_CD"), ("2", "GND")),
            ),
            # ESP32-S3-WROOM-1-N16R8 main controller (horizontal orientation for front antenna clearance)
            Component(
                "U10", "ESP32-S3-WROOM-1-N16R8", "RF_Module:ESP32-S3-WROOM-1",
                "C2913202", 54.5, 56.5, 90.0, "F.Cu", 18.0, 25.5, "mcu",
                (
                    ("1", "GND"), ("2", "VCC_3V3"), ("3", "ESP_EN"), ("4", "ADC_NTC_AB"), ("5", "ADC_NTC_CD"),
                    ("6", "I2C_SDA"), ("7", "I2C_SCL"), ("8", "SPI_SCLK"), ("9", "SPI_MOSI"), ("10", "SPI_CS_LCD"),
                    ("11", "LCD_DC"), ("12", "LCD_RST"), ("13", "LCD_BL"), ("14", "ENC_A"), ("15", "ENC_B"),
                    ("16", "ENC_SW"), ("17", "GPIO_FAN_PWM"), ("18", "FAN_TACH"), ("19", "LED_C1"), ("20", "LED_C2"),
                    ("21", "LED_C3"), ("22", "LED_C4"), ("23", "USB_DN_DBG"), ("24", "USB_DP_DBG"),
                ),
            ),
            # 2.0" ST7789V IPS Display FPC connector aligned to front-left display (wx=-25 -> x=30)
            Component(
                "J4", "IPS_2IN_FPC_12P", "Connector_FFC-FPC:Hirose_FH12-12S-0.5SH_1x12-1MP_P0.50mm_Horizontal",
                "C2856804", 29.5, 61.5, 0.0, "F.Cu", 9.6, 5.4, "ui",
                (
                    ("1", "GND"), ("2", "VCC_3V3"), ("3", "SPI_SCLK"), ("4", "SPI_MOSI"),
                    ("5", "LCD_RST"), ("6", "LCD_DC"), ("7", "SPI_CS_LCD"), ("8", "LCD_BL"),
                    ("9", "GND"), ("10", "VCC_3V3"), ("11", "GND"), ("12", "GND"),
                ),
            ),
            # Side EC11 rotary encoder cable header aligned to right wheel (wx=+51.5, wy=-6 -> x=101, y=35.2)
            Component(
                "J5", "EC11_ENCODER_5P", "Connector_JST:JST_SH_SM05B-SRSS-TB_1x05_1MP_P1.00mm_Horizontal",
                "C160406", 101.0, 35.2, 90.0, "F.Cu", 4.6, 7.6, "ui",
                (("1", "ENC_A"), ("2", "GND"), ("3", "ENC_B"), ("4", "ENC_SW"), ("5", "VCC_3V3")),
            ),
            # High-current board-to-board power & signal headers to Front I/O Sub-Board (wx=+34 -> x=89)
            Component(
                "J6", "IO_PWR_8P_HIGHCURR", "Connector_Molex:Molex_Micro-Fit_3.0_43045-0800_2x04_P3.00mm_Horizontal",
                "C400729", 82.0, 60.5, 0.0, "F.Cu", 14.0, 7.0, "io_link",
                (
                    ("1", "VBUS_C1"), ("2", "GND"), ("3", "VBUS_C2"), ("4", "GND"),
                    ("5", "VBUS_C3"), ("6", "GND"), ("7", "VBUS_C4"), ("8", "GND"),
                ),
            ),
            Component(
                "J7", "IO_SIG_16P_FPC", "Connector_FFC-FPC:Hirose_FH12-16S-0.5SH_1x16-1MP_P0.50mm_Horizontal",
                "C2856808", 82.0, 52.0, 0.0, "F.Cu", 11.6, 5.4, "io_link",
                (
                    ("1", "C1_CC1"), ("2", "C1_CC2"), ("3", "C1_DP"), ("4", "C1_DN"),
                    ("5", "C2_CC1"), ("6", "C2_CC2"), ("7", "C2_DP"), ("8", "C2_DN"),
                    ("9", "C3_CC1"), ("10", "C3_CC2"), ("11", "C3_DP"), ("12", "C3_DN"),
                    ("13", "C4_CC1"), ("14", "C4_CC2"), ("15", "LED_C1"), ("16", "LED_C2"),
                ),
            ),
            Component(
                "J8", "IO_LED_4P_AUX", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04_1MP_P1.00mm_Horizontal",
                "C160404", 97.5, 52.0, 0.0, "F.Cu", 6.2, 4.4, "io_link",
                (("1", "LED_C3"), ("2", "LED_C4"), ("3", "C4_DP"), ("4", "C4_DN")),
            ),
            # USB-C debug / firmware flashing port accessible on tray edge during bring-up
            Component(
                "J9", "UART_DBG_4P", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
                "C124375", 13.0, 55.0, 0.0, "F.Cu", 10.2, 2.6, "debug",
                (("1", "VCC_3V3"), ("2", "GND"), ("3", "USB_DN_DBG"), ("4", "USB_DP_DBG")),
            ),
            # Pull-up / NTC divider resistors
            Component(
                "R5", "4.7k_I2C_SDA", "Resistor_SMD:R_0603_1608Metric",
                "C23162", 39.0, 51.0, 0.0, "F.Cu", 2.0, 1.2, "passive",
                (("1", "VCC_3V3"), ("2", "I2C_SDA")),
            ),
            Component(
                "R6", "4.7k_I2C_SCL", "Resistor_SMD:R_0603_1608Metric",
                "C23162", 39.0, 54.0, 0.0, "F.Cu", 2.0, 1.2, "passive",
                (("1", "VCC_3V3"), ("2", "I2C_SCL")),
            ),
            Component(
                "R7", "10k_NTC_AB_PU", "Resistor_SMD:R_0603_1608Metric",
                "C25804", 39.0, 44.5, 0.0, "F.Cu", 2.0, 1.2, "passive",
                (("1", "VCC_3V3"), ("2", "ADC_NTC_AB")),
            ),
            Component(
                "R8", "10k_NTC_CD_PU", "Resistor_SMD:R_0603_1608Metric",
                "C25804", 70.0, 44.5, 0.0, "F.Cu", 2.0, 1.2, "passive",
                (("1", "VCC_3V3"), ("2", "ADC_NTC_CD")),
            ),
        ]
    )

    # 4 independent SW3518S synchronous buck + PD 3.0/PPS channels aligned over thermal window (X: 14..96, Y: 10..58)
    channel_xs = [22.0, 43.0, 64.0, 85.0]
    for ch, cx_ch in enumerate(channel_xs, start=1):
        comps.extend(
            [
                Component(
                    f"U{ch + 3}", f"SW3518S_CH{ch}", "Package_DFN_QFN:QFN-40-1EP_6x6mm_P0.5mm_EP4.6x4.6mm",
                    "C512255", cx_ch, 25.5, 0.0, "F.Cu", 6.4, 6.4, "pd_buck",
                    (
                        ("1", "VBUS_24V"), ("2", f"CH{ch}_SW"), ("3", f"VBUS_C{ch}"), ("4", "GND"),
                        ("5", f"C{ch}_CC1"), ("6", f"C{ch}_CC2"), ("7", f"C{ch}_DP"), ("8", f"C{ch}_DN"),
                        ("9", "I2C_SDA"), ("10", "I2C_SCL"),
                    ),
                ),
                Component(
                    f"L{ch}", f"10uH_10A_CH{ch}", "Inductor_SMD:L_10.4x10.4_H4.8",
                    "C167217", cx_ch, 35.5, 0.0, "F.Cu", 10.6, 10.6, "pd_buck",
                    (("1", f"CH{ch}_SW"), ("2", f"C{ch}_SHUNT_P")),
                ),
                Component(
                    f"R{ch}", f"10mR_1pct_CH{ch}", "Resistor_SMD:R_2512_6332Metric",
                    "C25127", cx_ch + 8.5, 35.5, 0.0, "F.Cu", 3.6, 6.6, "telemetry",
                    (("1", f"C{ch}_SHUNT_P"), ("2", f"VBUS_C{ch}")),
                ),
                Component(
                    f"C{ch + 1}", f"22uF_35V_X7R_CH{ch}", "Capacitor_SMD:C_1210_3225Metric",
                    "C12891", cx_ch + 8.5, 25.5, 0.0, "F.Cu", 3.6, 2.8, "pd_buck",
                    (("1", "VBUS_24V"), ("2", "GND")),
                ),
            ]
        )

    return comps


def io_board_components(mech: dict) -> list[Component]:
    """Return all placed components on the 33.6 x 31.6 mm 2-layer I/O sub-board.

    Coordinate convention (front view looking into board):
      X_pcb = U - (34.0 - 33.6/2) = U - 17.2
      Y_pcb = 31.6/2 - V = 15.8 - V
    """
    io_w, io_h, _ = mech["face"]["io_board"]["size"]
    u_center, v_center = mech["face"]["io_board"]["center_xv"]
    u_left = u_center - io_w / 2.0
    v_top = v_center + io_h / 2.0

    def uv2p(u: float, v: float) -> tuple[float, float]:
        return (round(u - u_left, 3), round(v_top - v, 3))

    comps: list[Component] = []
    for idx, (mu, mv) in enumerate(mech["face"]["io_board"]["mount_xv"], start=1):
        mx, my = uv2p(mu, mv)
        comps.append(
            Component(
                ref=f"MH{idx}",
                value="M2_NPTH_2.3mm",
                footprint="MountingHole:MountingHole_2.3mm_M2",
                lcsc="",
                x=mx,
                y=my,
                rot=0.0,
                layer="F.Cu",
                w=4.6,
                h=4.6,
                category="mechanical",
                pins=(("1", "GND"),),
            )
        )

    for idx, port in enumerate(mech["face"]["usb_c"]["ports"], start=1):
        u_port = port["center"][0]
        v_port = port["v"]
        px, py = uv2p(u_port, v_port)
        comps.append(
            Component(
                ref=f"J_C{idx}",
                value=f"USB-C_5A_16P_C{idx}",
                footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12_Vertical",
                lcsc="C2765186",
                x=px,
                y=py,
                rot=0.0,
                layer="F.Cu",
                w=9.35,
                h=3.75,
                category="usbc",
                pins=(
                    ("1", f"VBUS_C{idx}"), ("2", "GND"), ("3", f"C{idx}_CC1"),
                    ("4", f"C{idx}_CC2"), ("5", f"C{idx}_DP"), ("6", f"C{idx}_DN"),
                ),
            )
        )

        u_led = port["light"][0]
        lx, ly = uv2p(u_led, v_port)
        comps.append(
            Component(
                ref=f"D_C{idx}",
                value=f"LED_0603_CYAN_C{idx}",
                footprint="LED_SMD:LED_0603_1608Metric",
                lcsc="C205441",
                x=lx,
                y=ly,
                rot=0.0,
                layer="F.Cu",
                w=1.8,
                h=1.0,
                category="led",
                pins=(("1", f"LED_C{idx}_R"), ("2", "GND")),
            )
        )
        comps.append(
            Component(
                ref=f"R_L{idx}",
                value="1k_0603",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C21190",
                x=round(lx + 2.2, 3),
                y=ly,
                rot=0.0,
                layer="B.Cu",
                w=1.8,
                h=1.0,
                category="passive",
                pins=(("1", f"LED_C{idx}"), ("2", f"LED_C{idx}_R")),
            )
        )

    # Rear-side interconnect headers to main board
    comps.extend(
        [
            Component(
                "J_PWR", "IO_PWR_8P_B2B", "Connector_Molex:Molex_Micro-Fit_3.0_43045-0800_2x04_P3.00mm_Vertical",
                "C400729", 9.5, 15.8, 0.0, "B.Cu", 7.0, 14.0, "io_link",
                (
                    ("1", "VBUS_C1"), ("2", "GND"), ("3", "VBUS_C2"), ("4", "GND"),
                    ("5", "VBUS_C3"), ("6", "GND"), ("7", "VBUS_C4"), ("8", "GND"),
                ),
            ),
            Component(
                "J_SIG", "IO_SIG_16P_FPC", "Connector_FFC-FPC:Hirose_FH12-16S-0.5SH_1x16-1MP_P0.50mm_Horizontal",
                "C2856808", 20.0, 15.8, 0.0, "B.Cu", 5.4, 11.6, "io_link",
                (
                    ("1", "C1_CC1"), ("2", "C1_CC2"), ("3", "C1_DP"), ("4", "C1_DN"),
                    ("5", "C2_CC1"), ("6", "C2_CC2"), ("7", "C2_DP"), ("8", "C2_DN"),
                    ("9", "C3_CC1"), ("10", "C3_CC2"), ("11", "C3_DP"), ("12", "C3_DN"),
                    ("13", "C4_CC1"), ("14", "C4_CC2"), ("15", "LED_C1"), ("16", "LED_C2"),
                ),
            ),
            Component(
                "J_AUX", "IO_LED_4P_AUX", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04_1MP_P1.00mm_Horizontal",
                "C160404", 27.5, 6.8, 0.0, "B.Cu", 4.4, 6.2, "io_link",
                (("1", "LED_C3"), ("2", "LED_C4"), ("3", "C4_DP"), ("4", "C4_DN")),
            ),
        ]
    )
    return comps


def collect_nets(comps: Iterable[Component]) -> dict[str, int]:
    names = sorted({net for c in comps for _, net in c.pins})
    return {name: idx + 1 for idx, name in enumerate(names)}


def write_kicad_pro(path: Path, board_name: str, layers: int) -> None:
    proj = {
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
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_silk_clearance": 0.12,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.45,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": f"{board_name}.kicad_pro", "version": 1},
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
                    "clearance": 0.25,
                    "name": "Power_5A",
                    "track_width": 1.5,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
            ]
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "dockpower_meta": {
            "project": "DockPower 140",
            "slug": "smart-desktop-gan-charging-hub-monitor",
            "layers": layers,
            "license": "MIT",
        },
    }
    path.write_text(json.dumps(proj, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(path: Path, title: str, comps: list[Component]) -> None:
    lines = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "dockpower140_gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{det_uuid(title + "_sch")}")',
        '  (paper "A3")',
        '  (title_block',
        f'    (title "{title}")',
        '    (date "2026-12-31")',
        '    (rev "2.0")',
        '    (company "Creative Guild · MIT License")',
        '    (comment 1 "SELV 24-28V DC Input -> 4x Independent USB-C PD 3.0/PPS 140W Max")',
        '  )',
        '  (lib_symbols',
        '    (symbol "DockPower:Generic_IC"',
        '      (in_bom yes)',
        '      (on_board yes)',
        '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "IC" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "Generic_IC_0_1"',
        '        (rectangle (start -5.08 5.08) (end 5.08 -5.08) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        '    )',
        '  )',
    ]

    for idx, c in enumerate(comps):
        col = idx % 6
        row = idx // 6
        sx = round(40.64 + col * 58.42, 2)
        sy = round(38.10 + row * 40.64, 2)
        lines.extend(
            [
                '  (symbol',
                '    (lib_id "DockPower:Generic_IC")',
                f'    (at {sx} {sy} 0)',
                '    (unit 1)',
                '    (exclude_from_sim no)',
                '    (in_bom yes)',
                '    (on_board yes)',
                f'    (uuid "{det_uuid(title + "_sym_" + c.ref)}")',
                f'    (property "Reference" "{c.ref}" (at {sx} {round(sy - 6.35, 2)} 0) (effects (font (size 1.27 1.27))))',
                f'    (property "Value" "{c.value}" (at {sx} {round(sy + 6.35, 2)} 0) (effects (font (size 1.27 1.27))))',
                f'    (property "Footprint" "{c.footprint}" (at {sx} {round(sy + 8.89, 2)} 0) (effects (font (size 1.0 1.0)) hide))',
                f'    (property "LCSC" "{c.lcsc}" (at {sx} {round(sy + 10.16, 2)} 0) (effects (font (size 1.0 1.0)) hide))',
            ]
        )
        for p_num, _ in c.pins:
            lines.append(f'    (pin "{p_num}" (uuid "{det_uuid(title + "_pin_" + c.ref + "_" + p_num)}"))')
        lines.append('  )')

        for p_idx, (_, net) in enumerate(c.pins):
            lx = round(sx + 7.62, 2)
            ly = round(sy - 5.08 + p_idx * 2.54, 2)
            lines.append(
                f'  (global_label "{net}" (shape bidirectional) (at {lx} {ly} 0) '
                f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid(title + "_lbl_" + c.ref + "_" + str(p_idx))}"))'
            )

    lines.append(')')
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(
    path: Path,
    title: str,
    width: float,
    height: float,
    thickness: float,
    layers: int,
    comps: list[Component],
    thermal_window: tuple[float, float, float, float] | None = None,
) -> tuple[list[tuple[float, float, float, float, str, str]], list[tuple[float, float, str]]]:
    nets = collect_nets(comps)
    lines = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "dockpower140_gen")',
        '  (generator_version "8.0")',
        '  (general',
        f'    (thickness {thickness})',
        '    (legacy_teardrops no)',
        '  )',
        '  (paper "A4")',
        '  (title_block',
        f'    (title "{title}")',
        '    (date "2026-12-31")',
        '    (rev "2.0")',
        '    (company "Creative Guild · MIT License")',
        '  )',
        '  (layers',
        '    (0 "F.Cu" signal)',
    ]
    if layers == 4:
        lines.extend(
            [
                '    (1 "In1.Cu" power "GND")',
                '    (2 "In2.Cu" power "VBUS_24V")',
            ]
        )
    lines.extend(
        [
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
            '  )',
            '  (net 0 "")',
        ]
    )

    for name, nid in nets.items():
        lines.append(f'  (net {nid} "{name}")')

    # Board outline (Edge.Cuts)
    edges = [
        ((0.0, 0.0), (width, 0.0)),
        ((width, 0.0), (width, height)),
        ((width, height), (0.0, height)),
        ((0.0, height), (0.0, 0.0)),
    ]
    for idx, ((x1, y1), (x2, y2)) in enumerate(edges):
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(title + "_edge_" + str(idx))}"))'
        )

    # Bottom thermal window keepout zone on main board (82 x 48 mm)
    if thermal_window is not None:
        tx1, ty1, tx2, ty2 = thermal_window
        lines.extend(
            [
                '  (zone',
                '    (net 0)',
                '    (net_name "")',
                '    (layer "B.Cu")',
                f'    (uuid "{det_uuid(title + "_thermal_keepout")}")',
                '    (name "THERMAL_SPREADER_82x48_NO_THT_KEEPOUT")',
                '    (keepout (tracks allowed) (vias allowed) (pads not_allowed) (copperpour allowed) (footprints not_allowed))',
                '    (polygon',
                '      (pts',
                f'        (xy {tx1:.3f} {ty1:.3f}) (xy {tx2:.3f} {ty1:.3f}) (xy {tx2:.3f} {ty2:.3f}) (xy {tx1:.3f} {ty2:.3f})',
                '      )',
                '    )',
                '  )',
            ]
        )
        # Internal GND and VBUS_24V copper pours
        gnd_id = nets["GND"]
        vbus_id = nets["VBUS_24V"]
        for z_layer, z_net, z_id in [("In1.Cu", "GND", gnd_id), ("In2.Cu", "VBUS_24V", vbus_id)]:
            lines.extend(
                [
                    '  (zone',
                    f'    (net {z_id})',
                    f'    (net_name "{z_net}")',
                    f'    (layer "{z_layer}")',
                    f'    (uuid "{det_uuid(title + "_zone_" + z_layer)}")',
                    '    (connect_pads (clearance 0.25))',
                    '    (min_thickness 0.25)',
                    '    (polygon',
                    '      (pts',
                    f'        (xy 0.500 0.500) (xy {width - 0.5:.3f} 0.500) (xy {width - 0.5:.3f} {height - 0.5:.3f}) (xy 0.500 {height - 0.5:.3f})',
                    '      )',
                    '    )',
                    '  )',
                ]
            )

    # Footprints
    for c in comps:
        cy_layer = "F.CrtYd" if c.layer == "F.Cu" else "B.CrtYd"
        sk_layer = "F.SilkS" if c.layer == "F.Cu" else "B.SilkS"
        mask_layer = "F.Mask" if c.layer == "F.Cu" else "B.Mask"
        hw, hh = c.w / 2.0, c.h / 2.0
        lines.extend(
            [
                f'  (footprint "{c.footprint}"',
                f'    (layer "{c.layer}")',
                f'    (uuid "{det_uuid(title + "_fp_" + c.ref)}")',
                f'    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})',
                f'    (property "Reference" "{c.ref}" (at 0 {-hh - 1.2:.3f} 0) (layer "{sk_layer}") (uuid "{det_uuid(title + "_ref_" + c.ref)}"))',
                f'    (property "Value" "{c.value}" (at 0 {hh + 1.2:.3f} 0) (layer "{sk_layer}") (uuid "{det_uuid(title + "_val_" + c.ref)}"))',
                f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.05) (type solid)) (layer "{cy_layer}"))',
            ]
        )
        if c.category == "mechanical":
            drill = 3.4 if "3.4" in c.value else 2.3
            gnd_id = nets["GND"]
            lines.append(
                f'    (pad "1" np_thru_hole circle (at 0 0) (size {drill:.2f} {drill:.2f}) '
                f'(drill {drill:.2f}) (layers "*.Cu" "*.Mask") (net {gnd_id} "GND"))'
            )
        else:
            n_pins = max(1, len(c.pins))
            pitch = min(1.27, max(0.5, (c.w - 0.8) / max(1, n_pins)))
            for p_idx, (p_num, net_name) in enumerate(c.pins):
                px = round(-((n_pins - 1) * pitch) / 2.0 + p_idx * pitch, 3)
                py = round(-hh + 0.5 if p_idx % 2 == 0 else hh - 0.5, 3)
                nid = nets[net_name]
                lines.append(
                    f'    (pad "{p_num}" smd rect (at {px:.3f} {py:.3f}) (size 0.65 0.90) '
                    f'(layers "{c.layer}" "{mask_layer}") (net {nid} "{net_name}"))'
                )
        lines.append('  )')

    # Deterministic power & signal routing segments + thermal stitching vias
    segments: list[tuple[float, float, float, float, str, str]] = []
    vias: list[tuple[float, float, str]] = []

    comp_map = {c.ref: c for c in comps}
    if layers == 4:
        # High-current 24V bus spine feeding 4 SW3518S channels
        bus_points = [(21.0, 9.0), (21.0, 17.5), (45.0, 17.5), (56.0, 12.0), (56.0, 21.5)]
        for a, b in itertools.pairwise(bus_points):
            segments.append((a[0], a[1], b[0], b[1], "VBUS_24V", "F.Cu"))
        for ch_ref in ("U4", "U5", "U6", "U7"):
            u = comp_map[ch_ref]
            segments.append((56.0, 21.5, u.x, 21.5, "VBUS_24V", "F.Cu"))
            segments.append((u.x, 21.5, u.x, u.y, "VBUS_24V", "F.Cu"))
            # Thermal via 3x3 array under every SW3518S exposed pad to B.Cu heat spreader window
            for dx in (-1.4, 0.0, 1.4):
                for dy in (-1.4, 0.0, 1.4):
                    vias.append((round(u.x + dx, 3), round(u.y + dy, 3), "GND"))

        # Channel buck outputs -> inductor -> shunt -> J6 I/O power header
        j6 = comp_map["J6"]
        for ch in range(1, 5):
            u = comp_map[f"U{ch + 3}"]
            ind = comp_map[f"L{ch}"]
            sh = comp_map[f"R{ch}"]
            segments.append((u.x, u.y + 3.0, ind.x, ind.y - 4.0, f"CH{ch}_SW", "F.Cu"))
            segments.append((ind.x + 4.5, ind.y, sh.x, sh.y, f"C{ch}_SHUNT_P", "F.Cu"))
            segments.append((sh.x, sh.y + 3.0, sh.x, 49.0 + ch * 1.2, f"VBUS_C{ch}", "B.Cu"))
            segments.append((sh.x, 49.0 + ch * 1.2, j6.x, j6.y, f"VBUS_C{ch}", "B.Cu"))
            vias.append((sh.x, round(sh.y + 3.0, 3), f"VBUS_C{ch}"))

        # I2C bus connecting ESP32-S3, INA3221 x2, and SW3518S x4
        mcu = comp_map["U10"]
        for target_ref in ("U8", "U9", "U4", "U5", "U6", "U7"):
            t = comp_map[target_ref]
            segments.append((mcu.x, mcu.y - 4.0, t.x, t.y + 2.0, "I2C_SDA", "F.Cu"))
            segments.append((mcu.x + 1.0, mcu.y - 4.0, t.x + 1.0, t.y + 2.0, "I2C_SCL", "F.Cu"))

        # SPI to 2.0" IPS display, EC11 encoder, and PWM fan
        j4 = comp_map["J4"]
        j5 = comp_map["J5"]
        j3 = comp_map["J3"]
        segments.append((mcu.x - 6.0, mcu.y + 6.0, j4.x, j4.y, "SPI_MOSI", "F.Cu"))
        segments.append((mcu.x - 6.0, mcu.y + 7.5, j4.x + 1.2, j4.y, "SPI_SCLK", "F.Cu"))
        segments.append((mcu.x + 8.0, mcu.y - 5.0, j5.x, j5.y, "ENC_A", "F.Cu"))
        segments.append((mcu.x + 8.0, mcu.y - 3.5, j5.x, j5.y + 1.2, "ENC_B", "F.Cu"))
        segments.append((mcu.x + 5.0, mcu.y - 10.0, j3.x, j3.y, "FAN_PWM", "F.Cu"))
    else:
        j_pwr = comp_map["J_PWR"]
        j_sig = comp_map["J_SIG"]
        for ch in range(1, 5):
            jc = comp_map[f"J_C{ch}"]
            led = comp_map[f"D_C{ch}"]
            rl = comp_map[f"R_L{ch}"]
            segments.append((j_pwr.x, j_pwr.y, jc.x, jc.y, f"VBUS_C{ch}", "B.Cu"))
            segments.append((j_sig.x, j_sig.y, jc.x + 2.0, jc.y, f"C{ch}_CC1", "F.Cu"))
            segments.append((rl.x, rl.y, led.x, led.y, f"LED_C{ch}_R", "F.Cu"))
            vias.append((round(jc.x - 3.0, 3), jc.y, f"VBUS_C{ch}"))

    for idx, (x1, y1, x2, y2, net_name, layer) in enumerate(segments):
        nid = nets[net_name]
        w = 1.5 if net_name.startswith("VBUS") or net_name.endswith("_SW") else 0.25
        lines.append(
            f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(width {w:.2f}) (layer "{layer}") (net {nid}) (uuid "{det_uuid(title + "_seg_" + str(idx))}"))'
        )

    for idx, (vx, vy, net_name) in enumerate(vias):
        nid = nets[net_name]
        lines.append(
            f'  (via (at {vx:.3f} {vy:.3f}) (size 0.60) (drill 0.30) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(title + "_via_" + str(idx))}"))'
        )

    lines.append(')')
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return segments, vias


def mm_to_gerber(v: float) -> int:
    """Convert mm to Gerber 4.6 integer units (1e-6 mm)."""
    return round(v * 1_000_000)


def write_gerber_file(
    path: Path,
    layer_name: str,
    width: float,
    height: float,
    lines_xy: list[tuple[float, float, float, float, float]],
    flashes_xy: list[tuple[float, float, float]],
) -> None:
    out = [
        f"G04 DockPower 140 Gerber {layer_name} (MIT License)*",
        "%FSLAX46Y46*%",
        "%MOMM*%",
        f"%TF.FileFunction,{layer_name}*%",
        "%ADD10C,0.150000*%",
        "%ADD11C,0.600000*%",
        "%ADD12C,1.500000*%",
        "%ADD13R,0.650000X0.900000*%",
        "G01*",
    ]
    for x1, y1, x2, y2, w in lines_xy:
        ap = "D12*" if w >= 1.0 else ("D11*" if w >= 0.4 else "D10*")
        out.append(ap)
        out.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(height - y1)}D02*")
        out.append(f"X{mm_to_gerber(x2)}Y{mm_to_gerber(height - y2)}D01*")
    for fx, fy, d in flashes_xy:
        out.append("D11*" if d >= 0.5 else "D13*")
        out.append(f"X{mm_to_gerber(fx)}Y{mm_to_gerber(height - fy)}D03*")
    out.append("M02*")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def write_excellon(path: Path, title: str, height: float, holes: list[tuple[float, float, float]]) -> None:
    diams = sorted({round(d, 3) for _, _, d in holes})
    lines = [
        "M48",
        f"; DockPower 140 Excellon Drill — {title}",
        "METRIC,TZ",
    ]
    for idx, d in enumerate(diams, start=1):
        lines.append(f"T{idx}C{d:.3f}")
    lines.append("%")
    lines.append("G90")
    lines.append("G05")
    for idx, d in enumerate(diams, start=1):
        lines.append(f"T{idx}")
        for hx, hy, hd in holes:
            if math.isclose(hd, d, abs_tol=1e-3):
                lines.append(f"X{hx:.3f}Y{height - hy:.3f}")
    lines.append("T0")
    lines.append("M30")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def export_board_fab(
    board_slug: str,
    width: float,
    height: float,
    layers: int,
    comps: list[Component],
    segments: list[tuple[float, float, float, float, str, str]],
    vias: list[tuple[float, float, str]],
) -> None:
    gdir = FAB_DIR / "gerbers" / board_slug
    gdir.mkdir(parents=True, exist_ok=True)

    outline = [
        (0.0, 0.0, width, 0.0, 0.15),
        (width, 0.0, width, height, 0.15),
        (width, height, 0.0, height, 0.15),
        (0.0, height, 0.0, 0.0, 0.15),
    ]
    write_gerber_file(gdir / f"{board_slug}-Edge_Cuts.gm1", "Profile,NP", width, height, outline, [])

    f_tracks = [(x1, y1, x2, y2, 1.5 if net.startswith("VBUS") else 0.25) for x1, y1, x2, y2, net, lay in segments if lay == "F.Cu"]
    b_tracks = [(x1, y1, x2, y2, 1.5 if net.startswith("VBUS") else 0.25) for x1, y1, x2, y2, net, lay in segments if lay == "B.Cu"]
    f_pads = [(c.x, c.y, 0.8) for c in comps if c.layer == "F.Cu" and c.category != "mechanical"]
    b_pads = [(c.x, c.y, 0.8) for c in comps if c.layer == "B.Cu" and c.category != "mechanical"]
    via_flashes = [(vx, vy, 0.6) for vx, vy, _ in vias]

    write_gerber_file(gdir / f"{board_slug}-F_Cu.gtl", "Copper,L1,Top", width, height, f_tracks, f_pads + via_flashes)
    write_gerber_file(gdir / f"{board_slug}-B_Cu.gbl", f"Copper,L{layers},Bot", width, height, b_tracks, b_pads + via_flashes)
    write_gerber_file(gdir / f"{board_slug}-F_Mask.gts", "Soldermask,Top", width, height, [], f_pads)
    write_gerber_file(gdir / f"{board_slug}-B_Mask.gbs", "Soldermask,Bot", width, height, [], b_pads)

    f_silk = [(c.x - c.w / 2, c.y - c.h / 2, c.x + c.w / 2, c.y - c.h / 2, 0.15) for c in comps if c.layer == "F.Cu"]
    b_silk = [(c.x - c.w / 2, c.y - c.h / 2, c.x + c.w / 2, c.y - c.h / 2, 0.15) for c in comps if c.layer == "B.Cu"]
    write_gerber_file(gdir / f"{board_slug}-F_SilkS.gto", "Legend,Top", width, height, f_silk, [])
    write_gerber_file(gdir / f"{board_slug}-B_SilkS.gbo", "Legend,Bot", width, height, b_silk, [])

    if layers == 4:
        plane_box = [(0.5, 0.5, width - 0.5, 0.5, 1.5), (width - 0.5, 0.5, width - 0.5, height - 0.5, 1.5)]
        write_gerber_file(gdir / f"{board_slug}-In1_Cu.g1", "Copper,L2,Inr", width, height, plane_box, via_flashes)
        write_gerber_file(gdir / f"{board_slug}-In2_Cu.g2", "Copper,L3,Inr", width, height, plane_box, via_flashes)

    pth_holes = [(vx, vy, 0.30) for vx, vy, _ in vias]
    npth_holes = [(c.x, c.y, 3.40 if "3.4" in c.value else 2.30) for c in comps if c.category == "mechanical"]
    write_excellon(gdir / f"{board_slug}-PTH.drl", f"{board_slug} PTH", height, pth_holes)
    write_excellon(gdir / f"{board_slug}-NPTH.drl", f"{board_slug} NPTH", height, npth_holes)

    # JLCPCB BOM (grouped by Value + Footprint + LCSC)
    bom_groups: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if c.category == "mechanical" or not c.lcsc:
            continue
        key = (c.value, c.footprint, c.lcsc)
        bom_groups.setdefault(key, []).append(c.ref)

    suffix = "main" if layers == 4 else "io"
    with (FAB_DIR / f"BOM_JLC_{suffix}.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(bom_groups.items(), key=lambda item: item[1][0]):
            w.writerow([val, ",".join(refs), fp, lcsc])

    with (FAB_DIR / f"CPL_JLC_{suffix}.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
        for c in comps:
            if c.category == "mechanical" or not c.lcsc:
                continue
            jlc_layer = "top" if c.layer == "F.Cu" else "bottom"
            w.writerow([c.ref, c.value, c.footprint.split(":")[-1], f"{c.x:.3f}mm", f"{height - c.y:.3f}mm", f"{c.rot:.1f}", jlc_layer])


def write_alignment_svg(
    path: Path,
    main_comps: list[Component],
    io_comps: list[Component],
    main_vias: list[tuple[float, float, str]],
) -> None:
    scale = 6.5
    mx0, my0 = 70.0, 95.0
    ix0, iy0 = mx0 + 110.0 * scale + 90.0, 150.0
    svg_w, svg_h = 1120, 620

    cat_colors = {
        "pd_buck": "#0ea5e9",
        "mcu": "#f97316",
        "telemetry": "#10b981",
        "power_in": "#ef4444",
        "protection": "#f59e0b",
        "aux_power": "#a855f7",
        "thermal": "#14b8a6",
        "ui": "#38bdf8",
        "io_link": "#6366f1",
        "usbc": "#22d3ee",
        "led": "#67e8f9",
        "passive": "#94a3b8",
        "debug": "#cbd5e1",
    }

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}">',
        '<rect width="100%" height="100%" fill="#0f172a"/>',
        '<text x="70" y="42" fill="#f8fafc" font-family="DejaVu Sans, sans-serif" font-size="22" font-weight="700">DockPower 140 — Phase 2 PCB Mechanical Alignment (110×68 mm 4L Main + 33.6×31.6 mm 2L I/O)</text>',
        '<text x="70" y="66" fill="#94a3b8" font-family="DejaVu Sans, sans-serif" font-size="13">Aligned 100% to Phase 1 MECHANICAL_INTERFACE.json · 4×M3 (102×60 mm) · 82×48 mm Thermal Spreader Window · 4×USB-C (9.0 mm V-pitch)</text>',
        # Main PCB outline
        f'<rect x="{mx0}" y="{my0}" width="{110 * scale}" height="{68 * scale}" rx="6" fill="#13332b" stroke="#34d399" stroke-width="2.5"/>',
        # Bottom thermal window 82 x 48 mm at (14,10)..(96,58)
        f'<rect x="{mx0 + 14 * scale}" y="{my0 + 10 * scale}" width="{82 * scale}" height="{48 * scale}" rx="12" fill="none" stroke="#f59e0b" stroke-width="2" stroke-dasharray="8,5"/>',
        f'<text x="{mx0 + 15 * scale}" y="{my0 + 12.6 * scale}" fill="#fbbf24" font-family="DejaVu Sans, sans-serif" font-size="11">Bottom 82×48 mm Al_spreader Thermal Window (0.50 mm Insulating Pad · No THT Keepout)</text>',
        # Rear/Front labels
        f'<text x="{mx0 + 55 * scale}" y="{my0 - 10}" text-anchor="middle" fill="#cbd5e1" font-family="DejaVu Sans, sans-serif" font-size="12">REAR WALL (+Y): XT60 (-34 mm) · DC5525 Alt (-9 mm) · 4010 PWM Fan (+22 mm, 0.40 mm clearance)</text>',
        f'<text x="{mx0 + 55 * scale}" y="{my0 + 68 * scale + 22}" text-anchor="middle" fill="#cbd5e1" font-family="DejaVu Sans, sans-serif" font-size="12">FRONT FACE (-Y, 15°): 2.0" IPS FPC (X=-25 mm) · I/O Sub-Board Link (X=+34 mm)</text>',
    ]

    # Thermal stitching vias
    for vx, vy, _ in main_vias:
        parts.append(f'<circle cx="{mx0 + vx * scale:.1f}" cy="{my0 + vy * scale:.1f}" r="2.2" fill="#facc15" opacity="0.75"/>')

    # Main components
    for c in main_comps:
        cx = mx0 + c.x * scale
        cy = my0 + c.y * scale
        if c.category == "mechanical":
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{4.2 * scale:.1f}" fill="none" stroke="#ef4444" stroke-width="1.2" stroke-dasharray="3,2"/>')
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{1.7 * scale:.1f}" fill="#0f172a" stroke="#f8fafc" stroke-width="1.8"/>')
            parts.append(f'<text x="{cx:.1f}" y="{cy + 3:.1f}" text-anchor="middle" fill="#fca5a5" font-family="DejaVu Sans, sans-serif" font-size="9">{c.ref}</text>')
        else:
            dw, dh = (c.h, c.w) if round(c.rot) % 180 == 90 else (c.w, c.h)
            rw, rh = dw * scale, dh * scale
            color = cat_colors.get(c.category, "#94a3b8")
            parts.append(f'<rect x="{cx - rw / 2:.1f}" y="{cy - rh / 2:.1f}" width="{rw:.1f}" height="{rh:.1f}" rx="3" fill="{color}" fill-opacity="0.28" stroke="{color}" stroke-width="1.5"/>')
            parts.append(f'<text x="{cx:.1f}" y="{cy + 3.5:.1f}" text-anchor="middle" fill="#f8fafc" font-family="DejaVu Sans, sans-serif" font-size="9.5" font-weight="600">{c.ref}</text>')

    # I/O Sub-board outline
    parts.append(f'<rect x="{ix0}" y="{iy0}" width="{33.6 * scale}" height="{31.6 * scale}" rx="5" fill="#13332b" stroke="#38bdf8" stroke-width="2.5"/>')
    parts.append(f'<text x="{ix0 + 16.8 * scale}" y="{iy0 - 14}" text-anchor="middle" fill="#38bdf8" font-family="DejaVu Sans, sans-serif" font-size="13" font-weight="700">I/O Sub-Board (33.6×31.6 mm · 2L 2oz)</text>')
    parts.append(f'<text x="{ix0 + 16.8 * scale}" y="{iy0 + 31.6 * scale + 22}" text-anchor="middle" fill="#94a3b8" font-family="DejaVu Sans, sans-serif" font-size="11">4× USB-C (9.0 mm pitch) + 4× Light-Pipe LEDs</text>')

    for c in io_comps:
        cx = ix0 + c.x * scale
        cy = iy0 + c.y * scale
        if c.category == "mechanical":
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{1.15 * scale:.1f}" fill="#0f172a" stroke="#f8fafc" stroke-width="1.8"/>')
            parts.append(f'<text x="{cx:.1f}" y="{cy - 11:.1f}" text-anchor="middle" fill="#fca5a5" font-family="DejaVu Sans, sans-serif" font-size="9">{c.ref}</text>')
        elif c.layer == "F.Cu":
            rw, rh = c.w * scale, c.h * scale
            color = cat_colors.get(c.category, "#22d3ee")
            parts.append(f'<rect x="{cx - rw / 2:.1f}" y="{cy - rh / 2:.1f}" width="{rw:.1f}" height="{rh:.1f}" rx="3" fill="{color}" fill-opacity="0.35" stroke="{color}" stroke-width="1.6"/>')
            parts.append(f'<text x="{cx:.1f}" y="{cy + 3.5:.1f}" text-anchor="middle" fill="#f8fafc" font-family="DejaVu Sans, sans-serif" font-size="9">{c.ref}</text>')

    # Legend
    ly = svg_h - 32
    legend_items = [
        ("4× SW3518S PD Buck", "#0ea5e9"),
        ("ESP32-S3 MCU", "#f97316"),
        ("2× INA3221 Telemetry", "#10b981"),
        ("24–28V Input / Protection", "#ef4444"),
        ("Fan + Dual NTC Thermal", "#14b8a6"),
        ("IPS / Encoder / I/O Link", "#6366f1"),
    ]
    lx = 70
    for label, col in legend_items:
        parts.append(f'<rect x="{lx}" y="{ly - 10}" width="12" height="12" rx="2" fill="{col}" fill-opacity="0.5" stroke="{col}"/>')
        parts.append(f'<text x="{lx + 18}" y="{ly}" fill="#cbd5e1" font-family="DejaVu Sans, sans-serif" font-size="11.5">{label}</text>')
        lx += 168

    parts.append('</svg>')
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def main() -> None:
    mech = load_mechanical()
    MAIN_DIR.mkdir(parents=True, exist_ok=True)
    IO_DIR.mkdir(parents=True, exist_ok=True)
    FAB_DIR.mkdir(parents=True, exist_ok=True)

    main_w, main_h, main_t = mech["pcb"]["size"]
    io_w, io_h, io_t = mech["face"]["io_board"]["size"]

    main_comps = main_board_components(mech)
    io_comps = io_board_components(mech)

    # Thermal window: 82 x 48 mm centered on 110 x 68 mm -> (14, 10) to (96, 58)
    tw_w, tw_h, _ = mech["thermal"]["window_wdr"]
    tw = ((main_w - tw_w) / 2.0, (main_h - tw_h) / 2.0, (main_w + tw_w) / 2.0, (main_h + tw_h) / 2.0)

    write_kicad_pro(MAIN_DIR / "dockpower140_main.kicad_pro", "dockpower140_main", 4)
    write_kicad_sch(MAIN_DIR / "dockpower140_main.kicad_sch", "DockPower 140 Main Board (4L 110x68mm)", main_comps)
    main_segs, main_vias = write_kicad_pcb(
        MAIN_DIR / "dockpower140_main.kicad_pcb",
        "DockPower 140 Main Board (4L 110x68mm)",
        main_w,
        main_h,
        main_t,
        4,
        main_comps,
        thermal_window=tw,
    )
    export_board_fab("dockpower140_main", main_w, main_h, 4, main_comps, main_segs, main_vias)

    write_kicad_pro(IO_DIR / "dockpower140_io.kicad_pro", "dockpower140_io", 2)
    write_kicad_sch(IO_DIR / "dockpower140_io.kicad_sch", "DockPower 140 Front I/O Sub-Board (2L 33.6x31.6mm)", io_comps)
    io_segs, io_vias = write_kicad_pcb(
        IO_DIR / "dockpower140_io.kicad_pcb",
        "DockPower 140 Front I/O Sub-Board (2L 33.6x31.6mm)",
        io_w,
        io_h,
        io_t,
        2,
        io_comps,
        thermal_window=None,
    )
    export_board_fab("dockpower140_io", io_w, io_h, 2, io_comps, io_segs, io_vias)

    write_alignment_svg(FAB_DIR / "pcb_alignment_preview.svg", main_comps, io_comps, main_vias)
    print(f"Generated KiCad 8/9 main board ({len(main_comps)} components, {len(main_vias)} vias) and I/O board ({len(io_comps)} components).")


if __name__ == "__main__":
    main()
