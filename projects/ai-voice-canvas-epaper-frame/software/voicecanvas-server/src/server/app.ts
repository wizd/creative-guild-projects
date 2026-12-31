import express, { type NextFunction, type Request, type Response } from 'express';
import fs from 'node:fs';
import path from 'node:path';
import { EPD_HEADER_BYTES, EPD_HEIGHT, EPD_PAYLOAD_BYTES, EPD_WIDTH } from '../shared/epd-palette.js';
import {
  DEFAULT_DITHER_OPTIONS,
  type AdapterName,
  type DitherOptions,
  type ProceduralStyle,
  type ServerConfigInfo,
} from '../shared/types.js';
import { generateArtworkImage, getAdaptersInfo, resolveDefaultAdapter, transcribeVoiceWav } from './adapters.js';
import { VoiceCanvasStore } from './db.js';
import { decodeImageBuffer, ditherToEpd6, encodePng, resizeCoverRgba } from './dither.js';

export interface AppOptions {
  dataDir: string;
  publicDir?: string;
  seed?: boolean;
}

function parseDitherOptions(raw: unknown): DitherOptions {
  const obj = typeof raw === 'object' && raw !== null ? (raw as Record<string, unknown>) : {};
  const palette = obj.palette === 'acep7' ? 'acep7' : 'spectra6';
  const algorithm =
    obj.algorithm === 'atkinson' || obj.algorithm === 'ordered-bayer' ? obj.algorithm : 'floyd-steinberg';
  return {
    palette,
    algorithm,
    serpentine: typeof obj.serpentine === 'boolean' ? obj.serpentine : DEFAULT_DITHER_OPTIONS.serpentine,
    saturation: clampNum(obj.saturation, 0.5, 2.0, DEFAULT_DITHER_OPTIONS.saturation),
    contrast: clampNum(obj.contrast, 0.6, 1.6, DEFAULT_DITHER_OPTIONS.contrast),
    gamma: clampNum(obj.gamma, 0.7, 1.5, DEFAULT_DITHER_OPTIONS.gamma),
    ditherStrength: clampNum(obj.ditherStrength, 0, 1, DEFAULT_DITHER_OPTIONS.ditherStrength),
    realisticPreview:
      typeof obj.realisticPreview === 'boolean' ? obj.realisticPreview : DEFAULT_DITHER_OPTIONS.realisticPreview,
  };
}

function clampNum(v: unknown, min: number, max: number, fallback: number): number {
  const n = typeof v === 'number' ? v : Number(v);
  if (!Number.isFinite(n)) return fallback;
  return Math.max(min, Math.min(max, n));
}

function checkDeviceAuth(req: Request, expectedToken: string): boolean {
  const auth = req.header('authorization');
  if (auth && auth.startsWith('Bearer ') && auth.slice(7).trim() === expectedToken) return true;
  const headerToken = req.header('x-device-token');
  if (headerToken && headerToken.trim() === expectedToken) return true;
  if (typeof req.query.token === 'string' && req.query.token === expectedToken) return true;
  return false;
}

export function createApp(opts: AppOptions): { app: express.Express; store: VoiceCanvasStore } {
  const store = new VoiceCanvasStore(opts.dataDir);
  if (opts.seed !== false) {
    store.seedIfEmpty();
  }

  const app = express();
  app.use(express.json({ limit: '15mb' }));
  app.use(
    express.raw({
      type: ['audio/wav', 'audio/wave', 'audio/x-wav', 'application/octet-stream', 'image/png', 'image/jpeg'],
      limit: '15mb',
    }),
  );

  // Security headers
  app.use((_req, res, next) => {
    res.setHeader('X-Content-Type-Options', 'nosniff');
    res.setHeader('Referrer-Policy', 'same-origin');
    next();
  });

  // ── Health & Config ────────────────────────────────────────────────────────
  app.get('/api/health', (_req, res) => {
    res.json({
      ok: true,
      service: 'voicecanvas-server',
      version: '1.0.0',
      artworks: store.listArtworks().length,
      devices: store.listDevices().length,
      playlists: store.listPlaylists().length,
      timestamp: new Date().toISOString(),
    });
  });

  app.get('/api/config', (_req, res) => {
    const info: ServerConfigInfo = {
      version: '1.0.0',
      display: {
        width: EPD_WIDTH,
        height: EPD_HEIGHT,
        panelClass: '7.3" Spectra 6 / ACeP E-Paper (800×480, 4-bit packed)',
        epdHeaderBytes: EPD_HEADER_BYTES,
        epdPayloadBytes: EPD_PAYLOAD_BYTES,
      },
      defaultAdapter: resolveDefaultAdapter(),
      adapters: getAdaptersInfo(),
      styles: [
        { id: 'auto', label: 'Auto (Prompt-Matched)', zhLabel: '智能匹配' },
        { id: 'ink-wash', label: 'Ink Wash Landscape', zhLabel: '水墨山水' },
        { id: 'ukiyo-sunset', label: 'Ukiyo-e Sunset Wave', zhLabel: '浮世绘落日' },
        { id: 'bauhaus', label: 'Bauhaus Geometric', zhLabel: '包豪斯几何' },
        { id: 'botanical-woodblock', label: 'Botanical Woodblock', zhLabel: '植物版画' },
        { id: 'nocturne-cosmos', label: 'Nocturne Aurora', zhLabel: '星空夜曲' },
      ],
    };
    res.json(info);
  });

  // ── Artworks CRUD, Generation, Upload & Live Re-Dithering ──────────────────
  app.get('/api/artworks', (_req, res) => {
    res.json({ artworks: store.listArtworks() });
  });

  app.get('/api/artworks/:id', (req, res) => {
    const art = store.getArtwork(req.params.id);
    if (!art) return res.status(404).json({ error: 'Artwork not found' });
    res.json({ artwork: art });
  });

  app.delete('/api/artworks/:id', (req, res) => {
    const ok = store.deleteArtwork(req.params.id);
    if (!ok) return res.status(404).json({ error: 'Artwork not found' });
    res.json({ ok: true });
  });

  app.post('/api/artworks/generate', async (req, res, next) => {
    try {
      const body = (req.body ?? {}) as Record<string, unknown>;
      const prompt = typeof body.prompt === 'string' ? body.prompt.trim() : '';
      if (!prompt) {
        return res.status(400).json({ error: 'prompt is required' });
      }
      const title =
        typeof body.title === 'string' && body.title.trim()
          ? body.title.trim().slice(0, 80)
          : prompt.slice(0, 48);
      const style = (typeof body.style === 'string' ? body.style : 'auto') as ProceduralStyle;
      const adapter = (typeof body.adapter === 'string' ? body.adapter : undefined) as AdapterName | undefined;
      const sourceType = body.sourceType === 'voice' ? 'voice' : 'text';
      const ditherOptions = parseDitherOptions(body.ditherOptions);

      const generated = await generateArtworkImage({ prompt, style, adapter });
      const normalized = resizeCoverRgba(generated.image, EPD_WIDTH, EPD_HEIGHT);
      const originalPng = encodePng(normalized);
      const dithered = ditherToEpd6(normalized, ditherOptions);

      const artwork = store.saveArtwork({
        title,
        prompt,
        style: generated.resolvedStyle,
        adapter: generated.adapterUsed,
        sourceType,
        ditherOptions,
        originalPng,
        previewPng: dithered.previewPng,
        epd6Buffer: dithered.epd6Buffer,
        crc32: dithered.crc32,
        histogram: dithered.histogram,
      });

      if (typeof body.assignDeviceId === 'string' && body.assignDeviceId.trim()) {
        store.updateDevice(body.assignDeviceId.trim(), { pinnedArtworkId: artwork.id });
      }

      res.status(201).json({ artwork });
    } catch (err) {
      next(err);
    }
  });

  app.post('/api/artworks/upload', (req, res, next) => {
    try {
      const body = (req.body ?? {}) as Record<string, unknown>;
      const imageBase64 = typeof body.imageBase64 === 'string' ? body.imageBase64 : '';
      if (!imageBase64) {
        return res.status(400).json({ error: 'imageBase64 (PNG or JPEG data URL / base64) is required' });
      }
      const cleanBase64 = imageBase64.replace(/^data:image\/[a-zA-Z0-9.+-]+;base64,/, '');
      const rawBuf = Buffer.from(cleanBase64, 'base64');
      const decoded = decodeImageBuffer(rawBuf);
      const normalized = resizeCoverRgba(decoded, EPD_WIDTH, EPD_HEIGHT);
      const originalPng = encodePng(normalized);
      const ditherOptions = parseDitherOptions(body.ditherOptions);
      const dithered = ditherToEpd6(normalized, ditherOptions);

      const title =
        typeof body.title === 'string' && body.title.trim() ? body.title.trim().slice(0, 80) : 'Uploaded Artwork';
      const prompt = typeof body.prompt === 'string' ? body.prompt.trim() : 'User uploaded image';

      const artwork = store.saveArtwork({
        title,
        prompt,
        style: 'uploaded',
        adapter: 'upload',
        sourceType: 'upload',
        ditherOptions,
        originalPng,
        previewPng: dithered.previewPng,
        epd6Buffer: dithered.epd6Buffer,
        crc32: dithered.crc32,
        histogram: dithered.histogram,
      });

      res.status(201).json({ artwork });
    } catch (err) {
      next(err);
    }
  });

  app.post('/api/artworks/:id/redither', (req, res, next) => {
    try {
      const art = store.getArtwork(req.params.id);
      if (!art) return res.status(404).json({ error: 'Artwork not found' });
      const paths = store.mediaPaths(art.id);
      if (!fs.existsSync(paths.original)) {
        return res.status(404).json({ error: 'Original source image missing' });
      }
      const originalImg = decodeImageBuffer(fs.readFileSync(paths.original));
      const ditherOptions = parseDitherOptions(req.body?.ditherOptions ?? req.body);
      const dithered = ditherToEpd6(originalImg, ditherOptions);
      const updated = store.updateArtworkDither(
        art.id,
        ditherOptions,
        dithered.previewPng,
        dithered.epd6Buffer,
        dithered.crc32,
        dithered.histogram,
      );
      res.json({ artwork: updated });
    } catch (err) {
      next(err);
    }
  });

  app.get('/api/artworks/:id/original.png', (req, res) => {
    const p = store.mediaPaths(req.params.id).original;
    if (!fs.existsSync(p)) return res.status(404).json({ error: 'Not found' });
    res.setHeader('Content-Type', 'image/png');
    res.setHeader('Cache-Control', 'no-store');
    res.sendFile(path.resolve(p));
  });

  app.get('/api/artworks/:id/preview.png', (req, res) => {
    const p = store.mediaPaths(req.params.id).preview;
    if (!fs.existsSync(p)) return res.status(404).json({ error: 'Not found' });
    res.setHeader('Content-Type', 'image/png');
    res.setHeader('Cache-Control', 'no-store');
    res.sendFile(path.resolve(p));
  });

  app.get('/api/artworks/:id/frame.epd6', (req, res) => {
    const art = store.getArtwork(req.params.id);
    const p = store.mediaPaths(req.params.id).epd6;
    if (!art || !fs.existsSync(p)) return res.status(404).json({ error: 'Not found' });
    res.setHeader('Content-Type', 'application/octet-stream');
    res.setHeader('Content-Disposition', `attachment; filename="${art.id}.epd6"`);
    res.setHeader('ETag', `"${art.sha256}"`);
    res.setHeader('X-EPD-CRC32', `0x${(art.crc32 >>> 0).toString(16).padStart(8, '0')}`);
    res.sendFile(path.resolve(p));
  });

  // ── Playlists ──────────────────────────────────────────────────────────────
  app.get('/api/playlists', (_req, res) => {
    res.json({ playlists: store.listPlaylists() });
  });

  app.post('/api/playlists', (req, res) => {
    const body = (req.body ?? {}) as Record<string, unknown>;
    const name = typeof body.name === 'string' ? body.name.trim() : '';
    if (!name) return res.status(400).json({ error: 'name is required' });
    const playlist = store.createPlaylist({
      name,
      description: typeof body.description === 'string' ? body.description : '',
      rotationMinutes: typeof body.rotationMinutes === 'number' ? body.rotationMinutes : 60,
      activeHoursStart: typeof body.activeHoursStart === 'number' ? body.activeHoursStart : 7,
      activeHoursEnd: typeof body.activeHoursEnd === 'number' ? body.activeHoursEnd : 23,
      artworkIds: Array.isArray(body.artworkIds) ? body.artworkIds.map(String) : [],
    });
    res.status(201).json({ playlist });
  });

  app.put('/api/playlists/:id', (req, res) => {
    const body = (req.body ?? {}) as Record<string, unknown>;
    const updated = store.updatePlaylist(req.params.id, {
      name: typeof body.name === 'string' ? body.name.trim() : undefined,
      description: typeof body.description === 'string' ? body.description : undefined,
      rotationMinutes: typeof body.rotationMinutes === 'number' ? body.rotationMinutes : undefined,
      activeHoursStart: typeof body.activeHoursStart === 'number' ? body.activeHoursStart : undefined,
      activeHoursEnd: typeof body.activeHoursEnd === 'number' ? body.activeHoursEnd : undefined,
      artworkIds: Array.isArray(body.artworkIds) ? body.artworkIds.map(String) : undefined,
    });
    if (!updated) return res.status(404).json({ error: 'Playlist not found' });
    res.json({ playlist: updated });
  });

  app.delete('/api/playlists/:id', (req, res) => {
    if (!store.deletePlaylist(req.params.id)) return res.status(404).json({ error: 'Playlist not found' });
    res.json({ ok: true });
  });

  // ── Devices & ESP32-S3 Frame Wakeup REST API ───────────────────────────────
  app.get('/api/devices', (_req, res) => {
    res.json({ devices: store.listDevices() });
  });

  app.post('/api/devices', (req, res) => {
    const body = (req.body ?? {}) as Record<string, unknown>;
    const name = typeof body.name === 'string' ? body.name.trim() : '';
    if (!name) return res.status(400).json({ error: 'name is required' });
    const device = store.createDevice({
      name,
      location: typeof body.location === 'string' ? body.location.trim() : '',
      orientation: body.orientation === 'portrait' ? 'portrait' : 'landscape',
      sleepMinutes: typeof body.sleepMinutes === 'number' ? body.sleepMinutes : 60,
      activePlaylistId: typeof body.activePlaylistId === 'string' ? body.activePlaylistId : null,
      pinnedArtworkId: typeof body.pinnedArtworkId === 'string' ? body.pinnedArtworkId : null,
    });
    res.status(201).json({ device });
  });

  app.patch('/api/devices/:id', (req, res) => {
    const body = (req.body ?? {}) as Record<string, unknown>;
    const updated = store.updateDevice(req.params.id, {
      name: typeof body.name === 'string' ? body.name.trim() : undefined,
      location: typeof body.location === 'string' ? body.location.trim() : undefined,
      orientation: body.orientation === 'portrait' || body.orientation === 'landscape' ? body.orientation : undefined,
      sleepMinutes: typeof body.sleepMinutes === 'number' ? body.sleepMinutes : undefined,
      activePlaylistId:
        body.activePlaylistId === null || typeof body.activePlaylistId === 'string'
          ? body.activePlaylistId
          : undefined,
      pinnedArtworkId:
        body.pinnedArtworkId === null || typeof body.pinnedArtworkId === 'string' ? body.pinnedArtworkId : undefined,
    });
    if (!updated) return res.status(404).json({ error: 'Device not found' });
    res.json({ device: updated });
  });

  app.delete('/api/devices/:id', (req, res) => {
    if (!store.deleteDevice(req.params.id)) return res.status(404).json({ error: 'Device not found' });
    res.json({ ok: true });
  });

  /**
   * ESP32-S3 Wakeup Endpoint:
   * Returns current target frame metadata + sleep interval, or 304 Not Modified if
   * the frame's If-None-Match ETag matches the active artwork's sha256 (saves battery!).
   */
  app.get('/api/devices/:id/next-frame', (req, res) => {
    const dev = store.getDevice(req.params.id);
    if (!dev) return res.status(404).json({ error: 'Device not found' });
    if (!checkDeviceAuth(req, dev.token)) {
      return res.status(401).json({ error: 'Invalid or missing device token' });
    }

    const { artwork, sleepSeconds } = store.resolveNextArtworkForDevice(dev);
    if (!artwork) return res.status(404).json({ error: 'No artworks available' });

    const etag = `"${artwork.sha256}"`;
    res.setHeader('ETag', etag);
    res.setHeader('X-Sleep-Seconds', String(sleepSeconds));

    if (req.header('if-none-match') === etag) {
      store.recordTelemetry(dev.id, { wakeReason: req.header('x-wake-reason') || 'rtc_poll_304' });
      return res.status(304).end();
    }

    store.updateDevice(dev.id, { currentArtworkId: artwork.id });
    res.json({
      deviceId: dev.id,
      artworkId: artwork.id,
      title: artwork.title,
      sha256: artwork.sha256,
      crc32: artwork.crc32,
      sizeBytes: artwork.epdSizeBytes,
      width: artwork.width,
      height: artwork.height,
      sleepSeconds,
      bitmapUrl: `/api/devices/${dev.id}/next-frame.epd6`,
      previewUrl: `/api/artworks/${artwork.id}/preview.png`,
    });
  });

  app.get('/api/devices/:id/next-frame.epd6', (req, res) => {
    const dev = store.getDevice(req.params.id);
    if (!dev) return res.status(404).json({ error: 'Device not found' });
    if (!checkDeviceAuth(req, dev.token)) {
      return res.status(401).json({ error: 'Invalid or missing device token' });
    }
    const { artwork, sleepSeconds } = store.resolveNextArtworkForDevice(dev);
    if (!artwork) return res.status(404).json({ error: 'No artworks available' });
    const p = store.mediaPaths(artwork.id).epd6;
    if (!fs.existsSync(p)) return res.status(404).json({ error: 'Bitmap file missing' });

    store.updateDevice(dev.id, { currentArtworkId: artwork.id });
    res.setHeader('Content-Type', 'application/octet-stream');
    res.setHeader('ETag', `"${artwork.sha256}"`);
    res.setHeader('X-Artwork-Id', artwork.id);
    res.setHeader('X-Sleep-Seconds', String(sleepSeconds));
    res.sendFile(path.resolve(p));
  });

  /**
   * ESP32-S3 PTT Voice Upload Endpoint:
   * Accepts raw 16kHz 16-bit mono WAV audio (or JSON { prompt }), transcribes via
   * Whisper or offline fallback, generates + 6-color dithers artwork, pins it to the
   * requesting frame, and returns immediate download metadata.
   */
  app.post('/api/devices/:id/voice', async (req, res, next) => {
    try {
      const dev = store.getDevice(req.params.id);
      if (!dev) return res.status(404).json({ error: 'Device not found' });
      if (!checkDeviceAuth(req, dev.token)) {
        return res.status(401).json({ error: 'Invalid or missing device token' });
      }

      let transcript = '';
      let sttEngine = 'direct';
      if (Buffer.isBuffer(req.body)) {
        const promptHint = req.header('x-voice-prompt') || undefined;
        const stt = await transcribeVoiceWav(req.body, promptHint);
        transcript = stt.text;
        sttEngine = stt.engine;
      } else if (typeof req.body === 'object' && req.body !== null) {
        const b = req.body as Record<string, unknown>;
        if (typeof b.audioBase64 === 'string' && b.audioBase64) {
          const wavBuf = Buffer.from(b.audioBase64.replace(/^data:audio\/[^;]+;base64,/, ''), 'base64');
          const stt = await transcribeVoiceWav(wavBuf, typeof b.prompt === 'string' ? b.prompt : undefined);
          transcript = stt.text;
          sttEngine = stt.engine;
        } else if (typeof b.prompt === 'string' && b.prompt.trim()) {
          transcript = b.prompt.trim();
          sttEngine = 'text-payload';
        }
      }

      if (!transcript) {
        return res.status(400).json({ error: 'Provide raw audio/wav body or JSON { prompt }' });
      }

      const generated = await generateArtworkImage({ prompt: transcript, style: 'auto' });
      const normalized = resizeCoverRgba(generated.image, EPD_WIDTH, EPD_HEIGHT);
      const originalPng = encodePng(normalized);
      const dithered = ditherToEpd6(normalized, DEFAULT_DITHER_OPTIONS);

      const artwork = store.saveArtwork({
        title: transcript.slice(0, 48),
        prompt: transcript,
        style: generated.resolvedStyle,
        adapter: generated.adapterUsed,
        sourceType: 'voice',
        ditherOptions: DEFAULT_DITHER_OPTIONS,
        originalPng,
        previewPng: dithered.previewPng,
        epd6Buffer: dithered.epd6Buffer,
        crc32: dithered.crc32,
        histogram: dithered.histogram,
      });

      store.updateDevice(dev.id, { pinnedArtworkId: artwork.id, currentArtworkId: artwork.id });
      store.recordTelemetry(dev.id, { wakeReason: 'ptt_voice' });

      res.status(201).json({
        deviceId: dev.id,
        transcript,
        sttEngine,
        artwork,
        bitmapUrl: `/api/devices/${dev.id}/next-frame.epd6`,
        sleepSeconds: dev.sleepMinutes * 60,
      });
    } catch (err) {
      next(err);
    }
  });

  app.post('/api/devices/:id/telemetry', (req, res) => {
    const dev = store.getDevice(req.params.id);
    if (!dev) return res.status(404).json({ error: 'Device not found' });
    if (!checkDeviceAuth(req, dev.token)) {
      return res.status(401).json({ error: 'Invalid or missing device token' });
    }
    const b = (req.body ?? {}) as Record<string, unknown>;
    const updated = store.recordTelemetry(dev.id, {
      batteryMv: typeof b.batteryMv === 'number' ? Math.round(b.batteryMv) : undefined,
      batteryPct: typeof b.batteryPct === 'number' ? Math.round(b.batteryPct) : undefined,
      rssi: typeof b.rssi === 'number' ? Math.round(b.rssi) : undefined,
      wakeReason: typeof b.wakeReason === 'string' ? b.wakeReason.slice(0, 40) : undefined,
      firmwareVersion: typeof b.firmwareVersion === 'string' ? b.firmwareVersion.slice(0, 32) : undefined,
    });
    res.json({ device: updated });
  });

  // ── Static Frontend SPA ────────────────────────────────────────────────────
  if (opts.publicDir && fs.existsSync(opts.publicDir)) {
    app.use(express.static(opts.publicDir));
    app.get(/^(?!\/api\/).*/, (_req, res) => {
      res.sendFile(path.join(path.resolve(opts.publicDir!), 'index.html'));
    });
  }

  // Error handler
  app.use((err: Error, _req: Request, res: Response, _next: NextFunction) => {
    const status = /unsupported|required|invalid/i.test(err.message) ? 400 : 500;
    res.status(status).json({ error: err.message || 'Internal server error' });
  });

  return { app, store };
}
