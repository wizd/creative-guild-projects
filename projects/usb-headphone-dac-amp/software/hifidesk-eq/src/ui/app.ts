import { parseAutoEqText, serializeAutoEqText } from "../dsp/autoeq.js";
import { clamp, computeRecommendedPreampDb, EqBand, FilterType } from "../dsp/biquad.js";
import { clonePreset, EqPreset, HEADPHONE_PRESETS } from "../dsp/presets.js";
import { CrossfeedModeId, HardwareBridge } from "../hardware/protocol.js";
import { FrequencyResponseChart } from "./chart.js";

const SAMPLE_RATE_LEDS: Record<number, { label: string; colorClass: string }> = {
  48000: { label: "48 kHz · PCM 32-bit", colorClass: "led-blue" },
  96000: { label: "96 kHz · Hi-Res", colorClass: "led-cyan" },
  192000: { label: "192 kHz · Studio", colorClass: "led-amber" },
  384000: { label: "384 kHz · Master", colorClass: "led-magenta" },
};

export class HiFiDeskApp {
  private bands: EqBand[];
  private preampDb: number;
  private activePresetId = "harman-2018";
  private sampleRateHz = 192000;
  private crossfeedMode: CrossfeedModeId = 1;
  private gainHigh = false;
  private selectedBandIdx = 0;
  private showTargetOverlay = true;
  private showPhase = false;
  private bridge = new HardwareBridge();
  private chart: FrequencyResponseChart;

  constructor(private root: HTMLElement) {
    const initial = HEADPHONE_PRESETS[0];
    const cloned = clonePreset(initial);
    this.bands = cloned.bands;
    this.preampDb = cloned.preampDb;

    this.mountLayout();
    const chartHost = this.mustEl<HTMLElement>("#eq-chart-host");
    this.chart = new FrequencyResponseChart(
      chartHost,
      this.getChartState(),
      {
        onSelectBand: (idx) => {
          this.selectedBandIdx = idx;
          this.syncUi();
        },
        onUpdateBand: (idx, patch) => {
          this.bands[idx] = { ...this.bands[idx], ...patch };
          this.activePresetId = "custom";
          this.syncUi();
        },
      }
    );

    this.bindControls();
    this.syncUi();
    void this.syncHardware("Initial Harman Over-Ear 2018 profile loaded");
  }

  private mustEl<T extends HTMLElement>(sel: string): T {
    const el = this.root.querySelector<T>(sel);
    if (!el) throw new Error(`Missing required element ${sel}`);
    return el;
  }

  private getTargetPreset(): EqPreset {
    return HEADPHONE_PRESETS.find((p) => p.id === this.activePresetId) ?? HEADPHONE_PRESETS[0];
  }

  private getChartState() {
    const target = this.getTargetPreset();
    return {
      bands: this.bands,
      preampDb: this.preampDb,
      sampleRateHz: this.sampleRateHz,
      selectedBandIdx: this.selectedBandIdx,
      showTargetOverlay: this.showTargetOverlay,
      targetBands: target.bands,
      targetPreampDb: target.preampDb,
      showPhase: this.showPhase,
    };
  }

  private mountLayout(): void {
    const presetButtons = HEADPHONE_PRESETS.map(
      (p) =>
        `<button type="button" class="preset-btn" data-preset="${p.id}" title="${p.description}">${p.name}</button>`
    ).join("");

    this.root.innerHTML = `
      <header class="topbar">
        <div class="brand">
          <div class="brand-mark" aria-hidden="true">HD</div>
          <div>
            <h1>HiFiDesk DAC <span class="badge">32-Bit / 384 kHz</span></h1>
            <p class="subtitle">10-Band Hardware Biquad PEQ &amp; BS2B Crossfeed Studio · MIT Open Hardware</p>
          </div>
        </div>
        <div class="hw-status-bar">
          <div class="led-indicator" id="sr-led-pill">
            <span class="led-dot led-amber" id="sr-led-dot"></span>
            <span id="sr-led-text">192 kHz · Studio</span>
          </div>
          <div class="hw-chip" id="relay-chip">RELAY: ACTIVE (G6K-2F)</div>
          <button type="button" class="btn btn-primary" id="btn-connect">Connect USB DAC (WebSerial)</button>
        </div>
      </header>

      <section class="control-strip">
        <div class="control-group">
          <label class="group-label">Target Curve Presets</label>
          <div class="preset-row" id="preset-row">${presetButtons}</div>
        </div>
        <div class="control-group control-actions">
          <button type="button" class="btn" id="btn-auto-preamp">Auto Headroom</button>
          <button type="button" class="btn" id="btn-autoeq">Import / Export AutoEQ</button>
          <button type="button" class="btn" id="btn-sync-hw">Push to DAC Flash</button>
          <button type="button" class="btn btn-ghost" id="btn-reset-flat">Reset Flat</button>
        </div>
      </section>

      <main class="studio-grid">
        <section class="card chart-card">
          <div class="card-head">
            <div>
              <h2>Frequency Response (20 Hz – 20 kHz)</h2>
              <p class="muted">Drag nodes to tune Frequency &amp; Gain · Scroll wheel on node adjusts Q · Double-click zeroes gain</p>
            </div>
            <div class="legend" aria-label="Chart series legend">
              <span class="legend-item"><i class="swatch sw-composite"></i>Composite PEQ</span>
              <span class="legend-item"><i class="swatch sw-band"></i>Selected Band</span>
              <label class="legend-toggle"><input type="checkbox" id="chk-target" checked /><i class="swatch sw-target"></i>Target Curve</label>
              <label class="legend-toggle"><input type="checkbox" id="chk-phase" /><i class="swatch sw-phase"></i>Phase (°)</label>
            </div>
          </div>
          <div id="eq-chart-host"></div>
        </section>

        <aside class="card hw-panel">
          <h2>Hardware DSP &amp; Amp Stage</h2>
          <div class="field">
            <label for="preamp-slider">Pre-Amp Headroom (<span id="preamp-readout">-5.5 dB</span>)</label>
            <input type="range" id="preamp-slider" min="-18" max="6" step="0.1" value="-5.5" />
          </div>

          <div class="field">
            <label for="sample-rate-select">UAC2 Sample Rate (SA9123L)</label>
            <select id="sample-rate-select">
              <option value="48000">48 kHz (Blue LED)</option>
              <option value="96000">96 kHz (Cyan LED)</option>
              <option value="192000" selected>192 kHz (Amber LED)</option>
              <option value="384000">384 kHz (Magenta LED)</option>
            </select>
          </div>

          <div class="field">
            <label for="crossfeed-select">BS2B Hardware Crossfeed</label>
            <select id="crossfeed-select">
              <option value="0">Off (Bypass)</option>
              <option value="1" selected>Default (700 Hz · 4.5 dB)</option>
              <option value="2">Chu Moy (700 Hz · 6.0 dB)</option>
              <option value="3">Jan Meier (650 Hz · 9.5 dB)</option>
            </select>
          </div>

          <div class="field inline-field">
            <span>Hardware Gain Switch (SW1)</span>
            <button type="button" class="btn btn-sm" id="btn-gain-toggle">LOW (0 dB · IEM)</button>
          </div>

          <div class="telemetry-box">
            <div class="tel-row"><span>Transport</span><strong id="tel-mode">Virtual DAC Simulator</strong></div>
            <div class="tel-row"><span>CRC-16 Frames Synced</span><strong id="tel-frames">0</strong></div>
            <div class="tel-row"><span>Amp Topology</span><strong>OPA1656 + 2×BUF634 (±5V)</strong></div>
            <div class="tel-row"><span>Last Frame (Hex)</span><code id="tel-hex">--</code></div>
          </div>
          <p class="status-toast" id="status-toast" role="status">Ready.</p>
        </aside>
      </main>

      <section class="card table-card">
        <div class="card-head">
          <h2>10-Band Parametric EQ Table (Accessible Precision Editor)</h2>
          <span class="muted" id="active-preset-label">Preset: Harman Over-Ear 2018</span>
        </div>
        <div class="table-scroll">
          <table class="band-table">
            <thead>
              <tr>
                <th>Band</th>
                <th>On</th>
                <th>Filter Type</th>
                <th>Frequency (Hz)</th>
                <th>Gain (dB)</th>
                <th>Q Factor</th>
              </tr>
            </thead>
            <tbody id="band-tbody"></tbody>
          </table>
        </div>
      </section>

      <dialog class="autoeq-modal" id="autoeq-modal" aria-labelledby="autoeq-title">
        <div class="modal-inner">
          <div class="modal-head">
            <h3 id="autoeq-title">AutoEQ / EqualizerAPO Parametric Text</h3>
            <button type="button" class="btn btn-ghost btn-sm" id="btn-close-modal">Close</button>
          </div>
          <p class="muted">Paste any AutoEQ ParametricEQ profile below and click Import, or copy/download the current 10-band configuration.</p>
          <textarea id="autoeq-textarea" rows="13" spellcheck="false"></textarea>
          <div class="modal-status" id="autoeq-msg"></div>
          <div class="modal-actions">
            <button type="button" class="btn btn-primary" id="btn-apply-autoeq">Import AutoEQ Text</button>
            <button type="button" class="btn" id="btn-download-autoeq">Download .txt</button>
            <button type="button" class="btn" id="btn-copy-autoeq">Copy to Clipboard</button>
          </div>
        </div>
      </dialog>
    `;
  }

  private bindControls(): void {
    // Preset buttons
    this.root.querySelectorAll<HTMLButtonElement>(".preset-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.dataset.preset;
        const found = HEADPHONE_PRESETS.find((p) => p.id === id);
        if (!found) return;
        const cloned = clonePreset(found);
        this.bands = cloned.bands;
        this.preampDb = cloned.preampDb;
        this.activePresetId = found.id;
        this.syncUi();
        void this.syncHardware(`Loaded preset: ${found.name}`);
      });
    });

    // Preamp slider
    const preampSlider = this.mustEl<HTMLInputElement>("#preamp-slider");
    preampSlider.addEventListener("input", () => {
      this.preampDb = parseFloat(preampSlider.value);
      this.syncUi();
    });

    // Auto Headroom button
    this.mustEl("#btn-auto-preamp").addEventListener("click", () => {
      this.preampDb = computeRecommendedPreampDb(this.bands, this.sampleRateHz);
      this.syncUi();
      void this.syncHardware(`Auto headroom set to ${this.preampDb.toFixed(1)} dB`);
    });

    // Reset flat
    this.mustEl("#btn-reset-flat").addEventListener("click", () => {
      const flat = HEADPHONE_PRESETS.find((p) => p.id === "flat")!;
      const cloned = clonePreset(flat);
      this.bands = cloned.bands;
      this.preampDb = 0;
      this.activePresetId = "flat";
      this.syncUi();
      void this.syncHardware("Reset all 10 bands to 0.0 dB flat reference");
    });

    // Sample rate & crossfeed & gain
    const srSel = this.mustEl<HTMLSelectElement>("#sample-rate-select");
    srSel.addEventListener("change", () => {
      this.sampleRateHz = parseInt(srSel.value, 10);
      this.syncUi();
      this.setToast(`Sample rate switched to ${(this.sampleRateHz / 1000).toFixed(0)} kHz`);
    });

    const cfSel = this.mustEl<HTMLSelectElement>("#crossfeed-select");
    cfSel.addEventListener("change", () => {
      this.crossfeedMode = parseInt(cfSel.value, 10) as CrossfeedModeId;
      void this.syncHardware(`BS2B Crossfeed mode set to ${cfSel.options[cfSel.selectedIndex].text}`);
    });

    this.mustEl("#btn-gain-toggle").addEventListener("click", () => {
      this.gainHigh = !this.gainHigh;
      this.syncUi();
      this.setToast(`Hardware amp gain set to ${this.gainHigh ? "HIGH (+10 dB · 300Ω)" : "LOW (0 dB · IEM)"}`);
    });

    // Legend toggles
    const chkTarget = this.mustEl<HTMLInputElement>("#chk-target");
    chkTarget.addEventListener("change", () => {
      this.showTargetOverlay = chkTarget.checked;
      this.chart.render(this.getChartState());
    });
    const chkPhase = this.mustEl<HTMLInputElement>("#chk-phase");
    chkPhase.addEventListener("change", () => {
      this.showPhase = chkPhase.checked;
      this.chart.render(this.getChartState());
    });

    // Connect WebSerial & Push to Flash
    this.mustEl("#btn-connect").addEventListener("click", async () => {
      const msg = await this.bridge.connectWebSerial();
      this.setToast(msg);
      this.updateTelemetry();
    });

    this.mustEl("#btn-sync-hw").addEventListener("click", () => {
      void this.syncHardware("Synced 10-band PEQ + Crossfeed + Preamp to HiFiDesk DAC");
    });

    // AutoEQ Modal
    const modal = this.mustEl<HTMLDialogElement>("#autoeq-modal");
    const textarea = this.mustEl<HTMLTextAreaElement>("#autoeq-textarea");
    const modalMsg = this.mustEl<HTMLElement>("#autoeq-msg");

    this.mustEl("#btn-autoeq").addEventListener("click", () => {
      const preset = HEADPHONE_PRESETS.find((p) => p.id === this.activePresetId);
      textarea.value = serializeAutoEqText(this.preampDb, this.bands, preset?.name ?? "Custom PEQ");
      modalMsg.textContent = "";
      modal.showModal();
    });

    this.mustEl("#btn-close-modal").addEventListener("click", () => modal.close());

    this.mustEl("#btn-apply-autoeq").addEventListener("click", () => {
      const parsed = parseAutoEqText(textarea.value);
      this.bands = parsed.bands;
      this.preampDb = parsed.preampDb;
      this.activePresetId = "custom";
      this.syncUi();
      const warnText = parsed.warnings.length > 0 ? ` (${parsed.warnings.length} warning)` : "";
      modalMsg.textContent = `Imported AutoEQ profile successfully (Preamp ${this.preampDb.toFixed(1)} dB)${warnText}.`;
      void this.syncHardware(`Imported AutoEQ text profile (Preamp ${this.preampDb.toFixed(1)} dB)`);
    });

    this.mustEl("#btn-download-autoeq").addEventListener("click", () => {
      const text = serializeAutoEqText(this.preampDb, this.bands, "HiFiDesk_DAC_PEQ");
      const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "hifidesk-dac-autoeq.txt";
      a.click();
      URL.revokeObjectURL(url);
      modalMsg.textContent = "Downloaded hifidesk-dac-autoeq.txt";
    });

    this.mustEl("#btn-copy-autoeq").addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(textarea.value);
        modalMsg.textContent = "Copied AutoEQ text to clipboard.";
      } catch {
        textarea.select();
        modalMsg.textContent = "Selected AutoEQ text for manual copy.";
      }
    });
  }

  private async syncHardware(reason: string): Promise<void> {
    const res = await this.bridge.syncFullProfile(this.bands, this.preampDb, this.crossfeedMode);
    this.updateTelemetry();
    this.setToast(`${reason} (${res.framesSent} CRC-16 frames).`);
  }

  private updateTelemetry(): void {
    const stats = this.bridge.getStats();
    this.mustEl("#tel-mode").textContent =
      this.bridge.getMode() === "webserial" ? "USB-C WebSerial (Live)" : "Virtual DAC Simulator";
    this.mustEl("#tel-frames").textContent = String(stats.syncedFrames);
    this.mustEl("#tel-hex").textContent = stats.lastFrameHex || "--";
  }

  private setToast(msg: string): void {
    this.mustEl("#status-toast").textContent = msg;
  }

  private renderBandTable(): void {
    const tbody = this.mustEl<HTMLTableSectionElement>("#band-tbody");
    tbody.innerHTML = "";
    const types: FilterType[] = ["PK", "LSC", "HSC", "LP", "HP"];

    this.bands.forEach((band, idx) => {
      const tr = document.createElement("tr");
      if (idx === this.selectedBandIdx) tr.className = "is-selected-row";
      tr.dataset.bandRow = String(idx);

      tr.innerHTML = `
        <td><strong>B${band.id}</strong></td>
        <td><input type="checkbox" class="inp-en" ${band.enabled ? "checked" : ""} aria-label="Enable band ${band.id}" /></td>
        <td>
          <select class="inp-type" aria-label="Band ${band.id} filter type">
            ${types.map((t) => `<option value="${t}" ${t === band.type ? "selected" : ""}>${t}</option>`).join("")}
          </select>
        </td>
        <td><input type="number" class="inp-freq" min="20" max="20000" step="1" value="${Math.round(band.freqHz)}" aria-label="Band ${band.id} frequency Hz" /></td>
        <td><input type="number" class="inp-gain" min="-15" max="15" step="0.1" value="${band.gainDb.toFixed(1)}" aria-label="Band ${band.id} gain dB" /></td>
        <td><input type="number" class="inp-q" min="0.2" max="12" step="0.05" value="${band.q.toFixed(2)}" aria-label="Band ${band.id} Q factor" /></td>
      `;

      tr.addEventListener("click", () => {
        if (this.selectedBandIdx !== idx) {
          this.selectedBandIdx = idx;
          this.chart.render(this.getChartState());
          this.root.querySelectorAll("#band-tbody tr").forEach((r, i) => {
            r.classList.toggle("is-selected-row", i === idx);
          });
        }
      });

      const en = tr.querySelector<HTMLInputElement>(".inp-en")!;
      en.addEventListener("change", () => {
        this.bands[idx].enabled = en.checked;
        this.activePresetId = "custom";
        this.chart.render(this.getChartState());
      });

      const sel = tr.querySelector<HTMLSelectElement>(".inp-type")!;
      sel.addEventListener("change", () => {
        this.bands[idx].type = sel.value as FilterType;
        this.activePresetId = "custom";
        this.chart.render(this.getChartState());
      });

      const freq = tr.querySelector<HTMLInputElement>(".inp-freq")!;
      freq.addEventListener("change", () => {
        this.bands[idx].freqHz = clamp(parseFloat(freq.value) || 1000, 20, 20000);
        this.activePresetId = "custom";
        this.chart.render(this.getChartState());
      });

      const gain = tr.querySelector<HTMLInputElement>(".inp-gain")!;
      gain.addEventListener("change", () => {
        this.bands[idx].gainDb = clamp(parseFloat(gain.value) || 0, -15, 15);
        this.activePresetId = "custom";
        this.chart.render(this.getChartState());
      });

      const q = tr.querySelector<HTMLInputElement>(".inp-q")!;
      q.addEventListener("change", () => {
        this.bands[idx].q = clamp(parseFloat(q.value) || 1.0, 0.2, 12.0);
        this.activePresetId = "custom";
        this.chart.render(this.getChartState());
      });

      tbody.appendChild(tr);
    });
  }

  private syncUi(): void {
    this.chart.render(this.getChartState());
    this.renderBandTable();

    this.mustEl<HTMLInputElement>("#preamp-slider").value = this.preampDb.toFixed(1);
    this.mustEl("#preamp-readout").textContent = `${this.preampDb >= 0 ? "+" : ""}${this.preampDb.toFixed(1)} dB`;

    const ledInfo = SAMPLE_RATE_LEDS[this.sampleRateHz] ?? SAMPLE_RATE_LEDS[192000];
    this.mustEl("#sr-led-text").textContent = ledInfo.label;
    this.mustEl("#sr-led-dot").className = `led-dot ${ledInfo.colorClass}`;

    const gainBtn = this.mustEl("#btn-gain-toggle");
    gainBtn.textContent = this.gainHigh ? "HIGH (+10 dB · 300Ω)" : "LOW (0 dB · IEM)";
    gainBtn.classList.toggle("btn-accent", this.gainHigh);

    this.root.querySelectorAll<HTMLButtonElement>(".preset-btn").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.preset === this.activePresetId);
    });

    const preset = HEADPHONE_PRESETS.find((p) => p.id === this.activePresetId);
    this.mustEl("#active-preset-label").textContent = preset
      ? `Preset: ${preset.name} (${preset.nameZh})`
      : "Preset: Custom User Curve";
  }
}
