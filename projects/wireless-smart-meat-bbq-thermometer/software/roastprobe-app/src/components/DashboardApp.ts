import { KitchenAlertAudio } from '../core/audioAlert';
import { RoastProbeBleClient, type BleConnectionStatus } from '../core/bleClient';
import {
  formatDelta,
  formatEta,
  formatTemp,
  getPresetByKey,
  USDA_PRESETS,
  type PresetKey,
} from '../core/presets';
import { SteakCookSimulator } from '../core/simulator';
import type { CookState, TelemetryPoint } from '../core/thermalModel';
import { renderTempChart } from './TempChart';

function stateDescriptor(pt: TelemetryPoint, unit: 'C' | 'F'): {
  level: 'cooking' | 'carryover' | 'target' | 'fault';
  dotColor: string;
  title: string;
  desc: string;
} {
  if (pt.state === 'FAULT') {
    return {
      level: 'fault',
      dotColor: 'var(--status-critical)',
      title: `探针断线/故障告警 · Probe A ${pt.probeAFault}`,
      desc: '请检查顶部橙色 2.5mm 探针 A 插头是否完全插紧或线缆断路；故障解除前请勿依赖读数判断熟度。',
    };
  }
  if (pt.state === 'TARGET_REACHED') {
    return {
      level: 'target',
      dotColor: 'var(--status-good)',
      title: `目标熟度已达成 · Target Reached (${formatTemp(pt.targetTempC, unit)})`,
      desc: pt.resting
        ? '余温静置回升到位！肉汁已稳定回流，可切开享用。'
        : '肉芯已达最终目标温度，请立即离火静置以免过熟！',
    };
  }
  if (pt.state === 'CARRYOVER_ALERT') {
    return {
      level: 'carryover',
      dotColor: 'var(--status-warning)',
      title: `余温回升提前告警 · Pull From Heat Now! (${formatTemp(pt.carryoverPullTempC, unit)})`,
      desc: `肉芯距最终目标仅差 ${formatDelta(pt.targetTempC - pt.carryoverPullTempC, unit)}，请立即出炉静置 3–5 分钟让余温精准回升至 ${formatTemp(pt.targetTempC, unit)}！`,
    };
  }
  if (pt.stallDetected) {
    return {
      level: 'cooking',
      dotColor: 'var(--status-serious)',
      title: '检测到 BBQ 蒸发停滞平台期（Stall Detected）',
      desc: '肉表水分蒸发吸热导致升温变缓，属慢烤正常现象；可包裹铝箔/屠夫纸加速突破平台期。',
    };
  }
  const map: Record<CookState, string> = {
    IDLE: '待机就绪 · Ready',
    PREHEATING: '预热中 · Preheating',
    COOKING: '双探针实时测温中 · Active Roasting',
    CARRYOVER_ALERT: '余温回升告警',
    TARGET_REACHED: '目标熟度达成',
    FAULT: '探针故障',
  };
  return {
    level: 'cooking',
    dotColor: 'var(--series-target)',
    title: map[pt.state],
    desc: pt.resting
      ? '已离火静置中（Resting）：炉温探针 B 回落室温，肉芯探针 A 利用余温继续小幅回升。'
      : `肉芯目标 ${formatTemp(pt.targetTempC, unit)}，将在 ${formatTemp(pt.carryoverPullTempC, unit)} 触发提前出炉提醒。`,
  };
}

export class RoastProbeDashboard {
  private root: HTMLElement;
  private sim = new SteakCookSimulator('steak_medium_rare');
  private ble = new RoastProbeBleClient();
  private audio = new KitchenAlertAudio();

  private running = true;
  private speed: 1 | 10 | 60 | 180 = 60;
  private unit: 'C' | 'F' = 'C';
  private theme: 'light' | 'dark' = 'light';
  private viewMode: 'chart' | 'table' = 'chart';
  private selectedIndex: number | null = null;
  private bleStatus: BleConnectionStatus = {
    supported: false,
    connected: false,
    deviceName: null,
    message: '60× 离线烤牛排模拟演示已启动',
  };
  private timerId: number | null = null;

  constructor(root: HTMLElement) {
    this.root = root;
    this.bleStatus.supported = this.ble.isSupported();
    document.documentElement.setAttribute('data-theme', this.theme);

    // Pre-seed 6 initial frames (~90s simulated preheat/early cook) so chart renders with immediate visual depth
    for (let i = 0; i < 6; i++) {
      this.sim.step(15);
    }

    this.mountShell();
    this.renderAll();
    this.startLoop();
  }

  private startLoop(): void {
    if (this.timerId !== null) window.clearInterval(this.timerId);
    this.timerId = window.setInterval(() => {
      if (!this.running || this.bleStatus.connected) return;
      // 250ms UI tick * speed => at 60x speed, each 0.25s advances 15s of real cooking!
      const dtSim = Math.max(1, 0.25 * this.speed);
      const pt = this.sim.step(dtSim);

      // Auto-trigger realistic rest phase slightly after carryover alert if desired? Keep manual button + natural progression!
      if (pt.buzzerActive) {
        const kind = pt.state === 'FAULT' ? 'fault' : pt.state === 'TARGET_REACHED' ? 'target' : 'carryover';
        this.audio.playAlertChime(kind);
      }
      this.renderDynamic();
    }, 250);
  }

  private exportCsv(): void {
    const rows = ['elapsed_sec,core_c,ambient_c,target_c,pull_c,slope_c_per_min,eta_sec,state,probe_a_fault,probe_b_fault'];
    for (const p of this.sim.getHistory()) {
      rows.push(
        [
          p.elapsedSec.toFixed(1),
          p.coreTempC.toFixed(2),
          p.ambientTempC.toFixed(2),
          p.targetTempC.toFixed(1),
          p.carryoverPullTempC.toFixed(1),
          p.slopeCPerMin.toFixed(2),
          p.etaSeconds,
          p.state,
          p.probeAFault,
          p.probeBFault,
        ].join(','),
      );
    }
    const blob = new Blob([rows.join('\n') + '\n'], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'roastprobe-cook-log.csv';
    a.click();
    URL.revokeObjectURL(url);
  }

  private mountShell(): void {
    this.root.innerHTML = `
      <div class="app-shell">
        <header class="topbar">
          <div class="brand">
            <div class="brand-mark" aria-hidden="true">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
                <circle cx="8" cy="7" r="3" fill="#eb6834"/>
                <circle cx="16" cy="7" r="3" fill="#1baf7a"/>
                <path d="M5 17C8 13 11 15 14 12C16 10 17.5 11 19 9" stroke="#fcfcfb" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </div>
            <div>
              <h1 class="brand-title">RoastProbe BLE · 智能双探针烤肉监控面板</h1>
              <p class="brand-sub">Wireless Dual-Probe Smart Meat & BBQ Thermometer Hub · Creative Guild #85 (MIT)</p>
            </div>
          </div>

          <div class="topbar-actions">
            <button class="btn btn-primary" data-action="ble-connect" data-testid="btn-ble">连接 BLE 底座</button>
            <button class="btn" data-action="toggle-mute" data-testid="btn-mute">🔊 告警音：开启</button>
            <button class="btn" data-action="toggle-unit" data-testid="btn-unit">单位：°C</button>
            <button class="btn" data-action="toggle-theme" data-testid="btn-theme">🌙 暗色模式</button>
            <button class="btn" data-action="export-csv" data-testid="btn-export">导出 CSV</button>
          </div>
        </header>

        <section class="alert-banner" data-testid="alert-banner" data-level="cooking" role="status" aria-live="polite">
          <div class="alert-left">
            <span class="status-dot" data-slot="alert-dot"></span>
            <div>
              <div class="alert-title" data-slot="alert-title"></div>
              <div class="alert-desc" data-slot="alert-desc"></div>
            </div>
          </div>
          <div class="control-group">
            <span class="strip-label" data-slot="ble-status"></span>
          </div>
        </section>

        <!-- Single top control row scoping all charts & tiles -->
        <section class="control-strip" aria-label="离线模拟与探针测试控制栏">
          <div class="control-group">
            <span class="strip-label">60× 烤牛排离线演示</span>
            <button class="btn" data-action="toggle-run" data-testid="btn-play-pause">⏸ 暂停</button>
            <button class="btn" data-action="reset-sim" data-testid="btn-reset">↺ 重置烹饪</button>
            <div class="seg-group" role="group" aria-label="模拟倍速">
              <button class="seg-btn" data-speed="1" aria-pressed="false">1×</button>
              <button class="seg-btn" data-speed="10" aria-pressed="false">10×</button>
              <button class="seg-btn" data-speed="60" aria-pressed="true">60×</button>
              <button class="seg-btn" data-speed="180" aria-pressed="false">180×</button>
            </div>
          </div>
          <div class="control-group">
            <button class="btn" data-action="toggle-rest" data-testid="btn-rest">🍽 模拟出炉静置 (Carryover)</button>
            <button class="btn btn-danger" data-action="toggle-fault" data-testid="btn-fault">⚡ 模拟探针断线</button>
          </div>
        </section>

        <!-- Hero Core Readout + 3 Stat Tiles -->
        <section class="kpi-grid" aria-label="实时核心指标">
          <div class="card">
            <div class="stat-label"><span class="swatch" style="background:var(--series-core)"></span> Probe A · 肉芯中心温度 (Core)</div>
            <div class="hero-figure" data-slot="kpi-core" data-testid="kpi-core">--</div>
            <div class="stat-meta" data-slot="kpi-core-meta">--</div>
            <div class="progress-track"><div class="progress-fill" data-slot="core-progress" style="width:0%"></div></div>
          </div>
          <div class="card">
            <div class="stat-label"><span class="swatch" style="background:var(--series-ambient)"></span> Probe B · 烤箱/烤炉环境温度 (Ambient)</div>
            <div class="stat-value" data-slot="kpi-ambient" data-testid="kpi-ambient">--</div>
            <div class="stat-meta" data-slot="kpi-ambient-meta">--</div>
          </div>
          <div class="card">
            <div class="stat-label"><span class="swatch" style="background:var(--series-target)"></span> 预计出炉剩余时间 (ETA to Pull)</div>
            <div class="stat-value" data-slot="kpi-eta" data-testid="kpi-eta">--:--</div>
            <div class="stat-meta" data-slot="kpi-slope">--</div>
          </div>
          <div class="card">
            <div class="stat-label"><span class="swatch" style="background:var(--status-warning)"></span> 余温回升提前出炉点 (Carryover Pull)</div>
            <div class="stat-value" data-slot="kpi-pull" data-testid="kpi-pull">--</div>
            <div class="stat-meta" data-slot="kpi-target-meta">--</div>
          </div>
        </section>

        <!-- Main Workspace: Dual-Curve Chart + USDA Presets & Custom Controls -->
        <section class="workspace-grid">
          <div class="card">
            <div class="chart-header">
              <div>
                <h2 class="section-title">实时双探针热力学曲线 · Core vs. Oven Ambient</h2>
                <p class="section-sub">共享单一温度纵轴（诚实展示肉芯与炉温热传导温差）；鼠标悬停或键盘方向键可逐点检视</p>
              </div>
              <div class="seg-group" role="group" aria-label="视图切换">
                <button class="seg-btn" data-view="chart" data-testid="btn-view-chart" aria-pressed="true">曲线图 Chart</button>
                <button class="seg-btn" data-view="table" data-testid="btn-view-table" aria-pressed="false">数据表 Table</button>
              </div>
            </div>

            <div class="chart-legend" aria-label="图例">
              <span class="legend-item"><span class="swatch-line" style="background:var(--series-core)"></span> Probe A 肉芯 (Core)</span>
              <span class="legend-item"><span class="swatch-line" style="background:var(--series-ambient)"></span> Probe B 炉温 (Ambient)</span>
              <span class="legend-item"><span class="swatch-line" style="border-top:2px dashed var(--series-target);height:0"></span> 目标熟度 & 提前出炉带</span>
            </div>

            <div data-slot="chart-host"></div>
          </div>

          <aside class="card" aria-label="USDA 安全熟度预设与自定义目标">
            <h2 class="section-title">USDA 安全熟度预设 · Doneness Guide</h2>
            <p class="section-sub">选择预设自动同步目标温度、余温回升提前告警（默认 3°C）与建议炉温</p>
            <div class="preset-list" data-slot="preset-list"></div>

            <div class="slider-block">
              <div class="slider-row">
                <div class="slider-head">
                  <label for="slider-target">自定义目标熟度 Target</label>
                  <span data-slot="slider-target-val" data-testid="slider-target-val">57.0°C</span>
                </div>
                <input id="slider-target" data-testid="slider-target" type="range" min="45" max="105" step="0.5" value="57" />
              </div>

              <div class="slider-row">
                <div class="slider-head">
                  <label for="slider-carryover">余温回升提前告警 Carryover Margin</label>
                  <span data-slot="slider-carryover-val" data-testid="slider-carryover-val">3.0°C</span>
                </div>
                <input id="slider-carryover" data-testid="slider-carryover" type="range" min="0" max="8" step="0.5" value="3" />
              </div>
            </div>

            <div class="safety-box" data-slot="safety-note"></div>
          </aside>
        </section>

        <footer class="footer-note">
          <span>RoastProbe BLE Rev 2.0 · 100% 原创 MIT 开源设计 · 匹配 Phase 1 103.4×51.4mm 壳体与 ESP32-C3 固件</span>
          <span>安全提示：仅可使用食品接触级不锈钢探针，严禁主机底座进炉或浸泡</span>
        </footer>
      </div>
    `;

    this.bindEvents();
  }

  private bindEvents(): void {
    this.root.addEventListener('click', (ev) => {
      const target = ev.target as HTMLElement | null;
      const btn = target?.closest<HTMLElement>('[data-action], [data-speed], [data-view], [data-preset]');
      if (!btn) return;

      const action = btn.dataset.action;
      if (action === 'toggle-run') {
        this.running = !this.running;
        this.renderControls();
      } else if (action === 'reset-sim') {
        this.sim.reset();
        for (let i = 0; i < 4; i++) this.sim.step(10);
        this.selectedIndex = null;
        this.renderAll();
      } else if (action === 'toggle-rest') {
        this.sim.setResting(!this.sim.isResting());
        this.renderControls();
        this.renderDynamic();
      } else if (action === 'toggle-fault') {
        const curFault = this.sim.getLatest().probeAFault;
        this.sim.injectFault(curFault === 'OK' ? 'OPEN_CIRCUIT' : 'OK', 'OK');
        this.sim.step(5);
        this.renderControls();
        this.renderDynamic();
      } else if (action === 'toggle-mute') {
        this.sim.setMuted(!this.sim.isMuted());
        this.renderControls();
      } else if (action === 'toggle-unit') {
        this.unit = this.unit === 'C' ? 'F' : 'C';
        this.renderAll();
      } else if (action === 'toggle-theme') {
        this.theme = this.theme === 'light' ? 'dark' : 'light';
        document.documentElement.setAttribute('data-theme', this.theme);
        this.renderControls();
      } else if (action === 'export-csv') {
        this.exportCsv();
      } else if (action === 'ble-connect') {
        void this.ble.connect(() => this.renderDynamic()).then((st) => {
          this.bleStatus = st;
          this.renderDynamic();
        });
      }

      if (btn.dataset.speed) {
        this.speed = Number(btn.dataset.speed) as 1 | 10 | 60 | 180;
        this.renderControls();
      }

      if (btn.dataset.view) {
        this.viewMode = btn.dataset.view as 'chart' | 'table';
        this.renderControls();
        this.renderDynamic();
      }

      if (btn.dataset.preset) {
        const key = btn.dataset.preset as PresetKey;
        this.sim.setPreset(key);
        this.renderPresets();
        this.renderSliders();
        this.renderDynamic();
      }
    });

    const targetSlider = this.root.querySelector<HTMLInputElement>('#slider-target');
    const carrySlider = this.root.querySelector<HTMLInputElement>('#slider-carryover');

    targetSlider?.addEventListener('input', () => {
      const val = Number(targetSlider.value);
      this.sim.setPreset('custom', val, this.sim.getConfig().carryoverMarginC);
      this.renderPresets();
      this.renderSliders();
      this.renderDynamic();
    });

    carrySlider?.addEventListener('input', () => {
      const val = Number(carrySlider.value);
      this.sim.setTarget(this.sim.getConfig().targetTempC, val);
      this.renderSliders();
      this.renderDynamic();
    });
  }

  private renderPresets(): void {
    const host = this.root.querySelector<HTMLElement>('[data-slot="preset-list"]');
    if (!host) return;
    const active = this.sim.getPresetKey();
    host.innerHTML = USDA_PRESETS.map(
      (p) => `
      <button class="preset-btn" data-preset="${p.key}" data-testid="preset-${p.key}" aria-pressed="${active === p.key}">
        <div>
          <div class="preset-name">${p.nameZh}${p.usdaMinimumMet ? '<span class="usda-pill">USDA</span>' : ''}</div>
          <div class="preset-sub">${p.nameEn} · 建议炉温 ${formatTemp(p.recommendedAmbientMinC, this.unit, 0)}–${formatTemp(p.recommendedAmbientMaxC, this.unit, 0)}</div>
        </div>
        <div class="preset-temp">${formatTemp(p.targetTempC, this.unit, 0)}</div>
      </button>
    `,
    ).join('');

    const safety = this.root.querySelector<HTMLElement>('[data-slot="safety-note"]');
    if (safety) {
      const cur = getPresetByKey(active);
      safety.textContent = `${cur.safetyNoteZh} (${cur.safetyNoteEn})`;
    }
  }

  private renderSliders(): void {
    const cfg = this.sim.getConfig();
    const tInput = this.root.querySelector<HTMLInputElement>('#slider-target');
    const cInput = this.root.querySelector<HTMLInputElement>('#slider-carryover');
    const tVal = this.root.querySelector<HTMLElement>('[data-slot="slider-target-val"]');
    const cVal = this.root.querySelector<HTMLElement>('[data-slot="slider-carryover-val"]');

    if (tInput) tInput.value = String(cfg.targetTempC);
    if (cInput) cInput.value = String(cfg.carryoverMarginC);
    if (tVal) tVal.textContent = formatTemp(cfg.targetTempC, this.unit, 1);
    if (cVal) cVal.textContent = formatDelta(cfg.carryoverMarginC, this.unit, 1);
  }

  private renderControls(): void {
    const playBtn = this.root.querySelector<HTMLElement>('[data-action="toggle-run"]');
    if (playBtn) playBtn.textContent = this.running ? '⏸ 暂停' : '▶ 继续模拟';

    const muteBtn = this.root.querySelector<HTMLElement>('[data-action="toggle-mute"]');
    if (muteBtn) {
      muteBtn.textContent = this.sim.isMuted() ? '🔇 告警音：已静音' : '🔊 告警音：开启';
      muteBtn.setAttribute('aria-pressed', String(this.sim.isMuted()));
    }

    const unitBtn = this.root.querySelector<HTMLElement>('[data-action="toggle-unit"]');
    if (unitBtn) unitBtn.textContent = `单位：°${this.unit}`;

    const themeBtn = this.root.querySelector<HTMLElement>('[data-action="toggle-theme"]');
    if (themeBtn) themeBtn.textContent = this.theme === 'light' ? '🌙 暗色模式' : '☀️ 亮色模式';

    const restBtn = this.root.querySelector<HTMLElement>('[data-action="toggle-rest"]');
    if (restBtn) {
      restBtn.classList.toggle('btn-active', this.sim.isResting());
      restBtn.textContent = this.sim.isResting() ? '🔥 重新放回烤炉' : '🍽 模拟出炉静置 (Carryover)';
    }

    const faultBtn = this.root.querySelector<HTMLElement>('[data-action="toggle-fault"]');
    if (faultBtn) {
      const faulted = this.sim.getLatest().probeAFault !== 'OK';
      faultBtn.textContent = faulted ? '✅ 恢复探针连接' : '⚡ 模拟探针断线';
    }

    this.root.querySelectorAll<HTMLElement>('[data-speed]').forEach((b) => {
      b.setAttribute('aria-pressed', String(Number(b.dataset.speed) === this.speed));
    });
    this.root.querySelectorAll<HTMLElement>('[data-view]').forEach((b) => {
      b.setAttribute('aria-pressed', String(b.dataset.view === this.viewMode));
    });
  }

  private renderDynamic(): void {
    const pt = this.sim.getLatest();
    const desc = stateDescriptor(pt, this.unit);

    const banner = this.root.querySelector<HTMLElement>('[data-testid="alert-banner"]');
    if (banner) banner.dataset.level = desc.level;

    const dot = this.root.querySelector<HTMLElement>('[data-slot="alert-dot"]');
    if (dot) dot.style.background = desc.dotColor;

    const aTitle = this.root.querySelector<HTMLElement>('[data-slot="alert-title"]');
    if (aTitle) aTitle.textContent = desc.title;

    const aDesc = this.root.querySelector<HTMLElement>('[data-slot="alert-desc"]');
    if (aDesc) aDesc.textContent = desc.desc;

    const bleSlot = this.root.querySelector<HTMLElement>('[data-slot="ble-status"]');
    if (bleSlot) bleSlot.textContent = this.bleStatus.message;

    const coreEl = this.root.querySelector<HTMLElement>('[data-slot="kpi-core"]');
    if (coreEl) coreEl.textContent = pt.probeAFault === 'OK' ? formatTemp(pt.coreTempC, this.unit, 1) : 'ERR';

    const coreMeta = this.root.querySelector<HTMLElement>('[data-slot="kpi-core-meta"]');
    if (coreMeta) {
      const pct = Math.min(100, Math.max(0, Math.round(((pt.coreTempC - 14) / Math.max(1, pt.targetTempC - 14)) * 100)));
      coreMeta.textContent =
        pt.probeAFault === 'OK'
          ? `熟度进度 ${pct}% · 距最终目标差 ${formatDelta(Math.max(0, pt.targetTempC - pt.coreTempC), this.unit)}`
          : `探针故障码：${pt.probeAFault}`;
      const prog = this.root.querySelector<HTMLElement>('[data-slot="core-progress"]');
      if (prog) prog.style.width = `${pct}%`;
    }

    const ambEl = this.root.querySelector<HTMLElement>('[data-slot="kpi-ambient"]');
    if (ambEl) ambEl.textContent = pt.probeBFault === 'OK' ? formatTemp(pt.ambientTempC, this.unit, 1) : 'ERR';

    const ambMeta = this.root.querySelector<HTMLElement>('[data-slot="kpi-ambient-meta"]');
    if (ambMeta) {
      ambMeta.textContent = pt.resting
        ? '已离火 · 室温静置中'
        : `热传导温差 ΔT = ${formatDelta(Math.max(0, pt.ambientTempC - pt.coreTempC), this.unit)}`;
    }

    const etaEl = this.root.querySelector<HTMLElement>('[data-slot="kpi-eta"]');
    if (etaEl) {
      etaEl.textContent =
        pt.state === 'CARRYOVER_ALERT' || pt.state === 'TARGET_REACHED'
          ? '00:00'
          : formatEta(pt.etaSeconds);
    }

    const slopeEl = this.root.querySelector<HTMLElement>('[data-slot="kpi-slope"]');
    if (slopeEl) {
      const pullTag =
        pt.state === 'CARRYOVER_ALERT'
          ? '立即出炉静置 · '
          : pt.state === 'TARGET_REACHED'
            ? '已达熟度 · '
            : '';
      slopeEl.textContent = `${pullTag}斜率 ${pt.slopeCPerMin >= 0 ? '+' : ''}${pt.slopeCPerMin.toFixed(2)} °C/min · 已烤 ${Math.floor(pt.elapsedSec / 60)}m${Math.floor(pt.elapsedSec % 60)}s`;
    }

    const pullEl = this.root.querySelector<HTMLElement>('[data-slot="kpi-pull"]');
    if (pullEl) pullEl.textContent = formatTemp(pt.carryoverPullTempC, this.unit, 1);

    const tgtMeta = this.root.querySelector<HTMLElement>('[data-slot="kpi-target-meta"]');
    if (tgtMeta) {
      tgtMeta.textContent = `最终目标 ${formatTemp(pt.targetTempC, this.unit, 1)} · 提前 ${formatDelta(pt.targetTempC - pt.carryoverPullTempC, this.unit)} 响铃`;
    }

    this.refreshChart();
  }

  private refreshChart(): void {
    const chartHost = this.root.querySelector<HTMLElement>('[data-slot="chart-host"]');
    if (!chartHost) return;
    renderTempChart(chartHost, {
      points: this.sim.getHistory(),
      unit: this.unit,
      viewMode: this.viewMode,
      selectedIndex: this.selectedIndex,
      onSelectIndex: (idx) => {
        if (idx === this.selectedIndex) return;
        this.selectedIndex = idx;
        this.refreshChart();
      },
    });
  }

  private renderAll(): void {
    this.renderPresets();
    this.renderSliders();
    this.renderControls();
    this.renderDynamic();
  }
}
