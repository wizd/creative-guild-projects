# NurseryGuard Local — ESP32-S3 Offline LAN Firmware (ESP-IDF v5.x)

100% offline, zero-cloud ESP-IDF firmware for the **ESP32-S3-WROOM-1-N16R8** (16 MB Flash, 8 MB Octal PSRAM) mainboard.

## Architecture
- `components/ng_core/`: Portable ANSI C11 core algorithms shared between ESP-IDF and host unit tests:
  - `ng_audio_dsp.c`: 16 kHz Goertzel multi-band spectral energy analyzer (`80–250 Hz`, `300–900 Hz`, `900–2500 Hz`, `3200–6000 Hz`) with sustained cry detection, impulsive pet bark detection, broadband white-noise false-positive rejection, and nursery-SPL-capped PCM lullaby/pink-noise synthesizer.
  - `ng_lan_auth.c`: Strict RFC1918 + loopback + link-local IPv4 client IP filter, FIPS 180-4 SHA-256 / RFC 2104 HMAC-SHA256, constant-time session token verification, and 5-attempt brute-force lockout guard.
  - `ng_env_monitor.c`: Sensirion SHT40 CRC-8 (`0x31`) frame validator & decoder, temperature/humidity hysteresis alert flags, ALS Schmitt-trigger night-vision control, and physical privacy shutter interlock.
- `main/app_main.c` & `main/ng_board_pins.h`: Hardware-aligned ESP-IDF application entrypoint.

## Running Host Unit Tests (Linux/macOS/CI — No ESP-IDF Required)

```bash
cmake -S firmware/tests -B firmware/tests/build
cmake --build firmware/tests/build
ctest --test-dir firmware/tests/build --output-on-failure
```

## Flashing to ESP32-S3 Hardware (Workstation with ESP-IDF v5.x)

```bash
cd firmware
idf.py set-target esp32s3
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```
