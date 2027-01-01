import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const playwright = require('/opt/dev-tools/node_modules/playwright');

const PHASE1_THUMB = '/workspace/refs/20261231-c557cde9/thumbnail.png';
const STUDIO_SHOT = '/workspace/jobs/20261231-1d7675cf/output/screenshots/studio-desktop-sync.png';
const OUT_THUMB = '/workspace/jobs/20261231-1d7675cf/output/thumbnail.png';

const p1DataUrl = `data:image/png;base64,${fs.readFileSync(PHASE1_THUMB).toString('base64')}`;
const studioDataUrl = `data:image/png;base64,${fs.readFileSync(STUDIO_SHOT).toString('base64')}`;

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
    background: radial-gradient(circle at 26% 35%, #192647 0%, #0d1324 55%, #070a12 100%);
    font-family: Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    color: #f8fafc;
    position: relative;
  }
  .glow-a {
    position: absolute;
    left: -120px; top: -80px; width: 700px; height: 700px;
    background: radial-gradient(circle, rgba(56,189,248,0.26), transparent 65%);
    filter: blur(20px);
  }
  .glow-b {
    position: absolute;
    right: -80px; bottom: -100px; width: 760px; height: 760px;
    background: radial-gradient(circle, rgba(244,114,182,0.24), transparent 65%);
    filter: blur(20px);
  }
  .wrap {
    position: relative;
    z-index: 2;
    width: 100%; height: 100%;
    padding: 46px 54px;
    display: grid;
    grid-template-columns: 1.02fr 1.15fr;
    gap: 34px;
    align-items: center;
  }
  .left {
    display: flex;
    flex-direction: column;
    gap: 20px;
  }
  .eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    font-size: 15px;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: #7dd3fc;
  }
  .eyebrow span {
    padding: 4px 12px;
    border-radius: 999px;
    background: rgba(56,189,248,0.14);
    border: 1px solid rgba(56,189,248,0.4);
  }
  h1 {
    font-size: 62px;
    line-height: 1.02;
    font-weight: 800;
    letter-spacing: -0.025em;
    background: linear-gradient(120deg, #ffffff 30%, #bae6fd 70%, #f5d0fe 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .sub {
    font-size: 21px;
    color: #cbd5e1;
    line-height: 1.4;
    max-width: 620px;
  }
  .hw-frame {
    position: relative;
    border-radius: 20px;
    overflow: hidden;
    border: 1px solid rgba(148,163,184,0.28);
    box-shadow: 0 28px 65px rgba(0,0,0,0.65);
    aspect-ratio: 4 / 2.65;
  }
  .hw-frame img {
    width: 100%; height: 100%;
    object-fit: cover;
    object-position: center 70%;
    display: block;
  }
  .hw-mask {
    position: absolute;
    left: 0; top: 0; width: 49%; height: 27%;
    background: linear-gradient(150deg, #1b223a 62%, rgba(27,34,58,0.92) 80%, rgba(27,34,58,0) 100%);
    pointer-events: none;
  }
  .right {
    display: flex;
    flex-direction: column;
    gap: 20px;
  }
  .studio-frame {
    position: relative;
    border-radius: 20px;
    overflow: hidden;
    border: 1.5px solid rgba(56,189,248,0.45);
    box-shadow: 0 32px 80px rgba(0,0,0,0.72), 0 0 42px rgba(56,189,248,0.18);
    background: #080b11;
  }
  .studio-frame img {
    width: 100%;
    display: block;
  }
  .specs {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 14px;
  }
  .spec-card {
    background: rgba(15,23,42,0.76);
    border: 1px solid rgba(148,163,184,0.22);
    border-radius: 14px;
    padding: 14px 16px;
  }
  .spec-card b {
    display: block;
    font-size: 19px;
    color: #fff;
    margin-bottom: 3px;
  }
  .spec-card span {
    font-size: 13px;
    color: #94a3b8;
  }
</style>
</head>
<body>
  <div class="glow-a"></div>
  <div class="glow-b"></div>
  <div class="wrap">
    <div class="left">
      <div class="eyebrow"><span>CREATIVE GUILD #82</span> MIT OPEN HARDWARE + SOFTWARE</div>
      <h1>BiasSync TV</h1>
      <p class="sub">Screen-Synced RGBIC Ambient Backlight · 74×44 mm KiCad PCB · ESP32-S3 RMT DMA · 60fps Adalight / DDP</p>
      <div class="hw-frame">
        <img src="${p1DataUrl}" alt="BiasSync TV 3D Enclosure & Light Bars" />
        <div class="hw-mask"></div>
      </div>
    </div>
    <div class="right">
      <div class="studio-frame">
        <img src="${studioDataUrl}" alt="BiasSync Studio Console" />
      </div>
      <div class="specs">
        <div class="spec-card"><b>300 LEDs · 2-Ch</b><span>74AHCT125 + RMT DMA</span></div>
        <div class="spec-card"><b>5V 5A Protected</b><span>PPTC + TVS + 1000µF</span></div>
        <div class="spec-card"><b>12 PC-Free Modes</b><span>6500K Bias + INMP441</span></div>
      </div>
    </div>
  </div>
</body>
</html>`;

async function main() {
  const browser = await playwright.chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
    await page.setContent(html, { waitUntil: 'load' });
    await page.waitForTimeout(200);
    await page.screenshot({ path: OUT_THUMB, type: 'png' });
    console.log('Generated clean 1600x900 hero thumbnail at', OUT_THUMB);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
