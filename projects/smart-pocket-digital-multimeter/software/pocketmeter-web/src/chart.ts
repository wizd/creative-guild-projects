import type { AlarmConfig, LoggedSample } from './types';

export class TrendChart {
  private container: HTMLElement;
  private svg: SVGSVGElement;
  private tooltip: HTMLDivElement;
  private samples: LoggedSample[] = [];
  private alarmCfg: AlarmConfig = {
    enabled: true,
    lowThreshold: null,
    highThreshold: null,
    voiceEnabled: false,
    beepEnabled: false,
  };
  private hoverIdx: number | null = null;

  private readonly width = 860;
  private readonly height = 270;
  private readonly pad = { top: 20, right: 74, bottom: 32, left: 60 };

  constructor(container: HTMLElement) {
    this.container = container;
    this.container.classList.add('chart-stage');
    this.svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    this.svg.setAttribute('viewBox', `0 0 ${this.width} ${this.height}`);
    this.svg.setAttribute('class', 'trend-svg');
    this.svg.setAttribute('role', 'img');
    this.svg.setAttribute('aria-label', 'Live PocketMeter DMM measurement trend line chart');

    this.tooltip = document.createElement('div');
    this.tooltip.className = 'chart-tooltip';
    this.tooltip.hidden = true;

    this.container.innerHTML = '';
    this.container.appendChild(this.svg);
    this.container.appendChild(this.tooltip);

    this.svg.addEventListener('pointermove', (e) => this.onPointerMove(e));
    this.svg.addEventListener('pointerleave', () => {
      this.hoverIdx = null;
      this.tooltip.hidden = true;
      this.render();
    });
  }

  update(samples: LoggedSample[], alarmCfg: AlarmConfig): void {
    this.samples = samples.slice(-120);
    this.alarmCfg = alarmCfg;
    this.render();
  }

  private onPointerMove(e: PointerEvent): void {
    if (this.samples.length < 2) return;
    const rect = this.svg.getBoundingClientRect();
    const scaleX = this.width / rect.width;
    const mx = (e.clientX - rect.left) * scaleX;
    const plotW = this.width - this.pad.left - this.pad.right;
    const frac = Math.min(1, Math.max(0, (mx - this.pad.left) / plotW));
    this.hoverIdx = Math.round(frac * (this.samples.length - 1));
    this.render();

    const s = this.samples[this.hoverIdx];
    if (!s) return;
    const unit = s.unit === 'Ohm' ? 'Ω' : s.unit;
    const timeStr = new Date(s.received_at).toLocaleTimeString([], {
      hour12: false,
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
    this.tooltip.innerHTML = `
      <div class="tt-head">${timeStr} · ${s.mode} (${s.range})</div>
      <div class="tt-row"><span class="tt-dot series-1"></span><span>Value</span><strong>${s.overload ? 'OL' : `${s.value.toFixed(3)} ${unit}`}</strong></div>
      <div class="tt-row"><span class="tt-dot series-2"></span><span>RMS</span><strong>${s.rms.toFixed(3)} ${unit}</strong></div>
      <div class="tt-row"><span>Status</span><strong>${s.alarm_state.toUpperCase()}</strong></div>
    `;
    this.tooltip.hidden = false;
    const leftPct = ((this.pad.left + frac * plotW) / this.width) * 100;
    this.tooltip.style.left = leftPct > 68 ? `calc(${leftPct}% - 178px)` : `calc(${leftPct}% + 14px)`;
    this.tooltip.style.top = '18px';
  }

  private render(): void {
    const plotW = this.width - this.pad.left - this.pad.right;
    const plotH = this.height - this.pad.top - this.pad.bottom;

    if (this.samples.length === 0) {
      this.svg.innerHTML = `<text x="${this.width / 2}" y="${this.height / 2}" text-anchor="middle" fill="var(--text-muted)" font-size="13">Waiting for samples...</text>`;
      return;
    }

    const mode = this.samples[this.samples.length - 1].mode;
    const showRmsSeries = mode === 'DCV' || mode === 'ACV';

    const finiteVals = this.samples.filter((s) => !s.overload).map((s) => s.value);
    const rmsVals = showRmsSeries ? this.samples.filter((s) => !s.overload).map((s) => s.rms) : [];
    const allVals = [...finiteVals, ...rmsVals];
    if (this.alarmCfg.enabled && this.alarmCfg.highThreshold !== null && Number.isFinite(this.alarmCfg.highThreshold)) {
      allVals.push(this.alarmCfg.highThreshold);
    }
    if (this.alarmCfg.enabled && this.alarmCfg.lowThreshold !== null && Number.isFinite(this.alarmCfg.lowThreshold)) {
      allVals.push(this.alarmCfg.lowThreshold);
    }

    let minY = allVals.length ? Math.min(...allVals) : 0;
    let maxY = allVals.length ? Math.max(...allVals) : 5;
    if (Math.abs(maxY - minY) < 0.02) {
      minY -= 0.25;
      maxY += 0.25;
    } else {
      const margin = (maxY - minY) * 0.14;
      minY -= margin;
      maxY += margin;
    }
    if ((mode === 'PWM' || mode === 'OHM' || mode === 'CONT' || mode === 'DIODE') && minY < 0) {
      minY = 0;
    }

    const xFor = (i: number): number =>
      this.samples.length === 1 ? this.pad.left + plotW : this.pad.left + (i / (this.samples.length - 1)) * plotW;
    const yFor = (v: number): number =>
      this.pad.top + (1 - (v - minY) / (maxY - minY)) * plotH;

    const unit = this.samples[this.samples.length - 1].unit === 'Ohm' ? 'Ω' : this.samples[this.samples.length - 1].unit;
    const parts: string[] = [];

    // Hairline horizontal gridlines (5 ticks)
    for (let i = 0; i <= 4; i++) {
      const frac = i / 4;
      const val = maxY - frac * (maxY - minY);
      const y = this.pad.top + frac * plotH;
      parts.push(
        `<line x1="${this.pad.left}" y1="${y.toFixed(1)}" x2="${this.width - this.pad.right}" y2="${y.toFixed(1)}" stroke="${i === 4 ? 'var(--axis-base)' : 'var(--gridline)'}" stroke-width="1" />`,
      );
      parts.push(
        `<text x="${this.pad.left - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" fill="var(--text-muted)" font-size="11" class="tabular">${val.toFixed(Math.abs(maxY) >= 100 ? 0 : 2)}</text>`,
      );
    }

    // Threshold dashed reference lines (using status tokens paired with direct text labels)
    if (this.alarmCfg.enabled && this.alarmCfg.highThreshold !== null && Number.isFinite(this.alarmCfg.highThreshold)) {
      const yh = yFor(this.alarmCfg.highThreshold);
      if (yh >= this.pad.top && yh <= this.pad.top + plotH) {
        parts.push(
          `<line x1="${this.pad.left}" y1="${yh.toFixed(1)}" x2="${this.width - this.pad.right}" y2="${yh.toFixed(1)}" stroke="var(--status-critical)" stroke-width="1.25" stroke-dasharray="5 4" />`,
          `<text x="${this.width - this.pad.right + 6}" y="${(yh + 3).toFixed(1)}" fill="var(--text-secondary)" font-size="10" class="tabular">HI ${this.alarmCfg.highThreshold}</text>`,
        );
      }
    }
    if (this.alarmCfg.enabled && this.alarmCfg.lowThreshold !== null && Number.isFinite(this.alarmCfg.lowThreshold)) {
      const yl = yFor(this.alarmCfg.lowThreshold);
      if (yl >= this.pad.top && yl <= this.pad.top + plotH) {
        parts.push(
          `<line x1="${this.pad.left}" y1="${yl.toFixed(1)}" x2="${this.width - this.pad.right}" y2="${yl.toFixed(1)}" stroke="var(--status-warning)" stroke-width="1.25" stroke-dasharray="5 4" />`,
          `<text x="${this.width - this.pad.right + 6}" y="${(yl + 3).toFixed(1)}" fill="var(--text-secondary)" font-size="10" class="tabular">LO ${this.alarmCfg.lowThreshold}</text>`,
        );
      }
    }

    // Build polyline paths (2px lines per dataviz mark spec)
    const valPts: string[] = [];
    const rmsPts: string[] = [];
    for (let i = 0; i < this.samples.length; i++) {
      const s = this.samples[i];
      const clampedV = Math.min(maxY, Math.max(minY, s.overload ? maxY : s.value));
      const clampedR = Math.min(maxY, Math.max(minY, s.overload ? maxY : s.rms));
      valPts.push(`${xFor(i).toFixed(1)},${yFor(clampedV).toFixed(1)}`);
      rmsPts.push(`${xFor(i).toFixed(1)},${yFor(clampedR).toFixed(1)}`);
    }

    // Series 2 (True-RMS dashed reference envelope only for DCV/ACV)
    if (showRmsSeries) {
      parts.push(
        `<polyline fill="none" stroke="var(--series-2)" stroke-width="1.5" stroke-dasharray="4 3" opacity="0.85" points="${rmsPts.join(' ')}" />`,
      );
    }

    // Series 1 (Primary Live Reading — 2px solid line)
    parts.push(
      `<polyline fill="none" stroke="var(--series-1)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" points="${valPts.join(' ')}" />`,
    );

    // Highlight alarm breach points (>=8px marker with 2px surface ring)
    for (let i = 0; i < this.samples.length; i++) {
      const s = this.samples[i];
      if (s.alarm_state !== 'ok') {
        const cx = xFor(i);
        const cy = yFor(Math.min(maxY, Math.max(minY, s.overload ? maxY : s.value)));
        const col = s.alarm_state === 'low' ? 'var(--status-warning)' : 'var(--status-critical)';
        parts.push(
          `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="4.5" fill="${col}" stroke="var(--surface-1)" stroke-width="2" />`,
        );
      }
    }

    // Direct endpoint label for latest sample (ink token, never series color)
    const last = this.samples[this.samples.length - 1];
    const lx = xFor(this.samples.length - 1);
    const ly = yFor(Math.min(maxY, Math.max(minY, last.overload ? maxY : last.value)));
    parts.push(
      `<circle cx="${lx.toFixed(1)}" cy="${ly.toFixed(1)}" r="4" fill="var(--series-1)" stroke="var(--surface-1)" stroke-width="2" />`,
      `<text x="${(lx + 8).toFixed(1)}" y="${(ly + 4).toFixed(1)}" fill="var(--text-primary)" font-size="11" font-weight="600" class="tabular">${last.overload ? 'OL' : `${last.value.toFixed(2)} ${unit}`}</text>`,
    );

    // X-axis relative time labels
    const xTicks = [0, Math.floor((this.samples.length - 1) / 2), this.samples.length - 1];
    const uniqueTicks = [...new Set(xTicks)];
    for (const ti of uniqueTicks) {
      const s = this.samples[ti];
      const lbl = new Date(s.received_at).toLocaleTimeString([], {
        hour12: false,
        minute: '2-digit',
        second: '2-digit',
      });
      parts.push(
        `<text x="${xFor(ti).toFixed(1)}" y="${this.height - 8}" text-anchor="middle" fill="var(--text-muted)" font-size="10.5" class="tabular">${lbl}</text>`,
      );
    }

    // Hover crosshair
    if (this.hoverIdx !== null && this.samples[this.hoverIdx]) {
      const hx = xFor(this.hoverIdx);
      const hs = this.samples[this.hoverIdx];
      const hy = yFor(Math.min(maxY, Math.max(minY, hs.overload ? maxY : hs.value)));
      parts.push(
        `<line x1="${hx.toFixed(1)}" y1="${this.pad.top}" x2="${hx.toFixed(1)}" y2="${this.pad.top + plotH}" stroke="var(--text-muted)" stroke-width="1" stroke-dasharray="3 3" />`,
        `<circle cx="${hx.toFixed(1)}" cy="${hy.toFixed(1)}" r="5" fill="var(--series-1)" stroke="var(--surface-1)" stroke-width="2" />`,
      );
    }

    this.svg.innerHTML = parts.join('');
  }
}
