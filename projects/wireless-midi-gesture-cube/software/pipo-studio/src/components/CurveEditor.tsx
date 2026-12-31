import React from 'react';
import { sampleCurvePolyline } from '../engine/curveMapper';
import type { AxisMappingConfig, CurveShape, MappedAxisRuntime } from '../engine/types';

interface Props {
  mapping: AxisMappingConfig;
  runtime: MappedAxisRuntime;
  onChange: (updated: AxisMappingConfig) => void;
  lang: 'zh' | 'en';
}

export const CurveEditor: React.FC<Props> = ({ mapping, runtime, onChange, lang }) => {
  const W = 320;
  const H = 175;
  const pad = 22;
  const innerW = W - pad * 2;
  const innerH = H - pad * 2;

  const pts = sampleCurvePolyline(mapping, 96);
  const pathD = pts
    .map((p, idx) => {
      const sx = pad + p.x * innerW;
      const sy = H - pad - p.y * innerH;
      return `${idx === 0 ? 'M' : 'L'} ${sx.toFixed(1)} ${sy.toFixed(1)}`;
    })
    .join(' ');

  const inNorm = Math.max(0, Math.min(1, (runtime.raw - mapping.inMin) / (mapping.inMax - mapping.inMin || 1)));
  const curX = pad + inNorm * innerW;
  const curY = H - pad - runtime.normalized * innerH;

  // Deadzone highlight rectangle
  const dzX = mapping.bipolar ? pad + (0.5 - mapping.deadzone * 0.5) * innerW : pad;
  const dzW = mapping.bipolar ? mapping.deadzone * innerW : mapping.deadzone * innerW;

  const shapes: Array<{ id: CurveShape; label: string }> = [
    { id: 'linear', label: 'Linear' },
    { id: 'exponential', label: 'Exp' },
    { id: 'scurve', label: 'S-Curve' },
    { id: 'stepped', label: 'Stepped' },
  ];

  return (
    <section className="panel curve-panel" aria-label="Curve Mapping Editor">
      <div className="panel-header">
        <div>
          <h2>
            {lang === 'zh' ? '曲线映射编辑器' : 'Curve Mapping Editor'} ·{' '}
            <span style={{ color: mapping.color }}>{lang === 'zh' ? mapping.labelZh : mapping.labelEn}</span>
          </h2>
          <p className="subtitle">
            MIDI Ch {mapping.midiChannel} · CC #{mapping.midiCc} → {mapping.oscAddress}
          </p>
        </div>
        <div className="cc-badge" style={{ borderColor: mapping.color }} data-testid="selected-cc-badge">
          CC {runtime.midiCcVal}
        </div>
      </div>

      <svg className="curve-svg" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Axis Transfer Curve">
        <rect x={pad} y={pad} width={innerW} height={innerH} fill="#0a1220" stroke="#243247" strokeWidth="1" rx="4" />

        {/* Grid lines */}
        {[0.25, 0.5, 0.75].map((t) => (
          <g key={t}>
            <line
              x1={pad + t * innerW}
              y1={pad}
              x2={pad + t * innerW}
              y2={H - pad}
              stroke="#1a263a"
              strokeDasharray="3,3"
            />
            <line
              x1={pad}
              y1={H - pad - t * innerH}
              x2={W - pad}
              y2={H - pad - t * innerH}
              stroke="#1a263a"
              strokeDasharray="3,3"
            />
          </g>
        ))}

        {/* Deadzone band */}
        {mapping.deadzone > 0 && (
          <rect
            x={dzX}
            y={pad}
            width={Math.max(1, dzW)}
            height={innerH}
            fill="rgba(249, 115, 22, 0.16)"
            stroke="rgba(249, 115, 22, 0.45)"
            strokeDasharray="3,2"
          />
        )}

        {/* Transfer curve */}
        <path d={pathD} fill="none" stroke={mapping.color} strokeWidth="2.6" strokeLinejoin="round" />

        {/* Live crosshair */}
        <line x1={curX} y1={pad} x2={curX} y2={H - pad} stroke="rgba(255,255,255,0.22)" strokeDasharray="2,2" />
        <line x1={pad} y1={curY} x2={W - pad} y2={curY} stroke="rgba(255,255,255,0.22)" strokeDasharray="2,2" />
        <circle cx={curX} cy={curY} r="5.5" fill={mapping.color} stroke="#ffffff" strokeWidth="2" />

        {/* Axis labels */}
        <text x={pad} y={H - 6} fill="#7d8fa8" fontSize="9.5" fontFamily="monospace">
          IN {mapping.inMin}
        </text>
        <text x={W - pad} y={H - 6} textAnchor="end" fill="#7d8fa8" fontSize="9.5" fontFamily="monospace">
          {mapping.inMax}
        </text>
        <text x={pad + 4} y={pad + 11} fill="#7d8fa8" fontSize="9.5" fontFamily="monospace">
          OUT {mapping.outMax}
        </text>
        <text x={pad + 4} y={H - pad - 4} fill="#7d8fa8" fontSize="9.5" fontFamily="monospace">
          {mapping.outMin}
        </text>
      </svg>

      <div className="shape-selector" role="group" aria-label="Curve Shape">
        {shapes.map((s) => (
          <button
            key={s.id}
            type="button"
            data-testid={`shape-${s.id}`}
            className={`pill ${mapping.shape === s.id ? 'pill-active' : ''}`}
            onClick={() => onChange({ ...mapping, shape: s.id })}
          >
            {s.label}
          </button>
        ))}
        <button
          type="button"
          data-testid="btn-invert-curve"
          className={`pill ${mapping.invert ? 'pill-warn' : ''}`}
          onClick={() => onChange({ ...mapping, invert: !mapping.invert })}
        >
          {lang === 'zh' ? '反向' : 'Invert'}
        </button>
      </div>

      <div className="editor-grid">
        <label className="field">
          <span>{lang === 'zh' ? '死区 Deadzone' : 'Deadzone'} ({Math.round(mapping.deadzone * 100)}%)</span>
          <input
            type="range"
            min={0}
            max={40}
            step={1}
            value={Math.round(mapping.deadzone * 100)}
            data-testid="input-deadzone"
            onChange={(e) => onChange({ ...mapping, deadzone: Number(e.target.value) / 100 })}
          />
        </label>

        {mapping.shape === 'exponential' && (
          <label className="field">
            <span>{lang === 'zh' ? '指数 Gamma' : 'Exponent'} ({mapping.exponent.toFixed(2)})</span>
            <input
              type="range"
              min={25}
              max={400}
              step={5}
              value={Math.round(mapping.exponent * 100)}
              data-testid="input-exponent"
              onChange={(e) => onChange({ ...mapping, exponent: Number(e.target.value) / 100 })}
            />
          </label>
        )}

        {mapping.shape === 'stepped' && (
          <label className="field">
            <span>{lang === 'zh' ? '量化阶数 Steps' : 'Steps'} ({mapping.steps})</span>
            <input
              type="range"
              min={2}
              max={16}
              step={1}
              value={mapping.steps}
              data-testid="input-steps"
              onChange={(e) => onChange({ ...mapping, steps: Number(e.target.value) })}
            />
          </label>
        )}

        <label className="field">
          <span>MIDI CC #</span>
          <input
            type="number"
            min={0}
            max={127}
            value={mapping.midiCc}
            data-testid="input-midi-cc"
            onChange={(e) => onChange({ ...mapping, midiCc: Math.max(0, Math.min(127, Number(e.target.value) || 0)) })}
          />
        </label>

        <label className="field">
          <span>MIDI Ch</span>
          <input
            type="number"
            min={1}
            max={16}
            value={mapping.midiChannel}
            onChange={(e) =>
              onChange({ ...mapping, midiChannel: Math.max(1, Math.min(16, Number(e.target.value) || 1)) })
            }
          />
        </label>

        <label className="field">
          <span>OSC Path</span>
          <input
            type="text"
            value={mapping.oscAddress}
            onChange={(e) => onChange({ ...mapping, oscAddress: e.target.value })}
          />
        </label>
      </div>
    </section>
  );
};
