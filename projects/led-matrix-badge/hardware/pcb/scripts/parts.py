"""器件清单：原理图、BOM 与 CPL 的唯一数据源。

LCSC 料号 / 单价取自 jlcsearch.tscircuit.com（嘉立创元件库镜像），查询日期 2026-12-31。
rot 是「KiCad 封装 0° → 嘉立创元件库 0°」的修正角。来源与可信度见 docs/HARDWARE.md「贴片角度」。
"""

# key: (符号库, 符号名, 封装, 值, LCSC, 厂家型号, 单价 USD, 是否基础库, 嘉立创旋转修正)
PARTS = {
    "ESP": ("badge", "ESP32-C3-MINI-1", "badge:ESP32-C3-MINI-1", "ESP32-C3-MINI-1-N4", "C2838502", "ESP32-C3-MINI-1-N4", 3.0553, False, 0),
    "LED": ("LED", "WS2812B-2020", "LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm", "WS2812B-2020", "C52917434", "WS2812B-2020-V6", 0.0917, False, 90),
    "IMU": ("Sensor_Motion", "MPU-6050", "Sensor_Motion:InvenSense_QFN-24_4x4mm_P0.5mm", "MPU-6050", "C24112", "MPU-6050", 20.1855, False, 270),
    "CHG": ("Battery_Management", "TP4056-42-ESOP8", "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm", "TP4056", "C16581", "TP4056-42-ESOP8", 0.1859, False, 270),
    "LDO": ("Regulator_Linear", "ME6211C33M5", "Package_TO_SOT_SMD:SOT-23-5", "ME6211C33M5", "C82942", "ME6211C33M5G-N", 0.0617, False, 180),
    "ESD": ("Power_Protection", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "USBLC6-2SC6", "C2687116", "USBLC6-2SC6", 0.0479, False, 270),
    "PMOS": ("Transistor_FET", "AO3401A", "Package_TO_SOT_SMD:SOT-23", "AO3401A", "C15127", "AO3401A", 0.1025, True, 180),
    "NMOS": ("Transistor_FET", "2N7002", "Package_TO_SOT_SMD:SOT-23", "2N7002", "C8545", "2N7002", 0.0176, True, 180),
    "SCHOTTKY": ("Device", "D_Schottky", "Diode_SMD:D_SOD-123", "B5819W", "C8598", "B5819W SL", 0.0284, True, 0),
    "LEDR": ("Device", "LED", "LED_SMD:LED_0603_1608Metric", "RED", "C2286", "KT-0603R", 0.0077, True, 0),
    "USB": ("Connector", "USB_C_Receptacle_USB2.0_16P", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "TYPE-C-31-M-12", "C165948", "TYPE-C-31-M-12", 0.1872, False, 0),
    "JST": ("Connector_Generic_MountingPin", "Conn_01x02_MountingPin", "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", "LiPo 400mAh", "C295747", "S2B-PH-SM4-TB(LF)(SN)", 0.2233, False, 180),
    "SW": ("Switch", "SW_Push", "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", "TS-1187A", "C318884", "TS-1187A-B-A-B", 0.0207, True, 0),
    "R330": ("Device", "R", "Resistor_SMD:R_0402_1005Metric", "330", "C25104", "0402WGF3300TCE", 0.0041, True, 0),
    "R1K": ("Device", "R", "Resistor_SMD:R_0402_1005Metric", "1k", "C11702", "0402WGF1001TCE", 0.0036, True, 0),
    "R5K1": ("Device", "R", "Resistor_SMD:R_0402_1005Metric", "5.1k", "C25905", "0402WGF5101TCE", 0.0024, True, 0),
    "R10K": ("Device", "R", "Resistor_SMD:R_0402_1005Metric", "10k", "C25744", "0402WGF1002TCE", 0.0033, True, 0),
    "R100K": ("Device", "R", "Resistor_SMD:R_0402_1005Metric", "100k", "C25741", "0402WGF1003TCE", 0.0015, True, 0),
    "C2N2": ("Device", "C", "Capacitor_SMD:C_0402_1005Metric", "2.2nF", "C1531", "0402B222K500NT", 0.0025, False, 0),
    "C100N": ("Device", "C", "Capacitor_SMD:C_0402_1005Metric", "100nF", "C1525", "CL05B104KO5NNNC", 0.0043, True, 0),
    "C1U": ("Device", "C", "Capacitor_SMD:C_0402_1005Metric", "1uF", "C52923", "CL05A105KA5NQNC", 0.0081, True, 0),
    "C10U": ("Device", "C", "Capacitor_SMD:C_0603_1608Metric", "10uF", "C19702", "CL10A106KP8NNNC", 0.0297, True, 0),
    "TP": ("Connector", "TestPoint", "TestPoint:TestPoint_Pad_D1.0mm", "TP", None, None, 0, False, 0),
    "HOLE": ("Mechanical", "MountingHole", "MountingHole:MountingHole_2.2mm_M2", "PIN HOLE", None, None, 0, False, 0),
}

G, V33 = "GND", "+3V3"

# (位号, 器件, {引脚号: 网络}, (原理图 x, y) mm)；未列出的引脚自动打 no-connect。
CIRCUIT = [
    # --- USB-C 输入与 ESD ---
    ("J1", "USB", {"A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS", "A1": G, "A12": G, "B1": G, "B12": G,
                   "S1": G, "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM"}, (330.2, 63.5)),
    ("R1", "R5K1", {"1": "CC1", "2": G}, (381, 45.72)),
    ("R2", "R5K1", {"1": "CC2", "2": G}, (398.78, 45.72)),
    ("U5", "ESD", {"1": "USB_DM", "2": G, "3": "USB_DP", "4": "USB_DP", "5": "VBUS", "6": "USB_DM"}, (388.62, 86.36)),
    # --- 充电与电源路径 ---
    ("U3", "CHG", {"4": "VBUS", "8": "VBUS", "3": G, "9": G, "1": G, "2": "PROG", "5": "VBAT", "7": "CHRG_N"}, (449.58, 63.5)),
    ("R3", "R10K", {"1": "PROG", "2": G}, (480.06, 76.2)),
    ("D65", "LEDR", {"2": "CHG_LED", "1": "CHRG_N"}, (430.53, 96.52)),
    ("R4", "R1K", {"1": "VBUS", "2": "CHG_LED"}, (457.2, 96.52)),
    ("C1", "C10U", {"1": "VBUS", "2": G}, (497.84, 63.5)),
    ("C2", "C10U", {"1": "VBAT", "2": G}, (515.62, 63.5)),
    ("J2", "JST", {"1": "VBAT", "2": G, "MP": G}, (546.1, 63.5)),
    ("D66", "SCHOTTKY", {"2": "VBUS", "1": "SYS"}, (347.98, 119.38)),
    ("Q1", "PMOS", {"1": "VBUS", "2": "SYS", "3": "VBAT"}, (381, 119.38)),
    ("R5", "R100K", {"1": "VBUS", "2": G}, (406.4, 119.38)),
    ("C3", "C10U", {"1": "SYS", "2": G}, (424.18, 119.38)),
    ("U4", "LDO", {"1": "SYS", "3": "SYS", "2": G, "5": V33}, (454.66, 119.38)),
    ("C4", "C10U", {"1": V33, "2": G}, (482.6, 119.38)),
    # --- 灯板供电开关 ---
    ("Q2", "PMOS", {"1": "LED_GATE", "2": "SYS", "3": "VLED"}, (347.98, 154.94)),
    ("R6", "R100K", {"1": "SYS", "2": "LED_GATE"}, (373.38, 154.94)),
    ("C5", "C100N", {"1": "SYS", "2": "LED_GATE"}, (391.16, 154.94)),
    ("R7", "R10K", {"1": "LED_GATE", "2": "LED_SINK"}, (408.94, 154.94)),
    ("Q3", "NMOS", {"1": "LED_EN", "2": G, "3": "LED_SINK"}, (434.34, 154.94)),
    ("R8", "R100K", {"1": "LED_EN", "2": G}, (459.74, 154.94)),
    ("C6", "C10U", {"1": "VLED", "2": G}, (482.6, 154.94)),
    ("C7", "C10U", {"1": "VLED", "2": G}, (500.38, 154.94)),
    ("R9", "R330", {"1": "LED_DATA", "2": "LED_DIN"}, (518.16, 154.94)),
    # --- MCU ---
    ("U1", "ESP", {"3": V33, "8": "EN", "12": "BAT_ADC", "5": "IO2_STRAP", "6": "LED_DATA", "19": "BTN_MODE", "20": "SCL",
                   "21": "SDA", "22": "IO8_STRAP", "23": "BTN_BRT", "30": "LED_EN", "26": "USB_DM", "27": "USB_DP",
                   **{str(n): G for n in [1, 2, 11, 14, *range(36, 54)]}}, (368.3, 226.06)),
    ("C8", "C10U", {"1": V33, "2": G}, (426.72, 200.66)),
    ("C9", "C100N", {"1": V33, "2": G}, (444.5, 200.66)),
    ("R10", "R10K", {"1": V33, "2": "EN"}, (462.28, 200.66)),
    ("C10", "C1U", {"1": "EN", "2": G}, (480.06, 200.66)),
    ("R11", "R10K", {"1": V33, "2": "IO2_STRAP"}, (497.84, 200.66)),
    ("R12", "R10K", {"1": V33, "2": "IO8_STRAP"}, (515.62, 200.66)),
    ("R13", "R10K", {"1": V33, "2": "BTN_BRT"}, (533.4, 200.66)),
    ("R14", "R10K", {"1": V33, "2": "BTN_MODE"}, (551.18, 200.66)),
    ("SW1", "SW", {"1": "BTN_MODE", "2": G}, (441.96, 236.22)),
    ("SW2", "SW", {"1": "BTN_BRT", "2": G}, (480.06, 236.22)),
    ("R15", "R100K", {"1": "VBAT", "2": "BAT_ADC"}, (508, 236.22)),
    ("R16", "R100K", {"1": "BAT_ADC", "2": G}, (525.78, 236.22)),
    ("C11", "C100N", {"1": "BAT_ADC", "2": G}, (543.56, 236.22)),
    # --- IMU ---
    ("U2", "IMU", {"8": V33, "13": V33, "18": G, "1": G, "9": G, "11": G, "10": "REGOUT", "20": "CPOUT", "23": "SCL", "24": "SDA"}, (368.3, 304.8)),
    ("C12", "C100N", {"1": "REGOUT", "2": G}, (416.56, 304.8)),
    ("C13", "C2N2", {"1": "CPOUT", "2": G}, (434.34, 304.8)),
    ("C14", "C100N", {"1": V33, "2": G}, (452.12, 304.8)),
    ("C15", "C100N", {"1": V33, "2": G}, (469.9, 304.8)),
    ("R17", "R5K1", {"1": V33, "2": "SDA"}, (487.68, 304.8)),
    ("R18", "R5K1", {"1": V33, "2": "SCL"}, (505.46, 304.8)),
    # --- 测试点与机械孔 ---
    ("TP1", "TP", {"1": V33}, (330.2, 353.06)),
    ("TP2", "TP", {"1": G}, (347.98, 353.06)),
    ("TP3", "TP", {"1": "EN"}, (365.76, 353.06)),
    ("H1", "HOLE", {}, (449.58, 353.06)),
    ("H2", "HOLE", {}, (467.36, 353.06)),
]
# 16 颗 LED 去耦：每 2×2 灯一颗
CIRCUIT += [(f"C{16 + i}", "C100N", {"1": "VLED", "2": G}, (38.1 + 17.78 * i, 353.06)) for i in range(16)]

N = 8  # 8×8


def led_chain():
    """灯链顺序：D1 在正面左下角，自下而上蛇形。返回 [(row, col, 角度)]，row 0 在最上。"""
    out = []
    for k in range(N):
        row = N - 1 - k
        cols = range(N) if k % 2 == 0 else range(N - 1, -1, -1)
        out += [(row, c, 180 if k % 2 == 0 else 0) for c in cols]
    return out


def led_net(i):
    """第 i 颗（0 起）的 DIN 网络。"""
    return "LED_DIN" if i == 0 else f"LED_D{i}"
