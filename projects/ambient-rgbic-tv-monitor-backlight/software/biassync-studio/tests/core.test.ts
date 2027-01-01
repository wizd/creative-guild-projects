import test from 'node:test';
import assert from 'node:assert/strict';

import { buildPerimeterNodes, MAX_TOTAL_LEDS } from '../src/core/geometry.ts';
import { buildGammaLut, DEFAULT_POWER_BUDGET, processFrameWithPowerLimit, toRgbw } from '../src/core/color.ts';
import { decodeAdalightFrame, encodeAdalightFrame, encodeDdpPacket } from '../src/core/adalight.ts';
import { BUILTIN_EFFECTS, DEFAULT_SEGMENTS, renderBuiltinEffect, renderCustomSegments, synthesizeVirtualAudio } from '../src/core/effects.ts';
import { renderProceduralMovieFrame, sampleEdgesFromRgba } from '../src/core/screenSampler.ts';

test('perimeter geometry splits CH_A and CH_B evenly and caps at 300 LEDs', () => {
  const res = buildPerimeterNodes({ top: 38, right: 22, bottom: 38, left: 22 });
  assert.equal(res.nodes.length, 120);
  assert.equal(res.chACount, 60);
  assert.equal(res.chBCount, 60);
  assert.equal(res.nodes[0].channel, 'A');
  assert.equal(res.nodes[60].channel, 'B');

  const capped = buildPerimeterNodes({ top: 100, right: 100, bottom: 100, left: 100 });
  assert.ok(capped.nodes.length <= MAX_TOTAL_LEDS);
});

test('Gamma 2.2 LUT & SK6812 RGBW white extraction match firmware math', () => {
  const lut = buildGammaLut(2.2);
  assert.equal(lut[0], 0);
  assert.equal(lut[255], 255);
  assert.ok(lut[128] >= 54 && lut[128] <= 58, `expected ~56, got ${lut[128]}`);

  const w = toRgbw({ r: 220, g: 180, b: 100 }, 'SK6812_GRBW');
  assert.deepEqual(w, { r: 120, g: 80, b: 0, w: 100 });
});

test('current budget limiter caps 180 full-white LEDs within safe SELV budget', () => {
  const white = Array.from({ length: 180 }, () => ({ r: 255, g: 255, b: 255 }));
  const { telemetry } = processFrameWithPowerLimit(white, 90, {
    gamma: 2.2,
    brightness: 255,
    stripType: 'WS2812B_GRB',
    budget: DEFAULT_POWER_BUDGET,
  });
  assert.equal(telemetry.currentLimited, true);
  assert.ok(telemetry.chAMa <= DEFAULT_POWER_BUDGET.maxChannelMa);
  assert.ok(telemetry.chBMa <= DEFAULT_POWER_BUDGET.maxChannelMa);
  assert.ok(telemetry.totalMa <= DEFAULT_POWER_BUDGET.maxTotalMa);
});

test('Adalight & UDP DDP packet codecs round-trip accurately', () => {
  const pixels = [
    { r: 12, g: 34, b: 56 },
    { r: 250, g: 100, b: 20 },
    { r: 0, g: 255, b: 128 },
  ];
  const ada = encodeAdalightFrame(pixels);
  assert.equal(ada[0], 0x41);
  assert.equal(ada[1], 0x64);
  assert.equal(ada[2], 0x61);
  const decoded = decodeAdalightFrame(ada);
  assert.deepEqual(decoded, pixels);

  const ddp = encodeDdpPacket(pixels, 7, true);
  assert.equal(ddp.length, 10 + 9);
  assert.equal(ddp[0], 0x41); // v1 + PUSH
  assert.equal(ddp[9], 9);
});

test('screen edge sampler accurately identifies 4-edge calibration colors', () => {
  const w = 96;
  const h = 54;
  const rgba = new Uint8ClampedArray(w * h * 4);
  renderProceduralMovieFrame('colorbars', w, h, 0, rgba);
  const { nodes } = buildPerimeterNodes({ top: 10, right: 6, bottom: 10, left: 6 });
  const sampled = sampleEdgesFromRgba(rgba, w, h, nodes, {
    sampleDepthPct: 14,
    saturationBoost: 1.0,
    smoothing: 0,
  });

  const leftMid = sampled[3]; // left edge -> Emerald (30, 235, 135)
  const topMid = sampled[6 + 5]; // top edge -> Cyan (0, 220, 255)
  const rightMid = sampled[6 + 10 + 3]; // right edge -> Magenta (255, 40, 180)
  const botMid = sampled[6 + 10 + 6 + 5]; // bottom edge -> Amber (255, 185, 30)

  assert.ok(leftMid.g > 200 && leftMid.r < 80);
  assert.ok(topMid.b > 200 && topMid.g > 180 && topMid.r < 60);
  assert.ok(rightMid.r > 200 && rightMid.b > 140 && rightMid.g < 80);
  assert.ok(botMid.r > 200 && botMid.g > 140 && botMid.b < 80);
});

test('all 12 built-in effects and custom RGBIC segments render valid frames', () => {
  assert.equal(BUILTIN_EFFECTS.length, 12);
  const audio = synthesizeVirtualAudio(1200, 80);
  for (const ef of BUILTIN_EFFECTS) {
    const px = renderBuiltinEffect(ef.id, 60, 1500, 128, 180, audio);
    assert.equal(px.length, 60);
    const energy = px.reduce((acc, p) => acc + p.r + p.g + p.b, 0);
    assert.ok(energy > 0, `Effect ${ef.key} produced black frame`);
  }
  const segPx = renderCustomSegments(DEFAULT_SEGMENTS, 60, 1000, 40);
  assert.equal(segPx.length, 60);
  assert.ok(segPx[0].b > 100);
});
