import type { SynthPatchId } from './types';

export interface SynthModulation {
  cutoffNorm: number;    // 0..1 (Pitch)
  vibratoNorm: number;   // 0..1 (Roll)
  panNorm: number;       // 0..1 (Yaw -> -1..+1)
  resonanceNorm: number; // 0..1 (Shake)
  expressionNorm: number; // 0..1 (FSR)
}

interface ActiveVoice {
  osc1: OscillatorNode;
  osc2: OscillatorNode;
  gain: GainNode;
}

export function midiNoteToFreq(note: number): number {
  return 440 * Math.pow(2, (note - 69) / 12);
}

/**
 * Self-contained WebAudio polyphonic demo synthesizer so users can audition PipoCube gestures
 * immediately in the browser without requiring physical hardware or external DAW setup.
 */
export class PipoWebAudioSynth {
  private ctx: AudioContext | null = null;
  private filter: BiquadFilterNode | null = null;
  private panner: StereoPannerNode | null = null;
  private masterGain: GainNode | null = null;
  private lfo: OscillatorNode | null = null;
  private lfoGain: GainNode | null = null;
  private analyser: AnalyserNode | null = null;
  private voices = new Map<number, ActiveVoice>();

  private patch: SynthPatchId = 'analog-pad';
  private enabled = false;
  private lastMod: SynthModulation = {
    cutoffNorm: 0.5,
    vibratoNorm: 0.5,
    panNorm: 0.5,
    resonanceNorm: 0.1,
    expressionNorm: 0.4,
  };

  isRunning(): boolean {
    return this.enabled && this.ctx !== null && this.ctx.state === 'running';
  }

  async enable(): Promise<boolean> {
    try {
      if (!this.ctx) {
        const AudioCtx =
          window.AudioContext ||
          (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
        if (!AudioCtx) return false;
        this.ctx = new AudioCtx();

        this.filter = this.ctx.createBiquadFilter();
        this.filter.type = 'lowpass';
        this.filter.frequency.value = 1800;
        this.filter.Q.value = 2.0;

        this.panner = this.ctx.createStereoPanner();
        this.panner.pan.value = 0;

        this.masterGain = this.ctx.createGain();
        this.masterGain.gain.value = 0.25;

        this.analyser = this.ctx.createAnalyser();
        this.analyser.fftSize = 256;

        this.lfo = this.ctx.createOscillator();
        this.lfo.frequency.value = 5.4;
        this.lfoGain = this.ctx.createGain();
        this.lfoGain.gain.value = 0;
        this.lfo.connect(this.lfoGain);
        this.lfo.start();

        this.filter.connect(this.panner);
        this.panner.connect(this.masterGain);
        this.masterGain.connect(this.analyser);
        this.analyser.connect(this.ctx.destination);
      }
      if (this.ctx.state === 'suspended') {
        await this.ctx.resume();
      }
      this.enabled = true;
      this.applyModulation(this.lastMod);
      return true;
    } catch {
      return false;
    }
  }

  disable(): void {
    this.allNotesOff();
    this.enabled = false;
    if (this.ctx && this.ctx.state === 'running') {
      void this.ctx.suspend();
    }
  }

  setPatch(patch: SynthPatchId): void {
    this.patch = patch;
    const notes = Array.from(this.voices.keys());
    if (notes.length > 0 && this.enabled) {
      this.allNotesOff();
      for (const n of notes) this.noteOn(n, 100);
    }
  }

  applyModulation(mod: SynthModulation): void {
    this.lastMod = mod;
    if (!this.ctx || !this.filter || !this.panner || !this.masterGain || !this.lfoGain) return;
    const now = this.ctx.currentTime;

    // Logarithmic cutoff 160 Hz .. 9200 Hz
    const cutoffHz = 160 * Math.pow(57.5, Math.max(0, Math.min(1, mod.cutoffNorm)));
    this.filter.frequency.setTargetAtTime(cutoffHz, now, 0.025);

    // Resonance Q 0.8 .. 14.0
    const q = 0.8 + Math.max(0, Math.min(1, mod.resonanceNorm)) * 13.2;
    this.filter.Q.setTargetAtTime(q, now, 0.03);

    // Stereo pan -0.85 .. +0.85
    const pan = (Math.max(0, Math.min(1, mod.panNorm)) * 2 - 1) * 0.85;
    this.panner.pan.setTargetAtTime(pan, now, 0.025);

    // Vibrato depth from Roll distance from center
    const vibDepth = Math.abs(mod.vibratoNorm - 0.5) * 2 * 38;
    this.lfoGain.gain.setTargetAtTime(vibDepth, now, 0.03);

    // Master expression gain from FSR (keep subtle audible floor when holding notes)
    const gain = 0.14 + Math.max(0, Math.min(1, mod.expressionNorm)) * 0.34;
    this.masterGain.gain.setTargetAtTime(gain, now, 0.025);
  }

  noteOn(midiNote: number, velocity = 100): void {
    if (!this.enabled || !this.ctx || !this.filter || !this.lfoGain) return;
    if (this.voices.has(midiNote)) return;

    const now = this.ctx.currentTime;
    const freq = midiNoteToFreq(midiNote);
    const osc1 = this.ctx.createOscillator();
    const osc2 = this.ctx.createOscillator();
    const vGain = this.ctx.createGain();

    switch (this.patch) {
      case 'analog-pad':
        osc1.type = 'sawtooth';
        osc2.type = 'triangle';
        osc1.frequency.value = freq;
        osc2.frequency.value = freq * 1.005;
        break;
      case 'acid-lead':
        osc1.type = 'sawtooth';
        osc2.type = 'square';
        osc1.frequency.value = freq;
        osc2.frequency.value = freq * 0.5;
        break;
      case 'fm-bell':
        osc1.type = 'sine';
        osc2.type = 'triangle';
        osc1.frequency.value = freq;
        osc2.frequency.value = freq * 2.003;
        break;
      case 'sub-bass':
        osc1.type = 'sine';
        osc2.type = 'sawtooth';
        osc1.frequency.value = freq * 0.5;
        osc2.frequency.value = freq * 0.502;
        break;
    }

    this.lfoGain.connect(osc1.detune);
    this.lfoGain.connect(osc2.detune);

    const amp = Math.max(0.08, (velocity / 127) * 0.35);
    vGain.gain.setValueAtTime(0.0001, now);
    vGain.gain.exponentialRampToValueAtTime(amp, now + (this.patch === 'analog-pad' ? 0.08 : 0.015));

    osc1.connect(vGain);
    osc2.connect(vGain);
    vGain.connect(this.filter);

    osc1.start(now);
    osc2.start(now);
    this.voices.set(midiNote, { osc1, osc2, gain: vGain });
  }

  noteOff(midiNote: number): void {
    const v = this.voices.get(midiNote);
    if (!v || !this.ctx) return;
    this.voices.delete(midiNote);
    const now = this.ctx.currentTime;
    v.gain.gain.cancelScheduledValues(now);
    v.gain.gain.setValueAtTime(Math.max(0.0001, v.gain.gain.value), now);
    v.gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.14);
    try {
      v.osc1.stop(now + 0.16);
      v.osc2.stop(now + 0.16);
    } catch {
      // ignore if already stopped
    }
  }

  allNotesOff(): void {
    for (const note of Array.from(this.voices.keys())) {
      this.noteOff(note);
    }
  }

  getWaveformSamples(out: Float32Array<ArrayBuffer>): boolean {
    if (!this.analyser || !this.isRunning()) return false;
    this.analyser.getFloatTimeDomainData(out);
    return true;
  }
}
