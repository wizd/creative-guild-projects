# ZenSand Mini Firmware (ESP-IDF C/C++17)

Polar motion control firmware for **ZenSand Mini Controller Rev 1.0** (`ESP32-C3-MINI-1-N4`), locked to Phase 1 `MECHANICAL_INTERFACE.json`.

## Architecture

- `components/zensand_core/` — Platform-independent C++17 motion engine (compiles identically on ESP-IDF v5.x and native Linux/macOS host for unit testing):
  - `thr_parser.{hpp,cpp}`: Standard Sisyphus `.thr` (`<theta_rad> <rho_0_to_1>`) parser, validator, serializer, and path length/duration estimator.
  - `kinematics.{hpp,cpp}`: Phase 1 gear ratios (`theta` 20T:172T = `-8.6x`, `rho` 24T pinion = `75.398223686 mm/turn`, `rho ∈ [0, 88.0] mm`), anti-windup conditioning, optional mechanical coupling compensation, and Cartesian chord-error subdivision (`≤ 0.5 mm`).
  - `motion_planner.{hpp,cpp}`: Lookahead junction-blended trapezoidal acceleration/deceleration planner and synchronized dual-axis DDA step pulse generator.
  - `homing.{hpp,cpp}`: Dual Hall-effect homing FSM (homes `rho` first to prevent over-travel without end-stop, debounces main-magnet interference, backs off, fine re-homes, and enforces per-phase timeout cutoff).
  - `patterns.{hpp,cpp}`: 12 built-in mathematical pattern generators (`archimedes_spiral`, `golden_mandala`, `lissajous_weave`, `zen_ripples`, `lotus_petals`, `rose_rhodonea`, `fermat_vortex`, `spirograph_epitrochoid`, `star_polygon_twist`, `labyrinth_meander`, `sunburst_rays`, `clear_wipe`).
- `main/` — ESP-IDF v5.x hardware adapter (`board_pins.h`, ULN2003A 8-step half-stepping + optional `ZENSAND_USE_TMC2209=1` STEP/DIR driver, 20 kHz gamma-corrected COB LED PWM dimmer, embedded HTTP API).
- `tests/` — Host C++17 unit test suite (`ctest`) and `.thr` pattern exporter.

## Running Native Host Unit Tests

```bash
cmake -S firmware/tests -B /tmp/zensand-fw-build
cmake --build /tmp/zensand-fw-build -j
ctest --test-dir /tmp/zensand-fw-build --output-on-failure
```

## Flashing to ESP32-C3 (Requires ESP-IDF v5.2+)

```bash
cd firmware
idf.py set-target esp32c3
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```

> To enable the optional silent TMC2209-LA upgrade after soldering `U5/U6`, `R13–R16`, and bridging `JP1–JP4` pads 2-3, pass `-DZENSAND_USE_TMC2209=1` in `main/CMakeLists.txt` or `idf.py build`.
