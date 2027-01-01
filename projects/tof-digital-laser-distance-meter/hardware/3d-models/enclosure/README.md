# LaserTape Mini — 3D Printable Ruler Enclosure (`.stl` / `.glb`)

## Mechanical Highlights
- **Outer Envelope**: `88.0 × 42.0 × 16.5 mm` — exactly calibrated to firmware `REAR_DATUM_OFFSET_MM = 88.0`.
- **Precision Vertical Reference Edge (`Y = 0`)**: Flat, unobstructed straight ruler wall with recessed scale groove for plumb/level edge alignment against door frames, cabinetry, and drywall studs.
- **Integrated Reinforced Lanyard Hole**: `4.5 × 4.5 mm` through-slot at the rear corner (`X = 81.0..85.5`, `Y = 34.0..38.5`) isolated from the electronics cavity so a 3 mm nylon wrist strap passes cleanly without touching the PCB or battery.
- **Optical & Port Alignment**: Front aperture aligned to `VL53L4CX` + `650 nm` aiming laser; rear aperture aligned to USB-C `J1`; top deck aperture aligned to 1.14" IPS portrait display + 3 tactile button caps.

## Files
- `lasertape-mini-bottom.stl` — Lower housing with vertical reference wall, rear datum plane, optical/USB-C cutouts, lanyard hole, and 4× M2 PCB standoffs.
- `lasertape-mini-top.stl` — Upper housing with 1.14" IPS viewport, 3 keycap wells, lanyard hole, and recessed edge ruler strip.
- `lasertape-mini-buttons.stl` — 3-key tactile actuator bar with internal anti-drop flange.
- `lasertape-mini-assembly.glb` — Full 6-part PBR glTF 2.0 3D assembly model.

## FDM Printing Recommendations
- **Material**: Matte Black PETG or PLA+ for shells; Safety Orange PETG/PLA+ for `lasertape-mini-buttons.stl`.
- **Layer Height**: `0.16 mm` (0.4 mm nozzle), 3 perimeters, 20% gyroid infill, no supports required when printed flat (`bottom` down on Z=0, `top` inverted on Z=16.5 face).

## Reproducibility & Verification
```bash
python3 enclosure/generate_enclosure.py
python3 enclosure/verify_mesh.py
```
> **Honest Toolchain Note**: Generated via pure-Python parametric rectilinear boundary extraction (`generate_enclosure.py`) because Blender/OpenSCAD/CadQuery are not installed in this `opus-dev` sandbox. All STLs are mathematically verified strictly 2-manifold watertight (`0` boundary edges, `0` non-manifold edges, positive outward volume).
