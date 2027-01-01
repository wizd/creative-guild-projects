import React from 'react';

interface DomeVisualizerProps {
  pulseSeq: number;
  learning: boolean;
  temperatureC: number;
  humidityRh: number;
  acCooling: boolean;
  lastProtocol: string;
}

const PERIMETER_ANGLES = [-18, 54, 126, 198, 270];

export const DomeVisualizer: React.FC<DomeVisualizerProps> = ({
  pulseSeq,
  learning,
  temperatureC,
  humidityRh,
  acCooling,
  lastProtocol,
}) => {
  const cx = 140;
  const cy = 140;
  const rLed = 74;

  return (
    <div className="dome-viz-card" data-testid="dome-visualizer">
      <div className="dome-viz-header">
        <div>
          <span className="eyebrow">HARDWARE TWIN · Ø64MM PCB</span>
          <h3>360° 全向红外发射阵列</h3>
        </div>
        <span className={`pill ${learning ? 'pill-amber' : 'pill-emerald'}`}>
          {learning ? 'RX 38kHz 录码监听中' : '6× 940nm 就绪'}
        </span>
      </div>

      <div className="dome-svg-wrap">
        <svg viewBox="0 0 280 280" className="dome-svg" aria-label="360-degree IR-Blaster Hub Hardware Radar">
          <defs>
            <radialGradient id="domeGlass" cx="45%" cy="38%" r="60%">
              <stop offset="0%" stopColor="#3b1d2e" stopOpacity="0.65" />
              <stop offset="55%" stopColor="#161922" stopOpacity="0.92" />
              <stop offset="100%" stopColor="#0b0d12" stopOpacity="1" />
            </radialGradient>
            <radialGradient id="irGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#ff3366" stopOpacity="0.95" />
              <stop offset="100%" stopColor="#ff3366" stopOpacity="0" />
            </radialGradient>
          </defs>

          {/* 10m 360-degree range radar rings */}
          <circle cx={cx} cy={cy} r="126" fill="none" stroke="rgba(255, 51, 102, 0.14)" strokeDasharray="3 5" />
          <circle cx={cx} cy={cy} r="104" fill="none" stroke="rgba(56, 189, 248, 0.15)" strokeDasharray="2 4" />

          {/* Animated 360° IR blast ripple */}
          {pulseSeq > 0 && (
            <g key={pulseSeq} className="ir-wave-group">
              <circle cx={cx} cy={cy} r="88" className="ir-blast-ring" />
              <circle cx={cx} cy={cy} r="88" className="ir-blast-ring ir-blast-ring-2" />
            </g>
          )}

          {/* Outer Ø70mm matte obsidian housing rim */}
          <circle cx={cx} cy={cy} r="94" fill="#13161f" stroke="#2d3446" strokeWidth="2.5" />
          {/* Ø64mm circular matte-black ENIG PCB */}
          <circle cx={cx} cy={cy} r="86" fill="url(#domeGlass)" stroke="#38bdf8" strokeOpacity="0.35" strokeWidth="1.2" />

          {/* USB-C connector at bottom (+90 deg) */}
          <rect x={cx - 12} y={cy + 75} width="24" height="14" rx="3" fill="#94a3b8" stroke="#cbd5e1" strokeWidth="1" />
          <text x={cx} y={cy + 102} textAnchor="middle" fontSize="8" fill="#94a3b8" fontFamily="monospace">
            USB-C 5V
          </text>

          {/* ESP32-C3-MINI-1-N4 shield */}
          <rect x={cx - 24} y={cy - 44} width="48" height="32" rx="3" fill="#1f2937" stroke="#64748b" strokeWidth="1.2" />
          <text x={cx} y={cy - 25} textAnchor="middle" fontSize="8.5" fill="#e2e8f0" fontFamily="monospace" fontWeight="700">
            ESP32-C3
          </text>

          {/* VS1838B 38kHz IR Receiver */}
          <rect
            x={cx - 34}
            y={cy + 20}
            width="20"
            height="14"
            rx="2.5"
            fill={learning ? '#f59e0b' : '#334155'}
            stroke={learning ? '#fde68a' : '#94a3b8'}
            strokeWidth="1.2"
          />
          <text x={cx - 24} y={cy + 44} textAnchor="middle" fontSize="7.5" fill="#cbd5e1" fontFamily="monospace">
            VS1838B
          </text>

          {/* SHT40 Climate Sensor + thermal slot */}
          <line x1={cx + 46} y1={cy + 6} x2={cx + 46} y2={cy + 26} stroke="#0b0d12" strokeWidth="3" strokeLinecap="round" />
          <rect x={cx + 52} y={cy + 11} width="10" height="10" rx="1.5" fill="#0ea5e9" stroke="#bae6fd" strokeWidth="1" />
          <text x={cx + 56} y={cy + 31} textAnchor="middle" fontSize="7.5" fill="#7dd3fc" fontFamily="monospace">
            SHT40
          </text>

          {/* 5x Perimeter 940nm High-Power IR LEDs (exact 72° spacing) */}
          {PERIMETER_ANGLES.map((deg, idx) => {
            const rad = (deg * Math.PI) / 180;
            const lx = cx + rLed * Math.cos(rad);
            const ly = cy + rLed * Math.sin(rad);
            const bx = cx + (rLed + 24) * Math.cos(rad);
            const by = cy + (rLed + 24) * Math.sin(rad);
            return (
              <g key={deg}>
                <line
                  x1={lx}
                  y1={ly}
                  x2={bx}
                  y2={by}
                  stroke="#ff3366"
                  strokeOpacity={pulseSeq > 0 ? 0.7 : 0.25}
                  strokeWidth="2.4"
                  strokeLinecap="round"
                />
                <circle cx={lx} cy={ly} r="10" fill="url(#irGlow)" opacity={pulseSeq > 0 ? 0.9 : 0.35} />
                <circle cx={lx} cy={ly} r="4.8" fill="#ff3366" stroke="#fecdd3" strokeWidth="1.2" />
                <text x={lx} y={ly - 9} textAnchor="middle" fontSize="7.5" fill="#fda4af" fontFamily="monospace">
                  D{idx + 1}
                </text>
              </g>
            );
          })}

          {/* 1x Zenith Top-Firing 940nm IR LED at Center */}
          <circle cx={cx} cy={cy + 4} r="14" fill="url(#irGlow)" opacity={pulseSeq > 0 ? 0.95 : 0.45} />
          <circle cx={cx} cy={cy + 4} r="5.5" fill="#ff3366" stroke="#fff1f2" strokeWidth="1.5" />
          <text x={cx} y={cy + 18} textAnchor="middle" fontSize="7.5" fill="#fda4af" fontFamily="monospace">
            D6 Zenith
          </text>
        </svg>
      </div>

      <div className="dome-metrics-grid">
        <div className="metric-box">
          <span className="metric-label">SHT40 室温</span>
          <strong className="metric-val" data-testid="sht40-temp-display">
            {temperatureC.toFixed(1)}°C
          </strong>
        </div>
        <div className="metric-box">
          <span className="metric-label">相对湿度</span>
          <strong className="metric-val">{humidityRh.toFixed(0)}% RH</strong>
        </div>
        <div className="metric-box">
          <span className="metric-label">空调联动</span>
          <strong className={`metric-val ${acCooling ? 'text-cyan' : 'text-muted'}`} data-testid="ac-state-display">
            {acCooling ? '制冷运行' : '待机'}
          </strong>
        </div>
        <div className="metric-box">
          <span className="metric-label">最近协议</span>
          <strong className="metric-val text-rose">{lastProtocol}</strong>
        </div>
      </div>
    </div>
  );
};
