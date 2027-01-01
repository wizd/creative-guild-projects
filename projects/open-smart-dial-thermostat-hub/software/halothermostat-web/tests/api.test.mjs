import assert from 'node:assert/strict';
import { dirname, resolve } from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

import { createHaloServer } from '../dist/server/app.js';
import { HaloDatabase } from '../dist/server/db.js';
import { computeRoomFusion, evaluateHvacControl } from '../dist/shared/hvac-engine.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const publicDir = resolve(__dirname, '..', 'dist', 'public');

test('HVAC engine enforces 5-minute (300s) compressor short-cycle lockout and W/Y interlock', () => {
  const base = {
    mode: 'cool',
    action: 'idle',
    preset: 'hold',
    target_temp_c: 24.0,
    heat_target_c: 20.0,
    cool_target_c: 24.0,
    eco_heat_c: 17.5,
    eco_cool_c: 26.5,
    hysteresis_c: 0.4,
    min_compressor_off_s: 300,
    lockout_remaining_s: 0,
    last_cool_off_epoch_s: 1000,
    last_heat_off_epoch_s: 0,
    sim_epoch_s: 1120, // only 120s since compressor stopped -> 180s lockout remaining
    fused_temp_c: 26.0,
    fused_humidity_rh: 50,
    local_raw_temp_c: 26.5,
    local_comp_temp_c: 26.0,
    backlight_duty: 0.8,
    proximity_awake: true,
    relays: { w_heat: false, y_cool: false, g_fan: false, ob_reversing: false },
    dock_connected: true,
    updated_at: '',
  };
  const locked = evaluateHvacControl(base);
  assert.equal(locked.relays.y_cool, false);
  assert.equal(locked.action, 'locked_out');
  assert.equal(locked.lockout_remaining_s, 180);

  const unlocked = evaluateHvacControl({ ...base, sim_epoch_s: 1300 });
  assert.equal(unlocked.relays.y_cool, true);
  assert.equal(unlocked.relays.w_heat, false);
  assert.equal(unlocked.action, 'cooling');
  assert.equal(unlocked.lockout_remaining_s, 0);

  // Undocking head immediately de-energizes all 24VAC opto-relays
  const undocked = evaluateHvacControl({ ...unlocked, dock_connected: false });
  assert.equal(undocked.relays.y_cool, false);
  assert.equal(undocked.relays.g_fan, false);
  assert.equal(undocked.action, 'idle');
});

test('Multi-room sensor fusion applies SHT41 self-heat compensation and 1.5x occupancy boost', () => {
  const res = computeRoomFusion(
    [
      {
        id: 1,
        name: 'Wall SHT41',
        room_key: 'local',
        is_local: true,
        temp_c: 22.0,
        humidity_rh: 45,
        weight: 1.0,
        occupied: false,
        enabled: true,
        battery_pct: 100,
        last_seen_epoch_s: 1000,
      },
      {
        id: 2,
        name: 'Bedroom',
        room_key: 'bed',
        is_local: false,
        temp_c: 19.0,
        humidity_rh: 50,
        weight: 1.0,
        occupied: true,
        enabled: true,
        battery_pct: 95,
        last_seen_epoch_s: 1000,
      },
    ],
    1.0,
    1.0,
  );
  // local comp = 22.0 - (0.65 + 0.35) = 21.0; fused = (21.0*1.0 + 19.0*1.5) / 2.5 = 19.8
  assert.equal(res.localCompTemp, 21.0);
  assert.equal(res.fusedTemp, 19.8);
  assert.equal(res.activeCount, 2);
});

test('Full HTTP REST API + SQLite persistence end-to-end', async () => {
  const db = new HaloDatabase(':memory:');
  const server = createHaloServer(db, publicDir);
  await new Promise((res) => server.listen(0, '127.0.0.1', res));
  const addr = server.address();
  const baseUrl = `http://127.0.0.1:${addr.port}`;

  try {
    // 1. Health & initial snapshot
    const health = await fetch(`${baseUrl}/api/health`).then((r) => r.json());
    assert.equal(health.ok, true);

    const snap0 = await fetch(`${baseUrl}/api/snapshot`).then((r) => r.json());
    assert.equal(snap0.telemetry.length, 24);
    assert.equal(snap0.probes.length, 4);
    assert.equal(snap0.state.target_temp_c, 22.5);

    // 2. Adjust target setpoint via rotary dial API
    const snap1 = await fetch(`${baseUrl}/api/thermostat`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target_temp_c: 23.5, mode: 'heat' }),
    }).then((r) => r.json());
    assert.equal(snap1.state.target_temp_c, 23.5);
    assert.equal(snap1.state.relays.w_heat, true);

    // 3. Trigger 5-minute compressor short-cycle demo
    const snapLock = await fetch(`${baseUrl}/api/simulate/short-cycle-test`, { method: 'POST' }).then((r) =>
      r.json(),
    );
    assert.equal(snapLock.state.action, 'locked_out');
    assert.equal(snapLock.state.lockout_remaining_s, 255);
    assert.equal(snapLock.state.relays.y_cool, false);

    // 4. Update Monday schedule & verify persistence
    const snapSched = await fetch(`${baseUrl}/api/schedule/0`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        blocks: [
          { day_of_week: 0, start_minute: 360, label: 'Morning', heat_c: 22.0, cool_c: 24.5, eco: false },
          { day_of_week: 0, start_minute: 1320, label: 'Night Eco', heat_c: 18.5, cool_c: 26.0, eco: true },
        ],
      }),
    }).then((r) => r.json());
    const monBlocks = snapSched.schedule.filter((b) => b.day_of_week === 0);
    assert.equal(monBlocks.length, 2);
    assert.equal(monBlocks[0].label, 'Morning');

    // 5. Add satellite probe & delete it cleanly
    const created = await fetch(`${baseUrl}/api/probes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: 'Attic Probe', temp_c: 18.0, humidity_rh: 42, weight: 1.0 }),
    }).then((r) => r.json());
    assert.equal(created.probe.name, 'Attic Probe');
    assert.equal(created.snapshot.probes.length, 5);

    const afterDel = await fetch(`${baseUrl}/api/probes/${created.probe.id}`, { method: 'DELETE' }).then((r) =>
      r.json(),
    );
    assert.equal(afterDel.probes.length, 4);
  } finally {
    await new Promise((res) => server.close(res));
    db.close();
  }
});
