#ifndef DAYBREAK_PORTAL_HTML_H
#define DAYBREAK_PORTAL_HTML_H

#ifdef ARDUINO
#include <pgmspace.h>
#else
#ifndef PROGMEM
#define PROGMEM
#endif
#endif

// Embedded Captive Portal Web UI (Daybreak-296 palette: warm cream, deep teal, sunrise orange-red)
// Zero external CDN dependencies — loads instantly on isolated AP 192.168.4.1
static const char PORTAL_INDEX_HTML[] PROGMEM = R"rawliteral(<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<title>晨光 296 · WiFi 与天气配置</title>
<style>
:root{--bg:#f4f0e6;--card:#fffdf8;--ink:#1b2a2f;--muted:#5c6c70;--teal:#18474f;--accent:#d84c2a;--line:#ddd5c5;--ok:#1f7a4c}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;line-height:1.45;padding:16px}
.wrap{max-width:460px;margin:0 auto}
.hero{background:var(--teal);color:#fff;border-radius:16px;padding:18px 20px;margin-bottom:14px;display:flex;justify-content:space-between;align-items:center}
.hero h1{margin:0;font-size:19px;letter-spacing:.5px}
.hero p{margin:4px 0 0;font-size:12px;opacity:.85}
.badge{background:var(--accent);color:#fff;font-size:11px;font-weight:700;padding:4px 9px;border-radius:99px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;margin-bottom:12px;box-shadow:0 2px 8px rgba(24,71,79,.05)}
.card h2{margin:0 0 12px;font-size:14px;color:var(--teal);border-bottom:1px solid var(--line);padding-bottom:6px;display:flex;justify-content:space-between;align-items:center}
label{display:block;font-size:12px;font-weight:600;margin:10px 0 4px;color:var(--ink)}
input,select{width:100%;padding:9px 11px;border:1px solid var(--line);border-radius:9px;font-size:14px;background:#fff;color:var(--ink)}
input:focus,select:focus{outline:none;border-color:var(--teal);box-shadow:0 0 0 2px rgba(24,71,79,.12)}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.hint{font-size:11px;color:var(--muted);margin-top:4px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;border:none;border-radius:10px;padding:11px 14px;font-size:14px;font-weight:600;cursor:pointer;width:100%;transition:.15s}
.btn-primary{background:var(--accent);color:#fff}
.btn-primary:hover{filter:brightness(.95)}
.btn-secondary{background:#ebe5d8;color:var(--teal);font-size:12px;padding:7px 10px;width:auto}
.btn-outline{background:transparent;border:1px solid var(--teal);color:var(--teal);font-size:13px;padding:9px 12px}
.actions{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}
.check{display:flex;align-items:center;gap:8px;margin-top:10px;font-size:13px;font-weight:500}
.check input{width:auto;margin:0}
.msg{display:none;padding:10px 12px;border-radius:10px;font-size:13px;margin-bottom:12px}
.msg.ok{display:block;background:#e4f5ec;color:var(--ok);border:1px solid #b5e0c8}
.msg.err{display:block;background:#fdecea;color:#b42318;border:1px solid #f5c2bc}
.hidden{display:none}
.foot{text-align:center;font-size:11px;color:var(--muted);margin-top:10px}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div>
      <h1>晨光 296 · Daybreak-296</h1>
      <p>创客公会 #22 · 2.9" 三色电子墨水天气屏配网</p>
    </div>
    <span class="badge" id="fwVer">ESP32-C3</span>
  </div>

  <div id="statusBox" class="msg"></div>

  <form id="cfgForm">
    <div class="card">
      <h2>
        <span>1. WiFi 网络</span>
        <button type="button" class="btn btn-secondary" id="scanBtn">扫描附近 WiFi</button>
      </h2>
      <label for="ssidSelect">选择已发现的热点（仅支持 2.4GHz）</label>
      <select id="ssidSelect"><option value="">-- 点击上方扫描，或在下方手动输入 --</option></select>
      <label for="ssid">WiFi 名称 (SSID)</label>
      <input id="ssid" name="ssid" maxlength="32" placeholder="输入 2.4GHz WiFi 名称" autocomplete="off">
      <label for="pass">WiFi 密码</label>
      <input id="pass" name="pass" type="password" maxlength="64" placeholder="留空表示保留原密码或开放网络" autocomplete="off">
    </div>

    <div class="card">
      <h2><span>2. 天气数据源</span></h2>
      <label for="provider">API 服务商</label>
      <select id="provider" name="provider">
        <option value="0">和风天气 (QWeather V7 · 推荐国内)</option>
        <option value="1">OpenWeatherMap (2.5 API · 全球通用)</option>
        <option value="2">离线演示模式 (免 WiFi / 免 Key 点亮测试)</option>
      </select>

      <div id="apiSection">
        <label for="apiKey">API Key</label>
        <input id="apiKey" name="apiKey" type="password" maxlength="78" placeholder="留空则保持已保存的 Key">
        <div id="qHostWrap">
          <label for="qhost">和风天气 API Host</label>
          <input id="qhost" name="qhost" maxlength="62" value="devapi.qweather.com" placeholder="如 xxx.re.qweatherapi.com 或 devapi.qweather.com">
          <div class="hint">和风控制台新账号请填写专属 API Host；免费开发版默认 devapi.qweather.com。</div>
        </div>
        <div class="row">
          <div>
            <label for="city">屏幕显示城市名</label>
            <input id="city" name="city" maxlength="28" value="上海" placeholder="如 上海 / Beijing">
          </div>
          <div>
            <label for="loc" id="locLabel">Location ID / 经纬度</label>
            <input id="loc" name="loc" maxlength="44" value="101020100" placeholder="101020100 或 121.47,31.23">
          </div>
        </div>
        <div class="hint" id="locHint">和风支持城市ID（如北京 101010100、上海 101020100、深圳 101280601）或经纬度 121.47,31.23。</div>
      </div>
    </div>

    <div class="card">
      <h2><span>3. 刷新与省电</span></h2>
      <div class="row">
        <div>
          <label for="lang">界面语言</label>
          <select id="lang" name="lang">
            <option value="zh">简体中文</option>
            <option value="en">English</option>
          </select>
        </div>
        <div>
          <label for="refm">刷新周期 (分钟)</label>
          <select id="refm" name="refm">
            <option value="15">每 15 分钟</option>
            <option value="30" selected>每 30 分钟 (推荐 · 约2周+)</option>
            <option value="60">每 60 分钟 (超长续航)</option>
            <option value="120">每 2 小时</option>
          </select>
        </div>
      </div>
      <div class="row">
        <div>
          <label for="tz">时区偏移 (UTC+)</label>
          <input id="tz" name="tz" type="number" min="-12" max="14" value="8">
        </div>
        <div>
          <label for="vcal">电池分压校准系数</label>
          <input id="vcal" name="vcal" type="number" step="0.01" min="0.70" max="1.30" value="1.00">
        </div>
      </div>
      <label class="check"><input type="checkbox" id="nslp" name="nslp"> 开启夜间省电休眠 (23:00 - 07:00 不刷新)</label>
      <label class="check"><input type="checkbox" id="rot180" name="rot180"> 屏幕旋转 180° (默认 FPC 排线朝左适配 Phase 1 壳体)</label>
    </div>

    <button type="submit" class="btn btn-primary" id="saveBtn">保存配置并立即刷新天气</button>
    <div class="actions">
      <button type="button" class="btn btn-outline" id="alignBtn">点亮 Phase 1 对位框</button>
      <button type="button" class="btn btn-outline" id="resetBtn">恢复出厂设置</button>
    </div>
  </form>

  <div class="foot">MIT License · 创客公会开源项目 #22 · 5 分钟无操作自动深睡省电</div>
</div>
<script>
const $ = id => document.getElementById(id);
function showMsg(text, ok) {
  const box = $('statusBox');
  box.textContent = text;
  box.className = 'msg ' + (ok ? 'ok' : 'err');
}
function updateProviderUi() {
  const p = $('provider').value;
  $('apiSection').classList.toggle('hidden', p === '2');
  $('qHostWrap').classList.toggle('hidden', p !== '0');
  if (p === '0') {
    $('locLabel').textContent = '和风 LocationID / 经纬度';
    $('loc').placeholder = '101020100 或 121.47,31.23';
    $('locHint').textContent = '常用 ID：北京 101010100、上海 101020100、广州 101280101、深圳 101280601、杭州 101210101。';
  } else if (p === '1') {
    $('locLabel').textContent = 'OWM 城市名 / 坐标';
    $('loc').placeholder = 'Shanghai,CN 或 31.23,121.47';
    $('locHint').textContent = '支持英文城市名（如 Shanghai,CN / Tokyo,JP）或 lat,lon 坐标。';
  }
}
$('provider').addEventListener('change', updateProviderUi);
$('ssidSelect').addEventListener('change', e => { if (e.target.value) $('ssid').value = e.target.value; });

async function loadCurrent() {
  try {
    const r = await fetch('/api/config');
    if (!r.ok) return;
    const d = await r.json();
    if (d.fw) $('fwVer').textContent = 'v' + d.fw;
    if (d.ssid) $('ssid').value = d.ssid;
    $('provider').value = String(d.provider ?? 0);
    if (d.hasKey) $('apiKey').placeholder = '已保存 API Key（留空保持不变）';
    if (d.qhost) $('qhost').value = d.qhost;
    if (d.city) $('city').value = d.city;
    if (d.loc) $('loc').value = d.loc;
    if (d.lang) $('lang').value = d.lang;
    if (d.refm) $('refm').value = String(d.refm);
    if (d.tz !== undefined) $('tz').value = d.tz;
    if (d.vcal !== undefined) $('vcal').value = Number(d.vcal).toFixed(2);
    $('nslp').checked = !!d.nslp;
    $('rot180').checked = !!d.rot180;
    updateProviderUi();
  } catch (_) { updateProviderUi(); }
}

$('scanBtn').addEventListener('click', async () => {
  $('scanBtn').textContent = '扫描中...';
  try {
    const r = await fetch('/api/scan');
    const list = await r.json();
    const sel = $('ssidSelect');
    sel.innerHTML = '<option value="">-- 请选择附近 2.4GHz WiFi --</option>';
    list.forEach(item => {
      const opt = document.createElement('option');
      opt.value = item.ssid;
      opt.textContent = `${item.ssid} (${item.rssi} dBm${item.open ? ', 开放' : ''})`;
      sel.appendChild(opt);
    });
    showMsg(`发现 ${list.length} 个 WiFi 热点`, true);
  } catch (_) {
    showMsg('扫描失败，请手动输入 WiFi 名称', false);
  } finally {
    $('scanBtn').textContent = '扫描附近 WiFi';
  }
});

$('cfgForm').addEventListener('submit', async e => {
  e.preventDefault();
  const body = new URLSearchParams(new FormData($('cfgForm')));
  body.set('nslp', $('nslp').checked ? '1' : '0');
  body.set('rot180', $('rot180').checked ? '1' : '0');
  $('saveBtn').disabled = true;
  try {
    const r = await fetch('/api/save', { method: 'POST', body });
    const txt = await r.text();
    showMsg(txt || '已保存，设备正在重启并刷新墨水屏...', r.ok);
  } catch (_) {
    showMsg('保存请求已发送，设备即将重启刷新', true);
  } finally {
    $('saveBtn').disabled = false;
  }
});

$('alignBtn').addEventListener('click', async () => {
  showMsg('正在刷新 296×128 四边红框对位图案（约 15 秒）...', true);
  try {
    const r = await fetch('/api/align', { method: 'POST' });
    showMsg(await r.text(), r.ok);
  } catch (_) {
    showMsg('触发对位测试失败', false);
  }
});

$('resetBtn').addEventListener('click', async () => {
  if (!confirm('确认清除已保存的 WiFi 与 API 配置？')) return;
  try {
    const r = await fetch('/api/reset', { method: 'POST' });
    showMsg(await r.text(), r.ok);
  } catch (_) {
    showMsg('已发出重置指令', true);
  }
});

loadCurrent();
</script>
</body>
</html>
)rawliteral";

#endif // DAYBREAK_PORTAL_HTML_H
