/**
 * QuadMic USB — Pure TypeScript DSP Math Utilities
 * Mirrors firmware/components/quadmic_dsp/src/quadmic_dsp.c
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

export const MIN_DB = -96;
export const LIMITER_CEILING_DB = -1.0;

export function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

export function dbToLin(db: number): number {
  return Math.pow(10, db / 20);
}

export function linToDbfs(lin: number): number {
  if (!Number.isFinite(lin) || lin <= 1e-6) return MIN_DB;
  return clamp(20 * Math.log10(lin), MIN_DB, 6);
}

export function formatDb(db: number): string {
  if (!Number.isFinite(db) || db <= -80) return '-∞ dB';
  const sign = db > 0.05 ? '+' : '';
  return `${sign}${db.toFixed(1)} dB`;
}

/**
 * 2nd-order Butterworth High-Pass Filter magnitude response in dB.
 * Used for both spectrum overlay and unit verification against C firmware.
 */
export function butterworthHpfMagnitudeDb(freqHz: number, cutoffHz: number): number {
  if (freqHz <= 0) return MIN_DB;
  const ratio = cutoffHz / freqHz;
  const mag = 1 / Math.sqrt(1 + Math.pow(ratio, 4));
  return clamp(20 * Math.log10(Math.max(mag, 1e-6)), MIN_DB, 0);
}

/**
 * Soft-knee compressor gain reduction (positive dB value) matching quadmic_dsp.c.
 */
export function computeSoftKneeGrDb(
  levelDb: number,
  thresholdDb: number,
  ratio: number,
  kneeDb = 6.0
): number {
  const safeRatio = Math.max(1.0, ratio);
  const overshoot = levelDb - thresholdDb;
  const halfKnee = 0.5 * kneeDb;
  if (overshoot <= -halfKnee) return 0;
  if (overshoot >= halfKnee) {
    return overshoot * (1 - 1 / safeRatio);
  }
  const k = overshoot + halfKnee;
  return (1 - 1 / safeRatio) * ((k * k) / (2 * kneeDb));
}

/**
 * Raised-cosine (Hann) clickless mute gain curve matching firmware 15 ms ramp.
 * progress01 in [0, 1].
 */
export function clicklessMuteGain(progress01: number, muted: boolean): number {
  const t = clamp(progress01, 0, 1);
  const hann = 0.5 * (1 - Math.cos(Math.PI * t));
  return muted ? 1 - hann : hann;
}

/**
 * Build a Float32Array curve for WebAudio AudioParam.setValueCurveAtTime
 * so mute transitions have zero click/pop discontinuity.
 */
export function buildClicklessMuteCurve(muted: boolean, samples = 64): Float32Array {
  const curve = new Float32Array(samples);
  for (let i = 0; i < samples; i++) {
    curve[i] = clicklessMuteGain(i / (samples - 1), muted);
  }
  return curve;
}

/**
 * Normalize dBFS [-60, 0] to meter bar fraction [0, 1].
 */
export function dbfsToMeterNorm(db: number): number {
  return clamp((db + 60) / 60, 0, 1);
}
