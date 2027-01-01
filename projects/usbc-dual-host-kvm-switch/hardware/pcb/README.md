# Hardware Design — KVM-Switch 2C (4-Layer 102×64mm)

## 1. Architecture Summary

- **PCB Size**: `102.0 mm × 64.0 mm × 1.6 mm`, 4-layer FR4 (JLCPCB `JLC04161H-7628` impedance-controlled stackup, ENIG finish).
- **Host Upstream Ports (Rear)**:
  - `J1`: Host A USB-C (`5.1 kΩ` independent CC1/CC2 Rd, `USBLC6-2SC6` ESD, `SS34` reverse-current blocking)
  - `J2`: Host B USB-C (`5.1 kΩ` independent CC1/CC2 Rd, `USBLC6-2SC6` ESD, `SS34` reverse-current blocking)
  - `J3`: Auxiliary `5V / 3A` USB-C power input (for high-draw webcams, condenser microphones, mechanical keyboards)
  - `J4`: `3.5 mm` TRS jack for external wired desktop remote switch button
- **High-Speed Switching & Hub Core**:
  - `U3` (`TS3USB30ERSWR`): 480 Mbps USB 2.0 2:1 high-speed differential multiplexer (`MUX_SEL`, `MUX_OE_N`)
  - `U4` (`HD3SS3212IRKSR`): 10 Gbps USB 3.2 SuperSpeed 2:1 differential multiplexer (`MUX_SEL`, `MUX_OE_N`)
  - `U5` (`FE1.1s`): 4-port MTT USB 2.0 Hub controller (footprint/net architecture also documented for `USB2514B` drop-in variant)
- **Downstream Peripheral Ports (Front)**:
  - `J5–J7`: 3× USB-A 3.0 receptacles + `J8`: 1× USB-C receptacle
  - Each port protected by dedicated `USBLC6-2SC6` TVS ESD array + `SY6280AAC` current-limit load switch (`R_ILIM = 6.8 kΩ` → `1.0 A` per port)
- **MCU & UI**:
  - `U1` (`RP2040`) + `U2` (`W25Q16JVUXIQ` 2MB Flash) + `Y1` (`12 MHz`)
  - `SW1` top mechanical switch, `SW2` BOOTSEL switch, `H1` `0.91"` SSD1306 OLED I2C header, `LED1–LED3` (Host A Amber / Host B Cyan / Fault Red)

## 2. 4-Layer Stackup & 90Ω Differential Impedance

| Layer | Role | Thickness | Notes |
| :--- | :--- | :--- | :--- |
| `F.Cu` | Signal + Components | 35 µm (1 oz) | 90Ω USB diff pairs: `W = 0.20 mm`, `S = 0.15 mm` |
| `In1.Cu` | Solid `GND` Plane | 17.5 µm (0.5 oz) | Unbroken reference plane (`H = 0.2104 mm`, `Er ≈ 4.4`) |
| `In2.Cu` | Split Power Plane | 17.5 µm (0.5 oz) | `+5V_BUS` heavy bus + `+3V3` logic island |
| `B.Cu` | Low-speed Signals | 35 µm (1 oz) | Control lines, I2C, button routes, GND stitching |

## 3. Reproducible Generation & Verification

```bash
python3 hardware/scripts/generate_hardware.py
python3 hardware/scripts/verify_hardware.py
```

> **Transparency Note on ERC/DRC**: The cloud build sandbox does not include `kicad-cli`. `verify_hardware.py` performs deterministic S-expression syntax checks, 100% SCH↔PCB↔BOM↔CPL designator parity, board margin checks, differential net checks, and RS-274X Gerber/Excellon format verification. Before submitting to a PCB fab, open `hardware/kicad/kvm_switch_2c.kicad_pro` in **KiCad 8/9** locally and run official `ERC` and `DRC` to verify clearances and copper pours against your fab's exact capabilities.
