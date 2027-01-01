import test from "node:test";
import assert from "node:assert/strict";
import {
  QN8027_PAC_MAX_SAFE,
  calcKt0803lRegs,
  calcQn8027Regs,
  clampAndSnapFreqKhz,
  classifyBatteryVoltage,
  generateSpectrum,
  isValidFreqKhz,
  sanitizeRdsPs,
  suggestClearChannels,
} from "../dist/lib/fmlinkProtocol.js";

test("FM frequency bounds & snapping match firmware", () => {
  assert.equal(isValidFreqKhz(87500), true);
  assert.equal(isValidFreqKhz(108000), true);
  assert.equal(isValidFreqKhz(87400), false);
  assert.equal(isValidFreqKhz(88150), false);
  assert.equal(clampAndSnapFreqKhz(76000), 87500);
  assert.equal(clampAndSnapFreqKhz(112000), 108000);
  assert.equal(clampAndSnapFreqKhz(88149), 88100);
  assert.equal(clampAndSnapFreqKhz(88150), 88200);
});

test("QN8027 & KT0803L registers are bit-exact with C firmware", () => {
  const q875 = calcQn8027Regs(87500, 0x20, true, 50);
  assert.equal(q875.ch, 230);
  assert.equal(q875.regSystem00, 0x20);
  assert.equal(q875.regCh101, 0xe6);
  assert.equal(q875.regPac04, 0x20);

  const q108 = calcQn8027Regs(108000, 0x7f, false, 75);
  assert.equal(q108.ch, 640);
  assert.equal(q108.regSystem00, 0x32);
  assert.equal(q108.regCh101, 0x80);
  assert.equal(q108.regPac04, QN8027_PAC_MAX_SAFE);

  const kt = calcKt0803lRegs(97900, 2, 7, true, 50);
  assert.equal(kt.chsel, 1958);
  assert.equal(kt.reg00, 0xd3);
  assert.equal(kt.reg04, 0x02);
});

test("12V & 24V battery health classification boundaries", () => {
  assert.equal(classifyBatteryVoltage(11.1).state, "CRITICAL_LOW");
  assert.equal(classifyBatteryVoltage(11.7).state, "LOW_ALARM");
  assert.equal(classifyBatteryVoltage(11.7).alarm, true);
  assert.equal(classifyBatteryVoltage(11.8).state, "NORMAL_STATIC");
  assert.equal(classifyBatteryVoltage(11.8).alarm, false);
  assert.equal(classifyBatteryVoltage(14.2).state, "CHARGING_OK");
  assert.equal(classifyBatteryVoltage(14.8).state, "CHARGING_OK");
  assert.equal(classifyBatteryVoltage(14.9).state, "OVERVOLT_ALARM");
  assert.equal(classifyBatteryVoltage(14.9).alarm, true);
  assert.equal(classifyBatteryVoltage(27.6).system, 24);
  assert.equal(classifyBatteryVoltage(27.6).state, "CHARGING_OK");
});

test("Spectrum scanner suggests 3 well-spaced quiet channels", () => {
  const bins = generateSpectrum("metro");
  const rec = suggestClearChannels(bins, 3);
  assert.equal(rec.length, 3);
  assert.ok(rec[1] - rec[0] >= 1600);
  assert.ok(rec[2] - rec[1] >= 1600);
  for (const f of rec) {
    const b = bins.find((x) => x.freqKhz === f);
    assert.ok(b && b.noiseDb < 20, `Expected quiet channel at ${f}, got ${b?.noiseDb}`);
  }
});

test("RDS PS sanitization enforces 8 printable ASCII chars", () => {
  assert.equal(sanitizeRdsPs("FM\nCAR"), "FM CAR  ");
  assert.equal(sanitizeRdsPs("1234567890"), "12345678");
});
