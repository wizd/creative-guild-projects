import type { ChannelTelemetry, CurvePoint, XAxisMetric } from './types';
import { CHEMISTRY_SPECS } from './batteryEngine';
import { I18N, type Lang } from './i18n';

function xValue(pt: CurvePoint, metric: XAxisMetric): number {
  if (metric === 'wh') return pt.energyWh;
  if (metric === 'min') return pt.tMin;
  return pt.capacityMah;
}

export function renderDischargeChartSvg(
  channels: ChannelTelemetry[],
  xMetric: XAxisMetric,
  lang: Lang,
): string {
  const t = I18N[lang];
  const W = 860;
  const H = 340;
  const pad = { top: 22, right: 64, bottom: 42, left: 54 };
  const plotW = W - pad.left - pad.right;
  const plotH = H - pad.top - pad.bottom;

  const visible = channels.filter((c) => c.visible);
  const allX = visible.flatMap((c) => c.curve.map((p) => xValue(p, xMetric)));
  const rawMaxX = Math.max(...allX, xMetric === 'wh' ? 10 : xMetric === 'min' ? 180 : 2600);
  const maxX = xMetric === 'wh'
    ? Math.ceil(rawMaxX / 2) * 2
    : xMetric === 'min'
      ? Math.ceil(rawMaxX / 30) * 30
      : Math.ceil(rawMaxX / 500) * 500;

  const minY = 0.5;
  const maxY = 4.5;

  const sx = (v: number) => pad.left + (Math.max(0, v) / Math.max(1e-6, maxX)) * plotW;
  const sy = (v: number) => pad.top + ((maxY - Math.max(minY, Math.min(maxY, v))) / (maxY - minY)) * plotH;

  // Y gridlines (0.5V step)
  const yTicks = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5];
  const yGridSvg = yTicks
    .map((yv) => {
      const y = sy(yv).toFixed(1);
      const isBase = yv === 0.5;
      return `
        <line x1="${pad.left}" y1="${y}" x2="${W - pad.right}" y2="${y}"
              stroke="${isBase ? 'var(--axis-line)' : 'var(--grid-line)'}" stroke-width="${isBase ? '1.2' : '1'}" />
        <text x="${pad.left - 8}" y="${(Number(y) + 4).toFixed(1)}" text-anchor="end"
              class="chart-tick">${yv.toFixed(1)}V</text>`;
    })
    .join('');

  // X ticks (5 steps)
  const xStep = maxX / 5;
  const xTicksSvg = Array.from({ length: 6 }, (_, i) => {
    const xv = i * xStep;
    const x = sx(xv).toFixed(1);
    const label = xMetric === 'wh' ? xv.toFixed(1) : Math.round(xv).toString();
    return `
      <line x1="${x}" y1="${pad.top}" x2="${x}" y2="${H - pad.bottom}" stroke="var(--grid-line)" stroke-width="1" stroke-dasharray="2 4" opacity="0.55" />
      <text x="${x}" y="${H - pad.bottom + 18}" text-anchor="middle" class="chart-tick">${label}</text>`;
  }).join('');

  const xAxisLabel = xMetric === 'wh' ? t.xWh : xMetric === 'min' ? t.xMin : t.xMah;

  // Subtle cutoff reference lines (3.0V Li-ion & 0.9V NiMH/Alk)
  const cutoffGuides = [
    { v: 3.0, txt: 'Li-ion 3.0V' },
    { v: 0.9, txt: 'NiMH 0.9V' },
  ]
    .map((g) => {
      const y = sy(g.v).toFixed(1);
      return `
        <line x1="${pad.left}" y1="${y}" x2="${W - pad.right}" y2="${y}"
              stroke="var(--text-muted)" stroke-width="1" stroke-dasharray="4 4" opacity="0.45" />
        <text x="${W - pad.right - 4}" y="${(Number(y) - 4).toFixed(1)}" text-anchor="end"
              class="chart-guide-label">${g.txt}</text>`;
    })
    .join('');

  // Build polylines + collision-avoided end labels
  const endLabels: Array<{ ch: number; x: number; y: number; color: string; txt: string }> = [];
  const curvesSvg = visible
    .map((c) => {
      if (c.curve.length === 0) return '';
      const pts = c.curve
        .map((p) => `${sx(xValue(p, xMetric)).toFixed(1)},${sy(p.voltageV).toFixed(1)}`)
        .join(' ');
      const last = c.curve[c.curve.length - 1];
      const lx = sx(xValue(last, xMetric));
      const ly = sy(last.voltageV);
      endLabels.push({ ch: c.ch, x: lx, y: ly, color: c.color, txt: `CH${c.ch}` });
      return `
        <g data-series-ch="${c.ch}">
          <polyline fill="none" stroke="${c.color}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round" points="${pts}" />
          <circle cx="${lx.toFixed(1)}" cy="${ly.toFixed(1)}" r="4.5" fill="${c.color}" stroke="var(--surface-chart)" stroke-width="2" />
        </g>`;
    })
    .join('');

  // De-collide direct end labels vertically (>= 14px apart)
  endLabels.sort((a, b) => a.y - b.y);
  for (let i = 1; i < endLabels.length; i++) {
    if (endLabels[i].y - endLabels[i - 1].y < 14) {
      endLabels[i].y = endLabels[i - 1].y + 14;
    }
  }
  const labelsSvg = endLabels
    .map(
      (l) => `
      <g transform="translate(${Math.min(W - pad.right + 8, l.x + 8).toFixed(1)}, ${l.y.toFixed(1)})">
        <rect x="-2" y="-7" width="8" height="8" rx="2" fill="${l.color}" />
        <text x="10" y="0" class="chart-direct-label">${l.txt}</text>
      </g>`,
    )
    .join('');

  return `
    <svg viewBox="0 0 ${W} ${H}" class="discharge-svg" role="img" aria-label="${t.curveTitle}"
         data-max-x="${maxX}" data-pad-left="${pad.left}" data-pad-right="${pad.right}"
         data-pad-top="${pad.top}" data-pad-bottom="${pad.bottom}" data-width="${W}" data-height="${H}">
      ${yGridSvg}
      ${xTicksSvg}
      ${cutoffGuides}
      ${curvesSvg}
      ${labelsSvg}
      <line class="crosshair-line" x1="0" y1="${pad.top}" x2="0" y2="${H - pad.bottom}"
            stroke="var(--text-muted)" stroke-width="1" stroke-dasharray="3 3" visibility="hidden" />
      <text x="${pad.left + plotW / 2}" y="${H - 6}" text-anchor="middle" class="chart-axis-title">${xAxisLabel}</text>
      <text x="15" y="${pad.top + plotH / 2}" text-anchor="middle" transform="rotate(-90 15 ${pad.top + plotH / 2})"
            class="chart-axis-title">Voltage (V)</text>
      <rect class="chart-hit-area" x="${pad.left}" y="${pad.top}" width="${plotW}" height="${plotH}" fill="transparent" pointer-events="all" />
    </svg>
  `;
}

export function attachChartHover(
  container: HTMLElement,
  channels: ChannelTelemetry[],
  xMetric: XAxisMetric,
): void {
  const svg = container.querySelector<SVGSVGElement>('svg.discharge-svg');
  const hit = container.querySelector<SVGRectElement>('.chart-hit-area');
  const crosshair = container.querySelector<SVGLineElement>('.crosshair-line');
  const tooltip = container.querySelector<HTMLDivElement>('.chart-tooltip');
  if (!svg || !hit || !crosshair || !tooltip) return;

  const maxX = Number(svg.dataset.maxX ?? '2600');
  const padLeft = Number(svg.dataset.padLeft ?? '54');
  const padRight = Number(svg.dataset.padRight ?? '64');
  const viewW = Number(svg.dataset.width ?? '860');
  const plotW = viewW - padLeft - padRight;

  const onMove = (ev: MouseEvent) => {
    const rect = svg.getBoundingClientRect();
    const scaleX = viewW / rect.width;
    const svgX = (ev.clientX - rect.left) * scaleX;
    const clampedX = Math.max(padLeft, Math.min(padLeft + plotW, svgX));
    const targetVal = ((clampedX - padLeft) / plotW) * maxX;

    crosshair.setAttribute('x1', clampedX.toFixed(1));
    crosshair.setAttribute('x2', clampedX.toFixed(1));
    crosshair.setAttribute('visibility', 'visible');

    const unit = xMetric === 'wh' ? 'Wh' : xMetric === 'min' ? 'min' : 'mAh';
    const headerVal = xMetric === 'wh' ? targetVal.toFixed(2) : Math.round(targetVal).toString();
    const rows = channels
      .filter((c) => c.visible && c.curve.length > 0)
      .map((c) => {
        // Find nearest point by xMetric
        let best = c.curve[0];
        let bestDist = Math.abs(xValue(best, xMetric) - targetVal);
        for (const p of c.curve) {
          const d = Math.abs(xValue(p, xMetric) - targetVal);
          if (d < bestDist) {
            bestDist = d;
            best = p;
          }
        }
        return `<div class="tt-row">
          <span class="tt-swatch" style="background:${c.color}"></span>
          <span class="tt-name">CH${c.ch}</span>
          <span class="tt-val">${best.voltageV.toFixed(3)} V</span>
          <span class="tt-sub">${best.capacityMah.toFixed(0)} mAh</span>
        </div>`;
      })
      .join('');

    tooltip.innerHTML = `<div class="tt-head">@ ${headerVal} ${unit}</div>${rows}`;
    tooltip.style.opacity = '1';
    const relX = ev.clientX - rect.left;
    const placeLeft = relX > rect.width * 0.65;
    tooltip.style.left = placeLeft ? `${Math.max(8, relX - 196)}px` : `${Math.min(rect.width - 196, relX + 14)}px`;
    tooltip.style.top = '16px';
  };

  const onLeave = () => {
    crosshair.setAttribute('visibility', 'hidden');
    tooltip.style.opacity = '0';
  };

  hit.addEventListener('mousemove', onMove);
  hit.addEventListener('mouseleave', onLeave);
}

export function renderHorizontalBarChart(
  channels: ChannelTelemetry[],
  kind: 'ir' | 'retention',
): string {
  const maxVal = kind === 'ir'
    ? Math.max(400, ...channels.map((c) => c.irMohm * 1.15))
    : 110;

  return `<div class="hbar-list">
    ${channels
      .map((c) => {
        const val = kind === 'ir'
          ? c.irMohm
          : Math.min(110, (c.capacityMah / Math.max(1, c.nominalMah)) * 100);
        const pct = Math.max(2, Math.min(100, (val / maxVal) * 100));
        const textVal = kind === 'ir'
          ? `${c.irMohm.toFixed(1)} mΩ`
          : `${c.capacityMah.toFixed(0)} mAh (${val.toFixed(0)}%)`;
        return `
          <div class="hbar-row">
            <div class="hbar-label">
              <span class="legend-dot" style="background:${c.color}"></span>
              <span>CH${c.ch}</span>
            </div>
            <div class="hbar-track">
              <div class="hbar-fill" style="width:${pct.toFixed(1)}%;background:${c.color}"></div>
            </div>
            <div class="hbar-value tabular">${textVal}</div>
          </div>`;
      })
      .join('')}
  </div>`;
}

export function renderDataTable(channels: ChannelTelemetry[], lang: Lang): string {
  const t = I18N[lang];
  const headers = t.tableHeaders.map((h) => `<th>${h}</th>`).join('');
  const rows = channels
    .map((c) => {
      const chemLbl = lang === 'zh' ? CHEMISTRY_SPECS[c.chem].labelZh : CHEMISTRY_SPECS[c.chem].labelEn;
      const stateKey = `state${c.state}` as keyof typeof t;
      const stateLbl = (t[stateKey] as string) ?? c.state;
      const gradeKey = `grade${c.grade}` as keyof typeof t;
      const gradeLbl = (t[gradeKey] as string) ?? c.grade;
      return `<tr>
        <td><span class="legend-dot" style="background:${c.color}"></span>CH${c.ch}</td>
        <td>${c.cellFormFactor}</td>
        <td>${chemLbl}</td>
        <td>${stateLbl}</td>
        <td class="tabular">${c.voltageV.toFixed(3)}</td>
        <td class="tabular">${c.currentA.toFixed(2)}</td>
        <td class="tabular">${c.irMohm.toFixed(1)}</td>
        <td class="tabular">${c.capacityMah.toFixed(1)}</td>
        <td class="tabular">${c.energyWh.toFixed(3)}</td>
        <td class="tabular">${c.tempC.toFixed(1)}</td>
        <td><span class="grade-pill grade-${c.grade.toLowerCase()}">${gradeLbl}</span></td>
      </tr>`;
    })
    .join('');

  return `<div class="table-wrap">
    <table class="data-table">
      <thead><tr>${headers}</tr></thead>
      <tbody>${rows}</tbody>
    </table>
  </div>`;
}
