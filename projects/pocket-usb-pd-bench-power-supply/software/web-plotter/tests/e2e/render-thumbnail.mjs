import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const OUT_PATH =
  process.env.THUMBNAIL_OUT ||
  path.resolve(process.cwd(), "../../../../output/thumbnail.png");

fs.mkdirSync(path.dirname(OUT_PATH), { recursive: true });

// Generate clean deterministic step-burst waveform points for SVG preview
function buildWavePaths() {
  const n = 90;
  const vPts = [];
  const iPts = [];
  const pPts = [];
  for (let k = 0; k < n; k++) {
    const x = 36 + (k / (n - 1)) * 504;
    const t = k / 15;
    const cyc = t % 3.0;
    let load = 12.0;
    if (cyc >= 0.7 && cyc < 1.5) load = 6.2;
    else if (cyc >= 1.5 && cyc < 2.2) load = 4.6;
    const v = 12.0 + 0.06 * Math.sin(k * 0.7);
    const cur = Math.min(3.0, v / load) + 0.03 * Math.cos(k * 0.9);
    const pwr = v * cur;
    const vy = 84 - (v / 20) * 66;
    const iy = 84 - (cur / 3.2) * 66;
    const py = 84 - (pwr / 40) * 66;
    vPts.push(`${x.toFixed(1)},${vy.toFixed(1)}`);
    iPts.push(`${x.toFixed(1)},${iy.toFixed(1)}`);
    pPts.push(`${x.toFixed(1)},${py.toFixed(1)}`);
  }
  return {
    v: vPts.join(" "),
    i: iPts.join(" "),
    p: pPts.join(" "),
    pArea: `36,84 ${pPts.join(" ")} 540,84`,
  };
}

const waves = buildWavePaths();

const html = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1600px;
    height: 900px;
    overflow: hidden;
    font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
    background: radial-gradient(circle at 24% 30%, #1d2433 0%, #10131a 55%, #090b10 100%);
    color: #f0efec;
    display: grid;
    grid-template-columns: 820px 1fr;
    padding: 48px 56px;
    gap: 44px;
    position: relative;
  }
  .grid-bg {
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px);
    background-size: 40px 40px;
    pointer-events: none;
  }
  .left-col {
    position: relative;
    z-index: 2;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }
  .kicker {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    font-size: 16px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #8cbef5;
  }
  .kicker-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: #199e70;
    box-shadow: 0 0 12px #199e70;
  }
  .hero-title {
    margin-top: 12px;
    font-size: 62px;
    font-weight: 800;
    letter-spacing: -0.03em;
    line-height: 1.04;
    color: #ffffff;
  }
  .hero-title span {
    color: #3987e5;
  }
  .hero-sub {
    margin-top: 12px;
    font-size: 22px;
    color: #c3c2b7;
    font-weight: 400;
  }
  .device-stage {
    position: relative;
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    margin: 14px 0;
  }
  .badges {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
  }
  .pill {
    font-size: 15px;
    font-weight: 600;
    padding: 8px 15px;
    border-radius: 999px;
    background: rgba(255,255,255,0.06);
    border: 1px solid rgba(255,255,255,0.12);
    color: #e4e3dc;
  }
  .pill.accent {
    background: rgba(57, 135, 229, 0.16);
    border-color: rgba(57, 135, 229, 0.45);
    color: #9ac5f8;
  }
  .right-col {
    position: relative;
    z-index: 2;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 16px;
  }
  .dash-card {
    background: #16171a;
    border: 1px solid rgba(255,255,255,0.11);
    border-radius: 18px;
    padding: 22px 24px;
    box-shadow: 0 28px 64px rgba(0,0,0,0.52);
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  .dash-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .dash-label {
    font-size: 16px;
    font-weight: 700;
    color: #f0efec;
  }
  .dash-live {
    font-size: 13px;
    font-weight: 700;
    padding: 4px 10px;
    border-radius: 6px;
    background: rgba(12,163,12,0.16);
    color: #4de04d;
    border: 1px solid rgba(12,163,12,0.35);
  }
  .mini-kpis {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
  }
  .mini-kpi {
    background: #1e2024;
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px;
    padding: 12px 14px;
  }
  .mini-kpi .lbl {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 13px;
    color: #c3c2b7;
    margin-bottom: 6px;
  }
  .sw { width: 10px; height: 10px; border-radius: 3px; display: inline-block; }
  .mini-kpi .val {
    font-size: 28px;
    font-weight: 800;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.02em;
  }
  .mini-kpi .val small {
    font-size: 14px;
    font-weight: 600;
    color: #898781;
  }
  .wave-box {
    background: #1a1a19;
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px;
    padding: 10px 14px 8px;
  }
  .wave-hdr {
    display: flex;
    justify-content: space-between;
    font-size: 13px;
    font-weight: 600;
    color: #c3c2b7;
    margin-bottom: 4px;
  }
  .spec-bar {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
  }
  .spec-item {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.09);
    border-radius: 12px;
    padding: 13px 16px;
  }
  .spec-item strong {
    display: block;
    font-size: 20px;
    color: #ffffff;
  }
  .spec-item span {
    font-size: 13px;
    color: #9e9d96;
  }
</style>
</head>
<body>
  <div class="grid-bg"></div>

  <div class="left-col">
    <div>
      <div class="kicker"><span class="kicker-dot"></span>Creative Guild · Open Hardware #54 · MIT License</div>
      <h1 class="hero-title">Mini<span>PSU</span></h1>
      <p class="hero-sub">Pocket USB-PD Programmable Lab Power Supply · 1.2–20 V / 0–3 A CV·CC</p>
    </div>

    <div class="device-stage">
      <!-- Precision CAD Studio Render of 90x58mm Anodized Aluminum MiniPSU -->
      <svg width="780" height="470" viewBox="0 0 780 470" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="chassisGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#353b46"/>
            <stop offset="50%" stop-color="#22262e"/>
            <stop offset="100%" stop-color="#171a20"/>
          </linearGradient>
          <linearGradient id="bezelGrad" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#0d1117"/>
            <stop offset="100%" stop-color="#161d29"/>
          </linearGradient>
          <radialGradient id="knobGrad" cx="35%" cy="30%" r="70%">
            <stop offset="0%" stop-color="#eef2f6"/>
            <stop offset="55%" stop-color="#9aa3b2"/>
            <stop offset="100%" stop-color="#4b5362"/>
          </radialGradient>
          <radialGradient id="redBtnGrad" cx="35%" cy="30%" r="70%">
            <stop offset="0%" stop-color="#ff6b6b"/>
            <stop offset="55%" stop-color="#d92b2b"/>
            <stop offset="100%" stop-color="#8a1212"/>
          </radialGradient>
          <filter id="dropShadow" x="-15%" y="-15%" width="140%" height="150%">
            <feDropShadow dx="0" dy="26" stdDeviation="24" flood-color="#000000" flood-opacity="0.65"/>
          </filter>
        </defs>

        <!-- Subtle 4-Layer PCB Ghost Card peeking behind bottom-left -->
        <g transform="translate(30, 295) rotate(-5)" opacity="0.92">
          <rect x="0" y="0" width="235" height="142" rx="10" fill="#0d261c" stroke="#2f8f66" stroke-width="2"/>
          <rect x="14" y="14" width="207" height="114" rx="5" fill="none" stroke="#1f5c43" stroke-dasharray="4 3"/>
          <rect x="26" y="42" width="46" height="46" rx="4" fill="#1e242b" stroke="#c9a45c" stroke-width="1.5"/>
          <text x="49" y="69" fill="#d9c08a" font-size="11" text-anchor="middle" font-weight="700">4.7µH</text>
          <rect x="86" y="34" width="38" height="38" rx="3" fill="#14181e" stroke="#c9a45c" stroke-width="1.2"/>
          <text x="105" y="57" fill="#d9c08a" font-size="9" text-anchor="middle" font-weight="700">TPS55288</text>
          <rect x="142" y="28" width="66" height="72" rx="4" fill="#232933" stroke="#8a96a8" stroke-width="1.2"/>
          <text x="175" y="68" fill="#d2dae6" font-size="10" text-anchor="middle" font-weight="700">ESP32-C3</text>
          <text x="18" y="120" fill="#6fd4a6" font-size="11" font-weight="700">4-LAYER PCB · 86×54mm</text>
        </g>

        <!-- Main MiniPSU Aluminum Chassis (scaled 6x from 90x58mm -> 540x348) -->
        <g transform="translate(135, 36)" filter="url(#dropShadow)">
          <!-- Left USB-C PD 3.0 Port -->
          <rect x="-14" y="138" width="22" height="58" rx="6" fill="#9ea7b4" stroke="#454c57" stroke-width="2"/>
          <rect x="-11" y="148" width="10" height="38" rx="3" fill="#111419"/>
          <text x="-22" y="172" fill="#8cbef5" font-size="12" font-weight="700" text-anchor="end">USB-C PD</text>

          <!-- Right 4mm Red Banana Jack -->
          <rect x="530" y="62" width="34" height="44" rx="8" fill="#c92a2a" stroke="#611212" stroke-width="2"/>
          <circle cx="564" cy="84" r="14" fill="#e03e3e" stroke="#f5b8b8" stroke-width="2"/>
          <circle cx="564" cy="84" r="6" fill="#240808"/>
          <text x="588" y="89" fill="#ff8f8f" font-size="13" font-weight="700">VOUT +</text>

          <!-- Right 4mm Black Banana Jack -->
          <rect x="530" y="142" width="34" height="44" rx="8" fill="#1d2026" stroke="#484e59" stroke-width="2"/>
          <circle cx="564" cy="164" r="14" fill="#2c313a" stroke="#858e9e" stroke-width="2"/>
          <circle cx="564" cy="164" r="6" fill="#090a0d"/>
          <text x="588" y="169" fill="#c3c2b7" font-size="13" font-weight="700">GND −</text>

          <!-- Right Yellow XT30 Output Connector -->
          <rect x="530" y="226" width="30" height="50" rx="5" fill="#e3b11b" stroke="#8f6d08" stroke-width="2"/>
          <circle cx="548" cy="240" r="4" fill="#8c6904"/>
          <circle cx="548" cy="262" r="4" fill="#8c6904"/>
          <text x="572" y="256" fill="#f5d565" font-size="13" font-weight="700">XT30</text>

          <!-- Chassis Body -->
          <rect x="0" y="0" width="540" height="348" rx="22" fill="url(#chassisGrad)" stroke="#555e6e" stroke-width="2.5"/>
          <!-- Chamfer inner trim -->
          <rect x="10" y="10" width="520" height="328" rx="16" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="1.5"/>

          <!-- 4x M2.5 Corner Hex Screws -->
          <g fill="#4c5463" stroke="#181b21" stroke-width="2">
            <circle cx="26" cy="26" r="7"/><circle cx="514" cy="26" r="7"/>
            <circle cx="26" cy="322" r="7"/><circle cx="514" cy="322" r="7"/>
          </g>

          <!-- Thermal Cooling Vent Slots -->
          <g fill="#0e1015">
            <rect x="180" y="22" width="34" height="10" rx="5"/>
            <rect x="226" y="22" width="34" height="10" rx="5"/>
            <rect x="272" y="22" width="34" height="10" rx="5"/>
            <rect x="318" y="22" width="34" height="10" rx="5"/>
          </g>

          <!-- 1.47" IPS TFT Display Module (172x320 Landscape) -->
          <rect x="128" y="52" width="276" height="162" rx="12" fill="#070a0f" stroke="#454e5e" stroke-width="3"/>
          <rect x="138" y="62" width="256" height="142" rx="7" fill="url(#bezelGrad)"/>

          <!-- IPS Live Screen Telemetry Graphics -->
          <text x="152" y="83" fill="#8cbef5" font-size="12" font-weight="700">PD 20.0V</text>
          <rect x="322" y="69" width="60" height="20" rx="5" fill="#0ca30c"/>
          <text x="352" y="83" fill="#ffffff" font-size="12" font-weight="800" text-anchor="middle">CV ON</text>

          <text x="152" y="136" fill="#3987e5" font-size="44" font-weight="800">12.00</text>
          <text x="272" y="136" fill="#8cbef5" font-size="20" font-weight="700">V</text>

          <text x="152" y="176" fill="#d95926" font-size="30" font-weight="800">1.942</text>
          <text x="240" y="176" fill="#f09a75" font-size="16" font-weight="700">A</text>

          <text x="380" y="176" fill="#199e70" font-size="24" font-weight="800" text-anchor="end">23.3 W</text>
          <text x="152" y="196" fill="#898781" font-size="11" font-weight="600">SET 12.00V / 3.00A · 41.2°C · 0.51Wh</text>

          <!-- Physical Red OUTPUT ON/OFF Emergency Keycap -->
          <circle cx="112" cy="272" r="34" fill="#14171c" stroke="#444c59" stroke-width="2"/>
          <circle cx="112" cy="272" r="26" fill="url(#redBtnGrad)" stroke="#ff9999" stroke-width="2"/>
          <text x="112" y="322" fill="#f0a8a8" font-size="11.5" font-weight="700" text-anchor="middle">OUTPUT ON/OFF</text>

          <!-- Knurled Aluminum EC11 Rotary Encoder Knob -->
          <circle cx="388" cy="268" r="42" fill="#14171c" stroke="#4d5666" stroke-width="2"/>
          <circle cx="388" cy="268" r="34" fill="url(#knobGrad)" stroke="#dce3ed" stroke-width="2.5" stroke-dasharray="5 3"/>
          <circle cx="388" cy="268" r="26" fill="url(#knobGrad)"/>
          <circle cx="402" cy="254" r="4" fill="#2c3340"/>
          <text x="388" y="324" fill="#c3c2b7" font-size="11.5" font-weight="700" text-anchor="middle">EC11 ENCODER</text>

          <!-- Front Panel Branding -->
          <text x="250" y="274" fill="#f0efec" font-size="19" font-weight="800" text-anchor="middle" letter-spacing="1.2">MiniPSU</text>
          <text x="250" y="294" fill="#898781" font-size="11" font-weight="600" text-anchor="middle">60W USB-PD BENCH PSU</text>
        </g>
      </svg>
    </div>

    <div class="badges">
      <span class="pill accent">KiCad 4-Layer · 86×54 mm</span>
      <span class="pill">CH224K + TPS55288 + INA226</span>
      <span class="pill">ESP32-C3 · ESP-IDF C++20</span>
      <span class="pill">Watertight STL / GLB Shell</span>
    </div>
  </div>

  <div class="right-col">
    <div class="dash-card">
      <div class="dash-top">
        <span class="dash-label">Browser Real-Time Power Plotter · WebSerial 50 Hz</span>
        <span class="dash-live">● CV REGULATING</span>
      </div>

      <div class="mini-kpis">
        <div class="mini-kpi">
          <div class="lbl"><span class="sw" style="background:#3987e5"></span>Voltage</div>
          <div class="val">12.00 <small>V</small></div>
        </div>
        <div class="mini-kpi">
          <div class="lbl"><span class="sw" style="background:#d95926"></span>Current</div>
          <div class="val">1.942 <small>A</small></div>
        </div>
        <div class="mini-kpi">
          <div class="lbl"><span class="sw" style="background:#199e70"></span>Power</div>
          <div class="val">23.30 <small>W</small></div>
        </div>
      </div>

      <div class="wave-box">
        <div class="wave-hdr"><span>Output Voltage (V)</span><span>Set 12.00 V</span></div>
        <svg width="100%" height="94" viewBox="0 0 556 94">
          <line x1="36" y1="20" x2="540" y2="20" stroke="#2c2c2a" stroke-width="1"/>
          <line x1="36" y1="52" x2="540" y2="52" stroke="#2c2c2a" stroke-width="1"/>
          <line x1="36" y1="84" x2="540" y2="84" stroke="#383835" stroke-width="1"/>
          <line x1="36" y1="44" x2="540" y2="44" stroke="#898781" stroke-dasharray="4 4" stroke-width="1"/>
          <text x="30" y="24" fill="#898781" font-size="11" text-anchor="end">20</text>
          <text x="30" y="56" fill="#898781" font-size="11" text-anchor="end">10</text>
          <text x="30" y="88" fill="#898781" font-size="11" text-anchor="end">0</text>
          <polyline fill="none" stroke="#3987e5" stroke-width="2.5" stroke-linejoin="round" points="${waves.v}"/>
          <circle cx="540" cy="44" r="5" fill="#3987e5" stroke="#1a1a19" stroke-width="2"/>
        </svg>
      </div>

      <div class="wave-box">
        <div class="wave-hdr"><span>Output Current (A)</span><span>Lim 3.00 A</span></div>
        <svg width="100%" height="94" viewBox="0 0 556 94">
          <line x1="36" y1="20" x2="540" y2="20" stroke="#2c2c2a" stroke-width="1"/>
          <line x1="36" y1="52" x2="540" y2="52" stroke="#2c2c2a" stroke-width="1"/>
          <line x1="36" y1="84" x2="540" y2="84" stroke="#383835" stroke-width="1"/>
          <text x="30" y="24" fill="#898781" font-size="11" text-anchor="end">3.0</text>
          <text x="30" y="56" fill="#898781" font-size="11" text-anchor="end">1.5</text>
          <text x="30" y="88" fill="#898781" font-size="11" text-anchor="end">0.0</text>
          <polyline fill="none" stroke="#d95926" stroke-width="2.5" stroke-linejoin="round" points="${waves.i}"/>
        </svg>
      </div>

      <div class="wave-box">
        <div class="wave-hdr"><span>Output Power (W)</span><span>CSV Export · Offline Demo</span></div>
        <svg width="100%" height="94" viewBox="0 0 556 94">
          <line x1="36" y1="20" x2="540" y2="20" stroke="#2c2c2a" stroke-width="1"/>
          <line x1="36" y1="52" x2="540" y2="52" stroke="#2c2c2a" stroke-width="1"/>
          <line x1="36" y1="84" x2="540" y2="84" stroke="#383835" stroke-width="1"/>
          <text x="30" y="24" fill="#898781" font-size="11" text-anchor="end">40</text>
          <text x="30" y="56" fill="#898781" font-size="11" text-anchor="end">20</text>
          <text x="30" y="88" fill="#898781" font-size="11" text-anchor="end">0</text>
          <polygon fill="rgba(25,158,112,0.18)" points="${waves.pArea}"/>
          <polyline fill="none" stroke="#199e70" stroke-width="2.5" stroke-linejoin="round" points="${waves.p}"/>
        </svg>
      </div>
    </div>

    <div class="spec-bar">
      <div class="spec-item">
        <strong>1.2–20 V / 3 A</strong>
        <span>TPS55288 Buck-Boost</span>
      </div>
      <div class="spec-item">
        <strong>16-Bit INA226</strong>
        <span>1.25 mV · 0.25 mA LSB</span>
      </div>
      <div class="spec-item">
        <strong>¥117.9 BOM</strong>
        <span>JLCPCB Gerber + CPL Ready</span>
      </div>
    </div>
  </div>
</body>
</html>`;

const browser = await chromium.launch({
  headless: true,
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});

try {
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  await page.setContent(html, { waitUntil: "load" });
  await page.screenshot({ path: OUT_PATH, type: "png" });
  console.log(JSON.stringify({ ok: true, thumbnail: OUT_PATH, size: fs.statSync(OUT_PATH).size }));
} finally {
  await browser.close();
}
