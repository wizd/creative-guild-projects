# AquaGuard Hub — Phase 2 Sensor Node Hardware (`Ø56.0 mm` KiCad 8/9 PCB)

100% aligned with Phase 1 Rev A mechanical contract (`MECHANICAL_INTERFACE.json`, `reference/sensor_pcb.dxf`).

## 1. Mechanical Alignment Summary

Coordinate mapping from Phase 1 CAD frame (`+X` right, `+Y` up, origin at puck center) to KiCad PCB frame (`+X` right, `+Y` down, board center at `(100.0, 100.0)` mm):
`x_kicad = 100.0 + x_cad`, `y_kicad = 100.0 - y_cad`.

- **Board Outline**: Circular `Ø56.0 mm × 1.0 mm`, 2-layer FR4 (1 oz copper, HASL lead-free / ENIG recommended for top touch pad).
- **Mounting Holes (3× NPTH `Ø3.0 mm`, `Ø7.4 mm` post keepout)**: `(-18.5, -16.3)`, `(18.5, -16.3)`, `(0.0, 24.5)`.
- **Top Drip Relief Holes (2× NPTH `Ø3.6 mm`)**: `(-3.2, 13.4)`, `(3.2, 13.4)`.
- **Piezo Acoustic Port (1× NPTH `Ø7.0 mm`)**: `(0.0, -18.7)`, aligned over underside `Ø12.0 × 7.5 mm` passive piezo `BZ1`.
- **Top Capacitive Touch Pad (`TP_TOUCH`)**: `Ø12.0 mm` copper pad on `F.Cu` at `(0.0, -3.0)` beneath the sealed lid inlay.
- **Underside Battery Keepout (`B.Cu`)**: Complete union of `2×AAA` and `1×14500` envelopes (`X ∈ [-26.25, 26.25]`, `Y ∈ [-10.85, 10.85]`) has **zero SMD components, pads, or solder joints**. All 38 active/passive SMD components sit on `F.Cu`.

## 2. Circuit Architecture & Ultra-Low Standby Budget (`< 15 µA`)

| Subsystem | Key IC / Components | Standby Current (25°C typ) | Purpose |
|---|---|---:|---|
| Wireless MCU | `ESP32-C3-MINI-1-N4` (4 MB Flash) | `5.00 µA` | Deep sleep; RTC GPIO wake on leak/touch, 24 h timer heartbeat |
| Buck-Boost Power | `TPS63900DSKR` + `AO3401A` + `250 mA PTC` | `0.08 µA` | 1.8–5.5 V → 3.3 V; supports `2×AAA` (default) or protected `1×14500` |
| Hardware Leak Wake | `TLV3691IDCKR` + `10 MΩ` bias + `1 MΩ` SELV limiters | `0.50 µA` | `< 10 ms` comparator trigger (`< 50 ms` spec) wakes `GPIO2` |
| Freeze/RH Sensor | `SHT40-AD1B-R2` (board periphery `(-22.0, 4.5)`) | `0.08 µA` | `±0.2°C` pipe freeze warning (`< 3.0°C`) |
| 100 dB Piezo Boost | `PAM8904EJER` (3× charge-pump BTL, ~18 Vpp) | `0.10 µA` | Shutdown when idle; drives `Ø12 mm` piezo through `Ø7.0 mm` port |
| Capacitive Mute | `TTP223-BA6` (low-power mode) + `1 kΩ` ESD | `1.50 µA` | Sealed touch wake (`GPIO3`) with firmware wet-lockout |
| Battery ADC Switch | `AO3401A` high-side switch + `200 kΩ / 200 kΩ` | `< 0.05 µA` | Zero quiescent current during sleep |
| **Total Calculated Standby** | | **`~7.31 µA` typ (`< 15 µA` target)** | **> 1.5 years theoretical on 2×AAA (800 mAh, 1 heartbeat/day)** |

## 3. Reproducibility & Verification Boundary (Honest Sandbox Disclosure)

- Regenerate KiCad 8/9 files, RS-274X Gerber ZIP, JLCPCB BOM/CPL, and assembly SVG:
  ```bash
  python3 hardware/scripts/generate_kicad_project.py
  python3 hardware/scripts/verify_pcb.py
  ```
- **Important Sandbox Limitation**: `kicad-cli` is **not installed** in the `opus-dev` build sandbox. Therefore:
  - All geometric alignment (`< 0.001 mm` vs Phase 1), keepout, courtyard spacing, netlist completeness, trace width (`≥ 0.20 mm`), Gerber/Excellon structure, and JLCPCB BOM/CPL checks are verified by `hardware/scripts/verify_pcb.py` (**0 errors**).
  - Official KiCad ERC/DRC and copper-pour flood-fill **must** be executed locally in KiCad 8/9 before submitting to PCB fabrication:
    ```bash
    kicad-cli sch erc --severity-all hardware/aquaguard-sensor-pcb/aquaguard-sensor-pcb.kicad_sch
    kicad-cli pcb drc --severity-all hardware/aquaguard-sensor-pcb/aquaguard-sensor-pcb.kicad_pcb
    ```
  - Review RF antenna clearance under `U1` (`ESP32-C3-MINI-1`) and add final GND copper pour outside the antenna and touch-pad keepout zones in KiCad before production.
