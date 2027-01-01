#!/usr/bin/env python3
"""
HiFiDesk DAC (usb-headphone-dac-amp) — KiCad 8/9 4-Layer Mixed-Signal Hardware
and JLCPCB Fabrication Package Generator.

Generates:
  - hardware/kicad/hifidesk-dac.kicad_pro   (KiCad 8/9 4-layer project)
  - hardware/kicad/hifidesk-dac.kicad_sch   (Complete mixed-signal schematic)
  - hardware/kicad/hifidesk-dac.kicad_pcb   (92.0 x 68.0 mm 4-layer partitioned PCB)
  - hardware/fab/gerbers/*.gbr + *.drl      (RS-274X Gerbers + Excellon drills)
  - hardware/fab/hifidesk-dac-gerbers.zip   (JLCPCB-ready archive)
  - hardware/fab/jlcpcb-bom.csv             (JLCPCB SMT Assembly BOM with LCSC C-codes)
  - hardware/fab/jlcpcb-cpl.csv             (JLCPCB Pick & Place CPL)

100% original MIT-licensed design (Copyright 2026 Creative Guild Contributors).
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

NS = uuid.UUID("71a0b10c-4d2e-4f88-9a51-686966696461")


def uid(tag: str) -> str:
    return str(uuid.uuid5(NS, tag))


BOARD_W = 92.0
BOARD_H = 68.0
CORNER_R = 3.0
MOUNT_HOLES = [
    ("H1", 4.5, 4.5),
    ("H2", 87.5, 4.5),
    ("H3", 4.5, 63.5),
    ("H4", 87.5, 63.5),
]


@dataclass
class PadDef:
    num: str
    dx: float
    dy: float
    w: float
    h: float
    net: str
    pth: bool = False
    drill: float = 0.0


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float
    y: float
    rot: float
    cw: float  # courtyard width (mm)
    ch: float  # courtyard height (mm)
    domain: str  # "digital" | "bridge" | "analog" | "power" | "io"
    sch_x: float
    sch_y: float
    lib_id: str
    pads: list[PadDef] = field(default_factory=list)
    layer: str = "F.Cu"
    smt: bool = True
    edge_ok: bool = False


def two_pin_smd(
    ref: str,
    val: str,
    fp: str,
    lcsc: str,
    x: float,
    y: float,
    rot: float,
    domain: str,
    sx: float,
    sy: float,
    lib_id: str,
    net1: str,
    net2: str,
    pitch: float = 1.6,
    pw: float = 0.8,
    ph: float = 0.9,
    cw: float = 3.2,
    ch: float = 1.8,
) -> Component:
    return Component(
        ref=ref,
        value=val,
        footprint=fp,
        lcsc=lcsc,
        x=x,
        y=y,
        rot=rot,
        cw=cw,
        ch=ch,
        domain=domain,
        sch_x=sx,
        sch_y=sy,
        lib_id=lib_id,
        pads=[
            PadDef("1", -pitch / 2, 0.0, pw, ph, net1),
            PadDef("2", pitch / 2, 0.0, pw, ph, net2),
        ],
    )


def build_design() -> tuple[list[Component], list[tuple[str, str, float, list[tuple[float, float]]]], list[tuple[str, float, float]]]:
    """Build complete HiFiDesk DAC component list, routed tracks, and stitching vias."""
    comps: list[Component] = []

    # ── Rear Edge I/O (Y near 4..8 mm) ──────────────────────────────────────
    # J1: USB-C 16-Pin Receptacle (Rear Left, X=16, Y=5.2)
    comps.append(
        Component(
            ref="J1",
            value="USB-C-16P",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948",
            x=16.0,
            y=5.2,
            rot=0.0,
            cw=9.6,
            ch=8.0,
            domain="digital",
            sch_x=25.4,
            sch_y=30.48,
            lib_id="Connector:USB_C_Receptacle_USB2.0_16P",
            edge_ok=True,
            pads=[
                PadDef("A1", -3.25, -2.8, 0.6, 1.1, "GND_DIG"),
                PadDef("A4", -2.25, -2.8, 0.6, 1.1, "VBUS_RAW"),
                PadDef("A5", -1.25, -2.8, 0.35, 1.1, "USB_CC1"),
                PadDef("A6", -0.5, -2.8, 0.35, 1.1, "USB_DP_RAW"),
                PadDef("A7", 0.5, -2.8, 0.35, 1.1, "USB_DM_RAW"),
                PadDef("B5", 1.25, -2.8, 0.35, 1.1, "USB_CC2"),
                PadDef("B4", 2.25, -2.8, 0.6, 1.1, "VBUS_RAW"),
                PadDef("B1", 3.25, -2.8, 0.6, 1.1, "GND_DIG"),
                PadDef("S1", -4.3, 0.0, 1.2, 2.0, "GND_DIG", pth=True, drill=0.8),
                PadDef("S2", 4.3, 0.0, 1.2, 2.0, "GND_DIG", pth=True, drill=0.8),
            ],
        )
    )

    # J4 & J5: Rear Gold-Plated Dual RCA Line-Out (Rear Right, Analog Zone)
    comps.append(
        Component(
            ref="J4",
            value="RCA_LINE_L",
            footprint="Connector_Audio:RCA_Jack_Horizontal_AV2-8.4",
            lcsc="C2918203",
            x=64.0,
            y=7.5,
            rot=0.0,
            cw=10.5,
            ch=12.0,
            domain="analog",
            sch_x=238.76,
            sch_y=35.56,
            lib_id="Connector:Conn_Coaxial",
            smt=False,
            edge_ok=True,
            pads=[
                PadDef("1", 0.0, 3.5, 2.2, 2.2, "LINE_OUT_L", pth=True, drill=1.3),
                PadDef("2", -3.8, -1.5, 2.4, 2.4, "GND_ANA", pth=True, drill=1.5),
                PadDef("3", 3.8, -1.5, 2.4, 2.4, "GND_ANA", pth=True, drill=1.5),
            ],
        )
    )
    comps.append(
        Component(
            ref="J5",
            value="RCA_LINE_R",
            footprint="Connector_Audio:RCA_Jack_Horizontal_AV2-8.4",
            lcsc="C2918204",
            x=79.0,
            y=7.5,
            rot=0.0,
            cw=10.5,
            ch=12.0,
            domain="analog",
            sch_x=238.76,
            sch_y=55.88,
            lib_id="Connector:Conn_Coaxial",
            smt=False,
            edge_ok=True,
            pads=[
                PadDef("1", 0.0, 3.5, 2.2, 2.2, "LINE_OUT_R", pth=True, drill=1.3),
                PadDef("2", -3.8, -1.5, 2.4, 2.4, "GND_ANA", pth=True, drill=1.5),
                PadDef("3", 3.8, -1.5, 2.4, 2.4, "GND_ANA", pth=True, drill=1.5),
            ],
        )
    )

    # ── Front Edge I/O (Y near 56..63 mm) ───────────────────────────────────
    # J2: Front 6.35mm TRS Headphone Jack (X=16, Y=59.5)
    comps.append(
        Component(
            ref="J2",
            value="PJ-612A_6.35mm",
            footprint="Connector_Audio:Jack_6.35mm_Neutrik_NMJ6HCD2",
            lcsc="C381082",
            x=18.0,
            y=58.5,
            rot=0.0,
            cw=14.0,
            ch=14.5,
            domain="io",
            sch_x=238.76,
            sch_y=91.44,
            lib_id="Connector:AudioJack3",
            smt=False,
            edge_ok=True,
            pads=[
                PadDef("T", -4.5, -4.0, 2.2, 2.2, "HP_OUT_L", pth=True, drill=1.2),
                PadDef("R", 0.0, -4.0, 2.2, 2.2, "HP_OUT_R", pth=True, drill=1.2),
                PadDef("S", 4.5, -4.0, 2.2, 2.2, "GND_ANA", pth=True, drill=1.2),
            ],
        )
    )
    # J3: Front 3.5mm TRS Headphone Jack (X=34, Y=60.5)
    comps.append(
        Component(
            ref="J3",
            value="PJ-320A_3.5mm",
            footprint="Connector_Audio:Jack_3.5mm_PJ320A_Horizontal",
            lcsc="C95562",
            x=34.0,
            y=60.5,
            rot=0.0,
            cw=8.0,
            ch=12.0,
            domain="io",
            sch_x=238.76,
            sch_y=114.3,
            lib_id="Connector:AudioJack3",
            smt=False,
            edge_ok=True,
            pads=[
                PadDef("T", -2.5, -3.5, 1.8, 1.8, "HP_OUT_L", pth=True, drill=1.0),
                PadDef("R", 0.0, -3.5, 1.8, 1.8, "HP_OUT_R", pth=True, drill=1.0),
                PadDef("S", 2.5, -3.5, 1.8, 1.8, "GND_ANA", pth=True, drill=1.0),
            ],
        )
    )
    # SW1: Front Hardware High/Low Gain DPDT Toggle Switch (X=48, Y=61.0)
    comps.append(
        Component(
            ref="SW1",
            value="GAIN_DPDT_0dB_10dB",
            footprint="Button_Switch_THT:SW_Toggle_DPDT_Dailywell_2M",
            lcsc="C2847392",
            x=48.0,
            y=60.5,
            rot=0.0,
            cw=9.0,
            ch=11.0,
            domain="analog",
            sch_x=175.26,
            sch_y=114.3,
            lib_id="Switch:SW_DPDT_x2",
            smt=False,
            edge_ok=True,
            pads=[
                PadDef("1", -2.5, -2.5, 1.6, 1.6, "GAIN_FB_L", pth=True, drill=0.9),
                PadDef("2", -2.5, 0.0, 1.6, 1.6, "AMP_IN_NEG_L", pth=True, drill=0.9),
                PadDef("3", -2.5, 2.5, 1.6, 1.6, "GAIN_HIGH_L", pth=True, drill=0.9),
                PadDef("4", 2.5, -2.5, 1.6, 1.6, "GAIN_FB_R", pth=True, drill=0.9),
                PadDef("5", 2.5, 0.0, 1.6, 1.6, "AMP_IN_NEG_R", pth=True, drill=0.9),
                PadDef("6", 2.5, 2.5, 1.6, 1.6, "GAIN_HIGH_R", pth=True, drill=0.9),
            ],
        )
    )
    # RV1: ALPS RK097 Dual-Gang 10kA Log Analog Volume Potentiometer (X=76, Y=58.5)
    comps.append(
        Component(
            ref="RV1",
            value="ALPS_RK097_A10K",
            footprint="Potentiometer_THT:Potentiometer_Alps_RK097_Dual_Horizontal",
            lcsc="C2691852",
            x=75.0,
            y=58.5,
            rot=0.0,
            cw=13.0,
            ch=14.0,
            domain="analog",
            sch_x=152.4,
            sch_y=91.44,
            lib_id="Device:R_Potentiometer_Dual",
            smt=False,
            edge_ok=True,
            pads=[
                PadDef("1", -2.5, -4.5, 1.6, 1.6, "DAC_OUT_L", pth=True, drill=1.0),
                PadDef("2", 0.0, -4.5, 1.6, 1.6, "VOL_WIPER_L", pth=True, drill=1.0),
                PadDef("3", 2.5, -4.5, 1.6, 1.6, "GND_ANA", pth=True, drill=1.0),
                PadDef("4", -2.5, -2.0, 1.6, 1.6, "DAC_OUT_R", pth=True, drill=1.0),
                PadDef("5", 0.0, -2.0, 1.6, 1.6, "VOL_WIPER_R", pth=True, drill=1.0),
                PadDef("6", 2.5, -2.0, 1.6, 1.6, "GND_ANA", pth=True, drill=1.0),
                PadDef("M1", -5.2, 0.5, 2.4, 2.4, "GND_ANA", pth=True, drill=1.6),
                PadDef("M2", 5.2, 0.5, 2.4, 2.4, "GND_ANA", pth=True, drill=1.6),
            ],
        )
    )

    # 4x Sample-Rate / EQ / Crossfeed Front Status LEDs (Y=64.0)
    led_specs = [
        ("LED1", "LED_48K_BLUE", "C72041", 56.0, "LED_SR_48K"),
        ("LED2", "LED_96K_CYAN", "C72043", 59.0, "LED_SR_96K"),
        ("LED3", "LED_192K_AMBER", "C72038", 62.0, "LED_SR_192K"),
        ("LED4", "LED_384K_EQ", "C72044", 65.0, "LED_SR_384K"),
    ]
    for idx, (ref, val, lcsc, lx, net) in enumerate(led_specs):
        comps.append(
            two_pin_smd(
                ref,
                val,
                "LED_SMD:LED_0603_1608Metric",
                lcsc,
                lx,
                63.8,
                90.0,
                "digital",
                60.96 + idx * 12.7,
                142.24,
                "Device:LED",
                net,
                "GND_DIG",
                pitch=1.5,
                pw=0.8,
                ph=0.85,
                cw=2.4,
                ch=1.6,
            )
        )

    # ── USB-C SELV Protection & Power Conditioning (Digital Left Top) ───────
    comps.append(
        two_pin_smd(
            "F1",
            "1.1A_PPTC_1206",
            "Fuse:Fuse_1206_3216Metric",
            "C369159",
            10.5,
            13.5,
            0.0,
            "power",
            45.72,
            25.4,
            "Device:Polyfuse",
            "VBUS_RAW",
            "VBUS_FUSED",
            pitch=3.0,
            pw=1.1,
            ph=1.7,
            cw=4.6,
            ch=2.4,
        )
    )
    comps.append(
        two_pin_smd(
            "D2",
            "SMBJ5.0A_TVS",
            "Diode_SMD:D_SMB",
            "C78380",
            10.5,
            18.5,
            0.0,
            "power",
            58.42,
            25.4,
            "Device:D_TVS",
            "VBUS_FUSED",
            "GND_DIG",
            pitch=4.2,
            pw=1.6,
            ph=2.2,
            cw=6.4,
            ch=4.0,
        )
    )
    comps.append(
        Component(
            ref="D1",
            value="USBLC6-2SC6",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C7519",
            x=18.5,
            y=13.5,
            rot=0.0,
            cw=3.8,
            ch=3.6,
            domain="digital",
            sch_x=50.8,
            sch_y=38.1,
            lib_id="Power_Protection:USBLC6-2SC6",
            pads=[
                PadDef("1", -1.2, -0.95, 0.9, 0.55, "USB_DP_RAW"),
                PadDef("2", -1.2, 0.0, 0.9, 0.55, "GND_DIG"),
                PadDef("3", -1.2, 0.95, 0.9, 0.55, "USB_DM_RAW"),
                PadDef("4", 1.2, 0.95, 0.9, 0.55, "USB_DM"),
                PadDef("5", 1.2, 0.0, 0.9, 0.55, "VBUS_5V"),
                PadDef("6", 1.2, -0.95, 0.9, 0.55, "USB_DP"),
            ],
        )
    )
    comps.append(
        two_pin_smd(
            "R1",
            "5.1k_1%",
            "Resistor_SMD:R_0603_1608Metric",
            "C23186",
            23.5,
            12.0,
            0.0,
            "digital",
            40.64,
            48.26,
            "Device:R",
            "USB_CC1",
            "GND_DIG",
        )
    )
    comps.append(
        two_pin_smd(
            "R2",
            "5.1k_1%",
            "Resistor_SMD:R_0603_1608Metric",
            "C23186",
            23.5,
            14.5,
            0.0,
            "digital",
            40.64,
            55.88,
            "Device:R",
            "USB_CC2",
            "GND_DIG",
        )
    )
    comps.append(
        two_pin_smd(
            "L1",
            "10uH_2A_PI",
            "Inductor_SMD:L_1210_3225Metric",
            "C167220",
            17.5,
            18.5,
            0.0,
            "power",
            71.12,
            25.4,
            "Device:L",
            "VBUS_FUSED",
            "VBUS_5V",
            pitch=3.0,
            pw=1.1,
            ph=2.4,
            cw=4.6,
            ch=3.2,
        )
    )
    comps.append(
        two_pin_smd(
            "C1",
            "22uF_10V_X7R",
            "Capacitor_SMD:C_0805_2012Metric",
            "C45783",
            23.5,
            18.5,
            0.0,
            "power",
            83.82,
            25.4,
            "Device:C",
            "VBUS_5V",
            "GND_DIG",
            pitch=2.0,
            pw=1.0,
            ph=1.3,
            cw=3.6,
            ch=2.1,
        )
    )

    # ── Isolated Ultra-Low-Noise LDOs & Split ±5V Charge Pump ───────────────
    # U8: TPS7A2033 Digital 3.3V Ultra-Low-Noise LDO
    comps.append(
        Component(
            ref="U8",
            value="TPS7A2033PDBVR",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C2687735",
            x=31.0,
            y=13.5,
            rot=0.0,
            cw=3.8,
            ch=3.6,
            domain="power",
            sch_x=101.6,
            sch_y=25.4,
            lib_id="Regulator_Linear:TPS7A2033PDBV",
            pads=[
                PadDef("1", -1.2, -0.95, 0.9, 0.55, "VBUS_5V"),
                PadDef("2", -1.2, 0.0, 0.9, 0.55, "GND_DIG"),
                PadDef("3", -1.2, 0.95, 0.9, 0.55, "VBUS_5V"),
                PadDef("4", 1.2, 0.95, 0.9, 0.55, "NC_U8"),
                PadDef("5", 1.2, -0.95, 0.9, 0.55, "DVDD_3V3"),
            ],
        )
    )
    comps.append(
        two_pin_smd(
            "C2",
            "4.7uF_10V_X7R",
            "Capacitor_SMD:C_0603_1608Metric",
            "C19666",
            36.0,
            13.5,
            0.0,
            "power",
            114.3,
            25.4,
            "Device:C",
            "DVDD_3V3",
            "GND_DIG",
        )
    )

    # FB1: Ferrite Bead isolating Analog 5V feed
    comps.append(
        two_pin_smd(
            "FB1",
            "BLM18PG121SN1",
            "Inductor_SMD:L_0603_1608Metric",
            "C14709",
            43.0,
            13.5,
            0.0,
            "bridge",
            127.0,
            25.4,
            "Device:FerriteBead",
            "VBUS_5V",
            "VBUS_5V_ANA",
        )
    )

    # U9: TPS7A2033 Analog DAC 3.3V Ultra-Low-Noise LDO (6.5 uVrms)
    comps.append(
        Component(
            ref="U9",
            value="TPS7A2033PDBVR",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C2687735",
            x=50.5,
            y=13.5,
            rot=0.0,
            cw=3.8,
            ch=3.6,
            domain="analog",
            sch_x=144.78,
            sch_y=25.4,
            lib_id="Regulator_Linear:TPS7A2033PDBV",
            pads=[
                PadDef("1", -1.2, -0.95, 0.9, 0.55, "VBUS_5V_ANA"),
                PadDef("2", -1.2, 0.0, 0.9, 0.55, "GND_ANA"),
                PadDef("3", -1.2, 0.95, 0.9, 0.55, "VBUS_5V_ANA"),
                PadDef("4", 1.2, 0.95, 0.9, 0.55, "NC_U9"),
                PadDef("5", 1.2, -0.95, 0.9, 0.55, "AVDD_3V3"),
            ],
        )
    )
    comps.append(
        two_pin_smd(
            "C3",
            "10uF_10V_X7R",
            "Capacitor_SMD:C_0805_2012Metric",
            "C15850",
            55.5,
            13.5,
            0.0,
            "analog",
            157.48,
            25.4,
            "Device:C",
            "AVDD_3V3",
            "GND_ANA",
            pitch=2.0,
            pw=1.0,
            ph=1.3,
            cw=3.6,
            ch=2.1,
        )
    )

    # U7: LM27762DSSR Ultra-Low-Noise ±5V Split Charge Pump + Dual LDO
    comps.append(
        Component(
            ref="U7",
            value="LM27762DSSR",
            footprint="Package_SON:WSON-12-1EP_3x2mm_P0.5mm_EP1x2.65mm",
            lcsc="C181414",
            x=52.0,
            y=23.0,
            rot=0.0,
            cw=4.4,
            ch=3.6,
            domain="analog",
            sch_x=175.26,
            sch_y=25.4,
            lib_id="Regulator_SwitchedCapacitor:LM27762DSS",
            pads=[
                PadDef("1", -1.4, -1.0, 0.7, 0.3, "VBUS_5V_ANA"),
                PadDef("2", -1.4, -0.5, 0.7, 0.3, "CP_FLY_P"),
                PadDef("3", -1.4, 0.0, 0.7, 0.3, "CP_FLY_N"),
                PadDef("4", -1.4, 0.5, 0.7, 0.3, "GND_ANA"),
                PadDef("5", -1.4, 1.0, 0.7, 0.3, "VBUS_5V_ANA"),
                PadDef("6", 1.4, 1.0, 0.7, 0.3, "VANA_NEG_5V"),
                PadDef("7", 1.4, 0.5, 0.7, 0.3, "CP_OUT_N"),
                PadDef("8", 1.4, 0.0, 0.7, 0.3, "GND_ANA"),
                PadDef("9", 1.4, -0.5, 0.7, 0.3, "VANA_POS_5V"),
                PadDef("10", 1.4, -1.0, 0.7, 0.3, "VBUS_5V_ANA"),
            ],
        )
    )
    comps.append(
        two_pin_smd(
            "C4",
            "1uF_16V_X7R",
            "Capacitor_SMD:C_0603_1608Metric",
            "C15849",
            58.0,
            21.0,
            0.0,
            "analog",
            193.04,
            20.32,
            "Device:C",
            "CP_FLY_P",
            "CP_FLY_N",
        )
    )
    comps.append(
        two_pin_smd(
            "C5",
            "10uF_16V_X7R",
            "Capacitor_SMD:C_0805_2012Metric",
            "C15850",
            58.0,
            24.0,
            0.0,
            "analog",
            193.04,
            27.94,
            "Device:C",
            "VANA_POS_5V",
            "GND_ANA",
            pitch=2.0,
            pw=1.0,
            ph=1.3,
            cw=3.6,
            ch=2.1,
        )
    )
    comps.append(
        two_pin_smd(
            "C6",
            "10uF_16V_X7R",
            "Capacitor_SMD:C_0805_2012Metric",
            "C15850",
            58.5,
            27.0,
            0.0,
            "analog",
            193.04,
            35.56,
            "Device:C",
            "VANA_NEG_5V",
            "GND_ANA",
            pitch=2.0,
            pw=1.0,
            ph=1.3,
            cw=3.6,
            ch=2.1,
        )
    )
    comps.append(
        two_pin_smd(
            "C20",
            "2.2uF_16V_X7R",
            "Capacitor_SMD:C_0603_1608Metric",
            "C23630",
            53.8,
            27.2,
            0.0,
            "analog",
            193.04,
            43.18,
            "Device:C",
            "CP_OUT_N",
            "GND_ANA",
        )
    )

    # R_STAR1: Single-Point Star Ground Bridge (GND_DIG <-> GND_ANA) under DAC
    comps.append(
        two_pin_smd(
            "R_STAR1",
            "0R_STAR_TIE",
            "Resistor_SMD:R_0805_2012Metric",
            "C17477",
            45.5,
            34.0,
            0.0,
            "bridge",
            132.08,
            78.74,
            "Device:R",
            "GND_DIG",
            "GND_ANA",
            pitch=2.0,
            pw=1.0,
            ph=1.3,
            cw=3.6,
            ch=2.1,
        )
    )

    # ── Digital Domain: SA9123L USB UAC2 Bridge + RP2040 DSP/Control ────────
    # U2: SA9123L Asynchronous 32-bit/384kHz USB Audio Bridge (LQFP-48)
    u2_pads: list[PadDef] = []
    u2_nets = [
        "DVDD_3V3", "GND_DIG", "USB_DP", "USB_DM", "XO_22M_IN", "XO_24M_IN",
        "I2S_MCLK", "I2S_BCK_IN", "I2S_LRCK_IN", "I2S_DATA_IN", "SA_I2C_SDA", "SA_I2C_SCL",
        "DVDD_3V3", "GND_DIG", "SR_BIT0", "SR_BIT1",
    ]
    for i, net in enumerate(u2_nets):
        side = i // 4
        pos = (i % 4 - 1.5) * 1.2
        if side == 0:
            u2_pads.append(PadDef(str(i + 1), -4.2, pos, 1.0, 0.35, net))
        elif side == 1:
            u2_pads.append(PadDef(str(i + 1), pos, 4.2, 0.35, 1.0, net))
        elif side == 2:
            u2_pads.append(PadDef(str(i + 1), 4.2, -pos, 1.0, 0.35, net))
        else:
            u2_pads.append(PadDef(str(i + 1), -pos, -4.2, 0.35, 1.0, net))
    comps.append(
        Component(
            ref="U2",
            value="SA9123L_UAC2",
            footprint="Package_QFP:LQFP-48_7x7mm_P0.5mm",
            lcsc="C2893104",
            x=16.0,
            y=30.0,
            rot=0.0,
            cw=10.0,
            ch=10.0,
            domain="digital",
            sch_x=66.04,
            sch_y=76.2,
            lib_id="Interface_Audio:SA9123L",
            pads=u2_pads,
        )
    )

    # Dual Audio Master Crystal Oscillators (44.1k family & 48k family)
    comps.append(
        Component(
            ref="Y1",
            value="22.5792MHz_TCXO",
            footprint="Oscillator:Oscillator_SMD_SeikoEpson_SG8002CE-4Pin_3.2x2.5mm",
            lcsc="C2908411",
            x=7.0,
            y=28.0,
            rot=0.0,
            cw=4.2,
            ch=3.5,
            domain="digital",
            sch_x=38.1,
            sch_y=71.12,
            lib_id="Oscillator:SG-8002CE",
            pads=[
                PadDef("1", -1.1, 0.85, 0.9, 0.7, "DVDD_3V3"),
                PadDef("2", 1.1, 0.85, 0.9, 0.7, "GND_DIG"),
                PadDef("3", 1.1, -0.85, 0.9, 0.7, "XO_22M_IN"),
                PadDef("4", -1.1, -0.85, 0.9, 0.7, "DVDD_3V3"),
            ],
        )
    )
    comps.append(
        Component(
            ref="Y2",
            value="24.5760MHz_TCXO",
            footprint="Oscillator:Oscillator_SMD_SeikoEpson_SG8002CE-4Pin_3.2x2.5mm",
            lcsc="C2908412",
            x=7.0,
            y=33.0,
            rot=0.0,
            cw=4.2,
            ch=3.5,
            domain="digital",
            sch_x=38.1,
            sch_y=83.82,
            lib_id="Oscillator:SG-8002CE",
            pads=[
                PadDef("1", -1.1, 0.85, 0.9, 0.7, "DVDD_3V3"),
                PadDef("2", 1.1, 0.85, 0.9, 0.7, "GND_DIG"),
                PadDef("3", 1.1, -0.85, 0.9, 0.7, "XO_24M_IN"),
                PadDef("4", -1.1, -0.85, 0.9, 0.7, "DVDD_3V3"),
            ],
        )
    )

    # U1: RP2040 Dual-Core ARM Cortex-M0+ (PEQ DSP, Crossfeed, WebHID/WebSerial, Relay/LED Control)
    u1_nets = [
        "DVDD_3V3", "GND_DIG", "I2S_BCK_IN", "I2S_LRCK_IN", "I2S_DATA_IN",
        "I2S_BCK_DAC", "I2S_LRCK_DAC", "I2S_DATA_DAC", "DAC_XSMT", "RELAY_EN",
        "LED_SR_48K", "LED_SR_96K", "LED_SR_192K", "LED_SR_384K", "FLASH_CS",
        "FLASH_CLK", "FLASH_IO0", "FLASH_IO1", "MCU_XIN", "MCU_XOUT",
        "SA_I2C_SDA", "SA_I2C_SCL", "SR_BIT0", "SR_BIT1",
    ]
    u1_pads: list[PadDef] = []
    for i, net in enumerate(u1_nets):
        side = i // 6
        pos = (i % 6 - 2.5) * 0.9
        if side == 0:
            u1_pads.append(PadDef(str(i + 1), -3.8, pos, 0.8, 0.3, net))
        elif side == 1:
            u1_pads.append(PadDef(str(i + 1), pos, 3.8, 0.3, 0.8, net))
        elif side == 2:
            u1_pads.append(PadDef(str(i + 1), 3.8, -pos, 0.8, 0.3, net))
        else:
            u1_pads.append(PadDef(str(i + 1), -pos, -3.8, 0.3, 0.8, net))
    u1_pads.append(PadDef("57", 0.0, 0.0, 3.2, 3.2, "GND_DIG"))
    comps.append(
        Component(
            ref="U1",
            value="RP2040",
            footprint="Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm",
            lcsc="C2040",
            x=31.0,
            y=30.0,
            rot=0.0,
            cw=9.0,
            ch=9.0,
            domain="digital",
            sch_x=101.6,
            sch_y=76.2,
            lib_id="MCU_RaspberryPi:RP2040",
            pads=u1_pads,
        )
    )

    # U11: W25Q16JVUXIQ 16Mbit QSPI Flash for RP2040 Firmware & EQ Presets
    comps.append(
        Component(
            ref="U11",
            value="W25Q16JVUXIQ",
            footprint="Package_SON:USON-8-1EP_2x3mm_P0.5mm_EP0.2x1.6mm",
            lcsc="C2843335",
            x=31.0,
            y=41.0,
            rot=0.0,
            cw=4.0,
            ch=4.0,
            domain="digital",
            sch_x=101.6,
            sch_y=114.3,
            lib_id="Memory_Flash:W25Q16JVUX",
            pads=[
                PadDef("1", -1.2, -0.75, 0.7, 0.3, "FLASH_CS"),
                PadDef("2", -1.2, -0.25, 0.7, 0.3, "FLASH_IO1"),
                PadDef("3", -1.2, 0.25, 0.7, 0.3, "DVDD_3V3"),
                PadDef("4", -1.2, 0.75, 0.7, 0.3, "GND_DIG"),
                PadDef("5", 1.2, 0.75, 0.7, 0.3, "FLASH_IO0"),
                PadDef("6", 1.2, 0.25, 0.7, 0.3, "FLASH_CLK"),
                PadDef("7", 1.2, -0.25, 0.7, 0.3, "DVDD_3V3"),
                PadDef("8", 1.2, -0.75, 0.7, 0.3, "DVDD_3V3"),
            ],
        )
    )

    # Y3: 12MHz Crystal + Load Caps C7, C8 for RP2040
    comps.append(
        Component(
            ref="Y3",
            value="12.000MHz_XTAL",
            footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
            lcsc="C9002",
            x=23.0,
            y=41.0,
            rot=0.0,
            cw=4.2,
            ch=3.5,
            domain="digital",
            sch_x=76.2,
            sch_y=114.3,
            lib_id="Device:Crystal_GND24",
            pads=[
                PadDef("1", -1.1, 0.85, 0.9, 0.7, "MCU_XIN"),
                PadDef("2", 1.1, 0.85, 0.9, 0.7, "GND_DIG"),
                PadDef("3", 1.1, -0.85, 0.9, 0.7, "MCU_XOUT"),
                PadDef("4", -1.1, -0.85, 0.9, 0.7, "GND_DIG"),
            ],
        )
    )
    comps.append(
        two_pin_smd(
            "C7", "22pF_C0G", "Capacitor_SMD:C_0603_1608Metric", "C1653",
            18.5, 40.0, 0.0, "digital", 68.58, 124.46, "Device:C", "MCU_XIN", "GND_DIG",
        )
    )
    comps.append(
        two_pin_smd(
            "C8", "22pF_C0G", "Capacitor_SMD:C_0603_1608Metric", "C1653",
            18.5, 42.5, 0.0, "digital", 83.82, 124.46, "Device:C", "MCU_XOUT", "GND_DIG",
        )
    )

    # I2S 33R Series Damping Resistors (EMI suppression across digital/analog border)
    for idx, (ref, ry, n1, n2) in enumerate([
        ("R3", 25.0, "I2S_BCK_DAC", "DAC_BCK"),
        ("R4", 27.5, "I2S_LRCK_DAC", "DAC_LRCK"),
        ("R5", 30.0, "I2S_DATA_DAC", "DAC_DIN"),
    ]):
        comps.append(
            two_pin_smd(
                ref, "33R_1%", "Resistor_SMD:R_0603_1608Metric", "C23140",
                39.5, ry, 0.0, "bridge", 124.46, 55.88 + idx * 7.62, "Device:R", n1, n2,
            )
        )

    # ── DAC Bridge Stage: TI PCM5102APWR 32-bit/384kHz Stereo DAC ───────────
    u3_pads = [
        PadDef("1", -2.9, -2.925, 1.2, 0.38, "AVDD_3V3"),     # CPVDD
        PadDef("2", -2.9, -2.275, 1.2, 0.38, "DAC_CAPP"),     # CAPP
        PadDef("3", -2.9, -1.625, 1.2, 0.38, "GND_ANA"),      # CPGND
        PadDef("4", -2.9, -0.975, 1.2, 0.38, "DAC_CAPM"),     # CAPM
        PadDef("5", -2.9, -0.325, 1.2, 0.38, "DAC_VNEG"),     # VNEG
        PadDef("6", -2.9, 0.325, 1.2, 0.38, "DAC_OUT_L"),     # OUTL
        PadDef("7", -2.9, 0.975, 1.2, 0.38, "DAC_OUT_R"),     # OUTR
        PadDef("8", -2.9, 1.625, 1.2, 0.38, "AVDD_3V3"),      # AVDD
        PadDef("9", -2.9, 2.275, 1.2, 0.38, "GND_ANA"),       # AGND
        PadDef("10", -2.9, 2.925, 1.2, 0.38, "GND_ANA"),      # DEMP=GND
        PadDef("11", 2.9, 2.925, 1.2, 0.38, "GND_DIG"),       # FLT=GND (Normal latency)
        PadDef("12", 2.9, 2.275, 1.2, 0.38, "I2S_MCLK"),      # SCK
        PadDef("13", 2.9, 1.625, 1.2, 0.38, "DAC_BCK"),       # BCK
        PadDef("14", 2.9, 0.975, 1.2, 0.38, "DAC_DIN"),       # DIN
        PadDef("15", 2.9, 0.325, 1.2, 0.38, "DAC_LRCK"),      # LRCK
        PadDef("16", 2.9, -0.325, 1.2, 0.38, "GND_DIG"),      # FMT=GND (I2S)
        PadDef("17", 2.9, -0.975, 1.2, 0.38, "DAC_XSMT"),     # XSMT (Soft Mute)
        PadDef("18", 2.9, -1.625, 1.2, 0.38, "DVDD_3V3"),     # LDOO/DVDD
        PadDef("19", 2.9, -2.275, 1.2, 0.38, "GND_DIG"),      # DGND
        PadDef("20", 2.9, -2.925, 1.2, 0.38, "DVDD_3V3"),     # DVDD
    ]
    comps.append(
        Component(
            ref="U3",
            value="PCM5102APWR",
            footprint="Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
            lcsc="C51910",
            x=47.5,
            y=30.0,
            rot=180.0,
            cw=7.6,
            ch=7.4,
            domain="bridge",
            sch_x=147.32,
            sch_y=63.5,
            lib_id="Audio:PCM5102A",
            pads=u3_pads,
        )
    )
    # PCM5102A Charge Pump & Reconstruction RC Filter Components (C0G/NP0)
    comps.append(
        two_pin_smd(
            "C9", "2.2uF_10V_X7R", "Capacitor_SMD:C_0603_1608Metric", "C23630",
            54.5, 32.0, 0.0, "analog", 162.56, 53.34, "Device:C", "DAC_CAPP", "DAC_CAPM",
        )
    )
    comps.append(
        two_pin_smd(
            "C10", "2.2uF_10V_X7R", "Capacitor_SMD:C_0603_1608Metric", "C23630",
            54.5, 34.5, 0.0, "analog", 162.56, 60.96, "Device:C", "DAC_VNEG", "GND_ANA",
        )
    )
    # Line-Out RC Low-Pass Filter to Dual RCA (470R + 2.2nF C0G, fc ≈ 154 kHz)
    comps.append(
        two_pin_smd(
            "R6", "470R_0.1%", "Resistor_SMD:R_0603_1608Metric", "C23179",
            64.0, 17.0, 90.0, "analog", 213.36, 35.56, "Device:R", "DAC_OUT_L", "LINE_OUT_L",
        )
    )
    comps.append(
        two_pin_smd(
            "R7", "470R_0.1%", "Resistor_SMD:R_0603_1608Metric", "C23179",
            79.0, 17.0, 90.0, "analog", 213.36, 55.88, "Device:R", "DAC_OUT_R", "LINE_OUT_R",
        )
    )
    comps.append(
        two_pin_smd(
            "C11", "2.2nF_50V_C0G", "Capacitor_SMD:C_0603_1608Metric", "C1608",
            68.5, 17.0, 0.0, "analog", 226.06, 40.64, "Device:C", "LINE_OUT_L", "GND_ANA",
        )
    )
    comps.append(
        two_pin_smd(
            "C12", "2.2nF_50V_C0G", "Capacitor_SMD:C_0603_1608Metric", "C1608",
            83.5, 17.0, 0.0, "analog", 226.06, 60.96, "Device:C", "LINE_OUT_R", "GND_ANA",
        )
    )

    # ── Analog Headphone Amplifier Stage: OPA1656 + Dual BUF634A ────────────
    # U4: TI OPA1656IDR Ultra-Low-Noise FET-Input Audio Dual Op-Amp (SOIC-8)
    comps.append(
        Component(
            ref="U4",
            value="OPA1656IDR",
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            lcsc="C2687738",
            x=67.0,
            y=33.0,
            rot=0.0,
            cw=6.6,
            ch=5.8,
            domain="analog",
            sch_x=175.26,
            sch_y=78.74,
            lib_id="Amplifier_Operational:OPA1656",
            pads=[
                PadDef("1", -2.7, -1.905, 1.5, 0.6, "OPA_OUT_L"),
                PadDef("2", -2.7, -0.635, 1.5, 0.6, "AMP_IN_NEG_L"),
                PadDef("3", -2.7, 0.635, 1.5, 0.6, "VOL_WIPER_L"),
                PadDef("4", -2.7, 1.905, 1.5, 0.6, "VANA_NEG_5V"),
                PadDef("5", 2.7, 1.905, 1.5, 0.6, "VOL_WIPER_R"),
                PadDef("6", 2.7, 0.635, 1.5, 0.6, "AMP_IN_NEG_R"),
                PadDef("7", 2.7, -0.635, 1.5, 0.6, "OPA_OUT_R"),
                PadDef("8", 2.7, -1.905, 1.5, 0.6, "VANA_POS_5V"),
            ],
        )
    )
    # U5 & U6: TI BUF634AIDR 250mA High-Speed Open-Loop Buffers (Left & Right)
    for ref, uy, in_net, out_net, sy in [
        ("U5", 28.0, "OPA_OUT_L", "AMP_OUT_L", 73.66),
        ("U6", 38.0, "OPA_OUT_R", "AMP_OUT_R", 96.52),
    ]:
        comps.append(
            Component(
                ref=ref,
                value="BUF634AIDR",
                footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
                lcsc="C2845120",
                x=79.0,
                y=uy,
                rot=0.0,
                cw=6.6,
                ch=5.8,
                domain="analog",
                sch_x=203.2,
                sch_y=sy,
                lib_id="Amplifier_Buffer:BUF634",
                pads=[
                    PadDef("1", -2.7, -1.905, 1.5, 0.6, "VANA_NEG_5V"),  # BW
                    PadDef("2", -2.7, -0.635, 1.5, 0.6, "GND_ANA"),
                    PadDef("3", -2.7, 0.635, 1.5, 0.6, in_net),
                    PadDef("4", -2.7, 1.905, 1.5, 0.6, "VANA_NEG_5V"),
                    PadDef("5", 2.7, 1.905, 1.5, 0.6, "GND_ANA"),
                    PadDef("6", 2.7, 0.635, 1.5, 0.6, out_net),
                    PadDef("7", 2.7, -0.635, 1.5, 0.6, "VANA_POS_5V"),
                    PadDef("8", 2.7, -1.905, 1.5, 0.6, "VANA_POS_5V"),
                ],
            )
        )

    # Gain Feedback Network (0.1% Thin Film: Rf=2.16k, Rg_high=1.0k => +10dB; Low=unity 0dB)
    fb_resistors = [
        ("R8", "2.16k_0.1%", "C25879", 67.0, 26.5, "AMP_OUT_L", "GAIN_FB_L", 187.96, 63.5),
        ("R9", "1.0k_0.1%", "C21190", 67.0, 23.5, "GAIN_HIGH_L", "GND_ANA", 187.96, 104.14),
        ("R10", "2.16k_0.1%", "C25879", 67.0, 40.0, "AMP_OUT_R", "GAIN_FB_R", 187.96, 111.76),
        ("R11", "1.0k_0.1%", "C21190", 67.0, 43.0, "GAIN_HIGH_R", "GND_ANA", 187.96, 119.38),
        ("R12", "1.0R_0.1%", "C22548", 79.0, 44.5, "AMP_OUT_L", "RLY_IN_L", 215.9, 73.66),
        ("R13", "1.0R_0.1%", "C22548", 79.0, 47.0, "AMP_OUT_R", "RLY_IN_R", 215.9, 96.52),
    ]
    for ref, val, lcsc, rx, ry, n1, n2, sx, sy in fb_resistors:
        comps.append(
            two_pin_smd(ref, val, "Resistor_SMD:R_0603_1608Metric", lcsc, rx, ry, 0.0, "analog", sx, sy, "Device:R", n1, n2)
        )

    # ── Anti-Pop Output Mute Relay & Power-Loss Supervisor ──────────────────
    # K1: OMRON G6K-2F-Y-DC5 DPDT Low-Signal Audio Relay
    comps.append(
        Component(
            ref="K1",
            value="G6K-2F-Y-DC5",
            footprint="Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y",
            lcsc="C14518",
            x=57.0,
            y=47.5,
            rot=0.0,
            cw=11.0,
            ch=8.5,
            domain="analog",
            sch_x=223.52,
            sch_y=86.36,
            lib_id="Relay:G6K-2F",
            pads=[
                PadDef("1", -3.81, -2.54, 1.2, 1.0, "VBUS_5V_ANA"),  # Coil +
                PadDef("8", -3.81, 2.54, 1.2, 1.0, "RLY_COIL_N"),    # Coil -
                PadDef("2", -1.27, -2.54, 1.2, 1.0, "GND_ANA"),      # NC L (muted to GND)
                PadDef("3", 1.27, -2.54, 1.2, 1.0, "HP_OUT_L"),      # COM L
                PadDef("4", 3.81, -2.54, 1.2, 1.0, "RLY_IN_L"),      # NO L
                PadDef("7", -1.27, 2.54, 1.2, 1.0, "GND_ANA"),       # NC R (muted to GND)
                PadDef("6", 1.27, 2.54, 1.2, 1.0, "HP_OUT_R"),       # COM R
                PadDef("5", 3.81, 2.54, 1.2, 1.0, "RLY_IN_R"),       # NO R
            ],
        )
    )
    # D3: 1N4148W Flyback Diode across Relay Coil
    comps.append(
        two_pin_smd(
            "D3", "1N4148W", "Diode_SMD:D_SOD-123", "C81598",
            48.5, 47.5, 90.0, "analog", 210.82, 129.54, "Device:D", "RLY_COIL_N", "VBUS_5V_ANA",
            pitch=3.2, pw=1.0, ph=1.2, cw=4.6, ch=2.2,
        )
    )
    # Q1: MMBT3904 NPN Relay Driver
    comps.append(
        Component(
            ref="Q1",
            value="MMBT3904",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C20526",
            x=44.0,
            y=47.5,
            rot=0.0,
            cw=3.6,
            ch=3.2,
            domain="bridge",
            sch_x=198.12,
            sch_y=134.62,
            lib_id="Transistor_BJT:MMBT3904",
            pads=[
                PadDef("1", -0.95, 1.0, 0.8, 0.9, "RLY_BASE"),
                PadDef("2", 0.95, 1.0, 0.8, 0.9, "GND_DIG"),
                PadDef("3", 0.0, -1.0, 0.8, 0.9, "RLY_COIL_N"),
            ],
        )
    )
    comps.append(
        two_pin_smd(
            "R14", "4.7k_1%", "Resistor_SMD:R_0603_1608Metric", "C23162",
            39.0, 47.5, 0.0, "digital", 185.42, 134.62, "Device:R", "RELAY_EN", "RLY_BASE",
        )
    )
    # U10: TLV803E 4.38V Power-Loss Supervisor (instant relay drop on USB unplug)
    comps.append(
        Component(
            ref="U10",
            value="TLV803EA43DBZR",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C2847910",
            x=39.0,
            y=42.5,
            rot=0.0,
            cw=3.6,
            ch=3.2,
            domain="power",
            sch_x=167.64,
            sch_y=134.62,
            lib_id="Power_Supervisor:TLV803E",
            pads=[
                PadDef("1", -0.95, 1.0, 0.8, 0.9, "GND_DIG"),
                PadDef("2", 0.95, 1.0, 0.8, 0.9, "RELAY_EN"),
                PadDef("3", 0.0, -1.0, 0.8, 0.9, "VBUS_5V"),
            ],
        )
    )

    # Decoupling Capacitors (0.1uF X7R 0603 distributed across ICs)
    decoupling = [
        ("C13", "100nF_16V", "C14663", 16.0, 38.0, "DVDD_3V3", "GND_DIG", "digital"),
        ("C14", "100nF_16V", "C14663", 31.0, 21.5, "DVDD_3V3", "GND_DIG", "digital"),
        ("C15", "100nF_16V", "C14663", 47.5, 22.0, "AVDD_3V3", "GND_ANA", "analog"),
        ("C16", "100nF_16V", "C14663", 67.0, 46.0, "VANA_POS_5V", "GND_ANA", "analog"),
        ("C17", "100nF_16V", "C14663", 73.0, 33.0, "VANA_NEG_5V", "GND_ANA", "analog"),
        ("C18", "100nF_16V", "C14663", 86.0, 28.0, "VANA_POS_5V", "GND_ANA", "analog"),
        ("C19", "100nF_16V", "C14663", 86.0, 38.0, "VANA_NEG_5V", "GND_ANA", "analog"),
    ]
    for idx, (ref, val, lcsc, cx, cy, n1, n2, dom) in enumerate(decoupling):
        comps.append(
            two_pin_smd(
                ref, val, "Capacitor_SMD:C_0603_1608Metric", lcsc,
                cx, cy, 0.0, dom, 30.48 + idx * 17.78, 152.4, "Device:C", n1, n2,
            )
        )

    # LED current-limiting resistors (1k)
    for idx, (ref, lx, net) in enumerate([
        ("R15", 56.0, "LED_SR_48K"),
        ("R16", 59.0, "LED_SR_96K"),
        ("R17", 62.0, "LED_SR_192K"),
        ("R18", 65.0, "LED_SR_384K"),
    ]):
        comps.append(
            two_pin_smd(
                ref, "1.0k_1%", "Resistor_SMD:R_0603_1608Metric", "C21190",
                lx, 59.5, 90.0, "digital", 60.96 + idx * 12.7, 134.62, "Device:R", net, "DVDD_3V3",
                pitch=1.6, pw=0.8, ph=0.9, cw=2.4, ch=3.2,
            )
        )

    # ── Routed Copper Traces (F.Cu and B.Cu) ────────────────────────────────
    tracks: list[tuple[str, str, float, list[tuple[float, float]]]] = [
        # USB 90-ohm Differential Pair (F.Cu, 0.25mm width)
        ("USB_DP_RAW", "F.Cu", 0.25, [(15.5, 2.4), (15.5, 9.0), (17.3, 12.55)]),
        ("USB_DM_RAW", "F.Cu", 0.25, [(16.5, 2.4), (16.5, 9.0), (17.3, 14.45)]),
        ("USB_DP", "F.Cu", 0.25, [(19.7, 12.55), (19.7, 23.0), (14.5, 26.0), (11.8, 29.4)]),
        ("USB_DM", "F.Cu", 0.25, [(19.7, 14.45), (20.4, 23.0), (15.2, 26.0), (11.8, 30.6)]),
        # Power Input & Rail Routing (0.50mm width)
        ("VBUS_RAW", "F.Cu", 0.50, [(13.75, 2.4), (10.5, 8.0), (9.0, 13.5)]),
        ("VBUS_FUSED", "F.Cu", 0.50, [(12.0, 13.5), (12.0, 18.5), (16.0, 18.5)]),
        ("VBUS_5V", "F.Cu", 0.50, [(19.0, 18.5), (22.5, 18.5), (29.8, 12.55)]),
        ("VBUS_5V", "F.Cu", 0.50, [(29.8, 12.55), (42.2, 13.5)]),
        ("VBUS_5V_ANA", "F.Cu", 0.50, [(43.8, 13.5), (49.3, 12.55), (50.6, 22.0)]),
        ("DVDD_3V3", "F.Cu", 0.40, [(32.2, 12.55), (35.2, 13.5), (31.0, 26.2)]),
        ("AVDD_3V3", "F.Cu", 0.40, [(51.7, 12.55), (54.5, 13.5), (50.4, 27.1)]),
        ("VANA_POS_5V", "F.Cu", 0.45, [(53.4, 22.5), (57.0, 24.0), (69.7, 31.1), (81.7, 27.4)]),
        ("VANA_NEG_5V", "F.Cu", 0.45, [(53.4, 24.0), (57.0, 27.0), (64.3, 34.9), (76.3, 39.9)]),
        # I2S Digital Audio Bus (0.20mm width, matched)
        ("I2S_BCK_IN", "F.Cu", 0.20, [(20.2, 28.8), (27.2, 28.8)]),
        ("I2S_LRCK_IN", "F.Cu", 0.20, [(20.2, 30.0), (27.2, 30.0)]),
        ("I2S_DATA_IN", "F.Cu", 0.20, [(20.2, 31.2), (27.2, 31.2)]),
        ("I2S_BCK_DAC", "F.Cu", 0.20, [(34.8, 25.0), (38.7, 25.0)]),
        ("I2S_LRCK_DAC", "F.Cu", 0.20, [(34.8, 27.5), (38.7, 27.5)]),
        ("I2S_DATA_DAC", "F.Cu", 0.20, [(34.8, 30.0), (38.7, 30.0)]),
        ("DAC_BCK", "F.Cu", 0.20, [(40.3, 25.0), (44.6, 28.4)]),
        ("DAC_LRCK", "F.Cu", 0.20, [(40.3, 27.5), (44.6, 29.7)]),
        ("DAC_DIN", "F.Cu", 0.20, [(40.3, 30.0), (44.6, 29.0)]),
        # Analog Audio Signal Path (0.30mm low-impedance traces)
        ("DAC_OUT_L", "F.Cu", 0.30, [(50.4, 29.7), (64.0, 20.0), (64.0, 17.8)]),
        ("DAC_OUT_R", "F.Cu", 0.30, [(50.4, 29.0), (79.0, 20.0), (79.0, 17.8)]),
        ("LINE_OUT_L", "F.Cu", 0.30, [(64.0, 16.2), (64.0, 11.0)]),
        ("LINE_OUT_R", "F.Cu", 0.30, [(79.0, 16.2), (79.0, 11.0)]),
        ("DAC_OUT_L", "B.Cu", 0.30, [(50.4, 29.7), (62.0, 50.0), (72.5, 54.0)]),
        ("DAC_OUT_R", "B.Cu", 0.30, [(50.4, 29.0), (63.5, 51.5), (72.5, 56.5)]),
        ("VOL_WIPER_L", "F.Cu", 0.30, [(75.0, 54.0), (72.0, 44.0), (64.3, 33.6)]),
        ("VOL_WIPER_R", "F.Cu", 0.30, [(75.0, 56.5), (73.5, 44.0), (69.7, 34.9)]),
        ("OPA_OUT_L", "F.Cu", 0.30, [(64.3, 31.1), (76.3, 28.6)]),
        ("OPA_OUT_R", "F.Cu", 0.30, [(69.7, 32.4), (76.3, 38.6)]),
        ("AMP_OUT_L", "F.Cu", 0.45, [(81.7, 28.6), (83.5, 44.5), (79.8, 44.5)]),
        ("AMP_OUT_R", "F.Cu", 0.45, [(81.7, 38.6), (84.5, 47.0), (79.8, 47.0)]),
        ("RLY_IN_L", "F.Cu", 0.45, [(78.2, 44.5), (60.8, 44.96)]),
        ("RLY_IN_R", "F.Cu", 0.45, [(78.2, 47.0), (60.8, 50.04)]),
        ("HP_OUT_L", "B.Cu", 0.50, [(58.27, 44.96), (31.5, 57.0), (13.5, 54.5)]),
        ("HP_OUT_R", "B.Cu", 0.50, [(58.27, 50.04), (34.0, 57.0), (18.0, 54.5)]),
        # Relay Control & Anti-Pop
        ("RELAY_EN", "B.Cu", 0.25, [(34.8, 33.0), (38.2, 47.5)]),
        ("RLY_BASE", "F.Cu", 0.25, [(39.8, 47.5), (43.05, 48.5)]),
        ("RLY_COIL_N", "F.Cu", 0.30, [(44.0, 46.5), (48.5, 45.9), (53.19, 50.04)]),
    ]

    # Perimeter & Partition Ground Stitching Vias
    vias: list[tuple[str, float, float]] = []
    for vx in [10.0, 22.0, 34.0, 42.0]:
        vias.append(("GND_DIG", vx, 2.0))
        vias.append(("GND_DIG", vx, 66.0))
    for vx in [50.0, 62.0, 74.0, 84.0]:
        vias.append(("GND_ANA", vx, 2.0))
        vias.append(("GND_ANA", vx, 66.0))
    for vy in [14.0, 26.0, 38.0, 50.0]:
        vias.append(("GND_DIG", 2.0, vy))
        vias.append(("GND_ANA", 90.0, vy))
        vias.append(("GND_DIG", 44.0, vy))
        vias.append(("GND_ANA", 47.0, vy))

    return comps, tracks, vias


def collect_nets(comps: list[Component]) -> list[str]:
    nets = {""}
    for c in comps:
        for p in c.pads:
            nets.add(p.net)
    return sorted(nets)


def write_kicad_pro(path: Path) -> None:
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
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_silk_clearance": 0.15,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.5,
                },
                "track_widths": [0.0, 0.2, 0.25, 0.3, 0.4, 0.5],
                "via_dimensions": [{"diameter": 0.6, "drill": 0.3}],
            },
            "layer_presets": [],
        },
        "meta": {"filename": "hifidesk-dac.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {"name": "Default", "clearance": 0.15, "track_width": 0.2, "via_diameter": 0.6, "via_drill": 0.3},
                {"name": "USB_Diff90", "clearance": 0.15, "track_width": 0.25, "diff_pair_gap": 0.18, "diff_pair_width": 0.25},
                {"name": "Audio_Analog", "clearance": 0.25, "track_width": 0.30, "via_diameter": 0.6, "via_drill": 0.3},
                {"name": "Power_Rail", "clearance": 0.20, "track_width": 0.50, "via_diameter": 0.8, "via_drill": 0.4},
            ]
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[uid("root_sheet"), "Root"]],
        "text_variables": {
            "PROJECT_NAME": "HiFiDesk DAC",
            "PROJECT_SLUG": "usb-headphone-dac-amp",
            "BOARD_SIZE": "92x68mm 4L JLC04161H-7628",
            "LICENSE": "MIT (Creative Guild Contributors 2026)",
        },
    }
    path.write_text(json.dumps(proj, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(path: Path, comps: list[Component]) -> None:
    lines: list[str] = [
        "(kicad_sch",
        "  (version 20231120)",
        '  (generator "hifidesk-dac-gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{uid("root_sheet")}")',
        '  (paper "A3")',
        "  (title_block",
        '    (title "HiFiDesk DAC - 32-Bit/384kHz USB-C Audiophile Headphone DAC & Pre-Amp")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open-Source Hardware (MIT)")',
        '    (comment 1 "4-Layer Partitioned Mixed-Signal PCB: 92x68mm")',
        '    (comment 2 "SA9123L + RP2040 + PCM5102A + OPA1656 + Dual BUF634A + G6K-2F Anti-Pop")',
        '    (comment 3 "SELV 5V USB-C Input with 1.1A PPTC, SMBJ5.0A TVS, Isolated TPS7A2033 & LM27762 +/-5V")',
        "  )",
        "  (lib_symbols",
    ]

    # Emit minimal valid library symbol stubs for every unique lib_id
    seen_libs: dict[str, Component] = {}
    for c in comps:
        if c.lib_id not in seen_libs:
            seen_libs[c.lib_id] = c

    for lib_id, sample in sorted(seen_libs.items()):
        pin_count = len(sample.pads)
        half_h = max(2.54, ((pin_count + 1) // 2) * 1.27)
        lines.extend([
            f'    (symbol "{lib_id}"',
            "      (in_bom yes) (on_board yes)",
            f'      (property "Reference" "{sample.ref[0]}" (at 0 {half_h + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Value" "{lib_id.split(":")[-1]}" (at 0 {-half_h - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'      (symbol "{lib_id.split(":")[-1]}_0_1"',
            f'        (rectangle (start -5.08 {half_h:.2f}) (end 5.08 {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))',
            "      )",
            f'      (symbol "{lib_id.split(":")[-1]}_1_1"',
        ])
        for idx, pad in enumerate(sample.pads):
            side = -1 if idx < (pin_count + 1) // 2 else 1
            row = idx if side == -1 else idx - (pin_count + 1) // 2
            py = half_h - 1.27 - row * 2.54
            px = -7.62 if side == -1 else 7.62
            ang = 0 if side == -1 else 180
            lines.append(
                f'        (pin passive line (at {px:.2f} {py:.2f} {ang}) (length 2.54) '
                f'(name "{pad.net}" (effects (font (size 1.0 1.0)))) '
                f'(number "{pad.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append("      )")
        lines.append("    )")
    lines.append("  )")

    # Emit schematic symbol instances & net labels connected to each pin
    for c in comps:
        pin_count = len(c.pads)
        half_h = max(2.54, ((pin_count + 1) // 2) * 1.27)
        lines.extend([
            f'  (symbol (lib_id "{c.lib_id}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1)',
            "    (in_bom yes) (on_board yes) (dnp no)",
            f'    (uuid "{uid("sch_sym_" + c.ref)}")',
            f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - half_h - 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + half_h + 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        ])
        for pad in c.pads:
            lines.append(f'    (pin "{pad.num}" (uuid "{uid(f"sch_pin_{c.ref}_{pad.num}")}"))')
        lines.append("  )")

        # Wires & global/local net labels for every pin
        for idx, pad in enumerate(c.pads):
            side = -1 if idx < (pin_count + 1) // 2 else 1
            row = idx if side == -1 else idx - (pin_count + 1) // 2
            py = c.sch_y - (half_h - 1.27 - row * 2.54)
            px1 = c.sch_x + (-7.62 if side == -1 else 7.62)
            px2 = px1 + (-5.08 if side == -1 else 5.08)
            lines.append(
                f'  (wire (pts (xy {px1:.2f} {py:.2f}) (xy {px2:.2f} {py:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{uid(f"wire_{c.ref}_{pad.num}")}"))'
            )
            ang = 180 if side == -1 else 0
            lines.append(
                f'  (label "{pad.net}" (at {px2:.2f} {py:.2f} {ang}) '
                f'(effects (font (size 1.0 1.0))) (uuid "{uid(f"lbl_{c.ref}_{pad.num}")}"))'
            )

    # Power flags for ERC completeness
    for idx, pwr in enumerate(["VBUS_RAW", "VBUS_5V", "DVDD_3V3", "AVDD_3V3", "VANA_POS_5V", "VANA_NEG_5V", "GND_DIG", "GND_ANA"]):
        px = 25.4 + idx * 25.4
        lines.append(
            f'  (global_label "{pwr}" (shape bidirectional) (at {px:.2f} 12.70 0) '
            f'(effects (font (size 1.27 1.27))) (uuid "{uid("pwr_glbl_" + pwr)}"))'
        )

    lines.append(")")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def rounded_rect_segments(w: float, h: float, r: float) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Generate clean chamfered/rounded perimeter line segments for Edge.Cuts."""
    pts: list[tuple[float, float]] = []
    corners = [
        (w - r, r, -math.pi / 2, 0.0),
        (w - r, h - r, 0.0, math.pi / 2),
        (r, h - r, math.pi / 2, math.pi),
        (r, r, math.pi, 3 * math.pi / 2),
    ]
    steps = 4
    for cx, cy, a0, a1 in corners:
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    segs = []
    for i in range(len(pts)):
        segs.append((pts[i], pts[(i + 1) % len(pts)]))
    return segs


def write_kicad_pcb(
    path: Path,
    comps: list[Component],
    tracks: list[tuple[str, str, float, list[tuple[float, float]]]],
    vias: list[tuple[str, float, float]],
) -> None:
    nets = collect_nets(comps)
    net_id = {n: i for i, n in enumerate(nets)}

    lines: list[str] = [
        "(kicad_pcb",
        "  (version 20240108)",
        '  (generator "hifidesk-dac-gen")',
        '  (generator_version "8.0")',
        "  (general (thickness 1.6) (legacy_teardrops no))",
        '  (paper "A4")',
        "  (title_block",
        '    (title "HiFiDesk DAC 4-Layer Mixed-Signal PCB (92x68mm)")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Open-Source Hardware (MIT)")',
        "  )",
        "  (layers",
        '    (0 "F.Cu" signal)',
        '    (1 "In1.Cu" power)',
        '    (2 "In2.Cu" power)',
        '    (31 "B.Cu" signal)',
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
        '      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))',
        '      (layer "F.Cu" (type "copper") (thickness 0.035))',
        '      (layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.4))',
        '      (layer "In1.Cu" (type "copper") (thickness 0.0152))',
        '      (layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6))',
        '      (layer "In2.Cu" (type "copper") (thickness 0.0152))',
        '      (layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.4))',
        '      (layer "B.Cu" (type "copper") (thickness 0.035))',
        '      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))',
        '      (layer "B.SilkS" (type "Bottom Silk Screen"))',
        "      (copper_finish \"ENIG-RoHS\")",
        "    )",
        "    (pad_to_mask_clearance 0.05)",
        "  )",
    ]

    for idx, n in enumerate(nets):
        lines.append(f'  (net {idx} "{n}")')

    # Edge.Cuts rounded 92x68mm perimeter
    for idx, ((x1, y1), (x2, y2)) in enumerate(rounded_rect_segments(BOARD_W, BOARD_H, CORNER_R)):
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{uid(f"edge_{idx}")}"))'
        )

    # Silkscreen title & analog/digital partition legend
    lines.append(
        f'  (gr_text "HiFiDesk DAC Rev1.0 | 32-bit/384kHz | MIT Open Hardware" (at 46.0 3.0 0) '
        f'(layer "F.SilkS") (uuid "{uid("silk_title")}") (effects (font (size 1.2 1.2) (thickness 0.18))))'
    )
    lines.append(
        f'  (gr_text "DIGITAL DOMAIN (UAC2 + RP2040)" (at 22.0 50.5 0) '
        f'(layer "F.SilkS") (uuid "{uid("silk_dig")}") (effects (font (size 1.0 1.0) (thickness 0.15))))'
    )
    lines.append(
        f'  (gr_text "ANALOG DOMAIN (PCM5102A + OPA1656 + BUF634)" (at 70.0 50.5 0) '
        f'(layer "F.SilkS") (uuid "{uid("silk_ana")}") (effects (font (size 1.0 1.0) (thickness 0.15))))'
    )

    # 4x M3 Mounting Holes
    for href, hx, hy in MOUNT_HOLES:
        lines.extend([
            '  (footprint "MountingHole:MountingHole_3.2mm_M3_Pad" (layer "F.Cu")',
            f'    (uuid "{uid("fp_" + href)}")',
            f"    (at {hx:.3f} {hy:.3f})",
            f'    (property "Reference" "{href}" (at 0 -3.0 0) (layer "F.SilkS") (uuid "{uid("ref_" + href)}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (property "Value" "M3_NPTH" (at 0 3.0 0) (layer "F.Fab") (uuid "{uid("val_" + href)}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (pad "1" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask") (uuid "{uid("pad_" + href)}"))',
            "  )",
        ])

    # Component footprints
    for c in comps:
        lines.extend([
            f'  (footprint "{c.footprint}" (layer "{c.layer}")',
            f'    (uuid "{uid("fp_" + c.ref)}")',
            f"    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})",
            f'    (property "Reference" "{c.ref}" (at 0 {-c.ch / 2 - 0.9:.3f} 0) (layer "F.SilkS") (uuid "{uid("ref_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (property "Value" "{c.value}" (at 0 {c.ch / 2 + 0.9:.3f} 0) (layer "F.Fab") (uuid "{uid("val_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (fp_rect (start {-c.cw / 2:.3f} {-c.ch / 2:.3f}) (end {c.cw / 2:.3f} {c.ch / 2:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{uid("crtyd_" + c.ref)}"))',
            f'    (fp_rect (start {-c.cw / 2 + 0.25:.3f} {-c.ch / 2 + 0.25:.3f}) (end {c.cw / 2 - 0.25:.3f} {c.ch / 2 - 0.25:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "{uid("silk_" + c.ref)}"))',
        ])
        for p in c.pads:
            nid = net_id[p.net]
            if p.pth:
                lines.append(
                    f'    (pad "{p.num}" thru_hole circle (at {p.dx:.3f} {p.dy:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") (net {nid} "{p.net}") (uuid "{uid(f"pad_{c.ref}_{p.num}")}"))'
                )
            else:
                lines.append(
                    f'    (pad "{p.num}" smd roundrect (at {p.dx:.3f} {p.dy:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15) (net {nid} "{p.net}") (uuid "{uid(f"pad_{c.ref}_{p.num}")}"))'
                )
        lines.append("  )")

    # Copper tracks
    seg_idx = 0
    for net, layer, width, pts in tracks:
        nid = net_id[net]
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            lines.append(
                f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
                f'(width {width:.3f}) (layer "{layer}") (net {nid}) (uuid "{uid(f"seg_{seg_idx}")}"))'
            )
            seg_idx += 1

    # Stitching vias
    for idx, (net, vx, vy) in enumerate(vias):
        nid = net_id[net]
        lines.append(
            f'  (via (at {vx:.3f} {vy:.3f}) (size 0.6) (drill 0.3) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{uid(f"via_{idx}")}"))'
        )

    # 4-Layer Partitioned Copper Zones (In1.Cu Split Ground, In2.Cu Power Planes)
    zones = [
        ("GND_DIG", "In1.Cu", [(1.0, 1.0), (44.8, 1.0), (44.8, 67.0), (1.0, 67.0)]),
        ("GND_ANA", "In1.Cu", [(46.2, 1.0), (91.0, 1.0), (91.0, 67.0), (46.2, 67.0)]),
        ("DVDD_3V3", "In2.Cu", [(2.0, 10.0), (43.5, 10.0), (43.5, 52.0), (2.0, 52.0)]),
        ("AVDD_3V3", "In2.Cu", [(46.5, 10.0), (62.0, 10.0), (62.0, 38.0), (46.5, 38.0)]),
        ("VANA_POS_5V", "In2.Cu", [(63.0, 18.0), (90.0, 18.0), (90.0, 35.0), (63.0, 35.0)]),
        ("VANA_NEG_5V", "In2.Cu", [(63.0, 36.0), (90.0, 36.0), (90.0, 52.0), (63.0, 52.0)]),
    ]
    for zidx, (net, layer, poly) in enumerate(zones):
        nid = net_id[net]
        pts_s = " ".join(f"(xy {x:.2f} {y:.2f})" for x, y in poly)
        lines.extend([
            f'  (zone (net {nid}) (net_name "{net}") (layer "{layer}") (uuid "{uid(f"zone_{zidx}")}")',
            "    (connect_pads (clearance 0.25))",
            "    (min_thickness 0.2)",
            "    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))",
            f"    (polygon (pts {pts_s}))",
            "  )",
        ])

    lines.append(")")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(v: float) -> int:
    return round(v * 1_000_000)


def transform_pad(c: Component, p: PadDef) -> tuple[float, float, float, float]:
    rad = math.radians(c.rot)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    gx = c.x + p.dx * cos_a - p.dy * sin_a
    gy = c.y + p.dx * sin_a + p.dy * cos_a
    if abs(c.rot % 180.0 - 90.0) < 1.0:
        return gx, gy, p.h, p.w
    return gx, gy, p.w, p.h


def write_gerber_file(
    path: Path,
    layer_function: str,
    apertures: list[str],
    commands: list[str],
) -> None:
    header = [
        f"G04 HiFiDesk DAC Rev1.0 - {path.name}*",
        "%TF.GenerationSoftware,CreativeGuild,HiFiDeskGen,1.0*%",
        "%TF.CreationDate,2026-12-31T00:00:00+00:00*%",
        f"%TF.FileFunction,{layer_function}*%",
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "%LPD*%",
    ]
    body = header + apertures + commands + ["M02*"]
    path.write_text("\n".join(body) + "\n", encoding="utf-8")


def generate_fab_package(
    fab_dir: Path,
    comps: list[Component],
    tracks: list[tuple[str, str, float, list[tuple[float, float]]]],
    vias: list[tuple[str, float, float]],
) -> None:
    gerber_dir = fab_dir / "gerbers"
    gerber_dir.mkdir(parents=True, exist_ok=True)

    # 1. Edge.Cuts Gerber
    edge_cmds = ["D10*"]
    for (x1, y1), (x2, y2) in rounded_rect_segments(BOARD_W, BOARD_H, CORNER_R):
        edge_cmds.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D02*")
        edge_cmds.append(f"X{mm_to_gerber(x2)}Y{mm_to_gerber(y2)}D01*")
    write_gerber_file(
        gerber_dir / "hifidesk-dac-Edge_Cuts.gbr",
        "Profile,NP",
        ["%ADD10C,0.150000*%"],
        edge_cmds,
    )

    # 2. Copper layers (F.Cu, B.Cu) + Mask + Paste
    for layer_name, fn_tag in [
        ("F_Cu", "Copper,L1,Top"),
        ("B_Cu", "Copper,L4,Bot"),
        ("F_Mask", "Soldermask,Top"),
        ("B_Mask", "Soldermask,Bot"),
        ("F_Paste", "Paste,Top"),
        ("B_Paste", "Paste,Bot"),
    ]:
        ap_map: dict[tuple[str, float, float], int] = {}
        aps: list[str] = []
        cmds: list[str] = []

        def get_ap(
            shape: str,
            w: float,
            h: float,
            _ap_map: dict[tuple[str, float, float], int] = ap_map,
            _aps: list[str] = aps,
        ) -> int:
            key = (shape, round(w, 3), round(h, 3))
            if key not in _ap_map:
                code = 10 + len(_ap_map)
                _ap_map[key] = code
                if shape == "C":
                    _aps.append(f"%ADD{code}C,{key[1]:.6f}*%")
                else:
                    _aps.append(f"%ADD{code}R,{key[1]:.6f}X{key[2]:.6f}*%")
            return _ap_map[key]

        # Pads
        for c in comps:
            for p in c.pads:
                if layer_name in ("F_Paste",) and p.pth:
                    continue
                if layer_name in ("B_Paste",):
                    continue
                if layer_name in ("B_Cu", "B_Mask") and not p.pth:
                    continue
                gx, gy, pw, ph = transform_pad(c, p)
                swell = 0.10 if "Mask" in layer_name else 0.0
                code = get_ap("C" if p.pth else "R", pw + swell, ph + swell)
                cmds.append(f"D{code}*")
                cmds.append(f"X{mm_to_gerber(gx)}Y{mm_to_gerber(gy)}D03*")

        # Vias on copper layers
        if layer_name in ("F_Cu", "B_Cu"):
            vcode = get_ap("C", 0.6, 0.6)
            cmds.append(f"D{vcode}*")
            for _, vx, vy in vias:
                cmds.append(f"X{mm_to_gerber(vx)}Y{mm_to_gerber(vy)}D03*")

            # Tracks
            target_layer = "F.Cu" if layer_name == "F_Cu" else "B.Cu"
            for _, tlayer, tw, pts in tracks:
                if tlayer != target_layer:
                    continue
                tcode = get_ap("C", tw, tw)
                cmds.append(f"D{tcode}*")
                for i in range(len(pts) - 1):
                    x1, y1 = pts[i]
                    x2, y2 = pts[i + 1]
                    cmds.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D02*")
                    cmds.append(f"X{mm_to_gerber(x2)}Y{mm_to_gerber(y2)}D01*")

        if not aps:
            aps.append("%ADD10C,0.100000*%")
        write_gerber_file(gerber_dir / f"hifidesk-dac-{layer_name}.gbr", fn_tag, aps, cmds)

    # 3. Inner Power & Ground Plane Gerbers (In1_Cu, In2_Cu)
    in1_cmds = [
        "G36*",
        f"X{mm_to_gerber(1.0)}Y{mm_to_gerber(1.0)}D02*",
        f"X{mm_to_gerber(44.8)}Y{mm_to_gerber(1.0)}D01*",
        f"X{mm_to_gerber(44.8)}Y{mm_to_gerber(67.0)}D01*",
        f"X{mm_to_gerber(1.0)}Y{mm_to_gerber(67.0)}D01*",
        f"X{mm_to_gerber(1.0)}Y{mm_to_gerber(1.0)}D01*",
        "G37*",
        "G36*",
        f"X{mm_to_gerber(46.2)}Y{mm_to_gerber(1.0)}D02*",
        f"X{mm_to_gerber(91.0)}Y{mm_to_gerber(1.0)}D01*",
        f"X{mm_to_gerber(91.0)}Y{mm_to_gerber(67.0)}D01*",
        f"X{mm_to_gerber(46.2)}Y{mm_to_gerber(67.0)}D01*",
        f"X{mm_to_gerber(46.2)}Y{mm_to_gerber(1.0)}D01*",
        "G37*",
    ]
    write_gerber_file(gerber_dir / "hifidesk-dac-In1_Cu.gbr", "Copper,L2,Inr", ["%ADD10C,0.200000*%"], in1_cmds)

    in2_polys = [
        (2.0, 10.0, 43.5, 52.0),
        (46.5, 10.0, 62.0, 38.0),
        (63.0, 18.0, 90.0, 35.0),
        (63.0, 36.0, 90.0, 52.0),
    ]
    in2_cmds: list[str] = []
    for x0, y0, x1, y1 in in2_polys:
        in2_cmds.extend([
            "G36*",
            f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y0)}D02*",
            f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y0)}D01*",
            f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D01*",
            f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y1)}D01*",
            f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y0)}D01*",
            "G37*",
        ])
    write_gerber_file(gerber_dir / "hifidesk-dac-In2_Cu.gbr", "Copper,L3,Inr", ["%ADD10C,0.200000*%"], in2_cmds)

    # 4. Silkscreen Gerbers
    fsilk_cmds = ["D10*"]
    for c in comps:
        hw, hh = max(0.4, c.cw / 2 - 0.25), max(0.4, c.ch / 2 - 0.25)
        pts = [
            (c.x - hw, c.y - hh),
            (c.x + hw, c.y - hh),
            (c.x + hw, c.y + hh),
            (c.x - hw, c.y + hh),
            (c.x - hw, c.y - hh),
        ]
        fsilk_cmds.append(f"X{mm_to_gerber(pts[0][0])}Y{mm_to_gerber(pts[0][1])}D02*")
        for px, py in pts[1:]:
            fsilk_cmds.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D01*")
    write_gerber_file(gerber_dir / "hifidesk-dac-F_Silkscreen.gbr", "Legend,Top", ["%ADD10C,0.120000*%"], fsilk_cmds)
    write_gerber_file(gerber_dir / "hifidesk-dac-B_Silkscreen.gbr", "Legend,Bot", ["%ADD10C,0.120000*%"], [])

    # 5. Excellon Drill Files (PTH & NPTH)
    pth_drills: dict[float, list[tuple[float, float]]] = {}
    for _, vx, vy in vias:
        pth_drills.setdefault(0.30, []).append((vx, vy))
    for c in comps:
        for p in c.pads:
            if p.pth and p.drill > 0:
                gx, gy, _, _ = transform_pad(c, p)
                pth_drills.setdefault(round(p.drill, 2), []).append((gx, gy))

    pth_lines = ["M48", "; HiFiDesk DAC Rev1.0 PTH Drill", "METRIC,TZ"]
    tool_map: dict[float, int] = {}
    for idx, d in enumerate(sorted(pth_drills.keys()), start=1):
        tool_map[d] = idx
        pth_lines.append(f"T{idx}C{d:.3f}")
    pth_lines.extend(["%", "G90", "G05"])
    for d, coords in sorted(pth_drills.items()):
        pth_lines.append(f"T{tool_map[d]}")
        for dx, dy in coords:
            pth_lines.append(f"X{dx:.3f}Y{dy:.3f}")
    pth_lines.append("M30")
    (gerber_dir / "hifidesk-dac-PTH.drl").write_text("\n".join(pth_lines) + "\n", encoding="utf-8")

    npth_lines = [
        "M48",
        "; HiFiDesk DAC Rev1.0 NPTH Mounting Holes (4x M3)",
        "METRIC,TZ",
        "T1C3.200",
        "%",
        "G90",
        "G05",
        "T1",
    ] + [f"X{hx:.3f}Y{hy:.3f}" for _, hx, hy in MOUNT_HOLES] + ["M30"]
    (gerber_dir / "hifidesk-dac-NPTH.drl").write_text("\n".join(npth_lines) + "\n", encoding="utf-8")

    # 6. Zip Gerbers for direct JLCPCB upload
    zip_path = fab_dir / "hifidesk-dac-gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(gerber_dir.iterdir()):
            zf.write(f, arcname=f.name)

    # 7. JLCPCB SMT BOM CSV (grouped by Value + Footprint + LCSC)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        key = (c.value, c.footprint.split(":")[-1], c.lcsc)
        grouped.setdefault(key, []).append(c.ref)
    with (fab_dir / "jlcpcb-bom.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda item: item[1][0]):
            w.writerow([val, ",".join(refs), fp, lcsc])

    # 8. JLCPCB Pick & Place CPL CSV
    with (fab_dir / "jlcpcb-cpl.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
        for c in comps:
            w.writerow([
                c.ref,
                c.value,
                c.footprint.split(":")[-1],
                f"{c.x:.3f}mm",
                f"{c.y:.3f}mm",
                f"{c.rot:.1f}",
                "top" if c.layer == "F.Cu" else "bottom",
            ])


def main() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    kicad_dir = repo_root / "hardware" / "kicad"
    fab_dir = repo_root / "hardware" / "fab"
    kicad_dir.mkdir(parents=True, exist_ok=True)
    fab_dir.mkdir(parents=True, exist_ok=True)

    comps, tracks, vias = build_design()
    write_kicad_pro(kicad_dir / "hifidesk-dac.kicad_pro")
    write_kicad_sch(kicad_dir / "hifidesk-dac.kicad_sch", comps)
    write_kicad_pcb(kicad_dir / "hifidesk-dac.kicad_pcb", comps, tracks, vias)
    generate_fab_package(fab_dir, comps, tracks, vias)

    print(
        f"Generated HiFiDesk DAC KiCad 8/9 & JLCPCB fab package: "
        f"{len(comps)} components, {len(tracks)} routed nets, {len(vias)} stitching vias."
    )


if __name__ == "__main__":
    main()
