import {
  type DeviceConfig,
  type DeviceMessage,
  type DeviceStats,
  type DriveDir,
  type DriveState,
  type TelemetrySample,
  FACTORY_THRESH_MA,
  HARD_OC_MA,
  milliampsToTorqueMnm,
  validateThresholds,
} from "./protocol.js";

export type ScrewProfileId = "phone_m14" | "laptop_m20" | "chassis_m25" | "seized_fault";

export interface ScrewProfile {
  id: ScrewProfileId;
  label: string;
  targetLoadMa: number;
  rundownMs: number;
  slopeMaPerMs: number;
  description: string;
}

export const SCREW_PROFILES: Record<ScrewProfileId, ScrewProfile> = {
  phone_m14: {
    id: "phone_m14",
    label: "Smartphone Logic Board (M1.4 · ~0.05 N·m)",
    targetLoadMa: 340,
    rundownMs: 130,
    slopeMaPerMs: 4.5,
    description: "Delicate micro-screw; requires Tier 1 (250 mA) to prevent thread stripping.",
  },
  laptop_m20: {
    id: "laptop_m20",
    label: "Laptop / Drone Frame (M2.0 · ~0.15 N·m)",
    targetLoadMa: 820,
    rundownMs: 150,
    slopeMaPerMs: 6.2,
    description: "Medium brass insert screw; pairs with Tier 2 (650 mA).",
  },
  chassis_m25: {
    id: "chassis_m25",
    label: "Chassis / Appliance (M2.5 · ~0.30 N·m)",
    targetLoadMa: 1420,
    rundownMs: 165,
    slopeMaPerMs: 9.0,
    description: "High-torque machine screw; pairs with Tier 3 (1250 mA).",
  },
  seized_fault: {
    id: "seized_fault",
    label: "Seized / Shorted Fault (>1650 mA)",
    targetLoadMa: 1780,
    rundownMs: 55,
    slopeMaPerMs: 42.0,
    description: "Simulates jammed rotor or cross-threaded screw tripping 2 ms hard overcurrent.",
  },
};

export interface SpinDriveTransport {
  readonly kind: "simulator" | "webserial";
  sendCommand(cmd: string): Promise<DeviceMessage>;
  onTelemetry(listener: (sample: TelemetrySample) => void): () => void;
  disconnect(): Promise<void>;
}

/**
 * Deterministic physics + firmware-parity simulator mirroring firmware/src/torque_fsm.cpp.
 * Allows complete calibration, waveform inspection, and screw analytics without USB hardware.
 */
export class OfflineSpinDriveSimulator implements SpinDriveTransport {
  readonly kind = "simulator" as const;

  private config: DeviceConfig = {
    level: 1,
    thresh_ma: [...FACTORY_THRESH_MA],
    soft_ms: 80,
    debounce_ms: 25,
    relief_ms: 22,
  };

  private stats: DeviceStats = {
    total_screws: 0,
    tier_screws: [0, 0, 0],
    stalls: 0,
    overcurrents: 0,
    vbat_mv: 3980,
  };

  private listeners = new Set<(s: TelemetrySample) => void>();

  onTelemetry(listener: (sample: TelemetrySample) => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  async disconnect(): Promise<void> {
    this.listeners.clear();
  }

  getConfigSnapshot(): DeviceConfig {
    return {
      ...this.config,
      thresh_ma: [...this.config.thresh_ma],
    };
  }

  getStatsSnapshot(): DeviceStats {
    return {
      ...this.stats,
      tier_screws: [...this.stats.tier_screws],
    };
  }

  async sendCommand(cmd: string): Promise<DeviceMessage> {
    const trimmed = cmd.trim();
    if (trimmed === "PING") {
      return { type: "pong", fw: "1.0.0-sim", model: "SpinDrive-Mini" };
    }
    if (trimmed === "GET_CONFIG") {
      return { type: "config", ...this.getConfigSnapshot() };
    }
    if (trimmed === "GET_STATS") {
      return { type: "stats", ...this.getStatsSnapshot() };
    }
    if (trimmed === "RESET_STATS") {
      this.stats = {
        total_screws: 0,
        tier_screws: [0, 0, 0],
        stalls: 0,
        overcurrents: 0,
        vbat_mv: this.stats.vbat_mv,
      };
      return { type: "stats", ...this.getStatsSnapshot() };
    }
    if (trimmed.startsWith("SET_LEVEL ")) {
      const lvl = Number(trimmed.slice(10).trim());
      if (lvl === 1 || lvl === 2 || lvl === 3) {
        this.config.level = lvl;
        return { type: "config", ...this.getConfigSnapshot() };
      }
      return { type: "error", code: "INVALID_LEVEL" };
    }
    if (trimmed.startsWith("SET_THRESH ")) {
      const parts = trimmed
        .slice(11)
        .trim()
        .split(/\s+/)
        .map((s) => Number(s));
      if (parts.length === 3 && validateThresholds(parts[0], parts[1], parts[2]) === null) {
        this.config.thresh_ma = [parts[0], parts[1], parts[2]];
        return { type: "config", ...this.getConfigSnapshot() };
      }
      return { type: "error", code: "INVALID_THRESHOLDS" };
    }
    if (trimmed === "STREAM ON") {
      return { type: "stream", enabled: true };
    }
    if (trimmed === "STREAM OFF") {
      return { type: "stream", enabled: false };
    }
    return { type: "error", code: "UNKNOWN_CMD" };
  }

  /**
   * Simulate a complete fastening/loosening cycle at 1 ms resolution and emit telemetry trace.
   */
  simulateDriveCycle(
    dir: Exclude<DriveDir, "NONE">,
    profileId: ScrewProfileId,
  ): {
    samples: TelemetrySample[];
    outcome: "STALL_PROTECTED" | "OVERCURRENT_TRIP" | "COMPLETED";
    peakMa: number;
    tripTorqueNm: number;
  } {
    const profile = SCREW_PROFILES[profileId];
    const threshMa = this.config.thresh_ma[this.config.level - 1];
    const samples: TelemetrySample[] = [];

    let state: DriveState = "SOFT_START";
    let stateElapsed = 0;
    let driveElapsed = 0;
    let stallAccum = 0;
    let ocAccum = 0;
    let outcome: "STALL_PROTECTED" | "OVERCURRENT_TRIP" | "COMPLETED" = "COMPLETED";
    let peakMa = 0;
    let tripTorqueNm = 0;

    // Median-3 + EMA filter mirroring C++ firmware/src/current_filter.cpp
    const win = [110, 110, 110];
    let winIdx = 0;
    let filtMa = 110;
    const alpha = 0.25;

    const totalMs = 460;
    for (let t = 0; t < totalMs; t++) {
      stateElapsed++;
      let rawMa = 0;
      let pwmPct = 0;
      let outDir: DriveDir = "NONE";

      // Deterministic small brush ripple (no Math.random so E2E/unit tests are 100% reproducible)
      const ripple = Math.sin(t * 0.45) * 9 + Math.cos(t * 1.1) * 5;

      if (state === "SOFT_START" || state === "RUNNING") {
        driveElapsed++;
        outDir = dir;
        if (state === "SOFT_START") {
          pwmPct = Math.min(100, Math.round(25 + (75 * stateElapsed) / this.config.soft_ms));
        } else {
          pwmPct = 100;
        }

        if (t < 32) {
          // Startup commutator inrush transient (ignored by 60 ms blanking window)
          rawMa = Math.max(115, 390 - t * 8.2 + ripple);
        } else if (t < profile.rundownMs) {
          // Free-spin screw rundown
          rawMa = 112 + ripple;
        } else {
          // Screw head seats and torque ramps up
          const ramp = (t - profile.rundownMs) * profile.slopeMaPerMs;
          rawMa = Math.min(profile.targetLoadMa, 112 + ramp) + ripple;
        }
        // Inject a realistic single-sample brush spike at t=110ms to demonstrate median-3 rejection
        if (t === 110) {
          rawMa += 420;
        }
      } else if (state === "BRAKING") {
        rawMa = Math.max(0, 85 - stateElapsed * 2.0);
        pwmPct = 0;
        outDir = "NONE";
      } else if (state === "RELIEF_PULSE") {
        rawMa = 155 + ripple * 0.5;
        pwmPct = 35;
        outDir = dir === "FWD" ? "REV" : "FWD";
      } else {
        rawMa = 0;
        pwmPct = 0;
        outDir = "NONE";
      }

      rawMa = Math.max(0, rawMa);
      win[winIdx] = rawMa;
      winIdx = (winIdx + 1) % 3;
      const sorted = [...win].sort((a, b) => a - b);
      const med = sorted[1];
      filtMa = alpha * med + (1 - alpha) * filtMa;
      if (filtMa > peakMa) peakMa = filtMa;

      // Hard overcurrent check (bypasses blanking)
      if ((state === "SOFT_START" || state === "RUNNING") && rawMa >= HARD_OC_MA) {
        ocAccum++;
        if (ocAccum >= 2) {
          this.stats.overcurrents++;
          outcome = "OVERCURRENT_TRIP";
          tripTorqueNm = milliampsToTorqueMnm(filtMa) / 1000;
          state = "FAULT_OVERCURRENT";
          stateElapsed = 0;
        }
      } else {
        ocAccum = 0;
      }

      // Normal FSM progression
      if (state === "SOFT_START" && stateElapsed >= this.config.soft_ms) {
        state = "RUNNING";
        stateElapsed = 0;
      } else if (state === "RUNNING") {
        if (driveElapsed >= 60 && filtMa >= threshMa) {
          stallAccum++;
          if (stallAccum >= this.config.debounce_ms) {
            this.stats.stalls++;
            if (dir === "FWD") {
              this.stats.total_screws++;
              this.stats.tier_screws[this.config.level - 1]++;
            }
            outcome = "STALL_PROTECTED";
            tripTorqueNm = milliampsToTorqueMnm(filtMa) / 1000;
            state = "BRAKING";
            stateElapsed = 0;
          }
        } else {
          stallAccum = 0;
        }
      } else if (state === "BRAKING" && stateElapsed >= 40) {
        state = this.config.relief_ms > 0 ? "RELIEF_PULSE" : "STALL_LOCKED";
        stateElapsed = 0;
      } else if (state === "RELIEF_PULSE" && stateElapsed >= this.config.relief_ms) {
        state = "STALL_LOCKED";
        stateElapsed = 0;
      }

      // Sample every 2 ms for crisp oscilloscope curve without excessive DOM overhead
      if (t % 2 === 0 || state === "BRAKING" || state === "RELIEF_PULSE") {
        const sample: TelemetrySample = {
          t_ms: t,
          state,
          dir: outDir,
          level: this.config.level,
          i_raw_ma: Number(rawMa.toFixed(1)),
          i_filt_ma: Number(filtMa.toFixed(1)),
          pwm_pct: pwmPct,
          torque_mnm: Number(milliampsToTorqueMnm(filtMa).toFixed(1)),
          vbat_mv: this.stats.vbat_mv,
          led: 1,
          screws: this.stats.total_screws,
        };
        samples.push(sample);
        for (const fn of this.listeners) {
          fn(sample);
        }
      }
    }

    // Slight realistic battery sag per drive cycle
    this.stats.vbat_mv = Math.max(3450, this.stats.vbat_mv - 2);
    if (tripTorqueNm === 0) {
      tripTorqueNm = milliampsToTorqueMnm(peakMa) / 1000;
    }

    return {
      samples,
      outcome,
      peakMa: Number(peakMa.toFixed(1)),
      tripTorqueNm: Number(tripTorqueNm.toFixed(3)),
    };
  }
}
