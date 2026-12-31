import fs from 'node:fs';
import type http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { EPD_TOTAL_BYTES } from '../src/shared/epd-palette.js';
import { createApp } from '../src/server/app.js';
import { encodePng, unpackEpd6Binary } from '../src/server/dither.js';

function makeSilentWav(durationSec = 1): Buffer {
  const sampleRate = 16000;
  const numSamples = sampleRate * durationSec;
  const dataSize = numSamples * 2;
  const buf = Buffer.alloc(44 + dataSize);
  buf.write('RIFF', 0, 'ascii');
  buf.writeUInt32LE(36 + dataSize, 4);
  buf.write('WAVE', 8, 'ascii');
  buf.write('fmt ', 12, 'ascii');
  buf.writeUInt32LE(16, 16);
  buf.writeUInt16LE(1, 20); // PCM
  buf.writeUInt16LE(1, 22); // Mono
  buf.writeUInt32LE(sampleRate, 24);
  buf.writeUInt32LE(sampleRate * 2, 28);
  buf.writeUInt16LE(2, 32);
  buf.writeUInt16LE(16, 34);
  buf.write('data', 36, 'ascii');
  buf.writeUInt32LE(dataSize, 40);
  return buf;
}

describe('VoiceCanvas REST API & SQLite Integration', () => {
  let tmpDir: string;
  let server: http.Server;
  let baseUrl: string;
  let cleanupStore: () => void;

  beforeAll(async () => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'vc-api-test-'));
    const { app, store } = createApp({ dataDir: tmpDir, seed: true });
    cleanupStore = () => store.close();
    await new Promise<void>((resolve) => {
      server = app.listen(0, '127.0.0.1', () => {
        const addr = server.address();
        if (addr && typeof addr === 'object') {
          baseUrl = `http://127.0.0.1:${addr.port}`;
        }
        resolve();
      });
    });
  });

  afterAll(async () => {
    await new Promise<void>((resolve) => server.close(() => resolve()));
    cleanupStore();
    fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  it('serves health, config, and initial seeded artworks/playlists/devices', async () => {
    const h = await (await fetch(`${baseUrl}/api/health`)).json();
    expect(h.ok).toBe(true);
    expect(h.artworks).toBe(3);
    expect(h.devices).toBe(1);

    const cfg = await (await fetch(`${baseUrl}/api/config`)).json();
    expect(cfg.display.width).toBe(800);
    expect(cfg.display.height).toBe(480);
    expect(cfg.adapters.some((a: { id: string; configured: boolean }) => a.id === 'offline-procedural' && a.configured)).toBe(true);
  });

  it('generates artwork, re-dithers it, uploads arbitrary PNG, and validates .epd6 binary', async () => {
    // 1. Text generate
    const genRes = await fetch(`${baseUrl}/api/artworks/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        prompt: 'Starry aurora nocturne over mountains',
        style: 'nocturne-cosmos',
        ditherOptions: { algorithm: 'floyd-steinberg', palette: 'spectra6' },
      }),
    });
    expect(genRes.status).toBe(201);
    const { artwork } = await genRes.json();
    expect(artwork.epdSizeBytes).toBe(EPD_TOTAL_BYTES);

    // 2. Re-dither with Atkinson
    const rdRes = await fetch(`${baseUrl}/api/artworks/${artwork.id}/redither`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ algorithm: 'atkinson', palette: 'spectra6', saturation: 1.4 }),
    });
    expect(rdRes.status).toBe(200);
    const { artwork: updated } = await rdRes.json();
    expect(updated.ditherOptions.algorithm).toBe('atkinson');
    expect(updated.sha256).not.toBe(artwork.sha256);

    // 3. Download binary .epd6 & validate header + CRC32
    const binRes = await fetch(`${baseUrl}/api/artworks/${artwork.id}/frame.epd6`);
    expect(binRes.status).toBe(200);
    const buf = Buffer.from(await binRes.arrayBuffer());
    expect(buf.length).toBe(EPD_TOTAL_BYTES);
    const parsed = unpackEpd6Binary(buf);
    expect(parsed.crcValid).toBe(true);

    // 4. Upload arbitrary PNG image
    const samplePng = encodePng({ width: 64, height: 64, data: new Uint8Array(64 * 64 * 4).fill(210) });
    const upRes = await fetch(`${baseUrl}/api/artworks/upload`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: 'Test Photo Upload',
        imageBase64: `data:image/png;base64,${samplePng.toString('base64')}`,
      }),
    });
    expect(upRes.status).toBe(201);
    const upJson = await upRes.json();
    expect(upJson.artwork.sourceType).toBe('upload');
    expect(upJson.artwork.epdSizeBytes).toBe(EPD_TOTAL_BYTES);
  });

  it('supports ESP32-S3 device registration, auth, ETag 304 skipping, WAV voice upload, and telemetry', async () => {
    const createRes = await fetch(`${baseUrl}/api/devices`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: 'Hallway Test Frame', location: 'Entry', sleepMinutes: 45 }),
    });
    expect(createRes.status).toBe(201);
    const { device } = await createRes.json();

    // Unauthorized request must fail
    const unauth = await fetch(`${baseUrl}/api/devices/${device.id}/next-frame`);
    expect(unauth.status).toBe(401);

    // Authorized wakeup fetch
    const first = await fetch(`${baseUrl}/api/devices/${device.id}/next-frame`, {
      headers: { Authorization: `Bearer ${device.token}` },
    });
    expect(first.status).toBe(200);
    const etag = first.headers.get('etag');
    expect(etag).toBeTruthy();

    // Second wakeup with matching ETag returns 304 Not Modified (saves battery!)
    const cached = await fetch(`${baseUrl}/api/devices/${device.id}/next-frame`, {
      headers: { Authorization: `Bearer ${device.token}`, 'If-None-Match': etag! },
    });
    expect(cached.status).toBe(304);

    // ESP32-S3 PTT raw WAV upload creates new artwork & pins it immediately
    const wav = makeSilentWav(1);
    const voiceRes = await fetch(`${baseUrl}/api/devices/${device.id}/voice`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${device.token}`,
        'Content-Type': 'audio/wav',
        'X-Voice-Prompt': 'Bamboo botanical woodblock print',
      },
      body: wav,
    });
    expect(voiceRes.status).toBe(201);
    const voiceJson = await voiceRes.json();
    expect(voiceJson.transcript).toBe('Bamboo botanical woodblock print');
    expect(voiceJson.artwork.sourceType).toBe('voice');

    // Fetch .epd6 directly from device endpoint
    const frameBin = await fetch(`${baseUrl}/api/devices/${device.id}/next-frame.epd6`, {
      headers: { Authorization: `Bearer ${device.token}` },
    });
    expect(frameBin.status).toBe(200);
    const epdBuf = Buffer.from(await frameBin.arrayBuffer());
    expect(epdBuf.length).toBe(EPD_TOTAL_BYTES);
    expect(unpackEpd6Binary(epdBuf).crcValid).toBe(true);

    // Telemetry upload
    const telRes = await fetch(`${baseUrl}/api/devices/${device.id}/telemetry`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${device.token}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ batteryMv: 4120, batteryPct: 94, rssi: -49, wakeReason: 'ptt_voice', firmwareVersion: '1.0.0' }),
    });
    expect(telRes.status).toBe(200);
    const telJson = await telRes.json();
    expect(telJson.device.lastBatteryMv).toBe(4120);
  });
});
