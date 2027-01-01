import assert from "node:assert/strict";
import { createServer } from "node:http";
import test from "node:test";
import { loadConfig } from "../src/config.js";
import { signHmacSha256 } from "../src/crypto.js";
import { createAquaGuardApp } from "../src/server.js";

test("Full-stack API + SQLite + 4-level alerts + real HTTP webhook delivery", async () => {
  // Start real local mock webhook receiver
  const received: Array<{ path: string; body: Record<string, unknown> }> = [];
  const mockWebhookServer = createServer((req, res) => {
    const chunks: Buffer[] = [];
    req.on("data", (c: Buffer) => chunks.push(c));
    req.on("end", () => {
      received.push({
        path: req.url || "/",
        body: JSON.parse(Buffer.concat(chunks).toString("utf8")) as Record<string, unknown>,
      });
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ ok: true }));
    });
  });

  await new Promise<void>((resolve) => mockWebhookServer.listen(0, "127.0.0.1", () => resolve()));
  const mockPort = (mockWebhookServer.address() as { port: number }).port;

  const app = createAquaGuardApp(
    loadConfig({
      port: 0,
      host: "127.0.0.1",
      dbPath: ":memory:",
      allowPrivateWebhooks: true,
      seedDemo: true,
      offlineCheckMs: 0,
      requireDeviceSignature: true,
    })
  );

  const { url } = await app.start();

  try {
    // 1. Healthz & seeded overview
    const health = await (await fetch(`${url}/healthz`)).json();
    assert.equal(health.ok, true);
    assert.equal(health.devices, 4);

    // 2. Register Feishu, Telegram, Discord, Email webhooks pointing to local mock server
    for (const [provider, cfg] of [
      ["feishu", {}],
      ["telegram", { chat_id: "998877" }],
      ["discord", {}],
      ["email", { to: "alerts@example.com" }],
    ] as const) {
      const r = await fetch(`${url}/api/v1/webhooks`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: `Test ${provider}`,
          provider,
          url: `http://127.0.0.1:${mockPort}/${provider}`,
          config: cfg,
        }),
      });
      assert.equal(r.status, 201);
    }

    // 3. Register a new probe and test signed telemetry ingest
    const regResp = await fetch(`${url}/api/v1/devices`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        id: "node-garage-01",
        name: "车库热水器探头",
        room_label: "车库热水器 · Garage",
        zone: "garage",
        battery_type: "2xAAA",
        x_pct: 50,
        y_pct: 50,
      }),
    });
    assert.equal(regResp.status, 201);
    const regData = (await regResp.json()) as { device: { id: string; device_secret: string } };
    const secret = regData.device.device_secret;
    assert.ok(secret.length >= 32);

    // Unsigned / wrong signature must be rejected with 401
    const badPayload = JSON.stringify({
      device_id: "node-garage-01",
      leak_detected: true,
      temp_c: 18.0,
      humidity_pct: 80.0,
      battery_mv: 2900,
    });
    const unauth = await fetch(`${url}/api/v1/ingest/telemetry`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-AquaGuard-Signature": "0".repeat(64) },
      body: badPayload,
    });
    assert.equal(unauth.status, 401);

    // Valid signed LEAK + FREEZE + LOW_BATTERY triggers alerts & all 4 webhooks
    const alarmPayload = JSON.stringify({
      device_id: "node-garage-01",
      fw_version: "1.0.0-revB",
      event_type: "leak_alarm",
      wake_reason: "leak_comparator_irq",
      wake_latency_ms: 16,
      leak_detected: true,
      leak_source: "floor",
      temp_c: 1.5,
      humidity_pct: 85.0,
      battery_mv: 2150,
      rssi_dbm: -61,
    });
    const sig = signHmacSha256(secret, alarmPayload);
    const okResp = await fetch(`${url}/api/v1/ingest/telemetry`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-AquaGuard-Signature": sig },
      body: alarmPayload,
    });
    assert.equal(okResp.status, 200);
    const okData = (await okResp.json()) as { ok: boolean; triggered_alerts: number };
    assert.equal(okData.ok, true);
    assert.equal(okData.triggered_alerts, 3); // LEAK + FREEZE + LOW_BATTERY

    // 3 alerts * 4 webhooks = 12 real HTTP webhook deliveries
    assert.equal(received.length, 12);
    assert.ok(received.some((r) => r.path === "/feishu" && r.body.msg_type === "interactive"));
    assert.ok(received.some((r) => r.path === "/telegram" && r.body.chat_id === "998877"));
    assert.ok(received.some((r) => r.path === "/discord" && Array.isArray(r.body.embeds)));
    assert.ok(received.some((r) => r.path === "/email" && r.body.to === "alerts@example.com"));

    // 4. Remote mute sync returned in telemetry reply
    const muteRes = await fetch(`${url}/api/v1/devices/node-garage-01/mute`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ duration_sec: 900 }),
    });
    assert.equal(muteRes.status, 200);

    // 5. Dry + warm (5.0C >= 3.0 + 1.5C hysteresis) + fresh battery resolves all 3 alerts
    const recoverPayload = JSON.stringify({
      device_id: "node-garage-01",
      leak_detected: false,
      leak_source: "none",
      temp_c: 5.0,
      humidity_pct: 52.0,
      battery_mv: 3020,
    });
    const recoverRes = await fetch(`${url}/api/v1/ingest/telemetry`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-AquaGuard-Signature": signHmacSha256(secret, recoverPayload),
      },
      body: recoverPayload,
    });
    const recoverData = (await recoverRes.json()) as { mute_active: boolean; resolved_alerts: number };
    assert.equal(recoverData.mute_active, true);
    assert.equal(recoverData.resolved_alerts, 3);

    // 6. One-click offline drill triggers OFFLINE alert
    const drillOffline = await fetch(`${url}/api/v1/drill`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scenario: "offline" }),
    });
    assert.equal(drillOffline.status, 200);
    const ov = await (await fetch(`${url}/api/v1/overview`)).json();
    assert.equal(ov.summary.offline_count, 1);
  } finally {
    await app.stop();
    await new Promise<void>((resolve) => mockWebhookServer.close(() => resolve()));
  }
});
