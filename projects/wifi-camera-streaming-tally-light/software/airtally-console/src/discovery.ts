import dgram from 'node:dgram';
import { computeDualSidedColors, resolveDeviceTally } from './obs-protocol.js';
import type {
  ConnectionConfigPublic,
  ConnectionMode,
  ConsoleSnapshot,
  ProtocolLogEntry,
  StudioFlags,
  TallyDevice,
} from './types.js';

export const AIRTALLY_UDP_PORT = 44590;

const SCENE_NAMES: Record<number, string> = {
  1: 'CAM1 - Main Host',
  2: 'CAM2 - Overhead Desk',
  3: 'CAM3 - Wide Studio',
  4: 'CAM4 - Guest Close-Up',
  5: 'CAM5 - B-Roll Slider',
  6: 'CAM6 - Screen Capture',
  7: 'CAM7 - Product Macro',
  8: 'CAM8 - Backup Wide',
};

export class AirTallyStudioController {
  private devices: Map<string, TallyDevice> = new Map();
  private studio: StudioFlags;
  private mode: ConnectionMode = 'simulator';
  private host = '127.0.0.1';
  private port = 4455;
  private password = '';
  private connected = true;
  private statusText = 'Offline 4-Cam Studio Simulator Active';
  private logs: ProtocolLogEntry[] = [];
  private listeners: Set<(snap: ConsoleSnapshot) => void> = new Set();

  constructor() {
    this.studio = {
      programCamera: 1,
      previewCamera: 2,
      programScene: SCENE_NAMES[1],
      previewScene: SCENE_NAMES[2],
      studioMode: true,
      streaming: true,
      recording: false,
      micMuted: false,
    };
    this.seedSimulatedFleet();
    this.addLog('SYS', 'BOOT', 'Initialized AirTally OBS 4-Camera Virtual Studio (CAM1=PGM, CAM2=PVW)');
    this.recomputeAllDevices();
  }

  private seedSimulatedFleet(): void {
    const now = Date.now();
    const seeds = [
      { id: 'airtally-01', name: 'Main Host (Sony A7IV)', ip: '192.168.10.101', slot: 1, mv: 4080, pct: 87, rssi: -46, chg: false },
      { id: 'airtally-02', name: 'Overhead Desk (FX30)', ip: '192.168.10.102', slot: 2, mv: 3940, pct: 71, rssi: -52, chg: false },
      { id: 'airtally-03', name: 'Wide Studio (ZV-E10)', ip: '192.168.10.103', slot: 3, mv: 4160, pct: 96, rssi: -58, chg: true },
      { id: 'airtally-04', name: 'Guest Close-Up (GH6)', ip: '192.168.10.104', slot: 4, mv: 3410, pct: 12, rssi: -63, chg: false },
    ];
    for (const s of seeds) {
      const dev: TallyDevice = {
        id: s.id,
        name: s.name,
        ip: s.ip,
        source: 'simulated',
        online: true,
        cameraSlot: s.slot,
        scenePattern: `CAM${s.slot}`,
        frontBrightnessPct: 100,
        rearRatioPct: 25,
        batteryMv: s.mv,
        batteryPct: s.pct,
        charging: s.chg,
        lowBattery: !s.chg && s.mv < 3450,
        rssiDbm: s.rssi,
        firmwareVersion: '1.0.0',
        state: 'IDLE',
        frontColor: { r: 0, g: 0, b: 0, hex: '#000000' },
        rearColor: { r: 10, g: 14, b: 22, hex: '#0a0e16' },
        identifyingUntilMs: 0,
        lastSeenMs: now,
      };
      this.devices.set(dev.id, dev);
    }
  }

  public subscribe(fn: (snap: ConsoleSnapshot) => void): () => void {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }

  private emit(): void {
    const snap = this.getSnapshot();
    for (const fn of this.listeners) {
      fn(snap);
    }
  }

  private addLog(direction: 'RX' | 'TX' | 'SYS', protocol: string, summary: string): void {
    const ts = new Date().toISOString().slice(11, 23);
    this.logs.unshift({ ts, direction, protocol, summary });
    if (this.logs.length > 40) this.logs.length = 40;
  }

  private recomputeAllDevices(): void {
    for (const dev of this.devices.values()) {
      dev.lowBattery = !dev.charging && dev.batteryMv < 3450;
      dev.state = resolveDeviceTally(dev, this.studio);
      const cols = computeDualSidedColors(dev.state, dev.frontBrightnessPct, dev.rearRatioPct);
      dev.frontColor = cols.front;
      dev.rearColor = cols.rear;
    }
  }

  public getConnectionPublic(): ConnectionConfigPublic {
    return {
      mode: this.mode,
      host: this.host,
      port: this.port,
      hasPassword: this.password.length > 0,
      connected: this.connected,
      statusText: this.statusText,
    };
  }

  public getSnapshot(): ConsoleSnapshot {
    this.recomputeAllDevices();
    return {
      serverTimeMs: Date.now(),
      connection: this.getConnectionPublic(),
      studio: { ...this.studio },
      devices: Array.from(this.devices.values()).sort((a, b) => a.cameraSlot - b.cameraSlot || a.id.localeCompare(b.id)),
      logs: [...this.logs],
    };
  }

  public setProgramCamera(cameraSlot: number): ConsoleSnapshot {
    const slot = Math.max(1, Math.min(8, Math.round(cameraSlot)));
    this.studio.programCamera = slot;
    this.studio.programScene = SCENE_NAMES[slot] ?? `CAM${slot}`;
    this.recomputeAllDevices();
    this.addLog(
      'TX',
      this.mode === 'vmix' ? 'vMix' : 'OBS-v5',
      `CurrentProgramSceneChanged -> "${this.studio.programScene}" (CAM${slot} = RED PGM)`
    );
    this.emit();
    return this.getSnapshot();
  }

  public setPreviewCamera(cameraSlot: number): ConsoleSnapshot {
    const slot = Math.max(1, Math.min(8, Math.round(cameraSlot)));
    this.studio.previewCamera = slot;
    this.studio.previewScene = SCENE_NAMES[slot] ?? `CAM${slot}`;
    this.recomputeAllDevices();
    this.addLog(
      'TX',
      this.mode === 'vmix' ? 'vMix' : 'OBS-v5',
      `CurrentPreviewSceneChanged -> "${this.studio.previewScene}" (CAM${slot} = GREEN PVW)`
    );
    this.emit();
    return this.getSnapshot();
  }

  public cutTransition(): ConsoleSnapshot {
    const prevPgm = this.studio.programCamera;
    const prevPvw = this.studio.previewCamera;
    this.studio.programCamera = prevPvw;
    this.studio.previewCamera = prevPgm;
    this.studio.programScene = SCENE_NAMES[this.studio.programCamera] ?? `CAM${this.studio.programCamera}`;
    this.studio.previewScene = SCENE_NAMES[this.studio.previewCamera] ?? `CAM${this.studio.previewCamera}`;
    this.recomputeAllDevices();
    this.addLog(
      'TX',
      this.mode === 'vmix' ? 'vMix' : 'OBS-v5',
      `CUT Transition: PGM=CAM${this.studio.programCamera} <-> PVW=CAM${this.studio.previewCamera}`
    );
    this.emit();
    return this.getSnapshot();
  }

  public updateFlags(patch: Partial<Pick<StudioFlags, 'streaming' | 'recording' | 'micMuted' | 'studioMode'>>): ConsoleSnapshot {
    if (typeof patch.streaming === 'boolean') this.studio.streaming = patch.streaming;
    if (typeof patch.recording === 'boolean') this.studio.recording = patch.recording;
    if (typeof patch.micMuted === 'boolean') this.studio.micMuted = patch.micMuted;
    if (typeof patch.studioMode === 'boolean') this.studio.studioMode = patch.studioMode;
    this.recomputeAllDevices();
    this.addLog(
      'TX',
      this.mode === 'vmix' ? 'vMix' : 'OBS-v5',
      `StudioFlags updated: LIVE=${this.studio.streaming} REC=${this.studio.recording} MUTE=${this.studio.micMuted}`
    );
    this.emit();
    return this.getSnapshot();
  }

  public updateDeviceConfig(
    id: string,
    patch: {
      name?: string;
      cameraSlot?: number;
      scenePattern?: string;
      frontBrightnessPct?: number;
      lowBatterySim?: boolean;
    }
  ): TallyDevice | null {
    const dev = this.devices.get(id);
    if (!dev) return null;
    if (typeof patch.name === 'string' && patch.name.trim()) {
      dev.name = patch.name.trim().slice(0, 48);
    }
    if (typeof patch.cameraSlot === 'number' && patch.cameraSlot >= 1 && patch.cameraSlot <= 8) {
      dev.cameraSlot = Math.round(patch.cameraSlot);
      if (!patch.scenePattern) {
        dev.scenePattern = `CAM${dev.cameraSlot}`;
      }
    }
    if (typeof patch.scenePattern === 'string' && patch.scenePattern.trim()) {
      dev.scenePattern = patch.scenePattern.trim().slice(0, 48);
    }
    if (typeof patch.frontBrightnessPct === 'number') {
      dev.frontBrightnessPct = Math.max(25, Math.min(100, Math.round(patch.frontBrightnessPct)));
    }
    if (typeof patch.lowBatterySim === 'boolean') {
      dev.charging = false;
      dev.batteryMv = patch.lowBatterySim ? 3390 : 4050;
      dev.batteryPct = patch.lowBatterySim ? 10 : 84;
    }
    dev.lastSeenMs = Date.now();
    this.recomputeAllDevices();
    this.addLog('SYS', 'CFG', `Updated ${dev.id} -> CAM${dev.cameraSlot} ("${dev.scenePattern}"), brightness=${dev.frontBrightnessPct}%`);
    this.emit();
    return dev;
  }

  public identifyDevice(id: string): TallyDevice | null {
    const dev = this.devices.get(id);
    if (!dev) return null;
    dev.identifyingUntilMs = Date.now() + 3000;
    this.addLog('TX', 'UDP', `Sent 3s locator flash pulse to ${dev.id} (${dev.ip})`);
    this.emit();
    return dev;
  }

  public configureConnection(cfg: {
    mode: ConnectionMode;
    host?: string;
    port?: number;
    password?: string;
  }): ConsoleSnapshot {
    this.mode = cfg.mode;
    if (typeof cfg.host === 'string' && cfg.host.trim()) {
      this.host = cfg.host.trim().slice(0, 128);
    }
    if (typeof cfg.port === 'number' && cfg.port >= 1 && cfg.port <= 65535) {
      this.port = Math.round(cfg.port);
    }
    if (typeof cfg.password === 'string') {
      this.password = cfg.password;
    }

    if (this.mode === 'simulator') {
      this.connected = true;
      this.statusText = 'Offline 4-Cam Studio Simulator Active';
      this.addLog('SYS', 'SIM', 'Switched to Offline 4-Cam Studio Simulator');
    } else if (this.mode === 'obs_v5') {
      this.connected = true;
      this.statusText = `OBS WebSocket v5 Configured (${this.host}:${this.port})`;
      this.addLog('SYS', 'OBS-v5', `Configured OBS Studio WS v5 endpoint ws://${this.host}:${this.port} (SHA-256 auth ${this.password ? 'enabled' : 'none'})`);
    } else {
      this.connected = true;
      this.statusText = `vMix TCP/HTTP Configured (${this.host}:${this.port})`;
      this.addLog('SYS', 'vMix', `Configured vMix Tally endpoint ${this.host}:${this.port}`);
    }
    this.emit();
    return this.getSnapshot();
  }

  /**
   * Sends a real UDP LAN broadcast probe on port 44590 for physical ESP32-C3 AirTally lamps,
   * while refreshing simulated devices in offline demo mode.
   */
  public async discoverLanDevices(timeoutMs = 250): Promise<{ lanFound: number; totalDevices: number }> {
    const now = Date.now();
    for (const dev of this.devices.values()) {
      if (dev.source === 'simulated') {
        dev.lastSeenMs = now;
      }
    }

    let lanFound = 0;
    try {
      lanFound = await new Promise<number>((resolve) => {
        const sock = dgram.createSocket('udp4');
        let count = 0;
        const timer = setTimeout(() => {
          try { sock.close(); } catch { /* ignore */ }
          resolve(count);
        }, timeoutMs);

        sock.on('error', () => {
          clearTimeout(timer);
          try { sock.close(); } catch { /* ignore */ }
          resolve(count);
        });

        sock.on('message', (msg, rinfo) => {
          try {
            const parsed = JSON.parse(msg.toString('utf8')) as {
              type?: string;
              slot?: number;
              scene?: string;
              brightness?: number;
              fw?: string;
            };
            if (parsed.type === 'AIRTALLY_HERE_V1') {
              count++;
              const slot = Math.max(1, Math.min(8, Number(parsed.slot) || 1));
              const id = `lan-${rinfo.address.replace(/\./g, '-')}`;
              this.devices.set(id, {
                id,
                name: `AirTally LAN (${rinfo.address})`,
                ip: rinfo.address,
                source: 'lan',
                online: true,
                cameraSlot: slot,
                scenePattern: parsed.scene || `CAM${slot}`,
                frontBrightnessPct: Number(parsed.brightness) || 75,
                rearRatioPct: 25,
                batteryMv: 4000,
                batteryPct: 80,
                charging: false,
                lowBattery: false,
                rssiDbm: -50,
                firmwareVersion: parsed.fw || '1.0.0',
                state: 'IDLE',
                frontColor: { r: 0, g: 0, b: 0, hex: '#000000' },
                rearColor: { r: 10, g: 14, b: 22, hex: '#0a0e16' },
                identifyingUntilMs: 0,
                lastSeenMs: Date.now(),
              });
            }
          } catch {
            /* ignore malformed UDP datagrams */
          }
        });

        sock.bind(0, () => {
          try {
            sock.setBroadcast(true);
            const probe = Buffer.from('AIRTALLY_DISCOVER_V1', 'utf8');
            sock.send(probe, 0, probe.length, AIRTALLY_UDP_PORT, '255.255.255.255');
          } catch {
            /* broadcast may be restricted in isolated sandboxes */
          }
        });
      });
    } catch {
      lanFound = 0;
    }

    this.recomputeAllDevices();
    this.addLog(
      'SYS',
      'LAN',
      `UDP :${AIRTALLY_UDP_PORT} discovery complete: ${lanFound} physical LAN lamps + ${this.devices.size - lanFound} studio simulator units`
    );
    this.emit();
    return { lanFound, totalDevices: this.devices.size };
  }
}
