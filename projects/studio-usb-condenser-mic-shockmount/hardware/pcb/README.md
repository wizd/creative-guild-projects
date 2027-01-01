# QuadMic USB — 4-Layer Mixed-Signal PCB (`hardware/pcb/`)

## Mechanical Alignment (100% Locked to Phase 1)

This 4-layer FR4 board (`36.0 × 100.0 × 1.6 mm`, ENIG finish, JLC04161H-7628 stackup) implements Phase 1 `I06` (`hardware/mechanical/MECHANICAL_INTERFACE.json` & `I06_board_mm.dxf`):

- **Outline**: `36.00 × 100.00 mm`
- **4× M2 Mounting Holes (`H1`–`H4`)**: Ø2.30 mm NPTH with Ø4.20 mm standoff keepout at `(3, 4)`, `(33, 4)`, `(3, 96)`, `(33, 96)` (`30 × 92 mm` pitch)
- **Rear USB-C Target (`J4`)**: `x = 25.5 mm, y = 93.0 mm` (`B.Cu`) → Phase 1 Frame `M (+7.5, 0, 29)`
- **Rear 3.5 mm TRS Headphone Target (`J5`)**: `x = 10.5 mm, y = 93.0 mm` (`B.Cu`) → Phase 1 Frame `M (-7.5, 0, 29)` (`15.0 mm` pitch)
- **Bottom Gain Rotary Encoder (`J6`)**: `x = 18.0 mm, y = 96.0 mm` → connects to `M06` (6 mm shaft encoder at `Z = 21`)
- **Top Capsule & Crown Interfaces**:
  - `J1`: 25 mm / 16 mm electret capsule analog input (`OPA1656IDR` + `PCM1808PW` 24-bit ADC)
  - `J2`: Dual I2S MEMS array header for `V02` daughterboard (≤ 20 × 12 mm, dual `ICS-43434` / `INMP441`, 65 dB+ SNR, Cardioid / Omnidirectional)
  - `J3`: Top crown harness (`M15` 12× `WS2812B-2020` RGB Ring + `M16` capacitive electrode → `U11` `TTP223-BA6`)

## 4-Layer Analog/Digital Isolation Stackup

| Layer | Role | Isolation Strategy |
|---|---|---|
| `L1 (F.Cu)` | Component & Signal Layer | Upper `y = 0..35.5 mm` Quiet Analog Preamp; Middle `y = 36.2..72 mm` ESP32-S3 Digital; Lower `y = 72..100 mm` Headphone Amp + USB-C ESD/Limit |
| `L2 (In1.Cu)` | Split Ground Plane | **AGND** (`y = 0.5..35.5 mm`) and **DGND** (`y = 36.2..99.5 mm`) bridged at a single star-ground net-tie (`R_NT1`) under `U2` (`PCM1808PW`) |
| `L3 (In2.Cu)` | Split Power Plane | Dedicated **+3V3_A** (`U4` LP5907 6.5 µVrms LDO), **+3V3_D** (`U6` AP2112K 600 mA LDO), and **+5V_PROT** (`U9` SY6280AAC 450 mA current limit) |
| `L4 (B.Cu)` | Shielded Return & Rear I/O | Rear-facing detachable panel headers (`J4`, `J5`), `U11` (`TTP223-BA6`), and `J3` top crown harness |

## Electrical Safety Compliance (SELV 5 V Only)

- **No USB-PD high voltage**: `R1` / `R2` (`5.1 kΩ` 1%) on `CC1` / `CC2` restrict VBUS strictly to 5 V.
- **Current cap & pre-enumeration compliance**: `U9` (`SY6280AAC`, `R3 = 15 kΩ`) enforces a ~450 mA hard ceiling. `Q1` (`AO3401A`) keeps the 12-LED RGB ring powered OFF until ESP32-S3 completes USB enumeration (`< 100 mA` pre-enum).
- **ESD protection**: `U10` (`USBLC6-2SC6`) provides ±15 kV air ESD protection on `D+`/`D-`/`VBUS`.
- **No 48 V phantom power or mains connection**.

## Reproducing Fabrication Files & Running Native KiCad Verification

```bash
# Regenerate KiCad 8/9 files, RS-274X Gerbers, Excellon drills, JLCPCB BOM/CPL & static verification
python3 hardware/pcb/scripts/generate_and_verify_pcb.py

# Run native KiCad 8/9 ERC/DRC/Gerber sign-off on a workstation with KiCad installed
bash hardware/pcb/verify_kicad_cli.sh
```
