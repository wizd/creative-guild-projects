(() => {
  "use strict";

  const CHANNELS = [
    { idx: 0, name: "CH0", alt: "SDA / SWDIO", color: "#38bdf8" },
    { idx: 1, name: "CH1", alt: "SCL / SWCLK", color: "#22d3ee" },
    { idx: 2, name: "CH2", alt: "UART TX",     color: "#a78bfa" },
    { idx: 3, name: "CH3", alt: "UART RX",     color: "#c084fc" },
    { idx: 4, name: "CH4", alt: "SPI CS# / TDI",  color: "#fb923c" },
    { idx: 5, name: "CH5", alt: "SPI SCLK / TDO", color: "#f59e0b" },
    { idx: 6, name: "CH6", alt: "MOSI / nRST", color: "#4ade80" },
    { idx: 7, name: "CH7", alt: "MISO / AUX",  color: "#f472b6" },
  ];

  const LABEL_W = 132;
  const RULER_H = 26;

  const state = {
    samples: new Uint8Array(0),
    sampleRateHz: 4000000,
    triggerIndex: 0,
    vrefMv: 3310,
    scenario: "mixed",
    mode: "simulator",
    probeMode: "logic_analyzer",
    frameBytes: 0,
    decoded: { i2c: [], uart: [], spi: [] },
    filterProto: "ALL",
    viewStart: 0,
    viewCount: 2500,
    cursorT1: null,
    cursorT2: null,
    dragging: false,
    dragStartX: 0,
    dragStartView: 0,
    ws: null,
  };

  const els = {
    canvas: document.getElementById("wave-canvas"),
    canvasWrap: document.getElementById("canvas-wrap"),
    connLabel: document.getElementById("conn-label"),
    modeLabel: document.getElementById("mode-label"),
    vrefVal: document.getElementById("vref-val"),
    selScenario: document.getElementById("sel-scenario"),
    selRate: document.getElementById("sel-rate"),
    selTrigCh: document.getElementById("sel-trig-ch"),
    selTrigEdge: document.getElementById("sel-trig-edge"),
    selVref: document.getElementById("sel-vref"),
    btnCapture: document.getElementById("btn-capture"),
    btnZoomIn: document.getElementById("btn-zoom-in"),
    btnZoomOut: document.getElementById("btn-zoom-out"),
    btnZoomFit: document.getElementById("btn-zoom-fit"),
    hudT1: document.getElementById("hud-t1"),
    hudT2: document.getElementById("hud-t2"),
    hudDt: document.getElementById("hud-dt"),
    hudFreq: document.getElementById("hud-freq"),
    captureStats: document.getElementById("capture-stats"),
    badgeI2c: document.getElementById("badge-i2c"),
    badgeUart: document.getElementById("badge-uart"),
    badgeSpi: document.getElementById("badge-spi"),
    decoderSummary: document.getElementById("decoder-summary"),
    decoderTbody: document.getElementById("decoder-tbody"),
    serialLog: document.getElementById("serial-log"),
    serialForm: document.getElementById("serial-form"),
    serialInput: document.getElementById("serial-input"),
    btnSerialClear: document.getElementById("btn-serial-clear"),
    btnModeLa: document.getElementById("btn-mode-la"),
    btnModeSwd: document.getElementById("btn-mode-swd"),
  };

  /* IEEE 802.3 CRC32 for verifying incoming binary APWF WebSocket frames */
  const crcTable = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let k = 0; k < 8; k++) c = (c & 1) ? (0xedb88320 ^ (c >>> 1)) : (c >>> 1);
    crcTable[i] = c >>> 0;
  }
  function calcCrc32(u8, len) {
    let crc = 0xffffffff;
    for (let i = 0; i < len; i++) crc = crcTable[(crc ^ u8[i]) & 0xff] ^ (crc >>> 8);
    return (~crc) >>> 0;
  }

  function unpackApwfBinary(arrayBuf) {
    const u8 = new Uint8Array(arrayBuf);
    const dv = new DataView(arrayBuf);
    if (u8.length < 28) throw new Error("APWF frame too short");
    if (u8[0] !== 0x41 || u8[1] !== 0x50 || u8[2] !== 0x57 || u8[3] !== 0x46) {
      throw new Error("Invalid APWF magic");
    }
    const bodyLen = u8.length - 4;
    const expectedCrc = dv.getUint32(bodyLen, true);
    if (calcCrc32(u8, bodyLen) !== expectedCrc) {
      throw new Error("APWF CRC32 verification failed");
    }
    const encoding = u8[5];
    const sampleRateHz = dv.getUint32(8, true);
    const sampleCount = dv.getUint32(12, true);
    const triggerIndex = dv.getUint32(16, true);
    const vrefMv = dv.getUint16(20, true);
    const payload = u8.subarray(24, bodyLen);

    let samples;
    if (encoding === 0) {
      samples = new Uint8Array(payload);
    } else if (encoding === 1) {
      samples = new Uint8Array(sampleCount);
      let out = 0;
      for (let i = 0; i < payload.length; i += 2) {
        const run = payload[i];
        const val = payload[i + 1];
        samples.fill(val, out, out + run);
        out += run;
      }
    } else {
      throw new Error("Unknown APWF encoding");
    }
    return { samples, sampleRateHz, triggerIndex, vrefMv, encoding, frameBytes: u8.length };
  }

  function formatTimeUs(sampleIdx) {
    const rel = sampleIdx - state.triggerIndex;
    const us = (rel / state.sampleRateHz) * 1e6;
    if (Math.abs(us) >= 1000) return `${(us / 1000).toFixed(3)} ms`;
    return `${us.toFixed(2)} us`;
  }

  function updateCursorHud() {
    els.hudT1.textContent = state.cursorT1 !== null ? formatTimeUs(state.cursorT1) : "--";
    els.hudT2.textContent = state.cursorT2 !== null ? formatTimeUs(state.cursorT2) : "--";
    if (state.cursorT1 !== null && state.cursorT2 !== null) {
      const ds = Math.abs(state.cursorT2 - state.cursorT1);
      const dtSec = ds / state.sampleRateHz;
      const dtUs = dtSec * 1e6;
      els.hudDt.textContent = dtUs >= 1000 ? `${(dtUs / 1000).toFixed(3)} ms` : `${dtUs.toFixed(2)} us`;
      if (dtSec > 0) {
        const freq = 1 / dtSec;
        els.hudFreq.textContent = freq >= 1e6 ? `${(freq / 1e6).toFixed(2)} MHz` : `${(freq / 1e3).toFixed(2)} kHz`;
      } else {
        els.hudFreq.textContent = "--";
      }
    } else {
      els.hudDt.textContent = "--";
      els.hudFreq.textContent = "--";
    }
  }

  function clampView() {
    const total = state.samples.length;
    if (total === 0) return;
    state.viewCount = Math.max(80, Math.min(total, state.viewCount));
    state.viewStart = Math.max(0, Math.min(total - state.viewCount, state.viewStart));
  }

  function sampleToX(sampleIdx, plotW) {
    return LABEL_W + ((sampleIdx - state.viewStart) / state.viewCount) * plotW;
  }

  function xToSample(x, plotW) {
    const frac = (x - LABEL_W) / plotW;
    return Math.round(state.viewStart + frac * state.viewCount);
  }

  function drawAnnotationRow(ctx, events, yMid, plotW, bgColor, borderColor, textColor) {
    const h = 15;
    const yTop = yMid - h / 2;
    ctx.font = '600 10px "DejaVu Sans Mono", monospace';
    ctx.textBaseline = "middle";
    ctx.textAlign = "center";

    for (const ev of events) {
      if (ev.endSample < state.viewStart || ev.startSample > state.viewStart + state.viewCount) continue;
      const x1 = Math.max(LABEL_W, sampleToX(ev.startSample, plotW));
      const x2 = Math.min(LABEL_W + plotW, Math.max(x1 + 14, sampleToX(ev.endSample, plotW)));
      const w = x2 - x1;
      if (w < 6) continue;

      ctx.fillStyle = ev.status === "nack" ? "#f59e0b33" : bgColor;
      ctx.strokeStyle = ev.status === "nack" ? "#f59e0b" : borderColor;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.roundRect(x1 + 1, yTop, w - 2, h, 4);
      ctx.fill();
      ctx.stroke();

      if (w >= 26) {
        ctx.fillStyle = textColor;
        const maxChars = Math.max(2, Math.floor((w - 6) / 6.2));
        const txt = ev.label.length > maxChars ? ev.label.slice(0, maxChars) : ev.label;
        ctx.fillText(txt, x1 + w / 2, yMid + 0.5);
      }
    }
  }

  function renderCanvas() {
    const wrap = els.canvasWrap;
    const dpr = window.devicePixelRatio || 1;
    const cssW = Math.max(320, wrap.clientWidth);
    const cssH = Math.max(260, wrap.clientHeight);
    if (els.canvas.width !== Math.round(cssW * dpr) || els.canvas.height !== Math.round(cssH * dpr)) {
      els.canvas.width = Math.round(cssW * dpr);
      els.canvas.height = Math.round(cssH * dpr);
    }

    const ctx = els.canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, cssW, cssH);

    // Background
    ctx.fillStyle = "#080d1a";
    ctx.fillRect(0, 0, cssW, cssH);

    const plotW = Math.max(100, cssW - LABEL_W);
    const bodyH = cssH - RULER_H;
    const rowH = bodyH / 8;

    // Left label gutter
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(0, 0, LABEL_W, cssH);
    ctx.strokeStyle = "#1e293b";
    ctx.beginPath();
    ctx.moveTo(LABEL_W, 0);
    ctx.lineTo(LABEL_W, cssH);
    ctx.stroke();

    // Top Time Ruler
    ctx.fillStyle = "#111827";
    ctx.fillRect(LABEL_W, 0, plotW, RULER_H);
    ctx.strokeStyle = "#1e293b";
    ctx.beginPath();
    ctx.moveTo(0, RULER_H);
    ctx.lineTo(cssW, RULER_H);
    ctx.stroke();

    ctx.fillStyle = "#94a3b8";
    ctx.font = '600 10px "DejaVu Sans Mono", monospace';
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText("CHANNEL / ROLE", 10, RULER_H / 2);

    // Gridlines & time ticks (adaptive spacing prevents overlap on narrow mobile screens)
    const tickCount = Math.max(2, Math.min(10, Math.floor(plotW / 115)));
    for (let t = 0; t <= tickCount; t++) {
      const x = LABEL_W + (t / tickCount) * plotW;
      const sampleIdx = Math.round(state.viewStart + (t / tickCount) * state.viewCount);
      ctx.strokeStyle = "#1e293b88";
      ctx.beginPath();
      ctx.moveTo(x, RULER_H);
      ctx.lineTo(x, cssH);
      ctx.stroke();

      ctx.fillStyle = "#94a3b8";
      ctx.textAlign = t === tickCount ? "right" : (t === 0 ? "left" : "center");
      const tx = t === tickCount ? x - 4 : (t === 0 ? x + 4 : x);
      ctx.fillText(formatTimeUs(sampleIdx), tx, RULER_H / 2);
    }

    // Channel rows & digital waveforms
    const samples = state.samples;
    const total = samples.length;
    const startI = Math.floor(state.viewStart);
    const endI = Math.min(total - 1, Math.ceil(state.viewStart + state.viewCount));

    for (let ch = 0; ch < 8; ch++) {
      const info = CHANNELS[ch];
      const yTop = RULER_H + ch * rowH;
      const yBot = yTop + rowH;
      const waveTop = yTop + Math.max(5, rowH * 0.16);
      const waveBot = yBot - Math.max(8, rowH * 0.28);

      // Alternating subtle row tint
      if (ch % 2 === 1) {
        ctx.fillStyle = "#0b132488";
        ctx.fillRect(LABEL_W, yTop, plotW, rowH);
      }

      // Row divider
      ctx.strokeStyle = "#1e293b";
      ctx.beginPath();
      ctx.moveTo(0, yBot);
      ctx.lineTo(cssW, yBot);
      ctx.stroke();

      // Channel badge in gutter
      ctx.fillStyle = info.color;
      ctx.fillRect(0, yTop + 4, 3, rowH - 8);
      ctx.font = '700 11.5px "DejaVu Sans Mono", monospace';
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(info.name, 10, yTop + rowH * 0.38);
      ctx.fillStyle = "#94a3b8";
      ctx.font = '500 9.5px "DejaVu Sans Mono", monospace';
      ctx.fillText(info.alt, 10, yTop + rowH * 0.72);

      if (total === 0) continue;

      const mask = 1 << ch;
      const step = Math.max(1, Math.floor(state.viewCount / (plotW * 2)));

      // Subtle high-level fill
      ctx.beginPath();
      let firstVal = (samples[startI] & mask) ? 1 : 0;
      let prevVal = firstVal;
      let prevX = sampleToX(startI, plotW);
      ctx.moveTo(prevX, firstVal ? waveTop : waveBot);

      for (let i = startI + step; i <= endI; i += step) {
        const val = (samples[i] & mask) ? 1 : 0;
        const x = sampleToX(i, plotW);
        if (val !== prevVal) {
          ctx.lineTo(x, prevVal ? waveTop : waveBot);
          ctx.lineTo(x, val ? waveTop : waveBot);
          prevVal = val;
        }
        prevX = x;
      }
      const lastX = sampleToX(endI, plotW);
      ctx.lineTo(lastX, prevVal ? waveTop : waveBot);

      ctx.strokeStyle = info.color;
      ctx.lineWidth = 1.6;
      ctx.stroke();

      // Fill area under high pulses
      ctx.lineTo(lastX, waveBot);
      ctx.lineTo(sampleToX(startI, plotW), waveBot);
      ctx.closePath();
      ctx.fillStyle = info.color + "18";
      ctx.fill();
    }

    // Inline protocol decode annotation overlays beneath relevant channel groups
    if (state.decoded.i2c.length > 0) {
      drawAnnotationRow(ctx, state.decoded.i2c, RULER_H + rowH * 1.88, plotW, "#0284c744", "#38bdf8", "#e0f2fe");
    }
    if (state.decoded.uart.length > 0) {
      const txEv = state.decoded.uart.filter((e) => e.channel.includes("TX"));
      const rxEv = state.decoded.uart.filter((e) => e.channel.includes("RX"));
      drawAnnotationRow(ctx, txEv, RULER_H + rowH * 2.88, plotW, "#7c3aed44", "#a78bfa", "#ede9fe");
      drawAnnotationRow(ctx, rxEv, RULER_H + rowH * 3.88, plotW, "#9333ea44", "#c084fc", "#fae8ff");
    }
    if (state.decoded.spi.length > 0) {
      drawAnnotationRow(ctx, state.decoded.spi, RULER_H + rowH * 6.88, plotW, "#ea580c44", "#fb923c", "#ffedd5");
    }

    // Trigger vertical marker (T = 0)
    if (total > 0 && state.triggerIndex >= state.viewStart && state.triggerIndex <= state.viewStart + state.viewCount) {
      const tx = sampleToX(state.triggerIndex, plotW);
      ctx.save();
      ctx.setLineDash([5, 4]);
      ctx.strokeStyle = "#f97316";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(tx, RULER_H);
      ctx.lineTo(tx, cssH);
      ctx.stroke();
      ctx.restore();

      ctx.fillStyle = "#f97316";
      ctx.beginPath();
      ctx.moveTo(tx - 5, RULER_H);
      ctx.lineTo(tx + 5, RULER_H);
      ctx.lineTo(tx, RULER_H + 7);
      ctx.closePath();
      ctx.fill();
    }

    // Measurement Cursors T1 & T2
    const drawCursor = (sampleIdx, label, color) => {
      if (sampleIdx === null) return;
      if (sampleIdx < state.viewStart || sampleIdx > state.viewStart + state.viewCount) return;
      const cx = sampleToX(sampleIdx, plotW);
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(cx, RULER_H);
      ctx.lineTo(cx, cssH);
      ctx.stroke();

      ctx.fillStyle = color;
      ctx.fillRect(cx - 11, RULER_H + 2, 22, 14);
      ctx.fillStyle = "#0b1120";
      ctx.font = '700 10px "DejaVu Sans Mono", monospace';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(label, cx, RULER_H + 9);
    };
    drawCursor(state.cursorT1, "T1", "#22c55e");
    drawCursor(state.cursorT2, "T2", "#eab308");
  }

  function renderDecoderTable() {
    const all = [
      ...state.decoded.i2c,
      ...state.decoded.uart,
      ...state.decoded.spi,
    ].sort((a, b) => a.startSample - b.startSample);

    els.badgeI2c.textContent = `I2C: ${state.decoded.i2c.length}`;
    els.badgeUart.textContent = `UART: ${state.decoded.uart.length}`;
    els.badgeSpi.textContent = `SPI: ${state.decoded.spi.length}`;

    const rows = state.filterProto === "ALL"
      ? all
      : all.filter((e) => e.protocol === state.filterProto);

    els.decoderSummary.textContent = `Showing ${rows.length} / ${all.length} decoded frames`;

    els.decoderTbody.innerHTML = "";
    const frag = document.createDocumentFragment();
    rows.forEach((ev, idx) => {
      const tr = document.createElement("tr");
      tr.dataset.start = String(ev.startSample);
      tr.dataset.end = String(ev.endSample);
      tr.innerHTML = `
        <td>${idx + 1}</td>
        <td>${ev.timeUs.toFixed(2)}</td>
        <td><span class="proto-tag proto-${ev.protocol}">${ev.protocol}</span></td>
        <td>${ev.channel}</td>
        <td><strong>${escapeHtml(ev.label)}</strong></td>
        <td>${escapeHtml(ev.detail)}</td>
        <td class="st-${ev.status}">${ev.status.toUpperCase()}</td>
      `;
      tr.addEventListener("click", () => {
        const span = Math.max(240, (ev.endSample - ev.startSample) * 6);
        state.viewCount = Math.min(state.samples.length, span);
        state.viewStart = Math.max(0, ev.startSample - state.viewCount * 0.35);
        state.cursorT1 = ev.startSample;
        state.cursorT2 = ev.endSample;
        clampView();
        updateCursorHud();
        renderCanvas();
      });
      frag.appendChild(tr);
    });
    els.decoderTbody.appendChild(frag);
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function appendSerialLines(lines) {
    if (!lines || !lines.length) return;
    const cur = els.serialLog.textContent;
    const next = (cur ? cur + "\n" : "") + lines.join("\n");
    els.serialLog.textContent = next;
    els.serialLog.scrollTop = els.serialLog.scrollHeight;
  }

  function updateProbeModeUi() {
    const isLa = state.probeMode === "logic_analyzer";
    els.btnModeLa.className = isLa ? "btn btn-primary" : "btn btn-ghost";
    els.btnModeSwd.className = isLa ? "btn btn-ghost" : "btn btn-primary";
  }

  function requestCapture() {
    const payload = {
      type: "capture",
      scenario: els.selScenario.value,
      sampleRateHz: Number(els.selRate.value),
      depth: 8192,
      triggerChannel: Number(els.selTrigCh.value),
      triggerEdge: els.selTrigEdge.value,
      vrefMv: Number(els.selVref.value),
      uartBaud: 115200,
    };
    if (state.ws && state.ws.readyState === WebSocket.OPEN) {
      state.ws.send(JSON.stringify(payload));
    }
  }

  function connectWs() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${proto}//${location.host}/ws`);
    ws.binaryType = "arraybuffer";
    state.ws = ws;

    ws.addEventListener("open", () => {
      els.connLabel.textContent = "WS ONLINE";
    });

    ws.addEventListener("close", () => {
      els.connLabel.textContent = "RECONNECTING";
      setTimeout(connectWs, 1500);
    });

    ws.addEventListener("message", (evt) => {
      if (evt.data instanceof ArrayBuffer) {
        const unpacked = unpackApwfBinary(evt.data);
        state.samples = unpacked.samples;
        state.sampleRateHz = unpacked.sampleRateHz;
        state.triggerIndex = unpacked.triggerIndex;
        state.vrefMv = unpacked.vrefMv;
        state.frameBytes = unpacked.frameBytes;

        // Smart initial zoom focused right on the active protocol burst
        state.viewStart = Math.max(0, state.triggerIndex - 120);
        state.viewCount = Math.min(state.samples.length, 2600);
        state.cursorT1 = state.triggerIndex;
        state.cursorT2 = Math.min(state.samples.length - 1, state.triggerIndex + 400);
        clampView();
        updateCursorHud();
        renderCanvas();

        const ratio = ((state.frameBytes / Math.max(1, state.samples.length)) * 100).toFixed(1);
        els.captureStats.textContent =
          `APWF Binary Stream OK · ${state.samples.length} samples @ ${(state.sampleRateHz / 1e6).toFixed(1)} MHz · RLE ${state.frameBytes} B (${ratio}%) · Trigger @ #${state.triggerIndex}`;
        return;
      }

      const msg = JSON.parse(evt.data);
      if (msg.type === "capture_meta") {
        state.mode = msg.mode;
        state.probeMode = msg.probeMode;
        state.scenario = msg.scenario;
        state.decoded = msg.decoded;
        state.vrefMv = msg.vrefMv;
        els.modeLabel.textContent = msg.mode.toUpperCase();
        els.vrefVal.textContent = `${(msg.vrefMv / 1000).toFixed(2)}V`;
        updateProbeModeUi();
        renderDecoderTable();
        appendSerialLines(msg.serialLines);
      } else if (msg.type === "uart_rx") {
        appendSerialLines(msg.lines);
      } else if (msg.type === "probe_mode") {
        state.probeMode = msg.probeMode;
        updateProbeModeUi();
      }
    });
  }

  /* Interactions */
  els.btnCapture.addEventListener("click", requestCapture);
  els.selScenario.addEventListener("change", requestCapture);
  els.selRate.addEventListener("change", requestCapture);
  els.selTrigCh.addEventListener("change", requestCapture);
  els.selTrigEdge.addEventListener("change", requestCapture);
  els.selVref.addEventListener("change", requestCapture);

  els.btnZoomIn.addEventListener("click", () => {
    const center = state.viewStart + state.viewCount / 2;
    state.viewCount = Math.round(state.viewCount * 0.6);
    state.viewStart = Math.round(center - state.viewCount / 2);
    clampView();
    renderCanvas();
  });
  els.btnZoomOut.addEventListener("click", () => {
    const center = state.viewStart + state.viewCount / 2;
    state.viewCount = Math.round(state.viewCount * 1.6);
    state.viewStart = Math.round(center - state.viewCount / 2);
    clampView();
    renderCanvas();
  });
  els.btnZoomFit.addEventListener("click", () => {
    state.viewStart = 0;
    state.viewCount = state.samples.length || 2500;
    clampView();
    renderCanvas();
  });

  els.canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    const rect = els.canvas.getBoundingClientRect();
    const plotW = Math.max(100, rect.width - LABEL_W);
    const anchor = xToSample(e.clientX - rect.left, plotW);
    const factor = e.deltaY < 0 ? 0.75 : 1.35;
    const oldCount = state.viewCount;
    state.viewCount = Math.round(oldCount * factor);
    const ratio = (anchor - state.viewStart) / Math.max(1, oldCount);
    state.viewStart = Math.round(anchor - ratio * state.viewCount);
    clampView();
    renderCanvas();
  }, { passive: false });

  els.canvas.addEventListener("mousedown", (e) => {
    const rect = els.canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    if (x < LABEL_W) return;
    state.dragging = true;
    state.dragStartX = x;
    state.dragStartView = state.viewStart;
  });

  window.addEventListener("mousemove", (e) => {
    if (!state.dragging) return;
    const rect = els.canvas.getBoundingClientRect();
    const plotW = Math.max(100, rect.width - LABEL_W);
    const dx = (e.clientX - rect.left) - state.dragStartX;
    if (Math.abs(dx) > 3) {
      state.viewStart = Math.round(state.dragStartView - (dx / plotW) * state.viewCount);
      clampView();
      renderCanvas();
    }
  });

  window.addEventListener("mouseup", (e) => {
    if (!state.dragging) return;
    const rect = els.canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const moved = Math.abs(x - state.dragStartX);
    state.dragging = false;
    if (moved <= 4 && x >= LABEL_W && state.samples.length > 0) {
      const plotW = Math.max(100, rect.width - LABEL_W);
      const sampleIdx = Math.max(0, Math.min(state.samples.length - 1, xToSample(x, plotW)));
      if (e.shiftKey) state.cursorT2 = sampleIdx;
      else state.cursorT1 = sampleIdx;
      updateCursorHud();
      renderCanvas();
    }
  });

  // Tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => {
        b.classList.remove("active");
        b.setAttribute("aria-selected", "false");
      });
      document.querySelectorAll(".tab-pane").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      btn.setAttribute("aria-selected", "true");
      document.getElementById(`pane-${btn.dataset.tab}`).classList.add("active");
    });
  });

  // Decoder protocol filter chips
  document.querySelectorAll(".filter-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll(".filter-chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      state.filterProto = chip.dataset.proto;
      renderDecoderTable();
    });
  });

  // Remote Serial Terminal
  function sendSerial(text) {
    if (!text.trim() || !state.ws || state.ws.readyState !== WebSocket.OPEN) return;
    state.ws.send(JSON.stringify({ type: "uart_tx", text }));
  }
  els.serialForm.addEventListener("submit", (e) => {
    e.preventDefault();
    sendSerial(els.serialInput.value);
    els.serialInput.value = "";
  });
  document.querySelectorAll(".cmd-chip").forEach((chip) => {
    chip.addEventListener("click", () => sendSerial(chip.dataset.cmd));
  });
  els.btnSerialClear.addEventListener("click", () => {
    els.serialLog.textContent = "";
  });

  // Probe Mode Mutual Exclusion Switch
  els.btnModeLa.addEventListener("click", () => {
    if (state.ws && state.ws.readyState === WebSocket.OPEN) {
      state.ws.send(JSON.stringify({ type: "set_probe_mode", probeMode: "logic_analyzer" }));
    }
  });
  els.btnModeSwd.addEventListener("click", () => {
    if (state.ws && state.ws.readyState === WebSocket.OPEN) {
      state.ws.send(JSON.stringify({ type: "set_probe_mode", probeMode: "swd_jtag" }));
    }
  });

  window.addEventListener("resize", renderCanvas);
  connectWs();
})();
