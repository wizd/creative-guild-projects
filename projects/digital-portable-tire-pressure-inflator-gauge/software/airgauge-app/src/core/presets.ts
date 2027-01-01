import { PressureUnit, toKpa } from "./units.js";

export type VehicleCategory = "sedan" | "suv" | "road_bike" | "mtb" | "ball" | "custom";

export interface TirePreset {
  id: string;
  name: string;
  nameZh: string;
  category: VehicleCategory;
  targetKpa: number;
  rearTargetKpa?: number;
  minKpa: number;
  maxKpa: number;
  preferredUnit: PressureUnit;
  isFactory: boolean;
  notes?: string;
}

export const FACTORY_PRESETS: readonly TirePreset[] = [
  {
    id: "factory-sedan",
    name: "Sedan",
    nameZh: "轿车",
    category: "sedan",
    targetKpa: toKpa(36.0, "PSI"),
    rearTargetKpa: toKpa(36.0, "PSI"),
    minKpa: toKpa(20.0, "PSI"),
    maxKpa: toKpa(50.0, "PSI"),
    preferredUnit: "PSI",
    isFactory: true,
    notes: "Standard passenger car cold tire pressure (36 PSI / 2.48 BAR)",
  },
  {
    id: "factory-suv",
    name: "SUV",
    nameZh: "SUV",
    category: "suv",
    targetKpa: toKpa(38.0, "PSI"),
    rearTargetKpa: toKpa(40.0, "PSI"),
    minKpa: toKpa(25.0, "PSI"),
    maxKpa: toKpa(55.0, "PSI"),
    preferredUnit: "PSI",
    isFactory: true,
    notes: "SUV / Crossover cold tire pressure (38 PSI front / 40 PSI rear)",
  },
  {
    id: "factory-road-bike",
    name: "Road Bike",
    nameZh: "公路自行车",
    category: "road_bike",
    targetKpa: toKpa(85.0, "PSI"),
    rearTargetKpa: toKpa(90.0, "PSI"),
    minKpa: toKpa(60.0, "PSI"),
    maxKpa: toKpa(120.0, "PSI"),
    preferredUnit: "PSI",
    isFactory: true,
    notes: "700×28c road clincher high-pressure tire (85 PSI / 5.86 BAR)",
  },
  {
    id: "factory-mtb",
    name: "Mountain Bike",
    nameZh: "山地车",
    category: "mtb",
    targetKpa: toKpa(40.0, "PSI"),
    rearTargetKpa: toKpa(42.0, "PSI"),
    minKpa: toKpa(20.0, "PSI"),
    maxKpa: toKpa(65.0, "PSI"),
    preferredUnit: "PSI",
    isFactory: true,
    notes: "27.5/29\" trail & cross-country MTB tire (40 PSI / 2.76 BAR)",
  },
  {
    id: "factory-basketball",
    name: "Basketball",
    nameZh: "篮球",
    category: "ball",
    targetKpa: toKpa(8.0, "PSI"),
    minKpa: toKpa(4.0, "PSI"),
    maxKpa: toKpa(15.0, "PSI"),
    preferredUnit: "PSI",
    isFactory: true,
    notes: "FIBA / NBA standard size 7 basketball (7.5–8.5 PSI)",
  },
];

export function createCustomPreset(input: {
  name: string;
  targetValue: number;
  rearTargetValue?: number;
  unit: PressureUnit;
  category?: VehicleCategory;
  notes?: string;
}): TirePreset {
  const cleanName = input.name.trim();
  if (!cleanName) {
    throw new Error("Preset name cannot be empty");
  }
  const targetKpa = Math.min(Math.max(toKpa(input.targetValue, input.unit), 10), 920);
  const rearTargetKpa =
    input.rearTargetValue !== undefined && Number.isFinite(input.rearTargetValue) && input.rearTargetValue > 0
      ? Math.min(Math.max(toKpa(input.rearTargetValue, input.unit), 10), 920)
      : undefined;

  return {
    id: `custom-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    name: cleanName,
    nameZh: cleanName,
    category: input.category ?? "custom",
    targetKpa,
    rearTargetKpa,
    minKpa: Math.max(10, targetKpa * 0.5),
    maxKpa: Math.min(930, Math.max(targetKpa * 1.4, targetKpa + 60)),
    preferredUnit: input.unit,
    isFactory: false,
    notes: input.notes?.trim() || undefined,
  };
}
