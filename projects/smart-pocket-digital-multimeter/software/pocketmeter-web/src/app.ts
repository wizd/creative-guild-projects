import { AlarmNotifier, evaluateAlarm } from './alarm';
import { TrendChart } from './chart';
import { triggerCsvDownload } from './csv';
import { encodeHostCommand, formatReading, parseTelemetryLine } from './protocol';
import { SIMULATOR_PRESETS, SignalSimulator } from './simulator';
import type { AlarmConfig, HostCommand, LoggedSample, MeterMode, TelemetryFrame } from './types';

interface WebSerialPort {
  open(options: { baudRate: number }): Promise<void>;
  close(): Promise<void>;
  readable: ReadableStream<Uint8Array> | null;
  writable: WritableStream<Uint8Array> | null;
}

export class PocketMeterApp {
  private root: HTMLElement;
  private simulator = new SignalSimulator();
  private notifier = new AlarmNotifier();
  private chart!: TrendChart;

  private source: 'simulator' | 'serial' = 'simulator';
  private simTimer: number | null = null;
  private serialPort: WebSerialPort | null = null;
  private serialWriter: WritableStreamDefaultWriter<Uint8Array> | null = null;

  private samples: LoggedSample[] = [];
  private viewMode: 'chart' | 'table' = 'chart';
  private lastVoiceAnnouncement = '';
  private statusNotice = 'Offline Signal Simulator active (200 ms sampling)';

  private alarmCfg: AlarmConfig = {
    enabled: true,
    lowThreshold: SIMULATOR_PRESETS[0].defaultLow,
    highThreshold: SIMULATOR_PRESETS[0].defaultHigh,
    voiceEnabled: true,
    beepEnabled: true,
  };

  constructor(root: HTMLElement) {
    this.root = root;
    this.renderShell();
    this.bindEvents();
    // Seed 12 initial historical frames so the chart & stats look immediately rich on first paint
    const baseTime = Date.now() - 12 * 200;
    for (let i = 0; i < 12; i++) {
      this.ingestFrame(this.simulator.nextFrame(baseTime + i * 200));
    }
    this.startSimulator();
  }

  private renderShell(): void {
    const presetOptions = SIMULATOR_PRESETS.map(
      (p) => `<option value="${p.id}">${p.label}</option>`,
    ).join('');

    const modes: MeterMode[] = ['DCV', 'ACV', 'OHM', 'CONT', 'DIODE', 'DCA', 'PWM'];
    const modeButtons = modes
      .map((m) => `<button type="button" class="btn mode-btn" data-mode="${m}">${m}</button>`)
      .join('');

    this.root.innerHTML = `
      <div class="app-shell">
        <header class="topbar">
          <div class="brand-group">
            <div class="brand-badge">PM</div>
            <div>
              <h1 class="brand-title">PocketMeter DMM Logger</h1>
              <p class="brand-sub" data-testid="source-status">${this.statusNotice}</p>
            </div>
          </div>

          <div class="safety-pill" role="note">
            <span>&#9888;</span>
            <span>SELV 0–36V DC / 2A MAX · NO MAINS AC</span>
          </div>

          <div class="topbar-actions">
            <button type="button" class="btn btn-primary" id="btn-connect-serial" data-testid="btn-connect-serial">Connect WebSerial</button>
            <button type="button" class="btn" id="btn-sim-toggle" data-testid="btn-sim-toggle">Simulator: ON</button>
            <button type="button" class="btn" id="btn-export-csv" data-testid="btn-export-csv">Export CSV</button>
            <button type="button" class="btn" id="btn-theme" data-testid="btn-theme">Light Mode</button>
          </div>
        </header>

        <section class="hero-grid">
          <div class="card readout-card" id="readout-card" data-testid="readout-card">
            <div class="readout-meta">
              <div class="pill-group">
                <span class="pill pill-mode" id="pill-mode" data-testid="pill-mode">DCV</span>
                <span class="pill" id="pill-range" data-testid="pill-range">AUTO · 3.3V</span>
                <span class="pill pill-flag" id="pill-hold" data-testid="pill-hold" hidden>HOLD</span>
                <span class="pill pill-flag" id="pill-rel" data-testid="pill-rel" hidden>REL Δ</span>
                <span class="pill pill-cont" id="pill-cont" data-testid="pill-cont" hidden>BEEP &lt;50Ω</span>
              </div>
              <span class="pill tabular" id="pill-batt">BAT 91%</span>
            </div>

            <div class="hero-display">
              <span class="hero-value" id="hero-value" data-testid="hero-value">0.000</span>
              <span class="hero-unit" id="hero-unit" data-testid="hero-unit">V</span>
            </div>

            <div class="bargraph-wrap">
              <div class="bargraph-track">
                <div class="bargraph-fill" id="bargraph-fill"></div>
              </div>
              <div class="bargraph-scale tabular">
                <span>0%</span>
                <span>25%</span>
                <span>50%</span>
                <span>75%</span>
                <span id="bargraph-max">100%</span>
              </div>
            </div>

            <div class="alert-banner status-ok" id="alert-banner" data-testid="alert-banner" role="status">
              <span id="alert-text">✓ Within configured SELV & threshold limits</span>
              <span id="voice-badge" class="tabular" style="font-size:11px;color:var(--text-muted)"></span>
            </div>
          </div>

          <div class="card controls-card">
            <div>
              <p class="section-label">Offline Test Signal Preset</p>
              <select id="preset-select" data-testid="preset-select" class="select-input" style="width:100%">
                ${presetOptions}
              </select>
            </div>

            <div>
              <p class="section-label">Measurement Mode</p>
              <div class="mode-grid">${modeButtons}</div>
            </div>

            <div>
              <p class="section-label">One-Handed Meter Controls</p>
              <div class="action-row">
                <button type="button" class="btn" id="btn-hold" data-testid="btn-hold">HOLD</button>
                <button type="button" class="btn" id="btn-rel" data-testid="btn-rel">REL Δ</button>
                <button type="button" class="btn" id="btn-range" data-testid="btn-range">AUTO Range</button>
                <button type="button" class="btn" id="btn-reset" data-testid="btn-reset">Reset Stats</button>
              </div>
            </div>

            <div>
              <p class="section-label">Threshold &amp; Voice Alarm</p>
              <div class="alarm-grid">
                <label class="field-group">
                  <span>Low Limit</span>
                  <input type="number" step="0.05" id="input-low" data-testid="input-low" class="num-input" value="${this.alarmCfg.lowThreshold ?? ''}" />
                </label>
                <label class="field-group">
                  <span>High Limit</span>
                  <input type="number" step="0.05" id="input-high" data-testid="input-high" class="num-input" value="${this.alarmCfg.highThreshold ?? ''}" />
                </label>
              </div>
              <div class="check-row" style="margin-top:8px">
                <label><input type="checkbox" id="chk-alarm" checked /> Alarm Active</label>
                <label><input type="checkbox" id="chk-voice" checked /> Voice Alert</label>
                <label><input type="checkbox" id="chk-beep" checked /> Beep Tone</label>
              </div>
            </div>
          </div>
        </section>

        <section class="stats-row">
          <div class="stat-tile">
            <div class="stat-k" id="stat-rms-k">True-RMS</div>
            <div class="stat-v tabular" id="stat-rms" data-testid="stat-rms">0.000 V</div>
          </div>
          <div class="stat-tile">
            <div class="stat-k">Session Min</div>
            <div class="stat-v tabular" id="stat-min" data-testid="stat-min">0.000 V</div>
          </div>
          <div class="stat-tile">
            <div class="stat-k">Session Max</div>
            <div class="stat-v tabular" id="stat-max" data-testid="stat-max">0.000 V</div>
          </div>
          <div class="stat-tile">
            <div class="stat-k">Rolling Avg</div>
            <div class="stat-v tabular" id="stat-avg" data-testid="stat-avg">0.000 V</div>
          </div>
          <div class="stat-tile">
            <div class="stat-k" id="stat-extra-k">Logged Samples</div>
            <div class="stat-v tabular" id="stat-extra-v" data-testid="stat-samples">0</div>
          </div>
        </section>

        <section class="card">
          <div class="chart-header">
            <div>
              <p class="section-label" style="margin-bottom:2px">Continuous Measurement Trend (Single Y-Axis)</p>
              <div class="legend-row" id="chart-legend">
                <span class="legend-item"><span class="swatch series-1"></span>Live Reading</span>
                <span class="legend-item" id="legend-rms"><span class="swatch series-2"></span>True-RMS Envelope</span>
              </div>
            </div>
            <div class="action-row">
              <button type="button" class="btn btn-active" id="btn-view-chart" data-testid="btn-view-chart">Trend Chart</button>
              <button type="button" class="btn" id="btn-view-table" data-testid="btn-view-table">Data Table</button>
              <button type="button" class="btn" id="btn-clear-log" data-testid="btn-clear-log">Clear Log</button>
            </div>
          </div>

          <div id="chart-container"></div>

          <div id="table-container" class="table-wrap" hidden>
            <table class="data-table">
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Mode / Range</th>
                  <th>Value</th>
                  <th>True-RMS</th>
                  <th>Raw</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody id="table-body" class="tabular"></tbody>
            </table>
          </div>
        </section>

        <footer class="footer-note">
          <span>PocketMeter DMM · Creative Guild Open-Source Project #72 (MIT License)</span>
          <span>108×52mm ESP32-C3 + ADS1115 16-bit · Strictly SELV 0–36V DC / 2A Max</span>
        </footer>
      </div>
    `;

    this.chart = new TrendChart(this.root.querySelector('#chart-container') as HTMLElement);
  }

  private bindEvents(): void {
    const q = <T extends HTMLElement>(sel: string): T => this.root.querySelector(sel) as T;

    q<HTMLSelectElement>('#preset-select').addEventListener('change', (e) => {
      const id = (e.target as HTMLSelectElement).value;
      const preset = this.simulator.setPreset(id);
      this.alarmCfg.lowThreshold = preset.defaultLow;
      this.alarmCfg.highThreshold = preset.defaultHigh;
      q<HTMLInputElement>('#input-low').value = preset.defaultLow !== null ? String(preset.defaultLow) : '';
      q<HTMLInputElement>('#input-high').value = preset.defaultHigh !== null ? String(preset.defaultHigh) : '';
      this.samples = [];
      // Generate 6 immediate frames so switching presets gives instant feedback
      const now = Date.now();
      for (let i = 0; i < 6; i++) {
        this.ingestFrame(this.simulator.nextFrame(now - (5 - i) * 200));
      }
    });

    this.root.querySelectorAll<HTMLButtonElement>('.mode-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const m = btn.dataset.mode as MeterMode;
        this.sendCommand({ cmd: 'set_mode', mode: m });
      });
    });

    q('#btn-hold').addEventListener('click', () => this.sendCommand({ cmd: 'toggle_hold' }));
    q('#btn-rel').addEventListener('click', () => this.sendCommand({ cmd: 'toggle_rel' }));
    q('#btn-reset').addEventListener('click', () => {
      this.sendCommand({ cmd: 'reset_stats' });
      this.samples = [];
      this.renderLatest();
    });

    let manualAuto = true;
    q('#btn-range').addEventListener('click', () => {
      manualAuto = !manualAuto;
      q('#btn-range').textContent = manualAuto ? 'AUTO Range' : 'MANUAL 36V';
      this.sendCommand({ cmd: 'set_range', auto: manualAuto, range_idx: 1 });
    });

    q('#btn-sim-toggle').addEventListener('click', () => {
      if (this.simTimer !== null) {
        this.stopSimulator();
        q('#btn-sim-toggle').textContent = 'Simulator: PAUSED';
      } else {
        this.source = 'simulator';
        this.startSimulator();
        q('#btn-sim-toggle').textContent = 'Simulator: ON';
      }
    });

    q('#btn-connect-serial').addEventListener('click', () => {
      void this.connectWebSerial();
    });

    q('#btn-export-csv').addEventListener('click', () => {
      const fn = triggerCsvDownload(this.samples);
      this.setStatusNotice(`Exported ${this.samples.length} samples to ${fn}`);
    });

    q('#btn-theme').addEventListener('click', () => {
      const html = document.documentElement;
      const isDark = html.getAttribute('data-theme') === 'dark';
      html.setAttribute('data-theme', isDark ? 'light' : 'dark');
      q('#btn-theme').textContent = isDark ? 'Dark Mode' : 'Light Mode';
    });

    const syncAlarmInputs = (): void => {
      const lowRaw = q<HTMLInputElement>('#input-low').value.trim();
      const highRaw = q<HTMLInputElement>('#input-high').value.trim();
      this.alarmCfg.lowThreshold = lowRaw === '' ? null : Number(lowRaw);
      this.alarmCfg.highThreshold = highRaw === '' ? null : Number(highRaw);
      this.alarmCfg.enabled = q<HTMLInputElement>('#chk-alarm').checked;
      this.alarmCfg.voiceEnabled = q<HTMLInputElement>('#chk-voice').checked;
      this.alarmCfg.beepEnabled = q<HTMLInputElement>('#chk-beep').checked;
      this.renderLatest();
    };
    ['#input-low', '#input-high', '#chk-alarm', '#chk-voice', '#chk-beep'].forEach((id) => {
      q(id).addEventListener('change', syncAlarmInputs);
    });

    q('#btn-view-chart').addEventListener('click', () => this.setViewMode('chart'));
    q('#btn-view-table').addEventListener('click', () => this.setViewMode('table'));
    q('#btn-clear-log').addEventListener('click', () => {
      this.samples = [];
      this.renderLatest();
    });
  }

  private setViewMode(mode: 'chart' | 'table'): void {
    this.viewMode = mode;
    const chartEl = this.root.querySelector('#chart-container') as HTMLElement;
    const tableEl = this.root.querySelector('#table-container') as HTMLElement;
    const bChart = this.root.querySelector('#btn-view-chart') as HTMLElement;
    const bTable = this.root.querySelector('#btn-view-table') as HTMLElement;
    chartEl.hidden = mode !== 'chart';
    tableEl.hidden = mode !== 'table';
    bChart.classList.toggle('btn-active', mode === 'chart');
    bTable.classList.toggle('btn-active', mode === 'table');
    this.renderLatest();
  }

  private setStatusNotice(text: string): void {
    this.statusNotice = text;
    const el = this.root.querySelector('[data-testid="source-status"]');
    if (el) el.textContent = text;
  }

  private sendCommand(cmd: HostCommand): void {
    if (this.source === 'serial' && this.serialWriter) {
      const bytes = new TextEncoder().encode(encodeHostCommand(cmd));
      void this.serialWriter.write(bytes);
      return;
    }
    if (cmd.cmd === 'set_mode') this.simulator.setMode(cmd.mode);
    if (cmd.cmd === 'set_range') this.simulator.setAutoRange(cmd.auto, cmd.range_idx);
    if (cmd.cmd === 'toggle_hold') this.simulator.toggleHold();
    if (cmd.cmd === 'toggle_rel') this.simulator.toggleRel();
    if (cmd.cmd === 'reset_stats') this.simulator.resetStats();
    this.ingestFrame(this.simulator.nextFrame());
  }

  private async connectWebSerial(): Promise<void> {
    const nav = navigator as Navigator & { serial?: { requestPort: () => Promise<WebSerialPort> } };
    if (!nav.serial) {
      this.setStatusNotice('WebSerial unavailable in this browser — staying in Offline Simulator Mode');
      return;
    }
    try {
      const port = await nav.serial.requestPort();
      await port.open({ baudRate: 115200 });
      this.stopSimulator();
      this.source = 'serial';
      this.serialPort = port;
      if (port.writable) {
        this.serialWriter = port.writable.getWriter();
      }
      this.setStatusNotice('Connected via WebSerial @ 115200 baud (NDJSON)');
      void this.readSerialLoop(port);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      this.setStatusNotice(`WebSerial cancelled (${msg}) — Offline Simulator active`);
    }
  }

  private async readSerialLoop(port: WebSerialPort): Promise<void> {
    if (!port.readable) return;
    const reader = port.readable.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    try {
      while (this.source === 'serial') {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        let nl = buffer.indexOf('\n');
        while (nl >= 0) {
          const line = buffer.slice(0, nl);
          buffer = buffer.slice(nl + 1);
          const frame = parseTelemetryLine(line);
          if (frame) this.ingestFrame(frame);
          nl = buffer.indexOf('\n');
        }
      }
    } finally {
      reader.releaseLock();
      if (this.serialPort) {
        await this.serialPort.close().catch(() => {});
        this.serialPort = null;
      }
    }
  }

  private startSimulator(): void {
    this.stopSimulator();
    this.simTimer = window.setInterval(() => {
      this.ingestFrame(this.simulator.nextFrame());
    }, 200);
  }

  private stopSimulator(): void {
    if (this.simTimer !== null) {
      window.clearInterval(this.simTimer);
      this.simTimer = null;
    }
  }

  private ingestFrame(frame: TelemetryFrame): void {
    const evalRes = evaluateAlarm(frame, this.alarmCfg);
    const spoken = this.notifier.notify(evalRes, frame.continuity, this.alarmCfg);
    if (spoken) {
      this.lastVoiceAnnouncement = spoken;
    }
    const sample: LoggedSample = {
      ...frame,
      alarm_state: evalRes.level,
    };
    this.samples.push(sample);
    if (this.samples.length > 2000) {
      this.samples.shift();
    }
    this.renderLatest(evalRes.message);
  }

  private renderLatest(alarmMessage?: string): void {
    const latest = this.samples[this.samples.length - 1];
    this.chart.update(this.samples, this.alarmCfg);

    const q = <T extends HTMLElement>(sel: string): T => this.root.querySelector(sel) as T;
    if (!latest) {
      q('#hero-value').textContent = '---';
      q('#stat-extra-v').textContent = '0';
      return;
    }

    const fmt = formatReading(latest.value, latest.unit, latest.overload);
    q('#hero-value').textContent = fmt.text;
    q('#hero-unit').textContent = fmt.displayUnit;

    q('#pill-mode').textContent = latest.mode;
    q('#pill-range').textContent = `${latest.auto_range ? 'AUTO' : 'MAN'} · ${latest.range}`;
    q('#pill-hold').hidden = !latest.hold;
    q('#pill-rel').hidden = !latest.rel;
    q('#pill-cont').hidden = !latest.continuity;
    q('#pill-batt').textContent = `BAT ${latest.batt_pct}%`;

    this.root.querySelectorAll<HTMLButtonElement>('.mode-btn').forEach((b) => {
      b.classList.toggle('btn-active', b.dataset.mode === latest.mode);
    });
    q('#btn-hold').classList.toggle('btn-active', latest.hold);
    q('#btn-rel').classList.toggle('btn-active', latest.rel);

    // Bargraph scale by active range
    let fs = 36.0;
    if (latest.range === '3.3V') fs = 3.3;
    else if (latest.range === '200mA') fs = 0.2;
    else if (latest.range === '2A') fs = 2.0;
    else if (latest.range === '20k') fs = 20000;
    else if (latest.range === 'DIODE') fs = 3.0;
    else if (latest.range === '100kHz') fs = 2000;
    const pct = latest.overload ? 100 : Math.min(100, Math.max(0, (Math.abs(latest.value) / fs) * 100));
    q('#bargraph-fill').style.width = `${pct.toFixed(1)}%`;
    q('#bargraph-max').textContent = latest.range;

    // Alarm card & banner
    const card = q('#readout-card');
    card.classList.remove('alarm-selv', 'alarm-high', 'alarm-low');
    if (latest.alarm_state !== 'ok') {
      card.classList.add(`alarm-${latest.alarm_state}`);
    }
    const banner = q('#alert-banner');
    banner.className = `alert-banner status-${latest.alarm_state}`;
    const evalNow = alarmMessage ?? evaluateAlarm(latest, this.alarmCfg).message;
    const icon = latest.alarm_state === 'ok' ? '✓' : '⚠';
    q('#alert-text').textContent = `${icon} ${evalNow}`;
    q('#voice-badge').textContent = this.lastVoiceAnnouncement ? `Voice: "${this.lastVoiceAnnouncement}"` : '';

    // Stats row & contextual legend (per dataviz: hide legend when only 1 series is plotted)
    const showRmsLegend = latest.mode === 'DCV' || latest.mode === 'ACV';
    q('#chart-legend').hidden = !showRmsLegend;

    const unitDisp = fmt.displayUnit;
    const valid = this.samples.filter((s) => !s.overload);
    const avg = valid.length ? valid.reduce((a, b) => a + b.value, 0) / valid.length : 0;
    if (latest.mode === 'PWM') {
      const periodMs = latest.freq_hz > 0 ? 1000 / latest.freq_hz : 0;
      q('#stat-rms-k').textContent = 'Pulse Period';
      q('#stat-rms').textContent = `${periodMs.toFixed(3)} ms`;
    } else {
      q('#stat-rms-k').textContent = 'True-RMS';
      q('#stat-rms').textContent = `${formatReading(latest.rms, latest.unit, false).text} ${unitDisp}`;
    }
    q('#stat-min').textContent = `${formatReading(latest.min, latest.unit, false).text} ${unitDisp}`;
    q('#stat-max').textContent = `${formatReading(latest.max, latest.unit, false).text} ${unitDisp}`;
    q('#stat-avg').textContent = `${formatReading(avg, latest.unit, false).text} ${unitDisp}`;

    if (latest.mode === 'PWM') {
      q('#stat-extra-k').textContent = 'PWM Duty Cycle';
      q('#stat-extra-v').textContent = `${latest.duty_pct.toFixed(1)}%`;
    } else {
      q('#stat-extra-k').textContent = 'Logged Samples';
      q('#stat-extra-v').textContent = String(this.samples.length);
    }

    if (this.viewMode === 'table') {
      const tbody = q('#table-body');
      const rows = this.samples
        .slice(-30)
        .reverse()
        .map((s) => {
          const ts = new Date(s.received_at).toLocaleTimeString([], { hour12: false });
          const u = s.unit === 'Ohm' ? 'Ω' : s.unit;
          return `<tr>
            <td>${ts}</td>
            <td>${s.mode} · ${s.range}</td>
            <td>${s.overload ? 'OL' : `${s.value.toFixed(3)} ${u}`}</td>
            <td>${s.rms.toFixed(3)} ${u}</td>
            <td>${s.raw.toFixed(3)} ${u}</td>
            <td>${s.alarm_state.toUpperCase()}</td>
          </tr>`;
        })
        .join('');
      tbody.innerHTML = rows;
    }
  }
}
