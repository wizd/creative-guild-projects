import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const OUT_PATH =
  process.env.THUMBNAIL_OUT ||
  path.resolve(process.cwd(), '../../../../output/thumbnail.png');

fs.mkdirSync(path.dirname(OUT_PATH), { recursive: true });

const HTML = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1600px;
    height: 900px;
    overflow: hidden;
    background: radial-gradient(circle at 72% 38%, #1e2c3e 0%, #0d131b 55%, #070a0f 100%);
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    color: #f1f5f9;
    position: relative;
  }
  .grid-bg {
    position: absolute; inset: 0;
    background-image:
      linear-gradient(rgba(148,163,184,0.05) 1px, transparent 1px),
      linear-gradient(90deg, rgba(148,163,184,0.05) 1px, transparent 1px);
    background-size: 48px 48px;
  }
  .glow-orange {
    position: absolute; right: 130px; top: 120px; width: 620px; height: 620px;
    background: radial-gradient(circle, rgba(249,91,23,0.22) 0%, rgba(249,91,23,0) 68%);
    pointer-events: none;
  }
  .glow-cyan {
    position: absolute; left: -60px; bottom: -80px; width: 520px; height: 520px;
    background: radial-gradient(circle, rgba(34,211,238,0.16) 0%, rgba(34,211,238,0) 70%);
    pointer-events: none;
  }
  .layout {
    position: relative; z-index: 2;
    display: grid; grid-template-columns: 640px 1fr;
    height: 100%; padding: 66px 76px;
    align-items: center; gap: 24px;
  }
  .eyebrow {
    display: inline-flex; align-items: center; gap: 10px;
    padding: 8px 16px; border-radius: 999px;
    background: rgba(249,91,23,0.16);
    border: 1px solid rgba(249,91,23,0.5);
    color: #ffb18b; font-size: 16px; font-weight: 700;
    letter-spacing: 0.06em; text-transform: uppercase;
    margin-bottom: 24px;
  }
  h1 {
    font-size: 72px; font-weight: 900; line-height: 1.02;
    letter-spacing: -0.03em; margin-bottom: 18px;
  }
  h1 span { color: #f95b17; }
  .subtitle {
    font-size: 24px; line-height: 1.45; color: #b6c4d6;
    margin-bottom: 34px; max-width: 560px;
  }
  .specs {
    display: grid; grid-template-columns: 1fr 1fr; gap: 14px;
    margin-bottom: 34px;
  }
  .spec-box {
    background: rgba(20, 27, 36, 0.85);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 14px; padding: 15px 18px;
  }
  .spec-k {
    font-size: 12px; letter-spacing: 0.08em; text-transform: uppercase;
    color: #7e90a8; font-weight: 700; margin-bottom: 4px;
  }
  .spec-v {
    font-size: 18px; font-weight: 700; color: #eef4fa;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  }
  .footer-bar {
    display: flex; align-items: center; gap: 14px;
    font-size: 15px; color: #8da0b8;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: #22c55e; box-shadow: 0 0 10px #22c55e; }
  .stage {
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    position: relative;
  }
  .hero-svg {
    width: 820px; height: 740px;
    filter: drop-shadow(0 38px 50px rgba(0, 0, 0, 0.65));
  }
</style>
</head>
<body>
  <div class="grid-bg"></div>
  <div class="glow-orange"></div>
  <div class="glow-cyan"></div>
  <div class="layout">
    <div>
      <div class="eyebrow">Creative Guild · MIT Open Hardware #77</div>
      <h1>Solar<span>Alert</span><br/>Radio</h1>
      <p class="subtitle">
        Open-Source FM / AM / NOAA 7-Channel Weather Band Emergency Solar Radio, 1050 Hz Auto-Wake Alert &amp; SOS Beacon
      </p>
      <div class="specs">
        <div class="spec-box">
          <div class="spec-k">MCU + RF FRONT-END</div>
          <div class="spec-v">ESP32-C3 + Si4735/07</div>
        </div>
        <div class="spec-box">
          <div class="spec-k">DUAL POWER &amp; MPPT</div>
          <div class="spec-v">CN3791 6V + 18650</div>
        </div>
        <div class="spec-box">
          <div class="spec-k">ALERT &amp; AUDIO</div>
          <div class="spec-v">1050Hz DSP + 3W Amp</div>
        </div>
        <div class="spec-box">
          <div class="spec-k">PCB + ENCLOSURE</div>
          <div class="spec-v">112×64mm · STL/GLB</div>
        </div>
      </div>
      <div class="footer-bar">
        <span class="dot"></span>
        <span>KiCad 8/9 · ESP-IDF C/C++ · Web Configurator · MIT License</span>
      </div>
    </div>

    <div class="stage">
      <!-- High-detail technical studio product illustration of SolarAlert Radio -->
      <svg class="hero-svg" viewBox="0 0 820 740" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="bodyGrad" x1="0" y1="0" x2="0.9" y2="1">
            <stop offset="0%" stop-color="#2c3542"/>
            <stop offset="55%" stop-color="#1b222c"/>
            <stop offset="100%" stop-color="#11161d"/>
          </linearGradient>
          <linearGradient id="orangeGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#ff742c"/>
            <stop offset="55%" stop-color="#f95b17"/>
            <stop offset="100%" stop-color="#c63907"/>
          </linearGradient>
          <linearGradient id="solarGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#1a458c"/>
            <stop offset="50%" stop-color="#0f2c61"/>
            <stop offset="100%" stop-color="#0a1e44"/>
          </linearGradient>
          <linearGradient id="metalGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#e2e8f0"/>
            <stop offset="50%" stop-color="#94a3b8"/>
            <stop offset="100%" stop-color="#475569"/>
          </linearGradient>
          <radialGradient id="spotBeam" cx="0%" cy="50%" r="100%">
            <stop offset="0%" stop-color="#fef9c3" stop-opacity="0.72"/>
            <stop offset="45%" stop-color="#bae6fd" stop-opacity="0.22"/>
            <stop offset="100%" stop-color="#bae6fd" stop-opacity="0"/>
          </radialGradient>
        </defs>

        <!-- Ground shadow -->
        <ellipse cx="400" cy="650" rx="315" ry="38" fill="rgba(0,0,0,0.52)"/>

        <!-- Telescopic Stainless Whip Antenna -->
        <line x1="628" y1="220" x2="718" y2="34" stroke="url(#metalGrad)" stroke-width="11" stroke-linecap="round"/>
        <line x1="665" y1="144" x2="718" y2="34" stroke="#f1f5f9" stroke-width="6.5" stroke-linecap="round"/>
        <circle cx="719" cy="32" r="9.5" fill="url(#metalGrad)"/>

        <!-- 1W Spotlight light cone on right -->
        <polygon points="704,354 818,284 818,450 704,394" fill="url(#spotBeam)"/>

        <!-- Top Integrated Rugged Carry Handle (Safety Orange TPU) -->
        <path d="M 215 245 L 215 168 Q 215 128 258 128 L 542 128 Q 585 128 585 168 L 585 245"
              fill="none" stroke="url(#orangeGrad)" stroke-width="40" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M 262 128 L 538 128" stroke="#ff965a" stroke-width="6" stroke-linecap="round" opacity="0.65"/>
        <!-- Grip ribs on handle -->
        <g stroke="#9a2b04" stroke-width="5" stroke-linecap="round">
          <line x1="330" y1="112" x2="330" y2="144"/>
          <line x1="358" y1="112" x2="358" y2="144"/>
          <line x1="386" y1="112" x2="386" y2="144"/>
          <line x1="414" y1="112" x2="414" y2="144"/>
          <line x1="442" y1="112" x2="442" y2="144"/>
          <line x1="470" y1="112" x2="470" y2="144"/>
        </g>

        <!-- Tilted Top 6V Monocrystalline Solar Panel Deck -->
        <polygon points="154,234 646,234 622,190 178,190" fill="#18202b" stroke="#334155" stroke-width="3"/>
        <polygon points="200,226 600,226 584,197 216,197" fill="url(#solarGrad)" stroke="#38bdf8" stroke-width="1.5" opacity="0.95"/>
        <!-- Solar Cell Grid Lines -->
        <g stroke="rgba(186,230,253,0.45)" stroke-width="1.2">
          <line x1="264" y1="197" x2="256" y2="226"/>
          <line x1="316" y1="197" x2="312" y2="226"/>
          <line x1="368" y1="197" x2="368" y2="226"/>
          <line x1="420" y1="197" x2="424" y2="226"/>
          <line x1="472" y1="197" x2="480" y2="226"/>
          <line x1="524" y1="197" x2="536" y2="226"/>
          <line x1="208" y1="211" x2="592" y2="211"/>
        </g>

        <!-- Left Side Waterproof Port Bay Collar -->
        <rect x="92" y="318" width="22" height="196" rx="8" fill="#11161d" stroke="#334155" stroke-width="3"/>
        <rect x="96" y="340" width="12" height="32" rx="4" fill="#64748b"/>
        <rect x="96" y="392" width="12" height="46" rx="3" fill="#22d3ee" opacity="0.75"/>
        <circle cx="102" cy="472" r="10" fill="#94a3b8" stroke="#0f172a" stroke-width="3"/>

        <!-- Right Side 1W Spotlight Reflector & Dual SOS LEDs -->
        <rect x="688" y="324" width="28" height="92" rx="10" fill="url(#metalGrad)"/>
        <ellipse cx="716" cy="370" rx="10" ry="38" fill="#fef9c3" stroke="#94a3b8" stroke-width="3"/>
        <circle cx="702" cy="456" r="13" fill="#ef4444" stroke="#fca5a5" stroke-width="3"/>
        <circle cx="702" cy="496" r="13" fill="#f8fafc" stroke="#94a3b8" stroke-width="3"/>

        <!-- Main Rugged Charcoal Housing (134x76mm proportions) -->
        <rect x="110" y="232" width="582" height="356" rx="42" fill="url(#bodyGrad)" stroke="#394657" stroke-width="4"/>

        <!-- 4 Safety-Orange TPU Shock-Absorbing Corner Bumpers -->
        <path d="M 110 315 L 110 274 Q 110 232 152 232 L 204 232 L 204 260 L 154 260 Q 138 260 138 276 L 138 315 Z" fill="url(#orangeGrad)"/>
        <path d="M 692 315 L 692 274 Q 692 232 650 232 L 598 232 L 598 260 L 648 260 Q 664 260 664 276 L 664 315 Z" fill="url(#orangeGrad)"/>
        <path d="M 110 505 L 110 546 Q 110 588 152 588 L 204 588 L 204 560 L 154 560 Q 138 560 138 544 L 138 505 Z" fill="url(#orangeGrad)"/>
        <path d="M 692 505 L 692 546 Q 692 588 650 588 L 598 588 L 598 560 L 648 560 Q 664 560 664 544 L 664 505 Z" fill="url(#orangeGrad)"/>

        <!-- Left 40mm Waterproof Acoustic Speaker Grille -->
        <circle cx="246" cy="410" r="108" fill="#121820" stroke="#334155" stroke-width="5"/>
        <circle cx="246" cy="410" r="92" fill="#0b0f15" stroke="#1e293b" stroke-width="3"/>
        <g stroke="#2a3545" stroke-width="7" stroke-linecap="round">
          <line x1="184" y1="354" x2="308" y2="354"/>
          <line x1="166" y1="376" x2="326" y2="376"/>
          <line x1="160" y1="398" x2="332" y2="398"/>
          <line x1="160" y1="420" x2="332" y2="420"/>
          <line x1="166" y1="442" x2="326" y2="442"/>
          <line x1="184" y1="464" x2="308" y2="464"/>
        </g>
        <circle cx="246" cy="410" r="24" fill="#1b232e" stroke="#f95b17" stroke-width="2.5"/>
        <text x="246" y="415" text-anchor="middle" fill="#f95b17" font-family="monospace" font-weight="800" font-size="14">3W</text>

        <!-- Glowing 0.96" OLED Display Bezel (Center-Top-Right) -->
        <rect x="386" y="286" width="248" height="126" rx="14" fill="#0c1118" stroke="#3b495c" stroke-width="4"/>
        <rect x="400" y="300" width="220" height="98" rx="8" fill="#030a10" stroke="#164e63" stroke-width="2"/>
        <!-- OLED Content -->
        <text x="414" y="324" fill="#f95b17" font-family="monospace" font-weight="700" font-size="13">NOAA WX7 · 1050Hz WATCH</text>
        <text x="414" y="366" fill="#22d3ee" font-family="monospace" font-weight="800" font-size="36">162.550</text>
        <text x="572" y="366" fill="#67e8f9" font-family="monospace" font-weight="700" font-size="16">MHz</text>
        <text x="414" y="388" fill="#86efac" font-family="monospace" font-size="12">RSSI 56dBuV  SOLAR +210mA</text>
        <!-- Signal Bars on OLED -->
        <g fill="#22d3ee">
          <rect x="580" y="322" width="5" height="6" rx="1"/>
          <rect x="588" y="318" width="5" height="10" rx="1"/>
          <rect x="596" y="314" width="5" height="14" rx="1"/>
          <rect x="604" y="310" width="5" height="18" rx="1"/>
        </g>

        <!-- Tactile Field Control Buttons (SOS Red + Band + Watch + Light) -->
        <g>
          <circle cx="418" cy="480" r="24" fill="#dc2626" stroke="#fca5a5" stroke-width="3"/>
          <text x="418" y="485" text-anchor="middle" fill="#fff" font-family="monospace" font-weight="800" font-size="13">SOS</text>

          <circle cx="476" cy="480" r="19" fill="#263140" stroke="#64748b" stroke-width="2.5"/>
          <text x="476" y="484" text-anchor="middle" fill="#cbd5e1" font-family="monospace" font-weight="700" font-size="10">BAND</text>

          <circle cx="526" cy="480" r="19" fill="#263140" stroke="#64748b" stroke-width="2.5"/>
          <text x="526" y="484" text-anchor="middle" fill="#cbd5e1" font-family="monospace" font-weight="700" font-size="10">SCAN</text>
        </g>

        <!-- Knurled Brushed Aluminum EC11 Rotary Tuning Dial -->
        <circle cx="602" cy="486" r="44" fill="#131922" stroke="#475569" stroke-width="3"/>
        <circle cx="602" cy="486" r="35" fill="url(#metalGrad)" stroke="#e2e8f0" stroke-width="2"/>
        <circle cx="602" cy="486" r="25" fill="#1e293b"/>
        <circle cx="614" cy="474" r="5" fill="#f95b17"/>

        <!-- Bottom Recessed Model Nameplate -->
        <text x="400" y="556" text-anchor="middle" fill="#94a3b8" font-family="monospace" font-weight="700" font-size="14" letter-spacing="3">SOLARALERT · OPEN EMERGENCY RADIO</text>
      </svg>
    </div>
  </div>
</body>
</html>`;

async function main() {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  await page.setContent(HTML, { waitUntil: 'load' });
  await page.screenshot({ path: OUT_PATH, type: 'png' });
  await browser.close();
  console.log(JSON.stringify({ ok: true, thumbnail: OUT_PATH, bytes: fs.statSync(OUT_PATH).size }, null, 2));
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
