import type { TariffConfig } from "./types.js";

export type TariffTier = "peak" | "shoulder" | "valley";

export function classifyHourTier(hour: number, tariff: TariffConfig): TariffTier {
  const h = ((hour % 24) + 24) % 24;
  if (tariff.peak_hours.includes(h)) return "peak";
  if (tariff.valley_hours.includes(h)) return "valley";
  return "shoulder";
}

export function rateForHour(hour: number, tariff: TariffConfig): number {
  if (tariff.mode === "flat") return tariff.flat_rate;
  const tier = classifyHourTier(hour, tariff);
  if (tier === "peak") return tariff.peak_rate;
  if (tier === "valley") return tariff.valley_rate;
  return tariff.shoulder_rate;
}

export function computeEnergyCost(kwh: number, hour: number, tariff: TariffConfig): number {
  return Number((kwh * rateForHour(hour, tariff)).toFixed(4));
}

export function defaultTariffConfig(): TariffConfig {
  return {
    currency: "CNY",
    mode: "tou",
    flat_rate: 0.62,
    peak_rate: 0.86,     // 09:00-12:00, 18:00-22:00
    shoulder_rate: 0.62, // Remaining daytime hours
    valley_rate: 0.34,   // 23:00-07:00
    peak_hours: [9, 10, 11, 18, 19, 20, 21],
    valley_hours: [0, 1, 2, 3, 4, 5, 6, 23],
    updated_at: new Date().toISOString(),
  };
}
