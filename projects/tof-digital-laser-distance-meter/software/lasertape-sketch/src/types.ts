export type MeasureMode =
  | 'single'
  | 'continuous'
  | 'area'
  | 'volume'
  | 'pythagoras_single'
  | 'pythagoras_double'
  | 'level';

export type DatumMode = 'front' | 'rear' | 'tripod';

export type DisplayUnit = 'mm' | 'm' | 'in';

export interface MeasurementFrame {
  seq: number;
  mode: MeasureMode;
  datum: DatumMode;
  distanceMm: number;
  pitchDeg: number;
  rollDeg: number;
  batteryPct: number;
  levelLocked: boolean;
  laserOn: boolean;
  validRange: boolean;
  timestampIso: string;
}

export interface WallSegment {
  id: number;
  label: string;
  lengthMm: number;
  angleDeg: number; // 0 = East (+X), 90 = South (+Y), 180 = West (-X), 270 = North (-Y)
  datum: DatumMode;
  pitchDeg: number;
  rollDeg: number;
  levelLocked: boolean;
  x1Mm: number;
  y1Mm: number;
  x2Mm: number;
  y2Mm: number;
  timestampIso: string;
  autoClosed?: boolean;
}

export interface FloorPlanMetrics {
  segmentCount: number;
  perimeterMm: number;
  areaM2: number;
  closureGapMm: number;
  isClosed: boolean;
  bboxMinX: number;
  bboxMaxX: number;
  bboxMinY: number;
  bboxMaxY: number;
  widthMm: number;
  heightMm: number;
  centroidX: number;
  centroidY: number;
}
