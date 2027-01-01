import { describe, expect, it } from 'vitest';
import {
  OfflineBatterySimulator,
  computeFanPwmPercent,
  computeTwoStepDcIrMohm,
  evaluateHealthGrade,
  modelOpenCircuitVoltage,
} from '../src/batteryEngine';
import { buildCurvesCsv, buildSessionJson } from '../src/exporters';
import { parseNdjsonTelemetryLine } from '../src/serialClient';

describe('CellCheck Web Battery Engine & Protocol', () => {
  it('computes accurate two-step pulse DC-IR with tare subtraction', () => {
    // 35 mOhm + 12 mOhm tare = 47 mOhm -> 0.4A step gives 18.8 mV drop
    const ir = computeTwoStepDcIrMohm(4.0953, 0.1, 4.0765, 0.5, 12.0);
    expect(ir).toBeCloseTo(35.0, 0);
    expect(computeTwoStepDcIrMohm(3.8, 0.1, 3.79, 0.12)).toBe(-1);
  });

  it('assigns A/B/C/SCRAP health grades accurately across chemistries', () => {
    expect(evaluateHealthGrade('LIION_3V7', 2480, 34.5, 2600)).toBe('A');
    expect(evaluateHealthGrade('NIMH_1V2', 1540, 96.0, 2000)).toBe('B');
    expect(evaluateHealthGrade('LIFEPO4_3V2', 1415, 47.0, 1500)).toBe('A');
    expect(evaluateHealthGrade('ALKALINE_1V5', 740, 372.0, 2200)).toBe('SCRAP');
  });

  it('models monotonically decreasing open-circuit voltage curves', () => {
    for (const chem of ['LIION_3V7', 'LIFEPO4_3V2', 'NIMH_1V2', 'ALKALINE_1V5'] as const) {
      const v0 = modelOpenCircuitVoltage(chem, 0);
      const v50 = modelOpenCircuitVoltage(chem, 0.5);
      const v95 = modelOpenCircuitVoltage(chem, 0.95);
      expect(v0).toBeGreaterThan(v50);
      expect(v50).toBeGreaterThan(v95);
    }
  });

  it('runs offline 4-slot simulator cleanly to completion with all 4 grades', () => {
    const sim = new OfflineBatterySimulator();
    sim.runToCompletion();
    const channels = sim.getChannels();
    expect(channels).toHaveLength(4);
    for (const ch of channels) {
      expect(ch.state).toBe('DONE');
      expect(ch.capacityMah).toBeGreaterThan(500);
      expect(ch.energyWh).toBeGreaterThan(0.5);
      expect(ch.curve.length).toBeGreaterThan(10);
      expect(ch.grade).not.toBe('PENDING');
    }
    expect(channels[0].grade).toBe('A');
    expect(channels[1].grade).toBe('B');
    expect(channels[2].grade).toBe('A');
    expect(channels[3].grade).toBe('SCRAP');
  });

  it('computes thermal fan curve and parses NDJSON WebSerial telemetry frames', () => {
    expect(computeFanPwmPercent(30)).toBe(0);
    expect(computeFanPwmPercent(45)).toBe(65);
    expect(computeFanPwmPercent(60)).toBe(100);

    const frame = parseNdjsonTelemetryLine(
      '{"type":"telemetry","ts_ms":5000,"fan_pct":45,"channels":[{"ch":1,"state":"DISCHARGING","chem":"LIION_3V7","v_mv":3750,"i_ma":800,"ir_mohm":35.0,"mah":1200.0,"wh":4.500,"temp_c":36.2,"grade":"PENDING"}]}',
    );
    expect(frame).not.toBeNull();
    expect(frame?.channels[0].v_mv).toBe(3750);
    expect(parseNdjsonTelemetryLine('invalid line')).toBeNull();
  });

  it('exports valid structured JSON and CSV data', () => {
    const sim = new OfflineBatterySimulator();
    sim.runToCompletion();
    const jsonText = buildSessionJson(sim.getChannels(), 'demo');
    const parsed = JSON.parse(jsonText);
    expect(parsed.tool).toBe('CellCheck Pro');
    expect(parsed.summary).toHaveLength(4);
    expect(parsed.curves).toHaveLength(4);

    const csvText = buildCurvesCsv(sim.getChannels());
    const lines = csvText.trim().split('\n');
    expect(lines[0]).toContain('channel,chemistry,grade,time_min,voltage_v');
    expect(lines.length).toBeGreaterThan(50);
  });
});
