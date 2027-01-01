import type { CookState, ProbeFault, TelemetryPoint } from './thermalModel';

// Strictly synced with firmware/main/board_pins.hpp
export const ROASTPROBE_BLE_SERVICE_UUID = '85000001-526f-6173-7450-726f-6265-424c4530';
export const ROASTPROBE_TELEMETRY_CHAR_UUID = '85000002-526f-6173-7450-726f-6265-424c4530';
export const ROASTPROBE_CONTROL_CHAR_UUID = '85000003-526f-6173-7450-726f-6265-424c4530';

const STATE_TABLE: CookState[] = [
  'IDLE',
  'PREHEATING',
  'COOKING',
  'CARRYOVER_ALERT',
  'TARGET_REACHED',
  'FAULT',
];

const FAULT_TABLE: ProbeFault[] = [
  'OK',
  'OPEN_CIRCUIT',
  'SHORT_GND',
  'SHORT_VCC',
  'OUT_OF_RANGE',
  'DISCONTINUITY',
];

export function computeCrc8(bytes: Uint8Array, len = bytes.length): number {
  let crc = 0;
  for (let i = 0; i < len; i++) {
    crc ^= bytes[i];
    for (let b = 0; b < 8; b++) {
      crc = (crc & 0x80) !== 0 ? ((crc << 1) ^ 0x07) & 0xff : (crc << 1) & 0xff;
    }
  }
  return crc;
}

export function decodeBleTelemetryFrame(data: DataView, elapsedSec: number): TelemetryPoint | null {
  if (data.byteLength < 20) return null;
  const raw = new Uint8Array(data.buffer, data.byteOffset, 20);
  if (computeCrc8(raw, 19) !== raw[19]) return null;

  const coreQ = data.getInt16(0, true);
  const ambQ = data.getInt16(2, true);
  const targetTempC = data.getInt16(4, true) / 100;
  const carryoverPullTempC = data.getInt16(6, true) / 100;
  const etaSeconds = data.getInt32(8, true);
  const slopeCPerMin = data.getInt16(12, true) / 100;
  const state = STATE_TABLE[data.getUint8(15)] ?? 'IDLE';
  const probeAFault = FAULT_TABLE[data.getUint8(16)] ?? 'OPEN_CIRCUIT';
  const probeBFault = FAULT_TABLE[data.getUint8(17)] ?? 'OPEN_CIRCUIT';
  const flags = data.getUint8(18);
  const muted = (flags & 0x01) !== 0;

  return {
    elapsedSec,
    coreTempC: coreQ === -32768 ? 0 : coreQ / 100,
    ambientTempC: ambQ === -32768 ? 0 : ambQ / 100,
    targetTempC,
    carryoverPullTempC,
    slopeCPerMin,
    etaSeconds,
    state,
    stallDetected: false,
    buzzerActive: !muted && (state === 'CARRYOVER_ALERT' || state === 'TARGET_REACHED' || state === 'FAULT'),
    probeAFault,
    probeBFault,
    resting: false,
  };
}

export interface BleConnectionStatus {
  supported: boolean;
  connected: boolean;
  deviceName: string | null;
  message: string;
}

export class RoastProbeBleClient {
  private device: { name?: string; gatt?: { connected: boolean; disconnect: () => void } } | null = null;

  isSupported(): boolean {
    return typeof navigator !== 'undefined' && 'bluetooth' in navigator;
  }

  async connect(onTelemetry: (pt: TelemetryPoint) => void): Promise<BleConnectionStatus> {
    if (!this.isSupported()) {
      return {
        supported: false,
        connected: false,
        deviceName: null,
        message: 'Web Bluetooth 不可用（当前浏览器/非 HTTPS 环境），已就绪 60× 离线仿真模式。',
      };
    }

    try {
      const bt = (navigator as unknown as { bluetooth: { requestDevice: (opts: unknown) => Promise<any> } }).bluetooth;
      const dev = await bt.requestDevice({
        filters: [{ namePrefix: 'RoastProbe' }, { services: [ROASTPROBE_BLE_SERVICE_UUID] }],
        optionalServices: [ROASTPROBE_BLE_SERVICE_UUID],
      });
      const server = await dev.gatt.connect();
      const service = await server.getPrimaryService(ROASTPROBE_BLE_SERVICE_UUID);
      const telemetryChar = await service.getCharacteristic(ROASTPROBE_TELEMETRY_CHAR_UUID);
      const t0 = Date.now();
      await telemetryChar.startNotifications();
      telemetryChar.addEventListener('characteristicvaluechanged', (ev: Event) => {
        const target = ev.target as unknown as { value?: DataView };
        if (!target.value) return;
        const pt = decodeBleTelemetryFrame(target.value, (Date.now() - t0) / 1000);
        if (pt) onTelemetry(pt);
      });
      this.device = dev;
      return {
        supported: true,
        connected: true,
        deviceName: dev.name ?? 'RoastProbe-BLE',
        message: `已连接 ${dev.name ?? 'RoastProbe-BLE'}`,
      };
    } catch (err) {
      return {
        supported: true,
        connected: false,
        deviceName: null,
        message: err instanceof Error ? `BLE 未连接：${err.message}` : 'BLE 连接已取消',
      };
    }
  }

  disconnect(): void {
    if (this.device?.gatt?.connected) {
      this.device.gatt.disconnect();
    }
    this.device = null;
  }
}
