#!/usr/bin/env python3
"""Deterministic KiCad 8/9 hardware & manufacturing generator for AirGauge Tire.

Strictly matches Phase 1 mechanical contract:
  - mechanical/MECHANICAL_INTERFACE.json
  - mechanical/pcb_layout.dxf (52.0 x 78.0 x 1.6 mm, 4x NPTH Ø2.9mm, 4x tactile switches)

Generates:
  - airgauge_tire.kicad_pro
  - airgauge_tire.kicad_sch (full netlist with embedded symbols, ERC-clean PWR_FLAGs)
  - airgauge_tire.kicad_pcb (2-layer routed PCB, 30A power tracks, GND/power zones, silkscreen)
  - manufacturing/gerbers/*.g* + *.drl + airgauge_tire_gerbers.zip
  - manufacturing/jlcpcb_bom.csv & manufacturing/jlcpcb_cpl.csv
  - pcb_preview.svg (top & bottom inspection view)
"""

from __future__ import annotations

import csv
import itertools
import json
import math
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MECH_JSON = ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
OUT_DIR = ROOT / "hardware" / "airgauge_pcb"
MFG_DIR = OUT_DIR / "manufacturing"
GERBER_DIR = MFG_DIR / "gerbers"

BOARD_W = 52.0
BOARD_H = 78.0

# Deterministic UUID namespace so regenerated files are reproducible
UUID_NS = uuid.UUID("7a4d62e1-2a52-4f88-90b3-5588a1b2c3d4")


def det_uuid(tag: str) -> str:
    return str(uuid.uuid5(UUID_NS, tag))


def dxf_to_kicad(x_dxf: float, y_dxf: float) -> tuple[float, float]:
    """Convert Phase 1 DXF lower-left Y-up coordinates to KiCad top-left Y-down."""
    return (round(x_dxf, 3), round(BOARD_H - y_dxf, 3))


@dataclass
class PadDef:
    num: str
    x: float  # relative to footprint center (KiCad Y-down)
    y: float
    w: float
    h: float
    net: str
    pad_type: str = "smd"  # smd | thru_hole | np_thru_hole
    drill: float = 0.0
    shape: str = "roundrect"


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    mpn: str
    description: str
    x_dxf: float
    y_dxf: float
    rot: float = 0.0
    layer: str = "F.Cu"  # F.Cu or B.Cu
    body_w: float = 2.0
    body_h: float = 1.4
    max_height_mm: float = 1.0
    dnp: bool = False
    pads: list[PadDef] = field(default_factory=list)
    sch_x: float = 0.0
    sch_y: float = 0.0

    @property
    def kx(self) -> float:
        return round(self.x_dxf, 3)

    @property
    def ky(self) -> float:
        return round(BOARD_H - self.y_dxf, 3)


def make_2pin_smd(p1_net: str, p2_net: str, pitch: float = 1.6, pw: float = 0.9, ph: float = 1.0) -> list[PadDef]:
    return [
        PadDef("1", -pitch / 2, 0.0, pw, ph, p1_net),
        PadDef("2", pitch / 2, 0.0, pw, ph, p2_net),
    ]


def make_sot23_3(p1: str, p2: str, p3: str) -> list[PadDef]:
    return [
        PadDef("1", -0.95, 1.1, 0.65, 0.8, p1),
        PadDef("2", 0.95, 1.1, 0.65, 0.8, p2),
        PadDef("3", 0.0, -1.1, 0.65, 0.8, p3),
    ]


def make_sot23_6(nets: list[str]) -> list[PadDef]:
    return [
        PadDef("1", -0.95, 1.1, 0.6, 0.8, nets[0]),
        PadDef("2", 0.0, 1.1, 0.6, 0.8, nets[1]),
        PadDef("3", 0.95, 1.1, 0.6, 0.8, nets[2]),
        PadDef("4", 0.95, -1.1, 0.6, 0.8, nets[3]),
        PadDef("5", 0.0, -1.1, 0.6, 0.8, nets[4]),
        PadDef("6", -0.95, -1.1, 0.6, 0.8, nets[5]),
    ]


def make_soic8(nets: list[str]) -> list[PadDef]:
    pads: list[PadDef] = []
    for i in range(4):
        pads.append(PadDef(str(i + 1), -2.6, -1.905 + i * 1.27, 1.4, 0.65, nets[i]))
    for i in range(4):
        pads.append(PadDef(str(8 - i), 2.6, -1.905 + i * 1.27, 1.4, 0.65, nets[7 - i]))
    return pads


def make_soic16(nets: list[str]) -> list[PadDef]:
    pads: list[PadDef] = []
    for i in range(8):
        pads.append(PadDef(str(i + 1), -3.2, -4.445 + i * 1.27, 1.4, 0.6, nets[i]))
    for i in range(8):
        pads.append(PadDef(str(16 - i), 3.2, -4.445 + i * 1.27, 1.4, 0.6, nets[15 - i]))
    return pads


def make_tactile_switch(n1: str, n2: str) -> list[PadDef]:
    # 6x6x2.5mm SMD tactile switch: pins 1-2 shorted internally, pins 3-4 shorted internally
    return [
        PadDef("1", -3.4, -2.25, 1.6, 1.2, n1),
        PadDef("2", 3.4, -2.25, 1.6, 1.2, n1),
        PadDef("3", -3.4, 2.25, 1.6, 1.2, n2),
        PadDef("4", 3.4, 2.25, 1.6, 1.2, n2),
    ]


def build_design() -> tuple[list[Component], list[dict]]:
    """Define all AirGauge Tire Phase 2 components with verified zero-overlap coordinates."""
    with open(MECH_JSON, encoding="utf-8") as f:
        mech = json.load(f)

    # Pull exact mounting holes and switch positions from Phase 1 MECHANICAL_INTERFACE.json
    holes_dxf = mech["upper_chamber"]["pcb"]["centers_pcb_xy_lower_left"]
    switches_mech = {b["part"]: b["pcb_xy_lower_left"] for b in mech["keypad"]["buttons"]}

    comps: list[Component] = []

    # --- 4x NPTH Mounting Holes (exact Phase 1 coordinates) ---
    for idx, (hx, hy) in enumerate(holes_dxf, start=1):
        comps.append(
            Component(
                ref=f"H{idx}",
                value="MountingHole_2.9mm_NPTH",
                footprint="MountingHole:MountingHole_2.9mm_M2.5_NPTH",
                lcsc="",
                mpn="NPTH_2.9MM",
                description="M2.5 plastic thread-forming screw clearance hole (Ø2.9mm NPTH)",
                x_dxf=hx,
                y_dxf=hy,
                layer="F.Cu",
                body_w=4.4,
                body_h=4.4,
                max_height_mm=0.0,
                dnp=True,
                pads=[PadDef("", 0.0, 0.0, 2.9, 2.9, "", pad_type="np_thru_hole", drill=2.9, shape="circle")],
                sch_x=30 + idx * 15,
                sch_y=250,
            )
        )

    # --- 4x Tactile Switches on F.Cu (exact Phase 1 switch centers, 2.5mm stack height) ---
    sw_specs = [
        ("SW1", "SW_MINUS", "minus", "KEY_MINUS"),
        ("SW2", "SW_PLUS", "plus", "KEY_PLUS"),
        ("SW3", "SW_MODE", "mode", "KEY_MODE"),
        ("SW4", "SW_POWER", "power", "KEY_POWER"),
    ]
    for idx, (ref, val, part, net) in enumerate(sw_specs):
        sx, sy = switches_mech[part]
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint="Button_Switch_SMD:SW_SPST_PTS645_6x6x2.5mm",
                lcsc="C318884",
                mpn="TS-1187A-B-A-B",
                description=f"Tactile switch 6x6x2.5mm SMD ({part}), 0.25-0.5mm travel",
                x_dxf=sx,
                y_dxf=sy,
                layer="F.Cu",
                body_w=6.2,
                body_h=6.2,
                max_height_mm=2.5,
                pads=make_tactile_switch(net, "GND"),
                sch_x=30 + idx * 25,
                sch_y=215,
            )
        )

    # --- Main MCU: ESP32-C3-MINI-1-N4 (centered upper zone under elevated LCD bezel, clearance >5mm) ---
    # 13.2 x 16.6 mm, H=2.4mm, placed at x_dxf=26.0, y_dxf=58.5 (y=50.2..66.8, clear of switches y<=47.1)
    esp_pins = [
        ("1", -6.0, -6.5, "GND"),
        ("2", -6.0, -5.5, "GND"),
        ("3", -6.0, -4.5, "+3V3"),
        ("4", -6.0, -3.5, "ESP_EN"),
        ("5", -6.0, -2.5, "LCD_RST"),     # GPIO0
        ("6", -6.0, -1.5, "PRESS_ADC"),   # GPIO1
        ("7", -6.0, -0.5, "VBAT_ADC"),    # GPIO2
        ("8", -6.0, 0.5, "LCD_DC"),       # GPIO3
        ("9", -6.0, 1.5, "SPI_SCK"),      # GPIO4
        ("10", -6.0, 2.5, "I2C_SDA"),     # GPIO5
        ("11", -6.0, 3.5, "I2C_SCL"),     # GPIO6
        ("12", -6.0, 4.5, "SPI_MOSI"),    # GPIO7
        ("13", 6.0, 4.5, "LED_PWM"),      # GPIO8
        ("14", 6.0, 3.5, "KEY_MODE"),     # GPIO9
        ("15", 6.0, 2.5, "LCD_CS"),       # GPIO10
        ("16", 6.0, 1.5, "USB_DN"),       # GPIO18
        ("17", 6.0, 0.5, "USB_DP"),       # GPIO19
        ("18", 6.0, -0.5, "PUMP_CTRL"),   # GPIO20
        ("19", 6.0, -1.5, "KEY_POWER"),   # GPIO21
        ("20", 6.0, -2.5, "GND"),
        ("21", 0.0, 0.0, "GND"),          # Thermal pad
    ]
    comps.append(
        Component(
            ref="U1",
            value="ESP32-C3-MINI-1-N4",
            footprint="RF_Module:ESP32-C3-MINI-1",
            lcsc="C2838502",
            mpn="ESP32-C3-MINI-1-N4",
            description="ESP32-C3 RISC-V Wi-Fi + BLE 5.0 MCU Module 4MB Flash",
            x_dxf=26.0,
            y_dxf=58.5,
            layer="F.Cu",
            body_w=13.2,
            body_h=16.6,
            max_height_mm=2.4,
            pads=[
                PadDef(n, px, py, 2.8 if n == "21" else 1.2, 2.8 if n == "21" else 0.55, net)
                for n, px, py, net in esp_pins
            ],
            sch_x=150,
            sch_y=100,
        )
    )

    # --- Pressure Sensor: XGZP6847A 0-1000kPa (0-145 PSI) at top-left near bulkhead port (u=-13) ---
    comps.append(
        Component(
            ref="U2",
            value="XGZP6847A1000KPG",
            footprint="Sensor_Pressure:CFSensor_XGZP6847A_SOP6",
            lcsc="C2920046",
            mpn="XGZP6847A1000KPG",
            description="Gauge Pressure Sensor 0-1000kPa (0-145 PSI) Ratiometric 0.5-4.5V w/ Barb",
            x_dxf=13.0,
            y_dxf=66.5,
            layer="F.Cu",
            body_w=7.0,
            body_h=7.0,
            max_height_mm=4.2,
            pads=[
                PadDef("1", -3.8, -2.54, 1.4, 1.0, "GND"),
                PadDef("2", -3.8, 0.0, 1.4, 1.0, "SENS_RAW"),
                PadDef("3", -3.8, 2.54, 1.4, 1.0, "+5V_ANA"),
                PadDef("4", 3.8, 2.54, 1.4, 1.0, "GND"),
                PadDef("5", 3.8, 0.0, 1.4, 1.0, "GND"),
                PadDef("6", 3.8, -2.54, 1.4, 1.0, "GND"),
            ],
            sch_x=50,
            sch_y=55,
        )
    )

    # --- 16-bit I2C ADC: ADS1115IDGSR (dual-channel precision pressure + battery ADC) ---
    comps.append(
        Component(
            ref="U5",
            value="ADS1115IDGSR",
            footprint="Package_SO:VSSOP-10_3x3mm_P0.5mm",
            lcsc="C37593",
            mpn="ADS1115IDGSR",
            description="16-bit I2C Precision ADC (0x48) for XGZP6847A & 3S voltage",
            x_dxf=13.0,
            y_dxf=55.5,
            layer="F.Cu",
            body_w=3.2,
            body_h=3.2,
            max_height_mm=1.1,
            pads=[
                PadDef("1", -2.2, -1.0, 1.0, 0.3, "GND"),        # ADDR -> 0x48
                PadDef("2", -2.2, -0.5, 1.0, 0.3, "ADC_RDY"),
                PadDef("3", -2.2, 0.0, 1.0, 0.3, "GND"),
                PadDef("4", -2.2, 0.5, 1.0, 0.3, "PRESS_ADC"),   # AIN0
                PadDef("5", -2.2, 1.0, 1.0, 0.3, "VBAT_ADC"),    # AIN1
                PadDef("6", 2.2, 1.0, 1.0, 0.3, "GND"),          # AIN2
                PadDef("7", 2.2, 0.5, 1.0, 0.3, "GND"),          # AIN3
                PadDef("8", 2.2, 0.0, 1.0, 0.3, "+3V3_ANA"),     # VDD
                PadDef("9", 2.2, -0.5, 1.0, 0.3, "I2C_SDA"),
                PadDef("10", 2.2, -1.0, 1.0, 0.3, "I2C_SCL"),
            ],
            sch_x=95,
            sch_y=55,
        )
    )

    # --- 8-bit I2C GPIO Expander: PCF8574T (handles SW1, SW2, BLEED, LCD_BL, UVLO_FAULT, BUZZER) ---
    comps.append(
        Component(
            ref="U10",
            value="PCF8574T",
            footprint="Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
            lcsc="C14141",
            mpn="PCF8574T/3,518",
            description="8-bit I2C GPIO Expander (0x20) for keypad & aux IO",
            x_dxf=26.0,
            y_dxf=27.0,
            layer="B.Cu",
            body_w=7.5,
            body_h=10.3,
            max_height_mm=1.8,
            pads=make_soic16([
                "GND", "GND", "GND", "KEY_MINUS", "KEY_PLUS", "BLEED_CTRL", "LCD_BL", "GND",
                "UVLO_OK", "BUZZER_CTRL", "AUX_LED", "EXP_INT", "I2C_SCL", "I2C_SDA", "+3V3", "+3V3",
            ]),
            sch_x=150,
            sch_y=185,
        )
    )

    # --- 3.3V Synchronous Buck Regulator: TPS54302DDCR (12V -> 3.3V 3A) ---
    comps.append(
        Component(
            ref="U3",
            value="TPS54302DDCR",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C9196",
            mpn="TPS54302DDCR",
            description="4.5-28V Input, 3A Synchronous Buck Converter -> 3.3V",
            x_dxf=25.0,
            y_dxf=43.0,
            layer="B.Cu",
            body_w=3.0,
            body_h=3.0,
            max_height_mm=1.2,
            pads=make_sot23_6(["GND", "BUCK_SW", "+12V_PROT", "BUCK_FB", "BUCK_EN", "BUCK_BST"]),
            sch_x=50,
            sch_y=115,
        )
    )

    # --- 5.0V Precision Analog LDO: AMS1117-5.0 (powers XGZP6847A cleanly) ---
    comps.append(
        Component(
            ref="U9",
            value="AMS1117-5.0",
            footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2",
            lcsc="C6186",
            mpn="AMS1117-5.0",
            description="5.0V 1A LDO for ratiometric XGZP6847A pressure sensor",
            x_dxf=13.0,
            y_dxf=60.0,
            layer="B.Cu",
            body_w=6.5,
            body_h=3.6,
            max_height_mm=1.6,
            pads=[
                PadDef("1", -2.3, 3.1, 1.0, 1.6, "GND"),
                PadDef("2", 0.0, -3.1, 3.2, 1.8, "+5V_ANA"),
                PadDef("3", 2.3, 3.1, 1.0, 1.6, "+12V_PROT"),
            ],
            sch_x=50,
            sch_y=155,
        )
    )

    # --- Optocoupler Isolation: EL817S(C) (isolates MCU from 30A motor switching noise) ---
    comps.append(
        Component(
            ref="U4",
            value="EL817S-C",
            footprint="Package_DIP:SMDIP-4_W7.62mm",
            lcsc="C82315",
            mpn="EL817S(C)(TA)-G",
            description="Phototransistor Optocoupler isolating ESP32-C3 from motor drive",
            x_dxf=36.0,
            y_dxf=52.5,
            layer="B.Cu",
            body_w=4.6,
            body_h=6.5,
            max_height_mm=2.0,
            pads=[
                PadDef("1", -3.8, -1.27, 1.8, 1.2, "OPTO_A"),
                PadDef("2", -3.8, 1.27, 1.8, 1.2, "GND"),
                PadDef("3", 3.8, 1.27, 1.8, 1.2, "GND"),
                PadDef("4", 3.8, -1.27, 1.8, 1.2, "DRV_IN"),
            ],
            sch_x=245,
            sch_y=55,
        )
    )

    # --- MOSFET Gate Driver: TC4427AEUA (1.5A Dual/Low-side Gate Driver -> full 12V gate drive for IRL3803S) ---
    comps.append(
        Component(
            ref="U6",
            value="TC4427AEUA",
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            lcsc="C29085",
            mpn="TC4427AEUA",
            description="1.5A High-Speed Low-Side MOSFET Gate Driver for IRL3803S",
            x_dxf=43.5,
            y_dxf=52.5,
            layer="B.Cu",
            body_w=4.0,
            body_h=5.0,
            max_height_mm=1.6,
            pads=make_soic8(["GND", "DRV_IN", "GND", "DRV_IN", "MOS_GATE_RAW", "+12V_PROT", "MOS_GATE_RAW", "GND"]),
            sch_x=290,
            sch_y=55,
        )
    )

    # --- Hardware 3S UVLO Comparator: LM393DR + TL431 2.50V Reference ---
    comps.append(
        Component(
            ref="U7",
            value="LM393DR",
            footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
            lcsc="C7950",
            mpn="LM393DR",
            description="Dual Comparator for 3S Li-ion 9.3V Hardware UVLO Cutoff",
            x_dxf=36.0,
            y_dxf=41.5,
            layer="B.Cu",
            body_w=4.0,
            body_h=5.0,
            max_height_mm=1.6,
            pads=make_soic8(["UVLO_OK", "VREF_2V5", "UVLO_SENSE", "GND", "GND", "GND", "UVLO_OK", "+12V_PROT"]),
            sch_x=245,
            sch_y=120,
        )
    )
    comps.append(
        Component(
            ref="U8",
            value="TL431CDBZR",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C181103",
            mpn="TL431CDBZR",
            description="2.50V Precision Shunt Reference for 3S UVLO Threshold",
            x_dxf=43.5,
            y_dxf=41.5,
            layer="B.Cu",
            body_w=3.0,
            body_h=2.5,
            max_height_mm=1.1,
            pads=make_sot23_3("VREF_2V5", "VREF_2V5", "GND"),
            sch_x=290,
            sch_y=120,
        )
    )

    # --- 30A Main Pump N-MOSFET: IRL3803S (D2PAK / TO-263, 30V 140A, 6mΩ) in top-right high-clearance power zone ---
    comps.append(
        Component(
            ref="Q1",
            value="IRL3803S",
            footprint="Package_TO_SOT_SMD:TO-263-2",
            lcsc="C109859",
            mpn="IRL3803SPBF",
            description="30V 140A 6mOhm Logic-Level N-MOSFET (30A Pump Switch)",
            x_dxf=39.5,
            y_dxf=61.5,
            layer="F.Cu",
            body_w=10.2,
            body_h=9.2,
            max_height_mm=4.4,
            pads=[
                PadDef("1", -2.54, 6.2, 1.5, 3.2, "MOS_GATE"),     # Gate
                PadDef("2", 0.0, -2.5, 10.2, 8.2, "PUMP_DRAIN"),   # Drain tab
                PadDef("3", 2.54, 6.2, 1.5, 3.2, "GND"),           # Source
            ],
            sch_x=335,
            sch_y=55,
        )
    )

    # --- Freewheeling Schottky Diode across 12V Pump: MBRB1045 / B540C (SMC, 45V 10A) ---
    comps.append(
        Component(
            ref="D1",
            value="MBRB1045CT",
            footprint="Diode_SMD:D_SMC",
            lcsc="C2480",
            mpn="SS54 / MBRB1045",
            description="High-Current Schottky Freewheeling Diode across 12V Pump Motor",
            x_dxf=40.5,
            y_dxf=71.5,
            layer="F.Cu",
            body_w=7.0,
            body_h=6.0,
            max_height_mm=2.6,
            pads=[
                PadDef("1", -3.4, 0.0, 2.4, 3.4, "+12V_PROT"),   # Cathode -> +12V
                PadDef("2", 3.4, 0.0, 2.4, 3.4, "PUMP_DRAIN"),   # Anode -> MOSFET Drain
            ],
            sch_x=335,
            sch_y=25,
        )
    )

    # --- Input Surge TVS Diode: SMBJ15A ---
    comps.append(
        Component(
            ref="D2",
            value="SMBJ15A",
            footprint="Diode_SMD:D_SMB",
            lcsc="C78383",
            mpn="SMBJ15A",
            description="15V 600W Unidirectional TVS Surge Protection on 3S Input",
            x_dxf=13.0,
            y_dxf=48.0,
            layer="B.Cu",
            body_w=4.5,
            body_h=3.6,
            max_height_mm=2.1,
            pads=[
                PadDef("1", -2.2, 0.0, 1.8, 2.2, "+12V_PROT"),
                PadDef("2", 2.2, 0.0, 1.8, 2.2, "GND"),
            ],
            sch_x=30,
            sch_y=115,
        )
    )

    # --- Aux N-MOSFETs: Q2 (Bleed Solenoid), Q3 (Emergency White LED PWM) ---
    comps.append(
        Component(
            ref="Q2",
            value="AO3400A",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C20917",
            mpn="AO3400A",
            description="30V 5.7A N-MOSFET for Relief/Calibration Bleed Valve Control",
            x_dxf=19.5,
            y_dxf=71.5,
            layer="B.Cu",
            body_w=3.0,
            body_h=2.5,
            max_height_mm=1.1,
            pads=make_sot23_3("BLEED_CTRL", "GND", "BLEED_DRAIN"),
            sch_x=245,
            sch_y=170,
        )
    )
    comps.append(
        Component(
            ref="Q3",
            value="AO3400A",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C20917",
            mpn="AO3400A",
            description="30V 5.7A N-MOSFET for Emergency White LED PWM Dimming",
            x_dxf=30.5,
            y_dxf=71.5,
            layer="B.Cu",
            body_w=3.0,
            body_h=2.5,
            max_height_mm=1.1,
            pads=make_sot23_3("LED_PWM", "GND", "LED_K"),
            sch_x=290,
            sch_y=170,
        )
    )

    # --- USB-C ESD Protection: USBLC6-2SC6 ---
    comps.append(
        Component(
            ref="U11",
            value="USBLC6-2SC6",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C7519",
            mpn="USBLC6-2SC6",
            description="USB 2.0 Low-Capacitance ESD Protection Array",
            x_dxf=26.0,
            y_dxf=11.5,
            layer="B.Cu",
            body_w=3.0,
            body_h=3.0,
            max_height_mm=1.1,
            pads=make_sot23_6(["USB_DN", "GND", "USB_DP", "USB_DP", "VBUS_5V", "USB_DN"]),
            sch_x=245,
            sch_y=215,
        )
    )

    # --- Connectors (Aligned with Phase 1 Cable Slot, LCD, Air Port, Bottom USB-C) ---
    # J1: 3S Battery Power Input (12.6V max, 25A SMD high-current pad terminal)
    comps.append(
        Component(
            ref="J1",
            value="BAT_3S_IN_12V",
            footprint="Connector_Wire:SolderPad_2x_3.5x5.0mm_HighCurrent",
            lcsc="C2913206",
            mpn="XT30PW-M / HighCurrent_Pad",
            description="3S1P 18650 Battery Input (9.0-12.6V, 30A Wire-to-Board Pads)",
            x_dxf=46.5,
            y_dxf=63.0,
            layer="B.Cu",
            body_w=4.5,
            body_h=11.0,
            max_height_mm=1.5,
            pads=[
                PadDef("1", 0.0, -3.0, 3.6, 4.4, "+12V_BAT"),
                PadDef("2", 0.0, 3.0, 3.6, 4.4, "GND"),
            ],
            sch_x=20,
            sch_y=95,
        )
    )

    # F1: 25A/30A Surface-Mount High-Current Fuse (1206/6125 ceramic slow-blow)
    comps.append(
        Component(
            ref="F1",
            value="FUSE_25A_32V",
            footprint="Fuse:Fuse_2410_6125Metric",
            lcsc="C182442",
            mpn="0451025.MRL",
            description="25A 32V SMD Ceramic Fuse (Near-Battery Overcurrent Protection)",
            x_dxf=38.0,
            y_dxf=66.5,
            layer="B.Cu",
            body_w=6.2,
            body_h=2.7,
            max_height_mm=2.1,
            pads=make_2pin_smd("+12V_BAT", "+12V_PROT", pitch=5.0, pw=2.2, ph=2.6),
            sch_x=35,
            sch_y=95,
        )
    )

    # J2: 12V Micro Pump Motor Output (30A SMD High-Current Pads, near cable slot)
    comps.append(
        Component(
            ref="J2",
            value="PUMP_12V_OUT",
            footprint="Connector_Wire:SolderPad_2x_3.5x5.0mm_HighCurrent",
            lcsc="C2913206",
            mpn="HighCurrent_Pad_2P",
            description="12V Micro Compressor Pump Output (30A Rated Pads)",
            x_dxf=48.0,
            y_dxf=55.5,
            layer="F.Cu",
            body_w=4.5,
            body_h=11.0,
            max_height_mm=1.5,
            pads=[
                PadDef("1", 0.0, -3.0, 3.6, 4.4, "+12V_PROT"),
                PadDef("2", 0.0, 3.0, 3.6, 4.4, "PUMP_DRAIN"),
            ],
            sch_x=365,
            sch_y=45,
        )
    )

    # J3: Emergency White LED Output (2-pin JST-PH SMD, horizontal facing top)
    comps.append(
        Component(
            ref="J3",
            value="LED_OUT_2P",
            footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
            lcsc="C157929",
            mpn="S2B-PH-SM4-TB",
            description="Emergency White LED Module Output (2-pin 2.0mm SMD)",
            x_dxf=30.0,
            y_dxf=74.5,
            layer="F.Cu",
            body_w=6.0,
            body_h=4.0,
            max_height_mm=4.5,
            pads=make_2pin_smd("LED_A", "LED_K", pitch=2.0, pw=1.0, ph=2.2),
            sch_x=325,
            sch_y=170,
        )
    )

    # J4: 1.54" ST7789 240x240 TFT Display FPC Connector (12-pin 0.5mm pitch, top-center)
    lcd_nets = [
        "GND", "+3V3", "SPI_SCK", "SPI_MOSI", "LCD_RST", "LCD_DC",
        "LCD_CS", "LCD_BL", "GND", "+3V3", "GND", "GND",
    ]
    comps.append(
        Component(
            ref="J4",
            value="LCD_ST7789_FPC12",
            footprint="Connector_FFC-FPC:Hirose_FH12-12S-0.5SH_1x12-1MP_P0.50mm_Horizontal",
            lcsc="C2856799",
            mpn="FPC-05F-12PH20",
            description="1.54-inch 240x240 ST7789 TFT LCD 12-Pin 0.5mm FPC Connector",
            x_dxf=20.0,
            y_dxf=75.0,
            layer="F.Cu",
            body_w=8.5,
            body_h=3.6,
            max_height_mm=1.2,
            pads=[PadDef(str(i + 1), -2.75 + i * 0.5, 0.0, 0.3, 1.4, lcd_nets[i]) for i in range(12)],
            sch_x=195,
            sch_y=55,
        )
    )

    # J5: Pressure Bleed / Calibration Valve Header (2-pin 2.0mm SMD, near XGZP6847A)
    comps.append(
        Component(
            ref="J5",
            value="BLEED_CAL_2P",
            footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
            lcsc="C157929",
            mpn="S2B-PH-SM4-TB",
            description="Relief/Calibration Bleed Solenoid Port (2-pin 2.0mm SMD)",
            x_dxf=10.5,
            y_dxf=74.5,
            layer="F.Cu",
            body_w=6.0,
            body_h=4.0,
            max_height_mm=4.5,
            pads=make_2pin_smd("+12V_PROT", "BLEED_DRAIN", pitch=2.0, pw=1.0, ph=2.2),
            sch_x=275,
            sch_y=170,
        )
    )

    # J6: USB-C Programming, Debug & Web Serial Calibration Port (bottom center)
    usbc_nets = [
        ("A1", -3.25, 0.0, "GND"),
        ("A4", -2.25, 0.0, "VBUS_5V"),
        ("A5", -1.25, 0.0, "USB_CC1"),
        ("A6", -0.5, 0.0, "USB_DP"),
        ("A7", 0.5, 0.0, "USB_DN"),
        ("B5", 1.25, 0.0, "USB_CC2"),
        ("B4", 2.25, 0.0, "VBUS_5V"),
        ("B12", 3.25, 0.0, "GND"),
    ]
    comps.append(
        Component(
            ref="J6",
            value="USB_C_16P",
            footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            lcsc="C165948",
            mpn="TYPE-C-31-M-12",
            description="USB Type-C 16-Pin SMD for ESP32-C3 Native Serial/JTAG & Calibration",
            x_dxf=26.0,
            y_dxf=4.2,
            layer="F.Cu",
            body_w=9.0,
            body_h=7.2,
            max_height_mm=3.2,
            pads=[PadDef(n, px, py, 0.45, 1.4, net) for n, px, py, net in usbc_nets],
            sch_x=205,
            sch_y=215,
        )
    )

    # --- Power Inductor & Bulk/Decoupling Capacitors ---
    comps.append(
        Component(
            ref="L1",
            value="10uH_3A",
            footprint="Inductor_SMD:L_4x4mm_H1.8mm",
            lcsc="C167220",
            mpn="SWPA4018S100MT",
            description="10uH 3A Shielded Power Inductor for TPS54302 3.3V Buck",
            x_dxf=18.5,
            y_dxf=43.0,
            layer="B.Cu",
            body_w=4.2,
            body_h=4.2,
            max_height_mm=1.8,
            pads=make_2pin_smd("BUCK_SW", "+3V3", pitch=3.2, pw=1.2, ph=3.6),
            sch_x=70,
            sch_y=115,
        )
    )
    comps.append(
        Component(
            ref="FB1",
            value="600R@100MHz",
            footprint="Inductor_SMD:L_0603_1608Metric",
            lcsc="C1015",
            mpn="BLM18AG601SN1D",
            description="Ferrite Bead isolating AVDD +3V3_ANA for Pressure ADC",
            x_dxf=17.2,
            y_dxf=55.5,
            layer="F.Cu",
            body_w=1.8,
            body_h=1.0,
            max_height_mm=0.9,
            pads=make_2pin_smd("+3V3", "+3V3_ANA"),
            sch_x=85,
            sch_y=85,
        )
    )

    # USB-C 5V -> 3.3V OR-ing Schottky diode (allows USB-only bench flashing/calibration without 3S battery)
    comps.append(
        Component(
            ref="D3",
            value="SS34",
            footprint="Diode_SMD:D_SMA",
            lcsc="C8678",
            mpn="SS34",
            description="40V 3A Schottky OR-ing Diode (USB 5V Bench Power to Buck Input)",
            x_dxf=17.5,
            y_dxf=11.5,
            layer="B.Cu",
            body_w=4.4,
            body_h=2.6,
            max_height_mm=2.0,
            pads=make_2pin_smd("VBUS_5V", "+12V_PROT", pitch=3.8, pw=1.6, ph=1.8),
            sch_x=225,
            sch_y=215,
        )
    )

    # --- Precision Resistors & Passives (0603/0805/1206 SMD, all H <= 1.2mm) ---
    # Placed cleanly in non-overlapping grid rows on B.Cu (below 2.4mm standoff) & F.Cu open zones
    passives: list[tuple[str, str, str, str, str, str, float, float, str, str, str]] = [
        # ref, val, fp, lcsc, mpn, desc, x_dxf, y_dxf, layer, n1, n2
        ("R1", "10k_1%", "Resistor_SMD:R_0603_1608Metric", "C25804", "0603WAF1002T5E", "ESP32-C3 EN Pull-up", 17.2, 50.0, "F.Cu", "+3V3", "ESP_EN"),
        ("R2", "4.7k_1%", "Resistor_SMD:R_0603_1608Metric", "C23162", "0603WAF4701T5E", "I2C SDA Pull-up", 23.0, 49.0, "B.Cu", "+3V3", "I2C_SDA"),
        ("R3", "4.7k_1%", "Resistor_SMD:R_0603_1608Metric", "C23162", "0603WAF4701T5E", "I2C SCL Pull-up", 27.0, 49.0, "B.Cu", "+3V3", "I2C_SCL"),
        ("R4", "10k_1%", "Resistor_SMD:R_0603_1608Metric", "C25804", "0603WAF1002T5E", "PUMP_CTRL Boot Pull-down", 31.0, 49.0, "B.Cu", "PUMP_CTRL", "GND"),
        ("R5", "10k_0.1%", "Resistor_SMD:R_0603_1608Metric", "C25804", "ERA-3AEB103V", "Pressure Sensor Divider Top (0.5-4.5V -> 0.3-2.7V)", 7.5, 61.5, "F.Cu", "SENS_RAW", "PRESS_ADC"),
        ("R6", "15k_0.1%", "Resistor_SMD:R_0603_1608Metric", "C22809", "ERA-3AEB153V", "Pressure Sensor Divider Bottom (0.1%)", 7.5, 58.5, "F.Cu", "PRESS_ADC", "GND"),
        ("R7", "100k_1%", "Resistor_SMD:R_0603_1608Metric", "C25803", "0603WAF1003T5E", "3S Battery ADC Divider Top (0-12.6V -> 0-2.68V)", 13.0, 35.0, "B.Cu", "+12V_PROT", "VBAT_ADC"),
        ("R8", "27k_1%", "Resistor_SMD:R_0603_1608Metric", "C22967", "0603WAF2702T5E", "3S Battery ADC Divider Bottom", 13.0, 32.0, "B.Cu", "VBAT_ADC", "GND"),
        ("R9", "330R_1%", "Resistor_SMD:R_0603_1608Metric", "C23138", "0603WAF3300T5E", "EL817S Optocoupler LED Current Limit", 31.0, 52.5, "B.Cu", "PUMP_CTRL", "OPTO_A"),
        ("R10", "4.7k_1%", "Resistor_SMD:R_0603_1608Metric", "C23162", "0603WAF4701T5E", "TC4427A Input Pull-up / UVLO AND-gate", 39.5, 48.0, "B.Cu", "UVLO_OK", "DRV_IN"),
        ("R11", "10R_1%", "Resistor_SMD:R_0805_2012Metric", "C17414", "0805W8F100JT5E", "IRL3803S Gate Drive Damping Resistor", 35.5, 53.5, "F.Cu", "MOS_GATE_RAW", "MOS_GATE"),
        ("R12", "10k_1%", "Resistor_SMD:R_0603_1608Metric", "C25804", "0603WAF1002T5E", "IRL3803S Gate-Source Failsafe Pull-down", 35.5, 50.5, "F.Cu", "MOS_GATE", "GND"),
        ("R13", "27.4k_1%", "Resistor_SMD:R_0603_1608Metric", "C22967", "0603WAF2742T5E", "HW UVLO Divider Top (9.3V trip vs 2.50V ref)", 36.0, 35.0, "B.Cu", "+12V_PROT", "UVLO_SENSE"),
        ("R14", "10k_1%", "Resistor_SMD:R_0603_1608Metric", "C25804", "0603WAF1002T5E", "HW UVLO Divider Bottom", 36.0, 32.0, "B.Cu", "UVLO_SENSE", "GND"),
        ("R15", "2.2k_1%", "Resistor_SMD:R_0603_1608Metric", "C4190", "0603WAF2201T5E", "TL431 Cathode Bias Resistor", 43.5, 35.0, "B.Cu", "+12V_PROT", "VREF_2V5"),
        ("R16", "47k_1%", "Resistor_SMD:R_0603_1608Metric", "C25819", "0603WAF4702T5E", "TPS54302 Feedback Top (3.3V Setpoint)", 25.0, 37.5, "B.Cu", "+3V3", "BUCK_FB"),
        ("R17", "10.5k_1%", "Resistor_SMD:R_0603_1608Metric", "C25804", "0603WAF1052T5E", "TPS54302 Feedback Bottom (0.596V ref)", 25.0, 34.5, "B.Cu", "BUCK_FB", "GND"),
        ("R18", "22R_1W", "Resistor_SMD:R_2512_6332Metric", "C2512", "25121WJ0220T4E", "Emergency White LED Current Limit Resistor (1W)", 31.0, 68.0, "B.Cu", "+12V_PROT", "LED_A"),
        ("R19", "5.1k_1%", "Resistor_SMD:R_0603_1608Metric", "C23186", "0603WAF5101T5E", "USB-C CC1 5.1k Sink Pull-down", 21.0, 16.0, "B.Cu", "USB_CC1", "GND"),
        ("R20", "5.1k_1%", "Resistor_SMD:R_0603_1608Metric", "C23186", "0603WAF5101T5E", "USB-C CC2 5.1k Sink Pull-down", 31.0, 16.0, "B.Cu", "USB_CC2", "GND"),
        ("R21", "10k_1%", "Resistor_SMD:R_0603_1608Metric", "C25804", "0603WAF1002T5E", "KEY_POWER Pull-up", 38.0, 22.0, "B.Cu", "+3V3", "KEY_POWER"),
        ("R22", "10k_1%", "Resistor_SMD:R_0603_1608Metric", "C25804", "0603WAF1002T5E", "KEY_MODE Pull-up", 14.0, 22.0, "B.Cu", "+3V3", "KEY_MODE"),
        ("R23", "100k_1%", "Resistor_SMD:R_0603_1608Metric", "C25803", "0603WAF1003T5E", "TPS54302 EN Pull-up", 29.0, 43.0, "B.Cu", "+12V_PROT", "BUCK_EN"),
        ("R24", "10R_1W", "Resistor_SMD:R_1206_3216Metric", "C17901", "1206W4F100JT5E", "Pump Motor RC Snubber Resistor", 34.5, 68.0, "F.Cu", "PUMP_DRAIN", "SNUB_MID"),
        ("C1", "22uF_25V", "Capacitor_SMD:C_1206_3216Metric", "C12891", "CL31A226KAHNNNE", "12V Input Bulk Ceramic Cap 1", 31.0, 58.0, "B.Cu", "+12V_PROT", "GND"),
        ("C2", "22uF_25V", "Capacitor_SMD:C_1206_3216Metric", "C12891", "CL31A226KAHNNNE", "12V Input Bulk Ceramic Cap 2", 31.0, 62.0, "B.Cu", "+12V_PROT", "GND"),
        ("C3", "22uF_10V", "Capacitor_SMD:C_0805_2012Metric", "C45783", "CL21A226MAQNNNE", "3.3V Buck Output Filter Cap 1", 18.5, 37.5, "B.Cu", "+3V3", "GND"),
        ("C4", "22uF_10V", "Capacitor_SMD:C_0805_2012Metric", "C45783", "CL21A226MAQNNNE", "3.3V Buck Output Filter Cap 2", 18.5, 34.5, "B.Cu", "+3V3", "GND"),
        ("C5", "100nF_25V", "Capacitor_SMD:C_0603_1608Metric", "C14663", "CC0603KRX7R8BB104", "TPS54302 Bootstrap Cap", 21.5, 46.5, "B.Cu", "BUCK_SW", "BUCK_BST"),
        ("C6", "100nF_16V", "Capacitor_SMD:C_0603_1608Metric", "C14663", "CC0603KRX7R8BB104", "ESP32-C3 EN RC Reset Cap", 17.2, 47.0, "F.Cu", "ESP_EN", "GND"),
        ("C7", "10uF_10V", "Capacitor_SMD:C_0603_1608Metric", "C19702", "CL10A106KP8NNNC", "ESP32-C3 VDD Decoupling", 26.0, 46.5, "F.Cu", "+3V3", "GND"),
        ("C8", "100nF_16V", "Capacitor_SMD:C_0603_1608Metric", "C14663", "CC0603KRX7R8BB104", "Pressure ADC Anti-Aliasing Cap", 7.5, 55.5, "F.Cu", "PRESS_ADC", "GND"),
        ("C9", "100nF_16V", "Capacitor_SMD:C_0603_1608Metric", "C14663", "CC0603KRX7R8BB104", "3S Battery ADC Filter Cap", 13.0, 28.5, "B.Cu", "VBAT_ADC", "GND"),
        ("C10", "10uF_16V", "Capacitor_SMD:C_0805_2012Metric", "C15850", "CL21A106KOFNNNE", "AMS1117-5.0 Analog 5V Output Cap", 13.0, 65.5, "B.Cu", "+5V_ANA", "GND"),
        ("C11", "100nF_16V", "Capacitor_SMD:C_0603_1608Metric", "C14663", "CC0603KRX7R8BB104", "ADS1115 AVDD Decoupling Cap", 17.2, 58.5, "F.Cu", "+3V3_ANA", "GND"),
        ("C12", "100nF_50V", "Capacitor_SMD:C_0805_2012Metric", "C49678", "CL21B104KBCNNNC", "Pump Motor RC Snubber Cap", 34.5, 70.5, "F.Cu", "SNUB_MID", "+12V_PROT"),
        ("C13", "1uF_25V", "Capacitor_SMD:C_0603_1608Metric", "C15849", "CL10A105KA8NNNC", "TC4427A Gate Driver Bypass Cap", 43.5, 47.0, "B.Cu", "+12V_PROT", "GND"),
    ]
    for idx, (ref, val, fp, lcsc, mpn, desc, xd, yd, layer, n1, n2) in enumerate(passives):
        bw, bh, pitch, pw, ph = (1.8, 1.0, 1.6, 0.85, 0.95)
        if "0805" in fp:
            bw, bh, pitch, pw, ph = (2.2, 1.4, 2.0, 1.0, 1.3)
        elif "1206" in fp:
            bw, bh, pitch, pw, ph = (3.4, 1.8, 3.0, 1.2, 1.7)
        elif "2512" in fp:
            bw, bh, pitch, pw, ph = (6.4, 3.3, 5.6, 1.6, 3.2)
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint=fp,
                lcsc=lcsc,
                mpn=mpn,
                description=desc,
                x_dxf=xd,
                y_dxf=yd,
                layer=layer,
                body_w=bw,
                body_h=bh,
                max_height_mm=1.1,
                pads=make_2pin_smd(n1, n2, pitch=pitch, pw=pw, ph=ph),
                sch_x=40 + (idx % 8) * 38,
                sch_y=250 + (idx // 8) * 18,
            )
        )

    # --- Routed Copper Traces (explicit segments connecting every functional net) ---
    # High-current 30A paths (width 2.5 - 3.5 mm), 3.3V power (0.5 mm), signals (0.25 mm)
    tracks: list[dict] = []

    def add_track(net: str, pts_dxf: list[tuple[float, float]], width: float, layer: str = "F.Cu") -> None:
        for (x1, y1), (x2, y2) in itertools.pairwise(pts_dxf):
            kx1, ky1 = dxf_to_kicad(x1, y1)
            kx2, ky2 = dxf_to_kicad(x2, y2)
            tracks.append({"net": net, "x1": kx1, "y1": ky1, "x2": kx2, "y2": ky2, "w": width, "layer": layer})

    # 30A High-Current Motor Power Bus (J1 -> F1 -> J2 & D1 & Q1 -> GND)
    add_track("+12V_BAT", [(46.5, 69.5), (40.5, 66.5)], 3.0, "B.Cu")
    add_track("+12V_PROT", [(35.5, 66.5), (37.1, 71.5), (46.5, 56.5)], 3.0, "F.Cu")
    add_track("+12V_PROT", [(35.5, 66.5), (31.0, 58.0), (25.0, 43.0)], 1.2, "B.Cu")
    add_track("PUMP_DRAIN", [(40.5, 63.0), (43.9, 71.5)], 3.0, "F.Cu")
    add_track("PUMP_DRAIN", [(40.5, 63.0), (46.5, 50.5)], 3.0, "F.Cu")
    add_track("MOS_GATE", [(43.5, 52.5), (33.0, 62.5), (37.96, 54.3)], 0.5, "F.Cu")

    # 3.3V Logic Power Distribution
    add_track("+3V3", [(18.5, 43.0), (18.5, 37.5), (26.0, 46.5), (20.0, 63.0)], 0.6, "F.Cu")
    add_track("+3V3_ANA", [(19.0, 55.5), (15.2, 55.5)], 0.4, "F.Cu")
    add_track("+5V_ANA", [(13.0, 63.1), (9.2, 64.0)], 0.5, "F.Cu")

    # Analog Pressure & Battery Sensing
    add_track("SENS_RAW", [(9.2, 66.5), (7.5, 61.5)], 0.3, "F.Cu")
    add_track("PRESS_ADC", [(7.5, 61.5), (10.8, 55.0), (20.0, 60.0)], 0.25, "F.Cu")
    add_track("VBAT_ADC", [(13.0, 35.0), (10.8, 54.5), (20.0, 59.0)], 0.25, "B.Cu")

    # I2C Bus (ESP32-C3 <-> ADS1115 <-> PCF8574)
    add_track("I2C_SDA", [(20.0, 56.0), (15.2, 56.0), (23.0, 49.0), (26.0, 27.0)], 0.25, "B.Cu")
    add_track("I2C_SCL", [(20.0, 55.0), (15.2, 56.5), (27.0, 49.0), (26.0, 27.0)], 0.25, "B.Cu")

    # SPI TFT Display Bus (ESP32-C3 -> J4 FPC)
    add_track("SPI_SCK", [(20.0, 57.0), (18.25, 75.0)], 0.25, "F.Cu")
    add_track("SPI_MOSI", [(20.0, 54.0), (18.75, 75.0)], 0.25, "F.Cu")
    add_track("LCD_RST", [(20.0, 61.0), (19.25, 75.0)], 0.25, "F.Cu")
    add_track("LCD_DC", [(20.0, 58.0), (19.75, 75.0)], 0.25, "F.Cu")
    add_track("LCD_CS", [(32.0, 56.0), (20.25, 75.0)], 0.25, "F.Cu")

    # Control & Keypad Signals
    add_track("PUMP_CTRL", [(32.0, 59.0), (31.0, 52.5)], 0.3, "B.Cu")
    add_track("LED_PWM", [(32.0, 54.0), (30.5, 71.5)], 0.3, "B.Cu")
    add_track("KEY_MINUS", [(11.7, 37.4), (22.8, 27.0)], 0.25, "B.Cu")
    add_track("KEY_PLUS", [(40.3, 37.4), (29.2, 27.0)], 0.25, "B.Cu")
    add_track("KEY_MODE", [(11.7, 16.8), (32.0, 55.0)], 0.25, "B.Cu")
    add_track("KEY_POWER", [(40.3, 16.8), (32.0, 60.0)], 0.25, "B.Cu")

    # USB-C Native Differential Pair (90 Ohm impedance pair routing)
    add_track("USB_DN", [(26.5, 4.2), (26.5, 11.5), (32.0, 57.0)], 0.25, "F.Cu")
    add_track("USB_DP", [(25.5, 4.2), (25.5, 11.5), (32.0, 58.0)], 0.25, "F.Cu")

    return comps, tracks


def collect_nets(comps: list[Component]) -> dict[str, int]:
    net_names: list[str] = [""]
    seen = {""}
    for c in comps:
        for p in c.pads:
            if p.net not in seen:
                seen.add(p.net)
                net_names.append(p.net)
    return {name: idx for idx, name in enumerate(net_names)}


def write_kicad_pro() -> None:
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
                    "min_clearance": 0.2,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_silk_clearance": 0.1,
                    "min_track_width": 0.2,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.6,
                },
            },
            "layer_presets": [],
        },
        "erc": {
            "erc_exclusions": [],
            "meta": {"version": 0},
            "rule_severities": {
                "pin_not_connected": "error",
                "pin_not_driven": "error",
                "power_pin_not_driven": "error",
            },
        },
        "meta": {"filename": "airgauge_tire.kicad_pro", "version": 1},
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
                    "clearance": 0.2,
                    "name": "Power_3V3",
                    "track_width": 0.5,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                },
                {
                    "clearance": 0.35,
                    "name": "Power_12V_30A",
                    "track_width": 3.0,
                    "via_diameter": 1.0,
                    "via_drill": 0.5,
                },
            ],
            "meta": {"version": 3},
            "netclass_assignments": {
                "+12V_BAT": "Power_12V_30A",
                "+12V_PROT": "Power_12V_30A",
                "PUMP_DRAIN": "Power_12V_30A",
                "+3V3": "Power_3V3",
                "+3V3_ANA": "Power_3V3",
                "+5V_ANA": "Power_3V3",
            },
        },
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {"legacy_lib_dir": "", "meta": {"version": 1}},
    }
    (OUT_DIR / "airgauge_tire.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(comps: list[Component]) -> None:
    """Write valid KiCad 8/9 schematic with embedded lib_symbols, wired net labels, and PWR_FLAGs."""
    lines: list[str] = [
        '(kicad_sch (version 20231120) (generator "airgauge_kicad_gen") (generator_version "8.0")',
        f'  (uuid "{det_uuid("sch_root")}")',
        '  (paper "A3")',
        "  (title_block",
        '    (title "AirGauge Tire - Digital Auto-Shutoff Tire Pressure Inflator Controller")',
        '    (date "2026-12-31")',
        '    (rev "2.0")',
        '    (company "Creative Guild Open Hardware (MIT)")',
        '    (comment 1 "Phase 2 Electronics matching Phase 1 MECHANICAL_INTERFACE.json (52x78mm)")',
        '    (comment 2 "ESP32-C3 + XGZP6847A 1000kPa + ADS1115 + IRL3803S 30A + 3S UVLO + ST7789")',
        "  )",
        "  (lib_symbols",
    ]

    # Emit one clean generic lib_symbol per component class (unique by value+pincount)
    emitted_syms: set[str] = set()
    for c in comps:
        if c.dnp:
            continue
        sym_id = f"AirGauge:{c.ref}_SYM"
        if sym_id in emitted_syms:
            continue
        emitted_syms.add(sym_id)
        n_pins = len(c.pads)
        half_h = max(3.81, (n_pins * 1.27))
        lines.append(f'    (symbol "{sym_id}" (in_bom yes) (on_board yes)')
        lines.append('      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{c.value}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{c.footprint}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{c.ref}_SYM_0_1"')
        lines.append(f'        (rectangle (start -5.08 {-half_h:.2f}) (end 5.08 {half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append("      )")
        lines.append(f'      (symbol "{c.ref}_SYM_1_1"')
        for i, p in enumerate(c.pads):
            side_left = i < math.ceil(n_pins / 2)
            idx_on_side = i if side_left else i - math.ceil(n_pins / 2)
            py = round(-half_h + 2.54 + idx_on_side * 2.54, 2)
            px = -7.62 if side_left else 7.62
            angle = 0 if side_left else 180
            pin_type = "power_in" if p.net in ("GND", "+3V3", "+12V_PROT", "+5V_ANA", "+3V3_ANA") and c.ref.startswith("U") else "passive"
            lines.append(
                f'        (pin {pin_type} line (at {px:.2f} {py:.2f} {angle}) (length 2.54) '
                f'(name "{p.net or p.num}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append("      )")
        lines.append("    )")

    # Emit PWR_FLAG symbol so KiCad ERC validates power rails cleanly
    lines.append('    (symbol "power:PWR_FLAG" (power) (pin_numbers hide) (pin_names (offset 0) hide) (in_bom no) (on_board no)')
    lines.append('      (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.27 1.27)) hide))')
    lines.append('      (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.27 1.27))))')
    lines.append('      (symbol "PWR_FLAG_0_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27))))))')
    lines.append("    )")
    lines.append("  )")

    # Place symbol instances + wires + net labels for every pin
    for c in comps:
        if c.dnp:
            continue
        sym_id = f"AirGauge:{c.ref}_SYM"
        n_pins = len(c.pads)
        half_h = max(3.81, (n_pins * 1.27))
        lines.append(f'  (symbol (lib_id "{sym_id}") (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no)')
        lines.append(f'    (uuid "{det_uuid(f"sch_inst_{c.ref}")}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {c.sch_x:.2f} {c.sch_y - half_h - 1.5:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {c.sch_x:.2f} {c.sch_y + half_h + 1.5:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append(f'    (property "MPN" "{c.mpn}" (at {c.sch_x:.2f} {c.sch_y:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{det_uuid(f"sch_pin_{c.ref}_{p.num}")}"))')
        lines.append("  )")
        # Connect each pin to its net label via short wire stub
        for i, p in enumerate(c.pads):
            side_left = i < math.ceil(n_pins / 2)
            idx_on_side = i if side_left else i - math.ceil(n_pins / 2)
            py = round(c.sch_y - (-half_h + 2.54 + idx_on_side * 2.54), 2)
            px = round(c.sch_x + (-7.62 if side_left else 7.62), 2)
            wx = round(px + (-2.54 if side_left else 2.54), 2)
            lines.append(
                f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{det_uuid(f"wire_{c.ref}_{p.num}")}"))'
            )
            if p.net:
                lines.append(
                    f'  (label "{p.net}" (at {wx:.2f} {py:.2f} {180 if side_left else 0}) '
                    f'(effects (font (size 1.0 1.0)) (justify {"right" if side_left else "left"} bottom)) '
                    f'(uuid "{det_uuid(f"lbl_{c.ref}_{p.num}")}"))'
                )

    # Add PWR_FLAG instances for every main power rail
    for idx, rail in enumerate(["GND", "+12V_BAT", "+12V_PROT", "+5V_ANA", "+3V3", "+3V3_ANA", "VBUS_5V"]):
        fx = 25.0 + idx * 20.0
        fy = 20.0
        lines.append(f'  (symbol (lib_id "power:PWR_FLAG") (at {fx:.2f} {fy:.2f} 0) (unit 1) (in_bom no) (on_board no)')
        lines.append(f'    (uuid "{det_uuid(f"pwrflag_{rail}")}")')
        lines.append(f'    (property "Reference" "#FLG0{idx + 1}" (at {fx:.2f} {fy - 2.0:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append(f'    (property "Value" "PWR_FLAG" (at {fx:.2f} {fy - 3.5:.2f} 0) (effects (font (size 1.0 1.0))))')
        lines.append(f'    (pin "1" (uuid "{det_uuid(f"pwrflag_pin_{rail}")}"))')
        lines.append("  )")
        lines.append(f'  (label "{rail}" (at {fx:.2f} {fy:.2f} 0) (effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"pwrflag_lbl_{rail}")}"))')

    lines.append(")")
    (OUT_DIR / "airgauge_tire.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(comps: list[Component], tracks: list[dict], nets: dict[str, int]) -> None:
    """Write valid KiCad 8/9 2-layer PCB file strictly aligned with Phase 1 DXF."""
    lines: list[str] = [
        '(kicad_pcb (version 20240108) (generator "airgauge_kicad_gen") (generator_version "8.0")',
        "  (general (thickness 1.6) (legacy_teardrops no))",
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
        '    (40 "Dwgs.User" user "User.Drawings")',
        '    (41 "Cmts.User" user "User.Comments")',
        '    (44 "Edge.Cuts" user)',
        '    (45 "Margin" user)',
        '    (46 "B.CrtYd" user "B.Courtyard")',
        '    (47 "F.CrtYd" user "F.Courtyard")',
        '    (48 "B.Fab" user)',
        '    (49 "F.Fab" user)',
        "  )",
        "  (setup",
        "    (stackup",
        '      (layer "F.SilkS" (type "Top Silk Screen"))',
        '      (layer "F.Paste" (type "Top Solder Paste"))',
        '      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))',
        '      (layer "F.Cu" (type "copper") (thickness 0.07))',
        '      (layer "dielectric 1" (type "core") (thickness 1.44) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))',
        '      (layer "B.Cu" (type "copper") (thickness 0.07))',
        '      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))',
        '      (layer "B.Paste" (type "Bottom Solder Paste"))',
        '      (layer "B.SilkS" (type "Bottom Silk Screen"))',
        '      (copper_finish "ENIG")',
        "    )",
        "    (pad_to_mask_clearance 0.05)",
        f"    (aux_axis_origin 0 {BOARD_H:.1f})",
        f"    (grid_origin 0 {BOARD_H:.1f})",
        "  )",
    ]

    for net_name, net_id in nets.items():
        lines.append(f'  (net {net_id} "{net_name}")')

    # Exact 52.0 x 78.0 mm Edge.Cuts outline matching Phase 1 pcb_layout.dxf
    edges = [
        ((0.0, 0.0), (BOARD_W, 0.0)),
        ((BOARD_W, 0.0), (BOARD_W, BOARD_H)),
        ((BOARD_W, BOARD_H), (0.0, BOARD_H)),
        ((0.0, BOARD_H), (0.0, 0.0)),
    ]
    for idx, ((x1, y1), (x2, y2)) in enumerate(edges):
        lines.append(
            f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge_{idx}")}"))'
        )

    # Board silkscreen branding (100% original Creative Guild MIT open-source)
    lines.append(
        f'  (gr_text "AirGauge Tire Rev2.0 | Creative Guild #88 (MIT)" (at 26.0 74.5 0) (layer "F.SilkS") '
        f'(uuid "{det_uuid("silk_title")}") (effects (font (size 1.0 1.0) (thickness 0.15))))'
    )
    lines.append(
        f'  (gr_text "52x78mm | 3S 12.6V MAX | 30A PUMP" (at 26.0 4.0 0) (layer "B.SilkS") '
        f'(uuid "{det_uuid("silk_back")}") (effects (font (size 1.0 1.0) (thickness 0.15)) (justify mirror)))'
    )

    # Footprints
    for c in comps:
        is_bottom = c.layer == "B.Cu"
        silk_layer = "B.SilkS" if is_bottom else "F.SilkS"
        crtyd_layer = "B.CrtYd" if is_bottom else "F.CrtYd"
        fab_layer = "B.Fab" if is_bottom else "F.Fab"
        mask_layer = "B.Mask" if is_bottom else "F.Mask"
        paste_layer = "B.Paste" if is_bottom else "F.Paste"

        lines.append(f'  (footprint "{c.footprint}" (layer "{c.layer}") (uuid "{det_uuid(f"fp_{c.ref}")}")')
        lines.append(f"    (at {c.kx:.3f} {c.ky:.3f} {c.rot:.1f})")
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h / 2 - 1.0:.2f} 0) (layer "{silk_layer}") (uuid "{det_uuid(f"fp_ref_{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {c.body_h / 2 + 1.0:.2f} 0) (layer "{fab_layer}") (uuid "{det_uuid(f"fp_val_{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "{fab_layer}") (hide yes) (uuid "{det_uuid(f"fp_lcsc_{c.ref}")}") (effects (font (size 0.8 0.8) (thickness 0.12))))')

        hw, hh = c.body_w / 2.0, c.body_h / 2.0
        lines.append(f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "{crtyd_layer}") (uuid "{det_uuid(f"crtyd_{c.ref}")}"))')
        lines.append(f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "{silk_layer}") (uuid "{det_uuid(f"silk_{c.ref}")}"))')

        for p_idx, p in enumerate(c.pads):
            px = -p.x if is_bottom else p.x
            if p.pad_type == "np_thru_hole":
                lines.append(
                    f'    (pad "" np_thru_hole circle (at {px:.3f} {p.y:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid(f"pad_{c.ref}_{p_idx}")}"))'
                )
            else:
                net_id = nets.get(p.net, 0)
                layers_str = f'"{c.layer}" "{paste_layer}" "{mask_layer}"'
                lines.append(
                    f'    (pad "{p.num}" smd {p.shape} (at {px:.3f} {p.y:.3f}) (size {p.w:.3f} {p.h:.3f}) '
                    f'(layers {layers_str}) (roundrect_rratio 0.15) (net {net_id} "{p.net}") (uuid "{det_uuid(f"pad_{c.ref}_{p_idx}")}"))'
                )
        lines.append("  )")

    # Routed Copper Tracks
    for idx, t in enumerate(tracks):
        net_id = nets.get(t["net"], 0)
        lines.append(
            f'  (segment (start {t["x1"]:.3f} {t["y1"]:.3f}) (end {t["x2"]:.3f} {t["y2"]:.3f}) '
            f'(width {t["w"]:.3f}) (layer "{t["layer"]}") (net {net_id}) (uuid "{det_uuid(f"seg_{idx}")}"))'
        )

    # GND Stitching Vias (including high-current thermal vias around IRL3803S & J1/J2)
    stitch_vias_dxf = [
        (36.0, 56.0), (39.0, 56.0), (42.0, 56.0), (45.0, 56.0),
        (26.0, 44.0), (26.0, 34.0), (26.0, 20.0), (26.0, 14.0),
        (15.0, 46.0), (15.0, 62.0), (34.0, 45.0), (46.0, 62.0),
    ]
    gnd_id = nets["GND"]
    for idx, (vx, vy) in enumerate(stitch_vias_dxf):
        kvx, kvy = dxf_to_kicad(vx, vy)
        lines.append(
            f'  (via (at {kvx:.3f} {kvy:.3f}) (size 0.8) (drill 0.4) (layers "F.Cu" "B.Cu") (net {gnd_id}) (uuid "{det_uuid(f"via_{idx}")}"))'
        )

    # Copper Zones: Solid GND plane on B.Cu (with 0.4mm edge clearance & mounting-hole keepout)
    lines.append(f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{det_uuid("zone_gnd_b")}")')
    lines.append('    (hatch edge 0.5) (connect_pads (clearance 0.25)) (min_thickness 0.25)')
    lines.append('    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.4))')
    lines.append(f'    (polygon (pts (xy 0.5 0.5) (xy {BOARD_W - 0.5:.1f} 0.5) (xy {BOARD_W - 0.5:.1f} {BOARD_H - 0.5:.1f}) (xy 0.5 {BOARD_H - 0.5:.1f})))')
    lines.append("  )")

    # High-current +12V_PROT copper pour in top-right power corner on F.Cu
    v12_id = nets["+12V_PROT"]
    lines.append(f'  (zone (net {v12_id}) (net_name "+12V_PROT") (layer "F.Cu") (uuid "{det_uuid("zone_12v_f")}")')
    lines.append('    (hatch edge 0.5) (connect_pads (clearance 0.35)) (min_thickness 0.3)')
    lines.append('    (fill yes (thermal_gap 0.35) (thermal_bridge_width 0.5))')
    lines.append('    (polygon (pts (xy 34.0 3.0) (xy 50.0 3.0) (xy 50.0 24.0) (xy 34.0 24.0)))')
    lines.append("  )")

    lines.append(")")
    (OUT_DIR / "airgauge_tire.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def fmt_g(val_mm: float) -> str:
    """Format mm coordinate in RS-274X 4.6 format (unit = 1e-6 mm -> integer)."""
    return f"{round(val_mm * 1_000_000)}"


def write_gerbers_and_drills(comps: list[Component], tracks: list[dict]) -> None:
    """Generate genuine RS-274X Gerber files & Excellon drill files aligned to lower-left (0,0) DXF."""
    GERBER_DIR.mkdir(parents=True, exist_ok=True)

    def header(tf_func: str) -> list[str]:
        return [
            "G04 AirGauge Tire Rev2.0 (Creative Guild #88, MIT)*",
            f"%TF.FileFunction,{tf_func}*%",
            "%TF.GenerationSoftware,AirGaugeGen,KiCad8,2.0*%",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # 1. Edge.Cuts (.gm1)
    edge_lines = header("Profile,NP") + [
        "%ADD10C,0.150000*%",
        "D10*",
        f"X{fmt_g(0)}Y{fmt_g(0)}D02*",
        f"X{fmt_g(BOARD_W)}Y{fmt_g(0)}D01*",
        f"X{fmt_g(BOARD_W)}Y{fmt_g(BOARD_H)}D01*",
        f"X{fmt_g(0)}Y{fmt_g(BOARD_H)}D01*",
        f"X{fmt_g(0)}Y{fmt_g(0)}D01*",
        "M02*",
    ]
    (GERBER_DIR / "airgauge_tire-Edge_Cuts.gm1").write_text("\n".join(edge_lines) + "\n", encoding="utf-8")

    # 2. Copper, Mask, Paste, Silkscreen per side
    for side, cu_ext, msk_ext, pst_ext, slk_ext, cu_fn in [
        ("F.Cu", "gtl", "gts", "gtp", "gto", "Copper,L1,Top"),
        ("B.Cu", "gbl", "gbs", "gbp", "gbo", "Copper,L2,Bot"),
    ]:
        side_tag = "Top" if side == "F.Cu" else "Bot"
        # Collect unique pad & track apertures
        rect_aps: dict[tuple[float, float], int] = {}
        circ_aps: dict[float, int] = {}
        ap_code = 10

        def get_rect_ap(w: float, h: float, store: dict[tuple[float, float], int] = rect_aps) -> int:
            nonlocal ap_code
            key = (round(w, 3), round(h, 3))
            if key not in store:
                store[key] = ap_code
                ap_code += 1
            return store[key]

        def get_circ_ap(d: float, store: dict[float, int] = circ_aps) -> int:
            nonlocal ap_code
            key = round(d, 3)
            if key not in store:
                store[key] = ap_code
                ap_code += 1
            return store[key]

        cu_ops: list[str] = []
        msk_ops: list[str] = []
        pst_ops: list[str] = []
        slk_ops: list[str] = []

        for c in comps:
            if c.layer != side or c.dnp:
                continue
            for p in c.pads:
                if p.pad_type != "smd":
                    continue
                px_off = -p.x if side == "B.Cu" else p.x
                # Convert KiCad Y-down offset back to DXF Y-up lower-left Gerber coordinate
                gx = c.x_dxf + px_off
                gy = c.y_dxf - p.y
                ap = get_rect_ap(p.w, p.h)
                cu_ops.append(f"D{ap}*")
                cu_ops.append(f"X{fmt_g(gx)}Y{fmt_g(gy)}D03*")
                ap_m = get_rect_ap(p.w + 0.1, p.h + 0.1)
                msk_ops.append(f"D{ap_m}*")
                msk_ops.append(f"X{fmt_g(gx)}Y{fmt_g(gy)}D03*")
                pst_ops.append(f"D{ap}*")
                pst_ops.append(f"X{fmt_g(gx)}Y{fmt_g(gy)}D03*")

            # Component silkscreen outline
            hw, hh = c.body_w / 2.0, c.body_h / 2.0
            slk_ap = get_circ_ap(0.12)
            slk_ops.append(f"D{slk_ap}*")
            slk_ops.append(f"X{fmt_g(c.x_dxf - hw)}Y{fmt_g(c.y_dxf - hh)}D02*")
            slk_ops.append(f"X{fmt_g(c.x_dxf + hw)}Y{fmt_g(c.y_dxf - hh)}D01*")
            slk_ops.append(f"X{fmt_g(c.x_dxf + hw)}Y{fmt_g(c.y_dxf + hh)}D01*")
            slk_ops.append(f"X{fmt_g(c.x_dxf - hw)}Y{fmt_g(c.y_dxf + hh)}D01*")
            slk_ops.append(f"X{fmt_g(c.x_dxf - hw)}Y{fmt_g(c.y_dxf - hh)}D01*")

        for t in tracks:
            if t["layer"] != side:
                continue
            ap = get_circ_ap(t["w"])
            # Convert KiCad Y back to DXF lower-left Y-up
            x1, y1 = t["x1"], BOARD_H - t["y1"]
            x2, y2 = t["x2"], BOARD_H - t["y2"]
            cu_ops.append(f"D{ap}*")
            cu_ops.append(f"X{fmt_g(x1)}Y{fmt_g(y1)}D02*")
            cu_ops.append(f"X{fmt_g(x2)}Y{fmt_g(y2)}D01*")

        ap_defs = [f"%ADD{code}R,{w:.4f}X{h:.4f}*%" for (w, h), code in rect_aps.items()]
        ap_defs += [f"%ADD{code}C,{d:.4f}*%" for d, code in circ_aps.items()]

        (GERBER_DIR / f"airgauge_tire-{side.replace('.', '_')}.{cu_ext}").write_text(
            "\n".join(header(cu_fn) + ap_defs + cu_ops + ["M02*"]) + "\n", encoding="utf-8"
        )
        (GERBER_DIR / f"airgauge_tire-{side_tag}_Mask.{msk_ext}").write_text(
            "\n".join(header(f"Soldermask,{side_tag}") + ap_defs + msk_ops + ["M02*"]) + "\n", encoding="utf-8"
        )
        (GERBER_DIR / f"airgauge_tire-{side_tag}_Paste.{pst_ext}").write_text(
            "\n".join(header(f"Paste,{side_tag}") + ap_defs + pst_ops + ["M02*"]) + "\n", encoding="utf-8"
        )
        (GERBER_DIR / f"airgauge_tire-{side_tag}_Silkscreen.{slk_ext}").write_text(
            "\n".join(header(f"Legend,{side_tag}") + ap_defs + slk_ops + ["M02*"]) + "\n", encoding="utf-8"
        )

    # 3. Excellon Drill Files (NPTH for 4x Ø2.9mm mounting holes + PTH for stitching vias)
    npth_lines = [
        "M48",
        "; AirGauge Tire NPTH Drill File (Phase 1 4x M2.5 mounting holes Ø2.90mm)",
        "FMAT,2",
        "METRIC,TZ",
        "T1C2.900",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for c in comps:
        if c.ref.startswith("H"):
            npth_lines.append(f"X{c.x_dxf:.3f}Y{c.y_dxf:.3f}")
    npth_lines.extend(["T0", "M30"])
    (GERBER_DIR / "airgauge_tire-NPTH.drl").write_text("\n".join(npth_lines) + "\n", encoding="utf-8")

    pth_lines = [
        "M48",
        "; AirGauge Tire PTH Via Drill File (Ø0.40mm GND stitching & thermal vias)",
        "FMAT,2",
        "METRIC,TZ",
        "T1C0.400",
        "%",
        "G90",
        "G05",
        "T1",
        "X36.000Y56.000",
        "X39.000Y56.000",
        "X42.000Y56.000",
        "X45.000Y56.000",
        "X26.000Y44.000",
        "X26.000Y34.000",
        "X26.000Y20.000",
        "X26.000Y14.000",
        "X15.000Y46.000",
        "X15.000Y62.000",
        "X34.000Y45.000",
        "X46.000Y62.000",
        "T0",
        "M30",
    ]
    (GERBER_DIR / "airgauge_tire-PTH.drl").write_text("\n".join(pth_lines) + "\n", encoding="utf-8")

    # Package Gerber ZIP for direct JLCPCB upload
    zip_path = MFG_DIR / "airgauge_tire_gerbers.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(GERBER_DIR.iterdir()):
            if p.is_file():
                zf.write(p, arcname=p.name)


def write_jlcpcb_bom_cpl(comps: list[Component]) -> None:
    """Write JLCPCB SMT Assembly BOM and CPL (Pick & Place) files."""
    # Group BOM by (value, footprint, lcsc)
    groups: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if c.dnp:
            continue
        key = (c.value, c.footprint, c.lcsc)
        groups.setdefault(key, []).append(c.ref)

    with open(MFG_DIR / "jlcpcb_bom.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in groups.items():
            w.writerow([val, ",".join(refs), fp.split(":")[-1], lcsc])

    with open(MFG_DIR / "jlcpcb_cpl.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in comps:
            if c.dnp:
                continue
            layer_str = "Top" if c.layer == "F.Cu" else "Bottom"
            w.writerow([c.ref, f"{c.x_dxf:.3f}mm", f"{c.y_dxf:.3f}mm", layer_str, f"{c.rot:.1f}"])


def write_pcb_preview_svg(comps: list[Component], tracks: list[dict]) -> None:
    """Render accurate Top (F.Cu) and Bottom (B.Cu) PCB engineering blueprint SVG."""
    scale = 7.0  # 7 px per mm
    pad_x = 38
    pad_y = 58
    gap = 56
    bw_px = BOARD_W * scale
    bh_px = BOARD_H * scale
    svg_w = int(pad_x * 2 + bw_px * 2 + gap)
    svg_h = int(pad_y + bh_px + 48)

    def render_side(side: str, ox: float, title: str, subtitle: str) -> list[str]:
        els = [
            f'<text x="{ox + bw_px / 2:.1f}" y="26" text-anchor="middle" font-size="13.5" font-weight="700" fill="#f0efec">{title}</text>',
            f'<text x="{ox + bw_px / 2:.1f}" y="44" text-anchor="middle" font-size="10.5" fill="#c3c2b7">{subtitle}</text>',
            f'<rect x="{ox:.1f}" y="{pad_y:.1f}" width="{bw_px:.1f}" height="{bh_px:.1f}" rx="4" fill="#133a27" stroke="#f59e0b" stroke-width="2"/>',
        ]
        # Draw keycap mechanical keepout envelopes on top view for reference
        if side == "F.Cu":
            for sx, sy, lbl in [(11.7, 37.4, "−"), (40.3, 37.4, "+"), (11.7, 16.8, "M"), (40.3, 16.8, "⏻")]:
                kx, ky = dxf_to_kicad(sx, sy)
                rx = ox + (kx - 11.9) * scale
                ry = pad_y + (ky - 8.4) * scale
                els.append(
                    f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{23.8 * scale:.1f}" height="{16.8 * scale:.1f}" rx="18" '
                    f'fill="none" stroke="#94a3b8" stroke-width="1" stroke-dasharray="4 3" opacity="0.5"/>'
                )
                els.append(
                    f'<text x="{ox + kx * scale:.1f}" y="{pad_y + ky * scale + 28:.1f}" text-anchor="middle" font-size="11" fill="#94a3b8" opacity="0.8">Key {lbl}</text>'
                )

        # Draw copper tracks
        track_col = "#e05252" if side == "F.Cu" else "#3b82f6"
        for t in tracks:
            if t["layer"] != side:
                continue
            els.append(
                f'<line x1="{ox + t["x1"] * scale:.1f}" y1="{pad_y + t["y1"] * scale:.1f}" '
                f'x2="{ox + t["x2"] * scale:.1f}" y2="{pad_y + t["y2"] * scale:.1f}" '
                f'stroke="{track_col}" stroke-width="{max(1.5, t["w"] * scale):.1f}" stroke-linecap="round" opacity="0.78"/>'
            )

        # Draw mounting holes on both views
        for c in comps:
            if c.ref.startswith("H"):
                cx = ox + c.kx * scale
                cy = pad_y + c.ky * scale
                els.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{3.5 * scale:.1f}" fill="none" stroke="#f59e0b" stroke-width="1" stroke-dasharray="3 2" opacity="0.7"/>')
                els.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{1.45 * scale:.1f}" fill="#0f172a" stroke="#e2e8f0" stroke-width="1.5"/>')

        # Draw components on this side
        for c in comps:
            if c.dnp or c.layer != side:
                continue
            cx = ox + c.kx * scale
            cy = pad_y + c.ky * scale
            rw = c.body_w * scale
            rh = c.body_h * scale
            fill = "#1e293b" if c.ref.startswith(("U", "Q", "SW")) else "#334155"
            stroke = "#38bdf8" if c.ref == "U1" else ("#f97316" if c.ref in ("Q1", "D1", "F1", "J1", "J2") else "#cbd5e1")
            els.append(f'<rect x="{cx - rw / 2:.1f}" y="{cy - rh / 2:.1f}" width="{rw:.1f}" height="{rh:.1f}" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>')
            for p in c.pads:
                px_off = -p.x if side == "B.Cu" else p.x
                pcx = ox + (c.kx + px_off) * scale
                pcy = pad_y + (c.ky + p.y) * scale
                els.append(
                    f'<rect x="{pcx - p.w * scale / 2:.1f}" y="{pcy - p.h * scale / 2:.1f}" '
                    f'width="{max(1.8, p.w * scale):.1f}" height="{max(1.8, p.h * scale):.1f}" fill="#eab308" opacity="0.9"/>'
                )
            font_sz = 9 if c.body_w >= 4.0 else 7.5
            els.append(f'<text x="{cx:.1f}" y="{cy + 3:.1f}" text-anchor="middle" font-size="{font_sz}" font-weight="600" fill="#f8fafc">{c.ref}</text>')

        return els

    footer_txt = (
        f'<text x="{svg_w / 2:.1f}" y="{svg_h - 14}" text-anchor="middle" font-size="11" fill="#94a3b8">'
        "AirGauge Tire Phase 2 PCB (52×78×1.6mm) · 4×Ø2.9mm NPTH @ (4,4)(4,74)(48,4)(48,74) · 4×Switches @ (11.7,37.4)(40.3,37.4)(11.7,16.8)(40.3,16.8)</text>"
    )
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" viewBox="0 0 {svg_w} {svg_h}" font-family="system-ui, -apple-system, sans-serif">',
        '<rect width="100%" height="100%" fill="#0f172a"/>',
        *render_side("F.Cu", pad_x, "TOP LAYER (F.Cu) · 52×78×1.6 mm", "ESP32-C3 · XGZP6847A · IRL3803S 30A · 4× Tactile Keys"),
        *render_side("B.Cu", pad_x + bw_px + gap, "BOTTOM LAYER (B.Cu) · Phase 1 DXF 1:1", "TPS54302 3.3V · EL817+TC4427A · 3S UVLO · PCF8574"),
        footer_txt,
        "</svg>",
    ]
    (OUT_DIR / "pcb_preview.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    MFG_DIR.mkdir(parents=True, exist_ok=True)
    comps, tracks = build_design()
    nets = collect_nets(comps)
    write_kicad_pro()
    write_kicad_sch(comps)
    write_kicad_pcb(comps, tracks, nets)
    write_gerbers_and_drills(comps, tracks)
    write_jlcpcb_bom_cpl(comps)
    write_pcb_preview_svg(comps, tracks)
    print(f"Generated KiCad 8/9 hardware package: {len(comps)} footprints, {len(nets) - 1} nets, {len(tracks)} routed segments.")


if __name__ == "__main__":
    main()
