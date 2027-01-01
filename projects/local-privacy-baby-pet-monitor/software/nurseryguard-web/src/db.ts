import fs from "node:fs";
import path from "node:path";
import { DatabaseSync } from "node:sqlite";

export type LullabyTrack = "off" | "pink_noise" | "gentle_rain" | "lullaby_twinkle" | "heartbeat";
export type IrMode = "auto" | "on" | "off";
export type EventKind = "cry" | "bark" | "environment" | "privacy" | "control";
export type EventSeverity = "good" | "warning" | "serious" | "critical";

export interface DeviceState {
  mode: "demo" | "esp32_lan";
  deviceEndpoint: string;
  nightLightOn: boolean;
  nightLightBrightness: number;
  lullabyTrack: LullabyTrack;
  lullabyVolume: number;
  irMode: IrMode;
  irJumperVerified: boolean;
  irActive: boolean;
  shutterClosed: boolean;
  tempC: number;
  humidityRh: number;
  ambientLux: number;
  noiseDbfs: number;
  activeAlertKind: "none" | "cry" | "bark" | "environment";
  updatedAt: string;
}

export interface TelemetrySample {
  id: number;
  ts: string;
  tempC: number;
  humidityRh: number;
  noiseDbfs: number;
  lux: number;
}

export interface AudioEventRecord {
  id: number;
  ts: string;
  kind: EventKind;
  severity: EventSeverity;
  title: string;
  detail: string;
  peakDbfs: number | null;
  confidence: number | null;
  acknowledged: boolean;
}

export class NurseryStore {
  private readonly db: DatabaseSync;

  constructor(dbPath: string) {
    if (dbPath !== ":memory:") {
      fs.mkdirSync(path.dirname(dbPath), { recursive: true });
    }
    this.db = new DatabaseSync(dbPath);
    this.initSchema();
    this.seedIfEmpty();
  }

  private initSchema(): void {
    this.db.exec(`
      PRAGMA journal_mode = WAL;
      CREATE TABLE IF NOT EXISTS device_state (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        mode TEXT NOT NULL DEFAULT 'demo',
        device_endpoint TEXT NOT NULL DEFAULT 'http://192.168.1.93',
        night_light_on INTEGER NOT NULL DEFAULT 1,
        night_light_brightness INTEGER NOT NULL DEFAULT 42,
        lullaby_track TEXT NOT NULL DEFAULT 'off',
        lullaby_volume INTEGER NOT NULL DEFAULT 35,
        ir_mode TEXT NOT NULL DEFAULT 'auto',
        ir_jumper_verified INTEGER NOT NULL DEFAULT 0,
        ir_active INTEGER NOT NULL DEFAULT 0,
        shutter_closed INTEGER NOT NULL DEFAULT 0,
        temp_c REAL NOT NULL DEFAULT 22.4,
        humidity_rh REAL NOT NULL DEFAULT 49.0,
        ambient_lux REAL NOT NULL DEFAULT 4.2,
        noise_dbfs REAL NOT NULL DEFAULT -54.0,
        active_alert_kind TEXT NOT NULL DEFAULT 'none',
        updated_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS telemetry_samples (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        temp_c REAL NOT NULL,
        humidity_rh REAL NOT NULL,
        noise_dbfs REAL NOT NULL,
        lux REAL NOT NULL
      );
      CREATE INDEX IF NOT EXISTS idx_telemetry_ts ON telemetry_samples(ts);

      CREATE TABLE IF NOT EXISTS audio_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        kind TEXT NOT NULL,
        severity TEXT NOT NULL,
        title TEXT NOT NULL,
        detail TEXT NOT NULL,
        peak_dbfs REAL,
        confidence REAL,
        acknowledged INTEGER NOT NULL DEFAULT 0
      );
      CREATE INDEX IF NOT EXISTS idx_events_ts ON audio_events(ts DESC);
    `);
  }

  private seedIfEmpty(): void {
    const existing = this.db.prepare("SELECT id FROM device_state WHERE id = 1").get();
    const now = Date.now();
    if (!existing) {
      this.db
        .prepare(
          `INSERT INTO device_state (
            id, mode, device_endpoint, night_light_on, night_light_brightness,
            lullaby_track, lullaby_volume, ir_mode, ir_jumper_verified, ir_active,
            shutter_closed, temp_c, humidity_rh, ambient_lux, noise_dbfs, active_alert_kind, updated_at
          ) VALUES (1, 'demo', 'http://192.168.1.93', 1, 42, 'off', 35, 'auto', 1, 1, 0, 22.4, 49.0, 4.2, -54.0, 'none', ?)`
        )
        .run(new Date(now).toISOString());
    }

    const sampleCountRow = this.db.prepare("SELECT COUNT(*) AS cnt FROM telemetry_samples").get();
    const sampleCount = Number(sampleCountRow?.cnt ?? 0);
    if (sampleCount === 0) {
      const insertSample = this.db.prepare(
        "INSERT INTO telemetry_samples (ts, temp_c, humidity_rh, noise_dbfs, lux) VALUES (?, ?, ?, ?, ?)"
      );
      // Seed 24h of realistic 10-minute nursery room telemetry (144 points)
      for (let i = 144; i >= 0; i--) {
        const t = now - i * 10 * 60 * 1000;
        const phase = (144 - i) / 144;
        const tempC = Number((22.6 + 1.15 * Math.sin(phase * Math.PI * 2 - 0.8) + 0.15 * Math.cos(i * 0.5)).toFixed(2));
        const humidityRh = Number((50.0 - 4.2 * Math.sin(phase * Math.PI * 2 - 0.5) + 0.8 * Math.sin(i * 0.35)).toFixed(1));
        const noiseDbfs = Number((-55.0 + 2.5 * Math.sin(i * 0.7)).toFixed(1));
        const lux = i < 36 ? 4.0 : 120.0;
        insertSample.run(new Date(t).toISOString(), tempC, humidityRh, noiseDbfs, lux);
      }
    }

    const eventCountRow = this.db.prepare("SELECT COUNT(*) AS cnt FROM audio_events").get();
    const eventCount = Number(eventCountRow?.cnt ?? 0);
    if (eventCount === 0) {
      const insertEvent = this.db.prepare(
        `INSERT INTO audio_events (ts, kind, severity, title, detail, peak_dbfs, confidence, acknowledged)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?)`
      );
      const seeds: Array<[number, EventKind, EventSeverity, string, string, number | null, number | null, number]> = [
        [240, "privacy", "good", "Physical Shutter Opened", "Optical path clear on LAN stream; SHT40 & INMP441 healthy.", null, null, 1],
        [175, "environment", "good", "Nursery Climate Optimal", "SHT40 isolated vented bay reading 22.8°C / 48.5% RH.", null, null, 1],
        [128, "cry", "serious", "Brief Baby Cry Detected", "Sustained 300–900 Hz harmonic vocalization (480 ms). Auto-settled after gentle lullaby.", -21.4, 0.91, 1],
        [92, "control", "good", "Warm Night-Light Enabled", "2700K halo diffuser set to 42% PWM via local LAN console.", null, null, 1],
        [45, "bark", "warning", "Pet Bark Transient", "Dual impulsive mid-band burst (crest 3.9) detected near hallway.", -18.7, 0.84, 1],
        [14, "environment", "good", "Night-Vision Auto Engaged", "Ambient light fell below 8 lux; 940 nm IR low-power mode active.", null, null, 1],
      ];
      for (const [minsAgo, kind, severity, title, detail, peak, conf, ack] of seeds) {
        insertEvent.run(
          new Date(now - minsAgo * 60 * 1000).toISOString(),
          kind,
          severity,
          title,
          detail,
          peak,
          conf,
          ack
        );
      }
    }
  }

  getState(): DeviceState {
    const row = this.db.prepare("SELECT * FROM device_state WHERE id = 1").get();
    if (!row) {
      throw new Error("device_state row missing");
    }
    return {
      mode: row.mode === "esp32_lan" ? "esp32_lan" : "demo",
      deviceEndpoint: String(row.device_endpoint),
      nightLightOn: Number(row.night_light_on) === 1,
      nightLightBrightness: Number(row.night_light_brightness),
      lullabyTrack: String(row.lullaby_track) as LullabyTrack,
      lullabyVolume: Number(row.lullaby_volume),
      irMode: String(row.ir_mode) as IrMode,
      irJumperVerified: Number(row.ir_jumper_verified) === 1,
      irActive: Number(row.ir_active) === 1,
      shutterClosed: Number(row.shutter_closed) === 1,
      tempC: Number(row.temp_c),
      humidityRh: Number(row.humidity_rh),
      ambientLux: Number(row.ambient_lux),
      noiseDbfs: Number(row.noise_dbfs),
      activeAlertKind: String(row.active_alert_kind) as DeviceState["activeAlertKind"],
      updatedAt: String(row.updated_at),
    };
  }

  updateState(patch: Partial<DeviceState>): DeviceState {
    const cur = this.getState();
    const next: DeviceState = {
      ...cur,
      ...patch,
      updatedAt: new Date().toISOString(),
    };
    // Enforce Phase 1 + Firmware hardware privacy interlock:
    // Closing the physical shutter ALWAYS forces 940 nm IR OFF!
    if (next.shutterClosed || !next.irJumperVerified) {
      next.irActive = false;
    } else if (next.irMode === "on") {
      next.irActive = true;
    } else if (next.irMode === "off") {
      next.irActive = false;
    } else {
      next.irActive = next.ambientLux < 8.0;
    }

    this.db
      .prepare(
        `UPDATE device_state SET
          mode = ?, device_endpoint = ?, night_light_on = ?, night_light_brightness = ?,
          lullaby_track = ?, lullaby_volume = ?, ir_mode = ?, ir_jumper_verified = ?, ir_active = ?,
          shutter_closed = ?, temp_c = ?, humidity_rh = ?, ambient_lux = ?, noise_dbfs = ?,
          active_alert_kind = ?, updated_at = ?
         WHERE id = 1`
      )
      .run(
        next.mode,
        next.deviceEndpoint,
        next.nightLightOn ? 1 : 0,
        Math.max(0, Math.min(100, Math.round(next.nightLightBrightness))),
        next.lullabyTrack,
        Math.max(0, Math.min(100, Math.round(next.lullabyVolume))),
        next.irMode,
        next.irJumperVerified ? 1 : 0,
        next.irActive ? 1 : 0,
        next.shutterClosed ? 1 : 0,
        Number(next.tempC.toFixed(2)),
        Number(next.humidityRh.toFixed(1)),
        Number(next.ambientLux.toFixed(1)),
        Number(next.noiseDbfs.toFixed(1)),
        next.activeAlertKind,
        next.updatedAt
      );
    return this.getState();
  }

  recordTelemetry(tempC: number, humidityRh: number, noiseDbfs: number, lux: number): void {
    this.db
      .prepare("INSERT INTO telemetry_samples (ts, temp_c, humidity_rh, noise_dbfs, lux) VALUES (?, ?, ?, ?, ?)")
      .run(new Date().toISOString(), Number(tempC.toFixed(2)), Number(humidityRh.toFixed(1)), Number(noiseDbfs.toFixed(1)), Number(lux.toFixed(1)));
  }

  getTelemetry(range: "1h" | "6h" | "24h"): TelemetrySample[] {
    const hours = range === "1h" ? 1 : range === "6h" ? 6 : 24;
    const cutoff = new Date(Date.now() - hours * 3600 * 1000).toISOString();
    const rows = this.db
      .prepare("SELECT id, ts, temp_c, humidity_rh, noise_dbfs, lux FROM telemetry_samples WHERE ts >= ? ORDER BY ts ASC")
      .all(cutoff);
    return rows.map((r) => ({
      id: Number(r.id),
      ts: String(r.ts),
      tempC: Number(r.temp_c),
      humidityRh: Number(r.humidity_rh),
      noiseDbfs: Number(r.noise_dbfs),
      lux: Number(r.lux),
    }));
  }

  addEvent(
    kind: EventKind,
    severity: EventSeverity,
    title: string,
    detail: string,
    peakDbfs: number | null = null,
    confidence: number | null = null
  ): AudioEventRecord {
    const ts = new Date().toISOString();
    const res = this.db
      .prepare(
        `INSERT INTO audio_events (ts, kind, severity, title, detail, peak_dbfs, confidence, acknowledged)
         VALUES (?, ?, ?, ?, ?, ?, ?, 0)`
      )
      .run(ts, kind, severity, title, detail, peakDbfs, confidence);
    return {
      id: Number(res.lastInsertRowid),
      ts,
      kind,
      severity,
      title,
      detail,
      peakDbfs,
      confidence,
      acknowledged: false,
    };
  }

  getEvents(kind: string | null, limit = 40): AudioEventRecord[] {
    const safeLimit = Math.max(1, Math.min(200, limit));
    const rows =
      kind && kind !== "all"
        ? this.db
            .prepare("SELECT * FROM audio_events WHERE kind = ? ORDER BY id DESC LIMIT ?")
            .all(kind, safeLimit)
        : this.db.prepare("SELECT * FROM audio_events ORDER BY id DESC LIMIT ?").all(safeLimit);
    return rows.map((r) => ({
      id: Number(r.id),
      ts: String(r.ts),
      kind: String(r.kind) as EventKind,
      severity: String(r.severity) as EventSeverity,
      title: String(r.title),
      detail: String(r.detail),
      peakDbfs: r.peak_dbfs === null ? null : Number(r.peak_dbfs),
      confidence: r.confidence === null ? null : Number(r.confidence),
      acknowledged: Number(r.acknowledged) === 1,
    }));
  }

  acknowledgeEvent(id: number): boolean {
    const res = this.db.prepare("UPDATE audio_events SET acknowledged = 1 WHERE id = ?").run(id);
    return res.changes > 0;
  }

  close(): void {
    this.db.close();
  }
}
