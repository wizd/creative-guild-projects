import { mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import { DatabaseSync } from 'node:sqlite';

import {
  clamp,
  computeEnergySummary,
  computeRoomFusion,
  evaluateHvacControl,
  round1,
} from '../shared/hvac-engine.js';
import type {
  DashboardSnapshot,
  HvacMode,
  PresetMode,
  RoomProbe,
  ScheduleBlock,
  TelemetryPoint,
  ThermostatState,
} from '../shared/types.js';

export class HaloDatabase {
  private readonly db: DatabaseSync;

  constructor(dbPath: string) {
    if (dbPath !== ':memory:') {
      mkdirSync(dirname(dbPath), { recursive: true });
    }
    this.db = new DatabaseSync(dbPath);
    this.db.exec('PRAGMA journal_mode = WAL;');
    this.initSchema();
    this.seedDefaultsIfEmpty();
  }

  close(): void {
    this.db.close();
  }

  private initSchema(): void {
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS thermostat_state (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        mode TEXT NOT NULL,
        action TEXT NOT NULL,
        preset TEXT NOT NULL,
        target_temp_c REAL NOT NULL,
        heat_target_c REAL NOT NULL,
        cool_target_c REAL NOT NULL,
        eco_heat_c REAL NOT NULL,
        eco_cool_c REAL NOT NULL,
        hysteresis_c REAL NOT NULL,
        min_compressor_off_s INTEGER NOT NULL,
        lockout_remaining_s INTEGER NOT NULL,
        last_cool_off_epoch_s INTEGER NOT NULL,
        last_heat_off_epoch_s INTEGER NOT NULL,
        sim_epoch_s INTEGER NOT NULL,
        fused_temp_c REAL NOT NULL,
        fused_humidity_rh REAL NOT NULL,
        local_raw_temp_c REAL NOT NULL,
        local_comp_temp_c REAL NOT NULL,
        backlight_duty REAL NOT NULL,
        proximity_awake INTEGER NOT NULL,
        w_heat INTEGER NOT NULL,
        y_cool INTEGER NOT NULL,
        g_fan INTEGER NOT NULL,
        ob_reversing INTEGER NOT NULL,
        dock_connected INTEGER NOT NULL,
        updated_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS schedule_blocks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        day_of_week INTEGER NOT NULL,
        start_minute INTEGER NOT NULL,
        label TEXT NOT NULL,
        heat_c REAL NOT NULL,
        cool_c REAL NOT NULL,
        eco INTEGER NOT NULL DEFAULT 0
      );

      CREATE TABLE IF NOT EXISTS room_probes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        room_key TEXT NOT NULL UNIQUE,
        is_local INTEGER NOT NULL DEFAULT 0,
        temp_c REAL NOT NULL,
        humidity_rh REAL NOT NULL,
        weight REAL NOT NULL DEFAULT 1.0,
        occupied INTEGER NOT NULL DEFAULT 0,
        enabled INTEGER NOT NULL DEFAULT 1,
        battery_pct INTEGER NOT NULL DEFAULT 100,
        last_seen_epoch_s INTEGER NOT NULL
      );

      CREATE TABLE IF NOT EXISTS telemetry_24h (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        hour_index INTEGER NOT NULL UNIQUE,
        label TEXT NOT NULL,
        indoor_temp_c REAL NOT NULL,
        target_temp_c REAL NOT NULL,
        outdoor_temp_c REAL NOT NULL,
        humidity_rh REAL NOT NULL,
        heat_minutes INTEGER NOT NULL,
        cool_minutes INTEGER NOT NULL,
        fan_minutes INTEGER NOT NULL
      );
    `);
  }

  private seedDefaultsIfEmpty(): void {
    const nowEpoch = Math.floor(Date.now() / 1000);
    const probeRow = this.db.prepare('SELECT COUNT(*) AS cnt FROM room_probes').get();
    if (!probeRow || Number(probeRow.cnt) === 0) {
      const insertProbe = this.db.prepare(`
        INSERT INTO room_probes (name, room_key, is_local, temp_c, humidity_rh, weight, occupied, enabled, battery_pct, last_seen_epoch_s)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
      `);
      // Local SHT41 raw = 21.8C -> after ~0.67C self-heat comp => ~21.1C
      insertProbe.run('Living Room (Wall SHT41)', 'living_room', 1, 21.8, 46.0, 1.0, 1, 1, 100, nowEpoch);
      insertProbe.run('Master Bedroom Probe', 'master_bedroom', 0, 20.6, 48.0, 0.8, 0, 1, 94, nowEpoch);
      insertProbe.run('Nursery Probe', 'nursery', 0, 21.4, 51.0, 1.0, 1, 1, 88, nowEpoch);
      insertProbe.run('Home Office Probe', 'home_office', 0, 20.2, 43.0, 0.6, 0, 1, 91, nowEpoch);
    }

    const schedRow = this.db.prepare('SELECT COUNT(*) AS cnt FROM schedule_blocks').get();
    if (!schedRow || Number(schedRow.cnt) === 0) {
      const insertBlock = this.db.prepare(`
        INSERT INTO schedule_blocks (day_of_week, start_minute, label, heat_c, cool_c, eco)
        VALUES (?, ?, ?, ?, ?, ?)
      `);
      const weekday: Array<[number, string, number, number, number]> = [
        [390, 'Wake', 21.5, 24.5, 0],
        [510, 'Away Eco', 18.0, 26.5, 1],
        [1050, 'Home', 22.5, 24.0, 0],
        [1350, 'Sleep', 19.0, 25.0, 1],
      ];
      const weekend: Array<[number, string, number, number, number]> = [
        [480, 'Wake', 21.5, 24.5, 0],
        [720, 'Midday', 22.0, 24.0, 0],
        [1080, 'Evening', 22.5, 24.0, 0],
        [1380, 'Sleep', 19.0, 25.0, 1],
      ];
      for (let d = 0; d < 7; d++) {
        const list = d < 5 ? weekday : weekend;
        for (const [m, lbl, hc, cc, eco] of list) {
          insertBlock.run(d, m, lbl, hc, cc, eco);
        }
      }
    }

    const telRow = this.db.prepare('SELECT COUNT(*) AS cnt FROM telemetry_24h').get();
    if (!telRow || Number(telRow.cnt) === 0) {
      const insertTel = this.db.prepare(`
        INSERT INTO telemetry_24h (hour_index, label, indoor_temp_c, target_temp_c, outdoor_temp_c, humidity_rh, heat_minutes, cool_minutes, fan_minutes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
      `);
      const profile: Array<[number, number, number, number, number, number, number]> = [
        // indoor, target, outdoor, rh, heat_m, cool_m, fan_m
        [19.4, 19.0, 9.2, 49, 6, 0, 8],
        [19.2, 19.0, 8.6, 50, 8, 0, 10],
        [19.1, 19.0, 8.1, 51, 8, 0, 10],
        [19.0, 19.0, 7.8, 51, 10, 0, 12],
        [19.0, 19.0, 7.5, 52, 10, 0, 12],
        [19.2, 19.0, 7.6, 51, 12, 0, 14],
        [20.4, 21.5, 8.4, 49, 28, 0, 30],
        [21.5, 21.5, 9.8, 47, 18, 0, 20],
        [21.2, 18.0, 11.4, 45, 0, 0, 4],
        [20.3, 18.0, 13.1, 44, 0, 0, 0],
        [19.7, 18.0, 14.8, 43, 0, 0, 0],
        [19.4, 18.0, 16.0, 42, 0, 0, 0],
        [19.5, 18.0, 16.9, 41, 0, 0, 0],
        [19.6, 18.0, 17.4, 41, 0, 0, 0],
        [19.8, 18.0, 17.1, 42, 0, 0, 0],
        [19.7, 18.0, 16.2, 43, 0, 0, 0],
        [19.5, 18.0, 14.9, 44, 0, 0, 0],
        [20.8, 22.5, 13.3, 45, 32, 0, 34],
        [22.1, 22.5, 12.1, 46, 24, 0, 26],
        [22.4, 22.5, 11.2, 46, 16, 0, 18],
        [22.5, 22.5, 10.6, 46, 14, 0, 16],
        [22.3, 22.5, 10.1, 47, 14, 0, 16],
        [21.4, 19.0, 9.7, 48, 4, 0, 6],
        [20.3, 19.0, 9.4, 49, 0, 0, 2],
      ];
      profile.forEach((p, idx) => {
        const lbl = `${String(idx).padStart(2, '0')}:00`;
        insertTel.run(idx, lbl, p[0], p[1], p[2], p[3], p[4], p[5], p[6]);
      });
    }

    const stRow = this.db.prepare('SELECT COUNT(*) AS cnt FROM thermostat_state').get();
    if (!stRow || Number(stRow.cnt) === 0) {
      const probes = this.getProbes();
      const fusion = computeRoomFusion(probes, 0.9, 0.25);
      const initial: ThermostatState = evaluateHvacControl({
        mode: 'heat',
        action: 'heating',
        preset: 'hold',
        target_temp_c: 22.5,
        heat_target_c: 22.5,
        cool_target_c: 25.0,
        eco_heat_c: 17.5,
        eco_cool_c: 26.5,
        hysteresis_c: 0.4,
        min_compressor_off_s: 300,
        lockout_remaining_s: 0,
        last_cool_off_epoch_s: 0,
        last_heat_off_epoch_s: 0,
        sim_epoch_s: nowEpoch,
        fused_temp_c: fusion.fusedTemp,
        fused_humidity_rh: fusion.fusedHumidity,
        local_raw_temp_c: fusion.localRawTemp,
        local_comp_temp_c: fusion.localCompTemp,
        backlight_duty: 0.9,
        proximity_awake: true,
        relays: { w_heat: true, y_cool: false, g_fan: true, ob_reversing: false },
        dock_connected: true,
        updated_at: new Date().toISOString(),
      });
      this.saveState(initial);
    }
  }

  getState(): ThermostatState {
    const r = this.db.prepare('SELECT * FROM thermostat_state WHERE id = 1').get();
    if (!r) throw new Error('Thermostat state missing');
    return {
      mode: String(r.mode) as HvacMode,
      action: String(r.action) as ThermostatState['action'],
      preset: String(r.preset) as PresetMode,
      target_temp_c: Number(r.target_temp_c),
      heat_target_c: Number(r.heat_target_c),
      cool_target_c: Number(r.cool_target_c),
      eco_heat_c: Number(r.eco_heat_c),
      eco_cool_c: Number(r.eco_cool_c),
      hysteresis_c: Number(r.hysteresis_c),
      min_compressor_off_s: Number(r.min_compressor_off_s),
      lockout_remaining_s: Number(r.lockout_remaining_s),
      last_cool_off_epoch_s: Number(r.last_cool_off_epoch_s),
      last_heat_off_epoch_s: Number(r.last_heat_off_epoch_s),
      sim_epoch_s: Number(r.sim_epoch_s),
      fused_temp_c: Number(r.fused_temp_c),
      fused_humidity_rh: Number(r.fused_humidity_rh),
      local_raw_temp_c: Number(r.local_raw_temp_c),
      local_comp_temp_c: Number(r.local_comp_temp_c),
      backlight_duty: Number(r.backlight_duty),
      proximity_awake: Boolean(r.proximity_awake),
      relays: {
        w_heat: Boolean(r.w_heat),
        y_cool: Boolean(r.y_cool),
        g_fan: Boolean(r.g_fan),
        ob_reversing: Boolean(r.ob_reversing),
      },
      dock_connected: Boolean(r.dock_connected),
      updated_at: String(r.updated_at),
    };
  }

  saveState(s: ThermostatState): ThermostatState {
    const updated = { ...s, updated_at: new Date().toISOString() };
    this.db
      .prepare(`
        INSERT INTO thermostat_state (
          id, mode, action, preset, target_temp_c, heat_target_c, cool_target_c,
          eco_heat_c, eco_cool_c, hysteresis_c, min_compressor_off_s, lockout_remaining_s,
          last_cool_off_epoch_s, last_heat_off_epoch_s, sim_epoch_s,
          fused_temp_c, fused_humidity_rh, local_raw_temp_c, local_comp_temp_c,
          backlight_duty, proximity_awake, w_heat, y_cool, g_fan, ob_reversing, dock_connected, updated_at
        ) VALUES (
          1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
        )
        ON CONFLICT(id) DO UPDATE SET
          mode = excluded.mode,
          action = excluded.action,
          preset = excluded.preset,
          target_temp_c = excluded.target_temp_c,
          heat_target_c = excluded.heat_target_c,
          cool_target_c = excluded.cool_target_c,
          eco_heat_c = excluded.eco_heat_c,
          eco_cool_c = excluded.eco_cool_c,
          hysteresis_c = excluded.hysteresis_c,
          min_compressor_off_s = excluded.min_compressor_off_s,
          lockout_remaining_s = excluded.lockout_remaining_s,
          last_cool_off_epoch_s = excluded.last_cool_off_epoch_s,
          last_heat_off_epoch_s = excluded.last_heat_off_epoch_s,
          sim_epoch_s = excluded.sim_epoch_s,
          fused_temp_c = excluded.fused_temp_c,
          fused_humidity_rh = excluded.fused_humidity_rh,
          local_raw_temp_c = excluded.local_raw_temp_c,
          local_comp_temp_c = excluded.local_comp_temp_c,
          backlight_duty = excluded.backlight_duty,
          proximity_awake = excluded.proximity_awake,
          w_heat = excluded.w_heat,
          y_cool = excluded.y_cool,
          g_fan = excluded.g_fan,
          ob_reversing = excluded.ob_reversing,
          dock_connected = excluded.dock_connected,
          updated_at = excluded.updated_at
      `)
      .run(
        updated.mode,
        updated.action,
        updated.preset,
        updated.target_temp_c,
        updated.heat_target_c,
        updated.cool_target_c,
        updated.eco_heat_c,
        updated.eco_cool_c,
        updated.hysteresis_c,
        updated.min_compressor_off_s,
        updated.lockout_remaining_s,
        updated.last_cool_off_epoch_s,
        updated.last_heat_off_epoch_s,
        updated.sim_epoch_s,
        updated.fused_temp_c,
        updated.fused_humidity_rh,
        updated.local_raw_temp_c,
        updated.local_comp_temp_c,
        updated.backlight_duty,
        updated.proximity_awake ? 1 : 0,
        updated.relays.w_heat ? 1 : 0,
        updated.relays.y_cool ? 1 : 0,
        updated.relays.g_fan ? 1 : 0,
        updated.relays.ob_reversing ? 1 : 0,
        updated.dock_connected ? 1 : 0,
        updated.updated_at,
      );
    return updated;
  }

  recomputeAndSave(patch: Partial<ThermostatState> = {}): ThermostatState {
    const current = this.getState();
    const probes = this.getProbes();
    const merged: ThermostatState = {
      ...current,
      ...patch,
      relays: patch.relays ? { ...patch.relays } : { ...current.relays },
    };

    // Keep targets clamped & separated
    merged.heat_target_c = round1(clamp(merged.heat_target_c, 10, 32));
    merged.cool_target_c = round1(clamp(merged.cool_target_c, 12, 34));
    if (merged.cool_target_c < merged.heat_target_c + 1.5) {
      merged.cool_target_c = round1(clamp(merged.heat_target_c + 1.5, 12, 34));
    }

    const fusion = computeRoomFusion(probes, merged.backlight_duty, 0.25);
    merged.local_raw_temp_c = fusion.localRawTemp;
    merged.local_comp_temp_c = fusion.localCompTemp;
    merged.fused_temp_c = fusion.fusedTemp;
    merged.fused_humidity_rh = fusion.fusedHumidity;

    const evaluated = evaluateHvacControl(merged);
    return this.saveState(evaluated);
  }

  getProbes(): RoomProbe[] {
    const rows = this.db.prepare('SELECT * FROM room_probes ORDER BY is_local DESC, id ASC').all();
    return rows.map((r) => ({
      id: Number(r.id),
      name: String(r.name),
      room_key: String(r.room_key),
      is_local: Boolean(r.is_local),
      temp_c: Number(r.temp_c),
      humidity_rh: Number(r.humidity_rh),
      weight: Number(r.weight),
      occupied: Boolean(r.occupied),
      enabled: Boolean(r.enabled),
      battery_pct: Number(r.battery_pct),
      last_seen_epoch_s: Number(r.last_seen_epoch_s),
    }));
  }

  updateProbe(id: number, patch: Partial<RoomProbe>): RoomProbe | null {
    const existing = this.getProbes().find((p) => p.id === id);
    if (!existing) return null;
    const next: RoomProbe = {
      ...existing,
      name: patch.name !== undefined ? String(patch.name).trim().slice(0, 48) || existing.name : existing.name,
      temp_c: patch.temp_c !== undefined ? round1(clamp(Number(patch.temp_c), -10, 45)) : existing.temp_c,
      humidity_rh:
        patch.humidity_rh !== undefined ? round1(clamp(Number(patch.humidity_rh), 5, 99)) : existing.humidity_rh,
      weight: patch.weight !== undefined ? round1(clamp(Number(patch.weight), 0, 3)) : existing.weight,
      occupied: patch.occupied !== undefined ? Boolean(patch.occupied) : existing.occupied,
      enabled: patch.enabled !== undefined ? Boolean(patch.enabled) : existing.enabled,
      last_seen_epoch_s: Math.floor(Date.now() / 1000),
    };
    this.db
      .prepare(`
        UPDATE room_probes
        SET name = ?, temp_c = ?, humidity_rh = ?, weight = ?, occupied = ?, enabled = ?, last_seen_epoch_s = ?
        WHERE id = ?
      `)
      .run(
        next.name,
        next.temp_c,
        next.humidity_rh,
        next.weight,
        next.occupied ? 1 : 0,
        next.enabled ? 1 : 0,
        next.last_seen_epoch_s,
        id,
      );
    this.recomputeAndSave();
    return next;
  }

  createProbe(input: { name: string; temp_c?: number; humidity_rh?: number; weight?: number }): RoomProbe {
    const cleanName = String(input.name || 'Guest Room Probe').trim().slice(0, 48);
    const key = `${cleanName.toLowerCase().replace(/[^a-z0-9]+/g, '_')}_${Date.now().toString(36)}`;
    const temp = round1(clamp(Number(input.temp_c ?? 21.0), -10, 45));
    const rh = round1(clamp(Number(input.humidity_rh ?? 45.0), 5, 99));
    const weight = round1(clamp(Number(input.weight ?? 0.8), 0, 3));
    const nowEpoch = Math.floor(Date.now() / 1000);
    const res = this.db
      .prepare(`
        INSERT INTO room_probes (name, room_key, is_local, temp_c, humidity_rh, weight, occupied, enabled, battery_pct, last_seen_epoch_s)
        VALUES (?, ?, 0, ?, ?, ?, 0, 1, 100, ?)
      `)
      .run(cleanName, key, temp, rh, weight, nowEpoch);
    this.recomputeAndSave();
    const created = this.getProbes().find((p) => p.id === Number(res.lastInsertRowid));
    if (!created) throw new Error('Failed to create probe');
    return created;
  }

  deleteProbe(id: number): boolean {
    const existing = this.getProbes().find((p) => p.id === id);
    if (!existing || existing.is_local) return false;
    this.db.prepare('DELETE FROM room_probes WHERE id = ? AND is_local = 0').run(id);
    this.recomputeAndSave();
    return true;
  }

  getSchedule(): ScheduleBlock[] {
    const rows = this.db
      .prepare('SELECT * FROM schedule_blocks ORDER BY day_of_week ASC, start_minute ASC')
      .all();
    return rows.map((r) => ({
      id: Number(r.id),
      day_of_week: Number(r.day_of_week),
      start_minute: Number(r.start_minute),
      label: String(r.label),
      heat_c: Number(r.heat_c),
      cool_c: Number(r.cool_c),
      eco: Boolean(r.eco),
    }));
  }

  replaceDaySchedule(dayOfWeek: number, blocks: ScheduleBlock[]): ScheduleBlock[] {
    if (dayOfWeek < 0 || dayOfWeek > 6) throw new Error('day_of_week must be 0..6');
    const clean = blocks
      .slice(0, 6)
      .map((b) => {
        const heat = round1(clamp(Number(b.heat_c), 10, 30));
        const cool = round1(clamp(Math.max(Number(b.cool_c), heat + 1.5), 12, 34));
        return {
          day_of_week: dayOfWeek,
          start_minute: Math.floor(clamp(Number(b.start_minute), 0, 1439)),
          label: String(b.label || 'Period').trim().slice(0, 24),
          heat_c: heat,
          cool_c: cool,
          eco: Boolean(b.eco),
        };
      })
      .sort((a, b) => a.start_minute - b.start_minute);
    if (clean.length === 0) throw new Error('At least 1 schedule block is required');

    this.db.prepare('DELETE FROM schedule_blocks WHERE day_of_week = ?').run(dayOfWeek);
    const ins = this.db.prepare(`
      INSERT INTO schedule_blocks (day_of_week, start_minute, label, heat_c, cool_c, eco)
      VALUES (?, ?, ?, ?, ?, ?)
    `);
    for (const b of clean) {
      ins.run(b.day_of_week, b.start_minute, b.label, b.heat_c, b.cool_c, b.eco ? 1 : 0);
    }
    return this.getSchedule();
  }

  getTelemetry24h(): TelemetryPoint[] {
    const rows = this.db.prepare('SELECT * FROM telemetry_24h ORDER BY hour_index ASC').all();
    return rows.map((r) => ({
      id: Number(r.id),
      hour_index: Number(r.hour_index),
      label: String(r.label),
      indoor_temp_c: Number(r.indoor_temp_c),
      target_temp_c: Number(r.target_temp_c),
      outdoor_temp_c: Number(r.outdoor_temp_c),
      humidity_rh: Number(r.humidity_rh),
      heat_minutes: Number(r.heat_minutes),
      cool_minutes: Number(r.cool_minutes),
      fan_minutes: Number(r.fan_minutes),
    }));
  }

  advanceSimulation(minutes: number): ThermostatState {
    const st = this.getState();
    const dtSec = Math.max(10, Math.min(3600, Math.round(minutes * 60)));
    const nextEpoch = st.sim_epoch_s + dtSec;

    // Drift local probe slightly toward active HVAC thermal effect
    const probes = this.getProbes();
    const local = probes.find((p) => p.is_local);
    if (local) {
      let delta = -0.15 * (minutes / 15); // ambient heat loss
      if (st.relays.w_heat) delta = +0.55 * (minutes / 15);
      if (st.relays.y_cool) delta = -0.65 * (minutes / 15);
      const newTemp = round1(clamp(local.temp_c + delta, 12, 34));
      this.db.prepare('UPDATE room_probes SET temp_c = ? WHERE id = ?').run(newTemp, local.id);
    }

    const updated = this.recomputeAndSave({ sim_epoch_s: nextEpoch });

    // Update latest hour telemetry bar slightly to reflect live simulation activity
    const latest = this.db.prepare('SELECT * FROM telemetry_24h WHERE hour_index = 23').get();
    if (latest) {
      const addMin = Math.max(1, Math.round(minutes));
      const nextHeat = Math.min(60, Number(latest.heat_minutes) + (updated.relays.w_heat ? addMin : 0));
      const nextCool = Math.min(60, Number(latest.cool_minutes) + (updated.relays.y_cool ? addMin : 0));
      const nextFan = Math.min(60, Number(latest.fan_minutes) + (updated.relays.g_fan ? addMin : 0));
      this.db
        .prepare(`
          UPDATE telemetry_24h
          SET indoor_temp_c = ?, target_temp_c = ?, humidity_rh = ?, heat_minutes = ?, cool_minutes = ?, fan_minutes = ?
          WHERE hour_index = 23
        `)
        .run(
          updated.fused_temp_c,
          updated.target_temp_c,
          updated.fused_humidity_rh,
          nextHeat,
          nextCool,
          nextFan,
        );
    }
    return updated;
  }

  /**
   * Deterministic demonstration trigger for the 5-minute (300s) compressor short-cycle guard:
   * Simulates a cooling cycle that just completed 45 seconds ago while room rises above setpoint.
   */
  triggerShortCycleDemo(): ThermostatState {
    const st = this.getState();
    const probes = this.getProbes();
    const local = probes.find((p) => p.is_local);
    if (local) {
      this.db.prepare('UPDATE room_probes SET temp_c = ? WHERE id = ?').run(26.5, local.id);
    }
    const nowEpoch = st.sim_epoch_s + 45;
    return this.recomputeAndSave({
      mode: 'cool',
      preset: 'hold',
      heat_target_c: 19.0,
      cool_target_c: 21.5,
      relays: { w_heat: false, y_cool: false, g_fan: false, ob_reversing: false },
      last_cool_off_epoch_s: nowEpoch - 45, // turned off 45s ago -> 255s lockout remaining!
      sim_epoch_s: nowEpoch,
    });
  }

  getSnapshot(topicPrefix = 'halothermostat/living_room'): DashboardSnapshot {
    const state = this.getState();
    const schedule = this.getSchedule();
    const probes = this.getProbes();
    const telemetry = this.getTelemetry24h();
    const energy = computeEnergySummary(telemetry, probes);

    return {
      state,
      schedule,
      probes,
      telemetry,
      energy,
      ha_discovery_topic: 'homeassistant/climate/halothermostat_revb/config',
      ha_discovery_payload: {
        name: 'HaloThermostat Living Room',
        unique_id: 'halothermostat_revb',
        mode_state_topic: `${topicPrefix}/state`,
        mode_command_topic: `${topicPrefix}/cmd/mode`,
        temperature_command_topic: `${topicPrefix}/cmd/target_temp`,
        current_temperature_topic: `${topicPrefix}/state`,
        current_humidity_topic: `${topicPrefix}/state`,
        modes: ['off', 'heat', 'cool', 'auto', 'fan_only'],
        preset_modes: ['none', 'home', 'eco'],
        min_temp: 10,
        max_temp: 32,
        temp_step: 0.5,
      },
    };
  }
}
