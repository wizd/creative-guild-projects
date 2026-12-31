# BrewFlow Telemetry Firmware (`firmware/brewflow-fw`)

ESP-IDF v5.x C/C++ firmware for **ESP32-C3-MINI-1** + **HX711 (80 Hz)** + **0.96" SSD1306 OLED** + **Dual TTP223 Touch** + **1S LiPo ADC**.

## Architecture

- **`components/brewflow_core/`** — Portable C++17 DSP & protocol engine (shared between ESP32-C3 and host CTest):
  - `WeightFilter`: 5-point moving median EMI spike rejector + adaptive 1D Kalman filter + `0.1g` quantized deadband hysteresis + `±0.08g` zero-snap.
  - `FlowEstimator`: Sliding 40-sample (`0.5s` @ 80Hz) ordinary least-squares (OLS) linear slope differentiator outputting real-time `g/s` pour flow rate.
  - `BrewScaleEngine`: Two-point known-mass calibration, Tare, gross 1000g overload flag, and Auto-Pour Timer FSM (`IDLE → ARMED → POURING → PAUSED / FINISHED`) with first-drop backdating and server lift-off auto-stop.
  - `ble_protocol`: Open-source coffee scale BLE GATT (`0xFFF0` / `0xFFF4` / `0xFFF5`) 20-byte XOR-checksummed binary telemetry & command codec.
  - `ws_protocol`: Zero-heap-allocation JSON serializer/parser for WiFi WebSocket `/ws` streaming to `software/brewflow-app/`.
  - `BatteryMonitor`: 1S LiPo piecewise discharge curve + EMA smoothing.
- **`main/`** — ESP-IDF v5.x hardware drivers (`board_pins.hpp` matches `hardware/kicad/brewflow_main.kicad_sch` 1:1).

## Running Host Unit Tests (Verified on Linux `g++` / `cmake`)

```bash
cmake -S firmware/brewflow-fw/tests -B /tmp/bf-fw-build
cmake --build /tmp/bf-fw-build
ctest --test-dir /tmp/bf-fw-build --output-on-failure -V
```

## Flashing to ESP32-C3 (Requires ESP-IDF v5.x)

> Note: `idf.py` and the RISC-V ESP32-C3 cross-compiler are not installed in the `opus-dev` sandbox; cross-compile on a workstation with ESP-IDF v5.2+ installed:

```bash
cd firmware/brewflow-fw
idf.py set-target esp32c3
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```
