# HaloThermostat Hardware (KiCad 8/9 Dual-Board PCB)

This directory contains the open-source MIT KiCad 8/9 hardware design, RS-274X Gerbers, Excellon drill files, and JLCPCB BOM/CPL manufacturing files for **HaloThermostat** (`open-smart-dial-thermostat-hub`), mechanically aligned to the Phase 1 `MECHANICAL_INTERFACE.json` contract.

## 1. Dual-Board Electrical & Safety Architecture

> **SAFETY WARNING — 24VAC CLASS-2 LOW-VOLTAGE HVAC ONLY**
> This hardware is strictly designed for standard **24VAC Class-2 low-voltage HVAC control circuits** (`R`, `C`, `W`, `Y`, `G`, `O/B`, ≤ 30VAC RMS, ≤ 0.5A continuous per channel). **NEVER** connect directly to 120VAC / 230VAC line-voltage mains, electric resistive baseboard heaters, or unisolated boiler primaries.

1. **Front Main Control PCB (`front-main-pcb/`, `C01_PCB_72`)**
   - **Geometry**: Ø72.0 mm × 1.6 mm circular 4-layer FR4 (`F.Cu`, `In1.Cu` GND, `In2.Cu` +3V3, `B.Cu`), strictly aligned to `MECHANICAL_INTERFACE.json`.
   - **MCU & Power**: `ESP32-S3-MINI-1-N4R2` (Wi-Fi/BLE, 4 MB Flash, 2 MB PSRAM), `AP2112K-3.3TRG1` LDO, `MF-MSMF110` 1.1A PTC fuse, `SMBJ5.0A` TVS, internal USB-C flashing/debug port.
   - **Display**: 18-pin 0.5mm FPC connector (`J2`) at `(0, +24.5 mm)` exiting `+Y` through the Phase 1 `C03_Panel_cradle` 16 mm flex gap for a 2.1" 480×480 round IPS module.
   - **Dual Rotary Support**:
     - `J3` 4-pin JST-SH FPC header at `(0, +31.0 mm)` for the Phase 1 96-pole axial ring quadrature Hall head (`B03_Hall_pair`, 192 counts/rev 4×).
     - `U4` `AS5600-ASOM` 12-bit contactless I2C magnetic rotary encoder footprint for alternative coaxial diametric magnet builds.
   - **Thermal Isolation & Wake Sensing**:
     - `U5` `VCNL4040M3OE-H5` 940 nm IR proximity & ambient light sensor centered at exact `(0.0, -32.0 mm)` behind the Phase 1 `E02_IR_pass` smoked window.
     - `U6` `SHT41-AD1B-R2` on a thermally slotted lower tongue + `J4` 4-pin JST-SH header routing to the Phase 1 `B07_Sensor_island` (`(0, -32.8 mm)`) inside the `B06` U-shaped thermal fence.
   - **Keepouts**: 4× Ø5.9 mm copper/component-free back-side keepout zones at exact Phase 1 adhesive post coordinates `[(-29,-12), (29,12), (-18,26), (18,-26)]`.

2. **Rear Wall-Dock HVAC Backplate PCB (`backplate-hvac-pcb/`, `A02_HVAC_Backplate`)**
   - **Geometry**: Ø70.0 mm × 1.6 mm 2-layer FR4 recessed inside `A01_Dock`, with horizontal wall-screw clearance keepouts at `x = ±30.0 mm` (`Ø4.6 mm` M4 screws).
   - **24VAC → +5V_SELV Power Stage**: 6-pin 3.5 mm rising-clamp HVAC terminal block (`J_HVAC`, `21.0 × 9.2 mm` fitting inside the Phase 1 `22 × 12 mm` rear opening), `0ZCF0050FF2C` 500 mA 60V PTC fuse, `SMBJ40CA` bidirectional TVS, `MB6S` 600V full-wave bridge, 220 µF/50V bulk cap, and `LMR16010PDDAR` 60V 1A step-down buck converter outputting current-limited `+5V_SELV`.
   - **4-Channel Opto-MOS Isolation**: 4× `TLP222A` (Toshiba 60V 500mA, 2500 Vrms isolation) photo-MOS solid-state relays switching `R` to `W` (Heat), `Y` (Cool), `G` (Fan), and `O/B` (Heat-Pump Reversing/Aux) with >7.6 mm optocoupler isolation span.
   - **Hardware Fail-Safe Watchdog**: `STM32G030F6P6` + `SP3485EN-L/TR` communicates over the exact Phase 1 4-pin 2.54 mm dock header `J1` (`GND`, `+5V_SELV`, `BUS_A`, `BUS_B` at `x = [-3.81, -1.27, +1.27, +3.81] mm`). **Zero 24VAC crosses the quick-release magnetic dock.** If the front head is detached for >3 seconds, all 4 opto-relays automatically de-energize to OFF.

## 2. Coordinate Transform & Verification

Phase 1 `MECHANICAL_INTERFACE.json` uses `(x right, y up)` centered at `(0, 0)`. KiCad uses `(x right, y down)` with board center placed at `(100.0, 100.0) mm`:

```
kicad_x = 100.0 + mech_x
kicad_y = 100.0 - mech_y
```

Regenerate and run the deterministic ERC/DRC/mechanical alignment suite:

```bash
python3 hardware/scripts/generate_and_verify_kicad.py
```

### Sandbox Verification Boundary (Important)
This `opus-dev` build environment does not include the `kicad-cli` desktop/EDA binary. The included Python verifier checks schematic net connectivity, 24VAC component voltage ratings (≥50V), circular edge clearance (≥0.5 mm), courtyard overlaps, keepout zones, opto-isolation span, and exact 0.000 mm alignment against `MECHANICAL_INTERFACE.json`. **Before ordering PCBs from JLCPCB**, open both `.kicad_pro` projects in **KiCad 8/9** and run official `kicad-cli sch erc` and `kicad-cli pcb drc` + final copper pour refill (`B`) and Gerber plot review.
