# MemoFrame WiFi — 90 × 60 mm Expansion Carrier Board (KiCad 8/9)

> **License**: MIT (`Copyright (c) 2026 Creative Guild Contributors`)  
> **Mechanical Contract**: 100% aligned to Phase 1 [`MECHANICAL_INTERFACE.json`](../mechanical/MECHANICAL_INTERFACE.json)

## 1. Key Specifications & Mechanical Alignment

| Parameter | Value | Phase 1 Contract Check |
| :--- | :--- | :--- |
| Board Outline | `90.0 × 60.0 mm`, 2-layer FR-4, `1.2 mm` thick | Exact match (`ESP32-P4 carrier` 90×60) |
| Outer Mounting Pattern | 4× `Ø2.84 mm` NPTH at `82.0 × 52.0 mm` pitch (`(4,4)`, `(4,56)`, `(86,4)`, `(86,56)`) | `0.000 mm` delta |
| Inner RPi Zero 2W Pattern | 4× `Ø2.84 mm` NPTH at `58.0 × 23.0 mm` pitch (`(16,18.5)`, `(16,41.5)`, `(74,18.5)`, `(74,41.5)`) | `0.000 mm` delta |
| Top Component Z-Height | Max `4.30 mm` (`J2` low-profile SMD 2×20 header) | `≤ 5.50 mm` target (`+1.2 mm` PCB = `5.50 mm ≤ 6.70 mm`) |
| Bottom Component Z-Height | `0.00 mm` (single-sided SMD, solid `B.Cu` GND pour) | `≤ 1.50 mm` target |
| USB-C 5V/3A SELV Axis | `X = 20.0 mm` (global `x = -54.0 mm`), dual `5.1 kΩ` CC1/CC2 pull-downs | `0.000 mm` X-axis alignment, no PD HV |

## 2. Subsystems Included

1. **SELV 5V/3A Power Input & Protection**: `J1` USB-C 5V receptacle + `R1/R2` dual `5.1 kΩ` CC pull-downs + `F1` 3A PTC polyfuse + `D1` SMBJ5.0A TVS + `U2` SY6280AAC current-limit/reverse-blocking switch (~2.8A limit via `R3` 2.4kΩ) + `L1/C1/C2` π-filter + `U1` AP2112K-3.3 3.3V LDO.
2. **Host Interface (`J2`)**: Low-profile 2×20 (40-pin) 2.54mm SMD header supporting Raspberry Pi Zero 2 W or ESP32-S3/P4 display carrier modules.
3. **BH1750 Ambient Light Auto-Dimming (`U3` + `J3`)**: On-board optional `BH1750FVI` footprint + 4-pin `JST-SH` remote probe header (`J3`) positioned in the top-right quadrant for short cable routing to the Phase 1 rear ambient aperture at global `[+77, +50]`.
4. **Flicker-Free PWM Backlight Dimming (`Q1` + `J4`)**: `AO3400A` low-`Rds(on)` N-MOSFET driven at 25 kHz with `100 Ω` gate resistor, `10 kΩ` fail-safe pull-down, RC smoothing capacitor (`C9`), and 4-pin `JST-SH` display header (`J4`).
5. **1W Notification Chime Amplifier (`U4` + `J5`)**: `NS4150B` Class-D mono amplifier with `20 kΩ` gain limit (~1W into 8 Ω) and 2-pin `JST-GH` cavity speaker header (`J5`).
6. **2× Physical Tactile Switches (`SW1`, `SW2`, `J6`)**: Top-edge low-profile switches (`Favorite/Heart` on `GPIO17` and `Next Photo` on `GPIO27`) with `10 kΩ` + `100 nF` hardware RC debounce and external 3-pin breakout (`J6`).

## 3. Manufacturing Files

- `kicad/`: `memoframe-carrier.kicad_pro`, `memoframe-carrier.kicad_sch`, `memoframe-carrier.kicad_pcb`
- `manufacturing/gerber/`: RS-274X 7-layer Gerbers + Excellon PTH/NPTH drill files
- `manufacturing/memoframe-carrier-gerber.zip`: Ready-to-upload JLCPCB/PCBWay archive
- `manufacturing/jlc-bom.csv` & `manufacturing/jlc-cpl.csv`: Grouped SMT BOM (with LCSC part numbers) and Pick-and-Place coordinates

## 4. Verification Status & Honest Toolchain Boundary

- **Verified in this sandbox**: `python3 hardware/scripts/verify_hardware.py` parses the generated KiCad 8/9 S-expressions, RS-274X Gerbers, Excellon drill files, JLC BOM/CPL, and `MECHANICAL_INTERFACE.json` directly, verifying **0 static ERC errors, 0 geometric DRC errors, 0.000 mm mounting-hole error, and 100% LCSC/CPL consistency** (see `hardware/qa/verification-report.json`).
- **Not executed in this sandbox**: `kicad-cli` is not installed in the `opus-dev` software container, so native KiCad kernel `kicad-cli sch erc` and `kicad-cli pcb drc` were **not** run here. Before ordering production PCBs, run native KiCad 8/9 final sign-off locally or in an `eda` environment:
  ```bash
  kicad-cli sch erc --exit-code-violations hardware/kicad/memoframe-carrier.kicad_sch
  kicad-cli pcb drc --exit-code-violations hardware/kicad/memoframe-carrier.kicad_pcb
  ```
