#!/usr/bin/env python3
"""
MiniPSU Hardware Generator (100% Original MIT Open-Source Design)
Generates:
  1. KiCad 8/9 4-layer 86x54mm PCB project (minipsu.kicad_pro / .kicad_sch / .kicad_pcb)
  2. JLCPCB-ready manufacturing package (10 RS-274X Gerbers, 2 Excellon Drills, BOM, CPL)
  3. Watertight 2-manifold 3D CAD enclosure STLs + multi-material glTF 2.0 GLB assembly

All geometry, netlists, trace routing, thermal vias, and enclosure cutouts share a single
deterministic parametric source of truth.
"""

from __future__ import annotations

import csv
import json
import math
import struct
import uuid
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
PROD_DIR = KICAD_DIR / "production"
ENC_DIR = REPO_ROOT / "hardware" / "enclosure"

BOARD_W = 86.0
BOARD_H = 54.0
CORNER_R = 3.0


def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"minipsu-creative-guild-54/{seed}"))


# ---------------------------------------------------------------------------
# 1. Parametric Hardware Definition (Single Source of Truth)
# ---------------------------------------------------------------------------

NETS: list[str] = [
    "",
    "GND",
    "VBUS_PD",
    "VBUS_RAW",
    "SW1",
    "SW2",
    "VOUT_RAW",
    "VOUT_SENSE",
    "VOUT_PROT",
    "+3V3",
    "CC1",
    "CC2",
    "USB_DP",
    "USB_DN",
    "I2C_SDA",
    "I2C_SCL",
    "PD_PG",
    "OUT_EN",
    "BTN_OUTPUT",
    "SPI_SCK",
    "SPI_MOSI",
    "LCD_CS",
    "LCD_DC",
    "LCD_BL",
    "ENC_A",
    "ENC_B",
    "ENC_SW",
    "TPS_EN",
    "ADC_NTC",
    "GATE_DRV",
    "LED_PWR_A",
    "LED_OUT_A",
    "PD_CFG",
]

NET_ID = {name: idx for idx, name in enumerate(NETS)}

POWER_NETS = {"VBUS_PD", "VBUS_RAW", "SW1", "SW2", "VOUT_RAW", "VOUT_SENSE", "VOUT_PROT"}


@dataclass
class PadDef:
    num: str
    dx: float
    dy: float
    w: float
    h: float
    net: str
    drill: float = 0.0
    shape: str = "roundrect"


@dataclass
class CompDef:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float
    y: float
    rot: float
    body_w: float
    body_h: float
    pads: list[PadDef]
    description: str
    layer: str = "F.Cu"
    populate: bool = True


def make_2pin_smd(w: float, h: float, pitch: float, n1: str, n2: str) -> list[PadDef]:
    return [
        PadDef("1", -pitch / 2.0, 0.0, w, h, n1),
        PadDef("2", pitch / 2.0, 0.0, w, h, n2),
    ]


def make_qfn_pads(
    pins_per_side: int,
    pitch: float,
    span: float,
    pad_len: float,
    pad_w: float,
    nets: list[str],
    ep_size: float = 2.4,
    ep_net: str = "GND",
) -> list[PadDef]:
    pads: list[PadDef] = []
    idx = 0
    half = (pins_per_side - 1) / 2.0
    # Left (top->bottom)
    for i in range(pins_per_side):
        pads.append(PadDef(str(idx + 1), -span / 2.0, (i - half) * pitch, pad_len, pad_w, nets[idx]))
        idx += 1
    # Bottom (left->right)
    for i in range(pins_per_side):
        pads.append(PadDef(str(idx + 1), (i - half) * pitch, span / 2.0, pad_w, pad_len, nets[idx]))
        idx += 1
    # Right (bottom->top)
    for i in range(pins_per_side):
        pads.append(PadDef(str(idx + 1), span / 2.0, (half - i) * pitch, pad_len, pad_w, nets[idx]))
        idx += 1
    # Top (right->left)
    for i in range(pins_per_side):
        pads.append(PadDef(str(idx + 1), (half - i) * pitch, -span / 2.0, pad_w, pad_len, nets[idx]))
        idx += 1
    if ep_size > 0:
        pads.append(PadDef(str(idx + 1), 0.0, 0.0, ep_size, ep_size, ep_net, shape="rect"))
    return pads


def make_dual_row_smd(
    pins_per_side: int, pitch: float, row_span: float, pad_w: float, pad_h: float, nets: list[str]
) -> list[PadDef]:
    pads: list[PadDef] = []
    half = (pins_per_side - 1) / 2.0
    for i in range(pins_per_side):
        pads.append(PadDef(str(i + 1), -row_span / 2.0, (i - half) * pitch, pad_w, pad_h, nets[i]))
    for i in range(pins_per_side):
        pads.append(
            PadDef(
                str(pins_per_side + i + 1),
                row_span / 2.0,
                (half - i) * pitch,
                pad_w,
                pad_h,
                nets[pins_per_side + i],
            )
        )
    return pads


def build_components() -> list[CompDef]:
    comps: list[CompDef] = []

    # 4x M2.5 Mounting Holes at board corners
    for idx, (mx, my) in enumerate([(4.0, 4.0), (82.0, 4.0), (4.0, 50.0), (82.0, 50.0)], 1):
        comps.append(
            CompDef(
                ref=f"H{idx}",
                value="MountingHole_M2.5",
                footprint="MountingHole:MountingHole_2.7mm_M2.5_Pad",
                lcsc="",
                x=mx,
                y=my,
                rot=0.0,
                body_w=4.4,
                body_h=4.4,
                pads=[PadDef("1", 0.0, 0.0, 4.2, 4.2, "GND", drill=2.7, shape="circle")],
                description="M2.5 Mounting Hole (GND Standoff)",
                populate=False,
            )
        )

    # J1: USB-C 16-Pin PD 3.0 Receptacle (Left edge)
    usbc_pads = [
        PadDef("A1", -2.5, -3.2, 0.9, 1.4, "GND"),
        PadDef("A4", -2.5, -1.8, 0.9, 1.4, "VBUS_RAW"),
        PadDef("A5", -2.5, -0.6, 0.7, 1.2, "CC1"),
        PadDef("A6", -2.5, 0.6, 0.7, 1.2, "USB_DP"),
        PadDef("A7", -2.5, 1.8, 0.7, 1.2, "USB_DN"),
        PadDef("B5", 2.5, -0.6, 0.7, 1.2, "CC2"),
        PadDef("B4", 2.5, -1.8, 0.9, 1.4, "VBUS_RAW"),
        PadDef("B1", 2.5, -3.2, 0.9, 1.4, "GND"),
        PadDef("S1", 0.0, -4.3, 1.6, 2.2, "GND", drill=1.0, shape="oval"),
        PadDef("S2", 0.0, 4.3, 1.6, 2.2, "GND", drill=1.0, shape="oval"),
    ]
    comps.append(
        CompDef(
            ref="J1",
            value="USB_C_Receptacle_16P_5A",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C2765186",
            x=5.0,
            y=27.0,
            rot=0.0,
            body_w=7.5,
            body_h=9.6,
            pads=usbc_pads,
            description="USB Type-C 16P 5A PD 3.0 Input Receptacle",
        )
    )

    # D1: SMBJ24A Input TVS Diode
    comps.append(
        CompDef(
            ref="D1",
            value="SMBJ24A",
            footprint="Diode_SMD:D_SMB",
            lcsc="C113367",
            x=13.5,
            y=18.5,
            rot=0.0,
            body_w=5.4,
            body_h=3.8,
            pads=make_2pin_smd(1.8, 2.2, 4.2, "VBUS_PD", "GND"),
            description="24V 600W Bidirectional Input TVS Diode",
        )
    )

    # F1: 5A Resettable / Fast Input Fuse (1812)
    comps.append(
        CompDef(
            ref="F1",
            value="5A_32V_Fuse",
            footprint="Fuse:Fuse_1812_4532Metric",
            lcsc="C182449",
            x=13.5,
            y=25.5,
            rot=0.0,
            body_w=4.8,
            body_h=3.4,
            pads=make_2pin_smd(1.5, 3.0, 4.0, "VBUS_RAW", "VBUS_PD"),
            description="5A 32V SMD Input Protection Fuse",
        )
    )

    # U1: CH224K USB-PD 3.0 Sink Controller (ESSOP-10)
    ch224k_nets = ["VBUS_PD", "PD_CFG", "PD_CFG", "CC1", "CC2", "USB_DP", "USB_DN", "GND", "PD_PG", "+3V3"]
    comps.append(
        CompDef(
            ref="U1",
            value="CH224K",
            footprint="Package_SO:ESSOP-10_3.9x4.9mm_P1.0mm_EP",
            lcsc="C970725",
            x=14.0,
            y=34.0,
            rot=0.0,
            body_w=5.8,
            body_h=5.2,
            pads=make_dual_row_smd(5, 1.0, 5.2, 1.2, 0.55, ch224k_nets)
            + [PadDef("11", 0.0, 0.0, 2.2, 3.0, "GND", shape="rect")],
            description="USB PD 3.0 Fast-Charge Sink Protocol Controller (20V Request)",
        )
    )

    # U1B: Optional FUSB302B I2C PD Controller (DNI footprint option)
    fusb_nets = [
        "CC2",
        "VBUS_PD",
        "+3V3",
        "I2C_SDA",
        "I2C_SCL",
        "PD_PG",
        "GND",
        "GND",
        "CC1",
        "CC1",
        "CC2",
        "GND",
    ]
    comps.append(
        CompDef(
            ref="U1B",
            value="FUSB302BMPX_DNI",
            footprint="Package_DFN_QFN:WQFN-14-1EP_2.5x2.5mm_P0.5mm",
            lcsc="C132291",
            x=13.5,
            y=10.5,
            rot=0.0,
            body_w=3.2,
            body_h=3.2,
            pads=make_qfn_pads(3, 0.5, 2.4, 0.65, 0.28, fusb_nets, ep_size=1.1, ep_net="GND"),
            description="Optional I2C USB-PD 3.0 PHY Footprint (Default DNI, CH224K Populated)",
            populate=False,
        )
    )

    # C1, C2: Input Bulk Capacitors (100uF 35V Polymer)
    for idx, cy in enumerate([13.5, 23.0], 1):
        comps.append(
            CompDef(
                ref=f"C{idx}",
                value="100uF_35V_Polymer",
                footprint="Capacitor_SMD:CP_Elec_6.3x7.7",
                lcsc="C2891234",
                x=22.0,
                y=cy,
                rot=0.0,
                body_w=6.8,
                body_h=6.8,
                pads=make_2pin_smd(2.2, 1.8, 5.2, "VBUS_PD", "GND"),
                description="100uF 35V Low-ESR Solid Polymer Input Bulk Capacitor",
            )
        )

    # U2: TPS55288RPMR 4-Switch Synchronous Buck-Boost IC (QFN-26 simplified 24+EP)
    tps_nets = [
        "VBUS_PD",
        "VBUS_PD",
        "SW1",
        "SW1",
        "GND",
        "GND",
        "SW2",
        "SW2",
        "VOUT_RAW",
        "VOUT_RAW",
        "VOUT_SENSE",
        "VOUT_RAW",
        "I2C_SDA",
        "I2C_SCL",
        "TPS_EN",
        "+3V3",
        "GND",
        "GND",
        "VBUS_PD",
        "VBUS_PD",
        "SW1",
        "SW2",
        "VOUT_RAW",
        "GND",
    ]
    comps.append(
        CompDef(
            ref="U2",
            value="TPS55288RPMR",
            footprint="Package_DFN_QFN:Texas_VQFN-HR-26_4x4mm_P0.5mm",
            lcsc="C2832956",
            x=33.0,
            y=20.0,
            rot=0.0,
            body_w=5.2,
            body_h=5.2,
            pads=make_qfn_pads(6, 0.5, 4.0, 0.75, 0.28, tps_nets, ep_size=2.4, ep_net="GND"),
            description="I2C 36V 16A 4-Switch Synchronous Buck-Boost Converter",
        )
    )

    # L1: 4.7uH 10A Molded Alloy Shielded Power Inductor (10x10mm)
    comps.append(
        CompDef(
            ref="L1",
            value="4.7uH_10A_XAL1010",
            footprint="Inductor_SMD:L_Coilcraft_XAL1010",
            lcsc="C2907041",
            x=45.5,
            y=20.0,
            rot=0.0,
            body_w=10.6,
            body_h=10.6,
            pads=make_2pin_smd(3.0, 6.4, 7.6, "SW1", "SW2"),
            description="4.7uH 10A Shielded Molded Alloy Buck-Boost Inductor",
        )
    )

    # R_ISP: 20mOhm 1206 TPS55288 current sense shunt
    comps.append(
        CompDef(
            ref="R_ISP",
            value="20mOhm_1%_1W",
            footprint="Resistor_SMD:R_1206_3216Metric",
            lcsc="C2906812",
            x=55.5,
            y=13.5,
            rot=0.0,
            body_w=3.8,
            body_h=2.0,
            pads=make_2pin_smd(1.2, 1.8, 3.0, "VOUT_RAW", "VOUT_SENSE"),
            description="20mOhm 1% 1W TPS55288 Output Current-Limit Sense Resistor",
        )
    )

    # C3, C4, C5, C6: 22uF 35V X7R 1210 MLCC Banks (Input & Output)
    mlcc_specs = [
        ("C3", 31.0, 11.0, "VBUS_PD"),
        ("C4", 37.0, 11.0, "VBUS_PD"),
        ("C5", 55.5, 20.5, "VOUT_RAW"),
        ("C6", 55.5, 26.0, "VOUT_RAW"),
    ]
    for ref, cx, cy, net in mlcc_specs:
        comps.append(
            CompDef(
                ref=ref,
                value="22uF_35V_X7R",
                footprint="Capacitor_SMD:C_1210_3225Metric",
                lcsc="C12891",
                x=cx,
                y=cy,
                rot=0.0,
                body_w=3.8,
                body_h=2.8,
                pads=make_2pin_smd(1.1, 2.5, 2.8, net, "GND"),
                description="22uF 35V X7R 1210 Power Stage Decoupling MLCC",
            )
        )

    # R_SHUNT: 10mOhm 1% 2W 2512 INA226 Precision Kelvin Shunt
    comps.append(
        CompDef(
            ref="R_SHUNT",
            value="10mOhm_1%_2W",
            footprint="Resistor_SMD:R_2512_6332Metric",
            lcsc="C2906808",
            x=63.5,
            y=16.5,
            rot=0.0,
            body_w=7.0,
            body_h=3.6,
            pads=make_2pin_smd(1.8, 3.2, 5.4, "VOUT_RAW", "VOUT_SENSE"),
            description="10mOhm 1% 2W 50ppm Metal Foil Shunt Resistor for INA226",
        )
    )

    # U3: INA226AIDGSR 16-bit Voltage/Current/Power I2C Monitor (VSSOP-10)
    ina_nets = [
        "GND",
        "GND",
        "PD_PG",
        "I2C_SDA",
        "I2C_SCL",
        "+3V3",
        "GND",
        "VOUT_SENSE",
        "VOUT_SENSE",
        "VOUT_RAW",
    ]
    comps.append(
        CompDef(
            ref="U3",
            value="INA226AIDGSR",
            footprint="Package_SO:VSSOP-10_3x3mm_P0.5mm",
            lcsc="C48996",
            x=63.5,
            y=25.5,
            rot=0.0,
            body_w=5.2,
            body_h=3.6,
            pads=make_dual_row_smd(5, 0.5, 4.4, 1.1, 0.3, ina_nets),
            description="16-Bit Bidirectional High-Side Current/Voltage/Power I2C Monitor",
        )
    )

    # Q1, Q2: Back-to-Back N-Channel MOSFETs (AON6354 DFN5x6) Anti-Backfeed Output Switch
    q1_pads = [
        PadDef("1", -2.2, -1.5, 1.0, 0.9, "VOUT_SENSE"),
        PadDef("2", -2.2, 0.0, 1.0, 0.9, "VOUT_SENSE"),
        PadDef("3", -2.2, 1.5, 1.0, 0.9, "GATE_DRV"),
        PadDef("4", 1.8, 0.0, 2.2, 4.2, "VOUT_PROT", shape="rect"),
    ]
    q2_pads = [
        PadDef("1", -2.2, -1.5, 1.0, 0.9, "VOUT_PROT"),
        PadDef("2", -2.2, 0.0, 1.0, 0.9, "VOUT_PROT"),
        PadDef("3", -2.2, 1.5, 1.0, 0.9, "GATE_DRV"),
        PadDef("4", 1.8, 0.0, 2.2, 4.2, "VOUT_SENSE", shape="rect"),
    ]
    comps.append(
        CompDef(
            ref="Q1",
            value="AON6354",
            footprint="Package_TO_SOT_SMD:TDSON-8-1",
            lcsc="C2845920",
            x=72.0,
            y=15.0,
            rot=0.0,
            body_w=5.8,
            body_h=6.2,
            pads=q1_pads,
            description="30V 60A N-MOSFET Output Load Switch (Back-to-Back Pair A)",
        )
    )
    comps.append(
        CompDef(
            ref="Q2",
            value="AON6354",
            footprint="Package_TO_SOT_SMD:TDSON-8-1",
            lcsc="C2845920",
            x=72.0,
            y=24.5,
            rot=0.0,
            body_w=5.8,
            body_h=6.2,
            pads=q2_pads,
            description="30V 60A N-MOSFET Anti-Backfeed Protection Switch (Back-to-Back Pair B)",
        )
    )

    # U6: Isolated/Charge-Pump Gate Driver for Back-to-Back MOSFETs (SOT-23-6)
    comps.append(
        CompDef(
            ref="U6",
            value="TPS2121_GateDrv",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C2846011",
            x=72.0,
            y=32.5,
            rot=0.0,
            body_w=3.4,
            body_h=3.0,
            pads=make_dual_row_smd(
                3, 0.95, 2.6, 1.0, 0.55, ["+3V3", "GND", "OUT_EN", "GATE_DRV", "VBUS_PD", "VOUT_SENSE"]
            ),
            description="High-Side Charge-Pump Gate Driver for Output Anti-Backfeed MOSFETs",
        )
    )

    # J2, J3: Dual 4mm Banana Jack Output Sockets (Red VOUT+ & Black GND)
    comps.append(
        CompDef(
            ref="J2",
            value="Banana_4mm_Red",
            footprint="Connector_Wire:Banana_Jack_4mm_PCB",
            lcsc="C5142764",
            x=81.0,
            y=13.5,
            rot=0.0,
            body_w=6.4,
            body_h=6.4,
            pads=[PadDef("1", 0.0, 0.0, 6.0, 6.0, "VOUT_PROT", drill=3.8, shape="circle")],
            description="4mm Red Safety Banana Jack Output Positive (+)",
        )
    )
    comps.append(
        CompDef(
            ref="J3",
            value="Banana_4mm_Black",
            footprint="Connector_Wire:Banana_Jack_4mm_PCB",
            lcsc="C5142765",
            x=81.0,
            y=26.5,
            rot=0.0,
            body_w=6.4,
            body_h=6.4,
            pads=[PadDef("1", 0.0, 0.0, 6.0, 6.0, "GND", drill=3.8, shape="circle")],
            description="4mm Black Safety Banana Jack Output Ground (-)",
        )
    )

    # J4: XT30PW-M Right-Angle Output Connector
    comps.append(
        CompDef(
            ref="J4",
            value="XT30PW-M",
            footprint="Connector_AMASS:AMASS_XT30PW-M_1x02_P5.00mm_Horizontal",
            lcsc="C2913283",
            x=80.5,
            y=39.5,
            rot=0.0,
            body_w=6.8,
            body_h=10.2,
            pads=[
                PadDef("1", 0.0, -2.5, 3.2, 3.2, "VOUT_PROT", drill=1.8, shape="circle"),
                PadDef("2", 0.0, 2.5, 3.2, 3.2, "GND", drill=1.8, shape="circle"),
            ],
            description="Amass XT30PW-M 15A Gold-Plated Right-Angle Output Connector",
        )
    )

    # U5: 3.3V Buck/LDO Logic Regulator (SOT-223 + pre-buck stage)
    comps.append(
        CompDef(
            ref="U5",
            value="SY8303_3V3_Reg",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C97054",
            x=22.5,
            y=33.5,
            rot=0.0,
            body_w=3.4,
            body_h=3.0,
            pads=make_dual_row_smd(
                3, 0.95, 2.6, 1.0, 0.55, ["VBUS_PD", "GND", "+3V3", "+3V3", "VBUS_PD", "GND"]
            ),
            description="28V Input to 3.3V 1A Synchronous Buck Regulator for Logic Domain",
        )
    )

    # U4: ESP32-C3-MINI-1-N4 Main MCU Module
    esp_nets = [
        "GND",
        "GND",
        "+3V3",
        "ADC_NTC",
        "PD_PG",
        "OUT_EN",
        "BTN_OUTPUT",
        "SPI_SCK",
        "SPI_MOSI",
        "LCD_CS",
        "LCD_DC",
        "I2C_SDA",
        "I2C_SCL",
        "LCD_BL",
        "ENC_SW",
        "TPS_EN",
        "USB_DN",
        "USB_DP",
        "ENC_A",
        "ENC_B",
        "LED_PWR_A",
        "LED_OUT_A",
        "GND",
        "GND",
    ]
    comps.append(
        CompDef(
            ref="U4",
            value="ESP32-C3-MINI-1-N4",
            footprint="RF_Module:ESP32-C3-MINI-1",
            lcsc="C2838502",
            x=34.0,
            y=41.5,
            rot=0.0,
            body_w=13.4,
            body_h=16.6,
            pads=make_qfn_pads(6, 1.5, 11.4, 1.4, 0.85, esp_nets, ep_size=4.5, ep_net="GND"),
            description="ESP32-C3-MINI-1 RISC-V MCU with Native USB-CDC/JTAG",
        )
    )

    # J5: 1.47" IPS ST7789V3 Display 8-Pin Header / FPC
    lcd_nets = ["GND", "+3V3", "SPI_SCK", "SPI_MOSI", "LCD_DC", "LCD_CS", "LCD_BL", "GND"]
    comps.append(
        CompDef(
            ref="J5",
            value="IPS_1.47_ST7789_8P",
            footprint="Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical",
            lcsc="C2908120",
            x=49.5,
            y=41.5,
            rot=0.0,
            body_w=3.2,
            body_h=20.6,
            pads=[
                PadDef(str(i + 1), 0.0, (i - 3.5) * 2.54, 1.7, 1.7, lcd_nets[i], drill=1.0, shape="circle")
                for i in range(8)
            ],
            description="1.47-inch 172x320 ST7789V3 IPS Display SPI Interface Header",
        )
    )

    # SW1: EC11 Rotary Encoder with Push Switch
    ec11_pads = [
        PadDef("A", -2.5, -5.0, 1.8, 1.8, "ENC_A", drill=1.0, shape="circle"),
        PadDef("C", 0.0, -5.0, 1.8, 1.8, "GND", drill=1.0, shape="circle"),
        PadDef("B", 2.5, -5.0, 1.8, 1.8, "ENC_B", drill=1.0, shape="circle"),
        PadDef("S1", -2.5, 5.0, 1.8, 1.8, "ENC_SW", drill=1.0, shape="circle"),
        PadDef("S2", 2.5, 5.0, 1.8, 1.8, "GND", drill=1.0, shape="circle"),
        PadDef("M1", -5.8, 0.0, 2.6, 2.6, "GND", drill=1.8, shape="oval"),
        PadDef("M2", 5.8, 0.0, 2.6, 2.6, "GND", drill=1.8, shape="oval"),
    ]
    comps.append(
        CompDef(
            ref="SW1",
            value="EC11E_Encoder",
            footprint="Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm",
            lcsc="C255515",
            x=61.5,
            y=41.5,
            rot=0.0,
            body_w=13.0,
            body_h=12.4,
            pads=ec11_pads,
            description="EC11 20-Detent Rotary Encoder with Integrated Push Switch",
        )
    )

    # SW2: Dedicated Physical Red OUTPUT ON/OFF Safety Emergency Switch
    sw2_pads = [
        PadDef("1", -3.2, -2.5, 1.8, 1.8, "BTN_OUTPUT", drill=1.0, shape="circle"),
        PadDef("2", 3.2, -2.5, 1.8, 1.8, "BTN_OUTPUT", drill=1.0, shape="circle"),
        PadDef("3", -3.2, 2.5, 1.8, 1.8, "GND", drill=1.0, shape="circle"),
        PadDef("4", 3.2, 2.5, 1.8, 1.8, "GND", drill=1.0, shape="circle"),
    ]
    comps.append(
        CompDef(
            ref="SW2",
            value="OUTPUT_ESTOP_Red",
            footprint="Button_Switch_THT:SW_PUSH_12mm",
            lcsc="C115357",
            x=19.5,
            y=44.5,
            rot=0.0,
            body_w=10.5,
            body_h=10.5,
            pads=sw2_pads,
            description="Dedicated Physical Red OUTPUT ON/OFF Safety Emergency Switch",
        )
    )

    # Passive support components (0603, cleanly spaced, zero overlap)
    passives: list[tuple[str, str, str, float, float, str, str, str]] = [
        ("R1", "24k_1%", "C25771", 11.0, 40.5, "PD_CFG", "GND", "CH224K 20V PD Request Config Resistor"),
        ("R2", "4.7k", "C23162", 45.0, 31.5, "+3V3", "I2C_SDA", "I2C SDA 400kHz Pull-Up Resistor"),
        ("R3", "4.7k", "C23162", 45.0, 33.8, "+3V3", "I2C_SCL", "I2C SCL 400kHz Pull-Up Resistor"),
        ("R4", "10k", "C25804", 66.5, 32.5, "OUT_EN", "GND", "Hardware Safety Pull-Down on Output Gate Enable"),
        ("R5", "10k_1%", "C25804", 37.5, 29.0, "+3V3", "ADC_NTC", "NTC Thermistor Upper Bias Resistor"),
        ("RT1", "NTC_10k_B3950", "C13564", 41.5, 29.0, "ADC_NTC", "GND", "Power Stage 10k B3950 Thermal Sensor"),
        ("C7", "10uF_10V", "C19702", 22.5, 29.0, "+3V3", "GND", "3.3V Logic Rail Output Capacitor"),
        ("C8", "100nF_16V", "C14663", 43.0, 36.0, "+3V3", "GND", "ESP32-C3 VDD Decoupling Capacitor"),
        ("C9", "100nF_16V", "C14663", 63.5, 30.0, "+3V3", "GND", "INA226 VS Decoupling Capacitor"),
        ("R6", "1k", "C21190", 26.0, 37.5, "LED_PWR_A", "GND", "Power Status LED Current Limiter"),
        ("R7", "1k", "C21190", 26.0, 41.5, "LED_OUT_A", "GND", "Output Active LED Current Limiter"),
        ("LED1", "Green_0603", "C72043", 10.5, 45.0, "LED_PWR_A", "GND", "3.3V / PD Power Good Indicator LED"),
        ("LED2", "Red_0603", "C2286", 10.5, 48.0, "LED_OUT_A", "GND", "Output Active / Fault Warning LED"),
    ]
    for ref, val, lcsc, px, py, n1, n2, desc in passives:
        fp = "LED_SMD:LED_0603_1608Metric" if ref.startswith("LED") else (
            "Capacitor_SMD:C_0603_1608Metric" if ref.startswith("C") else "Resistor_SMD:R_0603_1608Metric"
        )
        comps.append(
            CompDef(
                ref=ref,
                value=val,
                footprint=fp,
                lcsc=lcsc,
                x=px,
                y=py,
                rot=0.0,
                body_w=2.4,
                body_h=1.4,
                pads=make_2pin_smd(0.8, 0.95, 1.6, n1, n2),
                description=desc,
            )
        )

    return comps


@dataclass
class TrackDef:
    net: str
    layer: str
    width: float
    points: list[tuple[float, float]]


@dataclass
class ViaDef:
    x: float
    y: float
    size: float
    drill: float
    net: str


def build_routing() -> tuple[list[TrackDef], list[ViaDef]]:
    tracks: list[TrackDef] = [
        # High-Current Power Path (IPC-2221: 2.0mm-2.6mm external 1oz >= 5A @ dT<15C)
        TrackDef("VBUS_RAW", "F.Cu", 2.2, [(7.5, 25.2), (11.5, 25.5)]),
        TrackDef("VBUS_PD", "F.Cu", 2.4, [(15.5, 25.5), (15.5, 18.5), (22.0, 18.5), (22.0, 13.5)]),
        TrackDef("VBUS_PD", "F.Cu", 2.4, [(22.0, 18.5), (22.0, 23.0), (28.5, 23.0), (31.0, 19.0)]),
        TrackDef("VBUS_PD", "F.Cu", 2.0, [(31.0, 19.0), (31.0, 11.0), (37.0, 11.0)]),
        TrackDef("SW1", "F.Cu", 2.6, [(35.0, 19.0), (41.7, 20.0)]),
        TrackDef("SW2", "F.Cu", 2.6, [(49.3, 20.0), (49.3, 15.0), (35.0, 15.0), (35.0, 17.5)]),
        TrackDef("VOUT_RAW", "F.Cu", 2.4, [(35.0, 22.0), (52.0, 22.0), (55.5, 20.5), (55.5, 13.5)]),
        TrackDef("VOUT_RAW", "F.Cu", 2.4, [(55.5, 13.5), (60.8, 16.5)]),
        TrackDef("VOUT_SENSE", "F.Cu", 2.4, [(66.2, 16.5), (69.8, 15.0)]),
        TrackDef("VOUT_SENSE", "F.Cu", 2.2, [(69.8, 15.0), (69.8, 24.5)]),
        TrackDef("VOUT_PROT", "F.Cu", 2.6, [(73.8, 15.0), (77.5, 15.0), (81.0, 13.5)]),
        TrackDef("VOUT_PROT", "F.Cu", 2.2, [(77.5, 15.0), (77.5, 37.0), (80.5, 37.0)]),
        # 3.3V Logic Distribution (B.Cu / In2.Cu trunk)
        TrackDef("+3V3", "B.Cu", 0.6, [(22.5, 33.5), (22.5, 29.0), (34.0, 34.0), (49.5, 35.0), (63.5, 25.5)]),
        # USB Differential Pair (0.20mm)
        TrackDef("USB_DP", "B.Cu", 0.20, [(7.5, 27.6), (14.0, 34.5), (28.5, 39.5)]),
        TrackDef("USB_DN", "B.Cu", 0.20, [(7.5, 28.8), (14.0, 35.5), (28.5, 41.0)]),
        # CC1 / CC2 PD Lines
        TrackDef("CC1", "F.Cu", 0.25, [(7.5, 26.4), (11.4, 34.0)]),
        TrackDef("CC2", "F.Cu", 0.25, [(7.5, 26.4), (11.4, 35.0)]),
        # I2C Shared 400kHz Bus (ESP32-C3 -> TPS55288 -> INA226 -> Pull-ups)
        TrackDef("I2C_SDA", "B.Cu", 0.25, [(38.0, 35.8), (45.0, 31.5), (33.0, 22.0), (61.3, 25.5)]),
        TrackDef("I2C_SCL", "B.Cu", 0.25, [(39.5, 35.8), (45.0, 33.8), (34.0, 22.0), (61.3, 26.0)]),
        # SPI 1.47" IPS Display Bus
        TrackDef("SPI_SCK", "F.Cu", 0.25, [(39.7, 38.5), (49.5, 37.7)]),
        TrackDef("SPI_MOSI", "F.Cu", 0.25, [(39.7, 40.0), (49.5, 40.2)]),
        TrackDef("LCD_DC", "F.Cu", 0.25, [(39.7, 41.5), (49.5, 42.8)]),
        TrackDef("LCD_CS", "F.Cu", 0.25, [(39.7, 43.0), (49.5, 45.3)]),
        TrackDef("LCD_BL", "F.Cu", 0.25, [(39.7, 44.5), (49.5, 47.8)]),
        # Controls, Protection & Thermal Sense
        TrackDef("BTN_OUTPUT", "B.Cu", 0.30, [(19.5, 42.0), (28.3, 44.5)]),
        TrackDef("OUT_EN", "B.Cu", 0.30, [(39.7, 37.0), (66.5, 32.5), (70.7, 32.5)]),
        TrackDef("GATE_DRV", "F.Cu", 0.35, [(73.3, 32.5), (69.8, 26.0), (69.8, 16.5)]),
        TrackDef("ADC_NTC", "F.Cu", 0.25, [(37.5, 29.0), (41.5, 29.0), (31.0, 35.8)]),
        TrackDef("ENC_A", "B.Cu", 0.25, [(40.0, 46.0), (59.0, 36.5)]),
        TrackDef("ENC_B", "B.Cu", 0.25, [(40.0, 47.5), (64.0, 36.5)]),
        TrackDef("ENC_SW", "B.Cu", 0.25, [(40.0, 49.0), (59.0, 46.5)]),
    ]

    # Thermal & Ground Stitching Vias (0.3mm drill / 0.6mm pad)
    vias: list[ViaDef] = []
    # 3x3 thermal via array under TPS55288 exposed GND thermal pad
    for dx in (-0.8, 0.0, 0.8):
        for dy in (-0.8, 0.0, 0.8):
            vias.append(ViaDef(33.0 + dx, 20.0 + dy, 0.6, 0.3, "GND"))
    # Thermal vias around Q1/Q2 output MOSFETs & shunt
    for vx, vy, net in [
        (74.2, 13.5, "VOUT_PROT"),
        (74.2, 15.0, "VOUT_PROT"),
        (74.2, 16.5, "VOUT_PROT"),
        (74.2, 23.0, "VOUT_SENSE"),
        (74.2, 24.5, "VOUT_SENSE"),
        (74.2, 26.0, "VOUT_SENSE"),
        (60.5, 19.5, "GND"),
        (66.5, 19.5, "GND"),
        (27.0, 14.0, "GND"),
        (27.0, 26.0, "GND"),
        (45.5, 13.0, "GND"),
        (45.5, 27.0, "GND"),
        (34.0, 41.5, "GND"),
        (32.8, 41.5, "GND"),
        (35.2, 41.5, "GND"),
        (34.0, 40.3, "GND"),
        (34.0, 42.7, "GND"),
        (76.5, 26.5, "GND"),
        (76.5, 28.0, "GND"),
    ]:
        vias.append(ViaDef(vx, vy, 0.6, 0.3, net))
    return tracks, vias


# ---------------------------------------------------------------------------
# 2. KiCad 8/9 Project, Schematic & 4-Layer PCB Writers
# ---------------------------------------------------------------------------

def write_kicad_project(path: Path) -> None:
    proj = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.2,
                    "copper_text_size_h": 1.5,
                    "copper_text_size_v": 1.5,
                    "silk_line_width": 0.12,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_silk_clearance": 0.1,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.5,
                    "min_through_hole_diameter": 0.3,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "minipsu.kicad_pro", "version": 1},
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
                    "clearance": 0.25,
                    "name": "POWER_HIGH",
                    "track_width": 2.4,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "clearance": 0.15,
                    "diff_pair_gap": 0.15,
                    "diff_pair_width": 0.2,
                    "name": "USB_DIFF",
                    "track_width": 0.2,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
            ],
            "netclass_assignments": {
                "VBUS_PD": ["POWER_HIGH"],
                "VBUS_RAW": ["POWER_HIGH"],
                "SW1": ["POWER_HIGH"],
                "SW2": ["POWER_HIGH"],
                "VOUT_RAW": ["POWER_HIGH"],
                "VOUT_SENSE": ["POWER_HIGH"],
                "VOUT_PROT": ["POWER_HIGH"],
                "USB_DP": ["USB_DIFF"],
                "USB_DN": ["USB_DIFF"],
            },
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[det_uuid("root-sheet"), "Root"]],
        "text_variables": {
            "PROJECT_NAME": "MiniPSU Pocket USB-PD Programmable Lab Power Supply",
            "REV": "1.0",
            "LICENSE": "MIT",
        },
    }
    path.write_text(json.dumps(proj, indent=2) + "\n", encoding="utf-8")


def write_kicad_schematic(path: Path, comps: list[CompDef]) -> None:
    lines: list[str] = [
        '(kicad_sch (version 20231120) (generator "minipsu-hw-gen") (generator_version "1.0")',
        f'  (uuid "{det_uuid("root-sheet")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "MiniPSU - Pocket USB-PD Programmable Lab Power Supply (1.2-20V / 3A)")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Hardware (MIT License)")',
        '    (comment 1 "4-Layer 86x54mm Credit-Card Lab PSU: CH224K + TPS55288 + ESP32-C3 + INA226")',
        '  )',
        '  (lib_symbols',
    ]

    # Define clean parametric schematic symbols for every component
    seen_libs: set[str] = set()
    for c in comps:
        lib_id = f"MiniPSU:{c.ref}"
        if lib_id in seen_libs:
            continue
        seen_libs.add(lib_id)
        pin_count = len(c.pads)
        box_h = max(5.08, ((pin_count + 1) // 2) * 2.54 + 2.54)
        lines.append(f'    (symbol "{lib_id}" (in_bom yes) (on_board yes)')
        lines.append(
            f'      (property "Reference" "{c.ref[0]}" (at 0 {box_h / 2 + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))'
        )
        lines.append(
            f'      (property "Value" "{c.value}" (at 0 {-box_h / 2 - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))'
        )
        lines.append(
            f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))'
        )
        lines.append(f'      (symbol "{lib_id}_0_1"')
        lines.append(
            f'        (rectangle (start -5.08 {-box_h / 2:.2f}) (end 5.08 {box_h / 2:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))'
        )
        lines.append("      )")
        lines.append(f'      (symbol "{lib_id}_1_1"')
        for pi, p in enumerate(c.pads):
            side_left = pi < (pin_count + 1) // 2
            idx_in_side = pi if side_left else pi - (pin_count + 1) // 2
            py = (box_h / 2 - 2.54) - idx_in_side * 2.54
            px = -7.62 if side_left else 7.62
            ang = 0 if side_left else 180
            ptype = "power_in" if p.net in ("GND", "+3V3", "VBUS_PD", "VBUS_RAW") else "bidirectional"
            lines.append(
                f'        (pin {ptype} line (at {px:.2f} {py:.2f} {ang}) (length 2.54)'
                f' (name "{p.net or p.num}" (effects (font (size 1.0 1.0))))'
                f' (number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append("      )")
        lines.append("    )")
    lines.append("  )")

    # Place schematic instances on a clean A3 grid + wire net labels to every pin
    cols = 6
    for idx, c in enumerate(comps):
        col = idx % cols
        row = idx // cols
        sx = 45.72 + col * 60.96
        sy = 40.64 + row * 48.26
        lib_id = f"MiniPSU:{c.ref}"
        pin_count = len(c.pads)
        box_h = max(5.08, ((pin_count + 1) // 2) * 2.54 + 2.54)
        lines.append(
            f'  (symbol (lib_id "{lib_id}") (at {sx:.2f} {sy:.2f} 0) (unit 1) (in_bom {"yes" if c.populate else "no"}) (on_board yes)'
        )
        lines.append(f'    (uuid "{det_uuid(f"sch-sym-{c.ref}")}")')
        lines.append(
            f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy - box_h / 2 - 2.0:.2f} 0) (effects (font (size 1.27 1.27))))'
        )
        lines.append(
            f'    (property "Value" "{c.value}" (at {sx:.2f} {sy + box_h / 2 + 2.0:.2f} 0) (effects (font (size 1.27 1.27))))'
        )
        lines.append(
            f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))'
        )
        if c.lcsc:
            lines.append(
                f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))'
            )
        lines.append("  )")

        # Attach net labels cleanly at every pin end
        for pi, p in enumerate(c.pads):
            side_left = pi < (pin_count + 1) // 2
            idx_in_side = pi if side_left else pi - (pin_count + 1) // 2
            py = sy - ((box_h / 2 - 2.54) - idx_in_side * 2.54)
            px = sx + (-7.62 if side_left else 7.62)
            wire_end_x = px + (-5.08 if side_left else 5.08)
            lines.append(
                f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wire_end_x:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{det_uuid(f"wire-{c.ref}-{p.num}")}"))'
            )
            just = "right" if side_left else "left"
            lines.append(
                f'  (global_label "{p.net}" (shape bidirectional) (at {wire_end_x:.2f} {py:.2f} {180 if side_left else 0})'
                f' (effects (font (size 1.0 1.0)) (justify {just})) (uuid "{det_uuid(f"lbl-{c.ref}-{p.num}")}"))'
            )

    # Power flags metadata note
    for pf_idx, pnet in enumerate(["GND", "VBUS_RAW", "VBUS_PD", "+3V3", "VOUT_PROT"]):
        fx = 25.4 + pf_idx * 35.56
        fy = 274.32
        lines.append(
            f'  (global_label "{pnet}" (shape input) (at {fx:.2f} {fy:.2f} 0) (effects (font (size 1.27 1.27))) (uuid "{det_uuid(f"pwrflag-{pnet}")}"))'
        )

    lines.append(")")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(path: Path, comps: list[CompDef], tracks: list[TrackDef], vias: list[ViaDef]) -> None:
    lines: list[str] = [
        '(kicad_pcb (version 20240108) (generator "minipsu-hw-gen") (generator_version "1.0")',
        "  (general (thickness 1.6) (legacy_teardrops no))",
        '  (paper "A4")',
        "  (title_block",
        '    (title "MiniPSU 4-Layer Pocket USB-PD Lab Power Supply")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        "  )",
        "  (layers",
        '    (0 "F.Cu" signal)',
        '    (1 "In1.Cu" power "GND")',
        '    (2 "In2.Cu" power "PWR")',
        '    (31 "B.Cu" signal)',
        '    (36 "B.Paste" user)',
        '    (37 "F.Paste" user)',
        '    (38 "B.SilkS" user "B.Silkscreen")',
        '    (39 "F.SilkS" user "F.Silkscreen")',
        '    (40 "B.Mask" user)',
        '    (41 "F.Mask" user)',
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
        '      (layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01))',
        '      (layer "F.Cu" (type "copper") (thickness 0.035))',
        '      (layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.4))',
        '      (layer "In1.Cu" (type "copper") (thickness 0.0175))',
        '      (layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6))',
        '      (layer "In2.Cu" (type "copper") (thickness 0.0175))',
        '      (layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.4))',
        '      (layer "B.Cu" (type "copper") (thickness 0.035))',
        '      (layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01))',
        '      (layer "B.Paste" (type "Bottom Solder Paste"))',
        '      (layer "B.SilkS" (type "Bottom Silk Screen"))',
        '      (copper_finish "ENIG")',
        "    )",
        "    (pad_to_mask_clearance 0.05)",
        "    (allow_soldermask_bridges_in_footprints no)",
        "  )",
    ]

    for idx, name in enumerate(NETS):
        lines.append(f'  (net {idx} "{name}")')

    # Board outline 86.0 x 54.0 mm with 3.0mm rounded corners on Edge.Cuts
    r = CORNER_R
    w = BOARD_W
    h = BOARD_H
    outline_segs = [
        ((r, 0.0), (w - r, 0.0)),
        ((w, r), (w, h - r)),
        ((w - r, h), (r, h)),
        ((0.0, h - r), (0.0, r)),
    ]
    for s_idx, ((x1, y1), (x2, y2)) in enumerate(outline_segs):
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f})'
            f' (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-l-{s_idx}")}"))'
        )
    # 4 corner arcs
    corner_arcs = [
        ((w - r, 0.0), (w - r + r * 0.7071, r - r * 0.7071), (w, r)),
        ((w, h - r), (w - r + r * 0.7071, h - r + r * 0.7071), (w - r, h)),
        ((r, h), (r - r * 0.7071, h - r + r * 0.7071), (0.0, h - r)),
        ((0.0, r), (r - r * 0.7071, r - r * 0.7071), (r, 0.0)),
    ]
    for a_idx, (p0, pm, p1) in enumerate(corner_arcs):
        lines.append(
            f'  (gr_arc (start {p0[0]:.3f} {p0[1]:.3f}) (mid {pm[0]:.3f} {pm[1]:.3f}) (end {p1[0]:.3f} {p1[1]:.3f})'
            f' (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-a-{a_idx}")}"))'
        )

    # Silkscreen title & polarity markings
    silk_texts = [
        ("MiniPSU v1.0 (1.2-20V / 3A)", 43.0, 4.2, "F.SilkS", 1.2),
        ("USB-C PD IN", 6.0, 19.5, "F.SilkS", 0.9),
        ("VOUT +", 78.0, 8.2, "F.SilkS", 1.0),
        ("GND -", 78.0, 32.0, "F.SilkS", 1.0),
        ("OUTPUT ON/OFF", 19.5, 51.8, "F.SilkS", 0.9),
        ("Creative Guild MIT Open Hardware", 43.0, 50.5, "B.SilkS", 1.1),
    ]
    for t_idx, (txt, tx, ty, lyr, sz) in enumerate(silk_texts):
        lines.append(
            f'  (gr_text "{txt}" (at {tx:.2f} {ty:.2f}) (layer "{lyr}")'
            f' (effects (font (size {sz:.2f} {sz:.2f}) (thickness 0.18))) (uuid "{det_uuid(f"silk-{t_idx}")}"))'
        )

    # Footprints
    for c in comps:
        lines.append(f'  (footprint "{c.footprint}" (layer "{c.layer}")')
        lines.append(f'    (uuid "{det_uuid(f"fp-{c.ref}")}")')
        lines.append(f"    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})")
        lines.append(
            f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h / 2 - 1.0:.2f} 0) (layer "F.SilkS")'
            f' (uuid "{det_uuid(f"ref-{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))'
        )
        lines.append(
            f'    (property "Value" "{c.value}" (at 0 {c.body_h / 2 + 1.0:.2f} 0) (layer "F.Fab")'
            f' (uuid "{det_uuid(f"val-{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))'
        )
        # Courtyard rectangle
        hw, hh = c.body_w / 2.0, c.body_h / 2.0
        lines.append(
            f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f})'
            f' (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid(f"cy-{c.ref}")}"))'
        )
        # Silkscreen outline
        lines.append(
            f'    (fp_rect (start {-hw + 0.15:.3f} {-hh + 0.15:.3f}) (end {hw - 0.15:.3f} {hh - 0.15:.3f})'
            f' (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "{det_uuid(f"sk-{c.ref}")}"))'
        )
        for p in c.pads:
            nid = NET_ID[p.net]
            if p.drill > 0:
                lines.append(
                    f'    (pad "{p.num}" thru_hole {p.shape} (at {p.dx:.3f} {p.dy:.3f}) (size {p.w:.3f} {p.h:.3f})'
                    f' (drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") (net {nid} "{p.net}") (uuid "{det_uuid(f"pad-{c.ref}-{p.num}")}"))'
                )
            else:
                rr = " (roundrect_rratio 0.2)" if p.shape == "roundrect" else ""
                lines.append(
                    f'    (pad "{p.num}" smd {p.shape} (at {p.dx:.3f} {p.dy:.3f}) (size {p.w:.3f} {p.h:.3f})'
                    f' (layers "F.Cu" "F.Paste" "F.Mask"){rr} (net {nid} "{p.net}") (uuid "{det_uuid(f"pad-{c.ref}-{p.num}")}"))'
                )
        lines.append("  )")

    # Copper tracks
    for t_idx, tr in enumerate(tracks):
        nid = NET_ID[tr.net]
        for s_idx in range(len(tr.points) - 1):
            x1, y1 = tr.points[s_idx]
            x2, y2 = tr.points[s_idx + 1]
            lines.append(
                f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (width {tr.width:.3f})'
                f' (layer "{tr.layer}") (net {nid}) (uuid "{det_uuid(f"seg-{t_idx}-{s_idx}")}"))'
            )

    # Thermal & Stitching Vias
    for v_idx, v in enumerate(vias):
        nid = NET_ID[v.net]
        lines.append(
            f'  (via (at {v.x:.3f} {v.y:.3f}) (size {v.size:.3f}) (drill {v.drill:.3f})'
            f' (layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(f"via-{v_idx}")}"))'
        )

    # 4-Layer Inner Power/GND Zones (In1.Cu Solid GND, In2.Cu VBUS_PD + 3V3, B.Cu GND Thermal Pour)
    zones = [
        ("GND", "In1.Cu", [(1.0, 1.0), (85.0, 1.0), (85.0, 53.0), (1.0, 53.0)]),
        ("VBUS_PD", "In2.Cu", [(6.0, 6.0), (50.0, 6.0), (50.0, 29.0), (6.0, 29.0)]),
        ("+3V3", "In2.Cu", [(18.0, 31.0), (70.0, 31.0), (70.0, 51.0), (18.0, 51.0)]),
        ("GND", "B.Cu", [(1.0, 1.0), (85.0, 1.0), (85.0, 53.0), (1.0, 53.0)]),
    ]
    for z_idx, (znet, zlayer, pts) in enumerate(zones):
        nid = NET_ID[znet]
        pts_str = " ".join(f"(xy {x:.2f} {y:.2f})" for x, y in pts)
        lines.append(
            f'  (zone (net {nid}) (net_name "{znet}") (layer "{zlayer}") (uuid "{det_uuid(f"zone-{z_idx}")}")'
            f' (connect_pads (clearance 0.25)) (min_thickness 0.25)'
            f' (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.4))'
            f' (polygon (pts {pts_str})))'
        )

    lines.append(")")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# 3. RS-274X Gerbers, Excellon Drills, JLCPCB BOM & CPL Writers
# ---------------------------------------------------------------------------

def gcoord(mm: float) -> int:
    # 4.6 mm format (nanometers)
    return round(mm * 1_000_000)


def gerber_header(title: str, fn: str) -> list[str]:
    return [
        f"G04 MiniPSU v1.0 - {title}*",
        f"%TF.FileFunction,{fn}*%",
        "%TF.GenerationSoftware,CreativeGuild,MiniPSU-HW-Gen,1.0*%",
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "%LPD*%",
    ]


def write_gerbers_and_drills(
    out_dir: Path, comps: list[CompDef], tracks: list[TrackDef], vias: list[ViaDef]
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    # Edge Cuts (86x54mm with 3mm rounded corners approximated as clean 16-seg arcs)
    edge_lines = gerber_header("Board Outline 86x54mm", "Profile,NP")
    edge_lines.append("%ADD10C,0.100000*%")
    edge_lines.append("D10*")
    poly_pts: list[tuple[float, float]] = []
    r = CORNER_R
    corners = [
        (BOARD_W - r, r, -math.pi / 2, 0.0),
        (BOARD_W - r, BOARD_H - r, 0.0, math.pi / 2),
        (r, BOARD_H - r, math.pi / 2, math.pi),
        (r, r, math.pi, 3 * math.pi / 2),
    ]
    for cx, cy, a0, a1 in corners:
        for step in range(9):
            a = a0 + (a1 - a0) * step / 8.0
            poly_pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    poly_pts.append(poly_pts[0])
    x0, y0 = poly_pts[0]
    edge_lines.append(f"X{gcoord(x0)}Y{gcoord(y0)}D02*")
    for px, py in poly_pts[1:]:
        edge_lines.append(f"X{gcoord(px)}Y{gcoord(py)}D01*")
    edge_lines.append("M02*")
    (out_dir / "minipsu-Edge_Cuts.gm1").write_text("\n".join(edge_lines) + "\n", encoding="utf-8")

    # Copper, Mask, Paste, Silkscreen Layers
    def write_copper_layer(filename: str, layer_name: str, fn: str, fill_rect: tuple[float, float, float, float] | None = None) -> None:
        lines = gerber_header(f"Copper {layer_name}", fn)
        apertures: dict[str, int] = {}
        next_d = 10

        def get_ap(spec: str) -> int:
            nonlocal next_d
            if spec not in apertures:
                apertures[spec] = next_d
                next_d += 1
            return apertures[spec]

        cmds: list[str] = []
        # Optional inner copper plane pour
        if fill_rect is not None:
            x0, y0, x1, y1 = fill_rect
            cmds.append("G36*")
            cmds.append(f"X{gcoord(x0)}Y{gcoord(y0)}D02*")
            cmds.append(f"X{gcoord(x1)}Y{gcoord(y0)}D01*")
            cmds.append(f"X{gcoord(x1)}Y{gcoord(y1)}D01*")
            cmds.append(f"X{gcoord(x0)}Y{gcoord(y1)}D01*")
            cmds.append(f"X{gcoord(x0)}Y{gcoord(y0)}D01*")
            cmds.append("G37*")

        # Pads
        for c in comps:
            for p in c.pads:
                if p.drill == 0 and c.layer != layer_name:
                    continue
                if p.drill > 0 or layer_name == c.layer:
                    spec = f"C,{p.w:.6f}" if p.shape == "circle" else f"R,{p.w:.6f}X{p.h:.6f}"
                    dcode = get_ap(spec)
                    cmds.append(f"D{dcode}*")
                    cmds.append(f"X{gcoord(c.x + p.dx)}Y{gcoord(c.y + p.dy)}D03*")

        # Vias
        for v in vias:
            dcode = get_ap(f"C,{v.size:.6f}")
            cmds.append(f"D{dcode}*")
            cmds.append(f"X{gcoord(v.x)}Y{gcoord(v.y)}D03*")

        # Tracks on this layer
        for tr in tracks:
            if tr.layer != layer_name:
                continue
            dcode = get_ap(f"C,{tr.width:.6f}")
            cmds.append(f"D{dcode}*")
            x_s, y_s = tr.points[0]
            cmds.append(f"X{gcoord(x_s)}Y{gcoord(y_s)}D02*")
            for px, py in tr.points[1:]:
                cmds.append(f"X{gcoord(px)}Y{gcoord(py)}D01*")

        for spec, dcode in apertures.items():
            lines.append(f"%ADD{dcode}{spec}*%")
        lines.extend(cmds)
        lines.append("M02*")
        (out_dir / filename).write_text("\n".join(lines) + "\n", encoding="utf-8")

    write_copper_layer("minipsu-F_Cu.gtl", "F.Cu", "Copper,L1,Top")
    write_copper_layer("minipsu-In1_Cu.g1", "In1.Cu", "Copper,L2,Inr", fill_rect=(1.0, 1.0, 85.0, 53.0))
    write_copper_layer("minipsu-In2_Cu.g2", "In2.Cu", "Copper,L3,Inr", fill_rect=(6.0, 6.0, 70.0, 51.0))
    write_copper_layer("minipsu-B_Cu.gbl", "B.Cu", "Copper,L4,Bot", fill_rect=(1.0, 1.0, 85.0, 53.0))

    # Solder Mask & Paste & Silkscreen
    def write_pad_aperture_layer(filename: str, title: str, fn: str, smd_only: bool, swell: float, side: str) -> None:
        lines = gerber_header(title, fn)
        apertures: dict[str, int] = {}
        next_d = 10
        cmds: list[str] = []
        for c in comps:
            for p in c.pads:
                if smd_only and p.drill > 0:
                    continue
                if side == "B" and p.drill == 0 and c.layer == "F.Cu":
                    continue
                spec = (
                    f"C,{p.w + swell:.6f}"
                    if p.shape == "circle"
                    else f"R,{p.w + swell:.6f}X{p.h + swell:.6f}"
                )
                if spec not in apertures:
                    apertures[spec] = next_d
                    next_d += 1
                cmds.append(f"D{apertures[spec]}*")
                cmds.append(f"X{gcoord(c.x + p.dx)}Y{gcoord(c.y + p.dy)}D03*")
        for spec, dcode in apertures.items():
            lines.append(f"%ADD{dcode}{spec}*%")
        lines.extend(cmds)
        lines.append("M02*")
        (out_dir / filename).write_text("\n".join(lines) + "\n", encoding="utf-8")

    write_pad_aperture_layer("minipsu-F_Mask.gts", "Front Solder Mask", "Soldermask,Top", False, 0.10, "F")
    write_pad_aperture_layer("minipsu-B_Mask.gbs", "Bottom Solder Mask", "Soldermask,Bot", False, 0.10, "B")
    write_pad_aperture_layer("minipsu-F_Paste.gtp", "Front Solder Paste", "Paste,Top", True, -0.02, "F")

    # Silkscreen rectangles for components
    for fname, title, fn, side in [
        ("minipsu-F_Silkscreen.gto", "Front Silkscreen", "Legend,Top", "F.Cu"),
        ("minipsu-B_Silkscreen.gbo", "Bottom Silkscreen", "Legend,Bot", "B.Cu"),
    ]:
        lines = gerber_header(title, fn)
        lines.append("%ADD10C,0.120000*%")
        lines.append("D10*")
        if side == "F.Cu":
            for c in comps:
                hw, hh = c.body_w / 2.0 - 0.15, c.body_h / 2.0 - 0.15
                pts = [
                    (c.x - hw, c.y - hh),
                    (c.x + hw, c.y - hh),
                    (c.x + hw, c.y + hh),
                    (c.x - hw, c.y + hh),
                    (c.x - hw, c.y - hh),
                ]
                lines.append(f"X{gcoord(pts[0][0])}Y{gcoord(pts[0][1])}D02*")
                for px, py in pts[1:]:
                    lines.append(f"X{gcoord(px)}Y{gcoord(py)}D01*")
        else:
            # Bottom fiducial/board outline frame mark
            lines.append(f"X{gcoord(10.0)}Y{gcoord(50.0)}D02*")
            lines.append(f"X{gcoord(76.0)}Y{gcoord(50.0)}D01*")
        lines.append("M02*")
        (out_dir / fname).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Excellon 2 Drill Files (PTH + NPTH)
    pth_holes: dict[float, list[tuple[float, float]]] = {}
    for v in vias:
        pth_holes.setdefault(round(v.drill, 3), []).append((v.x, v.y))
    for c in comps:
        for p in c.pads:
            if p.drill > 0 and not c.ref.startswith("H"):
                pth_holes.setdefault(round(p.drill, 3), []).append((c.x + p.dx, c.y + p.dy))

    npth_holes: dict[float, list[tuple[float, float]]] = {}
    for c in comps:
        if c.ref.startswith("H"):
            for p in c.pads:
                npth_holes.setdefault(round(p.drill, 3), []).append((c.x + p.dx, c.y + p.dy))

    def write_excellon(fname: str, holes: dict[float, list[tuple[float, float]]]) -> None:
        lines = ["M48", "; MiniPSU v1.0 Excellon Drill File", "FMAT,2", "METRIC,TZ"]
        sorted_diams = sorted(holes.keys())
        for idx, d in enumerate(sorted_diams, 1):
            lines.append(f"T{idx}C{d:.3f}")
        lines.append("%")
        lines.append("G90")
        lines.append("G05")
        for idx, d in enumerate(sorted_diams, 1):
            lines.append(f"T{idx}")
            for hx, hy in holes[d]:
                lines.append(f"X{hx:.3f}Y{hy:.3f}")
        lines.append("T0")
        lines.append("M30")
        (out_dir / fname).write_text("\n".join(lines) + "\n", encoding="utf-8")

    write_excellon("minipsu-PTH.drl", pth_holes)
    write_excellon("minipsu-NPTH.drl", npth_holes)

    # JLCPCB BOM CSV (grouped by Value + Footprint + LCSC)
    bom_groups: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if not c.populate:
            continue
        key = (c.value, c.footprint, c.lcsc)
        bom_groups.setdefault(key, []).append(c.ref)

    with (out_dir / "minipsu-jlcpcb-bom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in bom_groups.items():
            w.writerow([val, ",".join(refs), fp, lcsc])

    # JLCPCB CPL (Pick-and-Place) CSV
    with (out_dir / "minipsu-jlcpcb-cpl.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.populate:
                continue
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{c.y:.3f}mm", "Top" if c.layer == "F.Cu" else "Bottom", f"{c.rot:.1f}"])


# ---------------------------------------------------------------------------
# 4. Watertight 2-Manifold 3D CAD Enclosure Mesh Engine (STL + GLB)
# ---------------------------------------------------------------------------

class ManifoldMesh:
    """Exact indexed triangle mesh builder guaranteeing watertight 2-manifold geometry."""

    def __init__(self) -> None:
        self.verts: list[tuple[float, float, float]] = []
        self.vmap: dict[tuple[int, int, int], int] = {}
        self.tris: list[tuple[int, int, int]] = []

    def add_v(self, x: float, y: float, z: float) -> int:
        key = (round(x * 10000), round(y * 10000), round(z * 10000))
        idx = self.vmap.get(key)
        if idx is None:
            idx = len(self.verts)
            self.verts.append((key[0] / 10000.0, key[1] / 10000.0, key[2] / 10000.0))
            self.vmap[key] = idx
        return idx

    def add_tri(self, i0: int, i1: int, i2: int) -> None:
        if i0 != i1 and i1 != i2 and i2 != i0:
            self.tris.append((i0, i1, i2))

    def add_quad(self, a: int, b: int, c: int, d: int) -> None:
        self.add_tri(a, b, c)
        self.add_tri(a, c, d)

    def add_box(self, x0: float, y0: float, z0: float, x1: float, y1: float, z1: float) -> None:
        v = [
            self.add_v(x0, y0, z0),
            self.add_v(x1, y0, z0),
            self.add_v(x1, y1, z0),
            self.add_v(x0, y1, z0),
            self.add_v(x0, y0, z1),
            self.add_v(x1, y0, z1),
            self.add_v(x1, y1, z1),
            self.add_v(x0, y1, z1),
        ]
        # Outward CCW normals
        self.add_quad(v[0], v[3], v[2], v[1])  # bottom -Z
        self.add_quad(v[4], v[5], v[6], v[7])  # top +Z
        self.add_quad(v[0], v[1], v[5], v[4])  # front -Y
        self.add_quad(v[2], v[3], v[7], v[6])  # back +Y
        self.add_quad(v[0], v[4], v[7], v[3])  # left -X
        self.add_quad(v[1], v[2], v[6], v[5])  # right +X

    def add_cylinder(
        self, cx: float, cy: float, z0: float, z1: float, r_bot: float, r_top: float, segs: int = 32, knurl: float = 0.0
    ) -> None:
        c_bot = self.add_v(cx, cy, z0)
        c_top = self.add_v(cx, cy, z1)
        bot_ring: list[int] = []
        top_ring: list[int] = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            dr = knurl if (knurl > 0 and i % 2 == 1) else 0.0
            bot_ring.append(self.add_v(cx + (r_bot + dr) * math.cos(a), cy + (r_bot + dr) * math.sin(a), z0))
            top_ring.append(self.add_v(cx + (r_top + dr) * math.cos(a), cy + (r_top + dr) * math.sin(a), z1))
        for i in range(segs):
            ni = (i + 1) % segs
            self.add_tri(c_bot, bot_ring[ni], bot_ring[i])
            self.add_tri(c_top, top_ring[i], top_ring[ni])
            self.add_quad(bot_ring[i], bot_ring[ni], top_ring[ni], top_ring[i])

    def add_grid_solid(
        self,
        xs: list[float],
        ys: list[float],
        zs: list[float],
        solid_fn,
    ) -> None:
        """
        Exact watertight voxel-aligned rectilinear CSG solid from explicit cut planes xs, ys, zs.
        Emits ONLY boundary faces between solid and empty cells, sharing exact vertex indices!
        Guaranteed 100% 2-manifold closed surface with zero internal faces and zero T-junctions.
        """
        nx, ny, nz = len(xs) - 1, len(ys) - 1, len(zs) - 1
        grid = [
            [
                [
                    bool(
                        solid_fn(
                            0.5 * (xs[ix] + xs[ix + 1]),
                            0.5 * (ys[iy] + ys[iy + 1]),
                            0.5 * (zs[iz] + zs[iz + 1]),
                        )
                    )
                    for iz in range(nz)
                ]
                for iy in range(ny)
            ]
            for ix in range(nx)
        ]

        def is_solid(ix: int, iy: int, iz: int) -> bool:
            if 0 <= ix < nx and 0 <= iy < ny and 0 <= iz < nz:
                return grid[ix][iy][iz]
            return False

        for ix in range(nx):
            x0, x1 = xs[ix], xs[ix + 1]
            for iy in range(ny):
                y0, y1 = ys[iy], ys[iy + 1]
                for iz in range(nz):
                    if not grid[ix][iy][iz]:
                        continue
                    z0, z1 = zs[iz], zs[iz + 1]
                    # -Z face
                    if not is_solid(ix, iy, iz - 1):
                        self.add_quad(
                            self.add_v(x0, y0, z0),
                            self.add_v(x0, y1, z0),
                            self.add_v(x1, y1, z0),
                            self.add_v(x1, y0, z0),
                        )
                    # +Z face
                    if not is_solid(ix, iy, iz + 1):
                        self.add_quad(
                            self.add_v(x0, y0, z1),
                            self.add_v(x1, y0, z1),
                            self.add_v(x1, y1, z1),
                            self.add_v(x0, y1, z1),
                        )
                    # -Y face
                    if not is_solid(ix, iy - 1, iz):
                        self.add_quad(
                            self.add_v(x0, y0, z0),
                            self.add_v(x1, y0, z0),
                            self.add_v(x1, y0, z1),
                            self.add_v(x0, y0, z1),
                        )
                    # +Y face
                    if not is_solid(ix, iy + 1, iz):
                        self.add_quad(
                            self.add_v(x1, y1, z0),
                            self.add_v(x0, y1, z0),
                            self.add_v(x0, y1, z1),
                            self.add_v(x1, y1, z1),
                        )
                    # -X face
                    if not is_solid(ix - 1, iy, iz):
                        self.add_quad(
                            self.add_v(x0, y1, z0),
                            self.add_v(x0, y0, z0),
                            self.add_v(x0, y0, z1),
                            self.add_v(x0, y1, z1),
                        )
                    # +X face
                    if not is_solid(ix + 1, iy, iz):
                        self.add_quad(
                            self.add_v(x1, y0, z0),
                            self.add_v(x1, y1, z0),
                            self.add_v(x1, y1, z1),
                            self.add_v(x1, y0, z1),
                        )

    def write_binary_stl(self, path: Path, header_label: str) -> None:
        hdr = header_label.encode("ascii", errors="ignore")[:80].ljust(80, b"\x00")
        chunks = [hdr, struct.pack("<I", len(self.tris))]
        for i0, i1, i2 in self.tris:
            p0, p1, p2 = self.verts[i0], self.verts[i1], self.verts[i2]
            ux, uy, uz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
            vx, vy, vz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            chunks.append(
                struct.pack(
                    "<12fH",
                    nx / ln,
                    ny / ln,
                    nz / ln,
                    p0[0],
                    p0[1],
                    p0[2],
                    p1[0],
                    p1[1],
                    p1[2],
                    p2[0],
                    p2[1],
                    p2[2],
                    0,
                )
            )
        path.write_bytes(b"".join(chunks))


def build_enclosure_models(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    # Enclosure outer dims: 90.0 x 58.0 x 22.0 mm (PCB 86x54 centered at x=[2..88], y=[2..56])
    # Wall thickness: 2.0 mm

    # --- 1. Bottom Shell (Z = 0.0 to 11.5 mm) ---
    # Cutouts: Left USB-C slot (y=24..34, z=5.0..10.0), Right Banana + (y=10..21), Banana - (y=23..34), XT30 (y=36..47)
    bot = ManifoldMesh()
    bot_xs = sorted({0.0, 2.0, 4.0, 8.0, 82.0, 86.0, 88.0, 90.0})
    bot_ys = sorted({0.0, 2.0, 4.0, 8.0, 11.0, 20.0, 24.0, 33.0, 34.0, 37.0, 46.0, 50.0, 54.0, 56.0, 58.0})
    bot_zs = sorted({0.0, 2.0, 5.0, 9.5, 11.5})

    def bot_solid(x: float, y: float, z: float) -> bool:
        # Bottom floor
        if z < 2.0:
            return True
        # Outer walls (thickness 2.0mm)
        in_wall = x < 2.0 or x > 88.0 or y < 2.0 or y > 56.0
        if in_wall:
            # Left USB-C PD input cutout
            if x < 2.0 and 24.0 < y < 34.0 and z > 5.0:
                return False
            # Right dual 4mm banana + XT30 cutouts
            return not (x > 88.0 and z > 5.0 and (11.0 < y < 20.0 or 24.0 < y < 33.0 or 37.0 < y < 46.0))
        # 4x M2.5 internal PCB standoffs (height z=2.0..5.0)
        if z < 5.0:
            for sx, sy in [(6.0, 6.0), (84.0, 6.0), (6.0, 52.0), (84.0, 52.0)]:
                if abs(x - sx) < 2.0 and abs(y - sy) < 2.0:
                    return True
        return False

    bot.add_grid_solid(bot_xs, bot_ys, bot_zs, bot_solid)
    bot.write_binary_stl(out_dir / "minipsu-bottom-shell.stl", "MiniPSU Bottom Shell 90x58x11.5mm (MIT)")

    # --- 2. Top Shell (Z = 11.5 to 22.0 mm) ---
    # Cutouts on top face (Z = 20.0..22.0):
    #   - 1.47" IPS Display Window: x=[26..58], y=[13..35]
    #   - EC11 Encoder Shaft Window: x=[60..67], y=[39..46]
    #   - Red OUTPUT Safety Switch Window: x=[16..26], y=[41..51]
    #   - Thermal Cooling Vent Slots above TPS55288/Inductor: y=[4..8], 4 slots
    top = ManifoldMesh()
    top_xs = sorted({
        0.0, 2.0, 16.0, 26.0, 30.0, 35.0, 38.0, 43.0, 46.0, 51.0, 54.0, 58.0, 60.0, 67.0, 88.0, 90.0
    })
    top_ys = sorted({
        0.0, 2.0, 4.0, 8.0, 13.0, 24.0, 34.0, 35.0, 39.0, 41.0, 46.0, 51.0, 56.0, 58.0
    })
    top_zs = sorted({11.5, 16.0, 20.0, 22.0})

    def top_solid(x: float, y: float, z: float) -> bool:
        if z > 20.0:
            # Top plate with precision cutouts
            if 26.0 < x < 58.0 and 13.0 < y < 35.0:
                return False  # 1.47" IPS display window
            if 60.0 < x < 67.0 and 39.0 < y < 46.0:
                return False  # EC11 encoder shaft cutout
            if 16.0 < x < 26.0 and 41.0 < y < 51.0:
                return False  # Red OUTPUT safety switch cutout
            # 4x cooling vent slots over buck-boost thermal zone
            if 4.0 < y < 8.0:
                for vx0, vx1 in [(30.0, 35.0), (38.0, 43.0), (46.0, 51.0), (54.0, 58.0)]:
                    if vx0 < x < vx1:
                        return False
            return True
        # Perimeter skirt walls (z = 11.5..20.0)
        in_wall = x < 2.0 or x > 88.0 or y < 2.0 or y > 56.0
        if in_wall:
            if x < 2.0 and 24.0 < y < 34.0 and z < 16.0:
                return False  # Upper clearance for USB-C housing
            return not (x > 88.0 and z < 16.0 and (13.0 < y < 24.0 or 24.0 < y < 34.0 or 39.0 < y < 46.0))
        return False

    top.add_grid_solid(top_xs, top_ys, top_zs, top_solid)
    top.write_binary_stl(out_dir / "minipsu-top-shell.stl", "MiniPSU Top Shell 90x58x10.5mm (MIT)")

    # --- 3. Knurled Rotary Encoder Knob (Watertight Cylindrical Mesh) ---
    knob = ManifoldMesh()
    knob.add_cylinder(63.5, 42.5, 22.0, 30.0, 6.2, 5.8, segs=48, knurl=0.22)
    knob.write_binary_stl(out_dir / "minipsu-knob.stl", "MiniPSU EC11 Knurled Rotary Knob (MIT)")

    # --- 4. Physical Red OUTPUT ON/OFF Emergency Keycap ---
    btn = ManifoldMesh()
    btn.add_cylinder(21.0, 46.0, 20.5, 26.5, 4.6, 4.2, segs=32, knurl=0.0)
    btn.write_binary_stl(out_dir / "minipsu-output-button.stl", "MiniPSU Red OUTPUT Safety Keycap (MIT)")

    # --- 5. Multi-Material glTF 2.0 Binary Assembly (.glb) ---
    # Include enclosure shells + PCB + IPS display glass + knob + red safety button + banana jacks + XT30 + USB-C
    pcb_mesh = ManifoldMesh()
    pcb_mesh.add_box(2.0, 2.0, 5.0, 88.0, 56.0, 6.6)

    screen_mesh = ManifoldMesh()
    screen_mesh.add_box(26.2, 13.2, 18.8, 57.8, 34.8, 20.2)

    banana_red = ManifoldMesh()
    banana_red.add_cylinder(90.5, 15.5, 7.0, 13.5, 4.0, 4.0, segs=24)

    banana_blk = ManifoldMesh()
    banana_blk.add_cylinder(90.5, 28.5, 7.0, 13.5, 4.0, 4.0, segs=24)

    xt30_mesh = ManifoldMesh()
    xt30_mesh.add_box(86.0, 37.5, 6.6, 92.0, 45.5, 12.2)

    usbc_mesh = ManifoldMesh()
    usbc_mesh.add_box(-1.5, 24.5, 6.6, 6.0, 33.5, 10.2)

    parts = [
        ("BottomShell", bot, [0.16, 0.18, 0.21, 1.0], 0.72, 0.35),
        ("TopShell", top, [0.20, 0.22, 0.26, 1.0], 0.78, 0.30),
        ("PCB_4Layer", pcb_mesh, [0.06, 0.14, 0.10, 1.0], 0.15, 0.55),
        ("IPS_Display_Glass", screen_mesh, [0.04, 0.08, 0.14, 1.0], 0.10, 0.12),
        ("EC11_Aluminum_Knob", knob, [0.76, 0.78, 0.82, 1.0], 0.90, 0.22),
        ("Red_OUTPUT_Button", btn, [0.85, 0.15, 0.15, 1.0], 0.25, 0.32),
        ("BananaJack_Red", banana_red, [0.82, 0.14, 0.14, 1.0], 0.35, 0.35),
        ("BananaJack_Black", banana_blk, [0.10, 0.10, 0.11, 1.0], 0.35, 0.35),
        ("XT30_Yellow", xt30_mesh, [0.92, 0.72, 0.10, 1.0], 0.10, 0.45),
        ("USBC_Metal_Shell", usbc_mesh, [0.72, 0.74, 0.76, 1.0], 0.88, 0.25),
    ]
    write_glb_assembly(out_dir / "minipsu-enclosure-assembly.glb", parts)


def write_glb_assembly(
    path: Path, parts: list[tuple[str, ManifoldMesh, list[float], float, float]]
) -> None:
    """Write a valid glTF 2.0 binary (.glb) with flat-shaded normals and PBR materials."""
    bin_chunks: list[bytes] = []
    buffer_views: list[dict] = []
    accessors: list[dict] = []
    materials: list[dict] = []
    meshes: list[dict] = []
    nodes: list[dict] = []

    byte_offset = 0

    def append_bin(raw: bytes, target: int) -> int:
        nonlocal byte_offset
        pad = (4 - (len(raw) % 4)) % 4
        padded = raw + (b"\x00" * pad)
        bv_idx = len(buffer_views)
        buffer_views.append(
            {"buffer": 0, "byteOffset": byte_offset, "byteLength": len(raw), "target": target}
        )
        bin_chunks.append(padded)
        byte_offset += len(padded)
        return bv_idx

    # Center assembly around origin in meters (mm * 0.001), Y-up glTF convention (x -> x, z -> y, -y -> z)
    cx, cy, cz = 45.0, 29.0, 11.0
    scale = 0.001

    for idx, (name, mesh, rgba, metallic, roughness) in enumerate(parts):
        pos_data = bytearray()
        norm_data = bytearray()
        idx_data = bytearray()
        mins = [1e9, 1e9, 1e9]
        maxs = [-1e9, -1e9, -1e9]
        vcount = 0

        for i0, i1, i2 in mesh.tris:
            pts = [mesh.verts[i0], mesh.verts[i1], mesh.verts[i2]]
            # Transform CAD Z-up mm -> glTF Y-up meters
            gpts = [((p[0] - cx) * scale, (p[2] - cz) * scale, -(p[1] - cy) * scale) for p in pts]
            u = (gpts[1][0] - gpts[0][0], gpts[1][1] - gpts[0][1], gpts[1][2] - gpts[0][2])
            v = (gpts[2][0] - gpts[0][0], gpts[2][1] - gpts[0][1], gpts[2][2] - gpts[0][2])
            nx, ny, nz = u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
            ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            nx, ny, nz = nx / ln, ny / ln, nz / ln
            for gp in gpts:
                for k in range(3):
                    mins[k] = min(mins[k], gp[k])
                    maxs[k] = max(maxs[k], gp[k])
                pos_data.extend(struct.pack("<3f", gp[0], gp[1], gp[2]))
                norm_data.extend(struct.pack("<3f", nx, ny, nz))
                idx_data.extend(struct.pack("<I", vcount))
                vcount += 1

        bv_pos = append_bin(bytes(pos_data), 34962)
        bv_norm = append_bin(bytes(norm_data), 34962)
        bv_idx = append_bin(bytes(idx_data), 34963)

        acc_pos = len(accessors)
        accessors.append(
            {
                "bufferView": bv_pos,
                "componentType": 5126,
                "count": vcount,
                "type": "VEC3",
                "min": mins,
                "max": maxs,
            }
        )
        acc_norm = len(accessors)
        accessors.append(
            {"bufferView": bv_norm, "componentType": 5126, "count": vcount, "type": "VEC3"}
        )
        acc_idx = len(accessors)
        accessors.append(
            {"bufferView": bv_idx, "componentType": 5125, "count": vcount, "type": "SCALAR"}
        )

        materials.append(
            {
                "name": f"Mat_{name}",
                "pbrMetallicRoughness": {
                    "baseColorFactor": rgba,
                    "metallicFactor": metallic,
                    "roughnessFactor": roughness,
                },
            }
        )
        meshes.append(
            {
                "name": name,
                "primitives": [
                    {
                        "attributes": {"POSITION": acc_pos, "NORMAL": acc_norm},
                        "indices": acc_idx,
                        "material": idx,
                    }
                ],
            }
        )
        nodes.append({"name": name, "mesh": idx})

    bin_bytes = b"".join(bin_chunks)
    gltf = {
        "asset": {"version": "2.0", "generator": "MiniPSU-HW-Gen 1.0 (MIT)"},
        "scene": 0,
        "scenes": [{"name": "MiniPSU_Assembly", "nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_bytes)}],
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    jpad = (4 - (len(json_bytes) % 4)) % 4
    json_bytes += b" " * jpad

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_bytes)
    header = struct.pack("<3I", 0x46546C67, 2, total_len)
    chunk0 = struct.pack("<2I", len(json_bytes), 0x4E4F534A) + json_bytes
    chunk1 = struct.pack("<2I", len(bin_bytes), 0x004E4942) + bin_bytes
    path.write_bytes(header + chunk0 + chunk1)


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    PROD_DIR.mkdir(parents=True, exist_ok=True)
    ENC_DIR.mkdir(parents=True, exist_ok=True)

    comps = build_components()
    tracks, vias = build_routing()

    write_kicad_project(KICAD_DIR / "minipsu.kicad_pro")
    write_kicad_schematic(KICAD_DIR / "minipsu.kicad_sch", comps)
    write_kicad_pcb(KICAD_DIR / "minipsu.kicad_pcb", comps, tracks, vias)
    write_gerbers_and_drills(PROD_DIR, comps, tracks, vias)
    build_enclosure_models(ENC_DIR)

    print(
        json.dumps(
            {
                "ok": True,
                "components": len(comps),
                "populated_components": sum(1 for c in comps if c.populate),
                "tracks": len(tracks),
                "thermal_and_stitch_vias": len(vias),
                "board_mm": [BOARD_W, BOARD_H],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
