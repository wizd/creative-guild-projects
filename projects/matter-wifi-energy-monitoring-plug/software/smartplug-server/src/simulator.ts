import { cronMatchesDate } from "./cron.js";
import type { SmartPlugDB } from "./db.js";
import type { AlertEventRecord, ChannelRecord, FaultState, LiveTickPoint } from "./types.js";

export interface TickSnapshot {
  ts: number;
  channels: ChannelRecord[];
  total_power_w: number;
  board_temp_c: number;
  live_history: LiveTickPoint[];
  new_events: AlertEventRecord[];
}

export class StripEngine {
  private db: SmartPlugDB;
  private tickCount = 0;
  private lastScheduleMinuteKey = "";
  private ruleCooldownMs = new Map<number, number>();
  private liveHistory: LiveTickPoint[] = [];
  private listeners = new Set<(snap: TickSnapshot) => void>();
  private timer: unknown = null;

  constructor(db: SmartPlugDB) {
    this.db = db;
    // Pre-populate 30 seconds of smooth live history so the real-time chart renders immediately on first load
    const now = Date.now();
    const chs = this.db.getChannels();
    for (let i = 29; i >= 0; i--) {
      const ts = now - i * 1000;
      const phase = (30 - i) * 0.25;
      const w1 = chs[0]?.is_on ? Number((18.6 + Math.sin(phase) * 1.4).toFixed(2)) : 0;
      const w2 = chs[1]?.is_on ? Number((10.8 + Math.cos(phase * 0.7) * 0.5).toFixed(2)) : 0;
      const w3 = chs[2]?.is_on ? Number((9.0 + Math.sin(phase * 0.4) * 0.3).toFixed(2)) : 0;
      const w4 = chs[3]?.is_on ? Number((0.36 + Math.sin(phase * 0.5) * 0.03).toFixed(2)) : 0;
      this.liveHistory.push({
        ts,
        label: formatClock(new Date(ts)),
        total_w: Number((w1 + w2 + w3 + w4).toFixed(2)),
        ch_w: [w1, w2, w3, w4],
      });
    }
  }

  start(intervalMs = 1000): void {
    if (this.timer) return;
    this.timer = setInterval(() => {
      this.step(intervalMs / 1000);
    }, intervalMs);
  }

  stop(): void {
    if (this.timer) {
      clearInterval(this.timer);
      this.timer = null;
    }
  }

  subscribe(fn: (snap: TickSnapshot) => void): () => void {
    this.listeners.add(fn);
    return () => {
      this.listeners.delete(fn);
    };
  }

  getLiveHistory(): LiveTickPoint[] {
    return this.liveHistory;
  }

  getBoardTempC(): number {
    const chs = this.db.getChannels();
    const totalW = chs.reduce((acc, c) => acc + c.power_w, 0);
    return Number((27.5 + totalW * 0.22).toFixed(1));
  }

  /**
   * Executes one deterministic simulation & rule evaluation step (default 1s).
   */
  step(dtSec = 1.0, nowDate = new Date()): TickSnapshot {
    this.tickCount += 1;
    const newEvents: AlertEventRecord[] = [];
    const simEnabled = this.db.getSetting("simulator_enabled", "true") === "true";

    // 1. Evaluate Cron schedules once per calendar minute
    const minuteKey = `${nowDate.getFullYear()}-${nowDate.getMonth()}-${nowDate.getDate()}-${nowDate.getHours()}-${nowDate.getMinutes()}`;
    if (minuteKey !== this.lastScheduleMinuteKey) {
      this.lastScheduleMinuteKey = minuteKey;
      for (const s of this.db.getSchedules()) {
        if (!s.enabled) continue;
        try {
          if (cronMatchesDate(s.cron_expr, nowDate)) {
            this.executeSchedule(s.id, nowDate.toISOString(), newEvents);
          }
        } catch {
          // Ignore malformed legacy expression
        }
      }
    }

    // 2. Update channel measurements (demo simulator mode) & evaluate standby / OCP
    const channels = this.db.getChannels();
    const t = this.tickCount * 0.22;

    for (const ch of channels) {
      if (!simEnabled) continue;

      let v = ch.id <= 2 ? (ch.id === 1 ? 20.0 : 15.0) : 12.0;
      let i = 0.0;
      let isOn = ch.is_on;
      let fault: FaultState = ch.fault_state;
      let standbyElapsed = ch.standby_elapsed_sec;

      if (isOn && fault === "NONE") {
        // Realistic load profiles for the 4 demo desk devices
        if (ch.id === 1) {
          // Laptop workstation: 16.5W - 22.5W dynamic wave
          const p = 18.8 + Math.sin(t) * 2.1 + Math.cos(t * 2.3) * 0.8;
          v = 20.0 + Math.sin(t * 0.3) * 0.04;
          i = p / v;
        } else if (ch.id === 2) {
          // 4K Portable Monitor: steady 10.4W - 11.4W
          const p = 10.8 + Math.cos(t * 0.7) * 0.45;
          v = 15.0 + Math.cos(t * 0.4) * 0.03;
          i = p / v;
        } else if (ch.id === 3) {
          // OpenWrt Router & Mini NAS: steady 8.8W - 9.6W
          const p = 9.1 + Math.sin(t * 0.5) * 0.35;
          v = 12.02 + Math.sin(t * 0.2) * 0.02;
          i = p / v;
        } else {
          // DC 04 Desk Lamp & Dev Kit: idling in standby ~0.36W so standby countdown is visible
          const p = 0.36 + Math.sin(t * 0.6) * 0.03;
          v = 12.0;
          i = p / v;
        }
      }

      let powerW = isOn ? v * i : 0.0;

      // OCP guard
      if (isOn && i > ch.max_current_a) {
        isOn = false;
        fault = "OCP";
        i = 0;
        powerW = 0;
        standbyElapsed = 0;
        newEvents.push(
          this.db.createAlertEvent({
            rule_id: null,
            channel_id: ch.id,
            severity: "critical",
            title: `${ch.code} Over-Current Trip`,
            message: `Channel ${ch.code} tripped OCP (> ${ch.max_current_a}A). Latched OFF.`,
            measured_value: i,
          })
        );
      }

      // Standby Auto-Cutoff (< threshold for >= duration_sec)
      if (isOn && ch.standby_enabled) {
        if (powerW < ch.standby_threshold_w) {
          standbyElapsed += Math.max(1, Math.round(dtSec));
          if (standbyElapsed >= ch.standby_duration_sec) {
            isOn = false;
            fault = "STANDBY_CUTOFF";
            i = 0;
            powerW = 0;
            standbyElapsed = 0;
            newEvents.push(
              this.db.createAlertEvent({
                rule_id: null,
                channel_id: ch.id,
                severity: "info",
                title: `${ch.code} Standby Auto-Cutoff`,
                message: `Power stayed below ${ch.standby_threshold_w}W for ${ch.standby_duration_sec}s. Channel turned OFF automatically.`,
                measured_value: powerW,
              })
            );
          }
        } else {
          standbyElapsed = 0;
        }
      } else {
        standbyElapsed = 0;
      }

      const deltaWh = (powerW * dtSec) / 3600.0;
      this.db.updateChannelTelemetry(ch.id, v, i, powerW, deltaWh, standbyElapsed, isOn, fault);
    }

    // 3. Evaluate custom Power / Voltage / Current threshold alert rules
    const updatedChannels = this.db.getChannels();
    this.evaluateAlertRules(updatedChannels, nowDate.getTime(), newEvents);

    const finalChannels = this.db.getChannels();
    const totalPower = Number(finalChannels.reduce((acc, c) => acc + c.power_w, 0).toFixed(2));
    const point: LiveTickPoint = {
      ts: nowDate.getTime(),
      label: formatClock(nowDate),
      total_w: totalPower,
      ch_w: [
        finalChannels[0]?.power_w ?? 0,
        finalChannels[1]?.power_w ?? 0,
        finalChannels[2]?.power_w ?? 0,
        finalChannels[3]?.power_w ?? 0,
      ],
    };
    this.liveHistory.push(point);
    if (this.liveHistory.length > 60) {
      this.liveHistory.shift();
    }

    const snap: TickSnapshot = {
      ts: nowDate.getTime(),
      channels: finalChannels,
      total_power_w: totalPower,
      board_temp_c: this.getBoardTempC(),
      live_history: this.liveHistory,
      new_events: newEvents,
    };

    for (const fn of this.listeners) {
      try {
        fn(snap);
      } catch {
        // Ignore disconnected subscriber errors
      }
    }
    return snap;
  }

  executeSchedule(scheduleId: number, nowIso = new Date().toISOString(), eventsOut?: AlertEventRecord[]): boolean {
    const sched = this.db.getSchedules().find((s) => s.id === scheduleId);
    if (!sched) return false;
    const ch = this.db.getChannel(sched.channel_id);
    if (!ch) return false;

    const targetOn = sched.action === "ON" ? true : sched.action === "OFF" ? false : !ch.is_on;
    try {
      this.db.setChannelToggle(ch.id, targetOn, false);
      this.db.updateSchedule(sched.id, { last_run_at: nowIso });
      const ev = this.db.createAlertEvent({
        rule_id: null,
        channel_id: ch.id,
        severity: "info",
        title: `Schedule "${sched.name}" Executed`,
        message: `${ch.code} switched ${targetOn ? "ON" : "OFF"} via cron (${sched.cron_expr}).`,
        measured_value: ch.power_w,
      });
      eventsOut?.push(ev);
      return true;
    } catch {
      return false;
    }
  }

  evaluateAlertRules(channels: ChannelRecord[], nowMs: number, eventsOut: AlertEventRecord[]): void {
    const rules = this.db.getAlertRules();
    const totalPower = channels.reduce((s, c) => s + c.power_w, 0);
    const totalCurrent = channels.reduce((s, c) => s + c.current_a, 0);

    for (const rule of rules) {
      if (!rule.enabled) continue;
      const lastCd = this.ruleCooldownMs.get(rule.id) ?? 0;
      if (nowMs - lastCd < 30_000) continue; // 30s anti-flood cooldown

      let val = 0;
      let targetChannel: ChannelRecord | undefined;
      if (rule.channel_id === 0) {
        val = rule.metric === "current_a" ? totalCurrent : totalPower;
      } else {
        targetChannel = channels.find((c) => c.id === rule.channel_id);
        if (!targetChannel || !targetChannel.is_on) continue;
        val =
          rule.metric === "power_w"
            ? targetChannel.power_w
            : rule.metric === "current_a"
              ? targetChannel.current_a
              : targetChannel.voltage_v;
      }

      const triggered =
        rule.operator === "gt" ? val > rule.threshold_value : val < rule.threshold_value;
      if (!triggered) continue;

      this.ruleCooldownMs.set(rule.id, nowMs);
      this.db.updateAlertRule(rule.id, { last_triggered_at: new Date(nowMs).toISOString() });

      if (rule.auto_cutoff && targetChannel) {
        this.db.setChannelToggle(targetChannel.id, false, false);
      }

      const unit = rule.metric === "power_w" ? "W" : rule.metric === "current_a" ? "A" : "V";
      eventsOut.push(
        this.db.createAlertEvent({
          rule_id: rule.id,
          channel_id: rule.channel_id,
          severity: rule.auto_cutoff ? "critical" : "warning",
          title: `Alert: ${rule.name}`,
          message: `${rule.channel_id === 0 ? "Total Strip" : targetChannel?.code ?? "CH"} measured ${val.toFixed(2)}${unit} (${rule.operator === "gt" ? ">" : "<"} ${rule.threshold_value}${unit})${rule.auto_cutoff ? " — Auto-Cutoff triggered." : "."}`,
          measured_value: val,
        })
      );
    }
  }
}

function formatClock(d: Date): string {
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}:${String(d.getSeconds()).padStart(2, "0")}`;
}
