import assert from "node:assert/strict";
import test from "node:test";
import {
  computeBiquadCoeffs,
  computeRecommendedPreampDb,
  evalBiquadAt,
  evaluateCompositeCurve,
} from "../dist/src/dsp/biquad.js";
import { parseAutoEqText, serializeAutoEqText } from "../dist/src/dsp/autoeq.js";
import { HEADPHONE_PRESETS } from "../dist/src/dsp/presets.js";
import {
  crc16Ccitt,
  decodeFrame,
  encodeFrame,
  encodeSetBandFrame,
  encodeSetCrossfeedFrame,
} from "../dist/src/hardware/protocol.js";

test("RBJ peaking filter hits exact center gain at 1 kHz across 48k/192k/384kHz", () => {
  for (const fs of [48000, 192000, 384000]) {
    const coeffs = computeBiquadCoeffs(
      { id: 1, enabled: true, type: "PK", freqHz: 1000, gainDb: 6.0, q: 1.414 },
      fs
    );
    const atCenter = evalBiquadAt(coeffs, 1000, fs);
    const atDc = evalBiquadAt(coeffs, 20, fs);
    assert.ok(Math.abs(atCenter.magDb - 6.0) < 0.01, `Center gain mismatch at fs=${fs}: ${atCenter.magDb}`);
    assert.ok(Math.abs(atDc.magDb) < 0.05, `DC gain should stay near 0 dB: ${atDc.magDb}`);
  }
});

test("Composite curve for Harman 2018 preset stays below 0 dB peak after recommended preamp", () => {
  const harman = HEADPHONE_PRESETS[0];
  const rec = computeRecommendedPreampDb(harman.bands, 192000);
  assert.ok(rec <= -5.0 && rec >= -7.0, `Unexpected recommended preamp: ${rec}`);
  const curve = evaluateCompositeCurve(harman.bands, rec, 192000, 240);
  const maxMag = Math.max(...curve.map((p) => p.magDb));
  assert.ok(maxMag <= 0.15, `Curve peak exceeded headroom: ${maxMag}`);
});

test("AutoEQ text serializer and parser perform lossless 10-band round-trip", () => {
  const vocal = HEADPHONE_PRESETS.find((p) => p.id === "vocal-presence");
  assert.ok(vocal);
  const txt = serializeAutoEqText(vocal.preampDb, vocal.bands, vocal.name);
  assert.match(txt, /Preamp:\s*-4\.9 dB/);
  assert.match(txt, /Filter 5:\s*ON PK Fc 2600 Hz Gain 4\.2 dB Q 1\.25/);

  const parsed = parseAutoEqText(txt);
  assert.equal(parsed.warnings.length, 0);
  assert.ok(Math.abs(parsed.preampDb - vocal.preampDb) < 0.01);
  assert.equal(parsed.bands.length, 10);
  assert.equal(parsed.bands[4].freqHz, 2600);
  assert.ok(Math.abs(parsed.bands[4].gainDb - 4.2) < 0.01);
  assert.ok(Math.abs(parsed.bands[4].q - 1.25) < 0.01);
});

test("Binary CRC-16/CCITT-FALSE protocol matches C++ firmware framing and rejects bit-flips", () => {
  // Known standard CRC-16/CCITT-FALSE test vector: "123456789" -> 0x29B1
  const vec = new TextEncoder().encode("123456789");
  assert.equal(crc16Ccitt(vec), 0x29b1);

  const frame = encodeSetBandFrame(2, {
    id: 3,
    enabled: true,
    type: "PK",
    freqHz: 1000,
    gainDb: 4.5,
    q: 1.5,
  });
  const decoded = decodeFrame(frame);
  assert.ok(decoded !== null);
  assert.equal(decoded.cmd, 0x02);
  assert.equal(decoded.payload.length, 9);

  // Flip a bit -> must fail CRC check
  const bad = new Uint8Array(frame);
  bad[6] ^= 0x04;
  assert.equal(decodeFrame(bad), null);

  const cf = encodeSetCrossfeedFrame(2);
  const cfDec = decodeFrame(cf);
  assert.ok(cfDec !== null && cfDec.cmd === 0x04 && cfDec.payload[0] === 2);

  const st = encodeFrame(0x01);
  const stDec = decodeFrame(st);
  assert.ok(stDec !== null && stDec.cmd === 0x01 && stDec.payload.length === 0);
});
