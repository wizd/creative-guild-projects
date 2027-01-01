# DockPower 140 — KiCad 8/9 Hardware Design (`hardware/kicad/`)

## 1. Board Architecture (100% Aligned to Phase 1 `MECHANICAL_INTERFACE.json`)

| Board | Dimensions | Stackup | Mounting | Key Subsystems |
|---|---|---|---|---|
| **Main Board** (`main_board/dockpower140_main.kicad_pro`) | `110.0 × 68.0 × 1.6 mm` | 4-Layer FR4 (`F.Cu 2oz / In1 GND 1oz / In2 24V_BUS 1oz / B.Cu 2oz`) | 4× M3 `Ø3.4 mm` on `102.0 × 60.0 mm` pitch | XT60/DC5525 SELV 24–28V input, 10A fuse, SMBJ30A TVS, LM74700 ideal diode, 4× SW3518S synchronous buck + PD 3.0/PPS, 2× INA3221, 2× NTC 10k B3950, 4010 PWM fan driver, ESP32-S3-WROOM-1-N16R8, 2.0" IPS FPC, EC11 header |
| **I/O Sub-Board** (`io_board/dockpower140_io.kicad_pro`) | `33.6 × 31.6 × 1.0 mm` | 2-Layer FR4 (`2oz` copper) | 2× M2 `Ø2.3 mm` (`U=20.8 / 47.7 mm`) | 4× vertical 5A USB-C receptacles (`9.0 mm` V-pitch, `U=31.0 mm`), 4× low-profile `≤1.0 mm` top-emitting 0603 LEDs (`U=43.0 mm` aligned with `Ø2.2 mm` light pipes), board-to-board power & signal headers |

## 2. Electrical Safety & Buck Headroom Notes

- **External Isolated SELV Input Only**: Powered strictly by an external certified `24–28 V DC` (≥160 W) power brick via rear XT60 (default) or derated DC5525 (mutually exclusive — blank the unused cutout). Never route AC mains inside the enclosure.
- **Single-Port vs Aggregate Rating**: Each SW3518S channel is a synchronous buck converter. With `24–28 V DC` input, each port reliably delivers up to **100 W (20 V / 5 A PD 3.0 & 3.3–21 V / 5 A PPS)**, with 4-port aggregate output up to **140 W** managed dynamically by firmware. Single-port 28 V / 5 A (140 W EPR) requires buck-boost headroom and is intentionally excluded from this buck-only revision.
- **Thermal Coupling & Insulation**: The bottom `82.0 × 48.0 mm` window directly interfaces with the CNC 6061 `Al_spreader` through a `0.50 mm` electrically insulating thermal pad (≥3 kV/mm dielectric strength). Zero THT leads or exposed high-current solder spikes are permitted inside this keepout region.

## 3. Regenerating & Pre-Fab Native KiCad Sign-Off

```bash
python3 hardware/kicad/scripts/generate_kicad_project.py
python3 hardware/kicad/scripts/verify_hardware.py
```

> **Important Pre-Production Sign-Off Note**: The CI/sandbox environment used to generate this repository does not have the `kicad-cli` binary installed. All KiCad 8 S-expression files, RS-274X Gerbers, Excellon drills, and JLCPCB BOM/CPL CSVs have been verified with our deterministic static DRC/geometry/syntax verifier (`hardware_verification.json` = 0 errors). Before submitting Gerbers to JLCPCB for fabrication, open both `.kicad_pro` files in **KiCad 8 or KiCad 9**, refill copper zones (`B`), and run native ERC/DRC:
>
> ```bash
> kicad-cli sch erc --exit-code-violations hardware/kicad/main_board/dockpower140_main.kicad_sch
> kicad-cli pcb drc --exit-code-violations hardware/kicad/main_board/dockpower140_main.kicad_pcb
> kicad-cli sch erc --exit-code-violations hardware/kicad/io_board/dockpower140_io.kicad_sch
> kicad-cli pcb drc --exit-code-violations hardware/kicad/io_board/dockpower140_io.kicad_pcb
> ```
