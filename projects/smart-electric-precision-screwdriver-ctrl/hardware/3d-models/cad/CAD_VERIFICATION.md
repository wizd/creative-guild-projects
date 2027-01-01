# SpinDrive Mini — 3D Mechanical CAD Verification Report

All STL and glTF 2.0 (`.glb`) meshes were synthesized via deterministic parametric B-rep generation
(`hardware/scripts/generate_and_verify_cad.py`) and mathematically validated for watertight manifold topology.

## Mesh Integrity & Dimensional QA

| Mesh / Part | Triangles | Volume (mm³) | BBox X×Y×Z (mm) | Boundary / Non-Manifold | Status |
| :--- | ---: | ---: | :--- | :---: | :---: |
| `spindrive_hex_handle_body.stl` | 1584 | 8267.6 | 16.4 × 17.611 × 138.0 | 0 / 0 | **PASS** |
| `spindrive_magnetic_tailcap.stl` | 936 | 3936.8 | 16.4 × 17.611 × 24.0 | 0 / 0 | **PASS** |
| `GLB::HexHandleBody` | 1584 | 8267.6 | 16.4 × 17.611 × 138.0 | 0 / 0 | **PASS** |
| `GLB::MagneticTailCap` | 936 | 3936.8 | 16.4 × 17.611 × 24.0 | 0 / 0 | **PASS** |
| `GLB::TorqueAccentCollar` | 288 | 52.9 | 16.75 × 17.891 × 3.8 | 0 / 0 | **PASS** |
| `GLB::H4BitChuck` | 144 | 424.8 | 6.8 × 6.8 × 12.0 | 0 / 0 | **PASS** |
| `GLB::PrecisionBitPH00` | 240 | 278.0 | 4.0 × 4.434 × 28.0 | 0 / 0 | **PASS** |
| `GLB::ShadowlessLedRing` | 288 | 39.9 | 9.6 × 9.6 × 1.5 | 0 / 0 | **PASS** |
| `GLB::ForwardSwitchCap` | 12 | 67.8 | 4.4 × 1.4 × 11.0 | 0 / 0 | **PASS** |
| `GLB::ReverseSwitchCap` | 12 | 67.8 | 4.4 × 1.4 × 11.0 | 0 / 0 | **PASS** |
| `GLB::TorqueLedTier1` | 12 | 1.9 | 2.2 × 0.6 × 1.4 | 0 / 0 | **PASS** |
| `GLB::TorqueLedTier2` | 12 | 1.9 | 2.2 × 0.6 × 1.4 | 0 / 0 | **PASS** |
| `GLB::TorqueLedTier3` | 12 | 1.9 | 2.2 × 0.6 × 1.4 | 0 / 0 | **PASS** |

## Key Mechanical Clearances & Print Settings

- **Anti-Roll Hex Profile**: 16.4 mm across flats with 14% ergonomic corner chamfers.
- **Internal Electronics/Battery Bore**: Ø14.6–14.8 mm main cavity fits Ø14.2 mm 14500 Li-Ion cell + 14.5 mm slim pen PCB.
- **N20 Gearbox Seat**: Ø12.6 mm stepped front bore with Ø7.2 mm nose aperture for 4 mm H4 chuck & 3-LED light pipe.
- **Tail Cap Press-Fit Tolerance**: Ø14.5 mm plug into Ø14.8 mm rear bore (`0.15 mm` radial FDM/SLA clearance); rear `4.2 mm` AF H4 bit holder + Ø6.2 mm N52 magnet seat.
- **GLB Assembly (`spindrive_assembly.glb`)**: Valid glTF 2.0 binary (`305424 bytes`, `11` parts, `8` PBR materials, `3540` triangles).
- **Recommended 3D Print**: PETG / ABS / Nylon or CNC 6061-T6 aluminum; FDM 0.16 mm layer height, 3 perimeters, print vertically with nose down (no internal supports needed).
