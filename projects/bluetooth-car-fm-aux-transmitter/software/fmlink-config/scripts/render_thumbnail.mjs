import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const OUT_PATH = process.env.THUMBNAIL_OUT ?? path.resolve(process.cwd(), "../../../../output/thumbnail.png");

const HTML = `<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1600px;
    height: 900px;
    overflow: hidden;
    background: radial-gradient(circle at 72% 46%, #143252 0%, #091322 52%, #050911 100%);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans CJK SC", "PingFang SC", sans-serif;
    color: #f8fafc;
    position: relative;
  }
  .grid-bg {
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(56, 189, 248, 0.06) 1px, transparent 1px),
      linear-gradient(90deg, rgba(56, 189, 248, 0.06) 1px, transparent 1px);
    background-size: 48px 48px;
    mask-image: radial-gradient(circle at 60% 50%, black 20%, transparent 82%);
  }
  .container {
    position: relative;
    z-index: 2;
    width: 100%;
    height: 100%;
    display: grid;
    grid-template-columns: 650px 1fr;
    align-items: center;
    padding: 64px 72px;
    gap: 32px;
  }
  .left {
    display: flex;
    flex-direction: column;
    gap: 24px;
  }
  .eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    align-self: flex-start;
    padding: 8px 16px;
    border-radius: 999px;
    background: rgba(34, 211, 238, 0.14);
    border: 1px solid rgba(34, 211, 238, 0.4);
    color: #38e8ff;
    font-size: 16px;
    font-weight: 700;
    letter-spacing: 0.8px;
  }
  h1 {
    font-size: 62px;
    font-weight: 800;
    line-height: 1.08;
    letter-spacing: -1px;
    background: linear-gradient(135deg, #ffffff 30%, #7dd3fc 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .cn-title {
    font-size: 28px;
    font-weight: 700;
    color: #cbd5e1;
    line-height: 1.35;
  }
  .desc {
    font-size: 18px;
    color: #94a3b8;
    line-height: 1.6;
  }
  .specs {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 14px;
    margin-top: 8px;
  }
  .spec {
    background: rgba(15, 23, 42, 0.78);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 14px;
    padding: 14px 16px;
  }
  .spec-k {
    font-size: 13px;
    color: #38bdf8;
    font-weight: 700;
    letter-spacing: 0.5px;
    margin-bottom: 4px;
  }
  .spec-v {
    font-size: 17px;
    font-weight: 700;
    color: #f1f5f9;
  }
  .footer-bar {
    display: flex;
    gap: 12px;
    margin-top: 4px;
  }
  .chip {
    font-family: ui-monospace, Menlo, monospace;
    font-size: 14px;
    font-weight: 700;
    padding: 6px 12px;
    border-radius: 8px;
    background: rgba(52, 211, 153, 0.14);
    border: 1px solid rgba(52, 211, 153, 0.35);
    color: #6ee7b7;
  }
  .right {
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
  }
  .glow {
    position: absolute;
    width: 620px;
    height: 480px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(34, 211, 238, 0.26) 0%, rgba(14, 165, 233, 0.06) 55%, transparent 72%);
    filter: blur(22px);
  }
</style>
</head>
<body>
  <div class="grid-bg"></div>
  <div class="container">
    <div class="left">
      <div class="eyebrow">CREATIVE GUILD #76 · OPEN HARDWARE MIT</div>
      <h1>FM-Link Car</h1>
      <div class="cn-title">老车无损蓝牙转 FM/AUX 桥接器<br/>&amp; 12V/24V 电瓶健康电压表</div>
      <p class="desc">ESP32 A2DP + PCM5102A DAC + QN8027 微功率立体声 FM/RDS + B600 隔离 3.5mm AUX 消除电流啸叫</p>
      <div class="specs">
        <div class="spec">
          <div class="spec-k">DUAL-PATH AUDIO</div>
          <div class="spec-v">87.5–108.0 MHz + 隔离 AUX</div>
        </div>
        <div class="spec">
          <div class="spec-k">AUTOMOTIVE POWER</div>
          <div class="spec-v">12V/24V 双路 5V/3A 快充</div>
        </div>
        <div class="spec">
          <div class="spec-k">COMPACT 4L PCB</div>
          <div class="spec-v">72 × 48 mm · KiCad 8/9</div>
        </div>
        <div class="spec">
          <div class="spec-k">COMPLETE BOM</div>
          <div class="spec-v">≈ ¥97.20 · ASA 磁吸外壳</div>
        </div>
      </div>
      <div class="footer-bar">
        <span class="chip">Gerber + BOM/CPL</span>
        <span class="chip">STL + GLB</span>
        <span class="chip">ESP-IDF C/C++</span>
        <span class="chip">WebSerial Config</span>
      </div>
    </div>

    <div class="right">
      <div class="glow"></div>
      <!-- High-Precision Studio Product Illustration (Original Vector Hardware Render) -->
      <svg width="790" height="690" viewBox="0 0 790 690" fill="none" xmlns="http://www.w3.org/2000/svg" style="position:relative;z-index:2;filter:drop-shadow(0 38px 54px rgba(0,0,0,0.65));">
        <defs>
          <linearGradient id="bodyTop" x1="120" y1="80" x2="660" y2="500" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#2b3648"/>
            <stop offset="45%" stop-color="#1b2432"/>
            <stop offset="100%" stop-color="#111722"/>
          </linearGradient>
          <linearGradient id="bodySide" x1="110" y1="440" x2="690" y2="560" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#141c28"/>
            <stop offset="100%" stop-color="#0b1018"/>
          </linearGradient>
          <linearGradient id="bezel" x1="145" y1="150" x2="465" y2="335" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#0c1522"/>
            <stop offset="100%" stop-color="#04080f"/>
          </linearGradient>
          <linearGradient id="knobMetal" x1="485" y1="220" x2="650" y2="395" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#e2e8f0"/>
            <stop offset="35%" stop-color="#94a3b8"/>
            <stop offset="70%" stop-color="#475569"/>
            <stop offset="100%" stop-color="#cbd5e1"/>
          </linearGradient>
          <radialGradient id="knobFace" cx="42%" cy="35%" r="65%">
            <stop offset="0%" stop-color="#475569"/>
            <stop offset="55%" stop-color="#1e293b"/>
            <stop offset="100%" stop-color="#0f172a"/>
          </radialGradient>
          <linearGradient id="goldPad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#fcd34d"/>
            <stop offset="100%" stop-color="#b45309"/>
          </linearGradient>
          <filter id="cyanGlow" x="-25%" y="-25%" width="150%" height="150%">
            <feGaussianBlur stdDeviation="5" result="blur"/>
            <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
          </filter>
        </defs>

        <!-- Air-Vent Magnetic Cradle Pedestal (rear/bottom silhouette) -->
        <g transform="translate(275, 534)">
          <rect x="20" y="0" width="200" height="44" rx="14" fill="#17202e" stroke="#334155" stroke-width="2"/>
          <rect x="78" y="40" width="84" height="44" rx="10" fill="#111824" stroke="#334155" stroke-width="2"/>
          <rect x="92" y="80" width="22" height="54" rx="8" fill="#1e293b" stroke="#475569" stroke-width="2"/>
          <rect x="126" y="80" width="22" height="54" rx="8" fill="#1e293b" stroke="#475569" stroke-width="2"/>
          <text x="120" y="27" text-anchor="middle" fill="#94a3b8" font-family="ui-monospace,monospace" font-size="13" font-weight="700">N52 MAG VENT MOUNT</text>
        </g>

        <!-- Main Dashboard Housing Extruded Lower Wall (3D depth) -->
        <rect x="76" y="136" width="638" height="390" rx="44" fill="url(#bodySide)" stroke="#334155" stroke-width="2.5"/>

        <!-- Main Top Shell Surface -->
        <rect x="76" y="106" width="638" height="384" rx="44" fill="url(#bodyTop)" stroke="#475569" stroke-width="2.5"/>
        <!-- Subtle machined chamfer inner border -->
        <rect x="92" y="122" width="606" height="352" rx="34" fill="none" stroke="rgba(148,163,184,0.18)" stroke-width="1.5"/>

        <!-- Bottom Edge I/O Port Labels & Connectors -->
        <g transform="translate(120, 492)">
          <!-- USB-C Config -->
          <rect x="0" y="0" width="66" height="18" rx="9" fill="#050911" stroke="#64748b" stroke-width="2"/>
          <rect x="14" y="6" width="38" height="6" rx="3" fill="#38bdf8"/>
          <text x="33" y="34" text-anchor="middle" fill="#94a3b8" font-family="ui-monospace,monospace" font-size="12" font-weight="700">USB-C CFG</text>

          <!-- 3.5mm Isolated AUX -->
          <g transform="translate(126, 0)">
            <circle cx="24" cy="9" r="14" fill="#050911" stroke="url(#goldPad)" stroke-width="3.5"/>
            <circle cx="24" cy="9" r="6" fill="#0f172a"/>
            <text x="24" y="36" text-anchor="middle" fill="#fcd34d" font-family="ui-monospace,monospace" font-size="12" font-weight="700">ISO AUX</text>
          </g>

          <!-- Dual 5V/3A Fast Charge -->
          <g transform="translate(328, 0)">
            <rect x="0" y="0" width="76" height="18" rx="5" fill="#050911" stroke="#38bdf8" stroke-width="2"/>
            <rect x="10" y="6" width="56" height="6" rx="2" fill="#0ea5e9"/>
            <text x="38" y="34" text-anchor="middle" fill="#7dd3fc" font-family="ui-monospace,monospace" font-size="12" font-weight="700">5V/3A USB-A</text>
          </g>
          <g transform="translate(438, 0)">
            <rect x="0" y="0" width="66" height="18" rx="9" fill="#050911" stroke="#38bdf8" stroke-width="2"/>
            <rect x="14" y="6" width="38" height="6" rx="3" fill="#22d3ee"/>
            <text x="33" y="34" text-anchor="middle" fill="#7dd3fc" font-family="ui-monospace,monospace" font-size="12" font-weight="700">5V/3A USB-C</text>
          </g>
        </g>

        <!-- 1.3" High-Contrast OLED Display Module (Left) -->
        <g transform="translate(122, 166)">
          <rect x="0" y="0" width="332" height="218" rx="20" fill="url(#bezel)" stroke="#334155" stroke-width="3"/>
          <rect x="14" y="14" width="304" height="190" rx="12" fill="#02080f" stroke="rgba(34,211,238,0.35)" stroke-width="1.5"/>

          <!-- OLED Content -->
          <text x="30" y="42" fill="#38bdf8" font-family="ui-monospace,monospace" font-size="14" font-weight="700">BT A2DP · STEREO</text>
          <text x="302" y="42" text-anchor="end" fill="#7dd3fc" font-family="ui-monospace,monospace" font-size="14" font-weight="700">VOL 78%</text>

          <text x="166" y="114" text-anchor="middle" fill="#38e8ff" font-family="ui-monospace,monospace" font-size="56" font-weight="800" filter="url(#cyanGlow)">88.1</text>
          <text x="275" y="114" fill="#38bdf8" font-family="ui-monospace,monospace" font-size="18" font-weight="700">MHz</text>

          <line x1="28" y1="132" x2="304" y2="132" stroke="rgba(56,189,248,0.28)" stroke-width="1.5"/>
          <text x="30" y="156" fill="#e0f2fe" font-family="ui-monospace,monospace" font-size="14">▶ Midnight Highway - A2DP</text>
          <line x1="28" y1="168" x2="304" y2="168" stroke="rgba(56,189,248,0.28)" stroke-width="1.5"/>

          <text x="30" y="191" fill="#7dd3fc" font-family="ui-monospace,monospace" font-size="14" font-weight="700">RDS: FM-LINK</text>
          <text x="302" y="191" text-anchor="end" fill="#34d399" font-family="ui-monospace,monospace" font-size="15" font-weight="800">14.2V OK</text>
        </g>

        <!-- Preset Pill Indicators below OLED -->
        <g transform="translate(122, 404)">
          <rect x="0" y="0" width="98" height="36" rx="10" fill="rgba(34,211,238,0.16)" stroke="#22d3ee" stroke-width="1.8"/>
          <text x="49" y="23" text-anchor="middle" fill="#38e8ff" font-family="ui-monospace,monospace" font-size="14" font-weight="700">P1 88.1</text>

          <rect x="116" y="0" width="98" height="36" rx="10" fill="rgba(15,23,42,0.85)" stroke="#334155" stroke-width="1.5"/>
          <text x="165" y="23" text-anchor="middle" fill="#94a3b8" font-family="ui-monospace,monospace" font-size="14" font-weight="700">P2 97.9</text>

          <rect x="232" y="0" width="98" height="36" rx="10" fill="rgba(15,23,42,0.85)" stroke="#334155" stroke-width="1.5"/>
          <text x="281" y="23" text-anchor="middle" fill="#94a3b8" font-family="ui-monospace,monospace" font-size="14" font-weight="700">P3 107.7</text>
        </g>

        <!-- WS2812B Status LED -->
        <circle cx="486" cy="176" r="7" fill="#22d3ee" filter="url(#cyanGlow)"/>
        <text x="504" y="181" fill="#7dd3fc" font-family="ui-monospace,monospace" font-size="12" font-weight="700">BT LOCKED</text>

        <!-- Large Blind-Operation Knurled Rotary Encoder Knob (Right) -->
        <g transform="translate(576, 308)">
          <!-- Outer shadow & cyan halo ring -->
          <circle cx="0" cy="8" r="96" fill="rgba(0,0,0,0.55)"/>
          <circle cx="0" cy="0" r="94" fill="none" stroke="rgba(34,211,238,0.45)" stroke-width="2.5"/>
          <!-- Knurled aluminum body -->
          <circle cx="0" cy="0" r="86" fill="url(#knobMetal)" stroke="#cbd5e1" stroke-width="2"/>
          <!-- Knurl ticks -->
          <circle cx="0" cy="0" r="82" fill="none" stroke="#1e293b" stroke-width="6" stroke-dasharray="4 6"/>
          <!-- Machined dark inner cap -->
          <circle cx="0" cy="0" r="66" fill="url(#knobFace)" stroke="#64748b" stroke-width="2"/>
          <!-- Tactile indicator notch -->
          <line x1="0" y1="-56" x2="0" y2="-36" stroke="#38e8ff" stroke-width="4.5" stroke-linecap="round" filter="url(#cyanGlow)"/>
          <text x="0" y="6" text-anchor="middle" fill="#e2e8f0" font-family="ui-monospace,monospace" font-size="13" font-weight="800" letter-spacing="1">TUNE / VOL</text>
          <text x="0" y="25" text-anchor="middle" fill="#64748b" font-family="ui-monospace,monospace" font-size="11" font-weight="700">PRESS · 2× NEXT</text>
        </g>

        <!-- Top-Right Mini Hardware Spec Callout -->
        <g transform="translate(500, 38)">
          <rect x="0" y="0" width="214" height="48" rx="12" fill="rgba(15,23,42,0.9)" stroke="rgba(56,189,248,0.4)" stroke-width="1.5"/>
          <text x="107" y="20" text-anchor="middle" fill="#38bdf8" font-family="ui-monospace,monospace" font-size="11" font-weight="700">ZERO ALTERNATOR WHINE</text>
          <text x="107" y="38" text-anchor="middle" fill="#e2e8f0" font-family="ui-monospace,monospace" font-size="13" font-weight="700">B600 600:600Ω Isolation</text>
        </g>
      </svg>
    </div>
  </div>
</body>
</html>`;

async function main() {
  const browser = await chromium.launch({
    headless: true,
    executablePath: "/usr/bin/chromium",
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
    await page.setContent(HTML, { waitUntil: "networkidle" });
    await page.screenshot({ path: OUT_PATH, type: "png" });
    console.log(`Rendered high-resolution 1600x900 thumbnail to ${OUT_PATH}`);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
