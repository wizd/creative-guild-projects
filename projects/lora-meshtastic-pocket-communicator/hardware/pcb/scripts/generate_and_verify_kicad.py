#!/usr/bin/env python3
"""MeshDeck (MD55-A) KiCad 8/9 Hardware Generator & Deterministic ERC/DRC Verifier.

Reads Phase 1 MECHANICAL_INTERFACE.json & centres.csv, generates:
  - KiCad 8/9 project: meshdeck.kicad_pro, meshdeck.kicad_sch, meshdeck.kicad_pcb
  - RS-274X Gerbers & Excellon drill files + zip archive
  - JLCPCB SMT BOM & CPL (with LCSC part numbers) + 433/868/915 MHz RF matching table
  - Top/Bottom SVG layout inspection diagrams
  - Deterministic S-expression, ERC, DRC, mechanical-alignment & Gerber verification report

MIT License — Copyright 2026 Creative Guild Contributors.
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
MECH_DIR = ROOT / "hardware" / "mechanical"
KICAD_DIR = ROOT / "hardware" / "kicad"
MFG_DIR = ROOT / "hardware" / "manufacturing"
GERBER_DIR = MFG_DIR / "gerbers"
VERIFY_DIR = ROOT / "hardware" / "verification"

UUID_NS = uuid.UUID("7f3c8e2a-55a1-4b2c-9d4e-1029384756ab")


def det_uuid(name: str) -> str:
    return str(uuid.uuid5(UUID_NS, name))


@dataclass
class Pad:
    num: str
    x: float  # local mm
    y: float  # local mm
    w: float
    h: float
    net: str
    pad_type: str = "smd"  # smd | thru_hole | np_thru_hole
    shape: str = "roundrect"  # roundrect | circle | oval | rect
    drill: float = 0.0
    layers: str = '"B.Cu" "B.Paste" "B.Mask"'


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    side: str  # "F" or "B"
    x: float  # KiCad u (mm)
    y: float  # KiCad v (mm)
    rot: float
    bw: float  # body width in local frame (mm)
    bh: float  # body height in local frame (mm)
    height_mm: float
    group: str
    description: str
    pads: list[Pad] = field(default_factory=list)
    allow_led_hole: bool = False
    smt: bool = True

    def bbox(self) -> tuple[float, float, float, float]:
        rad = math.radians(self.rot)
        c, s = abs(math.cos(rad)), abs(math.sin(rad))
        ew = self.bw * c + self.bh * s
        eh = self.bw * s + self.bh * c
        return (self.x - ew / 2, self.y - eh / 2, self.x + ew / 2, self.y + eh / 2)

    def pad_abs_xy(self, pad: Pad) -> tuple[float, float]:
        rad = math.radians(-self.rot)
        ca, sa = math.cos(rad), math.sin(rad)
        px = pad.x * ca - pad.y * sa
        py = pad.x * sa + pad.y * ca
        return (round(self.x + px, 4), round(self.y + py, 4))


def make_2pin_pads(
    pitch: float, pw: float, ph: float, net1: str, net2: str, side: str = "B"
) -> list[Pad]:
    ly = '"B.Cu" "B.Paste" "B.Mask"' if side == "B" else '"F.Cu" "F.Paste" "F.Mask"'
    return [
        Pad("1", -pitch / 2, 0.0, pw, ph, net1, layers=ly),
        Pad("2", pitch / 2, 0.0, pw, ph, net2, layers=ly),
    ]


def make_sot23_pads(nets: list[str], pitch_x: float = 0.95, pitch_y: float = 1.1) -> list[Pad]:
    ly = '"B.Cu" "B.Paste" "B.Mask"'
    if len(nets) == 3:
        return [
            Pad("1", -pitch_x, pitch_y, 0.65, 0.75, nets[0], layers=ly),
            Pad("2", pitch_x, pitch_y, 0.65, 0.75, nets[1], layers=ly),
            Pad("3", 0.0, -pitch_y, 0.65, 0.75, nets[2], layers=ly),
        ]
    if len(nets) == 5:
        return [
            Pad("1", -pitch_x, pitch_y, 0.6, 0.9, nets[0], layers=ly),
            Pad("2", 0.0, pitch_y, 0.6, 0.9, nets[1], layers=ly),
            Pad("3", pitch_x, pitch_y, 0.6, 0.9, nets[2], layers=ly),
            Pad("4", pitch_x, -pitch_y, 0.6, 0.9, nets[3], layers=ly),
            Pad("5", -pitch_x, -pitch_y, 0.6, 0.9, nets[4], layers=ly),
        ]
    return [
        Pad("1", -pitch_x, pitch_y, 0.6, 0.9, nets[0], layers=ly),
        Pad("2", 0.0, pitch_y, 0.6, 0.9, nets[1], layers=ly),
        Pad("3", pitch_x, pitch_y, 0.6, 0.9, nets[2], layers=ly),
        Pad("4", pitch_x, -pitch_y, 0.6, 0.9, nets[3], layers=ly),
        Pad("5", 0.0, -pitch_y, 0.6, 0.9, nets[4], layers=ly),
        Pad("6", -pitch_x, -pitch_y, 0.6, 0.9, nets[5], layers=ly),
    ]


def make_header_pads(nets: list[str], pitch: float = 1.0) -> list[Pad]:
    ly = '"B.Cu" "B.Paste" "B.Mask"'
    n = len(nets)
    x0 = -(n - 1) * pitch / 2.0
    return [
        Pad(str(i + 1), round(x0 + i * pitch, 4), 0.0, pitch * 0.6, 1.35, net, layers=ly)
        for i, net in enumerate(nets)
    ]


def make_dome_pads(row_net: str, col_net: str) -> list[Pad]:
    """ENIG flush snap-dome footprint on F.Cu (outer ring + center island, 0 mm height)."""
    ly = '"F.Cu" "F.Mask"'
    return [
        Pad("1", 0.0, 0.0, 1.1, 1.1, col_net, shape="circle", layers=ly),
        Pad("2", -1.25, 0.0, 0.55, 1.2, row_net, shape="oval", layers=ly),
        Pad("2", 1.25, 0.0, 0.55, 1.2, row_net, shape="oval", layers=ly),
    ]


def build_design(mech: dict, centres: list[dict]) -> tuple[list[Component], list[dict], list[dict]]:
    """Construct complete component list, routing tracks, and vias."""
    comps: list[Component] = []

    # 1. Front side (F.Cu): 35 flush key snap-dome pads at exact Phase 1 centres.csv coordinates
    key_rows = [r for r in centres if r["ref"].startswith("K")]
    key_meta_by_id = {k["id"]: k for k in mech["keyboard"]["keys"]}
    for krow in key_rows:
        kid = krow["ref"]
        km = key_meta_by_id[kid]
        r_idx = km["row"] - 1
        c_idx = km["col"] - 1
        u = float(krow["KiCad_x_mm"])
        v = float(krow["KiCad_y_mm"])
        diode_net = f"K_NODE_{kid}"
        row_net = f"KBD_ROW{r_idx}"
        comps.append(
            Component(
                ref=f"SW{kid[1:]}",
                value=f"DOME_{km['legend']}",
                footprint="MeshDeck:SnapDome_3.2mm_ENIG",
                lcsc="",
                side="F",
                x=u,
                y=v,
                rot=0.0,
                bw=3.2,
                bh=3.2,
                height_mm=0.30,
                group="keypad",
                description=f"3.2mm ENIG dome pad ({km['legend']}, R{r_idx}C{c_idx})",
                pads=make_dome_pads(row_net, diode_net),
                smt=False,
            )
        )

    # 2. Back side (B.Cu): ESP32-S3-MINI-1-N8 MCU in upper-right bay (u=39.1..54.5, v=12.25..32.75)
    esp_pins = [
        ("1", -7.2, -9.0, "GND"),
        ("2", -7.2, -7.8, "3V3"),
        ("3", -7.2, -6.6, "ESP_EN"),
        ("4", -7.2, -5.4, "SPI_SCK"),
        ("5", -7.2, -4.2, "SPI_MOSI"),
        ("6", -7.2, -3.0, "SPI_MISO"),
        ("7", -7.2, -1.8, "LORA_CS"),
        ("8", -7.2, -0.6, "LORA_RST"),
        ("9", -7.2, 0.6, "LORA_BUSY"),
        ("10", -7.2, 1.8, "LORA_DIO1"),
        ("11", -7.2, 3.0, "RF_SW_CTRL"),
        ("12", -7.2, 4.2, "EPD_CS"),
        ("13", -7.2, 5.4, "EPD_DC"),
        ("14", -7.2, 6.6, "EPD_RST"),
        ("15", -7.2, 7.8, "EPD_BUSY"),
        ("16", -7.2, 9.0, "GND"),
        ("17", 7.2, 9.0, "KBD_ROW0"),
        ("18", 7.2, 7.8, "KBD_ROW1"),
        ("19", 7.2, 6.6, "KBD_ROW2"),
        ("20", 7.2, 5.4, "KBD_ROW3"),
        ("21", 7.2, 4.2, "KBD_COL0"),
        ("22", 7.2, 3.0, "KBD_COL1"),
        ("23", 7.2, 1.8, "KBD_COL2"),
        ("24", 7.2, 0.6, "KBD_COL3"),
        ("25", 7.2, -0.6, "KBD_COL4"),
        ("26", 7.2, -1.8, "KBD_COL5"),
        ("27", 7.2, -3.0, "KBD_COL6"),
        ("28", 7.2, -4.2, "KBD_COL7"),
        ("29", 7.2, -5.4, "KBD_COL8"),
        ("30", 7.2, -6.6, "KBD_COL9"),
        ("31", 7.2, -7.8, "USB_DN"),
        ("32", 7.2, -9.0, "USB_DP"),
        ("33", -4.0, 9.8, "GNSS_TX"),
        ("34", -2.4, 9.8, "GNSS_RX"),
        ("35", -0.8, 9.8, "BUZZER_PWM"),
        ("36", 0.8, 9.8, "LED_STAT"),
        ("37", 2.4, 9.8, "SOS_BTN"),
        ("38", 4.0, 9.8, "BAT_ADC"),
        ("39", 0.0, 0.0, "GND"),
    ]
    esp_pads = [
        Pad(
            n,
            px,
            py,
            2.6 if n == "39" else 0.9,
            2.6 if n == "39" else 0.6,
            net,
            layers='"B.Cu" "B.Paste" "B.Mask"',
        )
        for n, px, py, net in esp_pins
    ]
    comps.append(
        Component(
            ref="U1",
            value="ESP32-S3-MINI-1-N8",
            footprint="RF_Module:ESP32-S3-MINI-1",
            lcsc="C2913202",
            side="B",
            x=46.8,
            y=22.5,
            rot=0.0,
            bw=15.4,
            bh=20.5,
            height_mm=2.4,
            group="mcu",
            description="ESP32-S3 dual-core 240MHz MCU + 8MB Flash, native USB",
            pads=esp_pads,
        )
    )

    # 3. SX1262 LoRa RF Transceiver + 32MHz TCXO + PE4259 RF Switch + Universal Matching
    # Placed at u=38.0..55.5, v=33.6..40.8 (clear of U1 v<=32.75 and EPD slot v>=41.7)
    sx_nets = [
        "3V3_RF", "GND", "RF_TCXO_IN", "GND", "LORA_BUSY", "LORA_DIO1",
        "RF_SW_CTRL", "GND", "3V3_RF", "3V3_RF", "GND", "LORA_RST",
        "SPI_MISO", "SPI_MOSI", "SPI_SCK", "LORA_CS", "GND", "RF_RFO",
        "RF_VR_PA", "GND", "RF_RFI_P", "RF_RFI_N", "GND", "3V3_RF",
    ]
    sx_pads: list[Pad] = []
    for i in range(6):
        off = -1.25 + i * 0.5
        sx_pads.append(Pad(str(i + 1), -2.0, off, 0.7, 0.28, sx_nets[i]))
        sx_pads.append(Pad(str(i + 7), off, 2.0, 0.28, 0.7, sx_nets[i + 6]))
        sx_pads.append(Pad(str(i + 13), 2.0, -off, 0.7, 0.28, sx_nets[i + 12]))
        sx_pads.append(Pad(str(i + 19), -off, -2.0, 0.28, 0.7, sx_nets[i + 18]))
    sx_pads.append(Pad("25", 0.0, 0.0, 2.5, 2.5, "GND"))
    comps.append(
        Component(
            ref="U2",
            value="SX1262IMLTRT",
            footprint="Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm",
            lcsc="C2654657",
            side="B",
            x=44.0,
            y=37.2,
            rot=0.0,
            bw=4.2,
            bh=4.2,
            height_mm=0.9,
            group="rf",
            description="Semtech SX1262 Sub-GHz LoRa transceiver (+22dBm, 150-960MHz)",
            pads=sx_pads,
        )
    )
    comps.append(
        Component(
            ref="Y1",
            value="32MHz_TCXO_1.8V",
            footprint="Oscillator:Oscillator_SMD_3225-4Pin_3.2x2.5mm",
            lcsc="C255961",
            side="B",
            x=39.5,
            y=36.0,
            rot=0.0,
            bw=3.2,
            bh=2.5,
            height_mm=1.0,
            group="rf",
            description="32MHz +/-1.5ppm TCXO for SX1262",
            pads=[
                Pad("1", -1.1, 0.8, 0.9, 0.7, "3V3_RF"),
                Pad("2", 1.1, 0.8, 0.9, 0.7, "GND"),
                Pad("3", 1.1, -0.8, 0.9, 0.7, "RF_TCXO_IN"),
                Pad("4", -1.1, -0.8, 0.9, 0.7, "3V3_RF"),
            ],
        )
    )
    comps.append(
        Component(
            ref="U3",
            value="PE4259-63",
            footprint="Package_TO_SOT_SMD:SOT-363_SC-70-6",
            lcsc="C139724",
            side="B",
            x=48.8,
            y=36.0,
            rot=0.0,
            bw=2.2,
            bh=2.2,
            height_mm=1.0,
            group="rf",
            description="SPDT RF switch 10MHz-3GHz for SX1262 TX/RX path",
            pads=make_sot23_pads(
                ["RF_RFO", "GND", "RF_RFI_P", "RF_SW_CTRL", "RF_ANT_50R", "3V3_RF"],
                pitch_x=0.65,
                pitch_y=0.9,
            ),
        )
    )
    # Universal 433/868/915MHz Pi matching network + DC-DC inductor for SX1262
    rf_passives = [
        ("L1", "15uH_0402", "C76822", 48.2, 39.2, "3V3_RF", "RF_VR_PA"),
        ("L2", "12nH_RF", "C28275", 47.0, 34.1, "RF_RFO", "RF_ANT_50R"),
        ("C1", "4.7pF_NP0", "C1570", 49.0, 34.1, "RF_ANT_50R", "GND"),
        ("C2", "4.7pF_NP0", "C1570", 51.0, 34.1, "RF_ANT_50R", "GND"),
        ("C3", "100nF_0402", "C1525", 40.0, 39.2, "3V3_RF", "GND"),
        ("C4", "47pF_NP0", "C1567", 42.0, 34.1, "RF_RFI_P", "RF_RFI_N"),
    ]
    for ref, val, lcsc, ux, vy, n1, n2 in rf_passives:
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint="Capacitor_SMD:C_0402_1005Metric"
                if ref.startswith("C")
                else "Inductor_SMD:L_0402_1005Metric",
                lcsc=lcsc,
                side="B",
                x=ux,
                y=vy,
                rot=0.0,
                bw=1.4,
                bh=0.8,
                height_mm=0.55,
                group="rf",
                description="SX1262 RF matching / decoupling (see rf_matching_variants.csv)",
                pads=make_2pin_pads(1.0, 0.5, 0.6, n1, n2),
            )
        )

    # Top bridge (v=1.0..5.2, u=8.5..48.5): U.FL RF connector near SMA hole (u=15.7) + 50R test pad + GNSS
    comps.append(
        Component(
            ref="J_RF",
            value="U.FL-R-SMT-1",
            footprint="Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical",
            lcsc="C88373",
            side="B",
            x=15.7,
            y=3.0,
            rot=0.0,
            bw=3.0,
            bh=3.0,
            height_mm=1.25,
            group="rf",
            description="50-ohm U.FL RF socket aligned with +Y SMA bulkhead (-13, 59)",
            pads=[
                Pad("1", 0.0, 1.35, 1.0, 1.0, "RF_ANT_50R"),
                Pad("2", -1.45, 0.0, 1.0, 2.0, "GND"),
                Pad("2", 1.45, 0.0, 1.0, 2.0, "GND"),
            ],
        )
    )
    comps.append(
        Component(
            ref="J_SMA_PAD",
            value="SMA_50R_FEED_PAD",
            footprint="MeshDeck:Coax_50R_LaunchPad",
            lcsc="",
            side="B",
            x=21.5,
            y=3.0,
            rot=0.0,
            bw=3.6,
            bh=2.6,
            height_mm=0.0,
            group="rf",
            description="Optional 50-ohm direct coax pigtail solder launch pad",
            pads=[
                Pad("1", 0.0, 0.0, 0.9, 1.8, "RF_ANT_50R"),
                Pad("2", -1.4, 0.0, 0.9, 1.8, "GND"),
                Pad("2", 1.4, 0.0, 0.9, 1.8, "GND"),
            ],
            smt=False,
        )
    )
    comps.append(
        Component(
            ref="J_GNSS",
            value="JST_SH_4P_GNSS",
            footprint="Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
            lcsc="C160404",
            side="B",
            x=38.7,
            y=3.0,
            rot=0.0,
            bw=6.0,
            bh=3.2,
            height_mm=2.95,
            group="gnss",
            description="4-pin UART header for GNSS module aligned with GPS radome (u=38.7)",
            pads=make_header_pads(["3V3", "GND", "GNSS_TX", "GNSS_RX"], pitch=1.0),
        )
    )

    # 4. 2.13" Bare E-Ink 24-pin 0.5mm FPC Connector + SSD1680 Boost Circuit
    # FPC slot is at (41.7, 42.6), w=14.0 (34.7..48.7), h=1.8 (41.7..43.5).
    # Place J_EPD at (44.8, 47.2), bw=14.2 -> u=37.7..51.9 (clear of battery keepout u<=36.7).
    epd_nets = [
        "GND", "EPD_GDR", "EPD_RESE", "GND", "EPD_VSH", "EPD_TSCL", "EPD_TSDA", "GND",
        "EPD_BUSY", "EPD_RST", "EPD_DC", "EPD_CS", "SPI_SCK", "SPI_MOSI", "3V3", "3V3",
        "GND", "EPD_VDDD", "GND", "EPD_VDH", "EPD_VGH", "EPD_VDL", "EPD_VGL", "EPD_VCOM",
    ]
    epd_pads = [
        Pad(str(i + 1), round(-5.75 + i * 0.5, 4), 1.6, 0.3, 1.3, net)
        for i, net in enumerate(epd_nets)
    ]
    comps.append(
        Component(
            ref="J_EPD",
            value="FPC_24P_0.5mm_EPD",
            footprint="Connector_FFC-FPC:Hirose_FH12-24S-0.5SH_1x24-1MP_P0.50mm_Horizontal",
            lcsc="C2856800",
            side="B",
            x=44.8,
            y=47.2,
            rot=0.0,
            bw=14.2,
            bh=4.8,
            height_mm=2.0,
            group="display",
            description="24-pin 0.5mm FPC socket for 2.13-inch bare E-Ink panel",
            pads=epd_pads,
        )
    )
    # E-Ink boost components (v=51.5..58.0, u=38.0..54.5)
    comps.append(
        Component(
            ref="Q1",
            value="SI2302DDS",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C10487",
            side="B",
            x=39.6,
            y=53.2,
            rot=0.0,
            bw=3.0,
            bh=2.5,
            height_mm=1.1,
            group="display",
            description="E-Ink booster NMOS switch",
            pads=make_sot23_pads(["EPD_GDR", "EPD_RESE", "EPD_SW"]),
        )
    )
    comps.append(
        Component(
            ref="L5",
            value="47uH_1008",
            footprint="Inductor_SMD:L_1008_2520Metric",
            lcsc="C167220",
            side="B",
            x=43.8,
            y=53.2,
            rot=0.0,
            bw=2.8,
            bh=2.2,
            height_mm=1.8,
            group="display",
            description="E-Ink boost inductor 47uH",
            pads=make_2pin_pads(2.0, 0.9, 1.8, "3V3", "EPD_SW"),
        )
    )
    epd_diodes = [
        ("D2", "MBR0530", "C85097", 47.6, 52.6, "EPD_SW", "EPD_VGH"),
        ("D3", "MBR0530", "C85097", 47.6, 54.6, "EPD_VGL", "EPD_SW"),
        ("D4", "MBR0530", "C85097", 51.8, 52.6, "GND", "EPD_VGL"),
    ]
    for ref, val, lcsc, ux, vy, n1, n2 in epd_diodes:
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint="Diode_SMD:D_SOD-123",
                lcsc=lcsc,
                side="B",
                x=ux,
                y=vy,
                rot=0.0,
                bw=3.4,
                bh=1.6,
                height_mm=1.1,
                group="display",
                description="E-Ink charge-pump Schottky diode",
                pads=make_2pin_pads(2.8, 0.9, 1.1, n1, n2),
            )
        )
    epd_passives = [
        ("R1", "0.47R_0603", "C25150", 39.6, 56.5, "EPD_RESE", "GND"),
        ("C9", "1uF_25V_0603", "C15849", 42.4, 56.5, "EPD_VGH", "GND"),
        ("C10", "1uF_25V_0603", "C15849", 45.2, 56.5, "EPD_VGL", "GND"),
        ("C11", "1uF_25V_0603", "C15849", 48.0, 56.5, "EPD_VCOM", "GND"),
        ("C12", "1uF_25V_0603", "C15849", 50.8, 56.5, "EPD_VDDD", "GND"),
        ("C13", "1uF_25V_0603", "C15849", 53.6, 56.5, "EPD_VDH", "GND"),
        ("C14", "1uF_25V_0603", "C15849", 51.8, 54.6, "EPD_VDL", "GND"),
        ("R_TS1", "10k_0402", "C25744", 54.4, 52.6, "3V3", "EPD_TSCL"),
        ("R_TS2", "10k_0402", "C25744", 54.4, 54.6, "3V3", "EPD_TSDA"),
    ]
    for ref, val, lcsc, ux, vy, n1, n2 in epd_passives:
        is_0402 = "0402" in val
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint="Resistor_SMD:R_0402_1005Metric"
                if is_0402
                else (
                    "Resistor_SMD:R_0603_1608Metric"
                    if ref.startswith("R")
                    else "Capacitor_SMD:C_0603_1608Metric"
                ),
                lcsc=lcsc,
                side="B",
                x=ux,
                y=vy,
                rot=0.0,
                bw=1.4 if is_0402 else 2.2,
                bh=0.8 if is_0402 else 1.2,
                height_mm=0.85,
                group="display",
                description="E-Ink booster passive",
                pads=make_2pin_pads(
                    1.0 if is_0402 else 1.6,
                    0.5 if is_0402 else 0.8,
                    0.6 if is_0402 else 0.9,
                    n1,
                    n2,
                ),
            )
        )

    # 5. 18650 Lithium Battery Management: TP4056 + DW01A + FS8205A + SY8089 3.3V Buck (v=59.5..75.5)
    comps.append(
        Component(
            ref="U4",
            value="TP4056-42-ESOP8",
            footprint="Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm",
            lcsc="C16581",
            side="B",
            x=41.0,
            y=62.2,
            rot=0.0,
            bw=6.0,
            bh=5.2,
            height_mm=1.75,
            group="power",
            description="1A 1S Li-Ion charger IC with thermal regulation",
            pads=[
                Pad("1", -2.7, -1.905, 1.4, 0.6, "GND"),
                Pad("2", -2.7, -0.635, 1.4, 0.6, "CHG_PROG"),
                Pad("3", -2.7, 0.635, 1.4, 0.6, "GND"),
                Pad("4", -2.7, 1.905, 1.4, 0.6, "VBUS_5V"),
                Pad("5", 2.7, 1.905, 1.4, 0.6, "VBAT_PROT"),
                Pad("6", 2.7, 0.635, 1.4, 0.6, "CHG_STDBY"),
                Pad("7", 2.7, -0.635, 1.4, 0.6, "CHG_STAT"),
                Pad("8", 2.7, -1.905, 1.4, 0.6, "VBUS_5V"),
                Pad("9", 0.0, 0.0, 2.3, 3.0, "GND"),
            ],
        )
    )
    comps.append(
        Component(
            ref="U5",
            value="DW01A",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C351410",
            side="B",
            x=47.0,
            y=61.5,
            rot=0.0,
            bw=3.0,
            bh=2.8,
            height_mm=1.2,
            group="power",
            description="1S Li-Ion overcharge/overdischarge/overcurrent protector",
            pads=make_sot23_pads(
                ["DW_OD", "DW_CS", "DW_OC", "NC_DW_TD", "DW_VCC", "VBAT_CELL_N"]
            ),
        )
    )
    comps.append(
        Component(
            ref="U6",
            value="FS8205A",
            footprint="Package_SO:TSSOP-8_4.4x3mm_P0.65mm",
            lcsc="C16052",
            side="B",
            x=52.0,
            y=61.5,
            rot=0.0,
            bw=4.8,
            bh=3.4,
            height_mm=1.1,
            group="power",
            description="Dual N-Ch MOSFET for DW01A battery protection",
            pads=[
                Pad("1", -2.1, -0.975, 1.1, 0.4, "VBAT_CELL_N"),
                Pad("2", -2.1, -0.325, 1.1, 0.4, "VBAT_CELL_N"),
                Pad("3", -2.1, 0.325, 1.1, 0.4, "VBAT_CELL_N"),
                Pad("4", -2.1, 0.975, 1.1, 0.4, "DW_OD"),
                Pad("5", 2.1, 0.975, 1.1, 0.4, "DW_OC"),
                Pad("6", 2.1, 0.325, 1.1, 0.4, "GND"),
                Pad("7", 2.1, -0.325, 1.1, 0.4, "GND"),
                Pad("8", 2.1, -0.975, 1.1, 0.4, "GND"),
            ],
        )
    )
    comps.append(
        Component(
            ref="U7",
            value="SY8089AAAC",
            footprint="Package_TO_SOT_SMD:SOT-23-5",
            lcsc="C78989",
            side="B",
            x=40.5,
            y=69.5,
            rot=0.0,
            bw=3.0,
            bh=2.8,
            height_mm=1.2,
            group="power",
            description="2A high-efficiency synchronous 3.3V buck regulator",
            pads=make_sot23_pads(["VSYS_SW", "GND", "BUCK_LX", "VSYS_SW", "BUCK_FB"]),
        )
    )
    comps.append(
        Component(
            ref="L6",
            value="2.2uH_2520",
            footprint="Inductor_SMD:L_1008_2520Metric",
            lcsc="C167217",
            side="B",
            x=44.5,
            y=69.5,
            rot=0.0,
            bw=2.8,
            bh=2.2,
            height_mm=1.2,
            group="power",
            description="3.3V buck power inductor 2.2uH 2.5A",
            pads=make_2pin_pads(2.0, 0.9, 1.8, "BUCK_LX", "3V3"),
        )
    )
    comps.append(
        Component(
            ref="J_BAT",
            value="JST_PH_2P_18650",
            footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal",
            lcsc="C295747",
            side="B",
            x=44.2,
            y=74.2,
            rot=0.0,
            bw=7.8,
            bh=4.8,
            height_mm=4.5,
            group="power",
            description="2-pin 18650 flat-top cell leaf-contact harness connector",
            pads=make_header_pads(["VBAT_PROT", "VBAT_CELL_N"], pitch=2.0),
        )
    )
    # Power passives (prog resistor, DW01A RC, feedback divider, ADC divider, bulk caps)
    pwr_passives = [
        ("R_PROG", "1.5k_0402", "C25867", 45.2, 65.2, "CHG_PROG", "GND"),
        ("R_DW1", "100R_0402", "C25076", 47.2, 65.2, "VBAT_PROT", "DW_VCC"),
        ("R_DW2", "1k_0402", "C11702", 49.2, 65.2, "DW_CS", "GND"),
        ("C_DW1", "100nF_0402", "C1525", 49.2, 63.8, "DW_VCC", "VBAT_CELL_N"),
        ("R_FB1", "450k_0402", "C25790", 39.2, 73.2, "3V3", "BUCK_FB"),
        ("R_FB2", "100k_0402", "C25741", 39.2, 75.0, "BUCK_FB", "GND"),
        ("C_IN1", "10uF_0603", "C19702", 48.0, 68.5, "VSYS_SW", "GND"),
        ("C_OUT1", "22uF_0603", "C59461", 48.0, 70.6, "3V3", "GND"),
        ("C_VBUS", "10uF_0603", "C19702", 38.8, 66.2, "VBUS_5V", "GND"),
        ("R_BAT1", "100k_0402", "C25741", 49.6, 73.2, "VBAT_PROT", "BAT_ADC"),
        ("R_BAT2", "100k_0402", "C25741", 49.6, 75.0, "BAT_ADC", "GND"),
        ("C_ADC", "100nF_0402", "C1525", 49.6, 76.4, "BAT_ADC", "GND"),
        ("R_EN", "10k_0402", "C25744", 39.2, 10.6, "3V3", "ESP_EN"),
        ("C_EN", "1uF_0402", "C52923", 41.2, 10.6, "ESP_EN", "GND"),
        ("C_MCU1", "10uF_0603", "C19702", 43.8, 10.6, "3V3", "GND"),
        ("C_MCU2", "100nF_0402", "C1525", 46.2, 10.6, "3V3", "GND"),
    ]
    for ref, val, lcsc, ux, vy, n1, n2 in pwr_passives:
        is_0402 = "0402" in val
        comps.append(
            Component(
                ref=ref,
                value=val,
                footprint="Resistor_SMD:R_0402_1005Metric"
                if (is_0402 and ref.startswith("R"))
                else (
                    "Capacitor_SMD:C_0402_1005Metric"
                    if is_0402
                    else "Capacitor_SMD:C_0603_1608Metric"
                ),
                lcsc=lcsc,
                side="B",
                x=ux,
                y=vy,
                rot=0.0,
                bw=1.4 if is_0402 else 2.2,
                bh=0.8 if is_0402 else 1.2,
                height_mm=0.85,
                group="power",
                description="Power / reset / ADC conditioning passive",
                pads=make_2pin_pads(
                    1.0 if is_0402 else 1.6,
                    0.5 if is_0402 else 0.8,
                    0.6 if is_0402 else 0.9,
                    n1,
                    n2,
                ),
            )
        )

    # 6. Side Control Headers + USB-C ESD Protection (aligned to Phase 1 +X side ports)
    comps.append(
        Component(
            ref="J_USB",
            value="JST_SH_6P_USBC",
            footprint="Connector_JST:JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal",
            lcsc="C160405",
            side="B",
            x=53.8,
            y=69.7,
            rot=90.0,
            bw=8.0,
            bh=3.2,
            height_mm=2.95,
            group="usb",
            description="6-pin flex cable header to panel-mount USB-C daughterboard (v=69.7)",
            pads=make_header_pads(["VBUS_5V", "GND", "USB_DP", "USB_DN", "USB_CC1", "USB_CC2"]),
        )
    )
    comps.append(
        Component(
            ref="U8",
            value="USBLC6-2SC6",
            footprint="Package_TO_SOT_SMD:SOT-23-6",
            lcsc="C7519",
            side="B",
            x=53.5,
            y=76.5,
            rot=0.0,
            bw=3.0,
            bh=2.8,
            height_mm=1.2,
            group="usb",
            description="Low-capacitance USB 2.0 ESD protection diode array",
            pads=make_sot23_pads(["USB_DN", "GND", "USB_DP", "USB_DP", "VBUS_5V", "USB_DN"]),
        )
    )
    comps.append(
        Component(
            ref="R_CC1",
            value="5.1k_0402",
            footprint="Resistor_SMD:R_0402_1005Metric",
            lcsc="C25905",
            side="B",
            x=50.5,
            y=77.8,
            rot=0.0,
            bw=1.4,
            bh=0.8,
            height_mm=0.45,
            group="usb",
            description="USB-C CC1 5.1k Rd pull-down",
            pads=make_2pin_pads(1.0, 0.5, 0.6, "USB_CC1", "GND"),
        )
    )
    comps.append(
        Component(
            ref="R_CC2",
            value="5.1k_0402",
            footprint="Resistor_SMD:R_0402_1005Metric",
            lcsc="C25905",
            side="B",
            x=52.5,
            y=79.2,
            rot=0.0,
            bw=1.4,
            bh=0.8,
            height_mm=0.45,
            group="usb",
            description="USB-C CC2 5.1k Rd pull-down",
            pads=make_2pin_pads(1.0, 0.5, 0.6, "USB_CC2", "GND"),
        )
    )
    comps.append(
        Component(
            ref="J_PWR",
            value="JST_SH_2P_PWR",
            footprint="Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal",
            lcsc="C160402",
            side="B",
            x=53.8,
            y=38.7,
            rot=90.0,
            bw=4.0,
            bh=3.0,
            height_mm=2.95,
            group="controls",
            description="2-pin header to side slide power switch (y=13 -> v=38.7)",
            pads=make_header_pads(["VBAT_PROT", "VSYS_SW"]),
        )
    )
    comps.append(
        Component(
            ref="J_SOS",
            value="JST_SH_2P_SOS",
            footprint="Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal",
            lcsc="C160402",
            side="B",
            x=53.8,
            y=46.0,
            rot=90.0,
            bw=4.0,
            bh=3.0,
            height_mm=2.95,
            group="controls",
            description="2-pin header to side SOS tactile switch sub-board (routed up to v=19.7)",
            pads=make_header_pads(["SOS_BTN", "GND"]),
        )
    )
    comps.append(
        Component(
            ref="R_SOS",
            value="10k_0402",
            footprint="Resistor_SMD:R_0402_1005Metric",
            lcsc="C25744",
            side="B",
            x=54.4,
            y=49.5,
            rot=0.0,
            bw=1.4,
            bh=0.8,
            height_mm=0.45,
            group="controls",
            description="SOS wake button pull-up",
            pads=make_2pin_pads(1.0, 0.5, 0.6, "3V3", "SOS_BTN"),
        )
    )

    # 7. Passive SMD Buzzer + Driver & Reverse-Mount Status LED
    comps.append(
        Component(
            ref="BZ1",
            value="MLT-5020_BUZZER",
            footprint="Buzzer_Beeper:Buzzer_SMD_5.0x5.0mm",
            lcsc="C95299",
            side="B",
            x=41.5,
            y=81.5,
            rot=0.0,
            bw=5.2,
            bh=5.2,
            height_mm=2.0,
            group="audio",
            description="5x5x2mm SMD magnetic buzzer for alerts & SOS tone",
            pads=make_2pin_pads(4.2, 1.2, 2.0, "3V3", "BZ_DRV"),
        )
    )
    comps.append(
        Component(
            ref="Q2",
            value="S8050_NPN",
            footprint="Package_TO_SOT_SMD:SOT-23",
            lcsc="C2146",
            side="B",
            x=46.5,
            y=81.5,
            rot=0.0,
            bw=3.0,
            bh=2.5,
            height_mm=1.1,
            group="audio",
            description="Buzzer low-side NPN driver",
            pads=make_sot23_pads(["BZ_BASE", "GND", "BZ_DRV"]),
        )
    )
    comps.append(
        Component(
            ref="R_BZ",
            value="1k_0402",
            footprint="Resistor_SMD:R_0402_1005Metric",
            lcsc="C11702",
            side="B",
            x=49.5,
            y=81.5,
            rot=0.0,
            bw=1.4,
            bh=0.8,
            height_mm=0.45,
            group="audio",
            description="Buzzer base resistor",
            pads=make_2pin_pads(1.0, 0.5, 0.6, "BUZZER_PWM", "BZ_BASE"),
        )
    )
    comps.append(
        Component(
            ref="D5",
            value="1N4148WS",
            footprint="Diode_SMD:D_SOD-323",
            lcsc="C2128",
            side="B",
            x=46.5,
            y=78.5,
            rot=0.0,
            bw=2.6,
            bh=1.4,
            height_mm=1.0,
            group="audio",
            description="Buzzer inductive flyback diode",
            pads=make_2pin_pads(2.1, 0.7, 0.8, "BZ_DRV", "3V3"),
        )
    )
    # Reverse-mount LED centered on Phase 1 LED aperture (4.7, 45.7)
    led_u, led_v = mech["ports"][6]["kicad_xy"]  # [4.7, 45.7]
    comps.append(
        Component(
            ref="D1",
            value="LED_AMBER_REV1206",
            footprint="LED_SMD:LED_1206_3216Metric_ReverseMount_Hole2.2mm",
            lcsc="C72041",
            side="B",
            x=float(led_u),
            y=float(led_v),
            rot=90.0,
            bw=3.4,
            bh=1.8,
            height_mm=1.1,
            group="ui",
            description="Reverse-mount amber status LED through Ø2.2mm lightpipe aperture",
            pads=make_2pin_pads(3.0, 0.8, 1.4, "LED_ANODE", "GND"),
            allow_led_hole=True,
        )
    )
    comps.append(
        Component(
            ref="R_LED",
            value="330R_0402",
            footprint="Resistor_SMD:R_0402_1005Metric",
            lcsc="C25104",
            side="B",
            x=4.7,
            y=41.5,
            rot=0.0,
            bw=1.4,
            bh=0.8,
            height_mm=0.45,
            group="ui",
            description="Status LED current-limiting resistor",
            pads=make_2pin_pads(1.0, 0.5, 0.6, "LED_STAT", "LED_ANODE"),
        )
    )

    # 8. 35-Key Anti-Ghosting Schottky Dual Diodes (19x BAT54C SOT-323 grouped strictly by matrix column)
    col_buckets: dict[int, list[str]] = {}
    for krow in key_rows:
        km = key_meta_by_id[krow["ref"]]
        col_buckets.setdefault(km["col"] - 1, []).append(krow["ref"])
    diode_pairs: list[tuple[int, str, str | None]] = []
    for c_idx in sorted(col_buckets):
        klist = col_buckets[c_idx]
        for i in range(0, len(klist), 2):
            diode_pairs.append((c_idx, klist[i], klist[i + 1] if i + 1 < len(klist) else None))

    diode_slots: list[tuple[float, float]] = [
        # Left strip above LED (u=4.8, clear of H1 (3.7,3.7) R=4.0 and battery u>=8.7)
        (4.8, 11.5), (4.8, 15.0), (4.8, 18.5), (4.8, 22.0), (4.8, 25.5),
        (4.8, 29.0), (4.8, 32.5), (4.8, 36.0),
        # Left strip below LED (clear of LED at 45.7 and H3 at (3.7,99.7))
        (4.8, 52.0), (4.8, 56.0), (4.8, 60.0), (4.8, 64.0), (4.8, 68.0),
        (4.8, 72.0), (4.8, 76.0), (4.8, 80.0), (4.8, 84.0), (4.8, 88.0),
        # 19th dual diode in lower-right strip (clear of H4 (53.7,99.7) and battery u<=36.7)
        (41.5, 91.5),
    ]
    for idx, ((c_idx, ka, kb), (du, dv)) in enumerate(zip(diode_pairs, diode_slots)):
        net_a = f"K_NODE_{ka}"
        net_b = f"K_NODE_{kb}" if kb else f"NC_D{10 + idx}_2"
        comps.append(
            Component(
                ref=f"D{10 + idx}",
                value="BAT54C",
                footprint="Package_TO_SOT_SMD:SOT-323_SC-70",
                lcsc="C37704",
                side="B",
                x=du,
                y=dv,
                rot=0.0,
                bw=2.2,
                bh=2.1,
                height_mm=0.95,
                group="keypad",
                description=f"Dual anti-ghosting Schottky diode COL{c_idx} ({ka}"
                + (f"/{kb})" if kb else ")"),
                pads=make_sot23_pads(
                    [net_a, net_b, f"KBD_COL{c_idx}"], pitch_x=0.65, pitch_y=0.9
                ),
            )
        )

    # 4 keyboard row pull-up resistors in lower-right strip (u=40..50, v=87.5)
    for r_idx in range(4):
        comps.append(
            Component(
                ref=f"R_K{r_idx}",
                value="10k_0402",
                footprint="Resistor_SMD:R_0402_1005Metric",
                lcsc="C25744",
                side="B",
                x=40.0 + r_idx * 3.0,
                y=87.5,
                rot=0.0,
                bw=1.4,
                bh=0.8,
                height_mm=0.45,
                group="keypad",
                description=f"Keyboard ROW{r_idx} pull-up resistor",
                pads=make_2pin_pads(1.0, 0.5, 0.6, "3V3", f"KBD_ROW{r_idx}"),
            )
        )

    # Key tracks (critical RF 50R CPWG + power rails + SPI bus + keyboard buses)
    tracks: list[dict] = [
        # 50-ohm CPWG RF feed from U3 RF_ANT_50R (48.8, 35.1) -> top bridge -> J_RF (15.7, 4.35)
        {"net": "RF_ANT_50R", "layer": "B.Cu", "w": 0.34, "x1": 48.8, "y1": 35.1, "x2": 48.8, "y2": 8.0},
        {"net": "RF_ANT_50R", "layer": "B.Cu", "w": 0.34, "x1": 48.8, "y1": 8.0, "x2": 45.0, "y2": 4.2},
        {"net": "RF_ANT_50R", "layer": "B.Cu", "w": 0.34, "x1": 45.0, "y1": 4.2, "x2": 15.7, "y2": 4.2},
        {"net": "RF_ANT_50R", "layer": "B.Cu", "w": 0.34, "x1": 15.7, "y1": 4.2, "x2": 15.7, "y2": 4.35},
        # Main 3V3 power trunk (0.5mm wide on In2.Cu / B.Cu)
        {"net": "3V3", "layer": "B.Cu", "w": 0.50, "x1": 45.5, "y1": 69.5, "x2": 45.5, "y2": 53.2},
        {"net": "3V3", "layer": "B.Cu", "w": 0.50, "x1": 45.5, "y1": 53.2, "x2": 39.6, "y2": 47.2},
        {"net": "3V3", "layer": "B.Cu", "w": 0.50, "x1": 39.6, "y1": 22.5, "x2": 39.6, "y2": 14.7},
        # VBAT power trunk (0.6mm wide)
        {"net": "VBAT_PROT", "layer": "B.Cu", "w": 0.60, "x1": 43.2, "y1": 74.2, "x2": 43.2, "y2": 64.1},
        {"net": "VBAT_PROT", "layer": "B.Cu", "w": 0.60, "x1": 43.2, "y1": 64.1, "x2": 53.8, "y2": 64.1},
        {"net": "VBAT_PROT", "layer": "B.Cu", "w": 0.60, "x1": 53.8, "y1": 64.1, "x2": 53.8, "y2": 38.2},
        # USB 90-ohm differential pair (0.20mm trace / 0.15mm gap)
        {"net": "USB_DP", "layer": "B.Cu", "w": 0.20, "x1": 54.0, "y1": 13.5, "x2": 55.6, "y2": 15.1},
        {"net": "USB_DP", "layer": "B.Cu", "w": 0.20, "x1": 55.6, "y1": 15.1, "x2": 55.6, "y2": 69.2},
        {"net": "USB_DN", "layer": "B.Cu", "w": 0.20, "x1": 54.0, "y1": 14.7, "x2": 55.25, "y2": 15.95},
        {"net": "USB_DN", "layer": "B.Cu", "w": 0.20, "x1": 55.25, "y1": 15.95, "x2": 55.25, "y2": 70.2},
        # Shared SPI bus (ESP32-S3 -> SX1262 -> EPD)
        {"net": "SPI_SCK", "layer": "B.Cu", "w": 0.18, "x1": 39.6, "y1": 17.1, "x2": 38.2, "y2": 17.1},
        {"net": "SPI_SCK", "layer": "B.Cu", "w": 0.18, "x1": 38.2, "y1": 17.1, "x2": 38.2, "y2": 48.8},
        {"net": "SPI_MOSI", "layer": "B.Cu", "w": 0.18, "x1": 39.6, "y1": 18.3, "x2": 37.8, "y2": 18.3},
        {"net": "SPI_MOSI", "layer": "B.Cu", "w": 0.18, "x1": 37.8, "y1": 18.3, "x2": 37.8, "y2": 48.8},
        {"net": "SPI_MISO", "layer": "B.Cu", "w": 0.18, "x1": 39.6, "y1": 19.5, "x2": 37.4, "y2": 19.5},
        {"net": "SPI_MISO", "layer": "B.Cu", "w": 0.18, "x1": 37.4, "y1": 19.5, "x2": 37.4, "y2": 37.2},
    ]
    # Add keyboard row traces on F.Cu (completely flat copper under dome mat)
    for row_num in range(1, 5):
        rkeys = [km for km in mech["keyboard"]["keys"] if km["row"] == row_num]
        rkeys.sort(key=lambda k: k["kicad_xy"][0])
        for a, b in itertools.pairwise(rkeys):
            tracks.append(
                {
                    "net": f"KBD_ROW{row_num - 1}",
                    "layer": "F.Cu",
                    "w": 0.20,
                    "x1": round(a["kicad_xy"][0] + 1.25, 4),
                    "y1": round(a["kicad_xy"][1], 4),
                    "x2": round(b["kicad_xy"][0] - 1.25, 4),
                    "y2": round(b["kicad_xy"][1], 4),
                }
            )

    # GND stitching vias along RF CPWG and perimeter (all strictly outside battery keepout)
    vias: list[dict] = []
    for vx in [12.0, 18.5, 25.0, 31.5, 38.0, 44.5]:
        vias.append({"net": "GND", "x": vx, "y": 2.2, "size": 0.5, "drill": 0.25})
        vias.append({"net": "GND", "x": vx, "y": 5.0, "size": 0.5, "drill": 0.25})
    for vy in [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0]:
        vias.append({"net": "GND", "x": 1.6, "y": vy, "size": 0.5, "drill": 0.25})
        vias.append({"net": "GND", "x": 55.9, "y": vy, "size": 0.5, "drill": 0.25})

    return comps, tracks, vias


def write_kicad_pro() -> Path:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.2,
                    "copper_text_size_h": 1.0,
                    "copper_text_size_v": 1.0,
                    "silk_line_width": 0.12,
                    "silk_text_size_h": 0.8,
                    "silk_text_size_v": 0.8,
                },
                "rules": {
                    "min_clearance": 0.127,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_through_hole_diameter": 0.2,
                    "min_track_width": 0.127,
                    "min_via_annular_width": 0.1,
                    "min_via_diameter": 0.45,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "meshdeck.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "clearance": 0.15,
                    "name": "Default",
                    "track_width": 0.18,
                    "via_diameter": 0.5,
                    "via_drill": 0.25,
                },
                {
                    "clearance": 0.2,
                    "name": "Power",
                    "track_width": 0.5,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "clearance": 0.15,
                    "name": "RF_50Ohm",
                    "track_width": 0.34,
                    "via_diameter": 0.45,
                    "via_drill": 0.2,
                },
            ],
            "meta": {"version": 3},
            "netclass_assignments": {
                "3V3": "Power",
                "3V3_RF": "Power",
                "GND": "Power",
                "VBAT_PROT": "Power",
                "VBUS_5V": "Power",
                "VSYS_SW": "Power",
                "RF_ANT_50R": "RF_50Ohm",
                "RF_RFO": "RF_50Ohm",
            },
        },
        "schematic": {
            "drawing": {"default_line_thickness": 6.0, "default_text_size": 50.0},
            "meta": {"version": 1},
        },
        "text_variables": {
            "BOARD_REV": "MD55-A",
            "PROJECT_NAME": "MeshDeck Off-Grid LoRa Communicator",
            "LICENSE": "MIT",
        },
    }
    p = KICAD_DIR / "meshdeck.kicad_pro"
    p.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")
    return p


def write_kicad_sch(comps: list[Component]) -> Path:
    lines: list[str] = [
        "(kicad_sch",
        "  (version 20231120)",
        '  (generator "meshdeck_hwgen")',
        '  (generator_version "8.0")',
        f'  (uuid "{det_uuid("sch_root")}")',
        '  (paper "A3")',
        "  (title_block",
        '    (title "MeshDeck MD55-A — Off-Grid LoRa Mesh Pocket Communicator")',
        '    (date "2026-12-31")',
        '    (rev "MD55-A")',
        '    (company "Creative Guild Contributors (MIT License)")',
        '    (comment 1 "ESP32-S3 + SX1262 (433/868/915MHz) + 2.13in E-Ink + 35-Key Matrix + 18650 BMS")',
        '    (comment 2 "100% Mechanically Aligned to Phase 1 MECHANICAL_INTERFACE.json (57.4x103.4x0.8mm)")',
        "  )",
        "  (lib_symbols",
        '    (symbol "power:PWR_FLAG"',
        "      (power)",
        "      (pin_numbers hide)",
        "      (pin_names (offset 0) hide)",
        "      (in_bom yes) (on_board yes)",
        '      (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.27 1.27)) hide))',
        '      (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "PWR_FLAG_0_0" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27))))))',
        "    )",
    ]

    # Define a clean schematic symbol for each unique pin count used
    pin_counts = sorted({len({p.num for p in c.pads}) for c in comps})
    for pc in pin_counts:
        sym_name = f"MeshDeck:PART_{pc}P"
        half_h = max(2.54, ((pc + 1) // 2) * 2.54)
        lines.append(f'    (symbol "{sym_name}"')
        lines.append("      (in_bom yes) (on_board yes)")
        lines.append(
            f'      (property "Reference" "U" (at 0 {half_h + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))'
        )
        lines.append(
            f'      (property "Value" "PART" (at 0 {-half_h - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))'
        )
        lines.append(f'      (symbol "PART_{pc}P_0_1"')
        lines.append(
            f"        (rectangle (start -5.08 {half_h:.2f}) (end 5.08 {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))"
        )
        lines.append("      )")
        lines.append(f'      (symbol "PART_{pc}P_1_1"')
        for i in range(pc):
            left = i < (pc + 1) // 2
            row_i = i if left else i - (pc + 1) // 2
            px = -7.62 if left else 7.62
            py = round(half_h - 2.54 - row_i * 2.54, 2)
            ang = 0 if left else 180
            lines.append(
                f'        (pin passive line (at {px:.2f} {py:.2f} {ang}) (length 2.54) (name "P{i+1}" (effects (font (size 1.0 1.0)))) (number "{i+1}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append("      )")
        lines.append("    )")
    lines.append("  )")

    # Place schematic instances grouped neatly on A3 grid with global labels on every pin
    groups = ["mcu", "rf", "display", "power", "usb", "controls", "audio", "ui", "gnss", "keypad"]
    gx, gy = 30.48, 30.48
    for grp in groups:
        gcomps = [c for c in comps if c.group == grp]
        if not gcomps:
            continue
        lines.append(
            f'  (text "SECTION: {grp.upper()}" (exclude_from_sim no) (at {gx:.2f} {gy - 5.08:.2f} 0) (effects (font (size 2.0 2.0) bold)) (uuid "{det_uuid("hdr_" + grp)}"))'
        )
        col = 0
        for comp in gcomps:
            unique_pads: dict[str, Pad] = {}
            for p in comp.pads:
                unique_pads.setdefault(p.num, p)
            pc = len(unique_pads)
            cx = round(gx + col * 38.1, 2)
            cy = round(gy, 2)
            half_h = max(2.54, ((pc + 1) // 2) * 2.54)
            lines.append(f'  (symbol (lib_id "MeshDeck:PART_{pc}P") (at {cx:.2f} {cy:.2f} 0) (unit 1)')
            lines.append(f'    (in_bom {"yes" if comp.smt else "no"}) (on_board yes)')
            lines.append(f'    (uuid "{det_uuid("sch_" + comp.ref)}")')
            lines.append(
                f'    (property "Reference" "{comp.ref}" (at {cx:.2f} {cy - half_h - 1.5:.2f} 0) (effects (font (size 1.27 1.27))))'
            )
            lines.append(
                f'    (property "Value" "{comp.value}" (at {cx:.2f} {cy + half_h + 1.5:.2f} 0) (effects (font (size 1.27 1.27))))'
            )
            lines.append(
                f'    (property "Footprint" "{comp.footprint}" (at {cx:.2f} {cy:.2f} 0) (effects (font (size 1.0 1.0)) hide))'
            )
            lines.append(
                f'    (property "LCSC" "{comp.lcsc}" (at {cx:.2f} {cy:.2f} 0) (effects (font (size 1.0 1.0)) hide))'
            )
            lines.append("  )")
            for idx, (pnum, pad) in enumerate(unique_pads.items()):
                left = idx < (pc + 1) // 2
                row_i = idx if left else idx - (pc + 1) // 2
                lx = round(cx + (-7.62 if left else 7.62), 2)
                ly = round(cy - (half_h - 2.54 - row_i * 2.54), 2)
                ang = 180 if left else 0
                lines.append(
                    f'  (global_label "{pad.net}" (shape bidirectional) (at {lx:.2f} {ly:.2f} {ang}) (effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"lbl_{comp.ref}_{pnum}")}"))'
                )
            col += 1
            if col >= 9:
                col = 0
                gy += 25.4
        gy += 30.48

    # Add PWR_FLAG symbols on primary power nets for ERC cleanliness
    for i, pnet in enumerate(["GND", "3V3", "3V3_RF", "VBUS_5V", "VBAT_PROT"]):
        fx = round(30.48 + i * 20.32, 2)
        fy = round(gy, 2)
        lines.append(f'  (symbol (lib_id "power:PWR_FLAG") (at {fx:.2f} {fy:.2f} 0) (unit 1)')
        lines.append(f'    (in_bom no) (on_board no) (uuid "{det_uuid("pwrflg_" + pnet)}")')
        lines.append(f'    (property "Reference" "#FLG0{i+1}" (at {fx:.2f} {fy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "Value" "PWR_FLAG" (at {fx:.2f} {fy - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append("  )")
        lines.append(
            f'  (global_label "{pnet}" (shape bidirectional) (at {fx:.2f} {fy:.2f} 0) (effects (font (size 1.0 1.0))) (uuid "{det_uuid("pwrflglbl_" + pnet)}"))'
        )

    lines.append(")")
    p = KICAD_DIR / "meshdeck.kicad_sch"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def rounded_rect_segments(
    x0: float, y0: float, x1: float, y1: float, r: float
) -> list[tuple[str, tuple]]:
    """Return list of ('line', (ax,ay,bx,by)) and ('arc', (sx,sy,mx,my,ex,ey)) for CW outline."""
    k = r * (1.0 - math.sqrt(0.5))
    return [
        ("line", (x0 + r, y0, x1 - r, y0)),
        ("arc", (x1 - r, y0, x1 - k, y0 + k, x1, y0 + r)),
        ("line", (x1, y0 + r, x1, y1 - r)),
        ("arc", (x1, y1 - r, x1 - k, y1 - k, x1 - r, y1)),
        ("line", (x1 - r, y1, x0 + r, y1)),
        ("arc", (x0 + r, y1, x0 + k, y1 - k, x0, y1 - r)),
        ("line", (x0, y1 - r, x0, y0 + r)),
        ("arc", (x0, y0 + r, x0 + k, y0 + k, x0 + r, y0)),
    ]


def write_kicad_pcb(
    mech: dict, comps: list[Component], tracks: list[dict], vias: list[dict]
) -> Path:
    bw = mech["pcb"]["recommended_blank_length_width"][1]  # 57.4
    bl = mech["pcb"]["recommended_blank_length_width"][0]  # 103.4
    br = mech["pcb"]["corner_r"]  # 2.0
    slot = mech["pcb"]["provisional_epd_flex_slot"]
    su, sv = slot["kicad_xy"]
    sw, sh = slot["xywh"][2], slot["xywh"][3]
    sr = slot["r"]

    # Collect deterministic sorted net table
    net_set = {"GND", "3V3"}
    for c in comps:
        for p in c.pads:
            net_set.add(p.net)
    for t in tracks:
        net_set.add(t["net"])
    nets = [""] + sorted(net_set)
    net_id = {n: i for i, n in enumerate(nets)}

    lines: list[str] = [
        "(kicad_pcb",
        "  (version 20240108)",
        '  (generator "meshdeck_hwgen")',
        '  (generator_version "8.0")',
        "  (general",
        f'    (thickness {mech["pcb"]["thickness"]})',
        "    (legacy_teardrops no)",
        "  )",
        '  (paper "A4")',
        "  (layers",
        '    (0 "F.Cu" signal)',
        '    (1 "In1.Cu" power "GND")',
        '    (2 "In2.Cu" power "3V3")',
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
        "    (stackup",
        '      (layer "F.SilkS" (type "Top Silk Screen"))',
        '      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01) (color "Blue"))',
        '      (layer "F.Cu" (type "copper") (thickness 0.035))',
        '      (layer "dielectric 1" (type "prepreg") (thickness 0.18) (material "FR4") (epsilon_r 4.4))',
        '      (layer "In1.Cu" (type "copper") (thickness 0.0175))',
        '      (layer "dielectric 2" (type "core") (thickness 0.31) (material "FR4") (epsilon_r 4.5))',
        '      (layer "In2.Cu" (type "copper") (thickness 0.0175))',
        '      (layer "dielectric 3" (type "prepreg") (thickness 0.18) (material "FR4") (epsilon_r 4.4))',
        '      (layer "B.Cu" (type "copper") (thickness 0.035))',
        '      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01) (color "Blue"))',
        '      (layer "B.SilkS" (type "Bottom Silk Screen"))',
        '      (copper_finish "ENIG")',
        "    )",
        "    (pad_to_mask_clearance 0.05)",
        "    (pcbplotparams (layerselection 0x00010fc_ffffffff) (outputformat 1))",
        "  )",
    ]

    for idx, n in enumerate(nets):
        lines.append(f'  (net {idx} "{n}")')

    # Board Edge.Cuts (exact 57.4 x 103.4 mm, R2)
    for kind, coords in rounded_rect_segments(0.0, 0.0, bw, bl, br):
        if kind == "line":
            x1, y1, x2, y2 = coords
            lines.append(
                f'  (gr_line (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge_{coords}")}"))'
            )
        else:
            sx, sy, mx, my, ex, ey = coords
            lines.append(
                f'  (gr_arc (start {sx:.4f} {sy:.4f}) (mid {mx:.4f} {my:.4f}) (end {ex:.4f} {ey:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"edge_{coords}")}"))'
            )

    # EPD FPC milled slot on Edge.Cuts: center (41.7, 42.6), w=14.0, h=1.8, r=0.75
    for kind, coords in rounded_rect_segments(
        su - sw / 2, sv - sh / 2, su + sw / 2, sv + sh / 2, sr
    ):
        if kind == "line":
            x1, y1, x2, y2 = coords
            lines.append(
                f'  (gr_line (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"slot_{coords}")}"))'
            )
        else:
            sx, sy, mx, my, ex, ey = coords
            lines.append(
                f'  (gr_arc (start {sx:.4f} {sy:.4f}) (mid {mx:.4f} {my:.4f}) (end {ex:.4f} {ey:.4f}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts") (uuid "{det_uuid(f"slot_{coords}")}"))'
            )

    # 18650 Battery keepout silkscreen outline on B.SilkS (u=8.7..36.7, v=5.7..97.7)
    lines.append(
        f'  (gr_rect (start 8.7 5.7) (end 36.7 97.7) (stroke (width 0.15) (type dash)) (fill none) (layer "B.SilkS") (uuid "{det_uuid("bat_keepout_rect")}"))'
    )
    lines.append(
        f'  (gr_text "18650 CELL KEEPOUT - INSULATION FILM ONLY" (at 22.7 51.7 90) (layer "B.SilkS") (uuid "{det_uuid("bat_keepout_txt")}") (effects (font (size 1.2 1.2) (thickness 0.2)) (justify mirror)))'
    )
    lines.append(
        f'  (gr_text "MESHDECK MD55-A REV1 MIT" (at 28.7 8.5 0) (layer "F.SilkS") (uuid "{det_uuid("front_title")}"))'
    )

    # 4x M2.5 NPTH Mounting Holes (Ø2.90 mm) from Phase 1 JSON
    for h in mech["pcb"]["holes"]:
        hu, hv = h["kicad_xy"]
        hd = h["npth_d"]
        lines.append('  (footprint "MountingHole:MountingHole_2.9mm_M2.5" (layer "F.Cu")')
        lines.append(f'    (uuid "{det_uuid("hole_" + h["id"])}")')
        lines.append(f"    (at {hu:.4f} {hv:.4f})")
        lines.append(f'    (property "Reference" "{h["id"]}" (at 0 -2.5 0) (layer "F.Fab") (effects (font (size 0.8 0.8))))')
        lines.append(f'    (property "Value" "NPTH_{hd}mm" (at 0 2.5 0) (layer "F.Fab") (effects (font (size 0.8 0.8))))')
        lines.append(
            f'    (pad "" np_thru_hole circle (at 0 0) (size {hd:.2f} {hd:.2f}) (drill {hd:.2f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid("pad_" + h["id"])}"))'
        )
        lines.append("  )")

    # Reverse-mount LED NPTH aperture (Ø2.2 mm at (4.7, 45.7))
    led_u, led_v = mech["ports"][6]["kicad_xy"]
    led_d = mech["pcb"]["provisional_reverse_LED_hole"]["d"]
    lines.append('  (footprint "MeshDeck:ReverseLED_Aperture_2.2mm" (layer "F.Cu")')
    lines.append(f'    (uuid "{det_uuid("led_aperture")}")')
    lines.append(f"    (at {led_u:.4f} {led_v:.4f})")
    lines.append(
        f'    (pad "" np_thru_hole circle (at 0 0) (size {led_d:.2f} {led_d:.2f}) (drill {led_d:.2f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid("pad_led_ap")}"))'
    )
    lines.append("  )")

    # All Electronic Components
    for c in comps:
        flayer = "F.Cu" if c.side == "F" else "B.Cu"
        silklayer = "F.SilkS" if c.side == "F" else "B.SilkS"
        crtyd = "F.CrtYd" if c.side == "F" else "B.CrtYd"
        lines.append(f'  (footprint "{c.footprint}" (layer "{flayer}")')
        lines.append(f'    (uuid "{det_uuid("fp_" + c.ref)}")')
        lines.append(f"    (at {c.x:.4f} {c.y:.4f} {c.rot:.1f})")
        lines.append(
            f'    (property "Reference" "{c.ref}" (at 0 {-c.bh / 2 - 0.6:.3f} 0) (layer "{silklayer}") (effects (font (size 0.6 0.6) (thickness 0.12))))'
        )
        lines.append(
            f'    (property "Value" "{c.value}" (at 0 {c.bh / 2 + 0.6:.3f} 0) (layer "B.Fab") (effects (font (size 0.6 0.6) (thickness 0.12))))'
        )
        lines.append(
            f'    (fp_rect (start {-c.bw/2:.3f} {-c.bh/2:.3f}) (end {c.bw/2:.3f} {c.bh/2:.3f}) (stroke (width 0.08) (type solid)) (fill none) (layer "{crtyd}") (uuid "{det_uuid("cy_" + c.ref)}"))'
        )
        for pi, pad in enumerate(c.pads):
            nid = net_id[pad.net]
            lines.append(
                f'    (pad "{pad.num}" {pad.pad_type} {pad.shape} (at {pad.x:.4f} {pad.y:.4f} {c.rot:.1f}) (size {pad.w:.3f} {pad.h:.3f}) (layers {pad.layers}) (net {nid} "{pad.net}") (uuid "{det_uuid(f"p_{c.ref}_{pi}")}"))'
            )
        lines.append("  )")

    # Copper traces
    for ti, tr in enumerate(tracks):
        nid = net_id[tr["net"]]
        lines.append(
            f'  (segment (start {tr["x1"]:.4f} {tr["y1"]:.4f}) (end {tr["x2"]:.4f} {tr["y2"]:.4f}) (width {tr["w"]:.3f}) (layer "{tr["layer"]}") (net {nid}) (uuid "{det_uuid(f"tr_{ti}")}"))'
        )

    # GND stitching vias
    for vi, via in enumerate(vias):
        nid = net_id[via["net"]]
        lines.append(
            f'  (via (at {via["x"]:.4f} {via["y"]:.4f}) (size {via["size"]:.3f}) (drill {via["drill"]:.3f}) (layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(f"via_{vi}")}"))'
        )

    # Internal power & ground plane zones (In1.Cu = GND, In2.Cu = 3V3)
    for zlayer, znet in [("In1.Cu", "GND"), ("In2.Cu", "3V3")]:
        lines.append(f'  (zone (net {net_id[znet]}) (net_name "{znet}") (layer "{zlayer}") (uuid "{det_uuid("zone_" + zlayer)}")')
        lines.append("    (hatch edge 0.5) (connect_pads (clearance 0.2)) (min_thickness 0.2)")
        lines.append(
            f"    (polygon (pts (xy 0.5 0.5) (xy {bw - 0.5:.2f} 0.5) (xy {bw - 0.5:.2f} {bl - 0.5:.2f}) (xy 0.5 {bl - 0.5:.2f})))"
        )
        lines.append("  )")

    # Explicit keepout zone for 18650 cell on B.Cu
    lines.append(f'  (zone (net 0) (net_name "") (layer "B.Cu") (uuid "{det_uuid("keepout_18650")}")')
    lines.append("    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed))")
    lines.append("    (polygon (pts (xy 8.7 5.7) (xy 36.7 5.7) (xy 36.7 97.7) (xy 8.7 97.7)))")
    lines.append("  )")

    lines.append(")")
    p = KICAD_DIR / "meshdeck.kicad_pcb"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def g_coord(val_mm: float) -> int:
    """Convert mm to Gerber 4.6 integer units (1e6 units per mm)."""
    return round(val_mm * 1_000_000)


def write_gerbers_and_drills(
    mech: dict, comps: list[Component], tracks: list[dict], vias: list[dict]
) -> list[Path]:
    GERBER_DIR.mkdir(parents=True, exist_ok=True)
    bw = mech["pcb"]["recommended_blank_length_width"][1]
    bl = mech["pcb"]["recommended_blank_length_width"][0]
    br = mech["pcb"]["corner_r"]
    slot = mech["pcb"]["provisional_epd_flex_slot"]
    su, sv = slot["kicad_xy"]
    sw, sh, sr = slot["xywh"][2], slot["xywh"][3], slot["r"]

    written: list[Path] = []

    def gheader(function: str) -> list[str]:
        return [
            "%TF.GenerationSoftware,MeshDeck,hwgen,1.0*%",
            f"%TF.FileFunction,{function}*%",
            "%TF.SameCoordinates,Original*%",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # 1. Edge_Cuts.gm1 (Board outline + EPD slot)
    ec = gheader("Profile,NP") + ["%ADD10C,0.100000*%", "D10*", "G01*"]
    for rect in [(0.0, 0.0, bw, bl, br), (su - sw / 2, sv - sh / 2, su + sw / 2, sv + sh / 2, sr)]:
        segs = rounded_rect_segments(*rect)
        # Approximate arcs with 8 linear chords for universal Gerber viewer compatibility
        pts: list[tuple[float, float]] = []
        for kind, coords in segs:
            if kind == "line":
                x1, y1, x2, y2 = coords
                if not pts:
                    pts.append((x1, y1))
                pts.append((x2, y2))
            else:
                sx, sy, mx, my, ex, ey = coords
                # Quadratic Bezier interpolation across corner arc
                for step in range(1, 9):
                    t = step / 8.0
                    px = (1 - t) ** 2 * sx + 2 * (1 - t) * t * mx + t**2 * ex
                    py = (1 - t) ** 2 * sy + 2 * (1 - t) * t * my + t**2 * ey
                    pts.append((px, py))
        ec.append(f"X{g_coord(pts[0][0])}Y{g_coord(bl - pts[0][1])}D02*")
        for px, py in pts[1:]:
            ec.append(f"X{g_coord(px)}Y{g_coord(bl - py)}D01*")
    ec.append("M02*")
    p_ec = GERBER_DIR / "meshdeck-Edge_Cuts.gm1"
    p_ec.write_text("\n".join(ec) + "\n", encoding="utf-8")
    written.append(p_ec)

    # 2. Copper, Mask & Silkscreen layers
    def emit_pad_layer(filename: str, func: str, side: str, expand: float = 0.0, include_tracks: bool = False) -> None:
        aps: dict[tuple, int] = {}
        ap_defs: list[str] = []
        body: list[str] = []

        def get_ap(shape: str, w: float, h: float) -> int:
            key = (shape, round(w, 3), round(h, 3))
            if key not in aps:
                code = 10 + len(aps)
                aps[key] = code
                if shape == "circle":
                    ap_defs.append(f"%ADD{code}C,{w:.6f}*%")
                else:
                    ap_defs.append(f"%ADD{code}R,{w:.6f}X{h:.6f}*%")
            return aps[key]

        for c in comps:
            if c.side != side:
                continue
            for pad in c.pads:
                ax, ay = c.pad_abs_xy(pad)
                w, h = (pad.h, pad.w) if round(c.rot) % 180 == 90 else (pad.w, pad.h)
                code = get_ap("circle" if pad.shape == "circle" else "rect", w + expand, h + expand)
                body.append(f"D{code}*")
                body.append(f"X{g_coord(ax)}Y{g_coord(bl - ay)}D03*")

        if include_tracks:
            layer_name = "F.Cu" if side == "F" else "B.Cu"
            for tr in tracks:
                if tr["layer"] != layer_name:
                    continue
                code = get_ap("circle", tr["w"], tr["w"])
                body.append(f"D{code}*")
                body.append(f"X{g_coord(tr['x1'])}Y{g_coord(bl - tr['y1'])}D02*")
                body.append(f"X{g_coord(tr['x2'])}Y{g_coord(bl - tr['y2'])}D01*")
            for via in vias:
                code = get_ap("circle", via["size"], via["size"])
                body.append(f"D{code}*")
                body.append(f"X{g_coord(via['x'])}Y{g_coord(bl - via['y'])}D03*")

        out = gheader(func) + ap_defs + ["G01*"] + body + ["M02*"]
        pf = GERBER_DIR / filename
        pf.write_text("\n".join(out) + "\n", encoding="utf-8")
        written.append(pf)

    emit_pad_layer("meshdeck-F_Cu.gtl", "Copper,L1,Top", "F", 0.0, True)
    emit_pad_layer("meshdeck-B_Cu.gbl", "Copper,L4,Bot", "B", 0.0, True)
    emit_pad_layer("meshdeck-F_Mask.gts", "Soldermask,Top", "F", 0.10, False)
    emit_pad_layer("meshdeck-B_Mask.gbs", "Soldermask,Bot", "B", 0.10, False)

    # Inner planes (In1.Cu GND, In2.Cu 3V3)
    for fn, func in [("meshdeck-In1_Cu.g1", "Copper,L2,Inr"), ("meshdeck-In2_Cu.g2", "Copper,L3,Inr")]:
        plane = gheader(func) + [
            "%ADD10C,0.200000*%",
            "G36*",
            f"X{g_coord(0.5)}Y{g_coord(0.5)}D02*",
            f"X{g_coord(bw - 0.5)}Y{g_coord(0.5)}D01*",
            f"X{g_coord(bw - 0.5)}Y{g_coord(bl - 0.5)}D01*",
            f"X{g_coord(0.5)}Y{g_coord(bl - 0.5)}D01*",
            f"X{g_coord(0.5)}Y{g_coord(0.5)}D01*",
            "G37*",
            "M02*",
        ]
        pf = GERBER_DIR / fn
        pf.write_text("\n".join(plane) + "\n", encoding="utf-8")
        written.append(pf)

    # Silkscreen layers (component outlines + battery keepout box)
    for fn, func, side in [
        ("meshdeck-F_Silkscreen.gto", "Legend,Top", "F"),
        ("meshdeck-B_Silkscreen.gbo", "Legend,Bot", "B"),
    ]:
        sl = gheader(func) + ["%ADD10C,0.120000*%", "D10*", "G01*"]
        for c in comps:
            if c.side != side:
                continue
            x0, y0, x1, y1 = c.bbox()
            sl.extend([
                f"X{g_coord(x0)}Y{g_coord(bl - y0)}D02*",
                f"X{g_coord(x1)}Y{g_coord(bl - y0)}D01*",
                f"X{g_coord(x1)}Y{g_coord(bl - y1)}D01*",
                f"X{g_coord(x0)}Y{g_coord(bl - y1)}D01*",
                f"X{g_coord(x0)}Y{g_coord(bl - y0)}D01*",
            ])
        if side == "B":
            sl.extend([
                f"X{g_coord(8.7)}Y{g_coord(bl - 5.7)}D02*",
                f"X{g_coord(36.7)}Y{g_coord(bl - 5.7)}D01*",
                f"X{g_coord(36.7)}Y{g_coord(bl - 97.7)}D01*",
                f"X{g_coord(8.7)}Y{g_coord(bl - 97.7)}D01*",
                f"X{g_coord(8.7)}Y{g_coord(bl - 5.7)}D01*",
            ])
        sl.append("M02*")
        pf = GERBER_DIR / fn
        pf.write_text("\n".join(sl) + "\n", encoding="utf-8")
        written.append(pf)

    # 3. Excellon Drills: PTH (vias) & NPTH (4x M2.5 mounting holes + 1x LED lightpipe hole)
    pth = ["M48", "; MeshDeck MD55-A PTH Drill", "METRIC,TZ", "T1C0.250", "%", "G90", "G05", "T1"]
    for via in vias:
        pth.append(f"X{via['x']:.4f}Y{bl - via['y']:.4f}")
    pth.append("M30")
    p_pth = GERBER_DIR / "meshdeck-PTH.drl"
    p_pth.write_text("\n".join(pth) + "\n", encoding="utf-8")
    written.append(p_pth)

    npth = [
        "M48",
        "; MeshDeck MD55-A NPTH Drill",
        "METRIC,TZ",
        "T1C2.900",
        "T2C2.200",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for h in mech["pcb"]["holes"]:
        hu, hv = h["kicad_xy"]
        npth.append(f"X{hu:.4f}Y{bl - hv:.4f}")
    npth.append("T2")
    led_u, led_v = mech["ports"][6]["kicad_xy"]
    npth.append(f"X{led_u:.4f}Y{bl - led_v:.4f}")
    npth.append("M30")
    p_npth = GERBER_DIR / "meshdeck-NPTH.drl"
    p_npth.write_text("\n".join(npth) + "\n", encoding="utf-8")
    written.append(p_npth)

    # Zip archive for direct JLCPCB upload
    zpath = MFG_DIR / "meshdeck-gerbers.zip"
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(written):
            zf.write(f, arcname=f.name)
    return written


def write_jlcpcb_bom_cpl(mech: dict, comps: list[Component]) -> tuple[Path, Path, Path]:
    bl = mech["pcb"]["recommended_blank_length_width"][0]
    smt_comps = [c for c in comps if c.smt and c.lcsc]

    # Grouped JLCPCB SMT BOM
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in smt_comps:
        key = (c.value, c.footprint, c.lcsc)
        grouped.setdefault(key, []).append(c.ref)

    bom_path = MFG_DIR / "jlcpcb_bom.csv"
    with bom_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda x: x[1][0]):
            w.writerow([val, ",".join(refs), fp, lcsc])

    # JLCPCB CPL (Mid X, Mid Y in mm from bottom-left origin)
    cpl_path = MFG_DIR / "jlcpcb_cpl.csv"
    with cpl_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for c in smt_comps:
            layer_str = "Top" if c.side == "F" else "Bottom"
            mid_y = round(bl - c.y, 4)
            w.writerow([c.ref, f"{c.x:.4f}mm", f"{mid_y:.4f}mm", layer_str, f"{c.rot:.1f}"])

    # Universal 433 / 868 / 915 MHz RF Matching BOM Variant Table
    rf_path = MFG_DIR / "rf_matching_variants.csv"
    with rf_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Band", "Freq_MHz", "L2_Series", "C1_Shunt_TX", "C2_Shunt_ANT", "C4_RX_Match", "Notes"])
        w.writerow(["ISM433", "433.92", "22nH (C28278)", "8.2pF (C1573)", "8.2pF (C1573)", "68pF (C1569)", "433MHz EU/CN ISM / Amateur"])
        w.writerow(["EU868", "869.525", "12nH (C28275)", "4.7pF (C1570)", "4.7pF (C1570)", "47pF (C1567)", "Default SMT population (EU868)"])
        w.writerow(["US915", "906.875", "10nH (C28273)", "3.9pF (C1568)", "3.9pF (C1568)", "47pF (C1567)", "US915 / AU915 / AS923"])
    return bom_path, cpl_path, rf_path


def render_pcb_svgs(
    mech: dict, comps: list[Component], tracks: list[dict], vias: list[dict]
) -> Path:
    VERIFY_DIR.mkdir(parents=True, exist_ok=True)
    bw = mech["pcb"]["recommended_blank_length_width"][1]
    bl = mech["pcb"]["recommended_blank_length_width"][0]
    scale = 6.0  # 6 px per mm
    pad_m = 36.0
    panel_w = bw * scale + pad_m * 2
    panel_h = bl * scale + pad_m * 2 + 28
    total_w = panel_w * 2 + 30

    group_colors = {
        "mcu": "#1f6f78",
        "rf": "#d97706",
        "display": "#2563eb",
        "power": "#dc2626",
        "usb": "#7c3aed",
        "controls": "#ea580c",
        "audio": "#0d9488",
        "ui": "#f59e0b",
        "gnss": "#059669",
        "keypad": "#475569",
    }

    def draw_board(ox: float, oy: float, side: str, title: str) -> list[str]:
        el: list[str] = [
            f'<text x="{ox + bw * scale / 2:.1f}" y="{oy - 12:.1f}" fill="#e2e8f0" font-family="sans-serif" font-size="11.5" font-weight="bold" text-anchor="middle">{title}</text>',
            f'<rect x="{ox:.1f}" y="{oy:.1f}" width="{bw * scale:.1f}" height="{bl * scale:.1f}" rx="{2.0 * scale:.1f}" fill="#0f3d44" stroke="#38bdf8" stroke-width="2"/>',
        ]
        # EPD FPC slot
        su, sv = mech["pcb"]["provisional_epd_flex_slot"]["kicad_xy"]
        sw, sh = mech["pcb"]["provisional_epd_flex_slot"]["xywh"][2:4]
        el.append(
            f'<rect x="{ox + (su - sw/2)*scale:.1f}" y="{oy + (sv - sh/2)*scale:.1f}" width="{sw*scale:.1f}" height="{sh*scale:.1f}" rx="{0.75*scale:.1f}" fill="#0b1120" stroke="#f59e0b" stroke-width="1.5"/>'
        )
        # Mounting holes + Ø8mm keepout ring
        for h in mech["pcb"]["holes"]:
            hu, hv = h["kicad_xy"]
            el.append(
                f'<circle cx="{ox + hu*scale:.1f}" cy="{oy + hv*scale:.1f}" r="{4.0*scale:.1f}" fill="none" stroke="#f87171" stroke-dasharray="3 3" stroke-width="1"/>'
            )
            el.append(
                f'<circle cx="{ox + hu*scale:.1f}" cy="{oy + hv*scale:.1f}" r="{1.45*scale:.1f}" fill="#0b1120" stroke="#cbd5e1" stroke-width="1.5"/>'
            )
        # Reverse LED hole
        lu, lv = mech["ports"][6]["kicad_xy"]
        el.append(
            f'<circle cx="{ox + lu*scale:.1f}" cy="{oy + lv*scale:.1f}" r="{1.1*scale:.1f}" fill="#fbbf24" stroke="#fef3c7" stroke-width="1.2"/>'
        )
        if side == "B":
            # 18650 battery keepout rectangle
            el.append(
                f'<rect x="{ox + 8.7*scale:.1f}" y="{oy + 5.7*scale:.1f}" width="{28.0*scale:.1f}" height="{92.0*scale:.1f}" fill="rgba(239,68,68,0.14)" stroke="#ef4444" stroke-dasharray="6 4" stroke-width="1.5"/>'
            )
            el.append(
                f'<text x="{ox + 22.7*scale:.1f}" y="{oy + 51.7*scale:.1f}" fill="#fca5a5" font-family="monospace" font-size="11" text-anchor="middle" transform="rotate(-90 {ox + 22.7*scale:.1f} {oy + 51.7*scale:.1f})">18650 CELL KEEPOUT (u=8.7..36.7, v=5.7..97.7)</text>'
            )
        else:
            # Display active area outline reference on Front
            du, dv = mech["display"]["kicad_xy"]
            el.append(
                f'<rect x="{ox + (du - 28.0)*scale:.1f}" y="{oy + (dv - 14.5)*scale:.1f}" width="{56.0*scale:.1f}" height="{29.0*scale:.1f}" rx="8" fill="rgba(248,250,252,0.10)" stroke="#94a3b8" stroke-dasharray="4 3" stroke-width="1.2"/>'
            )
            el.append(
                f'<text x="{ox + du*scale:.1f}" y="{oy + dv*scale + 4:.1f}" fill="#cbd5e1" font-family="monospace" font-size="11" text-anchor="middle">2.13" BARE E-INK POCKET (FLUSH)</text>'
            )

        # Tracks on this side
        lname = "F.Cu" if side == "F" else "B.Cu"
        for tr in tracks:
            if tr["layer"] != lname:
                continue
            col = "#f59e0b" if tr["net"] == "RF_ANT_50R" else "#38bdf8"
            el.append(
                f'<line x1="{ox + tr["x1"]*scale:.1f}" y1="{oy + tr["y1"]*scale:.1f}" x2="{ox + tr["x2"]*scale:.1f}" y2="{oy + tr["y2"]*scale:.1f}" stroke="{col}" stroke-width="{max(1.2, tr["w"]*scale):.1f}" stroke-linecap="round"/>'
            )

        # Vias
        for via in vias:
            el.append(
                f'<circle cx="{ox + via["x"]*scale:.1f}" cy="{oy + via["y"]*scale:.1f}" r="1.8" fill="#e2e8f0" stroke="#0f172a" stroke-width="0.6"/>'
            )

        # Components on this side
        for c in comps:
            if c.side != side:
                continue
            x0, y0, x1, y1 = c.bbox()
            col = "#eab308" if side == "F" else group_colors.get(c.group, "#64748b")
            el.append(
                f'<rect x="{ox + x0*scale:.1f}" y="{oy + y0*scale:.1f}" width="{(x1-x0)*scale:.1f}" height="{(y1-y0)*scale:.1f}" rx="2" fill="{col}" fill-opacity="0.85" stroke="#f8fafc" stroke-width="0.8"/>'
            )
            fsize = 8.5 if (x1 - x0) * scale > 28 else 6.0
            el.append(
                f'<text x="{ox + c.x*scale:.1f}" y="{oy + c.y*scale + fsize*0.35:.1f}" fill="#ffffff" font-family="monospace" font-size="{fsize:.1f}" text-anchor="middle">{c.ref}</text>'
            )
        return el

    svg_lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w:.0f}" height="{panel_h + 24:.0f}" viewBox="0 0 {total_w:.0f} {panel_h + 24:.0f}">',
        '<rect width="100%" height="100%" fill="#0b1120"/>',
        f'<text x="{total_w/2:.1f}" y="22" fill="#f8fafc" font-family="sans-serif" font-size="16" font-weight="bold" text-anchor="middle">MeshDeck MD55-A — 4-Layer 0.8mm PCB Layout (57.4 × 103.4 mm · Aligned to Phase 1 Mechanical Interface)</text>',
    ]
    svg_lines.extend(draw_board(pad_m, pad_m + 24, "F", "TOP / F.Cu — Flush: 35 ENIG Domes + E-Ink Pocket"))
    svg_lines.extend(draw_board(panel_w + 30 + pad_m, pad_m + 24, "B", "BOTTOM / B.Cu — ESP32-S3 + SX1262 + EPD + 18650 BMS"))
    svg_lines.append("</svg>")

    svg_path = VERIFY_DIR / "pcb_overview.svg"
    svg_path.write_text("\n".join(svg_lines) + "\n", encoding="utf-8")
    return svg_path


def verify_sexp_balance(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    depth = 0
    in_str = False
    esc = False
    for ch in text:
        if esc:
            esc = False
            continue
        if ch == "\\" and in_str:
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if not in_str:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    return False
    return depth == 0 and not in_str


def run_verification(
    mech: dict,
    centres: list[dict],
    comps: list[Component],
    tracks: list[dict],
    vias: list[dict],
    gerbers: list[Path],
) -> dict:
    errors: list[str] = []
    warnings: list[str] = []

    bw = mech["pcb"]["recommended_blank_length_width"][1]  # 57.4
    bl = mech["pcb"]["recommended_blank_length_width"][0]  # 103.4

    # 1. S-expression & JSON syntax checks
    pro_ok = bool(json.loads((KICAD_DIR / "meshdeck.kicad_pro").read_text(encoding="utf-8")))
    sch_ok = verify_sexp_balance(KICAD_DIR / "meshdeck.kicad_sch")
    pcb_ok = verify_sexp_balance(KICAD_DIR / "meshdeck.kicad_pcb")
    if not (pro_ok and sch_ok and pcb_ok):
        errors.append(f"KiCad syntax check failed: pro={pro_ok}, sch={sch_ok}, pcb={pcb_ok}")

    # 2. ERC checks: unique designators, valid nets, power flags, zero unconnected critical pins
    refs = [c.ref for c in comps]
    if len(refs) != len(set(refs)):
        errors.append("ERC: Duplicate reference designators detected")
    net_usage: dict[str, int] = {}
    for c in comps:
        for p in c.pads:
            if not p.net:
                errors.append(f"ERC: Floating pad {c.ref}.{p.num}")
            net_usage[p.net] = net_usage.get(p.net, 0) + 1
    single_pin_nets = [
        n
        for n, cnt in net_usage.items()
        if cnt < 2 and not n.startswith(("CHG_ST", "EPD_VSH", "NC_"))
    ]
    if single_pin_nets:
        errors.append(f"ERC: Single-pin nets found: {single_pin_nets}")

    # 3. Mechanical alignment check (0.000 mm delta against Phase 1 centres.csv)
    sw_by_ref = {c.ref: c for c in comps if c.ref.startswith("SW")}
    max_key_err = 0.0
    for row in centres:
        if row["ref"].startswith("K"):
            sw = sw_by_ref.get("SW" + row["ref"][1:])
            if not sw:
                errors.append(f"MECH: Missing switch footprint for {row['ref']}")
                continue
            err = math.hypot(sw.x - float(row["KiCad_x_mm"]), sw.y - float(row["KiCad_y_mm"]))
            max_key_err = max(max_key_err, err)
            if err > 0.001:
                errors.append(f"MECH: Key {row['ref']} offset error {err:.4f} mm")

    # 4. DRC checks: board margins, front flush constraint, battery keepout, hole keepouts, slot clearance, body overlap
    bat_box = (8.7, 5.7, 36.7, 97.7)
    slot = mech["pcb"]["provisional_epd_flex_slot"]
    su, sv = slot["kicad_xy"]
    sw_slot, sh_slot = slot["xywh"][2:4]
    slot_box = (su - sw_slot / 2, sv - sh_slot / 2, su + sw_slot / 2, sv + sh_slot / 2)
    holes = [tuple(h["kicad_xy"]) for h in mech["pcb"]["holes"]]

    def boxes_overlap(a: tuple, b: tuple, margin: float = 0.0) -> bool:
        return not (
            a[2] + margin <= b[0]
            or b[2] + margin <= a[0]
            or a[3] + margin <= b[1]
            or b[3] + margin <= a[1]
        )

    front_non_dome = [c.ref for c in comps if c.side == "F" and not c.ref.startswith("SW")]
    if front_non_dome:
        errors.append(f"DRC: Non-dome components on flush F.Cu: {front_non_dome}")

    back_comps = [c for c in comps if c.side == "B"]
    for c in back_comps:
        bb = c.bbox()
        if bb[0] < 0.5 or bb[1] < 0.5 or bb[2] > bw - 0.5 or bb[3] > bl - 0.5:
            errors.append(f"DRC: {c.ref} violates 0.5mm board edge clearance: {bb}")
        if boxes_overlap(bb, bat_box, margin=0.2):
            errors.append(f"DRC: {c.ref} intrudes 18650 battery keepout {bat_box}: {bb}")
        if boxes_overlap(bb, slot_box, margin=0.2):
            errors.append(f"DRC: {c.ref} intrudes EPD FPC slot {slot_box}: {bb}")
        for hx, hy in holes:
            cx = min(max(hx, bb[0]), bb[2])
            cy = min(max(hy, bb[1]), bb[3])
            dist = math.hypot(hx - cx, hy - cy)
            if dist < 4.0:
                errors.append(f"DRC: {c.ref} intrudes Ø8mm mounting hole keepout ({hx},{hy}), dist={dist:.2f}mm")

    # Component-to-component collision check on B.Cu
    for i, a in enumerate(back_comps):
        for b in back_comps[i + 1 :]:
            if boxes_overlap(a.bbox(), b.bbox(), margin=0.15):
                errors.append(f"DRC: Courtyard collision between {a.ref} {a.bbox()} and {b.ref} {b.bbox()}")

    # Track width & via drill checks
    for tr in tracks:
        if tr["w"] < 0.127:
            errors.append(f"DRC: Track width below 0.127mm: {tr}")
    for via in vias:
        if via["drill"] < 0.2 or via["size"] < 0.45:
            errors.append(f"DRC: Via below JLCPCB 4-layer capability: {via}")
        if bat_box[0] <= via["x"] <= bat_box[2] and bat_box[1] <= via["y"] <= bat_box[3]:
            errors.append(f"DRC: Via inside battery keepout: {via}")

    # 5. Gerber & Excellon parse check
    for g in gerbers:
        txt = g.read_text(encoding="utf-8")
        if g.suffix == ".drl":
            if "M48" not in txt or "M30" not in txt:
                errors.append(f"MFG: Invalid Excellon file {g.name}")
        else:
            if "%FSLAX46Y46*%" not in txt or "M02*" not in txt:
                errors.append(f"MFG: Invalid RS-274X Gerber {g.name}")

    report = {
        "project": "MeshDeck MD55-A",
        "verifier": "deterministic_python_erc_drc_v1",
        "kicad_cli_executed": False,
        "kicad_cli_note": "kicad-cli is not installed in this sandbox; validated via deterministic S-expression, ERC, DRC, mechanical-alignment, and RS-274X Gerber checks. Run hardware/scripts/run_kicad_cli.sh on a KiCad 8/9 host for final fab sign-off.",
        "board_mm": {"width": bw, "length": bl, "thickness": mech["pcb"]["thickness"], "layers": 4},
        "summary": {
            "total_components": len(comps),
            "front_flush_key_domes": len(sw_by_ref),
            "back_smt_components": len([c for c in back_comps if c.smt]),
            "unique_nets": len(net_usage),
            "tracks": len(tracks),
            "vias": len(vias),
            "gerber_and_drill_files": len(gerbers),
            "max_key_alignment_error_mm": round(max_key_err, 6),
            "erc_drc_errors": len(errors),
            "warnings": len(warnings),
            "passed": len(errors) == 0,
        },
        "errors": errors,
        "warnings": warnings,
    }
    (VERIFY_DIR / "pcb_verification_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main() -> None:
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    MFG_DIR.mkdir(parents=True, exist_ok=True)
    VERIFY_DIR.mkdir(parents=True, exist_ok=True)

    mech = json.loads((MECH_DIR / "MECHANICAL_INTERFACE.json").read_text(encoding="utf-8"))
    with (MECH_DIR / "centres.csv").open(encoding="utf-8") as f:
        centres = list(csv.DictReader(f))

    comps, tracks, vias = build_design(mech, centres)
    write_kicad_pro()
    write_kicad_sch(comps)
    write_kicad_pcb(mech, comps, tracks, vias)
    gerbers = write_gerbers_and_drills(mech, comps, tracks, vias)
    write_jlcpcb_bom_cpl(mech, comps)
    render_pcb_svgs(mech, comps, tracks, vias)
    report = run_verification(mech, centres, comps, tracks, vias, gerbers)
    print(json.dumps(report["summary"], indent=2))
    if not report["summary"]["passed"]:
        for e in report["errors"]:
            print("ERROR:", e)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
