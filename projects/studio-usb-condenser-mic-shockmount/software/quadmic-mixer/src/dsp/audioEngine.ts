/**
 * QuadMic USB — Real-Time WebAudio Studio Vocal DSP Engine
 * Supports Built-In Simulated Studio Vocal (with 32 Hz desk rumble & plosives),
 * Live Browser Microphone (getUserMedia), and Local WAV File Audition.
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

import { QuadMicState } from '../protocol/quadmicProtocol';
import {
  MIN_DB,
  buildClicklessMuteCurve,
  clamp,
  computeSoftKneeGrDb,
  dbToLin,
  linToDbfs,
} from './dspMath';

export type AudioSourceMode = 'sim' | 'mic' | 'wav';

export interface TelemetrySnapshot {
  running: boolean;
  sourceMode: AudioSourceMode;
  inRmsDb: number;
  inPeakDb: number;
  outRmsDb: number;
  outPeakDb: number;
  peakHoldDb: number;
  grDb: number;
  gateOpen: boolean;
  clipped: boolean;
  rumbleEnergyDb: number;
  fftData: Uint8Array;
  waveform: Float32Array;
}

export class QuadMicAudioEngine {
  private ctx: AudioContext | null = null;
  private running = false;
  private sourceMode: AudioSourceMode = 'sim';
  private monitorAudible = false;
  private state: QuadMicState;

  // WebAudio graph nodes
  private sourceBus: GainNode | null = null;
  private inputGain: GainNode | null = null;
  private preAnalyser: AnalyserNode | null = null;
  private hpfNode: BiquadFilterNode | null = null;
  private polarNode: BiquadFilterNode | null = null;
  private gateGain: GainNode | null = null;
  private compNode: DynamicsCompressorNode | null = null;
  private makeupGain: GainNode | null = null;
  private limiterNode: WaveShaperNode | null = null;
  private muteGain: GainNode | null = null;
  private postAnalyser: AnalyserNode | null = null;
  private monitorGain: GainNode | null = null;

  // Active source handles
  private simTimer: number | null = null;
  private simNodes: AudioNode[] = [];
  private micStream: MediaStream | null = null;
  private micSource: MediaStreamAudioSourceNode | null = null;
  private wavBuffer: AudioBuffer | null = null;
  private wavSource: AudioBufferSourceNode | null = null;

  // Metering state
  private preTimeBuf = new Float32Array(1024);
  private postTimeBuf = new Float32Array(1024);
  private postFreqBuf = new Uint8Array(512);
  private peakHoldDb = MIN_DB;
  private peakHoldLastMs = 0;
  private gateOpen = true;
  private gateHoldUntilMs = 0;
  private simPhase = 0;

  constructor(initialState: QuadMicState) {
    this.state = { ...initialState };
  }

  public isRunning(): boolean {
    return this.running;
  }

  public getSourceMode(): AudioSourceMode {
    return this.sourceMode;
  }

  public setMonitorAudible(audible: boolean): void {
    this.monitorAudible = audible;
    if (this.ctx && this.monitorGain) {
      const target = audible ? (this.state.hpVol / 100) * 0.45 : 0;
      this.monitorGain.gain.setTargetAtTime(target, this.ctx.currentTime, 0.015);
    }
  }

  private ensureContext(): AudioContext {
    if (this.ctx) return this.ctx;
    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    this.ctx = new AudioCtx({ sampleRate: 48000 });

    this.sourceBus = this.ctx.createGain();
    this.inputGain = this.ctx.createGain();
    this.preAnalyser = this.ctx.createAnalyser();
    this.preAnalyser.fftSize = 1024;
    this.preAnalyser.smoothingTimeConstant = 0.6;

    this.hpfNode = this.ctx.createBiquadFilter();
    this.hpfNode.type = 'highpass';
    this.hpfNode.Q.value = Math.SQRT1_2;

    this.polarNode = this.ctx.createBiquadFilter();
    this.polarNode.type = 'lowshelf';
    this.polarNode.frequency.value = 180;

    this.gateGain = this.ctx.createGain();

    this.compNode = this.ctx.createDynamicsCompressor();
    this.compNode.knee.value = 6;
    this.compNode.attack.value = 0.005;
    this.compNode.release.value = 0.08;

    this.makeupGain = this.ctx.createGain();

    // Brickwall soft-ceiling waveshaper at -1.0 dBFS (0.89125)
    this.limiterNode = this.ctx.createWaveShaper();
    const ceiling = dbToLin(-1.0);
    const n = 2048;
    const curve = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const x = (i * 2) / (n - 1) - 1;
      curve[i] = clamp(ceiling * Math.tanh(x / ceiling), -ceiling, ceiling);
    }
    this.limiterNode.curve = curve;
    this.limiterNode.oversample = '2x';

    this.muteGain = this.ctx.createGain();
    this.muteGain.gain.value = this.state.mute ? 0 : 1;

    this.postAnalyser = this.ctx.createAnalyser();
    this.postAnalyser.fftSize = 1024;
    this.postAnalyser.smoothingTimeConstant = 0.72;

    this.monitorGain = this.ctx.createGain();
    this.monitorGain.gain.value = 0;

    // Wire DSP graph
    this.sourceBus
      .connect(this.inputGain)
      .connect(this.preAnalyser)
      .connect(this.hpfNode)
      .connect(this.polarNode)
      .connect(this.gateGain)
      .connect(this.compNode)
      .connect(this.makeupGain)
      .connect(this.limiterNode)
      .connect(this.muteGain)
      .connect(this.postAnalyser)
      .connect(this.monitorGain)
      .connect(this.ctx.destination);

    this.applyState(this.state, true);
    return this.ctx;
  }

  public applyState(next: QuadMicState, immediate = false): void {
    const prevMute = this.state.mute;
    this.state = { ...next };
    if (!this.ctx) return;

    const now = this.ctx.currentTime;
    const tau = immediate ? 0.001 : 0.015;

    if (this.inputGain) {
      this.inputGain.gain.setTargetAtTime(dbToLin(next.gainDb), now, tau);
    }
    if (this.hpfNode) {
      this.hpfNode.type = next.hpf ? 'highpass' : 'allpass';
      this.hpfNode.frequency.setTargetAtTime(next.hpfHz, now, tau);
    }
    if (this.polarNode) {
      // Cardioid proximity warmth (+2.2 dB @ 180 Hz) vs flat Omni response
      this.polarNode.gain.setTargetAtTime(next.polar === 'cardioid' ? 2.2 : 0.0, now, tau);
    }
    if (this.compNode && this.makeupGain) {
      if (next.comp) {
        this.compNode.threshold.setTargetAtTime(next.compThresh, now, tau);
        this.compNode.ratio.setTargetAtTime(next.compRatio, now, tau);
        this.makeupGain.gain.setTargetAtTime(dbToLin(next.compMakeup), now, tau);
      } else {
        this.compNode.threshold.setTargetAtTime(0, now, tau);
        this.compNode.ratio.setTargetAtTime(1, now, tau);
        this.makeupGain.gain.setTargetAtTime(1, now, tau);
      }
    }
    if (this.muteGain && (immediate || prevMute !== next.mute)) {
      this.muteGain.gain.cancelScheduledValues(now);
      if (immediate) {
        this.muteGain.gain.setValueAtTime(next.mute ? 0 : 1, now);
      } else {
        // Clickless 15 ms raised-cosine ramp matching firmware
        this.muteGain.gain.setValueCurveAtTime(buildClicklessMuteCurve(next.mute, 64), now, 0.015);
      }
    }
    if (this.monitorGain) {
      const target = this.monitorAudible ? (next.hpVol / 100) * 0.45 : 0;
      this.monitorGain.gain.setTargetAtTime(target, now, tau);
    }
  }

  private stopActiveSource(): void {
    if (this.simTimer !== null) {
      window.clearInterval(this.simTimer);
      this.simTimer = null;
    }
    for (const node of this.simNodes) {
      try {
        if ('stop' in node && typeof (node as OscillatorNode).stop === 'function') {
          (node as OscillatorNode).stop();
        }
        node.disconnect();
      } catch {
        // ignore stopped nodes
      }
    }
    this.simNodes = [];

    if (this.micSource) {
      this.micSource.disconnect();
      this.micSource = null;
    }
    if (this.micStream) {
      this.micStream.getTracks().forEach((t) => t.stop());
      this.micStream = null;
    }
    if (this.wavSource) {
      try {
        this.wavSource.stop();
        this.wavSource.disconnect();
      } catch {
        // ignore
      }
      this.wavSource = null;
    }
  }

  /**
   * Start Built-in Studio Vocal Synthesizer:
   * Formant speech cadence + 32 Hz desk rumble (tests HPF) + periodic vocal peaks (tests Compressor).
   */
  public async startSimulatedVocal(): Promise<void> {
    const ctx = this.ensureContext();
    this.stopActiveSource();
    this.sourceMode = 'sim';
    if (ctx.state === 'suspended') {
      await ctx.resume();
    }

    // 1. Formant vocal carrier (fundamental + 2 harmonics shaped by speech envelope)
    const f0 = ctx.createOscillator();
    f0.type = 'sawtooth';
    f0.frequency.value = 148;

    const formant1 = ctx.createBiquadFilter();
    formant1.type = 'bandpass';
    formant1.frequency.value = 540;
    formant1.Q.value = 3.2;

    const formant2 = ctx.createBiquadFilter();
    formant2.type = 'bandpass';
    formant2.frequency.value = 1480;
    formant2.Q.value = 4.5;

    const voiceEnv = ctx.createGain();
    voiceEnv.gain.value = 0.22;

    // 2. Desk rumble oscillator (32 Hz) so toggling 80 Hz HPF has immediate visible effect
    const rumbleOsc = ctx.createOscillator();
    rumbleOsc.type = 'sine';
    rumbleOsc.frequency.value = 32;
    const rumbleGain = ctx.createGain();
    rumbleGain.gain.value = 0.14;

    f0.connect(formant1);
    f0.connect(formant2);
    formant1.connect(voiceEnv);
    formant2.connect(voiceEnv);
    voiceEnv.connect(this.sourceBus!);
    rumbleOsc.connect(rumbleGain).connect(this.sourceBus!);

    f0.start();
    rumbleOsc.start();
    this.simNodes = [f0, formant1, formant2, voiceEnv, rumbleOsc, rumbleGain];

    // Modulate speech syllables, pauses (triggers noise gate) and occasional loud peaks (triggers compressor)
    this.simTimer = window.setInterval(() => {
      if (!this.ctx) return;
      this.simPhase += 0.12;
      const cycle = this.simPhase % 6.0;
      const now = this.ctx.currentTime;

      let amp = 0.002; // quiet room floor during pause
      let pitch = 148;
      if (cycle < 4.2) {
        // Active podcast speech syllables
        const syllable = 0.5 + 0.5 * Math.sin(this.simPhase * 4.7);
        const burst = cycle > 2.6 && cycle < 3.1 ? 1.9 : 1.0; // loud emphasis peak
        amp = (0.14 + 0.24 * syllable) * burst;
        pitch = 135 + 26 * Math.sin(this.simPhase * 1.4);
      }
      f0.frequency.setTargetAtTime(pitch, now, 0.04);
      formant1.frequency.setTargetAtTime(480 + 180 * Math.sin(this.simPhase * 2.1), now, 0.05);
      voiceEnv.gain.setTargetAtTime(amp, now, 0.03);

      // Periodic desk thump every ~2.5s
      const thump = Math.sin(this.simPhase * 1.2) > 0.72 ? 0.22 : 0.07;
      rumbleGain.gain.setTargetAtTime(thump, now, 0.04);
    }, 90);

    this.running = true;
  }

  public async startLiveMicrophone(): Promise<{ ok: boolean; error?: string }> {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      return { ok: false, error: '当前浏览器不支持 getUserMedia 麦克风采集 / Microphone API unavailable.' };
    }
    try {
      const ctx = this.ensureContext();
      this.stopActiveSource();
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: false,
          noiseSuppression: false,
          autoGainControl: false,
          channelCount: 1,
          sampleRate: 48000,
        },
      });
      if (ctx.state === 'suspended') {
        await ctx.resume();
      }
      this.micStream = stream;
      this.micSource = ctx.createMediaStreamSource(stream);
      this.micSource.connect(this.sourceBus!);
      this.sourceMode = 'mic';
      this.running = true;
      return { ok: true };
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      return { ok: false, error: `麦克风权限未授权或设备不可用 (${message})` };
    }
  }

  public async loadAndPlayWav(file: File): Promise<{ ok: boolean; error?: string }> {
    try {
      const ctx = this.ensureContext();
      this.stopActiveSource();
      const arrayBuf = await file.arrayBuffer();
      this.wavBuffer = await ctx.decodeAudioData(arrayBuf);
      if (ctx.state === 'suspended') {
        await ctx.resume();
      }
      const src = ctx.createBufferSource();
      src.buffer = this.wavBuffer;
      src.loop = true;
      src.connect(this.sourceBus!);
      src.start();
      this.wavSource = src;
      this.sourceMode = 'wav';
      this.running = true;
      return { ok: true };
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      return { ok: false, error: `WAV 解码失败 (${message})` };
    }
  }

  public stop(): void {
    this.stopActiveSource();
    this.running = false;
  }

  public resetPeakHold(): void {
    this.peakHoldDb = MIN_DB;
  }

  public sampleTelemetry(): TelemetrySnapshot {
    if (!this.running || !this.ctx || !this.preAnalyser || !this.postAnalyser) {
      this.postFreqBuf.fill(0);
      this.postTimeBuf.fill(0);
      return {
        running: false,
        sourceMode: this.sourceMode,
        inRmsDb: MIN_DB,
        inPeakDb: MIN_DB,
        outRmsDb: MIN_DB,
        outPeakDb: MIN_DB,
        peakHoldDb: this.peakHoldDb,
        grDb: 0,
        gateOpen: false,
        clipped: false,
        rumbleEnergyDb: MIN_DB,
        fftData: this.postFreqBuf,
        waveform: this.postTimeBuf,
      };
    }

    this.preAnalyser.getFloatTimeDomainData(this.preTimeBuf);
    this.postAnalyser.getFloatTimeDomainData(this.postTimeBuf);
    this.postAnalyser.getByteFrequencyData(this.postFreqBuf);

    let inSq = 0;
    let inPk = 0;
    for (let i = 0; i < this.preTimeBuf.length; i++) {
      const s = this.preTimeBuf[i];
      inSq += s * s;
      const a = Math.abs(s);
      if (a > inPk) inPk = a;
    }
    const inRmsDb = linToDbfs(Math.sqrt(inSq / this.preTimeBuf.length));
    const inPeakDb = linToDbfs(inPk);

    // Update real-time hysteresis Noise Gate gain node
    const nowMs = performance.now();
    if (this.state.gate) {
      if (inRmsDb >= this.state.gateThresh) {
        this.gateOpen = true;
        this.gateHoldUntilMs = nowMs + 80;
      } else if (inRmsDb < this.state.gateThresh - 4 && nowMs > this.gateHoldUntilMs) {
        this.gateOpen = false;
      }
      if (this.gateGain) {
        this.gateGain.gain.setTargetAtTime(
          this.gateOpen ? 1.0 : dbToLin(-48),
          this.ctx.currentTime,
          this.gateOpen ? 0.004 : 0.06
        );
      }
    } else {
      this.gateOpen = true;
      if (this.gateGain) {
        this.gateGain.gain.setTargetAtTime(1.0, this.ctx.currentTime, 0.005);
      }
    }

    let outSq = 0;
    let outPk = 0;
    for (let i = 0; i < this.postTimeBuf.length; i++) {
      const s = this.postTimeBuf[i];
      outSq += s * s;
      const a = Math.abs(s);
      if (a > outPk) outPk = a;
    }
    const outRmsDb = this.state.mute ? MIN_DB : linToDbfs(Math.sqrt(outSq / this.postTimeBuf.length));
    const outPeakDb = this.state.mute ? MIN_DB : linToDbfs(outPk);

    if (outPeakDb >= this.peakHoldDb) {
      this.peakHoldDb = outPeakDb;
      this.peakHoldLastMs = nowMs;
    } else if (nowMs - this.peakHoldLastMs > 1800) {
      this.peakHoldDb = Math.max(outPeakDb, this.peakHoldDb - 0.8);
    }

    // Read DynamicsCompressorNode.reduction (negative dB) + analytical floor
    let grDb = 0;
    if (this.state.comp && !this.state.mute) {
      const hwRed = this.compNode ? Math.abs(this.compNode.reduction) : 0;
      const calcRed = computeSoftKneeGrDb(inPeakDb, this.state.compThresh, this.state.compRatio, 6);
      grDb = Math.max(hwRed, calcRed * 0.7);
    }

    // Low-frequency energy (< 80 Hz = bins 0..2 at 48kHz/1024 FFT)
    const rumbleBinAvg = (this.postFreqBuf[0] + this.postFreqBuf[1] + this.postFreqBuf[2]) / (3 * 255);
    const rumbleEnergyDb = linToDbfs(rumbleBinAvg);

    return {
      running: true,
      sourceMode: this.sourceMode,
      inRmsDb,
      inPeakDb,
      outRmsDb,
      outPeakDb,
      peakHoldDb: this.peakHoldDb,
      grDb,
      gateOpen: this.gateOpen,
      clipped: outPeakDb > -0.3,
      rumbleEnergyDb,
      fftData: this.postFreqBuf,
      waveform: this.postTimeBuf,
    };
  }
}
