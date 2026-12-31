import React from 'react';
import type { AxisId, AxisMappingConfig, MappedAxisRuntime } from '../engine/types';

interface Props {
  mappings: AxisMappingConfig[];
  runtimes: Record<AxisId, MappedAxisRuntime>;
  selectedAxis: AxisId;
  onSelectAxis: (id: AxisId) => void;
  onToggleAxis: (id: AxisId) => void;
  lang: 'zh' | 'en';
}

export const MappingRack: React.FC<Props> = ({
  mappings,
  runtimes,
  selectedAxis,
  onSelectAxis,
  onToggleAxis,
  lang,
}) => {
  return (
    <section className="panel rack-panel" aria-label="Axis Mapping Strips">
      <div className="panel-header">
        <h2>{lang === 'zh' ? '5 轴向 MIDI / OSC 通道条' : '5-Axis MIDI / OSC Channel Strips'}</h2>
        <span className="tag">BLE-MIDI · USB · OSC</span>
      </div>

      <div className="strip-list">
        {mappings.map((m) => {
          const rt = runtimes[m.id];
          const isSelected = m.id === selectedAxis;
          const pct = Math.round(rt.normalized * 100);
          return (
            <div
              key={m.id}
              role="button"
              tabIndex={0}
              data-testid={`strip-${m.id}`}
              className={`strip-card ${isSelected ? 'strip-selected' : ''} ${!m.enabled ? 'strip-disabled' : ''}`}
              onClick={() => onSelectAxis(m.id)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') onSelectAxis(m.id);
              }}
            >
              <div className="strip-top">
                <div className="strip-title">
                  <span className="dot" style={{ background: m.color }} />
                  <strong>{lang === 'zh' ? m.labelZh : m.labelEn}</strong>
                  <span className="muted">→ {m.targetParam}</span>
                </div>
                <div className="strip-meta">
                  <span className="mono">CC{m.midiCc}: {rt.midiCcVal}</span>
                  <button
                    type="button"
                    className={`mini-toggle ${m.enabled ? 'mini-on' : ''}`}
                    onClick={(e) => {
                      e.stopPropagation();
                      onToggleAxis(m.id);
                    }}
                  >
                    {m.enabled ? 'ON' : 'OFF'}
                  </button>
                </div>
              </div>
              <div className="meter-track">
                <div className="meter-fill" style={{ width: `${pct}%`, background: m.color }} />
              </div>
              <div className="strip-foot mono">
                <span>{m.oscAddress}</span>
                <span>{m.shape.toUpperCase()} · DZ {Math.round(m.deadzone * 100)}%</span>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
};
