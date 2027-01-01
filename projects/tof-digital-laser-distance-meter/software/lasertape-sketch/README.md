# LaserTape Sketch — WebBLE / WebSerial 2D Floor Plan & Notes Tool

Zero-runtime-dependency TypeScript web application for **LaserTape Mini**.

## Capabilities
- **WebBLE GATT (`6e400001-b5a3-f393-e0a9-e50e24dcca9e`)**: Decodes 16-byte CRC-8 binary notification packets directly from ESP32-C3.
- **WebSerial (115200 bps)**: Parses newline-delimited JSON measurement telemetry over USB-C.
- **Offline Simulation Demo**: Includes 3 interactive room presets (L-Shaped Living Room, Master Bedroom, Woodworking Studio) plus live slider controls for raw distance, Front/Rear/Tripod datum, and dual-axis pitch/roll level bubble.
- **2D Floor Plan Sketch & Export**: Draws consecutive walls with millimeter engineering dimension lines, vertex labels, Shoelace polygon area (`m²`), closure gap indicator, Auto-Close, and standalone **SVG / CSV** export.

## Commands
```bash
pnpm run typecheck   # tsc --noEmit
pnpm run test        # build + Node native unit tests
pnpm run start       # serve at http://127.0.0.1:4173
pnpm run test:e2e    # Playwright headless Chromium E2E test
```
