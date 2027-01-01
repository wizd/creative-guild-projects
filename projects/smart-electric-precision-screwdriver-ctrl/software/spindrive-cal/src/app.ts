import {
  type DeviceConfig,
  type DeviceStats,
  FACTORY_THRESH_MA,
  type TelemetrySample,
  buildSetLevelCmd,
  buildSetThreshCmd,
  milliampsToTorqueNm,
  validateThresholds,
  vbatToSocPercent,
} from "./protocol.js";
import { WebSerialTransport, isWebSerialSupported } from "./serial.js";
import {
  OfflineSpinDriveSimulator,
  SCREW_PROFILES,
  type ScrewProfileId,
  type SpinDriveTransport,
} from "./simulator.js";
import { renderWaveform } from "./waveform.js";

interface DriveLogEntry {
  index: number;
  timestamp: string;
  dir: "FWD" | "REV";
  tier: 1 | 2 | 3;
  profile: string;
  peakMa: number;
  torqueNm: number;
  outcome: string;
}

class SpinDriveApp {
  private simulator = new OfflineSpinDriveSimulator();
  private transport: SpinDriveTransport = this.simulator;
  private config: DeviceConfig = this.simulator.getConfigSnapshot();
  private stats: DeviceStats = this.simulator.getStatsSnapshot();
  private samples: TelemetrySample[] = [];
  private logs: DriveLogEntry[] = [];
  private unsubTelemetry: (() => void) | null = null;

  private canvas = document.getElementById("waveformCanvas") as HTMLCanvasElement;
  private statusBanner = document.getElementById("statusBanner") as HTMLElement;
  private modeBadge = document.getElementById("modeBadge") as HTMLElement;
  private batteryPill = document.getElementById("batteryPill") as HTMLElement;
  private connectBtn = document.getElementById("connectBtn") as HTMLButtonElement;
  private simModeBtn = document.getElementById("simModeBtn") as HTMLButtonElement;

  private threshInputs = [1, 2, 3].map(
    (n) => document.getElementById(`threshInput${n}`) as HTMLInputElement,
  );
  private threshSliders = [1, 2, 3].map(
    (n) => document.getElementById(`threshSlider${n}`) as HTMLInputElement,
  );
  private threshNmLabels = [1, 2, 3].map(
    (n) => document.getElementById(`threshNm${n}`) as HTMLElement,
  );
  private validationMsg = document.getElementById("validationMsg") as HTMLElement;
  private applyThreshBtn = document.getElementById("applyThreshBtn") as HTMLButtonElement;
  private resetDefaultsBtn = document.getElementById("resetDefaultsBtn") as HTMLButtonElement;

  private tierButtons = [1, 2, 3].map(
    (n) => document.getElementById(`tierBtn${n}`) as HTMLButtonElement,
  );
  private profileSelect = document.getElementById("profileSelect") as HTMLSelectElement;
  private driveFwdBtn = document.getElementById("driveFwdBtn") as HTMLButtonElement;
  private driveRevBtn = document.getElementById("driveRevBtn") as HTMLButtonElement;
  private clearWaveBtn = document.getElementById("clearWaveBtn") as HTMLButtonElement;

  private kpiState = document.getElementById("kpiState") as HTMLElement;
  private kpiPeakMa = document.getElementById("kpiPeakMa") as HTMLElement;
  private kpiTripNm = document.getElementById("kpiTripNm") as HTMLElement;
  private kpiTotalScrews = document.getElementById("kpiTotalScrews") as HTMLElement;
  private kpiStalls = document.getElementById("kpiStalls") as HTMLElement;
  private kpiOcFaults = document.getElementById("kpiOcFaults") as HTMLElement;

  private tierBars = [1, 2, 3].map(
    (n) => document.getElementById(`tierBar${n}`) as HTMLElement,
  );
  private tierCounts = [1, 2, 3].map(
    (n) => document.getElementById(`tierCount${n}`) as HTMLElement,
  );

  private logBody = document.getElementById("logBody") as HTMLElement;
  private exportCsvBtn = document.getElementById("exportCsvBtn") as HTMLButtonElement;
  private exportJsonBtn = document.getElementById("exportJsonBtn") as HTMLButtonElement;
  private resetStatsBtn = document.getElementById("resetStatsBtn") as HTMLButtonElement;

  async init(): Promise<void> {
    this.populateProfiles();
    this.bindEvents();
    this.attachTransport(this.simulator);
    await this.syncFromDevice();

    // Seed one initial demonstration Tier 1 fastening trace so oscilloscope is informative on first load
    this.runSimulatedDrive("FWD", true);
    window.addEventListener("resize", () => this.drawWave());
  }

  private populateProfiles(): void {
    this.profileSelect.innerHTML = "";
    for (const prof of Object.values(SCREW_PROFILES)) {
      const opt = document.createElement("option");
      opt.value = prof.id;
      opt.textContent = prof.label;
      this.profileSelect.appendChild(opt);
    }
  }

  private bindEvents(): void {
    this.connectBtn.addEventListener("click", () => void this.connectWebSerial());
    this.simModeBtn.addEventListener("click", () => void this.switchToSimulator());

    this.tierButtons.forEach((btn, idx) => {
      btn.addEventListener("click", () => void this.selectTier((idx + 1) as 1 | 2 | 3));
    });

    for (let i = 0; i < 3; i++) {
      this.threshSliders[i].addEventListener("input", () => {
        this.threshInputs[i].value = this.threshSliders[i].value;
        this.updateThresholdPreviews();
      });
      this.threshInputs[i].addEventListener("input", () => {
        this.threshSliders[i].value = this.threshInputs[i].value;
        this.updateThresholdPreviews();
      });
    }

    this.applyThreshBtn.addEventListener("click", () => void this.applyThresholds());
    this.resetDefaultsBtn.addEventListener("click", () => void this.restoreFactoryDefaults());

    this.driveFwdBtn.addEventListener("click", () => this.runSimulatedDrive("FWD", false));
    this.driveRevBtn.addEventListener("click", () => this.runSimulatedDrive("REV", false));
    this.clearWaveBtn.addEventListener("click", () => {
      this.samples = [];
      this.kpiState.textContent = "IDLE";
      this.kpiPeakMa.textContent = "0.0 mA";
      this.kpiTripNm.textContent = "0.000 N·m";
      this.drawWave();
    });

    this.exportCsvBtn.addEventListener("click", () => this.exportLogs("csv"));
    this.exportJsonBtn.addEventListener("click", () => this.exportLogs("json"));
    this.resetStatsBtn.addEventListener("click", () => void this.resetStats());
  }

  private attachTransport(t: SpinDriveTransport): void {
    this.unsubTelemetry?.();
    this.transport = t;
    this.unsubTelemetry = t.onTelemetry((sample) => {
      if (this.transport.kind === "webserial") {
        this.samples.push(sample);
        if (this.samples.length > 300) this.samples.shift();
        this.kpiState.textContent = sample.state;
        this.drawWave();
      }
    });
    const isSim = t.kind === "simulator";
    this.modeBadge.textContent = isSim ? "OFFLINE SIMULATOR" : "WEBSERIAL USB-CDC";
    this.modeBadge.className = isSim ? "badge badge-sim" : "badge badge-live";
    this.driveFwdBtn.disabled = !isSim;
    this.driveRevBtn.disabled = !isSim;
  }

  private async connectWebSerial(): Promise<void> {
    if (!isWebSerialSupported()) {
      this.setBanner(
        "WebSerial API requires Chrome/Edge over HTTPS or localhost. Staying in Offline Simulator.",
        "warn",
      );
      return;
    }
    try {
      const serial = new WebSerialTransport();
      await serial.connect();
      const pong = await serial.sendCommand("PING");
      if (pong.type !== "pong") {
        throw new Error("Unexpected handshake response from serial device.");
      }
      await serial.sendCommand("STREAM ON");
      this.attachTransport(serial);
      await this.syncFromDevice();
      this.setBanner(`Connected to ${pong.model} (FW ${pong.fw}) over WebSerial 115200 baud.`, "ok");
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      this.setBanner(`WebSerial connect skipped/failed: ${msg}`, "warn");
    }
  }

  private async switchToSimulator(): Promise<void> {
    if (this.transport.kind === "webserial") {
      await this.transport.disconnect();
    }
    this.attachTransport(this.simulator);
    await this.syncFromDevice();
    this.setBanner("Switched to built-in offline N20 physics & firmware FSM simulator.", "ok");
  }

  private async syncFromDevice(): Promise<void> {
    const cfgMsg = await this.transport.sendCommand("GET_CONFIG");
    if (cfgMsg.type === "config") {
      this.config = {
        level: cfgMsg.level,
        thresh_ma: [...cfgMsg.thresh_ma],
        soft_ms: cfgMsg.soft_ms,
        debounce_ms: cfgMsg.debounce_ms,
        relief_ms: cfgMsg.relief_ms,
      };
    }
    const statMsg = await this.transport.sendCommand("GET_STATS");
    if (statMsg.type === "stats") {
      this.stats = {
        total_screws: statMsg.total_screws,
        tier_screws: [...statMsg.tier_screws],
        stalls: statMsg.stalls,
        overcurrents: statMsg.overcurrents,
        vbat_mv: statMsg.vbat_mv,
      };
    }
    this.renderAll();
  }

  private async selectTier(level: 1 | 2 | 3): Promise<void> {
    const res = await this.transport.sendCommand(buildSetLevelCmd(level));
    if (res.type === "config") {
      this.config = {
        level: res.level,
        thresh_ma: [...res.thresh_ma],
        soft_ms: res.soft_ms,
        debounce_ms: res.debounce_ms,
        relief_ms: res.relief_ms,
      };
      this.setBanner(
        `Active torque tier set to T${level} (${this.config.thresh_ma[level - 1]} mA ≈ ${milliampsToTorqueNm(this.config.thresh_ma[level - 1]).toFixed(2)} N·m).`,
        "ok",
      );
      this.renderAll();
    }
  }

  private updateThresholdPreviews(): void {
    const vals = this.threshInputs.map((el) => Number(el.value));
    vals.forEach((v, idx) => {
      this.threshNmLabels[idx].textContent = `${milliampsToTorqueNm(v).toFixed(3)} N·m`;
    });
    const err = validateThresholds(vals[0], vals[1], vals[2]);
    this.validationMsg.textContent = err ?? "";
    this.validationMsg.hidden = err === null;
    this.applyThreshBtn.disabled = err !== null;
  }

  private async applyThresholds(): Promise<void> {
    const [t1, t2, t3] = this.threshInputs.map((el) => Number(el.value));
    const err = validateThresholds(t1, t2, t3);
    if (err) {
      this.validationMsg.textContent = err;
      this.validationMsg.hidden = false;
      return;
    }
    const res = await this.transport.sendCommand(buildSetThreshCmd(t1, t2, t3));
    if (res.type === "config") {
      this.config = {
        level: res.level,
        thresh_ma: [...res.thresh_ma],
        soft_ms: res.soft_ms,
        debounce_ms: res.debounce_ms,
        relief_ms: res.relief_ms,
      };
      this.setBanner(
        `Calibrated stall thresholds saved to NVM: T1=${t1}mA, T2=${t2}mA, T3=${t3}mA.`,
        "ok",
      );
      this.renderAll();
    } else if (res.type === "error") {
      this.setBanner(`Device rejected calibration: ${res.code}`, "err");
    }
  }

  private async restoreFactoryDefaults(): Promise<void> {
    const [t1, t2, t3] = FACTORY_THRESH_MA;
    const res = await this.transport.sendCommand(buildSetThreshCmd(t1, t2, t3));
    if (res.type === "config") {
      this.config.thresh_ma = [...res.thresh_ma];
      this.setBanner("Restored factory calibration defaults (250 / 650 / 1250 mA).", "ok");
      this.renderAll();
    }
  }

  private runSimulatedDrive(dir: "FWD" | "REV", silent: boolean): void {
    if (this.transport.kind !== "simulator") return;
    const profileId = this.profileSelect.value as ScrewProfileId;
    const result = this.simulator.simulateDriveCycle(dir, profileId);
    this.samples = result.samples;
    this.stats = this.simulator.getStatsSnapshot();

    const finalState =
      result.outcome === "OVERCURRENT_TRIP"
        ? "FAULT_OC"
        : result.outcome === "STALL_PROTECTED"
          ? "BRAKE+RELIEF"
          : "COMPLETED";

    this.kpiState.textContent = finalState;
    this.kpiPeakMa.textContent = `${result.peakMa.toFixed(1)} mA`;
    this.kpiTripNm.textContent = `${result.tripTorqueNm.toFixed(3)} N·m`;

    const now = new Date();
    this.logs.unshift({
      index: this.logs.length + 1,
      timestamp: now.toTimeString().slice(0, 8),
      dir,
      tier: this.config.level,
      profile: SCREW_PROFILES[profileId].id,
      peakMa: result.peakMa,
      torqueNm: result.tripTorqueNm,
      outcome: result.outcome,
    });
    if (this.logs.length > 20) this.logs.pop();

    if (!silent) {
      this.setBanner(
        `Simulated ${dir} cycle on T${this.config.level} (${SCREW_PROFILES[profileId].id}): ${result.outcome} at ${result.peakMa.toFixed(1)} mA (${result.tripTorqueNm.toFixed(3)} N·m).`,
        result.outcome === "OVERCURRENT_TRIP" ? "err" : "ok",
      );
    }
    this.renderAll();
  }

  private async resetStats(): Promise<void> {
    const res = await this.transport.sendCommand("RESET_STATS");
    if (res.type === "stats") {
      this.stats = {
        total_screws: res.total_screws,
        tier_screws: [...res.tier_screws],
        stalls: res.stalls,
        overcurrents: res.overcurrents,
        vbat_mv: res.vbat_mv,
      };
      this.logs = [];
      this.setBanner("Cumulative screw counters and session logs reset.", "ok");
      this.renderAll();
    }
  }

  private exportLogs(fmt: "csv" | "json"): void {
    let content = "";
    let mime = "";
    let filename = "";
    if (fmt === "csv") {
      const header = "index,timestamp,dir,tier,profile,peak_ma,torque_nm,outcome";
      const rows = this.logs.map(
        (r) =>
          `${r.index},${r.timestamp},${r.dir},T${r.tier},${r.profile},${r.peakMa},${r.torqueNm},${r.outcome}`,
      );
      content = [header, ...rows].join("\n") + "\n";
      mime = "text/csv;charset=utf-8";
      filename = "spindrive_session_log.csv";
    } else {
      content = JSON.stringify(
        { config: this.config, stats: this.stats, logs: this.logs },
        null,
        2,
      );
      mime = "application/json;charset=utf-8";
      filename = "spindrive_session_report.json";
    }

    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    this.setBanner(`Exported ${filename} (${this.logs.length} drive events).`, "ok");
  }

  private setBanner(msg: string, tone: "ok" | "warn" | "err"): void {
    this.statusBanner.textContent = msg;
    this.statusBanner.dataset.tone = tone;
  }

  private drawWave(): void {
    renderWaveform(this.canvas, {
      samples: this.samples,
      activeThreshMa: this.config.thresh_ma[this.config.level - 1],
      activeTier: this.config.level,
    });
  }

  private renderAll(): void {
    // Battery pill
    const soc = vbatToSocPercent(this.stats.vbat_mv);
    this.batteryPill.textContent = `14500 Li-Ion ${(this.stats.vbat_mv / 1000).toFixed(2)}V · ${soc}%`;

    // Tier buttons & calibration inputs
    this.tierButtons.forEach((btn, idx) => {
      const active = this.config.level === idx + 1;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-pressed", String(active));
    });

    for (let i = 0; i < 3; i++) {
      const val = this.config.thresh_ma[i];
      this.threshInputs[i].value = String(val);
      this.threshSliders[i].value = String(val);
      this.threshNmLabels[i].textContent = `${milliampsToTorqueNm(val).toFixed(3)} N·m`;
    }
    this.validationMsg.hidden = true;
    this.applyThreshBtn.disabled = false;

    // Usage stats
    this.kpiTotalScrews.textContent = String(this.stats.total_screws);
    this.kpiStalls.textContent = String(this.stats.stalls);
    this.kpiOcFaults.textContent = String(this.stats.overcurrents);

    const maxTierCount = Math.max(1, ...this.stats.tier_screws);
    for (let i = 0; i < 3; i++) {
      const cnt = this.stats.tier_screws[i];
      this.tierCounts[i].textContent = String(cnt);
      const pct = this.stats.total_screws === 0 ? 0 : Math.round((cnt / maxTierCount) * 100);
      this.tierBars[i].style.width = `${pct}%`;
    }

    // Event log table
    this.logBody.innerHTML = "";
    if (this.logs.length === 0) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td colspan="6" class="empty-row">No fastening cycles recorded yet.</td>`;
      this.logBody.appendChild(tr);
    } else {
      for (const entry of this.logs.slice(0, 8)) {
        const tr = document.createElement("tr");
        const pillCls =
          entry.outcome === "OVERCURRENT_TRIP"
            ? "pill-err"
            : entry.outcome === "STALL_PROTECTED"
              ? "pill-ok"
              : "pill-muted";
        tr.innerHTML = `
          <td>${entry.timestamp}</td>
          <td><span class="mono">${entry.dir}</span></td>
          <td>T${entry.tier}</td>
          <td class="mono">${entry.peakMa.toFixed(1)} mA</td>
          <td class="mono">${entry.torqueNm.toFixed(3)} N·m</td>
          <td><span class="pill ${pillCls}">${entry.outcome}</span></td>
        `;
        this.logBody.appendChild(tr);
      }
    }

    this.drawWave();
  }
}

const app = new SpinDriveApp();
void app.init();
