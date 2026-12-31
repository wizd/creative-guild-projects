/**
 * GuildFeeder #26 — Local ESP32 Hardware Simulator (Node.js 22 + TypeScript)
 *
 * Directly serves firmware/main/web/index.html and faithfully mirrors every
 * REST endpoint in firmware/main/web_server.c & web_api.c for local UI/API
 * testing without physical ESP32 hardware.
 */

import http, { type IncomingMessage, type ServerResponse } from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import crypto from 'node:crypto';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WEB_INDEX_PATH = path.resolve(__dirname, '../../firmware/main/web/index.html');

export interface ScheduleItem {
  id: number;
  enabled: boolean;
  hour: number;
  minute: number;
  days_mask: number;
  portions: number;
  label: string;
}

export interface FeedLogEntry {
  seq: number;
  timestamp: number;
  source: 'schedule' | 'button' | 'web' | 'app';
  schedule_id: number;
  portions: number;
  grams_est: number;
  open_ms: number;
  food_low: boolean;
  result: 'ok' | 'low_food_warn' | 'busy' | 'error';
}

export interface FeederSettings {
  closed_deg: number;
  open_deg: number;
  portion_ms: number;
  grams_per_portion: number;
  default_portions: number;
  anti_jam_enabled: boolean;
  buzzer_enabled: boolean;
  ir_mode: 'digital' | 'analog';
  ir_low_active_high: boolean;
  ir_adc_threshold_mv: number;
  ir_adc_hysteresis_mv: number;
  timezone: string;
  api_token: string;
}

export class FeederSimulator {
  public settings: FeederSettings = {
    closed_deg: 0,
    open_deg: 80,
    portion_ms: 650,
    grams_per_portion: 10,
    default_portions: 1,
    anti_jam_enabled: true,
    buzzer_enabled: true,
    ir_mode: 'digital',
    ir_low_active_high: true,
    ir_adc_threshold_mv: 1650,
    ir_adc_hysteresis_mv: 150,
    timezone: 'CST-8',
    api_token: '',
  };

  public network = {
    state: 'sta_connected' as 'idle' | 'ap_portal' | 'sta_connecting' | 'sta_connected',
    ssid: 'MakerGuild-2.4G',
    ap_ssid: 'GuildFeeder-ABCD',
    ip: '192.168.1.126',
    rssi: -52,
    ntp_synced: true,
  };

  public food = {
    low: false,
    raw_digital: false,
    adc_mv: 780,
  };

  public servo = {
    busy: false,
    current_deg: 0,
    pwm_attached: false,
    total_cycles: 6,
  };

  public schedules: ScheduleItem[] = [
    { id: 1, enabled: true, hour: 8, minute: 0, days_mask: 127, portions: 2, label: '早餐' },
    { id: 2, enabled: true, hour: 18, minute: 30, days_mask: 127, portions: 2, label: '晚餐' },
  ];

  public logs: FeedLogEntry[] = [];
  private nextSeq = 1;

  constructor() {
    const now = Math.floor(Date.now() / 1000);
    // Seed realistic historical feed entries across past 6 days + today
    const seed: Array<{ daysAgo: number; src: FeedLogEntry['source']; p: number; sid: number; low?: boolean }> = [
      { daysAgo: 5, src: 'schedule', p: 4, sid: 1 },
      { daysAgo: 4, src: 'schedule', p: 4, sid: 1 },
      { daysAgo: 3, src: 'schedule', p: 3, sid: 2 },
      { daysAgo: 2, src: 'button', p: 4, sid: 0 },
      { daysAgo: 1, src: 'schedule', p: 5, sid: 1 },
      { daysAgo: 0, src: 'schedule', p: 2, sid: 1 },
    ];
    for (const s of seed) {
      this.logs.push({
        seq: this.nextSeq++,
        timestamp: now - s.daysAgo * 86400 - 3600,
        source: s.src,
        schedule_id: s.sid,
        portions: s.p,
        grams_est: s.p * this.settings.grams_per_portion,
        open_ms: Math.min(5000, s.p * this.settings.portion_ms),
        food_low: Boolean(s.low),
        result: s.low ? 'low_food_warn' : 'ok',
      });
    }
  }

  public computeStats() {
    const now = new Date();
    const todayStart = Math.floor(new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime() / 1000);
    const daily_grams_7d = [0, 0, 0, 0, 0, 0, 0];
    let today_feeds = 0;
    let today_portions = 0;
    let today_grams = 0;

    for (const e of this.logs) {
      if (e.result !== 'ok' && e.result !== 'low_food_warn') continue;
      const diffDays = e.timestamp >= todayStart ? 0 : -Math.ceil((todayStart - e.timestamp) / 86400);
      if (diffDays === 0) {
        today_feeds++;
        today_portions += e.portions;
        today_grams += e.grams_est;
        daily_grams_7d[6] += e.grams_est;
      } else if (diffDays < 0 && diffDays >= -6) {
        daily_grams_7d[6 + diffDays] += e.grams_est;
      }
    }
    return {
      today_feeds,
      today_portions,
      today_grams,
      total_feeds: this.logs.length,
      daily_grams_7d,
    };
  }

  public computeNextSchedule() {
    const now = new Date();
    const nowMin = now.getHours() * 60 + now.getMinutes();
    const nowWday = now.getDay();
    let best: { id: number; hour: number; minute: number; portions: number; minutes_until: number; label: string } | null = null;

    for (const s of this.schedules) {
      if (!s.enabled || (s.days_mask & 0x7f) === 0) continue;
      const schedMin = s.hour * 60 + s.minute;
      for (let dayOff = 0; dayOff <= 7; dayOff++) {
        const wday = (nowWday + dayOff) % 7;
        if ((s.days_mask & (1 << wday)) === 0) continue;
        const delta = dayOff * 1440 + (schedMin - nowMin);
        if (delta <= 0) continue;
        if (!best || delta < best.minutes_until) {
          best = { id: s.id, hour: s.hour, minute: s.minute, portions: s.portions, minutes_until: delta, label: s.label };
        }
        break;
      }
    }
    return best;
  }

  public getStatus() {
    const now = new Date();
    const pad = (n: number) => String(n).padStart(2, '0');
    const iso_time = this.network.ntp_synced
      ? `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`
      : '未同步';
    return {
      model: 'GuildFeeder-500ml-#26',
      fw_version: '1.0.0',
      auth_required: this.settings.api_token.length > 0,
      network: {
        ...this.network,
        unix_time: Math.floor(now.getTime() / 1000),
        iso_time,
      },
      food: {
        ...this.food,
        ir_mode: this.settings.ir_mode,
      },
      servo: {
        ...this.servo,
        closed_deg: this.settings.closed_deg,
        open_deg: this.settings.open_deg,
      },
      stats: this.computeStats(),
      next_schedule: this.computeNextSchedule(),
    };
  }

  public dispense(portions: number, source: FeedLogEntry['source'], scheduleId = 0): FeedLogEntry {
    const p = Math.max(1, Math.min(10, Math.round(portions)));
    const open_ms = Math.min(5000, p * this.settings.portion_ms);
    const grams_est = p * this.settings.grams_per_portion;
    this.servo.total_cycles++;
    this.servo.current_deg = this.settings.closed_deg;

    const entry: FeedLogEntry = {
      seq: this.nextSeq++,
      timestamp: Math.floor(Date.now() / 1000),
      source,
      schedule_id: scheduleId,
      portions: p,
      grams_est,
      open_ms,
      food_low: this.food.low,
      result: this.food.low ? 'low_food_warn' : 'ok',
    };
    this.logs.push(entry);
    if (this.logs.length > 100) {
      this.logs.shift();
    }
    return entry;
  }

  public upsertSchedule(input: Partial<ScheduleItem>): ScheduleItem {
    const hour = Number(input.hour);
    const minute = Number(input.minute);
    const portions = Number(input.portions ?? 1);
    const days_mask = Number(input.days_mask ?? 127) & 0x7f;
    if (!Number.isInteger(hour) || hour < 0 || hour > 23 || !Number.isInteger(minute) || minute < 0 || minute > 59) {
      throw new Error('Invalid time');
    }
    if (!Number.isInteger(portions) || portions < 1 || portions > 10 || days_mask === 0) {
      throw new Error('Invalid portions or days_mask');
    }
    const label = String(input.label ?? `${String(hour).padStart(2, '0')}:${String(minute).padStart(2, '0')} 喂食`).slice(0, 27);
    const enabled = input.enabled !== false;

    const existing = input.id ? this.schedules.find((s) => s.id === Number(input.id)) : undefined;
    if (existing) {
      Object.assign(existing, { enabled, hour, minute, days_mask, portions, label });
      return existing;
    }
    if (this.schedules.length >= 12) {
      throw new Error('Schedule limit reached (12)');
    }
    let nextId = 1;
    while (this.schedules.some((s) => s.id === nextId)) nextId++;
    const item: ScheduleItem = { id: nextId, enabled, hour, minute, days_mask, portions, label };
    this.schedules.push(item);
    return item;
  }

  public deleteSchedule(id: number): boolean {
    const idx = this.schedules.findIndex((s) => s.id === id);
    if (idx < 0) return false;
    this.schedules.splice(idx, 1);
    return true;
  }

  public formatLogsCsv(): string {
    const header = 'seq,timestamp,iso_time,source,schedule_id,portions,grams_est,open_ms,food_low,result\n';
    const rows = [...this.logs].reverse().map((e) => {
      const iso = new Date(e.timestamp * 1000).toISOString().replace('T', ' ').slice(0, 19);
      return `${e.seq},${e.timestamp},${iso},${e.source},${e.schedule_id},${e.portions},${e.grams_est},${e.open_ms},${e.food_low},${e.result}`;
    });
    return header + rows.join('\n') + (rows.length ? '\n' : '');
  }

  public getPublicSettings() {
    const { api_token, ...rest } = this.settings;
    return { ...rest, api_token_set: api_token.length > 0 };
  }

  public updateSettings(patch: Record<string, unknown>) {
    const clamp = (v: unknown, min: number, max: number, fb: number) => {
      const n = Number(v);
      return Number.isFinite(n) ? Math.max(min, Math.min(max, Math.round(n))) : fb;
    };
    if ('closed_deg' in patch) this.settings.closed_deg = clamp(patch.closed_deg, 0, 120, this.settings.closed_deg);
    if ('open_deg' in patch) this.settings.open_deg = clamp(patch.open_deg, 0, 120, this.settings.open_deg);
    if ('portion_ms' in patch) this.settings.portion_ms = clamp(patch.portion_ms, 150, 3000, this.settings.portion_ms);
    if ('grams_per_portion' in patch) this.settings.grams_per_portion = clamp(patch.grams_per_portion, 1, 100, this.settings.grams_per_portion);
    if ('default_portions' in patch) this.settings.default_portions = clamp(patch.default_portions, 1, 10, this.settings.default_portions);
    if (typeof patch.anti_jam_enabled === 'boolean') this.settings.anti_jam_enabled = patch.anti_jam_enabled;
    if (typeof patch.buzzer_enabled === 'boolean') this.settings.buzzer_enabled = patch.buzzer_enabled;
    if (patch.ir_mode === 'analog' || patch.ir_mode === 'digital') this.settings.ir_mode = patch.ir_mode;
    if (typeof patch.ir_low_active_high === 'boolean') this.settings.ir_low_active_high = patch.ir_low_active_high;
    if ('ir_adc_threshold_mv' in patch) this.settings.ir_adc_threshold_mv = clamp(patch.ir_adc_threshold_mv, 200, 3100, this.settings.ir_adc_threshold_mv);
    if ('ir_adc_hysteresis_mv' in patch) this.settings.ir_adc_hysteresis_mv = clamp(patch.ir_adc_hysteresis_mv, 0, 600, this.settings.ir_adc_hysteresis_mv);
    if (typeof patch.timezone === 'string' && patch.timezone.trim()) this.settings.timezone = patch.timezone.trim().slice(0, 47);
    if (typeof patch.api_token === 'string') this.settings.api_token = patch.api_token.slice(0, 47);
    return this.getPublicSettings();
  }

  public checkAuth(req: IncomingMessage): boolean {
    if (!this.settings.api_token) return true;
    const provided = String(req.headers['x-api-token'] ?? '');
    const a = Buffer.from(this.settings.api_token);
    const b = Buffer.from(provided);
    return a.length === b.length && crypto.timingSafeEqual(a, b);
  }
}

function readBody(req: IncomingMessage): Promise<string> {
  return new Promise((resolve, reject) => {
    let data = '';
    req.on('data', (chunk) => {
      data += chunk;
      if (data.length > 8192) reject(new Error('Body too large'));
    });
    req.on('end', () => resolve(data));
    req.on('error', reject);
  });
}

function sendJson(res: ServerResponse, status: number, payload: unknown) {
  const body = JSON.stringify(payload);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  });
  res.end(body);
}

export function createSimulatorServer(sim = new FeederSimulator()) {
  const html = fs.readFileSync(WEB_INDEX_PATH, 'utf-8');

  const server = http.createServer(async (req, res) => {
    const url = new URL(req.url ?? '/', 'http://127.0.0.1');
    const method = req.method ?? 'GET';

    try {
      if (method === 'GET' && url.pathname === '/') {
        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-cache' });
        res.end(html);
        return;
      }

      if (method === 'GET' && url.pathname === '/health') {
        sendJson(res, 200, { ok: true, model: 'GuildFeeder-500ml-#26' });
        return;
      }

      if (method === 'GET' && url.pathname === '/api/status') {
        sendJson(res, 200, sim.getStatus());
        return;
      }

      if (method === 'POST' && url.pathname === '/api/feed') {
        if (!sim.checkAuth(req)) return sendJson(res, 401, { ok: false, error: 'unauthorized' });
        const raw = await readBody(req);
        const body = raw ? JSON.parse(raw) : {};
        const portions = Number(body.portions ?? 1);
        if (!Number.isInteger(portions) || portions < 1 || portions > 10) {
          return sendJson(res, 400, { ok: false, error: 'invalid portions' });
        }
        const src = (['web', 'app', 'button', 'schedule'].includes(body.source) ? body.source : 'web') as FeedLogEntry['source'];
        const entry = sim.dispense(portions, src, 0);
        sendJson(res, 200, { ok: true, result: entry.result, entry });
        return;
      }

      if (method === 'GET' && url.pathname === '/api/schedules') {
        sendJson(res, 200, { schedules: sim.schedules, max_schedules: 12 });
        return;
      }

      if (method === 'POST' && url.pathname === '/api/schedules') {
        if (!sim.checkAuth(req)) return sendJson(res, 401, { ok: false, error: 'unauthorized' });
        const body = JSON.parse(await readBody(req));
        sim.upsertSchedule(body);
        sendJson(res, 200, { schedules: sim.schedules, max_schedules: 12 });
        return;
      }

      if (method === 'DELETE' && url.pathname === '/api/schedules') {
        if (!sim.checkAuth(req)) return sendJson(res, 401, { ok: false, error: 'unauthorized' });
        const id = Number(url.searchParams.get('id'));
        if (!sim.deleteSchedule(id)) return sendJson(res, 404, { ok: false, error: 'not found' });
        sendJson(res, 200, { schedules: sim.schedules, max_schedules: 12 });
        return;
      }

      if (method === 'GET' && url.pathname === '/api/logs') {
        const limit = Math.max(1, Math.min(100, Number(url.searchParams.get('limit') ?? 50)));
        const list = [...sim.logs].reverse().slice(0, limit);
        sendJson(res, 200, { logs: list, stats: sim.computeStats() });
        return;
      }

      if (method === 'GET' && url.pathname === '/api/logs.csv') {
        res.writeHead(200, {
          'Content-Type': 'text/csv; charset=utf-8',
          'Content-Disposition': 'attachment; filename="feeder_logs.csv"',
        });
        res.end(sim.formatLogsCsv());
        return;
      }

      if (method === 'DELETE' && url.pathname === '/api/logs') {
        if (!sim.checkAuth(req)) return sendJson(res, 401, { ok: false, error: 'unauthorized' });
        sim.logs = [];
        sendJson(res, 200, { ok: true });
        return;
      }

      if (method === 'GET' && url.pathname === '/api/settings') {
        sendJson(res, 200, sim.getPublicSettings());
        return;
      }

      if (method === 'POST' && url.pathname === '/api/settings') {
        if (!sim.checkAuth(req)) return sendJson(res, 401, { ok: false, error: 'unauthorized' });
        const body = JSON.parse(await readBody(req));
        sendJson(res, 200, sim.updateSettings(body));
        return;
      }

      if (method === 'POST' && url.pathname === '/api/servo/test') {
        if (!sim.checkAuth(req)) return sendJson(res, 401, { ok: false, error: 'unauthorized' });
        const body = JSON.parse(await readBody(req));
        let angle = sim.settings.closed_deg;
        if (body.action === 'close') angle = sim.settings.closed_deg;
        else if (body.action === 'open') angle = sim.settings.open_deg;
        else if (body.action === 'half') angle = Math.round((sim.settings.closed_deg + sim.settings.open_deg) / 2);
        else if (typeof body.angle === 'number' && body.angle >= 0 && body.angle <= 120) angle = Math.round(body.angle);
        else return sendJson(res, 400, { ok: false, error: 'invalid servo test request' });
        sim.servo.current_deg = angle;
        sendJson(res, 200, { ok: true, angle });
        return;
      }

      if (method === 'GET' && url.pathname === '/api/wifi/scan') {
        sendJson(res, 200, {
          networks: [
            { ssid: 'MakerGuild-2.4G', rssi: -46, open: false },
            { ssid: 'PetHome-IoT', rssi: -63, open: false },
            { ssid: 'Studio-Guest', rssi: -74, open: true },
          ],
        });
        return;
      }

      if (method === 'POST' && url.pathname === '/api/wifi/connect') {
        if (!sim.checkAuth(req)) return sendJson(res, 401, { ok: false, error: 'unauthorized' });
        const body = JSON.parse(await readBody(req));
        if (!body.ssid) return sendJson(res, 400, { ok: false, error: 'missing ssid' });
        sim.network.ssid = String(body.ssid).slice(0, 32);
        sim.network.state = 'sta_connected';
        sim.network.ip = '192.168.1.126';
        sim.network.ntp_synced = true;
        sendJson(res, 200, { ok: true, message: 'connecting' });
        return;
      }

      if (method === 'POST' && url.pathname === '/api/wifi/reset') {
        if (!sim.checkAuth(req)) return sendJson(res, 401, { ok: false, error: 'unauthorized' });
        sim.network.state = 'ap_portal';
        sim.network.ssid = '';
        sim.network.ip = '192.168.4.1';
        sendJson(res, 200, { ok: true, message: 'ap_portal' });
        return;
      }

      // Simulator-only hardware injection endpoints for QA / E2E tests
      if (method === 'POST' && url.pathname === '/api/sim/ir') {
        const body = JSON.parse(await readBody(req));
        sim.food.low = Boolean(body.low);
        sim.food.raw_digital = Boolean(body.low);
        sim.food.adc_mv = typeof body.adc_mv === 'number' ? body.adc_mv : (body.low ? 2450 : 760);
        sendJson(res, 200, { ok: true, food: sim.food });
        return;
      }

      if (method === 'POST' && url.pathname === '/api/sim/button') {
        const body = JSON.parse(await readBody(req));
        if (body.long_press) {
          sim.network.state = 'ap_portal';
          sim.network.ip = '192.168.4.1';
          sendJson(res, 200, { ok: true, action: 'wifi_reset' });
        } else {
          const entry = sim.dispense(sim.settings.default_portions, 'button', 0);
          sendJson(res, 200, { ok: true, action: 'feed', entry });
        }
        return;
      }

      sendJson(res, 404, { ok: false, error: 'not found' });
    } catch (err) {
      sendJson(res, 400, { ok: false, error: err instanceof Error ? err.message : 'bad request' });
    }
  });

  return { server, sim };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.PORT ?? 8080);
  const { server } = createSimulatorServer();
  server.listen(port, '127.0.0.1', () => {
    console.log(`GuildFeeder #26 Simulator listening on http://127.0.0.1:${port}`);
  });
}
