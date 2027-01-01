# PocketBit Retro Hardware — 4-Layer ESP32-S3 Mainboard (P2.0)

**MIT License · Copyright (c) 2026 Creative Guild Contributors**

## Overview

A 4-layer FR4 (`66.0 × 98.0 × 1.2 mm`, R3 corners, ENIG finish) mainboard parametrically generated from Phase 1's `mechanical/MECHANICAL_INTERFACE.json` so all 6× M2 NPTH mounting holes, 15× tactile game switches, power switch, volume wheel, USB-C, MicroSD, 3.5 mm audio jack, and the 53×37 mm rear battery keepout zone align to `0.001 mm`.

## Key Architecture

- **MCU**: `ESP32-S3-WROOM-1-N16R8` (16 MB Flash + 8 MB Octal PSRAM, native USB-Serial/JTAG on `GPIO19/20`, `GPIO26–37` strictly untouched, all-layer antenna keepout).
- **Display**: 18-pin 0.5 mm ZIF FPC (`J_LCD`) driving a 2.8" 320×240 IPS ILI9341/ST7789 over 40–80 MHz SPI2 DMA with MOSFET PWM backlight (`Q2`).
- **Audio**: Shared I2S bus driving `MAX98357A` Class-D speaker amp (`8Ω 1W` speaker) + `PCM5100A` capless stereo DAC for 3.5 mm headphone jack (`J_AUDIO`). Inserting a 3.5 mm plug trips `HP_DET` and hardware-mutes `MAX98357A` via `Q1` (`2N7002`) while notifying `GPIO7`.
- **Controls**: `TCA9555PWR` 16-bit I2C GPIO expander (`U7`) reads all 15 tactile game switches (4 D-Pad + 4 ABXY + SELECT/MENU/START on `F.Cu`, 4 rear L1/L2/R1/R2 on `B.Cu`) plus MicroSD card-detect with zero matrix ghosting and interrupt wake (`BTN_INT`). Volume wheel (`ENC_VOL`) connects directly to ESP32-S3 hardware quadrature PCNT (`GPIO1/2`).
- **Power & Safety**: USB-C 16P (`J_USB`) with 5.1 kΩ CC1/CC2 pulldowns, `USBLC6-2SC6` ESD array, `2A` resettable PTC fuse (`F1`), `IP5306` 1S Li-Po 2.1A charger + 5V boost PMIC (`U2`), `SY8089AAAC` 2A 3.3V synchronous buck (`U3`), and `JST-PH-2P` (`J_BAT`) placed at the battery bay lead exit notch (`X=+12, Y=+10`) outside the `53×37 mm` battery keepout zone. **Zero `B.Cu` components and zero THT leads exist over the battery pouch.**

## Reproducing & Running KiCad 8/9 Verification

```bash
# Regenerate KiCad 8/9 files, Gerbers, Excellon drills, JLCPCB BOM/CPL, and SVG layout preview
python3 hardware/scripts/generate_hardware.py

# Run deterministic ERC + DRC + 3D Mechanical Alignment + Gerber/Excellon verifier
python3 hardware/scripts/verify_pcb.py

# On a workstation with KiCad 8/9 installed, also run native kicad-cli checks:
kicad-cli sch erc --exit-code-violations hardware/kicad/pocketbit_retro.kicad_sch
kicad-cli pcb drc --exit-code-violations hardware/kicad/pocketbit_retro.kicad_pcb
```
