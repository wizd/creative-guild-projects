/**
 * QuadMic USB — Broadcast VU/PPM Meter & Real-Time FFT Spectrum Renderer
 * Uses validated dark-mode dataviz palette on #0f172a:
 *   #0d9488 (Teal — Processed Output)
 *   #d97706 (Amber — Gain Reduction / HPF Cutoff)
 *   #3b82f6 (Blue — Raw Pre-DSP Input)
 *   #e11d48 (Crimson — Clip / Peak Warning)
 *
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

import { TelemetrySnapshot } from '../dsp/audioEngine';
import { butterworthHpfMagnitudeDb, clamp, dbfsToMeterNorm } from '../dsp/dspMath';
import { QuadMicState } from '../protocol/quadmicProtocol';

const PALETTE = {
  surface: '#0f172a',
  grid: '#1e293b',
  axisText: '#94a3b8',
  ink: '#e2e8f0',
  output: '#0d9488',
  gr: '#d97706',
  input: '#3b82f6',
  clip: '#e11d48',
};

export function renderVuMeters(
  canvas: HTMLCanvasElement,
  telem: TelemetrySnapshot,
  muted: boolean
): void {
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.clientWidth || 560;
  const cssH = canvas.clientHeight || 156;
  if (canvas.width !== Math.round(cssW * dpr) || canvas.height !== Math.round(cssH * dpr)) {
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
  }
  ctx.save();
  ctx.scale(dpr, dpr);

  // Background
  ctx.fillStyle = PALETTE.surface;
  ctx.fillRect(0, 0, cssW, cssH);

  const labelW = 92;
  const valueW = 72;
  const barX = labelW;
  const barW = Math.max(120, cssW - labelW - valueW - 12);

  // Scale ticks adapt to bar width so mobile viewports never collide
  const ticks = barW < 260 ? [-60, -40, -20, 0] : [-60, -48, -36, -24, -18, -12, -6, 0];
  ctx.font = '11px ui-monospace, SFMono-Regular, monospace';
  ctx.textAlign = 'center';
  for (const t of ticks) {
    const x = barX + dbfsToMeterNorm(t) * barW;
    ctx.strokeStyle = PALETTE.grid;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(x, 22);
    ctx.lineTo(x, cssH - 12);
    ctx.stroke();

    ctx.fillStyle = PALETTE.axisText;
    ctx.fillText(t === 0 ? '0dB' : String(t), x, 14);
  }

  const drawBarRow = (
    y: number,
    label: string,
    rmsNorm: number,
    peakNorm: number,
    holdNorm: number | null,
    color: string,
    valueText: string,
    isGr = false
  ) => {
    const barH = 22;
    // Label in neutral ink (dataviz rule: text wears text tokens, colored mark carries identity)
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.roundRect(10, y + 6, 8, 10, 2);
    ctx.fill();

    ctx.fillStyle = PALETTE.ink;
    ctx.textAlign = 'left';
    ctx.font = '600 12px system-ui, sans-serif';
    ctx.fillText(label, 24, y + 15);

    // Track trough
    ctx.fillStyle = '#172338';
    ctx.beginPath();
    ctx.roundRect(barX, y, barW, barH, 4);
    ctx.fill();

    if (isGr) {
      // Gain reduction grows right-to-left from 0 dB
      const grW = clamp(rmsNorm, 0, 1) * barW;
      if (grW > 1) {
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.roundRect(barX + barW - grW, y + 2, grW, barH - 4, 3);
        ctx.fill();
      }
    } else {
      // Peak bar (subtle) + RMS bar (solid) with 2px spacer look
      const pkW = clamp(peakNorm, 0, 1) * barW;
      const rmsW = clamp(rmsNorm, 0, 1) * barW;
      if (pkW > 1) {
        ctx.fillStyle = color;
        ctx.globalAlpha = 0.35;
        ctx.beginPath();
        ctx.roundRect(barX, y + 2, pkW, barH - 4, 3);
        ctx.fill();
        ctx.globalAlpha = 1;
      }
      if (rmsW > 1) {
        ctx.fillStyle = muted ? '#475569' : color;
        ctx.beginPath();
        ctx.roundRect(barX, y + 2, rmsW, barH - 4, 3);
        ctx.fill();
      }
      // Peak-hold marker
      if (holdNorm !== null && holdNorm > 0.01) {
        const hx = barX + clamp(holdNorm, 0, 1) * barW;
        ctx.fillStyle = holdNorm > 0.96 ? PALETTE.clip : '#f8fafc';
        ctx.fillRect(hx - 1.5, y + 1, 3, barH - 2);
      }
    }

    // Numeric readout in neutral ink
    ctx.fillStyle = PALETTE.ink;
    ctx.textAlign = 'right';
    ctx.font = '600 12px ui-monospace, SFMono-Regular, monospace';
    ctx.fillText(valueText, cssW - 10, y + 15);
  };

  drawBarRow(
    28,
    'Raw In',
    dbfsToMeterNorm(telem.inRmsDb),
    dbfsToMeterNorm(telem.inPeakDb),
    null,
    PALETTE.input,
    telem.inRmsDb <= -75 ? '-∞ dB' : `${telem.inRmsDb.toFixed(1)}`
  );

  drawBarRow(
    66,
    'Broadcast',
    dbfsToMeterNorm(telem.outRmsDb),
    dbfsToMeterNorm(telem.outPeakDb),
    dbfsToMeterNorm(telem.peakHoldDb),
    telem.clipped ? PALETTE.clip : PALETTE.output,
    muted ? 'MUTE' : telem.outPeakDb <= -75 ? '-∞ dB' : `${telem.outPeakDb.toFixed(1)}`
  );

  drawBarRow(
    104,
    'Comp GR',
    clamp(telem.grDb / 24, 0, 1),
    0,
    null,
    PALETTE.gr,
    telem.grDb > 0.1 ? `-${telem.grDb.toFixed(1)}` : '0.0 dB',
    true
  );

  ctx.restore();
}

export function renderSpectrum(
  canvas: HTMLCanvasElement,
  telem: TelemetrySnapshot,
  state: QuadMicState
): void {
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.clientWidth || 560;
  const cssH = canvas.clientHeight || 190;
  if (canvas.width !== Math.round(cssW * dpr) || canvas.height !== Math.round(cssH * dpr)) {
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
  }
  ctx.save();
  ctx.scale(dpr, dpr);

  ctx.fillStyle = PALETTE.surface;
  ctx.fillRect(0, 0, cssW, cssH);

  const padL = 38;
  const padR = 14;
  const padT = 16;
  const padB = 26;
  const plotW = cssW - padL - padR;
  const plotH = cssH - padT - padB;

  const minFreq = 20;
  const maxFreq = 16000;
  const freqToX = (hz: number) => {
    const norm = Math.log10(clamp(hz, minFreq, maxFreq) / minFreq) / Math.log10(maxFreq / minFreq);
    return padL + norm * plotW;
  };

  // Recessed grid lines (vertical log freq + horizontal dB)
  const freqs = [30, 80, 200, 500, 1000, 3000, 8000, 16000];
  ctx.font = '10px ui-monospace, SFMono-Regular, monospace';
  ctx.textAlign = 'center';
  for (const f of freqs) {
    const x = freqToX(f);
    ctx.strokeStyle = f === state.hpfHz && state.hpf ? 'rgba(217,119,6,0.45)' : PALETTE.grid;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(x, padT);
    ctx.lineTo(x, padT + plotH);
    ctx.stroke();

    ctx.fillStyle = PALETTE.axisText;
    ctx.fillText(f >= 1000 ? `${f / 1000}k` : `${f}`, x, cssH - 8);
  }

  for (const db of [0, -18, -36, -54]) {
    const y = padT + (Math.abs(db) / 60) * plotH;
    ctx.strokeStyle = PALETTE.grid;
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(padL + plotW, y);
    ctx.stroke();

    ctx.fillStyle = PALETTE.axisText;
    ctx.textAlign = 'right';
    ctx.fillText(`${db}`, padL - 6, y + 3);
  }

  // Real-time FFT spectrum area (Teal)
  const binCount = telem.fftData.length;
  const nyquist = 24000;
  ctx.beginPath();
  ctx.moveTo(padL, padT + plotH);
  for (let px = 0; px <= plotW; px += 4) {
    const norm = px / plotW;
    const hz = minFreq * Math.pow(maxFreq / minFreq, norm);
    const bin = Math.min(binCount - 1, Math.max(0, Math.round((hz / nyquist) * binCount)));
    const val = state.mute ? 0 : telem.fftData[bin] / 255;
    const y = padT + plotH * (1 - val);
    ctx.lineTo(padL + px, y);
  }
  ctx.lineTo(padL + plotW, padT + plotH);
  ctx.closePath();
  ctx.fillStyle = 'rgba(13, 148, 136, 0.25)';
  ctx.fill();

  ctx.beginPath();
  for (let px = 0; px <= plotW; px += 4) {
    const norm = px / plotW;
    const hz = minFreq * Math.pow(maxFreq / minFreq, norm);
    const bin = Math.min(binCount - 1, Math.max(0, Math.round((hz / nyquist) * binCount)));
    const val = state.mute ? 0 : telem.fftData[bin] / 255;
    const y = padT + plotH * (1 - val);
    if (px === 0) ctx.moveTo(padL + px, y);
    else ctx.lineTo(padL + px, y);
  }
  ctx.strokeStyle = PALETTE.output;
  ctx.lineWidth = 2;
  ctx.stroke();

  // Overlay exact Butterworth HPF curve (Amber dashed line)
  if (state.hpf) {
    ctx.beginPath();
    for (let px = 0; px <= plotW; px += 4) {
      const hz = minFreq * Math.pow(maxFreq / minFreq, px / plotW);
      const db = butterworthHpfMagnitudeDb(hz, state.hpfHz);
      const y = padT + (clamp(-db, 0, 60) / 60) * plotH;
      if (px === 0) ctx.moveTo(padL + px, y);
      else ctx.lineTo(padL + px, y);
    }
    ctx.strokeStyle = PALETTE.gr;
    ctx.lineWidth = 2;
    ctx.setLineDash([5, 4]);
    ctx.stroke();
    ctx.setLineDash([]);

    // Selective direct label for HPF cutoff
    const cutX = freqToX(state.hpfHz);
    ctx.fillStyle = PALETTE.ink;
    ctx.textAlign = 'left';
    ctx.font = '600 11px ui-monospace, SFMono-Regular, monospace';
    ctx.fillText(`HPF ${state.hpfHz}Hz (-3dB)`, cutX + 6, padT + 14);
  }

  ctx.restore();
}
