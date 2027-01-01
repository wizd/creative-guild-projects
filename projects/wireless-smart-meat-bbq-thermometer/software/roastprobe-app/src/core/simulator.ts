import { getPresetByKey, type PresetKey } from './presets';
import { type ProbeFault, type TelemetryPoint, ThermalPredictorEngine } from './thermalModel';

/**
 * 60x-Speed Offline Roast & Ribeye Steak Thermodynamic Simulator.
 * Models a realistic two-zone heat-transfer system:
 *  - Oven/Grill Ambient (Probe B) preheats & oscillates slightly around pit setpoint
 *  - Outer crust thermal reservoir conducts inward to Meat Core (Probe A)
 *  - When pulled from heat (`resting = true`), ambient drops to kitchen room temp (24°C)
 *    while stored crust heat continues conducting inward for realistic +3.0°C Carryover Cooking!
 */
export class SteakCookSimulator {
  private predictor = new ThermalPredictorEngine();
  private presetKey: PresetKey = 'steak_medium_rare';
  private elapsedSec = 0;
  private coreTempC = 14.5;
  private crustTempC = 16.0;
  private ambientTempC = 28.0;
  private pitSetpointC = 210.0;
  private resting = false;
  private injectedFaultA: ProbeFault = 'OK';
  private injectedFaultB: ProbeFault = 'OK';
  private history: TelemetryPoint[] = [];

  constructor(presetKey: PresetKey = 'steak_medium_rare') {
    this.setPreset(presetKey);
    this.reset();
  }

  setPreset(key: PresetKey, customTargetC?: number, customCarryoverC?: number): void {
    this.presetKey = key;
    const p = getPresetByKey(key);
    const target = customTargetC ?? p.targetTempC;
    const margin = customCarryoverC ?? p.carryoverMarginC;
    this.predictor.setTarget(target, margin);
    this.pitSetpointC = (p.recommendedAmbientMinC + p.recommendedAmbientMaxC) / 2;
  }

  setTarget(targetTempC: number, carryoverMarginC?: number): void {
    this.predictor.setTarget(targetTempC, carryoverMarginC);
  }

  setMuted(muted: boolean): void {
    this.predictor.setMuted(muted);
  }

  isMuted(): boolean {
    return this.predictor.isMuted();
  }

  getPresetKey(): PresetKey {
    return this.presetKey;
  }

  getConfig() {
    return this.predictor.getConfig();
  }

  setResting(rest: boolean): void {
    this.resting = rest;
  }

  isResting(): boolean {
    return this.resting;
  }

  injectFault(probeA: ProbeFault, probeB: ProbeFault = 'OK'): void {
    this.injectedFaultA = probeA;
    this.injectedFaultB = probeB;
  }

  getHistory(): readonly TelemetryPoint[] {
    return this.history;
  }

  getLatest(): TelemetryPoint {
    return this.history[this.history.length - 1];
  }

  reset(): TelemetryPoint {
    this.predictor.reset();
    this.elapsedSec = 0;
    this.coreTempC = 14.5;
    this.crustTempC = 16.0;
    this.ambientTempC = this.presetKey === 'sous_vide_steak' ? this.pitSetpointC : 165.0;
    this.resting = false;
    this.injectedFaultA = 'OK';
    this.injectedFaultB = 'OK';
    this.history = [];
    const first = this.predictor.update(0, this.coreTempC, this.ambientTempC, 'OK', 'OK', false);
    this.history.push(first);
    return first;
  }

  /**
   * Advance cook physics by `dtSimSec` simulated seconds (e.g., at 60x speed, 0.25s real = 15s cook).
   */
  step(dtSimSec: number): TelemetryPoint {
    const subSteps = Math.max(1, Math.ceil(dtSimSec / 5));
    const h = dtSimSec / subSteps;

    for (let i = 0; i < subSteps; i++) {
      this.elapsedSec += h;
      const pitWave = Math.sin(this.elapsedSec / 90) * 2.8;
      const targetAmb = this.resting ? 24.0 : this.pitSetpointC + pitWave;
      const ambTau = this.resting ? 45.0 : 95.0;
      this.ambientTempC += ((targetAmb - this.ambientTempC) / ambTau) * h;

      // Two-node radial conduction model:
      // Crust tracks oven rapidly; Core lags crust -> naturally produces ~3°C carryover rise after pull!
      const isSousVide = this.presetKey === 'sous_vide_steak';
      const kAmbToCrust = isSousVide ? 0.0022 : this.resting ? 0.0014 : 0.0016;
      const kCrustToCore = isSousVide ? 0.0018 : 0.00092;

      const dCrust = kAmbToCrust * (this.ambientTempC - this.crustTempC) - 0.35 * kCrustToCore * (this.crustTempC - this.coreTempC);
      const dCore = kCrustToCore * (this.crustTempC - this.coreTempC);

      this.crustTempC += dCrust * h;
      this.coreTempC += dCore * h;
    }

    // Deterministic micro-ripple (±0.06°C) simulating 16-bit ADS1115 PT1000 measurement fidelity
    const noiseA = Math.sin(this.elapsedSec * 0.73) * 0.05;
    const noiseB = Math.cos(this.elapsedSec * 0.51) * 0.12;

    const pt = this.predictor.update(
      this.elapsedSec,
      this.coreTempC + noiseA,
      this.ambientTempC + noiseB,
      this.injectedFaultA,
      this.injectedFaultB,
      this.resting,
    );
    this.history.push(pt);
    if (this.history.length > 360) {
      this.history.shift();
    }
    return pt;
  }
}
