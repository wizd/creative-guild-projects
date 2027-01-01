# NurseryGuard Local — Self-Hosted Pure-LAN Parent Console

Zero-cloud, zero-external-dependency Node.js 22 + TypeScript + SQLite web console for bedside phone, tablet, and desktop monitoring.

## Highlights
- **100% LAN Isolation**: Enforces RFC1918/loopback client IP allowlist (`NG_ALLOW_LAN_ONLY=1`), strict CSP (`default-src 'self'`), optional HMAC-SHA256 LAN PIN lock with 5-attempt lockout, and **0 outbound cloud requests**.
- **Built-in Demo Mode**: Streams genuine `multipart/x-mixed-replace` MJPEG frames (`/api/stream.mjpeg`) with 940 nm night-vision tint, 2700K halo glow, physical shutter blanking, and 1-click simulated Baby Cry / Pet Bark / Warm Room triggers.
- **Bedside Dark-Mode UI & Accessible Climate Charts**: Synchronized single-axis Room Temperature & Relative Humidity SVG small multiples (never dual-axis), hover/keyboard tooltips, opt-in 45°/135° accessibility pattern, and WCAG Table View.

## Quick Start (Node 22+)

```bash
pnpm install
pnpm build
node dist/server.js
# Open http://127.0.0.1:8093 on your local network
```

## Quick Start (Docker Compose)

```bash
cp .env.example .env
docker compose up -d --build
```
