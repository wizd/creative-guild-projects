import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { AirTallyStudioController } from './discovery.js';
import type { ConnectionMode } from './types.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CONSOLE_ROOT = fs.existsSync(path.resolve(__dirname, '..', 'public'))
  ? path.resolve(__dirname, '..')
  : path.resolve(__dirname, '..', '..');
const PUBLIC_DIR = path.join(CONSOLE_ROOT, 'public');
const GLB_PATH = path.resolve(CONSOLE_ROOT, '..', '..', 'hardware', 'enclosure', 'airtally-assembly.glb');

const MIME: Record<string, string> = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.glb': 'model/gltf-binary',
};

function readJsonBody(req: http.IncomingMessage): Promise<Record<string, unknown>> {
  return new Promise((resolve, reject) => {
    const chunks: Buffer[] = [];
    let total = 0;
    req.on('data', (chunk: Buffer) => {
      total += chunk.length;
      if (total > 64 * 1024) {
        reject(new Error('Payload too large'));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => {
      if (chunks.length === 0) {
        resolve({});
        return;
      }
      try {
        resolve(JSON.parse(Buffer.concat(chunks).toString('utf8')) as Record<string, unknown>);
      } catch {
        reject(new Error('Invalid JSON'));
      }
    });
    req.on('error', reject);
  });
}

function sendJson(res: http.ServerResponse, status: number, body: unknown): void {
  const payload = JSON.stringify(body);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
  });
  res.end(payload);
}

export interface RunningConsoleServer {
  server: http.Server;
  controller: AirTallyStudioController;
  port: number;
  url: string;
  close: () => Promise<void>;
}

export function createConsoleServer(controller = new AirTallyStudioController()): {
  server: http.Server;
  controller: AirTallyStudioController;
} {
  const startedAt = Date.now();
  const sseClients = new Set<http.ServerResponse>();

  controller.subscribe((snap) => {
    const msg = `event: state\ndata: ${JSON.stringify(snap)}\n\n`;
    for (const res of sseClients) {
      try {
        res.write(msg);
      } catch {
        sseClients.delete(res);
      }
    }
  });

  const server = http.createServer(async (req, res) => {
    const reqUrl = new URL(req.url || '/', `http://${req.headers.host || '127.0.0.1'}`);
    const pathname = reqUrl.pathname;
    const method = req.method || 'GET';

    try {
      if (method === 'GET' && pathname === '/api/health') {
        const snap = controller.getSnapshot();
        sendJson(res, 200, {
          ok: true,
          mode: snap.connection.mode,
          deviceCount: snap.devices.length,
          uptimeMs: Date.now() - startedAt,
        });
        return;
      }

      if (method === 'GET' && pathname === '/api/state') {
        sendJson(res, 200, controller.getSnapshot());
        return;
      }

      if (method === 'GET' && pathname === '/api/events') {
        res.writeHead(200, {
          'Content-Type': 'text/event-stream; charset=utf-8',
          'Cache-Control': 'no-cache',
          Connection: 'keep-alive',
        });
        res.write(`event: state\ndata: ${JSON.stringify(controller.getSnapshot())}\n\n`);
        sseClients.add(res);
        req.on('close', () => sseClients.delete(res));
        return;
      }

      if (method === 'POST' && pathname === '/api/discover') {
        const result = await controller.discoverLanDevices(220);
        sendJson(res, 200, { ok: true, ...result, snapshot: controller.getSnapshot() });
        return;
      }

      if (method === 'POST' && pathname === '/api/director/cut') {
        sendJson(res, 200, { ok: true, snapshot: controller.cutTransition() });
        return;
      }

      if (method === 'POST' && pathname === '/api/director/program') {
        const body = await readJsonBody(req);
        const slot = Number(body.cameraSlot);
        if (!Number.isFinite(slot) || slot < 1 || slot > 8) {
          sendJson(res, 400, { ok: false, error: 'cameraSlot must be 1..8' });
          return;
        }
        sendJson(res, 200, { ok: true, snapshot: controller.setProgramCamera(slot) });
        return;
      }

      if (method === 'POST' && pathname === '/api/director/preview') {
        const body = await readJsonBody(req);
        const slot = Number(body.cameraSlot);
        if (!Number.isFinite(slot) || slot < 1 || slot > 8) {
          sendJson(res, 400, { ok: false, error: 'cameraSlot must be 1..8' });
          return;
        }
        sendJson(res, 200, { ok: true, snapshot: controller.setPreviewCamera(slot) });
        return;
      }

      if (method === 'POST' && pathname === '/api/director/flags') {
        const body = await readJsonBody(req);
        const snap = controller.updateFlags({
          streaming: typeof body.streaming === 'boolean' ? body.streaming : undefined,
          recording: typeof body.recording === 'boolean' ? body.recording : undefined,
          micMuted: typeof body.micMuted === 'boolean' ? body.micMuted : undefined,
          studioMode: typeof body.studioMode === 'boolean' ? body.studioMode : undefined,
        });
        sendJson(res, 200, { ok: true, snapshot: snap });
        return;
      }

      if (method === 'POST' && pathname === '/api/connection') {
        const body = await readJsonBody(req);
        const mode = body.mode as ConnectionMode;
        if (!['simulator', 'obs_v5', 'vmix'].includes(mode)) {
          sendJson(res, 400, { ok: false, error: 'mode must be simulator | obs_v5 | vmix' });
          return;
        }
        const snap = controller.configureConnection({
          mode,
          host: typeof body.host === 'string' ? body.host : undefined,
          port: typeof body.port === 'number' ? body.port : Number(body.port) || undefined,
          password: typeof body.password === 'string' ? body.password : undefined,
        });
        sendJson(res, 200, { ok: true, snapshot: snap });
        return;
      }

      const devCfgMatch = pathname.match(/^\/api\/devices\/([a-zA-Z0-9_-]+)\/config$/);
      if (method === 'POST' && devCfgMatch) {
        const body = await readJsonBody(req);
        const updated = controller.updateDeviceConfig(devCfgMatch[1], {
          name: typeof body.name === 'string' ? body.name : undefined,
          cameraSlot: body.cameraSlot !== undefined ? Number(body.cameraSlot) : undefined,
          scenePattern: typeof body.scenePattern === 'string' ? body.scenePattern : undefined,
          frontBrightnessPct: body.frontBrightnessPct !== undefined ? Number(body.frontBrightnessPct) : undefined,
          lowBatterySim: typeof body.lowBatterySim === 'boolean' ? body.lowBatterySim : undefined,
        });
        if (!updated) {
          sendJson(res, 404, { ok: false, error: 'Device not found' });
          return;
        }
        sendJson(res, 200, { ok: true, device: updated, snapshot: controller.getSnapshot() });
        return;
      }

      const devIdMatch = pathname.match(/^\/api\/devices\/([a-zA-Z0-9_-]+)\/identify$/);
      if (method === 'POST' && devIdMatch) {
        const updated = controller.identifyDevice(devIdMatch[1]);
        if (!updated) {
          sendJson(res, 404, { ok: false, error: 'Device not found' });
          return;
        }
        sendJson(res, 200, { ok: true, device: updated, snapshot: controller.getSnapshot() });
        return;
      }

      // Serve generated binary GLB 3D enclosure model
      if (method === 'GET' && pathname === '/models/airtally-assembly.glb') {
        if (fs.existsSync(GLB_PATH)) {
          const buf = fs.readFileSync(GLB_PATH);
          res.writeHead(200, {
            'Content-Type': 'model/gltf-binary',
            'Cache-Control': 'public, max-age=60',
          });
          res.end(buf);
          return;
        }
      }

      // Static frontend assets
      if (method === 'GET') {
        const rel = pathname === '/' ? 'index.html' : pathname.replace(/^\/+/, '');
        const resolved = path.resolve(PUBLIC_DIR, rel);
        if (resolved.startsWith(PUBLIC_DIR) && fs.existsSync(resolved) && fs.statSync(resolved).isFile()) {
          const ext = path.extname(resolved);
          res.writeHead(200, {
            'Content-Type': MIME[ext] || 'application/octet-stream',
            'X-Content-Type-Options': 'nosniff',
          });
          fs.createReadStream(resolved).pipe(res);
          return;
        }
      }

      sendJson(res, 404, { ok: false, error: 'Not Found' });
    } catch (err) {
      sendJson(res, 400, { ok: false, error: err instanceof Error ? err.message : 'Request failed' });
    }
  });

  server.on('close', () => {
    for (const r of sseClients) {
      try { r.end(); } catch { /* ignore */ }
    }
    sseClients.clear();
  });

  return { server, controller };
}

export async function startConsoleServer(port = 3480, host = '127.0.0.1'): Promise<RunningConsoleServer> {
  const { server, controller } = createConsoleServer();
  await new Promise<void>((resolve, reject) => {
    server.once('error', reject);
    server.listen(port, host, () => resolve());
  });
  const addr = server.address();
  const actualPort = typeof addr === 'object' && addr ? addr.port : port;
  return {
    server,
    controller,
    port: actualPort,
    url: `http://${host}:${actualPort}`,
    close: () => new Promise<void>((resolve) => server.close(() => resolve())),
  };
}
