import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { DockPowerDb } from './db.js';
import { ChargingSimulator } from './simulator.js';
import type { AllocationMode, NotificationRecord, PortId, SimPreset, TelemetrySnapshot } from './types.js';
import { dispatchWebhook, validateWebhookUrl } from './webhook.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = fs.existsSync(path.resolve(__dirname, '../../public'))
  ? path.resolve(__dirname, '../../public')
  : path.resolve(__dirname, '../public');

const MIME_TYPES: Record<string, string> = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
};

const VALID_PORTS = new Set<PortId>(['C1', 'C2', 'C3', 'C4']);
const VALID_MODES = new Set<AllocationMode>(['ai_dynamic', 'single_100w', 'night_quiet']);
const VALID_PRESETS = new Set<SimPreset>(['office_4dev', 'peak_140w', 'almost_full', 'thermal_stress']);

export interface AppOptions {
  port?: number;
  host?: string;
  dbPath?: string;
  tickMs?: number;
  allowLocalWebhooks?: boolean;
  simAutoStart?: boolean;
}

export interface DockPowerApp {
  server: http.Server;
  db: DockPowerDb;
  simulator: ChargingSimulator;
  getLatest: () => TelemetrySnapshot;
  stepOnce: () => Promise<TelemetrySnapshot>;
  close: () => Promise<void>;
}

async function readJsonBody(req: http.IncomingMessage): Promise<Record<string, unknown>> {
  const chunks: Buffer[] = [];
  let total = 0;
  for await (const chunk of req) {
    const buf = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
    total += buf.length;
    if (total > 64 * 1024) throw new Error('Payload too large');
    chunks.push(buf);
  }
  if (chunks.length === 0) return {};
  return JSON.parse(Buffer.concat(chunks).toString('utf8')) as Record<string, unknown>;
}

function sendJson(res: http.ServerResponse, status: number, body: unknown): void {
  const payload = JSON.stringify(body);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  });
  res.end(payload);
}

export function createApp(opts: AppOptions = {}): DockPowerApp {
  const dbPath = opts.dbPath ?? process.env.DB_PATH ?? '/tmp/dockpower140.db';
  const tickMs = opts.tickMs ?? Number(process.env.TICK_MS ?? 1000);
  const allowLocalWebhooks = opts.allowLocalWebhooks ?? process.env.ALLOW_LOCAL_WEBHOOKS === 'true';

  const db = new DockPowerDb(dbPath);
  const cfg0 = db.getConfig();
  if (opts.simAutoStart !== undefined) {
    db.updateConfig({ simEnabled: opts.simAutoStart });
  }
  const simulator = new ChargingSimulator(cfg0.simPreset);

  const sseClients = new Set<http.ServerResponse>();
  let latestSnapshot: TelemetrySnapshot;

  const broadcast = (event: string, data: unknown): void => {
    const frame = `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
    for (const client of sseClients) {
      try {
        client.write(frame);
      } catch {
        sseClients.delete(client);
      }
    }
  };

  const emitNotification = async (
    n: Omit<NotificationRecord, 'id' | 'acknowledged' | 'webhookStatus'>,
  ): Promise<NotificationRecord> => {
    const cfg = db.getConfig();
    const initialStatus = cfg.webhookEnabled && cfg.webhookUrl ? 'pending' : 'disabled';
    const rec = db.insertNotification({ ...n, webhookStatus: initialStatus });
    broadcast('notification', rec);

    if (cfg.webhookEnabled && cfg.webhookUrl) {
      const status = await dispatchWebhook(cfg.webhookUrl, rec, allowLocalWebhooks);
      db.updateNotificationWebhookStatus(rec.id, status);
      rec.webhookStatus = status;
      broadcast('notification_updated', rec);
    }
    return rec;
  };

  // Seed initial telemetry sample so first GET /api/state is immediately populated
  const seed = simulator.step(db.getConfig(), db.getPortPolicies(), 1);
  latestSnapshot = seed.snapshot;
  db.insertTelemetry(latestSnapshot);

  const stepOnce = async (): Promise<TelemetrySnapshot> => {
    const cfg = db.getConfig();
    const policies = db.getPortPolicies();
    const { snapshot, events } = simulator.step(cfg, policies, 1);
    latestSnapshot = snapshot;
    db.insertTelemetry(snapshot);
    broadcast('telemetry', snapshot);

    for (const ev of events) {
      await emitNotification({
        ts: Date.now(),
        level: ev.level,
        portId: ev.portId,
        eventType: ev.eventType,
        title: ev.title,
        message: ev.message,
      });
    }
    return snapshot;
  };

  let timer: NodeJS.Timeout | null = null;
  if (tickMs > 0) {
    timer = setInterval(() => {
      if (!db.getConfig().simEnabled) return;
      void stepOnce().catch(() => {});
    }, tickMs);
    timer.unref();
  }

  const server = http.createServer(async (req, res) => {
    try {
      const url = new URL(req.url ?? '/', `http://${req.headers.host ?? '127.0.0.1'}`);
      const pathname = url.pathname;
      const method = req.method ?? 'GET';

      if (method === 'GET' && pathname === '/api/health') {
        return sendJson(res, 200, {
          ok: true,
          service: 'dockpower-dashboard',
          version: '1.0.0',
          source: latestSnapshot.source,
          uptimeSec: Math.round(process.uptime()),
        });
      }

      if (method === 'GET' && pathname === '/api/state') {
        return sendJson(res, 200, {
          latest: latestSnapshot,
          config: db.getConfig(),
          ports: db.getPortPolicies(),
          notifications: db.getNotifications(30),
          history: db.getHistory(90),
        });
      }

      if (method === 'GET' && pathname === '/api/history') {
        const limit = Number(url.searchParams.get('limit') ?? 120);
        return sendJson(res, 200, { history: db.getHistory(limit) });
      }

      if (method === 'GET' && pathname === '/api/stream') {
        res.writeHead(200, {
          'Content-Type': 'text/event-stream',
          'Cache-Control': 'no-cache',
          Connection: 'keep-alive',
        });
        res.write(`event: telemetry\ndata: ${JSON.stringify(latestSnapshot)}\n\n`);
        sseClients.add(res);
        req.on('close', () => sseClients.delete(res));
        return;
      }

      if (method === 'PATCH' && pathname === '/api/config') {
        const body = await readJsonBody(req);
        const patch: Record<string, unknown> = {};
        if (typeof body.mode === 'string' && VALID_MODES.has(body.mode as AllocationMode)) patch.mode = body.mode;
        if (typeof body.priorityPort === 'string' && VALID_PORTS.has(body.priorityPort as PortId)) {
          patch.priorityPort = body.priorityPort;
        }
        if (typeof body.stage1TempC === 'number') patch.stage1TempC = Math.max(50, Math.min(75, body.stage1TempC));
        if (typeof body.stage2TempC === 'number') patch.stage2TempC = Math.max(60, Math.min(82, body.stage2TempC));
        if (typeof body.criticalTempC === 'number') patch.criticalTempC = Math.max(70, Math.min(95, body.criticalTempC));
        if (typeof body.webhookUrl === 'string') {
          if (body.webhookUrl.trim() !== '') {
            const v = validateWebhookUrl(body.webhookUrl, allowLocalWebhooks);
            if (!v.ok) return sendJson(res, 400, { error: v.reason });
          }
          patch.webhookUrl = body.webhookUrl.trim();
        }
        if (typeof body.webhookEnabled === 'boolean') patch.webhookEnabled = body.webhookEnabled;
        if (typeof body.browserNotifyEnabled === 'boolean') patch.browserNotifyEnabled = body.browserNotifyEnabled;

        const updated = db.updateConfig(patch);
        const snap = await stepOnce();
        broadcast('config', updated);
        return sendJson(res, 200, { config: updated, latest: snap });
      }

      if (method === 'PATCH' && pathname.startsWith('/api/ports/')) {
        const portId = pathname.slice('/api/ports/'.length).toUpperCase() as PortId;
        if (!VALID_PORTS.has(portId)) return sendJson(res, 404, { error: 'Unknown port' });
        const body = await readJsonBody(req);
        const patch: Record<string, unknown> = {};
        if (typeof body.label === 'string' && body.label.trim()) patch.label = body.label.trim();
        if (typeof body.enabled === 'boolean') patch.enabled = body.enabled;
        if (typeof body.maxPowerW === 'number') patch.maxPowerW = body.maxPowerW;
        if (typeof body.batteryProtectCutoff === 'boolean') patch.batteryProtectCutoff = body.batteryProtectCutoff;

        const updated = db.updatePortPolicy(portId, patch);
        const snap = await stepOnce();
        return sendJson(res, 200, { port: updated, latest: snap });
      }

      if (method === 'POST' && pathname === '/api/simulator/control') {
        const body = await readJsonBody(req);
        const patch: Record<string, unknown> = {};
        if (typeof body.simEnabled === 'boolean') patch.simEnabled = body.simEnabled;
        if (typeof body.simSpeed === 'number') patch.simSpeed = Math.max(1, Math.min(20, body.simSpeed));
        if (typeof body.simPreset === 'string' && VALID_PRESETS.has(body.simPreset as SimPreset)) {
          patch.simPreset = body.simPreset;
          simulator.loadPreset(body.simPreset as SimPreset);
        } else if (body.reset === true) {
          simulator.loadPreset(db.getConfig().simPreset);
        }
        const cfg = db.updateConfig(patch);
        const snap = await stepOnce();
        broadcast('config', cfg);
        return sendJson(res, 200, { config: cfg, latest: snap });
      }

      if (method === 'POST' && pathname === '/api/telemetry/ingest') {
        const body = await readJsonBody(req);
        const policies = db.getPortPolicies();
        const cfg = db.getConfig();
        const rawPorts = Array.isArray(body.ports) ? body.ports : [];
        const ports = policies.map((pol, idx) => {
          const rp = (rawPorts[idx] ?? {}) as Record<string, unknown>;
          const v = Number(rp.v ?? rp.voltageV ?? 0);
          const a = Number(rp.a ?? rp.currentA ?? 0);
          const w = Number(rp.w ?? rp.powerW ?? Number((v * a).toFixed(1)));
          return {
            portId: pol.portId,
            label: pol.label,
            connected: w > 0.2 || a > 0.03,
            enabled: pol.enabled,
            voltageV: v,
            currentA: a,
            powerW: w,
            allocatedLimitW: pol.maxPowerW,
            userMaxW: pol.maxPowerW,
            requestedMaxW: pol.maxPowerW,
            protocol: (typeof rp.protocol === 'string' ? rp.protocol : w > 25 ? 'PD 3.0' : w > 0 ? 'USB_5V' : 'NONE') as TelemetrySnapshot['ports'][number]['protocol'],
            phase: (w >= 10 ? 'FAST_CHARGE' : w > 0.2 ? 'TRICKLE_FULL' : 'IDLE') as TelemetrySnapshot['ports'][number]['phase'],
            socPct: null,
            batteryProtectCutoff: pol.batteryProtectCutoff,
            trickleSeconds: 0,
          };
        });
        const totalPowerW = Number(ports.reduce((s, p) => s + p.powerW, 0).toFixed(1));
        const inputVoltageV = Number(body.inputVoltageV ?? 24.0);
        const tempAbC = Number(body.tempAbC ?? 38.0);
        const tempCdC = Number(body.tempCdC ?? 37.0);
        latestSnapshot = {
          ts: Date.now(),
          source: 'esp32s3',
          inputVoltageV,
          inputVoltageOk: inputVoltageV >= 21.5 && inputVoltageV <= 30.0,
          totalPowerW,
          effectiveBudgetW: cfg.mode === 'night_quiet' ? 65 : 140,
          mode: cfg.mode,
          priorityPort: cfg.priorityPort,
          tempAbC,
          tempCdC,
          maxTempC: Math.max(tempAbC, tempCdC),
          fanPwmPct: Number(body.fanPwmPct ?? 25),
          fanRpm: Number(body.fanRpm ?? 1800),
          thermalStage: 'NORMAL',
          ntcFault: false,
          fanStallFault: false,
          ports,
        };
        db.insertTelemetry(latestSnapshot);
        broadcast('telemetry', latestSnapshot);
        return sendJson(res, 200, { ok: true, latest: latestSnapshot });
      }

      if (method === 'POST' && pathname === '/api/notifications/test-webhook') {
        const cfg = db.getConfig();
        if (!cfg.webhookUrl) {
          return sendJson(res, 400, { error: '请先填写 Webhook URL 并保存' });
        }
        const rec = await emitNotification({
          ts: Date.now(),
          level: 'info',
          portId: 'C1',
          eventType: 'WEBHOOK_TEST',
          title: 'DockPower 140 Webhook 连通性测试',
          message: `测试通知已发出 · 当前总输出 ${latestSnapshot.totalPowerW.toFixed(1)}W · 最高温 ${latestSnapshot.maxTempC.toFixed(1)}°C`,
        });
        return sendJson(res, 200, { notification: rec });
      }

      if (method === 'POST' && pathname === '/api/notifications/ack') {
        const count = db.acknowledgeAllNotifications();
        return sendJson(res, 200, { acknowledged: count });
      }

      if (method === 'GET' && pathname === '/api/export/csv') {
        const rows = db.getHistory(500);
        const header = 'timestamp,source,mode,input_v,total_w,budget_w,temp_ab_c,temp_cd_c,fan_pwm_pct,fan_rpm,thermal_stage,c1_w,c2_w,c3_w,c4_w';
        const lines = rows.map((r) =>
          [
            new Date(r.ts).toISOString(),
            r.source,
            r.mode,
            r.inputVoltageV,
            r.totalPowerW,
            r.effectiveBudgetW,
            r.tempAbC,
            r.tempCdC,
            r.fanPwmPct,
            r.fanRpm,
            r.thermalStage,
            r.ports[0]?.powerW ?? 0,
            r.ports[1]?.powerW ?? 0,
            r.ports[2]?.powerW ?? 0,
            r.ports[3]?.powerW ?? 0,
          ].join(','),
        );
        res.writeHead(200, {
          'Content-Type': 'text/csv; charset=utf-8',
          'Content-Disposition': 'attachment; filename="dockpower140-telemetry.csv"',
        });
        res.end([header, ...lines].join('\n') + '\n');
        return;
      }

      // Static frontend assets
      if (method === 'GET') {
        const rel = pathname === '/' ? '/index.html' : pathname;
        const safePath = path.normalize(path.join(PUBLIC_DIR, rel));
        if (!safePath.startsWith(PUBLIC_DIR) || !fs.existsSync(safePath) || !fs.statSync(safePath).isFile()) {
          res.writeHead(404);
          res.end('Not Found');
          return;
        }
        const ext = path.extname(safePath);
        res.writeHead(200, { 'Content-Type': MIME_TYPES[ext] ?? 'application/octet-stream' });
        fs.createReadStream(safePath).pipe(res);
        return;
      }

      sendJson(res, 405, { error: 'Method Not Allowed' });
    } catch (err) {
      sendJson(res, 500, { error: err instanceof Error ? err.message : 'Internal server error' });
    }
  });

  const close = async (): Promise<void> => {
    if (timer) clearInterval(timer);
    for (const c of sseClients) c.end();
    sseClients.clear();
    await new Promise<void>((resolve) => server.close(() => resolve()));
    db.close();
  };

  return {
    server,
    db,
    simulator,
    getLatest: () => latestSnapshot,
    stepOnce,
    close,
  };
}

// Run standalone when invoked directly
const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const port = Number(process.env.PORT ?? 3000);
  const host = process.env.HOST ?? '127.0.0.1';
  const app = createApp();
  app.server.listen(port, host, () => {
    console.log(`DockPower 140 Dashboard listening on http://${host}:${port}`);
  });
  const shutdown = (): void => {
    void app.close().then(() => process.exit(0));
  };
  process.on('SIGINT', shutdown);
  process.on('SIGTERM', shutdown);
}
