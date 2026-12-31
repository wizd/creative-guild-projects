# ZenSand Mini Controller Rev 1.0 — Hardware Design (`hardware/`)

2-layer 85.0 × 55.0 × 1.6 mm FR4 controller board designed strictly against Phase 1 `MECHANICAL_INTERFACE.json` (`20261231-9ab5f203`).

## Mechanical Alignment (Phase 1 Lock)

| Interface | Phase 1 Spec | Rev 1.0 Implementation |
|---|---|---|
| Board Outline | `85.0 × 55.0 × 1.6 mm`, center `(0, 70, 11.3)` | Exact `85.00 × 55.00 mm` `Edge.Cuts` |
| Mounting Holes | 4 × Ø2.9 mm at `[-39,46], [39,46], [-39,94], [39,94]` (pitch `78 × 48 mm`) | `H1..H4` NPTH Ø2.90 mm at board-local `(3.5,3.5), (81.5,3.5), (3.5,51.5), (81.5,51.5)` with Ø6.8 mm keepout |
| Vertical Clearance | Board top `Z=12.1 mm`, recommended top `Z ≤ 19.0 mm` (rotor motor bottom `Z=21.5 mm`) | Max populated height `4.5 mm` (`J2..J7` horizontal JST-PH) → top `Z=16.6 mm` (2.4 mm spare margin) |
| Rear USB-C (`+Y`) | Rear shell cutout `(0, +Y, 14.35)` via P07 (`Y=110.9 mm`) | On-board `J1` USB-C at `+Y` center for bench flashing + parallel 4-pin `J2` harness for P07 panel-mount USB-C pigtail; dual 5.1 kΩ CC pulldowns (`R1/R2`), 2.5A PTC fuse (`F1`), SMBJ5.0A TVS (`D1`) |
| Cable Exit Alignment | θ motor `+X`, θ Hall `-X` (`P09`), ρ motor + ρ Hall `-Y` (slip ring `P08`), COB LED `+Y` rear duct | `J3` exits `+X`, `J5` exits `-X`, `J4/J6` exit `-Y`, `J7` exits `+Y` right corner |

## ESP32-C3-MINI-1-N4 Pin Allocation

| GPIO | Net | Default (28BYJ-48 + ULN2003A) | Optional Silent Upgrade (TMC2209-LA) | Notes |
|---|---|---|---|---|
| `GPIO0` | `THETA_IN1` | `U3` Pin 1 (θ Phase A) | `JP1` 2-3 → `U5` STEP | — |
| `GPIO1` | `THETA_IN2` | `U3` Pin 2 (θ Phase B) | `JP2` 2-3 → `U5` DIR | — |
| `GPIO2` | `THETA_IN3` | `U3` Pin 3 (θ Phase C) | Unused / EN | 10 kΩ pull-up `R11` (ESP32-C3 Strapping safe) |
| `GPIO3` | `THETA_IN4` | `U3` Pin 4 (θ Phase D) | Unused | — |
| `GPIO4` | `RHO_IN1` | `U4` Pin 1 (ρ Phase A) | `JP3` 2-3 → `U6` STEP | — |
| `GPIO5` | `RHO_IN2` | `U4` Pin 2 (ρ Phase B) | `JP4` 2-3 → `U6` DIR | — |
| `GPIO6` | `RHO_IN3` | `U4` Pin 3 (ρ Phase C) | `U5` PDN_UART | — |
| `GPIO7` | `RHO_IN4` | `U4` Pin 4 (ρ Phase D) | `U6` PDN_UART | — |
| `GPIO8` | `STATUS_LED` | Active-low amber status LED (`LED2`) | Same | 10 kΩ pull-up `R12` (Strapping safe) |
| `GPIO9` | `BOOT_BTN` | Tactile BOOT switch (`SW2`) | Same | 10 kΩ pull-up `R4` |
| `GPIO10` | `LED_PWM` | 20 kHz LEDC PWM → `Q1` AO3400A low-side COB dimmer (`J7`) | Same | `R10` 10 kΩ pulldown guarantees LED off at reset |
| `GPIO18/19` | `USB_DN/DP` | Native USB-Serial/JTAG flashing & console (`J1/J2`) | Same | Protected by `U7` USBLC6-2SC6 |
| `GPIO20` | `HALL_THETA` | θ Hall sensor (`J5`, active-low, 10 kΩ + 100 nF) | Same | Also wired to `J10` UART0 recovery pads |
| `GPIO21` | `HALL_RHO` | ρ Hall sensor via slip ring (`J6`, active-low, 10 kΩ + 100 nF) | Same | Also wired to `J10` UART0 recovery pads |

## Files & Verification

- `kicad/zensand_mini.kicad_pro`, `.kicad_sch`, `.kicad_pcb` — KiCad 8/9 source project.
- `fab/gerbers/` — Standard RS-274X 2-layer Gerber set (`F.Cu`, `B.Cu`, `F.Mask`, `B.Mask`, `F.SilkS`, `B.SilkS`, `Edge.Cuts`) + Excellon PTH/NPTH drill files.
- `fab/BOM_JLCPCB.csv` & `fab/CPL_JLCPCB.csv` — JLCPCB SMT assembly BOM (with LCSC part numbers) and pick-and-place centroid file.
- `fab/HARDWARE_CHECK.json` — Deterministic verification report from `python3 hardware/scripts/verify_hardware.py`.
- `scripts/kicad_cli_verify.sh` — Official `kicad-cli` ERC/DRC/Gerber sign-off script to run on a workstation with KiCad 8/9 installed before ordering PCBs.
