/**
 * AutoScan OBD2 — Main Automotive HUD & Diagnostic Console Controller
 */

import { DTC_DATABASE, lookupDtc, type DtcEntry } from '../obd/dtcDatabase.ts';
import { checkMode04Safety, decodeMode01Response, decodeMode03Response, type PidSample } from '../obd/protocol.ts';
import {
  OfflineSimulatorTransport,
  WebBluetoothTransport,
  WifiBridgeTransport,
  type ObdTransport,
  type SimScenario,
  type TransportMode,
} from '../obd/transport.ts';
import { TripLogger } from '../obd/tripLogger.ts';
import { renderRadialGauge, renderSingleAxisTrend } from './gauges.ts';

type ActiveTab = 'hud' | 'encyclopedia' | 'table';

interface TermLogItem {
  dir: 'tx' | 'rx' | 'err';
  text: string;
}

export class AutoScanApp {
  private readonly root: HTMLElement;
  private readonly sim = new OfflineSimulatorTransport();
  private readonly ble = new WebBluetoothTransport();
  private readonly wifi = new WifiBridgeTransport();
  private readonly logger = new TripLogger(1800);

  private transport: ObdTransport = this.sim;
  private activeTab: ActiveTab = 'hud';
  private pollTimer: number | null = null;
  private activeDtcs: string[] = [];
  private termLog: TermLogItem[] = [];
  private noticeText = '离线行车模拟模式已就绪（支持一键切换 WebBLE / Wi-Fi 连接真实 AutoScan OBD2 硬件）';
  private noticeIsError = false;
  private canBlink = false;
  private searchQuery = '';
  private showClearModal = false;
  private koeoChecked = false;
  private currentSample: PidSample = this.sim.getLatestSample();

  constructor(root: HTMLElement) {
    this.root = root;
  }

  async start(): Promise<void> {
    await this.sim.connect();
    await this.initSession();
    // Seed initial history so trend charts render cleanly immediately
    for (let i = 0; i < 14; i += 1) {
      const s = this.sim.stepPhysics();
      this.logger.record(s);
      this.currentSample = s;
    }
    await this.scanDtcs();
    this.render();
    this.startPolling();
  }

  private async initSession(): Promise<void> {
    const initCmds = ['ATZ', 'ATE0', 'ATSP6', 'ATDP', 'ATRV'];
    for (const c of initCmds) {
      await this.runCommand(c, false);
    }
  }

  private startPolling(): void {
    if (this.pollTimer !== null) window.clearInterval(this.pollTimer);
    this.pollTimer = window.setInterval(() => {
      void this.pollTick();
    }, 1000);
  }

  private async pollTick(): Promise<void> {
    if (!this.transport.isConnected()) return;
    if (this.transport === this.sim) {
      this.currentSample = this.sim.stepPhysics();
      this.logger.record(this.currentSample);
      this.canBlink = !this.canBlink;
      this.updateLiveDom();
      return;
    }

    // Live hardware Mode 01 polling over BLE/Wi-Fi
    try {
      const next: PidSample = { ...this.currentSample, timestamp: Date.now() };
      const pidMap: Array<[string, keyof PidSample]> = [
        ['010C', 'rpm'],
        ['010D', 'speedKmh'],
        ['0105', 'coolantC'],
        ['0111', 'throttlePct'],
        ['010B', 'mapKpa'],
        ['0106', 'stftPct'],
        ['0104', 'engineLoadPct'],
        ['0142', 'batteryV'],
      ];
      for (const [cmd, key] of pidMap) {
        const resp = await this.transport.sendCommand(cmd);
        const decoded = decodeMode01Response(resp);
        if (decoded) {
          next[key] = decoded.value as never;
        }
      }
      this.currentSample = next;
      this.logger.record(next);
      this.canBlink = !this.canBlink;
      this.updateLiveDom();
    } catch (err) {
      this.noticeIsError = true;
      this.noticeText = err instanceof Error ? err.message : String(err);
      this.render();
    }
  }

  private async runCommand(cmd: string, rerender = true): Promise<string> {
    this.termLog.push({ dir: 'tx', text: `> ${cmd}` });
    try {
      const resp = await this.transport.sendCommand(cmd);
      const isErr = resp.startsWith('ERR') || resp === '?' || resp === 'NO DATA';
      this.termLog.push({ dir: isErr ? 'err' : 'rx', text: resp });
      if (this.termLog.length > 80) this.termLog = this.termLog.slice(-80);
      if (rerender) this.render();
      return resp;
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      this.termLog.push({ dir: 'err', text: `ERROR: ${msg}` });
      if (rerender) this.render();
      return `ERROR: ${msg}`;
    }
  }

  private async scanDtcs(): Promise<void> {
    const resp = await this.runCommand('03', false);
    this.activeDtcs = decodeMode03Response(resp);
    this.noticeIsError = false;
    this.noticeText =
      this.activeDtcs.length > 0
        ? `Mode 03 扫描完成：检出 ${this.activeDtcs.length} 条存储故障码 (${this.activeDtcs.join(', ')})`
        : 'Mode 03 扫描完成：未检出任何故障码 (0 DTCs · 系统正常)';
    this.render();
  }

  private async switchTransport(mode: TransportMode): Promise<void> {
    await this.transport.disconnect();
    if (mode === 'simulator') {
      this.transport = this.sim;
      await this.sim.connect();
      this.noticeIsError = false;
      this.noticeText = '已切换至内置离线行车模拟模式（无需真车即可体验全套 OBD-II 诊断）。';
      await this.initSession();
      await this.scanDtcs();
      this.render();
      return;
    }

    this.transport = mode === 'webble' ? this.ble : this.wifi;
    try {
      await this.transport.connect();
      this.noticeIsError = false;
      this.noticeText = `已通过 ${this.transport.label} 连接 AutoScan OBD2 硬件。`;
      await this.initSession();
      await this.scanDtcs();
    } catch (err) {
      // Fallback gracefully to offline simulator so HUD remains usable
      this.noticeIsError = true;
      this.noticeText = `${err instanceof Error ? err.message : String(err)} — 已自动保持离线模拟模式可用。`;
      this.transport = this.sim;
      await this.sim.connect();
    }
    this.render();
  }

  private async executeClearDtcs(): Promise<void> {
    const check = checkMode04Safety(this.currentSample.rpm, this.currentSample.speedKmh, this.koeoChecked);
    if (!check.allowed) {
      this.noticeIsError = true;
      this.noticeText = check.reasonZh;
      this.render();
      return;
    }
    await this.runCommand('ATSAFE1', false);
    const resp = await this.runCommand('04', false);
    if (resp.includes('44')) {
      this.activeDtcs = [];
      this.showClearModal = false;
      this.koeoChecked = false;
      this.noticeIsError = false;
      this.noticeText = 'Mode 04 清除成功 (ECU 回复 44)：故障码已清空，MIL 故障灯已复位。';
    } else {
      this.noticeIsError = true;
      this.noticeText = `Mode 04 清码被拒绝：${resp}`;
    }
    this.render();
  }

  private downloadFile(filename: string, content: string, mime: string): void {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  private updateLiveDom(): void {
    // Only re-render lightweight HUD panels when on HUD tab and modal closed
    if (this.activeTab === 'hud' && !this.showClearModal) {
      const gaugesEl = this.root.querySelector('[data-region="gauges"]');
      const pidsEl = this.root.querySelector('[data-region="pids"]');
      const trendsEl = this.root.querySelector('[data-region="trends"]');
      const canLed = this.root.querySelector('[data-led="can"]');
      const sampleBadge = this.root.querySelector('[data-trip-count]');
      if (gaugesEl) gaugesEl.innerHTML = this.renderGaugesHtml();
      if (pidsEl) pidsEl.innerHTML = this.renderPidStripHtml();
      if (trendsEl) {
        trendsEl.innerHTML = this.renderTrendsHtml();
        this.bindTrendHover();
      }
      if (canLed) canLed.classList.toggle('can-on', this.canBlink);
      if (sampleBadge) sampleBadge.textContent = `${this.logger.getSamples().length} 采样点`;
    }
  }

  private renderGaugesHtml(): string {
    const s = this.currentSample;
    return [
      renderRadialGauge({
        id: 'rpm',
        labelZh: '发动机转速',
        labelEn: 'Engine RPM (010C)',
        value: s.rpm,
        min: 0,
        max: 8000,
        unit: 'RPM',
        accentColor: '#2A9FD6',
        warnThreshold: 6500,
        ticks: [0, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000],
      }),
      renderRadialGauge({
        id: 'coolant',
        labelZh: '冷却液水温',
        labelEn: 'Coolant Temp (0105)',
        value: s.coolantC,
        min: 40,
        max: 130,
        unit: '°C',
        accentColor: '#D47030',
        warnThreshold: 105,
        ticks: [40, 60, 80, 100, 120],
      }),
      renderRadialGauge({
        id: 'battery',
        labelZh: '电瓶电压',
        labelEn: 'Battery VBAT (ADC/0142)',
        value: s.batteryV,
        min: 10,
        max: 16,
        unit: 'V',
        accentColor: '#26A67D',
        warnThreshold: 15.2,
        lowWarnThreshold: 11.8,
        decimals: 2,
        ticks: [10, 11, 12, 13, 14, 15, 16],
      }),
    ].join('');
  }

  private renderPidStripHtml(): string {
    const s = this.currentSample;
    const tiles = [
      { label: '实时车速 Speed', pid: '010D', val: `${s.speedKmh}`, unit: 'km/h' },
      { label: '节气门 Throttle', pid: '0111', val: `${s.throttlePct.toFixed(1)}`, unit: '%' },
      { label: '进气压力 MAP', pid: '010B', val: `${s.mapKpa}`, unit: 'kPa' },
      { label: '短期燃油修正 STFT', pid: '0106', val: `${s.stftPct >= 0 ? '+' : ''}${s.stftPct.toFixed(1)}`, unit: '%' },
      { label: '发动机负荷 Load', pid: '0104', val: `${s.engineLoadPct.toFixed(1)}`, unit: '%' },
      { label: '进气温度 IAT', pid: '010F', val: `${s.iatC}`, unit: '°C' },
    ];
    return tiles
      .map(
        (t) => `
      <div class="pid-tile">
        <div class="pid-label"><span>${t.label}</span><span class="pid-code">${t.pid}</span></div>
        <div class="pid-value">${t.val}<span class="pid-unit">${t.unit}</span></div>
      </div>`
      )
      .join('');
  }

  private renderTrendsHtml(): string {
    const recent = this.logger.getRecent(36);
    return [
      renderSingleAxisTrend({
        id: 'rpm-trend',
        title: '发动机转速趋势 Engine RPM (单轴)',
        unit: 'RPM',
        color: '#2A9FD6',
        values: recent.map((x) => x.rpm),
        yMin: 0,
        yMax: 5000,
      }),
      renderSingleAxisTrend({
        id: 'coolant-trend',
        title: '冷却液水温趋势 Coolant Temp (单轴)',
        unit: '°C',
        color: '#D47030',
        values: recent.map((x) => x.coolantC),
        yMin: 40,
        yMax: 120,
      }),
    ].join('');
  }

  private renderDtcCard(entry: DtcEntry): string {
    const sevMap = {
      critical: { cls: 'badge-crit', icon: '■', txt: '严重 CRITICAL' },
      warning: { cls: 'badge-warn', icon: '▲', txt: '警告 WARN' },
      info: { cls: 'badge-info', icon: '●', txt: '提示 INFO' },
    }[entry.severity];
    return `
      <div class="dtc-card" data-dtc-code="${entry.code}">
        <div class="dtc-card-top">
          <div>
            <span class="dtc-code">${entry.code}</span>
            <span class="status-pill badge-info" style="margin-left:6px">${entry.system}</span>
          </div>
          <span class="status-pill ${sevMap.cls}">${sevMap.icon} ${sevMap.txt}</span>
        </div>
        <div class="dtc-title-zh">${entry.titleZh}</div>
        <div class="dtc-title-en">${entry.titleEn}</div>
        <div class="dtc-meta"><strong>常见成因：</strong>${entry.causesZh}</div>
        <div class="dtc-meta"><strong>排查建议：</strong>${entry.adviceZh}</div>
      </div>
    `;
  }

  private renderClearModal(): string {
    if (!this.showClearModal) return '';
    const s = this.currentSample;
    const engineOff = s.rpm <= 50 && s.speedKmh <= 0.5;
    return `
      <div class="modal-backdrop" role="dialog" aria-modal="true" aria-label="Mode 04 清除故障码安全确认">
        <div class="modal-box">
          <h3>⚠ Mode 04 清除故障码 — 熄火通电 (KOEO) 安全确认</h3>
          <p style="font-size:13px;color:var(--ink-secondary);margin:0 0 10px">
            依据 SAE J1979 规范，清除 ECU 故障码（Mode 04）会同步重置冻结帧与排放就绪监测器。
            <strong>严禁在发动机运转或行车时清码</strong>，必须先熄火并保持钥匙处于 ON/ACC 通电状态（KOEO）。
          </p>
          <div class="notice-bar ${engineOff ? '' : 'error'}" style="margin-bottom:10px">
            <span>当前状态：RPM = <strong>${s.rpm}</strong> · 车速 = <strong>${s.speedKmh} km/h</strong> ${engineOff ? '（符合熄火通电要求）' : '（发动机运转中，已安全拦截！）'}</span>
            ${
              !engineOff && this.transport === this.sim
                ? `<button class="btn btn-sm" data-action="switch-koeo">模拟切换至熄火通电 (KOEO)</button>`
                : ''
            }
          </div>
          <label class="safety-check">
            <input type="checkbox" id="koeo-confirm-cb" ${this.koeoChecked ? 'checked' : ''} ${engineOff ? '' : 'disabled'} />
            <span>我已确认车辆已安全驻停、发动机已完全熄火且处于通电状态 (Ignition ON, Engine OFF)。</span>
          </label>
          <div class="modal-actions">
            <button class="btn" data-action="close-clear-modal">取消</button>
            <button class="btn btn-danger" data-action="confirm-clear-dtc" ${engineOff && this.koeoChecked ? '' : 'disabled'}>确认执行 Mode 04 清码</button>
          </div>
        </div>
      </div>
    `;
  }

  private render(): void {
    const mode = this.transport.mode;
    const scenario = this.sim.getScenario();
    const dtcEntries = this.activeDtcs.map((c) => lookupDtc(c));
    const stats = this.logger.getStats();

    const filteredEncyclopedia = DTC_DATABASE.filter((e) => {
      if (!this.searchQuery.trim()) return true;
      const q = this.searchQuery.trim().toLowerCase();
      return (
        e.code.toLowerCase().includes(q) ||
        e.titleZh.toLowerCase().includes(q) ||
        e.titleEn.toLowerCase().includes(q) ||
        e.causesZh.toLowerCase().includes(q)
      );
    });

    this.root.innerHTML = `
      <div class="app-shell">
        <header class="topbar">
          <div class="brand">
            <div class="brand-mark">OBD2</div>
            <div>
              <h1>AutoScan OBD2 <span style="font-size:12px;font-weight:500;color:var(--ink-secondary)">· MIT Open Hardware HUD</span></h1>
              <div class="brand-sub">ESP32-C3 TWAI · ISO 15765-4 CAN (500k/250k) · ELM327 v1.5 · BLE &amp; Wi-Fi</div>
            </div>
          </div>

          <div class="led-strip" aria-label="硬件三色状态指示灯">
            <span class="led-item"><span class="led-dot pwr-on"></span>PWR 3V3</span>
            <span class="led-item"><span class="led-dot ${this.canBlink ? 'can-on' : ''}" data-led="can"></span>CAN TX/RX</span>
            <span class="led-item"><span class="led-dot ${this.transport.isConnected() ? 'ble-on' : ''}"></span>BLE/Wi-Fi</span>
          </div>

          <div class="controls-bar">
            <select id="transport-select" aria-label="连接模式">
              <option value="simulator" ${mode === 'simulator' ? 'selected' : ''}>离线行车模拟 (Offline Sim)</option>
              <option value="webble" ${mode === 'webble' ? 'selected' : ''}>Web Bluetooth (BLE GATT)</option>
              <option value="wifi" ${mode === 'wifi' ? 'selected' : ''}>Wi-Fi 热点桥接 (WS/TCP:35000)</option>
            </select>
            ${
              mode === 'simulator'
                ? `<select id="scenario-select" aria-label="模拟工况">
                    <option value="city" ${scenario === 'city' ? 'selected' : ''}>工况：城市通勤 City</option>
                    <option value="highway" ${scenario === 'highway' ? 'selected' : ''}>工况：高速巡航 Highway</option>
                    <option value="koeo" ${scenario === 'koeo' ? 'selected' : ''}>工况：熄火通电 KOEO (可清码)</option>
                    <option value="faults" ${scenario === 'faults' ? 'selected' : ''}>工况：失火/过热故障模拟</option>
                  </select>`
                : ''
            }
            <button class="btn btn-primary" data-action="scan-dtc">扫描故障码 (Mode 03)</button>
            <button class="btn btn-danger" data-action="open-clear-modal">清除故障码 (Mode 04)</button>
          </div>
        </header>

        <div class="notice-bar ${this.noticeIsError ? 'error' : ''}" data-testid="status-notice">
          <span>${this.noticeText}</span>
          <div style="display:flex;align-items:center;gap:8px">
            <span style="color:var(--ink-secondary)" data-trip-count>${stats.count} 采样点</span>
            <button class="btn btn-sm" data-action="export-csv">导出行程 CSV</button>
            <button class="btn btn-sm" data-action="export-json">导出 JSON</button>
          </div>
        </div>

        <nav class="nav-tabs" role="tablist">
          <button class="tab-btn ${this.activeTab === 'hud' ? 'active' : ''}" data-tab="hud">实时行车 HUD 与故障诊断</button>
          <button class="tab-btn ${this.activeTab === 'encyclopedia' ? 'active' : ''}" data-tab="encyclopedia">P0xxx 故障码双语百科 (${DTC_DATABASE.length})</button>
          <button class="tab-btn ${this.activeTab === 'table' ? 'active' : ''}" data-tab="table">行程数据表与统计 (${stats.count})</button>
        </nav>

        ${
          this.activeTab === 'hud'
            ? `
          <section class="gauge-grid" data-region="gauges">${this.renderGaugesHtml()}</section>
          <section class="pid-strip" data-region="pids">${this.renderPidStripHtml()}</section>
          <section class="trend-grid" data-region="trends">${this.renderTrendsHtml()}</section>

          <section class="workspace-grid">
            <div class="panel-card">
              <div class="panel-header">
                <h2 class="panel-title">故障码诊断台 · Mode 03 Active DTCs (${dtcEntries.length})</h2>
                <span class="status-pill ${dtcEntries.length > 0 ? 'badge-crit' : 'badge-good'}">
                  ${dtcEntries.length > 0 ? `■ 检出 ${dtcEntries.length} 项故障` : '● 无故障码 MIL OFF'}
                </span>
              </div>
              <div class="dtc-list" data-testid="active-dtc-list">
                ${
                  dtcEntries.length > 0
                    ? dtcEntries.map((e) => this.renderDtcCard(e)).join('')
                    : `<div class="dtc-card" style="color:var(--ink-secondary)">当前 ECU 未存储任何故障码。可在右上角切换「故障模拟」或点击「扫描故障码」重新读取。</div>`
                }
              </div>
            </div>

            <div class="panel-card">
              <div class="panel-header">
                <h2 class="panel-title">ELM327 AT / ISO-TP 终端控制台</h2>
                <span class="status-pill badge-info">ISO 15765-4 · 500kbps</span>
              </div>
              <div class="terminal-log" data-testid="elm-terminal">
                ${this.termLog
                  .map((l) => `<div class="term-line-${l.dir}">${this.escapeHtml(l.text)}</div>`)
                  .join('')}
              </div>
              <form class="term-input-row" id="elm-form">
                <input type="text" id="elm-cmd-input" placeholder="输入 ATZ / ATRV / ATDP / 010C / 03 ..." autocomplete="off" />
                <button type="submit" class="btn btn-primary">发送</button>
              </form>
              <div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px">
                ${['ATRV', 'ATDP', '010C', '0105', '03']
                  .map((q) => `<button class="btn btn-sm" data-quick-cmd="${q}">${q}</button>`)
                  .join('')}
              </div>
            </div>
          </section>
        `
            : ''
        }

        ${
          this.activeTab === 'encyclopedia'
            ? `
          <section class="panel-card">
            <div class="panel-header">
              <h2 class="panel-title">SAE J2012 常见故障码中英双语百科 (P0xxx / C / B / U)</h2>
              <span style="font-size:12px;color:var(--ink-secondary)">共 ${filteredEncyclopedia.length} 条匹配</span>
            </div>
            <div class="search-row">
              <input type="text" id="dtc-search-input" value="${this.escapeHtml(this.searchQuery)}" placeholder="搜索故障码或关键词，例如 P0300 / 失火 / 氧传感器 / 过稀 / CAN ..." />
            </div>
            <div class="dtc-list" data-testid="encyclopedia-list">
              ${filteredEncyclopedia.map((e) => this.renderDtcCard(e)).join('')}
            </div>
          </section>
        `
            : ''
        }

        ${
          this.activeTab === 'table'
            ? `
          <section class="panel-card">
            <div class="panel-header">
              <h2 class="panel-title">行程遥测数据明细（可访问数据视图）</h2>
              <span style="font-size:12px;color:var(--ink-secondary)">峰值转速 ${stats.maxRpm} RPM · 最高车速 ${stats.maxSpeed} km/h · 最高水温 ${stats.maxCoolant} °C · 最低电压 ${stats.minBattery} V</span>
            </div>
            <div style="overflow-x:auto">
              <table class="data-table">
                <thead>
                  <tr>
                    <th>时间</th><th>RPM</th><th>车速 km/h</th><th>水温 °C</th><th>电瓶 V</th><th>节气门 %</th><th>MAP kPa</th><th>STFT %</th>
                  </tr>
                </thead>
                <tbody>
                  ${this.logger
                    .getRecent(20)
                    .slice()
                    .reverse()
                    .map(
                      (row) => `
                    <tr>
                      <td>${new Date(row.timestamp).toLocaleTimeString()}</td>
                      <td>${row.rpm}</td>
                      <td>${row.speedKmh}</td>
                      <td>${row.coolantC}</td>
                      <td>${row.batteryV.toFixed(2)}</td>
                      <td>${row.throttlePct.toFixed(1)}</td>
                      <td>${row.mapKpa}</td>
                      <td>${row.stftPct.toFixed(1)}</td>
                    </tr>`
                    )
                    .join('')}
                </tbody>
              </table>
            </div>
          </section>
        `
            : ''
        }
      </div>
      ${this.renderClearModal()}
    `;

    this.bindEvents();
    this.bindTrendHover();
  }

  private bindEvents(): void {
    this.root.querySelector('#transport-select')?.addEventListener('change', (ev) => {
      const val = (ev.target as HTMLSelectElement).value as TransportMode;
      void this.switchTransport(val);
    });

    this.root.querySelector('#scenario-select')?.addEventListener('change', (ev) => {
      const val = (ev.target as HTMLSelectElement).value as SimScenario;
      this.sim.setScenario(val);
      this.currentSample = this.sim.getLatestSample();
      this.logger.record(this.currentSample);
      if (val === 'faults') {
        void this.scanDtcs();
      } else {
        this.render();
      }
    });

    this.root.querySelectorAll('[data-tab]').forEach((el) => {
      el.addEventListener('click', () => {
        this.activeTab = el.getAttribute('data-tab') as ActiveTab;
        this.render();
      });
    });

    this.root.querySelector('[data-action="scan-dtc"]')?.addEventListener('click', () => {
      void this.scanDtcs();
    });

    this.root.querySelector('[data-action="open-clear-modal"]')?.addEventListener('click', () => {
      this.showClearModal = true;
      this.koeoChecked = false;
      this.render();
    });

    this.root.querySelector('[data-action="close-clear-modal"]')?.addEventListener('click', () => {
      this.showClearModal = false;
      this.render();
    });

    this.root.querySelector('[data-action="switch-koeo"]')?.addEventListener('click', () => {
      this.sim.setScenario('koeo');
      this.currentSample = this.sim.getLatestSample();
      this.render();
    });

    this.root.querySelector('#koeo-confirm-cb')?.addEventListener('change', (ev) => {
      this.koeoChecked = (ev.target as HTMLInputElement).checked;
      this.render();
    });

    this.root.querySelector('[data-action="confirm-clear-dtc"]')?.addEventListener('click', () => {
      void this.executeClearDtcs();
    });

    this.root.querySelector('[data-action="export-csv"]')?.addEventListener('click', () => {
      this.downloadFile(`autoscan-trip-${Date.now()}.csv`, this.logger.toCsv(), 'text/csv;charset=utf-8');
      this.noticeIsError = false;
      this.noticeText = `已导出行程 CSV 日志（共 ${this.logger.getSamples().length} 条采样记录）。`;
      this.render();
    });

    this.root.querySelector('[data-action="export-json"]')?.addEventListener('click', () => {
      this.downloadFile(
        `autoscan-trip-${Date.now()}.json`,
        this.logger.toJson(this.activeDtcs),
        'application/json;charset=utf-8'
      );
      this.noticeIsError = false;
      this.noticeText = `已导出行程 JSON 诊断包（含 ${this.activeDtcs.length} 条故障码与 ${this.logger.getSamples().length} 条采样）。`;
      this.render();
    });

    this.root.querySelector('#elm-form')?.addEventListener('submit', (ev) => {
      ev.preventDefault();
      const input = this.root.querySelector('#elm-cmd-input') as HTMLInputElement | null;
      const val = input?.value.trim() ?? '';
      if (val) {
        void this.runCommand(val, true);
      }
    });

    this.root.querySelectorAll('[data-quick-cmd]').forEach((el) => {
      el.addEventListener('click', () => {
        const cmd = el.getAttribute('data-quick-cmd') ?? '';
        if (cmd) void this.runCommand(cmd, true);
      });
    });

    const searchInput = this.root.querySelector('#dtc-search-input') as HTMLInputElement | null;
    searchInput?.addEventListener('input', (ev) => {
      this.searchQuery = (ev.target as HTMLInputElement).value;
      this.render();
      const nextInput = this.root.querySelector('#dtc-search-input') as HTMLInputElement | null;
      nextInput?.focus();
      nextInput?.setSelectionRange(this.searchQuery.length, this.searchQuery.length);
    });
  }

  private bindTrendHover(): void {
    this.root.querySelectorAll<HTMLElement>('[data-trend-wrap]').forEach((wrap) => {
      const svg = wrap.querySelector<SVGSVGElement>('svg');
      const crosshair = wrap.querySelector<SVGLineElement>('.trend-crosshair');
      const dot = wrap.querySelector<SVGCircleElement>('.trend-hover-dot');
      const tip = wrap.querySelector<HTMLElement>('.trend-tooltip');
      if (!svg || !crosshair || !dot || !tip) return;

      const values = (svg.dataset.values ?? '').split(',').map(Number).filter((n) => !Number.isNaN(n));
      const unit = svg.dataset.unit ?? '';
      const yMin = Number(svg.dataset.ymin ?? 0);
      const yMax = Number(svg.dataset.ymax ?? 100);
      const padL = 38;
      const padR = 12;
      const padT = 12;
      const padB = 22;
      const plotW = 420 - padL - padR;
      const plotH = 128 - padT - padB;

      svg.addEventListener('mousemove', (ev) => {
        if (values.length === 0) return;
        const rect = svg.getBoundingClientRect();
        const relX = ((ev.clientX - rect.left) / rect.width) * 420;
        const frac = Math.max(0, Math.min(1, (relX - padL) / plotW));
        const idx = Math.round(frac * (values.length - 1));
        const val = values[idx];
        const cx = padL + (values.length === 1 ? plotW : (idx / (values.length - 1)) * plotW);
        const clamped = Math.max(yMin, Math.min(yMax, val));
        const cy = padT + plotH - ((clamped - yMin) / (yMax - yMin)) * plotH;

        crosshair.setAttribute('x1', cx.toFixed(1));
        crosshair.setAttribute('x2', cx.toFixed(1));
        crosshair.style.display = 'block';
        dot.setAttribute('cx', cx.toFixed(1));
        dot.setAttribute('cy', cy.toFixed(1));
        dot.style.display = 'block';
        tip.textContent = `T-${values.length - 1 - idx}s · ${val.toFixed(unit === 'V' ? 2 : 0)} ${unit}`;
        tip.style.display = 'block';
      });

      svg.addEventListener('mouseleave', () => {
        crosshair.style.display = 'none';
        dot.style.display = 'none';
        tip.style.display = 'none';
      });
    });
  }

  private escapeHtml(s: string): string {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
}
