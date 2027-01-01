export type CookState =
  | 'IDLE'
  | 'PREHEATING'
  | 'COOKING'
  | 'CARRYOVER_ALERT'
  | 'TARGET_REACHED'
  | 'FAULT';

export type ProbeFault =
  | 'OK'
  | 'OPEN_CIRCUIT'
  | 'SHORT_GND'
  | 'SHORT_VCC'
  | 'OUT_OF_RANGE'
  | 'DISCONTINUITY';

export interface TelemetryPoint {
  elapsedSec: number;
  coreTempC: number;
  ambientTempC: number;
  targetTempC: number;
  carryoverPullTempC: number;
  slopeCPerMin: number;
  etaSeconds: number;
  state: CookState;
  stallDetected: boolean;
  buzzerActive: boolean;
  probeAFault: ProbeFault;
  probeBFault: ProbeFault;
  resting: boolean;
}

export interface ThermalConfig {
  targetTempC: number;
  carryoverMarginC: number;
  hysteresisC: number;
  emaAlpha: number;
  slopeWindow: number;
}

export class ThermalPredictorEngine {
  private cfg: ThermalConfig;
  private window: Array<{ t: number; core: number }> = [];
  private emaCore = 0;
  private emaAmbient = 0;
  private initA = false;
  private initB = false;
  private smoothedEta = -1;
  private carryoverLatched = false;
  private targetLatched = false;
  private muted = false;

  constructor(cfg?: Partial<ThermalConfig>) {
    this.cfg = {
      targetTempC: 57.0,
      carryoverMarginC: 3.0,
      hysteresisC: 0.5,
      emaAlpha: 0.3,
      slopeWindow: 45,
      ...cfg,
    };
  }

  reset(): void {
    this.window = [];
    this.emaCore = 0;
    this.emaAmbient = 0;
    this.initA = false;
    this.initB = false;
    this.smoothedEta = -1;
    this.carryoverLatched = false;
    this.targetLatched = false;
  }

  setTarget(targetTempC: number, carryoverMarginC?: number): void {
    this.cfg.targetTempC = Math.min(280, Math.max(30, targetTempC));
    if (carryoverMarginC !== undefined) {
      this.cfg.carryoverMarginC = Math.min(10, Math.max(0, carryoverMarginC));
    }
    const pull = this.cfg.targetTempC - this.cfg.carryoverMarginC;
    if (this.initA && this.emaCore < pull - this.cfg.hysteresisC) {
      this.carryoverLatched = false;
      this.targetLatched = false;
    } else if (this.initA && this.emaCore < this.cfg.targetTempC - this.cfg.hysteresisC) {
      this.targetLatched = false;
    }
  }

  setMuted(muted: boolean): void {
    this.muted = muted;
  }

  isMuted(): boolean {
    return this.muted;
  }

  getConfig(): ThermalConfig {
    return { ...this.cfg };
  }

  private computeSlopeCPerSec(): number {
    const n = this.window.length;
    if (n < 4) return 0;
    const t0 = this.window[0].t;
    let sumT = 0;
    let sumY = 0;
    for (let i = 0; i < n; i++) {
      sumT += this.window[i].t - t0;
      sumY += this.window[i].core;
    }
    const meanT = sumT / n;
    const meanY = sumY / n;
    let num = 0;
    let den = 0;
    for (let i = 0; i < n; i++) {
      const dt = this.window[i].t - t0 - meanT;
      const dy = this.window[i].core - meanY;
      num += dt * dy;
      den += dt * dt;
    }
    return den > 1e-6 ? num / den : 0;
  }

  update(
    elapsedSec: number,
    coreTempC: number,
    ambientTempC: number,
    probeAFault: ProbeFault = 'OK',
    probeBFault: ProbeFault = 'OK',
    resting = false,
  ): TelemetryPoint {
    const targetTempC = this.cfg.targetTempC;
    const carryoverPullTempC = targetTempC - this.cfg.carryoverMarginC;

    if (probeBFault === 'OK' && Number.isFinite(ambientTempC)) {
      this.emaAmbient = this.initB
        ? this.cfg.emaAlpha * ambientTempC + (1 - this.cfg.emaAlpha) * this.emaAmbient
        : ambientTempC;
      this.initB = true;
    }

    if (probeAFault !== 'OK' || !Number.isFinite(coreTempC)) {
      return {
        elapsedSec,
        coreTempC: this.emaCore,
        ambientTempC: this.emaAmbient,
        targetTempC,
        carryoverPullTempC,
        slopeCPerMin: 0,
        etaSeconds: -1,
        state: 'FAULT',
        stallDetected: false,
        buzzerActive: !this.muted,
        probeAFault: probeAFault === 'OK' ? 'OPEN_CIRCUIT' : probeAFault,
        probeBFault,
        resting,
      };
    }

    this.emaCore = this.initA
      ? this.cfg.emaAlpha * coreTempC + (1 - this.cfg.emaAlpha) * this.emaCore
      : coreTempC;
    this.initA = true;

    this.window.push({ t: elapsedSec, core: this.emaCore });
    if (this.window.length > this.cfg.slopeWindow) {
      this.window.shift();
    }

    const slopePerSec = this.computeSlopeCPerSec();
    const slopeCPerMin = slopePerSec * 60;

    if (this.emaCore >= targetTempC) {
      this.targetLatched = true;
      this.carryoverLatched = true;
    } else if (this.targetLatched && this.emaCore < targetTempC - this.cfg.hysteresisC) {
      this.targetLatched = false;
    }

    if (this.emaCore >= carryoverPullTempC) {
      this.carryoverLatched = true;
    } else if (this.carryoverLatched && this.emaCore < carryoverPullTempC - this.cfg.hysteresisC) {
      this.carryoverLatched = false;
    }

    const stallDetected =
      !resting &&
      this.window.length >= 10 &&
      this.initB &&
      probeBFault === 'OK' &&
      this.emaAmbient >= 95 &&
      this.emaCore >= 62 &&
      this.emaCore <= 76 &&
      slopeCPerMin < 0.05;

    let state: CookState = 'COOKING';
    let etaSeconds = -1;
    let buzzerActive = false;

    if (this.targetLatched) {
      state = 'TARGET_REACHED';
      etaSeconds = 0;
      buzzerActive = !this.muted;
    } else if (this.carryoverLatched) {
      state = 'CARRYOVER_ALERT';
      etaSeconds = 0;
      buzzerActive = !this.muted;
    } else if (this.window.length < 5 || slopeCPerMin < 0.05) {
      state = this.initB && this.emaAmbient > this.emaCore + 10 ? 'COOKING' : 'PREHEATING';
      etaSeconds = -1;
    } else {
      state = 'COOKING';
      const remaining = Math.max(0, carryoverPullTempC - this.emaCore);
      const etaLinear = remaining / slopePerSec;
      let etaEst = etaLinear;

      if (
        this.initB &&
        probeBFault === 'OK' &&
        this.emaAmbient > this.emaCore + 5 &&
        this.emaAmbient > carryoverPullTempC + 2
      ) {
        const headNow = this.emaAmbient - this.emaCore;
        const headPull = this.emaAmbient - carryoverPullTempC;
        const tau = headNow / slopePerSec;
        const etaNewton = tau * Math.log(headNow / headPull);
        if (Number.isFinite(etaNewton) && etaNewton > 0) {
          etaEst = 0.65 * etaNewton + 0.35 * etaLinear;
        }
      }

      etaEst = Math.min(43200, Math.max(1, etaEst));
      this.smoothedEta = this.smoothedEta < 0 ? etaEst : 0.3 * etaEst + 0.7 * this.smoothedEta;
      etaSeconds = Math.round(this.smoothedEta);
    }

    return {
      elapsedSec,
      coreTempC: Number(this.emaCore.toFixed(2)),
      ambientTempC: Number(this.emaAmbient.toFixed(2)),
      targetTempC,
      carryoverPullTempC,
      slopeCPerMin: Number(slopeCPerMin.toFixed(2)),
      etaSeconds,
      state,
      stallDetected,
      buzzerActive,
      probeAFault,
      probeBFault,
      resting,
    };
  }
}
