import { describe, expect, it } from 'vitest';
import {
  buildIconRleFrame,
  Command,
  crc16Ccitt,
  decodeRle565,
  encodeFrame,
  encodeRle565,
  hotkeyToHidReport,
  rgbaToRgb565,
} from './streamkeyProtocol';

describe('StreamKey binary protocol cross-verified with C++17 firmware', () => {
  it('matches CRC-16/CCITT-FALSE standard vector "123456789" -> 0x29B1', () => {
    const data = new TextEncoder().encode('123456789');
    expect(crc16Ccitt(data)).toBe(0x29b1);
  });

  it('matches exact golden brightness frame from C++17 firmware test (534B01060701005578EA)', () => {
    const frame = encodeFrame(Command.SetBrightness, 7, new Uint8Array([85]));
    const hex = Array.from(frame, (b) => b.toString(16).padStart(2, '0').toUpperCase()).join('');
    expect(hex).toBe('534B01060701005578EA');
  });

  it('round-trips 72x72 RLE-RGB565 icon with >70% compression savings', () => {
    const pixels = new Uint16Array(72 * 72);
    const bg = rgbaToRgb565(15, 23, 42);
    const ring = rgbaToRgb565(244, 63, 94);
    pixels.fill(bg);
    for (let y = 20; y < 52; y++) {
      for (let x = 20; x < 52; x++) {
        pixels[y * 72 + x] = ring;
      }
    }
    const rle = encodeRle565(pixels);
    const decoded = decodeRle565(rle, 72 * 72);
    expect(decoded).not.toBeNull();
    expect(Array.from(decoded!)).toEqual(Array.from(pixels));

    const built = buildIconRleFrame(0, 1, 72, 72, pixels, 12);
    expect(built.savingsPct).toBeGreaterThan(70);
    expect(built.frame[0]).toBe(0x53);
    expect(built.frame[1]).toBe(0x4b);
  });

  it('maps hotkeys to exact USB HID Usage Page 0x07 reports', () => {
    const rep = hotkeyToHidReport({
      ctrl: true,
      shift: true,
      alt: false,
      meta: false,
      key: 'M',
    });
    expect(rep.modifiers).toBe(0x03);
    expect(rep.usage).toBe(0x10);
    expect(rep.label).toBe('Ctrl+Shift+M');
  });
});
