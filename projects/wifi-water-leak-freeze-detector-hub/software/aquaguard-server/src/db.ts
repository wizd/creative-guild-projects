import { mkdirSync } from "node:fs";
import { dirname } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { generateDeviceSecret } from "./crypto.js";
import type {
  AlertRow,
  AlertSeverity,
  AlertType,
  BatteryType,
  DeviceRecord,
  LeakSource,
  TelemetryRow,
  WebhookDeliveryRow,
  WebhookProvider,
  WebhookRow,
} from "./types.js";

export class AquaGuardDB {
  public readonly db: DatabaseSync;

  constructor(dbPath: string, seedDemo: boolean) {
    if (dbPath !== ":memory:") {
      mkdirSync(dirname(dbPath), { recursive: true });
    }
    this.db = new DatabaseSync(dbPath);
    this.db.exec("PRAGMA journal_mode = WAL;");
    this.db.exec("PRAGMA foreign_keys = ON;");
    this.migrate();
    if (seedDemo) {
      this.seedDemoIfEmpty();
    }
  }

  private migrate(): void {
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS devices (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        zone TEXT NOT NULL,
        room_label TEXT NOT NULL,
        x_pct REAL NOT NULL DEFAULT 50,
        y_pct REAL NOT NULL DEFAULT 50,
        battery_type TEXT NOT NULL DEFAULT '2xAAA',
        device_secret TEXT NOT NULL,
        fw_version TEXT NOT NULL DEFAULT '1.0.0-revB',
        heartbeat_interval_sec INTEGER NOT NULL DEFAULT 86400,
        offline_threshold_sec INTEGER NOT NULL DEFAULT 93600,
        freeze_threshold_c REAL NOT NULL DEFAULT 3.0,
        last_seen_at INTEGER,
        last_temp_c REAL,
        last_humidity_pct REAL,
        last_battery_mv INTEGER,
        last_battery_pct INTEGER,
        last_rssi_dbm INTEGER,
        leak_state INTEGER NOT NULL DEFAULT 0,
        leak_source TEXT NOT NULL DEFAULT 'none',
        muted_until INTEGER,
        created_at INTEGER NOT NULL
      );

      CREATE TABLE IF NOT EXISTS telemetry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_id TEXT NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
        event_type TEXT NOT NULL,
        wake_reason TEXT NOT NULL,
        wake_latency_ms INTEGER NOT NULL DEFAULT 0,
        leak_detected INTEGER NOT NULL DEFAULT 0,
        leak_source TEXT NOT NULL DEFAULT 'none',
        temp_c REAL NOT NULL,
        humidity_pct REAL NOT NULL,
        battery_mv INTEGER NOT NULL,
        battery_pct INTEGER NOT NULL,
        rssi_dbm INTEGER NOT NULL DEFAULT -60,
        recorded_at INTEGER NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_telemetry_device_time ON telemetry(device_id, recorded_at DESC);

      CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_id TEXT NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
        alert_type TEXT NOT NULL,
        severity TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'active',
        message TEXT NOT NULL,
        triggered_at INTEGER NOT NULL,
        acknowledged_at INTEGER,
        resolved_at INTEGER
      );

      CREATE INDEX IF NOT EXISTS idx_alerts_status_time ON alerts(status, triggered_at DESC);

      CREATE TABLE IF NOT EXISTS webhooks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        provider TEXT NOT NULL,
        url TEXT NOT NULL,
        config_json TEXT NOT NULL DEFAULT '{}',
        enabled INTEGER NOT NULL DEFAULT 1,
        created_at INTEGER NOT NULL
      );

      CREATE TABLE IF NOT EXISTS webhook_deliveries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        webhook_id INTEGER NOT NULL REFERENCES webhooks(id) ON DELETE CASCADE,
        alert_id INTEGER,
        provider TEXT NOT NULL,
        status_code INTEGER NOT NULL,
        success INTEGER NOT NULL,
        duration_ms INTEGER NOT NULL,
        response_excerpt TEXT NOT NULL DEFAULT '',
        created_at INTEGER NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_deliveries_time ON webhook_deliveries(created_at DESC);
    `);
  }

  private seedDemoIfEmpty(): void {
    const row = this.db.prepare("SELECT COUNT(*) AS cnt FROM devices").get() as { cnt: number };
    if (row.cnt > 0) return;

    const now = Math.floor(Date.now() / 1000);
    const demoDevices = [
      {
        id: "node-kitchen-01",
        name: "厨房水槽下柜探头",
        zone: "kitchen",
        room_label: "厨房水槽 · Kitchen Sink",
        x_pct: 25,
        y_pct: 31,
        battery_type: "2xAAA" as BatteryType,
        temp: 21.4,
        hum: 54.0,
        mv: 3030,
        pct: 94,
        rssi: -52,
      },
      {
        id: "node-laundry-01",
        name: "阳台洗衣机排水口探头",
        zone: "laundry",
        room_label: "洗衣机房 · Laundry Washer",
        x_pct: 74,
        y_pct: 29,
        battery_type: "2xAAA" as BatteryType,
        temp: 19.6,
        hum: 61.5,
        mv: 2970,
        pct: 88,
        rssi: -58,
      },
      {
        id: "node-bath-01",
        name: "主卫洗手台与角阀探头",
        zone: "bathroom",
        room_label: "主卫生间 · Master Bathroom",
        x_pct: 74,
        y_pct: 72,
        battery_type: "2xAAA" as BatteryType,
        temp: 22.8,
        hum: 68.0,
        mv: 2870,
        pct: 79,
        rssi: -63,
      },
      {
        id: "node-basement-01",
        name: "地下室总水阀与防冻探头",
        zone: "basement",
        room_label: "地下室水泵间 · Basement Valve",
        x_pct: 26,
        y_pct: 72,
        battery_type: "14500" as BatteryType,
        temp: 6.4,
        hum: 74.2,
        mv: 4110,
        pct: 91,
        rssi: -69,
      },
    ];

    const insertDev = this.db.prepare(`
      INSERT INTO devices (
        id, name, zone, room_label, x_pct, y_pct, battery_type, device_secret,
        fw_version, heartbeat_interval_sec, offline_threshold_sec, freeze_threshold_c,
        last_seen_at, last_temp_c, last_humidity_pct, last_battery_mv, last_battery_pct,
        last_rssi_dbm, leak_state, leak_source, created_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, '1.0.0-revB', 86400, 93600, 3.0, ?, ?, ?, ?, ?, ?, 0, 'none', ?)
    `);

    const insertTel = this.db.prepare(`
      INSERT INTO telemetry (
        device_id, event_type, wake_reason, wake_latency_ms, leak_detected, leak_source,
        temp_c, humidity_pct, battery_mv, battery_pct, rssi_dbm, recorded_at
      ) VALUES (?, 'heartbeat', 'heartbeat_timer', 14, 0, 'none', ?, ?, ?, ?, ?, ?)
    `);

    for (const d of demoDevices) {
      insertDev.run(
        d.id,
        d.name,
        d.zone,
        d.room_label,
        d.x_pct,
        d.y_pct,
        d.battery_type,
        generateDeviceSecret(),
        now - 1800,
        d.temp,
        d.hum,
        d.mv,
        d.pct,
        d.rssi,
        now - 86400 * 5
      );
      for (let i = 5; i >= 0; i--) {
        const ts = now - i * 14400;
        const deltaT = Math.sin(i * 1.1) * 0.6;
        insertTel.run(
          d.id,
          Number((d.temp + deltaT).toFixed(2)),
          Number((d.hum + Math.cos(i) * 2.0).toFixed(1)),
          d.mv + i * 2,
          d.pct,
          d.rssi,
          ts
        );
      }
    }
  }

  listDevices(): DeviceRecord[] {
    return this.db.prepare("SELECT * FROM devices ORDER BY created_at ASC, id ASC").all() as unknown as DeviceRecord[];
  }

  getDevice(id: string): DeviceRecord | undefined {
    return this.db.prepare("SELECT * FROM devices WHERE id = ?").get(id) as unknown as DeviceRecord | undefined;
  }

  createDevice(input: {
    id: string;
    name: string;
    zone: string;
    room_label: string;
    x_pct: number;
    y_pct: number;
    battery_type: BatteryType;
    freeze_threshold_c: number;
    offline_threshold_sec: number;
    device_secret?: string;
  }): DeviceRecord {
    const secret = input.device_secret || generateDeviceSecret();
    const now = Math.floor(Date.now() / 1000);
    this.db
      .prepare(`
        INSERT INTO devices (
          id, name, zone, room_label, x_pct, y_pct, battery_type, device_secret,
          freeze_threshold_c, offline_threshold_sec, last_seen_at, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
      `)
      .run(
        input.id,
        input.name,
        input.zone,
        input.room_label,
        input.x_pct,
        input.y_pct,
        input.battery_type,
        secret,
        input.freeze_threshold_c,
        input.offline_threshold_sec,
        now,
        now
      );
    return this.getDevice(input.id)!;
  }

  updateDevice(
    id: string,
    patch: Partial<{
      name: string;
      room_label: string;
      x_pct: number;
      y_pct: number;
      freeze_threshold_c: number;
      offline_threshold_sec: number;
      muted_until: number | null;
      last_seen_at: number | null;
    }>
  ): DeviceRecord | undefined {
    const cur = this.getDevice(id);
    if (!cur) return undefined;
    this.db
      .prepare(`
        UPDATE devices
        SET name = ?, room_label = ?, x_pct = ?, y_pct = ?,
            freeze_threshold_c = ?, offline_threshold_sec = ?,
            muted_until = ?, last_seen_at = ?
        WHERE id = ?
      `)
      .run(
        patch.name ?? cur.name,
        patch.room_label ?? cur.room_label,
        patch.x_pct ?? cur.x_pct,
        patch.y_pct ?? cur.y_pct,
        patch.freeze_threshold_c ?? cur.freeze_threshold_c,
        patch.offline_threshold_sec ?? cur.offline_threshold_sec,
        patch.muted_until !== undefined ? patch.muted_until : cur.muted_until,
        patch.last_seen_at !== undefined ? patch.last_seen_at : cur.last_seen_at,
        id
      );
    return this.getDevice(id);
  }

  deleteDevice(id: string): boolean {
    const res = this.db.prepare("DELETE FROM devices WHERE id = ?").run(id);
    return Number(res.changes) > 0;
  }

  recordTelemetry(entry: {
    device_id: string;
    fw_version: string;
    event_type: string;
    wake_reason: string;
    wake_latency_ms: number;
    leak_detected: boolean;
    leak_source: LeakSource;
    temp_c: number;
    humidity_pct: number;
    battery_mv: number;
    battery_pct: number;
    rssi_dbm: number;
    recorded_at: number;
  }): number {
    const ins = this.db
      .prepare(`
        INSERT INTO telemetry (
          device_id, event_type, wake_reason, wake_latency_ms, leak_detected, leak_source,
          temp_c, humidity_pct, battery_mv, battery_pct, rssi_dbm, recorded_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
      `)
      .run(
        entry.device_id,
        entry.event_type,
        entry.wake_reason,
        entry.wake_latency_ms,
        entry.leak_detected ? 1 : 0,
        entry.leak_source,
        entry.temp_c,
        entry.humidity_pct,
        entry.battery_mv,
        entry.battery_pct,
        entry.rssi_dbm,
        entry.recorded_at
      );

    this.db
      .prepare(`
        UPDATE devices
        SET fw_version = ?, last_seen_at = ?, last_temp_c = ?, last_humidity_pct = ?,
            last_battery_mv = ?, last_battery_pct = ?, last_rssi_dbm = ?,
            leak_state = ?, leak_source = ?
        WHERE id = ?
      `)
      .run(
        entry.fw_version,
        entry.recorded_at,
        entry.temp_c,
        entry.humidity_pct,
        entry.battery_mv,
        entry.battery_pct,
        entry.rssi_dbm,
        entry.leak_detected ? 1 : 0,
        entry.leak_source,
        entry.device_id
      );

    return Number(ins.lastInsertRowid);
  }

  getDeviceTelemetry(deviceId: string, limit = 30): TelemetryRow[] {
    return this.db
      .prepare("SELECT * FROM telemetry WHERE device_id = ? ORDER BY recorded_at DESC, id DESC LIMIT ?")
      .all(deviceId, limit) as unknown as TelemetryRow[];
  }

  getOpenAlert(deviceId: string, alertType: AlertType): AlertRow | undefined {
    return this.db
      .prepare("SELECT * FROM alerts WHERE device_id = ? AND alert_type = ? AND status != 'resolved' ORDER BY id DESC LIMIT 1")
      .get(deviceId, alertType) as unknown as AlertRow | undefined;
  }

  createAlert(deviceId: string, alertType: AlertType, severity: AlertSeverity, message: string, now: number): AlertRow {
    const res = this.db
      .prepare("INSERT INTO alerts (device_id, alert_type, severity, status, message, triggered_at) VALUES (?, ?, ?, 'active', ?, ?)")
      .run(deviceId, alertType, severity, message, now);
    return this.getAlertById(Number(res.lastInsertRowid))!;
  }

  getAlertById(id: number): AlertRow | undefined {
    return this.db
      .prepare(`
        SELECT a.*, d.name AS device_name, d.zone AS zone
        FROM alerts a LEFT JOIN devices d ON d.id = a.device_id
        WHERE a.id = ?
      `)
      .get(id) as unknown as AlertRow | undefined;
  }

  listAlerts(limit = 50): AlertRow[] {
    return this.db
      .prepare(`
        SELECT a.*, d.name AS device_name, d.zone AS zone
        FROM alerts a LEFT JOIN devices d ON d.id = a.device_id
        ORDER BY CASE WHEN a.status = 'active' THEN 0 WHEN a.status = 'acknowledged' THEN 1 ELSE 2 END,
                 a.triggered_at DESC, a.id DESC
        LIMIT ?
      `)
      .all(limit) as unknown as AlertRow[];
  }

  acknowledgeAlert(id: number, now: number): AlertRow | undefined {
    this.db
      .prepare("UPDATE alerts SET status = 'acknowledged', acknowledged_at = ? WHERE id = ? AND status = 'active'")
      .run(now, id);
    return this.getAlertById(id);
  }

  resolveAlert(id: number, now: number): AlertRow | undefined {
    this.db
      .prepare("UPDATE alerts SET status = 'resolved', resolved_at = ? WHERE id = ? AND status != 'resolved'")
      .run(now, id);
    return this.getAlertById(id);
  }

  listWebhooks(): WebhookRow[] {
    return this.db.prepare("SELECT * FROM webhooks ORDER BY id DESC").all() as unknown as WebhookRow[];
  }

  getWebhook(id: number): WebhookRow | undefined {
    return this.db.prepare("SELECT * FROM webhooks WHERE id = ?").get(id) as unknown as WebhookRow | undefined;
  }

  createWebhook(input: {
    name: string;
    provider: WebhookProvider;
    url: string;
    config_json: string;
    enabled: boolean;
  }): WebhookRow {
    const now = Math.floor(Date.now() / 1000);
    const res = this.db
      .prepare("INSERT INTO webhooks (name, provider, url, config_json, enabled, created_at) VALUES (?, ?, ?, ?, ?, ?)")
      .run(input.name, input.provider, input.url, input.config_json, input.enabled ? 1 : 0, now);
    return this.getWebhook(Number(res.lastInsertRowid))!;
  }

  toggleWebhook(id: number, enabled: boolean): WebhookRow | undefined {
    this.db.prepare("UPDATE webhooks SET enabled = ? WHERE id = ?").run(enabled ? 1 : 0, id);
    return this.getWebhook(id);
  }

  deleteWebhook(id: number): boolean {
    const res = this.db.prepare("DELETE FROM webhooks WHERE id = ?").run(id);
    return Number(res.changes) > 0;
  }

  recordDelivery(entry: {
    webhook_id: number;
    alert_id: number | null;
    provider: WebhookProvider;
    status_code: number;
    success: boolean;
    duration_ms: number;
    response_excerpt: string;
    created_at: number;
  }): WebhookDeliveryRow {
    const res = this.db
      .prepare(`
        INSERT INTO webhook_deliveries (
          webhook_id, alert_id, provider, status_code, success, duration_ms, response_excerpt, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
      `)
      .run(
        entry.webhook_id,
        entry.alert_id,
        entry.provider,
        entry.status_code,
        entry.success ? 1 : 0,
        entry.duration_ms,
        entry.response_excerpt.slice(0, 300),
        entry.created_at
      );
    return this.db
      .prepare(`
        SELECT wd.*, w.name AS webhook_name
        FROM webhook_deliveries wd LEFT JOIN webhooks w ON w.id = wd.webhook_id
        WHERE wd.id = ?
      `)
      .get(Number(res.lastInsertRowid)) as unknown as WebhookDeliveryRow;
  }

  listDeliveries(limit = 30): WebhookDeliveryRow[] {
    return this.db
      .prepare(`
        SELECT wd.*, w.name AS webhook_name
        FROM webhook_deliveries wd LEFT JOIN webhooks w ON w.id = wd.webhook_id
        ORDER BY wd.id DESC LIMIT ?
      `)
      .all(limit) as unknown as WebhookDeliveryRow[];
  }

  close(): void {
    this.db.close();
  }
}
