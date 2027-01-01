// Pure-TypeScript ITU-T T.81 Baseline JPEG Encoder + Simulated Nursery Camera Frame Generator
// Zero external dependencies; renders a live 320x180 nursery crib/pet scene with
// 940 nm monochrome night-vision, 2700K warm night-light glow, cry/bark alert ripple,
// and opaque coral-orange physical privacy shutter blade when shutterClosed=true.

import type { DeviceState } from "./db.js";

const ZIGZAG = [
  0, 1, 5, 6, 14, 15, 27, 28,
  2, 4, 7, 13, 16, 26, 29, 42,
  3, 8, 12, 17, 25, 30, 41, 43,
  9, 11, 18, 24, 31, 40, 44, 53,
  10, 19, 23, 32, 39, 45, 52, 54,
  20, 22, 33, 38, 46, 51, 55, 60,
  21, 34, 37, 47, 50, 56, 59, 61,
  35, 36, 48, 49, 57, 58, 62, 63,
];

const STD_Y_QT = [
  16, 11, 10, 16, 24, 40, 51, 61,
  12, 12, 14, 19, 26, 58, 60, 55,
  14, 13, 16, 24, 40, 57, 69, 56,
  14, 17, 22, 29, 51, 87, 80, 62,
  18, 22, 37, 56, 68, 109, 103, 77,
  24, 35, 55, 64, 81, 104, 113, 92,
  49, 64, 78, 87, 103, 121, 120, 101,
  72, 92, 95, 98, 112, 100, 103, 99,
];

const STD_UV_QT = [
  17, 18, 24, 47, 99, 99, 99, 99,
  18, 21, 26, 66, 99, 99, 99, 99,
  24, 26, 56, 99, 99, 99, 99, 99,
  47, 66, 99, 99, 99, 99, 99, 99,
  99, 99, 99, 99, 99, 99, 99, 99,
  99, 99, 99, 99, 99, 99, 99, 99,
  99, 99, 99, 99, 99, 99, 99, 99,
  99, 99, 99, 99, 99, 99, 99, 99,
];

const DC_LUM_BITS = [0, 1, 5, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0];
const DC_LUM_VALS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11];
const AC_LUM_BITS = [0, 2, 1, 3, 3, 2, 4, 3, 5, 5, 4, 4, 0, 0, 1, 125];
const AC_LUM_VALS = [
  0x01, 0x02, 0x03, 0x00, 0x04, 0x11, 0x05, 0x12, 0x21, 0x31, 0x41, 0x06, 0x13, 0x51, 0x61, 0x07,
  0x22, 0x71, 0x14, 0x32, 0x81, 0x91, 0xa1, 0x08, 0x23, 0x42, 0xb1, 0xc1, 0x15, 0x52, 0xd1, 0xf0,
  0x24, 0x33, 0x62, 0x72, 0x82, 0x09, 0x0a, 0x16, 0x17, 0x18, 0x19, 0x1a, 0x25, 0x26, 0x27, 0x28,
  0x29, 0x2a, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3a, 0x43, 0x44, 0x45, 0x46, 0x47, 0x48, 0x49,
  0x4a, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58, 0x59, 0x5a, 0x63, 0x64, 0x65, 0x66, 0x67, 0x68, 0x69,
  0x6a, 0x73, 0x74, 0x75, 0x76, 0x77, 0x78, 0x79, 0x7a, 0x83, 0x84, 0x85, 0x86, 0x87, 0x88, 0x89,
  0x8a, 0x92, 0x93, 0x94, 0x95, 0x96, 0x97, 0x98, 0x99, 0x9a, 0xa2, 0xa3, 0xa4, 0xa5, 0xa6, 0xa7,
  0xa8, 0xa9, 0xaa, 0xb2, 0xb3, 0xb4, 0xb5, 0xb6, 0xb7, 0xb8, 0xb9, 0xba, 0xc2, 0xc3, 0xc4, 0xc5,
  0xc6, 0xc7, 0xc8, 0xc9, 0xca, 0xd2, 0xd3, 0xd4, 0xd5, 0xd6, 0xd7, 0xd8, 0xd9, 0xda, 0xe1, 0xe2,
  0xe3, 0xe4, 0xe5, 0xe6, 0xe7, 0xe8, 0xe9, 0xea, 0xf1, 0xf2, 0xf3, 0xf4, 0xf5, 0xf6, 0xf7, 0xf8,
  0xf9, 0xfa,
];

const DC_CHR_BITS = [0, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0];
const DC_CHR_VALS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11];
const AC_CHR_BITS = [0, 2, 1, 2, 4, 4, 3, 4, 7, 5, 4, 4, 0, 1, 2, 119];
const AC_CHR_VALS = [
  0x00, 0x01, 0x02, 0x03, 0x11, 0x04, 0x05, 0x21, 0x31, 0x06, 0x12, 0x41, 0x51, 0x07, 0x61, 0x71,
  0x13, 0x22, 0x32, 0x81, 0x08, 0x14, 0x42, 0x91, 0xa1, 0xb1, 0xc1, 0x09, 0x23, 0x33, 0x52, 0xf0,
  0x15, 0x62, 0x72, 0xd1, 0x0a, 0x16, 0x24, 0x34, 0xe1, 0x25, 0xf1, 0x17, 0x18, 0x19, 0x1a, 0x26,
  0x27, 0x28, 0x29, 0x2a, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3a, 0x43, 0x44, 0x45, 0x46, 0x47, 0x48,
  0x49, 0x4a, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58, 0x59, 0x5a, 0x63, 0x64, 0x65, 0x66, 0x67, 0x68,
  0x69, 0x6a, 0x73, 0x74, 0x75, 0x76, 0x77, 0x78, 0x79, 0x7a, 0x82, 0x83, 0x84, 0x85, 0x86, 0x87,
  0x88, 0x89, 0x8a, 0x92, 0x93, 0x94, 0x95, 0x96, 0x97, 0x98, 0x99, 0x9a, 0xa2, 0xa3, 0xa4, 0xa5,
  0xa6, 0xa7, 0xa8, 0xa9, 0xaa, 0xb2, 0xb3, 0xb4, 0xb5, 0xb6, 0xb7, 0xb8, 0xb9, 0xba, 0xc2, 0xc3,
  0xc4, 0xc5, 0xc6, 0xc7, 0xc8, 0xc9, 0xca, 0xd2, 0xd3, 0xd4, 0xd5, 0xd6, 0xd7, 0xd8, 0xd9, 0xda,
  0xe2, 0xe3, 0xe4, 0xe5, 0xe6, 0xe7, 0xe8, 0xe9, 0xea, 0xf2, 0xf3, 0xf4, 0xf5, 0xf6, 0xf7, 0xf8,
  0xf9, 0xfa,
];

function buildHuffTable(bits: number[], vals: number[]): Array<[number, number]> {
  const table: Array<[number, number]> = new Array(256);
  let code = 0;
  let k = 0;
  for (let len = 1; len <= 16; len++) {
    for (let i = 0; i < bits[len - 1]; i++) {
      table[vals[k++]] = [code, len];
      code++;
    }
    code <<= 1;
  }
  return table;
}

const HT_DC_Y = buildHuffTable(DC_LUM_BITS, DC_LUM_VALS);
const HT_AC_Y = buildHuffTable(AC_LUM_BITS, AC_LUM_VALS);
const HT_DC_UV = buildHuffTable(DC_CHR_BITS, DC_CHR_VALS);
const HT_AC_UV = buildHuffTable(AC_CHR_BITS, AC_CHR_VALS);

// Precompute DCT cosine table (8x8)
const COS_TBL = new Float32Array(64);
for (let u = 0; u < 8; u++) {
  for (let x = 0; x < 8; x++) {
    COS_TBL[u * 8 + x] = Math.cos(((2 * x + 1) * u * Math.PI) / 16);
  }
}

function scaleQuant(base: number[], quality: number): number[] {
  const q = Math.max(10, Math.min(95, quality));
  const sf = q < 50 ? Math.floor(5000 / q) : 200 - q * 2;
  return base.map((v) => Math.max(1, Math.min(255, Math.floor((v * sf + 50) / 100))));
}

function fdct8x8(block: Float32Array, out: Float32Array): void {
  const tmp = new Float32Array(64);
  // Rows
  for (let y = 0; y < 8; y++) {
    const row = y * 8;
    for (let u = 0; u < 8; u++) {
      let sum = 0;
      const cu = u === 0 ? 0.35355339 : 0.5;
      const cOff = u * 8;
      for (let x = 0; x < 8; x++) {
        sum += block[row + x] * COS_TBL[cOff + x];
      }
      tmp[row + u] = cu * sum;
    }
  }
  // Cols
  for (let u = 0; u < 8; u++) {
    for (let v = 0; v < 8; v++) {
      let sum = 0;
      const cv = v === 0 ? 0.35355339 : 0.5;
      const cOff = v * 8;
      for (let y = 0; y < 8; y++) {
        sum += tmp[y * 8 + u] * COS_TBL[cOff + y];
      }
      out[v * 8 + u] = cv * sum;
    }
  }
}

export function encodeRgbToJpeg(rgb: Uint8Array, width: number, height: number, quality = 72): Buffer {
  const qY = scaleQuant(STD_Y_QT, quality);
  const qUV = scaleQuant(STD_UV_QT, quality);
  const out: number[] = [];

  const push16 = (v: number): void => {
    out.push((v >> 8) & 0xff, v & 0xff);
  };

  // SOI
  out.push(0xff, 0xd8);
  // APP0 JFIF
  out.push(0xff, 0xe0, 0x00, 0x10, 0x4a, 0x46, 0x49, 0x46, 0x00, 0x01, 0x01, 0x00, 0x00, 0x01, 0x00, 0x01, 0x00, 0x00);

  // DQT Y (id 0) & UV (id 1) in zigzag order
  const writeDqt = (id: number, qt: number[]): void => {
    out.push(0xff, 0xdb, 0x00, 0x43, id);
    const zz = new Array<number>(64);
    for (let i = 0; i < 64; i++) zz[ZIGZAG[i]] = qt[i];
    for (let i = 0; i < 64; i++) out.push(zz[i]);
  };
  writeDqt(0, qY);
  writeDqt(1, qUV);

  // SOF0 (Baseline DCT, 3 components 4:4:4)
  out.push(0xff, 0xc0, 0x00, 0x11, 0x08);
  push16(height);
  push16(width);
  out.push(0x03, 1, 0x11, 0, 2, 0x11, 1, 3, 0x11, 1);

  // DHT
  const writeDht = (clsId: number, bits: number[], vals: number[]): void => {
    out.push(0xff, 0xc4);
    push16(2 + 1 + 16 + vals.length);
    out.push(clsId);
    for (const b of bits) out.push(b);
    for (const v of vals) out.push(v);
  };
  writeDht(0x00, DC_LUM_BITS, DC_LUM_VALS);
  writeDht(0x10, AC_LUM_BITS, AC_LUM_VALS);
  writeDht(0x01, DC_CHR_BITS, DC_CHR_VALS);
  writeDht(0x11, AC_CHR_BITS, AC_CHR_VALS);

  // SOS
  out.push(0xff, 0xda, 0x00, 0x0c, 0x03, 1, 0x00, 2, 0x11, 3, 0x11, 0x00, 0x3f, 0x00);

  let bitBuf = 0;
  let bitCnt = 0;
  const writeBits = (code: number, len: number): void => {
    bitBuf = (bitBuf << len) | code;
    bitCnt += len;
    while (bitCnt >= 8) {
      bitCnt -= 8;
      const b = (bitBuf >> bitCnt) & 0xff;
      out.push(b);
      if (b === 0xff) out.push(0x00);
    }
  };

  const bitLenVal = (v: number): [number, number] => {
    if (v === 0) return [0, 0];
    const abs = v < 0 ? -v : v;
    const len = 32 - Math.clz32(abs);
    const bits = v < 0 ? v + ((1 << len) - 1) : v;
    return [len, bits];
  };

  const duY = new Float32Array(64);
  const duCb = new Float32Array(64);
  const duCr = new Float32Array(64);
  const dctOut = new Float32Array(64);
  const zzBuf = new Int32Array(64);

  const encodeDu = (
    du: Float32Array,
    qt: number[],
    prevDc: number,
    htDc: Array<[number, number]>,
    htAc: Array<[number, number]>
  ): number => {
    fdct8x8(du, dctOut);
    for (let i = 0; i < 64; i++) {
      zzBuf[ZIGZAG[i]] = Math.round(dctOut[i] / qt[i]);
    }
    const dc = zzBuf[0];
    const diff = dc - prevDc;
    const [dLen, dBits] = bitLenVal(diff);
    const [hCode, hLen] = htDc[dLen];
    writeBits(hCode, hLen);
    if (dLen > 0) writeBits(dBits, dLen);

    let end = 63;
    while (end > 0 && zzBuf[end] === 0) end--;
    if (end === 0) {
      const [eobC, eobL] = htAc[0x00];
      writeBits(eobC, eobL);
      return dc;
    }

    let i = 1;
    while (i <= end) {
      let zeros = 0;
      while (zzBuf[i] === 0 && i <= end) {
        zeros++;
        i++;
      }
      while (zeros >= 16) {
        const [zC, zL] = htAc[0xf0];
        writeBits(zC, zL);
        zeros -= 16;
      }
      const [vLen, vBits] = bitLenVal(zzBuf[i]);
      const sym = (zeros << 4) | vLen;
      const [aC, aL] = htAc[sym];
      writeBits(aC, aL);
      writeBits(vBits, vLen);
      i++;
    }
    if (end < 63) {
      const [eobC, eobL] = htAc[0x00];
      writeBits(eobC, eobL);
    }
    return dc;
  };

  let prevY = 0;
  let prevCb = 0;
  let prevCr = 0;

  for (let by = 0; by < height; by += 8) {
    for (let bx = 0; bx < width; bx += 8) {
      let p = 0;
      for (let dy = 0; dy < 8; dy++) {
        const py = Math.min(height - 1, by + dy);
        for (let dx = 0; dx < 8; dx++) {
          const px = Math.min(width - 1, bx + dx);
          const off = (py * width + px) * 3;
          const r = rgb[off];
          const g = rgb[off + 1];
          const b = rgb[off + 2];
          duY[p] = 0.299 * r + 0.587 * g + 0.114 * b - 128;
          duCb[p] = -0.168736 * r - 0.331264 * g + 0.5 * b;
          duCr[p] = 0.5 * r - 0.418688 * g - 0.081312 * b;
          p++;
        }
      }
      prevY = encodeDu(duY, qY, prevY, HT_DC_Y, HT_AC_Y);
      prevCb = encodeDu(duCb, qUV, prevCb, HT_DC_UV, HT_AC_UV);
      prevCr = encodeDu(duCr, qUV, prevCr, HT_DC_UV, HT_AC_UV);
    }
  }

  if (bitCnt > 0) {
    writeBits((1 << (8 - bitCnt)) - 1, 8 - bitCnt);
  }
  // EOI
  out.push(0xff, 0xd9);
  return Buffer.from(out);
}

/**
 * Render a 320x180 simulated nursery/pet camera frame directly into an RGB buffer
 * reflecting current DeviceState (shutterClosed, irActive, nightLightOn, activeAlertKind).
 */
export function renderSimulatedNurseryFrame(state: DeviceState, tick: number): Buffer {
  const W = 320;
  const H = 180;
  const rgb = new Uint8Array(W * H * 3);

  const setPx = (x: number, y: number, r: number, g: number, b: number): void => {
    if (x < 0 || x >= W || y < 0 || y >= H) return;
    const i = (y * W + x) * 3;
    rgb[i] = Math.max(0, Math.min(255, r | 0));
    rgb[i + 1] = Math.max(0, Math.min(255, g | 0));
    rgb[i + 2] = Math.max(0, Math.min(255, b | 0));
  };

  if (state.shutterClosed) {
    // Physical coral-orange privacy shutter blade covering the optical throat
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const diag = ((x + y) % 24) < 12 ? 1 : 0;
        const vignette = Math.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2));
        const base = Math.max(0.45, 1.0 - 0.42 * vignette);
        setPx(x, y, (44 + diag * 6) * base, (34 + diag * 4) * base, (32 + diag * 4) * base);
      }
    }
    // Centered coral shutter lock emblem
    for (let y = 66; y < 114; y++) {
      for (let x = 112; x < 208; x++) {
        const border = x < 115 || x >= 205 || y < 69 || y >= 111;
        if (border) setPx(x, y, 217, 89, 38);
        else setPx(x, y, 32, 24, 22);
      }
    }
    // Diagonal privacy slash bar inside emblem
    for (let t = -22; t <= 22; t++) {
      for (let w = -2; w <= 2; w++) {
        setPx(160 + t, 90 + Math.round(t * 0.65) + w, 235, 104, 52);
      }
    }
    return encodeRgbToJpeg(rgb, W, H, 76);
  }

  const nightVision = state.irActive;
  const lightBoost = state.nightLightOn ? (state.nightLightBrightness / 100) * 38 : 0;
  const breathe = Math.sin(tick * 0.25) * 2.2;
  const alertPulse = state.activeAlertKind === "cry" || state.activeAlertKind === "bark";

  // 1. Background nursery wall & soft floor gradient
  for (let y = 0; y < H; y++) {
    const wallFrac = y < 122 ? y / 122 : 1;
    for (let x = 0; x < W; x++) {
      const distHalo = Math.hypot(x - 270, y - 34);
      const glow = state.nightLightOn ? Math.max(0, 1 - distHalo / 170) * lightBoost : 0;
      let r: number;
      let g: number;
      let b: number;
      if (y < 122) {
        r = 26 + wallFrac * 18 + glow * 1.1;
        g = 30 + wallFrac * 20 + glow * 0.85;
        b = 34 + wallFrac * 16 + glow * 0.45;
      } else {
        r = 20 + glow * 0.6;
        g = 22 + glow * 0.5;
        b = 24 + glow * 0.3;
      }
      if (nightVision) {
        const lum = 0.299 * r + 0.587 * g + 0.114 * b + 14;
        setPx(x, y, lum * 0.92, lum * 1.0, lum * 0.94);
      } else {
        setPx(x, y, r + 16, g + 14, b + 10);
      }
    }
  }

  // 2. Wooden crib silhouette (centered left-middle)
  const drawRect = (x0: number, y0: number, x1: number, y1: number, r: number, g: number, b: number): void => {
    for (let y = Math.round(y0); y < Math.round(y1); y++) {
      for (let x = Math.round(x0); x < Math.round(x1); x++) {
        if (nightVision) {
          const lum = 0.299 * r + 0.587 * g + 0.114 * b;
          setPx(x, y, lum * 0.92, lum, lum * 0.95);
        } else {
          setPx(x, y, r, g, b);
        }
      }
    }
  };

  // Mattress & blanket
  drawRect(48, 92, 214, 134, 178, 188, 196);
  // Sleeping baby swaddle oval (with subtle breathing motion)
  const cx = 130;
  const cy = 104 + breathe * 0.45;
  for (let y = 78; y < 126; y++) {
    for (let x = 78; x < 186; x++) {
      const dx = (x - cx) / 42;
      const dy = (y - cy) / (15 + breathe * 0.4);
      if (dx * dx + dy * dy <= 1.0) {
        const shade = 0.85 + 0.15 * (1 - dy);
        drawRect(x, y, x + 1, y + 1, 132 * shade, 178 * shade, 168 * shade);
      }
      // Baby head oval
      const hdx = (x - 94) / 14;
      const hdy = (y - (98 + breathe * 0.2)) / 13;
      if (hdx * hdx + hdy * hdy <= 1.0) {
        drawRect(x, y, x + 1, y + 1, 215, 192, 174);
      }
    }
  }

  // Crib wooden frame & vertical slats
  drawRect(42, 62, 220, 68, 128, 108, 86);
  drawRect(42, 132, 220, 140, 118, 98, 78);
  drawRect(42, 62, 48, 152, 122, 102, 82);
  drawRect(214, 62, 220, 152, 122, 102, 82);
  for (let sx = 62; sx <= 198; sx += 17) {
    drawRect(sx, 68, sx + 4, 132, 112, 95, 76);
  }

  // 3. Curled sleeping pet silhouette on rug (bottom-right)
  const petBob = Math.sin(tick * 0.35 + 1.2) * 1.4;
  for (let y = 132; y < 168; y++) {
    for (let x = 232; x < 294; x++) {
      const dx = (x - 263) / 24;
      const dy = (y - (150 + petBob * 0.4)) / 12;
      if (dx * dx + dy * dy <= 1.0) {
        drawRect(x, y, x + 1, y + 1, 145, 118, 92);
      }
    }
  }

  // 4. Live acoustic alert pulse frame border (coral-amber pulse on cry/bark)
  if (alertPulse) {
    const pulse = (tick % 4) < 2;
    const ar = state.activeAlertKind === "cry" ? 217 : 250;
    const ag = state.activeAlertKind === "cry" ? 89 : 178;
    const ab = state.activeAlertKind === "cry" ? 38 : 25;
    if (pulse) {
      for (let t = 0; t < 3; t++) {
        for (let x = 0; x < W; x++) {
          setPx(x, t, ar, ag, ab);
          setPx(x, H - 1 - t, ar, ag, ab);
        }
        for (let y = 0; y < H; y++) {
          setPx(t, y, ar, ag, ab);
          setPx(W - 1 - t, y, ar, ag, ab);
        }
      }
    }
  }

  // 5. Subtle live blinking LAN indicator dot (top-left)
  const dotR = (tick % 6) < 4 ? 25 : 14;
  const dotG = (tick % 6) < 4 ? 195 : 95;
  const dotB = (tick % 6) < 4 ? 120 : 65;
  for (let y = 10; y < 16; y++) {
    for (let x = 12; x < 18; x++) {
      setPx(x, y, dotR, dotG, dotB);
    }
  }

  return encodeRgbToJpeg(rgb, W, H, 74);
}
