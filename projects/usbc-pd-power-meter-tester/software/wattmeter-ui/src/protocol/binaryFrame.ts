// Exact TypeScript mirror of firmware/components/wattmeter_core/include/telemetry_proto.hpp
// 48-byte little-endian binary telemetry frame streamed at 100Hz over USB-Serial-JTAG.

export const TELEMETRY_MAGIC = 0x5750; // LE bytes: 0x50 ('P'), 0x57 ('W')
export const TELEMETRY_VERSION = 0x01;
export const TELEMETRY_FRAME_BYTES = 48;

export const FLAG_REVERSE_FLOW = 1 << 0;
export const FLAG_EPR_ACTIVE = 1 << 1;
export const FLAG_EMARKER_PRESENT = 1 << 2;
export const FLAG_CABLE_5A = 1 << 3;
export const FLAG_SCREEN_FLIPPED = 1 << 4;
export const FLAG_AUX_POWERED = 1 << 5;

export interface TelemetrySample {
  timestampMs: number;
  vbusV: number;
  currentA: number; // signed (+ forward, - reverse)
  powerW: number;
  rippleMvpp: number;
  dieTempC: number;
  energyWh: number;
  chargeMah: number;
  cc1V: number;
  cc2V: number;
  dpV: number;
  dnV: number;
  pdContractIdx: number;
  flags: number;
  cableMohm: number;
  seq: number;
  direction: 'FWD' | 'REV' | 'IDLE';
}

export function crc16CcittFalse(data: Uint8Array, length = data.length): number {
  let crc = 0xffff;
  for (let i = 0; i < length; i++) {
    crc ^= data[i] << 8;
    for (let b = 0; b < 8; b++) {
      if ((crc & 0x8000) !== 0) {
        crc = ((crc << 1) ^ 0x1021) & 0xffff;
      } else {
        crc = (crc << 1) & 0xffff;
      }
    }
  }
  return crc;
}

export function encodeTelemetryFrame(sample: TelemetrySample): Uint8Array {
  const buf = new Uint8Array(TELEMETRY_FRAME_BYTES);
  const view = new DataView(buf.buffer);

  view.setUint16(0, TELEMETRY_MAGIC, true);
  view.setUint8(2, TELEMETRY_VERSION);
  view.setUint8(3, 0x01); // SAMPLE
  view.setUint32(4, Math.round(sample.timestampMs) >>> 0, true);
  view.setUint32(8, Math.round(sample.vbusV * 1_000_000) >>> 0, true);
  view.setInt32(12, Math.round(sample.currentA * 1_000_000), true);
  view.setUint32(16, Math.round(Math.abs(sample.powerW) * 1_000) >>> 0, true);
  view.setUint16(20, Math.min(65535, Math.round(sample.rippleMvpp * 10)), true);
  view.setInt16(22, Math.round(sample.dieTempC * 10), true);
  view.setUint32(24, Math.round(sample.energyWh * 1_000) >>> 0, true);
  view.setUint32(28, Math.round(sample.chargeMah * 10) >>> 0, true);
  view.setUint16(32, Math.round(sample.cc1V * 1_000), true);
  view.setUint16(34, Math.round(sample.cc2V * 1_000), true);
  view.setUint16(36, Math.round(sample.dpV * 1_000), true);
  view.setUint16(38, Math.round(sample.dnV * 1_000), true);
  view.setUint8(40, sample.pdContractIdx & 0xff);
  view.setUint8(41, sample.flags & 0xff);
  view.setUint16(42, Math.min(65535, Math.round(sample.cableMohm)), true);
  view.setUint16(44, sample.seq & 0xffff, true);

  const crc = crc16CcittFalse(buf, 46);
  view.setUint16(46, crc, true);
  return buf;
}

export function decodeTelemetryFrame(buf: Uint8Array): TelemetrySample | null {
  if (buf.byteLength < TELEMETRY_FRAME_BYTES) return null;
  const view = new DataView(buf.buffer, buf.byteOffset, TELEMETRY_FRAME_BYTES);
  if (view.getUint16(0, true) !== TELEMETRY_MAGIC) return null;
  if (view.getUint8(2) !== TELEMETRY_VERSION) return null;

  const expectedCrc = crc16CcittFalse(buf.subarray(0, 46), 46);
  if (view.getUint16(46, true) !== expectedCrc) return null;

  const currentUa = view.getInt32(12, true);
  const currentA = currentUa / 1_000_000;
  const direction: 'FWD' | 'REV' | 'IDLE' =
    currentUa > 5000 ? 'FWD' : currentUa < -5000 ? 'REV' : 'IDLE';

  return {
    timestampMs: view.getUint32(4, true),
    vbusV: view.getUint32(8, true) / 1_000_000,
    currentA,
    powerW: view.getUint32(16, true) / 1_000,
    rippleMvpp: view.getUint16(20, true) / 10,
    dieTempC: view.getInt16(22, true) / 10,
    energyWh: view.getUint32(24, true) / 1_000,
    chargeMah: view.getUint32(28, true) / 10,
    cc1V: view.getUint16(32, true) / 1_000,
    cc2V: view.getUint16(34, true) / 1_000,
    dpV: view.getUint16(36, true) / 1_000,
    dnV: view.getUint16(38, true) / 1_000,
    pdContractIdx: view.getUint8(40),
    flags: view.getUint8(41),
    cableMohm: view.getUint16(42, true),
    seq: view.getUint16(44, true),
    direction,
  };
}

export class TelemetryStreamDecoder {
  private buf = new Uint8Array(TELEMETRY_FRAME_BYTES);
  private pos = 0;

  reset(): void {
    this.pos = 0;
  }

  pushChunk(chunk: Uint8Array): TelemetrySample[] {
    const out: TelemetrySample[] = [];
    for (let i = 0; i < chunk.length; i++) {
      const b = chunk[i];
      if (this.pos === 0) {
        if (b === 0x50) this.buf[this.pos++] = b;
        continue;
      }
      if (this.pos === 1) {
        if (b === 0x57) {
          this.buf[this.pos++] = b;
        } else if (b === 0x50) {
          this.buf[0] = b;
          this.pos = 1;
        } else {
          this.pos = 0;
        }
        continue;
      }
      this.buf[this.pos++] = b;
      if (this.pos < TELEMETRY_FRAME_BYTES) continue;

      const decoded = decodeTelemetryFrame(this.buf);
      if (decoded) {
        out.push(decoded);
        this.pos = 0;
      } else {
        let shift = 1;
        while (shift < TELEMETRY_FRAME_BYTES && this.buf[shift] !== 0x50) {
          shift++;
        }
        const remain = TELEMETRY_FRAME_BYTES - shift;
        if (remain > 0) {
          this.buf.copyWithin(0, shift, TELEMETRY_FRAME_BYTES);
        }
        this.pos = remain;
      }
    }
    return out;
  }
}
