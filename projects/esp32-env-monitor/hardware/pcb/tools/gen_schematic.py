#!/usr/bin/env python3
"""Generate hardware/envmon.kicad_sch (KiCad 7). Usage: gen_schematic.py <kicad symbols dir>"""
import pathlib
import sys

from ksch import Schematic

HERE = pathlib.Path(__file__).resolve().parent.parent
STOCK = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/usr/share/kicad/symbols")
LIBS = ["Device", "power", "Sensor", "Regulator_Linear", "Connector", "Power_Protection", "Switch",
        "Connector_Generic", "Connector_Generic_MountingPin", "Jumper", "Mechanical"]
paths = {n: STOCK / f"{n}.kicad_sym" for n in LIBS}
paths["envmon"] = HERE / "lib/envmon.kicad_sym"
s = Schematic("envmon", "EnvMon - ESP32-S3 environment monitor", "1.0", "2026-12-31", paths)

R0603, C0603, C0805 = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_0805_2012Metric"
LCSC = {
    "10k": ("C25804", "0603WAF1002T5E"), "5.1k": ("C23186", "0603WAF5101T5E"),
    "4.7k": ("C23162", "0603WAF4701T5E"), "1k": ("C21190", "0603WAF1001T5E"),
    "100nF": ("C14663", "CC0603KRX7R9BB104"), "10nF": ("C57112", "0603B103K500NT"),
    "1uF": ("C15849", "CL10A105KB8NNNC"), "10uF": ("C15850", "CL21A106KAYNNNE"),
    "22uF": ("C45783", "CL21A226MAQNNNE"),
}


def part(lcsc, mpn):
    return {"LCSC": lcsc, "MPN": mpn}


def r(ref, val, x, y, rot=0, **kw):
    s.passive("R", ref, val, x, y, rot, fp=R0603, fields=part(*LCSC[val]), **kw)


def c(ref, val, x, y, rot=0, **kw):
    s.passive("C", ref, val, x, y, rot, fp=C0805 if val in ("10uF", "22uF") else C0603, fields=part(*LCSC[val]), **kw)


def decouple(ref, val, x, y, rail="+3V3"):
    c(ref, val, x, y)
    s.net(ref, "1", rail, 0)
    s.net(ref, "2", "GND", 0)


# ---------------------------------------------------------------- power input
s.box(12.7, 12.7, 190.5, 101.6, "1. USB-C input, ESD, 3.3 V regulator")
s.place("Connector:USB_C_Receptacle_USB2.0_16P", "J1", "USB-C 16P", 35.56, 58.42,
        fp="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", fields=part("C165948", "TYPE-C-31-M-12"),
        ref_at=(35.56, 35.56, None), val_at=(35.56, 38.1, None))
s.nc("J1", "A8", "B8")
for p in ("A1", "S1"):
    s.net("J1", p, "GND")
s.net("J1", "A5", "CC1")
s.net("J1", "B5", "CC2")
for p in ("A6", "B6"):
    s.net("J1", p, "USB_CON_DP")
for p in ("A7", "B7"):
    s.net("J1", p, "USB_CON_DM")
# VBUS -> F1 -> +5V -> U2 -> +3V3, drawn as one rail
vx, vy = s.pin("J1", "A4")
s.passive("Polyfuse", "F1", "1.1A", 76.2, vy, 90, fp="Fuse:Fuse_1206_3216Metric",
          fields=part("C126818", "1206L110THYR"), ref_at=(76.2, vy - 5.08, None), val_at=(76.2, vy + 3.81, None))
s.wire((vx, vy), (55.88, vy), (66.04, vy), s.pin("F1", "1"))
s.power("VBUS", 55.88, vy)
s.flag(66.04, vy)
s.junction(55.88, vy)
s.junction(66.04, vy)
s.place("Regulator_Linear:AMS1117-3.3", "U2", "AMS1117-3.3", 124.46, vy,
        fp="Package_TO_SOT_SMD:SOT-223-3_TabPin2", fields=part("C6186", "AMS1117-3.3"),
        ref_at=(124.46, vy - 7.62, None), val_at=(124.46, vy - 5.08, None))
s.wire(s.pin("F1", "2"), (88.9, vy), (96.52, vy), (109.22, vy), s.pin("U2", "3"))
s.power("+5V", 88.9, vy)
s.flag(96.52, vy)
for x in (88.9, 96.52, 109.22):
    s.junction(x, vy)
c("C1", "10uF", 109.22, vy + 3.81)
s.net("C1", "2", "GND", 0)
s.net("U2", "1", "GND")
s.wire(s.pin("U2", "2"), (142.24, vy), (154.94, vy), (165.1, vy))
c("C2", "22uF", 142.24, vy + 3.81)
c("C3", "100nF", 154.94, vy + 3.81)
s.net("C2", "2", "GND", 0)
s.net("C3", "2", "GND", 0)
s.junction(142.24, vy)
s.junction(154.94, vy)
s.power("+3V3", 165.1, vy)
# CC pull-downs
r("R1", "5.1k", 76.2, 68.58)
r("R2", "5.1k", 88.9, 68.58)
for ref, net in (("R1", "CC1"), ("R2", "CC2")):
    s.net(ref, "1", net)
    s.net(ref, "2", "GND", 0)
# ESD array
s.place("Power_Protection:USBLC6-2SC6", "U4", "USBLC6-2SC6", 124.46, 73.66, fp="Package_TO_SOT_SMD:SOT-23-6",
        fields=part("C7519", "USBLC6-2SC6"), ref_at=(130.81, 66.04, "left"), val_at=(130.81, 68.58, "left"))
s.net("U4", "1", "USB_CON_DP")
s.net("U4", "3", "USB_CON_DM")
s.net("U4", "6", "USB_DP")
s.net("U4", "4", "USB_DM")
s.net("U4", "2", "GND", 0)
s.net("U4", "5", "VBUS", 0)
s.flag(157.48, 81.28)
s.power("GND", 157.48, 81.28)
s.text("USB_CON_DP/DM continue as USB_DP/DM through U4 (pins 1-6 and 3-4 are joined inside the chip).", 96.52, 93.98)
s.text("CC1/CC2: 5.1k Rd = USB sink, 5 V default. Worst-case load ~0.6 A.", 96.52, 97.79)

# ---------------------------------------------------------------- MCU
s.box(194.31, 12.7, 304.8, 132.08, "2. ESP32-S3-MINI-1-N8 (8 MB flash)")
s.place("envmon:ESP32-S3-MINI-1", "U1", "ESP32-S3-MINI-1-N8", 248.92, 71.12, fp="envmon:ESP32-S3-MINI-1",
        fields=part("C2913206", "ESP32-S3-MINI-1-N8"), ref_at=(254.0, 40.64, "left"), val_at=(254.0, 38.1, "left"))
s.net("U1", "3", "+3V3", 0)
s.net("U1", "1", "GND", 0)
mcu = {"45": "EN", "4": "BOOT", "8": "PMS_TX", "9": "PMS_RX", "10": "PMS_SET", "11": "PMS_RST",
       "12": "I2C_SDA", "13": "I2C_SCL", "14": "LED_STAT", "39": "U0TXD", "40": "U0RXD",
       "23": "USB_DM", "24": "USB_DP", "25": "ENC_A", "27": "ENC_B", "30": "ENC_SW"}
for p, n in mcu.items():
    s.net("U1", p, n, 5.08)
s.nc("U1", *[p for p in s.parts["U1"]["pins"] if p not in s.parts["U1"]["used"]
             and p not in {"2", "42", "43"} and not 46 <= int(p) <= 65])
decouple("C4", "22uF", 204.47, 114.3)
decouple("C5", "100nF", 217.17, 114.3)

# ---------------------------------------------------------------- reset / boot
s.box(12.7, 105.41, 106.68, 162.56, "3. Reset and boot")
for i, (rref, cref, sw, net) in enumerate((("R3", "C6", "SW1", "EN"), ("R4", None, "SW2", "BOOT"))):
    x = 27.94 + i * 45.72
    r(rref, "10k", x, 124.46)
    s.net(rref, "1", "+3V3", 0)
    y = 133.35
    s.wire(s.pin(rref, "2"), (x, y))
    if cref:
        c(cref, "1uF", x, y + 3.81)
        s.net(cref, "2", "GND", 0)
        s.junction(x, y)
    s.place("Switch:SW_Push", sw, "RESET" if net == "EN" else "BOOT", x + 15.24, y,
            fp="Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", fields=part("C318884", "TS-1187A-B-A-B"),
            ref_at=(x + 15.24, y - 5.08, None), val_at=(x + 15.24, y + 2.54, None))
    s.wire((x, y), (x + 8.89, y), s.pin(sw, "1"))
    s.junction(x + 8.89, y)
    s.wire((x + 8.89, y), (x + 8.89, y - 7.62))
    s.label(net, x + 8.89, y - 7.62)
    s.net(sw, "2", "GND")
s.text("Hold BOOT, tap RESET: USB download mode.", 15.24, 156.21)
s.text("Normal flashing over USB-C needs no buttons.", 15.24, 159.385)

# ---------------------------------------------------------------- I2C sensors
s.box(308.61, 12.7, 407.67, 132.08, "4. I2C sensors")
s.place("Sensor:BME280", "U3", "BME280", 339.09, 52.07,
        fp="Package_LGA:Bosch_LGA-8_2.5x2.5mm_P0.65mm_ClockwisePinNumbering", fields=part("C92489", "BME280"),
        ref_at=(327.66, 38.1, None), val_at=(327.66, 40.64, None))
s.net("U3", "6", "+3V3", 0)
s.net("U3", "8", "+3V3", 0)
s.net("U3", "1", "GND", 0)
s.net("U3", "7", "GND", 0)
s.net("U3", "3", "I2C_SDA")
s.net("U3", "4", "I2C_SCL")
s.net("U3", "2", "+3V3", 12.7)
s.net("U3", "5", "GND", 12.7)
decouple("C7", "100nF", 378.46, 40.64)
decouple("C8", "100nF", 392.43, 40.64)
s.text("BME280: SDO=GND -> 0x76", 354.33, 71.12)
s.place("envmon:BH1750FVI", "U5", "BH1750FVI", 344.17, 96.52, fp="envmon:ROHM_WSOF6I_1.6x3.0mm_P0.5mm",
        fields=part("C78960", "BH1750FVI-TR"), ref_at=(349.25, 85.09, "left"), val_at=(349.25, 87.63, "left"))
s.net("U5", "1", "+3V3", 0)
s.net("U5", "3", "GND", 0)
s.net("U5", "2", "GND")
s.net("U5", "4", "I2C_SDA")
s.net("U5", "6", "I2C_SCL")
r("R7", "1k", 320.04, 87.63)
s.net("R7", "1", "+3V3", 0)
dx, dy = s.pin("U5", "5")
s.wire(s.pin("R7", "2"), (320.04, dy), (dx, dy))
c("C10", "1uF", 320.04, dy + 3.81)
s.junction(320.04, dy)
s.net("C10", "2", "GND", 0)
s.label("BH_DVI", 322.58, dy)
decouple("C9", "100nF", 378.46, 93.98)
s.text("BH1750: ADDR=GND -> 0x23; DVI RC reset (>1 us)", 312.42, 118.11)
r("R5", "4.7k", 378.46, 113.03)
r("R6", "4.7k", 392.43, 113.03)
for ref, net in (("R5", "I2C_SDA"), ("R6", "I2C_SCL")):
    s.net(ref, "1", "+3V3", 0)
    s.net(ref, "2", net)

# ---------------------------------------------------------------- PMS5003
s.box(110.49, 105.41, 190.5, 162.56, "5. PMS5003 (UART, cable)")
s.place("Connector_Generic_MountingPin:Conn_01x08_MountingPin", "J2", "PMS5003", 170.18, 129.54,
        fp="envmon:CJT_A1251WR-S-8P_1x08_P1.25mm_Horizontal", fields=part("C225117", "A1251WR-S-8P-LCP"),
        ref_at=(170.18, 118.11, None), val_at=(181.61, 129.54, None))
s.net("J2", "1", "+5V", 5.08)
s.net("J2", "2", "GND", 38.1)
s.net("J2", "3", "PMS_SET")
s.net("J2", "6", "PMS_RST")
s.nc("J2", "7", "8")
s.net("J2", "MP", "GND", 0)
for ref, pin, net, x in (("R8", "4", "PMS_RX", 143.51), ("R9", "5", "PMS_TX", 143.51)):
    px, py = s.pin("J2", pin)
    dy = -1.905 if pin == "4" else 2.54
    r(ref, "1k", x, py, 90, ref_at=(x - 1.905, py + dy, None), val_at=(x + 1.905, py + dy, None))
    s.wire(s.pin(ref, "2"), (px, py))
    s.net(ref, "1", net)
decouple("C11", "22uF", 120.65, 148.59, "+5V")
decouple("C16", "100nF", 134.62, 148.59, "+5V")
s.text("1 VCC  2 GND  3 SET  4 RXD  5 TXD  6 RESET  7,8 NC", 113.03, 160.02)

# ---------------------------------------------------------------- OLED
s.box(12.7, 166.37, 106.68, 233.68, "6. 1.3in SH1106 OLED (I2C module)")
s.place("Connector_Generic:Conn_01x04", "J3", "OLED 1.3in", 88.9, 193.04,
        fp="Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical", fields=part("C2718488", "2.54-1*4P Female"),
        ref_at=(88.9, 185.42, None), val_at=(88.9, 201.93, None))
s.net("J3", "3", "I2C_SCL")
s.net("J3", "4", "I2C_SDA")
s.net("J3", "1", "OLED_P1")
s.net("J3", "2", "OLED_P2")
for ref, net, y, a, b in (("JP1", "OLED_P1", 187.96, "GND", "+3V3"), ("JP2", "OLED_P2", 209.55, "+3V3", "GND")):
    s.place("Jumper:SolderJumper_3_Bridged12", ref, f"{net[-2:]}={a[-3:]}", 35.56, y,
            fp="Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm", in_bom=False,
            ref_at=(35.56, y - 5.08, None), val_at=(35.56, y - 2.794, None))
    s.net(ref, "1", a)
    s.net(ref, "3", b)
    s.net(ref, "2", net)
decouple("C12", "100nF", 62.23, 215.9)
s.text("Default: 1 GND, 2 VCC, 3 SCL, 4 SDA. If your module is VCC/GND, cut\nboth 1-2 bridges and solder 2-3 on JP1 and JP2.", 15.24, 231.14)

# ---------------------------------------------------------------- encoder
s.box(110.49, 166.37, 226.06, 233.68, "7. Rotary encoder")
s.place("Device:RotaryEncoder_Switch", "SW3", "EC11E", 190.5, 200.66,
        fp="Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm", fields=part("C202365", "EC11E18244AU"),
        ref_at=(190.5, 191.77, None), val_at=(190.5, 209.55, None))
s.net("SW3", "C", "GND", 15.24)
s.net("SW3", "S2", "GND")
for i, (rref, cref, net, pin) in enumerate((("R11", "C13", "ENC_A", "A"), ("R12", "C14", "ENC_B", "B"),
                                            ("R13", "C15", "ENC_SW", "S1"))):
    x = 119.38 + i * 13.97
    r(rref, "10k", x, 185.42)
    s.net(rref, "1", "+3V3", 0)
    s.wire(s.pin(rref, "2"), (x, 200.66), (x, 210.82))
    s.junction(x, 200.66)
    s.wire((x, 200.66), (x + 2.54, 200.66))
    s.label(net, x + 2.54, 200.66)
    c(cref, "10nF", x, 214.63)
    s.net(cref, "2", "GND", 0)
    s.net("SW3", pin, net)

# ---------------------------------------------------------------- LEDs, test points, mechanical
s.box(229.87, 135.89, 304.8, 233.68, "8. LEDs and UART0 test points")
for ref, led, rail, x, val, f in (("R14", "D1", "+5V", 245.11, "PWR green", part("C12624", "KT-0603G")),
                                  ("R15", "D2", "LED_STAT", 273.05, "STATUS red", part("C2286", "KT-0603R"))):
    r(ref, "1k", x, 160.02)
    s.net(ref, "1", rail, 2.54)
    s.passive("LED", led, val, x, 173.99, 90, fp="LED_SMD:LED_0603_1608Metric", fields=f)
    s.wire(s.pin(ref, "2"), s.pin(led, "2"))
    s.net(led, "1", "GND", 0)
for i, (ref, net) in enumerate((("TP1", "U0TXD"), ("TP2", "U0RXD"), ("TP3", "GND"))):
    x = 242.57 + i * 20.32
    s.place("Connector:TestPoint", ref, net, x, 200.66, fp="TestPoint:TestPoint_Pad_D1.5mm", in_bom=False,
            ref_at=(x + 2.54, 196.85, "left"), val_at=(x + 2.54, 199.39, "left"))
    s.net(ref, "1", net)
s.box(308.61, 135.89, 407.67, 175.26, "9. Mounting (M2)")
for i in range(4):
    x = 320.04 + i * 22.86
    s.place("Mechanical:MountingHole", f"H{i + 1}", "M2", x, 157.48, fp="MountingHole:MountingHole_2.2mm_M2",
            in_bom=False, ref_at=(x, 151.13, None), val_at=(x, 163.83, None))
s.text("GPIO map\n  IO0  BOOT button        IO8  I2C SDA (400 kHz)\n  IO4  <- PMS TXD         IO9  I2C SCL\n"
       "  IO5  -> PMS RXD         IO10 status LED\n  IO6  PMS SET             IO19 / IO20 USB D- / D+\n"
       "  IO7  PMS RESET          IO21 / IO47 / IO48 encoder A / B / switch", 309.88, 200.66, 1.5)

s.save(HERE / "envmon.kicad_sch")
missing = {ref: sorted(set(p["pins"]) - p["used"]) for ref, p in s.parts.items()
           if ref[0] == "U" and set(p["pins"]) - p["used"]}
print("written; U pins sharing a stacked GND/other pin:", {k: len(v) for k, v in missing.items()})
