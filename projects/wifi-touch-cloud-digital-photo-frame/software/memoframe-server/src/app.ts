import crypto from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import express, { type NextFunction, type Request, type Response } from "express";
import multer from "multer";
import QRCode from "qrcode";
import { WebSocket, WebSocketServer } from "ws";
import { MemoFrameDB } from "./db.js";
import { processAndSaveImage, safeDeleteMediaFile } from "./imageProcessor.js";
import { evaluateDeviceState } from "./lighting.js";
import { seedDemoPhotosIfEmpty } from "./seed.js";
import type { DeviceState, FrameConfig, PhotoRecord, WsEnvelope, WsRole } from "./types.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = path.resolve(__dirname, "..", "public");

export interface AppOptions {
  dataDir: string;
  publicBaseUrl?: string;
  uploadToken?: string;
  emailWebhookSecret?: string;
  seedDemo?: boolean;
  clock?: () => Date;
}

export interface MemoFrameApp {
  app: express.Express;
  server: http.Server;
  db: MemoFrameDB;
  mediaDir: string;
  getDeviceState: () => DeviceState;
  close: () => Promise<void>;
}

interface TaggedSocket extends WebSocket {
  role: WsRole;
}

function sanitizeText(raw: unknown, maxLen: number, fallback = ""): string {
  if (typeof raw !== "string") return fallback;
  const cleaned = raw.replace(/[\u0000-\u001F\u007F]/g, " ").trim();
  if (!cleaned) return fallback;
  return cleaned.slice(0, maxLen);
}

function verifyWebhookHmac(rawBody: Buffer, signatureHeader: string | undefined, secret: string): boolean {
  if (!signatureHeader) return false;
  const normalized = signatureHeader.replace(/^sha256=/i, "").trim().toLowerCase();
  if (!/^[a-f0-9]{64}$/.test(normalized)) return false;
  const expected = crypto.createHmac("sha256", secret).update(rawBody).digest("hex");
  const a = Buffer.from(normalized, "hex");
  const b = Buffer.from(expected, "hex");
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}

function extractSenderFromEmail(fromField: string): string {
  const cleaned = sanitizeText(fromField, 120, "家人邮件");
  const nameMatch = /^"?([^"<]+)"?\s*</.exec(cleaned);
  if (nameMatch?.[1]) return sanitizeText(nameMatch[1], 32, "家人邮件");
  const local = cleaned.split("@")[0];
  return sanitizeText(local, 32, "家人邮件");
}

function serializePhoto(photo: PhotoRecord) {
  return {
    ...photo,
    url: `/media/${photo.filename}`,
    thumbUrl: `/media/${photo.thumbFilename}`,
  };
}

export async function createMemoFrameApp(options: AppOptions): Promise<MemoFrameApp> {
  const dataDir = path.resolve(options.dataDir);
  const mediaDir = path.join(dataDir, "media");
  const dbPath = path.join(dataDir, "memoframe.db");
  fs.mkdirSync(mediaDir, { recursive: true });

  const db = new MemoFrameDB(dbPath, options.uploadToken);
  if (options.seedDemo !== false) {
    await seedDemoPhotosIfEmpty(db, mediaDir);
  }

  const nowFn = options.clock ?? (() => new Date());
  let currentLux = 120;
  let deviceState: DeviceState = evaluateDeviceState(currentLux, db.getConfig(), false, nowFn());

  const app = express();
  const server = http.createServer(app);
  const wss = new WebSocketServer({ server, path: "/ws" });

  // Capture raw request body for optional HMAC webhook signature verification
  app.use(
    express.json({
      limit: "25mb",
      verify: (req, _res, buf) => {
        (req as Request & { rawBody?: Buffer }).rawBody = buf;
      },
    }),
  );

  // Basic security headers
  app.use((_req, res, next) => {
    res.setHeader("X-Content-Type-Options", "nosniff");
    res.setHeader("Referrer-Policy", "same-origin");
    next();
  });

  const upload = multer({
    storage: multer.memoryStorage(),
    limits: { fileSize: 20 * 1024 * 1024, files: 5 },
  });

  function broadcast(envelope: WsEnvelope, filterRole?: WsRole): void {
    const serialized = JSON.stringify(envelope);
    for (const client of wss.clients) {
      const tagged = client as TaggedSocket;
      if (tagged.readyState !== WebSocket.OPEN) continue;
      if (filterRole && tagged.role !== filterRole) continue;
      tagged.send(serialized);
    }
  }

  function refreshDeviceState(luxOverride?: number): DeviceState {
    if (typeof luxOverride === "number" && Number.isFinite(luxOverride)) {
      currentLux = Math.max(0, luxOverride);
    }
    const config = db.getConfig();
    deviceState = evaluateDeviceState(currentLux, config, deviceState.isDarkSleep, nowFn());
    return deviceState;
  }

  function buildUploadUrl(req: Request, config: FrameConfig): string {
    const base =
      options.publicBaseUrl?.replace(/\/$/, "") ||
      `${req.protocol}://${req.get("host") || "127.0.0.1:3000"}`;
    const tokenPart = config.uploadToken ? `?token=${encodeURIComponent(config.uploadToken)}` : "";
    return `${base}/upload${tokenPart}`;
  }

  // WebSocket lifecycle
  wss.on("connection", (ws, req) => {
    const tagged = ws as TaggedSocket;
    const url = new URL(req.url || "/ws", "http://127.0.0.1");
    const roleParam = url.searchParams.get("role");
    tagged.role =
      roleParam === "kiosk" || roleParam === "uploader" || roleParam === "admin"
        ? roleParam
        : "kiosk";

    const initEnvelope: WsEnvelope = {
      type: "init",
      payload: {
        role: tagged.role,
        config: db.getConfig(),
        device: refreshDeviceState(),
        photos: db.listPhotos({ limit: 100 }).map(serializePhoto),
      },
    };
    tagged.send(JSON.stringify(initEnvelope));
  });

  // Periodic schedule check every 30s so scheduled night sleep triggers automatically
  const scheduleTimer = setInterval(() => {
    const prevSleep = deviceState.isSleeping;
    const prevReason = deviceState.sleepReason;
    const next = refreshDeviceState();
    if (next.isSleeping !== prevSleep || next.sleepReason !== prevReason) {
      broadcast({ type: "device:state", payload: next });
    }
  }, 30_000);
  scheduleTimer.unref();

  // --- Health ---
  app.get("/health", (_req, res) => {
    const roleCounts = { kiosk: 0, uploader: 0, admin: 0 };
    for (const c of wss.clients) {
      const role = (c as TaggedSocket).role;
      if (role in roleCounts) roleCounts[role] += 1;
    }
    res.json({
      ok: db.ping(),
      service: "memoframe-server",
      photos: db.countPhotos(),
      clients: roleCounts,
      device: refreshDeviceState(),
    });
  });

  // --- Config & QR ---
  app.get("/api/config", async (req, res) => {
    const config = db.getConfig();
    const uploadUrl = buildUploadUrl(req, config);
    const qrDataUrl = await QRCode.toDataURL(uploadUrl, {
      margin: 2,
      width: 280,
      color: { dark: "#22332B", light: "#FAF6EE" },
    });
    res.json({
      config,
      uploadUrl,
      qrDataUrl,
      device: refreshDeviceState(),
    });
  });

  app.patch("/api/config", (req, res) => {
    const body = req.body as Partial<FrameConfig>;
    const allowed: Partial<FrameConfig> = {};
    if (typeof body.frameName === "string") allowed.frameName = sanitizeText(body.frameName, 40, "客厅的 MemoFrame");
    if (typeof body.slideIntervalSec === "number") allowed.slideIntervalSec = body.slideIntervalSec;
    if (typeof body.kenBurnsEnabled === "boolean") allowed.kenBurnsEnabled = body.kenBurnsEnabled;
    if (typeof body.showClock === "boolean") allowed.showClock = body.showClock;
    if (typeof body.weatherLabel === "string") allowed.weatherLabel = sanitizeText(body.weatherLabel, 48, "");
    if (typeof body.nightSleepEnabled === "boolean") allowed.nightSleepEnabled = body.nightSleepEnabled;
    if (typeof body.nightStart === "string" && /^\d{1,2}:\d{2}$/.test(body.nightStart)) {
      allowed.nightStart = body.nightStart;
    }
    if (typeof body.nightEnd === "string" && /^\d{1,2}:\d{2}$/.test(body.nightEnd)) {
      allowed.nightEnd = body.nightEnd;
    }
    if (typeof body.autoBrightnessEnabled === "boolean") {
      allowed.autoBrightnessEnabled = body.autoBrightnessEnabled;
    }
    if (typeof body.luxSleepThreshold === "number") allowed.luxSleepThreshold = body.luxSleepThreshold;

    const updated = db.updateConfig(allowed);
    const nextDevice = refreshDeviceState();
    broadcast({ type: "config:updated", payload: updated });
    broadcast({ type: "device:state", payload: nextDevice });
    res.json({ config: updated, device: nextDevice });
  });

  // --- Photos CRUD ---
  app.get("/api/photos", (req, res) => {
    const favoriteOnly = req.query.favorite === "1" || req.query.favorite === "true";
    const limit = Number(req.query.limit ?? 100);
    const list = db.listPhotos({ favoriteOnly, limit: Number.isFinite(limit) ? limit : 100 });
    res.json({ photos: list.map(serializePhoto) });
  });

  app.post("/api/photos", upload.single("photo"), async (req, res) => {
    const config = db.getConfig();
    const providedToken = sanitizeText(
      req.body?.token ?? req.query.token ?? req.get("x-memoframe-token"),
      64,
    );
    if (config.uploadToken && providedToken && providedToken !== config.uploadToken) {
      res.status(403).json({ error: "邀请码无效，请重新扫描客厅相框上的二维码" });
      return;
    }
    if (!req.file) {
      res.status(400).json({ error: "请选择一张照片后再发送" });
      return;
    }

    const senderName = sanitizeText(req.body?.senderName, 32, "家人");
    const caption = sanitizeText(req.body?.caption, 140, "");

    try {
      const processed = await processAndSaveImage(req.file.buffer, mediaDir);
      const record = db.insertPhoto({
        ...processed,
        senderName,
        caption,
        source: "web",
      });
      const serialized = serializePhoto(record);
      broadcast({ type: "photo:new", payload: serialized });
      res.status(201).json({ photo: serialized });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "图像处理失败";
      res.status(400).json({ error: msg });
    }
  });

  app.post("/api/photos/:id/react", (req, res) => {
    const deviceLabel = sanitizeText(req.body?.deviceLabel, 40, db.getConfig().frameName);
    const updated = db.addHeartReaction(req.params.id, deviceLabel);
    if (!updated) {
      res.status(404).json({ error: "照片不存在" });
      return;
    }
    const serialized = serializePhoto(updated);
    const payload = {
      photo: serialized,
      deviceLabel,
      message: `${deviceLabel} 已收到并点亮爱心 ❤️`,
      reactedAt: updated.lastHeartedAt,
    };
    broadcast({ type: "photo:heart", payload });
    res.json(payload);
  });

  app.patch("/api/photos/:id/favorite", (req, res) => {
    const desired =
      typeof req.body?.isFavorite === "boolean" ? req.body.isFavorite : undefined;
    const updated = db.toggleFavorite(req.params.id, desired);
    if (!updated) {
      res.status(404).json({ error: "照片不存在" });
      return;
    }
    const serialized = serializePhoto(updated);
    broadcast({ type: "photo:updated", payload: serialized });
    res.json({ photo: serialized });
  });

  app.delete("/api/photos/:id", (req, res) => {
    const deleted = db.deletePhoto(req.params.id);
    if (!deleted) {
      res.status(404).json({ error: "照片不存在" });
      return;
    }
    safeDeleteMediaFile(mediaDir, deleted.filename);
    safeDeleteMediaFile(mediaDir, deleted.thumbFilename);
    broadcast({ type: "photo:deleted", payload: { id: deleted.id } });
    res.json({ ok: true, id: deleted.id });
  });

  // --- Email-to-Frame Ingestion Webhook (JSON base64 or multipart) ---
  app.post("/api/webhooks/email", upload.array("attachments", 5), async (req, res) => {
    if (options.emailWebhookSecret) {
      const rawBody = (req as Request & { rawBody?: Buffer }).rawBody ?? Buffer.alloc(0);
      const sig = req.get("x-memoframe-signature");
      if (!verifyWebhookHmac(rawBody, sig, options.emailWebhookSecret)) {
        res.status(401).json({ error: "Invalid webhook HMAC signature" });
        return;
      }
    }

    const fromField = sanitizeText(req.body?.from ?? req.body?.sender, 120, "family@local");
    const subject = sanitizeText(req.body?.subject ?? req.body?.text, 140, "");
    const senderName = extractSenderFromEmail(fromField);

    const buffers: Buffer[] = [];
    const uploadedFiles = req.files as Express.Multer.File[] | undefined;
    if (Array.isArray(uploadedFiles)) {
      for (const f of uploadedFiles) {
        if (f.buffer?.length) buffers.push(f.buffer);
      }
    }

    const jsonAttachments = req.body?.attachments;
    if (Array.isArray(jsonAttachments)) {
      for (const att of jsonAttachments.slice(0, 5)) {
        if (typeof att?.contentBase64 === "string" && att.contentBase64.length > 0) {
          const cleanB64 = att.contentBase64.replace(/^data:[^;]+;base64,/, "");
          buffers.push(Buffer.from(cleanB64, "base64"));
        }
      }
    }

    if (buffers.length === 0) {
      res.status(400).json({ error: "邮件中未检测到有效的图片附件" });
      return;
    }

    const ingested = [];
    const rejected: string[] = [];
    for (const buf of buffers) {
      try {
        const processed = await processAndSaveImage(buf, mediaDir);
        const record = db.insertPhoto({
          ...processed,
          senderName,
          caption: subject || "通过家庭邮箱发来一张新照片",
          source: "email",
        });
        const serialized = serializePhoto(record);
        broadcast({ type: "photo:new", payload: serialized });
        ingested.push(serialized);
      } catch (err) {
        rejected.push(err instanceof Error ? err.message : "Invalid attachment");
      }
    }

    if (ingested.length === 0) {
      res.status(400).json({ error: "所有附件均未通过图片安全校验", rejected });
      return;
    }

    res.status(201).json({ ingestedCount: ingested.length, photos: ingested, rejected });
  });

  // --- Hardware Sensor & Physical Button Bridge Endpoints ---
  app.post("/api/device/sensor", (req, res) => {
    const lux = Number(req.body?.lux);
    if (!Number.isFinite(lux) || lux < 0 || lux > 65535) {
      res.status(400).json({ error: "lux must be a number between 0 and 65535" });
      return;
    }
    const nextState = refreshDeviceState(lux);
    broadcast({ type: "device:state", payload: nextState });
    res.json({ device: nextState });
  });

  app.post("/api/device/button", (req, res) => {
    const button = req.body?.button;
    if (button !== "favorite" && button !== "next") {
      res.status(400).json({ error: "button must be 'favorite' or 'next'" });
      return;
    }
    const command = { button, triggeredAt: nowFn().toISOString() };
    broadcast({ type: "kiosk:command", payload: command }, "kiosk");
    res.json({ ok: true, command });
  });

  // --- Safe Media Serving ---
  app.get("/media/:file", (req, res) => {
    const file = req.params.file;
    if (!/^[a-zA-Z0-9_-]+\.webp$/.test(file)) {
      res.status(400).json({ error: "Invalid media filename" });
      return;
    }
    const fullPath = path.resolve(mediaDir, file);
    if (!fullPath.startsWith(path.resolve(mediaDir) + path.sep) || !fs.existsSync(fullPath)) {
      res.status(404).json({ error: "Media not found" });
      return;
    }
    res.setHeader("Cache-Control", "public, max-age=31536000, immutable");
    res.sendFile(fullPath);
  });

  // --- Static Frontend Routes ---
  app.use("/assets", express.static(PUBLIC_DIR));
  app.get("/", (_req, res) => res.sendFile(path.join(PUBLIC_DIR, "admin.html")));
  app.get("/admin", (_req, res) => res.sendFile(path.join(PUBLIC_DIR, "admin.html")));
  app.get("/upload", (_req, res) => res.sendFile(path.join(PUBLIC_DIR, "upload.html")));
  app.get("/kiosk", (_req, res) => res.sendFile(path.join(PUBLIC_DIR, "kiosk.html")));

  // Error handler (catches multer size limit and malformed JSON cleanly)
  app.use((err: unknown, _req: Request, res: Response, _next: NextFunction) => {
    const msg = err instanceof Error ? err.message : "Internal server error";
    const status = msg.includes("File too large") ? 413 : 400;
    res.status(status).json({ error: msg });
  });

  return {
    app,
    server,
    db,
    mediaDir,
    getDeviceState: () => deviceState,
    close: async () => {
      clearInterval(scheduleTimer);
      for (const client of wss.clients) {
        client.terminate();
      }
      await new Promise<void>((resolve) => wss.close(() => resolve()));
      await new Promise<void>((resolve) => server.close(() => resolve()));
      db.close();
    },
  };
}
