import fs from "node:fs";
import http, { type IncomingMessage, type ServerResponse } from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { upgradeWebSocket, type WsClient } from "./ws.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..", "..");
const WEB_INDEX = path.join(REPO_ROOT, "web", "index.html");
const ASSETS_DIR = path.join(REPO_ROOT, "simulator", "assets");

const HTTP_PORT = Number(process.env.PORT ?? 8080);
const STREAM_PORT = Number(process.env.STREAM_PORT ?? 8081);
const SD_DIR = process.env.SIM_SD_DIR ?? "/tmp/doorbell-sim-sd";
const EVENTS_DIR = path.join(SD_DIR, "events");
const INDEX_PATH = path.join(EVENTS_DIR, "index.jsonl");
const MAX_EVENTS = 500;

interface VisitorRecord {
  id: string;
  type: "button" | "pir" | "manual";
  ts: number;
  bytes: number;
  file: string;
  notified: boolean;
  note: string;
}

interface NotifyConfig {
  provider: "none" | "webhook" | "bark" | "telegram" | "serverchan" | "ntfy";
  endpoint_url: string;
  chat_id: string;
  auth_token: string;
  device_name: string;
  notify_on_button: boolean;
  notify_on_pir: boolean;
}

interface RuntimeSettings {
  pir_enabled: boolean;
  pir_cooldown_s: number;
  flash_pct: number;
  led_brightness: number;
  speaker_volume: number;
  intercom_half_duplex: boolean;
  notify: NotifyConfig;
}

const startedAt = Date.now();
let seqCounter = 1;
let ledPattern = "idle";
let ledResetTimer: NodeJS.Timeout | null = null;
let lastPirTs = 0;

let wifiState = {
  mode: "sta" as "sta" | "ap" | "connecting",
  ssid: "MakerGuild-2.4G",
  ap_ssid: "Doorbell-Setup-27A4",
  ip: "127.0.0.1",
  rssi: -52,
};

const settings: RuntimeSettings = {
  pir_enabled: true,
  pir_cooldown_s: 15,
  flash_pct: 0,
  led_brightness: 140,
  speaker_volume: 75,
  intercom_half_duplex: true,
  notify: {
    provider: "bark",
    endpoint_url: "https://api.day.app/demo-placeholder/",
    chat_id: "",
    auth_token: "",
    device_name: "创客公会 #27 智能门铃",
    notify_on_button: true,
    notify_on_pir: true,
  },
};

const eventClients = new Set<WsClient>();
const audioClients = new Set<WsClient>();
let pttSpeaking = false;
let audioDownlinkFrames = 0;
let audioUplinkFrames = 0;

// Load JPEG camera frames (generated from porch scenes or minimal fallback JPEG)
function loadCameraFrames(): Record<"idle" | "button" | "pir", Buffer> {
  const load = (name: string): Buffer => {
    const p = path.join(ASSETS_DIR, name);
    if (fs.existsSync(p)) {
      return fs.readFileSync(p);
    }
    // Minimal 1x1 valid JPEG fallback if assets not generated yet
    return Buffer.from(
      "ffd8ffe000104a46494600010101004800480000ffdb004300030202020202030202020303030304060404040404080606050609080a0a090809090a0c0f0c0a0b0e0b09090d110d0e0f101011100a0c12131210130f101010ffc0000b080001000101011100ffc40014000100000000000000000000000000000009ffc40014100100000000000000000000000000000000ffda0008010100003f00d2cf20ffd9",
      "hex",
    );
  };
  return {
    idle: load("porch_idle.jpg"),
    button: load("porch_visitor.jpg"),
    pir: load("porch_pir.jpg"),
  };
}

const frames = loadCameraFrames();
let records: VisitorRecord[] = [];

function ensureStorage(): void {
  fs.mkdirSync(EVENTS_DIR, { recursive: true });
  if (fs.existsSync(INDEX_PATH)) {
    const lines = fs.readFileSync(INDEX_PATH, "utf8").split("\n").filter(Boolean);
    records = [];
    for (const line of lines) {
      try {
        records.push(JSON.parse(line) as VisitorRecord);
      } catch {
        // Skip corrupt lines
      }
    }
    seqCounter = records.length + 1;
  }
}

function saveIndex(): void {
  const tmp = `${INDEX_PATH}.tmp`;
  const data = records.map((r) => JSON.stringify(r)).join("\n") + (records.length ? "\n" : "");
  fs.writeFileSync(tmp, data, "utf8");
  fs.renameSync(tmp, INDEX_PATH);
}

function isSafeId(id: string): boolean {
  return /^[A-Za-z0-9_-]{1,31}$/.test(id);
}

function setLedTemporary(pattern: string, ms: number): void {
  ledPattern = pattern;
  if (ledResetTimer) clearTimeout(ledResetTimer);
  ledResetTimer = setTimeout(() => {
    ledPattern = wifiState.mode === "ap" ? "provisioning" : audioClients.size > 0 ? "intercom" : "idle";
  }, ms);
}

function createVisitorEvent(type: "button" | "pir" | "manual", note: string): VisitorRecord {
  const ts = Math.floor(Date.now() / 1000);
  const seq = String(seqCounter++).padStart(4, "0");
  const id = `${ts}_${seq}`;
  const file = `evt_${id}.jpg`;
  const jpeg = type === "button" ? frames.button : type === "pir" ? frames.pir : frames.idle;

  while (records.length >= MAX_EVENTS) {
    const old = records.shift();
    if (old) {
      const oldPath = path.join(EVENTS_DIR, old.file);
      if (fs.existsSync(oldPath)) fs.unlinkSync(oldPath);
    }
  }

  fs.writeFileSync(path.join(EVENTS_DIR, file), jpeg);
  const shouldNotify =
    settings.notify.provider !== "none" &&
    ((type === "button" && settings.notify.notify_on_button) ||
      (type === "pir" && settings.notify.notify_on_pir));

  const rec: VisitorRecord = {
    id,
    type,
    ts,
    bytes: jpeg.length,
    file,
    notified: shouldNotify,
    note,
  };
  records.push(rec);
  saveIndex();

  const payload = JSON.stringify(rec);
  for (const c of eventClients) {
    c.sendText(payload);
  }
  return rec;
}

function readJsonBody(req: IncomingMessage, maxBytes = 8192): Promise<Record<string, unknown> | null> {
  return new Promise((resolve) => {
    const chunks: Buffer[] = [];
    let total = 0;
    req.on("data", (c: Buffer) => {
      total += c.length;
      if (total <= maxBytes) chunks.push(c);
    });
    req.on("end", () => {
      try {
        const raw = Buffer.concat(chunks).toString("utf8").trim();
        resolve(raw ? (JSON.parse(raw) as Record<string, unknown>) : {});
      } catch {
        resolve(null);
      }
    });
    req.on("error", () => resolve(null));
  });
}

function sendJson(res: ServerResponse, status: number, body: unknown): void {
  const txt = JSON.stringify(body);
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Content-Length": Buffer.byteLength(txt),
  });
  res.end(txt);
}

// Seed initial realistic visitor events when SD directory is empty
ensureStorage();
if (records.length === 0) {
  createVisitorEvent("pir", "PIR motion detected (porch approach)");
  createVisitorEvent("button", "Doorbell pressed (delivery visitor)");
}

// Periodic 20ms (320 samples = 640B) synthetic 16kHz PCM16 mic stream for connected /ws/audio clients
let synthPhase = 0;
const audioInterval = setInterval(() => {
  if (audioClients.size === 0 || (settings.intercom_half_duplex && pttSpeaking)) {
    return;
  }
  const pcm = Buffer.alloc(640);
  for (let i = 0; i < 320; i++) {
    // Gentle 440Hz + 660Hz test tone simulating INMP441 ambient voice
    const v = Math.round(
      Math.sin((2 * Math.PI * 440 * synthPhase) / 16000) * 2800 +
        Math.sin((2 * Math.PI * 660 * synthPhase) / 16000) * 1400,
    );
    pcm.writeInt16LE(v, i * 2);
    synthPhase = (synthPhase + 1) % 16000;
  }
  for (const c of audioClients) {
    c.sendBinary(pcm);
    audioUplinkFrames++;
  }
}, 20);

// ---- Control HTTP + WebSocket Server (Port 80 / 8080) ----
const ctrlServer = http.createServer(async (req, res) => {
  const urlObj = new URL(req.url ?? "/", `http://${req.headers.host ?? "127.0.0.1"}`);
  const p = urlObj.pathname;
  const method = req.method ?? "GET";

  if (method === "GET" && p === "/") {
    const html = fs.readFileSync(WEB_INDEX, "utf8");
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    res.end(html);
    return;
  }

  if (method === "GET" && p === "/health") {
    sendJson(res, 200, { ok: true, service: "guild-doorbell-simulator" });
    return;
  }

  if (method === "GET" && p === "/api/status") {
    sendJson(res, 200, {
      board: "AI-Thinker ESP32-CAM (Simulator)",
      uptime_s: Math.floor((Date.now() - startedAt) / 1000),
      free_heap: 184320,
      camera_ready: true,
      io_expander_ready: true,
      intercom_active: audioClients.size > 0,
      led_pattern: ledPattern,
      wifi: wifiState,
      sd: {
        mounted: true,
        total_mb: 15200,
        free_mb: Math.max(0, 15200 - Math.ceil(records.reduce((a, r) => a + r.bytes, 0) / 1048576)),
        events: records.length,
      },
      stream_port: STREAM_PORT,
      audio_stats: { uplink_frames: audioUplinkFrames, downlink_frames: audioDownlinkFrames },
    });
    return;
  }

  if (method === "POST" && p === "/api/capture") {
    const rec = createVisitorEvent("manual", "Web panel capture");
    sendJson(res, 200, rec);
    return;
  }

  if (method === "POST" && p === "/api/chime") {
    setLedTemporary("ring", 2800);
    sendJson(res, 200, { ok: true });
    return;
  }

  if (method === "GET" && p === "/api/events") {
    const newestFirst = [...records].reverse().slice(0, 32);
    sendJson(res, 200, { events: newestFirst });
    return;
  }

  const photoMatch = /^\/api\/events\/([^/]+)\/photo$/.exec(p);
  if (method === "GET" && photoMatch) {
    const id = decodeURIComponent(photoMatch[1]);
    if (!isSafeId(id)) {
      sendJson(res, 400, { error: "invalid_id" });
      return;
    }
    const imgPath = path.join(EVENTS_DIR, `evt_${id}.jpg`);
    if (!fs.existsSync(imgPath)) {
      sendJson(res, 404, { error: "not_found" });
      return;
    }
    const buf = fs.readFileSync(imgPath);
    res.writeHead(200, {
      "Content-Type": "image/jpeg",
      "Content-Length": buf.length,
      "Cache-Control": "max-age=86400",
    });
    res.end(buf);
    return;
  }

  const delMatch = /^\/api\/events\/([^/]+)$/.exec(p);
  if (method === "DELETE" && delMatch) {
    const id = decodeURIComponent(delMatch[1]);
    if (!isSafeId(id)) {
      sendJson(res, 400, { error: "invalid_id" });
      return;
    }
    const idx = records.findIndex((r) => r.id === id);
    if (idx < 0) {
      sendJson(res, 404, { error: "not_found" });
      return;
    }
    const [removed] = records.splice(idx, 1);
    const imgPath = path.join(EVENTS_DIR, removed.file);
    if (fs.existsSync(imgPath)) fs.unlinkSync(imgPath);
    saveIndex();
    sendJson(res, 200, { ok: true });
    return;
  }

  if (method === "GET" && p === "/api/settings") {
    sendJson(res, 200, {
      ...settings,
      notify: {
        ...settings.notify,
        auth_token: settings.notify.auth_token ? "********" : "",
      },
    });
    return;
  }

  if (method === "POST" && p === "/api/settings") {
    const body = await readJsonBody(req);
    if (!body) {
      sendJson(res, 400, { error: "invalid_json" });
      return;
    }
    if (typeof body.pir_enabled === "boolean") settings.pir_enabled = body.pir_enabled;
    if (typeof body.pir_cooldown_s === "number") {
      settings.pir_cooldown_s = Math.max(3, Math.min(300, Math.round(body.pir_cooldown_s)));
    }
    if (typeof body.flash_pct === "number") settings.flash_pct = Math.max(0, Math.min(100, body.flash_pct));
    if (typeof body.led_brightness === "number") {
      settings.led_brightness = Math.max(0, Math.min(255, body.led_brightness));
    }
    if (typeof body.speaker_volume === "number") {
      settings.speaker_volume = Math.max(0, Math.min(100, body.speaker_volume));
    }
    if (typeof body.intercom_half_duplex === "boolean") settings.intercom_half_duplex = body.intercom_half_duplex;

    if (body.notify && typeof body.notify === "object") {
      const n = body.notify as Record<string, unknown>;
      if (typeof n.provider === "string") settings.notify.provider = n.provider as NotifyConfig["provider"];
      if (typeof n.endpoint_url === "string") settings.notify.endpoint_url = n.endpoint_url;
      if (typeof n.chat_id === "string") settings.notify.chat_id = n.chat_id;
      if (typeof n.auth_token === "string" && n.auth_token !== "********") {
        settings.notify.auth_token = n.auth_token;
      }
      if (typeof n.device_name === "string") settings.notify.device_name = n.device_name;
      if (typeof n.notify_on_button === "boolean") settings.notify.notify_on_button = n.notify_on_button;
      if (typeof n.notify_on_pir === "boolean") settings.notify.notify_on_pir = n.notify_on_pir;
    }
    sendJson(res, 200, { ok: true });
    return;
  }

  if (method === "GET" && p === "/api/wifi/scan") {
    sendJson(res, 200, {
      networks: [
        { ssid: "MakerGuild-2.4G", rssi: -48, authmode: 3 },
        { ssid: "Studio-IoT-LAN", rssi: -63, authmode: 3 },
        { ssid: "Porch-Mesh-Node", rssi: -71, authmode: 3 },
        { ssid: "Guest-Open", rssi: -79, authmode: 0 },
      ],
    });
    return;
  }

  if (method === "POST" && p === "/api/wifi/config") {
    const body = await readJsonBody(req);
    if (!body || typeof body.ssid !== "string" || !body.ssid.trim()) {
      sendJson(res, 400, { error: "missing_ssid" });
      return;
    }
    wifiState = { ...wifiState, mode: "sta", ssid: body.ssid.trim(), ip: "127.0.0.1", rssi: -50 };
    ledPattern = "idle";
    sendJson(res, 200, { ok: true, reconnecting: true });
    return;
  }

  if (method === "POST" && p === "/api/wifi/reset") {
    wifiState = { ...wifiState, mode: "ap", ssid: "", ip: "192.168.4.1", rssi: 0 };
    ledPattern = "provisioning";
    sendJson(res, 200, { ok: true, mode: "ap" });
    return;
  }

  // Simulator hardware-injection hooks for automated E2E tests
  if (method === "POST" && p === "/api/sim/button") {
    setLedTemporary("ring", 3000);
    const rec = createVisitorEvent("button", "Hardware button pressed");
    sendJson(res, 200, rec);
    return;
  }

  if (method === "POST" && p === "/api/sim/pir") {
    const now = Math.floor(Date.now() / 1000);
    if (!settings.pir_enabled) {
      sendJson(res, 200, { triggered: false, reason: "pir_disabled" });
      return;
    }
    if (now - lastPirTs < settings.pir_cooldown_s) {
      sendJson(res, 200, { triggered: false, reason: "cooldown" });
      return;
    }
    lastPirTs = now;
    setLedTemporary("motion", 2000);
    const rec = createVisitorEvent("pir", "AM312 PIR motion detected");
    sendJson(res, 200, { triggered: true, event: rec });
    return;
  }

  sendJson(res, 404, { error: "not_found" });
});

ctrlServer.on("upgrade", (req, socket) => {
  const urlObj = new URL(req.url ?? "/", `http://${req.headers.host ?? "127.0.0.1"}`);
  if (urlObj.pathname === "/ws/events") {
    const client = upgradeWebSocket(req, socket);
    if (!client) return;
    eventClients.add(client);
    client.onClose = () => eventClients.delete(client);
    return;
  }
  if (urlObj.pathname === "/ws/audio") {
    const client = upgradeWebSocket(req, socket);
    if (!client) return;
    audioClients.add(client);
    ledPattern = "intercom";
    client.onFrame = (opcode, payload) => {
      if (opcode === 0x2) {
        audioDownlinkFrames++;
      } else if (opcode === 0x1) {
        try {
          const msg = JSON.parse(payload.toString("utf8")) as { cmd?: string; active?: boolean };
          if (msg.cmd === "ptt") pttSpeaking = Boolean(msg.active);
          if (msg.cmd === "stop") client.close();
        } catch {
          // ignore malformed control JSON
        }
      }
    };
    client.onClose = () => {
      audioClients.delete(client);
      if (audioClients.size === 0) {
        pttSpeaking = false;
        ledPattern = wifiState.mode === "ap" ? "provisioning" : "idle";
      }
    };
    return;
  }
  socket.destroy();
});

// ---- Dedicated Port 81 / 8081: MJPEG Stream Server ----
const streamServer = http.createServer((req, res) => {
  const urlObj = new URL(req.url ?? "/", `http://${req.headers.host ?? "127.0.0.1"}`);
  if (urlObj.pathname !== "/stream") {
    res.writeHead(404);
    res.end("Not Found");
    return;
  }
  res.writeHead(200, {
    "Content-Type": "multipart/x-mixed-replace;boundary=frame",
    "Cache-Control": "no-cache",
    "Access-Control-Allow-Origin": "*",
    "X-Framerate": "10",
  });

  const cycle = [frames.idle, frames.idle, frames.button, frames.idle, frames.pir];
  let idx = 0;
  const sendNext = () => {
    const buf = cycle[idx % cycle.length];
    idx++;
    res.write(`\r\n--frame\r\nContent-Type: image/jpeg\r\nContent-Length: ${buf.length}\r\n\r\n`);
    res.write(buf);
  };
  sendNext();
  const timer = setInterval(sendNext, 200);
  req.on("close", () => clearInterval(timer));
});

ctrlServer.listen(HTTP_PORT, "127.0.0.1", () => {
  console.log(`[simulator] Control/UI/WS listening on http://127.0.0.1:${HTTP_PORT}`);
});
streamServer.listen(STREAM_PORT, "127.0.0.1", () => {
  console.log(`[simulator] MJPEG stream listening on http://127.0.0.1:${STREAM_PORT}/stream`);
});

function shutdown(): void {
  clearInterval(audioInterval);
  ctrlServer.close();
  streamServer.close();
  process.exit(0);
}
process.on("SIGTERM", shutdown);
process.on("SIGINT", shutdown);
