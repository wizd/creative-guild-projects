/**
 * AudioWorkletProcessor source string mirroring firmware/src/soundcalm_dsp.c
 * 100% non-looping procedural synthesis (xoshiro128++ + Paul Kellet Pink + Brown/Ocean + 4 Fans + Rain/Storm + Hearth).
 */
export const SOUNDCALM_WORKLET_CODE = `
class Biquad {
  constructor() {
    this.b0 = 1; this.b1 = 0; this.b2 = 0;
    this.a1 = 0; this.a2 = 0;
    this.z1 = 0; this.z2 = 0;
  }
  reset() { this.z1 = 0; this.z2 = 0; }
  setBypass() { this.b0 = 1; this.b1 = 0; this.b2 = 0; this.a1 = 0; this.a2 = 0; }
  setLowpass(sr, fc, Q) {
    fc = Math.max(20, Math.min(sr * 0.45, fc));
    const w0 = 2 * Math.PI * fc / sr;
    const cw = Math.cos(w0), sw = Math.sin(w0);
    const alpha = sw / (2 * Q);
    const a0 = 1 + alpha;
    this.b0 = ((1 - cw) * 0.5) / a0;
    this.b1 = (1 - cw) / a0;
    this.b2 = ((1 - cw) * 0.5) / a0;
    this.a1 = (-2 * cw) / a0;
    this.a2 = (1 - alpha) / a0;
  }
  setHighpass(sr, fc, Q) {
    fc = Math.max(20, Math.min(sr * 0.45, fc));
    const w0 = 2 * Math.PI * fc / sr;
    const cw = Math.cos(w0), sw = Math.sin(w0);
    const alpha = sw / (2 * Q);
    const a0 = 1 + alpha;
    this.b0 = ((1 + cw) * 0.5) / a0;
    this.b1 = -(1 + cw) / a0;
    this.b2 = ((1 + cw) * 0.5) / a0;
    this.a1 = (-2 * cw) / a0;
    this.a2 = (1 - alpha) / a0;
  }
  setBandpass(sr, fc, Q) {
    fc = Math.max(20, Math.min(sr * 0.45, fc));
    const w0 = 2 * Math.PI * fc / sr;
    const cw = Math.cos(w0), sw = Math.sin(w0);
    const alpha = sw / (2 * Q);
    const a0 = 1 + alpha;
    this.b0 = alpha / a0;
    this.b1 = 0;
    this.b2 = -alpha / a0;
    this.a1 = (-2 * cw) / a0;
    this.a2 = (1 - alpha) / a0;
  }
  process(x) {
    const y = this.b0 * x + this.z1;
    this.z1 = this.b1 * x - this.a1 * y + this.z2;
    this.z2 = this.b2 * x - this.a2 * y;
    return y;
  }
}

class SoundCalmProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.s = new Uint32Array([0x243F6A88, 0x85A308D3, 0x13198A2E, 0x03707344]);
    this.mode = 1;
    this.pk = new Float32Array(7);
    this.brown = 0;
    this.brownDc = 0;
    this.f1 = new Biquad();
    this.f2 = new Biquad();
    this.f3 = new Biquad();
    this.rainBed = new Biquad();
    this.rainDrop = new Biquad();
    this.thunderLp = new Biquad();
    this.crackleHp = new Biquad();
    this.dropEnv = 0;
    this.thunderEnv = 0;
    this.crackleEnv = 0;
    this.flutterLp = 0;
    this.fanPhase = 0;
    this.waveA = 0;
    this.waveB = 0;
    this.configureFilters(1);

    this.port.onmessage = (e) => {
      if (e.data && typeof e.data.soundscapeId === 'number') {
        this.mode = e.data.soundscapeId;
        this.configureFilters(this.mode);
      }
    };
  }

  rotl(x, k) { return ((x << k) | (x >>> (32 - k))) >>> 0; }
  nextU32() {
    const s = this.s;
    const res = (this.rotl((s[0] + s[3]) >>> 0, 7) + s[0]) >>> 0;
    const t = (s[1] << 9) >>> 0;
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3];
    s[2] ^= t; s[3] = this.rotl(s[3], 11);
    return res;
  }
  randBi() { return ((this.nextU32() >>> 8) / 8388608.0) - 1.0; }
  rand01() { return (this.nextU32() >>> 8) / 16777216.0; }

  pink(w) {
    const p = this.pk;
    p[0] = 0.99886 * p[0] + w * 0.0555179;
    p[1] = 0.99332 * p[1] + w * 0.0750759;
    p[2] = 0.96900 * p[2] + w * 0.1538520;
    p[3] = 0.86650 * p[3] + w * 0.3104856;
    p[4] = 0.55000 * p[4] + w * 0.5329522;
    p[5] = -0.7616 * p[5] - w * 0.0168980;
    const out = p[0] + p[1] + p[2] + p[3] + p[4] + p[5] + p[6] + w * 0.5362;
    p[6] = w * 0.115926;
    return out * 0.11;
  }

  nextBrown(w) {
    this.brown = 0.9965 * this.brown + w * 0.045;
    this.brownDc = 0.9984 * this.brownDc + 0.0016 * this.brown;
    return (this.brown - this.brownDc) * 1.45;
  }

  configureFilters(m) {
    const sr = sampleRate;
    [this.f1, this.f2, this.f3, this.rainBed, this.rainDrop, this.thunderLp, this.crackleHp].forEach(f => f.reset());
    if (m === 3) {
      this.f1.setBandpass(sr, 110, 3.2); this.f2.setBandpass(sr, 220, 3.5); this.f3.setLowpass(sr, 1600, 0.707);
    } else if (m === 4) {
      this.f1.setBandpass(sr, 145, 2.8); this.f2.setBandpass(sr, 290, 3.0); this.f3.setBandpass(sr, 580, 2.4);
    } else if (m === 5) {
      this.f1.setBandpass(sr, 195, 2.6); this.f2.setBandpass(sr, 410, 2.8); this.f3.setBandpass(sr, 820, 2.2);
    } else if (m === 6) {
      this.f1.setBandpass(sr, 125, 2.4); this.f2.setBandpass(sr, 310, 3.2); this.f3.setLowpass(sr, 950, 0.707);
    } else if (m === 7) {
      this.rainBed.setLowpass(sr, 4800, 0.707); this.rainDrop.setBandpass(sr, 3400, 2.5);
    } else if (m === 8) {
      this.rainBed.setLowpass(sr, 6200, 0.707); this.rainDrop.setBandpass(sr, 2400, 1.8); this.thunderLp.setLowpass(sr, 110, 0.85);
    } else if (m === 9) {
      this.f1.setBandpass(sr, 150, 0.70); this.crackleHp.setHighpass(sr, 2600, 0.9); this.f2.setBandpass(sr, 1400, 1.5);
    } else {
      this.f1.setBypass(); this.f2.setBypass(); this.f3.setBypass();
    }
  }

  softLimit(x) {
    if (Math.abs(x) <= 0.7) return x;
    const s = x >= 0 ? 1 : -1;
    return s * (0.7 + 0.26 * Math.tanh((Math.abs(x) - 0.7) / 0.26));
  }

  process(_inputs, outputs) {
    const out = outputs[0][0];
    if (!out) return true;
    const sr = sampleRate;
    const m = this.mode;
    for (let i = 0; i < out.length; i++) {
      const w = this.randBi();
      let y = 0;
      if (m === 0) {
        y = (w + this.randBi()) * 0.22;
      } else if (m === 1) {
        y = this.pink(w) * 1.15;
      } else if (m === 2) {
        const br = this.nextBrown(w);
        this.waveA = (this.waveA + 2 * Math.PI * 0.11 / sr) % (2 * Math.PI);
        this.waveB = (this.waveB + 2 * Math.PI * 0.0679 / sr) % (2 * Math.PI);
        y = br * (0.88 + 0.07 * Math.sin(this.waveA) + 0.05 * Math.sin(this.waveB)) * 0.95;
      } else if (m === 3) {
        const p = this.pink(w);
        this.fanPhase = (this.fanPhase + 2 * Math.PI * 0.43 / sr) % (2 * Math.PI);
        y = (this.f3.process(p) * 0.9 + this.f1.process(w) * 0.55 + this.f2.process(w) * 0.35) * (0.96 + 0.04 * Math.sin(this.fanPhase));
      } else if (m === 4) {
        y = this.pink(w) * 0.85 + this.f1.process(w) * 0.60 + this.f2.process(w) * 0.42 + this.f3.process(w) * 0.28;
      } else if (m === 5) {
        y = (this.pink(w) * 0.78 + w * 0.08 + this.f1.process(w) * 0.58 + this.f2.process(w) * 0.45 + this.f3.process(w) * 0.35) * 0.95;
      } else if (m === 6) {
        y = (this.nextBrown(w) * 0.45 + this.f3.process(this.pink(w)) * 0.70 + this.f1.process(w) * 0.50 + this.f2.process(w) * 0.28) * 0.92;
      } else if (m === 7) {
        const bed = this.rainBed.process(this.pink(w));
        if (this.rand01() < 38 / sr) this.dropEnv = Math.min(1.2, this.dropEnv + 0.3 + 0.45 * this.rand01());
        this.dropEnv *= 0.992;
        y = bed * 0.92 + this.rainDrop.process(w * this.dropEnv) * 0.30;
      } else if (m === 8) {
        const bed = this.rainBed.process(this.pink(w) * 0.95 + w * 0.06);
        const br = this.nextBrown(w);
        if (this.rand01() < 95 / sr) this.dropEnv = Math.min(1.4, this.dropEnv + 0.25 + 0.40 * this.rand01());
        this.dropEnv *= 0.994;
        if (this.rand01() < 0.25 / sr) this.thunderEnv = 0.70 + 0.30 * this.rand01();
        this.thunderEnv *= 0.99993;
        y = (bed * 0.82 + this.rainDrop.process(w * this.dropEnv) * 0.45 + this.thunderLp.process(br) * this.thunderEnv * 1.15) * 0.88;
      } else {
        const bed = this.f1.process(this.nextBrown(w)) * 1.15;
        this.flutterLp = 0.9992 * this.flutterLp + 0.0008 * this.randBi();
        const mod = Math.max(0.55, Math.min(1.25, 0.85 + 2.4 * this.flutterLp));
        if (this.rand01() < 14 / sr) this.crackleEnv = 0.35 + 0.65 * this.rand01();
        this.crackleEnv *= 0.975;
        y = (bed * mod + this.f2.process(this.pink(w)) * 0.22 + this.crackleHp.process(w * this.crackleEnv) * 0.60) * 0.85;
      }
      out[i] = this.softLimit(y);
    }
    return true;
  }
}

registerProcessor('soundcalm-processor', SoundCalmProcessor);
`;
