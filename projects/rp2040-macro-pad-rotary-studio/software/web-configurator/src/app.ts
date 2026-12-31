/**
 * MacroDeck Studio — Interactive WebHID & Virtual Simulator SPA Controller
 */

import {
  Action,
  ActionType,
  CONSUMER_USAGES,
  HID_KEYCODES,
  LAYER_META,
  MACRO_MAX_LEN,
  MacroDeckProfile,
  ModMask,
  NUM_KEYS,
  NUM_MACROS,
  RgbColor,
  RgbMode,
  formatActionShort,
  validateProfileJson,
} from "./protocol.js";
import { MacroDeckClient, PacketLogEntry } from "./webhid.js";

type Selection = { kind: "key"; index: number } | { kind: "encoder"; index: number; sub: "cw" | "ccw" | "press" };
type InspectorTab = "binding" | "rgb" | "macros" | "packets";

const RGB_MODE_NAMES: Array<{ id: number; name: string }> = [
  { id: RgbMode.LAYER_ACCENT, name: "Layer Accent" },
  { id: RgbMode.STATIC, name: "Static Per-Key" },
  { id: RgbMode.BREATHING, name: "Breathing Pulse" },
  { id: RgbMode.REACTIVE, name: "Reactive Flash" },
  { id: RgbMode.RAINBOW, name: "Rainbow Wave" },
  { id: RgbMode.OFF, name: "Off" },
];

function hsvToRgb(h: number, s: number, v: number): RgbColor {
  const hf = (h / 255) * 6;
  const sf = s / 255;
  const vf = v / 255;
  const i = Math.floor(hf) % 6;
  const f = hf - Math.floor(hf);
  const p = vf * (1 - sf);
  const q = vf * (1 - f * sf);
  const t = vf * (1 - (1 - f) * sf);
  const table: [number, number, number][] = [
    [vf, t, p], [q, vf, p], [p, vf, t], [p, q, vf], [t, p, vf], [vf, p, q],
  ];
  const [r, g, b] = table[i];
  return { r: Math.round(r * 255), g: Math.round(g * 255), b: Math.round(b * 255) };
}

function rgbToHex(c: RgbColor): string {
  return `#${[c.r, c.g, c.b].map((x) => x.toString(16).padStart(2, "0")).join("")}`;
}

function hexToRgb(hex: string): RgbColor {
  const clean = hex.replace("#", "");
  return {
    r: parseInt(clean.slice(0, 2), 16) || 0,
    g: parseInt(clean.slice(2, 4), 16) || 0,
    b: parseInt(clean.slice(4, 6), 16) || 0,
  };
}

class MacroDeckApp {
  private client: MacroDeckClient;
  private profile!: MacroDeckProfile;
  private selection: Selection = { kind: "key", index: 0 };
  private activeTab: InspectorTab = "binding";
  private deckInteractMode: "remap" | "test" = "remap";
  private encAngles: [number, number] = [25, -30];
  private heat: number[] = Array(NUM_KEYS).fill(0);
  private lastOledEvent = "READY · SIMULATOR";
  private hidEvents: Array<{ ts: string; source: string; detail: string }> = [];
  private packetLogs: PacketLogEntry[] = [];
  private toastTimer = 0;

  constructor() {
    this.client = new MacroDeckClient((entry) => {
      this.packetLogs.unshift(entry);
      if (this.packetLogs.length > 40) this.packetLogs.pop();
      if (this.activeTab === "packets") this.renderPacketLog();
    });
  }

  public async init(): Promise<void> {
    this.bindStaticControls();
    this.profile = await this.client.readFullProfile();
    this.renderAll();
    this.startRenderLoop();
    this.showToast("Virtual Simulator ready — click any key or knob to remap or test.");
  }

  private el<T extends HTMLElement>(id: string): T {
    return document.getElementById(id) as T;
  }

  private showToast(msg: string, isError = false): void {
    const toast = this.el<HTMLDivElement>("toast");
    toast.textContent = msg;
    toast.className = `toast visible ${isError ? "error" : ""}`;
    window.clearTimeout(this.toastTimer);
    this.toastTimer = window.setTimeout(() => {
      toast.className = "toast";
    }, 3200);
  }

  private bindStaticControls(): void {
    this.el("btn-connect-hid").addEventListener("click", async () => {
      try {
        const name = await this.client.connectHardware();
        this.profile = await this.client.readFullProfile();
        this.renderAll();
        this.showToast(`Connected via WebHID: ${name}`);
      } catch (err) {
        this.showToast((err as Error).message, true);
      }
    });

    this.el("btn-sim-mode").addEventListener("click", async () => {
      await this.client.switchToSimulator();
      this.profile = await this.client.readFullProfile();
      this.renderAll();
      this.showToast("Switched to Built-In Virtual Simulator Mode.");
    });

    this.el("btn-save-flash").addEventListener("click", async () => {
      const crc = await this.client.saveFlash();
      this.lastOledEvent = `SAVED #${crc}`;
      this.renderOled();
      this.showToast(`Saved config to RP2040 Flash (CRC32: 0x${crc})`);
    });

    this.el("btn-factory-reset").addEventListener("click", async () => {
      await this.client.factoryReset();
      this.profile = await this.client.readFullProfile();
      this.lastOledEvent = "FACTORY RESET";
      this.renderAll();
      this.showToast("Restored 4-layer factory studio defaults.");
    });

    this.el("btn-export-json").addEventListener("click", () => {
      const blob = new Blob([JSON.stringify(this.profile, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `macrodeck-profile-L${this.profile.activeLayer}.json`;
      a.click();
      URL.revokeObjectURL(url);
      this.showToast("Exported JSON keymap profile.");
    });

    const fileInput = this.el<HTMLInputElement>("file-import-json");
    this.el("btn-import-json").addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", async () => {
      const file = fileInput.files?.[0];
      if (!file) return;
      try {
        const parsed = validateProfileJson(JSON.parse(await file.text()));
        await this.client.uploadFullProfile(parsed);
        this.profile = await this.client.readFullProfile();
        this.lastOledEvent = "PROFILE LOADED";
        this.renderAll();
        this.showToast(`Imported profile: ${parsed.name || file.name}`);
      } catch (err) {
        this.showToast(`Import failed: ${(err as Error).message}`, true);
      }
      fileInput.value = "";
    });

    // Deck interaction mode toggle
    this.el("mode-remap").addEventListener("click", () => {
      this.deckInteractMode = "remap";
      this.renderModeToggle();
    });
    this.el("mode-test").addEventListener("click", () => {
      this.deckInteractMode = "test";
      this.renderModeToggle();
      this.showToast("Live Test Mode: press keys or turn knobs to fire HID events!");
    });

    // Inspector tabs
    document.querySelectorAll<HTMLButtonElement>("[data-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this.activeTab = btn.dataset.tab as InspectorTab;
        this.renderInspectorTabs();
      });
    });

    // Encoder interactions (ENC1 & ENC2)
    for (const encIdx of [0, 1] as const) {
      const dial = this.el(`enc-dial-${encIdx}`);
      dial.addEventListener("click", () => {
        this.selection = { kind: "encoder", index: encIdx, sub: "press" };
        this.activeTab = "binding";
        if (this.deckInteractMode === "test") this.triggerEncoder(encIdx, "press");
        this.renderAll();
      });
      dial.addEventListener("wheel", (e) => {
        e.preventDefault();
        this.triggerEncoder(encIdx, e.deltaY < 0 ? "cw" : "ccw");
      });
      this.el(`enc-${encIdx}-ccw`).addEventListener("click", () => {
        this.selection = { kind: "encoder", index: encIdx, sub: "ccw" };
        this.triggerEncoder(encIdx, "ccw");
        this.renderAll();
      });
      this.el(`enc-${encIdx}-press`).addEventListener("click", () => {
        this.selection = { kind: "encoder", index: encIdx, sub: "press" };
        this.triggerEncoder(encIdx, "press");
        this.renderAll();
      });
      this.el(`enc-${encIdx}-cw`).addEventListener("click", () => {
        this.selection = { kind: "encoder", index: encIdx, sub: "cw" };
        this.triggerEncoder(encIdx, "cw");
        this.renderAll();
      });
    }
  }

  private async triggerAction(source: string, action: Action): Promise<void> {
    const ts = new Date().toTimeString().slice(0, 8);
    let detail = formatActionShort(action, this.profile.macros);
    if (action.type === ActionType.LAYER_CYCLE) {
      const next = (this.profile.activeLayer + 1) % LAYER_META.length;
      await this.client.setLayer(next);
      this.profile.activeLayer = next;
      detail = `Switch -> ${LAYER_META[next].oled}`;
    } else if (action.type === ActionType.LAYER_SET && action.code < LAYER_META.length) {
      await this.client.setLayer(action.code);
      this.profile.activeLayer = action.code;
      detail = `Switch -> ${LAYER_META[action.code].oled}`;
    } else if (action.type === ActionType.MACRO) {
      const txt = this.profile.macros[action.code] || "";
      detail = `MACRO[${action.code}]: "${txt.replace(/\n/g, "\\n")}"`;
    }
    this.lastOledEvent = detail.slice(0, 20).toUpperCase();
    this.hidEvents.unshift({ ts, source, detail });
    if (this.hidEvents.length > 12) this.hidEvents.pop();
    this.renderAll();
  }

  private triggerKey(keyIdx: number): void {
    this.heat[keyIdx] = 255;
    const act = this.profile.keys[this.profile.activeLayer][keyIdx];
    void this.triggerAction(`KEY K${String(keyIdx + 1).padStart(2, "0")}`, act);
  }

  private triggerEncoder(encIdx: number, sub: "cw" | "ccw" | "press"): void {
    if (sub === "cw") this.encAngles[encIdx] += 24;
    if (sub === "ccw") this.encAngles[encIdx] -= 24;
    const map = this.profile.encoders[this.profile.activeLayer][encIdx];
    const act = map[sub];
    void this.triggerAction(`ENC${encIdx + 1} ${sub.toUpperCase()}`, act);
  }

  private renderAll(): void {
    this.renderHeaderStatus();
    this.renderModeToggle();
    this.renderLayerTabs();
    this.renderDeck();
    this.renderOled();
    this.renderInspectorTabs();
    this.renderHidMonitor();
  }

  private renderHeaderStatus(): void {
    const pill = this.el("conn-pill");
    const isSim = this.client.mode === "simulator";
    pill.textContent = isSim ? "SIMULATOR · RP2040 v1.0.0" : `WEBHID · ${this.client.deviceName}`;
    pill.className = `status-pill ${isSim ? "sim" : "live"}`;
  }

  private renderModeToggle(): void {
    this.el("mode-remap").classList.toggle("active", this.deckInteractMode === "remap");
    this.el("mode-test").classList.toggle("active", this.deckInteractMode === "test");
  }

  private renderLayerTabs(): void {
    const host = this.el("layer-tabs");
    host.innerHTML = "";
    for (const meta of LAYER_META) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `layer-tab ${this.profile.activeLayer === meta.id ? "active" : ""}`;
      btn.dataset.layer = String(meta.id);
      btn.style.setProperty("--layer-accent", meta.accent);
      btn.innerHTML = `<span class="layer-dot"></span><span class="layer-code">${meta.short}</span><span class="layer-title">${meta.name}</span>`;
      btn.addEventListener("click", async () => {
        await this.client.setLayer(meta.id);
        this.profile.activeLayer = meta.id;
        this.lastOledEvent = meta.oled;
        this.renderAll();
      });
      host.appendChild(btn);
    }
  }

  private renderDeck(): void {
    const layer = this.profile.activeLayer;
    // Update encoder labels & dial angles
    for (const encIdx of [0, 1] as const) {
      const map = this.profile.encoders[layer][encIdx];
      const dial = this.el(`enc-dial-${encIdx}`);
      dial.style.transform = `rotate(${this.encAngles[encIdx]}deg)`;
      const wrap = this.el(`enc-wrap-${encIdx}`);
      wrap.classList.toggle("selected", this.selection.kind === "encoder" && this.selection.index === encIdx);
      this.el(`enc-meta-${encIdx}`).textContent =
        `↺ ${formatActionShort(map.ccw, this.profile.macros)} · ● ${formatActionShort(map.press, this.profile.macros)} · ↻ ${formatActionShort(map.cw, this.profile.macros)}`;
    }

    // Render 3x4 MX Hot-Swap Key Grid
    const grid = this.el("key-grid");
    grid.innerHTML = "";
    for (let i = 0; i < NUM_KEYS; i++) {
      const action = this.profile.keys[layer][i];
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "keycap";
      btn.id = `deck-key-${i}`;
      btn.dataset.key = String(i);
      if (this.selection.kind === "key" && this.selection.index === i) {
        btn.classList.add("selected");
      }
      const badge = formatActionShort(action, this.profile.macros);
      const typeTag =
        action.type === ActionType.MACRO ? "AI MACRO"
        : action.type === ActionType.CONSUMER ? "MEDIA"
        : action.type === ActionType.LAYER_CYCLE || action.type === ActionType.LAYER_SET ? "LAYER"
        : "HID";
      btn.innerHTML = `
        <span class="key-top">
          <span class="key-id">K${String(i + 1).padStart(2, "0")}</span>
          <span class="key-kind">${typeTag}</span>
        </span>
        <span class="key-legend">${this.escapeHtml(badge)}</span>
      `;
      btn.addEventListener("click", () => {
        this.selection = { kind: "key", index: i };
        if (this.deckInteractMode === "test") {
          this.triggerKey(i);
        } else {
          this.heat[i] = 160;
          this.activeTab = "binding";
          this.renderAll();
        }
      });
      grid.appendChild(btn);
    }
  }

  private renderOled(): void {
    const canvas = this.el<HTMLCanvasElement>("oled-canvas");
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const layer = this.profile.activeLayer;
    const meta = LAYER_META[layer];

    ctx.fillStyle = "#040A10";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    // Subtle pixel scanline grid
    ctx.fillStyle = "rgba(0, 212, 255, 0.05)";
    for (let y = 0; y < canvas.height; y += 2) ctx.fillRect(0, y, canvas.width, 1);

    // Header line: Layer Name + 4 Layer indicators
    ctx.fillStyle = "#38EEFF";
    ctx.font = "bold 13px ui-monospace, SFMono-Regular, Menlo, monospace";
    ctx.fillText(meta.oled, 8, 16);

    for (let i = 0; i < LAYER_META.length; i++) {
      const bx = 194 + i * 14;
      if (i === layer) {
        ctx.fillStyle = "#38EEFF";
        ctx.fillRect(bx, 6, 10, 10);
      } else {
        ctx.strokeStyle = "#1E6F80";
        ctx.lineWidth = 1.5;
        ctx.strokeRect(bx + 0.5, 6.5, 9, 9);
      }
    }

    ctx.fillStyle = "#144956";
    ctx.fillRect(6, 22, 244, 1);

    // Center telemetry: last action / macro
    ctx.fillStyle = "#B8F6FF";
    ctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";
    ctx.fillText(`> ${this.lastOledEvent.slice(0, 26)}`, 8, 40);

    // Bottom bar: RGB brightness bar & mode
    ctx.fillStyle = "#5BC7D9";
    ctx.font = "10px ui-monospace, SFMono-Regular, Menlo, monospace";
    const modeLabel = RGB_MODE_NAMES.find((m) => m.id === this.profile.rgb.mode)?.name.toUpperCase().slice(0, 10) ?? "RGB";
    ctx.fillText(`RGB:${modeLabel}`, 8, 57);

    const barW = Math.round((this.profile.rgb.brightness / 255) * 96);
    ctx.strokeStyle = "#1E6F80";
    ctx.strokeRect(150.5, 49.5, 97, 8);
    ctx.fillStyle = "#38EEFF";
    ctx.fillRect(151, 50, barW, 7);
  }

  private renderInspectorTabs(): void {
    document.querySelectorAll<HTMLButtonElement>("[data-tab]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === this.activeTab);
    });
    this.el("panel-binding").hidden = this.activeTab !== "binding";
    this.el("panel-rgb").hidden = this.activeTab !== "rgb";
    this.el("panel-macros").hidden = this.activeTab !== "macros";
    this.el("panel-packets").hidden = this.activeTab !== "packets";

    if (this.activeTab === "binding") this.renderBindingPanel();
    if (this.activeTab === "rgb") this.renderRgbPanel();
    if (this.activeTab === "macros") this.renderMacroPanel();
    if (this.activeTab === "packets") this.renderPacketLog();
  }

  private getSelectedAction(): Action {
    const l = this.profile.activeLayer;
    if (this.selection.kind === "key") {
      return this.profile.keys[l][this.selection.index];
    }
    return this.profile.encoders[l][this.selection.index][this.selection.sub];
  }

  private renderBindingPanel(): void {
    const panel = this.el("panel-binding");
    const act = this.getSelectedAction();
    const targetTitle =
      this.selection.kind === "key"
        ? `Key K${String(this.selection.index + 1).padStart(2, "0")} · ${LAYER_META[this.profile.activeLayer].name}`
        : `Encoder ENC${this.selection.index + 1} (${this.selection.sub.toUpperCase()}) · ${LAYER_META[this.profile.activeLayer].name}`;

    const encSubTabs =
      this.selection.kind === "encoder"
        ? `<div class="sub-pills">
            ${(["ccw", "press", "cw"] as const)
              .map(
                (s) =>
                  `<button type="button" class="sub-pill ${this.selection.kind === "encoder" && this.selection.sub === s ? "active" : ""}" data-enc-sub="${s}">${s === "ccw" ? "↺ Rotate CCW" : s === "cw" ? "↻ Rotate CW" : "● Push Switch"}</button>`,
              )
              .join("")}
          </div>`
        : "";

    const consumerUsage = act.code | (act.extra << 8);

    panel.innerHTML = `
      <div class="inspector-head">
        <h3>${targetTitle}</h3>
        <button type="button" id="btn-test-selected" class="btn-ghost btn-sm">▶ Simulate Press</button>
      </div>
      ${encSubTabs}
      <label class="field">
        <span>Action Type</span>
        <select id="sel-act-type">
          <option value="${ActionType.KEYCODE}" ${act.type === ActionType.KEYCODE ? "selected" : ""}>Keyboard Chord (HID)</option>
          <option value="${ActionType.CONSUMER}" ${act.type === ActionType.CONSUMER ? "selected" : ""}>Media / System Control</option>
          <option value="${ActionType.MACRO}" ${act.type === ActionType.MACRO ? "selected" : ""}>AI Prompt / Text Macro</option>
          <option value="${ActionType.LAYER_CYCLE}" ${act.type === ActionType.LAYER_CYCLE ? "selected" : ""}>Cycle Active Layer (L0→L3)</option>
          <option value="${ActionType.LAYER_SET}" ${act.type === ActionType.LAYER_SET ? "selected" : ""}>Jump to Specific Layer</option>
          <option value="${ActionType.NONE}" ${act.type === ActionType.NONE ? "selected" : ""}>Disabled (No-Op)</option>
        </select>
      </label>

      <div id="grp-keycode" ${act.type !== ActionType.KEYCODE ? "hidden" : ""}>
        <div class="field">
          <span>Modifiers</span>
          <div class="mod-row">
            <label class="mod-chip"><input type="checkbox" id="mod-ctrl" ${act.mods & ModMask.LCTRL ? "checked" : ""}/> Ctrl</label>
            <label class="mod-chip"><input type="checkbox" id="mod-shift" ${act.mods & ModMask.LSHIFT ? "checked" : ""}/> Shift</label>
            <label class="mod-chip"><input type="checkbox" id="mod-alt" ${act.mods & ModMask.LALT ? "checked" : ""}/> Alt</label>
            <label class="mod-chip"><input type="checkbox" id="mod-gui" ${act.mods & ModMask.LGUI ? "checked" : ""}/> Win/Cmd</label>
          </div>
        </div>
        <label class="field">
          <span>Primary Key</span>
          <select id="sel-hid-key">
            ${HID_KEYCODES.map((k) => `<option value="${k.code}" ${act.code === k.code ? "selected" : ""}>${k.label} (0x${k.code.toString(16).toUpperCase()})</option>`).join("")}
          </select>
        </label>
      </div>

      <div id="grp-consumer" ${act.type !== ActionType.CONSUMER ? "hidden" : ""}>
        <label class="field">
          <span>Consumer Media Function</span>
          <select id="sel-consumer">
            ${CONSUMER_USAGES.map((c) => `<option value="${c.usage}" ${consumerUsage === c.usage ? "selected" : ""}>${c.label}</option>`).join("")}
          </select>
        </label>
      </div>

      <div id="grp-macro" ${act.type !== ActionType.MACRO ? "hidden" : ""}>
        <label class="field">
          <span>Macro Slot (0–15)</span>
          <select id="sel-macro-slot">
            ${this.profile.macros.map((m, idx) => `<option value="${idx}" ${act.code === idx ? "selected" : ""}>M${idx}: ${this.escapeHtml((m || "(empty)").slice(0, 36))}</option>`).join("")}
          </select>
        </label>
      </div>

      <div id="grp-layer" ${act.type !== ActionType.LAYER_SET ? "hidden" : ""}>
        <label class="field">
          <span>Target Layer</span>
          <select id="sel-target-layer">
            ${LAYER_META.map((m) => `<option value="${m.id}" ${act.code === m.id ? "selected" : ""}>${m.short} · ${m.name}</option>`).join("")}
          </select>
        </label>
      </div>

      <div class="action-row">
        <button type="button" id="btn-apply-binding" class="btn-primary">Apply Binding over WebHID</button>
      </div>
    `;

    panel.querySelectorAll<HTMLButtonElement>("[data-enc-sub]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (this.selection.kind === "encoder") {
          this.selection.sub = btn.dataset.encSub as "cw" | "ccw" | "press";
          this.renderBindingPanel();
        }
      });
    });

    const typeSel = this.el<HTMLSelectElement>("sel-act-type");
    typeSel.addEventListener("change", () => {
      const t = Number(typeSel.value);
      this.el("grp-keycode").hidden = t !== ActionType.KEYCODE;
      this.el("grp-consumer").hidden = t !== ActionType.CONSUMER;
      this.el("grp-macro").hidden = t !== ActionType.MACRO;
      this.el("grp-layer").hidden = t !== ActionType.LAYER_SET;
    });

    this.el("btn-test-selected").addEventListener("click", () => {
      if (this.selection.kind === "key") {
        this.triggerKey(this.selection.index);
      } else {
        this.triggerEncoder(this.selection.index, this.selection.sub);
      }
    });

    this.el("btn-apply-binding").addEventListener("click", async () => {
      const t = Number(typeSel.value);
      let nextAct: Action = { type: t, mods: 0, code: 0, extra: 0 };
      if (t === ActionType.KEYCODE) {
        let mods = 0;
        if (this.el<HTMLInputElement>("mod-ctrl").checked) mods |= ModMask.LCTRL;
        if (this.el<HTMLInputElement>("mod-shift").checked) mods |= ModMask.LSHIFT;
        if (this.el<HTMLInputElement>("mod-alt").checked) mods |= ModMask.LALT;
        if (this.el<HTMLInputElement>("mod-gui").checked) mods |= ModMask.LGUI;
        nextAct = { type: t, mods, code: Number(this.el<HTMLSelectElement>("sel-hid-key").value), extra: 0 };
      } else if (t === ActionType.CONSUMER) {
        const usage = Number(this.el<HTMLSelectElement>("sel-consumer").value);
        nextAct = { type: t, mods: 0, code: usage & 0xff, extra: (usage >> 8) & 0xff };
      } else if (t === ActionType.MACRO) {
        nextAct = { type: t, mods: 0, code: Number(this.el<HTMLSelectElement>("sel-macro-slot").value), extra: 0 };
      } else if (t === ActionType.LAYER_SET) {
        nextAct = { type: t, mods: 0, code: Number(this.el<HTMLSelectElement>("sel-target-layer").value), extra: 0 };
      }

      const l = this.profile.activeLayer;
      if (this.selection.kind === "key") {
        await this.client.setKeymap(l, this.selection.index, nextAct);
        this.profile.keys[l][this.selection.index] = nextAct;
        this.heat[this.selection.index] = 255;
      } else {
        const map = structuredClone(this.profile.encoders[l][this.selection.index]);
        map[this.selection.sub] = nextAct;
        await this.client.setEncoder(l, this.selection.index, map);
        this.profile.encoders[l][this.selection.index] = map;
      }
      this.lastOledEvent = `SET ${formatActionShort(nextAct, this.profile.macros)}`;
      this.renderAll();
      this.showToast(`Updated ${targetTitle} -> ${formatActionShort(nextAct, this.profile.macros)}`);
    });
  }

  private renderRgbPanel(): void {
    const panel = this.el("panel-rgb");
    const rgb = this.profile.rgb;
    const keyIdx = this.selection.kind === "key" ? this.selection.index : 0;
    const keyHex = rgbToHex(rgb.perKey[keyIdx]);

    panel.innerHTML = `
      <div class="inspector-head"><h3>Per-Key SK6812MINI-E RGB Studio</h3></div>
      <label class="field">
        <span>Lighting Effect</span>
        <select id="sel-rgb-mode">
          ${RGB_MODE_NAMES.map((m) => `<option value="${m.id}" ${rgb.mode === m.id ? "selected" : ""}>${m.name}</option>`).join("")}
        </select>
      </label>
      <label class="field">
        <span>Brightness <b id="val-br">${Math.round((rgb.brightness / 255) * 100)}%</b></span>
        <input type="range" id="rng-br" min="0" max="255" value="${rgb.brightness}" />
      </label>
      <label class="field">
        <span>Animation Speed <b id="val-spd">${rgb.speed}</b></span>
        <input type="range" id="rng-spd" min="8" max="240" value="${rgb.speed}" />
      </label>
      <label class="field">
        <span>Global Hue <b id="val-hue">${rgb.hue}</b></span>
        <input type="range" id="rng-hue" min="0" max="255" value="${rgb.hue}" />
      </label>
      <label class="field">
        <span>Key K${String(keyIdx + 1).padStart(2, "0")} Static Color</span>
        <div class="color-row">
          <input type="color" id="inp-key-color" value="${keyHex}" />
          <button type="button" id="btn-apply-all-keys" class="btn-ghost btn-sm">Fill All 12 Keys</button>
        </div>
      </label>
    `;

    const syncRgb = async () => {
      await this.client.setRgb(this.profile.rgb);
      this.renderOled();
    };

    this.el<HTMLSelectElement>("sel-rgb-mode").addEventListener("change", (e) => {
      this.profile.rgb.mode = Number((e.target as HTMLSelectElement).value);
      void syncRgb();
    });
    this.el<HTMLInputElement>("rng-br").addEventListener("input", (e) => {
      this.profile.rgb.brightness = Number((e.target as HTMLInputElement).value);
      this.el("val-br").textContent = `${Math.round((this.profile.rgb.brightness / 255) * 100)}%`;
      void syncRgb();
    });
    this.el<HTMLInputElement>("rng-spd").addEventListener("input", (e) => {
      this.profile.rgb.speed = Number((e.target as HTMLInputElement).value);
      this.el("val-spd").textContent = String(this.profile.rgb.speed);
      void syncRgb();
    });
    this.el<HTMLInputElement>("rng-hue").addEventListener("input", (e) => {
      this.profile.rgb.hue = Number((e.target as HTMLInputElement).value);
      this.el("val-hue").textContent = String(this.profile.rgb.hue);
      void syncRgb();
    });
    this.el<HTMLInputElement>("inp-key-color").addEventListener("input", (e) => {
      const c = hexToRgb((e.target as HTMLInputElement).value);
      this.profile.rgb.perKey[keyIdx] = c;
      this.profile.rgb.mode = RgbMode.STATIC;
      this.el<HTMLSelectElement>("sel-rgb-mode").value = String(RgbMode.STATIC);
      void syncRgb();
    });
    this.el("btn-apply-all-keys").addEventListener("click", () => {
      const c = hexToRgb(this.el<HTMLInputElement>("inp-key-color").value);
      this.profile.rgb.perKey = Array.from({ length: NUM_KEYS }, () => ({ ...c }));
      this.profile.rgb.mode = RgbMode.STATIC;
      this.el<HTMLSelectElement>("sel-rgb-mode").value = String(RgbMode.STATIC);
      void syncRgb();
      this.showToast("Applied static color to all 12 keys.");
    });
  }

  private renderMacroPanel(): void {
    const panel = this.el("panel-macros");
    panel.innerHTML = `
      <div class="inspector-head"><h3>AI Prompt & Text Macros (16 Slots, ≤${MACRO_MAX_LEN}B)</h3></div>
      <div class="macro-list">
        ${Array.from({ length: NUM_MACROS }, (_, i) => `
          <div class="macro-row">
            <span class="macro-idx">M${String(i).padStart(2, "0")}</span>
            <input type="text" maxlength="${MACRO_MAX_LEN}" data-macro-input="${i}" value="${this.escapeHtml(this.profile.macros[i] ?? "")}" placeholder="Empty prompt / command..." />
            <button type="button" class="btn-ghost btn-sm" data-macro-save="${i}">Save</button>
          </div>
        `).join("")}
      </div>
    `;
    panel.querySelectorAll<HTMLButtonElement>("[data-macro-save]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const slot = Number(btn.dataset.macroSave);
        const inp = panel.querySelector<HTMLInputElement>(`[data-macro-input="${slot}"]`)!;
        await this.client.setMacro(slot, inp.value);
        this.profile.macros[slot] = inp.value;
        this.renderDeck();
        this.showToast(`Saved Macro M${slot} (${inp.value.length} chars) over WebHID.`);
      });
    });
  }

  private renderPacketLog(): void {
    const panel = this.el("panel-packets");
    panel.innerHTML = `
      <div class="inspector-head"><h3>64-Byte WebHID Frame Log (CRC-16/CCITT)</h3></div>
      <div class="packet-log">
        ${this.packetLogs
          .slice(0, 18)
          .map(
            (e) => `<div class="pkt-line ${e.dir.toLowerCase()}">
              <span class="pkt-dir">${e.dir}</span>
              <span class="pkt-cmd">${e.cmdName}</span>
              <span class="pkt-hex">${e.hex} …</span>
              <span class="pkt-crc">${e.crcHex}</span>
            </div>`,
          )
          .join("")}
      </div>
    `;
  }

  private renderHidMonitor(): void {
    const host = this.el("hid-event-list");
    if (!this.hidEvents.length) {
      host.innerHTML = `<div class="muted-empty">No simulated HID events yet. Switch to <b>Live Test</b> or click encoder buttons (↺ / ● / ↻) to fire events.</div>`;
      return;
    }
    host.innerHTML = this.hidEvents
      .map(
        (e) => `<div class="evt-row"><span class="evt-ts">${e.ts}</span><span class="evt-src">${this.escapeHtml(e.source)}</span><span class="evt-detail">${this.escapeHtml(e.detail)}</span></div>`,
      )
      .join("");
  }

  private startRenderLoop(): void {
    const tick = (nowMs: number) => {
      if (this.profile) {
        const rgb = this.profile.rgb;
        const br = rgb.brightness / 255;
        const accent = LAYER_META[this.profile.activeLayer].rgb;
        const phase = (nowMs * Math.max(1, rgb.speed)) / 1000;

        for (let i = 0; i < NUM_KEYS; i++) {
          let c: RgbColor = { r: 0, g: 0, b: 0 };
          if (rgb.mode === RgbMode.STATIC) {
            const k = rgb.perKey[i];
            c = { r: Math.round(k.r * br), g: Math.round(k.g * br), b: Math.round(k.b * br) };
          } else if (rgb.mode === RgbMode.LAYER_ACCENT) {
            c = { r: Math.round(accent.r * br), g: Math.round(accent.g * br), b: Math.round(accent.b * br) };
          } else if (rgb.mode === RgbMode.BREATHING) {
            const tri = phase % 256;
            const wave = tri < 128 ? tri * 2 : (255 - tri) * 2;
            const eff = Math.round(35 + (wave / 255) * Math.max(0, rgb.brightness - 35));
            c = hsvToRgb(rgb.hue, rgb.sat, eff);
          } else if (rgb.mode === RgbMode.REACTIVE) {
            const h = this.heat[i] / 255;
            c = {
              r: Math.min(255, Math.round(accent.r * br * 0.25 + 255 * h * br)),
              g: Math.min(255, Math.round(accent.g * br * 0.25 + 255 * h * br)),
              b: Math.min(255, Math.round(accent.b * br * 0.25 + 255 * h * br)),
            };
          } else if (rgb.mode === RgbMode.RAINBOW) {
            c = hsvToRgb((phase + i * 21) % 256, rgb.sat, rgb.brightness);
          }

          if (this.heat[i] > 0) this.heat[i] = Math.max(0, this.heat[i] - 9);
          const btn = document.getElementById(`deck-key-${i}`);
          if (btn) {
            btn.style.setProperty("--key-glow", `rgb(${c.r}, ${c.g}, ${c.b})`);
            btn.style.setProperty("--key-glow-alpha", `rgba(${c.r}, ${c.g}, ${c.b}, 0.34)`);
          }
        }
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  private escapeHtml(s: string): string {
    return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
}

window.addEventListener("DOMContentLoaded", () => {
  const app = new MacroDeckApp();
  void app.init();
});
