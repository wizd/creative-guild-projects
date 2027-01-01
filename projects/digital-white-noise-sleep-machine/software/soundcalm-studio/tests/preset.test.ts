import assert from 'node:assert/strict';
import test from 'node:test';
import {
  EQ_BAND_FREQS,
  FACTORY_PRESETS,
  PRESET_SCHEMA,
  SOUNDSCAPES,
  formatFirmwareCStruct,
  normalizePreset,
  serializePresetJson,
  validatePresetJson,
} from '../src/types/preset.ts';

test('defines all 10 non-looping soundscapes matching C firmware IDs 0..9', () => {
  assert.equal(SOUNDSCAPES.length, 10);
  SOUNDSCAPES.forEach((sc, idx) => {
    assert.equal(sc.id, idx);
    assert.ok(sc.key.length > 0);
  });
  assert.equal(SOUNDSCAPES[0].key, 'pure_white');
  assert.equal(SOUNDSCAPES[1].key, 'paul_kellet_pink');
  assert.equal(SOUNDSCAPES[2].key, 'brown_deep_ocean');
  assert.equal(SOUNDSCAPES[9].key, 'fireplace_hearth');
});

test('defines 5 EQ center frequencies matching C DSP', () => {
  assert.deepEqual([...EQ_BAND_FREQS], [60, 230, 910, 3600, 10000]);
});

test('clamps out-of-range values during normalization', () => {
  const p = normalizePreset({
    soundscapeKey: 'fan_box_med',
    volume: 1.8,
    toneCutoffHz: 50,
    timerMinutes: 45 as unknown as 60,
    fadeoutMinutes: 99,
    amberLedBrightness: -0.5,
    eqBandsDb: [25, -30, 0, 6.5, 12],
  });
  assert.equal(p.schema, PRESET_SCHEMA);
  assert.equal(p.soundscapeId, 4);
  assert.equal(p.volume, 1);
  assert.equal(p.toneCutoffHz, 800);
  assert.equal(p.timerMinutes, 60);
  assert.equal(p.fadeoutMinutes, 30);
  assert.equal(p.amberLedBrightness, 0);
  assert.deepEqual(p.eqBandsDb, [12, -12, 0, 6.5, 12]);
});

test('round-trips JSON serialization and validation', () => {
  const raw = serializePresetJson(FACTORY_PRESETS[2]);
  const res = validatePresetJson(raw);
  assert.equal(res.ok, true);
  if (res.ok) {
    assert.deepEqual(res.preset, FACTORY_PRESETS[2]);
  }
});

test('rejects invalid preset schema and malformed EQ arrays', () => {
  const badSchema = validatePresetJson(JSON.stringify({ schema: 'wrong.v0', eqBandsDb: [0, 0, 0, 0, 0] }));
  assert.equal(badSchema.ok, false);
  const badEq = validatePresetJson(JSON.stringify({ schema: PRESET_SCHEMA, eqBandsDb: [0, 1] }));
  assert.equal(badEq.ok, false);
  const badJson = validatePresetJson('{not-json');
  assert.equal(badJson.ok, false);
});

test('formats valid C firmware soundcalm_config_t initializer', () => {
  const c = formatFirmwareCStruct(FACTORY_PRESETS[1]);
  assert.match(c, /soundcalm_config_t cfg = \{/);
  assert.match(c, /\.soundscape = \(soundcalm_soundscape_t\)4/);
  assert.match(c, /\.fadeout_seconds = 900u/);
});
