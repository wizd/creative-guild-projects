# AquaGuard Hub — ESP32-C3 Ultra-Low-Power Node Firmware

ESP-IDF v5.2+ C11 firmware for the `Ø56.0 mm` AquaGuard Sensor PCB Rev B.

## Features
- **Deep Sleep & <50 ms Hardware Wake**: Enters ESP32-C3 deep sleep (`< 15 µA` system hardware budget) with RTC GPIO wake on `GPIO2` (TLV3691 comparator active-low) and `GPIO3` (TTP223 capacitive test/mute pad).
- **Daily Heartbeat**: Wakes every 24 hours (`86400 s`) to report temperature, humidity, battery mV/%, Wi-Fi RSSI, and keep offline watchdog green.
- **Freeze Warning Hysteresis**: Reads Sensirion SHT40 (`0x44`) with CRC-8 verification; triggers warning below `3.0°C` and clears at `≥ 4.5°C`.
- **Wet-Lockout & Self-Test**: Suppresses splash glitches on the sealed capacitive pad for `2000 ms` after a leak edge; deliberate short press (`300–2000 ms`) mutes buzzer for 15 minutes with automatic re-arm; long press (`≥ 3000 ms`) runs a 1.5 s piezo + telemetry self-test.
- **Authenticated Telemetry**: Signs every JSON POST to AquaGuard Server with per-device `HMAC-SHA256` (`X-AquaGuard-Signature`). Credentials are never hardcoded; provision via `idf.py menuconfig` or NVS.

## Host Unit Tests (Verified in Sandbox)

The hardware-independent core (`components/aquaguard_core`) compiles cleanly with `-Wall -Wextra -Werror -fsanitize=address,undefined`:

```bash
cmake -S firmware/aquaguard-node/tests -B /tmp/aquaguard-fw-build
cmake --build /tmp/aquaguard-fw-build
ctest --test-dir /tmp/aquaguard-fw-build --output-on-failure
```

## Flashing to ESP32-C3 (Local ESP-IDF v5.2+ Required)

> **Honest Sandbox Note**: `idf.py` / `riscv32-esp-elf-gcc` is not installed in the `opus-dev` Linux sandbox, so the final ESP32-C3 `.bin` flash image was not cross-compiled here. Run the commands below on a machine with ESP-IDF v5.2+ installed:

```bash
cd firmware/aquaguard-node
idf.py set-target esp32c3
idf.py menuconfig   # Set Wi-Fi SSID/Password, Server URL, Device ID & Secret
idf.py build
idf.py -p /dev/ttyUSB0 flash monitor
```
