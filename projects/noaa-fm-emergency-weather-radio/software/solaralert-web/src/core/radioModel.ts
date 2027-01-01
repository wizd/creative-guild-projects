import { NOAA_CHANNELS_KHZ, type RadioBand, type StationPreset } from '../data/regions';

export type TerrainEnv = 'open_ridge' | 'suburban' | 'mountain_valley' | 'storm_front';

export interface EnvAttenuation {
  label: string;
  fmLossDb: number;
  amLossDb: number;
  noaaLossDb: number;
  noiseFloorDb: number;
}

export const TERRAIN_PROFILES: Record<TerrainEnv, EnvAttenuation> = {
  open_ridge: { label: 'Open Ridge / Camp', fmLossDb: 0, amLossDb: 0, noaaLossDb: 0, noiseFloorDb: 2 },
  suburban: { label: 'Suburban / Urban', fmLossDb: 6, amLossDb: 10, noaaLossDb: 5, noiseFloorDb: 5 },
  mountain_valley: { label: 'Mountain Valley', fmLossDb: 15, amLossDb: 8, noaaLossDb: 14, noiseFloorDb: 4 },
  storm_front: { label: 'Severe Storm Front', fmLossDb: 9, amLossDb: 16, noaaLossDb: 8, noiseFloorDb: 9 },
};

export interface ScannedStation {
  band: RadioBand;
  freqKhz: number;
  rssiDbuv: number;
  snrDb: number;
  label: string;
  callsign: string;
}

export interface GoertzelResult {
  targetPower: number;
  guardLoPower: number;
  guardHiPower: number;
  purity: number;
  sidebandRatio: number;
  rms: number;
  detected: boolean;
}

export function isValidFrequency(band: RadioBand, freqKhz: number): boolean {
  if (!Number.isFinite(freqKhz)) return false;
  if (band === 'FM') return freqKhz >= 64000 && freqKhz <= 108000;
  if (band === 'AM') return freqKhz >= 520 && freqKhz <= 1710;
  return (NOAA_CHANNELS_KHZ as readonly number[]).includes(freqKhz);
}

export function formatFrequency(band: RadioBand, freqKhz: number): string {
  if (band === 'NOAA_WB') {
    const idx = (NOAA_CHANNELS_KHZ as readonly number[]).indexOf(freqKhz);
    const ch = idx >= 0 ? `WX${idx + 1} · ` : '';
    return `${ch}${(freqKhz / 1000).toFixed(3)} MHz`;
  }
  if (band === 'FM') {
    return `${(freqKhz / 1000).toFixed(1)} MHz`;
  }
  return `${Math.round(freqKhz)} kHz`;
}

export function simulateSignalAt(
  band: RadioBand,
  freqKhz: number,
  presets: StationPreset[],
  env: TerrainEnv,
  antennaExtended: boolean,
): { rssiDbuv: number; snrDb: number; station: StationPreset | null } {
  const att = TERRAIN_PROFILES[env];
  const antGain = antennaExtended ? 0 : band === 'AM' ? -3 : -14;
  const bandLoss = band === 'FM' ? att.fmLossDb : band === 'AM' ? att.amLossDb : att.noaaLossDb;

  const exact = presets.find((p) => p.band === band && p.freqKhz === freqKhz) ?? null;
  if (!exact) {
    const baseFloor = Math.max(4, 10 + att.noiseFloorDb + Math.round(antGain / 4));
    return { rssiDbuv: baseFloor, snrDb: 0, station: null };
  }

  const rssi = Math.max(6, Math.min(72, exact.baseRssiDbuv - bandLoss + antGain));
  const snr = Math.max(0, Math.min(35, exact.baseSnrDb - Math.round(bandLoss * 0.6) - Math.round(att.noiseFloorDb * 0.7) + Math.round(antGain * 0.5)));
  return { rssiDbuv: rssi, snrDb: snr, station: exact };
}

export function runSimulatedAutoScan(
  band: RadioBand,
  presets: StationPreset[],
  env: TerrainEnv,
  antennaExtended: boolean,
  minRssiDbuv = 18,
  minSnrDb = 4,
): ScannedStation[] {
  const results: ScannedStation[] = [];
  for (const p of presets) {
    if (p.band !== band) continue;
    const sig = simulateSignalAt(band, p.freqKhz, presets, env, antennaExtended);
    if (sig.rssiDbuv >= minRssiDbuv && sig.snrDb >= minSnrDb) {
      results.push({
        band: p.band,
        freqKhz: p.freqKhz,
        rssiDbuv: sig.rssiDbuv,
        snrDb: sig.snrDb,
        label: p.label,
        callsign: p.callsign,
      });
    }
  }
  return results.sort((a, b) => b.rssiDbuv - a.rssiDbuv || b.snrDb - a.snrDb || a.freqKhz - b.freqKhz);
}

/** Exact TypeScript counterpart of firmware `goertzel_1050hz.c` */
export function runGoertzel1050Hz(pcm: Float32Array, sampleRate = 8000): GoertzelResult {
  const n = pcm.length;
  const coeff = (f: number) => 2 * Math.cos((2 * Math.PI * f) / sampleRate);
  const powerAt = (c: number) => {
    let s1 = 0;
    let s2 = 0;
    for (let i = 0; i < n; i++) {
      const w = 0.5 * (1 - Math.cos((2 * Math.PI * i) / (n - 1)));
      const s0 = pcm[i] * w + c * s1 - s2;
      s2 = s1;
      s1 = s0;
    }
    return Math.max(0, s1 * s1 + s2 * s2 - c * s1 * s2);
  };

  let sumSq = 0;
  let winEnergy = 0;
  for (let i = 0; i < n; i++) {
    const x = pcm[i];
    sumSq += x * x;
    const w = 0.5 * (1 - Math.cos((2 * Math.PI * i) / (n - 1)));
    const wx = x * w;
    winEnergy += wx * wx;
  }
  const rms = Math.sqrt(sumSq / n);
  const targetPower = powerAt(coeff(1050));
  const guardLoPower = powerAt(coeff(950));
  const guardHiPower = powerAt(coeff(1150));
  const denom = winEnergy * n * 0.5;
  const purity = denom > 1e-9 ? targetPower / denom : 0;
  const sidebandRatio = targetPower / (Math.max(guardLoPower, guardHiPower) + 1e-7);

  const detected = rms >= 0.03 && purity >= 0.35 && sidebandRatio >= 6.0;
  return { targetPower, guardLoPower, guardHiPower, purity, sidebandRatio, rms, detected };
}

export function synthesizeTestTone(
  scenario: 'clean_1050' | 'noisy_1050' | 'false_950' | 'storm_noise',
  samples = 200,
  sampleRate = 8000,
): Float32Array {
  const out = new Float32Array(samples);
  let rng = 1337;
  const nextNoise = () => {
    rng = (Math.imul(rng, 1664525) + 1013904223) >>> 0;
    return (rng & 0xffff) / 32768 - 1;
  };
  for (let i = 0; i < samples; i++) {
    const t = i / sampleRate;
    let s = 0;
    if (scenario === 'clean_1050') {
      s = 0.72 * Math.sin(2 * Math.PI * 1050 * t);
    } else if (scenario === 'noisy_1050') {
      s = 0.55 * Math.sin(2 * Math.PI * 1050 * t) + 0.2 * nextNoise();
    } else if (scenario === 'false_950') {
      s = 0.72 * Math.sin(2 * Math.PI * 950 * t);
    } else {
      s = 0.55 * nextNoise();
    }
    out[i] = Math.max(-0.99, Math.min(0.99, s));
  }
  return out;
}
