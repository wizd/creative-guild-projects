import type { FrameTelemetry, PowerBudget, Rgb, Rgbw, StripType } from './types.ts';

export const D65_BIAS_WHITE: Rgb = { r: 255, g: 244, b: 232 };

export const DEFAULT_POWER_BUDGET: PowerBudget = {
  maxTotalMa: 3200,
  maxChannelMa: 1350,
  mcuOverheadMa: 500,
  maPerChannelFull: 20,
  idleMaPerLed: 1,
};

export function clampByte(v: number): number {
  return Math.max(0, Math.min(255, Math.round(v)));
}

export function buildGammaLut(gamma: number): Uint8Array {
  const g = Math.max(1.0, Math.min(3.5, gamma));
  const lut = new Uint8Array(256);
  for (let i = 0; i < 256; i++) {
    lut[i] = clampByte(Math.pow(i / 255, g) * 255);
  }
  return lut;
}

export function hexToRgb(hex: string): Rgb {
  const clean = hex.replace('#', '').trim();
  if (clean.length !== 6) return { r: 0, g: 180, b: 255 };
  const n = Number.parseInt(clean, 16);
  if (Number.isNaN(n)) return { r: 0, g: 180, b: 255 };
  return { r: (n >> 16) & 0xff, g: (n >> 8) & 0xff, b: n & 0xff };
}

export function rgbToHex(c: Rgb): string {
  return (
    '#' +
    [c.r, c.g, c.b]
      .map((v) => clampByte(v).toString(16).padStart(2, '0'))
      .join('')
  );
}

export function boostSaturation(c: Rgb, factor: number): Rgb {
  const lum = 0.299 * c.r + 0.587 * c.g + 0.114 * c.b;
  return {
    r: clampByte(lum + (c.r - lum) * factor),
    g: clampByte(lum + (c.g - lum) * factor),
    b: clampByte(lum + (c.b - lum) * factor),
  };
}

export function toRgbw(c: Rgb, stripType: StripType): Rgbw {
  if (stripType === 'WS2812B_GRB') {
    return { r: c.r, g: c.g, b: c.b, w: 0 };
  }
  const w = Math.min(c.r, c.g, c.b);
  return { r: c.r - w, g: c.g - w, b: c.b - w, w };
}

function estimateStripMa(leds: Rgbw[], budget: PowerBudget): number {
  let sumDuty = 0;
  for (let i = 0; i < leds.length; i++) {
    const p = leds[i];
    sumDuty += p.r + p.g + p.b + p.w;
  }
  const dyn = Math.round((sumDuty * budget.maPerChannelFull) / 255);
  return dyn + leds.length * budget.idleMaPerLed;
}

/**
 * Software mirror of firmware biassync::ColorPipeline::process_frame().
 * Guarantees identical Gamma 2.2, RGBW white extraction, and dual-channel current safety limiting.
 */
export function processFrameWithPowerLimit(
  pixels: Rgb[],
  chACount: number,
  options: {
    gamma: number;
    brightness: number;
    stripType: StripType;
    budget: PowerBudget;
  },
): {
  outputRgb: Rgb[];
  outputRgbw: Rgbw[];
  telemetry: FrameTelemetry;
} {
  const { gamma, brightness, stripType, budget } = options;
  const lut = buildGammaLut(gamma);
  const br = Math.max(0, Math.min(255, brightness)) / 255;

  const stagedRgb: Rgb[] = pixels.map((px) => ({
    r: lut[clampByte(px.r * br)],
    g: lut[clampByte(px.g * br)],
    b: lut[clampByte(px.b * br)],
  }));
  const staged: Rgbw[] = stagedRgb.map((c) => toRgbw(c, stripType));

  const countA = Math.min(chACount, staged.length);
  const countB = staged.length - countA;
  const rawA = estimateStripMa(staged.slice(0, countA), budget);
  const rawB = estimateStripMa(staged.slice(countA), budget);
  const idleA = countA * budget.idleMaPerLed;
  const idleB = countB * budget.idleMaPerLed;
  const dynA = Math.max(0, rawA - idleA);
  const dynB = Math.max(0, rawB - idleB);

  let scale = 1.0;
  if (dynA > 0 && rawA > budget.maxChannelMa) {
    scale = Math.min(scale, Math.max(0, budget.maxChannelMa - idleA) / dynA);
  }
  if (dynB > 0 && rawB > budget.maxChannelMa) {
    scale = Math.min(scale, Math.max(0, budget.maxChannelMa - idleB) / dynB);
  }

  const fixedTotal = budget.mcuOverheadMa + idleA + idleB;
  const totalDyn = dynA + dynB;
  if (totalDyn > 0 && fixedTotal + totalDyn > budget.maxTotalMa) {
    scale = Math.min(scale, Math.max(0, budget.maxTotalMa - fixedTotal) / totalDyn);
  }

  scale = Math.max(0, Math.min(1, scale));
  const currentLimited = scale < 0.999;

  const limitedRgbw: Rgbw[] = currentLimited
    ? staged.map((p) => ({
        r: Math.floor(p.r * scale),
        g: Math.floor(p.g * scale),
        b: Math.floor(p.b * scale),
        w: Math.floor(p.w * scale),
      }))
    : staged;

  // Reconstruct displayable RGB for wall-bleed simulation (showing actual visual dimming under power limit)
  const displayRgb: Rgb[] = pixels.map((px) => ({
    r: clampByte(px.r * br * scale),
    g: clampByte(px.g * br * scale),
    b: clampByte(px.b * br * scale),
  }));

  const chAMa = estimateStripMa(limitedRgbw.slice(0, countA), budget);
  const chBMa = estimateStripMa(limitedRgbw.slice(countA), budget);
  const totalMa = chAMa + chBMa + budget.mcuOverheadMa;

  return {
    outputRgb: displayRgb,
    outputRgbw: limitedRgbw,
    telemetry: {
      chAMa,
      chBMa,
      totalMa,
      watts: Number(((totalMa * 5) / 1000).toFixed(2)),
      throttleScale: Number(scale.toFixed(3)),
      currentLimited,
    },
  };
}
