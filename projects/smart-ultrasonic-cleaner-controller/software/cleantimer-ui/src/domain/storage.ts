import { SafetyFault } from './simulator';

export interface CleaningLogEntry {
  id: string;
  timestamp: string;
  recipeName: string;
  durationSec: number;
  degasSummary: string;
  peakTempC: number;
  status: 'COMPLETED' | 'ABORTED' | 'FAULT';
  faultCode: SafetyFault;
  fluidNote: string;
}

const LOGS_KEY = 'cleantimer_ultra_logs_v1';
const CUSTOM_RECIPES_KEY = 'cleantimer_ultra_custom_recipes_v1';

export const SEED_LOGS: CleaningLogEntry[] = [
  {
    id: 'seed-1',
    timestamp: '2026-12-31 10:15',
    recipeName: 'PCB 助焊剂脉冲除气',
    durationSec: 300,
    degasSummary: '脉冲 3s/1s (75%)',
    peakTempC: 40.3,
    status: 'COMPLETED',
    faultCode: 'NONE',
    fluidNote: 'ESP32-C3 主板焊接后水基洗板水清洗',
  },
  {
    id: 'seed-2',
    timestamp: '2026-12-31 11:40',
    recipeName: 'SLA 光固化树脂后处理',
    durationSec: 360,
    degasSummary: '脉冲 5s/2s (71%)',
    peakTempC: 26.4,
    status: 'COMPLETED',
    faultCode: 'NONE',
    fluidNote: '双槽密封水浴间接清洗（无加热安全模式）',
  },
  {
    id: 'seed-3',
    timestamp: '2026-12-31 13:05',
    recipeName: '金属表带 / 黄铜喷嘴温控洗',
    durationSec: 480,
    degasSummary: '脉冲 4s/1s (80%)',
    peakTempC: 45.2,
    status: 'COMPLETED',
    faultCode: 'NONE',
    fluidNote: '0.4mm 黄铜喷嘴与 316L 表带除油除积碳',
  },
];

export function loadLogs(): CleaningLogEntry[] {
  try {
    const raw = window.localStorage.getItem(LOGS_KEY);
    if (!raw) return SEED_LOGS;
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) && parsed.length > 0 ? parsed : SEED_LOGS;
  } catch {
    return SEED_LOGS;
  }
}

export function saveLogs(logs: CleaningLogEntry[]): void {
  try {
    window.localStorage.setItem(LOGS_KEY, JSON.stringify(logs.slice(0, 100)));
  } catch {
    // Ignore storage quota errors in restricted browsers
  }
}

export function loadCustomRecipes<T>(): T[] {
  try {
    const raw = window.localStorage.getItem(CUSTOM_RECIPES_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveCustomRecipes<T>(recipes: T[]): void {
  try {
    window.localStorage.setItem(CUSTOM_RECIPES_KEY, JSON.stringify(recipes));
  } catch {
    // Ignore storage quota errors
  }
}

export function logsToCsv(logs: CleaningLogEntry[]): string {
  const header = ['timestamp', 'recipe', 'duration_s', 'degas', 'peak_temp_c', 'status', 'fault', 'fluid_note'];
  const esc = (v: string | number) => `"${String(v).replaceAll('"', '""')}"`;
  const rows = logs.map((l) =>
    [
      l.timestamp,
      l.recipeName,
      l.durationSec,
      l.degasSummary,
      l.peakTempC.toFixed(1),
      l.status,
      l.faultCode,
      l.fluidNote,
    ]
      .map(esc)
      .join(','),
  );
  return [header.join(','), ...rows].join('\n');
}
