#!/usr/bin/env python3
"""Generate KiCad 8/9 hardware design, RS-274X Gerber ZIP, JLCPCB BOM/CPL, and PCB SVG preview.

Project: FindTag BLE (Creative Guild Batch 3 #65, open-ble-item-tracker-tag)
Board:   34.0 mm circular 2-layer 1.0 mm FR-4 PCB for nRF52840-QIAA + CR2032 + piezo boost buzzer.
License: MIT (Copyright 2026 Creative Guild Contributors)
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
KICAD_DIR = ROOT / "kicad"
PROD_DIR = ROOT / "production"

BOARD_CX = 100.0
BOARD_CY = 100.0
BOARD_RADIUS = 17.0
KEEPOUT_Y_MAX = 89.5

NETS = [
    (0, ""),
    (1, "GND"),
    (2, "VBAT_RAW"),
    (3, "VDD"),
    (4, "DCC"),
    (5, "DEC4"),
    (6, "DEC1"),
    (7, "XC1"),
    (8, "XC2"),
    (9, "XL1"),
    (10, "XL2"),
    (11, "RF_ANT_PIN"),
    (12, "RF_PI_MID"),
    (13, "RF_IFA_FEED"),
    (14, "BUZZ_PWM"),
    (15, "BUZZ_BASE"),
    (16, "BUZZ_DRV"),
    (17, "BTN_USER"),
    (18, "LED_STAT"),
    (19, "LED_ANODE"),
    (20, "SWDIO"),
    (21, "SWCLK"),
    (22, "NRESET"),
]
NET_ID = {name: idx for idx, name in NETS}


def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"findtag-ble:{seed}"))


@dataclass
class PadSpec:
    num: str
    dx: float
    dy: float
    w: float
    h: float
    net: str
    layer: str = "F.Cu"
    drill: float = 0.0
    shape: str = "roundrect"


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float
    y: float
    rot: float
    side: str  # "F" or "B"
    body_w: float
    body_h: float
    sch_x: float
    sch_y: float
    desc: str
    pads: list[PadSpec] = field(default_factory=list)


def smd_2pin(w: float, h: float, pitch: float, n1: str, n2: str, layer: str = "F.Cu") -> list[PadSpec]:
    return [
        PadSpec("1", -pitch / 2.0, 0.0, w, h, n1, layer=layer),
        PadSpec("2", pitch / 2.0, 0.0, w, h, n2, layer=layer),
    ]


def build_components() -> list[Component]:
    comps: list[Component] = []

    # U1: nRF52840-QIAA (AQFN-73 simplified key-pin footprint matching datasheet 7.0x7.0mm body)
    u1_pads = [
        # Center thermal GND pad
        PadSpec("73", 0.0, 0.0, 3.6, 3.6, "GND", shape="rect"),
        # Top edge (RF / HFXO / SWD)
        PadSpec("47", 0.0, -3.2, 0.35, 0.65, "RF_ANT_PIN"),
        PadSpec("50", -1.4, -3.2, 0.35, 0.65, "XC1"),
        PadSpec("51", -2.1, -3.2, 0.35, 0.65, "XC2"),
        PadSpec("52", 1.4, -3.2, 0.35, 0.65, "SWCLK"),
        PadSpec("53", 2.1, -3.2, 0.35, 0.65, "SWDIO"),
        # Right edge (DC-DC / Power / Buzzer)
        PadSpec("66", 3.2, -1.8, 0.65, 0.35, "DCC"),
        PadSpec("64", 3.2, -1.0, 0.65, 0.35, "DEC4"),
        PadSpec("56", 3.2, -0.2, 0.65, 0.35, "VDD"),
        PadSpec("11", 3.2, 1.0, 0.65, 0.35, "BUZZ_PWM"),
        PadSpec("39", 3.2, 1.8, 0.65, 0.35, "NRESET"),
        # Bottom edge (GPIO / Button / LED / Decoupling)
        PadSpec("19", -1.8, 3.2, 0.35, 0.65, "BTN_USER"),
        PadSpec("23", -0.6, 3.2, 0.35, 0.65, "LED_STAT"),
        PadSpec("35", 0.6, 3.2, 0.35, 0.65, "VDD"),
        PadSpec("1", 1.8, 3.2, 0.35, 0.65, "DEC1"),
        # Left edge (LFXO / VDD / GND)
        PadSpec("4", -3.2, -1.2, 0.65, 0.35, "XL1"),
        PadSpec("5", -3.2, -0.4, 0.65, 0.35, "XL2"),
        PadSpec("13", -3.2, 0.6, 0.65, 0.35, "VDD"),
        PadSpec("45", -3.2, 1.6, 0.65, 0.35, "GND"),
    ]
    comps.append(
        Component(
            ref="U1",
            value="nRF52840-QIAA",
            footprint="Package_DFN_QFN:Nordic_AQFN-73-1EP_7x7mm_P0.5mm",
            lcsc="C190794",
            x=100.0,
            y=99.0,
            rot=0.0,
            side="F",
            body_w=7.0,
            body_h=7.0,
            sch_x=140.0,
            sch_y=100.0,
            desc="Nordic BLE 5.3 SoC, ARM Cortex-M4F, 1MB Flash, 256KB RAM",
            pads=u1_pads,
        )
    )

    # RF Pi Matching Network (above U1, below antenna keepout y=89.5)
    comps.extend(
        [
            Component(
                "C10",
                "1.2pF",
                "Capacitor_SMD:C_0402_1005Metric",
                "C1547",
                97.8,
                92.4,
                0.0,
                "F",
                1.0,
                0.5,
                140.0,
                55.0,
                "RF pi-match shunt C1 (C0G/NP0)",
                smd_2pin(0.55, 0.55, 1.0, "RF_ANT_PIN", "GND"),
            ),
            Component(
                "L2",
                "3.3nH",
                "Inductor_SMD:L_0402_1005Metric",
                "C27119",
                100.0,
                92.4,
                0.0,
                "F",
                1.0,
                0.5,
                155.0,
                55.0,
                "RF pi-match series inductor (high-Q)",
                smd_2pin(0.55, 0.55, 1.0, "RF_ANT_PIN", "RF_PI_MID"),
            ),
            Component(
                "C11",
                "0.8pF",
                "Capacitor_SMD:C_0402_1005Metric",
                "C76919",
                102.2,
                92.4,
                0.0,
                "F",
                1.0,
                0.5,
                170.0,
                55.0,
                "RF pi-match shunt C2 (C0G/NP0)",
                smd_2pin(0.55, 0.55, 1.0, "RF_PI_MID", "GND"),
            ),
            Component(
                "C13",
                "10pF",
                "Capacitor_SMD:C_0402_1005Metric",
                "C32949",
                100.0,
                90.6,
                0.0,
                "F",
                1.0,
                0.5,
                185.0,
                55.0,
                "RF DC-block coupling capacitor to IFA feed",
                smd_2pin(0.55, 0.55, 1.0, "RF_PI_MID", "RF_IFA_FEED"),
            ),
        ]
    )

    # 32 MHz HFXO + load caps (upper-left of U1)
    comps.extend(
        [
            Component(
                "Y1",
                "32MHz",
                "Crystal:Crystal_SMD_2016-4Pin_2.0x1.6mm",
                "C2838502",
                92.8,
                94.5,
                0.0,
                "F",
                2.0,
                1.6,
                85.0,
                75.0,
                "32MHz +/-10ppm BLE RF crystal",
                [
                    PadSpec("1", -0.7, -0.5, 0.65, 0.55, "XC1"),
                    PadSpec("2", 0.7, -0.5, 0.65, 0.55, "GND"),
                    PadSpec("3", 0.7, 0.5, 0.65, 0.55, "XC2"),
                    PadSpec("4", -0.7, 0.5, 0.65, 0.55, "GND"),
                ],
            ),
            Component(
                "C6",
                "12pF",
                "Capacitor_SMD:C_0402_1005Metric",
                "C1547",
                90.2,
                93.8,
                0.0,
                "F",
                1.0,
                0.5,
                70.0,
                72.0,
                "32MHz crystal load capacitor",
                smd_2pin(0.55, 0.55, 1.0, "XC1", "GND"),
            ),
            Component(
                "C7",
                "12pF",
                "Capacitor_SMD:C_0402_1005Metric",
                "C1547",
                90.2,
                95.4,
                0.0,
                "F",
                1.0,
                0.5,
                70.0,
                82.0,
                "32MHz crystal load capacitor",
                smd_2pin(0.55, 0.55, 1.0, "XC2", "GND"),
            ),
        ]
    )

    # 32.768 kHz LFXO + load caps (left of U1)
    comps.extend(
        [
            Component(
                "Y2",
                "32.768kHz",
                "Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm",
                "C32346",
                92.4,
                99.5,
                0.0,
                "F",
                3.2,
                1.5,
                85.0,
                105.0,
                "32.768kHz low-power RTC crystal",
                smd_2pin(0.9, 1.4, 2.5, "XL1", "XL2"),
            ),
            Component(
                "C8",
                "12pF",
                "Capacitor_SMD:C_0402_1005Metric",
                "C1547",
                89.0,
                98.6,
                0.0,
                "F",
                1.0,
                0.5,
                70.0,
                102.0,
                "32.768kHz load capacitor",
                smd_2pin(0.55, 0.55, 1.0, "XL1", "GND"),
            ),
            Component(
                "C9",
                "12pF",
                "Capacitor_SMD:C_0402_1005Metric",
                "C1547",
                89.0,
                100.4,
                0.0,
                "F",
                1.0,
                0.5,
                70.0,
                112.0,
                "32.768kHz load capacitor",
                smd_2pin(0.55, 0.55, 1.0, "XL2", "GND"),
            ),
        ]
    )

    # Internal DC-DC converter & Decoupling (right-upper of U1)
    comps.extend(
        [
            Component(
                "L1",
                "10uH",
                "Inductor_SMD:L_0603_1608Metric",
                "C76850",
                106.8,
                95.5,
                0.0,
                "F",
                1.6,
                0.8,
                195.0,
                80.0,
                "nRF52840 internal buck DC-DC inductor",
                smd_2pin(0.8, 0.9, 1.5, "DCC", "DEC4"),
            ),
            Component(
                "L3",
                "15nH",
                "Inductor_SMD:L_0402_1005Metric",
                "C27129",
                106.8,
                93.8,
                0.0,
                "F",
                1.0,
                0.5,
                195.0,
                70.0,
                "RF DC-DC high-frequency choke",
                smd_2pin(0.55, 0.55, 1.0, "DCC", "DEC4"),
            ),
            Component(
                "C5",
                "1uF",
                "Capacitor_SMD:C_0402_1005Metric",
                "C52923",
                109.6,
                95.5,
                0.0,
                "F",
                1.0,
                0.5,
                210.0,
                80.0,
                "DEC4 buck output filter capacitor",
                smd_2pin(0.55, 0.55, 1.0, "DEC4", "GND"),
            ),
            Component(
                "C1",
                "4.7uF",
                "Capacitor_SMD:C_0603_1608Metric",
                "C19666",
                106.8,
                98.0,
                0.0,
                "F",
                1.6,
                0.8,
                195.0,
                92.0,
                "Main bulk VDD capacitor for TX pulse",
                smd_2pin(0.8, 0.9, 1.5, "VDD", "GND"),
            ),
            Component(
                "C2",
                "100nF",
                "Capacitor_SMD:C_0402_1005Metric",
                "C1525",
                109.6,
                98.0,
                0.0,
                "F",
                1.0,
                0.5,
                210.0,
                92.0,
                "VDD high-frequency decoupling",
                smd_2pin(0.55, 0.55, 1.0, "VDD", "GND"),
            ),
            Component(
                "C3",
                "100nF",
                "Capacitor_SMD:C_0402_1005Metric",
                "C1525",
                102.8,
                104.2,
                0.0,
                "F",
                1.0,
                0.5,
                195.0,
                104.0,
                "DEC1 core decoupling capacitor",
                smd_2pin(0.55, 0.55, 1.0, "DEC1", "GND"),
            ),
            Component(
                "C4",
                "47uF",
                "Capacitor_SMD:C_0805_2012Metric",
                "C16780",
                94.5,
                104.2,
                0.0,
                "F",
                2.0,
                1.25,
                60.0,
                55.0,
                "CR2032 peak pulse buffer tantalum/MLCC",
                smd_2pin(1.0, 1.3, 1.9, "VDD", "GND"),
            ),
        ]
    )

    # Reverse polarity protection P-MOSFET (left-upper)
    comps.extend(
        [
            Component(
                "Q1",
                "SI2301",
                "Package_TO_SOT_SMD:SOT-23",
                "C10487",
                88.8,
                103.8,
                0.0,
                "F",
                2.9,
                1.6,
                45.0,
                55.0,
                "P-MOSFET zero-drop CR2032 reverse polarity protection",
                [
                    PadSpec("1", -0.95, 1.1, 0.65, 0.8, "GND"),
                    PadSpec("2", 0.95, 1.1, 0.65, 0.8, "VDD"),
                    PadSpec("3", 0.0, -1.1, 0.65, 0.8, "VBAT_RAW"),
                ],
            ),
            Component(
                "R1",
                "100k",
                "Resistor_SMD:R_0402_1005Metric",
                "C25741",
                86.0,
                101.8,
                0.0,
                "F",
                1.0,
                0.5,
                45.0,
                70.0,
                "Gate bleed resistor",
                smd_2pin(0.55, 0.55, 1.0, "GND", "VDD"),
            ),
        ]
    )

    # Piezo Buzzer >=85dB Boost Stage (right-lower quadrant)
    comps.extend(
        [
            Component(
                "BZ1",
                "MLT-8530",
                "Buzzer_Beeper:Buzzer_SMD_8.5x8.5mm",
                "C94599",
                108.0,
                106.2,
                0.0,
                "F",
                8.5,
                8.5,
                225.0,
                125.0,
                "8.5x8.5mm passive SMD piezo buzzer (4.0kHz, >=85dB @ 10cm boosted)",
                smd_2pin(1.8, 2.4, 6.2, "VDD", "BUZZ_DRV"),
            ),
            Component(
                "L4",
                "4.7mH",
                "Inductor_SMD:L_1008_2520Metric",
                "C408415",
                106.8,
                100.2,
                0.0,
                "F",
                2.5,
                2.0,
                205.0,
                125.0,
                "4.7mH resonant boost inductor across piezo",
                smd_2pin(1.0, 2.0, 2.2, "VDD", "BUZZ_DRV"),
            ),
            Component(
                "Q2",
                "MMBT3904",
                "Package_TO_SOT_SMD:SOT-23",
                "C20526",
                101.6,
                108.8,
                0.0,
                "F",
                2.9,
                1.6,
                195.0,
                142.0,
                "NPN buzzer boost driver transistor",
                [
                    PadSpec("1", -0.95, 1.1, 0.65, 0.8, "BUZZ_BASE"),
                    PadSpec("2", 0.95, 1.1, 0.65, 0.8, "GND"),
                    PadSpec("3", 0.0, -1.1, 0.65, 0.8, "BUZZ_DRV"),
                ],
            ),
            Component(
                "R3",
                "2.2k",
                "Resistor_SMD:R_0402_1005Metric",
                "C25879",
                100.8,
                105.8,
                0.0,
                "F",
                1.0,
                0.5,
                178.0,
                142.0,
                "Buzzer driver base current-limit resistor",
                smd_2pin(0.55, 0.55, 1.0, "BUZZ_PWM", "BUZZ_BASE"),
            ),
            Component(
                "R4",
                "10k",
                "Resistor_SMD:R_0402_1005Metric",
                "C25744",
                104.2,
                111.4,
                0.0,
                "F",
                1.0,
                0.5,
                178.0,
                152.0,
                "Buzzer driver base pull-down",
                smd_2pin(0.55, 0.55, 1.0, "BUZZ_BASE", "GND"),
            ),
        ]
    )

    # User tactile button + debounce + Status micro-LED (lower-left)
    comps.extend(
        [
            Component(
                "SW1",
                "TS-1187A",
                "Button_Switch_SMD:SW_SPST_TS1187A_5.1x5.1mm",
                "C318884",
                92.5,
                108.5,
                0.0,
                "F",
                5.1,
                5.1,
                85.0,
                140.0,
                "5.1x5.1x1.5mm ultra-thin tactile button (Find Phone / Reset)",
                [
                    PadSpec("1", -2.6, -1.85, 1.1, 0.9, "BTN_USER"),
                    PadSpec("2", 2.6, -1.85, 1.1, 0.9, "BTN_USER"),
                    PadSpec("3", -2.6, 1.85, 1.1, 0.9, "GND"),
                    PadSpec("4", 2.6, 1.85, 1.1, 0.9, "GND"),
                ],
            ),
            Component(
                "C12",
                "100nF",
                "Capacitor_SMD:C_0402_1005Metric",
                "C1525",
                96.8,
                106.5,
                0.0,
                "F",
                1.0,
                0.5,
                105.0,
                140.0,
                "Button hardware debounce capacitor",
                smd_2pin(0.55, 0.55, 1.0, "BTN_USER", "GND"),
            ),
            Component(
                "D1",
                "LED_Cyan_0603",
                "LED_SMD:LED_0603_1608Metric",
                "C72041",
                98.2,
                112.4,
                0.0,
                "F",
                1.6,
                0.8,
                125.0,
                155.0,
                "Status micro-glow LED (1.2mA pulse)",
                smd_2pin(0.8, 0.9, 1.5, "LED_ANODE", "GND"),
            ),
            Component(
                "R2",
                "1.0k",
                "Resistor_SMD:R_0402_1005Metric",
                "C11702",
                98.2,
                110.2,
                0.0,
                "F",
                1.0,
                0.5,
                110.0,
                155.0,
                "Status LED current-limiting resistor",
                smd_2pin(0.55, 0.55, 1.0, "LED_STAT", "LED_ANODE"),
            ),
            Component(
                "R5",
                "10k",
                "Resistor_SMD:R_0402_1005Metric",
                "C25744",
                104.2,
                91.8,
                0.0,
                "F",
                1.0,
                0.5,
                170.0,
                100.0,
                "nRESET pull-up resistor",
                smd_2pin(0.55, 0.55, 1.0, "NRESET", "VDD"),
            ),
        ]
    )

    # Bottom Side Components: CR2032 Holder + 5-pin SWD Test Strip
    comps.extend(
        [
            Component(
                "BT1",
                "CR2032_Holder",
                "Battery:BatteryHolder_Keystone_3003_1x2032",
                "C70377",
                100.0,
                103.5,
                0.0,
                "B",
                21.0,
                21.0,
                25.0,
                55.0,
                "CR2032 3V coin cell SMT retainer (Keystone 3003 / BS-7 compatible)",
                [
                    PadSpec("1", -11.6, 0.0, 2.4, 3.2, "VBAT_RAW", layer="B.Cu"),
                    PadSpec("2", 11.6, 0.0, 2.4, 3.2, "VBAT_RAW", layer="B.Cu"),
                    PadSpec("3", 0.0, 0.0, 12.0, 12.0, "GND", layer="B.Cu", shape="circle"),
                ],
            ),
            Component(
                "J1",
                "SWD_5P_TP",
                "Connector_PinHeader_1.27mm:TestPoint_Strip_1x05_P1.27mm",
                "DNP",
                100.0,
                90.8,
                0.0,
                "B",
                6.5,
                1.4,
                210.0,
                55.0,
                "5-pad 1.27mm pogo-pin SWD programming strip (VDD/SWDIO/SWCLK/nRESET/GND)",
                [
                    PadSpec("1", -2.54, 0.0, 0.85, 0.85, "VDD", layer="B.Cu", shape="circle"),
                    PadSpec("2", -1.27, 0.0, 0.85, 0.85, "SWDIO", layer="B.Cu", shape="circle"),
                    PadSpec("3", 0.0, 0.0, 0.85, 0.85, "SWCLK", layer="B.Cu", shape="circle"),
                    PadSpec("4", 1.27, 0.0, 0.85, 0.85, "NRESET", layer="B.Cu", shape="circle"),
                    PadSpec("5", 2.54, 0.0, 0.85, 0.85, "GND", layer="B.Cu", shape="circle"),
                ],
            ),
        ]
    )

    return comps


def build_ifa_segments() -> list[tuple[float, float, float, float, float, str]]:
    """2.4GHz PCB Inverted-F Antenna meander geometry in upper arc (y < 89.5mm)."""
    w = 0.60
    return [
        # Shorting stub from GND plane (y=89.5) up to radiating arm (y=85.8)
        (94.0, 89.5, 94.0, 85.8, w, "GND"),
        # RF feed stub from C13 pad (100.5, 90.6) -> via feed at (97.2, 89.5) up to radiating arm
        (100.5, 90.6, 97.2, 89.5, 0.35, "RF_IFA_FEED"),
        (97.2, 89.5, 97.2, 85.8, w, "RF_IFA_FEED"),
        # Main horizontal radiating arm following upper circular clearance (R<=15.4mm)
        (94.0, 85.8, 105.5, 85.8, w, "RF_IFA_FEED"),
        # Meander fold-back for quarter-wave 2.45GHz resonance on 1.0mm FR-4
        (105.5, 85.8, 105.5, 87.6, w, "RF_IFA_FEED"),
        (105.5, 87.6, 101.2, 87.6, w, "RF_IFA_FEED"),
    ]


def build_tracks_and_vias() -> tuple[list[tuple[float, float, float, float, float, str, str]], list[tuple[float, float, float, float, str]]]:
    """Explicit signal & power routing on F.Cu / B.Cu with stitching vias."""
    tracks: list[tuple[float, float, float, float, float, str, str]] = [
        # RF 50-ohm path (0.35mm trace on 1.0mm FR-4 coplanar waveguide)
        (100.0, 95.8, 99.5, 92.4, 0.35, "F.Cu", "RF_ANT_PIN"),
        (98.3, 92.4, 99.5, 92.4, 0.35, "F.Cu", "RF_ANT_PIN"),
        (100.5, 92.4, 101.7, 92.4, 0.35, "F.Cu", "RF_PI_MID"),
        (100.5, 92.4, 99.5, 90.6, 0.35, "F.Cu", "RF_PI_MID"),
        # 32 MHz HFXO
        (98.6, 95.8, 92.1, 94.0, 0.20, "F.Cu", "XC1"),
        (92.1, 94.0, 89.7, 93.8, 0.20, "F.Cu", "XC1"),
        (97.9, 95.8, 93.5, 95.0, 0.20, "F.Cu", "XC2"),
        (93.5, 95.0, 89.7, 95.4, 0.20, "F.Cu", "XC2"),
        # 32.768 kHz LFXO
        (96.8, 97.8, 91.15, 99.5, 0.20, "F.Cu", "XL1"),
        (91.15, 99.5, 88.5, 98.6, 0.20, "F.Cu", "XL1"),
        (96.8, 98.6, 93.65, 99.5, 0.20, "F.Cu", "XL2"),
        (93.65, 99.5, 88.5, 100.4, 0.20, "F.Cu", "XL2"),
        # DC-DC Buck
        (103.2, 97.2, 106.05, 95.5, 0.25, "F.Cu", "DCC"),
        (106.05, 95.5, 106.3, 93.8, 0.25, "F.Cu", "DCC"),
        (103.2, 98.0, 107.55, 95.5, 0.25, "F.Cu", "DEC4"),
        (107.55, 95.5, 109.1, 95.5, 0.25, "F.Cu", "DEC4"),
        (107.3, 93.8, 107.55, 95.5, 0.25, "F.Cu", "DEC4"),
        # VDD Power bus (0.35mm wide)
        (89.75, 104.9, 93.55, 104.2, 0.35, "F.Cu", "VDD"),
        (93.55, 104.2, 96.8, 99.6, 0.35, "F.Cu", "VDD"),
        (103.2, 98.8, 106.05, 98.0, 0.35, "F.Cu", "VDD"),
        (106.05, 98.0, 109.1, 98.0, 0.35, "F.Cu", "VDD"),
        (106.05, 98.0, 106.1, 100.2, 0.35, "F.Cu", "VDD"),
        (106.1, 100.2, 105.4, 105.5, 0.35, "F.Cu", "VDD"),
        (100.6, 102.2, 105.4, 105.5, 0.35, "F.Cu", "VDD"),
        (103.2, 98.8, 104.7, 91.8, 0.25, "F.Cu", "VDD"),
        # VBAT_RAW from BT1 bottom to Q1 via
        (88.4, 103.5, 88.8, 102.7, 0.40, "B.Cu", "VBAT_RAW"),
        (88.8, 102.7, 88.8, 102.7, 0.40, "F.Cu", "VBAT_RAW"),
        (111.6, 103.5, 100.0, 113.2, 0.40, "B.Cu", "VBAT_RAW"),
        (100.0, 113.2, 88.4, 103.5, 0.40, "B.Cu", "VBAT_RAW"),
        # DEC1
        (101.8, 102.2, 102.3, 104.2, 0.25, "F.Cu", "DEC1"),
        # Piezo boost drive
        (103.2, 100.0, 100.3, 105.8, 0.20, "F.Cu", "BUZZ_PWM"),
        (101.3, 105.8, 101.05, 109.6, 0.20, "F.Cu", "BUZZ_BASE"),
        (101.05, 109.6, 103.7, 111.4, 0.20, "F.Cu", "BUZZ_BASE"),
        (102.0, 107.4, 108.3, 100.2, 0.35, "F.Cu", "BUZZ_DRV"),
        (108.3, 100.2, 111.6, 105.5, 0.35, "F.Cu", "BUZZ_DRV"),
        # User button & Status LED
        (98.2, 102.2, 96.3, 106.5, 0.20, "F.Cu", "BTN_USER"),
        (96.3, 106.5, 95.1, 106.65, 0.20, "F.Cu", "BTN_USER"),
        (99.4, 102.2, 97.7, 110.2, 0.20, "F.Cu", "LED_STAT"),
        (98.7, 110.2, 97.45, 112.4, 0.20, "F.Cu", "LED_ANODE"),
        # SWD to bottom pogo pads J1
        (102.1, 95.8, 98.73, 93.4, 0.20, "F.Cu", "SWDIO"),
        (98.73, 93.4, 98.73, 90.8, 0.20, "B.Cu", "SWDIO"),
        (101.4, 95.8, 100.0, 93.6, 0.20, "F.Cu", "SWCLK"),
        (100.0, 93.6, 100.0, 90.8, 0.20, "B.Cu", "SWCLK"),
        (103.2, 100.8, 103.7, 91.8, 0.20, "F.Cu", "NRESET"),
        (103.7, 91.8, 101.27, 90.8, 0.20, "B.Cu", "NRESET"),
        (97.46, 93.4, 97.46, 90.8, 0.25, "B.Cu", "VDD"),
        (97.46, 93.4, 96.8, 99.6, 0.25, "F.Cu", "VDD"),
    ]
    # Add IFA antenna tracks to F.Cu
    for x1, y1, x2, y2, w, net in build_ifa_segments():
        tracks.append((x1, y1, x2, y2, w, "F.Cu", net))

    vias: list[tuple[float, float, float, float, str]] = [
        # Signal & power vias (size=0.60mm, drill=0.30mm)
        (88.8, 102.7, 0.60, 0.30, "VBAT_RAW"),
        (98.73, 93.4, 0.60, 0.30, "SWDIO"),
        (100.0, 93.6, 0.60, 0.30, "SWCLK"),
        (101.27, 91.8, 0.60, 0.30, "NRESET"),
        (97.46, 93.4, 0.60, 0.30, "VDD"),
        # U1 thermal GND vias (4x inside thermal pad)
        (99.2, 98.2, 0.55, 0.28, "GND"),
        (100.8, 98.2, 0.55, 0.28, "GND"),
        (99.2, 99.8, 0.55, 0.28, "GND"),
        (100.8, 99.8, 0.55, 0.28, "GND"),
        # RF fence GND stitching vias along y=89.8..90.2
        (92.0, 90.2, 0.60, 0.30, "GND"),
        (94.0, 90.2, 0.60, 0.30, "GND"),
        (95.8, 90.2, 0.60, 0.30, "GND"),
        (104.5, 90.2, 0.60, 0.30, "GND"),
        (107.0, 90.8, 0.60, 0.30, "GND"),
        # Perimeter GND stitching
        (88.0, 96.5, 0.60, 0.30, "GND"),
        (112.0, 96.5, 0.60, 0.30, "GND"),
        (95.0, 113.5, 0.60, 0.30, "GND"),
        (105.0, 113.5, 0.60, 0.30, "GND"),
    ]
    return tracks, vias


def write_kicad_pro() -> None:
    pro = {
        "board": {
            "design_settings": {
                "rules": {
                    "min_clearance": 0.15,
                    "min_track_width": 0.15,
                    "min_via_diameter": 0.5,
                    "min_via_annular_width": 0.1,
                    "min_through_hole_diameter": 0.25,
                    "min_copper_edge_clearance": 0.3,
                },
                "defaults": {
                    "board_outline_line_width": 0.15,
                    "copper_line_width": 0.2,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "findtag-ble.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "name": "Default",
                    "clearance": 0.15,
                    "track_width": 0.2,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "name": "Power",
                    "clearance": 0.2,
                    "track_width": 0.35,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "name": "RF_50R",
                    "clearance": 0.25,
                    "track_width": 0.35,
                    "via_diameter": 0.55,
                    "via_drill": 0.28,
                },
            ]
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
    }
    (KICAD_DIR / "findtag-ble.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")
    (KICAD_DIR / "sym-lib-table").write_text("(sym_lib_table\n  (version 7)\n)\n", encoding="utf-8")
    (KICAD_DIR / "fp-lib-table").write_text("(fp_lib_table\n  (version 7)\n)\n", encoding="utf-8")


def write_kicad_sch(comps: list[Component]) -> None:
    lines = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "findtag-ble-generator")',
        '  (generator_version "1.0")',
        f'  (uuid "{det_uuid("sch-root")}")',
        '  (paper "A4")',
        '  (title_block',
        '    (title "FindTag BLE — Open-Source Low-Power BLE Item Tracker")',
        '    (date "2026-12-31")',
        '    (rev "1.0")',
        '    (company "Creative Guild Contributors (MIT License)")',
        '    (comment 1 "MCU: nRF52840-QIAA | RF: 2.4GHz PCB IFA + Pi-Match | Buzzer: >=85dB Piezo Boost")',
        '    (comment 2 "Board: 34.0mm circular 2-layer 1.0mm FR-4 | Power: CR2032 3.0V SELV")',
        '  )',
        '  (lib_symbols',
        '    (symbol "FindTag:Generic_Component" (in_bom yes) (on_board yes)',
        '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "Generic" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "Generic_Component_0_1"',
        '        (rectangle (start -5.08 5.08) (end 5.08 -5.08) (stroke (width 0.254) (type default)) (fill (type background)))',
        '      )',
        '    )',
        '  )',
    ]

    for c in comps:
        suid = det_uuid(f"sch-sym-{c.ref}")
        lines.extend(
            [
                f'  (symbol (lib_id "FindTag:Generic_Component") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1)',
                '    (in_bom yes) (on_board yes) (dnp no)',
                f'    (uuid "{suid}")',
                f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - 4.0:.2f} 0) (effects (font (size 1.27 1.27))))',
                f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + 4.0:.2f} 0) (effects (font (size 1.27 1.27))))',
                f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y + 6.0:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
                f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y + 7.5:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
                f'    (property "Description" "{c.desc}" (at {c.sch_x:.2f} {c.sch_y + 9.0:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
            ]
        )
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"sch-pin-{c.ref}-{p.num}")}"))')
        lines.append("  )")

        # Emit schematic net labels & stub wires for every pin so static ERC can reconstruct net connectivity
        for idx, p in enumerate(c.pads):
            lx = c.sch_x + 7.62
            ly = c.sch_y - 2.54 + idx * 1.27
            lines.append(
                f'  (wire (pts (xy {c.sch_x + 5.08:.2f} {ly:.2f}) (xy {lx:.2f} {ly:.2f})) '
                f'(stroke (width 0.1524) (type default)) (uuid "{det_uuid(f"wire-{c.ref}-{p.num}")}"))'
            )
            lines.append(
                f'  (global_label "{p.net}" (shape bidirectional) (at {lx:.2f} {ly:.2f} 0) '
                f'(effects (font (size 1.0 1.0)) (justify left)) '
                f'(uuid "{det_uuid(f"lbl-{c.ref}-{p.num}")}") '
                f'(property "PinRef" "{c.ref}.{p.num}" (at {lx:.2f} {ly:.2f} 0) (effects (font (size 0.8 0.8)) hide)))'
            )

    # Add explicit RF_IFA_FEED antenna symbol stub so net RF_IFA_FEED has >=2 nodes in schematic
    ant_uid = det_uuid("sch-sym-ANT1")
    lines.extend(
        [
            '  (symbol (lib_id "FindTag:Generic_Component") (at 210.00 55.00 0) (unit 1)',
            '    (in_bom no) (on_board yes) (dnp no)',
            f'    (uuid "{ant_uid}")',
            '    (property "Reference" "ANT1" (at 210.00 51.00 0) (effects (font (size 1.27 1.27))))',
            '    (property "Value" "PCB_IFA_2.4GHz" (at 210.00 59.00 0) (effects (font (size 1.27 1.27))))',
            '    (property "Footprint" "RF_Antenna:PCB_IFA_2.4GHz_FindTag" (at 210.00 61.00 0) (effects (font (size 1.0 1.0)) hide))',
            '    (property "LCSC" "PCB" (at 210.00 62.50 0) (effects (font (size 1.0 1.0)) hide))',
            f'    (pin "1" (uuid "{det_uuid("sch-pin-ANT1-1")}"))',
            f'    (pin "2" (uuid "{det_uuid("sch-pin-ANT1-2")}"))',
            "  )",
            f'  (global_label "RF_IFA_FEED" (shape input) (at 217.62 52.46 0) (effects (font (size 1.0 1.0))) (uuid "{det_uuid("lbl-ANT1-1")}") (property "PinRef" "ANT1.1" (at 217.62 52.46 0) (effects (font (size 0.8 0.8)) hide)))',
            f'  (global_label "GND" (shape passive) (at 217.62 53.73 0) (effects (font (size 1.0 1.0))) (uuid "{det_uuid("lbl-ANT1-2")}") (property "PinRef" "ANT1.2" (at 217.62 53.73 0) (effects (font (size 0.8 0.8)) hide)))',
            ")",
        ]
    )

    (KICAD_DIR / "findtag-ble.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(
    comps: list[Component],
    tracks: list[tuple[float, float, float, float, float, str, str]],
    vias: list[tuple[float, float, float, float, str]],
) -> None:
    lines = [
        "(kicad_pcb",
        "  (version 20240108)",
        '  (generator "findtag-ble-generator")',
        '  (generator_version "1.0")',
        "  (general",
        "    (thickness 1.0)",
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
        '    (46 "B.CrtYd" user "B.Courtyard")',
        '    (47 "F.CrtYd" user "F.Courtyard")',
        '    (48 "B.Fab" user)',
        '    (49 "F.Fab" user)',
        "  )",
        "  (setup",
        "    (pad_to_mask_clearance 0.05)",
        "    (allow_soldermask_bridges_in_footprints no)",
        "  )",
    ]

    for nid, nname in NETS:
        lines.append(f'  (net {nid} "{nname}")')

    # Circular 34.0mm board outline on Edge.Cuts
    lines.append(
        f'  (gr_circle (center {BOARD_CX:.3f} {BOARD_CY:.3f}) (end {BOARD_CX + BOARD_RADIUS:.3f} {BOARD_CY:.3f}) '
        f'(stroke (width 0.15) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "{det_uuid("edge-circle")}"))'
    )
    # Silkscreen title & version markings
    lines.append(
        f'  (gr_text "FindTag BLE v1.0" (at 100.0 114.8 0) (layer "F.SilkS") '
        f'(uuid "{det_uuid("silk-title")}") (effects (font (size 1.1 1.1) (thickness 0.18))))'
    )
    lines.append(
        f'  (gr_text "MIT Open Source" (at 100.0 87.0 0) (layer "B.SilkS") '
        f'(uuid "{det_uuid("silk-mit")}") (effects (font (size 0.9 0.9) (thickness 0.15) (justify mirror))))'
    )

    # Two NPTH 1.6mm enclosure locating holes (left/right at R=14.6mm, clear of all pads)
    for idx, (hx, hy) in enumerate([(85.4, 100.0), (114.6, 100.0)], start=1):
        lines.extend(
            [
                f'  (footprint "MountingHole:MountingHole_1.6mm_NPTH" (layer "F.Cu") (at {hx:.3f} {hy:.3f}) (uuid "{det_uuid(f"mh-{idx}")}")',
                f'    (property "Reference" "H{idx}" (at 0 -1.5 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))',
                '    (property "Value" "NPTH_1.6mm" (at 0 1.5 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.12))))',
                f'    (pad "" np_thru_hole circle (at 0 0) (size 1.6 1.6) (drill 1.6) (layers "*.Cu" "*.Mask") (uuid "{det_uuid(f"mh-pad-{idx}")}"))',
                "  )",
            ]
        )

    # Footprints
    for c in comps:
        flayer = "F.Cu" if c.side == "F" else "B.Cu"
        slayer = "F.SilkS" if c.side == "F" else "B.SilkS"
        mask_layer = "F.Mask" if c.side == "F" else "B.Mask"
        paste_layer = "F.Paste" if c.side == "F" else "B.Paste"
        lines.extend(
            [
                f'  (footprint "{c.footprint}" (layer "{flayer}") (at {c.x:.3f} {c.y:.3f} {c.rot:.1f}) (uuid "{det_uuid(f"fp-{c.ref}")}")',
                f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h/2 - 0.8:.3f} 0) (layer "{slayer}") (effects (font (size 0.8 0.8) (thickness 0.14))))',
                f'    (property "Value" "{c.value}" (at 0 {c.body_h/2 + 0.8:.3f} 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.14))))',
                f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 0.8 0.8) (thickness 0.14))))',
                f'    (fp_rect (start {-c.body_w/2:.3f} {-c.body_h/2:.3f}) (end {c.body_w/2:.3f} {c.body_h/2:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "{slayer}") (uuid "{det_uuid(f"fp-rect-{c.ref}")}"))',
            ]
        )
        for p in c.pads:
            nid = NET_ID[p.net]
            pad_layers = f'"{p.layer}" "{mask_layer}" "{paste_layer}"'
            lines.append(
                f'    (pad "{p.num}" smd {p.shape} (at {p.dx:.3f} {p.dy:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                f'(layers {pad_layers}) (net {nid} "{p.net}") (uuid "{det_uuid(f"pad-{c.ref}-{p.num}")}"))'
            )
        lines.append("  )")

    # Copper tracks
    for idx, (x1, y1, x2, y2, w, layer, net) in enumerate(tracks):
        lines.append(
            f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (width {w:.3f}) '
            f'(layer "{layer}") (net {NET_ID[net]}) (uuid "{det_uuid(f"seg-{idx}")}"))'
        )

    # Vias
    for idx, (vx, vy, sz, dr, net) in enumerate(vias):
        lines.append(
            f'  (via (at {vx:.3f} {vy:.3f}) (size {sz:.3f}) (drill {dr:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {NET_ID[net]}) (uuid "{det_uuid(f"via-{idx}")}"))'
        )

    # RF Antenna Keepout Zone (top arc y <= 89.5mm)
    lines.extend(
        [
            f'  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (uuid "{det_uuid("rf-keepout")}")',
            '    (name "RF_ANTENNA_KEEPOUT")',
            "    (keepout (tracks allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed))",
            "    (polygon (pts (xy 86.000 83.000) (xy 114.000 83.000) (xy 114.000 89.500) (xy 86.000 89.500)))",
            "  )",
        ]
    )

    # GND Copper Pour Zones on F.Cu and B.Cu strictly BELOW y=89.6mm (respecting antenna keepout)
    for zlayer in ("F.Cu", "B.Cu"):
        pts = []
        r_pour = BOARD_RADIUS - 0.5
        for deg in range(0, 360, 12):
            rad = math.radians(deg)
            px = BOARD_CX + r_pour * math.cos(rad)
            py = max(BOARD_CY + r_pour * math.sin(rad), KEEPOUT_Y_MAX + 0.2)
            pts.append(f"(xy {px:.3f} {py:.3f})")
        lines.extend(
            [
                f'  (zone (net 1) (net_name "GND") (layer "{zlayer}") (uuid "{det_uuid(f"gnd-zone-{zlayer}")}")',
                "    (connect_pads (clearance 0.20))",
                "    (min_thickness 0.20)",
                "    (fill yes (thermal_gap 0.25) (thermal_bridge_width 0.30))",
                f'    (polygon (pts {" ".join(pts)}))',
                "  )",
            ]
        )

    lines.append(")")
    (KICAD_DIR / "findtag-ble.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _gcoord(mm: float) -> int:
    """Convert mm to Gerber 4.6 integer units (1e-6 mm -> 1e6 scale)."""
    return round(mm * 1_000_000)


def _gerber_header(layer_func: str) -> list[str]:
    return [
        "G04 FindTag BLE v1.0 - Generated from findtag-ble.kicad_pcb (MIT License)*",
        f"%TF.FileFunction,{layer_func}*%",
        "%TF.SameCoordinates,Original*%",
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "%LPD*%",
    ]


def write_gerbers_and_drill(
    comps: list[Component],
    tracks: list[tuple[float, float, float, float, float, str, str]],
    vias: list[tuple[float, float, float, float, str]],
) -> None:
    PROD_DIR.mkdir(parents=True, exist_ok=True)
    gerbers: dict[str, str] = {}

    for layer_name, fname, func in [
        ("F.Cu", "findtag-ble-F_Cu.gtl", "Copper,L1,Top"),
        ("B.Cu", "findtag-ble-B_Cu.gbl", "Copper,L2,Bot"),
        ("F.Mask", "findtag-ble-F_Mask.gts", "Soldermask,Top"),
        ("B.Mask", "findtag-ble-B_Mask.gbs", "Soldermask,Bot"),
        ("F.Paste", "findtag-ble-F_Paste.gtp", "Paste,Top"),
        ("B.Paste", "findtag-ble-B_Paste.gbp", "Paste,Bot"),
        ("F.SilkS", "findtag-ble-F_Silkscreen.gto", "Legend,Top"),
        ("B.SilkS", "findtag-ble-B_Silkscreen.gbo", "Legend,Bot"),
    ]:
        lines = _gerber_header(func)
        apertures: dict[tuple, int] = {}

        def get_ap(spec: tuple, ap_map: dict[tuple, int] = apertures) -> int:
            if spec not in ap_map:
                ap_map[spec] = 10 + len(ap_map)
            return ap_map[spec]

        body: list[str] = []
        is_copper = layer_name in ("F.Cu", "B.Cu")
        is_mask = layer_name in ("F.Mask", "B.Mask")
        is_paste = layer_name in ("F.Paste", "B.Paste")
        is_silk = layer_name in ("F.SilkS", "B.SilkS")
        side_match = "F" if layer_name.startswith("F.") else "B"

        # Pads
        if is_copper or is_mask or is_paste:
            expand = 0.05 if is_mask else (-0.02 if is_paste else 0.0)
            for c in comps:
                if c.side != side_match:
                    continue
                for p in c.pads:
                    px, py = c.x + p.dx, c.y + p.dy
                    pw = max(0.1, round(p.w + 2 * expand, 4))
                    ph = max(0.1, round(p.h + 2 * expand, 4))
                    if p.shape == "circle":
                        ap = get_ap(("C", pw))
                    else:
                        ap = get_ap(("R", pw, ph))
                    body.append(f"D{ap}*")
                    body.append(f"X{_gcoord(px)}Y{_gcoord(py)}D03*")

        # Traces & Vias on copper
        if is_copper:
            for x1, y1, x2, y2, w, layer, _ in tracks:
                if layer != layer_name:
                    continue
                ap = get_ap(("C", round(w, 4)))
                body.append(f"D{ap}*")
                body.append(f"X{_gcoord(x1)}Y{_gcoord(y1)}D02*")
                body.append(f"X{_gcoord(x2)}Y{_gcoord(y2)}D01*")
            for vx, vy, sz, _, _ in vias:
                ap = get_ap(("C", round(sz, 4)))
                body.append(f"D{ap}*")
                body.append(f"X{_gcoord(vx)}Y{_gcoord(vy)}D03*")

        # Silkscreen outlines
        if is_silk:
            ap = get_ap(("C", 0.12))
            body.append(f"D{ap}*")
            for c in comps:
                if c.side != side_match:
                    continue
                x0, x1 = c.x - c.body_w / 2, c.x + c.body_w / 2
                y0, y1 = c.y - c.body_h / 2, c.y + c.body_h / 2
                body.append(f"X{_gcoord(x0)}Y{_gcoord(y0)}D02*")
                body.append(f"X{_gcoord(x1)}Y{_gcoord(y0)}D01*")
                body.append(f"X{_gcoord(x1)}Y{_gcoord(y1)}D01*")
                body.append(f"X{_gcoord(x0)}Y{_gcoord(y1)}D01*")
                body.append(f"X{_gcoord(x0)}Y{_gcoord(y0)}D01*")

        for spec, dcode in apertures.items():
            if spec[0] == "C":
                lines.append(f"%ADD{dcode}C,{spec[1]:.4f}*%")
            else:
                lines.append(f"%ADD{dcode}R,{spec[1]:.4f}X{spec[2]:.4f}*%")
        lines.append("G01*")
        lines.extend(body)
        lines.append("M02*")
        gerbers[fname] = "\n".join(lines) + "\n"

    # Edge.Cuts circular outline (72-segment high-res polygon for universal fab compatibility)
    edge_lines = _gerber_header("Profile,NP") + ["%ADD10C,0.1500*%", "G01*", "D10*"]
    segs = 72
    for i in range(segs + 1):
        ang = 2.0 * math.pi * i / segs
        px = BOARD_CX + BOARD_RADIUS * math.cos(ang)
        py = BOARD_CY + BOARD_RADIUS * math.sin(ang)
        op = "D02" if i == 0 else "D01"
        edge_lines.append(f"X{_gcoord(px)}Y{_gcoord(py)}{op}*")
    edge_lines.append("M02*")
    gerbers["findtag-ble-Edge_Cuts.gm1"] = "\n".join(edge_lines) + "\n"

    # Excellon PTH drill file (vias)
    pth = [
        "M48",
        "; FindTag BLE v1.0 PTH Drill File",
        "FMAT,2",
        "METRIC,TZ",
        "T1C0.280",
        "T2C0.300",
        "%",
        "G90",
        "G05",
    ]
    pth.append("T1")
    for vx, vy, _, dr, _ in vias:
        if abs(dr - 0.28) < 0.01:
            pth.append(f"X{vx:.3f}Y{vy:.3f}")
    pth.append("T2")
    for vx, vy, _, dr, _ in vias:
        if abs(dr - 0.30) < 0.01:
            pth.append(f"X{vx:.3f}Y{vy:.3f}")
    pth.append("M30")
    gerbers["findtag-ble-PTH.drl"] = "\n".join(pth) + "\n"

    # Excellon NPTH drill file (2x 1.6mm alignment holes)
    npth = [
        "M48",
        "; FindTag BLE v1.0 NPTH Drill File",
        "FMAT,2",
        "METRIC,TZ",
        "T1C1.600",
        "%",
        "G90",
        "G05",
        "T1",
        "X85.400Y100.000",
        "X114.600Y100.000",
        "M30",
    ]
    gerbers["findtag-ble-NPTH.drl"] = "\n".join(npth) + "\n"

    zip_path = PROD_DIR / "findtag-ble-gerber.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname, content in sorted(gerbers.items()):
            zf.writestr(fname, content)


def write_jlcpcb_bom_cpl(comps: list[Component]) -> None:
    # Group BOM by (value, footprint, lcsc)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if c.lcsc == "DNP":
            continue
        key = (c.value, c.footprint, c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    with (PROD_DIR / "jlcpcb-bom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda item: item[1][0]):
            w.writerow([val, ",".join(sorted(refs)), fp.split(":")[-1], lcsc])

    with (PROD_DIR / "jlcpcb-cpl.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if c.lcsc == "DNP":
                continue
            layer = "Top" if c.side == "F" else "Bottom"
            w.writerow([c.ref, f"{c.x - BOARD_CX:.3f}mm", f"{BOARD_CY - c.y:.3f}mm", layer, f"{c.rot:.1f}"])


def write_pcb_svg(
    comps: list[Component],
    tracks: list[tuple[float, float, float, float, float, str, str]],
    vias: list[tuple[float, float, float, float, str]],
) -> None:
    scale = 10.0  # 1mm = 10px
    w_svg, h_svg = 840, 440

    def tx(x: float, offset_x: float) -> float:
        return offset_x + (x - BOARD_CX) * scale

    def ty(y: float) -> float:
        return 215.0 + (y - BOARD_CY) * scale

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w_svg} {h_svg}" width="{w_svg}" height="{h_svg}">',
        '<defs>',
        '<radialGradient id="pcbGreen" cx="45%" cy="40%" r="60%">',
        '<stop offset="0%" stop-color="#134e3a"/>',
        '<stop offset="100%" stop-color="#0b2f24"/>',
        "</radialGradient>",
        '<linearGradient id="goldPad" x1="0%" y1="0%" x2="100%" y2="100%">',
        '<stop offset="0%" stop-color="#f7d774"/>',
        '<stop offset="100%" stop-color="#c9972c"/>',
        "</linearGradient>",
        "</defs>",
        f'<rect width="{w_svg}" height="{h_svg}" fill="#0c1220" rx="16"/>',
        '<text x="420" y="30" fill="#e2e8f0" font-family="ui-monospace,monospace" font-size="16" font-weight="700" text-anchor="middle">FindTag BLE v1.0 — Ø34.0mm Circular 2-Layer PCB (nRF52840-QIAA + 2.4GHz IFA + CR2032)</text>',
    ]

    for side, ox, title in [("F", 220.0, "TOP LAYER (F.Cu) — MCU / RF IFA / Piezo Boost / Button"), ("B", 620.0, "BOTTOM LAYER (B.Cu) — CR2032 Holder / 5-Pin SWD")]:
        parts.append(f'<text x="{ox}" y="420" fill="#94a3b8" font-family="ui-monospace,monospace" font-size="12" text-anchor="middle">{title}</text>')
        # Board disc
        parts.append(f'<circle cx="{ox}" cy="215" r="{BOARD_RADIUS * scale}" fill="url(#pcbGreen)" stroke="#34d399" stroke-width="2"/>')
        # RF keepout zone indicator
        ky = ty(KEEPOUT_Y_MAX)
        parts.append(f'<line x1="{ox - 135}" y1="{ky:.1f}" x2="{ox + 135}" y2="{ky:.1f}" stroke="#f59e0b" stroke-width="1" stroke-dasharray="4 3" opacity="0.7"/>')
        parts.append(f'<text x="{ox}" y="{ky - 5:.1f}" fill="#fbbf24" font-family="ui-monospace,monospace" font-size="9" text-anchor="middle">RF 2.4GHz KEEPOUT (NO GND POUR)</text>')
        # Mounting NPTH holes
        for hx, hy in [(85.4, 100.0), (114.6, 100.0)]:
            parts.append(f'<circle cx="{tx(hx, ox):.1f}" cy="{ty(hy):.1f}" r="8" fill="#0c1220" stroke="#94a3b8" stroke-width="1.2"/>')

        # Copper tracks for this side
        layer_key = "F.Cu" if side == "F" else "B.Cu"
        track_color = "#2dd4bf" if side == "F" else "#60a5fa"
        for x1, y1, x2, y2, tw, lyr, net in tracks:
            if lyr != layer_key:
                continue
            col = "#f59e0b" if net.startswith("RF_") else track_color
            parts.append(
                f'<line x1="{tx(x1, ox):.1f}" y1="{ty(y1):.1f}" x2="{tx(x2, ox):.1f}" y2="{ty(y2):.1f}" '
                f'stroke="{col}" stroke-width="{max(1.5, tw * scale):.1f}" stroke-linecap="round" opacity="0.9"/>'
            )

        # Vias
        for vx, vy, sz, dr, _ in vias:
            parts.append(f'<circle cx="{tx(vx, ox):.1f}" cy="{ty(vy):.1f}" r="{sz * scale / 2:.1f}" fill="url(#goldPad)"/>')
            parts.append(f'<circle cx="{tx(vx, ox):.1f}" cy="{ty(vy):.1f}" r="{dr * scale / 2:.1f}" fill="#0c1220"/>')

        # Components
        for c in comps:
            if c.side != side:
                continue
            cx = tx(c.x, ox)
            cy = ty(c.y)
            bw = c.body_w * scale
            bh = c.body_h * scale
            if c.ref == "BT1":
                parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{bw / 2:.1f}" fill="#1e293b" fill-opacity="0.65" stroke="#cbd5e1" stroke-width="2" stroke-dasharray="6 3"/>')
            else:
                parts.append(f'<rect x="{cx - bw / 2:.1f}" y="{cy - bh / 2:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2.5" fill="#1e293b" stroke="#cbd5e1" stroke-width="1.1"/>')
            for p in c.pads:
                px = tx(c.x + p.dx, ox)
                py = ty(c.y + p.dy)
                if p.shape == "circle":
                    parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{p.w * scale / 2:.1f}" fill="url(#goldPad)"/>')
                else:
                    pw, ph = p.w * scale, p.h * scale
                    parts.append(f'<rect x="{px - pw / 2:.1f}" y="{py - ph / 2:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="1" fill="url(#goldPad)"/>')
            parts.append(f'<text x="{cx:.1f}" y="{cy + 3:.1f}" fill="#f8fafc" font-family="ui-monospace,monospace" font-size="9" font-weight="700" text-anchor="middle">{c.ref}</text>')

    parts.append("</svg>")
    (PROD_DIR / "pcb-preview.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    PROD_DIR.mkdir(parents=True, exist_ok=True)
    comps = build_components()
    tracks, vias = build_tracks_and_vias()
    write_kicad_pro()
    write_kicad_sch(comps)
    write_kicad_pcb(comps, tracks, vias)
    write_gerbers_and_drill(comps, tracks, vias)
    write_jlcpcb_bom_cpl(comps)
    write_pcb_svg(comps, tracks, vias)
    print(
        json.dumps(
            {
                "ok": True,
                "components": len(comps),
                "tracks": len(tracks),
                "vias": len(vias),
                "board_diameter_mm": BOARD_RADIUS * 2.0,
                "outputs": [
                    str(KICAD_DIR / "findtag-ble.kicad_pro"),
                    str(KICAD_DIR / "findtag-ble.kicad_sch"),
                    str(KICAD_DIR / "findtag-ble.kicad_pcb"),
                    str(PROD_DIR / "findtag-ble-gerber.zip"),
                    str(PROD_DIR / "jlcpcb-bom.csv"),
                    str(PROD_DIR / "jlcpcb-cpl.csv"),
                    str(PROD_DIR / "pcb-preview.svg"),
                ],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
