import type { HostCommand, MeterMode, TelemetryFrame } from './types';

const VALID_MODES = new Set<MeterMode>(['DCV', 'ACV', 'OHM', 'CONT', 'DIODE', 'DCA', 'PWM']);

export function parseTelemetryLine(line: string, nowMs: number = Date.now()): TelemetryFrame | null {
  const trimmed = line.trim();
  if (!trimmed || !trimmed.startsWith('{') || !trimmed.endsWith('}')) {
    return null;
  }
  try {
    const obj = JSON.parse(trimmed) as Record<string, unknown>;
    const modeRaw = String(obj.mode ?? 'DCV') as MeterMode;
    if (!VALID_MODES.has(modeRaw)) {
      return null;
    }
    const num = (v: unknown, fallback = 0): number => {
      const n = Number(v);
      return Number.isFinite(n) ? n : fallback;
    };
    return {
      ts_ms: num(obj.ts_ms, 0),
      received_at: nowMs,
      mode: modeRaw,
      range: String(obj.range ?? 'AUTO'),
      auto_range: Boolean(obj.auto_range ?? true),
      value: num(obj.value, 0),
      raw: num(obj.raw, num(obj.value, 0)),
      unit: String(obj.unit ?? 'V'),
      rms: num(obj.rms, num(obj.value, 0)),
      min: num(obj.min, num(obj.value, 0)),
      max: num(obj.max, num(obj.value, 0)),
      freq_hz: num(obj.freq_hz, 0),
      duty_pct: num(obj.duty_pct, 0),
      hold: Boolean(obj.hold),
      rel: Boolean(obj.rel),
      rel_offset: num(obj.rel_offset, 0),
      continuity: Boolean(obj.continuity),
      overload: Boolean(obj.overload),
      selv_warn: Boolean(obj.selv_warn),
      batt_pct: Math.min(100, Math.max(0, Math.round(num(obj.batt_pct, 100)))),
    };
  } catch {
    return null;
  }
}

export function encodeHostCommand(cmd: HostCommand): string {
  return JSON.stringify(cmd) + '\n';
}

export function formatReading(value: number, unit: string, overload: boolean): { text: string; displayUnit: string } {
  if (overload) {
    return { text: 'OL', displayUnit: unit === 'Ohm' ? 'Ω' : unit };
  }
  if (unit === 'Ohm') {
    const abs = Math.abs(value);
    if (abs >= 1_000_000) return { text: (value / 1_000_000).toFixed(3), displayUnit: 'MΩ' };
    if (abs >= 1_000) return { text: (value / 1_000).toFixed(3), displayUnit: 'kΩ' };
    return { text: value.toFixed(1), displayUnit: 'Ω' };
  }
  if (unit === 'A') {
    if (Math.abs(value) < 0.2) {
      return { text: (value * 1000).toFixed(1), displayUnit: 'mA' };
    }
    return { text: value.toFixed(3), displayUnit: 'A' };
  }
  if (unit === 'Hz') {
    if (Math.abs(value) >= 1000) {
      return { text: (value / 1000).toFixed(3), displayUnit: 'kHz' };
    }
    return { text: value.toFixed(1), displayUnit: 'Hz' };
  }
  // Voltage / Diode
  const abs = Math.abs(value);
  return {
    text: abs >= 10 ? value.toFixed(2) : value.toFixed(3),
    displayUnit: unit,
  };
}
