import { EqBand, FilterType } from "./biquad.js";

export interface EqPreset {
  id: string;
  slot: number;
  name: string;
  nameZh: string;
  description: string;
  preampDb: number;
  bands: EqBand[];
}

function b(
  id: number,
  type: FilterType,
  freqHz: number,
  gainDb: number,
  q: number,
  enabled = true
): EqBand {
  return { id, enabled, type, freqHz, gainDb, q };
}

export const HEADPHONE_PRESETS: EqPreset[] = [
  {
    id: "harman-2018",
    slot: 1,
    name: "Harman Over-Ear 2018",
    nameZh: "哈曼目标曲线 (Harman 2018)",
    description: "Warm sub-bass shelf (+5.5 dB @ 105 Hz), clean lower-mid dip, natural 3 kHz pinna gain.",
    preampDb: -5.5,
    bands: [
      b(1, "LSC", 105, 5.5, 0.71),
      b(2, "PK", 220, -1.8, 0.9),
      b(3, "PK", 600, 0.0, 1.2),
      b(4, "PK", 1400, 1.2, 1.1),
      b(5, "PK", 3000, 3.8, 1.35),
      b(6, "PK", 4800, 1.5, 1.8),
      b(7, "PK", 6500, -1.2, 2.5),
      b(8, "PK", 9000, -0.8, 2.0),
      b(9, "HSC", 11500, -1.5, 0.71),
      b(10, "PK", 16000, 0.0, 1.41),
    ],
  },
  {
    id: "neutral-monitor",
    slot: 2,
    name: "Neutral Studio Monitor",
    nameZh: "中性监听参考 (Studio Neutral)",
    description: "Diffuse-field studio reference for mixing, mastering, and critical listening.",
    preampDb: -1.3,
    bands: [
      b(1, "LSC", 65, 1.2, 0.71),
      b(2, "PK", 160, -0.6, 1.0),
      b(3, "PK", 450, 0.0, 1.41),
      b(4, "PK", 1000, 0.0, 1.41),
      b(5, "PK", 2800, 0.8, 1.6),
      b(6, "PK", 5500, -0.8, 2.2),
      b(7, "PK", 8000, -1.0, 2.5),
      b(8, "PK", 11000, 0.4, 1.8),
      b(9, "HSC", 14000, 0.5, 0.71),
      b(10, "PK", 18000, 0.0, 1.41),
    ],
  },
  {
    id: "vocal-presence",
    slot: 3,
    name: "Vocal Presence Boost",
    nameZh: "人声增强 (Vocal Presence)",
    description: "Forward acoustic & vocal midrange clarity (1.2–4.2 kHz) with controlled sibilance.",
    preampDb: -4.9,
    bands: [
      b(1, "LSC", 80, -1.5, 0.71),
      b(2, "PK", 200, -2.0, 1.1),
      b(3, "PK", 500, 0.5, 1.2),
      b(4, "PK", 1200, 2.4, 1.15),
      b(5, "PK", 2600, 4.2, 1.25),
      b(6, "PK", 4200, 2.5, 1.6),
      b(7, "PK", 6800, -1.5, 3.0),
      b(8, "PK", 9500, 0.5, 2.0),
      b(9, "HSC", 12500, 1.2, 0.71),
      b(10, "PK", 16000, 0.0, 1.41),
    ],
  },
  {
    id: "iem-bass-punch",
    slot: 4,
    name: "IEM Bass Punch",
    nameZh: "入耳动感低频 (IEM Punch)",
    description: "Deep sub-bass rumble with clean 180 Hz separation and smooth 7.5 kHz anti-sibilance.",
    preampDb: -6.1,
    bands: [
      b(1, "LSC", 85, 6.0, 0.75),
      b(2, "PK", 180, -2.2, 1.2),
      b(3, "PK", 400, -0.5, 1.41),
      b(4, "PK", 1000, 0.0, 1.41),
      b(5, "PK", 2500, 2.2, 1.3),
      b(6, "PK", 4500, 1.0, 1.8),
      b(7, "PK", 7500, -2.4, 3.2),
      b(8, "PK", 10500, 0.8, 2.0),
      b(9, "HSC", 13000, 1.5, 0.71),
      b(10, "PK", 17000, 0.0, 1.41),
    ],
  },
  {
    id: "flat",
    slot: 0,
    name: "Flat Reference",
    nameZh: "直通平直 (Flat Bypass)",
    description: "Bit-transparent 0.0 dB unity reference across all 10 bands.",
    preampDb: 0.0,
    bands: [
      b(1, "LSC", 32, 0.0, 0.71),
      b(2, "PK", 64, 0.0, 1.41),
      b(3, "PK", 125, 0.0, 1.41),
      b(4, "PK", 250, 0.0, 1.41),
      b(5, "PK", 500, 0.0, 1.41),
      b(6, "PK", 1000, 0.0, 1.41),
      b(7, "PK", 2000, 0.0, 1.41),
      b(8, "PK", 4000, 0.0, 1.41),
      b(9, "PK", 8000, 0.0, 1.41),
      b(10, "HSC", 16000, 0.0, 0.71),
    ],
  },
];

export function clonePreset(preset: EqPreset): { preampDb: number; bands: EqBand[] } {
  return {
    preampDb: preset.preampDb,
    bands: preset.bands.map((band) => ({ ...band })),
  };
}
