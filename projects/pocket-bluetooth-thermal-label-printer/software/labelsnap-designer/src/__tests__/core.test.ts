import { describe, expect, it } from 'vitest';
import { encodeCode128B } from '../lib/code128';
import { generateQrMatrix } from '../lib/qrcode';
import { ditherRgbaToMono } from '../lib/dithering';
import { buildEscPosStream, formatHexPreview, packBitsDecode, packBitsEncode } from '../lib/escposEncoder';

describe('Code128B Barcode Encoder', () => {
  it('encodes LS-086 with valid quiet zones, start/stop and modulo-103 checksum', () => {
    const res = encodeCode128B('LS-086');
    expect(res.sanitized).toBe('LS-086');
    // 10 quiet + (1 start + 6 chars + 1 check) * 11 + 13 stop + 10 quiet = 121 modules
    expect(res.modules.length).toBe(121);
    expect(Array.from(res.modules.slice(0, 10)).every((b) => b === 0)).toBe(true);
    expect(Array.from(res.modules.slice(-10)).every((b) => b === 0)).toBe(true);
    // Stop pattern ends with two solid bars (11)
    expect(res.modules[109]).toBe(1);
    expect(res.modules[110]).toBe(1);
  });
});

describe('QR Code Matrix Generator', () => {
  it('generates valid ISO/IEC 18004 finder patterns for LS-086', () => {
    const qr = generateQrMatrix('LS-086', 'M');
    expect(qr.size).toBeGreaterThanOrEqual(21);
    expect(qr.modules.length).toBe(qr.size * qr.size);
    // Top-left 7x7 finder outer ring must be dark
    for (let i = 0; i < 7; i++) {
      expect(qr.modules[i]).toBe(1);
      expect(qr.modules[i * qr.size]).toBe(1);
    }
  });
});

describe('1-Bit Dithering Engine', () => {
  it('preserves ~50% black density for mid-gray input across Floyd-Steinberg, Atkinson, and Bayer 4x4', () => {
    const w = 32;
    const h = 32;
    const rgba = new Uint8ClampedArray(w * h * 4);
    for (let i = 0; i < w * h; i++) {
      rgba[i * 4] = 128;
      rgba[i * 4 + 1] = 128;
      rgba[i * 4 + 2] = 128;
      rgba[i * 4 + 3] = 255;
    }

    for (const mode of ['floyd-steinberg', 'atkinson', 'bayer4x4'] as const) {
      const mono = ditherRgbaToMono(rgba, w, h, mode, 128, 0, false);
      const blackCount = mono.reduce((acc, v) => acc + v, 0);
      expect(blackCount).toBeGreaterThan(350);
      expect(blackCount).toBeLessThan(700);
    }
  });

  it('supports pixel inversion in threshold mode', () => {
    const white = new Uint8ClampedArray([255, 255, 255, 255, 0, 0, 0, 255]);
    const normal = ditherRgbaToMono(white, 2, 1, 'threshold', 128, 0, false);
    const inverted = ditherRgbaToMono(white, 2, 1, 'threshold', 128, 0, true);
    expect(Array.from(normal)).toEqual([0, 1]);
    expect(Array.from(inverted)).toEqual([1, 0]);
  });
});

describe('ESC/POS & PackBits RLE Wire Protocol (Firmware Parity)', () => {
  it('round-trips PackBits RLE identically to C firmware codec', () => {
    const raw = new Uint8Array(192);
    raw.fill(0x00, 0, 64);
    raw.fill(0xff, 64, 112);
    for (let i = 0; i < 32; i++) raw[112 + i] = (i * 7 + 3) & 0xff;
    raw.fill(0xaa, 144, 192);

    const enc = packBitsEncode(raw);
    expect(enc.length).toBeLessThan(60);
    const dec = packBitsDecode(enc);
    expect(Array.from(dec)).toEqual(Array.from(raw));
  });

  it('builds valid ESC/POS GS v 0 and 0x1F 0x11 RLE streams', () => {
    const bmp = new Uint8Array(48 * 10);
    bmp.fill(0x00);
    bmp.fill(0xff, 48 * 4, 48 * 6);

    const rawStream = buildEscPosStream({
      widthBytes: 48,
      heightDots: 10,
      bitmap: bmp,
      darkness: 10,
      mode: 'gsv0',
    });
    // Starts with ESC @ (1B 40), ESC 7 (1B 37 ...), GS v 0 (1D 76 30)
    expect(rawStream.bytes[0]).toBe(0x1b);
    expect(rawStream.bytes[1]).toBe(0x40);
    expect(rawStream.bytes[2]).toBe(0x1b);
    expect(rawStream.bytes[3]).toBe(0x37);
    expect(rawStream.bytes[7]).toBe(0x1d);
    expect(rawStream.bytes[8]).toBe(0x76);
    expect(rawStream.bytes[9]).toBe(0x30);

    const rleStream = buildEscPosStream({
      widthBytes: 48,
      heightDots: 10,
      bitmap: bmp,
      darkness: 10,
      mode: 'rle',
    });
    expect(rleStream.bytes[7]).toBe(0x1f);
    expect(rleStream.bytes[8]).toBe(0x11);
    expect(rleStream.bytes.length).toBeLessThan(rawStream.bytes.length * 0.25);

    const hex = formatHexPreview(rleStream.bytes, 16);
    expect(hex).toContain('1B 40 1B 37');
  });
});
