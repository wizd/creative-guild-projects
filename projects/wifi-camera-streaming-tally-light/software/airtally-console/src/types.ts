export type TallyState = 'IDLE' | 'MUTE_ALERT' | 'RECORDING' | 'PREVIEW' | 'PROGRAM';

export type ConnectionMode = 'simulator' | 'obs_v5' | 'vmix';

export interface RgbColor {
  r: number;
  g: number;
  b: number;
  hex: string;
}

export interface TallyDevice {
  id: string;
  name: string;
  ip: string;
  source: 'simulated' | 'lan';
  online: boolean;
  cameraSlot: number; // 1..8 (CAM1..CAM8)
  scenePattern: string;
  frontBrightnessPct: number; // 25 | 50 | 75 | 100
  rearRatioPct: number;       // default 25% capped
  batteryMv: number;
  batteryPct: number;
  charging: boolean;
  lowBattery: boolean;
  rssiDbm: number;
  firmwareVersion: string;
  state: TallyState;
  frontColor: RgbColor;
  rearColor: RgbColor;
  identifyingUntilMs: number;
  lastSeenMs: number;
}

export interface StudioFlags {
  programCamera: number; // 1..8
  previewCamera: number; // 1..8
  programScene: string;
  previewScene: string;
  studioMode: boolean;
  streaming: boolean;
  recording: boolean;
  micMuted: boolean;
}

export interface ConnectionConfigPublic {
  mode: ConnectionMode;
  host: string;
  port: number;
  hasPassword: boolean;
  connected: boolean;
  statusText: string;
}

export interface ProtocolLogEntry {
  ts: string;
  direction: 'RX' | 'TX' | 'SYS';
  protocol: string;
  summary: string;
}

export interface ConsoleSnapshot {
  serverTimeMs: number;
  connection: ConnectionConfigPublic;
  studio: StudioFlags;
  devices: TallyDevice[];
  logs: ProtocolLogEntry[];
}
