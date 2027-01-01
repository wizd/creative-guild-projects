import type { FocusSession } from './heatmap';
import { epochToUtcDateStr } from './heatmap';

export const FLASH_CAPACITY = 200;

/**
 * Deterministic 120-day realistic focus history dataset (up to 148 sessions)
 * so offline users can immediately explore the GitHub-style heatmap.
 */
export function generateDemoSessions(referenceDateIso = '2026-12-31'): FocusSession[] {
  const [y, m, d] = referenceDateIso.split('-').map(Number);
  const refMs = Date.UTC(y, m - 1, d, 16, 0, 0);
  const faceOptions = [5, 10, 15, 25, 45, 60];
  const sessions: FocusSession[] = [];

  // Simple deterministic LCG so demo data & screenshots are 100% reproducible
  let seed = 20261231;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };

  let seq = 1;
  for (let daysAgo = 330; daysAgo >= 0; daysAgo--) {
    const dayMs = refMs - daysAgo * 86400_000;
    const dow = new Date(dayMs).getUTCDay();
    const activeProb = daysAgo <= 14 ? 0.92 : dow === 0 || dow === 6 ? 0.28 : 0.48;
    if (rand() > activeProb) continue;

    const countToday = daysAgo <= 10 ? 1 + Math.floor(rand() * 2) : 1 + (rand() > 0.72 ? 1 : 0);
    for (let k = 0; k < countToday; k++) {
      const r = rand();
      const faceIdx = r < 0.08 ? 0 : r < 0.16 ? 1 : r < 0.30 ? 2 : r < 0.65 ? 3 : r < 0.88 ? 4 : 5;
      const planned = faceOptions[faceIdx];
      const completed = rand() > 0.1;
      const elapsedSec = completed ? planned * 60 : Math.max(300, Math.round(planned * 60 * (0.45 + rand() * 0.45)));
      const endEpochSec = Math.floor((dayMs - (3 - k) * 3600_000) / 1000);
      sessions.push({
        id: `demo-${seq++}`,
        endEpochSec,
        elapsedSeconds: elapsedSec,
        plannedMinutes: planned,
        faceIndex: faceIdx,
        completed,
      });
    }
  }

  return sessions.slice(-FLASH_CAPACITY);
}

/**
 * Parses either firmware JSON (`{ sessions: [...] }`), raw JSON array, or CSV history.
 */
export function parseImportedHistory(rawText: string): FocusSession[] {
  const trimmed = rawText.trim();
  if (!trimmed) {
    throw new Error('Empty import file');
  }

  if (trimmed.startsWith('{') || trimmed.startsWith('[')) {
    const parsed = JSON.parse(trimmed) as unknown;
    const arr = Array.isArray(parsed)
      ? parsed
      : typeof parsed === 'object' && parsed !== null && Array.isArray((parsed as { sessions?: unknown }).sessions)
        ? (parsed as { sessions: unknown[] }).sessions
        : null;
    if (!arr) {
      throw new Error('JSON must be an array or an object with a "sessions" array');
    }
    const result: FocusSession[] = [];
    for (let i = 0; i < arr.length; i++) {
      const item = arr[i] as Record<string, unknown>;
      const endEpochSec = Number(item.endEpochSec ?? item.timestamp ?? 0);
      const elapsedSeconds = Number(item.elapsedSeconds ?? Number(item.minutes ?? 0) * 60);
      const plannedMinutes = Number(item.plannedMinutes ?? Math.max(1, Math.round(elapsedSeconds / 60)));
      const faceIndex = Number(item.faceIndex ?? 3);
      const completed = item.completed === undefined ? true : Boolean(item.completed);

      if (!Number.isFinite(endEpochSec) || endEpochSec <= 0 || !Number.isFinite(elapsedSeconds) || elapsedSeconds <= 0) {
        continue;
      }
      result.push({
        id: typeof item.id === 'string' ? item.id : `imp-${endEpochSec}-${i}`,
        endEpochSec: Math.floor(endEpochSec),
        elapsedSeconds: Math.floor(elapsedSeconds),
        plannedMinutes: Math.max(1, Math.min(180, Math.round(plannedMinutes))),
        faceIndex: Math.max(0, Math.min(5, Math.floor(faceIndex))),
        completed,
      });
    }
    if (result.length === 0) {
      throw new Error('No valid focus session entries found in JSON');
    }
    return result.sort((a, b) => a.endEpochSec - b.endEpochSec).slice(-FLASH_CAPACITY);
  }

  // CSV format: date_or_epoch,elapsed_seconds,planned_minutes,face_index,completed
  const lines = trimmed.split(/\r?\n/).filter((l) => l.trim().length > 0);
  const startIdx = lines[0].toLowerCase().includes('elapsed') ? 1 : 0;
  const result: FocusSession[] = [];
  for (let i = startIdx; i < lines.length; i++) {
    const cols = lines[i].split(',').map((c) => c.trim());
    if (cols.length < 2) continue;
    const rawTime = cols[0];
    const endEpochSec = /^\d+$/.test(rawTime)
      ? Number(rawTime)
      : Math.floor(Date.parse(rawTime) / 1000);
    const elapsedSeconds = Number(cols[1]);
    const plannedMinutes = Number(cols[2] ?? Math.max(1, Math.round(elapsedSeconds / 60)));
    const faceIndex = Number(cols[3] ?? 3);
    const completed = cols[4] ? cols[4].toLowerCase() !== 'false' && cols[4] !== '0' : true;
    if (!Number.isFinite(endEpochSec) || endEpochSec <= 0 || !Number.isFinite(elapsedSeconds) || elapsedSeconds <= 0) {
      continue;
    }
    result.push({
      id: `csv-${endEpochSec}-${i}`,
      endEpochSec: Math.floor(endEpochSec),
      elapsedSeconds: Math.floor(elapsedSeconds),
      plannedMinutes: Math.max(1, Math.min(180, Math.round(plannedMinutes))),
      faceIndex: Math.max(0, Math.min(5, Math.floor(faceIndex))),
      completed,
    });
  }
  if (result.length === 0) {
    throw new Error('No valid focus session rows found in CSV');
  }
  return result.sort((a, b) => a.endEpochSec - b.endEpochSec).slice(-FLASH_CAPACITY);
}

export function exportSessionsToJson(sessions: readonly FocusSession[]): string {
  return JSON.stringify(
    {
      version: 1,
      device: 'StudyFocus-Flip',
      capacity: FLASH_CAPACITY,
      count: sessions.length,
      sessions: sessions.map(({ endEpochSec, elapsedSeconds, plannedMinutes, faceIndex, completed }) => ({
        endEpochSec,
        elapsedSeconds,
        plannedMinutes,
        faceIndex,
        completed,
      })),
    },
    null,
    2,
  );
}

export function exportSessionsToCsv(sessions: readonly FocusSession[]): string {
  const header = 'date_utc,elapsed_seconds,planned_minutes,face_index,completed';
  const rows = sessions.map(
    (s) =>
      `${epochToUtcDateStr(s.endEpochSec)}T12:00:00Z,${s.elapsedSeconds},${s.plannedMinutes},${s.faceIndex},${s.completed}`,
  );
  return [header, ...rows].join('\n');
}
