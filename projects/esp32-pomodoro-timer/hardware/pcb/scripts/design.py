"""Single source of truth for the board: parts, sourcing data and the intended netlist.

gen_sch.py draws the schematic, gen_pcb.py places the board, export_fab.py writes BOM/CPL.
NETS is written by hand, independently of the drawing, so check_netlist.py can
prove that what was drawn is what was meant.
"""

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SOT23, SOT235, SOT236 = (f"Package_TO_SOT_SMD:SOT-23{s}" for s in ("", "-5", "-6"))
WS2812 = "LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm"

# kind -> (value, footprint, MPN, LCSC, unit price USD, assembly)
# Prices/stock: jlcsearch.tscircuit.com snapshot, 2026-12-31.
KINDS = {
    "mcu": ("ESP32-C3-MINI-1-N4", "pomodoro:ESP32-C3-MINI-1", "ESP32-C3-MINI-1-N4", "C2838502", 3.0553, "SMT"),
    "charger": ("TP4056", "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm", "TP4056-42-ESOP8", "C16581", 0.1859, "SMT"),
    "protect": ("DW01A", SOT236, "DW01A", "C2927799", 0.0259, "SMT"),
    "dualfet": ("FS8205A", SOT236, "FS8205A", "C2830320", 0.05, "SMT"),
    "ldo": ("ME6211C33M5G", SOT235, "ME6211C33M5G-N", "C82942", 0.0617, "SMT"),
    "esd": ("USBLC6-2SC6", SOT236, "USBLC6-2SC6", "C2827654", 0.045, "SMT"),
    "pmos": ("AO3401A", SOT23, "AO3401A", "C15127", 0.1025, "SMT"),
    "nmos": ("AO3400A", SOT23, "AO3400A", "C20917", 0.0895, "SMT"),
    "schottky": ("B5819W", "Diode_SMD:D_SOD-123", "B5819W SL", "C8598", 0.0284, "SMT"),
    "diode": ("1N4148WS", "Diode_SMD:D_SOD-323", "1N4148WS", "C2128", 0.0151, "SMT"),
    "led_r": ("RED", "LED_SMD:LED_0603_1608Metric", "KT-0603R", "C2286", 0.0077, "SMT"),
    "led_g": ("GREEN", "LED_SMD:LED_0603_1608Metric", "KT-0603G", "C12624", 0.0117, "SMT"),
    "ws2812": ("WS2812B", WS2812, "WS2812B-V6", "C52917433", 0.1017, "SMT"),
    "buzzer": ("MLT-8530", "Buzzer_Beeper:MagneticBuzzer_Kobitone_254-EMB84Q-RO", "MLT-8530", "C94599", 0.2097, "SMT"),
    "usb": ("USB-C 16P", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "TYPE-C-31-M-12", "C165948", 0.1872, "SMT"),
    "button": ("TS-1187A", "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", "TS-1187A-B-A-B", "C318884", 0.0207, "SMT"),
    "bat": ("BAT PH2.0", "Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal", "S2B-PH-K-S(LF)(SN)", "C173752", 0.0397, "HAND"),
    "oled": ("OLED 0.96in", "Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical", "PM254V-11-04-H85", "C541851", 0.0694, "HAND"),
    "encoder": ("EC11", "pomodoro:EC11E_Switch_Vertical", "EC11 (20 detent, D-shaft 15mm)", "", None, "HAND"),
    "r10": ("10R", R0603, "0603WAF100JT5E", "C22859", 0.0032, "SMT"),
    "r100": ("100R", R0603, "0603WAF1000T5E", "C22775", 0.0026, "SMT"),
    "r1k": ("1k", R0603, "0603WAF1001T5E", "C21190", 0.002, "SMT"),
    "r2k4": ("2.4k", R0603, "0603WAF2401T5E", "C22940", 0.0026, "SMT"),
    "r4k7": ("4.7k", R0603, "0603WAF4701T5E", "C23162", 0.0028, "SMT"),
    "r5k1": ("5.1k", R0603, "0603WAF5101T5E", "C23186", 0.0015, "SMT"),
    "r10k": ("10k", R0603, "0603WAF1002T5E", "C25804", 0.0052, "SMT"),
    "r100k": ("100k", R0603, "0603WAF1003T5E", "C25803", 0.0031, "SMT"),
    "r1m": ("1M", R0603, "0603WAF1004T5E", "C22935", 0.002, "SMT"),
    "c10n": ("10nF", C0603, "0603B103K500NT", "C57112", 0.0102, "SMT"),
    "c100n": ("100nF", C0603, "CC0603KRX7R9BB104", "C14663", 0.0141, "SMT"),
    "c1u": ("1uF", C0603, "CL10A105KB8NNNC", "C15849", 0.0152, "SMT"),
    "c10u": ("10uF", C0603, "CL10A106KP8NNNC", "C19702", 0.0297, "SMT"),
    "c22u": ("22uF", C0603, "CL10A226MQ8NRNC", "C59461", 0.0314, "SMT"),
    "tp": ("TestPoint", "TestPoint:TestPoint_Pad_D1.5mm", "", "", 0, "NONE"),
    "hole": ("M2", "MountingHole:MountingHole_2.2mm_M2", "", "", 0, "NONE"),
}

PARTS = {
    "U1": "mcu", "U2": "charger", "U3": "protect", "U4": "ldo", "U5": "esd",
    "Q1": "pmos", "Q2": "pmos", "Q3": "nmos", "Q4": "nmos", "Q5": "dualfet",
    "D1": "schottky", "D2": "diode", "D3": "led_r", "D4": "led_g",
    "D5": "ws2812", "D6": "ws2812", "D7": "ws2812", "D8": "ws2812",
    "J1": "usb", "J2": "bat", "J3": "oled", "SW1": "encoder", "SW2": "button", "SW3": "button",
    "LS1": "buzzer",
    "R1": "r5k1", "R2": "r5k1", "R3": "r2k4", "R4": "r1k", "R5": "r1k", "R6": "r100", "R7": "r1k",
    "R8": "r10k", "R9": "r1m", "R10": "r1m", "R11": "r10k", "R12": "r10k", "R13": "r10k",
    "R14": "r100k", "R15": "r100k", "R16": "r10k", "R17": "r4k7", "R18": "r4k7",
    "R19": "r100k", "R20": "r100k", "R21": "r100k", "R22": "r10", "R23": "r100",
    "C1": "c10u", "C2": "c10u", "C3": "c100n", "C4": "c22u", "C5": "c22u", "C6": "c100n",
    "C7": "c100n", "C8": "c22u", "C9": "c1u", "C10": "c100n", "C11": "c10u",
    "C12": "c100n", "C13": "c100n", "C14": "c100n", "C15": "c100n",
    "C16": "c10n", "C17": "c10n", "C18": "c10n", "C19": "c100n",
    "TP1": "tp", "TP2": "tp", "H1": "hole", "H2": "hole", "H3": "hole", "H4": "hole",
}

NETS = {
    "VBUS": "J1.A4 J1.A9 J1.B4 J1.B9 U5.5 C1.1 U2.4 U2.8 R4.1 R5.1 D1.2 Q1.1 R8.1",
    "GND": "J1.A1 J1.A12 J1.B1 J1.B12 J1.S1 U5.2 R1.2 R2.2 C1.2 U2.1 U2.3 U2.9 R3.2 C2.2 R7.2 Q5.3 "
           "R8.2 U4.2 C4.2 C5.2 C6.2 R10.2 C10.2 "
           + " ".join(f"U1.{n}" for n in [1, 2, 11, 14, *range(36, 54)])
           + " C7.2 C8.2 C9.2 SW2.1 SW3.1 J3.1 C19.2 SW1.C SW1.S2 SW1.MP C16.2 C17.2 C18.2 "
           "Q3.2 R20.2 C11.2 C12.2 C13.2 C14.2 C15.2 D5.3 D6.3 D7.3 D8.3 Q4.2 R21.2 TP1.1",
    "+BATT": "J2.1 U2.5 C2.1 R6.1 Q1.3 R9.1",
    "BATT-": "J2.2 U3.6 C3.2 Q5.1",
    "VSYS": "D1.1 Q1.2 C4.1 U4.1 U4.3 Q2.2 R19.1 R22.1",
    "+3V3": "U4.5 C5.1 C6.1 U1.3 C7.1 C8.1 R11.1 R12.1 R13.1 R14.1 R15.1 R16.1 R17.1 R18.1 J3.2 C19.1",
    "VLED": "Q2.3 C11.1 C12.1 C13.1 C14.1 C15.1 D5.1 D6.1 D7.1 D8.1",
    "CC1": "J1.A5 R1.1", "CC2": "J1.B5 R2.1",
    "USB_DP": "J1.A6 J1.B6 U5.3 U5.4 U1.27", "USB_DN": "J1.A7 J1.B7 U5.1 U5.6 U1.26",
    "PROG": "U2.2 R3.1", "CHRG_K": "U2.7 D3.1", "CHRG_A": "D3.2 R4.2", "STDBY_K": "U2.6 D4.1", "STDBY_A": "D4.2 R5.2",
    "DW_VCC": "U3.5 R6.2 C3.1", "DW_CS": "U3.2 R7.1", "DW_OD": "U3.1 Q5.6", "DW_OC": "U3.3 Q5.4", "FET_D": "Q5.2 Q5.5",
    "VBAT_SNS": "R9.2 R10.1 C10.1 U1.12",
    "EN": "U1.8 R11.2 C9.1 SW3.2", "BOOT": "U1.23 SW2.2", "IO2": "U1.5 R12.2",
    "IO8": "U1.22 R13.2", "LED_DATA": "U1.30 R23.1", "LED_EN": "U1.13 Q3.1 R20.1", "LED_GATE": "Q2.1 R19.2 Q3.3",
    "LED_D0": "R23.2 D5.4", "LED_D1": "D5.2 D6.4", "LED_D2": "D6.2 D7.4", "LED_D3": "D7.2 D8.4",
    "ENC_A": "U1.6 SW1.A R14.2 C16.1", "ENC_B": "U1.18 SW1.B R15.2 C17.1", "ENC_SW": "U1.19 SW1.S1 R16.2 C18.1",
    "I2C_SDA": "U1.20 J3.4 R18.2", "I2C_SCL": "U1.21 J3.3 R17.2",
    "BUZZER": "U1.16 Q4.1 R21.1", "BZ_P": "R22.2 LS1.1 D2.1", "BZ_N": "LS1.2 D2.2 Q4.3",
    "UART_TX": "U1.31 TP2.1",
}


def net_of():
    m = {}
    for net, pins in NETS.items():
        for p in pins.split():
            assert p not in m, f"{p} on two nets"
            m[p] = net
    return m
