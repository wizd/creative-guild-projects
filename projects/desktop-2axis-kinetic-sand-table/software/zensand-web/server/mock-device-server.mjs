#!/usr/bin/env node
/**
 * Lightweight local static server + ESP32-C3 REST API simulator for ZenSand Mini WebUI.
 * Serves the production `dist/` bundle and implements `/api/status`, `/api/playlist`,
 * `/api/light`, and `/api/motion/command` on 127.0.0.1.
 */
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DIST_DIR = path.resolve(__dirname, '..', 'dist');
const PORT = Number(process.env.PORT || 8787);
const HOST = process.env.HOST || '127.0.0.1';

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.json': 'application/json; charset=utf-8',
  '.thr': 'text/plain; charset=utf-8',
};

const deviceState = {
  state: 'running',
  homed: true,
  theta_rad: 0.0,
  rho_mm: 0.0,
  pattern_id: 'lotus_petals',
  progress: 0.25,
  speed_scale: 1.0,
  ledBrightness: 82,
  ledEnabled: true,
  ledMode: 'steady',
  connected: true,
};

let playlistState = {
  items: [
    { id: 'q-1', slug: 'lotus_petals', title: '12-Petal Lotus / 十二瓣莲花纹' },
    { id: 'q-2', slug: 'golden_mandala', title: 'Golden-Angle Mandala / 黄金角曼陀罗' },
    { id: 'q-3', slug: 'archimedes_spiral', title: 'Archimedes Spiral / 阿基米德等距螺旋' },
  ],
  loop: true,
  auto_clear: true,
  current_index: 0,
};

function sendJson(res, status, data) {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
  });
  res.end(body);
}

function readJsonBody(req) {
  return new Promise((resolve) => {
    let raw = '';
    req.on('data', (chunk) => {
      raw += chunk;
      if (raw.length > 1024 * 1024) req.destroy();
    });
    req.on('end', () => {
      try {
        resolve(raw ? JSON.parse(raw) : {});
      } catch {
        resolve({});
      }
    });
  });
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url || '/', `http://${HOST}:${PORT}`);
  const p = url.pathname;

  if (p === '/health') {
    return sendJson(res, 200, { ok: true, service: 'zensand-mini-webui' });
  }
  if (p === '/api/status' && req.method === 'GET') {
    return sendJson(res, 200, deviceState);
  }
  if (p === '/api/playlist' && req.method === 'GET') {
    return sendJson(res, 200, playlistState);
  }
  if (p === '/api/playlist' && req.method === 'PUT') {
    const body = await readJsonBody(req);
    playlistState = { ...playlistState, ...body };
    return sendJson(res, 200, { ok: true, playlist: playlistState });
  }
  if (p === '/api/light' && req.method === 'POST') {
    const body = await readJsonBody(req);
    if (typeof body.brightness === 'number') deviceState.ledBrightness = Math.max(0, Math.min(100, body.brightness));
    if (typeof body.enabled === 'boolean') deviceState.ledEnabled = body.enabled;
    if (body.mode === 'steady' || body.mode === 'breathe') deviceState.ledMode = body.mode;
    return sendJson(res, 200, { ok: true, light: { brightness: deviceState.ledBrightness, enabled: deviceState.ledEnabled, mode: deviceState.ledMode } });
  }
  if (p === '/api/motion/command' && req.method === 'POST') {
    const body = await readJsonBody(req);
    if (body.command === 'estop') deviceState.state = 'estop';
    else if (body.command === 'pause') deviceState.state = 'paused';
    else if (body.command === 'play') deviceState.state = 'running';
    else if (body.command === 'home') {
      deviceState.state = 'homing';
      deviceState.homed = true;
    }
    if (body.pattern_id) deviceState.pattern_id = body.pattern_id;
    return sendJson(res, 200, { ok: true, state: deviceState.state });
  }

  // Static file serving from dist/
  const rel = p === '/' ? 'index.html' : p.replace(/^\/+/, '');
  const full = path.resolve(DIST_DIR, rel);
  if (!full.startsWith(DIST_DIR) || !fs.existsSync(full) || fs.statSync(full).isDirectory()) {
    const fallback = path.join(DIST_DIR, 'index.html');
    if (fs.existsSync(fallback)) {
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      return fs.createReadStream(fallback).pipe(res);
    }
    res.writeHead(404);
    return res.end('Not Found');
  }

  const ext = path.extname(full);
  res.writeHead(200, { 'Content-Type': MIME[ext] || 'application/octet-stream' });
  fs.createReadStream(full).pipe(res);
});

server.listen(PORT, HOST, () => {
  console.log(`ZenSand Mini WebUI listening at http://${HOST}:${PORT}`);
});
