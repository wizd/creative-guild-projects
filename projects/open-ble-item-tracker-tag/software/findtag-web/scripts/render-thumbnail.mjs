/**
 * Renders a studio-grade 1600x900 (16:9) product hero thumbnail (output/thumbnail.png)
 * combining our real generated 3D GLB enclosure, real Ø34mm circular PCB SVG, and live
 * FindTag BLE concentric RSSI radar graphic using headless Chromium.
 */

import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire('/opt/dev-tools/package.json');
const { chromium } = require('playwright');

const BASE_URL = process.env.FINDTAG_URL || 'http://127.0.0.1:4173/';
const OUT_PATH = path.resolve(process.env.THUMBNAIL_OUT || '../../../../output/thumbnail.png');
fs.mkdirSync(path.dirname(OUT_PATH), { recursive: true });

const HERO_HTML = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1600px; height: 900px; overflow: hidden;
    font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", sans-serif;
    background: radial-gradient(circle at 72% 46%, #13364d 0%, #0a1626 52%, #050a12 100%);
    color: #f8fafc;
    position: relative;
  }
  .grid-bg {
    position: absolute; inset: 0;
    background-image:
      linear-gradient(rgba(56, 189, 248, 0.055) 1px, transparent 1px),
      linear-gradient(90deg, rgba(56, 189, 248, 0.055) 1px, transparent 1px);
    background-size: 48px 48px;
  }
  .wrap {
    position: relative; z-index: 2;
    width: 1600px; height: 900px;
    padding: 58px 72px;
    display: grid;
    grid-template-columns: 1.02fr 1fr;
    gap: 44px;
    align-items: center;
  }
  .badge-top {
    display: inline-flex; align-items: center; gap: 10px;
    padding: 8px 16px; border-radius: 999px;
    background: rgba(20, 184, 166, 0.14);
    border: 1px solid rgba(45, 212, 191, 0.45);
    color: #5eead4; font-weight: 700; font-size: 16px; letter-spacing: 0.03em;
    margin-bottom: 22px;
  }
  h1 {
    font-size: 74px; line-height: 1.03; font-weight: 800; letter-spacing: -0.03em;
    background: linear-gradient(135deg, #ffffff 20%, #7dd3fc 75%, #2dd4bf 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    margin-bottom: 14px;
  }
  .subtitle {
    font-size: 27px; color: #cbd5e1; font-weight: 600; margin-bottom: 28px;
    line-height: 1.35;
  }
  .chips {
    display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 34px;
  }
  .chip {
    padding: 10px 16px; border-radius: 12px;
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid rgba(148, 163, 184, 0.24);
    font-size: 17px; font-weight: 600; color: #e2e8f0;
  }
  .chip strong { color: #2dd4bf; }
  .pcb-card {
    background: rgba(12, 20, 34, 0.88);
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 20px; padding: 16px;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
  }
  .pcb-card img { width: 100%; display: block; border-radius: 12px; }
  .right-stage {
    position: relative;
    height: 760px;
    background: rgba(10, 18, 30, 0.72);
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 28px;
    padding: 28px;
    display: flex; flex-direction: column; justify-content: space-between;
    box-shadow: 0 28px 70px rgba(0, 0, 0, 0.55);
  }
  #hero-canvas {
    width: 100%; height: 550px; border-radius: 18px; display: block;
  }
  .stats-row {
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px;
  }
  .stat {
    background: rgba(15, 23, 42, 0.92);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 14px; padding: 14px 16px;
  }
  .stat-k { font-size: 13px; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.05em; }
  .stat-v { font-size: 20px; font-weight: 800; color: #f8fafc; margin-top: 4px; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .stat-v.teal { color: #2dd4bf; }
  .stat-v.orange { color: #fb923c; }
</style>
</head>
<body>
  <div class="grid-bg"></div>
  <div class="wrap">
    <div>
      <div class="badge-top">CREATIVE GUILD #65 · MIT OPEN-SOURCE HARDWARE &amp; SOFTWARE</div>
      <h1>FindTag BLE</h1>
      <div class="subtitle">开源超低功耗蓝牙防丢寻物标签<br/>Open-Source BLE Item Tracker &amp; Proximity Beacon</div>
      <div class="chips">
        <div class="chip"><strong>nRF52840</strong> BLE 5.3 + 2.4GHz IFA</div>
        <div class="chip"><strong>Ø34mm</strong> Ultra-Slim CR2032 PCB</div>
        <div class="chip"><strong>≥85dB</strong> 4kHz Boosted Piezo</div>
        <div class="chip"><strong>15-min</strong> Privacy MAC Rotation</div>
        <div class="chip"><strong>WebBluetooth</strong> Radar UI</div>
      </div>
      <div class="pcb-card">
        <img src="${BASE_URL}assets/pcb-preview.svg" alt="PCB Preview" />
      </div>
    </div>
    <div class="right-stage">
      <canvas id="hero-canvas" width="1360" height="1100"></canvas>
      <div class="stats-row">
        <div class="stat">
          <div class="stat-k">Proximity Radar</div>
          <div class="stat-v teal">1.35 m · -61.8 dBm</div>
        </div>
        <div class="stat">
          <div class="stat-k">Piezo Finder Alert</div>
          <div class="stat-v orange">≥85 dB @ 4.0 kHz</div>
        </div>
        <div class="stat">
          <div class="stat-k">CR2032 Battery Life</div>
          <div class="stat-v">~846 Days (2.0s)</div>
        </div>
      </div>
    </div>
  </div>
<script>
async function renderHero() {
  const canvas = document.getElementById('hero-canvas');
  const ctx = canvas.getContext('2d');
  const w = canvas.width, h = canvas.height;

  // Radar radial backdrop
  const bg = ctx.createRadialGradient(w * 0.5, h * 0.5, 20, w * 0.5, h * 0.5, w * 0.56);
  bg.addColorStop(0, '#103247');
  bg.addColorStop(0.62, '#091826');
  bg.addColorStop(1, '#060e18');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, w, h);

  // Concentric RSSI radar rings behind 3D model
  const cx = w * 0.5, cy = h * 0.51;
  [140, 260, 380, 500].forEach((r, idx) => {
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.strokeStyle = idx === 1 ? 'rgba(45, 212, 191, 0.45)' : 'rgba(56, 189, 248, 0.22)';
    ctx.lineWidth = idx === 1 ? 3 : 2;
    if (idx === 1) ctx.setLineDash([12, 8]); else ctx.setLineDash([]);
    ctx.stroke();
  });
  ctx.setLineDash([]);

  // Radar sweep glow
  for (let i = 0; i < 20; i++) {
    const a0 = -0.55 - (i + 1) * 0.04;
    const a1 = -0.55 - i * 0.04;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, 500, a0, a1);
    ctx.closePath();
    ctx.fillStyle = 'rgba(45, 212, 191,' + ((1 - i / 20) * 0.14) + ')';
    ctx.fill();
  }

  // Dual tag blips positioned cleanly outside the central 3D hero hardware
  const blips = [
    { x: cx + 325, y: cy - 315, col: '#2dd4bf', label: 'Keys · 1.35m (-62 dBm)' },
    { x: cx - 335, y: cy + 295, col: '#f59e0b', label: 'Backpack · 5.4m (-76 dBm)' },
  ];
  for (const b of blips) {
    ctx.beginPath(); ctx.arc(b.x, b.y, 26, 0, Math.PI * 2);
    ctx.strokeStyle = b.col; ctx.lineWidth = 3; ctx.stroke();
    ctx.beginPath(); ctx.arc(b.x, b.y, 12, 0, Math.PI * 2);
    ctx.fillStyle = b.col; ctx.fill();
    ctx.font = '700 22px ui-monospace, monospace';
    const tw = ctx.measureText(b.label).width;
    ctx.fillStyle = 'rgba(15, 23, 42, 0.9)';
    ctx.beginPath(); ctx.roundRect(b.x - tw/2 - 14, b.y + 34, tw + 28, 38, 10); ctx.fill();
    ctx.strokeStyle = b.col; ctx.lineWidth = 2; ctx.stroke();
    ctx.fillStyle = '#f8fafc'; ctx.textAlign = 'center';
    ctx.fillText(b.label, b.x, b.y + 60);
  }

  // Load real findtag-enclosure.glb and render hero 3D product center-stage
  const res = await fetch('${BASE_URL}models/findtag-enclosure.glb');
  const buf = await res.arrayBuffer();
  const dv = new DataView(buf);
  let off = 12, jsonDoc = null, binOff = 0;
  while (off < buf.byteLength) {
    const len = dv.getUint32(off, true);
    const typ = dv.getUint32(off + 4, true);
    if (typ === 0x4E4F534A) jsonDoc = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, off + 8, len)));
    else if (typ === 0x004E4942) binOff = off + 8;
    off += 8 + len;
  }

  const yaw = 0.58, pitch = 0.72;
  const cyaw = Math.cos(yaw), syaw = Math.sin(yaw);
  const cp = Math.cos(pitch), sp = Math.sin(pitch);
  const scale = 13800;
  const tris = [];
  const l1 = [0.42, 0.80, 0.44], l2 = [-0.62, 0.35, -0.45];

  for (const m of jsonDoc.meshes) {
    if (m.name === 'FindTag_PCB_34mm') continue;
    for (const prim of m.primitives) {
      const pAcc = jsonDoc.accessors[prim.attributes.POSITION];
      const pBv = jsonDoc.bufferViews[pAcc.bufferView];
      const pos = new Float32Array(buf, binOff + (pBv.byteOffset || 0), pAcc.count * 3);
      const iAcc = jsonDoc.accessors[prim.indices];
      const iBv = jsonDoc.bufferViews[iAcc.bufferView];
      const idx = new Uint32Array(buf, binOff + (iBv.byteOffset || 0), iAcc.count);
      const mat = jsonDoc.materials[prim.material];
      const [cr, cg, cb] = mat.pbrMetallicRoughness.baseColorFactor;

      for (let i = 0; i < idx.length; i += 3) {
        const tf = (k) => {
          const x = pos[k], y = pos[k+1], z = pos[k+2] + 0.003;
          const rx = x * cyaw + z * syaw;
          const rz = -x * syaw + z * cyaw;
          return [rx, y * cp - rz * sp, y * sp + rz * cp];
        };
        const p0 = tf(idx[i]*3), p1 = tf(idx[i+1]*3), p2 = tf(idx[i+2]*3);
        const ux = p1[0]-p0[0], uy = p1[1]-p0[1], uz = p1[2]-p0[2];
        const vx = p2[0]-p0[0], vy = p2[1]-p0[1], vz = p2[2]-p0[2];
        const nx = uy*vz - uz*vy, ny = uz*vx - ux*vz, nz = ux*vy - uy*vx;
        if (nz <= 0) continue;
        const nl = Math.hypot(nx, ny, nz) || 1;
        const nnx = nx/nl, nny = ny/nl, nnz = nz/nl;
        const d1 = Math.max(0, nnx*l1[0] + nny*l1[1] + nnz*l1[2]);
        const d2 = Math.max(0, nnx*l2[0] + nny*l2[1] + nnz*l2[2]);
        const spec = Math.pow(Math.max(0, nnz*0.8 + nny*0.5), 16) * 0.28;
        const sh = Math.min(1.16, 0.28 + d1*0.72 + d2*0.22 + spec);
        const zBias = m.name === 'FindTag_ButtonCap' ? 0.004 : 0;
        tris.push({
          z: (p0[2]+p1[2]+p2[2])/3 + zBias,
          x0: cx + p0[0]*scale, y0: cy - p0[1]*scale,
          x1: cx + p1[0]*scale, y1: cy - p1[1]*scale,
          x2: cx + p2[0]*scale, y2: cy - p2[1]*scale,
          fill: 'rgb(' + Math.min(255, Math.round(cr*255*sh)) + ',' + Math.min(255, Math.round(cg*255*sh)) + ',' + Math.min(255, Math.round(cb*255*sh)) + ')'
        });
      }
    }
  }

  // Soft studio drop shadow under 3D hardware
  const shGrad = ctx.createRadialGradient(cx, cy + 125, 20, cx, cy + 125, 260);
  shGrad.addColorStop(0, 'rgba(0,0,0,0.55)');
  shGrad.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = shGrad;
  ctx.beginPath(); ctx.ellipse(cx, cy + 125, 250, 95, 0, 0, Math.PI * 2); ctx.fill();

  tris.sort((a, b) => a.z - b.z);
  ctx.lineWidth = 0.9;
  ctx.lineJoin = 'round';
  for (const t of tris) {
    ctx.beginPath();
    ctx.moveTo(t.x0, t.y0); ctx.lineTo(t.x1, t.y1); ctx.lineTo(t.x2, t.y2);
    ctx.closePath(); ctx.fillStyle = t.fill; ctx.fill();
    ctx.strokeStyle = t.fill; ctx.stroke();
  }

  document.body.dataset.heroReady = 'true';
}
renderHero();
</script>
</body>
</html>`;

async function run() {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
    await page.goto(BASE_URL, { waitUntil: 'domcontentloaded' });
    await page.setContent(HERO_HTML, { waitUntil: 'networkidle' });
    await page.waitForSelector('body[data-hero-ready="true"]', { timeout: 10000 });
    await page.screenshot({ path: OUT_PATH, type: 'png' });
    console.log(JSON.stringify({ ok: true, thumbnail: OUT_PATH, bytes: fs.statSync(OUT_PATH).size }));
  } finally {
    await browser.close();
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
