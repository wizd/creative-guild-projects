import { parseTelemetryLine, type TelemetrySample } from "./protocol.ts";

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

export class WebSerialClient {
  private port: SerialPortLike | null = null;
  private reader: ReadableStreamDefaultReader<Uint8Array> | null = null;
  private writer: WritableStreamDefaultWriter<Uint8Array> | null = null;
  private reading = false;

  static isSupported(): boolean {
    return typeof navigator !== "undefined" && Boolean((navigator as NavigatorWithSerial).serial);
  }

  isConnected(): boolean {
    return this.port !== null && this.reading;
  }

  async connect(onSample: (s: TelemetrySample) => void, onDisconnect: () => void): Promise<void> {
    const nav = navigator as NavigatorWithSerial;
    if (!nav.serial) {
      throw new Error("WebSerial API is unavailable in this browser (use Chrome/Edge over HTTPS or localhost).");
    }
    const port = await nav.serial.requestPort();
    await port.open({ baudRate: 115200 });
    this.port = port;
    this.reading = true;

    if (port.writable) {
      this.writer = port.writable.getWriter();
    }

    if (port.readable) {
      this.reader = port.readable.getReader();
      void this.readLoop(onSample, onDisconnect);
    }
  }

  async sendCommand(cmd: string): Promise<void> {
    if (!this.writer) return;
    const encoded = new TextEncoder().encode(cmd.endsWith("\n") ? cmd : `${cmd}\n`);
    await this.writer.write(encoded);
  }

  async disconnect(): Promise<void> {
    this.reading = false;
    try {
      await this.reader?.cancel();
    } catch {
      // ignore cancel errors on abrupt unplug
    }
    try {
      this.reader?.releaseLock();
      this.writer?.releaseLock();
      await this.port?.close();
    } catch {
      // ignore close errors
    }
    this.reader = null;
    this.writer = null;
    this.port = null;
  }

  private async readLoop(
    onSample: (s: TelemetrySample) => void,
    onDisconnect: () => void
  ): Promise<void> {
    const decoder = new TextDecoder();
    let buffer = "";
    try {
      while (this.reading && this.reader) {
        const { value, done } = await this.reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        let nl = buffer.indexOf("\n");
        while (nl >= 0) {
          const line = buffer.slice(0, nl);
          buffer = buffer.slice(nl + 1);
          const parsed = parseTelemetryLine(line);
          if (parsed) onSample(parsed);
          nl = buffer.indexOf("\n");
        }
      }
    } finally {
      this.reading = false;
      onDisconnect();
    }
  }
}
