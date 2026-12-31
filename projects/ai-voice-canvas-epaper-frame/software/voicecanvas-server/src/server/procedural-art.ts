import crypto from 'node:crypto';
import { EPD_HEIGHT, EPD_WIDTH } from '../shared/epd-palette.js';
import type { ProceduralStyle } from '../shared/types.js';
import type { RgbaImage } from './dither.js';

/**
 * Zero-dependency deterministic procedural art engine (800x480) designed specifically
 * to showcase high-contrast 6-color E-Paper aesthetics out of the box (no API keys required).
 */

function createRng(seedStr: string): () => number {
  const hash = crypto.createHash('sha256').update(seedStr).digest();
  let s0 = hash.readUInt32LE(0) || 0x12345678;
  let s1 = hash.readUInt32LE(4) || 0x9abcdef0;
  let s2 = hash.readUInt32LE(8) || 0x2468ace1;
  let s3 = hash.readUInt32LE(12) || 0x13579bdf;

  return () => {
    const t = (s1 << 9) | 0;
    let r = (s1 * 5) | 0;
    r = ((r << 7) | (r >>> 25)) * 9;
    s2 ^= s0;
    s3 ^= s1;
    s1 ^= s2;
    s0 ^= s3;
    s2 ^= t;
    s3 = (s3 << 11) | (s3 >>> 21);
    return (r >>> 0) / 4294967296;
  };
}

function makeValueNoise(rng: () => number, size = 64): (x: number, y: number) => number {
  const grid = new Float32Array(size * size);
  for (let i = 0; i < grid.length; i++) grid[i] = rng();
  const smooth = (t: number) => t * t * (3 - 2 * t);
  return (x: number, y: number) => {
    const xi = Math.floor(x);
    const yi = Math.floor(y);
    const fx = smooth(x - xi);
    const fy = smooth(y - yi);
    const x0 = ((xi % size) + size) % size;
    const x1 = (x0 + 1) % size;
    const y0 = ((yi % size) + size) % size;
    const y1 = (y0 + 1) % size;
    const a = grid[y0 * size + x0];
    const b = grid[y0 * size + x1];
    const c = grid[y1 * size + x0];
    const d = grid[y1 * size + x1];
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy;
  };
}

function fbm(noise: (x: number, y: number) => number, x: number, y: number, octaves = 4): number {
  let amp = 0.5;
  let freq = 1;
  let sum = 0;
  let norm = 0;
  for (let i = 0; i < octaves; i++) {
    sum += noise(x * freq, y * freq) * amp;
    norm += amp;
    amp *= 0.5;
    freq *= 2.02;
  }
  return sum / norm;
}

function blendPixel(
  data: Uint8Array,
  w: number,
  h: number,
  x: number,
  y: number,
  r: number,
  g: number,
  b: number,
  alpha = 1,
): void {
  const xi = Math.round(x);
  const yi = Math.round(y);
  if (xi < 0 || xi >= w || yi < 0 || yi >= h || alpha <= 0) return;
  const i = (yi * w + xi) * 4;
  const a = Math.min(1, alpha);
  data[i] = Math.round(data[i] * (1 - a) + r * a);
  data[i + 1] = Math.round(data[i + 1] * (1 - a) + g * a);
  data[i + 2] = Math.round(data[i + 2] * (1 - a) + b * a);
  data[i + 3] = 255;
}

function drawDisc(
  data: Uint8Array,
  w: number,
  h: number,
  cx: number,
  cy: number,
  radius: number,
  rgb: [number, number, number],
  alpha = 1,
): void {
  const minX = Math.max(0, Math.floor(cx - radius - 1));
  const maxX = Math.min(w - 1, Math.ceil(cx + radius + 1));
  const minY = Math.max(0, Math.floor(cy - radius - 1));
  const maxY = Math.min(h - 1, Math.ceil(cy + radius + 1));
  for (let y = minY; y <= maxY; y++) {
    for (let x = minX; x <= maxX; x++) {
      const dist = Math.hypot(x - cx, y - cy);
      if (dist <= radius + 0.8) {
        const edge = dist <= radius - 0.5 ? 1 : Math.max(0, (radius + 0.8 - dist) / 1.3);
        blendPixel(data, w, h, x, y, rgb[0], rgb[1], rgb[2], alpha * edge);
      }
    }
  }
}

function drawLine(
  data: Uint8Array,
  w: number,
  h: number,
  x0: number,
  y0: number,
  x1: number,
  y1: number,
  thickness: number,
  rgb: [number, number, number],
  alpha = 1,
): void {
  const steps = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) * 1.5));
  for (let s = 0; s <= steps; s++) {
    const t = s / steps;
    drawDisc(data, w, h, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thickness / 2, rgb, alpha);
  }
}

export function resolveStyleFromPrompt(prompt: string, requested: ProceduralStyle): Exclude<ProceduralStyle, 'auto'> {
  if (requested !== 'auto') return requested;
  const p = prompt.toLowerCase();
  if (/bauhaus|geometric|minimal|abstract|modern|包豪斯|几何|极简|抽象/.test(p)) return 'bauhaus';
  if (/star|night|cosmos|moon|galaxy|aurora|星空|夜|宇宙|月亮|极光/.test(p)) return 'nocturne-cosmos';
  if (/flower|leaf|bamboo|forest|botanical|garden|pine|花|竹|植物|森林|松|叶/.test(p)) return 'botanical-woodblock';
  if (/sunset|wave|ukiyo|ocean|sea|sun|autumn|red|落日|海浪|浮世绘|晚霞|夕阳|红日/.test(p)) return 'ukiyo-sunset';
  return 'ink-wash';
}

export function generateProceduralArtwork(
  prompt: string,
  requestedStyle: ProceduralStyle = 'auto',
  width = EPD_WIDTH,
  height = EPD_HEIGHT,
): { image: RgbaImage; resolvedStyle: Exclude<ProceduralStyle, 'auto'> } {
  const resolvedStyle = resolveStyleFromPrompt(prompt, requestedStyle);
  const rng = createRng(`${resolvedStyle}::${prompt.trim() || 'VoiceCanvas'}`);
  const noise = makeValueNoise(rng, 64);
  const data = new Uint8Array(width * height * 4);

  // Fill warm museum paper base
  const fillGradient = (top: [number, number, number], bot: [number, number, number], grain = 7) => {
    for (let y = 0; y < height; y++) {
      const t = y / (height - 1);
      const r0 = top[0] + (bot[0] - top[0]) * t;
      const g0 = top[1] + (bot[1] - top[1]) * t;
      const b0 = top[2] + (bot[2] - top[2]) * t;
      for (let x = 0; x < width; x++) {
        const gNoise = (noise(x * 0.12, y * 0.12) - 0.5) * grain;
        const i = (y * width + x) * 4;
        data[i] = Math.max(0, Math.min(255, Math.round(r0 + gNoise)));
        data[i + 1] = Math.max(0, Math.min(255, Math.round(g0 + gNoise)));
        data[i + 2] = Math.max(0, Math.min(255, Math.round(b0 + gNoise)));
        data[i + 3] = 255;
      }
    }
  };

  if (resolvedStyle === 'ink-wash') {
    fillGradient([246, 241, 228], [228, 226, 214], 9);

    // Vermilion seal sun
    const sunX = width * (0.58 + rng() * 0.2);
    const sunY = height * (0.24 + rng() * 0.14);
    const sunR = 38 + rng() * 20;
    drawDisc(data, width, height, sunX, sunY, sunR, [202, 42, 32], 0.96);

    // 5 atmospheric ink-wash mountain layers
    const layers: Array<{ baseY: number; amp: number; freq: number; col: [number, number, number]; mist: number }> = [
      { baseY: height * 0.44, amp: 88, freq: 0.0045, col: [145, 166, 174], mist: 0.45 },
      { baseY: height * 0.53, amp: 95, freq: 0.006, col: [98, 128, 142], mist: 0.35 },
      { baseY: height * 0.62, amp: 82, freq: 0.008, col: [56, 86, 102], mist: 0.26 },
      { baseY: height * 0.72, amp: 66, freq: 0.011, col: [32, 54, 66], mist: 0.15 },
    ];
    for (let li = 0; li < layers.length; li++) {
      const L = layers[li];
      const phase = rng() * 50;
      for (let x = 0; x < width; x++) {
        const ridge =
          L.baseY -
          (fbm(noise, x * L.freq + phase, li * 7.3, 4) - 0.35) * L.amp -
          Math.sin((x / width) * Math.PI * (1.2 + li * 0.5) + phase) * 24;
        const yStart = Math.max(0, Math.floor(ridge));
        const yWater = Math.floor(height * 0.77);
        for (let y = yStart; y < yWater; y++) {
          const depthT = Math.min(1, (y - yStart) / 95);
          const mistA = 1 - depthT * L.mist;
          blendPixel(data, width, height, x, y, L.col[0], L.col[1], L.col[2], mistA * 0.94);
        }
      }
    }

    // Calm water surface with vermilion reflection & dark shoreline
    const waterY = Math.floor(height * 0.76);
    for (let y = waterY; y < height; y++) {
      const t = (y - waterY) / (height - waterY);
      for (let x = 0; x < width; x++) {
        const ripple = Math.sin(y * 0.55 + noise(x * 0.05, y * 0.2) * 5) * 0.5 + 0.5;
        const r = Math.round(218 - t * 28 + ripple * 12);
        const g = Math.round(220 - t * 22 + ripple * 10);
        const b = Math.round(212 - t * 14 + ripple * 12);
        blendPixel(data, width, height, x, y, r, g, b, 0.92);
        if (Math.abs(x - sunX) < sunR * (0.75 + t * 0.5) && ripple > 0.62) {
          blendPixel(data, width, height, x, y, 208, 62, 42, 0.38 * (1 - t * 0.6));
        }
      }
    }

    // Silhouette sampan boat + red straw hat
    const bx = width * (0.36 + rng() * 0.22);
    const by = waterY + 34;
    drawLine(data, width, height, bx - 28, by, bx + 28, by, 4, [24, 30, 34], 0.95);
    drawLine(data, width, height, bx - 22, by + 3, bx + 22, by + 3, 3, [24, 30, 34], 0.95);
    drawLine(data, width, height, bx - 4, by - 2, bx - 4, by - 14, 3, [24, 30, 34], 0.95);
    drawLine(data, width, height, bx - 12, by - 14, bx + 4, by - 14, 3.5, [196, 44, 32], 0.98);

    // Distant flock of birds
    const birdBaseX = width * 0.34;
    const birdBaseY = height * 0.22;
    for (let b = 0; b < 6; b++) {
      const fx = birdBaseX + b * 17 + rng() * 8;
      const fy = birdBaseY + Math.sin(b * 1.1) * 14;
      drawLine(data, width, height, fx - 5, fy - 2, fx, fy + 1, 1.8, [30, 34, 38], 0.85);
      drawLine(data, width, height, fx, fy + 1, fx + 5, fy - 2, 1.8, [30, 34, 38], 0.85);
    }
  } else if (resolvedStyle === 'ukiyo-sunset') {
    fillGradient([242, 224, 178], [234, 178, 86], 8);
    // Bold woodblock sun + golden halo rings
    const sx = width * (0.48 + (rng() - 0.5) * 0.25);
    const sy = height * 0.36;
    drawDisc(data, width, height, sx, sy, 120, [244, 212, 82], 0.55);
    drawDisc(data, width, height, sx, sy, 76, [206, 42, 34], 0.98);

    // Indigo stylized mountain peak
    const peakX = width * (sx > width * 0.5 ? 0.3 : 0.72);
    for (let y = Math.floor(height * 0.34); y < Math.floor(height * 0.68); y++) {
      const hFrac = (y - height * 0.34) / (height * 0.34);
      const halfW = 14 + Math.pow(hFrac, 1.35) * 230;
      for (let x = Math.max(0, Math.floor(peakX - halfW)); x <= Math.min(width - 1, Math.ceil(peakX + halfW)); x++) {
        const isSnow = hFrac < 0.28 + Math.sin(x * 0.14) * 0.04;
        const col: [number, number, number] = isSnow ? [246, 244, 236] : [32, 68, 134];
        blendPixel(data, width, height, x, y, col[0], col[1], col[2], 0.96);
      }
    }

    // Layered Prussian-blue woodblock ocean waves with white foam crests
    for (let wIdx = 0; wIdx < 5; wIdx++) {
      const baseY = height * (0.62 + wIdx * 0.075);
      const col: [number, number, number] = wIdx % 2 === 0 ? [28, 66, 136] : [20, 42, 88];
      const phase = rng() * 10;
      for (let x = 0; x < width; x++) {
        const crest = baseY + Math.sin(x * 0.022 + phase) * 18 + Math.cos(x * 0.055 - phase) * 8;
        const ys = Math.floor(crest);
        for (let y = ys; y < height; y++) {
          const isFoam = y - ys < 4;
          blendPixel(
            data,
            width,
            height,
            x,
            y,
            isFoam ? 246 : col[0],
            isFoam ? 242 : col[1],
            isFoam ? 232 : col[2],
            isFoam ? 0.95 : 0.96,
          );
        }
      }
    }
  } else if (resolvedStyle === 'bauhaus') {
    fillGradient([242, 236, 220], [234, 226, 208], 10);
    // Bold geometric primary color blocks tuned to Spectra 6
    const palette: Array<[number, number, number]> = [
      [196, 44, 34],
      [34, 78, 152],
      [232, 196, 36],
      [38, 118, 64],
      [26, 26, 28],
    ];

    // Background architectural grid lines
    for (let x = 80; x < width; x += 120) {
      drawLine(data, width, height, x, 24, x, height - 24, 2, [42, 40, 38], 0.35);
    }
    for (let y = 80; y < height; y += 120) {
      drawLine(data, width, height, 24, y, width - 24, y, 2, [42, 40, 38], 0.35);
    }

    // Large Bauhaus circle
    const c1 = palette[Math.floor(rng() * 3)];
    drawDisc(data, width, height, width * (0.3 + rng() * 0.15), height * 0.46, 128, c1, 0.95);

    // Intersecting rectangle
    const rx = Math.floor(width * 0.42);
    const ry = Math.floor(height * 0.22);
    const rw = Math.floor(170 + rng() * 90);
    const rh = Math.floor(210 + rng() * 80);
    const c2 = palette[(Math.floor(rng() * 3) + 1) % 4];
    for (let y = ry; y < Math.min(height - 30, ry + rh); y++) {
      for (let x = rx; x < Math.min(width - 30, rx + rw); x++) {
        blendPixel(data, width, height, x, y, c2[0], c2[1], c2[2], 0.92);
      }
    }

    // Accent disc + diagonal modernist bars
    drawDisc(data, width, height, width * 0.72, height * 0.34, 62, [234, 198, 36], 0.96);
    drawDisc(data, width, height, width * 0.22, height * 0.74, 42, [24, 24, 26], 0.96);
    drawLine(data, width, height, 90, height - 70, width - 90, 95, 10, [24, 24, 26], 0.95);
    drawLine(data, width, height, 110, height - 50, width - 70, 115, 4, [196, 44, 34], 0.95);
  } else if (resolvedStyle === 'botanical-woodblock') {
    fillGradient([244, 240, 226], [230, 228, 212], 8);
    // Warm golden background medallion
    drawDisc(data, width, height, width * 0.52, height * 0.45, 155, [236, 206, 78], 0.85);

    // Elegant botanical stems & lush forest-green leaves + vermilion berries
    const stems = 3;
    for (let s = 0; s < stems; s++) {
      const x0 = width * (0.28 + s * 0.22);
      const y0 = height - 20;
      const x1 = x0 + (rng() - 0.5) * 160;
      const y1 = 75 + rng() * 65;
      drawLine(data, width, height, x0, y0, x1, y1, 5, [30, 62, 42], 0.96);

      for (let k = 1; k <= 7; k++) {
        const t = k / 8;
        const lx = x0 + (x1 - x0) * t;
        const ly = y0 + (y1 - y0) * t;
        const side = k % 2 === 0 ? 1 : -1;
        const leafLen = 46 + rng() * 28;
        const angle = side * (0.45 + rng() * 0.35) - Math.PI / 2;
        const tipX = lx + Math.cos(angle) * leafLen;
        const tipY = ly + Math.sin(angle) * leafLen;
        const col: [number, number, number] = k % 3 === 0 ? [38, 124, 66] : [28, 92, 52];
        for (let step = 0; step <= 24; step++) {
          const u = step / 24;
          const r = Math.sin(u * Math.PI) * 15;
          drawDisc(data, width, height, lx + (tipX - lx) * u, ly + (tipY - ly) * u, r, col, 0.94);
        }
        if (k % 3 === 1) {
          drawDisc(data, width, height, lx + side * 14, ly - 8, 9, [196, 44, 34], 0.96);
        }
      }
    }
  } else {
    // nocturne-cosmos
    fillGradient([16, 28, 62], [32, 66, 132], 6);
    // Swirling golden/emerald aurora ribbon
    for (let x = 0; x < width; x++) {
      const center = height * 0.42 + Math.sin(x * 0.011) * 58 + Math.cos(x * 0.023) * 24;
      for (let dy = -68; dy <= 68; dy++) {
        const y = Math.round(center + dy);
        if (y < 0 || y >= height) continue;
        const falloff = Math.exp(-(dy * dy) / 1100);
        const col: [number, number, number] = dy < 0 ? [52, 162, 92] : [232, 206, 62];
        blendPixel(data, width, height, x, y, col[0], col[1], col[2], falloff * 0.65);
      }
    }
    // Crescent moon
    const mx = width * 0.74;
    const my = height * 0.24;
    drawDisc(data, width, height, mx, my, 46, [242, 214, 72], 0.98);
    drawDisc(data, width, height, mx + 18, my - 10, 42, [22, 40, 86], 0.98);

    // Crisp starfield
    for (let s = 0; s < 95; s++) {
      const sx = rng() * width;
      const sy = rng() * height * 0.72;
      const sr = rng() > 0.85 ? 3.2 : 1.5;
      const col: [number, number, number] = rng() > 0.7 ? [246, 224, 96] : [248, 246, 238];
      drawDisc(data, width, height, sx, sy, sr, col, 0.95);
    }

    // Dark silhouetted pine horizon
    for (let x = 0; x < width; x++) {
      const hRidge = height * 0.77 - fbm(noise, x * 0.015, 2.4, 4) * 55;
      for (let y = Math.floor(hRidge); y < height; y++) {
        blendPixel(data, width, height, x, y, 16, 20, 26, 0.98);
      }
    }
  }

  return {
    image: { width, height, data },
    resolvedStyle,
  };
}
