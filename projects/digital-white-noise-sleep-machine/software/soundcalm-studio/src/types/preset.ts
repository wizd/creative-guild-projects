export const PRESET_SCHEMA = 'soundcalm.preset.v1' as const;

export const EQ_BAND_FREQS = [60, 230, 910, 3600, 10000] as const;
export const EQ_BAND_LABELS = ['60 Hz', '230 Hz', '910 Hz', '3.6 kHz', '10 kHz'] as const;

export type SoundscapeKey =
  | 'pure_white'
  | 'paul_kellet_pink'
  | 'brown_deep_ocean'
  | 'fan_desk_low'
  | 'fan_box_med'
  | 'fan_industrial_high'
  | 'fan_turbine_warm'
  | 'light_rain'
  | 'heavy_storm'
  | 'fireplace_hearth';

export interface SoundscapeMeta {
  id: number;
  key: SoundscapeKey;
  nameZh: string;
  nameEn: string;
  category: 'noise' | 'fan' | 'nature';
  slopeLabel: string;
  description: string;
}

export const SOUNDSCAPES: readonly SoundscapeMeta[] = [
  {
    id: 0,
    key: 'pure_white',
    nameZh: '纯白噪音',
    nameEn: 'Pure White Noise',
    category: 'noise',
    slopeLabel: '0 dB/oct',
    description: '平直宽带 TPDF 分布，强效掩蔽突发环境噪声与谈话声',
  },
  {
    id: 1,
    key: 'paul_kellet_pink',
    nameZh: 'Paul Kellet 粉红噪音',
    nameEn: 'Paul Kellet Pink',
    category: 'noise',
    slopeLabel: '-3 dB/oct',
    description: '经典 7 极点精密粉红滤波，各倍频程等能量，柔和护耳',
  },
  {
    id: 2,
    key: 'brown_deep_ocean',
    nameZh: '布朗 / 深海噪音',
    nameEn: 'Brown / Deep Ocean',
    category: 'noise',
    slopeLabel: '-6 dB/oct',
    description: '漏积分深沉低频伴随无理数周期超慢海浪呼吸，零循环感',
  },
  {
    id: 3,
    key: 'fan_desk_low',
    nameZh: '桌面静音风扇 (1档)',
    nameEn: 'Desk Fan · Low',
    category: 'fan',
    slopeLabel: '110/220Hz 共振',
    description: '轻柔卧室小风扇气流，细微叶片共振峰无高频刺耳感',
  },
  {
    id: 4,
    key: 'fan_box_med',
    nameZh: '经典箱式电扇 (2档)',
    nameEn: 'Box Fan · Med',
    category: 'fan',
    slopeLabel: '145/290/580Hz',
    description: '饱满中低频箱扇声底，模拟经典机械电扇格栅共振',
  },
  {
    id: 5,
    key: 'fan_industrial_high',
    nameZh: '强力循环扇 (3档)',
    nameEn: 'Air Circulator · High',
    category: 'fan',
    slopeLabel: '195/410/820Hz',
    description: '宽频高风速空气湍流，适合嘈杂街区与强隔音掩蔽',
  },
  {
    id: 6,
    key: 'fan_turbine_warm',
    nameZh: '暖声涡轮睡房风 (4档)',
    nameEn: 'Warm Turbine Fan',
    category: 'fan',
    slopeLabel: '125/310Hz 暖腔',
    description: '低沉层流阻尼风道质感，搭配倒相腔体温暖包裹感',
  },
  {
    id: 7,
    key: 'light_rain',
    nameZh: '窗外轻雨',
    nameEn: 'Light Steady Rain',
    category: 'nature',
    slopeLabel: '泊松微雨滴',
    description: '细密绵绵雨幕叠加泊松随机高频微滴冲击，永不重复',
  },
  {
    id: 8,
    key: 'heavy_storm',
    nameZh: '夜雨暴雨与远雷',
    nameEn: 'Heavy Storm & Thunder',
    category: 'nature',
    slopeLabel: '45-110Hz 滚雷',
    description: '厚实雨帘与极低频远方随机滚雷包络，自然沉浸助眠',
  },
  {
    id: 9,
    key: 'fireplace_hearth',
    nameZh: '冬夜壁炉柴火',
    nameEn: 'Fireplace Hearth',
    category: 'nature',
    slopeLabel: '暖火床 + 噼啪',
    description: '温暖低频余烬摇曳与泊松随机木柴爆裂微音，柔和限幅',
  },
] as const;

export type TimerMinutes = 0 | 30 | 60 | 90;

export interface SoundCalmPreset {
  schema: typeof PRESET_SCHEMA;
  name: string;
  soundscapeId: number;
  soundscapeKey: SoundscapeKey;
  volume: number;
  toneCutoffHz: number;
  timerMinutes: TimerMinutes;
  fadeoutMinutes: number;
  amberLedBrightness: number;
  childLock: boolean;
  eqBandsDb: [number, number, number, number, number];
}

export const FACTORY_PRESETS: readonly SoundCalmPreset[] = [
  {
    schema: PRESET_SCHEMA,
    name: 'Deep Bedside Pink (默认护耳粉红)',
    soundscapeId: 1,
    soundscapeKey: 'paul_kellet_pink',
    volume: 0.65,
    toneCutoffHz: 9500,
    timerMinutes: 60,
    fadeoutMinutes: 15,
    amberLedBrightness: 0.12,
    childLock: false,
    eqBandsDb: [2.0, 1.0, 0.0, -1.5, -3.5],
  },
  {
    schema: PRESET_SCHEMA,
    name: 'Warm Box Fan (经典卧室电扇)',
    soundscapeId: 4,
    soundscapeKey: 'fan_box_med',
    volume: 0.68,
    toneCutoffHz: 6800,
    timerMinutes: 60,
    fadeoutMinutes: 15,
    amberLedBrightness: 0.10,
    childLock: false,
    eqBandsDb: [3.0, 1.5, -0.5, -2.5, -5.0],
  },
  {
    schema: PRESET_SCHEMA,
    name: 'Baby Nursery Safe (婴儿房柔和低频)',
    soundscapeId: 2,
    soundscapeKey: 'brown_deep_ocean',
    volume: 0.52,
    toneCutoffHz: 4200,
    timerMinutes: 90,
    fadeoutMinutes: 15,
    amberLedBrightness: 0.06,
    childLock: true,
    eqBandsDb: [2.5, 1.5, -1.0, -4.0, -7.0],
  },
  {
    schema: PRESET_SCHEMA,
    name: 'Tinnitus Relief (耳鸣柔和掩蔽)',
    soundscapeId: 7,
    soundscapeKey: 'light_rain',
    volume: 0.58,
    toneCutoffHz: 11500,
    timerMinutes: 0,
    fadeoutMinutes: 15,
    amberLedBrightness: 0.08,
    childLock: false,
    eqBandsDb: [-1.0, 0.0, 1.0, 2.5, 1.0],
  },
  {
    schema: PRESET_SCHEMA,
    name: 'Cabin Hearth (冬夜柴火暖炉)',
    soundscapeId: 9,
    soundscapeKey: 'fireplace_hearth',
    volume: 0.66,
    toneCutoffHz: 8600,
    timerMinutes: 30,
    fadeoutMinutes: 15,
    amberLedBrightness: 0.15,
    childLock: false,
    eqBandsDb: [3.5, 2.0, 0.0, -1.0, -2.0],
  },
];

export function clamp(val: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, val));
}

export function normalizePreset(input: Partial<SoundCalmPreset>): SoundCalmPreset {
  const foundByKey = SOUNDSCAPES.find((s) => s.key === input.soundscapeKey);
  const foundById =
    typeof input.soundscapeId === 'number'
      ? SOUNDSCAPES.find((s) => s.id === Math.trunc(input.soundscapeId!))
      : undefined;
  const meta = foundByKey ?? foundById ?? SOUNDSCAPES[1];

  const validTimers: TimerMinutes[] = [0, 30, 60, 90];
  const timerMinutes: TimerMinutes = validTimers.includes(input.timerMinutes as TimerMinutes)
    ? (input.timerMinutes as TimerMinutes)
    : 60;

  const rawEq = Array.isArray(input.eqBandsDb) ? input.eqBandsDb : [0, 0, 0, 0, 0];
  const eqBandsDb: [number, number, number, number, number] = [0, 1, 2, 3, 4].map((i) => {
    const v = Number(rawEq[i] ?? 0);
    return Number.isFinite(v) ? Number(clamp(v, -12, 12).toFixed(1)) : 0;
  }) as [number, number, number, number, number];

  return {
    schema: PRESET_SCHEMA,
    name: (typeof input.name === 'string' && input.name.trim().slice(0, 64)) || 'Custom Sleep Preset',
    soundscapeId: meta.id,
    soundscapeKey: meta.key,
    volume: Number(clamp(Number(input.volume ?? 0.65), 0, 1).toFixed(3)),
    toneCutoffHz: Math.round(clamp(Number(input.toneCutoffHz ?? 9500), 800, 18000)),
    timerMinutes,
    fadeoutMinutes: Math.round(clamp(Number(input.fadeoutMinutes ?? 15), 1, 30)),
    amberLedBrightness: Number(clamp(Number(input.amberLedBrightness ?? 0.12), 0, 1).toFixed(2)),
    childLock: Boolean(input.childLock),
    eqBandsDb,
  };
}

export function validatePresetJson(rawJson: string): { ok: true; preset: SoundCalmPreset } | { ok: false; error: string } {
  let parsed: unknown;
  try {
    parsed = JSON.parse(rawJson);
  } catch {
    return { ok: false, error: 'Invalid JSON syntax' };
  }
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    return { ok: false, error: 'Preset root must be a JSON object' };
  }
  const obj = parsed as Record<string, unknown>;
  if (obj.schema !== PRESET_SCHEMA) {
    return { ok: false, error: `Unsupported schema: expected "${PRESET_SCHEMA}"` };
  }
  if (!Array.isArray(obj.eqBandsDb) || obj.eqBandsDb.length !== 5) {
    return { ok: false, error: 'eqBandsDb must be a 5-element array' };
  }
  return { ok: true, preset: normalizePreset(obj as Partial<SoundCalmPreset>) };
}

export function serializePresetJson(preset: SoundCalmPreset): string {
  return JSON.stringify(normalizePreset(preset), null, 2) + '\n';
}

export function formatFirmwareCStruct(preset: SoundCalmPreset): string {
  const p = normalizePreset(preset);
  return [
    `/* Generated by SoundCalm Mini Studio (${p.name}) */`,
    `soundcalm_config_t cfg = {`,
    `    .soundscape = (soundcalm_soundscape_t)${p.soundscapeId}, /* ${p.soundscapeKey} */`,
    `    .volume = ${p.volume.toFixed(3)}f,`,
    `    .tone_cutoff_hz = ${p.toneCutoffHz}.0f,`,
    `    .eq_bands_db = { ${p.eqBandsDb.map((v) => `${v.toFixed(1)}f`).join(', ')} },`,
    `    .timer_total_seconds = ${p.timerMinutes * 60}u,`,
    `    .fadeout_seconds = ${p.fadeoutMinutes * 60}u,`,
    `};`,
  ].join('\n');
}
