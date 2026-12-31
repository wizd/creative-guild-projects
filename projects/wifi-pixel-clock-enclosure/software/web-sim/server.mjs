#!/usr/bin/env node
/**
 * GUILD 16 Local Web Control Panel & Captive Portal Simulator.
 * Serves the exact embedded firmware/main/web/index.html and portal.html files
 * and delegates 16x16 rendering & power-budget calculation to the compiled C sim_cli binary.
 */
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '../..');
const WEB_DIR = path.join(REPO_ROOT, 'firmware/main/web');
const SIM_CLI = process.env.SIM_CLI_PATH || '/workspace/.dev-cache/guild16-host-build/sim_cli';
const PORT = Number(process.env.PORT || 8787);

const indexHtml = fs.readFileSync(path.join(WEB_DIR, 'index.html'), 'utf8');
const portalHtml = fs.readFileSync(path.join(WEB_DIR, 'portal.html'), 'utf8');

let state = {
  cfg: {
    mode: 0,
    clock_style: 0,
    anim_id: 0,
    brightness: 76,
    max_current_ma: 1800,
    primary_color: '#20e0ff',
    secondary_color: '#ff9430',
    bg_color: '#000000',
    use_24h: true,
    show_seconds: true,
    blink_colon: true,
    anim_speed: 5,
    serpentine: true,
    vertical_major: false,
    origin: 0,
    rotation_90: 0,
    tz_posix: 'CST-8',
    ntp_server: 'ntp.aliyun.com',
  },
  patternHex: '',
  wifiApMode: false,
  wifiConnected: true,
  ntpSynced: true,
  fixedTime: process.env.SIM_FIXED_TIME || '21:45:30',
  tickMs: 1200,
  lastPower: { raw_ma: 410, estimated_ma: 410, capped: false },
};

function renderWithC(extraArgs = []) {
  const args = [
    '--config', JSON.stringify(state.cfg),
    '--time', state.fixedTime,
    '--tick', String(state.tickMs),
    ...extraArgs,
  ];
  if (state.patternHex && state.patternHex.length === 1536) {
    args.push('--pattern-hex', state.patternHex);
  }
  const out = execFileSync(SIM_CLI, args, { encoding: 'utf8' });
  const parsed = JSON.parse(out.trim());
  state.lastPower = {
    raw_ma: parsed.raw_ma,
    estimated_ma: parsed.estimated_ma,
    capped: parsed.capped,
  };
  return parsed;
}

// Initialize default GUILD16 pattern from C engine
{
  const initCfg = { ...state.cfg, mode: 2 };
  const out = execFileSync(SIM_CLI, ['--config', JSON.stringify(initCfg), '--preset', 'guild16'], { encoding: 'utf8' });
  state.patternHex = JSON.parse(out.trim()).hex;
}

function readBody(req, maxBytes = 4 * 1024 * 1024) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let total = 0;
    req.on('data', chunk => {
      total += chunk.length;
      if (total > maxBytes) {
        reject(new Error('Payload too large'));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => resolve(Buffer.concat(chunks)));
    req.on('error', reject);
  });
}

function sendJson(res, status, obj) {
  const body = JSON.stringify(obj);
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(body);
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://127.0.0.1:${PORT}`);
  const p = url.pathname;

  try {
    if (req.method === 'GET' && p === '/health') {
      return sendJson(res, 200, { ok: true });
    }
    if (req.method === 'GET' && (p === '/' || p === '/control')) {
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      return res.end(indexHtml);
    }
    if (req.method === 'GET' && p === '/portal') {
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      return res.end(portalHtml);
    }
    if (req.method === 'GET' && ['/generate_204', '/hotspot-detect.html', '/connecttest.txt', '/fwlink'].includes(p)) {
      res.writeHead(302, { Location: 'http://192.168.4.1/portal' });
      return res.end();
    }
    if (req.method === 'GET' && p === '/api/status') {
      renderWithC();
      return sendJson(res, 200, {
        firmware_version: '1.0.0',
        ota_slot: 'ota_0',
        wifi_ap_mode: state.wifiApMode,
        wifi_connected: state.wifiConnected,
        wifi_rssi: -52,
        ip_addr: '192.168.1.42',
        ap_ssid: 'GUILD16-A1B2',
        ntp_synced: state.ntpSynced,
        time_str: state.fixedTime,
        estimated_ma: state.lastPower.estimated_ma,
        raw_ma: state.lastPower.raw_ma,
        max_current_ma: state.cfg.max_current_ma,
        power_capped: state.lastPower.capped,
        ota_in_progress: false,
        ota_progress_pct: 0,
      });
    }
    if (req.method === 'GET' && p === '/api/config') {
      return sendJson(res, 200, state.cfg);
    }
    if (req.method === 'POST' && p === '/api/config') {
      const body = JSON.parse((await readBody(req)).toString('utf8'));
      state.cfg = { ...state.cfg, ...body };
      state.cfg.brightness = Math.max(5, Math.min(255, Number(state.cfg.brightness) || 76));
      state.cfg.max_current_ma = Math.max(300, Math.min(2400, Number(state.cfg.max_current_ma) || 1800));
      renderWithC();
      return sendJson(res, 200, state.cfg);
    }
    if (req.method === 'GET' && p === '/api/preview') {
      state.tickMs += 120;
      const frame = renderWithC();
      return sendJson(res, 200, frame);
    }
    if (req.method === 'GET' && p === '/api/pattern') {
      return sendJson(res, 200, {
        hex: state.patternHex,
        presets: ['guild16', 'smiley', 'invader', 'rocket', 'heart', 'coffee'],
      });
    }
    if (req.method === 'POST' && p === '/api/pattern') {
      const body = JSON.parse((await readBody(req)).toString('utf8'));
      if (body.preset) {
        const tmpCfg = { ...state.cfg, mode: 2 };
        const out = execFileSync(SIM_CLI, ['--config', JSON.stringify(tmpCfg), '--preset', String(body.preset)], { encoding: 'utf8' });
        state.patternHex = JSON.parse(out.trim()).hex;
      } else if (typeof body.x === 'number' && typeof body.y === 'number' && typeof body.color === 'string') {
        const idx = (body.y * 16 + body.x) * 6;
        const clean = body.color.replace('#', '').toLowerCase();
        if (clean.length === 6) {
          state.patternHex = state.patternHex.slice(0, idx) + clean + state.patternHex.slice(idx + 6);
        }
      } else if (typeof body.hex === 'string' && body.hex.length === 1536) {
        state.patternHex = body.hex.toLowerCase();
      } else {
        return sendJson(res, 400, { error: 'Invalid pattern update' });
      }
      return sendJson(res, 200, { ok: true });
    }
    if (req.method === 'GET' && p === '/api/wifi/scan') {
      return sendJson(res, 200, {
        networks: [
          { ssid: 'MakerGuild-2.4G', rssi: -48, open: false },
          { ssid: 'Workshop-Lab', rssi: -63, open: false },
          { ssid: 'Guest-Open', rssi: -75, open: true },
        ],
      });
    }
    if (req.method === 'POST' && p === '/api/wifi/connect') {
      const body = JSON.parse((await readBody(req)).toString('utf8'));
      if (!body.ssid) return sendJson(res, 400, { error: 'SSID required' });
      return sendJson(res, 200, { ok: true, rebooting: true, ssid: body.ssid });
    }
    if (req.method === 'POST' && (p === '/api/wifi/reset' || p === '/api/reboot')) {
      return sendJson(res, 200, { ok: true, rebooting: true });
    }
    if (req.method === 'POST' && p === '/api/ntp/sync') {
      state.ntpSynced = true;
      return sendJson(res, 200, { ok: true });
    }
    if (req.method === 'POST' && p === '/api/ota') {
      const bin = await readBody(req);
      if (bin.length < 16 || bin[0] !== 0xe9) {
        res.writeHead(400, { 'Content-Type': 'text/plain' });
        return res.end('Invalid ESP32 firmware magic (expected 0xE9)');
      }
      return sendJson(res, 200, { ok: true, rebooting: true, bytes: bin.length });
    }
    if (req.method === 'POST' && p === '/api/ota/url') {
      const body = JSON.parse((await readBody(req)).toString('utf8'));
      if (!body.url || !/^https?:\/\//.test(body.url)) {
        return sendJson(res, 400, { error: 'Invalid URL' });
      }
      return sendJson(res, 200, { ok: true, started: true });
    }

    res.writeHead(404, { 'Content-Type': 'text/plain' });
    res.end('Not found');
  } catch (err) {
    res.writeHead(500, { 'Content-Type': 'text/plain' });
    res.end(String(err.message || err));
  }
});

server.listen(PORT, '127.0.0.1', () => {
  console.log(`GUILD 16 Web Simulator listening on http://127.0.0.1:${PORT}`);
});
