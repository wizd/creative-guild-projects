#!/usr/bin/env node
/**
 * SleepHalo Local Bedside Bridge & Static Server (zero external runtime dependencies).
 * Implements the exact ESP32-C3 local LAN REST API contract on 127.0.0.1 for
 * local testing, offline preview, and Playwright E2E verification.
 */

import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const APP_ROOT = path.resolve(__dirname, "..");
const DIST_DIR = path.join(APP_ROOT, "dist");
const SIM_PATH = path.join(APP_ROOT, "src", "data", "firmware_sim_night.json");

const HOST = process.env.HOST || "127.0.0.1";
const PORT = Number(process.env.PORT || 4173);
const STATE_FILE = process.env.SLEEPHALO_STATE_FILE || "";

const simLastNight = JSON.parse(fs.readFileSync(SIM_PATH, "utf8"));

const defaultConfig = {
  radar_model: simLastNight.radar_model || "HLK-LD2410B",
  breathing: {
    inhale_sec: 4,
    hold_sec: 7,
    exhale_sec: 8,
    duration_min: 15
  },
  sunrise: {
    enabled: true,
    wake_time: "07:00",
    ramp_minutes: 30,
    peak_brightness: 85,
    weekdays_only: false
  },
  nightlight: {
    enabled: true,
    confirm_sec: 8,
    brightness_pct: 2.5,
    return_fade_sec: 45
  }
};

function loadInitialConfig() {
  if (STATE_FILE && fs.existsSync(STATE_FILE)) {
    try {
      return JSON.parse(fs.readFileSync(STATE_FILE, "utf8"));
    } catch {
      return structuredClone(defaultConfig);
    }
  }
  return structuredClone(defaultConfig);
}

let currentConfig = loadInitialConfig();

let currentStatus = {
  privacy: { local_only: true, cloud_uploads: 0, has_camera: false },
  radar_model: currentConfig.radar_model,
  mode: "amber_manual",
  brightness_pct: 42,
  cct_kelvin: 1900,
  stage: "awake",
  in_bed: false,
  nightlight_active: false,
  ntc_main_c: 29.4,
  ntc_ring_c: 33.8,
  led_ma: 112.5,
  led_w: 0.56,
  thermal_derated: false,
  thermal_cutoff: false,
  pwm_freq_hz: 25000
};

const history = [
  { date: "2026-12-24", label: "12/24", in_bed_minutes: 456, calm_sleep_minutes: 362, deep_calm_minutes: 118, toss_count: 9, night_exit_count: 1, sleep_latency_minutes: 16 },
  { date: "2026-12-25", label: "12/25", in_bed_minutes: 492, calm_sleep_minutes: 404, deep_calm_minutes: 141, toss_count: 6, night_exit_count: 0, sleep_latency_minutes: 11 },
  { date: "2026-12-26", label: "12/26", in_bed_minutes: 438, calm_sleep_minutes: 334, deep_calm_minutes: 96, toss_count: 12, night_exit_count: 2, sleep_latency_minutes: 21 },
  { date: "2026-12-27", label: "12/27", in_bed_minutes: 468, calm_sleep_minutes: 378, deep_calm_minutes: 128, toss_count: 7, night_exit_count: 1, sleep_latency_minutes: 14 },
  { date: "2026-12-28", label: "12/28", in_bed_minutes: 484, calm_sleep_minutes: 396, deep_calm_minutes: 136, toss_count: 5, night_exit_count: 0, sleep_latency_minutes: 10 },
  { date: "2026-12-29", label: "12/29", in_bed_minutes: 452, calm_sleep_minutes: 358, deep_calm_minutes: 114, toss_count: 10, night_exit_count: 1, sleep_latency_minutes: 15 },
  {
    date: simLastNight.summary.date,
    label: "12/30",
    in_bed_minutes: simLastNight.summary.in_bed_minutes,
    calm_sleep_minutes: simLastNight.summary.calm_sleep_minutes,
    deep_calm_minutes: simLastNight.summary.deep_calm_minutes,
    toss_count: simLastNight.summary.toss_count,
    night_exit_count: simLastNight.summary.night_exit_count,
    sleep_latency_minutes: simLastNight.summary.sleep_latency_minutes
  }
];

function estimatePower(mode, brightnessPct, cctKelvin) {
  if (mode === "off") return { ma: 0, w: 0 };
  if (mode === "night_guard") return { ma: 12, w: 0.06 };
  const b = Math.max(0, Math.min(1, brightnessPct / 100));
  const lin = b <= 0.08 ? b / 9.033 : Math.pow((b + 0.16) / 1.16, 3);
  const t = Math.max(0, Math.min(1, (cctKelvin - 1800) / 2200));
  const rawMa = mode === "breathing_478" ? lin * 490 : lin * (400 * (1 - 0.85 * t) + 500 * t + 80 * (1 - t));
  const ma = Math.round(Math.min(1150, rawMa) * 10) / 10;
  return { ma, w: Math.round(((ma * 5) / 1000) * 100) / 100 };
}

function sendJson(res, status, obj) {
  const body = JSON.stringify(obj);
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    "X-SleepHalo-Privacy": "local-only-zero-cloud"
  });
  res.end(body);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let data = "";
    req.on("data", (chunk) => {
      data += chunk;
      if (data.length > 65536) {
        reject(new Error("Payload too large"));
      }
    });
    req.on("end", () => resolve(data));
    req.on("error", reject);
  });
}

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml",
  ".json": "application/json; charset=utf-8",
  ".png": "image/png"
};

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url || "/", `http://${HOST}:${PORT}`);
  const pathname = url.pathname;

  try {
    if (pathname === "/health" && req.method === "GET") {
      return sendJson(res, 200, { ok: true, local_only: true, cloud_uploads: 0 });
    }
    if (pathname === "/api/status" && req.method === "GET") {
      return sendJson(res, 200, currentStatus);
    }
    if (pathname === "/api/sleep/last-night" && req.method === "GET") {
      return sendJson(res, 200, simLastNight);
    }
    if (pathname === "/api/sleep/history" && req.method === "GET") {
      return sendJson(res, 200, history);
    }
    if (pathname === "/api/config" && req.method === "GET") {
      return sendJson(res, 200, currentConfig);
    }
    if (pathname === "/api/config" && req.method === "PUT") {
      const parsed = JSON.parse(await readBody(req));
      currentConfig = {
        radar_model: parsed.radar_model === "MR60BHA1" ? "MR60BHA1" : "HLK-LD2410B",
        breathing: {
          inhale_sec: Math.max(2, Math.min(10, Number(parsed.breathing?.inhale_sec ?? 4))),
          hold_sec: Math.max(0, Math.min(12, Number(parsed.breathing?.hold_sec ?? 7))),
          exhale_sec: Math.max(2, Math.min(12, Number(parsed.breathing?.exhale_sec ?? 8))),
          duration_min: Math.max(5, Math.min(45, Number(parsed.breathing?.duration_min ?? 15)))
        },
        sunrise: {
          enabled: Boolean(parsed.sunrise?.enabled),
          wake_time: String(parsed.sunrise?.wake_time || "07:00").slice(0, 5),
          ramp_minutes: Math.max(10, Math.min(60, Number(parsed.sunrise?.ramp_minutes ?? 30))),
          peak_brightness: Math.max(20, Math.min(100, Number(parsed.sunrise?.peak_brightness ?? 85))),
          weekdays_only: Boolean(parsed.sunrise?.weekdays_only)
        },
        nightlight: {
          enabled: Boolean(parsed.nightlight?.enabled),
          confirm_sec: Math.max(4, Math.min(30, Number(parsed.nightlight?.confirm_sec ?? 8))),
          brightness_pct: Math.max(1, Math.min(8, Number(parsed.nightlight?.brightness_pct ?? 2.5))),
          return_fade_sec: Math.max(10, Math.min(120, Number(parsed.nightlight?.return_fade_sec ?? 45)))
        }
      };
      currentStatus.radar_model = currentConfig.radar_model;
      if (STATE_FILE) {
        fs.writeFileSync(STATE_FILE, JSON.stringify(currentConfig, null, 2));
      }
      return sendJson(res, 200, currentConfig);
    }
    if (pathname === "/api/mode" && req.method === "POST") {
      const parsed = JSON.parse(await readBody(req));
      const allowed = new Set(["off", "amber_manual", "breathing_478", "night_guard", "sunrise_preview"]);
      const mode = allowed.has(parsed.mode) ? parsed.mode : currentStatus.mode;
      const brightness_pct = Math.max(0, Math.min(100, Number(parsed.brightness_pct ?? currentStatus.brightness_pct)));
      const cct_kelvin = Math.max(1800, Math.min(4000, Number(parsed.cct_kelvin ?? currentStatus.cct_kelvin)));
      const pwr = estimatePower(mode, brightness_pct, cct_kelvin);
      currentStatus = {
        ...currentStatus,
        mode,
        brightness_pct,
        cct_kelvin,
        led_ma: pwr.ma,
        led_w: pwr.w
      };
      return sendJson(res, 200, currentStatus);
    }

    // Static assets from Vite dist/
    const safePath = path.normalize(pathname === "/" ? "/index.html" : pathname).replace(/^(\.\.[/\\])+/, "");
    let filePath = path.join(DIST_DIR, safePath);
    if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
      filePath = path.join(DIST_DIR, "index.html");
    }
    if (!fs.existsSync(filePath)) {
      res.writeHead(404, { "Content-Type": "text/plain" });
      res.end("Dashboard dist/ not built yet. Run: pnpm build");
      return;
    }
    const ext = path.extname(filePath);
    const buf = fs.readFileSync(filePath);
    res.writeHead(200, {
      "Content-Type": MIME[ext] || "application/octet-stream",
      "Content-Length": buf.length
    });
    if (req.method === "HEAD") {
      res.end();
      return;
    }
    res.end(buf);
  } catch (err) {
    sendJson(res, 400, { error: String(err?.message || err) });
  }
});

server.listen(PORT, HOST, () => {
  console.log(`[SleepHalo Local Bridge] Listening on http://${HOST}:${PORT} (local-only, 0 cloud calls)`);
});
