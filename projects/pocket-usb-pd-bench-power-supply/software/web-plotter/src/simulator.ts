import {
  FAULT_BITS,
  PRESETS,
  clampCurrentA,
  clampVoltageV,
  type OperatingMode,
  type TelemetrySample,
} from "./protocol.ts";

export type DemoLoadProfile = "step-burst" | "resistive" | "cc-foldback" | "liion-charge";

export class MiniPsuSimulator {
  private timeMs = 0;
  private vSetV = 12.0;
  private iSetA = 3.0;
  private activePreset = 3;
  private outputOn = true;
  private faultMask = 0;
  private tempC = 36.2;
  private mah = 0;
  private wh = 0;
  private profile: DemoLoadProfile = "step-burst";
  private pendingFault: "ovp" | "ocp" | null = null;
  private phase = 0;

  constructor(prefillSamples = 0) {
    for (let i = 0; i < prefillSamples; i++) {
      this.step(20);
    }
  }

  setProfile(profile: DemoLoadProfile): void {
    this.profile = profile;
  }

  getProfile(): DemoLoadProfile {
    return this.profile;
  }

  setTargets(voltageV: number, currentA: number, presetIndex = -1): void {
    this.vSetV = clampVoltageV(voltageV);
    this.iSetA = clampCurrentA(currentA);
    this.activePreset = presetIndex;
  }

  applyPreset(index: number): void {
    const slot = PRESETS[index] ?? PRESETS[0];
    this.setTargets(slot.voltageV, slot.currentA, slot.index);
  }

  setOutput(enable: boolean): boolean {
    if (!enable) {
      this.outputOn = false;
      return true;
    }
    if (this.faultMask !== 0) {
      this.outputOn = false;
      return false;
    }
    this.outputOn = true;
    return true;
  }

  injectFault(kind: "ovp" | "ocp"): void {
    this.pendingFault = kind;
  }

  clearFault(): void {
    this.faultMask = 0;
    this.pendingFault = null;
    this.outputOn = false;
  }

  resetEnergy(): void {
    this.mah = 0;
    this.wh = 0;
  }

  step(dtMs = 20): TelemetrySample {
    this.timeMs += dtMs;
    this.phase += dtMs / 1000;

    let vOut = 0;
    let iOut = 0;
    let mode: OperatingMode = "OFF";

    if (this.faultMask !== 0) {
      this.outputOn = false;
      mode = "FAULT";
    } else if (this.outputOn) {
      if (this.pendingFault === "ovp") {
        this.faultMask |= FAULT_BITS.OVP;
        this.pendingFault = null;
        this.outputOn = false;
        mode = "FAULT";
      } else if (this.pendingFault === "ocp") {
        this.faultMask |= FAULT_BITS.OCP;
        this.pendingFault = null;
        this.outputOn = false;
        mode = "FAULT";
      } else {
        // Compute realistic load impedance & transient dynamics
        const rippleV = 0.008 * Math.sin(this.phase * 17.3);
        const rippleI = 0.006 * Math.cos(this.phase * 11.7);
        let loadOhms = 8.0;

        if (this.profile === "step-burst") {
          const cycle = this.phase % 6.0;
          if (cycle < 1.8) loadOhms = 14.0;
          else if (cycle < 3.4) loadOhms = 6.2;
          else if (cycle < 4.5) loadOhms = 4.6;
          else loadOhms = 10.5;
        } else if (this.profile === "resistive") {
          loadOhms = 6.0;
        } else if (this.profile === "cc-foldback") {
          loadOhms = 2.2;
        } else if (this.profile === "liion-charge") {
          const soc = Math.min(1, (this.phase % 24) / 24);
          const targetCellV = 3.55 + soc * 0.65;
          const desiredI = soc < 0.65 ? this.iSetA : this.iSetA * (1 - (soc - 0.65) / 0.4);
          if (this.vSetV > targetCellV && desiredI >= this.iSetA * 0.96) {
            mode = "CC";
            iOut = Math.max(0.05, this.iSetA + rippleI);
            vOut = Math.min(this.vSetV, targetCellV + 0.12 * iOut + rippleV);
          } else {
            mode = "CV";
            vOut = Math.max(0, this.vSetV + rippleV);
            iOut = Math.max(0.04, Math.min(this.iSetA, desiredI + rippleI));
          }
        }

        if (this.profile !== "liion-charge") {
          const rawI = this.vSetV / loadOhms;
          if (rawI >= this.iSetA) {
            mode = "CC";
            iOut = Math.max(0, this.iSetA + rippleI);
            vOut = Math.max(0.2, Math.min(this.vSetV, iOut * loadOhms + rippleV));
          } else {
            mode = "CV";
            vOut = Math.max(0, this.vSetV + rippleV);
            iOut = Math.max(0, rawI + rippleI);
          }
        }

        // Accumulate charge & energy
        const dtH = dtMs / 3600000;
        this.mah += iOut * 1000 * dtH;
        this.wh += vOut * iOut * dtH;
      }
    }

    const pOut = Math.max(0, vOut * iOut);
    // Thermal first-order RC model (~28 C ambient + 0.65 C/W power-stage loss)
    const targetTemp = 28.5 + pOut * 0.58;
    this.tempC += (targetTemp - this.tempC) * Math.min(1, dtMs / 2500);

    const vIn = 20.02 - pOut * 0.008;

    return {
      timestampMs: this.timeMs,
      vSetV: this.vSetV,
      vOutV: Number(vOut.toFixed(3)),
      iSetA: this.iSetA,
      iOutA: Number(iOut.toFixed(3)),
      pOutW: Number(pOut.toFixed(3)),
      mah: Number(this.mah.toFixed(3)),
      wh: Number(this.wh.toFixed(5)),
      vInV: Number(vIn.toFixed(3)),
      tempC: Number(this.tempC.toFixed(1)),
      mode,
      faultMask: this.faultMask,
      outputOn: this.outputOn,
      preset: this.activePreset,
    };
  }
}
