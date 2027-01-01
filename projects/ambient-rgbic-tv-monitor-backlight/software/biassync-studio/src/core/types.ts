export type StripType = 'SK6812_GRBW' | 'WS2812B_GRB';
export type ControlTab = 'sync' | 'segments' | 'effects';
export type MovieSceneId = 'cyberpunk' | 'sunset' | 'aurora' | 'orbit' | 'colorbars';

export interface Rgb {
  r: number;
  g: number;
  b: number;
}

export interface Rgbw extends Rgb {
  w: number;
}

export interface EdgeLayout {
  top: number;
  right: number;
  bottom: number;
  left: number;
}

export interface LedNode {
  index: number;
  edge: 'top' | 'right' | 'bottom' | 'left';
  channel: 'A' | 'B';
  /** Normalized position around screen perimeter [0..1] x [0..1] */
  nx: number;
  ny: number;
  /** Outward projection direction vector (45-deg rail wall throw) */
  dx: number;
  dy: number;
}

export interface PowerBudget {
  maxTotalMa: number;
  maxChannelMa: number;
  mcuOverheadMa: number;
  maPerChannelFull: number;
  idleMaPerLed: number;
}

export interface FrameTelemetry {
  chAMa: number;
  chBMa: number;
  totalMa: number;
  watts: number;
  throttleScale: number;
  currentLimited: boolean;
}

export interface GradientSegment {
  id: string;
  label: string;
  startPct: number;
  endPct: number;
  colorHex: string;
}

export interface AudioBands {
  bass: number;
  mid: number;
  treble: number;
  peak: number;
  beat: boolean;
}

export interface BuiltinEffectMeta {
  id: number;
  key: string;
  nameZh: string;
  nameEn: string;
  category: 'eye-care' | 'ambient' | 'music';
}

export interface StudioState {
  lang: 'zh' | 'en';
  tab: ControlTab;
  layout: EdgeLayout;
  stripType: StripType;
  brightness: number; // 0..255
  gamma: number;      // 1.0..3.0 (default 2.2)
  budget: PowerBudget;
  // Screen sync settings
  movieScene: MovieSceneId;
  sampleDepthPct: number; // 8..28%
  smoothing: number;      // 0..0.9
  saturationBoost: number;// 0.8..1.6
  showSampleZones: boolean;
  showLedNodes: boolean;
  // Custom RGBIC segments
  segments: GradientSegment[];
  segmentFlowSpeed: number; // 0..100
  // Built-in standalone modes (0..11)
  effectId: number;
  effectSpeed: number;     // 0..255
  effectIntensity: number; // 0..255
  virtualAudioDrive: number; // 0..100
  // Live protocol inspector
  protocolView: 'adalight' | 'ddp';
}
