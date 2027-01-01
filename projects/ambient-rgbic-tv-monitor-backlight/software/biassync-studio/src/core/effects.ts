import type { AudioBands, BuiltinEffectMeta, GradientSegment, Rgb } from './types.ts';
import { clampByte, D65_BIAS_WHITE, hexToRgb } from './color.ts';

export const BUILTIN_EFFECTS: BuiltinEffectMeta[] = [
  { id: 0, key: 'bias_6500k', nameZh: '6500K 护眼偏置白', nameEn: '6500K Eye-Care Bias', category: 'eye-care' },
  { id: 1, key: 'rainbow_flow', nameZh: 'RGBIC 彩虹流动', nameEn: 'RGBIC Rainbow Flow', category: 'ambient' },
  { id: 2, key: 'aurora', nameZh: '极光渐变波', nameEn: 'Aurora Borealis', category: 'ambient' },
  { id: 3, key: 'cyber_neon', nameZh: '赛博霓虹分段', nameEn: 'Cyber Neon Split', category: 'ambient' },
  { id: 4, key: 'sunset', nameZh: '暖阳日落呼吸', nameEn: 'Warm Sunset Breathe', category: 'ambient' },
  { id: 5, key: 'ocean', nameZh: '深海潮汐波浪', nameEn: 'Deep Ocean Wave', category: 'ambient' },
  { id: 6, key: 'cinema', nameZh: '影院低饱和光晕', nameEn: 'Cinema Subtle Halo', category: 'eye-care' },
  { id: 7, key: 'fireplace', nameZh: '壁炉微光律动', nameEn: 'Fireplace Embers', category: 'ambient' },
  { id: 8, key: 'comet', nameZh: '双流星追逐', nameEn: 'Dual Comet Chase', category: 'ambient' },
  { id: 9, key: 'music_spec', nameZh: '音乐三频谱律动', nameEn: 'Music 3-Band Spectrum', category: 'music' },
  { id: 10, key: 'music_pulse', nameZh: '音乐能量脉冲', nameEn: 'Music Energy Pulse', category: 'music' },
  { id: 11, key: 'music_beat', nameZh: '节拍彩虹频闪', nameEn: 'Music Beat Rainbow', category: 'music' },
];

export const DEFAULT_SEGMENTS: GradientSegment[] = [
  { id: 'seg-1', label: 'Left Cool', startPct: 0, endPct: 25, colorHex: '#00d4ff' },
  { id: 'seg-2', label: 'Top Neon', startPct: 25, endPct: 55, colorHex: '#a855f7' },
  { id: 'seg-3', label: 'Right Warm', startPct: 55, endPct: 80, colorHex: '#ff4d8d' },
  { id: 'seg-4', label: 'Bottom Amber', startPct: 80, endPct: 100, colorHex: '#ffaa2b' },
];

function lerpRgb(a: Rgb, b: Rgb, t: number): Rgb {
  const k = Math.max(0, Math.min(1, t));
  return {
    r: clampByte(a.r + (b.r - a.r) * k),
    g: clampByte(a.g + (b.g - a.g) * k),
    b: clampByte(a.b + (b.b - a.b) * k),
  };
}

function hsvToRgb(hDeg: number, s: number, v: number): Rgb {
  const h = ((hDeg % 360) + 360) % 360;
  const c = v * s;
  const x = c * (1 - Math.abs(((h / 60) % 2) - 1));
  const m = v - c;
  let r = 0, g = 0, b = 0;
  if (h < 60) { r = c; g = x; }
  else if (h < 120) { r = x; g = c; }
  else if (h < 180) { g = c; b = x; }
  else if (h < 240) { g = x; b = c; }
  else if (h < 300) { r = x; b = c; }
  else { r = c; b = x; }
  return {
    r: clampByte((r + m) * 255),
    g: clampByte((g + m) * 255),
    b: clampByte((b + m) * 255),
  };
}

export function synthesizeVirtualAudio(timeMs: number, drivePct: number): AudioBands {
  const drive = Math.max(0, Math.min(1, drivePct / 100));
  const sec = timeMs * 0.001;
  // 124 BPM synthetic music envelope
  const beatPhase = (sec * (124 / 60)) % 1;
  const beat = beatPhase < 0.14 && drive > 0.15;
  const bass = Math.min(1, Math.pow(1 - beatPhase, 2.4) * 1.1 * drive);
  const mid = Math.min(1, (0.35 + 0.65 * (0.5 + 0.5 * Math.sin(sec * 7.3))) * drive);
  const treble = Math.min(1, (0.25 + 0.75 * (0.5 + 0.5 * Math.cos(sec * 16.4))) * drive);
  const peak = Math.max(bass, mid * 0.85, treble * 0.7);
  return { bass, mid, treble, peak, beat };
}

export function renderBuiltinEffect(
  effectId: number,
  count: number,
  timeMs: number,
  speed: number,
  intensity: number,
  audio: AudioBands,
): Rgb[] {
  const out: Rgb[] = new Array(count);
  const spd = 0.25 + (speed / 255) * 2.25;
  const t = timeMs * 0.001 * spd;
  const inten = 0.25 + (intensity / 255) * 0.75;
  const twoPi = Math.PI * 2;

  for (let i = 0; i < count; i++) {
    const u = count > 1 ? i / (count - 1) : 0;
    const centerDist = Math.abs(u - 0.5) * 2;

    switch (effectId) {
      case 0:
        out[i] = { ...D65_BIAS_WHITE };
        break;
      case 1:
        out[i] = hsvToRgb(u * 360 + t * 55, 0.92, 1.0);
        break;
      case 2: {
        const wave = 0.5 + 0.5 * Math.sin(u * twoPi * 1.5 + t * 0.9);
        const shimmer = 0.5 + 0.5 * Math.cos(u * twoPi * 3.0 - t * 1.4);
        const mix = wave < 0.5
          ? lerpRgb({ r: 12, g: 235, b: 195 }, { r: 60, g: 120, b: 255 }, wave * 2)
          : lerpRgb({ r: 60, g: 120, b: 255 }, { r: 165, g: 55, b: 245 }, (wave - 0.5) * 2);
        const amp = 0.65 + 0.35 * shimmer * inten;
        out[i] = { r: clampByte(mix.r * amp), g: clampByte(mix.g * amp), b: clampByte(mix.b * amp) };
        break;
      }
      case 3: {
        const phase = (u * 3 + t * 0.35) % 3;
        const c1 = { r: 0, g: 215, b: 255 };
        const c2 = { r: 255, g: 52, b: 175 };
        const c3 = { r: 255, g: 190, b: 40 };
        out[i] = phase < 1 ? lerpRgb(c1, c2, phase) : phase < 2 ? lerpRgb(c2, c3, phase - 1) : lerpRgb(c3, c1, phase - 2);
        break;
      }
      case 4: {
        const breath = 0.55 + 0.45 * (0.5 + 0.5 * Math.sin(t * 1.2));
        const base = lerpRgb({ r: 255, g: 85, b: 28 }, { r: 255, g: 188, b: 72 }, 0.5 + 0.5 * Math.sin(u * twoPi + t * 0.3));
        out[i] = { r: clampByte(base.r * breath), g: clampByte(base.g * breath), b: clampByte(base.b * breath) };
        break;
      }
      case 5: {
        const w = 0.5 + 0.5 * Math.sin(u * twoPi * 2.0 - t * 1.5);
        out[i] = lerpRgb({ r: 8, g: 45, b: 140 }, { r: 18, g: 220, b: 235 }, Math.pow(w, 1.3));
        break;
      }
      case 6: {
        const drift = 0.85 + 0.15 * Math.sin(u * twoPi + t * 0.4);
        out[i] = { r: clampByte(180 * drift), g: clampByte(155 * drift), b: clampByte(132 * drift) };
        break;
      }
      case 7: {
        const n1 = 0.5 + 0.5 * Math.sin(u * 23 + t * 5.2);
        const n2 = 0.5 + 0.5 * Math.sin(u * 41 - t * 8.1);
        const fl = Math.min(1, 0.35 + 0.65 * (0.6 * n1 + 0.4 * n2) * inten);
        out[i] = lerpRgb({ r: 95, g: 14, b: 0 }, { r: 255, g: 140, b: 24 }, fl);
        break;
      }
      case 8: {
        const head = (t * 0.45) % 1;
        let d = head - u;
        if (d < 0) d += 1;
        const tail = d < 0.25 ? Math.pow(1 - d / 0.25, 2.2) : 0;
        out[i] = lerpRgb({ r: 10, g: 14, b: 28 }, { r: 0, g: 225, b: 255 }, tail);
        break;
      }
      case 9: {
        const [lvl, col] = centerDist < 0.33
          ? [audio.bass, { r: 255, g: 45, b: 95 }]
          : centerDist < 0.66
            ? [audio.mid, { r: 40, g: 225, b: 185 }]
            : [audio.treble, { r: 95, g: 130, b: 255 }];
        const lit = Math.min(1, 0.14 + lvl * 1.15 * inten);
        out[i] = { r: clampByte(col.r * lit), g: clampByte(col.g * lit), b: clampByte(col.b * lit) };
        break;
      }
      case 10: {
        const radius = Math.min(1, audio.peak * 1.25 * inten);
        const mask = centerDist <= radius ? 1 - centerDist / Math.max(radius, 0.01) : 0.06;
        const col = lerpRgb({ r: 255, g: 64, b: 180 }, { r: 0, g: 215, b: 255 }, centerDist);
        out[i] = { r: clampByte(col.r * mask), g: clampByte(col.g * mask), b: clampByte(col.b * mask) };
        break;
      }
      case 11: {
        const hue = u * 180 + t * 90 + (audio.beat ? 90 : 0);
        const val = Math.min(1, 0.24 + audio.bass * 0.55 + (audio.beat ? 0.35 : 0));
        out[i] = hsvToRgb(hue, 0.95, val);
        break;
      }
      default:
        out[i] = { ...D65_BIAS_WHITE };
    }
  }
  return out;
}

/**
 * Renders smooth custom RGBIC gradient segments with optional continuous ring flow.
 */
export function renderCustomSegments(
  segments: GradientSegment[],
  count: number,
  timeMs: number,
  flowSpeed: number,
): Rgb[] {
  if (segments.length === 0) {
    return Array.from({ length: count }, () => ({ ...D65_BIAS_WHITE }));
  }
  const sorted = [...segments].sort((a, b) => a.startPct - b.startPct);
  const colors = sorted.map((s) => ({
    mid: ((s.startPct + s.endPct) / 2) / 100,
    start: s.startPct / 100,
    end: s.endPct / 100,
    rgb: hexToRgb(s.colorHex),
  }));

  const shift = ((timeMs * 0.001) * (flowSpeed / 100) * 0.32) % 1;
  const out: Rgb[] = new Array(count);

  for (let i = 0; i < count; i++) {
    const u = ((count > 1 ? i / count : 0) + shift) % 1;
    // Find current segment & blend smoothly across boundaries (6% feather)
    let segIdx = colors.length - 1;
    for (let s = 0; s < colors.length; s++) {
      if (u >= colors[s].start && u <= colors[s].end) {
        segIdx = s;
        break;
      }
    }
    const cur = colors[segIdx];
    const next = colors[(segIdx + 1) % colors.length];
    const span = Math.max(0.01, cur.end - cur.start);
    const localT = (u - cur.start) / span;
    if (localT > 0.78) {
      out[i] = lerpRgb(cur.rgb, next.rgb, (localT - 0.78) / 0.22);
    } else {
      out[i] = { ...cur.rgb };
    }
  }
  return out;
}
