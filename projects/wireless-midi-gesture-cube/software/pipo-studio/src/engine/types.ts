export type AxisId = 'pitch' | 'roll' | 'yaw' | 'shake' | 'fsr';

export type CurveShape = 'linear' | 'exponential' | 'scurve' | 'stepped';

export type SynthPatchId = 'analog-pad' | 'acid-lead' | 'fm-bell' | 'sub-bass';

export type GestureDemoId = 'manual' | 'wrist-sweep' | 'tilt-vibrato' | 'shake-arp' | 'fsr-swell';

export interface Quaternion {
  w: number;
  x: number;
  y: number;
  z: number;
}

export interface SensorState {
  pitchDeg: number; // -90 .. +90
  rollDeg: number;  // -90 .. +90
  yawDeg: number;   // -180 .. +180
  shake: number;    // 0 .. 1
  fsr: number;      // 0 .. 1
  quaternion: Quaternion;
}

export interface AxisMappingConfig {
  id: AxisId;
  labelZh: string;
  labelEn: string;
  targetParam: string;
  enabled: boolean;
  bipolar: boolean;
  inMin: number;
  inMax: number;
  deadzone: number; // 0 .. 0.45
  shape: CurveShape;
  exponent: number; // 0.2 .. 5.0
  steps: number;    // 2 .. 16
  invert: boolean;
  midiChannel: number; // 1 .. 16
  midiCc: number;      // 0 .. 127
  outMin: number;      // 0 .. 127
  outMax: number;      // 0 .. 127
  hysteresis: number;  // 1 .. 5
  oscAddress: string;
  color: string;
}

export interface MappedAxisRuntime {
  id: AxisId;
  raw: number;
  normalized: number;
  midiCcVal: number;
  changed: boolean;
}

export interface PacketLogEntry {
  id: number;
  timestampMs: number;
  protocol: 'BLE-MIDI' | 'USB-MIDI' | 'WiFi-OSC';
  summary: string;
  hex: string;
}

export const DEFAULT_MAPPINGS: AxisMappingConfig[] = [
  {
    id: 'pitch',
    labelZh: '俯仰 Pitch',
    labelEn: 'Pitch',
    targetParam: 'Filter Cutoff',
    enabled: true,
    bipolar: true,
    inMin: -75,
    inMax: 75,
    deadzone: 0.06,
    shape: 'scurve',
    exponent: 2.0,
    steps: 8,
    invert: false,
    midiChannel: 1,
    midiCc: 74,
    outMin: 0,
    outMax: 127,
    hysteresis: 1,
    oscAddress: '/pipo/pitch',
    color: '#22d3ee',
  },
  {
    id: 'roll',
    labelZh: '横滚 Roll',
    labelEn: 'Roll',
    targetParam: 'Mod / Vibrato',
    enabled: true,
    bipolar: true,
    inMin: -75,
    inMax: 75,
    deadzone: 0.06,
    shape: 'linear',
    exponent: 1.5,
    steps: 8,
    invert: false,
    midiChannel: 1,
    midiCc: 1,
    outMin: 0,
    outMax: 127,
    hysteresis: 1,
    oscAddress: '/pipo/roll',
    color: '#818cf8',
  },
  {
    id: 'yaw',
    labelZh: '偏航 Yaw',
    labelEn: 'Yaw',
    targetParam: 'Stereo Pan',
    enabled: true,
    bipolar: true,
    inMin: -120,
    inMax: 120,
    deadzone: 0.08,
    shape: 'linear',
    exponent: 1.5,
    steps: 8,
    invert: false,
    midiChannel: 1,
    midiCc: 10,
    outMin: 0,
    outMax: 127,
    hysteresis: 1,
    oscAddress: '/pipo/yaw',
    color: '#34d399',
  },
  {
    id: 'shake',
    labelZh: '摇晃 Shake',
    labelEn: 'Shake Energy',
    targetParam: 'Filter Resonance',
    enabled: true,
    bipolar: false,
    inMin: 0,
    inMax: 1,
    deadzone: 0.05,
    shape: 'exponential',
    exponent: 1.4,
    steps: 8,
    invert: false,
    midiChannel: 1,
    midiCc: 71,
    outMin: 0,
    outMax: 127,
    hysteresis: 1,
    oscAddress: '/pipo/shake',
    color: '#facc15',
  },
  {
    id: 'fsr',
    labelZh: '压感 FSR',
    labelEn: 'FSR Pressure',
    targetParam: 'Expression / Gain',
    enabled: true,
    bipolar: false,
    inMin: 0,
    inMax: 1,
    deadzone: 0.04,
    shape: 'exponential',
    exponent: 0.75,
    steps: 8,
    invert: false,
    midiChannel: 1,
    midiCc: 11,
    outMin: 0,
    outMax: 127,
    hysteresis: 1,
    oscAddress: '/pipo/fsr',
    color: '#f97316',
  },
];
