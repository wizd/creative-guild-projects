/**
 * Synthesizes a realistic 4.0kHz passive piezo buzzer pulse (FindTag >=85dB寻物声学模拟)
 * using Web Audio API. Gracefully no-ops in headless browsers without audio hardware.
 */

export class PiezoBuzzerAudio {
  private ctx: AudioContext | null = null;
  private timer: number | null = null;
  public muted = false;

  public start(): void {
    this.stop();
    if (this.muted || typeof window === 'undefined') return;
    try {
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!AudioCtx) return;
      if (!this.ctx) this.ctx = new AudioCtx();
      if (this.ctx.state === 'suspended') {
        void this.ctx.resume().catch(() => {});
      }
      this.playPulse();
      this.timer = window.setInterval(() => this.playPulse(), 750);
    } catch {
      // Safe no-op in headless/restricted autoplay environments
    }
  }

  private playPulse(): void {
    if (!this.ctx || this.muted) return;
    try {
      const now = this.ctx.currentTime;
      for (const offset of [0, 0.14]) {
        const osc = this.ctx.createOscillator();
        const gain = this.ctx.createGain();
        osc.type = 'square';
        osc.frequency.setValueAtTime(4000, now + offset);
        gain.gain.setValueAtTime(0.001, now + offset);
        gain.gain.exponentialRampToValueAtTime(0.06, now + offset + 0.015);
        gain.gain.exponentialRampToValueAtTime(0.001, now + offset + 0.1);
        osc.connect(gain);
        gain.connect(this.ctx.destination);
        osc.start(now + offset);
        osc.stop(now + offset + 0.11);
      }
    } catch {
      // Ignore audio errors
    }
  }

  public stop(): void {
    if (this.timer !== null) {
      window.clearInterval(this.timer);
      this.timer = null;
    }
  }
}
