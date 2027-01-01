import type { LedNode, MovieSceneId, Rgb } from './types.ts';
import { boostSaturation, clampByte } from './color.ts';

export interface MovieSceneMeta {
  id: MovieSceneId;
  nameZh: string;
  nameEn: string;
  tagline: string;
}

export const MOVIE_SCENES: MovieSceneMeta[] = [
  { id: 'cyberpunk', nameZh: '赛博雨夜都市', nameEn: 'Cyberpunk Neon Rain', tagline: 'Cyan/Magenta split skyline' },
  { id: 'sunset', nameZh: '落日峡谷飞驰', nameEn: 'Solar Sunset Canyon', tagline: 'Warm amber sky & cobalt shadow' },
  { id: 'aurora', nameZh: '极夜冰原极光', nameEn: 'Aurora Polar Night', tagline: 'Emerald ribbons & indigo snow' },
  { id: 'orbit', nameZh: '近地轨道晨昏', nameEn: 'Orbital Sunrise', tagline: 'Earth limb glow & deep space' },
  { id: 'colorbars', nameZh: 'SMPTE 四边校色', nameEn: '4-Edge Calibration Bars', tagline: 'Deterministic perimeter test' },
];

/**
 * Pure procedural RGB frame synthesizer (works both in Browser Canvas and Node unit tests).
 * Renders rich cinema motion scenes at small sampling resolution (e.g. 96x54) for zero-lag 60fps sampling.
 */
export function renderProceduralMovieFrame(
  scene: MovieSceneId,
  width: number,
  height: number,
  timeMs: number,
  outRgba: Uint8ClampedArray,
): void {
  const t = timeMs * 0.001;
  for (let y = 0; y < height; y++) {
    const ny = y / (height - 1);
    for (let x = 0; x < width; x++) {
      const nx = x / (width - 1);
      let r = 0, g = 0, b = 0;

      if (scene === 'cyberpunk') {
        const sweep = 0.5 + 0.5 * Math.sin(t * 0.7 + nx * 3.1);
        const leftGlow = Math.max(0, 1 - nx * 1.38);
        const rightGlow = Math.max(0, (nx - 0.28) * 1.38);
        const horizon = Math.exp(-Math.pow((ny - 0.58) * 5.0, 2));
        const signPulse = 0.72 + 0.28 * Math.sin(t * 2.6 + ny * 5.5);
        r = 12 + rightGlow * 238 * signPulse + horizon * 125 * sweep;
        g = 16 + leftGlow * 232 + horizon * 90;
        b = 46 + leftGlow * 240 + rightGlow * 185;
        // Layered futuristic skyline silhouette with glowing windows
        const col = Math.floor(nx * 24);
        const bldTop = 0.44 + ((col * 17 + 5) % 9) * 0.036;
        if (ny > bldTop && ny < 0.78) {
          r *= 0.28; g *= 0.30; b *= 0.42;
          const winX = (nx * 24) % 1;
          const winY = (ny * 30) % 1;
          if (winX > 0.22 && winX < 0.78 && winY > 0.25 && winY < 0.72 && ((col * 13 + Math.floor(ny * 30) * 7) % 5 === 0)) {
            r += rightGlow * 210 + 40;
            g += leftGlow * 215 + 45;
            b += 225;
          }
        }
        // Wet street neon reflection at bottom
        if (ny >= 0.78) {
          const streak = 0.55 + 0.45 * Math.sin(nx * 26 + t * 3.5);
          r = r * 0.7 + streak * 110 * rightGlow + 25;
          g = g * 0.7 + streak * 115 * leftGlow + 18;
          b = b * 0.75 + streak * 135 + 30;
        }
      } else if (scene === 'sunset') {
        const sunX = 0.5 + 0.22 * Math.sin(t * 0.45);
        const sunY = 0.38 + 0.06 * Math.cos(t * 0.3);
        const dist = Math.hypot((nx - sunX) * 1.5, ny - sunY);
        const sun = Math.exp(-dist * dist * 9.0);
        const sky = Math.max(0, 1 - ny * 1.35);
        r = 30 + sky * 225 + sun * 255;
        g = 18 + sky * 110 * (1 - ny * 0.4) + sun * 190;
        b = 48 + Math.max(0, ny - 0.45) * 185 + (1 - sky) * 40;
        if (ny > 0.62) {
          const ridge = 0.62 + 0.08 * Math.sin(nx * 9 + t * 0.25);
          if (ny > ridge) {
            r = 42 + (1 - ny) * 90 + sun * 70;
            g = 22 + (1 - ny) * 35;
            b = 65 + ny * 95;
          }
        }
      } else if (scene === 'aurora') {
        const ribbon1 = Math.exp(-Math.pow((ny - (0.3 + 0.14 * Math.sin(nx * 5 + t * 0.8))) * 6.5, 2));
        const ribbon2 = Math.exp(-Math.pow((ny - (0.48 + 0.12 * Math.cos(nx * 4 - t * 0.6))) * 5.5, 2));
        r = 12 + ribbon2 * 165 + (1 - ny) * 18;
        g = 24 + ribbon1 * 240 + ribbon2 * 70;
        b = 48 + ribbon1 * 185 + ribbon2 * 235 + ny * 60;
      } else if (scene === 'orbit') {
        const cx = 0.52 + 0.1 * Math.sin(t * 0.35);
        const cy = 1.28;
        const dist = Math.hypot((nx - cx) * 1.35, ny - cy);
        const limb = Math.exp(-Math.pow((dist - 0.82) * 14, 2));
        const sunFlare = Math.exp(-Math.pow(nx - (0.78 - 0.15 * Math.sin(t * 0.4)), 2) * 18) * Math.exp(-Math.pow(ny - 0.28, 2) * 14);
        if (dist < 0.82) {
          r = 18 + limb * 90 + sunFlare * 160;
          g = 72 + limb * 175 + sunFlare * 120;
          b = 155 + limb * 100;
        } else {
          r = 8 + limb * 110 + sunFlare * 255;
          g = 12 + limb * 185 + sunFlare * 195;
          b = 24 + limb * 255 + sunFlare * 90;
        }
      } else {
        // Deterministic 4-edge calibration bars (Top=Cyan, Right=Magenta, Bottom=Amber, Left=Emerald)
        const dTop = ny;
        const dBot = 1 - ny;
        const dLeft = nx;
        const dRight = 1 - nx;
        const m = Math.min(dTop, dBot, dLeft, dRight);
        if (m === dTop) { r = 0; g = 220; b = 255; }
        else if (m === dRight) { r = 255; g = 40; b = 180; }
        else if (m === dBot) { r = 255; g = 185; b = 30; }
        else { r = 30; g = 235; b = 135; }
      }

      const off = (y * width + x) * 4;
      outRgba[off] = clampByte(r);
      outRgba[off + 1] = clampByte(g);
      outRgba[off + 2] = clampByte(b);
      outRgba[off + 3] = 255;
    }
  }
}

/**
 * Samples screen perimeter regions for each LED node with configurable sampling depth,
 * saturation boost, and temporal EMA smoothing.
 */
export function sampleEdgesFromRgba(
  rgba: Uint8ClampedArray,
  width: number,
  height: number,
  nodes: LedNode[],
  options: {
    sampleDepthPct: number;
    saturationBoost: number;
    smoothing: number;
    prevPixels?: Rgb[];
  },
): Rgb[] {
  const depth = Math.max(0.05, Math.min(0.35, options.sampleDepthPct / 100));
  const halfSpan = 0.045;
  const alpha = 1 - Math.max(0, Math.min(0.92, options.smoothing));

  return nodes.map((node, idx) => {
    let x0 = 0, x1 = 1, y0 = 0, y1 = 1;
    if (node.edge === 'top') {
      x0 = Math.max(0, node.nx - halfSpan);
      x1 = Math.min(1, node.nx + halfSpan);
      y0 = 0;
      y1 = depth;
    } else if (node.edge === 'bottom') {
      x0 = Math.max(0, node.nx - halfSpan);
      x1 = Math.min(1, node.nx + halfSpan);
      y0 = 1 - depth;
      y1 = 1;
    } else if (node.edge === 'left') {
      x0 = 0;
      x1 = depth;
      y0 = Math.max(0, node.ny - halfSpan);
      y1 = Math.min(1, node.ny + halfSpan);
    } else {
      x0 = 1 - depth;
      x1 = 1;
      y0 = Math.max(0, node.ny - halfSpan);
      y1 = Math.min(1, node.ny + halfSpan);
    }

    const px0 = Math.max(0, Math.floor(x0 * (width - 1)));
    const px1 = Math.min(width - 1, Math.ceil(x1 * (width - 1)));
    const py0 = Math.max(0, Math.floor(y0 * (height - 1)));
    const py1 = Math.min(height - 1, Math.ceil(y1 * (height - 1)));

    let sr = 0, sg = 0, sb = 0, count = 0;
    for (let py = py0; py <= py1; py++) {
      for (let px = px0; px <= px1; px++) {
        const off = (py * width + px) * 4;
        sr += rgba[off];
        sg += rgba[off + 1];
        sb += rgba[off + 2];
        count++;
      }
    }

    const avg: Rgb = count > 0
      ? { r: sr / count, g: sg / count, b: sb / count }
      : { r: 0, g: 0, b: 0 };
    const boosted = boostSaturation(avg, options.saturationBoost);

    const prev = options.prevPixels?.[idx];
    if (!prev) return boosted;
    return {
      r: clampByte(prev.r + (boosted.r - prev.r) * alpha),
      g: clampByte(prev.g + (boosted.g - prev.g) * alpha),
      b: clampByte(prev.b + (boosted.b - prev.b) * alpha),
    };
  });
}
