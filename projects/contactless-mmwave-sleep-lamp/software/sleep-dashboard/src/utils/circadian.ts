/**
 * Circadian lighting & formatting helpers mirrored directly from firmware/sleephalo/components/circadian_led.
 */

export interface BreathEvaluation {
  phase: "inhale" | "hold" | "exhale";
  phaseProgress: number; // 0..1
  phaseRemainingSec: number;
  intensity: number; // 0.08..1.0 normalized halo glow
}

export function evaluateBreathingPhase(
  inhaleSec: number,
  holdSec: number,
  exhaleSec: number,
  elapsedSec: number
): BreathEvaluation {
  const i = Math.max(1, inhaleSec);
  const h = Math.max(0, holdSec);
  const e = Math.max(1, exhaleSec);
  const cycle = i + h + e;
  const t = ((elapsedSec % cycle) + cycle) % cycle;

  if (t < i) {
    const p = t / i;
    const u = 0.5 * (1 - Math.cos(Math.PI * p));
    return {
      phase: "inhale",
      phaseProgress: p,
      phaseRemainingSec: Math.ceil(i - t),
      intensity: 0.14 + 0.86 * u
    };
  }
  if (t < i + h) {
    const p = h > 0 ? (t - i) / h : 1;
    return {
      phase: "hold",
      phaseProgress: p,
      phaseRemainingSec: Math.ceil(i + h - t),
      intensity: 0.96 + 0.04 * Math.cos(2 * Math.PI * p)
    };
  }
  const p = (t - i - h) / e;
  const u = 0.5 * (1 + Math.cos(Math.PI * p));
  return {
    phase: "exhale",
    phaseProgress: p,
    phaseRemainingSec: Math.ceil(cycle - t),
    intensity: 0.14 + 0.86 * u
  };
}

export function formatMinuteOfDay(minute: number): string {
  const m = ((Math.round(minute) % 1440) + 1440) % 1440;
  const hh = Math.floor(m / 60);
  const mm = m % 60;
  return `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
}

export function formatDurationMinutes(minutes: number, lang: "zh" | "en"): string {
  const hrs = Math.floor(minutes / 60);
  const mins = Math.round(minutes % 60);
  if (lang === "zh") {
    return hrs > 0 ? `${hrs}小时 ${mins}分` : `${mins}分钟`;
  }
  return hrs > 0 ? `${hrs}h ${mins}m` : `${mins}m`;
}

export function estimateLedPower(
  mode: string,
  brightnessPct: number,
  cctKelvin: number
): { ma: number; watts: number } {
  if (mode === "off") return { ma: 0, watts: 0 };
  if (mode === "night_guard") return { ma: 12, watts: 0.06 };
  const b = Math.max(0, Math.min(1, brightnessPct / 100));
  // CIE 1931 approximate linear power factor
  const lin = b <= 0.08 ? b / 9.033 : Math.pow((b + 0.16) / 1.16, 3);
  const t = Math.max(0, Math.min(1, (cctKelvin - 1800) / 2200));
  const rawMa = mode === "breathing_478" ? lin * 490 : lin * (400 * (1 - 0.85 * t) + 500 * t + 80 * (1 - t));
  const ma = Math.round(Math.min(1150, rawMa) * 10) / 10;
  const watts = Math.round(((ma * 5) / 1000) * 100) / 100;
  return { ma, watts };
}
