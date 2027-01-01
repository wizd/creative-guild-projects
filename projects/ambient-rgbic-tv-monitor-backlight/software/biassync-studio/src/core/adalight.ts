import type { Rgb } from './types.ts';
import { clampByte } from './color.ts';

/**
 * Encodes RGB pixels into Hyperion / Adalight binary serial frame:
 * ['A','d','a', hi, lo, hi ^ lo ^ 0x55, R0, G0, B0, ...]
 */
export function encodeAdalightFrame(pixels: Rgb[]): Uint8Array {
  const count = Math.max(1, pixels.length);
  const countMinus1 = count - 1;
  const hi = (countMinus1 >> 8) & 0xff;
  const lo = countMinus1 & 0xff;
  const chk = hi ^ lo ^ 0x55;

  const buf = new Uint8Array(6 + count * 3);
  buf[0] = 0x41; // 'A'
  buf[1] = 0x64; // 'd'
  buf[2] = 0x61; // 'a'
  buf[3] = hi;
  buf[4] = lo;
  buf[5] = chk;

  for (let i = 0; i < pixels.length; i++) {
    const off = 6 + i * 3;
    buf[off] = clampByte(pixels[i].r);
    buf[off + 1] = clampByte(pixels[i].g);
    buf[off + 2] = clampByte(pixels[i].b);
  }
  return buf;
}

export function decodeAdalightFrame(bytes: Uint8Array): Rgb[] | null {
  if (bytes.length < 9) return null;
  if (bytes[0] !== 0x41 || bytes[1] !== 0x64 || bytes[2] !== 0x61) return null;
  const hi = bytes[3];
  const lo = bytes[4];
  const chk = bytes[5];
  if (((hi ^ lo ^ 0x55) & 0xff) !== chk) return null;

  const ledCount = ((hi << 8) | lo) + 1;
  if (bytes.length < 6 + ledCount * 3) return null;

  const out: Rgb[] = new Array(ledCount);
  for (let i = 0; i < ledCount; i++) {
    const off = 6 + i * 3;
    out[i] = { r: bytes[off], g: bytes[off + 1], b: bytes[off + 2] };
  }
  return out;
}

/**
 * Encodes RGB pixels into a UDP DDP v1 packet (port 4048).
 */
export function encodeDdpPacket(pixels: Rgb[], seq = 1, push = true): Uint8Array {
  const dataLen = pixels.length * 3;
  const buf = new Uint8Array(10 + dataLen);
  buf[0] = 0x40 | (push ? 0x01 : 0x00);
  buf[1] = seq & 0x0f;
  buf[2] = 0x01; // RGB 24-bit
  buf[3] = 0x01; // Default output
  buf[4] = 0;
  buf[5] = 0;
  buf[6] = 0;
  buf[7] = 0;
  buf[8] = (dataLen >> 8) & 0xff;
  buf[9] = dataLen & 0xff;
  for (let i = 0; i < pixels.length; i++) {
    const off = 10 + i * 3;
    buf[off] = clampByte(pixels[i].r);
    buf[off + 1] = clampByte(pixels[i].g);
    buf[off + 2] = clampByte(pixels[i].b);
  }
  return buf;
}

export function formatHexPreview(bytes: Uint8Array, maxBytes = 24): string {
  const slice = bytes.slice(0, maxBytes);
  const hex = Array.from(slice, (b) => b.toString(16).padStart(2, '0').toUpperCase()).join(' ');
  return bytes.length > maxBytes ? `${hex} ... (${bytes.length} B)` : `${hex} (${bytes.length} B)`;
}
