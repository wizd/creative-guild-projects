#!/usr/bin/env node
/**
 * Composes a clean 16:9 (1600x900) HD product hero thumbnail (`output/thumbnail.png`)
 * using the real 3D CAD Phong render (`cube-render.png`) via headless Chromium.
 */
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from '@playwright/test';

const PREINSTALLED_CHROME = '/opt/ms-playwright/chromium-1248/chrome-linux64/chrome';
const executablePath = fs.existsSync(PREINSTALLED_CHROME) ? PREINSTALLED_CHROME : undefined;

const cubePngPath = process.argv[2];
const outThumbPath = process.argv[3];

if (!cubePngPath || !outThumbPath) {
  console.error('Usage: node capture-thumbnail.mjs <cube-render.png> <output-thumbnail.png>');
  process.exit(1);
}

const cubeDataUri = `data:image/png;base64,${fs.readFileSync(cubePngPath).toString('base64')}`;

// Deterministic mini 14-week heatmap pattern for subtle visual storytelling
const heatCells = [];
let seed = 802026;
for (let c = 0; c < 18; c++) {
  for (let r = 0; r < 5; r++) {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    const v = seed / 4294967296;
    const lvl = v < 0.22 ? 0 : v < 0.48 ? 1 : v < 0.72 ? 2 : v < 0.90 ? 3 : 4;
    heatCells.push(lvl);
  }
}

const html = `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1600px;
    height: 900px;
    overflow: hidden;
    font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'PingFang SC', 'Noto Sans SC', 'Segoe UI', sans-serif;
    background: radial-gradient(circle at 72% 46%, #faf8f2 0%, #edeae0 58%, #e2ddd0 100%);
    color: #191d23;
    position: relative;
  }
  .grid-bg {
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(25, 29, 35, 0.035) 1px, transparent 1px),
      linear-gradient(90deg, rgba(25, 29, 35, 0.035) 1px, transparent 1px);
    background-size: 40px 40px;
    pointer-events: none;
  }
  .wrap {
    position: relative;
    z-index: 2;
    width: 100%;
    height: 100%;
    display: grid;
    grid-template-columns: 1.02fr 0.98fr;
    align-items: center;
    padding: 64px 78px;
  }
  .left {
    display: flex;
    flex-direction: column;
    gap: 22px;
    padding-right: 24px;
  }
  .kicker {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    align-self: flex-start;
    padding: 8px 16px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.88);
    border: 1px solid #d5d0c3;
    font-size: 16px;
    font-weight: 700;
    letter-spacing: 0.04em;
    color: #49505b;
  }
  .kicker-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: #e68a2e;
  }
  h1 {
    font-size: 74px;
    font-weight: 850;
    line-height: 1.03;
    letter-spacing: -0.035em;
    color: #16191f;
  }
  .accent {
    color: #d97719;
  }
  .subtitle {
    font-size: 27px;
    font-weight: 600;
    color: #3d4450;
    line-height: 1.38;
  }
  .faces-strip {
    display: flex;
    gap: 10px;
    margin-top: 4px;
  }
  .face-chip {
    width: 68px;
    height: 54px;
    border-radius: 13px;
    background: #22262e;
    color: #f7f4ec;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    font-weight: 800;
    font-size: 22px;
    box-shadow: 0 6px 14px rgba(24, 28, 34, 0.14);
  }
  .face-chip.hi {
    background: #e68a2e;
    color: #fff;
  }
  .face-chip span {
    font-size: 10px;
    font-weight: 600;
    opacity: 0.75;
    margin-top: -2px;
  }
  .specs {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 4px;
  }
  .spec-pill {
    padding: 9px 15px;
    border-radius: 10px;
    background: rgba(255, 255, 255, 0.85);
    border: 1px solid #d4cfc2;
    font-size: 15px;
    font-weight: 700;
    color: #292f38;
  }
  .mini-heat-card {
    margin-top: 6px;
    background: rgba(255, 255, 255, 0.86);
    border: 1px solid #d6d1c5;
    border-radius: 16px;
    padding: 16px 20px;
    width: fit-content;
    box-shadow: 0 10px 26px rgba(22, 26, 32, 0.06);
  }
  .mini-heat-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 24px;
    margin-bottom: 10px;
    font-size: 13px;
    font-weight: 700;
    color: #555c68;
    letter-spacing: 0.03em;
  }
  .mini-heat-grid {
    display: grid;
    grid-template-columns: repeat(18, 16px);
    grid-template-rows: repeat(5, 16px);
    gap: 5px;
  }
  .hc { border-radius: 3.5px; }
  .l0 { background: #e6e3da; }
  .l1 { background: #fde2b8; }
  .l2 { background: #f8b862; }
  .l3 { background: #e68a2e; }
  .l4 { background: #b85c10; }

  .right {
    position: relative;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .desk-shadow {
    position: absolute;
    bottom: 92px;
    width: 470px;
    height: 76px;
    border-radius: 50%;
    background: radial-gradient(ellipse at center, rgba(22, 26, 32, 0.34) 0%, rgba(22, 26, 32, 0.12) 48%, rgba(22, 26, 32, 0) 75%);
    filter: blur(8px);
  }
  .cube-hero {
    position: relative;
    width: 690px;
    height: 690px;
    object-fit: contain;
    transform: translateY(-12px);
    filter: drop-shadow(0 28px 34px rgba(18, 22, 28, 0.22));
  }
  .callout {
    position: absolute;
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid #d5d0c3;
    border-radius: 12px;
    padding: 10px 14px;
    font-size: 14px;
    font-weight: 700;
    color: #1f242c;
    box-shadow: 0 8px 20px rgba(20, 24, 30, 0.08);
  }
  .callout small {
    display: block;
    font-size: 11.5px;
    font-weight: 600;
    color: #666e7a;
    margin-top: 2px;
  }
  .c1 { top: 68px; right: 16px; }
  .c2 { bottom: 112px; right: 10px; }
</style>
</head>
<body>
  <div class="grid-bg"></div>
  <div class="wrap">
    <div class="left">
      <div class="kicker">
        <span class="kicker-dot"></span>
        CREATIVE GUILD · MIT OPEN HARDWARE #80
      </div>
      <h1>StudyFocus <span class="accent">Flip</span></h1>
      <div class="subtitle">重力翻转六面体专注计时魔方<br/>6-Face Gravity-Flip Haptic Cube Timer</div>
      <div class="faces-strip">
        <div class="face-chip">5<span>MIN</span></div>
        <div class="face-chip">10<span>MIN</span></div>
        <div class="face-chip">15<span>MIN</span></div>
        <div class="face-chip hi">25<span>MIN</span></div>
        <div class="face-chip">45<span>MIN</span></div>
        <div class="face-chip">60<span>MIN</span></div>
      </div>
      <div class="specs">
        <span class="spec-pill">RP2040 + LIS3DH</span>
        <span class="spec-pill">DRV2605L LRA 静音震动</span>
        <span class="spec-pill">44×44mm KiCad PCB</span>
        <span class="spec-pill">56mm STL / GLB</span>
      </div>
      <div class="mini-heat-card">
        <div class="mini-heat-head">
          <span>200-SESSION FLASH FOCUS HEATMAP</span>
          <span style="color:#d97719;">400ms LOCK · AUTO 90°/180°/270°</span>
        </div>
        <div class="mini-heat-grid">
          ${heatCells.map((l) => `<div class="hc l${l}"></div>`).join('')}
        </div>
      </div>
    </div>
    <div class="right">
      <div class="desk-shadow"></div>
      <img class="cube-hero" src="${cubeDataUri}" alt="StudyFocus Flip 3D CAD Render" />
      <div class="callout c1">
        56 × 56 × 56 mm 倒角外壳
        <small>六面浮雕数字 · 1.28" 圆形 OLED</small>
      </div>
      <div class="callout c2">
        一翻即计时 · 倒扣即暂停
        <small>600mAh USB-C · 图书馆零打扰</small>
      </div>
    </div>
  </div>
</body>
</html>`;

const browser = await chromium.launch({
  headless: true,
  executablePath,
  args: ['--no-sandbox', '--disable-dev-shm-usage'],
});

try {
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
  await page.setContent(html, { waitUntil: 'load' });
  fs.mkdirSync(path.dirname(outThumbPath), { recursive: true });
  await page.screenshot({ path: outThumbPath, type: 'png' });
  console.log(`Captured HD 16:9 thumbnail: ${outThumbPath}`);
} finally {
  await browser.close();
}
