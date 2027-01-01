import {
  BLE_NOTIFY_CHAR_UUID,
  BLE_SERVICE_UUID,
  decodeBleFrame,
  parseSerialJsonLine,
} from './protocol.js';
import type { MeasurementFrame } from './types.js';

export type ConnectionTransport = 'offline-sim' | 'webble' | 'webserial';

export interface DeviceCallbacks {
  onFrame: (frame: MeasurementFrame) => void;
  onStatus: (transport: ConnectionTransport, message: string) => void;
}

interface BluetoothNavigator extends Navigator {
  bluetooth?: {
    requestDevice(options: {
      filters?: Array<{ services?: string[]; namePrefix?: string }>;
      optionalServices?: string[];
    }): Promise<{
      name?: string;
      gatt?: {
        connect(): Promise<{
          getPrimaryService(uuid: string): Promise<{
            getCharacteristic(uuid: string): Promise<{
              startNotifications(): Promise<void>;
              addEventListener(type: string, listener: (ev: Event) => void): void;
            }>;
          }>;
        }>;
        disconnect(): void;
      };
    }>;
  };
  serial?: {
    requestPort(): Promise<{
      open(options: { baudRate: number }): Promise<void>;
      readable: ReadableStream<Uint8Array> | null;
      close(): Promise<void>;
    }>;
  };
}

export class LaserTapeBridge {
  private transport: ConnectionTransport = 'offline-sim';
  private serialReader: ReadableStreamDefaultReader<Uint8Array> | null = null;
  private bleDisconnectFn: (() => void) | null = null;

  constructor(private readonly callbacks: DeviceCallbacks) {}

  public getTransport(): ConnectionTransport {
    return this.transport;
  }

  public async connectWebBle(): Promise<boolean> {
    const nav = navigator as BluetoothNavigator;
    if (!nav.bluetooth) {
      this.callbacks.onStatus(
        'offline-sim',
        'WebBLE unavailable in this browser (use Chrome/Edge HTTPS or Offline Demo).',
      );
      return false;
    }

    try {
      this.disconnect();
      const device = await nav.bluetooth.requestDevice({
        filters: [{ services: [BLE_SERVICE_UUID] }, { namePrefix: 'LaserTape' }],
        optionalServices: [BLE_SERVICE_UUID],
      });
      const server = await device.gatt?.connect();
      if (!server) {
        throw new Error('GATT server connection failed');
      }
      const service = await server.getPrimaryService(BLE_SERVICE_UUID);
      const notifyChar = await service.getCharacteristic(BLE_NOTIFY_CHAR_UUID);
      await notifyChar.startNotifications();
      notifyChar.addEventListener('characteristicvaluechanged', (ev: Event) => {
        const target = ev.target as { value?: DataView } | null;
        if (!target?.value) return;
        const bytes = new Uint8Array(
          target.value.buffer,
          target.value.byteOffset,
          target.value.byteLength,
        );
        const frame = decodeBleFrame(bytes);
        if (frame) {
          this.callbacks.onFrame(frame);
        }
      });

      this.bleDisconnectFn = () => device.gatt?.disconnect();
      this.transport = 'webble';
      this.callbacks.onStatus('webble', `Connected via WebBLE (${device.name || 'LaserTape-Mini'})`);
      return true;
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      this.callbacks.onStatus('offline-sim', `WebBLE cancelled/failed: ${msg}`);
      return false;
    }
  }

  public async connectWebSerial(): Promise<boolean> {
    const nav = navigator as BluetoothNavigator;
    if (!nav.serial) {
      this.callbacks.onStatus(
        'offline-sim',
        'WebSerial unavailable in this browser (use Chrome/Edge USB-C or Offline Demo).',
      );
      return false;
    }

    try {
      this.disconnect();
      const port = await nav.serial.requestPort();
      await port.open({ baudRate: 115200 });
      if (!port.readable) {
        throw new Error('Serial port is not readable');
      }
      this.transport = 'webserial';
      this.callbacks.onStatus('webserial', 'Connected via USB-C WebSerial (115200 bps)');

      const reader = port.readable.getReader();
      this.serialReader = reader;
      const decoder = new TextDecoder();
      let buffer = '';

      void (async () => {
        try {
          while (true) {
            const { value, done } = await reader.read();
            if (done) break;
            if (!value) continue;
            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop() ?? '';
            for (const line of lines) {
              const frame = parseSerialJsonLine(line);
              if (frame) {
                this.callbacks.onFrame(frame);
              }
            }
          }
        } catch {
          // Port disconnected cleanly
        } finally {
          reader.releaseLock();
          await port.close().catch(() => {});
          if (this.transport === 'webserial') {
            this.transport = 'offline-sim';
            this.callbacks.onStatus('offline-sim', 'WebSerial disconnected — Offline Demo active');
          }
        }
      })();
      return true;
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      this.callbacks.onStatus('offline-sim', `WebSerial cancelled/failed: ${msg}`);
      return false;
    }
  }

  public disconnect(): void {
    if (this.bleDisconnectFn) {
      this.bleDisconnectFn();
      this.bleDisconnectFn = null;
    }
    if (this.serialReader) {
      void this.serialReader.cancel().catch(() => {});
      this.serialReader = null;
    }
    this.transport = 'offline-sim';
    this.callbacks.onStatus('offline-sim', 'Offline Simulator Ready (WebBLE / WebSerial Standby)');
  }
}
