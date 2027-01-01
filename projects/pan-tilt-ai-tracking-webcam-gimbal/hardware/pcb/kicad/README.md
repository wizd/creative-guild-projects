# TrackCam AI — KiCad 8/9 Controller PCB (`hardware/kicad/`)

**4-Layer Ø54.0 mm Circular Controller Board** — 100% mechanically aligned with Phase 1 `MECHANICAL_INTERFACE.json` (`rev 1.0.0`).

## Mechanical & Stackup Specifications

- **Board Outline**: Circular `Ø54.0 mm × 1.6 mm` (radius `27.0 mm`, KiCad center `(100.0, 100.0)`)
- **Stackup**: 4-Layer FR4 (`JLC04161H-7628`, Matte Black soldermask, ENIG finish): `F.Cu` (Signal) / `In1.Cu` (Solid GND Plane) / `In2.Cu` (VM_5V + V3V3 Power Plane) / `B.Cu` (Signal + ESP32-S3-MINI-1-N8)
- **Mounting Holes**: `3 × Ø2.8 mm` NPTH (`M2.5×4` thread-forming screws) on `Ø45.0 mm` PCD with `Ø6.5 mm` standoff keepouts:
  - `H1`: `(0.000, -22.500) mm` (Front `-Y`)
  - `H2`: `(+19.486, +11.250) mm` (Rear-Right)
  - `H3`: `(-19.486, +11.250) mm` (Rear-Left)
- **USB-C Receptacle (`J1`)**: Rear `+Y` at `(0.0, +26.5) mm`, `4.0 mm` board-edge protrusion (`face_y = 31.0 mm`) aligning with `13 × 6 mm` rear chassis window.
- **Under-Motor Height Keepout**: Central `20.5 × 20.5 mm` zone on `F.Cu` directly beneath Pan stepper (`board_top_z = 15.6 mm`, `motor_bottom_z = 19.0 mm`, max component height `≤ 2.4 mm`). Only QFN-28 `TMC2209-LA` (`0.9 mm`) and 0603/0805 passives (`≤ 0.8 mm`) sit inside this footprint; `ESP32-S3-MINI-1-N8` (`2.4 mm`) mounts on `B.Cu` inside the `5.0 mm` plinth cavity.

## Pinout Map (ESP32-S3-MINI-1-N8)

| Signal | GPIO | Function |
| --- | --- | --- |
| `PAN_STEP` / `PAN_DIR` / `PAN_EN` / `PAN_DIAG` | `GPIO4` / `GPIO5` / `GPIO6` / `GPIO7` | Pan `TMC2209-LA` (`U2`, UART addr `0x00`, default 350 mA RMS) |
| `TILT_STEP` / `TILT_DIR` / `TILT_EN` / `TILT_DIAG` | `GPIO8` / `GPIO9` / `GPIO10` / `GPIO11` | Tilt `TMC2209-LA` (`U3`, UART addr `0x01`, default 180 mA RMS) |
| `TMC_UART` (`RX` / `TX` via 1kΩ) | `GPIO21` / `GPIO47` | Shared single-wire StealthChop2 UART bus (`115200 bps`) |
| `SERVO_PAN_PWM` / `SERVO_TILT_PWM` | `GPIO12` / `GPIO13` | Optional Dual 5V 3A Digital Servo fallback header (`J6`) |
| `HALL_PAN` / `HALL_TILT` | `GPIO14` / `GPIO15` | 2× Hall-effect homing limits (`10 kΩ` pull-up + `100 nF` RC debounce) |
| `RGB_DIN_3V3` → `RGB_DIN_5V` | `GPIO16` (via `SN74LVC1T45`) | 6× `WS2812B-2020` Front Status RGB Ring Arc (`D1..D6`) |
| `BTN_PRIVACY` | `GPIO17` | Single-click preset cycle / Double-click Privacy Bow-Down (`-90°`) |
| `USB_DM` / `USB_DP` | `GPIO19` / `GPIO20` | Native USB-CDC / WebSerial (protected by `USBLC6-2SC6`) |
| `I2C_SDA` / `I2C_SCL` | `GPIO38` / `GPIO39` | Auxiliary Camera / External RGB header (`J7`) |

## Manufacturing Files (`fab/`)

- `fab/TrackCam-AI-Gerber.zip`: 10-file RS-274X Gerber + Excellon drill pack ready for JLCPCB / PCBWay
- `fab/jlc_bom.csv`: JLCPCB SMT BOM with LCSC part numbers (`56` components)
- `fab/jlc_cpl.csv`: JLCPCB Pick-and-Place coordinates (`Mid X`, `Mid Y`, `Layer`, `Rotation`)
- `fab/erc_drc_report.json`: Automated ERC/DRC & Phase 1 `MECHANICAL_INTERFACE.json` verification report

## Local KiCad 8/9 Final Sign-Off Commands

> **Note**: `kicad-cli` is not installed in the automated `opus-dev` build container; ERC/DRC and Gerber/BOM/CPL generation were verified via `python3 scripts/verify_pcb.py` (`0` errors). Before releasing to mass production, run final sign-off in local KiCad 8/9:

```bash
kicad-cli sch erc --exit-code-violations --output fab/kicad_erc.json trackcam_ai.kicad_sch
kicad-cli pcb drc --exit-code-violations --output fab/kicad_drc.json trackcam_ai.kicad_pcb
kicad-cli pcb export gerbers --output fab/gerbers_kicad/ trackcam_ai.kicad_pcb
kicad-cli pcb export drill --output fab/gerbers_kicad/ trackcam_ai.kicad_pcb
```
