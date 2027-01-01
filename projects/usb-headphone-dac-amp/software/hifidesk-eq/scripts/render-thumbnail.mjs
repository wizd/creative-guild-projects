/**
 * Renders a crisp 1280x720 (16:9) studio product thumbnail (`output/thumbnail.png`)
 * by reading our real generated `hardware/enclosure/hifidesk-assembly.glb` 3D mesh
 * and rasterizing it with a pixel-accurate Z-buffer PBR renderer alongside
 * the real 10-band Harman 2018 RBJ frequency response curve in headless Chromium.
 */
import { readFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";
import { evaluateCompositeCurve } from "../dist/src/dsp/biquad.js";
import { HEADPHONE_PRESETS } from "../dist/src/dsp/presets.js";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const __dirname = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(__dirname, "..", "..", "..");
const glbPath = resolve(repoRoot, "hardware/enclosure/hifidesk-assembly.glb");
const outPath = resolve(process.env.THUMBNAIL_OUT || resolve(repoRoot, "../../output/thumbnail.png"));
mkdirSync(dirname(outPath), { recursive: true });

function parseGlbMeshes(filePath) {
  const buf = readFileSync(filePath);
  const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
  const jsonLen = dv.getUint32(12, true);
  const doc = JSON.parse(buf.subarray(20, 20 + jsonLen).toString("utf8"));
  const binStart = 20 + jsonLen + 8;

  const triangles = [];
  for (const mesh of doc.meshes) {
    if (mesh.name === "PCB_4Layer_MatteBlack") continue; // Internal PCB occluded inside closed chassis
    const prim = mesh.primitives[0];
    const mat = doc.materials[prim.material].pbrMetallicRoughness;
    const posAcc = doc.accessors[prim.attributes.POSITION];
    const normAcc = doc.accessors[prim.attributes.NORMAL];
    const posBv = doc.bufferViews[posAcc.bufferView];
    const normBv = doc.bufferViews[normAcc.bufferView];

    const pBase = binStart + posBv.byteOffset;
    const nBase = binStart + normBv.byteOffset;
    for (let i = 0; i < posAcc.count; i += 3) {
      const verts = [];
      let nx = 0, ny = 0, nz = 0;
      for (let k = 0; k < 3; k++) {
        const offP = pBase + (i + k) * 12;
        const offN = nBase + (i + k) * 12;
        verts.push([
          dv.getFloat32(offP, true),
          dv.getFloat32(offP + 4, true),
          dv.getFloat32(offP + 8, true),
        ]);
        nx += dv.getFloat32(offN, true);
        ny += dv.getFloat32(offN + 4, true);
        nz += dv.getFloat32(offN + 8, true);
      }
      const nm = Math.hypot(nx, ny, nz) || 1;
      triangles.push({
        name: mesh.name,
        v: verts,
        n: [nx / nm, ny / nm, nz / nm],
        rgba: mat.baseColorFactor,
        metallic: mat.metallicFactor,
        roughness: mat.roughnessFactor,
      });
    }
  }
  return triangles;
}

async function main() {
  const triangles = parseGlbMeshes(glbPath);
  const harman = HEADPHONE_PRESETS[0];
  // Plot relative shaping curve (0 dB ref) + exact headroom curve
  const shapingCurve = evaluateCompositeCurve(harman.bands, 0, 192000, 180);
  const sampleDots = [105, 220, 3000, 11500].map((f) => {
    let best = shapingCurve[0];
    for (const p of shapingCurve) {
      if (Math.abs(p.freqHz - f) < Math.abs(best.freqHz - f)) best = p;
    }
    return best;
  });

  const html = `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1280px;
    height: 720px;
    overflow: hidden;
    background: radial-gradient(circle at 28% 46%, #1d273b 0%, #10141e 56%, #080a0f 100%);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: #f0efec;
    position: relative;
  }
  .grid-bg {
    position: absolute; inset: 0;
    background-image:
      linear-gradient(rgba(57,135,229,0.055) 1px, transparent 1px),
      linear-gradient(90deg, rgba(57,135,229,0.055) 1px, transparent 1px);
    background-size: 40px 40px;
  }
  .layout {
    position: relative; z-index: 2;
    width: 100%; height: 100%;
    padding: 42px 50px;
    display: grid;
    grid-template-columns: 1.18fr 0.82fr;
    gap: 32px;
    align-items: center;
  }
  .left-stage {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    height: 100%;
  }
  .eyebrow {
    display: inline-flex; align-items: center; gap: 10px;
    font-size: 13.5px; font-weight: 700; letter-spacing: 0.08em;
    text-transform: uppercase; color: #86b6ef;
  }
  .pill {
    padding: 3px 10px; border-radius: 999px;
    background: rgba(57,135,229,0.18);
    border: 1px solid rgba(57,135,229,0.45);
    color: #cde2fb; font-size: 11.5px;
  }
  h1 {
    font-size: 48px; line-height: 1.06; font-weight: 800; letter-spacing: -0.02em;
    margin-top: 10px;
  }
  .lead {
    margin-top: 9px; font-size: 17.5px; color: #b5bfd4; max-width: 630px;
  }
  .canvas-frame {
    position: relative;
    width: 100%;
    height: 375px;
    display: grid;
    place-items: center;
  }
  #mesh-canvas {
    width: 680px;
    height: 375px;
  }
  .specs-row {
    display: flex; gap: 10px; flex-wrap: wrap;
  }
  .spec-chip {
    background: rgba(20,23,31,0.9);
    border: 1px solid #2c364c;
    border-radius: 9px;
    padding: 8px 13px;
    font-size: 13px;
    font-weight: 600;
    color: #e6ebf6;
  }
  .spec-chip span { color: #86b6ef; margin-right: 6px; }
  .right-card {
    background: rgba(20, 23, 31, 0.94);
    border: 1px solid #303b52;
    border-radius: 18px;
    padding: 24px 24px 20px;
    box-shadow: 0 24px 64px rgba(0,0,0,0.6);
  }
  .card-title {
    display: flex; justify-content: space-between; align-items: center;
    margin-bottom: 14px;
  }
  .card-title h2 { font-size: 18px; font-weight: 700; }
  .sr-badge {
    display: inline-flex; align-items: center; gap: 7px;
    padding: 5px 10px; border-radius: 999px;
    background: #1a2130; border: 1px solid #35415c;
    font-size: 12px; font-weight: 700; color: #f0efec;
  }
  .sr-dot { width: 8px; height: 8px; border-radius: 50%; background: #c98500; box-shadow: 0 0 8px #c98500; }
  .mini-metrics {
    margin-top: 16px;
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 10px;
  }
  .metric {
    background: #10131a; border: 1px solid #242b3c; border-radius: 10px;
    padding: 10px 12px;
  }
  .metric .k { font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: #828da6; }
  .metric .v { font-size: 16px; font-weight: 700; margin-top: 3px; color: #f0efec; }
  .footer-tag {
    margin-top: 14px; display: flex; justify-content: space-between;
    font-size: 12px; color: #7f8aa3;
  }
</style>
</head>
<body>
  <div class="grid-bg"></div>
  <div class="layout">
    <div class="left-stage">
      <div>
        <div class="eyebrow">
          <span>Creative Guild Open Hardware #71</span>
          <span class="pill">MIT License</span>
        </div>
        <h1>HiFiDesk DAC</h1>
        <p class="lead">32-Bit / 384 kHz USB-C Audiophile Headphone DAC &amp; Pre-Amp · 4-Layer Partitioned PCB + 10-Band Biquad PEQ</p>
      </div>
      <div class="canvas-frame">
        <canvas id="mesh-canvas" width="1360" height="750"></canvas>
      </div>
      <div class="specs-row">
        <div class="spec-chip"><span>DAC</span>PCM5102A · 112 dB SNR</div>
        <div class="spec-chip"><span>AMP</span>OPA1656 + 2×BUF634 (±5V)</div>
        <div class="spec-chip"><span>DRIVE</span>16Ω – 300Ω · G6K-2F Anti-Pop</div>
        <div class="spec-chip"><span>PCB</span>92×68mm · 4L Split-GND</div>
      </div>
    </div>

    <div class="right-card">
      <div class="card-title">
        <h2>10-Band Hardware PEQ Studio</h2>
        <div class="sr-badge"><span class="sr-dot"></span>384 kHz · BS2B ON</div>
      </div>
      <svg id="eq-mini" viewBox="0 0 420 250" width="100%" height="250"></svg>
      <div class="mini-metrics">
        <div class="metric"><div class="k">Target Curve</div><div class="v">Harman 2018</div></div>
        <div class="metric"><div class="k">Auto Headroom</div><div class="v">-5.5 dB Preamp</div></div>
        <div class="metric"><div class="k">Outputs</div><div class="v">6.35 / 3.5 / RCA</div></div>
        <div class="metric"><div class="k">Open Deliverables</div><div class="v">KiCad · STL/GLB · C++</div></div>
      </div>
      <div class="footer-tag">
        <span>slug: usb-headphone-dac-amp</span>
        <span>guild.vcorp.ai</span>
      </div>
    </div>
  </div>

<script>
const TRIS = ${JSON.stringify(triangles)};
const CURVE = ${JSON.stringify(shapingCurve)};
const DOTS = ${JSON.stringify(sampleDots)};

// 1. Pixel-accurate Z-buffer PBR rasterizer reading our real GLB 3D mesh
(function render3DZBuffer() {
  const canvas = document.getElementById("mesh-canvas");
  const ctx = canvas.getContext("2d");
  const W = canvas.width, H = canvas.height;

  // Soft studio spotlight floor shadow underneath the angled DAC chassis
  const grad = ctx.createRadialGradient(W*0.50, H*0.76, 30, W*0.50, H*0.76, 510);
  grad.addColorStop(0, "rgba(57, 135, 229, 0.28)");
  grad.addColorStop(0.45, "rgba(4, 6, 12, 0.58)");
  grad.addColorStop(1, "rgba(0, 0, 0, 0)");
  ctx.fillStyle = grad;
  ctx.beginPath();
  ctx.ellipse(W*0.50, H*0.76, 480, 115, 0, 0, Math.PI * 2);
  ctx.fill();

  const img = ctx.getImageData(0, 0, W, H);
  const data = img.data;
  const zbuf = new Float32Array(W * H);
  zbuf.fill(-1e9);

  // Hero 3/4 view: front faceplate (+Z after 180° Y-flip, and X un-mirrored so 6.35mm is left & knurled knob is right!)
  const yaw = -0.44;
  const pitch = 0.34;
  const cy = Math.cos(yaw), sy = Math.sin(yaw);
  const cp = Math.cos(pitch), sp = Math.sin(pitch);

  function camTransform(p) {
    // glTF front is -Z -> map to +Z; preserve left-to-right ergonomics (6.35mm left, knob right)
    const bx = p[0];
    const by = p[1];
    const bz = -p[2];
    const x1 = bx * cy + bz * sy;
    const z1 = -bx * sy + bz * cy;
    const y2 = by * cp - z1 * sp;
    const z2 = by * sp + z1 * cp;
    return [x1, y2, z2];
  }

  const camDist = 0.235;
  const focal = 1920;

  const norm = (v) => { const m = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0]/m, v[1]/m, v[2]/m]; };
  const lk = norm([0.48, 0.76, 0.62]);
  const lr = norm([-0.72, 0.38, -0.45]);
  const lf = norm([0.0, 0.25, 0.96]); // soft front fill light for faceplate & knurling

  for (const t of TRIS) {
    // Transform vertices into view space
    const v0 = camTransform(t.v[0]);
    const v1 = camTransform(t.v[1]);
    const v2 = camTransform(t.v[2]);

    // Compute exact view-space geometric normal (flip sign because mirroring Z inverted handedness)
    const e1 = [v1[0]-v0[0], v1[1]-v0[1], v1[2]-v0[2]];
    const e2 = [v2[0]-v0[0], v2[1]-v0[1], v2[2]-v0[2]];
    const rawN = [
      -(e1[1]*e2[2] - e1[2]*e2[1]),
      -(e1[2]*e2[0] - e1[0]*e2[2]),
      -(e1[0]*e2[1] - e1[1]*e2[0]),
    ];
    const nm = Math.hypot(rawN[0], rawN[1], rawN[2]);
    if (nm < 1e-12) continue;
    const rn = [rawN[0]/nm, rawN[1]/nm, rawN[2]/nm];

    // Perspective projection
    const proj = (p) => {
      const z = camDist - p[2];
      const s = focal / z;
      return [W * 0.49 + p[0] * s, H * 0.54 - p[1] * s, p[2]];
    };
    const p0 = proj(v0), p1 = proj(v1), p2 = proj(v2);

    // Compute PBR-inspired studio lighting color
    const absN = rn[2] >= 0 ? rn : [-rn[0], -rn[1], -rn[2]];
    const ndl = Math.max(0, absN[0]*lk[0] + absN[1]*lk[1] + absN[2]*lk[2]);
    const ndr = Math.max(0, absN[0]*lr[0] + absN[1]*lr[1] + absN[2]*lr[2]);
    const ndf = Math.max(0, absN[0]*lf[0] + absN[1]*lf[1] + absN[2]*lf[2]);

    const h = norm([lk[0], lk[1], lk[2] + 1]);
    const ndh = Math.max(0, absN[0]*h[0] + absN[1]*h[1] + absN[2]*h[2]);
    const shininess = 10 + (1 - t.roughness) * 64;
    const spec = Math.pow(ndh, shininess) * (0.25 + 0.72 * t.metallic);

    const base = t.rgba;
    const isLed = t.name === "SampleRate_LEDs";
    const lit = isLed ? 1.5 : (0.22 + 0.78 * ndl + 0.25 * ndf + 0.26 * ndr);
    const rr = Math.min(255, Math.round((base[0] * lit + spec * (0.45 + 0.55 * base[0])) * 255));
    const gg = Math.min(255, Math.round((base[1] * lit + spec * (0.45 + 0.55 * base[1])) * 255));
    const bb = Math.min(255, Math.round((base[2] * lit + spec * (0.45 + 0.55 * base[2]) + 0.05 * ndr) * 255));

    // Rasterize triangle into Z-buffer
    const minX = Math.max(0, Math.floor(Math.min(p0[0], p1[0], p2[0])));
    const maxX = Math.min(W - 1, Math.ceil(Math.max(p0[0], p1[0], p2[0])));
    const minY = Math.max(0, Math.floor(Math.min(p0[1], p1[1], p2[1])));
    const maxY = Math.min(H - 1, Math.ceil(Math.max(p0[1], p1[1], p2[1])));

    const area = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0]);
    if (Math.abs(area) < 0.05) continue;
    const invA = 1 / area;

    for (let y = minY; y <= maxY; y++) {
      const py = y + 0.5;
      for (let x = minX; x <= maxX; x++) {
        const px = x + 0.5;
        const w0 = ((p1[0] - px) * (p2[1] - py) - (p1[1] - py) * (p2[0] - px)) * invA;
        const w1 = ((p2[0] - px) * (p0[1] - py) - (p2[1] - py) * (p0[0] - px)) * invA;
        const w2 = 1 - w0 - w1;
        if (w0 >= -1e-4 && w1 >= -1e-4 && w2 >= -1e-4) {
          const z = w0 * p0[2] + w1 * p1[2] + w2 * p2[2];
          const idx = y * W + x;
          if (z > zbuf[idx]) {
            zbuf[idx] = z;
            const o = idx * 4;
            data[o] = rr;
            data[o + 1] = gg;
            data[o + 2] = bb;
            data[o + 3] = 255;
          }
        }
      }
    }
  }

  ctx.putImageData(img, 0, 0);
})();

// 2. Render exact Harman 2018 logarithmic PEQ curve SVG
(function renderCurve() {
  const svg = document.getElementById("eq-mini");
  const ns = "http://www.w3.org/2000/svg";
  const el = (tag, attrs) => {
    const n = document.createElementNS(ns, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
    return n;
  };
  const px = 38, py = 14, pw = 368, ph = 204;
  const logMin = Math.log10(20), logMax = Math.log10(20000);
  const fx = (f) => px + ((Math.log10(f) - logMin) / (logMax - logMin)) * pw;
  const dy = (db) => py + ((9 - db) / 18) * ph;

  svg.appendChild(el("rect", { x: px, y: py, width: pw, height: ph, rx: 6, fill: "#0e1118", stroke: "#252e42" }));
  for (const f of [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]) {
    const x = fx(f);
    svg.appendChild(el("line", { x1: x, y1: py, x2: x, y2: py + ph, stroke: "#1f2636" }));
    const t = el("text", { x, y: py + ph + 16, "text-anchor": "middle", fill: "#8f9bb3", "font-size": 10 });
    t.textContent = f >= 1000 ? (f/1000) + "k" : String(f);
    svg.appendChild(t);
  }
  for (const db of [-6, -3, 0, 3, 6]) {
    const y = dy(db);
    svg.appendChild(el("line", { x1: px, y1: y, x2: px + pw, y2: y, stroke: db === 0 ? "#46526d" : "#1f2636" }));
    const t = el("text", { x: px - 8, y: y + 3.5, "text-anchor": "end", fill: "#8f9bb3", "font-size": 10 });
    t.textContent = db > 0 ? "+" + db : String(db);
    svg.appendChild(t);
  }

  const d = CURVE.map((p, i) => (i === 0 ? "M" : "L") + fx(p.freqHz).toFixed(1) + "," + dy(p.magDb).toFixed(1)).join(" ");
  const area = d + " L" + fx(20000).toFixed(1) + "," + dy(0).toFixed(1) + " L" + fx(20).toFixed(1) + "," + dy(0).toFixed(1) + " Z";
  svg.appendChild(el("path", { d: area, fill: "#3987e5", "fill-opacity": 0.18 }));
  svg.appendChild(el("path", { d, fill: "none", stroke: "#3987e5", "stroke-width": 2.6 }));

  const dotColors = ["#d95926", "#3987e5", "#199e70", "#c98500"];
  DOTS.forEach((pt, idx) => {
    svg.appendChild(el("circle", { cx: fx(pt.freqHz), cy: dy(pt.magDb), r: 6.5, fill: "#14171f" }));
    svg.appendChild(el("circle", { cx: fx(pt.freqHz), cy: dy(pt.magDb), r: 4.5, fill: dotColors[idx], stroke: "#ffffff", "stroke-width": 1.2 }));
  });
})();
</script>
</body>
</html>`;

  const browser = await chromium.launch({ args: ["--no-sandbox", "--disable-dev-shm-usage"] });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
    await page.setContent(html, { waitUntil: "load" });
    await page.screenshot({ path: outPath, type: "png" });
    console.log(`Rendered Z-buffered studio 1280x720 thumbnail from real GLB mesh (${triangles.length} tris) -> ${outPath}`);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
