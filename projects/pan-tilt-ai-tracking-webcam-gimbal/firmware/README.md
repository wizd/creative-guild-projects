# TrackCam AI — ESP-IDF Motion Control Firmware (`firmware/`)

ESP32-S3 dual-axis cinema-grade gimbal controller running a **200 Hz PID + Jerk-Limited S-Curve** motion engine with dual TMC2209 StealthChop2 UART drivers, Hall-effect homing, 3 one-click camera presets, and double-click Privacy Bow-Down (`-90°` + Tilt driver isolation).

## Architecture

- `components/trackcam_core/`: 100% platform-independent C++17 motion & protocol library (compiled both by ESP-IDF for `esp32s3` and by native host `g++` for unit verification):
  - `config.hpp`: Mechanical limits locked to `mechanical/MECHANICAL_INTERFACE.json` (`Pan ±138° soft / ±140° hard`, `Tilt -30°..+58° tracking`, `-90° privacy park`)
  - `pid_controller.cpp`: 200 Hz continuous-deadzone PID with PT1 derivative filter & integral anti-windup
  - `s_curve_planner.cpp`: Analytical jerk-limited braking & C² velocity/position profiler (`v_max`, `a_max`, `j_max`)
  - `gimbal_controller.cpp`: FSM (`HOMING`, `IDLE`, `TRACKING`, `PRESET_MOVE`, `PRIVACY_PARKING`, `PRIVACY_PARKED`, `FAULT`), 3 saveable presets, 400 ms double-click detector, Hall collision fault guard, 6-LED RGB state machine
  - `protocol.cpp`: Bounded zero-heap USB-CDC / WebSerial parser & 20 Hz JSON telemetry encoder
- `main/`: ESP-IDF v5.x target glue (`app_main.cpp`, `pinout.hpp`, `tmc2209_uart.hpp`)
- `tests/`: Host C++17 unit test suite (`8` comprehensive test suites covering PID, S-curve bounds, collision limits, presets, privacy double-click, Hall homing/faults, protocol fuzzing & TMC2209 CRC-8)

## USB-CDC / WebSerial Protocol (`115200 8N1`)

| Command | Example | Description |
| --- | --- | --- |
| `PING` | `PING` | Connectivity check → `PONG TrackCamAI v2.0` |
| `TRACK <ex> <ey> <conf>` | `TRACK 0.15 -0.08 0.95` | Feed normalized FOV error `[-1, 1]` and confidence `[0, 1]` |
| `GOTO <pan> <tilt>` | `GOTO 45.0 12.0` | Smooth S-curve move within safe tracking bounds |
| `PRESET <1\|2\|3>` | `PRESET 2` | Recall 1=Face `(0,0)`, 2=Whiteboard `(+45,+12)`, 3=Desk `(0,-28)` |
| `SAVE_PRESET <slot> <pan> <tilt>` | `SAVE_PRESET 2 40 15` | Overwrite preset slot (clamped to safe bounds) |
| `PRIVACY <0\|1>` | `PRIVACY 1` | Bow down to `(0°, -90°)` and isolate Tilt driver (`en_t=false`) |
| `HOME` | `HOME` | Slow Hall-effect zeroing sequence |
| `SET_PID <kp> <ki> <kd> <dz> <vmax> <amax> <jmax>` | `SET_PID 1.45 0.08 0.12 0.035 110 260 900` | Live-tune PID and S-curve profile |
| `STOP` / `CLEAR_FAULT` / `STATUS` | `STATUS` | Halt motion / clear Hall fault / query JSON telemetry |

## Build & Verify

### 1. Run Host C++17 Unit Tests (Verified in Sandbox)
```bash
cmake -S firmware/tests -B /workspace/.dev-cache/fw-build
cmake --build /workspace/.dev-cache/fw-build
ctest --test-dir /workspace/.dev-cache/fw-build --output-on-failure -V
```

### 2. Flash to ESP32-S3 (Local ESP-IDF v5.x Toolchain)
> **Note**: `idf.py` Xtensa cross-compiler is not installed in the `opus-dev` sandbox; host C++17 tests verify the exact `trackcam_core` + `tmc2209_uart.hpp` logic. Flash on a machine with ESP-IDF v5.2+:
```bash
cd firmware
idf.py set-target esp32s3
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```
