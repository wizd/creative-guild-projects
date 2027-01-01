import { createRequire } from 'node:module';
import { mkdir, readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT_PATH =
  process.env.THUMBNAIL_OUT || path.resolve(__dirname, '../../../../../output/thumbnail.png');
const SCREENSHOT_PATH =
  process.env.UI_SCREENSHOT ||
  path.resolve(__dirname, '../../../../../output/screenshots/desktop-dark-epr140w.png');

async function main() {
  await mkdir(path.dirname(OUT_PATH), { recursive: true });
  const uiPng = await readFile(SCREENSHOT_PATH);
  const uiDataUri = `data:image/png;base64,${uiPng.toString('base64')}`;

  const html = `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; }
  html, body {
    margin: 0; width: 1600px; height: 900px; overflow: hidden;
    font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
    background: radial-gradient(circle at 18% 20%, #1d2633 0%, #101216 58%, #0a0b0d 100%);
    color: #f0efec;
  }
  .canvas {
    position: relative; width: 1600px; height: 900px;
    padding: 52px 60px; display: grid; grid-template-columns: 640px 1fr; gap: 44px; align-items: center;
  }
  .grid-bg {
    position: absolute; inset: 0; opacity: 0.14;
    background-image: linear-gradient(to right, #3987e5 1px, transparent 1px), linear-gradient(to bottom, #3987e5 1px, transparent 1px);
    background-size: 48px 48px;
    mask-image: radial-gradient(circle at 35% 50%, black 0%, transparent 78%);
  }
  .left-col { position: relative; z-index: 2; display: flex; flex-direction: column; gap: 22px; }
  .pill-row { display: flex; gap: 10px; align-items: center; }
  .pill {
    padding: 6px 14px; border-radius: 999px; font-size: 14px; font-weight: 650; letter-spacing: 0.03em;
    border: 1px solid rgba(255,255,255,0.14); background: rgba(255,255,255,0.06); color: #e2e4ea;
  }
  .pill.accent { background: rgba(57,135,229,0.22); border-color: rgba(57,135,229,0.6); color: #8cc2ff; }
  .pill.epr { background: rgba(25,158,112,0.22); border-color: rgba(25,158,112,0.6); color: #6ee7b7; }
  h1 { margin: 0; font-size: 56px; line-height: 1.04; letter-spacing: -0.03em; font-weight: 800; }
  .sub { margin: 0; font-size: 21px; line-height: 1.4; color: #b8bcc8; }
  .device-stage {
    margin-top: 4px; padding: 24px 20px; border-radius: 20px;
    background: linear-gradient(145deg, rgba(255,255,255,0.05), rgba(255,255,255,0.015));
    border: 1px solid rgba(255,255,255,0.12);
    box-shadow: 0 24px 56px rgba(0,0,0,0.52);
  }
  .spec-strip { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
  .spec-box {
    background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.10);
    border-radius: 12px; padding: 12px 14px;
  }
  .spec-k { font-size: 12px; color: #9298a6; text-transform: uppercase; letter-spacing: 0.06em; }
  .spec-v { font-size: 18px; font-weight: 700; margin-top: 4px; color: #f4f5f7; }

  .right-col { position: relative; z-index: 2; display: flex; flex-direction: column; gap: 14px; }
  .browser-frame {
    border-radius: 16px; overflow: hidden;
    border: 1px solid rgba(255,255,255,0.16);
    background: #141413;
    box-shadow: 0 32px 72px rgba(0,0,0,0.62);
  }
  .browser-bar {
    height: 36px; padding: 0 14px; background: #1f2023; border-bottom: 1px solid rgba(255,255,255,0.08);
    display: flex; align-items: center; gap: 8px; font-size: 12.5px; color: #9da3b0;
  }
  .dot { width: 10px; height: 10px; border-radius: 50%; background: #464952; }
  .url-pill {
    margin-left: 10px; background: #121316; padding: 4px 12px; border-radius: 6px;
    font-family: ui-monospace, monospace; font-size: 12px; color: #c9ced8;
  }
  .ui-shot { display: block; width: 100%; height: 690px; object-fit: cover; object-position: top left; }
  .caption-row {
    display: flex; justify-content: space-between; font-size: 13.5px; color: #9aa0ae; padding: 0 4px;
  }
</style>
</head>
<body>
  <div class="grid-bg"></div>
  <div class="canvas">
    <div class="left-col">
      <div class="pill-row">
        <span class="pill accent">OPEN HARDWARE · MIT</span>
        <span class="pill epr">PD 3.1 EPR 28V / 5A · 140W</span>
      </div>
      <h1>WattMeter PD</h1>
      <p class="sub">
        Inline USB-C PD 3.1 Power Meter, 20-bit Ripple Oscilloscope &amp; SOP&apos; E-Marker Cable Tester
      </p>

      <!-- Original precision hardware illustration of the 58x28mm enclosed WattMeter PD -->
      <div class="device-stage">
        <svg viewBox="0 0 600 225" width="100%" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <linearGradient id="metal" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#dfe4ec"/>
              <stop offset="50%" stop-color="#9aa3b2"/>
              <stop offset="100%" stop-color="#6b7382"/>
            </linearGradient>
            <linearGradient id="bodyGrad" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#272b33"/>
              <stop offset="55%" stop-color="#1b1e24"/>
              <stop offset="100%" stop-color="#121418"/>
            </linearGradient>
            <linearGradient id="glassShine" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#ffffff" stop-opacity="0.16"/>
              <stop offset="42%" stop-color="#ffffff" stop-opacity="0.02"/>
              <stop offset="100%" stop-color="#ffffff" stop-opacity="0.0"/>
            </linearGradient>
          </defs>

          <!-- Top 3-way Jog Wheel actuator -->
          <rect x="268" y="18" width="64" height="12" rx="4" fill="#3a414f" stroke="#647087" stroke-width="1.5"/>
          <line x1="286" y1="18" x2="286" y2="30" stroke="#1b1e24" stroke-width="1.5"/>
          <line x1="314" y1="18" x2="314" y2="30" stroke="#1b1e24" stroke-width="1.5"/>

          <!-- Left USB-C 24-pin Male Plug (J1) -->
          <rect x="18" y="84" width="66" height="58" rx="10" fill="url(#metal)" stroke="#4c5360" stroke-width="1.5"/>
          <rect x="30" y="96" width="38" height="34" rx="4" fill="#232832"/>
          <line x1="34" y1="104" x2="64" y2="104" stroke="#eab308" stroke-width="2.5" stroke-dasharray="4 3"/>
          <line x1="34" y1="122" x2="64" y2="122" stroke="#eab308" stroke-width="2.5" stroke-dasharray="4 3"/>

          <!-- Right USB-C 24-pin Female Port Lip (J2) -->
          <rect x="526" y="82" width="52" height="62" rx="12" fill="url(#metal)" stroke="#4c5360" stroke-width="1.5"/>
          <rect x="538" y="94" width="30" height="38" rx="6" fill="#0d0f13"/>
          <rect x="546" y="109" width="14" height="8" rx="2" fill="#3987e5"/>

          <!-- Main Anodized Slate Enclosure Body (62 x 32 mm) -->
          <rect x="78" y="28" width="454" height="170" rx="18" fill="url(#bodyGrad)" stroke="#4a5364" stroke-width="2"/>
          <!-- Inner subtle PCB accent chamfer -->
          <rect x="90" y="40" width="430" height="146" rx="12" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="1.2"/>

          <!-- 4x M2 Corner Screws -->
          <circle cx="106" cy="54" r="5" fill="#101216" stroke="#5a6375" stroke-width="1.5"/>
          <circle cx="504" cy="54" r="5" fill="#101216" stroke="#5a6375" stroke-width="1.5"/>
          <circle cx="106" cy="172" r="5" fill="#101216" stroke="#5a6375" stroke-width="1.5"/>
          <circle cx="504" cy="172" r="5" fill="#101216" stroke="#5a6375" stroke-width="1.5"/>

          <!-- Transparent Acrylic Display Window Bezel (28.4 x 16.8 mm) -->
          <rect x="138" y="49" width="334" height="128" rx="10" fill="#0b0d10" stroke="#3c4657" stroke-width="2"/>
          <!-- Active 1.14" IPS Screen (240x135) -->
          <rect x="150" y="59" width="310" height="108" rx="6" fill="#111317"/>

          <!-- IPS Screen Telemetry Content -->
          <rect x="158" y="66" width="84" height="18" rx="4" fill="rgba(25,158,112,0.22)"/>
          <text x="166" y="79" fill="#4ade80" font-size="11" font-weight="700" font-family="ui-monospace, monospace">PD 3.1 EPR</text>
          <text x="452" y="79" fill="#9ca3af" font-size="11" font-weight="600" text-anchor="end" font-family="ui-monospace, monospace">FWD ▸ 5A E-MKR</text>

          <!-- Voltage (Blue swatch) -->
          <rect x="160" y="96" width="6" height="20" rx="2" fill="#3987e5"/>
          <text x="172" y="114" fill="#f0efec" font-size="24" font-weight="800" font-family="ui-monospace, monospace">27.98V</text>

          <!-- Current (Orange swatch) -->
          <rect x="160" y="128" width="6" height="20" rx="2" fill="#d95926"/>
          <text x="172" y="146" fill="#f0efec" font-size="24" font-weight="800" font-family="ui-monospace, monospace">4.99A</text>

          <!-- Power (Aqua swatch) -->
          <rect x="314" y="96" width="6" height="24" rx="2" fill="#199e70"/>
          <text x="326" y="118" fill="#f0efec" font-size="28" font-weight="800" font-family="ui-monospace, monospace">139.6W</text>
          <text x="326" y="144" fill="#a8adb8" font-size="13" font-weight="600" font-family="ui-monospace, monospace">96mΩ · 38mVpp</text>

          <!-- Glass reflection overlay -->
          <rect x="138" y="49" width="334" height="128" rx="10" fill="url(#glassShine)"/>

          <!-- Bottom Aux USB-C WebSerial Port label -->
          <rect x="266" y="196" width="68" height="8" rx="3" fill="#5b6475"/>
          <text x="300" y="219" fill="#8b92a3" font-size="11.5" font-weight="600" text-anchor="middle" font-family="ui-monospace, monospace">J3 AUX USB-C · 100Hz WEBSERIAL · 58×28mm 4L 2oz PCB</text>
        </svg>
      </div>

      <div class="spec-strip">
        <div class="spec-box">
          <div class="spec-k">Sampling IC</div>
          <div class="spec-v">INA228 20-bit</div>
        </div>
        <div class="spec-box">
          <div class="spec-k">PD / E-Marker</div>
          <div class="spec-v">FUSB302B · SOP&apos;</div>
        </div>
        <div class="spec-box">
          <div class="spec-k">MCU + Display</div>
          <div class="spec-v">ESP32-C3 + 1.14&quot;</div>
        </div>
      </div>
    </div>

    <div class="right-col">
      <div class="browser-frame">
        <div class="browser-bar">
          <span class="dot"></span><span class="dot"></span><span class="dot"></span>
          <span class="url-pill">wattmeter-pd · Browser Oscilloscope &amp; PD 3.1 Analyzer</span>
        </div>
        <img class="ui-shot" src="${uiDataUri}" alt="WattMeter PD Browser Workbench" />
      </div>
      <div class="caption-row">
        <span>Creative Guild #66 · KiCad 8/9 4L PCB + ESP-IDF Firmware + STL/GLB + WebSerial UI</span>
        <span>100% Original MIT Open Source</span>
      </div>
    </div>
  </div>
</body>
</html>`;

  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
    await page.setContent(html, { waitUntil: 'load' });
    await page.waitForTimeout(120);
    await page.screenshot({ path: OUT_PATH, type: 'png' });
    console.log(`THUMBNAIL_RENDERED: ${OUT_PATH} (1600x900)`);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error('THUMBNAIL_RENDER_FAIL:', err);
  process.exit(1);
});
