#!/usr/bin/env node
/**
 * Zero-dependency Node.js 22 HTTP + RFC 6455 WebSocket hardware-in-the-loop simulator
 * serving the exact embedded ESP32 Web Control Panel (firmware/components/web_panel/www/).
 */
import crypto from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WWW_DIR = path.resolve(__dirname, '../firmware/components/web_panel/www');
const PORT = Number(process.env.PORT || 18080);

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
};

const state = {
  ts: 0,
  mode: 'IDLE',
  vbat: 7.84,
  batt_pct: 72,
  fault: false,
  sonar_cm: 62.5,
  obs_l: false,
  obs_r: false,
  line: [0, 0, 1, 0, 0],
  line_err: 0.0,
  wl_rpm: 0,
  wr_rpm: 0,
  wl_tgt: 0,
  wr_tgt: 0,
  odom: { x: 0, y: 0, theta: 0, v: 0, w: 0 },
  pid: { kp: 0.008, ki: 0.015, kd: 0.0005 },
  i2c: ['0x20'],
  joy: { x: 0, y: 0, speed: 0.75, lastMs: 0 },
};

const wsClients = new Set();

function wsSendText(socket, text) {
  const payload = Buffer.from(text, 'utf8');
  let header;
  if (payload.length < 126) {
    header = Buffer.from([0x81, payload.length]);
  } else {
    header = Buffer.alloc(4);
    header[0] = 0x81;
    header[1] = 126;
    header.writeUInt16BE(payload.length, 2);
  }
  try {
    socket.write(Buffer.concat([header, payload]));
  } catch (_) {}
}

function handleCommand(cmd) {
  if (!cmd || typeof cmd !== 'object') return;
  if (cmd.type === 'mode' && ['IDLE', 'MANUAL', 'OBSTACLE_AVOID', 'LINE_FOLLOW'].includes(cmd.mode)) {
    state.mode = cmd.mode;
    if (state.mode === 'IDLE') {
      state.joy.x = 0;
      state.joy.y = 0;
    }
  } else if (cmd.type === 'joy') {
    state.joy.x = Math.max(-1, Math.min(1, Number(cmd.x) || 0));
    state.joy.y = Math.max(-1, Math.min(1, Number(cmd.y) || 0));
    if (typeof cmd.speed === 'number') state.joy.speed = Math.max(0.1, Math.min(1, cmd.speed));
    state.joy.lastMs = Date.now();
  } else if (cmd.type === 'pid') {
    state.pid.kp = Number(cmd.kp) || state.pid.kp;
    state.pid.ki = Number(cmd.ki) || state.pid.ki;
    state.pid.kd = Number(cmd.kd) || state.pid.kd;
  } else if (cmd.type === 'estop') {
    state.mode = 'IDLE';
    state.joy.x = 0;
    state.joy.y = 0;
    state.wl_tgt = 0;
    state.wr_tgt = 0;
  } else if (cmd.type === 'odom_reset') {
    state.odom = { x: 0, y: 0, theta: 0, v: 0, w: 0 };
  }
}

/* 20 Hz R150 physics & sensor simulation loop */
const simTimer = setInterval(() => {
  const dt = 0.05;
  state.ts += 50;
  const t = state.ts / 1000;

  let v = 0;
  let w = 0;
  if (state.mode === 'MANUAL') {
    if (Date.now() - state.joy.lastMs < 500) {
      v = state.joy.y * 0.45 * state.joy.speed;
      w = -state.joy.x * 3.0 * state.joy.speed;
    }
    state.sonar_cm = 58 + 12 * Math.sin(t * 0.9);
    state.obs_l = false;
    state.obs_r = false;
    state.line = [0, 0, 1, 0, 0];
    state.line_err = 0;
  } else if (state.mode === 'OBSTACLE_AVOID') {
    state.sonar_cm = 28 + 20 * Math.cos(t * 1.4);
    state.obs_l = state.sonar_cm < 22;
    state.obs_r = false;
    if (state.sonar_cm < 22) {
      v = 0;
      w = -1.8;
    } else {
      v = 0.25;
      w = 0;
    }
  } else if (state.mode === 'LINE_FOLLOW') {
    const phase = Math.sin(t * 1.8);
    state.line_err = Number((phase * 1.2).toFixed(2));
    state.line = [
      phase < -0.7 ? 1 : 0,
      phase < -0.2 && phase >= -0.8 ? 1 : 0,
      Math.abs(phase) <= 0.35 ? 1 : 0,
      phase > 0.2 && phase <= 0.8 ? 1 : 0,
      phase > 0.7 ? 1 : 0,
    ];
    v = 0.22;
    w = -state.line_err * 1.2;
    state.sonar_cm = 75.0;
  } else {
    state.sonar_cm = 65.0;
  }

  const wheelCirc = Math.PI * 0.065;
  const halfB = 0.1828 / 2;
  state.wl_tgt = ((v - w * halfB) / wheelCirc) * 60;
  state.wr_tgt = ((v + w * halfB) / wheelCirc) * 60;
  state.wl_rpm += (state.wl_tgt - state.wl_rpm) * 0.4;
  state.wr_rpm += (state.wr_tgt - state.wr_rpm) * 0.4;

  const actualVl = (state.wl_rpm / 60) * wheelCirc;
  const actualVr = (state.wr_rpm / 60) * wheelCirc;
  const av = 0.5 * (actualVl + actualVr);
  const aw = (actualVr - actualVl) / 0.1828;
  const midTh = state.odom.theta + 0.5 * aw * dt;
  state.odom.x += av * Math.cos(midTh) * dt;
  state.odom.y += av * Math.sin(midTh) * dt;
  state.odom.theta += aw * dt;
  state.odom.v = av;
  state.odom.w = aw;

  const packet = JSON.stringify({
    type: 'telemetry',
    ts: state.ts,
    mode: state.mode,
    vbat: Number(state.vbat.toFixed(2)),
    batt_pct: state.batt_pct,
    fault: state.fault,
    sonar_cm: Number(state.sonar_cm.toFixed(1)),
    obs_l: state.obs_l,
    obs_r: state.obs_r,
    line: state.line,
    line_err: state.line_err,
    wl_rpm: Number(state.wl_rpm.toFixed(1)),
    wr_rpm: Number(state.wr_rpm.toFixed(1)),
    wl_tgt: Number(state.wl_tgt.toFixed(1)),
    wr_tgt: Number(state.wr_tgt.toFixed(1)),
    odom: state.odom,
    pid: state.pid,
    i2c: state.i2c,
  });

  for (const sock of wsClients) {
    wsSendText(sock, packet);
  }
}, 50);

const server = http.createServer((req, res) => {
  const url = (req.url || '/').split('?')[0];
  if (req.method === 'GET' && url === '/api/status') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify(state));
    return;
  }
  if (req.method === 'POST' && url.startsWith('/api/')) {
    let body = '';
    req.on('data', (chunk) => { body += chunk; });
    req.on('end', () => {
      try {
        if (url === '/api/estop') handleCommand({ type: 'estop' });
        else if (url === '/api/odometry/reset') handleCommand({ type: 'odom_reset' });
        else handleCommand(JSON.parse(body || '{}'));
      } catch (_) {}
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end('{"ok":true}');
    });
    return;
  }

  const filePath = path.join(WWW_DIR, url === '/' ? 'index.html' : url.replace(/^\/+/, ''));
  if (!filePath.startsWith(WWW_DIR) || !fs.existsSync(filePath)) {
    res.writeHead(404);
    res.end('Not Found');
    return;
  }
  const ext = path.extname(filePath);
  res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
  fs.createReadStream(filePath).pipe(res);
});

server.on('upgrade', (req, socket) => {
  if (req.url !== '/ws') {
    socket.destroy();
    return;
  }
  const key = req.headers['sec-websocket-key'];
  const accept = crypto.createHash('sha1').update(`${key}258EAFA5-E914-47DA-95CA-C5AB0DC85B11`).digest('base64');
  socket.write(
    'HTTP/1.1 101 Switching Protocols\r\n' +
    'Upgrade: websocket\r\n' +
    'Connection: Upgrade\r\n' +
    `Sec-WebSocket-Accept: ${accept}\r\n\r\n`
  );
  wsClients.add(socket);

  socket.on('data', (buf) => {
    let offset = 0;
    while (offset + 2 <= buf.length) {
      const opcode = buf[offset] & 0x0f;
      const masked = (buf[offset + 1] & 0x80) !== 0;
      let len = buf[offset + 1] & 0x7f;
      let pos = offset + 2;
      if (len === 126) { len = buf.readUInt16BE(pos); pos += 2; }
      else if (len === 127) { break; }
      const mask = masked ? buf.subarray(pos, pos + 4) : null;
      if (masked) pos += 4;
      if (pos + len > buf.length) break;
      const payload = Buffer.alloc(len);
      for (let i = 0; i < len; i++) {
        payload[i] = mask ? (buf[pos + i] ^ mask[i % 4]) : buf[pos + i];
      }
      offset = pos + len;
      if (opcode === 0x08) {
        socket.end();
        break;
      }
      if (opcode === 0x01) {
        try { handleCommand(JSON.parse(payload.toString('utf8'))); } catch (_) {}
      }
    }
  });

  socket.on('close', () => wsClients.delete(socket));
  socket.on('error', () => wsClients.delete(socket));
});

server.listen(PORT, '127.0.0.1', () => {
  console.log(`R150_MOCK_READY http://127.0.0.1:${PORT}`);
});

process.on('SIGTERM', () => { clearInterval(simTimer); server.close(() => process.exit(0)); });
process.on('SIGINT', () => { clearInterval(simTimer); server.close(() => process.exit(0)); });
