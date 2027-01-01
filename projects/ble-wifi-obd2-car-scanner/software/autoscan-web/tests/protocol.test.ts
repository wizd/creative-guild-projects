import { describe, expect, it } from 'vitest';
import { DTC_DATABASE, lookupDtc } from '../src/obd/dtcDatabase.ts';
import {
  checkMode04Safety,
  decodeMode01Response,
  decodeMode03Response,
  encodeDtcWord,
  formatDtcWord,
} from '../src/obd/protocol.ts';
import { OfflineSimulatorTransport } from '../src/obd/transport.ts';
import { TripLogger } from '../src/obd/tripLogger.ts';

describe('OBD-II Mode 01 PID decoding', () => {
  it('decodes RPM, speed, coolant, throttle, MAP, STFT, and control voltage', () => {
    expect(decodeMode01Response('41 0C 1A F8')).toEqual({ pid: 0x0c, value: 1726, unit: 'rpm' });
    expect(decodeMode01Response('7E8 41 0D 58')).toEqual({ pid: 0x0d, value: 88, unit: 'km/h' });
    expect(decodeMode01Response('41 05 82')).toEqual({ pid: 0x05, value: 90, unit: '°C' });
    expect(decodeMode01Response('41 11 80')).toEqual({ pid: 0x11, value: 50.2, unit: '%' });
    expect(decodeMode01Response('41 0B 65')).toEqual({ pid: 0x0b, value: 101, unit: 'kPa' });
    expect(decodeMode01Response('41 06 88')).toEqual({ pid: 0x06, value: 6.3, unit: '%' });
    expect(decodeMode01Response('41 42 37 78')).toEqual({ pid: 0x42, value: 14.2, unit: 'V' });
  });
});

describe('OBD-II Mode 03 DTC decoding & bilingual database', () => {
  it('round-trips P/C/B/U DTC words and parses Mode 03 frames', () => {
    for (const code of ['P0300', 'P0171', 'C0035', 'B0100', 'U0100']) {
      const w = encodeDtcWord(code);
      expect(formatDtcWord(w)).toBe(code);
    }
    expect(decodeMode03Response('43 03 03 00 01 71 04 20')).toEqual(['P0300', 'P0171', 'P0420']);
    expect(decodeMode03Response('43 00')).toEqual([]);
  });

  it('provides bilingual CN/EN explanations for common P0xxx codes', () => {
    expect(DTC_DATABASE.length).toBeGreaterThanOrEqual(50);
    const p0300 = lookupDtc('P0300');
    expect(p0300.titleZh).toContain('失火');
    expect(p0300.titleEn).toContain('Misfire');
  });
});

describe('Mode 04 KOEO safety interlock & offline simulator', () => {
  it('blocks Mode 04 while engine running or unconfirmed, allows when KOEO armed', async () => {
    expect(checkMode04Safety(850, 0, true).allowed).toBe(false);
    expect(checkMode04Safety(0, 12, true).allowed).toBe(false);
    expect(checkMode04Safety(0, 0, false).allowed).toBe(false);
    expect(checkMode04Safety(0, 0, true).allowed).toBe(true);

    const sim = new OfflineSimulatorTransport();
    await sim.connect();
    sim.setScenario('city');
    expect(await sim.sendCommand('04')).toContain('ERR');

    sim.setScenario('koeo');
    expect(await sim.sendCommand('04')).toContain('ERR');
    expect(await sim.sendCommand('ATSAFE1')).toContain('OK');
    expect(await sim.sendCommand('04')).toBe('44');
    expect(await sim.sendCommand('03')).toBe('43 00');
  });
});

describe('TripLogger CSV & JSON export', () => {
  it('records telemetry and formats valid CSV & JSON', () => {
    const log = new TripLogger(10);
    log.record({
      timestamp: 1767180000000,
      rpm: 2200,
      speedKmh: 80,
      coolantC: 90,
      throttlePct: 26,
      mapKpa: 54,
      stftPct: 1.5,
      engineLoadPct: 40,
      iatC: 25,
      batteryV: 14.2,
    });
    const csv = log.toCsv();
    expect(csv).toContain('timestamp_iso,rpm,speed_kmh');
    expect(csv).toContain(',2200,80,90,');
    const json = JSON.parse(log.toJson(['P0420']));
    expect(json.activeDtcs).toEqual(['P0420']);
    expect(json.stats.maxRpm).toBe(2200);
  });
});
