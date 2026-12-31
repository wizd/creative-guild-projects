import type { PocketSynthState, TrackId } from "./types.js";
import { TRACK_META } from "./types.js";
import type { WebAudioSynthEngine } from "./audio-engine.js";

export class OledScopeRenderer {
  private canvas: HTMLCanvasElement;
  private ctx: CanvasRenderingContext2D;
  private timeBuf = new Uint8Array(new ArrayBuffer(256));
  private phase = 0;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    const c = canvas.getContext("2d");
    if (!c) throw new Error("2D canvas context unavailable");
    this.ctx = c;
  }

  public draw(
    state: PocketSynthState,
    engine: WebAudioSynthEngine,
    selectedTrack: TrackId,
    activeStep: number
  ): void {
    const { width: w, height: h } = this.canvas;
    const ctx = this.ctx;

    // Deep OLED screen background
    ctx.fillStyle = "#060b0f";
    ctx.fillRect(0, 0, w, h);

    // Subtle scanline grid
    ctx.strokeStyle = "rgba(40, 231, 197, 0.07)";
    ctx.lineWidth = 1;
    for (let y = 24; y < h - 22; y += 16) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }

    // Header telemetry
    const meta = TRACK_META[selectedTrack];
    ctx.fillStyle = "#28e7c5";
    ctx.font = "bold 11px ui-monospace, SFMono-Regular, Menlo, monospace";
    const status = engine.isPlaying() ? `▶ ${String(activeStep + 1).padStart(2, "0")}` : "■ STOP";
    ctx.fillText(status, 8, 15);
    ctx.fillStyle = meta.color;
    ctx.fillText(`T${selectedTrack + 1}:${meta.short}`, 74, 15);
    ctx.fillStyle = "#94f3e4";
    ctx.fillText(`${state.bpm.toFixed(0)}BPM  SW:${state.swingPct}%`, 144, 15);

    ctx.strokeStyle = "rgba(40, 231, 197, 0.35)";
    ctx.beginPath();
    ctx.moveTo(6, 21);
    ctx.lineTo(w - 6, 21);
    ctx.stroke();

    // Waveform trace (live AnalyserNode when playing, clean preview curve when idle)
    const hasAudio = engine.isPlaying() && engine.getTimeDomainData(this.timeBuf);
    this.phase += 0.05;
    ctx.strokeStyle = "#28e7c5";
    ctx.lineWidth = 2;
    ctx.beginPath();
    const midY = 58;
    const amp = 24;
    const pts = 96;
    for (let i = 0; i < pts; i++) {
      const x = 8 + (i / (pts - 1)) * (w - 16);
      let sample = 0;
      if (hasAudio) {
        sample = (this.timeBuf[i] - 128) / 128;
      } else {
        const cutoffFactor = 0.4 + state.masterCutoff * 2.5;
        sample =
          Math.sin(i * 0.16 * cutoffFactor + this.phase) * 0.45 +
          Math.sin(i * 0.33 * cutoffFactor - this.phase * 1.4) * (0.2 + state.masterReso * 0.35);
      }
      const y = Math.max(26, Math.min(92, midY - sample * amp));
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();

    // Bottom 16-step OLED mini-bar
    const barW = (w - 16) / 16;
    for (let s = 0; s < 16; s++) {
      const st = state.steps[selectedTrack][s];
      const bx = 8 + s * barW;
      const isCur = engine.isPlaying() && s === activeStep;
      ctx.fillStyle = isCur ? "#ff6b4a" : st.active ? "#28e7c5" : "rgba(40, 231, 197, 0.18)";
      const bh = st.active ? 12 : 4;
      ctx.fillRect(bx + 1, h - 8 - bh, barW - 3, bh);
    }
  }
}
