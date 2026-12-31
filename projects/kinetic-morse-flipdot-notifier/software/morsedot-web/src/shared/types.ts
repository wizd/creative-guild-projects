export type DeviceMode = "morse_clock" | "progress_bar" | "webhook" | "night_dnd";
export type Priority = "low" | "normal" | "high" | "critical";
export type DotColor = "yellow" | "orange";

export interface DotTelemetry {
  channel: number;       // 1..7
  color: DotColor;       // Phase 1 exact color order: [Y, Y, O, Y, O, O, Y]
  lit: boolean;          // true = 0 deg front face, false = 180 deg matte black back
  angleDeg: number;      // 0..180
  pulseUs: number;       // 550..2450 us
  moving: boolean;
}

export interface DndSchedule {
  enabled: boolean;
  startHour: number;
  startMin: number;
  endHour: number;
  endMin: number;
  allowCritical: boolean;
}

export interface DeviceConfig {
  wpm: number;
  staggerMs: number;
  flipDurationMs: number;
  maxConcurrentFlips: number;
  buzzerEnabled: boolean;
  muted: boolean;
  dnd: DndSchedule;
  simulatedTime: string | null; // Optional "HH:MM" override for testing DND/Clock
  deviceUrl: string;            // Optional physical ESP32-C3 IP e.g. http://192.168.1.50
}

export interface PomodoroSnapshot {
  phase: "idle" | "work" | "short_break";
  workSec: number;
  breakSec: number;
  elapsedSec: number;
  completedCycles: number;
}

export interface WebhookRule {
  id: string;
  name: string;
  matchSource: "github" | "generic" | "*";
  matchEvent: string;
  morseText: string;
  patternMask: number;  // 0..127 (0 = auto from morse)
  priority: Priority;
  sound: boolean;
  enabled: boolean;
}

export interface EventRecord {
  id: string;
  timestamp: string;
  source: string;
  eventType: string;
  text: string;
  morse: string;
  priority: Priority;
  suppressedByDnd: boolean;
  ruleId?: string;
}

export interface DeviceStatus {
  ok: boolean;
  mode: DeviceMode;
  muted: boolean;
  dndActive: boolean;
  servoPowerEn: boolean;
  pcaOeDisable: boolean;
  estCurrentMa: number;
  buzzerFreqHz: number;
  wallTime: string;
  queueDepth: number;
  activeText: string;
  activeMorse: string;
  progressPercent: number;
  progressLabel: string;
  pomodoro: PomodoroSnapshot;
  totalFlips: number;
  dots: DotTelemetry[];
  config: DeviceConfig;
  recentEvents: EventRecord[];
}

export const PHASE1_DOT_COLORS: readonly DotColor[] = [
  "yellow",
  "yellow",
  "orange",
  "yellow",
  "orange",
  "orange",
  "yellow",
] as const;
