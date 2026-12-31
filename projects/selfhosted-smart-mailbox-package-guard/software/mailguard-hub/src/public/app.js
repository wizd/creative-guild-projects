// MailGuard Hub Interactive SPA (Vanilla ES Module, zero external runtime deps)
// Chart categorical palette validated via dataviz/scripts/validate_palette.js (ALL CHECKS PASS on #FCFBF7)
const CHART_PALETTE = ['#00897B', '#D8432E', '#3367D6', '#9A5B00'];

const I18N = {
  zh: {
    subtitle: '自托管智能信箱与快递传感枢纽 · Zero-Subscription Local Alert Hub',
    live: '实时同步',
    quickSim: '⚡ 一键模拟投递',
    addMailbox: '+ 新增信箱点',
    kpiMailboxes: '监控信箱点',
    kpiMailboxesSub: 'ESP-NOW / MQTT / HTTP',
    kpiRaised: '升旗待取件',
    kpiLowBat: '电池低电告警',
    kpiLowBatSub: '阈值 ≤ 2400 mV (2×AA)',
    kpiChannels: '已启用推送通道',
    dockTitle: '室内指示坞实时同步',
    flagAngle: '旗帜角度',
    ledState: '灯窗状态',
    dockResetBtn: '模拟顶键清零降旗',
    mailboxesHeading: '信箱与快递点管理',
    mailboxesSub: '实时追踪干簧管门磁、VL53L0X 激光测距与双节 AA 电池健康',
    timelineHeading: '投递与取件时间轴',
    timelineSub: '记录每一次开门、激光验证、降旗清零与低电心跳',
    allEvents: '全部事件',
    batteryHeading: '2×AA 电池电压走势 (mV)',
    batterySub: '单纵轴 2000–3300 mV · 虚线为 2400 mV 低电告警线',
    tableView: '数据表视图',
    chartView: '折线图视图',
    pushHeading: '多渠道推送测试器',
    pushSub: '支持通用 Webhook · Telegram · 飞书 (Feishu) · Discord 实时模板预览与触发',
    chanName: '通道名称',
    eventSample: '测试事件',
    targetUrl: '推送目标 URL',
    secretOpt: '签名密钥 (可选，接口返回脱敏)',
    previewPayload: '预览 JSON 报文',
    sendLiveTest: '发送实测推送',
    saveChannel: '保存为订阅通道',
    savedChannels: '已配置推送通道',
    recentLogs: '最近推送回执',
    addMailboxTitle: '新增信箱 / 快递监控点',
    mbName: '名称',
    mbDeviceId: '设备 ID (对应固件配置)',
    mbMode: '传感模式',
    mbLoc: '安装位置',
    mbEmptyDist: '空箱基准深度 (mm)',
    mbLowBat: '低电阈值 (mV)',
    cancel: '取消',
    create: '创建监控点',
  },
  en: {
    subtitle: 'Self-Hosted Smart Mailbox Sensor & Parcel Alert Hub',
    live: 'Live Sync',
    quickSim: '⚡ Simulate Delivery',
    addMailbox: '+ Add Mailbox',
    kpiMailboxes: 'Monitored Mailboxes',
    kpiMailboxesSub: 'ESP-NOW / MQTT / HTTP',
    kpiRaised: 'Flags Raised',
    kpiLowBat: 'Low Battery Alerts',
    kpiLowBatSub: 'Threshold ≤ 2400 mV (2×AA)',
    kpiChannels: 'Active Alert Channels',
    dockTitle: 'Indoor Dock Live Sync',
    flagAngle: 'Flag Angle',
    ledState: 'Diffuser LED',
    dockResetBtn: 'Press Top Reset Key',
    mailboxesHeading: 'Mailboxes & Parcel Drop Points',
    mailboxesSub: 'Reed switch wake, VL53L0X laser verification & 2×AA battery telemetry',
    timelineHeading: 'Delivery & Pickup Timeline',
    timelineSub: 'Chronological log of deliveries, pickups, resets and heartbeats',
    allEvents: 'All Events',
    batteryHeading: '2×AA Battery Voltage Trend (mV)',
    batterySub: 'Single Y-axis 2000–3300 mV · Dashed line = 2400 mV low-battery alert',
    tableView: 'Table View',
    chartView: 'Chart View',
    pushHeading: 'Multi-Channel Push Tester',
    pushSub: 'Generic Webhook · Telegram · Feishu (Lark) · Discord live preview & test sender',
    chanName: 'Channel Name',
    eventSample: 'Sample Event',
    targetUrl: 'Target Webhook URL',
    secretOpt: 'Signing Secret (Optional, masked in API)',
    previewPayload: 'Preview JSON',
    sendLiveTest: 'Send Live Test',
    saveChannel: 'Save Channel',
    savedChannels: 'Configured Alert Channels',
    recentLogs: 'Recent Push Receipts',
    addMailboxTitle: 'Add Mailbox / Parcel Point',
    mbName: 'Name',
    mbDeviceId: 'Device ID (matches firmware)',
    mbMode: 'Sensor Mode',
    mbLoc: 'Location',
    mbEmptyDist: 'Empty Baseline Depth (mm)',
    mbLowBat: 'Low Battery Threshold (mV)',
    cancel: 'Cancel',
    create: 'Create Mailbox',
  },
};

const PROVIDER_DEFAULTS = {
  webhook: {
    name: 'Home Automation Webhook',
    url: `${window.location.origin}/api/v1/test-sink`,
  },
  telegram: {
    name: 'Telegram Family Bot',
    url: 'https://api.telegram.org/bot<TOKEN>/sendMessage',
  },
  feishu: {
    name: '飞书群机器人 / Feishu Bot',
    url: 'https://open.feishu.cn/open-apis/bot/v2/hook/<HOOK_ID>',
  },
  discord: {
    name: 'Discord Home Alerts',
    url: 'https://discord.com/api/webhooks/<ID>/<TOKEN>',
  },
};

let state = null;
let lang = 'zh';
let activeProvider = 'webhook';
let showingTable = false;

const $ = (id) => document.getElementById(id);

function showToast(msg) {
  const el = $('toast');
  el.textContent = msg;
  el.classList.remove('hidden');
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add('hidden'), 3200);
}

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function fmtTime(iso) {
  try {
    const d = new Date(iso);
    return d.toLocaleString(lang === 'zh' ? 'zh-CN' : 'en-US', {
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      hour12: false,
    });
  } catch {
    return iso;
  }
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json', ...(opts.headers || {}) },
    ...opts,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `HTTP ${res.status}`);
  }
  return data;
}

function applyI18n() {
  const dict = I18N[lang];
  document.querySelectorAll('[data-i18n]').forEach((el) => {
    const key = el.getAttribute('data-i18n');
    if (dict[key]) el.textContent = dict[key];
  });
  $('langToggleBtn').textContent = lang === 'zh' ? 'EN' : '中文';
  $('toggleChartTableBtn').textContent = showingTable ? dict.chartView : dict.tableView;
}

function renderLowBatteryBanner() {
  const banner = $('lowBatBanner');
  const lows = state.low_battery_mailboxes || [];
  if (lows.length === 0) {
    banner.classList.add('hidden');
    return;
  }
  const list = lows.map((m) => `<strong>${esc(m.name)}</strong> (${m.battery_mv} mV / ${m.battery_pct}%)`).join(' · ');
  banner.innerHTML = `
    <div>⚠ <strong>${lang === 'zh' ? '电池低电告警' : 'Low Battery Alert'}:</strong> ${list} — ${
      lang === 'zh' ? '请尽快更换 2 节同批次 AA 碱性电池' : 'Replace both 1.5V AA cells soon'
    }</div>
  `;
  banner.classList.remove('hidden');
}

function renderSummaryAndDock() {
  const s = state.summary;
  $('kpiMailboxes').textContent = String(s.mailbox_count);
  $('kpiRaised').textContent = String(s.raised_flags);
  $('kpiParcelsSub').textContent =
    lang === 'zh' ? `${s.pending_parcels} 件包裹待取` : `${s.pending_parcels} pending parcel(s)`;
  $('kpiLowBat').textContent = String(s.low_battery_alerts);
  $('kpiChannels').textContent = String(s.enabled_channels);

  const anyRaised = s.raised_flags > 0;
  const anyLow = s.low_battery_alerts > 0;
  const badge = $('dockFlagBadge');
  badge.textContent = anyRaised ? 'FLAG RAISED' : 'LOWERED';
  badge.className = `status-badge ${anyRaised ? 'badge-raised' : 'badge-lowered'}`;

  // SVG rotate(0) = raised upright, rotate(90) = lowered backward toward +Y
  $('dockFlagGroup').setAttribute('transform', `translate(140, 82) rotate(${anyRaised ? 0 : 90})`);
  $('dockSlotGlow').setAttribute('opacity', anyRaised ? '1' : '0.22');
  $('dockAngleVal').textContent = anyRaised ? '0° (立旗)' : '-90° (平放)';
  $('dockLedVal').textContent = anyRaised
    ? lang === 'zh'
      ? '暖白呼吸常亮'
      : 'Warm-White Breathing'
    : anyLow
      ? lang === 'zh'
        ? '琥珀双闪低电提醒'
        : 'Amber Double-Blink'
      : lang === 'zh'
        ? '待机微绿'
        : 'Idle Soft Green';
}

function renderMailboxes() {
  const grid = $('mailboxGrid');
  grid.innerHTML = '';
  for (const mb of state.mailboxes) {
    const isRaised = mb.flag_state === 'RAISED';
    const isLow = mb.battery_mv <= mb.low_battery_mv;
    const estDays = Math.max(5, Math.round((mb.battery_pct / 100) * 320));
    const card = document.createElement('article');
    card.className = `mb-card ${isRaised ? 'raised' : ''} ${isLow ? 'low-bat' : ''}`;
    card.dataset.mailboxId = String(mb.id);
    card.innerHTML = `
      <div class="mb-head">
        <div>
          <h3 class="mb-title">${esc(mb.name)}</h3>
          <div class="mb-meta">${esc(mb.location || '-')} · <code>${esc(mb.device_id)}</code></div>
        </div>
        <span class="status-badge ${isRaised ? 'badge-raised' : 'badge-lowered'}">
          ${isRaised ? (lang === 'zh' ? `🚩 待取 (${mb.parcel_count})` : `🚩 ${mb.parcel_count} Waiting`) : lang === 'zh' ? '✓ 空箱' : '✓ Clear'}
        </span>
      </div>
      <div class="mb-stats">
        <div class="mb-stat">
          <span>${lang === 'zh' ? '激光测距' : 'VL53L0X'}</span>
          <strong>${mb.last_distance_mm} / ${mb.empty_distance_mm} mm</strong>
        </div>
        <div class="mb-stat">
          <span>${lang === 'zh' ? '双AA电量' : '2×AA Battery'}</span>
          <strong style="color:${isLow ? '#9A5B00' : 'inherit'}">${mb.battery_mv}mV (${mb.battery_pct}%)</strong>
        </div>
        <div class="mb-stat">
          <span>${lang === 'zh' ? '预计续航 / 信号' : 'Est. / RSSI'}</span>
          <strong>~${estDays}d · ${mb.last_rssi}dBm</strong>
        </div>
      </div>
      <div class="mb-actions">
        <button type="button" class="btn btn-accent btn-sm" data-act="sim-delivery" data-id="${mb.id}">
          ${lang === 'zh' ? '模拟投递' : 'Sim Delivery'}
        </button>
        <button type="button" class="btn btn-primary btn-sm" data-act="reset" data-id="${mb.id}">
          ${lang === 'zh' ? '确认取件降旗' : 'Clear Flag'}
        </button>
        <button type="button" class="btn btn-outline btn-sm" data-act="sim-lowbat" data-id="${mb.id}">
          ${lang === 'zh' ? '模拟低电' : 'Sim Low Bat'}
        </button>
        <button type="button" class="btn btn-outline btn-sm" data-act="delete" data-id="${mb.id}">
          ${lang === 'zh' ? '删除' : 'Delete'}
        </button>
      </div>
    `;
    grid.appendChild(card);
  }

  // Update timeline filter select
  const sel = $('filterMailbox');
  const prev = sel.value;
  sel.innerHTML = `<option value="">${lang === 'zh' ? '全部信箱点' : 'All Mailboxes'}</option>`;
  for (const mb of state.mailboxes) {
    const opt = document.createElement('option');
    opt.value = String(mb.id);
    opt.textContent = mb.name;
    sel.appendChild(opt);
  }
  if (prev && state.mailboxes.some((m) => String(m.id) === prev)) {
    sel.value = prev;
  }
}

function renderTimeline() {
  const list = $('timelineList');
  const mbFilter = $('filterMailbox').value;
  const evFilter = $('filterEventType').value;
  const filtered = (state.events || []).filter((ev) => {
    if (mbFilter && String(ev.mailbox_id) !== mbFilter) return false;
    if (evFilter && evFilter !== 'ALL' && ev.event_type !== evFilter) return false;
    return true;
  });

  if (filtered.length === 0) {
    list.innerHTML = `<li class="tl-item"><div class="tl-note">${lang === 'zh' ? '暂无匹配事件记录' : 'No matching events'}</div></li>`;
    return;
  }

  list.innerHTML = filtered
    .map((ev) => {
      const badgeCls =
        ev.event_type === 'DELIVERY'
          ? 'badge-raised'
          : ev.event_type === 'LOW_BATTERY' || ev.event_type === 'SENSOR_FAULT'
            ? 'badge-warn'
            : ev.event_type === 'PICKUP' || ev.event_type === 'RESET'
              ? 'badge-lowered'
              : 'badge-info';
      return `
        <li class="tl-item">
          <div class="tl-top">
            <div>
              <span class="status-badge ${badgeCls}">${esc(ev.event_type)}</span>
              <strong>${esc(ev.mailbox_name || ev.device_id)}</strong>
            </div>
            <span class="tl-meta">${fmtTime(ev.created_at)}</span>
          </div>
          <div class="tl-note">${esc(ev.note || `${ev.event_type} via ${ev.source}`)}</div>
          <div class="tl-meta">
            VL53L0X: ${ev.distance_mm}mm (base ${ev.baseline_mm}mm) · Bat: ${ev.battery_mv}mV (${ev.battery_pct}%) · RSSI: ${ev.rssi} dBm · Source: ${esc(ev.source)}
          </div>
        </li>
      `;
    })
    .join('');
}

function renderBatteryChart() {
  const svg = $('batteryChart');
  const legend = $('batteryLegend');
  const tableWrap = $('batteryTableWrap');
  const tooltip = $('chartTooltip');
  const history = state.battery_history || {};
  const series = state.mailboxes.slice(0, 4).map((mb, idx) => ({
    mb,
    color: CHART_PALETTE[idx % CHART_PALETTE.length],
    points: (history[mb.id] && history[mb.id].length > 0
      ? history[mb.id]
      : [{ created_at: mb.last_seen_at, battery_mv: mb.battery_mv, battery_pct: mb.battery_pct }]),
  }));

  // Legend (always present for >=2 series, text stays ink, swatch carries series color)
  legend.innerHTML = series
    .map(
      (s) => `
      <span class="legend-item">
        <span class="legend-swatch" style="background:${s.color}"></span>
        <span>${esc(s.mb.name.split('/')[0].trim())} (${s.mb.battery_mv} mV)</span>
      </span>`,
    )
    .join('');

  // Accessible Data Table View
  tableWrap.innerHTML = `
    <table class="data-table">
      <thead><tr><th>Mailbox</th><th>Latest mV</th><th>%</th><th>Threshold mV</th><th>Samples</th></tr></thead>
      <tbody>
        ${series
          .map(
            (s) => `<tr>
              <td>${esc(s.mb.name)}</td>
              <td>${s.mb.battery_mv} mV</td>
              <td>${s.mb.battery_pct}%</td>
              <td>${s.mb.low_battery_mv} mV</td>
              <td>${s.points.length}</td>
            </tr>`,
          )
          .join('')}
      </tbody>
    </table>
  `;

  const W = 560;
  const H = 210;
  const padL = 48;
  const padR = 54;
  const padT = 16;
  const padB = 28;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const minY = 2000;
  const maxY = 3300;
  const yOf = (mv) => padT + plotH - ((Math.max(minY, Math.min(maxY, mv)) - minY) / (maxY - minY)) * plotH;

  let parts = [];
  // Horizontal recessive grid lines
  for (const tick of [2000, 2400, 2800, 3200]) {
    const y = yOf(tick).toFixed(1);
    const isThresh = tick === 2400;
    parts.push(
      `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="${isThresh ? '#D8432E' : '#E4DDD0'}" stroke-width="${isThresh ? 1.4 : 1}" ${isThresh ? 'stroke-dasharray="5,4"' : ''} />`,
    );
    parts.push(
      `<text x="${padL - 6}" y="${Number(y) + 4}" text-anchor="end" font-size="10" fill="${isThresh ? '#A92716' : '#566664'}">${tick}</text>`,
    );
  }
  parts.push(`<text x="${padL + 6}" y="${yOf(2400) + 12}" font-size="9.5" font-weight="600" fill="#A92716">Low Bat 2400mV</text>`);

  const endLabels = [];
  for (const s of series) {
    const n = s.points.length;
    const coords = s.points.map((pt, i) => {
      const x = n === 1 ? padL + plotW * 0.5 : padL + (i / (n - 1)) * plotW;
      const y = yOf(pt.battery_mv);
      return { x, y, pt };
    });
    if (coords.length > 1) {
      const d = coords.map((c, i) => `${i === 0 ? 'M' : 'L'}${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(' ');
      parts.push(`<path d="${d}" fill="none" stroke="${s.color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" />`);
    }
    const last = coords[coords.length - 1];
    endLabels.push({ y: last.y + 3, label: `${s.mb.battery_mv}` });

    for (const c of coords) {
      // >=8px marker with 2px surface halo ring
      parts.push(
        `<circle class="chart-dot" cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="4.5" fill="${s.color}" stroke="#FCFBF7" stroke-width="2" data-name="${esc(s.mb.name)}" data-mv="${c.pt.battery_mv}" data-pct="${c.pt.battery_pct}" data-time="${esc(c.pt.created_at)}" />`,
      );
    }
  }
  // De-collide right-edge end labels (min 13px vertical spacing, neutral ink)
  endLabels.sort((a, b) => a.y - b.y);
  for (let i = 1; i < endLabels.length; i++) {
    if (endLabels[i].y - endLabels[i - 1].y < 13) {
      endLabels[i].y = endLabels[i - 1].y + 13;
    }
  }
  for (const el of endLabels) {
    parts.push(`<text x="${W - padR + 6}" y="${Math.min(H - padB + 4, el.y).toFixed(1)}" font-size="10" fill="#172624">${el.label}</text>`);
  }
  svg.innerHTML = parts.join('');

  svg.querySelectorAll('.chart-dot').forEach((dot) => {
    dot.addEventListener('mouseenter', (ev) => {
      const t = ev.target;
      const rect = $('batteryChartWrap').getBoundingClientRect();
      const dRect = t.getBoundingClientRect();
      tooltip.innerHTML = `<strong>${esc(t.dataset.name)}</strong><br/>${t.dataset.mv} mV (${t.dataset.pct}%) · ${fmtTime(t.dataset.time)}`;
      tooltip.style.left = `${Math.min(rect.width - 190, Math.max(8, dRect.left - rect.left - 40))}px`;
      tooltip.style.top = `${Math.max(4, dRect.top - rect.top - 48)}px`;
      tooltip.classList.remove('hidden');
    });
    dot.addEventListener('mouseleave', () => tooltip.classList.add('hidden'));
  });
}

function renderChannelsAndLogs() {
  const chList = $('channelList');
  if (!state.channels || state.channels.length === 0) {
    chList.innerHTML = `<li class="compact-row"><span>${lang === 'zh' ? '尚未保存推送通道' : 'No saved channels'}</span></li>`;
  } else {
    chList.innerHTML = state.channels
      .map(
        (ch) => `
      <li class="compact-row">
        <div>
          <span class="status-badge badge-info">${esc(ch.provider.toUpperCase())}</span>
          <strong>${esc(ch.name)}</strong>
          <div class="tl-meta">${esc(ch.target_url)}${ch.has_secret ? ` · secret ${esc(ch.secret_masked)}` : ''}</div>
        </div>
        <div class="btn-row">
          <button type="button" class="btn btn-outline btn-sm" data-ch-act="test" data-ch-id="${ch.id}">Test</button>
          <button type="button" class="btn btn-outline btn-sm" data-ch-act="delete" data-ch-id="${ch.id}">×</button>
        </div>
      </li>`,
      )
      .join('');
  }

  const logList = $('pushLogList');
  const logs = state.notification_logs || [];
  if (logs.length === 0) {
    logList.innerHTML = `<li class="compact-row"><span>${lang === 'zh' ? '暂无推送测试记录' : 'No push logs yet'}</span></li>`;
  } else {
    logList.innerHTML = logs
      .slice(0, 6)
      .map((l) => {
        const cls = l.status === 'SENT' ? 'badge-lowered' : l.status === 'DRY_RUN' ? 'badge-info' : 'badge-warn';
        return `
        <li class="compact-row">
          <div>
            <span class="status-badge ${cls}">${esc(l.status)} ${l.http_status ? l.http_status : ''}</span>
            <strong>${esc(l.provider.toUpperCase())}</strong> · ${esc(l.channel_name || '')}
            ${l.error_message ? `<div class="tl-meta">${esc(l.error_message)}</div>` : ''}
          </div>
          <span class="tl-meta">${fmtTime(l.created_at)}</span>
        </li>`;
      })
      .join('');
  }
}

function renderAll() {
  if (!state) return;
  applyI18n();
  renderLowBatteryBanner();
  renderSummaryAndDock();
  renderMailboxes();
  renderTimeline();
  renderBatteryChart();
  renderChannelsAndLogs();
}

async function refresh() {
  state = await api('/api/v1/dashboard');
  renderAll();
}

// Event Listeners
$('langToggleBtn').addEventListener('click', () => {
  lang = lang === 'zh' ? 'en' : 'zh';
  renderAll();
});

$('toggleChartTableBtn').addEventListener('click', () => {
  showingTable = !showingTable;
  $('batteryChartWrap').classList.toggle('hidden', showingTable);
  $('batteryTableWrap').classList.toggle('hidden', !showingTable);
  applyI18n();
});

$('filterMailbox').addEventListener('change', renderTimeline);
$('filterEventType').addEventListener('change', renderTimeline);

// Quick Simulate Delivery (top button)
$('quickSimBtn').addEventListener('click', async () => {
  if (!state?.mailboxes?.length) return;
  const target = state.mailboxes[0];
  try {
    await api(`/api/v1/mailboxes/${target.id}/simulate`, {
      method: 'POST',
      body: JSON.stringify({ kind: 'DELIVERY' }),
    });
    showToast(lang === 'zh' ? `已模拟投递 → ${target.name}（红旗已升起）` : `Simulated delivery on ${target.name}`);
    await refresh();
  } catch (err) {
    showToast(err.message);
  }
});

// Dock Reset All button
$('dockResetAllBtn').addEventListener('click', async () => {
  try {
    await api('/api/v1/dock/ack', { method: 'POST', body: JSON.stringify({ dock_id: 'mg-desk-dock-01' }) });
    showToast(lang === 'zh' ? '已执行顶键清零，所有待取信箱降旗' : 'Dock reset acknowledged, flags lowered');
    await refresh();
  } catch (err) {
    showToast(err.message);
  }
});

// Mailbox Card Actions
$('mailboxGrid').addEventListener('click', async (ev) => {
  const btn = ev.target.closest('button[data-act]');
  if (!btn) return;
  const id = btn.dataset.id;
  const act = btn.dataset.act;
  try {
    if (act === 'sim-delivery') {
      await api(`/api/v1/mailboxes/${id}/simulate`, { method: 'POST', body: JSON.stringify({ kind: 'DELIVERY' }) });
      showToast(lang === 'zh' ? '模拟投递成功 · 激光测距已触发升旗' : 'Delivery simulated & flag raised');
    } else if (act === 'sim-lowbat') {
      await api(`/api/v1/mailboxes/${id}/simulate`, { method: 'POST', body: JSON.stringify({ kind: 'LOW_BATTERY' }) });
      showToast(lang === 'zh' ? '已触发低电量告警 (<2400mV)' : 'Low battery alert triggered');
    } else if (act === 'reset') {
      await api(`/api/v1/mailboxes/${id}/reset`, { method: 'POST', body: JSON.stringify({ source: 'web-ui' }) });
      showToast(lang === 'zh' ? '已确认取件并降旗' : 'Cleared & flag lowered');
    } else if (act === 'delete') {
      await api(`/api/v1/mailboxes/${id}`, { method: 'DELETE' });
      showToast(lang === 'zh' ? '信箱点已删除' : 'Mailbox removed');
    }
    await refresh();
  } catch (err) {
    showToast(err.message);
  }
});

// Add Mailbox Modal
$('addMailboxOpenBtn').addEventListener('click', () => $('mailboxModal').showModal());
$('closeModalBtn').addEventListener('click', () => $('mailboxModal').close());
$('cancelModalBtn').addEventListener('click', () => $('mailboxModal').close());

$('mailboxForm').addEventListener('submit', async (ev) => {
  ev.preventDefault();
  try {
    await api('/api/v1/mailboxes', {
      method: 'POST',
      body: JSON.stringify({
        name: $('mbName').value,
        device_id: $('mbDeviceId').value,
        sensor_mode: $('mbMode').value,
        location: $('mbLoc').value,
        empty_distance_mm: Number($('mbEmptyDist').value),
        low_battery_mv: Number($('mbLowBat').value),
      }),
    });
    $('mailboxForm').reset();
    $('mailboxModal').close();
    showToast(lang === 'zh' ? '新信箱监控点已添加' : 'Mailbox added');
    await refresh();
  } catch (err) {
    showToast(err.message);
  }
});

// Push Provider Tabs
document.querySelectorAll('.tab-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    activeProvider = btn.dataset.provider;
    const def = PROVIDER_DEFAULTS[activeProvider];
    $('chanName').value = def.name;
    $('chanUrl').value = def.url;
    $('chatIdField').classList.toggle('hidden', activeProvider !== 'telegram');
  });
});

async function runPushTester(dryRun) {
  const box = $('pushResultBox');
  try {
    const res = await api('/api/v1/channels/preview', {
      method: 'POST',
      body: JSON.stringify({
        provider: activeProvider,
        target_url: $('chanUrl').value,
        chat_id: $('chanChatId').value,
        secret_token: $('chanSecret').value,
        event_type: $('chanEventType').value,
        dry_run: dryRun,
      }),
    });
    box.textContent = JSON.stringify(
      { status: res.status, http_status: res.httpStatus ?? 0, error: res.errorMessage || undefined, payload: res.payload },
      null,
      2,
    );
    box.classList.remove('hidden');
    showToast(`${activeProvider.toUpperCase()} -> ${res.status}${res.httpStatus ? ` (${res.httpStatus})` : ''}`);
    await refresh();
  } catch (err) {
    showToast(err.message);
  }
}

$('previewPushBtn').addEventListener('click', () => runPushTester(true));
$('sendTestPushBtn').addEventListener('click', () => runPushTester(false));

$('pushTesterForm').addEventListener('submit', async (ev) => {
  ev.preventDefault();
  try {
    await api('/api/v1/channels', {
      method: 'POST',
      body: JSON.stringify({
        name: $('chanName').value,
        provider: activeProvider,
        target_url: $('chanUrl').value,
        chat_id: $('chanChatId').value,
        secret_token: $('chanSecret').value,
      }),
    });
    showToast(lang === 'zh' ? '推送通道已保存' : 'Channel saved');
    await refresh();
  } catch (err) {
    showToast(err.message);
  }
});

$('channelList').addEventListener('click', async (ev) => {
  const btn = ev.target.closest('button[data-ch-act]');
  if (!btn) return;
  const id = btn.dataset.chId;
  const act = btn.dataset.chAct;
  try {
    if (act === 'test') {
      const res = await api(`/api/v1/channels/${id}/test`, { method: 'POST', body: JSON.stringify({ dry_run: false }) });
      $('pushResultBox').textContent = JSON.stringify({ status: res.status, http_status: res.httpStatus, error: res.errorMessage || undefined, payload: res.payload }, null, 2);
      $('pushResultBox').classList.remove('hidden');
      showToast(`Channel test -> ${res.status}`);
    } else if (act === 'delete') {
      await api(`/api/v1/channels/${id}`, { method: 'DELETE' });
      showToast(lang === 'zh' ? '推送通道已删除' : 'Channel deleted');
    }
    await refresh();
  } catch (err) {
    showToast(err.message);
  }
});

// Live SSE updates
function connectSse() {
  const es = new EventSource('/api/v1/events/stream');
  es.addEventListener('update', () => {
    refresh().catch(() => {});
  });
  es.onerror = () => {
    es.close();
    setTimeout(connectSse, 4000);
  };
}

refresh().then(connectSse).catch((err) => showToast(err.message));
