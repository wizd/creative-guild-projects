import {
  clamp,
  EqBand,
  evaluateCompositeCurve,
  evaluateSingleBandCurve,
  ResponsePoint,
} from "../dsp/biquad.js";

export interface ChartState {
  bands: EqBand[];
  preampDb: number;
  sampleRateHz: number;
  selectedBandIdx: number;
  showTargetOverlay: boolean;
  targetBands: EqBand[];
  targetPreampDb: number;
  showPhase: boolean;
}

export interface ChartCallbacks {
  onSelectBand: (idx: number) => void;
  onUpdateBand: (idx: number, patch: Partial<EqBand>) => void;
}

const SVG_NS = "http://www.w3.org/2000/svg";
const F_MIN = 20;
const F_MAX = 20000;
const DB_MIN = -15;
const DB_MAX = 15;
const LOG_MIN = Math.log10(F_MIN);
const LOG_MAX = Math.log10(F_MAX);

const VIEW_W = 960;
const VIEW_H = 380;
const PAD = { top: 24, right: 28, bottom: 40, left: 54 };
const PLOT_W = VIEW_W - PAD.left - PAD.right;
const PLOT_H = VIEW_H - PAD.top - PAD.bottom;

const MAJOR_FREQS = [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000];
const MINOR_FREQS = [30, 40, 60, 70, 80, 90, 300, 400, 600, 700, 800, 900, 3000, 4000, 6000, 7000, 8000, 9000, 15000];
const DB_TICKS = [-15, -12, -9, -6, -3, 0, 3, 6, 9, 12, 15];

export function freqToX(freqHz: number): number {
  const f = clamp(freqHz, F_MIN, F_MAX);
  const t = (Math.log10(f) - LOG_MIN) / (LOG_MAX - LOG_MIN);
  return PAD.left + t * PLOT_W;
}

export function xToFreq(x: number): number {
  const t = clamp((x - PAD.left) / PLOT_W, 0, 1);
  return Math.pow(10, LOG_MIN + t * (LOG_MAX - LOG_MIN));
}

export function dbToY(db: number): number {
  const v = clamp(db, DB_MIN, DB_MAX);
  const t = (DB_MAX - v) / (DB_MAX - DB_MIN);
  return PAD.top + t * PLOT_H;
}

export function yToDb(y: number): number {
  const t = clamp((y - PAD.top) / PLOT_H, 0, 1);
  return DB_MAX - t * (DB_MAX - DB_MIN);
}

function fmtFreq(f: number): string {
  return f >= 1000 ? `${(f / 1000).toFixed(f >= 10000 ? 0 : 1)}k` : `${Math.round(f)}`;
}

function createEl<K extends keyof SVGElementTagNameMap>(
  tag: K,
  attrs: Record<string, string | number> = {}
): SVGElementTagNameMap[K] {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, String(v));
  }
  return el;
}

function pointsToPath(pts: ResponsePoint[]): string {
  if (pts.length === 0) return "";
  return pts
    .map((p, idx) => `${idx === 0 ? "M" : "L"}${freqToX(p.freqHz).toFixed(2)},${dbToY(p.magDb).toFixed(2)}`)
    .join(" ");
}

function pointsToAreaPath(pts: ResponsePoint[]): string {
  if (pts.length === 0) return "";
  const y0 = dbToY(0).toFixed(2);
  const line = pointsToPath(pts);
  const xEnd = freqToX(pts[pts.length - 1].freqHz).toFixed(2);
  const xStart = freqToX(pts[0].freqHz).toFixed(2);
  return `${line} L${xEnd},${y0} L${xStart},${y0} Z`;
}

export class FrequencyResponseChart {
  private container: HTMLElement;
  private svg: SVGSVGElement;
  private tooltip: HTMLDivElement;
  private crosshairLine: SVGLineElement;
  private crosshairDot: SVGCircleElement;
  private compositeArea: SVGPathElement;
  private compositePath: SVGPathElement;
  private activeBandArea: SVGPathElement;
  private activeBandPath: SVGPathElement;
  private targetPath: SVGPathElement;
  private phasePath: SVGPathElement;
  private handlesGroup: SVGGElement;

  private state: ChartState;
  private callbacks: ChartCallbacks;
  private draggingIdx: number | null = null;
  private cachedComposite: ResponsePoint[] = [];
  private cachedTarget: ResponsePoint[] = [];

  constructor(container: HTMLElement, initialState: ChartState, callbacks: ChartCallbacks) {
    this.container = container;
    this.state = initialState;
    this.callbacks = callbacks;

    this.container.innerHTML = "";
    this.container.classList.add("eq-chart-wrap");

    this.svg = createEl("svg", {
      viewBox: `0 0 ${VIEW_W} ${VIEW_H}`,
      class: "eq-chart-svg",
      role: "img",
      "aria-label": "Interactive 20 Hz to 20 kHz Logarithmic Parametric EQ Frequency Response Graph",
    });

    this.buildGrid();

    const clip = createEl("clipPath", { id: "eq-plot-clip" });
    clip.appendChild(createEl("rect", { x: PAD.left, y: PAD.top, width: PLOT_W, height: PLOT_H }));
    const defs = createEl("defs");
    defs.appendChild(clip);
    this.svg.appendChild(defs);

    const curvesGroup = createEl("g", { "clip-path": "url(#eq-plot-clip)" });
    this.compositeArea = createEl("path", { class: "curve-composite-area" });
    this.activeBandArea = createEl("path", { class: "curve-band-area" });
    this.targetPath = createEl("path", { class: "curve-target" });
    this.phasePath = createEl("path", { class: "curve-phase" });
    this.activeBandPath = createEl("path", { class: "curve-band-line" });
    this.compositePath = createEl("path", { class: "curve-composite-line" });

    curvesGroup.append(
      this.compositeArea,
      this.activeBandArea,
      this.phasePath,
      this.targetPath,
      this.activeBandPath,
      this.compositePath
    );
    this.svg.appendChild(curvesGroup);

    this.crosshairLine = createEl("line", {
      x1: PAD.left,
      y1: PAD.top,
      x2: PAD.left,
      y2: PAD.top + PLOT_H,
      class: "eq-crosshair",
      visibility: "hidden",
    });
    this.crosshairDot = createEl("circle", {
      r: 4.5,
      class: "eq-crosshair-dot",
      visibility: "hidden",
    });
    this.svg.append(this.crosshairLine, this.crosshairDot);

    this.handlesGroup = createEl("g", { class: "eq-handles" });
    this.svg.appendChild(this.handlesGroup);

    this.tooltip = document.createElement("div");
    this.tooltip.className = "eq-tooltip";
    this.tooltip.setAttribute("aria-live", "polite");
    this.tooltip.hidden = true;

    this.container.append(this.svg, this.tooltip);
    this.bindPointerEvents();
    this.render(initialState);
  }

  private buildGrid(): void {
    const g = createEl("g", { class: "eq-grid" });
    // Plot frame background
    g.appendChild(
      createEl("rect", {
        x: PAD.left,
        y: PAD.top,
        width: PLOT_W,
        height: PLOT_H,
        rx: 4,
        class: "eq-plot-bg",
      })
    );

    // Minor vertical log grid
    for (const f of MINOR_FREQS) {
      const x = freqToX(f);
      g.appendChild(
        createEl("line", { x1: x, y1: PAD.top, x2: x, y2: PAD.top + PLOT_H, class: "grid-minor" })
      );
    }

    // Major vertical log grid & X-axis labels
    for (const f of MAJOR_FREQS) {
      const x = freqToX(f);
      g.appendChild(
        createEl("line", { x1: x, y1: PAD.top, x2: x, y2: PAD.top + PLOT_H, class: "grid-major" })
      );
      const lbl = createEl("text", {
        x,
        y: PAD.top + PLOT_H + 18,
        "text-anchor": "middle",
        class: "axis-label",
      });
      lbl.textContent = f === 20000 ? "20k Hz" : fmtFreq(f);
      g.appendChild(lbl);
    }

    // Horizontal dB grid & Y-axis labels
    for (const db of DB_TICKS) {
      const y = dbToY(db);
      g.appendChild(
        createEl("line", {
          x1: PAD.left,
          y1: y,
          x2: PAD.left + PLOT_W,
          y2: y,
          class: db === 0 ? "grid-zero" : "grid-major",
        })
      );
      const lbl = createEl("text", {
        x: PAD.left - 10,
        y: y + 4,
        "text-anchor": "end",
        class: "axis-label",
      });
      lbl.textContent = db > 0 ? `+${db}` : `${db}`;
      g.appendChild(lbl);
    }

    const yUnit = createEl("text", {
      x: 16,
      y: PAD.top + PLOT_H / 2,
      transform: `rotate(-90 16 ${PAD.top + PLOT_H / 2})`,
      "text-anchor": "middle",
      class: "axis-title",
    });
    yUnit.textContent = "Magnitude (dB)";
    g.appendChild(yUnit);

    this.svg.appendChild(g);
  }

  private clientToSvgCoords(clientX: number, clientY: number): { x: number; y: number } {
    const rect = this.svg.getBoundingClientRect();
    const sx = ((clientX - rect.left) / rect.width) * VIEW_W;
    const sy = ((clientY - rect.top) / rect.height) * VIEW_H;
    return { x: sx, y: sy };
  }

  private bindPointerEvents(): void {
    this.svg.addEventListener("pointermove", (ev: PointerEvent) => {
      const { x, y } = this.clientToSvgCoords(ev.clientX, ev.clientY);

      if (this.draggingIdx !== null) {
        const freqHz = Math.round(clamp(xToFreq(x), 20, 20000));
        const gainDb = Math.round(clamp(yToDb(y), -12, 12) * 10) / 10;
        this.callbacks.onUpdateBand(this.draggingIdx, { freqHz, gainDb });
      }

      if (x >= PAD.left && x <= PAD.left + PLOT_W && y >= PAD.top && y <= PAD.top + PLOT_H) {
        this.updateCrosshair(x, ev.clientX, ev.clientY);
      } else {
        this.hideCrosshair();
      }
    });

    this.svg.addEventListener("pointerleave", () => {
      if (this.draggingIdx === null) {
        this.hideCrosshair();
      }
    });

    window.addEventListener("pointerup", () => {
      this.draggingIdx = null;
    });
  }

  private updateCrosshair(svgX: number, clientX: number, clientY: number): void {
    const freq = xToFreq(svgX);
    if (this.cachedComposite.length === 0) return;

    // Nearest point on composite curve
    let bestIdx = 0;
    let bestDist = Infinity;
    for (let i = 0; i < this.cachedComposite.length; i++) {
      const d = Math.abs(this.cachedComposite[i].freqHz - freq);
      if (d < bestDist) {
        bestDist = d;
        bestIdx = i;
      }
    }
    const pt = this.cachedComposite[bestIdx];
    const cx = freqToX(pt.freqHz);
    const cy = dbToY(pt.magDb);

    this.crosshairLine.setAttribute("x1", cx.toFixed(1));
    this.crosshairLine.setAttribute("x2", cx.toFixed(1));
    this.crosshairLine.setAttribute("visibility", "visible");

    this.crosshairDot.setAttribute("cx", cx.toFixed(1));
    this.crosshairDot.setAttribute("cy", cy.toFixed(1));
    this.crosshairDot.setAttribute("visibility", "visible");

    const targetRow =
      this.state.showTargetOverlay && this.cachedTarget[bestIdx]
        ? `<div><span class="tt-swatch tt-target"></span>Target: <strong>${this.cachedTarget[bestIdx].magDb >= 0 ? "+" : ""}${this.cachedTarget[bestIdx].magDb.toFixed(1)} dB</strong></div>`
        : "";

    this.tooltip.innerHTML = `
      <div class="tt-freq">${pt.freqHz >= 1000 ? `${(pt.freqHz / 1000).toFixed(2)} kHz` : `${Math.round(pt.freqHz)} Hz`}</div>
      <div><span class="tt-swatch tt-composite"></span>Composite: <strong>${pt.magDb >= 0 ? "+" : ""}${pt.magDb.toFixed(2)} dB</strong></div>
      ${targetRow}
      <div><span class="tt-swatch tt-phase"></span>Phase: <strong>${pt.phaseDeg.toFixed(1)}°</strong></div>
    `;
    this.tooltip.hidden = false;

    const wrapRect = this.container.getBoundingClientRect();
    let left = clientX - wrapRect.left + 14;
    if (left + 175 > wrapRect.width) left = clientX - wrapRect.left - 185;
    const top = clamp(clientY - wrapRect.top - 16, 8, wrapRect.height - 96);
    this.tooltip.style.left = `${left}px`;
    this.tooltip.style.top = `${top}px`;
  }

  private hideCrosshair(): void {
    this.crosshairLine.setAttribute("visibility", "hidden");
    this.crosshairDot.setAttribute("visibility", "hidden");
    this.tooltip.hidden = true;
  }

  public render(nextState: ChartState): void {
    this.state = nextState;

    this.cachedComposite = evaluateCompositeCurve(
      nextState.bands,
      nextState.preampDb,
      nextState.sampleRateHz,
      240
    );
    this.compositePath.setAttribute("d", pointsToPath(this.cachedComposite));
    this.compositeArea.setAttribute("d", pointsToAreaPath(this.cachedComposite));

    const selected = nextState.bands[nextState.selectedBandIdx];
    if (selected) {
      const bandPts = evaluateSingleBandCurve(selected, nextState.sampleRateHz, 200);
      this.activeBandPath.setAttribute("d", pointsToPath(bandPts));
      this.activeBandArea.setAttribute("d", pointsToAreaPath(bandPts));
    }

    if (nextState.showTargetOverlay) {
      this.cachedTarget = evaluateCompositeCurve(
        nextState.targetBands,
        nextState.targetPreampDb,
        nextState.sampleRateHz,
        240
      );
      this.targetPath.setAttribute("d", pointsToPath(this.cachedTarget));
      this.targetPath.setAttribute("visibility", "visible");
    } else {
      this.targetPath.setAttribute("visibility", "hidden");
    }

    if (nextState.showPhase) {
      const phaseD = this.cachedComposite
        .map((p, i) => {
          const y = dbToY((p.phaseDeg / 180) * 12);
          return `${i === 0 ? "M" : "L"}${freqToX(p.freqHz).toFixed(2)},${y.toFixed(2)}`;
        })
        .join(" ");
      this.phasePath.setAttribute("d", phaseD);
      this.phasePath.setAttribute("visibility", "visible");
    } else {
      this.phasePath.setAttribute("visibility", "hidden");
    }

    // Rebuild draggable 10-band control nodes
    this.handlesGroup.innerHTML = "";
    nextState.bands.forEach((band, idx) => {
      const cx = freqToX(band.freqHz);
      const cy = dbToY(band.gainDb);
      const isSelected = idx === nextState.selectedBandIdx;

      const nodeG = createEl("g", {
        class: `eq-node ${isSelected ? "is-selected" : ""} ${band.enabled ? "" : "is-bypassed"}`,
        "data-band-index": idx,
        tabindex: 0,
        role: "slider",
        "aria-label": `Band ${band.id} ${band.type} ${Math.round(band.freqHz)} Hz ${band.gainDb.toFixed(1)} dB`,
      });

      // Enlarged invisible hit target (>= 28px) for effortless dragging
      nodeG.appendChild(createEl("circle", { cx, cy, r: 15, fill: "transparent" }));
      // Surface ring halo (2px separation per dataviz spec)
      nodeG.appendChild(createEl("circle", { cx, cy, r: isSelected ? 11.5 : 9.5, class: "eq-node-ring" }));
      nodeG.appendChild(createEl("circle", { cx, cy, r: isSelected ? 9 : 7.5, class: "eq-node-fill" }));

      const num = createEl("text", { x: cx, y: cy + 3.5, "text-anchor": "middle", class: "eq-node-label" });
      num.textContent = String(band.id);
      nodeG.appendChild(num);

      nodeG.addEventListener("pointerdown", (ev: PointerEvent) => {
        ev.stopPropagation();
        this.draggingIdx = idx;
        this.callbacks.onSelectBand(idx);
      });

      nodeG.addEventListener("dblclick", (ev: MouseEvent) => {
        ev.stopPropagation();
        this.callbacks.onUpdateBand(idx, { gainDb: 0 });
      });

      nodeG.addEventListener(
        "wheel",
        (ev: WheelEvent) => {
          ev.preventDefault();
          const delta = ev.deltaY < 0 ? 0.15 : -0.15;
          const nextQ = Math.round(clamp(band.q + delta, 0.2, 12.0) * 100) / 100;
          this.callbacks.onSelectBand(idx);
          this.callbacks.onUpdateBand(idx, { q: nextQ });
        },
        { passive: false }
      );

      this.handlesGroup.appendChild(nodeG);
    });
  }
}
