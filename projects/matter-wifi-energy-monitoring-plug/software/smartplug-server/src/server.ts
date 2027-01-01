import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { validateCronExpression } from "./cron.js";
import { SmartPlugDB } from "./db.js";
import { buildHaDiscoveryPayloads } from "./ha_discovery.js";
import { StripEngine } from "./simulator.js";
import type { AlertMetric, AlertOperator, ScheduleAction } from "./types.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = path.resolve(__dirname, "..", "public");

const MIME_TYPES: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
};

export interface AppServerOptions {
  port?: number;
  host?: string;
  dbPath?: string;
  simIntervalMs?: number;
}

export function createAppServer(opts: AppServerOptions = {}) {
  const dbPath = opts.dbPath ?? process.env.SMARTPLUG_DB_PATH ?? path.resolve(process.cwd(), "data/smartplug.db");
  const db = new SmartPlugDB(dbPath);
  const engine = new StripEngine(db);

  const server = http.createServer(async (req, res) => {
    try {
      const method = req.method ?? "GET";
      const parsedUrl = new URL(req.url ?? "/", "http://127.0.0.1");
      const pathname = parsedUrl.pathname;

      if (pathname === "/health" && method === "GET") {
        const channels = db.getChannels();
        return sendJson(res, 200, {
          ok: true,
          service: "smartplug-meter-server",
          version: "2.0.0",
          channels: channels.length,
        });
      }

      // Server-Sent Events stream for real-time 1 Hz dashboard updates
      if (pathname === "/api/events" && method === "GET") {
        res.writeHead(200, {
          "Content-Type": "text/event-stream",
          "Cache-Control": "no-cache",
          Connection: "keep-alive",
        });
        const unsub = engine.subscribe((snap) => {
          if (!res.writableEnded) {
            res.write(`data: ${JSON.stringify(snap)}\n\n`);
          }
        });
        req.on("close", () => unsub());
        return;
      }

      if (pathname === "/api/overview" && method === "GET") {
        const channels = db.getChannels();
        const totalPower = Number(channels.reduce((s, c) => s + c.power_w, 0).toFixed(2));
        const dayReport = db.getReport("day");
        const monthReport = db.getReport("month");
        const tariff = db.getTariff();
        const unackedAlerts = db.getAlertEvents(50).filter((e) => !e.acknowledged).length;

        return sendJson(res, 200, {
          channels,
          total_power_w: totalPower,
          board_temp_c: engine.getBoardTempC(),
          today_kwh: dayReport.total_kwh,
          today_cost: dayReport.total_cost,
          month_kwh: monthReport.total_kwh,
          month_cost: monthReport.total_cost,
          currency: tariff.currency,
          tariff,
          unacked_alerts: unackedAlerts,
          simulator_enabled: db.getSetting("simulator_enabled", "true") === "true",
          live_history: engine.getLiveHistory(),
        });
      }

      if (pathname === "/api/simulator" && method === "POST") {
        const body = await readJsonBody(req);
        const enabled = Boolean(body.enabled);
        db.setSetting("simulator_enabled", enabled ? "true" : "false");
        return sendJson(res, 200, { simulator_enabled: enabled });
      }

      // Channel Toggle
      const toggleMatch = pathname.match(/^\/api\/channels\/(\d+)\/toggle$/);
      if (toggleMatch && method === "POST") {
        const id = Number(toggleMatch[1]);
        const body = await readJsonBody(req);
        const cur = db.getChannel(id);
        if (!cur) return sendJson(res, 404, { error: "Channel not found" });
        const nextOn = typeof body.is_on === "boolean" ? body.is_on : !cur.is_on;
        const updated = db.setChannelToggle(id, nextOn, Boolean(body.clear_fault));
        return sendJson(res, 200, { channel: updated });
      }

      // Channel Hardware Telemetry Ingestion (from real ESP32-C3 or tests)
      const teleMatch = pathname.match(/^\/api\/channels\/(\d+)\/telemetry$/);
      if (teleMatch && method === "POST") {
        const id = Number(teleMatch[1]);
        const ch = db.getChannel(id);
        if (!ch) return sendJson(res, 404, { error: "Channel not found" });
        const body = await readJsonBody(req);
        const v = Number(body.voltage_v ?? ch.voltage_v);
        const i = Number(body.current_a ?? ch.current_a);
        const p = Number(body.power_w ?? v * i);
        const deltaWh = Number(body.energy_delta_wh ?? 0);
        const newEvents = [] as ReturnType<SmartPlugDB["getAlertEvents"]>;
        db.updateChannelTelemetry(id, v, i, p, deltaWh, ch.standby_elapsed_sec, ch.is_on, ch.fault_state);
        engine.evaluateAlertRules(db.getChannels(), Date.now(), newEvents);
        return sendJson(res, 200, { channel: db.getChannel(id), triggered_events: newEvents });
      }

      // Channel Configuration PATCH
      const chMatch = pathname.match(/^\/api\/channels\/(\d+)$/);
      if (chMatch && method === "PATCH") {
        const id = Number(chMatch[1]);
        const body = await readJsonBody(req);
        const updated = db.updateChannelConfig(id, {
          device_label: typeof body.device_label === "string" ? body.device_label.trim() : undefined,
          max_current_a: typeof body.max_current_a === "number" ? body.max_current_a : undefined,
          standby_enabled: typeof body.standby_enabled === "boolean" ? body.standby_enabled : undefined,
          standby_threshold_w: typeof body.standby_threshold_w === "number" ? body.standby_threshold_w : undefined,
          standby_duration_sec: typeof body.standby_duration_sec === "number" ? body.standby_duration_sec : undefined,
        });
        if (!updated) return sendJson(res, 404, { error: "Channel not found" });
        return sendJson(res, 200, { channel: updated });
      }

      // Energy Reports (day | week | month)
      if (pathname === "/api/reports" && method === "GET") {
        const r = parsedUrl.searchParams.get("range");
        const range = r === "week" || r === "month" ? r : "day";
        return sendJson(res, 200, db.getReport(range));
      }

      // Tariff Config
      if (pathname === "/api/tariff" && method === "GET") {
        return sendJson(res, 200, db.getTariff());
      }
      if (pathname === "/api/tariff" && method === "PUT") {
        const body = await readJsonBody(req);
        const updated = db.updateTariff({
          currency: typeof body.currency === "string" ? body.currency : undefined,
          mode: body.mode === "flat" || body.mode === "tou" ? body.mode : undefined,
          flat_rate: typeof body.flat_rate === "number" ? body.flat_rate : undefined,
          peak_rate: typeof body.peak_rate === "number" ? body.peak_rate : undefined,
          shoulder_rate: typeof body.shoulder_rate === "number" ? body.shoulder_rate : undefined,
          valley_rate: typeof body.valley_rate === "number" ? body.valley_rate : undefined,
          peak_hours: Array.isArray(body.peak_hours) ? body.peak_hours.map(Number) : undefined,
          valley_hours: Array.isArray(body.valley_hours) ? body.valley_hours.map(Number) : undefined,
        });
        return sendJson(res, 200, updated);
      }

      // Schedules CRUD
      if (pathname === "/api/schedules" && method === "GET") {
        return sendJson(res, 200, { schedules: db.getSchedules() });
      }
      if (pathname === "/api/schedules" && method === "POST") {
        const body = await readJsonBody(req);
        const channelId = Number(body.channel_id);
        const name = String(body.name ?? "").trim();
        const cronExpr = String(body.cron_expr ?? "").trim();
        const action = String(body.action ?? "OFF").toUpperCase() as ScheduleAction;
        if (channelId < 1 || channelId > 4 || !name) {
          return sendJson(res, 400, { error: "Valid channel_id (1-4) and name are required" });
        }
        const check = validateCronExpression(cronExpr);
        if (!check.valid) return sendJson(res, 400, { error: check.error });
        if (!["ON", "OFF", "TOGGLE"].includes(action)) {
          return sendJson(res, 400, { error: "action must be ON, OFF, or TOGGLE" });
        }
        const created = db.createSchedule({ channel_id: channelId, name, cron_expr: cronExpr, action });
        return sendJson(res, 201, { schedule: created });
      }

      const schedRunMatch = pathname.match(/^\/api\/schedules\/(\d+)\/run$/);
      if (schedRunMatch && method === "POST") {
        const ok = engine.executeSchedule(Number(schedRunMatch[1]));
        if (!ok) return sendJson(res, 404, { error: "Schedule not found" });
        return sendJson(res, 200, { ok: true, channels: db.getChannels() });
      }

      const schedIdMatch = pathname.match(/^\/api\/schedules\/(\d+)$/);
      if (schedIdMatch && method === "PATCH") {
        const id = Number(schedIdMatch[1]);
        const body = await readJsonBody(req);
        if (typeof body.cron_expr === "string") {
          const check = validateCronExpression(body.cron_expr);
          if (!check.valid) return sendJson(res, 400, { error: check.error });
        }
        const updated = db.updateSchedule(id, {
          enabled: typeof body.enabled === "boolean" ? body.enabled : undefined,
          cron_expr: typeof body.cron_expr === "string" ? body.cron_expr : undefined,
          name: typeof body.name === "string" ? body.name : undefined,
          action: typeof body.action === "string" ? (body.action.toUpperCase() as ScheduleAction) : undefined,
        });
        if (!updated) return sendJson(res, 404, { error: "Schedule not found" });
        return sendJson(res, 200, { schedule: updated });
      }
      if (schedIdMatch && method === "DELETE") {
        const deleted = db.deleteSchedule(Number(schedIdMatch[1]));
        return sendJson(res, deleted ? 200 : 404, { deleted });
      }

      // Alert Rules CRUD & Events
      if (pathname === "/api/alerts/rules" && method === "GET") {
        return sendJson(res, 200, { rules: db.getAlertRules() });
      }
      if (pathname === "/api/alerts/rules" && method === "POST") {
        const body = await readJsonBody(req);
        const channelId = Number(body.channel_id ?? 0);
        const name = String(body.name ?? "").trim();
        const metric = String(body.metric ?? "power_w") as AlertMetric;
        const operator = String(body.operator ?? "gt") as AlertOperator;
        const threshold = Number(body.threshold_value);
        if (!name || Number.isNaN(threshold) || channelId < 0 || channelId > 4) {
          return sendJson(res, 400, { error: "Invalid alert rule payload" });
        }
        const created = db.createAlertRule({
          channel_id: channelId,
          name,
          metric,
          operator,
          threshold_value: threshold,
          auto_cutoff: Boolean(body.auto_cutoff),
        });
        return sendJson(res, 201, { rule: created });
      }

      const ruleIdMatch = pathname.match(/^\/api\/alerts\/rules\/(\d+)$/);
      if (ruleIdMatch && method === "PATCH") {
        const body = await readJsonBody(req);
        const updated = db.updateAlertRule(Number(ruleIdMatch[1]), {
          enabled: typeof body.enabled === "boolean" ? body.enabled : undefined,
          threshold_value: typeof body.threshold_value === "number" ? body.threshold_value : undefined,
          auto_cutoff: typeof body.auto_cutoff === "boolean" ? body.auto_cutoff : undefined,
        });
        if (!updated) return sendJson(res, 404, { error: "Alert rule not found" });
        return sendJson(res, 200, { rule: updated });
      }
      if (ruleIdMatch && method === "DELETE") {
        const deleted = db.deleteAlertRule(Number(ruleIdMatch[1]));
        return sendJson(res, deleted ? 200 : 404, { deleted });
      }

      if (pathname === "/api/alerts/events" && method === "GET") {
        return sendJson(res, 200, { events: db.getAlertEvents(40) });
      }
      const ackMatch = pathname.match(/^\/api\/alerts\/events\/(\d+)\/ack$/);
      if (ackMatch && method === "POST") {
        const ok = db.acknowledgeAlertEvent(Number(ackMatch[1]));
        return sendJson(res, ok ? 200 : 404, { acknowledged: ok });
      }

      // Home Assistant MQTT Auto-Discovery preview
      if (pathname === "/api/integrations/ha-discovery" && method === "GET") {
        const deviceId = db.getSetting("device_id", "smartplug-04");
        const baseTopic = db.getSetting("mqtt_base_topic", "smartplug");
        const haPrefix = db.getSetting("ha_discovery_prefix", "homeassistant");
        const broker = db.getSetting("mqtt_broker", "mqtt://127.0.0.1:1883");
        return sendJson(res, 200, {
          device_id: deviceId,
          mqtt_broker: broker,
          base_topic: baseTopic,
          ha_prefix: haPrefix,
          entities: buildHaDiscoveryPayloads(deviceId, baseTopic, haPrefix, db.getChannels()),
        });
      }

      // Static frontend files
      return serveStatic(pathname, res);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      sendJson(res, 400, { error: msg });
    }
  });

  if (opts.simIntervalMs !== 0) {
    engine.start(opts.simIntervalMs ?? 1000);
  }

  return {
    server,
    db,
    engine,
    close: () =>
      new Promise<void>((resolve) => {
        engine.stop();
        server.close(() => {
          db.close();
          resolve();
        });
      }),
  };
}

function sendJson(res: http.ServerResponse, status: number, payload: unknown): void {
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
  });
  res.end(JSON.stringify(payload));
}

function readJsonBody(req: http.IncomingMessage): Promise<Record<string, unknown>> {
  return new Promise((resolve, reject) => {
    const chunks: Uint8Array[] = [];
    let size = 0;
    req.on("data", (chunk) => {
      size += chunk.length;
      if (size > 256 * 1024) {
        reject(new Error("Request body too large"));
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => {
      if (chunks.length === 0) {
        resolve({});
        return;
      }
      try {
        const text = Buffer.concat(chunks).toString("utf8");
        resolve(text.trim() ? (JSON.parse(text) as Record<string, unknown>) : {});
      } catch {
        reject(new Error("Invalid JSON body"));
      }
    });
  });
}

function serveStatic(pathname: string, res: http.ServerResponse): void {
  const cleanRel = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
  const fullPath = path.resolve(PUBLIC_DIR, cleanRel);
  if (!fullPath.startsWith(PUBLIC_DIR) || !fs.existsSync(fullPath)) {
    const indexFallback = path.join(PUBLIC_DIR, "index.html");
    if (fs.existsSync(indexFallback)) {
      res.writeHead(200, { "Content-Type": MIME_TYPES[".html"] });
      res.end(fs.readFileSync(indexFallback));
      return;
    }
    res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
    res.end("Not found");
    return;
  }
  const ext = path.extname(fullPath);
  res.writeHead(200, { "Content-Type": MIME_TYPES[ext] ?? "application/octet-stream" });
  res.end(fs.readFileSync(fullPath));
}

// Direct CLI entrypoint
const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const port = Number(process.env.PORT ?? 3089);
  const host = process.env.HOST ?? "127.0.0.1";
  const app = createAppServer({ port, host });
  app.server.listen(port, host, () => {
    console.log(`SmartPlug Meter Server v2.0 listening on http://${host}:${port}`);
  });
  const shutdown = () => {
    app.close().then(() => process.exit(0));
  };
  process.on("SIGINT", shutdown);
  process.on("SIGTERM", shutdown);
}
