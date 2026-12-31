interface QuotePayload {
  hour: number;
  minute: number;
  lang: "en" | "zh";
  font_size: "small" | "medium" | "large";
  pack_id: string;
  pack_name: string;
  match_type: string;
  quote: {
    hour: number;
    minute: number;
    time_phrase: string;
    quote: string;
    title: string;
    author: string;
  };
}

interface PackSummary {
  pack_id: string;
  pack_name: string;
  lang: "en" | "zh";
  builtin: boolean;
  enabled: boolean;
  quote_count: number;
  sample_times: string[];
}

const $ = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;

let toastTimer: number | undefined;
function showToast(msg: string, kind: "ok" | "error" | "info" = "ok"): void {
  const el = $<HTMLDivElement>("toast");
  el.textContent = msg;
  el.className = `toast ${kind === "info" ? "" : kind}`;
  el.hidden = false;
  if (toastTimer) window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => { el.hidden = true; }, 4000);
}

function drawEpdCanvas(data: QuotePayload, batteryPct: number, wifiOk: boolean): void {
  const canvas = $<HTMLCanvasElement>("epd-canvas");
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const W = 400;
  const H = 300;
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = "#111111";
  ctx.fillStyle = "#111111";

  // Book page frame
  ctx.lineWidth = 1;
  ctx.strokeRect(8.5, 8.5, W - 17, H - 17);

  // Top-left lang & font tag
  ctx.font = "11px sans-serif";
  ctx.textAlign = "left";
  ctx.fillText(`${data.lang.toUpperCase()} · ${data.font_size[0].toUpperCase()}`, 16, 23);

  // Top-right battery & WiFi
  ctx.strokeRect(360.5, 14.5, 22, 10);
  ctx.fillRect(382, 17, 2, 5);
  const bw = Math.max(1, Math.round((18 * batteryPct) / 100));
  ctx.fillRect(362, 16, bw, 7);
  if (wifiOk) {
    ctx.beginPath();
    ctx.arc(348, 23, 2, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(348, 23, 6, Math.PI * 1.25, Math.PI * 1.75);
    ctx.stroke();
  }

  // Time header
  const hh = String(data.hour).padStart(2, "0");
  const mm = String(data.minute).padStart(2, "0");
  const timeStr = `${hh}:${mm}`;
  ctx.font = "46px Georgia, 'Noto Serif CJK SC', serif";
  ctx.textAlign = "center";
  ctx.fillText(timeStr, W / 2, 66);

  // Ornamental divider
  ctx.beginPath();
  ctx.moveTo(92, 84);
  ctx.lineTo(192, 84);
  ctx.moveTo(208, 84);
  ctx.lineTo(308, 84);
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(200, 81);
  ctx.lineTo(203, 84);
  ctx.lineTo(200, 87);
  ctx.lineTo(197, 84);
  ctx.closePath();
  ctx.fill();

  // Tokenize quote with highlight
  const qText = data.quote.quote;
  const tp = data.quote.time_phrase || "";
  const hlStart = tp ? qText.toLowerCase().indexOf(tp.toLowerCase()) : -1;
  const hlEnd = hlStart >= 0 ? hlStart + tp.length : -1;

  interface Tok { text: string; hl: boolean; }
  const tokens: Tok[] = [];
  let buf = "";
  let bufHl = false;
  const flush = () => { if (buf) { tokens.push({ text: buf, hl: bufHl }); buf = ""; } };
  for (let i = 0; i < qText.length; i++) {
    const ch = qText[i];
    const isHl = i >= hlStart && i < hlEnd;
    const isCjk = /[　-鿿＀-￯]/.test(ch);
    if (isCjk || ch === " ") {
      flush();
      tokens.push({ text: ch, hl: isHl });
    } else {
      if (buf && isHl !== bufHl) flush();
      bufHl = isHl;
      buf += ch;
    }
  }
  flush();

  const presetPx = data.font_size === "large" ? 21 : data.font_size === "small" ? 15 : 18;
  const maxW = 342;
  const maxH = 136;
  let pt = presetPx;
  let lines: Array<Array<{ text: string; hl: boolean; w: number }>> = [];
  let lineH = Math.round(pt * 1.48);

  for (; pt >= 12; pt--) {
    const family = data.lang === "zh" ? "'Noto Serif CJK SC', Georgia, serif" : "Georgia, serif";
    const curLines: typeof lines = [];
    let cur: Array<{ text: string; hl: boolean; w: number }> = [];
    let cw = 0;
    for (const tok of tokens) {
      if (tok.text === " " && cur.length === 0) continue;
      ctx.font = `${tok.hl ? "700" : "400"} ${pt}px ${family}`;
      const tw = ctx.measureText(tok.text).width;
      if (cur.length > 0 && cw + tw > maxW) {
        while (cur.length > 0 && cur[cur.length - 1].text === " ") cur.pop();
        curLines.push(cur);
        cur = [];
        cw = 0;
        if (tok.text === " ") continue;
      }
      cur.push({ text: tok.text, hl: tok.hl, w: tw });
      cw += tw;
    }
    if (cur.length > 0) curLines.push(cur);
    lineH = Math.round(pt * 1.48);
    if (curLines.length * lineH <= maxH || pt === 12) {
      lines = curLines;
      break;
    }
  }

  const family = data.lang === "zh" ? "'Noto Serif CJK SC', Georgia, serif" : "Georgia, serif";
  const totalH = lines.length * lineH;
  const startY = 100 + Math.max(0, Math.floor((maxH - totalH) / 2)) + pt;

  ctx.textAlign = "left";
  lines.forEach((line, idx) => {
    const rw = line.reduce((acc, t) => acc + t.w, 0);
    let x = Math.round((W - rw) / 2);
    const y = startY + idx * lineH;
    for (const t of line) {
      ctx.font = `${t.hl ? "700" : "400"} ${pt}px ${family}`;
      if (t.hl) {
        ctx.fillStyle = "#111111";
        ctx.fillRect(x - 1, y - pt + 2, t.w + 2, pt + 5);
        ctx.fillStyle = "#ffffff";
        ctx.fillText(t.text, x, y);
        ctx.fillStyle = "#111111";
      } else {
        ctx.fillStyle = "#111111";
        ctx.fillText(t.text, x, y);
      }
      x += t.w;
    }
  });

  // Footer
  ctx.beginPath();
  ctx.moveTo(160, 246);
  ctx.lineTo(240, 246);
  ctx.stroke();

  ctx.textAlign = "center";
  ctx.fillStyle = "#111111";
  ctx.font = "600 12px sans-serif";
  const authorDisp = data.lang === "zh" ? data.quote.author : data.quote.author.toUpperCase();
  ctx.fillText(authorDisp, W / 2, 263);
  ctx.font = data.lang === "zh" ? "13px 'Noto Serif CJK SC', serif" : "italic 13px Georgia, serif";
  const titleDisp = data.lang === "zh" ? `《${data.quote.title}》` : data.quote.title;
  ctx.fillText(titleDisp, W / 2, 281);
}

let currentBattery = 86;
let currentWifiOk = false;

async function refreshPreview(): Promise<void> {
  const timeVal = $<HTMLInputElement>("input-time").value || "12:00";
  const [hStr, mStr] = timeVal.split(":");
  const lang = $<HTMLSelectElement>("set-lang").value;
  const resp = await fetch(`/api/quotes/preview?hour=${Number(hStr)}&minute=${Number(mStr)}&lang=${lang}`);
  const data = (await resp.json()) as QuotePayload;
  drawEpdCanvas(data, currentBattery, currentWifiOk);
  $<HTMLParagraphElement>("quote-source-meta").textContent =
    `当前命中：${data.pack_name} · 匹配类型：${data.match_type} · 高亮词：「${data.quote.time_phrase}」`;
}

async function loadPacks(): Promise<void> {
  const resp = await fetch("/api/quotes/packs");
  const { packs } = (await resp.json()) as { packs: PackSummary[] };
  const container = $<HTMLDivElement>("packs-list");
  container.innerHTML = "";
  for (const p of packs) {
    const row = document.createElement("div");
    row.className = "pack-row";
    row.dataset.packId = p.pack_id;

    const info = document.createElement("div");
    const title = document.createElement("strong");
    title.textContent = `${p.pack_name} (${p.lang.toUpperCase()})`;
    const meta = document.createElement("small");
    meta.textContent = `${p.builtin ? "内置公版库" : "用户自定义包"} · ${p.quote_count} 条名句 · 示例时刻 ${p.sample_times.join(", ")}`;
    info.append(title, meta);
    row.appendChild(info);

    if (!p.builtin) {
      const delBtn = document.createElement("button");
      delBtn.className = "btn btn-danger";
      delBtn.type = "button";
      delBtn.textContent = "删除";
      delBtn.addEventListener("click", async () => {
        const dr = await fetch(`/api/quotes/packs/${encodeURIComponent(p.pack_id)}`, { method: "DELETE" });
        const dj = await dr.json();
        if (dj.ok) {
          showToast(`已删除名句包：${p.pack_name}`, "ok");
          await loadPacks();
          await refreshPreview();
        }
      });
      row.appendChild(delBtn);
    }
    container.appendChild(row);
  }
}

async function loadStatus(): Promise<void> {
  const resp = await fetch("/api/status");
  const st = await resp.json();
  currentBattery = st.battery_pct;
  currentWifiOk = st.wifi.connected;

  $<HTMLSpanElement>("pill-battery").textContent = `🔋 ${st.battery_pct}% (${(st.battery_mv / 1000).toFixed(2)}V)`;
  $<HTMLSpanElement>("pill-runtime").textContent = `⏳ 预计续航 ${st.estimated_days} 天`;
  $<HTMLSpanElement>("pill-wifi").textContent = st.wifi.connected
    ? `Wi-Fi: ${st.wifi.ssid}`
    : `AP 配网模式 (${st.wifi.ssid})`;

  $<HTMLInputElement>("wifi-ssid").value = st.wifi.connected ? st.wifi.ssid : "";
  $<HTMLInputElement>("wifi-ntp").value = st.wifi.ntp_server;
  $<HTMLSelectElement>("wifi-tz").value = st.wifi.timezone;
  $<HTMLSelectElement>("set-lang").value = st.settings.lang;
  $<HTMLSelectElement>("set-font").value = st.settings.font_size;
  $<HTMLInputElement>("set-full-every").value = String(st.settings.full_refresh_every);
  $<HTMLInputElement>("set-quiet").checked = Boolean(st.settings.quiet_hours_enabled);

  await refreshPreview();
}

function bindEvents(): void {
  $<HTMLInputElement>("input-time").addEventListener("change", () => { void refreshPreview(); });

  document.querySelectorAll<HTMLButtonElement>(".quick-times .chip").forEach((btn) => {
    btn.addEventListener("click", () => {
      const t = btn.dataset.time;
      if (t) {
        $<HTMLInputElement>("input-time").value = t;
        void refreshPreview();
      }
    });
  });

  $<HTMLButtonElement>("btn-refresh").addEventListener("click", async () => {
    const r = await fetch("/api/refresh", { method: "POST" });
    const j = await r.json();
    showToast(`已触发全刷波形清残影（累计第 ${j.refresh_count} 次）`, "ok");
  });

  $<HTMLButtonElement>("btn-scan-wifi").addEventListener("click", async () => {
    const r = await fetch("/api/wifi/scan");
    const { networks } = await r.json();
    const list = $<HTMLDivElement>("wifi-scan-list");
    list.innerHTML = "";
    list.hidden = false;
    for (const net of networks) {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "chip";
      chip.textContent = `${net.ssid} (${net.rssi} dBm)`;
      chip.addEventListener("click", () => {
        $<HTMLInputElement>("wifi-ssid").value = net.ssid;
      });
      list.appendChild(chip);
    }
  });

  $<HTMLFormElement>("wifi-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      ssid: $<HTMLInputElement>("wifi-ssid").value,
      password: $<HTMLInputElement>("wifi-pass").value,
      ntp_server: $<HTMLInputElement>("wifi-ntp").value,
      timezone: $<HTMLSelectElement>("wifi-tz").value,
    };
    const r = await fetch("/api/wifi/config", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const j = await r.json();
    if (!r.ok) {
      showToast(j.error || "Wi-Fi 保存失败", "error");
      return;
    }
    showToast(`已连接 ${j.wifi.ssid} 并完成 NTP 校时`, "ok");
    await loadStatus();
  });

  $<HTMLFormElement>("settings-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      lang: $<HTMLSelectElement>("set-lang").value,
      font_size: $<HTMLSelectElement>("set-font").value,
      full_refresh_every: Number($<HTMLInputElement>("set-full-every").value),
      quiet_hours_enabled: $<HTMLInputElement>("set-quiet").checked,
    };
    const r = await fetch("/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const j = await r.json();
    if (!r.ok) {
      showToast(j.error || "设置保存失败", "error");
      return;
    }
    showToast(`显示设置已更新 · 预计续航 ${j.estimated_days} 天`, "ok");
    await loadStatus();
  });

  $<HTMLButtonElement>("btn-load-sample").addEventListener("click", async () => {
    const r = await fetch("/api/quotes/sample");
    const j = await r.json();
    $<HTMLTextAreaElement>("pack-json").value = JSON.stringify(j, null, 2);
    showToast("已载入示例家庭语录 JSON，点击上传即可生效", "info");
  });

  $<HTMLInputElement>("pack-file").addEventListener("change", async () => {
    const f = $<HTMLInputElement>("pack-file").files?.[0];
    if (!f) return;
    $<HTMLTextAreaElement>("pack-json").value = await f.text();
  });

  $<HTMLFormElement>("upload-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const raw = $<HTMLTextAreaElement>("pack-json").value.trim();
    if (!raw) {
      showToast("请先选择或粘贴 JSON 名句包", "error");
      return;
    }
    try {
      JSON.parse(raw);
    } catch {
      showToast("JSON 格式错误，请检查括号与引号后重试", "error");
      return;
    }
    const r = await fetch("/api/quotes/upload", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: raw,
    });
    const j = await r.json();
    if (!r.ok) {
      showToast(`校验失败：${j.error}`, "error");
      return;
    }
    showToast(`上传成功：${j.pack_id}（${j.quote_count} 条名句）`, "ok");
    await loadPacks();
    await refreshPreview();
  });
}

bindEvents();
void loadStatus();
void loadPacks();
