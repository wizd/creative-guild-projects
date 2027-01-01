# 3D Printable / CNC Aluminum-Style Enclosure (`enclosure/`)

## 1. Parts List & Outer Dimensions

- **Outer Envelope**: `108.0 mm × 70.0 mm × 22.0 mm` (24.6 mm including mechanical switch button cap), sized with `0.25 mm` clearance around the `102.0 × 64.0 mm` 4-layer PCB.
- **Files**:
  - `kvm_switch_2c_bottom_tray.stl`: Lower tray with 4× M2.5 standoffs and exact cutouts for rear Host A/B/Aux USB-C + 3.5mm remote jack and front 3× USB-A + 1× USB-C ports.
  - `kvm_switch_2c_top_shell.stl`: Chamfered desktop aluminum-style lid with 0.91" OLED viewing bezel, large switch button aperture, and 3× LED lightpipe holes.
  - `kvm_switch_2c_button_cap.stl`: Ergonomic tactile switch cap with internal retention flange.
  - `kvm_switch_2c_assembly.stl`: Full combined printable reference assembly.
  - `kvm_switch_2c_assembly.glb`: Multi-material PBR glTF 2.0 binary model for interactive 3D web preview.

## 2. Recommended 3D Print Settings (FDM / SLA)

- **Material**: Matte Space-Gray PETG / ABS-CF / Silk Aluminum PLA for the shell; Matte Safety Orange or Silver PLA/PETG for the switch cap.
- **Layer Height**: `0.16 mm` (top shell printed face-down on textured PEI plate for bead-blasted anodized aluminum finish).
- **Perimeters / Infill**: `3` walls, `20%` gyroid infill, no supports required when printed in recommended orientation.
- **Hardware**: 4× M2.5×6mm countersunk hex screws + 4× M2.5 heat-set inserts + 4× 8mm silicone anti-slip feet.

## 3. Regenerate & Verify Watertightness

```bash
python3 enclosure/generate_enclosure.py
python3 enclosure/verify_mesh.py
```

> **Generation Note**: All STL/GLB meshes are programmatically generated via exact Cartesian topological boundary extraction (`generate_enclosure.py`, pure Python) and verified as closed 2-manifolds with zero non-manifold edges, zero degenerate triangles, and positive signed volume (`verify_mesh.py`).
