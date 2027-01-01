# HaloThermostat Firmware (ESP-IDF v5.x C/C++)

## Modules (`components/thermostat_core/`)

- **`hvac_controller`**: PID + hysteresis deadband thermostat state machine with **5-minute (300 s) compressor short-cycle off-lock**, 3-minute minimum compressor on-time, 60-second blower fan post-purge, and hardware-safe `W`/`Y` mutual exclusion interlock.
- **`schedule_engine`**: 7-day × 6-block energy schedule evaluator with midnight wrap-around, temporary hold with expiry, and Away/Eco bounds override.
- **`sensor_fusion`**: SHT41 backlight/radio self-heating compensation plus multi-room weighted fusion with occupancy boost (`1.5×`) and stale probe rejection (`>300 s`).
- **`rotary_input`**: Dual-backend rotary bezel input supporting both **AS5600 12-bit magnetic angle wrap-around** and **Phase 1 96-pole quadrature Hall (`192 counts/rev`)**, plus **VCNL4040** proximity wake/dimming.
- **`dock_protocol`**: CRC-16-CCITT RS-485 packet codec for the 4-pin quick-release dock link (feeds the backplate `STM32G030` 3-second undock auto-OFF watchdog) + Home Assistant MQTT Climate Auto-Discovery JSON builder.

## Running Host Unit Tests (Verified in Sandbox)

```bash
cmake -S firmware/halothermostat-fw/test_host -B /tmp/halo-fw-build
cmake --build /tmp/halo-fw-build
ctest --test-dir /tmp/halo-fw-build --output-on-failure
```

## Building for ESP32-S3 Hardware (Requires ESP-IDF v5.2+)

```bash
cd firmware/halothermostat-fw
idf.py set-target esp32s3
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```

> **Sandbox Note**: `idf.py` / `xtensa-esp32s3-elf-gcc` is not pre-installed in the `opus-dev` microVM; the full portable C++17 `thermostat_core` control logic and unit tests are natively compiled and verified with `g++ -Wall -Wextra -Werror` and `CTest`.
