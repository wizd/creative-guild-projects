import { mkdirSync } from "node:fs";
import path from "node:path";
import Database from "better-sqlite3";

export type Db = Database.Database;

/** 只追加，不改已发布的条目；下标 + 1 即 user_version */
const MIGRATIONS = [
  `
  CREATE TABLE members (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    nickname      TEXT NOT NULL,
    avatar        TEXT NOT NULL,
    color         TEXT NOT NULL,
    wechat_openid TEXT,
    created_at    TEXT NOT NULL
  );
  CREATE TABLE tasks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    title        TEXT NOT NULL,
    status       TEXT NOT NULL CHECK (status IN ('todo','doing','done')),
    priority     TEXT NOT NULL CHECK (priority IN ('low','normal','high')),
    assignee_id  INTEGER REFERENCES members(id) ON DELETE SET NULL,
    due_date     TEXT,
    completed_at TEXT,
    created_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL
  );
  CREATE INDEX tasks_status_due ON tasks(status, due_date);
  CREATE INDEX tasks_assignee ON tasks(assignee_id);
  CREATE TABLE reminders (
    task_id    INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    member_id  INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    kind       TEXT NOT NULL CHECK (kind IN ('tomorrow','today','overdue')),
    due_date   TEXT NOT NULL,
    status     TEXT NOT NULL CHECK (status IN ('sent','failed')),
    attempts   INTEGER NOT NULL,
    error      TEXT,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (task_id, member_id, kind, due_date)
  );
  CREATE TABLE kv (key TEXT PRIMARY KEY, value TEXT NOT NULL);
  INSERT INTO kv VALUES ('rev', '0');
  `,
];

export function openDb(file: string): Db {
  if (file !== ":memory:") mkdirSync(path.dirname(file), { recursive: true });
  const db = new Database(file);
  db.pragma("journal_mode = WAL");
  db.pragma("foreign_keys = ON");
  db.pragma("busy_timeout = 5000");

  const version = db.pragma("user_version", { simple: true }) as number;
  if (version > MIGRATIONS.length) {
    db.close();
    throw new Error(
      `数据库版本 ${version} 比程序支持的 ${MIGRATIONS.length} 新，请升级程序`,
    );
  }
  for (let v = version; v < MIGRATIONS.length; v++) {
    db.transaction(() => {
      db.exec(MIGRATIONS[v]);
      db.pragma(`user_version = ${v + 1}`);
    })();
  }
  return db;
}

export function kvGet(db: Db, key: string): string | undefined {
  return db.prepare("SELECT value FROM kv WHERE key = ?").pluck().get(key) as
    | string
    | undefined;
}

export function kvSet(db: Db, key: string, value: string) {
  db.prepare(
    "INSERT INTO kv VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
  ).run(key, value);
}

export const currentRev = (db: Db) => Number(kvGet(db, "rev"));

export function bumpRev(db: Db): number {
  return Number(
    db
      .prepare(
        "UPDATE kv SET value = CAST(value AS INTEGER) + 1 WHERE key = 'rev' RETURNING value",
      )
      .pluck()
      .get(),
  );
}
