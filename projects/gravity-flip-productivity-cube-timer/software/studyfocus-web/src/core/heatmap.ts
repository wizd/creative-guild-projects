export interface FocusSession {
  id: string;
  endEpochSec: number;
  elapsedSeconds: number;
  plannedMinutes: number;
  faceIndex: number;
  completed: boolean;
}

export interface HeatmapDay {
  date: string; // YYYY-MM-DD (UTC)
  totalMinutes: number;
  sessionCount: number;
  completedCount: number;
  level: 0 | 1 | 2 | 3 | 4;
}

export interface HeatmapSummary {
  days: HeatmapDay[];
  weeks: HeatmapDay[][];
  totalMinutes: number;
  totalSessions: number;
  completedSessions: number;
  currentStreakDays: number;
  longestStreakDays: number;
  bestDayMinutes: number;
  byFaceMinutes: [number, number, number, number, number, number];
}

export function epochToUtcDateStr(epochSec: number): string {
  const d = new Date(epochSec * 1000);
  const y = d.getUTCFullYear();
  const m = String(d.getUTCMonth() + 1).padStart(2, '0');
  const day = String(d.getUTCDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

export function intensityLevel(minutes: number): 0 | 1 | 2 | 3 | 4 {
  if (minutes <= 0) return 0;
  if (minutes < 30) return 1;
  if (minutes < 75) return 2;
  if (minutes < 135) return 3;
  return 4;
}

export function buildHeatmap(
  sessions: readonly FocusSession[],
  referenceDateIso: string,
  totalWeeks = 26,
): HeatmapSummary {
  const byDay = new Map<string, { minutes: number; count: number; completed: number }>();
  const byFaceMinutes: [number, number, number, number, number, number] = [0, 0, 0, 0, 0, 0];

  let totalMinutes = 0;
  let completedSessions = 0;

  for (const s of sessions) {
    const mins = Math.max(1, Math.round(s.elapsedSeconds / 60));
    const dateKey = epochToUtcDateStr(s.endEpochSec);
    const cur = byDay.get(dateKey) ?? { minutes: 0, count: 0, completed: 0 };
    cur.minutes += mins;
    cur.count += 1;
    if (s.completed) {
      cur.completed += 1;
      completedSessions += 1;
    }
    byDay.set(dateKey, cur);
    totalMinutes += mins;

    if (s.faceIndex >= 0 && s.faceIndex < 6) {
      byFaceMinutes[s.faceIndex] += mins;
    }
  }

  // Align grid ending on the Saturday of referenceDateIso's week
  const refParts = referenceDateIso.split('-').map(Number);
  const refDate = new Date(Date.UTC(refParts[0], refParts[1] - 1, refParts[2]));
  const refDow = refDate.getUTCDay(); // 0=Sun..6=Sat
  const gridEnd = new Date(refDate.getTime() + (6 - refDow) * 86400_000);
  const totalDays = totalWeeks * 7;
  const gridStart = new Date(gridEnd.getTime() - (totalDays - 1) * 86400_000);

  const days: HeatmapDay[] = [];
  let bestDayMinutes = 0;

  for (let i = 0; i < totalDays; i++) {
    const curDate = new Date(gridStart.getTime() + i * 86400_000);
    const key = epochToUtcDateStr(Math.floor(curDate.getTime() / 1000));
    const agg = byDay.get(key);
    const mins = agg?.minutes ?? 0;
    if (mins > bestDayMinutes) bestDayMinutes = mins;
    days.push({
      date: key,
      totalMinutes: mins,
      sessionCount: agg?.count ?? 0,
      completedCount: agg?.completed ?? 0,
      level: intensityLevel(mins),
    });
  }

  const weeks: HeatmapDay[][] = [];
  for (let w = 0; w < totalWeeks; w++) {
    weeks.push(days.slice(w * 7, (w + 1) * 7));
  }

  // Compute streaks up to referenceDateIso
  let longestStreakDays = 0;
  let run = 0;
  for (const d of days) {
    if (d.date > referenceDateIso) break;
    if (d.totalMinutes > 0) {
      run += 1;
      if (run > longestStreakDays) longestStreakDays = run;
    } else {
      run = 0;
    }
  }

  // Current streak backwards from referenceDateIso (allow today empty if yesterday active)
  let currentStreakDays = 0;
  const activeUpToRef = days.filter((d) => d.date <= referenceDateIso);
  let idx = activeUpToRef.length - 1;
  if (idx >= 0 && activeUpToRef[idx].totalMinutes === 0) {
    idx -= 1;
  }
  while (idx >= 0 && activeUpToRef[idx].totalMinutes > 0) {
    currentStreakDays += 1;
    idx -= 1;
  }

  return {
    days,
    weeks,
    totalMinutes,
    totalSessions: sessions.length,
    completedSessions,
    currentStreakDays,
    longestStreakDays,
    bestDayMinutes,
    byFaceMinutes,
  };
}
