import { applyCalibration, CalibrationState } from "./calibration.js";

export type FsmState =
  | "IDLE"
  | "INFLATING"
  | "SETTLING"
  | "TARGET_REACHED"
  | "FAULT_TIMEOUT"
  | "FAULT_UNDERVOLTAGE"
  | "FAULT_OVERPRESSURE"
  | "FAULT_SENSOR";

export interface TelemetryPoint {
  timeSec: number;
  rawKpa: number;
  filteredKpa: number;
  targetKpa: number;
  batteryV: number;
  pumpOn: boolean;
  state: FsmState;
}

export interface InflationSession {
  id: string;
  presetName: string;
  startedAt: string;
  targetKpa: number;
  startKpa: number;
  finalKpa: number;
  durationSec: number;
  minBatteryV: number;
  peakPulsationKpa: number;
  outcome: FsmState;
  points: TelemetryPoint[];
}

export interface SimConfig {
  presetName: string;
  startKpa: number;
  targetKpa: number;
  batteryStartV: number;
  pulsationAmpKpa: number;
  flowRateKpaPerSec: number;
  simulateOverheatTimeout?: boolean;
  calibration: CalibrationState;
}

export const HYSTERESIS_KPA = 3.4473786; // 0.50 PSI
export const HOSE_DROP_KPA = 4.1368544;  // 0.60 PSI
export const MAX_RUN_SEC = 600;          // 10 minutes overheat timeout
export const UVLO_CUTOFF_V = 9.6;        // 3S 3.2V/cell hard shutoff
export const UVLO_WARN_V = 9.9;          // 3S 3.3V/cell warning
export const OVERPRESSURE_KPA = 930.7922; // 135 PSI hard cap

export class MedianEmaFilter {
  private ring: number[] = [];
  private ema = 0;
  private initialized = false;

  constructor(private readonly windowSize = 5, private readonly tauIdleSec = 0.12, private readonly tauPumpSec = 0.25) {}

  reset(): void {
    this.ring = [];
    this.ema = 0;
    this.initialized = false;
  }

  update(sample: number, pumpOn: boolean, dtSec = 0.25): number {
    this.ring.push(sample);
    if (this.ring.length > this.windowSize) {
      this.ring.shift();
    }
    const sorted = [...this.ring].sort((a, b) => a - b);
    const med = sorted[Math.floor(sorted.length / 2)];
    const tau = pumpOn ? this.tauPumpSec : this.tauIdleSec;
    const alpha = Math.min(1, Math.max(0.05, 1 - Math.exp(-dtSec / tau)));
    if (!this.initialized) {
      this.ema = med;
      this.initialized = true;
    } else {
      this.ema = alpha * med + (1 - alpha) * this.ema;
    }
    return this.ema;
  }
}

export class InflationSimulator {
  private filter = new MedianEmaFilter(5, 0.12, 0.25);
  public state: FsmState = "IDLE";
  public pumpOn = false;
  public trueTireKpa: number;
  public filteredKpa: number;
  public batteryV: number;
  public elapsedSec = 0;
  public pumpRunSec = 0;
  public settleSec = 0;
  public settleRetries = 0;
  public points: TelemetryPoint[] = [];
  public peakPulsationKpa = 0;
  public minBatteryV: number;
  private tickIdx = 0;

  constructor(public readonly cfg: SimConfig) {
    this.trueTireKpa = cfg.startKpa;
    this.filteredKpa = cfg.startKpa;
    this.batteryV = cfg.batteryStartV;
    this.minBatteryV = cfg.batteryStartV;
  }

  start(): void {
    this.filter.reset();
    this.elapsedSec = 0;
    this.pumpRunSec = 0;
    this.settleSec = 0;
    this.settleRetries = 0;
    this.points = [];
    this.peakPulsationKpa = 0;
    this.tickIdx = 0;

    // Prime filter with initial static reading
    for (let i = 0; i < 7; i++) {
      this.filteredKpa = this.filter.update(applyCalibration(this.cfg.calibration, this.trueTireKpa), false);
    }

    if (this.cfg.batteryStartV < UVLO_CUTOFF_V) {
      this.state = "FAULT_UNDERVOLTAGE";
      this.pumpOn = false;
    } else if (this.filteredKpa >= this.cfg.targetKpa - HYSTERESIS_KPA) {
      this.state = "TARGET_REACHED";
      this.pumpOn = false;
    } else {
      this.state = "INFLATING";
      this.pumpOn = true;
    }
    this.recordPoint(this.trueTireKpa);
  }

  step(dtSec = 0.2): TelemetryPoint {
    this.tickIdx++;
    this.elapsedSec = Number((this.elapsedSec + dtSec).toFixed(2));

    // Simulate motor load sag & pressure physics
    if (this.pumpOn) {
      const rate = this.cfg.simulateOverheatTimeout ? 0.01 : this.cfg.flowRateKpaPerSec;
      this.trueTireKpa += rate * dtSec;
      // 3S pack voltage sag under 15-25A compressor load + gradual discharge
      const sag = 0.35 + (this.pumpRunSec / 600) * 0.45;
      this.batteryV = Math.max(8.5, Number((this.cfg.batteryStartV - sag).toFixed(2)));
    } else {
      // Battery recovers slightly when motor stops
      const drain = (this.pumpRunSec / 600) * 0.3;
      this.batteryV = Math.max(8.5, Number((this.cfg.batteryStartV - drain).toFixed(2)));
    }
    if (this.batteryV < this.minBatteryV) {
      this.minBatteryV = this.batteryV;
    }

    // Raw sensor reading: true tire pressure + hose backpressure + piston stroke ripple/spike
    const pistonRipple = this.pumpOn
      ? Math.sin(this.tickIdx * 1.35) * this.cfg.pulsationAmpKpa +
        (this.tickIdx % 11 === 0 ? this.cfg.pulsationAmpKpa * 1.4 : 0)
      : 0;
    const hoseOffset = this.pumpOn ? HOSE_DROP_KPA : 0;
    const rawMeasuredKpa = Math.max(0, this.trueTireKpa + hoseOffset + pistonRipple);
    if (Math.abs(pistonRipple) > this.peakPulsationKpa) {
      this.peakPulsationKpa = Math.abs(pistonRipple);
    }

    const calKpa = applyCalibration(this.cfg.calibration, rawMeasuredKpa);
    this.filteredKpa = this.filter.update(calKpa, this.pumpOn, dtSec);

    // Safety priority checks mirroring firmware airgauge_fsm.c 1:1
    if (this.filteredKpa >= OVERPRESSURE_KPA) {
      this.pumpOn = false;
      this.state = "FAULT_OVERPRESSURE";
    } else if ((this.state === "INFLATING" || this.state === "SETTLING") && this.batteryV < UVLO_CUTOFF_V) {
      this.pumpOn = false;
      this.state = "FAULT_UNDERVOLTAGE";
    } else if (this.state === "INFLATING") {
      this.pumpRunSec = Number((this.pumpRunSec + dtSec).toFixed(2));
      if (this.pumpRunSec >= MAX_RUN_SEC) {
        this.pumpOn = false;
        this.state = "FAULT_TIMEOUT";
      } else if (this.filteredKpa >= this.cfg.targetKpa + HOSE_DROP_KPA) {
        this.pumpOn = false;
        this.settleSec = 0;
        this.state = "SETTLING";
      }
    } else if (this.state === "SETTLING") {
      this.pumpOn = false;
      this.settleSec = Number((this.settleSec + dtSec).toFixed(2));
      if (this.settleSec >= 0.6) {
        if (this.filteredKpa >= this.cfg.targetKpa - 1.034 || this.settleRetries >= 3) {
          this.state = "TARGET_REACHED";
        } else {
          this.settleRetries++;
          this.pumpOn = true;
          this.state = "INFLATING";
        }
      }
    }

    return this.recordPoint(rawMeasuredKpa);
  }

  isFinished(): boolean {
    return (
      this.state === "TARGET_REACHED" ||
      this.state === "FAULT_TIMEOUT" ||
      this.state === "FAULT_UNDERVOLTAGE" ||
      this.state === "FAULT_OVERPRESSURE" ||
      this.state === "FAULT_SENSOR"
    );
  }

  toSession(): InflationSession {
    return {
      id: `run-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
      presetName: this.cfg.presetName,
      startedAt: new Date().toISOString(),
      targetKpa: this.cfg.targetKpa,
      startKpa: this.cfg.startKpa,
      finalKpa: this.filteredKpa,
      durationSec: this.elapsedSec,
      minBatteryV: this.minBatteryV,
      peakPulsationKpa: Number(this.peakPulsationKpa.toFixed(2)),
      outcome: this.state,
      points: [...this.points],
    };
  }

  private recordPoint(rawKpa: number): TelemetryPoint {
    const pt: TelemetryPoint = {
      timeSec: this.elapsedSec,
      rawKpa: Number(rawKpa.toFixed(2)),
      filteredKpa: Number(this.filteredKpa.toFixed(2)),
      targetKpa: Number(this.cfg.targetKpa.toFixed(2)),
      batteryV: this.batteryV,
      pumpOn: this.pumpOn,
      state: this.state,
    };
    this.points.push(pt);
    return pt;
  }
}

export function runFullSimulation(cfg: SimConfig, dtSec = 0.25, maxSteps = 3000): InflationSession {
  const sim = new InflationSimulator(cfg);
  sim.start();
  let steps = 0;
  while (!sim.isFinished() && steps < maxSteps) {
    sim.step(dtSec);
    steps++;
  }
  return sim.toSession();
}
