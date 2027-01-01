/**
 * 200 Hz TypeScript mirror of TrackCam AI firmware (components/trackcam_core/).
 * Enforces exact Phase 1 MECHANICAL_INTERFACE.json limits, PID deadzone & anti-windup,
 * zero-acceleration lookahead S-curve planning, 3 presets, double-click privacy (-90°),
 * Hall-effect homing & USB-CDC/WebSerial protocol compatibility.
 */

export const MECHANICAL_LIMITS = {
  panHardMin: -140,
  panHardMax: 140,
  panSoftMin: -138,
  panSoftMax: 138,
  tiltTrackMin: -30,
  tiltTrackMax: 60,
  tiltSoftMax: 58,
  tiltHardMin: -90,
  tiltPrivacyPark: -90,
  controlHz: 200,
  controlDt: 0.005,
  fovH: 70, // half-FOV = 35 deg
  fovV: 45, // half-FOV = 22.5 deg
} as const;

export type GimbalState =
  | "HOMING"
  | "IDLE"
  | "TRACKING"
  | "PRESET_MOVE"
  | "PRIVACY_PARKING"
  | "PRIVACY_PARKED"
  | "FAULT";

export interface PidParams {
  kp: number;
  ki: number;
  kd: number;
  deadzone: number; // normalized [0..0.25]
  derivAlpha: number;
  integralLimit: number;
  outputLimit: number;
}

export interface MotionProfile {
  maxVel: number; // deg/s
  maxAccel: number; // deg/s^2
  maxJerk: number; // deg/s^3
}

export interface PresetSlot {
  slot: 1 | 2 | 3;
  pan: number;
  tilt: number;
}

export interface GimbalTelemetry {
  tickMs: number;
  state: GimbalState;
  pan: number;
  tilt: number;
  panVel: number;
  tiltVel: number;
  panAccel: number;
  tiltAccel: number;
  targetPan: number;
  targetTilt: number;
  panEnabled: boolean;
  tiltEnabled: boolean;
  hallPan: boolean;
  hallTilt: boolean;
  activePreset: 0 | 1 | 2 | 3;
  rgbHex: string;
}

export const DEFAULT_PID: PidParams = {
  kp: 1.45,
  ki: 0.08,
  kd: 0.12,
  deadzone: 0.035,
  derivAlpha: 0.25,
  integralLimit: 20,
  outputLimit: 110,
};

export const DEFAULT_PROFILE: MotionProfile = {
  maxVel: 110,
  maxAccel: 260,
  maxJerk: 900,
};

export const TUNING_PROFILES: Record<
  "cinema" | "responsive" | "lock",
  { pid: PidParams; profile: MotionProfile }
> = {
  cinema: {
    pid: { ...DEFAULT_PID, kp: 1.25, ki: 0.06, kd: 0.15, deadzone: 0.045, outputLimit: 90 },
    profile: { maxVel: 90, maxAccel: 200, maxJerk: 650 },
  },
  responsive: {
    pid: { ...DEFAULT_PID, kp: 1.85, ki: 0.1, kd: 0.12, deadzone: 0.025, outputLimit: 135 },
    profile: { maxVel: 135, maxAccel: 340, maxJerk: 1200 },
  },
  lock: {
    pid: { ...DEFAULT_PID, kp: 1.0, ki: 0.04, kd: 0.18, deadzone: 0.08, outputLimit: 75 },
    profile: { maxVel: 75, maxAccel: 180, maxJerk: 550 },
  },
};

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

class PidAxis {
  params: PidParams;
  private integral = 0;
  private prevEff = 0;
  private filteredDeriv = 0;
  private initialized = false;

  constructor(params: PidParams) {
    this.params = { ...params };
  }

  reset(): void {
    this.integral = 0;
    this.prevEff = 0;
    this.filteredDeriv = 0;
    this.initialized = false;
  }

  update(errorNorm: number, fovScaleDeg: number, dt: number): number {
    if (!Number.isFinite(errorNorm) || dt <= 0) return 0;
    const clamped = clamp(errorNorm, -1.5, 1.5);
    const absE = Math.abs(clamped);
    let effNorm = 0;
    if (absE > this.params.deadzone) {
      effNorm = clamped > 0 ? clamped - this.params.deadzone : clamped + this.params.deadzone;
    }
    const effDeg = effNorm * fovScaleDeg;
    if (effDeg === 0) {
      this.integral *= Math.max(0, 1 - 4 * dt);
      if (Math.abs(this.integral) < 1e-4) this.integral = 0;
    } else {
      this.integral = clamp(
        this.integral + effDeg * dt,
        -this.params.integralLimit,
        this.params.integralLimit,
      );
    }
    const rawDeriv = this.initialized ? (effDeg - this.prevEff) / dt : 0;
    this.initialized = true;
    this.filteredDeriv += this.params.derivAlpha * (rawDeriv - this.filteredDeriv);
    this.prevEff = effDeg;
    const cmd =
      this.params.kp * effDeg + this.params.ki * this.integral + this.params.kd * this.filteredDeriv;
    return clamp(cmd, -this.params.outputLimit, this.params.outputLimit);
  }
}

class SCurveAxis {
  pos = 0;
  vel = 0;
  accel = 0;
  minDeg: number;
  maxDeg: number;
  profile: MotionProfile;

  constructor(minDeg: number, maxDeg: number, profile: MotionProfile) {
    this.minDeg = minDeg;
    this.maxDeg = maxDeg;
    this.profile = { ...profile };
  }

  reset(posDeg: number): void {
    this.pos = clamp(posDeg, this.minDeg, this.maxDeg);
    this.vel = 0;
    this.accel = 0;
  }

  private applyAccel(targetAccel: number, dt: number): void {
    const { maxVel, maxAccel, maxJerk } = this.profile;
    const clampedA = clamp(targetAccel, -maxAccel, maxAccel);
    const maxDa = maxJerk * dt;
    const da = clamp(clampedA - this.accel, -maxDa, maxDa);
    const prevA = this.accel;
    this.accel = clamp(this.accel + da, -maxAccel, maxAccel);
    const prevV = this.vel;
    this.vel = clamp(this.vel + 0.5 * (prevA + this.accel) * dt, -maxVel, maxVel);
    this.pos += 0.5 * (prevV + this.vel) * dt;

    if (this.pos <= this.minDeg) {
      this.pos = this.minDeg;
      if (this.vel < 0) this.vel = 0;
      if (this.accel < 0) this.accel = 0;
    } else if (this.pos >= this.maxDeg) {
      this.pos = this.maxDeg;
      if (this.vel > 0) this.vel = 0;
      if (this.accel > 0) this.accel = 0;
    }
  }

  stepToPosition(targetDeg: number, dt: number): number {
    const goal = clamp(targetDeg, this.minDeg, this.maxDeg);
    const err = goal - this.pos;
    if (Math.abs(err) < 0.01 && Math.abs(this.vel) < 0.25 && Math.abs(this.accel) < 2.0) {
      this.pos = goal;
      this.vel = 0;
      this.accel = 0;
      return this.pos;
    }
    const { maxVel, maxAccel, maxJerk } = this.profile;
    const t0 = Math.abs(this.accel) / maxJerk;
    const velPred = this.vel + 0.5 * this.accel * t0;
    const posPred = this.pos + this.vel * t0 + (1 / 3) * this.accel * t0 * t0;
    const errPred = goal - posPred;
    const dir = errPred >= 0 ? 1 : -1;
    const dist = Math.abs(errPred);
    const aE = 0.7 * maxAccel;
    const jE = 0.7 * maxJerk;
    const dCrit = (aE * aE * aE) / (jE * jE);
    const vSc =
      dist <= dCrit
        ? Math.cbrt(dist * dist * jE)
        : 0.5 * (-(aE * aE) / jE + Math.sqrt(((aE * aE) / jE) ** 2 + 8 * aE * dist));
    const vLin = 4.5 * dist;
    const desiredVel = dir * Math.min(maxVel, vLin, vSc);
    const desiredA = clamp(16 * (desiredVel - velPred), -maxAccel, maxAccel);
    this.applyAccel(desiredA, dt);
    return this.pos;
  }

  stepToVelocity(desiredVelDegS: number, dt: number): number {
    const { maxVel, maxAccel, maxJerk } = this.profile;
    let vCmd = clamp(desiredVelDegS, -maxVel, maxVel);
    const distMax = Math.max(0, this.maxDeg - this.pos);
    const distMin = Math.max(0, this.pos - this.minDeg);
    if (vCmd > 0) {
      vCmd = Math.min(vCmd, Math.sqrt(2 * 0.7 * maxAccel * distMax));
    } else if (vCmd < 0) {
      vCmd = Math.max(vCmd, -Math.sqrt(2 * 0.7 * maxAccel * distMin));
    }
    const vErr = vCmd - this.vel;
    const aCap = Math.sqrt(2 * maxJerk * Math.abs(vErr));
    const desiredA = clamp(clamp(vErr / 0.025, -maxAccel, maxAccel), -aCap, aCap);
    this.applyAccel(desiredA, dt);
    return this.pos;
  }

  isSettledAt(targetDeg: number, posTol = 0.12, velTol = 0.6): boolean {
    return Math.abs(this.pos - targetDeg) <= posTol && Math.abs(this.vel) <= velTol;
  }
}

export class GimbalEngine {
  private panPid = new PidAxis(DEFAULT_PID);
  private tiltPid = new PidAxis(DEFAULT_PID);
  private profile: MotionProfile = { ...DEFAULT_PROFILE };
  private panAxis = new SCurveAxis(
    MECHANICAL_LIMITS.panSoftMin,
    MECHANICAL_LIMITS.panSoftMax,
    DEFAULT_PROFILE,
  );
  private tiltAxis = new SCurveAxis(
    MECHANICAL_LIMITS.tiltTrackMin,
    MECHANICAL_LIMITS.tiltSoftMax,
    DEFAULT_PROFILE,
  );

  presets: [PresetSlot, PresetSlot, PresetSlot] = [
    { slot: 1, pan: 0, tilt: 0 },
    { slot: 2, pan: 45, tilt: 12 },
    { slot: 3, pan: 0, tilt: -28 },
  ];

  private state: GimbalState = "IDLE";
  private tickMs = 0;
  private targetPan = 0;
  private targetTilt = 0;
  private activePreset: 0 | 1 | 2 | 3 = 1;
  private trackErrX = 0;
  private trackErrY = 0;
  private trackConf = 0;
  private lastTrackMs = 0;
  private panEnabled = true;
  private tiltEnabled = true;
  private hallPan = false;
  private hallTilt = false;
  private homingTimerMs = 0;
  private lastClickMs = -10000;

  getPid(): PidParams {
    return { ...this.panPid.params };
  }

  getProfile(): MotionProfile {
    return { ...this.profile };
  }

  setPid(pid: PidParams): void {
    this.panPid.params = { ...pid };
    this.tiltPid.params = { ...pid };
  }

  setProfile(profile: MotionProfile): void {
    this.profile = { ...profile };
    this.panAxis.profile = { ...profile };
    this.tiltAxis.profile = { ...profile };
  }

  private syncTiltLimits(): void {
    if (this.state === "PRIVACY_PARKING" || this.state === "PRIVACY_PARKED") {
      this.tiltAxis.minDeg = MECHANICAL_LIMITS.tiltHardMin;
      this.tiltAxis.maxDeg = MECHANICAL_LIMITS.tiltSoftMax;
    } else {
      this.tiltAxis.minDeg = MECHANICAL_LIMITS.tiltTrackMin;
      this.tiltAxis.maxDeg = MECHANICAL_LIMITS.tiltSoftMax;
    }
  }

  startHoming(): void {
    this.panEnabled = true;
    this.tiltEnabled = true;
    this.panPid.reset();
    this.tiltPid.reset();
    this.homingTimerMs = 0;
    this.state = "HOMING";
    this.tiltAxis.minDeg = MECHANICAL_LIMITS.tiltHardMin;
  }

  stop(): void {
    this.panPid.reset();
    this.tiltPid.reset();
    this.targetPan = this.panAxis.pos;
    this.targetTilt = this.tiltAxis.pos;
    if (this.state !== "FAULT" && this.state !== "PRIVACY_PARKED") {
      this.state = "IDLE";
    }
  }

  gotoAngles(pan: number, tilt: number): void {
    if (this.state === "FAULT") return;
    this.panEnabled = true;
    this.tiltEnabled = true;
    this.panPid.reset();
    this.tiltPid.reset();
    this.targetPan = clamp(pan, MECHANICAL_LIMITS.panSoftMin, MECHANICAL_LIMITS.panSoftMax);
    this.targetTilt = clamp(tilt, MECHANICAL_LIMITS.tiltTrackMin, MECHANICAL_LIMITS.tiltSoftMax);
    this.state = "PRESET_MOVE";
    if (this.tiltAxis.pos < MECHANICAL_LIMITS.tiltTrackMin) {
      this.tiltAxis.minDeg = MECHANICAL_LIMITS.tiltHardMin;
    } else {
      this.syncTiltLimits();
    }
  }

  recallPreset(slot: 1 | 2 | 3): void {
    const p = this.presets[slot - 1];
    this.activePreset = slot;
    this.gotoAngles(p.pan, p.tilt);
  }

  savePreset(slot: 1 | 2 | 3, pan?: number, tilt?: number): void {
    const pPan = clamp(pan ?? this.panAxis.pos, MECHANICAL_LIMITS.panSoftMin, MECHANICAL_LIMITS.panSoftMax);
    const pTilt = clamp(tilt ?? this.tiltAxis.pos, MECHANICAL_LIMITS.tiltTrackMin, MECHANICAL_LIMITS.tiltSoftMax);
    this.presets[slot - 1] = { slot, pan: Number(pPan.toFixed(1)), tilt: Number(pTilt.toFixed(1)) };
  }

  setPrivacyMode(enable: boolean): void {
    if (this.state === "FAULT") return;
    this.panPid.reset();
    this.tiltPid.reset();
    if (enable) {
      this.panEnabled = true;
      this.tiltEnabled = true;
      this.targetPan = 0;
      this.targetTilt = MECHANICAL_LIMITS.tiltPrivacyPark;
      this.activePreset = 0;
      this.state = "PRIVACY_PARKING";
      this.syncTiltLimits();
    } else {
      this.recallPreset(1);
    }
  }

  /**
   * Simulates hardware SW1 button click (double-click <= 400 ms toggles Privacy Mode;
   * single click cycles presets).
   */
  pressHardwareButton(nowMs?: number): "double_click_privacy" | "single_click_preset" {
    const t = nowMs ?? this.tickMs;
    if (t - this.lastClickMs <= 400) {
      this.lastClickMs = -10000;
      const inPrivacy = this.state === "PRIVACY_PARKING" || this.state === "PRIVACY_PARKED";
      this.setPrivacyMode(!inPrivacy);
      return "double_click_privacy";
    }
    this.lastClickMs = t;
    if (this.state !== "PRIVACY_PARKING" && this.state !== "PRIVACY_PARKED") {
      const nextSlot = (((this.activePreset || 1) % 3) + 1) as 1 | 2 | 3;
      this.recallPreset(nextSlot);
    }
    return "single_click_preset";
  }

  setTrackingError(errX: number, errY: number, conf: number): void {
    if (
      this.state === "FAULT" ||
      this.state === "HOMING" ||
      this.state === "PRIVACY_PARKING" ||
      this.state === "PRIVACY_PARKED"
    ) {
      return;
    }
    this.trackErrX = clamp(errX, -1.5, 1.5);
    this.trackErrY = clamp(errY, -1.5, 1.5);
    this.trackConf = clamp(conf, 0, 1);
    this.lastTrackMs = this.tickMs;
    if (this.trackConf >= 0.25) {
      this.panEnabled = true;
      this.tiltEnabled = true;
      this.activePreset = 0;
      this.state = "TRACKING";
      this.syncTiltLimits();
    }
  }

  private rgbForState(): string {
    switch (this.state) {
      case "HOMING":
        return "#38bdf8";
      case "IDLE":
        return "#0ea5e9";
      case "TRACKING":
        return "#10b981";
      case "PRESET_MOVE":
        return "#6366f1";
      case "PRIVACY_PARKING":
      case "PRIVACY_PARKED":
        return "#ea7a36";
      case "FAULT":
        return "#ef4444";
    }
  }

  tick(dt = MECHANICAL_LIMITS.controlDt): GimbalTelemetry {
    this.tickMs += Math.round(dt * 1000);

    switch (this.state) {
      case "HOMING": {
        this.homingTimerMs += Math.round(dt * 1000);
        this.panAxis.stepToPosition(0, dt);
        this.tiltAxis.stepToPosition(0, dt);
        this.hallPan = Math.abs(this.panAxis.pos) < 1.5;
        this.hallTilt = Math.abs(this.tiltAxis.pos) < 1.5;
        if (
          this.homingTimerMs >= 350 &&
          this.panAxis.isSettledAt(0, 0.25, 1.0) &&
          this.tiltAxis.isSettledAt(0, 0.25, 1.0)
        ) {
          this.panAxis.reset(0);
          this.tiltAxis.reset(0);
          this.hallPan = false;
          this.hallTilt = false;
          this.targetPan = 0;
          this.targetTilt = 0;
          this.activePreset = 1;
          this.state = "IDLE";
          this.syncTiltLimits();
        }
        break;
      }
      case "TRACKING": {
        const lost = this.tickMs - this.lastTrackMs > 900 || this.trackConf < 0.25;
        if (lost) {
          this.panAxis.stepToVelocity(0, dt);
          this.tiltAxis.stepToVelocity(0, dt);
          if (Math.abs(this.panAxis.vel) < 0.5 && Math.abs(this.tiltAxis.vel) < 0.5) {
            this.panPid.reset();
            this.tiltPid.reset();
            this.state = "IDLE";
          }
        } else {
          const vp = this.panPid.update(this.trackErrX, MECHANICAL_LIMITS.fovH / 2, dt);
          const vt = this.tiltPid.update(this.trackErrY, MECHANICAL_LIMITS.fovV / 2, dt);
          this.panAxis.stepToVelocity(vp, dt);
          this.tiltAxis.stepToVelocity(vt, dt);
        }
        this.targetPan = this.panAxis.pos;
        this.targetTilt = this.tiltAxis.pos;
        break;
      }
      case "PRESET_MOVE": {
        this.panAxis.stepToPosition(this.targetPan, dt);
        this.tiltAxis.stepToPosition(this.targetTilt, dt);
        if (this.tiltAxis.pos >= MECHANICAL_LIMITS.tiltTrackMin) {
          this.syncTiltLimits();
        }
        if (
          this.panAxis.isSettledAt(this.targetPan) &&
          this.tiltAxis.isSettledAt(this.targetTilt)
        ) {
          this.state = "IDLE";
        }
        break;
      }
      case "PRIVACY_PARKING": {
        this.panAxis.stepToPosition(0, dt);
        this.tiltAxis.stepToPosition(MECHANICAL_LIMITS.tiltPrivacyPark, dt);
        if (
          this.panAxis.isSettledAt(0, 0.2, 1.0) &&
          this.tiltAxis.isSettledAt(MECHANICAL_LIMITS.tiltPrivacyPark, 0.2, 1.0)
        ) {
          this.tiltEnabled = false;
          this.state = "PRIVACY_PARKED";
        }
        break;
      }
      case "PRIVACY_PARKED": {
        this.tiltEnabled = false;
        this.panAxis.stepToVelocity(0, dt);
        break;
      }
      case "IDLE": {
        this.panAxis.stepToVelocity(0, dt);
        this.tiltAxis.stepToVelocity(0, dt);
        break;
      }
      case "FAULT": {
        this.panEnabled = false;
        this.tiltEnabled = false;
        break;
      }
    }

    return this.getTelemetry();
  }

  getTelemetry(): GimbalTelemetry {
    return {
      tickMs: this.tickMs,
      state: this.state,
      pan: Number(this.panAxis.pos.toFixed(2)),
      tilt: Number(this.tiltAxis.pos.toFixed(2)),
      panVel: Number(this.panAxis.vel.toFixed(2)),
      tiltVel: Number(this.tiltAxis.vel.toFixed(2)),
      panAccel: Number(this.panAxis.accel.toFixed(1)),
      tiltAccel: Number(this.tiltAxis.accel.toFixed(1)),
      targetPan: Number(this.targetPan.toFixed(2)),
      targetTilt: Number(this.targetTilt.toFixed(2)),
      panEnabled: this.panEnabled,
      tiltEnabled: this.tiltEnabled,
      hallPan: this.hallPan,
      hallTilt: this.hallTilt,
      activePreset: this.activePreset,
      rgbHex: this.rgbForState(),
    };
  }

  executeCommand(line: string): string {
    const trimmed = line.trim();
    const parts = trimmed.split(/\s+/);
    const cmd = (parts[0] || "").toUpperCase();

    if (cmd === "PING") return "PONG TrackCamAI v2.0 (Virtual ESP32-S3)";
    if (cmd === "STATUS") return JSON.stringify(this.getTelemetry());
    if (cmd === "HOME") {
      this.startHoming();
      return "OK HOME";
    }
    if (cmd === "STOP") {
      this.stop();
      return "OK STOP";
    }
    if (cmd === "PRESET") {
      const slot = Number(parts[1]);
      if (slot === 1 || slot === 2 || slot === 3) {
        this.recallPreset(slot);
        return `OK PRESET ${slot}`;
      }
      return "ERR PRESET_SLOT";
    }
    if (cmd === "SAVE_PRESET") {
      const slot = Number(parts[1]);
      const p = Number(parts[2]);
      const t = Number(parts[3]);
      if ((slot === 1 || slot === 2 || slot === 3) && Number.isFinite(p) && Number.isFinite(t)) {
        this.savePreset(slot, p, t);
        return `OK SAVE_PRESET ${slot}`;
      }
      return "ERR SAVE_PRESET_ARGS";
    }
    if (cmd === "GOTO") {
      const p = Number(parts[1]);
      const t = Number(parts[2]);
      if (Number.isFinite(p) && Number.isFinite(t)) {
        this.gotoAngles(p, t);
        return "OK GOTO";
      }
      return "ERR GOTO_ARGS";
    }
    if (cmd === "PRIVACY") {
      const en = Number(parts[1]);
      if (en === 0 || en === 1) {
        this.setPrivacyMode(en === 1);
        return `OK PRIVACY ${en}`;
      }
      return "ERR PRIVACY_ARGS";
    }
    if (cmd === "TRACK") {
      const ex = Number(parts[1]);
      const ey = Number(parts[2]);
      const conf = Number(parts[3]);
      if (Number.isFinite(ex) && Number.isFinite(ey) && Number.isFinite(conf)) {
        this.setTrackingError(ex, ey, conf);
        return "OK TRACK";
      }
      return "ERR TRACK_ARGS";
    }
    if (cmd === "SET_PID" && parts.length >= 8) {
      const vals = parts.slice(1, 8).map(Number);
      if (vals.every(Number.isFinite)) {
        const [kp, ki, kd, deadzone, maxVel, maxAccel, maxJerk] = vals;
        this.setPid({ ...this.getPid(), kp, ki, kd, deadzone, outputLimit: maxVel });
        this.setProfile({ maxVel, maxAccel, maxJerk });
        return "OK SET_PID";
      }
      return "ERR SET_PID_ARGS";
    }
    return "ERR UNKNOWN_CMD";
  }
}
