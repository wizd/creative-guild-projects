export type DriveState =
  | "IDLE"
  | "SOFT_START"
  | "RUNNING"
  | "BRAKING"
  | "RELIEF_PULSE"
  | "STALL_LOCKED"
  | "FAULT_OVERCURRENT"
  | "FAULT_LOW_BATTERY";

export type DriveDir = "NONE" | "FWD" | "REV";

export interface DeviceConfig {
  level: 1 | 2 | 3;
  thresh_ma: [number, number, number];
  soft_ms: number;
  debounce_ms: number;
  relief_ms: number;
}

export interface DeviceStats {
  total_screws: number;
  tier_screws: [number, number, number];
  stalls: number;
  overcurrents: number;
  vbat_mv: number;
}

export interface TelemetrySample {
  t_ms: number;
  state: DriveState;
  dir: DriveDir;
  level: 1 | 2 | 3;
  i_raw_ma: number;
  i_filt_ma: number;
  pwm_pct: number;
  torque_mnm: number;
  vbat_mv: number;
  led: 0 | 1;
  screws: number;
}

export type DeviceMessage =
  | { type: "pong"; fw: string; model: string }
  | ({ type: "config" } & DeviceConfig)
  | ({ type: "stats" } & DeviceStats)
  | ({ type: "tel" } & TelemetrySample)
  | { type: "stream"; enabled: boolean }
  | { type: "error"; code: string };

export const NO_LOAD_MA = 80;
export const KT_MA_PER_MNM = 3.85;
export const MIN_THRESH_MA = 150;
export const MAX_THRESH_MA = 1550;
export const HARD_OC_MA = 1650;
export const FACTORY_THRESH_MA: [number, number, number] = [250, 650, 1250];

export function milliampsToTorqueNm(ma: number): number {
  if (ma <= NO_LOAD_MA) return 0;
  return (ma - NO_LOAD_MA) / KT_MA_PER_MNM / 1000;
}

export function milliampsToTorqueMnm(ma: number): number {
  if (ma <= NO_LOAD_MA) return 0;
  return (ma - NO_LOAD_MA) / KT_MA_PER_MNM;
}

export function torqueNmToMilliamps(nm: number): number {
  if (nm <= 0) return NO_LOAD_MA;
  return Math.round(NO_LOAD_MA + nm * 1000 * KT_MA_PER_MNM);
}

export function validateThresholds(t1: number, t2: number, t3: number): string | null {
  if (![t1, t2, t3].every((v) => Number.isFinite(v) && Number.isInteger(v))) {
    return "Thresholds must be integer mA values.";
  }
  if (t1 < MIN_THRESH_MA || t3 > MAX_THRESH_MA) {
    return `Thresholds must stay within ${MIN_THRESH_MA}–${MAX_THRESH_MA} mA.`;
  }
  if (!(t1 < t2 && t2 < t3)) {
    return "Thresholds must be strictly ascending: Tier 1 < Tier 2 < Tier 3.";
  }
  return null;
}

export function vbatToSocPercent(vbatMv: number): number {
  const clamped = Math.max(3200, Math.min(4200, vbatMv));
  return Math.round(((clamped - 3200) / 1000) * 100);
}

export function parseDeviceLine(rawLine: string): DeviceMessage | null {
  const trimmed = rawLine.trim();
  if (!trimmed.startsWith("{")) return null;
  try {
    const obj = JSON.parse(trimmed) as DeviceMessage;
    if (!obj || typeof obj !== "object" || typeof obj.type !== "string") {
      return null;
    }
    return obj;
  } catch {
    return null;
  }
}

export function buildSetThreshCmd(t1: number, t2: number, t3: number): string {
  return `SET_THRESH ${Math.round(t1)} ${Math.round(t2)} ${Math.round(t3)}`;
}

export function buildSetLevelCmd(level: 1 | 2 | 3): string {
  return `SET_LEVEL ${level}`;
}
