/**
 * QuadMic USB — Studio Vocal DSP Mixer & Broadcast Level Monitor Entry Point
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

import './style.css';
import { QuadMicAudioEngine } from './dsp/audioEngine';
import { dbfsToMeterNorm, formatDb } from './dsp/dspMath';
import {
  DEFAULT_QUADMIC_STATE,
  MuteLedMode,
  PolarMode,
  QuadMicState,
  applyStateFrame,
  decodeDeviceLine,
  encodeGetCommand,
  encodeSetCommand,
} from './protocol/quadmicProtocol';
import { QuadMicLedRing } from './ui/ledRing';
import { renderSpectrum, renderVuMeters } from './ui/meters';

interface SerialPortLike {
  open(options: { baudRate: number }): Promise<void>;
  readable: ReadableStream<Uint8Array> | null;
  writable: WritableStream<Uint8Array> | null;
}

const COMP_PRESETS: Record<string, { thresh: number; ratio: number; makeup: number }> = {
  gentle: { thresh: -14, ratio: 2.0, makeup: 2.0 },
  podcast: { thresh: -18, ratio: 3.0, makeup: 4.0 },
  punch: { thresh: -24, ratio: 5.0, makeup: 6.5 },
};

let state: QuadMicState = { ...DEFAULT_QUADMIC_STATE };
const engine = new QuadMicAudioEngine(state);

const logLines: string[] = [];
let serialWriter: WritableStreamDefaultWriter<Uint8Array> | null = null;
const textEncoder = new TextEncoder();

// DOM references
const elNotice = document.getElementById('notice-banner') as HTMLDivElement;
const elDeviceStatus = document.getElementById('device-status') as HTMLSpanElement;
const elProtocolLog = document.getElementById('protocol-log') as HTMLPreElement;
const canvasVu = document.getElementById('canvas-vu') as HTMLCanvasElement;
const canvasSpec = document.getElementById('canvas-spectrum') as HTMLCanvasElement;

const kpiInRms = document.getElementById('kpi-in-rms') as HTMLElement;
const kpiOutPeak = document.getElementById('kpi-out-peak') as HTMLElement;
const kpiPeakHold = document.getElementById('kpi-peak-hold') as HTMLElement;
const kpiGr = document.getElementById('kpi-gr') as HTMLElement;
const badgeGate = document.getElementById('badge-gate-state') as HTMLElement;
const badgeClip = document.getElementById('badge-clip-state') as HTMLElement;

const btnSim = document.getElementById('btn-source-sim') as HTMLButtonElement;
const btnMic = document.getElementById('btn-source-mic') as HTMLButtonElement;
const btnStop = document.getElementById('btn-stop') as HTMLButtonElement;
const inputWav = document.getElementById('input-wav-file') as HTMLInputElement;
const btnMonitor = document.getElementById('btn-monitor-audio') as HTMLButtonElement;
const btnSerial = document.getElementById('btn-connect-serial') as HTMLButtonElement;
const btnResetPeak = document.getElementById('btn-reset-peak') as HTMLButtonElement;

const toggleHpf = document.getElementById('toggle-hpf') as HTMLInputElement;
const toggleComp = document.getElementById('toggle-comp') as HTMLInputElement;
const toggleGate = document.getElementById('toggle-gate') as HTMLInputElement;

const sliderGain = document.getElementById('slider-gain') as HTMLInputElement;
const sliderBright = document.getElementById('slider-bright') as HTMLInputElement;
const sliderMonMix = document.getElementById('slider-mon-mix') as HTMLInputElement;
const sliderHpVol = document.getElementById('slider-hp-vol') as HTMLInputElement;
const sliderCompThresh = document.getElementById('slider-comp-thresh') as HTMLInputElement;
const sliderCompRatio = document.getElementById('slider-comp-ratio') as HTMLInputElement;
const sliderCompMakeup = document.getElementById('slider-comp-makeup') as HTMLInputElement;
const sliderGateThresh = document.getElementById('slider-gate-thresh') as HTMLInputElement;
const inputRgbCustom = document.getElementById('input-rgb-custom') as HTMLInputElement;
const selectMuteLed = document.getElementById('select-mute-led') as HTMLSelectElement;

const ledRing = new QuadMicLedRing(document.getElementById('led-ring-mount') as HTMLElement, () => {
  updateState({ mute: !state.mute }, 'tap-to-mute');
});

function appendProtocolLog(dir: 'TX' | 'RX', frame: string): void {
  const ts = new Date().toTimeString().slice(0, 8);
  logLines.push(`[${ts}] ${dir} ${frame}`);
  while (logLines.length > 6) logLines.shift();
  elProtocolLog.textContent = logLines.join('\n');
}

function sendToHardware(frame: string): void {
  appendProtocolLog('TX', frame);
  if (serialWriter) {
    serialWriter.write(textEncoder.encode(`${frame}\n`)).catch(() => {
      elDeviceStatus.textContent = '串口已断开 · Disconnected';
      elDeviceStatus.classList.remove('status-connected');
      serialWriter = null;
    });
  }
}

function syncUiFromState(): void {
  toggleHpf.checked = state.hpf;
  toggleComp.checked = state.comp;
  toggleGate.checked = state.gate;

  sliderGain.value = String(state.gainDb);
  sliderBright.value = String(state.bright);
  sliderMonMix.value = String(state.monMix);
  sliderHpVol.value = String(state.hpVol);
  sliderCompThresh.value = String(state.compThresh);
  sliderCompRatio.value = String(state.compRatio);
  sliderCompMakeup.value = String(state.compMakeup);
  sliderGateThresh.value = String(state.gateThresh);
  inputRgbCustom.value = state.rgb;
  selectMuteLed.value = state.muteLed;

  (document.getElementById('val-gain') as HTMLElement).textContent = `${state.gainDb >= 0 ? '+' : ''}${state.gainDb.toFixed(1)} dB`;
  (document.getElementById('val-bright') as HTMLElement).textContent = `${state.bright}%`;
  (document.getElementById('val-mon-mix') as HTMLElement).textContent = `${state.monMix}% Mic`;
  (document.getElementById('val-hp-vol') as HTMLElement).textContent = `${state.hpVol}%`;
  (document.getElementById('val-comp-thresh') as HTMLElement).textContent = `${state.compThresh.toFixed(1)} dB`;
  (document.getElementById('val-comp-ratio') as HTMLElement).textContent = `${state.compRatio.toFixed(1)} : 1`;
  (document.getElementById('val-comp-makeup') as HTMLElement).textContent = `+${state.compMakeup.toFixed(1)} dB`;
  (document.getElementById('val-gate-thresh') as HTMLElement).textContent = `${state.gateThresh.toFixed(1)} dB`;

  document.querySelectorAll<HTMLButtonElement>('.hpf-hz-btn').forEach((btn) => {
    btn.classList.toggle('active', Number(btn.dataset.hz) === state.hpfHz);
  });
  document.querySelectorAll<HTMLButtonElement>('[data-polar]').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.polar === state.polar);
  });
  document.querySelectorAll<HTMLButtonElement>('.swatch').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.rgb?.toLowerCase() === state.rgb.toLowerCase());
  });
}

function updateState(patch: Partial<QuadMicState>, _reason: string): void {
  state = { ...state, ...patch };
  engine.applyState(state);
  syncUiFromState();
  sendToHardware(encodeSetCommand(state));
}

// Source controls
btnSim.addEventListener('click', async () => {
  await engine.startSimulatedVocal();
  btnSim.classList.add('active');
  btnMic.classList.remove('active');
  elNotice.textContent = '模拟人声流运行中（含 32Hz 桌面轰鸣与爆发音）：可实时切换 80Hz 低切、压缩器、降噪门与顶部拍击静音。';
});

btnMic.addEventListener('click', async () => {
  const res = await engine.startLiveMicrophone();
  if (res.ok) {
    btnMic.classList.add('active');
    btnSim.classList.remove('active');
    elNotice.textContent = '已接入浏览器实时麦克风（48kHz 原始直通 WebAudio DSP 链）。';
  } else {
    elNotice.textContent = res.error ?? '麦克风启动失败';
  }
});

inputWav.addEventListener('change', async () => {
  const file = inputWav.files?.[0];
  if (!file) return;
  const res = await engine.loadAndPlayWav(file);
  if (res.ok) {
    btnSim.classList.remove('active');
    btnMic.classList.remove('active');
    elNotice.textContent = `正在循环播放本地 WAV 音频并通过 DSP 链实时监测：${file.name}`;
  } else {
    elNotice.textContent = res.error ?? 'WAV 载入失败';
  }
});

btnStop.addEventListener('click', () => {
  engine.stop();
  btnSim.classList.remove('active');
  btnMic.classList.remove('active');
  elNotice.textContent = '音频流已停止。点击「模拟人声试听」或「实时麦克风」重新启动。';
});

btnMonitor.addEventListener('click', () => {
  const next = btnMonitor.getAttribute('aria-pressed') !== 'true';
  btnMonitor.setAttribute('aria-pressed', String(next));
  btnMonitor.textContent = next ? '🎧 浏览器试听: 开' : '🎧 浏览器试听: 关';
  engine.setMonitorAudible(next);
});

btnResetPeak.addEventListener('click', () => {
  engine.resetPeakHold();
});

// WebSerial hardware sync
btnSerial.addEventListener('click', async () => {
  const navSerial = (navigator as unknown as { serial?: { requestPort(): Promise<SerialPortLike> } }).serial;
  if (!navSerial) {
    elNotice.textContent = '当前浏览器不支持 WebSerial API（建议使用 Chrome/Edge），已保持虚拟硬件同步模式。';
    return;
  }
  try {
    const port = await navSerial.requestPort();
    await port.open({ baudRate: 115200 });
    serialWriter = port.writable ? port.writable.getWriter() : null;
    elDeviceStatus.textContent = 'ESP32-S3 已连接 · Live USB';
    elDeviceStatus.classList.add('status-connected');
    sendToHardware(encodeGetCommand());

    if (port.readable) {
      const reader = port.readable.getReader();
      const decoder = new TextDecoder();
      let buf = '';
      (async () => {
        for (;;) {
          const { value, done } = await reader.read();
          if (done) break;
          buf += decoder.decode(value, { stream: true });
          const parts = buf.split('\n');
          buf = parts.pop() ?? '';
          for (const line of parts) {
            const decoded = decodeDeviceLine(line);
            if (decoded?.type === 'state') {
              appendProtocolLog('RX', line.trim());
              state = applyStateFrame(state, decoded);
              engine.applyState(state);
              syncUiFromState();
            }
          }
        }
      })().catch(() => {
        // port closed
      });
    }
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err);
    elNotice.textContent = `WebSerial 未连接：${msg}`;
  }
});

// DSP & RGB control bindings
toggleHpf.addEventListener('change', () => updateState({ hpf: toggleHpf.checked }, 'hpf'));
toggleComp.addEventListener('change', () => updateState({ comp: toggleComp.checked }, 'comp'));
toggleGate.addEventListener('change', () => updateState({ gate: toggleGate.checked }, 'gate'));

document.querySelectorAll<HTMLButtonElement>('.hpf-hz-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    const hz = Number(btn.dataset.hz) as 60 | 80 | 120;
    updateState({ hpfHz: hz, hpf: true }, 'hpf-hz');
  });
});

document.querySelectorAll<HTMLButtonElement>('[data-polar]').forEach((btn) => {
  btn.addEventListener('click', () => {
    updateState({ polar: btn.dataset.polar as PolarMode }, 'polar');
  });
});

document.querySelectorAll<HTMLButtonElement>('.comp-preset').forEach((btn) => {
  btn.addEventListener('click', () => {
    const p = COMP_PRESETS[btn.dataset.preset ?? 'podcast'];
    if (!p) return;
    document.querySelectorAll('.comp-preset').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    updateState({ comp: true, compThresh: p.thresh, compRatio: p.ratio, compMakeup: p.makeup }, 'comp-preset');
  });
});

document.querySelectorAll<HTMLButtonElement>('.swatch').forEach((btn) => {
  btn.addEventListener('click', () => {
    if (btn.dataset.rgb) updateState({ rgb: btn.dataset.rgb }, 'rgb-preset');
  });
});

inputRgbCustom.addEventListener('input', () => updateState({ rgb: inputRgbCustom.value }, 'rgb-custom'));
selectMuteLed.addEventListener('change', () => updateState({ muteLed: selectMuteLed.value as MuteLedMode }, 'mute-led'));

sliderGain.addEventListener('input', () => updateState({ gainDb: Number(sliderGain.value) }, 'gain'));
sliderBright.addEventListener('input', () => updateState({ bright: Number(sliderBright.value) }, 'bright'));
sliderMonMix.addEventListener('input', () => updateState({ monMix: Number(sliderMonMix.value) }, 'mon-mix'));
sliderHpVol.addEventListener('input', () => updateState({ hpVol: Number(sliderHpVol.value) }, 'hp-vol'));
sliderCompThresh.addEventListener('input', () => updateState({ compThresh: Number(sliderCompThresh.value) }, 'comp-thresh'));
sliderCompRatio.addEventListener('input', () => updateState({ compRatio: Number(sliderCompRatio.value) }, 'comp-ratio'));
sliderCompMakeup.addEventListener('input', () => updateState({ compMakeup: Number(sliderCompMakeup.value) }, 'comp-makeup'));
sliderGateThresh.addEventListener('input', () => updateState({ gateThresh: Number(sliderGateThresh.value) }, 'gate-thresh'));

// Keyboard shortcut: M to toggle clickless mute
window.addEventListener('keydown', (ev) => {
  const tag = (ev.target as HTMLElement | null)?.tagName;
  if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA') return;
  if (ev.key === 'm' || ev.key === 'M') {
    ev.preventDefault();
    updateState({ mute: !state.mute }, 'hotkey-mute');
  }
});

// Expose debug handle for deterministic Playwright verification
(window as unknown as Record<string, unknown>).__QUADMIC_DEBUG__ = {
  getState: () => ({ ...state }),
  getTelemetry: () => {
    const t = engine.sampleTelemetry();
    return {
      running: t.running,
      inRmsDb: t.inRmsDb,
      outPeakDb: t.outPeakDb,
      peakHoldDb: t.peakHoldDb,
      grDb: t.grDb,
      gateOpen: t.gateOpen,
      clipped: t.clipped,
    };
  },
};

// Initial render & 60fps metering loop
syncUiFromState();
appendProtocolLog('TX', encodeSetCommand(state));

function tick(): void {
  const telem = engine.sampleTelemetry();
  renderVuMeters(canvasVu, telem, state.mute);
  renderSpectrum(canvasSpec, telem, state);

  ledRing.update({
    muted: state.mute,
    liveHex: state.rgb,
    muteLedMode: state.muteLed,
    brightnessPct: state.bright,
    levelNorm: state.mute ? 0 : dbfsToMeterNorm(telem.outRmsDb),
  });

  kpiInRms.textContent = formatDb(telem.inRmsDb);
  kpiOutPeak.textContent = state.mute ? 'MUTED' : formatDb(telem.outPeakDb);
  kpiPeakHold.textContent = formatDb(telem.peakHoldDb);
  kpiGr.textContent = telem.grDb > 0.1 ? `-${telem.grDb.toFixed(1)} dB` : '0.0 dB';

  if (state.mute) {
    badgeGate.textContent = 'MUTED';
    badgeGate.className = 'mini-badge badge-alert';
  } else if (!state.gate || telem.gateOpen) {
    badgeGate.textContent = 'GATE OPEN';
    badgeGate.className = 'mini-badge badge-ok';
  } else {
    badgeGate.textContent = 'GATE CLOSED';
    badgeGate.className = 'mini-badge badge-warn';
  }

  badgeClip.textContent = telem.clipped ? 'CLIP!' : '0 CLIP';
  badgeClip.className = telem.clipped ? 'mini-badge badge-alert' : 'mini-badge badge-ok';

  window.requestAnimationFrame(tick);
}

window.requestAnimationFrame(tick);
