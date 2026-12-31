import type { TelemetrySample } from "./protocol.ts";

interface ChartTheme {
  surface: string;
  grid: string;
  baseline: string;
  muted: string;
  text: string;
  colorV: string;
  colorI: string;
  colorP: string;
}

interface SeriesConfig {
  canvas: HTMLCanvasElement;
  unit: string;
  decimals: number;
  minCeil: number;
  colorKey: "colorV" | "colorI" | "colorP";
  getValue: (s: TelemetrySample) => number;
  getRef?: (s: TelemetrySample) => number;
  fillArea?: boolean;
}

export class SynchronizedWaveformPlotter {
  private readonly stackEl: HTMLElement;
  private readonly tooltipEl: HTMLElement;
  private readonly configs: SeriesConfig[];
  private hoverRatio: number | null = null;
  private lastVisible: TelemetrySample[] = [];
  private windowSec = 30;

  constructor(
    stackEl: HTMLElement,
    tooltipEl: HTMLElement,
    canvases: { voltage: HTMLCanvasElement; current: HTMLCanvasElement; power: HTMLCanvasElement }
  ) {
    this.stackEl = stackEl;
    this.tooltipEl = tooltipEl;
    this.configs = [
      {
        canvas: canvases.voltage,
        unit: "V",
        decimals: 2,
        minCeil: 6,
        colorKey: "colorV",
        getValue: (s) => s.vOutV,
        getRef: (s) => s.vSetV,
      },
      {
        canvas: canvases.current,
        unit: "A",
        decimals: 2,
        minCeil: 1.5,
        colorKey: "colorI",
        getValue: (s) => s.iOutA,
        getRef: (s) => s.iSetA,
      },
      {
        canvas: canvases.power,
        unit: "W",
        decimals: 1,
        minCeil: 10,
        colorKey: "colorP",
        getValue: (s) => s.pOutW,
        fillArea: true,
      },
    ];

    for (const cfg of this.configs) {
      cfg.canvas.addEventListener("pointermove", (ev) => this.handlePointerMove(ev, cfg.canvas));
      cfg.canvas.addEventListener("pointerleave", () => {
        this.hoverRatio = null;
        this.tooltipEl.classList.add("hidden");
      });
    }
  }

  setWindowSeconds(sec: number): void {
    this.windowSec = sec;
  }

  private readTheme(): ChartTheme {
    const cs = getComputedStyle(this.stackEl);
    return {
      surface: cs.getPropertyValue("--surface-1").trim() || "#1a1a19",
      grid: cs.getPropertyValue("--gridline").trim() || "#2c2c2a",
      baseline: cs.getPropertyValue("--baseline").trim() || "#383835",
      muted: cs.getPropertyValue("--text-muted").trim() || "#898781",
      text: cs.getPropertyValue("--text-primary").trim() || "#f0efec",
      colorV: cs.getPropertyValue("--series-v").trim() || "#3987e5",
      colorI: cs.getPropertyValue("--series-i").trim() || "#d95926",
      colorP: cs.getPropertyValue("--series-p").trim() || "#199e70",
    };
  }

  private handlePointerMove(ev: PointerEvent, canvas: HTMLCanvasElement): void {
    const rect = canvas.getBoundingClientRect();
    const padL = 48;
    const padR = 16;
    const plotW = Math.max(1, rect.width - padL - padR);
    const rx = (ev.clientX - rect.left - padL) / plotW;
    if (rx < 0 || rx > 1 || this.lastVisible.length === 0) {
      this.hoverRatio = null;
      this.tooltipEl.classList.add("hidden");
      return;
    }
    this.hoverRatio = rx;

    const sample = this.sampleAtRatio(rx);
    if (!sample) {
      this.tooltipEl.classList.add("hidden");
      return;
    }

    const stackRect = this.stackEl.getBoundingClientRect();
    const left = Math.min(stackRect.width - 196, Math.max(12, ev.clientX - stackRect.left + 14));
    const top = Math.max(8, ev.clientY - stackRect.top - 18);

    this.tooltipEl.style.left = `${left}px`;
    this.tooltipEl.style.top = `${top}px`;
    this.tooltipEl.innerHTML = `
      <div><strong>t = ${(sample.timestampMs / 1000).toFixed(2)} s</strong> · ${sample.mode}</div>
      <div>Voltage: <strong>${sample.vOutV.toFixed(3)} V</strong> (set ${sample.vSetV.toFixed(2)} V)</div>
      <div>Current: <strong>${sample.iOutA.toFixed(3)} A</strong> (lim ${sample.iSetA.toFixed(2)} A)</div>
      <div>Power: <strong>${sample.pOutW.toFixed(2)} W</strong> · ${sample.tempC.toFixed(1)} °C</div>
    `;
    this.tooltipEl.classList.remove("hidden");
  }

  private sampleAtRatio(ratio: number): TelemetrySample | null {
    if (this.lastVisible.length === 0) return null;
    const latestTs = this.lastVisible[this.lastVisible.length - 1].timestampMs;
    const minTs = latestTs - this.windowSec * 1000;
    const targetTs = minTs + ratio * this.windowSec * 1000;

    let best = this.lastVisible[0];
    let bestDiff = Math.abs(best.timestampMs - targetTs);
    for (let i = 1; i < this.lastVisible.length; i++) {
      const diff = Math.abs(this.lastVisible[i].timestampMs - targetTs);
      if (diff < bestDiff) {
        best = this.lastVisible[i];
        bestDiff = diff;
      }
    }
    return best;
  }

  render(samples: readonly TelemetrySample[]): void {
    const theme = this.readTheme();
    const latestTs = samples.length > 0 ? samples[samples.length - 1].timestampMs : 0;
    const minTs = latestTs - this.windowSec * 1000;
    const visible = samples.filter((s) => s.timestampMs >= minTs);
    this.lastVisible = visible;

    for (const cfg of this.configs) {
      this.renderSingleChart(cfg, visible, minTs, latestTs, theme);
    }
  }

  private renderSingleChart(
    cfg: SeriesConfig,
    visible: readonly TelemetrySample[],
    minTs: number,
    latestTs: number,
    theme: ChartTheme
  ): void {
    const canvas = cfg.canvas;
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 10 || rect.height < 10) return;

    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const targetW = Math.round(rect.width * dpr);
    const targetH = Math.round(rect.height * dpr);
    if (canvas.width !== targetW || canvas.height !== targetH) {
      canvas.width = targetW;
      canvas.height = targetH;
    }

    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const w = rect.width;
    const h = rect.height;
    const padL = 48;
    const padR = 16;
    const padT = 10;
    const padB = 22;
    const plotW = Math.max(10, w - padL - padR);
    const plotH = Math.max(10, h - padT - padB);

    ctx.fillStyle = theme.surface;
    ctx.fillRect(0, 0, w, h);

    // Compute clean Y-axis domain (anchored at 0)
    let maxVal = cfg.minCeil;
    for (const s of visible) {
      maxVal = Math.max(maxVal, cfg.getValue(s) * 1.15);
      if (cfg.getRef) {
        maxVal = Math.max(maxVal, cfg.getRef(s) * 1.12);
      }
    }
    const niceMax = niceCeiling(maxVal);

    // Horizontal gridlines & Y ticks
    const tickCount = 4;
    ctx.font = '11px system-ui, -apple-system, "Segoe UI", sans-serif';
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    for (let i = 0; i <= tickCount; i++) {
      const frac = i / tickCount;
      const y = padT + plotH * (1 - frac);
      const val = niceMax * frac;

      ctx.beginPath();
      ctx.strokeStyle = i === 0 ? theme.baseline : theme.grid;
      ctx.lineWidth = 1;
      ctx.moveTo(padL, Math.round(y) + 0.5);
      ctx.lineTo(padL + plotW, Math.round(y) + 0.5);
      ctx.stroke();

      ctx.fillStyle = theme.muted;
      ctx.fillText(val.toFixed(cfg.decimals === 1 ? 0 : 1), padL - 7, y);
    }

    // X-axis relative time ticks
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    const xTicks = 5;
    for (let i = 0; i <= xTicks; i++) {
      const frac = i / xTicks;
      const x = padL + plotW * frac;
      const relSec = -Math.round((1 - frac) * this.windowSec);
      ctx.fillStyle = theme.muted;
      ctx.fillText(relSec === 0 ? "now" : `${relSec}s`, x, padT + plotH + 6);
    }

    if (visible.length < 2) return;

    const spanMs = Math.max(1000, this.windowSec * 1000);
    const toX = (ts: number) => padL + ((ts - minTs) / spanMs) * plotW;
    const toY = (v: number) => padT + plotH * (1 - Math.max(0, Math.min(niceMax, v)) / niceMax);

    const seriesColor = theme[cfg.colorKey];

    // Optional dashed setpoint / current-limit reference line
    if (cfg.getRef) {
      const latestRef = cfg.getRef(visible[visible.length - 1]);
      const refY = toY(latestRef);
      ctx.save();
      ctx.setLineDash([4, 4]);
      ctx.strokeStyle = theme.muted;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(padL, refY);
      ctx.lineTo(padL + plotW, refY);
      ctx.stroke();
      ctx.restore();
    }

    // Optional subtle area fill for Power chart
    if (cfg.fillArea) {
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(toX(visible[0].timestampMs), padT + plotH);
      for (const s of visible) {
        ctx.lineTo(toX(s.timestampMs), toY(cfg.getValue(s)));
      }
      ctx.lineTo(toX(visible[visible.length - 1].timestampMs), padT + plotH);
      ctx.closePath();
      ctx.fillStyle = `${seriesColor}22`;
      ctx.fill();
      ctx.restore();
    }

    // Main 2px data line
    ctx.beginPath();
    ctx.strokeStyle = seriesColor;
    ctx.lineWidth = 2;
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    for (let i = 0; i < visible.length; i++) {
      const x = toX(visible[i].timestampMs);
      const y = toY(cfg.getValue(visible[i]));
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();

    // Terminal point ring marker (dataviz spec: >=8px marker with 2px surface ring)
    const last = visible[visible.length - 1];
    const lx = toX(latestTs);
    const ly = toY(cfg.getValue(last));
    ctx.beginPath();
    ctx.arc(lx, ly, 4.5, 0, Math.PI * 2);
    ctx.fillStyle = seriesColor;
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = theme.surface;
    ctx.stroke();

    // Interactive synchronized crosshair
    if (this.hoverRatio !== null) {
      const hx = padL + this.hoverRatio * plotW;
      ctx.save();
      ctx.strokeStyle = theme.muted;
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(hx, padT);
      ctx.lineTo(hx, padT + plotH);
      ctx.stroke();
      ctx.restore();

      const hs = this.sampleAtRatio(this.hoverRatio);
      if (hs) {
        const sx = toX(hs.timestampMs);
        const sy = toY(cfg.getValue(hs));
        ctx.beginPath();
        ctx.arc(sx, sy, 5, 0, Math.PI * 2);
        ctx.fillStyle = seriesColor;
        ctx.fill();
        ctx.lineWidth = 2;
        ctx.strokeStyle = theme.surface;
        ctx.stroke();
      }
    }
  }
}

function niceCeiling(value: number): number {
  if (value <= 1.5) return 1.5;
  if (value <= 3.5) return 3.5;
  if (value <= 6) return 6;
  if (value <= 10) return 10;
  if (value <= 15) return 15;
  if (value <= 24) return 24;
  if (value <= 40) return 40;
  if (value <= 65) return 65;
  return Math.ceil(value / 10) * 10;
}
