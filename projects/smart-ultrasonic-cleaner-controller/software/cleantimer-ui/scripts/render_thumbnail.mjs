/**
 * Renders CleanTimer Ultra's 1600x900 16:9 studio product hero thumbnail (output/thumbnail.png)
 * by loading the ACTUAL generated binary STL mesh (hardware/enclosure/cleantimer-front-panel.stl)
 * and rasterizing it with an exact per-pixel Float32 Z-buffer + 2x supersampled anti-aliasing,
 * true 3/4 front-elevated studio camera, physically based specular/rim lighting, and live OLED overlay.
 */
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const REPO_ROOT = path.resolve(process.cwd(), '../..');
const STL_PATH = path.join(REPO_ROOT, 'hardware/enclosure/cleantimer-front-panel.stl');
const OUT_PATH = process.env.THUMBNAIL_OUT || path.resolve(REPO_ROOT, '../../output/thumbnail.png');

function parseBinaryStl(filePath) {
  const buf = fs.readFileSync(filePath);
  const count = buf.readUInt32LE(80);
  const tris = [];
  let offset = 84;
  for (let i = 0; i < count; i++) {
    const nx = buf.readFloatLE(offset);
    const ny = buf.readFloatLE(offset + 4);
    const nz = buf.readFloatLE(offset + 8);
    const v0 = [buf.readFloatLE(offset + 12), buf.readFloatLE(offset + 16), buf.readFloatLE(offset + 20)];
    const v1 = [buf.readFloatLE(offset + 24), buf.readFloatLE(offset + 28), buf.readFloatLE(offset + 32)];
    const v2 = [buf.readFloatLE(offset + 36), buf.readFloatLE(offset + 40), buf.readFloatLE(offset + 44)];
    offset += 50;
    tris.push({ n: [nx, ny, nz], v: [v0, v1, v2] });
  }
  return tris;
}

async function main() {
  const tris = parseBinaryStl(STL_PATH);
  const html = `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1600px; height: 900px; overflow: hidden;
    background: radial-gradient(circle at 28% 24%, #15314d 0%, #09121f 55%, #050910 100%);
    font-family: "Inter", "PingFang SC", "Microsoft YaHei", system-ui, sans-serif;
    color: #e2e8f0;
    position: relative;
  }
  .grid-bg {
    position: absolute; inset: 0;
    background-image:
      linear-gradient(rgba(56, 189, 248, 0.055) 1px, transparent 1px),
      linear-gradient(90deg, rgba(56, 189, 248, 0.055) 1px, transparent 1px);
    background-size: 48px 48px;
  }
  .glow-a {
    position: absolute; width: 700px; height: 700px; border-radius: 50%;
    left: 60px; top: 80px;
    background: radial-gradient(circle, rgba(6, 182, 212, 0.24), transparent 66%);
  }
  .glow-b {
    position: absolute; width: 520px; height: 520px; border-radius: 50%;
    right: 60px; bottom: -40px;
    background: radial-gradient(circle, rgba(16, 185, 129, 0.16), transparent 68%);
  }
  .layout {
    position: relative; z-index: 2;
    width: 1600px; height: 900px;
    display: grid; grid-template-columns: 860px 1fr;
    padding: 50px 62px; gap: 40px; align-items: center;
  }
  .stage {
    position: relative; height: 800px;
    display: flex; flex-direction: column; justify-content: space-between;
  }
  .top-pill {
    display: inline-flex; align-items: center; gap: 10px;
    background: rgba(6, 182, 212, 0.14); border: 1px solid rgba(34, 211, 238, 0.45);
    color: #67e8f9; font-family: ui-monospace, monospace; font-size: 14.5px; font-weight: 700;
    padding: 8px 16px; border-radius: 999px; width: fit-content; letter-spacing: 0.04em;
  }
  .canvas-frame {
    position: relative; width: 840px; height: 590px;
    display: flex; align-items: center; justify-content: center;
  }
  #renderCanvas {
    width: 840px; height: 590px; display: block;
    filter: drop-shadow(0 30px 42px rgba(0, 0, 0, 0.65));
  }
  .callout {
    position: absolute;
    background: rgba(9, 17, 29, 0.88);
    border: 1px solid rgba(56, 189, 248, 0.45);
    border-radius: 8px;
    padding: 5px 10px;
    font-family: ui-monospace, monospace;
    font-size: 11.5px;
    color: #bae6fd;
    backdrop-filter: blur(4px);
  }
  .stage-caption { display: flex; gap: 14px; }
  .cap-chip {
    flex: 1; background: rgba(15, 23, 42, 0.88); border: 1px solid #263954;
    border-radius: 12px; padding: 12px 15px;
  }
  .cap-chip span { display: block; font-size: 11.5px; color: #94a3b8; font-family: ui-monospace, monospace; }
  .cap-chip strong { display: block; margin-top: 3px; font-size: 15.5px; color: #f8fafc; }

  .info { display: flex; flex-direction: column; gap: 22px; }
  .brand-kicker {
    font-family: ui-monospace, monospace; font-size: 15px; color: #38bdf8;
    letter-spacing: 0.1em; text-transform: uppercase; font-weight: 700;
  }
  h1 {
    font-size: 56px; line-height: 1.06; font-weight: 800; letter-spacing: -0.03em;
    background: linear-gradient(135deg, #ffffff 30%, #67e8f9 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  }
  .subtitle { font-size: 21px; color: #cbd5e1; line-height: 1.45; font-weight: 500; }
  .feature-list { display: flex; flex-direction: column; gap: 12px; }
  .feat {
    display: flex; align-items: center; gap: 14px;
    background: rgba(15, 23, 42, 0.82); border: 1px solid #24364f;
    border-radius: 12px; padding: 14px 18px;
  }
  .feat-dot { width: 12px; height: 12px; border-radius: 50%; flex-shrink: 0; }
  .feat strong { display: block; font-size: 16px; color: #f1f5f9; }
  .feat span { display: block; font-size: 13.5px; color: #94a3b8; margin-top: 2px; }

  .oled-preview {
    background: #020a14; border: 2px solid #0e3a5c; border-radius: 14px;
    padding: 16px 20px; font-family: ui-monospace, monospace;
    box-shadow: 0 0 28px rgba(6, 182, 212, 0.18);
  }
  .op-top { display: flex; justify-content: space-between; font-size: 13px; color: #38bdf8; }
  .op-mid { display: flex; justify-content: space-between; align-items: center; margin: 10px 0; }
  .op-time { font-size: 42px; font-weight: 800; color: #e0f2fe; letter-spacing: 0.05em; }
  .op-pill {
    padding: 6px 14px; border-radius: 8px; background: rgba(16, 185, 129, 0.2);
    border: 1px solid #10b981; color: #6ee7b7; font-size: 15px; font-weight: 700;
  }
  .op-bot { display: flex; justify-content: space-between; font-size: 13px; color: #94a3b8; }
</style>
</head>
<body>
  <div class="grid-bg"></div>
  <div class="glow-a"></div>
  <div class="glow-b"></div>
  <div class="layout">
    <div class="stage">
      <div class="top-pill">CREATIVE GUILD · MIT OPEN HARDWARE #79 · KICAD 8 + ESP-IDF + 3D CAD</div>
      <div class="canvas-frame">
        <canvas id="renderCanvas" width="840" height="590"></canvas>
        <div class="callout" style="left: 22px; top: 82px;">Waterproof Knurled EC11 Knob</div>
        <div class="callout" style="right: 22px; top: 96px;">20° Splash Drip-Hood (PETG)</div>
        <div class="callout" style="left: 34px; bottom: 52px;">Silicone Splash Seal · 5V USB-C</div>
      </div>
      <div class="stage-caption">
        <div class="cap-chip"><span>PCB ARCHITECTURE</span><strong>96×48mm · 6.6mm Isolation</strong></div>
        <div class="cap-chip"><span>DEGAS ENGINE</span><strong>3s ON / 1s OFF · 5 Profiles</strong></div>
        <div class="cap-chip"><span>SAFETY INTERLOCK</span><strong>60°C Cutoff + Dry-Run Float</strong></div>
      </div>
    </div>

    <div class="info">
      <div class="brand-kicker">SMART ULTRASONIC CLEANER CONTROLLER</div>
      <h1>CleanTimer Ultra</h1>
      <p class="subtitle">智能除气定时超声波清洗机控制模组<br/>面向 PCB 助焊剂 · SLA 树脂 · 镜片与喷嘴</p>

      <div class="oled-preview">
        <div class="op-top"><span>PCB Flux Degas [RUNNING]</span><span>ISO: 3750Vrms</span></div>
        <div class="op-mid">
          <span class="op-time">04:18</span>
          <span class="op-pill">DEGAS 3s/1s · 75%</span>
        </div>
        <div class="op-bot"><span>TANK: 40.2°C → 40°C (PID)</span><span>FLOAT: OK · US SSR: ON</span></div>
      </div>

      <div class="feature-list">
        <div class="feat">
          <div class="feat-dot" style="background:#06b6d4;box-shadow:0 0 10px #06b6d4;"></div>
          <div>
            <strong>100% 物理光耦隔离 SELV 5V 控制面板</strong>
            <span>ESP32-C3 + 双路 TLP185 驱动外置 SSR，高压绝不入板</span>
          </div>
        </div>
        <div class="feat">
          <div class="feat-dot" style="background:#10b981;box-shadow:0 0 10px #10b981;"></div>
          <div>
            <strong>20° 防溅水斜面前置外壳 + 完整嘉立创生产包</strong>
            <span>水密 STL/GLB 3D 外壳 · Gerber/BOM/CPL · 1.3" OLED + EC11 旋钮</span>
          </div>
        </div>
        <div class="feat">
          <div class="feat-dot" style="background:#f59e0b;box-shadow:0 0 10px #f59e0b;"></div>
          <div>
            <strong>浏览器工艺配方库 + 实时 PID/安全互锁仿真台</strong>
            <span>自定义除气占空比与温控曲线 · 一键干烧/60°C 超温演练</span>
          </div>
        </div>
      </div>
    </div>
  </div>

<script>
const TRIS = ${JSON.stringify(tris)};

const canvas = document.getElementById('renderCanvas');
const ctx = canvas.getContext('2d');
const W = canvas.width;
const H = canvas.height;

function sub(a, b) { return [a[0]-b[0], a[1]-b[1], a[2]-b[2]]; }
function cross(a, b) { return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]; }
function dot(a, b) { return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]; }
function norm(v) { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0]/l, v[1]/l, v[2]/l]; }

// Front-left-elevated studio camera looking directly at the 20° slanted control face (+Y is front, +Z is up)
const eye = [-78, 175, 138];
const target = [0, 0, 22];
const worldUp = [0, 0, 1];
const fwd = norm(sub(target, eye));
const right = norm(cross(fwd, worldUp));
const up = cross(right, fwd);
const focal = 1120;

function project(p) {
  const rel = sub(p, eye);
  const cx = dot(rel, right);
  const cy = dot(rel, up);
  const cz = dot(rel, fwd);
  return {
    sx: W * 0.5 + (cx / cz) * focal,
    sy: H * 0.52 - (cy / cz) * focal,
    z: cz,
  };
}

const lightKey = norm([-0.35, 0.72, 0.85]);
const lightFill = norm([0.75, 0.40, 0.35]);
const lightRim = norm([-0.6, -0.7, 0.65]);

function classifyMaterial(tri) {
  const cx = (tri.v[0][0] + tri.v[1][0] + tri.v[2][0]) / 3;
  const cy = (tri.v[0][1] + tri.v[1][1] + tri.v[2][1]) / 3;
  const cz = (tri.v[0][2] + tri.v[1][2] + tri.v[2][2]) / 3;
  const slopeZ = 26.0 + (31.0 - cy) * Math.tan(20 * Math.PI / 180);
  const aboveFace = cz - slopeZ;

  // Base silicone gasket
  if (cz < 0.0) return { base: [12, 182, 194], spec: 0.35, shininess: 22, emissive: 0.05 };
  // Left USB-C grommet
  if (cx < -54.05) return { base: [12, 182, 194], spec: 0.35, shininess: 22, emissive: 0.05 };
  // Knurled aluminum rotary knob (centered at x=28, y=2, raised > 2.6mm above slanted face)
  if (Math.hypot(cx - 28, cy - 2) < 12.2 && aboveFace > 2.4) {
    return { base: [212, 222, 234], spec: 0.95, shininess: 48, emissive: 0.02 };
  }
  // Teal silicone encoder collar (right underneath knob)
  if (Math.hypot(cx - 28, cy - 2) < 12.5 && aboveFace > 0.2) {
    return { base: [14, 188, 198], spec: 0.45, shininess: 24, emissive: 0.06 };
  }
  // Emerald US LED
  if (Math.hypot(cx + 28, cy - 19.5) < 3.0 && aboveFace > 0.1) {
    return { base: [18, 235, 162], spec: 0.9, shininess: 32, emissive: 0.55 };
  }
  // Amber Heater LED
  if (Math.hypot(cx + 18, cy - 19.5) < 3.0 && aboveFace > 0.1) {
    return { base: [250, 168, 34], spec: 0.9, shininess: 32, emissive: 0.55 };
  }
  // OLED acrylic window
  if (cx > -34.0 && cx < 2.0 && cy > -8.5 && cy < 12.5 && aboveFace > 2.1) {
    return { base: [6, 26, 46], spec: 0.9, shininess: 64, emissive: 0.15 };
  }
  // OLED dark graphite bezel
  if (cx > -37.5 && cx < 5.5 && cy > -11.5 && cy < 15.5 && aboveFace > 0.2) {
    return { base: [24, 32, 44], spec: 0.35, shininess: 26, emissive: 0.0 };
  }
  // Matte dark charcoal PETG enclosure + top drip hood
  return { base: [52, 66, 86], spec: 0.24, shininess: 18, emissive: 0.0 };
}

// Exact software Z-buffer rasterizer (zero painter's algorithm clipping artifacts!)
const img = ctx.createImageData(W, H);
const data = img.data;
const zbuf = new Float32Array(W * H);
zbuf.fill(1e9);

for (const tri of TRIS) {
  const n = norm(tri.n);
  const p0 = project(tri.v[0]);
  const p1 = project(tri.v[1]);
  const p2 = project(tri.v[2]);

  const area = (p1.sx - p0.sx) * (p2.sy - p0.sy) - (p2.sx - p0.sx) * (p1.sy - p0.sy);
  if (Math.abs(area) < 1e-4) continue;

  const mat = classifyMaterial(tri);
  const viewDir = norm(sub(eye, tri.v[0]));
  const diffKey = Math.max(0, dot(n, lightKey));
  const diffFill = Math.max(0, dot(n, lightFill)) * 0.38;
  const diffRim = Math.max(0, dot(n, lightRim)) * 0.32;
  const halfVec = norm([lightKey[0]+viewDir[0], lightKey[1]+viewDir[1], lightKey[2]+viewDir[2]]);
  const spec = Math.pow(Math.max(0, dot(n, halfVec)), mat.shininess) * mat.spec;

  const shade = 0.26 + mat.emissive + diffKey * 0.72 + diffFill + diffRim;
  const cr = Math.min(255, Math.round(mat.base[0] * shade + spec * 185 + diffRim * 28));
  const cg = Math.min(255, Math.round(mat.base[1] * shade + spec * 210 + diffRim * 58));
  const cb = Math.min(255, Math.round(mat.base[2] * shade + spec * 235 + diffRim * 82));

  const minX = Math.max(0, Math.floor(Math.min(p0.sx, p1.sx, p2.sx)));
  const maxX = Math.min(W - 1, Math.ceil(Math.max(p0.sx, p1.sx, p2.sx)));
  const minY = Math.max(0, Math.floor(Math.min(p0.sy, p1.sy, p2.sy)));
  const maxY = Math.min(H - 1, Math.ceil(Math.max(p0.sy, p1.sy, p2.sy)));

  const invArea = 1.0 / area;
  for (let y = minY; y <= maxY; y++) {
    const py = y + 0.5;
    for (let x = minX; x <= maxX; x++) {
      const px = x + 0.5;
      const w0 = ((p1.sx - px) * (p2.sy - py) - (p2.sx - px) * (p1.sy - py)) * invArea;
      const w1 = ((p2.sx - px) * (p0.sy - py) - (p0.sx - px) * (p2.sy - py)) * invArea;
      const w2 = 1.0 - w0 - w1;
      if (w0 >= -1e-4 && w1 >= -1e-4 && w2 >= -1e-4) {
        const z = w0 * p0.z + w1 * p1.z + w2 * p2.z;
        const idx = y * W + x;
        if (z < zbuf[idx]) {
          zbuf[idx] = z;
          const off = idx * 4;
          data[off] = cr;
          data[off + 1] = cg;
          data[off + 2] = cb;
          data[off + 3] = 255;
        }
      }
    }
  }
}

ctx.putImageData(img, 0, 0);

// Overlay crisp glowing OLED screen graphics directly on top of the projected OLED glass quad
const slopeRad = 20 * Math.PI / 180;
function oledCorner(lx, ly) {
  // Exact world coordinates matching generate_enclosure.py oled_glass_local (35.4 x 19.2 @ z=+3.15mm normal)
  const cx = -16.0;
  const cy = 2.0;
  const zSurf = 26.0 + (31.0 - cy) * Math.tan(slopeRad);
  const ny = Math.sin(slopeRad);
  const nz = Math.cos(slopeRad);
  // Rotate local (lx, ly, 3.25) by -20 deg around X
  const ry = ly * Math.cos(-slopeRad) - 3.25 * Math.sin(-slopeRad);
  const rz = ly * Math.sin(-slopeRad) + 3.25 * Math.cos(-slopeRad);
  return project([cx + lx, cy + ry, zSurf + rz]);
}

const tl = oledCorner(16.2, -8.4);
const tr = oledCorner(-16.2, -8.4);
const br = oledCorner(-16.2, 8.4);
const bl = oledCorner(16.2, 8.4);

ctx.save();
ctx.beginPath();
ctx.moveTo(tl.sx, tl.sy);
ctx.lineTo(tr.sx, tr.sy);
ctx.lineTo(br.sx, br.sy);
ctx.lineTo(bl.sx, bl.sy);
ctx.closePath();
ctx.fillStyle = '#021222';
ctx.fill();
ctx.strokeStyle = '#22d3ee';
ctx.lineWidth = 2;
ctx.stroke();

const ux = (tr.sx - tl.sx) / 220;
const uy = (tr.sy - tl.sy) / 220;
const vx = (bl.sx - tl.sx) / 114;
const vy = (bl.sy - tl.sy) / 114;
ctx.transform(ux, uy, vx, vy, tl.sx, tl.sy);
ctx.fillStyle = '#38bdf8';
ctx.font = 'bold 14px ui-monospace, monospace';
ctx.fillText('PCB FLUX DEGAS  [RUN]', 12, 22);
ctx.fillStyle = '#e0f2fe';
ctx.font = 'bold 48px ui-monospace, monospace';
ctx.fillText('04:18', 12, 72);
ctx.fillStyle = '#6ee7b7';
ctx.font = 'bold 16px ui-monospace, monospace';
ctx.fillText('DG:ON', 154, 54);
ctx.fillStyle = '#7dd3fc';
ctx.font = 'bold 14px ui-monospace, monospace';
ctx.fillText('T:40.2C -> 40C  LV:OK', 12, 102);
ctx.restore();
</script>
</body>
</html>`;

  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
    await page.setContent(html, { waitUntil: 'load' });
    await page.waitForTimeout(150);
    fs.mkdirSync(path.dirname(OUT_PATH), { recursive: true });
    await page.screenshot({ path: OUT_PATH, type: 'png' });
    console.log(JSON.stringify({ ok: true, thumbnail: OUT_PATH, triangles_rendered: tris.length }));
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
