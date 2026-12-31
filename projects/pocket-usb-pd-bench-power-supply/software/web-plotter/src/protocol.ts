export type OperatingMode = "OFF" | "CV" | "CC" | "FAULT";

export interface PresetDefinition {
  index: number;
  label: string;
  voltageV: number;
  currentA: number;
}

export const PRESETS: readonly PresetDefinition[] = [
  { index: 0, label: "3.3V Logic", voltageV: 3.3, currentA: 1.5 },
  { index: 1, label: "5.0V USB", voltageV: 5.0, currentA: 2.0 },
  { index: 2, label: "9.0V Audio", voltageV: 9.0, currentA: 2.0 },
  { index: 3, label: "12.0V Bench", voltageV: 12.0, currentA: 3.0 },
  { index: 4, label: "19.0V PD Max", voltageV: 19.0, currentA: 3.0 },
] as const;

export const FAULT_BITS = {
  OVP: 0x01,
  OCP: 0x02,
  OTP: 0x04,
  UVLO: 0x08,
  REV_CURRENT: 0x10,
  ESTOP: 0x20,
} as const;

export interface TelemetrySample {
  timestampMs: number;
  vSetV: number;
  vOutV: number;
  iSetA: number;
  iOutA: number;
  pOutW: number;
  mah: number;
  wh: number;
  vInV: number;
  tempC: number;
  mode: OperatingMode;
  faultMask: number;
  outputOn: boolean;
  preset: number;
}

export function clampVoltageV(v: number): number {
  return Math.min(20.0, Math.max(1.2, Math.round(v * 100) / 100));
}

export function clampCurrentA(i: number): number {
  return Math.min(3.0, Math.max(0.05, Math.round(i * 100) / 100));
}

export function formatSetCommand(voltageV: number, currentA: number): string {
  const mv = Math.round(clampVoltageV(voltageV) * 1000);
  const ma = Math.round(clampCurrentA(currentA) * 1000);
  return `SET V=${mv} I=${ma}\n`;
}

export function formatPresetCommand(index: number): string {
  const idx = Math.max(0, Math.min(4, Math.trunc(index)));
  return `PRESET ${idx}\n`;
}

export function formatOutputCommand(enable: boolean): string {
  return enable ? "OUT ON\n" : "OUT OFF\n";
}

export function decodeFaultFlags(mask: number): string[] {
  const out: string[] = [];
  if (mask & FAULT_BITS.OVP) out.push("OVP");
  if (mask & FAULT_BITS.OCP) out.push("OCP");
  if (mask & FAULT_BITS.OTP) out.push("OTP");
  if (mask & FAULT_BITS.UVLO) out.push("UVLO");
  if (mask & FAULT_BITS.REV_CURRENT) out.push("REV");
  if (mask & FAULT_BITS.ESTOP) out.push("E-STOP");
  return out;
}

export function parseTelemetryLine(line: string): TelemetrySample | null {
  const trimmed = line.trim();
  if (!trimmed.startsWith("{") || !trimmed.endsWith("}")) {
    return null;
  }
  try {
    const raw = JSON.parse(trimmed) as Record<string, unknown>;
    if (typeof raw.t !== "number" || typeof raw.vo !== "number" || typeof raw.io !== "number") {
      return null;
    }
    const modeStr = String(raw.mode ?? "OFF");
    const mode: OperatingMode =
      modeStr === "CV" || modeStr === "CC" || modeStr === "FAULT" ? modeStr : "OFF";
    return {
      timestampMs: raw.t,
      vSetV: Number(raw.vs ?? 0) / 1000,
      vOutV: Number(raw.vo) / 1000,
      iSetA: Number(raw.is ?? 0) / 1000,
      iOutA: Number(raw.io) / 1000,
      pOutW: Number(raw.p ?? 0) / 1000,
      mah: Number(raw.mah ?? 0),
      wh: Number(raw.wh ?? 0),
      vInV: Number(raw.vin ?? 20000) / 1000,
      tempC: Number(raw.tc ?? 25),
      mode,
      faultMask: Number(raw.fault ?? 0),
      outputOn: Boolean(raw.out),
      preset: Number(raw.preset ?? -1),
    };
  } catch {
    return null;
  }
}

export function samplesToCsv(samples: readonly TelemetrySample[]): string {
  const header =
    "timestamp_ms,v_set_v,v_out_v,i_limit_a,i_out_a,p_out_w,mah,wh,v_in_v,temp_c,mode,fault";
  const rows = samples.map((s) =>
    [
      Math.round(s.timestampMs),
      s.vSetV.toFixed(3),
      s.vOutV.toFixed(3),
      s.iSetA.toFixed(3),
      s.iOutA.toFixed(3),
      s.pOutW.toFixed(3),
      s.mah.toFixed(3),
      s.wh.toFixed(5),
      s.vInV.toFixed(3),
      s.tempC.toFixed(1),
      s.mode,
      s.faultMask,
    ].join(",")
  );
  return [header, ...rows].join("\n") + "\n";
}
