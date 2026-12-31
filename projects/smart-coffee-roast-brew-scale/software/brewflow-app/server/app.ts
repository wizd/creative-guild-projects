import { existsSync, readFileSync, statSync } from 'node:fs';
import { createServer, type IncomingMessage, type Server, type ServerResponse } from 'node:http';
import { extname, join, normalize, resolve } from 'node:path';

import type { FlavorScores, RecipeStage, TelemetryPoint } from '../shared/types.js';
import { BrewFlowDb } from './db.js';
import { TelemetryHub } from './ws-hub.js';

const MIME: Record<string, string> = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
  '.woff2': 'font/woff2',
};

export interface BrewFlowServerHandle {
  server: Server;
  db: BrewFlowDb;
  hub: TelemetryHub;
  close: () => Promise<void>;
}

async function readJsonBody(req: IncomingMessage): Promise<Record<string, unknown>> {
  const chunks: Buffer[] = [];
  let total = 0;
  for await (const chunk of req) {
    const buf = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
    total += buf.length;
    if (total > 2_000_000) throw new Error('Payload too large');
    chunks.push(buf);
  }
  if (chunks.length === 0) return {};
  return JSON.parse(Buffer.concat(chunks).toString('utf8')) as Record<string, unknown>;
}

function sendJson(res: ServerResponse, status: number, data: unknown): void {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
    'Cache-Control': 'no-store',
  });
  res.end(body);
}

export function createBrewFlowServer(opts: {
  dbPath: string;
  staticDir?: string;
}): BrewFlowServerHandle {
  const db = new BrewFlowDb(opts.dbPath);
  const staticRoot = opts.staticDir ? resolve(opts.staticDir) : null;

  const server = createServer(async (req, res) => {
    try {
      const urlObj = new URL(req.url || '/', 'http://127.0.0.1');
      const path = urlObj.pathname;
      const method = (req.method || 'GET').toUpperCase();

      // --- API routes ---
      if (path === '/api/health' && method === 'GET') {
        return sendJson(res, 200, {
          ok: true,
          service: 'brewflow-app',
          version: '1.0.0',
          counts: db.stats(),
          wsClients: hub.getClientCount(),
          connectedDevices: hub.getConnectedDeviceIds(),
          simulator: hub.getSimulatorStatus(),
        });
      }

      // Beans CRUD
      if (path === '/api/beans' && method === 'GET') {
        return sendJson(res, 200, { beans: db.listBeans() });
      }
      if (path === '/api/beans' && method === 'POST') {
        const b = await readJsonBody(req);
        if (!b.name || !b.roaster) return sendJson(res, 400, { error: 'name and roaster are required' });
        const initW = Number(b.initialWeightG ?? 250);
        const created = db.createBean({
          name: String(b.name),
          roaster: String(b.roaster),
          origin: String(b.origin ?? 'Single Origin'),
          process: String(b.process ?? 'Washed'),
          roastLevel: String(b.roastLevel ?? 'Light'),
          roastDate: String(b.roastDate ?? new Date().toISOString().slice(0, 10)),
          initialWeightG: initW,
          remainingWeightG: Number(b.remainingWeightG ?? initW),
          notes: String(b.notes ?? ''),
        });
        return sendJson(res, 201, { bean: created });
      }
      const beanMatch = path.match(/^\/api\/beans\/(\d+)$/);
      if (beanMatch) {
        const id = Number(beanMatch[1]);
        if (method === 'PATCH') {
          const b = await readJsonBody(req);
          const updated = db.updateBean(id, b as Partial<Parameters<BrewFlowDb['updateBean']>[1]>);
          return updated ? sendJson(res, 200, { bean: updated }) : sendJson(res, 404, { error: 'Bean not found' });
        }
        if (method === 'DELETE') {
          return db.deleteBean(id) ? sendJson(res, 200, { deleted: true }) : sendJson(res, 404, { error: 'Bean not found' });
        }
      }

      // Recipes CRUD
      if (path === '/api/recipes' && method === 'GET') {
        return sendJson(res, 200, { recipes: db.listRecipes() });
      }
      if (path === '/api/recipes' && method === 'POST') {
        const b = await readJsonBody(req);
        if (!b.name || !Array.isArray(b.stages) || b.stages.length === 0) {
          return sendJson(res, 400, { error: 'name and non-empty stages are required' });
        }
        const created = db.createRecipe({
          name: String(b.name),
          author: String(b.author ?? 'Home Barista'),
          method: String(b.method ?? 'V60 02'),
          doseG: Number(b.doseG ?? 18),
          targetWaterG: Number(b.targetWaterG ?? 270),
          waterTempC: Number(b.waterTempC ?? 92),
          grindSetting: String(b.grindSetting ?? 'Medium'),
          description: String(b.description ?? ''),
          stages: b.stages as RecipeStage[],
        });
        return sendJson(res, 201, { recipe: created });
      }
      const recipeMatch = path.match(/^\/api\/recipes\/(\d+)$/);
      if (recipeMatch && method === 'DELETE') {
        const id = Number(recipeMatch[1]);
        return db.deleteRecipe(id)
          ? sendJson(res, 200, { deleted: true })
          : sendJson(res, 400, { error: 'Recipe not found or is built-in' });
      }

      // Brews CRUD
      if (path === '/api/brews' && method === 'GET') {
        return sendJson(res, 200, { brews: db.listBrews() });
      }
      if (path === '/api/brews' && method === 'POST') {
        const b = await readJsonBody(req);
        if (!b.title) return sendJson(res, 400, { error: 'title is required' });
        const curve = Array.isArray(b.curve) && b.curve.length > 0
          ? (b.curve as TelemetryPoint[])
          : hub.getCurve();
        const created = db.createBrew({
          title: String(b.title),
          beanId: b.beanId ? Number(b.beanId) : null,
          recipeId: b.recipeId ? Number(b.recipeId) : null,
          doseG: Number(b.doseG ?? 20),
          finalWeightG: Number(b.finalWeightG ?? 0),
          durationMs: Number(b.durationMs ?? 0),
          waterTempC: Number(b.waterTempC ?? 92),
          grindSetting: String(b.grindSetting ?? ''),
          scores: (b.scores as FlavorScores) ?? {
            acidity: 8, sweetness: 8, body: 7.5, clarity: 8.5, aftertaste: 8, balance: 8,
          },
          tastingNotes: String(b.tastingNotes ?? ''),
          source: (b.source === 'hardware' || b.source === 'manual') ? b.source : 'simulator',
          curve,
          deductBean: b.deductBean !== false,
        });
        return sendJson(res, 201, { brew: created });
      }
      const brewMatch = path.match(/^\/api\/brews\/(\d+)$/);
      if (brewMatch) {
        const id = Number(brewMatch[1]);
        if (method === 'GET') {
          const item = db.getBrew(id);
          return item ? sendJson(res, 200, { brew: item }) : sendJson(res, 404, { error: 'Brew not found' });
        }
        if (method === 'PATCH') {
          const b = await readJsonBody(req);
          const updated = db.updateBrewScores(
            id,
            (b.scores as FlavorScores) ?? {
              acidity: 8, sweetness: 8, body: 8, clarity: 8, aftertaste: 8, balance: 8,
            },
            b.tastingNotes !== undefined ? String(b.tastingNotes) : undefined,
            b.title !== undefined ? String(b.title) : undefined,
          );
          return updated ? sendJson(res, 200, { brew: updated }) : sendJson(res, 404, { error: 'Brew not found' });
        }
        if (method === 'DELETE') {
          return db.deleteBrew(id) ? sendJson(res, 200, { deleted: true }) : sendJson(res, 404, { error: 'Brew not found' });
        }
      }

      // Simulator control API
      if (path === '/api/simulator/status' && method === 'GET') {
        return sendJson(res, 200, { status: hub.getSimulatorStatus(), curve: hub.getCurve() });
      }
      if (path === '/api/simulator/start' && method === 'POST') {
        const b = await readJsonBody(req);
        const status = hub.startSimulator({
          recipeSlug: b.recipeSlug ? String(b.recipeSlug) : undefined,
          speed: b.speed ? Number(b.speed) : undefined,
        });
        return sendJson(res, 200, { status });
      }
      if (path === '/api/simulator/pause' && method === 'POST') {
        return sendJson(res, 200, { status: hub.pauseSimulator() });
      }
      if (path === '/api/simulator/speed' && method === 'POST') {
        const b = await readJsonBody(req);
        return sendJson(res, 200, { status: hub.setSimulatorSpeed(Number(b.speed ?? 4)) });
      }
      if (path === '/api/simulator/reset' && method === 'POST') {
        const b = await readJsonBody(req);
        return sendJson(res, 200, { status: hub.resetSimulator(b.recipeSlug ? String(b.recipeSlug) : undefined) });
      }
      if (path === '/api/simulator/complete' && method === 'POST') {
        const b = await readJsonBody(req);
        return sendJson(res, 200, hub.instantCompleteSimulator(b.recipeSlug ? String(b.recipeSlug) : undefined));
      }

      if (path.startsWith('/api/')) {
        return sendJson(res, 404, { error: 'API route not found' });
      }

      // --- Static SPA serving ---
      if (staticRoot && existsSync(staticRoot)) {
        const safeRel = normalize(path).replace(/^(\.\.(\/|\\|$))+/, '');
        let filePath = join(staticRoot, safeRel === '/' ? 'index.html' : safeRel);
        if (!filePath.startsWith(staticRoot) || !existsSync(filePath) || statSync(filePath).isDirectory()) {
          filePath = join(staticRoot, 'index.html');
        }
        if (existsSync(filePath)) {
          const content = readFileSync(filePath);
          const ext = extname(filePath);
          res.writeHead(200, {
            'Content-Type': MIME[ext] || 'application/octet-stream',
            'Content-Length': content.length,
          });
          res.end(content);
          return;
        }
      }

      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Not found');
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Internal server error';
      sendJson(res, 500, { error: message });
    }
  });

  const hub = new TelemetryHub(server, db);

  return {
    server,
    db,
    hub,
    close: async () => {
      hub.close();
      await new Promise<void>((resolveClose) => server.close(() => resolveClose()));
      db.close();
    },
  };
}
