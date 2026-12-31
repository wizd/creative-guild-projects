import type { Server as HttpServer } from 'node:http';
import { WebSocket, WebSocketServer } from 'ws';

import type { Recipe, SimulatorStatus, TelemetryFrame, TelemetryPoint } from '../shared/types.js';
import type { BrewFlowDb } from './db.js';
import { buildSimTelemetryFrame, evaluatePourOverAt, generateFullCurve } from './simulator.js';

export class TelemetryHub {
  private wss: WebSocketServer;
  private db: BrewFlowDb;
  private clients = new Set<WebSocket>();
  private devices = new Map<string, { ws: WebSocket; lastSeenMs: number }>();

  // Built-in server-synchronized pour-over simulator
  private simTimer: NodeJS.Timeout | null = null;
  private simRunning = false;
  private simPaused = false;
  private simRecipeSlug = 'kasuya-46';
  private simSpeed = 4;
  private simElapsedMs = 0;
  private simTotalDurationMs = 215000;
  private simCurve: TelemetryPoint[] = [];
  private simCompleted = false;
  private latestFrame: TelemetryFrame | null = null;

  constructor(httpServer: HttpServer, db: BrewFlowDb) {
    this.db = db;
    this.wss = new WebSocketServer({ server: httpServer, path: '/ws' });
    this.wss.on('connection', (ws) => this.handleConnection(ws));
  }

  private handleConnection(ws: WebSocket): void {
    this.clients.add(ws);

    // Send initial snapshot so newly opened browsers immediately render state
    ws.send(JSON.stringify({
      type: 'snapshot',
      status: this.getSimulatorStatus(),
      latest: this.latestFrame,
      curve: this.simCurve,
      connectedDevices: this.getConnectedDeviceIds(),
    }));

    ws.on('message', (raw) => {
      try {
        const msg = JSON.parse(raw.toString('utf8')) as Record<string, unknown>;
        if (msg.type === 'telemetry') {
          const frame = msg as unknown as TelemetryFrame;
          const devId = String(frame.deviceId || 'brewflow-hw');
          this.devices.set(devId, { ws, lastSeenMs: Date.now() });
          this.latestFrame = { ...frame, source: frame.source ?? 'hardware' };
          if (frame.state === 'pouring' || frame.weightG > 0.5) {
            this.simCurve.push({
              tsMs: frame.timerMs || frame.tsMs,
              weightG: frame.weightG,
              flowRateGps: frame.flowRateGps,
            });
            if (this.simCurve.length > 1200) this.simCurve.shift();
          }
          this.broadcast(JSON.stringify(this.latestFrame), ws);
        } else if (msg.type === 'command') {
          // Forward scale commands (tare / timer_toggle / timer_reset) to hardware scales
          const payload = JSON.stringify(msg);
          for (const [, dev] of this.devices) {
            if (dev.ws.readyState === WebSocket.OPEN) {
              dev.ws.send(payload);
            }
          }
        }
      } catch {
        // Ignore malformed frames safely
      }
    });

    ws.on('close', () => {
      this.clients.delete(ws);
      for (const [id, dev] of this.devices.entries()) {
        if (dev.ws === ws) this.devices.delete(id);
      }
    });
  }

  private broadcast(payload: string, exclude?: WebSocket): void {
    for (const c of this.clients) {
      if (c !== exclude && c.readyState === WebSocket.OPEN) {
        c.send(payload);
      }
    }
  }

  private resolveRecipe(slug?: string): Recipe {
    const targetSlug = slug || this.simRecipeSlug;
    return (
      this.db.getRecipeBySlug(targetSlug) ??
      this.db.listRecipes()[0]
    );
  }

  startSimulator(opts?: { recipeSlug?: string; speed?: number }): SimulatorStatus {
    if (opts?.recipeSlug) this.simRecipeSlug = opts.recipeSlug;
    if (opts?.speed) this.simSpeed = Math.max(1, Math.min(20, Number(opts.speed)));
    const recipe = this.resolveRecipe(this.simRecipeSlug);
    const stages = recipe.stages;
    this.simTotalDurationMs = (stages.length > 0 ? stages[stages.length - 1].endSec : 180) * 1000;

    if (this.simCompleted || !this.simRunning) {
      if (this.simCompleted) {
        this.simElapsedMs = 0;
        this.simCurve = [];
        this.simCompleted = false;
      }
    }
    this.simRunning = true;
    this.simPaused = false;

    if (this.simTimer) clearInterval(this.simTimer);
    this.simTimer = setInterval(() => this.tickSimulator(), 100);
    this.tickSimulator();
    return this.getSimulatorStatus();
  }

  pauseSimulator(): SimulatorStatus {
    this.simPaused = !this.simPaused;
    this.broadcastStatus();
    return this.getSimulatorStatus();
  }

  setSimulatorSpeed(speed: number): SimulatorStatus {
    this.simSpeed = Math.max(1, Math.min(20, Number(speed) || 4));
    this.broadcastStatus();
    return this.getSimulatorStatus();
  }

  resetSimulator(recipeSlug?: string): SimulatorStatus {
    if (this.simTimer) {
      clearInterval(this.simTimer);
      this.simTimer = null;
    }
    if (recipeSlug) this.simRecipeSlug = recipeSlug;
    const recipe = this.resolveRecipe(this.simRecipeSlug);
    this.simTotalDurationMs = (recipe.stages.length > 0 ? recipe.stages[recipe.stages.length - 1].endSec : 180) * 1000;
    this.simRunning = false;
    this.simPaused = false;
    this.simElapsedMs = 0;
    this.simCompleted = false;
    this.simCurve = [];
    this.latestFrame = buildSimTelemetryFrame(recipe.stages, 0, false);
    this.broadcast(JSON.stringify({
      type: 'reset',
      status: this.getSimulatorStatus(),
      latest: this.latestFrame,
    }));
    return this.getSimulatorStatus();
  }

  instantCompleteSimulator(recipeSlug?: string): { status: SimulatorStatus; curve: TelemetryPoint[] } {
    if (this.simTimer) {
      clearInterval(this.simTimer);
      this.simTimer = null;
    }
    if (recipeSlug) this.simRecipeSlug = recipeSlug;
    const recipe = this.resolveRecipe(this.simRecipeSlug);
    this.simTotalDurationMs = (recipe.stages.length > 0 ? recipe.stages[recipe.stages.length - 1].endSec : 180) * 1000;
    this.simCurve = generateFullCurve(recipe.stages, 1, 0.4);
    this.simElapsedMs = this.simTotalDurationMs;
    this.simRunning = false;
    this.simPaused = false;
    this.simCompleted = true;
    this.latestFrame = buildSimTelemetryFrame(recipe.stages, this.simTotalDurationMs, true);
    const status = this.getSimulatorStatus();
    this.broadcast(JSON.stringify({
      type: 'snapshot',
      status,
      latest: this.latestFrame,
      curve: this.simCurve,
      connectedDevices: this.getConnectedDeviceIds(),
    }));
    return { status, curve: this.simCurve };
  }

  private tickSimulator(): void {
    if (!this.simRunning || this.simPaused) return;
    const recipe = this.resolveRecipe(this.simRecipeSlug);
    this.simElapsedMs = Math.min(this.simTotalDurationMs, this.simElapsedMs + 100 * this.simSpeed);
    const done = this.simElapsedMs >= this.simTotalDurationMs;
    const frame = buildSimTelemetryFrame(recipe.stages, this.simElapsedMs, done);
    this.latestFrame = frame;

    const lastPt = this.simCurve[this.simCurve.length - 1];
    if (!lastPt || frame.tsMs - lastPt.tsMs >= 500 || done) {
      const ev = evaluatePourOverAt(recipe.stages, frame.tsMs / 1000, 0.4);
      this.simCurve.push({
        tsMs: frame.tsMs,
        weightG: frame.weightG,
        flowRateGps: frame.flowRateGps,
        stageIndex: ev.stageIndex,
      });
    }

    this.broadcast(JSON.stringify(frame));
    if (done) {
      this.simRunning = false;
      this.simCompleted = true;
      if (this.simTimer) {
        clearInterval(this.simTimer);
        this.simTimer = null;
      }
      this.broadcastStatus();
    }
  }

  private broadcastStatus(): void {
    this.broadcast(JSON.stringify({
      type: 'status',
      status: this.getSimulatorStatus(),
      connectedDevices: this.getConnectedDeviceIds(),
    }));
  }

  getSimulatorStatus(): SimulatorStatus {
    const recipe = this.resolveRecipe(this.simRecipeSlug);
    const ev = evaluatePourOverAt(recipe.stages, this.simElapsedMs / 1000, 0.4);
    return {
      running: this.simRunning,
      paused: this.simPaused,
      recipeSlug: recipe.slug,
      speed: this.simSpeed,
      elapsedMs: this.simElapsedMs,
      totalDurationMs: this.simTotalDurationMs,
      currentWeightG: ev.weightG,
      currentFlowGps: this.simCompleted ? 0 : ev.flowRateGps,
      currentStageLabel: ev.stageLabel,
      completed: this.simCompleted,
    };
  }

  getCurve(): TelemetryPoint[] {
    return this.simCurve;
  }

  getConnectedDeviceIds(): string[] {
    return Array.from(this.devices.keys());
  }

  getClientCount(): number {
    return this.clients.size;
  }

  close(): void {
    if (this.simTimer) clearInterval(this.simTimer);
    for (const c of this.clients) {
      c.terminate();
    }
    this.wss.close();
  }
}
