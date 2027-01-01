import { type DeviceMessage, type TelemetrySample, parseDeviceLine } from "./protocol.js";
import type { SpinDriveTransport } from "./simulator.js";

interface SerialPortLike {
  open(options: { baudRate: number }): Promise<void>;
  close(): Promise<void>;
  readable: ReadableStream<Uint8Array> | null;
  writable: WritableStream<Uint8Array> | null;
}

interface NavigatorWithSerial {
  serial?: {
    requestPort(): Promise<SerialPortLike>;
  };
}

export function isWebSerialSupported(): boolean {
  return typeof navigator !== "undefined" && Boolean((navigator as NavigatorWithSerial).serial);
}

/**
 * WebSerial USB-CDC transport (115200 8N1, LF-terminated NDJSON) speaking the exact
 * SpinDrive Mini RP2040 firmware protocol.
 */
export class WebSerialTransport implements SpinDriveTransport {
  readonly kind = "webserial" as const;

  private port: SerialPortLike | null = null;
  private writer: WritableStreamDefaultWriter<Uint8Array> | null = null;
  private reader: ReadableStreamDefaultReader<Uint8Array> | null = null;
  private reading = false;
  private listeners = new Set<(s: TelemetrySample) => void>();
  private pendingResolvers: Array<(msg: DeviceMessage) => void> = [];
  private encoder = new TextEncoder();
  private decoder = new TextDecoder();

  async connect(): Promise<void> {
    const nav = navigator as NavigatorWithSerial;
    if (!nav.serial) {
      throw new Error("WebSerial API is not supported in this browser (use Chrome or Edge).");
    }
    this.port = await nav.serial.requestPort();
    await this.port.open({ baudRate: 115200 });
    if (!this.port.readable || !this.port.writable) {
      throw new Error("Serial port streams are unavailable.");
    }
    this.writer = this.port.writable.getWriter();
    this.reader = this.port.readable.getReader();
    this.reading = true;
    void this.readLoop();
  }

  private async readLoop(): Promise<void> {
    let buffer = "";
    while (this.reading && this.reader) {
      try {
        const { value, done } = await this.reader.read();
        if (done) break;
        if (!value) continue;
        buffer += this.decoder.decode(value, { stream: true });
        let nl = buffer.indexOf("\n");
        while (nl >= 0) {
          const line = buffer.slice(0, nl);
          buffer = buffer.slice(nl + 1);
          const msg = parseDeviceLine(line);
          if (msg) {
            if (msg.type === "tel") {
              for (const fn of this.listeners) {
                fn(msg);
              }
            } else if (this.pendingResolvers.length > 0) {
              const resolve = this.pendingResolvers.shift();
              resolve?.(msg);
            }
          }
          nl = buffer.indexOf("\n");
        }
      } catch {
        break;
      }
    }
  }

  async sendCommand(cmd: string): Promise<DeviceMessage> {
    if (!this.writer) {
      throw new Error("WebSerial port is not connected.");
    }
    const responsePromise = new Promise<DeviceMessage>((resolve, reject) => {
      const timer = setTimeout(() => {
        const idx = this.pendingResolvers.indexOf(wrapped);
        if (idx >= 0) this.pendingResolvers.splice(idx, 1);
        reject(new Error(`Timeout waiting for reply to '${cmd}'`));
      }, 2000);
      const wrapped = (msg: DeviceMessage) => {
        clearTimeout(timer);
        resolve(msg);
      };
      this.pendingResolvers.push(wrapped);
    });

    await this.writer.write(this.encoder.encode(`${cmd.trim()}\n`));
    return responsePromise;
  }

  onTelemetry(listener: (sample: TelemetrySample) => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  async disconnect(): Promise<void> {
    this.reading = false;
    try {
      await this.reader?.cancel();
      this.reader?.releaseLock();
      this.writer?.releaseLock();
      await this.port?.close();
    } catch {
      // ignore close errors on already-detached USB devices
    }
    this.reader = null;
    this.writer = null;
    this.port = null;
  }
}
