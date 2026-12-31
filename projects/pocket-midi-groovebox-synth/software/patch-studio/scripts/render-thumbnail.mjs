/**
 * PocketSynth Studio Thumbnail Renderer (1600x900 16:9 PNG)
 * Loads the REAL generated `hardware/enclosure/pocketsynth-assembly.glb` (glTF 2.0 binary)
 * into a self-contained WebGL2 PBR renderer inside headless Chromium to produce a clean,
 * studio-lit product hero image at `output/thumbnail.png`.
 */
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../../..");
const JOB_DIR = path.resolve(REPO_ROOT, "../..");
const GLB_PATH = path.join(REPO_ROOT, "hardware/enclosure/pocketsynth-assembly.glb");
const OUT_PNG = path.join(JOB_DIR, "output/thumbnail.png");

const glbBase64 = fs.readFileSync(GLB_PATH).toString("base64");

const html = `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1600px; height: 900px; overflow: hidden;
    background: radial-gradient(ellipse at 58% 46%, #1e2736 0%, #10151e 58%, #090c12 100%);
    font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    color: #eef3fa;
    position: relative;
  }
  .grid-bg {
    position: absolute; inset: 0;
    background-image:
      linear-gradient(rgba(40,231,197,0.045) 1px, transparent 1px),
      linear-gradient(90deg, rgba(40,231,197,0.045) 1px, transparent 1px);
    background-size: 48px 48px;
    mask-image: radial-gradient(circle at 60% 50%, rgba(0,0,0,0.9), transparent 78%);
  }
  .glow {
    position: absolute; width: 780px; height: 480px;
    right: 60px; top: 190px; border-radius: 50%;
    background: radial-gradient(circle, rgba(40,231,197,0.16) 0%, rgba(255,90,54,0.08) 45%, transparent 72%);
    filter: blur(28px);
  }
  #gl {
    position: absolute; right: 20px; top: 10px; width: 1020px; height: 780px;
  }
  .left-copy {
    position: absolute; left: 64px; top: 96px; width: 496px; z-index: 2;
    display: flex; flex-direction: column; gap: 22px;
  }
  .eyebrow {
    display: inline-flex; align-items: center; gap: 10px;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 14px; letter-spacing: 0.16em; text-transform: uppercase;
    color: #28e7c5;
  }
  .eyebrow .dot {
    width: 10px; height: 10px; border-radius: 50%; background: #ff5a36;
    box-shadow: 0 0 12px #ff5a36;
  }
  h1 {
    font-size: 64px; line-height: 1.02; font-weight: 800; letter-spacing: -0.02em;
    background: linear-gradient(135deg, #ffffff 0%, #c6d6ea 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  }
  .tagline {
    font-size: 22px; line-height: 1.45; color: #a7b4c7; font-weight: 400;
  }
  .specs {
    display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 8px;
  }
  .spec-card {
    background: rgba(24, 30, 42, 0.78);
    border: 1px solid rgba(114, 134, 165, 0.25);
    border-radius: 12px; padding: 14px 16px;
    backdrop-filter: blur(8px);
  }
  .spec-k {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 11px; letter-spacing: 0.12em; color: #7f8ea6;
  }
  .spec-v {
    margin-top: 4px; font-size: 17px; font-weight: 700; color: #eef3fa;
  }
  .spec-v.accent { color: #28e7c5; }
  .footer-bar {
    position: absolute; left: 74px; bottom: 54px; right: 74px; z-index: 2;
    display: flex; justify-content: space-between; align-items: center;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 14px; color: #7d8ca3;
    border-top: 1px solid rgba(120, 140, 170, 0.18);
    padding-top: 18px;
  }
  .pills { display: flex; gap: 10px; }
  .pill {
    padding: 5px 12px; border-radius: 999px;
    background: rgba(40, 231, 197, 0.10);
    border: 1px solid rgba(40, 231, 197, 0.35);
    color: #28e7c5; font-size: 12px; font-weight: 600;
  }
  .pill.warm {
    background: rgba(255, 173, 51, 0.12);
    border-color: rgba(255, 173, 51, 0.4);
    color: #ffad33;
  }
</style>
</head>
<body>
  <div class="grid-bg"></div>
  <div class="glow"></div>
  <canvas id="gl" width="2240" height="1800"></canvas>

  <div class="left-copy">
    <div class="eyebrow"><span class="dot"></span>CREATIVE GUILD · OPEN HARDWARE</div>
    <h1>PocketSynth</h1>
    <p class="tagline">Open-Source 4-Track Pocket Groovebox &amp; Polyphonic MIDI Synthesizer</p>
    <div class="specs">
      <div class="spec-card">
        <div class="spec-k">FORM FACTOR</div>
        <div class="spec-v">125 × 72 mm PCB</div>
      </div>
      <div class="spec-card">
        <div class="spec-k">MCU + AUDIO DAC</div>
        <div class="spec-v accent">ESP32-S3 + PCM5102A</div>
      </div>
      <div class="spec-card">
        <div class="spec-k">SYNTH ENGINE</div>
        <div class="spec-v">Drums · FM · Lead · 4V Chord</div>
      </div>
      <div class="spec-card">
        <div class="spec-k">INTERFACE</div>
        <div class="spec-v">16 Keys · 1.3&quot; OLED · USB-MIDI</div>
      </div>
    </div>
  </div>

  <div class="footer-bar">
    <span>MIT LICENSE · KiCad 8 + ESP-IDF DSP + WebAudio/WebMIDI Studio + 3D STL/GLB</span>
    <div class="pills">
      <span class="pill">4-TRACK 16-STEP</span>
      <span class="pill warm">MAX97220 AMP</span>
      <span class="pill">100% OPEN SOURCE</span>
    </div>
  </div>

  <script>
    window.__RENDER_DONE = false;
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
      const draws = [];
      for (const mesh of gltf.meshes) {
        for (const prim of mesh.primitives) {
          const posAcc = gltf.accessors[prim.attributes.POSITION];
          const normAcc = gltf.accessors[prim.attributes.NORMAL];
          const posBv = gltf.bufferViews[posAcc.bufferView];
          const normBv = gltf.bufferViews[normAcc.bufferView];
          const pos = new Float32Array(binBuf, posBv.byteOffset || 0, posAcc.count * 3);
          const norm = new Float32Array(binBuf, normBv.byteOffset || 0, normAcc.count * 3);
          const mat = gltf.materials[prim.material];
          draws.push({
            pos, norm, count: posAcc.count,
            color: mat.pbrMetallicRoughness.baseColorFactor,
            metallic: mat.pbrMetallicRoughness.metallicFactor ?? 0,
            roughness: mat.pbrMetallicRoughness.roughnessFactor ?? 0.5,
            emissive: mat.emissiveFactor || [0, 0, 0],
          });
        }
      }
      return draws;
    }

    function mat4Perspective(fovRad, aspect, near, far) {
      const f = 1 / Math.tan(fovRad / 2);
      const nf = 1 / (near - far);
      return new Float32Array([
        f / aspect, 0, 0, 0,
        0, f, 0, 0,
        0, 0, (far + near) * nf, -1,
        0, 0, 2 * far * near * nf, 0,
      ]);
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

    function mat4LookAt(eye, target, up) {
      const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
      const norm = (v) => { const l = Math.hypot(...v); return v.map(x => x / l); };
      const cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
      const dot = (a, b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
      const z = norm(sub(eye, target));
      const x = norm(cross(up, z));
      const y = cross(z, x);
      return new Float32Array([
        x[0], y[0], z[0], 0,
        x[1], y[1], z[1], 0,
        x[2], y[2], z[2], 0,
        -dot(x, eye), -dot(y, eye), -dot(z, eye), 1,
      ]);
    }

    function mat4RotY(rad) {
      const c = Math.cos(rad), s = Math.sin(rad);
      return new Float32Array([c,0,-s,0, 0,1,0,0, s,0,c,0, 0,0,0,1]);
    }
    function mat4RotX(rad) {
      const c = Math.cos(rad), s = Math.sin(rad);
      return new Float32Array([1,0,0,0, 0,c,s,0, 0,-s,c,0, 0,0,0,1]);
    }

    const canvas = document.getElementById("gl");
    const gl = canvas.getContext("webgl2", { antialias: true, alpha: true, preserveDrawingBuffer: true });
    if (!gl) throw new Error("WebGL2 unavailable");

    const vs = \`#version 300 es
      layout(location=0) in vec3 aPos;
      layout(location=1) in vec3 aNorm;
      uniform mat4 uMVP;
      uniform mat4 uModel;
      out vec3 vNorm;
      out vec3 vWorld;
      void main() {
        vec4 w = uModel * vec4(aPos, 1.0);
        vWorld = w.xyz;
        vNorm = normalize(mat3(uModel) * aNorm);
        gl_Position = uMVP * vec4(aPos, 1.0);
      }\`;

    const fs = \`#version 300 es
      precision highp float;
      in vec3 vNorm;
      in vec3 vWorld;
      uniform vec3 uCamPos;
      uniform vec4 uColor;
      uniform float uMetallic;
      uniform float uRoughness;
      uniform vec3 uEmissive;
      out vec4 outColor;

      vec3 lightContrib(vec3 N, vec3 V, vec3 L, vec3 lcol, vec3 base, float met, float rough) {
        vec3 H = normalize(L + V);
        float ndl = max(dot(N, L), 0.0);
        float ndh = max(dot(N, H), 0.0);
        float specPow = mix(120.0, 12.0, rough);
        float spec = pow(ndh, specPow) * mix(0.35, 1.25, met);
        vec3 diff = base * (1.0 - met * 0.65) * ndl;
        vec3 specCol = mix(vec3(1.0), base, met) * spec;
        return (diff + specCol) * lcol;
      }

      void main() {
        vec3 N = normalize(vNorm);
        vec3 V = normalize(uCamPos - vWorld);
        // Proper linear-space PBR base color for rich anodized charcoal & vibrant accents
        vec3 base = pow(max(uColor.rgb, vec3(0.001)), vec3(2.2));

        vec3 amb = base * mix(vec3(0.16, 0.20, 0.28), vec3(0.32, 0.38, 0.48), N.y * 0.5 + 0.5);
        vec3 col = amb;
        col += lightContrib(N, V, normalize(vec3(-0.55, 1.15, 0.85)), vec3(1.55, 1.50, 1.44), base, uMetallic, uRoughness);
        col += lightContrib(N, V, normalize(vec3(0.95, 0.60, -0.45)), vec3(0.45, 0.92, 1.05), base, uMetallic, uRoughness);
        col += lightContrib(N, V, normalize(vec3(-0.35, 0.35, -0.95)), vec3(0.75, 0.42, 0.32), base, uMetallic, uRoughness);
        col += pow(max(uEmissive, vec3(0.0)), vec3(1.6)) * 2.2;

        // Filmic ACES-like tone map + sRGB gamma
        col = (col * (2.51 * col + 0.03)) / (col * (2.43 * col + 0.59) + 0.14);
        col = pow(clamp(col, 0.0, 1.0), vec3(1.0 / 2.2));
        outColor = vec4(col, 1.0);
      }\`;

    function compile(type, src) {
      const s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      return s;
    }
    const prog = gl.createProgram();
    gl.attachShader(prog, compile(gl.VERTEX_SHADER, vs));
    gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fs));
    gl.linkProgram(prog);
    gl.useProgram(prog);

    const draws = parseGlb("${glbBase64}");
    const camPos = [0.024, 0.215, 0.205];
    const target = [0.002, -0.002, 0.002];
    const proj = mat4Perspective(31 * Math.PI / 180, canvas.width / canvas.height, 0.01, 2.0);
    const view = mat4LookAt(camPos, target, [0, 1, 0]);
    const model = mat4Mul(mat4RotY(-0.26), mat4RotX(0.05));
    const mvp = mat4Mul(proj, mat4Mul(view, model));

    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.enable(gl.DEPTH_TEST);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

    gl.uniformMatrix4fv(gl.getUniformLocation(prog, "uMVP"), false, mvp);
    gl.uniformMatrix4fv(gl.getUniformLocation(prog, "uModel"), false, model);
    gl.uniform3fv(gl.getUniformLocation(prog, "uCamPos"), new Float32Array(camPos));

    for (const d of draws) {
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);
      const pb = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, pb);
      gl.bufferData(gl.ARRAY_BUFFER, d.pos, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);

      const nb = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, nb);
      gl.bufferData(gl.ARRAY_BUFFER, d.norm, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);

      gl.uniform4fv(gl.getUniformLocation(prog, "uColor"), new Float32Array(d.color));
      gl.uniform1f(gl.getUniformLocation(prog, "uMetallic"), d.metallic);
      gl.uniform1f(gl.getUniformLocation(prog, "uRoughness"), d.roughness);
      gl.uniform3fv(gl.getUniformLocation(prog, "uEmissive"), new Float32Array(d.emissive));
      gl.drawArrays(gl.TRIANGLES, 0, d.count);
    }
    window.__RENDER_DONE = true;
  </script>
</body>
</html>`;

const browser = await chromium.launch({
  headless: true,
  args: [
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--enable-webgl",
    "--use-gl=angle",
    "--use-angle=swiftshader",
    "--enable-unsafe-swiftshader",
  ],
});

try {
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  await page.setContent(html, { waitUntil: "load" });
  await page.waitForFunction(() => window.__RENDER_DONE === true, { timeout: 15000 });
  if (errs.length) throw new Error("Thumbnail render pageerror: " + errs.join("; "));
  fs.mkdirSync(path.dirname(OUT_PNG), { recursive: true });
  await page.screenshot({ path: OUT_PNG, type: "png" });
  console.log(`Rendered studio 3D thumbnail (${fs.statSync(OUT_PNG).size} bytes) -> ${OUT_PNG}`);
} finally {
  await browser.close();
}
