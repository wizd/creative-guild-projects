#!/usr/bin/env python3
"""
Parametric KiCad 8/9 4-Layer PCB, Schematic, Gerber, and JLCPCB BOM/CPL Generator
for KVM-Switch 2C (102.0 x 64.0 mm, Dual-Host 4-Port USB Peripheral Switch).

License: MIT (Copyright 2026 Creative Guild Contributors)
100% original open-source hardware engineering design.
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

BOARD_W = 102.0
BOARD_H = 64.0
CORNER_R = 2.0
MOUNT_HOLES = [(4.0, 4.0), (98.0, 4.0), (4.0, 60.0), (98.0, 60.0)]

# Deterministic UUID namespace for reproducible builds
UUID_NS = uuid.UUID("7a4e6b21-8c31-4f92-a814-2c0069kvm2c0".replace("kvm2c0", "6b766d"))


def det_uuid(tag: str) -> str:
    return str(uuid.uuid5(UUID_NS, tag))


@dataclass
class PadDef:
    num: str
    x: float
    y: float
    w: float
    h: float
    drill: float = 0.0  # 0 => SMD, >0 => thru-hole
    net: str = ""


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float
    y: float
    rot: float
    layer: str  # "F.Cu" or "B.Cu"
    category: str
    sch_x: float
    sch_y: float
    body_w: float
    body_h: float
    pads: list[PadDef] = field(default_factory=list)
    pins_nets: dict[str, str] = field(default_factory=dict)


def make_smd_2pin(w: float, h: float, pitch: float, n1: str, n2: str) -> list[PadDef]:
    return [
        PadDef("1", -pitch / 2, 0.0, w, h, 0.0, n1),
        PadDef("2", pitch / 2, 0.0, w, h, 0.0, n2),
    ]


def make_ic_dual_row(
    n_pins: int, pitch: float, span: float, pad_w: float, pad_h: float, pin_nets: dict[str, str]
) -> list[PadDef]:
    pads: list[PadDef] = []
    half = n_pins // 2
    y_start = -(half - 1) * pitch / 2.0
    for i in range(half):
        pnum = str(i + 1)
        pads.append(PadDef(pnum, -span / 2.0, y_start + i * pitch, pad_w, pad_h, 0.0, pin_nets.get(pnum, "")))
    for i in range(half):
        pnum = str(half + i + 1)
        pads.append(
            PadDef(pnum, span / 2.0, y_start + (half - 1 - i) * pitch, pad_w, pad_h, 0.0, pin_nets.get(pnum, ""))
        )
    return pads


def make_qfn(
    per_side: int, pitch: float, span: float, pad_w: float, pad_h: float, ep_size: float, pin_nets: dict[str, str]
) -> list[PadDef]:
    pads: list[PadDef] = []
    start = -(per_side - 1) * pitch / 2.0
    idx = 1
    # Left (top to bottom)
    for i in range(per_side):
        p = str(idx)
        pads.append(PadDef(p, -span / 2.0, start + i * pitch, pad_h, pad_w, 0.0, pin_nets.get(p, "")))
        idx += 1
    # Bottom (left to right)
    for i in range(per_side):
        p = str(idx)
        pads.append(PadDef(p, start + i * pitch, span / 2.0, pad_w, pad_h, 0.0, pin_nets.get(p, "")))
        idx += 1
    # Right (bottom to top)
    for i in range(per_side):
        p = str(idx)
        pads.append(PadDef(p, span / 2.0, start + (per_side - 1 - i) * pitch, pad_h, pad_w, 0.0, pin_nets.get(p, "")))
        idx += 1
    # Top (right to left)
    for i in range(per_side):
        p = str(idx)
        pads.append(PadDef(p, start + (per_side - 1 - i) * pitch, -span / 2.0, pad_w, pad_h, 0.0, pin_nets.get(p, "")))
        idx += 1
    # Exposed thermal GND pad
    pads.append(PadDef(str(idx), 0.0, 0.0, ep_size, ep_size, 0.0, pin_nets.get(str(idx), "GND")))
    return pads


def make_usbc_16pin(pin_nets: dict[str, str]) -> list[PadDef]:
    pads: list[PadDef] = []
    xs = [-2.75, -2.25, -1.75, -1.25, -0.75, -0.25, 0.25, 0.75, 1.25, 1.75, 2.25, 2.75]
    for i, px in enumerate(xs, start=1):
        p = str(i)
        pads.append(PadDef(p, px, -3.2, 0.30, 1.20, 0.0, pin_nets.get(p, "GND")))
    # 4 shield thru-hole tabs
    for idx, (sx, sy) in enumerate([(-4.32, -2.5), (4.32, -2.5), (-4.32, 1.5), (4.32, 1.5)], start=13):
        pads.append(PadDef(f"S{idx - 12}", sx, sy, 1.2, 1.8, 0.65, "SHIELD"))
    return pads


def make_usba_9pin(pin_nets: dict[str, str]) -> list[PadDef]:
    pads: list[PadDef] = []
    # USB 2.0 pins 1-4 (THT)
    for i, px in enumerate([-3.5, -1.0, 1.0, 3.5], start=1):
        p = str(i)
        pads.append(PadDef(p, px, -2.7, 1.4, 1.4, 0.9, pin_nets.get(p, "GND")))
    # USB 3.0 SuperSpeed pins 5-9 (THT)
    for i, px in enumerate([-4.0, -2.0, 0.0, 2.0, 4.0], start=5):
        p = str(i)
        pads.append(PadDef(p, px, -4.7, 1.2, 1.2, 0.75, pin_nets.get(p, "GND")))
    # Shield legs
    pads.append(PadDef("S1", -6.57, 0.0, 2.2, 2.8, 1.6, "SHIELD"))
    pads.append(PadDef("S2", 6.57, 0.0, 2.2, 2.8, 1.6, "SHIELD"))
    return pads


def build_components() -> list[Component]:
    comps: list[Component] = []

    # --- Rear Edge Connectors (Y ≈ 4.5 mm, facing rear Y=0) ---
    j1_nets = {
        "1": "GND", "2": "HOSTA_VBUS", "3": "HOSTA_CC1", "4": "HOSTA_DP",
        "5": "HOSTA_DM", "6": "HOSTA_SSTX_P", "7": "HOSTA_SSTX_N",
        "8": "HOSTA_SSRX_P", "9": "HOSTA_SSRX_N", "10": "HOSTA_CC2",
        "11": "HOSTA_VBUS", "12": "GND",
    }
    comps.append(Component(
        "J1", "USB-C_HOST_A", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "C165948",
        18.0, 4.5, 0.0, "F.Cu", "Connector", 35.0, 45.0, 9.0, 7.5,
        make_usbc_16pin(j1_nets), j1_nets,
    ))

    j2_nets = {
        "1": "GND", "2": "HOSTB_VBUS", "3": "HOSTB_CC1", "4": "HOSTB_DP",
        "5": "HOSTB_DM", "6": "HOSTB_SSTX_P", "7": "HOSTB_SSTX_N",
        "8": "HOSTB_SSRX_P", "9": "HOSTB_SSRX_N", "10": "HOSTB_CC2",
        "11": "HOSTB_VBUS", "12": "GND",
    }
    comps.append(Component(
        "J2", "USB-C_HOST_B", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "C165948",
        42.0, 4.5, 0.0, "F.Cu", "Connector", 35.0, 95.0, 9.0, 7.5,
        make_usbc_16pin(j2_nets), j2_nets,
    ))

    j3_nets = {
        "1": "GND", "2": "AUX_5V", "3": "AUX_CC1", "4": "NC_J3_DP",
        "5": "NC_J3_DM", "6": "GND", "7": "GND", "8": "GND", "9": "GND",
        "10": "AUX_CC2", "11": "AUX_5V", "12": "GND",
    }
    comps.append(Component(
        "J3", "USB-C_AUX_5V3A", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "C165948",
        68.0, 4.5, 0.0, "F.Cu", "Connector", 35.0, 145.0, 9.0, 7.5,
        make_usbc_16pin(j3_nets), j3_nets,
    ))

    j4_nets = {"1": "GND", "2": "BTN_EXT", "3": "BTN_EXT_DET"}
    comps.append(Component(
        "J4", "PJ-320A_REMOTE", "Connector_Audio:Jack_3.5mm_PJ320A_Horizontal", "C95562",
        88.0, 5.5, 0.0, "F.Cu", "Connector", 35.0, 185.0, 6.0, 11.0,
        [
            PadDef("1", -2.5, 0.0, 1.4, 1.6, 0.0, "GND"),
            PadDef("2", 2.5, -2.5, 1.4, 1.6, 0.0, "BTN_EXT"),
            PadDef("3", 2.5, 2.5, 1.4, 1.6, 0.0, "BTN_EXT_DET"),
        ], j4_nets,
    ))

    # --- Front Edge Downstream Connectors (Y ≈ 58.0 mm, facing front Y=64) ---
    for idx, (ref, x_pos, port_i) in enumerate([("J5", 16.0, 1), ("J6", 39.0, 2), ("J7", 62.0, 3)], start=1):
        jn = {
            "1": f"VBUS_P{port_i}", "2": f"P{port_i}_DM", "3": f"P{port_i}_DP", "4": "GND",
            "5": f"P{port_i}_SSRX_N", "6": f"P{port_i}_SSRX_P", "7": "GND",
            "8": f"P{port_i}_SSTX_N", "9": f"P{port_i}_SSTX_P",
        }
        comps.append(Component(
            ref, f"USB3_A_PORT{port_i}", "Connector_USB:USB3_A_Receptacle_Horizontal", "C2837959",
            x_pos, 58.0, 0.0, "F.Cu", "Connector", 245.0, 35.0 + (idx - 1) * 45.0, 14.0, 10.5,
            make_usba_9pin(jn), jn,
        ))

    j8_nets = {
        "1": "GND", "2": "VBUS_P4", "3": "P4_CC1", "4": "P4_DP",
        "5": "P4_DM", "6": "P4_SSTX_P", "7": "P4_SSTX_N",
        "8": "P4_SSRX_P", "9": "P4_SSRX_N", "10": "P4_CC2",
        "11": "VBUS_P4", "12": "GND",
    }
    comps.append(Component(
        "J8", "USB-C_PORT4", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "C165948",
        85.0, 59.5, 180.0, "F.Cu", "Connector", 245.0, 170.0, 9.0, 7.5,
        make_usbc_16pin(j8_nets), j8_nets,
    ))

    # --- Core ICs ---
    u1_nets = {
        "1": "IOVDD_3V3", "2": "MUX_SEL", "3": "MUX_OE_N", "4": "HUB_RST_N",
        "5": "VBUS_EN", "6": "OC_FAULT_N", "7": "I2C0_SDA", "8": "I2C0_SCL",
        "9": "BTN_MAIN", "10": "BTN_EXT", "11": "LED_HOST_A", "12": "LED_HOST_B",
        "13": "LED_FAULT", "14": "GND", "15": "XIN", "16": "XOUT",
        "17": "RP_DM", "18": "RP_DP", "19": "USB_VDD_3V3", "20": "QSPI_SS_N",
        "21": "QSPI_SCLK", "22": "QSPI_SD0", "23": "QSPI_SD1", "24": "QSPI_SD2",
        "25": "QSPI_SD3", "26": "RUN_N", "27": "VREG_VIN_3V3", "28": "VREG_VOUT_1V1",
        "57": "GND",
    }
    comps.append(Component(
        "U1", "RP2040", "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm", "C2040",
        82.0, 29.0, 0.0, "F.Cu", "MCU", 145.0, 160.0, 7.2, 7.2,
        make_qfn(14, 0.4, 7.0, 0.22, 0.65, 3.2, u1_nets), u1_nets,
    ))

    u2_nets = {
        "1": "QSPI_SS_N", "2": "QSPI_SD1", "3": "QSPI_SD2", "4": "GND",
        "5": "QSPI_SD0", "6": "QSPI_SCLK", "7": "QSPI_SD3", "8": "+3V3",
    }
    comps.append(Component(
        "U2", "W25Q16JVUXIQ", "Package_SON:Winbond_USON-8-1EP_3x2mm_P0.5mm", "C2843335",
        92.0, 29.0, 0.0, "F.Cu", "Memory", 190.0, 160.0, 3.2, 2.2,
        make_ic_dual_row(8, 0.5, 2.6, 0.6, 0.28, u2_nets), u2_nets,
    ))

    u3_nets = {
        "1": "HOSTA_DP", "2": "HOSTA_DM", "3": "HOSTB_DP", "4": "HOSTB_DM", "5": "GND",
        "6": "MUX_DM", "7": "MUX_DP", "8": "MUX_OE_N", "9": "MUX_SEL", "10": "+3V3",
    }
    comps.append(Component(
        "U3", "TS3USB30ERSWR", "Package_DFN_QFN:Texas_UQFN-10_1.4x1.8mm_P0.4mm", "C129258",
        30.0, 20.0, 0.0, "F.Cu", "USB Mux", 105.0, 55.0, 2.2, 2.0,
        make_ic_dual_row(10, 0.4, 1.8, 0.5, 0.22, u3_nets), u3_nets,
    ))

    u4_nets = {
        "1": "HOSTA_SSTX_P", "2": "HOSTA_SSTX_N", "3": "HOSTA_SSRX_P", "4": "HOSTA_SSRX_N",
        "5": "GND", "6": "HOSTB_SSTX_P", "7": "HOSTB_SSTX_N", "8": "HOSTB_SSRX_P",
        "9": "HOSTB_SSRX_N", "10": "+3V3", "11": "MUX_SEL", "12": "MUX_OE_N",
        "13": "P1_SSTX_P", "14": "P1_SSTX_N", "15": "P1_SSRX_P", "16": "P1_SSRX_N",
        "17": "P4_SSTX_P", "18": "P4_SSTX_N", "19": "P4_SSRX_P", "20": "P4_SSRX_N",
        "21": "GND",
    }
    comps.append(Component(
        "U4", "HD3SS3212IRKSR", "Package_DFN_QFN:VQFN-20-1EP_2.5x4.5mm_P0.5mm", "C181070",
        30.0, 29.0, 0.0, "F.Cu", "USB3 Mux", 105.0, 95.0, 3.0, 4.8,
        make_qfn(5, 0.5, 3.5, 0.25, 0.65, 1.6, u4_nets), u4_nets,
    ))

    u5_nets = {
        "1": "GND", "2": "HUB_XOUT", "3": "HUB_XIN", "4": "P4_DM", "5": "P4_DP",
        "6": "P3_DM", "7": "P3_DP", "8": "P2_DM", "9": "P2_DP", "10": "P1_DM",
        "11": "P1_DP", "12": "+3V3", "13": "GND", "14": "HUB_REXT",
        "15": "+5V_BUS", "16": "MUX_DM", "17": "MUX_DP", "18": "HUB_RST_N",
        "19": "+3V3", "20": "RP_DM", "21": "RP_DP", "22": "OC_FAULT_N",
        "23": "VBUS_EN", "24": "GND", "25": "+3V3", "26": "GND", "27": "+3V3", "28": "GND",
    }
    comps.append(Component(
        "U5", "FE1.1s", "Package_SO:SSOP-28_3.9x9.9mm_P0.635mm", "C9359",
        46.0, 39.0, 0.0, "F.Cu", "USB Hub", 165.0, 75.0, 6.2, 10.2,
        make_ic_dual_row(28, 0.635, 5.4, 1.1, 0.38, u5_nets), u5_nets,
    ))

    u6_nets = {"1": "+5V_BUS", "2": "GND", "3": "+5V_BUS", "4": "NC_U6", "5": "+3V3"}
    comps.append(Component(
        "U6", "ME6211C33M5G", "Package_TO_SOT_SMD:SOT-23-5", "C82942",
        68.0, 21.0, 0.0, "F.Cu", "Power", 105.0, 145.0, 3.0, 3.0,
        [
            PadDef("1", -1.1, -0.95, 0.9, 0.55, 0.0, "+5V_BUS"),
            PadDef("2", -1.1, 0.0, 0.9, 0.55, 0.0, "GND"),
            PadDef("3", -1.1, 0.95, 0.9, 0.55, 0.0, "+5V_BUS"),
            PadDef("4", 1.1, 0.95, 0.9, 0.55, 0.0, "NC_U6"),
            PadDef("5", 1.1, -0.95, 0.9, 0.55, 0.0, "+3V3"),
        ], u6_nets,
    ))

    # 4x SY6280AAC downstream current-limiting load switches (1.0A limit each)
    for idx, (ref, x_pos) in enumerate([("U7", 16.0), ("U8", 39.0), ("U9", 62.0), ("U10", 85.0)], start=1):
        un = {"1": f"VBUS_P{idx}", "2": "GND", "3": f"ILIM_P{idx}", "4": "VBUS_EN", "5": "+5V_BUS"}
        comps.append(Component(
            ref, "SY6280AAC", "Package_TO_SOT_SMD:SOT-23-5", "C146750",
            x_pos, 47.0, 0.0, "F.Cu", "Power Switch", 205.0, 35.0 + (idx - 1) * 45.0, 3.0, 3.0,
            [
                PadDef("1", -1.1, -0.95, 0.9, 0.55, 0.0, un["1"]),
                PadDef("2", -1.1, 0.0, 0.9, 0.55, 0.0, "GND"),
                PadDef("3", -1.1, 0.95, 0.9, 0.55, 0.0, un["3"]),
                PadDef("4", 1.1, 0.95, 0.9, 0.55, 0.0, "VBUS_EN"),
                PadDef("5", 1.1, -0.95, 0.9, 0.55, 0.0, "+5V_BUS"),
            ], un,
        ))

    # 6x USBLC6-2SC6 ESD TVS diodes near every USB port
    esd_specs = [
        ("D1", 18.0, 12.5, "HOSTA_DP", "HOSTA_DM", "HOSTA_VBUS", 70.0, 45.0),
        ("D2", 42.0, 12.5, "HOSTB_DP", "HOSTB_DM", "HOSTB_VBUS", 70.0, 95.0),
        ("D3", 16.0, 51.0, "P1_DP", "P1_DM", "VBUS_P1", 225.0, 35.0),
        ("D4", 39.0, 51.0, "P2_DP", "P2_DM", "VBUS_P2", 225.0, 80.0),
        ("D5", 62.0, 51.0, "P3_DP", "P3_DM", "VBUS_P3", 225.0, 125.0),
        ("D6", 85.0, 51.0, "P4_DP", "P4_DM", "VBUS_P4", 225.0, 170.0),
    ]
    for ref, px, py, dp, dm, vb, sx, sy in esd_specs:
        dn = {"1": dp, "2": "GND", "3": dm, "4": dm, "5": vb, "6": dp}
        comps.append(Component(
            ref, "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "C7519",
            px, py, 0.0, "F.Cu", "ESD TVS", sx, sy, 3.0, 3.0,
            make_ic_dual_row(6, 0.95, 2.4, 0.9, 0.55, dn), dn,
        ))

    # 3x SS34 reverse-blocking diodes (Host A, Host B, Aux 5V -> +5V_BUS)
    for ref, px, py, src_net, sy in [
        ("D7", 25.0, 12.5, "HOSTA_VBUS", 130.0),
        ("D8", 49.0, 12.5, "HOSTB_VBUS", 142.0),
        ("D9", 68.0, 12.5, "AUX_5V", 154.0),
    ]:
        dn = {"1": "+5V_BUS", "2": src_net}
        comps.append(Component(
            ref, "SS34", "Diode_SMD:D_SMA", "C8678",
            px, py, 0.0, "F.Cu", "Diode", 75.0, sy, 4.6, 2.8,
            make_smd_2pin(1.6, 1.8, 4.0, "+5V_BUS", src_net), dn,
        ))

    # 2x 12MHz Crystals
    y1_nets = {"1": "XIN", "2": "GND", "3": "XOUT", "4": "GND"}
    comps.append(Component(
        "Y1", "12MHz_RP2040", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "C9002",
        82.0, 38.0, 0.0, "F.Cu", "Crystal", 145.0, 195.0, 3.4, 2.7,
        [
            PadDef("1", -1.1, 0.85, 1.1, 0.9, 0.0, "XIN"),
            PadDef("2", 1.1, 0.85, 1.1, 0.9, 0.0, "GND"),
            PadDef("3", 1.1, -0.85, 1.1, 0.9, 0.0, "XOUT"),
            PadDef("4", -1.1, -0.85, 1.1, 0.9, 0.0, "GND"),
        ], y1_nets,
    ))

    y2_nets = {"1": "HUB_XIN", "2": "GND", "3": "HUB_XOUT", "4": "GND"}
    comps.append(Component(
        "Y2", "12MHz_HUB", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "C9002",
        56.0, 39.0, 0.0, "F.Cu", "Crystal", 165.0, 110.0, 3.4, 2.7,
        [
            PadDef("1", -1.1, 0.85, 1.1, 0.9, 0.0, "HUB_XIN"),
            PadDef("2", 1.1, 0.85, 1.1, 0.9, 0.0, "GND"),
            PadDef("3", 1.1, -0.85, 1.1, 0.9, 0.0, "HUB_XOUT"),
            PadDef("4", -1.1, -0.85, 1.1, 0.9, 0.0, "GND"),
        ], y2_nets,
    ))

    # User Interface: Top Switch, BOOTSEL Switch, 0.91" OLED Header, 3x LEDs
    sw1_nets = {"1": "BTN_MAIN", "2": "GND"}
    comps.append(Component(
        "SW1", "SW_SWITCH_HOST", "Button_Switch_SMD:SW_SPST_CK_RS282G05A3", "C318884",
        56.0, 26.0, 0.0, "F.Cu", "Switch", 110.0, 185.0, 6.2, 6.2,
        make_smd_2pin(1.4, 1.2, 6.5, "BTN_MAIN", "GND"), sw1_nets,
    ))

    sw2_nets = {"1": "QSPI_SS_N", "2": "GND"}
    comps.append(Component(
        "SW2", "SW_BOOTSEL", "Button_Switch_SMD:SW_SPST_TL3342", "C318884",
        92.0, 38.0, 0.0, "F.Cu", "Switch", 190.0, 185.0, 5.2, 5.2,
        make_smd_2pin(1.2, 1.0, 5.0, "QSPI_SS_N", "GND"), sw2_nets,
    ))

    h1_nets = {"1": "GND", "2": "+3V3", "3": "I2C0_SCL", "4": "I2C0_SDA"}
    comps.append(Component(
        "H1", "OLED_0.91_I2C", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "C2337",
        16.0, 33.0, 0.0, "F.Cu", "Display", 110.0, 210.0, 10.5, 2.8,
        [
            PadDef("1", -3.81, 0.0, 1.7, 1.7, 1.0, "GND"),
            PadDef("2", -1.27, 0.0, 1.7, 1.7, 1.0, "+3V3"),
            PadDef("3", 1.27, 0.0, 1.7, 1.7, 1.0, "I2C0_SCL"),
            PadDef("4", 3.81, 0.0, 1.7, 1.7, 1.0, "I2C0_SDA"),
        ], h1_nets,
    ))

    for ref, val, px, py, net, sy in [
        ("LED1", "LED_AMBER_HOSTA", 48.0, 19.0, "LED_HOST_A_R", 190.0),
        ("LED2", "LED_CYAN_HOSTB", 56.0, 19.0, "LED_HOST_B_R", 200.0),
        ("LED3", "LED_RED_FAULT", 64.0, 19.0, "LED_FAULT_R", 210.0),
    ]:
        ln = {"1": net, "2": "GND"}
        comps.append(Component(
            ref, val, "LED_SMD:LED_0805_2012Metric", "C2296",
            px, py, 0.0, "F.Cu", "LED", 150.0, sy, 2.2, 1.4,
            make_smd_2pin(1.0, 1.3, 2.0, net, "GND"), ln,
        ))

    # --- Essential Passives (Resistors R1-R16, Capacitors C1-C14) ---
    resistors = [
        ("R1", "5.1k", "C25905", 13.0, 10.0, "HOSTA_CC1", "GND"),
        ("R2", "5.1k", "C25905", 23.0, 10.0, "HOSTA_CC2", "GND"),
        ("R3", "5.1k", "C25905", 37.0, 10.0, "HOSTB_CC1", "GND"),
        ("R4", "5.1k", "C25905", 47.0, 10.0, "HOSTB_CC2", "GND"),
        ("R5", "5.1k", "C25905", 63.0, 10.0, "AUX_CC1", "GND"),
        ("R6", "5.1k", "C25905", 73.0, 10.0, "AUX_CC2", "GND"),
        ("R7", "6.8k", "C25911", 12.0, 47.0, "ILIM_P1", "GND"),
        ("R8", "6.8k", "C25911", 35.0, 47.0, "ILIM_P2", "GND"),
        ("R9", "6.8k", "C25911", 58.0, 47.0, "ILIM_P3", "GND"),
        ("R10", "6.8k", "C25911", 81.0, 47.0, "ILIM_P4", "GND"),
        ("R11", "2.7k", "C13167", 40.0, 39.0, "HUB_REXT", "GND"),
        ("R12", "4.7k", "C25900", 72.0, 29.0, "I2C0_SDA", "+3V3"),
        ("R13", "4.7k", "C25900", 72.0, 32.0, "I2C0_SCL", "+3V3"),
        ("R14", "1k", "C11702", 48.0, 22.0, "LED_HOST_A", "LED_HOST_A_R"),
        ("R15", "1k", "C11702", 56.0, 22.0, "LED_HOST_B", "LED_HOST_B_R"),
        ("R16", "1k", "C11702", 64.0, 22.0, "LED_FAULT", "LED_FAULT_R"),
    ]
    for i, (ref, val, lcsc, px, py, n1, n2) in enumerate(resistors):
        comps.append(Component(
            ref, val, "Resistor_SMD:R_0603_1608Metric", lcsc,
            px, py, 0.0, "F.Cu", "Resistor", 275.0, 25.0 + i * 10.0, 1.8, 1.0,
            make_smd_2pin(0.8, 0.9, 1.6, n1, n2), {"1": n1, "2": n2},
        ))

    caps = [
        ("C1", "10uF", "C19702", 64.0, 21.0, "+5V_BUS", "GND"),
        ("C2", "10uF", "C19702", 72.0, 21.0, "+3V3", "GND"),
        ("C3", "100nF", "C14663", 76.0, 25.0, "+3V3", "GND"),
        ("C4", "100nF", "C14663", 88.0, 25.0, "+3V3", "GND"),
        ("C5", "1uF", "C15849", 82.0, 23.0, "VREG_VOUT_1V1", "GND"),
        ("C6", "100nF", "C14663", 30.0, 16.0, "+3V3", "GND"),
        ("C7", "100nF", "C14663", 36.0, 29.0, "+3V3", "GND"),
        ("C8", "100nF", "C14663", 46.0, 32.0, "+3V3", "GND"),
        ("C9", "22uF", "C59461", 20.0, 47.0, "VBUS_P1", "GND"),
        ("C10", "22uF", "C59461", 43.0, 47.0, "VBUS_P2", "GND"),
        ("C11", "22uF", "C59461", 66.0, 47.0, "VBUS_P3", "GND"),
        ("C12", "22uF", "C59461", 89.0, 47.0, "VBUS_P4", "GND"),
        ("C13", "18pF", "C1647", 79.0, 41.0, "XIN", "GND"),
        ("C14", "18pF", "C1647", 85.0, 41.0, "XOUT", "GND"),
    ]
    for i, (ref, val, lcsc, px, py, n1, n2) in enumerate(caps):
        comps.append(Component(
            ref, val, "Capacitor_SMD:C_0603_1608Metric", lcsc,
            px, py, 0.0, "F.Cu", "Capacitor", 315.0, 25.0 + i * 10.0, 1.8, 1.0,
            make_smd_2pin(0.8, 0.9, 1.6, n1, n2), {"1": n1, "2": n2},
        ))

    return comps


def collect_nets(comps: list[Component]) -> dict[str, int]:
    net_names: set[str] = {"GND", "+5V_BUS", "+3V3", "SHIELD"}
    for c in comps:
        for p in c.pads:
            if p.net:
                net_names.add(p.net)
    ordered = sorted(net_names)
    return {name: idx for idx, name in enumerate(ordered, start=1)}


def build_tracks() -> list[tuple[str, str, float, float, float, float, float]]:
    """Return list of (net, layer, width_mm, x1, y1, x2, y2)."""
    tracks: list[tuple[str, str, float, float, float, float, float]] = []

    # 90-ohm USB 2.0 differential pairs (W=0.20mm, S=0.15mm => center-to-center 0.35mm)
    def diff_pair(dp: str, dm: str, x1: float, y1: float, x2: float, y2: float, layer: str = "F.Cu") -> None:
        tracks.append((dp, layer, 0.20, x1 - 0.175, y1, x2 - 0.175, y2))
        tracks.append((dm, layer, 0.20, x1 + 0.175, y1, x2 + 0.175, y2))

    # Host A -> ESD D1 -> U3 TS3USB30E
    diff_pair("HOSTA_DP", "HOSTA_DM", 18.0, 7.5, 18.0, 12.5)
    diff_pair("HOSTA_DP", "HOSTA_DM", 18.0, 12.5, 28.5, 19.2)
    # Host B -> ESD D2 -> U3 TS3USB30E
    diff_pair("HOSTB_DP", "HOSTB_DM", 42.0, 7.5, 42.0, 12.5)
    diff_pair("HOSTB_DP", "HOSTB_DM", 42.0, 12.5, 31.5, 19.2)
    # U3 TS3USB30E -> U5 FE1.1s upstream
    diff_pair("MUX_DP", "MUX_DM", 30.0, 21.5, 44.0, 35.0)
    # SuperSpeed Host A/B -> U4 HD3SS3212 -> Port 1 & Port 4
    diff_pair("HOSTA_SSTX_P", "HOSTA_SSTX_N", 16.5, 7.5, 27.5, 28.0)
    diff_pair("HOSTA_SSRX_P", "HOSTA_SSRX_N", 19.5, 7.5, 27.5, 30.0)
    diff_pair("HOSTB_SSTX_P", "HOSTB_SSTX_N", 40.5, 7.5, 32.5, 28.0)
    diff_pair("HOSTB_SSRX_P", "HOSTB_SSRX_N", 43.5, 7.5, 32.5, 30.0)
    diff_pair("P1_SSTX_P", "P1_SSTX_N", 28.5, 31.5, 15.0, 53.5)
    diff_pair("P4_SSTX_P", "P4_SSTX_N", 32.5, 31.5, 84.0, 53.5, layer="B.Cu")

    # U5 FE1.1s downstream USB 2.0 pairs -> ESD -> Ports 1..4
    diff_pair("P1_DP", "P1_DM", 43.0, 41.0, 16.0, 51.0)
    diff_pair("P1_DP", "P1_DM", 16.0, 51.0, 16.0, 55.3)
    diff_pair("P2_DP", "P2_DM", 45.0, 42.0, 39.0, 51.0)
    diff_pair("P2_DP", "P2_DM", 39.0, 51.0, 39.0, 55.3)
    diff_pair("P3_DP", "P3_DM", 48.0, 42.0, 62.0, 51.0)
    diff_pair("P3_DP", "P3_DM", 62.0, 51.0, 62.0, 55.3)
    diff_pair("P4_DP", "P4_DM", 49.0, 40.0, 85.0, 51.0)
    diff_pair("P4_DP", "P4_DM", 85.0, 51.0, 85.0, 56.3)

    # Power distribution (+5V_BUS heavy 0.80mm rails)
    tracks.append(("+5V_BUS", "F.Cu", 0.80, 25.0, 12.5, 68.0, 12.5))
    tracks.append(("+5V_BUS", "F.Cu", 0.80, 68.0, 12.5, 68.0, 21.0))
    tracks.append(("+5V_BUS", "In2.Cu", 0.80, 16.0, 45.0, 85.0, 45.0))
    tracks.append(("+3V3", "In2.Cu", 0.50, 68.0, 21.0, 82.0, 29.0))
    tracks.append(("+3V3", "In2.Cu", 0.50, 68.0, 21.0, 46.0, 39.0))

    # Control signals (RP2040 -> Mux, Hub, Load Switches, OLED, Buttons)
    tracks.append(("MUX_SEL", "B.Cu", 0.20, 78.5, 27.0, 30.0, 20.0))
    tracks.append(("MUX_OE_N", "B.Cu", 0.20, 78.5, 27.8, 30.0, 29.0))
    tracks.append(("HUB_RST_N", "B.Cu", 0.20, 78.5, 28.6, 46.0, 39.0))
    tracks.append(("VBUS_EN", "B.Cu", 0.20, 78.5, 29.4, 16.0, 47.0))
    tracks.append(("VBUS_EN", "B.Cu", 0.20, 16.0, 47.0, 85.0, 47.0))
    tracks.append(("I2C0_SDA", "B.Cu", 0.20, 78.5, 31.0, 19.8, 33.0))
    tracks.append(("I2C0_SCL", "B.Cu", 0.20, 78.5, 31.8, 17.3, 33.0))
    tracks.append(("BTN_MAIN", "B.Cu", 0.20, 78.5, 32.6, 56.0, 26.0))
    tracks.append(("BTN_EXT", "B.Cu", 0.20, 82.0, 25.5, 88.0, 5.5))

    return tracks


def write_kicad_pro(path: Path) -> None:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.15,
                    "copper_line_width": 0.2,
                    "copper_text_size_h": 1.0,
                    "copper_text_size_v": 1.0,
                    "silk_line_width": 0.12,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.35,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.5,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "kvm_switch_2c.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12,
                    "clearance": 0.15,
                    "diff_pair_gap": 0.15,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.20,
                    "name": "Default",
                    "track_width": 0.20,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "bus_width": 12,
                    "clearance": 0.20,
                    "diff_pair_gap": 0.15,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.20,
                    "name": "USB_DIFF_90R",
                    "track_width": 0.20,
                    "via_diameter": 0.55,
                    "via_drill": 0.30,
                },
                {
                    "bus_width": 12,
                    "clearance": 0.20,
                    "diff_pair_gap": 0.25,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.25,
                    "name": "POWER",
                    "track_width": 0.80,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
            ],
            "meta": {"version": 3},
        },
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {
            "legacy_lib_dir": "",
            "meta": {"version": 1},
        },
        "text_variables": {
            "PROJECT_NAME": "KVM-Switch 2C",
            "BOARD_REV": "v1.0",
            "STACKUP": "JLCPCB JLC04161H-7628 4-Layer 90R Diff",
        },
    }
    path.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(path: Path, comps: list[Component]) -> None:
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "kvm_switch_2c_parametric_gen")',
        '  (generator_version "1.0")',
        f'  (uuid "{det_uuid("sch-root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "KVM-Switch 2C — Dual-Host 4-Port USB Peripheral Switch")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "RP2040 + TS3USB30E + HD3SS3212 + FE1.1s + USBLC6-2SC6 + SY6280AAC")',
        '    (comment 2 "102x64mm 4-Layer Impedance Controlled 90 Ohm USB Diff Pairs")',
        '  )',
        '  (lib_symbols',
    ]

    # Emit one clean schematic library symbol per unique component value
    seen_vals: set[str] = set()
    for c in comps:
        if c.value in seen_vals:
            continue
        seen_vals.add(c.value)
        pin_count = max(2, len(c.pins_nets))
        box_h = max(5.08, ((pin_count + 1) // 2) * 2.54 + 2.54)
        lines.append(f'    (symbol "KVM2C:{c.value}" (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{c.ref[0]}" (at 0 {box_h / 2 + 1.5:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{c.value}" (at 0 {-box_h / 2 - 1.5:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{c.value}_0_1"')
        lines.append(f'        (rectangle (start -5.08 {box_h / 2:.2f}) (end 5.08 {-box_h / 2:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append('      )')
        lines.append(f'      (symbol "{c.value}_1_1"')
        half = (pin_count + 1) // 2
        for idx, (pnum, pnet) in enumerate(c.pins_nets.items()):
            side = -1 if idx < half else 1
            row = idx if idx < half else idx - half
            py = (half / 2.0 - row - 0.5) * 2.54
            px = -7.62 if side == -1 else 7.62
            angle = 0 if side == -1 else 180
            lines.append(
                f'        (pin bidirectional line (at {px:.2f} {py:.2f} {angle}) (length 2.54) '
                f'(name "{pnet}" (effects (font (size 1.0 1.0)))) (number "{pnum}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place schematic instances + wire stubs + global labels for every pin net
    for c in comps:
        lines.append(f'  (symbol (lib_id "KVM2C:{c.value}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1)')
        lines.append('    (in_bom yes) (on_board yes) (dnp no)')
        lines.append(f'    (uuid "{det_uuid("sch-sym-" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - 6.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + 6.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for pnum in c.pins_nets:
            lines.append(f'    (pin "{pnum}" (uuid "{det_uuid(f"sch-pin-{c.ref}-{pnum}")}"))')
        lines.append('  )')

        half = (max(2, len(c.pins_nets)) + 1) // 2
        for idx, (pnum, pnet) in enumerate(c.pins_nets.items()):
            if pnet.startswith("NC_"):
                continue
            side = -1 if idx < half else 1
            row = idx if idx < half else idx - half
            py = c.sch_y - (half / 2.0 - row - 0.5) * 2.54
            px0 = c.sch_x + (-7.62 if side == -1 else 7.62)
            px1 = px0 + (-2.54 if side == -1 else 2.54)
            rot = 180 if side == -1 else 0
            lines.append(
                f'  (wire (pts (xy {px0:.2f} {py:.2f}) (xy {px1:.2f} {py:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{det_uuid(f"wire-{c.ref}-{pnum}")}"))'
            )
            lines.append(
                f'  (global_label "{pnet}" (shape bidirectional) (at {px1:.2f} {py:.2f} {rot}) '
                f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"glbl-{c.ref}-{pnum}")}"))'
            )

    lines.append('  (sheet_instances (path "/" (page "1")))')
    lines.append(')')
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(path: Path, comps: list[Component], nets: dict[str, int], tracks: list[tuple]) -> None:
    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "kvm_switch_2c_parametric_gen")',
        '  (generator_version "1.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "KVM-Switch 2C 4-Layer PCB (102x64mm)")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Contributors (MIT)")',
        '  )',
        '  (layers',
        '    (0 "F.Cu" signal)',
        '    (1 "In1.Cu" power "GND_PLANE")',
        '    (2 "In2.Cu" power "PWR_PLANE")',
        '    (31 "B.Cu" signal)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)',
        '    (48 "B.Fab" user)',
        '    (49 "F.Fab" user)',
        '  )',
        '  (setup',
        '    (stackup',
        '      (layer "F.SilkS" (type "Top Silk Screen"))',
        '      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))',
        '      (layer "F.Cu" (type "copper") (thickness 0.035))',
        '      (layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.4) (loss_tangent 0.02))',
        '      (layer "In1.Cu" (type "copper") (thickness 0.0175))',
        '      (layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))',
        '      (layer "In2.Cu" (type "copper") (thickness 0.0175))',
        '      (layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.4) (loss_tangent 0.02))',
        '      (layer "B.Cu" (type "copper") (thickness 0.035))',
        '      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))',
        '      (layer "B.SilkS" (type "Bottom Silk Screen"))',
        '      (copper_finish "ENIG")',
        '      (dielectric_constraints yes)',
        '    )',
        '    (pad_to_mask_clearance 0.05)',
        '  )',
        '  (net 0 "")',
    ]
    for nname, nid in nets.items():
        lines.append(f'  (net {nid} "{nname}")')

    # Board outline (Edge.Cuts): 102.0 x 64.0 mm
    outline_pts = [
        (0.0, 0.0, BOARD_W, 0.0),
        (BOARD_W, 0.0, BOARD_W, BOARD_H),
        (BOARD_W, BOARD_H, 0.0, BOARD_H),
        (0.0, BOARD_H, 0.0, 0.0),
    ]
    for i, (x1, y1, x2, y2) in enumerate(outline_pts):
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-{i}")}"))'
        )

    # Silkscreen project branding (100% original open-source label)
    lines.append(
        f'  (gr_text "KVM-SWITCH 2C REV1.0 (MIT)" (at 51.0 3.2 0) (layer "F.SilkS") '
        f'(uuid "{det_uuid("silk-title")}") (effects (font (size 1.2 1.2) (thickness 0.18))))'
    )

    # 4x M2.5 Mounting Holes
    gnd_id = nets["GND"]
    for idx, (mx, my) in enumerate(MOUNT_HOLES, start=1):
        lines.append(f'  (footprint "MountingHole:MountingHole_2.7mm_M2.5_Pad_Via" (layer "F.Cu") (at {mx:.3f} {my:.3f})')
        lines.append(f'    (property "Reference" "MH{idx}" (at 0 -3.0 0) (layer "F.SilkS") (uuid "{det_uuid(f"mh-ref-{idx}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        lines.append(f'    (pad "1" thru_hole circle (at 0 0) (size 4.8 4.8) (drill 2.7) (layers "*.Cu" "*.Mask") (net {gnd_id} "GND") (uuid "{det_uuid(f"mh-pad-{idx}")}"))')
        lines.append('  )')

    # Component footprints
    for c in comps:
        lines.append(f'  (footprint "{c.footprint}" (layer "{c.layer}") (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})')
        lines.append(f'    (uuid "{det_uuid("fp-" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h / 2 - 1.2:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid("fpref-" + c.ref)}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {c.body_h / 2 + 1.2:.2f} 0) (layer "F.Fab") (uuid "{det_uuid("fpval-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{det_uuid("fplcsc-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        bw, bh = c.body_w / 2.0, c.body_h / 2.0
        lines.append(f'    (fp_rect (start {-bw:.3f} {-bh:.3f}) (end {bw:.3f} {bh:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "{det_uuid("fpbox-" + c.ref)}"))')
        for p in c.pads:
            nid = nets.get(p.net, 0)
            nstr = f'(net {nid} "{p.net}")' if nid else ""
            if p.drill > 0:
                lines.append(
                    f'    (pad "{p.num}" thru_hole oval (at {p.x:.3f} {p.y:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") {nstr} (uuid "{det_uuid(f"pad-{c.ref}-{p.num}")}"))'
                )
            else:
                lines.append(
                    f'    (pad "{p.num}" smd roundrect (at {p.x:.3f} {p.y:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15) {nstr} (uuid "{det_uuid(f"pad-{c.ref}-{p.num}")}"))'
                )
        lines.append('  )')

    # Copper tracks
    for idx, (net, layer, width, x1, y1, x2, y2) in enumerate(tracks):
        nid = nets[net]
        lines.append(
            f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (width {width:.3f}) '
            f'(layer "{layer}") (net {nid}) (uuid "{det_uuid(f"seg-{idx}")}"))'
        )

    # GND Stitching Vias along perimeter and differential return paths
    via_coords = [
        (10.0, 12.0), (26.0, 16.0), (35.0, 16.0), (52.0, 16.0), (74.0, 16.0), (92.0, 16.0),
        (10.0, 32.0), (36.0, 34.0), (62.0, 34.0), (74.0, 34.0), (94.0, 34.0),
        (10.0, 48.0), (28.0, 48.0), (50.0, 48.0), (72.0, 48.0), (94.0, 48.0),
    ]
    for idx, (vx, vy) in enumerate(via_coords):
        lines.append(
            f'  (via (at {vx:.3f} {vy:.3f}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") '
            f'(net {gnd_id}) (uuid "{det_uuid(f"via-{idx}")}"))'
        )

    # Internal Power/Ground Copper Pour Zones (In1.Cu = GND, In2.Cu = +5V_BUS)
    for zname, layer, nid in [("GND", "In1.Cu", gnd_id), ("+5V_BUS", "In2.Cu", nets["+5V_BUS"])]:
        lines.append(f'  (zone (net {nid}) (net_name "{zname}") (layer "{layer}") (uuid "{det_uuid("zone-" + layer)}")')
        lines.append('    (hatch edge 0.5) (connect_pads (clearance 0.25)) (min_thickness 0.2)')
        lines.append('    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.35))')
        lines.append(
            f'    (polygon (pts (xy 0.5 0.5) (xy {BOARD_W - 0.5:.1f} 0.5) '
            f'(xy {BOARD_W - 0.5:.1f} {BOARD_H - 0.5:.1f}) (xy 0.5 {BOARD_H - 0.5:.1f})))'
        )
        lines.append('  )')

    lines.append(')')
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(v: float) -> int:
    return round(v * 1_000_000)


def write_gerber_and_drill(
    gerber_dir: Path, zip_path: Path, comps: list[Component], tracks: list[tuple]
) -> list[Path]:
    gerber_dir.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []

    def header(title: str) -> list[str]:
        return [
            f"G04 KVM-Switch 2C RS-274X Gerber — {title}*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
            "%ADD10C,0.150000*%",
            "%ADD11C,0.200000*%",
            "%ADD12C,0.500000*%",
            "%ADD13C,0.800000*%",
            "%ADD14C,0.600000*%",
            "%ADD15R,1.200000X0.800000*%",
            "%ADD16C,1.500000*%",
        ]

    # 1. Edge_Cuts
    edge_lines = header("Edge.Cuts") + ["D10*"]
    pts = [(0.0, 0.0), (BOARD_W, 0.0), (BOARD_W, BOARD_H), (0.0, BOARD_H), (0.0, 0.0)]
    edge_lines.append(f"X{mm_to_gerber(pts[0][0])}Y{mm_to_gerber(pts[0][1])}D02*")
    for x, y in pts[1:]:
        edge_lines.append(f"X{mm_to_gerber(x)}Y{mm_to_gerber(y)}D01*")
    edge_lines.append("M02*")
    p_edge = gerber_dir / "kvm_switch_2c-Edge_Cuts.gm1"
    p_edge.write_text("\n".join(edge_lines) + "\n", encoding="utf-8")
    generated.append(p_edge)

    # 2. Copper layers (F.Cu, In1.Cu, In2.Cu, B.Cu)
    layer_files = [
        ("F.Cu", "kvm_switch_2c-F_Cu.gtl"),
        ("In1.Cu", "kvm_switch_2c-In1_Cu.g2"),
        ("In2.Cu", "kvm_switch_2c-In2_Cu.g3"),
        ("B.Cu", "kvm_switch_2c-B_Cu.gbl"),
    ]
    for lname, fname in layer_files:
        gl = header(lname)
        # Plane pour outline on internal layers
        if lname in ("In1.Cu", "In2.Cu"):
            gl.append("G36*")
            for idx, (x, y) in enumerate([(0.5, 0.5), (BOARD_W - 0.5, 0.5), (BOARD_W - 0.5, BOARD_H - 0.5), (0.5, BOARD_H - 0.5), (0.5, 0.5)]):
                gl.append(f"X{mm_to_gerber(x)}Y{mm_to_gerber(y)}D0{'2' if idx == 0 else '1'}*")
            gl.append("G37*")
        # Pads on F.Cu or THT pads on all copper layers
        gl.append("D15*")
        for c in comps:
            rad = math.radians(c.rot)
            cr, sr = math.cos(rad), math.sin(rad)
            for p in c.pads:
                if lname == c.layer or p.drill > 0:
                    gx = c.x + p.x * cr - p.y * sr
                    gy = c.y + p.x * sr + p.y * cr
                    gl.append(f"X{mm_to_gerber(gx)}Y{mm_to_gerber(gy)}D03*")
        # Tracks
        for _net, tlayer, width, x1, y1, x2, y2 in tracks:
            if tlayer != lname:
                continue
            ap = "D13*" if width >= 0.7 else ("D12*" if width >= 0.4 else "D11*")
            gl.append(ap)
            gl.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D02*")
            gl.append(f"X{mm_to_gerber(x2)}Y{mm_to_gerber(y2)}D01*")
        gl.append("M02*")
        pf = gerber_dir / fname
        pf.write_text("\n".join(gl) + "\n", encoding="utf-8")
        generated.append(pf)

    # 3. Solder Mask (F.Mask, B.Mask) & Silkscreen (F.SilkS)
    for lname, fname, is_top in [
        ("F.Mask", "kvm_switch_2c-F_Mask.gts", True),
        ("B.Mask", "kvm_switch_2c-B_Mask.gbs", False),
    ]:
        gl = header(lname) + ["D16*"]
        for c in comps:
            rad = math.radians(c.rot)
            cr, sr = math.cos(rad), math.sin(rad)
            for p in c.pads:
                if (is_top and c.layer == "F.Cu") or p.drill > 0:
                    gx = c.x + p.x * cr - p.y * sr
                    gy = c.y + p.x * sr + p.y * cr
                    gl.append(f"X{mm_to_gerber(gx)}Y{mm_to_gerber(gy)}D03*")
        gl.append("M02*")
        pf = gerber_dir / fname
        pf.write_text("\n".join(gl) + "\n", encoding="utf-8")
        generated.append(pf)

    silk = header("F.Silkscreen") + ["D10*"]
    for c in comps:
        bw, bh = c.body_w / 2.0, c.body_h / 2.0
        box = [
            (c.x - bw, c.y - bh),
            (c.x + bw, c.y - bh),
            (c.x + bw, c.y + bh),
            (c.x - bw, c.y + bh),
            (c.x - bw, c.y - bh),
        ]
        silk.append(f"X{mm_to_gerber(box[0][0])}Y{mm_to_gerber(box[0][1])}D02*")
        for bx, by in box[1:]:
            silk.append(f"X{mm_to_gerber(bx)}Y{mm_to_gerber(by)}D01*")
    silk.append("M02*")
    p_silk = gerber_dir / "kvm_switch_2c-F_Silkscreen.gto"
    p_silk.write_text("\n".join(silk) + "\n", encoding="utf-8")
    generated.append(p_silk)

    # 4. Excellon Drill file
    drl = [
        "M48",
        "; KVM-Switch 2C Excellon Drill File (METRIC)",
        "FMAT,2",
        "METRIC,TZ",
        "T1C0.3000",
        "T2C0.8500",
        "T3C1.6000",
        "T4C2.7000",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for vx, vy in [
        (10.0, 12.0), (26.0, 16.0), (35.0, 16.0), (52.0, 16.0), (74.0, 16.0), (92.0, 16.0),
        (10.0, 32.0), (36.0, 34.0), (62.0, 34.0), (74.0, 34.0), (94.0, 34.0),
        (10.0, 48.0), (28.0, 48.0), (50.0, 48.0), (72.0, 48.0), (94.0, 48.0),
    ]:
        drl.append(f"X{vx:.3f}Y{vy:.3f}")
    drl.append("T2")
    for c in comps:
        rad = math.radians(c.rot)
        cr, sr = math.cos(rad), math.sin(rad)
        for p in c.pads:
            if 0.0 < p.drill <= 1.1:
                gx = c.x + p.x * cr - p.y * sr
                gy = c.y + p.x * sr + p.y * cr
                drl.append(f"X{gx:.3f}Y{gy:.3f}")
    drl.append("T3")
    for c in comps:
        rad = math.radians(c.rot)
        cr, sr = math.cos(rad), math.sin(rad)
        for p in c.pads:
            if p.drill > 1.1:
                gx = c.x + p.x * cr - p.y * sr
                gy = c.y + p.x * sr + p.y * cr
                drl.append(f"X{gx:.3f}Y{gy:.3f}")
    drl.append("T4")
    for mx, my in MOUNT_HOLES:
        drl.append(f"X{mx:.3f}Y{my:.3f}")
    drl.extend(["T0", "M30"])
    p_drl = gerber_dir / "kvm_switch_2c-PTH.drl"
    p_drl.write_text("\n".join(drl) + "\n", encoding="utf-8")
    generated.append(p_drl)

    # Zip archive for JLCPCB direct upload
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(generated):
            zf.write(f, arcname=f.name)

    return generated


def write_jlcpcb_bom_cpl(prod_dir: Path, comps: list[Component]) -> None:
    # Grouped JLCPCB SMT BOM
    groups: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        key = (c.value, c.footprint.split(":")[-1], c.lcsc)
        groups.setdefault(key, []).append(c.ref)

    bom_path = prod_dir / "jlcpcb_bom.csv"
    with bom_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in groups.items():
            w.writerow([val, ",".join(refs), fp, lcsc])

    # JLCPCB Pick-and-Place CPL
    cpl_path = prod_dir / "jlcpcb_cpl.csv"
    with cpl_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            layer_str = "top" if c.layer == "F.Cu" else "bottom"
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{c.y:.3f}mm", layer_str, f"{c.rot:.1f}"])


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    kicad_dir = root / "kicad"
    prod_dir = root / "production"
    gerber_dir = prod_dir / "gerber"
    kicad_dir.mkdir(parents=True, exist_ok=True)
    prod_dir.mkdir(parents=True, exist_ok=True)

    comps = build_components()
    nets = collect_nets(comps)
    tracks = build_tracks()

    write_kicad_pro(kicad_dir / "kvm_switch_2c.kicad_pro")
    write_kicad_sch(kicad_dir / "kvm_switch_2c.kicad_sch", comps)
    write_kicad_pcb(kicad_dir / "kvm_switch_2c.kicad_pcb", comps, nets, tracks)
    gen_files = write_gerber_and_drill(gerber_dir, prod_dir / "kvm_switch_2c_gerber.zip", comps, tracks)
    write_jlcpcb_bom_cpl(prod_dir, comps)

    print(
        json.dumps(
            {
                "ok": True,
                "board_mm": [BOARD_W, BOARD_H],
                "layers": 4,
                "components": len(comps),
                "nets": len(nets),
                "tracks": len(tracks),
                "gerber_files": [f.name for f in gen_files],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
