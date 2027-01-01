# LaserTape Mini — Hardware Design (`82 × 36 mm` 2-Layer Mainboard)

## 1. Architecture Overview
- **PCB Size**: `82.0 mm × 36.0 mm`, 2-layer FR-4, 1.6 mm thickness, matte black soldermask, 1 oz copper.
- **MCU**: `ESP32-C3-MINI-1-N4` (RISC-V 160 MHz, BLE 5.0, native USB Serial/JTAG).
- **Primary ToF Ranging**: `ST VL53L4CX` (Class 1 eye-safe 940 nm VCSEL, 10 mm – 6000 mm, multi-target histogram).
- **Aiming Laser Driver**: Low-power 650 nm red aiming diode (`J4`), switched by low-side N-MOSFET `Q1` (`AO3400A`) with `R12 = 100 kΩ` pull-down (guaranteed OFF at reset) and series current limiter `R11 = 68 Ω` (`≤ 18 mA`, optical output `< 1 mW` Class 1/2).
- **Digital Bubble Level**: `ICM-42688-P` 6-axis IMU on I2C0 (`0x68`), firmware-compatible with `MPU6050` fallback.
- **Display**: 1.14" ST7789V 135×240 IPS Portrait LCD via 8-pin SPI header `J3` + MOSFET PWM backlight `Q2`.
- **Power & Charging**: USB-C 16P (`J1`) with `5.1 kΩ` CC1/CC2 pull-downs (`R1`/`R2`) + `USBLC6-2SC6` ESD TVS (`U4`) → `TP4056X` (`U5`, `RPROG = 3.0 kΩ` → 400 mA safe charge rate for 500 mAh LiPo) → `DW01A` + `FS8205A` protection (`U6`/`U7`) → Dual Schottky OR-ing (`D1`/`D2`) → `ME6211C33M5G-N` 3.3 V LDO (`U8`).

## 2. Files Included
- `kicad/lasertape-mini.kicad_pro` — KiCad 8/9 project & JLCPCB 2-layer design rules.
- `kicad/lasertape-mini.kicad_sch` — Full schematic (60 components, 38 electrical nets).
- `kicad/lasertape-mini.kicad_pcb` — 82×36 mm routed PCB with Edge.Cuts, ruler silkscreen, bottom GND pour, and 4× M2.2 mounting holes.
- `production/gerber/` & `production/lasertape-mini-gerber.zip` — Complete RS-274X Gerbers (`.gtl`, `.gbl`, `.gts`, `.gbs`, `.gto`, `.gbo`, `.gm1`) + Excellon `.drl`.
- `production/lasertape-mini-jlcpcb-bom.csv` & `production/lasertape-mini-jlcpcb-cpl.csv` — Ready for JLCPCB SMT assembly.

## 3. Reproducibility & Verification Note
Run the scripts from the repository root:
```bash
python3 hardware/scripts/generate_hardware.py
python3 hardware/scripts/verify_hardware.py
```
> **Honest Toolchain Note**: This sandbox (`opus-dev`) does not have the `kicad-cli` desktop binary installed. The 0-error ERC/DRC checks in CI are performed by `hardware/scripts/verify_hardware.py` (static S-expression netlist, trace/via clearance, Gerber RS-274X, and BOM/CPL cross-checking). Before submitting final manufacturing files to a fab, open `hardware/kicad/lasertape-mini.kicad_pro` in KiCad 8/9 desktop (or run `kicad-cli sch erc` and `kicad-cli pcb drc`) to perform a final native EDA sign-off and re-plot copper zones.

## 4. Electrical & Laser Safety
- Entire circuit operates at SELV (≤ 5 V USB-C / 3.7 V nominal LiPo).
- Do not bypass `R11` (68 Ω) on the 650 nm red aiming diode; keep optical output strictly within Class 1/2 (`< 1 mW`) and never stare directly into the aiming beam.
