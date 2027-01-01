/**
 * Real WebSerial (navigator.serial, 115200 bps USB-CDC) bridge with seamless
 * Virtual ESP32-S3 Simulator fallback for offline demos & automated E2E tests.
 */

export interface SerialLogEntry {
  id: number;
  ts: string;
  dir: "TX" | "RX" | "SYS";
  text: string;
}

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

export class SerialBridge {
  private port: SerialPortLike | null = null;
  private writer: WritableStreamDefaultWriter<Uint8Array> | null = null;
  private reader: ReadableStreamDefaultReader<Uint8Array> | null = null;
  private encoder = new TextEncoder();
  private decoder = new TextDecoder();
  private connected = false;

  static isSupported(): boolean {
    return typeof navigator !== "undefined" && "serial" in navigator;
  }

  isConnected(): boolean {
    return this.connected;
  }

  async connect(onLine: (line: string) => void): Promise<boolean> {
    const nav = navigator as NavigatorWithSerial;
    if (!nav.serial) return false;
    try {
      this.port = await nav.serial.requestPort();
      await this.port.open({ baudRate: 115200 });
      this.connected = true;
      if (this.port.writable) {
        this.writer = this.port.writable.getWriter();
      }
      if (this.port.readable) {
        this.reader = this.port.readable.getReader();
        this.readLoop(onLine).catch(() => {});
      }
      return true;
    } catch {
      this.connected = false;
      return false;
    }
  }

  private async readLoop(onLine: (line: string) => void): Promise<void> {
    if (!this.reader) return;
    let buf = "";
    try {
      while (this.connected) {
        const { value, done } = await this.reader.read();
        if (done) break;
        if (value) {
          buf += this.decoder.decode(value, { stream: true });
          const lines = buf.split(/\r?\n/);
          buf = lines.pop() ?? "";
          for (const line of lines) {
            if (line.trim()) onLine(line.trim());
          }
        }
      }
    } catch {
      // Port disconnected
    }
  }

  async send(line: string): Promise<void> {
    if (!this.connected || !this.writer) return;
    await this.writer.write(this.encoder.encode(line.trim() + "\n"));
  }

  async disconnect(): Promise<void> {
    this.connected = false;
    try {
      await this.reader?.cancel();
      this.reader?.releaseLock();
      this.writer?.releaseLock();
      await this.port?.close();
    } catch {
      // Ignore close errors
    }
    this.reader = null;
    this.writer = null;
    this.port = null;
  }
}
