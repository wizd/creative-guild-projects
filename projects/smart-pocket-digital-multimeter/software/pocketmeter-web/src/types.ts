export type MeterMode = 'DCV' | 'ACV' | 'OHM' | 'CONT' | 'DIODE' | 'DCA' | 'PWM';

export type AlarmLevel = 'ok' | 'low' | 'high' | 'selv';

export interface TelemetryFrame {
  ts_ms: number;
  received_at: number;
  mode: MeterMode;
  range: string;
  auto_range: boolean;
  value: number;
  raw: number;
  unit: string;
  rms: number;
  min: number;
  max: number;
  freq_hz: number;
  duty_pct: number;
  hold: boolean;
  rel: boolean;
  rel_offset: number;
  continuity: boolean;
  overload: boolean;
  selv_warn: boolean;
  batt_pct: number;
}

export interface LoggedSample extends TelemetryFrame {
  alarm_state: AlarmLevel;
}

export interface AlarmConfig {
  enabled: boolean;
  lowThreshold: number | null;
  highThreshold: number | null;
  voiceEnabled: boolean;
  beepEnabled: boolean;
}

export interface SimulatorPreset {
  id: string;
  label: string;
  mode: MeterMode;
  description: string;
  defaultLow: number | null;
  defaultHigh: number | null;
}

export type HostCommand =
  | { cmd: 'set_mode'; mode: MeterMode }
  | { cmd: 'set_range'; auto: boolean; range_idx?: number }
  | { cmd: 'toggle_hold' }
  | { cmd: 'toggle_rel' }
  | { cmd: 'reset_stats' };
