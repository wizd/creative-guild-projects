/**
 * Synthesizes a clean 4 kHz kitchen piezo chime using Web Audio API
 * (matches hardware BZ1 MLT-8530 4 kHz resonance) with zero external audio assets.
 */
export class KitchenAlertAudio {
  private ctx: AudioContext | null = null;
  private lastBeepMs = 0;

  playAlertChime(kind: 'carryover' | 'target' | 'fault'): void {
    const now = Date.now();
    if (now - this.lastBeepMs < 1800) return;
    this.lastBeepMs = now;

    if (typeof window === 'undefined') return;
    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return;

    try {
      if (!this.ctx) {
        this.ctx = new AudioCtx();
      }
      if (this.ctx.state === 'suspended') {
        void this.ctx.resume();
      }
      const t0 = this.ctx.currentTime;
      const pattern =
        kind === 'fault'
          ? [0, 0.16, 0.32]
          : kind === 'target'
            ? [0, 0.22]
            : [0];
      const freq = kind === 'fault' ? 3200 : kind === 'target' ? 4000 : 2800;

      for (const offset of pattern) {
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(freq, t0 + offset);
        gain.gain.setValueAtTime(0.0001, t0 + offset);
        gain.gain.exponentialRampToValueAtTime(0.14, t0 + offset + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.0001, t0 + offset + 0.13);
        osc.connect(gain);
        gain.connect(this.ctx.destination);
        osc.start(t0 + offset);
        osc.stop(t0 + offset + 0.14);
      }
    } catch {
      // Headless / autoplay-restricted environments silently ignore Web Audio errors
    }
  }
}
