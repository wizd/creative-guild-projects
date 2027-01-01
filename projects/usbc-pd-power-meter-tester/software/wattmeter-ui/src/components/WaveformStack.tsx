import React, { useEffect, useRef, useState } from 'react';
import type { TelemetrySample } from '../protocol/binaryFrame';

interface WaveformStackProps {
  samples: readonly TelemetrySample[];
  windowSec: number;
  showRipple: boolean;
  theme: 'light' | 'dark';
}

interface LaneConfig {
  id: 'voltage' | 'current' | 'power' | 'ripple';
  label: string;
  unit: string;
  colorVar: string;
  extract: (s: TelemetrySample) => number;
  minFloor: number;
  maxCeil: number;
  allowNegative?: boolean;
  format: (v: number) => string;
}

export const WaveformStack: React.FC<WaveformStackProps> = ({
  samples,
  windowSec,
  showRipple,
  theme,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const wrapRef = useRef<HTMLDivElement | null>(null);
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const [widthPx, setWidthPx] = useState<number>(820);

  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;
    const ro = new ResizeObserver((entries) => {
      const w = entries[0]?.contentRect.width;
      if (w && w > 120) setWidthPx(Math.floor(w));
    });
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const lanes: LaneConfig[] = [
    {
      id: 'voltage',
      label: 'Bus Voltage',
      unit: 'V',
      colorVar: '--series-voltage',
      extract: (s) => s.vbusV,
      minFloor: 0,
      maxCeil: 30,
      format: (v) => `${v.toFixed(3)} V`,
    },
    {
      id: 'current',
      label: 'Bidirectional Current',
      unit: 'A',
      colorVar: '--series-current',
      extract: (s) => s.currentA,
      minFloor: 0,
      maxCeil: 5.5,
      allowNegative: true,
      format: (v) => `${v >= 0 ? '+' : ''}${v.toFixed(3)} A`,
    },
    {
      id: 'power',
      label: 'Instantaneous Power',
      unit: 'W',
      colorVar: '--series-power',
      extract: (s) => s.powerW,
      minFloor: 0,
      maxCeil: 150,
      format: (v) => `${v.toFixed(2)} W`,
    },
  ];

  if (showRipple) {
    lanes.push({
      id: 'ripple',
      label: 'VBUS Ripple (Vpp)',
      unit: 'mVpp',
      colorVar: '--series-ripple',
      extract: (s) => s.rippleMvpp,
      minFloor: 0,
      maxCeil: 120,
      format: (v) => `${v.toFixed(1)} mVpp`,
    });
  }

  const laneH = showRipple ? 116 : 142;
  const laneGap = 14;
  const padLeft = 56;
  const padRight = 16;
  const padTop = 10;
  const padBottom = 26;
  const totalHeight = padTop + lanes.length * laneH + (lanes.length - 1) * laneGap + padBottom;

  // Filter samples within time window
  const latestMs = samples.length > 0 ? samples[samples.length - 1].timestampMs : 0;
  const minMs = Math.max(0, latestMs - windowSec * 1000);
  const visible = samples.filter((s) => s.timestampMs >= minMs);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.floor(widthPx * dpr);
    canvas.height = Math.floor(totalHeight * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const cs = getComputedStyle(document.documentElement);
    const surfaceBg = cs.getPropertyValue('--surface-1').trim() || '#1a1a19';
    const gridCol = cs.getPropertyValue('--gridline').trim() || '#2c2c2a';
    const baseCol = cs.getPropertyValue('--baseline').trim() || '#383835';
    const textMuted = cs.getPropertyValue('--text-muted').trim() || '#898781';
    const textPrimary = cs.getPropertyValue('--text-primary').trim() || '#f0efec';

    ctx.fillStyle = surfaceBg;
    ctx.fillRect(0, 0, widthPx, totalHeight);

    const plotW = Math.max(80, widthPx - padLeft - padRight);
    const tEnd = visible.length > 0 ? visible[visible.length - 1].timestampMs : windowSec * 1000;
    const tStart = Math.max(0, tEnd - windowSec * 1000);
    const tSpan = Math.max(1000, tEnd - tStart);

    const xOf = (ts: number) => padLeft + ((ts - tStart) / tSpan) * plotW;

    lanes.forEach((lane, laneIdx) => {
      const topY = padTop + laneIdx * (laneH + laneGap);
      const innerTop = topY + 20;
      const innerBot = topY + laneH - 8;
      const innerH = innerBot - innerTop;
      const strokeColor = cs.getPropertyValue(lane.colorVar).trim() || '#3987e5';

      // Determine auto-scaled clean single-axis range for this lane
      let yMin = lane.minFloor;
      let yMax = lane.maxCeil;
      if (visible.length > 0) {
        let lo = Infinity;
        let hi = -Infinity;
        for (const s of visible) {
          const v = lane.extract(s);
          if (v < lo) lo = v;
          if (v > hi) hi = v;
        }
        if (lane.allowNegative && lo < -0.1) {
          const mag = Math.max(Math.abs(lo), Math.abs(hi), 1.0) * 1.18;
          yMin = -Math.ceil(mag);
          yMax = Math.ceil(mag);
        } else {
          yMin = 0;
          const headroom = Math.max(hi * 1.15, lane.id === 'voltage' ? 6 : lane.id === 'current' ? 1.5 : 15);
          yMax = Math.min(lane.maxCeil, Math.ceil(headroom));
          if (hi > yMax) yMax = Math.ceil(hi * 1.1);
        }
      }

      const yOf = (val: number) => {
        const clamped = Math.max(yMin, Math.min(yMax, val));
        return innerBot - ((clamped - yMin) / Math.max(0.0001, yMax - yMin)) * innerH;
      };

      // Lane header label + live end value
      ctx.fillStyle = strokeColor;
      ctx.beginPath();
      ctx.roundRect(padLeft, topY + 4, 8, 8, 2);
      ctx.fill();

      ctx.font = '600 11.5px system-ui, -apple-system, sans-serif';
      ctx.fillStyle = textPrimary;
      ctx.textAlign = 'left';
      ctx.fillText(`${lane.label} (${lane.unit})`, padLeft + 14, topY + 12);

      if (visible.length > 0) {
        const latestVal = lane.extract(visible[visible.length - 1]);
        ctx.font = '600 11.5px system-ui, -apple-system, sans-serif';
        ctx.fillStyle = textPrimary;
        ctx.textAlign = 'right';
        ctx.fillText(lane.format(latestVal), padLeft + plotW, topY + 12);
      }

      // Horizontal recessive gridlines (3 steps)
      ctx.font = '500 10.5px ui-monospace, SFMono-Regular, monospace';
      ctx.textAlign = 'right';
      const ticks = [yMin, yMin + (yMax - yMin) * 0.5, yMax];
      for (const tk of ticks) {
        const yy = Math.round(yOf(tk)) + 0.5;
        ctx.strokeStyle = Math.abs(tk) < 1e-6 ? baseCol : gridCol;
        ctx.lineWidth = Math.abs(tk) < 1e-6 ? 1.2 : 1;
        ctx.beginPath();
        ctx.moveTo(padLeft, yy);
        ctx.lineTo(padLeft + plotW, yy);
        ctx.stroke();

        ctx.fillStyle = textMuted;
        ctx.fillText(tk.toFixed(Math.abs(tk) < 10 && tk % 1 !== 0 ? 1 : 0), padLeft - 8, yy + 3.5);
      }

      // Plot waveform trace (2px clean stroke, subtle translucent area wash)
      if (visible.length > 1) {
        ctx.save();
        ctx.beginPath();
        visible.forEach((s, i) => {
          const xx = xOf(s.timestampMs);
          const yy = yOf(lane.extract(s));
          if (i === 0) ctx.moveTo(xx, yy);
          else ctx.lineTo(xx, yy);
        });
        ctx.strokeStyle = strokeColor;
        ctx.lineWidth = 2;
        ctx.lineJoin = 'round';
        ctx.stroke();

        // Subtle fill to zero baseline
        const zeroY = yOf(0);
        ctx.lineTo(xOf(visible[visible.length - 1].timestampMs), zeroY);
        ctx.lineTo(xOf(visible[0].timestampMs), zeroY);
        ctx.closePath();
        ctx.globalAlpha = theme === 'dark' ? 0.12 : 0.09;
        ctx.fillStyle = strokeColor;
        ctx.fill();
        ctx.restore();
      }

      // Hover crosshair marker on this lane
      if (hoverIdx !== null && visible[hoverIdx]) {
        const hs = visible[hoverIdx];
        const hx = xOf(hs.timestampMs);
        const hy = yOf(lane.extract(hs));
        ctx.save();
        ctx.strokeStyle = baseCol;
        ctx.lineWidth = 1;
        ctx.setLineDash([3, 3]);
        ctx.beginPath();
        ctx.moveTo(hx, innerTop);
        ctx.lineTo(hx, innerBot);
        ctx.stroke();
        ctx.setLineDash([]);

        // Surface halo ring + 8px marker dot
        ctx.fillStyle = surfaceBg;
        ctx.beginPath();
        ctx.arc(hx, hy, 5.5, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = strokeColor;
        ctx.beginPath();
        ctx.arc(hx, hy, 3.8, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    });

    // Shared bottom timebase X-axis labels
    const axisY = totalHeight - 8;
    ctx.font = '500 10.5px ui-monospace, SFMono-Regular, monospace';
    ctx.fillStyle = textMuted;
    ctx.textAlign = 'center';
    for (let i = 0; i <= 5; i++) {
      const frac = i / 5;
      const tsSec = (tStart + frac * tSpan) / 1000;
      const xx = padLeft + frac * plotW;
      ctx.fillText(`${tsSec.toFixed(1)}s`, xx, axisY);
    }
  }, [visible, widthPx, totalHeight, windowSec, showRipple, hoverIdx, theme]);

  const handlePointerMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    if (visible.length === 0) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const rx = e.clientX - rect.left;
    const plotW = Math.max(80, widthPx - padLeft - padRight);
    const frac = Math.max(0, Math.min(1, (rx - padLeft) / plotW));
    const tEnd = visible[visible.length - 1].timestampMs;
    const tStart = Math.max(0, tEnd - windowSec * 1000);
    const targetMs = tStart + frac * Math.max(1000, tEnd - tStart);

    // Binary/linear nearest sample
    let best = 0;
    let bestDiff = Infinity;
    for (let i = 0; i < visible.length; i++) {
      const d = Math.abs(visible[i].timestampMs - targetMs);
      if (d < bestDiff) {
        bestDiff = d;
        best = i;
      }
    }
    setHoverIdx(best);
  };

  const hovered = hoverIdx !== null ? visible[hoverIdx] : null;

  return (
    <div className="waveform-wrap" ref={wrapRef}>
      <div className="legend-row" aria-label="Waveform series legend">
        <span className="legend-item">
          <span className="swatch" style={{ background: 'var(--series-voltage)' }} />
          Voltage (V)
        </span>
        <span className="legend-item">
          <span className="swatch" style={{ background: 'var(--series-current)' }} />
          Current (A)
        </span>
        <span className="legend-item">
          <span className="swatch" style={{ background: 'var(--series-power)' }} />
          Power (W)
        </span>
        {showRipple && (
          <span className="legend-item">
            <span className="swatch" style={{ background: 'var(--series-ripple)' }} />
            Ripple (mVpp)
          </span>
        )}
      </div>
      <canvas
        ref={canvasRef}
        className="waveform-canvas"
        style={{ height: `${totalHeight}px` }}
        onMouseMove={handlePointerMove}
        onMouseLeave={() => setHoverIdx(null)}
        aria-label="Synchronized single-axis Voltage, Current, and Power waveforms"
      />
      {hovered && (
        <div className="waveform-tooltip" data-testid="waveform-tooltip">
          <div style={{ fontWeight: 700, marginBottom: 4 }}>
            t = {(hovered.timestampMs / 1000).toFixed(2)} s · PDO #{hovered.pdContractIdx}
          </div>
          <div className="tooltip-row">
            <span className="legend-item">
              <span className="swatch" style={{ background: 'var(--series-voltage)' }} />
              VBUS
            </span>
            <span>{hovered.vbusV.toFixed(3)} V</span>
          </div>
          <div className="tooltip-row">
            <span className="legend-item">
              <span className="swatch" style={{ background: 'var(--series-current)' }} />
              Current
            </span>
            <span>
              {hovered.currentA >= 0 ? '+' : ''}
              {hovered.currentA.toFixed(3)} A
            </span>
          </div>
          <div className="tooltip-row">
            <span className="legend-item">
              <span className="swatch" style={{ background: 'var(--series-power)' }} />
              Power
            </span>
            <span>{hovered.powerW.toFixed(2)} W</span>
          </div>
          <div className="tooltip-row">
            <span className="legend-item">
              <span className="swatch" style={{ background: 'var(--series-ripple)' }} />
              Ripple
            </span>
            <span>{hovered.rippleMvpp.toFixed(1)} mVpp</span>
          </div>
        </div>
      )}
    </div>
  );
};
