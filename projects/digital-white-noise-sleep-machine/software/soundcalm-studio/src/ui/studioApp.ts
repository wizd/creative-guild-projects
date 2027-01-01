import { SoundCalmAudioEngine } from '../audio/engine';
import {
  EQ_BAND_LABELS,
  FACTORY_PRESETS,
  SOUNDSCAPES,
  SoundCalmPreset,
  TimerMinutes,
  formatFirmwareCStruct,
  normalizePreset,
  serializePresetJson,
  validatePresetJson,
} from '../types/preset';

export function mountSoundCalmStudio(root: HTMLElement): void {
  let preset: SoundCalmPreset = normalizePreset(FACTORY_PRESETS[0]);
  let exportFormat: 'json' | 'c' = 'json';

  const engine = new SoundCalmAudioEngine(preset);

  root.innerHTML = `
    <div class="studio-shell">
      <header class="studio-header">
        <div class="brand-group">
          <div class="brand-dot" aria-hidden="true"></div>
          <div>
            <h1 class="brand-title">SoundCalm Mini Studio</h1>
            <p class="brand-sub">零循环实时声学合成台 · 5 段参数均衡器 · RP2040 / MAX98357A 固件预设导出</p>
          </div>
        </div>
        <div class="header-badges">
          <span class="badge badge-amber">Non-Looping xoshiro128++</span>
          <span class="badge">48 kHz WebAudio Worklet</span>
          <span class="badge">595nm 护眼夜光</span>
          <span class="badge">MIT Open Hardware</span>
        </div>
      </header>

      <main class="studio-grid">
        <section class="panel hardware-unit" aria-label="SoundCalm Mini 硬件控制仿真">
          <div class="panel-title-row" style="width:100%">
            <h2 class="panel-title">Ø96mm 声学实体控制盘</h2>
            <span class="panel-meta" id="hw-status-badge">STANDBY</span>
          </div>

          <div class="device-disc" id="device-disc">
            <div class="device-grille"></div>
            <div class="amber-ring" id="amber-ring"></div>
            <button type="button" class="hw-btn hw-btn-top" id="hw-btn-power" title="电源 / 播放切换 (SW1)">⏻</button>
            <button type="button" class="hw-btn hw-btn-right" id="hw-btn-mode" title="切换音景模式 (SW2)">≈</button>
            <button type="button" class="hw-btn hw-btn-bottom" id="hw-btn-timer" title="定时 30/60/90min (SW3)">⏱</button>
            <button type="button" class="hw-btn hw-btn-left" id="hw-btn-lock" title="童锁开关 (SW4)">🔒</button>
            <button type="button" class="rotary-knob" id="rotary-knob" title="阻尼旋钮：点击增减音量">
              <span class="knob-marker"></span>
              <span class="knob-center-label" id="knob-vol-label">65%</span>
            </button>
          </div>

          <button type="button" class="play-cta" id="btn-play-toggle">▶ 开始实时无循环试听</button>
          <div class="lock-notice" id="lock-notice" hidden>🔒 童锁已开启：除童锁键外其余参数调整已锁定，防止夜间误触</div>

          <div class="control-stack">
            <label class="slider-field">
              <span class="slider-label-row">
                <span>主音量 (阻尼旋钮)</span>
                <span class="slider-val" id="val-volume">65%</span>
              </span>
              <input type="range" id="input-volume" min="0" max="100" step="1" value="65" />
            </label>

            <label class="slider-field">
              <span class="slider-label-row">
                <span>低通音调微调 (Tone Cutoff)</span>
                <span class="slider-val" id="val-tone">9500 Hz</span>
              </span>
              <input type="range" id="input-tone" min="800" max="18000" step="100" value="9500" />
            </label>

            <label class="slider-field">
              <span class="slider-label-row">
                <span>595nm 超暗琥珀夜灯亮度</span>
                <span class="slider-val" id="val-amber">12%</span>
              </span>
              <input type="range" id="input-amber" min="0" max="100" step="2" value="12" />
            </label>

            <div class="slider-field">
              <span class="slider-label-row">
                <span>睡眠定时（末段 15 分钟余弦淡出）</span>
                <span class="slider-val" id="val-timer">60 min</span>
              </span>
              <div class="timer-row" id="timer-buttons">
                <button type="button" class="pill-btn" data-timer="0">常开</button>
                <button type="button" class="pill-btn" data-timer="30">30 min</button>
                <button type="button" class="pill-btn active" data-timer="60">60 min</button>
                <button type="button" class="pill-btn" data-timer="90">90 min</button>
              </div>
            </div>
          </div>
        </section>

        <div class="right-col">
          <section class="panel" aria-label="实时声学频谱分析仪">
            <div class="panel-title-row">
              <h2 class="panel-title">实时声学频谱与斜率监测 (FFT)</h2>
              <span class="panel-meta" id="spectrum-readout">MODE: paul_kellet_pink · RMS: -60.0 dBFS</span>
            </div>
            <div class="spectrum-wrap">
              <canvas id="spectrum-canvas" width="900" height="168"></canvas>
            </div>
          </section>

          <section class="panel" aria-label="10种非循环助眠音景">
            <div class="panel-title-row">
              <h2 class="panel-title">10 种真正非循环程序化音景 (Non-Looping DSP)</h2>
              <span class="panel-meta">周期 2¹²⁸ - 1 · 零接缝</span>
            </div>
            <div class="soundscape-grid" id="soundscape-grid"></div>
          </section>

          <section class="panel" aria-label="5段参数均衡器">
            <div class="panel-title-row">
              <h2 class="panel-title">5 段参数均衡器 (5-Band Peaking EQ · ±12 dB)</h2>
              <button type="button" class="action-btn secondary" id="btn-eq-flat">重置平直 (0 dB)</button>
            </div>
            <div class="preset-chips" id="factory-presets"></div>
            <div class="eq-grid" id="eq-grid"></div>
          </section>

          <section class="panel" aria-label="固件预设 JSON 导出">
            <div class="panel-title-row">
              <h2 class="panel-title">固件配置 JSON 导出 / 导入</h2>
              <span class="panel-meta">Schema: soundcalm.preset.v1</span>
            </div>
            <div class="export-toolbar">
              <input type="text" class="preset-name-input" id="input-preset-name" value="" aria-label="预设名称" />
              <button type="button" class="pill-btn active" id="tab-fmt-json">JSON 配置</button>
              <button type="button" class="pill-btn" id="tab-fmt-c">C 固件结构体</button>
              <button type="button" class="action-btn" id="btn-export-json">导出 JSON 文件</button>
              <button type="button" class="action-btn secondary" id="btn-copy-config">复制配置</button>
              <button type="button" class="action-btn secondary" id="btn-apply-json">应用文本框 JSON</button>
            </div>
            <textarea class="json-preview" id="json-preview" spellcheck="false" aria-label="预设 JSON 内容"></textarea>
            <div class="status-toast" id="status-toast" role="status"></div>
          </section>
        </div>
      </main>
    </div>
  `;

  const elHwStatus = root.querySelector<HTMLElement>('#hw-status-badge')!;
  const elAmberRing = root.querySelector<HTMLElement>('#amber-ring')!;
  const elRotaryKnob = root.querySelector<HTMLButtonElement>('#rotary-knob')!;
  const elKnobVol = root.querySelector<HTMLElement>('#knob-vol-label')!;
  const elBtnPlay = root.querySelector<HTMLButtonElement>('#btn-play-toggle')!;
  const elBtnHwPower = root.querySelector<HTMLButtonElement>('#hw-btn-power')!;
  const elBtnHwMode = root.querySelector<HTMLButtonElement>('#hw-btn-mode')!;
  const elBtnHwTimer = root.querySelector<HTMLButtonElement>('#hw-btn-timer')!;
  const elBtnHwLock = root.querySelector<HTMLButtonElement>('#hw-btn-lock')!;
  const elLockNotice = root.querySelector<HTMLElement>('#lock-notice')!;

  const elInputVolume = root.querySelector<HTMLInputElement>('#input-volume')!;
  const elValVolume = root.querySelector<HTMLElement>('#val-volume')!;
  const elInputTone = root.querySelector<HTMLInputElement>('#input-tone')!;
  const elValTone = root.querySelector<HTMLElement>('#val-tone')!;
  const elInputAmber = root.querySelector<HTMLInputElement>('#input-amber')!;
  const elValAmber = root.querySelector<HTMLElement>('#val-amber')!;
  const elValTimer = root.querySelector<HTMLElement>('#val-timer')!;
  const elTimerBtns = root.querySelector<HTMLElement>('#timer-buttons')!;

  const elSoundscapeGrid = root.querySelector<HTMLElement>('#soundscape-grid')!;
  const elFactoryPresets = root.querySelector<HTMLElement>('#factory-presets')!;
  const elEqGrid = root.querySelector<HTMLElement>('#eq-grid')!;
  const elBtnEqFlat = root.querySelector<HTMLButtonElement>('#btn-eq-flat')!;

  const elPresetName = root.querySelector<HTMLInputElement>('#input-preset-name')!;
  const elTabJson = root.querySelector<HTMLButtonElement>('#tab-fmt-json')!;
  const elTabC = root.querySelector<HTMLButtonElement>('#tab-fmt-c')!;
  const elBtnExport = root.querySelector<HTMLButtonElement>('#btn-export-json')!;
  const elBtnCopy = root.querySelector<HTMLButtonElement>('#btn-copy-config')!;
  const elBtnApplyJson = root.querySelector<HTMLButtonElement>('#btn-apply-json')!;
  const elJsonPreview = root.querySelector<HTMLTextAreaElement>('#json-preview')!;
  const elStatusToast = root.querySelector<HTMLElement>('#status-toast')!;
  const elSpectrumReadout = root.querySelector<HTMLElement>('#spectrum-readout')!;
  const elCanvas = root.querySelector<HTMLCanvasElement>('#spectrum-canvas')!;

  function showToast(msg: string, isError = false): void {
    elStatusToast.textContent = msg;
    elStatusToast.className = isError ? 'status-toast error' : 'status-toast';
  }

  function guardChildLock(): boolean {
    if (!preset.childLock) return false;
    showToast('童锁已开启：请先点击左侧实体盘 🔒 键解锁后再调整参数', true);
    return true;
  }

  function renderSoundscapeCards(): void {
    elSoundscapeGrid.innerHTML = SOUNDSCAPES.map(
      (sc) => `
      <button type="button" class="sc-card ${sc.id === preset.soundscapeId ? 'active' : ''}" data-sc-id="${sc.id}">
        <div class="sc-card-top">
          <span class="sc-name">${sc.id + 1}. ${sc.nameZh}</span>
          <span class="sc-tag">${sc.slopeLabel}</span>
        </div>
        <p class="sc-desc">${sc.description}</p>
      </button>
    `
    ).join('');
  }

  function renderFactoryPresets(): void {
    elFactoryPresets.innerHTML = FACTORY_PRESETS.map(
      (fp, idx) => `
      <button type="button" class="pill-btn ${fp.name === preset.name ? 'active' : ''}" data-factory-idx="${idx}">
        ${fp.name}
      </button>
    `
    ).join('');
  }

  function renderEqSliders(): void {
    elEqGrid.innerHTML = EQ_BAND_LABELS.map(
      (label, i) => `
      <div class="eq-band">
        <span class="eq-freq">${label}</span>
        <span class="eq-db" id="eq-val-${i}">${preset.eqBandsDb[i] >= 0 ? '+' : ''}${preset.eqBandsDb[i].toFixed(1)} dB</span>
        <input
          type="range"
          min="-12"
          max="12"
          step="0.5"
          value="${preset.eqBandsDb[i]}"
          data-eq-idx="${i}"
          aria-label="EQ ${label}"
        />
      </div>
    `
    ).join('');
  }

  function syncUi(): void {
    const playing = engine.isPlaying();
    const volPct = Math.round(preset.volume * 100);
    const amberPct = Math.round(preset.amberLedBrightness * 100);

    elHwStatus.textContent = playing ? 'PLAYING · 48kHz' : 'STANDBY';
    elBtnPlay.textContent = playing ? '⏹ 暂停实时试听' : '▶ 开始实时无循环试听';
    elBtnPlay.classList.toggle('is-playing', playing);
    elBtnHwPower.classList.toggle('active', playing);
    elBtnHwLock.classList.toggle('active', preset.childLock);
    elBtnHwTimer.classList.toggle('active', preset.timerMinutes > 0);
    elLockNotice.hidden = !preset.childLock;

    // Rotate knob marker from -135 deg to +135 deg
    const angle = -135 + preset.volume * 270;
    elRotaryKnob.style.transform = `rotate(${angle.toFixed(1)}deg)`;
    elKnobVol.style.transform = `rotate(${(-angle).toFixed(1)}deg)`;
    elKnobVol.textContent = `${volPct}%`;

    const glowAlpha = Math.max(0.08, preset.amberLedBrightness * (playing ? 0.95 : 0.45));
    elAmberRing.style.opacity = String(glowAlpha.toFixed(2));
    elAmberRing.style.boxShadow = `0 0 ${Math.round(8 + preset.amberLedBrightness * 24)}px rgba(232, 155, 60, ${glowAlpha.toFixed(2)})`;

    elInputVolume.value = String(volPct);
    elValVolume.textContent = `${volPct}%`;
    elInputTone.value = String(preset.toneCutoffHz);
    elValTone.textContent = `${preset.toneCutoffHz} Hz`;
    elInputAmber.value = String(amberPct);
    elValAmber.textContent = `${amberPct}%`;
    elValTimer.textContent = preset.timerMinutes === 0 ? '常开' : `${preset.timerMinutes} min`;

    elTimerBtns.querySelectorAll<HTMLButtonElement>('button[data-timer]').forEach((btn) => {
      btn.classList.toggle('active', Number(btn.dataset.timer) === preset.timerMinutes);
    });

    elPresetName.value = preset.name;
    elTabJson.classList.toggle('active', exportFormat === 'json');
    elTabC.classList.toggle('active', exportFormat === 'c');
    elJsonPreview.value = exportFormat === 'json' ? serializePresetJson(preset) : formatFirmwareCStruct(preset);

    renderSoundscapeCards();
    renderFactoryPresets();
    renderEqSliders();
    engine.applyPreset(preset);
  }

  async function togglePlay(): Promise<void> {
    if (guardChildLock()) return;
    if (engine.isPlaying()) {
      engine.stop();
      showToast('已暂停实时合成音频');
    } else {
      await engine.start();
      showToast(`正在实时合成：${SOUNDSCAPES[preset.soundscapeId].nameZh}（零循环 WebAudio Worklet）`);
    }
    syncUi();
  }

  // Wire events
  elBtnPlay.addEventListener('click', () => void togglePlay());
  elBtnHwPower.addEventListener('click', () => void togglePlay());

  elBtnHwMode.addEventListener('click', () => {
    if (guardChildLock()) return;
    const next = SOUNDSCAPES[(preset.soundscapeId + 1) % SOUNDSCAPES.length];
    preset = normalizePreset({ ...preset, soundscapeId: next.id, soundscapeKey: next.key });
    showToast(`已切换音景：${next.nameZh}`);
    syncUi();
  });

  elBtnHwTimer.addEventListener('click', () => {
    if (guardChildLock()) return;
    const cycle: TimerMinutes[] = [0, 30, 60, 90];
    const next = cycle[(cycle.indexOf(preset.timerMinutes) + 1) % cycle.length];
    preset = normalizePreset({ ...preset, timerMinutes: next });
    showToast(next === 0 ? '定时已关闭（整夜常开）' : `睡眠定时设为 ${next} 分钟（含末段 15 分钟淡出）`);
    syncUi();
  });

  elBtnHwLock.addEventListener('click', () => {
    preset = normalizePreset({ ...preset, childLock: !preset.childLock });
    showToast(preset.childLock ? '童锁已开启' : '童锁已解除');
    syncUi();
  });

  elRotaryKnob.addEventListener('click', () => {
    if (guardChildLock()) return;
    const nextVol = preset.volume >= 0.95 ? 0.2 : Number((preset.volume + 0.1).toFixed(2));
    preset = normalizePreset({ ...preset, volume: nextVol });
    syncUi();
  });

  elInputVolume.addEventListener('input', () => {
    if (guardChildLock()) {
      elInputVolume.value = String(Math.round(preset.volume * 100));
      return;
    }
    preset = normalizePreset({ ...preset, volume: Number(elInputVolume.value) / 100 });
    syncUi();
  });

  elInputTone.addEventListener('input', () => {
    if (guardChildLock()) {
      elInputTone.value = String(preset.toneCutoffHz);
      return;
    }
    preset = normalizePreset({ ...preset, toneCutoffHz: Number(elInputTone.value) });
    syncUi();
  });

  elInputAmber.addEventListener('input', () => {
    if (guardChildLock()) {
      elInputAmber.value = String(Math.round(preset.amberLedBrightness * 100));
      return;
    }
    preset = normalizePreset({ ...preset, amberLedBrightness: Number(elInputAmber.value) / 100 });
    syncUi();
  });

  elTimerBtns.addEventListener('click', (e) => {
    const btn = (e.target as HTMLElement).closest<HTMLButtonElement>('button[data-timer]');
    if (!btn || guardChildLock()) return;
    preset = normalizePreset({ ...preset, timerMinutes: Number(btn.dataset.timer) as TimerMinutes });
    syncUi();
  });

  elSoundscapeGrid.addEventListener('click', (e) => {
    const card = (e.target as HTMLElement).closest<HTMLButtonElement>('button[data-sc-id]');
    if (!card || guardChildLock()) return;
    const id = Number(card.dataset.scId);
    const meta = SOUNDSCAPES[id];
    preset = normalizePreset({ ...preset, soundscapeId: meta.id, soundscapeKey: meta.key });
    showToast(`已选中音景：${meta.nameZh}`);
    syncUi();
  });

  elFactoryPresets.addEventListener('click', (e) => {
    const btn = (e.target as HTMLElement).closest<HTMLButtonElement>('button[data-factory-idx]');
    if (!btn || guardChildLock()) return;
    const fp = FACTORY_PRESETS[Number(btn.dataset.factoryIdx)];
    preset = normalizePreset(fp);
    showToast(`已加载预设：${fp.name}`);
    syncUi();
  });

  elEqGrid.addEventListener('input', (e) => {
    const inp = e.target as HTMLInputElement;
    if (!inp.dataset.eqIdx) return;
    const idx = Number(inp.dataset.eqIdx);
    if (guardChildLock()) {
      inp.value = String(preset.eqBandsDb[idx]);
      return;
    }
    const nextEq = [...preset.eqBandsDb] as [number, number, number, number, number];
    nextEq[idx] = Number(inp.value);
    preset = normalizePreset({ ...preset, eqBandsDb: nextEq });
    const valEl = root.querySelector<HTMLElement>(`#eq-val-${idx}`);
    if (valEl) valEl.textContent = `${nextEq[idx] >= 0 ? '+' : ''}${nextEq[idx].toFixed(1)} dB`;
    elJsonPreview.value = exportFormat === 'json' ? serializePresetJson(preset) : formatFirmwareCStruct(preset);
    engine.applyPreset(preset);
  });

  elBtnEqFlat.addEventListener('click', () => {
    if (guardChildLock()) return;
    preset = normalizePreset({ ...preset, eqBandsDb: [0, 0, 0, 0, 0] });
    showToast('5 段均衡器已重置为 0 dB 平直响应');
    syncUi();
  });

  elPresetName.addEventListener('input', () => {
    preset = normalizePreset({ ...preset, name: elPresetName.value });
    elJsonPreview.value = exportFormat === 'json' ? serializePresetJson(preset) : formatFirmwareCStruct(preset);
  });

  elTabJson.addEventListener('click', () => {
    exportFormat = 'json';
    syncUi();
  });

  elTabC.addEventListener('click', () => {
    exportFormat = 'c';
    syncUi();
  });

  elBtnExport.addEventListener('click', () => {
    const jsonText = serializePresetJson(preset);
    const blob = new Blob([jsonText], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    const safeSlug = preset.soundscapeKey.replace(/[^a-z0-9_-]/gi, '_');
    a.href = url;
    a.download = `soundcalm_preset_${safeSlug}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast(`已导出固件预设文件：soundcalm_preset_${safeSlug}.json`);
  });

  elBtnCopy.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(elJsonPreview.value);
      showToast('已复制配置到剪贴板');
    } catch {
      elJsonPreview.select();
      showToast('已选中文本框配置，请按 Ctrl+C 复制');
    }
  });

  elBtnApplyJson.addEventListener('click', () => {
    const res = validatePresetJson(elJsonPreview.value);
    if (!res.ok) {
      showToast(`导入失败：${res.error}`, true);
      return;
    }
    preset = res.preset;
    exportFormat = 'json';
    showToast(`已成功导入预设：${preset.name}`);
    syncUi();
  });

  // Real-time Spectrum & Theoretical EQ/Slope Curve Visualizer
  const ctx2d = elCanvas.getContext('2d')!;
  let animPhase = 0;

  function drawSpectrum(): void {
    const w = elCanvas.width;
    const h = elCanvas.height;
    ctx2d.clearRect(0, 0, w, h);

    // Subtle horizontal dB gridlines
    ctx2d.strokeStyle = 'rgba(242, 236, 227, 0.07)';
    ctx2d.lineWidth = 1;
    for (let g = 1; g <= 3; g++) {
      const y = (h * g) / 4;
      ctx2d.beginPath();
      ctx2d.moveTo(0, y);
      ctx2d.lineTo(w, y);
      ctx2d.stroke();
    }

    const { bins, rmsDb } = engine.getSpectrumData();
    const playing = engine.isPlaying();
    const sc = SOUNDSCAPES[preset.soundscapeId];
    elSpectrumReadout.textContent = `MODE: ${sc.key} · TONE: ${preset.toneCutoffHz}Hz · RMS: ${rmsDb.toFixed(1)} dBFS`;

    // Draw frequency labels at bottom
    const marks = [
      { label: '60Hz', x: 0.08 },
      { label: '230Hz', x: 0.27 },
      { label: '910Hz', x: 0.49 },
      { label: '3.6kHz', x: 0.72 },
      { label: '10kHz', x: 0.91 },
    ];
    ctx2d.fillStyle = 'rgba(168, 160, 149, 0.7)';
    ctx2d.font = '11px monospace';
    for (const m of marks) {
      const mx = m.x * w;
      ctx2d.strokeStyle = 'rgba(242, 236, 227, 0.06)';
      ctx2d.beginPath();
      ctx2d.moveTo(mx, 0);
      ctx2d.lineTo(mx, h - 18);
      ctx2d.stroke();
      ctx2d.fillText(m.label, mx - 16, h - 5);
    }

    // Draw either live FFT bins (when playing & non-zero) or analytical modeled response preview
    animPhase += 0.04;
    const hasLiveSignal = playing && bins.some((b) => b > 2);
    const points = 64;
    ctx2d.beginPath();
    for (let i = 0; i < points; i++) {
      const u = i / (points - 1);
      const x = u * w;
      let norm = 0;
      if (hasLiveSignal) {
        // Log-frequency mapping into FFT bins
        const binIdx = Math.min(bins.length - 1, Math.max(1, Math.floor(Math.pow(bins.length - 1, u))));
        norm = bins[binIdx] / 255;
      } else {
        // Analytical spectral envelope shaped by soundscape slope + 5-band EQ + tone cutoff
        const fHz = 40 * Math.pow(400, u);
        const oct = Math.log2(fHz / 200);
        const baseSlope =
          preset.soundscapeId === 0 ? 0 : preset.soundscapeId === 2 || preset.soundscapeId === 9 ? -6 : -3;
        let db = -18 + oct * baseSlope * 0.55;
        // Apply 5-band EQ influence
        const eqPos = [0.08, 0.27, 0.49, 0.72, 0.91];
        for (let b = 0; b < 5; b++) {
          const dist = (u - eqPos[b]) / 0.14;
          db += preset.eqBandsDb[b] * Math.exp(-dist * dist) * 0.65;
        }
        // Tone lowpass rolloff
        if (fHz > preset.toneCutoffHz) {
          db -= 12 * Math.log2(fHz / preset.toneCutoffHz);
        }
        const shimmer = playing ? Math.sin(animPhase * 1.7 + i * 0.45) * 1.2 : 0;
        norm = Math.max(0.06, Math.min(0.92, (db + 46 + shimmer) / 48)) * (playing ? 1.0 : 0.68);
      }
      const y = h - 22 - norm * (h - 34);
      if (i === 0) ctx2d.moveTo(x, y);
      else ctx2d.lineTo(x, y);
    }

    ctx2d.strokeStyle = playing ? '#f4b459' : 'rgba(232, 155, 60, 0.65)';
    ctx2d.lineWidth = 2.2;
    ctx2d.stroke();

    ctx2d.lineTo(w, h - 20);
    ctx2d.lineTo(0, h - 20);
    ctx2d.closePath();
    const grad = ctx2d.createLinearGradient(0, 14, 0, h - 20);
    grad.addColorStop(0, playing ? 'rgba(232, 155, 60, 0.32)' : 'rgba(232, 155, 60, 0.14)');
    grad.addColorStop(1, 'rgba(232, 155, 60, 0.0)');
    ctx2d.fillStyle = grad;
    ctx2d.fill();

    requestAnimationFrame(drawSpectrum);
  }

  syncUi();
  requestAnimationFrame(drawSpectrum);
}
