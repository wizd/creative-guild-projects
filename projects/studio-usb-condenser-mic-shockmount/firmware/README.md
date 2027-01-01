# QuadMic USB — ESP-IDF C11 Firmware (`firmware/`)

Real-time **48 kHz / 24-bit USB Audio Class 1.0 (UAC1)** studio microphone firmware targeting **ESP32-S3-WROOM-1-N16R8** (`hardware/pcb/quadmic-usb.kicad_pcb`).

## DSP Pipeline (`components/quadmic_dsp/`)

1. **Dual-Capsule Polar Pattern Mixer**: Cardioid differential beamformer (`13.96 dB` verified rear keyboard rejection on 10 mm V02 MEMS spacing) or Omnidirectional sum (`+3 dB` SNR).
2. **Smooth Input Gain Knob**: EC11 quadrature encoder (`M06`), `0.5 dB` steps across `[-12, +36] dB` with `10 ms` zipper-free exponential slew and host UAC/CDC state sync.
3. **80 Hz Butterworth High-Pass Filter**: 2nd-order double-precision DF2T biquad (`-24.08 dB @ 20 Hz`, `-3.02 dB @ 80 Hz`, `0.00 dB @ 1 kHz–10 kHz`), configurable `60 / 80 / 120 Hz`.
4. **Hysteresis Noise Gate**: `4 dB` hysteresis, `60 ms` hold, `120 ms` smooth release (`-48 dB` gentle range).
5. **Soft-Knee Vocal Compressor + Brickwall Limiter**: Default `-18 dBFS` threshold, `3:1` ratio, `6 dB` knee, `+4 dB` makeup + instantaneous `-1.0 dBFS` peak ceiling (**0 clipped samples** even on `+12 dBFS` shouts).
6. **Clickless Tap-to-Mute**: `15 ms` (`720`-sample) raised-cosine (Hann) fade-out/fade-in triggered by `TTP223-BA6` top dish or browser mixer — **0 pops/clicks**, exact `0.000000` muted silence floor.

## Building & Running Tests

### Host C11 DSP Unit Tests & 24-bit WAV Verification (Linux/macOS/WSL)
```bash
make -C firmware/tests test
# Generates verified 24-bit/48kHz audio files in firmware/tests/out/:
#   quadmic_dsp_verified_48k24b.wav
#   quadmic_dsp_ab_compare_stereo_48k24b.wav
#   dsp_verification_metrics.json
```

### Flashing ESP32-S3 (ESP-IDF v5.2+)
```bash
cd firmware
idf.py set-target esp32s3
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```
