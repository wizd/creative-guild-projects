import type { TelemetryFrame } from './types';

interface SerialPortLike {
  open(options: { baudRate: number }): Promise<void>;
  close(): Promise<void>;
  readable: ReadableStream<Uint8Array> | null;
  writable: WritableStream<Uint8Array> | null;
}

interface NavigatorWithSerial extends Navigator {
  serial?: {
    requestPort(): Promise<SerialPortLike>;
  };
}

export function isWebSerialSupported(): boolean {
  return typeof navigator !== 'undefined' && 'serial' in navigator;
}

export function parseNdjsonTelemetryLine(line: string): TelemetryFrame | null {
  const trimmed = line.trim();
  if (!trimmed.startsWith('{')) return null;
  try {
    const obj = JSON.parse(trimmed) as Partial<TelemetryFrame>;
    if (obj.type === 'telemetry' && Array.isArray(obj.channels)) {
      return obj as TelemetryFrame;
    }
    return null;
  } catch {
    return null;
  }
}

export class CellCheckSerialClient {
  private port: SerialPortLike | null = null;
  private reader: ReadableStreamDefaultReader<Uint8Array> | null = null;
  private writer: WritableStreamDefaultWriter<Uint8Array> | null = null;
  private reading = false;

  public async connect(onFrame: (frame: TelemetryFrame) => void, onClose: () => void): Promise<void> {
    const nav = navigator as NavigatorWithSerial;
    if (!nav.serial) {
      throw new Error('WebSerial API is not supported in this browser');
    }
    this.port = await nav.serial.requestPort();
    await this.port.open({ baudRate: 115200 });
    if (this.port.writable) {
      this.writer = this.port.writable.getWriter();
    }
    if (this.port.readable) {
      this.reader = this.port.readable.getReader();
      this.reading = true;
      void this.readLoop(onFrame, onClose);
    }
  }

  private async readLoop(onFrame: (frame: TelemetryFrame) => void, onClose: () => void): Promise<void> {
    const decoder = new TextDecoder();
    let buffer = '';
    try {
      while (this.reading && this.reader) {
        const { value, done } = await this.reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() ?? '';
        for (const line of lines) {
          const frame = parseNdjsonTelemetryLine(line);
          if (frame) onFrame(frame);
        }
      }
    } finally {
      onClose();
    }
  }

  public async sendCommand(cmd: Record<string, unknown>): Promise<void> {
    if (!this.writer) return;
    const encoded = new TextEncoder().encode(`${JSON.stringify(cmd)}\n`);
    await this.writer.write(encoded);
  }

  public async disconnect(): Promise<void> {
    this.reading = false;
    try {
      if (this.reader) {
        await this.reader.cancel();
        this.reader.releaseLock();
      }
      if (this.writer) {
        this.writer.releaseLock();
      }
      if (this.port) {
        await this.port.close();
      }
    } finally {
      this.reader = null;
      this.writer = null;
      this.port = null;
    }
  }
}
