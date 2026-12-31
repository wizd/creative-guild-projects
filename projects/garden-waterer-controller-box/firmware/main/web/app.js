(() => {
  'use strict';

  const DAY_LABELS = ['日', '一', '二', '三', '四', '五', '六'];
  const STRAT_LABELS = { hybrid: '智能混合', moisture: '纯湿度', schedule: '纯定时' };
  const TRIG_LABELS = {
    manual: '手动', schedule: '定时', moisture: '湿度触发',
    hybrid: '智能混合', emergency_dry: '干旱应急', none: '-'
  };
  const RES_LABELS = {
    completed: '完成', stopped_manual: '手动停止', stopped_moisture: '湿度达标停',
    timeout: '超时保护停', skipped_wet: '湿润跳过', skipped_rain: '雨天跳过',
    aborted_lowbat: '低电中止', sensor_fault: '传感器故障'
  };

  let state = null;
  let historyCache = [];
  let powerFormDirty = false;
  let modalDays = [0x7f, 0x7f];

  const $ = (id) => document.getElementById(id);

  function showToast(msg) {
    const el = $('toast');
    el.textContent = msg;
    el.classList.remove('hidden');
    clearTimeout(showToast._t);
    showToast._t = setTimeout(() => el.classList.add('hidden'), 2800);
  }

  async function api(method, path, body) {
    const opts = { method, headers: {} };
    if (body !== undefined) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(path, opts);
    const data = await res.json();
    if (!res.ok || data.ok === false) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    return data;
  }

  function fmtEpoch(epoch) {
    if (!epoch || epoch < 1700000000) return '未对时';
    const d = new Date(epoch * 1000);
    const pad = (n) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
  }

  function fmtSched(schedules) {
    const active = (schedules || []).filter((s) => s.enabled);
    if (!active.length) return '未设定时';
    return active.map((s) => `${String(s.hour).padStart(2, '0')}:${String(s.minute).padStart(2, '0')} (${s.duration_sec}s)`).join(' / ');
  }

  function esc(str) {
    return String(str).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function renderTelemetry(st) {
    $('fw-ver').textContent = `v${st.fw_version || '1.0.0'}`;
    $('btn-mode-auto').classList.toggle('active', st.mode === 'auto');
    $('btn-mode-manual').classList.toggle('active', st.mode === 'manual');

    $('stat-time').textContent = st.time_synced ? fmtEpoch(st.epoch).slice(11) : '未对时';
    $('stat-ntp').textContent = st.time_synced ? `${fmtEpoch(st.epoch).slice(0, 10)} · ${st.tz}` : '离线相对计时';

    $('stat-vbat').textContent = `${(st.vbat_mv / 1000).toFixed(2)} V`;
    $('stat-vbat-pct').textContent = `剩余电量 ${st.vbat_pct}% · 保护 ${(st.power.low_bat_cutoff_mv / 1000).toFixed(1)}V`;

    $('stat-rain').textContent = st.rain_detected ? '检测到降雨' : '晴朗干燥';
    $('stat-wake').textContent = `唤醒源: ${st.wake_reason || 'power_on'}`;

    $('stat-wifi').textContent = st.ap_mode
      ? `配网热点 (${st.ip})`
      : (st.wifi_connected ? `${st.ip} (${st.wifi_rssi} dBm)` : '未连接');
    $('stat-sleep').textContent = st.power.deep_sleep_enabled
      ? `深睡: 开启 (${st.next_sleep_sec}s)`
      : '深睡: 关闭 (常驻在线)';
  }

  function renderZones(st) {
    const grid = $('zones-grid');
    grid.innerHTML = st.zones.map((z) => {
      let badgeCls = 'badge-idle';
      let badgeText = '待机';
      if (!z.enabled) { badgeCls = 'badge-off'; badgeText = '未启用'; }
      else if (z.valve_open) { badgeCls = 'badge-open'; badgeText = `浇水中 · 剩 ${z.remaining_sec}s`; }
      else if (z.queued) { badgeCls = 'badge-queue'; badgeText = '队列等待'; }
      else if (z.sensor_fault) { badgeCls = 'badge-fault'; badgeText = '传感器异常'; }

      const btnClass = z.valve_open ? 'btn-water-off' : 'btn-water-on';
      const btnText = z.valve_open ? '关闭电磁阀' : '手动浇水';

      return `
        <article class="zone-card ${z.valve_open ? 'watering' : ''} ${z.enabled ? '' : 'disabled-card'}" data-zone="${z.id}">
          <div class="zone-head">
            <div>
              <div class="zone-title">Z${z.id} · ${esc(z.name)}</div>
              <div class="zone-meta">策略: ${STRAT_LABELS[z.strategy] || z.strategy} · 定时: ${fmtSched(z.schedules)}</div>
            </div>
            <span class="badge ${badgeCls}">${badgeText}</span>
          </div>

          <div class="moisture-box">
            <div class="moisture-row">
              <span class="moisture-big">${z.sensor_fault ? '--%' : `${z.moisture_pct}%`}</span>
              <span class="moisture-mv">ADC ${z.raw_mv} mV · 阈值 ${z.moisture_low_pct}%–${z.moisture_high_pct}%</span>
            </div>
            <div class="gauge-track">
              <div class="gauge-fill" style="width:${z.sensor_fault ? 0 : z.moisture_pct}%"></div>
              <div class="gauge-marker" style="left:${z.moisture_low_pct}%" title="启动下限 ${z.moisture_low_pct}%"></div>
              <div class="gauge-marker" style="left:${z.moisture_high_pct}%" title="停止上限 ${z.moisture_high_pct}%"></div>
            </div>
          </div>

          <div class="zone-info-pills">
            <span class="pill">最长 ${z.max_run_sec}s</span>
            <span class="pill">冷却 ${Math.round(z.cooldown_sec / 60)}m</span>
            <span class="pill">${z.rain_skip ? '雨天跳过' : '忽略雨感'}</span>
            <span class="pill">上次: ${z.last_watered_epoch ? fmtEpoch(z.last_watered_epoch).slice(5, 16) : '无'}</span>
          </div>

          <div class="zone-controls">
            <div class="manual-group">
              <select class="input-sm dur-select" data-dur-zone="${z.id}" aria-label="手动时长">
                <option value="60">60 秒</option>
                <option value="120" selected>120 秒</option>
                <option value="300">5 分钟</option>
                <option value="600">10 分钟</option>
              </select>
              <button class="btn ${btnClass} btn-valve-toggle" data-zone="${z.id}" data-open="${z.valve_open ? '0' : '1'}">${btnText}</button>
            </div>
            <button class="btn btn-secondary btn-zone-config" data-zone="${z.id}">配置区域</button>
          </div>
        </article>`;
    }).join('');

    grid.querySelectorAll('.btn-valve-toggle').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const zid = Number(btn.dataset.zone);
        const open = btn.dataset.open === '1';
        const sel = grid.querySelector(`select[data-dur-zone="${zid}"]`);
        const dur = sel ? Number(sel.value) : 120;
        try {
          await api('POST', `/api/zones/${zid}/valve`, { open, duration_sec: dur });
          showToast(open ? `Zone ${zid} 电磁阀已开启 (${dur}s)` : `Zone ${zid} 电磁阀已关闭`);
          await refreshAll();
        } catch (err) {
          showToast(`操作失败: ${err.message}`);
        }
      });
    });

    grid.querySelectorAll('.btn-zone-config').forEach((btn) => {
      btn.addEventListener('click', () => openZoneModal(Number(btn.dataset.zone)));
    });
  }

  function renderPower(st) {
    $('pwr-next-sleep').textContent = `${st.next_sleep_sec} 秒`;
    if (powerFormDirty) return;
    $('pwr-sleep-en').checked = !!st.power.deep_sleep_enabled;
    $('pwr-active-high').checked = !!st.power.valve_active_high;
    $('pwr-wake-int').value = st.power.wake_interval_sec;
    $('pwr-web-win').value = st.power.web_window_sec;
    $('pwr-low-bat').value = st.power.low_bat_cutoff_mv;
    $('pwr-max-valves').value = st.power.max_concurrent_valves;
    $('pwr-wifi-sync').value = st.power.wifi_sync_interval_sec;
  }

  function renderHistory() {
    const filter = $('hist-filter-zone').value;
    const rows = historyCache.filter((h) => filter === 'all' || String(h.zone_id) === filter);
    const tbody = $('history-tbody');
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="empty-cell">暂无浇水记录</td></tr>';
      return;
    }
    tbody.innerHTML = rows.map((h) => `
      <tr>
        <td>${fmtEpoch(h.timestamp)}</td>
        <td>Zone ${h.zone_id}</td>
        <td>${TRIG_LABELS[h.trigger] || h.trigger}</td>
        <td><span class="badge ${h.result === 'completed' || h.result === 'stopped_moisture' ? 'badge-idle' : 'badge-queue'}">${RES_LABELS[h.result] || h.result}</span></td>
        <td>${h.duration_sec} s</td>
        <td>${h.moisture_before}% &rarr; ${h.moisture_after}%</td>
        <td>${(h.vbat_mv / 1000).toFixed(2)} V</td>
      </tr>`).join('');
  }

  function renderDayChips(slotIdx) {
    const host = $(`ez-s${slotIdx}-days`);
    host.innerHTML = DAY_LABELS.map((lbl, bit) => {
      const on = (modalDays[slotIdx] & (1 << bit)) !== 0;
      return `<button type="button" class="day-chip ${on ? 'on' : ''}" data-slot="${slotIdx}" data-bit="${bit}">周${lbl}</button>`;
    }).join('');
    host.querySelectorAll('.day-chip').forEach((chip) => {
      chip.addEventListener('click', () => {
        const s = Number(chip.dataset.slot);
        const b = Number(chip.dataset.bit);
        modalDays[s] ^= (1 << b);
        renderDayChips(s);
      });
    });
  }

  function openZoneModal(zid) {
    if (!state) return;
    const z = state.zones.find((item) => item.id === zid);
    if (!z) return;
    $('modal-title').textContent = `配置 Zone ${z.id}`;
    $('ez-id').value = z.id;
    $('ez-name').value = z.name;
    $('ez-strategy').value = z.strategy;
    $('ez-enabled').checked = z.enabled;
    $('ez-rain-skip').checked = z.rain_skip;
    $('ez-low').value = z.moisture_low_pct;
    $('ez-high').value = z.moisture_high_pct;
    $('ez-emerg').value = z.emergency_low_pct;
    $('ez-maxrun').value = z.max_run_sec;
    $('ez-cooldown').value = z.cooldown_sec;
    $('ez-drymv').value = z.dry_mv;
    $('ez-wetmv').value = z.wet_mv;

    [0, 1].forEach((s) => {
      const sc = z.schedules[s] || { enabled: false, days_mask: 0x7f, hour: 7, minute: 0, duration_sec: 180 };
      $(`ez-s${s}-en`).checked = sc.enabled;
      $(`ez-s${s}-time`).value = `${String(sc.hour).padStart(2, '0')}:${String(sc.minute).padStart(2, '0')}`;
      $(`ez-s${s}-dur`).value = sc.duration_sec;
      modalDays[s] = sc.days_mask;
      renderDayChips(s);
    });

    $('zone-modal').classList.remove('hidden');
  }

  function closeZoneModal() {
    $('zone-modal').classList.add('hidden');
  }

  async function refreshStatus() {
    state = await api('GET', '/api/status');
    renderTelemetry(state);
    renderZones(state);
    renderPower(state);
  }

  async function refreshHistory() {
    const res = await api('GET', '/api/history');
    historyCache = res.history || [];
    renderHistory();
  }

  async function refreshWifi() {
    const res = await api('GET', '/api/wifi');
    $('wifi-ssid').value = res.ssid || '';
    $('wifi-tz').value = res.tz || 'CST-8';
    $('wifi-ntp1').value = res.ntp_primary || 'ntp.aliyun.com';
    $('wifi-ntp2').value = res.ntp_secondary || 'pool.ntp.org';
    const list = $('wifi-scan-list');
    if (!res.scan || !res.scan.length) {
      list.innerHTML = '<li class="muted">未扫描到附近 2.4GHz 热点</li>';
      return;
    }
    list.innerHTML = res.scan.map((ap) => `
      <li class="scan-item" data-ssid="${esc(ap.ssid)}">
        <strong>${esc(ap.ssid)}</strong>
        <span class="muted">${ap.rssi} dBm</span>
      </li>`).join('');
    list.querySelectorAll('.scan-item').forEach((li) => {
      li.addEventListener('click', () => {
        $('wifi-ssid').value = li.dataset.ssid;
        showToast(`已填入 SSID: ${li.dataset.ssid}`);
      });
    });
  }

  async function refreshAll() {
    await Promise.all([refreshStatus(), refreshHistory()]);
  }

  function initEvents() {
    document.querySelectorAll('.tab').forEach((tab) => {
      tab.addEventListener('click', () => {
        document.querySelectorAll('.tab').forEach((t) => t.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach((p) => p.classList.remove('active'));
        tab.classList.add('active');
        $(`tab-${tab.dataset.tab}`).classList.add('active');
        if (tab.dataset.tab === 'history') refreshHistory();
        if (tab.dataset.tab === 'wifi') refreshWifi();
      });
    });

    document.querySelectorAll('.mode-btn').forEach((btn) => {
      btn.addEventListener('click', async () => {
        try {
          await api('POST', '/api/mode', { mode: btn.dataset.mode });
          showToast(btn.dataset.mode === 'auto' ? '已切换至自动模式' : '已切换至手动模式');
          await refreshAll();
        } catch (err) {
          showToast(`模式切换失败: ${err.message}`);
        }
      });
    });

    $('btn-estop').addEventListener('click', async () => {
      try {
        await api('POST', '/api/zones/stop-all');
        showToast('已执行全部电磁阀急停');
        await refreshAll();
      } catch (err) {
        showToast(`急停失败: ${err.message}`);
      }
    });

    $('btn-sample').addEventListener('click', async () => {
      try {
        await api('POST', '/api/sensors/sample');
        showToast('传感器实时采样完成');
        await refreshStatus();
      } catch (err) {
        showToast(`采样失败: ${err.message}`);
      }
    });

    $('hist-filter-zone').addEventListener('change', renderHistory);
    $('btn-refresh-hist').addEventListener('click', refreshHistory);
    $('btn-clear-hist').addEventListener('click', async () => {
      await api('DELETE', '/api/history');
      showToast('浇水日志已清空');
      await refreshHistory();
    });

    $('form-power').addEventListener('input', () => { powerFormDirty = true; });
    $('form-power').addEventListener('submit', async (ev) => {
      ev.preventDefault();
      try {
        await api('PUT', '/api/power', {
          deep_sleep_enabled: $('pwr-sleep-en').checked,
          valve_active_high: $('pwr-active-high').checked,
          wake_interval_sec: Number($('pwr-wake-int').value),
          web_window_sec: Number($('pwr-web-win').value),
          low_bat_cutoff_mv: Number($('pwr-low-bat').value),
          max_concurrent_valves: Number($('pwr-max-valves').value),
          wifi_sync_interval_sec: Number($('pwr-wifi-sync').value)
        });
        powerFormDirty = false;
        showToast('电源与深度睡眠配置已保存');
        await refreshStatus();
      } catch (err) {
        showToast(`保存失败: ${err.message}`);
      }
    });

    $('btn-scan-wifi').addEventListener('click', refreshWifi);
    $('form-wifi').addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const payload = {
        ssid: $('wifi-ssid').value.trim(),
        tz: $('wifi-tz').value.trim(),
        ntp_primary: $('wifi-ntp1').value.trim(),
        ntp_secondary: $('wifi-ntp2').value.trim()
      };
      const pass = $('wifi-pass').value;
      if (pass.length > 0) payload.password = pass;
      try {
        await api('POST', '/api/wifi', payload);
        $('wifi-pass').value = '';
        showToast('WiFi 与 NTP 配置已保存');
      } catch (err) {
        showToast(`保存失败: ${err.message}`);
      }
    });

    $('btn-modal-close').addEventListener('click', closeZoneModal);
    $('btn-modal-cancel').addEventListener('click', closeZoneModal);
    $('modal-close-bg').addEventListener('click', closeZoneModal);

    $('form-zone-edit').addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const zid = Number($('ez-id').value);
      const parseTime = (val) => {
        const parts = (val || '07:00').split(':');
        return { hour: Number(parts[0]) || 0, minute: Number(parts[1]) || 0 };
      };
      const t0 = parseTime($('ez-s0-time').value);
      const t1 = parseTime($('ez-s1-time').value);
      const payload = {
        enabled: $('ez-enabled').checked,
        name: $('ez-name').value.trim(),
        strategy: $('ez-strategy').value,
        rain_skip: $('ez-rain-skip').checked,
        moisture_low_pct: Number($('ez-low').value),
        moisture_high_pct: Number($('ez-high').value),
        emergency_low_pct: Number($('ez-emerg').value),
        max_run_sec: Number($('ez-maxrun').value),
        cooldown_sec: Number($('ez-cooldown').value),
        dry_mv: Number($('ez-drymv').value),
        wet_mv: Number($('ez-wetmv').value),
        schedules: [
          { enabled: $('ez-s0-en').checked, days_mask: modalDays[0], hour: t0.hour, minute: t0.minute, duration_sec: Number($('ez-s0-dur').value) },
          { enabled: $('ez-s1-en').checked, days_mask: modalDays[1], hour: t1.hour, minute: t1.minute, duration_sec: Number($('ez-s1-dur').value) }
        ]
      };
      try {
        await api('PUT', `/api/zones/${zid}`, payload);
        closeZoneModal();
        showToast(`Zone ${zid} 配置已更新`);
        await refreshAll();
      } catch (err) {
        showToast(`保存失败: ${err.message}`);
      }
    });
  }

  initEvents();
  refreshAll().catch((err) => showToast(`连接控制器失败: ${err.message}`));
  setInterval(() => refreshStatus().catch(() => {}), 3000);
})();
