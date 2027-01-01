# SpinDrive Mini — KiCad 8 Hardware Verification Report

> **Sandbox Toolchain Transparency**: `kicad-cli` is not installed in the ephemeral Linux build sandbox.
> Therefore, automated structural, netlist (ERC-equivalent), geometric/courtyard/clearance (DRC-equivalent),
> and Gerber/Excellon/BOM/CPL consistency verification was executed via `hardware/scripts/generate_and_verify_kicad.py`.
> Run the KiCad 8/9 CLI sign-off commands below on a workstation with KiCad installed before mass production.

## Summary Metrics

| Check Item | Measured Result | Status |
| :--- | :--- | :---: |
| Board Outline (`Edge.Cuts`) | `105.0 x 14.5 mm` (0.8 mm chamfers, 2-layer 1.0 mm FR-4) | PASS |
| Placed Components | `72` (100% matched across Schematic, PCB, BOM, CPL) | PASS |
| Electrical Nets | `58` (0 single-pin dangling nets, all power rails verified) | PASS |
| Routed Copper Segments & Vias | `210` segments (Signal 0.20 mm / Power 0.50 mm) + `22` stitched GND vias | PASS |
| KiCad 8 S-Expression Integrity | Schematic `10690` nodes, PCB `6058` nodes | PASS |
| Gerber / Excellon Fab Package | `8` files zipped in `fab/spindrive_mini_gerbers.zip` | PASS |
| Automated ERC + DRC Errors | `0` | **PASS (0 Errors)** |

## Included Fabrication Files (`hardware/kicad/fab/`)

- `spindrive_mini_gerbers.zip` containing:
  - `gerbers/spindrive_mini-B_Cu.gbl`
  - `gerbers/spindrive_mini-B_Mask.gbs`
  - `gerbers/spindrive_mini-B_Silkscreen.gbo`
  - `gerbers/spindrive_mini-Edge_Cuts.gm1`
  - `gerbers/spindrive_mini-F_Cu.gtl`
  - `gerbers/spindrive_mini-F_Mask.gts`
  - `gerbers/spindrive_mini-F_Silkscreen.gto`
  - `gerbers/spindrive_mini-PTH.drl`
- `jlcpcb_bom.csv` (with verified LCSC part numbers)
- `jlcpcb_cpl.csv` (JLCPCB SMT pick-and-place coordinates)

## Local KiCad 8/9 CLI Final Sign-Off Commands

```bash
kicad-cli sch erc --exit-code-violations --severity-all hardware/kicad/spindrive_mini.kicad_sch
kicad-cli pcb drc --exit-code-violations --severity-all hardware/kicad/spindrive_mini.kicad_pcb
```
