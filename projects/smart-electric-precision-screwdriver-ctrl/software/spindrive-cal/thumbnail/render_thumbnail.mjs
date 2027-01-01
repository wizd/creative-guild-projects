/**
 * Studio Hero Thumbnail Generator (`output/thumbnail.png`, 1600x900 16:9).
 *
 * Loads the REAL parametric CAD binary `hardware/cad/spindrive_assembly.glb` directly
 * inside headless Chromium WebGL2 with a custom PBR-inspired metallic/emissive 3-point
 * studio shader, composited with the 105x14.5mm PCB block diagram and live torque curve.
 */
import { mkdirSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const req = createRequire("/opt/dev-tools/package.json");
const { chromium } = req("playwright");

const here = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(here, "../../..");
const glbPath = resolve(repoRoot, "hardware/cad/spindrive_assembly.glb");
const outPath = resolve(process.env.THUMBNAIL_OUT || resolve(repoRoot, "../../output/thumbnail.png"));

mkdirSync(dirname(outPath), { recursive: true });
const glbBase64 = readFileSync(glbPath).toString("base64");

const html = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1600px;
    height: 900px;
    overflow: hidden;
    background: radial-gradient(ellipse at 65% 38%, #1a273b 0%, #0b111a 56%, #06090e 100%);
    color: #f1f5f9;
    font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    position: relative;
  }
  .grid-bg {
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(148,163,184,0.05) 1px, transparent 1px),
      linear-gradient(90deg, rgba(148,163,184,0.05) 1px, transparent 1px);
    background-size: 48px 48px;
  }
  .glow-orange {
    position: absolute;
    width: 580px; height: 580px;
    right: 120px; top: 90px;
    background: radial-gradient(circle, rgba(249,115,22,0.18) 0%, rgba(249,115,22,0) 68%);
    pointer-events: none;
  }
  .glow-cyan {
    position: absolute;
    width: 620px; height: 620px;
    left: 380px; bottom: -100px;
    background: radial-gradient(circle, rgba(56,189,248,0.16) 0%, rgba(56,189,248,0) 68%);
    pointer-events: none;
  }
  #glCanvas {
    position: absolute;
    inset: 0;
    width: 1600px;
    height: 900px;
  }
  .left-copy {
    position: absolute;
    left: 68px;
    top: 66px;
    width: 560px;
    z-index: 5;
  }
  .pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 7px 14px;
    border-radius: 999px;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: #fdba74;
    background: rgba(249,115,22,0.14);
    border: 1px solid rgba(249,115,22,0.45);
    margin-bottom: 18px;
  }
  h1 {
    font-size: 62px;
    font-weight: 800;
    line-height: 1.03;
    letter-spacing: -0.025em;
    margin-bottom: 12px;
  }
  h1 span { color: #38bdf8; }
  .cn-sub {
    font-size: 24px;
    font-weight: 600;
    color: #cbd5e1;
    margin-bottom: 22px;
  }
  .spec-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 28px;
  }
  .chip {
    background: rgba(15,23,42,0.82);
    border: 1px solid rgba(148,163,184,0.24);
    padding: 8px 14px;
    border-radius: 10px;
    font-size: 14px;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    color: #e2e8f0;
  }
  .chip b { color: #fb923c; }
  .cards-row {
    position: absolute;
    left: 68px;
    right: 68px;
    bottom: 48px;
    display: grid;
    grid-template-columns: 1.15fr 1fr;
    gap: 24px;
    z-index: 5;
  }
  .inset-card {
    background: rgba(11, 17, 26, 0.86);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 16px;
    padding: 18px 22px;
    backdrop-filter: blur(8px);
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.45);
  }
  .card-title {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #94a3b8;
    margin-bottom: 12px;
  }
  .card-title em {
    font-style: normal;
    color: #38bdf8;
    font-family: ui-monospace, monospace;
  }
  .callout-tag {
    position: absolute;
    z-index: 6;
    background: rgba(15, 23, 42, 0.88);
    border: 1px solid rgba(56, 189, 248, 0.45);
    padding: 7px 12px;
    border-radius: 8px;
    font-size: 13px;
    font-family: ui-monospace, monospace;
    color: #e0f2fe;
    box-shadow: 0 8px 20px rgba(0,0,0,0.4);
  }
</style>
</head>
<body>
  <div class="grid-bg"></div>
  <div class="glow-orange"></div>
  <div class="glow-cyan"></div>

  <canvas id="glCanvas" width="1600" height="900"></canvas>

  <div class="left-copy">
    <div class="pill">CREATIVE GUILD · OPEN HARDWARE · MIT LICENSE</div>
    <h1>SpinDrive <span>Mini</span></h1>
    <div class="cn-sub">可编程定扭力智能电动精密螺丝刀驱动套件</div>
    <div class="spec-chips">
      <div class="chip"><b>RP2040</b> + DRV8837C 1.8A</div>
      <div class="chip"><b>3-Tier Torque</b> 0.05 / 0.15 / 0.30 N·m</div>
      <div class="chip"><b>105×14.5mm</b> Slim PCB</div>
      <div class="chip"><b>H4 4mm</b> + N20 + 14500 USB-C</div>
    </div>
  </div>

  <div class="callout-tag" style="right: 68px; top: 158px;">H4 4mm Chuck + 3× 3000K Ring LED</div>
  <div class="callout-tag" style="right: 365px; top: 72px;">Anodized Hex Anti-Roll Body (.STL / .GLB)</div>

  <div class="cards-row">
    <!-- PCB Architecture Inset -->
    <div class="inset-card">
      <div class="card-title">
        <span>KiCad 8 Slim Pen Mainboard Layout</span>
        <em>105.0 × 14.5 mm · 2-Layer · 72 Parts</em>
      </div>
      <svg viewBox="0 0 760 118" width="100%" height="118">
        <defs>
          <linearGradient id="pcbG" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#111827"/>
            <stop offset="100%" stop-color="#1e293b"/>
          </linearGradient>
        </defs>
        <polygon points="14,10 746,10 754,18 754,100 746,108 14,108 6,100 6,18" fill="url(#pcbG)" stroke="#f59e0b" stroke-width="2"/>
        <!-- USB-C -->
        <rect x="10" y="28" width="44" height="62" rx="4" fill="#64748b" stroke="#cbd5e1" stroke-width="1.5"/>
        <text x="32" y="63" fill="#0f172a" font-size="11" font-weight="700" text-anchor="middle">USB-C</text>
        <!-- TP4056 + BMS -->
        <rect x="74" y="22" width="110" height="74" rx="5" fill="#1e293b" stroke="#38bdf8" stroke-width="1.2"/>
        <text x="129" y="52" fill="#e2e8f0" font-size="12" font-weight="700" text-anchor="middle">TP4056 + BMS</text>
        <text x="129" y="72" fill="#94a3b8" font-size="10" text-anchor="middle">DW01A · 14500</text>
        <!-- RP2040 -->
        <rect x="210" y="18" width="122" height="82" rx="5" fill="#0f172a" stroke="#f97316" stroke-width="1.6"/>
        <text x="271" y="54" fill="#fdba74" font-size="14" font-weight="800" text-anchor="middle">RP2040</text>
        <text x="271" y="74" fill="#94a3b8" font-size="10" text-anchor="middle">133MHz · 2MB Flash</text>
        <!-- Switches + Tier LEDs -->
        <rect x="356" y="20" width="124" height="78" rx="5" fill="#1e293b" stroke="#38bdf8" stroke-width="1.2"/>
        <text x="418" y="48" fill="#e2e8f0" font-size="12" font-weight="700" text-anchor="middle">FWD / REV SW</text>
        <circle cx="394" cy="74" r="5" fill="#38bdf8"/>
        <circle cx="418" cy="74" r="5" fill="#38bdf8"/>
        <circle cx="442" cy="74" r="5" fill="#38bdf8"/>
        <!-- INA180A1 + Shunt -->
        <rect x="502" y="20" width="102" height="78" rx="5" fill="#1e293b" stroke="#22c55e" stroke-width="1.4"/>
        <text x="553" y="50" fill="#86efac" font-size="12" font-weight="700" text-anchor="middle">INA180A1</text>
        <text x="553" y="70" fill="#94a3b8" font-size="10" text-anchor="middle">0.10Ω · 2V/A</text>
        <!-- DRV8837C + Nose LEDs -->
        <rect x="624" y="20" width="116" height="78" rx="5" fill="#1e293b" stroke="#f97316" stroke-width="1.4"/>
        <text x="682" y="48" fill="#fdba74" font-size="12" font-weight="700" text-anchor="middle">DRV8837C</text>
        <text x="682" y="68" fill="#94a3b8" font-size="10" text-anchor="middle">N20 + 3× LED</text>
        <circle cx="744" cy="28" r="4" fill="#fde68a"/>
        <circle cx="744" cy="59" r="4" fill="#fde68a"/>
        <circle cx="744" cy="90" r="4" fill="#fde68a"/>
      </svg>
    </div>

    <!-- Real-time Torque Stall Protection Waveform Inset -->
    <div class="inset-card">
      <div class="card-title">
        <span>Electronic Torque-Limiting Waveform</span>
        <em>WebSerial + Offline Calibrator</em>
      </div>
      <svg viewBox="0 0 640 118" width="100%" height="118">
        <rect x="0" y="0" width="640" height="118" rx="8" fill="#070b11"/>
        <!-- Phase bands -->
        <rect x="34" y="10" width="100" height="92" fill="rgba(245,158,11,0.09)"/>
        <rect x="412" y="10" width="54" height="92" fill="rgba(244,63,94,0.16)"/>
        <rect x="466" y="10" width="38" height="92" fill="rgba(56,189,248,0.16)"/>
        <!-- Grid -->
        <line x1="34" y1="36" x2="620" y2="36" stroke="#f97316" stroke-width="1.5" stroke-dasharray="6,4"/>
        <text x="40" y="28" fill="#fb923c" font-size="11" font-family="monospace">T2 STALL LIMIT · 650 mA (0.15 N·m)</text>
        <line x1="34" y1="102" x2="620" y2="102" stroke="rgba(148,163,184,0.25)" stroke-width="1"/>
        <!-- Current curve -->
        <path d="M 34 100 L 58 58 L 96 86 L 230 86 Q 315 84 360 60 L 412 34 L 424 88 L 466 96 L 478 78 L 504 80 L 516 100 L 615 100"
              fill="none" stroke="#38bdf8" stroke-width="3" stroke-linejoin="round"/>
        <circle cx="412" cy="34" r="5.5" fill="#f97316" stroke="#fff" stroke-width="1.5"/>
        <text x="424" y="24" fill="#fff7ed" font-size="11" font-weight="700" font-family="monospace">BRAKE + REV RELIEF</text>
        <text x="84" y="114" fill="#94a3b8" font-size="10" font-family="monospace" text-anchor="middle">SOFT-START</text>
        <text x="275" y="114" fill="#94a3b8" font-size="10" font-family="monospace" text-anchor="middle">RUNDOWN &amp; TIGHTENING</text>
        <text x="462" y="114" fill="#7dd3fc" font-size="10" font-family="monospace" text-anchor="middle">RELIEF</text>
      </svg>
    </div>
  </div>

<script>
// Minimal pure-WebGL2 GLB loader & PBR-lit studio renderer for hardware/cad/spindrive_assembly.glb
const GLB_B64 = "${glbBase64}";

function parseGlb(b64) {
  const binStr = atob(b64);
  const bytes = new Uint8Array(binStr.length);
  for (let i = 0; i < binStr.length; i++) bytes[i] = binStr.charCodeAt(i);
  const dv = new DataView(bytes.buffer);
  const jsonLen = dv.getUint32(12, true);
  const jsonStr = new TextDecoder().decode(bytes.subarray(20, 20 + jsonLen));
  const gltf = JSON.parse(jsonStr);
  const binChunkOffset = 20 + jsonLen + 8;
  const binBuffer = bytes.buffer.slice(binChunkOffset);
  return { gltf, binBuffer };
}

function mat4Mul(a, b) {
  const out = new Float32Array(16);
  for (let c = 0; c < 4; c++) {
    for (let r = 0; r < 4; r++) {
      out[c * 4 + r] =
        a[0 * 4 + r] * b[c * 4 + 0] +
        a[1 * 4 + r] * b[c * 4 + 1] +
        a[2 * 4 + r] * b[c * 4 + 2] +
        a[3 * 4 + r] * b[c * 4 + 3];
    }
  }
  return out;
}

function perspective(fovRad, aspect, near, far) {
  const f = 1.0 / Math.tan(fovRad / 2);
  const nf = 1 / (near - far);
  return new Float32Array([
    f / aspect, 0, 0, 0,
    0, f, 0, 0,
    0, 0, (far + near) * nf, -1,
    0, 0, 2 * far * near * nf, 0,
  ]);
}

function lookAt(eye, target, up) {
  const z = [eye[0] - target[0], eye[1] - target[1], eye[2] - target[2]];
  let len = Math.hypot(...z);
  z[0] /= len; z[1] /= len; z[2] /= len;
  const x = [
    up[1] * z[2] - up[2] * z[1],
    up[2] * z[0] - up[0] * z[2],
    up[0] * z[1] - up[1] * z[0],
  ];
  len = Math.hypot(...x);
  x[0] /= len; x[1] /= len; x[2] /= len;
  const y = [
    z[1] * x[2] - z[2] * x[1],
    z[2] * x[0] - z[0] * x[2],
    z[0] * x[1] - z[1] * x[0],
  ];
  return new Float32Array([
    x[0], y[0], z[0], 0,
    x[1], y[1], z[1], 0,
    x[2], y[2], z[2], 0,
    -(x[0]*eye[0] + x[1]*eye[1] + x[2]*eye[2]),
    -(y[0]*eye[0] + y[1]*eye[1] + y[2]*eye[2]),
    -(z[0]*eye[0] + z[1]*eye[1] + z[2]*eye[2]),
    1,
  ]);
}

function rotY(a) {
  const c = Math.cos(a), s = Math.sin(a);
  return new Float32Array([c,0,-s,0, 0,1,0,0, s,0,c,0, 0,0,0,1]);
}
function rotX(a) {
  const c = Math.cos(a), s = Math.sin(a);
  return new Float32Array([1,0,0,0, 0,c,s,0, 0,-s,c,0, 0,0,0,1]);
}
function rotZ(a) {
  const c = Math.cos(a), s = Math.sin(a);
  return new Float32Array([c,s,0,0, -s,c,0,0, 0,0,1,0, 0,0,0,1]);
}
function translate(x, y, z) {
  return new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, x,y,z,1]);
}

(function renderGlb() {
  const canvas = document.getElementById("glCanvas");
  const gl = canvas.getContext("webgl2", { alpha: true, antialias: true, preserveDrawingBuffer: true });
  if (!gl) throw new Error("WebGL2 unavailable");

  const vsSrc = \`#version 300 es
    layout(location=0) in vec3 aPos;
    layout(location=1) in vec3 aNrm;
    uniform mat4 uMVP;
    uniform mat4 uModel;
    out vec3 vNrm;
    out vec3 vWorldPos;
    void main() {
      vec4 wp = uModel * vec4(aPos, 1.0);
      vWorldPos = wp.xyz;
      vNrm = mat3(uModel) * aNrm;
      gl_Position = uMVP * vec4(aPos, 1.0);
    }\`;

  const fsSrc = \`#version 300 es
    precision highp float;
    in vec3 vNrm;
    in vec3 vWorldPos;
    uniform vec3 uBaseColor;
    uniform vec3 uEmissive;
    uniform float uMetallic;
    uniform float uRoughness;
    uniform vec3 uEye;
    out vec4 outColor;

    void main() {
      vec3 N = normalize(vNrm);
      vec3 V = normalize(uEye - vWorldPos);

      // 3-point studio lighting (warm key, cool cyan rim, soft overhead fill)
      vec3 L1 = normalize(vec3(0.45, 0.75, 0.55));
      vec3 L2 = normalize(vec3(-0.7, 0.35, 0.5));
      vec3 L3 = normalize(vec3(0.15, -0.5, 0.85));

      vec3 C1 = vec3(1.25, 1.20, 1.15);
      vec3 C2 = vec3(0.45, 0.72, 1.05);
      vec3 C3 = vec3(0.65, 0.48, 0.36);

      float specPow = mix(96.0, 12.0, uRoughness);
      vec3 specTint = mix(vec3(0.08), uBaseColor, uMetallic);
      vec3 diffTint = uBaseColor * (1.0 - 0.55 * uMetallic);

      vec3 color = diffTint * vec3(0.28, 0.32, 0.38);
      vec3 Ls[3] = vec3[3](L1, L2, L3);
      vec3 Cs[3] = vec3[3](C1, C2, C3);

      for (int i = 0; i < 3; i++) {
        float ndl = max(dot(N, Ls[i]), 0.0);
        vec3 H = normalize(Ls[i] + V);
        float spec = pow(max(dot(N, H), 0.0), specPow) * (0.45 + 0.9 * uMetallic);
        color += (diffTint * ndl + specTint * spec) * Cs[i];
      }

      // Fresnel rim sheen for crisp anodized aluminum bevels
      float fresnel = pow(1.0 - max(dot(N, V), 0.0), 3.2);
      color += vec3(0.35, 0.52, 0.72) * fresnel * (0.25 + 0.5 * uMetallic);
      color += uEmissive * 1.15;

      // Subtle ACES-like tone mapping & gamma
      color = color / (color + vec3(0.85));
      color = pow(color, vec3(1.0 / 2.15));
      outColor = vec4(color, 1.0);
    }\`;

  function compile(type, src) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
    return sh;
  }

  const prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, vsSrc));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fsSrc));
  gl.linkProgram(prog);
  gl.useProgram(prog);

  const { gltf, binBuffer } = parseGlb(GLB_B64);

  gl.viewport(0, 0, 1600, 900);
  gl.clearColor(0, 0, 0, 0);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST);

  const eye = [0.005, 0.055, 0.295];
  const view = lookAt(eye, [0.005, -0.008, 0.0], [0, 1, 0]);
  const proj = perspective(30 * Math.PI / 180, 1600 / 900, 0.01, 5.0);

  // Frame entire screwdriver (magnetic tailcap -> PH00 bit tip) cleanly in upper-right hero space
  let model = translate(0.052, 0.020, 0.0);
  model = mat4Mul(model, rotZ(-0.18));
  model = mat4Mul(model, rotY(-0.26));
  model = mat4Mul(model, rotX(0.36));

  const mvp = mat4Mul(proj, mat4Mul(view, model));

  gl.uniformMatrix4fv(gl.getUniformLocation(prog, "uMVP"), false, mvp);
  gl.uniformMatrix4fv(gl.getUniformLocation(prog, "uModel"), false, model);
  gl.uniform3fv(gl.getUniformLocation(prog, "uEye"), new Float32Array(eye));

  for (const mesh of gltf.meshes) {
    for (const prim of mesh.primitives) {
      const posAcc = gltf.accessors[prim.attributes.POSITION];
      const nrmAcc = gltf.accessors[prim.attributes.NORMAL];
      const idxAcc = gltf.accessors[prim.indices];
      const posBV = gltf.bufferViews[posAcc.bufferView];
      const nrmBV = gltf.bufferViews[nrmAcc.bufferView];
      const idxBV = gltf.bufferViews[idxAcc.bufferView];

      const posData = new Float32Array(binBuffer, posBV.byteOffset, posAcc.count * 3);
      const nrmData = new Float32Array(binBuffer, nrmBV.byteOffset, nrmAcc.count * 3);
      const idxData = new Uint32Array(binBuffer, idxBV.byteOffset, idxAcc.count);

      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);

      const pBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, pBuf);
      gl.bufferData(gl.ARRAY_BUFFER, posData, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);

      const nBuf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, nBuf);
      gl.bufferData(gl.ARRAY_BUFFER, nrmData, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);

      const iBuf = gl.createBuffer();
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, iBuf);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idxData, gl.STATIC_DRAW);

      const mat = gltf.materials[prim.material];
      const pbr = mat.pbrMetallicRoughness;
      gl.uniform3fv(gl.getUniformLocation(prog, "uBaseColor"), new Float32Array(pbr.baseColorFactor.slice(0, 3)));
      gl.uniform3fv(gl.getUniformLocation(prog, "uEmissive"), new Float32Array(mat.emissiveFactor || [0, 0, 0]));
      gl.uniform1f(gl.getUniformLocation(prog, "uMetallic"), pbr.metallicFactor ?? 0.5);
      gl.uniform1f(gl.getUniformLocation(prog, "uRoughness"), pbr.roughnessFactor ?? 0.4);

      gl.drawElements(gl.TRIANGLES, idxAcc.count, gl.UNSIGNED_INT, 0);
    }
  }
  window.__GLB_RENDERED = true;
})();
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
  const ok = await page.evaluate(() => Boolean(window.__GLB_RENDERED));
  if (!ok) throw new Error("WebGL2 GLB hero render did not complete");
  await page.screenshot({ path: outPath, type: "png" });
  console.log(`Rendered studio hero thumbnail -> ${outPath}`);
} finally {
  await browser.close();
}
