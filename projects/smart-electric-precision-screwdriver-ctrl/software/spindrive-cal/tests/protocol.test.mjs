import assert from "node:assert/strict";
import test from "node:test";

import {
  buildSetLevelCmd,
  buildSetThreshCmd,
  milliampsToTorqueNm,
  parseDeviceLine,
  torqueNmToMilliamps,
  validateThresholds,
  vbatToSocPercent,
} from "../dist/js/protocol.js";
import { OfflineSpinDriveSimulator } from "../dist/js/simulator.js";

test("mA <-> N·m calibration math matches RP2040 firmware constants", () => {
  assert.equal(milliampsToTorqueNm(80), 0);
  assert.ok(Math.abs(milliampsToTorqueNm(272.5) - 0.05) < 0.002);
  assert.ok(Math.abs(milliampsToTorqueNm(657.5) - 0.15) < 0.002);
  assert.ok(Math.abs(milliampsToTorqueNm(1235) - 0.30) < 0.002);
  assert.equal(torqueNmToMilliamps(0.15), 658);
});

test("threshold validation enforces bounds and strict monotonic order", () => {
  assert.equal(validateThresholds(250, 650, 1250), null);
  assert.notEqual(validateThresholds(100, 650, 1250), null);
  assert.notEqual(validateThresholds(250, 650, 1600), null);
  assert.notEqual(validateThresholds(700, 650, 1250), null);
  assert.equal(buildSetThreshCmd(220, 620, 1280), "SET_THRESH 220 620 1280");
  assert.equal(buildSetLevelCmd(2), "SET_LEVEL 2");
  assert.equal(vbatToSocPercent(3200), 0);
  assert.equal(vbatToSocPercent(4200), 100);
});

test("parseDeviceLine parses valid NDJSON frames and ignores noise", () => {
  const pong = parseDeviceLine('{"type":"pong","fw":"1.0.0","model":"SpinDrive-Mini"}\n');
  assert.deepEqual(pong, { type: "pong", fw: "1.0.0", model: "SpinDrive-Mini" });
  assert.equal(parseDeviceLine("not json"), null);
});

test("OfflineSpinDriveSimulator executes stall protection, brake, relief, and hard OC", async () => {
  const sim = new OfflineSpinDriveSimulator();
  const cfg = await sim.sendCommand("SET_THRESH 240 660 1260");
  assert.equal(cfg.type, "config");
  assert.deepEqual(cfg.thresh_ma, [240, 660, 1260]);

  const run1 = sim.simulateDriveCycle("FWD", "phone_m14");
  assert.equal(run1.outcome, "STALL_PROTECTED");
  assert.ok(run1.samples.some((s) => s.state === "SOFT_START"));
  assert.ok(run1.samples.some((s) => s.state === "BRAKING"));
  assert.ok(run1.samples.some((s) => s.state === "RELIEF_PULSE"));
  assert.ok(run1.samples.some((s) => s.state === "STALL_LOCKED"));

  await sim.sendCommand("SET_LEVEL 3");
  const runOc = sim.simulateDriveCycle("FWD", "seized_fault");
  assert.equal(runOc.outcome, "OVERCURRENT_TRIP");
  assert.ok(runOc.samples.some((s) => s.state === "FAULT_OVERCURRENT"));

  const stats = await sim.sendCommand("GET_STATS");
  assert.equal(stats.type, "stats");
  assert.equal(stats.total_screws, 1);
  assert.equal(stats.stalls, 1);
  assert.equal(stats.overcurrents, 1);

  const reset = await sim.sendCommand("RESET_STATS");
  assert.equal(reset.type, "stats");
  assert.equal(reset.total_screws, 0);
});
