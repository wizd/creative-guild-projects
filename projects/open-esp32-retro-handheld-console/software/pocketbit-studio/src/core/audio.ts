// Web Audio API Retro Chiptune Synthesizer (Square / Triangle / Noise)
// License: MIT (Copyright 2026 Creative Guild Contributors)

export type WaveKind = 'square' | 'triangle' | 'sawtooth';

export class RetroAudio {
  private ctx: AudioContext | null = null;
  volume = 0.35;
  muted = false;

  private ensureContext(): AudioContext | null {
    if (typeof window === 'undefined') return null;
    if (!this.ctx) {
      const AC = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (AC) this.ctx = new AC();
    }
    if (this.ctx && this.ctx.state === 'suspended') {
      void this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  playTone(freqHz: number, durationMs = 70, wave: WaveKind = 'square'): void {
    if (this.muted || this.volume <= 0.01) return;
    const ctx = this.ensureContext();
    if (!ctx) return;
    try {
      const now = ctx.currentTime;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = wave;
      osc.frequency.setValueAtTime(freqHz, now);
      gain.gain.setValueAtTime(this.volume * 0.22, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + durationMs / 1000);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + durationMs / 1000);
    } catch {
      // Ignore autoplay blocks prior to user gesture
    }
  }
}
