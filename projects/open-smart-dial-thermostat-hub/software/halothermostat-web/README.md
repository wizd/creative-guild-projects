# HaloThermostat Comfort & Energy Web Hub

Self-hosted full-stack dashboard for **HaloThermostat** built with **Node.js 22**, **TypeScript**, built-in **SQLite (`node:sqlite`)**, **Server-Sent Events (SSE)**, and **Docker Compose**.

## Features

- **Skeuomorphic Rotary-Bezel Control Dial**: Champagne 144-flute bezel & obsidian circular IPS face with pointer drag, scroll wheel, keyboard arrows, ±0.5°C steppers, mode selector (`OFF/HEAT/COOL/AUTO/FAN`), Away/Eco toggle, and 6-o'clock VCNL4040 IR proximity wake simulation.
- **24VAC Opto-Relay & 5-Minute Short-Cycle Guard Telemetry**: Live visualization of `W/Y/G/O-B` relay outputs and deterministic short-cycle lockout demonstration (`300 s` compressor off-lock).
- **24-Hour Climate & Energy Analytics**: Three strictly single-axis SVG charts (Temperature °C, Relative Humidity %RH with 40–60% comfort zone, and HVAC Runtime min/hr stacked bars) validated with OKLab CVD ΔE ≥ 9.2 in both Dark and Light themes, plus hover crosshairs and an accessible Table View toggle.
- **7-Day Visual Temperature Schedule Editor**: Interactive Mon–Sun timeline with SQLite persistence and 1-click weekday copy.
- **Multi-Room Satellite Probe Fusion Simulator**: SHT41 self-heating compensation display, per-room temperature/weight sliders, 1.5× occupancy boost toggle, and add/remove satellite probes.

## Quick Start (Local)

```bash
npm run build
PORT=8080 DB_PATH=/tmp/halothermostat.sqlite npm start
```

## Quick Start (Docker Compose)

```bash
docker compose up -d --build
# Optional: include local Mosquitto MQTT broker for ESP32-S3 + Home Assistant
docker compose --profile mqtt up -d --build
```
