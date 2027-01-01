import type { EnergySummary, TelemetryPoint } from '../../shared/types.js';

function esc(s: string): string {
  return s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c] ?? c));
}

export function renderKpis(mount: HTMLElement, energy: EnergySummary, lang: 'zh' | 'en'): void {
  const tiles = [
    {
      label: lang === 'zh' ? '24h 暖通运行时长' : '24h HVAC Runtime',
      value: `${energy.total_hvac_hours.toFixed(1)} h`,
      sub: `${lang === 'zh' ? '热' : 'Heat'} ${energy.total_heat_min}m · ${lang === 'zh' ? '冷' : 'Cool'} ${energy.total_cool_min}m`,
    },
    {
      label: lang === 'zh' ? '预估日电耗' : 'Est. Daily Energy',
      value: `${energy.estimated_kwh.toFixed(1)} kWh`,
      sub: `≈ ¥${energy.estimated_cost_cny.toFixed(2)}`,
    },
    {
      label: lang === 'zh' ? '日程节能比例' : 'Schedule Eco Savings',
      value: `${energy.eco_savings_pct.toFixed(1)}%`,
      sub: lang === 'zh' ? '对比全天恒温基准' : 'vs. flat 22°C baseline',
    },
    {
      label: lang === 'zh' ? '在线融合探头' : 'Active Room Probes',
      value: `${energy.active_probe_count} / ${energy.total_probe_count}`,
      sub: lang === 'zh' ? 'SHT41 + 副探头加权' : 'SHT41 + weighted remote',
    },
  ];
  mount.innerHTML = tiles
    .map(
      (t) => `
      <div class="kpi-tile">
        <div class="kpi-label">${esc(t.label)}</div>
        <div class="kpi-value">${esc(t.value)}</div>
        <div class="kpi-sub">${esc(t.sub)}</div>
      </div>`,
    )
    .join('');
}

export function renderTelemetryTable(mount: HTMLElement, data: TelemetryPoint[], lang: 'zh' | 'en'): void {
  const headers =
    lang === 'zh'
      ? ['时段', '室内融合 (°C)', '目标设定 (°C)', '室外参考 (°C)', '湿度 (%RH)', '制热 (分)', '制冷 (分)', '风机 (分)']
      : ['Hour', 'Indoor (°C)', 'Target (°C)', 'Outdoor (°C)', 'Humidity (%)', 'Heat (m)', 'Cool (m)', 'Fan (m)'];

  mount.innerHTML = `
    <table class="data-table">
      <thead><tr>${headers.map((h) => `<th>${esc(h)}</th>`).join('')}</tr></thead>
      <tbody>
        ${data
          .map(
            (p) => `
          <tr>
            <td>${esc(p.label)}</td>
            <td>${p.indoor_temp_c.toFixed(1)}</td>
            <td>${p.target_temp_c.toFixed(1)}</td>
            <td>${p.outdoor_temp_c.toFixed(1)}</td>
            <td>${Math.round(p.humidity_rh)}%</td>
            <td>${p.heat_minutes}</td>
            <td>${p.cool_minutes}</td>
            <td>${p.fan_minutes}</td>
          </tr>`,
          )
          .join('')}
      </tbody>
    </table>
  `;
}

/**
 * Renders 3 strictly single-axis SVG charts (no dual-axis violation):
 *  1) 24h Temperature Trajectory (°C) — Indoor (orange), Target (blue dashed), Outdoor (muted)
 *  2) 24h Relative Humidity (%RH) — Aqua line + 40-60% comfort band
 *  3) 24h HVAC Runtime (min/hr) — Stacked bars with 4px top radius & 2px surface gap
 */
export function renderEnergyCharts(mount: HTMLElement, data: TelemetryPoint[], lang: 'zh' | 'en'): void {
  if (data.length === 0) {
    mount.innerHTML = '';
    return;
  }

  const W = 760;
  const padL = 44;
  const padR = 54;
  const padT = 14;
  const padB = 26;
  const plotW = W - padL - padR;

  const xAt = (idx: number): number => padL + (idx / Math.max(1, data.length - 1)) * plotW;

  // --- Chart 1: 24h Temperature (°C) ---
  const h1 = 165;
  const pH1 = h1 - padT - padB;
  const allTemps = data.flatMap((d) => [d.indoor_temp_c, d.target_temp_c, d.outdoor_temp_c]);
  const tMin = Math.floor(Math.min(...allTemps) / 2) * 2 - 2;
  const tMax = Math.ceil(Math.max(...allTemps) / 2) * 2 + 2;
  const yTemp = (v: number): number => padT + ((tMax - v) / Math.max(1, tMax - tMin)) * pH1;

  const indoorPath = data
    .map((d, i) => `${i === 0 ? 'M' : 'L'} ${xAt(i).toFixed(1)} ${yTemp(d.indoor_temp_c).toFixed(1)}`)
    .join(' ');
  const outdoorPath = data
    .map((d, i) => `${i === 0 ? 'M' : 'L'} ${xAt(i).toFixed(1)} ${yTemp(d.outdoor_temp_c).toFixed(1)}`)
    .join(' ');
  // Step path for target setpoint
  let targetPath = '';
  data.forEach((d, i) => {
    const x = xAt(i);
    const y = yTemp(d.target_temp_c);
    if (i === 0) {
      targetPath += `M ${x.toFixed(1)} ${y.toFixed(1)}`;
    } else {
      const prevY = yTemp(data[i - 1].target_temp_c);
      targetPath += ` L ${x.toFixed(1)} ${prevY.toFixed(1)} L ${x.toFixed(1)} ${y.toFixed(1)}`;
    }
  });

  const tTicks = [tMin, Math.round((tMin + tMax) / 2), tMax];
  const lastPt = data[data.length - 1];

  const tempSvg = `
    <svg class="chart-svg" viewBox="0 0 ${W} ${h1}" data-chart="temp" role="img" aria-label="24-hour temperature chart">
      ${tTicks
        .map(
          (tk) => `
        <line x1="${padL}" y1="${yTemp(tk).toFixed(1)}" x2="${W - padR}" y2="${yTemp(tk).toFixed(1)}" stroke="var(--gridline)" stroke-width="1" />
        <text x="${padL - 8}" y="${(yTemp(tk) + 3.5).toFixed(1)}" text-anchor="end" fill="var(--text-muted)" font-size="10.5">${tk}°</text>`,
        )
        .join('')}
      <line x1="${padL}" y1="${h1 - padB}" x2="${W - padR}" y2="${h1 - padB}" stroke="var(--axis-line)" stroke-width="1" />
      ${data
        .filter((_, i) => i % 4 === 0 || i === data.length - 1)
        .map(
          (d) =>
            `<text x="${xAt(d.hour_index).toFixed(1)}" y="${h1 - 7}" text-anchor="middle" fill="var(--text-muted)" font-size="10.5">${d.label}</text>`,
        )
        .join('')}
      <path d="${outdoorPath}" fill="none" stroke="var(--series-ref)" stroke-width="1.5" stroke-dasharray="3 3" />
      <path d="${targetPath}" fill="none" stroke="var(--series-1)" stroke-width="2" stroke-dasharray="6 4" />
      <path d="${indoorPath}" fill="none" stroke="var(--series-2)" stroke-width="2.2" stroke-linejoin="round" />
      <!-- Selective direct endpoint labels (ink tokens, never series hue) -->
      <circle cx="${xAt(data.length - 1).toFixed(1)}" cy="${yTemp(lastPt.indoor_temp_c).toFixed(1)}" r="4" fill="var(--series-2)" stroke="var(--surface-1)" stroke-width="2" />
      <text x="${(xAt(data.length - 1) + 7).toFixed(1)}" y="${(yTemp(lastPt.indoor_temp_c) + 3.5).toFixed(1)}" fill="var(--text-primary)" font-size="10.5" font-weight="600">${lastPt.indoor_temp_c.toFixed(1)}°</text>
      <line class="xhair" x1="-10" y1="${padT}" x2="-10" y2="${h1 - padB}" stroke="var(--axis-line)" stroke-width="1" stroke-dasharray="3 3" visibility="hidden" />
      <rect class="hit-area" x="${padL}" y="${padT}" width="${plotW}" height="${pH1}" fill="transparent" />
    </svg>
  `;

  // --- Chart 2: 24h Relative Humidity (%RH) ---
  const h2 = 122;
  const pH2 = h2 - padT - padB;
  const yRh = (v: number): number => padT + ((80 - Math.max(20, Math.min(80, v))) / 60) * pH2;
  const rhPath = data
    .map((d, i) => `${i === 0 ? 'M' : 'L'} ${xAt(i).toFixed(1)} ${yRh(d.humidity_rh).toFixed(1)}`)
    .join(' ');
  const rhTicks = [20, 40, 60, 80];

  const rhSvg = `
    <svg class="chart-svg" viewBox="0 0 ${W} ${h2}" data-chart="rh" role="img" aria-label="24-hour relative humidity chart">
      <!-- 40-60% RH comfort band -->
      <rect x="${padL}" y="${yRh(60).toFixed(1)}" width="${plotW}" height="${(yRh(40) - yRh(60)).toFixed(1)}" fill="var(--series-3)" opacity="0.09" />
      ${rhTicks
        .map(
          (tk) => `
        <line x1="${padL}" y1="${yRh(tk).toFixed(1)}" x2="${W - padR}" y2="${yRh(tk).toFixed(1)}" stroke="var(--gridline)" stroke-width="1" />
        <text x="${padL - 8}" y="${(yRh(tk) + 3.5).toFixed(1)}" text-anchor="end" fill="var(--text-muted)" font-size="10.5">${tk}%</text>`,
        )
        .join('')}
      <line x1="${padL}" y1="${h2 - padB}" x2="${W - padR}" y2="${h2 - padB}" stroke="var(--axis-line)" stroke-width="1" />
      <path d="${rhPath}" fill="none" stroke="var(--series-3)" stroke-width="2.2" stroke-linejoin="round" />
      <circle cx="${xAt(data.length - 1).toFixed(1)}" cy="${yRh(lastPt.humidity_rh).toFixed(1)}" r="4" fill="var(--series-3)" stroke="var(--surface-1)" stroke-width="2" />
      <text x="${(xAt(data.length - 1) + 7).toFixed(1)}" y="${(yRh(lastPt.humidity_rh) + 3.5).toFixed(1)}" fill="var(--text-primary)" font-size="10.5" font-weight="600">${Math.round(lastPt.humidity_rh)}%</text>
      <line class="xhair" x1="-10" y1="${padT}" x2="-10" y2="${h2 - padB}" stroke="var(--axis-line)" stroke-width="1" stroke-dasharray="3 3" visibility="hidden" />
      <rect class="hit-area" x="${padL}" y="${padT}" width="${plotW}" height="${pH2}" fill="transparent" />
    </svg>
  `;

  // --- Chart 3: 24h HVAC Runtime Stacked Bars (Minutes/Hour) ---
  const h3 = 148;
  const pH3 = h3 - padT - padB;
  const yMin = (m: number): number => padT + ((60 - Math.min(60, m)) / 60) * pH3;
  const slotW = plotW / data.length;
  const barW = Math.max(8, slotW - 6);

  const barsSvg = data
    .map((d, i) => {
      const bx = padL + i * slotW + (slotW - barW) / 2;
      const baseY = h3 - padB;
      const heatH = (d.heat_minutes / 60) * pH3;
      const coolH = (d.cool_minutes / 60) * pH3;
      const fanExtra = Math.max(0, d.fan_minutes - d.heat_minutes - d.cool_minutes);
      const fanH = (fanExtra / 60) * pH3;

      let cursorY = baseY;
      let segs = '';
      const addSeg = (segH: number, fill: string, isTop: boolean): void => {
        if (segH < 1) return;
        const gap = cursorY < baseY ? 2 : 0; // 2px surface gap between stacked segments
        const drawH = Math.max(1, segH - gap);
        const y = cursorY - gap - drawH;
        const rx = isTop ? Math.min(4, drawH / 2) : 0;
        segs += `<rect x="${bx.toFixed(1)}" y="${y.toFixed(1)}" width="${barW.toFixed(1)}" height="${drawH.toFixed(1)}" rx="${rx}" fill="${fill}" />`;
        cursorY = y;
      };
      addSeg(heatH, 'var(--series-2)', coolH < 1 && fanH < 1);
      addSeg(coolH, 'var(--series-1)', fanH < 1);
      addSeg(fanH, 'var(--series-3)', true);

      return `<g class="bar-slot" data-hour="${i}">
        ${segs}
        <rect x="${(padL + i * slotW).toFixed(1)}" y="${padT}" width="${slotW.toFixed(1)}" height="${pH3}" fill="transparent" />
      </g>`;
    })
    .join('');

  const runtimeSvg = `
    <svg class="chart-svg" viewBox="0 0 ${W} ${h3}" data-chart="runtime" role="img" aria-label="24-hour HVAC runtime stacked bar chart">
      ${[0, 30, 60]
        .map(
          (tk) => `
        <line x1="${padL}" y1="${yMin(tk).toFixed(1)}" x2="${W - padR}" y2="${yMin(tk).toFixed(1)}" stroke="var(--gridline)" stroke-width="1" />
        <text x="${padL - 8}" y="${(yMin(tk) + 3.5).toFixed(1)}" text-anchor="end" fill="var(--text-muted)" font-size="10.5">${tk}m</text>`,
        )
        .join('')}
      <line x1="${padL}" y1="${h3 - padB}" x2="${W - padR}" y2="${h3 - padB}" stroke="var(--axis-line)" stroke-width="1" />
      ${data
        .filter((_, i) => i % 4 === 0 || i === data.length - 1)
        .map(
          (d, _, __) =>
            `<text x="${(padL + d.hour_index * slotW + slotW / 2).toFixed(1)}" y="${h3 - 7}" text-anchor="middle" fill="var(--text-muted)" font-size="10.5">${d.label}</text>`,
        )
        .join('')}
      ${barsSvg}
    </svg>
  `;

  mount.innerHTML = `
    <div class="chart-panel" data-panel="temp">
      <div class="chart-panel-head">
        <h3 class="chart-title">${lang === 'zh' ? '24h 温度曲线 (°C)' : '24h Temperature Trajectory (°C)'}</h3>
        <div class="chart-legend">
          <span class="legend-item"><span class="legend-swatch" style="background:var(--series-2)"></span>${lang === 'zh' ? '室内融合温度' : 'Indoor Fused'}</span>
          <span class="legend-item"><span class="legend-swatch dashed"></span>${lang === 'zh' ? '日程目标设定' : 'Target Setpoint'}</span>
          <span class="legend-item"><span class="legend-swatch" style="background:var(--series-ref)"></span>${lang === 'zh' ? '室外参考' : 'Outdoor Ref'}</span>
        </div>
      </div>
      ${tempSvg}
      <div class="chart-tooltip"></div>
    </div>

    <div class="chart-panel" data-panel="rh">
      <div class="chart-panel-head">
        <h3 class="chart-title">${lang === 'zh' ? '24h 相对湿度 (%RH · 阴影为 40–60% 舒适带)' : '24h Relative Humidity (%RH · 40–60% comfort band)'}</h3>
      </div>
      ${rhSvg}
      <div class="chart-tooltip"></div>
    </div>

    <div class="chart-panel" data-panel="runtime">
      <div class="chart-panel-head">
        <h3 class="chart-title">${lang === 'zh' ? '24h 暖通启停运行时长 (分钟/小时)' : '24h HVAC Runtime Breakdown (min/hr)'}</h3>
        <div class="chart-legend">
          <span class="legend-item"><span class="legend-swatch bar" style="background:var(--series-2)"></span>${lang === 'zh' ? '制热 W' : 'Heat W'}</span>
          <span class="legend-item"><span class="legend-swatch bar" style="background:var(--series-1)"></span>${lang === 'zh' ? '制冷 Y' : 'Cool Y'}</span>
          <span class="legend-item"><span class="legend-swatch bar" style="background:var(--series-3)"></span>${lang === 'zh' ? '余风/送风 G' : 'Fan Purge G'}</span>
        </div>
      </div>
      ${runtimeSvg}
      <div class="chart-tooltip"></div>
    </div>
  `;

  // Wire interactive hover crosshair & tooltip for all 3 charts
  mount.querySelectorAll<HTMLElement>('.chart-panel').forEach((panel) => {
    const kind = panel.dataset.panel;
    const svg = panel.querySelector('svg');
    const tip = panel.querySelector<HTMLElement>('.chart-tooltip');
    if (!svg || !tip) return;

    const showTip = (idx: number, clientX: number, clientY: number): void => {
      const pt = data[Math.max(0, Math.min(data.length - 1, idx))];
      if (!pt) return;
      if (kind === 'temp') {
        tip.innerHTML = `<strong>${pt.label}</strong><br>${lang === 'zh' ? '室内' : 'Indoor'}: ${pt.indoor_temp_c.toFixed(1)}°C · ${lang === 'zh' ? '目标' : 'Target'}: ${pt.target_temp_c.toFixed(1)}°C · ${lang === 'zh' ? '室外' : 'Outdoor'}: ${pt.outdoor_temp_c.toFixed(1)}°C`;
      } else if (kind === 'rh') {
        tip.innerHTML = `<strong>${pt.label}</strong> · ${Math.round(pt.humidity_rh)}% RH`;
      } else {
        tip.innerHTML = `<strong>${pt.label}</strong> · W ${pt.heat_minutes}m · Y ${pt.cool_minutes}m · G ${pt.fan_minutes}m`;
      }
      const rect = panel.getBoundingClientRect();
      tip.style.display = 'block';
      tip.style.left = `${Math.min(rect.width - 210, Math.max(12, clientX - rect.left + 12))}px`;
      tip.style.top = `${Math.max(8, clientY - rect.top - 42)}px`;

      const xhair = svg.querySelector<SVGLineElement>('.xhair');
      if (xhair) {
        const xVal = xAt(idx).toFixed(1);
        xhair.setAttribute('x1', xVal);
        xhair.setAttribute('x2', xVal);
        xhair.setAttribute('visibility', 'visible');
      }
    };

    const hideTip = (): void => {
      tip.style.display = 'none';
      svg.querySelector<SVGLineElement>('.xhair')?.setAttribute('visibility', 'hidden');
    };

    svg.addEventListener('pointermove', (e) => {
      const sRect = svg.getBoundingClientRect();
      const relX = ((e.clientX - sRect.left) / sRect.width) * W;
      const idx = Math.round(((relX - padL) / plotW) * (data.length - 1));
      if (idx >= 0 && idx < data.length) showTip(idx, e.clientX, e.clientY);
    });
    svg.addEventListener('pointerleave', hideTip);
  });
}
