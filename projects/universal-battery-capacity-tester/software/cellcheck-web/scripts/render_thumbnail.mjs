import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';

const REPO_ROOT = path.resolve(import.meta.dirname, '../../..');
const GLB_PATH = path.join(REPO_ROOT, 'hardware/enclosure/cellcheck-pro-dock.glb');
const OUT_PATH = process.env.THUMBNAIL_OUT || path.resolve(REPO_ROOT, '../../output/thumbnail.png');

/** Parse binary glTF 2.0 (.glb) into world-space triangles + PBR colors */
function loadGlbMeshes(glbPath) {
  const buf = fs.readFileSync(glbPath);
  const magic = buf.readUInt32LE(0);
  if (magic !== 0x46546c67) throw new Error('Invalid GLB magic');
  const jsonLen = buf.readUInt32LE(12);
  const json = JSON.parse(buf.subarray(20, 20 + jsonLen).toString('utf8'));
  const binStart = 20 + jsonLen + 8;
  const bin = buf.subarray(binStart);

  const readAccessor = (accIdx) => {
    const acc = json.accessors[accIdx];
    const bv = json.bufferViews[acc.bufferView];
    const off = bv.byteOffset || 0;
    const count = acc.count;
    if (acc.type === 'VEC3' && acc.componentType === 5126) {
      const out = [];
      for (let i = 0; i < count; i++) {
        const p = off + i * 12;
        out.push([bin.readFloatLE(p), bin.readFloatLE(p + 4), bin.readFloatLE(p + 8)]);
      }
      return out;
    }
    if (acc.type === 'SCALAR' && acc.componentType === 5125) {
      const out = [];
      for (let i = 0; i < count; i++) {
        out.push(bin.readUInt32LE(off + i * 4));
      }
      return out;
    }
    return [];
  };

  const triangles = [];
  for (const mesh of json.meshes) {
    for (const prim of mesh.primitives) {
      const pos = readAccessor(prim.attributes.POSITION);
      const norm = readAccessor(prim.attributes.NORMAL);
      const idx = readAccessor(prim.indices);
      const mat = json.materials[prim.material]?.pbrMetallicRoughness || {};
      const color = mat.baseColorFactor || [0.5, 0.5, 0.5, 1];
      const metallic = mat.metallicFactor ?? 0.1;
      for (let i = 0; i < idx.length; i += 3) {
        const a = pos[idx[i]];
        const b = pos[idx[i + 1]];
        const c = pos[idx[i + 2]];
        const n = norm[idx[i]];
        triangles.push({ a, b, c, n, color, metallic, name: mesh.name });
      }
    }
  }
  return triangles;
}

async function main() {
  const triangles = loadGlbMeshes(GLB_PATH);
  fs.mkdirSync(path.dirname(OUT_PATH), { recursive: true });

  const html = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1600px; height: 900px; overflow: hidden;
    font-family: system-ui, -apple-system, 'Segoe UI', Roboto, 'PingFang SC', sans-serif;
    background: radial-gradient(circle at 28% 36%, #1e293b 0%, #0f172a 55%, #070b14 100%);
    color: #f8fafc;
    position: relative;
  }
  .grid-bg {
    position: absolute; inset: 0;
    background-image:
      linear-gradient(rgba(148,163,184,0.06) 1px, transparent 1px),
      linear-gradient(90deg, rgba(148,163,184,0.06) 1px, transparent 1px);
    background-size: 40px 40px;
  }
  .layout {
    position: relative; z-index: 2;
    width: 100%; height: 100%;
    display: grid;
    grid-template-columns: 920px 1fr;
    padding: 46px 54px;
    gap: 36px;
    align-items: center;
  }
  .left-stage { display: flex; flex-direction: column; gap: 18px; }
  .badge-row { display: flex; align-items: center; gap: 12px; }
  .pill {
    font-size: 13px; font-weight: 700; letter-spacing: 0.4px;
    padding: 6px 14px; border-radius: 999px;
    background: rgba(37, 99, 235, 0.22); border: 1px solid rgba(59, 130, 246, 0.55);
    color: #93c5fd;
  }
  .pill-teal {
    background: rgba(13, 148, 136, 0.22); border-color: rgba(20, 184, 166, 0.55);
    color: #5eead4;
  }
  .title { font-size: 56px; font-weight: 800; letter-spacing: -1.4px; line-height: 1.06; }
  .subtitle { font-size: 21px; color: #cbd5e1; font-weight: 500; }
  .canvas-card {
    position: relative;
    background: radial-gradient(ellipse at 50% 58%, rgba(37,99,235,0.20), rgba(15,23,42,0.72) 72%);
    border: 1px solid rgba(148,163,184,0.22);
    border-radius: 22px;
    height: 550px;
    overflow: hidden;
    box-shadow: 0 28px 64px rgba(0,0,0,0.45);
  }
  canvas { display: block; width: 100%; height: 100%; }
  .hw-caption {
    position: absolute; bottom: 16px; left: 20px; right: 20px;
    display: flex; justify-content: space-between; align-items: center;
    font-size: 13px; color: #94a3b8; font-weight: 600;
  }
  .right-panel { display: flex; flex-direction: column; gap: 18px; }
  .card {
    background: rgba(17, 24, 39, 0.88);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 18px;
    padding: 20px 22px;
    box-shadow: 0 20px 44px rgba(0,0,0,0.35);
  }
  .card-title {
    font-size: 15px; font-weight: 700; color: #e2e8f0; margin-bottom: 12px;
    display: flex; justify-content: space-between; align-items: center;
  }
  .card-title span { font-size: 12px; color: #94a3b8; font-weight: 600; }
  .slot-list { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .slot-mini {
    background: rgba(15, 23, 42, 0.9);
    border: 1px solid rgba(148,163,184,0.16);
    border-left: 4px solid var(--c);
    border-radius: 12px;
    padding: 11px 13px;
  }
  .sm-head { display: flex; justify-content: space-between; font-size: 12px; font-weight: 700; color: #cbd5e1; margin-bottom: 4px; }
  .sm-val { font-size: 20px; font-weight: 800; font-variant-numeric: tabular-nums; }
  .sm-sub { font-size: 12px; color: #94a3b8; margin-top: 2px; font-variant-numeric: tabular-nums; }
  .grade { padding: 1px 7px; border-radius: 99px; font-size: 11px; }
  .ga { background: rgba(12,163,12,0.2); color: #4ade80; }
  .gb { background: rgba(37,99,235,0.22); color: #93c5fd; }
  .gs { background: rgba(208,59,59,0.22); color: #f87171; }
  .specs-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
  .spec-box {
    background: rgba(30, 41, 59, 0.65);
    border: 1px solid rgba(148,163,184,0.15);
    border-radius: 12px; padding: 12px;
  }
  .spec-k { font-size: 11px; color: #94a3b8; }
  .spec-v { font-size: 16px; font-weight: 800; margin-top: 3px; color: #f1f5f9; }
</style>
</head>
<body>
  <div class="grid-bg"></div>
  <div class="layout">
    <div class="left-stage">
      <div class="badge-row">
        <span class="pill">CREATIVE GUILD · MIT OPEN HARDWARE</span>
        <span class="pill pill-teal">ESP32-C3 + ADS1115 16-BIT + WEBSERIAL</span>
      </div>
      <div class="title">CellCheck Pro</div>
      <div class="subtitle">4-Channel Smart AA / AAA / 18650 / 21700 Battery Capacity &amp; DC-IR Analyzer</div>
      <div class="canvas-card">
        <canvas id="render3d" width="1840" height="1100"></canvas>
        <div class="hw-caption">
          <span>3D Assembly (cellcheck-pro-dock.glb) · 15° Tilted Dock + 118×76mm KiCad PCB</span>
          <span>4× 0.1A–1.0A CC Loads · Reverse-Polarity &amp; NTC Protected</span>
        </div>
      </div>
    </div>

    <div class="right-panel">
      <div class="card">
        <div class="card-title">4-Channel Discharge Curves <span>Voltage (V) vs mAh</span></div>
        <svg viewBox="0 0 540 245" width="100%" height="245">
          <rect x="0" y="0" width="540" height="245" rx="10" fill="#0f172a" />
          <g stroke="rgba(148,163,184,0.14)" stroke-width="1">
            <line x1="46" y1="24" x2="508" y2="24" />
            <line x1="46" y1="68" x2="508" y2="68" />
            <line x1="46" y1="112" x2="508" y2="112" />
            <line x1="46" y1="156" x2="508" y2="156" />
            <line x1="46" y1="200" x2="508" y2="200" stroke="rgba(148,163,184,0.4)" />
          </g>
          <g fill="#94a3b8" font-size="11" font-family="system-ui">
            <text x="38" y="28" text-anchor="end">4.5V</text>
            <text x="38" y="72" text-anchor="end">3.5V</text>
            <text x="38" y="116" text-anchor="end">2.5V</text>
            <text x="38" y="160" text-anchor="end">1.5V</text>
            <text x="38" y="204" text-anchor="end">0.5V</text>
            <text x="46" y="224" text-anchor="middle">0</text>
            <text x="161" y="224" text-anchor="middle">750</text>
            <text x="277" y="224" text-anchor="middle">1500</text>
            <text x="392" y="224" text-anchor="middle">2250</text>
            <text x="500" y="224" text-anchor="end">2600 mAh</text>
          </g>
          <polyline fill="none" stroke="#2563EB" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"
            points="46,38 74,47 130,52 210,59 310,68 415,78 465,86 488,97" />
          <circle cx="488" cy="97" r="5" fill="#2563EB" stroke="#0f172a" stroke-width="2" />
          <text x="497" y="100" fill="#e2e8f0" font-size="11" font-weight="700">CH1</text>

          <polyline fill="none" stroke="#0D9488" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"
            points="46,72 68,78 135,80 215,82 275,85 294,112" />
          <circle cx="294" cy="112" r="5" fill="#0D9488" stroke="#0f172a" stroke-width="2" />
          <text x="303" y="115" fill="#e2e8f0" font-size="11" font-weight="700">CH3</text>

          <polyline fill="none" stroke="#D97706" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"
            points="46,161 72,168 150,170 230,173 292,176 315,183" />
          <circle cx="315" cy="183" r="5" fill="#D97706" stroke="#0f172a" stroke-width="2" />
          <text x="324" y="186" fill="#e2e8f0" font-size="11" font-weight="700">CH2</text>

          <polyline fill="none" stroke="#7C3AED" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"
            points="46,154 88,164 134,174 176,184" />
          <circle cx="176" cy="184" r="5" fill="#7C3AED" stroke="#0f172a" stroke-width="2" />
          <text x="185" y="187" fill="#e2e8f0" font-size="11" font-weight="700">CH4</text>
        </svg>
      </div>

      <div class="card">
        <div class="card-title">Live 4-Slot Diagnostics <span>Auto-Chem + 2-Step DC-IR</span></div>
        <div class="slot-list">
          <div class="slot-mini" style="--c:#2563EB">
            <div class="sm-head"><span>CH1 · 18650 Li-ion</span><span class="grade ga">✓ A</span></div>
            <div class="sm-val">2480 mAh</div>
            <div class="sm-sub">DC-IR 34.5 mΩ · 9.04 Wh</div>
          </div>
          <div class="slot-mini" style="--c:#D97706">
            <div class="sm-head"><span>CH2 · AA NiMH</span><span class="grade gb">● B</span></div>
            <div class="sm-val">1540 mAh</div>
            <div class="sm-sub">DC-IR 96.0 mΩ · 1.84 Wh</div>
          </div>
          <div class="slot-mini" style="--c:#0D9488">
            <div class="sm-head"><span>CH3 · LiFePO4</span><span class="grade ga">✓ A</span></div>
            <div class="sm-val">1415 mAh</div>
            <div class="sm-sub">DC-IR 47.0 mΩ · 4.52 Wh</div>
          </div>
          <div class="slot-mini" style="--c:#7C3AED">
            <div class="sm-head"><span>CH4 · AA Alkaline</span><span class="grade gs">✕ SCRAP</span></div>
            <div class="sm-val">740 mAh</div>
            <div class="sm-sub">DC-IR 372 mΩ · 0.89 Wh</div>
          </div>
        </div>
      </div>

      <div class="specs-grid">
        <div class="spec-box">
          <div class="spec-k">DIY BOM Cost</div>
          <div class="spec-v">¥90 / ~$12.5</div>
        </div>
        <div class="spec-box">
          <div class="spec-k">ADC Resolution</div>
          <div class="spec-v">16-bit 0.19mV</div>
        </div>
        <div class="spec-box">
          <div class="spec-k">CC Load Range</div>
          <div class="spec-v">4× 0.1–1.0A</div>
        </div>
      </div>
    </div>
  </div>

  <script>
    const TRIS = ${JSON.stringify(triangles)};
    const canvas = document.getElementById('render3d');
    const ctx = canvas.getContext('2d');
    const W = canvas.width, H = canvas.height;

    // Exact per-pixel Z-buffer rasterizer (2x supersampled 1840x1100 -> 920x550 display)
    const img = ctx.createImageData(W, H);
    const data = img.data;
    const zbuf = new Float32Array(W * H);
    zbuf.fill(-1e9);

    // Three-quarter elevated front-left camera looking directly at the tilted deck & 4 battery cells
    const yaw = -0.46;
    const pitch = 0.62;
    const cy = Math.cos(yaw), sy = Math.sin(yaw);
    const cp = Math.cos(pitch), sp = Math.sin(pitch);

    const cx = 0.0, cy0 = 0.028, cz = -0.044;

    function project(p) {
      const x0 = p[0] - cx, y0 = p[1] - cy0, z0 = p[2] - cz;
      const x1 = x0 * cy + z0 * sy;
      const z1 = -x0 * sy + z0 * cy;
      const y2 = y0 * cp - z1 * sp;
      const z2 = y0 * sp + z1 * cp;
      const dist = 0.36;
      const fov = 3350;
      const scale = fov / (dist - z2);
      return [W * 0.50 + x1 * scale, H * 0.49 - y2 * scale, z2];
    }

    function rotNormal(n) {
      const x1 = n[0] * cy + n[2] * sy;
      const z1 = -n[0] * sy + n[2] * cy;
      const y2 = n[1] * cp - z1 * sp;
      const z2 = n[1] * sp + z1 * cp;
      return [x1, y2, z2];
    }

    const keyL = [0.42, 0.78, 0.46];
    const fillL = [-0.62, 0.38, 0.68];
    const rimL = [0.12, 0.42, -0.90];

    function edgeFn(ax, ay, bx, by, px, py) {
      return (px - ax) * (by - ay) - (py - ay) * (bx - ax);
    }

    for (const t of TRIS) {
      const pa = project(t.a);
      const pb = project(t.b);
      const pc = project(t.c);
      const area = edgeFn(pa[0], pa[1], pb[0], pb[1], pc[0], pc[1]);
      if (Math.abs(area) < 1e-3) continue;

      // Studio 3-point lighting with Fresnel highlight
      let [nx, ny, nz] = rotNormal(t.n);
      if (nz < 0) { nx = -nx; ny = -ny; nz = -nz; }
      const dKey = Math.max(0, nx * keyL[0] + ny * keyL[1] + nz * keyL[2]);
      const dFill = Math.max(0, nx * fillL[0] + ny * fillL[1] + nz * fillL[2]);
      const dRim = Math.max(0, nx * rimL[0] + ny * rimL[1] + nz * rimL[2]);
      const specPow = t.metallic > 0.5 ? 20 : 8;
      const specMul = t.metallic > 0.5 ? 0.55 : 0.18;
      const spec = Math.pow(Math.max(0, nz * 0.55 + ny * 0.83), specPow) * specMul;
      const shade = 0.25 + dKey * 0.72 + dFill * 0.26 + dRim * 0.18;

      const rr = Math.min(255, Math.round((t.color[0] * shade + spec) * 255));
      const gg = Math.min(255, Math.round((t.color[1] * shade + spec) * 255));
      const bb = Math.min(255, Math.round((t.color[2] * shade + spec) * 255));

      const minX = Math.max(0, Math.floor(Math.min(pa[0], pb[0], pc[0])));
      const maxX = Math.min(W - 1, Math.ceil(Math.max(pa[0], pb[0], pc[0])));
      const minY = Math.max(0, Math.floor(Math.min(pa[1], pb[1], pc[1])));
      const maxY = Math.min(H - 1, Math.ceil(Math.max(pa[1], pb[1], pc[1])));
      const invArea = 1.0 / area;

      for (let y = minY; y <= maxY; y++) {
        const py = y + 0.5;
        const rowOff = y * W;
        for (let x = minX; x <= maxX; x++) {
          const px = x + 0.5;
          const w0 = edgeFn(pb[0], pb[1], pc[0], pc[1], px, py) * invArea;
          const w1 = edgeFn(pc[0], pc[1], pa[0], pa[1], px, py) * invArea;
          const w2 = 1.0 - w0 - w1;
          if (w0 >= -1e-4 && w1 >= -1e-4 && w2 >= -1e-4) {
            const z = w0 * pa[2] + w1 * pb[2] + w2 * pc[2];
            const idx = rowOff + x;
            if (z > zbuf[idx]) {
              zbuf[idx] = z;
              const p4 = idx * 4;
              data[p4] = rr;
              data[p4 + 1] = gg;
              data[p4 + 2] = bb;
              data[p4 + 3] = 255;
            }
          }
        }
      }
    }

    // Composite soft studio floor shadow underneath rasterized 3D model
    const offCanvas = document.createElement('canvas');
    offCanvas.width = W;
    offCanvas.height = H;
    offCanvas.getContext('2d').putImageData(img, 0, 0);

    ctx.save();
    ctx.translate(W * 0.50, H * 0.68);
    ctx.scale(1.0, 0.38);
    const grad = ctx.createRadialGradient(0, 0, 120, 0, 0, 680);
    grad.addColorStop(0, 'rgba(0,0,0,0.68)');
    grad.addColorStop(0.7, 'rgba(0,0,0,0.24)');
    grad.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(0, 0, 680, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    ctx.drawImage(offCanvas, 0, 0);

    // Subtle crisp OLED screen readout overlay mapped directly onto the OLED display plane
    const oledTop = project([0.0475, 0.0405, -0.0365]);
    ctx.save();
    ctx.translate(oledTop[0], oledTop[1]);
    ctx.rotate(-0.22);
    ctx.fillStyle = 'rgba(15, 23, 42, 0.85)';
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.65)';
    ctx.lineWidth = 2;
    ctx.fillRect(-94, -52, 188, 104);
    ctx.strokeRect(-94, -52, 188, 104);
    ctx.fillStyle = '#38bdf8';
    ctx.font = 'bold 18px monospace';
    ctx.fillText('CELLCHECK PRO', -80, -24);
    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 16px monospace';
    ctx.fillText('1:3.74V  34mΩ', -80, 0);
    ctx.fillText('2:1.22V  96mΩ', -80, 22);
    ctx.fillStyle = '#4ade80';
    ctx.fillText('4-CH OK [A/B]', -80, 42);
    ctx.restore();

    // Subtle callout annotations pointing to the 4 battery slots
    const tags = [
      { pos: [-0.046, 0.059, -0.042], txt: 'CH1 · 18650', col: '#60a5fa' },
      { pos: [-0.023, 0.056, -0.042], txt: 'CH2 · AA NiMH', col: '#fbbf24' },
      { pos: [0.000, 0.059, -0.042], txt: 'CH3 · LiFePO4', col: '#2dd4bf' },
      { pos: [0.023, 0.056, -0.042], txt: 'CH4 · AA Alk', col: '#c084fc' },
    ];
    for (let i = 0; i < tags.length; i++) {
      const tp = project(tags[i].pos);
      const lx = 260 + i * 275;
      const ly = 118;
      ctx.strokeStyle = tags[i].col;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(tp[0], tp[1] - 10);
      ctx.lineTo(lx, ly + 22);
      ctx.stroke();
      ctx.fillStyle = 'rgba(15, 23, 42, 0.88)';
      ctx.fillRect(lx - 92, ly - 16, 184, 38);
      ctx.strokeRect(lx - 92, ly - 16, 184, 38);
      ctx.fillStyle = '#f8fafc';
      ctx.font = 'bold 21px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(tags[i].txt, lx, ly + 10);
    }
  </script>
</body>
</html>`;

  const execPath = fs.existsSync('/usr/bin/chromium') ? '/usr/bin/chromium' : undefined;
  const browser = await chromium.launch({
    headless: true,
    executablePath: execPath,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
    await page.setContent(html, { waitUntil: 'load' });
    await page.waitForTimeout(250);
    await page.screenshot({ path: OUT_PATH, type: 'png' });
    console.log(JSON.stringify({ ok: true, thumbnail: OUT_PATH, glb_triangles_rendered: triangles.length }));
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
