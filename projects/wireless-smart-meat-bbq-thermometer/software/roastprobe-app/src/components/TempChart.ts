import { cToF, formatEta, formatTemp } from '../core/presets';
import type { TelemetryPoint } from '../core/thermalModel';

export interface TempChartRenderOpts {
  points: readonly TelemetryPoint[];
  unit: 'C' | 'F';
  viewMode: 'chart' | 'table';
  selectedIndex: number | null;
  onSelectIndex: (idx: number | null) => void;
}

function displayVal(c: number, unit: 'C' | 'F'): number {
  return unit === 'F' ? cToF(c) : c;
}

function formatClock(sec: number): string {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

/**
 * Renders the single-axis dual-curve SVG chart (Probe A Core vs Probe B Ambient + Target & Carryover lines)
 * OR its WCAG-accessible Table View Twin.
 * Follows dataviz rules: single shared Y-axis, 1px solid hairline gridlines, 2px series lines,
 * >=8px end markers with 2px surface ring, permanent legend, selective non-overlapping direct labels,
 * hover & keyboard-focus crosshair+tooltip.
 */
export function renderTempChart(container: HTMLElement, opts: TempChartRenderOpts): void {
  const { points, unit, viewMode, selectedIndex, onSelectIndex } = opts;

  if (viewMode === 'table') {
    const rows = [...points]
      .reverse()
      .slice(0, 60)
      .map(
        (p) => `
        <tr>
          <td>${formatClock(p.elapsedSec)}</td>
          <td>${p.probeAFault === 'OK' ? formatTemp(p.coreTempC, unit) : p.probeAFault}</td>
          <td>${p.probeBFault === 'OK' ? formatTemp(p.ambientTempC, unit) : p.probeBFault}</td>
          <td>${formatTemp(p.targetTempC, unit, 0)}</td>
          <td>${p.slopeCPerMin.toFixed(2)} °C/min</td>
          <td>${formatEta(p.etaSeconds)}</td>
          <td>${p.state}</td>
        </tr>`,
      )
      .join('');

    container.innerHTML = `
      <div class="table-wrap" role="region" aria-label="双探针温度历史数据表">
        <table class="data-table">
          <thead>
            <tr>
              <th>时间 Time</th>
              <th>肉芯 Probe A</th>
              <th>炉温 Probe B</th>
              <th>目标 Target</th>
              <th>升温速率 Slope</th>
              <th>剩余 ETA</th>
              <th>状态 State</th>
            </tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    `;
    return;
  }

  const width = 760;
  const height = 340;
  const padL = 54;
  const padR = 92; // generous right gutter for selective direct endpoint labels
  const padT = 22;
  const padB = 40; // includes full x-axis band so zero nested scrollbars
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const last = points[points.length - 1];
  const maxTime = Math.max(60, last ? last.elapsedSec : 60);
  const minTime = points.length > 0 ? points[0].elapsedSec : 0;
  const spanTime = Math.max(1, maxTime - minTime);

  // Single unified Y-axis spanning both Probe A Core and Probe B Ambient
  let rawMaxC = Math.max(100, (last?.targetTempC ?? 60) + 25);
  for (const p of points) {
    if (p.probeAFault === 'OK') rawMaxC = Math.max(rawMaxC, p.coreTempC + 10);
    if (p.probeBFault === 'OK') rawMaxC = Math.max(rawMaxC, p.ambientTempC + 15);
  }
  const yMaxDisp = unit === 'F' ? Math.ceil(displayVal(rawMaxC, 'F') / 50) * 50 : Math.ceil(rawMaxC / 50) * 50;
  const yMinDisp = 0;

  const xOf = (t: number) => padL + ((t - minTime) / spanTime) * plotW;
  const yOfC = (c: number) => {
    const d = displayVal(c, unit);
    const frac = Math.min(1, Math.max(0, (d - yMinDisp) / (yMaxDisp - yMinDisp)));
    return padT + plotH * (1 - frac);
  };

  // Hairline solid Y gridlines (5 ticks)
  const yTicks: number[] = [];
  const stepCount = 5;
  for (let i = 0; i <= stepCount; i++) {
    yTicks.push(Math.round((yMaxDisp / stepCount) * i));
  }

  // X ticks (5 evenly spaced cook times)
  const xTicks: number[] = [];
  for (let i = 0; i <= 4; i++) {
    xTicks.push(minTime + (spanTime * i) / 4);
  }

  const buildPath = (getter: (p: TelemetryPoint) => number | null): string => {
    let d = '';
    let drawing = false;
    for (const p of points) {
      const val = getter(p);
      if (val === null) {
        drawing = false;
        continue;
      }
      const x = xOf(p.elapsedSec).toFixed(1);
      const y = yOfC(val).toFixed(1);
      d += drawing ? ` L ${x} ${y}` : ` M ${x} ${y}`;
      drawing = true;
    }
    return d.trim();
  };

  const corePath = buildPath((p) => (p.probeAFault === 'OK' ? p.coreTempC : null));
  const ambPath = buildPath((p) => (p.probeBFault === 'OK' ? p.ambientTempC : null));

  const targetY = yOfC(last.targetTempC);
  const pullY = yOfC(last.carryoverPullTempC);

  // Subtle area wash under Probe A Core (~10% opacity per dataviz spec)
  const coreArea =
    corePath && points.length > 1
      ? `${corePath} L ${xOf(last.elapsedSec).toFixed(1)} ${(padT + plotH).toFixed(1)} L ${xOf(points[0].elapsedSec).toFixed(1)} ${(padT + plotH).toFixed(1)} Z`
      : '';

  // Selective endpoint direct labels with anti-collision separation
  const endX = xOf(last.elapsedSec);
  const coreEndY = yOfC(last.coreTempC);
  const ambEndY = yOfC(last.ambientTempC);
  let coreLabelY = coreEndY;
  let ambLabelY = ambEndY;
  if (Math.abs(coreLabelY - ambLabelY) < 16) {
    if (ambLabelY <= coreLabelY) {
      ambLabelY -= 9;
      coreLabelY += 9;
    } else {
      coreLabelY -= 9;
      ambLabelY += 9;
    }
  }

  const activeIdx = selectedIndex !== null && selectedIndex >= 0 && selectedIndex < points.length ? selectedIndex : null;
  const activePt = activeIdx !== null ? points[activeIdx] : null;
  const crossX = activePt ? xOf(activePt.elapsedSec) : 0;

  container.innerHTML = `
    <div class="chart-stage" data-testid="temp-chart-stage">
      <svg class="chart-svg" viewBox="0 0 ${width} ${height}" role="img" tabindex="0"
           aria-label="双探针实时温度曲线：肉芯中心温度对比烤箱炉温（单一温度纵轴）"
           data-testid="temp-chart-svg">
        <!-- Hairline solid horizontal gridlines -->
        ${yTicks
          .map((tick) => {
            const y = padT + plotH * (1 - tick / yMaxDisp);
            return `
              <line x1="${padL}" y1="${y.toFixed(1)}" x2="${padL + plotW}" y2="${y.toFixed(1)}"
                    stroke="var(--gridline)" stroke-width="1" />
              <text x="${padL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" class="axis-tick">${tick}°${unit}</text>
            `;
          })
          .join('')}

        <!-- Baseline solid X axis -->
        <line x1="${padL}" y1="${padT + plotH}" x2="${padL + plotW}" y2="${padT + plotH}"
              stroke="var(--axis-rule)" stroke-width="1" />
        ${xTicks
          .map((t) => {
            const x = xOf(t);
            return `<text x="${x.toFixed(1)}" y="${height - 14}" text-anchor="middle" class="axis-tick">${formatClock(t)}</text>`;
          })
          .join('')}

        <!-- Target & Carryover Pull Reference Thresholds (dashed reserved for thresholds/projections) -->
        <rect x="${padL}" y="${Math.min(targetY, pullY).toFixed(1)}" width="${plotW}"
              height="${Math.max(1.5, Math.abs(pullY - targetY)).toFixed(1)}"
              fill="var(--series-target)" opacity="0.10" />
        <line x1="${padL}" y1="${targetY.toFixed(1)}" x2="${padL + plotW}" y2="${targetY.toFixed(1)}"
              stroke="var(--series-target)" stroke-width="1.5" stroke-dasharray="5,4" />
        <line x1="${padL}" y1="${pullY.toFixed(1)}" x2="${padL + plotW}" y2="${pullY.toFixed(1)}"
              stroke="var(--series-target)" stroke-width="1" stroke-dasharray="2,3" opacity="0.75" />

        <!-- Subtle 10% core area wash -->
        ${coreArea ? `<path d="${coreArea}" fill="var(--series-core)" opacity="0.09" />` : ''}

        <!-- Probe B Ambient Line (2px round join/cap) -->
        ${ambPath ? `<path d="${ambPath}" fill="none" stroke="var(--series-ambient)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />` : ''}

        <!-- Probe A Core Line (2px round join/cap) -->
        ${corePath ? `<path d="${corePath}" fill="none" stroke="var(--series-core)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" />` : ''}

        <!-- Selective Endpoint Markers (>=8px diameter, 2px surface ring) + Direct Labels (in ink token) -->
        ${
          last.probeBFault === 'OK'
            ? `
          <circle cx="${endX.toFixed(1)}" cy="${ambEndY.toFixed(1)}" r="4.5"
                  fill="var(--series-ambient)" stroke="var(--surface-1)" stroke-width="2" />
          <text x="${(endX + 10).toFixed(1)}" y="${(ambLabelY + 4).toFixed(1)}" class="direct-label">炉 ${formatTemp(last.ambientTempC, unit)}</text>
        `
            : ''
        }
        ${
          last.probeAFault === 'OK'
            ? `
          <circle cx="${endX.toFixed(1)}" cy="${coreEndY.toFixed(1)}" r="4.5"
                  fill="var(--series-core)" stroke="var(--surface-1)" stroke-width="2" />
          <text x="${(endX + 10).toFixed(1)}" y="${(coreLabelY + 4).toFixed(1)}" class="direct-label">芯 ${formatTemp(last.coreTempC, unit)}</text>
        `
            : ''
        }

        <!-- Direct Target Threshold Label -->
        <text x="${(padL + 6).toFixed(1)}" y="${Math.max(padT + 12, targetY - 5).toFixed(1)}" class="axis-tick">
          目标 ${formatTemp(last.targetTempC, unit, 0)} · 提前出炉 ${formatTemp(last.carryoverPullTempC, unit, 0)}
        </text>

        <!-- Interactive Crosshair -->
        ${
          activePt
            ? `
          <line x1="${crossX.toFixed(1)}" y1="${padT}" x2="${crossX.toFixed(1)}" y2="${padT + plotH}"
                stroke="var(--text-muted)" stroke-width="1" />
          ${
            activePt.probeAFault === 'OK'
              ? `<circle cx="${crossX.toFixed(1)}" cy="${yOfC(activePt.coreTempC).toFixed(1)}" r="5" fill="var(--series-core)" stroke="var(--surface-1)" stroke-width="2" />`
              : ''
          }
          ${
            activePt.probeBFault === 'OK'
              ? `<circle cx="${crossX.toFixed(1)}" cy="${yOfC(activePt.ambientTempC).toFixed(1)}" r="5" fill="var(--series-ambient)" stroke="var(--surface-1)" stroke-width="2" />`
              : ''
          }
        `
            : ''
        }

        <!-- Full-plot interactive hit layer -->
        <rect x="${padL}" y="${padT}" width="${plotW}" height="${plotH}" fill="transparent" data-hit="plot" />
      </svg>

      <div class="chart-tooltip ${activePt ? 'visible' : ''}" data-testid="chart-tooltip"
           style="${activePt ? `left:${Math.min(72, Math.max(6, ((crossX / width) * 100) + (crossX > width * 0.62 ? -28 : 3))).toFixed(1)}%; top: 14px;` : ''}">
        ${
          activePt
            ? `
          <div class="tt-time">烹饪时间 ${formatClock(activePt.elapsedSec)}</div>
          <div class="tt-row">
            <span><span class="swatch" style="background:var(--series-core)"></span> 肉芯 Probe A</span>
            <span class="tt-val">${activePt.probeAFault === 'OK' ? formatTemp(activePt.coreTempC, unit) : activePt.probeAFault}</span>
          </div>
          <div class="tt-row">
            <span><span class="swatch" style="background:var(--series-ambient)"></span> 炉温 Probe B</span>
            <span class="tt-val">${activePt.probeBFault === 'OK' ? formatTemp(activePt.ambientTempC, unit) : activePt.probeBFault}</span>
          </div>
          <div class="tt-row">
            <span>升温速率</span>
            <span class="tt-val">${activePt.slopeCPerMin.toFixed(2)} °C/min</span>
          </div>
          <div class="tt-row">
            <span>预计出炉 ETA</span>
            <span class="tt-val">${formatEta(activePt.etaSeconds)}</span>
          </div>
        `
            : ''
        }
      </div>
    </div>
  `;

  const svg = container.querySelector<SVGSVGElement>('svg');
  if (!svg || points.length === 0) return;

  const findNearest = (clientX: number): number => {
    const rect = svg.getBoundingClientRect();
    const relX = ((clientX - rect.left) / rect.width) * width;
    const tGuess = minTime + ((relX - padL) / plotW) * spanTime;
    let best = 0;
    let bestDist = Infinity;
    for (let i = 0; i < points.length; i++) {
      const d = Math.abs(points[i].elapsedSec - tGuess);
      if (d < bestDist) {
        bestDist = d;
        best = i;
      }
    }
    return best;
  };

  svg.addEventListener('pointermove', (ev) => {
    onSelectIndex(findNearest(ev.clientX));
  });
  svg.addEventListener('pointerleave', () => {
    onSelectIndex(null);
  });
  svg.addEventListener('keydown', (ev) => {
    if (ev.key === 'ArrowLeft') {
      ev.preventDefault();
      const cur = selectedIndex ?? points.length - 1;
      onSelectIndex(Math.max(0, cur - 1));
    } else if (ev.key === 'ArrowRight') {
      ev.preventDefault();
      const cur = selectedIndex ?? points.length - 1;
      onSelectIndex(Math.min(points.length - 1, cur + 1));
    } else if (ev.key === 'Escape') {
      onSelectIndex(null);
    }
  });
}
