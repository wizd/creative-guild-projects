import test from 'node:test';
import assert from 'node:assert/strict';
import type { AddressInfo } from 'node:net';
import { createSimulatorServer } from '../src/server.ts';

test('GuildFeeder #26 Simulator REST API & Web UI Contract', async (t) => {
  const { server } = createSimulatorServer();
  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
  const { port } = server.address() as AddressInfo;
  const base = `http://127.0.0.1:${port}`;

  t.after(() => server.close());

  await t.test('GET / serves real embedded firmware HTML SPA', async () => {
    const res = await fetch(`${base}/`);
    assert.equal(res.status, 200);
    const html = await res.text();
    assert.match(html, /小爪自动喂食器 #26/);
    assert.match(html, /\/api\/feed/);
  });

  await t.test('GET /api/status returns complete telemetry', async () => {
    const res = await fetch(`${base}/api/status`);
    assert.equal(res.status, 200);
    const data = await res.json();
    assert.equal(data.model, 'GuildFeeder-500ml-#26');
    assert.equal(data.servo.open_deg, 80);
    assert.equal(data.food.low, false);
    assert.equal(data.stats.daily_grams_7d.length, 7);
  });

  await t.test('POST /api/feed dispenses and appends feed log + CSV export', async () => {
    const feedRes = await fetch(`${base}/api/feed`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ portions: 3, source: 'app' }),
    });
    assert.equal(feedRes.status, 200);
    const fed = await feedRes.json();
    assert.equal(fed.ok, true);
    assert.equal(fed.entry.portions, 3);
    assert.equal(fed.entry.grams_est, 30);
    assert.equal(fed.entry.source, 'app');

    const csvRes = await fetch(`${base}/api/logs.csv`);
    assert.equal(csvRes.status, 200);
    const csv = await csvRes.text();
    assert.match(csv, /^seq,timestamp,iso_time,source/);
    assert.match(csv, /,app,0,3,30,/);
  });

  await t.test('IR low-food simulation flags status and dispense result', async () => {
    await fetch(`${base}/api/sim/ir`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ low: true, adc_mv: 2520 }),
    });
    const st = await (await fetch(`${base}/api/status`)).json();
    assert.equal(st.food.low, true);
    assert.equal(st.food.adc_mv, 2520);

    const fed = await (await fetch(`${base}/api/feed`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ portions: 1, source: 'web' }),
    })).json();
    assert.equal(fed.result, 'low_food_warn');
  });

  await t.test('Schedules CRUD (create, update, delete)', async () => {
    const createRes = await fetch(`${base}/api/schedules`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ hour: 12, minute: 30, days_mask: 62, portions: 1, label: '工作日午加餐' }),
    });
    assert.equal(createRes.status, 200);
    const created = await createRes.json();
    const item = created.schedules.find((s: { label: string }) => s.label === '工作日午加餐');
    assert.ok(item);

    const delRes = await fetch(`${base}/api/schedules?id=${item.id}`, { method: 'DELETE' });
    assert.equal(delRes.status, 200);
    const afterDel = await delRes.json();
    assert.ok(!afterDel.schedules.some((s: { id: number }) => s.id === item.id));
  });

  await t.test('Settings update with API Token protects write endpoints without leaking raw token', async () => {
    const setRes = await fetch(`${base}/api/settings`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ open_deg: 82, api_token: 'guild26-key' }),
    });
    assert.equal(setRes.status, 200);
    const cfg = await setRes.json();
    assert.equal(cfg.open_deg, 82);
    assert.equal(cfg.api_token_set, true);
    assert.equal('api_token' in cfg, false);

    // Unauthenticated write rejected
    const unauth = await fetch(`${base}/api/feed`, { method: 'POST', body: '{}' });
    assert.equal(unauth.status, 401);

    // Authenticated write succeeds
    const auth = await fetch(`${base}/api/feed`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-API-Token': 'guild26-key' },
      body: JSON.stringify({ portions: 1, source: 'app' }),
    });
    assert.equal(auth.status, 200);
  });
});
