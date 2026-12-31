import React, { useMemo, useState } from 'react';
import type { RecipeStage, TelemetryPoint } from '../../shared/types';

export interface NamedSeries {
  id: string;
  label: string;
  colorVar: string; // e.g. 'var(--series-1)'
  points: TelemetryPoint[];
}

interface WeightFlowChartsProps {
  series: NamedSeries[];
  guideStages?: RecipeStage[];
  maxDurationSec?: number;
  titlePrefix?: string;
}

function fmtSec(sec: number): string {
  const s = Math.max(0, Math.round(sec));
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return `${m}:${String(rem).padStart(2, '0')}`;
}

export const WeightFlowCharts: React.FC<WeightFlowChartsProps> = ({
  series,
  guideStages = [],
  maxDurationSec,
  titlePrefix = '',
}) => {
  const [hoverSec, setHoverSec] = useState<number | null>(null);
  const [showTable, setShowTable] = useState(false);

  // Compute shared X domain (seconds) and separate single-axis Y domains
  const { xMax, weightMax, flowMax, guidePts } = useMemo(() => {
    let maxT = maxDurationSec ?? 180;
    let maxW = 60;
    let maxF = 6;

    for (const s of series) {
      for (const p of s.points) {
        if (p.tsMs / 1000 > maxT) maxT = p.tsMs / 1000;
        if (p.weightG > maxW) maxW = p.weightG;
        if (p.flowRateGps > maxF) maxF = p.flowRateGps;
      }
    }

    const gPts: { sec: number; weightG: number; label: string }[] = [];
    if (guideStages.length > 0) {
      gPts.push({ sec: 0, weightG: 0, label: 'Start' });
      let prevW = 0;
      for (const st of guideStages) {
        if (st.endSec > maxT) maxT = st.endSec;
        if (st.targetWeightG > maxW) maxW = st.targetWeightG;
        if (st.targetFlowGps > maxF) maxF = st.targetFlowGps + 1;
        const pourSpan = Math.min((st.endSec - st.startSec) * 0.65, Math.max(5, (st.targetWeightG - prevW) / Math.max(1.5, st.targetFlowGps || 4)));
        gPts.push({ sec: st.startSec, weightG: prevW, label: st.label });
        gPts.push({ sec: Math.min(st.endSec, st.startSec + pourSpan), weightG: st.targetWeightG, label: st.label });
        gPts.push({ sec: st.endSec, weightG: st.targetWeightG, label: st.label });
        prevW = st.targetWeightG;
      }
    }

    return {
      xMax: Math.ceil(maxT / 15) * 15,
      weightMax: Math.ceil((maxW * 1.12) / 50) * 50,
      flowMax: Math.max(6, Math.ceil(maxF * 1.25)),
      guidePts: gPts,
    };
  }, [series, guideStages, maxDurationSec]);

  const W = 820;
  const H_WEIGHT = 220;
  const H_FLOW = 155;
  const PAD = { top: 20, right: 62, bottom: 32, left: 52 };
  const plotW = W - PAD.left - PAD.right;

  const xScale = (sec: number) => PAD.left + (Math.min(xMax, Math.max(0, sec)) / xMax) * plotW;
  const yWeight = (g: number) =>
    PAD.top + (H_WEIGHT - PAD.top - PAD.bottom) * (1 - Math.min(weightMax, Math.max(0, g)) / weightMax);
  const yFlow = (f: number) =>
    PAD.top + (H_FLOW - PAD.top - PAD.bottom) * (1 - Math.min(flowMax, Math.max(0, f)) / flowMax);

  const xTicks = useMemo(() => {
    const step = xMax <= 120 ? 30 : 45;
    const out: number[] = [];
    for (let t = 0; t <= xMax; t += step) out.push(t);
    if (out[out.length - 1] !== xMax) out.push(xMax);
    return out;
  }, [xMax]);

  const weightTicks = [0, 0.25, 0.5, 0.75, 1].map((f) => Math.round(weightMax * f));
  const flowTicks = [0, 0.33, 0.66, 1].map((f) => Math.round(flowMax * f * 10) / 10);

  const handleMouseMove = (e: React.MouseEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const relX = ((e.clientX - rect.left) / rect.width) * W;
    const sec = ((relX - PAD.left) / plotW) * xMax;
    if (sec >= 0 && sec <= xMax) {
      setHoverSec(Math.round(sec));
    } else {
      setHoverSec(null);
    }
  };

  // Sample nearest point per series at hoverSec
  const hoverReadouts = useMemo(() => {
    if (hoverSec === null) return [];
    return series.map((s) => {
      if (s.points.length === 0) return { label: s.label, colorVar: s.colorVar, weightG: 0, flowRateGps: 0 };
      let best = s.points[0];
      let bestDist = Infinity;
      for (const p of s.points) {
        const d = Math.abs(p.tsMs / 1000 - hoverSec);
        if (d < bestDist) {
          bestDist = d;
          best = p;
        }
      }
      return {
        label: s.label,
        colorVar: s.colorVar,
        weightG: best.weightG,
        flowRateGps: best.flowRateGps,
      };
    });
  }, [hoverSec, series]);

  // Summary table rows sampled every 15s (WCAG-clean table view twin)
  const tableRows = useMemo(() => {
    const primary = series[0];
    if (!primary || primary.points.length === 0) return [];
    const rows: { sec: number; values: { weightG: number; flowRateGps: number }[] }[] = [];
    for (let t = 0; t <= xMax; t += 15) {
      const values = series.map((s) => {
        if (s.points.length === 0) return { weightG: 0, flowRateGps: 0 };
        let best = s.points[0];
        let bestDist = Infinity;
        for (const p of s.points) {
          const d = Math.abs(p.tsMs / 1000 - t);
          if (d < bestDist) {
            bestDist = d;
            best = p;
          }
        }
        return { weightG: best.weightG, flowRateGps: best.flowRateGps };
      });
      rows.push({ sec: t, values });
    }
    return rows;
  }, [series, xMax]);

  const guidePath = guidePts
    .map((pt, i) => `${i === 0 ? 'M' : 'L'} ${xScale(pt.sec).toFixed(1)} ${yWeight(pt.weightG).toFixed(1)}`)
    .join(' ');

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 8 }}>
        <div className="chart-legend" style={{ marginBottom: 0 }}>
          {series.map((s) => (
            <span key={s.id} className="legend-item">
              <span className="legend-swatch" style={{ background: s.colorVar }} />
              {s.label}
            </span>
          ))}
          {guideStages.length > 0 && (
            <span className="legend-item">
              <span className="legend-swatch dashed" style={{ color: 'var(--series-2)' }} />
              Recipe Target Guide
            </span>
          )}
        </div>
        <button
          type="button"
          className="btn btn-sm"
          onClick={() => setShowTable((v) => !v)}
          data-testid="toggle-curve-table"
        >
          {showTable ? 'Chart View' : 'Table View'}
        </button>
      </div>

      {showTable ? (
        <div style={{ overflowX: 'auto' }}>
          <table className="data-table" data-testid="curve-data-table">
            <thead>
              <tr>
                <th>Time</th>
                {series.map((s) => (
                  <React.Fragment key={s.id}>
                    <th>{s.label} Weight (g)</th>
                    <th>{s.label} Flow (g/s)</th>
                  </React.Fragment>
                ))}
              </tr>
            </thead>
            <tbody>
              {tableRows.length === 0 ? (
                <tr>
                  <td colSpan={1 + series.length * 2} style={{ color: 'var(--text-muted)' }}>
                    Start the simulator or connect a BrewFlow scale to record telemetry points.
                  </td>
                </tr>
              ) : (
                tableRows.map((row) => (
                  <tr key={row.sec}>
                    <td className="tabular">{fmtSec(row.sec)}</td>
                    {row.values.map((v, idx) => (
                      <React.Fragment key={idx}>
                        <td className="tabular">{v.weightG.toFixed(1)}</td>
                        <td className="tabular">{v.flowRateGps.toFixed(1)}</td>
                      </React.Fragment>
                    ))}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      ) : (
        <>
          {/* Chart 1: Cumulative Weight (g) — Single Y-Axis */}
          <div style={{ position: 'relative' }}>
            <div style={{ fontSize: 12.5, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 4 }}>
              {titlePrefix}Cumulative Weight (g)
            </div>
            <svg
              viewBox={`0 0 ${W} ${H_WEIGHT}`}
              style={{ width: '100%', height: 'auto', display: 'block', overflow: 'visible' }}
              onMouseMove={handleMouseMove}
              onMouseLeave={() => setHoverSec(null)}
              role="img"
              aria-label="Cumulative coffee weight over time in grams"
            >
              {/* Solid hairline gridlines */}
              {weightTicks.map((t) => {
                const y = yWeight(t);
                return (
                  <g key={t}>
                    <line x1={PAD.left} x2={W - PAD.right} y1={y} y2={y} stroke="var(--gridline)" strokeWidth={1} />
                    <text
                      x={PAD.left - 8}
                      y={y + 4}
                      textAnchor="end"
                      fontSize={11}
                      fill="var(--text-muted)"
                      className="tabular"
                    >
                      {t}g
                    </text>
                  </g>
                );
              })}

              {/* Bloom & Stage vertical guides */}
              {guideStages.map((st, idx) => {
                const x = xScale(st.startSec);
                return (
                  <g key={idx}>
                    {st.startSec > 0 && (
                      <line
                        x1={x}
                        x2={x}
                        y1={PAD.top}
                        y2={H_WEIGHT - PAD.bottom}
                        stroke="var(--gridline)"
                        strokeWidth={1}
                      />
                    )}
                    {idx === 0 && (
                      <text x={xScale(st.endSec)} y={PAD.top + 11} textAnchor="end" fontSize={10.5} fill="var(--text-muted)">
                        Bloom {st.targetWeightG}g
                      </text>
                    )}
                  </g>
                );
              })}

              {/* Recipe target guide line (dashed = target/projection) */}
              {guidePath && (
                <path
                  d={guidePath}
                  fill="none"
                  stroke="var(--series-2)"
                  strokeWidth={1.75}
                  strokeDasharray="5 4"
                  opacity={0.85}
                />
              )}

              {/* Data series lines (2px stroke) */}
              {series.map((s, sIdx) => {
                if (s.points.length === 0) return null;
                const d = s.points
                  .map((p, i) => `${i === 0 ? 'M' : 'L'} ${xScale(p.tsMs / 1000).toFixed(1)} ${yWeight(p.weightG).toFixed(1)}`)
                  .join(' ');
                const last = s.points[s.points.length - 1];
                const endX = xScale(last.tsMs / 1000);
                const endY = yWeight(last.weightG);
                const labelY = Math.max(PAD.top + 10, Math.min(H_WEIGHT - PAD.bottom - 4, endY + 4 + (sIdx % 2 === 0 ? -4 : 11)));
                return (
                  <g key={s.id}>
                    <path d={d} fill="none" stroke={s.colorVar} strokeWidth={2.2} strokeLinejoin="round" strokeLinecap="round" />
                    <circle
                      cx={endX}
                      cy={endY}
                      r={4}
                      fill={s.colorVar}
                      stroke="var(--surface-1)"
                      strokeWidth={2}
                    />
                    <text
                      x={endX + 7}
                      y={labelY}
                      fontSize={11}
                      fontWeight={600}
                      fill="var(--text-primary)"
                    >
                      {last.weightG.toFixed(1)}g
                    </text>
                  </g>
                );
              })}

              {/* X-axis baseline & ticks */}
              <line
                x1={PAD.left}
                x2={W - PAD.right}
                y1={H_WEIGHT - PAD.bottom}
                y2={H_WEIGHT - PAD.bottom}
                stroke="var(--axis-line)"
                strokeWidth={1}
              />
              {xTicks.map((t) => (
                <text
                  key={t}
                  x={xScale(t)}
                  y={H_WEIGHT - 10}
                  textAnchor="middle"
                  fontSize={11}
                  fill="var(--text-muted)"
                  className="tabular"
                >
                  {fmtSec(t)}
                </text>
              ))}

              {/* Synchronized crosshair */}
              {hoverSec !== null && (
                <line
                  x1={xScale(hoverSec)}
                  x2={xScale(hoverSec)}
                  y1={PAD.top}
                  y2={H_WEIGHT - PAD.bottom}
                  stroke="var(--axis-line)"
                  strokeWidth={1.25}
                />
              )}
            </svg>
          </div>

          {/* Chart 2: Instantaneous Flow Rate (g/s) — Separate Single Y-Axis */}
          <div style={{ position: 'relative' }}>
            <div style={{ fontSize: 12.5, fontWeight: 600, color: 'var(--text-secondary)', marginBottom: 4 }}>
              {titlePrefix}Pour Flow Rate (g/s)
            </div>
            <svg
              viewBox={`0 0 ${W} ${H_FLOW}`}
              style={{ width: '100%', height: 'auto', display: 'block', overflow: 'visible' }}
              onMouseMove={handleMouseMove}
              onMouseLeave={() => setHoverSec(null)}
              role="img"
              aria-label="Pour-over flow rate over time in grams per second"
            >
              {/* Subtle ideal pour-rate zone (3.5 - 6.0 g/s) when single live guide active */}
              {guideStages.length > 0 && (
                <rect
                  x={PAD.left}
                  y={yFlow(Math.min(flowMax, 6.0))}
                  width={plotW}
                  height={Math.max(0, yFlow(3.5) - yFlow(Math.min(flowMax, 6.0)))}
                  fill="var(--series-3)"
                  opacity={0.08}
                />
              )}

              {flowTicks.map((t) => {
                const y = yFlow(t);
                return (
                  <g key={t}>
                    <line x1={PAD.left} x2={W - PAD.right} y1={y} y2={y} stroke="var(--gridline)" strokeWidth={1} />
                    <text
                      x={PAD.left - 8}
                      y={y + 4}
                      textAnchor="end"
                      fontSize={11}
                      fill="var(--text-muted)"
                      className="tabular"
                    >
                      {t.toFixed(1)}
                    </text>
                  </g>
                );
              })}

              {series.map((s, sIdx) => {
                if (s.points.length === 0) return null;
                const d = s.points
                  .map((p, i) => `${i === 0 ? 'M' : 'L'} ${xScale(p.tsMs / 1000).toFixed(1)} ${yFlow(p.flowRateGps).toFixed(1)}`)
                  .join(' ');
                const strokeColor = series.length === 1 ? 'var(--series-3)' : s.colorVar;
                const peak = s.points.reduce((acc, p) => (p.flowRateGps > acc.flowRateGps ? p : acc), s.points[0]);
                return (
                  <g key={s.id}>
                    <path d={d} fill="none" stroke={strokeColor} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
                    {peak.flowRateGps > 0.5 && sIdx === 0 && (
                      <>
                        <circle
                          cx={xScale(peak.tsMs / 1000)}
                          cy={yFlow(peak.flowRateGps)}
                          r={3.5}
                          fill={strokeColor}
                          stroke="var(--surface-1)"
                          strokeWidth={2}
                        />
                        <text
                          x={xScale(peak.tsMs / 1000) + 7}
                          y={Math.max(PAD.top + 10, yFlow(peak.flowRateGps) - 4)}
                          fontSize={10.5}
                          fill="var(--text-primary)"
                        >
                          Peak {peak.flowRateGps.toFixed(1)} g/s
                        </text>
                      </>
                    )}
                  </g>
                );
              })}

              <line
                x1={PAD.left}
                x2={W - PAD.right}
                y1={H_FLOW - PAD.bottom}
                y2={H_FLOW - PAD.bottom}
                stroke="var(--axis-line)"
                strokeWidth={1}
              />
              {xTicks.map((t) => (
                <text
                  key={t}
                  x={xScale(t)}
                  y={H_FLOW - 10}
                  textAnchor="middle"
                  fontSize={11}
                  fill="var(--text-muted)"
                  className="tabular"
                >
                  {fmtSec(t)}
                </text>
              ))}

              {hoverSec !== null && (
                <line
                  x1={xScale(hoverSec)}
                  x2={xScale(hoverSec)}
                  y1={PAD.top}
                  y2={H_FLOW - PAD.bottom}
                  stroke="var(--axis-line)"
                  strokeWidth={1.25}
                />
              )}
            </svg>

            {/* Crosshair Hover Readout Bar */}
            {hoverSec !== null && hoverReadouts.length > 0 && (
              <div
                style={{
                  marginTop: 6,
                  padding: '6px 12px',
                  borderRadius: 8,
                  background: 'var(--surface-2)',
                  border: '1px solid var(--border-hairline)',
                  fontSize: 12,
                  display: 'flex',
                  flexWrap: 'wrap',
                  gap: 14,
                  alignItems: 'center',
                }}
              >
                <strong className="tabular">@ {fmtSec(hoverSec)}</strong>
                {hoverReadouts.map((r) => (
                  <span key={r.label} style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
                    <span className="legend-swatch" style={{ background: r.colorVar }} />
                    <span>{r.label}:</span>
                    <span className="tabular" style={{ fontWeight: 600 }}>
                      {r.weightG.toFixed(1)}g · {r.flowRateGps.toFixed(1)} g/s
                    </span>
                  </span>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
};
