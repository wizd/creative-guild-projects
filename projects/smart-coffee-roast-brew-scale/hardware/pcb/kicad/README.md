# BrewFlow Mainboard Rev 1.0 — KiCad 8/9 Hardware Package

Aligned 100% to Phase 1 `MECHANICAL_INTERFACE.json` (`70.0 × 45.0 × 1.6 mm`, 2-layer FR4, single-sided `F.Cu` SMD assembly).

## Mechanical & Electrical Highlights

- **Board Outline**: `70.0 × 45.0 × 1.6 mm` (`Edge.Cuts`).
- **Mounting Holes**: `4 × Ø2.3 mm` NPTH clearance holes at lower-left coordinates `(3.5, 3.5)`, `(3.5, 41.5)`, `(66.5, 3.5)`, `(66.5, 41.5)` (KiCad top-down `(3.5, 41.5)`, `(3.5, 3.5)`, `(66.5, 41.5)`, `(66.5, 3.5)`), respecting `Ø6.0 mm` chassis bosses + radial clearance.
- **Component Height Budget**: Top `F.Cu` max `4.50 mm` (budget `≤ 8.0 mm`), Bottom `B.Cu` `0.00 mm` (budget `≤ 1.5 mm`).
- **Analog Weighing Isolation (HX711 80Hz)**:
  - Dedicated ultra-low-noise 3.3V analog LDO (`U3`: `RT9013-33GB`, `AVDD_3V3`), physically isolated from digital `DVDD_3V3` (`U2`: `ME6211C33M5G`).
  - HX711 internal regulator + external PNP (`Q1`: `S8550`) with `12kΩ / 10kΩ 1%` feedback delivering ~2.75V regulated Wheatstone bridge excitation (`LC_EP`).
  - Differential RC EMI filter (`R_INA/R_INB = 100Ω`, `C_DIFF = 100nF C0G`, `C_CM1/2 = 10nF`).
  - **80Hz High-Speed Mode Jumper (`JP1`)**: 3-pad solder bridge defaulting `2-3` (`HX_RATE → AVDD_3V3` = **80 SPS**); bridge `1-2` for 10 SPS.
  - **AGND / DGND Partition**: Dedicated `AGND` bottom island connected to `DGND` at a single star-point net-tie (`NT1`, `0Ω 0603`).
- **Display & Dual Touch**:
  - Front-edge `30-pin 0.5mm` FPC ZIF (`J_OLED_FPC`) with complete SSD1306 charge-pump passives (`C_OL1..4`, `R_IREF=390kΩ`) plus optional 4-pin `JST-GH` I2C expansion (`J_OLED_I2C`).
  - Dual `TTP223-BA6` capacitive touch ICs (`U5` TIMER, `U6` TARE) with `1kΩ` ESD series resistors and `15pF NP0` sensitivity capacitors tuned for the `1.2 mm` smoked PC lens.
- **USB-C & Power-Path LiPo Charger**:
  - `J_USB` (`JST-GH-6P`) aligned at `local_y = 20.9 mm` (`kicad_y = 24.1 mm`) matching the `+X` chassis opening for the independently retained flex-tail USB-C receptacle (`5.95 mm` overhang).
  - `USBLC6-2SC6` ESD array + dual `5.1kΩ 1%` CC pulldowns (`R_CC1/2`) + native ESP32-C3 USB-JTAG (`GPIO18/19`).
  - `TP4056` (`R_PROG = 2.4kΩ` = 500mA / 0.5C for 1000mAh LiPo) + `AO3401A` P-MOSFET & `SS14` Schottky automatic load-sharing power path.
  - `100kΩ / 100kΩ 1%` battery voltage divider (`GPIO0` ADC1_CH0) + VBUS detect (`GPIO21`).
- **RF Antenna Keepout**: `ESP32-C3-MINI-1-N4` positioned at rear edge (`Y = 0`) with a `15.0 × 6.5 mm` copper-free keepout on both `F.Cu` and `B.Cu` to minimize shielding from the aluminum weighing carrier.

## Verification & Fabrication Workflow

1. **Automated Offline Verification (executed in CI/sandbox)**:
   ```bash
   python3 hardware/kicad/scripts/generate_kicad.py
   python3 hardware/kicad/scripts/verify_kicad.py
   ```
   Produces `verification_report.json` verifying S-expression syntax, 0 ERC errors, 0 DRC errors, and 0.001 mm alignment to `MECHANICAL_INTERFACE.json`.
2. **Pre-Fab Native KiCad 8/9 CLI Verification (recommended on a KiCad workstation)**:
   > Note: `kicad-cli` is not installed in the `opus-dev` container; run these commands in KiCad 8/9 before submitting to JLCPCB to re-confirm copper pours and native ERC/DRC:
   ```bash
   kicad-cli sch erc --exit-code-violations --output erc.rpt hardware/kicad/brewflow_main.kicad_sch
   kicad-cli pcb drc --exit-code-violations --output drc.rpt hardware/kicad/brewflow_main.kicad_pcb
   kicad-cli pcb export gerbers --output hardware/kicad/production/gerbers/ hardware/kicad/brewflow_main.kicad_pcb
   kicad-cli pcb export drill --output hardware/kicad/production/gerbers/ hardware/kicad/brewflow_main.kicad_pcb
   ```
3. **JLCPCB Ordering Files**:
   - Gerbers + Excellon Drill ZIP: `production/brewflow_main_gerbers.zip`
   - SMT BOM: `production/jlcpcb_bom.csv`
   - SMT CPL: `production/jlcpcb_cpl.csv`
