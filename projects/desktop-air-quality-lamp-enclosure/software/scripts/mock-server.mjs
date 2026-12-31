#!/usr/bin/env node
// Local REST API simulator matching the ESP32-C3 firmware contract for hardware-free UI testing.

import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const webRoot = path.resolve(__dirname, '..');
const PORT = Number(process.env.PORT || 4173);
const HOST = process.env.HOST || '127.0.0.1';

// Mirror firmware CN HJ 633-2012 & US EPA 2024 breakpoints
const CN_PM25 = [[0,35,0,50],[35,75,50,100],[75,115,100,150],[115,150,150,200],[150,250,200,300],[250,350,300,400],[350,500,400,500]];
const CN_PM10 = [[0,50,0,50],[50,150,50,100],[150,250,100,150],[250,350,150,200],[350,420,200,300],[420,500,300,400],[500,600,400,500]];
const US_PM25 = [[0,9,0,50],[9.1,35.4,51,100],[35.5,55.4,101,150],[55.5,125.4,151,200],[125.5,225.4,201,300],[225.5,325.4,301,500]];
const US_PM10 = [[0,54,0,50],[55,154,51,100],[155,254,101,150],[255,354,151,200],[355,424,201,300],[425,504,301,400],[505,604,401,500]];

function interp(c, table, useCeil) {
  if (c <= 0) return 0;
  for (const [clo, chi, ilo, ihi] of table) {
    if (c <= chi) {
      if (c <= clo) return ilo;
      const raw = ((c - clo) / (chi - clo)) * (ihi - ilo) + ilo;
      return Math.min(500, useCeil ? Math.ceil(raw - 1e-5) : Math.round(raw));
    }
  }
  return 500;
}

function calcAqi(pm25, pm10) {
  const iaqi25Cn = interp(pm25, CN_PM25, true);
  const iaqi10Cn = interp(pm10, CN_PM10, true);
  const iaqi25Us = interp(Math.floor(pm25 * 10) / 10, US_PM25, false);
  const iaqi10Us = interp(Math.floor(pm10), US_PM10, false);
  return {
    iaqi25Cn,
    iaqi10Cn,
    aqiCn: Math.max(iaqi25Cn, iaqi10Cn),
    iaqi25Us,
    iaqi10Us,
    aqiUs: Math.max(iaqi25Us, iaqi10Us),
  };
}

const BAND_RGB = {
  good:     { rgb: [0, 220, 70],  effect: 'breathing' },
  moderate: { rgb: [255, 195, 0], effect: 'solid' },
  light:    { rgb: [255, 88, 0],  effect: 'solid' },
  medium:   { rgb: [255, 20, 10], effect: 'solid' },
  heavy:    { rgb: [180, 0, 255], effect: 'blinking' },
};

function bandFor(aqi) {
  if (aqi <= 50) return 'good';
  if (aqi <= 100) return 'moderate';
  if (aqi <= 150) return 'light';
  if (aqi <= 200) return 'medium';
  return 'heavy';
}

// Generate realistic 24-hour diurnal curve (288 x 5-min buckets)
const nowSec = Math.floor(Date.now() / 1000);
const history = [];
for (let i = 287; i >= 0; i--) {
  const t = nowSec - i * 300;
  const hourFrac = ((287 - i) / 287) * 24;
  // Morning commute + cooking peak around hour 14, clean evening breeze
  const wave = 24
    + 18 * Math.sin((hourFrac - 4) * Math.PI / 12)
    + 48 * Math.exp(-Math.pow((hourFrac - 13.5) / 2.2, 2))
    + 16 * Math.exp(-Math.pow((hourFrac - 20.5) / 1.5, 2))
    + Math.sin(i * 0.7) * 3;
  const pm25 = Math.max(6, Math.round(wave));
  const pm10 = Math.max(pm25 + 6, Math.round(pm25 * 1.38 + 5 + Math.cos(i * 0.5) * 4));
  const pm1 = Math.max(3, Math.round(pm25 * 0.68));
  const aqi = calcAqi(pm25, pm10);
  history.push({
    t,
    pm1,
    pm25,
    pm10,
    aqi_cn: aqi.aqiCn,
    aqi_us: aqi.aqiUs,
  });
}

const config = {
  hostname: 'airlight',
  wifi_ssid: 'MakerStudio-2.4G',
  has_wifi_password: true,
  standard: 'cn',
  led_enabled: true,
  brightness: 115,
  mqtt_enabled: false,
  mqtt_host: '192.168.1.10',
  mqtt_port: 1883,
  mqtt_user: 'airlight',
  has_mqtt_password: false,
  mqtt_topic: 'myco/airlight',
  mqtt_interval: 30,
  ha_discovery: true,
};

let testMode = 'auto';
let validFrames = 1482;
const bootTime = Date.now();

function readJsonBody(req) {
  return new Promise((resolve) => {
    let raw = '';
    req.on('data', (chunk) => { raw += chunk; });
    req.on('end', () => {
      try { resolve(raw ? JSON.parse(raw) : {}); }
      catch { resolve({}); }
    });
  });
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${HOST}:${PORT}`);

  if (req.method === 'GET' && url.pathname === '/health') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ ok: true }));
    return;
  }

  if (req.method === 'GET' && url.pathname === '/api/status') {
    validFrames += 1;
    const latest = history[history.length - 1];
    const calc = calcAqi(latest.pm25, latest.pm10);
    const activeAqi = config.standard === 'cn' ? calc.aqiCn : calc.aqiUs;
    const band = testMode === 'auto' ? bandFor(activeAqi) : testMode;
    const ledInfo = BAND_RGB[band] || BAND_RGB.good;
    const primary = activeAqi <= 50
      ? 'None'
      : (config.standard === 'cn'
          ? (calc.iaqi25Cn >= calc.iaqi10Cn ? 'PM2.5' : 'PM10')
          : (calc.iaqi25Us >= calc.iaqi10Us ? 'PM2.5' : 'PM10'));

    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      timestamp: Math.floor(Date.now() / 1000),
      uptime_s: Math.floor((Date.now() - bootTime) / 1000) + 4320,
      standard: config.standard,
      pm1_0: latest.pm1,
      pm2_5: latest.pm25,
      pm10: latest.pm10,
      aqi: activeAqi,
      aqi_cn: calc.aqiCn,
      aqi_us: calc.aqiUs,
      iaqi_pm25_cn: calc.iaqi25Cn,
      iaqi_pm10_cn: calc.iaqi10Cn,
      iaqi_pm25_us: calc.iaqi25Us,
      iaqi_pm10_us: calc.iaqi10Us,
      band,
      primary,
      led: {
        enabled: config.led_enabled,
        brightness: config.brightness,
        effect: config.led_enabled ? ledInfo.effect : 'off',
        rgb: ledInfo.rgb,
        test_mode: testMode,
        est_current_ma: config.led_enabled ? Math.round(12 + (config.brightness / 255) * 210) : 12,
      },
      sensor: { ok: true, valid_frames: validFrames, error_frames: 0 },
      wifi: { connected: true, ssid: config.wifi_ssid, ip: '192.168.1.42', rssi: -54 },
      mqtt: { enabled: config.mqtt_enabled, connected: config.mqtt_enabled },
      device: { model: 'Myco-AirLight-C3', version: '1.0.0', hostname: config.hostname },
    }));
    return;
  }

  if (req.method === 'GET' && url.pathname === '/api/history') {
    const range = url.searchParams.get('range') || '24h';
    const rangeSec = range === '1h' ? 3600 : (range === '6h' ? 21600 : 86400);
    const cutoff = history[history.length - 1].t - rangeSec;
    const points = history.filter((p) => p.t >= cutoff);
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ range, bucket_s: 300, points }));
    return;
  }

  if (req.method === 'GET' && url.pathname === '/api/config') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify(config));
    return;
  }

  if (req.method === 'POST' && url.pathname === '/api/config') {
    const body = await readJsonBody(req);
    if (body.standard === 'cn' || body.standard === 'us') config.standard = body.standard;
    if (typeof body.led_enabled === 'boolean') config.led_enabled = body.led_enabled;
    if (typeof body.brightness === 'number') config.brightness = Math.max(0, Math.min(255, Math.round(body.brightness)));
    if (typeof body.hostname === 'string' && body.hostname) config.hostname = body.hostname.slice(0, 32);
    if (typeof body.wifi_ssid === 'string' && body.wifi_ssid) config.wifi_ssid = body.wifi_ssid.slice(0, 32);
    if (typeof body.mqtt_enabled === 'boolean') config.mqtt_enabled = body.mqtt_enabled;
    if (typeof body.mqtt_host === 'string') config.mqtt_host = body.mqtt_host.slice(0, 64);
    if (typeof body.mqtt_port === 'number') config.mqtt_port = body.mqtt_port;
    if (typeof body.mqtt_user === 'string') config.mqtt_user = body.mqtt_user.slice(0, 32);
    if (typeof body.mqtt_topic === 'string' && body.mqtt_topic) config.mqtt_topic = body.mqtt_topic.slice(0, 48);
    if (typeof body.mqtt_interval === 'number') config.mqtt_interval = Math.max(5, body.mqtt_interval);
    if (typeof body.ha_discovery === 'boolean') config.ha_discovery = body.ha_discovery;
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ ok: true, config }));
    return;
  }

  if (req.method === 'POST' && url.pathname === '/api/led/test') {
    const body = await readJsonBody(req);
    if (['auto', 'good', 'moderate', 'light', 'medium', 'heavy'].includes(body.mode)) {
      testMode = body.mode;
    }
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ ok: true, mode: testMode }));
    return;
  }

  if (req.method === 'POST' && url.pathname === '/api/reboot') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ ok: true, message: 'simulated reboot' }));
    return;
  }

  // Serve built single-file bundle if present, else source files
  if (req.method === 'GET' && (url.pathname === '/' || url.pathname === '/index.html')) {
    const distHtml = path.join(webRoot, 'dist/index.html');
    const srcHtml = path.join(webRoot, 'src/index.html');
    const target = fs.existsSync(distHtml) ? distHtml : srcHtml;
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    res.end(fs.readFileSync(target));
    return;
  }

  if (req.method === 'GET' && url.pathname === '/styles.css') {
    res.writeHead(200, { 'Content-Type': 'text/css; charset=utf-8' });
    res.end(fs.readFileSync(path.join(webRoot, 'src/styles.css')));
    return;
  }

  if (req.method === 'GET' && url.pathname === '/app.js') {
    res.writeHead(200, { 'Content-Type': 'application/javascript; charset=utf-8' });
    res.end(fs.readFileSync(path.join(webRoot, 'src/app.js')));
    return;
  }

  res.writeHead(404, { 'Content-Type': 'text/plain' });
  res.end('Not found');
});

server.listen(PORT, HOST, () => {
  console.log(`Myco AirLight mock server listening on http://${HOST}:${PORT}`);
});
