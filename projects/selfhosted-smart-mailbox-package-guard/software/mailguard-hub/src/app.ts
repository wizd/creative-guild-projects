import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { MailGuardStore, toPublicChannel } from './db.js';
import { buildProviderPayload, dispatchNotification } from './notifications.js';
import type { EventType, IngestPayload, Mailbox, MailboxEvent, NotificationProvider, SensorMode } from './types.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = path.join(__dirname, 'public');

const MIME_TYPES: Record<string, string> = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.json': 'application/json; charset=utf-8',
};

export interface AppConfig {
  store: MailGuardStore;
  allowLocalWebhooks?: boolean;
}

export interface MailGuardApp {
  server: http.Server;
  sinkReceipts: Array<{ received_at: string; headers: Record<string, string | string[] | undefined>; body: unknown }>;
  close: () => Promise<void>;
}

function sendJson(res: http.ServerResponse, status: number, data: unknown): void {
  const payload = JSON.stringify(data);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
  });
  res.end(payload);
}

async function readJsonBody<T = Record<string, unknown>>(req: http.IncomingMessage): Promise<T> {
  const chunks: Buffer[] = [];
  let total = 0;
  for await (const chunk of req) {
    const buf = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
    total += buf.length;
    if (total > 256 * 1024) {
      throw new Error('Payload too large');
    }
    chunks.push(buf);
  }
  const raw = Buffer.concat(chunks).toString('utf8').trim();
  if (!raw) return {} as T;
  return JSON.parse(raw) as T;
}

function isValidProvider(p: unknown): p is NotificationProvider {
  return p === 'webhook' || p === 'telegram' || p === 'feishu' || p === 'discord';
}

function isValidEventType(e: unknown): e is EventType {
  return (
    e === 'DELIVERY' ||
    e === 'PICKUP' ||
    e === 'RESET' ||
    e === 'DOOR_OPEN' ||
    e === 'LOW_BATTERY' ||
    e === 'HEARTBEAT' ||
    e === 'SENSOR_FAULT'
  );
}

export function createMailGuardApp(config: AppConfig): MailGuardApp {
  const { store } = config;
  const allowLocalWebhooks = Boolean(config.allowLocalWebhooks);
  const sseClients = new Set<http.ServerResponse>();
  const sinkReceipts: MailGuardApp['sinkReceipts'] = [];

  function broadcastSse(event: string, data: unknown): void {
    const frame = `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
    for (const client of sseClients) {
      try {
        client.write(frame);
      } catch {
        sseClients.delete(client);
      }
    }
  }

  async function notifySubscribedChannels(mailbox: Mailbox, event: MailboxEvent, lowBat: boolean): Promise<void> {
    const channels = store.listChannels().filter((c) => c.enabled === 1);
    for (const ch of channels) {
      const shouldSend =
        (event.event_type === 'DELIVERY' && ch.notify_on_delivery === 1) ||
        ((event.event_type === 'LOW_BATTERY' || lowBat) && ch.notify_on_low_battery === 1);
      if (!shouldSend) continue;

      const result = await dispatchNotification(
        ch,
        { mailbox, event },
        { dryRun: false, allowLocal: allowLocalWebhooks, timeoutMs: 4000 },
      );
      store.addNotificationLog({
        channelId: ch.id,
        eventId: event.id,
        provider: ch.provider,
        status: result.status,
        httpStatus: result.httpStatus,
        payloadPreview: JSON.stringify(result.payload),
        errorMessage: result.errorMessage,
      });
    }
  }

  function buildDashboardPayload() {
    const mailboxes = store.listMailboxes();
    const events = store.listEvents({ limit: 50 });
    const channels = store.listChannels().map(toPublicChannel);
    const logs = store.listNotificationLogs(20);
    const batteryHistory = store.getBatteryHistory(12);
    const lowBatteryMailboxes = mailboxes.filter((m) => m.battery_mv <= m.low_battery_mv);
    const raisedCount = mailboxes.filter((m) => m.flag_state === 'RAISED').length;
    const totalPendingParcels = mailboxes.reduce((sum, m) => sum + m.parcel_count, 0);

    return {
      summary: {
        mailbox_count: mailboxes.length,
        raised_flags: raisedCount,
        pending_parcels: totalPendingParcels,
        low_battery_alerts: lowBatteryMailboxes.length,
        enabled_channels: channels.filter((c) => c.enabled === 1).length,
      },
      mailboxes,
      low_battery_mailboxes: lowBatteryMailboxes,
      events,
      channels,
      notification_logs: logs,
      battery_history: batteryHistory,
      allow_local_webhooks: allowLocalWebhooks,
    };
  }

  const server = http.createServer(async (req, res) => {
    const url = new URL(req.url ?? '/', `http://${req.headers.host ?? '127.0.0.1'}`);
    const pathname = url.pathname;
    const method = req.method ?? 'GET';

    try {
      // Healthcheck
      if (method === 'GET' && pathname === '/health') {
        sendJson(res, 200, { ok: true, service: 'mailguard-hub', version: '1.0.0', uptime_s: Math.round(process.uptime()) });
        return;
      }

      // SSE live event stream
      if (method === 'GET' && pathname === '/api/v1/events/stream') {
        res.writeHead(200, {
          'Content-Type': 'text/event-stream',
          'Cache-Control': 'no-cache',
          Connection: 'keep-alive',
        });
        res.write(`event: connected\ndata: ${JSON.stringify({ ok: true })}\n\n`);
        sseClients.add(res);
        req.on('close', () => sseClients.delete(res));
        return;
      }

      // Local test webhook echo sink (for offline/self-hosted E2E verification)
      if (method === 'POST' && pathname === '/api/v1/test-sink') {
        const body = await readJsonBody(req);
        sinkReceipts.unshift({ received_at: new Date().toISOString(), headers: req.headers, body });
        if (sinkReceipts.length > 30) sinkReceipts.length = 30;
        sendJson(res, 200, { ok: true, received: true, count: sinkReceipts.length });
        return;
      }
      if (method === 'GET' && pathname === '/api/v1/test-sink') {
        sendJson(res, 200, { receipts: sinkReceipts });
        return;
      }

      // Aggregated dashboard snapshot
      if (method === 'GET' && pathname === '/api/v1/dashboard') {
        sendJson(res, 200, buildDashboardPayload());
        return;
      }

      // Mailboxes CRUD
      if (method === 'GET' && pathname === '/api/v1/mailboxes') {
        sendJson(res, 200, { mailboxes: store.listMailboxes() });
        return;
      }
      if (method === 'POST' && pathname === '/api/v1/mailboxes') {
        const body = await readJsonBody<Record<string, unknown>>(req);
        const name = String(body.name ?? '').trim();
        const deviceId = String(body.device_id ?? '').trim();
        if (!name || !deviceId) {
          sendJson(res, 400, { error: 'name and device_id are required' });
          return;
        }
        const mb = store.createMailbox({
          name,
          location: String(body.location ?? ''),
          device_id: deviceId,
          sensor_mode: (body.sensor_mode === 'reed_only' ? 'reed_only' : 'vl53l0x_reed') as SensorMode,
          empty_distance_mm: body.empty_distance_mm ? Number(body.empty_distance_mm) : 200,
          delivery_threshold_mm: body.delivery_threshold_mm ? Number(body.delivery_threshold_mm) : undefined,
          low_battery_mv: body.low_battery_mv ? Number(body.low_battery_mv) : 2400,
        });
        broadcastSse('update', { type: 'mailbox_created', mailbox_id: mb.id });
        sendJson(res, 201, { mailbox: mb });
        return;
      }

      // Mailbox item routes
      const mbMatch = pathname.match(/^\/api\/v1\/mailboxes\/(\d+)(?:\/(reset|simulate))?$/);
      if (mbMatch) {
        const mbId = Number(mbMatch[1]);
        const action = mbMatch[2];
        const existing = store.getMailboxById(mbId);
        if (!existing) {
          sendJson(res, 404, { error: 'Mailbox not found' });
          return;
        }

        if (!action && method === 'PATCH') {
          const body = await readJsonBody<Record<string, unknown>>(req);
          const updated = store.updateMailbox(mbId, {
            name: body.name !== undefined ? String(body.name) : undefined,
            location: body.location !== undefined ? String(body.location) : undefined,
            sensor_mode: body.sensor_mode === 'reed_only' ? 'reed_only' : body.sensor_mode === 'vl53l0x_reed' ? 'vl53l0x_reed' : undefined,
            empty_distance_mm: body.empty_distance_mm !== undefined ? Number(body.empty_distance_mm) : undefined,
            delivery_threshold_mm: body.delivery_threshold_mm !== undefined ? Number(body.delivery_threshold_mm) : undefined,
            low_battery_mv: body.low_battery_mv !== undefined ? Number(body.low_battery_mv) : undefined,
          });
          broadcastSse('update', { type: 'mailbox_updated', mailbox_id: mbId });
          sendJson(res, 200, { mailbox: updated });
          return;
        }

        if (!action && method === 'DELETE') {
          store.deleteMailbox(mbId);
          broadcastSse('update', { type: 'mailbox_deleted', mailbox_id: mbId });
          sendJson(res, 200, { ok: true });
          return;
        }

        if (action === 'reset' && method === 'POST') {
          const body = await readJsonBody<Record<string, unknown>>(req);
          const resRec = store.recordEvent({
            mailboxId: mbId,
            eventType: 'RESET',
            distanceMm: existing.empty_distance_mm,
            baselineMm: existing.empty_distance_mm,
            reedOpen: false,
            source: String(body.source ?? 'web-ui'),
            note: String(body.note ?? 'Flag cleared & mail marked collected'),
          });
          broadcastSse('update', { type: 'event', event: resRec.event });
          sendJson(res, 200, resRec);
          return;
        }

        if (action === 'simulate' && method === 'POST') {
          const body = await readJsonBody<Record<string, unknown>>(req);
          const kind = String(body.kind ?? 'DELIVERY').toUpperCase();
          let eventType: EventType = 'DELIVERY';
          let distanceMm = Math.max(35, Math.round(existing.empty_distance_mm * 0.36));
          let batteryMv = existing.battery_mv;
          let reedOpen = true;
          let note = 'Simulated parcel drop (VL53L0X + reed interrupt)';

          if (kind === 'PICKUP') {
            eventType = 'PICKUP';
            distanceMm = existing.empty_distance_mm;
            note = 'Simulated parcel collection & flag reset';
          } else if (kind === 'LOW_BATTERY') {
            eventType = 'LOW_BATTERY';
            distanceMm = existing.last_distance_mm;
            batteryMv = Math.max(2100, existing.low_battery_mv - 140);
            reedOpen = false;
            note = `Simulated 2x AA battery drop to ${batteryMv}mV`;
          }

          const resRec = store.recordEvent({
            mailboxId: mbId,
            eventType,
            distanceMm,
            baselineMm: existing.empty_distance_mm,
            reedOpen,
            batteryMv,
            source: 'simulator',
            note,
          });
          await notifySubscribedChannels(resRec.mailbox, resRec.event, resRec.lowBatteryTriggered);
          broadcastSse('update', { type: 'event', event: resRec.event });
          sendJson(res, 201, resRec);
          return;
        }
      }

      // Hardware / ESP-NOW bridge / MQTT bridge telemetry ingestion
      if (method === 'POST' && pathname === '/api/v1/events/ingest') {
        const body = await readJsonBody<IngestPayload>(req);
        if (!body.device_id || !isValidEventType(body.event_type)) {
          sendJson(res, 400, { error: 'Valid device_id and event_type are required' });
          return;
        }
        let mb = store.getMailboxByDeviceId(body.device_id);
        if (!mb) {
          mb = store.createMailbox({
            name: `Auto-Discovered (${body.device_id})`,
            location: 'Unassigned',
            device_id: body.device_id,
            empty_distance_mm: body.baseline_mm ?? 200,
          });
        }
        const rec = store.recordEvent({
          mailboxId: mb.id,
          eventType: body.event_type,
          distanceMm: body.distance_mm,
          baselineMm: body.baseline_mm,
          reedOpen: body.reed_open,
          batteryMv: body.battery_mv,
          batteryPct: body.battery_pct,
          rssi: body.rssi,
          source: body.source ?? 'http',
          note: body.note ?? `Ingested seq=${body.seq ?? 0}`,
        });
        await notifySubscribedChannels(rec.mailbox, rec.event, rec.lowBatteryTriggered);
        broadcastSse('update', { type: 'event', event: rec.event });
        sendJson(res, 201, rec);
        return;
      }

      // Filterable timeline events
      if (method === 'GET' && pathname === '/api/v1/events') {
        const mailboxId = url.searchParams.get('mailbox_id');
        const eventType = url.searchParams.get('event_type') ?? undefined;
        const limit = url.searchParams.get('limit');
        const events = store.listEvents({
          mailboxId: mailboxId ? Number(mailboxId) : undefined,
          eventType,
          limit: limit ? Number(limit) : 60,
        });
        sendJson(res, 200, { events });
        return;
      }

      // Indoor Dock sync endpoints
      if (method === 'GET' && pathname === '/api/v1/dock/state') {
        const mailboxes = store.listMailboxes();
        const anyRaised = mailboxes.some((m) => m.flag_state === 'RAISED');
        const anyLowBat = mailboxes.some((m) => m.battery_mv <= m.low_battery_mv);
        const totalParcels = mailboxes.reduce((s, m) => s + m.parcel_count, 0);
        sendJson(res, 200, {
          flag_state: anyRaised ? 'RAISED' : 'LOWERED',
          target_angle_deg: anyRaised ? 0 : -90,
          pending_parcels: totalParcels,
          low_battery_warn: anyLowBat,
          mailboxes: mailboxes.map((m) => ({
            device_id: m.device_id,
            flag_state: m.flag_state,
            parcel_count: m.parcel_count,
            battery_mv: m.battery_mv,
          })),
        });
        return;
      }

      if (method === 'POST' && pathname === '/api/v1/dock/ack') {
        const body = await readJsonBody<Record<string, unknown>>(req);
        const deviceId = String(body.device_id ?? '').trim();
        const targets = deviceId
          ? [store.getMailboxByDeviceId(deviceId)].filter((m): m is Mailbox => Boolean(m))
          : store.listMailboxes().filter((m) => m.flag_state === 'RAISED');

        const cleared: number[] = [];
        for (const mb of targets) {
          const rec = store.recordEvent({
            mailboxId: mb.id,
            eventType: 'RESET',
            distanceMm: mb.empty_distance_mm,
            source: 'dock-button',
            note: `Cleared via indoor dock ${String(body.dock_id ?? 'mg-desk-dock-01')}`,
          });
          cleared.push(mb.id);
          broadcastSse('update', { type: 'event', event: rec.event });
        }
        sendJson(res, 200, { ok: true, cleared_mailbox_ids: cleared });
        return;
      }

      // Notification Channels & Multi-Provider Tester
      if (method === 'GET' && pathname === '/api/v1/channels') {
        sendJson(res, 200, {
          channels: store.listChannels().map(toPublicChannel),
          logs: store.listNotificationLogs(25),
        });
        return;
      }

      if (method === 'POST' && pathname === '/api/v1/channels') {
        const body = await readJsonBody<Record<string, unknown>>(req);
        const name = String(body.name ?? '').trim();
        const provider = body.provider;
        const targetUrl = String(body.target_url ?? '').trim();
        if (!name || !isValidProvider(provider) || !targetUrl) {
          sendJson(res, 400, { error: 'name, valid provider (webhook|telegram|feishu|discord), and target_url are required' });
          return;
        }
        const ch = store.createChannel({
          name,
          provider,
          target_url: targetUrl,
          chat_id: String(body.chat_id ?? ''),
          secret_token: String(body.secret_token ?? ''),
          enabled: body.enabled !== false,
          notify_on_delivery: body.notify_on_delivery !== false,
          notify_on_low_battery: body.notify_on_low_battery !== false,
        });
        broadcastSse('update', { type: 'channel_created', channel_id: ch.id });
        sendJson(res, 201, { channel: toPublicChannel(ch) });
        return;
      }

      // Payload preview / ad-hoc provider tester (Webhook, Telegram, Feishu, Discord)
      if (method === 'POST' && pathname === '/api/v1/channels/preview') {
        const body = await readJsonBody<Record<string, unknown>>(req);
        const provider = body.provider;
        if (!isValidProvider(provider)) {
          sendJson(res, 400, { error: 'Invalid provider' });
          return;
        }
        const targetUrl = String(body.target_url ?? 'https://example.invalid/webhook').trim();
        const chatId = String(body.chat_id ?? '').trim();
        const secretToken = String(body.secret_token ?? '').trim();
        const dryRun = body.dry_run !== false;
        const mailboxes = store.listMailboxes();
        const mb =
          (body.mailbox_id ? store.getMailboxById(Number(body.mailbox_id)) : mailboxes[0]) ?? {
            id: 0,
            slug: 'demo',
            name: 'Front Gate Mailbox',
            location: 'North Gate',
            device_id: 'mg-front-mailbox-01',
            sensor_mode: 'vl53l0x_reed' as SensorMode,
            empty_distance_mm: 205,
            delivery_threshold_mm: 160,
            low_battery_mv: 2400,
            flag_state: 'RAISED' as const,
            parcel_count: 1,
            battery_mv: 2940,
            battery_pct: 85,
            last_distance_mm: 76,
            last_rssi: -58,
            last_seen_at: new Date().toISOString(),
            created_at: new Date().toISOString(),
          };
        const evType: EventType = isValidEventType(body.event_type) ? body.event_type : 'DELIVERY';
        const sampleEvent: MailboxEvent = {
          id: 0,
          mailbox_id: mb.id,
          mailbox_name: mb.name,
          device_id: mb.device_id,
          event_type: evType,
          distance_mm: evType === 'DELIVERY' ? 74 : mb.empty_distance_mm,
          baseline_mm: mb.empty_distance_mm,
          reed_open: evType === 'DELIVERY' ? 1 : 0,
          battery_mv: evType === 'LOW_BATTERY' ? 2280 : mb.battery_mv,
          battery_pct: evType === 'LOW_BATTERY' ? 8 : mb.battery_pct,
          rssi: mb.last_rssi,
          source: 'push-tester',
          note: 'Push notification tester trigger',
          created_at: new Date().toISOString(),
        };

        if (dryRun) {
          const built = buildProviderPayload(provider, targetUrl, chatId, secretToken, {
            mailbox: mb,
            event: sampleEvent,
            isTest: true,
          });
          const log = store.addNotificationLog({
            channelId: null,
            eventId: null,
            provider,
            status: 'DRY_RUN',
            httpStatus: 0,
            payloadPreview: JSON.stringify(built.body),
          });
          sendJson(res, 200, { status: 'DRY_RUN', headers: built.headers, payload: built.body, log });
          return;
        }

        const result = await dispatchNotification(
          { provider, target_url: targetUrl, chat_id: chatId, secret_token: secretToken },
          { mailbox: mb, event: sampleEvent, isTest: true },
          { dryRun: false, allowLocal: allowLocalWebhooks },
        );
        const log = store.addNotificationLog({
          channelId: null,
          eventId: null,
          provider,
          status: result.status,
          httpStatus: result.httpStatus,
          payloadPreview: JSON.stringify(result.payload),
          errorMessage: result.errorMessage,
        });
        broadcastSse('update', { type: 'notification_log', log });
        sendJson(res, 200, { ...result, log });
        return;
      }

      const chMatch = pathname.match(/^\/api\/v1\/channels\/(\d+)(?:\/(test))?$/);
      if (chMatch) {
        const chId = Number(chMatch[1]);
        const action = chMatch[2];
        const ch = store.getChannelById(chId);
        if (!ch) {
          sendJson(res, 404, { error: 'Channel not found' });
          return;
        }
        if (!action && method === 'DELETE') {
          store.deleteChannel(chId);
          broadcastSse('update', { type: 'channel_deleted', channel_id: chId });
          sendJson(res, 200, { ok: true });
          return;
        }
        if (action === 'test' && method === 'POST') {
          const body = await readJsonBody<Record<string, unknown>>(req);
          const dryRun = Boolean(body.dry_run);
          const mb = store.listMailboxes()[0];
          const sampleEvent: MailboxEvent = {
            id: 0,
            mailbox_id: mb?.id ?? 0,
            mailbox_name: mb?.name ?? 'Front Gate Mailbox',
            device_id: mb?.device_id ?? 'mg-front-mailbox-01',
            event_type: 'DELIVERY',
            distance_mm: 72,
            baseline_mm: mb?.empty_distance_mm ?? 200,
            reed_open: 1,
            battery_mv: mb?.battery_mv ?? 2940,
            battery_pct: mb?.battery_pct ?? 85,
            rssi: mb?.last_rssi ?? -58,
            source: 'channel-test',
            note: 'Channel test ping',
            created_at: new Date().toISOString(),
          };
          const result = await dispatchNotification(
            ch,
            { mailbox: mb, event: sampleEvent, isTest: true },
            { dryRun, allowLocal: allowLocalWebhooks },
          );
          const log = store.addNotificationLog({
            channelId: ch.id,
            eventId: null,
            provider: ch.provider,
            status: result.status,
            httpStatus: result.httpStatus,
            payloadPreview: JSON.stringify(result.payload),
            errorMessage: result.errorMessage,
          });
          broadcastSse('update', { type: 'notification_log', log });
          sendJson(res, 200, { ...result, log });
          return;
        }
      }

      // Static files (SPA)
      if (method === 'GET' && !pathname.startsWith('/api/')) {
        const rel = pathname === '/' ? 'index.html' : pathname.replace(/^\/+/, '');
        const safePath = path.resolve(PUBLIC_DIR, rel);
        if (!safePath.startsWith(PUBLIC_DIR) || !fs.existsSync(safePath) || fs.statSync(safePath).isDirectory()) {
          const fallback = path.join(PUBLIC_DIR, 'index.html');
          res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
          res.end(fs.readFileSync(fallback));
          return;
        }
        const ext = path.extname(safePath);
        res.writeHead(200, { 'Content-Type': MIME_TYPES[ext] ?? 'application/octet-stream' });
        res.end(fs.readFileSync(safePath));
        return;
      }

      sendJson(res, 404, { error: 'Not found' });
    } catch (err) {
      sendJson(res, 500, { error: err instanceof Error ? err.message : 'Internal server error' });
    }
  });

  return {
    server,
    sinkReceipts,
    async close() {
      for (const client of sseClients) {
        client.end();
      }
      sseClients.clear();
      await new Promise<void>((resolve) => server.close(() => resolve()));
    },
  };
}
