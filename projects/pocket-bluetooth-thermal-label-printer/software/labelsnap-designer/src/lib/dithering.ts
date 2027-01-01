import type { DitherMode } from '../types';

const BAYER_4X4 = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];

/**
 * Convert RGBA pixel buffer into 1-bit monochrome array (1 = black heated dot, 0 = white paper)
 * using Floyd-Steinberg, Atkinson, Ordered Bayer 4x4, or hard threshold.
 */
export function ditherRgbaToMono(
  rgba: Uint8ClampedArray,
  width: number,
  height: number,
  mode: DitherMode,
  threshold = 128,
  contrast = 0,
  invert = false,
): Uint8Array {
  const lum = new Float32Array(width * height);
  const cFactor = (259 * (contrast + 255)) / (255 * (259 - contrast));

  for (let i = 0; i < width * height; i++) {
    const o = i * 4;
    const alpha = rgba[o + 3] / 255;
    // Composite transparent pixels over white thermal paper
    const r = rgba[o] * alpha + 255 * (1 - alpha);
    const g = rgba[o + 1] * alpha + 255 * (1 - alpha);
    const b = rgba[o + 2] * alpha + 255 * (1 - alpha);
    let y = 0.299 * r + 0.587 * g + 0.114 * b;
    if (contrast !== 0) {
      y = cFactor * (y - 128) + 128;
    }
    if (invert) {
      y = 255 - y;
    }
    lum[i] = Math.max(0, Math.min(255, y));
  }

  const out = new Uint8Array(width * height);

  if (mode === 'threshold') {
    for (let i = 0; i < lum.length; i++) {
      out[i] = lum[i] < threshold ? 1 : 0;
    }
    return out;
  }

  if (mode === 'bayer4x4') {
    const bias = threshold - 128;
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        const idx = y * width + x;
        const bayerThreshold = ((BAYER_4X4[y & 3][x & 3] + 0.5) / 16) * 255 + bias;
        out[idx] = lum[idx] < bayerThreshold ? 1 : 0;
      }
    }
    return out;
  }

  // Error diffusion: Floyd-Steinberg or Atkinson
  const buf = new Float32Array(lum);
  const isAtkinson = mode === 'atkinson';

  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const idx = y * width + x;
      const oldVal = buf[idx];
      const newVal = oldVal < threshold ? 0 : 255;
      out[idx] = newVal === 0 ? 1 : 0;
      const err = oldVal - newVal;

      if (isAtkinson) {
        const e = err / 8;
        if (x + 1 < width) buf[idx + 1] += e;
        if (x + 2 < width) buf[idx + 2] += e;
        if (y + 1 < height) {
          if (x - 1 >= 0) buf[idx + width - 1] += e;
          buf[idx + width] += e;
          if (x + 1 < width) buf[idx + width + 1] += e;
        }
        if (y + 2 < height) {
          buf[idx + width * 2] += e;
        }
      } else {
        if (x + 1 < width) buf[idx + 1] += (err * 7) / 16;
        if (y + 1 < height) {
          if (x - 1 >= 0) buf[idx + width - 1] += (err * 3) / 16;
          buf[idx + width] += (err * 5) / 16;
          if (x + 1 < width) buf[idx + width + 1] += (err * 1) / 16;
        }
      }
    }
  }

  return out;
}
