import assert from "node:assert/strict";
import test from "node:test";

import {
  FAULT_BITS,
  PRESETS,
  clampCurrentA,
  clampVoltageV,
  decodeFaultFlags,
  formatOutputCommand,
  formatPresetCommand,
  formatSetCommand,
  parseTelemetryLine,
  samplesToCsv,
} from "../../src/protocol.ts";
import { MiniPsuSimulator } from "../../src/simulator.ts";

test("protocol parses ESP32-C3 50Hz JSON telemetry frame accurately", () => {
  const line =
    '{"t":12400,"vs":12000,"vo":11995,"is":3000,"io":1500,"p":17993,"mah":42.50,"wh":0.5100,"vin":20020,"tc":41.2,"mode":"CV","fault":0,"out":1,"preset":3}\n';
  const parsed = parseTelemetryLine(line);
  if (!parsed) {
    assert.fail("Expected valid parsed telemetry sample");
  }
  assert.equal(parsed.timestampMs, 12400);
  assert.equal(parsed.vSetV, 12.0);
  assert.equal(parsed.vOutV, 11.995);
  assert.equal(parsed.iSetA, 3.0);
  assert.equal(parsed.iOutA, 1.5);
  assert.equal(parsed.pOutW, 17.993);
  assert.equal(parsed.tempC, 41.2);
  assert.equal(parsed.mode, "CV");
  assert.equal(parsed.outputOn, true);
  assert.equal(parsed.preset, 3);
});

test("protocol rejects malformed JSON and formats clamped commands", () => {
  assert.equal(parseTelemetryLine("not json"), null);
  assert.equal(parseTelemetryLine('{"foo":1}'), null);

  assert.equal(clampVoltageV(0.5), 1.2);
  assert.equal(clampVoltageV(28.0), 20.0);
  assert.equal(clampCurrentA(0.01), 0.05);
  assert.equal(clampCurrentA(5.0), 3.0);

  assert.equal(formatSetCommand(12.0, 2.5), "SET V=12000 I=2500\n");
  assert.equal(formatPresetCommand(4), "PRESET 4\n");
  assert.equal(formatOutputCommand(true), "OUT ON\n");
  assert.equal(formatOutputCommand(false), "OUT OFF\n");
  assert.deepEqual(decodeFaultFlags(FAULT_BITS.OVP | FAULT_BITS.ESTOP), ["OVP", "E-STOP"]);
  assert.equal(PRESETS.length, 5);
});

test("simulator enforces CV/CC foldback, fault latch, clear, and CSV export", () => {
  const sim = new MiniPsuSimulator();
  sim.applyPreset(1); // 5.0V / 2.0A
  sim.setProfile("resistive"); // 6 Ohm -> ~0.83A -> CV
  const cvSample = sim.step(20);
  assert.equal(cvSample.mode, "CV");
  assert.ok(Math.abs(cvSample.vOutV - 5.0) < 0.05);

  sim.setProfile("cc-foldback"); // 2.2 Ohm -> 5/2.2 = 2.27A > 2.0A -> CC
  const ccSample = sim.step(20);
  assert.equal(ccSample.mode, "CC");
  assert.ok(Math.abs(ccSample.iOutA - 2.0) < 0.05);

  sim.injectFault("ovp");
  const faultSample = sim.step(20);
  assert.equal(faultSample.mode, "FAULT");
  assert.equal(faultSample.outputOn, false);
  assert.equal(faultSample.faultMask & FAULT_BITS.OVP, FAULT_BITS.OVP);
  assert.equal(sim.setOutput(true), false);

  sim.clearFault();
  const offSample = sim.step(20);
  assert.equal(offSample.mode, "OFF");
  assert.equal(offSample.faultMask, 0);

  const csv = samplesToCsv([cvSample, ccSample, faultSample]);
  const lines = csv.trim().split("\n");
  assert.equal(lines.length, 4);
  assert.ok(lines[0].startsWith("timestamp_ms,v_set_v,v_out_v"));
});
