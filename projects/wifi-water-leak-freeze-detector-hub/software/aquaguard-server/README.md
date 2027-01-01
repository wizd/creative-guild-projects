# AquaGuard Hub — Self-Hosted Home Water Leak & Pipe Freeze Server

Zero-dependency-runtime Node.js 22 + TypeScript + `node:sqlite` + SSE self-hosted safety server.

## Quick Start (Docker Compose)

```bash
cp .env.example .env
docker compose up -d --build
# Open http://localhost:8080
```

## Local Development & Verification

```bash
pnpm install
pnpm run verify   # TypeScript strict typecheck + unit + API/webhook integration tests
pnpm run build
AQUAGUARD_DB_PATH=/tmp/aquaguard.sqlite AQUAGUARD_ALLOW_PRIVATE_WEBHOOKS=true node dist/main.js
```

## Key Endpoints
- `GET /healthz` — Liveness and SQLite probe
- `GET /api/v1/overview` — Full home floorplan, probes, 4-level alerts, webhooks, and delivery audit logs
- `GET /api/v1/events` — Server-Sent Events live stream
- `POST /api/v1/ingest/telemetry` — HMAC-SHA256 authenticated ESP32-C3 ingest (`X-AquaGuard-Signature`)
- `POST /api/v1/drill` — One-click drill simulator (`leak_floor`, `leak_drip`, `freeze`, `low_battery`, `offline`, `clear`)
- `POST /api/v1/webhooks` & `POST /api/v1/webhooks/:id/test` — Feishu / Telegram / Discord / Email / Custom webhook management
