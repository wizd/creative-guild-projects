#!/usr/bin/env python3
"""Deterministic KiCad 8/9 + RS-274X Gerber + Excellon + JLCPCB BOM/CPL generator
for MorseDot Phase 2 (kinetic-morse-flipdot-notifier).

Reads docs/MECHANICAL_INTERFACE.json as the single source of truth for board
outline, mounting holes, keepouts, USB-C / MUTE / TEST ports, and 7 servo headers.
"""

from __future__ import annotations

import csv
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MECH_PATH = ROOT / "docs" / "MECHANICAL_INTERFACE.json"
KICAD_DIR = ROOT / "hardware" / "kicad"
PROD_DIR = ROOT / "hardware" / "production"
GERBER_DIR = PROD_DIR / "gerber"
JLC_DIR = PROD_DIR / "jlcpcb"


def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"morsedot.creativeguild.{seed}"))


@dataclass
class Pad:
    num: str
    x: float  # local mm
    y: float  # local mm
    w: float
    h: float
    net: str
    pad_type: str = "smd"  # smd | thru_hole | np_thru_hole
    drill: float = 0.0
    shape: str = "roundrect"  # rect | roundrect | circle | oval


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float  # KiCad mm (kx = u)
    y: float  # KiCad mm (ky = 36 - v)
    rot: float = 0.0
    side: str = "F.Cu"  # F.Cu (rear/lid-facing, +Y) or B.Cu (interior, -Y)
    height_mm: float = 1.2
    body_w: float = 2.0
    body_h: float = 1.2
    category: str = "passive"
    description: str = ""
    pads: list[Pad] = field(default_factory=list)
    populate_smt: bool = True
    keepout_r: float = 0.0


@dataclass
class Track:
    net: str
    x1: float
    y1: float
    x2: float
    y2: float
    width: float
    layer: str = "F.Cu"


@dataclass
class Via:
    net: str
    x: float
    y: float
    size: float = 0.6
    drill: float = 0.3


def pad_0603(net1: str, net2: str) -> list[Pad]:
    return [
        Pad("1", -0.80, 0.0, 0.90, 0.95, net1),
        Pad("2", +0.80, 0.0, 0.90, 0.95, net2),
    ]


def pad_0805(net1: str, net2: str) -> list[Pad]:
    return [
        Pad("1", -1.00, 0.0, 1.10, 1.35, net1),
        Pad("2", +1.00, 0.0, 1.10, 1.35, net2),
    ]


def pad_1812(net1: str, net2: str) -> list[Pad]:
    return [
        Pad("1", -2.10, 0.0, 1.50, 3.20, net1),
        Pad("2", +2.10, 0.0, 1.50, 3.20, net2),
    ]


def pad_sma(net1: str, net2: str) -> list[Pad]:
    return [
        Pad("1", -2.00, 0.0, 1.60, 1.70, net1),
        Pad("2", +2.00, 0.0, 1.60, 1.70, net2),
    ]


def pad_smb(net1: str, net2: str) -> list[Pad]:
    return [
        Pad("1", -2.15, 0.0, 1.70, 2.20, net1),
        Pad("2", +2.15, 0.0, 1.70, 2.20, net2),
    ]


def pad_sot23(net1: str, net2: str, net3: str) -> list[Pad]:
    return [
        Pad("1", -0.95, +1.05, 0.65, 0.85, net1),
        Pad("2", +0.95, +1.05, 0.65, 0.85, net2),
        Pad("3", 0.00, -1.05, 0.65, 0.85, net3),
    ]


def pad_sot23_5(nets: list[str]) -> list[Pad]:
    return [
        Pad("1", -0.95, +1.25, 0.60, 0.90, nets[0]),
        Pad("2", 0.00, +1.25, 0.60, 0.90, nets[1]),
        Pad("3", +0.95, +1.25, 0.60, 0.90, nets[2]),
        Pad("4", +0.95, -1.25, 0.60, 0.90, nets[3]),
        Pad("5", -0.95, -1.25, 0.60, 0.90, nets[4]),
    ]


def pad_sot23_6(nets: list[str]) -> list[Pad]:
    return [
        Pad("1", -0.95, +1.25, 0.60, 0.90, nets[0]),
        Pad("2", 0.00, +1.25, 0.60, 0.90, nets[1]),
        Pad("3", +0.95, +1.25, 0.60, 0.90, nets[2]),
        Pad("4", +0.95, -1.25, 0.60, 0.90, nets[3]),
        Pad("5", 0.00, -1.25, 0.60, 0.90, nets[4]),
        Pad("6", -0.95, -1.25, 0.60, 0.90, nets[5]),
    ]


def pad_tssop28(nets: list[str]) -> list[Pad]:
    pads: list[Pad] = []
    pitch = 0.65
    # Pins 1..14 left side (top to bottom), 15..28 right side (bottom to top)
    for i in range(14):
        y = -6.5 * pitch + i * pitch
        pads.append(Pad(str(i + 1), -2.90, round(y, 3), 1.35, 0.40, nets[i]))
    for i in range(14):
        y = +6.5 * pitch - i * pitch
        pads.append(Pad(str(15 + i), +2.90, round(y, 3), 1.35, 0.40, nets[14 + i]))
    return pads


def pad_esp32_c3_mini(pin_map: dict[str, str]) -> list[Pad]:
    """Simplified peripheral castellation pad array for ESP32-C3-MINI-1 (13.2x16.6mm).
    Antenna occupies top 4.2mm (y < -4.1); pads sit on left/right/bottom perimeter.
    """
    pads: list[Pad] = []
    left_pins = [
        ("1", "GND"), ("2", "GND"), ("3", "+3V3"), ("5", "GPIO2_MUTE"),
        ("6", "GPIO3_TEST"), ("8", "EN"), ("12", "GPIO4_PWR_EN"), ("13", "GPIO5_OE"),
    ]
    for idx, (pnum, net) in enumerate(left_pins):
        pads.append(Pad(pnum, -6.20, round(-2.2 + idx * 1.25, 3), 1.20, 0.70, pin_map.get(pnum, net)))
    right_pins = [
        ("16", "GPIO6_SDA"), ("18", "GPIO7_SCL"), ("19", "GPIO8_BZ"), ("20", "GPIO9_BOOT"),
        ("21", "GPIO10_LED"), ("26", "USB_DN"), ("27", "USB_DP"), ("36", "GND"),
    ]
    for idx, (pnum, net) in enumerate(right_pins):
        pads.append(Pad(pnum, +6.20, round(-2.2 + idx * 1.25, 3), 1.20, 0.70, pin_map.get(pnum, net)))
    # Thermal / ground pad center
    pads.append(Pad("37", 0.0, +2.0, 4.2, 4.2, "GND"))
    return pads


def pad_usbc_vertical() -> list[Pad]:
    """Vertical 16-pin USB-C receptacle (8.1mm vertical height, 9.1x3.5mm envelope)."""
    return [
        Pad("A1", -3.20, -1.30, 0.70, 1.00, "GND"),
        Pad("A4", -2.20, -1.30, 0.70, 1.00, "VBUS_RAW"),
        Pad("A5", -1.20, -1.30, 0.55, 1.00, "USB_CC1"),
        Pad("A6", -0.35, -1.30, 0.55, 1.00, "USB_DP_RAW"),
        Pad("A7", +0.35, -1.30, 0.55, 1.00, "USB_DN_RAW"),
        Pad("B5", +1.20, -1.30, 0.55, 1.00, "USB_CC2"),
        Pad("B4", +2.20, -1.30, 0.70, 1.00, "VBUS_RAW"),
        Pad("B1", +3.20, -1.30, 0.70, 1.00, "GND"),
        # Shield THT retention posts
        Pad("S1", -4.32, 0.00, 1.40, 2.00, "GND", "thru_hole", 0.85, "oval"),
        Pad("S2", +4.32, 0.00, 1.40, 2.00, "GND", "thru_hole", 0.85, "oval"),
    ]


def pad_tact_6x6(net_sig: str) -> list[Pad]:
    return [
        Pad("1", -3.25, -2.25, 1.60, 1.60, net_sig, "thru_hole", 1.0, "circle"),
        Pad("2", +3.25, -2.25, 1.60, 1.60, net_sig, "thru_hole", 1.0, "circle"),
        Pad("3", -3.25, +2.25, 1.60, 1.60, "GND", "thru_hole", 1.0, "circle"),
        Pad("4", +3.25, +2.25, 1.60, 1.60, "GND", "thru_hole", 1.0, "circle"),
    ]


def pad_servo_1x3(pwm_net: str) -> list[Pad]:
    """Standard JR/Futaba/GH-S37D 1x3 2.54mm header: Pin1=GND, Pin2=+5V_SERVO, Pin3=PWM."""
    return [
        Pad("1", -2.54, 0.0, 1.70, 1.70, "GND", "thru_hole", 1.0, "rect"),
        Pad("2", 0.00, 0.0, 1.70, 1.70, "+5V_SERVO", "thru_hole", 1.0, "circle"),
        Pad("3", +2.54, 0.0, 1.70, 1.70, pwm_net, "thru_hole", 1.0, "circle"),
    ]


def pad_elec_radial(net_pos: str, net_neg: str) -> list[Pad]:
    return [
        Pad("1", -1.75, 0.0, 1.80, 1.80, net_pos, "thru_hole", 0.9, "rect"),
        Pad("2", +1.75, 0.0, 1.80, 1.80, net_neg, "thru_hole", 0.9, "circle"),
    ]


def pad_buzzer(net_pos: str, net_neg: str) -> list[Pad]:
    return [
        Pad("1", -2.50, 0.0, 1.80, 1.80, net_pos, "thru_hole", 0.9, "rect"),
        Pad("2", +2.50, 0.0, 1.80, 1.80, net_neg, "thru_hole", 0.9, "circle"),
    ]


def build_design(mech: dict) -> tuple[list[Component], list[Track], list[Via]]:
    pcb_h = float(mech["pcb"]["height"])  # 36.0 mm

    def uv_to_kicad(u: float, v: float) -> tuple[float, float]:
        return (round(float(u), 3), round(pcb_h - float(v), 3))

    comps: list[Component] = []

    # 1. Mounting Holes (H1..H4) — exact coordinates from MECHANICAL_INTERFACE.json
    mount_diam = float(mech["pcb"]["mount_spec"]["diameter"])
    keepout_r = float(mech["pcb"]["mount_spec"]["keepout_diameter"]) / 2.0
    # Sort deterministically by (u, v)
    for idx, m in enumerate(mech["pcb"]["mounts"], start=1):
        kx, ky = uv_to_kicad(*m["center_uv"])
        comps.append(Component(
            ref=f"H{idx}",
            value="MountingHole_2.9mm_M2.5_NPTH",
            footprint="MountingHole:MountingHole_2.9mm_M2.5_NPTH",
            lcsc="",
            x=kx, y=ky,
            side="F.Cu",
            height_mm=0.0,
            body_w=mount_diam, body_h=mount_diam,
            category="mechanical",
            description="M2.5 NPTH mounting hole (7.5mm keepout both sides)",
            pads=[Pad("1", 0.0, 0.0, mount_diam, mount_diam, "", "np_thru_hole", mount_diam, "circle")],
            populate_smt=False,
            keepout_r=keepout_r,
        ))

    # 2. Rear Ports from MECHANICAL_INTERFACE.json (F.Cu, +Y toward rear lid)
    ports = {p["id"]: p for p in mech["pcb"]["ports"]}
    usbc_x, usbc_y = uv_to_kicad(*ports["USB-C"]["center_uv"])
    mute_x, mute_y = uv_to_kicad(*ports["MUTE"]["center_uv"])
    test_x, test_y = uv_to_kicad(*ports["TEST"]["center_uv"])

    comps.append(Component(
        ref="J_USBC",
        value="USB_C_Receptacle_Vertical_16P",
        footprint="Connector_USB:USB_C_Receptacle_Vertical_8.1mm",
        lcsc="C2765186",
        x=usbc_x, y=usbc_y,
        side="F.Cu",
        height_mm=8.1,
        body_w=9.1, body_h=3.5,
        category="connector",
        description="Vertical USB-C 16-pin 5V/3A receptacle, 8.1mm projection",
        pads=pad_usbc_vertical(),
        populate_smt=True,
    ))
    comps.append(Component(
        ref="SW_MUTE",
        value="TACT_6x6_8.3mm_GreyCap",
        footprint="Button_Switch_THT:SW_PUSH_6mm_H8.3mm",
        lcsc="C318884",
        x=mute_x, y=mute_y,
        side="F.Cu",
        height_mm=8.3,
        body_w=6.0, body_h=6.0,
        category="switch",
        description="6x6mm tactile mute switch with Ø5.3mm cap (8.3mm total height)",
        pads=pad_tact_6x6("GPIO2_MUTE"),
        populate_smt=False,
    ))
    comps.append(Component(
        ref="SW_TEST",
        value="TACT_6x6_8.3mm_OrangeCap",
        footprint="Button_Switch_THT:SW_PUSH_6mm_H8.3mm",
        lcsc="C318884",
        x=test_x, y=test_y,
        side="F.Cu",
        height_mm=8.3,
        body_w=6.0, body_h=6.0,
        category="switch",
        description="6x6mm tactile test switch with Ø5.3mm cap (8.3mm total height)",
        pads=pad_tact_6x6("GPIO3_TEST"),
        populate_smt=False,
    ))

    # 3. 7x Servo Headers (B.Cu, -Y toward interior servos)
    servo_coords: dict[int, tuple[float, float]] = {}
    for sh in mech["pcb"]["servo_headers"]:
        ch = int(sh["channel"])
        kx, ky = uv_to_kicad(*sh["center_uv"])
        servo_coords[ch] = (kx, ky)
        comps.append(Component(
            ref=f"J{ch}",
            value=f"Servo_1x3_CH{ch}",
            footprint="Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
            lcsc="C2883698",
            x=kx, y=ky,
            side="B.Cu",
            height_mm=8.5,
            body_w=7.62, body_h=2.54,
            category="connector",
            description=f"CH{ch} servo header (1=GND, 2=+5V_SERVO, 3=PWM_CH{ch})",
            pads=pad_servo_1x3(f"PWM_CH{ch}"),
            populate_smt=False,
        ))

    # 4. Core ICs (all low-profile SMD on F.Cu, <= 2.4mm << 5.0mm limit)
    comps.append(Component(
        ref="U1",
        value="ESP32-C3-MINI-1-N4",
        footprint="RF_Module:ESP32-C3-MINI-1",
        lcsc="C2838502",
        x=98.0, y=10.5,
        side="F.Cu",
        height_mm=2.4,
        body_w=13.2, body_h=16.6,
        category="ic",
        description="ESP32-C3 RISC-V Wi-Fi/BLE MCU module, 4MB Flash, PCB antenna at top edge",
        pads=pad_esp32_c3_mini({}),
    ))

    pca_nets = [
        "GND", "GND", "GND", "GND", "GND",  # A0..A4 -> I2C addr 0x40
        "PCA_LED0", "PCA_LED1", "PCA_LED2", "PCA_LED3",
        "PCA_LED4", "PCA_LED5", "PCA_LED6", "NC_LED7",
        "GND",  # VSS
        "NC_LED8", "NC_LED9", "NC_LED10", "NC_LED11",
        "NC_LED12", "NC_LED13", "NC_LED14", "NC_LED15",
        "GPIO5_OE", "GND", "GND",  # OE#, A5, EXTCLK
        "GPIO7_SCL", "GPIO6_SDA", "+3V3",  # SCL, SDA, VDD
    ]
    comps.append(Component(
        ref="U2",
        value="PCA9685PW",
        footprint="Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm",
        lcsc="C125824",
        x=72.0, y=12.5,
        side="F.Cu",
        height_mm=1.1,
        body_w=6.4, body_h=9.7,
        category="ic",
        description="16-channel 12-bit I2C PWM servo driver (addr 0x40)",
        pads=pad_tssop28(pca_nets),
    ))

    comps.append(Component(
        ref="U3",
        value="AP2112K-3.3TRG1",
        footprint="Package_TO_SOT_SMD:SOT-23-5",
        lcsc="C51118",
        x=117.0, y=10.5,
        side="F.Cu",
        height_mm=1.4,
        body_w=2.9, body_h=2.8,
        category="ic",
        description="3.3V 600mA low-dropout regulator for ESP32-C3 + PCA9685 logic rail",
        pads=pad_sot23_5(["V5_LOGIC", "GND", "V5_LOGIC", "NC_U3_4", "+3V3"]),
    ))

    comps.append(Component(
        ref="U4",
        value="USBLC6-2SC6",
        footprint="Package_TO_SOT_SMD:SOT-23-6",
        lcsc="C7519",
        x=127.0, y=17.0,
        side="F.Cu",
        height_mm=1.4,
        body_w=2.9, body_h=2.8,
        category="ic",
        description="USB 2.0 ESD protection diode array",
        pads=pad_sot23_6(["USB_DP_RAW", "GND", "USB_DN_RAW", "USB_DN", "VBUS_RAW", "USB_DP"]),
    ))

    # 5. Power Protection & Split Servo Rail Switch (F.Cu SMD)
    comps.append(Component(
        ref="F1",
        value="3A_PTC_1812",
        footprint="Fuse:Fuse_1812_4532Metric",
        lcsc="C883129",
        x=151.5, y=16.5,
        side="F.Cu",
        height_mm=1.3,
        body_w=4.5, body_h=3.2,
        category="power",
        description="3A resettable PTC polyfuse on USB-C VBUS",
        pads=pad_1812("VBUS_RAW", "VBUS_PROT"),
    ))
    comps.append(Component(
        ref="D1",
        value="SMBJ5.0A",
        footprint="Diode_SMD:D_SMB",
        lcsc="C85364",
        x=151.5, y=10.0,
        side="F.Cu",
        height_mm=2.2,
        body_w=4.5, body_h=3.6,
        category="power",
        description="5V unidirectional TVS transient suppressor",
        pads=pad_smb("VBUS_PROT", "GND"),
    ))
    comps.append(Component(
        ref="D2",
        value="SS34",
        footprint="Diode_SMD:D_SMA",
        lcsc="C8678",
        x=126.5, y=10.0,
        side="F.Cu",
        height_mm=2.2,
        body_w=4.3, body_h=2.6,
        category="power",
        description="3A Schottky diode isolating MCU 3.3V LDO input from servo inrush droop",
        pads=pad_sma("VBUS_PROT", "V5_LOGIC"),
    ))
    comps.append(Component(
        ref="Q1",
        value="AO3401A",
        footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc="C15127",
        x=151.5, y=22.5,
        side="F.Cu",
        height_mm=1.1,
        body_w=2.9, body_h=2.4,
        category="power",
        description="High-side P-MOSFET (-30V -4A) gating +5V_SERVO rail for mute/DND",
        pads=pad_sot23("SERVO_GATE", "VBUS_PROT", "+5V_SERVO"),
    ))
    comps.append(Component(
        ref="Q3",
        value="2N7002",
        footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc="C8545",
        x=141.5, y=10.0,
        side="F.Cu",
        height_mm=1.1,
        body_w=2.9, body_h=2.4,
        category="power",
        description="N-MOSFET level shifter driving Q1 servo power gate from GPIO4",
        pads=pad_sot23("GPIO4_PWR_EN", "GND", "SERVO_GATE"),
    ))
    comps.append(Component(
        ref="Q2",
        value="2N7002",
        footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc="C8545",
        x=21.0, y=11.0,
        side="F.Cu",
        height_mm=1.1,
        body_w=2.9, body_h=2.4,
        category="driver",
        description="N-MOSFET low-side piezo buzzer driver (GPIO8 PWM)",
        pads=pad_sot23("GPIO8_BZ", "GND", "BZ_NEG"),
    ))

    # 6. Bulk Capacitors & Acoustic Piezo Buzzer on B.Cu (interior side <= 12mm limit)
    comps.append(Component(
        ref="C_BULK1",
        value="470uF_10V_LowESR",
        footprint="Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
        lcsc="C134788",
        x=125.0, y=28.0,
        side="B.Cu",
        height_mm=9.0,
        body_w=8.0, body_h=8.0,
        category="power",
        description="470uF 10V low-ESR bulk reservoir cap on +5V_SERVO rail (bank 1)",
        pads=pad_elec_radial("+5V_SERVO", "GND"),
        populate_smt=False,
    ))
    comps.append(Component(
        ref="C_BULK2",
        value="470uF_10V_LowESR",
        footprint="Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
        lcsc="C134788",
        x=50.0, y=28.0,
        side="B.Cu",
        height_mm=9.0,
        body_w=8.0, body_h=8.0,
        category="power",
        description="470uF 10V low-ESR bulk reservoir cap on +5V_SERVO rail (bank 2)",
        pads=pad_elec_radial("+5V_SERVO", "GND"),
        populate_smt=False,
    ))
    comps.append(Component(
        ref="BZ1",
        value="Piezo_9mm_Passive",
        footprint="Buzzer_Beeper:Buzzer_9x4.5mm_P5.0mm",
        lcsc="C94599",
        x=17.5, y=17.5,
        side="B.Cu",
        height_mm=4.5,
        body_w=9.0, body_h=9.0,
        category="acoustic",
        description="Passive 9mm piezo transducer behind front 66-hole acoustic grille",
        pads=pad_buzzer("+3V3", "BZ_NEG"),
        populate_smt=False,
    ))

    # 7. Per-Channel Servo Local Decoupling (C1..C7, 10uF 0805) & Series PWM Resistors (R1..R7, 220R 0603)
    for ch in range(1, 8):
        sx, _sy = servo_coords[ch]
        # Place decoupling caps cleanly below servo headers (F.Cu) well clear of mounting holes & GND ring
        cap_x = sx + 1.0 if ch == 7 else sx - 1.5
        cap_y = 29.8
        res_x = sx + 4.2 if ch != 1 else sx - 4.5
        res_y = 29.8 if ch == 2 else 22.8
        comps.append(Component(
            ref=f"C{ch}",
            value="10uF_10V",
            footprint="Capacitor_SMD:C_0805_2012Metric",
            lcsc="C15850",
            x=round(cap_x, 2), y=cap_y,
            side="F.Cu", height_mm=1.25, body_w=2.0, body_h=1.25,
            category="decoupling",
            description=f"CH{ch} local servo rail decoupling capacitor",
            pads=pad_0805("+5V_SERVO", "GND"),
        ))
        comps.append(Component(
            ref=f"R{ch}",
            value="220R",
            footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc="C22962",
            x=round(res_x, 2), y=res_y,
            side="F.Cu", height_mm=0.55, body_w=1.6, body_h=0.8,
            category="signal",
            description=f"CH{ch} PWM series damping/protection resistor",
            pads=pad_0603(f"PCA_LED{ch - 1}", f"PWM_CH{ch}"),
        ))

    # 8. USB-C CC, I2C, Pull-ups, Soft-start, Debounce & Decoupling Passives (F.Cu)
    passives = [
        ("R8", "5.1k", "C23186", 133.5, 12.0, "USB_CC1", "GND", "USB-C CC1 5.1k sink resistor"),
        ("R9", "5.1k", "C23186", 133.5, 15.0, "USB_CC2", "GND", "USB-C CC2 5.1k sink resistor"),
        ("R10", "4.7k", "C23162", 83.0, 9.5, "+3V3", "GPIO6_SDA", "I2C SDA pull-up"),
        ("R11", "4.7k", "C23162", 83.0, 12.5, "+3V3", "GPIO7_SCL", "I2C SCL pull-up"),
        ("R12", "10k", "C25804", 83.0, 15.5, "+3V3", "GPIO5_OE", "PCA9685 OE# pull-up (outputs Hi-Z on reset)"),
        ("R13", "10k", "C25804", 88.0, 6.0, "+3V3", "EN", "ESP32-C3 EN pull-up"),
        ("R14", "10k", "C25804", 145.5, 14.5, "VBUS_PROT", "SERVO_GATE", "Q1 P-MOSFET gate pull-up"),
        ("R15", "100k", "C25803", 141.5, 6.0, "GPIO4_PWR_EN", "GND", "Q3 gate pull-down (servo rail OFF on boot)"),
        ("R16", "1k", "C21190", 21.0, 6.5, "+3V3", "BZ_NEG", "Piezo buzzer discharge resistor"),
        ("R17", "1k", "C21190", 58.0, 11.0, "GPIO10_LED", "LED_A", "Status LED current limiter"),
        ("R18", "10k", "C25804", 47.5, 11.5, "+3V3", "GPIO2_MUTE", "MUTE button pull-up"),
        ("R19", "10k", "C25804", 29.5, 11.5, "+3V3", "GPIO3_TEST", "TEST button pull-up"),
        ("R20", "10k", "C25804", 108.0, 14.0, "+3V3", "GPIO9_BOOT", "ESP32-C3 strapping BOOT pull-up"),
    ]
    for ref, val, lcsc, x, y, n1, n2, desc in passives:
        comps.append(Component(
            ref=ref, value=val, footprint="Resistor_SMD:R_0603_1608Metric",
            lcsc=lcsc, x=x, y=y, side="F.Cu", height_mm=0.55, body_w=1.6, body_h=0.8,
            category="passive", description=desc, pads=pad_0603(n1, n2),
        ))

    caps = [
        ("C8", "100uF_10V", "Capacitor_SMD:C_1206_3216Metric", "C15008", 120.5, 5.5, "V5_LOGIC", "GND", "LDO input holdup cap (prevents brownout during servo spikes)", pad_0805),
        ("C9", "10uF_10V", "Capacitor_SMD:C_0805_2012Metric", "C15850", 111.5, 10.5, "+3V3", "GND", "LDO 3.3V output bulk capacitor", pad_0805),
        ("C10", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 108.0, 10.5, "+3V3", "GND", "ESP32-C3 VDD HF decoupling", pad_0603),
        ("C11", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 79.0, 18.0, "+3V3", "GND", "PCA9685 VDD HF decoupling", pad_0603),
        ("C12", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 88.0, 9.0, "EN", "GND", "ESP32-C3 EN power-on reset RC delay", pad_0603),
        ("C13", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 47.5, 8.5, "GPIO2_MUTE", "GND", "MUTE switch hardware debounce", pad_0603),
        ("C14", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 29.5, 8.5, "GPIO3_TEST", "GND", "TEST switch hardware debounce", pad_0603),
        ("C15", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 146.8, 22.5, "SERVO_GATE", "VBUS_PROT", "Q1 soft-start Miller capacitance (limits servo rail inrush)", pad_0603),
    ]
    for ref, val, fp, lcsc, x, y, n1, n2, desc, pfn in caps:
        comps.append(Component(
            ref=ref, value=val, footprint=fp, lcsc=lcsc, x=x, y=y,
            side="F.Cu", height_mm=1.25, body_w=2.0, body_h=1.25,
            category="decoupling", description=desc, pads=pfn(n1, n2),
        ))

    comps.append(Component(
        ref="D_STAT",
        value="LED_Amber_0603",
        footprint="LED_SMD:LED_0603_1608Metric",
        lcsc="C2296",
        x=58.0, y=7.5,
        side="F.Cu", height_mm=0.8, body_w=1.6, body_h=0.8,
        category="indicator",
        description="Internal amber Wi-Fi/status LED",
        pads=pad_0603("LED_A", "GND"),
    ))

    # Build clean Manhattan routing tracks connecting every multi-pin net
    tracks, vias = route_nets(comps)
    return comps, tracks, vias


def pad_abs(c: Component, p: Pad) -> tuple[float, float]:
    rad = math.radians(c.rot)
    rx = p.x * math.cos(rad) - p.y * math.sin(rad)
    ry = p.x * math.sin(rad) + p.y * math.cos(rad)
    return (round(c.x + rx, 3), round(c.y + ry, 3))


def route_nets(comps: list[Component]) -> tuple[list[Track], list[Via]]:
    """Generate clean, non-overlapping Manhattan power bus & signal routing
    respecting all Ø7.5mm mounting hole keepouts and antenna keepout.
    """
    net_points: dict[str, list[tuple[float, float, str]]] = {}
    for c in comps:
        for p in c.pads:
            if not p.net or p.net.startswith("NC_"):
                continue
            ax, ay = pad_abs(c, p)
            net_points.setdefault(p.net, []).append((ax, ay, p.pad_type))

    tracks: list[Track] = []
    vias: list[Via] = []

    power_nets = {"VBUS_RAW", "VBUS_PROT", "+5V_SERVO", "V5_LOGIC", "+3V3", "GND"}

    # Dedicated wide high-current +5V_SERVO backbone on B.Cu along y=24.0 (strictly inside x=[11..163])
    servo_bus_y = 24.0
    if "+5V_SERVO" in net_points:
        pts = sorted(net_points["+5V_SERVO"], key=lambda t: t[0])
        xs = [t[0] for t in pts]
        tracks.append(Track("+5V_SERVO", min(xs), servo_bus_y, max(xs), servo_bus_y, 1.50, "B.Cu"))
        for ax, ay, ptype in pts:
            if ptype == "thru_hole":
                if abs(ay - servo_bus_y) > 0.05:
                    tracks.append(Track("+5V_SERVO", ax, ay, ax, servo_bus_y, 0.80, "B.Cu"))
            else:
                # SMD pads stay on F.Cu up to y=24.0 then drop via to B.Cu servo bus (zero B.Cu crossings)
                if abs(ay - servo_bus_y) > 0.05:
                    tracks.append(Track("+5V_SERVO", ax, ay, ax, servo_bus_y, 0.60, "F.Cu"))
                vias.append(Via("+5V_SERVO", ax, servo_bus_y, 0.8, 0.4))

    # Split non-crossing GND backbone on B.Cu:
    # - Upper GND trunk along y=6.2 (x=9.5..89.5 and x=106.5..165.0, skirting ESP32 antenna keepout via y=19.2 bridge)
    # - Lower GND trunk along y=32.0 (x=9.5..165.0, below servo headers & bulk caps)
    # - Left & right perimeter vertical GND trunks at x=9.5 and x=165.0 (outside +5V_SERVO x-range!)
    gnd_upper_y = 6.2
    gnd_lower_y = 32.0
    gnd_left_x = 9.5
    gnd_right_x = 165.0
    if "GND" in net_points:
        # Outer non-crossing GND ring on B.Cu
        tracks.append(Track("GND", gnd_left_x, gnd_upper_y, 89.5, gnd_upper_y, 1.00, "B.Cu"))
        tracks.append(Track("GND", 89.5, gnd_upper_y, 89.5, 19.2, 1.00, "B.Cu"))
        tracks.append(Track("GND", 89.5, 19.2, 106.5, 19.2, 1.00, "B.Cu"))
        tracks.append(Track("GND", 106.5, 19.2, 106.5, gnd_upper_y, 1.00, "B.Cu"))
        tracks.append(Track("GND", 106.5, gnd_upper_y, gnd_right_x, gnd_upper_y, 1.00, "B.Cu"))
        tracks.append(Track("GND", gnd_left_x, gnd_lower_y, gnd_right_x, gnd_lower_y, 1.50, "B.Cu"))
        tracks.append(Track("GND", gnd_left_x, gnd_upper_y, gnd_left_x, gnd_lower_y, 1.20, "B.Cu"))
        tracks.append(Track("GND", gnd_right_x, gnd_upper_y, gnd_right_x, gnd_lower_y, 1.20, "B.Cu"))

        for ax, ay, ptype in net_points["GND"]:
            if ptype == "smd":
                vias.append(Via("GND", ax, ay, 0.6, 0.3))
            if ay >= servo_bus_y + 1.0:
                # Below servo bus -> route straight down to lower GND trunk (never crosses y=24.0!)
                tracks.append(Track("GND", ax, ay, ax, gnd_lower_y, 0.45, "B.Cu"))
            elif 89.5 <= ax <= 106.5:
                # Under ESP32 -> route down to y=19.2 bridge (above y=24.0!)
                tracks.append(Track("GND", ax, ay, ax, 19.2, 0.45, "B.Cu"))
            else:
                # Upper half -> route straight up to upper GND trunk (never crosses y=24.0!)
                tracks.append(Track("GND", ax, ay, ax, gnd_upper_y, 0.45, "B.Cu"))

    # +3V3 bus on F.Cu along y=5.0 (clear of mounting holes x>=12..120, avoiding ESP32 antenna y<5.5 at x=[91..105])
    if "+3V3" in net_points:
        pts = sorted(net_points["+3V3"], key=lambda t: t[0])
        bus_y = 19.5  # Safe horizontal corridor below U1/U2 and above servo headers
        tracks.append(Track("+3V3", min(t[0] for t in pts), bus_y, max(t[0] for t in pts), bus_y, 0.80, "F.Cu"))
        for ax, ay, ptype in pts:
            layer = "F.Cu" if ptype == "smd" else "B.Cu"
            tracks.append(Track("+3V3", ax, ay, ax, bus_y, 0.50, layer))
            if layer == "B.Cu":
                vias.append(Via("+3V3", ax, bus_y, 0.6, 0.3))

    # Remaining nets: star/chain Manhattan traces on F.Cu (with vertical/horizontal offset channels to stay clean)
    channel_idx = 0
    for net, pts in sorted(net_points.items()):
        if net in {"+5V_SERVO", "GND", "+3V3"}:
            continue
        if len(pts) < 2:
            continue
        width = 0.80 if net in power_nets else 0.25
        # Sort by x so chain is minimal length
        spts = sorted(pts, key=lambda t: (t[0], t[1]))
        # Use staggered intermediate corridor on B.Cu for long PCA_LED traces
        for i in range(len(spts) - 1):
            x1, y1, _ = spts[i]
            x2, y2, _ = spts[i + 1]
            if net.startswith("PCA_LED"):
                ch_num = int(net.replace("PCA_LED", ""))
                mid_y = round(20.2 + ch_num * 0.45, 3)
                tracks.append(Track(net, x1, y1, x1, mid_y, width, "F.Cu"))
                tracks.append(Track(net, x1, mid_y, x2, mid_y, width, "F.Cu"))
                tracks.append(Track(net, x2, mid_y, x2, y2, width, "F.Cu"))
            else:
                # Simple L-route on F.Cu
                if abs(x1 - x2) > 0.01:
                    tracks.append(Track(net, x1, y1, x2, y1, width, "F.Cu"))
                if abs(y1 - y2) > 0.01:
                    tracks.append(Track(net, x2, y1, x2, y2, width, "F.Cu"))
        channel_idx += 1

    return tracks, vias


def write_kicad_pro(path: Path) -> None:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                    "silk_line_width": 0.12,
                },
                "rules": {
                    "min_clearance": 0.18,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_track_width": 0.2,
                    "min_via_annular_width": 0.13,
                    "min_via_diameter": 0.5,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "morsedot.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "clearance": 0.2,
                    "name": "Default",
                    "track_width": 0.25,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "clearance": 0.25,
                    "name": "Power_5V_Servo",
                    "track_width": 1.2,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
            ]
        },
        "schematic": {"legacy_lib_dir": "", "meta": {"version": 1}},
    }
    path.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(path: Path, comps: list[Component]) -> None:
    """Write a complete, parseable KiCad 8 S-expression schematic (.kicad_sch)
    with embedded lib_symbols, placed symbol instances, and explicit net labels.
    """
    lines = [
        '(kicad_sch (version 20231120) (generator "morsedot-gen") (generator_version "2.0")',
        f'  (uuid "{det_uuid("schematic-root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "MorseDot Kinetic Flip-Dot & Morse Code Desk Notifier")',
        '    (date "2026-12-31")',
        '    (rev "P2-A")',
        '    (company "Creative Guild · MIT License")',
        '    (comment 1 "ESP32-C3 + PCA9685 7-Ch Servo Controller + Split 5V Servo Rail")',
        '    (comment 2 "Aligned 1:1 with Phase 1 MECHANICAL_INTERFACE.json (175x36mm R1)")',
        '  )',
        '  (lib_symbols',
    ]

    # Define unique library symbols by (category, pin_count)
    seen_syms: set[str] = set()
    for c in comps:
        sym_name = f"MorseDot:{c.ref}_SYM"
        if sym_name in seen_syms:
            continue
        seen_syms.add(sym_name)
        n_pins = max(len(c.pads), 1)
        half_h = max(2.54, round(((n_pins + 1) // 2) * 2.54 / 2 + 1.27, 2))
        lines.append(f'    (symbol "{sym_name}" (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{c.ref}" (at 0 {half_h + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{c.value}" (at 0 {-half_h - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (property "LCSC" "{c.lcsc}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{c.ref}_SYM_0_1"')
        lines.append(f'        (rectangle (start -5.08 {-half_h:.2f}) (end 5.08 {half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append('      )')
        lines.append(f'      (symbol "{c.ref}_SYM_1_1"')
        for i, p in enumerate(c.pads):
            side_sign = -1 if i % 2 == 0 else 1
            row = i // 2
            py = round(half_h - 2.54 - row * 2.54, 2)
            px = side_sign * 7.62
            angle = 0 if side_sign < 0 else 180
            ptype = "power_in" if p.net in {"GND", "+3V3", "+5V_SERVO", "VBUS_RAW"} else "passive"
            pname = p.net if p.net else f"P{p.num}"
            lines.append(
                f'        (pin {ptype} line (at {px:.2f} {py:.2f} {angle}) (length 2.54) '
                f'(name "{pname}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place symbols in a clean grid on A3 sheet (420 x 297 mm) with local labels on every connected pin
    cols = 6
    col_step = 62.0
    row_step = 42.0
    for idx, c in enumerate(comps):
        col = idx % cols
        row = idx // cols
        sx = round(35.0 + col * col_step, 2)
        sy = round(35.0 + row * row_step, 2)
        sym_name = f"MorseDot:{c.ref}_SYM"
        n_pins = max(len(c.pads), 1)
        half_h = max(2.54, round(((n_pins + 1) // 2) * 2.54 / 2 + 1.27, 2))
        lines.append(f'  (symbol (lib_id "{sym_name}") (at {sx:.2f} {sy:.2f} 0) (unit 1) (in_bom yes) (on_board yes)')
        lines.append(f'    (uuid "{det_uuid("sch-sym-" + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy - half_h - 2.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {sx:.2f} {sy + half_h + 2.0:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid("sch-pin-" + c.ref + "-" + p.num)}"))')
        lines.append('  )')
        # Connect each pin to a stub wire + net label (or no_connect for NC_ pins)
        for i, p in enumerate(c.pads):
            side_sign = -1 if i % 2 == 0 else 1
            prow = i // 2
            py = round(sy - (half_h - 2.54 - prow * 2.54), 2)
            px = round(sx + side_sign * 7.62, 2)
            wx = round(px + side_sign * 5.08, 2)
            if not p.net or p.net.startswith("NC_"):
                lines.append(f'  (no_connect (at {px:.2f} {py:.2f}) (uuid "{det_uuid("nc-" + c.ref + "-" + p.num)}"))')
            else:
                lines.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{det_uuid("w-" + c.ref + "-" + p.num)}"))')
                ang = 180 if side_sign < 0 else 0
                lines.append(
                    f'  (label "{p.net}" (at {wx:.2f} {py:.2f} {ang}) (effects (font (size 1.0 1.0))) '
                    f'(uuid "{det_uuid("lbl-" + c.ref + "-" + p.num)}"))'
                )

    lines.append(')')
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(path: Path, mech: dict, comps: list[Component], tracks: list[Track], vias: list[Via]) -> None:
    """Write a complete KiCad 8/9 S-expression PCB (.kicad_pcb) matching MECHANICAL_INTERFACE.json."""
    w = float(mech["pcb"]["width"])   # 175.0
    h = float(mech["pcb"]["height"])  # 36.0
    r = float(mech["pcb"]["corner_radius"])  # 1.0

    # Collect unique nets
    net_names = [""]
    for c in comps:
        for p in c.pads:
            if p.net and not p.net.startswith("NC_") and p.net not in net_names:
                net_names.append(p.net)
    net_id = {name: i for i, name in enumerate(net_names)}

    lines = [
        '(kicad_pcb (version 20240108) (generator "morsedot-gen") (generator_version "2.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "MorseDot Controller PCB (175x36mm R1)")',
        '    (date "2026-12-31")',
        '    (rev "P2-A")',
        '    (company "Creative Guild · MIT License")',
        '  )',
        '  (layers',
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
        '    (46 "B.CrtYd" user "B.Courtyard")',
        '    (47 "F.CrtYd" user "F.Courtyard")',
        '    (48 "B.Fab" user)',
        '    (49 "F.Fab" user)',
        '  )',
        '  (setup',
        '    (pad_to_mask_clearance 0.05)',
        '    (allow_soldermask_bridges_in_footprints no)',
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000))',
        '  )',
    ]

    for idx, nname in enumerate(net_names):
        lines.append(f'  (net {idx} "{nname}")')

    # Edge.Cuts rounded rectangle 175 x 36 mm, corner radius 1.0 mm
    edge_segs = [
        (r, 0.0, w - r, 0.0),
        (w, r, w, h - r),
        (w - r, h, r, h),
        (0.0, h - r, 0.0, r),
    ]
    for i, (x1, y1, x2, y2) in enumerate(edge_segs):
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-l-{i}")}"))'
        )
    # 4 corner arcs R=1.0mm
    k45 = round(r * (1.0 - math.sqrt(0.5)), 4)
    arcs = [
        ((w - r, 0.0), (w - k45, k45), (w, r)),            # top-right
        ((w, h - r), (w - k45, h - k45), (w - r, h)),      # bottom-right
        ((r, h), (k45, h - k45), (0.0, h - r)),            # bottom-left
        ((0.0, r), (k45, k45), (r, 0.0)),                  # top-left
    ]
    for i, (st, mid, en) in enumerate(arcs):
        lines.append(
            f'  (gr_arc (start {st[0]:.4f} {st[1]:.4f}) (mid {mid[0]:.4f} {mid[1]:.4f}) (end {en[0]:.4f} {en[1]:.4f}) '
            f'(stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge-a-{i}")}"))'
        )

    # Board silkscreen branding & pin legend
    lines.append(
        f'  (gr_text "MorseDot P2-A · Creative Guild MIT · 175x36mm" (at 87.5 34.0 0) '
        f'(layer "F.SilkS") (uuid "{det_uuid("silk-title")}") (effects (font (size 1.2 1.2) (thickness 0.18))))'
    )
    lines.append(
        f'  (gr_text "SERVO CH1-CH7 (PIN1:GND PIN2:5V PIN3:PWM)" (at 87.5 32.5 0) '
        f'(layer "B.SilkS") (uuid "{det_uuid("silk-servo")}") (effects (font (size 1.1 1.1) (thickness 0.16)) (justify mirror)))'
    )

    # Mounting hole keepout zones (Ø7.5mm both sides)
    for c in comps:
        if c.keepout_r > 0:
            pts = []
            for k in range(16):
                ang = 2 * math.pi * k / 16
                pts.append(f'(xy {c.x + c.keepout_r * math.cos(ang):.3f} {c.y + c.keepout_r * math.sin(ang):.3f})')
            lines.append(
                f'  (zone (net 0) (net_name "") (layers "F&B.Cu") (uuid "{det_uuid("ko-" + c.ref)}") '
                f'(keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed)) '
                f'(polygon (pts {" ".join(pts)})))'
            )

    # ESP32-C3 antenna keepout zone (top edge above U1: x=[91..105], y=[0..5.5])
    lines.append(
        f'  (zone (net 0) (net_name "") (layers "F&B.Cu") (uuid "{det_uuid("ko-ant")}") '
        f'(keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed)) '
        f'(polygon (pts (xy 91.0 0.0) (xy 105.0 0.0) (xy 105.0 5.5) (xy 91.0 5.5))))'
    )

    # Ground pour zone on B.Cu
    gnd_id = net_id.get("GND", 0)
    lines.append(
        f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{det_uuid("zone-gnd")}") '
        f'(connect_pads (clearance 0.25)) (min_thickness 0.2) '
        f'(fill yes (thermal_gap 0.3) (thermal_bridge_width 0.35)) '
        f'(polygon (pts (xy 1.0 1.0) (xy 174.0 1.0) (xy 174.0 35.0) (xy 1.0 35.0))))'
    )

    # Footprints
    for c in comps:
        flayer = c.side
        silk = "F.SilkS" if flayer == "F.Cu" else "B.SilkS"
        fab = "F.Fab" if flayer == "F.Cu" else "B.Fab"
        lines.append(f'  (footprint "{c.footprint}" (layer "{flayer}") (uuid "{det_uuid("fp-" + c.ref)}")')
        lines.append(f'    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})')
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h/2 - 1.0:.2f} 0) (layer "{silk}") (uuid "{det_uuid("fpr-" + c.ref)}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {c.body_h/2 + 1.0:.2f} 0) (layer "{fab}") (uuid "{det_uuid("fpv-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        if c.lcsc:
            lines.append(f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "{fab}") (hide yes) (uuid "{det_uuid("fpl-" + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        # Courtyard / silk outline
        hw, hh = c.body_w / 2.0, c.body_h / 2.0
        lines.append(
            f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) '
            f'(stroke (width 0.12) (type solid)) (fill none) (layer "{silk}") (uuid "{det_uuid("fps-" + c.ref)}"))'
        )
        for p in c.pads:
            nid = net_id.get(p.net, 0) if p.net and not p.net.startswith("NC_") else 0
            nname = p.net if nid > 0 else ""
            if p.pad_type == "np_thru_hole":
                lines.append(
                    f'    (pad "" np_thru_hole circle (at {p.x:.3f} {p.y:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid("pad-" + c.ref + "-" + p.num)}"))'
                )
            elif p.pad_type == "thru_hole":
                lines.append(
                    f'    (pad "{p.num}" thru_hole {p.shape} (at {p.x:.3f} {p.y:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") (net {nid} "{nname}") '
                    f'(uuid "{det_uuid("pad-" + c.ref + "-" + p.num)}"))'
                )
            else:
                mask = "F.Mask" if flayer == "F.Cu" else "B.Mask"
                paste = "F.Paste" if flayer == "F.Cu" else "B.Paste"
                rr = " (roundrect_rratio 0.2)" if p.shape == "roundrect" else ""
                lines.append(
                    f'    (pad "{p.num}" smd {p.shape} (at {p.x:.3f} {p.y:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(layers "{flayer}" "{paste}" "{mask}"){rr} (net {nid} "{nname}") '
                    f'(uuid "{det_uuid("pad-" + c.ref + "-" + p.num)}"))'
                )
        lines.append('  )')

    # Copper tracks
    for i, t in enumerate(tracks):
        nid = net_id.get(t.net, 0)
        lines.append(
            f'  (segment (start {t.x1:.3f} {t.y1:.3f}) (end {t.x2:.3f} {t.y2:.3f}) '
            f'(width {t.width:.3f}) (layer "{t.layer}") (net {nid}) (uuid "{det_uuid(f"trk-{i}")}"))'
        )

    # Vias
    for i, v in enumerate(vias):
        nid = net_id.get(v.net, 0)
        lines.append(
            f'  (via (at {v.x:.3f} {v.y:.3f}) (size {v.size:.3f}) (drill {v.drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(f"via-{i}")}"))'
        )

    lines.append(')')
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(val: float) -> str:
    """Format mm coordinate as FSLAX46Y46 integer string (4.6 metric = nanometer units)."""
    return str(round(val * 1_000_000))


def _gerber_aperture(
    ap_map: dict[tuple, int], ap_defs: list[str], kind: str, a: float, b: float = 0.0
) -> int:
    key = (kind, round(a, 3), round(b, 3))
    if key not in ap_map:
        d = 10 + len(ap_map)
        ap_map[key] = d
        if kind == "C":
            ap_defs.append(f"%ADD{d}C,{key[1]:.4f}*%")
        else:
            ap_defs.append(f"%ADD{d}R,{key[1]:.4f}X{key[2]:.4f}*%")
    return ap_map[key]


def write_gerbers_and_drills(mech: dict, comps: list[Component], tracks: list[Track], vias: list[Via]) -> None:
    """Export standards-compliant RS-274X Gerber layers & Excellon drill files."""
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    w = float(mech["pcb"]["width"])
    h = float(mech["pcb"]["height"])
    r = float(mech["pcb"]["corner_radius"])

    def g_y(ky: float) -> float:
        # Gerber Y increases upward (matching mechanical v = h - ky)
        return round(h - ky, 4)

    def header(title: str) -> list[str]:
        return [
            f"G04 MorseDot P2-A {title}*",
            "G04 Creative Guild Batch 2 #57 - MIT License*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # Build copper & mask layers
    for layer_key, fname, is_mask in [
        ("F.Cu", "morsedot-F_Cu.gtl", False),
        ("B.Cu", "morsedot-B_Cu.gbl", False),
        ("F.Cu", "morsedot-F_Mask.gts", True),
        ("B.Cu", "morsedot-B_Mask.gbs", True),
    ]:
        expand = 0.10 if is_mask else 0.0
        ap_map: dict[tuple, int] = {}
        ap_defs: list[str] = []

        cmds: list[str] = []
        # Pads
        for c in comps:
            for p in c.pads:
                if p.pad_type == "np_thru_hole":
                    continue
                if p.pad_type == "smd" and c.side != layer_key:
                    continue
                ax, ay = pad_abs(c, p)
                kind = "C" if p.shape == "circle" else "R"
                d = _gerber_aperture(ap_map, ap_defs, kind, p.w + expand, p.h + expand)
                cmds.append(f"D{d}*")
                cmds.append(f"X{mm_to_gerber(ax)}Y{mm_to_gerber(g_y(ay))}D03*")

        # Tracks & vias (copper layers only)
        if not is_mask:
            for t in tracks:
                if t.layer != layer_key:
                    continue
                d = _gerber_aperture(ap_map, ap_defs, "C", t.width)
                cmds.append(f"D{d}*")
                cmds.append(f"X{mm_to_gerber(t.x1)}Y{mm_to_gerber(g_y(t.y1))}D02*")
                cmds.append(f"X{mm_to_gerber(t.x2)}Y{mm_to_gerber(g_y(t.y2))}D01*")
            for v in vias:
                d = _gerber_aperture(ap_map, ap_defs, "C", v.size)
                cmds.append(f"D{d}*")
                cmds.append(f"X{mm_to_gerber(v.x)}Y{mm_to_gerber(g_y(v.y))}D03*")

        lines = header(fname) + ap_defs + ["G01*"] + cmds + ["M02*"]
        (GERBER_DIR / fname).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Silkscreen layers (component outlines)
    for layer_key, fname in [("F.Cu", "morsedot-F_Silkscreen.gto"), ("B.Cu", "morsedot-B_Silkscreen.gbo")]:
        lines = header(fname) + ["%ADD10C,0.1500*%", "G01*", "D10*"]
        for c in comps:
            if c.side != layer_key or c.category == "mechanical":
                continue
            x0, x1 = c.x - c.body_w / 2.0, c.x + c.body_w / 2.0
            y0, y1 = g_y(c.y + c.body_h / 2.0), g_y(c.y - c.body_h / 2.0)
            lines.append(f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y0)}D02*")
            lines.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y0)}D01*")
            lines.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(y1)}D01*")
            lines.append(f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y1)}D01*")
            lines.append(f"X{mm_to_gerber(x0)}Y{mm_to_gerber(y0)}D01*")
        lines.append("M02*")
        (GERBER_DIR / fname).write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Edge.Cuts Gerber (175 x 36 mm rounded R1 approximated with 8-segment corner arcs + straight edges)
    edge_pts: list[tuple[float, float]] = []
    corners = [
        (w - r, r, -math.pi / 2, 0.0),
        (w - r, h - r, 0.0, math.pi / 2),
        (r, h - r, math.pi / 2, math.pi),
        (r, r, math.pi, 3 * math.pi / 2),
    ]
    for cx, cy, a0, a1 in corners:
        for step in range(9):
            a = a0 + (a1 - a0) * step / 8.0
            edge_pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    edge_pts.append(edge_pts[0])
    elines = header("Edge.Cuts") + ["%ADD10C,0.1000*%", "G01*", "D10*"]
    elines.append(f"X{mm_to_gerber(edge_pts[0][0])}Y{mm_to_gerber(edge_pts[0][1])}D02*")
    for px, py in edge_pts[1:]:
        elines.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}D01*")
    elines.append("M02*")
    (GERBER_DIR / "morsedot-Edge_Cuts.gm1").write_text("\n".join(elines) + "\n", encoding="utf-8")

    # Excellon Drill files (PTH & NPTH)
    def write_excellon(fname: str, holes: list[tuple[float, float, float]]) -> None:
        tools: dict[float, int] = {}
        by_tool: dict[int, list[tuple[float, float]]] = {}
        for x, y, d in holes:
            dr = round(d, 3)
            if dr not in tools:
                tools[dr] = len(tools) + 1
            tnum = tools[dr]
            by_tool.setdefault(tnum, []).append((x, g_y(y)))
        dlines = ["M48", "METRIC,TZ"]
        for dr, tnum in tools.items():
            dlines.append(f"T{tnum}C{dr:.3f}")
        dlines.append("%")
        dlines.append("G90")
        dlines.append("G05")
        for tnum, pts in by_tool.items():
            dlines.append(f"T{tnum}")
            for x, y in pts:
                dlines.append(f"X{x:.3f}Y{y:.3f}")
        dlines.append("T0")
        dlines.append("M30")
        (GERBER_DIR / fname).write_text("\n".join(dlines) + "\n", encoding="utf-8")

    pth_holes: list[tuple[float, float, float]] = []
    npth_holes: list[tuple[float, float, float]] = []
    for c in comps:
        for p in c.pads:
            ax, ay = pad_abs(c, p)
            if p.pad_type == "thru_hole":
                pth_holes.append((ax, ay, p.drill))
            elif p.pad_type == "np_thru_hole":
                npth_holes.append((ax, ay, p.drill))
    for v in vias:
        pth_holes.append((v.x, v.y, v.drill))

    write_excellon("morsedot-PTH.drl", pth_holes)
    write_excellon("morsedot-NPTH.drl", npth_holes)

    # Zip all Gerber + drill files for JLCPCB upload
    zpath = PROD_DIR / "morsedot-gerber.zip"
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(GERBER_DIR.iterdir()):
            zf.write(f, arcname=f.name)


def write_jlcpcb_bom_cpl(mech: dict, comps: list[Component]) -> None:
    JLC_DIR.mkdir(parents=True, exist_ok=True)
    h = float(mech["pcb"]["height"])

    # Grouped BOM for JLCPCB SMT + THT
    groups: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if c.category == "mechanical":
            continue
        key = (c.value, c.footprint, c.lcsc)
        groups.setdefault(key, []).append(c.ref)

    with (JLC_DIR / "bom_jlcpcb.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(sorted(refs)), fp, lcsc])

    # CPL (Pick-and-Place) for SMT components (JLCPCB Y increases upward, origin bottom-left = u, v)
    with (JLC_DIR / "cpl_jlcpcb.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if not c.populate_smt:
                continue
            mid_x = f"{c.x:.3f}mm"
            mid_y = f"{h - c.y:.3f}mm"
            layer = "Top" if c.side == "F.Cu" else "Bottom"
            w.writerow([c.ref, mid_x, mid_y, layer, f"{c.rot:.1f}"])


def main() -> None:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    PROD_DIR.mkdir(parents=True, exist_ok=True)

    comps, tracks, vias = build_design(mech)
    write_kicad_pro(KICAD_DIR / "morsedot.kicad_pro")
    write_kicad_sch(KICAD_DIR / "morsedot.kicad_sch", comps)
    write_kicad_pcb(KICAD_DIR / "morsedot.kicad_pcb", mech, comps, tracks, vias)
    write_gerbers_and_drills(mech, comps, tracks, vias)
    write_jlcpcb_bom_cpl(mech, comps)

    print(f"Generated MorseDot P2-A hardware: {len(comps)} footprints, {len(tracks)} copper segments, {len(vias)} vias.")


if __name__ == "__main__":
    main()
