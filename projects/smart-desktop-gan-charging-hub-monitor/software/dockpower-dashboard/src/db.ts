import { DatabaseSync } from 'node:sqlite';
import fs from 'node:fs';
import path from 'node:path';
import type {
  AllocationMode,
  NotificationRecord,
  PortId,
  PortPolicy,
  SimPreset,
  SystemConfig,
  TelemetrySnapshot,
} from './types.js';

const DEFAULT_CONFIG: SystemConfig = {
  mode: 'ai_dynamic',
  priorityPort: 'C1',
  stage1TempC: 65,
  stage2TempC: 75,
  criticalTempC: 85,
  webhookUrl: '',
  webhookEnabled: false,
  browserNotifyEnabled: true,
  simEnabled: true,
  simPreset: 'office_4dev',
  simSpeed: 1,
};

const DEFAULT_PORTS: PortPolicy[] = [
  { portId: 'C1', label: 'MacBook Pro 16"', enabled: true, maxPowerW: 100, batteryProtectCutoff: false },
  { portId: 'C2', label: 'iPhone 16 Pro', enabled: true, maxPowerW: 45, batteryProtectCutoff: false },
  { portId: 'C3', label: 'iPad Air M3', enabled: true, maxPowerW: 30, batteryProtectCutoff: false },
  { portId: 'C4', label: 'Earbuds & Watch', enabled: true, maxPowerW: 15, batteryProtectCutoff: false },
];

export class DockPowerDb {
  private db: DatabaseSync;

  constructor(dbPath: string) {
    if (dbPath !== ':memory:') {
      fs.mkdirSync(path.dirname(dbPath), { recursive: true });
    }
    this.db = new DatabaseSync(dbPath);
    this.db.exec('PRAGMA journal_mode = WAL;');
    this.db.exec('PRAGMA synchronous = NORMAL;');
    this.initSchema();
  }

  private initSchema(): void {
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS system_config (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        mode TEXT NOT NULL,
        priority_port TEXT NOT NULL,
        stage1_temp_c REAL NOT NULL,
        stage2_temp_c REAL NOT NULL,
        critical_temp_c REAL NOT NULL,
        webhook_url TEXT NOT NULL,
        webhook_enabled INTEGER NOT NULL,
        browser_notify_enabled INTEGER NOT NULL,
        sim_enabled INTEGER NOT NULL,
        sim_preset TEXT NOT NULL,
        sim_speed REAL NOT NULL
      );

      CREATE TABLE IF NOT EXISTS port_policies (
        port_id TEXT PRIMARY KEY,
        label TEXT NOT NULL,
        enabled INTEGER NOT NULL,
        max_power_w REAL NOT NULL,
        battery_protect_cutoff INTEGER NOT NULL
      );

      CREATE TABLE IF NOT EXISTS telemetry_samples (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts INTEGER NOT NULL,
        source TEXT NOT NULL,
        input_voltage_v REAL NOT NULL,
        total_power_w REAL NOT NULL,
        effective_budget_w REAL NOT NULL,
        mode TEXT NOT NULL,
        temp_ab_c REAL NOT NULL,
        temp_cd_c REAL NOT NULL,
        fan_pwm_pct REAL NOT NULL,
        fan_rpm INTEGER NOT NULL,
        thermal_stage TEXT NOT NULL,
        ports_json TEXT NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_telemetry_ts ON telemetry_samples(ts DESC);

      CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts INTEGER NOT NULL,
        level TEXT NOT NULL,
        port_id TEXT,
        event_type TEXT NOT NULL,
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        webhook_status TEXT NOT NULL,
        acknowledged INTEGER NOT NULL DEFAULT 0
      );
    `);

    const cfgRow = this.db.prepare('SELECT id FROM system_config WHERE id = 1').get();
    if (!cfgRow) {
      this.db
        .prepare(
          `INSERT INTO system_config
           (id, mode, priority_port, stage1_temp_c, stage2_temp_c, critical_temp_c,
            webhook_url, webhook_enabled, browser_notify_enabled, sim_enabled, sim_preset, sim_speed)
           VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
        )
        .run(
          DEFAULT_CONFIG.mode,
          DEFAULT_CONFIG.priorityPort,
          DEFAULT_CONFIG.stage1TempC,
          DEFAULT_CONFIG.stage2TempC,
          DEFAULT_CONFIG.criticalTempC,
          DEFAULT_CONFIG.webhookUrl,
          DEFAULT_CONFIG.webhookEnabled ? 1 : 0,
          DEFAULT_CONFIG.browserNotifyEnabled ? 1 : 0,
          DEFAULT_CONFIG.simEnabled ? 1 : 0,
          DEFAULT_CONFIG.simPreset,
          DEFAULT_CONFIG.simSpeed,
        );
    }

    const insertPort = this.db.prepare(
      `INSERT OR IGNORE INTO port_policies (port_id, label, enabled, max_power_w, battery_protect_cutoff)
       VALUES (?, ?, ?, ?, ?)`,
    );
    for (const p of DEFAULT_PORTS) {
      insertPort.run(p.portId, p.label, p.enabled ? 1 : 0, p.maxPowerW, p.batteryProtectCutoff ? 1 : 0);
    }
  }

  getConfig(): SystemConfig {
    const r = this.db.prepare('SELECT * FROM system_config WHERE id = 1').get() as Record<string, unknown>;
    return {
      mode: r.mode as AllocationMode,
      priorityPort: r.priority_port as PortId,
      stage1TempC: Number(r.stage1_temp_c),
      stage2TempC: Number(r.stage2_temp_c),
      criticalTempC: Number(r.critical_temp_c),
      webhookUrl: String(r.webhook_url),
      webhookEnabled: Boolean(r.webhook_enabled),
      browserNotifyEnabled: Boolean(r.browser_notify_enabled),
      simEnabled: Boolean(r.sim_enabled),
      simPreset: r.sim_preset as SimPreset,
      simSpeed: Number(r.sim_speed),
    };
  }

  updateConfig(patch: Partial<SystemConfig>): SystemConfig {
    const cur = this.getConfig();
    const next: SystemConfig = { ...cur, ...patch };
    this.db
      .prepare(
        `UPDATE system_config SET
          mode = ?, priority_port = ?, stage1_temp_c = ?, stage2_temp_c = ?, critical_temp_c = ?,
          webhook_url = ?, webhook_enabled = ?, browser_notify_enabled = ?,
          sim_enabled = ?, sim_preset = ?, sim_speed = ?
         WHERE id = 1`,
      )
      .run(
        next.mode,
        next.priorityPort,
        next.stage1TempC,
        next.stage2TempC,
        next.criticalTempC,
        next.webhookUrl,
        next.webhookEnabled ? 1 : 0,
        next.browserNotifyEnabled ? 1 : 0,
        next.simEnabled ? 1 : 0,
        next.simPreset,
        next.simSpeed,
      );
    return next;
  }

  getPortPolicies(): PortPolicy[] {
    const rows = this.db.prepare('SELECT * FROM port_policies ORDER BY port_id ASC').all();
    return rows.map((r) => ({
      portId: r.port_id as PortId,
      label: String(r.label),
      enabled: Boolean(r.enabled),
      maxPowerW: Number(r.max_power_w),
      batteryProtectCutoff: Boolean(r.battery_protect_cutoff),
    }));
  }

  updatePortPolicy(portId: PortId, patch: Partial<Omit<PortPolicy, 'portId'>>): PortPolicy {
    const existing = this.getPortPolicies().find((p) => p.portId === portId);
    if (!existing) throw new Error(`Unknown port: ${portId}`);
    const next: PortPolicy = {
      ...existing,
      ...patch,
      maxPowerW: Math.max(5, Math.min(100, Math.round(Number(patch.maxPowerW ?? existing.maxPowerW)))),
    };
    this.db
      .prepare(
        `UPDATE port_policies
         SET label = ?, enabled = ?, max_power_w = ?, battery_protect_cutoff = ?
         WHERE port_id = ?`,
      )
      .run(
        next.label.slice(0, 40),
        next.enabled ? 1 : 0,
        next.maxPowerW,
        next.batteryProtectCutoff ? 1 : 0,
        portId,
      );
    return next;
  }

  insertTelemetry(snap: TelemetrySnapshot): void {
    this.db
      .prepare(
        `INSERT INTO telemetry_samples
         (ts, source, input_voltage_v, total_power_w, effective_budget_w, mode,
          temp_ab_c, temp_cd_c, fan_pwm_pct, fan_rpm, thermal_stage, ports_json)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      )
      .run(
        snap.ts,
        snap.source,
        snap.inputVoltageV,
        snap.totalPowerW,
        snap.effectiveBudgetW,
        snap.mode,
        snap.tempAbC,
        snap.tempCdC,
        snap.fanPwmPct,
        snap.fanRpm,
        snap.thermalStage,
        JSON.stringify(snap.ports),
      );

    // Keep DB compact: retain latest 2000 samples
    this.db.exec(
      'DELETE FROM telemetry_samples WHERE id NOT IN (SELECT id FROM telemetry_samples ORDER BY id DESC LIMIT 2000);',
    );
  }

  getHistory(limit = 120): TelemetrySnapshot[] {
    const capped = Math.max(10, Math.min(500, limit));
    const rows = this.db
      .prepare('SELECT * FROM telemetry_samples ORDER BY id DESC LIMIT ?')
      .all(capped)
      .reverse();

    return rows.map((r) => {
      const tempAbC = Number(r.temp_ab_c);
      const tempCdC = Number(r.temp_cd_c);
      return {
        ts: Number(r.ts),
        source: r.source as 'simulator' | 'esp32s3',
        inputVoltageV: Number(r.input_voltage_v),
        inputVoltageOk: Number(r.input_voltage_v) >= 21.5 && Number(r.input_voltage_v) <= 30.0,
        totalPowerW: Number(r.total_power_w),
        effectiveBudgetW: Number(r.effective_budget_w),
        mode: r.mode as AllocationMode,
        priorityPort: 'C1',
        tempAbC,
        tempCdC,
        maxTempC: Math.max(tempAbC, tempCdC),
        fanPwmPct: Number(r.fan_pwm_pct),
        fanRpm: Number(r.fan_rpm),
        thermalStage: r.thermal_stage as TelemetrySnapshot['thermalStage'],
        ntcFault: false,
        fanStallFault: false,
        ports: JSON.parse(String(r.ports_json)),
      };
    });
  }

  insertNotification(n: Omit<NotificationRecord, 'id' | 'acknowledged'>): NotificationRecord {
    const res = this.db
      .prepare(
        `INSERT INTO notifications (ts, level, port_id, event_type, title, message, webhook_status, acknowledged)
         VALUES (?, ?, ?, ?, ?, ?, ?, 0)`,
      )
      .run(n.ts, n.level, n.portId, n.eventType, n.title, n.message, n.webhookStatus);
    return {
      ...n,
      id: Number(res.lastInsertRowid),
      acknowledged: false,
    };
  }

  updateNotificationWebhookStatus(id: number, status: string): void {
    this.db.prepare('UPDATE notifications SET webhook_status = ? WHERE id = ?').run(status, id);
  }

  getNotifications(limit = 50): NotificationRecord[] {
    const rows = this.db.prepare('SELECT * FROM notifications ORDER BY id DESC LIMIT ?').all(limit);
    return rows.map((r) => ({
      id: Number(r.id),
      ts: Number(r.ts),
      level: r.level as NotificationRecord['level'],
      portId: (r.port_id as PortId | null) ?? null,
      eventType: r.event_type as NotificationRecord['eventType'],
      title: String(r.title),
      message: String(r.message),
      webhookStatus: String(r.webhook_status),
      acknowledged: Boolean(r.acknowledged),
    }));
  }

  acknowledgeAllNotifications(): number {
    const res = this.db.prepare('UPDATE notifications SET acknowledged = 1 WHERE acknowledged = 0').run();
    return Number(res.changes);
  }

  close(): void {
    this.db.close();
  }
}
