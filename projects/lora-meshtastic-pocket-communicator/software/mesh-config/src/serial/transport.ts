import {
  deriveChannelKeys,
  generateRandomPskHex,
  REGION_PRESETS,
  type DeviceConfig,
  type RegionCode,
} from '../protocol/meshCrypto.js';

export interface SerialNeighbor {
  node_id: number;
  callsign: string;
  lat: number;
  lon: number;
  alt_m: number;
  battery_pct: number;
  rssi: number;
  snr: number;
  hops: number;
}

export interface SerialResponse {
  ok: boolean;
  type?: string;
  data?: unknown;
  error?: string;
}

export interface MeshSerialTransport {
  readonly mode: 'webserial' | 'virtual';
  readonly connected: boolean;
  connect(): Promise<void>;
  disconnect(): Promise<void>;
  sendCommand(cmdObj: Record<string, unknown>): Promise<SerialResponse>;
}

interface WebSerialPortLike {
  open(options: { baudRate: number }): Promise<void>;
  close(): Promise<void>;
  readable: ReadableStream<Uint8Array> | null;
  writable: WritableStream<Uint8Array> | null;
}

interface NavigatorWithSerial {
  serial?: {
    requestPort(options?: { filters?: Array<{ usbVendorId?: number }> }): Promise<WebSerialPortLike>;
  };
}

export function isWebSerialSupported(): boolean {
  const nav = globalThis.navigator as unknown as NavigatorWithSerial | undefined;
  return Boolean(nav && nav.serial && typeof nav.serial.requestPort === 'function');
}

export class WebSerialTransport implements MeshSerialTransport {
  readonly mode = 'webserial' as const;
  private port: WebSerialPortLike | null = null;
  private reader: ReadableStreamDefaultReader<Uint8Array> | null = null;
  private writer: WritableStreamDefaultWriter<Uint8Array> | null = null;
  private rxBuffer = '';
  private decoder = new TextDecoder();
  private encoder = new TextEncoder();

  get connected(): boolean {
    return this.port !== null;
  }

  async connect(): Promise<void> {
    const nav = globalThis.navigator as unknown as NavigatorWithSerial;
    if (!nav?.serial) {
      throw new Error('Web Serial API is not available in this browser. Use Chrome/Edge or Virtual Device mode.');
    }
    this.port = await nav.serial.requestPort({
      filters: [{ usbVendorId: 0x303a }], // Espressif native USB-S3
    });
    await this.port.open({ baudRate: 115200 });
    this.reader = this.port.readable ? this.port.readable.getReader() : null;
    this.writer = this.port.writable ? this.port.writable.getWriter() : null;
  }

  async disconnect(): Promise<void> {
    try {
      await this.reader?.cancel();
      this.reader?.releaseLock();
      this.writer?.releaseLock();
      await this.port?.close();
    } finally {
      this.reader = null;
      this.writer = null;
      this.port = null;
    }
  }

  async sendCommand(cmdObj: Record<string, unknown>): Promise<SerialResponse> {
    if (!this.writer || !this.reader) {
      throw new Error('Serial port not connected');
    }
    const line = JSON.stringify(cmdObj) + '\n';
    await this.writer.write(this.encoder.encode(line));

    const deadline = Date.now() + 3000;
    while (Date.now() < deadline) {
      const nlIdx = this.rxBuffer.indexOf('\n');
      if (nlIdx >= 0) {
        const raw = this.rxBuffer.slice(0, nlIdx).trim();
        this.rxBuffer = this.rxBuffer.slice(nlIdx + 1);
        if (raw) return JSON.parse(raw) as SerialResponse;
      }
      const { value, done } = await this.reader.read();
      if (done) break;
      if (value) this.rxBuffer += this.decoder.decode(value, { stream: true });
    }
    return { ok: false, error: 'Serial response timeout' };
  }
}

export class VirtualMeshDeckTransport implements MeshSerialTransport {
  readonly mode = 'virtual' as const;
  private isOpen = false;
  private config: DeviceConfig;
  private neighbors: SerialNeighbor[] = [
    { node_id: 0x4d440002, callsign: 'RIDGE-02', lat: 31.236, lon: 121.482, alt_m: 412, battery_pct: 89, rssi: -88, snr: 7, hops: 0 },
    { node_id: 0x4d440005, callsign: 'CAMP-05', lat: 31.251, lon: 121.509, alt_m: 645, battery_pct: 74, rssi: -104, snr: -2, hops: 1 },
    { node_id: 0x4d440007, callsign: 'PEAK-07', lat: 31.268, lon: 121.531, alt_m: 980, battery_pct: 92, rssi: -112, snr: -7, hops: 2 },
  ];

  constructor(initialPskHex?: string) {
    this.config = {
      node_id: 0x4d440001,
      callsign: 'BASE-01',
      region: 'EU868',
      freq_hz: 869_525_000,
      sf: 9,
      bw_khz: 125,
      cr: 5,
      tx_power_dbm: 14,
      max_hops: 3,
      beacon_interval_s: 120,
      sleep_timeout_s: 60,
      channel_name: 'PRIMARY',
      channel_hash: 0,
      psk_hex: initialPskHex || generateRandomPskHex(),
    };
  }

  get connected(): boolean {
    return this.isOpen;
  }

  async connect(): Promise<void> {
    const derived = await deriveChannelKeys(this.config.psk_hex, this.config.channel_name);
    this.config.channel_hash = derived.channelHash;
    this.isOpen = true;
  }

  async disconnect(): Promise<void> {
    this.isOpen = false;
  }

  async sendCommand(cmdObj: Record<string, unknown>): Promise<SerialResponse> {
    if (!this.isOpen) return { ok: false, error: 'Virtual device not connected' };
    const cmd = String(cmdObj.cmd || '');
    if (cmd === 'PING') {
      return { ok: true, type: 'PONG', data: { fw: 'meshdeck-1.0.0', hw: 'MD55-A' } };
    }
    if (cmd === 'GET_CONFIG') {
      return { ok: true, type: 'CONFIG', data: { ...this.config } };
    }
    if (cmd === 'SET_CONFIG') {
      const patch = (cmdObj.config || cmdObj) as Partial<DeviceConfig>;
      const next: DeviceConfig = { ...this.config, ...patch };
      if (!next.callsign || next.callsign.length > 12) {
        return { ok: false, error: 'callsign must be 1..12 chars' };
      }
      if (!REGION_PRESETS[next.region as RegionCode]) {
        return { ok: false, error: 'unsupported region' };
      }
      if (next.sf < 7 || next.sf > 12) return { ok: false, error: 'sf must be 7..12' };
      if (![125, 250, 500].includes(next.bw_khz)) return { ok: false, error: 'invalid bw_khz' };
      if (next.max_hops < 1 || next.max_hops > 7) return { ok: false, error: 'max_hops must be 1..7' };
      if (!/^[0-9a-fA-F]{64}$/.test(next.psk_hex)) {
        return { ok: false, error: 'psk_hex must be 64 hex chars (256-bit)' };
      }
      const derived = await deriveChannelKeys(next.psk_hex, next.channel_name);
      next.channel_hash = derived.channelHash;
      this.config = next;
      return { ok: true, type: 'CONFIG', data: { ...this.config } };
    }
    if (cmd === 'GEN_KEY') {
      const pskHex = generateRandomPskHex();
      const derived = await deriveChannelKeys(pskHex, this.config.channel_name);
      this.config.psk_hex = pskHex;
      this.config.channel_hash = derived.channelHash;
      return { ok: true, type: 'CONFIG', data: { ...this.config } };
    }
    if (cmd === 'GET_NEIGHBORS') {
      return { ok: true, type: 'NEIGHBORS', data: [...this.neighbors] };
    }
    if (cmd === 'SEND_MSG') {
      const text = String(cmdObj.text || '');
      if (!text || text.length > 200) return { ok: false, error: 'invalid text length' };
      return {
        ok: true,
        type: 'QUEUED',
        data: { bytes: text.length, sos: Boolean(cmdObj.sos) },
      };
    }
    return { ok: false, error: `unknown cmd: ${cmd}` };
  }
}
