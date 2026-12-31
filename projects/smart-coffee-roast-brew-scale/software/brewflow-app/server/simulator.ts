import type { RecipeStage, TelemetryFrame, TelemetryPoint } from '../shared/types.js';

export interface SimRecipeSpec {
  slug: string;
  name: string;
  doseG: number;
  targetWaterG: number;
  totalDurationSec: number;
  stages: RecipeStage[];
}

export const BUILTIN_SIM_RECIPES: Record<string, SimRecipeSpec> = {
  'kasuya-46': {
    slug: 'kasuya-46',
    name: 'Tetsu Kasuya 4:6 Method',
    doseG: 20,
    targetWaterG: 300,
    totalDurationSec: 215,
    stages: [
      { label: 'Bloom (Acidity/Sweetness 1)', startSec: 0, endSec: 45, targetWeightG: 60, targetFlowGps: 5.5, kind: 'bloom' },
      { label: 'Sweetness Balance (2)', startSec: 45, endSec: 90, targetWeightG: 120, targetFlowGps: 5.2, kind: 'pour' },
      { label: 'Strength Pour 1 (3)', startSec: 90, endSec: 135, targetWeightG: 180, targetFlowGps: 5.0, kind: 'pour' },
      { label: 'Strength Pour 2 (4)', startSec: 135, endSec: 180, targetWeightG: 240, targetFlowGps: 4.8, kind: 'pour' },
      { label: 'Final Pour & Drawdown (5)', startSec: 180, endSec: 215, targetWeightG: 300, targetFlowGps: 4.6, kind: 'pour' },
    ],
  },
  'hoffmann-v60': {
    slug: 'hoffmann-v60',
    name: 'James Hoffmann Ultimate V60',
    doseG: 15,
    targetWaterG: 250,
    totalDurationSec: 195,
    stages: [
      { label: 'Bloom & Swirl', startSec: 0, endSec: 45, targetWeightG: 45, targetFlowGps: 4.5, kind: 'bloom' },
      { label: 'First Main Pour (60%)', startSec: 45, endSec: 75, targetWeightG: 150, targetFlowGps: 4.2, kind: 'pour' },
      { label: 'Second Pour (100%)', startSec: 75, endSec: 105, targetWeightG: 250, targetFlowGps: 3.8, kind: 'pour' },
      { label: 'Gentle Swirl & Drawdown', startSec: 105, endSec: 195, targetWeightG: 250, targetFlowGps: 0.0, kind: 'drawdown' },
    ],
  },
  'osmotic-flow': {
    slug: 'osmotic-flow',
    name: 'Osmotic Flow Classic',
    doseG: 18,
    targetWaterG: 270,
    totalDurationSec: 180,
    stages: [
      { label: 'Center Bloom', startSec: 0, endSec: 40, targetWeightG: 40, targetFlowGps: 3.6, kind: 'bloom' },
      { label: 'Dome Center Pour', startSec: 40, endSec: 105, targetWeightG: 165, targetFlowGps: 2.5, kind: 'pour' },
      { label: 'Slow Finish Pour', startSec: 105, endSec: 180, targetWeightG: 270, targetFlowGps: 2.1, kind: 'pour' },
    ],
  },
};

/**
 * Deterministic physics-inspired pour-over curve evaluator.
 * Each pour stage ramps smoothly via a raised cosine bell over the active pour sub-window
 * and holds steady during bloom/drawdown pauses, producing realistic weight (g) & flow (g/s).
 */
export function evaluatePourOverAt(
  stages: RecipeStage[],
  elapsedSec: number,
  seedOffset = 0,
): { weightG: number; flowRateGps: number; stageIndex: number; stageLabel: string } {
  if (stages.length === 0) {
    return { weightG: 0, flowRateGps: 0, stageIndex: 0, stageLabel: 'Idle' };
  }

  let prevWeight = 0;
  for (let i = 0; i < stages.length; i++) {
    const st = stages[i];
    const deltaW = Math.max(0, st.targetWeightG - prevWeight);
    const stageDur = Math.max(1, st.endSec - st.startSec);

    if (elapsedSec < st.startSec) {
      return {
        weightG: round1(prevWeight),
        flowRateGps: 0,
        stageIndex: Math.max(0, i - 1),
        stageLabel: stages[Math.max(0, i - 1)].label,
      };
    }

    if (elapsedSec <= st.endSec || i === stages.length - 1) {
      const localT = Math.min(stageDur, Math.max(0, elapsedSec - st.startSec));
      if (deltaW <= 0.01 || st.kind === 'drawdown') {
        return {
          weightG: round1(st.targetWeightG),
          flowRateGps: 0,
          stageIndex: i,
          stageLabel: st.label,
        };
      }

      // Compute realistic pour sub-window duration from targetFlowGps (peak ~ 1.5x avg of raised cosine)
      const desiredPourDur = Math.min(stageDur * 0.78, Math.max(4, deltaW / Math.max(1.2, st.targetFlowGps * 0.85)));
      if (localT >= desiredPourDur) {
        return {
          weightG: round1(st.targetWeightG),
          flowRateGps: 0,
          stageIndex: i,
          stageLabel: st.label,
        };
      }

      // Smooth raised-cosine pour profile: integral of (1 - cos(2*pi*u)) / 1 over [0,1] = 1
      const u = localT / desiredPourDur;
      const frac = u - Math.sin(2 * Math.PI * u) / (2 * Math.PI);
      const baseFlow = (deltaW / desiredPourDur) * (1 - Math.cos(2 * Math.PI * u));
      // Subtle realistic hand-pour micro-modulation (+/- 4%)
      const ripple = 1 + 0.04 * Math.sin(elapsedSec * 2.7 + seedOffset + i);
      const w = prevWeight + deltaW * frac;
      const flow = Math.max(0, baseFlow * ripple);

      return {
        weightG: round1(w),
        flowRateGps: round1(flow),
        stageIndex: i,
        stageLabel: st.label,
      };
    }
    prevWeight = st.targetWeightG;
  }

  const last = stages[stages.length - 1];
  return {
    weightG: round1(last.targetWeightG),
    flowRateGps: 0,
    stageIndex: stages.length - 1,
    stageLabel: last.label,
  };
}

export function generateFullCurve(
  stages: RecipeStage[],
  stepSec = 1,
  seedOffset = 0,
): TelemetryPoint[] {
  if (stages.length === 0) return [];
  const totalSec = stages[stages.length - 1].endSec;
  const points: TelemetryPoint[] = [];
  for (let s = 0; s <= totalSec; s += stepSec) {
    const ev = evaluatePourOverAt(stages, s, seedOffset);
    points.push({
      tsMs: Math.round(s * 1000),
      weightG: ev.weightG,
      flowRateGps: ev.flowRateGps,
      stageIndex: ev.stageIndex,
    });
  }
  return points;
}

export function computeCurveStats(curve: TelemetryPoint[]): {
  finalWeightG: number;
  durationMs: number;
  avgFlowGps: number;
  peakFlowGps: number;
} {
  if (curve.length === 0) {
    return { finalWeightG: 0, durationMs: 0, avgFlowGps: 0, peakFlowGps: 0 };
  }
  const last = curve[curve.length - 1];
  let peak = 0;
  let activeSum = 0;
  let activeCount = 0;
  for (const pt of curve) {
    if (pt.flowRateGps > peak) peak = pt.flowRateGps;
    if (pt.flowRateGps >= 0.3) {
      activeSum += pt.flowRateGps;
      activeCount++;
    }
  }
  return {
    finalWeightG: round1(last.weightG),
    durationMs: last.tsMs,
    avgFlowGps: activeCount > 0 ? round1(activeSum / activeCount) : 0,
    peakFlowGps: round1(peak),
  };
}

export function buildSimTelemetryFrame(
  stages: RecipeStage[],
  elapsedMs: number,
  completed: boolean,
): TelemetryFrame {
  const ev = evaluatePourOverAt(stages, elapsedMs / 1000, 0.4);
  return {
    type: 'telemetry',
    deviceId: 'brewflow-sim-46',
    tsMs: Math.round(elapsedMs),
    weightG: ev.weightG,
    rawWeightG: ev.weightG,
    flowRateGps: completed ? 0 : ev.flowRateGps,
    timerMs: Math.round(elapsedMs),
    state: completed ? 'finished' : elapsedMs > 0 ? 'pouring' : 'armed',
    batteryPct: 92,
    batteryMv: 4080,
    charging: false,
    stable: ev.flowRateGps < 0.1,
    overload: ev.weightG >= 1000,
    source: 'simulator',
  };
}

export function round1(v: number): number {
  return Math.round(v * 10) / 10;
}
