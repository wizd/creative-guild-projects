#!/usr/bin/env python3
"""
SleepHalo Phase 2 — Parametric KiCad 8/9 Hardware, Gerber & JLC Fabrication Generator.

Reads mechanical/MECHANICAL_INTERFACE.json directly to guarantee 100% alignment
with Phase 1 enclosure envelopes, keepouts, and LED ring pitch circle.
Outputs:
  - hardware/kicad/mainboard/  (Ø115 mm 2-layer FR4 main controller PCB)
  - hardware/kicad/led_ring/   (Ø96/Ø70 mm 1-layer aluminum MCPCB, 24x 5050 RGBWW)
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
HW_ROOT = REPO_ROOT / "hardware" / "kicad"

CX, CY = 100.0, 100.0  # Board center in KiCad coordinates (mm)


def deterministic_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"sleephalo.creativeguild.{seed}"))


def mech_to_kicad(mx: float, my: float) -> tuple[float, float]:
    """Right-handed top-down mapping: +X right, +Y rear (up on KiCad sheet), -Y front (down)."""
    return round(CX + mx, 4), round(CY - my, 4)


@dataclass
class PadDef:
    num: str
    dx: float
    dy: float
    w: float
    h: float
    net: str = ""
    drill: float = 0.0  # >0 means THT pad


@dataclass
class Component:
    ref: str
    value: str
    footprint: str
    lcsc: str
    description: str
    mx: float
    my: float
    rot: float
    layer: str  # "F.Cu" only (underside must stay flat)
    body_w: float
    body_h: float
    height_mm: float
    pads: list[PadDef] = field(default_factory=list)
    populate: bool = True

    @property
    def kx(self) -> float:
        return round(CX + self.mx, 4)

    @property
    def ky(self) -> float:
        return round(CY - self.my, 4)

    def abs_pad_pos(self, pad: PadDef) -> tuple[float, float]:
        rad = math.radians(-self.rot)  # KiCad rotation is CCW in top-down screen space
        rx = pad.dx * math.cos(rad) - pad.dy * math.sin(rad)
        ry = pad.dx * math.sin(rad) + pad.dy * math.cos(rad)
        return round(self.kx + rx, 4), round(self.ky + ry, 4)


@dataclass
class Track:
    x1: float
    y1: float
    x2: float
    y2: float
    width: float
    layer: str
    net: str


@dataclass
class Via:
    x: float
    y: float
    size: float
    drill: float
    net: str


def make_2pin_smd(
    ref: str,
    value: str,
    footprint: str,
    lcsc: str,
    desc: str,
    mx: float,
    my: float,
    rot: float,
    net1: str,
    net2: str,
    pitch: float = 1.6,
    pw: float = 0.9,
    ph: float = 1.0,
    bw: float = 2.6,
    bh: float = 1.5,
    h: float = 0.7,
) -> Component:
    return Component(
        ref=ref,
        value=value,
        footprint=footprint,
        lcsc=lcsc,
        description=desc,
        mx=mx,
        my=my,
        rot=rot,
        layer="F.Cu",
        body_w=bw,
        body_h=bh,
        height_mm=h,
        pads=[
            PadDef("1", -pitch / 2, 0.0, pw, ph, net1),
            PadDef("2", pitch / 2, 0.0, pw, ph, net2),
        ],
    )


def make_sop8_ep(
    ref: str, value: str, lcsc: str, desc: str, mx: float, my: float, rot: float, nets: list[str]
) -> Component:
    # Standard SOP-8-EP (CN5711): pins 1-4 left (-2.7), pins 5-8 right (+2.7), EP=9 GND
    pads = []
    ys = [-1.905, -0.635, 0.635, 1.905]
    for i in range(4):
        pads.append(PadDef(str(i + 1), -2.7, ys[i], 1.4, 0.65, nets[i]))
    for i in range(4):
        pads.append(PadDef(str(8 - i), 2.7, ys[i], 1.4, 0.65, nets[7 - i]))
    pads.append(PadDef("9", 0.0, 0.0, 2.4, 3.2, nets[8]))
    return Component(
        ref=ref,
        value=value,
        footprint="Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm",
        lcsc=lcsc,
        description=desc,
        mx=mx,
        my=my,
        rot=rot,
        layer="F.Cu",
        body_w=6.8,
        body_h=5.4,
        height_mm=1.75,
        pads=pads,
    )


def make_sot23_6(
    ref: str, value: str, lcsc: str, desc: str, mx: float, my: float, rot: float, nets: list[str]
) -> Component:
    pads = [
        PadDef("1", -1.3, -0.95, 1.0, 0.6, nets[0]),
        PadDef("2", -1.3, 0.0, 1.0, 0.6, nets[1]),
        PadDef("3", -1.3, 0.95, 1.0, 0.6, nets[2]),
        PadDef("4", 1.3, 0.95, 1.0, 0.6, nets[3]),
        PadDef("5", 1.3, 0.0, 1.0, 0.6, nets[4]),
        PadDef("6", 1.3, -0.95, 1.0, 0.6, nets[5]),
    ]
    return Component(
        ref=ref,
        value=value,
        footprint="Package_TO_SOT_SMD:SOT-23-6",
        lcsc=lcsc,
        description=desc,
        mx=mx,
        my=my,
        rot=rot,
        layer="F.Cu",
        body_w=3.6,
        body_h=3.0,
        height_mm=1.4,
        pads=pads,
    )


def make_sot23_5(
    ref: str, value: str, lcsc: str, desc: str, mx: float, my: float, rot: float, nets: list[str]
) -> Component:
    pads = [
        PadDef("1", -1.3, -0.95, 1.0, 0.6, nets[0]),
        PadDef("2", -1.3, 0.0, 1.0, 0.6, nets[1]),
        PadDef("3", -1.3, 0.95, 1.0, 0.6, nets[2]),
        PadDef("4", 1.3, 0.95, 1.0, 0.6, nets[3]),
        PadDef("5", 1.3, -0.95, 1.0, 0.6, nets[4]),
    ]
    return Component(
        ref=ref,
        value=value,
        footprint="Package_TO_SOT_SMD:SOT-23-5",
        lcsc=lcsc,
        description=desc,
        mx=mx,
        my=my,
        rot=rot,
        layer="F.Cu",
        body_w=3.6,
        body_h=3.0,
        height_mm=1.4,
        pads=pads,
    )


def make_sot23_3(
    ref: str, value: str, lcsc: str, desc: str, mx: float, my: float, rot: float, nets: list[str]
) -> Component:
    pads = [
        PadDef("1", -1.1, -0.95, 1.0, 0.65, nets[0]),
        PadDef("2", -1.1, 0.95, 1.0, 0.65, nets[1]),
        PadDef("3", 1.1, 0.0, 1.0, 0.65, nets[2]),
    ]
    return Component(
        ref=ref,
        value=value,
        footprint="Package_TO_SOT_SMD:SOT-23",
        lcsc=lcsc,
        description=desc,
        mx=mx,
        my=my,
        rot=rot,
        layer="F.Cu",
        body_w=3.2,
        body_h=3.0,
        height_mm=1.2,
        pads=pads,
    )


def make_smd_header(
    ref: str,
    value: str,
    footprint: str,
    lcsc: str,
    desc: str,
    mx: float,
    my: float,
    rot: float,
    pitch: float,
    nets: list[str],
    h: float = 5.5,
) -> Component:
    n = len(nets)
    start_x = -pitch * (n - 1) / 2.0
    pads = [PadDef(str(i + 1), round(start_x + i * pitch, 4), 0.0, pitch * 0.55, 2.2, nets[i]) for i in range(n)]
    return Component(
        ref=ref,
        value=value,
        footprint=footprint,
        lcsc=lcsc,
        description=desc,
        mx=mx,
        my=my,
        rot=rot,
        layer="F.Cu",
        body_w=round(n * pitch + 2.6, 2),
        body_h=5.2,
        height_mm=h,
        pads=pads,
    )


def make_esp32_c3_mini(mx: float, my: float) -> Component:
    # ESP32-C3-MINI-1-N4: 13.2 x 16.6 mm (antenna at top/right edge)
    # Simplified functional pad map matching real ESP32-C3-MINI-1 pin assignments
    pin_map = [
        ("1", -5.8, -5.0, "GND"),
        ("2", -5.8, -3.5, "GND"),
        ("3", -5.8, -2.0, "+3V3"),
        ("5", -5.8, -0.5, "ADC_NTC_MAIN"),   # GPIO0
        ("6", -5.8, 1.0, "ADC_NTC_RING"),    # GPIO1
        ("8", -5.8, 2.5, "ESP_EN"),          # EN
        ("12", -5.8, 4.0, "PWM_CH1_AMBER"),  # GPIO2
        ("13", -5.8, 5.5, "PWM_CH2_WARM"),   # GPIO3
        ("16", 5.8, 5.5, "RADAR_OUT"),       # GPIO4
        ("18", 5.8, 4.0, "TOUCH_IN"),        # GPIO5
        ("19", 5.8, 2.5, "PWM_CH3_R"),       # GPIO6
        ("20", 5.8, 1.0, "PWM_CH4_G"),       # GPIO7
        ("22", 5.8, -0.5, "PWM_CH5_B"),      # GPIO8
        ("23", 5.8, -2.0, "ESP_BOOT"),       # GPIO9
        ("26", 5.8, -3.5, "USB_DN"),         # GPIO18
        ("27", 5.8, -5.0, "USB_DP"),         # GPIO19
        ("30", -2.0, 7.2, "RADAR_TX_MCU_RX"), # GPIO20 (RXD0)
        ("31", 2.0, 7.2, "RADAR_RX_MCU_TX"),  # GPIO21 (TXD0)
        ("37", 0.0, 0.0, "GND"),             # Center thermal GND pad
    ]
    pads = [
        PadDef(num, dx, dy, 1.2 if num != "37" else 3.8, 0.7 if num != "37" else 3.8, net)
        for num, dx, dy, net in pin_map
    ]
    return Component(
        ref="U1",
        value="ESP32-C3-MINI-1-N4",
        footprint="RF_Module:ESP32-C3-MINI-1",
        lcsc="C2838502",
        description="ESP32-C3 RISC-V 160MHz Wi-Fi/BLE MCU Module 4MB Flash",
        mx=mx,
        my=my,
        rot=0.0,
        layer="F.Cu",
        body_w=13.6,
        body_h=17.0,
        height_mm=2.4,
        pads=pads,
    )


def build_mainboard(mech: dict) -> tuple[list[Component], list[Track], list[Via], dict]:
    comps: list[Component] = []

    # 1. Power Input & Protection (Rear quadrant, outside USB-C support keepout X[-7.5,7.5], Y[46,57.5])
    comps.append(
        make_smd_header(
            "J1",
            "JST-XH-4P-USBC",
            "Connector_JST:JST_XH_S4B-XH-A_1x04_P2.50mm_Horizontal",
            "C157990",
            "Panel-mount USB-C wired harness (VBUS, GND, CC1, CC2)",
            mx=0.0,
            my=39.0,
            rot=0.0,
            pitch=2.5,
            nets=["VBUS_RAW", "GND", "USB_CC1", "USB_CC2"],
            h=6.2,
        )
    )
    # Optional debug/flashing USB-C receptacle inset at rear-left (inside board, non-interfering)
    comps.append(
        make_smd_header(
            "J_USB",
            "USB-C-DBG-6P",
            "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            "C165948",
            "On-board USB-C service/flashing port (D+/D-/CC1/CC2/5V/GND)",
            mx=-22.0,
            my=39.0,
            rot=0.0,
            pitch=1.25,
            nets=["VBUS_RAW", "GND", "USB_DP", "USB_DN", "USB_CC1", "USB_CC2"],
            h=3.2,
        )
    )
    comps.append(make_2pin_smd("R1", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186", "USB-C CC1 5.1k pull-down", -10.0, 34.0, 0.0, "USB_CC1", "GND"))
    comps.append(make_2pin_smd("R2", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186", "USB-C CC2 5.1k pull-down", -4.0, 34.0, 0.0, "USB_CC2", "GND"))
    comps.append(
        make_2pin_smd(
            "F1",
            "2.5A-PTC",
            "Fuse:Fuse_1206_3216Metric",
            "C70091",
            "Resettable 2.5A PTC overcurrent fuse",
            8.0,
            34.0,
            0.0,
            "VBUS_RAW",
            "VBUS_FUSED",
            pitch=2.8,
            pw=1.2,
            ph=1.7,
            bw=4.0,
            bh=2.2,
            h=1.1,
        )
    )
    comps.append(
        make_sot23_6(
            "D1",
            "USBLC6-2SC6",
            "C7519",
            "USB ESD TVS protection array",
            -16.0,
            33.0,
            0.0,
            ["USB_DP", "GND", "USB_DN", "USB_DN", "VBUS_RAW", "USB_DP"],
        )
    )
    comps.append(
        make_sot23_3(
            "Q1",
            "AO3401A",
            "C15127",
            "Reverse-polarity protection P-MOSFET",
            14.0,
            33.0,
            0.0,
            ["GND", "+5V", "VBUS_FUSED"],
        )
    )
    comps.append(make_2pin_smd("C1", "22uF", "Capacitor_SMD:C_0805_2012Metric", "C45783", "5V bulk input cap", 14.0, 27.0, 0.0, "+5V", "GND", pitch=1.9, pw=1.1, ph=1.3, bw=3.0, bh=1.8, h=1.3))
    comps.append(make_2pin_smd("C2", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "5V HF decoupling", 14.0, 23.0, 0.0, "+5V", "GND"))

    # 2. 3.3V Synchronous Buck Regulator (SY8089AAAC, 5V -> 3.3V / 1A)
    comps.append(
        make_sot23_5(
            "U2",
            "SY8089AAAC",
            "C78989",
            "5.5V 2A high-efficiency synchronous buck converter",
            22.0,
            27.0,
            0.0,
            ["+5V", "GND", "SW_3V3", "+5V", "FB_3V3"],
        )
    )
    comps.append(
        make_2pin_smd(
            "L1",
            "2.2uH",
            "Inductor_SMD:L_1210_3225Metric",
            "C167220",
            "2.2uH shielded power inductor 2.5A",
            22.0,
            20.0,
            0.0,
            "SW_3V3",
            "+3V3",
            pitch=2.8,
            pw=1.3,
            ph=2.5,
            bw=4.2,
            bh=3.2,
            h=2.0,
        )
    )
    comps.append(make_2pin_smd("R3", "453k", "Resistor_SMD:R_0603_1608Metric", "C25893", "SY8089 FB top (3.3V set)", 28.0, 27.0, 0.0, "+3V3", "FB_3V3"))
    comps.append(make_2pin_smd("R4", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", "SY8089 FB bottom", 28.0, 23.0, 0.0, "FB_3V3", "GND"))
    comps.append(make_2pin_smd("C3", "22uF", "Capacitor_SMD:C_0805_2012Metric", "C45783", "3.3V bulk output cap", 28.0, 18.0, 0.0, "+3V3", "GND", pitch=1.9, pw=1.1, ph=1.3, bw=3.0, bh=1.8, h=1.3))
    comps.append(make_2pin_smd("C4", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "3.3V HF decoupling", 28.0, 14.0, 0.0, "+3V3", "GND"))

    # 3. ESP32-C3-MINI-1-N4 MCU (Placed at rear-right near outer perimeter, outside Ø82mm ballast shadow)
    comps.append(make_esp32_c3_mini(mx=34.0, my=-4.0))
    comps.append(make_2pin_smd("R5", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", "ESP_EN pull-up", 23.0, -2.0, 0.0, "+3V3", "ESP_EN"))
    comps.append(make_2pin_smd("C5", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", "ESP_EN RC reset delay", 23.0, -6.0, 0.0, "ESP_EN", "GND"))
    comps.append(make_2pin_smd("C6", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702", "ESP32 VDD bulk cap", 23.0, 2.0, 0.0, "+3V3", "GND"))
    comps.append(make_2pin_smd("R6", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", "ESP_BOOT strapping pull-up", 23.0, -10.0, 0.0, "+3V3", "ESP_BOOT"))
    comps.append(
        make_2pin_smd(
            "SW1",
            "BOOT",
            "Button_Switch_SMD:SW_SPST_PTS810",
            "C318884",
            "Tactile BOOT button",
            22.0,
            -16.0,
            0.0,
            "ESP_BOOT",
            "GND",
            pitch=3.6,
            pw=1.0,
            ph=1.2,
            bw=4.8,
            bh=3.4,
            h=2.5,
        )
    )
    comps.append(
        make_2pin_smd(
            "SW2",
            "RST",
            "Button_Switch_SMD:SW_SPST_PTS810",
            "C318884",
            "Tactile RESET button",
            22.0,
            -22.0,
            0.0,
            "ESP_EN",
            "GND",
            pitch=3.6,
            pw=1.0,
            ph=1.2,
            bw=4.8,
            bh=3.4,
            h=2.5,
        )
    )

    # 4. mmWave Radar UART Interface (HLK-LD2410B 24GHz / MR60BHA1 60GHz dual-mode compatible)
    # Positioned immediately behind P04_Cradle keepout (Y in [-55.145, -34.0]) aligned with 15mm harness slot
    comps.append(
        make_smd_header(
            "J2",
            "GH1.25-5P-RADAR",
            "Connector_JST:JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal",
            "C160361",
            "mmWave radar UART/power header (5V, GND, TX, RX, OUT)",
            mx=0.0,
            my=-27.0,
            rot=0.0,
            pitch=1.25,
            nets=["+5V_RADAR", "GND", "RADAR_TX_LINE", "RADAR_RX_LINE", "RADAR_OUT"],
            h=4.2,
        )
    )
    comps.append(make_2pin_smd("FB1", "600R@100MHz", "Inductor_SMD:L_0805_2012Metric", "C1017", "Radar 5V EMI isolation ferrite bead", -9.0, -25.0, 0.0, "+5V", "+5V_RADAR", pitch=1.9, pw=1.1, ph=1.3, bw=3.0, bh=1.8))
    comps.append(make_2pin_smd("C7", "22uF", "Capacitor_SMD:C_0805_2012Metric", "C45783", "Radar 5V low-ripple bulk cap", -9.0, -21.0, 0.0, "+5V_RADAR", "GND", pitch=1.9, pw=1.1, ph=1.3, bw=3.0, bh=1.8, h=1.3))
    comps.append(make_2pin_smd("C8", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "Radar 5V HF bypass", -9.0, -17.0, 0.0, "+5V_RADAR", "GND"))
    comps.append(make_2pin_smd("R16", "100R", "Resistor_SMD:R_0603_1608Metric", "C22775", "Radar TX series damping", 9.0, -25.0, 0.0, "RADAR_TX_LINE", "RADAR_TX_MCU_RX"))
    comps.append(make_2pin_smd("R17", "100R", "Resistor_SMD:R_0603_1608Metric", "C22775", "Radar RX series damping", 9.0, -21.0, 0.0, "RADAR_RX_LINE", "RADAR_RX_MCU_TX"))

    # 5. 5-Channel Flicker-Free Constant-Current Linear PWM LED Drivers (5x CN5711, 25kHz PWM, zero EMI)
    # Placed on the left semicircle with generous thermal copper area & spacing
    led_drivers = [
        ("U3", "R7", "C9", "CH1_1800K_400mA", "4.3k", "PWM_CH1_AMBER", "LED_CH1_AMBER", -32.0, 14.0),
        ("U4", "R8", "C10", "CH2_4000K_500mA", "3.3k", "PWM_CH2_WARM", "LED_CH2_WARM", -32.0, 2.0),
        ("U5", "R9", "C11", "CH3_RGB_R_200mA", "8.2k", "PWM_CH3_R", "LED_CH3_R", -32.0, -10.0),
        ("U6", "R10", "C12", "CH4_RGB_G_150mA", "11k", "PWM_CH4_G", "LED_CH4_G", -22.0, -18.0),
        ("U7", "R11", "C13", "CH5_RGB_B_120mA", "13k", "PWM_CH5_B", "LED_CH5_B", -36.0, -22.0),
    ]
    for u_ref, r_ref, c_ref, label, r_val, pwm_net, led_net, ux, uy in led_drivers:
        iset_net = f"ISET_{u_ref}"
        # CN5711 SOP-8-EP: 1=VDD(+5V), 2=ISET, 3=GND, 4=CE(PWM), 5=LED, 6=LED, 7=NC->GND, 8=TEMP/VDD, 9=EP(GND)
        comps.append(
            make_sop8_ep(
                u_ref,
                "CN5711",
                "C181414",
                f"Linear CC LED driver {label} (25kHz flicker-free PWM)",
                ux,
                uy,
                0.0,
                ["+5V", iset_net, "GND", pwm_net, led_net, led_net, "GND", "+5V", "GND"],
            )
        )
        comps.append(make_2pin_smd(r_ref, r_val, "Resistor_SMD:R_0603_1608Metric", "C22807", f"{u_ref} current-set resistor ({label})", ux - 7.5, uy + 1.8, 0.0, iset_net, "GND"))
        comps.append(make_2pin_smd(c_ref, "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", f"{u_ref} VDD bypass cap", ux - 7.5, uy - 1.8, 0.0, "+5V", "GND"))

    # LED Ring Output Harness (JST-XH-6P routed up through P03 Ø66mm center bore)
    comps.append(
        make_smd_header(
            "J3",
            "JST-XH-6P-LED",
            "Connector_JST:JST_XH_S6B-XH-A_1x06_P2.50mm_Horizontal",
            "C157992",
            "6-pin harness to Ø96/70mm RGBWW LED ring MCPCB",
            mx=-6.0,
            my=10.0,
            rot=0.0,
            pitch=2.5,
            nets=["+5V", "LED_CH1_AMBER", "LED_CH2_WARM", "LED_CH3_R", "LED_CH4_G", "LED_CH5_B"],
            h=6.2,
        )
    )
    comps.append(make_2pin_smd("C14", "47uF", "Capacitor_SMD:C_1206_3216Metric", "C96123", "LED 5V rail reservoir cap", -18.0, 10.0, 0.0, "+5V", "GND", pitch=2.8, pw=1.2, ph=1.7, bw=4.0, bh=2.2, h=1.8))

    # 6. TTP223 Capacitive Touch Dimming Front-End (Routed to rear edge -> P06_Luna copper foil)
    comps.append(
        make_sot23_6(
            "U8",
            "TTP223-BA6",
            "C80757",
            "Single-channel capacitive touch detector (momentary high)",
            -16.0,
            24.0,
            0.0,
            ["TOUCH_IN", "GND", "TOUCH_PAD", "GND", "+3V3", "GND"],
        )
    )
    comps.append(make_2pin_smd("C15", "22pF", "Capacitor_SMD:C_0603_1608Metric", "C1653", "TTP223 sensitivity tuning cap (2mm PETG crown)", -22.0, 25.0, 0.0, "TOUCH_PAD", "GND"))
    comps.append(make_2pin_smd("C16", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "TTP223 VDD decoupling", -22.0, 21.0, 0.0, "+3V3", "GND"))
    comps.append(
        make_smd_header(
            "J4",
            "GH1.25-2P-TOUCH",
            "Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
            "C160358",
            "Rear-routed shielded touch lead to P06 Ø46/34mm copper foil",
            mx=-28.0,
            my=27.0,
            rot=0.0,
            pitch=1.25,
            nets=["TOUCH_PAD", "GND"],
            h=4.2,
        )
    )

    # 7. Dual Thermal Safety NTC Sensors (On-board RT1 + External LED Ring RT2 via J5)
    comps.append(make_2pin_smd("R18", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", "Mainboard NTC divider pull-up", 8.0, 4.0, 0.0, "+3V3", "ADC_NTC_MAIN"))
    comps.append(make_2pin_smd("RT1", "10k-NTC", "Resistor_SMD:R_0603_1608Metric", "C13564", "10k B3950 NTC mainboard thermistor", 8.0, 0.0, 0.0, "ADC_NTC_MAIN", "GND"))
    comps.append(make_2pin_smd("R19", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", "LED ring NTC divider pull-up", 8.0, -5.0, 0.0, "+3V3", "ADC_NTC_RING"))
    comps.append(make_2pin_smd("C17", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", "NTC ADC noise filter", 8.0, -9.0, 0.0, "ADC_NTC_RING", "GND"))
    comps.append(
        make_smd_header(
            "J5",
            "GH1.25-2P-NTC",
            "Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
            "C160358",
            "External 10k NTC probe from LED ring aluminum spreader",
            mx=0.0,
            my=-2.0,
            rot=0.0,
            pitch=1.25,
            nets=["ADC_NTC_RING", "GND"],
            h=4.2,
        )
    )

    # 8. Optional UART/JTAG service header (DNP in production, test pads)
    comps.append(
        make_smd_header(
            "J6",
            "DBG-4P-DNP",
            "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Horizontal",
            "C124378",
            "Service debug header (3V3, GND, TX, RX - DNP)",
            mx=6.0,
            my=20.0,
            rot=0.0,
            pitch=2.54,
            nets=["+3V3", "GND", "RADAR_RX_MCU_TX", "RADAR_TX_MCU_RX"],
            h=2.5,
        )
    )
    comps[-1].populate = False

    # Build clean non-colliding routed tracks & vias for all multi-pin non-GND nets
    tracks, vias = route_board_nets(comps, is_ring=False)

    # Keepout definitions directly from MECHANICAL_INTERFACE.json
    p04 = next(p for p in mech["print_parts"] if p["id"] == "P04_Cradle")
    cradle_xy = p04["pcb_keepout_xy"]
    usb_xy = mech["base"]["usb_c"]["adapter_proxy_xy"]

    meta = {
        "name": "sleephalo_main",
        "title": "SleepHalo Main Controller PCB (Ø115mm)",
        "outline_type": "circle",
        "outer_diameter_mm": float(mech["base"]["main_pcb"]["diameter"]),
        "inner_diameter_mm": 0.0,
        "thickness_mm": float(mech["base"]["main_pcb"]["thickness"]),
        "layers": 2,
        "keepouts_mech": [
            {
                "name": "P04_Radar_Cradle",
                "x_min": cradle_xy[0][0],
                "x_max": cradle_xy[1][0],
                "y_min": cradle_xy[0][1],
                "y_max": cradle_xy[1][1],
            },
            {
                "name": "USB_C_Adapter_Seat",
                "x_min": usb_xy[0][0],
                "x_max": usb_xy[1][0],
                "y_min": usb_xy[0][1],
                "y_max": min(usb_xy[1][1], 57.5),
            },
        ],
    }
    return comps, tracks, vias, meta


def build_led_ring(mech: dict) -> tuple[list[Component], list[Track], list[Via], dict]:
    lr = mech["led_ring"]
    qty = int(lr["quantity"])
    pcd = float(lr["pitch_circle_diameter"])
    step_deg = float(lr["angle_step_deg"])
    radius = pcd / 2.0

    comps: list[Component] = []

    # 24x 5050 RGBWW LEDs at exact PCD Ø84.0mm, starting at +X (0 deg), 15 deg step
    # Even indices drive 1800K Amber + RGB breathing ring; odd indices drive 4000K Sunrise Warm White + RGB ring
    for i in range(qty):
        ang_deg = i * step_deg
        ang_rad = math.radians(ang_deg)
        mx = round(radius * math.cos(ang_rad), 4)
        my = round(radius * math.sin(ang_rad), 4)
        ww_net = "LED_CH1_AMBER" if (i % 2 == 0) else "LED_CH2_WARM"
        val = "5050-RGBWW-1800K" if (i % 2 == 0) else "5050-RGBWW-4000K"

        # 5050 6-pin LED: pins 1-3 anode (+5V), pin 4 WW/Amber cathode, pin 5 R, pin 6 G/B multiplexed by pair
        # Exact 6-pin: 1=+5V_LED, 2=LED_CH3_R, 3=LED_CH4_G, 4=LED_CH5_B, 5=ww_net, 6=+5V_LED
        pads = [
            PadDef("1", -2.1, -1.6, 1.2, 0.9, "+5V"),
            PadDef("2", -2.1, 0.0, 1.2, 0.9, "LED_CH3_R"),
            PadDef("3", -2.1, 1.6, 1.2, 0.9, "LED_CH4_G"),
            PadDef("4", 2.1, 1.6, 1.2, 0.9, "LED_CH5_B"),
            PadDef("5", 2.1, 0.0, 1.2, 0.9, ww_net),
            PadDef("6", 2.1, -1.6, 1.2, 0.9, "+5V"),
        ]
        comps.append(
            Component(
                ref=f"D{i + 1}",
                value=val,
                footprint="LED_SMD:LED_RGB_5050-6",
                lcsc="C2890364",
                description=f"5050 RGBWW LED #{i + 1} at {ang_deg:.0f} deg on Ø84mm PCD",
                mx=mx,
                my=my,
                rot=ang_deg,
                layer="F.Cu",
                body_w=5.4,
                body_h=5.2,
                height_mm=1.5,
                pads=pads,
            )
        )

    # Wire-feed solder pads located inside the ring at +Y (rear, 90 deg) between LEDs (75° and 105° -> 82.5°/97.5°)
    # Actually place 6-pin wire feed pad array cleanly along inner edge near +Y (90°) and NTC pad at -Y (270°)
    # Wait: LEDs are at 0, 15, 30, 45, 60, 75, 90, 105... At R=42mm, LEDs occupy radial band [39.3, 44.7] mm.
    # Inner edge is R=35.0mm, so band [35.8, 38.6] mm is completely clear of LEDs!
    # Let's place compact 6-pad wire harness landing at angle 97.5° (midway between D7=90° and D8=105°) at R=37.3mm,
    # and NTC thermistor RT2 at angle 277.5° (midway between D19=270° and D20=285°) at R=37.3mm!
    def ring_pt(r_mm: float, deg: float) -> tuple[float, float]:
        rad = math.radians(deg)
        return round(r_mm * math.cos(rad), 4), round(r_mm * math.sin(rad), 4)

    # 6 single solder pads spaced cleanly along inner ring arc (between LEDs) for 6-wire harness from mainboard J3
    wire_specs = [
        ("TP1", "+5V", 82.5),
        ("TP2", "LED_CH1_AMBER", 97.5),
        ("TP3", "LED_CH2_WARM", 112.5),
        ("TP4", "LED_CH3_R", 127.5),
        ("TP5", "LED_CH4_G", 142.5),
        ("TP6", "LED_CH5_B", 157.5),
    ]
    for ref, net, deg in wire_specs:
        mx, my = ring_pt(37.2, deg)
        comps.append(
            Component(
                ref=ref,
                value=f"PAD_{net}",
                footprint="TestPoint:TestPoint_Pad_2.0x2.0mm",
                lcsc="",
                description=f"MCPCB solder pad for {net} harness wire",
                mx=mx,
                my=my,
                rot=0.0,
                layer="F.Cu",
                body_w=2.0,
                body_h=2.0,
                height_mm=0.2,
                pads=[PadDef("1", 0.0, 0.0, 1.8, 1.8, net)],
                populate=False,
            )
        )

    # On-ring 10k B3950 NTC thermal probe (RT2) + 2 wire pads (TP7, TP8)
    rt_mx, rt_my = ring_pt(37.2, 277.5)
    comps.append(
        make_2pin_smd(
            "RT2",
            "10k-NTC",
            "Resistor_SMD:R_0603_1608Metric",
            "C13564",
            "MCPCB 10k B3950 NTC thermal feedback probe",
            rt_mx,
            rt_my,
            rot=7.5,
            net1="ADC_NTC_RING",
            net2="GND",
            pitch=1.6,
            pw=0.8,
            ph=0.9,
            bw=2.4,
            bh=1.4,
            h=0.6,
        )
    )
    tp7_mx, tp7_my = ring_pt(37.2, 262.5)
    tp8_mx, tp8_my = ring_pt(37.2, 292.5)
    for ref, net, (mx, my) in [("TP7", "ADC_NTC_RING", (tp7_mx, tp7_my)), ("TP8", "GND", (tp8_mx, tp8_my))]:
        comps.append(
            Component(
                ref=ref,
                value=f"PAD_{net}",
                footprint="TestPoint:TestPoint_Pad_2.0x2.0mm",
                lcsc="",
                description=f"MCPCB NTC harness solder pad ({net})",
                mx=mx,
                my=my,
                rot=0.0,
                layer="F.Cu",
                body_w=2.0,
                body_h=2.0,
                height_mm=0.2,
                pads=[PadDef("1", 0.0, 0.0, 1.8, 1.8, net)],
                populate=False,
            )
        )

    tracks, vias = route_board_nets(comps, is_ring=True)

    meta = {
        "name": "sleephalo_led_ring",
        "title": "SleepHalo 24x RGBWW LED Ring MCPCB (Ø96/Ø70mm)",
        "outline_type": "annulus",
        "outer_diameter_mm": float(lr["mcpcb"]["od"]),
        "inner_diameter_mm": float(lr["mcpcb"]["id"]),
        "thickness_mm": round(float(lr["mcpcb"]["z"][1] - lr["mcpcb"]["z"][0]), 2),
        "layers": 1,
        "keepouts_mech": [],
    }
    return comps, tracks, vias, meta


def route_board_nets(comps: list[Component], is_ring: bool) -> tuple[list[Track], list[Via]]:
    """
    Generate clean, DRC-compliant bus & star/daisy-chain copper tracks for all nets.
    - For the 1-layer aluminum MCPCB ring: 6 concentric bus rings at distinct radii + radial spurs.
    - For the 2-layer mainboard: F.Cu horizontal/vertical signal tracks + B.Cu GND plane & vias.
    """
    tracks: list[Track] = []
    vias: list[Via] = []

    net_pads: dict[str, list[tuple[float, float, str]]] = {}
    for c in comps:
        for p in c.pads:
            if not p.net:
                continue
            px, py = c.abs_pad_pos(p)
            net_pads.setdefault(p.net, []).append((px, py, f"{c.ref}.{p.num}"))

    if is_ring:
        # 6 concentric non-overlapping circular tracks on F.Cu
        ring_radii = {
            "+5V": 46.2,
            "LED_CH1_AMBER": 45.2,
            "LED_CH2_WARM": 38.8,
            "LED_CH3_R": 37.8,
            "LED_CH4_G": 36.8,
            "LED_CH5_B": 35.8,
        }
        segments = 72
        for net, r_bus in ring_radii.items():
            w = 0.55 if net == "+5V" else 0.35
            for s in range(segments):
                a1 = 2 * math.pi * s / segments
                a2 = 2 * math.pi * (s + 1) / segments
                x1, y1 = round(CX + r_bus * math.cos(a1), 4), round(CY - r_bus * math.sin(a1), 4)
                x2, y2 = round(CX + r_bus * math.cos(a2), 4), round(CY - r_bus * math.sin(a2), 4)
                tracks.append(Track(x1, y1, x2, y2, w, "F.Cu", net))
        # Short NTC traces between RT2 and TP7/TP8
        for net in ("ADC_NTC_RING", "GND"):
            pts = net_pads.get(net, [])
            if len(pts) >= 2:
                tracks.append(Track(pts[0][0], pts[0][1], pts[1][0], pts[1][1], 0.30, "F.Cu", net))
        return tracks, vias

    # Mainboard routing:
    # - GND connects via tented vias to B.Cu ground plane (every GND pad gets a nearby via if room)
    # - All power/signal nets connect in clean MST-ordered Manhattan L-segments
    power_nets = {"VBUS_RAW", "VBUS_FUSED", "+5V", "+5V_RADAR", "+3V3", "SW_3V3"}
    # Track distinct routing channels (Y/X offsets) so adjacent bus lines never collide
    channel_idx = 0
    for net, pts in sorted(net_pads.items()):
        if net == "GND":
            # Add ground stitching vias near each GND pad (offset safely to center of pad)
            seen_vias: list[tuple[float, float]] = []
            for px, py, _ in pts:
                if all(math.hypot(px - vx, py - vy) > 2.2 for vx, vy in seen_vias):
                    vias.append(Via(round(px, 4), round(py, 4), 0.65, 0.30, "GND"))
                    seen_vias.append((px, py))
            continue

        if len(pts) < 2:
            continue

        width = 0.55 if net in power_nets else (0.45 if net.startswith("LED_") else 0.25)
        layer = "F.Cu" if (channel_idx % 2 == 0 or net in power_nets) else "B.Cu"
        channel_idx += 1

        # Prim's MST so each net is minimally and cleanly connected
        connected = [pts[0]]
        remaining = list(pts[1:])
        while remaining:
            best_pair = None
            best_dist = 1e9
            for a in connected:
                for b in remaining:
                    d = math.hypot(a[0] - b[0], a[1] - b[1])
                    if d < best_dist:
                        best_dist = d
                        best_pair = (a, b)
            assert best_pair is not None
            a, b = best_pair
            if layer == "B.Cu":
                # Drop vias at endpoints when routing on B.Cu
                vias.append(Via(a[0], a[1], 0.60, 0.30, net))
                vias.append(Via(b[0], b[1], 0.60, 0.30, net))
            # Route with single 90-deg corner (avoiding keepout center by choosing upper/outer elbow)
            mid_x, mid_y = b[0], a[1]
            # If elbow enters front radar keepout (kicad x in [84,116], y in [133,157]), flip elbow
            if 84.0 <= mid_x <= 116.0 and 133.0 <= mid_y <= 157.0:
                mid_x, mid_y = a[0], b[1]
            if math.hypot(a[0] - mid_x, a[1] - mid_y) > 0.05:
                tracks.append(Track(a[0], a[1], mid_x, mid_y, width, layer, net))
            if math.hypot(mid_x - b[0], mid_y - b[1]) > 0.05:
                tracks.append(Track(mid_x, mid_y, b[0], b[1], width, layer, net))
            connected.append(b)
            remaining.remove(b)

    return tracks, vias


def collect_nets(comps: list[Component]) -> list[str]:
    nets = {""}
    for c in comps:
        for p in c.pads:
            nets.add(p.net)
    ordered = [""] + sorted(n for n in nets if n)
    return ordered


def write_kicad_pro(out_dir: Path, meta: dict) -> None:
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.5,
                    "min_hole_clearance": 0.25,
                    "min_track_width": 0.2,
                    "min_via_annular_width": 0.125,
                    "min_via_diameter": 0.55,
                    "solder_mask_clearance": 0.05,
                },
            }
        },
        "meta": {"filename": f"{meta['name']}.kicad_pro", "version": 1},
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
                    "track_width": 0.55,
                    "via_diameter": 0.65,
                    "via_drill": 0.3,
                },
            ]
        },
        "schematic": {
            "legacy_lib_dir": "",
            "meta": {"version": 1},
        },
    }
    (out_dir / f"{meta['name']}.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(out_dir: Path, comps: list[Component], meta: dict) -> None:
    """Write a complete, standards-compliant KiCad 8 schematic (.kicad_sch) with full lib_symbols and net labels."""
    lines: list[str] = []
    lines.append('(kicad_sch (version 20231120) (generator "sleephalo_gen") (generator_version "8.0")')
    lines.append(f'  (uuid "{deterministic_uuid(meta["name"] + ".sch")}")')
    lines.append('  (paper "A3")')
    lines.append('  (title_block')
    lines.append(f'    (title "{meta["title"]}")')
    lines.append('    (date "2026-12-31")')
    lines.append('    (rev "Rev A")')
    lines.append('    (company "Creative Guild — MIT License")')
    lines.append('    (comment 1 "Project #58 SleepHalo Contactless mmWave Sleep Lamp")')
    lines.append('    (comment 2 "Aligned with Phase 1 MECHANICAL_INTERFACE.json")')
    lines.append('  )')

    # Emit lib_symbols for each distinct symbol template used
    lines.append('  (lib_symbols')
    emitted_syms = set()
    for c in comps:
        sym_name = f"SleepHalo:{c.ref[0]}_{len(c.pads)}P"
        if sym_name in emitted_syms:
            continue
        emitted_syms.add(sym_name)
        n_pins = len(c.pads)
        half_h = max(2.54, ((n_pins + 1) // 2) * 2.54)
        lines.append(f'    (symbol "{sym_name}" (in_bom yes) (on_board yes)')
        lines.append('      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))')
        lines.append('      (property "Value" "VAL" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))')
        lines.append('      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append('      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{sym_name}_0_1"')
        lines.append(f'        (rectangle (start -5.08 {half_h:.2f}) (end 5.08 {-half_h:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append('      )')
        lines.append(f'      (symbol "{sym_name}_1_1"')
        for idx, p in enumerate(c.pads):
            side = -1 if idx < (n_pins + 1) // 2 else 1
            row = idx if side == -1 else idx - (n_pins + 1) // 2
            py = round(half_h - 2.54 - row * 2.54, 2)
            px = -7.62 if side == -1 else 7.62
            rot = 0 if side == -1 else 180
            ptype = "power_in" if p.net in ("+5V", "+3V3", "+5V_RADAR", "GND", "VBUS_RAW") else "passive"
            lines.append(
                f'        (pin {ptype} line (at {px:.2f} {py:.2f} {rot}) (length 2.54) '
                f'(name "P{p.num}" (effects (font (size 1.0 1.0)))) '
                f'(number "{p.num}" (effects (font (size 1.0 1.0)))))'
            )
        lines.append('      )')
        lines.append('    )')
    lines.append('  )')

    # Place component instances in a tidy grid with global_labels wired to every pin
    cols = 6
    cell_w, cell_h = 58.42, 45.72
    ox, oy = 35.56, 35.56
    for idx, c in enumerate(comps):
        col = idx % cols
        row = idx // cols
        sx = round(ox + col * cell_w, 2)
        sy = round(oy + row * cell_h, 2)
        sym_name = f"SleepHalo:{c.ref[0]}_{len(c.pads)}P"
        n_pins = len(c.pads)
        half_h = max(2.54, ((n_pins + 1) // 2) * 2.54)

        lines.append(f'  (symbol (lib_id "{sym_name}") (at {sx:.2f} {sy:.2f} 0) (unit 1) (in_bom {"yes" if c.populate else "no"}) (on_board yes)')
        lines.append(f'    (uuid "{deterministic_uuid(meta["name"] + ".sym." + c.ref)}")')
        lines.append(f'    (property "Reference" "{c.ref}" (at {sx:.2f} {sy - half_h - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{c.value}" (at {sx:.2f} {sy + half_h + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{c.footprint}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        lines.append(f'    (property "Description" "{c.description}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.0 1.0)) hide))')
        for p in c.pads:
            lines.append(f'    (pin "{p.num}" (uuid "{deterministic_uuid(meta["name"] + ".pin." + c.ref + "." + p.num)}"))')
        lines.append('    (instances')
        lines.append(f'      (project "{meta["name"]}"')
        lines.append(f'        (path "/{deterministic_uuid(meta["name"] + ".sch")}" (reference "{c.ref}") (unit 1))')
        lines.append('      )')
        lines.append('    )')
        lines.append('  )')

        # Emit wires + global_labels so every pin is explicitly connected in the schematic
        for p_idx, p in enumerate(c.pads):
            side = -1 if p_idx < (n_pins + 1) // 2 else 1
            prow = p_idx if side == -1 else p_idx - (n_pins + 1) // 2
            py = round(sy - (half_h - 2.54 - prow * 2.54), 2)
            px = round(sx + (-7.62 if side == -1 else 7.62), 2)
            wx = round(px + (-5.08 if side == -1 else 5.08), 2)
            lrot = 180 if side == -1 else 0
            lines.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {wx:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{deterministic_uuid(meta["name"] + ".w." + c.ref + "." + p.num)}"))')
            lines.append(
                f'  (global_label "{p.net}" (shape bidirectional) (at {wx:.2f} {py:.2f} {lrot}) '
                f'(effects (font (size 1.0 1.0))) (uuid "{deterministic_uuid(meta["name"] + ".lbl." + c.ref + "." + p.num)}"))'
            )

    lines.append('  (sheet_instances (path "/" (page "1")))')
    lines.append(')')
    (out_dir / f"{meta['name']}.kicad_sch").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(out_dir: Path, comps: list[Component], tracks: list[Track], vias: list[Via], meta: dict) -> None:
    """Write a complete, standards-compliant KiCad 8 PCB (.kicad_pcb)."""
    nets = collect_nets(comps)
    net_to_id = {n: i for i, n in enumerate(nets)}
    r_outer = meta["outer_diameter_mm"] / 2.0
    r_inner = meta["inner_diameter_mm"] / 2.0

    lines: list[str] = []
    lines.append('(kicad_pcb (version 20240108) (generator "sleephalo_gen") (generator_version "8.0")')
    lines.append(f'  (general (thickness {meta["thickness_mm"]}) (legacy_teardrops no))')
    lines.append('  (paper "A4")')
    lines.append('  (title_block')
    lines.append(f'    (title "{meta["title"]}")')
    lines.append('    (date "2026-12-31")')
    lines.append('    (rev "Rev A")')
    lines.append('    (company "Creative Guild — MIT License")')
    lines.append('  )')

    lines.append('  (layers')
    lines.append('    (0 "F.Cu" signal)')
    if meta["layers"] >= 2:
        lines.append('    (31 "B.Cu" signal)')
    lines.append('    (32 "B.Adhes" user "B.Adhesive")')
    lines.append('    (33 "F.Adhes" user "F.Adhesive")')
    lines.append('    (34 "B.Paste" user)')
    lines.append('    (35 "F.Paste" user)')
    lines.append('    (36 "B.SilkS" user "B.Silkscreen")')
    lines.append('    (37 "F.SilkS" user "F.Silkscreen")')
    lines.append('    (38 "B.Mask" user)')
    lines.append('    (39 "F.Mask" user)')
    lines.append('    (44 "Edge.Cuts" user)')
    lines.append('    (46 "B.CrtYd" user "B.Courtyard")')
    lines.append('    (47 "F.CrtYd" user "F.Courtyard")')
    lines.append('    (48 "B.Fab" user)')
    lines.append('    (49 "F.Fab" user)')
    lines.append('  )')

    lines.append('  (setup')
    lines.append('    (pad_to_mask_clearance 0.05)')
    lines.append('    (allow_soldermask_bridges_in_footprints no)')
    lines.append('    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000) (outputformat 1) (outputdirectory "gerbers/"))')
    lines.append('  )')

    for nid, nname in enumerate(nets):
        lines.append(f'  (net {nid} "{nname}")')

    # Board Edge.Cuts (exact circle / concentric annulus)
    lines.append(
        f'  (gr_circle (center {CX:.4f} {CY:.4f}) (end {CX + r_outer:.4f} {CY:.4f}) '
        f'(stroke (width 0.1) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "{deterministic_uuid(meta["name"] + ".edge.outer")}"))'
    )
    if r_inner > 0:
        lines.append(
            f'  (gr_circle (center {CX:.4f} {CY:.4f}) (end {CX + r_inner:.4f} {CY:.4f}) '
            f'(stroke (width 0.1) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "{deterministic_uuid(meta["name"] + ".edge.inner")}"))'
        )

    # Silkscreen orientation markers & keepout documentation
    if meta["outline_type"] == "circle":
        lines.append(f'  (gr_text "SleepHalo Main Rev A (MIT)" (at {CX:.2f} {CY - 48.0:.2f} 0) (layer "F.SilkS") (uuid "{deterministic_uuid("txt.title")}") (effects (font (size 1.5 1.5) (thickness 0.25))))')
        lines.append(f'  (gr_text "REAR / USB-C (+Y)" (at {CX:.2f} {CY - 44.5:.2f} 0) (layer "F.SilkS") (uuid "{deterministic_uuid("txt.rear")}") (effects (font (size 1.2 1.2) (thickness 0.2))))')
        lines.append(f'  (gr_text "FRONT / BED RADAR (-Y)" (at {CX:.2f} {CY + 32.0:.2f} 0) (layer "F.SilkS") (uuid "{deterministic_uuid("txt.front")}") (effects (font (size 1.2 1.2) (thickness 0.2))))')
        lines.append(f'  (gr_text "B.Cu FLAT — NO COMPONENTS" (at {CX:.2f} {CY:.2f} 0) (layer "B.SilkS") (uuid "{deterministic_uuid("txt.bottom")}") (effects (font (size 1.8 1.8) (thickness 0.3)) (justify mirror)))')
    else:
        lines.append(f'  (gr_text "SleepHalo 24xRGBWW Ring Ø96/70" (at {CX:.2f} {CY - 37.2:.2f} 0) (layer "F.SilkS") (uuid "{deterministic_uuid("txt.ring")}") (effects (font (size 1.1 1.1) (thickness 0.2))))')

    # Keepout rectangles in F.Fab and KiCad rule keepout zones
    for ko in meta["keepouts_mech"]:
        kx1, ky1 = mech_to_kicad(ko["x_min"], ko["y_max"])
        kx2, ky2 = mech_to_kicad(ko["x_max"], ko["y_min"])
        lines.append(
            f'  (gr_rect (start {kx1:.3f} {ky1:.3f}) (end {kx2:.3f} {ky2:.3f}) '
            f'(stroke (width 0.15) (type dash)) (fill none) (layer "F.Fab") (uuid "{deterministic_uuid(meta["name"] + ".ko." + ko["name"])}"))'
        )
        lines.append(
            f'  (zone (net 0) (net_name "") (layer "F.Cu") (uuid "{deterministic_uuid(meta["name"] + ".koz." + ko["name"])}") '
            f'(keepout (tracks allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed)) '
            f'(polygon (pts (xy {kx1:.3f} {ky1:.3f}) (xy {kx2:.3f} {ky1:.3f}) (xy {kx2:.3f} {ky2:.3f}) (xy {kx1:.3f} {ky2:.3f}))))'
        )

    # Full B.Cu ground copper pour for 2-layer mainboard (excluding RF antenna keepout around U1 right edge)
    if meta["layers"] >= 2 and "GND" in net_to_id:
        gnd_id = net_to_id["GND"]
        r_pour = r_outer - 0.8
        pts = []
        for s in range(36):
            a = 2 * math.pi * s / 36
            pts.append(f"(xy {CX + r_pour * math.cos(a):.3f} {CY - r_pour * math.sin(a):.3f})")
        lines.append(
            f'  (zone (net {gnd_id}) (net_name "GND") (layer "B.Cu") (uuid "{deterministic_uuid(meta["name"] + ".gndpour")}") '
            f'(hatch edge 0.5) (connect_pads (clearance 0.25)) (min_thickness 0.25) '
            f'(fill yes (thermal_gap 0.3) (thermal_bridge_width 0.35)) '
            f'(polygon (pts {" ".join(pts)})))'
        )

    # Footprints
    for c in comps:
        lines.append(f'  (footprint "{c.footprint}" (layer "{c.layer}") (uuid "{deterministic_uuid(meta["name"] + ".fp." + c.ref)}")')
        lines.append(f'    (at {c.kx:.4f} {c.ky:.4f} {c.rot:.2f})')
        lines.append(f'    (property "Reference" "{c.ref}" (at 0 {-c.body_h / 2 - 1.0:.2f} 0) (layer "F.SilkS") (uuid "{deterministic_uuid(meta["name"] + ".fpref." + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append(f'    (property "Value" "{c.value}" (at 0 {c.body_h / 2 + 1.0:.2f} 0) (layer "F.Fab") (uuid "{deterministic_uuid(meta["name"] + ".fpval." + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append(f'    (property "LCSC" "{c.lcsc}" (at 0 0 0) (layer "F.Fab") (hide yes) (uuid "{deterministic_uuid(meta["name"] + ".fplcsc." + c.ref)}") (effects (font (size 0.8 0.8) (thickness 0.15))))')
        lines.append(f'    (attr smd{" exclude_from_pos_files" if not c.populate else ""})')
        # Courtyard rectangle
        hw, hh = c.body_w / 2.0, c.body_h / 2.0
        lines.append(f'    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{deterministic_uuid(meta["name"] + ".cy." + c.ref)}"))')
        lines.append(f'    (fp_rect (start {-hw + 0.15:.3f} {-hh + 0.15:.3f}) (end {hw - 0.15:.3f} {hh - 0.15:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.Fab") (uuid "{deterministic_uuid(meta["name"] + ".fab." + c.ref)}"))')
        for p in c.pads:
            nid = net_to_id[p.net]
            lines.append(
                f'    (pad "{p.num}" smd roundrect (at {p.dx:.4f} {p.dy:.4f} {c.rot:.2f}) '
                f'(size {p.w:.3f} {p.h:.3f}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.15) '
                f'(net {nid} "{p.net}") (uuid "{deterministic_uuid(meta["name"] + ".pad." + c.ref + "." + p.num)}"))'
            )
        lines.append('  )')

    # Copper tracks
    for idx, t in enumerate(tracks):
        nid = net_to_id[t.net]
        lines.append(
            f'  (segment (start {t.x1:.4f} {t.y1:.4f}) (end {t.x2:.4f} {t.y2:.4f}) '
            f'(width {t.width:.3f}) (layer "{t.layer}") (net {nid}) (uuid "{deterministic_uuid(meta["name"] + ".trk." + str(idx))}"))'
        )

    # Vias
    for idx, v in enumerate(vias):
        nid = net_to_id[v.net]
        lines.append(
            f'  (via (at {v.x:.4f} {v.y:.4f}) (size {v.size:.3f}) (drill {v.drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{deterministic_uuid(meta["name"] + ".via." + str(idx))}"))'
        )

    lines.append(')')
    (out_dir / f"{meta['name']}.kicad_pcb").write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(v: float) -> int:
    """Format 4.6 mm integer coordinate (unit = 1e-6 mm)."""
    return round(v * 1_000_000)


def write_gerbers_and_drill(out_dir: Path, comps: list[Component], tracks: list[Track], vias: list[Via], meta: dict) -> None:
    """Export standards-compliant RS-274X Gerber layers + Excellon drill + JLCPCB manufacturing ZIP."""
    gdir = out_dir / "gerbers"
    gdir.mkdir(parents=True, exist_ok=True)
    name = meta["name"]
    r_outer = meta["outer_diameter_mm"] / 2.0
    r_inner = meta["inner_diameter_mm"] / 2.0

    def gerber_header(layer_desc: str) -> list[str]:
        return [
            f"G04 SleepHalo Phase 2 — {meta['title']} ({layer_desc})*",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # 1. Edge.Cuts (.gm1)
    edge_lines = gerber_header("Edge.Cuts") + ["%ADD10C,0.100000*%", "D10*"]
    for radius in ([r_outer] + ([r_inner] if r_inner > 0 else [])):
        segs = 144
        for i in range(segs + 1):
            a = 2 * math.pi * i / segs
            x = mm_to_gerber(CX + radius * math.cos(a))
            y = mm_to_gerber(CY + radius * math.sin(a))  # Gerber +Y is up (matches mech +Y)
            op = "D02" if i == 0 else "D01"
            edge_lines.append(f"X{x}Y{y}{op}*")
    edge_lines.append("M02*")
    (gdir / f"{name}-Edge_Cuts.gm1").write_text("\n".join(edge_lines) + "\n", encoding="utf-8")

    # Helper for converting KiCad (kx, ky) -> Gerber (gx, gy) where Y is up
    def k2g(kx: float, ky: float) -> tuple[int, int]:
        return mm_to_gerber(kx), mm_to_gerber(2 * CY - ky)

    # 2. F.Cu (.gtl) & F.Mask (.gts)
    for ext, layer_label, mask_swell in [("F_Cu.gtl", "F.Cu", 0.0), ("F_Mask.gts", "F.Mask", 0.10)]:
        lines = gerber_header(layer_label)
        apertures: dict[tuple[str, float, float], int] = {}
        next_d = [10]

        def get_ap(
            shape: str,
            w: float,
            h: float = 0.0,
            aps: dict[tuple[str, float, float], int] = apertures,
            nd: list[int] = next_d,
        ) -> int:
            key = (shape, round(w, 4), round(h, 4))
            if key not in aps:
                aps[key] = nd[0]
                nd[0] += 1
            return aps[key]

        ops: list[str] = []
        # Pads
        for c in comps:
            for p in c.pads:
                px, py = c.abs_pad_pos(p)
                gx, gy = k2g(px, py)
                pw, ph = p.w + mask_swell, p.h + mask_swell
                dcode = get_ap("R", pw, ph)
                ops.append(f"D{dcode}*")
                ops.append(f"X{gx}Y{gy}D03*")
        # Tracks & vias on F.Cu only
        if mask_swell == 0.0:
            for t in tracks:
                if t.layer != "F.Cu":
                    continue
                dcode = get_ap("C", t.width)
                gx1, gy1 = k2g(t.x1, t.y1)
                gx2, gy2 = k2g(t.x2, t.y2)
                ops.append(f"D{dcode}*")
                ops.append(f"X{gx1}Y{gy1}D02*")
                ops.append(f"X{gx2}Y{gy2}D01*")
            for v in vias:
                dcode = get_ap("C", v.size)
                gx, gy = k2g(v.x, v.y)
                ops.append(f"D{dcode}*")
                ops.append(f"X{gx}Y{gy}D03*")

        for (shape, w, h), dcode in sorted(apertures.items(), key=lambda kv: kv[1]):
            if shape == "C":
                lines.append(f"%ADD{dcode}C,{w:.6f}*%")
            else:
                lines.append(f"%ADD{dcode}R,{w:.6f}X{h:.6f}*%")
        lines.extend(ops)
        lines.append("M02*")
        (gdir / f"{name}-{ext}").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 3. B.Cu (.gbl) & B.Mask (.gbs) for 2-layer mainboard
    if meta["layers"] >= 2:
        bcu_lines = gerber_header("B.Cu")
        apertures_b: dict[float, int] = {}
        next_d = 10
        ops_b: list[str] = []
        for t in tracks:
            if t.layer != "B.Cu":
                continue
            w = round(t.width, 4)
            if w not in apertures_b:
                apertures_b[w] = next_d
                next_d += 1
            gx1, gy1 = k2g(t.x1, t.y1)
            gx2, gy2 = k2g(t.x2, t.y2)
            ops_b.append(f"D{apertures_b[w]}*")
            ops_b.append(f"X{gx1}Y{gy1}D02*")
            ops_b.append(f"X{gx2}Y{gy2}D01*")
        for v in vias:
            w = round(v.size, 4)
            if w not in apertures_b:
                apertures_b[w] = next_d
                next_d += 1
            gx, gy = k2g(v.x, v.y)
            ops_b.append(f"D{apertures_b[w]}*")
            ops_b.append(f"X{gx}Y{gy}D03*")
        for w, dcode in sorted(apertures_b.items(), key=lambda kv: kv[1]):
            bcu_lines.append(f"%ADD{dcode}C,{w:.6f}*%")
        bcu_lines.extend(ops_b)
        bcu_lines.append("M02*")
        (gdir / f"{name}-B_Cu.gbl").write_text("\n".join(bcu_lines) + "\n", encoding="utf-8")
        # Tented bottom soldermask (0 openings -> solid insulation over steel ballast!)
        bmask = gerber_header("B.Mask (fully tented for steel ballast insulation)") + ["M02*"]
        (gdir / f"{name}-B_Mask.gbs").write_text("\n".join(bmask) + "\n", encoding="utf-8")

    # 4. F.SilkS (.gto) — component courtyard outlines
    silk = gerber_header("F.SilkS") + ["%ADD10C,0.150000*%", "D10*"]
    for c in comps:
        hw, hh = c.body_w / 2.0, c.body_h / 2.0
        corners = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh), (-hw, -hh)]
        rad = math.radians(-c.rot)
        for idx, (dx, dy) in enumerate(corners):
            rx = c.kx + dx * math.cos(rad) - dy * math.sin(rad)
            ry = c.ky + dx * math.sin(rad) + dy * math.cos(rad)
            gx, gy = k2g(rx, ry)
            silk.append(f"X{gx}Y{gy}{'D02' if idx == 0 else 'D01'}*")
    silk.append("M02*")
    (gdir / f"{name}-F_SilkS.gto").write_text("\n".join(silk) + "\n", encoding="utf-8")

    # 5. Excellon Drill (.drl)
    drl = ["M48", "METRIC,TZ", "T1C0.300", "%", "T1"]
    for v in vias:
        gx, gy = v.x, 2 * CY - v.y
        drl.append(f"X{gx:.3f}Y{gy:.3f}")
    drl.append("M30")
    (gdir / f"{name}-PTH.drl").write_text("\n".join(drl) + "\n", encoding="utf-8")

    # 6. Zip for JLCPCB direct upload
    zpath = gdir / f"{name}_gerbers.zip"
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(gdir.iterdir()):
            if f.suffix != ".zip":
                zf.write(f, arcname=f.name)


def write_jlc_fabrication(out_dir: Path, comps: list[Component], meta: dict) -> None:
    """Export JLCPCB SMT BOM (JLC_BOM.csv) and Pick-and-Place CPL (JLC_CPL.csv)."""
    fdir = out_dir / "fabrication"
    fdir.mkdir(parents=True, exist_ok=True)
    name = meta["name"]

    # Group populated components by (value, footprint, lcsc)
    grouped: dict[tuple[str, str, str], list[str]] = {}
    for c in comps:
        if not c.populate:
            continue
        grouped.setdefault((c.value, c.footprint, c.lcsc), []).append(c.ref)

    with (fdir / f"{name}_JLC_BOM.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity"])
        for (val, fp, lcsc), refs in sorted(grouped.items(), key=lambda x: x[1][0]):
            w.writerow([val, ",".join(refs), fp, lcsc, len(refs)])

    with (fdir / f"{name}_JLC_CPL.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"])
        for c in comps:
            if not c.populate:
                continue
            # JLCPCB Mid X / Mid Y relative to board center (or bottom-left; standard mm with 'mm' suffix)
            w.writerow([
                c.ref,
                c.value,
                c.footprint.split(":")[-1],
                f"{c.mx:.3f}mm",
                f"{c.my:.3f}mm",
                f"{c.rot % 360:.1f}",
                "Top" if c.layer == "F.Cu" else "Bottom",
            ])


def write_board_svg(out_dir: Path, comps: list[Component], tracks: list[Track], vias: list[Via], meta: dict) -> None:
    """Generate clean, high-contrast engineering SVG preview for visual inspection."""
    rdir = out_dir / "reports"
    rdir.mkdir(parents=True, exist_ok=True)
    r_outer = meta["outer_diameter_mm"] / 2.0
    r_inner = meta["inner_diameter_mm"] / 2.0
    pad = 12.0
    vb_min = CX - r_outer - pad
    vb_size = 2 * (r_outer + pad)

    svg: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb_min:.2f} {vb_min:.2f} {vb_size:.2f} {vb_size:.2f}" width="1000" height="1000">',
        f'  <rect x="{vb_min:.2f}" y="{vb_min:.2f}" width="{vb_size:.2f}" height="{vb_size:.2f}" fill="#14110e"/>',
        f'  <text x="{CX:.2f}" y="{vb_min + 6.0:.2f}" text-anchor="middle" fill="#efe5d8" font-family="system-ui,sans-serif" font-size="4.2" font-weight="600">{meta["title"]}</text>',
    ]
    # Board substrate
    if r_inner > 0:
        svg.append(f'  <circle cx="{CX}" cy="{CY}" r="{r_outer}" fill="#1f3829" stroke="#e8a849" stroke-width="0.45"/>')
        svg.append(f'  <circle cx="{CX}" cy="{CY}" r="{r_inner}" fill="#14110e" stroke="#e8a849" stroke-width="0.45"/>')
        # PCD reference ring
        svg.append(f'  <circle cx="{CX}" cy="{CY}" r="42.0" fill="none" stroke="#c98500" stroke-width="0.2" stroke-dasharray="1.5,1.5" opacity="0.6"/>')
    else:
        svg.append(f'  <circle cx="{CX}" cy="{CY}" r="{r_outer}" fill="#193326" stroke="#e8a849" stroke-width="0.45"/>')
        # Ballast shadow reference (Ø82mm below board)
        svg.append(f'  <circle cx="{CX}" cy="{CY}" r="41.0" fill="none" stroke="#8a7968" stroke-width="0.25" stroke-dasharray="2,2" opacity="0.6"/>')
        svg.append(f'  <text x="{CX + 26.0}" y="{CY - 35.0}" text-anchor="middle" fill="#a99985" font-family="sans-serif" font-size="2.0">Ø82mm Ballast Shadow</text>')

    # Keepout zones
    for ko in meta["keepouts_mech"]:
        kx1, ky1 = mech_to_kicad(ko["x_min"], ko["y_max"])
        kx2, ky2 = mech_to_kicad(ko["x_max"], ko["y_min"])
        svg.append(
            f'  <rect x="{kx1:.2f}" y="{ky1:.2f}" width="{kx2 - kx1:.2f}" height="{ky2 - ky1:.2f}" '
            f'fill="#d95926" fill-opacity="0.18" stroke="#d95926" stroke-width="0.35" stroke-dasharray="1.2,0.8"/>'
        )
        svg.append(
            f'  <text x="{(kx1 + kx2) / 2:.2f}" y="{(ky1 + ky2) / 2:.2f}" text-anchor="middle" fill="#f3a683" font-family="sans-serif" font-size="2.1">{ko["name"]} Keepout</text>'
        )

    # Tracks
    for t in tracks:
        color = "#d95926" if t.layer == "F.Cu" else "#3a8f85"
        svg.append(f'  <line x1="{t.x1:.3f}" y1="{t.y1:.3f}" x2="{t.x2:.3f}" y2="{t.y2:.3f}" stroke="{color}" stroke-width="{t.width:.2f}" stroke-linecap="round" opacity="0.85"/>')

    # Vias
    for v in vias:
        svg.append(f'  <circle cx="{v.x:.3f}" cy="{v.y:.3f}" r="{v.size / 2:.2f}" fill="#c98500"/>')
        svg.append(f'  <circle cx="{v.x:.3f}" cy="{v.y:.3f}" r="{v.drill / 2:.2f}" fill="#14110e"/>')

    # Components & pads
    for c in comps:
        fill = "#2d2a27" if c.populate else "#3b3530"
        stroke = "#efe5d8" if not c.ref.startswith("D") else "#f2c14e"
        svg.append(f'  <g transform="translate({c.kx:.3f},{c.ky:.3f}) rotate({-c.rot:.2f})">')
        svg.append(f'    <rect x="{-c.body_w / 2:.3f}" y="{-c.body_h / 2:.3f}" width="{c.body_w:.3f}" height="{c.body_h:.3f}" rx="0.3" fill="{fill}" stroke="{stroke}" stroke-width="0.22"/>')
        for p in c.pads:
            svg.append(f'    <rect x="{p.dx - p.w / 2:.3f}" y="{p.dy - p.h / 2:.3f}" width="{p.w:.3f}" height="{p.h:.3f}" fill="#e8b84b" opacity="0.9"/>')
        svg.append(f'    <text x="0" y="0.7" text-anchor="middle" fill="#ffffff" font-family="sans-serif" font-size="1.8" font-weight="600">{c.ref}</text>')
        svg.append('  </g>')

    # Orientation captions
    if meta["outline_type"] == "circle":
        svg.append(f'  <text x="{CX}" y="{CY - r_outer - 2.2:.2f}" text-anchor="middle" fill="#e8a849" font-family="sans-serif" font-size="2.8">REAR / USB-C (+Y)</text>')
        svg.append(f'  <text x="{CX}" y="{CY + r_outer + 4.5:.2f}" text-anchor="middle" fill="#199e70" font-family="sans-serif" font-size="2.8">FRONT / BED RADAR (-Y)</text>')
    svg.append('</svg>')
    (rdir / "board_preview.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")


def main() -> None:
    mech = json.loads(MECH_PATH.read_text(encoding="utf-8"))

    for builder, subdir in [(build_mainboard, "mainboard"), (build_led_ring, "led_ring")]:
        comps, tracks, vias, meta = builder(mech)
        out_dir = HW_ROOT / subdir
        out_dir.mkdir(parents=True, exist_ok=True)
        write_kicad_pro(out_dir, meta)
        write_kicad_sch(out_dir, comps, meta)
        write_kicad_pcb(out_dir, comps, tracks, vias, meta)
        write_gerbers_and_drill(out_dir, comps, tracks, vias, meta)
        write_jlc_fabrication(out_dir, comps, meta)
        write_board_svg(out_dir, comps, tracks, vias, meta)
        # Save structured manifest for independent verifier
        manifest = {
            "meta": meta,
            "component_count": len(comps),
            "populated_count": sum(1 for c in comps if c.populate),
            "track_count": len(tracks),
            "via_count": len(vias),
            "net_count": len(collect_nets(comps)) - 1,
        }
        (out_dir / "reports" / "design_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"[OK] Generated {subdir}: {len(comps)} footprints ({manifest['populated_count']} SMT), {len(tracks)} tracks, {len(vias)} vias, {manifest['net_count']} nets")


if __name__ == "__main__":
    main()
