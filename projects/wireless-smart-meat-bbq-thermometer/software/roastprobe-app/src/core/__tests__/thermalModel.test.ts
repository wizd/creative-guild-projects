import { describe, expect, it } from 'vitest';
import { computeCrc8, decodeBleTelemetryFrame } from '../bleClient';
import { formatEta, formatTemp, USDA_PRESETS } from '../presets';
import { SteakCookSimulator } from '../simulator';

describe('RoastProbe Web Thermal Model & BLE Codec', () => {
  it('exposes all 8 USDA/culinary presets synced with ESP-IDF firmware', () => {
    expect(USDA_PRESETS).toHaveLength(8);
    const chicken = USDA_PRESETS.find((p) => p.key === 'roast_chicken');
    expect(chicken?.targetTempC).toBe(74.0);
    expect(chicken?.usdaMinimumMet).toBe(true);
    expect(formatTemp(57.0, 'F', 1)).toBe('134.6°F');
    expect(formatEta(754)).toBe('12:34');
  });

  it('60x Ribeye Steak simulator predicts ETA, fires Carryover 3C alert at 54C, and overshoots to 57C when resting', () => {
    const sim = new SteakCookSimulator('steak_medium_rare');
    let sawEta = false;
    let sawCarryover = false;
    let restPeakC = 0;

    for (let i = 0; i < 200; i++) {
      const pt = sim.step(15);
      if (pt.state === 'COOKING' && pt.etaSeconds > 0) sawEta = true;
      if (!sawCarryover && pt.state === 'CARRYOVER_ALERT') {
        sawCarryover = true;
        expect(pt.coreTempC).toBeGreaterThanOrEqual(53.8);
        expect(pt.coreTempC).toBeLessThan(57.0);
        expect(pt.buzzerActive).toBe(true);
        // Pull steak from oven now to verify physical carryover cooking!
        sim.setResting(true);
      }
      if (sim.isResting()) {
        restPeakC = Math.max(restPeakC, pt.coreTempC);
      }
    }

    expect(sawEta).toBe(true);
    expect(sawCarryover).toBe(true);
    // Resting carryover must climb above the 54°C pull point
    expect(restPeakC).toBeGreaterThan(55.5);
  });

  it('detects injected probe open-circuit fault and recovers cleanly', () => {
    const sim = new SteakCookSimulator('steak_medium');
    sim.injectFault('OPEN_CIRCUIT');
    const faulted = sim.step(5);
    expect(faulted.state).toBe('FAULT');
    expect(faulted.probeAFault).toBe('OPEN_CIRCUIT');
    expect(faulted.buzzerActive).toBe(true);

    sim.setMuted(true);
    const muted = sim.step(5);
    expect(muted.buzzerActive).toBe(false);

    sim.injectFault('OK');
    const recovered = sim.step(5);
    expect(recovered.probeAFault).toBe('OK');
    expect(recovered.state).not.toBe('FAULT');
  });

  it('decodes 20-byte firmware BLE GATT binary frame and rejects corrupted CRC-8', () => {
    const buf = new ArrayBuffer(20);
    const dv = new DataView(buf);
    dv.setInt16(0, 5412, true); // 54.12°C core
    dv.setInt16(2, 20500, true); // 205.00°C ambient
    dv.setInt16(4, 5700, true); // 57.00°C target
    dv.setInt16(6, 5400, true); // 54.00°C pull
    dv.setInt32(8, 0, true); // ETA = 0
    dv.setInt16(12, 240, true); // +2.40°C/min
    dv.setUint8(14, 1); // STEAK_MEDIUM_RARE
    dv.setUint8(15, 3); // CARRYOVER_ALERT
    dv.setUint8(16, 0); // Probe A OK
    dv.setUint8(17, 0); // Probe B OK
    dv.setUint8(18, 0x04); // USB powered, not muted
    const u8 = new Uint8Array(buf);
    u8[19] = computeCrc8(u8, 19);

    const decoded = decodeBleTelemetryFrame(dv, 600);
    expect(decoded).not.toBeNull();
    expect(decoded?.coreTempC).toBeCloseTo(54.12, 2);
    expect(decoded?.ambientTempC).toBeCloseTo(205.0, 2);
    expect(decoded?.state).toBe('CARRYOVER_ALERT');
    expect(decoded?.buzzerActive).toBe(true);

    // Corrupt 1 bit -> CRC mismatch returns null
    u8[2] ^= 0x80;
    expect(decodeBleTelemetryFrame(dv, 600)).toBeNull();
  });
});
