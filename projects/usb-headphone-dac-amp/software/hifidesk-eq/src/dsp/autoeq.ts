import { clamp, EqBand, FilterType } from "./biquad.js";
import { clonePreset, HEADPHONE_PRESETS } from "./presets.js";

export interface AutoEqProfile {
  preampDb: number;
  bands: EqBand[];
  warnings: string[];
}

function normalizeFilterType(raw: string): FilterType {
  const token = raw.toUpperCase();
  if (token === "PK" || token === "PEQ") return "PK";
  if (token === "LSC" || token === "LS" || token === "LSQ") return "LSC";
  if (token === "HSC" || token === "HS" || token === "HSQ") return "HSC";
  if (token === "LP" || token === "LPQ") return "LP";
  if (token === "HP" || token === "HPQ") return "HP";
  return "PK";
}

/**
 * Parse standard AutoEQ / EqualizerAPO ParametricEQ text format:
 *   Preamp: -5.5 dB
 *   Filter 1: ON LSC Fc 105 Hz Gain 5.5 dB Q 0.71
 *   Filter 2: ON PK Fc 220 Hz Gain -1.8 dB Q 0.90
 */
export function parseAutoEqText(text: string): AutoEqProfile {
  const base = clonePreset(HEADPHONE_PRESETS[HEADPHONE_PRESETS.length - 1]); // Flat 10 bands
  let preampDb = 0.0;
  const parsedBands: EqBand[] = [];
  const warnings: string[] = [];

  const lines = text.split(/\r?\n/);
  for (let lineNo = 0; lineNo < lines.length; lineNo++) {
    const line = lines[lineNo].trim();
    if (!line || line.startsWith("#") || line.startsWith(";")) continue;

    const preampMatch = /^Preamp:\s*([+-]?\d+(?:\.\d+)?)\s*dB/i.exec(line);
    if (preampMatch) {
      preampDb = clamp(parseFloat(preampMatch[1]), -24, 12);
      continue;
    }

    const filterMatch =
      /^Filter\s+(\d+):\s*(ON|OFF)\s+(PK|PEQ|LSC|LS|LSQ|HSC|HS|HSQ|LP|LPQ|HP|HPQ)\s+Fc\s+(\d+(?:\.\d+)?)\s*Hz(?:\s+Gain\s+([+-]?\d+(?:\.\d+)?)\s*dB)?(?:\s+Q\s+(\d+(?:\.\d+)?))?/i.exec(
        line
      );
    if (filterMatch) {
      if (parsedBands.length >= 10) {
        warnings.push(`Line ${lineNo + 1}: ignored extra filter beyond 10-band hardware limit.`);
        continue;
      }
      const enabled = filterMatch[2].toUpperCase() === "ON";
      const type = normalizeFilterType(filterMatch[3]);
      const freqHz = clamp(parseFloat(filterMatch[4]), 20, 20000);
      const gainDb = filterMatch[5] !== undefined ? clamp(parseFloat(filterMatch[5]), -18, 18) : 0;
      const q = filterMatch[6] !== undefined ? clamp(parseFloat(filterMatch[6]), 0.1, 16) : 0.71;

      parsedBands.push({
        id: parsedBands.length + 1,
        enabled,
        type,
        freqHz,
        gainDb,
        q,
      });
    } else if (/^Filter\s+/i.test(line)) {
      warnings.push(`Line ${lineNo + 1}: could not parse filter syntax ("${line}").`);
    }
  }

  // Fill remaining slots up to 10 bands with neutral placeholders
  const finalBands: EqBand[] = [];
  for (let i = 0; i < 10; i++) {
    if (i < parsedBands.length) {
      finalBands.push({ ...parsedBands[i], id: i + 1 });
    } else {
      finalBands.push({ ...base.bands[i], id: i + 1, enabled: false, gainDb: 0 });
    }
  }

  return { preampDb, bands: finalBands, warnings };
}

/**
 * Serialize 10-band PEQ state into standard AutoEQ / EqualizerAPO ParametricEQ text.
 */
export function serializeAutoEqText(preampDb: number, bands: EqBand[], title = "HiFiDesk DAC Preset"): string {
  const out: string[] = [
    `# ${title} — Exported by HiFiDesk EQ Studio (MIT)`,
    `Preamp: ${preampDb.toFixed(1)} dB`,
  ];
  for (let i = 0; i < bands.length; i++) {
    const b = bands[i];
    const state = b.enabled ? "ON" : "OFF";
    const freqStr = Number.isInteger(b.freqHz) ? String(b.freqHz) : b.freqHz.toFixed(1);
    if (b.type === "LP" || b.type === "HP") {
      out.push(`Filter ${i + 1}: ${state} ${b.type} Fc ${freqStr} Hz Q ${b.q.toFixed(2)}`);
    } else {
      out.push(
        `Filter ${i + 1}: ${state} ${b.type} Fc ${freqStr} Hz Gain ${b.gainDb.toFixed(1)} dB Q ${b.q.toFixed(2)}`
      );
    }
  }
  return out.join("\n") + "\n";
}
