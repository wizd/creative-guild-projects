/**
 * QuadMic USB — USB CDC JSON Control Protocol Codec (WebSerial + Virtual Device)
 * Matches firmware/components/quadmic_protocol/src/quadmic_protocol.c 1:1.
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

export type PolarMode = 'cardioid' | 'omni';
export type MuteLedMode = 'red' | 'off' | 'amber';

export interface QuadMicState {
  hpf: boolean;
  hpfHz: 60 | 80 | 120;
  comp: boolean;
  compThresh: number;
  compRatio: number;
  compMakeup: number;
  gate: boolean;
  gateThresh: number;
  polar: PolarMode;
  gainDb: number;
  mute: boolean;
  rgb: string;
  muteLed: MuteLedMode;
  bright: number;
  monMix: number;
  hpVol: number;
}

export interface QuadMicMeterFrame {
  type: 'meter';
  in_rms: number;
  in_peak: number;
  out_rms: number;
  out_peak: number;
  gr: number;
  clips: number;
  gate_open: number;
  mute: number;
  gain_db: number;
}

export interface QuadMicStateFrame {
  type: 'state';
  hpf: number;
  hpf_hz: number;
  comp: number;
  comp_thresh: number;
  comp_ratio: number;
  comp_makeup: number;
  gate: number;
  gate_thresh: number;
  polar: PolarMode;
  gain_db: number;
  mute: number;
  rgb: string;
  mute_led: MuteLedMode;
  bright: number;
  mon_mix: number;
  hp_vol: number;
}

export type DecodedDeviceFrame =
  | QuadMicStateFrame
  | QuadMicMeterFrame
  | { type: 'err'; msg: string };

export const DEFAULT_QUADMIC_STATE: QuadMicState = {
  hpf: true,
  hpfHz: 80,
  comp: true,
  compThresh: -18,
  compRatio: 3.0,
  compMakeup: 4.0,
  gate: true,
  gateThresh: -52,
  polar: 'cardioid',
  gainDb: 6.0,
  mute: false,
  rgb: '#5ef2c8',
  muteLed: 'red',
  bright: 80,
  monMix: 50,
  hpVol: 65,
};

export function isValidHexColor(hex: string): boolean {
  return /^#[0-9a-fA-F]{6}$/.test(hex);
}

export function encodeSetCommand(state: QuadMicState): string {
  const payload = {
    cmd: 'set',
    hpf: state.hpf ? 1 : 0,
    hpf_hz: state.hpfHz,
    comp: state.comp ? 1 : 0,
    comp_thresh: Number(state.compThresh.toFixed(1)),
    comp_ratio: Number(state.compRatio.toFixed(1)),
    comp_makeup: Number(state.compMakeup.toFixed(1)),
    gate: state.gate ? 1 : 0,
    gate_thresh: Number(state.gateThresh.toFixed(1)),
    polar: state.polar,
    gain_db: Number(state.gainDb.toFixed(1)),
    mute: state.mute ? 1 : 0,
    rgb: isValidHexColor(state.rgb) ? state.rgb.toLowerCase() : '#5ef2c8',
    mute_led: state.muteLed,
    bright: Math.round(state.bright),
    mon_mix: Math.round(state.monMix),
    hp_vol: Math.round(state.hpVol),
  };
  return JSON.stringify(payload);
}

export function encodeGetCommand(): string {
  return JSON.stringify({ cmd: 'get' });
}

export function decodeDeviceLine(line: string): DecodedDeviceFrame | null {
  try {
    const parsed = JSON.parse(line.trim()) as Record<string, unknown>;
    if (!parsed || typeof parsed !== 'object' || typeof parsed.type !== 'string') {
      return null;
    }
    if (parsed.type === 'state' || parsed.type === 'meter' || parsed.type === 'err') {
      return parsed as unknown as DecodedDeviceFrame;
    }
    return null;
  } catch {
    return null;
  }
}

export function applyStateFrame(current: QuadMicState, frame: QuadMicStateFrame): QuadMicState {
  const hz = frame.hpf_hz === 60 || frame.hpf_hz === 120 ? frame.hpf_hz : 80;
  return {
    ...current,
    hpf: frame.hpf >= 1,
    hpfHz: hz,
    comp: frame.comp >= 1,
    compThresh: frame.comp_thresh,
    compRatio: frame.comp_ratio,
    compMakeup: frame.comp_makeup,
    gate: frame.gate >= 1,
    gateThresh: frame.gate_thresh,
    polar: frame.polar === 'omni' ? 'omni' : 'cardioid',
    gainDb: frame.gain_db,
    mute: frame.mute >= 1,
    rgb: isValidHexColor(frame.rgb) ? frame.rgb.toLowerCase() : current.rgb,
    muteLed: frame.mute_led === 'off' || frame.mute_led === 'amber' ? frame.mute_led : 'red',
    bright: frame.bright,
    monMix: frame.mon_mix,
    hpVol: frame.hp_vol,
  };
}
