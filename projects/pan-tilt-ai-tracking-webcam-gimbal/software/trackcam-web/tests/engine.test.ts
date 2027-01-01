import test from "node:test";
import assert from "node:assert/strict";
import { GimbalEngine, MECHANICAL_LIMITS } from "../src/core/gimbalEngine";

test("TS engine enforces Phase 1 soft/hard mechanical limits under extreme PID error", () => {
  const engine = new GimbalEngine();
  for (let i = 0; i < 1200; i++) {
    engine.setTrackingError(1.2, 1.2, 0.99);
    const t = engine.tick();
    assert.ok(t.pan <= MECHANICAL_LIMITS.panSoftMax + 0.01);
    assert.ok(t.tilt <= MECHANICAL_LIMITS.tiltSoftMax + 0.01);
  }
  for (let i = 0; i < 1200; i++) {
    engine.setTrackingError(-1.2, -1.2, 0.99);
    const t = engine.tick();
    assert.ok(t.pan >= MECHANICAL_LIMITS.panSoftMin - 0.01);
    assert.ok(t.tilt >= MECHANICAL_LIMITS.tiltTrackMin - 0.01);
  }
});

test("Presets (Whiteboard / Desk / Face) converge cleanly via S-curve", () => {
  const engine = new GimbalEngine();
  engine.recallPreset(2); // Whiteboard (+45, +12)
  for (let i = 0; i < 600; i++) engine.tick();
  const wb = engine.getTelemetry();
  assert.ok(Math.abs(wb.pan - 45) < 0.25, `Expected pan ~45, got ${wb.pan}`);
  assert.ok(Math.abs(wb.tilt - 12) < 0.25, `Expected tilt ~12, got ${wb.tilt}`);

  engine.recallPreset(3); // Desk (0, -28)
  for (let i = 0; i < 600; i++) engine.tick();
  const dk = engine.getTelemetry();
  assert.ok(Math.abs(dk.pan) < 0.25);
  assert.ok(Math.abs(dk.tilt - -28) < 0.25);
});

test("Double-click hardware button enters Privacy (-90 deg) and isolates Tilt driver", () => {
  const engine = new GimbalEngine();
  assert.equal(engine.pressHardwareButton(1000), "single_click_preset");
  assert.equal(engine.pressHardwareButton(1200), "double_click_privacy");

  for (let i = 0; i < 800; i++) engine.tick();
  const p = engine.getTelemetry();
  assert.equal(p.state, "PRIVACY_PARKED");
  assert.ok(Math.abs(p.tilt - -90) < 0.25);
  assert.equal(p.tiltEnabled, false);

  // Wake via PRIVACY 0 command
  assert.equal(engine.executeCommand("PRIVACY 0"), "OK PRIVACY 0");
  for (let i = 0; i < 800; i++) engine.tick();
  const w = engine.getTelemetry();
  assert.equal(w.tiltEnabled, true);
  assert.ok(Math.abs(w.tilt) < 0.25);
});
