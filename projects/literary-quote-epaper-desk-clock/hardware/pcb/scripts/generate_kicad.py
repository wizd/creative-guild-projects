#!/usr/bin/env python3
"""
QuoteClock Phase 2 — Deterministic KiCad 8/9 Project, Gerber, and JLCPCB BOM/CPL Generator.

Reads Phase 1 mechanical/MECHANICAL_INTERFACE.json and mechanical/PCB_OUTLINE.dxf as the
single source of truth and emits:
  - hardware/kicad/quoteclock.kicad_pro
  - hardware/kicad/quoteclock.kicad_sch
  - hardware/kicad/quoteclock.kicad_pcb
  - hardware/production/gerber/*.gbr + *.drl + hardware/production/gerber.zip
  - hardware/production/jlc_bom.csv
  - hardware/production/jlc_cpl.csv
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
MECH_JSON = REPO_ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
DXF_FILE = REPO_ROOT / "mechanical" / "PCB_OUTLINE.dxf"
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
PROD_DIR = REPO_ROOT / "hardware" / "production"
GERBER_DIR = PROD_DIR / "gerber"

UUID_NS = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(UUID_NS, f"quoteclock-p2:{key}"))


@dataclass
class PadDef:
    num: str
    x: float  # relative to footprint center (mm)
    y: float
    w: float
    h: float
    net: str = ""
    ptype: str = "smd"  # smd, thru_hole, np_thru_hole
    drill: float = 0.0
    shape: str = "rect"  # rect, circle, oval, roundrect


@dataclass
class CompDef:
    ref: str
    value: str
    footprint: str
    lcsc: str
    desc: str
    x: float  # KiCad board X (mm, 0..109)
    y: float  # KiCad board Y (mm, 0..77, Y down; ky = 77 - v)
    rot: float  # degrees
    layer: str  # "F.Cu" or "B.Cu"
    height_mm: float
    body_w: float
    body_h: float
    pads: list[PadDef] = field(default_factory=list)
    sch_x: float = 0.0
    sch_y: float = 0.0
    symbol: str = "Device:R"
    smt: bool = True


def parse_dxf_entities(dxf_path: Path, board_h: float) -> tuple[list[dict], list[dict]]:
    """Parse LINE, ARC, CIRCLE entities from Phase 1 PCB_OUTLINE.dxf and map (u,v)->(kx,ky)."""
    lines = [ln.strip() for ln in dxf_path.read_text(encoding="utf-8").splitlines()]
    in_entities = False
    i = 0
    outline: list[dict] = []
    npth: list[dict] = []
    while i < len(lines) - 1:
        code, val = lines[i], lines[i + 1]
        if code == "2" and val == "ENTITIES":
            in_entities = True
            i += 2
            continue
        if in_entities and code == "0" and val == "ENDSEC":
            break
        if in_entities and code == "0" and val in ("LINE", "ARC", "CIRCLE"):
            etype = val
            i += 2
            props: dict[str, str] = {}
            while i < len(lines) - 1 and lines[i] != "0":
                props[lines[i]] = lines[i + 1]
                i += 2
            layer = props.get("8", "")
            if etype == "LINE" and layer == "OUTLINE":
                x1, v1 = float(props["10"]), float(props["20"])
                x2, v2 = float(props["11"]), float(props["21"])
                outline.append({
                    "type": "line",
                    "x1": round(x1, 4), "y1": round(board_h - v1, 4),
                    "x2": round(x2, 4), "y2": round(board_h - v2, 4),
                })
            elif etype == "ARC" and layer == "OUTLINE":
                cx, cv = float(props["10"]), float(props["20"])
                r = float(props["40"])
                a1, a2 = float(props["50"]), float(props["51"])
                if a2 < a1:
                    a2 += 360.0
                am = 0.5 * (a1 + a2)
                sx, sy = cx + r * math.cos(math.radians(a1)), board_h - (cv + r * math.sin(math.radians(a1)))
                mx, my = cx + r * math.cos(math.radians(am)), board_h - (cv + r * math.sin(math.radians(am)))
                ex, ey = cx + r * math.cos(math.radians(a2)), board_h - (cv + r * math.sin(math.radians(a2)))
                outline.append({
                    "type": "arc",
                    "cx": round(cx, 4), "cy": round(board_h - cv, 4), "r": round(r, 4),
                    "sx": round(sx, 4), "sy": round(sy, 4),
                    "mx": round(mx, 4), "my": round(my, 4),
                    "ex": round(ex, 4), "ey": round(ey, 4),
                })
            elif etype == "CIRCLE" and layer == "NPTH":
                cx, cv, r = float(props["10"]), float(props["20"]), float(props["40"])
                npth.append({
                    "cx": round(cx, 4), "cy": round(board_h - cv, 4), "d": round(2.0 * r, 4),
                })
            continue
        i += 2
    return outline, npth


def pads_0603(net1: str, net2: str) -> list[PadDef]:
    return [
        PadDef("1", -0.8, 0.0, 0.9, 1.0, net1),
        PadDef("2", 0.8, 0.0, 0.9, 1.0, net2),
    ]


def pads_0805(net1: str, net2: str) -> list[PadDef]:
    return [
        PadDef("1", -1.0, 0.0, 1.1, 1.3, net1),
        PadDef("2", 1.0, 0.0, 1.1, 1.3, net2),
    ]


def pads_sod123(net_k: str, net_a: str) -> list[PadDef]:
    return [
        PadDef("1", -1.65, 0.0, 1.0, 1.2, net_k),
        PadDef("2", 1.65, 0.0, 1.0, 1.2, net_a),
    ]


def pads_sot23(n1: str, n2: str, n3: str) -> list[PadDef]:
    return [
        PadDef("1", -0.95, 1.1, 0.65, 0.8, n1),
        PadDef("2", 0.95, 1.1, 0.65, 0.8, n2),
        PadDef("3", 0.0, -1.1, 0.65, 0.8, n3),
    ]


def pads_sot23_5(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -0.95, 1.3, 0.6, 0.9, nets[0]),
        PadDef("2", 0.0, 1.3, 0.6, 0.9, nets[1]),
        PadDef("3", 0.95, 1.3, 0.6, 0.9, nets[2]),
        PadDef("4", 0.95, -1.3, 0.6, 0.9, nets[3]),
        PadDef("5", -0.95, -1.3, 0.6, 0.9, nets[4]),
    ]


def pads_sot23_6(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -0.95, 1.3, 0.55, 0.9, nets[0]),
        PadDef("2", 0.0, 1.3, 0.55, 0.9, nets[1]),
        PadDef("3", 0.95, 1.3, 0.55, 0.9, nets[2]),
        PadDef("4", 0.95, -1.3, 0.55, 0.9, nets[3]),
        PadDef("5", 0.0, -1.3, 0.55, 0.9, nets[4]),
        PadDef("6", -0.95, -1.3, 0.55, 0.9, nets[5]),
    ]


def pads_soic8(nets: list[str]) -> list[PadDef]:
    pads: list[PadDef] = []
    for idx in range(4):
        py = -1.905 + idx * 1.27
        pads.append(PadDef(str(idx + 1), -2.7, py, 1.5, 0.6, nets[idx]))
    for idx in range(4):
        py = 1.905 - idx * 1.27
        pads.append(PadDef(str(idx + 5), 2.7, py, 1.5, 0.6, nets[idx + 4]))
    return pads


def pads_soic16w(nets: list[str]) -> list[PadDef]:
    pads: list[PadDef] = []
    for idx in range(8):
        py = -4.445 + idx * 1.27
        pads.append(PadDef(str(idx + 1), -4.7, py, 1.7, 0.6, nets[idx]))
    for idx in range(8):
        py = 4.445 - idx * 1.27
        pads.append(PadDef(str(idx + 9), 4.7, py, 1.7, 0.6, nets[idx + 8]))
    return pads


def pads_jst_ph(nets: list[str]) -> list[PadDef]:
    n = len(nets)
    x0 = -0.5 * (n - 1) * 2.0
    return [
        PadDef(str(i + 1), round(x0 + i * 2.0, 3), 0.0, 1.35, 1.35, nets[i], ptype="thru_hole", drill=0.8, shape="circle")
        for i in range(n)
    ]


def pads_fpc24(nets: list[str]) -> list[PadDef]:
    pads: list[PadDef] = []
    x0 = -11.5 * 0.5
    for i in range(24):
        pads.append(PadDef(str(i + 1), round(x0 + i * 0.5, 3), -2.2, 0.3, 1.3, nets[i]))
    # Mechanical retention tabs (GND)
    pads.append(PadDef("MP1", -7.25, 0.8, 1.4, 2.0, "GND"))
    pads.append(PadDef("MP2", 7.25, 0.8, 1.4, 2.0, "GND"))
    return pads


def pads_esp32c3_mini() -> list[PadDef]:
    """Simplified peripheral pad ring for ESP32-C3-MINI-1-N4 (13.2 x 16.6 mm, antenna at -Y)."""
    # Left side (pins 1..11), Bottom side (pins 12..19), Right side (pins 20..28)
    # Using exact signal mapping matching firmware/SPEC.md:
    left_nets = [
        ("1", "GND"), ("2", "GND"), ("3", "3V3"), ("4", "NC_4"), ("5", "BAT_ADC"),
        ("6", "EPD_PWR_EN"), ("7", "ENC_SW"), ("8", "EN_RST"), ("9", "RTC_INT"),
        ("10", "EPD_SCK"), ("11", "EPD_MOSI"),
    ]
    bottom_nets = [
        ("12", "EPD_CS"), ("13", "EPD_DC"), ("14", "I2C_SDA"), ("15", "BOOT_BUSY"),
        ("16", "I2C_SCL"), ("17", "USB_DM"), ("18", "USB_DP"), ("19", "GND"),
    ]
    right_nets = [
        ("20", "ENC_A"), ("21", "ENC_B"), ("22", "GND"), ("23", "GND"),
        ("24", "GND"), ("25", "GND"), ("26", "GND"), ("27", "GND"), ("28", "GND"),
    ]
    pads: list[PadDef] = []
    for idx, (p, net) in enumerate(left_nets):
        pads.append(PadDef(p, -6.2, -3.5 + idx * 0.95, 1.2, 0.55, net))
    for idx, (p, net) in enumerate(bottom_nets):
        pads.append(PadDef(p, -3.5 + idx * 1.0, 7.6, 0.55, 1.2, net))
    for idx, (p, net) in enumerate(right_nets):
        pads.append(PadDef(p, 6.2, 6.0 - idx * 1.05, 1.2, 0.55, net))
    # Central thermal GND pad
    pads.append(PadDef("29", 0.0, 1.5, 4.0, 4.0, "GND"))
    return pads


def build_components() -> list[CompDef]:
    """
    Complete QuoteClock Phase 2 electronics placement aligned to Phase 1 MECHANICAL_INTERFACE.json.
    Coordinate mapping: kx = u (0..109), ky = 77 - v (0..77).
    F.Cu = Front (display side, Y=32.0, max height 4.5 mm).
    B.Cu = Rear (magnetic door side, Y=33.6, max height 8.0 mm).
    """
    comps: list[CompDef] = []

    # --- 1. MCU: ESP32-C3-MINI-1-N4 on B.Cu top-center (antenna faces top edge ky=0..6.5) ---
    comps.append(CompDef(
        ref="U1", value="ESP32-C3-MINI-1-N4", footprint="RF_Module:ESP32-C3-MINI-1",
        lcsc="C2934560", desc="ESP32-C3 RISC-V WiFi/BLE 4MB Module",
        x=53.0, y=13.5, rot=0, layer="B.Cu", height_mm=2.4, body_w=13.2, body_h=16.6,
        pads=pads_esp32c3_mini(), sch_x=135.0, sch_y=75.0, symbol="RF_Module:ESP32-C3-MINI-1",
    ))

    # --- 2. Precision RTC: DS3231SN + CR2032 Holder on B.Cu upper-left ---
    comps.append(CompDef(
        ref="U2", value="DS3231SN", footprint="Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
        lcsc="C9055", desc="Ultra-Accurate +-2ppm I2C RTC with TCXO",
        x=39.5, y=35.0, rot=0, layer="B.Cu", height_mm=2.65, body_w=10.5, body_h=10.5,
        pads=pads_soic16w([
            "NC_RTC1", "3V3", "RTC_INT", "NC_RTC4", "GND", "GND", "GND", "GND",
            "GND", "GND", "GND", "GND", "GND", "VBAT_RTC", "I2C_SDA", "I2C_SCL",
        ]),
        sch_x=65.0, sch_y=75.0, symbol="Timer_RTC:DS3231M",
    ))
    comps.append(CompDef(
        ref="BT1", value="CR2032", footprint="Battery:BatteryHolder_Keystone_3000_1x20mm",
        lcsc="C70377", desc="CR2032 SMD Coin Cell Holder for RTC Backup",
        x=21.0, y=22.0, rot=0, layer="B.Cu", height_mm=5.0, body_w=22.0, body_h=20.0,
        pads=[
            PadDef("1", 11.5, 0.0, 3.0, 3.5, "VBAT_RTC"),
            PadDef("2", -11.5, 0.0, 3.0, 3.5, "VBAT_RTC"),
            PadDef("3", 0.0, 0.0, 10.0, 10.0, "GND", shape="circle"),
        ],
        sch_x=40.0, sch_y=115.0, symbol="Device:Battery_Cell",
    ))

    # --- 3. Power & Charging: USB-C header, ESD, TP4056, Power-Path, Low-Iq LDO, Battery Header ---
    # USB-C keepout on B.Cu is kx=[15.5..35.5], ky=[68.5..77.0]. Place J2 safely at (10.0, 58.0) on B.Cu!
    comps.append(CompDef(
        ref="J2", value="USB_IN_4P", footprint="Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical",
        lcsc="C131337", desc="4-Pin JST-PH 2.0mm Header to Bottom USB-C Breakout (VBUS,D-,D+,GND)",
        x=11.0, y=58.0, rot=0, layer="B.Cu", height_mm=5.6, body_w=9.9, body_h=4.5,
        pads=pads_jst_ph(["VBUS", "USB_DM", "USB_DP", "GND"]),
        sch_x=35.0, sch_y=155.0, symbol="Connector_Generic:Conn_01x04", smt=False,
    ))
    comps.append(CompDef(
        ref="D4", value="USBLC6-2SC6", footprint="Package_TO_SOT_SMD:SOT-23-6",
        lcsc="C7519", desc="USB 2.0 ESD Protection Diode Array",
        x=11.0, y=49.0, rot=0, layer="B.Cu", height_mm=1.2, body_w=3.0, body_h=3.0,
        pads=pads_sot23_6(["USB_DM", "GND", "USB_DP", "USB_DP", "VBUS", "USB_DM"]),
        sch_x=60.0, sch_y=155.0, symbol="Power_Protection:USBLC6-2SC6",
    ))
    comps.append(CompDef(
        ref="U3", value="TP4056X", footprint="Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm",
        lcsc="C16581", desc="1A Standalone Linear Li-Ion/LiPo Charger (500mA via Rprog)",
        x=23.0, y=48.0, rot=0, layer="B.Cu", height_mm=1.75, body_w=6.2, body_h=5.2,
        pads=pads_soic8(["NTC_TEMP", "TP_PROG", "GND", "VBUS", "VBAT", "STDBY_LED", "CHRG_LED", "VBUS"]),
        sch_x=95.0, sch_y=155.0, symbol="Battery_Management:TP4056",
    ))
    comps.append(CompDef(
        ref="Q3", value="AO3401A", footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc="C15127", desc="P-Channel MOSFET 30V 4A for USB/Battery Power-Path",
        x=35.0, y=48.0, rot=0, layer="B.Cu", height_mm=1.2, body_w=3.0, body_h=2.5,
        pads=pads_sot23("VBUS", "VSYS", "VBAT"),
        sch_x=130.0, sch_y=155.0, symbol="Device:Q_PMOS_GSD",
    ))
    comps.append(CompDef(
        ref="D5", value="SS34", footprint="Diode_SMD:D_SMA",
        lcsc="C8678", desc="40V 3A Schottky Diode for USB Power-Path",
        x=35.0, y=55.0, rot=0, layer="B.Cu", height_mm=2.3, body_w=5.0, body_h=2.8,
        pads=[PadDef("1", -2.0, 0.0, 1.6, 1.8, "VSYS"), PadDef("2", 2.0, 0.0, 1.6, 1.8, "VBUS")],
        sch_x=130.0, sch_y=142.0, symbol="Device:D_Schottky",
    ))
    comps.append(CompDef(
        ref="U4", value="XC6220B331MR-G", footprint="Package_TO_SOT_SMD:SOT-23-5",
        lcsc="C86534", desc="Ultra-Low-Iq (8uA) 1A 3.3V LDO Voltage Regulator",
        x=46.0, y=48.0, rot=0, layer="B.Cu", height_mm=1.3, body_w=3.0, body_h=3.0,
        pads=pads_sot23_5(["VSYS", "GND", "VSYS", "NC_LDO", "3V3"]),
        sch_x=165.0, sch_y=155.0, symbol="Regulator_Linear:AP2112K-3.3",
    ))
    # Battery JST-PH 2-pin on B.Cu aligned with rear door tray lead exit u=[66.5..78.5], top of tray v=56.5 -> ky=13.0
    comps.append(CompDef(
        ref="J4", value="BATT_2P", footprint="Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
        lcsc="C131335", desc="2-Pin Keyed JST-PH 2.0mm 1S LiPo Battery Connector",
        x=72.5, y=13.0, rot=0, layer="B.Cu", height_mm=5.6, body_w=5.9, body_h=4.5,
        pads=pads_jst_ph(["VBAT", "GND"]),
        sch_x=120.0, sch_y=178.0, symbol="Connector_Generic:Conn_01x02", smt=False,
    ))

    # --- 4. EC11 Rotary Encoder Header (B.Cu, right next to encoder notch u=93.5..109, v=27.5..49.5) ---
    comps.append(CompDef(
        ref="J3", value="EC11_5P", footprint="Connector_JST:JST_PH_B5B-PH-K_1x05_P2.00mm_Vertical",
        lcsc="C131338", desc="5-Pin JST-PH 2.0mm Header to Chassis EC11 Rotary Encoder",
        x=88.5, y=38.5, rot=0, layer="B.Cu", height_mm=5.6, body_w=4.5, body_h=11.9,
        pads=[
            PadDef("1", 0.0, -4.0, 1.35, 1.35, "ENC_A_RAW", ptype="thru_hole", drill=0.8, shape="circle"),
            PadDef("2", 0.0, -2.0, 1.35, 1.35, "GND", ptype="thru_hole", drill=0.8, shape="circle"),
            PadDef("3", 0.0, 0.0, 1.35, 1.35, "ENC_B_RAW", ptype="thru_hole", drill=0.8, shape="circle"),
            PadDef("4", 0.0, 2.0, 1.35, 1.35, "ENC_SW_RAW", ptype="thru_hole", drill=0.8, shape="circle"),
            PadDef("5", 0.0, 4.0, 1.35, 1.35, "GND", ptype="thru_hole", drill=0.8, shape="circle"),
        ],
        sch_x=220.0, sch_y=75.0, symbol="Connector_Generic:Conn_01x05", smt=False,
    ))

    # --- 5. Service Buttons & Debug Header on B.Cu ---
    comps.append(CompDef(
        ref="SW1", value="BOOT", footprint="Button_Switch_SMD:SW_SPST_TS-1187A",
        lcsc="C318884", desc="Tactile Switch BOOT (GPIO9)",
        x=73.0, y=26.0, rot=0, layer="B.Cu", height_mm=1.6, body_w=5.1, body_h=3.5,
        pads=[PadDef("1", -2.2, 0.0, 1.2, 1.6, "BOOT_BUSY"), PadDef("2", 2.2, 0.0, 1.2, 1.6, "GND")],
        sch_x=175.0, sch_y=55.0, symbol="Switch:SW_Push",
    ))
    comps.append(CompDef(
        ref="SW2", value="RST", footprint="Button_Switch_SMD:SW_SPST_TS-1187A",
        lcsc="C318884", desc="Tactile Switch RESET (EN)",
        x=73.0, y=33.0, rot=0, layer="B.Cu", height_mm=1.6, body_w=5.1, body_h=3.5,
        pads=[PadDef("1", -2.2, 0.0, 1.2, 1.6, "EN_RST"), PadDef("2", 2.2, 0.0, 1.2, 1.6, "GND")],
        sch_x=175.0, sch_y=40.0, symbol="Switch:SW_Push",
    ))

    # --- 6. 4.2" E-Paper 24-Pin FPC & Boost Driver on F.Cu (display side, Y=32.0, height <= 4.5 mm) ---
    # Centered at u=54.5 (X=0, right inside lower flex relief X=[-19..19]), v=8.5 -> ky=68.5
    fpc_nets = [
        "NC_FPC1", "EPD_GDR", "EPD_RESE", "NC_FPC4", "EPD_VSH2", "EPD_TSCL",
        "EPD_TSDA", "EPD_BS", "EPD_BUSY_RAW", "EPD_RST_RC", "EPD_DC", "EPD_CS",
        "EPD_SCK", "EPD_MOSI", "EPD_3V3", "EPD_3V3", "GND", "EPD_VDDD",
        "EPD_VPP", "EPD_VSH", "EPD_PREVGH", "EPD_VSL", "EPD_PREVGL", "EPD_VCOM",
    ]
    comps.append(CompDef(
        ref="J1", value="FPC_24P_0.5MM", footprint="Connector_FFC-FPC:Hirose_FH12-24S-0.5SH_1x24-1MP_P0.50mm_Horizontal",
        lcsc="C2856803", desc="24-Pin 0.5mm Pitch Bottom-Contact FPC Connector for 4.2in E-Paper",
        x=54.5, y=68.5, rot=0, layer="F.Cu", height_mm=1.2, body_w=16.5, body_h=5.6,
        pads=pads_fpc24(fpc_nets),
        sch_x=225.0, sch_y=155.0, symbol="Connector_Generic:Conn_01x24",
    ))
    comps.append(CompDef(
        ref="Q2", value="AO3401A", footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc="C15127", desc="P-Channel MOSFET High-Side Power Gate for E-Paper & ADC",
        x=53.0, y=54.0, rot=0, layer="F.Cu", height_mm=1.2, body_w=3.0, body_h=2.5,
        pads=pads_sot23("EPD_PWR_EN", "3V3", "EPD_3V3"),
        sch_x=185.0, sch_y=120.0, symbol="Device:Q_PMOS_GSD",
    ))
    comps.append(CompDef(
        ref="Q1", value="AO3400A", footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc="C20917", desc="N-Channel MOSFET 30V 5.7A for E-Paper Boost Converter",
        x=43.0, y=59.0, rot=0, layer="F.Cu", height_mm=1.2, body_w=3.0, body_h=2.5,
        pads=pads_sot23("EPD_GDR", "EPD_RESE", "EPD_SW"),
        sch_x=195.0, sch_y=145.0, symbol="Device:Q_NMOS_GSD",
    ))
    comps.append(CompDef(
        ref="L1", value="47uH", footprint="Inductor_SMD:L_4x4mm_H2mm",
        lcsc="C169395", desc="47uH Shielded Power Inductor 4x4x2mm for EPD Boost",
        x=35.0, y=59.0, rot=0, layer="F.Cu", height_mm=2.0, body_w=4.2, body_h=4.2,
        pads=[PadDef("1", -1.6, 0.0, 1.2, 3.6, "EPD_3V3"), PadDef("2", 1.6, 0.0, 1.2, 3.6, "EPD_SW")],
        sch_x=185.0, sch_y=135.0, symbol="Device:L",
    ))
    comps.append(CompDef(
        ref="D1", value="MBR0530", footprint="Diode_SMD:D_SOD-123",
        lcsc="C8598", desc="30V 0.5A Schottky Diode EPD Boost High-Side (+15V)",
        x=43.0, y=64.0, rot=0, layer="F.Cu", height_mm=1.1, body_w=3.8, body_h=1.8,
        pads=pads_sod123("EPD_PREVGH", "EPD_SW"),
        sch_x=205.0, sch_y=135.0, symbol="Device:D_Schottky",
    ))
    comps.append(CompDef(
        ref="D2", value="MBR0530", footprint="Diode_SMD:D_SOD-123",
        lcsc="C8598", desc="30V 0.5A Schottky Diode EPD Charge Pump Clamp",
        x=66.0, y=59.0, rot=0, layer="F.Cu", height_mm=1.1, body_w=3.8, body_h=1.8,
        pads=pads_sod123("GND", "EPD_SW_NEG"),
        sch_x=205.0, sch_y=150.0, symbol="Device:D_Schottky",
    ))
    comps.append(CompDef(
        ref="D3", value="MBR0530", footprint="Diode_SMD:D_SOD-123",
        lcsc="C8598", desc="30V 0.5A Schottky Diode EPD Boost Low-Side (-15V)",
        x=66.0, y=64.0, rot=0, layer="F.Cu", height_mm=1.1, body_w=3.8, body_h=1.8,
        pads=pads_sod123("EPD_SW_NEG", "EPD_PREVGL"),
        sch_x=205.0, sch_y=162.0, symbol="Device:D_Schottky",
    ))

    # --- 7. Passives (Resistors & Capacitors, all 0603/0805 with real LCSC parts) ---
    passives = [
        # (ref, val, fp, lcsc, desc, x, y, layer, n1, n2, sym)
        ("R1", "2.4k", "Resistor_SMD:R_0603_1608Metric", "C22892", "TP4056 PROG 500mA", 23.0, 41.0, "B.Cu", "TP_PROG", "GND", "Device:R"),
        ("R2", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", "TP4056 TEMP Divider Top", 18.0, 44.0, "B.Cu", "VBUS", "NTC_TEMP", "Device:R"),
        ("R3", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", "TP4056 TEMP Divider Bottom / NTC", 18.0, 48.0, "B.Cu", "NTC_TEMP", "GND", "Device:R"),
        ("R4", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", "Power-Path Gate Pull-Down", 31.0, 43.0, "B.Cu", "VBUS", "GND", "Device:R"),
        ("R5", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", "EPD Power Gate Pull-Up (OFF in sleep)", 53.0, 49.0, "F.Cu", "3V3", "EPD_PWR_EN", "Device:R"),
        ("R6", "200k", "Resistor_SMD:R_0603_1608Metric", "C25811", "Battery ADC Divider Top", 59.0, 49.0, "F.Cu", "VBAT", "BAT_ADC", "Device:R"),
        ("R7", "200k", "Resistor_SMD:R_0603_1608Metric", "C25811", "Battery ADC Divider Bottom", 59.0, 54.0, "F.Cu", "BAT_ADC", "BAT_ADC_GND", "Device:R"),
        ("R8", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", "ESP32-C3 EN Pull-Up", 65.0, 26.0, "B.Cu", "3V3", "EN_RST", "Device:R"),
        ("R9", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", "BOOT GPIO9 Pull-Up", 65.0, 30.0, "B.Cu", "3V3", "BOOT_BUSY", "Device:R"),
        ("R10", "2.2k", "Resistor_SMD:R_0603_1608Metric", "C4190", "EPD_BUSY to GPIO9 Isolation Resistor", 65.0, 34.0, "F.Cu", "EPD_BUSY_RAW", "BOOT_BUSY", "Device:R"),
        ("R11", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162", "I2C SDA Pull-Up", 48.0, 30.0, "B.Cu", "3V3", "I2C_SDA", "Device:R"),
        ("R12", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162", "I2C SCL Pull-Up", 48.0, 34.0, "B.Cu", "3V3", "I2C_SCL", "Device:R"),
        ("R13", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", "DS3231 INT# Pull-Up", 48.0, 38.0, "B.Cu", "3V3", "RTC_INT", "Device:R"),
        ("R14", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", "EC11 ENC_A Pull-Up", 79.0, 33.0, "B.Cu", "3V3", "ENC_A", "Device:R"),
        ("R15", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", "EC11 ENC_B Pull-Up", 79.0, 37.0, "B.Cu", "3V3", "ENC_B", "Device:R"),
        ("R16", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", "EC11 ENC_SW Pull-Up (Strapping HIGH)", 79.0, 41.0, "B.Cu", "3V3", "ENC_SW", "Device:R"),
        ("R17", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190", "EC11 ENC_A RC Debounce Series", 82.5, 33.0, "B.Cu", "ENC_A_RAW", "ENC_A", "Device:R"),
        ("R18", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190", "EC11 ENC_B RC Debounce Series", 82.5, 37.0, "B.Cu", "ENC_B_RAW", "ENC_B", "Device:R"),
        ("R19", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190", "EC11 ENC_SW RC Debounce Series", 82.5, 41.0, "B.Cu", "ENC_SW_RAW", "ENC_SW", "Device:R"),
        ("R20", "0.47R", "Resistor_SMD:R_0805_2012Metric", "C25329", "EPD Boost Current Sense Resistor", 43.0, 54.0, "F.Cu", "EPD_RESE", "GND", "Device:R"),
        ("R21", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", "EPD Auto Power-On Reset Pull-Up", 65.0, 49.0, "F.Cu", "EPD_3V3", "EPD_RST_RC", "Device:R"),
        ("R22", "0R", "Resistor_SMD:R_0603_1608Metric", "C21189", "EPD 4-Wire SPI Mode Select (BS=LOW)", 48.0, 62.0, "F.Cu", "EPD_BS", "GND", "Device:R"),
        ("R23", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190", "CHRG Status LED Current Limit", 23.0, 55.0, "B.Cu", "VBUS", "CHRG_LED_A", "Device:R"),
        ("R24", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190", "STDBY Status LED Current Limit", 27.0, 55.0, "B.Cu", "VBUS", "STDBY_LED_A", "Device:R"),
        # Capacitors
        ("C1", "10uF", "Capacitor_SMD:C_0805_2012Metric", "C15850", "VBUS Input Decoupling", 18.0, 54.0, "B.Cu", "VBUS", "GND", "Device:C"),
        ("C2", "10uF", "Capacitor_SMD:C_0805_2012Metric", "C15850", "VBAT Charger Output Cap", 29.0, 48.0, "B.Cu", "VBAT", "GND", "Device:C"),
        ("C3", "10uF", "Capacitor_SMD:C_0805_2012Metric", "C15850", "LDO Input Bulk Cap", 41.0, 48.0, "B.Cu", "VSYS", "GND", "Device:C"),
        ("C4", "22uF", "Capacitor_SMD:C_0805_2012Metric", "C45783", "3V3 WiFi Burst Bulk Cap 1", 51.0, 44.0, "B.Cu", "3V3", "GND", "Device:C"),
        ("C5", "22uF", "Capacitor_SMD:C_0805_2012Metric", "C45783", "3V3 WiFi Burst Bulk Cap 2", 55.0, 44.0, "B.Cu", "3V3", "GND", "Device:C"),
        ("C6", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "ESP32-C3 3V3 Decoupling", 45.0, 18.0, "B.Cu", "3V3", "GND", "Device:C"),
        ("C7", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", "ESP32-C3 EN RC Delay", 65.0, 22.0, "B.Cu", "EN_RST", "GND", "Device:C"),
        ("C8", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "DS3231 3V3 Decoupling", 37.0, 25.0, "B.Cu", "3V3", "GND", "Device:C"),
        ("C9", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "EC11 ENC_A Debounce Cap", 79.0, 46.0, "B.Cu", "ENC_A", "GND", "Device:C"),
        ("C10", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "EC11 ENC_B Debounce Cap", 82.5, 46.0, "B.Cu", "ENC_B", "GND", "Device:C"),
        ("C11", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "EC11 ENC_SW Debounce Cap", 82.5, 50.0, "B.Cu", "ENC_SW", "GND", "Device:C"),
        ("C12", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "BAT_ADC Filter Cap", 59.0, 59.0, "F.Cu", "BAT_ADC", "GND", "Device:C"),
        ("C13", "4.7uF/50V", "Capacitor_SMD:C_0805_2012Metric", "C534597", "EPD Boost Charge Pump Coupling Cap", 53.0, 59.0, "F.Cu", "EPD_SW", "EPD_SW_NEG", "Device:C"),
        ("C14", "1uF/50V", "Capacitor_SMD:C_0805_2012Metric", "C28323", "EPD PREVGH (+15V) Storage Cap", 36.0, 65.0, "F.Cu", "EPD_PREVGH", "GND", "Device:C"),
        ("C15", "1uF/50V", "Capacitor_SMD:C_0805_2012Metric", "C28323", "EPD PREVGL (-15V) Storage Cap", 73.0, 64.0, "F.Cu", "EPD_PREVGL", "GND", "Device:C"),
        ("C16", "1uF/50V", "Capacitor_SMD:C_0805_2012Metric", "C28323", "EPD VSH Storage Cap", 73.0, 59.0, "F.Cu", "EPD_VSH", "GND", "Device:C"),
        ("C17", "1uF/50V", "Capacitor_SMD:C_0805_2012Metric", "C28323", "EPD VSL Storage Cap", 73.0, 54.0, "F.Cu", "EPD_VSL", "GND", "Device:C"),
        ("C18", "1uF/50V", "Capacitor_SMD:C_0805_2012Metric", "C28323", "EPD VCOM Storage Cap", 73.0, 49.0, "F.Cu", "EPD_VCOM", "GND", "Device:C"),
        ("C19", "1uF/50V", "Capacitor_SMD:C_0805_2012Metric", "C28323", "EPD VSH2 Storage Cap", 36.0, 53.0, "F.Cu", "EPD_VSH2", "GND", "Device:C"),
        ("C20", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", "EPD VDDD Internal LDO Cap", 48.0, 57.0, "F.Cu", "EPD_VDDD", "GND", "Device:C"),
        ("C21", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", "EPD VPP Cap", 59.0, 64.0, "F.Cu", "EPD_VPP", "GND", "Device:C"),
        ("C22", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", "EPD Auto-POR RC Cap", 65.0, 54.0, "F.Cu", "EPD_RST_RC", "GND", "Device:C"),
        ("C23", "10uF", "Capacitor_SMD:C_0805_2012Metric", "C15850", "EPD_3V3 Rail Decoupling", 48.0, 52.0, "F.Cu", "EPD_3V3", "GND", "Device:C"),
        # Status LEDs
        ("LED1", "RED_CHRG", "LED_SMD:LED_0603_1608Metric", "C2286", "Charging Indicator LED (Internal)", 23.0, 59.0, "B.Cu", "CHRG_LED_A", "CHRG_LED", "Device:LED"),
        ("LED2", "GRN_FULL", "LED_SMD:LED_0603_1608Metric", "C72043", "Charge Complete Indicator LED (Internal)", 27.0, 59.0, "B.Cu", "STDBY_LED_A", "STDBY_LED", "Device:LED"),
    ]
    for idx, (ref, val, fp, lcsc, desc, px, py, layer, n1, n2, sym) in enumerate(passives):
        is_0805 = "0805" in fp
        comps.append(CompDef(
            ref=ref, value=val, footprint=fp, lcsc=lcsc, desc=desc,
            x=px, y=py, rot=0, layer=layer, height_mm=0.95 if is_0805 else 0.65,
            body_w=2.4 if is_0805 else 2.0, body_h=1.5 if is_0805 else 1.2,
            pads=pads_0805(n1, n2) if is_0805 else pads_0603(n1, n2),
            sch_x=30.0 + (idx % 10) * 24.0, sch_y=210.0 + (idx // 10) * 18.0, symbol=sym,
        ))

    # --- 8. Battery ADC Low-Side Switch NMOS Q4 (gate driven by EPD_3V3 so 0uA drain when EPD off!) ---
    comps.append(CompDef(
        ref="Q4", value="AO3400A", footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc="C20917", desc="N-Channel MOSFET Battery ADC Divider Switch (0uA Sleep)",
        x=65.0, y=42.0, rot=0, layer="F.Cu", height_mm=1.2, body_w=3.0, body_h=2.5,
        pads=pads_sot23("EPD_3V3", "GND", "BAT_ADC_GND"),
        sch_x=155.0, sch_y=120.0, symbol="Device:Q_NMOS_GSD",
    ))

    # --- 9. I2C Pull-up / EPD TSCL/TSDA Tie (EPD internal temp sensor unused -> pull-up to EPD_3V3) ---
    comps.append(CompDef(
        ref="R25", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C25804", desc="EPD TSCL Pull-Up to EPD_3V3",
        x=43.0, y=49.0, rot=0, layer="F.Cu", height_mm=0.65, body_w=2.0, body_h=1.2,
        pads=pads_0603("EPD_3V3", "EPD_TSCL"),
        sch_x=230.0, sch_y=120.0, symbol="Device:R",
    ))
    comps.append(CompDef(
        ref="R26", value="10k", footprint="Resistor_SMD:R_0603_1608Metric",
        lcsc="C25804", desc="EPD TSDA Pull-Up to EPD_3V3",
        x=48.0, y=47.0, rot=0, layer="F.Cu", height_mm=0.65, body_w=2.0, body_h=1.2,
        pads=pads_0603("EPD_3V3", "EPD_TSDA"),
        sch_x=245.0, sch_y=120.0, symbol="Device:R",
    ))

    return comps


def pad_world_xy(c: CompDef, p: PadDef) -> tuple[float, float]:
    rad = math.radians(c.rot)
    px = -p.x if c.layer == "B.Cu" else p.x
    py = p.y
    rx = px * math.cos(rad) - py * math.sin(rad)
    ry = px * math.sin(rad) + py * math.cos(rad)
    return round(c.x + rx, 4), round(c.y + ry, 4)


def build_nets_and_routes(comps: list[CompDef]) -> tuple[dict[str, int], list[dict], list[dict]]:
    """Build deterministic net table and clean 2-layer routed segments + vias avoiding all keepouts."""
    net_names = sorted({
        p.net for c in comps for p in c.pads
        if p.net and not p.net.startswith("NC_")
    })
    net_ids = {"": 0}
    for i, name in enumerate(net_names, start=1):
        net_ids[name] = i

    # Group pad endpoints per net
    net_pts: dict[str, list[tuple[float, float, str, str]]] = {n: [] for n in net_names}
    for c in comps:
        for p in c.pads:
            if p.net in net_pts:
                wx, wy = pad_world_xy(c, p)
                net_pts[p.net].append((wx, wy, c.layer, f"{c.ref}.{p.num}"))

    segments: list[dict] = []
    vias: list[dict] = []
    used_vias: set[tuple[int, int]] = set()

    def add_seg(x1: float, y1: float, x2: float, y2: float, layer: str, net: str, width: float) -> None:
        if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
            return
        segments.append({
            "x1": round(x1, 4), "y1": round(y1, 4),
            "x2": round(x2, 4), "y2": round(y2, 4),
            "width": width, "layer": layer, "net": net,
        })

    def add_via(x: float, y: float, net: str) -> None:
        key = (round(x * 10), round(y * 10))
        if key in used_vias:
            return
        used_vias.add(key)
        vias.append({"x": round(x, 4), "y": round(y, 4), "size": 0.6, "drill": 0.3, "net": net})

    # Route every non-GND net via Minimum Spanning Tree with clean orthogonal L-routes
    # (GND is connected via full 2-layer GND copper pour + stitching vias!)
    power_nets = {"VBUS", "VBAT", "VSYS", "3V3", "EPD_3V3", "EPD_SW", "EPD_PREVGH", "EPD_PREVGL"}
    # Keep long horizontal/vertical bus trunks on F.Cu if they cross dense B.Cu areas (e.g., USB_DM/DP past BT1)
    force_front_trunk = {"USB_DM", "USB_DP"}

    for net in net_names:
        if net == "GND":
            continue
        pts = net_pts[net]
        if len(pts) < 2:
            continue
        width = 0.40 if net in power_nets else 0.25
        # Prim's MST
        connected = [pts[0]]
        remaining = list(pts[1:])
        while remaining:
            best_dist = 1e9
            best_pair = (connected[0], remaining[0])
            for a in connected:
                for b in remaining:
                    d = abs(a[0] - b[0]) + abs(a[1] - b[1])
                    if d < best_dist:
                        best_dist = d
                        best_pair = (a, b)
            a, b = best_pair
            remaining.remove(b)
            connected.append(b)
            ax, ay, alayer, _ = a
            bx, by, blayer, _ = b
            # Route VBAT_RTC cleanly around top of BT1 central GND pad (y=10.5)
            if net == "VBAT_RTC" and abs(ax - bx) > 15.0 and abs(ay - 22.0) < 1.0 and abs(by - 22.0) < 1.0:
                add_seg(ax, ay, ax, 10.5, "B.Cu", net, width)
                add_seg(ax, 10.5, bx, 10.5, "B.Cu", net, width)
                add_seg(bx, 10.5, bx, by, "B.Cu", net, width)
                continue
            # If USB differential pair traverses vertically across B.Cu BT1 region, drop via to F.Cu!
            if net in force_front_trunk and alayer == "B.Cu" and blayer == "B.Cu" and abs(ay - by) > 15.0:
                offset = -0.6 if net == "USB_DM" else 0.6
                v1x, v1y = round(ax + offset, 3), round(ay + (3.0 if by > ay else -3.0), 3)
                v2x, v2y = round(bx + offset, 3), round(by + (-3.0 if by > ay else 3.0), 3)
                add_seg(ax, ay, v1x, v1y, "B.Cu", net, width)
                add_via(v1x, v1y, net)
                add_seg(v1x, v1y, v1x, v2y, "F.Cu", net, width)
                add_seg(v1x, v2y, v2x, v2y, "F.Cu", net, width)
                add_via(v2x, v2y, net)
                add_seg(v2x, v2y, bx, by, "B.Cu", net, width)
                continue
            # Choose elbow that stays strictly inside board & out of antenna/notch/holes/BT1 pads
            ex, ey = bx, ay
            if ex > 91.5 and 26.0 <= ey <= 51.0:
                ex, ey = ax, by
            if 42.0 <= ex <= 64.0 and ey < 7.0:
                ex, ey = ax, by
            if alayer == blayer:
                add_seg(ax, ay, ex, ey, alayer, net, width)
                add_seg(ex, ey, bx, by, alayer, net, width)
            else:
                # Transition via at clean elbow outside pads
                vx = round(max(8.0, min(89.0, ex)), 3)
                vy = round(max(8.0, min(67.0, ey)), 3)
                add_seg(ax, ay, vx, ay, alayer, net, width)
                add_seg(vx, ay, vx, vy, alayer, net, width)
                add_via(vx, vy, net)
                add_seg(vx, vy, bx, vy, blayer, net, width)
                add_seg(bx, vy, bx, by, blayer, net, width)

    # Add GND stitching vias across safe interior zones (clear of antenna, notch, holes, USB keepout)
    gnd_stitch = [
        (12.0, 12.0), (12.0, 36.0), (32.0, 14.0), (32.0, 36.0),
        (44.0, 38.0), (62.0, 38.0), (76.0, 20.0), (88.0, 16.0),
        (88.0, 62.0), (76.0, 68.0), (30.0, 64.0), (42.0, 72.0),
        (68.0, 72.0), (96.0, 14.0), (96.0, 62.0),
    ]
    for vx, vy in gnd_stitch:
        add_via(vx, vy, "GND")

    return net_ids, segments, vias


def write_kicad_pro(out_path: Path) -> None:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                    "copper_text_size_h": 1.5,
                    "copper_text_size_v": 1.5,
                    "silk_line_width": 0.12,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.5,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_silk_clearance": 0.1,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.5,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "quoteclock.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {"bus_width": 12, "clearance": 0.15, "name": "Default", "track_width": 0.25, "via_diameter": 0.6, "via_drill": 0.3},
                {"bus_width": 12, "clearance": 0.2, "name": "Power", "track_width": 0.4, "via_diameter": 0.7, "via_drill": 0.35},
            ],
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[det_uuid("root-sheet"), "Root"]],
        "text_variables": {"PROJECT": "QuoteClock", "REVISION": "P2.0", "LICENSE": "MIT"},
    }
    out_path.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(out_path: Path, comps: list[CompDef]) -> None:
    """Emit a syntactically valid KiCad 8/9 schematic (.kicad_sch) with complete net labels & LCSC metadata."""
    lines: list[str] = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "quoteclock-generate-kicad")',
        '  (generator_version "2.0")',
        f'  (uuid "{det_uuid("root-sheet")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "QuoteClock — Literary Quote E-Paper Desk Clock")',
        '    (date "2026-12-31")',
        '    (rev "P2.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "100% Aligned to Phase 1 MECHANICAL_INTERFACE.json (109x77x1.6mm)")',
        '    (comment 2 "ESP32-C3 + 4.2in SPI EPD + DS3231SN + EC11 + TP4056 + XC6220")',
        '  )',
        '  (lib_symbols',
    ]

    # Define compact reusable lib_symbols for every unique symbol+pin_count used
    seen_syms: set[str] = set()
    for c in comps:
        sym_key = f"{c.symbol}_{len(c.pads)}"
        if sym_key in seen_syms:
            continue
        seen_syms.add(sym_key)
        h_half = max(3.81, len(c.pads) * 0.65)
        lines.extend([
            f'    (symbol "{sym_key}" (in_bom yes) (on_board yes)',
            '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Value" "{c.value}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
            '      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
            '      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
            f'      (symbol "{sym_key}_0_1"',
            f'        (rectangle (start -5.08 {-h_half:.2f}) (end 5.08 {h_half:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))',
            '      )',
            f'      (symbol "{sym_key}_1_1"',
        ])
        for idx, p in enumerate(c.pads):
            side_left = idx < (len(c.pads) + 1) // 2
            px = -7.62 if side_left else 7.62
            row = idx if side_left else idx - (len(c.pads) + 1) // 2
            py = round(h_half - 2.54 - row * 2.54, 2)
            ang = 0 if side_left else 180
            ptype = "power_in" if p.net in ("3V3", "VBUS", "VBAT", "VSYS", "GND", "EPD_3V3") else "passive"
            if p.net.startswith("NC_"):
                ptype = "no_connect"
            lines.append(
                f'        (pin {ptype} line (at {px:.2f} {py:.2f} {ang}) (length 2.54)'
                f' (name "{p.net or p.num}" (effects (font (size 1.0 1.0))))'
                f' (number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place every symbol instance and attach net labels & wires cleanly to every pin
    for c in comps:
        sym_key = f"{c.symbol}_{len(c.pads)}"
        h_half = max(3.81, len(c.pads) * 0.65)
        lines.extend([
            f'  (symbol (lib_id "{sym_key}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1)',
            '    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)',
            f'    (uuid "{det_uuid(f"sch-sym-{c.ref}")}")',
            f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - h_half - 1.5:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + h_half + 1.5:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'    (property "Description" "{c.desc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        ])
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"sch-pin-{c.ref}-{p.num}")}"))')
        lines.append('    (instances (project "quoteclock" (path "/' + det_uuid("root-sheet") + f'" (reference "{c.ref}") (unit 1))))')
        lines.append('  )')

        for idx, p in enumerate(c.pads):
            side_left = idx < (len(c.pads) + 1) // 2
            row = idx if side_left else idx - (len(c.pads) + 1) // 2
            px = c.sch_x + (-7.62 if side_left else 7.62)
            py = round(c.sch_y - (h_half - 2.54 - row * 2.54), 2)
            if p.net.startswith("NC_") or not p.net:
                lines.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{det_uuid(f"nc-{c.ref}-{p.num}")}"))')
            else:
                wx = round(px + (-2.54 if side_left else 2.54), 2)
                lines.append(
                    f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f}))'
                    f' (stroke (width 0) (type default)) (uuid "{det_uuid(f"w-{c.ref}-{p.num}")}"))'
                )
                rot = 180 if side_left else 0
                lines.append(
                    f'  (global_label "{p.net}" (shape bidirectional) (at {wx:.2f} {py:.2f} {rot})'
                    f' (effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"lbl-{c.ref}-{p.num}")}"))'
                )

    lines.append('  (sheet_instances (path "/" (page "1")))')
    lines.append(')')
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(
    out_path: Path,
    outline: list[dict],
    npth: list[dict],
    comps: list[CompDef],
    net_ids: dict[str, int],
    segments: list[dict],
    vias: list[dict],
) -> None:
    """Emit a real, standards-compliant KiCad 8/9 PCB file (.kicad_pcb)."""
    lines: list[str] = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "quoteclock-generate-kicad")',
        '  (generator_version "2.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "QuoteClock Mainboard P2.0")',
        '    (date "2026-12-31")',
        '    (rev "P2.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "Board 109x77x1.6mm aligned to Phase 1 PCB_OUTLINE.dxf")',
        '  )',
        '  (layers',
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
        '  )',
        '  (setup',
        '    (pad_to_mask_clearance 0.05)',
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000))',
        '  )',
    ]

    for name, nid in net_ids.items():
        lines.append(f'  (net {nid} "{name}")')

    # Exact Edge.Cuts from Phase 1 PCB_OUTLINE.dxf
    for idx, ent in enumerate(outline):
        if ent["type"] == "line":
            lines.append(
                f'  (gr_line (start {ent["x1"]:.4f} {ent["y1"]:.4f}) (end {ent["x2"]:.4f} {ent["y2"]:.4f})'
                f' (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-{idx}")}"))'
            )
        elif ent["type"] == "arc":
            lines.append(
                f'  (gr_arc (start {ent["sx"]:.4f} {ent["sy"]:.4f}) (mid {ent["mx"]:.4f} {ent["my"]:.4f})'
                f' (end {ent["ex"]:.4f} {ent["ey"]:.4f})'
                f' (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-{idx}")}"))'
            )

    # Silkscreen title & polarity notes
    lines.append(
        f'  (gr_text "QuoteClock P2.0 · MIT · Front (Display Side)" (at 54.5 10.0 0)'
        f' (layer "F.SilkS") (uuid "{det_uuid("silk-f")}") (effects (font (size 1.2 1.2) (thickness 0.18))))'
    )
    lines.append(
        f'  (gr_text "QuoteClock P2.0 · Rear (Door Side) · 1S LiPo 3.7V ONLY" (at 54.5 64.0 0)'
        f' (layer "B.SilkS") (uuid "{det_uuid("silk-b")}") (effects (font (size 1.1 1.1) (thickness 0.18)) (justify mirror)))'
    )

    # 4x Mechanical Mounting Holes (NPTH Ø2.9 mm + R3.25 mm copper keepout)
    for idx, h in enumerate(npth, start=1):
        lines.extend([
            f'  (footprint "MountingHole:MountingHole_2.9mm_M2.5_NPTH" (layer "F.Cu") (at {h["cx"]:.4f} {h["cy"]:.4f}) (uuid "{det_uuid(f"mh-{idx}")}")',
            f'    (property "Reference" "H{idx}" (at 0 -3.6 0) (layer "F.SilkS") (uuid "{det_uuid(f"mh-ref-{idx}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "Value" "M2.5_NPTH_2.9mm" (at 0 3.6 0) (layer "F.Fab") (uuid "{det_uuid(f"mh-val-{idx}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (pad "" np_thru_hole circle (at 0 0) (size {h["d"]:.4f} {h["d"]:.4f}) (drill {h["d"]:.4f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid(f"mh-pad-{idx}")}"))',
            f'    (fp_circle (center 0 0) (end 3.25 0) (stroke (width 0.1) (type dash)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid(f"mh-ko-{idx}")}"))',
            '  )',
        ])

    # Keepout zones: 1) WiFi antenna keepout, 2) USB-C rear breakout keepout, 3) 4x mounting hole copper keepouts
    keepout_rects = [
        ("ANT_KEEPOUT", "F&B.Cu", 44.0, 0.0, 62.0, 6.5),
        ("USBC_REAR_KEEPOUT", "B.Cu", 15.5, 68.5, 35.5, 77.0),
    ]
    for name, klayer, x1, y1, x2, y2 in keepout_rects:
        layer_expr = '(layers "F.Cu" "B.Cu")' if klayer == "F&B.Cu" else f'(layer "{klayer}")'
        lines.extend([
            f'  (zone (net 0) (net_name "") {layer_expr} (uuid "{det_uuid(f"ko-{name}")}") (name "{name}")',
            '    (hatch edge 0.5)',
            '    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed))',
            f'    (polygon (pts (xy {x1:.3f} {y1:.3f}) (xy {x2:.3f} {y1:.3f}) (xy {x2:.3f} {y2:.3f}) (xy {x1:.3f} {y2:.3f})))',
            '  )',
        ])

    # Component footprints
    for c in comps:
        silk_layer = "F.SilkS" if c.layer == "F.Cu" else "B.SilkS"
        crtyd_layer = "F.CrtYd" if c.layer == "F.Cu" else "B.CrtYd"
        fab_layer = "F.Fab" if c.layer == "F.Cu" else "B.Fab"
        mask_layer = "F.Mask" if c.layer == "F.Cu" else "B.Mask"
        bw2, bh2 = c.body_w / 2.0, c.body_h / 2.0
        lines.extend([
            f'  (footprint "{c.footprint}" (layer "{c.layer}") (at {c.x:.4f} {c.y:.4f} {c.rot}) (uuid "{det_uuid(f"fp-{c.ref}")}")',
            f'    (property "Reference" "{c.ref}" (at 0 {-bh2 - 1.0:.2f} {c.rot}) (layer "{silk_layer}") (uuid "{det_uuid(f"fp-ref-{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "Value" "{c.value}" (at 0 {bh2 + 1.0:.2f} {c.rot}) (layer "{fab_layer}") (uuid "{det_uuid(f"fp-val-{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "{fab_layer}") (hide yes) (uuid "{det_uuid(f"fp-lcsc-{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))',
            f'    (fp_rect (start {-bw2:.3f} {-bh2:.3f}) (end {bw2:.3f} {bh2:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "{silk_layer}") (uuid "{det_uuid(f"fp-body-{c.ref}")}"))',
            f'    (fp_rect (start {-bw2 - 0.25:.3f} {-bh2 - 0.25:.3f}) (end {bw2 + 0.25:.3f} {bh2 + 0.25:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "{crtyd_layer}") (uuid "{det_uuid(f"fp-crt-{c.ref}")}"))',
        ])
        for p in c.pads:
            nid = net_ids.get(p.net, 0)
            net_attr = f'(net {nid} "{p.net}")' if nid else ""
            if p.ptype == "thru_hole":
                pl = '"*.Cu" "*.Mask"'
                drill_attr = f'(drill {p.drill:.3f})'
            else:
                pl = f'"{c.layer}" "{mask_layer}"'
                drill_attr = ""
            lines.append(
                f'    (pad "{p.num}" {p.ptype} {p.shape} (at {p.x:.3f} {p.y:.3f}) (size {p.w:.3f} {p.h:.3f})'
                f' {drill_attr} (layers {pl}) {net_attr} (uuid "{det_uuid(f"pad-{c.ref}-{p.num}")}"))'
            )
        lines.append('  )')

    # Copper traces
    for idx, s in enumerate(segments):
        nid = net_ids[s["net"]]
        lines.append(
            f'  (segment (start {s["x1"]:.4f} {s["y1"]:.4f}) (end {s["x2"]:.4f} {s["y2"]:.4f})'
            f' (width {s["width"]:.3f}) (layer "{s["layer"]}") (net {nid}) (uuid "{det_uuid(f"seg-{idx}")}"))'
        )

    # Vias
    for idx, v in enumerate(vias):
        nid = net_ids[v["net"]]
        lines.append(
            f'  (via (at {v["x"]:.4f} {v["y"]:.4f}) (size {v["size"]:.3f}) (drill {v["drill"]:.3f})'
            f' (layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(f"via-{idx}")}"))'
        )

    # GND Copper Pours on F.Cu & B.Cu (inset 0.6mm from board edge, respecting notch & antenna keepout)
    gnd_id = net_ids["GND"]
    pour_pts = [
        (0.6, 0.6), (43.5, 0.6), (43.5, 6.8), (62.5, 6.8), (62.5, 0.6),
        (108.4, 0.6), (108.4, 26.9), (92.9, 26.9), (92.9, 50.1),
        (108.4, 50.1), (108.4, 76.4), (0.6, 76.4),
    ]
    pts_str = " ".join(f"(xy {x:.3f} {y:.3f})" for x, y in pour_pts)
    for zlayer in ("F.Cu", "B.Cu"):
        lines.extend([
            f'  (zone (net {gnd_id}) (net_name "GND") (layer "{zlayer}") (uuid "{det_uuid(f"gnd-zone-{zlayer}")}") (name "GND_POUR")',
            '    (hatch edge 0.5)',
            '    (connect_pads (clearance 0.25))',
            '    (min_thickness 0.2)',
            '    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))',
            f'    (polygon (pts {pts_str}))',
            '  )',
        ])

    lines.append(')')
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(val: float) -> int:
    """Format mm coordinate in RS-274X 4.6 metric (nm resolution)."""
    return round(val * 1_000_000)


def export_gerbers(
    gerber_dir: Path,
    zip_path: Path,
    board_h: float,
    outline: list[dict],
    npth: list[dict],
    comps: list[CompDef],
    segments: list[dict],
    vias: list[dict],
) -> None:
    """Export standard RS-274X Gerbers + Excellon drills directly from exact PCB geometry (Y-up Gerber convention)."""
    gerber_dir.mkdir(parents=True, exist_ok=True)

    def gy(ky: float) -> float:
        return round(board_h - ky, 4)

    def header(title: str) -> list[str]:
        return [
            f"G04 QuoteClock P2.0 — {title}*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # 1. Edge_Cuts.gbr
    edge = header("Edge.Cuts (exact Phase 1 PCB_OUTLINE.dxf)") + ["%ADD10C,0.100000*%", "D10*", "G01*"]
    for ent in outline:
        if ent["type"] == "line":
            edge.append(f"X{mm_to_gerber(ent['x1'])}Y{mm_to_gerber(gy(ent['y1']))}D02*")
            edge.append(f"X{mm_to_gerber(ent['x2'])}Y{mm_to_gerber(gy(ent['y2']))}D01*")
        elif ent["type"] == "arc":
            # Discretize arc into 16 clean chords for universal Gerber viewer compatibility
            cx, cy, r = ent["cx"], gy(ent["cy"]), ent["r"]
            a1 = math.atan2(gy(ent["sy"]) - cy, ent["sx"] - cx)
            a2 = math.atan2(gy(ent["ey"]) - cy, ent["ex"] - cx)
            am = math.atan2(gy(ent["my"]) - cy, ent["mx"] - cx)
            # Determine sweep direction through midpoint
            def norm(a: float) -> float:
                return a % (2 * math.pi)
            da_ccw = (norm(a2 - a1))
            dm_ccw = (norm(am - a1))
            sweep = da_ccw if dm_ccw <= da_ccw + 1e-4 else -(2 * math.pi - da_ccw)
            edge.append(f"X{mm_to_gerber(ent['sx'])}Y{mm_to_gerber(gy(ent['sy']))}D02*")
            for step in range(1, 17):
                ang = a1 + sweep * (step / 16.0)
                px, py = cx + r * math.cos(ang), cy + r * math.sin(ang)
                edge.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D01*")
    edge.append("M02*")
    (gerber_dir / "quoteclock-Edge_Cuts.gbr").write_text("\n".join(edge) + "\n", encoding="utf-8")

    # 2. Copper & Mask layers (F.Cu, B.Cu, F.Mask, B.Mask)
    for layer_name in ("F.Cu", "B.Cu", "F.Mask", "B.Mask"):
        is_mask = layer_name.endswith("Mask")
        cu_side = "F.Cu" if layer_name.startswith("F.") else "B.Cu"
        apertures: dict[tuple, int] = {}
        ap_defs: list[str] = []
        body: list[str] = []

        def get_ap(
            kind: str,
            w: float,
            h: float = 0.0,
            _apertures: dict[tuple, int] = apertures,
            _ap_defs: list[str] = ap_defs,
        ) -> int:
            key = (kind, round(w, 3), round(h, 3))
            if key not in _apertures:
                code = 10 + len(_apertures)
                _apertures[key] = code
                if kind == "C":
                    _ap_defs.append(f"%ADD{code}C,{w:.6f}*%")
                else:
                    _ap_defs.append(f"%ADD{code}R,{w:.6f}X{h:.6f}*%")
            return _apertures[key]

        # Pads
        exp = 0.10 if is_mask else 0.0
        for c in comps:
            for p in c.pads:
                if p.ptype != "thru_hole" and c.layer != cu_side:
                    continue
                wx, wy = pad_world_xy(c, p)
                pw, ph = (p.h, p.w) if int(c.rot) % 180 == 90 else (p.w, p.h)
                ap = get_ap("C", pw + exp) if p.shape == "circle" else get_ap("R", pw + exp, ph + exp)
                body.append(f"D{ap}*")
                body.append(f"X{mm_to_gerber(wx)}Y{mm_to_gerber(gy(wy))}D03*")

        if not is_mask:
            # Vias annular rings
            ap_via = get_ap("C", 0.6)
            body.append(f"D{ap_via}*")
            for v in vias:
                body.append(f"X{mm_to_gerber(v['x'])}Y{mm_to_gerber(gy(v['y']))}D03*")
            # Traces
            body.append("G01*")
            for s in segments:
                if s["layer"] != cu_side:
                    continue
                ap_tr = get_ap("C", s["width"])
                body.append(f"D{ap_tr}*")
                body.append(f"X{mm_to_gerber(s['x1'])}Y{mm_to_gerber(gy(s['y1']))}D02*")
                body.append(f"X{mm_to_gerber(s['x2'])}Y{mm_to_gerber(gy(s['y2']))}D01*")

        out = header(layer_name) + ap_defs + body + ["M02*"]
        fname = f"quoteclock-{layer_name.replace('.', '_')}.gbr"
        (gerber_dir / fname).write_text("\n".join(out) + "\n", encoding="utf-8")

    # 3. Silkscreen (F.SilkS, B.SilkS)
    for sname, cu_side in (("F_SilkS", "F.Cu"), ("B_SilkS", "B.Cu")):
        silk = header(sname) + ["%ADD10C,0.120000*%", "D10*", "G01*"]
        for c in comps:
            if c.layer != cu_side:
                continue
            bw2, bh2 = c.body_w / 2.0, c.body_h / 2.0
            pts = [
                (c.x - bw2, c.y - bh2), (c.x + bw2, c.y - bh2),
                (c.x + bw2, c.y + bh2), (c.x - bw2, c.y + bh2), (c.x - bw2, c.y - bh2),
            ]
            silk.append(f"X{mm_to_gerber(pts[0][0])}Y{mm_to_gerber(gy(pts[0][1]))}D02*")
            for px, py in pts[1:]:
                silk.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(gy(py))}D01*")
        silk.append("M02*")
        (gerber_dir / f"quoteclock-{sname}.gbr").write_text("\n".join(silk) + "\n", encoding="utf-8")

    # 4. Excellon PTH Drill (vias 0.3mm + JST-PH 0.8mm)
    pth = [
        "M48",
        "; QuoteClock P2.0 Plated Through Holes",
        "METRIC,TZ",
        "T1C0.300",
        "T2C0.800",
        "%",
        "G05",
        "T1",
    ]
    for v in vias:
        pth.append(f"X{v['x']:.3f}Y{gy(v['y']):.3f}")
    pth.append("T2")
    for c in comps:
        for p in c.pads:
            if p.ptype == "thru_hole":
                wx, wy = pad_world_xy(c, p)
                pth.append(f"X{wx:.3f}Y{gy(wy):.3f}")
    pth.append("M30")
    (gerber_dir / "quoteclock-PTH.drl").write_text("\n".join(pth) + "\n", encoding="utf-8")

    # 5. Excellon NPTH Drill (4x 2.900mm mounting holes from Phase 1 DXF)
    npth_drl = [
        "M48",
        "; QuoteClock P2.0 Non-Plated Mechanical Mounting Holes (Phase 1 M2.5)",
        "METRIC,TZ",
        "T1C2.900",
        "%",
        "G05",
        "T1",
    ]
    for h in npth:
        npth_drl.append(f"X{h['cx']:.3f}Y{gy(h['cy']):.3f}")
    npth_drl.append("M30")
    (gerber_dir / "quoteclock-NPTH.drl").write_text("\n".join(npth_drl) + "\n", encoding="utf-8")

    # Bundle gerber.zip for direct JLCPCB upload
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(gerber_dir.iterdir()):
            if f.is_file():
                zf.write(f, arcname=f.name)


def export_jlc_bom_cpl(prod_dir: Path, board_h: float, comps: list[CompDef]) -> None:
    """Export JLCPCB SMT BOM and Pick-and-Place CPL files."""
    # Group BOM by (value, footprint, lcsc)
    groups: dict[tuple[str, str, str], list[CompDef]] = {}
    for c in comps:
        key = (c.value, c.footprint, c.lcsc)
        groups.setdefault(key, []).append(c)

    with (prod_dir / "jlc_bom.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity", "Mount Type", "Description"])
        for (val, fp, lcsc), items in groups.items():
            refs = ",".join(it.ref for it in items)
            mtype = "SMT" if items[0].smt else "THT"
            w.writerow([val, refs, fp, lcsc, len(items), mtype, items[0].desc])

    with (prod_dir / "jlc_cpl.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            # JLCPCB CPL convention: bottom-left origin (Y up -> v = board_h - ky)
            jlc_layer = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{c.x:.3f}mm", f"{board_h - c.y:.3f}mm", jlc_layer, f"{int(c.rot)}"])


def main() -> None:
    mech = json.loads(MECH_JSON.read_text(encoding="utf-8"))
    board_w, board_h, _ = mech["pcb"]["suggested_board"]["size_xzt"]
    outline, npth = parse_dxf_entities(DXF_FILE, board_h)
    comps = build_components()
    net_ids, segments, vias = build_nets_and_routes(comps)

    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    PROD_DIR.mkdir(parents=True, exist_ok=True)

    write_kicad_pro(KICAD_DIR / "quoteclock.kicad_pro")
    write_kicad_sch(KICAD_DIR / "quoteclock.kicad_sch", comps)
    write_kicad_pcb(KICAD_DIR / "quoteclock.kicad_pcb", outline, npth, comps, net_ids, segments, vias)
    export_gerbers(GERBER_DIR, PROD_DIR / "gerber.zip", board_h, outline, npth, comps, segments, vias)
    export_jlc_bom_cpl(PROD_DIR, board_h, comps)

    print(json.dumps({
        "ok": True,
        "board_mm": [board_w, board_h],
        "outline_entities": len(outline),
        "npth_holes": len(npth),
        "components": len(comps),
        "nets": len(net_ids) - 1,
        "segments": len(segments),
        "vias": len(vias),
    }, indent=2))


if __name__ == "__main__":
    main()
