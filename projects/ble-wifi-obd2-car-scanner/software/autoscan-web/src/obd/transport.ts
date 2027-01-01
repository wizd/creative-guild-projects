/**
 * AutoScan OBD2 Transports:
 *   1. OfflineSimulatorTransport — Built-in realistic vehicle telemetry & fault simulator
 *   2. WebBluetoothTransport     — Native Web Bluetooth API (BLE GATT FFF0 / Nordic UART)
 *   3. WifiBridgeTransport       — WebSocket bridge to AutoScan SoftAP TCP:35000 ELM327
 */

import { checkMode04Safety, encodeDtcWord, type PidSample } from './protocol.ts';

export type TransportMode = 'simulator' | 'webble' | 'wifi';
export type SimScenario = 'city' | 'highway' | 'koeo' | 'faults';

export interface ObdTransport {
  readonly mode: TransportMode;
  readonly label: string;
  isConnected(): boolean;
  connect(): Promise<void>;
  disconnect(): Promise<void>;
  sendCommand(cmd: string): Promise<string>;
}

function toHex2(v: number): string {
  return Math.max(0, Math.min(255, Math.round(v)))
    .toString(16)
    .toUpperCase()
    .padStart(2, '0');
}

export class OfflineSimulatorTransport implements ObdTransport {
  readonly mode: TransportMode = 'simulator';
  readonly label = 'Offline Driving Simulator / 离线行车模拟';

  private connected = false;
  private scenario: SimScenario = 'city';
  private tick = 0;
  private activeDtcs: string[] = ['P0300', 'P0171', 'P0420'];
  private koeoArmed = false;
  private latestSample: PidSample = {
    timestamp: Date.now(),
    rpm: 1650,
    speedKmh: 48,
    coolantC: 89,
    throttlePct: 24.3,
    mapKpa: 52,
    stftPct: 1.6,
    engineLoadPct: 36.1,
    iatC: 28,
    batteryV: 14.18,
  };

  isConnected(): boolean {
    return this.connected;
  }

  getScenario(): SimScenario {
    return this.scenario;
  }

  setScenario(next: SimScenario): void {
    this.scenario = next;
    if (next === 'faults' && this.activeDtcs.length === 0) {
      this.activeDtcs = ['P0300', 'P0171', 'P0420', 'P0118'];
    }
    this.stepPhysics();
  }

  injectFaults(codes: string[]): void {
    this.activeDtcs = [...codes];
  }

  getLatestSample(): PidSample {
    return this.latestSample;
  }

  stepPhysics(): PidSample {
    this.tick += 1;
    const t = this.tick * 0.35;
    let rpm = 0;
    let speed = 0;
    let coolant = 88;
    let throttle = 0;
    let map = 101;
    let stft = 0;
    let load = 0;
    let iat = 27;
    let vbat = 12.62;

    if (this.scenario === 'city') {
      const wave = 0.5 + 0.5 * Math.sin(t * 0.7);
      const gearRipple = Math.sin(t * 2.1) * 280;
      rpm = Math.max(760, Math.round(920 + wave * 2150 + gearRipple));
      speed = Math.max(0, Math.round(wave * 62 + Math.sin(t * 0.4) * 8));
      coolant = Math.round(88 + Math.sin(t * 0.2) * 3);
      throttle = Number((12 + wave * 34 + Math.max(0, Math.sin(t * 2.1) * 8)).toFixed(1));
      map = Math.round(34 + wave * 42);
      stft = Number((Math.sin(t * 1.1) * 3.1).toFixed(1));
      load = Number((22 + wave * 46).toFixed(1));
      iat = Math.round(28 + Math.sin(t * 0.15) * 2);
      vbat = Number((14.12 + Math.sin(t * 0.5) * 0.14).toFixed(2));
    } else if (this.scenario === 'highway') {
      rpm = Math.round(2480 + Math.sin(t * 0.6) * 240);
      speed = Math.round(112 + Math.sin(t * 0.5) * 6);
      coolant = Math.round(91 + Math.sin(t * 0.2) * 2);
      throttle = Number((28 + Math.sin(t * 0.6) * 5).toFixed(1));
      map = Math.round(58 + Math.sin(t * 0.6) * 8);
      stft = Number((-1.2 + Math.sin(t * 0.9) * 1.8).toFixed(1));
      load = Number((44 + Math.sin(t * 0.6) * 7).toFixed(1));
      iat = 24;
      vbat = Number((14.25 + Math.sin(t * 0.3) * 0.08).toFixed(2));
    } else if (this.scenario === 'koeo') {
      // Ignition ON, Engine OFF — required state for safe Mode 04 DTC clear
      rpm = 0;
      speed = 0;
      coolant = 76;
      throttle = 0;
      map = 101;
      stft = 0;
      load = 0;
      iat = 26;
      vbat = Number((12.56 + Math.sin(t * 0.2) * 0.04).toFixed(2));
    } else {
      // Fault scenario: rough idle misfire + lean fuel trim + hot coolant
      rpm = Math.round(810 + Math.sin(t * 5.2) * 165);
      speed = 0;
      coolant = Math.round(108 + Math.sin(t * 0.3) * 3);
      throttle = 15.2;
      map = Math.round(48 + Math.sin(t * 3.5) * 7);
      stft = Number((14.8 + Math.sin(t * 1.4) * 2.4).toFixed(1));
      load = 34.5;
      iat = 39;
      vbat = Number((13.42 + Math.sin(t * 0.9) * 0.22).toFixed(2));
    }

    this.latestSample = {
      timestamp: Date.now(),
      rpm,
      speedKmh: speed,
      coolantC: coolant,
      throttlePct: throttle,
      mapKpa: map,
      stftPct: stft,
      engineLoadPct: load,
      iatC: iat,
      batteryV: vbat,
    };
    return this.latestSample;
  }

  async connect(): Promise<void> {
    this.connected = true;
    this.stepPhysics();
  }

  async disconnect(): Promise<void> {
    this.connected = false;
  }

  async sendCommand(rawCmd: string): Promise<string> {
    if (!this.connected) return 'NO CONNECTION';
    const cmd = rawCmd.replace(/\s+/g, '').toUpperCase();
    const s = this.latestSample;

    if (cmd === 'ATZ') {
      this.koeoArmed = false;
      return 'AutoScan OBD2 v1.0 (ELM327 v1.5 · SIM)';
    }
    if (cmd === 'ATI') return 'ELM327 v1.5';
    if (cmd === 'AT@1') return 'AutoScan OBD2 Open-Source Scanner';
    if (cmd === 'ATDP') return 'ISO 15765-4 (CAN 11/500)';
    if (cmd === 'ATDPN') return '6';
    if (cmd === 'ATRV') return `${s.batteryV.toFixed(1)}V`;
    if (cmd === 'ATSAFE1') {
      this.koeoArmed = true;
      return 'OK KOEO ARMED';
    }
    if (cmd === 'ATSAFE0') {
      this.koeoArmed = false;
      return 'OK';
    }
    if (/^AT(E|L|S|H|SP)[0-9]$/.test(cmd)) return 'OK';

    // Mode 01 PIDs
    if (cmd === '0100') return '41 00 BE 3E B8 13';
    if (cmd === '0104') return `41 04 ${toHex2((s.engineLoadPct * 255) / 100)}`;
    if (cmd === '0105') return `41 05 ${toHex2(s.coolantC + 40)}`;
    if (cmd === '0106') return `41 06 ${toHex2((s.stftPct * 128) / 100 + 128)}`;
    if (cmd === '010B') return `41 0B ${toHex2(s.mapKpa)}`;
    if (cmd === '010C') {
      const v = Math.round(s.rpm * 4);
      return `41 0C ${toHex2((v >> 8) & 0xff)} ${toHex2(v & 0xff)}`;
    }
    if (cmd === '010D') return `41 0D ${toHex2(s.speedKmh)}`;
    if (cmd === '010F') return `41 0F ${toHex2(s.iatC + 40)}`;
    if (cmd === '0111') return `41 11 ${toHex2((s.throttlePct * 255) / 100)}`;
    if (cmd === '0142') {
      const mv = Math.round(s.batteryV * 1000);
      return `41 42 ${toHex2((mv >> 8) & 0xff)} ${toHex2(mv & 0xff)}`;
    }

    // Mode 03 Read Stored DTCs
    if (cmd === '03') {
      if (this.activeDtcs.length === 0) return '43 00';
      const bytes = ['43', toHex2(this.activeDtcs.length)];
      for (const code of this.activeDtcs) {
        const w = encodeDtcWord(code);
        bytes.push(toHex2((w >> 8) & 0xff), toHex2(w & 0xff));
      }
      return bytes.join(' ');
    }

    // Mode 04 Clear DTCs (strict KOEO safety guard)
    if (cmd === '04') {
      const safety = checkMode04Safety(s.rpm, s.speedKmh, this.koeoArmed);
      if (!safety.allowed) {
        return `ERR: ${safety.reasonEn}`;
      }
      this.koeoArmed = false;
      this.activeDtcs = [];
      return '44';
    }

    return '?';
  }
}

export class WebBluetoothTransport implements ObdTransport {
  readonly mode: TransportMode = 'webble';
  readonly label = 'Web Bluetooth (BLE GATT)';
  private connected = false;
  private txChar: BluetoothRemoteGATTCharacteristic | null = null;
  private rxBuffer = '';
  private pendingResolve: ((resp: string) => void) | null = null;
  private device: BluetoothDevice | null = null;

  isConnected(): boolean {
    return this.connected;
  }

  async connect(): Promise<void> {
    const nav = navigator as Navigator & { bluetooth?: Bluetooth };
    if (!nav.bluetooth) {
      throw new Error('当前浏览器不支持 Web Bluetooth（请使用桌面/Android Chrome 或 Edge HTTPS/localhost，或切换离线模拟模式）。');
    }
    const SERVICE_FFF0 = '0000fff0-0000-1000-8000-00805f9b34fb';
    const CHAR_RX = '0000fff1-0000-1000-8000-00805f9b34fb';
    const CHAR_TX = '0000fff2-0000-1000-8000-00805f9b34fb';

    this.device = await nav.bluetooth.requestDevice({
      filters: [{ namePrefix: 'AutoScan' }, { services: [SERVICE_FFF0] }],
      optionalServices: [SERVICE_FFF0],
    });
    const server = await this.device.gatt?.connect();
    if (!server) throw new Error('BLE GATT 连接失败');
    const svc = await server.getPrimaryService(SERVICE_FFF0);
    const rxChar = await svc.getCharacteristic(CHAR_RX);
    this.txChar = await svc.getCharacteristic(CHAR_TX);

    await rxChar.startNotifications();
    rxChar.addEventListener('characteristicvaluechanged', (ev: Event) => {
      const target = ev.target as BluetoothRemoteGATTCharacteristic;
      const chunk = new TextDecoder().decode(target.value ?? new ArrayBuffer(0));
      this.rxBuffer += chunk;
      if (this.rxBuffer.includes('>') && this.pendingResolve) {
        const resp = this.rxBuffer.replace(/>/g, '').trim();
        this.rxBuffer = '';
        const fn = this.pendingResolve;
        this.pendingResolve = null;
        fn(resp);
      }
    });
    this.connected = true;
  }

  async disconnect(): Promise<void> {
    this.device?.gatt?.disconnect();
    this.connected = false;
    this.txChar = null;
  }

  async sendCommand(cmd: string): Promise<string> {
    if (!this.connected || !this.txChar) throw new Error('BLE 未连接');
    this.rxBuffer = '';
    const data = new TextEncoder().encode(`${cmd.trim()}\r`);
    await this.txChar.writeValue(data);
    return await new Promise<string>((resolve, reject) => {
      const timer = window.setTimeout(() => {
        this.pendingResolve = null;
        reject(new Error('BLE ELM327 响应超时'));
      }, 2000);
      this.pendingResolve = (resp) => {
        window.clearTimeout(timer);
        resolve(resp);
      };
    });
  }
}

export class WifiBridgeTransport implements ObdTransport {
  readonly mode: TransportMode = 'wifi';
  readonly label = 'Wi-Fi ELM327 Bridge (WS -> TCP:35000)';
  private ws: WebSocket | null = null;
  private connected = false;
  private url: string;

  constructor(url = 'ws://192.168.4.1:81/elm') {
    this.url = url;
  }

  setUrl(url: string): void {
    this.url = url;
  }

  isConnected(): boolean {
    return this.connected;
  }

  async connect(): Promise<void> {
    await new Promise<void>((resolve, reject) => {
      const ws = new WebSocket(this.url);
      const timer = window.setTimeout(() => {
        ws.close();
        reject(new Error(`连接 Wi-Fi OBD2 桥接超时 (${this.url})。请确认已连接 AutoScan-OBD2 Wi-Fi 热点。`));
      }, 2500);
      ws.onopen = () => {
        window.clearTimeout(timer);
        this.ws = ws;
        this.connected = true;
        resolve();
      };
      ws.onerror = () => {
        window.clearTimeout(timer);
        reject(new Error(`无法连接 ${this.url}（可切换「离线行车模拟」体验完整功能）。`));
      };
      ws.onclose = () => {
        this.connected = false;
      };
    });
  }

  async disconnect(): Promise<void> {
    this.ws?.close();
    this.ws = null;
    this.connected = false;
  }

  async sendCommand(cmd: string): Promise<string> {
    if (!this.ws || !this.connected) throw new Error('Wi-Fi 桥接未连接');
    return await new Promise<string>((resolve, reject) => {
      const ws = this.ws!;
      const timer = window.setTimeout(() => reject(new Error('Wi-Fi OBD2 响应超时')), 2000);
      ws.onmessage = (ev) => {
        window.clearTimeout(timer);
        resolve(String(ev.data).replace(/>/g, '').trim());
      };
      ws.send(`${cmd.trim()}\r`);
    });
  }
}

// Minimal Web Bluetooth ambient types for strict TS compilation without external @types
interface Bluetooth {
  requestDevice(options: {
    filters: Array<{ namePrefix?: string; services?: string[] }>;
    optionalServices?: string[];
  }): Promise<BluetoothDevice>;
}
interface BluetoothDevice {
  gatt?: {
    connect(): Promise<{
      getPrimaryService(uuid: string): Promise<{
        getCharacteristic(uuid: string): Promise<BluetoothRemoteGATTCharacteristic>;
      }>;
    }>;
    disconnect(): void;
  };
}
interface BluetoothRemoteGATTCharacteristic extends EventTarget {
  value?: DataView;
  startNotifications(): Promise<void>;
  writeValue(value: BufferSource): Promise<void>;
}
