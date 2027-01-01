import { EqBand, FilterType } from "../dsp/biquad.js";

export const FRAME_SYNC_0 = 0xaa;
export const FRAME_SYNC_1 = 0x55;

export const enum CommandId {
  GetStatus = 0x01,
  SetBand = 0x02,
  SetPreamp = 0x03,
  SetCrossfeed = 0x04,
  LoadPreset = 0x05,
  ResetFlat = 0x06,
  AckOk = 0x80,
  AckStatus = 0x81,
  AckError = 0xff,
}

export type CrossfeedModeId = 0 | 1 | 2 | 3;

export interface HardwareTelemetry {
  connectedMode: "virtual" | "webserial" | "webhid";
  sampleRateHz: number;
  relayActive: boolean;
  gainHigh: boolean;
  crossfeed: CrossfeedModeId;
  preampDb: number;
  clipCount: number;
  lastFrameHex: string;
  syncedFrames: number;
}

const TYPE_TO_CODE: Record<FilterType, number> = {
  PK: 0,
  LSC: 1,
  HSC: 2,
  LP: 3,
  HP: 4,
};

/** Exact CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF) matching C++ firmware. */
export function crc16Ccitt(bytes: Uint8Array): number {
  let crc = 0xffff;
  for (let i = 0; i < bytes.length; i++) {
    crc ^= bytes[i] << 8;
    for (let bit = 0; bit < 8; bit++) {
      if ((crc & 0x8000) !== 0) {
        crc = ((crc << 1) ^ 0x1021) & 0xffff;
      } else {
        crc = (crc << 1) & 0xffff;
      }
    }
  }
  return crc;
}

export function encodeFrame(cmd: CommandId, payload: Uint8Array = new Uint8Array(0)): Uint8Array {
  const frame = new Uint8Array(7 + payload.length);
  frame[0] = FRAME_SYNC_0;
  frame[1] = FRAME_SYNC_1;
  frame[2] = cmd;
  frame[3] = payload.length & 0xff;
  frame[4] = (payload.length >> 8) & 0xff;
  frame.set(payload, 5);
  const crc = crc16Ccitt(frame.subarray(2, 5 + payload.length));
  frame[5 + payload.length] = crc & 0xff;
  frame[6 + payload.length] = (crc >> 8) & 0xff;
  return frame;
}

export function decodeFrame(raw: Uint8Array): { cmd: CommandId; payload: Uint8Array } | null {
  if (raw.length < 7 || raw[0] !== FRAME_SYNC_0 || raw[1] !== FRAME_SYNC_1) {
    return null;
  }
  const len = raw[3] | (raw[4] << 8);
  if (raw.length !== 7 + len) return null;
  const expected = raw[5 + len] | (raw[6 + len] << 8);
  const actual = crc16Ccitt(raw.subarray(2, 5 + len));
  if (expected !== actual) return null;
  return {
    cmd: raw[2] as CommandId,
    payload: raw.slice(5, 5 + len),
  };
}

export function encodeSetBandFrame(bandIndex: number, band: EqBand): Uint8Array {
  const payload = new Uint8Array(9);
  const dv = new DataView(payload.buffer);
  dv.setUint8(0, bandIndex);
  dv.setUint8(1, band.enabled ? 1 : 0);
  dv.setUint8(2, TYPE_TO_CODE[band.type]);
  dv.setUint16(3, Math.round(band.freqHz * 10), true);
  dv.setInt16(5, Math.round(band.gainDb * 100), true);
  dv.setUint16(7, Math.round(band.q * 1000), true);
  return encodeFrame(CommandId.SetBand, payload);
}

export function encodeSetPreampFrame(preampDb: number): Uint8Array {
  const payload = new Uint8Array(2);
  new DataView(payload.buffer).setInt16(0, Math.round(preampDb * 100), true);
  return encodeFrame(CommandId.SetPreamp, payload);
}

export function encodeSetCrossfeedFrame(mode: CrossfeedModeId): Uint8Array {
  return encodeFrame(CommandId.SetCrossfeed, new Uint8Array([mode]));
}

export function frameToHex(frame: Uint8Array): string {
  return Array.from(frame)
    .map((b) => b.toString(16).toUpperCase().padStart(2, "0"))
    .join(" ");
}

export class HardwareBridge {
  private mode: "virtual" | "webserial" | "webhid" = "virtual";
  private syncedFrames = 0;
  private lastFrameHex = "";
  private serialWriter: WritableStreamDefaultWriter<Uint8Array> | null = null;

  getMode(): "virtual" | "webserial" | "webhid" {
    return this.mode;
  }

  getStats(): { syncedFrames: number; lastFrameHex: string } {
    return { syncedFrames: this.syncedFrames, lastFrameHex: this.lastFrameHex };
  }

  async connectWebSerial(): Promise<string> {
    const nav = navigator as Navigator & {
      serial?: { requestPort: () => Promise<{ open: (o: { baudRate: number }) => Promise<void>; writable: WritableStream<Uint8Array> | null }> };
    };
    if (!nav.serial) {
      this.mode = "virtual";
      return "WebSerial unavailable in this browser — running in Virtual HiFiDesk DAC Simulator mode.";
    }
    try {
      const port = await nav.serial.requestPort();
      await port.open({ baudRate: 115200 });
      this.serialWriter = port.writable ? port.writable.getWriter() : null;
      this.mode = "webserial";
      return "Connected to HiFiDesk DAC over WebSerial (115200 8N1).";
    } catch {
      this.mode = "virtual";
      return "No hardware port selected — staying in Virtual HiFiDesk DAC Simulator mode.";
    }
  }

  async sendFrame(frame: Uint8Array): Promise<boolean> {
    // Verify our own frame integrity before transmission
    if (!decodeFrame(frame)) return false;
    this.lastFrameHex = frameToHex(frame);
    this.syncedFrames += 1;
    if (this.mode === "webserial" && this.serialWriter) {
      await this.serialWriter.write(frame);
    }
    return true;
  }

  async syncFullProfile(
    bands: EqBand[],
    preampDb: number,
    crossfeed: CrossfeedModeId
  ): Promise<{ framesSent: number; lastHex: string }> {
    await this.sendFrame(encodeSetPreampFrame(preampDb));
    await this.sendFrame(encodeSetCrossfeedFrame(crossfeed));
    for (let i = 0; i < bands.length; i++) {
      await this.sendFrame(encodeSetBandFrame(i, bands[i]));
    }
    return { framesSent: bands.length + 2, lastHex: this.lastFrameHex };
  }
}
