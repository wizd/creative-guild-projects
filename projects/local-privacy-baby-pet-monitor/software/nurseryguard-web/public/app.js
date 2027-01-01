/* NurseryGuard Local — Pure-LAN Parent Console Frontend (Zero external libs) */
(function () {
  "use strict";

  const state = {
    range: "6h",
    view: "chart",
    eventKind: "all",
    textureEnabled: false,
    pinEnabled: false,
    authMode: "set", // "set" | "login"
    latestStatus: null,
    telemetry: [],
    events: [],
    hoverIndex: -1,
    audioCtx: null,
    audioNode: null,
    localPreviewOn: false,
  };

  const $ = (id) => document.getElementById(id);

  function fmtTime(iso) {
    const d = new Date(iso);
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hour12: false });
  }

  function fmtTimeSec(d) {
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });
  }

  async function apiFetch(url, options = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    const data = await res.json().catch(() => ({}));
    if (res.status === 401 && data.authRequired) {
      openPinModal("login");
      throw new Error("AUTH_REQUIRED");
    }
    return { ok: res.ok, status: res.status, data };
  }

  function setStatusChip(el, level, text) {
    el.className = "status-chip" + (level !== "good" ? " is-" + level : "");
    el.querySelector("span:last-child").textContent = text;
  }

  function renderStatus(payload) {
    if (!payload || !payload.state) return;
    state.latestStatus = payload;
    state.pinEnabled = Boolean(payload.pinEnabled);
    const s = payload.state;

    // Topbar
    $("pin-status-label").textContent = state.pinEnabled ? "PIN Protected" : "PIN Off";
    $("mode-badge").textContent = s.mode === "esp32_lan" ? "ESP32-S3 LAN" : "Demo Simulator";
    $("unacked-badge").textContent = `${payload.unacknowledgedCount} unread`;

    // KPI 1: Temp
    $("kpi-temp-val").textContent = s.tempC.toFixed(1);
    if (s.tempC > 26) setStatusChip($("kpi-temp-status"), "warning", "Warm (>26°C)");
    else if (s.tempC < 18) setStatusChip($("kpi-temp-status"), "warning", "Cool (<18°C)");
    else setStatusChip($("kpi-temp-status"), "good", "Optimal");

    // KPI 2: Humidity
    $("kpi-rh-val").textContent = s.humidityRh.toFixed(1);
    if (s.humidityRh < 35) setStatusChip($("kpi-rh-status"), "warning", "Dry (<35%)");
    else if (s.humidityRh > 65) setStatusChip($("kpi-rh-status"), "warning", "Humid (>65%)");
    else setStatusChip($("kpi-rh-status"), "good", "Balanced");

    // KPI 3: Acoustic
    $("kpi-noise-val").textContent = s.noiseDbfs.toFixed(1);
    if (s.activeAlertKind === "cry") {
      setStatusChip($("kpi-audio-status"), "critical", "Baby Cry");
    } else if (s.activeAlertKind === "bark") {
      setStatusChip($("kpi-audio-status"), "serious", "Pet Bark");
    } else {
      setStatusChip($("kpi-audio-status"), "good", "Quiet");
    }

    // KPI 4: Privacy Shutter
    if (s.shutterClosed) {
      setStatusChip($("kpi-shutter-status"), "warning", "Closed");
      $("kpi-shutter-val").textContent = "Video Blanked";
      $("kpi-shutter-foot").textContent = "940 nm IR forced OFF · Mic active";
      $("video-shutter-overlay").classList.remove("hidden");
      $("hud-stream-state").textContent = "SHUTTER CLOSED · LAN";
    } else {
      setStatusChip($("kpi-shutter-status"), "good", "Open");
      $("kpi-shutter-val").textContent = "Streaming";
      $("kpi-shutter-foot").textContent = s.irActive
        ? "940 nm IR Active · Mic independent"
        : "Daylight mode · Mic independent";
      $("video-shutter-overlay").classList.add("hidden");
      $("hud-stream-state").textContent = "LIVE · LAN";
    }

    $("badge-ir").textContent = s.shutterClosed
      ? "940 nm IR: Off (Shutter)"
      : s.irActive
        ? "940 nm IR: Active"
        : `940 nm IR: ${s.irMode.toUpperCase()}`;
    $("hud-lux").textContent = `${s.ambientLux.toFixed(1)} lux`;

    // Active Alert Banner
    const banner = $("alert-banner");
    if (s.activeAlertKind === "cry") {
      banner.className = "alert-banner";
      $("alert-banner-title").textContent = "Baby Cry Detected on Local LAN";
      $("alert-banner-detail").textContent =
        "Sustained 300–2500 Hz harmonic vocalization detected by INMP441 edge DSP. Zero audio leaves your LAN.";
    } else if (s.activeAlertKind === "bark") {
      banner.className = "alert-banner severity-serious";
      $("alert-banner-title").textContent = "Pet Bark Detected on Local LAN";
      $("alert-banner-detail").textContent =
        "Impulsive mid-band burst detected (high crest factor). Check video feed or soothe remotely.";
    } else if (s.activeAlertKind === "environment") {
      banner.className = "alert-banner severity-warning";
      $("alert-banner-title").textContent = "Nursery Temperature / Humidity Out of Target";
      $("alert-banner-detail").textContent =
        `SHT40 probe reading ${s.tempC.toFixed(1)}°C / ${s.humidityRh.toFixed(1)}% RH (comfort target 18–26°C, 35–65%).`;
    } else {
      banner.className = "alert-banner hidden";
    }

    // 4-band audio bars
    if (payload.audioBands) {
      const b = payload.audioBands;
      const setBar = (barId, pctId, v) => {
        const pct = Math.max(2, Math.min(100, Math.round(v * 100)));
        $(barId).style.width = `${pct}%`;
        $(pctId).textContent = `${pct}%`;
      };
      setBar("bar-low", "pct-low", b.low);
      setBar("bar-cry-fund", "pct-cry-fund", b.cryFund);
      setBar("bar-cry-harm", "pct-cry-harm", b.cryHarm);
      setBar("bar-bark", "pct-bark", b.barkCrest);
    }

    // Controls sync
    const nlBtn = $("btn-nightlight-toggle");
    nlBtn.classList.toggle("active", s.nightLightOn);
    nlBtn.setAttribute("aria-pressed", String(s.nightLightOn));
    nlBtn.textContent = s.nightLightOn ? `On · ${s.nightLightBrightness}%` : "Off";
    $("slider-nightlight").value = String(s.nightLightBrightness);
    $("val-nightlight").textContent = `${s.nightLightBrightness}%`;

    $("slider-volume").value = String(s.lullabyVolume);
    $("val-volume").textContent = `${s.lullabyVolume}%`;

    document.querySelectorAll("#track-buttons .track-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.track === s.lullabyTrack);
    });
    document.querySelectorAll("#ir-mode-group .seg-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.ir === s.irMode);
    });

    const shBtn = $("btn-shutter-toggle");
    shBtn.classList.toggle("shutter-closed", s.shutterClosed);
    shBtn.setAttribute("aria-pressed", String(s.shutterClosed));
    shBtn.textContent = s.shutterClosed ? "Shutter Closed" : "Shutter Open";
  }

  /* Synchronized Single-Axis Small-Multiple SVG Renderer (dataviz skill compliant) */
  function buildSingleAxisSvg(samples, opts) {
    const W = 680;
    const H = 165;
    const pad = { top: 18, right: 54, bottom: 28, left: 42 };
    const plotW = W - pad.left - pad.right;
    const plotH = H - pad.top - pad.bottom;

    if (!samples.length) {
      return `<svg viewBox="0 0 ${W} ${H}"><text x="${W / 2}" y="${H / 2}" text-anchor="middle" class="chart-axis-text">No telemetry samples</text></svg>`;
    }

    const vals = samples.map(opts.accessor);
    const minVal = Math.min(opts.domainMin, Math.floor(Math.min(...vals) - 1));
    const maxVal = Math.max(opts.domainMax, Math.ceil(Math.max(...vals) + 1));
    const span = Math.max(1, maxVal - minVal);

    const xAt = (i) => pad.left + (samples.length === 1 ? plotW / 2 : (i / (samples.length - 1)) * plotW);
    const yAt = (v) => pad.top + plotH - ((v - minVal) / span) * plotH;

    // Comfort zone rect
    const czTop = yAt(Math.min(maxVal, opts.comfortHigh));
    const czBot = yAt(Math.max(minVal, opts.comfortLow));

    const yTicks = 4;
    let gridSvg = "";
    for (let t = 0; t <= yTicks; t++) {
      const v = minVal + (span * t) / yTicks;
      const y = yAt(v);
      gridSvg += `<line x1="${pad.left}" y1="${y.toFixed(1)}" x2="${W - pad.right}" y2="${y.toFixed(1)}" stroke="${t === 0 ? "var(--baseline)" : "var(--gridline)"}" stroke-width="1"/>`;
      gridSvg += `<text x="${pad.left - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" class="chart-axis-text">${v.toFixed(0)}${opts.unitShort}</text>`;
    }

    // X-axis ticks (5 evenly spaced)
    let xTicksSvg = "";
    const xCount = Math.min(5, samples.length);
    for (let t = 0; t < xCount; t++) {
      const idx = xCount === 1 ? 0 : Math.round((t * (samples.length - 1)) / (xCount - 1));
      const x = xAt(idx);
      xTicksSvg += `<text x="${x.toFixed(1)}" y="${H - 7}" text-anchor="middle" class="chart-axis-text">${fmtTime(samples[idx].ts)}</text>`;
    }

    // Line path
    const pathD = samples
      .map((s, i) => `${i === 0 ? "M" : "L"}${xAt(i).toFixed(1)},${yAt(opts.accessor(s)).toFixed(1)}`)
      .join(" ");

    // Selective direct labels: endpoint & max point
    const lastIdx = samples.length - 1;
    const lastVal = vals[lastIdx];
    const lastX = xAt(lastIdx);
    const lastY = yAt(lastVal);

    let maxIdx = 0;
    for (let i = 1; i < vals.length; i++) {
      if (vals[i] > vals[maxIdx]) maxIdx = i;
    }
    const peakLabelSvg =
      maxIdx !== lastIdx && vals[maxIdx] - lastVal > opts.peakDelta
        ? `<circle cx="${xAt(maxIdx).toFixed(1)}" cy="${yAt(vals[maxIdx]).toFixed(1)}" r="4" fill="${opts.colorVar}" stroke="var(--surface-1)" stroke-width="2"/>
           <text x="${xAt(maxIdx).toFixed(1)}" y="${(yAt(vals[maxIdx]) - 8).toFixed(1)}" text-anchor="middle" class="chart-direct-label">${vals[maxIdx].toFixed(1)}${opts.unitShort}</text>`
        : "";

    // Optional a11y 45-degree diagonal pattern for comfort band
    const patId = `pat-${opts.id}`;
    const patternDef = state.textureEnabled
      ? `<defs><pattern id="${patId}" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(${opts.patternAngle})">
           <line x1="0" y1="0" x2="0" y2="8" stroke="${opts.colorVar}" stroke-opacity="0.28" stroke-width="1.5"/>
         </pattern></defs>`
      : "";
    const zoneFill = state.textureEnabled ? `url(#${patId})` : opts.comfortFillVar;

    // Crosshair marker when hovered
    let hoverSvg = "";
    if (state.hoverIndex >= 0 && state.hoverIndex < samples.length) {
      const hx = xAt(state.hoverIndex);
      const hy = yAt(vals[state.hoverIndex]);
      hoverSvg = `
        <line x1="${hx.toFixed(1)}" y1="${pad.top}" x2="${hx.toFixed(1)}" y2="${H - pad.bottom}" stroke="var(--text-muted)" stroke-width="1"/>
        <circle cx="${hx.toFixed(1)}" cy="${hy.toFixed(1)}" r="5" fill="${opts.colorVar}" stroke="var(--surface-1)" stroke-width="2"/>
      `;
    }

    return `
      <svg viewBox="0 0 ${W} ${H}" data-chart="${opts.id}" tabindex="0" role="img" aria-label="${opts.ariaLabel}">
        ${patternDef}
        <rect x="${pad.left}" y="${czTop.toFixed(1)}" width="${plotW}" height="${Math.max(0, czBot - czTop).toFixed(1)}" fill="${zoneFill}"/>
        ${gridSvg}
        ${xTicksSvg}
        <path d="${pathD}" fill="none" stroke="${opts.colorVar}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>
        ${peakLabelSvg}
        <circle cx="${lastX.toFixed(1)}" cy="${lastY.toFixed(1)}" r="4.5" fill="${opts.colorVar}" stroke="var(--surface-1)" stroke-width="2"/>
        <text x="${(lastX + 8).toFixed(1)}" y="${(lastY + 4).toFixed(1)}" class="chart-direct-label">${lastVal.toFixed(1)}${opts.unitShort}</text>
        ${hoverSvg}
        <rect class="chart-hit-layer" x="${pad.left}" y="${pad.top}" width="${plotW}" height="${plotH}" fill="transparent" style="cursor:crosshair"/>
      </svg>
    `;
  }

  function renderTelemetry() {
    const samples = state.telemetry;
    $("chart-temp-wrap").innerHTML = buildSingleAxisSvg(samples, {
      id: "temp",
      ariaLabel: "Nursery room temperature time series in degrees Celsius",
      accessor: (s) => s.tempC,
      domainMin: 17,
      domainMax: 28,
      comfortLow: 18,
      comfortHigh: 26,
      colorVar: "var(--series-1)",
      comfortFillVar: "var(--comfort-fill)",
      unitShort: "°",
      peakDelta: 0.6,
      patternAngle: 45,
    });

    $("chart-rh-wrap").innerHTML = buildSingleAxisSvg(samples, {
      id: "rh",
      ariaLabel: "Nursery relative humidity time series in percent",
      accessor: (s) => s.humidityRh,
      domainMin: 28,
      domainMax: 72,
      comfortLow: 35,
      comfortHigh: 65,
      colorVar: "var(--series-3)",
      comfortFillVar: "var(--comfort-fill-rh)",
      unitShort: "%",
      peakDelta: 2.5,
      patternAngle: 135,
    });

    bindChartInteractions($("chart-temp-wrap"));
    bindChartInteractions($("chart-rh-wrap"));

    // Table view twin (newest first)
    const tbody = $("telemetry-table-body");
    tbody.innerHTML = [...samples]
      .reverse()
      .slice(0, 60)
      .map((s) => {
        const ok = s.tempC >= 18 && s.tempC <= 26 && s.humidityRh >= 35 && s.humidityRh <= 65;
        return `<tr>
          <td>${fmtTime(s.ts)}</td>
          <td>${s.tempC.toFixed(1)} °C</td>
          <td>${s.humidityRh.toFixed(1)}%</td>
          <td>${s.noiseDbfs.toFixed(1)} dBFS</td>
          <td>${ok ? "Optimal" : "Check Room"}</td>
        </tr>`;
      })
      .join("");
  }

  function updateTooltip(clientX, clientY) {
    const tip = $("chart-tooltip");
    if (state.hoverIndex < 0 || state.hoverIndex >= state.telemetry.length) {
      tip.classList.add("hidden");
      return;
    }
    const s = state.telemetry[state.hoverIndex];
    const container = $("charts-container").getBoundingClientRect();
    tip.innerHTML = `<strong>${fmtTime(s.ts)}</strong> · ${s.tempC.toFixed(1)}°C · ${s.humidityRh.toFixed(1)}% RH · ${s.noiseDbfs.toFixed(1)} dBFS`;
    tip.classList.remove("hidden");
    const left = Math.max(8, Math.min(container.width - 250, clientX - container.left + 12));
    const top = Math.max(8, clientY - container.top - 36);
    tip.style.left = `${left}px`;
    tip.style.top = `${top}px`;
  }

  function bindChartInteractions(wrap) {
    const svg = wrap.querySelector("svg");
    if (!svg || !state.telemetry.length) return;
    const hit = svg.querySelector(".chart-hit-layer");
    if (!hit) return;

    hit.addEventListener("mousemove", (ev) => {
      const rect = hit.getBoundingClientRect();
      const ratio = Math.max(0, Math.min(1, (ev.clientX - rect.left) / Math.max(1, rect.width)));
      const idx = Math.round(ratio * (state.telemetry.length - 1));
      if (idx !== state.hoverIndex) {
        state.hoverIndex = idx;
        renderTelemetry();
      }
      updateTooltip(ev.clientX, ev.clientY);
    });

    hit.addEventListener("mouseleave", () => {
      state.hoverIndex = -1;
      $("chart-tooltip").classList.add("hidden");
      renderTelemetry();
    });

    svg.addEventListener("keydown", (ev) => {
      if (ev.key === "ArrowRight") {
        state.hoverIndex = Math.min(state.telemetry.length - 1, state.hoverIndex + 1);
        renderTelemetry();
      } else if (ev.key === "ArrowLeft") {
        state.hoverIndex = Math.max(0, state.hoverIndex - 1);
        renderTelemetry();
      }
    });
  }

  function renderEvents(events) {
    state.events = events;
    const ul = $("timeline-list");
    if (!events.length) {
      ul.innerHTML = `<li class="timeline-item"><span class="timeline-detail">No matching events recorded yet.</span></li>`;
      return;
    }
    ul.innerHTML = events
      .map((ev) => {
        const metaParts = [ev.kind.toUpperCase()];
        if (ev.peakDbfs !== null) metaParts.push(`${ev.peakDbfs.toFixed(1)} dBFS`);
        if (ev.confidence !== null) metaParts.push(`${Math.round(ev.confidence * 100)}% conf`);
        const ackBtn = ev.acknowledged
          ? `<span>Acknowledged</span>`
          : `<button type="button" class="btn-ghost btn-sm btn-ack" data-id="${ev.id}">Acknowledge</button>`;
        return `<li class="timeline-item sev-${ev.severity}">
          <div class="timeline-top">
            <span class="timeline-title">${escapeHtml(ev.title)}</span>
            <span class="timeline-time">${fmtTime(ev.ts)}</span>
          </div>
          <p class="timeline-detail">${escapeHtml(ev.detail)}</p>
          <div class="timeline-meta">
            <span>${metaParts.join(" · ")}</span>
            ${ackBtn}
          </div>
        </li>`;
      })
      .join("");

    ul.querySelectorAll(".btn-ack").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await apiFetch(`/api/events/${btn.dataset.id}/ack`, { method: "POST" });
        await refreshAll();
      });
    });
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  /* Optional local browser Web Audio soothing preview */
  function toggleLocalAudioPreview() {
    const btn = $("btn-audio-preview");
    if (state.localPreviewOn) {
      if (state.audioNode) {
        try { state.audioNode.stop(); } catch (_) { /* ignore */ }
        state.audioNode.disconnect();
        state.audioNode = null;
      }
      state.localPreviewOn = false;
      btn.setAttribute("aria-pressed", "false");
      btn.textContent = "Local Preview Off";
      return;
    }
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      if (!state.audioCtx) state.audioCtx = new AudioCtx();
      const ctx = state.audioCtx;
      const len = ctx.sampleRate * 2;
      const buffer = ctx.createBuffer(1, len, ctx.sampleRate);
      const data = buffer.getChannelData(0);
      let b0 = 0, b1 = 0, b2 = 0;
      for (let i = 0; i < len; i++) {
        const w = Math.random() * 2 - 1;
        b0 = 0.997 * b0 + w * 0.029;
        b1 = 0.985 * b1 + w * 0.032;
        b2 = 0.950 * b2 + w * 0.048;
        data[i] = (b0 + b1 + b2) * 0.12;
      }
      const src = ctx.createBufferSource();
      src.buffer = buffer;
      src.loop = true;
      src.connect(ctx.destination);
      src.start();
      state.audioNode = src;
      state.localPreviewOn = true;
      btn.setAttribute("aria-pressed", "true");
      btn.textContent = "Local Preview On";
    } catch (_) {
      // Headless or muted audio context
    }
  }

  function openPinModal(mode) {
    state.authMode = mode;
    $("pin-error").classList.add("hidden");
    $("pin-input").value = "";
    if (mode === "login") {
      $("pin-modal-title").textContent = "Enter LAN Access PIN";
      $("pin-modal-desc").textContent = "This NurseryGuard console is protected by a local LAN PIN.";
      $("btn-pin-submit").textContent = "Unlock";
      $("btn-pin-cancel").classList.add("hidden");
    } else {
      $("pin-modal-title").textContent = "LAN Access PIN Security";
      $("pin-modal-desc").textContent =
        "Set an optional 4–8 digit local PIN (HMAC-SHA256 cookie, 5-attempt lockout). Leave empty to disable.";
      $("btn-pin-submit").textContent = "Save PIN";
      $("btn-pin-cancel").classList.remove("hidden");
    }
    $("pin-modal").classList.remove("hidden");
    $("pin-input").focus();
  }

  async function refreshAll() {
    try {
      const [stRes, telRes, evRes] = await Promise.all([
        apiFetch("/api/status"),
        apiFetch(`/api/telemetry?range=${state.range}`),
        apiFetch(`/api/events?kind=${state.eventKind}&limit=40`),
      ]);
      if (stRes.ok) renderStatus(stRes.data);
      if (telRes.ok) {
        state.telemetry = telRes.data.samples || [];
        renderTelemetry();
      }
      if (evRes.ok) renderEvents(evRes.data.events || []);
    } catch (err) {
      if (String(err.message) !== "AUTH_REQUIRED") {
        // Keep previous render at reduced opacity — no skeleton flash
      }
    }
  }

  async function postControl(body) {
    const res = await apiFetch("/api/control", { method: "POST", body: JSON.stringify(body) });
    if (res.ok) await refreshAll();
    return res;
  }

  async function triggerDemo(scenario) {
    const res = await apiFetch("/api/demo/trigger", {
      method: "POST",
      body: JSON.stringify({ scenario }),
    });
    if (res.ok) await refreshAll();
  }

  /* Bind UI Events */
  $("btn-theme-toggle").addEventListener("click", () => {
    const root = document.documentElement;
    const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    $("theme-label").textContent = next === "dark" ? "Light Mode" : "Dark Mode";
  });

  $("btn-pin-modal").addEventListener("click", () => openPinModal("set"));
  $("btn-pin-cancel").addEventListener("click", () => $("pin-modal").classList.add("hidden"));

  $("pin-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const pin = $("pin-input").value.trim();
    const errEl = $("pin-error");
    errEl.classList.add("hidden");
    const url = state.authMode === "login" ? "/api/auth/login" : "/api/control";
    const payload = state.authMode === "login" ? { pin } : { lanPin: pin };
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      errEl.textContent = data.error || "Invalid PIN";
      errEl.classList.remove("hidden");
      return;
    }
    $("pin-modal").classList.add("hidden");
    await refreshAll();
  });

  $("btn-nightlight-toggle").addEventListener("click", () => {
    const cur = state.latestStatus?.state?.nightLightOn ?? false;
    postControl({ nightLightOn: !cur });
  });

  $("slider-nightlight").addEventListener("input", (ev) => {
    $("val-nightlight").textContent = `${ev.target.value}%`;
  });
  $("slider-nightlight").addEventListener("change", (ev) => {
    const v = Number(ev.target.value);
    postControl({ nightLightBrightness: v, nightLightOn: v > 0 });
  });

  $("slider-volume").addEventListener("input", (ev) => {
    $("val-volume").textContent = `${ev.target.value}%`;
  });
  $("slider-volume").addEventListener("change", (ev) => {
    postControl({ lullabyVolume: Number(ev.target.value) });
  });

  $("btn-audio-preview").addEventListener("click", toggleLocalAudioPreview);

  document.querySelectorAll("#track-buttons .track-btn").forEach((btn) => {
    btn.addEventListener("click", () => postControl({ lullabyTrack: btn.dataset.track }));
  });

  document.querySelectorAll("#ir-mode-group .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => postControl({ irMode: btn.dataset.ir }));
  });

  $("btn-shutter-toggle").addEventListener("click", () => {
    const cur = state.latestStatus?.state?.shutterClosed ?? false;
    postControl({ shutterClosed: !cur });
  });

  $("btn-sim-cry").addEventListener("click", () => triggerDemo("cry"));
  $("btn-sim-bark").addEventListener("click", () => triggerDemo("bark"));
  $("btn-sim-warm").addEventListener("click", () => triggerDemo("temp_high"));
  $("btn-sim-reset").addEventListener("click", () => triggerDemo("reset_normal"));
  $("btn-clear-alert").addEventListener("click", () => triggerDemo("reset_normal"));

  document.querySelectorAll("#range-group .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.range = btn.dataset.range;
      document.querySelectorAll("#range-group .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
      refreshAll();
    });
  });

  document.querySelectorAll("#view-group .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.view = btn.dataset.view;
      document.querySelectorAll("#view-group .seg-btn").forEach((b) => b.classList.toggle("active", b === btn));
      $("charts-container").classList.toggle("hidden", state.view !== "chart");
      $("table-container").classList.toggle("hidden", state.view !== "table");
    });
  });

  $("btn-texture-toggle").addEventListener("click", () => {
    state.textureEnabled = !state.textureEnabled;
    $("btn-texture-toggle").setAttribute("aria-pressed", String(state.textureEnabled));
    $("btn-texture-toggle").textContent = state.textureEnabled ? "Pattern On" : "Pattern Off";
    renderTelemetry();
  });

  document.querySelectorAll("#event-filter-group .chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      state.eventKind = chip.dataset.kind;
      document.querySelectorAll("#event-filter-group .chip").forEach((c) => c.classList.toggle("active", c === chip));
      refreshAll();
    });
  });

  // Live local clock
  setInterval(() => {
    $("badge-clock").textContent = fmtTimeSec(new Date());
  }, 1000);
  $("badge-clock").textContent = fmtTimeSec(new Date());

  // Initial load + gentle 2.5s local LAN poll
  refreshAll();
  setInterval(refreshAll, 2500);
})();
