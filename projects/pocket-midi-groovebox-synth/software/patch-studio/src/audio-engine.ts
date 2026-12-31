import type { ChordTypeId, PocketSynthState, TrackPatch } from "./types.js";

const CHORD_INTERVALS: Record<ChordTypeId, readonly number[]> = {
  0: [0, 4, 7, 11],
  1: [0, 3, 7, 10],
  2: [0, 4, 7, 10],
  3: [0, 5, 7, 12],
  4: [0, 3, 7, 14],
  5: [0, 7, 12, 19],
};

function midiToHz(note: number): number {
  return 440 * Math.pow(2, (note - 69) / 12);
}

function cutoffToHz(patchCutoff: number, macroCutoff: number): number {
  const norm = Math.max(0.01, Math.min(1.0, (patchCutoff / 127) * (0.18 + 1.15 * macroCutoff)));
  return 60 * Math.pow(180, norm);
}

export class WebAudioSynthEngine {
  private ctx: AudioContext | null = null;
  private masterGain: GainNode | null = null;
  private analyser: AnalyserNode | null = null;
  private noiseBuffer: AudioBuffer | null = null;
  private timerId: number | null = null;
  private nextStepTime = 0;
  private currentStep = 0;
  private playing = false;
  private state: PocketSynthState;
  private onStepChange: (step: number) => void;

  constructor(initialState: PocketSynthState, onStepChange: (step: number) => void) {
    this.state = initialState;
    this.onStepChange = onStepChange;
  }

  public setState(state: PocketSynthState): void {
    this.state = state;
    if (this.masterGain && this.ctx) {
      this.masterGain.gain.setTargetAtTime(state.masterVolume * 0.72, this.ctx.currentTime, 0.015);
    }
  }

  public isPlaying(): boolean {
    return this.playing;
  }

  public getCurrentStep(): number {
    return this.currentStep;
  }

  public getTimeDomainData(target: Uint8Array<ArrayBuffer>): boolean {
    if (!this.analyser) return false;
    this.analyser.getByteTimeDomainData(target);
    return true;
  }

  private ensureContext(): AudioContext {
    if (!this.ctx) {
      const AC = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      this.ctx = new AC();
      const comp = this.ctx.createDynamicsCompressor();
      comp.threshold.value = -8;
      comp.knee.value = 12;
      comp.ratio.value = 6;
      comp.attack.value = 0.003;
      comp.release.value = 0.12;

      this.masterGain = this.ctx.createGain();
      this.masterGain.gain.value = this.state.masterVolume * 0.72;

      this.analyser = this.ctx.createAnalyser();
      this.analyser.fftSize = 256;

      this.masterGain.connect(comp);
      comp.connect(this.analyser);
      this.analyser.connect(this.ctx.destination);

      // Pre-generate 1s white noise buffer for snare/hats/clap
      this.noiseBuffer = this.ctx.createBuffer(1, this.ctx.sampleRate, this.ctx.sampleRate);
      const data = this.noiseBuffer.getChannelData(0);
      for (let i = 0; i < data.length; i++) {
        data[i] = Math.random() * 2 - 1;
      }
    }
    if (this.ctx.state === "suspended") {
      void this.ctx.resume();
    }
    return this.ctx;
  }

  public start(): void {
    const ctx = this.ensureContext();
    if (this.playing) return;
    this.playing = true;
    this.currentStep = 0;
    this.nextStepTime = ctx.currentTime + 0.04;
    this.timerId = window.setInterval(() => this.schedulerTick(), 22);
  }

  public stop(): void {
    this.playing = false;
    if (this.timerId !== null) {
      window.clearInterval(this.timerId);
      this.timerId = null;
    }
  }

  public previewStep(trackId: number, note: number, chordType: ChordTypeId = 1): void {
    const ctx = this.ensureContext();
    const t = ctx.currentTime + 0.005;
    const dur = 0.25;
    if (trackId === 0) this.triggerDrum(ctx, t, note, 110);
    else if (trackId === 1) this.triggerFmBass(ctx, t, note, 110, dur);
    else if (trackId === 2) this.triggerLead(ctx, t, note, 100, dur);
    else this.triggerChord(ctx, t, note, chordType, 92, 0.55);
  }

  private stepDurationSec(stepIdx: number): number {
    const base = (60 / this.state.bpm) * 0.25;
    const swing = (this.state.swingPct / 100) * 0.33;
    return stepIdx % 2 === 0 ? base * (1 + swing) : base * (1 - swing);
  }

  private schedulerTick(): void {
    if (!this.ctx || !this.playing) return;
    while (this.nextStepTime < this.ctx.currentTime + 0.12) {
      const step = this.currentStep;
      const dur = this.stepDurationSec(step);
      this.scheduleStep(this.ctx, step, this.nextStepTime, dur);
      const notifyDelay = Math.max(0, (this.nextStepTime - this.ctx.currentTime) * 1000);
      window.setTimeout(() => {
        if (this.playing) this.onStepChange(step);
      }, notifyDelay);
      this.nextStepTime += dur;
      this.currentStep = (this.currentStep + 1) & 15;
    }
  }

  private scheduleStep(ctx: AudioContext, stepIdx: number, t: number, stepDur: number): void {
    for (let trk = 0; trk < 4; trk++) {
      if (this.state.patches[trk].muted) continue;
      const st = this.state.steps[trk][stepIdx];
      if (!st.active) continue;
      const vel = Math.min(127, st.velocity + (st.accent ? 18 : 0));
      const gate = stepDur * (0.1 + (st.gate7 / 127) * 0.9);
      if (trk === 0) this.triggerDrum(ctx, t, st.note, vel);
      else if (trk === 1) this.triggerFmBass(ctx, t, st.note, vel, gate);
      else if (trk === 2) this.triggerLead(ctx, t, st.note, vel, gate);
      else this.triggerChord(ctx, t, st.note, st.chordType, vel, gate * 2.5);
    }
  }

  private triggerDrum(ctx: AudioContext, t: number, note: number, velocity: number): void {
    if (!this.masterGain) return;
    const gainScale = (this.state.patches[0].level / 127) * (velocity / 127) * 0.55;

    if (note === 36) {
      // Pitch-swept Analog Kick
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(165, t);
      osc.frequency.exponentialRampToValueAtTime(48, t + 0.08);
      g.gain.setValueAtTime(0.001, t);
      g.gain.linearRampToValueAtTime(gainScale * 1.15, t + 0.003);
      g.gain.exponentialRampToValueAtTime(0.001, t + 0.28);
      osc.connect(g).connect(this.masterGain);
      osc.start(t);
      osc.stop(t + 0.3);
    } else if (note === 38 || note === 39) {
      // Snare / Clap: Bandpass noise + optional triangle body
      if (this.noiseBuffer) {
        const src = ctx.createBufferSource();
        src.buffer = this.noiseBuffer;
        const bp = ctx.createBiquadFilter();
        bp.type = "bandpass";
        bp.frequency.value = note === 38 ? 2200 : 1400;
        bp.Q.value = note === 38 ? 1.2 : 2.2;
        const g = ctx.createGain();
        g.gain.setValueAtTime(0.001, t);
        g.gain.linearRampToValueAtTime(gainScale * 0.9, t + 0.003);
        g.gain.exponentialRampToValueAtTime(0.001, t + 0.18);
        src.connect(bp).connect(g).connect(this.masterGain);
        src.start(t);
        src.stop(t + 0.2);
      }
      if (note === 38) {
        const osc = ctx.createOscillator();
        const g = ctx.createGain();
        osc.type = "triangle";
        osc.frequency.setValueAtTime(215, t);
        osc.frequency.exponentialRampToValueAtTime(130, t + 0.09);
        g.gain.setValueAtTime(gainScale * 0.5, t);
        g.gain.exponentialRampToValueAtTime(0.001, t + 0.12);
        osc.connect(g).connect(this.masterGain);
        osc.start(t);
        osc.stop(t + 0.13);
      }
    } else {
      // Hi-hat (42/46) / Rimshot (37)
      if (this.noiseBuffer) {
        const src = ctx.createBufferSource();
        src.buffer = this.noiseBuffer;
        const hp = ctx.createBiquadFilter();
        hp.type = "highpass";
        hp.frequency.value = note === 37 ? 1600 : 6200;
        const g = ctx.createGain();
        const decay = note === 46 ? 0.26 : 0.065;
        g.gain.setValueAtTime(0.001, t);
        g.gain.linearRampToValueAtTime(gainScale * 0.45, t + 0.002);
        g.gain.exponentialRampToValueAtTime(0.001, t + decay);
        src.connect(hp).connect(g).connect(this.masterGain);
        src.start(t);
        src.stop(t + decay + 0.02);
      }
    }
  }

  private applyAdsr(g: AudioParam, t: number, gate: number, peak: number, p: TrackPatch): number {
    const atk = 0.003 + Math.pow(p.attack / 127, 2) * 0.4;
    const dec = 0.02 + Math.pow(p.decay / 127, 2) * 0.9;
    const sus = Math.max(0.02, (p.sustain / 127) * peak);
    const rel = 0.02 + Math.pow(p.release / 127, 2) * 1.1;
    g.setValueAtTime(0.0001, t);
    g.linearRampToValueAtTime(peak, t + atk);
    g.exponentialRampToValueAtTime(sus, t + atk + dec);
    const releaseStart = Math.max(t + atk + 0.01, t + gate);
    g.setValueAtTime(sus, releaseStart);
    g.exponentialRampToValueAtTime(0.0001, releaseStart + rel);
    return releaseStart + rel + 0.03;
  }

  private triggerFmBass(ctx: AudioContext, t: number, note: number, velocity: number, gate: number): void {
    if (!this.masterGain) return;
    const p = this.state.patches[1];
    const freq = midiToHz(note);
    const carrier = ctx.createOscillator();
    const mod = ctx.createOscillator();
    const modGain = ctx.createGain();
    const lpf = ctx.createBiquadFilter();
    const amp = ctx.createGain();

    carrier.type = "sine";
    carrier.frequency.setValueAtTime(freq, t);
    mod.type = "sine";
    mod.frequency.setValueAtTime(freq * 2, t);

    const modDepth = freq * (0.4 + (p.extra / 127) * 3.0);
    modGain.gain.setValueAtTime(modDepth, t);
    modGain.gain.exponentialRampToValueAtTime(Math.max(1, modDepth * 0.15), t + 0.18);

    lpf.type = "lowpass";
    lpf.frequency.setValueAtTime(cutoffToHz(p.cutoff, this.state.masterCutoff), t);
    lpf.Q.setValueAtTime(1 + ((p.reso / 127) * 0.6 + this.state.masterReso * 0.4) * 14, t);

    const peak = (p.level / 127) * (velocity / 127) * 0.36;
    const end = this.applyAdsr(amp.gain, t, gate, peak, p);

    mod.connect(modGain).connect(carrier.frequency);
    carrier.connect(lpf).connect(amp).connect(this.masterGain);
    mod.start(t);
    carrier.start(t);
    mod.stop(end);
    carrier.stop(end);
  }

  private triggerLead(ctx: AudioContext, t: number, note: number, velocity: number, gate: number): void {
    if (!this.masterGain) return;
    const p = this.state.patches[2];
    const freq = midiToHz(note);
    const osc1 = ctx.createOscillator();
    const osc2 = ctx.createOscillator();
    const lpf = ctx.createBiquadFilter();
    const amp = ctx.createGain();

    const wtype: OscillatorType = p.waveform === 1 ? "square" : p.waveform === 2 ? "triangle" : "sawtooth";
    osc1.type = wtype;
    osc2.type = wtype;
    osc1.frequency.setValueAtTime(freq, t);
    osc2.frequency.setValueAtTime(freq * (1 + (p.extra / 127) * 0.008), t);

    lpf.type = "lowpass";
    lpf.frequency.setValueAtTime(cutoffToHz(p.cutoff, this.state.masterCutoff), t);
    lpf.Q.setValueAtTime(1 + ((p.reso / 127) * 0.6 + this.state.masterReso * 0.4) * 12, t);

    const peak = (p.level / 127) * (velocity / 127) * 0.20;
    const end = this.applyAdsr(amp.gain, t, gate, peak, p);

    osc1.connect(lpf);
    osc2.connect(lpf);
    lpf.connect(amp).connect(this.masterGain);
    osc1.start(t);
    osc2.start(t);
    osc1.stop(end);
    osc2.stop(end);
  }

  private triggerChord(
    ctx: AudioContext,
    t: number,
    rootNote: number,
    chordType: ChordTypeId,
    velocity: number,
    gate: number
  ): void {
    if (!this.masterGain) return;
    const p = this.state.patches[3];
    const intervals = CHORD_INTERVALS[chordType] ?? CHORD_INTERVALS[1];
    const lpf = ctx.createBiquadFilter();
    const amp = ctx.createGain();

    lpf.type = "lowpass";
    lpf.frequency.setValueAtTime(cutoffToHz(p.cutoff, this.state.masterCutoff), t);
    lpf.Q.setValueAtTime(0.8 + ((p.reso / 127) * 0.5 + this.state.masterReso * 0.3) * 8, t);

    const peak = (p.level / 127) * (velocity / 127) * 0.14;
    const end = this.applyAdsr(amp.gain, t, gate, peak, p);

    intervals.forEach((semi) => {
      const osc = ctx.createOscillator();
      osc.type = "sawtooth";
      osc.frequency.setValueAtTime(midiToHz(rootNote + semi), t);
      osc.connect(lpf);
      osc.start(t);
      osc.stop(end);
    });
    lpf.connect(amp).connect(this.masterGain);
  }
}
