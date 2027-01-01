import React, { useEffect, useRef } from "react";
import { GimbalTelemetry, MECHANICAL_LIMITS } from "../core/gimbalEngine";
import { Lang, STRINGS } from "../core/i18n";

export interface TelemetrySample {
  pan: number;
  tilt: number;
  panVel: number;
  tiltVel: number;
}

interface Props {
  lang: Lang;
  telemetry: GimbalTelemetry;
  history: TelemetrySample[];
}

export const GimbalVisualizer: React.FC<Props> = ({ lang, telemetry, history }) => {
  const waveRef = useRef<HTMLCanvasElement | null>(null);
  const t = STRINGS[lang];

  // Draw live S-curve telemetry waveform
  useEffect(() => {
    const canvas = waveRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const W = canvas.width;
    const H = canvas.height;
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = "#0b1120";
    ctx.fillRect(0, 0, W, H);

    // Zero baseline
    ctx.strokeStyle = "rgba(148,163,184,0.18)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, H / 2);
    ctx.lineTo(W, H / 2);
    ctx.stroke();

    if (history.length < 2) return;

    const plotLine = (selector: (s: TelemetrySample) => number, scale: number, color: string) => {
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      for (let i = 0; i < history.length; i++) {
        const x = (i / (history.length - 1)) * W;
        const y = H / 2 - (selector(history[i]) / scale) * (H * 0.44);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
    };

    plotLine((s) => s.pan, 140, "#38bdf8");
    plotLine((s) => s.tilt, 95, "#ea7a36");
    plotLine((s) => s.panVel, 140, "rgba(16, 185, 129, 0.72)");
  }, [history]);

  // Pan radar coordinates (0 deg = UP / front -Y)
  const panRad = ((telemetry.pan - 90) * Math.PI) / 180;
  const panX = 64 + Math.cos(panRad) * 44;
  const panY = 64 + Math.sin(panRad) * 44;

  // Tilt side-view coordinates (SVG +Y is down: 180°=front 0°, 240°=+60° up, 90°=-90° down at PAD)
  const tiltRad = ((telemetry.tilt + 180) * Math.PI) / 180;
  const tiltX = 68 + Math.cos(tiltRad) * 44;
  const tiltY = 64 + Math.sin(tiltRad) * 44;

  const rgbArcAngles = [-50, -32, -15, 15, 32, 50];

  return (
    <div className="viz-grid">
      {/* Pan Radar */}
      <div className="card viz-card">
        <div className="card-head">
          <span>{t.panRadar}</span>
          <strong className="mono accent-sky" data-testid="readout-pan">
            {telemetry.pan.toFixed(1)}°
          </strong>
        </div>
        <svg viewBox="0 0 128 128" className="gauge-svg">
          <circle cx="64" cy="64" r="50" fill="#0b1120" stroke="#1e293b" strokeWidth="2" />
          {/* Hard stop dead zone (+140..-140 rear) */}
          <path d="M 64 64 L 96 102 A 50 50 0 0 1 32 102 Z" fill="rgba(239,68,68,0.16)" />
          <circle cx="64" cy="64" r="34" fill="none" stroke="#1e293b" strokeDasharray="3,3" />
          {/* Heading vector */}
          <line x1="64" y1="64" x2={panX} y2={panY} stroke="#38bdf8" strokeWidth="3" strokeLinecap="round" />
          <circle cx={panX} cy={panY} r="4.5" fill="#38bdf8" />
          <circle cx="64" cy="64" r="4" fill="#ea7a36" />
          <text x="64" y="12" fill="#94a3b8" fontSize="8" textAnchor="middle">0°</text>
          <text x="118" y="67" fill="#94a3b8" fontSize="8" textAnchor="middle">+90°</text>
          <text x="10" y="67" fill="#94a3b8" fontSize="8" textAnchor="middle">-90°</text>
        </svg>
        <div className="mini-meta mono">
          v={telemetry.panVel.toFixed(1)}°/s · ±{MECHANICAL_LIMITS.panSoftMax}°
        </div>
      </div>

      {/* Tilt Arc */}
      <div className="card viz-card">
        <div className="card-head">
          <span>{t.tiltArc}</span>
          <strong className="mono accent-copper" data-testid="readout-tilt">
            {telemetry.tilt.toFixed(1)}°
          </strong>
        </div>
        <svg viewBox="0 0 128 128" className="gauge-svg">
          <circle cx="68" cy="64" r="50" fill="#0b1120" stroke="#1e293b" strokeWidth="2" />
          {/* Privacy blackout pad at bottom (-90 deg) */}
          <rect x="52" y="108" width="32" height="6" rx="3" fill="#ea7a36" />
          <text x="68" y="123" fill="#ea7a36" fontSize="7.5" textAnchor="middle">PAD -90°</text>
          {/* Normal tracking range indicator */}
          <line x1="68" y1="64" x2="22" y2="64" stroke="#334155" strokeDasharray="2,2" />
          <line x1="68" y1="64" x2={tiltX} y2={tiltY} stroke="#ea7a36" strokeWidth="3" strokeLinecap="round" />
          <circle cx={tiltX} cy={tiltY} r="4.5" fill="#ea7a36" />
          <circle cx="68" cy="64" r="4" fill="#f8fafc" />
          <text x="34" y="24" fill="#94a3b8" fontSize="8">+60°</text>
          <text x="15" y="67" fill="#94a3b8" fontSize="8">0°</text>
        </svg>
        <div className="mini-meta mono">
          v={telemetry.tiltVel.toFixed(1)}°/s · Track -30°..+58°
        </div>
      </div>

      {/* Front 6x WS2812B RGB Ring & S-Curve Waveform */}
      <div className="card viz-card viz-wide">
        <div className="card-head">
          <span>{t.rgbRing}</span>
          <span className="mono" style={{ color: telemetry.rgbHex }}>
            {telemetry.state}
          </span>
        </div>
        <div className="rgb-strip" data-testid="rgb-ring">
          {rgbArcAngles.map((ang, idx) => (
            <div key={ang} className="rgb-led-wrap">
              <span
                className="rgb-led"
                style={{
                  backgroundColor: telemetry.rgbHex,
                  boxShadow: `0 0 12px ${telemetry.rgbHex}`,
                }}
              />
              <small className="mono">D{idx + 1}</small>
            </div>
          ))}
        </div>
        <div className="card-head wave-head">
          <span>{t.waveform}</span>
          <span className="wave-legend mono">
            <i style={{ background: "#38bdf8" }} />Pan
            <i style={{ background: "#ea7a36" }} />Tilt
            <i style={{ background: "#10b981" }} />Vel
          </span>
        </div>
        <canvas ref={waveRef} width={340} height={74} className="wave-canvas" />
      </div>
    </div>
  );
};
