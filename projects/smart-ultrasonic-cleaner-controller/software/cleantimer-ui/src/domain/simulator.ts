import {
  CleaningRecipe,
  HARD_OVER_TEMP_C,
  MAX_SAFE_SETPOINT_C,
  RECOVERY_TEMP_C,
} from './recipes';

export type ControllerState = 'IDLE' | 'RUNNING' | 'PAUSED' | 'COMPLETE' | 'FAULT_LOCKOUT';
export type SafetyFault = 'NONE' | 'DRY_RUN_FLOAT' | 'OVER_TEMP_60C' | 'SENSOR_FAULT';

export interface TelemetryPoint {
  tSec: number;
  tempC: number;
  targetC: number;
  usActive: number; // 0 or 1
  heaterDutyPct: number;
}

export interface SimulatorSnapshot {
  state: ControllerState;
  fault: SafetyFault;
  elapsedSec: number;
  remainingSec: number;
  tankTempC: number;
  liquidPresent: boolean;
  sensorOk: boolean;
  ssrUltrasonicOn: boolean;
  ssrHeaterOn: boolean;
  heaterDutyPct: number;
  degasPulseHigh: boolean;
  degasCycleSec: number;
  pidIntegral: number;
  pidPrevTempC: number | null;
  peakTempC: number;
  history: TelemetryPoint[];
}

export const AMBIENT_TEMP_C = 24.0;

export function createInitialSnapshot(recipe: CleaningRecipe): SimulatorSnapshot {
  return {
    state: 'IDLE',
    fault: 'NONE',
    elapsedSec: 0,
    remainingSec: recipe.durationSec,
    tankTempC: AMBIENT_TEMP_C,
    liquidPresent: true,
    sensorOk: true,
    ssrUltrasonicOn: false,
    ssrHeaterOn: false,
    heaterDutyPct: 0,
    degasPulseHigh: false,
    degasCycleSec: 0,
    pidIntegral: 0,
    pidPrevTempC: null,
    peakTempC: AMBIENT_TEMP_C,
    history: [
      {
        tSec: 0,
        tempC: AMBIENT_TEMP_C,
        targetC: recipe.heaterEnabled ? recipe.targetTempC : AMBIENT_TEMP_C,
        usActive: 0,
        heaterDutyPct: 0,
      },
    ],
  };
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

export function computeDegasGate(recipe: CleaningRecipe, elapsedSec: number, cycleSec: number): {
  gate: boolean;
  nextCycleSec: number;
} {
  if (recipe.degasMode === 'none') {
    return { gate: true, nextCycleSec: 0 };
  }
  let onSec = recipe.degasOnSec;
  let offSec = recipe.degasOffSec;
  if (
    recipe.degasMode === 'two_stage' &&
    recipe.stage1DurationSec !== undefined &&
    elapsedSec >= recipe.stage1DurationSec &&
    recipe.stage2OnSec &&
    recipe.stage2OffSec
  ) {
    onSec = recipe.stage2OnSec;
    offSec = recipe.stage2OffSec;
  }
  const period = onSec + offSec;
  if (period <= 0) {
    return { gate: true, nextCycleSec: 0 };
  }
  const phase = cycleSec % period;
  return {
    gate: phase < onSec,
    nextCycleSec: (cycleSec + 1) % period,
  };
}

export function stepSimulator(
  prev: SimulatorSnapshot,
  recipe: CleaningRecipe,
  dtSec = 1,
): SimulatorSnapshot {
  const next: SimulatorSnapshot = {
    ...prev,
    history: prev.history.slice(-180),
  };

  // Unconditional Safety Interlock Evaluation (mirrors firmware safety_interlock.c)
  if (!next.sensorOk || !Number.isFinite(next.tankTempC)) {
    next.fault = 'SENSOR_FAULT';
    next.state = 'FAULT_LOCKOUT';
  } else if (next.tankTempC >= HARD_OVER_TEMP_C) {
    next.fault = 'OVER_TEMP_60C';
    next.state = 'FAULT_LOCKOUT';
  } else if (!next.liquidPresent) {
    next.fault = 'DRY_RUN_FLOAT';
    next.state = 'FAULT_LOCKOUT';
  }

  if (next.state === 'FAULT_LOCKOUT') {
    next.ssrUltrasonicOn = false;
    next.ssrHeaterOn = false;
    next.heaterDutyPct = 0;
    next.degasPulseHigh = false;
    next.pidIntegral = 0;
    // Natural passive cooling during lockout so user can observe cooldown below 55°C
    if (next.sensorOk && next.tankTempC > AMBIENT_TEMP_C) {
      next.tankTempC = Math.max(AMBIENT_TEMP_C, Number((next.tankTempC - 0.35 * dtSec).toFixed(2)));
    }
    return next;
  }

  if (next.state !== 'RUNNING') {
    next.ssrUltrasonicOn = false;
    next.ssrHeaterOn = false;
    next.heaterDutyPct = 0;
    next.degasPulseHigh = false;
    return next;
  }

  // Advance 1s discrete steps cleanly
  for (let s = 0; s < dtSec; s++) {
    if (next.remainingSec <= 0) {
      next.state = 'COMPLETE';
      next.ssrUltrasonicOn = false;
      next.ssrHeaterOn = false;
      next.heaterDutyPct = 0;
      next.degasPulseHigh = false;
      break;
    }

    const { gate, nextCycleSec } = computeDegasGate(recipe, next.elapsedSec, next.degasCycleSec);
    next.degasPulseHigh = gate;
    next.degasCycleSec = nextCycleSec;
    next.ssrUltrasonicOn = gate;

    // Discrete PID thermal controller (Kp=12, Ki=0.25, Kd=4, derivative-on-measurement, anti-windup)
    let duty = 0;
    if (recipe.heaterEnabled) {
      const sp = clamp(recipe.targetTempC, 15, Math.min(recipe.maxAllowedTempC, MAX_SAFE_SETPOINT_C));
      const err = sp - next.tankTempC;
      const pTerm = 12.0 * err;
      const dTerm = next.pidPrevTempC !== null ? -4.0 * (next.tankTempC - next.pidPrevTempC) : 0;
      next.pidPrevTempC = next.tankTempC;

      const provisional = pTerm + next.pidIntegral + dTerm;
      const satHi = provisional >= 100 && err > 0;
      const satLo = provisional <= 0 && err < 0;
      if (!satHi && !satLo) {
        next.pidIntegral = clamp(next.pidIntegral + 0.25 * err, 0, 100);
      }
      duty = clamp(pTerm + next.pidIntegral + dTerm, 0, 100);
    } else {
      next.pidIntegral = 0;
      next.pidPrevTempC = next.tankTempC;
    }

    next.heaterDutyPct = Number(duty.toFixed(1));
    next.ssrHeaterOn = recipe.heaterEnabled && duty >= 5.0;

    // First-order bath physics: heater (+0.22 C/s at 100%) + ultrasonic cavitation self-heating (+0.02 C/s) - cooling
    const heaterGain = 0.22 * (duty / 100.0);
    const cavitationGain = gate ? 0.018 : 0.0;
    const ambientLoss = 0.0028 * (next.tankTempC - AMBIENT_TEMP_C);
    next.tankTempC = Number((next.tankTempC + heaterGain + cavitationGain - ambientLoss).toFixed(2));
    next.peakTempC = Math.max(next.peakTempC, next.tankTempC);

    next.elapsedSec += 1;
    next.remainingSec = Math.max(0, next.remainingSec - 1);

    next.history.push({
      tSec: next.elapsedSec,
      tempC: next.tankTempC,
      targetC: recipe.heaterEnabled ? recipe.targetTempC : AMBIENT_TEMP_C,
      usActive: gate ? 1 : 0,
      heaterDutyPct: next.heaterDutyPct,
    });

    // Re-check 60C hard cutoff after thermal step
    if (next.tankTempC >= HARD_OVER_TEMP_C) {
      next.fault = 'OVER_TEMP_60C';
      next.state = 'FAULT_LOCKOUT';
      next.ssrUltrasonicOn = false;
      next.ssrHeaterOn = false;
      next.heaterDutyPct = 0;
      next.degasPulseHigh = false;
      break;
    }

    if (next.remainingSec <= 0) {
      next.state = 'COMPLETE';
      next.ssrUltrasonicOn = false;
      next.ssrHeaterOn = false;
      next.heaterDutyPct = 0;
      next.degasPulseHigh = false;
      break;
    }
  }

  return next;
}

export function canResetFault(snap: SimulatorSnapshot): boolean {
  return snap.sensorOk && snap.liquidPresent && snap.tankTempC < RECOVERY_TEMP_C;
}

export function formatMmSs(totalSec: number): string {
  const s = Math.max(0, Math.ceil(totalSec));
  const mm = Math.floor(s / 60);
  const ss = s % 60;
  return `${String(mm).padStart(2, '0')}:${String(ss).padStart(2, '0')}`;
}
