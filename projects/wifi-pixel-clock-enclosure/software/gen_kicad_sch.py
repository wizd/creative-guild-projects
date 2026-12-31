#!/usr/bin/env python3
"""Generate a clean, ERC-compliant KiCad 8 schematic (guild16_clock.kicad_sch)
for GUILD 16 WiFi Pixel Clock (ESP32-S3 + 16x16 WS2812B + 5V/3A power stage).

All coordinates sit strictly on the 2.54 mm (100 mil) KiCad schematic grid.
Embedded lib_symbols make the file 100% self-contained in KiCad 8 without missing parts.
"""
from __future__ import annotations

import uuid
from pathlib import Path

NS = uuid.UUID("7e45d4a1-2026-4c23-9016-6775696c6431")


def uid(tag: str) -> str:
    return str(uuid.uuid5(NS, tag))


def fmt(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


class SchematicBuilder:
    def __init__(self) -> None:
        self.lib_symbols: list[str] = []
        self.elements: list[str] = []
        self.pwr_idx = 1

    # ------------------------------------------------------------------
    # Embedded KiCad 8 lib_symbol definitions (all pins on 2.54 mm grid)
    # ------------------------------------------------------------------
    def _pin(self, ptype: str, x: float, y: float, angle: int, length: float,
             name: str, num: str) -> str:
        return (
            f'        (pin {ptype} line (at {fmt(x)} {fmt(y)} {angle}) (length {fmt(length)})\n'
            f'          (name "{name}" (effects (font (size 1.016 1.016))))\n'
            f'          (number "{num}" (effects (font (size 1.016 1.016))))\n'
            f'        )'
        )

    def _rect(self, x1: float, y1: float, x2: float, y2: float, fill: str = "background") -> str:
        return (
            f'        (rectangle (start {fmt(x1)} {fmt(y1)}) (end {fmt(x2)} {fmt(y2)})\n'
            f'          (stroke (width 0.254) (type default))\n'
            f'          (fill (type {fill}))\n'
            f'        )'
        )

    def _poly(self, pts: list[tuple[float, float]], fill: str = "none") -> str:
        pstr = " ".join(f"(xy {fmt(x)} {fmt(y)})" for x, y in pts)
        return (
            f'        (polyline (pts {pstr})\n'
            f'          (stroke (width 0.254) (type default))\n'
            f'          (fill (type {fill}))\n'
            f'        )'
        )

    def define_lib_symbols(self) -> None:
        # Generic 2-pin horizontal passive (R, F, D) -> pins at (-5.08, 0) [1], (5.08, 0) [2]
        def two_pin_horiz(lib_id: str, ref: str, body: str, p1_name: str = "~", p2_name: str = "~",
                          p1_t: str = "passive", p2_t: str = "passive") -> str:
            return f'''    (symbol "{lib_id}" (pin_numbers hide) (pin_names (offset 0.254) hide) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "{ref}" (at 0 2.54 0) (effects (font (size 1.27 1.27))))
      (property "Value" "{lib_id.split(':')[-1]}" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 -5.08 0) (effects (font (size 1.016 1.016)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (symbol "{lib_id.split(':')[-1]}_0_1"
{body}
      )
      (symbol "{lib_id.split(':')[-1]}_1_1"
{self._pin(p1_t, -5.08, 0, 0, 2.54, p1_name, "1")}
{self._pin(p2_t, 5.08, 0, 180, 2.54, p2_name, "2")}
      )
    )'''

        # Generic 2-pin vertical passive (C, C_Polarized, R_V, TVS, LED, SW) -> pins at (0, 5.08) [1], (0, -5.08) [2]
        def two_pin_vert(lib_id: str, ref: str, body: str, p1_name: str = "~", p2_name: str = "~") -> str:
            short = lib_id.split(":")[-1]
            return f'''    (symbol "{lib_id}" (pin_numbers hide) (pin_names (offset 0.254) hide) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "{ref}" (at 2.54 1.27 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Value" "{short}" (at 2.54 -1.27 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (symbol "{short}_0_1"
{body}
      )
      (symbol "{short}_1_1"
{self._pin("passive", 0, 5.08, 270, 2.54, p1_name, "1")}
{self._pin("passive", 0, -5.08, 90, 2.54, p2_name, "2")}
      )
    )'''

        self.lib_symbols.append(two_pin_horiz("Device:R", "R", self._rect(-2.54, 1.016, 2.54, -1.016)))
        self.lib_symbols.append(two_pin_vert("Device:R_V", "R", self._rect(-1.016, 2.54, 1.016, -2.54)))
        self.lib_symbols.append(two_pin_horiz(
            "Device:Polyfuse", "F",
            self._rect(-2.54, 1.016, 2.54, -1.016) + "\n" +
            self._poly([(-2.0, -1.6), (-1.0, -1.6), (1.0, 1.6), (2.0, 1.6)])
        ))
        self.lib_symbols.append(two_pin_horiz(
            "Device:D_Schottky", "D",
            self._poly([(-1.27, 1.27), (-1.27, -1.27), (1.27, 0), (-1.27, 1.27)], "outline") + "\n" +
            self._poly([(1.27, 1.27), (1.27, -1.27)]),
            p1_name="A", p2_name="K"
        ))
        self.lib_symbols.append(two_pin_vert(
            "Device:C", "C",
            self._poly([(-1.778, 0.762), (1.778, 0.762)]) + "\n" +
            self._poly([(-1.778, -0.762), (1.778, -0.762)])
        ))
        self.lib_symbols.append(two_pin_vert(
            "Device:C_Polarized", "C",
            self._rect(-1.778, 1.27, 1.778, 0.508, "none") + "\n" +
            self._rect(-1.778, -0.508, 1.778, -1.27, "outline")
        ))
        self.lib_symbols.append(two_pin_vert(
            "Device:D_TVS", "D",
            self._poly([(-1.27, 1.27), (1.27, 1.27), (0, -1.27), (-1.27, 1.27)], "outline") + "\n" +
            self._poly([(-1.524, -1.27), (1.524, -1.27)]),
            p1_name="K", p2_name="A"
        ))
        self.lib_symbols.append(two_pin_vert(
            "Device:LED", "D",
            self._poly([(-1.27, 1.27), (1.27, 1.27), (0, -1.27), (-1.27, 1.27)], "outline") + "\n" +
            self._poly([(-1.27, -1.27), (1.27, -1.27)]),
            p1_name="A", p2_name="K"
        ))
        self.lib_symbols.append(two_pin_vert(
            "Switch:SW_Push", "SW",
            self._poly([(0, 2.54), (0, 1.27)]) + "\n" +
            self._poly([(0, -2.54), (0, -1.27)]) + "\n" +
            self._poly([(0, 1.27), (-1.778, -1.016)])
        ))

        # P-Channel MOSFET (AO3407A): pin1=G (0,-5.08), pin2=D (-5.08,0), pin3=S (5.08,0)
        self.lib_symbols.append(f'''    (symbol "Device:Q_PMOS_GDS" (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "Q" (at 0 3.81 0) (effects (font (size 1.27 1.27))))
      (property "Value" "AO3407A" (at 0 2.032 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (symbol "Q_PMOS_GDS_0_1"
{self._rect(-2.54, 1.778, 2.54, -2.54)}
      )
      (symbol "Q_PMOS_GDS_1_1"
{self._pin("input", 0, -5.08, 90, 2.54, "G", "1")}
{self._pin("passive", -5.08, 0, 0, 2.54, "D", "2")}
{self._pin("passive", 5.08, 0, 180, 2.54, "S", "3")}
      )
    )''')

        # Power symbols (+5V, +3V3, +5V_IN, VBUS_USB, GND, PWR_FLAG)
        for pwr_name, y_dir in [
            ("+5V", -2.54), ("+3V3", -2.54), ("+5V_IN", -2.54), ("VBUS_USB", -2.54),
        ]:
            self.lib_symbols.append(f'''    (symbol "power:{pwr_name}" (power) (pin_numbers hide) (pin_names (offset 0) hide) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.016 1.016)) hide))
      (property "Value" "{pwr_name}" (at 0 2.54 0) (effects (font (size 1.143 1.143))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (symbol "{pwr_name}_0_1"
{self._poly([(0, 0), (0, 1.27)])}
{self._poly([(-1.016, 1.27), (1.016, 1.27)])}
      )
      (symbol "{pwr_name}_1_1"
{self._pin("power_in", 0, 0, 90, 0, pwr_name, "1")}
      )
    )''')

        self.lib_symbols.append(f'''    (symbol "power:GND" (power) (pin_numbers hide) (pin_names (offset 0) hide) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "#PWR" (at 0 -3.81 0) (effects (font (size 1.016 1.016)) hide))
      (property "Value" "GND" (at 0 -3.048 0) (effects (font (size 1.143 1.143))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (symbol "GND_0_1"
{self._poly([(0, 0), (0, -1.27)])}
{self._poly([(-1.27, -1.27), (1.27, -1.27), (0, -2.54), (-1.27, -1.27)])}
      )
      (symbol "GND_1_1"
{self._pin("power_in", 0, 0, 270, 0, "GND", "1")}
      )
    )''')

        self.lib_symbols.append(f'''    (symbol "power:PWR_FLAG" (power) (pin_numbers hide) (pin_names (offset 0) hide) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.016 1.016)) hide))
      (property "Value" "PWR_FLAG" (at 0 3.048 0) (effects (font (size 1.016 1.016))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (symbol "PWR_FLAG_0_1"
{self._poly([(0, 0), (0, 1.27), (-1.016, 2.032), (0, 2.794), (1.016, 2.032), (0, 1.27)])}
      )
      (symbol "PWR_FLAG_1_1"
{self._pin("power_out", 0, 0, 90, 0, "pwr", "1")}
      )
    )''')

        # Generic Box Connectors (2, 3, 4 pin right-exiting or left-exiting)
        def make_conn(lib_id: str, pin_specs: list[tuple[str, str, float]], side: str = "right") -> str:
            short = lib_id.split(":")[-1]
            h = max(2.54, (len(pin_specs) - 1) * 2.54 / 2 + 2.54)
            px = 7.62 if side == "right" else -7.62
            ang = 180 if side == "right" else 0
            pins_s = "\n".join(
                self._pin("passive", px, py, ang, 2.54, pname, pnum)
                for pnum, pname, py in pin_specs
            )
            return f'''    (symbol "{lib_id}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "J" (at 0 {fmt(h + 1.5)} 0) (effects (font (size 1.27 1.27))))
      (property "Value" "{short}" (at 0 {fmt(-h - 1.5)} 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (symbol "{short}_0_1"
{self._rect(-5.08, h, 5.08, -h)}
      )
      (symbol "{short}_1_1"
{pins_s}
      )
    )'''

        self.lib_symbols.append(make_conn("Connector:Barrel_Jack", [("1", "V+", 2.54), ("2", "GND", -2.54)], "right"))
        self.lib_symbols.append(make_conn("Connector_Generic:Conn_01x02", [("1", "P1", 2.54), ("2", "P2", -2.54)], "left"))
        self.lib_symbols.append(make_conn("Connector_Generic:Conn_01x03", [("1", "+5V", 2.54), ("2", "DIN", 0.0), ("3", "GND", -2.54)], "left"))
        self.lib_symbols.append(make_conn("Connector_Generic:Conn_01x04_UART", [("1", "3V3", 5.08), ("2", "TX", 2.54), ("3", "RX", 0.0), ("4", "GND", -2.54)], "left"))
        self.lib_symbols.append(make_conn("Connector_Generic:Conn_01x04_I2C", [("1", "3V3", 5.08), ("2", "SDA", 2.54), ("3", "SCL", 0.0), ("4", "GND", -2.54)], "left"))

        # USB-C 16P Receptacle (simplified schematic symbol with pins on right)
        self.lib_symbols.append(make_conn(
            "Connector:USB_C_Receptacle_USB2.0_16P",
            [("A4", "VBUS", 7.62), ("A6", "D+", 5.08), ("A7", "D-", 2.54),
             ("A5", "CC1", 0.0), ("B5", "CC2", -2.54), ("A1", "GND", -5.08), ("S1", "SHIELD", -7.62)],
            "right"
        ))

        # AMS1117-3.3 LDO (U2): pin3=VI (-7.62, 2.54), pin2=VO (7.62, 2.54), pin1=GND (0, -7.62)
        self.lib_symbols.append(f'''    (symbol "Regulator_Linear:AMS1117-3.3" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "U" (at 0 6.35 0) (effects (font (size 1.27 1.27))))
      (property "Value" "AMS1117-3.3" (at 0 -10.16 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (symbol "AMS1117-3.3_0_1"
{self._rect(-5.08, 5.08, 5.08, -5.08)}
      )
      (symbol "AMS1117-3.3_1_1"
{self._pin("power_in", -7.62, 2.54, 0, 2.54, "VI", "3")}
{self._pin("power_out", 7.62, 2.54, 180, 2.54, "VO", "2")}
{self._pin("power_in", 0, -7.62, 90, 2.54, "GND", "1")}
      )
    )''')

        # SN74AHCT1G125DBVR (U3): 1=~OE, 2=A, 3=GND, 4=Y, 5=VCC
        self.lib_symbols.append(f'''    (symbol "74xGxx:SN74AHCT1G125" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "U" (at 0 8.89 0) (effects (font (size 1.27 1.27))))
      (property "Value" "SN74AHCT1G125" (at 0 -8.89 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (symbol "SN74AHCT1G125_0_1"
{self._rect(-5.08, 5.08, 5.08, -5.08)}
      )
      (symbol "SN74AHCT1G125_1_1"
{self._pin("input", -7.62, 2.54, 0, 2.54, "A", "2")}
{self._pin("input", -7.62, -2.54, 0, 2.54, "~OE", "1")}
{self._pin("tri_state", 7.62, 0, 180, 2.54, "Y", "4")}
{self._pin("power_in", 0, 7.62, 270, 2.54, "VCC", "5")}
{self._pin("power_in", 0, -7.62, 90, 2.54, "GND", "3")}
      )
    )''')

        # USBLC6-2SC6 ESD Protection (U4): 1=I/O1, 2=GND, 3=I/O2, 4=I/O2, 5=VBUS, 6=I/O1
        self.lib_symbols.append(f'''    (symbol "Power_Protection:USBLC6-2SC6" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "U" (at 0 8.89 0) (effects (font (size 1.27 1.27))))
      (property "Value" "USBLC6-2SC6" (at 0 -8.89 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (symbol "USBLC6-2SC6_0_1"
{self._rect(-5.08, 5.08, 5.08, -5.08)}
      )
      (symbol "USBLC6-2SC6_1_1"
{self._pin("bidirectional", -7.62, 2.54, 0, 2.54, "IO1", "1")}
{self._pin("bidirectional", -7.62, -2.54, 0, 2.54, "IO2", "3")}
{self._pin("bidirectional", 7.62, 2.54, 180, 2.54, "IO1", "6")}
{self._pin("bidirectional", 7.62, -2.54, 180, 2.54, "IO2", "4")}
{self._pin("power_in", 0, 7.62, 270, 2.54, "VBUS", "5")}
{self._pin("power_in", 0, -7.62, 90, 2.54, "GND", "2")}
      )
    )''')

        # ESP32-S3-WROOM-1-N8R2 (U1)
        esp_left = [
            ("2", "3V3", "power_in", 12.7),
            ("3", "EN", "input", 7.62),
            ("27", "GPIO0/BOOT", "bidirectional", 2.54),
            ("13", "GPIO19/USB_D-", "bidirectional", -2.54),
            ("14", "GPIO20/USB_D+", "bidirectional", -5.08),
            ("1", "GND", "power_in", -10.16),
            ("41", "EP_GND", "power_in", -12.7),
        ]
        esp_right = [
            ("4", "GPIO4/LED_TX", "bidirectional", 12.7),
            ("38", "GPIO2/STAT_LED", "bidirectional", 7.62),
            ("12", "GPIO8/I2C_SDA", "bidirectional", 2.54),
            ("17", "GPIO9/I2C_SCL", "bidirectional", 0.0),
            ("37", "TXD0/GPIO43", "bidirectional", -5.08),
            ("36", "RXD0/GPIO44", "bidirectional", -7.62),
            ("40", "GND2", "power_in", -12.7),
        ]
        esp_pins = "\n".join(
            [self._pin(t, -17.78, y, 0, 2.54, name, num) for num, name, t, y in esp_left] +
            [self._pin(t, 17.78, y, 180, 2.54, name, num) for num, name, t, y in esp_right]
        )
        self.lib_symbols.append(f'''    (symbol "RF_Module:ESP32-S3-WROOM-1" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "U" (at 0 17.78 0) (effects (font (size 1.27 1.27))))
      (property "Value" "ESP32-S3-WROOM-1-N8R2" (at 0 -17.78 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.016 1.016)) hide))
      (symbol "ESP32-S3-WROOM-1_0_1"
{self._rect(-15.24, 15.24, 15.24, -15.24)}
      )
      (symbol "ESP32-S3-WROOM-1_1_1"
{esp_pins}
      )
    )''')

    # ------------------------------------------------------------------
    # Placement helpers (note KiCad schematic Y increases downward,
    # while lib_symbol Y increases upward -> world_y = sym_y - pin_y)
    # ------------------------------------------------------------------
    def add_sym(self, lib_id: str, ref: str, val: str, x: float, y: float,
                fp: str = "", lcsc: str = "", mfr: str = "", in_bom: str = "yes",
                pin_nums: list[str] | None = None) -> None:
        suid = uid(f"sym:{ref}:{x}:{y}")
        pins_block = ""
        if pin_nums:
            pins_block = "\n" + "\n".join(
                f'    (pin "{n}" (uuid "{uid(f"pin:{ref}:{n}:{x}:{y}")}"))' for n in pin_nums
            )
        extra_props = ""
        if lcsc:
            extra_props += f'\n    (property "LCSC" "{lcsc}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) hide))'
        if mfr:
            extra_props += f'\n    (property "MFR_PN" "{mfr}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) hide))'

        # Place Reference & Value cleanly near symbol without overlap
        if lib_id in ("Device:C", "Device:C_Polarized", "Device:R_V", "Device:D_TVS", "Device:LED", "Switch:SW_Push"):
            rx, ry = x + 3.0, y - 1.27
            vx, vy = x + 3.0, y + 1.27
            ref_prop = f'    (property "Reference" "{ref}" (at {fmt(rx)} {fmt(ry)} 0) (effects (font (size 1.27 1.27)) (justify left)))'
            val_prop = f'    (property "Value" "{val}" (at {fmt(vx)} {fmt(vy)} 0) (effects (font (size 1.27 1.27)) (justify left)))'
        else:
            ry = y - 3.81 if not lib_id.startswith("power:") else y
            vy = y + 3.81 if not lib_id.startswith("power:") else (y - 2.54 if "GND" not in lib_id else y + 3.5)
            if lib_id == "RF_Module:ESP32-S3-WROOM-1":
                ry, vy = y - 17.78, y + 17.78
            elif lib_id.startswith(("Regulator_Linear:", "74xGxx:", "Power_Protection:", "Connector")):
                ry, vy = y - 9.5, y + 9.5
            hide_flag = " hide" if lib_id.startswith("power:") else ""
            ref_prop = f'    (property "Reference" "{ref}" (at {fmt(x)} {fmt(ry)} 0) (effects (font (size 1.27 1.27)){hide_flag}))'
            val_prop = f'    (property "Value" "{val}" (at {fmt(x)} {fmt(vy)} 0) (effects (font (size 1.27 1.27))))'

        self.elements.append(f'''  (symbol (lib_id "{lib_id}") (at {fmt(x)} {fmt(y)} 0) (unit 1)
    (exclude_from_sim no) (in_bom {in_bom}) (on_board {in_bom}) (dnp no)
    (uuid "{suid}")
{ref_prop}
{val_prop}
    (property "Footprint" "{fp}" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) hide))
    (property "Datasheet" "~" (at {fmt(x)} {fmt(y)} 0) (effects (font (size 1.016 1.016)) hide)){extra_props}{pins_block}
    (instances (project "guild16_clock" (path "/{uid("root")}" (reference "{ref}") (unit 1))))
  )''')

    def add_pwr(self, name: str, x: float, y: float) -> None:
        prefix = "#FLG" if name == "PWR_FLAG" else "#PWR"
        ref = f"{prefix}{self.pwr_idx:02d}"
        self.pwr_idx += 1
        self.add_sym(f"power:{name}", ref, name, x, y, in_bom="no", pin_nums=["1"])

    def add_wire(self, x1: float, y1: float, x2: float, y2: float) -> None:
        if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
            return
        self.elements.append(
            f'  (wire (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)}))\n'
            f'    (stroke (width 0) (type default))\n'
            f'    (uuid "{uid(f"w:{x1}:{y1}:{x2}:{y2}:{len(self.elements)}")}")\n'
            f'  )'
        )

    def add_junc(self, x: float, y: float) -> None:
        self.elements.append(
            f'  (junction (at {fmt(x)} {fmt(y)}) (diameter 0) (color 0 0 0 0)\n'
            f'    (uuid "{uid(f"j:{x}:{y}:{len(self.elements)}")}")\n'
            f'  )'
        )

    def add_label(self, name: str, x: float, y: float, angle: int = 0) -> None:
        self.elements.append(
            f'  (global_label "{name}" (shape bidirectional) (at {fmt(x)} {fmt(y)} {angle}) (fields_autoplaced yes)\n'
            f'    (effects (font (size 1.27 1.27)) (justify {"right" if angle == 180 else "left"}))\n'
            f'    (uuid "{uid(f"gl:{name}:{x}:{y}:{len(self.elements)}")}")\n'
            f'  )'
        )

    def add_box(self, title: str, x1: float, y1: float, x2: float, y2: float) -> None:
        self.elements.append(
            f'  (rectangle (start {fmt(x1)} {fmt(y1)}) (end {fmt(x2)} {fmt(y2)})\n'
            f'    (stroke (width 0.254) (type dash) (color 45 100 135 1))\n'
            f'    (fill (type none))\n'
            f'    (uuid "{uid(f"box:{title}")}")\n'
            f'  )'
        )
        self.elements.append(
            f'  (text "{title}" (exclude_from_sim no) (at {fmt(x1 + 2.54)} {fmt(y1 + 3.81)} 0)\n'
            f'    (effects (font (size 2.032 2.032) bold) (justify left))\n'
            f'    (uuid "{uid(f"txt:{title}")}")\n'
            f'  )'
        )

    def add_note(self, text: str, x: float, y: float) -> None:
        self.elements.append(
            f'  (text "{text}" (exclude_from_sim no) (at {fmt(x)} {fmt(y)} 0)\n'
            f'    (effects (font (size 1.27 1.27)) (justify left))\n'
            f'    (uuid "{uid(f"note:{x}:{y}:{len(self.elements)}")}")\n'
            f'  )'
        )

    def build(self) -> str:
        self.define_lib_symbols()

        # ==============================================================
        # SECTION 1: POWER ENTRY, PROTECTION & 3.3V LDO (Top-Left)
        # ==============================================================
        self.add_box("1. POWER ENTRY (5V/3A DC JACK), PROTECTION & 3.3V LDO", 15.24, 15.24, 198.12, 121.92)

        # J1 DC 5.5x2.1mm Barrel Jack (pins: 1=V+ at (33.02, 43.18), 2=GND at (33.02, 48.26))
        self.add_sym("Connector:Barrel_Jack", "J1", "DC_5.5x2.1_5V3A", 25.4, 45.72,
                     fp="Connector_BarrelJack:BarrelJack_PanelMount_M8_5.5x2.1",
                     lcsc="C319134", mfr="DC-022B-5.5x2.1-M8", pin_nums=["1", "2"])
        self.add_wire(33.02, 48.26, 38.1, 48.26)
        self.add_wire(38.1, 48.26, 38.1, 55.88)
        self.add_pwr("GND", 38.1, 55.88)
        self.add_pwr("PWR_FLAG", 38.1, 55.88)

        # +5V_IN node -> F1 (3A PTC) -> Q1 (AO3407A reverse polarity P-MOS) -> +5V
        self.add_wire(33.02, 43.18, 43.18, 43.18)
        self.add_pwr("+5V_IN", 43.18, 43.18)
        self.add_pwr("PWR_FLAG", 43.18, 43.18)
        self.add_junc(43.18, 43.18)
        self.add_wire(43.18, 43.18, 48.26, 43.18)

        # F1: center (53.34, 43.18), pin1=(48.26,43.18), pin2=(58.42,43.18)
        self.add_sym("Device:Polyfuse", "F1", "3A_PTC_1812", 53.34, 43.18,
                     fp="Fuse:Fuse_1812_4532Metric", lcsc="C70080", mfr="SMD1812P300TF", pin_nums=["1", "2"])
        self.add_wire(58.42, 43.18, 68.58, 43.18)

        # Q1: AO3407A P-MOSFET center (73.66, 43.18), pin2=D=(68.58,43.18), pin3=S=(78.74,43.18), pin1=G=(73.66,48.26)
        self.add_sym("Device:Q_PMOS_GDS", "Q1", "AO3407A", 73.66, 43.18,
                     fp="Package_TO_SOT_SMD:SOT-23", lcsc="C15127", mfr="AO3407A", pin_nums=["1", "2", "3"])
        # Gate pull-down R11 (100k) to GND: center (73.66, 55.88), pin1=(73.66,50.8), pin2=(73.66,60.96)
        self.add_wire(73.66, 48.26, 73.66, 50.8)
        self.add_sym("Device:R_V", "R11", "100k", 73.66, 55.88,
                     fp="Resistor_SMD:R_0603_1608Metric", lcsc="C25803", mfr="RC0603FR-07100KL", pin_nums=["1", "2"])
        self.add_pwr("GND", 73.66, 60.96)

        # Protected +5V main rail bus from x=78.74 to x=134.62 at y=43.18
        self.add_wire(78.74, 43.18, 134.62, 43.18)
        self.add_pwr("+5V", 86.36, 43.18)
        self.add_pwr("PWR_FLAG", 86.36, 43.18)
        self.add_junc(86.36, 43.18)

        # D1: SMBJ5.0A TVS clamp at x=96.52
        self.add_junc(96.52, 43.18)
        self.add_wire(96.52, 43.18, 96.52, 50.8)
        self.add_sym("Device:D_TVS", "D1", "SMBJ5.0A", 96.52, 55.88,
                     fp="Diode_SMD:D_SMB", lcsc="C85364", mfr="SMBJ5.0A", pin_nums=["1", "2"])
        self.add_pwr("GND", 96.52, 60.96)

        # C1: 1000uF/10V electrolytic bulk cap at x=109.22
        self.add_junc(109.22, 43.18)
        self.add_wire(109.22, 43.18, 109.22, 50.8)
        self.add_sym("Device:C_Polarized", "C1", "1000uF_10V", 109.22, 55.88,
                     fp="Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", lcsc="C134789", mfr="ECA1AM102", pin_nums=["1", "2"])
        self.add_pwr("GND", 109.22, 60.96)

        # C2: 100nF ceramic bypass at x=121.92
        self.add_junc(121.92, 43.18)
        self.add_wire(121.92, 43.18, 121.92, 50.8)
        self.add_sym("Device:C", "C2", "100nF", 121.92, 55.88,
                     fp="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663", mfr="CL10B104KB8NNNC", pin_nums=["1", "2"])
        self.add_pwr("GND", 121.92, 60.96)

        # Power ORing: D4 (SS14) from +5V -> LDO_IN, D3 (SS14) from VBUS_USB -> LDO_IN
        # so USB-C initial flashing powers ESP32 without back-feeding 16x16 LED matrix!
        self.add_sym("Device:D_Schottky", "D4", "SS14", 139.7, 43.18,
                     fp="Diode_SMD:D_SMA", lcsc="C2480", mfr="SS14", pin_nums=["1", "2"])
        # D3 from VBUS_USB at (139.7, 55.88)
        self.add_pwr("VBUS_USB", 132.08, 55.88)
        self.add_wire(132.08, 55.88, 134.62, 55.88)
        self.add_sym("Device:D_Schottky", "D3", "SS14", 139.7, 55.88,
                     fp="Diode_SMD:D_SMA", lcsc="C2480", mfr="SS14", pin_nums=["1", "2"])
        self.add_wire(144.78, 43.18, 149.86, 43.18)
        self.add_wire(144.78, 55.88, 149.86, 55.88)
        self.add_wire(149.86, 55.88, 149.86, 43.18)
        self.add_junc(149.86, 43.18)
        self.add_junc(149.86, 55.88)
        self.add_wire(149.86, 55.88, 149.86, 63.50)
        self.add_sym("Device:C", "C4", "100nF", 149.86, 68.58,
                     fp="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663", mfr="CL10B104KB8NNNC", pin_nums=["1", "2"])
        self.add_pwr("GND", 149.86, 73.66)

        # LDO Input caps C3 (10uF) & C4 (100nF) + U2 AMS1117-3.3 at (167.64, 45.72)
        # U2 pins: VI=(160.02, 43.18), VO=(175.26, 43.18), GND=(167.64, 53.34)
        self.add_wire(149.86, 43.18, 160.02, 43.18)
        self.add_junc(154.94, 43.18)
        self.add_wire(154.94, 43.18, 154.94, 50.8)
        self.add_sym("Device:C", "C3", "10uF", 154.94, 55.88,
                     fp="Capacitor_SMD:C_0805_2012Metric", lcsc="C15850", mfr="CL21A106KAYNNNE", pin_nums=["1", "2"])
        self.add_pwr("GND", 154.94, 60.96)

        self.add_sym("Regulator_Linear:AMS1117-3.3", "U2", "AMS1117-3.3", 167.64, 45.72,
                     fp="Package_TO_SOT_SMD:SOT-223-3_TabPin2", lcsc="C6186", mfr="AMS1117-3.3", pin_nums=["1", "2", "3"])
        self.add_wire(167.64, 53.34, 167.64, 60.96)
        self.add_pwr("GND", 167.64, 60.96)

        # +3V3 Output rail with C5 (22uF) and C6 (100nF) cleanly inside box
        self.add_wire(175.26, 43.18, 187.96, 43.18)
        self.add_pwr("+3V3", 177.80, 43.18)
        self.add_junc(177.80, 43.18)
        self.add_wire(177.80, 43.18, 177.80, 50.8)
        self.add_sym("Device:C", "C5", "22uF", 177.80, 55.88,
                     fp="Capacitor_SMD:C_0805_2012Metric", lcsc="C45783", mfr="CL21A226MAQNNNE", pin_nums=["1", "2"])
        self.add_pwr("GND", 177.80, 60.96)

        self.add_wire(187.96, 43.18, 187.96, 50.8)
        self.add_sym("Device:C", "C6", "100nF", 187.96, 55.88,
                     fp="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663", mfr="CL10B104KB8NNNC", pin_nums=["1", "2"])
        self.add_pwr("GND", 187.96, 60.96)

        self.add_note("NOTE: External isolated 5V/3A adapter via M8 DC jack (or 50x27mm DC-DC bay).", 20.32, 91.44)
        self.add_note("D3/D4 power ORing prevents USB-C flashing from back-powering the 16x16 WS2812B panel.", 20.32, 96.52)
        self.add_note("Firmware caps LED current to 1800 mA default (max 2400 mA) within 5V/3A (15W) budget.", 20.32, 101.60)

        # ==============================================================
        # SECTION 2: USB-C INITIAL FLASH & ESD PROTECTION (Bottom-Left)
        # ==============================================================
        self.add_box("2. USB-C NATIVE SERIAL/JTAG INTERFACE (INITIAL FLASHING)", 15.24, 132.08, 198.12, 241.30)

        # J2 USB-C at (35.56, 177.80): right pins at x=43.18:
        # A4/VBUS=170.18, A6/D+=172.72, A7/D-=175.26, A5/CC1=177.80, B5/CC2=180.34, A1/GND=182.88, S1/SHIELD=185.42
        self.add_sym("Connector:USB_C_Receptacle_USB2.0_16P", "J2", "USB-C_16P", 35.56, 177.80,
                     fp="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", lcsc="C165948", mfr="TYPE-C-31-M-12",
                     pin_nums=["A4", "A6", "A7", "A5", "B5", "A1", "S1"])

        # VBUS_USB + PWR_FLAG
        self.add_wire(43.18, 170.18, 53.34, 170.18)
        self.add_pwr("VBUS_USB", 53.34, 170.18)
        self.add_pwr("PWR_FLAG", 53.34, 170.18)

        # CC1 (R4 5.1k) & CC2 (R5 5.1k)
        self.add_wire(43.18, 177.80, 58.42, 177.80)
        self.add_wire(58.42, 177.80, 58.42, 187.96)
        self.add_sym("Device:R_V", "R4", "5.1k", 58.42, 193.04,
                     fp="Resistor_SMD:R_0603_1608Metric", lcsc="C23186", mfr="RC0603FR-075K1L", pin_nums=["1", "2"])
        self.add_pwr("GND", 58.42, 198.12)

        self.add_wire(43.18, 180.34, 68.58, 180.34)
        self.add_wire(68.58, 180.34, 68.58, 187.96)
        self.add_sym("Device:R_V", "R5", "5.1k", 68.58, 193.04,
                     fp="Resistor_SMD:R_0603_1608Metric", lcsc="C23186", mfr="RC0603FR-075K1L", pin_nums=["1", "2"])
        self.add_pwr("GND", 68.58, 198.12)

        # GND & SHIELD
        self.add_wire(43.18, 182.88, 48.26, 182.88)
        self.add_wire(43.18, 185.42, 48.26, 185.42)
        self.add_wire(48.26, 182.88, 48.26, 190.50)
        self.add_junc(48.26, 185.42)
        self.add_pwr("GND", 48.26, 190.50)

        # U4 USBLC6-2SC6 ESD array at (96.52, 175.26):
        # pin1(IO1)=(88.90, 172.72), pin3(IO2)=(88.90, 177.80), pin6(IO1)=(104.14, 172.72), pin4(IO2)=(104.14, 177.80)
        # pin5(VBUS)=(96.52, 167.64), pin2(GND)=(96.52, 182.88)
        self.add_wire(43.18, 172.72, 88.90, 172.72)  # D+ -> IO1
        self.add_wire(43.18, 175.26, 81.28, 175.26)
        self.add_wire(81.28, 175.26, 81.28, 177.80)
        self.add_wire(81.28, 177.80, 88.90, 177.80)  # D- -> IO2

        self.add_sym("Power_Protection:USBLC6-2SC6", "U4", "USBLC6-2SC6", 96.52, 175.26,
                     fp="Package_TO_SOT_SMD:SOT-23-6", lcsc="C7519", mfr="USBLC6-2SC6",
                     pin_nums=["1", "2", "3", "4", "5", "6"])
        self.add_pwr("VBUS_USB", 96.52, 167.64)
        self.add_pwr("GND", 96.52, 182.88)

        # Series 22 ohm resistors R6 (D+) & R7 (D-)
        self.add_wire(104.14, 172.72, 114.30, 172.72)
        self.add_sym("Device:R", "R6", "22", 119.38, 172.72,
                     fp="Resistor_SMD:R_0603_1608Metric", lcsc="C23345", mfr="RC0603FR-0722RL", pin_nums=["1", "2"])
        self.add_wire(124.46, 172.72, 134.62, 172.72)
        self.add_label("USB_D_P", 134.62, 172.72, 0)

        self.add_wire(104.14, 177.80, 114.30, 177.80)
        self.add_sym("Device:R", "R7", "22", 119.38, 177.80,
                     fp="Resistor_SMD:R_0603_1608Metric", lcsc="C23345", mfr="RC0603FR-0722RL", pin_nums=["1", "2"])
        self.add_wire(124.46, 177.80, 134.62, 177.80)
        self.add_label("USB_D_N", 134.62, 177.80, 0)

        self.add_note("USB-C is used before closing the enclosure; post-assembly updates use OTA.", 20.32, 223.52)

        # ==============================================================
        # SECTION 3: ESP32-S3-WROOM-1 MCU CORE (Center)
        # ==============================================================
        self.add_box("3. ESP32-S3-WROOM-1-N8R2 MCU CORE, RESET/BOOT & DEBUG", 205.74, 15.24, 396.24, 165.10)

        # U1 centered at (289.56, 86.36)
        # Left pins (x=271.78): 3V3=73.66, EN=78.74, IO0=83.82, IO19=88.90, IO20=91.44, GND=96.52, EP_GND=99.06
        # Right pins (x=307.34): IO4=73.66, IO2=78.74, IO8=83.82, IO9=86.36, TXD0=91.44, RXD0=93.98, GND2=99.06
        self.add_sym("RF_Module:ESP32-S3-WROOM-1", "U1", "ESP32-S3-WROOM-1-N8R2", 289.56, 86.36,
                     fp="RF_Module:ESP32-S3-WROOM-1", lcsc="C2913202", mfr="ESP32-S3-WROOM-1-N8R2",
                     pin_nums=["1", "2", "3", "4", "12", "13", "14", "17", "27", "36", "37", "38", "40", "41"])

        # 3V3 rail & local decoupling C7 (10uF), C8 (100nF) well left of U1 global labels
        self.add_wire(271.78, 73.66, 215.90, 73.66)
        self.add_pwr("+3V3", 215.90, 73.66)
        self.add_junc(220.98, 73.66)
        self.add_wire(220.98, 73.66, 220.98, 81.28)
        self.add_sym("Device:C", "C7", "10uF", 220.98, 86.36,
                     fp="Capacitor_SMD:C_0805_2012Metric", lcsc="C15850", mfr="CL21A106KAYNNNE", pin_nums=["1", "2"])
        self.add_pwr("GND", 220.98, 91.44)

        self.add_junc(233.68, 73.66)
        self.add_wire(233.68, 73.66, 233.68, 81.28)
        self.add_sym("Device:C", "C8", "100nF", 233.68, 86.36,
                     fp="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663", mfr="CL10B104KB8NNNC", pin_nums=["1", "2"])
        self.add_pwr("GND", 233.68, 91.44)

        # CHIP_EN RC reset (R1 10k pull-up + C9 1uF + SW2 RESET)
        self.add_wire(271.78, 78.74, 261.62, 78.74)
        self.add_label("CHIP_EN", 261.62, 78.74, 180)
        # Put EN + BOOT circuits cleanly below U1 (y=116.84..152.40)
        self.add_pwr("+3V3", 220.98, 121.92)
        self.add_sym("Device:R_V", "R1", "10k", 220.98, 127.00,
                     fp="Resistor_SMD:R_0603_1608Metric", lcsc="C25804", mfr="RC0603FR-0710KL", pin_nums=["1", "2"])
        self.add_wire(220.98, 132.08, 241.30, 132.08)
        self.add_label("CHIP_EN", 220.98, 132.08, 180)
        self.add_junc(220.98, 132.08)
        self.add_junc(231.14, 132.08)
        self.add_wire(231.14, 132.08, 231.14, 137.16)
        self.add_sym("Device:C", "C9", "1uF", 231.14, 142.24,
                     fp="Capacitor_SMD:C_0603_1608Metric", lcsc="C15849", mfr="CL10A105KB8NNNC", pin_nums=["1", "2"])
        self.add_pwr("GND", 231.14, 147.32)
        self.add_wire(241.30, 132.08, 241.30, 137.16)
        self.add_sym("Switch:SW_Push", "SW2", "RESET", 241.30, 142.24,
                     fp="Button_Switch_SMD:SW_SPST_TS-1187A", lcsc="C318884", mfr="TS-1187A-B-A-B", pin_nums=["1", "2"])
        self.add_pwr("GND", 241.30, 147.32)

        # GPIO0 / BOOT pull-up R2 (10k) + SW1 (BOOT/WiFi Reset) + J6 optional button header
        self.add_wire(271.78, 83.82, 261.62, 83.82)
        self.add_label("BTN_BOOT", 261.62, 83.82, 180)

        self.add_pwr("+3V3", 261.62, 121.92)
        self.add_sym("Device:R_V", "R2", "10k", 261.62, 127.00,
                     fp="Resistor_SMD:R_0603_1608Metric", lcsc="C25804", mfr="RC0603FR-0710KL", pin_nums=["1", "2"])
        self.add_wire(261.62, 132.08, 281.94, 132.08)
        self.add_label("BTN_BOOT", 261.62, 132.08, 180)
        self.add_junc(261.62, 132.08)
        self.add_junc(271.78, 132.08)
        self.add_wire(271.78, 132.08, 271.78, 137.16)
        self.add_sym("Switch:SW_Push", "SW1", "BOOT_RST", 271.78, 142.24,
                     fp="Button_Switch_SMD:SW_SPST_TS-1187A", lcsc="C318884", mfr="TS-1187A-B-A-B", pin_nums=["1", "2"])
        self.add_pwr("GND", 271.78, 147.32)

        # J6 2-pin external button header at (289.56, 134.62), left pins at x=281.94: P1=132.08, P2=137.16
        self.add_sym("Connector_Generic:Conn_01x02", "J6", "EXT_BTN", 289.56, 134.62,
                     fp="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", lcsc="C492401", mfr="PH-1x2-2.54",
                     pin_nums=["1", "2"])
        self.add_wire(281.94, 137.16, 281.94, 147.32)
        self.add_pwr("GND", 281.94, 147.32)

        # USB D-/D+ labels on U1 left
        self.add_wire(271.78, 88.90, 261.62, 88.90)
        self.add_label("USB_D_N", 261.62, 88.90, 180)
        self.add_wire(271.78, 91.44, 261.62, 91.44)
        self.add_label("USB_D_P", 261.62, 91.44, 180)

        # U1 GND & EP_GND
        self.add_wire(271.78, 96.52, 266.70, 96.52)
        self.add_wire(271.78, 99.06, 266.70, 99.06)
        self.add_wire(266.70, 96.52, 266.70, 104.14)
        self.add_junc(266.70, 99.06)
        self.add_pwr("GND", 266.70, 104.14)
        self.add_wire(307.34, 99.06, 312.42, 99.06)
        self.add_wire(312.42, 99.06, 312.42, 104.14)
        self.add_pwr("GND", 312.42, 104.14)

        # U1 Right: GPIO4 -> LED_DATA_3V3
        self.add_wire(307.34, 73.66, 322.58, 73.66)
        self.add_label("LED_DATA_3V3", 322.58, 73.66, 0)

        # U1 Right: GPIO2 -> R3 (1k) -> D2 Status LED -> GND (spaced right of LED_DATA_3V3)
        self.add_wire(307.34, 78.74, 342.90, 78.74)
        self.add_sym("Device:R", "R3", "1k", 347.98, 78.74,
                     fp="Resistor_SMD:R_0603_1608Metric", lcsc="C21190", mfr="RC0603FR-071KL", pin_nums=["1", "2"])
        self.add_wire(353.06, 78.74, 358.14, 78.74)
        self.add_wire(358.14, 78.74, 358.14, 83.82)
        self.add_sym("Device:LED", "D2", "STATUS_GRN", 358.14, 88.90,
                     fp="LED_SMD:LED_0603_1608Metric", lcsc="C72043", mfr="19-217/GHC-YR1S2/3T", pin_nums=["1", "2"])
        self.add_pwr("GND", 358.14, 93.98)

        # U1 Right: I2C SDA/SCL + direct pull-ups R9/R10 on J5 header wires
        self.add_wire(307.34, 83.82, 322.58, 83.82)
        self.add_label("I2C_SDA", 322.58, 83.82, 0)
        self.add_wire(307.34, 86.36, 322.58, 86.36)
        self.add_label("I2C_SCL", 322.58, 86.36, 0)

        # J5 I2C Expansion at (378.46, 53.34): left pins x=370.84: 3V3=48.26, SDA=50.80, SCL=53.34, GND=55.88
        self.add_sym("Connector_Generic:Conn_01x04_I2C", "J5", "I2C_BH1750", 378.46, 53.34,
                     fp="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", lcsc="C124377", mfr="PH-1x4-2.54",
                     pin_nums=["1", "2", "3", "4"])
        self.add_wire(370.84, 48.26, 360.68, 48.26)
        self.add_pwr("+3V3", 360.68, 48.26)
        self.add_wire(370.84, 50.80, 335.28, 50.80)
        self.add_label("I2C_SDA", 335.28, 50.80, 180)
        self.add_wire(370.84, 53.34, 335.28, 53.34)
        self.add_label("I2C_SCL", 335.28, 53.34, 180)
        self.add_wire(370.84, 55.88, 365.76, 55.88)
        self.add_wire(365.76, 55.88, 365.76, 60.96)
        self.add_pwr("GND", 365.76, 60.96)

        # I2C pull-ups R9 (4.7k -> SDA) & R10 (4.7k -> SCL) directly tapped onto J5 lines
        self.add_pwr("+3V3", 342.90, 30.48)
        self.add_sym("Device:R_V", "R9", "4.7k", 342.90, 35.56,
                     fp="Resistor_SMD:R_0603_1608Metric", lcsc="C23162", mfr="RC0603FR-074K7L", pin_nums=["1", "2"])
        self.add_wire(342.90, 40.64, 342.90, 50.80)
        self.add_junc(342.90, 50.80)

        self.add_pwr("+3V3", 353.06, 30.48)
        self.add_sym("Device:R_V", "R10", "4.7k", 353.06, 35.56,
                     fp="Resistor_SMD:R_0603_1608Metric", lcsc="C23162", mfr="RC0603FR-074K7L", pin_nums=["1", "2"])
        self.add_wire(353.06, 40.64, 353.06, 53.34)
        self.add_junc(353.06, 53.34)

        # UART0 TXD0/RXD0 + J4 header at (378.46, 134.62): left pins x=370.84: 3V3=129.54, TX=132.08, RX=134.62, GND=137.16
        self.add_wire(307.34, 91.44, 322.58, 91.44)
        self.add_label("UART0_TX", 322.58, 91.44, 0)
        self.add_wire(307.34, 93.98, 322.58, 93.98)
        self.add_label("UART0_RX", 322.58, 93.98, 0)

        self.add_sym("Connector_Generic:Conn_01x04_UART", "J4", "UART0_DBG", 378.46, 134.62,
                     fp="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", lcsc="C124377", mfr="PH-1x4-2.54",
                     pin_nums=["1", "2", "3", "4"])
        self.add_wire(370.84, 129.54, 360.68, 129.54)
        self.add_pwr("+3V3", 360.68, 129.54)
        self.add_wire(370.84, 132.08, 355.60, 132.08)
        self.add_label("UART0_TX", 355.60, 132.08, 180)
        self.add_wire(370.84, 134.62, 355.60, 134.62)
        self.add_label("UART0_RX", 355.60, 134.62, 180)
        self.add_wire(370.84, 137.16, 365.76, 137.16)
        self.add_wire(365.76, 137.16, 365.76, 142.24)
        self.add_pwr("GND", 365.76, 142.24)

        # ==============================================================
        # SECTION 4: 3.3V->5V LEVEL SHIFTER & WS2812B OUTPUT (Bottom-Right)
        # ==============================================================
        self.add_box("4. 3.3V -> 5V LEVEL SHIFTER & 16x16 WS2812B MATRIX OUTPUT", 205.74, 172.72, 396.24, 241.30)

        # LED_DATA_3V3 -> R8 (10k pull-down) -> U3 (SN74AHCT1G125) pin2 (A)
        # U3 at (264.16, 205.74): A=(256.54, 203.20), ~OE=(256.54, 208.28), Y=(271.78, 205.74), VCC=(264.16, 198.12), GND=(264.16, 213.36)
        self.add_label("LED_DATA_3V3", 226.06, 203.20, 180)
        self.add_wire(226.06, 203.20, 256.54, 203.20)
        self.add_junc(241.30, 203.20)
        self.add_wire(241.30, 203.20, 241.30, 210.82)
        self.add_sym("Device:R_V", "R8", "10k", 241.30, 215.90,
                     fp="Resistor_SMD:R_0603_1608Metric", lcsc="C25804", mfr="RC0603FR-0710KL", pin_nums=["1", "2"])
        self.add_pwr("GND", 241.30, 220.98)

        self.add_sym("74xGxx:SN74AHCT1G125", "U3", "SN74AHCT1G125", 264.16, 205.74,
                     fp="Package_TO_SOT_SMD:SOT-23-5", lcsc="C9055", mfr="SN74AHCT1G125DBVR",
                     pin_nums=["1", "2", "3", "4", "5"])
        self.add_wire(256.54, 208.28, 251.46, 208.28)
        self.add_wire(251.46, 208.28, 251.46, 220.98)
        self.add_pwr("GND", 251.46, 220.98)
        self.add_wire(264.16, 213.36, 264.16, 220.98)
        self.add_pwr("GND", 264.16, 220.98)

        # U3 VCC (+5V) + local C10 (100nF)
        self.add_wire(264.16, 198.12, 264.16, 190.50)
        self.add_wire(264.16, 190.50, 276.86, 190.50)
        self.add_pwr("+5V", 264.16, 190.50)
        self.add_junc(264.16, 190.50)
        self.add_wire(276.86, 190.50, 276.86, 193.04)
        self.add_sym("Device:C", "C10", "100nF", 276.86, 198.12,
                     fp="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663", mfr="CL10B104KB8NNNC", pin_nums=["1", "2"])
        self.add_pwr("GND", 276.86, 203.20)

        # Series resistor R12 (330 ohm) on Y -> J3 pin 2 (DIN)
        # R12 at (294.64, 205.74): pin1=(289.56, 205.74), pin2=(299.72, 205.74)
        self.add_wire(271.78, 205.74, 289.56, 205.74)
        self.add_sym("Device:R", "R12", "330", 294.64, 205.74,
                     fp="Resistor_SMD:R_0603_1608Metric", lcsc="C23138", mfr="RC0603FR-07330RL", pin_nums=["1", "2"])

        # J3 3-pin JST-XH/VH WS2812B Matrix Header at (358.14, 205.74):
        # left pins x=350.52: +5V=203.20, DIN=205.74, GND=208.28
        self.add_wire(299.72, 205.74, 350.52, 205.74)
        self.add_sym("Connector_Generic:Conn_01x03", "J3", "WS2812B_16x16", 358.14, 205.74,
                     fp="Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical", lcsc="C158012", mfr="B3B-XH-A",
                     pin_nums=["1", "2", "3"])

        # J3 +5V rail above DIN line with C11 (470uF) & C12 (100nF) -> zero wire crossings
        self.add_wire(350.52, 203.20, 345.44, 203.20)
        self.add_wire(345.44, 203.20, 345.44, 185.42)
        self.add_wire(345.44, 185.42, 312.42, 185.42)
        self.add_pwr("+5V", 312.42, 185.42)
        self.add_junc(317.50, 185.42)
        self.add_wire(317.50, 185.42, 317.50, 187.96)
        self.add_sym("Device:C_Polarized", "C11", "470uF_10V", 317.50, 193.04,
                     fp="Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", lcsc="C176545", mfr="ECA1AM471", pin_nums=["1", "2"])
        self.add_pwr("GND", 317.50, 198.12)

        self.add_junc(332.74, 185.42)
        self.add_wire(332.74, 185.42, 332.74, 187.96)
        self.add_sym("Device:C", "C12", "100nF", 332.74, 193.04,
                     fp="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663", mfr="CL10B104KB8NNNC", pin_nums=["1", "2"])
        self.add_pwr("GND", 332.74, 198.12)

        self.add_wire(350.52, 208.28, 345.44, 208.28)
        self.add_wire(345.44, 208.28, 345.44, 220.98)
        self.add_pwr("GND", 345.44, 220.98)

        self.add_note("SN74AHCT1G125 VIH >= 2.0V translates 3.3V ESP32 GPIO4 cleanly to 5.0V WS2812B DIN.", 210.82, 233.68)

        header = f'''(kicad_sch
  (version 20231120)
  (generator "guild16_kicad_gen")
  (generator_version "8.0")
  (uuid "{uid("root")}")
  (paper "A3")
  (title_block
    (title "GUILD 16 - WiFi Pixel Clock Controller (ESP32-S3 + 16x16 WS2812B)")
    (date "2026-12-31")
    (rev "1.0")
    (company "Maker Guild #23 (MIT License)")
    (comment 1 "Controller PCB Envelope: <= 52 x 28 x 10 mm (Fits GUILD 16 55x29x11 mm bay)")
    (comment 2 "Power Budget: 5V / 3A DC Barrel Jack, Software LED Cap Default 1800 mA")
    (comment 3 "Firmware: ESP-IDF 5.x + C | RMT DMA on GPIO4 -> SN74AHCT1G125 -> WS2812B")
  )
  (lib_symbols
{chr(10).join(self.lib_symbols)}
  )
{chr(10).join(self.elements)}
  (sheet_instances
    (path "/" (page "1"))
  )
)
'''
        return header


def main() -> None:
    repo = Path(__file__).resolve().parent.parent
    out_path = repo / "hardware" / "kicad" / "guild16_clock.kicad_sch"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = SchematicBuilder().build()
    out_path.write_text(text, encoding="utf-8")
    print(f"Generated {out_path} ({len(text)} bytes)")


if __name__ == "__main__":
    main()
