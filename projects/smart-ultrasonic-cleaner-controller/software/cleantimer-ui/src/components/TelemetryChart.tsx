import React from 'react';
import { HARD_OVER_TEMP_C } from '../domain/recipes';
import { TelemetryPoint } from '../domain/simulator';

interface Props {
  history: TelemetryPoint[];
  targetTempC: number;
  heaterEnabled: boolean;
}

export const TelemetryChart: React.FC<Props> = ({ history, targetTempC, heaterEnabled }) => {
  const W = 620;
  const H = 200;
  const padL = 42;
  const padR = 16;
  const padT = 18;
  const padB = 28;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const minT = 15;
  const maxT = 66;
  const maxX = Math.max(30, history[history.length - 1]?.tSec ?? 30);
  const minX = Math.max(0, maxX - 180);

  const sx = (tSec: number) => padL + ((tSec - minX) / Math.max(1, maxX - minX)) * plotW;
  const sy = (tempC: number) =>
    padT + plotH - ((Math.max(minT, Math.min(maxT, tempC)) - minT) / (maxT - minT)) * plotH;

  const tempPath = history
    .map((p, i) => `${i === 0 ? 'M' : 'L'} ${sx(p.tSec).toFixed(1)} ${sy(p.tempC).toFixed(1)}`)
    .join(' ');

  const hardLimitY = sy(HARD_OVER_TEMP_C);
  const targetY = sy(targetTempC);

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h3>实时槽体水温、PID 加热与超声除气遥测 · Live Telemetry</h3>
          <p className="card-sub">实线：DS18B20 槽体水温 · 虚线：目标温控 · 红线：60°C 强制断电红线</p>
        </div>
        <div className="legend-row">
          <span className="lg-item"><i style={{ background: '#38bdf8' }} />水温 °C</span>
          <span className="lg-item"><i style={{ background: '#10b981' }} />超声脉冲</span>
          <span className="lg-item"><i style={{ background: '#ef4444' }} />60°C 断电</span>
        </div>
      </div>

      <svg viewBox={`0 0 ${W} ${H}`} className="telemetry-svg" role="img" aria-label="Tank temperature telemetry chart">
        {[20, 30, 40, 50, 60].map((tick) => {
          const y = sy(tick);
          return (
            <g key={tick}>
              <line x1={padL} y1={y} x2={W - padR} y2={y} stroke="#1e293b" strokeWidth="1" />
              <text x={padL - 6} y={y + 3} textAnchor="end" fill="#94a3b8" fontSize="10">
                {tick}°
              </text>
            </g>
          );
        })}

        {/* Ultrasonic Degas active background pulses */}
        {history.map((p, i) => {
          if (!p.usActive || i === 0) return null;
          const x1 = sx(history[i - 1].tSec);
          const x2 = sx(p.tSec);
          return (
            <rect
              key={`us-${p.tSec}-${i}`}
              x={x1}
              y={H - padB - 14}
              width={Math.max(2, x2 - x1)}
              height={12}
              fill="rgba(16, 185, 129, 0.45)"
            />
          );
        })}

        {/* 60°C Hard Safety Interlock Ceiling */}
        <line
          x1={padL}
          y1={hardLimitY}
          x2={W - padR}
          y2={hardLimitY}
          stroke="#ef4444"
          strokeWidth="1.6"
          strokeDasharray="6 4"
        />
        <text x={W - padR - 4} y={hardLimitY - 4} textAnchor="end" fill="#fca5a5" fontSize="10">
          60.0°C HARD CUTOFF
        </text>

        {/* Target Temperature Line */}
        {heaterEnabled && (
          <line
            x1={padL}
            y1={targetY}
            x2={W - padR}
            y2={targetY}
            stroke="#f59e0b"
            strokeWidth="1.3"
            strokeDasharray="4 4"
          />
        )}

        {/* Temperature curve */}
        {history.length > 1 && (
          <path d={tempPath} fill="none" stroke="#38bdf8" strokeWidth="2.5" strokeLinecap="round" />
        )}

        {/* Latest point marker */}
        {history.length > 0 && (
          <circle
            cx={sx(history[history.length - 1].tSec)}
            cy={sy(history[history.length - 1].tempC)}
            r="4"
            fill="#38bdf8"
            stroke="#0f172a"
            strokeWidth="1.5"
          />
        )}

        <text x={padL} y={H - 6} fill="#94a3b8" fontSize="10">
          {minX}s
        </text>
        <text x={W - padR} y={H - 6} textAnchor="end" fill="#94a3b8" fontSize="10">
          {maxX}s (US Pulse Strip ↑)
        </text>
      </svg>
    </div>
  );
};
