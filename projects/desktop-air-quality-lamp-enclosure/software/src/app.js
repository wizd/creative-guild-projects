(() => {
  'use strict';

  const SVG_NS = 'http://www.w3.org/2000/svg';

  const state = {
    range: '24h',
    metric: 'aqi',
    standard: 'cn',
    view: 'chart',
    status: null,
    history: [],
    activeIndex: -1,
    testMode: 'auto',
    ringPhase: 0,
    configLoaded: false,
  };

  const BAND_META = {
    good:     { zh: '优 · Good',        ringZh: '呼吸', desc: '绿色呼吸灯', rgb: [0, 220, 70],   icon: 'M3.5 8.5 6.5 11.5 12.5 4.5' },
    moderate: { zh: '良 · Moderate',    ringZh: '常亮', desc: '黄色常亮',   rgb: [255, 195, 0],  icon: 'M8 3.5v5M8 11.5h.01' },
    light:    { zh: '轻度污染 · Light', ringZh: '常亮', desc: '橙色常亮',   rgb: [255, 88, 0],   icon: 'M8 2.5 14 13H2L8 2.5ZM8 6.5v3M8 11.2h.01' },
    medium:   { zh: '中度污染 · Medium',ringZh: '常亮', desc: '红色常亮',   rgb: [255, 20, 10],  icon: 'M8 2.5 14 13H2L8 2.5ZM8 6.5v3M8 11.2h.01' },
    heavy:    { zh: '重度污染 · Heavy', ringZh: '闪烁', desc: '紫色闪烁',   rgb: [180, 0, 255],  icon: 'M4 4l8 8M12 4l-8 8' },
  };

  const $ = (id) => document.getElementById(id);

  function svgEl(tag, attrs = {}) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      el.setAttribute(k, String(v));
    }
    return el;
  }

  function formatTime(epochSec, includeSeconds = false) {
    if (!epochSec) return '--:--';
    const d = new Date(epochSec * 1000);
    const pad = (n) => String(n).padStart(2, '0');
    if (epochSec < 1700000000) {
      const m = Math.floor(epochSec / 60);
      const s = epochSec % 60;
      return `+${pad(Math.floor(m / 60))}:${pad(m % 60)}${includeSeconds ? ':' + pad(s) : ''}`;
    }
    return `${pad(d.getHours())}:${pad(d.getMinutes())}${includeSeconds ? ':' + pad(d.getSeconds()) : ''}`;
  }

  function formatUptime(sec) {
    const d = Math.floor(sec / 86400);
    const h = Math.floor((sec % 86400) / 3600);
    const m = Math.floor((sec % 3600) / 60);
    if (d > 0) return `${d}d ${h}h ${m}m`;
    if (h > 0) return `${h}h ${m}m`;
    return `${m}m ${sec % 60}s`;
  }

  function bandFromAqi(aqi) {
    if (aqi <= 50) return 'good';
    if (aqi <= 100) return 'moderate';
    if (aqi <= 150) return 'light';
    if (aqi <= 200) return 'medium';
    return 'heavy';
  }

  // Theme management (honors OS preference + manual toggle)
  function initTheme() {
    const saved = localStorage.getItem('myco_theme');
    if (saved === 'dark' || saved === 'light') {
      document.documentElement.setAttribute('data-theme', saved);
    }
    syncThemeButton();
    $('btn-theme').addEventListener('click', () => {
      const isDark = getEffectiveTheme() === 'dark';
      const next = isDark ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem('myco_theme', next);
      syncThemeButton();
      renderChart();
    });
  }

  function getEffectiveTheme() {
    const attr = document.documentElement.getAttribute('data-theme');
    if (attr === 'dark' || attr === 'light') return attr;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches
      ? 'dark'
      : 'light';
  }

  function syncThemeButton() {
    const isDark = getEffectiveTheme() === 'dark';
    $('theme-label').textContent = isDark ? '浅色' : '深色';
  }

  // Build 12 WS2812B LED dots around ring
  function initLedRing() {
    const group = $('led-ring-dots');
    group.textContent = '';
    for (let i = 0; i < 12; i++) {
      const angle = (i / 12) * Math.PI * 2 - Math.PI / 2;
      const cx = 70 + Math.cos(angle) * 56;
      const cy = 70 + Math.sin(angle) * 56;
      const dot = svgEl('circle', {
        cx: cx.toFixed(1),
        cy: cy.toFixed(1),
        r: '5.5',
        fill: '#0ca30c',
      });
      group.appendChild(dot);
    }
  }

  function animateLedRing(ts) {
    const st = state.status;
    const dots = $('led-ring-dots').children;
    if (st && dots.length === 12) {
      const led = st.led || {};
      const enabled = led.enabled !== false && (led.brightness ?? 115) > 0;
      const activeBand = state.testMode !== 'auto'
        ? state.testMode
        : bandFromAqi(state.standard === 'cn' ? st.aqi_cn : st.aqi_us);
      const meta = BAND_META[activeBand] || BAND_META.good;
      const [r, g, b] = led.rgb || meta.rgb;
      let alpha = enabled ? Math.max(0.25, (led.brightness ?? 115) / 255) : 0.08;
      if (enabled) {
        if (led.effect === 'breathing' || activeBand === 'good') {
          const wave = 0.5 - 0.5 * Math.cos((ts % 4000) / 4000 * Math.PI * 2);
          alpha *= (0.35 + 0.65 * wave);
        } else if (led.effect === 'blinking' || activeBand === 'heavy') {
          const t = ts % 1000;
          alpha *= (t < 460 ? 1.0 : 0.14);
        }
      }
      const fill = enabled
        ? `rgba(${r}, ${g}, ${b}, ${alpha.toFixed(3)})`
        : 'rgba(137, 135, 129, 0.25)';
      for (let i = 0; i < 12; i++) {
        dots[i].setAttribute('fill', fill);
      }
    }
    requestAnimationFrame(animateLedRing);
  }

  // Render live status into hero + stat tiles + device info
  function renderStatus() {
    const st = state.status;
    if (!st) return;

    const isCn = state.standard === 'cn';
    const aqi = isCn ? st.aqi_cn : st.aqi_us;
    const altAqi = isCn ? st.aqi_us : st.aqi_cn;
    const band = bandFromAqi(aqi);
    const meta = BAND_META[band] || BAND_META.good;

    $('hdr-mdns').textContent = `http://${st.device?.hostname || 'airlight'}.local`;
    $('hero-standard').textContent = isCn ? '中国 HJ 633' : 'US EPA (2024)';
    $('hero-aqi').textContent = st.sensor?.ok === false ? '--' : String(aqi);
    $('hero-badge').setAttribute('data-level', band);
    $('hero-badge-icon').innerHTML = `<path d="${meta.icon}"/>`;
    $('hero-level-label').textContent = meta.zh;
    $('hero-primary').textContent = st.primary === 'None' ? '无' : (st.primary || '无');
    $('hero-updated').textContent = formatTime(st.timestamp || Math.floor(Date.now() / 1000), true);
    $('hero-alt-std').textContent = isCn ? `对照 US EPA AQI ${altAqi}` : `对照中国 HJ 633 AQI ${altAqi}`;

    $('val-pm25').textContent = String(st.pm2_5 ?? '--');
    $('val-pm10').textContent = String(st.pm10 ?? '--');
    $('val-pm1').textContent = String(st.pm1_0 ?? '--');
    $('val-iaqi25').textContent = String(isCn ? (st.iaqi_pm25_cn ?? '--') : (st.iaqi_pm25_us ?? '--'));
    $('val-iaqi10').textContent = String(isCn ? (st.iaqi_pm10_cn ?? '--') : (st.iaqi_pm10_us ?? '--'));

    // LED panel sync
    const led = st.led || {};
    const pct = Math.round(((led.brightness ?? 115) / 255) * 100);
    const effBand = state.testMode !== 'auto' ? state.testMode : band;
    const effMeta = BAND_META[effBand] || BAND_META.good;
    $('ring-effect-zh').textContent = led.enabled === false ? '已关' : effMeta.ringZh;
    $('ring-bright-text').textContent = `${pct}%`;
    $('ring-color-desc').textContent = led.enabled === false ? '灯环关闭' : effMeta.desc;
    $('ring-ma').textContent = String(led.est_current_ma ?? '--');

    $('chk-led-on').checked = led.enabled !== false;
    $('rng-brightness').value = String(led.brightness ?? 115);
    $('lbl-brightness').textContent = `${pct}%`;

    // Device telemetry
    $('meta-ip').textContent = st.wifi?.ip || '--';
    $('meta-rssi').textContent = st.wifi?.rssi != null ? `${st.wifi.rssi} dBm` : '--';
    $('meta-uptime').textContent = formatUptime(st.uptime_s || 0);
    $('meta-frames').textContent = `${st.sensor?.valid_frames ?? 0} 正常 / ${st.sensor?.error_frames ?? 0} 误码`;
    $('meta-mqtt').textContent = st.mqtt?.enabled
      ? (st.mqtt.connected ? '已连接' : '重连中')
      : '未启用';
    $('meta-ver').textContent = st.device?.version || '1.0.0';
  }

  // Render 24h / 6h / 1h SVG trend chart (single Y-axis, 2px lines, hairline grid, crosshair tooltip)
  function renderChart() {
    const pts = state.history;
    const svg = $('trend-svg');
    const legend = $('chart-legend');
    const rangeLabel = state.range === '1h' ? '过去 1 小时' : (state.range === '6h' ? '过去 6 小时' : '过去 24 小时');
    const isAqi = state.metric === 'aqi';
    const isCn = state.standard === 'cn';

    $('stat-window-label').textContent = `${state.range} 峰值 / 均值 AQI`;
    $('chart-title').textContent = isAqi
      ? `${rangeLabel} AQI 趋势（${isCn ? '中国 HJ 633' : 'US EPA'}）`
      : `${rangeLabel} PM2.5 与 PM10 浓度（µg/m³）`;

    // Summary stat tile
    if (pts.length > 0) {
      const aqiVals = pts.map((p) => (isCn ? p.aqi_cn : p.aqi_us));
      const peak = Math.max(...aqiVals);
      const min = Math.min(...aqiVals);
      const avg = Math.round(aqiVals.reduce((a, b) => a + b, 0) / aqiVals.length);
      $('val-peak').textContent = String(peak);
      $('val-avg').textContent = String(avg);
      $('val-min').textContent = String(min);
      $('val-pts').textContent = String(pts.length);
    }

    // Legend: hidden for single series (AQI), visible for 2 series (PM2.5 & PM10)
    legend.textContent = '';
    if (isAqi) {
      legend.hidden = true;
    } else {
      legend.hidden = false;
      const items = [
        { name: 'PM2.5', color: 'var(--series-1)' },
        { name: 'PM10',  color: 'var(--series-2)' },
      ];
      for (const it of items) {
        const span = document.createElement('span');
        span.className = 'legend-item';
        const line = document.createElement('span');
        line.className = 'legend-line';
        line.style.background = it.color;
        const txt = document.createElement('span');
        txt.textContent = it.name;
        span.append(line, txt);
        legend.appendChild(span);
      }
    }

    renderTable(pts, isCn);

    // SVG dimensions
    const width = Math.max(320, Math.floor(svg.getBoundingClientRect().width || 880));
    const height = 270;
    svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
    svg.textContent = '';

    if (pts.length === 0) {
      const empty = svgEl('text', {
        x: width / 2,
        y: height / 2,
        'text-anchor': 'middle',
        class: 'axis-text',
      });
      empty.textContent = '正在采集传感器历史数据…';
      svg.appendChild(empty);
      return;
    }

    const pad = { top: 20, right: 48, bottom: 30, left: 42 };
    const plotW = width - pad.left - pad.right;
    const plotH = height - pad.top - pad.bottom;

    const s1 = pts.map((p) => (isAqi ? (isCn ? p.aqi_cn : p.aqi_us) : p.pm25));
    const s2 = isAqi ? null : pts.map((p) => p.pm10);

    const rawMax = Math.max(...s1, ...(s2 || [0]), isAqi ? 100 : 50);
    const step = rawMax <= 100 ? 25 : (rawMax <= 250 ? 50 : 100);
    const yMax = Math.ceil(rawMax / step) * step;

    const xAt = (i) => pts.length === 1
      ? pad.left + plotW / 2
      : pad.left + (i / (pts.length - 1)) * plotW;
    const yAt = (v) => pad.top + plotH - (v / yMax) * plotH;

    // Horizontal hairline gridlines (solid 1px, recessive)
    for (let v = 0; v <= yMax; v += step) {
      const y = yAt(v);
      svg.appendChild(svgEl('line', {
        x1: pad.left,
        x2: pad.left + plotW,
        y1: y.toFixed(1),
        y2: y.toFixed(1),
        stroke: v === 0 ? 'var(--baseline)' : 'var(--gridline)',
        'stroke-width': '1',
      }));
      const lbl = svgEl('text', {
        x: pad.left - 8,
        y: (y + 4).toFixed(1),
        'text-anchor': 'end',
        class: 'axis-text',
      });
      lbl.textContent = String(v);
      svg.appendChild(lbl);
    }

    // Subtle AQI band reference ticks on right margin in AQI mode
    if (isAqi) {
      const refs = [
        { v: 50,  tag: '优' },
        { v: 100, tag: '良' },
        { v: 150, tag: '轻' },
        { v: 200, tag: '中' },
      ];
      for (const rf of refs) {
        if (rf.v > yMax) continue;
        const y = yAt(rf.v);
        const tag = svgEl('text', {
          x: pad.left + plotW + 8,
          y: (y + 3.5).toFixed(1),
          class: 'ref-label',
        });
        tag.textContent = rf.tag;
        svg.appendChild(tag);
      }
    }

    // X-axis ticks (responsive count to avoid crowding on narrow viewports)
    const maxTicks = width < 480 ? 4 : 6;
    const tickCount = Math.min(maxTicks, pts.length);
    for (let k = 0; k < tickCount; k++) {
      const idx = tickCount === 1 ? 0 : Math.round((k / (tickCount - 1)) * (pts.length - 1));
      const x = xAt(idx);
      const tLbl = svgEl('text', {
        x: x.toFixed(1),
        y: height - 8,
        'text-anchor': k === 0 ? 'start' : (k === tickCount - 1 ? 'end' : 'middle'),
        class: 'axis-text',
      });
      tLbl.textContent = formatTime(pts[idx].t);
      svg.appendChild(tLbl);
    }

    const buildPath = (arr) => arr
      .map((v, i) => `${i === 0 ? 'M' : 'L'}${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`)
      .join(' ');

    // Subtle 10% area wash for single-series AQI
    if (isAqi && pts.length > 1) {
      const areaD = `${buildPath(s1)} L${xAt(pts.length - 1).toFixed(1)},${yAt(0).toFixed(1)} L${xAt(0).toFixed(1)},${yAt(0).toFixed(1)} Z`;
      svg.appendChild(svgEl('path', {
        d: areaD,
        fill: 'var(--series-1-wash)',
      }));
    }

    // Series 2 (PM10) first so Series 1 sits crisply above
    if (s2) {
      svg.appendChild(svgEl('path', {
        d: buildPath(s2),
        fill: 'none',
        stroke: 'var(--series-2)',
        'stroke-width': '2',
        'stroke-linecap': 'round',
        'stroke-linejoin': 'round',
      }));
    }

    // Series 1 (AQI or PM2.5)
    svg.appendChild(svgEl('path', {
      d: buildPath(s1),
      fill: 'none',
      stroke: 'var(--series-1)',
      'stroke-width': '2',
      'stroke-linecap': 'round',
      'stroke-linejoin': 'round',
    }));

    // Selective direct labels: latest endpoint (+ peak in AQI mode if distinct)
    const lastIdx = pts.length - 1;
    const endDot = (val, color) => {
      svg.appendChild(svgEl('circle', {
        cx: xAt(lastIdx).toFixed(1),
        cy: yAt(val).toFixed(1),
        r: '4.5',
        fill: color,
        stroke: 'var(--surface-1)',
        'stroke-width': '2',
      }));
    };
    endDot(s1[lastIdx], 'var(--series-1)');
    if (s2) {
      endDot(s2[lastIdx], 'var(--series-2)');
    } else {
      // Peak annotation when peak is separated from the right edge
      let peakIdx = 0;
      for (let i = 1; i < s1.length; i++) {
        if (s1[i] > s1[peakIdx]) peakIdx = i;
      }
      if (peakIdx > 1 && peakIdx < lastIdx - 2) {
        svg.appendChild(svgEl('circle', {
          cx: xAt(peakIdx).toFixed(1),
          cy: yAt(s1[peakIdx]).toFixed(1),
          r: '4',
          fill: 'var(--series-1)',
          stroke: 'var(--surface-1)',
          'stroke-width': '2',
        }));
        const pkTxt = svgEl('text', {
          x: xAt(peakIdx).toFixed(1),
          y: Math.max(13, yAt(s1[peakIdx]) - 8).toFixed(1),
          'text-anchor': 'middle',
          class: 'direct-label',
        });
        pkTxt.textContent = `峰值 ${s1[peakIdx]}`;
        svg.appendChild(pkTxt);
      }
    }

    // Crosshair & active marker layer
    const crossLine = svgEl('line', {
      y1: pad.top,
      y2: pad.top + plotH,
      stroke: 'var(--baseline)',
      'stroke-width': '1',
      visibility: 'hidden',
    });
    const hoverDot1 = svgEl('circle', {
      r: '5',
      fill: 'var(--series-1)',
      stroke: 'var(--surface-1)',
      'stroke-width': '2',
      visibility: 'hidden',
    });
    const hoverDot2 = svgEl('circle', {
      r: '5',
      fill: 'var(--series-2)',
      stroke: 'var(--surface-1)',
      'stroke-width': '2',
      visibility: 'hidden',
    });
    svg.append(crossLine, hoverDot1, hoverDot2);

    const tooltip = $('chart-tooltip');

    const showHover = (idx) => {
      if (idx < 0 || idx >= pts.length) return;
      state.activeIndex = idx;
      const p = pts[idx];
      const cx = xAt(idx);
      crossLine.setAttribute('x1', cx.toFixed(1));
      crossLine.setAttribute('x2', cx.toFixed(1));
      crossLine.setAttribute('visibility', 'visible');

      hoverDot1.setAttribute('cx', cx.toFixed(1));
      hoverDot1.setAttribute('cy', yAt(s1[idx]).toFixed(1));
      hoverDot1.setAttribute('visibility', 'visible');

      if (s2) {
        hoverDot2.setAttribute('cx', cx.toFixed(1));
        hoverDot2.setAttribute('cy', yAt(s2[idx]).toFixed(1));
        hoverDot2.setAttribute('visibility', 'visible');
      }

      // Build tooltip safely with textContent (never innerHTML with untrusted data)
      tooltip.textContent = '';
      const tDiv = document.createElement('div');
      tDiv.className = 'tt-time';
      tDiv.textContent = formatTime(p.t);
      tooltip.appendChild(tDiv);

      const addRow = (color, valueStr, labelStr) => {
        const row = document.createElement('div');
        row.className = 'tt-row';
        const left = document.createElement('span');
        left.className = 'tt-left';
        const key = document.createElement('span');
        key.className = 'tt-key';
        key.style.background = color;
        const val = document.createElement('span');
        val.className = 'tt-val';
        val.textContent = valueStr;
        left.append(key, val);
        const nm = document.createElement('span');
        nm.className = 'tt-name';
        nm.textContent = labelStr;
        row.append(left, nm);
        tooltip.appendChild(row);
      };

      if (isAqi) {
        const aqiVal = s1[idx];
        const bMeta = BAND_META[bandFromAqi(aqiVal)];
        addRow('var(--series-1)', `${aqiVal} (${bMeta.zh.split(' ')[0]})`, isCn ? 'AQI (CN)' : 'AQI (US)');
        addRow('var(--text-muted)', `${p.pm25} µg/m³`, 'PM2.5');
        addRow('var(--text-muted)', `${p.pm10} µg/m³`, 'PM10');
      } else {
        addRow('var(--series-1)', `${p.pm25} µg/m³`, 'PM2.5');
        addRow('var(--series-2)', `${p.pm10} µg/m³`, 'PM10');
      }

      tooltip.hidden = false;
      const tipW = tooltip.offsetWidth || 180;
      const leftPx = cx + tipW + 16 < width ? cx + 12 : Math.max(8, cx - tipW - 12);
      tooltip.style.left = `${leftPx}px`;
    };

    const hideHover = () => {
      state.activeIndex = -1;
      crossLine.setAttribute('visibility', 'hidden');
      hoverDot1.setAttribute('visibility', 'hidden');
      hoverDot2.setAttribute('visibility', 'hidden');
      tooltip.hidden = true;
    };

    // Transparent full-plot hit overlay so pointer targets X anywhere in the plot
    const hitRect = svgEl('rect', {
      x: pad.left,
      y: pad.top,
      width: plotW,
      height: plotH,
      fill: 'transparent',
    });
    hitRect.addEventListener('pointermove', (ev) => {
      const rect = svg.getBoundingClientRect();
      const relX = ev.clientX - rect.left;
      const ratio = Math.max(0, Math.min(1, (relX - pad.left) / plotW));
      const idx = Math.round(ratio * (pts.length - 1));
      showHover(idx);
    });
    hitRect.addEventListener('pointerleave', hideHover);
    svg.appendChild(hitRect);

    // Keyboard accessibility on SVG
    svg.onkeydown = (ev) => {
      if (ev.key === 'ArrowRight') {
        ev.preventDefault();
        showHover(Math.min(pts.length - 1, state.activeIndex < 0 ? 0 : state.activeIndex + 1));
      } else if (ev.key === 'ArrowLeft') {
        ev.preventDefault();
        showHover(Math.max(0, state.activeIndex < 0 ? pts.length - 1 : state.activeIndex - 1));
      } else if (ev.key === 'Escape') {
        hideHover();
      }
    };
  }

  function renderTable(pts, isCn) {
    const tbody = $('history-tbody');
    tbody.textContent = '';
    const recentFirst = [...pts].reverse();
    for (const p of recentFirst) {
      const aqi = isCn ? p.aqi_cn : p.aqi_us;
      const bMeta = BAND_META[bandFromAqi(aqi)] || BAND_META.good;
      const tr = document.createElement('tr');
      const cells = [
        { text: formatTime(p.t), cls: 'tnum' },
        { text: String(aqi), cls: 'num' },
        { text: bMeta.zh.split(' ')[0], cls: '' },
        { text: String(p.pm25), cls: 'num' },
        { text: String(p.pm10), cls: 'num' },
        { text: String(p.pm1 ?? '--'), cls: 'num' },
      ];
      for (const c of cells) {
        const td = document.createElement('td');
        if (c.cls) td.className = c.cls;
        td.textContent = c.text;
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
  }

  // API helpers
  async function apiJson(url, opts) {
    const res = await fetch(url, opts);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }

  function setConnState(ok, label) {
    $('conn-dot').className = `conn-dot ${ok ? 'ok' : 'err'}`;
    $('conn-text').textContent = label;
  }

  async function refreshStatus() {
    try {
      const data = await apiJson('/api/status');
      state.status = data;
      if (!state.configLoaded && data.standard) {
        state.standard = data.standard;
        syncSegmentGroup('std', state.standard);
      }
      setConnState(true, '实时 · 5s');
      renderStatus();
    } catch {
      setConnState(false, '设备未响应');
    }
  }

  async function refreshHistory() {
    const card = document.querySelector('.chart-card');
    card.classList.add('is-refreshing');
    try {
      const data = await apiJson(`/api/history?range=${encodeURIComponent(state.range)}`);
      state.history = Array.isArray(data.points) ? data.points : [];
      renderChart();
    } catch {
      // Keep previous frame intact on transient error
    } finally {
      card.classList.remove('is-refreshing');
    }
  }

  async function loadConfig() {
    try {
      const cfg = await apiJson('/api/config');
      state.configLoaded = true;
      state.standard = cfg.standard === 'us' ? 'us' : 'cn';
      syncSegmentGroup('std', state.standard);

      $('cfg-hostname').value = cfg.hostname || 'airlight';
      $('cfg-ssid').value = cfg.wifi_ssid || '';
      $('cfg-mqtt-en').checked = Boolean(cfg.mqtt_enabled);
      $('cfg-mqtt-host').value = cfg.mqtt_host || '';
      $('cfg-mqtt-port').value = String(cfg.mqtt_port || 1883);
      $('cfg-mqtt-user').value = cfg.mqtt_user || '';
      $('cfg-mqtt-topic').value = cfg.mqtt_topic || 'myco/airlight';
      $('cfg-mqtt-interval').value = String(cfg.mqtt_interval || 30);
      $('cfg-ha-disc').checked = cfg.ha_discovery !== false;
      syncMqttFieldsState();
    } catch {
      // Ignore if endpoint temporarily unreachable
    }
  }

  function syncMqttFieldsState() {
    $('mqtt-fields').classList.toggle('disabled', !$('cfg-mqtt-en').checked);
  }

  function syncSegmentGroup(attr, value) {
    document.querySelectorAll(`[data-${attr}]`).forEach((btn) => {
      btn.classList.toggle('active', btn.getAttribute(`data-${attr}`) === value);
    });
  }

  function showToast(msg) {
    $('cfg-toast').textContent = msg;
    setTimeout(() => {
      if ($('cfg-toast').textContent === msg) $('cfg-toast').textContent = '';
    }, 3500);
  }

  async function postConfig(payload) {
    const res = await apiJson('/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return res;
  }

  function bindControls() {
    document.querySelectorAll('[data-range]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.range = btn.getAttribute('data-range');
        syncSegmentGroup('range', state.range);
        refreshHistory();
      });
    });

    document.querySelectorAll('[data-metric]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.metric = btn.getAttribute('data-metric');
        syncSegmentGroup('metric', state.metric);
        renderChart();
      });
    });

    document.querySelectorAll('[data-std]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        state.standard = btn.getAttribute('data-std');
        syncSegmentGroup('std', state.standard);
        renderStatus();
        renderChart();
        try {
          await postConfig({ standard: state.standard });
          refreshStatus();
        } catch { /* ignore */ }
      });
    });

    document.querySelectorAll('[data-view]').forEach((btn) => {
      btn.addEventListener('click', () => {
        state.view = btn.getAttribute('data-view');
        syncSegmentGroup('view', state.view);
        $('chart-stage').hidden = state.view !== 'chart';
        $('table-stage').hidden = state.view !== 'table';
        if (state.view === 'chart') renderChart();
      });
    });

    // LED Power & Brightness
    $('chk-led-on').addEventListener('change', async () => {
      try {
        await postConfig({ led_enabled: $('chk-led-on').checked });
        refreshStatus();
      } catch { /* ignore */ }
    });

    let brightTimer = null;
    $('rng-brightness').addEventListener('input', () => {
      const val = Number($('rng-brightness').value);
      $('lbl-brightness').textContent = `${Math.round((val / 255) * 100)}%`;
      clearTimeout(brightTimer);
      brightTimer = setTimeout(async () => {
        try {
          await postConfig({ brightness: val });
          refreshStatus();
        } catch { /* ignore */ }
      }, 180);
    });

    // 5-level LED bench test buttons
    document.querySelectorAll('#led-test-buttons .chip-btn').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const mode = btn.getAttribute('data-test');
        state.testMode = mode;
        document.querySelectorAll('#led-test-buttons .chip-btn').forEach((b) => {
          b.classList.toggle('active', b === btn);
        });
        $('lbl-test-mode').textContent = mode === 'auto'
          ? '当前：自动跟随传感器'
          : `试机模式：${btn.textContent.trim()}`;
        try {
          await apiJson('/api/led/test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ mode }),
          });
          refreshStatus();
        } catch { /* ignore */ }
      });
    });

    $('cfg-mqtt-en').addEventListener('change', syncMqttFieldsState);

    $('cfg-form').addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const payload = {
        hostname: $('cfg-hostname').value.trim() || 'airlight',
        wifi_ssid: $('cfg-ssid').value.trim(),
        wifi_password: $('cfg-wifi-pass').value,
        mqtt_enabled: $('cfg-mqtt-en').checked,
        mqtt_host: $('cfg-mqtt-host').value.trim(),
        mqtt_port: Number($('cfg-mqtt-port').value) || 1883,
        mqtt_user: $('cfg-mqtt-user').value.trim(),
        mqtt_password: $('cfg-mqtt-pass').value,
        mqtt_topic: $('cfg-mqtt-topic').value.trim() || 'myco/airlight',
        mqtt_interval: Number($('cfg-mqtt-interval').value) || 30,
        ha_discovery: $('cfg-ha-disc').checked,
      };
      try {
        await postConfig(payload);
        $('cfg-wifi-pass').value = '';
        $('cfg-mqtt-pass').value = '';
        showToast('配置已保存到设备 NVS');
        refreshStatus();
      } catch {
        showToast('保存失败，请检查设备连接');
      }
    });

    $('btn-reboot').addEventListener('click', async () => {
      if (!confirm('确认重启 Myco 空气质量灯？')) return;
      try {
        await apiJson('/api/reboot', { method: 'POST' });
        showToast('设备正在重启…');
      } catch {
        showToast('重启请求发送失败');
      }
    });

    window.addEventListener('resize', () => {
      if (state.view === 'chart') renderChart();
    });
  }

  async function boot() {
    initTheme();
    initLedRing();
    bindControls();
    requestAnimationFrame(animateLedRing);

    await loadConfig();
    await Promise.all([refreshStatus(), refreshHistory()]);

    setInterval(refreshStatus, 5000);
    setInterval(refreshHistory, 60000);
  }

  boot();
})();
