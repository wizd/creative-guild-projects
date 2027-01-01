import { TelemetryPoint } from "../core/simulator.js";
import { formatPressure, formatPressureValue, fromKpa, PressureUnit } from "../core/units.js";

export interface ChartRenderOptions {
  points: TelemetryPoint[];
  targetKpa: number;
  unit: PressureUnit;
  showRaw: boolean;
  viewMode: "chart" | "table";
}

function escapeHtml(s: string): string {
  return s.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
}

export function renderInflationChart(container: HTMLElement, opts: ChartRenderOptions): void {
  const { points, targetKpa, unit, showRaw, viewMode } = opts;

  if (viewMode === "table") {
    const stride = Math.max(1, Math.ceil(points.length / 24));
    const sampled = points.filter((_, idx) => idx % stride === 0 || idx === points.length - 1);
    container.innerHTML = `
      <div class="table-view-wrap" role="region" aria-label="Inflation curve data table">
        <table class="data-table">
          <thead>
            <tr>
              <th>Time (s)</th>
              <th>Filtered (${escapeHtml(unit)})</th>
              <th>Raw Sensor (${escapeHtml(unit)})</th>
              <th>Target (${escapeHtml(unit)})</th>
              <th>3S Pack (V)</th>
              <th>State</th>
            </tr>
          </thead>
          <tbody>
            ${sampled
              .map(
                (pt) => `
              <tr>
                <td class="num">${pt.timeSec.toFixed(1)}</td>
                <td class="num">${formatPressureValue(pt.filteredKpa, unit)}</td>
                <td class="num">${formatPressureValue(pt.rawKpa, unit)}</td>
                <td class="num">${formatPressureValue(pt.targetKpa, unit)}</td>
                <td class="num">${pt.batteryV.toFixed(2)} V</td>
                <td><span class="state-chip state-${pt.state.toLowerCase()}">${escapeHtml(pt.state)}</span></td>
              </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>
    `;
    return;
  }

  if (points.length === 0) {
    container.innerHTML = `<div class="chart-empty">No telemetry points yet. Start the offline simulator or select a history run.</div>`;
    return;
  }

  const width = 760;
  const height = 310;
  const m = { top: 24, right: 86, bottom: 40, left: 60 };
  const plotW = width - m.left - m.right;
  const plotH = height - m.top - m.bottom;

  const maxTime = Math.max(1, points[points.length - 1].timeSec);
  const allVals = [
    fromKpa(targetKpa, unit),
    ...points.map((p) => fromKpa(p.filteredKpa, unit)),
    ...(showRaw ? points.map((p) => fromKpa(p.rawKpa, unit)) : []),
  ];
  const rawMin = Math.min(...allVals);
  const rawMax = Math.max(...allVals);
  const yMin = Math.max(0, Math.floor(rawMin * 0.85));
  const yMax = Math.max(yMin + 1, Math.ceil(rawMax * 1.12));

  const xScale = (t: number) => m.left + (t / maxTime) * plotW;
  const yScale = (val: number) => m.top + plotH - ((val - yMin) / (yMax - yMin)) * plotH;

  const yTicks = 5;
  const gridLines: string[] = [];
  for (let i = 0; i <= yTicks; i++) {
    const v = yMin + ((yMax - yMin) * i) / yTicks;
    const y = yScale(v);
    const isBase = i === 0;
    gridLines.push(
      `<line x1="${m.left}" y1="${y.toFixed(1)}" x2="${m.left + plotW}" y2="${y.toFixed(1)}" class="${
        isBase ? "axis-baseline" : "axis-grid"
      }"/>`
    );
    gridLines.push(
      `<text x="${m.left - 10}" y="${(y + 4).toFixed(1)}" text-anchor="end" class="axis-tick">${v.toFixed(
        unit === "kPa" ? 0 : unit === "PSI" ? 1 : 2
      )}</text>`
    );
  }

  const xTicks = 5;
  const xLabels: string[] = [];
  for (let i = 0; i <= xTicks; i++) {
    const t = (maxTime * i) / xTicks;
    const x = xScale(t);
    xLabels.push(`<text x="${x.toFixed(1)}" y="${height - 12}" text-anchor="middle" class="axis-tick">${t.toFixed(1)}s</text>`);
  }

  const filteredPath = points
    .map((p, i) => `${i === 0 ? "M" : "L"}${xScale(p.timeSec).toFixed(1)},${yScale(fromKpa(p.filteredKpa, unit)).toFixed(1)}`)
    .join(" ");

  const rawPath = showRaw
    ? points
        .map((p, i) => `${i === 0 ? "M" : "L"}${xScale(p.timeSec).toFixed(1)},${yScale(fromKpa(p.rawKpa, unit)).toFixed(1)}`)
        .join(" ")
    : "";

  const targetVal = fromKpa(targetKpa, unit);
  const targetY = yScale(targetVal);
  const lastPt = points[points.length - 1];
  const lastX = xScale(lastPt.timeSec);
  const lastY = yScale(fromKpa(lastPt.filteredKpa, unit));

  container.innerHTML = `
    <div class="chart-shell">
      <div class="chart-legend" role="list" aria-label="Chart legend">
        <span class="legend-item" role="listitem"><i class="swatch s1"></i>Filtered Pressure (${escapeHtml(unit)})</span>
        ${
          showRaw
            ? `<span class="legend-item" role="listitem"><i class="swatch s2"></i>Raw Pulsed Sensor</span>`
            : ""
        }
        <span class="legend-item" role="listitem"><i class="swatch s3"></i>Target Setpoint (${escapeHtml(
          formatPressure(targetKpa, unit)
        )})</span>
      </div>
      <div class="svg-stage">
        <svg viewBox="0 0 ${width} ${height}" class="curve-svg" role="img" aria-label="Tire pressure inflation curve in ${escapeHtml(
    unit
  )}">
          ${gridLines.join("")}
          ${xLabels.join("")}
          <text x="${m.left}" y="14" class="axis-unit-title">${escapeHtml(unit)}</text>
          <line x1="${m.left}" y1="${targetY.toFixed(1)}" x2="${m.left + plotW}" y2="${targetY.toFixed(1)}" class="target-line"/>
          <text x="${m.left + plotW + 6}" y="${(targetY + 4).toFixed(1)}" class="direct-label">Set ${formatPressureValue(
    targetKpa,
    unit
  )}</text>
          ${showRaw ? `<path d="${rawPath}" class="line-raw"/>` : ""}
          <path d="${filteredPath}" class="line-filtered"/>
          <circle cx="${lastX.toFixed(1)}" cy="${lastY.toFixed(1)}" r="4.5" class="endpoint-dot"/>
          <text x="${(lastX + 8).toFixed(1)}" y="${Math.max(m.top + 12, lastY - 8).toFixed(1)}" class="direct-label-primary">${formatPressureValue(
    lastPt.filteredKpa,
    unit
  )}</text>
          <line x1="${m.left}" y1="${m.top}" x2="${m.left}" y2="${m.top + plotH}" class="crosshair-line" style="display:none"/>
          <circle cx="${m.left}" cy="${m.top}" r="4.5" class="hover-dot" style="display:none"/>
          <rect x="${m.left}" y="${m.top}" width="${plotW}" height="${plotH}" class="hover-capture" fill="transparent"/>
        </svg>
        <div class="chart-tooltip" style="display:none" role="status" aria-live="polite"></div>
      </div>
    </div>
  `;

  const svg = container.querySelector<SVGSVGElement>(".curve-svg");
  const capture = container.querySelector<SVGRectElement>(".hover-capture");
  const crosshair = container.querySelector<SVGLineElement>(".crosshair-line");
  const hoverDot = container.querySelector<SVGCircleElement>(".hover-dot");
  const tooltip = container.querySelector<HTMLDivElement>(".chart-tooltip");
  if (!svg || !capture || !crosshair || !hoverDot || !tooltip) return;

  const updateHover = (clientX: number) => {
    const rect = svg.getBoundingClientRect();
    const svgX = ((clientX - rect.left) / rect.width) * width;
    const clampedX = Math.max(m.left, Math.min(m.left + plotW, svgX));
    const tQuery = ((clampedX - m.left) / plotW) * maxTime;

    let nearest = points[0];
    let bestDist = Infinity;
    for (const p of points) {
      const d = Math.abs(p.timeSec - tQuery);
      if (d < bestDist) {
        bestDist = d;
        nearest = p;
      }
    }

    const px = xScale(nearest.timeSec);
    const py = yScale(fromKpa(nearest.filteredKpa, unit));
    crosshair.setAttribute("x1", px.toFixed(1));
    crosshair.setAttribute("x2", px.toFixed(1));
    crosshair.style.display = "block";
    hoverDot.setAttribute("cx", px.toFixed(1));
    hoverDot.setAttribute("cy", py.toFixed(1));
    hoverDot.style.display = "block";

    tooltip.style.display = "block";
    const pctLeft = (px / width) * 100;
    tooltip.style.left = pctLeft > 65 ? `${pctLeft - 28}%` : `${pctLeft + 3}%`;
    tooltip.innerHTML = `
      <div class="tt-head">t = ${nearest.timeSec.toFixed(1)}s · ${escapeHtml(nearest.state)}</div>
      <div class="tt-row"><span class="swatch s1"></span>Filtered: <strong>${escapeHtml(
        formatPressure(nearest.filteredKpa, unit)
      )}</strong></div>
      <div class="tt-row"><span class="swatch s2"></span>Raw Sensor: <strong>${escapeHtml(
        formatPressure(nearest.rawKpa, unit)
      )}</strong></div>
      <div class="tt-row">3S Pack: <strong>${nearest.batteryV.toFixed(2)} V</strong> · Pump: <strong>${
      nearest.pumpOn ? "ON" : "OFF"
    }</strong></div>
    `;
  };

  capture.addEventListener("mousemove", (ev) => updateHover(ev.clientX));
  capture.addEventListener("mouseleave", () => {
    crosshair.style.display = "none";
    hoverDot.style.display = "none";
    tooltip.style.display = "none";
  });
}
