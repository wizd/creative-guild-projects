import { describe, expect, it } from 'vitest';
import {
  BUILTIN_RECIPES,
  computeDegasDutyPct,
  exportFirmwareRecipePayload,
  validateRecipe,
} from '../src/domain/recipes';
import {
  canResetFault,
  createInitialSnapshot,
  SimulatorSnapshot,
  stepSimulator,
} from '../src/domain/simulator';

describe('CleanTimer Ultra Web Domain & Simulator', () => {
  it('provides 5 valid built-in professional recipes', () => {
    expect(BUILTIN_RECIPES).toHaveLength(5);
    for (const r of BUILTIN_RECIPES) {
      expect(validateRecipe(r)).toEqual([]);
    }
    const pcb = BUILTIN_RECIPES[1];
    expect(pcb.degasOnSec).toBe(3);
    expect(pcb.degasOffSec).toBe(1);
    expect(computeDegasDutyPct(pcb)).toBe(75);
  });

  it('rejects recipes above 58C safe setpoint ceiling', () => {
    const bad = { ...BUILTIN_RECIPES[2], targetTempC: 62 };
    expect(validateRecipe(bad).length).toBeGreaterThan(0);
  });

  it('executes exact 3s ON / 1s OFF Degas pulse duty over 40s', () => {
    const pcb = BUILTIN_RECIPES[1];
    let snap: SimulatorSnapshot = { ...createInitialSnapshot(pcb), state: 'RUNNING' };
    let onCount = 0;
    let offCount = 0;
    for (let s = 0; s < 40; s++) {
      snap = stepSimulator(snap, pcb, 1);
      if (snap.ssrUltrasonicOn) onCount++;
      else offCount++;
    }
    expect(onCount).toBe(30);
    expect(offCount).toBe(10);
  });

  it('converges PID heater cleanly around 45C for Metal Band/Nozzle profile', () => {
    const metal = BUILTIN_RECIPES[2];
    let snap: SimulatorSnapshot = { ...createInitialSnapshot(metal), state: 'RUNNING' };
    for (let s = 0; s < 300; s++) {
      snap = stepSimulator(snap, metal, 1);
    }
    expect(snap.tankTempC).toBeGreaterThan(43.5);
    expect(snap.tankTempC).toBeLessThan(47.5);
    expect(snap.state).toBe('RUNNING');
  });

  it('triggers immediate hard lockout at >= 60C and blocks reset until < 55C', () => {
    const metal = BUILTIN_RECIPES[2];
    let snap: SimulatorSnapshot = { ...createInitialSnapshot(metal), state: 'RUNNING', tankTempC: 60.2 };
    snap = stepSimulator(snap, metal, 1);
    expect(snap.state).toBe('FAULT_LOCKOUT');
    expect(snap.fault).toBe('OVER_TEMP_60C');
    expect(snap.ssrUltrasonicOn).toBe(false);
    expect(snap.ssrHeaterOn).toBe(false);
    expect(canResetFault(snap)).toBe(false);

    snap.tankTempC = 52.0;
    expect(canResetFault(snap)).toBe(true);
  });

  it('triggers dry-run fault lockout when float switch opens', () => {
    const glasses = BUILTIN_RECIPES[0];
    let snap: SimulatorSnapshot = { ...createInitialSnapshot(glasses), state: 'RUNNING', liquidPresent: false };
    snap = stepSimulator(snap, glasses, 1);
    expect(snap.state).toBe('FAULT_LOCKOUT');
    expect(snap.fault).toBe('DRY_RUN_FLOAT');
    expect(snap.ssrUltrasonicOn).toBe(false);
  });

  it('exports valid JSON recipe bundle for ESP32-C3 firmware', () => {
    const raw = exportFirmwareRecipePayload(BUILTIN_RECIPES);
    const parsed = JSON.parse(raw);
    expect(parsed.schema).toBe('cleantimer-ultra/recipes/v1');
    expect(parsed.hard_over_temp_c).toBe(60);
    expect(parsed.recipes).toHaveLength(5);
  });
});
