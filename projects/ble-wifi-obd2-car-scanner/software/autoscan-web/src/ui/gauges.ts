/**
 * AutoScan OBD2 — Precision SVG Radial Automotive HUD Gauges & Single-Axis Interactive Telemetry Charts
 *
 * Palette validated by dataviz/scripts/validate_palette.js against dark surface #0F172A:
 *   - RPM (Primary Cyan):      #2A9FD6
 *   - Coolant (Amber Orange):  #D47030
 *   - Throttle/MAP (Violet):   #8E76DB
 *   - Battery/STFT (Emerald):  #26A67D
 * Text always uses neutral ink tokens (#F1F5F9 / #94A3B8), never series colors.
 */

export interface RadialGaugeSpec {
  id: string;
  labelZh: string;
  labelEn: string;
  value: number;
  min: number;
  max: number;
  unit: string;
  accentColor: string;
  warnThreshold?: number;
  lowWarnThreshold?: number;
  decimals?: number;
  ticks: number[];
}

function polarToCartesian(cx: number, cy: number, r: number, angleDeg: number): { x: number; y: number } {
  const rad = ((angleDeg - 90) * Math.PI) / 180;
  return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
}

function describeArc(cx: number, cy: number, r: number, startAngle: number, endAngle: number): string {
  const start = polarToCartesian(cx, cy, r, endAngle);
  const end = polarToCartesian(cx, cy, r, startAngle);
  const largeArcFlag = endAngle - startAngle <= 180 ? '0' : '1';
  return `M ${start.x.toFixed(2)} ${start.y.toFixed(2)} A ${r} ${r} 0 ${largeArcFlag} 0 ${end.x.toFixed(2)} ${end.y.toFixed(2)}`;
}

export function renderRadialGauge(spec: RadialGaugeSpec): string {
  const cx = 110;
  const cy = 108;
  const r = 82;
  const startAngle = -130;
  const endAngle = 130;
  const span = endAngle - startAngle;

  const clamped = Math.max(spec.min, Math.min(spec.max, spec.value));
  const frac = (clamped - spec.min) / (spec.max - spec.min);
  const valAngle = startAngle + frac * span;

  const isCritical =
    (spec.warnThreshold !== undefined && spec.value >= spec.warnThreshold) ||
    (spec.lowWarnThreshold !== undefined && spec.value <= spec.lowWarnThreshold);
  const strokeColor = isCritical ? '#EF4444' : spec.accentColor;
  const statusIcon = isCritical ? '▲' : '●';
  const statusText = isCritical ? '警告 WARN' : '正常 OK';
  const statusClass = isCritical ? 'badge-crit' : 'badge-good';

  const trackPath = describeArc(cx, cy, r, startAngle, endAngle);
  const activePath = frac > 0.005 ? describeArc(cx, cy, r, startAngle, valAngle) : '';

  const tickMarks = spec.ticks
    .map((tv) => {
      const tf = (tv - spec.min) / (spec.max - spec.min);
      const ang = startAngle + tf * span;
      const p1 = polarToCartesian(cx, cy, r - 11, ang);
      const p2 = polarToCartesian(cx, cy, r - 4, ang);
      const pt = polarToCartesian(cx, cy, r - 22, ang);
      const label = tv >= 1000 ? `${tv / 1000}k` : `${tv}`;
      return `
        <line x1="${p1.x.toFixed(1)}" y1="${p1.y.toFixed(1)}" x2="${p2.x.toFixed(1)}" y2="${p2.y.toFixed(1)}" stroke="#475569" stroke-width="1.5" stroke-linecap="round" />
        <text x="${pt.x.toFixed(1)}" y="${(pt.y + 3).toFixed(1)}" text-anchor="middle" fill="#64748B" font-size="9.5" font-family="ui-monospace, monospace">${label}</text>
      `;
    })
    .join('');

  const needleTip = polarToCartesian(cx, cy, r - 16, valAngle);
  const formatted = spec.decimals !== undefined ? spec.value.toFixed(spec.decimals) : String(Math.round(spec.value));

  return `
    <div class="gauge-card" data-gauge-id="${spec.id}">
      <div class="gauge-header">
        <div class="gauge-title-wrap">
          <span class="series-swatch" style="background:${spec.accentColor}"></span>
          <span class="gauge-title">${spec.labelZh}</span>
          <span class="gauge-sub">${spec.labelEn}</span>
        </div>
        <span class="status-pill ${statusClass}">${statusIcon} ${statusText}</span>
      </div>
      <svg class="gauge-svg" viewBox="0 0 220 184" role="img" aria-label="${spec.labelEn}: ${formatted} ${spec.unit}">
        <path d="${trackPath}" fill="none" stroke="#1E293B" stroke-width="10" stroke-linecap="round" />
        ${activePath ? `<path d="${activePath}" fill="none" stroke="${strokeColor}" stroke-width="10" stroke-linecap="round" />` : ''}
        ${tickMarks}
        <line x1="${cx}" y1="${cy}" x2="${needleTip.x.toFixed(1)}" y2="${needleTip.y.toFixed(1)}" stroke="#E2E8F0" stroke-width="2.2" stroke-linecap="round" />
        <circle cx="${cx}" cy="${cy}" r="5" fill="#0F172A" stroke="#E2E8F0" stroke-width="2" />
        <text x="${cx}" y="${cy + 36}" text-anchor="middle" fill="#F1F5F9" font-size="27" font-weight="700" font-family="ui-monospace, SFMono-Regular, monospace" data-testid="gauge-val-${spec.id}">${formatted}</text>
        <text x="${cx}" y="${cy + 54}" text-anchor="middle" fill="#94A3B8" font-size="11.5" font-weight="500">${spec.unit}</text>
      </svg>
    </div>
  `;
}

export interface TrendChartSpec {
  id: string;
  title: string;
  unit: string;
  color: string;
  values: number[];
  yMin: number;
  yMax: number;
}

/**
 * Single-axis SVG line chart with hairline horizontal gridlines, 2px stroke, and
 * hoverable hit targets for crosshair + tooltip readout.
 */
export function renderSingleAxisTrend(spec: TrendChartSpec): string {
  const w = 420;
  const h = 128;
  const padL = 38;
  const padR = 12;
  const padT = 12;
  const padB = 22;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;

  const vals = spec.values.length > 0 ? spec.values : [spec.yMin];
  const n = vals.length;
  const xAt = (i: number) => padL + (n === 1 ? plotW : (i / (n - 1)) * plotW);
  const yAt = (v: number) => {
    const clamped = Math.max(spec.yMin, Math.min(spec.yMax, v));
    return padT + plotH - ((clamped - spec.yMin) / (spec.yMax - spec.yMin)) * plotH;
  };

  const pts = vals.map((v, i) => `${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`).join(' ');
  const areaPts = `${xAt(0).toFixed(1)},${(padT + plotH).toFixed(1)} ${pts} ${xAt(n - 1).toFixed(1)},${(padT + plotH).toFixed(1)}`;

  const yMid = Math.round((spec.yMin + spec.yMax) / 2);
  const gridTicks = [spec.yMax, yMid, spec.yMin];
  const gridLines = gridTicks
    .map((gt) => {
      const y = yAt(gt);
      return `
        <line x1="${padL}" y1="${y.toFixed(1)}" x2="${w - padR}" y2="${y.toFixed(1)}" stroke="rgba(148,163,184,0.14)" stroke-width="1" />
        <text x="${padL - 6}" y="${(y + 3.5).toFixed(1)}" text-anchor="end" fill="#64748B" font-size="9.5" font-family="ui-monospace, monospace">${gt}</text>
      `;
    })
    .join('');

  const lastVal = vals[vals.length - 1];
  const lastX = xAt(vals.length - 1);
  const lastY = yAt(lastVal);

  return `
    <div class="trend-card" data-trend-id="${spec.id}">
      <div class="trend-header">
        <div class="trend-title-wrap">
          <span class="series-swatch" style="background:${spec.color}"></span>
          <span class="trend-title">${spec.title}</span>
        </div>
        <span class="trend-readout" data-trend-readout="${spec.id}">${lastVal.toFixed(spec.unit === 'V' ? 2 : 0)} ${spec.unit}</span>
      </div>
      <div class="trend-svg-wrap" data-trend-wrap="${spec.id}">
        <svg class="trend-svg" viewBox="0 0 ${w} ${h}" data-values="${vals.join(',')}" data-unit="${spec.unit}" data-ymin="${spec.yMin}" data-ymax="${spec.yMax}">
          <defs>
            <linearGradient id="grad-${spec.id}" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="${spec.color}" stop-opacity="0.22" />
              <stop offset="100%" stop-color="${spec.color}" stop-opacity="0.01" />
            </linearGradient>
          </defs>
          ${gridLines}
          <polygon points="${areaPts}" fill="url(#grad-${spec.id})" />
          <polyline points="${pts}" fill="none" stroke="${spec.color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />
          <circle cx="${lastX.toFixed(1)}" cy="${lastY.toFixed(1)}" r="4" fill="${spec.color}" stroke="#0F172A" stroke-width="2" />
          <line class="trend-crosshair" x1="0" y1="${padT}" x2="0" y2="${padT + plotH}" stroke="#94A3B8" stroke-dasharray="3 3" stroke-width="1" style="display:none" />
          <circle class="trend-hover-dot" cx="0" cy="0" r="4.5" fill="${spec.color}" stroke="#F1F5F9" stroke-width="2" style="display:none" />
          <text x="${padL}" y="${h - 4}" fill="#64748B" font-size="9">-${vals.length}s</text>
          <text x="${w - padR}" y="${h - 4}" text-anchor="end" fill="#64748B" font-size="9">Now</text>
        </svg>
        <div class="trend-tooltip" style="display:none"></div>
      </div>
    </div>
  `;
}
