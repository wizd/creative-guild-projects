import test from "node:test";
import assert from "node:assert/strict";

import { createAppServer } from "../dist/server.js";

test("full REST API integration: channels, reports, tariff, schedules, alert rules & HA discovery", async () => {
  const app = createAppServer({ dbPath: ":memory:", simIntervalMs: 0 });
  await new Promise((resolve) => app.server.listen(0, "127.0.0.1", resolve));
  const addr = app.server.address();
  const base = `http://127.0.0.1:${addr.port}`;

  try {
    // 1. Health & overview
    const health = await fetch(`${base}/health`).then((r) => r.json());
    assert.equal(health.ok, true);
    assert.equal(health.channels, 4);

    const ov = await fetch(`${base}/api/overview`).then((r) => r.json());
    assert.equal(ov.channels.length, 4);
    assert.ok(ov.total_power_w > 30);

    // 2. Toggle channel 2 OFF then ON
    const offRes = await fetch(`${base}/api/channels/2/toggle`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_on: false }),
    }).then((r) => r.json());
    assert.equal(offRes.channel.is_on, false);
    assert.equal(offRes.channel.power_w, 0);

    // 3. Reports: day / week / month
    const dayRep = await fetch(`${base}/api/reports?range=day`).then((r) => r.json());
    const weekRep = await fetch(`${base}/api/reports?range=week`).then((r) => r.json());
    const monthRep = await fetch(`${base}/api/reports?range=month`).then((r) => r.json());
    assert.equal(dayRep.buckets.length, 24);
    assert.equal(weekRep.buckets.length, 7);
    assert.equal(monthRep.buckets.length, 30);
    assert.ok(monthRep.total_kwh > weekRep.total_kwh);

    // 4. Update TOU Tariff & verify cost recalculation
    const prevCost = weekRep.total_cost;
    await fetch(`${base}/api/tariff`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode: "flat", flat_rate: 1.0 }),
    });
    const flatWeek = await fetch(`${base}/api/reports?range=week`).then((r) => r.json());
    assert.ok(Math.abs(flatWeek.total_cost - flatWeek.total_kwh) < 0.01);
    assert.notEqual(flatWeek.total_cost, prevCost);

    // 5. Cron Schedule CRUD + manual execution
    const badSched = await fetch(`${base}/api/schedules`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ channel_id: 1, name: "Bad", cron_expr: "invalid cron", action: "OFF" }),
    });
    assert.equal(badSched.status, 400);

    const createdSched = await fetch(`${base}/api/schedules`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ channel_id: 2, name: "Morning On", cron_expr: "0 9 * * *", action: "ON" }),
    }).then((r) => r.json());
    assert.ok(createdSched.schedule.id > 0);

    const runRes = await fetch(`${base}/api/schedules/${createdSched.schedule.id}/run`, {
      method: "POST",
    }).then((r) => r.json());
    assert.equal(runRes.ok, true);
    assert.equal(runRes.channels.find((c) => c.id === 2).is_on, true);

    // 6. Alert rule creation & telemetry trigger with auto-cutoff
    const ruleRes = await fetch(`${base}/api/alerts/rules`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        channel_id: 1,
        name: "Test High Power Cut",
        metric: "power_w",
        operator: "gt",
        threshold_value: 40,
        auto_cutoff: true,
      }),
    }).then((r) => r.json());
    assert.ok(ruleRes.rule.id > 0);

    const teleRes = await fetch(`${base}/api/channels/1/telemetry`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ voltage_v: 20.0, current_a: 2.5, power_w: 50.0, energy_delta_wh: 0.5 }),
    }).then((r) => r.json());
    assert.equal(teleRes.channel.is_on, false);
    assert.ok(teleRes.triggered_events.length >= 1);

    // 7. Home Assistant Discovery endpoint
    const ha = await fetch(`${base}/api/integrations/ha-discovery`).then((r) => r.json());
    assert.equal(ha.entities.length, 21);
  } finally {
    await app.close();
  }
});
