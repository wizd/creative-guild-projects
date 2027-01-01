import './styles.css';
import {
  CHANNEL_COLORS,
  CHEMISTRY_SPECS,
  OfflineBatterySimulator,
  computeFanPwmPercent,
} from './batteryEngine';
import {
  attachChartHover,
  renderDataTable,
  renderDischargeChartSvg,
  renderHorizontalBarChart,
} from './charts';
import { buildCurvesCsv, buildSessionJson, triggerFileDownload } from './exporters';
import { I18N, type Lang } from './i18n';
import { CellCheckSerialClient, isWebSerialSupported } from './serialClient';
import type { ChannelTelemetry, TelemetryFrame, XAxisMetric } from './types';

interface AppState {
  mode: 'demo' | 'serial';
  serialConnected: boolean;
  running: boolean;
  speed: 1 | 10 | 60;
  xMetric: XAxisMetric;
  viewMode: 'chart' | 'table';
  lang: Lang;
  theme: 'dark' | 'light';
  labelsOpen: boolean;
  fanPct: number;
}

const simulator = new OfflineBatterySimulator();
const serialClient = new CellCheckSerialClient();

// Pre-seed initial realistic mid-discharge state so user sees live curves immediately on open
simulator.startAll();
for (let i = 0; i < 24; i++) {
  simulator.advance(180);
}

const state: AppState = {
  mode: 'demo',
  serialConnected: false,
  running: true,
  speed: 60,
  xMetric: 'mah',
  viewMode: 'chart',
  lang: 'zh',
  theme: 'dark',
  labelsOpen: false,
  fanPct: simulator.getFanPercent(),
};

let serialChannels: ChannelTelemetry[] = simulator.getChannels().map((c) => ({ ...c, curve: [...c.curve] }));

function activeChannels(): ChannelTelemetry[] {
  return state.mode === 'serial' ? serialChannels : simulator.getChannels();
}

function applySerialFrame(frame: TelemetryFrame): void {
  state.fanPct = frame.fan_pct;
  for (const ch of frame.channels) {
    const idx = ch.ch - 1;
    if (idx < 0 || idx > 3) continue;
    const slot = serialChannels[idx];
    const v = ch.v_mv / 1000;
    const i = ch.i_ma / 1000;
    slot.state = ch.state;
    slot.chem = ch.chem;
    slot.voltageV = Number(v.toFixed(3));
    slot.currentA = Number(i.toFixed(2));
    if (ch.target_ma) slot.targetCurrentA = Number((ch.target_ma / 1000).toFixed(2));
    slot.irMohm = ch.ir_mohm;
    slot.capacityMah = ch.mah;
    slot.energyWh = ch.wh;
    slot.tempC = ch.temp_c;
    slot.grade = ch.grade;
    slot.elapsedSec = Math.round((ch.elapsed_ms ?? frame.ts_ms) / 1000);
    slot.curve.push({
      tMin: Number((slot.elapsedSec / 60).toFixed(2)),
      voltageV: slot.voltageV,
      currentA: slot.currentA,
      capacityMah: slot.capacityMah,
      energyWh: slot.energyWh,
      tempC: slot.tempC,
    });
    if (slot.curve.length > 300) slot.curve.shift();
  }
  render();
}

function gradeBadgeText(grade: ChannelTelemetry['grade'], lang: Lang): string {
  const t = I18N[lang];
  switch (grade) {
    case 'A': return `✓ ${t.gradeA}`;
    case 'B': return `● ${t.gradeB}`;
    case 'C': return `▲ ${t.gradeC}`;
    case 'SCRAP': return `✕ ${t.gradeSCRAP}`;
    default: return `◌ ${t.gradePENDING}`;
  }
}

function stateLabel(st: ChannelTelemetry['state'], lang: Lang): string {
  const t = I18N[lang];
  const key = `state${st}` as keyof typeof t;
  return (t[key] as string) ?? st;
}

function render(): void {
  const root = document.getElementById('app');
  if (!root) return;
  document.documentElement.setAttribute('data-theme', state.theme);
  document.documentElement.lang = state.lang === 'zh' ? 'zh-CN' : 'en';

  const t = I18N[state.lang];
  const channels = activeChannels();
  const maxTemp = Math.max(...channels.map((c) => c.tempC), 25.0);
  const fanPct = state.mode === 'demo' ? computeFanPwmPercent(maxTemp) : state.fanPct;
  const totalPowerW = channels.reduce((acc, c) => acc + c.voltageV * c.currentA, 0);
  const doneCount = channels.filter((c) => c.state === 'DONE').length;

  const today = new Date().toISOString().slice(0, 10);

  root.innerHTML = `
    <div class="shell">
      <header class="topbar">
        <div class="brand">
          <div class="brand-mark">CC4</div>
          <div>
            <h1>CellCheck Pro</h1>
            <p>${t.brandSub}</p>
          </div>
        </div>

        <div class="toolbar-group">
          <div class="segmented" role="group" aria-label="Source Mode">
            <button data-action="mode-demo" class="${state.mode === 'demo' ? 'active' : ''}">${t.modeDemo}</button>
            <button data-action="mode-serial" class="${state.mode === 'serial' ? 'active' : ''}">${t.modeSerial}</button>
          </div>

          ${
            state.mode === 'serial'
              ? `<button class="btn btn-primary" data-action="toggle-serial">
                   ${state.serialConnected ? t.disconnectSerial : t.connectSerial}
                 </button>`
              : `<div class="segmented" role="group" aria-label="${t.speed}">
                   ${([1, 10, 60] as const)
                     .map(
                       (sp) =>
                         `<button data-action="speed" data-speed="${sp}" class="${state.speed === sp ? 'active' : ''}">${sp}×</button>`,
                     )
                     .join('')}
                 </div>
                 <button class="btn btn-primary" data-action="toggle-run">
                   ${state.running ? t.pauseAll : t.resumeAll}
                 </button>
                 <button class="btn btn-success" data-action="instant-complete">${t.instantComplete}</button>
                 <button class="btn" data-action="reset-all">${t.resetAll}</button>`
          }

          <button class="btn" data-action="open-labels">${t.printLabels}</button>
          <button class="btn" data-action="export-csv">${t.exportCsv}</button>
          <button class="btn" data-action="export-json">${t.exportJson}</button>
          <button class="btn btn-sm" data-action="toggle-lang">${state.lang === 'zh' ? 'EN' : '中文'}</button>
          <button class="btn btn-sm" data-action="toggle-theme">${state.theme === 'dark' ? '☀' : '☾'}</button>
        </div>
      </header>

      ${
        state.mode === 'serial' && !isWebSerialSupported()
          ? `<div class="banner-note"><span>${t.serialUnsupported}</span></div>`
          : ''
      }

      <section class="kpi-strip" aria-label="System KPIs">
        <div class="kpi-tile">
          <div class="kpi-label">${t.activePower}</div>
          <div class="kpi-value tabular">${totalPowerW.toFixed(2)} W</div>
        </div>
        <div class="kpi-tile">
          <div class="kpi-label">${t.maxTemp}</div>
          <div class="kpi-value tabular">${maxTemp.toFixed(1)} °C</div>
        </div>
        <div class="kpi-tile">
          <div class="kpi-label">${t.fanSpeed}</div>
          <div class="kpi-value tabular">${fanPct}%</div>
        </div>
        <div class="kpi-tile">
          <div class="kpi-label">${t.completedCount}</div>
          <div class="kpi-value tabular">${doneCount} / 4</div>
        </div>
      </section>

      <section class="slots-grid" aria-label="4 Battery Channels">
        ${channels
          .map((c) => {
            const chemSpec = CHEMISTRY_SPECS[c.chem];
            const chemLabel = state.lang === 'zh' ? chemSpec.labelZh : chemSpec.labelEn;
            const retention = Math.min(120, (c.capacityMah / Math.max(1, c.nominalMah)) * 100);
            return `
              <article class="slot-card" style="--slot-color:${c.color}" data-slot="${c.ch}">
                <div class="slot-head">
                  <div>
                    <div class="slot-title">
                      <span class="legend-dot" style="background:${c.color}"></span>
                      <span>${c.label}</span>
                    </div>
                    <div class="slot-spec">${c.cellFormFactor} · ${chemLabel}</div>
                  </div>
                  <span class="grade-pill grade-${c.grade.toLowerCase()}">${gradeBadgeText(c.grade, state.lang)}</span>
                </div>

                <div class="slot-hero">
                  <div class="slot-voltage tabular">${c.voltageV.toFixed(3)} V</div>
                  <div class="slot-state">${stateLabel(c.state, state.lang)}</div>
                </div>

                <div class="metrics-grid">
                  <div class="metric-box">
                    <div class="metric-k">${t.capacity}</div>
                    <div class="metric-v tabular">${c.capacityMah.toFixed(0)} mAh <small>(${retention.toFixed(0)}%)</small></div>
                  </div>
                  <div class="metric-box">
                    <div class="metric-k">${t.dcIr}</div>
                    <div class="metric-v tabular">${c.irMohm.toFixed(1)} mΩ</div>
                  </div>
                  <div class="metric-box">
                    <div class="metric-k">${t.energy}</div>
                    <div class="metric-v tabular">${c.energyWh.toFixed(2)} Wh</div>
                  </div>
                  <div class="metric-box">
                    <div class="metric-k">${t.temp}</div>
                    <div class="metric-v tabular">${c.tempC.toFixed(1)} °C</div>
                  </div>
                </div>

                <div class="slot-controls">
                  <label class="slider-row">
                    <span>${t.current}</span>
                    <input type="range" min="0.1" max="1.0" step="0.05" value="${c.targetCurrentA.toFixed(2)}"
                           data-ch-slider="${c.ch}" aria-label="CH${c.ch} discharge current" />
                    <strong class="tabular">${c.targetCurrentA.toFixed(2)} A</strong>
                  </label>
                  <div class="slot-actions">
                    <button class="btn btn-sm" data-ch-action="start" data-ch="${c.ch}">${t.start}</button>
                    <button class="btn btn-sm" data-ch-action="stop" data-ch="${c.ch}">${t.stop}</button>
                    <button class="btn btn-sm" data-ch-action="ir" data-ch="${c.ch}">${t.irScan}</button>
                  </div>
                </div>
              </article>`;
          })
          .join('')}
      </section>

      <section class="panel">
        <div class="panel-header">
          <div class="panel-title">
            <h2>${t.curveTitle}</h2>
            <p>${t.curveSub}</p>
          </div>
          <div class="toolbar-group">
            <div class="segmented" role="group" aria-label="X-Axis Metric">
              <button data-action="x-metric" data-metric="mah" class="${state.xMetric === 'mah' ? 'active' : ''}">${t.xMah}</button>
              <button data-action="x-metric" data-metric="wh" class="${state.xMetric === 'wh' ? 'active' : ''}">${t.xWh}</button>
              <button data-action="x-metric" data-metric="min" class="${state.xMetric === 'min' ? 'active' : ''}">${t.xMin}</button>
            </div>
            <div class="segmented" role="group" aria-label="View Mode">
              <button data-action="view-mode" data-view="chart" class="${state.viewMode === 'chart' ? 'active' : ''}">${t.viewChart}</button>
              <button data-action="view-mode" data-view="table" class="${state.viewMode === 'table' ? 'active' : ''}">${t.viewTable}</button>
            </div>
          </div>
        </div>

        <div class="legend-bar">
          ${channels
            .map(
              (c) => `<button class="legend-toggle ${c.visible ? '' : 'off'}" data-toggle-ch="${c.ch}">
                <span class="legend-dot" style="background:${CHANNEL_COLORS[c.ch]}"></span>
                <span>CH${c.ch} · ${c.cellFormFactor}</span>
              </button>`,
            )
            .join('')}
        </div>

        ${
          state.viewMode === 'chart'
            ? `<div class="chart-canvas-wrap" id="discharge-chart-host">
                 ${renderDischargeChartSvg(channels, state.xMetric, state.lang)}
                 <div class="chart-tooltip"></div>
               </div>`
            : renderDataTable(channels, state.lang)
        }
      </section>

      <section class="compare-grid">
        <div class="panel">
          <div class="panel-header">
            <div class="panel-title">
              <h2>${t.irTitle}</h2>
              <p>${t.irSub}</p>
            </div>
          </div>
          ${renderHorizontalBarChart(channels, 'ir')}
        </div>

        <div class="panel">
          <div class="panel-header">
            <div class="panel-title">
              <h2>${t.capTitle}</h2>
              <p>${t.capSub}</p>
            </div>
          </div>
          ${renderHorizontalBarChart(channels, 'retention')}
        </div>
      </section>
    </div>

    <div class="modal-backdrop ${state.labelsOpen ? 'open' : ''}" id="labels-modal" role="dialog" aria-modal="true" aria-label="${t.labelsModalTitle}">
      <div class="modal-card">
        <div class="panel-header">
          <div class="panel-title">
            <h2>${t.labelsModalTitle}</h2>
            <p>${t.labelsModalSub}</p>
          </div>
          <div class="toolbar-group">
            <button class="btn btn-primary" data-action="print-now">${t.printNow}</button>
            <button class="btn" data-action="close-labels">${t.close}</button>
          </div>
        </div>
        <div class="labels-sheet">
          ${channels
            .map((c) => {
              const ret = Math.round((c.capacityMah / Math.max(1, c.nominalMah)) * 100);
              return `<div class="battery-label" data-label-ch="${c.ch}">
                <div class="bl-top">
                  <span class="bl-id">CELLCHECK #${c.ch} · ${c.cellFormFactor}</span>
                  <span class="bl-grade">GRADE ${c.grade}</span>
                </div>
                <div class="bl-stats">
                  <div><strong>CAP:</strong> ${c.capacityMah.toFixed(0)} mAh (${ret}%)</div>
                  <div><strong>DC-IR:</strong> ${c.irMohm.toFixed(1)} mΩ</div>
                  <div><strong>ENERGY:</strong> ${c.energyWh.toFixed(2)} Wh</div>
                  <div><strong>CUTOFF:</strong> ${c.cutoffV.toFixed(2)} V</div>
                </div>
                <div class="bl-foot">
                  <span>CHEM: ${c.chem}</span>
                  <span>TESTED: ${today}</span>
                </div>
              </div>`;
            })
            .join('')}
        </div>
      </div>
    </div>
  `;

  if (state.viewMode === 'chart') {
    const host = document.getElementById('discharge-chart-host');
    if (host) attachChartHover(host, channels, state.xMetric);
  }
  bindEvents();
}

function bindEvents(): void {
  const root = document.getElementById('app');
  if (!root) return;

  root.querySelectorAll<HTMLButtonElement>('[data-action]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const action = btn.dataset.action;
      if (action === 'mode-demo') {
        state.mode = 'demo';
      } else if (action === 'mode-serial') {
        state.mode = 'serial';
      } else if (action === 'toggle-serial') {
        if (state.serialConnected) {
          await serialClient.disconnect();
          state.serialConnected = false;
        } else {
          try {
            await serialClient.connect(applySerialFrame, () => {
              state.serialConnected = false;
              render();
            });
            state.serialConnected = true;
          } catch {
            state.serialConnected = false;
          }
        }
      } else if (action === 'speed') {
        state.speed = Number(btn.dataset.speed) as 1 | 10 | 60;
      } else if (action === 'toggle-run') {
        state.running = !state.running;
      } else if (action === 'instant-complete') {
        simulator.runToCompletion();
        state.running = false;
      } else if (action === 'reset-all') {
        simulator.reset();
        simulator.startAll();
        state.running = true;
      } else if (action === 'x-metric') {
        state.xMetric = (btn.dataset.metric as XAxisMetric) ?? 'mah';
      } else if (action === 'view-mode') {
        state.viewMode = (btn.dataset.view as 'chart' | 'table') ?? 'chart';
      } else if (action === 'toggle-lang') {
        state.lang = state.lang === 'zh' ? 'en' : 'zh';
      } else if (action === 'toggle-theme') {
        state.theme = state.theme === 'dark' ? 'light' : 'dark';
      } else if (action === 'open-labels') {
        state.labelsOpen = true;
      } else if (action === 'close-labels') {
        state.labelsOpen = false;
      } else if (action === 'print-now') {
        window.print();
      } else if (action === 'export-csv') {
        triggerFileDownload('cellcheck-pro-curves.csv', buildCurvesCsv(activeChannels()), 'text/csv;charset=utf-8');
        return;
      } else if (action === 'export-json') {
        triggerFileDownload(
          'cellcheck-pro-session.json',
          buildSessionJson(activeChannels(), state.mode),
          'application/json;charset=utf-8',
        );
        return;
      }
      render();
    });
  });

  root.querySelectorAll<HTMLButtonElement>('[data-toggle-ch]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const ch = Number(btn.dataset.toggleCh) - 1;
      const list = activeChannels();
      if (list[ch]) {
        list[ch].visible = !list[ch].visible;
        render();
      }
    });
  });

  root.querySelectorAll<HTMLInputElement>('[data-ch-slider]').forEach((slider) => {
    slider.addEventListener('change', () => {
      const ch = Number(slider.dataset.chSlider) as 1 | 2 | 3 | 4;
      const val = Number(slider.value);
      if (state.mode === 'demo') {
        simulator.setChannelCurrent(ch, val);
      } else if (state.serialConnected) {
        void serialClient.sendCommand({ cmd: 'SET_CURRENT', ch, i_ma: Math.round(val * 1000) });
      }
      render();
    });
  });

  root.querySelectorAll<HTMLButtonElement>('[data-ch-action]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const ch = Number(btn.dataset.ch) as 1 | 2 | 3 | 4;
      const act = btn.dataset.chAction;
      if (state.mode === 'demo') {
        if (act === 'start') {
          simulator.startChannel(ch);
          state.running = true;
        } else if (act === 'stop') {
          simulator.stopChannel(ch);
        } else if (act === 'ir') {
          simulator.scanIrChannel(ch);
        }
      } else if (state.serialConnected) {
        const cmd = act === 'start' ? 'START' : act === 'stop' ? 'STOP' : 'IR_SCAN';
        void serialClient.sendCommand({ cmd, ch });
      }
      render();
    });
  });
}

// Live demo tick loop (800ms real interval -> speed * 2 simulated seconds)
window.setInterval(() => {
  if (state.mode === 'demo' && state.running) {
    const active = simulator.advance(state.speed * 2);
    if (!active) {
      state.running = false;
    }
    render();
  }
}, 800);

render();
