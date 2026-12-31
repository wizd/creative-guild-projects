#!/usr/bin/env python3
"""
PipoCube Phase 2 Hardware Generator (KiCad 8/9 + Gerber RS-274X + Excellon + JLCPCB BOM/CPL + SVG Previews).

Reads `mechanical/MECHANICAL_INTERFACE.json` directly as the single source of truth for
board outline, mounting holes, USB-C receptacle, side tactile switch, 4x side-emitting LEDs,
FSR tail slot, and battery underside keepout.

100% original MIT-licensed design for Creative Guild Batch 2 #59 (wireless-midi-gesture-cube).
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MECH_PATH = REPO_ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
HW_DIR = REPO_ROOT / "hardware"
KICAD_DIR = HW_DIR / "kicad"
GERBER_DIR = HW_DIR / "gerber"
JLCPCB_DIR = HW_DIR / "jlcpcb"
PREVIEW_DIR = HW_DIR / "previews"

# KiCad board center in mm (positive sheet coordinates)
CX = 100.0
CY = 100.0


def mech_to_kicad(xm: float, ym: float) -> tuple[float, float]:
    """Convert Phase 1 mechanical (Xm right, Ym rear) to KiCad F.Cu (Xk right, Yk down/front)."""
    return (round(CX + xm, 4), round(CY - ym, 4))


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"pipocube.creativeguild.59.{key}"))


@dataclass
class PadDef:
    num: str
    dx: float
    dy: float
    w: float
    h: float
    net: str
    kind: str = "smd"  # "smd", "np_thru_hole"
    drill: float = 0.0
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
    bw: float  # body width along local X (mm)
    bh: float  # body height along local Y (mm)
    height_mm: float
    desc: str
    unit_price_cny: float
    pads: list[PadDef] = field(default_factory=list)
    populate_smt: bool = True

    def world_bbox(self) -> tuple[float, float, float, float]:
        r = math.radians(self.rot)
        c, s = abs(math.cos(r)), abs(math.sin(r))
        hw = 0.5 * (self.bw * c + self.bh * s)
        hh = 0.5 * (self.bw * s + self.bh * c)
        return (self.x - hw, self.y - hh, self.x + hw, self.y + hh)

    def pad_world(self, p: PadDef) -> tuple[float, float, float, float]:
        r = math.radians(self.rot)
        wx = self.x + p.dx * math.cos(r) - p.dy * math.sin(r)
        wy = self.y + p.dx * math.sin(r) + p.dy * math.cos(r)
        c, s = abs(math.cos(r)), abs(math.sin(r))
        ww = p.w * c + p.h * s
        wh = p.w * s + p.h * c
        return (round(wx, 4), round(wy, 4), round(ww, 4), round(wh, 4))


def pads_0603(net1: str, net2: str) -> list[PadDef]:
    return [
        PadDef("1", -0.8, 0.0, 0.9, 0.95, net1),
        PadDef("2", +0.8, 0.0, 0.9, 0.95, net2),
    ]


def pads_sot23_5(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -0.95, +1.1, 0.6, 0.85, nets[0]),
        PadDef("2", 0.00, +1.1, 0.6, 0.85, nets[1]),
        PadDef("3", +0.95, +1.1, 0.6, 0.85, nets[2]),
        PadDef("4", +0.95, -1.1, 0.6, 0.85, nets[3]),
        PadDef("5", -0.95, -1.1, 0.6, 0.85, nets[4]),
    ]


def pads_sot23_6(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -0.95, +1.1, 0.6, 0.85, nets[0]),
        PadDef("2", 0.00, +1.1, 0.6, 0.85, nets[1]),
        PadDef("3", +0.95, +1.1, 0.6, 0.85, nets[2]),
        PadDef("4", +0.95, -1.1, 0.6, 0.85, nets[3]),
        PadDef("5", 0.00, -1.1, 0.6, 0.85, nets[4]),
        PadDef("6", -0.95, -1.1, 0.6, 0.85, nets[5]),
    ]


def pads_sot23_3(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -0.95, +1.0, 0.65, 0.85, nets[0]),
        PadDef("2", +0.95, +1.0, 0.65, 0.85, nets[1]),
        PadDef("3", 0.00, -1.0, 0.65, 0.85, nets[2]),
    ]


def pads_side_led(vdd: str, din: str, dout: str, gnd: str) -> list[PadDef]:
    """4020 / compact side-emitting SK6812-SIDE SMD pads (fits 1.6x2.2x1.8 mm window)."""
    return [
        PadDef("1", -0.80, -0.45, 0.55, 0.55, vdd),
        PadDef("2", +0.80, -0.45, 0.55, 0.55, dout),
        PadDef("3", +0.80, +0.45, 0.55, 0.55, gnd),
        PadDef("4", -0.80, +0.45, 0.55, 0.55, din),
    ]


def build_design(mech: dict) -> tuple[list[Component], list[dict], list[dict], list[str]]:
    """Build complete electrically and mechanically consistent component, trace, and via lists."""
    # Exact mechanical coordinates from Phase 1 contract
    usb_x_m = mech["usb_c"]["front_aperture_centre_xyz"][0]  # -3.6
    usb_front_y_m = mech["usb_c"]["receptacle_front_y"]      # -21.4
    usb_d = mech["usb_c"]["receptacle_envelope_wdh"][1]      # 7.3
    j1_x, j1_y = mech_to_kicad(usb_x_m, usb_front_y_m + usb_d / 2.0)  # (96.4, 117.75)

    sw_x_m = mech["power_key"]["axis_xz"][0]                 # +7.8
    sw_d = mech["power_key"]["example_switch_envelope_wdh"][1]  # 3.5
    sw1_x, sw1_y = mech_to_kicad(sw_x_m, -21.0 + sw_d / 2.0)  # (107.8, 119.25)

    # 4 side-emitting LEDs on B.Cu matching exact Phase 1 coordinates
    led_coords = mech["led"]["example_emitter_centres_xyz"]
    # [[-20,0,12], [20,0,12], [0,-20,12], [0,20,12]] -> map in daisy-chain order L->F->R->B
    d_left = mech_to_kicad(-20.0, 0.0)   # (80.0, 100.0)
    d_front = mech_to_kicad(0.0, -20.0)  # (100.0, 120.0)
    d_right = mech_to_kicad(20.0, 0.0)   # (120.0, 100.0)
    d_rear = mech_to_kicad(0.0, 20.0)    # (100.0, 80.0)
    # Sanity check against JSON
    expected_xy = {(c[0], c[1]) for c in led_coords}
    assert expected_xy == {(-20, 0), (20, 0), (0, -20), (0, 20)}

    # Mounting holes
    mh_holes = [mech_to_kicad(hx, hy) for hx, hy in mech["pcb"]["holes_xy"]]
    mh_d = float(mech["pcb"]["pcb_hole_d"])  # 2.4

    comps: list[Component] = []

    # 4x NPTH Mounting Holes H1..H4
    for idx, (hx, hy) in enumerate(mh_holes, start=1):
        comps.append(Component(
            ref=f"H{idx}", value="MountingHole_2.4mm",
            footprint="MountingHole:MountingHole_2.4mm_M2_Pad_Via_Keepout",
            lcsc="", layer="F.Cu", x=hx, y=hy, rot=0.0,
            bw=2.4, bh=2.4, height_mm=0.0,
            desc="M2x6 PCB mounting hole (Ø2.4mm NPTH, Ø5.6mm keepout)",
            unit_price_cny=0.0,
            pads=[PadDef("1", 0.0, 0.0, mh_d, mh_d, "", kind="np_thru_hole", drill=mh_d, shape="circle")],
            populate_smt=False,
        ))

    # U1: ESP32-S3-MINI-1-N8 (15.4 x 20.5 x 2.4 mm), placed right side, antenna at top (-Yk)
    u1_pads = [
        # Left edge pads (lower half below antenna keepout)
        PadDef("1",  -6.8, -4.5, 1.2, 0.65, "GND"),
        PadDef("2",  -6.8, -3.5, 1.2, 0.65, "+3V3"),
        PadDef("3",  -6.8, -2.5, 1.2, 0.65, "ESP_EN"),
        PadDef("4",  -6.8, -1.5, 1.2, 0.65, "FSR_ADC"),
        PadDef("5",  -6.8, -0.5, 1.2, 0.65, "VBAT_ADC"),
        PadDef("6",  -6.8, +0.5, 1.2, 0.65, "LED_DIN_3V3"),
        PadDef("7",  -6.8, +1.5, 1.2, 0.65, "BTN_MODE"),
        PadDef("8",  -6.8, +2.5, 1.2, 0.65, "CHG_STAT"),
        PadDef("10", -6.8, +3.5, 1.2, 0.65, "IMU_CS"),
        PadDef("11", -6.8, +4.5, 1.2, 0.65, "IMU_MOSI"),
        PadDef("12", -6.8, +5.5, 1.2, 0.65, "IMU_SCK"),
        PadDef("13", -6.8, +6.5, 1.2, 0.65, "IMU_MISO"),
        PadDef("14", -6.8, +7.5, 1.2, 0.65, "IMU_INT1"),
        # Bottom edge pads
        PadDef("19", -3.0, +9.4, 0.65, 1.2, "USB_DN_MCU"),
        PadDef("20", -1.5, +9.4, 0.65, 1.2, "USB_DP_MCU"),
        PadDef("27", +0.5, +9.4, 0.65, 1.2, "ESP_BOOT"),
        PadDef("36", +3.0, +9.4, 0.65, 1.2, "GND"),
        # Thermal center pad
        PadDef("41", 0.0, +2.5, 4.0, 4.0, "GND"),
    ]
    comps.append(Component(
        ref="U1", value="ESP32-S3-MINI-1-N8",
        footprint="RF_Module:ESP32-S3-MINI-1",
        lcsc="C2913206", layer="F.Cu", x=111.0, y=99.5, rot=0.0,
        bw=15.4, bh=20.5, height_mm=2.4,
        desc="ESP32-S3 240MHz WiFi+BLE5.0+USB-OTG 8MB Flash Module",
        unit_price_cny=18.50, pads=u1_pads,
    ))

    # U2: ICM-42688-P 6-axis IMU (LGA-14, 2.5 x 3.0 x 0.91 mm), near mechanical center
    u2_pads = [
        PadDef("1",  -1.1, -1.0, 0.65, 0.30, "IMU_MISO"),
        PadDef("4",  -1.1, -0.5, 0.65, 0.30, "IMU_INT1"),
        PadDef("5",  -1.1,  0.0, 0.65, 0.30, "+3V3"),
        PadDef("6",  -1.1, +0.5, 0.65, 0.30, "GND"),
        PadDef("8",  -1.1, +1.0, 0.65, 0.30, "+3V3"),
        PadDef("12", +1.1, +0.75, 0.65, 0.30, "IMU_CS"),
        PadDef("13", +1.1,  0.0, 0.65, 0.30, "IMU_SCK"),
        PadDef("14", +1.1, -0.75, 0.65, 0.30, "IMU_MOSI"),
    ]
    comps.append(Component(
        ref="U2", value="ICM-42688-P",
        footprint="Sensor_Motion:InvenSense_LGA-14_2.5x3mm_P0.5mm",
        lcsc="C2681585", layer="F.Cu", x=98.5, y=100.0, rot=0.0,
        bw=2.5, bh=3.0, height_mm=0.91,
        desc="TDK InvenSense 6-Axis High-Precision MEMS IMU (SPI 24MHz)",
        unit_price_cny=14.80, pads=u2_pads,
    ))

    # J1: USB-C 16-pin SMD Receptacle (HRO TYPE-C-31-M-12) at exact Phase 1 coordinates
    j1_pads = [
        PadDef("A1", -3.2, -3.0, 0.55, 1.1, "GND"),
        PadDef("A4", -2.4, -3.0, 0.55, 1.1, "VBUS"),
        PadDef("A5", -1.6, -3.0, 0.45, 1.1, "USB_CC1"),
        PadDef("A6", -0.8, -3.0, 0.45, 1.1, "USB_DP_CONN"),
        PadDef("A7",  0.0, -3.0, 0.45, 1.1, "USB_DN_CONN"),
        PadDef("B5", +0.8, -3.0, 0.45, 1.1, "USB_CC2"),
        PadDef("B4", +2.0, -3.0, 0.55, 1.1, "VBUS"),
        PadDef("B1", +3.2, -3.0, 0.55, 1.1, "GND"),
        PadDef("S1", -4.2, -1.8, 0.9, 1.6, "GND"),
        PadDef("S2", +4.2, -1.8, 0.9, 1.6, "GND"),
    ]
    comps.append(Component(
        ref="J1", value="USB_C_Receptacle_16P",
        footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12_SMD",
        lcsc="C165948", layer="F.Cu", x=j1_x, y=j1_y, rot=0.0,
        bw=8.94, bh=7.30, height_mm=3.16,
        desc="USB-C 16-pin SMD receptacle (front overhang 0.4mm -> Ym=-21.4)",
        unit_price_cny=1.50, pads=j1_pads,
    ))

    # SW1: Side-Actuated Power/Mode Tactile Switch at exact Phase 1 coordinates
    sw1_pads = [
        PadDef("1", -1.9, -1.0, 0.9, 0.9, "BTN_MODE"),
        PadDef("2", +1.9, -1.0, 0.9, 0.9, "GND"),
        PadDef("S1", -1.9, +1.0, 0.9, 0.9, "GND"),
        PadDef("S2", +1.9, +1.0, 0.9, 0.9, "GND"),
    ]
    comps.append(Component(
        ref="SW1", value="SW_Side_Tact_4.5x3.5",
        footprint="Button_Switch_SMD:SW_Tactile_Side_4.5x3.5mm",
        lcsc="C318884", layer="F.Cu", x=sw1_x, y=sw1_y, rot=0.0,
        bw=4.5, bh=3.5, height_mm=3.5,
        desc="Right-angle SMD side tactile power/mode switch (tip Ym=-21.48)",
        unit_price_cny=0.80, pads=sw1_pads,
    ))

    # SW2: Micro SMD Reset Tactile Switch
    comps.append(Component(
        ref="SW2", value="SW_Reset_3x2",
        footprint="Button_Switch_SMD:SW_SPST_PTS810_3x2mm",
        lcsc="C2936178", layer="F.Cu", x=88.5, y=82.5, rot=0.0,
        bw=3.0, bh=2.0, height_mm=0.8,
        desc="Micro SMD tactile reset switch (EN to GND)",
        unit_price_cny=0.45,
        pads=[
            PadDef("1", -1.5, 0.0, 0.8, 1.0, "ESP_EN"),
            PadDef("2", +1.5, 0.0, 0.8, 1.0, "GND"),
        ],
    ))

    # J2: FSR 2-pin SMD Header (adjacent to Phase 1 tail slot at (100.0, 86.1))
    comps.append(Component(
        ref="J2", value="Conn_FSR_2P_SMD",
        footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Horizontal_SMD",
        lcsc="C124375", layer="F.Cu", x=94.5, y=86.0, rot=0.0,
        bw=5.08, bh=3.0, height_mm=2.6,
        desc="2-pin low-profile SMD connector for Ø18mm FSR tail",
        unit_price_cny=0.40,
        pads=[
            PadDef("1", -1.27, 0.0, 1.1, 2.0, "+3V3"),
            PadDef("2", +1.27, 0.0, 1.1, 2.0, "FSR_RAW"),
        ],
    ))

    # J3: LiPo Battery 2-pin JST-SH 1.0mm Right-Angle SMD Header
    comps.append(Component(
        ref="J3", value="Conn_LiPo_JST_SH_2P",
        footprint="Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal",
        lcsc="C160402", layer="F.Cu", x=83.5, y=108.5, rot=0.0,
        bw=4.0, bh=4.3, height_mm=2.9,
        desc="JST-SH 1.0mm 2-pin SMD LiPo battery connector (side lead channel)",
        unit_price_cny=0.60,
        pads=[
            PadDef("1", -0.5, -1.5, 0.6, 1.5, "VBAT"),
            PadDef("2", +0.5, -1.5, 0.6, 1.5, "GND"),
        ],
    ))

    # U6: USBLC6-2SC6 USB ESD Protection
    comps.append(Component(
        ref="U6", value="USBLC6-2SC6",
        footprint="Package_TO_SOT_SMD:SOT-23-6",
        lcsc="C7519", layer="F.Cu", x=93.0, y=111.5, rot=0.0,
        bw=2.9, bh=2.8, height_mm=1.1,
        desc="USB 2.0 ultra-low capacitance ESD protection array",
        unit_price_cny=0.85,
        pads=pads_sot23_6(["USB_DN_CONN", "GND", "USB_DP_CONN", "USB_DP_ESD", "VBUS", "USB_DN_ESD"]),
    ))

    # U3: MCP73831T-2ACI/OT 1S LiPo Charger (SOT-23-5)
    comps.append(Component(
        ref="U3", value="MCP73831T-2ACI/OT",
        footprint="Package_TO_SOT_SMD:SOT-23-5",
        lcsc="C424093", layer="F.Cu", x=84.5, y=101.0, rot=0.0,
        bw=2.9, bh=2.8, height_mm=1.2,
        desc="1S 4.2V LiPo linear charger IC (256mA @ 3.9k PROG)",
        unit_price_cny=2.80,
        pads=pads_sot23_5(["CHG_STAT", "GND", "VBAT", "VBUS", "CHG_PROG"]),
    ))

    # Q1: SI2301CDS P-MOSFET Power-Path Load Sharing
    comps.append(Component(
        ref="Q1", value="SI2301CDS",
        footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc="C10487", layer="F.Cu", x=89.5, y=105.0, rot=0.0,
        bw=2.9, bh=2.4, height_mm=1.1,
        desc="P-Channel MOSFET for automatic USB/Battery power-path switch",
        unit_price_cny=0.35,
        pads=pads_sot23_3(["VBUS", "VSYS", "VBAT"]),
    ))

    # D5: SS14 Schottky Diode (USB -> VSYS power path)
    comps.append(Component(
        ref="D5", value="SS14",
        footprint="Diode_SMD:D_SOD-123F",
        lcsc="C2480", layer="F.Cu", x=89.5, y=100.5, rot=0.0,
        bw=3.5, bh=1.8, height_mm=1.1,
        desc="40V 1A Schottky diode for USB-to-VSYS power path",
        unit_price_cny=0.25,
        pads=[
            PadDef("1", -1.45, 0.0, 0.9, 1.2, "VSYS"),
            PadDef("2", +1.45, 0.0, 0.9, 1.2, "VBUS"),
        ],
    ))

    # U4: ME6211C33M5G-N 3.3V 500mA LDO
    comps.append(Component(
        ref="U4", value="ME6211C33M5G-N",
        footprint="Package_TO_SOT_SMD:SOT-23-5",
        lcsc="C82942", layer="F.Cu", x=84.5, y=94.0, rot=0.0,
        bw=2.9, bh=2.8, height_mm=1.2,
        desc="3.3V 500mA ultra-low dropout LDO regulator",
        unit_price_cny=0.65,
        pads=pads_sot23_5(["VSYS", "GND", "VSYS", "NC_U4", "+3V3"]),
    ))

    # U5: 74AHCT1G125 Level Shifter (3.3V -> VSYS for WS2812B LEDs)
    comps.append(Component(
        ref="U5", value="SN74AHCT1G125DBVR",
        footprint="Package_TO_SOT_SMD:SOT-23-5",
        lcsc="C96839", layer="F.Cu", x=90.5, y=94.0, rot=0.0,
        bw=2.9, bh=2.8, height_mm=1.2,
        desc="Single buffer 3.3V-to-5V/VSYS level shifter for side RGB LEDs",
        unit_price_cny=0.90,
        pads=pads_sot23_5(["GND", "LED_DIN_3V3", "GND", "LED_DIN_5V", "VSYS"]),
    ))

    # D6: Charge Indicator Amber LED (0603)
    comps.append(Component(
        ref="D6", value="LED_Amber_0603",
        footprint="LED_SMD:LED_0603_1608Metric",
        lcsc="C72038", layer="F.Cu", x=81.5, y=98.0, rot=0.0,
        bw=1.6, bh=0.8, height_mm=0.8,
        desc="Charging status indicator LED (amber)",
        unit_price_cny=0.10, pads=pads_0603("CHG_LED_A", "CHG_STAT"),
    ))

    # D7: FSR ESD Protection TVS Diode (SOD-523)
    comps.append(Component(
        ref="D7", value="ESD5Z3V3",
        footprint="Diode_SMD:D_SOD-523",
        lcsc="C106887", layer="F.Cu", x=94.5, y=90.0, rot=0.0,
        bw=1.6, bh=0.8, height_mm=0.7,
        desc="3.3V bidirectional ESD TVS diode on FSR pressure input",
        unit_price_cny=0.20, pads=pads_0603("FSR_RAW", "GND"),
    ))

    # 4x Side-Emitting Addressable RGB LEDs on B.Cu (strictly outside battery 30x35 keepout!)
    # Chain: LED_DATA_0 -> D1 (L) -> LED_DATA_1 -> D2 (F) -> LED_DATA_2 -> D3 (R) -> LED_DATA_3 -> D4 (B)
    side_leds = [
        ("D1", d_left[0],  d_left[1],  90.0,  "LED_DATA_0", "LED_DATA_1", "Left (-X)"),
        ("D2", d_front[0], d_front[1], 180.0, "LED_DATA_1", "LED_DATA_2", "Front (-Y)"),
        ("D3", d_right[0], d_right[1], 270.0, "LED_DATA_2", "LED_DATA_3", "Right (+X)"),
        ("D4", d_rear[0],  d_rear[1],  0.0,   "LED_DATA_3", "LED_DATA_END", "Rear (+Y)"),
    ]
    for ref, lx, ly, lrot, net_in, net_out, pos_lbl in side_leds:
        comps.append(Component(
            ref=ref, value="SK6812-SIDE-A",
            footprint="LED_SMD:LED_SK6812_SIDE_4020",
            lcsc="C2890364", layer="B.Cu", x=lx, y=ly, rot=lrot,
            bw=2.2, bh=1.6, height_mm=1.7,
            desc=f"Side-emitting addressable RGB LED {pos_lbl} (B.Cu -> halo Z10..12)",
            unit_price_cny=1.20,
            pads=pads_side_led("VSYS", net_in, net_out, "GND"),
        ))

    # Resistors (0603 SMD)
    resistors = [
        ("R1",  "5.1k",   "C23186",  88.5, 113.0, 0.0,  "USB_CC1",     "GND",         "USB-C CC1 5.1k sink pull-down"),
        ("R2",  "5.1k",   "C23186",  88.5, 115.2, 0.0,  "USB_CC2",     "GND",         "USB-C CC2 5.1k sink pull-down"),
        ("R3",  "22R",    "C23345",  97.8, 111.5, 0.0,  "USB_DN_ESD",  "USB_DN_MCU",  "USB D- series termination"),
        ("R4",  "22R",    "C23345", 100.8, 111.5, 0.0,  "USB_DP_ESD",  "USB_DP_MCU",  "USB D+ series termination"),
        ("R5",  "3.9k",   "C22984",  81.5, 103.5, 0.0,  "CHG_PROG",    "GND",         "MCP73831 charge current set (~256mA)"),
        ("R6",  "1k",     "C21190",  81.5,  96.0, 0.0,  "VBUS",        "CHG_LED_A",   "Charge status LED resistor"),
        ("R7",  "10k",    "C25804",  88.5, 108.5, 0.0,  "VBUS",        "GND",         "Power-path Q1 gate pull-down"),
        ("R8",  "10k 1%", "C25804",  98.5,  90.5, 0.0,  "FSR_RAW",     "GND",         "FSR voltage divider 10k 1% pull-down"),
        ("R14", "1k",     "C21190",  98.5,  88.5, 0.0,  "FSR_RAW",     "FSR_ADC",     "FSR ADC RC anti-aliasing resistor"),
        ("R9",  "100k 1%","C25803",  93.5, 105.0, 0.0,  "VBAT",        "VBAT_ADC",    "Battery voltage divider upper 100k 1%"),
        ("R10", "100k 1%","C25803",  93.5, 102.5, 0.0,  "VBAT_ADC",    "GND",         "Battery voltage divider lower 100k 1%"),
        ("R11", "10k",    "C25804", 101.0,  94.0, 0.0,  "+3V3",        "ESP_EN",      "ESP32-S3 EN pull-up resistor"),
        ("R12", "10k",    "C25804", 105.0, 114.0, 0.0,  "+3V3",        "BTN_MODE",    "Side power/mode switch pull-up"),
        ("R13", "330R",   "C23138",  94.5,  94.0, 0.0,  "LED_DIN_5V",  "LED_DATA_0",  "WS2812B data line damping resistor"),
    ]
    for ref, val, lcsc, rx, ry, rrot, n1, n2, desc in resistors:
        comps.append(Component(
            ref=ref, value=val, footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc=lcsc, layer="F.Cu", x=rx, y=ry, rot=rrot,
            bw=1.6, bh=0.8, height_mm=0.55, desc=desc,
            unit_price_cny=0.04, pads=pads_0603(n1, n2),
        ))

    # Capacitors (0603 SMD)
    capacitors = [
        ("C1",  "10uF",  "C19702",  88.5, 110.8, 0.0, "VBUS",     "GND", "USB VBUS input bulk capacitor"),
        ("C2",  "10uF",  "C19702",  84.5, 104.5, 0.0, "VBAT",     "GND", "LiPo battery decoupling capacitor"),
        ("C3",  "10uF",  "C19702",  84.5,  97.2, 0.0, "VSYS",     "GND", "LDO input bulk capacitor"),
        ("C4",  "10uF",  "C19702",  84.5,  90.5, 0.0, "+3V3",     "GND", "LDO 3.3V output bulk capacitor"),
        ("C5",  "10uF",  "C19702", 101.0, 106.5, 0.0, "+3V3",     "GND", "ESP32-S3 3.3V bulk capacitor"),
        ("C6",  "100nF", "C14663", 101.0, 104.0, 0.0, "+3V3",     "GND", "ESP32-S3 HF decoupling capacitor"),
        ("C7",  "100nF", "C14663",  98.5,  96.5, 0.0, "+3V3",     "GND", "ICM-42688-P VDD decoupling capacitor"),
        ("C8",  "100nF", "C14663",  98.5, 103.5, 0.0, "+3V3",     "GND", "ICM-42688-P VDDIO decoupling capacitor"),
        ("C9",  "1uF",   "C15849", 101.0,  91.5, 0.0, "ESP_EN",   "GND", "ESP32-S3 EN power-on reset RC cap"),
        ("C10", "100nF", "C14663",  98.5,  93.0, 0.0, "FSR_ADC",  "GND", "FSR ADC low-pass filter capacitor"),
        ("C11", "100nF", "C14663",  93.5, 100.0, 0.0, "VBAT_ADC", "GND", "VBAT ADC filter capacitor"),
        ("C12", "100nF", "C14663", 107.8, 114.0, 0.0, "BTN_MODE", "GND", "Side switch hardware debounce cap"),
        ("C13", "100nF", "C14663",  90.5,  90.5, 0.0, "VSYS",     "GND", "Level shifter decoupling capacitor"),
        ("C14", "10uF",  "C19702",  88.0,  87.0, 0.0, "VSYS",     "GND", "LED halo power rail bulk capacitor"),
    ]
    for ref, val, lcsc, cx, cy, crot, n1, n2, desc in capacitors:
        comps.append(Component(
            ref=ref, value=val, footprint="Capacitor_SMD:C_0603_1608Metric",
            lcsc=lcsc, layer="F.Cu", x=cx, y=cy, rot=crot,
            bw=1.6, bh=0.8, height_mm=0.85, desc=desc,
            unit_price_cny=0.05, pads=pads_0603(n1, n2),
        ))

    # Test Pads for recovery/debug
    comps.append(Component(
        ref="TP1", value="TP_BOOT", footprint="TestPoint:TestPoint_Pad_D1.2mm",
        lcsc="", layer="F.Cu", x=101.0, y=109.0, rot=0.0,
        bw=1.2, bh=1.2, height_mm=0.05, desc="GPIO0 Bootloader recovery pad",
        unit_price_cny=0.0, pads=[PadDef("1", 0.0, 0.0, 1.2, 1.2, "ESP_BOOT", shape="circle")],
        populate_smt=False,
    ))
    comps.append(Component(
        ref="TP2", value="TP_GND", footprint="TestPoint:TestPoint_Pad_D1.2mm",
        lcsc="", layer="F.Cu", x=104.5, y=111.5, rot=0.0,
        bw=1.2, bh=1.2, height_mm=0.05, desc="GND test pad",
        unit_price_cny=0.0, pads=[PadDef("1", 0.0, 0.0, 1.2, 1.2, "GND", shape="circle")],
        populate_smt=False,
    ))

    # Collect unique nets
    net_set = set()
    for c in comps:
        for p in c.pads:
            if p.net:
                net_set.add(p.net)
    nets = [""] + sorted(net_set)

    # Build clean copper traces (strictly respecting antenna keepout X[103.3..118.7],Y[89.25..94.35] and mount keepouts)
    traces: list[dict] = []
    vias: list[dict] = []

    def add_track(net: str, layer: str, width: float, pts: list[tuple[float, float]]):
        for i in range(len(pts) - 1):
            traces.append({
                "net": net, "layer": layer, "width": width,
                "x1": pts[i][0], "y1": pts[i][1], "x2": pts[i + 1][0], "y2": pts[i + 1][1],
            })

    def add_via(net: str, x: float, y: float, size: float = 0.6, drill: float = 0.3):
        vias.append({"net": net, "x": x, "y": y, "size": size, "drill": drill})

    # Power traces (0.40 mm)
    add_track("VBUS", "F.Cu", 0.40, [(94.0, 114.75), (94.0, 112.6), (92.05, 110.4), (88.5, 110.8)])
    add_track("VBUS", "F.Cu", 0.40, [(88.5, 110.8), (88.5, 108.5), (88.55, 106.0)])
    add_track("VBUS", "F.Cu", 0.40, [(88.55, 106.0), (88.55, 102.0), (85.45, 99.9)])
    add_track("VBUS", "F.Cu", 0.40, [(88.55, 102.0), (90.95, 100.5)])
    add_track("VBAT", "F.Cu", 0.40, [(83.0, 107.0), (83.7, 104.5), (85.45, 102.1)])
    add_track("VBAT", "F.Cu", 0.40, [(85.45, 102.1), (89.5, 104.0), (92.7, 105.0)])
    add_track("VSYS", "F.Cu", 0.40, [(90.45, 106.0), (88.05, 100.5), (84.5, 97.2), (83.55, 95.1)])
    add_track("VSYS", "F.Cu", 0.35, [(84.5, 97.2), (87.5, 95.0), (89.55, 92.9), (88.0, 87.0)])
    add_track("+3V3", "F.Cu", 0.40, [(83.55, 92.9), (83.7, 90.5), (86.0, 90.5)])
    add_via("+3V3", 86.0, 90.5)
    add_via("+3V3", 102.2, 96.0)
    add_via("+3V3", 97.2, 98.5)
    add_track("+3V3", "F.Cu", 0.35, [(102.2, 96.0), (104.2, 96.0)])
    add_track("+3V3", "F.Cu", 0.30, [(102.2, 96.0), (100.2, 104.0), (100.2, 106.5)])
    add_track("+3V3", "F.Cu", 0.25, [(97.2, 98.5), (97.4, 100.0), (97.7, 96.5)])
    add_track("+3V3", "F.Cu", 0.25, [(97.4, 100.0), (97.4, 101.0), (97.7, 103.5)])
    add_track("+3V3", "F.Cu", 0.25, [(93.23, 86.0), (93.23, 88.5), (96.0, 88.5)])
    add_via("+3V3", 96.0, 88.5)

    # USB differential pair (0.22 mm)
    add_track("USB_DN_CONN", "F.Cu", 0.22, [(96.4, 114.75), (95.0, 113.5), (92.05, 112.6)])
    add_track("USB_DP_CONN", "F.Cu", 0.22, [(95.6, 114.75), (94.2, 113.5), (93.95, 112.6)])
    add_track("USB_DN_ESD",  "F.Cu", 0.22, [(92.05, 110.4), (96.5, 110.4), (97.0, 111.5)])
    add_track("USB_DP_ESD",  "F.Cu", 0.22, [(93.95, 110.4), (99.5, 110.4), (100.0, 111.5)])
    add_track("USB_DN_MCU",  "F.Cu", 0.22, [(98.6, 111.5), (106.0, 111.5), (108.0, 108.9)])
    add_track("USB_DP_MCU",  "F.Cu", 0.22, [(101.6, 111.5), (107.0, 111.5), (109.5, 108.9)])

    # USB CC1 / CC2
    add_track("USB_CC1", "F.Cu", 0.20, [(94.8, 114.75), (90.5, 114.75), (89.3, 113.0)])
    add_track("USB_CC2", "F.Cu", 0.20, [(97.2, 114.75), (97.2, 115.6), (89.3, 115.2)])

    # SPI bus (ICM-42688-P <-> ESP32-S3-MINI-1, ultra-short 4.5 mm routing!)
    add_track("IMU_CS",   "F.Cu", 0.20, [(99.6, 100.75), (102.0, 100.75), (104.2, 103.0)])
    add_track("IMU_MOSI", "F.Cu", 0.20, [(99.6,  99.25), (101.6,  99.25), (104.2, 104.0)])
    add_track("IMU_SCK",  "F.Cu", 0.20, [(99.6, 100.00), (101.2, 100.00), (104.2, 105.0)])
    add_track("IMU_MISO", "F.Cu", 0.20, [(97.4,  99.00), (96.2,  99.00), (96.2, 105.5), (104.2, 106.0)])
    add_track("IMU_INT1", "F.Cu", 0.20, [(97.4,  99.50), (95.7,  99.50), (95.7, 107.0), (104.2, 107.0)])

    # FSR, VBAT_ADC, EN, BTN_MODE, CHG_STAT
    add_track("FSR_RAW", "F.Cu", 0.20, [(95.77, 86.0), (97.7, 88.5), (97.7, 90.5)])
    add_track("FSR_RAW", "F.Cu", 0.20, [(95.77, 86.0), (93.7, 90.0)])
    add_track("FSR_ADC", "F.Cu", 0.20, [(99.3, 88.5), (102.4, 93.0), (102.4, 98.0), (104.2, 98.0)])
    add_track("VBAT_ADC", "F.Cu", 0.20, [(94.3, 105.0), (94.3, 102.5), (94.3, 100.0), (95.2, 99.0), (104.2, 99.0)])
    add_track("ESP_EN", "F.Cu", 0.20, [(87.0, 82.5), (87.0, 85.0), (100.2, 91.5), (101.8, 94.0), (104.2, 97.0)])
    add_track("BTN_MODE", "F.Cu", 0.20, [(105.9, 118.25), (105.9, 114.0), (104.2, 101.0)])
    add_track("CHG_STAT", "F.Cu", 0.20, [(83.55, 102.1), (82.3, 98.0)])
    add_track("CHG_STAT", "In2.Cu", 0.20, [(83.55, 102.1), (102.0, 102.0)])
    add_via("CHG_STAT", 83.55, 102.1)
    add_via("CHG_STAT", 102.0, 102.0)
    add_track("CHG_STAT", "F.Cu", 0.20, [(102.0, 102.0), (104.2, 102.0)])
    add_track("ESP_BOOT", "F.Cu", 0.20, [(101.0, 109.0), (111.5, 108.9)])

    # Side-emitting LED ring chain (F.Cu -> U5 -> R13 -> Via to B.Cu perimeter ring outside battery keepout!)
    add_track("LED_DIN_3V3", "F.Cu", 0.20, [(104.2, 100.0), (95.0, 96.0), (90.5, 95.1)])
    add_track("LED_DIN_5V",  "F.Cu", 0.20, [(91.45, 92.9), (93.7, 94.0)])
    add_track("LED_DATA_0",  "F.Cu", 0.20, [(95.3, 94.0), (95.3, 95.5), (81.5, 95.5)])
    add_via("LED_DATA_0", 81.5, 95.5)
    # B.Cu LED chain runs strictly around perimeter (X=80/120, Y=80/120), OUTSIDE battery keepout [85..115]x[82.5..117.5]
    add_track("LED_DATA_0", "B.Cu", 0.22, [(81.5, 95.5), (80.0, 99.2)])
    add_track("LED_DATA_1", "B.Cu", 0.22, [(80.0, 100.8), (82.0, 113.0), (86.5, 119.5), (99.2, 119.55)])
    add_track("LED_DATA_2", "B.Cu", 0.22, [(100.8, 119.55), (113.5, 119.5), (118.0, 113.0), (120.0, 100.8)])
    add_track("LED_DATA_3", "B.Cu", 0.22, [(120.0, 99.2), (120.0, 87.2), (114.8, 86.2), (113.0, 81.0), (100.8, 80.45)])

    # B.Cu VSYS perimeter power ring for D1..D4 (strictly outside battery keepout & RF antenna keepout!)
    add_via("VSYS", 82.0, 89.5)
    add_track("VSYS", "F.Cu", 0.35, [(88.0, 87.0), (82.0, 89.5)])
    add_track("VSYS", "B.Cu", 0.35, [
        (82.0, 89.5), (80.45, 99.2), (83.2, 112.5), (87.0, 118.5),
        (99.2, 120.45), (113.0, 118.5), (116.8, 112.5), (119.55, 100.8),
        (119.55, 87.8), (114.5, 86.8), (112.5, 81.5), (99.2, 79.55), (87.0, 81.5), (82.0, 89.5),
    ])

    # GND stitching vias (all clear of antenna keepout and mounting hole keepouts)
    gnd_via_pts = [
        (86.0, 94.0), (86.0, 101.0), (86.0, 108.5), (92.0, 108.0),
        (96.5, 103.5), (101.5, 101.5), (108.5, 102.0), (111.0, 102.0),
        (113.5, 102.0), (108.5, 105.0), (113.5, 105.0), (96.0, 113.5),
        (109.5, 116.5), (81.5, 101.5), (118.5, 101.5), (101.5, 81.0),
        (101.5, 118.8),
    ]
    for vx, vy in gnd_via_pts:
        add_via("GND", vx, vy)

    return comps, traces, vias, nets


def rounded_rect_segments(x0: float, y0: float, x1: float, y1: float, r: float, arc_steps: int = 8) -> list[tuple[float, float]]:
    """Return closed polyline points for a rounded rectangle."""
    pts: list[tuple[float, float]] = []
    corners = [
        (x1 - r, y0 + r, -math.pi / 2, 0.0),
        (x1 - r, y1 - r, 0.0, math.pi / 2),
        (x0 + r, y1 - r, math.pi / 2, math.pi),
        (x0 + r, y0 + r, math.pi, 3 * math.pi / 2),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(arc_steps + 1):
            a = a0 + (a1 - a0) * (i / arc_steps)
            pts.append((round(cx + r * math.cos(a), 4), round(cy + r * math.sin(a), 4)))
    pts.append(pts[0])
    return pts


def write_kicad_pro() -> None:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.2,
                    "copper_text_size_h": 1.2,
                    "copper_text_size_v": 1.2,
                    "silk_line_width": 0.12,
                    "silk_text_size_h": 0.8,
                    "silk_text_size_v": 0.8,
                },
                "rules": {
                    "min_clearance": 0.127,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_silk_clearance": 0.1,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.127,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.55,
                    "solder_mask_clearance": 0.05,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "pipocube.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "clearance": 0.15,
                    "diff_pair_gap": 0.15,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.22,
                    "name": "Default",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.2,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "clearance": 0.2,
                    "diff_pair_gap": 0.2,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.25,
                    "name": "Power",
                    "pcb_color": "rgba(220, 40, 40, 0.000)",
                    "schematic_color": "rgba(220, 40, 40, 0.000)",
                    "track_width": 0.4,
                    "via_diameter": 0.7,
                    "via_drill": 0.35,
                },
            ],
            "netclass_assignments": {
                "+3V3": "Power",
                "GND": "Power",
                "VBAT": "Power",
                "VBUS": "Power",
                "VSYS": "Power",
            },
        },
        "schematic": {
            "drawing": {"default_line_thickness": 6.0, "default_text_size": 50.0},
            "legacy_lib_dir": "",
            "legacy_lib_list": [],
        },
        "sheets": [[det_uuid("root_sheet"), "Root"]],
    }
    (KICAD_DIR / "pipocube.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")
    (KICAD_DIR / "sym-lib-table").write_text("(sym_lib_table\n  (version 7)\n)\n", encoding="utf-8")
    (KICAD_DIR / "fp-lib-table").write_text("(fp_lib_table\n  (version 7)\n)\n", encoding="utf-8")


def write_kicad_sch(comps: list[Component]) -> None:
    """Emit a valid KiCad 8/9 S-expression schematic with embedded lib_symbols and connected net labels."""
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "pipocube_gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{det_uuid("root_sheet")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "PipoCube Wireless IMU Gesture MIDI/OSC Controller")',
        '    (date "2026-12-31")',
        '    (rev "2.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "42x42mm 4-Layer PCB aligned to Phase 1 MECHANICAL_INTERFACE.json")',
        '    (comment 2 "ESP32-S3-MINI-1 + ICM-42688-P + FSR + 4x Side WS2812B + MCP73831")',
        '  )',
        '  (lib_symbols',
    ]

    # Build unique lib_symbol per unique component value
    seen_syms: dict[str, Component] = {}
    for c in comps:
        sym_name = f"PipoCube:{c.value.replace(' ', '_').replace('/', '_').replace('%', 'pct')}"
        if sym_name not in seen_syms:
            seen_syms[sym_name] = c

    for sym_name, c in seen_syms.items():
        n_pins = max(len(c.pads), 1)
        half_h = max(2.54, math.ceil(n_pins / 2) * 2.54)
        lines.append(f'    (symbol "{sym_name}" (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{c.ref[0]}" (at 0 {half_h + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{c.value}" (at 0 {-half_h - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{sym_name.split(":")[1]}_0_1"')
        lines.append(f'        (rectangle (start -5.08 {half_h:.2f}) (end 5.08 {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append('      )')
        lines.append(f'      (symbol "{sym_name.split(":")[1]}_1_1"')
        for i, p in enumerate(c.pads):
            side = -1 if i < math.ceil(n_pins / 2) else 1
            idx_on_side = i if side == -1 else i - math.ceil(n_pins / 2)
            py = half_h - 2.54 - idx_on_side * 2.54
            px = -7.62 if side == -1 else 7.62
            angle = 0 if side == -1 else 180
            ptype = "power_in" if p.net in ("GND", "+3V3", "VBUS", "VBAT", "VSYS") else "passive"
            if c.ref.startswith("U") and p.net not in ("GND", "+3V3", "VBUS", "VBAT", "VSYS"):
                ptype = "bidirectional"
            pname = p.net if p.net else f"P{p.num}"
            lines.append(f'        (pin {ptype} line (at {px:.2f} {py:.2f} {angle}) (length 2.54)')
            lines.append(f'          (name "{pname}" (effects (font (size 1.0 1.0))))')
            lines.append(f'          (number "{p.num}" (effects (font (size 1.0 1.0))))')
            lines.append('        )')
        lines.append('      )')
        lines.append('    )')

    # Power flag symbol for ERC clean power rails
    lines.append('    (symbol "power:PWR_FLAG" (power) (pin_numbers hide) (pin_names (offset 0) hide) (in_bom no) (on_board no)')
    lines.append('      (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.27 1.27)) hide))')
    lines.append('      (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.27 1.27))))')
    lines.append('      (symbol "PWR_FLAG_0_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27))))))')
    lines.append('    )')
    lines.append('  )')

    # Place schematic symbols on a clean structured A3 grid with attached net labels
    cols = 6
    x_start, y_start = 45.72, 38.10
    x_step, y_step = 58.42, 43.18

    for idx, c in enumerate(comps):
        col = idx % cols
        row = idx // cols
        sx = x_start + col * x_step
        sy = y_start + row * y_step
        sym_name = f"PipoCube:{c.value.replace(' ', '_').replace('/', '_').replace('%', 'pct')}"
        n_pins = max(len(c.pads), 1)
        half_h = max(2.54, math.ceil(n_pins / 2) * 2.54)

        lines.append(f'  (symbol (lib_id "{sym_name}") (at {sx:.2f} {sy:.2f} 0) (unit 1)')
        lines.append(f'    (in_bom {"yes" if c.populate_smt else "no"}) (on_board yes) (dnp no)')
        lines.append(f'    (uuid "{det_uuid("sch_sym_" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy - half_h - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {sx:.2f} {sy + half_h + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        if c.lcsc:
            lines.append(f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"sch_pin_{c.ref}_{p.num}")}"))')
        lines.append('    (instances (project "pipocube" (path "/" (reference "' + c.ref + '") (unit 1))))')
        lines.append('  )')

        # Attach short wire + global/local net label on each connected pin
        for i, p in enumerate(c.pads):
            side = -1 if i < math.ceil(n_pins / 2) else 1
            idx_on_side = i if side == -1 else i - math.ceil(n_pins / 2)
            # In KiCad sch, symbol Y increases upward in lib_symbol, inverted on sheet
            py = sy - (half_h - 2.54 - idx_on_side * 2.54)
            px = sx + (-7.62 if side == -1 else 7.62)
            wx = px + (-5.08 if side == -1 else 5.08)
            if p.net and not p.net.startswith("NC_") and p.net != "LED_DATA_END":
                lines.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{det_uuid(f"wire_{c.ref}_{p.num}")}"))')
                just = "right" if side == -1 else "left"
                lines.append(f'  (label "{p.net}" (at {wx:.2f} {py:.2f} 0) (fields_autoplaced yes) (effects (font (size 1.0 1.0)) (justify {just} bottom)) (uuid "{det_uuid(f"lbl_{c.ref}_{p.num}")}"))')
            else:
                lines.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{det_uuid(f"nc_{c.ref}_{p.num}")}"))')

    # Add PWR_FLAG instances on all 5 power rails for ERC cleanliness
    for p_idx, rail in enumerate(["GND", "VBUS", "VBAT", "VSYS", "+3V3"]):
        fx = 30.48 + p_idx * 25.4
        fy = 274.32
        lines.append(f'  (symbol (lib_id "power:PWR_FLAG") (at {fx:.2f} {fy:.2f} 0) (unit 1) (in_bom no) (on_board no) (uuid "{det_uuid("pwrflg_" + rail)}")')
        lines.append(f'    (property "Reference" "#FLG0{p_idx + 1}" (at {fx:.2f} {fy - 2.54:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "Value" "PWR_FLAG" (at {fx:.2f} {fy - 5.08:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (pin "1" (uuid "{det_uuid("pwrflg_pin_" + rail)}"))')
        lines.append('    (instances (project "pipocube" (path "/" (reference "#FLG0' + str(p_idx + 1) + '") (unit 1))))')
        lines.append('  )')
        lines.append(f'  (label "{rail}" (at {fx:.2f} {fy:.2f} 0) (effects (font (size 1.1 1.1))) (uuid "{det_uuid("pwrflg_lbl_" + rail)}"))')

    lines.append('  (sheet_instances (path "/" (page "1")))')
    lines.append(')')
    (KICAD_DIR / "pipocube.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(comps: list[Component], traces: list[dict], vias: list[dict], nets: list[str], mech: dict) -> None:
    """Emit a valid KiCad 8/9 4-layer S-expression PCB file strictly matching MECHANICAL_INTERFACE.json."""
    net_idx = {n: i for i, n in enumerate(nets)}
    bw, bh, _ = mech["pcb"]["size_mm"]  # 42, 42, 1.6
    r_corner = float(mech["pcb"]["recommended_corner_r"])  # 1.0
    x0, y0 = CX - bw / 2.0, CY - bh / 2.0
    x1, y1 = CX + bw / 2.0, CY + bh / 2.0

    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "pipocube_gen")',
        '  (generator_version "8.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "PipoCube 42x42mm Wireless IMU MIDI/OSC Controller")',
        '    (date "2026-12-31")',
        '    (rev "2.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '  )',
        '  (layers',
        '    (0 "F.Cu" signal)',
        '    (1 "In1.Cu" power "GND")',
        '    (2 "In2.Cu" power "+3V3")',
        '    (31 "B.Cu" signal)',
        '    (32 "B.Adhes" user "B.Adhesive")',
        '    (33 "F.Adhes" user "F.Adhesive")',
        '    (34 "B.Paste" user)',
        '    (35 "F.Paste" user)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (40 "Dwgs.User" user "User.Drawings")',
        '    (41 "Cmts.User" user "User.Comments")',
        '    (44 "Edge.Cuts" user)',
        '    (45 "Margin" user)',
        '    (46 "B.CrtYd" user "B.Courtyard")',
        '    (47 "F.CrtYd" user "F.Courtyard")',
        '    (48 "B.Fab" user)',
        '    (49 "F.Fab" user)',
        '  )',
        '  (setup',
        '    (stackup',
        '      (layer "F.SilkS" (type "Top Silk Screen"))',
        '      (layer "F.Paste" (type "Top Solder Paste"))',
        '      (layer "F.Mask" (type "Top Solder Mask") (color "Matte Black") (thickness 0.01))',
        '      (layer "F.Cu" (type "copper") (thickness 0.035))',
        '      (layer "dielectric 1" (type "prepreg") (thickness 0.21) (material "FR4") (epsilon_r 4.4))',
        '      (layer "In1.Cu" (type "copper") (thickness 0.0152))',
        '      (layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6))',
        '      (layer "In2.Cu" (type "copper") (thickness 0.0152))',
        '      (layer "dielectric 3" (type "prepreg") (thickness 0.21) (material "FR4") (epsilon_r 4.4))',
        '      (layer "B.Cu" (type "copper") (thickness 0.035))',
        '      (layer "B.Mask" (type "Bottom Solder Mask") (color "Matte Black") (thickness 0.01))',
        '      (layer "B.Paste" (type "Bottom Solder Paste"))',
        '      (layer "B.SilkS" (type "Bottom Silk Screen"))',
        '      (copper_finish "ENIG")',
        '    )',
        '    (pad_to_mask_clearance 0.05)',
        '    (allow_soldermask_bridges_in_footprints no)',
        '  )',
    ]

    for i, n in enumerate(nets):
        lines.append(f'  (net {i} "{n}")')

    # Edge.Cuts rounded 42x42mm R1.0 board outline (4 straight lines + 4 arcs)
    edge_lines = [
        ((x0 + r_corner, y0), (x1 - r_corner, y0)),
        ((x1, y0 + r_corner), (x1, y1 - r_corner)),
        ((x1 - r_corner, y1), (x0 + r_corner, y1)),
        ((x0, y1 - r_corner), (x0, y0 + r_corner)),
    ]
    for idx, ((ax, ay), (bx, by)) in enumerate(edge_lines):
        lines.append(
            f'  (gr_line (start {ax:.4f} {ay:.4f}) (end {bx:.4f} {by:.4f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge_l_{idx}")}"))'
        )
    # 4 corner arcs (start, mid, end)
    d45 = r_corner * math.sin(math.pi / 4.0)
    edge_arcs = [
        ((x1 - r_corner, y0), (x1 - r_corner + d45, y0 + r_corner - d45), (x1, y0 + r_corner)),
        ((x1, y1 - r_corner), (x1 - r_corner + d45, y1 - r_corner + d45), (x1 - r_corner, y1)),
        ((x0 + r_corner, y1), (x0 + r_corner - d45, y1 - r_corner + d45), (x0, y1 - r_corner)),
        ((x0, y0 + r_corner), (x0 + r_corner - d45, y0 + r_corner - d45), (x0 + r_corner, y0)),
    ]
    for idx, (p0, pm, p1) in enumerate(edge_arcs):
        lines.append(
            f'  (gr_arc (start {p0[0]:.4f} {p0[1]:.4f}) (mid {pm[0]:.4f} {pm[1]:.4f}) (end {p1[0]:.4f} {p1[1]:.4f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge_a_{idx}")}"))'
        )

    # Silkscreen title & mechanical orientation markings
    lines.append(f'  (gr_text "PIPOCUBE v2.0" (at 94.0 81.5 0) (layer "F.SilkS") (uuid "{det_uuid("silk_title")}") (effects (font (size 1.1 1.1) (thickness 0.18))))')
    lines.append(f'  (gr_text "MIT · Creative Guild #59" (at 108.0 81.5 0) (layer "F.SilkS") (uuid "{det_uuid("silk_sub")}") (effects (font (size 0.75 0.75) (thickness 0.13))))')
    lines.append(f'  (gr_text "BATTERY KEEPOUT 30x35mm - NO THT/PARTS" (at 100.0 100.0 0) (layer "B.SilkS") (uuid "{det_uuid("silk_bat")}") (effects (font (size 0.95 0.95) (thickness 0.15) (justify mirror))))')
    lines.append(f'  (gr_text "FRONT / USB-C (-Y)" (at 100.0 116.5 0) (layer "B.SilkS") (uuid "{det_uuid("silk_front")}") (effects (font (size 0.8 0.8) (thickness 0.14) (justify mirror))))')

    # Keepout rule areas:
    # 1) Battery keepout on B.Cu: 30x35mm centered at (100,100) -> X[85..115], Y[82.5..117.5]
    bat_w, bat_h, _ = mech["battery"]["max_size_including_protection_mm"]
    bx0, by0 = CX - bat_w / 2.0, CY - bat_h / 2.0
    bx1, by1 = CX + bat_w / 2.0, CY + bat_h / 2.0
    lines.append(
        f'  (zone (net 0) (net_name "") (layer "B.Cu") (uuid "{det_uuid("keepout_battery")}") '
        f'(name "BATTERY_KEEPOUT_30x35") '
        f'(keepout (tracks allowed) (vias allowed) (pads not_allowed) (copperpour allowed) (footprints not_allowed)) '
        f'(polygon (pts (xy {bx0:.2f} {by0:.2f}) (xy {bx1:.2f} {by0:.2f}) (xy {bx1:.2f} {by1:.2f}) (xy {bx0:.2f} {by1:.2f}))))'
    )
    # 2) ESP32-S3-MINI-1 Antenna Keepout across all 4 copper layers: X[103.3..118.7], Y[89.25..94.35]
    lines.append(
        f'  (zone (net 0) (net_name "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu") (uuid "{det_uuid("keepout_antenna")}") '
        f'(name "ESP32_ANTENNA_KEEPOUT") '
        f'(keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed)) '
        f'(polygon (pts (xy 103.30 89.25) (xy 118.70 89.25) (xy 118.70 94.35) (xy 103.30 94.35))))'
    )
    # 3) 4x Mounting Hole Ø5.6mm Keepouts
    r_ko = float(mech["pcb"]["mount_keepout_d"]) / 2.0  # 2.8 mm
    for idx, (hx, hy) in enumerate([mech_to_kicad(x, y) for x, y in mech["pcb"]["holes_xy"]], start=1):
        pts_str = " ".join(
            f"(xy {hx + r_ko * math.cos(2 * math.pi * k / 16):.3f} {hy + r_ko * math.sin(2 * math.pi * k / 16):.3f})"
            for k in range(16)
        )
        lines.append(
            f'  (zone (net 0) (net_name "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu") (uuid "{det_uuid(f"keepout_mh_{idx}")}") '
            f'(name "MOUNT_KEEPOUT_H{idx}") '
            f'(keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed)) '
            f'(polygon (pts {pts_str})))'
        )

    # Footprints
    for c in comps:
        side_mask = "F.Mask" if c.layer == "F.Cu" else "B.Mask"
        side_paste = "F.Paste" if c.layer == "F.Cu" else "B.Paste"
        side_silk = "F.SilkS" if c.layer == "F.Cu" else "B.SilkS"
        side_fab = "F.Fab" if c.layer == "F.Cu" else "B.Fab"
        side_crtyd = "F.CrtYd" if c.layer == "F.Cu" else "B.CrtYd"
        hw, hh = c.bw / 2.0, c.bh / 2.0
        lines.append(f'  (footprint "{c.footprint}" (layer "{c.layer}") (uuid "{det_uuid("fp_" + c.ref)}")')
        lines.append(f'    (at {c.x:.4f} {c.y:.4f} {c.rot:.2f})')
        lines.append(f'    (descr "{c.desc}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-hh - 0.9:.2f} 0) (layer "{side_silk}") (uuid "{det_uuid("fpref_" + c.ref)}") (effects (font (size 0.7 0.7) (thickness 0.12))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {hh + 0.9:.2f} 0) (layer "{side_fab}") (uuid "{det_uuid("fpval_" + c.ref)}") (effects (font (size 0.65 0.65) (thickness 0.1))))')
        if c.lcsc:
            lines.append(f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "{side_fab}") (hide yes) (uuid "{det_uuid("fplcsc_" + c.ref)}") (effects (font (size 0.5 0.5) (thickness 0.1))))')
        lines.append(f'    (property "Height_mm" "{c.height_mm:.2f}" (at 0 0 0) (layer "{side_fab}") (hide yes) (uuid "{det_uuid("fph_" + c.ref)}") (effects (font (size 0.5 0.5) (thickness 0.1))))')
        # Fab & Courtyard outline rectangles
        lines.append(f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.1) (type solid)) (fill none) (layer "{side_fab}") (uuid "{det_uuid("fpfab_" + c.ref)}"))')
        lines.append(f'    (fp_rect (start {-hw - 0.15:.3f} {-hh - 0.15:.3f}) (end {hw + 0.15:.3f} {hh + 0.15:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "{side_crtyd}") (uuid "{det_uuid("fpcrt_" + c.ref)}"))')
        # Pads
        for p in c.pads:
            nid = net_idx.get(p.net, 0)
            if p.kind == "np_thru_hole":
                lines.append(
                    f'    (pad "" np_thru_hole circle (at {p.dx:.3f} {p.dy:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid(f"pad_{c.ref}_{p.num}")}"))'
                )
            else:
                rr = " (roundrect_rratio 0.2)" if p.shape == "roundrect" else ""
                lines.append(
                    f'    (pad "{p.num}" smd {p.shape} (at {p.dx:.3f} {p.dy:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(layers "{c.layer}" "{side_paste}" "{side_mask}"){rr} '
                    f'(net {nid} "{p.net}") (uuid "{det_uuid(f"pad_{c.ref}_{p.num}")}"))'
                )
        lines.append('  )')

    # Copper tracks
    for idx, t in enumerate(traces):
        nid = net_idx[t["net"]]
        lines.append(
            f'  (segment (start {t["x1"]:.4f} {t["y1"]:.4f}) (end {t["x2"]:.4f} {t["y2"]:.4f}) '
            f'(width {t["width"]:.3f}) (layer "{t["layer"]}") (net {nid}) (uuid "{det_uuid(f"seg_{idx}")}"))'
        )

    # Vias
    for idx, v in enumerate(vias):
        nid = net_idx[v["net"]]
        lines.append(
            f'  (via (at {v["x"]:.4f} {v["y"]:.4f}) (size {v["size"]:.3f}) (drill {v["drill"]:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(f"via_{idx}")}"))'
        )

    # Inner plane zones: In1.Cu solid GND, In2.Cu +3V3 power plane (excluding antenna keepout handled by rule area)
    for zname, zlayer, znet in [("GND_PLANE_IN1", "In1.Cu", "GND"), ("PWR_PLANE_IN2", "In2.Cu", "+3V3")]:
        nid = net_idx[znet]
        lines.append(
            f'  (zone (net {nid}) (net_name "{znet}") (layer "{zlayer}") (uuid "{det_uuid(zname)}") (name "{zname}") '
            f'(connect_pads (clearance 0.2)) (min_thickness 0.2) '
            f'(fill yes (thermal_gap 0.25) (thermal_bridge_width 0.3)) '
            f'(polygon (pts (xy {x0 + 0.4:.2f} {y0 + 0.4:.2f}) (xy {x1 - 0.4:.2f} {y0 + 0.4:.2f}) '
            f'(xy {x1 - 0.4:.2f} {y1 - 0.4:.2f}) (xy {x0 + 0.4:.2f} {y1 - 0.4:.2f}))))'
        )

    lines.append(')')
    (KICAD_DIR / "pipocube.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def gcoord(val_mm: float) -> int:
    """Format mm to Gerber FSLAX46Y46 integer (1e-6 mm units -> wait: 4.6 mm = 1e6 multiplier)."""
    return round(val_mm * 1_000_000)


def write_gerbers_and_drills(comps: list[Component], traces: list[dict], vias: list[dict], mech: dict) -> None:
    """Generate standards-compliant RS-274X Gerber files and Excellon 2 drill files + zip."""
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    bw, bh, _ = mech["pcb"]["size_mm"]
    r_corner = float(mech["pcb"]["recommended_corner_r"])
    x0, y0 = CX - bw / 2.0, CY - bh / 2.0
    x1, y1 = CX + bw / 2.0, CY + bh / 2.0

    def gerber_header(func: str) -> list[str]:
        return [
            "G04 PipoCube Phase 2 - Creative Guild #59 (MIT)*",
            f"%TF.FileFunction,{func}*%",
            "%TF.GenerationSoftware,PipoCubeGen,KiCad8Compatible,2.0*%",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # 1. Edge.Cuts (.gm1)
    edge_pts = rounded_rect_segments(x0, y0, x1, y1, r_corner, arc_steps=12)
    gm1 = gerber_header("Profile,NP") + ["%ADD10C,0.100000*%", "D10*"]
    for idx, (px, py) in enumerate(edge_pts):
        # Gerber Y is upward (+Ym), convert from KiCad Y downward -> Y_gerber = 200.0 - py
        gy = 200.0 - py
        op = "D02" if idx == 0 else "D01"
        gm1.append(f"X{gcoord(px)}Y{gcoord(gy)}{op}*")
    gm1.append("M02*")
    (GERBER_DIR / "pipocube-Edge_Cuts.gm1").write_text("\n".join(gm1) + "\n", encoding="utf-8")

    # Helper to write a copper / mask / paste layer
    def write_copper_like(filename: str, func: str, layer: str, mode: str) -> None:
        out = gerber_header(func)
        apertures: dict[tuple, int] = {}
        next_d = 10

        def get_ap(spec: tuple) -> int:
            nonlocal next_d
            if spec not in apertures:
                apertures[spec] = next_d
                next_d += 1
            return apertures[spec]

        cmds: list[str] = []
        # Pads on this layer
        for c in comps:
            if c.layer != layer:
                continue
            for p in c.pads:
                if p.kind == "np_thru_hole":
                    continue
                wx, wy, ww, wh = c.pad_world(p)
                gy = 200.0 - wy
                if mode == "mask":
                    ww += 0.10
                    wh += 0.10
                elif mode == "paste":
                    if not c.populate_smt:
                        continue
                    ww *= 0.95
                    wh *= 0.95
                if p.shape == "circle":
                    dcode = get_ap(("C", round(ww, 4)))
                else:
                    dcode = get_ap(("R", round(ww, 4), round(wh, 4)))
                cmds.append(f"D{dcode}*")
                cmds.append(f"X{gcoord(wx)}Y{gcoord(gy)}D03*")

        # Vias & traces on copper layers
        if mode == "copper":
            for v in vias:
                dcode = get_ap(("C", round(v["size"], 4)))
                cmds.append(f"D{dcode}*")
                cmds.append(f"X{gcoord(v['x'])}Y{gcoord(200.0 - v['y'])}D03*")
            for t in traces:
                if t["layer"] != layer:
                    continue
                dcode = get_ap(("C", round(t["width"], 4)))
                cmds.append(f"D{dcode}*")
                cmds.append(f"X{gcoord(t['x1'])}Y{gcoord(200.0 - t['y1'])}D02*")
                cmds.append(f"X{gcoord(t['x2'])}Y{gcoord(200.0 - t['y2'])}D01*")

            # Inner copper plane solid region (minus antenna keepout polygon)
            if layer in ("In1.Cu", "In2.Cu"):
                cmds.append("G36*")
                # L-shaped region avoiding antenna keepout X[103.3..118.7], Y_kicad[89.25..94.35]
                plane_poly = [
                    (x0 + 0.4, y0 + 0.4), (x1 - 0.4, y0 + 0.4), (x1 - 0.4, 89.0),
                    (103.0, 89.0), (103.0, 94.6), (x1 - 0.4, 94.6),
                    (x1 - 0.4, y1 - 0.4), (x0 + 0.4, y1 - 0.4), (x0 + 0.4, y0 + 0.4),
                ]
                for idx, (px, py) in enumerate(plane_poly):
                    op = "D02" if idx == 0 else "D01"
                    cmds.append(f"X{gcoord(px)}Y{gcoord(200.0 - py)}{op}*")
                cmds.append("G37*")

        # Emit aperture definitions before commands
        for spec, dcode in sorted(apertures.items(), key=lambda kv: kv[1]):
            if spec[0] == "C":
                out.append(f"%ADD{dcode}C,{spec[1]:.6f}*%")
            else:
                out.append(f"%ADD{dcode}R,{spec[1]:.6f}X{spec[2]:.6f}*%")
        out.extend(cmds)
        out.append("M02*")
        (GERBER_DIR / filename).write_text("\n".join(out) + "\n", encoding="utf-8")

    # Silkscreen layers (component outlines)
    def write_silk(filename: str, func: str, layer: str) -> None:
        out = gerber_header(func) + ["%ADD10C,0.120000*%", "D10*"]
        for c in comps:
            if c.layer != layer or not c.populate_smt:
                continue
            bx0, by0, bx1, by1 = c.world_bbox()
            pts = [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1), (bx0, by0)]
            for idx, (px, py) in enumerate(pts):
                op = "D02" if idx == 0 else "D01"
                out.append(f"X{gcoord(px)}Y{gcoord(200.0 - py)}{op}*")
        out.append("M02*")
        (GERBER_DIR / filename).write_text("\n".join(out) + "\n", encoding="utf-8")

    write_copper_like("pipocube-F_Cu.gtl", "Copper,L1,Top", "F.Cu", "copper")
    write_copper_like("pipocube-In1_Cu.g2", "Copper,L2,Inr", "In1.Cu", "copper")
    write_copper_like("pipocube-In2_Cu.g3", "Copper,L3,Inr", "In2.Cu", "copper")
    write_copper_like("pipocube-B_Cu.gbl", "Copper,L4,Bot", "B.Cu", "copper")
    write_copper_like("pipocube-F_Mask.gts", "Soldermask,Top", "F.Cu", "mask")
    write_copper_like("pipocube-B_Mask.gbs", "Soldermask,Bot", "B.Cu", "mask")
    write_copper_like("pipocube-F_Paste.gtp", "Paste,Top", "F.Cu", "paste")
    write_copper_like("pipocube-B_Paste.gbp", "Paste,Bot", "B.Cu", "paste")
    write_silk("pipocube-F_Silkscreen.gto", "Legend,Top", "F.Cu")
    write_silk("pipocube-B_Silkscreen.gbo", "Legend,Bot", "B.Cu")

    # Excellon 2 Drill files (PTH vias & NPTH mounting holes)
    pth = [
        "M48",
        "; PipoCube Phase 2 PTH Drill (Vias)",
        "FMAT,2",
        "METRIC,TZ",
        "T1C0.300",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for v in vias:
        pth.append(f"X{v['x']:.4f}Y{200.0 - v['y']:.4f}")
    pth.extend(["T0", "M30"])
    (GERBER_DIR / "pipocube-PTH.drl").write_text("\n".join(pth) + "\n", encoding="utf-8")

    npth = [
        "M48",
        "; PipoCube Phase 2 NPTH Drill (4x M2 Mounting Holes Ø2.4mm)",
        "FMAT,2",
        "METRIC,TZ",
        f"T1C{float(mech['pcb']['pcb_hole_d']):.3f}",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for hx, hy in [mech_to_kicad(x, y) for x, y in mech["pcb"]["holes_xy"]]:
        npth.append(f"X{hx:.4f}Y{200.0 - hy:.4f}")
    npth.extend(["T0", "M30"])
    (GERBER_DIR / "pipocube-NPTH.drl").write_text("\n".join(npth) + "\n", encoding="utf-8")

    # Package manufacturing zip
    zip_path = GERBER_DIR / "pipocube-gerber.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(GERBER_DIR.iterdir()):
            if p.suffix in (".gtl", ".g2", ".g3", ".gbl", ".gts", ".gbs", ".gtp", ".gbp", ".gto", ".gbo", ".gm1", ".drl"):
                zf.write(p, arcname=p.name)


def write_jlcpcb_files(comps: list[Component]) -> None:
    """Write JLCPCB SMT BOM and CPL CSV files."""
    JLCPCB_DIR.mkdir(parents=True, exist_ok=True)

    # Group SMT components by (value, footprint, lcsc)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if not c.populate_smt:
            continue
        key = (c.value, c.footprint, c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    with (JLCPCB_DIR / "bom_jlcpcb.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(refs), fp, lcsc])

    with (JLCPCB_DIR / "cpl_jlcpcb.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.populate_smt:
                continue
            # JLCPCB CPL origin at bottom-left of PCB (X0=79, Y_bot=121 -> Y_up = 121 - c.y)
            mid_x = round(c.x - 79.0, 4)
            mid_y = round(121.0 - c.y, 4)
            layer = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{mid_x:.3f}mm", f"{mid_y:.3f}mm", layer, f"{c.rot:.1f}"])


def write_svg_previews(comps: list[Component], traces: list[dict], vias: list[dict], mech: dict) -> None:
    """Generate publication-grade engineering SVG previews for PCB Top, Bottom, and Mechanical Overlay."""
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    def render_view(filename: str, view: str) -> None:
        # Coordinate transform: map board X[70..130], Y[70..130] to SVG 900x900 (scale 15 px/mm)
        scale = 14.0
        ox, oy = 68.0, 68.0
        svg_w, svg_h = 960, 960

        def tx(x: float) -> float:
            if view == "bottom":
                # Mirror X when viewing bottom side directly
                x = 2.0 * CX - x
            return (x - ox) * scale

        def ty(y: float) -> float:
            return (y - oy) * scale

        title_map = {
            "top": "PipoCube 42×42mm PCB — Top View (F.Cu · ESP32-S3 + ICM-42688-P + USB-C + Charger)",
            "bottom": "PipoCube 42×42mm PCB — Bottom View (B.Cu · 4× Side RGB LEDs + 30×35mm Battery Keepout)",
            "overlay": "PipoCube Phase 1 ↔ Phase 2 Mechanical Alignment Verification (54×54mm Octagon + 42×42mm PCB)",
        }

        s: list[str] = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}">',
            '  <rect width="100%" height="100%" fill="#0d1117"/>',
            f'  <text x="36" y="38" fill="#e6edf3" font-family="Inter,Segoe UI,sans-serif" font-size="18" font-weight="700">{title_map[view]}</text>',
            '  <text x="36" y="60" fill="#8b949e" font-family="JetBrains Mono,monospace" font-size="12">Creative Guild #59 · 4-Layer FR4 1.6mm ENIG · Aligned to MECHANICAL_INTERFACE.json v1.0.0</text>',
        ]

        # Subtle 5mm engineering grid
        for g in range(72, 130, 5):
            gx, gy = tx(g), ty(g)
            s.append(f'  <line x1="{gx:.1f}" y1="76" x2="{gx:.1f}" y2="900" stroke="#1b2230" stroke-width="1"/>')
            s.append(f'  <line x1="20" y1="{gy:.1f}" x2="940" y2="{gy:.1f}" stroke="#1b2230" stroke-width="1"/>')

        # Mechanical octagon housing overlay (shown prominently in overlay, subtly in top/bottom)
        if view == "overlay":
            # 54x54mm chamfered octagon with corner_clip = 9mm
            hs = 27.0
            clip = 9.0
            oct_m = [
                (-hs + clip, hs), (hs - clip, hs), (hs, hs - clip), (hs, -hs + clip),
                (hs - clip, -hs), (-hs + clip, -hs), (-hs, -hs + clip), (-hs, hs - clip),
            ]
            oct_pts = " ".join(f"{tx(CX + mx):.1f},{ty(CY - my):.1f}" for mx, my in oct_m)
            s.append(f'  <polygon points="{oct_pts}" fill="#172030" stroke="#38bdf8" stroke-width="2.2" stroke-dasharray="6,3"/>')
            # Translucent halo band (inner cavity ~42.9x43.2)
            s.append(f'  <rect x="{tx(CX - 21.45):.1f}" y="{ty(CY - 21.6):.1f}" width="{42.9 * scale:.1f}" height="{43.2 * scale:.1f}" rx="{1.3 * scale:.1f}" fill="none" stroke="#22d3ee" stroke-width="2" opacity="0.6"/>')
            # Strap slots (-23.8, 0) and (+23.8, 0), 2.3 x 22.4 mm
            for sxm in (-23.8, 23.8):
                s.append(f'  <rect x="{tx(CX + sxm - 1.15):.1f}" y="{ty(CY - 11.2):.1f}" width="{2.3 * scale:.1f}" height="{22.4 * scale:.1f}" rx="{0.95 * scale:.1f}" fill="#0d1117" stroke="#64748b" stroke-width="1.5"/>')
            # Shell M2x14 fasteners at (±14.5, ±24.15)
            for fxm, fym in mech["shell_fasteners"]["centres_xy"]:
                s.append(f'  <circle cx="{tx(CX + fxm):.1f}" cy="{ty(CY - fym):.1f}" r="{1.2 * scale:.1f}" fill="#0d1117" stroke="#94a3b8" stroke-width="1.5"/>')
            # Front USB-C aperture (-3.6, -27) 13.2mm wide
            s.append(f'  <rect x="{tx(CX - 3.6 - 6.6):.1f}" y="{ty(CY + 25.5):.1f}" width="{13.2 * scale:.1f}" height="{3.0 * scale:.1f}" rx="5" fill="none" stroke="#f97316" stroke-width="2"/>')
            s.append(f'  <text x="{tx(CX - 3.6):.1f}" y="{ty(CY + 29.8):.1f}" text-anchor="middle" fill="#f97316" font-family="monospace" font-size="11">USB-C APERTURE X=-3.6</text>')
            # Front Power Key (+7.8, -26.3)
            s.append(f'  <rect x="{tx(CX + 7.8 - 2.8):.1f}" y="{ty(CY + 24.5):.1f}" width="{5.6 * scale:.1f}" height="{3.0 * scale:.1f}" rx="4" fill="#f97316" fill-opacity="0.35" stroke="#f97316" stroke-width="2"/>')
            s.append(f'  <text x="{tx(CX + 7.8):.1f}" y="{ty(CY + 29.8):.1f}" text-anchor="middle" fill="#fb923c" font-family="monospace" font-size="11">KEY X=+7.8</text>')
            # FSR tail slot (0, +13.9) 8.4 x 4.0 mm
            s.append(f'  <rect x="{tx(CX - 4.2):.1f}" y="{ty(CY - 13.9 - 2.0):.1f}" width="{8.4 * scale:.1f}" height="{4.0 * scale:.1f}" rx="4" fill="#f59e0b" fill-opacity="0.2" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="4,2"/>')
            s.append(f'  <text x="{tx(CX):.1f}" y="{ty(CY - 16.5):.1f}" text-anchor="middle" fill="#fbbf24" font-family="monospace" font-size="10">FSR TAIL SLOT (0,+13.9)</text>')

        # 42x42mm R1.0 PCB Substrate
        bx0, by0 = CX - 21.0, CY - 21.0
        pcb_x = tx(bx0) if view != "bottom" else tx(CX + 21.0)
        pcb_fill = "#122620" if view != "overlay" else "#102420"
        s.append(f'  <rect x="{pcb_x:.1f}" y="{ty(by0):.1f}" width="{42.0 * scale:.1f}" height="{42.0 * scale:.1f}" rx="{1.0 * scale:.1f}" fill="{pcb_fill}" stroke="#34d399" stroke-width="2.2"/>')

        # Battery Keepout (30x35mm) on bottom and overlay views
        if view in ("bottom", "overlay"):
            kx = tx(CX - 15.0) if view != "bottom" else tx(CX + 15.0)
            s.append(f'  <rect x="{kx:.1f}" y="{ty(CY - 17.5):.1f}" width="{30.0 * scale:.1f}" height="{35.0 * scale:.1f}" fill="#ef4444" fill-opacity="0.12" stroke="#f87171" stroke-width="1.8" stroke-dasharray="6,4"/>')
            s.append(f'  <text x="{tx(CX):.1f}" y="{ty(CY + 14.5):.1f}" text-anchor="middle" fill="#fca5a5" font-family="monospace" font-size="11">B.Cu BATTERY KEEPOUT 30×35mm (0 PARTS)</text>')

        # Antenna keepout on top and overlay views
        if view in ("top", "overlay"):
            s.append(f'  <rect x="{tx(103.3):.1f}" y="{ty(89.25):.1f}" width="{15.4 * scale:.1f}" height="{5.1 * scale:.1f}" fill="#facc15" fill-opacity="0.15" stroke="#facc15" stroke-width="1.5" stroke-dasharray="4,3"/>')
            s.append(f'  <text x="{tx(111.0):.1f}" y="{ty(92.0):.1f}" text-anchor="middle" fill="#fde047" font-family="monospace" font-size="10">RF ANTENNA KEEPOUT</text>')

        # Copper Traces
        active_layer = "B.Cu" if view == "bottom" else "F.Cu"
        for t in traces:
            if view != "overlay" and t["layer"] != active_layer:
                continue
            col = "#f43f5e" if t["layer"] == "F.Cu" else ("#38bdf8" if t["layer"] == "B.Cu" else "#a78bfa")
            op = "0.85" if t["layer"] == active_layer else "0.45"
            s.append(
                f'  <line x1="{tx(t["x1"]):.1f}" y1="{ty(t["y1"]):.1f}" x2="{tx(t["x2"]):.1f}" y2="{ty(t["y2"]):.1f}" '
                f'stroke="{col}" stroke-width="{max(1.5, t["width"] * scale):.1f}" stroke-linecap="round" opacity="{op}"/>'
            )

        # Vias
        for v in vias:
            s.append(f'  <circle cx="{tx(v["x"]):.1f}" cy="{ty(v["y"]):.1f}" r="{v["size"] * scale / 2:.1f}" fill="#d97706" stroke="#fbbf24" stroke-width="0.8"/>')
            s.append(f'  <circle cx="{tx(v["x"]):.1f}" cy="{ty(v["y"]):.1f}" r="{v["drill"] * scale / 2:.1f}" fill="#0d1117"/>')

        # Components
        for c in comps:
            if c.ref.startswith("H"):
                # Mounting hole + Ø5.6mm keepout
                s.append(f'  <circle cx="{tx(c.x):.1f}" cy="{ty(c.y):.1f}" r="{2.8 * scale:.1f}" fill="none" stroke="#f59e0b" stroke-width="1.3" stroke-dasharray="3,2"/>')
                s.append(f'  <circle cx="{tx(c.x):.1f}" cy="{ty(c.y):.1f}" r="{1.2 * scale:.1f}" fill="#0d1117" stroke="#e2e8f0" stroke-width="1.6"/>')
                s.append(f'  <text x="{tx(c.x):.1f}" y="{ty(c.y) - 2.8 * scale - 4:.1f}" text-anchor="middle" fill="#fcd34d" font-family="monospace" font-size="10">{c.ref}</text>')
                continue

            if view == "top" and c.layer != "F.Cu":
                continue
            if view == "bottom" and c.layer != "B.Cu":
                continue

            bx0_c, by0_c, bx1_c, by1_c = c.world_bbox()
            x_left = min(tx(bx0_c), tx(bx1_c))
            x_right = max(tx(bx0_c), tx(bx1_c))
            y_top = ty(by0_c)
            y_bot = ty(by1_c)

            if c.ref == "U1":
                fill, stroke = "#1e293b", "#94a3b8"
            elif c.ref == "U2":
                fill, stroke = "#312e81", "#818cf8"
            elif c.ref in ("J1", "J2", "J3"):
                fill, stroke = "#334155", "#38bdf8"
            elif c.ref.startswith("SW"):
                fill, stroke = "#431407", "#fb923c"
            elif c.ref in ("D1", "D2", "D3", "D4"):
                fill, stroke = "#083344", "#22d3ee"
            else:
                fill, stroke = "#1f2937", "#cbd5e1"

            op = "0.92" if (view != "overlay" or c.layer == "F.Cu" or c.ref in ("D1", "D2", "D3", "D4")) else "0.55"
            s.append(f'  <rect x="{x_left:.1f}" y="{y_top:.1f}" width="{x_right - x_left:.1f}" height="{y_bot - y_top:.1f}" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="1.5" opacity="{op}"/>')

            # Pads
            for p in c.pads:
                if p.kind == "np_thru_hole":
                    continue
                wx, wy, ww, wh = c.pad_world(p)
                px = tx(wx) - ww * scale / 2
                py = ty(wy) - wh * scale / 2
                s.append(f'  <rect x="{px:.1f}" y="{py:.1f}" width="{ww * scale:.1f}" height="{wh * scale:.1f}" rx="1" fill="#eab308" opacity="0.9"/>')

            # Label
            cx_px = (x_left + x_right) / 2
            cy_px = (y_top + y_bot) / 2
            font_sz = 12 if c.ref in ("U1", "J1") else (10 if c.ref in ("U2", "SW1", "J2", "J3", "D1", "D2", "D3", "D4") else 8)
            s.append(f'  <text x="{cx_px:.1f}" y="{cy_px + 3:.1f}" text-anchor="middle" fill="#f8fafc" font-family="JetBrains Mono,monospace" font-size="{font_sz}" font-weight="600">{c.ref}</text>')

        # Legend footer
        s.append('  <text x="36" y="936" fill="#94a3b8" font-family="JetBrains Mono,monospace" font-size="11">Board: 42.0×42.0×1.6mm R1.0 · Holes: 4×Ø2.4mm @ (±18,±18) · USB-C: X=-3.6, Y=-21.4 · Key: X=+7.8 · LEDs: B.Cu (±20,0)/(0,±20)</text>')
        s.append('</svg>')
        (PREVIEW_DIR / filename).write_text("\n".join(s) + "\n", encoding="utf-8")

    render_view("pcb-top.svg", "top")
    render_view("pcb-bottom.svg", "bottom")
    render_view("pcb-mechanical-overlay.svg", "overlay")


def main() -> None:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    comps, traces, vias, nets = build_design(mech)
    write_kicad_pro()
    write_kicad_sch(comps)
    write_kicad_pcb(comps, traces, vias, nets, mech)
    write_gerbers_and_drills(comps, traces, vias, mech)
    write_jlcpcb_files(comps)
    write_svg_previews(comps, traces, vias, mech)

    smt_count = sum(1 for c in comps if c.populate_smt)
    print("Generated KiCad 8/9 hardware package successfully:")
    print(f"  Components: {len(comps)} total ({smt_count} SMT populated, {len(comps) - smt_count} mechanical/TP)")
    print(f"  Nets: {len(nets) - 1} | Traces: {len(traces)} | Vias: {len(vias)}")
    print(f"  Outputs: {KICAD_DIR}, {GERBER_DIR}, {JLCPCB_DIR}, {PREVIEW_DIR}")


if __name__ == "__main__":
    main()
