# LaserTape Mini — ESP-IDF C/C++ Firmware

## Features
- **Multi-Sample IQR + Adaptive 1D Kalman Filter** (`kalman_filter.c`): Rejects VL53L4CX multi-path outliers and damps ±3 mm hand jitter while re-locking immediately on >35 mm target transitions.
- **Automatic Front / Rear / Tripod Datum Compensation** (`geometry_calc.c`): Front (`+0.0 mm`), Rear flush edge (`+88.0 mm`), Tripod (`+44.0 mm`).
- **One-Tap Construction Geometry**: Rectangle Area (`m²`), Volume (`m³`), Single & Double Pythagoras indirect height, and IMU tilt projection (`d·cos θ`, `d·sin θ`).
- **Dual-Axis Digital Bubble Level** (`level_bubble.c`): 6-axis complementary filter (`α = 0.96`), `±0.1°` angular resolution, `±0.5°` level-lock indicator, and one-tap relative zeroing.
- **BLE GATT & USB-C Serial Telemetry** (`ble_protocol.c`): 16-byte CRC-8 protected binary BLE frames + newline JSON over USB-C native Serial/JTAG (`software/lasertape-sketch` compatible).
- **Laser Aiming Safety Watchdog**: Class 1/2 `<1 mW` 650 nm aiming diode defaults OFF on boot (hardware 100 kΩ pull-down + firmware 30 s auto-off).

## Running Host Unit Tests (Linux / macOS / Windows with GCC/Clang + CMake)
```bash
cmake -S firmware/test_host -B firmware/test_host/build
cmake --build firmware/test_host/build
ctest --test-dir firmware/test_host/build --output-on-failure
```

## Flashing to ESP32-C3 (Requires ESP-IDF v5.2+)
```bash
cd firmware
idf.py set-target esp32c3
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```
> **Honest Toolchain Note**: All core algorithm and protocol modules (`components/lasertape_core`) are compiled with `-Wall -Wextra -Werror -Wpedantic` and verified on host GCC/CMake in this sandbox. Cross-compilation of `app_main.c` with `idf.py` was not executed here because the ESP-IDF toolchain is not preinstalled in `opus-dev`.
