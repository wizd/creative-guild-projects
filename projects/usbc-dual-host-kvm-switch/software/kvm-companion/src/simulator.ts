import {
  DEFAULT_TIMING,
  DownstreamPortState,
  FsmState,
  HostId,
  KvmStatus,
  SwitchLogEntry,
  SwitchTiming,
  sanitizeAlias,
  validateTiming,
} from "./protocol.js";

type Listener = (status: KvmStatus) => void;

const DEFAULT_PORTS: Omit<DownstreamPortState, "vbusEnabled" | "currentMa">[] = [
  { port: 1, label: "Port 1", connector: "USB-A 3.0", deviceName: "Mechanical Keyboard", limitMa: 1000 },
  { port: 2, label: "Port 2", connector: "USB-A 3.0", deviceName: "Wireless Mouse 2.4G", limitMa: 1000 },
  { port: 3, label: "Port 3", connector: "USB-A 3.0", deviceName: "4K UVC Webcam", limitMa: 1000 },
  { port: 4, label: "Port 4", connector: "USB-C 3.0", deviceName: "USB-C Condenser Mic", limitMa: 1000 },
];

const NOMINAL_PORT_CURRENT_MA = [185, 65, 420, 145];

/**
 * Mirrors firmware/src/kvm_fsm.c & cdc_proto.c 1:1 for offline dual-host demo mode,
 * local CLI testing, and automated E2E verification.
 */
export class KvmSimulator {
  private host: HostId = "A";
  private target: HostId = "A";
  private state: FsmState = "IDLE";
  private aliasA = "MacBook 工作";
  private aliasB = "台式游戏";
  private switches = 0;
  private toA = 0;
  private toB = 0;
  private faults = 0;
  private timing: SwitchTiming = { ...DEFAULT_TIMING };
  private readonly bootedAt = Date.now();
  private stateEnteredAt = Date.now();
  private switchStartedAt = 0;
  private switchSource: SwitchLogEntry["source"] = "ui";
  private history: SwitchLogEntry[] = [];
  private listeners = new Set<Listener>();
  private stepTimer: unknown = null;

  private vbusEn = true;
  private hubReset = false;
  private muxOe = true;
  private muxSel: HostId = "A";
  private ledHostA = true;
  private ledHostB = false;
  private ledFault = false;

  onChange(listener: Listener): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  private emit(): void {
    const snap = this.getStatus();
    for (const fn of this.listeners) {
      fn(snap);
    }
  }

  private clearTimer(): void {
    if (this.stepTimer !== null) {
      clearTimeout(this.stepTimer);
      this.stepTimer = null;
    }
  }

  destroy(): void {
    this.clearTimer();
    this.listeners.clear();
  }

  getStatus(): KvmStatus {
    const now = Date.now();
    const totalMs =
      this.timing.vbusOffMs +
      this.timing.dischargeMs +
      this.timing.settleMs +
      this.timing.reenumMs;

    let progressPct = 100;
    if (this.state === "FAULT") {
      progressPct = 0;
    } else if (this.state !== "IDLE") {
      const elapsed = Math.max(0, now - this.switchStartedAt);
      progressPct = Math.min(99, Math.round((elapsed / Math.max(1, totalMs)) * 100));
    }

    const ports: DownstreamPortState[] = DEFAULT_PORTS.map((p, idx) => ({
      ...p,
      vbusEnabled: this.vbusEn && !this.ledFault,
      currentMa: this.vbusEn && !this.ledFault ? NOMINAL_PORT_CURRENT_MA[idx] : 0,
    }));

    return {
      mode: "demo",
      host: this.host,
      target: this.target,
      state: this.state,
      progressPct,
      aliasA: this.aliasA,
      aliasB: this.aliasB,
      switches: this.switches,
      toA: this.toA,
      toB: this.toB,
      faults: this.faults,
      fault: this.state === "FAULT",
      uptimeMs: now - this.bootedAt,
      timing: { ...this.timing },
      signals: {
        vbusEn: this.vbusEn,
        hubReset: this.hubReset,
        muxOe: this.muxOe,
        muxSel: this.muxSel,
        ledHostA: this.ledHostA,
        ledHostB: this.ledHostB,
        ledFault: this.ledFault,
      },
      ports,
      history: this.history.slice(0, 12),
    };
  }

  requestSwitch(
    targetOrToggle: HostId | "TOGGLE",
    source: SwitchLogEntry["source"] = "ui"
  ): { ok: boolean; message: string; target: HostId } {
    const resolved: HostId =
      targetOrToggle === "TOGGLE" ? (this.host === "A" ? "B" : "A") : targetOrToggle;

    if (this.state === "FAULT") {
      return { ok: false, message: "ERR FAULT", target: this.host };
    }
    if (this.state !== "IDLE") {
      return { ok: false, message: "ERR BUSY", target: this.target };
    }
    if (resolved === this.host) {
      return { ok: true, message: `OK ALREADY ${resolved}`, target: resolved };
    }

    this.target = resolved;
    this.switchSource = source;
    this.switchStartedAt = Date.now();
    this.enterStage("DISCONNECT_VBUS");
    return { ok: true, message: `OK SWITCHING ${resolved}`, target: resolved };
  }

  private enterStage(next: FsmState): void {
    this.clearTimer();
    this.state = next;
    this.stateEnteredAt = Date.now();

    if (next === "DISCONNECT_VBUS") {
      this.vbusEn = false;
      this.hubReset = true;
      this.ledHostA = this.target === "A";
      this.ledHostB = this.target === "B";
      this.emit();
      this.stepTimer = setTimeout(() => this.enterStage("ISOLATE_MUX"), this.timing.vbusOffMs);
    } else if (next === "ISOLATE_MUX") {
      this.muxOe = false;
      this.emit();
      this.stepTimer = setTimeout(() => this.enterStage("SWITCH_SELECT"), this.timing.dischargeMs);
    } else if (next === "SWITCH_SELECT") {
      this.muxSel = this.target;
      this.emit();
      this.stepTimer = setTimeout(() => this.enterStage("REENUMERATE"), this.timing.settleMs);
    } else if (next === "REENUMERATE") {
      this.hubReset = false;
      this.muxOe = true;
      this.vbusEn = true;
      this.emit();
      this.stepTimer = setTimeout(() => this.completeSwitch(), this.timing.reenumMs);
    }
  }

  private completeSwitch(): void {
    this.clearTimer();
    const prev = this.host;
    this.host = this.target;
    this.state = "IDLE";
    this.switches += 1;
    if (this.host === "A") this.toA += 1;
    else this.toB += 1;
    this.ledHostA = this.host === "A";
    this.ledHostB = this.host === "B";
    this.ledFault = false;

    const durationMs = Math.max(1, Date.now() - this.switchStartedAt);
    this.history.unshift({
      id: this.switches,
      timestamp: new Date().toISOString(),
      from: prev,
      to: this.host,
      durationMs,
      source: this.switchSource,
    });
    if (this.history.length > 20) {
      this.history.length = 20;
    }
    this.emit();
  }

  setAlias(host: HostId, rawName: string): { ok: boolean; alias: string } {
    const clean = sanitizeAlias(rawName);
    if (!clean) {
      return { ok: false, alias: "" };
    }
    if (host === "A") this.aliasA = clean;
    else this.aliasB = clean;
    this.emit();
    return { ok: true, alias: clean };
  }

  setTiming(timing: SwitchTiming): boolean {
    if (!validateTiming(timing)) return false;
    this.timing = { ...timing };
    this.emit();
    return true;
  }

  triggerOvercurrentFault(): void {
    this.clearTimer();
    if (this.state !== "FAULT") {
      this.faults += 1;
    }
    this.state = "FAULT";
    this.stateEnteredAt = Date.now();
    this.vbusEn = false;
    this.muxOe = false;
    this.hubReset = true;
    this.ledHostA = false;
    this.ledHostB = false;
    this.ledFault = true;
    this.emit();
  }

  resetFault(): boolean {
    this.clearTimer();
    this.state = "IDLE";
    this.stateEnteredAt = Date.now();
    this.muxSel = this.host;
    this.hubReset = false;
    this.muxOe = true;
    this.vbusEn = true;
    this.ledHostA = this.host === "A";
    this.ledHostB = this.host === "B";
    this.ledFault = false;
    this.emit();
    return true;
  }

  /** Execute an ASCII CDC command line identical to firmware/src/cdc_proto.c */
  handleCdcCommand(rawLine: string, source: SwitchLogEntry["source"] = "serial"): string {
    const line = rawLine.trim();
    if (!line) return "";
    const upper = line.toUpperCase();

    if (upper === "PING") return "OK PONG";
    if (upper === "HELP") return "OK COMMANDS: PING STATUS SWITCH ALIAS TIMING STATS RESET HELP";
    if (upper === "STATUS") {
      const s = this.getStatus();
      return `OK ${JSON.stringify({
        host: s.host,
        target: s.target,
        state: s.state,
        aliasA: s.aliasA,
        aliasB: s.aliasB,
        switches: s.switches,
        toA: s.toA,
        toB: s.toB,
        faults: s.faults,
        fault: s.fault,
        uptimeMs: s.uptimeMs,
        timing: s.timing,
      })}`;
    }
    if (upper === "STATS") {
      return `OK ${JSON.stringify({
        switches: this.switches,
        toA: this.toA,
        toB: this.toB,
        faults: this.faults,
      })}`;
    }
    if (upper.startsWith("SWITCH ")) {
      const arg = upper.slice(7).trim();
      if (arg === "A" || arg === "B" || arg === "TOGGLE") {
        return this.requestSwitch(arg, source).message;
      }
      return "ERR BAD_ARG";
    }
    if (upper.startsWith("ALIAS ")) {
      const rest = line.slice(6).trim();
      const spaceIdx = rest.indexOf(" ");
      if (spaceIdx < 1) return "ERR BAD_ARG";
      const h = rest.slice(0, spaceIdx).toUpperCase();
      const name = rest.slice(spaceIdx + 1).trim();
      if (h !== "A" && h !== "B") return "ERR BAD_ARG";
      const res = this.setAlias(h, name);
      return res.ok ? `OK ALIAS ${h} ${res.alias}` : "ERR INVALID_ALIAS";
    }
    if (upper.startsWith("TIMING ")) {
      const parts = line.slice(7).trim().split(/\s+/).map((n) => Number(n));
      if (parts.length !== 4) return "ERR BAD_ARG";
      const ok = this.setTiming({
        vbusOffMs: parts[0],
        dischargeMs: parts[1],
        settleMs: parts[2],
        reenumMs: parts[3],
      });
      return ok ? `OK TIMING ${parts.join(" ")}` : "ERR RANGE";
    }
    if (upper === "RESET") {
      this.resetFault();
      return "OK RESET";
    }
    return "ERR UNKNOWN_CMD";
  }

  getLastStateTimestamp(): number {
    return this.stateEnteredAt;
  }
}
