import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import {
  DEFAULT_DITHER_OPTIONS,
  type ArtworkRecord,
  type DeviceRecord,
  type DitherOptions,
  type PlaylistRecord,
} from '../shared/types.js';
import { ditherToEpd6, encodePng } from './dither.js';
import { generateProceduralArtwork } from './procedural-art.js';

export class VoiceCanvasStore {
  public readonly db: DatabaseSync;
  public readonly dataDir: string;
  public readonly mediaDir: string;

  constructor(dataDir: string) {
    this.dataDir = dataDir;
    this.mediaDir = path.join(dataDir, 'media');
    fs.mkdirSync(this.mediaDir, { recursive: true });

    const dbPath = path.join(dataDir, 'voicecanvas.db');
    this.db = new DatabaseSync(dbPath);
    this.db.exec('PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON;');
    this.initSchema();
  }

  private initSchema(): void {
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS artworks (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        prompt TEXT NOT NULL,
        style TEXT NOT NULL,
        adapter TEXT NOT NULL,
        source_type TEXT NOT NULL,
        width INTEGER NOT NULL,
        height INTEGER NOT NULL,
        dither_options_json TEXT NOT NULL,
        sha256 TEXT NOT NULL,
        crc32 INTEGER NOT NULL,
        epd_size_bytes INTEGER NOT NULL,
        histogram_json TEXT NOT NULL,
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS playlists (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        description TEXT NOT NULL,
        rotation_minutes INTEGER NOT NULL DEFAULT 60,
        active_hours_start INTEGER NOT NULL DEFAULT 7,
        active_hours_end INTEGER NOT NULL DEFAULT 23,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS playlist_items (
        playlist_id TEXT NOT NULL,
        artwork_id TEXT NOT NULL,
        position INTEGER NOT NULL,
        PRIMARY KEY (playlist_id, artwork_id),
        FOREIGN KEY (playlist_id) REFERENCES playlists(id) ON DELETE CASCADE,
        FOREIGN KEY (artwork_id) REFERENCES artworks(id) ON DELETE CASCADE
      );

      CREATE TABLE IF NOT EXISTS devices (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        location TEXT NOT NULL,
        token TEXT NOT NULL,
        orientation TEXT NOT NULL DEFAULT 'landscape',
        sleep_minutes INTEGER NOT NULL DEFAULT 60,
        active_playlist_id TEXT,
        pinned_artwork_id TEXT,
        current_artwork_id TEXT,
        last_battery_mv INTEGER,
        last_battery_pct INTEGER,
        last_rssi INTEGER,
        last_wake_reason TEXT,
        firmware_version TEXT,
        last_seen_at TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY (active_playlist_id) REFERENCES playlists(id) ON DELETE SET NULL,
        FOREIGN KEY (pinned_artwork_id) REFERENCES artworks(id) ON DELETE SET NULL,
        FOREIGN KEY (current_artwork_id) REFERENCES artworks(id) ON DELETE SET NULL
      );

      CREATE TABLE IF NOT EXISTS device_telemetry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_id TEXT NOT NULL,
        battery_mv INTEGER,
        battery_pct INTEGER,
        rssi INTEGER,
        wake_reason TEXT,
        firmware_version TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
      );
    `);
  }

  public mediaPaths(artworkId: string): { original: string; preview: string; epd6: string } {
    return {
      original: path.join(this.mediaDir, `${artworkId}.original.png`),
      preview: path.join(this.mediaDir, `${artworkId}.preview.png`),
      epd6: path.join(this.mediaDir, `${artworkId}.epd6`),
    };
  }

  public seedIfEmpty(): void {
    const countRow = this.db.prepare('SELECT COUNT(*) AS cnt FROM artworks').get() as { cnt: number };
    if (countRow.cnt > 0) return;

    const samples: Array<{ title: string; prompt: string; style: 'ink-wash' | 'ukiyo-sunset' | 'bauhaus' }> = [
      {
        title: '晚渡 · Evening Ferry',
        prompt: 'Misty ink-wash mountains at dusk with a crimson sun and lone ferryboat',
        style: 'ink-wash',
      },
      {
        title: '赤日沧浪 · Crimson Wave',
        prompt: 'Ukiyo-e sunset over indigo ocean waves and snow mountain peak',
        style: 'ukiyo-sunset',
      },
      {
        title: '包豪斯构图 · Bauhaus No. 61',
        prompt: 'Bauhaus geometric museum composition in red, indigo, ochre and matte black',
        style: 'bauhaus',
      },
    ];

    const createdIds: string[] = [];
    for (const sample of samples) {
      const { image, resolvedStyle } = generateProceduralArtwork(sample.prompt, sample.style);
      const originalPng = encodePng(image);
      const dithered = ditherToEpd6(image, DEFAULT_DITHER_OPTIONS);
      const art = this.saveArtwork({
        title: sample.title,
        prompt: sample.prompt,
        style: resolvedStyle,
        adapter: 'offline-procedural',
        sourceType: 'text',
        ditherOptions: DEFAULT_DITHER_OPTIONS,
        originalPng,
        previewPng: dithered.previewPng,
        epd6Buffer: dithered.epd6Buffer,
        crc32: dithered.crc32,
        histogram: dithered.histogram,
      });
      createdIds.push(art.id);
    }

    const playlist = this.createPlaylist({
      name: 'Gallery Highlights · 画廊精选',
      description: 'Curated 6-color Spectra 6 showcase rotating every 60 minutes',
      rotationMinutes: 60,
      activeHoursStart: 7,
      activeHoursEnd: 23,
      artworkIds: createdIds,
    });

    this.createDevice({
      id: 'vc-frame-01',
      name: 'Living Room Frame · 客厅画框',
      location: 'Main Wall (Landscape)',
      orientation: 'landscape',
      sleepMinutes: 60,
      activePlaylistId: playlist.id,
      pinnedArtworkId: null,
      token: 'vc_demo_frame_token_local_only',
    });
  }

  public saveArtwork(input: {
    id?: string;
    title: string;
    prompt: string;
    style: string;
    adapter: string;
    sourceType: 'text' | 'voice' | 'upload';
    ditherOptions: DitherOptions;
    originalPng: Buffer;
    previewPng: Buffer;
    epd6Buffer: Buffer;
    crc32: number;
    histogram: Record<string, number>;
  }): ArtworkRecord {
    const id = input.id || `art_${crypto.randomBytes(6).toString('hex')}`;
    const paths = this.mediaPaths(id);
    fs.writeFileSync(paths.original, input.originalPng);
    fs.writeFileSync(paths.preview, input.previewPng);
    fs.writeFileSync(paths.epd6, input.epd6Buffer);

    const sha256 = crypto.createHash('sha256').update(input.epd6Buffer).digest('hex');
    const createdAt = new Date().toISOString();

    this.db
      .prepare(
        `INSERT INTO artworks
         (id, title, prompt, style, adapter, source_type, width, height, dither_options_json, sha256, crc32, epd_size_bytes, histogram_json, created_at)
         VALUES (?, ?, ?, ?, ?, ?, 800, 480, ?, ?, ?, ?, ?, ?)`,
      )
      .run(
        id,
        input.title,
        input.prompt,
        input.style,
        input.adapter,
        input.sourceType,
        JSON.stringify(input.ditherOptions),
        sha256,
        input.crc32 >>> 0,
        input.epd6Buffer.length,
        JSON.stringify(input.histogram),
        createdAt,
      );

    return this.getArtwork(id)!;
  }

  public updateArtworkDither(
    id: string,
    ditherOptions: DitherOptions,
    previewPng: Buffer,
    epd6Buffer: Buffer,
    crc32Val: number,
    histogram: Record<string, number>,
  ): ArtworkRecord | null {
    const existing = this.getArtwork(id);
    if (!existing) return null;
    const paths = this.mediaPaths(id);
    fs.writeFileSync(paths.preview, previewPng);
    fs.writeFileSync(paths.epd6, epd6Buffer);
    const sha256 = crypto.createHash('sha256').update(epd6Buffer).digest('hex');
    this.db
      .prepare(
        `UPDATE artworks SET dither_options_json = ?, sha256 = ?, crc32 = ?, epd_size_bytes = ?, histogram_json = ? WHERE id = ?`,
      )
      .run(JSON.stringify(ditherOptions), sha256, crc32Val >>> 0, epd6Buffer.length, JSON.stringify(histogram), id);
    return this.getArtwork(id);
  }

  private mapArtwork(row: Record<string, unknown>): ArtworkRecord {
    return {
      id: String(row.id),
      title: String(row.title),
      prompt: String(row.prompt),
      style: String(row.style),
      adapter: String(row.adapter),
      sourceType: String(row.source_type) as ArtworkRecord['sourceType'],
      width: Number(row.width),
      height: Number(row.height),
      ditherOptions: JSON.parse(String(row.dither_options_json)) as DitherOptions,
      sha256: String(row.sha256),
      crc32: Number(row.crc32),
      epdSizeBytes: Number(row.epd_size_bytes),
      paletteHistogram: JSON.parse(String(row.histogram_json)) as Record<string, number>,
      createdAt: String(row.created_at),
    };
  }

  public listArtworks(): ArtworkRecord[] {
    const rows = this.db.prepare('SELECT * FROM artworks ORDER BY created_at DESC').all() as Array<Record<string, unknown>>;
    return rows.map((r) => this.mapArtwork(r));
  }

  public getArtwork(id: string): ArtworkRecord | null {
    const row = this.db.prepare('SELECT * FROM artworks WHERE id = ?').get(id) as Record<string, unknown> | undefined;
    return row ? this.mapArtwork(row) : null;
  }

  public deleteArtwork(id: string): boolean {
    const res = this.db.prepare('DELETE FROM artworks WHERE id = ?').run(id);
    if (res.changes > 0) {
      const paths = this.mediaPaths(id);
      for (const p of [paths.original, paths.preview, paths.epd6]) {
        if (fs.existsSync(p)) fs.unlinkSync(p);
      }
      return true;
    }
    return false;
  }

  public listPlaylists(): PlaylistRecord[] {
    const rows = this.db.prepare('SELECT * FROM playlists ORDER BY created_at DESC').all() as Array<Record<string, unknown>>;
    const getItems = this.db.prepare('SELECT artwork_id FROM playlist_items WHERE playlist_id = ? ORDER BY position ASC');
    return rows.map((r) => {
      const items = getItems.all(String(r.id)) as Array<{ artwork_id: string }>;
      return {
        id: String(r.id),
        name: String(r.name),
        description: String(r.description),
        rotationMinutes: Number(r.rotation_minutes),
        activeHoursStart: Number(r.active_hours_start),
        activeHoursEnd: Number(r.active_hours_end),
        artworkIds: items.map((i) => i.artwork_id),
        createdAt: String(r.created_at),
        updatedAt: String(r.updated_at),
      };
    });
  }

  public getPlaylist(id: string): PlaylistRecord | null {
    return this.listPlaylists().find((p) => p.id === id) || null;
  }

  public createPlaylist(input: {
    name: string;
    description?: string;
    rotationMinutes?: number;
    activeHoursStart?: number;
    activeHoursEnd?: number;
    artworkIds?: string[];
  }): PlaylistRecord {
    const id = `pl_${crypto.randomBytes(5).toString('hex')}`;
    const now = new Date().toISOString();
    this.db
      .prepare(
        `INSERT INTO playlists (id, name, description, rotation_minutes, active_hours_start, active_hours_end, created_at, updated_at)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?)`,
      )
      .run(
        id,
        input.name,
        input.description ?? '',
        Math.max(5, Math.min(1440, input.rotationMinutes ?? 60)),
        input.activeHoursStart ?? 7,
        input.activeHoursEnd ?? 23,
        now,
        now,
      );
    this.setPlaylistItems(id, input.artworkIds ?? []);
    return this.getPlaylist(id)!;
  }

  public updatePlaylist(
    id: string,
    input: Partial<{
      name: string;
      description: string;
      rotationMinutes: number;
      activeHoursStart: number;
      activeHoursEnd: number;
      artworkIds: string[];
    }>,
  ): PlaylistRecord | null {
    const cur = this.getPlaylist(id);
    if (!cur) return null;
    const now = new Date().toISOString();
    this.db
      .prepare(
        `UPDATE playlists SET name = ?, description = ?, rotation_minutes = ?, active_hours_start = ?, active_hours_end = ?, updated_at = ? WHERE id = ?`,
      )
      .run(
        input.name ?? cur.name,
        input.description ?? cur.description,
        Math.max(5, Math.min(1440, input.rotationMinutes ?? cur.rotationMinutes)),
        input.activeHoursStart ?? cur.activeHoursStart,
        input.activeHoursEnd ?? cur.activeHoursEnd,
        now,
        id,
      );
    if (input.artworkIds) {
      this.setPlaylistItems(id, input.artworkIds);
    }
    return this.getPlaylist(id);
  }

  private setPlaylistItems(playlistId: string, artworkIds: string[]): void {
    this.db.prepare('DELETE FROM playlist_items WHERE playlist_id = ?').run(playlistId);
    const ins = this.db.prepare('INSERT OR IGNORE INTO playlist_items (playlist_id, artwork_id, position) VALUES (?, ?, ?)');
    let pos = 0;
    for (const artId of artworkIds) {
      if (this.getArtwork(artId)) {
        ins.run(playlistId, artId, pos++);
      }
    }
  }

  public deletePlaylist(id: string): boolean {
    return this.db.prepare('DELETE FROM playlists WHERE id = ?').run(id).changes > 0;
  }

  private mapDevice(row: Record<string, unknown>): DeviceRecord {
    return {
      id: String(row.id),
      name: String(row.name),
      location: String(row.location),
      token: String(row.token),
      orientation: row.orientation === 'portrait' ? 'portrait' : 'landscape',
      sleepMinutes: Number(row.sleep_minutes),
      activePlaylistId: row.active_playlist_id ? String(row.active_playlist_id) : null,
      pinnedArtworkId: row.pinned_artwork_id ? String(row.pinned_artwork_id) : null,
      currentArtworkId: row.current_artwork_id ? String(row.current_artwork_id) : null,
      lastBatteryMv: row.last_battery_mv != null ? Number(row.last_battery_mv) : null,
      lastBatteryPct: row.last_battery_pct != null ? Number(row.last_battery_pct) : null,
      lastRssi: row.last_rssi != null ? Number(row.last_rssi) : null,
      lastWakeReason: row.last_wake_reason ? String(row.last_wake_reason) : null,
      firmwareVersion: row.firmware_version ? String(row.firmware_version) : null,
      lastSeenAt: row.last_seen_at ? String(row.last_seen_at) : null,
      createdAt: String(row.created_at),
    };
  }

  public listDevices(): DeviceRecord[] {
    const rows = this.db.prepare('SELECT * FROM devices ORDER BY created_at ASC').all() as Array<Record<string, unknown>>;
    return rows.map((r) => this.mapDevice(r));
  }

  public getDevice(id: string): DeviceRecord | null {
    const row = this.db.prepare('SELECT * FROM devices WHERE id = ?').get(id) as Record<string, unknown> | undefined;
    return row ? this.mapDevice(row) : null;
  }

  public createDevice(input: {
    id?: string;
    name: string;
    location?: string;
    orientation?: 'landscape' | 'portrait';
    sleepMinutes?: number;
    activePlaylistId?: string | null;
    pinnedArtworkId?: string | null;
    token?: string;
  }): DeviceRecord {
    const id = input.id || `vc-${crypto.randomBytes(4).toString('hex')}`;
    const token = input.token || `vc_${crypto.randomBytes(16).toString('hex')}`;
    const now = new Date().toISOString();
    this.db
      .prepare(
        `INSERT INTO devices
         (id, name, location, token, orientation, sleep_minutes, active_playlist_id, pinned_artwork_id, created_at)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      )
      .run(
        id,
        input.name,
        input.location ?? '',
        token,
        input.orientation ?? 'landscape',
        Math.max(5, Math.min(1440, input.sleepMinutes ?? 60)),
        input.activePlaylistId ?? null,
        input.pinnedArtworkId ?? null,
        now,
      );
    return this.getDevice(id)!;
  }

  public updateDevice(
    id: string,
    patch: Partial<{
      name: string;
      location: string;
      orientation: 'landscape' | 'portrait';
      sleepMinutes: number;
      activePlaylistId: string | null;
      pinnedArtworkId: string | null;
      currentArtworkId: string | null;
    }>,
  ): DeviceRecord | null {
    const cur = this.getDevice(id);
    if (!cur) return null;
    this.db
      .prepare(
        `UPDATE devices SET name = ?, location = ?, orientation = ?, sleep_minutes = ?,
         active_playlist_id = ?, pinned_artwork_id = ?, current_artwork_id = ? WHERE id = ?`,
      )
      .run(
        patch.name ?? cur.name,
        patch.location ?? cur.location,
        patch.orientation ?? cur.orientation,
        Math.max(5, Math.min(1440, patch.sleepMinutes ?? cur.sleepMinutes)),
        patch.activePlaylistId !== undefined ? patch.activePlaylistId : cur.activePlaylistId,
        patch.pinnedArtworkId !== undefined ? patch.pinnedArtworkId : cur.pinnedArtworkId,
        patch.currentArtworkId !== undefined ? patch.currentArtworkId : cur.currentArtworkId,
        id,
      );
    return this.getDevice(id);
  }

  public recordTelemetry(
    deviceId: string,
    t: { batteryMv?: number; batteryPct?: number; rssi?: number; wakeReason?: string; firmwareVersion?: string },
  ): DeviceRecord | null {
    const dev = this.getDevice(deviceId);
    if (!dev) return null;
    const now = new Date().toISOString();
    this.db
      .prepare(
        `INSERT INTO device_telemetry (device_id, battery_mv, battery_pct, rssi, wake_reason, firmware_version, created_at)
         VALUES (?, ?, ?, ?, ?, ?, ?)`,
      )
      .run(deviceId, t.batteryMv ?? null, t.batteryPct ?? null, t.rssi ?? null, t.wakeReason ?? null, t.firmwareVersion ?? null, now);
    this.db
      .prepare(
        `UPDATE devices SET last_battery_mv = COALESCE(?, last_battery_mv),
         last_battery_pct = COALESCE(?, last_battery_pct),
         last_rssi = COALESCE(?, last_rssi),
         last_wake_reason = COALESCE(?, last_wake_reason),
         firmware_version = COALESCE(?, firmware_version),
         last_seen_at = ? WHERE id = ?`,
      )
      .run(t.batteryMv ?? null, t.batteryPct ?? null, t.rssi ?? null, t.wakeReason ?? null, t.firmwareVersion ?? null, now, deviceId);
    return this.getDevice(deviceId);
  }

  public deleteDevice(id: string): boolean {
    return this.db.prepare('DELETE FROM devices WHERE id = ?').run(id).changes > 0;
  }

  /**
   * Resolve which artwork a waking ESP32-S3 device should display right now:
   *  1. Pinned artwork (e.g. just created via PTT voice press or manually pushed)
   *  2. Deterministic time-slot item from active playlist
   *  3. Most recent gallery artwork
   */
  public resolveNextArtworkForDevice(device: DeviceRecord, nowMs = Date.now()): { artwork: ArtworkRecord | null; sleepSeconds: number } {
    if (device.pinnedArtworkId) {
      const pinned = this.getArtwork(device.pinnedArtworkId);
      if (pinned) {
        return { artwork: pinned, sleepSeconds: device.sleepMinutes * 60 };
      }
    }

    if (device.activePlaylistId) {
      const pl = this.getPlaylist(device.activePlaylistId);
      if (pl && pl.artworkIds.length > 0) {
        const slot = Math.floor(nowMs / (pl.rotationMinutes * 60_000));
        const artId = pl.artworkIds[slot % pl.artworkIds.length];
        const art = this.getArtwork(artId);
        if (art) {
          return { artwork: art, sleepSeconds: pl.rotationMinutes * 60 };
        }
      }
    }

    const all = this.listArtworks();
    return { artwork: all[0] ?? null, sleepSeconds: device.sleepMinutes * 60 };
  }

  public close(): void {
    this.db.close();
  }
}
