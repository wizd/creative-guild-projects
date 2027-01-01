import React from 'react';
import type { IrPulsePair } from '../core/irEngine';

interface WaveformViewProps {
  pulses: IrPulsePair[];
  carrierHz: number;
  label: string;
  hexSummary: string;
}

export const WaveformView: React.FC<WaveformViewProps> = ({
  pulses,
  carrierHz,
  label,
  hexSummary,
}) => {
  const width = 560;
  const height = 74;
  const highY = 16;
  const lowY = 58;

  const displayPulses = pulses.slice(0, 48);
  const totalUs = displayPulses.reduce(
    (acc, p) => acc + Math.min(p.markUs, 9500) + Math.min(p.spaceUs, 4500),
    0
  );
  const scale = totalUs > 0 ? (width - 20) / totalUs : 1;

  let x = 10;
  const pts: string[] = [`${x},${lowY}`];
  for (const p of displayPulses) {
    const mw = Math.max(1.5, Math.min(p.markUs, 9500) * scale);
    const sw = Math.max(1.5, Math.min(p.spaceUs, 4500) * scale);
    pts.push(`${x.toFixed(1)},${highY}`);
    x += mw;
    pts.push(`${x.toFixed(1)},${highY}`);
    pts.push(`${x.toFixed(1)},${lowY}`);
    x += sw;
    pts.push(`${x.toFixed(1)},${lowY}`);
  }

  return (
    <div className="waveform-card" data-testid="waveform-view">
      <div className="waveform-meta">
        <div>
          <span className="eyebrow">RMT 1µS OSCILLOGRAM</span>
          <strong className="waveform-title">{label}</strong>
        </div>
        <div className="waveform-badges">
          <span className="chip">{hexSummary}</span>
          <span className="chip chip-cyan">{(carrierHz / 1000).toFixed(0)} kHz · 33% Duty</span>
          <span className="chip">{pulses.length} symbols</span>
        </div>
      </div>
      <svg viewBox={`0 0 ${width} ${height}`} className="waveform-svg" aria-label="IR Pulse Waveform">
        <line x1="8" y1={highY} x2={width - 8} y2={highY} stroke="rgba(255,255,255,0.08)" strokeDasharray="3 3" />
        <line x1="8" y1={lowY} x2={width - 8} y2={lowY} stroke="rgba(255,255,255,0.08)" />
        <polyline
          fill="none"
          stroke="#fb7185"
          strokeWidth="1.8"
          strokeLinejoin="miter"
          points={pts.join(' ')}
        />
      </svg>
    </div>
  );
};
