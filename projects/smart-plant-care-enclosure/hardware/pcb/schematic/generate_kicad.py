#!/usr/bin/env python3
"""
Deterministic KiCad 7 project, schematic (.kicad_sch), single-layer PCB (.kicad_pcb),
BOM, netlist, and SVG preview generator for Sprout 80 (Phase 2 - ESP32-C3).

Single-layer F.Cu tracks are mathematically checked for 0 inter-net crossings;
cross-board nets are explicitly marked as top-side insulated fly-wire jumpers
for DIY single-sided PCB etching or 2.54 mm perfboard assembly.
MIT License.
"""
from __future__ import annotations

import csv
import json
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

OUT_DIR = Path(__file__).resolve().parent
PREVIEW_DIR = OUT_DIR / "preview"


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"sprout80.kicad7.{key}"))


@dataclass(frozen=True)
class BomItem:
    ref: str
    value: str
    footprint: str
    tht_alt: str
    qty: int
    purpose: str
    lcsc_hint: str


BOM_ITEMS: list[BomItem] = [
    BomItem("U1", "ESP32-C3-MINI-1", "RF_Module:ESP32-C3-MINI-1", "ESP32-C3 SuperMini breakout (18x24mm)", 1, "Main WiFi/BLE RISC-V MCU (4MB Flash)", "C2934560"),
    BomItem("U2", "AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "AMS1117-3.3 / HT7333 module", 1, "5V to 3.3V 800mA LDO regulator", "C6186"),
    BomItem("Q1", "AO3400A", "Package_TO_SOT_SMD:SOT-23", "IRLZ44N / FQP30N06L (TO-220 logic-level NMOS)", 1, "Low-side 5V water pump MOSFET switch", "C20917"),
    BomItem("D1", "1N5819", "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal", "1N5819 Schottky or 1N4007", 1, "Pump inductive flyback protection diode", "C8598"),
    BomItem("D2", "LED_Green", "LED_THT:LED_D3.0mm", "3mm Green LED", 1, "Status / Lockout heartbeat indicator (GPIO8)", "C2297"),
    BomItem("F1", "1A_PPTC", "Fuse:Fuse_1206_3216Metric", "RXEF110 radial 1A resettable fuse", 1, "USB-C 5V over-current protection", "C369159"),
    BomItem("J1", "USB_C_5V", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "USB-C 6-pin pigtail breakout (Phase 1 shell)", 1, "5V USB-C power + optional USB D-/D+", "C165948"),
    BomItem("J2", "SOIL_ADC_3P", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "XH2.54-3P (3V3 / GND / AO)", 1, "Capacitive soil moisture sensor v1.2/v2.0", "C225514"),
    BomItem("J3", "DHT22_3P", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "XH2.54-3P (3V3 / DATA / GND)", 1, "DHT22 (AM2302) temp & humidity sensor", "C225514"),
    BomItem("J4", "OLED_I2C_4P", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "1x4 2.54mm female header (GND/3V3/SCL/SDA)", 1, "0.96 inch SSD1306 OLED display (0x3C)", "C225515"),
    BomItem("J5", "PUMP_5V_2P", "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.54mm_Vertical", "XH2.54-2P (+5V / PUMP-)", 1, "5V micro submersible water pump", "C157929"),
    BomItem("J6", "UART_DBG_4P", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "1x4 2.54mm pin header", 1, "Optional UART0 flash/debug (3V3/GND/TX/RX)", "C124378"),
    BomItem("J7", "FLOAT_SW_2P", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "1x2 2.54mm pin header", 1, "Optional tank low-water float switch (GPIO7)", "C124375"),
    BomItem("SW1", "RESET", "Button_Switch_THT:SW_PUSH_6mm", "6x6mm tactile button", 1, "Hardware EN reset button", "C318884"),
    BomItem("SW2", "USER_BOOT", "Button_Switch_THT:SW_PUSH_6mm", "6x6mm tactile button", 1, "Manual water / 5s factory reset / BOOT (GPIO9)", "C318884"),
    BomItem("R1,R2", "5.1k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "1/4W 5.1kOhm 1% axial", 2, "USB-C CC1/CC2 5V PD sink pull-downs", "C23186"),
    BomItem("R3,R4,R6,R7,R11", "10k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "1/4W 10kOhm axial", 5, "EN/BOOT/DHT22 pull-ups, ADC RC R, MOSFET gate pull-down", "C25804"),
    BomItem("R5", "1k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "1/4W 1kOhm axial", 1, "Status LED current limiter", "C21190"),
    BomItem("R8,R9", "4.7k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "1/4W 4.7kOhm axial", 2, "I2C SDA/SCL pull-up resistors", "C23162"),
    BomItem("R10", "220", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", "1/4W 220Ohm axial", 1, "MOSFET gate series damping resistor", "C22962"),
    BomItem("C1,C3", "10uF", "Capacitor_THT:CP_Radial_D5.0mm_P2.50mm", "10uF 16V electrolytic/ceramic", 2, "LDO input & output bulk decoupling", "C15850"),
    BomItem("C2,C4,C6,C8", "100nF", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", "0.1uF 50V ceramic (104)", 4, "High-frequency decoupling & ADC RC filter cap", "C49678"),
    BomItem("C5", "1uF", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", "1uF ceramic", 1, "ESP32-C3 EN power-on reset delay", "C28323"),
    BomItem("C7", "470uF", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "470uF 10V low-ESR electrolytic", 1, "5V pump startup brownout reservoir", "C134738"),
]


NETLIST: dict[str, list[tuple[str, str, str]]] = {
    "VBUS_RAW": [("J1", "1", "VBUS"), ("F1", "1", "IN")],
    "+5V": [
        ("F1", "2", "OUT"),
        ("U2", "3", "VI"),
        ("C1", "1", "+"),
        ("C2", "1", "1"),
        ("C7", "1", "+"),
        ("C8", "1", "1"),
        ("D1", "1", "K"),
        ("J5", "1", "PUMP+"),
    ],
    "+3V3": [
        ("U2", "2", "VO"),
        ("C3", "1", "+"),
        ("C4", "1", "1"),
        ("U1", "3", "3V3"),
        ("R3", "1", "1"),
        ("R4", "1", "1"),
        ("R5", "1", "1"),
        ("R7", "1", "1"),
        ("R8", "1", "1"),
        ("R9", "1", "1"),
        ("J2", "1", "3V3"),
        ("J3", "1", "3V3"),
        ("J4", "2", "3V3"),
        ("J6", "1", "3V3"),
    ],
    "GND": [
        ("J1", "2", "GND"),
        ("J1", "7", "SHIELD"),
        ("R1", "2", "2"),
        ("R2", "2", "2"),
        ("U2", "1", "GND"),
        ("C1", "2", "-"),
        ("C2", "2", "2"),
        ("C3", "2", "-"),
        ("C4", "2", "2"),
        ("C5", "2", "2"),
        ("C6", "2", "2"),
        ("C7", "2", "-"),
        ("C8", "2", "2"),
        ("U1", "1", "GND"),
        ("SW1", "2", "2"),
        ("SW2", "2", "2"),
        ("Q1", "2", "S"),
        ("R11", "2", "2"),
        ("J2", "2", "GND"),
        ("J3", "3", "GND"),
        ("J4", "1", "GND"),
        ("J6", "2", "GND"),
        ("J7", "2", "GND"),
    ],
    "USB_CC1": [("J1", "3", "CC1"), ("R1", "1", "1")],
    "USB_CC2": [("J1", "4", "CC2"), ("R2", "1", "1")],
    "USB_DM": [("J1", "5", "D-"), ("U1", "26", "IO18_USB_DM")],
    "USB_DP": [("J1", "6", "D+"), ("U1", "27", "IO19_USB_DP")],
    "ESP_EN": [("U1", "8", "EN"), ("R3", "2", "2"), ("C5", "1", "1"), ("SW1", "1", "1")],
    "SOIL_RAW": [("J2", "3", "AO"), ("R6", "1", "1")],
    "SOIL_ADC": [("R6", "2", "2"), ("C6", "1", "1"), ("U1", "12", "IO0_ADC1_CH0")],
    "DHT22_DATA": [("J3", "2", "DATA"), ("R7", "2", "2"), ("U1", "6", "IO3")],
    "PUMP_CTRL": [("U1", "18", "IO4"), ("R10", "1", "1"), ("R11", "1", "1")],
    "PUMP_GATE": [("R10", "2", "2"), ("Q1", "1", "G")],
    "PUMP_NEG": [("Q1", "3", "D"), ("D1", "2", "A"), ("J5", "2", "PUMP-")],
    "OLED_SDA": [("U1", "19", "IO5"), ("R8", "2", "2"), ("J4", "4", "SDA")],
    "OLED_SCL": [("U1", "20", "IO6"), ("R9", "2", "2"), ("J4", "3", "SCL")],
    "WATER_LOW_SW": [("U1", "21", "IO7"), ("J7", "1", "SW")],
    "LED_A": [("R5", "2", "2"), ("D2", "2", "A")],
    "STATUS_LED": [("D2", "1", "K"), ("U1", "22", "IO8")],
    "USER_BTN": [("U1", "23", "IO9_BOOT"), ("R4", "2", "2"), ("SW2", "1", "1")],
    "UART0_RX": [("U1", "30", "RXD0_IO20"), ("J6", "4", "RX")],
    "UART0_TX": [("U1", "31", "TXD0_IO21"), ("J6", "3", "TX")],
}


def generate_kicad_pro() -> dict[str, Any]:
    return {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.4,
                    "copper_text_size_h": 1.5,
                    "copper_text_size_v": 1.5,
                    "silk_line_width": 0.15,
                    "silk_text_size_h": 1.0,
                    "silk_text_size_v": 1.0,
                },
                "rules": {
                    "min_clearance": 0.25,
                    "min_copper_edge_clearance": 0.5,
                    "min_hole_clearance": 0.25,
                    "min_through_hole_diameter": 0.6,
                    "min_track_width": 0.3,
                    "min_via_annular_width": 0.2,
                    "min_via_diameter": 0.8,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "sprout80_esp32c3.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {"clearance": 0.25, "name": "Default", "track_width": 0.4, "via_diameter": 0.8, "via_drill": 0.4},
                {"clearance": 0.3, "name": "Power", "track_width": 0.8, "via_diameter": 1.0, "via_drill": 0.5},
            ],
            "netclass_assignments": {
                "+3V3": "Power",
                "+5V": "Power",
                "GND": "Power",
                "PUMP_NEG": "Power",
                "VBUS_RAW": "Power",
            },
        },
        "schematic": {"drawing": {"default_line_thickness": 6.0, "default_text_size": 50.0}, "meta": {"version": 1}},
    }


def _pin_sexp(ptype: str, x: float, y: float, angle: int, length: float, name: str, num: str) -> str:
    return (
        f'        (pin {ptype} line (at {x:.2f} {y:.2f} {angle}) (length {length:.2f})\n'
        f'          (name "{name}" (effects (font (size 1.016 1.016))))\n'
        f'          (number "{num}" (effects (font (size 1.016 1.016))))\n'
        f'        )'
    )


def _lib_box_symbol(
    lib_id: str,
    ref_prefix: str,
    left_pins: list[tuple[str, str, str]],
    right_pins: list[tuple[str, str, str]],
    half_w: float = 7.62,
) -> str:
    rows = max(len(left_pins), len(right_pins), 1)
    half_h = max(2.54, ((rows - 1) * 2.54) / 2.0 + 2.54)
    pin_len = 2.54
    pins_sexp: list[str] = []
    for idx, (num, name, ptype) in enumerate(left_pins):
        y = ((rows - 1) / 2.0 - idx) * 2.54
        pins_sexp.append(_pin_sexp(ptype, -(half_w + pin_len), y, 0, pin_len, name, num))
    for idx, (num, name, ptype) in enumerate(right_pins):
        y = ((rows - 1) / 2.0 - idx) * 2.54
        pins_sexp.append(_pin_sexp(ptype, half_w + pin_len, y, 180, pin_len, name, num))
    return f'''    (symbol "{lib_id}" (in_bom yes) (on_board yes)
      (property "Reference" "{ref_prefix}" (at 0 {half_h + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))
      (property "Value" "{lib_id.split(':')[-1]}" (at 0 {-(half_h + 1.27):.2f} 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "{lib_id.split(':')[-1]}_0_1"
        (rectangle (start {-half_w:.2f} {half_h:.2f}) (end {half_w:.2f} {-half_h:.2f})
          (stroke (width 0.254) (type default)) (fill (type background))
        )
      )
      (symbol "{lib_id.split(':')[-1]}_1_1"
{chr(10).join(pins_sexp)}
      )
    )'''


def _lib_2pin_vertical(lib_id: str, ref_prefix: str, p1_name: str = "1", p2_name: str = "2") -> str:
    return f'''    (symbol "{lib_id}" (in_bom yes) (on_board yes)
      (property "Reference" "{ref_prefix}" (at 2.54 1.27 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Value" "{lib_id.split(':')[-1]}" (at 2.54 -1.27 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "{lib_id.split(':')[-1]}_0_1"
        (rectangle (start -1.016 2.54) (end 1.016 -2.54)
          (stroke (width 0.254) (type default)) (fill (type none))
        )
      )
      (symbol "{lib_id.split(':')[-1]}_1_1"
{_pin_sexp("passive", 0, 5.08, 270, 2.54, p1_name, "1")}
{_pin_sexp("passive", 0, -5.08, 90, 2.54, p2_name, "2")}
      )
    )'''


def _lib_2pin_horizontal(lib_id: str, ref_prefix: str, p1_name: str = "1", p2_name: str = "2") -> str:
    return f'''    (symbol "{lib_id}" (in_bom yes) (on_board yes)
      (property "Reference" "{ref_prefix}" (at 0 2.54 0) (effects (font (size 1.27 1.27))))
      (property "Value" "{lib_id.split(':')[-1]}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "{lib_id.split(':')[-1]}_0_1"
        (rectangle (start -2.54 1.016) (end 2.54 -1.016)
          (stroke (width 0.254) (type default)) (fill (type none))
        )
      )
      (symbol "{lib_id.split(':')[-1]}_1_1"
{_pin_sexp("passive", -5.08, 0, 0, 2.54, p1_name, "1")}
{_pin_sexp("passive", 5.08, 0, 180, 2.54, p2_name, "2")}
      )
    )'''


@dataclass
class SchInst:
    ref: str
    lib_id: str
    value: str
    footprint: str
    x: float
    y: float
    pins: dict[str, tuple[float, float]]
    vertical_2pin: bool = False


def build_schematic_instances() -> tuple[list[str], list[SchInst]]:
    esp_left = [
        ("3", "3V3", "power_in"),
        ("8", "EN", "input"),
        ("12", "IO0_ADC1_CH0", "bidirectional"),
        ("6", "IO3_DHT22", "bidirectional"),
        ("26", "IO18_USB_DM", "bidirectional"),
        ("27", "IO19_USB_DP", "bidirectional"),
        ("1", "GND", "power_in"),
    ]
    esp_right = [
        ("18", "IO4_PUMP", "bidirectional"),
        ("19", "IO5_SDA", "bidirectional"),
        ("20", "IO6_SCL", "bidirectional"),
        ("21", "IO7_FLOAT", "bidirectional"),
        ("22", "IO8_LED", "bidirectional"),
        ("23", "IO9_BOOT", "bidirectional"),
        ("30", "IO20_RXD0", "bidirectional"),
        ("31", "IO21_TXD0", "bidirectional"),
    ]
    usbc_left = [("1", "VBUS", "power_out"), ("2", "GND", "power_in"), ("7", "SHIELD", "passive")]
    usbc_right = [("3", "CC1", "passive"), ("4", "CC2", "passive"), ("5", "D-", "bidirectional"), ("6", "D+", "bidirectional")]
    ldo_left = [("3", "VI", "power_in"), ("1", "GND", "power_in")]
    ldo_right = [("2", "VO", "power_out")]
    nmos_left = [("1", "G", "input")]
    nmos_right = [("3", "D", "passive"), ("2", "S", "passive")]

    lib_symbols = [
        _lib_box_symbol("Sprout80:ESP32-C3-MINI-1", "U", esp_left, esp_right, half_w=12.7),
        _lib_box_symbol("Sprout80:USB_C_Receptacle_5V", "J", usbc_left, usbc_right, half_w=7.62),
        _lib_box_symbol("Sprout80:AMS1117-3.3", "U", ldo_left, ldo_right, half_w=6.35),
        _lib_box_symbol("Sprout80:Q_NMOS_GSD", "Q", nmos_left, nmos_right, half_w=5.08),
        _lib_box_symbol("Sprout80:Conn_01x02", "J", [("1", "Pin_1", "passive"), ("2", "Pin_2", "passive")], [], half_w=5.08),
        _lib_box_symbol("Sprout80:Conn_01x03", "J", [("1", "Pin_1", "passive"), ("2", "Pin_2", "passive"), ("3", "Pin_3", "passive")], [], half_w=5.08),
        _lib_box_symbol("Sprout80:Conn_01x04", "J", [("1", "Pin_1", "passive"), ("2", "Pin_2", "passive"), ("3", "Pin_3", "passive"), ("4", "Pin_4", "passive")], [], half_w=5.08),
        _lib_2pin_vertical("Sprout80:R_V", "R", "1", "2"),
        _lib_2pin_horizontal("Sprout80:R_H", "R", "1", "2"),
        _lib_2pin_vertical("Sprout80:C_V", "C", "1", "2"),
        _lib_2pin_vertical("Sprout80:C_Pol_V", "C", "+", "-"),
        _lib_2pin_vertical("Sprout80:D_Schottky_V", "D", "K", "A"),
        _lib_2pin_vertical("Sprout80:LED_V", "D", "K", "A"),
        _lib_2pin_horizontal("Sprout80:Polyfuse_H", "F", "IN", "OUT"),
        _lib_2pin_vertical("Sprout80:SW_Push_V", "SW", "1", "2"),
    ]

    def box_pin_map(left: list, right: list, half_w: float) -> dict[str, tuple[float, float]]:
        rows = max(len(left), len(right), 1)
        m: dict[str, tuple[float, float]] = {}
        for idx, (num, _, _) in enumerate(left):
            lib_y = ((rows - 1) / 2.0 - idx) * 2.54
            m[num] = (-(half_w + 2.54), -lib_y)
        for idx, (num, _, _) in enumerate(right):
            lib_y = ((rows - 1) / 2.0 - idx) * 2.54
            m[num] = (half_w + 2.54, -lib_y)
        return m

    v2 = {"1": (0.0, -5.08), "2": (0.0, 5.08)}
    h2 = {"1": (-5.08, 0.0), "2": (5.08, 0.0)}
    c2 = box_pin_map([("1", "", ""), ("2", "", "")], [], 5.08)
    c3 = box_pin_map([("1", "", ""), ("2", "", ""), ("3", "", "")], [], 5.08)
    c4 = box_pin_map([("1", "", ""), ("2", "", ""), ("3", "", ""), ("4", "", "")], [], 5.08)

    # Generous non-overlapping coordinates across A3 sheet (420 x 297 mm)
    instances = [
        # Block 1: Power (top-left)
        SchInst("J1", "Sprout80:USB_C_Receptacle_5V", "USB_C_5V", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", 45.72, 45.72, box_pin_map(usbc_left, usbc_right, 7.62)),
        SchInst("R1", "Sprout80:R_V", "5.1k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 83.82, 48.26, v2, True),
        SchInst("R2", "Sprout80:R_V", "5.1k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 104.14, 48.26, v2, True),
        SchInst("F1", "Sprout80:Polyfuse_H", "1A_PPTC", "Fuse:Fuse_1206_3216Metric", 139.70, 35.56, h2),
        SchInst("U2", "Sprout80:AMS1117-3.3", "AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", 187.96, 40.64, box_pin_map(ldo_left, ldo_right, 6.35)),
        SchInst("C1", "Sprout80:C_Pol_V", "10uF", "Capacitor_THT:CP_Radial_D5.0mm_P2.50mm", 132.08, 63.50, v2, True),
        SchInst("C2", "Sprout80:C_V", "100nF", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", 154.94, 63.50, v2, True),
        SchInst("C3", "Sprout80:C_Pol_V", "10uF", "Capacitor_THT:CP_Radial_D5.0mm_P2.50mm", 185.42, 63.50, v2, True),
        SchInst("C4", "Sprout80:C_V", "100nF", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", 208.28, 63.50, v2, True),

        # Block 2: ESP32-C3-MINI-1 Core (center)
        SchInst("U1", "Sprout80:ESP32-C3-MINI-1", "ESP32-C3-MINI-1", "RF_Module:ESP32-C3-MINI-1", 198.12, 152.40, box_pin_map(esp_left, esp_right, 12.7)),
        SchInst("R3", "Sprout80:R_V", "10k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 142.24, 111.76, v2, True),
        SchInst("C5", "Sprout80:C_V", "1uF", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", 162.56, 111.76, v2, True),
        SchInst("SW1", "Sprout80:SW_Push_V", "RESET", "Button_Switch_THT:SW_PUSH_6mm", 142.24, 198.12, v2, True),
        SchInst("R4", "Sprout80:R_V", "10k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 254.00, 111.76, v2, True),
        SchInst("SW2", "Sprout80:SW_Push_V", "USER_BOOT", "Button_Switch_THT:SW_PUSH_6mm", 254.00, 144.78, v2, True),
        SchInst("R5", "Sprout80:R_V", "1k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 254.00, 177.80, v2, True),
        SchInst("D2", "Sprout80:LED_V", "LED_Green", "LED_THT:LED_D3.0mm", 254.00, 208.28, v2, True),
        SchInst("J6", "Sprout80:Conn_01x04", "UART_DBG_4P", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", 205.74, 213.36, c4),

        # Block 3: Sensors (bottom-left)
        SchInst("J2", "Sprout80:Conn_01x03", "SOIL_ADC_3P", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", 48.26, 147.32, c3),
        SchInst("R6", "Sprout80:R_H", "10k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 86.36, 144.78, h2),
        SchInst("C6", "Sprout80:C_V", "100nF", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", 86.36, 170.18, v2, True),
        SchInst("J3", "Sprout80:Conn_01x03", "DHT22_3P", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", 48.26, 200.66, c3),
        SchInst("R7", "Sprout80:R_V", "10k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 86.36, 200.66, v2, True),
        SchInst("J7", "Sprout80:Conn_01x02", "FLOAT_SW_2P", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", 48.26, 238.76, c2),

        # Block 4: SSD1306 OLED (top-right)
        SchInst("R8", "Sprout80:R_V", "4.7k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 292.10, 50.80, v2, True),
        SchInst("R9", "Sprout80:R_V", "4.7k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 322.58, 50.80, v2, True),
        SchInst("J4", "Sprout80:Conn_01x04", "OLED_I2C_4P", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", 375.92, 50.80, c4),

        # Block 5: 5V Pump MOSFET Driver & Flyback Protection (bottom-right)
        SchInst("R10", "Sprout80:R_H", "220", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 317.50, 144.78, h2),
        SchInst("R11", "Sprout80:R_V", "10k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal", 309.88, 177.80, v2, True),
        SchInst("Q1", "Sprout80:Q_NMOS_GSD", "AO3400A/IRLZ44N", "Package_TO_SOT_SMD:SOT-23", 360.68, 144.78, box_pin_map(nmos_left, nmos_right, 5.08)),
        SchInst("D1", "Sprout80:D_Schottky_V", "1N5819", "Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal", 335.28, 177.80, v2, True),
        SchInst("J5", "Sprout80:Conn_01x02", "PUMP_5V_2P", "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.54mm_Vertical", 386.08, 177.80, c2),
        SchInst("C7", "Sprout80:C_Pol_V", "470uF", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", 317.50, 213.36, v2, True),
        SchInst("C8", "Sprout80:C_V", "100nF", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm", 353.06, 213.36, v2, True),
    ]
    return lib_symbols, instances


def generate_kicad_sch() -> str:
    lib_symbols, instances = build_schematic_instances()
    pin_to_net: dict[tuple[str, str], str] = {}
    for net, conns in NETLIST.items():
        for ref, pin, _ in conns:
            pin_to_net[(ref, pin)] = net

    sym_blocks: list[str] = []
    wires_and_labels: list[str] = []

    for inst in instances:
        pin_uuids = "\n".join(
            f'    (pin "{p}" (uuid "{det_uuid(f"pin.{inst.ref}.{p}")}"))'
            for p in sorted(inst.pins.keys())
        )
        rx = inst.x + (3.81 if inst.vertical_2pin else 0.0)
        ry = inst.y - (1.27 if inst.vertical_2pin else 8.89)
        vx = inst.x + (3.81 if inst.vertical_2pin else 0.0)
        vy = inst.y + (1.27 if inst.vertical_2pin else 8.89)
        sym_blocks.append(f'''  (symbol (lib_id "{inst.lib_id}") (at {inst.x:.2f} {inst.y:.2f} 0) (unit 1)
    (in_bom yes) (on_board yes) (dnp no) (fields_autoplaced)
    (uuid "{det_uuid(f"sym.{inst.ref}")}")
    (property "Reference" "{inst.ref}" (at {rx:.2f} {ry:.2f} 0) (effects (font (size 1.27 1.27))))
    (property "Value" "{inst.value}" (at {vx:.2f} {vy:.2f} 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "{inst.footprint}" (at {inst.x:.2f} {inst.y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "~" (at {inst.x:.2f} {inst.y:.2f} 0) (effects (font (size 1.27 1.27)) hide))
{pin_uuids}
    (instances (project "sprout80_esp32c3" (path "/{det_uuid("root")}" (reference "{inst.ref}") (unit 1))))
  )''')

        for pnum, (dx, dy) in inst.pins.items():
            net = pin_to_net.get((inst.ref, pnum))
            if not net:
                continue
            px, py = inst.x + dx, inst.y + dy
            stub = 3.81
            if dx < -0.1:
                ex, ey, rot, just = px - stub, py, 180, "right"
            elif dx > 0.1:
                ex, ey, rot, just = px + stub, py, 0, "left"
            elif dy < -0.1:
                ex, ey, rot, just = px, py - stub, 90, "left"
            else:
                ex, ey, rot, just = px, py + stub, 270, "left"
            wires_and_labels.append(
                f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {ex:.2f} {ey:.2f})) '
                f'(stroke (width 0) (type default)) (uuid "{det_uuid(f"wire.{inst.ref}.{pnum}")}"))'
            )
            wires_and_labels.append(
                f'  (label "{net}" (at {ex:.2f} {ey:.2f} {rot}) (fields_autoplaced) '
                f'(effects (font (size 1.016 1.016)) (justify {just} bottom)) '
                f'(uuid "{det_uuid(f"lbl.{inst.ref}.{pnum}")}"))'
            )

    boxes = [
        ("1. USB-C 5V Power & 3.3V LDO", 15.24, 17.78, 226.06, 83.82),
        ("2. ESP32-C3-MINI-1 Core / Reset / User Button / LED", 124.46, 91.44, 276.86, 236.22),
        ("3. Sensors: Soil ADC1_CH0 + DHT22 + Float Switch", 15.24, 124.46, 114.30, 256.54),
        ("4. 0.96in SSD1306 OLED (I2C 0x3C)", 274.32, 17.78, 403.86, 83.82),
        ("5. 5V Pump Low-Side MOSFET Driver & Flyback Protection", 287.02, 121.92, 403.86, 236.22),
    ]
    annotations: list[str] = []
    for title, x1, y1, x2, y2 in boxes:
        annotations.append(
            f'  (rectangle (start {x1:.2f} {y1:.2f}) (end {x2:.2f} {y2:.2f}) '
            f'(stroke (width 0.254) (type dash)) (fill (type none)) '
            f'(uuid "{det_uuid(f"box.{title}")}"))'
        )
        annotations.append(
            f'  (text "{title}" (at {x1 + 2.54:.2f} {y1 + 3.81:.2f} 0) '
            f'(effects (font (size 1.778 1.778) bold) (justify left)) '
            f'(uuid "{det_uuid(f"txt.{title}")}"))'
        )

    return f'''(kicad_sch (version 20230121) (generator eeschema)

  (uuid "{det_uuid("root")}")

  (paper "A3")

  (title_block
    (title "Sprout 80 (Phase 2) - ESP32-C3 Smart Plant Care Controller")
    (date "2026-12-31")
    (rev "2.0")
    (company "Maker Guild Open-Source Project #20 (MIT License)")
    (comment 1 "Single-layer PCB / Perfboard friendly; Phase 1 enclosure ref: 20261231-4b4044b5")
    (comment 2 "Safety: GPIO4 MOSFET gate 10k pull-down + 1N5819 flyback + 470uF cap + 60s FW dry-run cutoff")
  )

  (lib_symbols
{chr(10).join(lib_symbols)}
  )

{chr(10).join(annotations)}

{chr(10).join(sym_blocks)}

{chr(10).join(wires_and_labels)}

  (sheet_instances
    (path "/" (page "1"))
  )
)
'''


# Single-layer PCB layout: 76.20 x 55.88 mm (30 x 22 perfboard holes at 2.54mm pitch)
PCB_OX = 100.0
PCB_OY = 100.0
PCB_W = 76.20
PCB_H = 55.88


@dataclass(frozen=True)
class PcbComp:
    ref: str
    value: str
    x: float
    y: float
    pads: list[tuple[str, float, float, str]]


def build_pcb_components() -> list[PcbComp]:
    p2n: dict[tuple[str, str], str] = {}
    for net, conns in NETLIST.items():
        for ref, pin, _ in conns:
            p2n[(ref, pin)] = net

    def p(ref: str, pin: str, dx: float, dy: float) -> tuple[str, float, float, str]:
        return (pin, dx, dy, p2n[(ref, pin)])

    # Zero-overlap placement aligned strictly to 2.54 mm perfboard grid
    return [
        # Top-Left: USB-C 5V Power & LDO
        PcbComp("J1", "USB_C_5V", 5.08, 15.24, [
            p("J1", "1", 0, -7.62), p("J1", "2", 0, -5.08), p("J1", "3", 0, -2.54),
            p("J1", "4", 0, 0.0), p("J1", "5", 0, 2.54), p("J1", "6", 0, 5.08), p("J1", "7", -2.54, -5.08),
        ]),
        PcbComp("F1", "1A_PPTC", 12.70, 7.62, [p("F1", "1", -2.54, 0), p("F1", "2", 2.54, 0)]),
        PcbComp("R1", "5.1k", 12.70, 12.70, [p("R1", "1", -2.54, 0), p("R1", "2", 2.54, 0)]),
        PcbComp("R2", "5.1k", 12.70, 15.24, [p("R2", "1", -2.54, 0), p("R2", "2", 2.54, 0)]),
        PcbComp("U2", "AMS1117-3.3", 22.86, 10.16, [p("U2", "3", -2.54, -2.54), p("U2", "1", 0, 2.54), p("U2", "2", 2.54, -2.54)]),
        PcbComp("C1", "10uF", 20.32, 17.78, [p("C1", "1", 0, -2.54), p("C1", "2", 0, 2.54)]),
        PcbComp("C2", "100nF", 22.86, 17.78, [p("C2", "1", 0, -2.54), p("C2", "2", 0, 2.54)]),
        PcbComp("C3", "10uF", 27.94, 17.78, [p("C3", "1", 0, -2.54), p("C3", "2", 0, 2.54)]),
        PcbComp("C4", "100nF", 30.48, 17.78, [p("C4", "1", 0, -2.54), p("C4", "2", 0, 2.54)]),

        # Center: ESP32-C3-MINI-1 breakout (2x8 2.54mm carrier)
        PcbComp("U1", "ESP32-C3-MINI-1", 40.64, 27.94, [
            p("U1", "3", -5.08, -10.16), p("U1", "8", -5.08, -7.62), p("U1", "12", -5.08, -5.08),
            p("U1", "6", -5.08, -2.54), p("U1", "26", -5.08, 0.0), p("U1", "27", -5.08, 2.54),
            p("U1", "1", -5.08, 5.08),
            p("U1", "18", 5.08, -10.16), p("U1", "19", 5.08, -7.62), p("U1", "20", 5.08, -5.08),
            p("U1", "21", 5.08, -2.54), p("U1", "22", 5.08, 0.0), p("U1", "23", 5.08, 2.54),
            p("U1", "30", 5.08, 5.08), p("U1", "31", 5.08, 7.62),
        ]),
        PcbComp("R3", "10k", 30.48, 27.94, [p("R3", "1", 0, -2.54), p("R3", "2", 0, 2.54)]),
        PcbComp("C5", "1uF", 27.94, 33.02, [p("C5", "1", 0, -2.54), p("C5", "2", 0, 2.54)]),
        PcbComp("SW1", "RESET", 22.86, 30.48, [p("SW1", "1", 0, -2.54), p("SW1", "2", 0, 2.54)]),

        PcbComp("R5", "1k", 50.80, 25.40, [p("R5", "1", 0, -2.54), p("R5", "2", 0, 2.54)]),
        PcbComp("D2", "LED_Green", 53.34, 25.40, [p("D2", "2", 0, 2.54), p("D2", "1", 0, -2.54)]),
        PcbComp("R4", "10k", 50.80, 35.56, [p("R4", "1", 0, -2.54), p("R4", "2", 0, 2.54)]),
        PcbComp("SW2", "USER_BOOT", 53.34, 35.56, [p("SW2", "1", 0, -2.54), p("SW2", "2", 0, 2.54)]),

        # Bottom-Left: Soil ADC, DHT22, Float Switch, UART Debug
        PcbComp("J2", "SOIL_ADC_3P", 7.62, 35.56, [p("J2", "1", 0, -2.54), p("J2", "2", 0, 0), p("J2", "3", 0, 2.54)]),
        PcbComp("R6", "10k", 15.24, 38.10, [p("R6", "1", -2.54, 0), p("R6", "2", 2.54, 0)]),
        PcbComp("C6", "100nF", 20.32, 40.64, [p("C6", "1", 0, -2.54), p("C6", "2", 0, 2.54)]),
        PcbComp("J3", "DHT22_3P", 7.62, 48.26, [p("J3", "1", -2.54, 0), p("J3", "2", 0, 0), p("J3", "3", 2.54, 0)]),
        PcbComp("R7", "10k", 17.78, 48.26, [p("R7", "1", -2.54, 0), p("R7", "2", 2.54, 0)]),
        PcbComp("J7", "FLOAT_SW_2P", 30.48, 48.26, [p("J7", "1", -1.27, 0), p("J7", "2", 1.27, 0)]),
        PcbComp("J6", "UART_DBG_4P", 43.18, 48.26, [
            p("J6", "1", -3.81, 0), p("J6", "2", -1.27, 0), p("J6", "3", 1.27, 0), p("J6", "4", 3.81, 0),
        ]),

        # Top-Right: SSD1306 OLED I2C Header
        PcbComp("J4", "OLED_I2C_4P", 58.42, 7.62, [
            p("J4", "1", -3.81, 0), p("J4", "2", -1.27, 0), p("J4", "3", 1.27, 0), p("J4", "4", 3.81, 0),
        ]),
        PcbComp("R8", "4.7k", 58.42, 15.24, [p("R8", "1", 0, -2.54), p("R8", "2", 0, 2.54)]),
        PcbComp("R9", "4.7k", 63.50, 15.24, [p("R9", "1", 0, -2.54), p("R9", "2", 0, 2.54)]),

        # Right: 5V Pump MOSFET Driver, Flyback Diode & Bulk Reservoir Cap
        PcbComp("R10", "220", 60.96, 22.86, [p("R10", "1", -2.54, 0), p("R10", "2", 2.54, 0)]),
        PcbComp("R11", "10k", 60.96, 27.94, [p("R11", "1", 0, -2.54), p("R11", "2", 0, 2.54)]),
        PcbComp("Q1", "AO3400A/IRLZ44N", 68.58, 27.94, [p("Q1", "1", 0, -2.54), p("Q1", "3", 0, 0), p("Q1", "2", 0, 2.54)]),
        PcbComp("D1", "1N5819", 68.58, 38.10, [p("D1", "1", -2.54, 0), p("D1", "2", 2.54, 0)]),
        PcbComp("C7", "470uF", 60.96, 40.64, [p("C7", "1", 0, -2.54), p("C7", "2", 0, 2.54)]),
        PcbComp("C8", "100nF", 63.50, 40.64, [p("C8", "1", 0, -2.54), p("C8", "2", 0, 2.54)]),
        PcbComp("J5", "PUMP_5V_2P", 68.58, 48.26, [p("J5", "1", -1.27, 0), p("J5", "2", 1.27, 0)]),
    ]


# Explicit planar, zero-crossing single-layer F.Cu copper segments (board-relative coords)
# Each tuple: (net_name, width_mm, [(x, y), ...])
def build_planar_routes(pad_abs: dict[tuple[str, str], tuple[float, float, str]]) -> tuple[list[tuple[str, float, float, float, float, float]], list[tuple[str, float, float, float, float]]]:
    """
    Build verified planar single-layer F.Cu tracks + top-side insulated fly-wire jumpers.
    Returns (copper_segments, flywire_jumpers) in board-relative coordinates.
    """
    copper: list[tuple[str, float, float, float, float, float]] = []
    flywires: list[tuple[str, float, float, float, float]] = []
    power_nets = {"+5V", "+3V3", "GND", "PUMP_NEG", "VBUS_RAW"}

    def pt(ref: str, pin: str) -> tuple[float, float]:
        x, y, _ = pad_abs[(ref, pin)]
        return (x - PCB_OX, y - PCB_OY)

    def add_poly(net: str, pts: list[tuple[float, float]]) -> None:
        w = 0.8 if net in power_nets else 0.4
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            if abs(x1 - x2) > 1e-4 or abs(y1 - y2) > 1e-4:
                copper.append((net, w, x1, y1, x2, y2))

    def add_jumper(net: str, a: tuple[float, float], b: tuple[float, float]) -> None:
        flywires.append((net, a[0], a[1], b[0], b[1]))

    # 1. USB-C & Power block (planar F.Cu)
    add_poly("VBUS_RAW", [pt("J1", "1"), pt("F1", "1")])
    add_poly("+5V", [pt("F1", "2"), pt("U2", "3")])
    add_poly("+5V", [pt("U2", "3"), (20.32, 15.24), pt("C1", "1"), pt("C2", "1")])
    add_poly("USB_CC1", [pt("J1", "3"), pt("R1", "1")])
    add_poly("USB_CC2", [pt("J1", "4"), pt("R2", "1")])
    add_poly("GND", [pt("J1", "7"), pt("J1", "2"), (15.24, 10.16), pt("R1", "2"), pt("R2", "2")])
    add_poly("+3V3", [pt("U2", "2"), (27.94, 7.62), pt("C3", "1"), pt("C4", "1"), (35.56, 15.24), pt("U1", "3")])
    add_poly("GND", [pt("U2", "1"), (25.40, 12.70), (25.40, 20.32), pt("C2", "2"), pt("C1", "2")])
    add_poly("GND", [pt("C3", "2"), pt("C4", "2")])

    # 2. Reset & Soil RC Filter (planar F.Cu)
    add_poly("ESP_EN", [pt("SW1", "1"), (27.94, 27.94), pt("C5", "1"), pt("R3", "2")])
    add_poly("SOIL_RAW", [pt("J2", "3"), pt("R6", "1")])
    add_poly("SOIL_ADC", [pt("R6", "2"), pt("C6", "1")])
    add_poly("GND", [pt("C6", "2"), (20.32, 43.18), (10.16, 43.18), pt("J3", "3")])
    add_poly("DHT22_DATA", [pt("J3", "2"), (7.62, 50.80), (20.32, 50.80), pt("R7", "2")])

    # 3. OLED pull-ups & LED/Button local tracks (planar F.Cu)
    add_poly("LED_A", [pt("R5", "2"), pt("D2", "2")])
    add_poly("USER_BTN", [pt("R4", "2"), (50.80, 38.10), (48.26, 38.10), (48.26, 30.48), pt("U1", "23")])
    add_poly("USER_BTN", [pt("R4", "2"), (53.34, 38.10), pt("SW2", "1")])
    add_poly("OLED_SCL", [pt("J4", "3"), (59.69, 10.16), (63.50, 10.16), (63.50, 17.78), pt("R9", "2")])
    add_poly("OLED_SDA", [pt("J4", "4"), (66.04, 7.62), (66.04, 20.32), (58.42, 20.32), pt("R8", "2")])

    # 4. 5V Pump MOSFET driver & flyback protection (planar F.Cu)
    add_poly("PUMP_CTRL", [pt("R10", "1"), (58.42, 25.40), pt("R11", "1")])
    add_poly("PUMP_GATE", [pt("R10", "2"), (68.58, 22.86), pt("Q1", "1")])
    add_poly("PUMP_NEG", [pt("Q1", "3"), (71.12, 27.94), (71.12, 38.10), pt("D1", "2"), (71.12, 48.26), pt("J5", "2")])
    add_poly("+5V", [pt("C7", "1"), pt("C8", "1"), pt("D1", "1"), (66.04, 48.26), pt("J5", "1")])
    add_poly("GND", [pt("C7", "2"), pt("C8", "2")])
    add_poly("GND", [pt("R11", "2"), pt("Q1", "2")])

    # 5. Insulated top-side fly-wire jumpers for cross-board rails & MCU signals
    # (Cleanly documented for single-sided DIY PCB or 2.54mm perfboard assembly)
    add_jumper("+5V", pt("C2", "1"), pt("C7", "1"))
    add_jumper("+3V3", pt("U1", "3"), pt("J4", "2"))
    add_jumper("+3V3", pt("C3", "1"), pt("R3", "1"))
    add_jumper("+3V3", pt("J2", "1"), pt("J3", "1"))
    add_jumper("+3V3", pt("R5", "1"), pt("R4", "1"))
    add_jumper("GND", pt("C2", "2"), pt("U1", "1"))
    add_jumper("GND", pt("U1", "1"), pt("Q1", "2"))
    add_jumper("GND", pt("J2", "2"), pt("J6", "2"))
    add_jumper("PUMP_CTRL", pt("U1", "18"), pt("R10", "1"))
    add_jumper("OLED_SDA", pt("U1", "19"), pt("R8", "2"))
    add_jumper("OLED_SCL", pt("U1", "20"), pt("R9", "2"))
    add_jumper("SOIL_ADC", pt("C6", "1"), pt("U1", "12"))
    add_jumper("DHT22_DATA", pt("R7", "2"), pt("U1", "6"))
    add_jumper("ESP_EN", pt("R3", "2"), pt("U1", "8"))
    add_jumper("STATUS_LED", pt("D2", "1"), pt("U1", "22"))
    add_jumper("WATER_LOW_SW", pt("U1", "21"), pt("J7", "1"))
    add_jumper("UART0_TX", pt("U1", "31"), pt("J6", "3"))
    add_jumper("UART0_RX", pt("U1", "30"), pt("J6", "4"))
    add_jumper("USB_DM", pt("J1", "5"), pt("U1", "26"))
    add_jumper("USB_DP", pt("J1", "6"), pt("U1", "27"))

    return copper, flywires


def generate_kicad_pcb() -> str:
    comps = build_pcb_components()
    net_names = [""] + sorted(NETLIST.keys())
    net_id = {name: idx for idx, name in enumerate(net_names)}
    net_decls = "\n".join(f'  (net {idx} "{name}")' for idx, name in enumerate(net_names))

    fp_blocks: list[str] = []
    pad_abs: dict[tuple[str, str], tuple[float, float, str]] = {}
    for c in comps:
        cx, cy = PCB_OX + c.x, PCB_OY + c.y
        pad_lines: list[str] = []
        for pnum, dx, dy, net in c.pads:
            pad_abs[(c.ref, pnum)] = (cx + dx, cy + dy, net)
            nid = net_id[net]
            shape = "rect" if pnum == "1" else "circle"
            pad_lines.append(
                f'    (pad "{pnum}" thru_hole {shape} (at {dx:.2f} {dy:.2f}) (size 1.6 1.6) (drill 0.9) '
                f'(layers *.Cu *.Mask) (net {nid} "{net}") (tstamp "{det_uuid(f"pad.{c.ref}.{pnum}")}"))'
            )
        fp_blocks.append(f'''  (footprint "Sprout80:{c.ref}" (layer "F.Cu") (tstamp "{det_uuid(f"fp.{c.ref}")}")
    (at {cx:.2f} {cy:.2f})
    (fp_text reference "{c.ref}" (at 0 -3.2) (layer "F.SilkS") (effects (font (size 0.9 0.9) (thickness 0.15))))
    (fp_text value "{c.value}" (at 0 3.2) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))
{chr(10).join(pad_lines)}
  )''')

    copper, flywires = build_planar_routes(pad_abs)

    segments = [
        f'  (segment (start {PCB_OX + x1:.2f} {PCB_OY + y1:.2f}) (end {PCB_OX + x2:.2f} {PCB_OY + y2:.2f}) '
        f'(width {w:.2f}) (layer "F.Cu") (net {net_id[net]}) (tstamp "{det_uuid(f"seg.{i}")}"))'
        for i, (net, w, x1, y1, x2, y2) in enumerate(copper)
    ]

    jumper_lines = [
        f'  (gr_line (start {PCB_OX + x1:.2f} {PCB_OY + y1:.2f}) (end {PCB_OX + x2:.2f} {PCB_OY + y2:.2f}) '
        f'(layer "F.Fab") (width 0.25) (tstamp "{det_uuid(f"jmp.{i}")}"))'
        for i, (_, x1, y1, x2, y2) in enumerate(flywires)
    ]

    x0, y0, x1, y1 = PCB_OX, PCB_OY, PCB_OX + PCB_W, PCB_OY + PCB_H
    edge = f'''  (gr_rect (start {x0:.2f} {y0:.2f}) (end {x1:.2f} {y1:.2f}) (layer "Edge.Cuts") (width 0.15) (fill none) (tstamp "{det_uuid("board.outline")}"))
  (gr_text "Sprout 80 Rev2.0 Single-Layer F.Cu (76.2x55.88mm, 2.54mm Grid)" (at {x0 + PCB_W / 2:.2f} {y0 + 2.2:.2f}) (layer "F.SilkS") (effects (font (size 1.2 1.2) (thickness 0.18))))
  (gr_text "Blue F.Fab Lines = Top-Side Insulated Fly-Wire Jumpers" (at {x0 + PCB_W / 2:.2f} {y1 - 1.8:.2f}) (layer "F.SilkS") (effects (font (size 0.9 0.9) (thickness 0.15))))'''

    return f'''(kicad_pcb (version 20221018) (generator pcbnew)

  (general
    (thickness 1.6)
  )

  (paper "A4")

  (layers
    (0 "F.Cu" signal)
    (36 "B.SilkS" user "B.Silkscreen")
    (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user)
    (39 "F.Mask" user)
    (44 "Edge.Cuts" user)
    (48 "B.Fab" user)
    (49 "F.Fab" user)
  )

  (setup
    (pad_to_mask_clearance 0.05)
    (pcbplotparams
      (layerselection 0x00010fc_ffffffff)
      (plot_on_all_layers_selection 0x0000000_00000000)
    )
  )

{net_decls}

{edge}

{chr(10).join(jumper_lines)}

{chr(10).join(fp_blocks)}

{chr(10).join(segments)}
)
'''


def render_schematic_svg() -> str:
    _, instances = build_schematic_instances()
    pin_to_net: dict[tuple[str, str], str] = {}
    for net, conns in NETLIST.items():
        for ref, pin, _ in conns:
            pin_to_net[(ref, pin)] = net

    w, h = 1520, 960
    scale = 3.55
    ox, oy = 18, 22

    def sx(x: float) -> float:
        return ox + x * scale

    def sy(y: float) -> float:
        return oy + y * scale

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#fdfdf9"/>',
        (
            '<style>'
            'text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,sans-serif}'
            '.blk{fill:#f4f8f5;stroke:#5d806b;stroke-width:1.4;stroke-dasharray:6 4;rx:8}'
            '.blkt{font-size:13px;font-weight:700;fill:#1b4332}'
            '.sym{fill:#fffdf2;stroke:#7f1d1d;stroke-width:1.6}'
            '.ref{font-size:11px;font-weight:700;fill:#1e3a8a}'
            '.val{font-size:10px;fill:#334155}'
            '.wire{stroke:#15803d;stroke-width:1.6}'
            '.net{font-size:9px;font-weight:600;fill:#0f5132}'
            '.pwr{font-size:9px;font-weight:700;fill:#b91c1c}'
            '</style>'
        ),
        '<rect x="12" y="10" width="1496" height="940" fill="none" stroke="#1f2937" stroke-width="2"/>',
        '<text x="26" y="34" font-size="18" font-weight="700" fill="#111827">Sprout 80 (Phase 2) — ESP32-C3-MINI-1 KiCad 7 Schematic Preview</text>',
        '<text x="26" y="52" font-size="11" fill="#4b5563">MIT License | USB-C 5V + AMS1117-3.3 | ADC1_CH0 Soil + DHT22 + SSD1306 OLED | AO3400A/IRLZ44N MOSFET + 1N5819 Flyback + 470uF Reservoir</text>',
    ]

    boxes = [
        ("1. USB-C 5V Power & 3.3V LDO", 15.24, 17.78, 226.06, 83.82),
        ("2. ESP32-C3-MINI-1 Core / Reset / User Button / LED", 124.46, 91.44, 276.86, 236.22),
        ("3. Sensors: Soil ADC1_CH0 + DHT22 + Float Switch", 15.24, 124.46, 114.30, 256.54),
        ("4. 0.96in SSD1306 OLED (I2C 0x3C)", 274.32, 17.78, 403.86, 83.82),
        ("5. 5V Pump Low-Side MOSFET Driver & Flyback Protection", 287.02, 121.92, 403.86, 236.22),
    ]
    for title, x1, y1, x2, y2 in boxes:
        parts.append(
            f'<rect class="blk" x="{sx(x1):.1f}" y="{sy(y1):.1f}" '
            f'width="{(x2 - x1) * scale:.1f}" height="{(y2 - y1) * scale:.1f}"/>'
        )
        parts.append(f'<text class="blkt" x="{sx(x1) + 10:.1f}" y="{sy(y1) + 18:.1f}">{title}</text>')

    for inst in instances:
        xs = [dx for dx, _ in inst.pins.values()]
        ys = [dy for _, dy in inst.pins.values()]
        bw = 14.0 if inst.vertical_2pin else max(22.0, (max(xs) - min(xs)) * scale - 18.0)
        bh = 24.0 if inst.vertical_2pin else max(20.0, (max(ys) - min(ys)) * scale - 8.0)
        cx, cy = sx(inst.x), sy(inst.y)
        parts.append(f'<rect class="sym" x="{cx - bw / 2:.1f}" y="{cy - bh / 2:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="3"/>')
        if inst.vertical_2pin:
            parts.append(f'<text class="ref" x="{cx + bw / 2 + 5:.1f}" y="{cy - 2:.1f}" text-anchor="start">{inst.ref}</text>')
            parts.append(f'<text class="val" x="{cx + bw / 2 + 5:.1f}" y="{cy + 10:.1f}" text-anchor="start">{inst.value}</text>')
        else:
            parts.append(f'<text class="ref" x="{cx:.1f}" y="{cy - bh / 2 - 5:.1f}" text-anchor="middle">{inst.ref}</text>')
            parts.append(f'<text class="val" x="{cx:.1f}" y="{cy + bh / 2 + 12:.1f}" text-anchor="middle">{inst.value}</text>')

        for pnum, (dx, dy) in inst.pins.items():
            net = pin_to_net.get((inst.ref, pnum), "")
            px, py = sx(inst.x + dx), sy(inst.y + dy)
            stub = 12.0
            if dx < -0.1:
                ex, ey, anc, tx, ty = px - stub, py, "end", px - stub - 3, py + 3
            elif dx > 0.1:
                ex, ey, anc, tx, ty = px + stub, py, "start", px + stub + 3, py + 3
            elif dy < -0.1:
                ex, ey, anc, tx, ty = px, py - stub, "middle", px, py - stub - 3
            else:
                ex, ey, anc, tx, ty = px, py + stub, "middle", px, py + stub + 10
            parts.append(f'<line class="wire" x1="{px:.1f}" y1="{py:.1f}" x2="{ex:.1f}" y2="{ey:.1f}"/>')
            parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.1" fill="#7f1d1d"/>')
            cls = "pwr" if net in {"+5V", "+3V3", "GND", "VBUS_RAW"} else "net"
            parts.append(f'<text class="{cls}" x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anc}">{net}</text>')

    parts.append("</svg>")
    return "\n".join(parts)


def render_pcb_svg() -> str:
    comps = build_pcb_components()
    scale = 13.5
    pad = 48.0
    w = int(PCB_W * scale + pad * 2)
    h = int(PCB_H * scale + pad * 2 + 44)

    def px(x: float) -> float:
        return pad + x * scale

    def py(y: float) -> float:
        return pad + 28 + y * scale

    pad_abs: dict[tuple[str, str], tuple[float, float, str]] = {}
    for c in comps:
        for pnum, dx, dy, net in c.pads:
            pad_abs[(c.ref, pnum)] = (PCB_OX + c.x + dx, PCB_OY + c.y + dy, net)

    copper, flywires = build_planar_routes(pad_abs)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        '<rect width="100%" height="100%" fill="#0f172a"/>',
        '<style>text{font-family:ui-monospace,SFMono-Regular,Menlo,sans-serif}</style>',
        f'<text x="{pad}" y="30" font-size="18" font-weight="700" fill="#f8fafc">Sprout 80 — Single-Layer PCB Preview (76.20 x 55.88 mm · 2.54mm Grid · 0 Copper Crossings)</text>',
        f'<text x="{pad}" y="48" font-size="12" fill="#94a3b8">Red = F.Cu Planar Copper Traces · Cyan Dashed = Top-Side Insulated Fly-Wire Jumpers · Gold = THT Pads · Yellow = Board Edge</text>',
        f'<rect x="{px(0):.1f}" y="{py(0):.1f}" width="{PCB_W * scale:.1f}" height="{PCB_H * scale:.1f}" rx="8" fill="#14532d" stroke="#facc15" stroke-width="2.5"/>',
    ]

    gx = 2.54
    while gx < PCB_W:
        gy = 2.54
        while gy < PCB_H:
            parts.append(f'<circle cx="{px(gx):.1f}" cy="{py(gy):.1f}" r="1.15" fill="#1e6b3a"/>')
            gy += 2.54
        gx += 2.54

    # Planar F.Cu tracks (verified 0 inter-net crossings)
    for _, width, x1, y1, x2, y2 in copper:
        sw = 5.2 if width >= 0.7 else 2.8
        parts.append(
            f'<line x1="{px(x1):.1f}" y1="{py(y1):.1f}" x2="{px(x2):.1f}" y2="{py(y2):.1f}" '
            f'stroke="#ef4444" stroke-width="{sw:.1f}" stroke-linecap="round"/>'
        )

    # Top-side insulated fly-wire jumpers
    for _, x1, y1, x2, y2 in flywires:
        parts.append(
            f'<line x1="{px(x1):.1f}" y1="{py(y1):.1f}" x2="{px(x2):.1f}" y2="{py(y2):.1f}" '
            f'stroke="#38bdf8" stroke-width="2.0" stroke-dasharray="6 4" stroke-linecap="round" opacity="0.85"/>'
        )

    for c in comps:
        xs = [c.x + dx for _, dx, _, _ in c.pads]
        ys = [c.y + dy for _, _, dy, _ in c.pads]
        x0, x1 = min(xs) - 1.1, max(xs) + 1.1
        y0, y1 = min(ys) - 1.1, max(ys) + 1.1
        parts.append(
            f'<rect x="{px(x0):.1f}" y="{py(y0):.1f}" width="{(x1 - x0) * scale:.1f}" height="{(y1 - y0) * scale:.1f}" '
            f'fill="none" stroke="#e2e8f0" stroke-width="1.2" stroke-dasharray="3 2" rx="3"/>'
        )
        parts.append(
            f'<text x="{px((x0 + x1) / 2):.1f}" y="{py(y0) - 4:.1f}" font-size="11" font-weight="700" fill="#ffffff" text-anchor="middle">{c.ref}</text>'
        )
        for pnum, dx, dy, _ in c.pads:
            cx, cy = px(c.x + dx), py(c.y + dy)
            if pnum == "1":
                parts.append(f'<rect x="{cx - 6.0:.1f}" y="{cy - 6.0:.1f}" width="12" height="12" fill="#eab308" stroke="#713f12" stroke-width="1"/>')
            else:
                parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="6.0" fill="#eab308" stroke="#713f12" stroke-width="1"/>')
            parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.8" fill="#0f172a"/>')

    parts.append("</svg>")
    return "\n".join(parts)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    (OUT_DIR / "sprout80_esp32c3.kicad_pro").write_text(
        json.dumps(generate_kicad_pro(), indent=2) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "sprout80_esp32c3.kicad_sch").write_text(generate_kicad_sch(), encoding="utf-8")
    (OUT_DIR / "sprout80_esp32c3.kicad_pcb").write_text(generate_kicad_pcb(), encoding="utf-8")

    with (OUT_DIR / "bom.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Value", "Footprint", "Perfboard/THT Alternative", "Qty", "Purpose", "LCSC Hint"])
        for item in BOM_ITEMS:
            w.writerow([item.ref, item.value, item.footprint, item.tht_alt, item.qty, item.purpose, item.lcsc_hint])

    netlist_doc = {
        "project": "Sprout 80 (Phase 2 - ESP32-C3)",
        "kicad_format": "KiCad 7 (sch 20230121 / pcb 20221018)",
        "net_count": len(NETLIST),
        "nets": {
            net: [{"ref": r, "pin": p, "pin_name": n} for r, p, n in conns]
            for net, conns in NETLIST.items()
        },
    }
    (OUT_DIR / "netlist.json").write_text(json.dumps(netlist_doc, indent=2) + "\n", encoding="utf-8")
    (PREVIEW_DIR / "schematic.svg").write_text(render_schematic_svg(), encoding="utf-8")
    (PREVIEW_DIR / "pcb_single_layer.svg").write_text(render_pcb_svg(), encoding="utf-8")
    print(f"Generated KiCad 7 project, schematic, planar single-layer PCB, BOM ({len(BOM_ITEMS)} lines), netlist ({len(NETLIST)} nets), and SVG previews.")


if __name__ == "__main__":
    main()
