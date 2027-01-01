import fs from "node:fs";
import path from "node:path";
import { DatabaseSync } from "node:sqlite";

import { classifyHourTier, defaultTariffConfig, rateForHour } from "./tariff.js";
import type {
  AlertEventRecord,
  AlertMetric,
  AlertOperator,
  AlertRuleRecord,
  AlertSeverity,
  ChannelRecord,
  FaultState,
  PortType,
  ReportBucket,
  ReportResponse,
  ScheduleAction,
  ScheduleRecord,
  TariffConfig,
} from "./types.js";

export class SmartPlugDB {
  private db: DatabaseSync;

  constructor(dbPath: string) {
    if (dbPath !== ":memory:") {
      fs.mkdirSync(path.dirname(dbPath), { recursive: true });
    }
    this.db = new DatabaseSync(dbPath);
    this.db.exec("PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON;");
    this.initSchema();
    this.seedDefaults();
  }

  close(): void {
    this.db.close();
  }

  private initSchema(): void {
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS channels (
        id INTEGER PRIMARY KEY,
        code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        port_type TEXT NOT NULL,
        device_label TEXT NOT NULL,
        is_on INTEGER NOT NULL DEFAULT 1,
        fault_state TEXT NOT NULL DEFAULT 'NONE',
        max_current_a REAL NOT NULL DEFAULT 3.0,
        standby_enabled INTEGER NOT NULL DEFAULT 1,
        standby_threshold_w REAL NOT NULL DEFAULT 0.5,
        standby_duration_sec INTEGER NOT NULL DEFAULT 600,
        standby_elapsed_sec INTEGER NOT NULL DEFAULT 0,
        voltage_v REAL NOT NULL DEFAULT 0.0,
        current_a REAL NOT NULL DEFAULT 0.0,
        power_w REAL NOT NULL DEFAULT 0.0,
        today_wh REAL NOT NULL DEFAULT 0.0,
        total_wh REAL NOT NULL DEFAULT 0.0,
        updated_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS energy_hourly (
        bucket_date TEXT NOT NULL,
        hour INTEGER NOT NULL,
        channel_id INTEGER NOT NULL,
        energy_kwh REAL NOT NULL DEFAULT 0.0,
        PRIMARY KEY (bucket_date, hour, channel_id)
      );

      CREATE TABLE IF NOT EXISTS tariff_config (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        currency TEXT NOT NULL,
        mode TEXT NOT NULL,
        flat_rate REAL NOT NULL,
        peak_rate REAL NOT NULL,
        shoulder_rate REAL NOT NULL,
        valley_rate REAL NOT NULL,
        peak_hours_json TEXT NOT NULL,
        valley_hours_json TEXT NOT NULL,
        updated_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS schedules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        channel_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        cron_expr TEXT NOT NULL,
        action TEXT NOT NULL,
        enabled INTEGER NOT NULL DEFAULT 1,
        last_run_at TEXT,
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS alert_rules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        channel_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        metric TEXT NOT NULL,
        operator TEXT NOT NULL,
        threshold_value REAL NOT NULL,
        auto_cutoff INTEGER NOT NULL DEFAULT 0,
        enabled INTEGER NOT NULL DEFAULT 1,
        last_triggered_at TEXT,
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS alert_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        rule_id INTEGER,
        channel_id INTEGER NOT NULL,
        severity TEXT NOT NULL,
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        measured_value REAL NOT NULL,
        acknowledged INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
      );
    `);
  }

  private seedDefaults(): void {
    const nowIso = new Date().toISOString();

    const chCountRow = this.db.prepare("SELECT COUNT(*) AS cnt FROM channels").get();
    if (Number(chCountRow?.cnt ?? 0) === 0) {
      const insertCh = this.db.prepare(`
        INSERT INTO channels (
          id, code, name, port_type, device_label, is_on, fault_state, max_current_a,
          standby_enabled, standby_threshold_w, standby_duration_sec, standby_elapsed_sec,
          voltage_v, current_a, power_w, today_wh, total_wh, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, 'NONE', ?, ?, 0.5, 600, 0, ?, ?, ?, ?, ?, ?)
      `);
      // 4 realistic desk devices matching Phase 1: PD01, PD02 (USB-C PD), DC03, DC04 (DC 5.5x2.1)
      insertCh.run(1, "PD 01", "USB-C PD 01", "USB-C PD", "Workstation Laptop", 1, 3.0, 1, 20.0, 0.94, 18.8, 224.5, 6840.2, nowIso);
      insertCh.run(2, "PD 02", "USB-C PD 02", "USB-C PD", "4K Portable Monitor", 1, 3.0, 1, 15.0, 0.72, 10.8, 118.4, 3520.8, nowIso);
      insertCh.run(3, "DC 03", "DC 03", "DC 5.5x2.1", "OpenWrt Router & NAS", 1, 3.0, 0, 12.0, 0.75, 9.0, 214.0, 6410.5, nowIso);
      insertCh.run(4, "DC 04", "DC 04", "DC 5.5x2.1", "Desk Lamp & Dev Kit", 1, 2.5, 1, 12.0, 0.03, 0.36, 48.2, 1540.1, nowIso);
    }

    const tariffRow = this.db.prepare("SELECT COUNT(*) AS cnt FROM tariff_config").get();
    if (Number(tariffRow?.cnt ?? 0) === 0) {
      const def = defaultTariffConfig();
      this.db
        .prepare(
          `INSERT INTO tariff_config (id, currency, mode, flat_rate, peak_rate, shoulder_rate, valley_rate, peak_hours_json, valley_hours_json, updated_at)
           VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
        )
        .run(
          def.currency,
          def.mode,
          def.flat_rate,
          def.peak_rate,
          def.shoulder_rate,
          def.valley_rate,
          JSON.stringify(def.peak_hours),
          JSON.stringify(def.valley_hours),
          nowIso
        );
    }

    const schedRow = this.db.prepare("SELECT COUNT(*) AS cnt FROM schedules").get();
    if (Number(schedRow?.cnt ?? 0) === 0) {
      const insSched = this.db.prepare(
        "INSERT INTO schedules (channel_id, name, cron_expr, action, enabled, created_at) VALUES (?, ?, ?, ?, 1, ?)"
      );
      insSched.run(1, "Workday Morning Power On", "30 8 * * 1-5", "ON", nowIso);
      insSched.run(2, "Late Night Monitor Off", "30 23 * * *", "OFF", nowIso);
      insSched.run(4, "Desk Lamp Evening Auto-On", "0 19 * * *", "ON", nowIso);
    }

    const ruleRow = this.db.prepare("SELECT COUNT(*) AS cnt FROM alert_rules").get();
    if (Number(ruleRow?.cnt ?? 0) === 0) {
      const insRule = this.db.prepare(
        "INSERT INTO alert_rules (channel_id, name, metric, operator, threshold_value, auto_cutoff, enabled, created_at) VALUES (?, ?, ?, ?, ?, ?, 1, ?)"
      );
      insRule.run(0, "Strip Total High Load Warning", "power_w", "gt", 85.0, 0, nowIso);
      insRule.run(1, "PD 01 Over-Power Guard", "power_w", "gt", 55.0, 1, nowIso);
      insRule.run(3, "Router Brownout Watch", "voltage_v", "lt", 10.8, 0, nowIso);
    }

    const evtRow = this.db.prepare("SELECT COUNT(*) AS cnt FROM alert_events").get();
    if (Number(evtRow?.cnt ?? 0) === 0) {
      this.db
        .prepare(
          "INSERT INTO alert_events (rule_id, channel_id, severity, title, message, measured_value, acknowledged, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
        )
        .run(
          null,
          4,
          "info",
          "Standby Auto-Cutoff Active",
          "DC 04 (Desk Lamp & Dev Kit) idling below 0.5W — countdown to 10-minute auto-cutoff armed.",
          0.36,
          0,
          nowIso
        );
    }

    const histRow = this.db.prepare("SELECT COUNT(*) AS cnt FROM energy_hourly").get();
    if (Number(histRow?.cnt ?? 0) === 0) {
      this.seedHistoricalEnergy();
    }

    const setRow = this.db.prepare("SELECT COUNT(*) AS cnt FROM settings").get();
    if (Number(setRow?.cnt ?? 0) === 0) {
      const insSet = this.db.prepare("INSERT INTO settings (key, value) VALUES (?, ?)");
      insSet.run("simulator_enabled", "true");
      insSet.run("device_id", "smartplug-04");
      insSet.run("mqtt_broker", "mqtt://127.0.0.1:1883");
      insSet.run("mqtt_base_topic", "smartplug");
      insSet.run("ha_discovery_prefix", "homeassistant");
    }
  }

  private seedHistoricalEnergy(): void {
    const ins = this.db.prepare(
      "INSERT OR REPLACE INTO energy_hourly (bucket_date, hour, channel_id, energy_kwh) VALUES (?, ?, ?, ?)"
    );
    const now = new Date();
    this.db.exec("BEGIN");
    try {
      for (let dayOffset = 29; dayOffset >= 0; dayOffset--) {
        const d = new Date(now.getTime() - dayOffset * 86400_000);
        const dateStr = formatDateKey(d);
        const isWeekend = d.getDay() === 0 || d.getDay() === 6;
        const maxHour = dayOffset === 0 ? now.getHours() : 23;

        for (let h = 0; h <= maxHour; h++) {
          const wave = Math.sin((dayOffset * 1.7 + h * 0.45)) * 0.08 + 1.0;
          // Ch1 Laptop: active daytime/evening work hours
          const ch1Active = h >= 9 && h <= 22 ? (isWeekend ? 0.015 : 0.024) : 0.002;
          // Ch2 4K Monitor: follows work hours
          const ch2Active = h >= 9 && h <= 22 ? (isWeekend ? 0.008 : 0.013) : 0.0;
          // Ch3 Router & NAS: 24/7 steady load
          const ch3Active = 0.0092;
          // Ch4 Desk Lamp & Dev Kit: evening usage
          const ch4Active = h >= 19 && h <= 23 ? 0.0085 : (h >= 13 && h <= 16 ? 0.004 : 0.0003);

          ins.run(dateStr, h, 1, Number((ch1Active * wave).toFixed(4)));
          ins.run(dateStr, h, 2, Number((ch2Active * wave).toFixed(4)));
          ins.run(dateStr, h, 3, Number((ch3Active * (0.96 + (h % 5) * 0.02)).toFixed(4)));
          ins.run(dateStr, h, 4, Number((ch4Active * wave).toFixed(4)));
        }
      }
      this.db.exec("COMMIT");
    } catch (err) {
      this.db.exec("ROLLBACK");
      throw err;
    }
  }

  getChannels(): ChannelRecord[] {
    const rows = this.db.prepare("SELECT * FROM channels ORDER BY id ASC").all();
    return rows.map(mapChannelRow);
  }

  getChannel(id: number): ChannelRecord | null {
    const row = this.db.prepare("SELECT * FROM channels WHERE id = ?").get(id);
    return row ? mapChannelRow(row) : null;
  }

  setChannelToggle(id: number, isOn: boolean, clearFault = false): ChannelRecord | null {
    const existing = this.getChannel(id);
    if (!existing) return null;
    if (existing.fault_state !== "NONE" && existing.fault_state !== "STANDBY_CUTOFF" && !clearFault && isOn) {
      throw new Error(`Channel ${id} has latched fault ${existing.fault_state}; pass clear_fault=true first`);
    }
    const nextFault: FaultState =
      clearFault || (isOn && existing.fault_state === "STANDBY_CUTOFF") ? "NONE" : existing.fault_state;
    const nowIso = new Date().toISOString();
    this.db
      .prepare(
        `UPDATE channels
         SET is_on = ?, fault_state = ?, standby_elapsed_sec = 0,
             current_a = CASE WHEN ? = 0 THEN 0.0 ELSE current_a END,
             power_w = CASE WHEN ? = 0 THEN 0.0 ELSE power_w END,
             updated_at = ?
         WHERE id = ?`
      )
      .run(isOn ? 1 : 0, nextFault, isOn ? 1 : 0, isOn ? 1 : 0, nowIso, id);
    return this.getChannel(id);
  }

  updateChannelConfig(
    id: number,
    patch: Partial<{
      device_label: string;
      max_current_a: number;
      standby_enabled: boolean;
      standby_threshold_w: number;
      standby_duration_sec: number;
    }>
  ): ChannelRecord | null {
    const existing = this.getChannel(id);
    if (!existing) return null;
    const nowIso = new Date().toISOString();
    this.db
      .prepare(
        `UPDATE channels
         SET device_label = ?, max_current_a = ?, standby_enabled = ?,
             standby_threshold_w = ?, standby_duration_sec = ?, updated_at = ?
         WHERE id = ?`
      )
      .run(
        patch.device_label ?? existing.device_label,
        patch.max_current_a ?? existing.max_current_a,
        (patch.standby_enabled ?? existing.standby_enabled) ? 1 : 0,
        patch.standby_threshold_w ?? existing.standby_threshold_w,
        patch.standby_duration_sec ?? existing.standby_duration_sec,
        nowIso,
        id
      );
    return this.getChannel(id);
  }

  updateChannelTelemetry(
    id: number,
    voltageV: number,
    currentA: number,
    powerW: number,
    deltaWh: number,
    standbyElapsedSec: number,
    isOn: boolean,
    faultState: FaultState
  ): void {
    const now = new Date();
    const nowIso = now.toISOString();
    this.db
      .prepare(
        `UPDATE channels
         SET is_on = ?, fault_state = ?, voltage_v = ?, current_a = ?, power_w = ?,
             standby_elapsed_sec = ?, today_wh = today_wh + ?, total_wh = total_wh + ?, updated_at = ?
         WHERE id = ?`
      )
      .run(
        isOn ? 1 : 0,
        faultState,
        Number(voltageV.toFixed(2)),
        Number(currentA.toFixed(3)),
        Number(powerW.toFixed(2)),
        standbyElapsedSec,
        deltaWh,
        deltaWh,
        nowIso,
        id
      );

    if (deltaWh > 0) {
      const dateKey = formatDateKey(now);
      const hour = now.getHours();
      this.db
        .prepare(
          `INSERT INTO energy_hourly (bucket_date, hour, channel_id, energy_kwh)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(bucket_date, hour, channel_id)
           DO UPDATE SET energy_kwh = energy_kwh + excluded.energy_kwh`
        )
        .run(dateKey, hour, id, deltaWh / 1000.0);
    }
  }

  getTariff(): TariffConfig {
    const row = this.db.prepare("SELECT * FROM tariff_config WHERE id = 1").get();
    if (!row) return defaultTariffConfig();
    return {
      currency: String(row.currency),
      mode: row.mode === "flat" ? "flat" : "tou",
      flat_rate: Number(row.flat_rate),
      peak_rate: Number(row.peak_rate),
      shoulder_rate: Number(row.shoulder_rate),
      valley_rate: Number(row.valley_rate),
      peak_hours: JSON.parse(String(row.peak_hours_json)) as number[],
      valley_hours: JSON.parse(String(row.valley_hours_json)) as number[],
      updated_at: String(row.updated_at),
    };
  }

  updateTariff(patch: Partial<TariffConfig>): TariffConfig {
    const cur = this.getTariff();
    const next: TariffConfig = {
      currency: patch.currency ?? cur.currency,
      mode: patch.mode ?? cur.mode,
      flat_rate: patch.flat_rate ?? cur.flat_rate,
      peak_rate: patch.peak_rate ?? cur.peak_rate,
      shoulder_rate: patch.shoulder_rate ?? cur.shoulder_rate,
      valley_rate: patch.valley_rate ?? cur.valley_rate,
      peak_hours: patch.peak_hours ?? cur.peak_hours,
      valley_hours: patch.valley_hours ?? cur.valley_hours,
      updated_at: new Date().toISOString(),
    };
    this.db
      .prepare(
        `UPDATE tariff_config
         SET currency = ?, mode = ?, flat_rate = ?, peak_rate = ?, shoulder_rate = ?, valley_rate = ?,
             peak_hours_json = ?, valley_hours_json = ?, updated_at = ?
         WHERE id = 1`
      )
      .run(
        next.currency,
        next.mode,
        next.flat_rate,
        next.peak_rate,
        next.shoulder_rate,
        next.valley_rate,
        JSON.stringify(next.peak_hours),
        JSON.stringify(next.valley_hours),
        next.updated_at
      );
    return next;
  }

  getReport(range: "day" | "week" | "month"): ReportResponse {
    const tariff = this.getTariff();
    const now = new Date();
    const buckets: ReportBucket[] = [];
    let peakKwh = 0;
    let shoulderKwh = 0;
    let valleyKwh = 0;
    let totalKwh = 0;
    let totalCost = 0;

    if (range === "day") {
      // Rolling last 24 hours so all 24 hourly buckets & TOU tiers are always populated
      const slots: Array<{ dateKey: string; hour: number }> = [];
      for (let back = 23; back >= 0; back--) {
        const dt = new Date(now.getTime() - back * 3600_000);
        slots.push({ dateKey: formatDateKey(dt), hour: dt.getHours() });
      }
      const earliestDate = slots[0].dateKey;
      const rows = this.db
        .prepare("SELECT bucket_date, hour, channel_id, energy_kwh FROM energy_hourly WHERE bucket_date >= ?")
        .all(earliestDate);
      const byKey = new Map<string, [number, number, number, number]>();
      for (const s of slots) {
        byKey.set(`${s.dateKey}T${String(s.hour).padStart(2, "0")}`, [0, 0, 0, 0]);
      }
      for (const r of rows) {
        const k = `${String(r.bucket_date)}T${String(Number(r.hour)).padStart(2, "0")}`;
        const cid = Number(r.channel_id);
        const val = Number(r.energy_kwh);
        const arr = byKey.get(k);
        if (arr && cid >= 1 && cid <= 4) arr[cid - 1] += val;
      }
      for (const s of slots) {
        const k = `${s.dateKey}T${String(s.hour).padStart(2, "0")}`;
        const [c1, c2, c3, c4] = byKey.get(k) ?? [0, 0, 0, 0];
        const sum = c1 + c2 + c3 + c4;
        const tier = classifyHourTier(s.hour, tariff);
        const rate = rateForHour(s.hour, tariff);
        const cost = sum * rate;
        if (tier === "peak") peakKwh += sum;
        else if (tier === "valley") valleyKwh += sum;
        else shoulderKwh += sum;
        totalKwh += sum;
        totalCost += cost;
        buckets.push({
          label: `${String(s.hour).padStart(2, "0")}:00`,
          bucket_key: k,
          tier,
          ch1_kwh: round4(c1),
          ch2_kwh: round4(c2),
          ch3_kwh: round4(c3),
          ch4_kwh: round4(c4),
          total_kwh: round4(sum),
          cost: round4(cost),
        });
      }
    } else {
      const days = range === "week" ? 7 : 30;
      const startDate = new Date(now.getTime() - (days - 1) * 86400_000);
      const startKey = formatDateKey(startDate);
      const rows = this.db
        .prepare("SELECT bucket_date, hour, channel_id, energy_kwh FROM energy_hourly WHERE bucket_date >= ?")
        .all(startKey);

      const dayMap = new Map<string, { ch: [number, number, number, number]; cost: number }>();
      for (let i = days - 1; i >= 0; i--) {
        const d = new Date(now.getTime() - i * 86400_000);
        dayMap.set(formatDateKey(d), { ch: [0, 0, 0, 0], cost: 0 });
      }
      for (const r of rows) {
        const dk = String(r.bucket_date);
        const entry = dayMap.get(dk);
        if (!entry) continue;
        const h = Number(r.hour);
        const cid = Number(r.channel_id);
        const kwh = Number(r.energy_kwh);
        if (cid >= 1 && cid <= 4) entry.ch[cid - 1] += kwh;
        const tier = classifyHourTier(h, tariff);
        const rate = rateForHour(h, tariff);
        entry.cost += kwh * rate;
        if (tier === "peak") peakKwh += kwh;
        else if (tier === "valley") valleyKwh += kwh;
        else shoulderKwh += kwh;
      }

      for (const [dk, entry] of dayMap.entries()) {
        const [c1, c2, c3, c4] = entry.ch;
        const sum = c1 + c2 + c3 + c4;
        totalKwh += sum;
        totalCost += entry.cost;
        buckets.push({
          label: dk.slice(5), // MM-DD
          bucket_key: dk,
          tier: "mixed",
          ch1_kwh: round4(c1),
          ch2_kwh: round4(c2),
          ch3_kwh: round4(c3),
          ch4_kwh: round4(c4),
          total_kwh: round4(sum),
          cost: round4(entry.cost),
        });
      }
    }

    return {
      range,
      currency: tariff.currency,
      total_kwh: round4(totalKwh),
      total_cost: round4(totalCost),
      peak_kwh: round4(peakKwh),
      shoulder_kwh: round4(shoulderKwh),
      valley_kwh: round4(valleyKwh),
      buckets,
    };
  }

  getSchedules(): ScheduleRecord[] {
    return this.db
      .prepare("SELECT * FROM schedules ORDER BY id DESC")
      .all()
      .map(mapScheduleRow);
  }

  createSchedule(input: { channel_id: number; name: string; cron_expr: string; action: ScheduleAction }): ScheduleRecord {
    const nowIso = new Date().toISOString();
    const res = this.db
      .prepare(
        "INSERT INTO schedules (channel_id, name, cron_expr, action, enabled, created_at) VALUES (?, ?, ?, ?, 1, ?)"
      )
      .run(input.channel_id, input.name, input.cron_expr, input.action, nowIso);
    const row = this.db.prepare("SELECT * FROM schedules WHERE id = ?").get(Number(res.lastInsertRowid));
    return mapScheduleRow(row!);
  }

  updateSchedule(id: number, patch: Partial<{ enabled: boolean; cron_expr: string; name: string; action: ScheduleAction; last_run_at: string }>): ScheduleRecord | null {
    const row = this.db.prepare("SELECT * FROM schedules WHERE id = ?").get(id);
    if (!row) return null;
    const cur = mapScheduleRow(row);
    this.db
      .prepare("UPDATE schedules SET name = ?, cron_expr = ?, action = ?, enabled = ?, last_run_at = ? WHERE id = ?")
      .run(
        patch.name ?? cur.name,
        patch.cron_expr ?? cur.cron_expr,
        patch.action ?? cur.action,
        (patch.enabled ?? cur.enabled) ? 1 : 0,
        patch.last_run_at ?? cur.last_run_at,
        id
      );
    const updated = this.db.prepare("SELECT * FROM schedules WHERE id = ?").get(id);
    return updated ? mapScheduleRow(updated) : null;
  }

  deleteSchedule(id: number): boolean {
    const res = this.db.prepare("DELETE FROM schedules WHERE id = ?").run(id);
    return res.changes > 0;
  }

  getAlertRules(): AlertRuleRecord[] {
    return this.db
      .prepare("SELECT * FROM alert_rules ORDER BY id DESC")
      .all()
      .map(mapAlertRuleRow);
  }

  createAlertRule(input: {
    channel_id: number;
    name: string;
    metric: AlertMetric;
    operator: AlertOperator;
    threshold_value: number;
    auto_cutoff: boolean;
  }): AlertRuleRecord {
    const nowIso = new Date().toISOString();
    const res = this.db
      .prepare(
        "INSERT INTO alert_rules (channel_id, name, metric, operator, threshold_value, auto_cutoff, enabled, created_at) VALUES (?, ?, ?, ?, ?, ?, 1, ?)"
      )
      .run(
        input.channel_id,
        input.name,
        input.metric,
        input.operator,
        input.threshold_value,
        input.auto_cutoff ? 1 : 0,
        nowIso
      );
    const row = this.db.prepare("SELECT * FROM alert_rules WHERE id = ?").get(Number(res.lastInsertRowid));
    return mapAlertRuleRow(row!);
  }

  updateAlertRule(id: number, patch: Partial<{ enabled: boolean; threshold_value: number; auto_cutoff: boolean; last_triggered_at: string }>): AlertRuleRecord | null {
    const row = this.db.prepare("SELECT * FROM alert_rules WHERE id = ?").get(id);
    if (!row) return null;
    const cur = mapAlertRuleRow(row);
    this.db
      .prepare("UPDATE alert_rules SET enabled = ?, threshold_value = ?, auto_cutoff = ?, last_triggered_at = ? WHERE id = ?")
      .run(
        (patch.enabled ?? cur.enabled) ? 1 : 0,
        patch.threshold_value ?? cur.threshold_value,
        (patch.auto_cutoff ?? cur.auto_cutoff) ? 1 : 0,
        patch.last_triggered_at ?? cur.last_triggered_at,
        id
      );
    const updated = this.db.prepare("SELECT * FROM alert_rules WHERE id = ?").get(id);
    return updated ? mapAlertRuleRow(updated) : null;
  }

  deleteAlertRule(id: number): boolean {
    const res = this.db.prepare("DELETE FROM alert_rules WHERE id = ?").run(id);
    return res.changes > 0;
  }

  getAlertEvents(limit = 40): AlertEventRecord[] {
    return this.db
      .prepare("SELECT * FROM alert_events ORDER BY id DESC LIMIT ?")
      .all(limit)
      .map(mapAlertEventRow);
  }

  createAlertEvent(input: {
    rule_id: number | null;
    channel_id: number;
    severity: AlertSeverity;
    title: string;
    message: string;
    measured_value: number;
  }): AlertEventRecord {
    const nowIso = new Date().toISOString();
    const res = this.db
      .prepare(
        "INSERT INTO alert_events (rule_id, channel_id, severity, title, message, measured_value, acknowledged, created_at) VALUES (?, ?, ?, ?, ?, ?, 0, ?)"
      )
      .run(
        input.rule_id,
        input.channel_id,
        input.severity,
        input.title,
        input.message,
        Number(input.measured_value.toFixed(2)),
        nowIso
      );
    const row = this.db.prepare("SELECT * FROM alert_events WHERE id = ?").get(Number(res.lastInsertRowid));
    return mapAlertEventRow(row!);
  }

  acknowledgeAlertEvent(id: number): boolean {
    const res = this.db.prepare("UPDATE alert_events SET acknowledged = 1 WHERE id = ?").run(id);
    return res.changes > 0;
  }

  getSetting(key: string, fallback = ""): string {
    const row = this.db.prepare("SELECT value FROM settings WHERE key = ?").get(key);
    return row ? String(row.value) : fallback;
  }

  setSetting(key: string, value: string): void {
    this.db
      .prepare("INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value")
      .run(key, value);
  }
}

function round4(n: number): number {
  return Number(n.toFixed(4));
}

export function formatDateKey(d: Date): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function mapChannelRow(r: Record<string, unknown>): ChannelRecord {
  return {
    id: Number(r.id),
    code: String(r.code),
    name: String(r.name),
    port_type: String(r.port_type) as PortType,
    device_label: String(r.device_label),
    is_on: Number(r.is_on) === 1,
    fault_state: String(r.fault_state) as FaultState,
    max_current_a: Number(r.max_current_a),
    standby_enabled: Number(r.standby_enabled) === 1,
    standby_threshold_w: Number(r.standby_threshold_w),
    standby_duration_sec: Number(r.standby_duration_sec),
    standby_elapsed_sec: Number(r.standby_elapsed_sec),
    voltage_v: Number(r.voltage_v),
    current_a: Number(r.current_a),
    power_w: Number(r.power_w),
    today_wh: Number(r.today_wh),
    total_wh: Number(r.total_wh),
    updated_at: String(r.updated_at),
  };
}

function mapScheduleRow(r: Record<string, unknown>): ScheduleRecord {
  return {
    id: Number(r.id),
    channel_id: Number(r.channel_id),
    name: String(r.name),
    cron_expr: String(r.cron_expr),
    action: String(r.action) as ScheduleAction,
    enabled: Number(r.enabled) === 1,
    last_run_at: r.last_run_at ? String(r.last_run_at) : null,
    created_at: String(r.created_at),
  };
}

function mapAlertRuleRow(r: Record<string, unknown>): AlertRuleRecord {
  return {
    id: Number(r.id),
    channel_id: Number(r.channel_id),
    name: String(r.name),
    metric: String(r.metric) as AlertMetric,
    operator: String(r.operator) as AlertOperator,
    threshold_value: Number(r.threshold_value),
    auto_cutoff: Number(r.auto_cutoff) === 1,
    enabled: Number(r.enabled) === 1,
    last_triggered_at: r.last_triggered_at ? String(r.last_triggered_at) : null,
    created_at: String(r.created_at),
  };
}

function mapAlertEventRow(r: Record<string, unknown>): AlertEventRecord {
  return {
    id: Number(r.id),
    rule_id: r.rule_id !== null && r.rule_id !== undefined ? Number(r.rule_id) : null,
    channel_id: Number(r.channel_id),
    severity: String(r.severity) as AlertSeverity,
    title: String(r.title),
    message: String(r.message),
    measured_value: Number(r.measured_value),
    acknowledged: Number(r.acknowledged) === 1,
    created_at: String(r.created_at),
  };
}
