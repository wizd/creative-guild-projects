import type { DatumMode, MeasurementFrame, MeasureMode } from './types.js';
import { applyDatumOffset } from './protocol.js';

export interface DemoWallStep {
  label: string;
  lengthMm: number;
  angleDeg: number;
  pitchDeg: number;
  rollDeg: number;
}

export interface DemoRoomPreset {
  id: string;
  name: string;
  description: string;
  steps: DemoWallStep[];
}

export const DEMO_PRESETS: DemoRoomPreset[] = [
  {
    id: 'l-living-room',
    name: 'L-Shaped Living Room (客厅 L 型户型)',
    description: '6-wall L-shaped living + dining room survey (22.16 m²)',
    steps: [
      { label: 'North Wall (TV)', lengthMm: 5200, angleDeg: 0, pitchDeg: 0.1, rollDeg: -0.2 },
      { label: 'East Window Wall', lengthMm: 3400, angleDeg: 90, pitchDeg: -0.1, rollDeg: 0.0 },
      { label: 'Dining Alcove In', lengthMm: 2000, angleDeg: 180, pitchDeg: 0.2, rollDeg: 0.1 },
      { label: 'Hallway Partition', lengthMm: 1400, angleDeg: 90, pitchDeg: 0.0, rollDeg: -0.1 },
      { label: 'South Entry Wall', lengthMm: 3200, angleDeg: 180, pitchDeg: -0.2, rollDeg: 0.2 },
      { label: 'West Corridor Wall', lengthMm: 4800, angleDeg: 270, pitchDeg: 0.1, rollDeg: 0.0 },
    ],
  },
  {
    id: 'master-bedroom',
    name: 'Master Bedroom (标准主卧 4.2×3.6m)',
    description: '4-wall rectangular bedroom survey (15.12 m²)',
    steps: [
      { label: 'Headboard Wall', lengthMm: 4200, angleDeg: 0, pitchDeg: 0.0, rollDeg: 0.1 },
      { label: 'Balcony Window', lengthMm: 3600, angleDeg: 90, pitchDeg: -0.1, rollDeg: 0.2 },
      { label: 'Wardrobe Wall', lengthMm: 4200, angleDeg: 180, pitchDeg: 0.2, rollDeg: -0.1 },
      { label: 'Door Side Wall', lengthMm: 3600, angleDeg: 270, pitchDeg: 0.1, rollDeg: 0.0 },
    ],
  },
  {
    id: 'workshop-bench',
    name: 'Woodworking Studio (木工与 3D 工作室)',
    description: '5-wall notched bench bay survey (13.38 m²)',
    steps: [
      { label: 'CNC Bench North', lengthMm: 3800, angleDeg: 0, pitchDeg: 0.0, rollDeg: 0.0 },
      { label: 'Tool Pegboard East', lengthMm: 2900, angleDeg: 90, pitchDeg: 0.1, rollDeg: -0.2 },
      { label: 'Printer Shelf', lengthMm: 1400, angleDeg: 180, pitchDeg: -0.1, rollDeg: 0.1 },
      { label: 'Pillar Offset', lengthMm: 900, angleDeg: 90, pitchDeg: 0.2, rollDeg: 0.0 },
      { label: 'South Storage', lengthMm: 2400, angleDeg: 180, pitchDeg: 0.0, rollDeg: 0.1 },
    ],
  },
];

export class OfflineLaserSimulator {
  private seq = 0;

  public sampleFrame(opts: {
    rawDistanceMm: number;
    datum: DatumMode;
    mode: MeasureMode;
    pitchDeg: number;
    rollDeg: number;
    jitter?: boolean;
  }): MeasurementFrame {
    const noise = opts.jitter ? (Math.random() - 0.5) * 1.4 : 0;
    const raw = Math.max(10, Math.min(6000, opts.rawDistanceMm + noise));
    const comp = applyDatumOffset(raw, opts.datum);
    const pitch = Math.round(opts.pitchDeg * 10) / 10;
    const roll = Math.round(opts.rollDeg * 10) / 10;

    return {
      seq: ++this.seq,
      mode: opts.mode,
      datum: opts.datum,
      distanceMm: comp,
      pitchDeg: pitch,
      rollDeg: roll,
      batteryPct: 91,
      levelLocked: Math.abs(pitch) <= 0.5 && Math.abs(roll) <= 0.5,
      laserOn: true,
      validRange: raw >= 10 && raw <= 6000,
      timestampIso: new Date().toISOString(),
    };
  }
}
