import crypto from "node:crypto";
import fs from "node:fs";
import http, { type IncomingMessage, type ServerResponse } from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  isLanAddress,
  parseCookie,
  signSessionToken,
  verifyPinWithGuard,
  verifySessionToken,
  type AuthGuardState,
} from "./auth.js";
import { NurseryStore, type IrMode, type LullabyTrack } from "./db.js";
import { renderSimulatedNurseryFrame } from "./mjpeg.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = path.resolve(__dirname, "..", "public");

export interface ServerConfig {
  host: string;
  port: number;
  dbPath: string;
  lanOnly: boolean;
  pin?: string;
}

const MIME_TYPES: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".svg": "image/svg+xml",
  ".json": "application/json; charset=utf-8",
  ".png": "image/png",
};

const VALID_TRACKS = new Set<LullabyTrack>(["off", "pink_noise", "gentle_rain", "lullaby_twinkle", "heartbeat"]);
const VALID_IR_MODES = new Set<IrMode>(["auto", "on", "off"]);

function setSecurityHeaders(res: ServerResponse): void {
  res.setHeader(
    "Content-Security-Policy",
    "default-src 'self'; connect-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'none'"
  );
  res.setHeader("X-Content-Type-Options", "nosniff");
  res.setHeader("X-Frame-Options", "DENY");
  res.setHeader("Referrer-Policy", "no-referrer");
}

function sendJson(res: ServerResponse, status: number, body: unknown): void {
  const payload = JSON.stringify(body);
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
  });
  res.end(payload);
}

async function readJsonBody(req: IncomingMessage): Promise<Record<string, unknown>> {
  return new Promise((resolve, reject) => {
    const chunks: Uint8Array[] = [];
    let total = 0;
    req.on("data", (chunk: unknown) => {
      const buf = chunk instanceof Uint8Array ? chunk : Buffer.from(String(chunk));
      total += buf.length;
      if (total > 64 * 1024) {
        reject(new Error("Payload too large"));
        return;
      }
      chunks.push(buf);
    });
    req.on("end", () => {
      if (chunks.length === 0) {
        resolve({});
        return;
      }
      try {
        const parsed = JSON.parse(Buffer.concat(chunks).toString("utf8"));
        resolve(typeof parsed === "object" && parsed !== null ? parsed : {});
      } catch {
        reject(new Error("Invalid JSON"));
      }
    });
    req.on("error", (err: unknown) => reject(err));
  });
}

export function createNurseryServer(config: ServerConfig): {
  server: http.Server;
  store: NurseryStore;
  closeAll: () => void;
} {
  const store = new NurseryStore(config.dbPath);
  const sessionSecret = crypto.randomBytes(32);
  let activePin = (config.pin ?? "").trim();
  const authGuard: AuthGuardState = { failedAttempts: 0, lockedUntilMs: 0 };
  let frameTick = 0;
  let audioSimBoost = { low: 0.14, cryFund: 0.08, cryHarm: 0.06, barkCrest: 0.11 };
  const activeStreamTimers = new Set<ReturnType<typeof setInterval>>();

  // Subtle background simulation drift (only in demo mode)
  const driftTimer = setInterval(() => {
    frameTick++;
    const st = store.getState();
    if (st.mode !== "demo") return;
    if (st.activeAlertKind === "cry") {
      audioSimBoost = { low: 0.22, cryFund: 0.86, cryHarm: 0.78, barkCrest: 0.34 };
    } else if (st.activeAlertKind === "bark") {
      audioSimBoost = { low: 0.31, cryFund: 0.52, cryHarm: 0.44, barkCrest: 0.92 };
    } else {
      const wave = 0.04 * Math.sin(frameTick * 0.5);
      audioSimBoost = {
        low: Number((0.15 + wave).toFixed(2)),
        cryFund: Number((0.08 + Math.abs(wave)).toFixed(2)),
        cryHarm: Number((0.05 + Math.abs(wave * 0.6)).toFixed(2)),
        barkCrest: Number((0.10 + Math.abs(wave * 0.8)).toFixed(2)),
      };
    }
  }, 500);

  const isAuthenticated = (req: IncomingMessage): boolean => {
    if (!activePin) return true;
    const cookieHeader = Array.isArray(req.headers.cookie) ? req.headers.cookie.join(";") : req.headers.cookie;
    const tok = parseCookie(cookieHeader, "ng_session");
    return verifySessionToken(sessionSecret, tok);
  };

  const server = http.createServer(async (req, res) => {
    setSecurityHeaders(res);

    // Enforce RFC1918 LAN / loopback isolation
    if (config.lanOnly && !isLanAddress(req.socket.remoteAddress)) {
      sendJson(res, 403, { ok: false, error: "LAN-only access enforced (zero-cloud isolation)" });
      return;
    }

    const url = new URL(req.url || "/", `http://${req.headers.host || "127.0.0.1"}`);
    const pathname = url.pathname;
    const method = (req.method || "GET").toUpperCase();

    if (method === "GET" && pathname === "/health") {
      sendJson(res, 200, {
        ok: true,
        service: "nurseryguard-web",
        lanOnly: config.lanOnly,
        zeroCloud: true,
        pinEnabled: Boolean(activePin),
      });
      return;
    }

    // Auth endpoints
    if (method === "POST" && pathname === "/api/auth/login") {
      try {
        const body = await readJsonBody(req);
        const pin = String(body.pin ?? "").trim();
        if (!activePin) {
          sendJson(res, 200, { ok: true, pinEnabled: false });
          return;
        }
        const check = verifyPinWithGuard(authGuard, activePin, pin);
        if (!check.ok) {
          sendJson(res, check.locked ? 429 : 401, {
            ok: false,
            locked: check.locked,
            retryAfterSec: check.retryAfterSec,
            error: check.locked ? "Too many attempts; temporarily locked" : "Invalid LAN PIN",
          });
          return;
        }
        const exp = Math.floor(Date.now() / 1000) + 12 * 3600;
        const token = signSessionToken(sessionSecret, exp);
        res.setHeader("Set-Cookie", `ng_session=${token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=43200`);
        sendJson(res, 200, { ok: true, pinEnabled: true });
      } catch (err) {
        sendJson(res, 400, { ok: false, error: String(err) });
      }
      return;
    }

    if (method === "POST" && pathname === "/api/auth/logout") {
      res.setHeader("Set-Cookie", "ng_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0");
      sendJson(res, 200, { ok: true });
      return;
    }

    // Protected API routes (when PIN lock is active)
    if (pathname.startsWith("/api/") && !isAuthenticated(req)) {
      sendJson(res, 401, { ok: false, authRequired: true, error: "LAN PIN authentication required" });
      return;
    }

    // Live MJPEG stream (real multipart/x-mixed-replace JPEG frames)
    if (method === "GET" && pathname === "/api/stream.mjpeg") {
      res.writeHead(200, {
        "Content-Type": "multipart/x-mixed-replace; boundary=nurseryframe",
        "Cache-Control": "no-store, no-cache, must-revalidate, pre-check=0, post-check=0, max-age=0",
        Pragma: "no-cache",
        Connection: "close",
      });

      const writeFrame = (): void => {
        if (res.writableEnded) return;
        const jpeg = renderSimulatedNurseryFrame(store.getState(), ++frameTick);
        res.write(
          `--nurseryframe\r\nContent-Type: image/jpeg\r\nContent-Length: ${jpeg.length}\r\n\r\n`
        );
        res.write(jpeg);
        res.write("\r\n");
      };

      writeFrame();
      const timer = setInterval(writeFrame, 280);
      activeStreamTimers.add(timer);
      const cleanup = (): void => {
        clearInterval(timer);
        activeStreamTimers.delete(timer);
      };
      req.on("close", cleanup);
      res.on("close", cleanup);
      return;
    }

    // Single JPEG snapshot endpoint (great for quick checks & low-bandwidth thumbnails)
    if (method === "GET" && pathname === "/api/snapshot.jpg") {
      const jpeg = renderSimulatedNurseryFrame(store.getState(), ++frameTick);
      res.writeHead(200, {
        "Content-Type": "image/jpeg",
        "Content-Length": jpeg.length,
        "Cache-Control": "no-store",
      });
      res.end(jpeg);
      return;
    }

    if (method === "GET" && pathname === "/api/status") {
      const state = store.getState();
      const unacked = store.getEvents(null, 100).filter((e) => !e.acknowledged).length;
      const comfortAlerts: string[] = [];
      if (state.tempC < 18) comfortAlerts.push("temp_low");
      if (state.tempC > 26) comfortAlerts.push("temp_high");
      if (state.humidityRh < 35) comfortAlerts.push("humidity_low");
      if (state.humidityRh > 65) comfortAlerts.push("humidity_high");

      sendJson(res, 200, {
        ok: true,
        state,
        pinEnabled: Boolean(activePin),
        unacknowledgedCount: unacked,
        comfortAlerts,
        audioBands: audioSimBoost,
        privacy: {
          lanOnly: config.lanOnly,
          zeroCloud: true,
          outboundRequests: 0,
          videoBlanked: state.shutterClosed,
          audioIndependent: true,
        },
      });
      return;
    }

    if (method === "GET" && pathname === "/api/telemetry") {
      const rawRange = url.searchParams.get("range");
      const range: "1h" | "6h" | "24h" =
        rawRange === "1h" || rawRange === "6h" || rawRange === "24h" ? rawRange : "6h";
      sendJson(res, 200, {
        ok: true,
        range,
        samples: store.getTelemetry(range),
      });
      return;
    }

    if (method === "GET" && pathname === "/api/events") {
      const kind = url.searchParams.get("kind");
      const limit = Number(url.searchParams.get("limit") || "40");
      sendJson(res, 200, {
        ok: true,
        events: store.getEvents(kind, Number.isFinite(limit) ? limit : 40),
      });
      return;
    }

    const ackMatch = pathname.match(/^\/api\/events\/(\d+)\/ack$/);
    if (method === "POST" && ackMatch) {
      const id = Number(ackMatch[1]);
      const updated = store.acknowledgeEvent(id);
      const remainingCry = store.getEvents(null, 20).some(
        (e) => !e.acknowledged && (e.kind === "cry" || e.kind === "bark")
      );
      if (!remainingCry) {
        const cur = store.getState();
        if (cur.activeAlertKind === "cry" || cur.activeAlertKind === "bark") {
          store.updateState({ activeAlertKind: "none", noiseDbfs: -54.0 });
        }
      }
      sendJson(res, updated ? 200 : 404, { ok: updated, id });
      return;
    }

    if (method === "POST" && pathname === "/api/control") {
      try {
        const body = await readJsonBody(req);
        const cur = store.getState();
        const patch: Partial<typeof cur> = {};

        if (typeof body.nightLightOn === "boolean") {
          patch.nightLightOn = body.nightLightOn;
          store.addEvent(
            "control",
            "good",
            body.nightLightOn ? "Warm Night-Light Turned On" : "Warm Night-Light Turned Off",
            `2700K halo diffuser ${body.nightLightOn ? "enabled" : "disabled"} from LAN console.`
          );
        }
        if (typeof body.nightLightBrightness === "number" && Number.isFinite(body.nightLightBrightness)) {
          patch.nightLightBrightness = Math.max(0, Math.min(100, Math.round(body.nightLightBrightness)));
        }
        if (typeof body.lullabyTrack === "string" && VALID_TRACKS.has(body.lullabyTrack as LullabyTrack)) {
          patch.lullabyTrack = body.lullabyTrack as LullabyTrack;
          store.addEvent(
            "control",
            "good",
            body.lullabyTrack === "off" ? "Soothing Audio Stopped" : `Playing ${body.lullabyTrack.replace("_", " ")}`,
            `MAX98357A speaker track set to "${body.lullabyTrack}" (nursery SPL-limited).`
          );
        }
        if (typeof body.lullabyVolume === "number" && Number.isFinite(body.lullabyVolume)) {
          patch.lullabyVolume = Math.max(0, Math.min(100, Math.round(body.lullabyVolume)));
        }
        if (typeof body.irMode === "string" && VALID_IR_MODES.has(body.irMode as IrMode)) {
          patch.irMode = body.irMode as IrMode;
        }
        if (typeof body.irJumperVerified === "boolean") {
          patch.irJumperVerified = body.irJumperVerified;
        }
        if (typeof body.shutterClosed === "boolean" && body.shutterClosed !== cur.shutterClosed) {
          patch.shutterClosed = body.shutterClosed;
          store.addEvent(
            "privacy",
            body.shutterClosed ? "warning" : "good",
            body.shutterClosed ? "Physical Privacy Shutter Closed" : "Physical Privacy Shutter Opened",
            body.shutterClosed
              ? "Optical lens covered, MJPEG blanked, and 940 nm IR forced OFF. Mic remains independent."
              : "Optical path restored on local LAN video stream."
          );
        }
        if (typeof body.lanPin === "string") {
          const newPin = body.lanPin.trim();
          if (newPin === "" || /^\d{4,8}$/.test(newPin)) {
            activePin = newPin;
            if (activePin) {
              const exp = Math.floor(Date.now() / 1000) + 12 * 3600;
              const token = signSessionToken(sessionSecret, exp);
              res.setHeader("Set-Cookie", `ng_session=${token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=43200`);
            }
          } else {
            sendJson(res, 400, { ok: false, error: "PIN must be 4-8 digits (or empty to disable)" });
            return;
          }
        }

        const next = store.updateState(patch);
        sendJson(res, 200, { ok: true, state: next, pinEnabled: Boolean(activePin) });
      } catch (err) {
        sendJson(res, 400, { ok: false, error: String(err) });
      }
      return;
    }

    if (method === "POST" && pathname === "/api/demo/trigger") {
      try {
        const body = await readJsonBody(req);
        const scenario = String(body.scenario ?? "cry");
        const cur = store.getState();

        if (scenario === "cry") {
          const next = store.updateState({
            activeAlertKind: "cry",
            noiseDbfs: -19.2,
          });
          audioSimBoost = { low: 0.22, cryFund: 0.89, cryHarm: 0.81, barkCrest: 0.34 };
          const ev = store.addEvent(
            "cry",
            "critical",
            "Baby Cry Detected (Simulated Demo)",
            "Sustained 300–900 Hz + 900–2500 Hz harmonic cry energy (>480 ms, ratio 0.84).",
            -19.2,
            0.94
          );
          store.recordTelemetry(next.tempC, next.humidityRh, -19.2, next.ambientLux);
          sendJson(res, 200, { ok: true, state: next, event: ev });
          return;
        }
        if (scenario === "bark") {
          const next = store.updateState({
            activeAlertKind: "bark",
            noiseDbfs: -16.8,
          });
          audioSimBoost = { low: 0.33, cryFund: 0.56, cryHarm: 0.48, barkCrest: 0.94 };
          const ev = store.addEvent(
            "bark",
            "serious",
            "Pet Bark Detected (Simulated Demo)",
            "Double impulsive mid-band burst (crest factor 4.1) detected on INMP441 stream.",
            -16.8,
            0.88
          );
          store.recordTelemetry(next.tempC, next.humidityRh, -16.8, next.ambientLux);
          sendJson(res, 200, { ok: true, state: next, event: ev });
          return;
        }
        if (scenario === "temp_high") {
          const next = store.updateState({
            tempC: 27.6,
            humidityRh: 32.0,
            activeAlertKind: "environment",
          });
          const ev = store.addEvent(
            "environment",
            "warning",
            "Nursery Warm & Dry Alert (Simulated Demo)",
            "SHT40 probe exceeded comfort bounds: 27.6°C (>26°C) and 32.0% RH (<35%).",
            null,
            1.0
          );
          store.recordTelemetry(27.6, 32.0, cur.noiseDbfs, cur.ambientLux);
          sendJson(res, 200, { ok: true, state: next, event: ev });
          return;
        }
        if (scenario === "reset_normal") {
          const next = store.updateState({
            tempC: 22.4,
            humidityRh: 49.0,
            noiseDbfs: -54.0,
            activeAlertKind: "none",
          });
          audioSimBoost = { low: 0.14, cryFund: 0.08, cryHarm: 0.05, barkCrest: 0.10 };
          store.recordTelemetry(22.4, 49.0, -54.0, cur.ambientLux);
          sendJson(res, 200, { ok: true, state: next });
          return;
        }
        sendJson(res, 400, { ok: false, error: `Unknown scenario: ${scenario}` });
      } catch (err) {
        sendJson(res, 400, { ok: false, error: String(err) });
      }
      return;
    }

    // Static frontend assets
    if (method === "GET") {
      const rel = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
      const safePath = path.resolve(PUBLIC_DIR, rel);
      if (!safePath.startsWith(PUBLIC_DIR) || !fs.existsSync(safePath)) {
        res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
        res.end("Not found");
        return;
      }
      const ext = path.extname(safePath);
      const data = fs.readFileSync(safePath);
      res.writeHead(200, {
        "Content-Type": MIME_TYPES[ext] || "application/octet-stream",
        "Cache-Control": ext === ".html" ? "no-cache" : "public, max-age=300",
      });
      res.end(data);
      return;
    }

    sendJson(res, 404, { ok: false, error: "Route not found" });
  });

  const closeAll = (): void => {
    clearInterval(driftTimer);
    for (const t of activeStreamTimers) clearInterval(t);
    activeStreamTimers.clear();
    server.close();
    store.close();
  };

  return { server, store, closeAll };
}

// Start server when executed directly
const isMain = process.env.NG_NO_AUTOSTART !== "1";
if (isMain) {
  const host = process.env.HOST || "127.0.0.1";
  const port = Number(process.env.PORT || "8093");
  const dbPath = process.env.NG_DB_PATH || path.resolve(__dirname, "..", "data", "nurseryguard.db");
  const lanOnly = process.env.NG_ALLOW_LAN_ONLY !== "0";
  const pin = process.env.NURSERYGUARD_PIN || "";

  const { server, closeAll } = createNurseryServer({ host, port, dbPath, lanOnly, pin });
  server.listen(port, host, () => {
    console.log(
      `[NurseryGuard Local] Zero-cloud LAN parent console listening on http://${host}:${port} (lanOnly=${lanOnly})`
    );
  });

  process.on("SIGINT", () => {
    closeAll();
    process.exit(0);
  });
  process.on("SIGTERM", () => {
    closeAll();
    process.exit(0);
  });
}
