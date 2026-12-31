#!/usr/bin/env node
/**
 * Local mock ESP32-C3 HTTP server for Sprout 80 Web UI preview & Playwright E2E testing.
 * Mirrors the exact REST API contract implemented in firmware/src/web_server.cpp.
 */
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const htmlPath = path.join(__dirname, "index.html");
const PORT = Number(process.env.PORT || 8089);

const defaultConfig = () => ({
  device_name: "Sprout80",
  mdns_host: "plant",
  wifi_ssid: "HomeWiFi-2.4G",
  wifi_pass: "demo-secret",
  auto_water_enabled: true,
  use_water_level_switch: false,
  moisture_threshold_pct: 35,
  pump_duration_sec: 8,
  sample_interval_sec: 30,
  cooldown_sec: 300,
  max_continuous_run_sec: 60,
  dry_run_max_cycles: 3,
  adc_dry_mv: 2450,
  adc_wet_mv: 1100,
  mqtt_enabled: true,
  ha_discovery_enabled: true,
  mqtt_host: "192.168.1.10",
  mqtt_port: 1883,
  mqtt_user: "sprout",
  mqtt_pass: "",
  mqtt_base_topic: "sprout80",
  http_enabled: false,
  http_mode: 0,
  http_url: "",
  http_token: "",
  influx_org: "",
  influx_bucket: "plant_care",
  report_interval_sec: 60,
});

let cfg = defaultConfig();
const startMs = Date.now();
let state = {
  soil_mv: 1920,
  temp_c: 24.6,
  humidity: 54.8,
  dht_valid: true,
  pump_on: false,
  pump_state: "IDLE",
  lockout: false,
  lockout_reason: "NONE",
  pump_end_ms: 0,
  continuous_run_ms: 0,
  watering_count: 2,
  last_watered_ms: Date.now() - 12 * 60 * 1000,
};

function sanitizeConfig(next) {
  const clamp = (v, lo, hi, fb) => {
    const n = Number(v);
    return Number.isFinite(n) ? Math.min(hi, Math.max(lo, Math.round(n))) : fb;
  };
  cfg.device_name = String(next.device_name || cfg.device_name || "Sprout80").slice(0, 32);
  cfg.mdns_host =
    String(next.mdns_host || cfg.mdns_host || "plant")
      .toLowerCase()
      .replace(/[^a-z0-9-]/g, "-")
      .replace(/^-+|-+$/g, "")
      .slice(0, 32) || "plant";
  if (typeof next.wifi_ssid === "string") cfg.wifi_ssid = next.wifi_ssid.slice(0, 32);
  if (typeof next.wifi_pass === "string" && next.wifi_pass.length > 0)
    cfg.wifi_pass = next.wifi_pass.slice(0, 64);
  if (typeof next.auto_water_enabled === "boolean") cfg.auto_water_enabled = next.auto_water_enabled;
  if (typeof next.use_water_level_switch === "boolean")
    cfg.use_water_level_switch = next.use_water_level_switch;
  cfg.moisture_threshold_pct = clamp(next.moisture_threshold_pct, 5, 90, cfg.moisture_threshold_pct);
  cfg.max_continuous_run_sec = clamp(next.max_continuous_run_sec, 5, 60, cfg.max_continuous_run_sec);
  cfg.pump_duration_sec = clamp(
    next.pump_duration_sec,
    1,
    cfg.max_continuous_run_sec,
    cfg.pump_duration_sec
  );
  cfg.sample_interval_sec = clamp(next.sample_interval_sec, 5, 3600, cfg.sample_interval_sec);
  cfg.cooldown_sec = clamp(next.cooldown_sec, 10, 65000, cfg.cooldown_sec);
  cfg.dry_run_max_cycles = clamp(next.dry_run_max_cycles, 1, 10, cfg.dry_run_max_cycles);
  const dry = clamp(next.adc_dry_mv, 500, 3300, cfg.adc_dry_mv);
  const wet = clamp(next.adc_wet_mv, 100, 3000, cfg.adc_wet_mv);
  if (dry > wet + 100) {
    cfg.adc_dry_mv = dry;
    cfg.adc_wet_mv = wet;
  }
  if (typeof next.mqtt_enabled === "boolean") cfg.mqtt_enabled = next.mqtt_enabled;
  if (typeof next.ha_discovery_enabled === "boolean")
    cfg.ha_discovery_enabled = next.ha_discovery_enabled;
  if (typeof next.mqtt_host === "string") cfg.mqtt_host = next.mqtt_host.slice(0, 64);
  cfg.mqtt_port = clamp(next.mqtt_port, 1, 65535, cfg.mqtt_port);
  if (typeof next.mqtt_user === "string") cfg.mqtt_user = next.mqtt_user.slice(0, 32);
  if (typeof next.mqtt_pass === "string" && next.mqtt_pass.length > 0)
    cfg.mqtt_pass = next.mqtt_pass.slice(0, 64);
  if (typeof next.mqtt_base_topic === "string" && next.mqtt_base_topic.length > 0)
    cfg.mqtt_base_topic = next.mqtt_base_topic.slice(0, 64);
  if (typeof next.http_enabled === "boolean") cfg.http_enabled = next.http_enabled;
  cfg.http_mode = Number(next.http_mode) === 1 ? 1 : 0;
  if (typeof next.http_url === "string") cfg.http_url = next.http_url.slice(0, 160);
  if (typeof next.http_token === "string" && next.http_token.length > 0)
    cfg.http_token = next.http_token.slice(0, 96);
  if (typeof next.influx_org === "string") cfg.influx_org = next.influx_org.slice(0, 48);
  if (typeof next.influx_bucket === "string" && next.influx_bucket.length > 0)
    cfg.influx_bucket = next.influx_bucket.slice(0, 48);
  cfg.report_interval_sec = clamp(next.report_interval_sec, 10, 3600, cfg.report_interval_sec);
}

function publicConfig() {
  const { wifi_pass, mqtt_pass, http_token, ...safe } = cfg;
  return {
    ...safe,
    has_wifi_pass: wifi_pass.length > 0,
    has_mqtt_pass: mqtt_pass.length > 0,
    has_http_token: http_token.length > 0,
  };
}

function buildStatus() {
  const now = Date.now();
  if (state.pump_on && now >= state.pump_end_ms) {
    state.pump_on = false;
    state.pump_state = "COOLDOWN";
    state.last_watered_ms = now;
    state.watering_count += 1;
  }
  const soilPct = Math.max(
    0,
    Math.min(100, ((cfg.adc_dry_mv - state.soil_mv) * 100) / (cfg.adc_dry_mv - cfg.adc_wet_mv))
  );
  const agoSec = Math.max(0, Math.floor((now - state.last_watered_ms) / 1000));
  const agoText =
    agoSec < 60 ? `${agoSec}s ago` : agoSec < 3600 ? `${Math.floor(agoSec / 60)}m ago` : `${Math.floor(agoSec / 3600)}h ago`;

  return {
    device_id: "sprout80_mock01",
    device_name: cfg.device_name,
    ip: "127.0.0.1",
    soil_moisture: Number(soilPct.toFixed(1)),
    soil_mv: state.soil_mv,
    soil_fault: false,
    soil_fault_reason: "OK",
    temperature: state.temp_c,
    humidity: state.humidity,
    dht_valid: state.dht_valid,
    pump_on: state.pump_on,
    pump_state: state.pump_state,
    lockout: state.lockout,
    lockout_reason: state.lockout_reason,
    remaining_run_sec: state.pump_on ? Math.max(0, Math.ceil((state.pump_end_ms - now) / 1000)) : 0,
    cooldown_sec: state.pump_state === "COOLDOWN" ? 180 : 0,
    continuous_run_ms: state.continuous_run_ms,
    watering_count: state.watering_count,
    last_watered_epoch: Math.floor(state.last_watered_ms / 1000),
    last_watered_ago_sec: agoSec,
    last_watered_text: agoText,
    uptime_sec: Math.floor((now - startMs) / 1000) + 125,
    wifi_rssi: -54,
    wifi_connected: true,
    ap_mode: false,
    mqtt_connected: cfg.mqtt_enabled && cfg.mqtt_host.length > 0,
    free_heap: 214560,
  };
}

function readBody(req) {
  return new Promise((resolve) => {
    let data = "";
    req.on("data", (chunk) => (data += chunk));
    req.on("end", () => {
      try {
        resolve(data ? JSON.parse(data) : {});
      } catch {
        resolve({});
      }
    });
  });
}

function sendJson(res, status, obj) {
  res.writeHead(status, { "Content-Type": "application/json; charset=utf-8" });
  res.end(JSON.stringify(obj));
}

const server = http.createServer(async (req, res) => {
  const url = (req.url || "/").split("?")[0];
  if (req.method === "GET" && (url === "/" || url === "/index.html")) {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    res.end(fs.readFileSync(htmlPath));
    return;
  }
  if (req.method === "GET" && url === "/api/status") {
    return sendJson(res, 200, buildStatus());
  }
  if (req.method === "GET" && url === "/api/config") {
    return sendJson(res, 200, publicConfig());
  }
  if (req.method === "POST" && url === "/api/config") {
    const body = await readBody(req);
    sanitizeConfig(body);
    return sendJson(res, 200, { ok: true, config: publicConfig() });
  }
  if (req.method === "POST" && url === "/api/pump/water") {
    if (state.lockout) return sendJson(res, 409, { error: "Dry-run lockout active" });
    const body = await readBody(req);
    const sec = Math.max(1, Math.min(cfg.max_continuous_run_sec, Number(body.duration_sec) || 8));
    state.pump_on = true;
    state.pump_state = "RUNNING_MANUAL";
    state.pump_end_ms = Date.now() + sec * 1000;
    state.continuous_run_ms = Math.min(60000, state.continuous_run_ms + sec * 1000);
    return sendJson(res, 200, { ok: true, duration_sec: sec });
  }
  if (req.method === "POST" && url === "/api/pump/stop") {
    state.pump_on = false;
    state.pump_state = "COOLDOWN";
    state.last_watered_ms = Date.now();
    return sendJson(res, 200, { ok: true });
  }
  if (req.method === "POST" && url === "/api/pump/reset-lockout") {
    state.lockout = false;
    state.lockout_reason = "NONE";
    state.pump_state = "IDLE";
    state.continuous_run_ms = 0;
    return sendJson(res, 200, { ok: true });
  }
  if (req.method === "POST" && url === "/api/sensor/sample") {
    state.soil_mv = Math.max(1150, Math.min(2400, state.soil_mv - 15));
    return sendJson(res, 200, buildStatus());
  }
  if (req.method === "POST" && url === "/api/test/simulate-lockout") {
    state.pump_on = false;
    state.lockout = true;
    state.lockout_reason = "CONTINUOUS_MAX_60S";
    state.pump_state = "LOCKOUT_DRY_RUN";
    state.continuous_run_ms = 60000;
    return sendJson(res, 200, buildStatus());
  }
  if (req.method === "POST" && url === "/api/system/factory-reset") {
    cfg = defaultConfig();
    return sendJson(res, 200, { ok: true, config: publicConfig() });
  }
  if (req.method === "POST" && url === "/api/system/reboot") {
    return sendJson(res, 200, { ok: true });
  }
  sendJson(res, 404, { error: "Not found" });
});

server.listen(PORT, "127.0.0.1", () => {
  console.log(`Sprout80 mock server listening on http://127.0.0.1:${PORT}`);
});
