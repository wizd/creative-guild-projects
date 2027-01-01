import { readFileSync } from "node:fs";
import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { extname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { AlertEngine } from "./alerts.js";
import { signHmacSha256, verifyHmacSha256 } from "./crypto.js";
import { AquaGuardDB } from "./db.js";
import type { AppConfig, BatteryType, TelemetryPayload, WebhookProvider } from "./types.js";
import { validateWebhookUrl, WebhookDispatcher } from "./webhooks.js";

const __dirname = fileURLToPath(new URL(".", import.meta.url));
const PUBLIC_DIR = resolve(__dirname, "public");

const MIME_TYPES: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
};

function sendJson(res: ServerResponse, status: number, data: unknown): void {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
  });
  res.end(body);
}

async function readBody(req: IncomingMessage, maxBytes = 65536): Promise<string> {
  return new Promise((resolveBody, rejectBody) => {
    const chunks: Buffer[] = [];
    let total = 0;
    req.on("data", (chunk: Buffer) => {
      total += chunk.length;
      if (total > maxBytes) {
        rejectBody(new Error("Payload too large"));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => resolveBody(Buffer.concat(chunks).toString("utf8")));
    req.on("error", rejectBody);
  });
}

export interface AquaGuardServerInstance {
  server: Server;
  db: AquaGuardDB;
  alerts: AlertEngine;
  webhooks: WebhookDispatcher;
  start(): Promise<{ port: number; host: string; url: string }>;
  stop(): Promise<void>;
}

export function createAquaGuardApp(config: AppConfig): AquaGuardServerInstance {
  const db = new AquaGuardDB(config.dbPath, config.seedDemo);
  const sseClients = new Set<ServerResponse>();

  const broadcast = (eventName: string, payload: unknown): void => {
    const frame = `event: ${eventName}\ndata: ${JSON.stringify(payload)}\n\n`;
    for (const res of sseClients) {
      try {
        res.write(frame);
      } catch {
        sseClients.delete(res);
      }
    }
  };

  const webhooks = new WebhookDispatcher(db, config.allowPrivateWebhooks, (delivery) => {
    broadcast("delivery", delivery);
  });
  const alerts = new AlertEngine(db, webhooks, broadcast);

  const checkAdminAuth = (req: IncomingMessage, res: ServerResponse): boolean => {
    if (!config.adminToken) return true;
    const provided = String(req.headers["x-admin-token"] ?? "");
    if (provided !== config.adminToken) {
      sendJson(res, 401, { ok: false, error: "Invalid or missing X-Admin-Token" });
      return false;
    }
    return true;
  };

  const buildOverview = () => {
    const now = Math.floor(Date.now() / 1000);
    const rawDevices = db.listDevices();
    const allAlerts = db.listAlerts(60);
    const openAlerts = allAlerts.filter((a) => a.status !== "resolved");
    const devices = rawDevices.map((d) => alerts.toPublicDevice(d, openAlerts, now));

    const temps = devices.map((d) => d.last_temp_c).filter((t): t is number => t !== null);
    const bats = devices.map((d) => d.last_battery_pct).filter((b): b is number => b !== null);

    return {
      ok: true,
      server_time: now,
      summary: {
        total_devices: devices.length,
        online_devices: devices.filter((d) => d.online).length,
        active_alerts: openAlerts.filter((a) => a.status === "active").length,
        acknowledged_alerts: openAlerts.filter((a) => a.status === "acknowledged").length,
        leak_count: openAlerts.filter((a) => a.alert_type === "LEAK").length,
        freeze_count: openAlerts.filter((a) => a.alert_type === "FREEZE").length,
        low_battery_count: openAlerts.filter((a) => a.alert_type === "LOW_BATTERY").length,
        offline_count: openAlerts.filter((a) => a.alert_type === "OFFLINE").length,
        min_temp_c: temps.length > 0 ? Math.min(...temps) : null,
        min_battery_pct: bats.length > 0 ? Math.min(...bats) : null,
      },
      devices,
      alerts: allAlerts,
      webhooks: db.listWebhooks().map((w) => ({
        ...w,
        enabled: w.enabled === 1,
      })),
      deliveries: db.listDeliveries(20),
    };
  };

  const server = createServer(async (req, res) => {
    try {
      const urlObj = new URL(req.url || "/", `http://${req.headers.host || "localhost"}`);
      const pathname = urlObj.pathname;
      const method = req.method || "GET";

      if (method === "GET" && pathname === "/healthz") {
        const cnt = db.listDevices().length;
        return sendJson(res, 200, { ok: true, status: "healthy", devices: cnt, uptime_s: Math.floor(process.uptime()) });
      }

      if (method === "GET" && pathname === "/api/v1/events") {
        res.writeHead(200, {
          "Content-Type": "text/event-stream; charset=utf-8",
          "Cache-Control": "no-cache",
          Connection: "keep-alive",
        });
        res.write(`event: connected\ndata: ${JSON.stringify({ ok: true, time: Date.now() })}\n\n`);
        sseClients.add(res);
        req.on("close", () => sseClients.delete(res));
        return;
      }

      if (method === "GET" && pathname === "/api/v1/overview") {
        return sendJson(res, 200, buildOverview());
      }

      // ---- Telemetry Ingest (real ESP32-C3 endpoint with HMAC-SHA256) ----
      if (method === "POST" && pathname === "/api/v1/ingest/telemetry") {
        const rawBody = await readBody(req);
        let body: TelemetryPayload;
        try {
          body = JSON.parse(rawBody) as TelemetryPayload;
        } catch {
          return sendJson(res, 400, { ok: false, error: "Invalid JSON body" });
        }
        if (!body.device_id || typeof body.temp_c !== "number" || typeof body.battery_mv !== "number") {
          return sendJson(res, 400, { ok: false, error: "Missing required telemetry fields: device_id, temp_c, battery_mv" });
        }
        const device = db.getDevice(body.device_id);
        if (!device) {
          return sendJson(res, 404, { ok: false, error: `Unknown device_id: ${body.device_id}` });
        }
        if (config.requireDeviceSignature) {
          const sig = String(req.headers["x-aquaguard-signature"] ?? "");
          if (!verifyHmacSha256(device.device_secret, rawBody, sig)) {
            return sendJson(res, 401, { ok: false, error: "Invalid X-AquaGuard-Signature" });
          }
        }
        const now = Math.floor(Date.now() / 1000);
        const result = await alerts.processTelemetry(device, body, now);
        const muteActive = result.updatedDevice.muted_until !== null && result.updatedDevice.muted_until > now;
        broadcast("overview", buildOverview());
        return sendJson(res, 200, {
          ok: true,
          server_time: now,
          mute_active: muteActive,
          freeze_threshold_c: result.updatedDevice.freeze_threshold_c,
          triggered_alerts: result.triggered.length,
          resolved_alerts: result.resolved.length,
        });
      }

      // ---- One-Click Drill Simulator (routes through real signed telemetry / alert / webhook pipeline) ----
      if (method === "POST" && pathname === "/api/v1/drill") {
        if (!checkAdminAuth(req, res)) return;
        const body = JSON.parse((await readBody(req)) || "{}") as {
          scenario?: "leak_floor" | "leak_drip" | "freeze" | "low_battery" | "offline" | "clear";
          device_id?: string;
        };
        const scenario = body.scenario || "leak_floor";
        const devices = db.listDevices();
        if (devices.length === 0) {
          return sendJson(res, 400, { ok: false, error: "No devices registered" });
        }

        const now = Math.floor(Date.now() / 1000);
        const pickDevice = (fallbackZone: string) =>
          (body.device_id ? db.getDevice(body.device_id) : undefined) ||
          devices.find((d) => d.zone === fallbackZone) ||
          devices[0];

        if (scenario === "clear") {
          for (const d of devices) {
            const payload: TelemetryPayload = {
              device_id: d.id,
              event_type: "drill_clear",
              wake_reason: "heartbeat_timer",
              wake_latency_ms: 12,
              leak_detected: false,
              leak_source: "none",
              temp_c: d.zone === "basement" ? 8.5 : 21.2,
              humidity_pct: 55.0,
              battery_mv: d.battery_type === "14500" ? 4100 : 3010,
              rssi_dbm: -54,
            };
            await alerts.processTelemetry(d, payload, now);
            db.updateDevice(d.id, { muted_until: null });
          }
          broadcast("overview", buildOverview());
          return sendJson(res, 200, { ok: true, scenario: "clear", overview: buildOverview() });
        }

        if (scenario === "offline") {
          const target = pickDevice("bathroom");
          db.updateDevice(target.id, { last_seen_at: now - target.offline_threshold_sec - 7200 });
          const triggered = await alerts.scanOfflineDevices(now);
          broadcast("overview", buildOverview());
          return sendJson(res, 200, { ok: true, scenario, device_id: target.id, triggered, overview: buildOverview() });
        }

        const target =
          scenario === "freeze"
            ? pickDevice("basement")
            : scenario === "low_battery"
              ? pickDevice("laundry")
              : pickDevice("kitchen");

        const payload: TelemetryPayload = {
          device_id: target.id,
          event_type:
            scenario === "freeze"
              ? "freeze_warning"
              : scenario === "low_battery"
                ? "low_battery_heartbeat"
                : "leak_alarm",
          wake_reason: scenario.startsWith("leak") ? "leak_comparator_irq" : "heartbeat_timer",
          wake_latency_ms: scenario.startsWith("leak") ? 18 : 14,
          leak_detected: scenario === "leak_floor" || scenario === "leak_drip",
          leak_source: scenario === "leak_drip" ? "drip" : scenario === "leak_floor" ? "floor" : "none",
          temp_c: scenario === "freeze" ? 1.8 : target.last_temp_c ?? 21.0,
          humidity_pct: scenario.startsWith("leak") ? 88.5 : target.last_humidity_pct ?? 58.0,
          battery_mv:
            scenario === "low_battery"
              ? target.battery_type === "14500"
                ? 3340
                : 2150
              : target.last_battery_mv ?? 2980,
          rssi_dbm: -56,
        };

        // Verify signature roundtrip identical to real ESP32-C3 node
        const serialized = JSON.stringify(payload);
        const sig = signHmacSha256(target.device_secret, serialized);
        if (!verifyHmacSha256(target.device_secret, serialized, sig)) {
          return sendJson(res, 500, { ok: false, error: "Self-signature verification failed" });
        }

        const result = await alerts.processTelemetry(target, payload, now);
        broadcast("overview", buildOverview());
        return sendJson(res, 200, {
          ok: true,
          scenario,
          device_id: target.id,
          signature_verified: true,
          triggered: result.triggered,
          overview: buildOverview(),
        });
      }

      // ---- Devices CRUD & Telemetry ----
      if (method === "GET" && pathname === "/api/v1/devices") {
        return sendJson(res, 200, { ok: true, devices: buildOverview().devices });
      }

      if (method === "POST" && pathname === "/api/v1/devices") {
        if (!checkAdminAuth(req, res)) return;
        const body = JSON.parse((await readBody(req)) || "{}") as Record<string, unknown>;
        const id = String(body.id || "").trim();
        const name = String(body.name || "").trim();
        const zone = String(body.zone || "custom").trim();
        const roomLabel = String(body.room_label || name).trim();
        if (!id || !/^[a-zA-Z0-9_-]{3,40}$/.test(id) || !name) {
          return sendJson(res, 400, { ok: false, error: "Valid device id ([a-zA-Z0-9_-]{3,40}) and name required" });
        }
        if (db.getDevice(id)) {
          return sendJson(res, 409, { ok: false, error: "Device ID already exists" });
        }
        const batType: BatteryType = body.battery_type === "14500" ? "14500" : "2xAAA";
        const created = db.createDevice({
          id,
          name,
          zone,
          room_label: roomLabel,
          x_pct: Math.min(95, Math.max(5, Number(body.x_pct ?? 50))),
          y_pct: Math.min(95, Math.max(5, Number(body.y_pct ?? 50))),
          battery_type: batType,
          freeze_threshold_c: Number(body.freeze_threshold_c ?? 3.0),
          offline_threshold_sec: Number(body.offline_threshold_sec ?? 93600),
          device_secret: typeof body.device_secret === "string" && body.device_secret.length >= 16 ? body.device_secret : undefined,
        });
        broadcast("overview", buildOverview());
        // Return device_secret once on creation so user can provision ESP32-C3 NVS/menuconfig
        return sendJson(res, 201, { ok: true, device: created });
      }

      const devTelemetryMatch = pathname.match(/^\/api\/v1\/devices\/([a-zA-Z0-9_-]+)\/telemetry$/);
      if (method === "GET" && devTelemetryMatch) {
        const device = db.getDevice(devTelemetryMatch[1]);
        if (!device) return sendJson(res, 404, { ok: false, error: "Device not found" });
        return sendJson(res, 200, { ok: true, telemetry: db.getDeviceTelemetry(device.id, 30) });
      }

      const devMuteMatch = pathname.match(/^\/api\/v1\/devices\/([a-zA-Z0-9_-]+)\/mute$/);
      if (method === "POST" && devMuteMatch) {
        if (!checkAdminAuth(req, res)) return;
        const body = JSON.parse((await readBody(req)) || "{}") as { duration_sec?: number };
        const dur = Math.min(86400, Math.max(60, Number(body.duration_sec ?? 900)));
        const now = Math.floor(Date.now() / 1000);
        const updated = db.updateDevice(devMuteMatch[1], { muted_until: now + dur });
        if (!updated) return sendJson(res, 404, { ok: false, error: "Device not found" });
        broadcast("overview", buildOverview());
        return sendJson(res, 200, { ok: true, muted_until: updated.muted_until });
      }

      const devMatch = pathname.match(/^\/api\/v1\/devices\/([a-zA-Z0-9_-]+)$/);
      if (method === "DELETE" && devMatch) {
        if (!checkAdminAuth(req, res)) return;
        const deleted = db.deleteDevice(devMatch[1]);
        if (!deleted) return sendJson(res, 404, { ok: false, error: "Device not found" });
        broadcast("overview", buildOverview());
        return sendJson(res, 200, { ok: true });
      }

      // ---- Alerts ----
      if (method === "GET" && pathname === "/api/v1/alerts") {
        return sendJson(res, 200, { ok: true, alerts: db.listAlerts(100) });
      }

      const ackMatch = pathname.match(/^\/api\/v1\/alerts\/(\d+)\/ack$/);
      if (method === "POST" && ackMatch) {
        if (!checkAdminAuth(req, res)) return;
        const updated = db.acknowledgeAlert(Number(ackMatch[1]), Math.floor(Date.now() / 1000));
        if (!updated) return sendJson(res, 404, { ok: false, error: "Alert not found" });
        broadcast("overview", buildOverview());
        return sendJson(res, 200, { ok: true, alert: updated });
      }

      const resMatch = pathname.match(/^\/api\/v1\/alerts\/(\d+)\/resolve$/);
      if (method === "POST" && resMatch) {
        if (!checkAdminAuth(req, res)) return;
        const updated = db.resolveAlert(Number(resMatch[1]), Math.floor(Date.now() / 1000));
        if (!updated) return sendJson(res, 404, { ok: false, error: "Alert not found" });
        broadcast("overview", buildOverview());
        return sendJson(res, 200, { ok: true, alert: updated });
      }

      // ---- Webhooks ----
      if (method === "GET" && pathname === "/api/v1/webhooks") {
        return sendJson(res, 200, {
          ok: true,
          webhooks: db.listWebhooks().map((w) => ({ ...w, enabled: w.enabled === 1 })),
          deliveries: db.listDeliveries(30),
        });
      }

      if (method === "POST" && pathname === "/api/v1/webhooks") {
        if (!checkAdminAuth(req, res)) return;
        const body = JSON.parse((await readBody(req)) || "{}") as Record<string, unknown>;
        const name = String(body.name || "").trim();
        const provider = String(body.provider || "custom") as WebhookProvider;
        const url = String(body.url || "").trim();
        const validProviders: WebhookProvider[] = ["feishu", "telegram", "discord", "email", "custom"];
        if (!name || !url || !validProviders.includes(provider)) {
          return sendJson(res, 400, { ok: false, error: "Valid name, provider, and url are required" });
        }
        try {
          validateWebhookUrl(url, config.allowPrivateWebhooks);
        } catch (err) {
          return sendJson(res, 400, { ok: false, error: err instanceof Error ? err.message : "Invalid URL" });
        }
        const configJson =
          typeof body.config === "object" && body.config !== null ? JSON.stringify(body.config) : "{}";
        const created = db.createWebhook({ name, provider, url, config_json: configJson, enabled: body.enabled !== false });
        broadcast("overview", buildOverview());
        return sendJson(res, 201, { ok: true, webhook: { ...created, enabled: created.enabled === 1 } });
      }

      const whTestMatch = pathname.match(/^\/api\/v1\/webhooks\/(\d+)\/test$/);
      if (method === "POST" && whTestMatch) {
        if (!checkAdminAuth(req, res)) return;
        const wh = db.getWebhook(Number(whTestMatch[1]));
        if (!wh) return sendJson(res, 404, { ok: false, error: "Webhook not found" });
        const delivery = await webhooks.dispatchToWebhook(wh, {
          title: "测试告警推送 / Test Notification",
          body: "AquaGuard Hub Webhook 通道连通性演练测试消息。",
          severity: "info",
          alertType: "TEST",
          deviceId: "aquaguard-hub",
          deviceName: "AquaGuard Control Center",
          roomLabel: "系统自检 · System Check",
          tempC: 21.5,
          humidityPct: 52.0,
          batteryPct: 100,
          timestampIso: new Date().toISOString(),
          alertId: null,
        });
        broadcast("overview", buildOverview());
        return sendJson(res, 200, { ok: true, delivery });
      }

      const whMatch = pathname.match(/^\/api\/v1\/webhooks\/(\d+)$/);
      if (method === "DELETE" && whMatch) {
        if (!checkAdminAuth(req, res)) return;
        const deleted = db.deleteWebhook(Number(whMatch[1]));
        if (!deleted) return sendJson(res, 404, { ok: false, error: "Webhook not found" });
        broadcast("overview", buildOverview());
        return sendJson(res, 200, { ok: true });
      }

      if (method === "GET" && pathname === "/api/v1/webhooks/deliveries") {
        return sendJson(res, 200, { ok: true, deliveries: db.listDeliveries(50) });
      }

      // ---- Static Frontend Assets ----
      if (method === "GET") {
        const cleanPath = pathname === "/" ? "/index.html" : pathname;
        const resolved = resolve(PUBLIC_DIR, `.${cleanPath}`);
        if (!resolved.startsWith(PUBLIC_DIR)) {
          return sendJson(res, 403, { ok: false, error: "Forbidden" });
        }
        try {
          const content = readFileSync(resolved);
          const mime = MIME_TYPES[extname(resolved)] || "application/octet-stream";
          res.writeHead(200, {
            "Content-Type": mime,
            "X-Content-Type-Options": "nosniff",
          });
          res.end(content);
          return;
        } catch {
          if (!pathname.startsWith("/api/")) {
            const indexHtml = readFileSync(join(PUBLIC_DIR, "index.html"));
            res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
            res.end(indexHtml);
            return;
          }
        }
      }

      return sendJson(res, 404, { ok: false, error: "Not Found" });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Internal Server Error";
      return sendJson(res, 500, { ok: false, error: msg });
    }
  });

  let watchdogTimer: NodeJS.Timeout | null = null;

  return {
    server,
    db,
    alerts,
    webhooks,
    start(): Promise<{ port: number; host: string; url: string }> {
      return new Promise((resolveStart, rejectStart) => {
        server.once("error", rejectStart);
        server.listen(config.port, config.host, () => {
          const addr = server.address();
          const boundPort = typeof addr === "object" && addr ? addr.port : config.port;
          if (config.offlineCheckMs > 0) {
            watchdogTimer = setInterval(() => {
              void alerts.scanOfflineDevices();
            }, config.offlineCheckMs);
            watchdogTimer.unref();
          }
          resolveStart({
            port: boundPort,
            host: config.host,
            url: `http://${config.host}:${boundPort}`,
          });
        });
      });
    },
    stop(): Promise<void> {
      if (watchdogTimer) {
        clearInterval(watchdogTimer);
        watchdogTimer = null;
      }
      for (const client of sseClients) {
        try {
          client.end();
        } catch {
          // ignore
        }
      }
      sseClients.clear();
      return new Promise((resolveStop) => {
        server.close(() => {
          db.close();
          resolveStop();
        });
      });
    },
  };
}
