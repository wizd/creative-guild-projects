const PORT_COLORS = {
  C1: '#38bdf8',
  C2: '#f97316',
  C3: '#10b981',
  C4: '#a855f7',
};

const PHASE_LABELS = {
  IDLE: '待机空闲',
  NEGOTIATING: '协议握手中',
  FAST_CHARGE: '极速快充',
  TAPER: '恒压涓流过渡',
  TRICKLE_FULL: '已充满 · 涓流',
  PROTECT_CUTOFF: '已自动断电护电池',
};

const state = {
  latest: null,
  config: null,
  ports: [],
  history: [],
  notifications: [],
  editingPortSlider: null,
};

const el = {
  sourcePill: document.getElementById('sourcePill'),
  busPill: document.getElementById('busPill'),
  thermalStagePill: document.getElementById('thermalStagePill'),
  budgetLabel: document.getElementById('budgetLabel'),
  totalPowerVal: document.getElementById('totalPowerVal'),
  totalPowerBar: document.getElementById('totalPowerBar'),
  budgetMarker: document.getElementById('budgetMarker'),
  tempReadout: document.getElementById('tempReadout'),
  fanReadout: document.getElementById('fanReadout'),
  vinReadout: document.getElementById('vinReadout'),
  portsGrid: document.getElementById('portsGrid'),
  powerChartWrap: document.getElementById('powerChartWrap'),
  thermalChartWrap: document.getElementById('thermalChartWrap'),
  webhookForm: document.getElementById('webhookForm'),
  webhookUrlInput: document.getElementById('webhookUrlInput'),
  webhookEnableInput: document.getElementById('webhookEnableInput'),
  webhookFeedback: document.getElementById('webhookFeedback'),
  testWebhookBtn: document.getElementById('testWebhookBtn'),
  browserNotifyBtn: document.getElementById('browserNotifyBtn'),
  ackBtn: document.getElementById('ackBtn'),
  eventsList: document.getElementById('eventsList'),
  speedToggleBtn: document.getElementById('speedToggleBtn'),
};

async function api(url, options = {}) {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

function escapeHtml(str) {
  return String(str)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}

function renderTopAndHero() {
  const s = state.latest;
  const c = state.config;
  if (!s || !c) return;

  el.sourcePill.textContent = s.source === 'esp32s3' ? 'ESP32-S3 硬件在线' : `模拟演示 · ${c.simPreset}`;
  el.busPill.textContent = `SELV ${s.inputVoltageV.toFixed(1)}V`;
  el.busPill.className = `pill pill-mono ${s.inputVoltageOk ? 'ok' : 'crit'}`;

  el.thermalStagePill.textContent = `热态 ${s.thermalStage}`;
  el.thermalStagePill.className =
    s.thermalStage === 'NORMAL'
      ? 'pill ok'
      : s.thermalStage === 'CRITICAL_SHUTDOWN'
        ? 'pill crit'
        : 'pill warn';

  el.totalPowerVal.textContent = s.totalPowerW.toFixed(1);
  el.budgetLabel.textContent = `有效预算 ${s.effectiveBudgetW.toFixed(1)} W / 140 W`;
  el.totalPowerBar.style.width = `${Math.min(100, (s.totalPowerW / 140) * 100)}%`;
  el.budgetMarker.style.left = `${Math.min(100, (s.effectiveBudgetW / 140) * 100)}%`;

  el.tempReadout.textContent = `${s.tempAbC.toFixed(1)} / ${s.tempCdC.toFixed(1)} °C`;
  el.fanReadout.textContent = `${s.fanPwmPct.toFixed(0)}% · ${s.fanRpm} RPM`;
  el.vinReadout.textContent = `${s.inputVoltageV.toFixed(2)} V`;

  document.querySelectorAll('.mode-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.mode === c.mode);
  });
  document.querySelectorAll('[data-preset]').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.preset === c.simPreset);
  });
  el.speedToggleBtn.textContent = `${c.simSpeed}× 速度`;
  el.browserNotifyBtn.textContent = `浏览器通知：${c.browserNotifyEnabled ? '开启' : '关闭'}`;
}

function buildPortsDomOnce() {
  const ports = state.latest?.ports || [];
  if (el.portsGrid.children.length === 4 || ports.length !== 4) return;
  el.portsGrid.innerHTML = ports
    .map(
      (p) => `
    <article class="port-card" data-port="${p.portId}" data-testid="port-card-${p.portId}">
      <div class="port-top">
        <div class="port-id-wrap">
          <span class="port-led" data-role="led"></span>
          <div>
            <div class="port-id">${p.portId}</div>
            <div class="port-name" data-role="label">${escapeHtml(p.label)}</div>
          </div>
        </div>
        <span class="proto-badge" data-role="proto">${escapeHtml(p.protocol)}</span>
      </div>
      <div class="port-power-row">
        <div class="port-watts" data-role="watts">0.0<small>W</small></div>
        <div class="port-va" data-role="va">0.0V · 0.00A</div>
      </div>
      <div class="port-meter"><span data-role="bar" style="background:${PORT_COLORS[p.portId]};width:0%"></span></div>
      <div class="port-meta-row">
        <span data-role="phase">--</span>
        <span class="mono" data-role="soc">--</span>
      </div>
      <div class="port-controls">
        <div class="slider-row">
          <div class="slider-row-head">
            <span>功率限额</span>
            <strong class="mono" data-role="limitVal" data-testid="limit-val-${p.portId}">${p.userMaxW} W</strong>
          </div>
          <input type="range" min="5" max="100" step="5" value="${p.userMaxW}" data-role="limitSlider" data-testid="limit-slider-${p.portId}" />
        </div>
        <label class="toggle-line">
          <span>端口输出使能</span>
          <input type="checkbox" ${p.enabled ? 'checked' : ''} data-role="enableSwitch" data-testid="enable-switch-${p.portId}" />
        </label>
        <label class="toggle-line">
          <span>充满自动断电护电池</span>
          <input type="checkbox" ${p.batteryProtectCutoff ? 'checked' : ''} data-role="protectSwitch" data-testid="protect-switch-${p.portId}" />
        </label>
      </div>
    </article>
  `,
    )
    .join('');

  el.portsGrid.querySelectorAll('.port-card').forEach((card) => {
    const portId = card.dataset.port;
    const slider = card.querySelector('[data-role="limitSlider"]');
    const limitVal = card.querySelector('[data-role="limitVal"]');
    const enableSwitch = card.querySelector('[data-role="enableSwitch"]');
    const protectSwitch = card.querySelector('[data-role="protectSwitch"]');

    slider.addEventListener('pointerdown', () => {
      state.editingPortSlider = portId;
    });
    slider.addEventListener('input', () => {
      limitVal.textContent = `${slider.value} W`;
    });
    slider.addEventListener('change', async () => {
      state.editingPortSlider = null;
      const res = await api(`/api/ports/${portId}`, {
        method: 'PATCH',
        body: JSON.stringify({ maxPowerW: Number(slider.value) }),
      });
      applySnapshot(res.latest);
    });
    enableSwitch.addEventListener('change', async () => {
      const res = await api(`/api/ports/${portId}`, {
        method: 'PATCH',
        body: JSON.stringify({ enabled: enableSwitch.checked }),
      });
      applySnapshot(res.latest);
    });
    protectSwitch.addEventListener('change', async () => {
      const res = await api(`/api/ports/${portId}`, {
        method: 'PATCH',
        body: JSON.stringify({ batteryProtectCutoff: protectSwitch.checked }),
      });
      applySnapshot(res.latest);
    });
  });
}

function updatePortsDom() {
  buildPortsDomOnce();
  const ports = state.latest?.ports || [];
  for (const p of ports) {
    const card = el.portsGrid.querySelector(`[data-port="${p.portId}"]`);
    if (!card) continue;
    card.classList.toggle('disabled', !p.enabled || p.phase === 'PROTECT_CUTOFF');
    card.querySelector('[data-role="label"]').textContent = p.label;
    card.querySelector('[data-role="proto"]').textContent = p.protocol;
    card.querySelector('[data-role="watts"]').innerHTML = `${p.powerW.toFixed(1)}<small>W</small>`;
    card.querySelector('[data-role="va"]').textContent = `${p.voltageV.toFixed(1)}V · ${p.currentA.toFixed(2)}A`;
    card.querySelector('[data-role="bar"]').style.width = `${Math.min(100, (p.powerW / 100) * 100)}%`;
    card.querySelector('[data-role="phase"]').textContent =
      `${PHASE_LABELS[p.phase] || p.phase} · 分配 ${p.allocatedLimitW.toFixed(0)}W`;
    card.querySelector('[data-role="soc"]').textContent = p.socPct !== null ? `SoC ${p.socPct.toFixed(0)}%` : '实时硬件';

    const led = card.querySelector('[data-role="led"]');
    led.className = 'port-led';
    if (p.phase === 'PROTECT_CUTOFF') led.classList.add('cutoff');
    else if (p.phase === 'TRICKLE_FULL') led.classList.add('trickle');
    else if (p.enabled && p.powerW > 0.5) led.classList.add('fast');

    if (state.editingPortSlider !== p.portId) {
      card.querySelector('[data-role="limitSlider"]').value = String(p.userMaxW);
      card.querySelector('[data-role="limitVal"]').textContent = `${p.userMaxW} W`;
    }
    card.querySelector('[data-role="enableSwitch"]').checked = p.enabled;
    card.querySelector('[data-role="protectSwitch"]').checked = p.batteryProtectCutoff;
  }
}

function polyline(points) {
  return points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' ');
}

function renderPowerChart() {
  const hist = state.history.slice(-60);
  const w = 580;
  const h = 210;
  const pad = { l: 38, r: 12, t: 12, b: 22 };
  const iw = w - pad.l - pad.r;
  const ih = h - pad.t - pad.b;
  const maxY = 150;
  const mapX = (i) => pad.l + (hist.length <= 1 ? iw : (i / (hist.length - 1)) * iw);
  const mapY = (v) => pad.t + ih - (Math.max(0, Math.min(maxY, v)) / maxY) * ih;

  const gridLines = [0, 35, 70, 105, 140]
    .map((v) => {
      const y = mapY(v);
      return `<line x1="${pad.l}" y1="${y}" x2="${w - pad.r}" y2="${y}" stroke="#1e293b" stroke-width="1"/>
              <text x="${pad.l - 6}" y="${y + 4}" text-anchor="end" fill="#64748b" font-size="10">${v}W</text>`;
    })
    .join('');

  const seriesHtml = ['C1', 'C2', 'C3', 'C4']
    .map((pid, idx) => {
      const pts = hist.map((s, i) => [mapX(i), mapY(s.ports[idx]?.powerW ?? 0)]);
      return `<polyline fill="none" stroke="${PORT_COLORS[pid]}" stroke-width="1.8" points="${polyline(pts)}" />`;
    })
    .join('');

  const totalPts = hist.map((s, i) => [mapX(i), mapY(s.totalPowerW)]);
  const budgetPts = hist.map((s, i) => [mapX(i), mapY(s.effectiveBudgetW)]);

  el.powerChartWrap.innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" role="img" aria-label="实时四口功率趋势图">
      ${gridLines}
      <polyline fill="none" stroke="#fbbf24" stroke-width="1.3" stroke-dasharray="5,4" points="${polyline(budgetPts)}" />
      ${seriesHtml}
      <polyline fill="none" stroke="#f8fafc" stroke-width="2.2" points="${polyline(totalPts)}" />
    </svg>
  `;
}

function renderThermalChart() {
  const hist = state.history.slice(-60);
  const w = 580;
  const h = 210;
  const pad = { l: 38, r: 34, t: 12, b: 22 };
  const iw = w - pad.l - pad.r;
  const ih = h - pad.t - pad.b;
  const maxT = 100;
  const mapX = (i) => pad.l + (hist.length <= 1 ? iw : (i / (hist.length - 1)) * iw);
  const mapY = (v) => pad.t + ih - (Math.max(0, Math.min(maxT, v)) / maxT) * ih;

  const gridLines = [20, 40, 60, 80, 100]
    .map((v) => {
      const y = mapY(v);
      return `<line x1="${pad.l}" y1="${y}" x2="${w - pad.r}" y2="${y}" stroke="#1e293b" stroke-width="1"/>
              <text x="${pad.l - 6}" y="${y + 4}" text-anchor="end" fill="#64748b" font-size="10">${v}°C</text>
              <text x="${w - pad.r + 5}" y="${y + 4}" text-anchor="start" fill="#38bdf8" font-size="9.5">${v}%</text>`;
    })
    .join('');

  const thresholds = [
    { val: state.config?.stage1TempC ?? 65, col: '#f59e0b', txt: 'S1' },
    { val: state.config?.stage2TempC ?? 75, col: '#f97316', txt: 'S2' },
    { val: state.config?.criticalTempC ?? 85, col: '#f43f5e', txt: 'CRIT' },
  ]
    .map(({ val, col, txt }) => {
      const y = mapY(val);
      return `<line x1="${pad.l}" y1="${y}" x2="${w - pad.r}" y2="${y}" stroke="${col}" stroke-opacity="0.55" stroke-dasharray="4,4"/>
              <text x="${pad.l + 4}" y="${y - 3}" fill="${col}" font-size="9.5">${txt} ${val}°C</text>`;
    })
    .join('');

  const abPts = hist.map((s, i) => [mapX(i), mapY(s.tempAbC)]);
  const cdPts = hist.map((s, i) => [mapX(i), mapY(s.tempCdC)]);
  const fanPts = hist.map((s, i) => [mapX(i), mapY(s.fanPwmPct)]);

  el.thermalChartWrap.innerHTML = `
    <svg viewBox="0 0 ${w} ${h}" role="img" aria-label="双 NTC 温度与 4010 风扇 PWM 曲线">
      ${gridLines}
      ${thresholds}
      <polyline fill="none" stroke="#38bdf8" stroke-width="1.6" stroke-opacity="0.8" points="${polyline(fanPts)}" />
      <polyline fill="none" stroke="#fbbf24" stroke-width="1.8" points="${polyline(cdPts)}" />
      <polyline fill="none" stroke="#f97316" stroke-width="2.2" points="${polyline(abPts)}" />
    </svg>
  `;
}

function renderNotifications() {
  if (!state.notifications.length) {
    el.eventsList.innerHTML = '<li class="event-empty">暂无告警事件，系统运行正常。</li>';
    return;
  }
  el.eventsList.innerHTML = state.notifications
    .slice(0, 20)
    .map((n) => {
      const time = new Date(n.ts).toLocaleTimeString('zh-CN', { hour12: false });
      return `
        <li class="event-item ${escapeHtml(n.level)} ${n.acknowledged ? 'ack' : ''}">
          <div class="event-head">
            <strong>${escapeHtml(n.title)}</strong>
            <span class="mono muted">${time} · webhook:${escapeHtml(n.webhookStatus)}</span>
          </div>
          <div class="event-msg">${escapeHtml(n.message)}</div>
        </li>
      `;
    })
    .join('');
}

function maybeTriggerBrowserNotification(rec) {
  if (!state.config?.browserNotifyEnabled) return;
  if (typeof Notification !== 'undefined' && Notification.permission === 'granted') {
    new Notification(rec.title, { body: rec.message });
  }
}

function applySnapshot(snap) {
  if (!snap) return;
  state.latest = snap;
  state.history.push(snap);
  if (state.history.length > 120) state.history.shift();
  renderTopAndHero();
  updatePortsDom();
  renderPowerChart();
  renderThermalChart();
}

function bindEvents() {
  document.querySelectorAll('.mode-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const res = await api('/api/config', {
        method: 'PATCH',
        body: JSON.stringify({ mode: btn.dataset.mode }),
      });
      state.config = res.config;
      applySnapshot(res.latest);
    });
  });

  document.querySelectorAll('[data-preset]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const res = await api('/api/simulator/control', {
        method: 'POST',
        body: JSON.stringify({ simPreset: btn.dataset.preset, simEnabled: true }),
      });
      state.config = res.config;
      applySnapshot(res.latest);
    });
  });

  el.speedToggleBtn.addEventListener('click', async () => {
    const nextSpeed = state.config.simSpeed >= 10 ? 1 : state.config.simSpeed >= 5 ? 10 : 5;
    const res = await api('/api/simulator/control', {
      method: 'POST',
      body: JSON.stringify({ simSpeed: nextSpeed }),
    });
    state.config = res.config;
    renderTopAndHero();
  });

  el.browserNotifyBtn.addEventListener('click', async () => {
    const next = !state.config.browserNotifyEnabled;
    if (next && typeof Notification !== 'undefined' && Notification.permission === 'default') {
      try {
        await Notification.requestPermission();
      } catch {
        // Headless browsers may ignore permission prompt
      }
    }
    const res = await api('/api/config', {
      method: 'PATCH',
      body: JSON.stringify({ browserNotifyEnabled: next }),
    });
    state.config = res.config;
    renderTopAndHero();
  });

  el.webhookForm.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    el.webhookFeedback.className = 'form-feedback';
    try {
      const res = await api('/api/config', {
        method: 'PATCH',
        body: JSON.stringify({
          webhookUrl: el.webhookUrlInput.value.trim(),
          webhookEnabled: el.webhookEnableInput.checked,
        }),
      });
      state.config = res.config;
      el.webhookFeedback.textContent = 'Webhook 配置已保存到 SQLite。';
    } catch (err) {
      el.webhookFeedback.className = 'form-feedback error';
      el.webhookFeedback.textContent = err.message;
    }
  });

  el.testWebhookBtn.addEventListener('click', async () => {
    el.webhookFeedback.className = 'form-feedback';
    try {
      // Save current input before firing test
      await api('/api/config', {
        method: 'PATCH',
        body: JSON.stringify({
          webhookUrl: el.webhookUrlInput.value.trim(),
          webhookEnabled: el.webhookEnableInput.checked,
        }),
      });
      const res = await api('/api/notifications/test-webhook', { method: 'POST', body: '{}' });
      el.webhookFeedback.textContent = `测试通知已发出，投递状态：${res.notification.webhookStatus}`;
      state.notifications = [
        res.notification,
        ...state.notifications.filter((x) => x.id !== res.notification.id),
      ].slice(0, 30);
      renderNotifications();
    } catch (err) {
      el.webhookFeedback.className = 'form-feedback error';
      el.webhookFeedback.textContent = err.message;
    }
  });

  el.ackBtn.addEventListener('click', async () => {
    await api('/api/notifications/ack', { method: 'POST', body: '{}' });
    state.notifications = state.notifications.map((n) => ({ ...n, acknowledged: true }));
    renderNotifications();
  });
}

async function init() {
  bindEvents();
  const data = await api('/api/state');
  state.config = data.config;
  state.ports = data.ports;
  state.history = data.history || [];
  state.notifications = data.notifications || [];
  el.webhookUrlInput.value = data.config.webhookUrl || '';
  el.webhookEnableInput.checked = Boolean(data.config.webhookEnabled);
  applySnapshot(data.latest);
  renderNotifications();

  const sse = new EventSource('/api/stream');
  sse.addEventListener('telemetry', (ev) => {
    applySnapshot(JSON.parse(ev.data));
  });
  sse.addEventListener('config', (ev) => {
    state.config = JSON.parse(ev.data);
    renderTopAndHero();
  });
  sse.addEventListener('notification', (ev) => {
    const rec = JSON.parse(ev.data);
    state.notifications = [rec, ...state.notifications.filter((x) => x.id !== rec.id)].slice(0, 30);
    renderNotifications();
    maybeTriggerBrowserNotification(rec);
  });
  sse.addEventListener('notification_updated', (ev) => {
    const rec = JSON.parse(ev.data);
    const idx = state.notifications.findIndex((x) => x.id === rec.id);
    if (idx >= 0) state.notifications[idx] = rec;
    else state.notifications.unshift(rec);
    renderNotifications();
  });
}

init().catch((err) => {
  console.error('DockPower UI init failed:', err);
});
