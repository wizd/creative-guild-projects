import {
  angleToPulseUs,
  encodeMorseSteps,
  encodeMorseString,
  isInDndWindow,
  morseUnitMs,
  type MorseStep,
} from "./morse.js";
import {
  PHASE1_DOT_COLORS,
  type DeviceConfig,
  type DeviceMode,
  type DeviceStatus,
  type DotTelemetry,
  type EventRecord,
  type PomodoroSnapshot,
  type Priority,
  type WebhookRule,
} from "./types.js";

const PRIORITY_RANK: Record<Priority, number> = {
  low: 0,
  normal: 1,
  high: 2,
  critical: 3,
};

interface QueuedNotification {
  seq: number;
  source: string;
  eventType: string;
  text: string;
  patternMask: number;
  priority: Priority;
  sound: boolean;
  ruleId?: string;
}

interface DotAnim {
  active: boolean;
  startDeg: number;
  targetDeg: number;
  elapsedMs: number;
}

export function defaultWebhookRules(): WebhookRule[] {
  return [
    {
      id: "gh-ci-fail",
      name: "GitHub Actions CI Failure",
      matchSource: "github",
      matchEvent: "workflow_run.failure",
      morseText: "SOS",
      patternMask: 0b01110111,
      priority: "critical",
      sound: true,
      enabled: true,
    },
    {
      id: "gh-ci-pass",
      name: "GitHub Actions CI Success",
      matchSource: "github",
      matchEvent: "workflow_run.success",
      morseText: "OK",
      patternMask: 0b01111111,
      priority: "normal",
      sound: true,
      enabled: true,
    },
    {
      id: "gen-mail-new",
      name: "New Priority Email",
      matchSource: "generic",
      matchEvent: "mail_new",
      morseText: "MAIL",
      patternMask: 0b00010101,
      priority: "normal",
      sound: true,
      enabled: true,
    },
    {
      id: "gen-stock-up",
      name: "Stock Alert Up",
      matchSource: "generic",
      matchEvent: "stock_up",
      morseText: "UP",
      patternMask: 0b01111000,
      priority: "high",
      sound: true,
      enabled: true,
    },
    {
      id: "gen-stock-down",
      name: "Stock Alert Down",
      matchSource: "generic",
      matchEvent: "stock_down",
      morseText: "DN",
      patternMask: 0b00000111,
      priority: "high",
      sound: true,
      enabled: true,
    },
  ];
}

export class MorseDotSimulator {
  private mode: DeviceMode = "webhook";
  private config: DeviceConfig = {
    wpm: 12,
    staggerMs: 120,
    flipDurationMs: 200,
    maxConcurrentFlips: 1,
    buzzerEnabled: true,
    muted: false,
    dnd: {
      enabled: true,
      startHour: 22,
      startMin: 0,
      endHour: 8,
      endMin: 0,
      allowCritical: false,
    },
    simulatedTime: "14:30",
    deviceUrl: "",
  };

  private dots: DotTelemetry[] = PHASE1_DOT_COLORS.map((color, idx) => ({
    channel: idx + 1,
    color,
    lit: false,
    angleDeg: 180,
    pulseUs: angleToPulseUs(180),
    moving: false,
  }));

  private desiredLit: boolean[] = Array(7).fill(false);
  private anims: DotAnim[] = Array.from({ length: 7 }, () => ({
    active: false,
    startDeg: 180,
    targetDeg: 180,
    elapsedMs: 0,
  }));

  private rules: WebhookRule[] = defaultWebhookRules();
  private queue: QueuedNotification[] = [];
  private events: EventRecord[] = [];
  private seq = 1;

  private playback: {
    running: boolean;
    item?: QueuedNotification;
    steps: MorseStep[];
    stepIdx: number;
    stepElapsedMs: number;
    markCursor: number;
  } = { running: false, steps: [], stepIdx: 0, stepElapsedMs: 0, markCursor: 0 };

  private activeText = "UP";
  private activeMorse = "..- .--.";
  private progressPercent = 0;
  private progressLabel = "Idle";
  private pomodoro: PomodoroSnapshot = {
    phase: "idle",
    workSec: 25 * 60,
    breakSec: 5 * 60,
    elapsedSec: 0,
    completedCycles: 0,
  };
  private pomodoroAccumMs = 0;

  private lastClockMin = -1;
  private sinceLastServoStartMs = 1000;
  private servoIdleMs = 1000;
  private buzzerRemainMs = 0;
  private buzzerFreqHz = 0;
  private dndActive = false;
  private servoPowerEn = false;
  private pcaOeDisable = true;
  private estCurrentMa = 45;
  private totalFlips = 0;
  private listeners = new Set<(status: DeviceStatus) => void>();

  constructor() {
    // Default idle showcase matches Phase 1 UP pose until user interacts
    this.setManualDots([true, true, true, true, true, true, true], true);
  }

  subscribe(fn: (status: DeviceStatus) => void): () => void {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }

  private emit(): void {
    if (this.listeners.size === 0) return;
    const snap = this.getStatus();
    for (const fn of this.listeners) fn(snap);
  }

  private currentWallHM(): { hour: number; minute: number; formatted: string } {
    if (this.config.simulatedTime && /^\d{1,2}:\d{2}$/.test(this.config.simulatedTime)) {
      const [hStr, mStr] = this.config.simulatedTime.split(":");
      const hour = Math.max(0, Math.min(23, Number(hStr)));
      const minute = Math.max(0, Math.min(59, Number(mStr)));
      return {
        hour,
        minute,
        formatted: `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`,
      };
    }
    const d = new Date();
    const hour = d.getHours();
    const minute = d.getMinutes();
    return {
      hour,
      minute,
      formatted: `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`,
    };
  }

  getRules(): WebhookRule[] {
    return this.rules.map((r) => ({ ...r }));
  }

  upsertRule(rule: Omit<WebhookRule, "id"> & { id?: string }): WebhookRule {
    const id = (rule.id && rule.id.trim()) || `rule-${Date.now()}-${Math.floor(Math.random() * 1000)}`;
    const normalized: WebhookRule = {
      id,
      name: rule.name.trim() || rule.matchEvent,
      matchSource: rule.matchSource,
      matchEvent: rule.matchEvent.trim().toLowerCase(),
      morseText: rule.morseText.trim().toUpperCase().slice(0, 32) || "MSG",
      patternMask: Math.max(0, Math.min(127, Math.round(rule.patternMask || 0))),
      priority: rule.priority,
      sound: Boolean(rule.sound),
      enabled: rule.enabled !== false,
    };
    const idx = this.rules.findIndex((r) => r.id === id);
    if (idx >= 0) this.rules[idx] = normalized;
    else this.rules.unshift(normalized);
    this.emit();
    return normalized;
  }

  deleteRule(id: string): boolean {
    const before = this.rules.length;
    this.rules = this.rules.filter((r) => r.id !== id);
    if (this.rules.length !== before) {
      this.emit();
      return true;
    }
    return false;
  }

  setMode(mode: DeviceMode): void {
    this.mode = mode;
    if (mode === "night_dnd") {
      this.playback.running = false;
      this.desiredLit.fill(false);
    } else if (mode === "progress_bar") {
      this.playback.running = false;
      this.applyProgressDots(this.progressPercent);
    } else if (mode === "morse_clock") {
      this.lastClockMin = -1;
    }
    this.tick(20);
    this.emit();
  }

  updateConfig(partial: Partial<DeviceConfig>): DeviceConfig {
    if (typeof partial.wpm === "number") {
      this.config.wpm = Math.max(5, Math.min(25, Math.round(partial.wpm)));
    }
    if (typeof partial.staggerMs === "number") {
      this.config.staggerMs = Math.max(40, Math.min(500, Math.round(partial.staggerMs)));
    }
    if (typeof partial.maxConcurrentFlips === "number") {
      this.config.maxConcurrentFlips = Math.max(1, Math.min(3, Math.round(partial.maxConcurrentFlips)));
    }
    if (typeof partial.buzzerEnabled === "boolean") {
      this.config.buzzerEnabled = partial.buzzerEnabled;
    }
    if (typeof partial.muted === "boolean") {
      this.config.muted = partial.muted;
      if (partial.muted) {
        this.buzzerRemainMs = 0;
        this.buzzerFreqHz = 0;
      }
    }
    if (partial.dnd) {
      this.config.dnd = { ...this.config.dnd, ...partial.dnd };
    }
    if (partial.simulatedTime !== undefined) {
      this.config.simulatedTime = partial.simulatedTime;
    }
    if (typeof partial.deviceUrl === "string") {
      this.config.deviceUrl = partial.deviceUrl.trim();
    }
    this.tick(20);
    this.emit();
    return { ...this.config, dnd: { ...this.config.dnd } };
  }

  setManualDots(dots: boolean[], instant = false): void {
    this.playback.running = false;
    this.queue = [];
    for (let i = 0; i < 7; i++) {
      const lit = Boolean(dots[i]);
      this.desiredLit[i] = lit;
      if (instant) {
        const deg = lit ? 0 : 180;
        this.dots[i].lit = lit;
        this.dots[i].angleDeg = deg;
        this.dots[i].pulseUs = angleToPulseUs(deg);
        this.dots[i].moving = false;
        this.anims[i].active = false;
      }
    }
    if (!instant) this.tick(20);
    this.emit();
  }

  setProgress(percent: number, label?: string): void {
    this.progressPercent = Math.max(0, Math.min(100, Math.round(percent)));
    if (label) this.progressLabel = label;
    this.mode = "progress_bar";
    this.playback.running = false;
    this.queue = [];
    this.applyProgressDots(this.progressPercent);
    this.tick(20);
    this.emit();
  }

  startPomodoro(workSec = 25 * 60, breakSec = 5 * 60): void {
    this.pomodoro = {
      phase: "work",
      workSec: Math.max(10, Math.round(workSec)),
      breakSec: Math.max(5, Math.round(breakSec)),
      elapsedSec: 0,
      completedCycles: this.pomodoro.completedCycles,
    };
    this.pomodoroAccumMs = 0;
    this.setProgress(0, "Pomodoro Work");
  }

  stopPomodoro(): void {
    this.pomodoro.phase = "idle";
    this.pomodoro.elapsedSec = 0;
    this.emit();
  }

  enqueueMorse(
    text: string,
    opts: { source?: string; eventType?: string; priority?: Priority; sound?: boolean; patternMask?: number; ruleId?: string } = {},
  ): EventRecord {
    const cleanText = text.trim().toUpperCase().slice(0, 64) || "UP";
    const morse = encodeMorseString(cleanText);
    const priority = opts.priority ?? "normal";
    const { hour, minute } = this.currentWallHM();
    const autoDnd = isInDndWindow(
      this.config.dnd.enabled,
      this.config.dnd.startHour,
      this.config.dnd.startMin,
      this.config.dnd.endHour,
      this.config.dnd.endMin,
      hour,
      minute,
    );
    const inDnd = this.mode === "night_dnd" || autoDnd;
    const suppressed = this.config.muted || (inDnd && !(this.config.dnd.allowCritical && priority === "critical"));

    const item: QueuedNotification = {
      seq: this.seq++,
      source: opts.source ?? "manual",
      eventType: opts.eventType ?? "morse",
      text: cleanText,
      patternMask: opts.patternMask ?? 0,
      priority,
      sound: opts.sound ?? true,
      ruleId: opts.ruleId,
    };

    if (!suppressed) {
      if (this.mode === "progress_bar") {
        this.mode = "webhook";
      }
      this.queue.push(item);
      this.queue.sort((a, b) => PRIORITY_RANK[b.priority] - PRIORITY_RANK[a.priority] || a.seq - b.seq);
      if (this.queue.length > 16) this.queue.pop();
    }

    const record: EventRecord = {
      id: `evt-${item.seq}`,
      timestamp: new Date().toISOString(),
      source: item.source,
      eventType: item.eventType,
      text: cleanText,
      morse,
      priority,
      suppressedByDnd: suppressed,
      ruleId: opts.ruleId,
    };
    this.events.unshift(record);
    if (this.events.length > 30) this.events.pop();

    this.tick(20);
    this.emit();
    return record;
  }

  triggerTestUp(): EventRecord {
    return this.enqueueMorse("UP", {
      source: "hardware_test",
      eventType: "test_up",
      priority: "high",
      sound: true,
      patternMask: 0b01111111,
    });
  }

  handleGithubWebhook(payload: Record<string, unknown>): { ok: boolean; error?: string; event?: EventRecord } {
    const wf = (payload.workflow_run as Record<string, unknown> | undefined) ?? (payload.check_run as Record<string, unknown> | undefined);
    let eventType = "";
    if (wf && typeof wf.conclusion === "string") {
      eventType = `workflow_run.${wf.conclusion.toLowerCase()}`;
    } else if (typeof payload.conclusion === "string") {
      eventType = `workflow_run.${payload.conclusion.toLowerCase()}`;
    } else if (typeof payload.ref === "string") {
      eventType = "push";
    } else if (typeof payload.action === "string") {
      eventType = `github.${payload.action.toLowerCase()}`;
    } else {
      return { ok: false, error: "Unrecognized GitHub webhook payload (missing conclusion/ref/action)" };
    }

    const rule = this.matchRule("github", eventType);
    const text = rule?.morseText ?? (eventType.includes("fail") ? "SOS" : "GH");
    const priority = rule?.priority ?? (eventType.includes("fail") ? "critical" : "normal");
    const patternMask = rule?.patternMask ?? (eventType.includes("fail") ? 0b01110111 : 0b01111111);
    const sound = rule?.sound ?? true;

    const event = this.enqueueMorse(text, {
      source: "github",
      eventType,
      priority,
      sound,
      patternMask,
      ruleId: rule?.id,
    });
    return { ok: true, event };
  }

  handleGenericWebhook(payload: Record<string, unknown>): { ok: boolean; error?: string; event?: EventRecord } {
    const rawEvent = typeof payload.event === "string" ? payload.event.trim().toLowerCase() : "";
    const rawText = typeof payload.text === "string" ? payload.text.trim() : "";
    if (!rawEvent && !rawText) {
      return { ok: false, error: "Generic webhook requires 'event' or 'text'" };
    }
    const eventType = rawEvent || "custom";
    const rule = this.matchRule("generic", eventType);
    const text = rawText || rule?.morseText || "MSG";
    const priority = (["low", "normal", "high", "critical"].includes(String(payload.priority))
      ? payload.priority
      : rule?.priority ?? "normal") as Priority;
    const patternMask =
      typeof payload.pattern_mask === "number"
        ? payload.pattern_mask & 0x7f
        : (rule?.patternMask ?? 0);
    const sound = typeof payload.sound === "boolean" ? payload.sound : (rule?.sound ?? true);

    const event = this.enqueueMorse(text, {
      source: "generic",
      eventType,
      priority,
      sound,
      patternMask,
      ruleId: rule?.id,
    });
    return { ok: true, event };
  }

  private matchRule(source: "github" | "generic", eventType: string): WebhookRule | undefined {
    return this.rules.find(
      (r) =>
        r.enabled &&
        (r.matchSource === "*" || r.matchSource === source) &&
        (r.matchEvent === "*" || r.matchEvent === eventType),
    );
  }

  private applyProgressDots(pct: number): void {
    const litCount = Math.max(0, Math.min(7, Math.round((pct / 100) * 7)));
    for (let i = 0; i < 7; i++) {
      this.desiredLit[i] = i < litCount;
    }
  }

  tick(dtMs: number): void {
    const { hour, minute, formatted } = this.currentWallHM();
    const autoDnd = isInDndWindow(
      this.config.dnd.enabled,
      this.config.dnd.startHour,
      this.config.dnd.startMin,
      this.config.dnd.endHour,
      this.config.dnd.endMin,
      hour,
      minute,
    );
    this.dndActive = this.mode === "night_dnd" || autoDnd;

    const critOverride =
      this.dndActive &&
      this.config.dnd.allowCritical &&
      !this.config.muted &&
      ((this.playback.running && this.playback.item?.priority === "critical") ||
        (this.queue.length > 0 && this.queue[0].priority === "critical"));

    let changed = false;

    if ((this.dndActive && !critOverride) || this.config.muted) {
      if (this.dndActive && !critOverride) {
        this.desiredLit.fill(false);
        this.playback.running = false;
      }
      this.buzzerRemainMs = 0;
      this.buzzerFreqHz = 0;
    } else {
      if (this.mode === "morse_clock") {
        const curMin = hour * 60 + minute;
        if (curMin !== this.lastClockMin && !this.playback.running && this.queue.length === 0) {
          this.lastClockMin = curMin;
          this.queue.push({
            seq: this.seq++,
            source: "morse_clock",
            eventType: "time_tick",
            text: formatted,
            patternMask: 0,
            priority: "low",
            sound: this.config.buzzerEnabled,
          });
        }
      } else if (this.mode === "progress_bar" && this.pomodoro.phase !== "idle") {
        this.pomodoroAccumMs += dtMs;
        while (this.pomodoroAccumMs >= 1000) {
          this.pomodoroAccumMs -= 1000;
          this.pomodoro.elapsedSec += 1;
          const dur = this.pomodoro.phase === "work" ? this.pomodoro.workSec : this.pomodoro.breakSec;
          this.progressPercent = Math.min(100, Math.floor((this.pomodoro.elapsedSec * 100) / dur));
          this.applyProgressDots(this.progressPercent);
          if (this.pomodoro.elapsedSec >= dur) {
            this.pomodoro.elapsedSec = 0;
            if (this.pomodoro.phase === "work") {
              this.pomodoro.completedCycles += 1;
              this.pomodoro.phase = "short_break";
              this.progressLabel = "Pomodoro Break";
            } else {
              this.pomodoro.phase = "work";
              this.progressLabel = "Pomodoro Work";
            }
            this.progressPercent = 0;
            this.applyProgressDots(0);
          }
          changed = true;
        }
      }

      if (!this.playback.running && this.queue.length > 0) {
        const next = this.queue.shift()!;
        this.playback = {
          running: true,
          item: next,
          steps: encodeMorseSteps(next.text),
          stepIdx: 0,
          stepElapsedMs: 0,
          markCursor: 0,
        };
        this.activeText = next.text;
        this.activeMorse = encodeMorseString(next.text);
        this.desiredLit.fill(false);
        if (this.playback.steps.length === 0) {
          this.playback.running = false;
          if (next.patternMask) {
            for (let i = 0; i < 7; i++) this.desiredLit[i] = Boolean((next.patternMask >> i) & 1);
          }
        }
        changed = true;
      }

      if (this.playback.running && this.playback.item) {
        const unit = morseUnitMs(this.config.wpm);
        const step = this.playback.steps[this.playback.stepIdx];
        const stepDur = step.units * unit;
        if (this.playback.stepElapsedMs === 0 && step.isMark) {
          if (this.playback.markCursor >= 7) {
            this.desiredLit.fill(false);
            this.playback.markCursor = 0;
          }
          this.desiredLit[this.playback.markCursor] = true;
          this.playback.markCursor += 1;
          if (this.playback.item.sound && this.config.buzzerEnabled) {
            this.buzzerFreqHz = step.symbol === "DIT" ? 690 : 620;
            this.buzzerRemainMs = stepDur;
          }
          changed = true;
        }
        this.playback.stepElapsedMs += dtMs;
        if (this.playback.stepElapsedMs >= stepDur) {
          this.playback.stepElapsedMs = 0;
          this.playback.stepIdx += 1;
          if (this.playback.stepIdx >= this.playback.steps.length) {
            this.playback.running = false;
            const mask = this.playback.item.patternMask;
            if (mask) {
              for (let i = 0; i < 7; i++) this.desiredLit[i] = Boolean((mask >> i) & 1);
            }
            changed = true;
          }
        }
      }
    }

    // Advance staggered servo physics
    if (!this.config.muted) {
      this.sinceLastServoStartMs += dtMs;
      let activeCount = 0;
      for (let i = 0; i < 7; i++) {
        if (!this.anims[i].active) continue;
        this.anims[i].elapsedMs += dtMs;
        const t = Math.min(1, this.anims[i].elapsedMs / this.config.flipDurationMs);
        const eased = 0.5 - 0.5 * Math.cos(t * Math.PI);
        const deg = this.anims[i].startDeg + (this.anims[i].targetDeg - this.anims[i].startDeg) * eased;
        this.dots[i].angleDeg = Math.round(deg * 10) / 10;
        this.dots[i].pulseUs = angleToPulseUs(deg);
        if (t >= 1) {
          this.dots[i].angleDeg = this.anims[i].targetDeg;
          this.dots[i].pulseUs = angleToPulseUs(this.anims[i].targetDeg);
          this.dots[i].lit = this.anims[i].targetDeg < 90;
          this.dots[i].moving = false;
          this.anims[i].active = false;
        } else {
          this.dots[i].moving = true;
          activeCount += 1;
        }
        changed = true;
      }

      for (let i = 0; i < 7; i++) {
        if (activeCount >= this.config.maxConcurrentFlips) break;
        if (this.sinceLastServoStartMs < this.config.staggerMs) break;
        if (this.anims[i].active) continue;
        const wantDeg = this.desiredLit[i] ? 0 : 180;
        if (Math.abs(this.dots[i].angleDeg - wantDeg) > 1) {
          this.anims[i] = {
            active: true,
            startDeg: this.dots[i].angleDeg,
            targetDeg: wantDeg,
            elapsedMs: 0,
          };
          this.dots[i].moving = true;
          this.sinceLastServoStartMs = 0;
          activeCount += 1;
          this.totalFlips += 1;
          changed = true;
        }
      }
      if (activeCount > 0) this.servoIdleMs = 0;
      else this.servoIdleMs += dtMs;
    }

    if (this.buzzerRemainMs > dtMs) this.buzzerRemainMs -= dtMs;
    else {
      this.buzzerRemainMs = 0;
      this.buzzerFreqHz = 0;
    }

    const movingNow = this.dots.filter((d) => d.moving).length;
    const anyPending = this.dots.some((d, i) => Math.abs(d.angleDeg - (this.desiredLit[i] ? 0 : 180)) > 1);
    const needRail = !this.config.muted && (movingNow > 0 || anyPending || this.servoIdleMs < 600);
    if (needRail !== this.servoPowerEn) changed = true;

    this.servoPowerEn = needRail;
    this.pcaOeDisable = !needRail;
    this.estCurrentMa = 45 + (needRail ? 35 : 0) + movingNow * 280 + (this.buzzerFreqHz > 0 ? 15 : 0);

    if (changed) this.emit();
  }

  getStatus(): DeviceStatus {
    return {
      ok: true,
      mode: this.mode,
      muted: this.config.muted,
      dndActive: this.dndActive,
      servoPowerEn: this.servoPowerEn,
      pcaOeDisable: this.pcaOeDisable,
      estCurrentMa: this.estCurrentMa,
      buzzerFreqHz: this.config.muted ? 0 : this.buzzerFreqHz,
      wallTime: this.currentWallHM().formatted,
      queueDepth: this.queue.length,
      activeText: this.activeText,
      activeMorse: this.activeMorse,
      progressPercent: this.progressPercent,
      progressLabel: this.progressLabel,
      pomodoro: { ...this.pomodoro },
      totalFlips: this.totalFlips,
      dots: this.dots.map((d) => ({ ...d })),
      config: { ...this.config, dnd: { ...this.config.dnd } },
      recentEvents: this.events.slice(0, 15).map((e) => ({ ...e })),
    };
  }
}
