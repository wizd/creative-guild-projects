import React, { useEffect, useRef } from 'react';
import type { PipoWebAudioSynth, SynthModulation } from '../engine/webAudioSynth';
import type { SynthPatchId } from '../engine/types';

interface Props {
  synth: PipoWebAudioSynth;
  audioEnabled: boolean;
  onToggleAudio: () => void;
  patch: SynthPatchId;
  onChangePatch: (p: SynthPatchId) => void;
  droneHold: boolean;
  onToggleDrone: () => void;
  modulation: SynthModulation;
  onPadPress: (pressed: boolean) => void;
  onTriggerNote: (note: number, active: boolean) => void;
  lang: 'zh' | 'en';
}

const CHORD_PADS = [
  { label: 'C4', note: 60 },
  { label: 'Eb4', note: 63 },
  { label: 'G4', note: 67 },
  { label: 'Bb4', note: 70 },
  { label: 'D5', note: 74 },
  { label: 'F5', note: 77 },
];

export const SynthPanel: React.FC<Props> = ({
  synth,
  audioEnabled,
  onToggleAudio,
  patch,
  onChangePatch,
  droneHold,
  onToggleDrone,
  modulation,
  onPadPress,
  onTriggerNote,
  lang,
}) => {
  const scopeRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    let raf = 0;
    const buf = new Float32Array(new ArrayBuffer(256 * 4));
    let phase = 0;

    const draw = () => {
      const canvas = scopeRef.current;
      if (canvas) {
        const ctx = canvas.getContext('2d');
        if (ctx) {
          const w = canvas.width;
          const h = canvas.height;
          ctx.fillStyle = '#09101c';
          ctx.fillRect(0, 0, w, h);

          ctx.strokeStyle = '#1b2b44';
          ctx.beginPath();
          ctx.moveTo(0, h / 2);
          ctx.lineTo(w, h / 2);
          ctx.stroke();

          const live = synth.getWaveformSamples(buf);
          ctx.strokeStyle = audioEnabled ? '#22d3ee' : '#64748b';
          ctx.lineWidth = 2;
          ctx.beginPath();
          const len = 128;
          for (let i = 0; i < len; i++) {
            const x = (i / (len - 1)) * w;
            let sample = 0;
            if (live) {
              sample = buf[i];
            } else {
              // Deterministic preview wave modulated by pitch/cutoff & fsr when muted
              const freq = 2 + modulation.cutoffNorm * 7;
              const amp = 0.12 + modulation.expressionNorm * 0.55;
              sample = Math.sin(phase + (i / len) * Math.PI * 2 * freq) * amp;
            }
            const y = h / 2 - sample * (h * 0.42);
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          }
          ctx.stroke();
          phase += 0.08 + modulation.resonanceNorm * 0.12;
        }
      }
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [synth, audioEnabled, modulation]);

  const cutoffHz = Math.round(160 * Math.pow(57.5, modulation.cutoffNorm));
  const resQ = (0.8 + modulation.resonanceNorm * 13.2).toFixed(1);
  const panPct = Math.round((modulation.panNorm * 2 - 1) * 100);

  return (
    <section className="panel synth-panel" aria-label="WebAudio Demo Synthesizer">
      <div className="panel-header">
        <div>
          <h2>{lang === 'zh' ? 'WebAudio 内置演示合成器' : 'Built-In WebAudio Demo Synth'}</h2>
          <p className="subtitle">
            {lang === 'zh' ? '无需真机，直接用 3D 姿态与压感实时演奏发声' : 'Zero-hardware real-time auditioning driven by 3D gesture & FSR'}
          </p>
        </div>
        <button
          type="button"
          data-testid="btn-toggle-audio"
          className={`btn ${audioEnabled ? 'btn-primary' : 'btn-accent'}`}
          onClick={onToggleAudio}
        >
          {audioEnabled
            ? lang === 'zh'
              ? '合成器运行中 (静音)'
              : 'Synth Live (Mute)'
            : lang === 'zh'
              ? '启用 WebAudio 发声'
              : 'Enable WebAudio'}
        </button>
      </div>

      <div className="synth-controls">
        <div className="patch-pills">
          {(
            [
              ['analog-pad', 'Analog Pad'],
              ['acid-lead', 'Acid Lead'],
              ['fm-bell', 'FM Bell'],
              ['sub-bass', 'Sub Bass'],
            ] as Array<[SynthPatchId, string]>
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              data-testid={`patch-${id}`}
              className={`pill ${patch === id ? 'pill-active' : ''}`}
              onClick={() => onChangePatch(id)}
            >
              {label}
            </button>
          ))}
        </div>

        <button
          type="button"
          data-testid="btn-drone-hold"
          className={`pill ${droneHold ? 'pill-warn' : ''}`}
          onClick={onToggleDrone}
        >
          {droneHold
            ? lang === 'zh'
              ? '和弦持续: 开 (Cm9)'
              : 'Drone Hold: ON (Cm9)'
            : lang === 'zh'
              ? '和弦持续: 关'
              : 'Drone Hold: OFF'}
        </button>
      </div>

      <canvas ref={scopeRef} width={380} height={74} className="scope-canvas" />

      <div className="synth-telemetry mono">
        <span>CUTOFF {cutoffHz} Hz</span>
        <span>RES Q {resQ}</span>
        <span>PAN {panPct >= 0 ? `R${panPct}` : `L${Math.abs(panPct)}`}</span>
        <span>EXPR {Math.round(modulation.expressionNorm * 100)}%</span>
      </div>

      <div className="pad-row">
        <button
          type="button"
          className="fsr-trigger-btn"
          data-testid="btn-fsr-squeeze"
          onPointerDown={() => onPadPress(true)}
          onPointerUp={() => onPadPress(false)}
          onPointerLeave={() => onPadPress(false)}
        >
          {lang === 'zh' ? '按住模拟橙色 FSR 软帽触发' : 'Hold to Press Orange FSR Pad'}
        </button>
        <div className="note-keys">
          {CHORD_PADS.map((p) => (
            <button
              key={p.note}
              type="button"
              className="note-key"
              data-testid={`note-key-${p.note}`}
              onPointerDown={() => onTriggerNote(p.note, true)}
              onPointerUp={() => onTriggerNote(p.note, false)}
              onPointerLeave={() => onTriggerNote(p.note, false)}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>
    </section>
  );
};
