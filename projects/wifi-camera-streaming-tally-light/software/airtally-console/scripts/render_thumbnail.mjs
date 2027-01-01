/**
 * AirTally OBS Studio Product Thumbnail Renderer (1600x900 16:9 PNG)
 * Loads the actual generated binary GLB (`hardware/enclosure/airtally-assembly.glb`)
 * directly in headless Chromium WebGL2 with multi-light studio shading, renders dual
 * hero units (Front ON-AIR Red + Companion PREVIEW Green showing ISO 518 cold-shoe
 * & brass 1/4"-20 tripod mount), and exports `output/thumbnail.png`.
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '..', '..', '..');
const GLB_PATH = path.join(REPO_ROOT, 'hardware', 'enclosure', 'airtally-assembly.glb');
const OUT_PATH = process.argv[2]
  ? path.resolve(process.argv[2])
  : path.resolve(REPO_ROOT, '..', '..', 'output', 'thumbnail.png');

const glbBase64 = fs.readFileSync(GLB_PATH).toString('base64');

const HTML = `<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1600px; height: 900px; overflow: hidden;
    background: radial-gradient(ellipse at 56% 42%, #1d2638 0%, #0d121c 56%, #070a10 100%);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", sans-serif;
    position: relative;
  }
  canvas { position: absolute; inset: 0; width: 1600px; height: 900px; }
  .hud {
    position: absolute; left: 72px; top: 68px; max-width: 600px; z-index: 10;
  }
  .pill {
    display: inline-flex; align-items: center; gap: 8px;
    background: rgba(255, 43, 43, 0.16); border: 1px solid rgba(255, 70, 70, 0.48);
    color: #ff9c9c; font-size: 16px; font-weight: 700; letter-spacing: 0.08em;
    padding: 7px 16px; border-radius: 999px; margin-bottom: 22px;
  }
  .pill-dot {
    width: 10px; height: 10px; border-radius: 50%; background: #ff2b2b;
    box-shadow: 0 0 12px #ff2b2b;
  }
  h1 {
    font-size: 66px; line-height: 1.04; font-weight: 800; letter-spacing: -0.03em;
    color: #f4f8ff; margin-bottom: 14px;
  }
  h1 span { color: #ff4747; }
  .sub {
    font-size: 24px; line-height: 1.45; color: #a7b8d4; margin-bottom: 30px; font-weight: 450;
  }
  .specs {
    display: grid; grid-template-columns: repeat(2, max-content); gap: 12px 14px;
  }
  .chip {
    background: rgba(20, 29, 44, 0.85); border: 1px solid rgba(110, 145, 200, 0.28);
    color: #dce7fa; font-size: 16px; font-weight: 600;
    padding: 10px 16px; border-radius: 10px; backdrop-filter: blur(8px);
  }
  .chip b { color: #69b4ff; font-weight: 700; }
  .footer-bar {
    position: absolute; left: 72px; bottom: 48px; right: 72px;
    display: flex; justify-content: space-between; align-items: center;
    color: #8295b5; font-size: 17px; font-weight: 600; z-index: 10;
    border-top: 1px solid rgba(120, 150, 200, 0.16); padding-top: 18px;
  }
  .swatches { display: flex; gap: 18px; align-items: center; }
  .sw { display: inline-flex; align-items: center; gap: 7px; color: #c7d5ec; font-size: 15px; }
  .sw i { width: 12px; height: 12px; border-radius: 50%; display: inline-block; }
  .glow-red {
    position: absolute; right: 270px; top: 155px; width: 470px; height: 470px;
    background: radial-gradient(circle, rgba(255, 34, 34, 0.34) 0%, rgba(255, 34, 34, 0) 70%);
    pointer-events: none; z-index: 1;
  }
  .glow-green {
    position: absolute; right: 35px; top: 270px; width: 320px; height: 320px;
    background: radial-gradient(circle, rgba(18, 224, 96, 0.24) 0%, rgba(18, 224, 96, 0) 70%);
    pointer-events: none; z-index: 1;
  }
</style>
</head>
<body>
  <div class="glow-red"></div>
  <div class="glow-green"></div>
  <canvas id="gl" width="1600" height="900"></canvas>

  <div class="hud">
    <div class="pill"><span class="pill-dot"></span>OPEN-SOURCE HARDWARE · MIT LICENSE</div>
    <h1>AirTally <span>OBS</span></h1>
    <p class="sub">Wi-Fi Camera Hot-Shoe &amp; Desk Studio Tally Light<br/>无线相机热靴与桌面直播状态提示灯</p>
    <div class="specs">
      <div class="chip"><b>ESP32-C3</b> · 46×36mm 2L PCB</div>
      <div class="chip"><b>8× WS2812B</b> · Dual-Sided Diffuser</div>
      <div class="chip"><b>OBS WS v5</b> · SHA-256 + vMix</div>
      <div class="chip"><b>ISO 518 Shoe</b> · + 1/4"-20 Brass Nut</div>
    </div>
  </div>

  <div class="footer-bar">
    <span>Creative Guild #73 · wifi-camera-streaming-tally-light</span>
    <div class="swatches">
      <span class="sw"><i style="background:#ff2b2b;box-shadow:0 0 10px #ff2b2b"></i>PGM Live</span>
      <span class="sw"><i style="background:#12e060;box-shadow:0 0 10px #12e060"></i>PVW Next</span>
      <span class="sw"><i style="background:#2383ff;box-shadow:0 0 10px #2383ff"></i>REC</span>
      <span class="sw"><i style="background:#ff9c1a;box-shadow:0 0 10px #ff9c1a"></i>Mute Alert</span>
    </div>
  </div>

<script>
const GLB_B64 = "${glbBase64}";

function parseGlb(b64) {
  const binStr = atob(b64);
  const bytes = new Uint8Array(binStr.length);
  for (let i = 0; i < binStr.length; i++) bytes[i] = binStr.charCodeAt(i);
  const dv = new DataView(bytes.buffer);
  const jsonLen = dv.getUint32(12, true);
  const jsonText = new TextDecoder().decode(bytes.subarray(20, 20 + jsonLen));
  const gltf = JSON.parse(jsonText);
  const binStart = 20 + jsonLen + 8;
  const binBuf = bytes.buffer.slice(binStart);

  const items = [];
  for (const m of gltf.meshes) {
    const prim = m.primitives[0];
    const mat = gltf.materials[prim.material] || {};
    const pAcc = gltf.accessors[prim.attributes.POSITION];
    const nAcc = gltf.accessors[prim.attributes.NORMAL];
    const iAcc = gltf.accessors[prim.indices];
    const pBv = gltf.bufferViews[pAcc.bufferView];
    const nBv = gltf.bufferViews[nAcc.bufferView];
    const iBv = gltf.bufferViews[iAcc.bufferView];
    items.push({
      name: m.name,
      positions: new Float32Array(binBuf, pBv.byteOffset || 0, pAcc.count * 3),
      normals: new Float32Array(binBuf, nBv.byteOffset || 0, nAcc.count * 3),
      indices: new Uint32Array(binBuf, iBv.byteOffset || 0, iAcc.count),
      baseColor: (mat.pbrMetallicRoughness && mat.pbrMetallicRoughness.baseColorFactor) || [0.5, 0.5, 0.5, 1],
      metallic: (mat.pbrMetallicRoughness && mat.pbrMetallicRoughness.metallicFactor) || 0.1,
      roughness: (mat.pbrMetallicRoughness && mat.pbrMetallicRoughness.roughnessFactor) || 0.5,
      emissive: mat.emissiveFactor || [0, 0, 0],
    });
  }
  return items;
}

function mat4Identity() { return new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]); }
function mat4Mul(a, b) {
  const o = new Float32Array(16);
  for (let c = 0; c < 4; c++) {
    for (let r = 0; r < 4; r++) {
      o[c*4+r] = a[0*4+r]*b[c*4+0] + a[1*4+r]*b[c*4+1] + a[2*4+r]*b[c*4+2] + a[3*4+r]*b[c*4+3];
    }
  }
  return o;
}
function mat4Persp(fovRad, aspect, near, far) {
  const f = 1 / Math.tan(fovRad / 2);
  const nf = 1 / (near - far);
  return new Float32Array([
    f/aspect, 0, 0, 0,
    0, f, 0, 0,
    0, 0, (far+near)*nf, -1,
    0, 0, 2*far*near*nf, 0
  ]);
}
function mat4Translate(x, y, z) {
  const m = mat4Identity(); m[12]=x; m[13]=y; m[14]=z; return m;
}
function mat4RotY(a) {
  const c = Math.cos(a), s = Math.sin(a);
  return new Float32Array([c,0,-s,0, 0,1,0,0, s,0,c,0, 0,0,0,1]);
}
function mat4RotX(a) {
  const c = Math.cos(a), s = Math.sin(a);
  return new Float32Array([1,0,0,0, 0,c,s,0, 0,-s,c,0, 0,0,0,1]);
}
function mat4Scale(s) {
  return new Float32Array([s,0,0,0, 0,s,0,0, 0,0,s,0, 0,0,0,1]);
}

function renderScene() {
  const canvas = document.getElementById('gl');
  const gl = canvas.getContext('webgl2', { antialias: true, alpha: true, preserveDrawingBuffer: true });
  if (!gl) throw new Error('WebGL2 unavailable');

  const vs = \`#version 300 es
  in vec3 aPos;
  in vec3 aNorm;
  uniform mat4 uProj;
  uniform mat4 uModel;
  out vec3 vNorm;
  out vec3 vWorld;
  void main() {
    vec4 wp = uModel * vec4(aPos, 1.0);
    vWorld = wp.xyz;
    vNorm = normalize(mat3(uModel) * aNorm);
    gl_Position = uProj * wp;
  }\`;

  const fs = \`#version 300 es
  precision highp float;
  in vec3 vNorm;
  in vec3 vWorld;
  uniform vec3 uBase;
  uniform vec3 uEmissive;
  uniform float uMetal;
  uniform float uRough;
  out vec4 fragColor;
  void main() {
    vec3 N = normalize(vNorm);
    vec3 V = normalize(vec3(0.0, 0.02, 0.24) - vWorld);
    vec3 L1 = normalize(vec3(-0.6, 0.9, 1.0));
    vec3 L2 = normalize(vec3(0.9, 0.4, 0.5));
    vec3 L3 = normalize(vec3(0.0, -0.5, 0.8));

    float d1 = max(dot(N, L1), 0.0);
    float d2 = max(dot(N, L2), 0.0) * 0.55;
    float d3 = max(dot(N, L3), 0.0) * 0.22;

    vec3 H1 = normalize(L1 + V);
    vec3 H2 = normalize(L2 + V);
    float shin = mix(96.0, 12.0, uRough);
    float spec1 = pow(max(dot(N, H1), 0.0), shin) * mix(0.28, 1.15, uMetal);
    float spec2 = pow(max(dot(N, H2), 0.0), shin) * mix(0.15, 0.6, uMetal);

    float rim = pow(1.0 - max(dot(N, V), 0.0), 3.0) * 0.22;

    vec3 ambient = uBase * 0.24;
    vec3 diffuse = uBase * (d1 * 0.88 + d2 + d3);
    vec3 specCol = mix(vec3(1.0), uBase, uMetal) * (spec1 + spec2);
    vec3 col = ambient + diffuse + specCol + vec3(0.35, 0.55, 0.9) * rim + uEmissive * 1.12;
    col = pow(clamp(col, 0.0, 1.0), vec3(1.0 / 1.15));
    fragColor = vec4(col, 1.0);
  }\`;

  function compile(type, src) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
    return sh;
  }
  const prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, vs));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(prog);
  gl.useProgram(prog);

  const items = parseGlb(GLB_B64);
  const gpuMeshes = items.map((it) => {
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    const pb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, pb);
    gl.bufferData(gl.ARRAY_BUFFER, it.positions, gl.STATIC_DRAW);
    const aPos = gl.getAttribLocation(prog, 'aPos');
    gl.enableVertexAttribArray(aPos);
    gl.vertexAttribPointer(aPos, 3, gl.FLOAT, false, 0, 0);

    const nb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, nb);
    gl.bufferData(gl.ARRAY_BUFFER, it.normals, gl.STATIC_DRAW);
    const aNorm = gl.getAttribLocation(prog, 'aNorm');
    gl.enableVertexAttribArray(aNorm);
    gl.vertexAttribPointer(aNorm, 3, gl.FLOAT, false, 0, 0);

    const ib = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, it.indices, gl.STATIC_DRAW);
    return { ...it, vao, count: it.indices.length };
  });

  gl.viewport(0, 0, 1600, 900);
  gl.enable(gl.DEPTH_TEST);
  gl.clearColor(0, 0, 0, 0);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

  const proj = mat4Persp(34 * Math.PI / 180, 1600 / 900, 0.01, 2.0);
  gl.uniformMatrix4fv(gl.getUniformLocation(prog, 'uProj'), false, proj);

  function drawUnit(tx, ty, tz, rx, ry, scale, modeColor) {
    // Center model vertically around y=0.024m before rotating
    let m = mat4Translate(tx, ty, tz);
    m = mat4Mul(m, mat4RotX(rx));
    m = mat4Mul(m, mat4RotY(ry));
    m = mat4Mul(m, mat4Scale(scale));
    m = mat4Mul(m, mat4Translate(0, -0.024, 0));
    gl.uniformMatrix4fv(gl.getUniformLocation(prog, 'uModel'), false, m);

    for (const gm of gpuMeshes) {
      let base = gm.baseColor.slice(0, 3);
      let em = gm.emissive.slice(0, 3);
      if (modeColor === 'green' && gm.name === 'FrontDiffuser_Talent') {
        base = [0.12, 0.94, 0.44]; em = [0.06, 0.72, 0.28];
      } else if (modeColor === 'green' && gm.name === 'RearDiffuser_Operator') {
        base = [0.14, 0.78, 0.38]; em = [0.08, 0.54, 0.24];
      }
      gl.uniform3fv(gl.getUniformLocation(prog, 'uBase'), base);
      gl.uniform3fv(gl.getUniformLocation(prog, 'uEmissive'), em);
      gl.uniform1f(gl.getUniformLocation(prog, 'uMetal'), gm.metallic);
      gl.uniform1f(gl.getUniformLocation(prog, 'uRough'), gm.roughness);
      gl.bindVertexArray(gm.vao);
      gl.drawElements(gl.TRIANGLES, gm.count, gl.UNSIGNED_INT, 0);
    }
  }

  // Hero unit #1: Front-facing 3/4 view showing bright RED ON-AIR opal diffuser, USB-C/button, ISO 518 cold-shoe & brass 1/4"-20 nut
  drawUnit(0.022, 0.004, -0.198, 0.24, Math.PI + 0.50, 1.16, 'red');

  // Companion unit #2: Rear-3/4 view showing GREEN PREVIEW low-glare camera operator window & rear cover (fully in frame)
  drawUnit(0.084, -0.003, -0.236, 0.22, -0.56, 1.02, 'green');

  window.__RENDER_DONE = true;
}

renderScene();
</script>
</body>
</html>`;

async function main() {
  fs.mkdirSync(path.dirname(OUT_PATH), { recursive: true });
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=swiftshader'],
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
    page.on('pageerror', (e) => {
      throw e;
    });
    await page.setContent(HTML, { waitUntil: 'load' });
    await page.waitForFunction(() => window.__RENDER_DONE === true);
    await page.screenshot({ path: OUT_PATH, type: 'png' });
    console.log(`Rendered studio GLB thumbnail -> ${OUT_PATH}`);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error('Thumbnail render failed:', err);
  process.exit(1);
});
