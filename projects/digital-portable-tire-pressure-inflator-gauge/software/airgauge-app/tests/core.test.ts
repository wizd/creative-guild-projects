import assert from "node:assert/strict";
import test from "node:test";
import {
  applyCalibration,
  calibrateTwoPoint,
  calibrateZeroPoint,
  FACTORY_CALIBRATION,
} from "../src/core/calibration.js";
import { createCustomPreset, FACTORY_PRESETS } from "../src/core/presets.js";
import { runFullSimulation } from "../src/core/simulator.js";
import { formatPressure, fromKpa, toKpa } from "../src/core/units.js";

test("4-unit conversions maintain <0.01% round-trip accuracy", () => {
  const kpa = toKpa(36.0, "PSI");
  assert.ok(Math.abs(kpa - 248.21126) < 0.001);
  assert.ok(Math.abs(fromKpa(kpa, "PSI") - 36.0) < 1e-6);
  assert.ok(Math.abs(fromKpa(kpa, "BAR") - 2.48211) < 1e-4);
  assert.ok(Math.abs(fromKpa(kpa, "kg/cm²") - 2.53105) < 1e-4);
  assert.equal(formatPressure(kpa, "PSI"), "36.0 PSI");
  assert.equal(formatPressure(250, "BAR"), "2.50 BAR");
  assert.equal(formatPressure(250, "kPa"), "250 kPa");
});

test("5 factory presets match exact AirGauge Tire specification", () => {
  assert.equal(FACTORY_PRESETS.length, 5);
  const expectedPsi = [36.0, 38.0, 85.0, 40.0, 8.0];
  FACTORY_PRESETS.forEach((p, idx) => {
    assert.ok(Math.abs(fromKpa(p.targetKpa, "PSI") - expectedPsi[idx]) < 0.01);
  });

  const custom = createCustomPreset({ name: "Family EV", targetValue: 2.9, unit: "BAR" });
  assert.equal(custom.name, "Family EV");
  assert.ok(Math.abs(custom.targetKpa - 290) < 0.01);
});

test("Zero-point and two-point pressure calibration eliminates offset and gain error", () => {
  const zeroed = calibrateZeroPoint(FACTORY_CALIBRATION, 3.5);
  assert.equal(applyCalibration(zeroed, 3.5), 0);

  const twoPt = calibrateTwoPoint(3.5, 338.0, 344.73786);
  assert.ok(Math.abs(applyCalibration(twoPt, 3.5) - 0) < 1e-4);
  assert.ok(Math.abs(applyCalibration(twoPt, 338.0) - 344.73786) < 1e-3);
});

test("Offline inflation simulator achieves auto-shutoff, 3S UVLO cutoff, and 10-min overheat timeout", () => {
  const okRun = runFullSimulation({
    presetName: "Sedan",
    startKpa: toKpa(28.0, "PSI"),
    targetKpa: toKpa(36.0, "PSI"),
    batteryStartV: 12.2,
    pulsationAmpKpa: toKpa(1.8, "PSI"),
    flowRateKpaPerSec: toKpa(1.2, "PSI"),
    calibration: FACTORY_CALIBRATION,
  });
  assert.equal(okRun.outcome, "TARGET_REACHED");
  assert.ok(Math.abs(fromKpa(okRun.finalKpa, "PSI") - 36.0) < 0.8);

  const uvloRun = runFullSimulation({
    presetName: "SUV Low Bat",
    startKpa: toKpa(25.0, "PSI"),
    targetKpa: toKpa(38.0, "PSI"),
    batteryStartV: 9.75,
    pulsationAmpKpa: toKpa(1.5, "PSI"),
    flowRateKpaPerSec: toKpa(0.8, "PSI"),
    calibration: FACTORY_CALIBRATION,
  });
  assert.equal(uvloRun.outcome, "FAULT_UNDERVOLTAGE");

  const timeoutRun = runFullSimulation(
    {
      presetName: "Leaky Hose Timeout",
      startKpa: toKpa(15.0, "PSI"),
      targetKpa: toKpa(85.0, "PSI"),
      batteryStartV: 12.4,
      pulsationAmpKpa: toKpa(1.2, "PSI"),
      flowRateKpaPerSec: toKpa(0.01, "PSI"),
      simulateOverheatTimeout: true,
      calibration: FACTORY_CALIBRATION,
    },
    1.0,
    700
  );
  assert.equal(timeoutRun.outcome, "FAULT_TIMEOUT");
  assert.ok(timeoutRun.durationSec >= 600);
});
