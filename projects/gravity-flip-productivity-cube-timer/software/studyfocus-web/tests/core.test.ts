import { describe, expect, it } from 'vitest';
import {
  buildFirmwareCommands,
  clampFaceMinutes,
  classifyGravityVector,
  formatMmSs,
} from '../src/core/cubeEngine';
import { buildHeatmap } from '../src/core/heatmap';
import {
  exportSessionsToCsv,
  exportSessionsToJson,
  generateDemoSessions,
  parseImportedHistory,
} from '../src/core/storage';

describe('cubeEngine gravity vector & protocol', () => {
  it('classifies all 6 canonical gravity vectors accurately', () => {
    expect(classifyGravityVector({ x: 0, y: 1, z: 0 })).toEqual({ face: 0, shockRejected: false });
    expect(classifyGravityVector({ x: 1, y: 0, z: 0 })).toEqual({ face: 1, shockRejected: false });
    expect(classifyGravityVector({ x: 0, y: -1, z: 0 })).toEqual({ face: 2, shockRejected: false });
    expect(classifyGravityVector({ x: -1, y: 0, z: 0 })).toEqual({ face: 3, shockRejected: false });
    expect(classifyGravityVector({ x: 0, y: 0, z: 1 })).toEqual({ face: 4, shockRejected: false });
    expect(classifyGravityVector({ x: 0, y: 0, z: -1 })).toEqual({ face: 5, shockRejected: false });
  });

  it('rejects diagonal 45-deg jitter and impact shocks', () => {
    expect(classifyGravityVector({ x: 0.707, y: 0.707, z: 0 })).toEqual({ face: null, shockRejected: false });
    expect(classifyGravityVector({ x: 0, y: 1.9, z: 0 })).toEqual({ face: null, shockRejected: true });
    expect(classifyGravityVector({ x: 0, y: 0.1, z: 0 })).toEqual({ face: null, shockRejected: true });
  });

  it('clamps face minutes to [1, 180] and builds firmware commands', () => {
    expect(clampFaceMinutes(0)).toBe(1);
    expect(clampFaceMinutes(999)).toBe(180);
    expect(buildFirmwareCommands([1, 2, 3, 5, 10, 15], 'SOFT_BUZZER', false)).toEqual([
      'SET_FACES 1,2,3,5,10,15',
      'SET_MODE 1',
      'SET_FACEDOWN_PAUSE 0',
    ]);
    expect(formatMmSs(25 * 60_000)).toBe('25:00');
    expect(formatMmSs(61_000)).toBe('01:01');
  });
});

describe('heatmap & storage import/export', () => {
  it('generates deterministic demo dataset within 200-session Flash limit', () => {
    const demo = generateDemoSessions('2026-12-31');
    expect(demo.length).toBeGreaterThan(50);
    expect(demo.length).toBeLessThanOrEqual(200);

    const hm = buildHeatmap(demo, '2026-12-31', 52);
    expect(hm.weeks.length).toBe(52);
    expect(hm.days.length).toBe(364);
    expect(hm.totalMinutes).toBeGreaterThan(1000);
    expect(hm.currentStreakDays).toBeGreaterThanOrEqual(1);
  });

  it('round-trips firmware JSON and CSV history cleanly', () => {
    const sample = generateDemoSessions('2026-12-31').slice(-10);
    const json = exportSessionsToJson(sample);
    const parsedJson = parseImportedHistory(json);
    expect(parsedJson.length).toBe(10);
    expect(parsedJson[0].elapsedSeconds).toBe(sample[0].elapsedSeconds);

    const csv = exportSessionsToCsv(sample);
    const parsedCsv = parseImportedHistory(csv);
    expect(parsedCsv.length).toBe(10);
    expect(parsedCsv[9].plannedMinutes).toBe(sample[9].plannedMinutes);
  });
});
