import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { encodeMorseString } from "../shared/morse.js";
import { MorseDotSimulator } from "../shared/simulator.js";
import type { DeviceMode, Priority } from "../shared/types.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = path.resolve(__dirname, "../public");

const MIME: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
};

const MAX_BODY_BYTES = 16 * 1024;

function sendJson(res: http.ServerResponse, status: number, payload: unknown): void {
  const body = JSON.stringify(payload);
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type, X-MorseDot-Token, X-GitHub-Event",
    "Access-Control-Allow-Methods": "GET, POST, DELETE, OPTIONS",
  });
  res.end(body);
}

async function readJsonBody(req: http.IncomingMessage): Promise<Record<string, unknown>> {
  const chunks: Buffer[] = [];
  let total = 0;
  for await (const chunk of req) {
    const buf = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
    total += buf.length;
    if (total > MAX_BODY_BYTES) {
      throw new Error("Payload too large");
    }
    chunks.push(buf);
  }
  const raw = Buffer.concat(chunks).toString("utf8").trim();
  if (!raw) return {};
  const parsed = JSON.parse(raw) as unknown;
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    throw new Error("JSON body must be an object");
  }
  return parsed as Record<string, unknown>;
}

export interface ServerBundle {
  server: http.Server;
  sim: MorseDotSimulator;
  close: () => Promise<void>;
}

export function createMorseDotServer(opts: { tickIntervalMs?: number } = {}): ServerBundle {
  const sim = new MorseDotSimulator();
  const tickMs = opts.tickIntervalMs ?? 40;
  const sseClients = new Set<http.ServerResponse>();

  const timer = setInterval(() => {
    sim.tick(tickMs);
  }, tickMs);
  timer.unref();

  sim.subscribe((status) => {
    if (sseClients.size === 0) return;
    const frame = `data: ${JSON.stringify(status)}\n\n`;
    for (const res of sseClients) {
      try {
        res.write(frame);
      } catch {
        sseClients.delete(res);
      }
    }
  });

  const server = http.createServer(async (req, res) => {
    const method = req.method ?? "GET";
    const parsedUrl = new URL(req.url ?? "/", "http://127.0.0.1");
    const pathname = parsedUrl.pathname;

    if (method === "OPTIONS") {
      res.writeHead(204, {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "Content-Type, X-MorseDot-Token, X-GitHub-Event",
        "Access-Control-Allow-Methods": "GET, POST, DELETE, OPTIONS",
      });
      res.end();
      return;
    }

    try {
      if (method === "GET" && pathname === "/health") {
        sendJson(res, 200, { ok: true, service: "morsedot-web", version: "2.0.0" });
        return;
      }

      if (method === "GET" && pathname === "/api/status") {
        sendJson(res, 200, sim.getStatus());
        return;
      }

      if (method === "GET" && pathname === "/api/events") {
        res.writeHead(200, {
          "Content-Type": "text/event-stream",
          "Cache-Control": "no-cache",
          Connection: "keep-alive",
          "Access-Control-Allow-Origin": "*",
        });
        res.write(`data: ${JSON.stringify(sim.getStatus())}\n\n`);
        sseClients.add(res);
        req.on("close", () => sseClients.delete(res));
        return;
      }

      if (method === "GET" && pathname === "/api/rules") {
        sendJson(res, 200, { ok: true, rules: sim.getRules() });
        return;
      }

      if (method === "POST" && pathname === "/api/rules") {
        const body = await readJsonBody(req);
        const matchSource = body.matchSource === "github" || body.matchSource === "generic" ? body.matchSource : "*";
        const matchEvent = typeof body.matchEvent === "string" ? body.matchEvent : "";
        const morseText = typeof body.morseText === "string" ? body.morseText : "";
        if (!matchEvent.trim() || !morseText.trim()) {
          sendJson(res, 400, { ok: false, error: "matchEvent and morseText are required" });
          return;
        }
        const priority = (["low", "normal", "high", "critical"].includes(String(body.priority))
          ? body.priority
          : "normal") as Priority;
        const saved = sim.upsertRule({
          id: typeof body.id === "string" ? body.id : undefined,
          name: typeof body.name === "string" ? body.name : matchEvent,
          matchSource,
          matchEvent,
          morseText,
          patternMask: typeof body.patternMask === "number" ? body.patternMask : 0,
          priority,
          sound: body.sound !== false,
          enabled: body.enabled !== false,
        });
        sendJson(res, 201, { ok: true, rule: saved, rules: sim.getRules() });
        return;
      }

      if (method === "DELETE" && pathname.startsWith("/api/rules/")) {
        const id = decodeURIComponent(pathname.slice("/api/rules/".length));
        const removed = sim.deleteRule(id);
        sendJson(res, removed ? 200 : 404, { ok: removed, rules: sim.getRules() });
        return;
      }

      if (method === "POST" && pathname === "/api/morse") {
        const body = await readJsonBody(req);
        const text = typeof body.text === "string" ? body.text.trim() : "";
        if (!text) {
          sendJson(res, 400, { ok: false, error: "text is required" });
          return;
        }
        const priority = (["low", "normal", "high", "critical"].includes(String(body.priority))
          ? body.priority
          : "normal") as Priority;
        const event = sim.enqueueMorse(text, {
          source: "console",
          eventType: "manual_morse",
          priority,
          sound: body.sound !== false,
        });
        sendJson(res, 200, { ok: true, morse: encodeMorseString(text), event, status: sim.getStatus() });
        return;
      }

      if (method === "POST" && pathname === "/api/dots") {
        const body = await readJsonBody(req);
        if (Array.isArray(body.dots) && body.dots.length === 7) {
          sim.setManualDots(body.dots.map((v) => Boolean(v)));
          sendJson(res, 200, { ok: true, status: sim.getStatus() });
          return;
        }
        if (typeof body.mask === "number") {
          const arr = Array.from({ length: 7 }, (_, i) => Boolean((body.mask as number) & (1 << i)));
          sim.setManualDots(arr);
          sendJson(res, 200, { ok: true, status: sim.getStatus() });
          return;
        }
        sendJson(res, 400, { ok: false, error: "Provide 7-element 'dots' array or numeric 'mask'" });
        return;
      }

      if (method === "POST" && pathname === "/api/progress") {
        const body = await readJsonBody(req);
        const pom = body.pomodoro as Record<string, unknown> | undefined;
        if (pom && pom.action === "start") {
          const workSec = typeof pom.workSec === "number" ? pom.workSec : 25 * 60;
          const breakSec = typeof pom.breakSec === "number" ? pom.breakSec : 5 * 60;
          sim.startPomodoro(workSec, breakSec);
          sendJson(res, 200, { ok: true, status: sim.getStatus() });
          return;
        }
        if (pom && pom.action === "stop") {
          sim.stopPomodoro();
          sendJson(res, 200, { ok: true, status: sim.getStatus() });
          return;
        }
        if (typeof body.percent !== "number") {
          sendJson(res, 400, { ok: false, error: "numeric 'percent' or 'pomodoro' action required" });
          return;
        }
        sim.setProgress(body.percent, typeof body.label === "string" ? body.label : undefined);
        sendJson(res, 200, { ok: true, status: sim.getStatus() });
        return;
      }

      if (method === "POST" && pathname === "/api/mode") {
        const body = await readJsonBody(req);
        const mode = String(body.mode) as DeviceMode;
        if (!["morse_clock", "progress_bar", "webhook", "night_dnd"].includes(mode)) {
          sendJson(res, 400, { ok: false, error: "mode must be morse_clock | progress_bar | webhook | night_dnd" });
          return;
        }
        sim.setMode(mode);
        sendJson(res, 200, { ok: true, mode, status: sim.getStatus() });
        return;
      }

      if (method === "POST" && pathname === "/api/config") {
        const body = await readJsonBody(req);
        const updated = sim.updateConfig(body as Partial<ReturnType<MorseDotSimulator["getStatus"]>["config"]>);
        sendJson(res, 200, { ok: true, config: updated, status: sim.getStatus() });
        return;
      }

      if (method === "POST" && pathname === "/api/test") {
        const event = sim.triggerTestUp();
        sendJson(res, 200, { ok: true, text: "UP", morse: "..- .--.", event, status: sim.getStatus() });
        return;
      }

      if (method === "POST" && pathname === "/api/webhook/github") {
        const body = await readJsonBody(req);
        const out = sim.handleGithubWebhook(body);
        if (!out.ok) {
          sendJson(res, 400, out);
          return;
        }
        sendJson(res, 202, { ok: true, event: out.event, status: sim.getStatus() });
        return;
      }

      if (method === "POST" && pathname === "/api/webhook/generic") {
        const body = await readJsonBody(req);
        const out = sim.handleGenericWebhook(body);
        if (!out.ok) {
          sendJson(res, 400, out);
          return;
        }
        sendJson(res, 202, { ok: true, event: out.event, status: sim.getStatus() });
        return;
      }

      // Static frontend serving (with path traversal guard)
      if (method === "GET") {
        const rel = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
        const target = path.resolve(PUBLIC_DIR, rel);
        if (!target.startsWith(PUBLIC_DIR + path.sep) && target !== PUBLIC_DIR) {
          sendJson(res, 403, { ok: false, error: "Forbidden" });
          return;
        }
        if (fs.existsSync(target) && fs.statSync(target).isFile()) {
          const ext = path.extname(target);
          res.writeHead(200, { "Content-Type": MIME[ext] ?? "application/octet-stream" });
          fs.createReadStream(target).pipe(res);
          return;
        }
      }

      sendJson(res, 404, { ok: false, error: "Not found" });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Bad request";
      sendJson(res, 400, { ok: false, error: msg });
    }
  });

  return {
    server,
    sim,
    close: async () => {
      clearInterval(timer);
      for (const c of sseClients) c.end();
      sseClients.clear();
      await new Promise<void>((resolve) => server.close(() => resolve()));
    },
  };
}
