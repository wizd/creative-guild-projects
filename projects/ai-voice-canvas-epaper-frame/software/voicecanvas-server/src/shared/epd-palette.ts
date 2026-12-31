import type { PaletteColor, PaletteId } from './types.js';

export const EPD_WIDTH = 800;
export const EPD_HEIGHT = 480;
export const EPD_MAGIC = 'VC6E';
export const EPD_VERSION = 1;
export const EPD_HEADER_BYTES = 16;
export const EPD_PAYLOAD_BYTES = (EPD_WIDTH * EPD_HEIGHT) / 2; // 192,000 bytes (4-bit per pixel)
export const EPD_TOTAL_BYTES = EPD_HEADER_BYTES + EPD_PAYLOAD_BYTES; // 192,016 bytes

/**
 * Waveshare 7.3" Spectra 6 (E6) hardware nibble mapping:
 *   0x0 Black, 0x1 White, 0x2 Yellow, 0x3 Red, 0x5 Blue, 0x6 Green
 * Note: paperRgb values approximate physical reflective matte E-Paper ink under D65 light
 * so the studio preview closely matches the real framed panel.
 */
export const SPECTRA6_PALETTE: readonly PaletteColor[] = [
  { name: 'Black', zhName: '玄黑', nibble: 0x0, idealRgb: [0, 0, 0], paperRgb: [28, 28, 30] },
  { name: 'White', zhName: '宣白', nibble: 0x1, idealRgb: [255, 255, 255], paperRgb: [238, 235, 226] },
  { name: 'Yellow', zhName: '藤黄', nibble: 0x2, idealRgb: [255, 235, 0], paperRgb: [226, 198, 46] },
  { name: 'Red', zhName: '朱红', nibble: 0x3, idealRgb: [220, 20, 20], paperRgb: [178, 48, 40] },
  { name: 'Blue', zhName: '靛蓝', nibble: 0x5, idealRgb: [20, 75, 205], paperRgb: [44, 86, 146] },
  { name: 'Green', zhName: '石绿', nibble: 0x6, idealRgb: [25, 155, 55], paperRgb: [54, 114, 68] },
] as const;

/**
 * Legacy 7.3" ACeP 7-color (F) hardware nibble mapping:
 *   0x0 Black, 0x1 White, 0x2 Green, 0x3 Blue, 0x4 Red, 0x5 Yellow, 0x6 Orange
 */
export const ACEP7_PALETTE: readonly PaletteColor[] = [
  { name: 'Black', zhName: '玄黑', nibble: 0x0, idealRgb: [0, 0, 0], paperRgb: [30, 30, 32] },
  { name: 'White', zhName: '宣白', nibble: 0x1, idealRgb: [255, 255, 255], paperRgb: [236, 233, 224] },
  { name: 'Green', zhName: '石绿', nibble: 0x2, idealRgb: [25, 155, 55], paperRgb: [56, 112, 66] },
  { name: 'Blue', zhName: '靛蓝', nibble: 0x3, idealRgb: [20, 75, 205], paperRgb: [46, 84, 144] },
  { name: 'Red', zhName: '朱红', nibble: 0x4, idealRgb: [220, 20, 20], paperRgb: [176, 48, 42] },
  { name: 'Yellow', zhName: '藤黄', nibble: 0x5, idealRgb: [255, 235, 0], paperRgb: [224, 196, 48] },
  { name: 'Orange', zhName: '赭橙', nibble: 0x6, idealRgb: [240, 125, 20], paperRgb: [208, 114, 42] },
] as const;

export function getPalette(id: PaletteId): readonly PaletteColor[] {
  return id === 'acep7' ? ACEP7_PALETTE : SPECTRA6_PALETTE;
}

export function paletteIdToByte(id: PaletteId): number {
  return id === 'acep7' ? 1 : 0;
}
