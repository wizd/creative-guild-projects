import React, { useState } from 'react';
import type { FlavorScores } from '../../shared/types';

export interface RadarSeries {
  id: string;
  label: string;
  colorVar: string;
  scores: FlavorScores;
}

const AXES: { key: keyof FlavorScores; label: string }[] = [
  { key: 'acidity', label: 'Acidity' },
  { key: 'sweetness', label: 'Sweetness' },
  { key: 'body', label: 'Body' },
  { key: 'clarity', label: 'Clarity' },
  { key: 'aftertaste', label: 'Aftertaste' },
  { key: 'balance', label: 'Balance' },
];

export const FlavorRadarChart: React.FC<{ series: RadarSeries[] }> = ({ series }) => {
  const [showTable, setShowTable] = useState(false);

  const size = 340;
  const cx = size / 2;
  const cy = size / 2;
  const maxR = 98;
  const levels = [2, 4, 6, 8, 10];

  const pt = (axisIdx: number, val: number) => {
    const angle = -Math.PI / 2 + (axisIdx * 2 * Math.PI) / AXES.length;
    const r = (Math.max(0, Math.min(10, val)) / 10) * maxR;
    return { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) };
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, marginBottom: 8 }}>
        <div className="chart-legend" style={{ marginBottom: 0 }}>
          {series.map((s) => (
            <span key={s.id} className="legend-item">
              <span className="legend-swatch" style={{ background: s.colorVar }} />
              {s.label}
            </span>
          ))}
        </div>
        <button type="button" className="btn btn-sm" onClick={() => setShowTable((v) => !v)}>
          {showTable ? 'Radar View' : 'Table View'}
        </button>
      </div>

      {showTable ? (
        <table className="data-table">
          <thead>
            <tr>
              <th>Attribute</th>
              {series.map((s) => (
                <th key={s.id}>{s.label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {AXES.map((ax) => (
              <tr key={ax.key}>
                <td>{ax.label}</td>
                {series.map((s) => (
                  <td key={s.id} className="tabular">
                    {s.scores[ax.key].toFixed(1)} / 10
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <svg
          viewBox={`0 0 ${size} ${size}`}
          style={{ width: '100%', maxWidth: 320, height: 'auto', display: 'block', margin: '0 auto' }}
          role="img"
          aria-label="Six-axis coffee flavor sensory radar chart"
        >
          {/* Concentric hexagonal grid rings */}
          {levels.map((lv) => {
            const poly = AXES.map((_, idx) => {
              const p = pt(idx, lv);
              return `${p.x.toFixed(1)},${p.y.toFixed(1)}`;
            }).join(' ');
            return (
              <polygon
                key={lv}
                points={poly}
                fill="none"
                stroke="var(--gridline)"
                strokeWidth={1}
              />
            );
          })}

          {/* Spokes + Labels */}
          {AXES.map((ax, idx) => {
            const outer = pt(idx, 10);
            const lbl = pt(idx, 12.4);
            const anchor = idx === 1 || idx === 2 ? 'start' : idx === 4 || idx === 5 ? 'end' : 'middle';
            const dy = idx === 0 ? -4 : idx === 3 ? 12 : 4;
            return (
              <g key={ax.key}>
                <line x1={cx} y1={cy} x2={outer.x} y2={outer.y} stroke="var(--gridline)" strokeWidth={1} />
                <text
                  x={lbl.x}
                  y={lbl.y + dy}
                  textAnchor={anchor}
                  fontSize={11.5}
                  fontWeight={500}
                  fill="var(--text-secondary)"
                >
                  {ax.label}
                </text>
              </g>
            );
          })}

          {/* Flavor polygons */}
          {series.map((s) => {
            const pts = AXES.map((ax, idx) => pt(idx, s.scores[ax.key]));
            const poly = pts.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ');
            return (
              <g key={s.id}>
                <polygon
                  points={poly}
                  fill={s.colorVar}
                  fillOpacity={0.14}
                  stroke={s.colorVar}
                  strokeWidth={2}
                  strokeLinejoin="round"
                />
                {pts.map((p, i) => (
                  <circle
                    key={i}
                    cx={p.x}
                    cy={p.y}
                    r={3.5}
                    fill={s.colorVar}
                    stroke="var(--surface-1)"
                    strokeWidth={1.5}
                  />
                ))}
              </g>
            );
          })}
        </svg>
      )}
    </div>
  );
};
