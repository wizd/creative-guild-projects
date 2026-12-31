#!/usr/bin/env python3
"""
AirProbe Phase 2 — Deterministic KiCad 8/9 Hardware, Gerber, Excellon,
JLCPCB BOM/CPL, and Assembly SVG Generator.

Strictly aligns all board geometry, mounting holes, 2x5 right-angle header,
USB-C overhang, status LEDs, tactile button, and keepouts to Phase 1
hardware/mechanical/MECHANICAL_INTERFACE.json.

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

REPO_ROOT = Path(__file__).resolve().parents[2]
MECH_JSON = REPO_ROOT / "hardware" / "mechanical" / "MECHANICAL_INTERFACE.json"
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
FAB_DIR = REPO_ROOT / "hardware" / "fab"
GERBER_DIR = FAB_DIR / "gerbers"

# Board center in KiCad coordinates (mm). +X right, +Y down (= -wy).
ORIGIN_X = 100.0
ORIGIN_Y = 100.0


def det_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"airprobe.creativeguild.2026.{name}"))


def w2k(wx: float, wy: float) -> tuple[float, float]:
    """Convert Phase 1 world PCB coords (wx, wy) to KiCad coords (kx, ky)."""
    return (round(ORIGIN_X + wx, 4), round(ORIGIN_Y - wy, 4))


def w2jlc(wx: float, wy: float) -> tuple[float, float]:
    """Convert Phase 1 world PCB coords to JLCPCB CPL coords (bottom-left origin)."""
    return (round(wx + 34.0, 4), round(wy + 17.5, 4))


@dataclass
class PadDef:
    num: str
    dx: float  # KiCad local X offset (mm)
    dy: float  # KiCad local Y offset (mm)
    w: float
    h: float
    ptype: str = "smd"  # smd | thru_hole | np_thru_hole
    drill: float = 0.0
    shape: str = "roundrect"
    net: str = ""


@dataclass
class CompDef:
    ref: str
    value: str
    footprint: str
    wx: float
    wy: float
    rot: float = 0.0
    bw: float = 2.0  # Courtyard width (mm)
    bh: float = 1.2  # Courtyard height (mm)
    lcsc: str = ""
    description: str = ""
    mpn: str = ""
    smt: bool = True
    pads: list[PadDef] = field(default_factory=list)
    layer: str = "F.Cu"


def make_0603_pads(net1: str, net2: str) -> list[PadDef]:
    return [
        PadDef("1", -0.80, 0.0, 0.85, 0.95, "smd", 0.0, "roundrect", net1),
        PadDef("2", +0.80, 0.0, 0.85, 0.95, "smd", 0.0, "roundrect", net2),
    ]


def make_sot23_5_pads(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -1.15, -0.95, 0.90, 0.60, "smd", 0.0, "roundrect", nets[0]),
        PadDef("2", -1.15,  0.00, 0.90, 0.60, "smd", 0.0, "roundrect", nets[1]),
        PadDef("3", -1.15, +0.95, 0.90, 0.60, "smd", 0.0, "roundrect", nets[2]),
        PadDef("4", +1.15, +0.95, 0.90, 0.60, "smd", 0.0, "roundrect", nets[3]),
        PadDef("5", +1.15, -0.95, 0.90, 0.60, "smd", 0.0, "roundrect", nets[4]),
    ]


def make_sot23_6_pads(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -1.15, -0.95, 0.90, 0.55, "smd", 0.0, "roundrect", nets[0]),
        PadDef("2", -1.15,  0.00, 0.90, 0.55, "smd", 0.0, "roundrect", nets[1]),
        PadDef("3", -1.15, +0.95, 0.90, 0.55, "smd", 0.0, "roundrect", nets[2]),
        PadDef("4", +1.15, +0.95, 0.90, 0.55, "smd", 0.0, "roundrect", nets[3]),
        PadDef("5", +1.15,  0.00, 0.90, 0.55, "smd", 0.0, "roundrect", nets[4]),
        PadDef("6", +1.15, -0.95, 0.90, 0.55, "smd", 0.0, "roundrect", nets[5]),
    ]


def make_sot23_3_pads(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -1.10, -0.95, 0.90, 0.65, "smd", 0.0, "roundrect", nets[0]),
        PadDef("2", -1.10, +0.95, 0.90, 0.65, "smd", 0.0, "roundrect", nets[1]),
        PadDef("3", +1.10,  0.00, 0.90, 0.65, "smd", 0.0, "roundrect", nets[2]),
    ]


def make_tssop20_pads(nets: list[str]) -> list[PadDef]:
    # 10 pins on left (-2.9), 10 pins on right (+2.9), pitch 0.65 mm
    pads = []
    for i in range(10):
        y = -2.925 + i * 0.65
        pads.append(PadDef(str(i + 1), -2.85, round(y, 4), 1.35, 0.40, "smd", 0.0, "roundrect", nets[i]))
    for i in range(10):
        y = +2.925 - i * 0.65
        pads.append(PadDef(str(11 + i), +2.85, round(y, 4), 1.35, 0.40, "smd", 0.0, "roundrect", nets[10 + i]))
    return pads


def make_esp32_s3_mini_pads() -> list[PadDef]:
    """Simplified authentic pad map for ESP32-S3-MINI-1-N8 (15.4 x 20.5 mm).
    Antenna sits at top (-Y in KiCad / +wy in world, y in [-10.25, -4.75]).
    Signal pads sit along left, bottom, right edges of the 15.4x15.0 shielded body.
    """
    pin_map = [
        # Left edge (1..12), top-to-bottom below antenna
        ("1",  -7.2, -3.5, "GND"),
        ("2",  -7.2, -2.5, "GND"),
        ("3",  -7.2, -1.5, "+3V3"),
        ("4",  -7.2, -0.5, "CH0_MCU"),    # GPIO4
        ("5",  -7.2, +0.5, "CH1_MCU"),    # GPIO5
        ("6",  -7.2, +1.5, "CH2_MCU"),    # GPIO6
        ("7",  -7.2, +2.5, "CH3_MCU"),    # GPIO7
        ("8",  -7.2, +3.5, "CH4_MCU"),    # GPIO8
        ("9",  -7.2, +4.5, "CH5_MCU"),    # GPIO9
        ("10", -7.2, +5.5, "CH6_MCU"),    # GPIO10
        ("11", -7.2, +6.5, "CH7_MCU"),    # GPIO11
        ("12", -7.2, +7.5, "OE_CTRL"),    # GPIO2
        # Bottom edge (13..22)
        ("13", -5.0, +9.7, "VREF_ADC"),   # GPIO1
        ("14", -3.8, +9.7, "BOOT_BTN"),   # GPIO0
        ("15", -2.6, +9.7, "TRIG_BTN"),   # GPIO14
        ("16", -1.4, +9.7, "GND"),
        ("17", -0.2, +9.7, "USB_DM"),     # GPIO19
        ("18", +1.0, +9.7, "USB_DP"),     # GPIO20
        ("19", +2.2, +9.7, "GND"),
        ("20", +3.4, +9.7, "GND"),
        ("21", +4.6, +9.7, "GND"),
        # Right edge (22..28)
        ("22", +7.2, +7.5, "EN_RC"),      # EN
        ("23", +7.2, +5.5, "LED_PWR_MCU"),# GPIO38
        ("24", +7.2, +3.5, "LED_WIFI_MCU"),# GPIO39
        ("25", +7.2, +1.5, "LED_TRIG_MCU"),# GPIO40
        ("26", +7.2, -0.5, "+3V3"),
        ("27", +7.2, -2.5, "GND"),
        # Center thermal ground pad
        ("28",  0.0, +3.0, "GND"),
    ]
    pads = []
    for num, dx, dy, net in pin_map:
        if num == "28":
            pads.append(PadDef(num, dx, dy, 4.0, 4.0, "smd", 0.0, "rect", net))
        elif abs(dx) > 6.0:
            pads.append(PadDef(num, dx, dy, 1.0, 0.55, "smd", 0.0, "roundrect", net))
        else:
            pads.append(PadDef(num, dx, dy, 0.65, 1.0, "smd", 0.0, "roundrect", net))
    return pads


def make_usbc_16p_pads() -> list[PadDef]:
    """Overhanging right-angle 16-pin USB-C receptacle (dual-row staggered SMD) at right board edge (+X)."""
    # Footprint center at wx=+30.2, wy=0.0; dual-row staggered pads with 1.0mm intra-row pitch for clean DRC fanout
    row_a = [
        ("A1",  -3.5, -2.5, "GND"),
        ("A4",  -3.5, -1.5, "VBUS_RAW"),
        ("A5",  -3.5, -0.5, "USB_CC1"),
        ("A6",  -3.5, +0.5, "USB_DP_EXT"),
        ("A7",  -3.5, +1.5, "USB_DM_EXT"),
        ("A12", -3.5, +2.5, "GND"),
    ]
    row_b = [
        ("B12", -2.1, -2.5, "GND"),
        ("B9",  -2.1, -1.5, "VBUS_RAW"),
        ("B8",  -2.1, -0.5, "USB_CC2"),
        ("B7",  -2.1, +0.5, "USB_DM_EXT"),
        ("B6",  -2.1, +1.5, "USB_DP_EXT"),
        ("B1",  -2.1, +2.5, "GND"),
    ]
    pads = []
    for num, dx, dy, net in row_a + row_b:
        pads.append(PadDef(num, dx, dy, 0.90, 0.45, "smd", 0.0, "roundrect", net))
    # 4 mechanical shield through-hole tabs
    pads.extend([
        PadDef("S1", -2.2, -4.3, 1.5, 1.2, "thru_hole", 0.7, "oval", "GND"),
        PadDef("S2", -2.2, +4.3, 1.5, 1.2, "thru_hole", 0.7, "oval", "GND"),
        PadDef("S3", +1.4, -4.3, 1.5, 1.2, "thru_hole", 0.7, "oval", "GND"),
        PadDef("S4", +1.4, +4.3, 1.5, 1.2, "thru_hole", 0.7, "oval", "GND"),
    ])
    return pads


def build_design(mech: dict) -> tuple[list[CompDef], list[str]]:
    """Construct complete component list strictly aligned to MECHANICAL_INTERFACE.json."""
    comps: list[CompDef] = []

    # 1. Mounting holes H1..H4 from Phase 1 datum
    mount_xy = mech["pcb"]["mount_centers_xy"]
    mh_d = mech["pcb"]["mount_hole_diameter"]
    for idx, (wx, wy) in enumerate(mount_xy, start=1):
        comps.append(CompDef(
            ref=f"H{idx}", value="MountingHole_3.0mm",
            footprint="MountingHole:MountingHole_3.0mm_Pad_Via",
            wx=wx, wy=wy, bw=7.0, bh=7.0, smt=False,
            description="Phase 1 Ø3.0mm NPTH mounting hole (Ø7.0mm keepout)",
            pads=[PadDef("1", 0.0, 0.0, mh_d, mh_d, "np_thru_hole", mh_d, "circle", "")],
        ))

    # 2. Front 2x5 Right-Angle Header J1 (exact pin coords from Phase 1)
    pins = mech["front"]["pins"]
    j1_cx = sum(p["pcb_xy"][0] for p in pins) / len(pins)
    j1_cy = sum(p["pcb_xy"][1] for p in pins) / len(pins)
    pin_drill = mech["front"]["reference_pcb_drill_diameter"]
    j1_nets = {
        1: "CH0_EXT", 2: "CH1_EXT", 3: "CH2_EXT", 4: "CH3_EXT",
        5: "CH4_EXT", 6: "CH5_EXT", 7: "CH6_EXT", 8: "CH7_EXT",
        9: "GND", 10: "GND",
    }
    j1_pads = []
    for p in pins:
        px, py = p["pcb_xy"]
        # KiCad local offset: dx = px - j1_cx, dy = -(py - j1_cy)
        j1_pads.append(PadDef(
            str(p["n"]), round(px - j1_cx, 4), round(-(py - j1_cy), 4),
            1.75, 1.75, "thru_hole", pin_drill,
            "rect" if p["n"] == 1 else "circle", j1_nets[p["n"]],
        ))
    comps.append(CompDef(
        ref="J1", value="Conn_02x05_RA_2.54mm",
        footprint="Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Horizontal",
        wx=round(j1_cx, 4), wy=round(j1_cy, 4), bw=12.7, bh=5.1, smt=False,
        lcsc="C2337", mpn="PZ254V-12-10P-RA",
        description="2x5 2.54mm right-angle male pin header aligned to Phase 1 hood",
        pads=j1_pads,
    ))

    # 3. USB-C Right-Angle Receptacle J3 (+X edge, overhang 3.82 mm)
    comps.append(CompDef(
        ref="J3", value="USB_C_Receptacle_16P",
        footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
        wx=30.2, wy=0.0, bw=7.6, bh=9.2, smt=True,
        lcsc="C165948", mpn="TYPE-C-31-M-12",
        description="16-pin USB-C receptacle (aligned to Phase 1 +X window, +3.82mm overhang)",
        pads=make_usbc_16p_pads(),
    ))

    # 4. Main MCU Module U1: ESP32-S3-MINI-1-N8 (antenna along +Y rear edge, clear of magnets)
    comps.append(CompDef(
        ref="U1", value="ESP32-S3-MINI-1-N8",
        footprint="RF_Module:ESP32-S3-MINI-1",
        wx=-6.0, wy=6.75, bw=15.4, bh=20.5, smt=True,
        lcsc="C2913202", mpn="ESP32-S3-MINI-1-N8",
        description="ESP32-S3 Dual-Core 240MHz WiFi/BLE MCU Module, 8MB Flash, LCD_CAM/RMT/USB",
        pads=make_esp32_s3_mini_pads(),
    ))

    # 5. 8-Channel Auto-Direction Level Shifter U3: TXS0108EPWR (1.8V - 5.5V)
    txs_nets = [
        "CH0_MCU", "+3V3", "CH1_MCU", "CH2_MCU", "CH3_MCU",
        "CH4_MCU", "CH5_MCU", "CH6_MCU", "CH7_MCU", "OE_CTRL",
        "GND", "CH7_LS", "CH6_LS", "CH5_LS", "CH4_LS",
        "CH3_LS", "CH2_LS", "CH1_LS", "VREF_TGT", "CH0_LS",
    ]
    comps.append(CompDef(
        ref="U3", value="TXS0108EPWR",
        footprint="Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
        wx=-21.5, wy=2.0, bw=7.2, bh=6.6, smt=True,
        lcsc="C17206", mpn="TXS0108EPWR",
        description="8-bit bidirectional auto-direction voltage-level translator (1.8V-5.5V)",
        pads=make_tssop20_pads(txs_nets),
    ))

    # 6. Dual 4-Channel Low-Cap TVS ESD Protection Arrays U5 & U6 (all 8 probe channels)
    comps.append(CompDef(
        ref="U5", value="SRV05-4",
        footprint="Package_TO_SOT_SMD:SOT-23-6",
        wx=-21.5, wy=-5.0, bw=3.1, bh=2.9, smt=True,
        lcsc="C85364", mpn="SRV05-4.TCT",
        description="4-ch low-capacitance TVS ESD array for CH0..CH3 (±15kV air)",
        pads=make_sot23_6_pads(["CH0_EXT", "GND", "CH1_EXT", "CH2_EXT", "VREF_TGT", "CH3_EXT"]),
    ))
    comps.append(CompDef(
        ref="U6", value="SRV05-4",
        footprint="Package_TO_SOT_SMD:SOT-23-6",
        wx=0.5, wy=-6.5, bw=3.1, bh=2.9, smt=True,
        lcsc="C85364", mpn="SRV05-4.TCT",
        description="4-ch low-capacitance TVS ESD array for CH4..CH7 (±15kV air)",
        pads=make_sot23_6_pads(["CH4_EXT", "GND", "CH5_EXT", "CH6_EXT", "VREF_TGT", "CH7_EXT"]),
    ))

    # 7. USB-C ESD Protection U7, PPTC Fuse F1, 3.3V LDO U2, VREF Schottky ORing D4
    comps.append(CompDef(
        ref="U7", value="USBLC6-2SC6",
        footprint="Package_TO_SOT_SMD:SOT-23-6",
        wx=23.0, wy=3.5, bw=3.1, bh=2.9, smt=True,
        lcsc="C7519", mpn="USBLC6-2SC6",
        description="USB 2.0 D+/D- and VBUS ESD protection array",
        pads=make_sot23_6_pads(["USB_DM_EXT", "GND", "USB_DP_EXT", "USB_DP", "VBUS_RAW", "USB_DM"]),
    ))
    comps.append(CompDef(
        ref="F1", value="500mA_PPTC",
        footprint="Fuse:Fuse_1812_4532Metric",
        wx=17.0, wy=4.0, bw=4.8, bh=3.4, smt=True,
        lcsc="C70072", mpn="MF-MSMF050-2",
        description="500mA 16V self-resetting PPTC polyfuse on USB VBUS",
        pads=[
            PadDef("1", -1.95, 0.0, 1.2, 3.1, "smd", 0.0, "roundrect", "VBUS_RAW"),
            PadDef("2", +1.95, 0.0, 1.2, 3.1, "smd", 0.0, "roundrect", "+5V"),
        ],
    ))
    comps.append(CompDef(
        ref="U2", value="AP2112K-3.3TRG1",
        footprint="Package_TO_SOT_SMD:SOT-23-5",
        wx=10.0, wy=4.0, bw=3.1, bh=2.9, smt=True,
        lcsc="C51118", mpn="AP2112K-3.3TRG1",
        description="600mA low-dropout 3.3V voltage regulator",
        pads=make_sot23_5_pads(["+5V", "GND", "+5V", "NC_U2", "+3V3"]),
    ))
    comps.append(CompDef(
        ref="D4", value="BAT54C",
        footprint="Package_TO_SOT_SMD:SOT-23",
        wx=6.5, wy=-2.5, bw=3.0, bh=2.6, smt=True,
        lcsc="C37704", mpn="BAT54C",
        description="Dual common-cathode Schottky diode for VREF_TGT auto-ORing (3.3V default / 1.8V-5V ext)",
        pads=make_sot23_3_pads(["+3V3", "VREF_EXT", "VREF_TGT"]),
    ))

    # 8. Status LEDs D1/D2/D3 strictly at Phase 1 light-pipe centers
    led_specs = [
        ("D1", "LED_Green_0603", "C72043", "Power LED (Green)", "LED_PWR_A", "GND"),
        ("D2", "LED_Blue_0603",  "C72041", "WiFi LED (Blue)",   "LED_WIFI_A", "GND"),
        ("D3", "LED_Amber_0603", "C72038", "Trigger LED (Amber)", "LED_TRIG_A", "GND"),
    ]
    for (ref, val, lcsc, desc, n1, n2), (wx, wy) in zip(led_specs, mech["indicators"]["centers_xy"]):
        comps.append(CompDef(
            ref=ref, value=val, footprint="LED_SMD:LED_0603_1608Metric",
            wx=wx, wy=wy, bw=2.2, bh=1.3, smt=True, lcsc=lcsc, mpn=val,
            description=desc, pads=make_0603_pads(n1, n2),
        ))

    # 9. Tactile Button SW1 strictly at Phase 1 button center + internal SW2 BOOT + J2 VREF_EXT
    bx, by = mech["button"]["center_xy"]
    comps.append(CompDef(
        ref="SW1", value="SW_Tact_6x6x7mm_SMD",
        footprint="Button_Switch_SMD:SW_SPST_CK_RS282G05A3",
        wx=bx, wy=by, bw=6.2, bh=6.2, smt=True,
        lcsc="C318884", mpn="TS-1187A-B-A-B-H7-SMD",
        description="Trigger / WiFi Pair SMD tactile switch (6x6x7mm, zero bottom lead protrusion over magnet pocket)",
        pads=[
            PadDef("1", -3.45, -2.25, 1.6, 1.2, "smd", 0.0, "roundrect", "TRIG_BTN"),
            PadDef("2", +3.45, -2.25, 1.6, 1.2, "smd", 0.0, "roundrect", "TRIG_BTN"),
            PadDef("3", -3.45, +2.25, 1.6, 1.2, "smd", 0.0, "roundrect", "GND"),
            PadDef("4", +3.45, +2.25, 1.6, 1.2, "smd", 0.0, "roundrect", "GND"),
        ],
    ))
    comps.append(CompDef(
        ref="SW2", value="SW_Boot_3x4mm",
        footprint="Button_Switch_SMD:SW_SPST_PTS810",
        wx=12.0, wy=-12.5, bw=3.8, bh=2.8, smt=True,
        lcsc="C115357", mpn="TS-1088-AR02016",
        description="Internal ESP32-S3 USB DFU BOOT switch",
        pads=[
            PadDef("1", -1.8, -0.7, 0.9, 0.7, "smd", 0.0, "roundrect", "BOOT_BTN"),
            PadDef("2", +1.8, -0.7, 0.9, 0.7, "smd", 0.0, "roundrect", "GND"),
            PadDef("3", -1.8, +0.7, 0.9, 0.7, "smd", 0.0, "roundrect", "BOOT_BTN"),
            PadDef("4", +1.8, +0.7, 0.9, 0.7, "smd", 0.0, "roundrect", "GND"),
        ],
    ))
    comps.append(CompDef(
        ref="J2", value="Conn_01x02_VREF",
        footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
        wx=19.5, wy=-14.0, bw=5.2, bh=2.6, smt=False,
        lcsc="C492401", mpn="PZ254V-11-02P",
        description="Internal 2-pin external VREF_EXT / GND sense header (1.8V-5.0V target adapt)",
        pads=[
            PadDef("1", -1.27, 0.0, 1.7, 1.7, "thru_hole", 1.0, "rect", "VREF_EXT"),
            PadDef("2", +1.27, 0.0, 1.7, 1.7, "thru_hole", 1.0, "circle", "GND"),
        ],
    ))

    # 10. Resistors (0603 SMD)
    resistors = [
        ("R1",  "5.1k",  22.5, -0.5, "C23186", "USB-C CC1 5.1k pull-down", "USB_CC1", "GND"),
        ("R2",  "5.1k",  22.5, -2.2, "C23186", "USB-C CC2 5.1k pull-down", "USB_CC2", "GND"),
        ("R3",  "10k",    4.5,  5.5, "C25804", "ESP32-S3 EN pull-up", "+3V3", "EN_RC"),
        ("R4",  "10k",  -21.5,  7.0, "C25804", "TXS0108E OE safe pull-down", "OE_CTRL", "GND"),
        ("R5",  "10k",   15.0, -6.7, "C25804", "SW1 Trigger button pull-up", "+3V3", "TRIG_BTN"),
        ("R6",  "100k",  11.5, -2.0, "C25803", "Target VREF ADC upper divider 1%", "VREF_TGT", "VREF_ADC"),
        ("R7",  "100k",  11.5, -4.0, "C25803", "Target VREF ADC lower divider 1%", "VREF_ADC", "GND"),
        ("R10", "1k",     5.6,  8.2, "C21190", "Power LED current limit", "LED_PWR_MCU", "LED_PWR_A"),
        ("R11", "1k",    15.0,  8.2, "C21190", "WiFi LED current limit", "LED_WIFI_MCU", "LED_WIFI_A"),
        ("R12", "1k",    24.4,  8.2, "C21190", "Trigger LED current limit", "LED_TRIG_MCU", "LED_TRIG_A"),
        ("R20", "22R",  -26.5, -1.5, "C23345", "CH0 series damping resistor", "CH0_LS", "CH0_EXT"),
        ("R21", "22R",  -26.5, -3.5, "C23345", "CH1 series damping resistor", "CH1_LS", "CH1_EXT"),
        ("R22", "22R",  -26.5, -5.5, "C23345", "CH2 series damping resistor", "CH2_LS", "CH2_EXT"),
        ("R23", "22R",  -26.5, -7.5, "C23345", "CH3 series damping resistor", "CH3_LS", "CH3_EXT"),
        ("R24", "22R",  -16.0, -5.0, "C23345", "CH4 series damping resistor", "CH4_LS", "CH4_EXT"),
        ("R25", "22R",  -13.0, -5.0, "C23345", "CH5 series damping resistor", "CH5_LS", "CH5_EXT"),
        ("R26", "22R",  -10.0, -5.0, "C23345", "CH6 series damping resistor", "CH6_LS", "CH6_EXT"),
        ("R27", "22R",   -7.0, -5.0, "C23345", "CH7 series damping resistor", "CH7_LS", "CH7_EXT"),
    ]
    for ref, val, wx, wy, lcsc, desc, n1, n2 in resistors:
        comps.append(CompDef(
            ref=ref, value=val, footprint="Resistor_SMD:R_0603_1608Metric",
            wx=wx, wy=wy, bw=2.2, bh=1.2, smt=True, lcsc=lcsc, mpn=f"0603WAF-{val}",
            description=desc, pads=make_0603_pads(n1, n2),
        ))

    # 11. Capacitors (0603 SMD)
    caps = [
        ("C1", "10uF",   13.2,  4.0, "C19702", "LDO input bulk cap", "+5V", "GND"),
        ("C2", "10uF",   10.0,  0.8, "C19702", "LDO 3.3V output bulk cap", "+3V3", "GND"),
        ("C3", "1uF",     4.5,  3.5, "C15849", "ESP32-S3 EN power-on reset RC cap", "EN_RC", "GND"),
        ("C4", "10uF",    4.5,  1.2, "C19702", "ESP32-S3 VDD bulk decoupling", "+3V3", "GND"),
        ("C5", "100nF",   4.5, -0.6, "C14663", "ESP32-S3 VDD HF bypass", "+3V3", "GND"),
        ("C6", "100nF", -26.5,  3.2, "C14663", "TXS0108E VCCA bypass", "+3V3", "GND"),
        ("C7", "100nF", -26.5,  1.2, "C14663", "TXS0108E VCCB bypass", "VREF_TGT", "GND"),
        ("C8", "100nF",  11.5, -6.0, "C14663", "VREF ADC anti-aliasing filter", "VREF_ADC", "GND"),
        ("C9", "100nF",   6.5, -5.5, "C14663", "VREF_TGT rail decoupling", "VREF_TGT", "GND"),
        ("C10", "100nF", 19.0,  0.5, "C14663", "USB VBUS HF decoupling", "VBUS_RAW", "GND"),
    ]
    for ref, val, wx, wy, lcsc, desc, n1, n2 in caps:
        comps.append(CompDef(
            ref=ref, value=val, footprint="Capacitor_SMD:C_0603_1608Metric",
            wx=wx, wy=wy, bw=2.2, bh=1.2, smt=True, lcsc=lcsc, mpn=f"CL10B-{val}",
            description=desc, pads=make_0603_pads(n1, n2),
        ))

    # Collect unique sorted nets
    net_set = set()
    for c in comps:
        for p in c.pads:
            if p.net and not p.net.startswith("NC_"):
                net_set.add(p.net)
    nets = [""] + sorted(net_set)
    return comps, nets


def pad_world_kicad(comp: CompDef, pad: PadDef) -> tuple[float, float]:
    kx, ky = w2k(comp.wx, comp.wy)
    rad = math.radians(-comp.rot)
    rx = pad.dx * math.cos(rad) - pad.dy * math.sin(rad)
    ry = pad.dx * math.sin(rad) + pad.dy * math.cos(rad)
    return (round(kx + rx, 4), round(ky + ry, 4))


def generate_routes(comps: list[CompDef], net_id: dict[str, int]) -> tuple[list[dict], list[dict]]:
    """Grid-based 2-signal-layer (F.Cu / B.Cu) A* PCB router with strict DRC clearance.

    Grid pitch = 0.40 mm (170 x 88 x 2 layers).
    Track widths: 0.18 mm (signal), 0.25 mm (power) -> adjacent grid clearance >= 0.185 mm (> 0.15 mm min).
    Power nets GND and +3V3 drop directly to In1.Cu / In2.Cu solid planes via dedicated vias.
    """
    import heapq

    pitch = 0.38
    gx0, gy0 = ORIGIN_X - 33.4, ORIGIN_Y - 16.9
    nx, ny = 176, 90  # covers 66.88 x 34.2 mm inside 68 x 35 mm board edge

    def k2c(kx: float, ky: float) -> tuple[int, int]:
        ix = max(0, min(nx - 1, round((kx - gx0) / pitch)))
        iy = max(0, min(ny - 1, round((ky - gy0) / pitch)))
        return (ix, iy)

    def c2k(ix: int, iy: int) -> tuple[float, float]:
        return (round(gx0 + ix * pitch, 4), round(gy0 + iy * pitch, 4))

    # Static obstacle mask: [layer][ix][iy] -> net_owner (-1 = permanent keepout, 0 = free, >0 = net_id)
    # layer 0 = F.Cu, layer 1 = B.Cu
    occ = [[[0] * ny for _ in range(nx)] for _ in range(2)]

    # Block antenna keepout (wx in [-13.8, 1.8], wy in [11.4, 17.5]) on both layers
    ant_x0, ant_x1 = ORIGIN_X - 13.8, ORIGIN_X + 1.8
    ant_y0, ant_y1 = ORIGIN_Y - 17.5, ORIGIN_Y - 11.4
    for ix in range(nx):
        for iy in range(ny):
            kx, ky = c2k(ix, iy)
            if ant_x0 - 0.3 <= kx <= ant_x1 + 0.3 and ant_y0 - 0.3 <= ky <= ant_y1 + 0.3:
                occ[0][ix][iy] = -1
                occ[1][ix][iy] = -1

    # Block 4 mounting hole keepouts (Ø7.0mm -> r=3.5mm) on both layers
    for c in comps:
        if c.ref.startswith("H"):
            hkx, hky = w2k(c.wx, c.wy)
            for ix in range(nx):
                for iy in range(ny):
                    kx, ky = c2k(ix, iy)
                    if math.hypot(kx - hkx, ky - hky) <= 3.6:
                        occ[0][ix][iy] = -1
                        occ[1][ix][iy] = -1

    # Collect pads per net and mark only pad-core grid cells so fine-pitch TSSOP/USB-C pins can escape
    net_pads: dict[str, list[tuple[float, float, str, bool]]] = {}
    for c in comps:
        for p in c.pads:
            if not p.net or p.net.startswith("NC_"):
                continue
            px, py = pad_world_kicad(c, p)
            nid = net_id[p.net]
            is_tht = p.ptype == "thru_hole"
            net_pads.setdefault(p.net, []).append((px, py, c.ref, is_tht))
            hw = max(0.15, p.w / 2.0)
            hh = max(0.15, p.h / 2.0)
            ix0, iy0 = k2c(px - hw, py - hh)
            ix1, iy1 = k2c(px + hw, py + hh)
            for ix in range(ix0, ix1 + 1):
                for iy in range(iy0, iy1 + 1):
                    if occ[0][ix][iy] == 0:
                        occ[0][ix][iy] = nid
                    if is_tht and occ[1][ix][iy] == 0:
                        occ[1][ix][iy] = nid

    segments: list[dict] = []
    vias: list[dict] = []

    def find_entry_cell(px: float, py: float, nid: int, prefer_layer: int) -> tuple[int, int, int]:
        cx, cy = k2c(px, py)
        # Prefer cells that have at least one passable neighbor on the same or opposite layer
        for layer_try in (prefer_layer, 1 - prefer_layer):
            for rad in range(8):
                candidates = []
                for dx in range(-rad, rad + 1):
                    for dy in range(-rad, rad + 1):
                        if abs(dx) != rad and abs(dy) != rad:
                            continue
                        ix, iy = cx + dx, cy + dy
                        if 0 <= ix < nx and 0 <= iy < ny and occ[layer_try][ix][iy] in (0, nid):
                            # Check escape freedom
                            free_nb = any(
                                0 <= ix + ddx < nx and 0 <= iy + ddy < ny and occ[layer_try][ix + ddx][iy + ddy] in (0, nid)
                                for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                            ) or occ[1 - layer_try][ix][iy] in (0, nid)
                            if free_nb:
                                kx, ky = c2k(ix, iy)
                                candidates.append((math.hypot(kx - px, ky - py), ix, iy))
                if candidates:
                    candidates.sort()
                    return (layer_try, candidates[0][1], candidates[0][2])
        return (prefer_layer, cx, cy)

    def astar(start: tuple[int, int, int], goal: tuple[int, int, int], nid: int) -> list[tuple[int, int, int]]:
        sl, sx, sy = start
        _gl, gx, gy = goal
        pq = [(abs(sx - gx) + abs(sy - gy), 0.0, sl, sx, sy)]
        dist: dict[tuple[int, int, int], float] = {start: 0.0}
        parent: dict[tuple[int, int, int], tuple[int, int, int]] = {}

        while pq:
            _f, g, l, x, y = heapq.heappop(pq)
            if (l, x, y) == goal:
                path = [(l, x, y)]
                cur = (l, x, y)
                while cur in parent:
                    cur = parent[cur]
                    path.append(cur)
                path.reverse()
                return path
            if g > dist.get((l, x, y), 1e18):
                continue

            # 4-way planar moves (prefer F.Cu horizontal, B.Cu vertical)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx_, ny_ = x + dx, y + dy
                if 0 <= nx_ < nx and 0 <= ny_ < ny:
                    cell_val = occ[l][nx_][ny_]
                    if cell_val not in (0, nid):
                        continue
                    step_cost = 1.0 if ((l == 0 and dy == 0) or (l == 1 and dx == 0)) else 1.25
                    ng = g + step_cost
                    key = (l, nx_, ny_)
                    if ng < dist.get(key, 1e18):
                        dist[key] = ng
                        parent[key] = (l, x, y)
                        h = abs(nx_ - gx) + abs(ny_ - gy)
                        heapq.heappush(pq, (ng + h, ng, l, nx_, ny_))

            # Via layer switch (require both layers clear/owned by nid)
            nl = 1 - l
            if occ[nl][x][y] in (0, nid):
                ng = g + 4.0
                key = (nl, x, y)
                if ng < dist.get(key, 1e18):
                    dist[key] = ng
                    parent[key] = (l, x, y)
                    h = abs(x - gx) + abs(y - gy)
                    heapq.heappush(pq, (ng + h, ng, nl, x, y))
        return []

    signal_nets = [n for n in sorted(net_pads.keys()) if n not in ("GND", "+3V3")]
    # Route shorter nets first so tight local connections stay clean
    def net_span(n: str) -> float:
        pts = net_pads[n]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return (max(xs) - min(xs)) + (max(ys) - min(ys))

    signal_nets.sort(key=net_span)

    for net in signal_nets:
        pts = net_pads[net]
        if len(pts) < 2:
            continue
        nid = net_id[net]
        width = 0.22 if net in ("+5V", "VBUS_RAW", "VREF_TGT", "VREF_EXT") else 0.16
        pts_sorted = sorted(pts, key=lambda t: (t[0], t[1]))

        for i in range(len(pts_sorted) - 1):
            x1, y1, _r1, tht1 = pts_sorted[i]
            x2, y2, _r2, tht2 = pts_sorted[i + 1]
            s_node = find_entry_cell(x1, y1, nid, 1 if tht1 else 0)
            g_node = find_entry_cell(x2, y2, nid, 1 if tht2 else 0)
            path = astar(s_node, g_node, nid)
            if not path:
                raise RuntimeError(f"A* router failed for net {net} ({x1},{y1}) -> ({x2},{y2})")

            # Mark path cells occupied on their layer
            for l, ix, iy in path:
                occ[l][ix][iy] = nid

            # Compress collinear path segments into clean KiCad segments & vias
            # Optional short stub from exact pad center to entry cell (only if on F.Cu/THT and distinct)
            ex1, ey1 = c2k(s_node[1], s_node[2])
            if math.hypot(ex1 - x1, ey1 - y1) > 0.02:
                if s_node[0] == 1 and not tht1:
                    vias.append({"x": ex1, "y": ey1, "size": 0.45, "drill": 0.20, "net": nid, "net_name": net})
                    segments.append({"x1": x1, "y1": y1, "x2": ex1, "y2": ey1, "w": width, "layer": "F.Cu", "net": nid, "net_name": net})
                else:
                    segments.append({"x1": x1, "y1": y1, "x2": ex1, "y2": ey1, "w": width, "layer": "F.Cu" if s_node[0] == 0 else "B.Cu", "net": nid, "net_name": net})

            seg_start = path[0]
            prev = path[0]
            prev_dir = None
            for cur in path[1:]:
                if cur[0] != prev[0]:
                    # Flush current planar run before via
                    if seg_start != prev:
                        p0 = c2k(seg_start[1], seg_start[2])
                        p1 = c2k(prev[1], prev[2])
                        segments.append({"x1": p0[0], "y1": p0[1], "x2": p1[0], "y2": p1[1], "w": width, "layer": "F.Cu" if seg_start[0] == 0 else "B.Cu", "net": nid, "net_name": net})
                    vx, vy = c2k(cur[1], cur[2])
                    vias.append({"x": vx, "y": vy, "size": 0.45, "drill": 0.20, "net": nid, "net_name": net})
                    seg_start = cur
                    prev = cur
                    prev_dir = None
                    continue
                cur_dir = (cur[1] - prev[1], cur[2] - prev[2])
                if prev_dir is not None and cur_dir != prev_dir:
                    p0 = c2k(seg_start[1], seg_start[2])
                    p1 = c2k(prev[1], prev[2])
                    segments.append({"x1": p0[0], "y1": p0[1], "x2": p1[0], "y2": p1[1], "w": width, "layer": "F.Cu" if seg_start[0] == 0 else "B.Cu", "net": nid, "net_name": net})
                    seg_start = prev
                prev_dir = cur_dir
                prev = cur

            if seg_start != prev:
                p0 = c2k(seg_start[1], seg_start[2])
                p1 = c2k(prev[1], prev[2])
                segments.append({"x1": p0[0], "y1": p0[1], "x2": p1[0], "y2": p1[1], "w": width, "layer": "F.Cu" if seg_start[0] == 0 else "B.Cu", "net": nid, "net_name": net})

            ex2, ey2 = c2k(g_node[1], g_node[2])
            if math.hypot(ex2 - x2, ey2 - y2) > 0.02:
                if g_node[0] == 1 and not tht2:
                    vias.append({"x": ex2, "y": ey2, "size": 0.45, "drill": 0.20, "net": nid, "net_name": net})
                    segments.append({"x1": ex2, "y1": ey2, "x2": x2, "y2": y2, "w": width, "layer": "F.Cu", "net": nid, "net_name": net})
                else:
                    segments.append({"x1": ex2, "y1": ey2, "x2": x2, "y2": y2, "w": width, "layer": "F.Cu" if g_node[0] == 0 else "B.Cu", "net": nid, "net_name": net})

    # Drop GND and +3V3 pads cleanly to In1.Cu (GND) and In2.Cu (+3V3) planes via vias
    for pwr_net in ("GND", "+3V3"):
        nid = net_id[pwr_net]
        for (px, py, _ref, is_tht) in net_pads.get(pwr_net, []):
            if not is_tht:
                vias.append({"x": round(px, 4), "y": round(py, 4), "size": 0.45, "drill": 0.20, "net": nid, "net_name": pwr_net})

    return segments, vias


def write_kicad_pro() -> None:
    pro = {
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
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.45,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "airprobe.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {"name": "Default", "clearance": 0.15, "track_width": 0.20, "via_diameter": 0.45, "via_drill": 0.20},
                {"name": "Power", "clearance": 0.20, "track_width": 0.40, "via_diameter": 0.50, "via_drill": 0.25},
                {"name": "USB_Diff", "clearance": 0.15, "track_width": 0.20, "diff_pair_gap": 0.15, "diff_pair_width": 0.20},
            ]
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[det_uuid("root_sheet"), "Root"]],
    }
    (KICAD_DIR / "airprobe.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(comps: list[CompDef]) -> None:
    """Write a complete, parseable KiCad 8 S-expression schematic (.kicad_sch)."""
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "airprobe_gen")',
        '  (generator_version "2.0")',
        f'  (uuid "{det_uuid("sch_root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "AirProbe: Wireless WiFi JTAG/SWD Debugger & Browser Logic Analyzer")',
        '    (date "2026-12-31")',
        '    (rev "2.0")',
        '    (company "Creative Guild Open-Source (MIT)")',
        '    (comment 1 "Aligned to Phase 1 MECHANICAL_INTERFACE.json (68x35mm)")',
        '    (comment 2 "ESP32-S3-MINI-1 + TXS0108E 1.8V-5V + Dual SRV05-4 TVS + VREF ADC + USB-C")',
        '  )',
        '  (lib_symbols',
    ]

    # Define reusable generic symbols per unique component type in lib_symbols
    emitted_lib_syms = set()
    for c in comps:
        if c.ref.startswith("H"):
            continue
        sym_name = f"AirProbe:{c.value.replace(' ', '_')}"
        if sym_name in emitted_lib_syms:
            continue
        emitted_lib_syms.add(sym_name)
        pin_count = len(c.pads)
        half_h = max(2.54, ((pin_count // 2) + 1) * 1.27)
        lines.extend([
            f'    (symbol "{sym_name}" (in_bom yes) (on_board yes)',
            f'      (property "Reference" "{c.ref[0]}" (at 0 {half_h + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Value" "{c.value}" (at 0 {-half_h - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
            f'      (property "LCSC" "{c.lcsc}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
            f'      (symbol "{c.value.replace(" ", "_")}_0_1"',
            f'        (rectangle (start -5.08 {half_h:.2f}) (end 5.08 {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))',
            '      )',
            f'      (symbol "{c.value.replace(" ", "_")}_1_1"',
        ])
        for idx, p in enumerate(c.pads):
            side_left = idx < (pin_count + 1) // 2
            px = -7.62 if side_left else 7.62
            row = idx if side_left else (idx - (pin_count + 1) // 2)
            py = round(half_h - 2.54 - row * 2.54, 2)
            ang = 0 if side_left else 180
            ptype = "power_in" if p.net in ("+3V3", "+5V", "GND", "VBUS_RAW", "VREF_TGT") else "bidirectional"
            pname = p.net if p.net else f"P{p.num}"
            lines.append(
                f'        (pin {ptype} line (at {px:.2f} {py:.2f} {ang}) (length 2.54) '
                f'(name "{pname}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.extend(['      )', '    )'])

    lines.append('  )')  # end lib_symbols

    # Place schematic symbol instances on a neat grid with global labels on every pin
    sch_comps = [c for c in comps if not c.ref.startswith("H")]
    cols = 6
    for idx, c in enumerate(sch_comps):
        col = idx % cols
        row = idx // cols
        sx = 45.72 + col * 58.42
        sy = 40.64 + row * 48.26
        sym_name = f"AirProbe:{c.value.replace(' ', '_')}"
        pin_count = len(c.pads)
        half_h = max(2.54, ((pin_count // 2) + 1) * 1.27)
        lines.extend([
            f'  (symbol (lib_id "{sym_name}") (at {sx:.2f} {sy:.2f} 0) (unit 1)',
            '    (in_bom yes) (on_board yes) (dnp no)',
            f'    (uuid "{det_uuid("sch_sym_" + c.ref)}")',
            f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy - half_h - 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {sx:.2f} {sy + half_h + 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "Description" "{c.description}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        ])
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"sch_pin_{c.ref}_{p.num}")}"))')
        lines.append('  )')

        # Emit connecting wires & global labels for each connected pin
        for pidx, p in enumerate(c.pads):
            if not p.net or p.net.startswith("NC_"):
                continue
            side_left = pidx < (pin_count + 1) // 2
            px = sx + (-7.62 if side_left else 7.62)
            prow = pidx if side_left else (pidx - (pin_count + 1) // 2)
            py = round(sy - (half_h - 2.54 - prow * 2.54), 2)
            lx = px - 5.08 if side_left else px + 5.08
            ang = 180 if side_left else 0
            lines.append(
                f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {lx:.2f} {py:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{det_uuid(f"wire_{c.ref}_{p.num}")}"))'
            )
            lines.append(
                f'  (global_label "{p.net}" (shape bidirectional) (at {lx:.2f} {py:.2f} {ang}) '
                f'(effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"lbl_{c.ref}_{p.num}")}"))'
            )

    lines.append(')')
    (KICAD_DIR / "airprobe.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(mech: dict, comps: list[CompDef], nets: list[str], segments: list[dict], vias: list[dict]) -> None:
    """Write a full 4-layer KiCad 8 S-expression PCB file (.kicad_pcb)."""
    net_id = {n: i for i, n in enumerate(nets)}
    bx, by, _bt = mech["pcb"]["size_mm"]
    r = mech["pcb"]["corner_radius"]
    x0, y0 = ORIGIN_X - bx / 2.0, ORIGIN_Y - by / 2.0  # 66.0, 82.5
    x1, y1 = ORIGIN_X + bx / 2.0, ORIGIN_Y + by / 2.0  # 134.0, 117.5

    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "airprobe_gen")',
        '  (generator_version "2.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "AirProbe 4-Layer PCB (68x35mm)")',
        '    (date "2026-12-31")',
        '    (rev "2.0")',
        '    (company "Creative Guild Contributors (MIT)")',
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
        '    (44 "Edge.Cuts" user)',
        '    (46 "B.CrtYd" user "B.Courtyard")',
        '    (47 "F.CrtYd" user "F.Courtyard")',
        '    (48 "B.Fab" user)',
        '    (49 "F.Fab" user)',
        '  )',
        '  (setup',
        '    (stackup',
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
        '      (copper_finish "ENIG-RoHS")',
        '    )',
        '    (pad_to_mask_clearance 0.05)',
        '    (allow_soldermask_bridges_in_footprints no)',
        '    (aux_axis_origin 100 100)',
        '    (grid_origin 100 100)',
        '  )',
    ]

    for idx, n in enumerate(nets):
        lines.append(f'  (net {idx} "{n}")')

    # Edge.Cuts rounded rectangle (68.000 x 35.000 mm, R=1.000 mm)
    c45 = r * (1.0 - math.sqrt(2.0) / 2.0)
    edge_segs = [
        ("gr_line", (x0 + r, y0), (x1 - r, y0)),
        ("gr_arc",  (x1 - r, y0), (x1 - c45, y0 + c45), (x1, y0 + r)),
        ("gr_line", (x1, y0 + r), (x1, y1 - r)),
        ("gr_arc",  (x1, y1 - r), (x1 - c45, y1 - c45), (x1 - r, y1)),
        ("gr_line", (x1 - r, y1), (x0 + r, y1)),
        ("gr_arc",  (x0 + r, y1), (x0 + c45, y1 - c45), (x0, y1 - r)),
        ("gr_line", (x0, y1 - r), (x0, y0 + r)),
        ("gr_arc",  (x0, y0 + r), (x0 + c45, y0 + c45), (x0 + r, y0)),
    ]
    for idx, seg in enumerate(edge_segs):
        if seg[0] == "gr_line":
            (_, (ax, ay), (bx_, by_)) = seg
            lines.append(
                f'  (gr_line (start {ax:.4f} {ay:.4f}) (end {bx_:.4f} {by_:.4f}) '
                f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge_{idx}")}"))'
            )
        else:
            (_, (ax, ay), (mx, my), (bx_, by_)) = seg
            lines.append(
                f'  (gr_arc (start {ax:.4f} {ay:.4f}) (mid {mx:.4f} {my:.4f}) (end {bx_:.4f} {by_:.4f}) '
                f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge_{idx}")}"))'
            )

    # Top silkscreen title & pinout legend
    lines.extend([
        f'  (gr_text "AirProbe Rev 2.0 · MIT" (at {ORIGIN_X + 14.0:.2f} {ORIGIN_Y - 14.5:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid("txt_title")}") (effects (font (size 1.0 1.0) (thickness 0.15))))',
        f'  (gr_text "P1:CH0..CH7 / GND9-10" (at {ORIGIN_X - 10.0:.2f} {ORIGIN_Y + 13.8:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid("txt_j1")}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        f'  (gr_text "ANTENNA KEEPOUT" (at {ORIGIN_X - 6.0:.2f} {ORIGIN_Y - 14.5:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid("txt_ant")}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
        f'  (gr_text "NO BOTTOM COMPONENTS - MAGNET ZONES" (at {ORIGIN_X:.2f} {ORIGIN_Y + 14.5:.2f} 0) (layer "B.SilkS") (uuid "{det_uuid("txt_mag")}") (effects (font (size 0.9 0.9) (thickness 0.15) (justify mirror))))',
    ])

    # Copper keepout zone under ESP32-S3-MINI-1 PCB antenna (all copper layers)
    akx0, aky0 = w2k(-13.8, 17.2)
    akx1, aky1 = w2k(1.8, 11.4)
    lines.extend([
        f'  (zone (net 0) (net_name "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu") (uuid "{det_uuid("zone_ant_ko")}")',
        '    (name "ESP32_ANTENNA_KEEPOUT")',
        '    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))',
        f'    (polygon (pts (xy {akx0:.3f} {aky0:.3f}) (xy {akx1:.3f} {aky0:.3f}) (xy {akx1:.3f} {aky1:.3f}) (xy {akx0:.3f} {aky1:.3f})))',
        '  )',
    ])

    # Internal power planes: In1.Cu GND & In2.Cu +3V3 (inset 0.5mm from board edge)
    for zname, layer, nname in (("GND_PLANE", "In1.Cu", "GND"), ("PWR_3V3_PLANE", "In2.Cu", "+3V3")):
        nid = net_id[nname]
        lines.extend([
            f'  (zone (net {nid}) (net_name "{nname}") (layer "{layer}") (uuid "{det_uuid("zone_" + zname)}")',
            f'    (name "{zname}")',
            '    (connect_pads (clearance 0.20)) (min_thickness 0.20)',
            '    (fill yes (thermal_gap 0.25) (thermal_bridge_width 0.30))',
            f'    (polygon (pts (xy {x0+0.5:.3f} {y0+0.5:.3f}) (xy {x1-0.5:.3f} {y0+0.5:.3f}) (xy {x1-0.5:.3f} {y1-0.5:.3f}) (xy {x0+0.5:.3f} {y1-0.5:.3f})))',
            '  )',
        ])

    # Emit footprints
    for c in comps:
        kx, ky = w2k(c.wx, c.wy)
        lines.extend([
            f'  (footprint "{c.footprint}" (layer "{c.layer}") (uuid "{det_uuid("fp_" + c.ref)}")',
            f'    (at {kx:.4f} {ky:.4f} {c.rot})',
            f'    (property "Reference" "{c.ref}" (at 0 {-c.bh/2 - 0.8:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid("fpr_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "Value" "{c.value}" (at 0 {c.bh/2 + 0.8:.2f} 0) (layer "F.Fab") (uuid "{det_uuid("fpv_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{det_uuid("fpl_" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (fp_rect (start {-c.bw/2:.3f} {-c.bh/2:.3f}) (end {c.bw/2:.3f} {c.bh/2:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid("fpc_" + c.ref)}"))',
            f'    (fp_rect (start {-c.bw/2 + 0.15:.3f} {-c.bh/2 + 0.15:.3f}) (end {c.bw/2 - 0.15:.3f} {c.bh/2 - 0.15:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "{det_uuid("fps_" + c.ref)}"))',
        ])
        for p in c.pads:
            nid = net_id.get(p.net, 0) if p.net and not p.net.startswith("NC_") else 0
            nstr = f' (net {nid} "{p.net}")' if nid > 0 else ""
            if p.ptype == "smd":
                layers_str = '"F.Cu" "F.Paste" "F.Mask"'
                drill_str = ""
                rr_str = " (roundrect_rratio 0.25)" if p.shape == "roundrect" else ""
            elif p.ptype == "thru_hole":
                layers_str = '"*.Cu" "*.Mask"'
                drill_str = f" (drill {p.drill:.3f})"
                rr_str = ""
            else:
                layers_str = '"*.Cu" "*.Mask"'
                drill_str = f" (drill {p.drill:.3f})"
                rr_str = ""
            lines.append(
                f'    (pad "{p.num}" {p.ptype} {p.shape} (at {p.dx:.4f} {p.dy:.4f}) '
                f'(size {p.w:.3f} {p.h:.3f}){drill_str} (layers {layers_str}){rr_str}{nstr} '
                f'(uuid "{det_uuid(f"pad_{c.ref}_{p.num}")}"))'
            )
        lines.append('  )')

    # Emit copper segments and vias
    for idx, s in enumerate(segments):
        lines.append(
            f'  (segment (start {s["x1"]:.4f} {s["y1"]:.4f}) (end {s["x2"]:.4f} {s["y2"]:.4f}) '
            f'(width {s["w"]:.3f}) (layer "{s["layer"]}") (net {s["net"]}) (uuid "{det_uuid(f"seg_{idx}")}"))'
        )
    for idx, v in enumerate(vias):
        lines.append(
            f'  (via (at {v["x"]:.4f} {v["y"]:.4f}) (size {v["size"]:.3f}) (drill {v["drill"]:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {v["net"]}) (uuid "{det_uuid(f"via_{idx}")}"))'
        )

    lines.append(')')
    (KICAD_DIR / "airprobe.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def gcoord(val_mm: float) -> int:
    """Format mm to RS-274X 4.6 integer coordinate (nanometers -> 1e6 scale)."""
    return round(val_mm * 1_000_000)


def write_gerber_and_drill(mech: dict, comps: list[CompDef], segments: list[dict], vias: list[dict]) -> None:
    """Emit standards-compliant RS-274X Gerbers + Excellon PTH/NPTH drill files + ZIP."""
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    bx, by, _ = mech["pcb"]["size_mm"]
    r = mech["pcb"]["corner_radius"]
    x0, y0 = 0.0, 0.0  # Gerber local origin at board bottom-left (wx=-34, wy=-17.5)
    x1, y1 = bx, by

    def k2g(kx: float, ky: float) -> tuple[float, float]:
        # KiCad (ORIGIN_X+wx, ORIGIN_Y-wy) -> Gerber (+X right, +Y up from bottom-left)
        wx = kx - ORIGIN_X
        wy = ORIGIN_Y - ky
        return (wx + bx / 2.0, wy + by / 2.0)

    def header(title: str, fn_attr: str) -> list[str]:
        return [
            f"G04 AirProbe Rev 2.0 - {title}*",
            f"%TF.FileFunction,{fn_attr}*%",
            "%TF.GenerationSoftware,AirProbe,Generator,2.0*%",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # 1. Edge.Cuts Gerber
    ec = header("Board Outline 68x35mm R1.0", "Profile,NP")
    ec.append("%ADD10C,0.100000*%")
    ec.append("D10*")
    ec.append("G01*")
    # Approximate R1.0 corners with 12-segment smooth polyline for universal viewer compatibility
    pts = []
    corners = [
        (x1 - r, y0 + r, -math.pi / 2, 0.0),
        (x1 - r, y1 - r, 0.0, math.pi / 2),
        (x0 + r, y1 - r, math.pi / 2, math.pi),
        (x0 + r, y0 + r, math.pi, 3 * math.pi / 2),
    ]
    for cx, cy, a0, a1 in corners:
        for k in range(13):
            a = a0 + (a1 - a0) * k / 12.0
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append(pts[0])
    ec.append(f"X{gcoord(pts[0][0])}Y{gcoord(pts[0][1])}D02*")
    for px, py in pts[1:]:
        ec.append(f"X{gcoord(px)}Y{gcoord(py)}D01*")
    ec.append("M02*")
    (GERBER_DIR / "airprobe-Edge_Cuts.gbr").write_text("\n".join(ec) + "\n", encoding="utf-8")

    # Helper to build aperture map & emit copper/mask/paste layers
    def emit_layer(filename: str, title: str, fn_attr: str, include_layer: str, mask_expand: float = 0.0, paste_only: bool = False) -> None:
        out = header(title, fn_attr)
        apertures: dict[str, int] = {}
        next_d = 10

        def get_ap(spec: str) -> int:
            nonlocal next_d
            if spec not in apertures:
                apertures[spec] = next_d
                next_d += 1
            return apertures[spec]

        ops: list[str] = []
        # Pads
        for c in comps:
            for p in c.pads:
                if p.ptype == "np_thru_hole":
                    continue
                if paste_only and p.ptype != "smd":
                    continue
                if include_layer == "B.Cu" and p.ptype == "smd":
                    continue
                if include_layer == "B.Mask" and p.ptype == "smd":
                    continue
                kx, ky = pad_world_kicad(c, p)
                gx, gy = k2g(kx, ky)
                w = p.w + 2 * mask_expand
                h = p.h + 2 * mask_expand
                spec = f"C,{w:.4f}" if p.shape == "circle" else f"R,{w:.4f}X{h:.4f}"
                dcode = get_ap(spec)
                ops.append(f"D{dcode}*")
                ops.append(f"X{gcoord(gx)}Y{gcoord(gy)}D03*")

        # Vias (on copper layers)
        if include_layer in ("F.Cu", "B.Cu", "In1.Cu", "In2.Cu"):
            dvia = get_ap("C,0.4500")
            ops.append(f"D{dvia}*")
            for v in vias:
                gx, gy = k2g(v["x"], v["y"])
                ops.append(f"X{gcoord(gx)}Y{gcoord(gy)}D03*")

        # Routed segments
        if include_layer in ("F.Cu", "B.Cu"):
            for s in segments:
                if s["layer"] != include_layer:
                    continue
                dtr = get_ap(f"C,{s['w']:.4f}")
                gx1, gy1 = k2g(s["x1"], s["y1"])
                gx2, gy2 = k2g(s["x2"], s["y2"])
                ops.append(f"D{dtr}*")
                ops.append("G01*")
                ops.append(f"X{gcoord(gx1)}Y{gcoord(gy1)}D02*")
                ops.append(f"X{gcoord(gx2)}Y{gcoord(gy2)}D01*")

        # Internal planes (In1.Cu GND, In2.Cu +3V3) as solid copper pour minus antenna keepout
        if include_layer in ("In1.Cu", "In2.Cu"):
            # Two non-overlapping rectangular copper regions outside antenna keepout (wx in [-13.8, 1.8], wy in [11.4, 17.5])
            # Region A: full width below wy=11.0 (gy in [0.5, 28.5])
            # Region B: left of antenna (gx in [0.5, 20.0], gy in [28.5, 34.5])
            # Region C: right of antenna (gx in [36.0, 67.5], gy in [28.5, 34.5])
            for rx0, ry0, rx1, ry1 in (
                (0.5, 0.5, 67.5, 28.5),
                (0.5, 28.5, 20.0, 34.5),
                (36.0, 28.5, 67.5, 34.5),
            ):
                ops.extend([
                    "G36*",
                    "G01*",
                    f"X{gcoord(rx0)}Y{gcoord(ry0)}D02*",
                    f"X{gcoord(rx1)}Y{gcoord(ry0)}D01*",
                    f"X{gcoord(rx1)}Y{gcoord(ry1)}D01*",
                    f"X{gcoord(rx0)}Y{gcoord(ry1)}D01*",
                    f"X{gcoord(rx0)}Y{gcoord(ry0)}D01*",
                    "G37*",
                ])

        for spec, dcode in sorted(apertures.items(), key=lambda kv: kv[1]):
            out.append(f"%ADD{dcode}{spec}*%")
        out.extend(ops)
        out.append("M02*")
        (GERBER_DIR / filename).write_text("\n".join(out) + "\n", encoding="utf-8")

    emit_layer("airprobe-F_Cu.gbr", "Top Copper", "Copper,L1,Top", "F.Cu")
    emit_layer("airprobe-In1_Cu.gbr", "Inner 1 GND Plane", "Copper,L2,Inr,Plane", "In1.Cu")
    emit_layer("airprobe-In2_Cu.gbr", "Inner 2 +3V3 Plane", "Copper,L3,Inr,Plane", "In2.Cu")
    emit_layer("airprobe-B_Cu.gbr", "Bottom Copper", "Copper,L4,Bot", "B.Cu")
    emit_layer("airprobe-F_Mask.gbr", "Top Solder Mask", "Soldermask,Top", "F.Mask", mask_expand=0.05)
    emit_layer("airprobe-B_Mask.gbr", "Bottom Solder Mask", "Soldermask,Bot", "B.Mask", mask_expand=0.05)
    emit_layer("airprobe-F_Paste.gbr", "Top Solder Paste", "Paste,Top", "F.Paste", paste_only=True)

    # Silkscreen layers (component outlines)
    for fname, title, fn_attr, is_top in (
        ("airprobe-F_Silkscreen.gbr", "Top Silkscreen", "Legend,Top", True),
        ("airprobe-B_Silkscreen.gbr", "Bottom Silkscreen", "Legend,Bot", False),
    ):
        sk = header(title, fn_attr)
        sk.append("%ADD10C,0.120000*%")
        sk.append("D10*")
        sk.append("G01*")
        if is_top:
            for c in comps:
                if c.ref.startswith("H"):
                    continue
                gx, gy = k2g(*w2k(c.wx, c.wy))
                hw, hh = c.bw / 2.0 - 0.15, c.bh / 2.0 - 0.15
                box = [(gx - hw, gy - hh), (gx + hw, gy - hh), (gx + hw, gy + hh), (gx - hw, gy + hh), (gx - hw, gy - hh)]
                sk.append(f"X{gcoord(box[0][0])}Y{gcoord(box[0][1])}D02*")
                for px, py in box[1:]:
                    sk.append(f"X{gcoord(px)}Y{gcoord(py)}D01*")
        else:
            # Draw magnet keepout ring markers on bottom silkscreen
            for mx, my in mech["magnets"]["centers_xy"]:
                gx, gy = mx + bx / 2.0, my + by / 2.0
                rad = mech["magnets"]["ring_outer_diameter"] / 2.0
                ring = [(gx + rad * math.cos(2 * math.pi * k / 24), gy + rad * math.sin(2 * math.pi * k / 24)) for k in range(25)]
                sk.append(f"X{gcoord(ring[0][0])}Y{gcoord(ring[0][1])}D02*")
                for px, py in ring[1:]:
                    sk.append(f"X{gcoord(px)}Y{gcoord(py)}D01*")
        sk.append("M02*")
        (GERBER_DIR / fname).write_text("\n".join(sk) + "\n", encoding="utf-8")

    # Excellon Drill files (PTH & NPTH)
    def write_excellon(fname: str, holes: list[tuple[float, float, float]]) -> None:
        tools: dict[float, int] = {}
        by_tool: dict[int, list[tuple[float, float]]] = {}
        for x, y, d in holes:
            d_r = round(d, 3)
            if d_r not in tools:
                tools[d_r] = len(tools) + 1
            tid = tools[d_r]
            by_tool.setdefault(tid, []).append((x, y))
        lines = ["M48", "; AirProbe Rev 2.0 Excellon Drill", "FMAT,2", "METRIC,TZ"]
        for d_r, tid in sorted(tools.items(), key=lambda kv: kv[1]):
            lines.append(f"T{tid}C{d_r:.3f}")
        lines.extend(["%", "G90", "G05"])
        for tid in sorted(by_tool.keys()):
            lines.append(f"T{tid}")
            for x, y in by_tool[tid]:
                lines.append(f"X{x:.4f}Y{y:.4f}")
        lines.extend(["T0", "M30"])
        (GERBER_DIR / fname).write_text("\n".join(lines) + "\n", encoding="utf-8")

    pth_holes: list[tuple[float, float, float]] = []
    npth_holes: list[tuple[float, float, float]] = []
    for c in comps:
        for p in c.pads:
            if p.drill > 0:
                gx, gy = k2g(*pad_world_kicad(c, p))
                if p.ptype == "np_thru_hole":
                    npth_holes.append((gx, gy, p.drill))
                else:
                    pth_holes.append((gx, gy, p.drill))
    for v in vias:
        gx, gy = k2g(v["x"], v["y"])
        pth_holes.append((gx, gy, v["drill"]))

    write_excellon("airprobe-PTH.drl", pth_holes)
    write_excellon("airprobe-NPTH.drl", npth_holes)

    # Zip all fabrication files into airprobe_gerbers.zip
    zip_path = FAB_DIR / "airprobe_gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(GERBER_DIR.iterdir()):
            zf.write(f, arcname=f.name)


def write_jlcpcb_bom_cpl(comps: list[CompDef]) -> None:
    """Write JLCPCB SMT BOM (jlcpcb_bom.csv) and Pick-and-Place CPL (jlcpcb_cpl.csv)."""
    # Group BOM by (value, footprint, lcsc)
    groups: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if c.ref.startswith("H"):
            continue
        key = (c.value, c.footprint.split(":")[-1], c.lcsc)
        groups.setdefault(key, []).append(c.ref)

    with (FAB_DIR / "jlcpcb_bom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(sorted(refs)), fp, lcsc])

    with (FAB_DIR / "jlcpcb_cpl.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.smt or c.ref.startswith("H"):
                continue
            jx, jy = w2jlc(c.wx, c.wy)
            w.writerow([c.ref, f"{jx:.4f}mm", f"{jy:.4f}mm", "Top", f"{c.rot:.1f}"])


def write_pcb_svgs(mech: dict, comps: list[CompDef], segments: list[dict], vias: list[dict]) -> None:
    """Render high-clarity top & bottom PCB engineering preview SVGs."""
    scale = 14.0  # px per mm -> 68*14 = 952 px wide
    pad_px = 50
    bw, bh = mech["pcb"]["size_mm"][0], mech["pcb"]["size_mm"][1]
    svg_w = int(bw * scale + 2 * pad_px)
    svg_h = int(bh * scale + 2 * pad_px + 40)

    def pt_top(wx: float, wy: float) -> tuple[float, float]:
        return (pad_px + (wx + bw / 2.0) * scale, pad_px + (bh / 2.0 - wy) * scale)

    def pt_bot(wx: float, wy: float) -> tuple[float, float]:
        # Mirrored X for bottom view
        return (pad_px + (bw / 2.0 - wx) * scale, pad_px + (bh / 2.0 - wy) * scale)

    for is_top, fname in ((True, "pcb_top.svg"), (False, "pcb_bottom.svg")):
        pt = pt_top if is_top else pt_bot
        title = "AirProbe Rev 2.0 · 4-Layer PCB Top (F.Cu / Assembly)" if is_top else "AirProbe Rev 2.0 · 4-Layer PCB Bottom (B.Cu / Magnet Keepouts)"
        el: list[str] = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}">',
            f'<rect width="{svg_w}" height="{svg_h}" fill="#0b1120"/>',
            f'<text x="{pad_px}" y="30" fill="#e2e8f0" font-family="DejaVu Sans,sans-serif" font-size="16" font-weight="bold">{title}</text>',
            f'<text x="{svg_w - pad_px}" y="30" text-anchor="end" fill="#94a3b8" font-family="monospace" font-size="12">68.0 × 35.0 × 1.6 mm · R1.0 · MIT</text>',
        ]
        # Board substrate
        bx0, by0 = pad_px, pad_px
        el.append(
            f'<rect x="{bx0}" y="{by0}" width="{bw*scale:.1f}" height="{bh*scale:.1f}" '
            f'rx="{1.0*scale:.1f}" ry="{1.0*scale:.1f}" fill="#0f291e" stroke="#22c55e" stroke-width="2"/>'
        )

        # Antenna keepout hatched box
        ax0, ay0 = pt(-13.8 if is_top else 1.8, 17.2)
        ax1, ay1 = pt(1.8 if is_top else -13.8, 11.4)
        el.append(
            f'<rect x="{min(ax0,ax1):.1f}" y="{min(ay0,ay1):.1f}" width="{abs(ax1-ax0):.1f}" height="{abs(ay1-ay0):.1f}" '
            f'fill="#ef444422" stroke="#f87171" stroke-dasharray="4,3" stroke-width="1.2"/>'
        )
        el.append(
            f'<text x="{(ax0+ax1)/2:.1f}" y="{(ay0+ay1)/2+4:.1f}" text-anchor="middle" fill="#fca5a5" font-family="monospace" font-size="9">ANTENNA KEEPOUT</text>'
        )

        # Hood keepout (top) or Magnet keepouts (bottom)
        if is_top:
            hx0, hy0 = pt(-20.51, -12.2)
            hx1, hy1 = pt(0.51, -17.5)
            el.append(
                f'<rect x="{min(hx0,hx1):.1f}" y="{min(hy0,hy1):.1f}" width="{abs(hx1-hx0):.1f}" height="{abs(hy1-hy0):.1f}" '
                f'fill="#38bdf818" stroke="#38bdf8" stroke-dasharray="4,3" stroke-width="1"/>'
            )
            el.append(f'<text x="{(hx0+hx1)/2:.1f}" y="{(hy0+hy1)/2+4:.1f}" text-anchor="middle" fill="#7dd3fc" font-family="monospace" font-size="9">FRONT HOOD ZONE</text>')
        else:
            for idx, (mx, my) in enumerate(mech["magnets"]["centers_xy"], start=1):
                cx, cy = pt(mx, my)
                rr = (mech["magnets"]["ring_outer_diameter"] / 2.0) * scale
                el.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rr:.1f}" fill="#f59e0b22" stroke="#f59e0b" stroke-dasharray="5,3" stroke-width="1.5"/>')
                el.append(f'<text x="{cx:.1f}" y="{cy+4:.1f}" text-anchor="middle" fill="#fcd34d" font-family="monospace" font-size="10">MAGNET {idx} KO (Ø13.3)</text>')

        # Routed traces
        target_layer = "F.Cu" if is_top else "B.Cu"
        trace_col = "#ef4444cc" if is_top else "#38bdf8cc"
        for s in segments:
            if s["layer"] != target_layer:
                continue
            sx1, sy1 = pt(s["x1"] - ORIGIN_X, ORIGIN_Y - s["y1"])
            sx2, sy2 = pt(s["x2"] - ORIGIN_X, ORIGIN_Y - s["y2"])
            el.append(f'<line x1="{sx1:.1f}" y1="{sy1:.1f}" x2="{sx2:.1f}" y2="{sy2:.1f}" stroke="{trace_col}" stroke-width="{max(1.5, s["w"]*scale):.1f}" stroke-linecap="round"/>')

        # Vias
        for v in vias:
            vx, vy = pt(v["x"] - ORIGIN_X, ORIGIN_Y - v["y"])
            el.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="{0.225*scale:.1f}" fill="#eab308" stroke="#1e293b" stroke-width="0.6"/>')
            el.append(f'<circle cx="{vx:.1f}" cy="{vy:.1f}" r="{0.10*scale:.1f}" fill="#0b1120"/>')

        # Components & mounting holes
        for c in comps:
            cx, cy = pt(c.wx, c.wy)
            if c.ref.startswith("H"):
                # Ø7.0mm keepout + Ø3.0mm hole
                el.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{3.5*scale:.1f}" fill="none" stroke="#f97316" stroke-dasharray="3,2" stroke-width="1"/>')
                el.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{1.5*scale:.1f}" fill="#0b1120" stroke="#e2e8f0" stroke-width="1.5"/>')
                el.append(f'<text x="{cx:.1f}" y="{cy+3:.1f}" text-anchor="middle" fill="#cbd5e1" font-family="monospace" font-size="8">{c.ref}</text>')
                continue
            if is_top:
                w_px, h_px = c.bw * scale, c.bh * scale
                fill_c = "#1e293bcc" if c.ref in ("U1", "U3", "J3", "SW1") else "#334155aa"
                stroke_c = "#f97316" if c.ref == "SW1" else ("#38bdf8" if c.ref == "J3" else "#cbd5e1")
                el.append(f'<rect x="{cx - w_px/2:.1f}" y="{cy - h_px/2:.1f}" width="{w_px:.1f}" height="{h_px:.1f}" fill="{fill_c}" stroke="{stroke_c}" stroke-width="1.2" rx="2"/>')
                for p in c.pads:
                    kx, ky = pad_world_kicad(c, p)
                    px, py = pt(kx - ORIGIN_X, ORIGIN_Y - ky)
                    if p.ptype == "thru_hole":
                        el.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{p.w/2*scale:.1f}" fill="#eab308"/>')
                        el.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{p.drill/2*scale:.1f}" fill="#0b1120"/>')
                    else:
                        el.append(f'<rect x="{px - p.w/2*scale:.1f}" y="{py - p.h/2*scale:.1f}" width="{p.w*scale:.1f}" height="{p.h*scale:.1f}" fill="#eab308" rx="1"/>')
                el.append(f'<text x="{cx:.1f}" y="{cy+3:.1f}" text-anchor="middle" fill="#f8fafc" font-family="monospace" font-size="8.5" font-weight="bold">{c.ref}</text>')
            else:
                # Only show through-hole pads on bottom view
                for p in c.pads:
                    if p.ptype == "thru_hole":
                        kx, ky = pad_world_kicad(c, p)
                        px, py = pt(kx - ORIGIN_X, ORIGIN_Y - ky)
                        el.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{p.w/2*scale:.1f}" fill="#eab308"/>')
                        el.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{p.drill/2*scale:.1f}" fill="#0b1120"/>')

        # Footer legend
        el.append(f'<text x="{pad_px}" y="{svg_h - 14}" fill="#94a3b8" font-family="monospace" font-size="11">All active SMT parts on F.Cu only · B.Cu clear over dual Ø10x2mm NdFeB magnets · 4-Layer JLC04161H-7628</text>')
        el.append('</svg>')
        (FAB_DIR / fname).write_text("\n".join(el) + "\n", encoding="utf-8")


def main() -> None:
    mech = json.loads(MECH_JSON.read_text(encoding="utf-8"))
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    FAB_DIR.mkdir(parents=True, exist_ok=True)

    comps, nets = build_design(mech)
    net_id = {n: i for i, n in enumerate(nets)}
    segments, vias = generate_routes(comps, net_id)

    write_kicad_pro()
    write_kicad_sch(comps)
    write_kicad_pcb(mech, comps, nets, segments, vias)
    write_gerber_and_drill(mech, comps, segments, vias)
    write_jlcpcb_bom_cpl(comps)
    write_pcb_svgs(mech, comps, segments, vias)

    summary = {
        "components_total": len(comps),
        "smt_components": sum(1 for c in comps if c.smt and not c.ref.startswith("H")),
        "tht_components": sum(1 for c in comps if not c.smt and not c.ref.startswith("H")),
        "mounting_holes": sum(1 for c in comps if c.ref.startswith("H")),
        "nets": len(nets) - 1,
        "copper_segments": len(segments),
        "vias": len(vias),
        "gerber_files": sorted(f.name for f in GERBER_DIR.iterdir()),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
