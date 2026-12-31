import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { createFirmwareDemoPreset, FACTORY_PRESETS } from "../dist/presets.js";
import { decodeSysEx, encodeSysEx, exportPatchJson, parsePatchJson, SYSEX_DUMP_SIZE } from "../dist/sysex.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "../../..");

test("SysEx round-trip preserves all 4 factory presets (310 bytes, 7-bit safe)", () => {
  for (const factory of FACTORY_PRESETS) {
    const orig = factory();
    const bytes = encodeSysEx(orig);
    assert.equal(bytes.length, SYSEX_DUMP_SIZE);
    assert.equal(bytes[0], 0xf0);
    assert.equal(bytes[bytes.length - 1], 0xf7);
    for (let i = 1; i < bytes.length - 1; i++) {
      assert.equal(bytes[i] & 0x80, 0, `Byte ${i} must be 7-bit safe`);
    }
    const decoded = decodeSysEx(bytes, orig.name);
    assert.ok(Math.abs(decoded.bpm - orig.bpm) < 0.15);
    assert.equal(decoded.swingPct, orig.swingPct);
    assert.deepEqual(decoded.patches, orig.patches);
    assert.deepEqual(decoded.steps, orig.steps);
  }
});

test("SysEx decoder rejects corrupted checksum and invalid headers", () => {
  const bytes = encodeSysEx(createFirmwareDemoPreset());
  const badCsum = new Uint8Array(bytes);
  badCsum[25] ^= 0x01;
  assert.throws(() => decodeSysEx(badCsum), /checksum/i);

  const badHdr = new Uint8Array(bytes);
  badHdr[2] = 0x00;
  assert.throws(() => decodeSysEx(badHdr), /header/i);
});

test("Cross-language byte-for-byte parity with C11 firmware reference_demo.syx", () => {
  const refPath = path.join(REPO_ROOT, "firmware/host_test/reference_demo.syx");
  assert.ok(fs.existsSync(refPath), `Missing C reference SysEx at ${refPath}`);
  const cBytes = new Uint8Array(fs.readFileSync(refPath));
  const tsBytes = encodeSysEx(createFirmwareDemoPreset());
  assert.equal(tsBytes.length, cBytes.length);
  for (let i = 0; i < cBytes.length; i++) {
    assert.equal(
      tsBytes[i],
      cBytes[i],
      `Byte mismatch vs C firmware at offset ${i}: TS=0x${tsBytes[i].toString(16)} C=0x${cBytes[i].toString(16)}`
    );
  }
});

test("JSON export/import round-trip", () => {
  const orig = createFirmwareDemoPreset();
  const json = exportPatchJson(orig);
  const parsed = parsePatchJson(json);
  assert.deepEqual(parsed, orig);
});
