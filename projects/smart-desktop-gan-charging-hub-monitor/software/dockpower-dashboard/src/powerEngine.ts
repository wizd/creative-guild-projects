import type { AllocationMode, PortPolicy, SystemConfig, ThermalStage } from './types.js';

export const MAX_TOTAL_POWER_W = 140;
export const MAX_SINGLE_PORT_W = 100;
export const NIGHT_TOTAL_POWER_W = 65;
export const NIGHT_SINGLE_PORT_W = 45;
export const NIGHT_MAX_FAN_PWM = 35;

export interface ThermalEvalResult {
  stage: ThermalStage;
  maxTempC: number;
  budgetRatio: number;
  thermalBudgetW: number;
  fanPwmPct: number;
  emergencyCutoff: boolean;
}

export function evaluateThermalStage(
  prevStage: ThermalStage,
  tempAbC: number,
  tempCdC: number,
  cfg: Pick<SystemConfig, 'mode' | 'stage1TempC' | 'stage2TempC' | 'criticalTempC'>,
): ThermalEvalResult {
  const maxTempC = Math.max(tempAbC, tempCdC);
  const s1In = cfg.stage1TempC;
  const s1Out = cfg.stage1TempC - 3;
  const s2In = cfg.stage2TempC;
  const s2Out = cfg.stage2TempC - 3;
  const critIn = cfg.criticalTempC;
  const critOut = Math.min(60, cfg.stage1TempC - 5);

  let stage: ThermalStage = prevStage;
  if (prevStage === 'NORMAL') {
    if (maxTempC >= critIn) stage = 'CRITICAL_SHUTDOWN';
    else if (maxTempC >= s2In) stage = 'DERATE_STAGE2';
    else if (maxTempC >= s1In) stage = 'DERATE_STAGE1';
  } else if (prevStage === 'DERATE_STAGE1') {
    if (maxTempC >= critIn) stage = 'CRITICAL_SHUTDOWN';
    else if (maxTempC >= s2In) stage = 'DERATE_STAGE2';
    else if (maxTempC < s1Out) stage = 'NORMAL';
  } else if (prevStage === 'DERATE_STAGE2') {
    if (maxTempC >= critIn) stage = 'CRITICAL_SHUTDOWN';
    else if (maxTempC < s1Out) stage = 'NORMAL';
    else if (maxTempC < s2Out) stage = 'DERATE_STAGE1';
  } else if (prevStage === 'CRITICAL_SHUTDOWN') {
    if (maxTempC < critOut) stage = 'NORMAL';
  }

  let budgetRatio = 1.0;
  if (stage === 'DERATE_STAGE1') budgetRatio = 0.8;
  else if (stage === 'DERATE_STAGE2') budgetRatio = 0.55;
  else if (stage === 'CRITICAL_SHUTDOWN') budgetRatio = 0.0;

  let fanPwmPct = 0;
  if (stage === 'CRITICAL_SHUTDOWN' || stage === 'DERATE_STAGE2') {
    fanPwmPct = 100;
  } else if (stage === 'DERATE_STAGE1') {
    fanPwmPct = Math.min(100, 75 + Math.max(0, (maxTempC - s1In) * 2.5));
  } else if (maxTempC >= 40) {
    fanPwmPct = Math.min(100, 20 + (maxTempC - 40) * 2.0);
  }

  if (cfg.mode === 'night_quiet' && stage === 'NORMAL') {
    fanPwmPct = Math.min(fanPwmPct, NIGHT_MAX_FAN_PWM);
  }

  return {
    stage,
    maxTempC: Number(maxTempC.toFixed(1)),
    budgetRatio,
    thermalBudgetW: Number((MAX_TOTAL_POWER_W * budgetRatio).toFixed(1)),
    fanPwmPct: Number(fanPwmPct.toFixed(1)),
    emergencyCutoff: stage === 'CRITICAL_SHUTDOWN',
  };
}

export interface PortDemand {
  connected: boolean;
  requestedW: number;
  measuredW: number;
  cutoff: boolean;
}

export function allocatePortBudgets(
  mode: AllocationMode,
  priorityIndex: number,
  thermalBudgetW: number,
  policies: PortPolicy[],
  demands: PortDemand[],
): { effectiveBudgetW: number; limitsW: number[] } {
  const modeTotalCap = mode === 'night_quiet' ? NIGHT_TOTAL_POWER_W : MAX_TOTAL_POWER_W;
  const modePortCap = mode === 'night_quiet' ? NIGHT_SINGLE_PORT_W : MAX_SINGLE_PORT_W;
  const effectiveBudgetW = Number(Math.max(0, Math.min(modeTotalCap, thermalBudgetW)).toFixed(1));

  if (effectiveBudgetW <= 0) {
    return { effectiveBudgetW: 0, limitsW: [0, 0, 0, 0] };
  }

  const ceilings = policies.map((p) => Math.min(MAX_SINGLE_PORT_W, modePortCap, Math.max(0, p.maxPowerW)));
  const active = policies.map((p, i) => p.enabled && !demands[i].cutoff && demands[i].connected && ceilings[i] >= 5);
  const reqs = demands.map((d, i) => (active[i] ? Math.min(Math.max(d.requestedW, 5), ceilings[i]) : 0));

  const target = [0, 0, 0, 0];

  if (mode === 'single_100w') {
    let remaining = effectiveBudgetW;
    if (active[priorityIndex]) {
      const pAlloc = Math.min(ceilings[priorityIndex], reqs[priorityIndex], remaining);
      target[priorityIndex] = pAlloc;
      remaining = Math.max(0, remaining - pAlloc);
    }
    const otherReq = reqs.reduce((acc, v, i) => (i === priorityIndex ? acc : acc + v), 0);
    for (let i = 0; i < 4; i++) {
      if (i === priorityIndex || !active[i]) continue;
      target[i] = otherReq <= remaining ? reqs[i] : Math.min(ceilings[i], (remaining * reqs[i]) / Math.max(otherReq, 0.1));
    }
  } else {
    // AI Dynamic Balance / Night Quiet: active heavy ports borrow headroom from light/trickle ports
    const desired = reqs.map((req, i) => {
      if (!active[i]) return 0;
      if (demands[i].measuredW > 0.1) {
        const loadDriven = Math.max(demands[i].measuredW * 1.2 + 2, 5);
        return Math.min(ceilings[i], Math.min(req, Math.max(loadDriven, req * 0.35)));
      }
      return Math.min(ceilings[i], req);
    });
    const desiredSum = desired.reduce((a, b) => a + b, 0);
    if (desiredSum <= effectiveBudgetW) {
      for (let i = 0; i < 4; i++) target[i] = desired[i];
      const surplus = effectiveBudgetW - desiredSum;
      const extraNeed = reqs.reduce((acc, r, i) => acc + Math.max(0, r - target[i]), 0);
      if (surplus > 0.1 && extraNeed > 0.1) {
        const fill = Math.min(1, surplus / extraNeed);
        for (let i = 0; i < 4; i++) {
          target[i] += Math.max(0, reqs[i] - target[i]) * fill;
        }
      }
    } else {
      for (let i = 0; i < 4; i++) {
        target[i] = active[i] ? Math.min(ceilings[i], (effectiveBudgetW * desired[i]) / desiredSum) : 0;
      }
    }
  }

  // Final hard invariant clamp so sum <= effectiveBudgetW
  const sum = target.reduce((a, b) => a + b, 0);
  if (sum > effectiveBudgetW && sum > 0) {
    const scale = effectiveBudgetW / sum;
    for (let i = 0; i < 4; i++) target[i] *= scale;
  }

  return {
    effectiveBudgetW,
    limitsW: target.map((v) => Math.floor(v * 10) / 10),
  };
}
