#!/usr/bin/env node
/**
 * Render clean 16:9 (1600x900) hero product thumbnail `output/thumbnail.png`
 * by loading the REAL generated 3D CAD assembly (`hardware/enclosure/soundcalm_mini_assembly.glb`)
 * directly in headless Chromium WebGL + warm acoustic studio backdrop.
 */

import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const REPO_ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../../..');
const GLB_PATH = path.join(REPO_ROOT, 'hardware/enclosure/soundcalm_mini_assembly.glb');
const OUT_PATH = process.argv[2] || path.resolve(REPO_ROOT, '../../output/thumbnail.png');

fs.mkdirSync(path.dirname(OUT_PATH), { recursive: true });
const glbBase64 = fs.readFileSync(GLB_PATH).toString('base64');

const html = `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1600px; height: 900px; overflow: hidden;
    background: radial-gradient(circle at 68% 48%, #261e16 0%, #141316 48%, #0b0c0f 100%);
    font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'PingFang SC', 'Microsoft YaHei', sans-serif;
    color: #f3ede3;
    position: relative;
  }
  .ambient-glow {
    position: absolute;
    right: 170px; top: 175px;
    width: 560px; height: 560px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(235, 152, 52, 0.24) 0%, rgba(235, 152, 52, 0.06) 45%, transparent 72%);
    filter: blur(10px);
    pointer-events: none;
  }
  .wave-bg {
    position: absolute;
    inset: 0;
    opacity: 0.45;
    pointer-events: none;
  }
  .layout {
    position: relative;
    z-index: 2;
    width: 100%; height: 100%;
    display: grid;
    grid-template-columns: 730px 1fr;
    align-items: center;
    padding: 68px 76px;
  }
  .copy {
    display: flex;
    flex-direction: column;
    gap: 24px;
  }
  .eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    width: fit-content;
    padding: 8px 16px;
    border-radius: 999px;
    background: rgba(232, 155, 60, 0.14);
    border: 1px solid rgba(232, 155, 60, 0.42);
    color: #f4b968;
    font-size: 16px;
    font-weight: 600;
    letter-spacing: 0.04em;
  }
  .dot {
    width: 9px; height: 9px; border-radius: 50%;
    background: #f4a842;
    box-shadow: 0 0 12px #f4a842;
  }
  h1 {
    font-size: 66px;
    line-height: 1.06;
    font-weight: 760;
    letter-spacing: -0.025em;
    color: #faf5ec;
  }
  h1 span {
    color: #eab061;
    font-weight: 500;
  }
  .zh-sub {
    font-size: 28px;
    font-weight: 500;
    color: #d6cdc0;
    margin-top: -8px;
  }
  .desc {
    font-size: 20px;
    line-height: 1.55;
    color: #a49c91;
    max-width: 620px;
  }
  .specs {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
    margin-top: 6px;
  }
  .spec-pill {
    background: rgba(255, 248, 238, 0.045);
    border: 1px solid rgba(242, 236, 227, 0.11);
    border-radius: 14px;
    padding: 14px 18px;
  }
  .spec-k {
    font-size: 13px;
    color: #e89b3c;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    font-weight: 650;
  }
  .spec-v {
    font-size: 18px;
    color: #f3ede3;
    font-weight: 600;
    margin-top: 4px;
  }
  .stage {
    position: relative;
    width: 100%;
    height: 760px;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .contact-shadow {
    position: absolute;
    bottom: 148px;
    width: 470px;
    height: 118px;
    border-radius: 50%;
    background: radial-gradient(ellipse at center, rgba(0, 0, 0, 0.72) 0%, rgba(0, 0, 0, 0.34) 48%, transparent 76%);
    filter: blur(12px);
    pointer-events: none;
  }
  canvas#gl {
    position: relative;
    z-index: 2;
    width: 780px;
    height: 760px;
    display: block;
  }
  .footer-tag {
    position: absolute;
    left: 76px;
    bottom: 34px;
    font-size: 15px;
    color: #7c756b;
    letter-spacing: 0.03em;
  }
  .badge-right {
    position: absolute;
    right: 76px;
    bottom: 34px;
    font-size: 14px;
    color: #b7ad9f;
    background: rgba(255, 248, 238, 0.05);
    border: 1px solid rgba(242, 236, 227, 0.1);
    padding: 7px 14px;
    border-radius: 999px;
  }
</style>
</head>
<body>
  <div class="ambient-glow"></div>
  <svg class="wave-bg" viewBox="0 0 1600 900" preserveAspectRatio="none">
    <path d="M0,710 C220,640 390,760 640,685 C900,610 1160,740 1600,630" fill="none" stroke="rgba(232,155,60,0.22)" stroke-width="2"/>
    <path d="M0,745 C260,695 450,785 740,720 C1020,660 1240,765 1600,680" fill="none" stroke="rgba(242,236,227,0.10)" stroke-width="1.5"/>
    <circle cx="1145" cy="455" r="270" fill="none" stroke="rgba(232,155,60,0.12)" stroke-width="1.2" stroke-dasharray="6 10"/>
    <circle cx="1145" cy="455" r="335" fill="none" stroke="rgba(242,236,227,0.06)" stroke-width="1"/>
  </svg>
  <div class="layout">
    <div class="copy">
      <div class="eyebrow"><span class="dot"></span>CREATIVE GUILD · OPEN HARDWARE #70</div>
      <h1>SoundCalm <span>Mini</span></h1>
      <div class="zh-sub">无循环数字白噪音与自然风声助眠仪</div>
      <p class="desc">
        100% 实时程序化声学 DSP（零循环接缝），Ø88mm 圆形 RP2040 + MAX98357A I2S 低噪主板，搭配 595nm 超暗琥珀夜光与倒相织物圆柱腔体。
      </p>
      <div class="specs">
        <div class="spec-pill">
          <div class="spec-k">NON-LOOPING DSP</div>
          <div class="spec-v">10 种实时音景 · 0/-3/-6 dB/oct</div>
        </div>
        <div class="spec-pill">
          <div class="spec-k">ACOUSTIC PCB</div>
          <div class="spec-v">Ø88mm · RP2040 + MAX98357A</div>
        </div>
        <div class="spec-pill">
          <div class="spec-k">NIGHT ERGONOMICS</div>
          <div class="spec-v">阻尼旋钮 · 4 盲操键 · 595nm 微光</div>
        </div>
        <div class="spec-pill">
          <div class="spec-k">WEBAUDIO STUDIO</div>
          <div class="spec-v">实时试听 · 5 段 EQ · JSON 导出</div>
        </div>
      </div>
    </div>
    <div class="stage">
      <div class="contact-shadow"></div>
      <canvas id="gl" width="1560" height="1520"></canvas>
    </div>
  </div>
  <div class="footer-tag">MIT Open Source · KiCad 8/9 + C11 DSP + WebAudio Studio + Watertight 3D Enclosure</div>
  <div class="badge-right">Real-Time GLB Hardware Render · Ø96 × 65 mm</div>

<script>
window.__RENDER_DONE = false;
window.__RENDER_ERR = null;

function b64ToArrayBuffer(b64) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes.buffer;
}

function parseGLB(buf) {
  const dv = new DataView(buf);
  const jsonLen = dv.getUint32(12, true);
  const jsonText = new TextDecoder().decode(new Uint8Array(buf, 20, jsonLen));
  const gltf = JSON.parse(jsonText);
  const binOff = 20 + jsonLen + 8;
  const bin = buf.slice(binOff);

  const parts = [];
  for (const mesh of gltf.meshes) {
    for (const prim of mesh.primitives) {
      const getView = (accIdx) => {
        const acc = gltf.accessors[accIdx];
        const bv = gltf.bufferViews[acc.bufferView];
        const off = (bv.byteOffset || 0) + (acc.byteOffset || 0);
        if (acc.componentType === 5126) return new Float32Array(bin, off, acc.count * (acc.type === 'VEC3' ? 3 : 1));
        if (acc.componentType === 5125) return new Uint32Array(bin, off, acc.count);
        return new Uint16Array(bin, off, acc.count);
      };
      const mat = gltf.materials[prim.material] || {};
      const pbr = mat.pbrMetallicRoughness || {};
      parts.push({
        name: mesh.name,
        positions: getView(prim.attributes.POSITION),
        normals: getView(prim.attributes.NORMAL),
        indices: getView(prim.indices),
        baseColor: pbr.baseColorFactor || [0.8, 0.8, 0.8, 1],
        metallic: pbr.metallicFactor ?? 0.0,
        roughness: pbr.roughnessFactor ?? 0.7,
        emissive: mat.emissiveFactor || [0, 0, 0],
      });
    }
  }
  return parts;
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
function mat4Persp(fovy, aspect, near, far) {
  const f = 1 / Math.tan(fovy / 2);
  const nf = 1 / (near - far);
  return new Float32Array([
    f / aspect, 0, 0, 0,
    0, f, 0, 0,
    0, 0, (far + near) * nf, -1,
    0, 0, 2 * far * near * nf, 0,
  ]);
}
function mat4LookAt(eye, center, up) {
  const z = [eye[0]-center[0], eye[1]-center[1], eye[2]-center[2]];
  const zl = Math.hypot(...z); z[0]/=zl; z[1]/=zl; z[2]/=zl;
  const x = [up[1]*z[2]-up[2]*z[1], up[2]*z[0]-up[0]*z[2], up[0]*z[1]-up[1]*z[0]];
  const xl = Math.hypot(...x); x[0]/=xl; x[1]/=xl; x[2]/=xl;
  const y = [z[1]*x[2]-z[2]*x[1], z[2]*x[0]-z[0]*x[2], z[0]*x[1]-z[1]*x[0]];
  return new Float32Array([
    x[0], y[0], z[0], 0,
    x[1], y[1], z[1], 0,
    x[2], y[2], z[2], 0,
    -(x[0]*eye[0]+x[1]*eye[1]+x[2]*eye[2]),
    -(y[0]*eye[0]+y[1]*eye[1]+y[2]*eye[2]),
    -(z[0]*eye[0]+z[1]*eye[1]+z[2]*eye[2]),
    1,
  ]);
}

try {
  const glbBuf = b64ToArrayBuffer("${glbBase64}");
  const parts = parseGLB(glbBuf);
  const canvas = document.getElementById('gl');
  const gl = canvas.getContext('webgl2', { antialias: true, alpha: true, preserveDrawingBuffer: true });
  if (!gl) throw new Error('WebGL2 unavailable');

  const vsSrc = \`#version 300 es
  in vec3 aPos;
  in vec3 aNorm;
  uniform mat4 uMVP;
  uniform mat4 uModel;
  out vec3 vNorm;
  out vec3 vWorld;
  void main() {
    vec4 wp = uModel * vec4(aPos, 1.0);
    vWorld = wp.xyz;
    vNorm = mat3(uModel) * aNorm;
    gl_Position = uMVP * wp;
  }\`;

  const fsSrc = \`#version 300 es
  precision highp float;
  in vec3 vNorm;
  in vec3 vWorld;
  uniform vec3 uBase;
  uniform float uMetal;
  uniform float uRough;
  uniform vec3 uEmissive;
  uniform vec3 uEye;
  out vec4 fragColor;
  void main() {
    vec3 N = normalize(vNorm);
    vec3 V = normalize(uEye - vWorld);

    // Key warm studio light + cool rim fill + soft underside bounce
    vec3 L1 = normalize(vec3(-0.65, 0.95, 0.72));
    vec3 L2 = normalize(vec3(0.85, 0.35, -0.55));
    vec3 L3 = normalize(vec3(0.0, -0.7, 0.4));

    float diff1 = max(dot(N, L1), 0.0);
    float diff2 = max(dot(N, L2), 0.0);
    float diff3 = max(dot(N, L3), 0.0);

    vec3 H1 = normalize(L1 + V);
    vec3 H2 = normalize(L2 + V);
    float shininess = mix(96.0, 12.0, uRough);
    float spec1 = pow(max(dot(N, H1), 0.0), shininess) * mix(0.95, 0.18, uRough);
    float spec2 = pow(max(dot(N, H2), 0.0), shininess * 0.7) * 0.35;

    // Subtle fabric micro-weave shading on shell height
    float weave = 0.96 + 0.04 * sin(vWorld.y * 920.0);
    vec3 albedo = uBase * weave;

    vec3 ambient = albedo * (0.26 + 0.14 * max(N.y, 0.0));
    vec3 warmKey = vec3(1.06, 0.96, 0.85);
    vec3 rimCool = vec3(0.66, 0.74, 0.88);
    vec3 specCol = mix(vec3(1.0, 0.95, 0.88), albedo, uMetal);

    vec3 col = ambient
      + albedo * warmKey * diff1 * (1.0 - 0.55 * uMetal) * 0.92
      + albedo * rimCool * diff2 * 0.34
      + albedo * vec3(0.32, 0.22, 0.14) * diff3 * 0.25
      + specCol * warmKey * spec1
      + specCol * rimCool * spec2
      + uEmissive * 1.15;

    // Soft Fresnel edge highlight
    float fres = pow(1.0 - max(dot(N, V), 0.0), 3.2);
    col += vec3(0.95, 0.65, 0.30) * fres * 0.11;

    // ACES-like tone map + gamma
    col = col / (col + vec3(0.75)) * 1.28;
    col = pow(clamp(col, 0.0, 1.0), vec3(1.0 / 2.2));
    fragColor = vec4(col, 1.0);
  }\`;

  const compile = (type, src) => {
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    return s;
  };
  const prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, vsSrc));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fsSrc));
  gl.linkProgram(prog);
  gl.useProgram(prog);

  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.enable(gl.DEPTH_TEST);
  gl.clearColor(0, 0, 0, 0);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

  // Camera elevated 3/4 hero angle looking at the Ø96mm x 65mm cylinder (center y ~ 0.032m)
  const eye = [0.095, 0.125, 0.135];
  const center = [0.0, 0.031, 0.0];
  const view = mat4LookAt(eye, center, [0, 1, 0]);
  const proj = mat4Persp(34 * Math.PI / 180, canvas.width / canvas.height, 0.01, 2.0);
  const vp = mat4Mul(proj, view);
  const model = mat4Identity();

  gl.uniformMatrix4fv(gl.getUniformLocation(prog, 'uMVP'), false, vp);
  gl.uniformMatrix4fv(gl.getUniformLocation(prog, 'uModel'), false, model);
  gl.uniform3fv(gl.getUniformLocation(prog, 'uEye'), new Float32Array(eye));

  // Soft studio plinth disc underneath product
  const drawPart = (p) => {
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    const pb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, pb);
    gl.bufferData(gl.ARRAY_BUFFER, p.positions, gl.STATIC_DRAW);
    const aPos = gl.getAttribLocation(prog, 'aPos');
    gl.enableVertexAttribArray(aPos);
    gl.vertexAttribPointer(aPos, 3, gl.FLOAT, false, 0, 0);

    const nb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, nb);
    gl.bufferData(gl.ARRAY_BUFFER, p.normals, gl.STATIC_DRAW);
    const aNorm = gl.getAttribLocation(prog, 'aNorm');
    gl.enableVertexAttribArray(aNorm);
    gl.vertexAttribPointer(aNorm, 3, gl.FLOAT, false, 0, 0);

    const ib = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, p.indices, gl.STATIC_DRAW);

    gl.uniform3fv(gl.getUniformLocation(prog, 'uBase'), new Float32Array(p.baseColor.slice(0, 3)));
    gl.uniform1f(gl.getUniformLocation(prog, 'uMetal'), p.metallic);
    gl.uniform1f(gl.getUniformLocation(prog, 'uRough'), p.roughness);
    gl.uniform3fv(gl.getUniformLocation(prog, 'uEmissive'), new Float32Array(p.emissive));

    const idxType = p.indices instanceof Uint32Array ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT;
    gl.drawElements(gl.TRIANGLES, p.indices.length, idxType, 0);
  };

  for (const p of parts) drawPart(p);
  gl.finish();
  window.__RENDER_DONE = true;
} catch (err) {
  window.__RENDER_ERR = String(err && err.stack || err);
  window.__RENDER_DONE = true;
}
</script>
</body>
</html>`;

const browser = await chromium.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-dev-shm-usage', '--use-gl=angle', '--use-angle=swiftshader'],
});

try {
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } });
  await page.setContent(html, { waitUntil: 'load' });
  await page.waitForFunction(() => window.__RENDER_DONE === true, { timeout: 15000 });
  const renderErr = await page.evaluate(() => window.__RENDER_ERR);
  if (renderErr) {
    throw new Error(`WebGL render error: ${renderErr}`);
  }
  await page.screenshot({ path: OUT_PATH, type: 'png' });
  console.log(JSON.stringify({ ok: true, thumbnail: OUT_PATH, bytes: fs.statSync(OUT_PATH).size }, null, 2));
} finally {
  await browser.close();
}
