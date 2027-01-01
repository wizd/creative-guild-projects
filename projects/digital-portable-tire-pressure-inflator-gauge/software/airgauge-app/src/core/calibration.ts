import { MAX_SENSOR_KPA } from "./units.js";

export interface CalibrationState {
  zeroOffsetKpa: number;
  spanScale: number;
  lastCalibratedAt: string | null;
  referenceTrueKpa: number | null;
  referenceRawKpa: number | null;
}

export const FACTORY_CALIBRATION: CalibrationState = {
  zeroOffsetKpa: 0.0,
  spanScale: 1.0,
  lastCalibratedAt: null,
  referenceTrueKpa: null,
  referenceRawKpa: null,
};

export function applyCalibration(cal: CalibrationState, rawKpa: number): number {
  const corrected = (rawKpa - cal.zeroOffsetKpa) * cal.spanScale;
  return corrected < 0 ? 0 : corrected;
}

export function calibrateZeroPoint(current: CalibrationState, rawAtmosphericKpa: number): CalibrationState {
  if (!Number.isFinite(rawAtmosphericKpa) || Math.abs(rawAtmosphericKpa) > 50.0) {
    throw new Error("Zero-point drift exceeds safe limit (±50 kPa / ±7.25 PSI). Verify vent valve is open.");
  }
  return {
    ...current,
    zeroOffsetKpa: Number(rawAtmosphericKpa.toFixed(4)),
    lastCalibratedAt: new Date().toISOString(),
  };
}

export function calibrateTwoPoint(
  rawZeroKpa: number,
  rawRefKpa: number,
  trueRefKpa: number
): CalibrationState {
  if (!Number.isFinite(rawZeroKpa) || Math.abs(rawZeroKpa) > 50.0) {
    throw new Error("Zero-point drift exceeds ±50 kPa safe bound.");
  }
  if (!Number.isFinite(trueRefKpa) || trueRefKpa < 30.0 || trueRefKpa > MAX_SENSOR_KPA) {
    throw new Error("Reference pressure must be between 30 kPa and 1000 kPa.");
  }
  const deltaRaw = rawRefKpa - rawZeroKpa;
  if (deltaRaw < 10.0) {
    throw new Error("Measured reference pressure must exceed zero reading by at least 10 kPa.");
  }
  const spanScale = trueRefKpa / deltaRaw;
  if (spanScale < 0.8 || spanScale > 1.2) {
    throw new Error(`Computed span factor (${spanScale.toFixed(4)}) outside ±20% sensor tolerance.`);
  }
  return {
    zeroOffsetKpa: Number(rawZeroKpa.toFixed(4)),
    spanScale: Number(spanScale.toFixed(6)),
    lastCalibratedAt: new Date().toISOString(),
    referenceTrueKpa: Number(trueRefKpa.toFixed(3)),
    referenceRawKpa: Number(rawRefKpa.toFixed(3)),
  };
}

export function computeErrorPercent(measuredKpa: number, trueKpa: number): number {
  if (trueKpa <= 0) return 0;
  return ((measuredKpa - trueKpa) / trueKpa) * 100;
}
