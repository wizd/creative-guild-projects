'use strict';
const CH = [
  { key: 'temperature', name: '温度', unit: '℃', dec: 1, span: 1 },
  { key: 'humidity', name: '湿度', unit: '%', dec: 1, span: 2 },
  { key: 'pressure', name: '气压', unit: 'hPa', dec: 1, span: 1 },
  { key: 'pm25', name: 'PM2.5', unit: 'μg/m³', dec: 0, span: 10, zero: true },
  { key: 'illuminance', name: '光照', unit: 'lx', dec: 0, span: 10, zero: true },
  { key: 'aqi', name: 'AQI', unit: '', dec: 0, span: 10, zero: true },
];
const LEVELS = {
  CN: ['', '优', '良', '轻度污染', '中度污染', '重度污染', '严重污染'],
  US: ['', '良好', '中等', '对敏感人群不健康', '不健康', '非常不健康', '危险'],
};
const LEVEL_COLOR = ['', '--good', '--warning', '--serious', '--critical', '--critical', '--critical'];

const $ = (s, root = document) => root.querySelector(s);
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
};
const svg = (tag, attrs, text) => {
  const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text !== undefined) e.textContent = text;
  return e;
};
const num = (v, dec) => (v === null || v === undefined ? '--' : v.toFixed(dec));
const pad = n => String(n).padStart(2, '0');
const clock = t => { const d = new Date(t); return `${pad(d.getHours())}:${pad(d.getMinutes())}`; };

let hours = 24, hist = null, histAt = 0, cursor = null; // cursor = index into the visible slice

async function getJson(url, opt = {}) {
  const r = await fetch(url, { signal: AbortSignal.timeout(8000), ...opt });
  const body = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(body.error || `HTTP ${r.status}`), { status: r.status });
  return body;
}

/* ---------- cards ---------- */
for (const c of CH) {
  const card = el('article', 'card');
  card.id = 'card-' + c.key;
  c.value = el('span', '', '--');
  const v = el('div', 'value');
  v.append(c.value);
  if (c.unit) v.append(el('small', '', c.unit));
  if (c.key === 'aqi') {
    c.level = el('span', 'level');
    c.level.hidden = true;
    c.level.append(el('i'), el('span'));
    v.append(c.level);
  }
  c.sub = el('div', 'sub');
  c.plot = svg('svg', { class: 'plot', tabindex: 0, role: 'img' });
  c.tip = el('div', 'tip');
  c.tip.hidden = true;
  card.append(el('h2', '', c.name), v, c.sub, c.plot, c.tip);
  $('#cards').append(card);

  c.plot.addEventListener('pointermove', e => {
    if (!c.geo) return;
    const f = (e.clientX - c.plot.getBoundingClientRect().left - c.geo.l) / c.geo.w;
    setCursor(Math.round(f * (c.geo.n - 1)));
  });
  c.plot.addEventListener('pointerleave', () => setCursor(null));
  c.plot.addEventListener('blur', () => setCursor(null));
  c.plot.addEventListener('keydown', e => {
    if (!c.geo) return;
    const last = c.geo.n - 1, at = cursor === null ? last : cursor;
    const to = { ArrowLeft: at - 1, ArrowRight: at + 1, Home: 0, End: last }[e.key];
    if (e.key === 'Escape') setCursor(null);
    else if (to !== undefined) { e.preventDefault(); setCursor(to); }
  });
}

/* ---------- charts ---------- */
/* The x axis always spans the chosen range; slots before the device started stay empty. */
function slice(key) {
  const n = hours * 3600 / hist.step, a = hist[key].slice(-n);
  return Array(n - a.length).fill(null).concat(a);
}
const slotTime = i => histAt - (hist.age + (hours * 3600 / hist.step - i - 0.5) * hist.step) * 1000;

function ticks(lo, hi) {
  const raw = (hi - lo) / 3, p = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map(m => m * p).find(s => s >= raw);
  const out = [];
  for (let k = Math.floor(lo / step); k <= Math.ceil(hi / step); k++) out.push(k * step);
  return { out, dec: Math.max(0, -Math.floor(Math.log10(step) + 1e-9)) };
}

function draw(c) {
  const box = c.plot.getBoundingClientRect(), W = box.width, H = box.height;
  if (!W) return;
  const data = slice(c.key), ok = data.filter(v => v !== null);
  c.plot.replaceChildren();
  c.geo = null;
  if (!ok.length) {
    c.sub.textContent = '';
    c.plot.append(svg('text', { x: W / 2, y: H / 2, 'text-anchor': 'middle' }, hist.count ? '这段时间没有数据' : '首个 2 分钟数据点生成后显示曲线'));
    c.plot.setAttribute('aria-label', `${c.name}：暂无历史数据`);
    return;
  }
  const min = Math.min(...ok), max = Math.max(...ok), extra = Math.max(0, c.span - (max - min)) / 2;
  let lo = min - extra, hi = max + extra;
  if (c.zero) { lo = 0; hi = Math.max(hi, c.span); } // filled areas need a zero baseline
  const t = ticks(lo, hi);
  lo = t.out[0]; hi = t.out[t.out.length - 1];
  const g = { l: 42, r: 8, top: 8, b: 20, n: data.length };
  g.w = W - g.l - g.r;
  g.x = i => g.l + i / (g.n - 1) * g.w;
  g.y = v => g.top + (hi - v) / (hi - lo) * (H - g.top - g.b);
  c.geo = g;
  c.data = data;
  for (const v of t.out) {
    c.plot.append(svg('line', { class: 'grid', x1: g.l, x2: W - g.r, y1: g.y(v), y2: g.y(v) }),
      svg('text', { x: g.l - 6, y: g.y(v) + 4, 'text-anchor': 'end' }, v.toFixed(t.dec)));
  }
  const marks = hours === 1 ? [0, 0.5, 1] : [0, 0.25, 0.5, 0.75, 1];
  for (const f of marks) {
    c.plot.append(svg('text', { x: g.l + f * g.w, y: H - 5, 'text-anchor': f === 0 ? 'start' : f === 1 ? 'end' : 'middle' },
      f === 1 ? '现在' : clock(slotTime(f * (g.n - 1)))));
  }
  let line = '', area = '', start = -1;
  for (let i = 0; i <= g.n; i++) { // gaps in the data stay gaps in the line
    const v = i < g.n ? data[i] : null;
    if (v !== null) {
      line += `${start < 0 ? 'M' : 'L'}${g.x(i).toFixed(1)} ${g.y(v).toFixed(1)}`;
      if (start < 0) { start = i; area += `M${g.x(i).toFixed(1)} ${H - g.b}`; }
      area += `L${g.x(i).toFixed(1)} ${g.y(v).toFixed(1)}`;
    } else if (start >= 0) {
      if (start === i - 1) line += 'h.01'; // a lone point still shows as a dot
      area += `L${g.x(i - 1).toFixed(1)} ${H - g.b}Z`;
      start = -1;
    }
  }
  if (c.zero) c.plot.append(svg('path', { class: 'area', d: area }));
  c.plot.append(svg('path', { class: 'series', d: line }));
  const label = `最低 ${num(min, c.dec)}，最高 ${num(max, c.dec)}`;
  c.sub.textContent = `近 ${hours} 小时：${label}`;
  c.plot.setAttribute('aria-label', `${c.name}近 ${hours} 小时趋势，${label} ${c.unit}`);
}

function setCursor(i) {
  cursor = i === null || !hist ? null : Math.max(0, Math.min(hours * 3600 / hist.step - 1, i));
  for (const c of CH) {
    c.plot.querySelectorAll('.cross,.dot').forEach(e => e.remove());
    const v = cursor === null || !c.geo ? null : c.data[cursor];
    c.tip.hidden = v === null;
    if (v === null) continue;
    const g = c.geo, x = g.x(cursor), H = c.plot.getBoundingClientRect().height;
    c.plot.append(svg('line', { class: 'cross', x1: x, x2: x, y1: g.top, y2: H - g.b }),
      svg('circle', { class: 'dot', cx: x, cy: g.y(v), r: 4.5 }));
    c.tip.replaceChildren(el('b', '', `${num(v, c.dec)} ${c.unit}`), document.createTextNode(clock(slotTime(cursor))));
    const px = 14 + x, w = c.tip.offsetWidth, card = c.tip.parentElement.clientWidth;
    c.tip.style.left = `${px + 10 + w > card ? px - w - 10 : px + 10}px`;
    c.tip.style.bottom = '118px';
  }
}

function drawTable() {
  if ($('#table').hidden || !hist) return;
  const head = el('tr');
  head.append(el('th', '', '时间'), ...CH.map(c => el('th', '', c.unit ? `${c.name} (${c.unit})` : c.name)));
  $('#table thead').replaceChildren(head);
  const cols = CH.map(c => slice(c.key)), rows = [];
  for (let i = cols[0].length - 1; i >= 0; i--) {
    if (cols.every(a => a[i] === null)) continue;
    const tr = el('tr');
    tr.append(el('td', '', clock(slotTime(i))), ...CH.map((c, k) => el('td', '', num(cols[k][i], c.dec))));
    rows.push(tr);
  }
  $('#table tbody').replaceChildren(...rows);
}

function redraw() {
  if (!hist) return;
  CH.forEach(draw);
  setCursor(cursor);
  drawTable();
}

/* ---------- polling ---------- */
function online(ok, text) {
  $('#conn').textContent = text;
  $('#conn').classList.toggle('bad', !ok);
}

function showNow(n) {
  for (const c of CH) c.value.textContent = num(n[c.key], c.dec);
  const us = n.aqi_standard.startsWith('US'), aqi = CH[5];
  aqi.level.hidden = !n.aqi_level;
  if (n.aqi_level) {
    aqi.level.style.setProperty('--c', `var(${LEVEL_COLOR[n.aqi_level]})`);
    $('span', aqi.level).textContent = LEVELS[us ? 'US' : 'CN'][n.aqi_level];
  }
  $('#aqi-note').textContent = `AQI 按 ${n.aqi_standard} 的 PM2.5 分段计算，取最近 1 小时均值；只含 PM2.5 一项，不等同于官方日均 AQI。`;
  const bad = Object.entries(n.sensors).filter(([, ok]) => !ok).map(([k]) => k.toUpperCase());
  const parts = ['在线'];
  if (n.rssi) parts.push(`WiFi ${n.rssi} dBm`);
  if (n.mqtt !== null) parts.push(n.mqtt ? 'MQTT 已连接' : 'MQTT 未连接');
  if (bad.length) parts.push(n.uptime < 45 && bad.join() === 'PMS5003' ? 'PMS5003 预热中' : `无数据：${bad.join('、')}`);
  online(!bad.length || n.uptime < 45, parts.join(' · '));
}

async function pollNow() {
  try { showNow(await getJson('/api/v1/now')); } catch { online(false, '连接中断，正在重试…'); }
  setTimeout(pollNow, document.hidden ? 15000 : 2000);
}

async function pollHistory() {
  let next = 5000;
  try {
    hist = await getJson('/api/v1/history');
    histAt = Date.now();
    next = 60000;
    redraw();
  } catch { /* pollNow already shows the connection state */ }
  setTimeout(pollHistory, next);
}

async function loadInfo() {
  try {
    const i = await getJson('/api/v1/info');
    $('#sim').hidden = !i.simulated;
    $('#foot').textContent = `${i.device} · 固件 ${i.version}（${i.partition}）· ${i.hostname}.local · ${i.ip}`;
    return i;
  } catch { setTimeout(loadInfo, 5000); }
}

/* ---------- controls ---------- */
$('#ranges').addEventListener('click', e => {
  const b = e.target.closest('button');
  if (!b) return;
  hours = +b.dataset.h;
  cursor = null;
  document.querySelectorAll('#ranges button').forEach(x => x.setAttribute('aria-pressed', x === b));
  redraw();
});
$('#toggle-table').addEventListener('click', e => {
  const t = $('#table');
  t.hidden = !t.hidden;
  e.target.setAttribute('aria-pressed', !t.hidden);
  drawTable();
});
new ResizeObserver(redraw).observe($('#cards'));

/* ---------- settings ---------- */
const dlg = $('#settings'), form = $('#config'), ota = $('#ota');
let code = '';
const msg = (text, bad) => { $('#msg').textContent = text; $('#msg').classList.toggle('bad', !!bad); };
const errorText = e => ({ 401: '管理码不正确', 429: '错误次数过多，请 1 分钟后再试' }[e.status] || `操作失败：${e.message}`);

function lock() {
  code = '';
  form.hidden = ota.hidden = true;
  $('#unlock').hidden = false;
  $('#unlock').reset();
  form.reset();
  ota.reset();
  msg('');
}
$('#open-settings').addEventListener('click', () => { lock(); dlg.showModal(); });
$('#close-settings').addEventListener('click', () => dlg.close());
dlg.addEventListener('close', lock);

$('#unlock').addEventListener('submit', async e => {
  e.preventDefault();
  code = $('#code').value.trim().toUpperCase();
  try {
    const c = await getJson('/api/v1/config', { headers: { 'X-Admin-Code': code } });
    for (const f of form.elements) {
      if (!f.name) continue;
      if (f.type === 'password') f.placeholder = c[f.name + '_set'] ? '已保存，留空则不修改' : '未设置';
      else if (f.type === 'checkbox') f.checked = !!c[f.name];
      else f.value = f.name === 'temp_offset' ? c[f.name] / 10 : c[f.name];
    }
    $('#unlock').hidden = true;
    form.hidden = ota.hidden = false;
    form.dataset.ssid = c.wifi_ssid;
    msg('');
  } catch (err) { msg(errorText(err), true); }
});

form.addEventListener('submit', async e => {
  e.preventDefault();
  const out = {};
  for (const f of form.elements) {
    if (!f.name) continue;
    if (f.type === 'password') { if (f.value) out[f.name] = f.value; }
    else if (f.type === 'checkbox') out[f.name] = f.checked ? 1 : 0;
    else if (f.name === 'temp_offset') out[f.name] = Math.round(f.value * 10);
    else if (f.type === 'number' || f.tagName === 'SELECT') out[f.name] = +f.value;
    else out[f.name] = f.value.trim();
  }
  /* a different network without a password means an open network, not the old password */
  if (out.wifi_ssid !== form.dataset.ssid && !out.wifi_pass) out.wifi_pass = '';
  /* never keep a broker password for an anonymous login */
  if (!out.mqtt_user && !out.mqtt_pass) out.mqtt_pass = '';
  try {
    await getJson('/api/v1/config', { method: 'POST', headers: { 'X-Admin-Code': code, 'Content-Type': 'application/json' }, body: JSON.stringify(out) });
    msg(out.wifi_ssid !== form.dataset.ssid ? `已保存，设备正在重启并连接「${out.wifi_ssid}」。请切换到同一网络后访问 http://${out.hostname}.local` : '已保存，设备正在重启…');
  } catch (err) { msg(errorText(err), true); }
});

ota.addEventListener('submit', async e => {
  e.preventDefault();
  const file = ota.elements.file.files[0], bar = $('progress', ota), btn = $('button', ota);
  const before = await loadInfo();
  btn.disabled = true;
  bar.hidden = false;
  msg('正在上传…');
  const x = new XMLHttpRequest(); // fetch() has no upload progress
  x.open('POST', '/api/v1/ota');
  x.setRequestHeader('X-Admin-Code', code);
  x.upload.onprogress = p => { bar.value = p.loaded / p.total; };
  const done = (text, bad) => { btn.disabled = false; bar.hidden = true; bar.value = 0; msg(text, bad); };
  x.onerror = () => done('上传中断，设备仍在运行原固件', true);
  x.onload = async () => {
    let r = {};
    try { r = JSON.parse(x.responseText); } catch { /* handled by the status check */ }
    if (x.status !== 200) return done(errorText({ status: x.status, message: r.error || `HTTP ${x.status}` }), true);
    msg('上传完成，设备正在重启…');
    for (let i = 0; i < 30; i++) {
      await new Promise(f => setTimeout(f, 2000));
      const now = await getJson('/api/v1/info').catch(() => null);
      if (now && before && now.partition !== before.partition) { loadInfo(); return done(`更新完成，当前固件 ${now.version}（${now.partition}）`); }
    }
    done('设备没有切换到新固件，可能已回滚到原版本', true);
  };
  x.send(file);
});

loadInfo();
pollNow();
pollHistory();
