import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import { existsSync, readFileSync } from "node:fs";
import { dirname, extname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export interface QuoteItem {
  hour: number;
  minute: number;
  time_phrase: string;
  quote: string;
  title: string;
  author: string;
  year?: number;
  source?: string;
}

export interface QuotePack {
  pack_id: string;
  pack_name: string;
  lang: "en" | "zh";
  builtin: boolean;
  enabled: boolean;
  quotes: QuoteItem[];
}

interface DeviceState {
  wifi: {
    ssid: string;
    connected: boolean;
    ntp_server: string;
    timezone: string;
    last_sync_iso: string;
  };
  settings: {
    lang: "en" | "zh";
    font_size: "small" | "medium" | "large";
    full_refresh_every: number;
    quiet_hours_enabled: boolean;
    quiet_start_hour: number;
    quiet_end_hour: number;
  };
  battery_mv: number;
  battery_pct: number;
  refresh_count: number;
  preview_hour: number;
  preview_minute: number;
}

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(__dirname, "..", "..");
const WEB_DIR = resolve(__dirname, "web");
const SRC_WEB_DIR = resolve(REPO_ROOT, "portal", "src", "web");

function loadBuiltinPack(file: string, lang: "en" | "zh"): QuotePack {
  const raw = JSON.parse(readFileSync(join(REPO_ROOT, "data", file), "utf-8"));
  return {
    pack_id: raw.pack_id,
    pack_name: raw.pack_name,
    lang,
    builtin: true,
    enabled: true,
    quotes: raw.quotes,
  };
}

const packs: QuotePack[] = [
  loadBuiltinPack("quotes_curated_en.json", "en"),
  loadBuiltinPack("quotes_curated_zh.json", "zh"),
];

const state: DeviceState = {
  wifi: {
    ssid: "QuoteClock-Setup",
    connected: false,
    ntp_server: "pool.ntp.org",
    timezone: "CST-8",
    last_sync_iso: "2026-12-31T12:00:00Z",
  },
  settings: {
    lang: "en",
    font_size: "large",
    full_refresh_every: 60,
    quiet_hours_enabled: true,
    quiet_start_hour: 0,
    quiet_end_hour: 6,
  },
  battery_mv: 4040,
  battery_pct: 86,
  refresh_count: 1,
  preview_hour: 12,
  preview_minute: 0,
};

function circularDist(a: number, b: number): number {
  const d = Math.abs(a - b);
  return Math.min(d, 1440 - d);
}

function estimateDays(quiet: boolean): number {
  const usable = 2000 * 0.85;
  const activeFrac = quiet ? 18 / 24 : 1;
  const avgMa = 0.06 + activeFrac * (2.017 + 0.049) + 0.008;
  return Math.round((usable / avgMa / 24) * 10) / 10;
}

function resolveQuote(lang: "en" | "zh", hour: number, minute: number): {
  quote: QuoteItem;
  pack_id: string;
  pack_name: string;
  match_type: "custom_exact" | "exact" | "nearest";
} {
  const mod = hour * 60 + minute;

  // 1. Custom enabled packs take priority on exact minute match (or matching lang)
  for (const pk of packs) {
    if (!pk.builtin && pk.enabled) {
      const exact = pk.quotes.find((q) => q.hour === hour && q.minute === minute);
      if (exact) {
        return { quote: exact, pack_id: pk.pack_id, pack_name: pk.pack_name, match_type: "custom_exact" };
      }
    }
  }

  // 2. Built-in corpus matching language
  const builtin = packs.find((pk) => pk.builtin && pk.lang === lang) ?? packs[0];
  let best = builtin.quotes[0];
  let bestDist = 9999;
  for (const q of builtin.quotes) {
    const dist = circularDist(mod, q.hour * 60 + q.minute);
    if (dist < bestDist) {
      bestDist = dist;
      best = q;
    }
  }
  return {
    quote: best,
    pack_id: builtin.pack_id,
    pack_name: builtin.pack_name,
    match_type: bestDist === 0 ? "exact" : "nearest",
  };
}

function validateUploadPack(body: unknown): { ok: true; pack: QuotePack } | { ok: false; error: string } {
  if (!body || typeof body !== "object") return { ok: false, error: "Payload must be a JSON object" };
  const obj = body as Record<string, unknown>;
  const packName = typeof obj.pack_name === "string" ? obj.pack_name.trim() : "";
  if (packName.length < 2 || packName.length > 80) {
    return { ok: false, error: "pack_name must be 2-80 characters" };
  }
  const lang = obj.lang === "zh" ? "zh" : "en";
  if (!Array.isArray(obj.quotes) || obj.quotes.length === 0) {
    return { ok: false, error: "quotes must be a non-empty array" };
  }
  if (obj.quotes.length > 1440) {
    return { ok: false, error: "Maximum 1440 quotes per pack" };
  }
  const cleaned: QuoteItem[] = [];
  for (let i = 0; i < obj.quotes.length; i++) {
    const q = obj.quotes[i] as Record<string, unknown>;
    const h = Number(q?.hour);
    const m = Number(q?.minute);
    if (!Number.isInteger(h) || h < 0 || h > 23 || !Number.isInteger(m) || m < 0 || m > 59) {
      return { ok: false, error: `Quote #${i + 1}: invalid hour/minute` };
    }
    const text = typeof q?.quote === "string" ? q.quote.trim() : "";
    const tp = typeof q?.time_phrase === "string" ? q.time_phrase.trim() : "";
    const title = typeof q?.title === "string" ? q.title.trim() : "Custom Pack";
    const author = typeof q?.author === "string" ? q.author.trim() : "User";
    if (text.length < 4 || text.length > 360) {
      return { ok: false, error: `Quote #${i + 1}: quote length must be 4-360 chars` };
    }
    if (tp && !text.toLowerCase().includes(tp.toLowerCase())) {
      return { ok: false, error: `Quote #${i + 1}: time_phrase "${tp}" must appear verbatim inside quote` };
    }
    cleaned.push({ hour: h, minute: m, time_phrase: tp, quote: text, title, author });
  }
  const rawId = typeof obj.pack_id === "string" && obj.pack_id.trim()
    ? obj.pack_id.trim().replace(/[^a-zA-Z0-9_-]/g, "-")
    : `custom-${Date.now()}`;
  if (rawId.startsWith("builtin-")) {
    return { ok: false, error: "Custom pack_id cannot start with builtin-" };
  }
  return {
    ok: true,
    pack: { pack_id: rawId, pack_name: packName, lang, builtin: false, enabled: true, quotes: cleaned },
  };
}

function sendJson(res: ServerResponse, status: number, payload: unknown): void {
  const body = JSON.stringify(payload);
  res.writeHead(status, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
  });
  res.end(body);
}

function readBody(req: IncomingMessage, maxBytes = 262144): Promise<string> {
  return new Promise((resolveBody, reject) => {
    const chunks: Uint8Array[] = [];
    let total = 0;
    req.on("data", (chunk: Uint8Array) => {
      total += chunk.length;
      if (total > maxBytes) {
        reject(new Error("Payload too large (max 256 KB)"));
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => resolveBody(Buffer.concat(chunks).toString("utf-8")));
    req.on("error", reject);
  });
}

function serveStatic(pathname: string, res: ServerResponse): boolean {
  const clean = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
  if (clean.includes("..")) return false;
  const candidates = [join(WEB_DIR, clean), join(SRC_WEB_DIR, clean)];
  for (const fp of candidates) {
    if (existsSync(fp)) {
      const ext = extname(fp);
      const mime: Record<string, string> = {
        ".html": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".json": "application/json; charset=utf-8",
      };
      res.writeHead(200, { "Content-Type": mime[ext] ?? "application/octet-stream" });
      res.end(readFileSync(fp));
      return true;
    }
  }
  return false;
}

const server = createServer(async (req, res) => {
  const urlObj = new URL(req.url ?? "/", "http://127.0.0.1");
  const { pathname, searchParams } = urlObj;
  const method = req.method ?? "GET";

  // Captive portal probe redirects
  if (pathname === "/generate_204" || pathname === "/hotspot-detect.html" || pathname === "/connecttest.txt") {
    res.writeHead(302, { Location: "/" });
    res.end();
    return;
  }

  if (pathname === "/health" && method === "GET") {
    sendJson(res, 200, { ok: true, service: "quoteclock-portal" });
    return;
  }

  if (pathname === "/api/status" && method === "GET") {
    const resolved = resolveQuote(state.settings.lang, state.preview_hour, state.preview_minute);
    sendJson(res, 200, {
      device: "QuoteClock",
      firmware: "2.0.0",
      hardware: "ESP32-C3-MINI-1 + 4.2in EPD + DS3231SN",
      wifi: state.wifi,
      settings: state.settings,
      battery_mv: state.battery_mv,
      battery_pct: state.battery_pct,
      estimated_days: estimateDays(state.settings.quiet_hours_enabled),
      refresh_count: state.refresh_count,
      preview_time: { hour: state.preview_hour, minute: state.preview_minute },
      current_quote: resolved,
    });
    return;
  }

  if (pathname === "/api/wifi/scan" && method === "GET") {
    sendJson(res, 200, {
      networks: [
        { ssid: "Studio_2.4G", rssi: -48, auth: "WPA2-PSK" },
        { ssid: "Library_Guest", rssi: -64, auth: "WPA2-PSK" },
        { ssid: "Home_Mesh_IoT", rssi: -71, auth: "WPA2/WPA3" },
      ],
    });
    return;
  }

  if (pathname === "/api/wifi/config" && method === "POST") {
    try {
      const data = JSON.parse(await readBody(req));
      const ssid = typeof data.ssid === "string" ? data.ssid.trim() : "";
      if (!ssid || ssid.length > 32) {
        sendJson(res, 400, { ok: false, error: "SSID is required (1-32 chars)" });
        return;
      }
      state.wifi.ssid = ssid;
      state.wifi.connected = true;
      state.wifi.ntp_server = typeof data.ntp_server === "string" && data.ntp_server.trim() ? data.ntp_server.trim() : "pool.ntp.org";
      state.wifi.timezone = typeof data.timezone === "string" && data.timezone.trim() ? data.timezone.trim() : "CST-8";
      state.wifi.last_sync_iso = new Date().toISOString();
      sendJson(res, 200, { ok: true, wifi: state.wifi });
    } catch (err) {
      sendJson(res, 400, { ok: false, error: (err as Error).message });
    }
    return;
  }

  if (pathname === "/api/settings" && (method === "GET" || method === "POST")) {
    if (method === "GET") {
      sendJson(res, 200, { settings: state.settings, estimated_days: estimateDays(state.settings.quiet_hours_enabled) });
      return;
    }
    try {
      const data = JSON.parse(await readBody(req));
      if (data.lang === "en" || data.lang === "zh") state.settings.lang = data.lang;
      if (data.font_size === "small" || data.font_size === "medium" || data.font_size === "large") {
        state.settings.font_size = data.font_size;
      }
      if (typeof data.quiet_hours_enabled === "boolean") {
        state.settings.quiet_hours_enabled = data.quiet_hours_enabled;
      }
      if (Number.isInteger(data.full_refresh_every) && data.full_refresh_every >= 10 && data.full_refresh_every <= 240) {
        state.settings.full_refresh_every = data.full_refresh_every;
      }
      sendJson(res, 200, { ok: true, settings: state.settings, estimated_days: estimateDays(state.settings.quiet_hours_enabled) });
    } catch (err) {
      sendJson(res, 400, { ok: false, error: (err as Error).message });
    }
    return;
  }

  if (pathname === "/api/quotes/packs" && method === "GET") {
    sendJson(res, 200, {
      packs: packs.map((p) => ({
        pack_id: p.pack_id,
        pack_name: p.pack_name,
        lang: p.lang,
        builtin: p.builtin,
        enabled: p.enabled,
        quote_count: p.quotes.length,
        sample_times: p.quotes.slice(0, 4).map((q) => `${String(q.hour).padStart(2, "0")}:${String(q.minute).padStart(2, "0")}`),
      })),
    });
    return;
  }

  if (pathname === "/api/quotes/sample" && method === "GET") {
    const sample = JSON.parse(readFileSync(join(REPO_ROOT, "data", "sample_custom_pack.json"), "utf-8"));
    sendJson(res, 200, sample);
    return;
  }

  if (pathname === "/api/quotes/upload" && method === "POST") {
    try {
      const parsed = JSON.parse(await readBody(req));
      const resVal = validateUploadPack(parsed);
      if (!resVal.ok) {
        sendJson(res, 400, resVal);
        return;
      }
      const existingIdx = packs.findIndex((p) => p.pack_id === resVal.pack.pack_id);
      if (existingIdx >= 0) {
        packs[existingIdx] = resVal.pack;
      } else {
        packs.push(resVal.pack);
      }
      sendJson(res, 200, { ok: true, pack_id: resVal.pack.pack_id, quote_count: resVal.pack.quotes.length });
    } catch (err) {
      sendJson(res, 400, { ok: false, error: `Invalid JSON: ${(err as Error).message}` });
    }
    return;
  }

  if (pathname.startsWith("/api/quotes/packs/") && method === "DELETE") {
    const id = decodeURIComponent(pathname.slice("/api/quotes/packs/".length));
    const idx = packs.findIndex((p) => p.pack_id === id);
    if (idx < 0) {
      sendJson(res, 404, { ok: false, error: "Pack not found" });
      return;
    }
    if (packs[idx].builtin) {
      sendJson(res, 400, { ok: false, error: "Cannot delete built-in Public Domain pack" });
      return;
    }
    packs.splice(idx, 1);
    sendJson(res, 200, { ok: true, deleted: id });
    return;
  }

  if (pathname === "/api/quotes/preview" && method === "GET") {
    const h = Math.max(0, Math.min(23, Number(searchParams.get("hour") ?? state.preview_hour)));
    const m = Math.max(0, Math.min(59, Number(searchParams.get("minute") ?? state.preview_minute)));
    const lang = searchParams.get("lang") === "zh" ? "zh" : "en";
    state.preview_hour = h;
    state.preview_minute = m;
    const resolved = resolveQuote(lang, h, m);
    sendJson(res, 200, { hour: h, minute: m, lang, font_size: state.settings.font_size, ...resolved });
    return;
  }

  if (pathname === "/api/refresh" && method === "POST") {
    state.refresh_count += 1;
    sendJson(res, 200, { ok: true, refresh_count: state.refresh_count, mode: "full_refresh" });
    return;
  }

  if (method === "GET" && serveStatic(pathname, res)) {
    return;
  }

  sendJson(res, 404, { ok: false, error: "Not found" });
});

const PORT = Number(process.env.PORT ?? 3456);
server.listen(PORT, "127.0.0.1", () => {
  console.log(`QuoteClock Captive Portal listening on http://127.0.0.1:${PORT}`);
});
