import { WebAudioSynthEngine } from "./audio-engine.js";
import { OledScopeRenderer } from "./oled-canvas.js";
import { cloneState, FACTORY_PRESETS } from "./presets.js";
import { decodeSysEx, encodeSysEx, exportPatchJson, parsePatchJson } from "./sysex.js";
import {
  CHORD_NAMES,
  DRUM_NAMES,
  formatMidiNote,
  TRACK_META,
  type ChordTypeId,
  type PocketSynthState,
  type TrackId,
  type WaveformId,
} from "./types.js";

interface MidiAccessLike {
  outputs: Map<string, { id: string; name?: string; send: (data: Uint8Array | number[]) => void }>;
}

let state: PocketSynthState = cloneState(FACTORY_PRESETS[0]());
let selectedTrack: TrackId = 0;
let selectedStep = 0;
let currentPlayStep = -1;
let midiAccess: MidiAccessLike | null = null;

const $ = <T extends HTMLElement>(sel: string): T => {
  const el = document.querySelector<T>(sel);
  if (!el) throw new Error(`Missing DOM element: ${sel}`);
  return el;
};

const engine = new WebAudioSynthEngine(state, (step) => {
  currentPlayStep = step;
  updatePlayheadHighlight();
});

function setStatus(msg: string): void {
  $("#status-banner").textContent = msg;
}

function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function updatePlayheadHighlight(): void {
  document.querySelectorAll<HTMLElement>(".step-pad").forEach((el) => {
    const s = Number(el.dataset.step);
    el.classList.toggle("playing", engine.isPlaying() && s === currentPlayStep);
  });
}

function renderSequencerGrid(): void {
  const grid = $("#sequencer-grid");
  grid.innerHTML = "";

  TRACK_META.forEach((meta) => {
    const row = document.createElement("div");
    row.className = `track-row${meta.id === selectedTrack ? " selected" : ""}`;
    row.style.setProperty("--track-color", meta.color);

    const header = document.createElement("div");
    header.className = "track-header";

    const selBtn = document.createElement("button");
    selBtn.type = "button";
    selBtn.className = "track-select-btn";
    selBtn.dataset.testid = `track-select-${meta.id}`;
    selBtn.innerHTML = `<span class="track-badge">${meta.short}</span><span class="track-name">${meta.label}</span>`;
    selBtn.addEventListener("click", () => {
      selectedTrack = meta.id;
      renderAll();
    });

    const muteBtn = document.createElement("button");
    muteBtn.type = "button";
    muteBtn.className = `mute-btn${state.patches[meta.id].muted ? " muted" : ""}`;
    muteBtn.textContent = state.patches[meta.id].muted ? "M" : "ON";
    muteBtn.title = `Toggle ${meta.label} mute`;
    muteBtn.addEventListener("click", () => {
      state.patches[meta.id].muted = !state.patches[meta.id].muted;
      engine.setState(state);
      renderSequencerGrid();
    });

    header.append(selBtn, muteBtn);
    row.appendChild(header);

    const stepsWrap = document.createElement("div");
    stepsWrap.className = "steps-row";
    for (let s = 0; s < 16; s++) {
      const st = state.steps[meta.id][s];
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = [
        "step-pad",
        st.active ? "active" : "",
        st.accent ? "accent" : "",
        s % 4 === 0 ? "beat-start" : "",
        meta.id === selectedTrack && s === selectedStep ? "inspected" : "",
        engine.isPlaying() && s === currentPlayStep ? "playing" : "",
      ]
        .filter(Boolean)
        .join(" ");
      btn.dataset.track = String(meta.id);
      btn.dataset.step = String(s);
      btn.dataset.testid = `step-${meta.id}-${s}`;
      btn.innerHTML = `<span class="step-led"></span><span class="step-num">${s + 1}</span><span class="step-note">${
        st.active ? formatMidiNote(st.note, meta.id) : "·"
      }</span>`;

      btn.addEventListener("click", () => {
        selectedTrack = meta.id;
        selectedStep = s;
        st.active = !st.active;
        engine.setState(state);
        if (st.active) {
          engine.previewStep(meta.id, st.note, st.chordType);
        }
        renderAll();
      });

      btn.addEventListener("contextmenu", (ev) => {
        ev.preventDefault();
        selectedTrack = meta.id;
        selectedStep = s;
        renderStepInspector();
        renderSequencerGrid();
      });

      stepsWrap.appendChild(btn);
    }

    row.appendChild(stepsWrap);
    grid.appendChild(row);
  });
}

function renderSynthControls(): void {
  const p = state.patches[selectedTrack];
  const meta = TRACK_META[selectedTrack];
  $("#synth-track-title").textContent = `Track ${selectedTrack + 1} · ${meta.label} (${meta.engine})`;

  const waveSel = $<HTMLSelectElement>("#ctrl-waveform");
  waveSel.value = String(p.waveform);

  const sliderMap: Array<[string, keyof typeof p, string]> = [
    ["#ctrl-level", "level", "#val-level"],
    ["#ctrl-cutoff", "cutoff", "#val-cutoff"],
    ["#ctrl-reso", "reso", "#val-reso"],
    ["#ctrl-attack", "attack", "#val-attack"],
    ["#ctrl-decay", "decay", "#val-decay"],
    ["#ctrl-sustain", "sustain", "#val-sustain"],
    ["#ctrl-release", "release", "#val-release"],
    ["#ctrl-extra", "extra", "#val-extra"],
  ];

  sliderMap.forEach(([id, key, valId]) => {
    const inp = $<HTMLInputElement>(id);
    inp.value = String(p[key]);
    $(valId).textContent = String(p[key]);
  });
}

function renderStepInspector(): void {
  const st = state.steps[selectedTrack][selectedStep];
  const meta = TRACK_META[selectedTrack];
  $("#inspector-label").textContent = `${meta.short} Step ${selectedStep + 1}`;
  $<HTMLInputElement>("#step-active").checked = st.active;
  $<HTMLInputElement>("#step-accent").checked = st.accent;
  $<HTMLInputElement>("#step-velocity").value = String(st.velocity);
  $("#val-step-velocity").textContent = String(st.velocity);
  $<HTMLInputElement>("#step-gate").value = String(st.gate7);
  $("#val-step-gate").textContent = `${Math.round(10 + (st.gate7 / 127) * 90)}%`;

  const noteSel = $<HTMLSelectElement>("#step-note");
  noteSel.innerHTML = "";
  if (selectedTrack === 0) {
    Object.entries(DRUM_NAMES).forEach(([midi, name]) => {
      const opt = document.createElement("option");
      opt.value = midi;
      opt.textContent = `${name} (${midi})`;
      noteSel.appendChild(opt);
    });
  } else {
    const lo = selectedTrack === 1 ? 28 : 44;
    const hi = selectedTrack === 1 ? 60 : 84;
    for (let n = lo; n <= hi; n++) {
      const opt = document.createElement("option");
      opt.value = String(n);
      opt.textContent = `${formatMidiNote(n, selectedTrack)} (${n})`;
      noteSel.appendChild(opt);
    }
  }
  noteSel.value = String(st.note);

  const chordWrap = $("#chord-type-wrap");
  chordWrap.style.display = selectedTrack === 3 ? "flex" : "none";
  const chordSel = $<HTMLSelectElement>("#step-chord");
  chordSel.innerHTML = "";
  CHORD_NAMES.forEach((name, idx) => {
    const opt = document.createElement("option");
    opt.value = String(idx);
    opt.textContent = name;
    chordSel.appendChild(opt);
  });
  chordSel.value = String(st.chordType);
}

function renderGlobalControls(): void {
  $<HTMLInputElement>("#ctrl-bpm").value = String(state.bpm);
  $("#val-bpm").textContent = `${state.bpm.toFixed(0)} BPM`;
  $<HTMLInputElement>("#ctrl-swing").value = String(state.swingPct);
  $("#val-swing").textContent = `${state.swingPct}%`;
  $<HTMLInputElement>("#ctrl-master-cutoff").value = String(Math.round(state.masterCutoff * 100));
  $("#val-master-cutoff").textContent = `${Math.round(state.masterCutoff * 100)}%`;
  $<HTMLInputElement>("#ctrl-master-reso").value = String(Math.round(state.masterReso * 100));
  $("#val-master-reso").textContent = `${Math.round(state.masterReso * 100)}%`;
  $("#patch-title").textContent = state.name;
}

function renderAll(): void {
  renderGlobalControls();
  renderSequencerGrid();
  renderSynthControls();
  renderStepInspector();
}

function bindEvents(): void {
  // Play / Stop
  const playBtn = $<HTMLButtonElement>("#btn-play");
  playBtn.addEventListener("click", () => {
    if (engine.isPlaying()) {
      engine.stop();
      currentPlayStep = -1;
      playBtn.textContent = "▶ PLAY";
      playBtn.classList.remove("playing");
      updatePlayheadHighlight();
      setStatus("Sequencer stopped.");
    } else {
      engine.setState(state);
      engine.start();
      playBtn.textContent = "■ STOP";
      playBtn.classList.add("playing");
      setStatus(`Playing "${state.name}" at ${state.bpm.toFixed(0)} BPM (Swing ${state.swingPct}%).`);
    }
  });

  // Preset selector
  const presetSel = $<HTMLSelectElement>("#preset-select");
  FACTORY_PRESETS.forEach((fn, idx) => {
    const opt = document.createElement("option");
    opt.value = String(idx);
    opt.textContent = fn().name;
    presetSel.appendChild(opt);
  });
  presetSel.addEventListener("change", () => {
    const idx = Number(presetSel.value);
    state = cloneState(FACTORY_PRESETS[idx]());
    engine.setState(state);
    renderAll();
    setStatus(`Loaded factory preset: ${state.name}`);
  });

  // Global sliders
  $<HTMLInputElement>("#ctrl-bpm").addEventListener("input", (e) => {
    state.bpm = Number((e.target as HTMLInputElement).value);
    engine.setState(state);
    renderGlobalControls();
  });
  $<HTMLInputElement>("#ctrl-swing").addEventListener("input", (e) => {
    state.swingPct = Number((e.target as HTMLInputElement).value);
    engine.setState(state);
    renderGlobalControls();
  });
  $<HTMLInputElement>("#ctrl-master-cutoff").addEventListener("input", (e) => {
    state.masterCutoff = Number((e.target as HTMLInputElement).value) / 100;
    engine.setState(state);
    renderGlobalControls();
  });
  $<HTMLInputElement>("#ctrl-master-reso").addEventListener("input", (e) => {
    state.masterReso = Number((e.target as HTMLInputElement).value) / 100;
    engine.setState(state);
    renderGlobalControls();
  });

  // Per-track synth sliders
  $<HTMLSelectElement>("#ctrl-waveform").addEventListener("change", (e) => {
    state.patches[selectedTrack].waveform = Number((e.target as HTMLSelectElement).value) as WaveformId;
    engine.setState(state);
  });

  const patchKeys: Array<[string, "level" | "cutoff" | "reso" | "attack" | "decay" | "sustain" | "release" | "extra"]> = [
    ["#ctrl-level", "level"],
    ["#ctrl-cutoff", "cutoff"],
    ["#ctrl-reso", "reso"],
    ["#ctrl-attack", "attack"],
    ["#ctrl-decay", "decay"],
    ["#ctrl-sustain", "sustain"],
    ["#ctrl-release", "release"],
    ["#ctrl-extra", "extra"],
  ];
  patchKeys.forEach(([sel, key]) => {
    $<HTMLInputElement>(sel).addEventListener("input", (e) => {
      state.patches[selectedTrack][key] = Number((e.target as HTMLInputElement).value);
      engine.setState(state);
      renderSynthControls();
    });
  });

  // Step inspector controls
  $<HTMLInputElement>("#step-active").addEventListener("change", (e) => {
    state.steps[selectedTrack][selectedStep].active = (e.target as HTMLInputElement).checked;
    engine.setState(state);
    renderSequencerGrid();
  });
  $<HTMLInputElement>("#step-accent").addEventListener("change", (e) => {
    state.steps[selectedTrack][selectedStep].accent = (e.target as HTMLInputElement).checked;
    engine.setState(state);
    renderSequencerGrid();
  });
  $<HTMLSelectElement>("#step-note").addEventListener("change", (e) => {
    state.steps[selectedTrack][selectedStep].note = Number((e.target as HTMLSelectElement).value);
    engine.setState(state);
    renderSequencerGrid();
  });
  $<HTMLSelectElement>("#step-chord").addEventListener("change", (e) => {
    state.steps[selectedTrack][selectedStep].chordType = Number((e.target as HTMLSelectElement).value) as ChordTypeId;
    engine.setState(state);
  });
  $<HTMLInputElement>("#step-velocity").addEventListener("input", (e) => {
    state.steps[selectedTrack][selectedStep].velocity = Number((e.target as HTMLInputElement).value);
    engine.setState(state);
    renderStepInspector();
  });
  $<HTMLInputElement>("#step-gate").addEventListener("input", (e) => {
    state.steps[selectedTrack][selectedStep].gate7 = Number((e.target as HTMLInputElement).value);
    engine.setState(state);
    renderStepInspector();
  });

  // Clear / Randomize Track
  $("#btn-clear-track").addEventListener("click", () => {
    state.steps[selectedTrack].forEach((st) => {
      st.active = false;
    });
    engine.setState(state);
    renderAll();
    setStatus(`Cleared all steps on Track ${selectedTrack + 1}.`);
  });

  $("#btn-rand-track").addEventListener("click", () => {
    const scale = [0, 3, 5, 7, 10, 12];
    const drums = [36, 38, 42, 46, 39, 37];
    state.steps[selectedTrack].forEach((st, idx) => {
      st.active = Math.random() < (selectedTrack === 3 ? 0.28 : 0.55);
      st.accent = idx % 4 === 0 && st.active;
      if (selectedTrack === 0) {
        st.note = drums[Math.floor(Math.random() * drums.length)];
      } else {
        const root = selectedTrack === 1 ? 38 : selectedTrack === 2 ? 62 : 50;
        st.note = root + scale[Math.floor(Math.random() * scale.length)];
      }
      st.chordType = (Math.floor(Math.random() * 5)) as ChordTypeId;
    });
    engine.setState(state);
    renderAll();
    setStatus(`Generated musical Euclidean/scale variation on Track ${selectedTrack + 1}.`);
  });

  // Export JSON
  $("#btn-export-json").addEventListener("click", () => {
    const json = exportPatchJson(state);
    downloadBlob(new Blob([json], { type: "application/json" }), "pocketsynth-patch.json");
    setStatus(`Exported JSON patch (${json.length} bytes).`);
  });

  // Export MIDI SysEx (.syx)
  $("#btn-export-syx").addEventListener("click", () => {
    const syx = encodeSysEx(state);
    downloadBlob(new Blob([syx.buffer as ArrayBuffer], { type: "application/octet-stream" }), "pocketsynth-patch.syx");
    setStatus(`Exported hardware-ready MIDI SysEx dump (${syx.length} bytes, XOR checksum 0x${syx[308].toString(16).padStart(2, "0")}).`);
  });

  // Import JSON or SYX
  const fileInp = $<HTMLInputElement>("#file-import");
  $("#btn-import").addEventListener("click", () => fileInp.click());
  fileInp.addEventListener("change", async () => {
    const file = fileInp.files?.[0];
    if (!file) return;
    try {
      if (file.name.toLowerCase().endsWith(".syx")) {
        const bytes = new Uint8Array(await file.arrayBuffer());
        state = decodeSysEx(bytes, file.name.replace(/\.syx$/i, ""));
      } else {
        state = parsePatchJson(await file.text());
      }
      engine.setState(state);
      renderAll();
      setStatus(`Imported ${file.name} successfully.`);
    } catch (err) {
      setStatus(`Import failed: ${(err as Error).message}`);
    }
    fileInp.value = "";
  });

  // WebMIDI Connect & Send SysEx
  $("#btn-webmidi").addEventListener("click", async () => {
    const nav = navigator as unknown as { requestMIDIAccess?: (opts: { sysex: boolean }) => Promise<MidiAccessLike> };
    if (!nav.requestMIDIAccess) {
      setStatus("WebMIDI unavailable in this browser; use Export .SYX to transfer over USB-MIDI.");
      return;
    }
    try {
      midiAccess = await nav.requestMIDIAccess({ sysex: true });
      const outputs = Array.from(midiAccess.outputs.values());
      if (outputs.length === 0) {
        setStatus("WebMIDI ready — no USB-MIDI PocketSynth hardware connected yet.");
      } else {
        const syx = encodeSysEx(state);
        outputs[0].send(syx);
        setStatus(`Sent ${syx.length}-byte SysEx dump to MIDI device: ${outputs[0].name ?? outputs[0].id}`);
      }
    } catch (err) {
      setStatus(`WebMIDI permission declined or unavailable: ${(err as Error).message}`);
    }
  });
}

function boot(): void {
  renderAll();
  bindEvents();
  const oled = new OledScopeRenderer($<HTMLCanvasElement>("#oled-canvas"));
  const loop = (): void => {
    oled.draw(state, engine, selectedTrack, Math.max(0, currentPlayStep));
    window.requestAnimationFrame(loop);
  };
  window.requestAnimationFrame(loop);
}

boot();
