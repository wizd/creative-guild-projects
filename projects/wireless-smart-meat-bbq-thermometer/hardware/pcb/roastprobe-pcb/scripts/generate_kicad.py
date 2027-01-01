#!/usr/bin/env python3
"""
RoastProbe BLE (#85) — Parametric KiCad 8 Project, Schematic, PCB, Gerber,
Excellon Drill, JLCPCB BOM/CPL, and Vector Preview Generator.

Reads MECHANICAL_INTERFACE.json directly as the single source of truth so that
board outline (103.4 x 51.4 mm, R4), mounting holes (96 x 44 mm M2.5),
tactile switches, 2.5 mm probe jacks, USB-C receptacle, OLED interface, and the
B.Cu underside keepout zone match Phase 1 with 0.000 mm nominal error.

License: MIT (Copyright 2026 Creative Guild Contributors)
"""

from __future__ import annotations

import csv
import json
import math
import uuid
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
PCB_DIR = Path(__file__).resolve().parents[1]
MECH_JSON = REPO_ROOT / "MECHANICAL_INTERFACE.json"
MFG_DIR = PCB_DIR / "manufacturing"
GERBER_DIR = MFG_DIR / "gerbers"

# KiCad A4 sheet center corresponding to Phase 1 datum (u=0, v=0)
# KiCad X = CX + u, KiCad Y = CY - v
CX = 100.0
CY = 100.0


def uid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"roastprobe-ble.{seed}"))


def uv_to_kicad(u: float, v: float) -> tuple[float, float]:
    return (round(CX + u, 4), round(CY - v, 4))


@dataclass
class PadDef:
    num: str
    dx: float  # relative to footprint center (u axis, mm)
    dy: float  # relative to footprint center (KiCad Y down, mm)
    w: float
    h: float
    net: str
    pad_type: str = "smd"  # "smd", "thru_hole", "np_thru_hole"
    drill: float = 0.0
    shape: str = "rect"  # "rect", "circle", "oval", "roundrect"


@dataclass
class CompDef:
    ref: str
    value: str
    footprint: str
    lcsc: str
    u: float
    v: float
    rot: float = 0.0
    layer: str = "F.Cu"
    body_w: float = 2.0
    body_h: float = 2.0
    dnp: bool = False
    category: str = "misc"
    description: str = ""
    pads: list[PadDef] = field(default_factory=list)


def make_2pin_smd(
    ref: str,
    val: str,
    lcsc: str,
    u: float,
    v: float,
    net1: str,
    net2: str,
    rot: float = 0.0,
    pkg: str = "0603",
    layer: str = "F.Cu",
    dnp: bool = False,
    desc: str = "",
) -> CompDef:
    if pkg == "0603":
        pitch, pw, ph, bw, bh = 0.80, 0.80, 0.90, 2.5, 1.3
        fp = "Resistor_SMD:R_0603_1608Metric" if ref.startswith("R") else "Capacitor_SMD:C_0603_1608Metric"
        if ref.startswith("D"):
            fp = "Diode_SMD:D_0603_1608Metric"
        elif ref.startswith("F"):
            fp = "Fuse:Fuse_1206_3216Metric"
        elif ref.startswith("JP"):
            fp = "Resistor_SMD:R_0603_1608Metric"
    elif pkg == "0805":
        pitch, pw, ph, bw, bh = 1.00, 1.00, 1.30, 3.1, 1.7
        fp = "Capacitor_SMD:C_0805_2012Metric"
    else:  # 1206
        pitch, pw, ph, bw, bh = 1.50, 1.15, 1.65, 4.2, 2.0
        fp = "Fuse:Fuse_1206_3216Metric" if ref.startswith("F") else "Diode_SMD:D_SOD-123"
    return CompDef(
        ref=ref,
        value=val,
        footprint=fp,
        lcsc=lcsc,
        u=u,
        v=v,
        rot=rot,
        layer=layer,
        body_w=bw,
        body_h=bh,
        dnp=dnp,
        description=desc or val,
        pads=[
            PadDef("1", -pitch, 0.0, pw, ph, net1),
            PadDef("2", +pitch, 0.0, pw, ph, net2),
        ],
    )


def rotate_pt(dx: float, dy: float, rot_deg: float) -> tuple[float, float]:
    # KiCad rotation is CCW in standard math, which in Y-down screen coords rotates (dx, dy)
    rad = math.radians(-rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    return (round(dx * c - dy * s, 4), round(dx * s + dy * c, 4))


def build_design(mech: dict) -> tuple[list[CompDef], list[tuple[str, float, list[tuple[float, float]], str]], list[tuple[str, float, float]]]:
    """
    Construct the complete component list, copper traces, and vias.
    All coordinates are in Phase 1 (u, v) space (u right, v up, origin at board center)
    and converted deterministically to KiCad (X, Y) during emission.
    """
    sw_items = {item["function"]: item["center_uv"] for item in mech["buttons"]["items"]}
    probe_u_a = mech["probe_ports"]["centers_uvd"][0][0]
    probe_u_b = mech["probe_ports"]["centers_uvd"][1][0]
    probe_v = mech["probe_ports"]["socket_center_vd"][0]
    bosses = mech["pcb"]["boss_centers_uv"]

    comps: list[CompDef] = []

    # 1. Mounting holes H1..H4 (exact Phase 1 boss centers, NPTH 2.9 mm)
    for idx, (bu, bv) in enumerate(bosses, start=1):
        comps.append(
            CompDef(
                ref=f"H{idx}",
                value="MountingHole_M2.5_2.9mm",
                footprint="MountingHole:MountingHole_2.9mm_M2.5",
                lcsc="",
                u=float(bu),
                v=float(bv),
                layer="F.Cu",
                body_w=2.9,
                body_h=2.9,
                dnp=True,
                category="mechanical",
                description="M2.5 mounting hole (2.9 mm NPTH, 8.0 mm keepout)",
                pads=[PadDef("1", 0.0, 0.0, 2.9, 2.9, "", pad_type="np_thru_hole", drill=2.9, shape="circle")],
            )
        )

    # 2. Tactile switches SW1 (-), SW2 (+), SW3 (Preset) on F.Cu at EXACT Phase 1 coordinates
    sw_specs = [
        ("SW1", "Tact_5x5x2.5_Minus", sw_items["target_minus"], "BTN_MINUS"),
        ("SW2", "Tact_5x5x2.5_Plus", sw_items["target_plus"], "BTN_PLUS"),
        ("SW3", "Tact_5x5x2.5_Preset", sw_items["meat_preset"], "BTN_PRESET"),
    ]
    for ref, val, (su, sv), net in sw_specs:
        comps.append(
            CompDef(
                ref=ref,
                value=val,
                footprint="Button_Switch_SMD:SW_SPST_PTS526_5x5mm_H2.5mm",
                lcsc="C318884",
                u=float(su),
                v=float(sv),
                layer="F.Cu",
                body_w=5.2,
                body_h=5.2,
                category="ui",
                description=f"5x5x2.5mm low-stroke tactile switch ({val})",
                pads=[
                    PadDef("1", -2.2, -1.5, 1.2, 0.9, net),
                    PadDef("2", +2.2, -1.5, 1.2, 0.9, net),
                    PadDef("3", -2.2, +1.5, 1.2, 0.9, "GND"),
                    PadDef("4", +2.2, +1.5, 1.2, 0.9, "GND"),
                ],
            )
        )

    # 3. Dual 2.5mm TRS Probe Jacks J2 (Probe A Core) & J3 (Probe B Ambient) at EXACT top coordinates
    # Placed on F.Cu at u=-25.0, v=+20.9 and u=+25.0, v=+20.9 (clear of B.Cu keepout u in [-17.2, 17.2]!)
    comps.append(
        CompDef(
            ref="J2",
            value="PJ-207_2.5mm_TRS_ProbeA",
            footprint="Connector_Audio:Jack_2.5mm_PJ207_Horizontal",
            lcsc="C2906127",
            u=float(probe_u_a),
            v=float(probe_v),
            layer="F.Cu",
            body_w=6.8,
            body_h=9.6,
            category="connector",
            description="2.5mm TRS low-profile jack for Probe A (Meat Core, Orange)",
            pads=[
                PadDef("1", -2.2, +3.6, 1.4, 1.8, "PROBE_A_P"),
                PadDef("2", 0.0, +3.6, 1.4, 1.8, "PROBE_A_N"),
                PadDef("3", +2.2, +3.6, 1.4, 1.8, "GND"),
            ],
        )
    )
    comps.append(
        CompDef(
            ref="J3",
            value="PJ-207_2.5mm_TRS_ProbeB",
            footprint="Connector_Audio:Jack_2.5mm_PJ207_Horizontal",
            lcsc="C2906127",
            u=float(probe_u_b),
            v=float(probe_v),
            layer="F.Cu",
            body_w=6.8,
            body_h=9.6,
            category="connector",
            description="2.5mm TRS low-profile jack for Probe B (Pit Ambient, Mint)",
            pads=[
                PadDef("1", -2.2, +3.6, 1.4, 1.8, "PROBE_B_P"),
                PadDef("2", 0.0, +3.6, 1.4, 1.8, "PROBE_B_N"),
                PadDef("3", +2.2, +3.6, 1.4, 1.8, "GND"),
            ],
        )
    )

    # 4. USB-C 16-pin Receptacle J1 at right edge (+u), strictly within Phase 1 board_gauge_bounds [45..51.5, -6..6]
    comps.append(
        CompDef(
            ref="J1",
            value="USB_C_Receptacle_USB2.0_16P",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948",
            u=48.2,
            v=0.0,
            rot=90.0,
            layer="F.Cu",
            body_w=6.2,  # after 90 deg rot: X span 6.2 (45.1..51.3 inside [45,51.5]), Y span 9.2 (inside [-6,6])
            body_h=9.2,
            category="connector",
            description="USB-C 16-pin power & USB2.0 CDC/JTAG receptacle (SELV 5V 0.5A)",
            pads=[
                PadDef("A1", -3.2, -2.6, 0.7, 1.2, "GND"),
                PadDef("A4", -2.2, -2.6, 0.7, 1.2, "VBUS_RAW"),
                PadDef("A5", -1.2, -2.6, 0.5, 1.2, "USB_CC1"),
                PadDef("A6", -0.4, -2.6, 0.5, 1.2, "USB_DP"),
                PadDef("A7", +0.4, -2.6, 0.5, 1.2, "USB_DN"),
                PadDef("B5", +1.2, -2.6, 0.5, 1.2, "USB_CC2"),
                PadDef("B4", +2.2, -2.6, 0.7, 1.2, "VBUS_RAW"),
                PadDef("B1", +3.2, -2.6, 0.7, 1.2, "GND"),
            ],
        )
    )

    # 5. Main MCU: ESP32-C3-MINI-1 (13.2 x 16.6 x 2.4 mm) — placed at (+16.5, -6.5) on F.Cu
    # 100% clear of 2.13" OLED module envelope (u <= +8.0), SW1 (v >= 8.0), and SW3 (u >= 30.9)
    u1_u, u1_v = 16.5, -6.5
    comps.append(
        CompDef(
            ref="U1",
            value="ESP32-C3-MINI-1-N4",
            footprint="RF_Module:ESP32-C3-MINI-1",
            lcsc="C2838502",
            u=u1_u,
            v=u1_v,
            layer="F.Cu",
            body_w=13.2,
            body_h=16.6,
            category="mcu",
            description="ESP32-C3 RISC-V Wi-Fi + BLE 5.0 module (4MB Flash, PCB antenna)",
            pads=[
                # Left column
                PadDef("1", -6.2, -6.0, 1.1, 0.6, "GND"),
                PadDef("2", -6.2, -4.8, 1.1, 0.6, "VCC_3V3"),
                PadDef("3", -6.2, -3.6, 1.1, 0.6, "EN"),
                PadDef("4", -6.2, -2.4, 1.1, 0.6, "VBAT_SENSE"),   # GPIO0
                PadDef("5", -6.2, -1.2, 1.1, 0.6, "BUZZER_PWM"),   # GPIO1
                PadDef("6", -6.2, 0.0, 1.1, 0.6, "SPI_SCK"),       # GPIO4
                PadDef("7", -6.2, +1.2, 1.1, 0.6, "SPI_MISO"),     # GPIO5
                PadDef("8", -6.2, +2.4, 1.1, 0.6, "SPI_MOSI"),     # GPIO6
                PadDef("9", -6.2, +3.6, 1.1, 0.6, "OLED_CS"),      # GPIO7
                PadDef("10", -6.2, +4.8, 1.1, 0.6, "I2C_SDA"),     # GPIO8
                PadDef("11", -6.2, +6.0, 1.1, 0.6, "I2C_SCL"),     # GPIO10
                # Right column
                PadDef("12", +6.2, -6.0, 1.1, 0.6, "BTN_MINUS"),   # GPIO2
                PadDef("13", +6.2, -4.8, 1.1, 0.6, "BTN_PLUS"),    # GPIO3
                PadDef("14", +6.2, -3.6, 1.1, 0.6, "BTN_PRESET"),  # GPIO9
                PadDef("15", +6.2, -2.4, 1.1, 0.6, "USB_DN"),      # GPIO18
                PadDef("16", +6.2, -1.2, 1.1, 0.6, "USB_DP"),      # GPIO19
                PadDef("17", +6.2, 0.0, 1.1, 0.6, "TC_CS_A"),      # GPIO20
                PadDef("18", +6.2, +1.2, 1.1, 0.6, "TC_CS_B"),     # GPIO21
                PadDef("19", +6.2, +2.4, 1.1, 0.6, "GND"),
                PadDef("20", +6.2, +3.6, 1.1, 0.6, "GND"),
            ],
        )
    )

    # 6. Dual-Channel PT1000 Precision ADC Front-End (Baseline Populated, height <= 1.15mm fits under OLED):
    # U2 = ADS1115IDGS (MSOP-10, 1.1mm) + U5 = REF3025 (SOT-23-3, 1.15mm) on F.Cu
    comps.append(
        CompDef(
            ref="U2",
            value="ADS1115IDGSR",
            footprint="Package_SO:VSSOP-10_3x3mm_P0.5mm",
            lcsc="C37593",
            u=-14.0,
            v=10.5,
            layer="F.Cu",
            body_w=5.0,
            body_h=3.6,
            category="sensor",
            description="16-bit 4-ch I2C ADC with PGA for dual PT1000 bridge (low-profile 1.1mm)",
            pads=[
                PadDef("1", -2.1, -1.0, 1.0, 0.32, "GND"),         # ADDR -> GND (0x48)
                PadDef("2", -2.1, -0.5, 1.0, 0.32, "ADC_ALERT"),
                PadDef("3", -2.1, 0.0, 1.0, 0.32, "GND"),
                PadDef("4", -2.1, +0.5, 1.0, 0.32, "PT1000_AIN0"), # Probe A+
                PadDef("5", -2.1, +1.0, 1.0, 0.32, "PT1000_AIN1"), # Probe A- / Ref
                PadDef("6", +2.1, +1.0, 1.0, 0.32, "PT1000_AIN2"), # Probe B+
                PadDef("7", +2.1, +0.5, 1.0, 0.32, "PT1000_AIN3"), # Probe B- / Ref
                PadDef("8", +2.1, 0.0, 1.0, 0.32, "VCC_3V3"),
                PadDef("9", +2.1, -0.5, 1.0, 0.32, "I2C_SDA"),
                PadDef("10", +2.1, -1.0, 1.0, 0.32, "I2C_SCL"),
            ],
        )
    )
    comps.append(
        CompDef(
            ref="U5",
            value="REF3025AIDBZR",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C34987",
            u=-24.0,
            v=10.5,
            layer="F.Cu",
            body_w=3.2,
            body_h=2.8,
            category="sensor",
            description="2.500V 0.2% precision voltage reference for PT1000 bridge",
            pads=[
                PadDef("1", -1.1, -0.95, 0.9, 0.6, "VCC_3V3"),
                PadDef("2", -1.1, +0.95, 0.9, 0.6, "VREF_2V5"),
                PadDef("3", +1.1, 0.0, 0.9, 0.6, "GND"),
            ],
        )
    )

    # 7. Co-Designed Optional Dual MAX31855K K-Type Thermocouple Front-End (DNP in PT1000 baseline)
    # Placed above v=+15.0 (strictly outside 56x30mm OLED module height zone) on F.Cu
    for ref, u_pos, cs_net, p_net, n_net, ch_name in [
        ("U3", -4.0, "TC_CS_A", "PROBE_A_P", "PROBE_A_N", "Probe A Core"),
        ("U4", +10.0, "TC_CS_B", "PROBE_B_P", "PROBE_B_N", "Probe B Ambient"),
    ]:
        comps.append(
            CompDef(
                ref=ref,
                value="MAX31855KASA+",
                footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
                lcsc="C51624",
                u=u_pos,
                v=19.2,
                layer="F.Cu",
                body_w=6.2,
                body_h=5.2,
                dnp=True,
                category="sensor_opt",
                description=f"Optional K-type thermocouple-to-digital SPI converter ({ch_name}, DNP in PT1000 build)",
                pads=[
                    PadDef("1", -2.7, -1.905, 1.5, 0.6, "GND"),
                    PadDef("2", -2.7, -0.635, 1.5, 0.6, n_net),
                    PadDef("3", -2.7, +0.635, 1.5, 0.6, p_net),
                    PadDef("4", -2.7, +1.905, 1.5, 0.6, "VCC_3V3"),
                    PadDef("5", +2.7, +1.905, 1.5, 0.6, "SPI_SCK"),
                    PadDef("6", +2.7, +0.635, 1.5, 0.6, cs_net),
                    PadDef("7", +2.7, -0.635, 1.5, 0.6, "SPI_MISO"),
                    PadDef("8", +2.7, -1.905, 1.5, 0.6, "GND"),
                ],
            )
        )

    # 8. 2.13" OLED / High-Contrast LCD Interface: 12-pin 0.5mm FPC (J4, 1.0mm tall) + 8-pin SMD header (J5)
    fpc_nets = [
        "GND", "VCC_3V3", "SPI_SCK", "SPI_MOSI", "OLED_CS", "TC_CS_A", "TC_CS_B", "I2C_SDA",
        "I2C_SCL", "VCC_3V3", "GND", "GND",
    ]
    comps.append(
        CompDef(
            ref="J4",
            value="FPC_12P_0.5mm_OLED_2.13",
            footprint="Connector_FFC-FPC:Hirose_FH12-12S-0.5SH_1x12-1MP_P0.50mm_Horizontal",
            lcsc="C2856806",
            u=-42.0,
            v=-2.0,
            rot=90.0,
            layer="F.Cu",
            body_w=5.2,
            body_h=8.6,
            category="display",
            description="2.13-inch OLED/LCD low-profile 1.0mm FPC connector",
            pads=[PadDef(str(i + 1), -2.75 + i * 0.5, 0.0, 0.3, 1.3, fpc_nets[i]) for i in range(12)],
        )
    )
    hdr_nets = ["GND", "VCC_3V3", "SPI_SCK", "SPI_MOSI", "OLED_CS", "TC_CS_A", "I2C_SDA", "I2C_SCL"]
    comps.append(
        CompDef(
            ref="J5",
            value="OLED_SPI_I2C_8P_1.27mm",
            footprint="Connector_PinHeader_1.27mm:PinHeader_1x08_P1.27mm_Vertical_SMD",
            lcsc="C2935935",
            u=-31.0,
            v=-19.5,
            layer="F.Cu",
            body_w=11.0,
            body_h=3.2,
            category="display",
            description="2.13-inch OLED/LCD alternate 8-pin SMD header (below OLED module envelope)",
            pads=[PadDef(str(i + 1), -4.445 + i * 1.27, 0.0, 0.75, 1.8, hdr_nets[i]) for i in range(8)],
        )
    )

    # 9. 90dB Alert Buzzer BZ1 (8.5x8.5x3.0mm SMD) + NPN driver Q1 — strictly below OLED module (v < -15.0)
    comps.append(
        CompDef(
            ref="BZ1",
            value="MLT-8530_90dB_4kHz",
            footprint="Buzzer_Beeper:MagneticBuzzer_8.5x8.5mm_SMD",
            lcsc="C94599",
            u=-12.0,
            v=-20.2,
            layer="F.Cu",
            body_w=8.8,
            body_h=8.8,
            category="audio",
            description="8.5x8.5x3.0mm 4kHz >=90dB @ 10cm SMD magnetic buzzer",
            pads=[
                PadDef("1", -3.8, 0.0, 1.6, 2.4, "VBUS_5V"),
                PadDef("2", +3.8, 0.0, 1.6, 2.4, "BUZZER_DRV"),
            ],
        )
    )
    comps.append(
        CompDef(
            ref="Q1",
            value="MMBT3904",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C20526",
            u=-3.0,
            v=-19.5,
            layer="F.Cu",
            body_w=3.2,
            body_h=2.8,
            category="audio",
            description="NPN low-side buzzer PWM driver transistor",
            pads=[
                PadDef("1", -1.1, -0.95, 0.9, 0.6, "BUZZER_BASE"),
                PadDef("2", -1.1, +0.95, 0.9, 0.6, "GND"),
                PadDef("3", +1.1, 0.0, 0.9, 0.6, "BUZZER_DRV"),
            ],
        )
    )

    # 10. Power Path & Protection (USB-C SELV 5V -> F1 500mA PTC -> D1 ESD -> U6 3.3V LDO)
    comps.append(
        CompDef(
            ref="D1",
            value="USBLC6-2SC6",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C7519",
            u=40.5,
            v=0.0,
            layer="F.Cu",
            body_w=3.4,
            body_h=3.2,
            category="power",
            description="USB 2.0 ESD protection array (IEC 61000-4-2 +/-15kV)",
            pads=[
                PadDef("1", -1.25, -0.95, 0.9, 0.55, "USB_DP"),
                PadDef("2", -1.25, 0.0, 0.9, 0.55, "GND"),
                PadDef("3", -1.25, +0.95, 0.9, 0.55, "USB_DN"),
                PadDef("4", +1.25, +0.95, 0.9, 0.55, "USB_DN"),
                PadDef("5", +1.25, 0.0, 0.9, 0.55, "VBUS_5V"),
                PadDef("6", +1.25, -0.95, 0.9, 0.55, "USB_DP"),
            ],
        )
    )
    comps.append(
        CompDef(
            ref="U6",
            value="ME6211C33M5G-N",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C82942",
            u=33.0,
            v=1.5,
            layer="F.Cu",
            body_w=3.4,
            body_h=3.2,
            category="power",
            description="3.3V 500mA low-dropout regulator (high PSRR)",
            pads=[
                PadDef("1", -1.25, -0.95, 0.9, 0.55, "VSYS"),
                PadDef("2", -1.25, 0.0, 0.9, 0.55, "GND"),
                PadDef("3", -1.25, +0.95, 0.9, 0.55, "VSYS"),
                PadDef("4", +1.25, +0.95, 0.9, 0.55, "VCC_3V3"),
                PadDef("5", +1.25, -0.95, 0.9, 0.55, "VCC_3V3"),
            ],
        )
    )

    # 11. Optional Li-Ion Charger & Protection (TP4056 + DW01A + FS8205A + JST-PH, DNP in Phase 1 enclosure!)
    # Placed on B.Cu at bottom-right (u in [+20..+42], v in [-20..-6]) — 100% outside B.Cu underside keepout!
    comps.append(
        CompDef(
            ref="U7",
            value="TP4056-42-ESOP8",
            footprint="Package_SO:SOP-8_3.9x4.9mm_P1.27mm",
            lcsc="C16581",
            u=26.0,
            v=-12.0,
            layer="B.Cu",
            body_w=6.2,
            body_h=5.2,
            dnp=True,
            category="battery_opt",
            description="Optional 1A linear Li-Ion charger IC (450mA set, DNP in Phase 1 SELV enclosure)",
            pads=[
                PadDef("1", -2.7, -1.905, 1.5, 0.6, "BAT_NTC"),
                PadDef("2", -2.7, -0.635, 1.5, 0.6, "CHG_PROG"),
                PadDef("3", -2.7, +0.635, 1.5, 0.6, "GND"),
                PadDef("4", -2.7, +1.905, 1.5, 0.6, "VBUS_5V"),
                PadDef("5", +2.7, +1.905, 1.5, 0.6, "VBAT_P"),
                PadDef("6", +2.7, +0.635, 1.5, 0.6, "CHG_STDBY"),
                PadDef("7", +2.7, -0.635, 1.5, 0.6, "CHG_STAT"),
                PadDef("8", +2.7, -1.905, 1.5, 0.6, "VBUS_5V"),
            ],
        )
    )
    comps.append(
        CompDef(
            ref="U8",
            value="DW01A-G",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C351410",
            u=35.0,
            v=-12.0,
            layer="B.Cu",
            body_w=3.4,
            body_h=3.2,
            dnp=True,
            category="battery_opt",
            description="Optional single-cell Li-Ion protection IC (DNP in Phase 1 SELV enclosure)",
            pads=[
                PadDef("1", -1.25, -0.95, 0.9, 0.55, "DW_OD"),
                PadDef("2", -1.25, 0.0, 0.9, 0.55, "DW_CS"),
                PadDef("3", -1.25, +0.95, 0.9, 0.55, "DW_OC"),
                PadDef("4", +1.25, +0.95, 0.9, 0.55, "DW_TD"),
                PadDef("5", +1.25, 0.0, 0.9, 0.55, "VBAT_P"),
                PadDef("6", +1.25, -0.95, 0.9, 0.55, "VBAT_N"),
            ],
        )
    )
    comps.append(
        CompDef(
            ref="J_BAT",
            value="JST_PH_2P_2.0mm_SMD",
            footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
            lcsc="C295747",
            u=35.0,
            v=-19.0,
            layer="B.Cu",
            body_w=8.0,
            body_h=5.5,
            dnp=True,
            category="battery_opt",
            description="Optional 3.7V Li-Po JST-PH header (DNP by default per Phase 1 SELV safety rule)",
            pads=[
                PadDef("1", -1.0, 0.0, 1.0, 2.2, "VBAT_P"),
                PadDef("2", +1.0, 0.0, 1.0, 2.2, "VBAT_N"),
            ],
        )
    )

    # 12. Passives, Resistors, Capacitors, Protection, Power-Path Schottky & Solder Jumpers
    passives = [
        # USB-C protection & CC pull-downs
        make_2pin_smd("F1", "500mA_PTC_1206", "C369159", 43.0, -5.0, "VBUS_RAW", "VBUS_5V", pkg="1206", desc="500mA 6V resettable PTC fuse (SELV prototype current limit)"),
        make_2pin_smd("R1", "5.1k_1%", "C23186", 42.0, 4.2, "USB_CC1", "GND", desc="USB-C CC1 5.1k pull-down"),
        make_2pin_smd("R2", "5.1k_1%", "C23186", 42.0, 6.2, "USB_CC2", "GND", desc="USB-C CC2 5.1k pull-down"),
        make_2pin_smd("D3", "SS34_Schottky", "C8678", 37.5, -5.0, "VBUS_5V", "VSYS", pkg="1206", desc="USB-C 5V power-path Schottky diode"),
        make_2pin_smd("D4", "SS34_Schottky_OPT", "C8678", 26.0, -18.5, "VBAT_P", "VSYS", pkg="1206", layer="B.Cu", dnp=True, desc="Optional Li-Ion OR-ing Schottky diode (DNP)"),
        make_2pin_smd("D2", "1N4148WS", "C2128", -3.0, -23.0, "BUZZER_DRV", "VBUS_5V", desc="Buzzer inductive flyback clamp diode"),
        make_2pin_smd("R3", "1k_1%", "C21190", +1.5, -19.5, "BUZZER_PWM", "BUZZER_BASE", desc="Buzzer NPN base current limit resistor"),
        # Power decoupling
        make_2pin_smd("C1", "10uF_16V", "C15850", 33.0, -2.5, "VSYS", "GND", pkg="0805", desc="LDO input bulk capacitor"),
        make_2pin_smd("C2", "10uF_16V", "C15850", 29.0, 1.5, "VCC_3V3", "GND", pkg="0805", desc="LDO output bulk capacitor"),
        make_2pin_smd("C3", "100nF_16V", "C14663", 6.5, -2.5, "VCC_3V3", "GND", desc="ESP32-C3 VDD decoupling"),
        make_2pin_smd("C4", "10uF_16V", "C15850", 6.5, -5.0, "VCC_3V3", "GND", pkg="0805", desc="ESP32-C3 RF peak bulk capacitor"),
        make_2pin_smd("R4", "10k_1%", "C25804", 6.5, -8.0, "VCC_3V3", "EN", desc="ESP32-C3 EN pull-up"),
        make_2pin_smd("C5", "1uF_16V", "C15849", 6.5, -10.5, "EN", "GND", desc="ESP32-C3 EN RC power-on reset"),
        # I2C pull-ups
        make_2pin_smd("R5", "4.7k_1%", "C23162", -5.0, 3.0, "VCC_3V3", "I2C_SDA", desc="I2C SDA pull-up"),
        make_2pin_smd("R6", "4.7k_1%", "C23162", -5.0, 5.0, "VCC_3V3", "I2C_SCL", desc="I2C SCL pull-up"),
        # Button pull-ups (hardware debounce + internal pull-up backup)
        make_2pin_smd("R7", "10k_1%", "C25804", 18.0, 10.6, "VCC_3V3", "BTN_MINUS", desc="SW1 Target- pull-up"),
        make_2pin_smd("R8", "10k_1%", "C25804", 38.0, 10.6, "VCC_3V3", "BTN_PLUS", desc="SW2 Target+ pull-up"),
        make_2pin_smd("R9", "10k_1%", "C25804", 26.5, -10.4, "VCC_3V3", "BTN_PRESET", desc="SW3 Preset pull-up"),
        # PT1000 precision 0.1% bridge resistors & RC anti-aliasing filters (0-300°C, ±0.5°C accuracy)
        make_2pin_smd("R10", "2.00k_0.1%_25ppm", "C2897156", -24.0, 14.5, "VREF_2V5", "PROBE_A_P", desc="Probe A PT1000 upper precision reference resistor (0.1%)"),
        make_2pin_smd("R11", "2.00k_0.1%_25ppm", "C2897156", +18.0, 15.0, "VREF_2V5", "PROBE_B_P", desc="Probe B PT1000 upper precision reference resistor (0.1%)"),
        make_2pin_smd("R12", "1.00k_0.1%_25ppm", "C4410", -19.5, 14.5, "PROBE_A_N", "GND", desc="Probe A return sense/ground strap"),
        make_2pin_smd("R13", "1.00k_0.1%_25ppm", "C4410", +14.0, 15.0, "PROBE_B_N", "GND", desc="Probe B return sense/ground strap"),
        make_2pin_smd("JP1", "0R_PT1000_SEL_A", "C21189", -19.5, 12.2, "PROBE_A_P", "PT1000_AIN0", desc="Probe A PT1000->ADS1115 select jumper"),
        make_2pin_smd("JP2", "0R_PT1000_SEL_AN", "C21189", -19.5, 8.2, "PROBE_A_N", "PT1000_AIN1", desc="Probe A return->ADS1115 select jumper"),
        make_2pin_smd("JP3", "0R_PT1000_SEL_B", "C21189", -8.5, 8.2, "PROBE_B_P", "PT1000_AIN2", desc="Probe B PT1000->ADS1115 select jumper"),
        make_2pin_smd("JP4", "0R_PT1000_SEL_BN", "C21189", -8.5, 6.2, "PROBE_B_N", "PT1000_AIN3", desc="Probe B return->ADS1115 select jumper"),
        make_2pin_smd("C6", "100nF_NP0", "C14663", -14.0, 6.2, "PT1000_AIN0", "GND", desc="Probe A ADC anti-aliasing filter"),
        make_2pin_smd("C7", "100nF_NP0", "C14663", -14.0, 4.2, "PT1000_AIN2", "GND", desc="Probe B ADC anti-aliasing filter"),
        make_2pin_smd("C8", "1uF_16V", "C15849", -28.0, 10.5, "VREF_2V5", "GND", desc="REF3025 output decoupling"),
        make_2pin_smd("C9", "100nF_16V", "C14663", -14.0, 14.2, "VCC_3V3", "GND", desc="ADS1115 VDD decoupling"),
        # Battery sense & optional charger passives
        make_2pin_smd("R14", "100k_1%", "C25803", 26.5, -5.0, "VSYS", "VBAT_SENSE", desc="Supply/battery voltage divider upper"),
        make_2pin_smd("R15", "100k_1%", "C25803", 26.5, -7.2, "VBAT_SENSE", "GND", desc="Supply/battery voltage divider lower"),
        make_2pin_smd("R16", "2.7k_1%", "C13167", 20.5, -12.0, "CHG_PROG", "GND", layer="B.Cu", dnp=True, desc="TP4056 450mA charge current program resistor (DNP)"),
        make_2pin_smd("R17", "10k_NTC_SIM", "C25804", 20.5, -14.5, "BAT_NTC", "GND", layer="B.Cu", dnp=True, desc="TP4056 NTC thermal cutoff bias (DNP)"),
        # Status LED (Power/BLE heartbeat)
        make_2pin_smd("LED1", "LED_Green_0603", "C72043", 25.0, 3.0, "LED_A", "GND", desc="Power/BLE status LED"),
        make_2pin_smd("R18", "1k_1%", "C21190", 25.0, 5.2, "VCC_3V3", "LED_A", desc="Status LED current limit resistor"),
        # ADC Alert pull-up so no single-pin net exists
        make_2pin_smd("R19", "10k_1%", "C25804", -19.5, 6.0, "VCC_3V3", "ADC_ALERT", desc="ADS1115 ALERT/RDY pull-up"),
        # Optional TP4056 status pull-ups (DNP)
        make_2pin_smd("R20", "10k_1%", "C25804", 26.0, -6.5, "VBUS_5V", "CHG_STAT", layer="B.Cu", dnp=True, desc="Charger STAT pull-up (DNP)"),
        make_2pin_smd("R21", "10k_1%", "C25804", 30.0, -6.5, "VBUS_5V", "CHG_STDBY", layer="B.Cu", dnp=True, desc="Charger STDBY pull-up (DNP)"),
        make_2pin_smd("R22", "1k_1%", "C21190", 35.0, -8.5, "DW_CS", "GND", layer="B.Cu", dnp=True, desc="DW01A current-sense resistor (DNP)"),
        make_2pin_smd("R23", "100R_1%", "C22775", 39.0, -12.0, "DW_OD", "DW_OC", layer="B.Cu", dnp=True, desc="DW01A gate tie placeholder (DNP)"),
        make_2pin_smd("R24", "10k_1%", "C25804", 39.0, -14.5, "DW_TD", "GND", layer="B.Cu", dnp=True, desc="DW01A test-delay tie (DNP)"),
    ]
    comps.extend(passives)

    # 13. Clean Manhattan / 45-degree routed copper traces (net, width_mm, [(u,v), ...], layer)
    traces: list[tuple[str, float, list[tuple[float, float]], str]] = [
        # Power distribution (0.50 mm)
        ("VBUS_RAW", 0.50, [(48.2, -2.2), (45.0, -2.2), (45.0, -5.0), (44.5, -5.0)], "F.Cu"),
        ("VBUS_5V", 0.50, [(41.5, -5.0), (39.0, -5.0)], "F.Cu"),
        ("VBUS_5V", 0.50, [(39.0, -5.0), (39.0, -20.2), (-15.8, -20.2)], "B.Cu"),
        ("VSYS", 0.50, [(36.0, -5.0), (33.0, -5.0), (33.0, -2.5), (31.75, 0.55)], "F.Cu"),
        ("VCC_3V3", 0.50, [(34.25, 2.45), (29.0, 2.45), (29.0, 1.5), (10.3, 1.5), (10.3, -1.7)], "F.Cu"),
        ("VCC_3V3", 0.50, [(10.3, 1.5), (6.5, 1.5), (6.5, -2.5), (-11.9, 10.5), (-25.1, 11.45)], "F.Cu"),
        # USB-C differential pair (0.25 mm)
        ("USB_DP", 0.25, [(45.6, -0.4), (41.75, -0.4), (41.75, -0.95), (39.25, -0.95), (25.0, -0.95), (22.7, -5.3)], "F.Cu"),
        ("USB_DN", 0.25, [(45.6, +0.4), (41.75, +0.4), (41.75, +0.95), (39.25, +0.95), (25.0, +0.95), (22.7, -4.1)], "F.Cu"),
        ("USB_CC1", 0.25, [(45.6, -1.2), (43.5, 4.2), (42.8, 4.2)], "F.Cu"),
        ("USB_CC2", 0.25, [(45.6, +1.2), (43.5, 6.2), (42.8, 6.2)], "F.Cu"),
        # I2C bus (ESP32-C3 -> ADS1115 -> OLED)
        ("I2C_SDA", 0.25, [(10.3, -11.3), (-5.0, -11.3), (-5.0, 3.0), (-11.9, 11.0)], "F.Cu"),
        ("I2C_SCL", 0.25, [(10.3, -12.5), (-6.2, -12.5), (-6.2, 5.0), (-11.9, 11.5)], "F.Cu"),
        # SPI bus (ESP32-C3 -> OLED + optional MAX31855K)
        ("SPI_SCK", 0.25, [(10.3, -6.5), (3.0, -6.5), (3.0, -16.5), (-33.5, -16.5), (-33.5, -19.5)], "F.Cu"),
        ("SPI_MOSI", 0.25, [(10.3, -8.9), (4.0, -8.9), (4.0, -17.3), (-32.2, -17.3), (-32.2, -19.5)], "F.Cu"),
        ("SPI_MISO", 0.25, [(10.3, -7.7), (3.0, -7.7), (3.0, 19.8), (-1.3, 19.8), (12.7, 19.8)], "F.Cu"),
        ("OLED_CS", 0.25, [(10.3, -10.1), (4.8, -10.1), (4.8, -18.1), (-30.9, -18.1), (-30.9, -19.5)], "F.Cu"),
        # Probe A & B precision analog channels
        ("PROBE_A_P", 0.25, [(-27.2, 17.3), (-27.2, 14.5), (-24.8, 14.5), (-20.3, 12.2)], "F.Cu"),
        ("PROBE_A_N", 0.25, [(-25.0, 17.3), (-20.3, 14.5), (-20.3, 8.2)], "F.Cu"),
        ("PROBE_B_P", 0.25, [(22.8, 17.3), (18.8, 15.0), (14.0, 15.0), (-9.3, 8.2)], "F.Cu"),
        ("PROBE_B_N", 0.25, [(25.0, 17.3), (14.8, 15.0), (12.0, 15.0), (-9.3, 6.2)], "F.Cu"),
        ("PT1000_AIN0", 0.25, [(-18.7, 12.2), (-16.1, 10.0)], "F.Cu"),
        ("PT1000_AIN1", 0.25, [(-18.7, 8.2), (-16.1, 9.5)], "F.Cu"),
        ("PT1000_AIN2", 0.25, [(-7.7, 8.2), (-11.9, 9.5)], "F.Cu"),
        ("PT1000_AIN3", 0.25, [(-7.7, 6.2), (-11.9, 10.0)], "F.Cu"),
        ("VREF_2V5", 0.30, [(-25.1, 9.55), (-23.2, 14.5), (17.2, 14.5)], "F.Cu"),
        # Buttons & Buzzer
        ("BTN_MINUS", 0.25, [(22.7, -0.5), (21.3, -0.5), (21.3, 12.1)], "F.Cu"),
        ("BTN_PLUS", 0.25, [(22.7, -1.7), (38.0, 10.6), (41.3, 12.1)], "F.Cu"),
        ("BTN_PRESET", 0.25, [(22.7, -2.9), (26.5, -10.4), (31.3, -8.9)], "F.Cu"),
        ("BUZZER_PWM", 0.25, [(10.3, -5.3), (2.3, -5.3), (2.3, -19.5)], "F.Cu"),
        ("BUZZER_DRV", 0.35, [(-1.9, -19.5), (-8.2, -20.2)], "F.Cu"),
    ]

    # Stitching & signal vias (all outside B.Cu keepout and mounting holes!)
    vias: list[tuple[str, float, float]] = [
        ("VBUS_5V", 39.0, -5.0),
        ("VBUS_5V", -15.8, -20.2),
        ("GND", -35.0, 15.0),
        ("GND", -35.0, -10.0),
        ("GND", 4.0, -15.0),
        ("GND", 22.0, 2.0),
        ("GND", 38.0, 6.0),
        ("GND", 38.0, -8.0),
    ]

    return comps, traces, vias


def rounded_rect_segments(w: float, h: float, r: float, cx: float, cy: float) -> list[tuple[str, tuple]]:
    """Return KiCad Edge.Cuts gr_line and gr_arc primitives for a rounded rectangle."""
    hw, hh = w / 2.0, h / 2.0
    x0, x1 = cx - hw, cx + hw
    y0, y1 = cy - hh, cy + hh
    prims = [
        ("line", (x0 + r, y0, x1 - r, y0)),
        ("line", (x1, y0 + r, x1, y1 - r)),
        ("line", (x1 - r, y1, x0 + r, y1)),
        ("line", (x0, y1 - r, x0, y0 + r)),
    ]
    # 4 corner arcs (start, mid, end)
    d = r * (1.0 - math.sqrt(0.5))
    arcs = [
        ((x1 - r, y0), (x1 - d, y0 + d), (x1, y0 + r)),  # top-right
        ((x1, y1 - r), (x1 - d, y1 - d), (x1 - r, y1)),  # bottom-right
        ((x0 + r, y1), (x0 + d, y1 - d), (x0, y1 - r)),  # bottom-left
        ((x0, y0 + r), (x0 + d, y0 + d), (x0 + r, y0)),  # top-left
    ]
    for a in arcs:
        prims.append(("arc", a))
    return prims


def write_kicad_pro(out_path: Path) -> None:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_silk_clearance": 0.1,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.13,
                    "min_via_diameter": 0.6,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": out_path.name, "version": 1},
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
                    "clearance": 0.2,
                    "name": "Power",
                    "track_width": 0.5,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
            ],
            "netclass_assignments": {
                "GND": "Power",
                "VBUS_RAW": "Power",
                "VBUS_5V": "Power",
                "VSYS": "Power",
                "VCC_3V3": "Power",
                "VBAT_P": "Power",
            },
        },
        "schematic": {
            "annotate_start_num": 0,
            "drawing": {"default_line_thickness": 6.0},
            "erc_exclusions": [],
        },
    }
    out_path.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(out_path: Path, comps: list[CompDef]) -> None:
    """Emit a clean, standards-compliant KiCad 8 schematic (.kicad_sch) with all components and net labels."""
    lines = [
        "(kicad_sch",
        "  (version 20231120)",
        '  (generator "roastprobe_ble_gen")',
        '  (generator_version "1.0")',
        f'  (uuid "{uid("sch_root")}")',
        '  (paper "A3")',
        "  (title_block",
        '    (title "RoastProbe BLE - Wireless Dual-Probe Smart Meat & BBQ Thermometer Hub")',
        '    (date "2026-12-31")',
        '    (rev "2.0")',
        '    (company "Creative Guild Contributors (MIT License)")',
        '    (comment 1 "Matched to Phase 1 MECHANICAL_INTERFACE.json (103.4x51.4mm R4)")',
        '    (comment 2 "Baseline: ADS1115 + REF3025 Dual PT1000 | Optional: Dual MAX31855K (DNP)")',
        '    (comment 3 "Power: SELV 5V 0.5A USB-C primary | Optional Li-Ion TP4056/DW01A (DNP in Phase 1 case)")',
        "  )",
        "  (lib_symbols",
    ]

    # Build minimal unique lib_symbol definitions per pin-count archetype
    seen_libs: set[str] = set()
    for c in comps:
        if not c.pads:
            continue
        lib_id = f"RoastProbe:{c.ref}_SYM"
        if lib_id in seen_libs:
            continue
        seen_libs.add(lib_id)
        h_half = max(2.54, len(c.pads) * 1.27)
        lines.extend([
            f'    (symbol "{lib_id}" (in_bom yes) (on_board yes)',
            f'      (property "Reference" "{c.ref[0]}" (at 0 {h_half + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'      (property "Value" "{c.value}" (at 0 -{h_half + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'      (symbol "{lib_id}_0_1"',
            f'        (rectangle (start -5.08 -{h_half:.2f}) (end 5.08 {h_half:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))',
            "      )",
            f'      (symbol "{lib_id}_1_1"',
        ])
        for i, p in enumerate(c.pads):
            py = round(h_half - 1.27 - i * 2.54, 2)
            lines.append(
                f'        (pin passive line (at -7.62 {py:.2f} 0) (length 2.54) '
                f'(name "{p.net or "NC"}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append("      )")
        lines.append("    )")
    lines.append("  )")

    # Place schematic symbols on clean A3 grid + wire net labels
    cols = 6
    for idx, c in enumerate(comps):
        if not c.pads:
            continue
        col = idx % cols
        row = idx // cols
        sx = 40.64 + col * 60.96
        sy = 35.56 + row * 45.72
        lib_id = f"RoastProbe:{c.ref}_SYM"
        h_half = max(2.54, len(c.pads) * 1.27)
        dnp_str = "yes" if c.dnp else "no"
        lines.extend([
            f'  (symbol (lib_id "{lib_id}") (at {sx:.2f} {sy:.2f} 0) (unit 1)',
            f'    (exclude_from_sim no) (in_bom {"no" if c.category == "mechanical" else "yes"}) (on_board yes) (dnp {dnp_str})',
            f'    (uuid "{uid(f"sym_{c.ref}")}")',
            f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy - h_half - 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {sx:.2f} {sy + h_half + 2.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
            f'    (property "Description" "{c.description}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.0 1.0)) hide))',
        ])
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{uid(f"pin_{c.ref}_{p.num}")}"))')
        lines.append("  )")
        # Attach global net labels to every connected pin
        for i, p in enumerate(c.pads):
            if not p.net:
                continue
            py = round(sy - (h_half - 1.27 - i * 2.54), 2)
            px = round(sx - 7.62, 2)
            lines.append(
                f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {px - 5.08:.2f} {py:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{uid(f"w_{c.ref}_{p.num}")}"))'
            )
            lines.append(
                f'  (global_label "{p.net}" (shape bidirectional) (at {px - 5.08:.2f} {py:.2f} 180) '
                f'(effects (font (size 1.0 1.0)) (justify right)) (uuid "{uid(f"gl_{c.ref}_{p.num}")}"))'
            )

    lines.append(")")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(
    out_path: Path,
    mech: dict,
    comps: list[CompDef],
    traces: list[tuple[str, float, list[tuple[float, float]], str]],
    vias: list[tuple[str, float, float]],
) -> None:
    """Emit a standards-compliant KiCad 8 PCB (.kicad_pcb) aligned 100% to Phase 1 MECHANICAL_INTERFACE.json."""
    bw, bh, _ = mech["pcb"]["recommended_board_mm"]
    br = float(mech["pcb"]["board_r"])
    ko = mech["pcb"]["underside_keepout"]

    # Collect unique nets
    net_names: list[str] = [""]
    seen_nets = {""}
    for c in comps:
        for p in c.pads:
            if p.net not in seen_nets:
                seen_nets.add(p.net)
                net_names.append(p.net)
    for net, _, _, _ in traces:
        if net not in seen_nets:
            seen_nets.add(net)
            net_names.append(net)
    net_map = {n: i for i, n in enumerate(net_names)}

    lines = [
        "(kicad_pcb",
        "  (version 20240108)",
        '  (generator "roastprobe_ble_gen")',
        '  (generator_version "1.0")',
        "  (general",
        "    (thickness 1.6)",
        "    (legacy_teardrops no)",
        "  )",
        '  (paper "A4")',
        "  (layers",
        '    (0 "F.Cu" signal)',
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
        '    (45 "Margin" user)',
        '    (46 "B.CrtYd" user "B.Courtyard")',
        '    (47 "F.CrtYd" user "F.Courtyard")',
        '    (48 "B.Fab" user)',
        '    (49 "F.Fab" user)',
        "  )",
        "  (setup",
        "    (pad_to_mask_clearance 0.05)",
        "    (pcbplotparams",
        "      (layerselection 0x00010fc_ffffffff)",
        "      (plot_on_all_layers_selection 0x0000000_00000000)",
        "      (outputformat 1)",
        "      (usegerberextensions yes)",
        "    )",
        "  )",
    ]

    for idx, n in enumerate(net_names):
        lines.append(f'  (net {idx} "{n}")')

    # Edge.Cuts rounded rectangle 103.4 x 51.4 mm, R4.0
    for kind, geom in rounded_rect_segments(bw, bh, br, CX, CY):
        if kind == "line":
            x1, y1, x2, y2 = geom
            lines.append(
                f'  (gr_line (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) '
                f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid(f"ec_{x1}_{y1}_{x2}_{y2}")}"))'
            )
        else:
            (sx, sy), (mx, my), (ex, ey) = geom
            lines.append(
                f'  (gr_arc (start {sx:.4f} {sy:.4f}) (mid {mx:.4f} {my:.4f}) (end {ex:.4f} {ey:.4f}) '
                f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{uid(f"ea_{sx}_{sy}_{ex}_{ey}")}"))'
            )

    # Silkscreen title & polarity notes
    lines.extend([
        (f'  (gr_text "RoastProbe BLE Rev2.0 | MIT | Creative Guild #85" (at {CX:.2f} {CY + 22.8:.2f} 0) '
        f'(layer "F.SilkS") (uuid "{uid("txt_title")}") (effects (font (size 1.2 1.2) (thickness 0.2))))'),
        (f'  (gr_text "PROBE A (CORE)" (at {CX - 25.0:.2f} {CY - 14.5:.2f} 0) '
        f'(layer "F.SilkS") (uuid "{uid("txt_pa")}") (effects (font (size 1.0 1.0) (thickness 0.18))))'),
        (f'  (gr_text "PROBE B (PIT)" (at {CX + 25.0:.2f} {CY - 14.5:.2f} 0) '
        f'(layer "F.SilkS") (uuid "{uid("txt_pb")}") (effects (font (size 1.0 1.0) (thickness 0.18))))'),
        (f'  (gr_text "UNDERSIDE KEEPOUT - STAND BRIDGE (NO PARTS)" (at {CX:.2f} {CY - 12.6:.2f} 0) '
        f'(layer "B.SilkS") (uuid "{uid("txt_ko")}") (effects (font (size 0.9 0.9) (thickness 0.15)) (justify mirror)))'),
    ])

    # B.Cu Underside Keepout Rule Area matching MECHANICAL_INTERFACE.json stand stop bridge
    ku0, ku1 = ko["u"]
    kv0, kv1 = ko["v"]
    kx0, ky1 = uv_to_kicad(ku0, kv0)
    kx1, ky0 = uv_to_kicad(ku1, kv1)
    lines.extend([
        "  (zone (net 0) (net_name \"\") (layer \"B.Cu\")",
        f'    (uuid "{uid("zone_underside_keepout")}")',
        '    (name "UNDERSIDE_STAND_BRIDGE_KEEPOUT")',
        "    (hatch edge 0.5)",
        "    (keepout (tracks allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed))",
        "    (polygon (pts",
        f"      (xy {kx0:.4f} {ky0:.4f}) (xy {kx1:.4f} {ky0:.4f}) (xy {kx1:.4f} {ky1:.4f}) (xy {kx0:.4f} {ky1:.4f})",
        "    ))",
        "  )",
    ])

    # B.Cu Ground Pour Zone (inset 0.5 mm from board edge)
    gx0, gy0 = CX - bw / 2.0 + 0.5, CY - bh / 2.0 + 0.5
    gx1, gy1 = CX + bw / 2.0 - 0.5, CY + bh / 2.0 - 0.5
    lines.extend([
        f'  (zone (net {net_map["GND"]}) (net_name "GND") (layer "B.Cu")',
        f'    (uuid "{uid("zone_gnd_bcu")}")',
        "    (hatch edge 0.5)",
        "    (connect_pads (clearance 0.25))",
        "    (min_thickness 0.2)",
        "    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.35))",
        "    (polygon (pts",
        f"      (xy {gx0:.4f} {gy0:.4f}) (xy {gx1:.4f} {gy0:.4f}) (xy {gx1:.4f} {gy1:.4f}) (xy {gx0:.4f} {gy1:.4f})",
        "    ))",
        "  )",
    ])

    # Footprints
    for c in comps:
        fx, fy = uv_to_kicad(c.u, c.v)
        silk_layer = "F.SilkS" if c.layer == "F.Cu" else "B.SilkS"
        crtyd_layer = "F.CrtYd" if c.layer == "F.Cu" else "B.CrtYd"
        pad_layers = '"F.Cu" "F.Paste" "F.Mask"' if c.layer == "F.Cu" else '"B.Cu" "B.Paste" "B.Mask"'
        attr = "smd"
        if c.category == "mechanical":
            attr = "exclude_from_pos_files exclude_from_bom"
        elif c.dnp:
            attr = "smd dnp"
        lines.extend([
            f'  (footprint "{c.footprint}"',
            f'    (layer "{c.layer}")',
            f'    (uuid "{uid(f"fp_{c.ref}")}")',
            f"    (at {fx:.4f} {fy:.4f} {c.rot:.1f})",
            f'    (property "Reference" "{c.ref}" (at 0 -{c.body_h / 2.0 + 1.0:.2f} 0) (layer "{silk_layer}") (uuid "{uid(f"fpref_{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (property "Value" "{c.value}" (at 0 {c.body_h / 2.0 + 1.0:.2f} 0) (layer "{c.layer[0]}.Fab") (uuid "{uid(f"fpval_{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "{c.layer[0]}.Fab") (hide yes) (uuid "{uid(f"fplcsc_{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f"    (attr {attr})",
            (f'    (fp_rect (start {-c.body_w / 2.0:.3f} {-c.body_h / 2.0:.3f}) (end {c.body_w / 2.0:.3f} {c.body_h / 2.0:.3f}) '
            f'(stroke (width 0.05) (type solid)) (fill none) (layer "{crtyd_layer}") (uuid "{uid(f"cy_{c.ref}")}"))'),
        ])
        for p in c.pads:
            n_idx = net_map.get(p.net, 0)
            if p.pad_type == "np_thru_hole":
                lines.append(
                    f'    (pad "" np_thru_hole circle (at {p.dx:.3f} {p.dy:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") (uuid "{uid(f"pad_{c.ref}_{p.num}")}"))'
                )
            else:
                net_clause = f'(net {n_idx} "{p.net}") ' if p.net else ""
                lines.append(
                    f'    (pad "{p.num}" smd {p.shape} (at {p.dx:.3f} {p.dy:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(layers {pad_layers}) {net_clause}(uuid "{uid(f"pad_{c.ref}_{p.num}")}"))'
                )
        lines.append("  )")

    # Copper traces
    for t_idx, (net, width, pts, layer) in enumerate(traces):
        n_idx = net_map[net]
        for s_idx in range(len(pts) - 1):
            x1, y1 = uv_to_kicad(*pts[s_idx])
            x2, y2 = uv_to_kicad(*pts[s_idx + 1])
            lines.append(
                f'  (segment (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) (width {width:.3f}) '
                f'(layer "{layer}") (net {n_idx}) (uuid "{uid(f"seg_{t_idx}_{s_idx}")}"))'
            )

    # Vias
    for v_idx, (net, vu, vv) in enumerate(vias):
        vx, vy = uv_to_kicad(vu, vv)
        lines.append(
            f'  (via (at {vx:.4f} {vy:.4f}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") '
            f'(net {net_map[net]}) (uuid "{uid(f"via_{v_idx}")}"))'
        )

    lines.append(")")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gbr(val_mm: float) -> int:
    # FSLAX46Y46 -> 4 integer, 6 decimal digits (nanometers in mm -> * 1e6)
    return round(val_mm * 1_000_000)


def write_gerbers_and_drill(
    gerber_dir: Path,
    mech: dict,
    comps: list[CompDef],
    traces: list[tuple[str, float, list[tuple[float, float]], str]],
    vias: list[tuple[str, float, float]],
) -> None:
    """Emit standards-compliant RS-274X Gerber files and Excellon drill file."""
    gerber_dir.mkdir(parents=True, exist_ok=True)
    bw, bh, _ = mech["pcb"]["recommended_board_mm"]
    br = float(mech["pcb"]["board_r"])
    ox, oy = bw / 2.0, bh / 2.0  # Gerber origin at board bottom-left (0,0)

    def uv_to_gbr(u: float, v: float) -> tuple[float, float]:
        return (round(ox + u, 4), round(oy + v, 4))

    header_base = [
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "G04 Generated by RoastProbe BLE parametric EDA script (MIT License)*",
    ]

    # 1. Edge_Cuts.gm1 (rounded rectangle approximated as 4 straights + 4 quarter-circle arc polylines)
    ec = header_base + ["%TF.FileFunction,Profile,NP*%", "%ADD10C,0.100000*%", "D10*"]
    hw, hh = bw / 2.0, bh / 2.0
    corners = [
        (hw - br, hh - br, 0, 90),
        (-hw + br, hh - br, 90, 180),
        (-hw + br, -hh + br, 180, 270),
        (hw - br, -hh + br, 270, 360),
    ]
    pts_outline: list[tuple[float, float]] = []
    for cu, cv, a0, a1 in corners:
        for step in range(9):
            ang = math.radians(a0 + (a1 - a0) * step / 8.0)
            pts_outline.append(uv_to_gbr(cu + br * math.cos(ang), cv + br * math.sin(ang)))
    pts_outline.append(pts_outline[0])
    x0, y0 = pts_outline[0]
    ec.append(f"X{mm_to_gbr(x0)}Y{mm_to_gbr(y0)}D02*")
    for px, py in pts_outline[1:]:
        ec.append(f"X{mm_to_gbr(px)}Y{mm_to_gbr(py)}D01*")
    ec.append("M02*")
    (gerber_dir / "roastprobe-ble-Edge_Cuts.gm1").write_text("\n".join(ec) + "\n", encoding="utf-8")

    # 2. Copper & Solder Mask & Silkscreen layers
    for side, cu_ext, mask_ext, silk_ext, layer_name in [
        ("Top", "gtl", "gts", "gto", "F.Cu"),
        ("Bot", "gbl", "gbs", "gbo", "B.Cu"),
    ]:
        # Build aperture table dynamically for SMD pads + trace widths
        apertures: dict[tuple[str, float, float], int] = {}

        def get_ap(shape: str, w: float, h: float, aps: dict[tuple[str, float, float], int] = apertures) -> int:
            key = (shape, round(w, 3), round(h, 3))
            if key not in aps:
                aps[key] = 10 + len(aps)
            return aps[key]

        cu_cmds: list[str] = []
        mask_cmds: list[str] = []
        silk_cmds: list[str] = []

        # Pads
        for c in comps:
            if c.layer != layer_name or c.category == "mechanical":
                continue
            for p in c.pads:
                rdx, rdy = rotate_pt(p.dx, p.dy, c.rot)
                # Note KiCad dy is down -> convert to +v up by negating rdy
                pu, pv = c.u + rdx, c.v - rdy
                gx, gy = uv_to_gbr(pu, pv)
                pw, ph = (p.h, p.w) if round(c.rot) % 180 == 90 else (p.w, p.h)
                d_cu = get_ap("R", pw, ph)
                cu_cmds.append(f"D{d_cu}*")
                cu_cmds.append(f"X{mm_to_gbr(gx)}Y{mm_to_gbr(gy)}D03*")
                d_mk = get_ap("R", pw + 0.1, ph + 0.1)
                mask_cmds.append(f"D{d_mk}*")
                mask_cmds.append(f"X{mm_to_gbr(gx)}Y{mm_to_gbr(gy)}D03*")

        # Vias on copper
        d_via = get_ap("C", 0.6, 0.6)
        cu_cmds.append(f"D{d_via}*")
        for _, vu, vv in vias:
            gx, gy = uv_to_gbr(vu, vv)
            cu_cmds.append(f"X{mm_to_gbr(gx)}Y{mm_to_gbr(gy)}D03*")

        # Traces on copper
        for _, width, pts, tlayer in traces:
            if tlayer != layer_name:
                continue
            d_tr = get_ap("C", width, width)
            cu_cmds.append(f"D{d_tr}*")
            gx0, gy0 = uv_to_gbr(*pts[0])
            cu_cmds.append(f"X{mm_to_gbr(gx0)}Y{mm_to_gbr(gy0)}D02*")
            for pu, pv in pts[1:]:
                gx, gy = uv_to_gbr(pu, pv)
                cu_cmds.append(f"X{mm_to_gbr(gx)}Y{mm_to_gbr(gy)}D01*")

        # Silkscreen component boxes
        d_silk = get_ap("C", 0.15, 0.15)
        silk_cmds.append(f"D{d_silk}*")
        for c in comps:
            if c.layer != layer_name or c.category == "mechanical":
                continue
            hwc, hhc = c.body_w / 2.0, c.body_h / 2.0
            box = [
                uv_to_gbr(c.u - hwc, c.v - hhc),
                uv_to_gbr(c.u + hwc, c.v - hhc),
                uv_to_gbr(c.u + hwc, c.v + hhc),
                uv_to_gbr(c.u - hwc, c.v + hhc),
                uv_to_gbr(c.u - hwc, c.v - hhc),
            ]
            silk_cmds.append(f"X{mm_to_gbr(box[0][0])}Y{mm_to_gbr(box[0][1])}D02*")
            for bx, by in box[1:]:
                silk_cmds.append(f"X{mm_to_gbr(bx)}Y{mm_to_gbr(by)}D01*")

        ap_defs = []
        for (shape, w, h), dcode in sorted(apertures.items(), key=lambda kv: kv[1]):
            if shape == "C":
                ap_defs.append(f"%ADD{dcode}C,{w:.6f}*%")
            else:
                ap_defs.append(f"%ADD{dcode}R,{w:.6f}X{h:.6f}*%")

        cu_fn = f"roastprobe-ble-{'F_Cu' if side == 'Top' else 'B_Cu'}.{cu_ext}"
        mk_fn = f"roastprobe-ble-{'F_Mask' if side == 'Top' else 'B_Mask'}.{mask_ext}"
        sk_fn = f"roastprobe-ble-{'F_Silkscreen' if side == 'Top' else 'B_Silkscreen'}.{silk_ext}"

        (gerber_dir / cu_fn).write_text(
            "\n".join(header_base + [f"%TF.FileFunction,Copper,L{1 if side == 'Top' else 2},{side}*%"] + ap_defs + cu_cmds + ["M02*"]) + "\n",
            encoding="utf-8",
        )
        (gerber_dir / mk_fn).write_text(
            "\n".join(header_base + [f"%TF.FileFunction,Soldermask,{side}*%"] + ap_defs + mask_cmds + ["M02*"]) + "\n",
            encoding="utf-8",
        )
        (gerber_dir / sk_fn).write_text(
            "\n".join(header_base + [f"%TF.FileFunction,Legend,{side}*%"] + ap_defs + silk_cmds + ["M02*"]) + "\n",
            encoding="utf-8",
        )

    # 3. Excellon Drill file (drill.drl): T1 = 0.30 mm vias, T2 = 2.90 mm M2.5 mounting holes
    drl = [
        "M48",
        "; RoastProbe BLE Excellon Drill File (METRIC)",
        "FMAT,2",
        "METRIC,TZ",
        "T1C0.3000",
        "T2C2.9000",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for _, vu, vv in vias:
        gx, gy = uv_to_gbr(vu, vv)
        drl.append(f"X{gx:.3f}Y{gy:.3f}")
    drl.append("T2")
    for bu, bv in mech["pcb"]["boss_centers_uv"]:
        gx, gy = uv_to_gbr(float(bu), float(bv))
        drl.append(f"X{gx:.3f}Y{gy:.3f}")
    drl.extend(["T0", "M30"])
    (gerber_dir / "roastprobe-ble-drill.drl").write_text("\n".join(drl) + "\n", encoding="utf-8")


def write_jlcpcb_bom_cpl(mfg_dir: Path, mech: dict, comps: list[CompDef]) -> None:
    bw, bh, _ = mech["pcb"]["recommended_board_mm"]
    ox, oy = bw / 2.0, bh / 2.0

    # Group BOM rows by (value, footprint, lcsc, dnp)
    grouped: dict[tuple[str, str, str, bool], list[str]] = {}
    for c in comps:
        if c.category == "mechanical":
            continue
        key = (c.value, c.footprint, c.lcsc, c.dnp)
        grouped.setdefault(key, []).append(c.ref)

    with (mfg_dir / "bom_jlcpcb.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity", "DNP"])
        for (val, fp, lcsc, dnp), refs in grouped.items():
            w.writerow([val, ",".join(refs), fp, lcsc, len(refs), "DNP" if dnp else ""])

    with (mfg_dir / "cpl_jlcpcb.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if c.category == "mechanical" or c.dnp:
                continue
            mx = round(ox + c.u, 3)
            my = round(oy + c.v, 3)
            layer = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{mx:.3f}mm", f"{my:.3f}mm", layer, f"{c.rot:.1f}"])


def write_svg_preview(out_path: Path, mech: dict, comps: list[CompDef], traces: list, vias: list) -> None:
    """Render an engineering vector preview of the PCB aligned with Phase 1 enclosure cavity & keepouts."""
    bw, bh, _ = mech["pcb"]["recommended_board_mm"]
    br = float(mech["pcb"]["board_r"])
    cw, ch = mech["pcb"]["cavity_mm"]
    ko = mech["pcb"]["underside_keepout"]
    disp = mech["display"]

    scale = 10.0  # 10 px per mm -> 1200 x 720 canvas
    margin_x, margin_y = 90.0, 95.0
    svg_w = int(cw * scale + 2 * margin_x)
    svg_h = int(ch * scale + 2 * margin_y + 40)

    def px(u: float) -> float:
        return margin_x + (cw / 2.0 + u) * scale

    def py(v: float) -> float:
        return margin_y + (ch / 2.0 - v) * scale

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}">',
        '  <rect width="100%" height="100%" fill="#141819"/>',
        '  <style>text { font-family: system-ui, -apple-system, sans-serif; }</style>',
        f'  <text x="{margin_x}" y="38" fill="#f0efec" font-size="22" font-weight="700">RoastProbe BLE Rev 2.0 — 2-Layer PCB (103.4 × 51.4 mm, R4) vs Phase 1 Cavity</text>',
        f'  <text x="{margin_x}" y="62" fill="#9fb0b4" font-size="13">Aligned 100% to MECHANICAL_INTERFACE.json | 4×M2.5 @ 96×44mm | SW1–3 exact | Probe A/B @ u=±25, v=+20.9 | USB-C @ +u</text>',
        # Phase 1 cavity outline (dashed reference)
        f'  <rect x="{px(-cw / 2):.1f}" y="{py(ch / 2):.1f}" width="{cw * scale:.1f}" height="{ch * scale:.1f}" rx="{4 * scale:.1f}" fill="none" stroke="#5c6f73" stroke-width="1.5" stroke-dasharray="6,4"/>',
        # PCB substrate (FR4 dark slate-green)
        f'  <rect x="{px(-bw / 2):.1f}" y="{py(bh / 2):.1f}" width="{bw * scale:.1f}" height="{bh * scale:.1f}" rx="{br * scale:.1f}" fill="#1b3a36" stroke="#4fd1a5" stroke-width="2"/>',
        # Display aperture projection (dashed reference)
        (f'  <rect x="{px(disp["center_uv"][0] - disp["aperture_mm"][0] / 2):.1f}" y="{py(disp["center_uv"][1] + disp["aperture_mm"][1] / 2):.1f}" '
        f'width="{disp["aperture_mm"][0] * scale:.1f}" height="{disp["aperture_mm"][1] * scale:.1f}" rx="12" fill="rgba(42,120,214,0.08)" stroke="#3987e5" stroke-width="1.2" stroke-dasharray="4,4"/>'),
        f'  <text x="{px(disp["center_uv"][0] - 8.0):.1f}" y="{py(disp["center_uv"][1] - 9.0):.1f}" fill="#7db3f5" font-size="11" text-anchor="middle">2.13" OLED Aperture (51×26mm)</text>',
        # B.Cu underside keepout zone (hatched red)
        (f'  <rect x="{px(ko["u"][0]):.1f}" y="{py(ko["v"][1]):.1f}" width="{(ko["u"][1] - ko["u"][0]) * scale:.1f}" height="{(ko["v"][1] - ko["v"][0]) * scale:.1f}" '
        f'fill="rgba(224,72,72,0.16)" stroke="#e66767" stroke-width="1.5" stroke-dasharray="5,3"/>'),
        f'  <text x="{px(0):.1f}" y="{py(17.8):.1f}" fill="#f29b9b" font-size="10.5" text-anchor="middle" font-weight="600">B.Cu KEEPOUT (Stand Bridge, 0 B.Cu parts)</text>',
    ]

    # Copper traces
    for net, width, pts, layer in traces:
        color = "#d95926" if layer == "F.Cu" else "#3987e5"
        d_str = "M " + " L ".join(f"{px(u):.1f} {py(v):.1f}" for u, v in pts)
        out.append(f'  <path d="{d_str}" fill="none" stroke="{color}" stroke-width="{max(1.5, width * scale * 0.55):.1f}" stroke-linecap="round" stroke-linejoin="round" opacity="0.72"/>')

    # Mounting hole keepouts & drills
    for bu, bv in mech["pcb"]["boss_centers_uv"]:
        out.append(f'  <circle cx="{px(bu):.1f}" cy="{py(bv):.1f}" r="{4.0 * scale:.1f}" fill="none" stroke="#f0b429" stroke-width="1" stroke-dasharray="3,3"/>')
        out.append(f'  <circle cx="{px(bu):.1f}" cy="{py(bv):.1f}" r="{1.45 * scale:.1f}" fill="#141819" stroke="#f0efec" stroke-width="1.5"/>')

    # Components
    for c in comps:
        if c.category == "mechanical":
            continue
        x0 = px(c.u - c.body_w / 2.0)
        y0 = py(c.v + c.body_h / 2.0)
        w_px, h_px = c.body_w * scale, c.body_h * scale
        if c.dnp:
            fill, stroke, dash = "rgba(180,180,190,0.12)", "#9ca3af", ' stroke-dasharray="3,2"'
        elif c.layer == "B.Cu":
            fill, stroke, dash = "rgba(57,135,229,0.28)", "#60a5fa", ""
        elif c.ref in ("J2", "SW3"):
            fill, stroke, dash = "rgba(235,104,52,0.35)", "#eb6834", ""
        elif c.ref == "J3":
            fill, stroke, dash = "rgba(27,175,122,0.35)", "#1baf7a", ""
        else:
            fill, stroke, dash = "rgba(240,239,236,0.18)", "#e2e8f0", ""
        out.append(f'  <rect x="{x0:.1f}" y="{y0:.1f}" width="{w_px:.1f}" height="{h_px:.1f}" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="1.3"{dash}/>')
        if w_px >= 26 or c.ref.startswith(("U", "J", "SW", "BZ", "D1")):
            out.append(f'  <text x="{px(c.u):.1f}" y="{py(c.v) + 4:.1f}" fill="#f8fafc" font-size="10" font-weight="600" text-anchor="middle">{c.ref}</text>')

    # Vias
    for _, vu, vv in vias:
        out.append(f'  <circle cx="{px(vu):.1f}" cy="{py(vv):.1f}" r="3.0" fill="#eab308" stroke="#141819" stroke-width="1"/>')

    # Legend bar at bottom
    ly = svg_h - 32
    legend = [
        ("#eb6834", "F.Cu Traces / Probe A (Core)"),
        ("#1baf7a", "Probe B (Ambient)"),
        ("#3987e5", "B.Cu Traces / OLED Aperture"),
        ("#e66767", "B.Cu Keepout (Stand Bridge)"),
        ("#9ca3af", "DNP Optional (MAX31855K / Li-Ion)"),
    ]
    lx = margin_x
    for col, label in legend:
        out.append(f'  <rect x="{lx:.0f}" y="{ly - 10}" width="12" height="12" rx="2" fill="{col}"/>')
        out.append(f'  <text x="{lx + 18:.0f}" y="{ly}" fill="#d4dbdc" font-size="12">{label}</text>')
        lx += 205

    out.append("</svg>")
    out_path.write_text("\n".join(out) + "\n", encoding="utf-8")


def main() -> None:
    mech = json.loads(MECH_JSON.read_text(encoding="utf-8"))
    comps, traces, vias = build_design(mech)
    MFG_DIR.mkdir(parents=True, exist_ok=True)
    write_kicad_pro(PCB_DIR / "roastprobe-ble.kicad_pro")
    write_kicad_sch(PCB_DIR / "roastprobe-ble.kicad_sch", comps)
    write_kicad_pcb(PCB_DIR / "roastprobe-ble.kicad_pcb", mech, comps, traces, vias)
    write_gerbers_and_drill(GERBER_DIR, mech, comps, traces, vias)
    write_jlcpcb_bom_cpl(MFG_DIR, mech, comps)
    write_svg_preview(MFG_DIR / "pcb_preview.svg", mech, comps, traces, vias)
    print(f"Generated KiCad 8 project, schematic, PCB ({len(comps)} footprints, {len(traces)} routed nets, {len(vias)} vias), Gerbers, Drill, JLCPCB BOM/CPL, and SVG preview.")


if __name__ == "__main__":
    main()
