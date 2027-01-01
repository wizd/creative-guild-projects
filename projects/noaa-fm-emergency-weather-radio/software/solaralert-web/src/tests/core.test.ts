import { describe, expect, it } from 'vitest';
import { REGION_PROFILES } from '../data/regions';
import {
  formatFrequency,
  isValidFrequency,
  runGoertzel1050Hz,
  runSimulatedAutoScan,
  synthesizeTestTone,
} from '../core/radioModel';
import { estimatePowerBudget } from '../core/powerBudget';
import { exportFirmwareHeader } from '../core/presetStorage';

describe('SolarAlert Web Core Models', () => {
  it('validates FM, AM, and NOAA 7-channel frequencies accurately', () => {
    expect(isValidFrequency('FM', 64000)).toBe(true);
    expect(isValidFrequency('FM', 108000)).toBe(true);
    expect(isValidFrequency('FM', 63900)).toBe(false);
    expect(isValidFrequency('AM', 520)).toBe(true);
    expect(isValidFrequency('AM', 1710)).toBe(true);
    expect(isValidFrequency('AM', 1720)).toBe(false);
    expect(isValidFrequency('NOAA_WB', 162550)).toBe(true);
    expect(isValidFrequency('NOAA_WB', 162410)).toBe(false);
    expect(formatFrequency('NOAA_WB', 162550)).toBe('WX7 · 162.550 MHz');
  });

  it('runs RSSI-sorted auto-scan and accounts for terrain/antenna loss', () => {
    const seattle = REGION_PROFILES.find((r) => r.id === 'us-seattle')!;
    const openScan = runSimulatedAutoScan('FM', seattle.presets, 'open_ridge', true);
    expect(openScan.length).toBe(2);
    expect(openScan[0].rssiDbuv).toBeGreaterThanOrEqual(openScan[1].rssiDbuv);
    expect(openScan[0].freqKhz).toBe(94900);

    const retracted = runSimulatedAutoScan('NOAA_WB', seattle.presets, 'mountain_valley', false);
    const extended = runSimulatedAutoScan('NOAA_WB', seattle.presets, 'mountain_valley', true);
    expect(extended.length).toBeGreaterThanOrEqual(retracted.length);
  });

  it('detects 1050Hz NOAA alert tone and rejects 950Hz & broadband noise', () => {
    const clean = runGoertzel1050Hz(synthesizeTestTone('clean_1050'));
    expect(clean.detected).toBe(true);
    expect(clean.purity).toBeGreaterThan(0.6);

    const noisy = runGoertzel1050Hz(synthesizeTestTone('noisy_1050'));
    expect(noisy.detected).toBe(true);

    const offFreq = runGoertzel1050Hz(synthesizeTestTone('false_950'));
    expect(offFreq.detected).toBe(false);

    const noise = runGoertzel1050Hz(synthesizeTestTone('storm_noise'));
    expect(noise.detected).toBe(false);
  });

  it('estimates battery runtime and CN3791 solar self-sustaining balance', () => {
    const watch = estimatePowerBudget({
      batteryMah: 3200,
      solarWatt: 1.5,
      sunHoursPerDay: 5,
      weatherFactor: 0.8,
      mode: 'noaa_watch_sleep',
    });
    expect(watch.runtimeHours).toBeGreaterThan(200);
    expect(watch.selfSustaining).toBe(true);

    const phone = estimatePowerBudget({
      batteryMah: 3200,
      solarWatt: 1.5,
      sunHoursPerDay: 2,
      weatherFactor: 0.3,
      mode: 'reverse_5v_phone',
    });
    expect(phone.reserveProtectedMah).toBe(480);
    expect(phone.selfSustaining).toBe(false);
  });

  it('exports valid C header presets matching firmware struct', () => {
    const seattle = REGION_PROFILES[0];
    const header = exportFirmwareHeader(seattle.name, seattle.presets);
    expect(header).toContain('SA_BAND_NOAA_WB, 162550U');
    expect(header).toContain('SOLARALERT_DEFAULT_PRESETS[');
  });
});
