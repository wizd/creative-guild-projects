import test from 'node:test';
import assert from 'node:assert/strict';

import {
  applyDatumOffset,
  decodeBleFrame,
  encodeBleFrame,
  parseSerialJsonLine,
} from '../src/protocol.js';
import {
  appendWallSegment,
  buildClosingSegment,
  calcQuickGeometry,
  computeFloorPlanMetrics,
  exportFloorPlanSvg,
  exportMeasurementsCsv,
} from '../src/geometry.js';
import { DEMO_PRESETS } from '../src/simulator.js';
import type { MeasurementFrame, WallSegment } from '../src/types.js';

test('BLE 16-byte binary frame encode/decode & CRC-8 integrity', () => {
  const sample: MeasurementFrame = {
    seq: 108,
    mode: 'area',
    datum: 'rear',
    distanceMm: 4288.5,
    pitchDeg: -1.4,
    rollDeg: 0.3,
    batteryPct: 86,
    levelLocked: false,
    laserOn: true,
    validRange: true,
    timestampIso: new Date().toISOString(),
  };

  const encoded = encodeBleFrame(sample);
  assert.equal(encoded.length, 16);
  assert.equal(encoded[0], 0x4c);
  assert.equal(encoded[1], 0x54);

  const decoded = decodeBleFrame(encoded);
  assert.ok(decoded);
  assert.equal(decoded.seq, 108);
  assert.equal(decoded.mode, 'area');
  assert.equal(decoded.datum, 'rear');
  assert.equal(decoded.distanceMm, 4288.5);
  assert.equal(decoded.pitchDeg, -1.4);
  assert.equal(decoded.rollDeg, 0.3);
  assert.equal(decoded.batteryPct, 86);
  assert.equal(decoded.levelLocked, false);

  // Flip 1 bit and verify CRC-8 rejects corrupted frame
  encoded[6] ^= 0x04;
  assert.equal(decodeBleFrame(encoded), null);
});

test('WebSerial JSON line parser & datum compensation', () => {
  const line =
    '{"v":1,"seq":7,"mode":"single","datum":"rear","distance_mm":3285.4,"pitch_deg":0.1,"roll_deg":-0.2,"battery_pct":95,"level_locked":true}\n';
  const parsed = parseSerialJsonLine(line);
  assert.ok(parsed);
  assert.equal(parsed.seq, 7);
  assert.equal(parsed.distanceMm, 3285.4);
  assert.equal(parsed.levelLocked, true);
  assert.equal(parseSerialJsonLine('not-json'), null);

  assert.equal(applyDatumOffset(1000, 'front'), 1000);
  assert.equal(applyDatumOffset(1000, 'rear'), 1088);
  assert.equal(applyDatumOffset(1000, 'tripod'), 1044);
});

test('2D L-shaped floor plan area, closure, auto-close, SVG & CSV export', () => {
  const lRoom = DEMO_PRESETS[0];
  const segments: WallSegment[] = [];
  for (const step of lRoom.steps) {
    segments.push(
      appendWallSegment(segments, step.lengthMm, step.angleDeg, {
        label: step.label,
        datum: 'rear',
        pitchDeg: step.pitchDeg,
        rollDeg: step.rollDeg,
      }),
    );
  }

  const metrics = computeFloorPlanMetrics(segments);
  assert.equal(metrics.segmentCount, 6);
  assert.equal(metrics.isClosed, true);
  assert.equal(metrics.closureGapMm, 0);
  // L-shaped room: 5.2*3.4 + 3.2*1.4 = 17.68 + 4.48 = 22.16 m^2
  assert.equal(metrics.areaM2, 22.16);
  assert.equal(metrics.perimeterMm, 20000);

  // Open 3-wall box should auto-close cleanly
  const openSegs: WallSegment[] = [];
  openSegs.push(appendWallSegment(openSegs, 4000, 0));
  openSegs.push(appendWallSegment(openSegs, 3000, 90));
  openSegs.push(appendWallSegment(openSegs, 4000, 180));
  const closing = buildClosingSegment(openSegs);
  assert.ok(closing);
  assert.equal(closing.lengthMm, 3000);
  assert.equal(closing.angleDeg, 270);
  openSegs.push(closing);
  assert.equal(computeFloorPlanMetrics(openSegs).areaM2, 12);

  // Quick geometry calculator
  const q = calcQuickGeometry([
    appendWallSegment([], 5000, 0),
    appendWallSegment([], 4000, 90),
  ]);
  assert.equal(q.areaM2, 20);
  assert.equal(q.pythagorasHeightMm, 3000);

  // SVG & CSV export integrity
  const svg = exportFloorPlanSvg(segments, 'Test Living Room', 'mm');
  assert.ok(svg.includes('<svg'));
  assert.ok(svg.includes('5200 mm'));
  assert.ok(svg.includes('22.16 m²'));

  const csv = exportMeasurementsCsv(segments, 'Test Living Room');
  const csvLines = csv.trim().split('\n');
  assert.equal(csvLines.length, 7);
  assert.ok(csvLines[1].includes('North Wall (TV)'));
});
