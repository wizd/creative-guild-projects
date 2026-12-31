import type { AxisMappingConfig } from './types';

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

function shapeUnipolar(u: number, cfg: AxisMappingConfig): number {
  const c = clamp(u, 0, 1);
  switch (cfg.shape) {
    case 'linear':
      return c;
    case 'exponential': {
      const gamma = clamp(cfg.exponent, 0.15, 8.0);
      return Math.pow(c, gamma);
    }
    case 'scurve':
      return c * c * (3 - 2 * c);
    case 'stepped': {
      const steps = Math.max(2, Math.round(cfg.steps));
      return Math.floor(c * (steps - 1) + 0.5) / (steps - 1);
    }
  }
}

/**
 * Exact TypeScript mirror of firmware `pipo::evaluateCurve()` in `firmware/components/pipo_core/src/mapper.cpp`.
 */
export function evaluateCurve(rawValue: number, cfg: AxisMappingConfig): number {
  const span = cfg.inMax - cfg.inMin;
  if (Math.abs(span) < 1e-6) return 0;

  const dz = clamp(cfg.deadzone, 0, 0.45);
  const norm = clamp((rawValue - cfg.inMin) / span, 0, 1);

  let shaped = 0;
  if (cfg.bipolar) {
    const signed = norm * 2 - 1;
    const mag = Math.abs(signed);
    if (mag <= dz) {
      shaped = 0.5;
    } else {
      const active = (mag - dz) / (1 - dz);
      const curved = shapeUnipolar(active, cfg);
      shaped = 0.5 + (signed >= 0 ? 0.5 : -0.5) * curved;
    }
  } else if (norm <= dz) {
    shaped = 0;
  } else {
    const active = (norm - dz) / (1 - dz);
    shaped = shapeUnipolar(active, cfg);
  }

  if (cfg.invert) {
    shaped = 1 - shaped;
  }
  return clamp(shaped, 0, 1);
}

export function mapToMidiCc(rawValue: number, cfg: AxisMappingConfig): { normalized: number; cc: number } {
  const normalized = evaluateCurve(rawValue, cfg);
  const lo = clamp(cfg.outMin, 0, 127);
  const hi = clamp(cfg.outMax, 0, 127);
  const cc = Math.round(clamp(lo + normalized * (hi - lo), 0, 127));
  return { normalized, cc };
}

export function sampleCurvePolyline(cfg: AxisMappingConfig, samples = 80): Array<{ x: number; y: number }> {
  const pts: Array<{ x: number; y: number }> = [];
  for (let i = 0; i <= samples; i++) {
    const t = i / samples;
    const raw = cfg.inMin + t * (cfg.inMax - cfg.inMin);
    pts.push({ x: t, y: evaluateCurve(raw, cfg) });
  }
  return pts;
}
