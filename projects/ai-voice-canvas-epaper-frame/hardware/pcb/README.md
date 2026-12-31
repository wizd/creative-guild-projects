# VoiceCanvas Hardware · KiCad 8/9 PCB & Manufacturing Package

4-layer `85.0 × 60.0 × 1.6 mm` controller PCB + `14.0 × 5.2 × 1.0 mm` INMP441 MEMS microphone daughterboard, parametrically generated and 100% dimensionally locked to Phase 1 [`MECHANICAL_INTERFACE.json`](MECHANICAL_INTERFACE.json).

## Mechanical Alignment Summary

| Feature | Phase 1 Spec | Implemented on `voicecanvas_main.kicad_pcb` |
|---|---|---|
| Board Outline | `85 × 60 × 1.6 mm` (`X∈[16,101]`, `Z∈[-30,30]`) | `85.000 × 60.000 × 1.6 mm` 4-layer FR4 |
| 4× Mounting Holes | Pitch `77 × 52 mm`, `Ø2.9 mm`, keepout `R=3.5 mm` | `(4,4)`, `(4,56)`, `(81,4)`, `(81,56)` NPTH `Ø2.90 mm` + `R=3.50 mm` keepout |
| Front Component Height | `≤ 3.3 mm` (`F.Cu` facing display) | Max `3.16 mm` (USB-C `J1`), ESP32-S3 `3.10 mm`, JST headers `2.90 mm` |
| Rear Component Height | `≤ 1.8 mm` (`B.Cu` facing back cover) | `0.00 mm` (single-sided SMT assembly on `F.Cu`) |
| USB-C Receptacle (`J1`) | `+X` edge, `Z=0`, overhang `+2.0 mm` | Center `(83.325, 30.000)`, front mating edge at `X=87.000 mm` |
| 7.3" E-Ink 24P FPC (`J3`) | Left-bottom toward FPC corridor `X∈[-22,-9]` | `(11.5, 37.5)`, 24-pin 0.5 mm bottom-contact ZIF (`AFC01-S24FCA-00`) |
| Battery (`J2`) / PTT (`J5`) / Mic (`J4`) | Top-left battery `+Z`, bottom PTT `X_enc=32`, bottom mic `X_enc=-32` | `J2 (12,14)`, `J5 (16,52)`, `J4 (32,52)` + `14×5.2mm` INMP441 sub-board |

## ESP32-S3-WROOM-1-N16R8 Pin Assignment

| Subsystem | Signal | GPIO | Notes |
|---|---|---|---|
| 7.3" Spectra 6 E-Ink SPI | `CS / MOSI / SCLK / DC / RST / BUSY` | `10 / 11 / 12 / 13 / 14 / 21` | `BS1=GND` (4-wire SPI), power-gated via `Q1` (`GPIO15`) |
| INMP441 I2S Mic | `SCK / WS / SD` | `6 / 7 / 17` | Power-gated via `Q2` (`GPIO16`), `L/R=GND` (left channel) |
| PCF8563 RTC Wakeup | `I2C_SDA / I2C_SCL / RTC_INT` | `8 / 9 / 4` | `0.25 µA` standby; `GPIO4` RTC EXT1 wakeup |
| Push-To-Talk & Power | `PTT_BTN / BAT_ADC / LED_STAT` | `5 / 1 / 2` | `GPIO5` RTC EXT1 wake; `1M/1M` ADC divider `<2 µA` |
| USB-C Native JTAG/CDC | `USB_DN / USB_DP` | `19 / 20` | `USBLC6-2SC6` ESD + `5.1kΩ` CC1/CC2 |

## Verification Status & Notice

- **Executed in sandbox**: `python3 hardware/scripts/verify_hardware.py` passes all automated checks (S-expression balance, Phase 1 outline/hole/USB-C alignment, mounting-hole keepouts, BOM↔CPL↔PCB 1:1 parity, Gerber/Drill archive completeness).
- **External EDA sign-off required before fab**: `kicad-cli` is not installed in this Linux container, so official `kicad-cli sch erc` and `kicad-cli pcb drc` were **not** executed here. Before uploading `fabrication/voicecanvas_main_gerbers.zip` to JLCPCB, open `kicad/voicecanvas_main.kicad_pro` in KiCad 8/9 or run `bash hardware/scripts/run_kicad_ci.sh` (also wired into `.github/workflows/ci.yml`) to confirm 0 ERC/DRC violations and verify final copper pour fills against your chosen 7.3" panel datasheet revision.
