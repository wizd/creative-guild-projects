# BrewFlow App (`software/brewflow-app`)

Self-hosted connected pour-over telemetry dashboard, bean inventory, recipe library, and flavor radar journal built with **Node.js 22 + TypeScript + `node:sqlite` + `ws` + React 19 + Vite**.

## Quick Start

```bash
# Local development / production build
pnpm install
pnpm run build
PORT=3000 BREWFLOW_DB_PATH=./data/brewflow.sqlite pnpm start

# Docker Compose self-hosting
docker compose up -d --build
```

## Testing

```bash
pnpm run typecheck
pnpm test           # Unit + SQLite + HTTP REST + WebSocket hub tests
pnpm run test:e2e   # Playwright headless Chromium E2E tests
```
