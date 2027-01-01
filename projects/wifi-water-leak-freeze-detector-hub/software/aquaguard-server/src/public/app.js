const state = {
  overview: null,
  selectedDeviceId: null,
  telemetry: [],
};

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function fmtTime(epochSec) {
  if (!epochSec) return "--";
  const d = new Date(epochSec * 1000);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function statusBadge(level) {
  const map = {
    ok: ["badge-ok", "正常 · OK"],
    leak: ["badge-leak", "漏水告警 · LEAK"],
    freeze: ["badge-freeze", "防冻预警 · FREEZE"],
    low_battery: ["badge-warn", "低电量 · LOW BAT"],
    offline: ["badge-warn", "失联 · OFFLINE"],
  };
  const [cls, label] = map[level] || ["badge-ok", level];
  return `<span class="badge ${cls}">${label}</span>`;
}

function pinColor(level) {
  if (level === "leak") return "#dc2626";
  if (level === "freeze") return "#0284c7";
  if (level === "low_battery" || level === "offline") return "#d97706";
  return "#059669";
}

async function api(path, options = {}) {
  const resp = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.error || `HTTP ${resp.status}`);
  }
  return data;
}

function renderBanner(ov) {
  const el = document.getElementById("alert-banner");
  const active = (ov.alerts || []).filter((a) => a.status === "active");
  if (active.length === 0) {
    el.className = "alert-banner hidden";
    el.innerHTML = "";
    return;
  }
  const top = active.find((a) => a.severity === "critical") || active[0];
  const cls =
    top.alert_type === "LEAK"
      ? "alert-banner"
      : top.alert_type === "FREEZE"
        ? "alert-banner banner-ice"
        : "alert-banner banner-warn";
  el.className = cls;
  el.innerHTML = `
    <span>🚨 [${escapeHtml(top.alert_type)}] ${escapeHtml(top.message)}</span>
    <button class="btn btn-sm btn-secondary" id="btn-banner-ack" type="button">立即确认 (Ack)</button>
  `;
  const btn = document.getElementById("btn-banner-ack");
  if (btn) {
    btn.addEventListener("click", async () => {
      await api(`/api/v1/alerts/${top.id}/ack`, { method: "POST" });
      await refreshOverview();
    });
  }
}

function renderKpis(ov) {
  const s = ov.summary;
  document.getElementById("kpi-online").textContent = `${s.online_devices} / ${s.total_devices}`;
  document.getElementById("kpi-alerts").textContent = String(s.active_alerts);
  document.getElementById("kpi-alerts-breakdown").textContent =
    `漏水 ${s.leak_count} · 结冰 ${s.freeze_count} · 低电 ${s.low_battery_count} · 离线 ${s.offline_count}`;
  document.getElementById("kpi-temp").textContent =
    s.min_temp_c !== null ? `${s.min_temp_c.toFixed(1)} °C` : "-- °C";
  document.getElementById("kpi-bat").textContent =
    s.min_battery_pct !== null ? `${s.min_battery_pct} %` : "-- %";

  const alertCard = document.getElementById("kpi-card-alerts");
  alertCard.classList.toggle("kpi-danger", s.leak_count > 0 || s.active_alerts > 0);
  document.getElementById("alert-count-chip").textContent = `${s.active_alerts} 活跃`;
}

function renderFloorplan(ov) {
  const g = document.getElementById("floorplan-pins");
  const svgNS = "http://www.w3.org/2000/svg";
  g.innerHTML = "";

  for (const dev of ov.devices) {
    const x = (dev.x_pct / 100) * 800;
    const y = (dev.y_pct / 100) * 440;
    const col = pinColor(dev.status_level);
    const selected = dev.id === state.selectedDeviceId;

    const grp = document.createElementNS(svgNS, "g");
    grp.setAttribute("class", "pin-group");
    grp.setAttribute("data-device-id", dev.id);

    if (dev.status_level === "leak" || dev.status_level === "freeze") {
      const pulse = document.createElementNS(svgNS, "circle");
      pulse.setAttribute("cx", String(x));
      pulse.setAttribute("cy", String(y));
      pulse.setAttribute("r", "18");
      pulse.setAttribute("fill", "none");
      pulse.setAttribute("stroke", col);
      pulse.setAttribute("stroke-width", "3");
      pulse.setAttribute("class", "pin-pulse");
      grp.appendChild(pulse);
    }

    const outer = document.createElementNS(svgNS, "circle");
    outer.setAttribute("cx", String(x));
    outer.setAttribute("cy", String(y));
    outer.setAttribute("r", selected ? "19" : "15");
    outer.setAttribute("fill", "#ffffff");
    outer.setAttribute("stroke", selected ? "#0d253f" : col);
    outer.setAttribute("stroke-width", selected ? "3.5" : "2.5");
    grp.appendChild(outer);

    const inner = document.createElementNS(svgNS, "circle");
    inner.setAttribute("cx", String(x));
    inner.setAttribute("cy", String(y));
    inner.setAttribute("r", "8");
    inner.setAttribute("fill", col);
    grp.appendChild(inner);

    const lbl = document.createElementNS(svgNS, "text");
    lbl.setAttribute("x", String(x));
    lbl.setAttribute("y", String(y + 31));
    lbl.setAttribute("text-anchor", "middle");
    lbl.setAttribute("class", "pin-label");
    const tStr = dev.last_temp_c !== null ? `${dev.last_temp_c.toFixed(1)}°C` : "--";
    lbl.textContent = `${dev.id.replace("node-", "")} (${tStr})`;
    grp.appendChild(lbl);

    grp.addEventListener("click", () => selectDevice(dev.id));
    g.appendChild(grp);
  }
}

function renderDeviceCards(ov) {
  const wrap = document.getElementById("device-cards");
  wrap.innerHTML = ov.devices
    .map((d) => {
      const sel = d.id === state.selectedDeviceId ? "selected" : "";
      const temp = d.last_temp_c !== null ? `${d.last_temp_c.toFixed(1)}°C` : "--";
      const hum = d.last_humidity_pct !== null ? `${d.last_humidity_pct.toFixed(0)}%` : "--";
      const bat = d.last_battery_pct !== null ? `${d.last_battery_pct}% (${d.last_battery_mv}mV)` : "--";
      return `
        <article class="device-card status-${escapeHtml(d.status_level)} ${sel}" data-card-id="${escapeHtml(d.id)}">
          <div class="device-card-head">
            <strong>${escapeHtml(d.room_label)}</strong>
            ${statusBadge(d.status_level)}
          </div>
          <div class="device-metrics">
            <span>🌡 ${temp}</span>
            <span>💧 ${hum}</span>
            <span>🔋 ${bat}</span>
            <span>📶 ${d.last_rssi_dbm ?? "--"} dBm</span>
          </div>
        </article>
      `;
    })
    .join("");

  wrap.querySelectorAll("[data-card-id]").forEach((el) => {
    el.addEventListener("click", () => selectDevice(el.getAttribute("data-card-id")));
  });
}

function renderSparkline(rows) {
  if (!rows || rows.length < 2) {
    return `<p class="muted">暂无足够历史采样点</p>`;
  }
  const ordered = [...rows].reverse();
  const temps = ordered.map((r) => r.temp_c);
  const minT = Math.min(...temps, 0);
  const maxT = Math.max(...temps, minT + 5);
  const span = Math.max(0.5, maxT - minT);
  const w = 320;
  const h = 72;
  const pts = ordered
    .map((r, i) => {
      const x = 8 + (i / (ordered.length - 1)) * (w - 16);
      const y = h - 10 - ((r.temp_c - minT) / span) * (h - 20);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
  const freezeY = h - 10 - ((3.0 - minT) / span) * (h - 20);
  const showFreezeLine = freezeY >= 4 && freezeY <= h - 4;
  return `
    <div class="sparkline-box">
      <div style="display:flex;justify-content:space-between;font-size:0.75rem;color:#64748b;margin-bottom:4px">
        <span>近期温度趋势 (${ordered.length} 次上报)</span>
        <span>${minT.toFixed(1)}°C ~ ${maxT.toFixed(1)}°C</span>
      </div>
      <svg viewBox="0 0 ${w} ${h}" width="100%" height="${h}">
        ${showFreezeLine ? `<line x1="0" y1="${freezeY.toFixed(1)}" x2="${w}" y2="${freezeY.toFixed(1)}" stroke="#0284c7" stroke-dasharray="4,3" stroke-width="1"/>` : ""}
        <polyline fill="none" stroke="#0ea5a4" stroke-width="2.5" points="${pts}" />
      </svg>
    </div>
  `;
}

function renderInspector() {
  const ov = state.overview;
  const dev = ov?.devices.find((d) => d.id === state.selectedDeviceId);
  const body = document.getElementById("inspector-body");
  if (!dev) {
    body.innerHTML = `<p class="muted">点击左侧平面图或卡片查看探头实时参数。</p>`;
    return;
  }
  document.getElementById("inspector-title").textContent = `${dev.room_label}`;
  const mutedText =
    dev.muted_until && dev.muted_until > Math.floor(Date.now() / 1000)
      ? `静音至 ${fmtTime(dev.muted_until)}`
      : "未静音（声光报警启用）";

  body.innerHTML = `
    <div class="inspector-kv">
      <div class="kv-item"><span>设备 ID / 固件</span><strong>${escapeHtml(dev.id)} · ${escapeHtml(dev.fw_version)}</strong></div>
      <div class="kv-item"><span>当前状态 / 漏水来源</span><strong>${escapeHtml(dev.status_level.toUpperCase())} (${escapeHtml(dev.leak_source)})</strong></div>
      <div class="kv-item"><span>温度 / 防冻阈值</span><strong>${dev.last_temp_c !== null ? dev.last_temp_c.toFixed(2) : "--"}°C (&lt;${dev.freeze_threshold_c}°C)</strong></div>
      <div class="kv-item"><span>电池 (${escapeHtml(dev.battery_type)})</span><strong>${dev.last_battery_pct ?? "--"}% · ${dev.last_battery_mv ?? "--"} mV</strong></div>
      <div class="kv-item"><span>上次心跳上报</span><strong>${fmtTime(dev.last_seen_at)}</strong></div>
      <div class="kv-item"><span>蜂鸣器状态</span><strong>${escapeHtml(mutedText)}</strong></div>
    </div>
    ${renderSparkline(state.telemetry)}
  `;
}

function renderAlerts(ov) {
  const wrap = document.getElementById("alerts-list");
  if (!ov.alerts || ov.alerts.length === 0) {
    wrap.innerHTML = `<p class="muted">当前无历史或活跃告警，全屋水路状态良好。</p>`;
    return;
  }
  wrap.innerHTML = ov.alerts
    .slice(0, 20)
    .map((a) => {
      const badgeCls =
        a.status === "resolved"
          ? "badge-resolved"
          : a.alert_type === "LEAK"
            ? "badge-leak"
            : a.alert_type === "FREEZE"
              ? "badge-freeze"
              : "badge-warn";
      return `
        <article class="alert-item sev-${escapeHtml(a.severity)} st-${escapeHtml(a.status)}">
          <div class="alert-item-top">
            <div>
              <span class="badge ${badgeCls}">${escapeHtml(a.alert_type)}</span>
              <strong>${escapeHtml(a.device_id)}</strong>
            </div>
            <span class="muted">${fmtTime(a.triggered_at)} · ${escapeHtml(a.status)}</span>
          </div>
          <p class="alert-msg">${escapeHtml(a.message)}</p>
          ${
            a.status !== "resolved"
              ? `<div class="alert-actions">
                  ${a.status === "active" ? `<button class="btn btn-sm btn-secondary" data-ack="${a.id}" type="button">确认 (Ack)</button>` : ""}
                  <button class="btn btn-sm btn-ok" data-resolve="${a.id}" type="button">解除归档</button>
                </div>`
              : ""
          }
        </article>
      `;
    })
    .join("");

  wrap.querySelectorAll("[data-ack]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api(`/api/v1/alerts/${btn.getAttribute("data-ack")}/ack`, { method: "POST" });
      await refreshOverview();
    });
  });
  wrap.querySelectorAll("[data-resolve]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api(`/api/v1/alerts/${btn.getAttribute("data-resolve")}/resolve`, { method: "POST" });
      await refreshOverview();
    });
  });
}

function renderWebhooks(ov) {
  document.getElementById("webhook-count").textContent = String(ov.webhooks.length);
  const wWrap = document.getElementById("webhooks-list");
  if (ov.webhooks.length === 0) {
    wWrap.innerHTML = `<p class="muted">尚未配置外部推送通道。可在左侧添加飞书 / Telegram / Discord / Email Webhook。</p>`;
  } else {
    wWrap.innerHTML = ov.webhooks
      .map(
        (w) => `
      <div class="wh-row">
        <div>
          <strong>${escapeHtml(w.name)}</strong>
          <span class="badge badge-ok">${escapeHtml(w.provider)}</span>
          <div class="muted">${escapeHtml(w.url)}</div>
        </div>
        <div class="alert-actions">
          <button class="btn btn-sm btn-secondary" data-test-wh="${w.id}" type="button">测试推送</button>
          <button class="btn btn-sm btn-danger-outline" data-del-wh="${w.id}" type="button">删除</button>
        </div>
      </div>`
      )
      .join("");

    wWrap.querySelectorAll("[data-test-wh]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await api(`/api/v1/webhooks/${btn.getAttribute("data-test-wh")}/test`, { method: "POST" });
        await refreshOverview();
      });
    });
    wWrap.querySelectorAll("[data-del-wh]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await api(`/api/v1/webhooks/${btn.getAttribute("data-del-wh")}`, { method: "DELETE" });
        await refreshOverview();
      });
    });
  }

  const dWrap = document.getElementById("deliveries-list");
  if (!ov.deliveries || ov.deliveries.length === 0) {
    dWrap.innerHTML = `<p class="muted">暂无 Webhook 投递记录。</p>`;
  } else {
    dWrap.innerHTML = ov.deliveries
      .slice(0, 8)
      .map(
        (d) => `
      <div class="del-row">
        <div>
          <span class="badge ${d.success ? "badge-ok" : "badge-leak"}">${d.success ? "OK" : "FAIL"} ${d.status_code}</span>
          <strong>${escapeHtml(d.webhook_name || `#${d.webhook_id}`)}</strong> (${escapeHtml(d.provider)})
        </div>
        <span class="muted">${d.duration_ms}ms · ${fmtTime(d.created_at)}</span>
      </div>`
      )
      .join("");
  }
}

async function selectDevice(deviceId) {
  state.selectedDeviceId = deviceId;
  if (state.overview) {
    renderFloorplan(state.overview);
    renderDeviceCards(state.overview);
  }
  try {
    const res = await api(`/api/v1/devices/${encodeURIComponent(deviceId)}/telemetry`);
    state.telemetry = res.telemetry || [];
  } catch {
    state.telemetry = [];
  }
  renderInspector();
}

async function refreshOverview() {
  const ov = await api("/api/v1/overview");
  state.overview = ov;
  if (!state.selectedDeviceId && ov.devices.length > 0) {
    state.selectedDeviceId = ov.devices[0].id;
  }
  renderBanner(ov);
  renderKpis(ov);
  renderFloorplan(ov);
  renderDeviceCards(ov);
  renderAlerts(ov);
  renderWebhooks(ov);
  if (state.selectedDeviceId) {
    await selectDevice(state.selectedDeviceId);
  }
}

function bindEvents() {
  document.querySelectorAll("[data-drill]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const scenario = btn.getAttribute("data-drill");
      btn.disabled = true;
      try {
        await api("/api/v1/drill", { method: "POST", body: JSON.stringify({ scenario }) });
        await refreshOverview();
      } finally {
        btn.disabled = false;
      }
    });
  });

  document.getElementById("btn-mute-device").addEventListener("click", async () => {
    if (!state.selectedDeviceId) return;
    await api(`/api/v1/devices/${encodeURIComponent(state.selectedDeviceId)}/mute`, {
      method: "POST",
      body: JSON.stringify({ duration_sec: 900 }),
    });
    await refreshOverview();
  });

  document.getElementById("webhook-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const msg = document.getElementById("webhook-form-msg");
    msg.className = "form-msg";
    msg.textContent = "";
    const fd = new FormData(form);
    let config = {};
    const rawCfg = String(fd.get("config_text") || "").trim();
    if (rawCfg) {
      try {
        config = JSON.parse(rawCfg);
      } catch {
        msg.className = "form-msg err";
        msg.textContent = "附加参数必须为合法 JSON";
        return;
      }
    }
    try {
      await api("/api/v1/webhooks", {
        method: "POST",
        body: JSON.stringify({
          name: fd.get("name"),
          provider: fd.get("provider"),
          url: fd.get("url"),
          config,
        }),
      });
      form.reset();
      msg.textContent = "通道已保存";
      await refreshOverview();
    } catch (err) {
      msg.className = "form-msg err";
      msg.textContent = err.message;
    }
  });

  const modal = document.getElementById("device-modal");
  document.getElementById("btn-open-device-modal").addEventListener("click", () => {
    document.getElementById("device-secret-box").classList.add("hidden");
    modal.classList.remove("hidden");
  });
  document.getElementById("btn-close-device-modal").addEventListener("click", () => {
    modal.classList.add("hidden");
  });

  document.getElementById("device-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const fd = new FormData(form);
    const box = document.getElementById("device-secret-box");
    try {
      const res = await api("/api/v1/devices", {
        method: "POST",
        body: JSON.stringify({
          id: fd.get("id"),
          name: fd.get("room_label"),
          room_label: fd.get("room_label"),
          zone: "custom",
          battery_type: fd.get("battery_type"),
          freeze_threshold_c: Number(fd.get("freeze_threshold_c")),
          x_pct: Number(fd.get("x_pct")),
          y_pct: Number(fd.get("y_pct")),
        }),
      });
      box.classList.remove("hidden");
      box.textContent = `创建成功！请一次性保存设备 HMAC 密钥至 ESP-IDF menuconfig：\nCONFIG_AQUAGUARD_DEVICE_SECRET="${res.device.device_secret}"`;
      form.reset();
      await refreshOverview();
    } catch (err) {
      box.classList.remove("hidden");
      box.textContent = `创建失败：${err.message}`;
    }
  });
}

function connectSSE() {
  const badge = document.getElementById("sse-badge");
  const es = new EventSource("/api/v1/events");
  es.addEventListener("overview", (ev) => {
    try {
      const ov = JSON.parse(ev.data);
      state.overview = ov;
      renderBanner(ov);
      renderKpis(ov);
      renderFloorplan(ov);
      renderDeviceCards(ov);
      renderAlerts(ov);
      renderWebhooks(ov);
      renderInspector();
    } catch {
      // ignore malformed frame
    }
  });
  es.onerror = () => {
    badge.innerHTML = `<span class="dot" style="background:#f59e0b"></span> 重连中...`;
  };
  es.onopen = () => {
    badge.innerHTML = `<span class="dot"></span> 实时守护中`;
  };
}

bindEvents();
await refreshOverview();
connectSSE();
