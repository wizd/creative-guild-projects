export type PressureUnit = "PSI" | "BAR" | "kPa" | "kg/cm²";

export const ALL_UNITS: readonly PressureUnit[] = ["PSI", "BAR", "kPa", "kg/cm²"];

export const KPA_PER_PSI = 6.894757293168;
export const KPA_PER_BAR = 100.0;
export const KPA_PER_KGCM2 = 98.0665;
export const MAX_SENSOR_KPA = 1000.0;

export function toKpa(value: number, unit: PressureUnit): number {
  switch (unit) {
    case "PSI":
      return value * KPA_PER_PSI;
    case "BAR":
      return value * KPA_PER_BAR;
    case "kPa":
      return value;
    case "kg/cm²":
      return value * KPA_PER_KGCM2;
  }
}

export function fromKpa(kpa: number, unit: PressureUnit): number {
  switch (unit) {
    case "PSI":
      return kpa / KPA_PER_PSI;
    case "BAR":
      return kpa / KPA_PER_BAR;
    case "kPa":
      return kpa;
    case "kg/cm²":
      return kpa / KPA_PER_KGCM2;
  }
}

export function unitDecimals(unit: PressureUnit): number {
  switch (unit) {
    case "PSI":
      return 1;
    case "BAR":
      return 2;
    case "kPa":
      return 0;
    case "kg/cm²":
      return 2;
  }
}

export function formatPressureValue(kpa: number, unit: PressureUnit): string {
  return fromKpa(kpa, unit).toFixed(unitDecimals(unit));
}

export function formatPressure(kpa: number, unit: PressureUnit): string {
  return `${formatPressureValue(kpa, unit)} ${unit}`;
}
