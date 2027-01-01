import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { DatabaseSync } from "node:sqlite";
import type { FrameConfig, PhotoRecord, PhotoSource } from "./types.js";

export const DEFAULT_CONFIG: FrameConfig = {
  frameName: "客厅的 MemoFrame",
  slideIntervalSec: 12,
  kenBurnsEnabled: true,
  showClock: true,
  weatherLabel: "晴 22°C · 客厅",
  nightSleepEnabled: true,
  nightStart: "22:30",
  nightEnd: "07:00",
  autoBrightnessEnabled: true,
  luxSleepThreshold: 3,
  uploadToken: "",
};

interface PhotoRow {
  id: string;
  filename: string;
  thumb_filename: string;
  sender_name: string;
  caption: string;
  source: PhotoSource;
  width: number;
  height: number;
  orig_orientation: number;
  file_size: number;
  is_favorite: number;
  heart_count: number;
  last_hearted_at: string | null;
  created_at: string;
}

function mapPhoto(row: PhotoRow): PhotoRecord {
  return {
    id: row.id,
    filename: row.filename,
    thumbFilename: row.thumb_filename,
    senderName: row.sender_name,
    caption: row.caption,
    source: row.source,
    width: row.width,
    height: row.height,
    origOrientation: row.orig_orientation,
    fileSize: row.file_size,
    isFavorite: row.is_favorite === 1,
    heartCount: row.heart_count,
    lastHeartedAt: row.last_hearted_at,
    createdAt: row.created_at,
  };
}

export class MemoFrameDB {
  private readonly db: DatabaseSync;

  constructor(dbPath: string, initialUploadToken?: string) {
    fs.mkdirSync(path.dirname(dbPath), { recursive: true });
    this.db = new DatabaseSync(dbPath);
    this.db.exec("PRAGMA journal_mode = WAL;");
    this.db.exec("PRAGMA foreign_keys = ON;");
    this.migrate(initialUploadToken);
  }

  private migrate(initialUploadToken?: string): void {
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS photos (
        id TEXT PRIMARY KEY,
        filename TEXT NOT NULL,
        thumb_filename TEXT NOT NULL,
        sender_name TEXT NOT NULL,
        caption TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL DEFAULT 'web',
        width INTEGER NOT NULL,
        height INTEGER NOT NULL,
        orig_orientation INTEGER NOT NULL DEFAULT 1,
        file_size INTEGER NOT NULL DEFAULT 0,
        is_favorite INTEGER NOT NULL DEFAULT 0,
        heart_count INTEGER NOT NULL DEFAULT 0,
        last_hearted_at TEXT,
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS reactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        photo_id TEXT NOT NULL REFERENCES photos(id) ON DELETE CASCADE,
        kind TEXT NOT NULL DEFAULT 'heart',
        device_label TEXT NOT NULL DEFAULT 'Living Room Frame',
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL,
        updated_at TEXT NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_photos_created_at ON photos(created_at DESC);
      CREATE INDEX IF NOT EXISTS idx_reactions_photo_id ON reactions(photo_id);
    `);

    const existing = this.db
      .prepare("SELECT value FROM settings WHERE key = 'config'")
      .get() as { value: string } | undefined;

    if (!existing) {
      const token =
        initialUploadToken && initialUploadToken.trim().length > 0
          ? initialUploadToken.trim()
          : crypto.randomBytes(6).toString("hex");
      const initial: FrameConfig = { ...DEFAULT_CONFIG, uploadToken: token };
      this.db
        .prepare("INSERT INTO settings (key, value, updated_at) VALUES ('config', ?, ?)")
        .run(JSON.stringify(initial), new Date().toISOString());
    }
  }

  ping(): boolean {
    const row = this.db.prepare("SELECT 1 AS ok").get() as { ok: number } | undefined;
    return row?.ok === 1;
  }

  getConfig(): FrameConfig {
    const row = this.db
      .prepare("SELECT value FROM settings WHERE key = 'config'")
      .get() as { value: string } | undefined;
    if (!row) return { ...DEFAULT_CONFIG };
    const parsed = JSON.parse(row.value) as Partial<FrameConfig>;
    return { ...DEFAULT_CONFIG, ...parsed };
  }

  updateConfig(patch: Partial<FrameConfig>): FrameConfig {
    const cur = this.getConfig();
    const next: FrameConfig = {
      ...cur,
      ...patch,
      slideIntervalSec: Math.min(
        300,
        Math.max(3, Number(patch.slideIntervalSec ?? cur.slideIntervalSec)),
      ),
      luxSleepThreshold: Math.min(
        50,
        Math.max(0, Number(patch.luxSleepThreshold ?? cur.luxSleepThreshold)),
      ),
    };
    this.db
      .prepare(
        "INSERT INTO settings (key, value, updated_at) VALUES ('config', ?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
      )
      .run(JSON.stringify(next), new Date().toISOString());
    return next;
  }

  insertPhoto(input: {
    id: string;
    filename: string;
    thumbFilename: string;
    senderName: string;
    caption: string;
    source: PhotoSource;
    width: number;
    height: number;
    origOrientation: number;
    fileSize: number;
    createdAt?: string;
  }): PhotoRecord {
    const createdAt = input.createdAt ?? new Date().toISOString();
    this.db
      .prepare(
        `INSERT INTO photos
          (id, filename, thumb_filename, sender_name, caption, source, width, height, orig_orientation, file_size, is_favorite, heart_count, last_hearted_at, created_at)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, NULL, ?)`,
      )
      .run(
        input.id,
        input.filename,
        input.thumbFilename,
        input.senderName,
        input.caption,
        input.source,
        input.width,
        input.height,
        input.origOrientation,
        input.fileSize,
        createdAt,
      );
    return this.getPhotoById(input.id)!;
  }

  listPhotos(options?: { favoriteOnly?: boolean; limit?: number }): PhotoRecord[] {
    const limit = Math.min(200, Math.max(1, options?.limit ?? 100));
    const rows = options?.favoriteOnly
      ? (this.db
          .prepare("SELECT * FROM photos WHERE is_favorite = 1 ORDER BY created_at DESC LIMIT ?")
          .all(limit) as unknown as PhotoRow[])
      : (this.db
          .prepare("SELECT * FROM photos ORDER BY created_at DESC LIMIT ?")
          .all(limit) as unknown as PhotoRow[]);
    return rows.map(mapPhoto);
  }

  getPhotoById(id: string): PhotoRecord | null {
    const row = this.db
      .prepare("SELECT * FROM photos WHERE id = ?")
      .get(id) as unknown as PhotoRow | undefined;
    return row ? mapPhoto(row) : null;
  }

  countPhotos(): number {
    const row = this.db.prepare("SELECT COUNT(*) AS cnt FROM photos").get() as { cnt: number };
    return row.cnt;
  }

  addHeartReaction(id: string, deviceLabel = "客厅相框"): PhotoRecord | null {
    const existing = this.getPhotoById(id);
    if (!existing) return null;
    const now = new Date().toISOString();
    this.db
      .prepare("INSERT INTO reactions (photo_id, kind, device_label, created_at) VALUES (?, 'heart', ?, ?)")
      .run(id, deviceLabel, now);
    this.db
      .prepare(
        "UPDATE photos SET heart_count = heart_count + 1, is_favorite = 1, last_hearted_at = ? WHERE id = ?",
      )
      .run(now, id);
    return this.getPhotoById(id);
  }

  toggleFavorite(id: string, desired?: boolean): PhotoRecord | null {
    const existing = this.getPhotoById(id);
    if (!existing) return null;
    const nextVal = desired === undefined ? (existing.isFavorite ? 0 : 1) : desired ? 1 : 0;
    this.db.prepare("UPDATE photos SET is_favorite = ? WHERE id = ?").run(nextVal, id);
    return this.getPhotoById(id);
  }

  deletePhoto(id: string): PhotoRecord | null {
    const existing = this.getPhotoById(id);
    if (!existing) return null;
    this.db.prepare("DELETE FROM photos WHERE id = ?").run(id);
    return existing;
  }

  close(): void {
    this.db.close();
  }
}
