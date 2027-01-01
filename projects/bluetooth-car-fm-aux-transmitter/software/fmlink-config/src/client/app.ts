import {
  BassBoostLevel,
  FREQ_MAX_KHZ,
  FREQ_MIN_KHZ,
  FREQ_STEP_KHZ,
  OutputMode,
  PreemphasisUs,
  QN8027_PAC_MAX_SAFE,
  RdsConfig,
  SpectrumBin,
  SpectrumProfileId,
  calcKt0803lRegs,
  calcQn8027Regs,
  clampAndSnapFreqKhz,
  classifyBatteryVoltage,
  formatFreqMhz,
  generateSpectrum,
  hexByte,
  sanitizeRdsPs,
  sanitizeRdsRt,
  suggestClearChannels,
} from "../lib/fmlinkProtocol.js";

interface AppState {
  connectedMode: "offline-sim" | "webserial";
  freqKhz: number;
  presets: [number, number, number];
  activePreset: number;
  spectrumProfile: SpectrumProfileId;
  spectrum: SpectrumBin[];
  recommended: number[];
  rds: RdsConfig;
  bassBoostEnabled: boolean;
  bassBoostLevel: BassBoostLevel;
  stereo: boolean;
  preemphasisUs: PreemphasisUs;
  outputMode: OutputMode;
  auxPlugged: boolean;
  btConnected: boolean;
  trackIdx: number;
  playing: boolean;
  volumePct: number;
  batteryV: number;
  serialLog: string[];
}

const DEMO_TRACKS = [
  "Midnight Highway - Synthwave FM",
  "Coastal Drive (Lossless A2DP)",
  "Jazz Lounge 96kHz - Car Session",
  "Electric Horizon - Open Road Mix",
];

const state: AppState = {
  connectedMode: "offline-sim",
  freqKhz: 88100,
  presets: [88100, 97900, 107700],
  activePreset: 0,
  spectrumProfile: "metro",
  spectrum: generateSpectrum("metro"),
  recommended: [],
  rds: {
    enabled: true,
    mirrorAvrcp: false,
    piCode: "54A8",
    pty: 10,
    ps: "FM-LINK ",
    rt: "FM-Link Car Open-Source Bluetooth A2DP",
  },
  bassBoostEnabled: true,
  bassBoostLevel: 1,
  stereo: true,
  preemphasisUs: 50,
  outputMode: "AUTO_AUX",
  auxPlugged: false,
  btConnected: true,
  trackIdx: 0,
  playing: true,
  volumePct: 78,
  batteryV: 14.2,
  serialLog: [],
};

state.recommended = suggestClearChannels(state.spectrum, 3);

let serialWriter: WritableStreamDefaultWriter<Uint8Array> | null = null;
const encoder = new TextEncoder();

function $(id: string): HTMLElement {
  const el = document.getElementById(id);
  if (!el) throw new Error(`Missing DOM element #${id}`);
  return el;
}

function logSerial(dir: "TX" | "RX" | "SYS", payload: string): void {
  const ts = new Date().toTimeString().slice(0, 8);
  state.serialLog.unshift(`[${ts}] ${dir} ${payload}`);
  if (state.serialLog.length > 18) state.serialLog.length = 18;
  const logEl = $("serial-log");
  logEl.textContent = state.serialLog.join("\n");
}

function sendDeviceCommand(cmdObj: Record<string, unknown>): void {
  const line = JSON.stringify(cmdObj);
  logSerial("TX", line);
  if (serialWriter) {
    serialWriter.write(encoder.encode(line + "\n")).catch((err) => {
      logSerial("SYS", `WebSerial write error: ${String(err)}`);
    });
  } else {
    const qn = calcQn8027Regs(
      state.freqKhz,
      QN8027_PAC_MAX_SAFE,
      state.stereo,
      state.preemphasisUs
    );
    logSerial(
      "RX",
      JSON.stringify({
        ok: true,
        sim: true,
        freq_khz: state.freqKhz,
        qn_ch: qn.ch,
        vbat_v: Number(state.batteryV.toFixed(2)),
      })
    );
  }
}

function drawSpectrumCanvas(): void {
  const canvas = $("spectrum-canvas") as HTMLCanvasElement;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  const w = Math.max(320, Math.round(rect.width || 640));
  const h = 172;
  if (canvas.width !== w * dpr || canvas.height !== h * dpr) {
    canvas.width = w * dpr;
    canvas.height = h * dpr;
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  // Dark cockpit background
  ctx.fillStyle = "#09111b";
  ctx.fillRect(0, 0, w, h);

  // Horizontal grid lines
  ctx.strokeStyle = "rgba(148, 163, 184, 0.14)";
  ctx.lineWidth = 1;
  for (let gy = 24; gy < h - 22; gy += 32) {
    ctx.beginPath();
    ctx.moveTo(0, gy);
    ctx.lineTo(w, gy);
    ctx.stroke();
  }

  const padL = 12;
  const padR = 12;
  const plotW = w - padL - padR;
  const plotH = h - 38;
  const n = state.spectrum.length;
  const barW = Math.max(1.5, plotW / n);

  // Draw noise spectrum bars
  for (let i = 0; i < n; i++) {
    const bin = state.spectrum[i];
    const x = padL + (i / (n - 1)) * plotW;
    const bh = (bin.noiseDb / 100) * plotH;
    const y = h - 22 - bh;

    if (bin.noiseDb >= 60) {
      ctx.fillStyle = "rgba(244, 63, 94, 0.72)";
    } else if (bin.noiseDb >= 30) {
      ctx.fillStyle = "rgba(245, 158, 11, 0.65)";
    } else {
      ctx.fillStyle = "rgba(34, 211, 238, 0.45)";
    }
    ctx.fillRect(x - barW * 0.4, y, Math.max(1.4, barW * 0.8), bh);
  }

  // Highlight preset slots
  state.presets.forEach((pf, idx) => {
    const frac = (pf - FREQ_MIN_KHZ) / (FREQ_MAX_KHZ - FREQ_MIN_KHZ);
    const px = padL + frac * plotW;
    ctx.strokeStyle = idx === state.activePreset ? "#38bdf8" : "rgba(52, 211, 153, 0.65)";
    ctx.lineWidth = idx === state.activePreset ? 2 : 1.2;
    ctx.setLineDash([4, 3]);
    ctx.beginPath();
    ctx.moveTo(px, 12);
    ctx.lineTo(px, h - 22);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = idx === state.activePreset ? "#38bdf8" : "#34d399";
    ctx.font = "600 10px ui-monospace, monospace";
    ctx.fillText(`P${idx + 1}`, px - 6, 11);
  });

  // Active tuned carrier needle
  const curFrac = (state.freqKhz - FREQ_MIN_KHZ) / (FREQ_MAX_KHZ - FREQ_MIN_KHZ);
  const cx = padL + curFrac * plotW;
  ctx.strokeStyle = "#22d3ee";
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  ctx.moveTo(cx, 16);
  ctx.lineTo(cx, h - 22);
  ctx.stroke();

  // Bottom MHz axis ticks
  ctx.fillStyle = "#94a3b8";
  ctx.font = "500 10px ui-monospace, monospace";
  for (let mhz = 88; mhz <= 108; mhz += 4) {
    const f = ((mhz * 1000 - FREQ_MIN_KHZ) / (FREQ_MAX_KHZ - FREQ_MIN_KHZ)) * plotW + padL;
    ctx.fillText(`${mhz}`, f - 8, h - 6);
  }
}

function render(): void {
  const effectiveBass: BassBoostLevel = state.bassBoostEnabled ? state.bassBoostLevel : 0;
  const qn = calcQn8027Regs(
    state.freqKhz,
    QN8027_PAC_MAX_SAFE,
    state.stereo,
    state.preemphasisUs
  );
  const kt = calcKt0803lRegs(
    state.freqKhz,
    effectiveBass,
    3,
    state.stereo,
    state.preemphasisUs
  );
  const batt = classifyBatteryVoltage(state.batteryV);
  const activeTrack = DEMO_TRACKS[state.trackIdx];
  const activeRdsRt = state.rds.mirrorAvrcp ? sanitizeRdsRt(activeTrack) : sanitizeRdsRt(state.rds.rt);
  const fmMutedByAux =
    state.outputMode === "AUX_ONLY" || (state.outputMode === "AUTO_AUX" && state.auxPlugged);

  // Header badge
  const connBadge = $("connection-badge");
  connBadge.textContent =
    state.connectedMode === "webserial" ? "USB-C WebSerial Connected" : "Offline Simulator Ready";
  connBadge.dataset.mode = state.connectedMode;

  // Main frequency readout & slider
  $("freq-display").textContent = formatFreqMhz(state.freqKhz);
  ($("freq-slider") as HTMLInputElement).value = String(state.freqKhz);

  const curBin = state.spectrum.find((b) => b.freqKhz === state.freqKhz);
  const qualityEl = $("channel-quality");
  if (curBin && curBin.noiseDb < 24) {
    qualityEl.textContent = `CLEAN CHANNEL · Floor ${curBin.noiseDb} dBµV`;
    qualityEl.className = "pill pill-good";
  } else if (curBin && curBin.noiseDb < 50) {
    qualityEl.textContent = `MODERATE ADJACENT · ${curBin.noiseDb} dBµV`;
    qualityEl.className = "pill pill-warn";
  } else {
    qualityEl.textContent = `OCCUPIED (${curBin?.stationLabel ?? "FM"}) · ${curBin?.noiseDb ?? 80} dBµV`;
    qualityEl.className = "pill pill-danger";
  }

  // Preset cards
  state.presets.forEach((pf, idx) => {
    const btn = $(`preset-btn-${idx}`);
    const freqSpan = $(`preset-freq-${idx}`);
    const noiseSpan = $(`preset-noise-${idx}`);
    const b = state.spectrum.find((x) => x.freqKhz === pf);
    freqSpan.textContent = `${formatFreqMhz(pf)} MHz`;
    noiseSpan.textContent = b && b.noiseDb < 24 ? "Blank · Quiet" : `Busy (${b?.noiseDb ?? 0} dB)`;
    btn.classList.toggle("active", idx === state.activePreset && state.freqKhz === pf);
  });

  // Register hex inspection
  $("qn-ch").textContent = String(qn.ch);
  $("qn-r00").textContent = hexByte(qn.regSystem00);
  $("qn-r01").textContent = hexByte(qn.regCh101);
  $("qn-r02").textContent = hexByte(qn.regGplt02);
  $("qn-r04").textContent = hexByte(qn.regPac04);
  $("kt-chsel").textContent = String(kt.chsel);
  $("kt-r00").textContent = hexByte(kt.reg00);
  $("kt-r01").textContent = hexByte(kt.reg01);
  $("kt-r02").textContent = hexByte(kt.reg02);
  $("kt-r04").textContent = hexByte(kt.reg04);

  // RDS preview
  const psSanitized = sanitizeRdsPs(state.rds.ps);
  $("rds-ps-preview").textContent = state.rds.enabled ? psSanitized : "RDS OFF ";
  $("rds-rt-preview").textContent = state.rds.enabled
    ? activeRdsRt || "(Empty Radio Text)"
    : "RDS broadcast disabled";
  $("rds-ps-count").textContent = `${state.rds.ps.length}/8`;
  $("rds-rt-count").textContent = `${state.rds.rt.length}/64`;

  // EQ & Audio path indicators
  const bassLabels = ["OFF (0 dB)", "LOW (+3 dB)", "DEEP (+6 dB)", "MAX (+9 dB)"];
  $("eq-status-badge").textContent = bassLabels[effectiveBass];
  ($("bass-boost-toggle") as HTMLInputElement).checked = state.bassBoostEnabled;
  ($("bass-level-select") as HTMLSelectElement).disabled = !state.bassBoostEnabled;
  ($("bass-level-select") as HTMLSelectElement).value = String(state.bassBoostLevel);
  ($("aux-plugged-toggle") as HTMLInputElement).checked = state.auxPlugged;
  $("audio-route-badge").textContent = fmMutedByAux
    ? "3.5mm Isolated AUX Active (FM Muted · Zero Ground-Loop)"
    : state.auxPlugged
    ? "Dual FM + Isolated 3.5mm AUX Active"
    : "Stereo Micro-Power FM TX Active (<=10 nW ERP)";

  // Battery diagnostic card
  $("batt-voltage-val").textContent = `${state.batteryV.toFixed(1)} V`;
  $("batt-system-badge").textContent = `${batt.system}V SYSTEM`;
  const battStateEl = $("batt-state-banner");
  battStateEl.textContent = `${batt.labelZh} · ${batt.labelEn}`;
  battStateEl.dataset.state = batt.state;
  battStateEl.className = batt.alarm ? "batt-banner alarm" : "batt-banner ok";
  ($("batt-slider") as HTMLInputElement).value = String(state.batteryV);

  // Simulated 1.3" SH1106 OLED screen
  $("oled-freq").textContent = fmMutedByAux ? "AUX DIRECT" : `${formatFreqMhz(state.freqKhz)} MHz`;
  $("oled-mode").textContent = `${state.btConnected ? "BT A2DP" : "PAIRING"} · ${
    state.stereo ? "ST" : "MO"
  } · EQ+${effectiveBass * 3}dB`;
  $("oled-track").textContent = `${state.playing ? "▶" : "⏸"} ${activeTrack}`;
  $("oled-batt").textContent = `${state.batteryV.toFixed(1)}V ${batt.alarm ? "⚠ ALERT" : "OK"}`;
  $("oled-batt").classList.toggle("oled-alert", batt.alarm);
  $("oled-vol").textContent = `VOL ${state.volumePct}%`;
  $("oled-rds").textContent = state.rds.enabled ? `RDS: ${psSanitized.trim()}` : "RDS: OFF";

  drawSpectrumCanvas();
}

function setFrequency(newFreqKhz: number): void {
  state.freqKhz = clampAndSnapFreqKhz(newFreqKhz);
  const matchIdx = state.presets.indexOf(state.freqKhz);
  if (matchIdx >= 0) state.activePreset = matchIdx;
  sendDeviceCommand({ cmd: "SET_FREQ", freq_khz: state.freqKhz });
  render();
}

async function connectWebSerial(): Promise<void> {
  if (!navigator.serial) {
    logSerial("SYS", "Browser does not support WebSerial API; staying in Offline Simulator.");
    return;
  }
  try {
    const port = await navigator.serial.requestPort();
    await port.open({ baudRate: 115200 });
    serialWriter = port.writable ? port.writable.getWriter() : null;
    state.connectedMode = "webserial";
    logSerial("SYS", "Connected to FM-Link Car via WebSerial (115200 8N1)");
    sendDeviceCommand({ cmd: "GET_STATUS" });
    render();
  } catch (err) {
    logSerial("SYS", `WebSerial connect cancelled: ${String(err)}`);
  }
}

function exportConfigJson(): void {
  const payload = {
    project: "FM-Link Car (bluetooth-car-fm-aux-transmitter)",
    version: "1.0.0",
    freq_khz: state.freqKhz,
    presets_khz: state.presets,
    rds: state.rds,
    eq: {
      bass_boost_enabled: state.bassBoostEnabled,
      bass_boost_level: state.bassBoostEnabled ? state.bassBoostLevel : 0,
      stereo: state.stereo,
      preemphasis_us: state.preemphasisUs,
    },
    output_mode: state.outputMode,
  };
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "fmlink-car-config.json";
  a.click();
  URL.revokeObjectURL(url);
  logSerial("SYS", "Exported fmlink-car-config.json");
}

function wireEvents(): void {
  $("btn-webserial").addEventListener("click", () => {
    void connectWebSerial();
  });
  $("btn-export-json").addEventListener("click", exportConfigJson);

  $("btn-freq-down").addEventListener("click", () => setFrequency(state.freqKhz - FREQ_STEP_KHZ));
  $("btn-freq-up").addEventListener("click", () => setFrequency(state.freqKhz + FREQ_STEP_KHZ));
  $("freq-slider").addEventListener("input", (e) => {
    setFrequency(Number((e.target as HTMLInputElement).value));
  });

  $("spectrum-profile").addEventListener("change", (e) => {
    state.spectrumProfile = (e.target as HTMLSelectElement).value as SpectrumProfileId;
    state.spectrum = generateSpectrum(state.spectrumProfile);
    state.recommended = suggestClearChannels(state.spectrum, 3);
    logSerial("SYS", `RF profile switched to "${state.spectrumProfile}"`);
    render();
  });

  $("btn-scan-clear").addEventListener("click", () => {
    const rec = suggestClearChannels(state.spectrum, 3);
    if (rec.length === 3) {
      state.presets = [rec[0], rec[1], rec[2]];
      state.activePreset = 0;
      state.freqKhz = rec[0];
      sendDeviceCommand({ cmd: "SET_PRESETS", presets: state.presets, active: 0 });
      logSerial(
        "SYS",
        `Auto-assigned 3 quietest blank channels: ${rec.map(formatFreqMhz).join(" / ")} MHz`
      );
      render();
    }
  });

  [0, 1, 2].forEach((idx) => {
    $(`preset-btn-${idx}`).addEventListener("click", () => {
      state.activePreset = idx;
      setFrequency(state.presets[idx]);
    });
    $(`preset-save-${idx}`).addEventListener("click", (e) => {
      e.stopPropagation();
      state.presets[idx] = state.freqKhz;
      state.activePreset = idx;
      sendDeviceCommand({ cmd: "SET_PRESET", slot: idx, freq_khz: state.freqKhz });
      render();
    });
  });

  // RDS controls
  $("rds-enabled-toggle").addEventListener("change", (e) => {
    state.rds.enabled = (e.target as HTMLInputElement).checked;
    sendDeviceCommand({ cmd: "SET_RDS", ...state.rds });
    render();
  });
  $("rds-mirror-toggle").addEventListener("change", (e) => {
    state.rds.mirrorAvrcp = (e.target as HTMLInputElement).checked;
    sendDeviceCommand({ cmd: "SET_RDS", ...state.rds });
    render();
  });
  $("rds-ps-input").addEventListener("input", (e) => {
    state.rds.ps = (e.target as HTMLInputElement).value.slice(0, 8);
    render();
  });
  $("rds-rt-input").addEventListener("input", (e) => {
    state.rds.rt = (e.target as HTMLInputElement).value.slice(0, 64);
    render();
  });
  $("btn-apply-rds").addEventListener("click", () => {
    state.rds.ps = sanitizeRdsPs(state.rds.ps);
    state.rds.rt = sanitizeRdsRt(state.rds.rt);
    ($("rds-ps-input") as HTMLInputElement).value = state.rds.ps.trimEnd();
    ($("rds-rt-input") as HTMLInputElement).value = state.rds.rt;
    sendDeviceCommand({ cmd: "SET_RDS", enabled: state.rds.enabled, ps: state.rds.ps, rt: state.rds.rt });
    render();
  });

  // Bass Boost EQ & Output mode
  $("bass-boost-toggle").addEventListener("change", (e) => {
    state.bassBoostEnabled = (e.target as HTMLInputElement).checked;
    sendDeviceCommand({
      cmd: "SET_EQ",
      bass_boost: state.bassBoostEnabled ? state.bassBoostLevel : 0,
      stereo: state.stereo,
      preemphasis_us: state.preemphasisUs,
    });
    render();
  });
  $("bass-level-select").addEventListener("change", (e) => {
    state.bassBoostLevel = Number((e.target as HTMLSelectElement).value) as BassBoostLevel;
    sendDeviceCommand({
      cmd: "SET_EQ",
      bass_boost: state.bassBoostEnabled ? state.bassBoostLevel : 0,
      stereo: state.stereo,
      preemphasis_us: state.preemphasisUs,
    });
    render();
  });
  $("stereo-toggle").addEventListener("change", (e) => {
    state.stereo = (e.target as HTMLInputElement).checked;
    sendDeviceCommand({
      cmd: "SET_EQ",
      bass_boost: state.bassBoostEnabled ? state.bassBoostLevel : 0,
      stereo: state.stereo,
      preemphasis_us: state.preemphasisUs,
    });
    render();
  });
  $("preemphasis-select").addEventListener("change", (e) => {
    state.preemphasisUs = Number((e.target as HTMLSelectElement).value) as PreemphasisUs;
    sendDeviceCommand({
      cmd: "SET_EQ",
      bass_boost: state.bassBoostEnabled ? state.bassBoostLevel : 0,
      stereo: state.stereo,
      preemphasis_us: state.preemphasisUs,
    });
    render();
  });
  $("output-mode-select").addEventListener("change", (e) => {
    state.outputMode = (e.target as HTMLSelectElement).value as OutputMode;
    sendDeviceCommand({ cmd: "SET_OUTPUT", mode: state.outputMode });
    render();
  });
  $("aux-plugged-toggle").addEventListener("change", (e) => {
    state.auxPlugged = (e.target as HTMLInputElement).checked;
    logSerial("SYS", `Simulated 3.5mm AUX cable ${state.auxPlugged ? "PLUGGED" : "UNPLUGGED"}`);
    render();
  });

  // Battery simulator
  $("batt-slider").addEventListener("input", (e) => {
    state.batteryV = Number((e.target as HTMLInputElement).value);
    render();
  });
  $("btn-batt-low").addEventListener("click", () => {
    state.batteryV = 11.5;
    logSerial("SYS", "Fault Injection: Engine-Off Low Battery (11.5V < 11.8V)");
    render();
  });
  $("btn-batt-normal").addEventListener("click", () => {
    state.batteryV = 14.2;
    logSerial("SYS", "Simulated Healthy 12V Alternator Charging (14.2V)");
    render();
  });
  $("btn-batt-over").addEventListener("click", () => {
    state.batteryV = 15.1;
    logSerial("SYS", "Fault Injection: Alternator Over-Voltage (15.1V > 14.8V)");
    render();
  });
  $("btn-batt-24v").addEventListener("click", () => {
    state.batteryV = 27.6;
    logSerial("SYS", "Simulated 24V Commercial Truck Alternator (27.6V)");
    render();
  });

  // Virtual Blind-Op EC11 Rotary Knob controls
  $("knob-prev").addEventListener("click", () => {
    state.trackIdx = (state.trackIdx + DEMO_TRACKS.length - 1) % DEMO_TRACKS.length;
    logSerial("SYS", `AVRCP Triple-Click -> Prev Track: ${DEMO_TRACKS[state.trackIdx]}`);
    render();
  });
  $("knob-play").addEventListener("click", () => {
    state.playing = !state.playing;
    logSerial("SYS", `AVRCP Single-Click -> ${state.playing ? "PLAY" : "PAUSE"}`);
    render();
  });
  $("knob-next").addEventListener("click", () => {
    state.trackIdx = (state.trackIdx + 1) % DEMO_TRACKS.length;
    logSerial("SYS", `AVRCP Double-Click -> Next Track: ${DEMO_TRACKS[state.trackIdx]}`);
    render();
  });
  $("knob-preset").addEventListener("click", () => {
    state.activePreset = (state.activePreset + 1) % 3;
    setFrequency(state.presets[state.activePreset]);
  });

  window.addEventListener("resize", drawSpectrumCanvas);
}

document.addEventListener("DOMContentLoaded", () => {
  ($("rds-ps-input") as HTMLInputElement).value = state.rds.ps.trimEnd();
  ($("rds-rt-input") as HTMLInputElement).value = state.rds.rt;
  wireEvents();
  logSerial("SYS", "FM-Link Car Configurator v1.0 initialized (Offline Simulator Mode)");
  render();
});
