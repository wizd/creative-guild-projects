import { SynchronizedWaveformPlotter } from "./charts.ts";
import {
  PRESETS,
  clampCurrentA,
  clampVoltageV,
  decodeFaultFlags,
  formatOutputCommand,
  formatPresetCommand,
  formatSetCommand,
  samplesToCsv,
  type TelemetrySample,
} from "./protocol.ts";
import { WebSerialClient } from "./serial.ts";
import { MiniPsuSimulator, type DemoLoadProfile } from "./simulator.ts";

const MAX_BUFFER_SAMPLES = 3600; // 72 seconds at 50 Hz

const byId = <T extends HTMLElement>(id: string): T => {
  const el = document.getElementById(id);
  if (!el) throw new Error(`Missing DOM element #${id}`);
  return el as T;
};

const samples: TelemetrySample[] = [];
const sim = new MiniPsuSimulator(0);
const serial = new WebSerialClient();

let sourceMode: "demo" | "serial" = "demo";
let paused = false;
let tableVisible = false;
let activePreset = 3;
let outputOn = true;

// Prefill 30 seconds (1500 frames @ 50Hz) of rich initial demo data so the default 30s window fills edge-to-edge
for (let i = 0; i < 1500; i++) {
  samples.push(sim.step(20));
}

const plotter = new SynchronizedWaveformPlotter(
  byId("charts-stack"),
  byId("chart-tooltip"),
  {
    voltage: byId<HTMLCanvasElement>("canvas-voltage"),
    current: byId<HTMLCanvasElement>("canvas-current"),
    power: byId<HTMLCanvasElement>("canvas-power"),
  }
);

const connPill = byId("conn-pill");
const connLabel = byId("conn-label");
const kpiVout = byId("kpi-vout");
const kpiVset = byId("kpi-vset");
const kpiIout = byId("kpi-iout");
const kpiIset = byId("kpi-iset");
const kpiPout = byId("kpi-pout");
const kpiEff = byId("kpi-eff");
const kpiMah = byId("kpi-mah");
const kpiWh = byId("kpi-wh");
const kpiTemp = byId("kpi-temp");
const modeBadge = byId("mode-badge");
const modeIcon = byId("mode-icon");
const modeText = byId("mode-text");
const faultText = byId("fault-text");

const btnOutputToggle = byId<HTMLButtonElement>("btn-output-toggle");
const outputBtnTitle = byId("output-btn-title");
const outputBtnSub = byId("output-btn-sub");
const btnClearFault = byId<HTMLButtonElement>("btn-clear-fault");
const presetGrid = byId("preset-grid");
const rangeV = byId<HTMLInputElement>("range-voltage");
const inputV = byId<HTMLInputElement>("input-voltage");
const rangeI = byId<HTMLInputElement>("range-current");
const inputI = byId<HTMLInputElement>("input-current");
const selectProfile = byId<HTMLSelectElement>("select-profile");
const chartLiveV = byId("chart-live-v");
const chartLiveI = byId("chart-live-i");
const chartLiveP = byId("chart-live-p");
const tablePanel = byId("table-panel");
const telemetryTbody = byId("telemetry-tbody");
const sampleCountLabel = byId("sample-count-label");

// Render 5 Preset Buttons
function renderPresetButtons(): void {
  presetGrid.innerHTML = "";
  for (const p of PRESETS) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `preset-btn${activePreset === p.index ? " active" : ""}`;
    btn.dataset.preset = String(p.index);
    btn.innerHTML = `<strong>${p.voltageV.toFixed(1)} V / ${p.currentA.toFixed(1)} A</strong><span>P${p.index + 1} · ${p.label}</span>`;
    btn.addEventListener("click", () => {
      activePreset = p.index;
      syncSetpointInputs(p.voltageV, p.currentA);
      if (sourceMode === "serial" && serial.isConnected()) {
        void serial.sendCommand(formatPresetCommand(p.index));
      } else {
        sim.applyPreset(p.index);
      }
      renderPresetButtons();
    });
    presetGrid.appendChild(btn);
  }
}

function syncSetpointInputs(v: number, i: number): void {
  rangeV.value = v.toFixed(2);
  inputV.value = v.toFixed(2);
  rangeI.value = i.toFixed(2);
  inputI.value = i.toFixed(2);
}

function pushSample(sample: TelemetrySample): void {
  if (!paused) {
    samples.push(sample);
    if (samples.length > MAX_BUFFER_SAMPLES) {
      samples.splice(0, samples.length - MAX_BUFFER_SAMPLES);
    }
  }
  outputOn = sample.outputOn;
  updateHud(sample);
}

function updateHud(s: TelemetrySample): void {
  kpiVout.innerHTML = `${s.vOutV.toFixed(3)} <span class="unit">V</span>`;
  kpiVset.textContent = `Set ${s.vSetV.toFixed(2)} V`;
  kpiIout.innerHTML = `${s.iOutA.toFixed(3)} <span class="unit">A</span>`;
  kpiIset.textContent = `Lim ${s.iSetA.toFixed(2)} A`;
  kpiPout.innerHTML = `${s.pOutW.toFixed(2)} <span class="unit">W</span>`;
  kpiEff.textContent = `PD ${s.vInV.toFixed(1)} V`;
  kpiMah.textContent = s.mah.toFixed(2);
  kpiWh.textContent = s.wh.toFixed(3);
  kpiTemp.textContent = `${s.tempC.toFixed(1)} °C`;

  chartLiveV.textContent = `${s.vOutV.toFixed(3)} V`;
  chartLiveI.textContent = `${s.iOutA.toFixed(3)} A`;
  chartLiveP.textContent = `${s.pOutW.toFixed(2)} W`;

  modeBadge.dataset.mode = s.mode;
  if (s.mode === "CV") {
    modeIcon.textContent = "✓";
    modeText.textContent = "CV REGULATING";
  } else if (s.mode === "CC") {
    modeIcon.textContent = "▲";
    modeText.textContent = "CC LIMITING";
  } else if (s.mode === "FAULT") {
    modeIcon.textContent = "✕";
    modeText.textContent = "FAULT TRIPPED";
  } else {
    modeIcon.textContent = "○";
    modeText.textContent = "OUTPUT OFF";
  }

  const faults = decodeFaultFlags(s.faultMask);
  faultText.textContent = faults.length > 0 ? `Latched: ${faults.join(", ")}` : "Protection Armed";
  btnClearFault.classList.toggle("hidden", s.faultMask === 0);

  btnOutputToggle.dataset.active = String(s.outputOn);
  outputBtnTitle.textContent = s.outputOn ? "OUTPUT ON — PRESS TO CUT" : "OUTPUT OFF";
  outputBtnSub.textContent = s.outputOn
    ? "Terminals energized · Click for instant emergency stop"
    : "Click to energize terminals (4mm / XT30)";
}

function renderTable(): void {
  if (!tableVisible) return;
  sampleCountLabel.textContent = `${samples.length} samples captured`;
  const recent = samples.slice(-40).reverse();
  telemetryTbody.innerHTML = recent
    .map(
      (s) => `<tr>
        <td>${(s.timestampMs / 1000).toFixed(2)}</td>
        <td>${s.vOutV.toFixed(3)}</td>
        <td>${s.vSetV.toFixed(2)}</td>
        <td>${s.iOutA.toFixed(3)}</td>
        <td>${s.iSetA.toFixed(2)}</td>
        <td>${s.pOutW.toFixed(2)}</td>
        <td>${s.tempC.toFixed(1)}</td>
        <td>${s.mode}</td>
      </tr>`
    )
    .join("");
}

// Event Wiring
rangeV.addEventListener("input", () => (inputV.value = Number(rangeV.value).toFixed(2)));
inputV.addEventListener("change", () => {
  const v = clampVoltageV(Number(inputV.value) || 5);
  syncSetpointInputs(v, Number(inputI.value) || 2);
});
rangeI.addEventListener("input", () => (inputI.value = Number(rangeI.value).toFixed(2)));
inputI.addEventListener("change", () => {
  const i = clampCurrentA(Number(inputI.value) || 2);
  syncSetpointInputs(Number(inputV.value) || 5, i);
});

byId("btn-apply-setpoint").addEventListener("click", () => {
  const v = clampVoltageV(Number(inputV.value));
  const i = clampCurrentA(Number(inputI.value));
  syncSetpointInputs(v, i);
  activePreset = -1;
  renderPresetButtons();
  if (sourceMode === "serial" && serial.isConnected()) {
    void serial.sendCommand(formatSetCommand(v, i));
  } else {
    sim.setTargets(v, i, -1);
  }
});

btnOutputToggle.addEventListener("click", () => {
  const next = !outputOn;
  if (sourceMode === "serial" && serial.isConnected()) {
    void serial.sendCommand(formatOutputCommand(next));
  } else {
    sim.setOutput(next);
  }
});

btnClearFault.addEventListener("click", () => {
  if (sourceMode === "serial" && serial.isConnected()) {
    void serial.sendCommand("CLEAR_FAULT\n");
  } else {
    sim.clearFault();
  }
});

byId("btn-reset-energy").addEventListener("click", () => {
  if (sourceMode === "serial" && serial.isConnected()) {
    void serial.sendCommand("RESET_ENERGY\n");
  } else {
    sim.resetEnergy();
  }
});

selectProfile.addEventListener("change", () => {
  sim.setProfile(selectProfile.value as DemoLoadProfile);
});

byId("btn-inject-ovp").addEventListener("click", () => {
  sim.injectFault("ovp");
});

byId("btn-inject-ocp").addEventListener("click", () => {
  sim.injectFault("ocp");
});

byId("btn-pause").addEventListener("click", (ev) => {
  paused = !paused;
  (ev.currentTarget as HTMLButtonElement).textContent = paused ? "Resume" : "Pause";
});

byId("btn-clear").addEventListener("click", () => {
  samples.length = 0;
  plotter.render(samples);
  renderTable();
});

byId("btn-table-toggle").addEventListener("click", (ev) => {
  tableVisible = !tableVisible;
  tablePanel.classList.toggle("hidden", !tableVisible);
  (ev.currentTarget as HTMLButtonElement).textContent = tableVisible ? "Hide Table" : "Table View";
  renderTable();
});

byId("btn-export-csv").addEventListener("click", () => {
  const csv = samplesToCsv(samples);
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `minipsu-telemetry-${Date.now()}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
});

for (const btn of document.querySelectorAll<HTMLButtonElement>(".seg-btn[data-window]")) {
  btn.addEventListener("click", () => {
    for (const other of document.querySelectorAll(".seg-btn[data-window]")) {
      other.classList.remove("active");
    }
    btn.classList.add("active");
    plotter.setWindowSeconds(Number(btn.dataset.window || 30));
    plotter.render(samples);
  });
}

byId("btn-theme").addEventListener("click", (ev) => {
  const root = document.documentElement;
  const isDark = root.dataset.theme === "dark";
  root.dataset.theme = isDark ? "light" : "dark";
  (ev.currentTarget as HTMLButtonElement).textContent = isDark ? "Dark Mode" : "Light Mode";
  plotter.render(samples);
});

byId("btn-demo-toggle").addEventListener("click", async () => {
  if (serial.isConnected()) {
    await serial.disconnect();
  }
  sourceMode = "demo";
  connPill.dataset.state = "demo";
  connLabel.textContent = "Offline Demo · 50 Hz";
});

byId("btn-webserial").addEventListener("click", async () => {
  if (!WebSerialClient.isSupported()) {
    connLabel.textContent = "WebSerial N/A (Demo Active)";
    return;
  }
  try {
    await serial.connect(
      (sample) => pushSample(sample),
      () => {
        sourceMode = "demo";
        connPill.dataset.state = "demo";
        connLabel.textContent = "Serial Disconnected · Demo";
      }
    );
    sourceMode = "serial";
    connPill.dataset.state = "serial";
    connLabel.textContent = "WebSerial Connected · 115200";
  } catch {
    connLabel.textContent = "Serial Cancelled · Demo";
  }
});

// Initialize UI
syncSetpointInputs(12.0, 3.0);
renderPresetButtons();
if (samples.length > 0) {
  updateHud(samples[samples.length - 1]);
}
plotter.render(samples);

// 50 Hz telemetry acquisition loop (20 ms period in Demo Mode)
let frameCounter = 0;
window.setInterval(() => {
  if (sourceMode === "demo") {
    const sample = sim.step(20);
    pushSample(sample);
  }
  frameCounter++;
  if (frameCounter % 2 === 0) {
    plotter.render(samples);
  }
  if (tableVisible && frameCounter % 15 === 0) {
    renderTable();
  }
}, 20);

window.addEventListener("resize", () => plotter.render(samples));
