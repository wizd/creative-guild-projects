/**
 * AutoScan OBD2 — Trip Telemetry Ring Buffer & CSV/JSON Exporter
 */

import type { PidSample } from './protocol.ts';

export class TripLogger {
  private samples: PidSample[] = [];
  private readonly maxSamples: number;

  constructor(maxSamples = 1800) {
    this.maxSamples = maxSamples;
  }

  record(sample: PidSample): void {
    this.samples.push(sample);
    if (this.samples.length > this.maxSamples) {
      this.samples.shift();
    }
  }

  clear(): void {
    this.samples = [];
  }

  getSamples(): readonly PidSample[] {
    return this.samples;
  }

  getRecent(count = 40): readonly PidSample[] {
    return this.samples.slice(-count);
  }

  getStats(): { count: number; maxRpm: number; maxSpeed: number; maxCoolant: number; minBattery: number } {
    if (this.samples.length === 0) {
      return { count: 0, maxRpm: 0, maxSpeed: 0, maxCoolant: 0, minBattery: 0 };
    }
    let maxRpm = 0;
    let maxSpeed = 0;
    let maxCoolant = -999;
    let minBattery = 999;
    for (const s of this.samples) {
      if (s.rpm > maxRpm) maxRpm = s.rpm;
      if (s.speedKmh > maxSpeed) maxSpeed = s.speedKmh;
      if (s.coolantC > maxCoolant) maxCoolant = s.coolantC;
      if (s.batteryV < minBattery) minBattery = s.batteryV;
    }
    return {
      count: this.samples.length,
      maxRpm,
      maxSpeed,
      maxCoolant,
      minBattery: Number(minBattery.toFixed(2)),
    };
  }

  toCsv(): string {
    const header = 'timestamp_iso,rpm,speed_kmh,coolant_c,throttle_pct,map_kpa,stft_pct,engine_load_pct,iat_c,battery_v';
    const rows = this.samples.map((s) =>
      [
        new Date(s.timestamp).toISOString(),
        s.rpm,
        s.speedKmh,
        s.coolantC,
        s.throttlePct,
        s.mapKpa,
        s.stftPct,
        s.engineLoadPct,
        s.iatC,
        s.batteryV,
      ].join(',')
    );
    return [header, ...rows].join('\n') + '\n';
  }

  toJson(activeDtcs: string[]): string {
    return JSON.stringify(
      {
        generator: 'AutoScan OBD2 Web HUD v1.0 (MIT)',
        exportedAt: new Date().toISOString(),
        stats: this.getStats(),
        activeDtcs,
        samples: this.samples,
      },
      null,
      2
    );
  }
}
