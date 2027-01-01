# DockPower 140 — Self-Hosted Desktop Charging Telemetry & Battery Protection Platform

Node.js 22 + TypeScript + built-in SQLite (`node:sqlite`, WAL mode) + SSE real-time telemetry server + Docker Compose.

## Features

- **Real-Time 4-Port Gauges (1 Hz SSE)**: Live voltage (V), current (A), power (W), protocol (`PD 3.0` / `PPS` / `QC4+` / `USB_5V`), and charging phase (`FAST_CHARGE` / `TAPER` / `TRICKLE_FULL` / `PROTECT_CUTOFF`).
- **3 Allocation Modes**: `AI 动态平衡` (140 W dynamic load sharing), `单口优先 100W` (laptop priority), and `夜间静音限温` (65 W total cap, 45 W port cap, 4010 fan ≤35% PWM).
- **Per-Port Controls & Battery Protection**: Individual port output toggle, 5–100 W power cap slider, and automatic VBUS cutoff on trickle-full, all persisted in SQLite.
- **Thermal Management Curves**: Dual-NTC temperature (`NTC AB` / `NTC CD`), stepped derating thresholds (`65 / 75 / 85 °C`), and 4010 PWM/RPM curves.
- **Browser & Webhook Notifications**: Built-in Browser Notification API + SSRF-hardened HTTP JSON Webhook dispatcher + CSV telemetry export.
- **Built-In 4-Device Fast-Charge Simulator + ESP32-S3 Uplink**: Works immediately out-of-the-box in demo mode (`office_4dev`, `peak_140w`, `almost_full`, `thermal_stress`) and accepts live hardware telemetry via `POST /api/telemetry/ingest`.

## Quick Start (Local)

```bash
pnpm install
pnpm run build
PORT=3000 DB_PATH=/tmp/dockpower140.db pnpm start
# Open http://127.0.0.1:3000
```

## Quick Start (Docker Compose)

```bash
docker compose up -d --build
# Open http://127.0.0.1:3000
```

## Testing

```bash
pnpm run typecheck
pnpm run build
pnpm test
```
