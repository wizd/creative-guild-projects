#!/usr/bin/env node
/**
 * Renders a crisp 1600x900 (16:9) product hero thumbnail (output/thumbnail.png)
 * directly from the real watertight GLB geometry (enclosure/kvm_switch_2c_assembly.glb)
 * using headless Chromium + custom studio PBR lighting & 3D software-accelerated projection.
 *
 * 100% original Creative Guild open-source hardware artwork; zero third-party logos.
 */
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "../../..");
const glbPath = path.join(repoRoot, "enclosure", "kvm_switch_2c_assembly.glb");
const outThumb = process.env.KVM_THUMBNAIL_PATH
  || path.resolve(repoRoot, "../../output/thumbnail.png");

function parseGlbMeshes(filePath) {
  const buf = fs.readFileSync(filePath);
  const jlen = buf.readUInt32LE(12);
  const gltf = JSON.parse(buf.subarray(20, 20 + jlen).toString("utf-8"));
  const binStart = 20 + jlen + 8;
  const bin = buf.subarray(binStart);

  const tris = [];
  for (const mesh of gltf.meshes) {
    const prim = mesh.primitives[0];
    const mat = gltf.materials[prim.material];
    const pbr = mat.pbrMetallicRoughness || {};
    const baseColor = pbr.baseColorFactor || [0.5, 0.5, 0.5, 1];
    const metallic = pbr.metallicFactor ?? 0.5;
    const roughness = pbr.roughnessFactor ?? 0.4;
    const emissive = mat.emissiveFactor || [0, 0, 0];

    const posAcc = gltf.accessors[prim.attributes.POSITION];
    const nrmAcc = gltf.accessors[prim.attributes.NORMAL];
    const idxAcc = gltf.accessors[prim.indices];

    const posBv = gltf.bufferViews[posAcc.bufferView];
    const nrmBv = gltf.bufferViews[nrmAcc.bufferView];
    const idxBv = gltf.bufferViews[idxAcc.bufferView];

    const getVec3 = (bv, i) => [
      bin.readFloatLE(bv.byteOffset + i * 12),
      bin.readFloatLE(bv.byteOffset + i * 12 + 4),
      bin.readFloatLE(bv.byteOffset + i * 12 + 8),
    ];

    for (let t = 0; t < idxAcc.count; t += 3) {
      const i0 = bin.readUInt32LE(idxBv.byteOffset + t * 4);
      const i1 = bin.readUInt32LE(idxBv.byteOffset + (t + 1) * 4);
      const i2 = bin.readUInt32LE(idxBv.byteOffset + (t + 2) * 4);
      tris.push({
        name: mesh.name,
        v: [getVec3(posBv, i0), getVec3(posBv, i1), getVec3(posBv, i2)],
        n: getVec3(nrmBv, i0),
        color: baseColor,
        metallic,
        roughness,
        emissive,
      });
    }
  }
  return tris;
}

async function main() {
  const tris = parseGlbMeshes(glbPath);
  const html = `<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1600px;
    height: 900px;
    overflow: hidden;
    background: radial-gradient(ellipse at 68% 42%, #1e293b 0%, #0e131a 56%, #090c10 100%);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Noto Sans SC", sans-serif;
    color: #f1f5f9;
    position: relative;
  }
  .bg-grid {
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(148, 163, 184, 0.05) 1px, transparent 1px),
      linear-gradient(90deg, rgba(148, 163, 184, 0.05) 1px, transparent 1px);
    background-size: 48px 48px;
  }
  .glow-amber {
    position: absolute;
    right: 220px;
    top: 120px;
    width: 560px;
    height: 560px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(249, 115, 22, 0.22), transparent 65%);
    filter: blur(20px);
  }
  .glow-cyan {
    position: absolute;
    right: 520px;
    bottom: 60px;
    width: 480px;
    height: 480px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(34, 211, 238, 0.16), transparent 68%);
    filter: blur(20px);
  }
  canvas#render {
    position: absolute;
    right: 24px;
    top: 24px;
    width: 1020px;
    height: 852px;
  }
  .copy {
    position: absolute;
    left: 72px;
    top: 72px;
    width: 540px;
    z-index: 5;
  }
  .kicker {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 8px 16px;
    border-radius: 999px;
    background: rgba(249, 115, 22, 0.14);
    border: 1px solid rgba(249, 115, 22, 0.42);
    color: #fdba74;
    font-size: 15px;
    font-weight: 700;
    letter-spacing: 0.8px;
    margin-bottom: 24px;
  }
  h1 {
    font-size: 64px;
    line-height: 1.04;
    font-weight: 800;
    letter-spacing: -1px;
    margin-bottom: 16px;
  }
  h1 span {
    background: linear-gradient(120deg, #fb923c, #fbbf24);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .cn-title {
    font-size: 27px;
    font-weight: 700;
    color: #cbd5e1;
    margin-bottom: 16px;
  }
  .desc {
    font-size: 18px;
    line-height: 1.55;
    color: #94a3b8;
    margin-bottom: 34px;
  }
  .specs {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
    margin-bottom: 34px;
  }
  .spec-card {
    background: rgba(15, 23, 42, 0.72);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 14px;
    padding: 15px 18px;
  }
  .spec-k {
    font-size: 12px;
    color: #94a3b8;
    letter-spacing: 0.8px;
    text-transform: uppercase;
    margin-bottom: 5px;
  }
  .spec-v {
    font-size: 18px;
    font-weight: 700;
    color: #f8fafc;
  }
  .footer-badge {
    display: flex;
    align-items: center;
    gap: 14px;
    font-size: 15px;
    color: #94a3b8;
  }
  .mit-pill {
    padding: 6px 12px;
    border-radius: 8px;
    background: rgba(34, 211, 238, 0.14);
    border: 1px solid rgba(34, 211, 238, 0.35);
    color: #67e8f9;
    font-weight: 700;
    font-size: 13px;
  }
  .callout-tag {
    position: absolute;
    padding: 8px 14px;
    border-radius: 10px;
    background: rgba(15, 23, 42, 0.86);
    border: 1px solid rgba(148, 163, 184, 0.28);
    font-size: 14px;
    font-weight: 600;
    color: #e2e8f0;
    backdrop-filter: blur(8px);
    z-index: 6;
  }
  .callout-tag b { color: #38bdf8; }
  .callout-tag.orange b { color: #fb923c; }
</style>
</head>
<body>
  <div class="bg-grid"></div>
  <div class="glow-amber"></div>
  <div class="glow-cyan"></div>

  <div class="copy">
    <div class="kicker">CREATIVE GUILD · OPEN HARDWARE #69</div>
    <h1>KVM-Switch <span>2C</span></h1>
    <div class="cn-title">双主机 4 口桌面 USB-C/USB3 一键切换器</div>
    <p class="desc">
      4 层 90Ω 阻抗匹配主板 · RP2040 安全断电重枚举固件 · 0.91" OLED 实时别名显示 · 机械大按键 + 桌面线控 + WebSerial 伴侣工具
    </p>
    <div class="specs">
      <div class="spec-card">
        <div class="spec-k">HIGH-SPEED MUX + HUB</div>
        <div class="spec-v">TS3USB30E · HD3SS3212</div>
      </div>
      <div class="spec-card">
        <div class="spec-k">MCU &amp; DISPLAY</div>
        <div class="spec-v">RP2040 + 0.91" OLED</div>
      </div>
      <div class="spec-card">
        <div class="spec-k">PROTECTION &amp; POWER</div>
        <div class="spec-v">6× USBLC6 · 5V/3A Aux</div>
      </div>
      <div class="spec-card">
        <div class="spec-k">PCB &amp; ENCLOSURE</div>
        <div class="spec-v">102×64mm 4L · STL/GLB</div>
      </div>
    </div>
    <div class="footer-badge">
      <span class="mit-pill">MIT OPEN SOURCE</span>
      <span>KiCad 8/9 · Pico SDK · WebSerial + CLI</span>
    </div>
  </div>

  <canvas id="render" width="1020" height="852"></canvas>

  <div class="callout-tag" style="right: 545px; top: 155px;"><b>0.91" OLED</b> · Host A / MacBook 工作</div>
  <div class="callout-tag orange" style="right: 175px; top: 120px;"><b>机械大切换按键</b> · 300ms 安全重枚举</div>
  <div class="callout-tag" style="right: 110px; bottom: 108px;"><b>4× 下行外设口</b> · 3× USB-A 3.0 + 1× USB-C</div>

  <script>
    const TRIS = ${JSON.stringify(tris)};
    const canvas = document.getElementById("render");
    const ctx = canvas.getContext("2d");
    const W = canvas.width;
    const H = canvas.height;

    // 3/4 isometric studio camera showing top chamfered aluminum lid, orange button, OLED & front 4 USB ports
    const yaw = -0.58;   // rotate around Y
    const pitch = 0.56;  // look down from above
    const cy = Math.cos(yaw), sy = Math.sin(yaw);
    const cp = Math.cos(pitch), sp = Math.sin(pitch);

    function rotVec(v) {
      // Y-up glTF coordinates in meters (chassis ~0.108 x 0.024 x 0.070)
      const x1 = v[0] * cy + v[2] * sy;
      const z1 = -v[0] * sy + v[2] * cy;
      const y2 = v[1] * cp - z1 * sp;
      const z2 = v[1] * sp + z1 * cp;
      return [x1, y2, z2];
    }

    const camDist = 0.245;
    const focal = 1580;
    const centerX = W * 0.52;
    const centerY = H * 0.56;

    function project(p) {
      const z = camDist - p[2];
      const s = focal / z;
      return [centerX + p[0] * s, centerY - p[1] * s, z];
    }

    // Soft studio drop shadow beneath device
    ctx.save();
    const grad = ctx.createRadialGradient(centerX + 8, centerY + 130, 30, centerX + 8, centerY + 130, 340);
    grad.addColorStop(0, "rgba(0, 0, 0, 0.72)");
    grad.addColorStop(0.55, "rgba(0, 0, 0, 0.34)");
    grad.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.ellipse(centerX + 8, centerY + 130, 340, 125, -0.14, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();

    // Studio 3-point lights (normalized)
    function norm(v) {
      const l = Math.hypot(v[0], v[1], v[2]) || 1;
      return [v[0] / l, v[1] / l, v[2] / l];
    }
    const L1 = norm([-0.55, 0.78, 0.65]);  // warm key light
    const L2 = norm([0.75, 0.35, 0.45]);   // cool cyan fill
    const L3 = norm([0.1, 0.85, -0.65]);   // rim light
    const V = [0, 0, 1];

    const renderList = [];
    for (const tri of TRIS) {
      const rv = tri.v.map(rotVec);
      const rn = norm(rotVec(tri.n));
      // Backface culling in view space
      const e1 = [rv[1][0] - rv[0][0], rv[1][1] - rv[0][1], rv[1][2] - rv[0][2]];
      const e2 = [rv[2][0] - rv[0][0], rv[2][1] - rv[0][1], rv[2][2] - rv[0][2]];
      const fn = norm([
        e1[1] * e2[2] - e1[2] * e2[1],
        e1[2] * e2[0] - e1[0] * e2[2],
        e1[0] * e2[1] - e1[1] * e2[0],
      ]);
      const p2d = rv.map(project);
      // Screen-space signed area (CCW facing camera)
      const area = (p2d[1][0] - p2d[0][0]) * (p2d[2][1] - p2d[0][1]) - (p2d[1][1] - p2d[0][1]) * (p2d[2][0] - p2d[0][0]);
      if (area >= 0) continue;

      const avgZ = (p2d[0][2] + p2d[1][2] + p2d[2][2]) / 3;
      const d1 = Math.max(0, fn[0] * L1[0] + fn[1] * L1[1] + fn[2] * L1[2]);
      const d2 = Math.max(0, fn[0] * L2[0] + fn[1] * L2[1] + fn[2] * L2[2]);
      const d3 = Math.max(0, fn[0] * L3[0] + fn[1] * L3[1] + fn[2] * L3[2]);

      // Blinn-Phong specular for anodized aluminum sheen
      const h1 = norm([L1[0] + V[0], L1[1] + V[1], L1[2] + V[2]]);
      const specPow = 12 + (1 - tri.roughness) * 48;
      const spec = Math.pow(Math.max(0, fn[0] * h1[0] + fn[1] * h1[1] + fn[2] * h1[2]), specPow) * (0.35 + tri.metallic * 0.65);

      const c = tri.color;
      const em = tri.emissive;
      const ambient = 0.24;
      const r = Math.min(1, c[0] * (ambient + d1 * 0.92 + d2 * 0.28 + d3 * 0.25) + spec * 0.55 + em[0]);
      const g = Math.min(1, c[1] * (ambient + d1 * 0.90 + d2 * 0.36 + d3 * 0.28) + spec * 0.55 + em[1]);
      const b = Math.min(1, c[2] * (ambient + d1 * 0.86 + d2 * 0.45 + d3 * 0.32) + spec * 0.60 + em[2]);

      renderList.push({
        z: avgZ,
        p: p2d,
        name: tri.name,
        fill: \`rgb(\${Math.round(r * 255)},\${Math.round(g * 255)},\${Math.round(b * 255)})\`,
      });
    }

    // Painter's sort far to near
    renderList.sort((a, b) => b.z - a.z);

    for (const item of renderList) {
      ctx.beginPath();
      ctx.moveTo(item.p[0][0], item.p[0][1]);
      ctx.lineTo(item.p[1][0], item.p[1][1]);
      ctx.lineTo(item.p[2][0], item.p[2][1]);
      ctx.closePath();
      ctx.fillStyle = item.fill;
      ctx.fill();
      ctx.strokeStyle = item.fill;
      ctx.lineWidth = 0.45;
      ctx.stroke();
    }

    // Project crisp glowing OLED UI overlay onto the exact OLED_091_Display_Glass top surface
    // CAD coords: X [12.8..37.2], Y [28.8..39.2], Z = 21.7 -> glTF centered (cx=54, cy=35, cz=11) * 0.001
    function cadToScreen(x, y, z) {
      const g = [(x - 54) * 0.001, (z - 11) * 0.001, (y - 35) * 0.001];
      return project(rotVec(g));
    }
    const oTL = cadToScreen(13.0, 29.0, 21.75);
    const oTR = cadToScreen(37.0, 29.0, 21.75);
    const oBL = cadToScreen(13.0, 39.0, 21.75);

    ctx.save();
    const ux = (oTR[0] - oTL[0]) / 200;
    const uy = (oTR[1] - oTL[1]) / 200;
    const vx = (oBL[0] - oTL[0]) / 64;
    const vy = (oBL[1] - oTL[1]) / 64;
    ctx.setTransform(ux, uy, vx, vy, oTL[0], oTL[1]);
    ctx.fillStyle = "#04111b";
    ctx.fillRect(0, 0, 200, 64);
    ctx.fillStyle = "#fbbf24";
    ctx.fillRect(0, 22, 200, 2);
    ctx.font = "bold 16px monospace";
    ctx.fillText("HOST A  #42", 8, 17);
    ctx.fillStyle = "#38bdf8";
    ctx.font = "bold 18px sans-serif";
    ctx.fillText("MacBook 工作", 8, 45);
    ctx.fillStyle = "#7dd3fc";
    ctx.font = "11px monospace";
    ctx.fillText("USB3 4-PORT READY", 8, 60);
    ctx.restore();

    // Subtle crisp leader lines from callouts to actual 3D features
    function drawLeader(sx, sy, cadPt, color) {
      const ep = cadToScreen(cadPt[0], cadPt[1], cadPt[2]);
      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(sx, sy);
      ctx.lineTo(ep[0], ep[1]);
      ctx.stroke();
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(ep[0], ep[1], 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
    drawLeader(350, 170, [19, 28.6, 21.8], "rgba(56, 189, 248, 0.85)");
    drawLeader(680, 138, [60, 32, 24.6], "rgba(251, 146, 60, 0.90)");
    drawLeader(760, 745, [65, 69.5, 6.5], "rgba(56, 189, 248, 0.85)");
  </script>
</body>
</html>`;

  const browser = await chromium.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
    await page.setContent(html, { waitUntil: "load" });
    fs.mkdirSync(path.dirname(outThumb), { recursive: true });
    await page.screenshot({ path: outThumb, type: "png" });
    console.log(JSON.stringify({ ok: true, thumbnail: outThumb, trianglesRendered: tris.length }, null, 2));
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
