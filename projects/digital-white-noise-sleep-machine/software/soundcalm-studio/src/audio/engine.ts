import { EQ_BAND_FREQS, SoundCalmPreset } from '../types/preset';
import { SOUNDCALM_WORKLET_CODE } from './workletCode';

export class SoundCalmAudioEngine {
  private ctx: AudioContext | null = null;
  private workletNode: AudioWorkletNode | null = null;
  private eqNodes: BiquadFilterNode[] = [];
  private toneNode: BiquadFilterNode | null = null;
  private masterGain: GainNode | null = null;
  private analyser: AnalyserNode | null = null;
  private workletUrl: string | null = null;
  private playing = false;
  private currentPreset: SoundCalmPreset;
  private freqBins = new Uint8Array(128);
  private timeBins = new Float32Array(256);

  constructor(initialPreset: SoundCalmPreset) {
    this.currentPreset = { ...initialPreset, eqBandsDb: [...initialPreset.eqBandsDb] };
  }

  public isPlaying(): boolean {
    return this.playing;
  }

  private async ensureContext(): Promise<void> {
    if (this.ctx) return;

    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    this.ctx = new AudioCtx({ sampleRate: 48000 });

    // Create 5-band Peaking EQ matching firmware/src/soundcalm_dsp.c
    this.eqNodes = EQ_BAND_FREQS.map((freq, idx) => {
      const f = this.ctx!.createBiquadFilter();
      f.type = 'peaking';
      f.frequency.value = freq;
      f.Q.value = 1.1;
      f.gain.value = this.currentPreset.eqBandsDb[idx];
      return f;
    });

    this.toneNode = this.ctx.createBiquadFilter();
    this.toneNode.type = 'lowpass';
    this.toneNode.frequency.value = this.currentPreset.toneCutoffHz;
    this.toneNode.Q.value = 0.7071;

    this.masterGain = this.ctx.createGain();
    this.masterGain.gain.value = 0.0001;

    this.analyser = this.ctx.createAnalyser();
    this.analyser.fftSize = 256;
    this.analyser.smoothingTimeConstant = 0.82;
    this.freqBins = new Uint8Array(this.analyser.frequencyBinCount);
    this.timeBins = new Float32Array(this.analyser.fftSize);

    // Wire EQ -> Tone -> Gain -> Analyser -> Destination
    for (let i = 0; i < this.eqNodes.length - 1; i++) {
      this.eqNodes[i].connect(this.eqNodes[i + 1]);
    }
    this.eqNodes[this.eqNodes.length - 1].connect(this.toneNode);
    this.toneNode.connect(this.masterGain);
    this.masterGain.connect(this.analyser);
    this.analyser.connect(this.ctx.destination);

    // Load non-looping AudioWorkletProcessor
    const blob = new Blob([SOUNDCALM_WORKLET_CODE], { type: 'application/javascript' });
    this.workletUrl = URL.createObjectURL(blob);
    await this.ctx.audioWorklet.addModule(this.workletUrl);
    this.workletNode = new AudioWorkletNode(this.ctx, 'soundcalm-processor', {
      numberOfInputs: 0,
      numberOfOutputs: 1,
      outputChannelCount: [1],
    });
    this.workletNode.port.postMessage({ soundscapeId: this.currentPreset.soundscapeId });
    this.workletNode.connect(this.eqNodes[0]);
  }

  public async start(): Promise<void> {
    await this.ensureContext();
    if (!this.ctx || !this.masterGain) return;
    if (this.ctx.state === 'suspended') {
      await this.ctx.resume();
    }
    const now = this.ctx.currentTime;
    this.masterGain.gain.cancelScheduledValues(now);
    this.masterGain.gain.setTargetAtTime(this.currentPreset.volume, now, 0.045);
    this.playing = true;
  }

  public stop(): void {
    this.playing = false;
    if (!this.ctx || !this.masterGain) return;
    const now = this.ctx.currentTime;
    this.masterGain.gain.cancelScheduledValues(now);
    this.masterGain.gain.setTargetAtTime(0.0001, now, 0.035);
  }

  public applyPreset(preset: SoundCalmPreset): void {
    const modeChanged = preset.soundscapeId !== this.currentPreset.soundscapeId;
    this.currentPreset = { ...preset, eqBandsDb: [...preset.eqBandsDb] };

    if (!this.ctx) return;
    const now = this.ctx.currentTime;

    if (modeChanged && this.workletNode) {
      this.workletNode.port.postMessage({ soundscapeId: preset.soundscapeId });
    }
    this.eqNodes.forEach((node, idx) => {
      node.gain.setTargetAtTime(preset.eqBandsDb[idx], now, 0.025);
    });
    if (this.toneNode) {
      this.toneNode.frequency.setTargetAtTime(preset.toneCutoffHz, now, 0.025);
    }
    if (this.masterGain && this.playing) {
      this.masterGain.gain.setTargetAtTime(preset.volume, now, 0.025);
    }
  }

  public getSpectrumData(): { bins: Uint8Array; rmsDb: number } {
    if (!this.analyser || !this.playing) {
      this.freqBins.fill(0);
      return { bins: this.freqBins, rmsDb: -60 };
    }
    this.analyser.getByteFrequencyData(this.freqBins);
    this.analyser.getFloatTimeDomainData(this.timeBins);
    let sumSq = 0;
    for (let i = 0; i < this.timeBins.length; i++) {
      sumSq += this.timeBins[i] * this.timeBins[i];
    }
    const rms = Math.sqrt(sumSq / this.timeBins.length);
    const rmsDb = rms > 1e-5 ? 20 * Math.log10(rms) : -60;
    return { bins: this.freqBins, rmsDb };
  }

  public dispose(): void {
    if (this.workletUrl) {
      URL.revokeObjectURL(this.workletUrl);
      this.workletUrl = null;
    }
    if (this.ctx) {
      void this.ctx.close();
      this.ctx = null;
    }
  }
}
