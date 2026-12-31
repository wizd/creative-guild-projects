import { describe, expect, it } from 'vitest';
import { EPD_HEIGHT, EPD_TOTAL_BYTES, EPD_WIDTH, SPECTRA6_PALETTE } from '../src/shared/epd-palette.js';
import { crc32 } from '../src/server/crc32.js';
import {
  decodeImageBuffer,
  ditherToEpd6,
  encodePng,
  packEpd6Binary,
  resizeCoverRgba,
  unpackEpd6Binary,
} from '../src/server/dither.js';
import { generateProceduralArtwork, resolveStyleFromPrompt } from '../src/server/procedural-art.js';

describe('CRC32 & .epd6 binary contract', () => {
  it('computes standard IEEE 802.3 CRC32 for "123456789"', () => {
    const val = crc32(Buffer.from('123456789', 'ascii'));
    expect(val).toBe(0xcbf43926);
  });

  it('packs and unpacks 800x480 4-bit nibbles with exact 192,016 bytes and valid CRC32', () => {
    const nibbles = new Uint8Array(EPD_WIDTH * EPD_HEIGHT);
    const validCodes = SPECTRA6_PALETTE.map((c) => c.nibble);
    for (let i = 0; i < nibbles.length; i++) {
      nibbles[i] = validCodes[i % validCodes.length];
    }
    const { buffer, checksum } = packEpd6Binary(nibbles, EPD_WIDTH, EPD_HEIGHT, 'spectra6', false);
    expect(buffer.length).toBe(EPD_TOTAL_BYTES);

    const parsed = unpackEpd6Binary(buffer);
    expect(parsed.magic).toBe('VC6E');
    expect(parsed.version).toBe(1);
    expect(parsed.paletteByte).toBe(0);
    expect(parsed.width).toBe(800);
    expect(parsed.height).toBe(480);
    expect(parsed.crc32).toBe(checksum);
    expect(parsed.crcValid).toBe(true);
    expect(parsed.nibbles[0]).toBe(validCodes[0]);
    expect(parsed.nibbles[1]).toBe(validCodes[1]);
    expect(parsed.nibbles[nibbles.length - 1]).toBe(validCodes[(nibbles.length - 1) % validCodes.length]);
  });

  it('detects payload corruption via CRC32', () => {
    const nibbles = new Uint8Array(16 * 16).fill(0x1);
    const { buffer } = packEpd6Binary(nibbles, 16, 16, 'spectra6');
    buffer[20] ^= 0xff;
    const parsed = unpackEpd6Binary(buffer);
    expect(parsed.crcValid).toBe(false);
  });
});

describe('Floyd-Steinberg 6-Color Spectra 6 dithering engine', () => {
  it('maps pure red, blue, green, yellow, black, white patches accurately to Spectra 6 nibbles', () => {
    const w = 60;
    const h = 20;
    const data = new Uint8Array(w * h * 4);
    const patches: Array<[number, number, number]> = [
      [10, 10, 10], // Black 0x0
      [250, 250, 245], // White 0x1
      [245, 225, 20], // Yellow 0x2
      [215, 25, 25], // Red 0x3
      [25, 70, 195], // Blue 0x5
      [30, 145, 55], // Green 0x6
    ];
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const p = Math.floor(x / 10);
        const idx = (y * w + x) * 4;
        data[idx] = patches[p][0];
        data[idx + 1] = patches[p][1];
        data[idx + 2] = patches[p][2];
        data[idx + 3] = 255;
      }
    }

    const res = ditherToEpd6(
      { width: w, height: h, data },
      { palette: 'spectra6', algorithm: 'floyd-steinberg', saturation: 1.0, contrast: 1.0, ditherStrength: 0.5 },
      w,
      h,
    );
    const unpacked = unpackEpd6Binary(res.epd6Buffer);
    expect(unpacked.crcValid).toBe(true);

    const expectedNibbles = [0x0, 0x1, 0x2, 0x3, 0x5, 0x6];
    for (let p = 0; p < 6; p++) {
      const sample = unpacked.nibbles[10 * w + p * 10 + 5];
      expect(sample).toBe(expectedNibbles[p]);
    }
  });

  it('produces valid 800x480 PNG preview & 192,016-byte .epd6 for all 3 algorithms', () => {
    const { image } = generateProceduralArtwork('Misty ink-wash mountain at dusk', 'ink-wash');
    for (const algorithm of ['floyd-steinberg', 'atkinson', 'ordered-bayer'] as const) {
      const res = ditherToEpd6(image, { algorithm, palette: 'spectra6', serpentine: true });
      expect(res.epd6Buffer.length).toBe(EPD_TOTAL_BYTES);
      const decoded = decodeImageBuffer(res.previewPng);
      expect(decoded.width).toBe(EPD_WIDTH);
      expect(decoded.height).toBe(EPD_HEIGHT);
      const pctSum = Object.values(res.histogram).reduce((a, b) => a + b, 0);
      expect(pctSum).toBeGreaterThan(99.5);
      expect(pctSum).toBeLessThanOrEqual(100.5);
    }
  });

  it('cover-crops arbitrary aspect ratios cleanly and encodes/decodes PNG round-trip', () => {
    const tall = { width: 100, height: 200, data: new Uint8Array(100 * 200 * 4).fill(180) };
    const cropped = resizeCoverRgba(tall, 80, 48);
    expect(cropped.width).toBe(80);
    expect(cropped.height).toBe(48);
    const png = encodePng(cropped);
    const back = decodeImageBuffer(png);
    expect(back.width).toBe(80);
    expect(back.height).toBe(48);
  });

  it('resolves prompt intent to matching procedural art styles', () => {
    expect(resolveStyleFromPrompt('包豪斯极简几何构成', 'auto')).toBe('bauhaus');
    expect(resolveStyleFromPrompt('Starry cosmos aurora moon', 'auto')).toBe('nocturne-cosmos');
    expect(resolveStyleFromPrompt('浮世绘落日海浪', 'auto')).toBe('ukiyo-sunset');
    expect(resolveStyleFromPrompt('竹叶与红果植物版画', 'auto')).toBe('botanical-woodblock');
    expect(resolveStyleFromPrompt('江南烟雨山水孤舟', 'auto')).toBe('ink-wash');
  });
});
