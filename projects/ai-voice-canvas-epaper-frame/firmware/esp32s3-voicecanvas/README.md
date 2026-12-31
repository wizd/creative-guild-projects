# VoiceCanvas ESP32-S3 Firmware (ESP-IDF v5.x)

Ultra-low-power C11/ESP-IDF firmware for the **VoiceCanvas Rev1.0** `85×60 mm` controller board (`ESP32-S3-WROOM-1-N16R8`, 16 MB Flash, 8 MB Octal PSRAM).

## Wake-to-Sleep Execution Flow

1. **Wakeup**: Wakes from deep sleep via `EXT1` on either bottom **PTT Button (`GPIO5`)** or **PCF8563 RTC `/INT` (`GPIO4`)**.
2. **Voice Capture (PTT Wake)**: Enables `Q2` (`GPIO16`) to power the INMP441 I2S sub-board, captures up to 10 s of 16 kHz 16-bit mono PCM into 8 MB PSRAM with a DC-blocking filter, wraps it in a 44-byte RIFF/WAV header, and cuts mic power immediately.
3. **Wi-Fi Sync**: Connects to Wi-Fi, reports LiPo battery voltage/SoC/RSSI to `POST /api/devices/:id/telemetry`, then either uploads WAV to `POST /api/devices/:id/voice` or polls `GET /api/devices/:id/next-frame` with `If-None-Match` (`304 Not Modified` skips E-Ink refresh entirely to conserve battery).
4. **6-Color E-Ink Refresh**: Streams the `192,016`-byte `.epd6` binary into PSRAM, verifies magic `"VC6E"` and IEEE 802.3 CRC32, enables `Q1` (`GPIO15`), clocks out 192,000 packed 4-bit nibbles over 10 MHz SPI to the 7.3" Spectra 6 panel, waits for `BUSY`, sends deep-sleep `0x07`, and cuts boost power (`0 µA` leakage).
5. **Deep Sleep**: Arms the PCF8563 hardware countdown timer (`0.25 µA`) and enters `esp_deep_sleep_start()`.

## Estimated Power Budget (3000 mAh 1S LiPo)

| State | Current | Duration / Frequency | Daily Energy |
|---|---:|---|---:|
| Deep Sleep (ESP32-S3 + XC6220 LDO + PCF8563 + 1M/1M ADC) | ~`19 µA` | 23.98 h/day | `0.46 mAh/day` |
| Scheduled Wi-Fi Poll (`304 Not Modified`, 6×/day) | ~`95 mA` | 3.5 s × 6 | `0.55 mAh/day` |
| Full Art Refresh (Wi-Fi + 192 KB download + 22 s Spectra 6 refresh, 2×/day) | ~`110 mA` | 28 s × 2 | `1.71 mAh/day` |
| **Total Daily Consumption** | — | — | **~`2.72 mAh/day` (~11–18 months nominal on 3000 mAh cell before self-discharge)** |

## Build & Flash (ESP-IDF v5.3+)

```bash
cd firmware/esp32s3-voicecanvas
idf.py set-target esp32s3
idf.py menuconfig   # Set VoiceCanvas Configuration -> Wi-Fi, Server URL, Device ID & Token
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```

## Host C11 Protocol Verification (No ESP-IDF Required)

```bash
make -C test_host test SAMPLE_EPD6=../../../output/dist/sample-evening-ferry.epd6
```

> **Sandbox Verification Note**: `idf.py` / Xtensa cross-toolchain is not preinstalled in the `opus-dev` sandbox. Portable C11 protocol, WAV header, LiPo SoC, CRC32, and server `.epd6` cross-verification tests were compiled and passed under `gcc -Wall -Wextra -Werror -std=c11`. Full Xtensa ESP32-S3 target compilation is configured in `.github/workflows/ci.yml` (`espressif/idf:v5.3`).
