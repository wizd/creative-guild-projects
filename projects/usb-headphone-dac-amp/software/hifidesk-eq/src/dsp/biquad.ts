export type FilterType = "PK" | "LSC" | "HSC" | "LP" | "HP";

export interface EqBand {
  id: number;
  enabled: boolean;
  type: FilterType;
  freqHz: number;
  gainDb: number;
  q: number;
}

export interface BiquadCoeffs {
  b0: number;
  b1: number;
  b2: number;
  a1: number;
  a2: number;
}

export interface ResponsePoint {
  freqHz: number;
  magDb: number;
  phaseDeg: number;
}

const TWO_PI = 2 * Math.PI;

export function clamp(val: number, min: number, max: number): number {
  if (!Number.isFinite(val)) return min;
  return Math.max(min, Math.min(max, val));
}

export function computeBiquadCoeffs(band: EqBand, sampleRateHz: number): BiquadCoeffs {
  const fs = clamp(sampleRateHz, 8000, 768000);
  const f0 = clamp(band.freqHz, 10, fs * 0.48);
  const gainDb = clamp(band.gainDb, -24, 24);
  const q = clamp(band.q, 0.1, 20);

  if (
    !band.enabled ||
    ((band.type === "PK" || band.type === "LSC" || band.type === "HSC") &&
      Math.abs(gainDb) < 1e-6)
  ) {
    return { b0: 1, b1: 0, b2: 0, a1: 0, a2: 0 };
  }

  const w0 = (TWO_PI * f0) / fs;
  const cosW0 = Math.cos(w0);
  const sinW0 = Math.sin(w0);
  const alpha = sinW0 / (2 * q);
  const A = Math.pow(10, gainDb / 40);

  let b0 = 1;
  let b1 = 0;
  let b2 = 0;
  let a0 = 1;
  let a1 = 0;
  let a2 = 0;

  switch (band.type) {
    case "PK":
      b0 = 1 + alpha * A;
      b1 = -2 * cosW0;
      b2 = 1 - alpha * A;
      a0 = 1 + alpha / A;
      a1 = -2 * cosW0;
      a2 = 1 - alpha / A;
      break;
    case "LSC": {
      const s = 2 * Math.sqrt(A) * alpha;
      b0 = A * (A + 1 - (A - 1) * cosW0 + s);
      b1 = 2 * A * (A - 1 - (A + 1) * cosW0);
      b2 = A * (A + 1 - (A - 1) * cosW0 - s);
      a0 = A + 1 + (A - 1) * cosW0 + s;
      a1 = -2 * (A - 1 + (A + 1) * cosW0);
      a2 = A + 1 + (A - 1) * cosW0 - s;
      break;
    }
    case "HSC": {
      const s = 2 * Math.sqrt(A) * alpha;
      b0 = A * (A + 1 + (A - 1) * cosW0 + s);
      b1 = -2 * A * (A - 1 + (A + 1) * cosW0);
      b2 = A * (A + 1 + (A - 1) * cosW0 - s);
      a0 = A + 1 - (A - 1) * cosW0 + s;
      a1 = 2 * (A - 1 - (A + 1) * cosW0);
      a2 = A + 1 - (A - 1) * cosW0 - s;
      break;
    }
    case "LP":
      b0 = (1 - cosW0) * 0.5;
      b1 = 1 - cosW0;
      b2 = (1 - cosW0) * 0.5;
      a0 = 1 + alpha;
      a1 = -2 * cosW0;
      a2 = 1 - alpha;
      break;
    case "HP":
      b0 = (1 + cosW0) * 0.5;
      b1 = -(1 + cosW0);
      b2 = (1 + cosW0) * 0.5;
      a0 = 1 + alpha;
      a1 = -2 * cosW0;
      a2 = 1 - alpha;
      break;
  }

  return {
    b0: b0 / a0,
    b1: b1 / a0,
    b2: b2 / a0,
    a1: a1 / a0,
    a2: a2 / a0,
  };
}

export function evalBiquadAt(
  coeffs: BiquadCoeffs,
  freqHz: number,
  sampleRateHz: number
): { magDb: number; phaseRad: number } {
  const w = (TWO_PI * freqHz) / sampleRateHz;
  const c1 = Math.cos(w);
  const s1 = -Math.sin(w);
  const c2 = Math.cos(2 * w);
  const s2 = -Math.sin(2 * w);

  const numRe = coeffs.b0 + coeffs.b1 * c1 + coeffs.b2 * c2;
  const numIm = coeffs.b1 * s1 + coeffs.b2 * s2;
  const denRe = 1 + coeffs.a1 * c1 + coeffs.a2 * c2;
  const denIm = coeffs.a1 * s1 + coeffs.a2 * s2;

  const denMag2 = denRe * denRe + denIm * denIm;
  const hRe = (numRe * denRe + numIm * denIm) / denMag2;
  const hIm = (numIm * denRe - numRe * denIm) / denMag2;

  const mag = Math.max(Math.hypot(hRe, hIm), 1e-12);
  return {
    magDb: 20 * Math.log10(mag),
    phaseRad: Math.atan2(hIm, hRe),
  };
}

export function evaluateCompositeCurve(
  bands: EqBand[],
  preampDb: number,
  sampleRateHz: number,
  numPoints = 240,
  fMin = 20,
  fMax = 20000
): ResponsePoint[] {
  const coeffList = bands.map((b) => computeBiquadCoeffs(b, sampleRateHz));
  const points: ResponsePoint[] = [];
  const logMin = Math.log10(fMin);
  const logMax = Math.log10(fMax);

  for (let i = 0; i < numPoints; i++) {
    const t = i / (numPoints - 1);
    const freqHz = Math.pow(10, logMin + t * (logMax - logMin));
    let totalDb = preampDb;
    let totalPhase = 0;
    for (const c of coeffList) {
      const r = evalBiquadAt(c, freqHz, sampleRateHz);
      totalDb += r.magDb;
      totalPhase += r.phaseRad;
    }
    // Wrap phase to [-180, 180]
    let deg = (totalPhase * 180) / Math.PI;
    while (deg > 180) deg -= 360;
    while (deg < -180) deg += 360;
    points.push({ freqHz, magDb: totalDb, phaseDeg: deg });
  }
  return points;
}

export function evaluateSingleBandCurve(
  band: EqBand,
  sampleRateHz: number,
  numPoints = 240,
  fMin = 20,
  fMax = 20000
): ResponsePoint[] {
  const coeffs = computeBiquadCoeffs(band, sampleRateHz);
  const points: ResponsePoint[] = [];
  const logMin = Math.log10(fMin);
  const logMax = Math.log10(fMax);
  for (let i = 0; i < numPoints; i++) {
    const t = i / (numPoints - 1);
    const freqHz = Math.pow(10, logMin + t * (logMax - logMin));
    const r = evalBiquadAt(coeffs, freqHz, sampleRateHz);
    points.push({ freqHz, magDb: r.magDb, phaseDeg: (r.phaseRad * 180) / Math.PI });
  }
  return points;
}

export function computeRecommendedPreampDb(bands: EqBand[], sampleRateHz: number): number {
  const pts = evaluateCompositeCurve(bands, 0, sampleRateHz, 200);
  let peak = 0;
  for (const p of pts) {
    if (p.magDb > peak) peak = p.magDb;
  }
  return peak > 0.05 ? -Math.ceil(peak * 10) / 10 : 0;
}
