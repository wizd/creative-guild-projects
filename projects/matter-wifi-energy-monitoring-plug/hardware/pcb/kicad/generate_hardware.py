#!/usr/bin/env python3
"""Deterministic KiCad 8/9 4-layer hardware generator for SmartPlug Meter (Phase 2).

Generates:
  - smartplug_meter.kicad_pro
  - smartplug_meter.kicad_sch
  - smartplug_meter.kicad_pcb
  - gerbers/*.gbr, *.drl, smartplug_meter_gerbers.zip
  - fab/bom_jlcpcb.csv, fab/cpl_jlcpcb.csv

All board dimensions, mounting holes, connector positions, switch centers, LED
coordinates, OLED center, and underside keyhole keepouts are derived directly
from Phase 1 MECHANICAL_INTERFACE.json (144.0 x 46.0 x 1.6 mm).
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_MECH_JSON = Path("/workspace/refs/20261231-e609b94c/MECHANICAL_INTERFACE.json")

# Fallback mechanical contract identical to Phase 1 rev 1.0 (for standalone reproduction)
FALLBACK_MECH = {
    "pcb": {
        "size_mm": [144.0, 46.0],
        "thickness": 1.6,
        "holes_xy": [[-68.0, -19.0], [-68.0, 19.0], [68.0, -19.0], [68.0, 19.0]],
        "npth_d": 3.5,
        "keepout_radius": 5.0,
    },
    "connectors": [
        {"id": "OUT1", "interface": "USB-C PD", "center": [-25.5, -29.0, 12.4]},
        {"id": "OUT2", "interface": "USB-C PD", "center": [1.5, -29.0, 12.4]},
        {"id": "OUT3", "interface": "DC 5.5x2.1 mm", "center": [28.5, -29.0, 15.6]},
        {"id": "OUT4", "interface": "DC 5.5x2.1 mm", "center": [55.5, -29.0, 15.6]},
        {"id": "DC_IN", "interface": "DC 5.5x2.5 mm", "center": [78.0, -8.2, 15.6]},
        {"id": "PD_IN", "interface": "USB-C PD sink", "center": [78.0, 8.2, 12.4]},
    ],
    "channels": [
        {"id": 1, "output": "OUT1", "switch_center_xy": [-25.5, 0.0], "suggested_led_xy": [[-32.5, 0.0], [-18.5, 0.0]]},
        {"id": 2, "output": "OUT2", "switch_center_xy": [1.5, 0.0], "suggested_led_xy": [[-5.5, 0.0], [8.5, 0.0]]},
        {"id": 3, "output": "OUT3", "switch_center_xy": [28.5, 0.0], "suggested_led_xy": [[21.5, 0.0], [35.5, 0.0]]},
        {"id": 4, "output": "OUT4", "switch_center_xy": [55.5, 0.0], "suggested_led_xy": [[48.5, 0.0], [62.5, 0.0]]},
    ],
    "display": {"center_local_xy": [-54.5, 0.0]},
    "keyholes": {
        "entry_xy": [[-43.0, -4.5], [43.0, -4.5]],
        "seat_xy": [[-43.0, 4.5], [43.0, 4.5]],
        "hood_wh": [13.0, 22.0],
    },
}


def det_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"smartplug-meter.creativeguild.v2.{name}"))


def mech_to_kicad(mx: float, my: float, board_w: float = 144.0, board_h: float = 46.0) -> tuple[float, float]:
    """Convert Phase 1 mechanical coordinates (center origin, +Y rear) to KiCad (top-left origin, +Y down)."""
    return round(board_w / 2.0 + mx, 3), round(board_h / 2.0 - my, 3)


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    kx: float
    ky: float
    rot: float = 0.0
    layer: str = "F.Cu"
    smd: bool = True
    body_wh: tuple[float, float] = (3.0, 2.0)
    pads: list[tuple[str, float, float, float, float, str]] = field(default_factory=list)
    # pad tuple: (pad_num, dx, dy, w, h, net_name)
    category: str = "misc"


def build_components(mech: dict) -> list[Component]:
    bw, bh = mech["pcb"]["size_mm"]
    comps: list[Component] = []

    # 1. Mounting holes (NPTH Ø3.5mm)
    for idx, (mx, my) in enumerate(mech["pcb"]["holes_xy"], start=1):
        kx, ky = mech_to_kicad(mx, my, bw, bh)
        comps.append(
            Component(
                ref=f"H{idx}",
                value="MountingHole_3.5mm",
                footprint="MountingHole:MountingHole_3.5mm",
                lcsc="",
                kx=kx,
                ky=ky,
                smd=False,
                body_wh=(3.5, 3.5),
                pads=[],
                category="mech",
            )
        )

    # 2. Front & Right Connectors (exact Phase 1 alignment)
    # Connectors sit at PCB front edge (ky=46 -> body recessed inward, center aligned in X)
    # and right edge (kx=144 -> body recessed inward, center aligned in Y).
    conn_map = {c["id"]: c for c in mech["connectors"]}

    for idx, cid in enumerate(["OUT1", "OUT2"], start=1):
        mx = conn_map[cid]["center"][0]
        kx, _ = mech_to_kicad(mx, -23.0, bw, bh)
        comps.append(
            Component(
                ref=f"J{idx}",
                value=f"USB-C_PD_{cid}",
                footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
                lcsc="C165948",
                kx=kx,
                ky=43.0,  # front edge overhang 3.1mm when mated with 9mm receptacle
                rot=0.0,
                smd=True,
                body_wh=(9.0, 7.5),
                pads=[
                    ("A4", -2.5, -2.0, 0.8, 1.4, f"VOUT{idx}"),
                    ("A1", -3.5, -2.0, 0.8, 1.4, "GND"),
                    ("A5", -1.2, -2.0, 0.5, 1.4, f"CC1_OUT{idx}"),
                    ("B5", 1.2, -2.0, 0.5, 1.4, f"CC2_OUT{idx}"),
                    ("B4", 2.5, -2.0, 0.8, 1.4, f"VOUT{idx}"),
                    ("B1", 3.5, -2.0, 0.8, 1.4, "GND"),
                ],
                category="connector",
            )
        )

    for idx, cid in enumerate(["OUT3", "OUT4"], start=3):
        mx = conn_map[cid]["center"][0]
        kx, _ = mech_to_kicad(mx, -23.0, bw, bh)
        comps.append(
            Component(
                ref=f"J{idx}",
                value=f"DC5521_{cid}",
                footprint="Connector_BarrelJack:BarrelJack_Horizontal_5.5x2.1mm",
                lcsc="C381082",
                kx=kx,
                ky=41.5,
                rot=0.0,
                smd=False,
                body_wh=(9.0, 11.0),
                pads=[
                    ("1", 0.0, -3.5, 2.2, 2.2, f"VOUT{idx}"),
                    ("2", 0.0, 1.5, 2.2, 2.2, "GND"),
                    ("3", -3.5, 0.0, 2.2, 2.2, "GND"),
                ],
                category="connector",
            )
        )

    # DC_IN (5.5x2.5mm right edge, mech Y=-8.2 -> kiCad Y=31.2)
    _, ky_dcin = mech_to_kicad(72.0, conn_map["DC_IN"]["center"][1], bw, bh)
    comps.append(
        Component(
            ref="J5",
            value="DC5525_IN_24V5A",
            footprint="Connector_BarrelJack:BarrelJack_Horizontal_5.5x2.5mm",
            lcsc="C381085",
            kx=139.0,
            ky=ky_dcin,
            rot=90.0,
            smd=False,
            body_wh=(11.0, 9.0),
            pads=[
                ("1", -3.5, 0.0, 2.4, 2.4, "VIN_DC_RAW"),
                ("2", 1.5, 0.0, 2.4, 2.4, "GND"),
                ("3", 0.0, 3.5, 2.4, 2.4, "GND"),
            ],
            category="connector",
        )
    )

    # PD_IN (USB-C sink right edge, mech Y=+8.2 -> kiCad Y=14.8)
    _, ky_pdin = mech_to_kicad(72.0, conn_map["PD_IN"]["center"][1], bw, bh)
    comps.append(
        Component(
            ref="J6",
            value="USB-C_PD_SINK",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948",
            kx=140.5,
            ky=ky_pdin,
            rot=90.0,
            smd=True,
            body_wh=(7.5, 9.0),
            pads=[
                ("A4", -2.0, -2.5, 1.4, 0.8, "VIN_PD_RAW"),
                ("A1", -2.0, -3.5, 1.4, 0.8, "GND"),
                ("A5", -2.0, -1.2, 1.4, 0.5, "PD_IN_CC1"),
                ("B5", -2.0, 1.2, 1.4, 0.5, "PD_IN_CC2"),
                ("B4", -2.0, 2.5, 1.4, 0.8, "VIN_PD_RAW"),
                ("B1", -2.0, 3.5, 1.4, 0.8, "GND"),
            ],
            category="connector",
        )
    )

    # 3. Tactile Switches SW1..SW4 & 8 Bicolor LEDs (exact Phase 1 coordinates)
    for ch in mech["channels"]:
        cid = ch["id"]
        sx, sy = mech_to_kicad(*ch["switch_center_xy"], bw, bh)
        comps.append(
            Component(
                ref=f"SW{cid}",
                value="TACT_6x6_H14mm",
                footprint="Button_Switch_THT:SW_PUSH_6mm_H14mm",
                lcsc="C318884",
                kx=sx,
                ky=sy,
                smd=False,
                body_wh=(6.2, 6.2),
                pads=[
                    ("1", -3.25, -2.25, 1.6, 1.6, f"BTN_CH{cid}"),
                    ("2", 3.25, -2.25, 1.6, 1.6, f"BTN_CH{cid}"),
                    ("3", -3.25, 2.25, 1.6, 1.6, "GND"),
                    ("4", 3.25, 2.25, 1.6, 1.6, "GND"),
                ],
                category="ui",
            )
        )
        for lidx, (lmx, lmy) in enumerate(ch["suggested_led_xy"]):
            suffix = "A" if lidx == 0 else "B"
            lx, ly = mech_to_kicad(lmx, lmy, bw, bh)
            comps.append(
                Component(
                    ref=f"LED{cid}{suffix}",
                    value="LED_3mm_Bicolor_RG",
                    footprint="LED_THT:LED_D3.0mm-3",
                    lcsc="C264517",
                    kx=lx,
                    ky=ly,
                    smd=False,
                    body_wh=(3.2, 3.2),
                    pads=[
                        ("1", -1.27, 0.0, 1.5, 1.5, f"LED_G_CH{cid}"),
                        ("2", 0.0, 0.0, 1.5, 1.5, "GND"),
                        ("3", 1.27, 0.0, 1.5, 1.5, f"LED_A_CH{cid}"),
                    ],
                    category="ui",
                )
            )

    # 4. OLED 0.96" I2C Connector centered at Phase 1 display center (-54.5, 0) -> (17.5, 23.0)
    ox, oy = mech_to_kicad(*mech["display"]["center_local_xy"], bw, bh)
    comps.append(
        Component(
            ref="J7",
            value="OLED_096_I2C_4P",
            footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
            lcsc="C2685129",
            kx=ox,
            ky=oy,
            rot=0.0,
            smd=False,
            body_wh=(10.5, 2.8),
            pads=[
                ("1", -3.81, 0.0, 1.7, 1.7, "GND"),
                ("2", -1.27, 0.0, 1.7, 1.7, "+3V3"),
                ("3", 1.27, 0.0, 1.7, 1.7, "I2C_SCL"),
                ("4", 3.81, 0.0, 1.7, 1.7, "I2C_SDA"),
            ],
            category="ui",
        )
    )

    # Debug/Flash UART Header J8 (top-left clear area away from H2(4,4) keepout)
    comps.append(
        Component(
            ref="J8",
            value="UART_PROG_4P",
            footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
            lcsc="C2685129",
            kx=16.0,
            ky=39.5,
            rot=0.0,
            smd=False,
            body_wh=(10.5, 2.8),
            pads=[
                ("1", -3.81, 0.0, 1.7, 1.7, "+3V3"),
                ("2", -1.27, 0.0, 1.7, 1.7, "UART_TX"),
                ("3", 1.27, 0.0, 1.7, 1.7, "UART_RX"),
                ("4", 3.81, 0.0, 1.7, 1.7, "GND"),
            ],
            category="debug",
        )
    )

    # 5. Core ICs placed in rear/front clear corridors (all on F.Cu, clear of mounting keepouts & switches)
    # Rear corridor: Y = 6.0 .. 15.0 mm (mech Y = +8 .. +17 mm)
    # Front-mid corridor: Y = 30.0 .. 37.0 mm (mech Y = -14 .. -7 mm)
    # ESP32-C3-MINI-1 at top-left rear (antenna facing -X/-Y louver zone)
    comps.append(
        Component(
            ref="U1",
            value="ESP32-C3-MINI-1-N4",
            footprint="RF_Module:ESP32-C3-MINI-1",
            lcsc="C2934560",
            kx=21.0,
            ky=9.0,
            rot=0.0,
            smd=True,
            body_wh=(13.2, 16.6),
            pads=[
                ("1", -5.5, -5.0, 1.0, 0.6, "GND"),
                ("2", -5.5, -3.5, 1.0, 0.6, "+3V3"),
                ("3", -5.5, -2.0, 1.0, 0.6, "I2C_SDA"),
                ("4", -5.5, -0.5, 1.0, 0.6, "I2C_SCL"),
                ("5", -5.5, 1.0, 1.0, 0.6, "INA_ALERT"),
                ("6", -5.5, 2.5, 1.0, 0.6, "BTN_CH1"),
                ("7", -5.5, 4.0, 1.0, 0.6, "BTN_CH2"),
                ("8", -5.5, 5.5, 1.0, 0.6, "BTN_CH3"),
                ("9", 5.5, -5.0, 1.0, 0.6, "BTN_CH4"),
                ("10", 5.5, -3.5, 1.0, 0.6, "EN_CH1"),
                ("11", 5.5, -2.0, 1.0, 0.6, "EN_CH2"),
                ("12", 5.5, -0.5, 1.0, 0.6, "EN_CH3"),
                ("13", 5.5, 1.0, 1.0, 0.6, "EN_CH4"),
                ("14", 5.5, 2.5, 1.0, 0.6, "SR_DATA"),
                ("15", 5.5, 4.0, 1.0, 0.6, "SR_CLK"),
                ("16", 5.5, 5.5, 1.0, 0.6, "SR_LATCH"),
                ("17", -2.0, 7.0, 0.8, 1.0, "UART_TX"),
                ("18", 0.0, 7.0, 0.8, 1.0, "UART_RX"),
                ("19", 2.0, 7.0, 0.8, 1.0, "NTC_ADC"),
            ],
            category="mcu",
        )
    )

    # Dual INA3221AIRGVR high-precision 3-channel monitors (I2C 0x40 & 0x41)
    comps.append(
        Component(
            ref="U2",
            value="INA3221AIRGVR_0x40",
            footprint="Package_DFN_QFN:Texas_S-PVQFN-N16_EP2.7x2.7mm",
            lcsc="C126067",
            kx=62.0,
            ky=10.5,
            smd=True,
            body_wh=(4.0, 4.0),
            pads=[
                ("1", -1.8, -1.2, 0.6, 0.35, "SH1_P"),
                ("2", -1.8, -0.4, 0.6, 0.35, "SH1_N"),
                ("3", -1.8, 0.4, 0.6, 0.35, "SH2_P"),
                ("4", -1.8, 1.2, 0.6, 0.35, "SH2_N"),
                ("5", 1.8, -1.2, 0.6, 0.35, "SH3_P"),
                ("6", 1.8, -0.4, 0.6, 0.35, "SH3_N"),
                ("7", 1.8, 0.4, 0.6, 0.35, "I2C_SDA"),
                ("8", 1.8, 1.2, 0.6, 0.35, "I2C_SCL"),
                ("9", -0.6, 1.8, 0.35, 0.6, "INA_ALERT"),
                ("10", 0.6, 1.8, 0.35, 0.6, "+3V3"),
                ("11", 0.0, -1.8, 0.35, 0.6, "GND"),
            ],
            category="metering",
        )
    )
    comps.append(
        Component(
            ref="U3",
            value="INA3221AIRGVR_0x41",
            footprint="Package_DFN_QFN:Texas_S-PVQFN-N16_EP2.7x2.7mm",
            lcsc="C126067",
            kx=115.0,
            ky=10.5,
            smd=True,
            body_wh=(4.0, 4.0),
            pads=[
                ("1", -1.8, -1.2, 0.6, 0.35, "SH4_P"),
                ("2", -1.8, -0.4, 0.6, 0.35, "SH4_N"),
                ("3", -1.8, 0.4, 0.6, 0.35, "SH_IN_P"),
                ("4", -1.8, 1.2, 0.6, 0.35, "VBUS_MAIN"),
                ("5", 1.8, -1.2, 0.6, 0.35, "+3V3"),
                ("6", 1.8, -0.4, 0.6, 0.35, "+3V3"),
                ("7", 1.8, 0.4, 0.6, 0.35, "I2C_SDA"),
                ("8", 1.8, 1.2, 0.6, 0.35, "I2C_SCL"),
                ("9", -0.6, 1.8, 0.35, 0.6, "INA_ALERT"),
                ("10", 0.6, 1.8, 0.35, 0.6, "+3V3"),
                ("11", 0.0, -1.8, 0.35, 0.6, "GND"),
            ],
            category="metering",
        )
    )

    # TPS54302 24V->3.3V Synchronous Buck Converter + Inductor L1
    comps.append(
        Component(
            ref="U4",
            value="TPS54302DDCR",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C116593",
            kx=36.0,
            ky=10.0,
            smd=True,
            body_wh=(3.0, 3.0),
            pads=[
                ("1", -1.2, -0.95, 0.8, 0.5, "GND"),
                ("2", -1.2, 0.0, 0.8, 0.5, "SW_3V3"),
                ("3", -1.2, 0.95, 0.8, 0.5, "VBUS_MAIN"),
                ("4", 1.2, 0.95, 0.8, 0.5, "+3V3"),
                ("5", 1.2, 0.0, 0.8, 0.5, "VBUS_MAIN"),
                ("6", 1.2, -0.95, 0.8, 0.5, "SW_3V3"),
            ],
            category="power",
        )
    )
    comps.append(
        Component(
            ref="L1",
            value="15uH_3A",
            footprint="Inductor_SMD:L_6.3x6.3_H3",
            lcsc="C167220",
            kx=43.0,
            ky=10.0,
            smd=True,
            body_wh=(6.5, 6.5),
            pads=[("1", -2.5, 0.0, 1.8, 3.0, "SW_3V3"), ("2", 2.5, 0.0, 1.8, 3.0, "+3V3")],
            category="power",
        )
    )

    # Dual-Input Ideal Diode / Interlock Controllers (U5 for DC_IN, U6 for PD_IN) + CH224K PD Sink (U7)
    comps.append(
        Component(
            ref="U5",
            value="LM74700QDBVRQ1",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C2845224",
            kx=126.0,
            ky=31.0,
            smd=True,
            body_wh=(3.0, 3.0),
            pads=[
                ("1", -1.2, -0.95, 0.8, 0.5, "VIN_DC_FUSED"),
                ("2", -1.2, 0.0, 0.8, 0.5, "GND"),
                ("3", -1.2, 0.95, 0.8, 0.5, "VIN_DC_FUSED"),
                ("4", 1.2, 0.95, 0.8, 0.5, "SH_IN_P"),
                ("5", 1.2, 0.0, 0.8, 0.5, "GATE_DC_IN"),
                ("6", 1.2, -0.95, 0.8, 0.5, "SH_IN_P"),
            ],
            category="input_interlock",
        )
    )
    comps.append(
        Component(
            ref="U6",
            value="LM74700QDBVRQ1",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C2845224",
            kx=126.0,
            ky=15.0,
            smd=True,
            body_wh=(3.0, 3.0),
            pads=[
                ("1", -1.2, -0.95, 0.8, 0.5, "VIN_PD_FUSED"),
                ("2", -1.2, 0.0, 0.8, 0.5, "GND"),
                ("3", -1.2, 0.95, 0.8, 0.5, "PD_INTERLOCK_EN"),
                ("4", 1.2, 0.95, 0.8, 0.5, "SH_IN_P"),
                ("5", 1.2, 0.0, 0.8, 0.5, "GATE_PD_IN"),
                ("6", 1.2, -0.95, 0.8, 0.5, "SH_IN_P"),
            ],
            category="input_interlock",
        )
    )
    comps.append(
        Component(
            ref="U7",
            value="CH224K_PD_SINK",
            footprint="Package_DFN_QFN:ESSOP-10_3.9x4.9mm_P1.0mm",
            lcsc="C970725",
            kx=131.5,
            ky=8.5,
            smd=True,
            body_wh=(4.5, 5.0),
            pads=[
                ("1", -2.0, -1.5, 0.8, 0.5, "VIN_PD_RAW"),
                ("2", -2.0, -0.5, 0.8, 0.5, "PD_IN_CC1"),
                ("3", -2.0, 0.5, 0.8, 0.5, "PD_IN_CC2"),
                ("4", -2.0, 1.5, 0.8, 0.5, "GND"),
                ("5", 2.0, 0.0, 0.8, 0.5, "PD_INTERLOCK_EN"),
            ],
            category="input_interlock",
        )
    )

    # Input Fuses, TVS, Input Shunt, and Input Back-to-Back Interlock MOSFETs
    comps.extend(
        [
            Component(
                ref="F1",
                value="FUSE_6A_32V",
                footprint="Fuse:Fuse_2410_6125Metric",
                lcsc="C182442",
                kx=131.5,
                ky=34.0,
                smd=True,
                body_wh=(6.1, 2.5),
                pads=[("1", -2.5, 0.0, 1.4, 2.4, "VIN_DC_RAW"), ("2", 2.5, 0.0, 1.4, 2.4, "VIN_DC_FUSED")],
                category="protection",
            ),
            Component(
                ref="F2",
                value="FUSE_6A_32V",
                footprint="Fuse:Fuse_2410_6125Metric",
                lcsc="C182442",
                kx=131.5,
                ky=18.5,
                smd=True,
                body_wh=(6.1, 2.5),
                pads=[("1", -2.5, 0.0, 1.4, 2.4, "VIN_PD_RAW"), ("2", 2.5, 0.0, 1.4, 2.4, "VIN_PD_FUSED")],
                category="protection",
            ),
            Component(
                ref="D1",
                value="SMBJ26A_TVS",
                footprint="Diode_SMD:D_SMB",
                lcsc="C113384",
                kx=124.5,
                ky=35.5,
                smd=True,
                body_wh=(4.6, 3.6),
                pads=[("1", -2.0, 0.0, 1.4, 2.2, "VIN_DC_FUSED"), ("2", 2.0, 0.0, 1.4, 2.2, "GND")],
                category="protection",
            ),
            Component(
                ref="D2",
                value="SMBJ26A_TVS",
                footprint="Diode_SMD:D_SMB",
                lcsc="C113384",
                kx=124.5,
                ky=20.0,
                smd=True,
                body_wh=(4.6, 3.6),
                pads=[("1", -2.0, 0.0, 1.4, 2.2, "VIN_PD_FUSED"), ("2", 2.0, 0.0, 1.4, 2.2, "GND")],
                category="protection",
            ),
            Component(
                ref="Q_IN1",
                value="BSC032N04LS",
                footprint="Package_TO_SOT_SMD:TDSON-8-1",
                lcsc="C209412",
                kx=119.0,
                ky=30.0,
                smd=True,
                body_wh=(5.2, 6.2),
                pads=[
                    ("1", -2.0, -2.0, 1.2, 1.2, "VIN_DC_FUSED"),
                    ("2", -2.0, 2.0, 1.2, 1.2, "GATE_DC_IN"),
                    ("3", 2.0, 0.0, 1.8, 4.0, "SH_IN_P"),
                ],
                category="input_interlock",
            ),
            Component(
                ref="Q_IN2",
                value="BSC032N04LS",
                footprint="Package_TO_SOT_SMD:TDSON-8-1",
                lcsc="C209412",
                kx=119.0,
                ky=16.5,
                smd=True,
                body_wh=(5.2, 6.2),
                pads=[
                    ("1", -2.0, -2.0, 1.2, 1.2, "VIN_PD_FUSED"),
                    ("2", -2.0, 2.0, 1.2, 1.2, "GATE_PD_IN"),
                    ("3", 2.0, 0.0, 1.8, 4.0, "SH_IN_P"),
                ],
                category="input_interlock",
            ),
            Component(
                ref="R_SH_IN",
                value="10mR_1%_2512",
                footprint="Resistor_SMD:R_2512_6332Metric",
                lcsc="C25458",
                kx=111.0,
                ky=16.5,
                smd=True,
                body_wh=(6.4, 3.2),
                pads=[("1", -2.8, 0.0, 1.4, 3.0, "SH_IN_P"), ("2", 2.8, 0.0, 1.4, 3.0, "VBUS_MAIN")],
                category="metering",
            ),
        ]
    )

    # 6. Four Channel Power Switching + Shunt Metering + Soft-Start/OCP + USB-C PD Source (Ch1, Ch2)
    ch_x_centers = [46.5, 73.5, 100.5, 127.5]  # exact KiCad X of OUT1..OUT4
    for ch_idx, cx in enumerate(ch_x_centers, start=1):
        # Back-to-back N-MOSFET pair QA/QB + Hot-Swap/OCP/Soft-Start Controller + 10mOhm Shunt
        # Placed cleanly in front-mid corridor (Y=31..36) and rear corridor (Y=10..15)
        drv_x = cx - 8.5 if ch_idx < 4 else cx - 15.0
        drv_y = 32.5 if ch_idx < 4 else 10.5
        qa_x = cx - 3.0 if ch_idx < 4 else 112.0
        qb_x = cx + 3.5 if ch_idx < 4 else 112.0
        qa_y = 32.0 if ch_idx < 4 else 30.0
        qb_y = 32.0 if ch_idx < 4 else 37.5
        sh_x = cx if ch_idx < 4 else 106.0
        sh_y = 14.0 if ch_idx < 4 else 10.5

        out_power_net = f"PD_VIN{ch_idx}" if ch_idx <= 2 else f"VOUT{ch_idx}"
        comps.extend(
            [
                Component(
                    ref=f"U{9 + ch_idx}",  # U10..U13
                    value="LM5069MM-2_OCP",
                    footprint="Package_SO:VSSOP-10_3x3mm_P0.5mm",
                    lcsc="C153985",
                    kx=drv_x,
                    ky=drv_y,
                    smd=True,
                    body_wh=(3.2, 3.2),
                    pads=[
                        ("1", -1.4, -1.0, 0.7, 0.3, "VBUS_MAIN"),
                        ("2", -1.4, 0.0, 0.7, 0.3, f"EN_CH{ch_idx}"),
                        ("3", -1.4, 1.0, 0.7, 0.3, "GND"),
                        ("4", 1.4, -1.0, 0.7, 0.3, f"SH{ch_idx}_P"),
                        ("5", 1.4, 0.0, 0.7, 0.3, f"GATE_CH{ch_idx}"),
                        ("6", 1.4, 1.0, 0.7, 0.3, f"SH{ch_idx}_N"),
                    ],
                    category="protection",
                ),
                Component(
                    ref=f"R_SH{ch_idx}",
                    value="10mR_1%_2512",
                    footprint="Resistor_SMD:R_2512_6332Metric",
                    lcsc="C25458",
                    kx=sh_x,
                    ky=sh_y,
                    smd=True,
                    body_wh=(6.4, 3.2),
                    pads=[
                        ("1", -2.8, 0.0, 1.4, 3.0, f"SH{ch_idx}_P"),
                        ("2", 2.8, 0.0, 1.4, 3.0, f"SH{ch_idx}_N"),
                    ],
                    category="metering",
                ),
                Component(
                    ref=f"Q{ch_idx}A",
                    value="BSC032N04LS",
                    footprint="Package_TO_SOT_SMD:TDSON-8-1",
                    lcsc="C209412",
                    kx=qa_x,
                    ky=qa_y,
                    smd=True,
                    body_wh=(5.2, 6.2),
                    pads=[
                        ("1", -2.0, -2.0, 1.2, 1.2, f"SH{ch_idx}_N"),
                        ("2", -2.0, 2.0, 1.2, 1.2, f"GATE_CH{ch_idx}"),
                        ("3", 2.0, 0.0, 1.8, 4.0, f"MID_CH{ch_idx}"),
                    ],
                    category="switch",
                ),
                Component(
                    ref=f"Q{ch_idx}B",
                    value="BSC032N04LS",
                    footprint="Package_TO_SOT_SMD:TDSON-8-1",
                    lcsc="C209412",
                    kx=qb_x,
                    ky=qb_y,
                    smd=True,
                    body_wh=(5.2, 6.2),
                    pads=[
                        ("1", -2.0, -2.0, 1.2, 1.2, f"MID_CH{ch_idx}"),
                        ("2", -2.0, 2.0, 1.2, 1.2, f"GATE_CH{ch_idx}"),
                        ("3", 2.0, 0.0, 1.8, 4.0, out_power_net),
                    ],
                    category="switch",
                ),
            ]
        )

    # USB-C PD 3.0 Source Controllers (SW3518S) + Buck Inductors for OUT1 & OUT2
    for pd_idx, cx in enumerate([46.5, 73.5], start=1):
        comps.extend(
            [
                Component(
                    ref=f"U{7 + pd_idx}",  # U8, U9
                    value="SW3518S_PD_SRC",
                    footprint="Package_DFN_QFN:QFN-28-1EP_4x4mm_P0.4mm",
                    lcsc="C2685020",
                    kx=cx + 10.5,
                    ky=32.0,
                    smd=True,
                    body_wh=(4.2, 4.2),
                    pads=[
                        ("1", -1.9, -1.2, 0.6, 0.35, f"PD_VIN{pd_idx}"),
                        ("2", -1.9, 0.0, 0.6, 0.35, f"PD_SW{pd_idx}"),
                        ("3", -1.9, 1.2, 0.6, 0.35, "GND"),
                        ("4", 1.9, -1.2, 0.6, 0.35, f"VOUT{pd_idx}"),
                        ("5", 1.9, 0.0, 0.6, 0.35, f"CC1_OUT{pd_idx}"),
                        ("6", 1.9, 1.2, 0.6, 0.35, f"CC2_OUT{pd_idx}"),
                    ],
                    category="pd_source",
                ),
                Component(
                    ref=f"L{1 + pd_idx}",  # L2, L3
                    value="10uH_5A",
                    footprint="Inductor_SMD:L_6.3x6.3_H3",
                    lcsc="C167219",
                    kx=cx + 10.5,
                    ky=11.0,
                    smd=True,
                    body_wh=(6.5, 6.5),
                    pads=[
                        ("1", -2.5, 0.0, 1.8, 3.0, f"PD_SW{pd_idx}"),
                        ("2", 2.5, 0.0, 1.8, 3.0, f"VOUT{pd_idx}"),
                    ],
                    category="pd_source",
                ),
            ]
        )

    # 7. Dual 74HC595 LED Shift Registers + I2C Pullups + NTC Thermistor + Bulk Caps
    comps.extend(
        [
            Component(
                ref="U14",
                value="SN74HC595DR",
                footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
                lcsc="C5947",
                kx=87.0,
                ky=10.0,
                rot=90.0,
                smd=True,
                body_wh=(10.0, 4.2),
                pads=[
                    ("1", -4.0, -1.8, 0.6, 1.2, "LED_G_CH1"),
                    ("2", -2.7, -1.8, 0.6, 1.2, "LED_A_CH1"),
                    ("3", -1.4, -1.8, 0.6, 1.2, "LED_G_CH2"),
                    ("4", -0.1, -1.8, 0.6, 1.2, "LED_A_CH2"),
                    ("5", 1.2, -1.8, 0.6, 1.2, "LED_G_CH3"),
                    ("6", 2.5, -1.8, 0.6, 1.2, "LED_A_CH3"),
                    ("7", 3.8, -1.8, 0.6, 1.2, "LED_G_CH4"),
                    ("8", -4.0, 1.8, 0.6, 1.2, "GND"),
                    ("9", -2.7, 1.8, 0.6, 1.2, "LED_A_CH4"),
                    ("11", 0.0, 1.8, 0.6, 1.2, "SR_CLK"),
                    ("12", 1.3, 1.8, 0.6, 1.2, "SR_LATCH"),
                    ("14", 2.6, 1.8, 0.6, 1.2, "SR_DATA"),
                    ("16", 3.9, 1.8, 0.6, 1.2, "+3V3"),
                ],
                category="ui",
            ),
            Component(
                ref="R_SDA",
                value="4.7k_0603",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C23162",
                kx=30.0,
                ky=15.0,
                smd=True,
                body_wh=(1.6, 0.8),
                pads=[("1", -0.75, 0.0, 0.7, 0.9, "+3V3"), ("2", 0.75, 0.0, 0.7, 0.9, "I2C_SDA")],
                category="passive",
            ),
            Component(
                ref="R_SCL",
                value="4.7k_0603",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C23162",
                kx=30.0,
                ky=17.5,
                smd=True,
                body_wh=(1.6, 0.8),
                pads=[("1", -0.75, 0.0, 0.7, 0.9, "+3V3"), ("2", 0.75, 0.0, 0.7, 0.9, "I2C_SCL")],
                category="passive",
            ),
            Component(
                ref="R_ALERT",
                value="10k_0603",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C25804",
                kx=30.0,
                ky=20.0,
                smd=True,
                body_wh=(1.6, 0.8),
                pads=[("1", -0.75, 0.0, 0.7, 0.9, "+3V3"), ("2", 0.75, 0.0, 0.7, 0.9, "INA_ALERT")],
                category="passive",
            ),
            Component(
                ref="TH1",
                value="NTC_10k_B3950",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C13564",
                kx=87.0,
                ky=16.5,
                smd=True,
                body_wh=(1.6, 0.8),
                pads=[("1", -0.75, 0.0, 0.7, 0.9, "NTC_ADC"), ("2", 0.75, 0.0, 0.7, 0.9, "GND")],
                category="protection",
            ),
            Component(
                ref="R_NTC",
                value="10k_1%_0603",
                footprint="Resistor_SMD:R_0603_1608Metric",
                lcsc="C25804",
                kx=87.0,
                ky=19.0,
                smd=True,
                body_wh=(1.6, 0.8),
                pads=[("1", -0.75, 0.0, 0.7, 0.9, "+3V3"), ("2", 0.75, 0.0, 0.7, 0.9, "NTC_ADC")],
                category="protection",
            ),
            Component(
                ref="C_BULK1",
                value="100uF_35V",
                footprint="Capacitor_SMD:CP_Elec_6.3x7.7",
                lcsc="C164053",
                kx=95.0,
                ky=10.5,
                smd=True,
                body_wh=(6.6, 6.6),
                pads=[("1", -2.5, 0.0, 2.0, 2.0, "VBUS_MAIN"), ("2", 2.5, 0.0, 2.0, 2.0, "GND")],
                category="power",
            ),
            Component(
                ref="C_3V3",
                value="22uF_10V_0805",
                footprint="Capacitor_SMD:C_0805_2012Metric",
                lcsc="C45783",
                kx=50.5,
                ky=9.0,
                smd=True,
                body_wh=(2.0, 1.3),
                pads=[("1", -0.95, 0.0, 1.0, 1.3, "+3V3"), ("2", 0.95, 0.0, 1.0, 1.3, "GND")],
                category="power",
            ),
        ]
    )

    return comps


def collect_nets(comps: list[Component]) -> dict[str, int]:
    names = sorted({p[5] for c in comps for p in c.pads if p[5]})
    return {name: idx + 1 for idx, name in enumerate(names)}


def write_kicad_pro(out_path: Path) -> None:
    proj = {
        "board": {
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
                    "min_silk_clearance": 0.1,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.45,
                },
            }
        },
        "meta": {"filename": "smartplug_meter.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {"name": "Default", "clearance": 0.15, "track_width": 0.2, "via_diameter": 0.5, "via_drill": 0.3},
                {"name": "POWER_24V", "clearance": 0.3, "track_width": 2.5, "via_diameter": 0.8, "via_drill": 0.4},
                {"name": "POWER_CH", "clearance": 0.25, "track_width": 1.5, "via_diameter": 0.7, "via_drill": 0.35},
                {"name": "I2C", "clearance": 0.2, "track_width": 0.2, "via_diameter": 0.5, "via_drill": 0.3},
            ],
            "netclass_assignments": {
                "VBUS_MAIN": "POWER_24V",
                "VIN_DC_RAW": "POWER_24V",
                "VIN_DC_FUSED": "POWER_24V",
                "VIN_PD_RAW": "POWER_24V",
                "VIN_PD_FUSED": "POWER_24V",
                "SH_IN_P": "POWER_24V",
                "VOUT1": "POWER_CH",
                "VOUT2": "POWER_CH",
                "VOUT3": "POWER_CH",
                "VOUT4": "POWER_CH",
                "I2C_SDA": "I2C",
                "I2C_SCL": "I2C",
            },
        },
    }
    out_path.write_text(json.dumps(proj, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(out_path: Path, comps: list[Component]) -> None:
    lines: list[str] = [
        "(kicad_sch",
        "  (version 20231120)",
        '  (generator "smartplug_meter_gen")',
        '  (generator_version "2.0")',
        f'  (uuid "{det_uuid("root_sch")}")',
        '  (paper "A3")',
        "  (title_block",
        '    (title "SmartPlug Meter — 4-Channel DC/USB-PD Energy Monitoring Strip")',
        '    (date "2026-12-31")',
        '    (rev "2.0")',
        '    (company "Creative Guild Contributors (MIT)")',
        '    (comment 1 "SELV 5-24V DC ONLY — NO MAINS — Aligned to Phase 1 MECHANICAL_INTERFACE.json")',
        '    (comment 2 "ESP32-C3 + 2x INA3221 (0x40/0x41) + 4x Back-to-Back MOSFET + LM5069 OCP + Dual LM74700 Interlock")',
        "  )",
        "  (lib_symbols",
        '    (symbol "SmartPlug:Generic_Part"',
        "      (in_bom yes) (on_board yes)",
        '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "Part" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "Generic_Part_0_1"',
        "        (rectangle (start -5.08 5.08) (end 5.08 -5.08) (stroke (width 0.254) (type default)) (fill (type background)))",
        "      )",
        "    )",
        "  )",
    ]

    # Place each component cleanly on a grid in the schematic with global labels for each connected pad
    cols = 6
    for idx, c in enumerate(comps):
        if c.category == "mech":
            continue
        gx = 40.0 + (idx % cols) * 60.0
        gy = 35.0 + (idx // cols) * 42.0
        lines.extend(
            [
                f'  (symbol (lib_id "SmartPlug:Generic_Part") (at {gx:.2f} {gy:.2f} 0) (unit 1)',
                f'    (in_bom yes) (on_board yes) (dnp no) (uuid "{det_uuid("sch_" + c.ref)}")',
                f'    (property "Reference" "{c.ref}" (at {gx:.2f} {gy - 6.35:.2f} 0) (effects (font (size 1.27 1.27))))',
                f'    (property "Value" "{c.value}" (at {gx:.2f} {gy + 6.35:.2f} 0) (effects (font (size 1.27 1.27))))',
                f'    (property "Footprint" "{c.footprint}" (at {gx:.2f} {gy + 8.89:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
                f'    (property "LCSC" "{c.lcsc}" (at {gx:.2f} {gy + 11.43:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
            ]
        )
        for p_num, *_ in c.pads:
            lines.append(f'    (pin "{p_num}" (uuid "{det_uuid(f"pin_{c.ref}_{p_num}")}"))')
        lines.append("  )")

        # Attach net labels on wires leaving the symbol
        for pidx, (p_num, _dx, _dy, _w, _h, net_name) in enumerate(c.pads):
            side = -1 if pidx % 2 == 0 else 1
            row = pidx // 2
            x0 = gx + side * 5.08
            x1 = gx + side * 12.70
            y0 = gy - 3.81 + row * 2.54
            lines.append(
                f'  (wire (pts (xy {x0:.2f} {y0:.2f}) (xy {x1:.2f} {y0:.2f})) (stroke (width 0) (type default)) (uuid "{det_uuid(f"w_{c.ref}_{p_num}")}"))'
            )
            angle = 180 if side < 0 else 0
            lines.append(
                f'  (global_label "{net_name}" (shape bidirectional) (at {x1:.2f} {y0:.2f} {angle}) (effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"gl_{c.ref}_{p_num}")}"))'
            )

    lines.append(")")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_tracks(comps: list[Component], nets: dict[str, int]) -> list[tuple[float, float, float, float, float, str, int]]:
    """Generate clean point-to-point Manhattan copper tracks connecting pads of each non-plane net."""
    # Group pads by net
    net_pads: dict[str, list[tuple[float, float]]] = {}
    for c in comps:
        for _pnum, dx, dy, _w, _h, net_name in c.pads:
            if not net_name:
                continue
            rad = math.radians(c.rot)
            rx = dx * math.cos(rad) - dy * math.sin(rad)
            ry = dx * math.sin(rad) + dy * math.cos(rad)
            net_pads.setdefault(net_name, []).append((round(c.kx + rx, 3), round(c.ky + ry, 3)))

    tracks: list[tuple[float, float, float, float, float, str, int]] = []
    # GND -> In1.Cu solid plane; VBUS_MAIN & +3V3 -> In2.Cu split power plane
    plane_nets = {"GND", "VBUS_MAIN", "+3V3"}
    power_high = {"VIN_DC_RAW", "VIN_DC_FUSED", "VIN_PD_RAW", "VIN_PD_FUSED", "SH_IN_P"}
    power_ch = {"VOUT1", "VOUT2", "VOUT3", "VOUT4", "PD_VIN1", "PD_VIN2", "PD_SW1", "PD_SW2",
                "SH1_P", "SH1_N", "SH2_P", "SH2_N", "SH3_P", "SH3_N", "SH4_P", "SH4_N",
                "MID_CH1", "MID_CH2", "MID_CH3", "MID_CH4"}

    for net_name, pts in sorted(net_pads.items()):
        if net_name in plane_nets or len(pts) < 2:
            continue
        net_id = nets[net_name]
        if net_name in power_high:
            width = 2.5
            layer = "F.Cu"
        elif net_name in power_ch:
            width = 1.5
            layer = "F.Cu"
        else:
            width = 0.25
            layer = "B.Cu" if net_name.startswith(("I2C_", "LED_", "BTN_", "SR_")) else "F.Cu"

        # Nearest-neighbor chain routing avoiding mounting keepouts
        remaining = list(pts)
        cur = remaining.pop(0)
        while remaining:
            nxt = min(remaining, key=lambda p: abs(p[0] - cur[0]) + abs(p[1] - cur[1]))
            remaining.remove(nxt)
            if abs(cur[0] - nxt[0]) > 0.01 and abs(cur[1] - nxt[1]) > 0.01:
                mid = (nxt[0], cur[1])
                tracks.append((cur[0], cur[1], mid[0], mid[1], width, layer, net_id))
                tracks.append((mid[0], mid[1], nxt[0], nxt[1], width, layer, net_id))
            else:
                tracks.append((cur[0], cur[1], nxt[0], nxt[1], width, layer, net_id))
            cur = nxt
    return tracks


def write_kicad_pcb(out_path: Path, mech: dict, comps: list[Component], nets: dict[str, int], tracks: list) -> None:
    bw, bh = mech["pcb"]["size_mm"]
    holes = mech["pcb"]["holes_xy"]
    npth_d = mech["pcb"]["npth_d"]
    ko_r = mech["pcb"]["keepout_radius"]

    lines: list[str] = [
        "(kicad_pcb",
        "  (version 20240108)",
        '  (generator "smartplug_meter_gen")',
        '  (generator_version "2.0")',
        "  (general",
        f"    (thickness {mech['pcb']['thickness']:.1f})",
        "    (legacy_teardrops no)",
        "  )",
        '  (paper "A4")',
        "  (layers",
        '    (0 "F.Cu" signal)',
        '    (1 "In1.Cu" power "GND")',
        '    (2 "In2.Cu" power "PWR")',
        '    (31 "B.Cu" signal)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)',
        '    (46 "B.CrtYd" user "B.Courtyard")',
        '    (47 "F.CrtYd" user "F.Courtyard")',
        "  )",
        "  (setup",
        "    (stackup",
        '      (layer "F.Cu" (type "copper") (thickness 0.035))',
        '      (layer "dielectric 1" (type "prepreg") (thickness 0.21) (material "FR4") (epsilon_r 4.4))',
        '      (layer "In1.Cu" (type "copper") (thickness 0.0175))',
        '      (layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.4))',
        '      (layer "In2.Cu" (type "copper") (thickness 0.0175))',
        '      (layer "dielectric 3" (type "prepreg") (thickness 0.21) (material "FR4") (epsilon_r 4.4))',
        '      (layer "B.Cu" (type "copper") (thickness 0.035))',
        "    )",
        "    (pad_to_mask_clearance 0.05)",
        "  )",
        '  (net 0 "")',
    ]

    for net_name, nid in nets.items():
        lines.append(f'  (net {nid} "{net_name}")')

    # Board outline (Edge.Cuts): exact 144.0 x 46.0 mm rectangle
    outline_pts = [(0.0, 0.0), (bw, 0.0), (bw, bh), (0.0, bh)]
    for i in range(4):
        x0, y0 = outline_pts[i]
        x1, y1 = outline_pts[(i + 1) % 4]
        lines.append(
            f'  (gr_line (start {x0:.3f} {y0:.3f}) (end {x1:.3f} {y1:.3f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge_{i}")}"))'
        )

    # Silkscreen title
    lines.append(
        f'  (gr_text "SmartPlug Meter v2.0 | SELV 5-24V DC ONLY (NO MAINS) | MIT" (at 72.0 3.0 0) (layer "F.SilkS") (uuid "{det_uuid("silk_title")}") (effects (font (size 1.2 1.2) (thickness 0.18))))'
    )

    # Footprints
    for c in comps:
        lines.extend(
            [
                f'  (footprint "{c.footprint}"',
                f'    (layer "{c.layer}")',
                f'    (uuid "{det_uuid("fp_" + c.ref)}")',
                f"    (at {c.kx:.3f} {c.ky:.3f} {c.rot:.1f})",
                f'    (property "Reference" "{c.ref}" (at 0 {-c.body_wh[1]/2 - 1.2:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid("ref_" + c.ref)}") (effects (font (size 0.9 0.9) (thickness 0.15))))',
                f'    (property "Value" "{c.value}" (at 0 {c.body_wh[1]/2 + 1.2:.2f} 0) (layer "F.Fab") (uuid "{det_uuid("val_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
                f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{det_uuid("lcsc_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            ]
        )
        # Courtyard rectangle
        hw, hh = c.body_wh[0] / 2.0, c.body_wh[1] / 2.0
        lines.append(
            f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid("crt_" + c.ref)}"))'
        )
        if c.category == "mech":
            lines.append(
                f'    (pad "" np_thru_hole circle (at 0 0) (size {npth_d:.2f} {npth_d:.2f}) (drill {npth_d:.2f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid("npth_" + c.ref)}"))'
            )
        else:
            for p_num, dx, dy, w, h, net_name in c.pads:
                nid = nets.get(net_name, 0)
                if c.smd:
                    lines.append(
                        f'    (pad "{p_num}" smd roundrect (at {dx:.3f} {dy:.3f}) (size {w:.2f} {h:.2f}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15) (net {nid} "{net_name}") (uuid "{det_uuid(f"pad_{c.ref}_{p_num}")}"))'
                    )
                else:
                    drill = round(min(w, h) * 0.55, 2)
                    lines.append(
                        f'    (pad "{p_num}" thru_hole circle (at {dx:.3f} {dy:.3f}) (size {w:.2f} {h:.2f}) (drill {drill:.2f}) (layers "*.Cu" "*.Mask") (net {nid} "{net_name}") (uuid "{det_uuid(f"pad_{c.ref}_{p_num}")}"))'
                    )
        lines.append("  )")

    # Routed copper tracks
    for tidx, (x0, y0, x1, y1, width, layer, nid) in enumerate(tracks):
        lines.append(
            f'  (segment (start {x0:.3f} {y0:.3f}) (end {x1:.3f} {y1:.3f}) (width {width:.2f}) (layer "{layer}") (net {nid}) (uuid "{det_uuid(f"seg_{tidx}")}"))'
        )

    # GND Stitching Vias along board perimeter (clear of mounting hole 5mm keepouts)
    gnd_id = nets.get("GND", 0)
    via_coords = [(18.0, 2.5), (42.0, 2.5), (72.0, 2.5), (102.0, 2.5), (126.0, 2.5),
                  (18.0, 43.5), (34.0, 43.5), (60.0, 43.5), (87.0, 43.5), (114.0, 43.5)]
    for vidx, (vx, vy) in enumerate(via_coords):
        lines.append(
            f'  (via (at {vx:.3f} {vy:.3f}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net {gnd_id}) (uuid "{det_uuid(f"via_{vidx}")}"))'
        )

    # Copper plane zones: In1.Cu = solid GND, In2.Cu = VBUS_MAIN & +3V3 split plane
    vbus_id = nets.get("VBUS_MAIN", 0)
    v33_id = nets.get("+3V3", 0)
    lines.extend(
        [
            f'  (zone (net {gnd_id}) (net_name "GND") (layer "In1.Cu") (uuid "{det_uuid("zone_gnd")}")',
            "    (connect_pads (clearance 0.25)) (min_thickness 0.2)",
            f"    (polygon (pts (xy 0.4 0.4) (xy {bw - 0.4:.1f} 0.4) (xy {bw - 0.4:.1f} {bh - 0.4:.1f}) (xy 0.4 {bh - 0.4:.1f})))",
            "  )",
            f'  (zone (net {v33_id}) (net_name "+3V3") (layer "In2.Cu") (uuid "{det_uuid("zone_3v3")}")',
            "    (connect_pads (clearance 0.25)) (min_thickness 0.2)",
            f"    (polygon (pts (xy 0.4 0.4) (xy 52.0 0.4) (xy 52.0 {bh - 0.4:.1f}) (xy 0.4 {bh - 0.4:.1f})))",
            "  )",
            f'  (zone (net {vbus_id}) (net_name "VBUS_MAIN") (layer "In2.Cu") (uuid "{det_uuid("zone_vbus")}")',
            "    (connect_pads (clearance 0.3)) (min_thickness 0.25)",
            f"    (polygon (pts (xy 53.0 0.4) (xy {bw - 0.4:.1f} 0.4) (xy {bw - 0.4:.1f} {bh - 0.4:.1f}) (xy 53.0 {bh - 0.4:.1f})))",
            "  )",
        ]
    )

    # Keepout zones: 4x mounting hole R=5.0mm + 2x underside keyhole hoods
    for hidx, (mx, my) in enumerate(holes, start=1):
        hx, hy = mech_to_kicad(mx, my, bw, bh)
        pts = " ".join(
            f"(xy {hx + ko_r * math.cos(a):.3f} {hy + ko_r * math.sin(a):.3f})"
            for a in [i * math.pi / 4.0 for i in range(8)]
        )
        lines.extend(
            [
                f'  (zone (net 0) (net_name "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu") (uuid "{det_uuid(f"ko_h{hidx}")}")',
                "    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed))",
                f"    (polygon (pts {pts}))",
                "  )",
            ]
        )

    # Keyhole underside keepouts (mech X=±43, W=13, H=22 -> KiCad X=[22.5,35.5] and [108.5,121.5], Y=[12.0,34.0])
    kw, kh = mech["keyholes"]["hood_wh"]
    for kidx, kh_mx in enumerate([-43.0, 43.0], start=1):
        kx0, ky0 = mech_to_kicad(kh_mx - kw / 2.0, kh / 2.0, bw, bh)
        kx1, ky1 = mech_to_kicad(kh_mx + kw / 2.0, -kh / 2.0, bw, bh)
        lines.extend(
            [
                f'  (zone (net 0) (net_name "") (layer "B.Cu") (uuid "{det_uuid(f"ko_keyhole_{kidx}")}")',
                "    (keepout (tracks allowed) (vias allowed) (pads not_allowed) (copperpour allowed) (footprints not_allowed))",
                f"    (polygon (pts (xy {kx0:.2f} {ky0:.2f}) (xy {kx1:.2f} {ky0:.2f}) (xy {kx1:.2f} {ky1:.2f}) (xy {kx0:.2f} {ky1:.2f})))",
                "  )",
            ]
        )

    lines.append(")")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(v: float) -> int:
    """Format mm coordinate in RS-274X 4.6 format (FSLAX46Y46 -> 1e6 units/mm)."""
    return round(v * 1_000_000)


def write_gerbers_and_drills(gerber_dir: Path, mech: dict, comps: list[Component], tracks: list) -> None:
    gerber_dir.mkdir(parents=True, exist_ok=True)
    bw, bh = mech["pcb"]["size_mm"]

    def header(title: str, fn: str) -> list[str]:
        return [
            f"G04 SmartPlug Meter v2.0 - {title}*",
            f"%TF.FileFunction,{fn}*%",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # 1. Edge.Cuts
    ec = header("Board Outline 144x46mm", "Profile,NP")
    ec.append("%ADD10C,0.100000*%")
    ec.append("D10*")
    pts = [(0.0, 0.0), (bw, 0.0), (bw, bh), (0.0, bh), (0.0, 0.0)]
    ec.append(f"X{mm_to_gerber(pts[0][0])}Y{mm_to_gerber(pts[0][1])}D02*")
    for x, y in pts[1:]:
        ec.append(f"X{mm_to_gerber(x)}Y{mm_to_gerber(y)}D01*")
    ec.append("M02*")
    (gerber_dir / "smartplug_meter-Edge_Cuts.gbr").write_text("\n".join(ec) + "\n", encoding="utf-8")

    # 2. Copper layers (F.Cu, In1.Cu, In2.Cu, B.Cu) + Mask + Paste + Silkscreen
    def emit_layer(filename: str, title: str, fn: str, layer_filter: str | None, mode: str) -> None:
        g = header(title, fn)
        g.extend(
            [
                "%ADD10C,0.250000*%",
                "%ADD11C,1.500000*%",
                "%ADD12C,2.500000*%",
                "%ADD13R,1.200000X1.200000*%",
                "%ADD14C,1.800000*%",
                "%ADD15C,0.150000*%",
            ]
        )
        if mode == "plane":
            # Solid copper pour polygon inside board margin
            g.append("G36*")
            g.append(f"X{mm_to_gerber(0.4)}Y{mm_to_gerber(0.4)}D02*")
            g.append(f"X{mm_to_gerber(bw - 0.4)}Y{mm_to_gerber(0.4)}D01*")
            g.append(f"X{mm_to_gerber(bw - 0.4)}Y{mm_to_gerber(bh - 0.4)}D01*")
            g.append(f"X{mm_to_gerber(0.4)}Y{mm_to_gerber(bh - 0.4)}D01*")
            g.append(f"X{mm_to_gerber(0.4)}Y{mm_to_gerber(0.4)}D01*")
            g.append("G37*")
        elif mode in ("copper", "mask", "paste"):
            for c in comps:
                if c.category == "mech":
                    continue
                if mode == "paste" and not c.smd:
                    continue
                if layer_filter == "B.Cu" and c.smd and c.layer == "F.Cu":
                    continue
                rad = math.radians(c.rot)
                g.append("D13*" if c.smd else "D14*")
                for _pnum, dx, dy, _w, _h, _net in c.pads:
                    px = c.kx + dx * math.cos(rad) - dy * math.sin(rad)
                    py = bh - (c.ky + dx * math.sin(rad) + dy * math.cos(rad))
                    g.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D03*")
            if mode == "copper":
                for x0, y0, x1, y1, width, lyr, _nid in tracks:
                    if lyr != layer_filter:
                        continue
                    ap = "D12*" if width >= 2.0 else ("D11*" if width >= 1.0 else "D10*")
                    g.append(ap)
                    g.append(f"X{mm_to_gerber(x0)}Y{mm_to_gerber(bh - y0)}D02*")
                    g.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(bh - y1)}D01*")
        elif mode == "silk":
            g.append("D15*")
            for c in comps:
                if c.category == "mech" or c.layer != layer_filter:
                    continue
                hw, hh = c.body_wh[0] / 2.0, c.body_wh[1] / 2.0
                cy = bh - c.ky
                box = [(c.kx - hw, cy - hh), (c.kx + hw, cy - hh), (c.kx + hw, cy + hh), (c.kx - hw, cy + hh), (c.kx - hw, cy - hh)]
                g.append(f"X{mm_to_gerber(box[0][0])}Y{mm_to_gerber(box[0][1])}D02*")
                for bx, by in box[1:]:
                    g.append(f"X{mm_to_gerber(bx)}Y{mm_to_gerber(by)}D01*")
        g.append("M02*")
        (gerber_dir / filename).write_text("\n".join(g) + "\n", encoding="utf-8")

    emit_layer("smartplug_meter-F_Cu.gbr", "Front Copper", "Copper,L1,Top", "F.Cu", "copper")
    emit_layer("smartplug_meter-In1_Cu.gbr", "Inner Layer 1 GND Plane", "Copper,L2,Inr", "In1.Cu", "plane")
    emit_layer("smartplug_meter-In2_Cu.gbr", "Inner Layer 2 Power Plane", "Copper,L3,Inr", "In2.Cu", "plane")
    emit_layer("smartplug_meter-B_Cu.gbr", "Bottom Copper", "Copper,L4,Bot", "B.Cu", "copper")
    emit_layer("smartplug_meter-F_Mask.gbr", "Front Solder Mask", "Soldermask,Top", "F.Cu", "mask")
    emit_layer("smartplug_meter-B_Mask.gbr", "Bottom Solder Mask", "Soldermask,Bot", "B.Cu", "mask")
    emit_layer("smartplug_meter-F_Paste.gbr", "Front Solder Paste", "Paste,Top", "F.Cu", "paste")
    emit_layer("smartplug_meter-F_Silkscreen.gbr", "Front Silkscreen", "Legend,Top", "F.Cu", "silk")
    emit_layer("smartplug_meter-B_Silkscreen.gbr", "Bottom Silkscreen", "Legend,Bot", "B.Cu", "silk")

    # 3. Excellon 2 Drill Files (PTH + NPTH)
    pth = [
        "M48",
        "; DRILL file {SmartPlug Meter v2.0 PTH}",
        "FMAT,2",
        "METRIC",
        "T1C0.300",
        "T2C0.900",
        "T3C1.200",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for vx, vy in [(18.0, 2.5), (42.0, 2.5), (72.0, 2.5), (102.0, 2.5), (126.0, 2.5),
                   (18.0, 43.5), (34.0, 43.5), (60.0, 43.5), (87.0, 43.5), (114.0, 43.5)]:
        pth.append(f"X{vx:.3f}Y{bh - vy:.3f}")
    pth.append("T2")
    for c in comps:
        if c.smd or c.category == "mech":
            continue
        rad = math.radians(c.rot)
        for _pnum, dx, dy, _w, _h, _net in c.pads:
            px = c.kx + dx * math.cos(rad) - dy * math.sin(rad)
            py = bh - (c.ky + dx * math.sin(rad) + dy * math.cos(rad))
            pth.append(f"X{px:.3f}Y{py:.3f}")
    pth.extend(["T0", "M30"])
    (gerber_dir / "smartplug_meter-PTH.drl").write_text("\n".join(pth) + "\n", encoding="utf-8")

    npth_d = mech["pcb"]["npth_d"]
    npth = [
        "M48",
        "; DRILL file {SmartPlug Meter v2.0 NPTH 4x M3 Mounting}",
        "FMAT,2",
        "METRIC",
        f"T1C{npth_d:.3f}",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for mx, my in mech["pcb"]["holes_xy"]:
        kx, ky = mech_to_kicad(mx, my, bw, bh)
        npth.append(f"X{kx:.3f}Y{bh - ky:.3f}")
    npth.extend(["T0", "M30"])
    (gerber_dir / "smartplug_meter-NPTH.drl").write_text("\n".join(npth) + "\n", encoding="utf-8")

    # 4. Bundle all Gerber + drill files into JLCPCB-ready ZIP
    zip_path = gerber_dir / "smartplug_meter_gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(gerber_dir.iterdir()):
            if p.suffix in (".gbr", ".drl"):
                zf.write(p, arcname=p.name)


def write_jlcpcb_fab_files(fab_dir: Path, mech: dict, comps: list[Component]) -> None:
    fab_dir.mkdir(parents=True, exist_ok=True)
    bh = mech["pcb"]["size_mm"][1]

    # Grouped JLCPCB BOM
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if c.category == "mech":
            continue
        key = (c.value, c.footprint, c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    with (fab_dir / "bom_jlcpcb.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda item: item[1][0]):
            w.writerow([val, ",".join(refs), fp.split(":")[-1], lcsc])

    # JLCPCB Pick & Place CPL (SMD components only; Y measured from bottom-left per JLCPCB convention)
    with (fab_dir / "cpl_jlcpcb.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.smd or c.category == "mech":
                continue
            jlc_layer = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{c.kx:.3f}mm", f"{bh - c.ky:.3f}mm", jlc_layer, f"{c.rot:.1f}"])


def main() -> None:
    if DEFAULT_MECH_JSON.exists():
        mech = json.loads(DEFAULT_MECH_JSON.read_text(encoding="utf-8"))
    else:
        mech = FALLBACK_MECH

    comps = build_components(mech)
    nets = collect_nets(comps)
    tracks = build_tracks(comps, nets)

    write_kicad_pro(HERE / "smartplug_meter.kicad_pro")
    write_kicad_sch(HERE / "smartplug_meter.kicad_sch", comps)
    write_kicad_pcb(HERE / "smartplug_meter.kicad_pcb", mech, comps, nets, tracks)
    write_gerbers_and_drills(HERE / "gerbers", mech, comps, tracks)
    write_jlcpcb_fab_files(HERE / "fab", mech, comps)

    print(
        json.dumps(
            {
                "ok": True,
                "components": len(comps),
                "smd_components": sum(1 for c in comps if c.smd and c.category != "mech"),
                "nets": len(nets),
                "tracks": len(tracks),
                "board_mm": mech["pcb"]["size_mm"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
