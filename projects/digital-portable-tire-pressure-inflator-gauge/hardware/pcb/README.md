# AirGauge Tire — Phase 2 KiCad 8/9 Hardware Design

## Overview

`hardware/airgauge_pcb/` contains the complete 2-layer **52.0 × 78.0 × 1.6 mm** FR4 control board strictly aligned with Phase 1 `mechanical/MECHANICAL_INTERFACE.json` and `mechanical/pcb_layout.dxf`.

### Key Subsystems

1. **MCU & Wireless (`U1`: `ESP32-C3-MINI-1-N4`)**: RISC-V 160 MHz, 4 MB Flash, BLE 5.0 + Wi-Fi 2.4 GHz, native USB-C Serial/JTAG (`J6` + `U11 USBLC6-2SC6`).
2. **High-Precision Pressure Sensing (`U2`: `XGZP6847A1000KPG` + `U5`: `ADS1115IDGSR`)**:
   - 0–1000 kPa (0–145 PSI) gauge sensor powered from clean `AMS1117-5.0` analog LDO (`U9`).
   - Precision 0.1% divider (`R5 10kΩ / R6 15kΩ`) scales `0.5–4.5 V` → `0.3–2.7 V` into both 16-bit I2C ADC `U5` (`0x48`) and redundant ESP32-C3 `GPIO1 / ADC1_CH1`.
   - Dedicated relief/calibration bleed channel (`J5` driven by `Q2 AO3400A`) for atmospheric zeroing and overpressure venting.
3. **30A High-Current Pump Motor Stage (`U4 EL817S` + `U6 TC4427AEUA` + `Q1 IRL3803S` + `D1 MBRB1045CT`)**:
   - Optocoupler isolation prevents motor ground-bounce from resetting the MCU.
   - 1.5A gate driver drives `IRL3803S` (30V 140A, `Rds(on) = 6 mΩ`) fully into saturation.
   - High-current Schottky freewheeling diode (`D1`) + RC snubber (`R24 10Ω 1W` + `C12 100nF 50V`) absorb inductive flyback.
   - 2 oz outer copper (`0.07 mm`) with `3.0 mm` wide power tracks and `F.Cu` + `B.Cu` thermal via stitching.
4. **3S Li-ion Battery Monitoring & Hardware UVLO (`F1 25A` + `D2 SMBJ15A` + `U7 LM393` + `U8 TL431`)**:
   - Near-battery 25A SMD ceramic fuse and 15V TVS surge suppression.
   - Hardware comparator pulls gate-driver input low below `9.3 V` (3.1V/cell), backing up firmware soft UVLO (`9.6 V` cutoff / `9.9 V` warning).
5. **Emergency White LED Driver (`Q3 AO3400A` + `R18 22Ω 1W` + `J3`)** & **1.54" ST7789 TFT Interface (`J4` 12-pin 0.5 mm FPC)**.

## Mechanical Alignment Verification

Run the automated Python verifier (checks exact 0.000 mm alignment against `MECHANICAL_INTERFACE.json`, courtyard non-overlap, mounting hole keepouts, 30A trace widths, schematic net connectivity, Gerber/Excellon integrity, and JLCPCB BOM/CPL parity):

```bash
python3 hardware/scripts/verify_hardware.py
```

On a host workstation with KiCad 8/9 installed, run official ERC/DRC verification:

```bash
bash hardware/scripts/run_kicad_cli.sh
```
