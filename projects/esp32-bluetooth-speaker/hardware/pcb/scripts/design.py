"""Single source of truth for the ESP32 Bluetooth speaker board.

Every part, its footprint, its sourcing data and its pin -> net map live here.
gen_sch.py draws the schematic, gen_pcb.py builds the board and gen_bom.py
writes the BOM/CPL from this table; check_netlist.py then proves that the
netlist KiCad extracts from the drawn schematic is identical to it.
"""
from collections import OrderedDict

NC = None  # explicit no-connect


class Part:
    def __init__(self, sym, value, fp, nets, mpn="", lcsc="", usd=0.0, dnp=False, hand=False, desc=""):
        self.sym, self.value, self.fp, self.nets = sym, value, fp, nets
        self.mpn, self.lcsc, self.usd = mpn, lcsc, usd
        self.dnp, self.hand, self.desc = dnp, hand, desc


P = OrderedDict()

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"

_R = {  # value -> (MPN, LCSC, USD@1)
    "100R": ("0603WAF1000T5E", "C22775", 0.002),
    "470R": ("0603WAF4700T5E", "C23179", 0.002),
    "1k": ("0603WAF1001T5E", "C21190", 0.002),
    "2k": ("0603WAF2001T5E", "C22975", 0.002),
    "4k7": ("0603WAF4701T5E", "C23162", 0.002),
    "5k1": ("0603WAF5101T5E", "C23186", 0.002),
    "10k": ("0603WAF1002T5E", "C25804", 0.002),
    "100k": ("0603WAF1003T5E", "C25803", 0.002),
    "150k": ("0603WAF1503T5E", "C22807", 0.002),
    "200k": ("0603WAF2003T5E", "C25811", 0.002),
}
_C = {
    "2n2": (C0603, "0603CG222J500NT", "C2991172", 0.013),
    "100n": (C0603, "CC0603KRX7R9BB104", "C14663", 0.004),
    "1u": (C0603, "CL10A105KB8NNNC", "C15849", 0.009),
    "2u2": (C0603, "CL10A225KO8NNNC", "C23630", 0.008),
    "10u": (C0603, "CL10A106KP8NNNC", "C19702", 0.014),
    "22u": (C0805, "CL21A226MAQNNNE", "C45783", 0.050),
}


def R(ref, val, a, b):
    m, l, u = _R[val]
    P[ref] = Part("Device:R", val, R0603, {"1": a, "2": b}, m, l, u, desc="Resistor 1% 0603")


def C(ref, val, a, b):
    f, m, l, u = _C[val]
    P[ref] = Part("Device:C", val, f, {"1": a, "2": b}, m, l, u, desc="MLCC")


def NPN(ref, b, e, c):
    P[ref] = Part("Device:Q_NPN_BEC", "SS8050", SOT23, {"1": b, "2": e, "3": c},
                  "SS8050", "C2150", 0.015, desc="NPN 25V 1.5A")


# ---------------------------------------------------------------- USB / UART
P["J1"] = Part(
    "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C",
    "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
    {**{p: "VBUS" for p in ("A4", "A9", "B4", "B9")},
     **{p: "GND" for p in ("A1", "A12", "B1", "B12", "S1")},
     "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP",
     "A7": "USB_DM", "B7": "USB_DM", "A8": NC, "B8": NC},
    "TYPE-C-31-M-12", "C165948", 0.186, desc="USB-C 2.0 16P receptacle")
R("R1", "5k1", "CC1", "GND")
R("R2", "5k1", "CC2", "GND")
P["U9"] = Part("Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
               {"1": "USB_DP", "2": "GND", "3": "USB_DM", "4": "USB_DM", "5": "VBUS", "6": "USB_DP"},
               "USBLC6-2SC6", "C2827654", 0.045, desc="USB ESD array")
P["U8"] = Part("BTSpeaker:CH340C_3V3", "CH340C", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
               {"1": "GND", "2": "RXD0", "3": "TXD0", "4": "+3V3", "5": "USB_DP", "6": "USB_DM",
                "7": NC, "8": NC, "9": NC, "10": NC, "11": NC, "12": NC,
                "13": "DTR_N", "14": "RTS_N", "15": NC, "16": "+3V3"},
               "CH340C", "C84681", 0.542, desc="USB-UART bridge, no crystal")
C("C11", "100n", "+3V3", "GND")
R("R14", "10k", "DTR_N", "Q4_B")
R("R15", "10k", "RTS_N", "Q5_B")
NPN("Q4", "Q4_B", "RTS_N", "EN")
NPN("Q5", "Q5_B", "DTR_N", "IO0")

# ------------------------------------------------- charger / protection / path
P["U5"] = Part("BTSpeaker:TP4056", "TP4056", "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm",
               {"1": "GND", "2": "PROG", "3": "GND", "4": "VBUS", "5": "VBAT", "6": NC,
                "7": "CHRG_N", "8": "VBUS", "9": "GND"},
               "TP4056-42-ESOP8", "C16581", 0.183, desc="1-cell Li-ion charger")
R("R4", "2k", "PROG", "GND")
C("C1", "10u", "VBUS", "GND")
C("C2", "10u", "VBAT", "GND")
P["J2"] = Part("Connector_Generic:Conn_01x02", "BAT 18650", "Connector_JST:JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal",
               {"1": "VBAT", "2": "BATN"}, "S2B-XH-A(LF)(SN)", "C157931", 0.078, hand=True,
               desc="Battery connector, pin 1 = +")
P["U6"] = Part("BTSpeaker:DW01A", "DW01A", "Package_TO_SOT_SMD:SOT-23-6",
               {"1": "OD", "2": "CS", "3": "OC", "4": NC, "5": "DW_VCC", "6": "BATN"},
               "DW01A", "C351410", 0.052, desc="Li-ion protection")
P["Q6"] = Part("BTSpeaker:FS8205A", "FS8205A", "Package_TO_SOT_SMD:SOT-23-6",
               {"1": "BATN", "2": "BAT_D", "3": "GND", "4": "OC", "5": "BAT_D", "6": "OD"},
               "FS8205A", "C2830320", 0.050, desc="Dual N-MOS, common drain")
R("R5", "100R", "VBAT", "DW_VCC")
C("C3", "100n", "DW_VCC", "BATN")
R("R6", "1k", "CS", "GND")
P["D1"] = Part("Device:D_Schottky", "SS34", "Diode_SMD:D_SMA", {"1": "VSYS", "2": "VBUS"},
               "SS34", "C8678", 0.034, desc="Schottky 40V 3A")
P["Q1"] = Part("Transistor_FET:AO3401A", "AO3401A", SOT23, {"1": "VBUS", "2": "VSYS", "3": "VBAT"},
               "AO3401A", "C15127", 0.079, desc="P-MOS power-path switch")
R("R3", "5k1", "VBUS", "GND")
P["C4"] = Part("Device:C_Polarized", "220u/10V", "Capacitor_SMD:CP_Elec_6.3x5.4", {"1": "VSYS", "2": "GND"},
               "RVT1A221M0605", "C72494", 0.026, desc="Aluminium electrolytic")
P["SW1"] = Part("Switch:SW_SPDT", "POWER", "BTSpeaker:SW_Slide_SS-12D00_P2.50mm",
                {"1": "VSYS", "2": "LDO_EN", "3": "GND"}, "SS-12D00-G3", "C22355741", 0.047, hand=True,
                desc="Slide switch (drives LDO enable only)")
P["U7"] = Part("Regulator_Linear:AP2112K-3.3", "AP2112K-3.3", "Package_TO_SOT_SMD:SOT-23-5",
               {"1": "VSYS", "2": "GND", "3": "LDO_EN", "4": NC, "5": "+3V3"},
               "AP2112K-3.3TRG1", "C51118", 0.166, desc="LDO 3.3V 600mA")
C("C5", "10u", "VSYS", "GND")
C("C6", "22u", "+3V3", "GND")
R("R8", "100k", "VBAT", "VBAT_SENSE")
R("R9", "100k", "VBAT_SENSE", "GND")
C("C10", "100n", "VBAT_SENSE", "GND")
R("R10", "100k", "VBUS", "VBUS_SENSE")
R("R11", "150k", "VBUS_SENSE", "GND")

# ------------------------------------------------------------------------ MCU
P["U1"] = Part(
    "RF_Module:ESP32-WROOM-32E", "ESP32-WROOM-32E", "BTSpeaker:ESP32-WROOM-32E",
    {"1": "GND", "2": "+3V3", "3": "EN", "4": NC, "5": "CHRG_SENSE", "6": "VBAT_SENSE",
     "7": "VBUS_SENSE", "8": "BTN_VOLDN", "9": "BTN_PREV", "10": "BTN_PLAY", "11": "BTN_NEXT",
     "12": "BTN_VOLUP", "13": "LED_BLUE", "14": NC, "15": "GND", "16": "BUZZER",
     "17": NC, "18": NC, "19": NC, "20": NC, "21": NC, "22": NC, "23": NC, "24": "LED_RED",
     "25": "IO0", "26": "AMP_SD", "27": "DAC_XSMT", "28": "I2S_DIN", "29": NC,
     "30": "I2S_BCLK", "31": "I2S_LRCK", "32": NC, "33": "I2C_SDA", "34": "RXD0", "35": "TXD0",
     "36": "I2C_SCL", "37": NC, "38": "GND", "39": "GND"},
    "ESP32-WROOM-32E-N4", "C701341", 3.740, desc="Wi-Fi/BT Classic module, 4MB flash")
R("R12", "10k", "+3V3", "EN")
C("C9", "1u", "EN", "GND")
R("R13", "10k", "+3V3", "IO0")
C("C7", "100n", "+3V3", "GND")
C("C8", "22u", "+3V3", "GND")

# ------------------------------------------------------------------ audio DAC
P["U2"] = Part(
    "Audio:PCM5102A", "PCM5102A", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
    {"1": "+3V3A", "2": "CAPP", "3": "GND", "4": "CAPM", "5": "VNEG", "6": "DAC_L", "7": "DAC_R",
     "8": "+3V3A", "9": "GND", "10": "GND", "11": "GND", "12": "GND", "13": "I2S_BCLK",
     "14": "I2S_DIN", "15": "I2S_LRCK", "16": "GND", "17": "DAC_XSMT", "18": "LDOO", "19": "GND",
     "20": "+3V3"},
    "PCM5102APWR", "C107671", 1.679, desc="32-bit stereo I2S DAC")
P["FB1"] = Part("Device:FerriteBead", "600R@100MHz", "Inductor_SMD:L_0603_1608Metric",
                {"1": "+3V3", "2": "+3V3A"}, "GZ1608D601TF", "C1002", 0.011, desc="Ferrite bead")
C("C12", "100n", "+3V3", "GND")
C("C13", "10u", "+3V3", "GND")
C("C14", "100n", "+3V3A", "GND")
C("C15", "10u", "+3V3A", "GND")
C("C16", "100n", "+3V3A", "GND")
C("C17", "2u2", "CAPP", "CAPM")
C("C18", "2u2", "VNEG", "GND")
C("C19", "1u", "LDOO", "GND")
R("R20", "10k", "DAC_XSMT", "GND")
R("R21", "470R", "DAC_L", "LINE_L")
R("R22", "470R", "DAC_R", "LINE_R")
C("C20", "2n2", "LINE_L", "GND")
C("C21", "2n2", "LINE_R", "GND")
P["J3"] = Part("Connector_Audio:AudioJack4", "LINE OUT", "Connector_Audio:Jack_3.5mm_PJ320D_Horizontal",
               {"T": "LINE_L", "R1": "LINE_R", "R2": "GND", "S": "GND"},
               "PJ-320D", "C431535", 0.053, desc="3.5mm jack, line level")

# --------------------------------------------------------------- class-D amps
for ref, side, sd in (("U3", "L", "SD_L"), ("U4", "R", "SD_R")):
    P[ref] = Part(
        "BTSpeaker:MAX98357A", "MAX98357A", "Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm",
        {"1": "I2S_DIN", "2": "VSYS", "3": "GND", "4": sd, "5": NC, "6": NC, "7": "VSYS", "8": "VSYS",
         "9": f"SPK_{side}+", "10": f"SPK_{side}-", "11": "GND", "12": NC, "13": NC, "14": "I2S_LRCK",
         "15": "GND", "16": "I2S_BCLK", "17": "GND"},
        "MAX98357AETE+T", "C910544", 1.241, desc="I2S class-D amplifier, 6dB gain")
R("R18", "10k", "AMP_SD", "SD_L")
R("R19", "200k", "AMP_SD", "SD_R")
C("C22", "10u", "VSYS", "GND")
C("C23", "100n", "VSYS", "GND")
C("C24", "10u", "VSYS", "GND")
C("C25", "100n", "VSYS", "GND")
for ref, side in (("J4", "L"), ("J5", "R")):
    P[ref] = Part("Connector_Generic:Conn_01x02", f"SPK {side}",
                  "Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal",
                  {"1": f"SPK_{side}+", "2": f"SPK_{side}-"}, "S2B-PH-K-S(LF)(SN)", "C173752", 0.040,
                  hand=True, desc="Speaker connector")

# ------------------------------------------------------------------------- UI
for ref, net, val in (("SW2", "BTN_VOLDN", "VOL-"), ("SW3", "BTN_PREV", "PREV"), ("SW4", "BTN_PLAY", "PLAY"),
                      ("SW5", "BTN_NEXT", "NEXT"), ("SW6", "BTN_VOLUP", "VOL+")):
    P[ref] = Part("Switch:SW_Push", val, "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", {"1": net, "2": "GND"},
                  "TS-1187A-B-A-B", "C318884", 0.020, desc="Tactile switch 5.1x5.1")
P["D4"] = Part("Device:LED", "BLUE", "LED_SMD:LED_0603_1608Metric", {"1": "GND", "2": "LEDB_A"},
               "NCD0603B1", "C84266", 0.017, desc="Bluetooth status")
R("R25", "100R", "LED_BLUE", "LEDB_A")
P["D5"] = Part("Device:LED", "RED", "LED_SMD:LED_0603_1608Metric", {"1": "CHRG_N", "2": "LEDR_A"},
               "KT-0603R", "C2286", 0.008, desc="Charging / low battery")
R("R7", "1k", "VSYS", "LEDR_A")
NPN("Q3", "Q3_B", "GND", "CHRG_N")
R("R24", "1k", "LED_RED", "Q3_B")
P["D3"] = Part("Device:D", "1N4148W", "Diode_SMD:D_SOD-123", {"1": "CHRG_N", "2": "CHRG_SENSE"},
               "1N4148W", "C81598", 0.012, desc="Blocks VSYS from the unpowered MCU")
R("R26", "100k", "+3V3", "CHRG_SENSE")
P["BZ1"] = Part("Device:Buzzer", "5V active", "Buzzer_Beeper:Buzzer_12x9.5RM7.6", {"1": "VSYS", "2": "BUZ_N"},
                "HYT-1205", "C7544833", 0.182, hand=True, desc="Active buzzer 3-7V 30mA")
P["D2"] = Part("Device:D", "1N4148W", "Diode_SMD:D_SOD-123", {"1": "VSYS", "2": "BUZ_N"},
               "1N4148W", "C81598", 0.012, desc="Flyback clamp")
NPN("Q2", "Q2_B", "GND", "BUZ_N")
R("R23", "1k", "BUZZER", "Q2_B")
P["J6"] = Part("Connector_Generic:Conn_01x04", "OLED", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
               {"1": "GND", "2": "+3V3", "3": "I2C_SCL", "4": "I2C_SDA"}, "PZ254V-11-04P", "C2691448", 0.026,
               hand=True, desc="Optional 0.96in SSD1306 I2C module (GND VCC SCL SDA)")
R("R16", "4k7", "+3V3", "I2C_SCL")
R("R17", "4k7", "+3V3", "I2C_SDA")

# ------------------------------------------------------------- mech / test pads
for ref, net in (("TP1", "GND"), ("TP2", "+3V3"), ("TP3", "VSYS"), ("TP4", "EN"), ("TP5", "IO0")):
    P[ref] = Part("Connector:TestPoint", net, "TestPoint:TestPoint_Pad_D1.5mm", {"1": net}, desc="Test pad")
for i in range(1, 5):
    P[f"H{i}"] = Part("Mechanical:MountingHole", "M3", "MountingHole:MountingHole_3.2mm_M3", {}, desc="Mounting hole")

NOT_IN_BOM = tuple(r for r in P if r.startswith(("TP", "H")))

BOARD_W, BOARD_H = 80.0, 50.0

# Items that are not on the PCB but belong in the project budget (CNY, estimates)
EXTRAS = [
    ("PCB 80x50 mm, 2 layer, 1.6 mm (batch of 5, per board)", 4.0),
    ("18650 Li-ion cell 2000 mAh with leads", 10.0),
    ("Full-range speaker 4 ohm 3 W x2", 8.0),
]


def nets():
    out = {}
    for ref, p in P.items():
        for pin, net in p.nets.items():
            if net:
                out.setdefault(net, set()).add((ref, pin))
    return out


if __name__ == "__main__":
    n = nets()
    single = [k for k, v in n.items() if len(v) < 2]
    print(f"{len(P)} parts, {len(n)} nets, single-pin nets: {single}")
