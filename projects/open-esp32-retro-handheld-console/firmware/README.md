# PocketBit Retro Firmware — ESP-IDF v5.x (C/C++17)

**MIT License · Copyright (c) 2026 Creative Guild Contributors**

## Architecture

- `components/pb_core/`: 60 fps double-buffered `320×240` RGB565 SPI DMA framebuffer engine (`6 × 40`-line big-endian DMA slices), 15-button hardware debouncer (15 ms debounce, auto-repeat, D-pad opposite-axis guard), and `.pbcart` binary cartridge loader with IEEE CRC32.
- `components/pb_chip8/`: Complete CHIP-8 & Super-CHIP (SCHIP 1.1) virtual machine (`64×32` & `128×64`, scrolling, 4×5 & 8×10 fonts, RPL flags, 60 Hz delay/sound timers).
- `components/pb_games/`: **3 × 100% Original MIT Built-In Mini Games** + 22050 Hz PCM16 chiptune synthesizer:
  1. **Starline Barrage (星际弹幕)** — vertical space bullet-hell shooter
  2. **Crypt of 8-Bit (像素地牢迷宫)** — seeded roguelite dungeon maze
  3. **Neon Pulse (霓虹脉冲节奏)** — 4-lane synthwave rhythm game
- `components/pb_hal/`: ESP32-S3-WROOM-1-N16R8 drivers (`SPI2` 80 MHz LCD DMA, `I2S0` MAX98357A + PCM5100A, `I2C0` TCA9555 16-bit button expander, MicroSD, Battery ADC) with host mock for native testing.

## Host Unit Tests (Linux / macOS, ASan + UBSan)

```bash
cmake -S firmware/tests -B build-tests
cmake --build build-tests -j
./build-tests/pocketbit_tests
```

## Flashing to ESP32-S3-WROOM-1-N16R8 (ESP-IDF v5.x)

```bash
cd firmware
idf.py set-target esp32s3
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```
