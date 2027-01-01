export type HostId = "A" | "B";

export type FsmState =
  | "IDLE"
  | "DISCONNECT_VBUS"
  | "ISOLATE_MUX"
  | "SWITCH_SELECT"
  | "REENUMERATE"
  | "FAULT";

export interface SwitchTiming {
  vbusOffMs: number;
  dischargeMs: number;
  settleMs: number;
  reenumMs: number;
}

export interface SwitchLogEntry {
  id: number;
  timestamp: string;
  from: HostId;
  to: HostId;
  durationMs: number;
  source: "ui" | "hotkey" | "cli" | "serial" | "button";
}

export interface DownstreamPortState {
  port: 1 | 2 | 3 | 4;
  label: string;
  connector: "USB-A 3.0" | "USB-C 3.0";
  deviceName: string;
  vbusEnabled: boolean;
  currentMa: number;
  limitMa: number;
}

export interface KvmStatus {
  mode: "demo" | "webserial";
  host: HostId;
  target: HostId;
  state: FsmState;
  progressPct: number;
  aliasA: string;
  aliasB: string;
  switches: number;
  toA: number;
  toB: number;
  faults: number;
  fault: boolean;
  uptimeMs: number;
  timing: SwitchTiming;
  signals: {
    vbusEn: boolean;
    hubReset: boolean;
    muxOe: boolean;
    muxSel: HostId;
    ledHostA: boolean;
    ledHostB: boolean;
    ledFault: boolean;
  };
  ports: DownstreamPortState[];
  history: SwitchLogEntry[];
}

export const DEFAULT_TIMING: SwitchTiming = {
  vbusOffMs: 80,
  dischargeMs: 120,
  settleMs: 40,
  reenumMs: 60,
};

export const TIMING_MIN_MS = 20;
export const TIMING_MAX_MS = 500;
export const ALIAS_MAX_LEN = 24;

export function sanitizeAlias(raw: string): string {
  const cleaned = raw
    .replace(/[\x00-\x1f"\\]/g, "")
    .trim();
  return Array.from(cleaned).slice(0, ALIAS_MAX_LEN).join("");
}

export function validateTiming(t: SwitchTiming): boolean {
  const vals = [t.vbusOffMs, t.dischargeMs, t.settleMs, t.reenumMs];
  return vals.every((v) => Number.isInteger(v) && v >= TIMING_MIN_MS && v <= TIMING_MAX_MS);
}

export function encodeCommand(cmd: string): string {
  return `${cmd.trim()}\n`;
}

export interface ParsedCdcResponse {
  ok: boolean;
  raw: string;
  payload: string;
  json?: Record<string, unknown>;
}

export function parseCdcResponse(line: string): ParsedCdcResponse {
  const raw = line.trim();
  if (raw.startsWith("OK")) {
    const payload = raw.slice(2).trim();
    if (payload.startsWith("{") && payload.endsWith("}")) {
      try {
        return { ok: true, raw, payload, json: JSON.parse(payload) as Record<string, unknown> };
      } catch {
        return { ok: true, raw, payload };
      }
    }
    return { ok: true, raw, payload };
  }
  return {
    ok: false,
    raw,
    payload: raw.startsWith("ERR") ? raw.slice(3).trim() : raw,
  };
}
