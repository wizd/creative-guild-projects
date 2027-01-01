(() => {
  const state = {
    mode: "demo",
    status: null,
    serialPort: null,
    serialWriter: null,
    serialReader: null,
  };

  const els = {
    modePill: document.getElementById("mode-pill"),
    btnWebSerial: document.getElementById("btn-webserial"),
    btnToggleTop: document.getElementById("btn-toggle-top"),
    btnBigSwitch: document.getElementById("btn-big-switch"),
    btnSelectA: document.getElementById("btn-select-a"),
    btnSelectB: document.getElementById("btn-select-b"),
    cardA: document.getElementById("card-host-a"),
    cardB: document.getElementById("card-host-b"),
    badgeA: document.getElementById("badge-a"),
    badgeB: document.getElementById("badge-b"),
    ledA: document.getElementById("led-a"),
    ledB: document.getElementById("led-b"),
    bezelLedA: document.getElementById("bezel-led-a"),
    bezelLedB: document.getElementById("bezel-led-b"),
    bezelLedFault: document.getElementById("bezel-led-fault"),
    inputAliasA: document.getElementById("input-alias-a"),
    inputAliasB: document.getElementById("input-alias-b"),
    btnSaveAliasA: document.getElementById("btn-save-alias-a"),
    btnSaveAliasB: document.getElementById("btn-save-alias-b"),
    fsmStateLabel: document.getElementById("fsm-state-label"),
    fsmTimingSummary: document.getElementById("fsm-timing-summary"),
    fsmProgressBar: document.getElementById("fsm-progress-bar"),
    sigVbus: document.getElementById("sig-vbus"),
    sigOe: document.getElementById("sig-oe"),
    sigRst: document.getElementById("sig-rst"),
    sigSel: document.getElementById("sig-sel"),
    statTotal: document.getElementById("stat-total"),
    statToA: document.getElementById("stat-toa"),
    statToB: document.getElementById("stat-tob"),
    statFaults: document.getElementById("stat-faults"),
    btnSimFault: document.getElementById("btn-sim-fault"),
    btnResetFault: document.getElementById("btn-reset-fault"),
    portsGrid: document.getElementById("ports-grid"),
    historyList: document.getElementById("history-list"),
    cdcForm: document.getElementById("cdc-form"),
    cdcInput: document.getElementById("cdc-input"),
    cdcOutput: document.getElementById("cdc-output"),
    oledCanvas: document.getElementById("oled-canvas"),
  };

  function appendConsole(line) {
    const cur = els.cdcOutput.textContent || "";
    const lines = cur.split("\n").slice(-6);
    lines.push(line);
    els.cdcOutput.textContent = lines.join("\n");
    els.cdcOutput.scrollTop = els.cdcOutput.scrollHeight;
  }

  function renderOled(s) {
    const ctx = els.oledCanvas.getContext("2d");
    const W = els.oledCanvas.width;
    const H = els.oledCanvas.height;
    ctx.fillStyle = "#04080d";
    ctx.fillRect(0, 0, W, H);

    // Subtle OLED pixel scanline texture
    ctx.fillStyle = "rgba(34, 211, 238, 0.05)";
    for (let y = 0; y < H; y += 4) {
      ctx.fillRect(0, y, W, 1);
    }

    const accent = s.fault ? "#ef4444" : s.host === "A" ? "#fbbf24" : "#38bdf8";
    ctx.fillStyle = accent;
    ctx.fillRect(0, 20, W, 2);

    ctx.font = "bold 13px monospace";
    if (s.fault) {
      ctx.fillText("!! OVERCURRENT FAULT !!", 8, 15);
      ctx.fillStyle = "#fca5a5";
      ctx.font = "12px monospace";
      ctx.fillText("VBUS CUT · CHECK PORTS", 8, 38);
      ctx.fillText("CLICK RESET OR HOLD 2S", 8, 56);
      return;
    }

    ctx.fillText(`HOST ${s.host}   #${s.switches}`, 8, 15);
    ctx.fillStyle = "#e0f2fe";
    ctx.font = "bold 14px sans-serif";
    const activeAlias = s.host === "A" ? s.aliasA : s.aliasB;
    ctx.fillText(activeAlias.slice(0, 18), 8, 39);

    if (s.state === "IDLE") {
      ctx.fillStyle = "#7dd3fc";
      ctx.font = "11px monospace";
      ctx.fillText("USB3 4-PORT READY · 5V OK", 8, 57);
    } else {
      ctx.strokeStyle = accent;
      ctx.strokeRect(8, 47, W - 16, 11);
      ctx.fillStyle = accent;
      const bw = Math.max(4, Math.round(((W - 20) * s.progressPct) / 100));
      ctx.fillRect(10, 49, bw, 7);
    }
  }

  function renderStatus(s) {
    state.status = s;
    const isBusy = s.state !== "IDLE" && s.state !== "FAULT";

    els.cardA.classList.toggle("active-a", s.host === "A" && !s.fault);
    els.cardB.classList.toggle("active-b", s.host === "B" && !s.fault);
    els.badgeA.textContent = s.fault ? "FAULT" : s.host === "A" ? "ACTIVE" : "STANDBY";
    els.badgeB.textContent = s.fault ? "FAULT" : s.host === "B" ? "ACTIVE" : "STANDBY";

    els.ledA.classList.toggle("on", s.signals.ledHostA);
    els.ledB.classList.toggle("on", s.signals.ledHostB);
    els.bezelLedA.classList.toggle("on", s.signals.ledHostA);
    els.bezelLedB.classList.toggle("on", s.signals.ledHostB);
    els.bezelLedFault.classList.toggle("on", s.signals.ledFault);

    if (document.activeElement !== els.inputAliasA) {
      els.inputAliasA.value = s.aliasA;
    }
    if (document.activeElement !== els.inputAliasB) {
      els.inputAliasB.value = s.aliasB;
    }

    els.btnSelectA.disabled = isBusy || s.fault;
    els.btnSelectB.disabled = isBusy || s.fault;
    els.btnBigSwitch.disabled = isBusy || s.fault;
    els.btnToggleTop.disabled = isBusy || s.fault;

    els.fsmStateLabel.textContent = s.state;
    const totalTiming = s.timing.vbusOffMs + s.timing.dischargeMs + s.timing.settleMs + s.timing.reenumMs;
    els.fsmTimingSummary.textContent = `${s.timing.vbusOffMs} + ${s.timing.dischargeMs} + ${s.timing.settleMs} + ${s.timing.reenumMs} = ${totalTiming} ms`;
    els.fsmProgressBar.style.width = `${s.progressPct}%`;

    document.querySelectorAll(".fsm-step").forEach((node) => {
      node.classList.toggle("active", node.getAttribute("data-step") === s.state);
    });

    els.sigVbus.textContent = `VBUS_EN: ${s.signals.vbusEn ? "HIGH (5V)" : "LOW (CUT)"}`;
    els.sigVbus.className = `sig-chip ${s.signals.vbusEn ? "high" : "warn"}`;
    els.sigOe.textContent = `MUX_OE: ${s.signals.muxOe ? "ENABLED" : "HI-Z ISOLATED"}`;
    els.sigOe.className = `sig-chip ${s.signals.muxOe ? "high" : "warn"}`;
    els.sigRst.textContent = `HUB_RST_N: ${s.signals.hubReset ? "RESET" : "RUN"}`;
    els.sigRst.className = `sig-chip ${s.signals.hubReset ? "warn" : "high"}`;
    els.sigSel.textContent = `MUX_SEL: HOST ${s.signals.muxSel}`;
    els.sigSel.className = "sig-chip high";

    els.statTotal.textContent = String(s.switches);
    els.statToA.textContent = String(s.toA);
    els.statToB.textContent = String(s.toB);
    els.statFaults.textContent = String(s.faults);

    // Downstream 4 ports
    els.portsGrid.innerHTML = s.ports
      .map((p) => {
        const pct = Math.min(100, Math.round((p.currentMa / p.limitMa) * 100));
        return `<div class="port-card">
          <div class="port-top">
            <span class="mono">${p.label} · ${p.connector}</span>
            <span style="color:${p.vbusEnabled ? "#10b981" : "#f87171"}">${p.vbusEnabled ? "5V ON" : "CUT"}</span>
          </div>
          <div class="port-name">${p.deviceName}</div>
          <div class="port-meter"><div class="port-meter-fill" style="width:${pct}%"></div></div>
          <div class="port-meta mono"><span>${p.currentMa} mA</span><span>Limit ${p.limitMa} mA</span></div>
        </div>`;
      })
      .join("");

    // Switch history
    if (!s.history || s.history.length === 0) {
      els.historyList.innerHTML = '<div class="empty-hint">暂无切换记录，点击上方按钮或按 Alt+S 开始体验。</div>';
    } else {
      els.historyList.innerHTML = s.history
        .map(
          (h) => `<div class="history-item mono">
            <span>#${h.id} HOST ${h.from} → HOST ${h.to}</span>
            <span>${h.durationMs}ms · ${h.source.toUpperCase()}</span>
          </div>`
        )
        .join("");
    }

    renderOled(s);
  }

  async function apiPost(path, payload) {
    const res = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload || {}),
    });
    const data = await res.json();
    if (data.status) renderStatus(data.status);
    return data;
  }

  async function sendSwitch(target, source) {
    if (state.mode === "webserial" && state.serialWriter) {
      await sendSerialLine(`SWITCH ${target}`);
      return;
    }
    const res = await apiPost("/api/switch", { target, source });
    if (res.message) appendConsole(`> SWITCH ${target} -> ${res.message}`);
  }

  async function saveAlias(host, alias) {
    if (state.mode === "webserial" && state.serialWriter) {
      await sendSerialLine(`ALIAS ${host} ${alias}`);
      return;
    }
    const res = await apiPost("/api/alias", { host, alias });
    if (res.ok) {
      appendConsole(`> ALIAS ${host} ${res.alias} -> OK`);
    } else {
      appendConsole(`> ALIAS ${host} -> ERR ${res.error || "INVALID"}`);
    }
  }

  async function sendSerialLine(line) {
    if (!state.serialWriter) return;
    const enc = new TextEncoder();
    await state.serialWriter.write(enc.encode(`${line.trim()}\n`));
    appendConsole(`TX> ${line.trim()}`);
  }

  async function connectWebSerial() {
    if (!("serial" in navigator)) {
      appendConsole("! 当前浏览器不支持 WebSerial API，请使用 Chrome/Edge 或继续使用离线演示模式。");
      return;
    }
    try {
      const port = await navigator.serial.requestPort();
      await port.open({ baudRate: 115200 });
      state.serialPort = port;
      state.serialWriter = port.writable.getWriter();
      state.mode = "webserial";
      els.modePill.textContent = "WebSerial 硬件已连接";
      els.modePill.className = "pill pill-serial";
      appendConsole("! WebSerial 已连接 (115200 8N1)");
      await sendSerialLine("STATUS");

      const decoder = new TextDecoderStream();
      port.readable.pipeTo(decoder.writable);
      const reader = decoder.readable.getReader();
      state.serialReader = reader;
      let buf = "";
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += value;
        const lines = buf.split("\n");
        buf = lines.pop() || "";
        for (const l of lines) {
          if (l.trim()) appendConsole(`RX< ${l.trim()}`);
        }
      }
    } catch (err) {
      appendConsole(`! WebSerial 连接取消或失败: ${err.message || err}`);
    }
  }

  // Event bindings
  els.btnToggleTop.addEventListener("click", () => void sendSwitch("TOGGLE", "ui"));
  els.btnBigSwitch.addEventListener("click", () => void sendSwitch("TOGGLE", "button"));
  els.btnSelectA.addEventListener("click", () => void sendSwitch("A", "ui"));
  els.btnSelectB.addEventListener("click", () => void sendSwitch("B", "ui"));
  els.btnSaveAliasA.addEventListener("click", () => void saveAlias("A", els.inputAliasA.value));
  els.btnSaveAliasB.addEventListener("click", () => void saveAlias("B", els.inputAliasB.value));
  els.btnSimFault.addEventListener("click", async () => {
    await apiPost("/api/fault", {});
    appendConsole("> [SIM] Overcurrent fault injected -> VBUS & MUX CUT");
  });
  els.btnResetFault.addEventListener("click", async () => {
    await apiPost("/api/reset", {});
    appendConsole("> RESET -> OK");
  });
  els.btnWebSerial.addEventListener("click", () => void connectWebSerial());

  els.cdcForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const cmd = els.cdcInput.value.trim();
    if (!cmd) return;
    els.cdcInput.value = "";
    if (state.mode === "webserial" && state.serialWriter) {
      await sendSerialLine(cmd);
    } else {
      const res = await apiPost("/api/command", { command: cmd });
      appendConsole(`> ${cmd}\n${res.response || ""}`);
    }
  });

  // Global hotkeys (Alt+1, Alt+2, Alt+S)
  window.addEventListener("keydown", (e) => {
    if (!e.altKey) return;
    const key = e.key.toLowerCase();
    if (key === "1") {
      e.preventDefault();
      void sendSwitch("A", "hotkey");
    } else if (key === "2") {
      e.preventDefault();
      void sendSwitch("B", "hotkey");
    } else if (key === "s") {
      e.preventDefault();
      void sendSwitch("TOGGLE", "hotkey");
    }
  });

  // Live SSE sync with local server/CLI
  async function bootstrap() {
    const initial = await fetch("/api/status").then((r) => r.json());
    renderStatus(initial);
    const es = new EventSource("/api/events");
    es.onmessage = (ev) => {
      if (state.mode !== "demo") return;
      try {
        renderStatus(JSON.parse(ev.data));
      } catch {
        // ignore malformed frame
      }
    };
  }

  void bootstrap();
})();
