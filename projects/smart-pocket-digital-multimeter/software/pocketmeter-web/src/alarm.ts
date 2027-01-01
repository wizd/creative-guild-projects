import type { AlarmConfig, AlarmLevel, TelemetryFrame } from './types';

export interface AlarmEvaluation {
  level: AlarmLevel;
  message: string;
}

export function evaluateAlarm(frame: TelemetryFrame, cfg: AlarmConfig): AlarmEvaluation {
  if (frame.selv_warn) {
    return {
      level: 'selv',
      message: `SELV SAFETY LIMIT EXCEEDED (${frame.raw.toFixed(2)} ${frame.unit}) — Disconnect probes immediately!`,
    };
  }
  if (!cfg.enabled || frame.overload) {
    return { level: 'ok', message: 'Within limits' };
  }
  if (cfg.highThreshold !== null && Number.isFinite(cfg.highThreshold) && frame.value > cfg.highThreshold) {
    return {
      level: 'high',
      message: `High threshold exceeded: ${frame.value.toFixed(3)} ${frame.unit} > ${cfg.highThreshold}`,
    };
  }
  if (cfg.lowThreshold !== null && Number.isFinite(cfg.lowThreshold) && frame.value < cfg.lowThreshold) {
    return {
      level: 'low',
      message: `Low threshold breached: ${frame.value.toFixed(3)} ${frame.unit} < ${cfg.lowThreshold}`,
    };
  }
  return { level: 'ok', message: 'Within limits' };
}

export class AlarmNotifier {
  private lastSpokenMs = 0;
  private lastBeepMs = 0;
  private audioCtx: AudioContext | null = null;

  notify(evalRes: AlarmEvaluation, continuity: boolean, cfg: AlarmConfig, nowMs: number = Date.now()): string | null {
    // Audible beep (WebAudio, safe no-op in headless/restricted contexts)
    if (cfg.beepEnabled && (evalRes.level !== 'ok' || continuity)) {
      if (nowMs - this.lastBeepMs >= (continuity ? 250 : 900)) {
        this.lastBeepMs = nowMs;
        this.playTone(evalRes.level === 'selv' ? 2800 : continuity ? 4000 : 1400, continuity ? 0.08 : 0.14);
      }
    }

    // Voice alert (Web Speech API with 4-second cooldown)
    if (cfg.voiceEnabled && evalRes.level !== 'ok' && nowMs - this.lastSpokenMs >= 4000) {
      this.lastSpokenMs = nowMs;
      const speechText =
        evalRes.level === 'selv'
          ? 'Warning. Safety extra low voltage limit exceeded.'
          : evalRes.level === 'high'
            ? 'Alert. High threshold exceeded.'
            : 'Alert. Low threshold breached.';
      this.speak(speechText);
      return speechText;
    }
    return null;
  }

  private playTone(freqHz: number, durationSec: number): void {
    try {
      const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
      if (!Ctx) return;
      if (!this.audioCtx) this.audioCtx = new Ctx();
      if (this.audioCtx.state === 'suspended') return;
      const osc = this.audioCtx.createOscillator();
      const gain = this.audioCtx.createGain();
      osc.type = 'sine';
      osc.frequency.value = freqHz;
      gain.gain.value = 0.06;
      osc.connect(gain);
      gain.connect(this.audioCtx.destination);
      osc.start();
      osc.stop(this.audioCtx.currentTime + durationSec);
    } catch {
      // Ignore audio autoplay / headless restrictions
    }
  }

  private speak(text: string): void {
    try {
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        const utter = new SpeechSynthesisUtterance(text);
        utter.rate = 1.05;
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(utter);
      }
    } catch {
      // Ignore headless speechSynthesis absence
    }
  }
}
