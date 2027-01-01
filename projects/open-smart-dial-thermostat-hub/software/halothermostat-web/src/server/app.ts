import { existsSync, readFileSync } from 'node:fs';
import { createServer, type IncomingMessage, type Server, type ServerResponse } from 'node:http';
import { extname, join, resolve } from 'node:path';

import type { HvacMode, PresetMode, ScheduleBlock } from '../shared/types.js';
import { HaloDatabase } from './db.js';

const MIME_TYPES: Record<string, string> = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
};

function sendJson(res: ServerResponse, status: number, payload: unknown): void {
  const body = JSON.stringify(payload);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  });
  res.end(body);
}

async function readJsonBody(req: IncomingMessage): Promise<Record<string, unknown>> {
  return new Promise((resolveBody, rejectBody) => {
    let raw = '';
    req.on('data', (chunk: unknown) => {
      raw += String(chunk);
      if (raw.length > 262_144) {
        rejectBody(new Error('Payload too large'));
      }
    });
    req.on('end', () => {
      if (!raw.trim()) {
        resolveBody({});
        return;
      }
      try {
        const parsed = JSON.parse(raw) as unknown;
        if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
          resolveBody(parsed as Record<string, unknown>);
        } else {
          rejectBody(new Error('Expected JSON object'));
        }
      } catch {
        rejectBody(new Error('Invalid JSON'));
      }
    });
    req.on('error', (err: unknown) => rejectBody(err));
  });
}

export function createHaloServer(db: HaloDatabase, publicDir: string, topicPrefix = 'halothermostat/living_room'): Server {
  const sseClients = new Set<ServerResponse>();
  const resolvedPublic = resolve(publicDir);

  const broadcastSnapshot = (): void => {
    const data = `event: snapshot\ndata: ${JSON.stringify(db.getSnapshot(topicPrefix))}\n\n`;
    for (const client of sseClients) {
      try {
        client.write(data);
      } catch {
        sseClients.delete(client);
      }
    }
  };

  return createServer(async (req: IncomingMessage, res: ServerResponse) => {
    const method = (req.method ?? 'GET').toUpperCase();
    const rawUrl = req.url ?? '/';
    const urlPath = rawUrl.split('?')[0] ?? '/';

    try {
      // --- Health check ---
      if (method === 'GET' && urlPath === '/api/health') {
        sendJson(res, 200, { ok: true, service: 'halothermostat-web', version: '1.0.0' });
        return;
      }

      // --- Full dashboard snapshot ---
      if (method === 'GET' && urlPath === '/api/snapshot') {
        sendJson(res, 200, db.getSnapshot(topicPrefix));
        return;
      }

      // --- Server-Sent Events live stream ---
      if (method === 'GET' && urlPath === '/api/events') {
        res.writeHead(200, {
          'Content-Type': 'text/event-stream; charset=utf-8',
          'Cache-Control': 'no-cache',
          Connection: 'keep-alive',
        });
        res.write(`event: snapshot\ndata: ${JSON.stringify(db.getSnapshot(topicPrefix))}\n\n`);
        sseClients.add(res);
        req.on('close', () => sseClients.delete(res));
        return;
      }

      // --- Update Thermostat Control State ---
      if ((method === 'PATCH' || method === 'POST') && urlPath === '/api/thermostat') {
        const body = await readJsonBody(req);
        const patch: Record<string, unknown> = {};
        const validModes = new Set<HvacMode>(['off', 'heat', 'cool', 'auto', 'fan_only']);
        const validPresets = new Set<PresetMode>(['schedule', 'hold', 'eco_away']);

        if (typeof body.mode === 'string' && validModes.has(body.mode as HvacMode)) {
          patch.mode = body.mode;
        }
        if (typeof body.preset === 'string' && validPresets.has(body.preset as PresetMode)) {
          patch.preset = body.preset;
        }
        if (typeof body.target_temp_c === 'number') {
          const current = db.getState();
          const effMode = (patch.mode as HvacMode | undefined) ?? current.mode;
          if (effMode === 'cool') {
            patch.cool_target_c = body.target_temp_c;
          } else {
            patch.heat_target_c = body.target_temp_c;
          }
          if (!patch.preset) patch.preset = 'hold';
        }
        if (typeof body.heat_target_c === 'number') patch.heat_target_c = body.heat_target_c;
        if (typeof body.cool_target_c === 'number') patch.cool_target_c = body.cool_target_c;
        if (typeof body.eco_heat_c === 'number') patch.eco_heat_c = body.eco_heat_c;
        if (typeof body.eco_cool_c === 'number') patch.eco_cool_c = body.eco_cool_c;
        if (typeof body.backlight_duty === 'number') patch.backlight_duty = body.backlight_duty;
        if (typeof body.proximity_awake === 'boolean') patch.proximity_awake = body.proximity_awake;
        if (typeof body.dock_connected === 'boolean') patch.dock_connected = body.dock_connected;

        db.recomputeAndSave(patch);
        broadcastSnapshot();
        sendJson(res, 200, db.getSnapshot(topicPrefix));
        return;
      }

      // --- Simulation controls ---
      if (method === 'POST' && urlPath === '/api/simulate/step') {
        const body = await readJsonBody(req);
        const minutes = typeof body.minutes === 'number' ? body.minutes : 15;
        db.advanceSimulation(minutes);
        broadcastSnapshot();
        sendJson(res, 200, db.getSnapshot(topicPrefix));
        return;
      }

      if (method === 'POST' && urlPath === '/api/simulate/short-cycle-test') {
        db.triggerShortCycleDemo();
        broadcastSnapshot();
        sendJson(res, 200, db.getSnapshot(topicPrefix));
        return;
      }

      // --- 7-Day Schedule endpoints ---
      const schedMatch = /^\/api\/schedule\/([0-6])$/.exec(urlPath);
      if (method === 'PUT' && schedMatch) {
        const day = Number(schedMatch[1]);
        const body = await readJsonBody(req);
        if (!Array.isArray(body.blocks)) {
          sendJson(res, 400, { error: 'Expected blocks array' });
          return;
        }
        db.replaceDaySchedule(day, body.blocks as ScheduleBlock[]);
        broadcastSnapshot();
        sendJson(res, 200, db.getSnapshot(topicPrefix));
        return;
      }

      if (method === 'POST' && urlPath === '/api/schedule/copy-weekdays') {
        const body = await readJsonBody(req);
        const sourceDay = typeof body.source_day === 'number' ? body.source_day : 0;
        const blocks = db.getSchedule().filter((b) => b.day_of_week === sourceDay);
        for (let d = 0; d < 5; d++) {
          db.replaceDaySchedule(d, blocks);
        }
        broadcastSnapshot();
        sendJson(res, 200, db.getSnapshot(topicPrefix));
        return;
      }

      // --- Multi-Room Probes CRUD ---
      if (method === 'POST' && urlPath === '/api/probes') {
        const body = await readJsonBody(req);
        const created = db.createProbe({
          name: String(body.name ?? 'New Room Probe'),
          temp_c: typeof body.temp_c === 'number' ? body.temp_c : 21.0,
          humidity_rh: typeof body.humidity_rh === 'number' ? body.humidity_rh : 46.0,
          weight: typeof body.weight === 'number' ? body.weight : 0.8,
        });
        broadcastSnapshot();
        sendJson(res, 201, { probe: created, snapshot: db.getSnapshot(topicPrefix) });
        return;
      }

      const probeMatch = /^\/api\/probes\/(\d+)$/.exec(urlPath);
      if (probeMatch && method === 'PATCH') {
        const id = Number(probeMatch[1]);
        const body = await readJsonBody(req);
        const updated = db.updateProbe(id, body);
        if (!updated) {
          sendJson(res, 404, { error: 'Probe not found' });
          return;
        }
        broadcastSnapshot();
        sendJson(res, 200, { probe: updated, snapshot: db.getSnapshot(topicPrefix) });
        return;
      }

      if (probeMatch && method === 'DELETE') {
        const id = Number(probeMatch[1]);
        const ok = db.deleteProbe(id);
        if (!ok) {
          sendJson(res, 400, { error: 'Cannot delete local SHT41 probe or probe not found' });
          return;
        }
        broadcastSnapshot();
        sendJson(res, 200, db.getSnapshot(topicPrefix));
        return;
      }

      // --- Static Frontend Assets ---
      if (method === 'GET' && !urlPath.startsWith('/api/')) {
        const relPath = urlPath === '/' ? 'index.html' : urlPath.replace(/^\/+/, '');
        const candidate = resolve(join(resolvedPublic, relPath));
        if (!candidate.startsWith(resolvedPublic) || !existsSync(candidate)) {
          sendJson(res, 404, { error: 'Not found' });
          return;
        }
        const ext = extname(candidate).toLowerCase();
        const mime = MIME_TYPES[ext] ?? 'application/octet-stream';
        const content = readFileSync(candidate);
        res.writeHead(200, { 'Content-Type': mime });
        res.end(content);
        return;
      }

      sendJson(res, 404, { error: 'Route not found' });
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Internal server error';
      sendJson(res, 400, { error: msg });
    }
  });
}
