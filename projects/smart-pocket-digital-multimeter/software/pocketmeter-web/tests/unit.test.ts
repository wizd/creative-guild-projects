import { describe, expect, it } from 'vitest';
import { evaluateAlarm } from '../src/alarm';
import { buildCsvContent } from '../src/csv';
import { encodeHostCommand, formatReading, parseTelemetryLine } from '../src/protocol';
import { SignalSimulator } from '../src/simulator';
import type { AlarmConfig, LoggedSample } from '../src/types';

describe('PocketMeter Web Protocol & Telemetry', () => {
  it('parses valid firmware NDJSON telemetry frames', () => {
    const line =
      '{"ts_ms":1200,"mode":"DCV","range":"3.3V","auto_range":true,"value":3.294,"raw":3.294,"unit":"V","rms":3.294,"min":3.28,"max":3.30,"freq_hz":0,"duty_pct":0,"hold":false,"rel":false,"rel_offset":0,"continuity":false,"overload":false,"selv_warn":false,"batt_pct":88}';
    const frame = parseTelemetryLine(line, 1700000000000);
    expect(frame).not.toBeNull();
    expect(frame?.mode).toBe('DCV');
    expect(frame?.value).toBeCloseTo(3.294, 4);
    expect(frame?.batt_pct).toBe(88);
  });

  it('rejects malformed or unknown mode NDJSON', () => {
    expect(parseTelemetryLine('not json')).toBeNull();
    expect(parseTelemetryLine('{"mode":"MAINS_220V","value":220}')).toBeNull();
  });

  it('encodes bidirectional host commands as newline-terminated JSON', () => {
    expect(encodeHostCommand({ cmd: 'set_mode', mode: 'OHM' })).toBe('{"cmd":"set_mode","mode":"OHM"}\n');
    expect(encodeHostCommand({ cmd: 'toggle_hold' })).toBe('{"cmd":"toggle_hold"}\n');
  });

  it('formats readings cleanly across units and overload', () => {
    expect(formatReading(4702, 'Ohm', false)).toEqual({ text: '4.702', displayUnit: 'kΩ' });
    expect(formatReading(0.145, 'A', false)).toEqual({ text: '145.0', displayUnit: 'mA' });
    expect(formatReading(1.42, 'A', false)).toEqual({ text: '1.420', displayUnit: 'A' });
    expect(formatReading(1000, 'Hz', false)).toEqual({ text: '1.000', displayUnit: 'kHz' });
    expect(formatReading(99, 'V', true)).toEqual({ text: 'OL', displayUnit: 'V' });
  });
});

describe('Offline Signal Simulator & Alarms', () => {
  it('supports HOLD, REL, and SELV >36V over-voltage alert drill', () => {
    const sim = new SignalSimulator();
    sim.setPreset('mcu-3v3-rail');
    const f1 = sim.nextFrame(1000);
    expect(f1.mode).toBe('DCV');
    expect(f1.value).toBeGreaterThan(3.0);

    sim.toggleRel();
    const fRel = sim.nextFrame(1200);
    expect(fRel.rel).toBe(true);
    expect(Math.abs(fRel.value)).toBeLessThan(0.25);

    sim.toggleHold();
    const fHold = sim.nextFrame(1400);
    expect(fHold.hold).toBe(true);

    // Switch to SELV safety drill and verify >36V triggers hard SELV alarm
    sim.setPreset('selv-ovp-drill');
    let sawSelv = false;
    const cfg: AlarmConfig = { enabled: true, lowThreshold: null, highThreshold: 36.0, voiceEnabled: false, beepEnabled: false };
    for (let i = 0; i < 16; i++) {
      const fr = sim.nextFrame(2000 + i * 200);
      const ev = evaluateAlarm(fr, cfg);
      if (ev.level === 'selv') sawSelv = true;
    }
    expect(sawSelv).toBe(true);
  });

  it('builds valid RFC 4180 CSV export with header and rows', () => {
    const sim = new SignalSimulator();
    const fr = sim.nextFrame(1700000000000);
    const sample: LoggedSample = { ...fr, alarm_state: 'ok' };
    const csv = buildCsvContent([sample]);
    const lines = csv.trim().split('\n');
    expect(lines[0]).toContain('PocketMeter DMM Telemetry Export');
    expect(lines[1]).toContain('timestamp_iso,ts_ms,mode,range,value');
    expect(lines[2]).toContain(',DCV,');
  });
});
