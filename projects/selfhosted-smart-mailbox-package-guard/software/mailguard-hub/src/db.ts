import { DatabaseSync } from 'node:sqlite';
import fs from 'node:fs';
import path from 'node:path';
import type {
  EventType,
  Mailbox,
  MailboxEvent,
  NotificationChannel,
  NotificationLog,
  NotificationProvider,
  PublicNotificationChannel,
  SensorMode,
} from './types.js';

export function batteryMvToPct(mv: number): number {
  if (mv >= 3150) return 100;
  if (mv <= 2000) return 0;
  if (mv >= 2800) return Math.round(75 + ((mv - 2800) * 25) / 350);
  if (mv >= 2500) return Math.round(35 + ((mv - 2500) * 40) / 300);
  if (mv >= 2300) return Math.round(10 + ((mv - 2300) * 25) / 200);
  return Math.round(((mv - 2000) * 10) / 300);
}

export function maskSecret(raw: string): string {
  if (!raw) return '';
  if (raw.length <= 6) return '••••••';
  return `${raw.slice(0, 3)}••••${raw.slice(-3)}`;
}

export function toPublicChannel(ch: NotificationChannel): PublicNotificationChannel {
  const { secret_token, ...rest } = ch;
  return {
    ...rest,
    has_secret: secret_token.length > 0,
    secret_masked: maskSecret(secret_token),
  };
}

export class MailGuardStore {
  public readonly db: DatabaseSync;

  constructor(dbPath: string, seedDemo = true) {
    if (dbPath !== ':memory:') {
      fs.mkdirSync(path.dirname(dbPath), { recursive: true });
    }
    this.db = new DatabaseSync(dbPath);
    this.db.exec('PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON;');
    this.migrate();
    if (seedDemo) {
      this.seedIfEmpty();
    }
  }

  close(): void {
    this.db.close();
  }

  private migrate(): void {
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS mailboxes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        location TEXT NOT NULL DEFAULT '',
        device_id TEXT NOT NULL UNIQUE,
        sensor_mode TEXT NOT NULL DEFAULT 'vl53l0x_reed',
        empty_distance_mm INTEGER NOT NULL DEFAULT 200,
        delivery_threshold_mm INTEGER NOT NULL DEFAULT 155,
        low_battery_mv INTEGER NOT NULL DEFAULT 2400,
        flag_state TEXT NOT NULL DEFAULT 'LOWERED',
        parcel_count INTEGER NOT NULL DEFAULT 0,
        battery_mv INTEGER NOT NULL DEFAULT 3000,
        battery_pct INTEGER NOT NULL DEFAULT 89,
        last_distance_mm INTEGER NOT NULL DEFAULT 200,
        last_rssi INTEGER NOT NULL DEFAULT -58,
        last_seen_at TEXT NOT NULL,
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        mailbox_id INTEGER NOT NULL REFERENCES mailboxes(id) ON DELETE CASCADE,
        event_type TEXT NOT NULL,
        distance_mm INTEGER NOT NULL DEFAULT 0,
        baseline_mm INTEGER NOT NULL DEFAULT 200,
        reed_open INTEGER NOT NULL DEFAULT 0,
        battery_mv INTEGER NOT NULL DEFAULT 3000,
        battery_pct INTEGER NOT NULL DEFAULT 89,
        rssi INTEGER NOT NULL DEFAULT -58,
        source TEXT NOT NULL DEFAULT 'http',
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_events_mailbox_created ON events(mailbox_id, created_at DESC);
      CREATE INDEX IF NOT EXISTS idx_events_created ON events(created_at DESC);

      CREATE TABLE IF NOT EXISTS notification_channels (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        provider TEXT NOT NULL,
        target_url TEXT NOT NULL,
        chat_id TEXT NOT NULL DEFAULT '',
        secret_token TEXT NOT NULL DEFAULT '',
        enabled INTEGER NOT NULL DEFAULT 1,
        notify_on_delivery INTEGER NOT NULL DEFAULT 1,
        notify_on_low_battery INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS notification_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        channel_id INTEGER REFERENCES notification_channels(id) ON DELETE SET NULL,
        event_id INTEGER REFERENCES events(id) ON DELETE SET NULL,
        provider TEXT NOT NULL,
        status TEXT NOT NULL,
        http_status INTEGER NOT NULL DEFAULT 0,
        payload_preview TEXT NOT NULL DEFAULT '',
        error_message TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL
      );
    `);
  }

  private seedIfEmpty(): void {
    const row = this.db.prepare('SELECT COUNT(*) AS cnt FROM mailboxes').get() as { cnt: number };
    if (row.cnt > 0) return;

    const now = Date.now();
    const iso = (minsAgo: number) => new Date(now - minsAgo * 60_000).toISOString();

    const insertMb = this.db.prepare(`
      INSERT INTO mailboxes (
        slug, name, location, device_id, sensor_mode,
        empty_distance_mm, delivery_threshold_mm, low_battery_mv,
        flag_state, parcel_count, battery_mv, battery_pct,
        last_distance_mm, last_rssi, last_seen_at, created_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);

    const m1 = Number(
      insertMb.run(
        'front-gate-mailbox',
        '前院钢制信箱 / Front Gate Mailbox',
        '前院铁艺大门内侧 · North Gate',
        'mg-front-mailbox-01',
        'vl53l0x_reed',
        205,
        160,
        2400,
        'RAISED',
        1,
        2940,
        batteryMvToPct(2940),
        78,
        -58,
        iso(14),
        iso(1440 * 12),
      ).lastInsertRowid,
    );

    const m2 = Number(
      insertMb.run(
        'porch-parcel-box',
        '玄关快递箱 / Porch Parcel Box',
        '入户玄关走廊 · Entry Porch',
        'mg-porch-dropbox-02',
        'vl53l0x_reed',
        320,
        265,
        2400,
        'LOWERED',
        0,
        2330,
        batteryMvToPct(2330),
        318,
        -64,
        iso(42),
        iso(1440 * 28),
      ).lastInsertRowid,
    );

    const m3 = Number(
      insertMb.run(
        'studio-back-locker',
        '工作室后门箱 / Studio Locker',
        '工作室侧门 · Side Alley',
        'mg-studio-locker-03',
        'reed_only',
        180,
        135,
        2400,
        'LOWERED',
        0,
        3080,
        batteryMvToPct(3080),
        180,
        -52,
        iso(95),
        iso(1440 * 7),
      ).lastInsertRowid,
    );

    const insertEv = this.db.prepare(`
      INSERT INTO events (
        mailbox_id, event_type, distance_mm, baseline_mm, reed_open,
        battery_mv, battery_pct, rssi, source, note, created_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);

    const seedEvents: Array<[number, EventType, number, number, number, number, number, string, string, number]> = [
      [m1, 'HEARTBEAT', 204, 205, 0, 3040, -57, 'espnow-bridge', '6h periodic wakeup', 720],
      [m2, 'HEARTBEAT', 319, 320, 0, 2470, -63, 'espnow-bridge', '6h periodic wakeup', 660],
      [m3, 'HEARTBEAT', 180, 180, 0, 3100, -51, 'http', '6h periodic wakeup', 600],
      [m2, 'DELIVERY', 142, 320, 1, 2420, -65, 'espnow-bridge', 'Express parcel verified by VL53L0X', 420],
      [m2, 'PICKUP', 319, 320, 1, 2390, -64, 'dock-button', 'Collected and cleared via indoor dock button', 310],
      [m1, 'HEARTBEAT', 205, 205, 0, 2990, -58, 'espnow-bridge', '6h periodic wakeup', 240],
      [m3, 'DELIVERY', 180, 180, 1, 3090, -53, 'mqtt', 'Reed door switch triggered', 180],
      [m3, 'RESET', 180, 180, 0, 3080, -52, 'web-ui', 'Marked collected from dashboard', 95],
      [m2, 'LOW_BATTERY', 318, 320, 0, 2330, -64, 'espnow-bridge', '2x AA voltage dropped below 2400mV threshold', 42],
      [m1, 'DELIVERY', 78, 205, 1, 2940, -58, 'espnow-bridge', 'New parcel detected (205mm -> 78mm), indoor red flag raised', 14],
    ];

    for (const [mbId, et, dist, base, reed, mv, rssi, src, note, minsAgo] of seedEvents) {
      insertEv.run(mbId, et, dist, base, reed, mv, batteryMvToPct(mv), rssi, src, note, iso(minsAgo));
    }

    const insertCh = this.db.prepare(`
      INSERT INTO notification_channels (
        name, provider, target_url, chat_id, secret_token,
        enabled, notify_on_delivery, notify_on_low_battery, created_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);
    insertCh.run(
      'Local Home Automation Webhook',
      'webhook',
      'http://127.0.0.1:8787/api/v1/test-sink',
      '',
      '',
      1,
      1,
      1,
      iso(1440),
    );
  }

  listMailboxes(): Mailbox[] {
    return this.db.prepare('SELECT * FROM mailboxes ORDER BY id ASC').all() as unknown as Mailbox[];
  }

  getMailboxById(id: number): Mailbox | undefined {
    return this.db.prepare('SELECT * FROM mailboxes WHERE id = ?').get(id) as unknown as Mailbox | undefined;
  }

  getMailboxByDeviceId(deviceId: string): Mailbox | undefined {
    return this.db.prepare('SELECT * FROM mailboxes WHERE device_id = ?').get(deviceId) as unknown as Mailbox | undefined;
  }

  createMailbox(input: {
    name: string;
    location?: string;
    device_id: string;
    sensor_mode?: SensorMode;
    empty_distance_mm?: number;
    delivery_threshold_mm?: number;
    low_battery_mv?: number;
  }): Mailbox {
    const now = new Date().toISOString();
    const slug = `${input.device_id.toLowerCase().replace(/[^a-z0-9-]+/g, '-')}-${Date.now().toString(36).slice(-4)}`;
    const emptyDist = input.empty_distance_mm ?? 200;
    const threshold = input.delivery_threshold_mm ?? Math.max(40, emptyDist - 45);
    const lowBat = input.low_battery_mv ?? 2400;
    const mode: SensorMode = input.sensor_mode === 'reed_only' ? 'reed_only' : 'vl53l0x_reed';

    const res = this.db
      .prepare(`
        INSERT INTO mailboxes (
          slug, name, location, device_id, sensor_mode,
          empty_distance_mm, delivery_threshold_mm, low_battery_mv,
          flag_state, parcel_count, battery_mv, battery_pct,
          last_distance_mm, last_rssi, last_seen_at, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'LOWERED', 0, 3050, 93, ?, -55, ?, ?)
      `)
      .run(slug, input.name.trim(), (input.location ?? '').trim(), input.device_id.trim(), mode, emptyDist, threshold, lowBat, emptyDist, now, now);

    return this.getMailboxById(Number(res.lastInsertRowid))!;
  }

  updateMailbox(
    id: number,
    patch: Partial<Pick<Mailbox, 'name' | 'location' | 'sensor_mode' | 'empty_distance_mm' | 'delivery_threshold_mm' | 'low_battery_mv'>>,
  ): Mailbox | undefined {
    const cur = this.getMailboxById(id);
    if (!cur) return undefined;
    this.db
      .prepare(`
        UPDATE mailboxes
        SET name = ?, location = ?, sensor_mode = ?,
            empty_distance_mm = ?, delivery_threshold_mm = ?, low_battery_mv = ?
        WHERE id = ?
      `)
      .run(
        patch.name ?? cur.name,
        patch.location ?? cur.location,
        patch.sensor_mode ?? cur.sensor_mode,
        patch.empty_distance_mm ?? cur.empty_distance_mm,
        patch.delivery_threshold_mm ?? cur.delivery_threshold_mm,
        patch.low_battery_mv ?? cur.low_battery_mv,
        id,
      );
    return this.getMailboxById(id);
  }

  deleteMailbox(id: number): boolean {
    const res = this.db.prepare('DELETE FROM mailboxes WHERE id = ?').run(id);
    return Number(res.changes) > 0;
  }

  recordEvent(input: {
    mailboxId: number;
    eventType: EventType;
    distanceMm?: number;
    baselineMm?: number;
    reedOpen?: boolean;
    batteryMv?: number;
    batteryPct?: number;
    rssi?: number;
    source?: string;
    note?: string;
  }): { mailbox: Mailbox; event: MailboxEvent; lowBatteryTriggered: boolean } {
    const mb = this.getMailboxById(input.mailboxId);
    if (!mb) throw new Error(`Mailbox ${input.mailboxId} not found`);

    const now = new Date().toISOString();
    const batteryMv = input.batteryMv ?? mb.battery_mv;
    const batteryPct = input.batteryPct ?? batteryMvToPct(batteryMv);
    const distanceMm = input.distanceMm ?? mb.last_distance_mm;
    const baselineMm = input.baselineMm ?? mb.empty_distance_mm;
    const rssi = input.rssi ?? mb.last_rssi;
    const reedOpen = input.reedOpen ? 1 : 0;

    let nextFlag = mb.flag_state;
    let nextParcels = mb.parcel_count;

    if (input.eventType === 'DELIVERY') {
      nextFlag = 'RAISED';
      nextParcels = mb.parcel_count + 1;
    } else if (input.eventType === 'PICKUP' || input.eventType === 'RESET') {
      nextFlag = 'LOWERED';
      nextParcels = 0;
    }

    this.db
      .prepare(`
        UPDATE mailboxes
        SET flag_state = ?, parcel_count = ?, battery_mv = ?, battery_pct = ?,
            last_distance_mm = ?, last_rssi = ?, last_seen_at = ?
        WHERE id = ?
      `)
      .run(nextFlag, nextParcels, batteryMv, batteryPct, distanceMm, rssi, now, mb.id);

    const evRes = this.db
      .prepare(`
        INSERT INTO events (
          mailbox_id, event_type, distance_mm, baseline_mm, reed_open,
          battery_mv, battery_pct, rssi, source, note, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
      `)
      .run(
        mb.id,
        input.eventType,
        distanceMm,
        baselineMm,
        reedOpen,
        batteryMv,
        batteryPct,
        rssi,
        input.source ?? 'http',
        input.note ?? '',
        now,
      );

    const updatedMb = this.getMailboxById(mb.id)!;
    const ev = this.db
      .prepare(`
        SELECT e.*, m.name AS mailbox_name, m.device_id
        FROM events e JOIN mailboxes m ON m.id = e.mailbox_id
        WHERE e.id = ?
      `)
      .get(Number(evRes.lastInsertRowid)) as unknown as MailboxEvent;

    const lowBatteryTriggered = batteryMv <= updatedMb.low_battery_mv;
    return { mailbox: updatedMb, event: ev, lowBatteryTriggered };
  }

  listEvents(filters: { mailboxId?: number; eventType?: string; limit?: number } = {}): MailboxEvent[] {
    const clauses: string[] = [];
    const params: Array<string | number> = [];
    if (filters.mailboxId) {
      clauses.push('e.mailbox_id = ?');
      params.push(filters.mailboxId);
    }
    if (filters.eventType && filters.eventType !== 'ALL') {
      clauses.push('e.event_type = ?');
      params.push(filters.eventType);
    }
    const where = clauses.length > 0 ? `WHERE ${clauses.join(' AND ')}` : '';
    const limit = Math.min(Math.max(filters.limit ?? 60, 1), 200);
    params.push(limit);

    return this.db
      .prepare(`
        SELECT e.*, m.name AS mailbox_name, m.device_id
        FROM events e
        JOIN mailboxes m ON m.id = e.mailbox_id
        ${where}
        ORDER BY e.created_at DESC, e.id DESC
        LIMIT ?
      `)
      .all(...params) as unknown as MailboxEvent[];
  }

  getBatteryHistory(limitPerMailbox = 10): Record<number, Array<{ created_at: string; battery_mv: number; battery_pct: number }>> {
    const mailboxes = this.listMailboxes();
    const out: Record<number, Array<{ created_at: string; battery_mv: number; battery_pct: number }>> = {};
    const stmt = this.db.prepare(`
      SELECT created_at, battery_mv, battery_pct
      FROM events
      WHERE mailbox_id = ?
      ORDER BY created_at DESC, id DESC
      LIMIT ?
    `);
    for (const mb of mailboxes) {
      const rows = stmt.all(mb.id, limitPerMailbox) as Array<{ created_at: string; battery_mv: number; battery_pct: number }>;
      out[mb.id] = rows.reverse();
    }
    return out;
  }

  listChannels(): NotificationChannel[] {
    return this.db.prepare('SELECT * FROM notification_channels ORDER BY id ASC').all() as unknown as NotificationChannel[];
  }

  getChannelById(id: number): NotificationChannel | undefined {
    return this.db.prepare('SELECT * FROM notification_channels WHERE id = ?').get(id) as unknown as NotificationChannel | undefined;
  }

  createChannel(input: {
    name: string;
    provider: NotificationProvider;
    target_url: string;
    chat_id?: string;
    secret_token?: string;
    enabled?: boolean;
    notify_on_delivery?: boolean;
    notify_on_low_battery?: boolean;
  }): NotificationChannel {
    const now = new Date().toISOString();
    const res = this.db
      .prepare(`
        INSERT INTO notification_channels (
          name, provider, target_url, chat_id, secret_token,
          enabled, notify_on_delivery, notify_on_low_battery, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
      `)
      .run(
        input.name.trim(),
        input.provider,
        input.target_url.trim(),
        (input.chat_id ?? '').trim(),
        (input.secret_token ?? '').trim(),
        input.enabled === false ? 0 : 1,
        input.notify_on_delivery === false ? 0 : 1,
        input.notify_on_low_battery === false ? 0 : 1,
        now,
      );
    return this.getChannelById(Number(res.lastInsertRowid))!;
  }

  deleteChannel(id: number): boolean {
    return Number(this.db.prepare('DELETE FROM notification_channels WHERE id = ?').run(id).changes) > 0;
  }

  addNotificationLog(entry: {
    channelId: number | null;
    eventId: number | null;
    provider: NotificationProvider;
    status: 'SENT' | 'FAILED' | 'DRY_RUN';
    httpStatus: number;
    payloadPreview: string;
    errorMessage?: string;
  }): NotificationLog {
    const now = new Date().toISOString();
    const res = this.db
      .prepare(`
        INSERT INTO notification_logs (
          channel_id, event_id, provider, status, http_status,
          payload_preview, error_message, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
      `)
      .run(
        entry.channelId,
        entry.eventId,
        entry.provider,
        entry.status,
        entry.httpStatus,
        entry.payloadPreview.slice(0, 2000),
        (entry.errorMessage ?? '').slice(0, 400),
        now,
      );
    return this.db
      .prepare(`
        SELECT l.*, COALESCE(c.name, l.provider) AS channel_name
        FROM notification_logs l
        LEFT JOIN notification_channels c ON c.id = l.channel_id
        WHERE l.id = ?
      `)
      .get(Number(res.lastInsertRowid)) as unknown as NotificationLog;
  }

  listNotificationLogs(limit = 25): NotificationLog[] {
    return this.db
      .prepare(`
        SELECT l.*, COALESCE(c.name, l.provider) AS channel_name
        FROM notification_logs l
        LEFT JOIN notification_channels c ON c.id = l.channel_id
        ORDER BY l.created_at DESC, l.id DESC
        LIMIT ?
      `)
      .all(Math.min(Math.max(limit, 1), 100)) as unknown as NotificationLog[];
  }
}
