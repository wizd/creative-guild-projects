# DockPower 140 — ESP32-S3 Firmware (ESP-IDF v5.x C/C++)

## Architecture

- **`components/power_engine/`** (Hardware-independent C++17):
  - `PowerAllocator`: 3 allocation modes (`AI_DYNAMIC_BALANCE`, `SINGLE_PORT_PRIORITY_100W`, `NIGHT_QUIET`), 5 W anti-flapping hysteresis, per-port user cap & enable switch, SELV 21.5–30.0 V input voltage guard.
  - `ThermalManager`: Dual-NTC temperature monitoring + open/short fault fail-safe + 4010 PWM fan curve + fan-stall watchdog (`-10 °C` fail-safe threshold shift) + hysteretic stepped derating (`65 °C → 80%`, `75 °C → 55%`, `85 °C → 0%`).
  - `TrickleMonitor`: Per-port charging state machine (`IDLE → NEGOTIATING → FAST_CHARGE → TAPER → TRICKLE_FULL → PROTECT_CUTOFF`) with one-shot full-charge event notification and optional auto-cutoff battery protection.
- **`main/`** (ESP-IDF v5.x target HAL):
  - `board_pins.hpp`: GPIO pinout matching `hardware/kicad/main_board/dockpower140_main.kicad_sch`.
  - `drivers.cpp`: INA3221 (`0x40`/`0x41`), SW3518S PD limit control, LEDC 25 kHz PWM fan, ADC NTC, ST7789V 320×240 IPS UI renderer, EC11 rotary encoder, and HTTP JSON uplink to `dockpower-dashboard`.

## Host Unit Tests (Linux / macOS / Windows)

```bash
cmake -S firmware/esp32s3-dockpower/test_host -B /tmp/dp_fw_build
cmake --build /tmp/dp_fw_build
ctest --test-dir /tmp/dp_fw_build --output-on-failure
```

## Flashing to ESP32-S3-WROOM-1-N16R8

> **Build Note**: The CI sandbox does not include `xtensa-esp32s3-elf-gcc` / ESP-IDF SDK, so target firmware binary compilation must be performed on a machine with ESP-IDF v5.2+ installed. All core algorithms in `components/power_engine/` are compiled with `-Wall -Wextra -Werror` and unit-tested natively via CTest.

```bash
cd firmware/esp32s3-dockpower
idf.py set-target esp32s3
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```
