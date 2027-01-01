import { TelemetryStreamDecoder, type TelemetrySample } from '../protocol/binaryFrame';

interface SerialPortLike {
  open(options: { baudRate: number }): Promise<void>;
  close(): Promise<void>;
  readable: ReadableStream<Uint8Array> | null;
}

interface NavigatorSerialLike {
  serial?: {
    requestPort(): Promise<SerialPortLike>;
  };
}

export class WebSerialClient {
  private port: SerialPortLike | null = null;
  private reader: ReadableStreamDefaultReader<Uint8Array> | null = null;
  private decoder = new TelemetryStreamDecoder();
  private running = false;

  static isSupported(): boolean {
    return typeof navigator !== 'undefined' && Boolean((navigator as NavigatorSerialLike).serial);
  }

  async connect(onSamples: (samples: TelemetrySample[]) => void, onDisconnect: (reason: string) => void): Promise<void> {
    const nav = navigator as NavigatorSerialLike;
    if (!nav.serial) {
      throw new Error('WebSerial API is unavailable in this browser (use Chrome/Edge over HTTPS or localhost, or use Offline Demo Mode).');
    }
    this.port = await nav.serial.requestPort();
    await this.port.open({ baudRate: 921600 });
    this.decoder.reset();
    this.running = true;

    const readable = this.port.readable;
    if (!readable) {
      throw new Error('Serial port opened without a readable stream.');
    }
    this.reader = readable.getReader();

    void (async () => {
      try {
        while (this.running && this.reader) {
          const { value, done } = await this.reader.read();
          if (done) break;
          if (value && value.length > 0) {
            const frames = this.decoder.pushChunk(value);
            if (frames.length > 0) onSamples(frames);
          }
        }
        onDisconnect('Device disconnected');
      } catch (err) {
        if (this.running) {
          onDisconnect(err instanceof Error ? err.message : 'Serial read error');
        }
      }
    })();
  }

  async disconnect(): Promise<void> {
    this.running = false;
    try {
      await this.reader?.cancel();
    } catch {
      // Ignore cancel errors during teardown
    }
    this.reader = null;
    try {
      await this.port?.close();
    } catch {
      // Ignore close errors during teardown
    }
    this.port = null;
  }
}
