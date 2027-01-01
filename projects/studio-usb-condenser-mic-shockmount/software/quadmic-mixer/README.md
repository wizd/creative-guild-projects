# QuadMic Mixer (`software/quadmic-mixer/`)

Browser-based **Studio Vocal DSP Mixer, Real-Time Broadcast VU/Spectrum Monitor, and 12-LED RGB Ring Controller** for **QuadMic USB**.

## Features

- **Broadcast VU / PPM & Gain Reduction Metering**: Live Raw Input, Broadcast Output (-1.0 dBFS limiter), Peak-Hold, and Compressor GR meters with dark-mode colorblind-safe telemetry palette (`#0d9488`, `#d97706`, `#3b82f6`, `#e11d48` on `#0f172a`).
- **Real-Time WebAudio Vocal DSP Chain**: 60/80/120 Hz Butterworth HPF, Soft-Knee Vocal Compressor + Brickwall Limiter, Hysteresis Noise Gate, Cardioid/Omni Polar Selector, Clickless 15 ms Tap-to-Mute (`M` hotkey), and Bottom Gain Dial (`-12` to `+36 dB`).
- **Zero-Hardware Studio Vocal Simulator**: Synthesizes vocal formants + 32 Hz desk rumble + plosive peaks so anyone can test HPF/Compressor/Gate/Mute directly in the browser, alongside real `getUserMedia` Microphone input and local `.wav` audition.
- **12-LED RGB Ring & WebSerial Sync**: Interactive top crown preview with live USB-CDC JSON command framing matching `firmware/components/quadmic_protocol`.

## Development & Verification

```bash
pnpm install
pnpm run typecheck
pnpm run test:unit
pnpm run build
pnpm run preview
```
