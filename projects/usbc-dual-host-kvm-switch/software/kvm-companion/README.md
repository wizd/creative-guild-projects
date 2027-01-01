# KVM-Switch 2C Companion (`software/kvm-companion/`)

Cross-platform desktop status dashboard, WebSerial hardware controller, and Node.js CLI for **KVM-Switch 2C**.

## Features

- **WebSerial Hardware Mode**: Connect directly from Chrome/Edge to the RP2040 USB-CDC port (`115200 8N1`).
- **Offline Dual-Host Demo Mode**: Test the exact 4-stage safe disconnect-delay-reenumerate switching FSM without hardware attached.
- **Custom Host Aliases**: Rename Host A / Host B (defaults: `MacBook 工作` / `台式游戏`) with live sync to the simulated/real `0.91"` SSD1306 OLED display.
- **Hotkeys & Switch Analytics**: `Alt+1` (Host A), `Alt+2` (Host B), `Alt+S` (Toggle), total/per-host switch counts, and per-port `SY6280AAC` current-limit monitoring.
- **Node CLI (`kvm-cli`)**: Scriptable status, host switching, alias updates, raw CDC commands, and standalone offline demo.

## Quick Start (Node.js 22 / TypeScript)

```bash
cd software/kvm-companion
pnpm run build
pnpm run start
# Open http://127.0.0.1:4173
```

## CLI Examples

```bash
node dist/src/cli.js demo
node dist/src/cli.js status --url http://127.0.0.1:4173
node dist/src/cli.js switch toggle --url http://127.0.0.1:4173
node dist/src/cli.js alias A "MacBook 工作" --url http://127.0.0.1:4173
```

## Tests

```bash
pnpm run typecheck
pnpm run test
pnpm run e2e
```
