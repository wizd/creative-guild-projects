import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const playwright = (() => {
  try {
    return require('playwright');
  } catch {
    return require('/opt/dev-tools/node_modules/playwright');
  }
})();

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '..', '..', '..');
const GLB_PATH = path.join(REPO_ROOT, 'enclosure', 'lasertape-mini-assembly.glb');
const OUT_THUMB =
  process.env.OUT_THUMBNAIL ||
  path.resolve(REPO_ROOT, '..', '..', 'output', 'thumbnail.png');

/** Parse triangles & PBR base colors from our generated glTF 2.0 (.glb) for exact 3D rendering. */
function parseGlbMeshes(glbPath) {
  const buf = fs.readFileSync(glbPath);
  const jsonLen = buf.readUInt32LE(12);
  const gltf = JSON.parse(buf.subarray(20, 20 + jsonLen).toString('utf8'));
  const binOffset = 20 + jsonLen + 8;
  const bin = buf.subarray(binOffset);

  const meshes = [];
  for (const mesh of gltf.meshes) {
    const prim = mesh.primitives[0];
    const mat = gltf.materials[prim.material];
    const color = mat.pbrMetallicRoughness.baseColorFactor;
    const metallic = mat.pbrMetallicRoughness.metallicFactor ?? 0.1;

    const posAcc = gltf.accessors[prim.attributes.POSITION];
    const posBv = gltf.bufferViews[posAcc.bufferView];
    const normAcc = gltf.accessors[prim.attributes.NORMAL];
    const normBv = gltf.bufferViews[normAcc.bufferView];
    const idxAcc = gltf.accessors[prim.indices];
    const idxBv = gltf.bufferViews[idxAcc.bufferView];

    const positions = [];
    for (let i = 0; i < posAcc.count; i++) {
      const off = posBv.byteOffset + i * 12;
      positions.push([bin.readFloatLE(off), bin.readFloatLE(off + 4), bin.readFloatLE(off + 8)]);
    }
    const normals = [];
    for (let i = 0; i < normAcc.count; i++) {
      const off = normBv.byteOffset + i * 12;
      normals.push([bin.readFloatLE(off), bin.readFloatLE(off + 4), bin.readFloatLE(off + 8)]);
    }
    const indices = [];
    for (let i = 0; i < idxAcc.count; i++) {
      indices.push(bin.readUInt32LE(idxBv.byteOffset + i * 4));
    }

    const tris = [];
    for (let i = 0; i < indices.length; i += 3) {
      const a = indices[i];
      const b = indices[i + 1];
      const c = indices[i + 2];
      tris.push({
        p: [positions[a], positions[b], positions[c]],
        n: normals[a],
      });
    }
    meshes.push({ name: mesh.name, color, metallic, tris });
  }
  return meshes;
}

const meshes = parseGlbMeshes(GLB_PATH);

const html = `<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1600px;
    height: 900px;
    overflow: hidden;
    background: radial-gradient(circle at 28% 42%, #172540 0%, #0a101f 55%, #050811 100%);
    font-family: "Noto Sans CJK SC", "Liberation Sans", system-ui, sans-serif;
    color: #f8fafc;
    position: relative;
  }
  .bg-grid {
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(to right, rgba(148, 163, 184, 0.06) 1px, transparent 1px),
      linear-gradient(to bottom, rgba(148, 163, 184, 0.06) 1px, transparent 1px);
    background-size: 40px 40px;
  }
  .glow-red {
    position: absolute;
    left: 60px;
    top: 390px;
    width: 420px;
    height: 200px;
    background: radial-gradient(ellipse, rgba(239, 68, 68, 0.28) 0%, transparent 72%);
    filter: blur(18px);
  }
  .glow-blue {
    position: absolute;
    left: 260px;
    top: 220px;
    width: 580px;
    height: 460px;
    background: radial-gradient(ellipse, rgba(56, 189, 248, 0.16) 0%, transparent 70%);
    filter: blur(22px);
  }
  .layout {
    position: relative;
    z-index: 2;
    display: grid;
    grid-template-columns: 940px 660px;
    width: 1600px;
    height: 900px;
  }
  .stage {
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  #render3d {
    width: 940px;
    height: 900px;
    display: block;
  }
  .callout {
    position: absolute;
    background: rgba(11, 18, 34, 0.86);
    border: 1px solid rgba(148, 163, 184, 0.28);
    border-radius: 10px;
    padding: 8px 14px;
    font-size: 14px;
    color: #e2e8f0;
    backdrop-filter: blur(6px);
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.45);
  }
  .callout strong { color: #38bdf8; display: block; font-size: 12px; letter-spacing: 0.06em; text-transform: uppercase; }
  .c-laser { left: 44px; top: 530px; border-color: rgba(239, 68, 68, 0.5); }
  .c-laser strong { color: #f87171; }
  .c-datum { left: 320px; bottom: 72px; border-color: rgba(249, 115, 22, 0.48); }
  .c-datum strong { color: #fb923c; }
  .c-screen { left: 170px; top: 102px; }
  .c-lanyard { right: 48px; top: 175px; }

  .info {
    padding: 58px 56px 52px 16px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }
  .pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 7px 14px;
    border-radius: 999px;
    background: rgba(249, 115, 22, 0.14);
    border: 1px solid rgba(249, 115, 22, 0.45);
    color: #fdba74;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.08em;
    width: fit-content;
  }
  .dot {
    width: 8px; height: 8px; border-radius: 50%; background: #f97316;
    box-shadow: 0 0 10px #f97316;
  }
  h1 {
    margin-top: 18px;
    font-size: 62px;
    font-weight: 800;
    letter-spacing: -0.02em;
    line-height: 1.05;
    background: linear-gradient(135deg, #ffffff 10%, #bae6fd 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .sub {
    margin-top: 12px;
    font-size: 23px;
    font-weight: 600;
    color: #cbd5e1;
  }
  .sub-en {
    margin-top: 5px;
    font-size: 15px;
    color: #94a3b8;
    letter-spacing: 0.02em;
  }

  .sketch-card {
    margin-top: 26px;
    background: rgba(15, 23, 42, 0.86);
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 16px;
    padding: 18px 20px;
    box-shadow: 0 18px 42px rgba(0, 0, 0, 0.45);
  }
  .sketch-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
    font-size: 14px;
    color: #94a3b8;
  }
  .sketch-head strong { color: #f8fafc; font-size: 15px; }
  .lock-tag {
    padding: 3px 10px;
    border-radius: 999px;
    background: rgba(34, 197, 94, 0.16);
    border: 1px solid rgba(34, 197, 94, 0.45);
    color: #4ade80;
    font-size: 12px;
    font-weight: 700;
  }
  .sketch-body {
    display: grid;
    grid-template-columns: 1fr 148px;
    gap: 16px;
    align-items: center;
  }
  .bubble-mini {
    background: #09101f;
    border: 1px solid #263248;
    border-radius: 12px;
    padding: 14px 10px;
    text-align: center;
  }
  .dial {
    width: 82px; height: 82px; margin: 0 auto 10px;
    border-radius: 50%;
    border: 2px solid #334155;
    background: radial-gradient(circle, #1e293b 0%, #070b14 82%);
    position: relative;
  }
  .dial::before, .dial::after {
    content: ""; position: absolute; background: rgba(148,163,184,0.28);
  }
  .dial::before { left: 0; right: 0; top: 50%; height: 1px; }
  .dial::after { top: 0; bottom: 0; left: 50%; width: 1px; }
  .dial-ring {
    position: absolute; left: 50%; top: 50%; width: 26px; height: 26px;
    transform: translate(-50%, -50%);
    border-radius: 50%; border: 1.5px dashed #38bdf8;
  }
  .dial-dot {
    position: absolute; left: 50%; top: 50%; width: 16px; height: 16px;
    transform: translate(-50%, -50%);
    border-radius: 50%;
    background: radial-gradient(circle at 35% 35%, #bbf7d0, #22c55e);
    box-shadow: 0 0 12px #22c55e;
  }
  .dial-val {
    font-family: "Liberation Mono", monospace;
    font-size: 13px;
    color: #e2e8f0;
    font-weight: 700;
  }
  .dial-cap { font-size: 11px; color: #94a3b8; margin-top: 2px; }

  .specs {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin-top: 24px;
  }
  .spec-item {
    background: rgba(15, 23, 42, 0.72);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 12px;
    padding: 12px 15px;
  }
  .spec-item span { display: block; font-size: 12px; color: #94a3b8; }
  .spec-item strong { display: block; margin-top: 2px; font-size: 16px; color: #f8fafc; font-family: "Liberation Mono", "Noto Sans CJK SC", monospace; }
</style>
</head>
<body>
  <div class="bg-grid"></div>
  <div class="glow-red"></div>
  <div class="glow-blue"></div>

  <div class="layout">
    <div class="stage">
      <canvas id="render3d" width="940" height="900"></canvas>
      <div class="callout c-screen"><strong>1.14" ST7789V IPS</strong>竖屏实时读数 · 基准与电量指示</div>
      <div class="callout c-laser"><strong>Class 1 940nm ToF + &lt;1mW 650nm Aim</strong>VL53L4CX 1cm–6m 多目标测距</div>
      <div class="callout c-datum"><strong>88.0mm 精密垂直基准边</strong>直尺侧边 + 后端齐平自动补偿</div>
      <div class="callout c-lanyard"><strong>一体挂绳孔 + USB-C</strong>82×36mm KiCad 主板</div>
    </div>

    <div class="info">
      <div>
        <div class="pill"><span class="dot"></span>CREATIVE GUILD #78 · MIT OPEN HARDWARE</div>
        <h1>LaserTape Mini</h1>
        <div class="sub">口袋 ToF 激光测距仪 &amp; 双轴电子水平尺</div>
        <div class="sub-en">Pocket Time-of-Flight Laser Distance Meter &amp; 2D Floor Plan Sketcher</div>

        <div class="sketch-card">
          <div class="sketch-head">
            <strong>WebBLE / WebSerial 2D 户型草图</strong>
            <span class="lock-tag">LEVEL ±0.1° LOCKED</span>
          </div>
          <div class="sketch-body">
            <svg viewBox="0 0 360 220" width="360" height="220">
              <defs>
                <pattern id="g2" width="20" height="20" patternUnits="userSpaceOnUse">
                  <path d="M 20 0 L 0 0 0 20" fill="none" stroke="rgba(148,163,184,0.12)" stroke-width="1"/>
                </pattern>
              </defs>
              <rect width="360" height="220" rx="10" fill="#09101f" />
              <rect width="360" height="220" rx="10" fill="url(#g2)" />
              <polygon points="54,42 306,42 306,134 210,134 210,186 54,186" fill="rgba(56,189,248,0.14)" stroke="#38bdf8" stroke-width="3.5" stroke-linejoin="round" />
              <line x1="54" y1="24" x2="306" y2="24" stroke="#f97316" stroke-width="1.5" />
              <rect x="142" y="12" width="76" height="20" rx="4" fill="#0f172a" stroke="#334155" />
              <text x="180" y="26" text-anchor="middle" fill="#f8fafc" font-family="Liberation Mono, monospace" font-size="11" font-weight="700">5200 mm</text>
              <text x="150" y="108" text-anchor="middle" fill="#7dd3fc" font-size="22" font-weight="800">22.16 m²</text>
              <text x="150" y="128" text-anchor="middle" fill="#94a3b8" font-family="Liberation Mono, monospace" font-size="11">6 Walls · SVG / CSV</text>
              <text x="322" y="92" fill="#e2e8f0" font-family="Liberation Mono, monospace" font-size="10.5" transform="rotate(90 322 92)" text-anchor="middle">3400 mm</text>
              <text x="132" y="206" text-anchor="middle" fill="#e2e8f0" font-family="Liberation Mono, monospace" font-size="10.5">3200 mm</text>
              <text x="32" y="116" fill="#e2e8f0" font-family="Liberation Mono, monospace" font-size="10.5" transform="rotate(-90 32 116)" text-anchor="middle">4800 mm</text>
              <circle cx="54" cy="42" r="4" fill="#f97316" /><circle cx="306" cy="42" r="4" fill="#f97316" />
              <circle cx="306" cy="134" r="4" fill="#f97316" /><circle cx="210" cy="134" r="4" fill="#f97316" />
              <circle cx="210" cy="186" r="4" fill="#f97316" /><circle cx="54" cy="186" r="4" fill="#f97316" />
            </svg>
            <div class="bubble-mini">
              <div class="dial">
                <div class="dial-ring"></div>
                <div class="dial-dot"></div>
              </div>
              <div class="dial-val">P +0.1°</div>
              <div class="dial-val">R -0.1°</div>
              <div class="dial-cap">ICM-42688-P</div>
            </div>
          </div>
        </div>
      </div>

      <div class="specs">
        <div class="spec-item"><span>MCU &amp; Connectivity</span><strong>ESP32-C3 · BLE 5.0 / USB-C</strong></div>
        <div class="spec-item"><span>ToF Laser Ranging</span><strong>VL53L4CX · 10–6000 mm</strong></div>
        <div class="spec-item"><span>Hardware &amp; Enclosure</span><strong>82×36mm PCB · Watertight STL/GLB</strong></div>
        <div class="spec-item"><span>Estimated DIY BOM</span><strong>¥93.40 CNY · 100% MIT</strong></div>
      </div>
    </div>
  </div>

<script>
const MESHES = ${JSON.stringify(meshes)};
const canvas = document.getElementById('render3d');
const ctx = canvas.getContext('2d');

// 3D isometric-perspective camera showcasing front optical face, top 1.14" IPS screen, 3 orange buttons, ruler strip & lanyard hole
const yaw = -0.58;
const pitch = 0.56;
const roll = -0.16;

function rot3(p) {
  let [x, y, z] = p;
  // Yaw around Y
  const cy = Math.cos(yaw), sy = Math.sin(yaw);
  let x1 = x * cy + z * sy;
  let z1 = -x * sy + z * cy;
  let y1 = y;
  // Pitch around X
  const cp = Math.cos(pitch), sp = Math.sin(pitch);
  let y2 = y1 * cp - z1 * sp;
  let z2 = y1 * sp + z1 * cp;
  let x2 = x1;
  // Roll around Z
  const cr = Math.cos(roll), sr = Math.sin(roll);
  return [x2 * cr - y2 * sr, x2 * sr + y2 * cr, z2];
}

const camZ = 0.22;
const focal = 1860;
const cx = 500;
const cy = 470;

function project(p) {
  const r = rot3(p);
  const d = camZ - r[2];
  return [cx + (r[0] * focal) / d, cy - (r[1] * focal) / d, r[2]];
}

// Draw soft contact shadow under enclosure
ctx.save();
const shadowGrad = ctx.createRadialGradient(490, 565, 40, 490, 565, 340);
shadowGrad.addColorStop(0, 'rgba(0, 0, 0, 0.72)');
shadowGrad.addColorStop(0.65, 'rgba(0, 0, 0, 0.28)');
shadowGrad.addColorStop(1, 'rgba(0, 0, 0, 0)');
ctx.fillStyle = shadowGrad;
ctx.beginPath();
ctx.ellipse(490, 565, 340, 120, -0.12, 0, Math.PI * 2);
ctx.fill();
ctx.restore();

// Draw red aiming laser beam + subtle 940nm ToF cone emitting from front optical window (x = -0.044)
const beamOrigin = project([-0.044, -0.001, 0.002]);
const beamFar = project([-0.145, -0.001, 0.002]);
ctx.save();
// Wide IR ToF sensing cone (subtle cyan/violet pulse)
const coneGrad = ctx.createLinearGradient(beamOrigin[0], beamOrigin[1], beamFar[0], beamFar[1]);
coneGrad.addColorStop(0, 'rgba(239, 68, 68, 0.42)');
coneGrad.addColorStop(0.6, 'rgba(239, 68, 68, 0.14)');
coneGrad.addColorStop(1, 'rgba(239, 68, 68, 0)');
ctx.fillStyle = coneGrad;
ctx.beginPath();
ctx.moveTo(beamOrigin[0], beamOrigin[1] - 4);
ctx.lineTo(beamFar[0], beamFar[1] - 32);
ctx.lineTo(beamFar[0], beamFar[1] + 32);
ctx.lineTo(beamOrigin[0], beamOrigin[1] + 4);
ctx.closePath();
ctx.fill();

// Crisp 650nm red aiming beam core
ctx.strokeStyle = 'rgba(254, 202, 202, 0.95)';
ctx.lineWidth = 2.6;
ctx.shadowColor = '#ef4444';
ctx.shadowBlur = 16;
ctx.beginPath();
ctx.moveTo(beamOrigin[0], beamOrigin[1]);
ctx.lineTo(beamFar[0], beamFar[1]);
ctx.stroke();

// Target hit dot
ctx.fillStyle = '#fecaca';
ctx.beginPath();
ctx.arc(beamFar[0] + 35, beamFar[1] - 11, 5.5, 0, Math.PI * 2);
ctx.fill();
ctx.restore();

// Painter's algorithm render of exact GLB triangles with 3-point studio lighting
const light1 = [-0.45, 0.72, 0.52];
const light2 = [0.65, 0.35, -0.45];
const normVec = (v) => {
  const m = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0] / m, v[1] / m, v[2] / m];
};
const l1 = normVec(light1);
const l2 = normVec(light2);

const drawList = [];
for (const mesh of MESHES) {
  for (const t of mesh.tris) {
    const r0 = rot3(t.p[0]);
    const r1 = rot3(t.p[1]);
    const r2 = rot3(t.p[2]);
    // Compute screen-space normal for backface culling & shading
    const u = [r1[0] - r0[0], r1[1] - r0[1], r1[2] - r0[2]];
    const v = [r2[0] - r0[0], r2[1] - r0[1], r2[2] - r0[2]];
    const n = normVec([
      u[1] * v[2] - u[2] * v[1],
      u[2] * v[0] - u[0] * v[2],
      u[0] * v[1] - u[1] * v[0],
    ]);
    // View direction roughly (0, 0, 1)
    if (n[2] < -0.05) continue;

    const p0 = project(t.p[0]);
    const p1 = project(t.p[1]);
    const p2 = project(t.p[2]);
    // Slight deterministic layer bias so raised buttons, display glass & metal strip never z-fight housing cavity
    const layerBias =
      mesh.name === 'Buttons' ? 0.004 :
      mesh.name === 'DisplayGlass' ? 0.003 :
      mesh.name === 'VerticalDatumStrip' ? 0.0035 :
      mesh.name === 'OpticalWindow' ? 0.002 : 0;
    const avgZ = (r0[2] + r1[2] + r2[2]) / 3 + layerBias;

    const d1 = Math.max(0, n[0] * l1[0] + n[1] * l1[1] + n[2] * l1[2]);
    const d2 = Math.max(0, n[0] * l2[0] + n[1] * l2[1] + n[2] * l2[2]);
    const spec = Math.pow(Math.max(0, n[2] * 0.7 + d1 * 0.5), 14) * (0.18 + mesh.metallic * 0.55);
    const shade = 0.28 + d1 * 0.68 + d2 * 0.22;

    const rCol = Math.min(255, Math.round((mesh.color[0] * shade + spec) * 255));
    const gCol = Math.min(255, Math.round((mesh.color[1] * shade + spec) * 255));
    const bCol = Math.min(255, Math.round((mesh.color[2] * shade + spec) * 255));

    drawList.push({
      avgZ,
      pts: [p0, p1, p2],
      fill: \`rgb(\${rCol},\${gCol},\${bCol})\`,
      stroke: \`rgba(\${Math.min(255, rCol + 22)},\${Math.min(255, gCol + 22)},\${Math.min(255, bCol + 26)},0.22)\`,
    });
  }
}

drawList.sort((a, b) => a.avgZ - b.avgZ);
for (const item of drawList) {
  ctx.beginPath();
  ctx.moveTo(item.pts[0][0], item.pts[0][1]);
  ctx.lineTo(item.pts[1][0], item.pts[1][1]);
  ctx.lineTo(item.pts[2][0], item.pts[2][1]);
  ctx.closePath();
  ctx.fillStyle = item.fill;
  ctx.fill();
  ctx.strokeStyle = item.stroke;
  ctx.lineWidth = 0.6;
  ctx.stroke();
}

// Overlay crisp illuminated 1.14" IPS screen readout directly onto the projected DisplayGlass quad
const sTL = project([-0.0315, 0.00825, -0.009]);
const sTR = project([-0.002, 0.00825, -0.009]);
const sBR = project([-0.002, 0.00825, 0.009]);
const sBL = project([-0.0315, 0.00825, 0.009]);

// Compute affine transform mapping local screen space (0..240, 0..135) onto projected top screen quad
const ux = (sTR[0] - sTL[0]) / 240;
const uy = (sTR[1] - sTL[1]) / 240;
const vx = (sBL[0] - sTL[0]) / 135;
const vy = (sBL[1] - sTL[1]) / 135;

ctx.save();
ctx.setTransform(ux, uy, vx, vy, sTL[0], sTL[1]);
ctx.fillStyle = '#040914';
ctx.fillRect(0, 0, 240, 135);
ctx.strokeStyle = '#38bdf8';
ctx.lineWidth = 2;
ctx.strokeRect(3, 3, 234, 129);
ctx.fillStyle = '#fdba74';
ctx.font = 'bold 14px "Liberation Mono", monospace';
ctx.fillText('REAR +88mm', 12, 24);
ctx.fillStyle = '#4ade80';
ctx.fillText('0.0° LOCK', 148, 24);
ctx.fillStyle = '#ffffff';
ctx.font = 'bold 46px "Liberation Mono", monospace';
ctx.fillText('4.800m', 18, 86);
ctx.fillStyle = '#38bdf8';
ctx.font = 'bold 16px "Liberation Mono", monospace';
ctx.fillText('4800 mm · BLE 5.0', 18, 116);
ctx.restore();
</script>
</body>
</html>`;

fs.mkdirSync(path.dirname(OUT_THUMB), { recursive: true });
const browser = await playwright.chromium.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-dev-shm-usage'],
});
try {
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
  await page.setContent(html, { waitUntil: 'load' });
  await page.screenshot({ path: OUT_THUMB, type: 'png' });
  console.log(`Rendered 1600x900 16:9 product thumbnail to ${OUT_THUMB}`);
} finally {
  await browser.close();
}
