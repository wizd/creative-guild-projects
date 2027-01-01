/**
 * FM-Link Car Protocol, QN8027/KT0803L Register Math, RDS Framing & Battery Diagnostics
 * Bit-exact TypeScript mirror of firmware/components/fmlink_core (MIT License)
 */

export const FREQ_MIN_KHZ = 87500;
export const FREQ_MAX_KHZ = 108000;
export const FREQ_STEP_KHZ = 100;
export const QN8027_PAC_MAX_SAFE = 0x28;
export const KT0803L_RFGAIN_MAX_SAFE = 0x03;

export type BassBoostLevel = 0 | 1 | 2 | 3;
export type PreemphasisUs = 50 | 75;
export type OutputMode = "AUTO_AUX" | "FM_AND_AUX" | "FM_ONLY" | "AUX_ONLY";
export type BattSystem = 12 | 24;
export type BattState =
  | "CRITICAL_LOW"
  | "LOW_ALARM"
  | "NORMAL_STATIC"
  | "CHARGING_OK"
  | "OVERVOLT_ALARM";

export interface Qn8027Regs {
  freqKhz: number;
  ch: number;
  regSystem00: number;
  regCh101: number;
  regGplt02: number;
  regPac04: number;
}

export interface Kt0803lRegs {
  freqKhz: number;
  chsel: number;
  reg00: number;
  reg01: number;
  reg02: number;
  reg04: number;
}

export interface RdsConfig {
  enabled: boolean;
  mirrorAvrcp: boolean;
  piCode: string; // 4 hex digits
  pty: number;
  ps: string; // 8 chars
  rt: string; // 64 chars
}

export interface BatteryDiag {
  voltageV: number;
  system: BattSystem;
  state: BattState;
  alarm: boolean;
  labelZh: string;
  labelEn: string;
}

export interface SpectrumBin {
  freqKhz: number;
  noiseDb: number; // 0 (dead quiet) .. 100 (strong local station)
  stationLabel?: string;
}

export function isValidFreqKhz(freqKhz: number): boolean {
  return (
    Number.isInteger(freqKhz) &&
    freqKhz >= FREQ_MIN_KHZ &&
    freqKhz <= FREQ_MAX_KHZ &&
    (freqKhz - FREQ_MIN_KHZ) % FREQ_STEP_KHZ === 0
  );
}

export function clampAndSnapFreqKhz(freqKhz: number): number {
  if (freqKhz <= FREQ_MIN_KHZ) return FREQ_MIN_KHZ;
  if (freqKhz >= FREQ_MAX_KHZ) return FREQ_MAX_KHZ;
  const steps = Math.round((freqKhz - FREQ_MIN_KHZ) / FREQ_STEP_KHZ);
  return Math.min(FREQ_MAX_KHZ, FREQ_MIN_KHZ + steps * FREQ_STEP_KHZ);
}

export function formatFreqMhz(freqKhz: number): string {
  return (freqKhz / 1000).toFixed(1);
}

export function calcQn8027Regs(
  freqKhz: number,
  txPower = QN8027_PAC_MAX_SAFE,
  stereo = true,
  preemphasisUs: PreemphasisUs = 50
): Qn8027Regs {
  const f = clampAndSnapFreqKhz(freqKhz);
  const ch = (f - 76000) / 50;
  const safePac = Math.min(Math.max(0, txPower), QN8027_PAC_MAX_SAFE);
  const regSystem00 = 0x20 | (stereo ? 0x00 : 0x10) | ((ch >> 8) & 0x03);
  const regCh101 = ch & 0xff;
  const regGplt02 = (preemphasisUs === 75 ? 0x80 : 0x00) | 0x39;
  return {
    freqKhz: f,
    ch,
    regSystem00,
    regCh101,
    regGplt02,
    regPac04: safePac & 0x7f,
  };
}

export function calcKt0803lRegs(
  freqKhz: number,
  bassBoost: BassBoostLevel = 1,
  rfGain = KT0803L_RFGAIN_MAX_SAFE,
  stereo = true,
  preemphasisUs: PreemphasisUs = 50
): Kt0803lRegs {
  const f = clampAndSnapFreqKhz(freqKhz);
  const chsel = f / 50;
  const safeGain = Math.min(Math.max(0, rfGain), KT0803L_RFGAIN_MAX_SAFE);
  const reg00 = (chsel >> 1) & 0xff;
  const reg01 = ((chsel & 0x01) << 7) | ((safeGain & 0x07) << 3) | 0x03;
  const reg02 = (preemphasisUs === 75 ? 0x00 : 0x80) | ((chsel >> 9) & 0x07);
  const reg04 = (stereo ? 0x00 : 0x40) | (bassBoost & 0x03);
  return { freqKhz: f, chsel, reg00, reg01, reg02, reg04 };
}

export function hexByte(v: number): string {
  return "0x" + (v & 0xff).toString(16).toUpperCase().padStart(2, "0");
}

export function sanitizeRdsPs(raw: string): string {
  const cleaned = raw.replace(/[^\x20-\x7e]/g, " ").slice(0, 8);
  return cleaned.padEnd(8, " ");
}

export function sanitizeRdsRt(raw: string): string {
  return raw.replace(/[^\x20-\x7e]/g, " ").slice(0, 64);
}

export function classifyBatteryVoltage(voltageV: number): BatteryDiag {
  const system: BattSystem = voltageV >= 18.0 ? 24 : 12;
  const mv = Math.round(voltageV * 1000);
  const crit = system === 24 ? 22400 : 11200;
  const low = system === 24 ? 23600 : 11800;
  const chg = system === 24 ? 25710 : 12860;
  const ov = system === 24 ? 29600 : 14800;

  if (mv < crit) {
    return {
      voltageV,
      system,
      state: "CRITICAL_LOW",
      alarm: true,
      labelZh: "严重亏电告警 (难以启动)",
      labelEn: "CRITICAL LOW BATTERY",
    };
  }
  if (mv < low) {
    return {
      voltageV,
      system,
      state: "LOW_ALARM",
      alarm: true,
      labelZh: system === 12 ? "电瓶欠压告警 (<11.8V)" : "24V电瓶欠压告警 (<23.6V)",
      labelEn: system === 12 ? "LOW BATTERY ALARM (<11.8V)" : "LOW 24V ALARM (<23.6V)",
    };
  }
  if (mv < chg) {
    return {
      voltageV,
      system,
      state: "NORMAL_STATIC",
      alarm: false,
      labelZh: "熄火静态正常",
      labelEn: "ENGINE OFF · STATIC OK",
    };
  }
  if (mv <= ov) {
    return {
      voltageV,
      system,
      state: "CHARGING_OK",
      alarm: false,
      labelZh: "发电机充电健康",
      labelEn: "ALTERNATOR CHARGING OK",
    };
  }
  return {
    voltageV,
    system,
    state: "OVERVOLT_ALARM",
    alarm: true,
    labelZh: system === 12 ? "发电过压告警 (>14.8V)" : "24V发电过压告警 (>29.6V)",
    labelEn: system === 12 ? "OVER-VOLTAGE ALARM (>14.8V)" : "OVER-VOLTAGE 24V (>29.6V)",
  };
}

export type SpectrumProfileId = "metro" | "suburb" | "clean";

interface OccupiedStation {
  freqKhz: number;
  strength: number;
  label: string;
}

const PROFILES: Record<SpectrumProfileId, OccupiedStation[]> = {
  metro: [
    { freqKhz: 88700, strength: 88, label: "Hit FM" },
    { freqKhz: 90000, strength: 92, label: "News 90.0" },
    { freqKhz: 91500, strength: 85, label: "Music Radio" },
    { freqKhz: 93800, strength: 78, label: "Traffic" },
    { freqKhz: 96600, strength: 90, label: "City FM" },
    { freqKhz: 99400, strength: 82, label: "Classic" },
    { freqKhz: 101800, strength: 94, label: "Metro Talk" },
    { freqKhz: 103900, strength: 96, label: "Traffic 103.9" },
    { freqKhz: 106100, strength: 86, label: "CNR" },
  ],
  suburb: [
    { freqKhz: 89500, strength: 72, label: "Regional News" },
    { freqKhz: 94600, strength: 68, label: "Highway FM" },
    { freqKhz: 98900, strength: 76, label: "Pop 98.9" },
    { freqKhz: 103100, strength: 80, label: "Traffic" },
  ],
  clean: [
    { freqKhz: 95000, strength: 40, label: "Weak Local" },
  ],
};

export function generateSpectrum(profile: SpectrumProfileId): SpectrumBin[] {
  const stations = PROFILES[profile];
  const bins: SpectrumBin[] = [];
  for (let f = FREQ_MIN_KHZ; f <= FREQ_MAX_KHZ; f += FREQ_STEP_KHZ) {
    // Deterministic baseline RF floor (8..15 dB)
    let noise = 9 + ((f / 100) * 17) % 6;
    let stationLabel: string | undefined;
    for (const st of stations) {
      const dist = Math.abs(f - st.freqKhz);
      if (dist === 0) {
        noise = Math.max(noise, st.strength);
        stationLabel = st.label;
      } else if (dist <= 300) {
        const skirt = st.strength * Math.exp(-((dist / 160) ** 2));
        noise = Math.max(noise, Math.round(skirt));
      }
    }
    bins.push({ freqKhz: f, noiseDb: Math.min(100, Math.round(noise)), stationLabel });
  }
  return bins;
}

/**
 * Recommend `count` quietest blank FM frequencies spaced at least 1.6 MHz apart
 * with low adjacent-channel (+/-200kHz) bleed.
 */
export function suggestClearChannels(bins: SpectrumBin[], count = 3): number[] {
  const scored = bins.map((b, idx) => {
    const prev2 = bins[Math.max(0, idx - 2)].noiseDb;
    const prev1 = bins[Math.max(0, idx - 1)].noiseDb;
    const next1 = bins[Math.min(bins.length - 1, idx + 1)].noiseDb;
    const next2 = bins[Math.min(bins.length - 1, idx + 2)].noiseDb;
    const score = b.noiseDb * 0.5 + (prev1 + next1) * 0.2 + (prev2 + next2) * 0.05;
    return { freqKhz: b.freqKhz, score };
  });
  scored.sort((a, b) => a.score - b.score || a.freqKhz - b.freqKhz);

  const chosen: number[] = [];
  for (const cand of scored) {
    if (chosen.every((c) => Math.abs(c - cand.freqKhz) >= 1600)) {
      chosen.push(cand.freqKhz);
      if (chosen.length >= count) break;
    }
  }
  return chosen.sort((a, b) => a - b);
}
