import {
  applyCalibration,
  calibrateTwoPoint,
  calibrateZeroPoint,
  CalibrationState,
  computeErrorPercent,
  FACTORY_CALIBRATION,
} from "../core/calibration.js";
import { createCustomPreset, FACTORY_PRESETS, TirePreset } from "../core/presets.js";
import {
  InflationSession,
  InflationSimulator,
  runFullSimulation,
  UVLO_WARN_V,
} from "../core/simulator.js";
import {
  ALL_UNITS,
  formatPressure,
  formatPressureValue,
  fromKpa,
  PressureUnit,
  toKpa,
} from "../core/units.js";
import { renderInflationChart } from "./chart.js";

const STORAGE_KEYS = {
  presets: "airgauge_presets_v2",
  calibration: "airgauge_cal_v2",
  history: "airgauge_history_v2",
  theme: "airgauge_theme_v2",
};

interface AppState {
  unit: PressureUnit;
  theme: "light" | "dark";
  presets: TirePreset[];
  activePresetId: string;
  calibration: CalibrationState;
  history: InflationSession[];
  selectedSessionId: string | null;
  chartView: "chart" | "table";
  showRawTrace: boolean;
  simStartPsi: number;
  simBatteryV: number;
  simPulsationPsi: number;
  simSpeed: number;
  simRunning: boolean;
  simInstance: InflationSimulator | null;
  simTimerId: number | null;
  statusBanner: { kind: "good" | "warning" | "critical"; text: string } | null;
  zeroRawInputPsi: number;
  refTrueInputPsi: number;
  refRawInputPsi: number;
}

function escapeHtml(s: string): string {
  return s.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
}

function loadJson<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function saveJson(key: string, value: unknown): void {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Ignore storage quota issues in private browsing
  }
}

function seedDemoHistory(): InflationSession[] {
  const sedanRun = runFullSimulation(
    {
      presetName: "Sedan (轿车) · Front Left",
      startKpa: toKpa(28.0, "PSI"),
      targetKpa: toKpa(36.0, "PSI"),
      batteryStartV: 12.1,
      pulsationAmpKpa: toKpa(1.6, "PSI"),
      flowRateKpaPerSec: toKpa(0.75, "PSI"),
      calibration: FACTORY_CALIBRATION,
    },
    0.25
  );
  const bikeRun = runFullSimulation(
    {
      presetName: "Road Bike (公路自行车) · 700×28c",
      startKpa: toKpa(62.0, "PSI"),
      targetKpa: toKpa(85.0, "PSI"),
      batteryStartV: 11.9,
      pulsationAmpKpa: toKpa(2.1, "PSI"),
      flowRateKpaPerSec: toKpa(2.2, "PSI"),
      calibration: FACTORY_CALIBRATION,
    },
    0.25
  );
  return [sedanRun, bikeRun];
}

export function mountAirGaugeApp(root: HTMLElement): void {
  const initialPresets = loadJson<TirePreset[]>(STORAGE_KEYS.presets, [...FACTORY_PRESETS]);
  const initialHistory = loadJson<InflationSession[]>(STORAGE_KEYS.history, seedDemoHistory());
  const initialTheme = loadJson<"light" | "dark">(STORAGE_KEYS.theme, "light");

  const state: AppState = {
    unit: "PSI",
    theme: initialTheme,
    presets: initialPresets.length >= 5 ? initialPresets : [...FACTORY_PRESETS],
    activePresetId: (initialPresets[0] ?? FACTORY_PRESETS[0]).id,
    calibration: loadJson<CalibrationState>(STORAGE_KEYS.calibration, { ...FACTORY_CALIBRATION }),
    history: initialHistory,
    selectedSessionId: initialHistory[0]?.id ?? null,
    chartView: "chart",
    showRawTrace: true,
    simStartPsi: 26.0,
    simBatteryV: 12.1,
    simPulsationPsi: 1.8,
    simSpeed: 20,
    simRunning: false,
    simInstance: null,
    simTimerId: null,
    statusBanner: null,
    zeroRawInputPsi: 0.4,
    refTrueInputPsi: 50.0,
    refRawInputPsi: 48.9,
  };

  document.documentElement.dataset.theme = state.theme;

  function activePreset(): TirePreset {
    return state.presets.find((p) => p.id === state.activePresetId) ?? state.presets[0];
  }

  function activeSession(): InflationSession | null {
    if (state.simInstance) {
      return state.simInstance.toSession();
    }
    return state.history.find((h) => h.id === state.selectedSessionId) ?? state.history[0] ?? null;
  }

  function stopSimTimer(): void {
    if (state.simTimerId !== null) {
      window.clearInterval(state.simTimerId);
      state.simTimerId = null;
    }
    state.simRunning = false;
  }

  function startSimulation(opts?: { simulateTimeout?: boolean; forceLowBattery?: boolean }): void {
    stopSimTimer();
    const preset = activePreset();
    const startKpa = opts?.simulateTimeout
      ? toKpa(18.0, "PSI")
      : Math.min(toKpa(state.simStartPsi, "PSI"), Math.max(0, preset.targetKpa - toKpa(4.0, "PSI")));
    const batV = opts?.forceLowBattery ? 9.75 : state.simBatteryV;

    const sim = new InflationSimulator({
      presetName: `${preset.name} (${preset.nameZh})`,
      startKpa,
      targetKpa: preset.targetKpa,
      batteryStartV: batV,
      pulsationAmpKpa: toKpa(state.simPulsationPsi, "PSI"),
      flowRateKpaPerSec: toKpa(preset.targetKpa > 400 ? 2.4 : 0.85, "PSI"),
      simulateOverheatTimeout: Boolean(opts?.simulateTimeout),
      calibration: state.calibration,
    });
    sim.start();
    state.simInstance = sim;
    state.simRunning = !sim.isFinished();

    const finishRun = () => {
      stopSimTimer();
      const completed = sim.toSession();
      state.history = [completed, ...state.history].slice(0, 20);
      state.selectedSessionId = completed.id;
      state.simInstance = null;
      saveJson(STORAGE_KEYS.history, state.history);
      if (completed.outcome === "TARGET_REACHED") {
        state.statusBanner = {
          kind: "good",
          text: `Auto-shutoff complete · Settled at ${formatPressure(completed.finalKpa, state.unit)} in ${completed.durationSec.toFixed(1)}s`,
        };
      } else if (completed.outcome === "FAULT_TIMEOUT") {
        state.statusBanner = {
          kind: "critical",
          text: `10-min (600s) overheat protection triggered · Pump locked for 120s cooldown`,
        };
      } else if (completed.outcome === "FAULT_UNDERVOLTAGE") {
        state.statusBanner = {
          kind: "critical",
          text: `3S battery UVLO cutoff (<9.6V) triggered at ${completed.minBatteryV.toFixed(2)}V · Pump disabled`,
        };
      }
      render();
    };

    if (sim.isFinished()) {
      finishRun();
      return;
    }

    const stepDt = opts?.simulateTimeout ? 4.0 : 0.25;
    const stepsPerTick = opts?.simulateTimeout ? 15 : Math.max(1, Math.round(state.simSpeed / 5));

    state.simTimerId = window.setInterval(() => {
      for (let i = 0; i < stepsPerTick; i++) {
        if (sim.isFinished()) break;
        sim.step(stepDt);
      }
      if (sim.isFinished()) {
        finishRun();
      } else {
        updateLiveTelemetryDom();
      }
    }, 60);

    render();
  }

  function updateLiveTelemetryDom(): void {
    const sess = activeSession();
    const chartEl = root.querySelector<HTMLElement>("#inflation-chart-host");
    if (chartEl && sess) {
      renderInflationChart(chartEl, {
        points: sess.points,
        targetKpa: sess.targetKpa,
        unit: state.unit,
        showRaw: state.showRawTrace,
        viewMode: state.chartView,
      });
    }
    const liveValEl = root.querySelector<HTMLElement>("#hero-pressure-val");
    const liveStateEl = root.querySelector<HTMLElement>("#hero-fsm-state");
    const liveBatEl = root.querySelector<HTMLElement>("#hero-battery-val");
    const liveTimeEl = root.querySelector<HTMLElement>("#hero-elapsed-val");
    if (sess && liveValEl && liveStateEl && liveBatEl && liveTimeEl) {
      const last = sess.points[sess.points.length - 1];
      liveValEl.textContent = formatPressureValue(last?.filteredKpa ?? sess.finalKpa, state.unit);
      liveStateEl.textContent = last?.state ?? sess.outcome;
      liveStateEl.className = `state-chip state-${(last?.state ?? sess.outcome).toLowerCase()}`;
      liveBatEl.textContent = `${(last?.batteryV ?? sess.minBatteryV).toFixed(2)} V`;
      liveTimeEl.textContent = `${sess.durationSec.toFixed(1)} s`;
    }
  }

  function render(): void {
    const preset = activePreset();
    const sess = activeSession();
    const lastPt = sess?.points[sess.points.length - 1];
    const currentKpa = lastPt ? lastPt.filteredKpa : preset.targetKpa;
    const currentState = lastPt ? lastPt.state : "IDLE";
    const currentBat = lastPt ? lastPt.batteryV : state.simBatteryV;
    const rawPreviewKpa = toKpa(state.refRawInputPsi, "PSI");
    const calPreviewKpa = applyCalibration(state.calibration, rawPreviewKpa);
    const errBefore = computeErrorPercent(rawPreviewKpa, toKpa(state.refTrueInputPsi, "PSI"));
    const errAfter = computeErrorPercent(calPreviewKpa, toKpa(state.refTrueInputPsi, "PSI"));

    const firmwareSyncJson = JSON.stringify(
      {
        schema: "airgauge-v2",
        activePreset: preset.name,
        unit: state.unit,
        target_kpa: Number(preset.targetKpa.toFixed(2)),
        calibration: {
          zero_offset_kpa: state.calibration.zeroOffsetKpa,
          span_scale: state.calibration.spanScale,
        },
        presets: state.presets.map((p) => ({
          name: p.name,
          target_kpa: Number(p.targetKpa.toFixed(2)),
        })),
      },
      null,
      2
    );

    root.innerHTML = `
      <div class="viz-root">
        <header class="topbar">
          <div class="brand">
            <div class="brand-badge">AG</div>
            <div>
              <h1>AirGauge Tire · 胎压预设与校准控制面板</h1>
              <p class="subtitle">Creative Guild #88 · ESP32-C3 + XGZP6847A (0–1000 kPa) · Phase 2 Companion Workbench (MIT)</p>
            </div>
          </div>
          <div class="topbar-controls">
            <div class="segmented" role="group" aria-label="Pressure unit selector">
              ${ALL_UNITS.map(
                (u) =>
                  `<button type="button" class="seg-btn ${state.unit === u ? "active" : ""}" data-action="unit" data-unit="${escapeHtml(
                    u
                  )}">${escapeHtml(u)}</button>`
              ).join("")}
            </div>
            <button type="button" class="btn-ghost" data-action="toggle-theme" aria-label="Toggle color theme">
              ${state.theme === "light" ? "Dark Mode" : "Light Mode"}
            </button>
          </div>
        </header>

        ${
          state.statusBanner
            ? `<div class="status-banner status-${state.statusBanner.kind}" role="status">
                 <span class="status-dot"></span>
                 <span>${escapeHtml(state.statusBanner.text)}</span>
               </div>`
            : ""
        }

        <section class="kpi-strip" aria-label="Live telemetry summary">
          <article class="kpi-card">
            <span class="kpi-label">Filtered Pressure · 滤波胎压</span>
            <div class="kpi-hero"><span id="hero-pressure-val">${formatPressureValue(currentKpa, state.unit)}</span> <small>${escapeHtml(
      state.unit
    )}</small></div>
            <span class="kpi-meta">Target: ${escapeHtml(formatPressure(preset.targetKpa, state.unit))} (±0.5 PSI hysteresis)</span>
          </article>
          <article class="kpi-card">
            <span class="kpi-label">Controller State · 定压状态机</span>
            <div class="kpi-state-wrap"><span id="hero-fsm-state" class="state-chip state-${currentState.toLowerCase()}">${escapeHtml(
      currentState
    )}</span></div>
            <span class="kpi-meta">Elapsed: <strong id="hero-elapsed-val">${(sess?.durationSec ?? 0).toFixed(1)} s</strong> · Max 600s</span>
          </article>
          <article class="kpi-card">
            <span class="kpi-label">3S Li-ion Pack · 电池与欠压保护</span>
            <div class="kpi-hero"><span id="hero-battery-val">${currentBat.toFixed(2)} V</span></div>
            <span class="kpi-meta">${
              currentBat < UVLO_WARN_V ? "Warning: Low Pack (<9.9V)" : "Healthy 3S1P · Cutoff 9.6V / HW 9.3V"
            }</span>
          </article>
          <article class="kpi-card">
            <span class="kpi-label">Sensor Calibration · 传感器校准</span>
            <div class="kpi-hero">${state.calibration.spanScale.toFixed(4)}×</div>
            <span class="kpi-meta">Zero offset: ${state.calibration.zeroOffsetKpa.toFixed(2)} kPa (${formatPressure(
      state.calibration.zeroOffsetKpa,
      state.unit
    )})</span>
          </article>
        </section>

        <main class="main-grid">
          <section class="panel" aria-labelledby="presets-heading">
            <div class="panel-head">
              <div>
                <h2 id="presets-heading">车辆与单车胎压预设 · Multi-Vehicle Presets</h2>
                <p class="panel-sub">5 组原厂一键预设 + 家庭车辆/单车自定义档案</p>
              </div>
              <span class="pill">${state.presets.length} Profiles</span>
            </div>

            <div class="preset-grid" id="preset-list">
              ${state.presets
                .map(
                  (p) => `
                <div class="preset-card ${p.id === preset.id ? "selected" : ""}" data-action="select-preset" data-id="${escapeHtml(
                    p.id
                  )}" tabindex="0" role="button" aria-pressed="${p.id === preset.id}">
                  <div class="preset-top">
                    <strong>${escapeHtml(p.name)} <span class="muted">${p.nameZh !== p.name ? escapeHtml(p.nameZh) : ""}</span></strong>
                    ${p.isFactory ? `<span class="tag">Factory</span>` : `<button type="button" class="btn-del" data-action="delete-preset" data-id="${escapeHtml(p.id)}" aria-label="Delete ${escapeHtml(p.name)}">×</button>`}
                  </div>
                  <div class="preset-val">${escapeHtml(formatPressure(p.targetKpa, state.unit))}</div>
                  ${
                    p.rearTargetKpa
                      ? `<div class="preset-sub">Rear axle: ${escapeHtml(formatPressure(p.rearTargetKpa, state.unit))}</div>`
                      : `<div class="preset-sub">Range: ${escapeHtml(formatPressure(p.minKpa, state.unit))} – ${escapeHtml(
                          formatPressure(p.maxKpa, state.unit)
                        )}</div>`
                  }
                </div>`
                )
                .join("")}
            </div>

            <form class="add-preset-form" id="add-preset-form">
              <h3>新增家庭车辆 / 单车档案 · Add Vehicle Profile</h3>
              <div class="form-row">
                <label>
                  <span>Profile Name / 车型名称</span>
                  <input id="new-preset-name" name="name" type="text" placeholder="e.g. Model Y Performance" required maxlength="30"/>
                </label>
                <label>
                  <span>Front Target (${escapeHtml(state.unit)})</span>
                  <input id="new-preset-target" name="target" type="number" step="0.1" value="${formatPressureValue(
                    toKpa(42.0, "PSI"),
                    state.unit
                  )}" required/>
                </label>
                <label>
                  <span>Rear Target (Optional)</span>
                  <input id="new-preset-rear" name="rear" type="number" step="0.1" placeholder="Optional"/>
                </label>
              </div>
              <button type="submit" class="btn-primary">Save Vehicle Preset · 保存车型预设</button>
            </form>
          </section>

          <section class="panel panel-wide" aria-labelledby="sim-heading">
            <div class="panel-head">
              <div>
                <h2 id="sim-heading">离线充气升压模拟与历史曲线 · Inflation Curve & Auto-Shutoff</h2>
                <p class="panel-sub">实时运行与 ESP32-C3 固件同源的 7 点中值 + EMA 脉动滤波与定压自动停机状态机</p>
              </div>
              <div class="chart-toolbar">
                <label class="checkbox-inline">
                  <input type="checkbox" id="toggle-raw-trace" ${state.showRawTrace ? "checked" : ""}/>
                  <span>Raw Pulsation</span>
                </label>
                <div class="segmented segmented-sm">
                  <button type="button" class="seg-btn ${state.chartView === "chart" ? "active" : ""}" data-action="chart-view" data-view="chart">Chart</button>
                  <button type="button" class="seg-btn ${state.chartView === "table" ? "active" : ""}" data-action="chart-view" data-view="table">Table</button>
                </div>
              </div>
            </div>

            <div class="sim-controls">
              <label>
                <span>Start Pressure (PSI)</span>
                <input id="sim-start-psi" type="number" min="0" max="120" step="0.5" value="${state.simStartPsi}"/>
              </label>
              <label>
                <span>3S Pack Voltage (V)</span>
                <input id="sim-battery-v" type="number" min="8.8" max="12.6" step="0.1" value="${state.simBatteryV}"/>
              </label>
              <label>
                <span>Motor Ripple (PSI)</span>
                <input id="sim-pulsation-psi" type="number" min="0" max="6" step="0.2" value="${state.simPulsationPsi}"/>
              </label>
              <div class="sim-actions">
                <button type="button" class="btn-primary" id="btn-start-sim" data-action="start-sim">${
                  state.simRunning ? "Running..." : "Start Auto-Shutoff Demo · 启动充气模拟"
                }</button>
                <button type="button" class="btn-secondary" id="btn-sim-uvlo" data-action="sim-uvlo">Test 3S UVLO (9.6V)</button>
                <button type="button" class="btn-secondary" id="btn-sim-timeout" data-action="sim-timeout">Test 10-Min Timeout</button>
              </div>
            </div>

            <div id="inflation-chart-host" class="chart-host"></div>

            <div class="history-section">
              <div class="history-head">
                <h3>历史充气记录 · Inflation History (${state.history.length})</h3>
                <button type="button" class="btn-ghost btn-sm" id="btn-export-csv" data-action="export-csv">Export Selected CSV</button>
              </div>
              <div class="history-list" id="history-list">
                ${state.history
                  .map(
                    (h) => `
                  <button type="button" class="history-row ${h.id === sess?.id ? "active" : ""}" data-action="select-history" data-id="${escapeHtml(
                      h.id
                    )}">
                    <span class="hist-name">${escapeHtml(h.presetName)}</span>
                    <span class="num">${escapeHtml(formatPressure(h.startKpa, state.unit))} → ${escapeHtml(
                      formatPressure(h.finalKpa, state.unit)
                    )}</span>
                    <span class="num">${h.durationSec.toFixed(1)}s</span>
                    <span class="state-chip state-${h.outcome.toLowerCase()}">${escapeHtml(h.outcome)}</span>
                  </button>`
                  )
                  .join("")}
              </div>
            </div>
          </section>

          <section class="panel" aria-labelledby="cal-heading">
            <div class="panel-head">
              <div>
                <h2 id="cal-heading">零点与两点气压校准 · 2-Point Precision Calibration</h2>
                <p class="panel-sub">配合 XGZP6847A 泄压校准通道消除零点漂移与满量程增益误差</p>
              </div>
              <button type="button" class="btn-ghost btn-sm" id="btn-reset-cal" data-action="reset-cal">Reset Factory</button>
            </div>

            <div class="cal-grid">
              <div class="cal-box">
                <h3>Step 1 · Atmospheric Zero Tare (大气零点归零)</h3>
                <p class="muted-sm">打开泄压通道至大气压，输入传感器原始漂移读数：</p>
                <div class="cal-inline">
                  <label>
                    <span>Raw Zero Reading (PSI)</span>
                    <input id="cal-zero-psi" type="number" step="0.05" value="${state.zeroRawInputPsi}"/>
                  </label>
                  <button type="button" class="btn-secondary" id="btn-apply-zero" data-action="apply-zero">Apply Zero Tare</button>
                </div>
              </div>

              <div class="cal-box">
                <h3>Step 2 · Certified Gauge Span (两点量程校准)</h3>
                <p class="muted-sm">连接标准机械/数字胎压表，输入参考真值与未校准原始值：</p>
                <div class="form-row">
                  <label>
                    <span>Certified True (PSI)</span>
                    <input id="cal-ref-true-psi" type="number" step="0.1" value="${state.refTrueInputPsi}"/>
                  </label>
                  <label>
                    <span>Raw Sensor (PSI)</span>
                    <input id="cal-ref-raw-psi" type="number" step="0.1" value="${state.refRawInputPsi}"/>
                  </label>
                </div>
                <button type="button" class="btn-primary" id="btn-apply-twopoint" data-action="apply-twopoint">Compute & Apply 2-Point Calibration</button>
              </div>
            </div>

            <div class="cal-metrics" id="cal-metrics">
              <div><span>Zero Offset</span><strong class="num">${state.calibration.zeroOffsetKpa.toFixed(3)} kPa</strong></div>
              <div><span>Span Scale</span><strong class="num">${state.calibration.spanScale.toFixed(5)}×</strong></div>
              <div><span>Raw Error @ Ref</span><strong class="num">${errBefore.toFixed(2)}%</strong></div>
              <div><span>Calibrated Error</span><strong class="num good-ink">${errAfter.toFixed(2)}%</strong></div>
            </div>
          </section>

          <section class="panel" aria-labelledby="sync-heading">
            <div class="panel-head">
              <div>
                <h2 id="sync-heading">固件同步协议载荷 · ESP32-C3 BLE / Web Serial Sync</h2>
                <p class="panel-sub">与 firmware/airgauge-fw JSON 协议 1:1 对应，可直接导出配置</p>
              </div>
              <button type="button" class="btn-ghost btn-sm" id="btn-export-json" data-action="export-json">Download JSON</button>
            </div>
            <pre class="code-preview" id="sync-json-preview">${escapeHtml(firmwareSyncJson)}</pre>
          </section>
        </main>
      </div>
    `;

    updateLiveTelemetryDom();
    bindEvents();
  }

  function bindEvents(): void {
    root.querySelectorAll<HTMLButtonElement>("[data-action='unit']").forEach((btn) => {
      btn.addEventListener("click", () => {
        const u = btn.dataset.unit as PressureUnit;
        if (ALL_UNITS.includes(u)) {
          state.unit = u;
          render();
        }
      });
    });

    root.querySelector("[data-action='toggle-theme']")?.addEventListener("click", () => {
      state.theme = state.theme === "light" ? "dark" : "light";
      document.documentElement.dataset.theme = state.theme;
      saveJson(STORAGE_KEYS.theme, state.theme);
      render();
    });

    root.querySelectorAll<HTMLElement>("[data-action='select-preset']").forEach((card) => {
      const activate = () => {
        state.activePresetId = card.dataset.id || state.activePresetId;
        const p = activePreset();
        state.simStartPsi = Math.max(0, Math.round(fromKpa(p.targetKpa, "PSI") * 0.72 * 2) / 2);
        render();
      };
      card.addEventListener("click", (ev) => {
        if ((ev.target as HTMLElement).closest("[data-action='delete-preset']")) return;
        activate();
      });
      card.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          activate();
        }
      });
    });

    root.querySelectorAll<HTMLButtonElement>("[data-action='delete-preset']").forEach((btn) => {
      btn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const id = btn.dataset.id;
        state.presets = state.presets.filter((p) => p.id !== id || p.isFactory);
        if (state.activePresetId === id) {
          state.activePresetId = state.presets[0].id;
        }
        saveJson(STORAGE_KEYS.presets, state.presets);
        render();
      });
    });

    const addForm = root.querySelector<HTMLFormElement>("#add-preset-form");
    addForm?.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const nameEl = root.querySelector<HTMLInputElement>("#new-preset-name");
      const targetEl = root.querySelector<HTMLInputElement>("#new-preset-target");
      const rearEl = root.querySelector<HTMLInputElement>("#new-preset-rear");
      if (!nameEl || !targetEl) return;
      try {
        const created = createCustomPreset({
          name: nameEl.value,
          targetValue: Number(targetEl.value),
          rearTargetValue: rearEl && rearEl.value ? Number(rearEl.value) : undefined,
          unit: state.unit,
        });
        state.presets = [...state.presets, created];
        state.activePresetId = created.id;
        saveJson(STORAGE_KEYS.presets, state.presets);
        state.statusBanner = {
          kind: "good",
          text: `Saved vehicle profile "${created.name}" (${formatPressure(created.targetKpa, state.unit)})`,
        };
        render();
      } catch (err) {
        state.statusBanner = { kind: "critical", text: String((err as Error).message) };
        render();
      }
    });

    root.querySelectorAll<HTMLButtonElement>("[data-action='chart-view']").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.chartView = btn.dataset.view === "table" ? "table" : "chart";
        render();
      });
    });

    root.querySelector<HTMLInputElement>("#toggle-raw-trace")?.addEventListener("change", (ev) => {
      state.showRawTrace = (ev.target as HTMLInputElement).checked;
      updateLiveTelemetryDom();
    });

    root.querySelector<HTMLInputElement>("#sim-start-psi")?.addEventListener("change", (ev) => {
      state.simStartPsi = Number((ev.target as HTMLInputElement).value);
    });
    root.querySelector<HTMLInputElement>("#sim-battery-v")?.addEventListener("change", (ev) => {
      state.simBatteryV = Number((ev.target as HTMLInputElement).value);
    });
    root.querySelector<HTMLInputElement>("#sim-pulsation-psi")?.addEventListener("change", (ev) => {
      state.simPulsationPsi = Number((ev.target as HTMLInputElement).value);
    });

    root.querySelector("[data-action='start-sim']")?.addEventListener("click", () => startSimulation());
    root.querySelector("[data-action='sim-uvlo']")?.addEventListener("click", () => startSimulation({ forceLowBattery: true }));
    root.querySelector("[data-action='sim-timeout']")?.addEventListener("click", () => startSimulation({ simulateTimeout: true }));

    root.querySelectorAll<HTMLButtonElement>("[data-action='select-history']").forEach((btn) => {
      btn.addEventListener("click", () => {
        stopSimTimer();
        state.simInstance = null;
        state.selectedSessionId = btn.dataset.id || null;
        render();
      });
    });

    root.querySelector("[data-action='apply-zero']")?.addEventListener("click", () => {
      const zeroEl = root.querySelector<HTMLInputElement>("#cal-zero-psi");
      const rawPsi = Number(zeroEl?.value ?? 0);
      state.zeroRawInputPsi = rawPsi;
      try {
        state.calibration = calibrateZeroPoint(state.calibration, toKpa(rawPsi, "PSI"));
        saveJson(STORAGE_KEYS.calibration, state.calibration);
        state.statusBanner = {
          kind: "good",
          text: `Atmospheric zero tare saved: offset = ${state.calibration.zeroOffsetKpa.toFixed(2)} kPa`,
        };
      } catch (err) {
        state.statusBanner = { kind: "critical", text: String((err as Error).message) };
      }
      render();
    });

    root.querySelector("[data-action='apply-twopoint']")?.addEventListener("click", () => {
      const zeroEl = root.querySelector<HTMLInputElement>("#cal-zero-psi");
      const trueEl = root.querySelector<HTMLInputElement>("#cal-ref-true-psi");
      const rawEl = root.querySelector<HTMLInputElement>("#cal-ref-raw-psi");
      state.zeroRawInputPsi = Number(zeroEl?.value ?? 0);
      state.refTrueInputPsi = Number(trueEl?.value ?? 50);
      state.refRawInputPsi = Number(rawEl?.value ?? 50);
      try {
        state.calibration = calibrateTwoPoint(
          toKpa(state.zeroRawInputPsi, "PSI"),
          toKpa(state.refRawInputPsi, "PSI"),
          toKpa(state.refTrueInputPsi, "PSI")
        );
        saveJson(STORAGE_KEYS.calibration, state.calibration);
        state.statusBanner = {
          kind: "good",
          text: `2-point calibration applied: zero=${state.calibration.zeroOffsetKpa.toFixed(2)} kPa, span=${state.calibration.spanScale.toFixed(5)}×`,
        };
      } catch (err) {
        state.statusBanner = { kind: "critical", text: String((err as Error).message) };
      }
      render();
    });

    root.querySelector("[data-action='reset-cal']")?.addEventListener("click", () => {
      state.calibration = { ...FACTORY_CALIBRATION };
      saveJson(STORAGE_KEYS.calibration, state.calibration);
      state.statusBanner = { kind: "warning", text: "Reset to factory calibration (zero=0.0 kPa, span=1.00000×)" };
      render();
    });

    root.querySelector("[data-action='export-csv']")?.addEventListener("click", () => {
      const sess = activeSession();
      if (!sess) return;
      const lines = ["time_s,filtered_kpa,raw_kpa,target_kpa,battery_v,pump_on,state"];
      for (const p of sess.points) {
        lines.push(`${p.timeSec},${p.filteredKpa},${p.rawKpa},${p.targetKpa},${p.batteryV},${p.pumpOn},${p.state}`);
      }
      triggerDownload(`airgauge-run-${sess.id}.csv`, lines.join("\n"), "text/csv");
    });

    root.querySelector("[data-action='export-json']")?.addEventListener("click", () => {
      const pre = root.querySelector("#sync-json-preview")?.textContent ?? "{}";
      triggerDownload("airgauge-presets-calibration.json", pre, "application/json");
    });
  }

  function triggerDownload(filename: string, content: string, mime: string): void {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  render();
}
