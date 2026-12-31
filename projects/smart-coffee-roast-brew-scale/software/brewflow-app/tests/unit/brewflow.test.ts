import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { WebSocket } from 'ws';

import { createBrewFlowServer } from '../../server/app.js';
import { BrewFlowDb, computeOverallScore } from '../../server/db.js';
import { BUILTIN_SIM_RECIPES, computeCurveStats, evaluatePourOverAt, generateFullCurve } from '../../server/simulator.js';

describe('BrewFlow Simulator Physics (Classic 4:6 Method)', () => {
  it('evaluates monotonic weight and realistic bloom + 5 pour stages up to 300g', () => {
    const spec = BUILTIN_SIM_RECIPES['kasuya-46'];
    const curve = generateFullCurve(spec.stages, 1);
    assert.ok(curve.length >= 210, `expected >=210 points, got ${curve.length}`);
    assert.equal(curve[0].weightG, 0);

    // Check monotonic non-decreasing weight
    for (let i = 1; i < curve.length; i++) {
      assert.ok(curve[i].weightG >= curve[i - 1].weightG - 0.1, `weight regressed at ${i}s`);
    }

    // Bloom reaches 60g by 45s
    const at45 = evaluatePourOverAt(spec.stages, 45);
    assert.equal(at45.weightG, 60);
    assert.equal(at45.flowRateGps, 0);

    // Final yield reaches 300g
    const stats = computeCurveStats(curve);
    assert.equal(stats.finalWeightG, 300);
    assert.ok(stats.peakFlowGps >= 5.0 && stats.peakFlowGps <= 14.0, `unexpected peak flow ${stats.peakFlowGps}`);
    assert.ok(stats.avgFlowGps >= 2.5 && stats.avgFlowGps <= 9.0, `unexpected avg flow ${stats.avgFlowGps}`);
  });
});

describe('BrewFlow SQLite Persistence Layer', () => {
  it('seeds initial beans, recipes, brews and auto-deducts bean stock on brew log', () => {
    const db = new BrewFlowDb(':memory:');
    const stats = db.stats();
    assert.equal(stats.beans, 3);
    assert.equal(stats.recipes, 3);
    assert.equal(stats.brews, 3);

    // Add bean & log brew against it
    const bean = db.createBean({
      name: 'Kenya Kamwangi AA',
      roaster: 'Test Roaster',
      origin: 'Kenya',
      process: 'Washed',
      roastLevel: 'Light',
      roastDate: '2026-12-28',
      initialWeightG: 200,
      remainingWeightG: 200,
      notes: 'Blackcurrant & grapefruit',
    });
    assert.equal(bean.remainingWeightG, 200);

    const curve = generateFullCurve(BUILTIN_SIM_RECIPES['kasuya-46'].stages, 5);
    const brew = db.createBrew({
      title: 'Kenya 4:6 Test',
      beanId: bean.id,
      recipeId: 1,
      doseG: 20,
      finalWeightG: 300,
      durationMs: 215000,
      waterTempC: 92,
      grindSetting: '26 clicks',
      scores: { acidity: 9, sweetness: 8.5, body: 8, clarity: 9, aftertaste: 8.5, balance: 8.5 },
      tastingNotes: 'Bright berry sweetness',
      source: 'simulator',
      curve,
    });
    assert.equal(brew.ratio, 15);
    assert.equal(brew.overallScore, computeOverallScore(brew.scores));

    const afterBean = db.getBean(bean.id)!;
    assert.equal(afterBean.remainingWeightG, 180, 'should auto-deduct 20g dose from bean stock');

    // Update flavor scores
    const updated = db.updateBrewScores(brew.id, {
      acidity: 9.5, sweetness: 9.5, body: 8.5, clarity: 9.5, aftertaste: 9.0, balance: 9.0,
    }, 'Exceptional cup');
    assert.ok(updated && updated.overallScore > brew.overallScore);
    assert.equal(updated?.tastingNotes, 'Exceptional cup');

    db.close();
  });
});

describe('BrewFlow HTTP REST API + WebSocket Telemetry Hub', () => {
  it('handles full CRUD lifecycle, simulator completion, and hardware WS telemetry broadcast', async () => {
    const handle = createBrewFlowServer({ dbPath: ':memory:' });
    await new Promise<void>((resolve) => handle.server.listen(0, '127.0.0.1', () => resolve()));
    const addr = handle.server.address();
    assert.ok(addr && typeof addr === 'object');
    const base = `http://127.0.0.1:${addr.port}`;

    try {
      // Health check
      const health = await fetch(`${base}/api/health`).then((r) => r.json()) as { ok: boolean; counts: { beans: number } };
      assert.equal(health.ok, true);
      assert.equal(health.counts.beans, 3);

      // Create custom recipe
      const recRes = await fetch(`${base}/api/recipes`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: 'Quick Test V60',
          author: 'Unit Test',
          method: 'V60 01',
          doseG: 15,
          targetWaterG: 240,
          waterTempC: 94,
          grindSetting: '22 clicks',
          description: 'Test recipe',
          stages: [
            { label: 'Bloom', startSec: 0, endSec: 40, targetWeightG: 45, targetFlowGps: 4.5, kind: 'bloom' },
            { label: 'Main Pour', startSec: 40, endSec: 150, targetWeightG: 240, targetFlowGps: 4.2, kind: 'pour' },
          ],
        }),
      });
      assert.equal(recRes.status, 201);

      // Connect two WebSocket clients: one acting as ESP32-C3 hardware scale, one as dashboard viewer
      const viewer = new WebSocket(`ws://127.0.0.1:${addr.port}/ws`);
      const scale = new WebSocket(`ws://127.0.0.1:${addr.port}/ws`);
      await Promise.all([
        new Promise((res) => viewer.once('open', res)),
        new Promise((res) => scale.once('open', res)),
      ]);

      const receivedTelemetry = new Promise<Record<string, unknown>>((resolve) => {
        viewer.on('message', (data) => {
          const parsed = JSON.parse(data.toString('utf8')) as Record<string, unknown>;
          if (parsed.type === 'telemetry' && parsed.deviceId === 'esp32c3-bench') {
            resolve(parsed);
          }
        });
      });

      scale.send(JSON.stringify({
        type: 'telemetry',
        deviceId: 'esp32c3-bench',
        tsMs: 42100,
        weightG: 120.4,
        rawWeightG: 120.44,
        flowRateGps: 4.8,
        timerMs: 42100,
        state: 'pouring',
        batteryPct: 88,
        batteryMv: 4050,
        charging: false,
        stable: false,
        overload: false,
      }));

      const fwd = await receivedTelemetry;
      assert.equal(fwd.weightG, 120.4);
      assert.equal(fwd.flowRateGps, 4.8);

      // Instant 4:6 simulator completion via REST
      const simRes = await fetch(`${base}/api/simulator/complete`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ recipeSlug: 'kasuya-46' }),
      }).then((r) => r.json()) as { status: { currentWeightG: number; completed: boolean }; curve: unknown[] };
      assert.equal(simRes.status.completed, true);
      assert.equal(simRes.status.currentWeightG, 300);
      assert.ok(simRes.curve.length > 200);

      viewer.close();
      scale.close();
    } finally {
      await handle.close();
    }
  });
});
