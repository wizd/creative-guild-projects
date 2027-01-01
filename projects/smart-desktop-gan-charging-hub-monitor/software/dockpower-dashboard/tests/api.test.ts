import assert from 'node:assert/strict';
import http from 'node:http';
import { after, before, describe, it } from 'node:test';
import { createApp, type DockPowerApp } from '../src/server.js';

async function reqJson(base: string, pathname: string, init?: RequestInit): Promise<{ status: number; data: Record<string, unknown> }> {
  const res = await fetch(`${base}${pathname}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  });
  const data = (await res.json()) as Record<string, unknown>;
  return { status: res.status, data };
}

describe('DockPower 140 Dashboard API & SQLite Integration', () => {
  let app: DockPowerApp;
  let baseUrl = '';
  let hookServer: http.Server;
  let hookUrl = '';
  const receivedWebhooks: Record<string, unknown>[] = [];

  before(async () => {
    hookServer = http.createServer((req, res) => {
      const chunks: Buffer[] = [];
      req.on('data', (c: Buffer) => chunks.push(c));
      req.on('end', () => {
        receivedWebhooks.push(JSON.parse(Buffer.concat(chunks).toString('utf8')));
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end('{"received":true}');
      });
    });
    await new Promise<void>((resolve) => hookServer.listen(0, '127.0.0.1', () => resolve()));
    const hookAddr = hookServer.address();
    if (!hookAddr || typeof hookAddr === 'string') throw new Error('Failed to bind mock webhook server');
    hookUrl = `http://127.0.0.1:${hookAddr.port}/hook`;

    app = createApp({
      dbPath: ':memory:',
      tickMs: 0,
      allowLocalWebhooks: true,
      simAutoStart: true,
    });
    await new Promise<void>((resolve) => app.server.listen(0, '127.0.0.1', () => resolve()));
    const addr = app.server.address();
    if (!addr || typeof addr === 'string') throw new Error('Failed to bind app server');
    baseUrl = `http://127.0.0.1:${addr.port}`;
  });

  after(async () => {
    await app.close();
    await new Promise<void>((resolve) => hookServer.close(() => resolve()));
  });

  it('returns healthy status and initial 4-port telemetry state', async () => {
    const health = await reqJson(baseUrl, '/api/health');
    assert.equal(health.status, 200);
    assert.equal(health.data.ok, true);

    const state = await reqJson(baseUrl, '/api/state');
    assert.equal(state.status, 200);
    const latest = state.data.latest as { totalPowerW: number; ports: unknown[] };
    assert.equal(latest.ports.length, 4);
    assert.ok(latest.totalPowerW > 50, `Expected >50W in default 4-dev office preset, got ${latest.totalPowerW}`);
  });

  it('switches allocation modes including night_quiet 65W ceiling', async () => {
    const r = await reqJson(baseUrl, '/api/config', {
      method: 'PATCH',
      body: JSON.stringify({ mode: 'night_quiet' }),
    });
    assert.equal(r.status, 200);
    const latest = r.data.latest as { effectiveBudgetW: number; totalPowerW: number; fanPwmPct: number };
    assert.equal(latest.effectiveBudgetW, 65);
    assert.ok(latest.totalPowerW <= 65.1);
    assert.ok(latest.fanPwmPct <= 35.1);

    // Restore ai_dynamic
    await reqJson(baseUrl, '/api/config', {
      method: 'PATCH',
      body: JSON.stringify({ mode: 'ai_dynamic' }),
    });
  });

  it('persists per-port max power limit and disable switch in SQLite', async () => {
    const r1 = await reqJson(baseUrl, '/api/ports/C1', {
      method: 'PATCH',
      body: JSON.stringify({ maxPowerW: 45, batteryProtectCutoff: true }),
    });
    assert.equal(r1.status, 200);
    const port = r1.data.port as { maxPowerW: number; batteryProtectCutoff: boolean };
    assert.equal(port.maxPowerW, 45);
    assert.equal(port.batteryProtectCutoff, true);

    const latest = r1.data.latest as { ports: { portId: string; powerW: number }[] };
    const c1 = latest.ports.find((p) => p.portId === 'C1');
    assert.ok(c1 && c1.powerW <= 45.1, `C1 power should respect 45W cap, got ${c1?.powerW}`);

    const r2 = await reqJson(baseUrl, '/api/ports/C4', {
      method: 'PATCH',
      body: JSON.stringify({ enabled: false }),
    });
    assert.equal(r2.status, 200);
    const latest2 = r2.data.latest as { ports: { portId: string; powerW: number; enabled: boolean }[] };
    const c4 = latest2.ports.find((p) => p.portId === 'C4');
    assert.equal(c4?.enabled, false);
    assert.equal(c4?.powerW, 0);
  });

  it('triggers thermal derating in thermal_stress preset', async () => {
    await reqJson(baseUrl, '/api/ports/C1', { method: 'PATCH', body: JSON.stringify({ maxPowerW: 100 }) });
    await reqJson(baseUrl, '/api/ports/C4', { method: 'PATCH', body: JSON.stringify({ enabled: true }) });
    const r = await reqJson(baseUrl, '/api/simulator/control', {
      method: 'POST',
      body: JSON.stringify({ simPreset: 'thermal_stress', simSpeed: 5 }),
    });
    assert.equal(r.status, 200);
    const latest = r.data.latest as { thermalStage: string; effectiveBudgetW: number; fanPwmPct: number };
    assert.ok(
      latest.thermalStage === 'DERATE_STAGE1' || latest.thermalStage === 'DERATE_STAGE2',
      `Expected thermal derating stage, got ${latest.thermalStage}`,
    );
    assert.ok(latest.effectiveBudgetW <= 112);
    assert.ok(latest.fanPwmPct >= 75);
  });

  it('validates SSRF rules and delivers real HTTP webhook on test & trickle full', async () => {
    // Cloud metadata IP must always be rejected
    const bad = await reqJson(baseUrl, '/api/config', {
      method: 'PATCH',
      body: JSON.stringify({ webhookUrl: 'http://169.254.169.254/latest/meta-data', webhookEnabled: true }),
    });
    assert.equal(bad.status, 400);

    // Valid local webhook receiver
    const ok = await reqJson(baseUrl, '/api/config', {
      method: 'PATCH',
      body: JSON.stringify({ webhookUrl: hookUrl, webhookEnabled: true }),
    });
    assert.equal(ok.status, 200);

    const testRes = await reqJson(baseUrl, '/api/notifications/test-webhook', {
      method: 'POST',
      body: '{}',
    });
    assert.equal(testRes.status, 200);
    const rec = testRes.data.notification as { webhookStatus: string };
    assert.equal(rec.webhookStatus, 'delivered:200');
    assert.ok(receivedWebhooks.length >= 1);
    assert.equal(receivedWebhooks[0].event, 'WEBHOOK_TEST');
  });

  it('ingests live ESP32-S3 hardware telemetry and exports CSV', async () => {
    const ingest = await reqJson(baseUrl, '/api/telemetry/ingest', {
      method: 'POST',
      body: JSON.stringify({
        inputVoltageV: 24.8,
        tempAbC: 46.2,
        tempCdC: 44.1,
        fanPwmPct: 32,
        fanRpm: 2240,
        ports: [
          { id: 'C1', v: 20.0, a: 4.5, w: 90.0, protocol: 'PD 3.0' },
          { id: 'C2', v: 9.0, a: 2.5, w: 22.5, protocol: 'PPS' },
          { id: 'C3', v: 9.0, a: 1.5, w: 13.5, protocol: 'PD 3.0' },
          { id: 'C4', v: 5.0, a: 1.0, w: 5.0, protocol: 'USB_5V' },
        ],
      }),
    });
    assert.equal(ingest.status, 200);
    const latest = ingest.data.latest as { source: string; totalPowerW: number };
    assert.equal(latest.source, 'esp32s3');
    assert.equal(latest.totalPowerW, 131.0);

    const csvRes = await fetch(`${baseUrl}/api/export/csv`);
    assert.equal(csvRes.status, 200);
    const csvText = await csvRes.text();
    assert.ok(csvText.startsWith('timestamp,source,mode,input_v,total_w'));
    assert.ok(csvText.includes('esp32s3'));
  });
});
