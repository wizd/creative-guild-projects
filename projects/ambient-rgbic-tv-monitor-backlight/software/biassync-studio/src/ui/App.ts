import type { ControlTab, MovieSceneId, Rgb, StudioState } from '../core/types.ts';
import { buildPerimeterNodes } from '../core/geometry.ts';
import { DEFAULT_POWER_BUDGET, processFrameWithPowerLimit } from '../core/color.ts';
import { encodeAdalightFrame, encodeDdpPacket, formatHexPreview } from '../core/adalight.ts';
import {
  BUILTIN_EFFECTS,
  DEFAULT_SEGMENTS,
  renderBuiltinEffect,
  renderCustomSegments,
  synthesizeVirtualAudio,
} from '../core/effects.ts';
import { MOVIE_SCENES, renderProceduralMovieFrame, sampleEdgesFromRgba } from '../core/screenSampler.ts';
import { WallCanvas } from './WallCanvas.ts';
import { renderPcbSvg } from './PcbPanel.ts';

interface SerialPortLike {
  open(opts: { baudRate: number }): Promise<void>;
  writable?: WritableStream<Uint8Array>;
}

export class BiasSyncApp {
  private root: HTMLElement;
  private state: StudioState;
  private wall!: WallCanvas;
  private rafId = 0;
  private prevSampled: Rgb[] | undefined;
  private frameCounter = 0;
  private lastFpsTs = performance.now();
  private measuredFps = 60;
  private ddpSeq = 0;

  // Optional live screen capture & WebSerial handles
  private captureVideo: HTMLVideoElement | null = null;
  private captureStream: MediaStream | null = null;
  private serialWriter: WritableStreamDefaultWriter<Uint8Array> | null = null;
  private serialStatus = 'disconnected';
  private lastSerialSendMs = 0;

  // Cached dynamic DOM targets updated inside the 60fps loop without re-rendering form controls
  private elFps!: HTMLElement;
  private elLedCount!: HTMLElement;
  private elPower!: HTMLElement;
  private elLimitBadge!: HTMLElement;
  private elPacketHex!: HTMLElement;
  private elPacketMeta!: HTMLElement;
  private elPcbHost!: HTMLElement;
  private lastSlowUiMs = 0;

  constructor(root: HTMLElement) {
    this.root = root;
    this.state = {
      lang: 'zh',
      tab: 'sync',
      layout: { top: 38, right: 22, bottom: 38, left: 22 },
      stripType: 'SK6812_GRBW',
      brightness: 215,
      gamma: 2.2,
      budget: { ...DEFAULT_POWER_BUDGET },
      movieScene: 'cyberpunk',
      sampleDepthPct: 16,
      smoothing: 0.35,
      saturationBoost: 1.25,
      showSampleZones: true,
      showLedNodes: true,
      segments: DEFAULT_SEGMENTS.map((s) => ({ ...s })),
      segmentFlowSpeed: 28,
      effectId: 0,
      effectSpeed: 128,
      effectIntensity: 170,
      virtualAudioDrive: 78,
      protocolView: 'adalight',
    };
  }

  mount(): void {
    this.renderShell();
    this.bindControls();
    this.startLoop();
  }

  destroy(): void {
    cancelAnimationFrame(this.rafId);
    this.stopScreenCapture();
  }

  private t(zh: string, en: string): string {
    return this.state.lang === 'zh' ? zh : en;
  }

  private renderShell(): void {
    const { nodes, chACount, chBCount } = buildPerimeterNodes(this.state.layout);
    const totalLeds = nodes.length;

    this.root.innerHTML = `
      <div class="studio-shell">
        <header class="topbar">
          <div class="brand">
            <span class="brand-dot"></span>
            <div>
              <h1>BiasSync Studio</h1>
              <p class="subtitle">${this.t('屏幕色彩同步 RGBIC 背光控制台 · Creative Guild #82 (MIT)', 'Screen-Synced RGBIC Backlight Console · Creative Guild #82 (MIT)')}</p>
            </div>
          </div>

          <nav class="mode-tabs" role="tablist">
            <button data-tab="sync" class="tab-btn ${this.state.tab === 'sync' ? 'active' : ''}">${this.t('屏幕取色同步', 'Screen Sync')}</button>
            <button data-tab="segments" class="tab-btn ${this.state.tab === 'segments' ? 'active' : ''}">${this.t('RGBIC 分段渐变', 'RGBIC Segments')}</button>
            <button data-tab="effects" class="tab-btn ${this.state.tab === 'effects' ? 'active' : ''}">${this.t('12 种独立灯效', '12 Standalone Modes')}</button>
          </nav>

          <div class="telemetry-strip">
            <span class="pill" data-testid="fps-pill"><b id="tel-fps">60</b> FPS</span>
            <span class="pill" data-testid="led-pill"><b id="tel-leds">${totalLeds}</b> LEDs</span>
            <span class="pill" data-testid="power-pill"><b id="tel-power">0 mA · 0.0W</b></span>
            <span class="pill badge-safe" id="tel-limit" data-testid="limit-badge">${this.t('安全预算内', 'SAFE')}</span>
            <button id="btn-serial" class="btn-outline" title="WebSerial 1Mbps Adalight">${this.serialStatus === 'connected' ? 'USB-C LIVE' : this.t('连接 USB-C', 'Connect USB-C')}</button>
            <button id="btn-lang" class="btn-ghost">${this.state.lang === 'zh' ? 'EN' : '中文'}</button>
          </div>
        </header>

        <main class="workspace-grid">
          <section class="stage-column">
            <div class="canvas-card">
              <div class="card-head">
                <span>${this.t('虚拟显示器与 45° 斜槽墙面溢光仿真', 'Virtual Display & 45° Rail Wall Ambient Bleed')}</span>
                <div class="inline-toggles">
                  <label class="chk"><input type="checkbox" id="chk-nodes" ${this.state.showLedNodes ? 'checked' : ''} /> ${this.t('显示灯珠', 'LEDs')}</label>
                  <label class="chk"><input type="checkbox" id="chk-zones" ${this.state.showSampleZones ? 'checked' : ''} /> ${this.t('采样区', 'Sample Box')}</label>
                </div>
              </div>
              <div class="canvas-wrap">
                <canvas id="wall-canvas" data-testid="wall-canvas"></canvas>
              </div>
            </div>

            <div class="bottom-cards">
              <div class="card protocol-card">
                <div class="card-head">
                  <span>${this.t('实时同步协议监视器', 'Live Protocol Frame Inspector')}</span>
                  <div class="segmented-sm">
                    <button data-proto="adalight" class="${this.state.protocolView === 'adalight' ? 'active' : ''}">Adalight USB</button>
                    <button data-proto="ddp" class="${this.state.protocolView === 'ddp' ? 'active' : ''}">UDP DDP :4048</button>
                  </div>
                </div>
                <div class="mono-meta" id="packet-meta">Header: Ada · 1 Mbps · CH_A=${chACount} / CH_B=${chBCount}</div>
                <pre class="hex-box" id="packet-hex" data-testid="packet-hex">41 64 61 ...</pre>
              </div>

              <div class="card hardware-card">
                <div class="card-head">
                  <span>${this.t('PCB 74×44mm 接口与双路电流', 'PCB 74×44mm Interface & Dual-Ch Load')}</span>
                  <span class="tag-sm">ESP32-S3 + 74AHCT125</span>
                </div>
                <div id="pcb-host"></div>
              </div>
            </div>
          </section>

          <aside class="control-column">
            <!-- 1. Four-edge LED geometry configuration -->
            <div class="card">
              <div class="card-head">
                <span>${this.t('四边灯珠数量配置 (上限 300)', '4-Edge LED Layout (Max 300)')}</span>
                <select id="sel-strip" class="select-sm" data-testid="strip-select">
                  <option value="SK6812_GRBW" ${this.state.stripType === 'SK6812_GRBW' ? 'selected' : ''}>SK6812 RGBW</option>
                  <option value="WS2812B_GRB" ${this.state.stripType === 'WS2812B_GRB' ? 'selected' : ''}>WS2812B GRB</option>
                </select>
              </div>
              <div class="preset-row">
                <button data-preset="27" class="chip">27" (60)</button>
                <button data-preset="55" class="chip">55" (120)</button>
                <button data-preset="75" class="chip">75" (180)</button>
                <button data-preset="300" class="chip">Max (300)</button>
              </div>
              <div class="edge-grid">
                <label>${this.t('上边 Top', 'Top')}<input type="number" id="in-top" min="0" max="100" value="${this.state.layout.top}" data-testid="input-top" /></label>
                <label>${this.t('右边 Right', 'Right')}<input type="number" id="in-right" min="0" max="100" value="${this.state.layout.right}" data-testid="input-right" /></label>
                <label>${this.t('下边 Bottom', 'Bottom')}<input type="number" id="in-bottom" min="0" max="100" value="${this.state.layout.bottom}" data-testid="input-bottom" /></label>
                <label>${this.t('左边 Left', 'Left')}<input type="number" id="in-left" min="0" max="100" value="${this.state.layout.left}" data-testid="input-left" /></label>
              </div>
              <div class="channel-split-note">
                <span class="dot-a"></span> CH_A: <b>${chACount}</b> &nbsp;·&nbsp; <span class="dot-b"></span> CH_B: <b>${chBCount}</b> (${this.t('双路 74AHCT125 独立驱动', 'Dual 74AHCT125 RMT DMA')})
              </div>
            </div>

            <!-- 2. Mode-specific controls -->
            <div class="card" id="mode-panel">
              ${this.renderModePanelHtml()}
            </div>

            <!-- 3. Brightness, Gamma 2.2 & Safety Current Limiter -->
            <div class="card">
              <div class="card-head">
                <span>${this.t('亮度、Gamma 2.2 与安全电流限流', 'Brightness, Gamma 2.2 & Current Limit')}</span>
                <button id="btn-export-cfg" class="btn-ghost-sm">${this.t('导出 JSON', 'Export JSON')}</button>
              </div>
              <div class="slider-group">
                <label><span>${this.t('主亮度', 'Master Brightness')}</span><b id="val-br">${Math.round((this.state.brightness / 255) * 100)}%</b></label>
                <input type="range" id="rng-br" min="10" max="255" value="${this.state.brightness}" data-testid="slider-brightness" />

                <label><span>${this.t('Gamma 色彩校准', 'Gamma Calibration')}</span><b id="val-gamma">${this.state.gamma.toFixed(1)}</b></label>
                <input type="range" id="rng-gamma" min="1.0" max="3.0" step="0.1" value="${this.state.gamma}" />

                <label><span>${this.t('整机总限流 (SELV 5V)', 'Total Current Limit (5V)')}</span><b id="val-max-ma">${this.state.budget.maxTotalMa} mA</b></label>
                <input type="range" id="rng-max-ma" min="1000" max="4000" step="100" value="${this.state.budget.maxTotalMa}" data-testid="slider-max-ma" />

                <label><span>${this.t('单路 JST-SM 限流', 'Per-Channel Limit')}</span><b id="val-ch-ma">${this.state.budget.maxChannelMa} mA</b></label>
                <input type="range" id="rng-ch-ma" min="500" max="2000" step="50" value="${this.state.budget.maxChannelMa}" />
              </div>
            </div>
          </aside>
        </main>
      </div>
    `;

    const canvas = this.root.querySelector<HTMLCanvasElement>('#wall-canvas')!;
    this.wall = new WallCanvas(canvas);
    this.elFps = this.root.querySelector('#tel-fps')!;
    this.elLedCount = this.root.querySelector('#tel-leds')!;
    this.elPower = this.root.querySelector('#tel-power')!;
    this.elLimitBadge = this.root.querySelector('#tel-limit')!;
    this.elPacketHex = this.root.querySelector('#packet-hex')!;
    this.elPacketMeta = this.root.querySelector('#packet-meta')!;
    this.elPcbHost = this.root.querySelector('#pcb-host')!;
  }

  private renderModePanelHtml(): string {
    if (this.state.tab === 'sync') {
      return `
        <div class="card-head">
          <span>${this.t('电影画面边缘实时采样源', 'Cinema Edge Sampling Source')}</span>
          <button id="btn-capture" class="btn-accent-sm">${this.captureStream ? this.t('停止截屏', 'Stop Screen') : this.t('捕获真实屏幕', 'Capture Screen')}</button>
        </div>
        <div class="scene-grid">
          ${MOVIE_SCENES.map(
            (s) => `
            <button data-scene="${s.id}" class="scene-btn ${this.state.movieScene === s.id ? 'active' : ''}" data-testid="scene-${s.id}">
              <strong>${this.t(s.nameZh, s.nameEn)}</strong>
              <small>${s.tagline}</small>
            </button>`,
          ).join('')}
        </div>
        <div class="slider-group">
          <label><span>${this.t('边缘采样深度', 'Edge Sample Depth')}</span><b id="val-depth">${this.state.sampleDepthPct}%</b></label>
          <input type="range" id="rng-depth" min="8" max="28" value="${this.state.sampleDepthPct}" />
          <label><span>${this.t('帧间平滑滤波', 'Temporal Smoothing')}</span><b id="val-smooth">${Math.round(this.state.smoothing * 100)}%</b></label>
          <input type="range" id="rng-smooth" min="0" max="85" value="${Math.round(this.state.smoothing * 100)}" />
          <label><span>${this.t('色彩饱和增益', 'Saturation Boost')}</span><b id="val-sat">${this.state.saturationBoost.toFixed(2)}×</b></label>
          <input type="range" id="rng-sat" min="0.8" max="1.6" step="0.05" value="${this.state.saturationBoost}" />
        </div>
      `;
    }

    if (this.state.tab === 'segments') {
      const gradStops = this.state.segments
        .map((s) => `${s.colorHex} ${Math.round((s.startPct + s.endPct) / 2)}%`)
        .join(', ');
      return `
        <div class="card-head">
          <span>${this.t('自定义 RGBIC 渐变分段编辑器', 'Custom RGBIC Gradient Segments')}</span>
          <button id="btn-add-seg" class="btn-accent-sm" data-testid="btn-add-seg">+ ${this.t('新增分段', 'Add Stop')}</button>
        </div>
        <div class="gradient-bar" style="background: linear-gradient(90deg, ${gradStops});"></div>
        <div class="segment-list">
          ${this.state.segments
            .map(
              (seg, idx) => `
            <div class="segment-row" data-seg-idx="${idx}">
              <input type="color" class="seg-color" value="${seg.colorHex}" data-idx="${idx}" aria-label="Color ${idx + 1}" />
              <input type="text" class="seg-label" value="${seg.label}" data-idx="${idx}" />
              <span class="seg-range">${seg.startPct}%–${seg.endPct}%</span>
              ${this.state.segments.length > 2 ? `<button class="btn-del-seg" data-del="${idx}" title="Remove">×</button>` : ''}
            </div>`,
            )
            .join('')}
        </div>
        <div class="slider-group">
          <label><span>${this.t('环绕流动速度', 'Ring Flow Speed')}</span><b id="val-flow">${this.state.segmentFlowSpeed}%</b></label>
          <input type="range" id="rng-flow" min="0" max="100" value="${this.state.segmentFlowSpeed}" />
        </div>
      `;
    }

    // Standalone 12 built-in modes
    return `
      <div class="card-head">
        <span>${this.t('12 种内置无电脑 RGBIC 模式', '12 Built-in Standalone Modes')}</span>
        <span class="tag-sm">INMP441 + 6500K</span>
      </div>
      <div class="effect-grid">
        ${BUILTIN_EFFECTS.map(
          (ef) => `
          <button data-effect="${ef.id}" class="effect-btn ${this.state.effectId === ef.id ? 'active' : ''} cat-${ef.category}" data-testid="effect-${ef.id}">
            <span class="ef-idx">${String(ef.id + 1).padStart(2, '0')}</span>
            <span>${this.t(ef.nameZh, ef.nameEn)}</span>
          </button>`,
        ).join('')}
      </div>
      <div class="slider-group">
        <label><span>${this.t('动态速率', 'Effect Speed')}</span><b id="val-efspd">${Math.round((this.state.effectSpeed / 255) * 100)}%</b></label>
        <input type="range" id="rng-efspd" min="10" max="255" value="${this.state.effectSpeed}" />
        <label><span>${this.t('虚拟麦克风音频激励 (INMP441)', 'Virtual Mic Drive (INMP441)')}</span><b id="val-audio">${this.state.virtualAudioDrive}%</b></label>
        <input type="range" id="rng-audio" min="0" max="100" value="${this.state.virtualAudioDrive}" />
      </div>
    `;
  }

  private bindControls(): void {
    // Tabs
    this.root.querySelectorAll<HTMLButtonElement>('[data-tab]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.state.tab = btn.dataset.tab as ControlTab;
        this.renderShell();
        this.bindControls();
      });
    });

    // Language toggle
    this.root.querySelector('#btn-lang')?.addEventListener('click', () => {
      this.state.lang = this.state.lang === 'zh' ? 'en' : 'zh';
      this.renderShell();
      this.bindControls();
    });

    // WebSerial connect
    this.root.querySelector('#btn-serial')?.addEventListener('click', () => this.connectWebSerial());

    // Visual overlay toggles
    this.root.querySelector<HTMLInputElement>('#chk-nodes')?.addEventListener('change', (e) => {
      this.state.showLedNodes = (e.target as HTMLInputElement).checked;
    });
    this.root.querySelector<HTMLInputElement>('#chk-zones')?.addEventListener('change', (e) => {
      this.state.showSampleZones = (e.target as HTMLInputElement).checked;
    });

    // Protocol inspector switcher
    this.root.querySelectorAll<HTMLButtonElement>('[data-proto]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.state.protocolView = btn.dataset.proto as 'adalight' | 'ddp';
        this.root.querySelectorAll('[data-proto]').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
      });
    });

    // Strip type
    this.root.querySelector<HTMLSelectElement>('#sel-strip')?.addEventListener('change', (e) => {
      this.state.stripType = (e.target as HTMLSelectElement).value as StudioState['stripType'];
    });

    // 4-edge layout presets
    const presets: Record<string, { top: number; right: number; bottom: number; left: number }> = {
      '27': { top: 20, right: 10, bottom: 20, left: 10 },
      '55': { top: 38, right: 22, bottom: 38, left: 22 },
      '75': { top: 56, right: 34, bottom: 56, left: 34 },
      '300': { top: 96, right: 54, bottom: 96, left: 54 },
    };
    this.root.querySelectorAll<HTMLButtonElement>('[data-preset]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const p = presets[btn.dataset.preset || '55'];
        if (p) {
          this.state.layout = { ...p };
          this.prevSampled = undefined;
          this.renderShell();
          this.bindControls();
        }
      });
    });

    // 4-edge numeric inputs
    (['top', 'right', 'bottom', 'left'] as const).forEach((edge) => {
      this.root.querySelector<HTMLInputElement>(`#in-${edge}`)?.addEventListener('change', (e) => {
        const val = Number.parseInt((e.target as HTMLInputElement).value, 10);
        this.state.layout[edge] = Number.isNaN(val) ? 0 : Math.max(0, Math.min(100, val));
        this.prevSampled = undefined;
        this.renderShell();
        this.bindControls();
      });
    });

    // Power & Gamma sliders
    this.bindSlider('#rng-br', '#val-br', (v) => {
      this.state.brightness = v;
      return `${Math.round((v / 255) * 100)}%`;
    });
    this.bindSlider('#rng-gamma', '#val-gamma', (v) => {
      this.state.gamma = v;
      return v.toFixed(1);
    });
    this.bindSlider('#rng-max-ma', '#val-max-ma', (v) => {
      this.state.budget.maxTotalMa = v;
      return `${v} mA`;
    });
    this.bindSlider('#rng-ch-ma', '#val-ch-ma', (v) => {
      this.state.budget.maxChannelMa = v;
      return `${v} mA`;
    });

    // Export config JSON
    this.root.querySelector('#btn-export-cfg')?.addEventListener('click', () => {
      const payload = JSON.stringify(
        {
          project: 'BiasSync TV',
          version: '1.0.0',
          layout: this.state.layout,
          stripType: this.state.stripType,
          gamma: this.state.gamma,
          brightness: this.state.brightness,
          powerBudget: this.state.budget,
          segments: this.state.segments,
          standaloneModeId: this.state.effectId,
        },
        null,
        2,
      );
      const blob = new Blob([payload], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'biassync-config.json';
      a.click();
      URL.revokeObjectURL(url);
    });

    // Mode-specific bindings
    this.root.querySelectorAll<HTMLButtonElement>('[data-scene]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.state.movieScene = btn.dataset.scene as MovieSceneId;
        this.prevSampled = undefined;
        this.root.querySelectorAll('[data-scene]').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
      });
    });

    this.root.querySelector('#btn-capture')?.addEventListener('click', () => this.toggleScreenCapture());

    this.bindSlider('#rng-depth', '#val-depth', (v) => {
      this.state.sampleDepthPct = v;
      return `${v}%`;
    });
    this.bindSlider('#rng-smooth', '#val-smooth', (v) => {
      this.state.smoothing = v / 100;
      return `${v}%`;
    });
    this.bindSlider('#rng-sat', '#val-sat', (v) => {
      this.state.saturationBoost = v;
      return `${v.toFixed(2)}×`;
    });

    // Custom RGBIC Segments bindings
    this.root.querySelector('#btn-add-seg')?.addEventListener('click', () => {
      if (this.state.segments.length >= 8) return;
      const palette = ['#22d3ee', '#34d399', '#f472b6', '#fbbf24', '#818cf8', '#fb7185'];
      this.state.segments.push({
        id: `seg-${Date.now()}`,
        label: `Zone ${this.state.segments.length + 1}`,
        startPct: 0,
        endPct: 100,
        colorHex: palette[this.state.segments.length % palette.length],
      });
      this.rebalanceSegments();
      this.renderShell();
      this.bindControls();
    });

    this.root.querySelectorAll<HTMLInputElement>('.seg-color').forEach((inp) => {
      inp.addEventListener('input', () => {
        const idx = Number(inp.dataset.idx);
        this.state.segments[idx].colorHex = inp.value;
        const bar = this.root.querySelector<HTMLElement>('.gradient-bar');
        if (bar) {
          bar.style.background = `linear-gradient(90deg, ${this.state.segments
            .map((s) => `${s.colorHex} ${Math.round((s.startPct + s.endPct) / 2)}%`)
            .join(', ')})`;
        }
      });
    });

    this.root.querySelectorAll<HTMLInputElement>('.seg-label').forEach((inp) => {
      inp.addEventListener('input', () => {
        const idx = Number(inp.dataset.idx);
        this.state.segments[idx].label = inp.value;
      });
    });

    this.root.querySelectorAll<HTMLButtonElement>('.btn-del-seg').forEach((btn) => {
      btn.addEventListener('click', () => {
        const idx = Number(btn.dataset.del);
        this.state.segments.splice(idx, 1);
        this.rebalanceSegments();
        this.renderShell();
        this.bindControls();
      });
    });

    this.bindSlider('#rng-flow', '#val-flow', (v) => {
      this.state.segmentFlowSpeed = v;
      return `${v}%`;
    });

    // Standalone 12 effect buttons
    this.root.querySelectorAll<HTMLButtonElement>('[data-effect]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.state.effectId = Number(btn.dataset.effect);
        this.root.querySelectorAll('[data-effect]').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
      });
    });

    this.bindSlider('#rng-efspd', '#val-efspd', (v) => {
      this.state.effectSpeed = v;
      return `${Math.round((v / 255) * 100)}%`;
    });
    this.bindSlider('#rng-audio', '#val-audio', (v) => {
      this.state.virtualAudioDrive = v;
      return `${v}%`;
    });
  }

  private rebalanceSegments(): void {
    const n = this.state.segments.length;
    for (let i = 0; i < n; i++) {
      this.state.segments[i].startPct = Math.round((i / n) * 100);
      this.state.segments[i].endPct = Math.round(((i + 1) / n) * 100);
    }
  }

  private bindSlider(sel: string, valSel: string, onChange: (v: number) => string): void {
    const inp = this.root.querySelector<HTMLInputElement>(sel);
    const out = this.root.querySelector<HTMLElement>(valSel);
    if (!inp) return;
    inp.addEventListener('input', () => {
      const label = onChange(Number(inp.value));
      if (out) out.textContent = label;
    });
  }

  private async toggleScreenCapture(): Promise<void> {
    if (this.captureStream) {
      this.stopScreenCapture();
      this.renderShell();
      this.bindControls();
      return;
    }
    try {
      if (!navigator.mediaDevices?.getDisplayMedia) return;
      const stream = await navigator.mediaDevices.getDisplayMedia({ video: { frameRate: 60 }, audio: false });
      const video = document.createElement('video');
      video.srcObject = stream;
      video.muted = true;
      await video.play();
      this.captureStream = stream;
      this.captureVideo = video;
      stream.getVideoTracks()[0]?.addEventListener('ended', () => {
        this.stopScreenCapture();
        this.renderShell();
        this.bindControls();
      });
      this.renderShell();
      this.bindControls();
    } catch {
      // User dismissed prompt or browser denied display capture
    }
  }

  private stopScreenCapture(): void {
    this.captureStream?.getTracks().forEach((t) => t.stop());
    this.captureStream = null;
    this.captureVideo = null;
  }

  private async connectWebSerial(): Promise<void> {
    const nav = navigator as unknown as { serial?: { requestPort(): Promise<SerialPortLike> } };
    if (!nav.serial) {
      this.elPacketMeta.textContent = this.t(
        '当前浏览器不支持 WebSerial，请使用 Chrome/Edge 或通过 Hyperion/DDP 联机',
        'WebSerial unavailable in this browser — use Chrome/Edge or Hyperion/DDP',
      );
      return;
    }
    try {
      const port = await nav.serial.requestPort();
      await port.open({ baudRate: 1000000 });
      if (port.writable) {
        this.serialWriter = port.writable.getWriter();
        this.serialStatus = 'connected';
        this.renderShell();
        this.bindControls();
      }
    } catch {
      // Cancelled
    }
  }

  private startLoop(): void {
    const tick = (nowMs: number) => {
      const { nodes, chACount, chBCount } = buildPerimeterNodes(this.state.layout);
      let rawPixels: Rgb[];

      if (this.state.tab === 'sync') {
        let rgba: Uint8ClampedArray;
        if (this.captureVideo && this.captureVideo.readyState >= 2) {
          rgba = this.wall.drawVideoToSample(this.captureVideo);
        } else {
          rgba = this.wall.getSampleBuffer();
          renderProceduralMovieFrame(this.state.movieScene, this.wall.sampleW, this.wall.sampleH, nowMs, rgba);
          this.wall.commitSampleBuffer();
        }
        rawPixels = sampleEdgesFromRgba(rgba, this.wall.sampleW, this.wall.sampleH, nodes, {
          sampleDepthPct: this.state.sampleDepthPct,
          saturationBoost: this.state.saturationBoost,
          smoothing: this.state.smoothing,
          prevPixels: this.prevSampled,
        });
        this.prevSampled = rawPixels;
      } else if (this.state.tab === 'segments') {
        rawPixels = renderCustomSegments(this.state.segments, nodes.length, nowMs, this.state.segmentFlowSpeed);
      } else {
        const audio = synthesizeVirtualAudio(nowMs, this.state.virtualAudioDrive);
        rawPixels = renderBuiltinEffect(
          this.state.effectId,
          nodes.length,
          nowMs,
          this.state.effectSpeed,
          this.state.effectIntensity,
          audio,
        );
      }

      const { outputRgb, telemetry } = processFrameWithPowerLimit(rawPixels, chACount, {
        gamma: this.state.gamma,
        brightness: this.state.brightness,
        stripType: this.state.stripType,
        budget: this.state.budget,
      });

      this.wall.render(this.state, nodes, outputRgb, Boolean(this.captureVideo));

      // Stream Adalight frame over WebSerial at up to 60fps when connected
      if (this.serialWriter && nowMs - this.lastSerialSendMs >= 16) {
        this.lastSerialSendMs = nowMs;
        const pkt = encodeAdalightFrame(outputRgb);
        void this.serialWriter.write(pkt).catch(() => {
          this.serialWriter = null;
          this.serialStatus = 'disconnected';
        });
      }

      // FPS counter
      this.frameCounter++;
      if (nowMs - this.lastFpsTs >= 500) {
        this.measuredFps = Math.round((this.frameCounter * 1000) / (nowMs - this.lastFpsTs));
        this.frameCounter = 0;
        this.lastFpsTs = nowMs;
      }

      // Update telemetry & protocol inspector at ~6 Hz for crisp readability & low DOM churn
      if (nowMs - this.lastSlowUiMs >= 160) {
        this.lastSlowUiMs = nowMs;
        this.elFps.textContent = String(this.measuredFps);
        this.elLedCount.textContent = String(nodes.length);
        this.elPower.textContent = `${telemetry.totalMa} mA · ${telemetry.watts.toFixed(1)}W`;

        if (telemetry.currentLimited) {
          this.elLimitBadge.className = 'pill badge-warn';
          this.elLimitBadge.textContent = this.t(
            `已安全限流 ${Math.round(telemetry.throttleScale * 100)}%`,
            `LIMITED ${Math.round(telemetry.throttleScale * 100)}%`,
          );
        } else {
          this.elLimitBadge.className = 'pill badge-safe';
          this.elLimitBadge.textContent = this.t('安全预算内', 'SAFE');
        }

        const pkt = this.state.protocolView === 'adalight'
          ? encodeAdalightFrame(outputRgb)
          : encodeDdpPacket(outputRgb, ++this.ddpSeq, true);
        const kbps = ((pkt.length * 60 * 8) / 1000).toFixed(1);
        this.elPacketMeta.textContent = this.state.protocolView === 'adalight'
          ? `Adalight USB-CDC · 1 Mbps · ${pkt.length} B/frame · ${kbps} kbps @ 60fps`
          : `UDP DDP v1 (:4048) · ${pkt.length} B/frame · ${kbps} kbps @ 60fps`;
        this.elPacketHex.textContent = formatHexPreview(pkt, 22);

        this.elPcbHost.innerHTML = renderPcbSvg(telemetry, chACount, chBCount, this.state.budget.maxChannelMa);
      }

      this.rafId = requestAnimationFrame(tick);
    };

    this.rafId = requestAnimationFrame(tick);
  }
}
