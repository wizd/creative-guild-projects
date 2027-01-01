import type { DashboardSnapshot, HvacMode, RoomProbe, ScheduleBlock } from '../shared/types.js';
import { renderEnergyCharts, renderKpis, renderTelemetryTable } from './components/energy-charts.js';
import { renderRoomFusion } from './components/room-fusion.js';
import { renderRotaryDial } from './components/rotary-dial.js';
import { renderScheduleEditor } from './components/schedule-editor.js';

const I18N: Record<'zh' | 'en', Record<string, string>> = {
  zh: {
    subtitle: '开源旋钮圆形屏智能温控器 · 24VAC SELV 舒适度与节能调度中枢',
    selvBadge: '24VAC 光耦隔离 · 5V SELV 磁吸底座',
    dialTitle: '旋钮远程控温表盘',
    dialHint: '拖动香槟外环 / 滚轮 / 按钮调温，实时同步 24VAC 光耦继电器',
    ecoAway: '离家 Eco',
    relayTitle: '24VAC 光耦继电器输出 & 防短循环保护',
    relayHeat: '制热',
    relayCool: '制冷压缩机',
    relayFan: '送风风机',
    relayOb: '四通换向',
    simStep: '模拟运行 +15 分钟',
    simShortCycle: '触发 5 分钟防短循环演示',
    irWake: '红外接近唤醒测试',
    analyticsTitle: '24 小时温湿度与启停能耗分析',
    analyticsHint: '单坐标轴分面可视化（CVD 色盲友好校验），悬停查看逐小时详情',
    chartView: '图表',
    tableView: '数据表',
    scheduleTitle: '7 天可视化温度节能日程',
    scheduleHint: '分时段设定采暖/制冷与 Eco 谷电区间，自动持久化至 SQLite',
    copyWeekdays: '同步当前日至工作日',
    fusionTitle: '多房间副探头融合模拟',
    fusionHint: '支持 SHT41 本机自发热补偿、权重调节、有人 1.5× 加权与新增副探头',
  },
  en: {
    subtitle: 'Open-Source Rotary-Bezel Smart Wall Thermostat · 24VAC SELV Comfort & Energy Hub',
    selvBadge: '24VAC Opto-Isolated · 5V SELV Magnetic Dock',
    dialTitle: 'Rotary Control Dial',
    dialHint: 'Drag champagne bezel, scroll, or step ±0.5°C to control 24VAC opto-relays',
    ecoAway: 'Away Eco',
    relayTitle: '24VAC Opto-Relay Outputs & Short-Cycle Guard',
    relayHeat: 'Heat',
    relayCool: 'Cool Comp',
    relayFan: 'Blower Fan',
    relayOb: 'Reversing',
    simStep: 'Simulate +15 min',
    simShortCycle: 'Test 5m Short-Cycle Guard',
    irWake: 'IR Proximity Wake',
    analyticsTitle: '24-Hour Climate & HVAC Runtime Analytics',
    analyticsHint: 'Single-axis CVD-validated panels; hover any point for hourly details',
    chartView: 'Charts',
    tableView: 'Table',
    scheduleTitle: '7-Day Visual Energy Schedule',
    scheduleHint: 'Configure Wake / Away Eco / Home / Sleep periods persisted in SQLite',
    copyWeekdays: 'Copy Day to Mon–Fri',
    fusionTitle: 'Multi-Room Satellite Probe Fusion',
    fusionHint: 'SHT41 self-heating compensation, room weighting, 1.5× occupancy boost & add probes',
  },
};

let snapshot: DashboardSnapshot | null = null;
let selectedDay = 0;
let lang: 'zh' | 'en' = 'zh';
let viewMode: 'chart' | 'table' = 'chart';

async function apiJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as T;
}

function applyLanguage(): void {
  const dict = I18N[lang];
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';
  document.querySelectorAll<HTMLElement>('[data-i18n]').forEach((el) => {
    const key = el.dataset.i18n;
    if (key && dict[key]) el.textContent = dict[key];
  });
}

function renderAll(): void {
  if (!snapshot) return;
  const st = snapshot.state;

  // 1. Rotary Dial
  const dialMount = document.getElementById('rotary-dial-mount');
  if (dialMount) {
    renderRotaryDial(dialMount, st, lang, {
      onChangeTarget: (newTempC) => {
        void apiJson<DashboardSnapshot>('/api/thermostat', {
          method: 'PATCH',
          body: JSON.stringify({ target_temp_c: newTempC }),
        }).then((s) => {
          snapshot = s;
          renderAll();
        });
      },
    });
  }

  // 2. Mode buttons & Eco toggle
  document.querySelectorAll<HTMLButtonElement>('.mode-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.mode === st.mode);
  });
  const ecoBtn = document.getElementById('btn-eco-toggle');
  ecoBtn?.classList.toggle('active', st.preset === 'eco_away');

  // 3. Relay chips & Short-Cycle Guard indicator
  const guardPill = document.getElementById('guard-pill');
  if (guardPill) {
    if (st.lockout_remaining_s > 0) {
      const m = Math.floor(st.lockout_remaining_s / 60);
      const sec = String(st.lockout_remaining_s % 60).padStart(2, '0');
      guardPill.textContent =
        lang === 'zh' ? `⏱ 压缩机保护锁定 ${m}:${sec}` : `⏱ Comp Lockout ${m}:${sec}`;
      guardPill.classList.add('locked');
    } else {
      guardPill.textContent = lang === 'zh' ? '✓ 5 分钟防短循环就绪' : '✓ 5m Comp Guard Ready';
      guardPill.classList.remove('locked');
    }
  }

  const relayClasses: Record<string, [boolean, string]> = {
    w_heat: [st.relays.w_heat, 'on-heat'],
    y_cool: [st.relays.y_cool, 'on-cool'],
    g_fan: [st.relays.g_fan, 'on-fan'],
    ob_reversing: [st.relays.ob_reversing, 'on-cool'],
  };
  document.querySelectorAll<HTMLElement>('.relay-chip').forEach((chip) => {
    const key = chip.dataset.relay ?? '';
    chip.classList.remove('on-heat', 'on-cool', 'on-fan');
    const info = relayClasses[key];
    if (info && info[0]) chip.classList.add(info[1]);
  });

  // 4. Analytics KPIs + Charts / Table
  const kpiMount = document.getElementById('kpi-row');
  if (kpiMount) renderKpis(kpiMount, snapshot.energy, lang);

  const chartsMount = document.getElementById('charts-mount');
  const tableMount = document.getElementById('table-mount');
  if (chartsMount && tableMount) {
    renderEnergyCharts(chartsMount, snapshot.telemetry, lang);
    renderTelemetryTable(tableMount, snapshot.telemetry, lang);
    chartsMount.classList.toggle('hidden', viewMode !== 'chart');
    tableMount.classList.toggle('hidden', viewMode !== 'table');
  }

  // 5. 7-Day Visual Schedule Editor
  const schedMount = document.getElementById('schedule-mount');
  if (schedMount) {
    renderScheduleEditor(schedMount, snapshot.schedule, selectedDay, lang, {
      onSelectDay: (day) => {
        selectedDay = day;
        renderAll();
      },
      onSaveDay: async (day: number, blocks: ScheduleBlock[]) => {
        snapshot = await apiJson<DashboardSnapshot>(`/api/schedule/${day}`, {
          method: 'PUT',
          body: JSON.stringify({ blocks }),
        });
        renderAll();
      },
    });
  }

  // 6. Multi-Room Sensor Fusion
  const fusionPill = document.getElementById('fusion-summary-pill');
  if (fusionPill) {
    fusionPill.textContent = `${lang === 'zh' ? '融合室温' : 'Fused'}: ${st.fused_temp_c.toFixed(2)} °C`;
  }
  const fusionMount = document.getElementById('fusion-mount');
  if (fusionMount) {
    renderRoomFusion(fusionMount, st, snapshot.probes, lang, {
      onUpdateProbe: async (id: number, patch: Partial<RoomProbe>) => {
        const res = await apiJson<{ snapshot: DashboardSnapshot }>(`/api/probes/${id}`, {
          method: 'PATCH',
          body: JSON.stringify(patch),
        });
        snapshot = res.snapshot;
        renderAll();
      },
      onCreateProbe: async (input) => {
        const res = await apiJson<{ snapshot: DashboardSnapshot }>('/api/probes', {
          method: 'POST',
          body: JSON.stringify(input),
        });
        snapshot = res.snapshot;
        renderAll();
      },
      onDeleteProbe: async (id: number) => {
        snapshot = await apiJson<DashboardSnapshot>(`/api/probes/${id}`, { method: 'DELETE' });
        renderAll();
      },
    });
  }
}

function wireStaticControls(): void {
  document.querySelectorAll<HTMLButtonElement>('.mode-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const mode = btn.dataset.mode as HvacMode;
      void apiJson<DashboardSnapshot>('/api/thermostat', {
        method: 'PATCH',
        body: JSON.stringify({ mode }),
      }).then((s) => {
        snapshot = s;
        renderAll();
      });
    });
  });

  document.getElementById('btn-eco-toggle')?.addEventListener('click', () => {
    if (!snapshot) return;
    const nextPreset = snapshot.state.preset === 'eco_away' ? 'hold' : 'eco_away';
    void apiJson<DashboardSnapshot>('/api/thermostat', {
      method: 'PATCH',
      body: JSON.stringify({ preset: nextPreset }),
    }).then((s) => {
      snapshot = s;
      renderAll();
    });
  });

  document.getElementById('btn-sim-step')?.addEventListener('click', () => {
    void apiJson<DashboardSnapshot>('/api/simulate/step', {
      method: 'POST',
      body: JSON.stringify({ minutes: 15 }),
    }).then((s) => {
      snapshot = s;
      renderAll();
    });
  });

  document.getElementById('btn-short-cycle')?.addEventListener('click', () => {
    void apiJson<DashboardSnapshot>('/api/simulate/short-cycle-test', { method: 'POST' }).then((s) => {
      snapshot = s;
      renderAll();
    });
  });

  document.getElementById('btn-ir-wake')?.addEventListener('click', () => {
    if (!snapshot) return;
    const nextAwake = !snapshot.state.proximity_awake;
    void apiJson<DashboardSnapshot>('/api/thermostat', {
      method: 'PATCH',
      body: JSON.stringify({ proximity_awake: nextAwake, backlight_duty: nextAwake ? 0.9 : 0.08 }),
    }).then((s) => {
      snapshot = s;
      renderAll();
    });
  });

  document.getElementById('btn-copy-weekdays')?.addEventListener('click', () => {
    void apiJson<DashboardSnapshot>('/api/schedule/copy-weekdays', {
      method: 'POST',
      body: JSON.stringify({ source_day: selectedDay }),
    }).then((s) => {
      snapshot = s;
      renderAll();
    });
  });

  const chartBtn = document.getElementById('view-chart-btn');
  const tableBtn = document.getElementById('view-table-btn');
  chartBtn?.addEventListener('click', () => {
    viewMode = 'chart';
    chartBtn.classList.add('active');
    tableBtn?.classList.remove('active');
    renderAll();
  });
  tableBtn?.addEventListener('click', () => {
    viewMode = 'table';
    tableBtn.classList.add('active');
    chartBtn?.classList.remove('active');
    renderAll();
  });

  const themeBtn = document.getElementById('btn-theme');
  themeBtn?.addEventListener('click', () => {
    const cur = document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark';
    const next = cur === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    themeBtn.textContent = next === 'dark' ? '☀ Light' : '☾ Dark';
  });

  document.getElementById('btn-lang')?.addEventListener('click', () => {
    lang = lang === 'zh' ? 'en' : 'zh';
    applyLanguage();
    renderAll();
  });
}

async function boot(): Promise<void> {
  wireStaticControls();
  applyLanguage();
  snapshot = await apiJson<DashboardSnapshot>('/api/snapshot');
  renderAll();

  // Live SSE sync across browser tabs & external MQTT/API actions
  const es = new EventSource('/api/events');
  es.addEventListener('snapshot', (ev) => {
    try {
      snapshot = JSON.parse((ev as MessageEvent).data) as DashboardSnapshot;
      renderAll();
    } catch {
      // ignore malformed SSE frame
    }
  });
}

void boot();
