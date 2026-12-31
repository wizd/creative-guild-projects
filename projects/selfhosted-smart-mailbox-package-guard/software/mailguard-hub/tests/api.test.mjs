import test from 'node:test';
import assert from 'node:assert/strict';
import { MailGuardStore, batteryMvToPct } from '../dist/db.js';
import { buildProviderPayload, validateWebhookUrl } from '../dist/notifications.js';
import { createMailGuardApp } from '../dist/app.js';

test('batteryMvToPct matches 2x AA alkaline discharge curve', () => {
  assert.equal(batteryMvToPct(3200), 100);
  assert.equal(batteryMvToPct(2800), 75);
  assert.equal(batteryMvToPct(2500), 35);
  assert.equal(batteryMvToPct(2300), 10);
  assert.equal(batteryMvToPct(1950), 0);
});

test('SSRF guard blocks private hosts by default and allows when opted in', () => {
  assert.equal(validateWebhookUrl('http://127.0.0.1:8787/hook', false).ok, false);
  assert.equal(validateWebhookUrl('http://192.168.1.10/hook', false).ok, false);
  assert.equal(validateWebhookUrl('http://127.0.0.1:8787/hook', true).ok, true);
  assert.equal(validateWebhookUrl('https://open.feishu.cn/open-apis/bot/v2/hook/demo', false).ok, true);
  assert.equal(validateWebhookUrl('file:///etc/passwd', true).ok, false);
});

test('All 4 notification providers format valid provider-native JSON envelopes', () => {
  const store = new MailGuardStore(':memory:', true);
  const mb = store.listMailboxes()[0];
  const ev = store.listEvents({ limit: 1 })[0];

  const wh = buildProviderPayload('webhook', 'https://hooks.example.com/mg', '', 'my-hmac-secret', { mailbox: mb, event: ev });
  assert.equal(wh.body.schema, 'mailguard.event.v1');
  assert.ok(wh.headers['X-MailGuard-Signature']?.startsWith('sha256='));

  const tg = buildProviderPayload('telegram', 'https://api.telegram.org/botX/sendMessage', '-1001234', '', { mailbox: mb, event: ev });
  assert.equal(tg.body.chat_id, '-1001234');
  assert.equal(tg.body.parse_mode, 'HTML');

  const fsPayload = buildProviderPayload('feishu', 'https://open.feishu.cn/hook/x', '', 'feishu-secret', { mailbox: mb, event: ev });
  assert.equal(fsPayload.body.msg_type, 'interactive');
  assert.ok(typeof fsPayload.body.sign === 'string' && fsPayload.body.sign.length > 10);

  const dc = buildProviderPayload('discord', 'https://discord.com/api/webhooks/1/2', '', '', { mailbox: mb, event: ev });
  assert.ok(Array.isArray(dc.body.embeds) && dc.body.embeds.length === 1);
  store.close();
});

test('Full HTTP API lifecycle: CRUD, hardware ingest, dock sync, low-battery & live push dispatch', async () => {
  const store = new MailGuardStore(':memory:', true);
  const app = createMailGuardApp({ store, allowLocalWebhooks: true });
  await new Promise((resolve) => app.server.listen(0, '127.0.0.1', resolve));
  const { port } = app.server.address();
  const base = `http://127.0.0.1:${port}`;

  try {
    // 1. Health & initial seeded dashboard
    const health = await fetch(`${base}/health`).then((r) => r.json());
    assert.equal(health.ok, true);

    const dash0 = await fetch(`${base}/api/v1/dashboard`).then((r) => r.json());
    assert.equal(dash0.mailboxes.length, 3);
    assert.equal(dash0.summary.low_battery_alerts, 1);

    // 2. Create a new mailbox
    const created = await fetch(`${base}/api/v1/mailboxes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: 'Garden Parcel Vault',
        location: 'West Gate',
        device_id: 'mg-garden-99',
        empty_distance_mm: 240,
      }),
    }).then((r) => r.json());
    assert.equal(created.mailbox.device_id, 'mg-garden-99');

    // 3. Configure a live webhook channel pointing at our local echo sink with secret masking check
    const chRes = await fetch(`${base}/api/v1/channels`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: 'Local Sink Feishu Format',
        provider: 'feishu',
        target_url: `${base}/api/v1/test-sink`,
        secret_token: 'super-secret-signing-token',
      }),
    }).then((r) => r.json());
    assert.equal(chRes.channel.has_secret, true);
    assert.equal('secret_token' in chRes.channel, false);

    // 4. Hardware ingest matching firmware/common/src/mailguard_protocol.c JSON format
    const ingestRes = await fetch(`${base}/api/v1/events/ingest`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        device_id: 'mg-garden-99',
        event_type: 'DELIVERY',
        seq: 7,
        distance_mm: 68,
        baseline_mm: 240,
        reed_open: true,
        parcel_present: true,
        battery_mv: 2310,
        battery_pct: 11,
        rssi: -61,
        source: 'espnow-bridge',
      }),
    });
    assert.equal(ingestRes.status, 201);
    const ing = await ingestRes.json();
    assert.equal(ing.mailbox.flag_state, 'RAISED');
    assert.equal(ing.mailbox.parcel_count, 1);
    assert.equal(ing.lowBatteryTriggered, true);

    // Verify local sink actually received the live HTTP POST notification!
    assert.ok(app.sinkReceipts.length >= 1);
    const feishuReceipt = app.sinkReceipts.find((r) => r.body && r.body.msg_type === 'interactive');
    assert.ok(feishuReceipt, 'Expected Feishu interactive card delivered to local sink');

    // 5. Indoor dock sync & button reset ack
    const dockBefore = await fetch(`${base}/api/v1/dock/state`).then((r) => r.json());
    assert.equal(dockBefore.flag_state, 'RAISED');
    assert.equal(dockBefore.target_angle_deg, 0);

    const ackRes = await fetch(`${base}/api/v1/dock/ack`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dock_id: 'mg-desk-dock-01' }),
    }).then((r) => r.json());
    assert.equal(ackRes.ok, true);
    assert.ok(ackRes.cleared_mailbox_ids.length >= 2);

    const dockAfter = await fetch(`${base}/api/v1/dock/state`).then((r) => r.json());
    assert.equal(dockAfter.flag_state, 'LOWERED');
    assert.equal(dockAfter.target_angle_deg, -90);

    // 6. Test provider dry-run preview for Telegram & Discord
    for (const provider of ['webhook', 'telegram', 'feishu', 'discord']) {
      const prev = await fetch(`${base}/api/v1/channels/preview`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider, dry_run: true, event_type: 'DELIVERY', chat_id: '-100999' }),
      }).then((r) => r.json());
      assert.equal(prev.status, 'DRY_RUN');
      assert.ok(prev.payload && typeof prev.payload === 'object');
    }
  } finally {
    await app.close();
    store.close();
  }
});
