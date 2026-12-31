#!/usr/bin/env node
/**
 * End-to-end verification of the embedded Daybreak-296 Captive Portal Web UI
 * using real headless Chromium (--no-sandbox --disable-dev-shm-usage) over CDP.
 * Zero external npm dependencies (uses Node 22 built-in http, fetch, WebSocket).
 */

import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, '..', '..');
const headerPath = path.join(repoRoot, 'firmware', 'include', 'portal_html.h');

const args = process.argv.slice(2);
let extraOutDir = '';
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--out-screenshots' && args[i + 1]) {
    extraOutDir = args[++i];
  }
}

function extractPortalHtml() {
  const src = fs.readFileSync(headerPath, 'utf8');
  const m = src.match(/R"rawliteral\(([\s\S]*?)\)rawliteral"/);
  if (!m) throw new Error('Failed to extract PORTAL_INDEX_HTML from portal_html.h');
  return m[1];
}

function findChromeBinary() {
  const candidates = [
    '/opt/ms-playwright/chromium-1248/chrome-linux64/chrome',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/usr/bin/google-chrome',
  ];
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  // Fallback: search /opt/ms-playwright
  const pwRoot = '/opt/ms-playwright';
  if (fs.existsSync(pwRoot)) {
    for (const d of fs.readdirSync(pwRoot)) {
      const p = path.join(pwRoot, d, 'chrome-linux64', 'chrome');
      if (fs.existsSync(p)) return p;
    }
  }
  throw new Error('Headless Chromium binary not found');
}

function startMockEspServer(html) {
  let lastSavedPayload = null;
  const server = http.createServer((req, res) => {
    const url = req.url || '/';
    if (req.method === 'GET' && url === '/') {
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      res.end(html);
      return;
    }
    if (req.method === 'GET' && url === '/api/config') {
      res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
      res.end(JSON.stringify({
        fw: '1.0.0',
        ssid: 'MakerGuild-2.4G',
        provider: 0,
        hasKey: true,
        qhost: 'devapi.qweather.com',
        city: '上海',
        loc: '101020100',
        lang: 'zh',
        refm: 30,
        tz: 8,
        vcal: 1.0,
        nslp: true,
        rot180: false,
      }));
      return;
    }
    if (req.method === 'GET' && url === '/api/scan') {
      res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
      res.end(JSON.stringify([
        { ssid: 'MakerGuild-2.4G', rssi: -46, open: false },
        { ssid: 'Studio-IoT', rssi: -62, open: false },
        { ssid: 'Guest-Open', rssi: -74, open: true },
      ]));
      return;
    }
    if (req.method === 'POST' && url === '/api/save') {
      let body = '';
      req.on('data', chunk => { body += chunk; });
      req.on('end', () => {
        lastSavedPayload = Object.fromEntries(new URLSearchParams(body));
        res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8' });
        res.end('配置已保存！设备将在 2 秒后连接 WiFi 并刷新墨水屏。');
      });
      return;
    }
    if (req.method === 'POST' && url === '/api/align') {
      res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('已刷新 296×128 四边红框对位图案！');
      return;
    }
    res.writeHead(404);
    res.end('Not found');
  });

  return new Promise(resolve => {
    server.listen(0, '127.0.0.1', () => {
      const addr = server.address();
      resolve({ server, port: addr.port, getSaved: () => lastSavedPayload });
    });
  });
}

class CdpClient {
  constructor(wsUrl) {
    this.wsUrl = wsUrl;
    this.nextId = 1;
    this.pending = new Map();
    this.consoleErrors = [];
    this.pageErrors = [];
  }
  async connect() {
    this.ws = new WebSocket(this.wsUrl);
    await new Promise((resolve, reject) => {
      this.ws.addEventListener('open', resolve, { once: true });
      this.ws.addEventListener('error', reject, { once: true });
    });
    this.ws.addEventListener('message', ev => {
      const msg = JSON.parse(String(ev.data));
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message));
        else resolve(msg.result);
      } else if (msg.method === 'Runtime.exceptionThrown') {
        this.pageErrors.push(JSON.stringify(msg.params.exceptionDetails));
      } else if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') {
        this.consoleErrors.push(JSON.stringify(msg.params.args));
      }
    });
  }
  send(method, params = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async eval(expression) {
    const res = await this.send('Runtime.evaluate', {
      expression,
      awaitPromise: true,
      returnByValue: true,
    });
    if (res.exceptionDetails) {
      throw new Error(`Eval exception: ${JSON.stringify(res.exceptionDetails)}`);
    }
    return res.result ? res.result.value : undefined;
  }
  close() {
    if (this.ws) this.ws.close();
  }
}

async function waitForDevTools(port, timeoutMs = 10000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/list`);
      if (r.ok) {
        const list = await r.json();
        const page = list.find(t => t.type === 'page' && t.webSocketDebuggerUrl);
        if (page) return page.webSocketDebuggerUrl;
      }
    } catch (_) {}
    await new Promise(r => setTimeout(r, 150));
  }
  throw new Error('Timed out waiting for Chromium DevTools endpoint');
}

async function main() {
  const html = extractPortalHtml();
  const chromeBin = findChromeBinary();
  const { server, port, getSaved } = await startMockEspServer(html);
  const debugPort = 19222 + Math.floor(Math.random() * 500);
  const tmpProfile = fs.mkdtempSync('/tmp/daybreak_chrome_');

  const chrome = spawn(chromeBin, [
    '--headless=new',
    '--no-sandbox',
    '--disable-dev-shm-usage',
    '--disable-gpu',
    `--remote-debugging-port=${debugPort}`,
    `--user-data-dir=${tmpProfile}`,
    'about:blank',
  ], { stdio: 'ignore' });

  let cdp = null;
  try {
    const wsUrl = await waitForDevTools(debugPort);
    cdp = new CdpClient(wsUrl);
    await cdp.connect();
    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');

    // Mobile viewport (390x844 — primary phone Captive Portal target)
    await cdp.send('Emulation.setDeviceMetricsOverride', {
      width: 390,
      height: 844,
      deviceScaleFactor: 2,
      mobile: true,
    });

    await cdp.send('Page.navigate', { url: `http://127.0.0.1:${port}/` });
    await new Promise(r => setTimeout(r, 600));

    // 1. Verify /api/config hydrated fields properly
    const hydrated = await cdp.eval(`({
      fw: document.getElementById('fwVer').textContent,
      ssid: document.getElementById('ssid').value,
      city: document.getElementById('city').value,
      nslp: document.getElementById('nslp').checked
    })`);
    if (hydrated.fw !== 'v1.0.0' || hydrated.ssid !== 'MakerGuild-2.4G' || hydrated.city !== '上海' || !hydrated.nslp) {
      throw new Error('Config hydration mismatch: ' + JSON.stringify(hydrated));
    }

    // 2. Click "扫描附近 WiFi" and verify scan options render
    await cdp.eval(`document.getElementById('scanBtn').click()`);
    await new Promise(r => setTimeout(r, 350));
    const scanCount = await cdp.eval(`document.getElementById('ssidSelect').options.length`);
    if (scanCount !== 4) {
      throw new Error(`Expected 4 select options after WiFi scan, got ${scanCount}`);
    }

    // Capture full-page mobile screenshot after WiFi scan
    const shotMobile = await cdp.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true });
    const docsPreviews = path.join(repoRoot, 'docs', 'previews');
    fs.mkdirSync(docsPreviews, { recursive: true });
    const mobileBuf = Buffer.from(shotMobile.data, 'base64');
    fs.writeFileSync(path.join(docsPreviews, 'portal_mobile.png'), mobileBuf);
    if (extraOutDir) {
      fs.mkdirSync(extraOutDir, { recursive: true });
      fs.writeFileSync(path.join(extraOutDir, 'portal_mobile.png'), mobileBuf);
    }

    // 3. Test provider toggle: OpenWeatherMap hides qHostWrap; Demo hides apiSection
    await cdp.eval(`(() => {
      const sel = document.getElementById('provider');
      sel.value = '1';
      sel.dispatchEvent(new Event('change'));
    })()`);
    const owmState = await cdp.eval(`({
      qHostHidden: document.getElementById('qHostWrap').classList.contains('hidden'),
      apiHidden: document.getElementById('apiSection').classList.contains('hidden'),
      locLabel: document.getElementById('locLabel').textContent
    })`);
    if (!owmState.qHostHidden || owmState.apiHidden || !owmState.locLabel.includes('OWM')) {
      throw new Error('Provider OWM toggle failed: ' + JSON.stringify(owmState));
    }

    // Switch back to QWeather and submit form
    await cdp.eval(`(() => {
      const sel = document.getElementById('provider');
      sel.value = '0';
      sel.dispatchEvent(new Event('change'));
      document.getElementById('city').value = '杭州';
      document.getElementById('loc').value = '101210101';
      document.getElementById('cfgForm').requestSubmit();
    })()`);
    await new Promise(r => setTimeout(r, 350));

    const saved = getSaved();
    if (!saved || saved.city !== '杭州' || saved.loc !== '101210101' || saved.nslp !== '1') {
      throw new Error('Form submission payload mismatch: ' + JSON.stringify(saved));
    }

    // Capture desktop viewport screenshot showing saved confirmation banner
    await cdp.send('Emulation.setDeviceMetricsOverride', {
      width: 900,
      height: 980,
      deviceScaleFactor: 1,
      mobile: false,
    });
    await new Promise(r => setTimeout(r, 200));
    const shotDesktop = await cdp.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true });
    const desktopBuf = Buffer.from(shotDesktop.data, 'base64');
    fs.writeFileSync(path.join(docsPreviews, 'portal_desktop.png'), desktopBuf);
    if (extraOutDir) {
      fs.writeFileSync(path.join(extraOutDir, 'portal_desktop.png'), desktopBuf);
    }

    if (cdp.consoleErrors.length > 0 || cdp.pageErrors.length > 0) {
      throw new Error(`Browser runtime errors detected: console=${cdp.consoleErrors.join(';')} page=${cdp.pageErrors.join(';')}`);
    }

    console.log('[PASS] Captive Portal Chromium E2E verified (0 console/page errors, hydration, WiFi scan, provider toggle, form save).');
  } finally {
    if (cdp) cdp.close();
    chrome.kill('SIGKILL');
    server.close();
    fs.rmSync(tmpProfile, { recursive: true, force: true });
  }
}

main().catch(err => {
  console.error('[FAIL]', err);
  process.exit(1);
});
