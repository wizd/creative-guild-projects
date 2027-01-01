const I18N = {
  zh: {
    subtitle: "自托管 4 路 DC / USB-PD 电量计量与规则引擎 · SELV 5–24V",
    demoLive: "实时模拟运行中",
    kpiTotalPower: "当前总功率",
    kpiTodayEnergy: "今日用电与分时电费",
    kpiMonthEnergy: "近 30 天累计估算",
    kpiSafety: "保护与告警状态",
    channelsTitle: "4 通道实时开关与电量监测",
    channelsNote: "支持软启动、过流瞬断与 <0.5W 持续 10 分钟待机自动断电",
    reportTitle: "能耗报表与分时电费统计",
    rangeDay: "日 (24h)",
    rangeWeek: "周 (7d)",
    rangeMonth: "月 (30d)",
    viewChart: "图表",
    viewTable: "数据表",
    colBucket: "时段",
    colTotal: "合计 (kWh)",
    colCost: "电费",
    liveChartTitle: "60 秒实时功率曲线",
    liveChartSub: "4 通道独立功率 (W) · 1 Hz SSE 推送",
    tabSchedules: "Cron 定时计划",
    tabAlerts: "功率告警与日志",
    tabTariff: "分时电价设置",
    tabHa: "MQTT / Home Assistant",
    addSchedule: "添加定时规则",
    autoCutoff: "自动断电",
    addRule: "添加告警规则",
    rulesHeading: "已配置告警规则",
    eventsHeading: "实时告警事件日志",
    tariffMode: "计费模式",
    tariffCurrency: "币种",
    tariffPeak: "峰时电价 (09-12, 18-22)",
    tariffShoulder: "平时电价",
    tariffValley: "谷时电价 (23-07)",
    tariffFlat: "单一电价",
    saveTariff: "保存电价配置",
    savedOk: "已保存并重算报表",
    safetyFooter: "安全边界：仅限 SELV 5–24V DC / 合规 USB-PD 供电，严禁接入市电",
  },
  en: {
    subtitle: "Self-Hosted 4-Ch DC / USB-PD Energy Monitor & Rule Engine · SELV 5–24V",
    demoLive: "Live Demo Simulator",
    kpiTotalPower: "Total Strip Power",
    kpiTodayEnergy: "Today Energy & TOU Cost",
    kpiMonthEnergy: "30-Day Cumulative Est.",
    kpiSafety: "Safety & Alert Status",
    channelsTitle: "4-Channel Live Control & Metering",
    channelsNote: "Soft-start, instant OCP trip & <0.5W 10-min standby auto-cutoff",
    reportTitle: "Energy Consumption & TOU Cost",
    rangeDay: "Day (24h)",
    rangeWeek: "Week (7d)",
    rangeMonth: "Month (30d)",
    viewChart: "Chart",
    viewTable: "Table",
    colBucket: "Period",
    colTotal: "Total (kWh)",
    colCost: "Cost",
    liveChartTitle: "Live 60s Channel Power",
    liveChartSub: "Per-channel active power (W) · 1 Hz SSE stream",
    tabSchedules: "Cron Schedules",
    tabAlerts: "Power Alerts & Log",
    tabTariff: "TOU Tariff Config",
    tabHa: "MQTT / Home Assistant",
    addSchedule: "Add Schedule",
    autoCutoff: "Auto-Cutoff",
    addRule: "Add Alert Rule",
    rulesHeading: "Configured Alert Rules",
    eventsHeading: "Live Alert Event Log",
    tariffMode: "Billing Mode",
    tariffCurrency: "Currency",
    tariffPeak: "Peak Rate (09-12, 18-22)",
    tariffShoulder: "Shoulder Rate",
    tariffValley: "Valley Rate (23-07)",
    tariffFlat: "Flat Rate",
    saveTariff: "Save Tariff",
    savedOk: "Saved & recalculated",
    safetyFooter: "Safety: Isolated SELV 5–24V DC / negotiated USB-PD only. Never connect mains.",
  },
};

const SERIES_VARS = ["--series-1", "--series-2", "--series-3", "--series-4"];
const CH_CODES = ["PD 01", "PD 02", "DC 03", "DC 04"];

const state = {
  lang: "zh",
  theme: "light",
  range: "day",
  view: "chart",
  hiddenChannels: new Set(),
  overview: null,
  report: null,
  schedules: [],
  alertRules: [],
  alertEvents: [],
  liveHistory: [],
};

function cssVar(name) {
  return getComputedStyle(document.querySelector(".viz-root")).getPropertyValue(name).trim();
}

function seriesColor(idx) {
  return cssVar(SERIES_VARS[idx]);
}

function currencySymbol(code) {
  return code === "USD" ? "$" : "¥";
}

function applyI18n() {
  const dict = I18N[state.lang];
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (dict[key]) el.textContent = dict[key];
  });
  document.getElementById("btn-lang").textContent = state.lang === "zh" ? "EN" : "中文";
  document.getElementById("btn-theme").textContent = state.theme === "light" ? "Dark" : "Light";
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

function renderOverview() {
  const ov = state.overview;
  if (!ov) return;
  const sym = currencySymbol(ov.currency);
  const activeCount = ov.channels.filter((c) => c.is_on).length;

  document.getElementById("kpi-total-power").textContent = `${ov.total_power_w.toFixed(1)} W`;
  document.getElementById("kpi-power-meta").textContent =
    state.lang === "zh"
      ? `${activeCount}/4 路开启 · 板温 ${ov.board_temp_c.toFixed(1)} °C`
      : `${activeCount}/4 active · Board ${ov.board_temp_c.toFixed(1)} °C`;

  document.getElementById("kpi-today-energy").textContent = `${ov.today_kwh.toFixed(3)} kWh`;
  document.getElementById("kpi-today-cost").textContent =
    state.lang === "zh"
      ? `分时电费估算 ${sym}${ov.today_cost.toFixed(2)} (${ov.tariff.mode.toUpperCase()})`
      : `Est. ${sym}${ov.today_cost.toFixed(2)} (${ov.tariff.mode.toUpperCase()})`;

  document.getElementById("kpi-month-energy").textContent = `${ov.month_kwh.toFixed(2)} kWh`;
  document.getElementById("kpi-month-cost").textContent =
    state.lang === "zh"
      ? `月度预估电费 ${sym}${ov.month_cost.toFixed(2)}`
      : `30-day est. ${sym}${ov.month_cost.toFixed(2)}`;

  document.getElementById("kpi-alerts-count").textContent = String(ov.unacked_alerts);
  const faultCount = ov.channels.filter((c) => c.fault_state !== "NONE" && c.fault_state !== "STANDBY_CUTOFF").length;
  document.getElementById("kpi-safety-meta").textContent =
    state.lang === "zh"
      ? `${faultCount} 路过流/保护锁定 · 待机节能已启用`
      : `${faultCount} latched faults · Standby saver armed`;

  renderChannels(ov.channels);
}

function renderChannels(channels) {
  const grid = document.getElementById("channels-grid");
  grid.innerHTML = "";

  channels.forEach((ch, idx) => {
    const color = seriesColor(idx);
    const card = document.createElement("article");
    card.className = `ch-card${ch.is_on ? "" : " is-off"}`;
    card.dataset.channelId = String(ch.id);

    let statusDot = "var(--status-good)";
    let statusText = ch.is_on ? (state.lang === "zh" ? "正常供电" : "Active") : (state.lang === "zh" ? "已关闭" : "Off");
    if (!ch.is_on) statusDot = "var(--text-muted)";
    if (ch.fault_state === "STANDBY_CUTOFF") {
      statusDot = "var(--status-warning)";
      statusText = state.lang === "zh" ? "待机已切断" : "Standby Cut";
    } else if (ch.fault_state !== "NONE") {
      statusDot = "var(--status-critical)";
      statusText = `FAULT: ${ch.fault_state}`;
    } else if (ch.is_on && ch.standby_enabled && ch.power_w < ch.standby_threshold_w) {
      statusDot = "var(--status-warning)";
      const remain = Math.max(0, ch.standby_duration_sec - ch.standby_elapsed_sec);
      statusText =
        state.lang === "zh"
          ? `待机倒计时 ${Math.floor(remain / 60)}m${remain % 60}s`
          : `Standby ${Math.floor(remain / 60)}m${remain % 60}s`;
    }

    card.innerHTML = `
      <div class="ch-top">
        <div>
          <div class="ch-id-row">
            <span class="swatch" style="background:${color}"></span>
            <span class="ch-code">${ch.code}</span>
            <span class="port-tag">${ch.port_type}</span>
          </div>
          <div class="ch-device">${escapeHtml(ch.device_label)}</div>
        </div>
        <button class="power-toggle ${ch.is_on ? "on" : ""}" data-toggle-ch="${ch.id}" type="button" aria-pressed="${ch.is_on}">
          ${ch.is_on ? "ON" : "OFF"}
        </button>
      </div>
      <div class="ch-power-row">
        <div class="ch-watts">${ch.power_w.toFixed(2)}<span>W</span></div>
        <span class="badge-status"><span class="s-dot" style="background:${statusDot}"></span>${statusText}</span>
      </div>
      <div class="ch-metrics">
        <div class="metric-cell"><div class="m-k">Voltage</div><div class="m-v">${ch.voltage_v.toFixed(2)} V</div></div>
        <div class="metric-cell"><div class="m-k">Current</div><div class="m-v">${ch.current_a.toFixed(2)} A</div></div>
        <div class="metric-cell"><div class="m-k">Today</div><div class="m-v">${ch.today_wh.toFixed(1)} Wh</div></div>
      </div>
      <div class="ch-footer">
        <span>OCP ≤ ${ch.max_current_a.toFixed(1)}A</span>
        <span>${ch.standby_enabled ? `Standby <${ch.standby_threshold_w}W` : "Always-On"}</span>
      </div>
    `;
    grid.appendChild(card);
  });

  grid.querySelectorAll("[data-toggle-ch]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = Number(btn.getAttribute("data-toggle-ch"));
      const cur = state.overview.channels.find((c) => c.id === id);
      if (!cur) return;
      await api(`/api/channels/${id}/toggle`, {
        method: "POST",
        body: JSON.stringify({ is_on: !cur.is_on, clear_fault: cur.fault_state !== "NONE" }),
      });
      await loadOverview();
    });
  });
}

function renderLegend(containerId, onToggle) {
  const el = document.getElementById(containerId);
  el.innerHTML = "";
  const channels = state.overview?.channels || [];
  CH_CODES.forEach((code, idx) => {
    const label = channels[idx]?.device_label ? `${code} · ${channels[idx].device_label}` : code;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `legend-item${state.hiddenChannels.has(idx) ? " dimmed" : ""}`;
    btn.innerHTML = `<span class="swatch" style="background:${seriesColor(idx)}"></span><span>${escapeHtml(label)}</span>`;
    if (onToggle) {
      btn.addEventListener("click", () => {
        if (state.hiddenChannels.has(idx)) state.hiddenChannels.delete(idx);
        else if (state.hiddenChannels.size < 3) state.hiddenChannels.add(idx);
        onToggle();
      });
    }
    el.appendChild(btn);
  });
}

function renderReportChart() {
  const rep = state.report;
  if (!rep) return;
  const sym = currencySymbol(rep.currency);
  document.getElementById("report-summary").textContent =
    state.lang === "zh"
      ? `总计 ${rep.total_kwh.toFixed(3)} kWh · 估算电费 ${sym}${rep.total_cost.toFixed(2)}（峰 ${rep.peak_kwh.toFixed(2)} / 平 ${rep.shoulder_kwh.toFixed(2)} / 谷 ${rep.valley_kwh.toFixed(2)} kWh）`
      : `Total ${rep.total_kwh.toFixed(3)} kWh · Est. ${sym}${rep.total_cost.toFixed(2)} (Peak ${rep.peak_kwh.toFixed(2)} / Shldr ${rep.shoulder_kwh.toFixed(2)} / Valley ${rep.valley_kwh.toFixed(2)} kWh)`;

  renderLegend("report-legend", () => renderReportChart());

  // Render accessible data table
  const tbody = document.getElementById("report-table-body");
  tbody.innerHTML = rep.buckets
    .map(
      (b) => `<tr>
      <td>${b.label}</td>
      <td>${b.ch1_kwh.toFixed(4)}</td>
      <td>${b.ch2_kwh.toFixed(4)}</td>
      <td>${b.ch3_kwh.toFixed(4)}</td>
      <td>${b.ch4_kwh.toFixed(4)}</td>
      <td><strong>${b.total_kwh.toFixed(4)}</strong></td>
      <td>${sym}${b.cost.toFixed(3)}</td>
    </tr>`
    )
    .join("");

  const svg = document.getElementById("report-svg");
  const W = 760;
  const H = 280;
  const pad = { top: 18, right: 16, bottom: 36, left: 54 };
  const plotW = W - pad.left - pad.right;
  const plotH = H - pad.top - pad.bottom;

  const buckets = rep.buckets;
  const visibleTotals = buckets.map((b) => {
    const vals = [b.ch1_kwh, b.ch2_kwh, b.ch3_kwh, b.ch4_kwh];
    return vals.reduce((s, v, idx) => (state.hiddenChannels.has(idx) ? s : s + v), 0);
  });
  const maxVal = Math.max(0.05, ...visibleTotals) * 1.12;

  const gridInk = cssVar("--gridline");
  const baseInk = cssVar("--baseline");
  const mutedInk = cssVar("--text-muted");
  const surface = cssVar("--surface-1");

  let html = "";
  const ticks = 4;
  for (let i = 0; i <= ticks; i++) {
    const val = (maxVal / ticks) * i;
    const y = pad.top + plotH - (val / maxVal) * plotH;
    html += `<line x1="${pad.left}" y1="${y.toFixed(1)}" x2="${W - pad.right}" y2="${y.toFixed(1)}" stroke="${i === 0 ? baseInk : gridInk}" stroke-width="1" />`;
    html += `<text x="${pad.left - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" fill="${mutedInk}" font-size="11" style="font-variant-numeric:tabular-nums">${val.toFixed(val < 0.2 ? 3 : 2)}</text>`;
  }
  html += `<text x="12" y="${pad.top + plotH / 2}" transform="rotate(-90 12 ${pad.top + plotH / 2})" text-anchor="middle" fill="${mutedInk}" font-size="11">kWh</text>`;

  const stepW = plotW / Math.max(1, buckets.length);
  const barW = Math.max(6, Math.min(34, stepW * 0.64));
  const labelEvery = buckets.length > 20 ? 4 : buckets.length > 12 ? 3 : 1;

  buckets.forEach((b, bIdx) => {
    const cx = pad.left + bIdx * stepW + stepW / 2;
    const x = cx - barW / 2;
    const vals = [b.ch1_kwh, b.ch2_kwh, b.ch3_kwh, b.ch4_kwh];
    const activeSegs = vals
      .map((v, idx) => ({ v, idx }))
      .filter((item) => !state.hiddenChannels.has(item.idx) && item.v > 0);

    let yCursor = pad.top + plotH;
    activeSegs.forEach((seg, sPos) => {
      const segH = (seg.v / maxVal) * plotH;
      const gap = sPos > 0 ? 2 : 0; // 2px surface gap between stacked segments
      const drawH = Math.max(1.5, segH - gap);
      const yTop = yCursor - drawH;
      const isTop = sPos === activeSegs.length - 1;
      const rx = isTop ? Math.min(4, barW / 2, drawH / 2) : 0;
      const col = seriesColor(seg.idx);
      if (isTop && rx > 0) {
        html += `<path d="${roundedTopRectPath(x, yTop, barW, drawH, rx)}" fill="${col}" />`;
      } else {
        html += `<rect x="${x.toFixed(1)}" y="${yTop.toFixed(1)}" width="${barW.toFixed(1)}" height="${drawH.toFixed(1)}" fill="${col}" />`;
      }
      if (gap > 0) {
        html += `<rect x="${x.toFixed(1)}" y="${(yCursor - gap).toFixed(1)}" width="${barW.toFixed(1)}" height="${gap}" fill="${surface}" />`;
      }
      yCursor -= segH;
    });

    if (bIdx % labelEvery === 0 || bIdx === buckets.length - 1) {
      html += `<text x="${cx.toFixed(1)}" y="${H - 12}" text-anchor="middle" fill="${mutedInk}" font-size="11">${b.label}</text>`;
    }

    // Invisible wide hover hit target
    html += `<rect class="bar-hit" data-bidx="${bIdx}" x="${(pad.left + bIdx * stepW).toFixed(1)}" y="${pad.top}" width="${stepW.toFixed(1)}" height="${plotH}" fill="transparent" style="cursor:pointer" />`;
  });

  svg.innerHTML = html;

  const tooltip = document.getElementById("report-tooltip");
  const wrap = document.getElementById("report-chart-wrap");
  svg.querySelectorAll(".bar-hit").forEach((rect) => {
    rect.addEventListener("mouseenter", (ev) => {
      const idx = Number(rect.getAttribute("data-bidx"));
      const b = buckets[idx];
      const vals = [b.ch1_kwh, b.ch2_kwh, b.ch3_kwh, b.ch4_kwh];
      tooltip.innerHTML = `
        <div class="tooltip-title">${b.label} · ${sym}${b.cost.toFixed(3)}</div>
        ${CH_CODES.map(
          (code, i) => `<div class="tooltip-row"><span class="lhs"><span class="swatch" style="background:${seriesColor(i)}"></span>${code}</span><strong>${vals[i].toFixed(4)} kWh</strong></div>`
        ).join("")}
        <div class="tooltip-row" style="border-top:1px solid var(--gridline);padding-top:4px;margin-top:4px">
          <span class="lhs">Total</span><strong>${b.total_kwh.toFixed(4)} kWh</strong>
        </div>
      `;
      tooltip.classList.remove("hidden");
      positionTooltip(tooltip, wrap, ev);
    });
    rect.addEventListener("mousemove", (ev) => positionTooltip(tooltip, wrap, ev));
    rect.addEventListener("mouseleave", () => tooltip.classList.add("hidden"));
  });
}

function roundedTopRectPath(x, y, w, h, r) {
  const rr = Math.min(r, w / 2, h);
  return `M${x.toFixed(1)},${(y + h).toFixed(1)} L${x.toFixed(1)},${(y + rr).toFixed(1)} Q${x.toFixed(1)},${y.toFixed(1)} ${(x + rr).toFixed(1)},${y.toFixed(1)} L${(x + w - rr).toFixed(1)},${y.toFixed(1)} Q${(x + w).toFixed(1)},${y.toFixed(1)} ${(x + w).toFixed(1)},${(y + rr).toFixed(1)} L${(x + w).toFixed(1)},${(y + h).toFixed(1)} Z`;
}

function renderLiveChart() {
  const pts = state.liveHistory;
  if (!pts || pts.length < 2) return;
  renderLegend("live-legend", null);

  const svg = document.getElementById("live-svg");
  const W = 520;
  const H = 280;
  const pad = { top: 18, right: 24, bottom: 36, left: 46 };
  const plotW = W - pad.left - pad.right;
  const plotH = H - pad.top - pad.bottom;

  const maxW = Math.max(25, ...pts.map((p) => Math.max(...p.ch_w, p.total_w))) * 1.1;
  const gridInk = cssVar("--gridline");
  const baseInk = cssVar("--baseline");
  const mutedInk = cssVar("--text-muted");

  let html = "";
  for (let i = 0; i <= 4; i++) {
    const val = (maxW / 4) * i;
    const y = pad.top + plotH - (val / maxW) * plotH;
    html += `<line x1="${pad.left}" y1="${y.toFixed(1)}" x2="${W - pad.right}" y2="${y.toFixed(1)}" stroke="${i === 0 ? baseInk : gridInk}" stroke-width="1" />`;
    html += `<text x="${pad.left - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" fill="${mutedInk}" font-size="11" style="font-variant-numeric:tabular-nums">${val.toFixed(0)}W</text>`;
  }

  const xFor = (i) => pad.left + (i / (pts.length - 1)) * plotW;
  const yFor = (w) => pad.top + plotH - (w / maxW) * plotH;

  // Total power dashed reference line
  const totalPath = pts.map((p, i) => `${i === 0 ? "M" : "L"}${xFor(i).toFixed(1)},${yFor(p.total_w).toFixed(1)}`).join(" ");
  html += `<path d="${totalPath}" fill="none" stroke="${mutedInk}" stroke-width="1.5" stroke-dasharray="4 3" />`;

  // 4 channel lines (2px solid)
  for (let ch = 0; ch < 4; ch++) {
    const col = seriesColor(ch);
    const d = pts.map((p, i) => `${i === 0 ? "M" : "L"}${xFor(i).toFixed(1)},${yFor(p.ch_w[ch]).toFixed(1)}`).join(" ");
    html += `<path d="${d}" fill="none" stroke="${col}" stroke-width="2" stroke-linejoin="round" />`;
    const last = pts[pts.length - 1];
    html += `<circle cx="${xFor(pts.length - 1).toFixed(1)}" cy="${yFor(last.ch_w[ch]).toFixed(1)}" r="4" fill="${col}" stroke="${cssVar("--surface-1")}" stroke-width="2" />`;
  }

  // X axis labels (first=start, middle=middle, last=end to prevent right clipping)
  [
    [0, "start"],
    [Math.floor(pts.length / 2), "middle"],
    [pts.length - 1, "end"],
  ].forEach(([idx, anchor]) => {
    html += `<text x="${xFor(idx).toFixed(1)}" y="${H - 12}" text-anchor="${anchor}" fill="${mutedInk}" font-size="11" style="font-variant-numeric:tabular-nums">${pts[idx].label}</text>`;
  });

  // Crosshair hover overlay
  html += `<line id="live-crosshair" x1="0" y1="${pad.top}" x2="0" y2="${pad.top + plotH}" stroke="${baseInk}" stroke-width="1" stroke-dasharray="3 2" visibility="hidden" />`;
  html += `<rect id="live-hit" x="${pad.left}" y="${pad.top}" width="${plotW}" height="${plotH}" fill="transparent" style="cursor:crosshair" />`;

  svg.innerHTML = html;

  const hit = document.getElementById("live-hit");
  const crosshair = document.getElementById("live-crosshair");
  const tooltip = document.getElementById("live-tooltip");
  const wrap = document.getElementById("live-chart-wrap");

  hit.addEventListener("mousemove", (ev) => {
    const rect = svg.getBoundingClientRect();
    const relX = ((ev.clientX - rect.left) / rect.width) * W;
    const ratio = Math.max(0, Math.min(1, (relX - pad.left) / plotW));
    const idx = Math.round(ratio * (pts.length - 1));
    const p = pts[idx];
    const cx = xFor(idx);
    crosshair.setAttribute("x1", cx.toFixed(1));
    crosshair.setAttribute("x2", cx.toFixed(1));
    crosshair.setAttribute("visibility", "visible");
    tooltip.innerHTML = `
      <div class="tooltip-title">${p.label} · Total ${p.total_w.toFixed(1)} W</div>
      ${CH_CODES.map(
        (code, i) => `<div class="tooltip-row"><span class="lhs"><span class="swatch" style="background:${seriesColor(i)}"></span>${code}</span><strong>${p.ch_w[i].toFixed(2)} W</strong></div>`
      ).join("")}
    `;
    tooltip.classList.remove("hidden");
    positionTooltip(tooltip, wrap, ev);
  });
  hit.addEventListener("mouseleave", () => {
    crosshair.setAttribute("visibility", "hidden");
    tooltip.classList.add("hidden");
  });
}

function positionTooltip(tooltip, container, ev) {
  const rect = container.getBoundingClientRect();
  let left = ev.clientX - rect.left + 12;
  let top = ev.clientY - rect.top - 10;
  if (left + 190 > rect.width) left = Math.max(8, ev.clientX - rect.left - 190);
  if (top < 6) top = 6;
  tooltip.style.left = `${left}px`;
  tooltip.style.top = `${top}px`;
}

function renderSchedules() {
  const list = document.getElementById("schedules-list");
  if (!state.schedules.length) {
    list.innerHTML = `<div class="list-sub">No schedules yet.</div>`;
    return;
  }
  list.innerHTML = state.schedules
    .map(
      (s) => `<div class="list-row" data-sched-id="${s.id}">
        <div class="list-main">
          <div class="list-title">${escapeHtml(s.name)} <span class="port-tag">${CH_CODES[s.channel_id - 1]} → ${s.action}</span></div>
          <div class="list-sub">Cron: <code>${escapeHtml(s.cron_expr)}</code>${s.last_run_at ? ` · Last run: ${s.last_run_at.slice(11, 19)}` : ""}</div>
        </div>
        <div class="list-actions">
          <button class="btn btn-sm" data-sched-run="${s.id}" type="button">Run</button>
          <button class="btn btn-sm" data-sched-toggle="${s.id}" type="button">${s.enabled ? "Enabled" : "Paused"}</button>
          <button class="btn btn-sm" data-sched-del="${s.id}" type="button">Delete</button>
        </div>
      </div>`
    )
    .join("");

  list.querySelectorAll("[data-sched-run]").forEach((b) =>
    b.addEventListener("click", async () => {
      await api(`/api/schedules/${b.getAttribute("data-sched-run")}/run`, { method: "POST" });
      await Promise.all([loadOverview(), loadSchedules(), loadAlerts()]);
    })
  );
  list.querySelectorAll("[data-sched-toggle]").forEach((b) =>
    b.addEventListener("click", async () => {
      const id = Number(b.getAttribute("data-sched-toggle"));
      const cur = state.schedules.find((x) => x.id === id);
      await api(`/api/schedules/${id}`, { method: "PATCH", body: JSON.stringify({ enabled: !cur.enabled }) });
      await loadSchedules();
    })
  );
  list.querySelectorAll("[data-sched-del]").forEach((b) =>
    b.addEventListener("click", async () => {
      await api(`/api/schedules/${b.getAttribute("data-sched-del")}`, { method: "DELETE" });
      await loadSchedules();
    })
  );
}

function renderAlerts() {
  const rulesEl = document.getElementById("alert-rules-list");
  rulesEl.innerHTML = state.alertRules
    .map(
      (r) => `<div class="list-row" data-rule-id="${r.id}">
        <div class="list-main">
          <div class="list-title">${escapeHtml(r.name)}</div>
          <div class="list-sub">${r.channel_id === 0 ? "Total Strip" : CH_CODES[r.channel_id - 1]} · ${r.metric} ${r.operator === "gt" ? ">" : "<"} ${r.threshold_value}${r.auto_cutoff ? " · Auto-Cutoff" : ""}</div>
        </div>
        <div class="list-actions">
          <button class="btn btn-sm" data-rule-toggle="${r.id}" type="button">${r.enabled ? "Active" : "Muted"}</button>
          <button class="btn btn-sm" data-rule-del="${r.id}" type="button">Delete</button>
        </div>
      </div>`
    )
    .join("");

  rulesEl.querySelectorAll("[data-rule-toggle]").forEach((b) =>
    b.addEventListener("click", async () => {
      const id = Number(b.getAttribute("data-rule-toggle"));
      const cur = state.alertRules.find((x) => x.id === id);
      await api(`/api/alerts/rules/${id}`, { method: "PATCH", body: JSON.stringify({ enabled: !cur.enabled }) });
      await loadAlerts();
    })
  );
  rulesEl.querySelectorAll("[data-rule-del]").forEach((b) =>
    b.addEventListener("click", async () => {
      await api(`/api/alerts/rules/${b.getAttribute("data-rule-del")}`, { method: "DELETE" });
      await loadAlerts();
    })
  );

  const eventsEl = document.getElementById("alert-events-list");
  eventsEl.innerHTML = state.alertEvents
    .slice(0, 12)
    .map((e) => {
      const sevColor =
        e.severity === "critical"
          ? "var(--status-critical)"
          : e.severity === "warning"
            ? "var(--status-warning)"
            : "var(--status-good)";
      return `<div class="list-row">
        <div class="list-main">
          <div class="list-title"><span class="badge-status"><span class="s-dot" style="background:${sevColor}"></span>${e.severity.toUpperCase()}</span> ${escapeHtml(e.title)}</div>
          <div class="list-sub">${escapeHtml(e.message)}</div>
        </div>
        <div class="list-actions">
          ${e.acknowledged ? `<span class="list-sub">Ack</span>` : `<button class="btn btn-sm" data-ack="${e.id}" type="button">Ack</button>`}
        </div>
      </div>`;
    })
    .join("");

  eventsEl.querySelectorAll("[data-ack]").forEach((b) =>
    b.addEventListener("click", async () => {
      await api(`/api/alerts/events/${b.getAttribute("data-ack")}/ack`, { method: "POST" });
      await Promise.all([loadAlerts(), loadOverview()]);
    })
  );
}

function hydrateTariffForm(t) {
  document.getElementById("tariff-mode").value = t.mode;
  document.getElementById("tariff-currency").value = t.currency;
  document.getElementById("tariff-peak").value = String(t.peak_rate);
  document.getElementById("tariff-shoulder").value = String(t.shoulder_rate);
  document.getElementById("tariff-valley").value = String(t.valley_rate);
  document.getElementById("tariff-flat").value = String(t.flat_rate);
}

async function loadOverview() {
  state.overview = await api("/api/overview");
  state.liveHistory = state.overview.live_history || [];
  renderOverview();
  renderLiveChart();
  hydrateTariffForm(state.overview.tariff);
}

async function loadReport() {
  state.report = await api(`/api/reports?range=${state.range}`);
  renderReportChart();
}

async function loadSchedules() {
  const data = await api("/api/schedules");
  state.schedules = data.schedules;
  renderSchedules();
}

async function loadAlerts() {
  const [r, e] = await Promise.all([api("/api/alerts/rules"), api("/api/alerts/events")]);
  state.alertRules = r.rules;
  state.alertEvents = e.events;
  renderAlerts();
}

async function loadHaDiscovery() {
  const data = await api("/api/integrations/ha-discovery");
  document.getElementById("ha-meta").textContent = `Broker: ${data.mqtt_broker} · Device ID: ${data.device_id} · Entities: ${data.entities.length} (4 Switches + 16 Channel Sensors + 1 Total Power Sensor)`;
  document.getElementById("ha-json").textContent = JSON.stringify(data.entities.slice(0, 6), null, 2);
}

function connectSse() {
  const es = new EventSource("/api/events");
  es.onmessage = (ev) => {
    const snap = JSON.parse(ev.data);
    if (state.overview) {
      state.overview.channels = snap.channels;
      state.overview.total_power_w = snap.total_power_w;
      state.overview.board_temp_c = snap.board_temp_c;
      state.liveHistory = snap.live_history;
      renderOverview();
      renderLiveChart();
      if (snap.new_events && snap.new_events.length > 0) {
        loadAlerts();
      }
    }
  };
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function bindEvents() {
  document.getElementById("btn-lang").addEventListener("click", () => {
    state.lang = state.lang === "zh" ? "en" : "zh";
    applyI18n();
    renderOverview();
    renderReportChart();
  });

  document.getElementById("btn-theme").addEventListener("click", () => {
    state.theme = state.theme === "light" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", state.theme);
    applyI18n();
    renderOverview();
    renderReportChart();
    renderLiveChart();
  });

  document.querySelectorAll("[data-range]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      document.querySelectorAll("[data-range]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.range = btn.getAttribute("data-range");
      await loadReport();
    });
  });

  document.querySelectorAll("[data-view]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-view]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.view = btn.getAttribute("data-view");
      document.getElementById("report-chart-wrap").classList.toggle("hidden", state.view !== "chart");
      document.getElementById("report-table-wrap").classList.toggle("hidden", state.view !== "table");
    });
  });

  document.querySelectorAll("[data-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const tab = btn.getAttribute("data-tab");
      document.querySelectorAll("[data-tab]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      document.getElementById(`panel-${tab}`).classList.add("active");
    });
  });

  document.getElementById("form-schedule").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const errEl = document.getElementById("sched-error");
    errEl.classList.add("hidden");
    try {
      await api("/api/schedules", {
        method: "POST",
        body: JSON.stringify({
          name: document.getElementById("sched-name").value,
          channel_id: Number(document.getElementById("sched-channel").value),
          cron_expr: document.getElementById("sched-cron").value,
          action: document.getElementById("sched-action").value,
        }),
      });
      document.getElementById("sched-name").value = "";
      await loadSchedules();
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  });

  document.getElementById("form-alert-rule").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    await api("/api/alerts/rules", {
      method: "POST",
      body: JSON.stringify({
        name: document.getElementById("rule-name").value,
        channel_id: Number(document.getElementById("rule-channel").value),
        metric: document.getElementById("rule-metric").value,
        operator: document.getElementById("rule-op").value,
        threshold_value: Number(document.getElementById("rule-threshold").value),
        auto_cutoff: document.getElementById("rule-cutoff").checked,
      }),
    });
    document.getElementById("rule-name").value = "";
    await loadAlerts();
  });

  document.getElementById("form-tariff").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    await api("/api/tariff", {
      method: "PUT",
      body: JSON.stringify({
        mode: document.getElementById("tariff-mode").value,
        currency: document.getElementById("tariff-currency").value,
        peak_rate: Number(document.getElementById("tariff-peak").value),
        shoulder_rate: Number(document.getElementById("tariff-shoulder").value),
        valley_rate: Number(document.getElementById("tariff-valley").value),
        flat_rate: Number(document.getElementById("tariff-flat").value),
      }),
    });
    const hint = document.getElementById("tariff-saved");
    hint.classList.remove("hidden");
    setTimeout(() => hint.classList.add("hidden"), 2500);
    await Promise.all([loadOverview(), loadReport()]);
  });
}

async function init() {
  applyI18n();
  bindEvents();
  await Promise.all([loadOverview(), loadReport(), loadSchedules(), loadAlerts(), loadHaDiscovery()]);
  connectSse();
}

init().catch((err) => console.error("Init failed:", err));
