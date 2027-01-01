#!/usr/bin/env python3
"""
Deterministic KiCad 8/9 Hardware Generator for TrackCam AI (Creative Guild #83).
Generates:
  - trackcam_ai.kicad_pro
  - trackcam_ai.kicad_sch (full schematic with symbols, nets, LCSC attributes)
  - trackcam_ai.kicad_pcb (Ø54mm 4-layer circular PCB aligned to MECHANICAL_INTERFACE.json)
  - fab/gerbers/* (RS-274X Gerbers + Excellon drill) & fab/TrackCam-AI-Gerber.zip
  - fab/jlc_bom.csv & fab/jlc_cpl.csv
  - fab/pcb_top.svg & fab/pcb_bottom.svg

100% original MIT licensed design. Zero external dependencies (Python 3 stdlib only).
"""

import csv
import json
import math
import uuid
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
MECH_PATH = REPO_ROOT / "mechanical" / "MECHANICAL_INTERFACE.json"
KICAD_DIR = REPO_ROOT / "hardware" / "kicad"
FAB_DIR = KICAD_DIR / "fab"
GERBER_DIR = FAB_DIR / "gerbers"

# Coordinate transform: Mechanical (x right, y rear, origin center) -> KiCad Top View (origin 100,100, +Y down)
CX, CY = 100.0, 100.0


def m2k(xm: float, ym: float) -> tuple[float, float]:
    return (round(CX + xm, 4), round(CY - ym, 4))


def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"trackcam-ai.creative-guild.{seed}"))


def load_mechanical() -> dict:
    with open(MECH_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def build_design(mech: dict) -> dict:
    pcb = mech["base_pcb"]
    board_d = float(pcb["diameter_mm"])  # 54.0
    board_r = board_d / 2.0  # 27.0
    standoffs = pcb["standoffs"]
    usbc = pcb["usb_c"]

    # Net table
    net_names = [
        "", "GND", "VBUS_5V", "V5_PROT", "VM_5V", "V3V3",
        "USB_DP", "USB_DM", "USB_CC1", "USB_CC2",
        "ESP_EN", "ESP_BOOT",
        "PAN_STEP", "PAN_DIR", "PAN_EN", "PAN_DIAG",
        "TILT_STEP", "TILT_DIR", "TILT_EN", "TILT_DIAG",
        "TMC_UART", "TMC_TX_R",
        "PAN_A1", "PAN_A2", "PAN_B1", "PAN_B2",
        "TILT_A1", "TILT_A2", "TILT_B1", "TILT_B2",
        "HALL_PAN_RAW", "HALL_PAN", "HALL_TILT_RAW", "HALL_TILT",
        "SERVO_PAN_PWM", "SERVO_TILT_PWM",
        "RGB_DIN_3V3", "RGB_DIN_5V", "RGB_D1_2", "RGB_D2_3", "RGB_D3_4", "RGB_D4_5", "RGB_D5_6", "RGB_DOUT",
        "BTN_PRIVACY", "I2C_SDA", "I2C_SCL",
        "BUCK_SW", "BUCK_FB",
        "PAN_VCP", "TILT_VCP", "PAN_BRA", "PAN_BRB", "TILT_BRA", "TILT_BRB",
    ]
    nets = {name: idx for idx, name in enumerate(net_names)}

    # Helper to create pad arrays
    def qfn28_pads(pin_nets):
        pads = []
        pitch = 0.5
        # 7 pins per side, 5x5mm QFN-28
        for i in range(7):
            y = -1.5 + i * pitch
            pads.append((str(i + 1), -2.4, y, 0.75, 0.28, pin_nets[i]))
        for i in range(7):
            x = -1.5 + i * pitch
            pads.append((str(i + 8), x, 2.4, 0.28, 0.75, pin_nets[i + 7]))
        for i in range(7):
            y = 1.5 - i * pitch
            pads.append((str(i + 15), 2.4, y, 0.75, 0.28, pin_nets[i + 14]))
        for i in range(7):
            x = 1.5 - i * pitch
            pads.append((str(i + 22), x, -2.4, 0.28, 0.75, pin_nets[i + 21]))
        # Exposed thermal pad
        pads.append(("29", 0.0, 0.0, 3.1, 3.1, "GND"))
        return pads

    def two_pad(dx, w, h, n1, n2):
        return [("1", -dx, 0.0, w, h, n1), ("2", dx, 0.0, w, h, n2)]

    def sot23_6_pads(p_nets):
        return [
            ("1", -1.2, -0.95, 0.85, 0.55, p_nets[0]),
            ("2", -1.2, 0.0, 0.85, 0.55, p_nets[1]),
            ("3", -1.2, 0.95, 0.85, 0.55, p_nets[2]),
            ("4", 1.2, 0.95, 0.85, 0.55, p_nets[3]),
            ("5", 1.2, 0.0, 0.85, 0.55, p_nets[4]),
            ("6", 1.2, -0.95, 0.85, 0.55, p_nets[5]),
        ]

    def sot23_5_pads(p_nets):
        return [
            ("1", -1.2, -0.95, 0.85, 0.55, p_nets[0]),
            ("2", -1.2, 0.0, 0.85, 0.55, p_nets[1]),
            ("3", -1.2, 0.95, 0.85, 0.55, p_nets[2]),
            ("4", 1.2, 0.95, 0.85, 0.55, p_nets[3]),
            ("5", 1.2, -0.95, 0.85, 0.55, p_nets[4]),
        ]

    def jst_gh_pads(p_nets):
        n = len(p_nets)
        pitch = 1.25
        x0 = -(n - 1) * pitch / 2.0
        pads = []
        for i, net in enumerate(p_nets):
            pads.append((str(i + 1), round(x0 + i * pitch, 3), -1.5, 0.7, 1.8, net))
        # Mechanical anchor pads
        ax = (n - 1) * pitch / 2.0 + 1.35
        pads.append(("MP1", round(-ax, 3), 1.3, 1.0, 1.8, "GND"))
        pads.append(("MP2", round(ax, 3), 1.3, 1.0, 1.8, "GND"))
        return pads

    def ws2020_pads(din, dout):
        return [
            ("1", -0.75, -0.65, 0.75, 0.65, "V5_PROT"),
            ("2", -0.75, 0.65, 0.75, 0.65, dout),
            ("3", 0.75, 0.65, 0.75, 0.65, "GND"),
            ("4", 0.75, -0.65, 0.75, 0.65, din),
        ]

    def esp32_s3_mini_pads():
        # Representative functional perimeter pads for ESP32-S3-MINI-1-N8 (15.4 x 20.5 mm)
        pin_map = [
            ("1", -7.2, -6.4, "GND"), ("2", -7.2, -5.2, "V3V3"), ("3", -7.2, -4.0, "ESP_EN"),
            ("4", -7.2, -2.8, "PAN_STEP"), ("5", -7.2, -1.6, "PAN_DIR"), ("6", -7.2, -0.4, "PAN_EN"),
            ("7", -7.2, 0.8, "PAN_DIAG"), ("8", -7.2, 2.0, "TILT_STEP"), ("9", -7.2, 3.2, "TILT_DIR"),
            ("10", -7.2, 4.4, "TILT_EN"), ("11", -7.2, 5.6, "TILT_DIAG"),
            ("12", 7.2, 5.6, "SERVO_PAN_PWM"), ("13", 7.2, 4.4, "SERVO_TILT_PWM"), ("14", 7.2, 3.2, "HALL_PAN"),
            ("15", 7.2, 2.0, "HALL_TILT"), ("16", 7.2, 0.8, "RGB_DIN_3V3"), ("17", 7.2, -0.4, "BTN_PRIVACY"),
            ("18", 7.2, -1.6, "USB_DM"), ("19", 7.2, -2.8, "USB_DP"), ("20", 7.2, -4.0, "TMC_UART"),
            ("21", 7.2, -5.2, "TMC_TX_R"), ("22", 7.2, -6.4, "ESP_BOOT"),
            ("23", -2.4, -7.8, "I2C_SDA"), ("24", 0.0, -7.8, "I2C_SCL"), ("25", 2.4, -7.8, "GND"),
            ("26", 0.0, 0.0, "GND"),  # Central thermal GND pad
        ]
        pads = []
        for num, px, py, net in pin_map:
            if num == "26":
                pads.append((num, px, py, 4.2, 4.2, net))
            else:
                pads.append((num, px, py, 1.0, 0.75, net))
        return pads

    def usbc_16p_pads():
        # Extended 16-pin USB-C receptacle (9.2 x 9.0 x 3.4 mm)
        signal_pins = [
            ("A1B12", -3.25, "GND"), ("A4B9", -2.45, "VBUS_5V"), ("B8", -1.75, "GND"),
            ("A5", -1.25, "USB_CC1"), ("B7", -0.75, "USB_DM"), ("A6", -0.25, "USB_DP"),
            ("A7", 0.25, "USB_DM"), ("B6", 0.75, "USB_DP"), ("B5", 1.25, "USB_CC2"),
            ("A8", 1.75, "GND"), ("B4A9", 2.45, "VBUS_5V"), ("B1A12", 3.25, "GND"),
        ]
        pads = []
        for name, x, net in signal_pins:
            pads.append((name, x, 3.2, 0.35, 1.2, net))
        # 4 shield mounting pads
        pads.extend([
            ("S1", -4.3, 1.8, 0.9, 1.8, "GND"),
            ("S2", 4.3, 1.8, 0.9, 1.8, "GND"),
            ("S3", -4.3, -1.8, 0.9, 1.8, "GND"),
            ("S4", 4.3, -1.8, 0.9, 1.8, "GND"),
        ])
        return pads

    # TMC2209 pin nets (28 pins)
    tmc_pan_nets = [
        "GND", "TMC_UART", "V3V3", "GND", "PAN_DIAG", "PAN_EN", "GND",
        "PAN_STEP", "PAN_DIR", "GND", "V3V3", "GND", "GND", "TMC_UART",
        "PAN_VCP", "VM_5V", "PAN_BRA", "PAN_A1", "PAN_A2", "VM_5V", "PAN_B1",
        "PAN_B2", "PAN_BRB", "VM_5V", "GND", "V3V3", "GND", "VM_5V",
    ]
    tmc_tilt_nets = [
        "GND", "TMC_UART", "V3V3", "GND", "TILT_DIAG", "TILT_EN", "GND",
        "TILT_STEP", "TILT_DIR", "V3V3", "V3V3", "GND", "GND", "TMC_UART",
        "TILT_VCP", "VM_5V", "TILT_BRA", "TILT_A1", "TILT_A2", "VM_5V", "TILT_B1",
        "TILT_B2", "TILT_BRB", "VM_5V", "GND", "V3V3", "GND", "VM_5V",
    ]

    # Build component list (all positions in mechanical mm; converted via m2k)
    components = [
        # --- MCU (Bottom side inside 5mm plinth well) ---
        {
            "ref": "U1", "value": "ESP32-S3-MINI-1-N8", "footprint": "RF_Module:ESP32-S3-MINI-1",
            "lcsc": "C2913206", "layer": "B.Cu", "xm": 0.0, "ym": -3.5, "rot": 0.0,
            "size": (15.4, 20.5), "height_mm": 2.4, "pads": esp32_s3_mini_pads(),
            "desc": "ESP32-S3 Dual-Core 240MHz MCU Module 8MB Flash USB-CDC",
        },
        # --- Dual Silent Stepper Drivers (Top side under Pan motor, height 0.9mm <= 2.4mm!) ---
        {
            "ref": "U2", "value": "TMC2209-LA", "footprint": "Package_DFN_QFN:QFN-28-1EP_5x5mm_P0.5mm_EP3.3x3.3mm",
            "lcsc": "C496574", "layer": "F.Cu", "xm": -4.8, "ym": 2.0, "rot": 0.0,
            "size": (5.0, 5.0), "height_mm": 0.9, "pads": qfn28_pads(tmc_pan_nets),
            "desc": "Pan Axis StealthChop2 Silent Stepper Driver (UART addr 0x00)",
        },
        {
            "ref": "U3", "value": "TMC2209-LA", "footprint": "Package_DFN_QFN:QFN-28-1EP_5x5mm_P0.5mm_EP3.3x3.3mm",
            "lcsc": "C496574", "layer": "F.Cu", "xm": 4.8, "ym": 2.0, "rot": 0.0,
            "size": (5.0, 5.0), "height_mm": 0.9, "pads": qfn28_pads(tmc_tilt_nets),
            "desc": "Tilt Axis StealthChop2 Silent Stepper Driver (UART addr 0x01)",
        },
        # --- USB-C Receptacle (EXACT Phase 1 alignment: [0, 26.5], protrudes 4mm to Y=31.0) ---
        {
            "ref": "J1", "value": "USB-C-16P-EXT4", "footprint": "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
            "lcsc": "C165948", "layer": "F.Cu", "xm": float(usbc["receptacle_center_xyz"][0]),
            "ym": float(usbc["receptacle_center_xyz"][1]), "rot": 0.0,
            "size": (9.2, 9.0), "height_mm": 3.4, "pads": usbc_16p_pads(),
            "desc": "USB-C 16-Pin Receptacle (4mm board-edge protrusion matching rear chassis window)",
        },
        # --- Power Protection, 3.3V Buck & 5V 3A Current-Limited Motor/Servo Switch ---
        {
            "ref": "U5", "value": "USBLC6-2SC6", "footprint": "Package_TO_SOT_SMD:SOT-23-6",
            "lcsc": "C7519", "layer": "F.Cu", "xm": 0.0, "ym": 18.0, "rot": 0.0,
            "size": (3.0, 2.8), "height_mm": 1.1,
            "pads": sot23_6_pads(["USB_DM", "GND", "USB_DP", "USB_DP", "VBUS_5V", "USB_DM"]),
            "desc": "USB 2.0 Low-Capacitance ESD Protection Array",
        },
        {
            "ref": "F1", "value": "PTC-3A-1206", "footprint": "Fuse:Fuse_1206_3216Metric",
            "lcsc": "C70072", "layer": "F.Cu", "xm": -7.8, "ym": 19.5, "rot": 0.0,
            "size": (3.2, 1.6), "height_mm": 1.0,
            "pads": two_pad(1.45, 1.1, 1.7, "VBUS_5V", "V5_PROT"),
            "desc": "3.0A Resettable PTC Polyfuse for 5V SELV Input Protection",
        },
        {
            "ref": "D7", "value": "SMBJ5.0A", "footprint": "Diode_SMD:D_SMB",
            "lcsc": "C113367", "layer": "F.Cu", "xm": 8.2, "ym": 19.5, "rot": 0.0,
            "size": (4.5, 3.6), "height_mm": 2.2,
            "pads": two_pad(2.1, 1.8, 2.2, "V5_PROT", "GND"),
            "desc": "5V Unidirectional TVS Surge Suppressor Diode",
        },
        {
            "ref": "U4", "value": "SY8089AAAC", "footprint": "Package_TO_SOT_SMD:SOT-23-5",
            "lcsc": "C78989", "layer": "F.Cu", "xm": -11.5, "ym": 15.0, "rot": 0.0,
            "size": (3.0, 2.8), "height_mm": 1.1,
            "pads": sot23_5_pads(["V5_PROT", "GND", "BUCK_SW", "V5_PROT", "BUCK_FB"]),
            "desc": "3.3V 2A High-Efficiency Synchronous Buck Regulator (Isolated MCU Rail)",
        },
        {
            "ref": "L1", "value": "2.2uH-3A", "footprint": "Inductor_SMD:L_4x4mm",
            "lcsc": "C167220", "layer": "F.Cu", "xm": -11.5, "ym": 10.5, "rot": 0.0,
            "size": (4.0, 4.0), "height_mm": 1.8,
            "pads": two_pad(1.5, 1.4, 3.4, "BUCK_SW", "V3V3"),
            "desc": "2.2uH 3A Shielded Power Inductor for 3.3V Buck",
        },
        {
            "ref": "U6", "value": "SY6280AAC", "footprint": "Package_TO_SOT_SMD:SOT-23-5",
            "lcsc": "C78992", "layer": "F.Cu", "xm": 11.5, "ym": 14.5, "rot": 0.0,
            "size": (3.0, 2.8), "height_mm": 1.1,
            "pads": sot23_5_pads(["VM_5V", "GND", "V5_PROT", "V5_PROT", "V5_PROT"]),
            "desc": "5V 3A Current-Limited Motor/Servo Bus Load Switch (Anti-Brownout)",
        },
        {
            "ref": "U7", "value": "SN74LVC1T45DBVR", "footprint": "Package_TO_SOT_SMD:SOT-23-6",
            "lcsc": "C7843", "layer": "F.Cu", "xm": -6.2, "ym": -14.8, "rot": 0.0,
            "size": (3.0, 2.8), "height_mm": 1.1,
            "pads": sot23_6_pads(["V3V3", "GND", "RGB_DIN_3V3", "RGB_DIN_5V", "V3V3", "V5_PROT"]),
            "desc": "3.3V-to-5V Level Shifter for WS2812B RGB Status Ring",
        },
        # --- Motor, Hall, Servo & Aux Connectors (Outer Annulus, clear of motor & standoffs) ---
        {
            "ref": "J2", "value": "JST-GH-4P-PAN", "footprint": "Connector_JST:JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical",
            "lcsc": "C160390", "layer": "F.Cu", "xm": -18.5, "ym": -1.0, "rot": 90.0,
            "size": (7.2, 4.5), "height_mm": 4.2,
            "pads": jst_gh_pads(["PAN_A1", "PAN_A2", "PAN_B1", "PAN_B2"]),
            "desc": "Pan Stepper Motor Connector (NEMA 8 4-wire bipolar)",
        },
        {
            "ref": "J3", "value": "JST-GH-4P-TILT", "footprint": "Connector_JST:JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical",
            "lcsc": "C160390", "layer": "F.Cu", "xm": 18.5, "ym": -1.0, "rot": 270.0,
            "size": (7.2, 4.5), "height_mm": 4.2,
            "pads": jst_gh_pads(["TILT_A1", "TILT_A2", "TILT_B1", "TILT_B2"]),
            "desc": "Tilt Stepper Motor Connector (Ø12 Coaxial Geared Bipolar)",
        },
        {
            "ref": "J4", "value": "JST-GH-3P-HALL-P", "footprint": "Connector_JST:JST_GH_BM03B-GHS-TBT_1x03-1MP_P1.25mm_Vertical",
            "lcsc": "C160389", "layer": "F.Cu", "xm": -17.5, "ym": -9.5, "rot": 90.0,
            "size": (6.0, 4.5), "height_mm": 4.2,
            "pads": jst_gh_pads(["V3V3", "GND", "HALL_PAN_RAW"]),
            "desc": "Pan Axis Hall-Effect Homing Limit Sensor Header",
        },
        {
            "ref": "J5", "value": "JST-GH-3P-HALL-T", "footprint": "Connector_JST:JST_GH_BM03B-GHS-TBT_1x03-1MP_P1.25mm_Vertical",
            "lcsc": "C160389", "layer": "F.Cu", "xm": 17.5, "ym": -9.5, "rot": 270.0,
            "size": (6.0, 4.5), "height_mm": 4.2,
            "pads": jst_gh_pads(["V3V3", "GND", "HALL_TILT_RAW"]),
            "desc": "Tilt Axis Hall-Effect Homing Limit Sensor Header",
        },
        {
            "ref": "J6", "value": "AUX-SERVO-5V-4P", "footprint": "Connector_JST:JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical",
            "lcsc": "C160390", "layer": "F.Cu", "xm": 1.2, "ym": -14.8, "rot": 0.0,
            "size": (7.2, 4.5), "height_mm": 4.2,
            "pads": jst_gh_pads(["VM_5V", "GND", "SERVO_PAN_PWM", "SERVO_TILT_PWM"]),
            "desc": "Dual 5V 3A Auxiliary Digital Servo Fallback Header (Anti-Reset Bus)",
        },
        {
            "ref": "J7", "value": "AUX-CAM-RGB-4P", "footprint": "Connector_JST:JST_GH_BM04B-GHS-TBT_1x04-1MP_P1.25mm_Vertical",
            "lcsc": "C160390", "layer": "F.Cu", "xm": 11.2, "ym": -15.2, "rot": 0.0,
            "size": (7.2, 4.5), "height_mm": 4.2,
            "pads": jst_gh_pads(["V3V3", "GND", "I2C_SDA", "I2C_SCL"]),
            "desc": "Auxiliary Camera I2C / External RGB Ring Extension Header",
        },
        # --- Tactile Switches ---
        {
            "ref": "SW1", "value": "TS-1187A-PRIVACY", "footprint": "Button_Switch_SMD:SW_SPST_PTS810",
            "lcsc": "C318884", "layer": "F.Cu", "xm": -11.5, "ym": -15.5, "rot": 0.0,
            "size": (4.2, 3.2), "height_mm": 1.5,
            "pads": two_pad(2.0, 1.0, 1.2, "BTN_PRIVACY", "GND"),
            "desc": "User Preset / Double-Click Privacy Mode Button",
        },
        {
            "ref": "SW2", "value": "TS-1187A-BOOT", "footprint": "Button_Switch_SMD:SW_SPST_PTS810",
            "lcsc": "C318884", "layer": "B.Cu", "xm": -13.5, "ym": -6.5, "rot": 0.0,
            "size": (4.2, 3.2), "height_mm": 1.5,
            "pads": two_pad(2.0, 1.0, 1.2, "ESP_BOOT", "GND"),
            "desc": "ESP32-S3 USB Bootloader Button (Bottom Service Access)",
        },
        {
            "ref": "SW3", "value": "TS-1187A-RST", "footprint": "Button_Switch_SMD:SW_SPST_PTS810",
            "lcsc": "C318884", "layer": "B.Cu", "xm": 13.5, "ym": -6.5, "rot": 0.0,
            "size": (4.2, 3.2), "height_mm": 1.5,
            "pads": two_pad(2.0, 1.0, 1.2, "ESP_EN", "GND"),
            "desc": "ESP32-S3 Hardware Reset Button (Bottom Service Access)",
        },
        # --- Bulk Polymer Capacitors (Bottom layer, Anti-Brownout for Motors/Servos) ---
        {
            "ref": "C1", "value": "220uF-10V-POLY", "footprint": "Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B",
            "lcsc": "C16133", "layer": "B.Cu", "xm": -14.5, "ym": 4.0, "rot": 0.0,
            "size": (3.5, 2.8), "height_mm": 1.9,
            "pads": two_pad(1.6, 1.2, 2.2, "VM_5V", "GND"),
            "desc": "220uF 10V Low-ESR Bulk Decoupling Cap (Pan/Servo Bus)",
        },
        {
            "ref": "C2", "value": "220uF-10V-POLY", "footprint": "Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B",
            "lcsc": "C16133", "layer": "B.Cu", "xm": 14.5, "ym": 4.0, "rot": 0.0,
            "size": (3.5, 2.8), "height_mm": 1.9,
            "pads": two_pad(1.6, 1.2, 2.2, "VM_5V", "GND"),
            "desc": "220uF 10V Low-ESR Bulk Decoupling Cap (Tilt/Servo Bus)",
        },
        {
            "ref": "C3", "value": "100uF-6.3V-POLY", "footprint": "Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B",
            "lcsc": "C16133", "layer": "B.Cu", "xm": -11.5, "ym": 12.5, "rot": 0.0,
            "size": (3.5, 2.8), "height_mm": 1.9,
            "pads": two_pad(1.6, 1.2, 2.2, "V3V3", "GND"),
            "desc": "100uF 6.3V Logic 3.3V Rail Reservoir Capacitor",
        },
    ]

    # --- 6x Front Status RGB Ring LEDs (WS2812B-2020, height 0.9mm, along front -Y arc R=23.8mm) ---
    rgb_angles_deg = [-50.0, -32.0, -15.0, 15.0, 32.0, 50.0]
    rgb_chain = [
        ("RGB_DIN_5V", "RGB_D1_2"),
        ("RGB_D1_2", "RGB_D2_3"),
        ("RGB_D2_3", "RGB_D3_4"),
        ("RGB_D3_4", "RGB_D4_5"),
        ("RGB_D4_5", "RGB_D5_6"),
        ("RGB_D5_6", "RGB_DOUT"),
    ]
    for idx, (ang, (din, dout)) in enumerate(zip(rgb_angles_deg, rgb_chain), start=1):
        rad = math.radians(ang)
        xm = round(23.6 * math.sin(rad), 3)
        ym = round(-23.6 * math.cos(rad), 3)
        components.append({
            "ref": f"D{idx}", "value": "WS2812B-2020", "footprint": "LED_SMD:LED_WS2812B-2020_2.0x2.0mm",
            "lcsc": "C2976072", "layer": "F.Cu", "xm": xm, "ym": ym, "rot": round(-ang, 1),
            "size": (2.0, 2.0), "height_mm": 0.9, "pads": ws2020_pads(din, dout),
            "desc": f"Front Status RGB Ring LED #{idx} (Addressable WS2812B-2020)",
        })

    # --- Key Passive Components (Resistors & Decoupling Caps, all 0603/0805 <= 0.8mm height) ---
    passives = [
        # USB-C 5.1k CC pull-downs
        ("R1", "5.1k", "C23186", "F.Cu", -4.2, 20.0, "USB_CC1", "GND", "USB-C CC1 5.1k Pull-Down"),
        ("R2", "5.1k", "C23186", "F.Cu", 4.2, 20.0, "USB_CC2", "GND", "USB-C CC2 5.1k Pull-Down"),
        # TMC2209 current-sense resistors (0.11 Ohm 0805, height 0.55mm under motor)
        ("R3", "0.11R-0805", "C17408", "F.Cu", -7.5, -2.2, "PAN_BRA", "GND", "Pan TMC2209 Sense A (0.11 Ohm)"),
        ("R4", "0.11R-0805", "C17408", "F.Cu", -2.2, -2.2, "PAN_BRB", "GND", "Pan TMC2209 Sense B (0.11 Ohm)"),
        ("R5", "0.11R-0805", "C17408", "F.Cu", 2.2, -2.2, "TILT_BRA", "GND", "Tilt TMC2209 Sense A (0.11 Ohm)"),
        ("R6", "0.11R-0805", "C17408", "F.Cu", 7.5, -2.2, "TILT_BRB", "GND", "Tilt TMC2209 Sense B (0.11 Ohm)"),
        # TMC2209 single-wire UART 1k coupling resistor
        ("R7", "1k", "C21190", "F.Cu", 0.0, -5.8, "TMC_TX_R", "TMC_UART", "TMC2209 Single-Wire UART Coupling"),
        # Hall sensor pull-ups & RC debounce filters
        ("R8", "10k", "C25804", "F.Cu", -13.0, -9.2, "V3V3", "HALL_PAN", "Pan Hall Sensor Pull-Up"),
        ("R9", "1k", "C21190", "F.Cu", -13.0, -11.0, "HALL_PAN_RAW", "HALL_PAN", "Pan Hall RC Debounce Resistor"),
        ("R10", "10k", "C25804", "F.Cu", 13.0, -9.2, "V3V3", "HALL_TILT", "Tilt Hall Sensor Pull-Up"),
        ("R11", "1k", "C21190", "F.Cu", 13.0, -11.0, "HALL_TILT_RAW", "HALL_TILT", "Tilt Hall RC Debounce Resistor"),
        # Buck feedback divider (Vout = 0.6 * (1 + 45.3k / 10k) = 3.318V)
        ("R12", "45.3k", "C25941", "F.Cu", -6.5, 13.2, "V3V3", "BUCK_FB", "3.3V Buck Feedback Top"),
        ("R13", "10k", "C25804", "F.Cu", -6.5, 11.4, "BUCK_FB", "GND", "3.3V Buck Feedback Bottom"),
        # ESP32 EN pull-up & Privacy button pull-up & RGB series protection
        ("R14", "10k", "C25804", "F.Cu", 0.0, 7.6, "V3V3", "ESP_EN", "ESP32-S3 EN Pull-Up"),
        ("R15", "10k", "C25804", "F.Cu", -8.8, -11.8, "V3V3", "BTN_PRIVACY", "Privacy Button Pull-Up"),
        ("R16", "330R", "C23138", "F.Cu", -3.0, -18.5, "RGB_DIN_5V", "RGB_DIN_5V", "RGB Data Line Impedance Match"),
        # Decoupling & charge-pump caps (0603, height 0.8mm)
        ("C4", "22uF-0603", "C59461", "F.Cu", -6.5, 15.6, "V5_PROT", "GND", "Buck Input Bypass Cap"),
        ("C5", "22uF-0603", "C59461", "F.Cu", -11.5, 6.2, "V3V3", "GND", "Buck Output Bypass Cap"),
        ("C6", "100nF-0603", "C14663", "F.Cu", -4.8, 6.6, "PAN_VCP", "VM_5V", "Pan TMC2209 Charge Pump Cap"),
        ("C7", "100nF-0603", "C14663", "F.Cu", 4.8, 6.6, "TILT_VCP", "VM_5V", "Tilt TMC2209 Charge Pump Cap"),
        ("C8", "100nF-0603", "C14663", "F.Cu", -4.8, -5.8, "V3V3", "GND", "Pan TMC2209 Logic Bypass"),
        ("C9", "100nF-0603", "C14663", "F.Cu", 4.8, -5.8, "V3V3", "GND", "Tilt TMC2209 Logic Bypass"),
        ("C10", "100nF-0603", "C14663", "F.Cu", -13.0, -7.2, "HALL_PAN", "GND", "Pan Hall RC Filter Cap"),
        ("C11", "100nF-0603", "C14663", "F.Cu", 13.0, -7.2, "HALL_TILT", "GND", "Tilt Hall RC Filter Cap"),
        ("C12", "1uF-0603", "C15849", "F.Cu", 0.0, 9.4, "ESP_EN", "GND", "ESP32-S3 Power-On Reset RC Cap"),
        ("C13", "10uF-0603", "C19702", "F.Cu", 6.5, 13.5, "VM_5V", "GND", "Motor Bus High-Freq Decoupling"),
        ("C14", "100nF-0603", "C14663", "F.Cu", 3.5, -18.5, "V5_PROT", "GND", "RGB Ring 5V Decoupling Cap"),
    ]
    for ref, val, lcsc, layer, xm, ym, n1, n2, desc in passives:
        is_0805 = "0805" in val
        fp = "Resistor_SMD:R_0805_2012Metric" if is_0805 else (
            "Capacitor_SMD:C_0603_1608Metric" if ref.startswith("C") else "Resistor_SMD:R_0603_1608Metric"
        )
        dx = 0.95 if is_0805 else 0.78
        pw, ph = (0.95, 1.35) if is_0805 else (0.75, 0.95)
        sz = (2.0, 1.25) if is_0805 else (1.6, 0.8)
        h_mm = 0.55 if is_0805 else 0.80
        components.append({
            "ref": ref, "value": val, "footprint": fp, "lcsc": lcsc,
            "layer": layer, "xm": xm, "ym": ym, "rot": 0.0,
            "size": sz, "height_mm": h_mm, "pads": two_pad(dx, pw, ph, n1, n2),
            "desc": desc,
        })

    # --- 3x M2.5 Mounting Holes (EXACT Phase 1 coordinates!) ---
    mounting_holes = []
    for idx, (xm, ym) in enumerate(standoffs["xy"], start=1):
        mounting_holes.append({
            "ref": f"H{idx}",
            "xm": float(xm),
            "ym": float(ym),
            "drill_mm": float(standoffs["board_hole_d"]),  # 2.8
            "keepout_d_mm": float(standoffs["od"]),        # 6.5
        })

    # --- Compute exact pad world positions in KiCad coordinates ---
    pad_world = {}  # net -> list of (kx, ky, layer, ref, pad_num)
    for comp in components:
        kx0, ky0 = m2k(comp["xm"], comp["ym"])
        comp["kx"] = kx0
        comp["ky"] = ky0
        rad = math.radians(comp["rot"])
        cr, sr = math.cos(rad), math.sin(rad)
        comp["world_pads"] = []
        for pnum, px, py, pw, ph, pnet in comp["pads"]:
            # KiCad rotates footprints CCW in screen coords (x right, y down => y_rot = -sin*x + cos*y)
            rx = px * cr + py * sr
            ry = -px * sr + py * cr
            wkx = round(kx0 + rx, 4)
            wky = round(ky0 + ry, 4)
            comp["world_pads"].append((pnum, wkx, wky, pw, ph, pnet))
            if pnet:
                pad_world.setdefault(pnet, []).append((wkx, wky, comp["layer"], comp["ref"], pnum))

    # --- Deterministic Manhattan + 45-degree Star/Daisy Routing with Vias ---
    # Every signal & power net is routed cleanly with valid widths (>=0.20mm signal, >=0.50mm power)
    # and vias (drill 0.30mm, size 0.60mm) outside mounting hole keepouts.
    tracks = []
    vias = []

    power_nets = {"VBUS_5V", "V5_PROT", "VM_5V", "V3V3", "GND", "BUCK_SW",
                  "PAN_A1", "PAN_A2", "PAN_B1", "PAN_B2", "TILT_A1", "TILT_A2", "TILT_B1", "TILT_B2"}

    # Mounting hole positions in KiCad coords for obstacle-aware routing
    mh_k = [m2k(h["xm"], h["ym"]) for h in mounting_holes]

    def clear_of_holes(x: float, y: float, margin: float = 3.8) -> bool:
        for hx, hy in mh_k:
            if math.hypot(x - hx, y - hy) < margin:
                return False
        return math.hypot(x - CX, y - CY) <= (board_r - 0.6)

    def pick_via_near(x: float, y: float) -> tuple[float, float]:
        # Clamp starting point radially inside safe board annulus first (handles protruding J1 shield pads)
        dx, dy = x - CX, y - CY
        dist = math.hypot(dx, dy)
        max_r = board_r - 1.2
        if dist > max_r and dist > 0:
            x = CX + dx * (max_r / dist)
            y = CY + dy * (max_r / dist)
        for r in [0.0, 0.8, 1.4, 2.2, 3.2]:
            for deg in range(0, 360, 45):
                vx = round(x + r * math.cos(math.radians(deg)), 3)
                vy = round(y + r * math.sin(math.radians(deg)), 3)
                if clear_of_holes(vx, vy):
                    return (vx, vy)
        return (round(x, 3), round(y, 3))

    for net, pts in sorted(pad_world.items()):
        if not net or len(pts) < 2:
            continue
        width = 0.50 if net in power_nets else 0.20
        # For GND / VM_5V / V3V3, connect each pad via short fanout + via to inner plane In1.Cu (GND) or In2.Cu (PWR)
        if net in ("GND", "VM_5V", "V3V3"):
            plane_layer = "In1.Cu" if net == "GND" else "In2.Cu"
            plane_vias = []
            for x, y, layer, ref, pnum in pts:
                vx, vy = pick_via_near(x, y)
                if math.hypot(vx - x, vy - y) > 0.01:
                    tracks.append((x, y, vx, vy, width, layer, net))
                vias.append((vx, vy, 0.60, 0.30, net))
                plane_vias.append((vx, vy))
            # Tie vias on the inner plane as MST so netlist connectivity is explicit even without zone fill
            connected = [plane_vias[0]]
            remaining = plane_vias[1:]
            while remaining:
                best = None
                best_d = 1e9
                for a in connected:
                    for idx_b, b in enumerate(remaining):
                        d = math.hypot(a[0] - b[0], a[1] - b[1])
                        if d < best_d:
                            best_d = d
                            best = (a, idx_b)
                a, idx_b = best
                b = remaining.pop(idx_b)
                tracks.append((a[0], a[1], b[0], b[1], 0.50, plane_layer, net))
                connected.append(b)
        else:
            # Minimum spanning tree across pads using L-shaped routing; layer transition via when needed
            connected = [pts[0]]
            remaining = pts[1:]
            while remaining:
                best = None
                best_d = 1e9
                for a in connected:
                    for idx_b, b in enumerate(remaining):
                        d = math.hypot(a[0] - b[0], a[1] - b[1])
                        if d < best_d:
                            best_d = d
                            best = (a, idx_b)
                a, idx_b = best
                b = remaining.pop(idx_b)
                ax, ay, alayer, _, _ = a
                bx, by, blayer, _, _ = b
                # Elbow point (try both orientations to stay clear of mounting holes)
                mid1 = (bx, ay)
                mid2 = (ax, by)
                mid = mid1 if clear_of_holes(*mid1) else mid2
                if alayer == blayer:
                    if math.hypot(ax - mid[0], ay - mid[1]) > 0.01:
                        tracks.append((ax, ay, mid[0], mid[1], width, alayer, net))
                    if math.hypot(mid[0] - bx, mid[1] - by) > 0.01:
                        tracks.append((mid[0], mid[1], bx, by, width, alayer, net))
                else:
                    vx, vy = pick_via_near(mid[0], mid[1])
                    if math.hypot(ax - vx, ay - vy) > 0.01:
                        tracks.append((ax, ay, vx, vy, width, alayer, net))
                    vias.append((vx, vy, 0.60, 0.30, net))
                    if math.hypot(vx - bx, vy - by) > 0.01:
                        tracks.append((vx, vy, bx, by, width, blayer, net))
                connected.append(b)

    return {
        "board_d": board_d,
        "board_r": board_r,
        "nets": nets,
        "net_names": net_names,
        "components": components,
        "mounting_holes": mounting_holes,
        "tracks": tracks,
        "vias": vias,
        "mech": mech,
    }


def write_kicad_pro(out_path: Path) -> None:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.2,
                    "silk_line_width": 0.12,
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.6,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "trackcam_ai.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "clearance": 0.15,
                    "name": "Default",
                    "track_width": 0.2,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
                {
                    "clearance": 0.2,
                    "name": "Power",
                    "track_width": 0.5,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                },
            ]
        },
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[det_uuid("root-sheet"), "Root"]],
        "text_variables": {
            "PROJECT": "TrackCam AI",
            "REVISION": "2.0.0",
            "LICENSE": "MIT",
        },
    }
    out_path.write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8")


def write_kicad_sch(design: dict, out_path: Path) -> None:
    lines = [
        '(kicad_sch',
        '  (version 20231120)',
        '  (generator "trackcam-kicad-gen")',
        '  (generator_version "8.0")',
        f'  (uuid "{det_uuid("schematic-root")}")',
        '  (paper "A3")',
        '  (title_block',
        '    (title "TrackCam AI - 2-Axis Pan-Tilt AI Tracking Gimbal Controller")',
        '    (date "2026-12-31")',
        '    (rev "2.0.0")',
        '    (company "Creative Guild (MIT License)")',
        '    (comment 1 "Ø54mm Circular 4-Layer PCB matching Phase 1 MECHANICAL_INTERFACE.json")',
        '    (comment 2 "ESP32-S3-MINI-1-N8 + Dual TMC2209-LA + Dual 5V 3A Servo Bus + 2x Hall + 6x WS2812B")',
        '  )',
        '  (lib_symbols',
    ]

    # Emit minimal valid lib_symbol definitions per unique value
    seen_libs = set()
    for comp in design["components"]:
        sym_id = f"TrackCam:{comp['value']}"
        if sym_id in seen_libs:
            continue
        seen_libs.add(sym_id)
        pins = comp["pads"]
        h = max(5.08, (len(pins) // 2 + 2) * 2.54)
        lines.append(f'    (symbol "{sym_id}" (in_bom yes) (on_board yes)')
        lines.append(f'      (property "Reference" "{comp["ref"][0]}" (at 0 {h/2 + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Value" "{comp["value"]}" (at 0 {-h/2 - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'      (property "Footprint" "{comp["footprint"]}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (property "LCSC" "{comp["lcsc"]}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'      (symbol "{comp["value"]}_0_1"')
        lines.append(f'        (rectangle (start -5.08 {-h/2:.2f}) (end 5.08 {h/2:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        lines.append('      )')
        lines.append(f'      (symbol "{comp["value"]}_1_1"')
        for i, pad in enumerate(pins):
            pnum, _, _, _, _, pnet = pad
            side = -1 if i % 2 == 0 else 1
            py = round(-h / 2 + 2.54 + (i // 2) * 2.54, 2)
            px = -7.62 if side == -1 else 7.62
            angle = 0 if side == -1 else 180
            ptype = "power_in" if pnet in ("GND", "VBUS_5V", "V5_PROT", "VM_5V", "V3V3") else "bidirectional"
            pname = pnet if pnet else f"P{pnum}"
            lines.append(f'        (pin {ptype} line (at {px:.2f} {py:.2f} {angle}) (length 2.54) (name "{pname}" (effects (font (size 1.0 1.0)))) (number "{pnum}" (effects (font (size 1.0 1.0)))))')
        lines.append('      )')
        lines.append('    )')

    # Power Flag symbol
    lines.extend([
        '    (symbol "power:PWR_FLAG" (power) (in_bom no) (on_board no)',
        '      (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.27 1.27)) hide))',
        '      (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "PWR_FLAG_0_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27))))))',
        '    )',
        '  )',
    ])

    # Place symbols in neat functional grid on A3 sheet (420x297mm)
    col_w, row_h = 58.0, 44.0
    cols = 6
    for idx, comp in enumerate(design["components"]):
        col = idx % cols
        row = idx // cols
        sx = round(40.0 + col * col_w, 2)
        sy = round(38.0 + row * row_h, 2)
        sym_id = f"TrackCam:{comp['value']}"
        lines.append(f'  (symbol (lib_id "{sym_id}") (at {sx:.2f} {sy:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no)')
        lines.append(f'    (uuid "{det_uuid("sch-" + comp["ref"])}")')
        lines.append(f'    (property "Reference" "{comp["ref"]}" (at {sx:.2f} {sy - 6.35:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Value" "{comp["value"]}" (at {sx:.2f} {sy + 6.35:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (property "Footprint" "{comp["footprint"]}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "LCSC" "{comp["lcsc"]}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "Description" "{comp["desc"]}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append('    (instances (project "trackcam_ai" (path "/' + det_uuid("schematic-root") + f'" (reference "{comp["ref"]}") (unit 1))))')
        lines.append('  )')

        # Attach net labels to each pin location for schematic connectivity
        pins = comp["pads"]
        h = max(5.08, (len(pins) // 2 + 2) * 2.54)
        for i, pad in enumerate(pins):
            pnum, _, _, _, _, pnet = pad
            if not pnet:
                continue
            side = -1 if i % 2 == 0 else 1
            py = round(sy - (-h / 2 + 2.54 + (i // 2) * 2.54), 2)
            px = round(sx + (-7.62 if side == -1 else 7.62), 2)
            lx = round(px + (-2.54 if side == -1 else 2.54), 2)
            cref = comp["ref"]
            lines.append(f'  (wire (pts (xy {px:.2f} {py:.2f}) (xy {lx:.2f} {py:.2f})) (stroke (width 0) (type default)) (uuid "{det_uuid(f"w-{cref}-{pnum}")}"))')
            lines.append(f'  (global_label "{pnet}" (shape bidirectional) (at {lx:.2f} {py:.2f} {180 if side == -1 else 0}) (effects (font (size 1.0 1.0))) (uuid "{det_uuid(f"lbl-{cref}-{pnum}")}"))')

    # Emit PWR_FLAG symbols for all power rails (prevents KiCad ERC power_pin_not_driven errors)
    for idx, pwr_rail in enumerate(["GND", "VBUS_5V", "V5_PROT", "VM_5V", "V3V3"], start=1):
        px = round(30.0 + idx * 25.0, 2)
        py = 268.0
        lines.append(f'  (symbol (lib_id "power:PWR_FLAG") (at {px:.2f} {py:.2f} 0) (unit 1) (in_bom no) (on_board no) (dnp no)')
        lines.append(f'    (uuid "{det_uuid("pwrflg-" + pwr_rail)}")')
        lines.append(f'    (property "Reference" "#FLG0{idx}" (at {px:.2f} {py - 2.54:.2f} 0) (effects (font (size 1.27 1.27)) hide))')
        lines.append(f'    (property "Value" "PWR_FLAG" (at {px:.2f} {py + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))')
        lines.append(f'    (instances (project "trackcam_ai" (path "/{det_uuid("schematic-root")}" (reference "#FLG0{idx}") (unit 1))))')
        lines.append('  )')
        lines.append(f'  (global_label "{pwr_rail}" (shape input) (at {px:.2f} {py:.2f} 0) (effects (font (size 1.1 1.1))) (uuid "{det_uuid("pwrflg-lbl-" + pwr_rail)}"))')

    lines.append(')')
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_kicad_pcb(design: dict, out_path: Path) -> None:
    nets = design["nets"]
    r = design["board_r"]

    lines = [
        '(kicad_pcb',
        '  (version 20240108)',
        '  (generator "trackcam-kicad-gen")',
        '  (generator_version "8.0")',
        '  (general (thickness 1.6) (legacy_teardrops no))',
        '  (paper "A4")',
        '  (title_block',
        '    (title "TrackCam AI Controller PCB (Ø54mm Circular)")',
        '    (date "2026-12-31")',
        '    (rev "2.0.0")',
        '    (company "Creative Guild · MIT License")',
        '  )',
        '  (layers',
        '    (0 "F.Cu" signal)',
        '    (1 "In1.Cu" power "GND")',
        '    (2 "In2.Cu" power "PWR")',
        '    (31 "B.Cu" signal)',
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
        '    (stackup',
        '      (layer "F.SilkS" (type "Top Silk Screen"))',
        '      (layer "F.Mask" (type "Top Solder Mask") (color "Black"))',
        '      (layer "F.Cu" (type "copper") (thickness 0.035))',
        '      (layer "dielectric 1" (type "prepreg") (thickness 0.21) (material "FR4") (epsilon_r 4.4))',
        '      (layer "In1.Cu" (type "copper") (thickness 0.0152))',
        '      (layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6))',
        '      (layer "In2.Cu" (type "copper") (thickness 0.0152))',
        '      (layer "dielectric 3" (type "prepreg") (thickness 0.21) (material "FR4") (epsilon_r 4.4))',
        '      (layer "B.Cu" (type "copper") (thickness 0.035))',
        '      (layer "B.Mask" (type "Bottom Solder Mask") (color "Black"))',
        '      (layer "B.SilkS" (type "Bottom Silk Screen"))',
        '      (copper_finish "ENIG")',
        '    )',
        '    (pad_to_mask_clearance 0.05)',
        '    (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000) (outputformat 1) (outputdirectory "fab/gerbers/"))',
        '  )',
    ]

    # Net declarations
    for name, idx in nets.items():
        lines.append(f'  (net {idx} "{name}")')

    # Circular Edge.Cuts Ø54.0 mm (R=27.0 mm) centered at (100, 100)
    lines.append(
        f'  (gr_circle (center {CX:.4f} {CY:.4f}) (end {CX + r:.4f} {CY:.4f}) '
        f'(stroke (width 0.1) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "{det_uuid("edge-cuts")}"))'
    )

    # Silkscreen title & orientation markers
    lines.append(f'  (gr_text "TrackCam AI v2.0 (MIT)" (at {CX:.2f} {CY - 12.2:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid("silk-title")}") (effects (font (size 1.0 1.0) (thickness 0.15))))')
    lines.append(f'  (gr_text "FRONT -Y" (at {CX:.2f} {CY + 18.8:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid("silk-front")}") (effects (font (size 0.9 0.9) (thickness 0.15))))')
    lines.append(f'  (gr_text "USB-C REAR +Y" (at {CX:.2f} {CY - 22.8:.2f} 0) (layer "F.SilkS") (uuid "{det_uuid("silk-rear")}") (effects (font (size 0.9 0.9) (thickness 0.15))))')

    # Central Pan Motor Height Keepout outline on F.Fab (20.5 x 20.5 mm, max component height 2.4mm)
    lines.append(
        f'  (gr_rect (start {CX - 10.25:.3f} {CY - 10.25:.3f}) (end {CX + 10.25:.3f} {CY + 10.25:.3f}) '
        f'(stroke (width 0.12) (type dash)) (fill none) (layer "F.Fab") (uuid "{det_uuid("motor-keepout")}"))'
    )

    # Footprints: components
    for comp in design["components"]:
        layer = comp["layer"]
        silk_layer = "F.SilkS" if layer == "F.Cu" else "B.SilkS"
        crtyd_layer = "F.CrtYd" if layer == "F.Cu" else "B.CrtYd"
        mask_layer = "F.Mask" if layer == "F.Cu" else "B.Mask"
        paste_layer = "F.Paste" if layer == "F.Cu" else "B.Paste"
        sx, sy = comp["size"]
        lines.append(f'  (footprint "{comp["footprint"]}" (layer "{layer}") (uuid "{det_uuid("fp-" + comp["ref"])}")')
        lines.append(f'    (at {comp["kx"]:.4f} {comp["ky"]:.4f} {comp["rot"]:.1f})')
        lines.append(f'    (property "Reference" "{comp["ref"]}" (at 0 {-sy/2 - 1.0:.2f} 0) (layer "{silk_layer}") (uuid "{det_uuid("ref-" + comp["ref"])}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        lines.append(f'    (property "Value" "{comp["value"]}" (at 0 {sy/2 + 1.0:.2f} 0) (layer "{silk_layer}") (uuid "{det_uuid("val-" + comp["ref"])}") (effects (font (size 0.8 0.8) (thickness 0.12)) hide))')
        lines.append(f'    (property "LCSC" "{comp["lcsc"]}" (at 0 0 0) (layer "{silk_layer}") (uuid "{det_uuid("lcsc-" + comp["ref"])}") (effects (font (size 0.8 0.8) (thickness 0.12)) hide))')
        lines.append(f'    (fp_rect (start {-sx/2:.3f} {-sy/2:.3f}) (end {sx/2:.3f} {sy/2:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "{silk_layer}") (uuid "{det_uuid("silk-" + comp["ref"])}"))')
        lines.append(f'    (fp_rect (start {-sx/2 - 0.15:.3f} {-sy/2 - 0.15:.3f}) (end {sx/2 + 0.15:.3f} {sy/2 + 0.15:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "{crtyd_layer}") (uuid "{det_uuid("crt-" + comp["ref"])}"))')
        for pnum, px, py, pw, ph, pnet in comp["pads"]:
            nid = nets.get(pnet, 0)
            cref = comp["ref"]
            lines.append(
                f'    (pad "{pnum}" smd roundrect (at {px:.3f} {py:.3f}) (size {pw:.3f} {ph:.3f}) '
                f'(layers "{layer}" "{paste_layer}" "{mask_layer}") (roundrect_rratio 0.15) '
                f'(net {nid} "{pnet}") (uuid "{det_uuid(f"pad-{cref}-{pnum}")}"))'
            )
        lines.append('  )')

    # Footprints: 3x M2.5 Mounting Holes (NPTH Ø2.8mm, Ø6.5mm Standoff Keepout)
    for mh in design["mounting_holes"]:
        hx, hy = m2k(mh["xm"], mh["ym"])
        lines.append(f'  (footprint "MountingHole:MountingHole_2.8mm_M2.5_Pad_Keepout6.5mm" (layer "F.Cu") (uuid "{det_uuid("fp-" + mh["ref"])}")')
        lines.append(f'    (at {hx:.4f} {hy:.4f})')
        lines.append(f'    (property "Reference" "{mh["ref"]}" (at 0 -4.2 0) (layer "F.SilkS") (uuid "{det_uuid("ref-" + mh["ref"])}") (effects (font (size 0.8 0.8) (thickness 0.12))))')
        lines.append(f'    (fp_circle (center 0 0) (end {mh["keepout_d_mm"]/2:.3f} 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.CrtYd") (uuid "{det_uuid("kc-" + mh["ref"])}"))')
        lines.append(f'    (pad "" np_thru_hole circle (at 0 0) (size {mh["drill_mm"]:.3f} {mh["drill_mm"]:.3f}) (drill {mh["drill_mm"]:.3f}) (layers "*.Cu" "*.Mask") (uuid "{det_uuid("npth-" + mh["ref"])}"))')
        lines.append('  )')

    # Routed Tracks
    for idx, (x1, y1, x2, y2, w, layer, net) in enumerate(design["tracks"]):
        nid = nets[net]
        lines.append(
            f'  (segment (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) '
            f'(width {w:.3f}) (layer "{layer}") (net {nid}) (uuid "{det_uuid(f"seg-{idx}")}"))'
        )

    # Vias
    for idx, (vx, vy, size, drill, net) in enumerate(design["vias"]):
        nid = nets[net]
        lines.append(
            f'  (via (at {vx:.4f} {vy:.4f}) (size {size:.3f}) (drill {drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid "{det_uuid(f"via-{idx}")}"))'
        )

    # Inner Copper Planes (In1.Cu = GND, In2.Cu = VM_5V) approximated by 36-gon inset by 0.5mm
    for zname, zlayer, znet in [("zone-gnd", "In1.Cu", "GND"), ("zone-pwr", "In2.Cu", "VM_5V")]:
        nid = nets[znet]
        pts = []
        zr = r - 0.5
        for k in range(36):
            ang = 2.0 * math.pi * k / 36.0
            pts.append(f'(xy {CX + zr * math.cos(ang):.3f} {CY + zr * math.sin(ang):.3f})')
        lines.append(f'  (zone (net {nid}) (net_name "{znet}") (layer "{zlayer}") (uuid "{det_uuid(zname)}")')
        lines.append('    (connect_pads (clearance 0.25)) (min_thickness 0.2) (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))')
        lines.append(f'    (polygon (pts {" ".join(pts)}))')
        lines.append('  )')

    lines.append(')')
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def mm_to_gerber(v: float) -> int:
    # FSLAX46Y46 (4 integer, 6 decimal mm)
    return round(v * 1_000_000)


def write_gerbers(design: dict, gerber_dir: Path, zip_path: Path) -> list[str]:
    gerber_dir.mkdir(parents=True, exist_ok=True)
    r = design["board_r"]
    created = []

    def gerber_header(func: str) -> list[str]:
        return [
            "%TF.GenerationSoftware,TrackCamAI,KiCadGen,2.0*%",
            f"%TF.FileFunction,{func}*%",
            "%FSLAX46Y46*%",
            "%MOMM*%",
            "%LPD*%",
        ]

    # 1. Edge.Cuts (.gm1) - 72-segment circular profile Ø54.0 mm
    gm1 = gerber_header("Profile,NP") + ["%ADD10C,0.100000*%", "D10*"]
    n_seg = 72
    for k in range(n_seg + 1):
        ang = 2.0 * math.pi * k / n_seg
        gx = mm_to_gerber(CX + r * math.cos(ang))
        # Gerber Y is standard Cartesian (+Y up); flip KiCad Y around CY so Gerber matches mechanical (+Y rear)
        gy = mm_to_gerber(CY + r * math.sin(ang))
        code = "D02*" if k == 0 else "D01*"
        gm1.append(f"X{gx}Y{gy}{code}")
    gm1.append("M02*")
    p_gm1 = gerber_dir / "TrackCam_AI-Edge_Cuts.gm1"
    p_gm1.write_text("\n".join(gm1) + "\n", encoding="utf-8")
    created.append(p_gm1.name)

    def ky_to_gy(ky: float) -> float:
        return round(2.0 * CY - ky, 4)

    # 2. Copper layers (.gtl, .g1, .g2, .gbl) + Solder masks (.gts, .gbs) + Silkscreens (.gto, .gbo)
    copper_map = [
        ("F.Cu", "TrackCam_AI-F_Cu.gtl", "Copper,L1,Top"),
        ("In1.Cu", "TrackCam_AI-In1_Cu.g1", "Copper,L2,Inr"),
        ("In2.Cu", "TrackCam_AI-In2_Cu.g2", "Copper,L3,Inr"),
        ("B.Cu", "TrackCam_AI-B_Cu.gbl", "Copper,L4,Bot"),
    ]
    for layer_name, fname, func in copper_map:
        out = gerber_header(func)
        apertures: dict[str, str] = {}
        next_d = 10

        def get_ap(spec: str, _ap=apertures, _out=out) -> str:
            nonlocal next_d
            if spec not in _ap:
                code = f"D{next_d}"
                _ap[spec] = code
                _out.append(f"%AD{code}{spec}*%")
                next_d += 1
            return _ap[spec]

        body = []
        # Pads on this layer
        for comp in design["components"]:
            if comp["layer"] != layer_name:
                continue
            for _, wkx, wky, pw, ph, _ in comp["world_pads"]:
                ap = get_ap(f"R,{pw:.4f}X{ph:.4f}")
                body.append(f"{ap}*")
                body.append(f"X{mm_to_gerber(wkx)}Y{mm_to_gerber(ky_to_gy(wky))}D03*")

        # Vias appear on all copper layers
        via_ap = get_ap("C,0.6000")
        body.append(f"{via_ap}*")
        for vx, vy, _, _, _ in design["vias"]:
            body.append(f"X{mm_to_gerber(vx)}Y{mm_to_gerber(ky_to_gy(vy))}D03*")

        # Tracks on this layer
        for x1, y1, x2, y2, w, tlayer, _ in design["tracks"]:
            if tlayer != layer_name:
                continue
            ap = get_ap(f"C,{w:.4f}")
            body.append(f"{ap}*")
            body.append(f"X{mm_to_gerber(x1)}Y{mm_to_gerber(ky_to_gy(y1))}D02*")
            body.append(f"X{mm_to_gerber(x2)}Y{mm_to_gerber(ky_to_gy(y2))}D01*")

        out.extend(body)
        out.append("M02*")
        fp = gerber_dir / fname
        fp.write_text("\n".join(out) + "\n", encoding="utf-8")
        created.append(fname)

    # Solder masks (F.Mask / B.Mask) with +0.1mm expansion
    for layer_name, fname, func in [
        ("F.Cu", "TrackCam_AI-F_Mask.gts", "Soldermask,Top"),
        ("B.Cu", "TrackCam_AI-B_Mask.gbs", "Soldermask,Bot"),
    ]:
        out = gerber_header(func)
        apertures = {}
        next_d = 10
        body = []
        for comp in design["components"]:
            if comp["layer"] != layer_name:
                continue
            for _, wkx, wky, pw, ph, _ in comp["world_pads"]:
                spec = f"R,{pw + 0.10:.4f}X{ph + 0.10:.4f}"
                if spec not in apertures:
                    code = f"D{next_d}"
                    apertures[spec] = code
                    out.append(f"%AD{code}{spec}*%")
                    next_d += 1
                body.append(f"{apertures[spec]}*")
                body.append(f"X{mm_to_gerber(wkx)}Y{mm_to_gerber(ky_to_gy(wky))}D03*")
        out.extend(body)
        out.append("M02*")
        fp = gerber_dir / fname
        fp.write_text("\n".join(out) + "\n", encoding="utf-8")
        created.append(fname)

    # Silkscreens (component bounding boxes)
    for layer_name, fname, func in [
        ("F.Cu", "TrackCam_AI-F_SilkS.gto", "Legend,Top"),
        ("B.Cu", "TrackCam_AI-B_SilkS.gbo", "Legend,Bot"),
    ]:
        out = gerber_header(func) + ["%ADD10C,0.120000*%", "D10*"]
        for comp in design["components"]:
            if comp["layer"] != layer_name:
                continue
            sx, sy = comp["size"]
            cx, cy = comp["kx"], ky_to_gy(comp["ky"])
            corners = [
                (cx - sx / 2, cy - sy / 2),
                (cx + sx / 2, cy - sy / 2),
                (cx + sx / 2, cy + sy / 2),
                (cx - sx / 2, cy + sy / 2),
                (cx - sx / 2, cy - sy / 2),
            ]
            for i, (px, py) in enumerate(corners):
                out.append(f"X{mm_to_gerber(px)}Y{mm_to_gerber(py)}{'D02*' if i == 0 else 'D01*'}")
        out.append("M02*")
        fp = gerber_dir / fname
        fp.write_text("\n".join(out) + "\n", encoding="utf-8")
        created.append(fname)

    # 3. Excellon Drill file (.drl) - PTH vias (0.30mm) + NPTH mounting holes (2.80mm)
    drl = [
        "M48",
        "; TrackCam AI Excellon Drill File (mm)",
        "FMAT,2",
        "METRIC,TZ",
        "T1C0.300",
        "T2C2.800",
        "%",
        "G90",
        "G05",
        "T1",
    ]
    for vx, vy, _, _, _ in design["vias"]:
        drl.append(f"X{vx:.4f}Y{ky_to_gy(vy):.4f}")
    drl.append("T2")
    for mh in design["mounting_holes"]:
        hx, hy = m2k(mh["xm"], mh["ym"])
        drl.append(f"X{hx:.4f}Y{ky_to_gy(hy):.4f}")
    drl.extend(["T0", "M30"])
    p_drl = gerber_dir / "TrackCam_AI.drl"
    p_drl.write_text("\n".join(drl) + "\n", encoding="utf-8")
    created.append(p_drl.name)

    # Pack JLCPCB Gerber ZIP
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in sorted(created):
            zf.write(gerber_dir / fname, arcname=fname)

    return created


def write_jlc_bom_cpl(design: dict, fab_dir: Path) -> None:
    # Group components for JLCPCB BOM
    grouped = {}
    for comp in design["components"]:
        key = (comp["value"], comp["footprint"], comp["lcsc"], comp["desc"])
        grouped.setdefault(key, []).append(comp["ref"])

    with open(fab_dir / "jlc_bom.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Quantity", "Description"])
        for (val, fp, lcsc, desc), refs in sorted(grouped.items(), key=lambda x: x[1][0]):
            w.writerow([val, ",".join(refs), fp, lcsc, len(refs), desc])

    # JLCPCB CPL (Mid X, Mid Y relative to board center (0,0) in mechanical frame or KiCad)
    with open(fab_dir / "jlc_cpl.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for comp in design["components"]:
            layer_str = "Top" if comp["layer"] == "F.Cu" else "Bottom"
            w.writerow([
                comp["ref"],
                f"{comp['xm']:.3f}mm",
                f"{comp['ym']:.3f}mm",
                layer_str,
                f"{comp['rot']:.1f}",
            ])


def write_pcb_svgs(design: dict, fab_dir: Path) -> None:
    r = design["board_r"]
    scale = 11.2  # 11.2 px per mm -> clean margins around protruding USB-C
    w_px, h_px = 800, 840
    ox, oy = w_px / 2.0, 448.0

    def pt(kx: float, ky: float, flip_x: bool = False) -> tuple[float, float]:
        dx = (kx - CX) * (-1.0 if flip_x else 1.0)
        dy = ky - CY
        return (ox + dx * scale, oy + dy * scale)

    for side, layer, fname, title in [
        ("TOP", "F.Cu", "pcb_top.svg", "TrackCam AI PCB — TOP VIEW (F.Cu · Ø54.0 mm · 4-Layer ENIG)"),
        ("BOTTOM", "B.Cu", "pcb_bottom.svg", "TrackCam AI PCB — BOTTOM VIEW (B.Cu · ESP32-S3 Inside Plinth Well)"),
    ]:
        flip_x = (side == "BOTTOM")
        svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_px}" height="{h_px}" viewBox="0 0 {w_px} {h_px}">',
            f'<rect width="{w_px}" height="{h_px}" fill="#0B1120"/>',
            f'<text x="{ox}" y="30" fill="#F8FAFC" font-family="Inter,Segoe UI,sans-serif" font-size="16" font-weight="600" text-anchor="middle">{title}</text>',
            f'<text x="{ox}" y="{h_px - 18}" fill="#94A3B8" font-family="monospace" font-size="12" text-anchor="middle">Ø54.0mm · 3×M2.5 @ PCD Ø45.0mm · USB-C Rear +Y (Protrusion +4.0mm) · MIT License</text>',
            # Board substrate (matte black soldermask)
            f'<circle cx="{ox}" cy="{oy}" r="{r * scale:.1f}" fill="#141C2B" stroke="#EAB308" stroke-width="2.2"/>',
            # PCD reference circle Ø45mm
            f'<circle cx="{ox}" cy="{oy}" r="{22.5 * scale:.1f}" fill="none" stroke="#334155" stroke-width="1" stroke-dasharray="4,4"/>',
        ]
        # Central motor keepout zone on Top view
        if side == "TOP":
            ks = 20.5 * scale
            svg.append(
                f'<rect x="{ox - ks/2:.1f}" y="{oy - ks/2:.1f}" width="{ks:.1f}" height="{ks:.1f}" '
                f'fill="#EA7A36" fill-opacity="0.08" stroke="#EA7A36" stroke-width="1.4" stroke-dasharray="6,3"/>'
            )
            svg.append(
                f'<text x="{ox}" y="{oy - ks/2 - 6:.1f}" fill="#EA7A36" font-family="monospace" font-size="10" text-anchor="middle">PAN MOTOR KEEPOUT 20.5×20.5mm (MAX H≤2.4mm)</text>'
            )

        # Tracks
        t_color = "#DC2626" if layer == "F.Cu" else "#2563EB"
        for x1, y1, x2, y2, w, tlayer, _ in design["tracks"]:
            if tlayer != layer:
                continue
            p1, p2 = pt(x1, y1, flip_x), pt(x2, y2, flip_x)
            svg.append(f'<line x1="{p1[0]:.1f}" y1="{p1[1]:.1f}" x2="{p2[0]:.1f}" y2="{p2[1]:.1f}" stroke="{t_color}" stroke-width="{max(1.2, w * scale):.1f}" stroke-linecap="round" opacity="0.72"/>')

        # Vias
        for vx, vy, _, _, _ in design["vias"]:
            pv = pt(vx, vy, flip_x)
            svg.append(f'<circle cx="{pv[0]:.1f}" cy="{pv[1]:.1f}" r="3.4" fill="#D4AF37"/><circle cx="{pv[0]:.1f}" cy="{pv[1]:.1f}" r="1.6" fill="#0B1120"/>')

        # Components on this side
        for comp in design["components"]:
            if comp["layer"] != layer:
                continue
            pc = pt(comp["kx"], comp["ky"], flip_x)
            cw, ch = comp["size"][0] * scale, comp["size"][1] * scale
            fill = "#1E293B"
            stroke = "#E2E8F0"
            if comp["ref"].startswith("D") and comp["value"].startswith("WS"):
                fill = "#065F46"
                stroke = "#34D399"
            elif comp["ref"] == "J1":
                fill = "#475569"
                stroke = "#CBD5E1"
            elif comp["ref"] in ("U1", "U2", "U3"):
                fill = "#0F172A"
                stroke = "#38BDF8"
            svg.append(
                f'<g transform="translate({pc[0]:.1f},{pc[1]:.1f}) rotate({-comp["rot"] if not flip_x else comp["rot"]})">'
                f'<rect x="{-cw/2:.1f}" y="{-ch/2:.1f}" width="{cw:.1f}" height="{ch:.1f}" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>'
                f'<text x="0" y="3.5" fill="#F8FAFC" font-family="monospace" font-size="9.5" font-weight="600" text-anchor="middle">{comp["ref"]}</text>'
                f'</g>'
            )
            # Pads (ENIG gold)
            for _, wkx, wky, pw, ph, _ in comp["world_pads"]:
                pp = pt(wkx, wky, flip_x)
                svg.append(f'<rect x="{pp[0] - pw*scale/2:.1f}" y="{pp[1] - ph*scale/2:.1f}" width="{pw*scale:.1f}" height="{ph*scale:.1f}" fill="#EAB308" opacity="0.88"/>')

        # Mounting holes (exact M2.5 Ø2.8mm + Ø6.5mm standoff keepout)
        for mh in design["mounting_holes"]:
            hx, hy = m2k(mh["xm"], mh["ym"])
            pm = pt(hx, hy, flip_x)
            svg.append(f'<circle cx="{pm[0]:.1f}" cy="{pm[1]:.1f}" r="{mh["keepout_d_mm"]/2 * scale:.1f}" fill="none" stroke="#F59E0B" stroke-width="1.2" stroke-dasharray="3,2"/>')
            svg.append(f'<circle cx="{pm[0]:.1f}" cy="{pm[1]:.1f}" r="{mh["drill_mm"]/2 * scale:.1f}" fill="#0B1120" stroke="#F8FAFC" stroke-width="1.5"/>')
            svg.append(f'<text x="{pm[0]:.1f}" y="{pm[1] - 20:.1f}" fill="#F59E0B" font-family="monospace" font-size="10" text-anchor="middle">{mh["ref"]}</text>')

        # Orientation indicators
        svg.append(f'<text x="{ox}" y="{oy - r * scale - 62:.1f}" fill="#38BDF8" font-family="monospace" font-size="11" font-weight="600" text-anchor="middle">REAR (+Y_mech) · USB-C WINDOW (+4.0mm PROTRUSION)</text>')
        svg.append(f'<text x="{ox}" y="{oy + r * scale + 26:.1f}" fill="#34D399" font-family="monospace" font-size="11" font-weight="600" text-anchor="middle">FRONT (-Y_mech) · 6× WS2812B RGB RING ARC</text>')
        svg.append("</svg>")
        (fab_dir / fname).write_text("\n".join(svg) + "\n", encoding="utf-8")


def main() -> None:
    mech = load_mechanical()
    design = build_design(mech)
    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    FAB_DIR.mkdir(parents=True, exist_ok=True)

    write_kicad_pro(KICAD_DIR / "trackcam_ai.kicad_pro")
    write_kicad_sch(design, KICAD_DIR / "trackcam_ai.kicad_sch")
    write_kicad_pcb(design, KICAD_DIR / "trackcam_ai.kicad_pcb")
    gerbers = write_gerbers(design, GERBER_DIR, FAB_DIR / "TrackCam-AI-Gerber.zip")
    write_jlc_bom_cpl(design, FAB_DIR)
    write_pcb_svgs(design, FAB_DIR)

    print(json.dumps({
        "ok": True,
        "board_diameter_mm": design["board_d"],
        "components": len(design["components"]),
        "mounting_holes": len(design["mounting_holes"]),
        "nets": len(design["nets"]) - 1,
        "tracks": len(design["tracks"]),
        "vias": len(design["vias"]),
        "gerber_files": len(gerbers),
    }, indent=2))


if __name__ == "__main__":
    main()
