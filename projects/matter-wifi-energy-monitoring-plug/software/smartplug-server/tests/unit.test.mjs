import test from "node:test";
import assert from "node:assert/strict";

import { cronMatchesDate, validateCronExpression } from "../dist/cron.js";
import { SmartPlugDB } from "../dist/db.js";
import { buildHaDiscoveryPayloads } from "../dist/ha_discovery.js";
import { StripEngine } from "../dist/simulator.js";
import { classifyHourTier, computeEnergyCost, defaultTariffConfig } from "../dist/tariff.js";

test("cron parser validates and matches weekday/step/range expressions", () => {
  assert.equal(validateCronExpression("30 8 * * 1-5").valid, true);
  assert.equal(validateCronExpression("*/15 9-17 * * *").valid, true);
  assert.equal(validateCronExpression("61 8 * * *").valid, false);
  assert.equal(validateCronExpression("0 8 * *").valid, false);

  const thuMorning = new Date(2026, 11, 31, 8, 30, 0); // Thursday
  const sunMorning = new Date(2027, 0, 3, 8, 30, 0);   // Sunday
  assert.equal(cronMatchesDate("30 8 * * 1-5", thuMorning), true);
  assert.equal(cronMatchesDate("30 8 * * 1-5", sunMorning), false);
  assert.equal(cronMatchesDate("*/15 8 * * *", thuMorning), true);
});

test("TOU tariff classifies peak/shoulder/valley hours and calculates cost", () => {
  const tariff = defaultTariffConfig();
  assert.equal(classifyHourTier(10, tariff), "peak");
  assert.equal(classifyHourTier(14, tariff), "shoulder");
  assert.equal(classifyHourTier(2, tariff), "valley");

  assert.equal(computeEnergyCost(2.0, 10, tariff), 1.72);
  assert.equal(computeEnergyCost(2.0, 2, tariff), 0.68);
  assert.equal(computeEnergyCost(2.0, 14, { ...tariff, mode: "flat", flat_rate: 0.55 }), 1.1);
});

test("standby auto-cutoff shuts down idling DC 04 channel after threshold duration", () => {
  const db = new SmartPlugDB(":memory:");
  try {
    // Configure short 3s standby cutoff on Ch4 for deterministic verification
    db.updateChannelConfig(4, { standby_enabled: true, standby_threshold_w: 0.5, standby_duration_sec: 3 });
    const engine = new StripEngine(db);

    engine.step(1.0);
    assert.equal(db.getChannel(4).is_on, true);
    engine.step(1.0);
    assert.equal(db.getChannel(4).is_on, true);
    const snap = engine.step(1.0);
    assert.equal(db.getChannel(4).is_on, false);
    assert.equal(db.getChannel(4).fault_state, "STANDBY_CUTOFF");
    assert.ok(snap.new_events.some((e) => e.title.includes("Standby Auto-Cutoff")));
  } finally {
    db.close();
  }
});

test("HA MQTT auto-discovery generates 21 valid retain payloads", () => {
  const db = new SmartPlugDB(":memory:");
  try {
    const entries = buildHaDiscoveryPayloads("smartplug-04", "smartplug", "homeassistant", db.getChannels());
    assert.equal(entries.length, 21);
    assert.equal(entries[0].topic, "homeassistant/switch/smartplug-04_ch1/config");
    assert.equal(entries[0].retain, true);
    assert.equal(entries.at(-1).topic, "homeassistant/sensor/smartplug-04_total_power/config");
  } finally {
    db.close();
  }
});
