# NurseryGuard Local — Hardware Design (KiCad 8/9 · Ø62 mm Circular PCB)

This directory contains the KiCad 8/9 schematic, 2-layer circular PCB layout, Gerber/Excellon fabrication files, JLCPCB SMT BOM/CPL, and deterministic mechanical verification scripts for **NurseryGuard Local** (`local-privacy-baby-pet-monitor`), strictly aligned to Phase 1's `MECHANICAL_INTERFACE.json`.

## Mechanical Alignment Summary
- **Board Outline**: `Ø62.00 mm × 1.6 mm` 2-layer FR-4 (centered at KiCad `(100.0, 100.0)` mm).
- **Mounting Holes**: `4 × Ø2.80 mm` NPTH on `PCD 53.00 mm` at exact `(±18.73833, ±18.73833)` mm with `Ø7.20 mm` standoff keepouts.
- **USB-C Receptacle (`J_USBC`)**: Positioned on the `+Y` rear edge (`X = 0`, mouth `Y = +31.0 mm`, aligned to enclosure slot `14 × 6.8 mm` at `Z = 15.15 mm`).
- **Underside Keepout (`B.Cu`)**: **Zero bottom-side components** — continuous solid GND return plane only, fully clear of the 1/4"-20 UNC hex nut, Ø43/Ø20 mm steel ballast ring, and vented SHT40 probe bay.
- **2.4 GHz Antenna Clearance**: ESP32-S3-WROOM-1 PCB antenna extends toward `-Y` (`Y = -21..-29 mm`), outside the Ø43 mm steel ballast shadow, with full copper keepout on `F.Cu` and `B.Cu`.

## Safety Features
- **5 V DC SELV Only**: Dual `5.1 kΩ` CC1/CC2 pull-downs, `1.5 A` resettable PPTC polyfuse (`F1`), `SMBJ5.0A` TVS diode (`D2`), and `USBLC6-2SC6` USB ESD array (`D1`).
- **940 nm IR Safety Interlock**: Hardware enable jumper **`JP_IR_EN` defaults to OPEN** (per Phase 1 photobiological safety notice) until optical safety testing is completed, plus MOSFET gate pull-down `R8` (`10 kΩ`) and two `33 Ω 0805` current-limiting resistors (`~45 mA`/string).
- **Physical Privacy Micro-Switch (`J_PRIVACY`)**: Hardware RC debounced (`10 kΩ` + `100 nF`) input sensing Phase 1's sliding shutter blade; firmware immediately blanks MJPEG output and forces 940 nm IR OFF when closed.

## Reproducing & Running Official KiCad CLI Checks

```bash
# Regenerate KiCad files, Gerbers, JLCPCB BOM/CPL, and SVG preview from Phase 1 contract
python3 hardware/scripts/generate_kicad.py

# Run programmatic mechanical alignment, netlist ERC, geometry DRC & Gerber integrity check
python3 hardware/scripts/verify_hardware.py

# On a workstation with KiCad 8/9 installed, run official ERC & DRC:
kicad-cli sch erc --severity-all --exit-code-violations hardware/kicad/nurseryguard-main.kicad_sch
kicad-cli pcb drc --severity-all --exit-code-violations hardware/kicad/nurseryguard-main.kicad_pcb
```
