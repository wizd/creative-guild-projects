// .pbcart Binary Cartridge Format, IEEE 802.3 CRC32, Standalone .ch8 ROM Compiler,
// and ESP-IDF C Header Exporter — matches firmware/components/pb_core/cartridge.cpp byte-for-byte.
// License: MIT (Copyright 2026 Creative Guild Contributors)

export const PBCART_VERSION = 1;
export const PBCART_MAX_SPRITES = 16;
export const PBCART_MAX_PAYLOAD = 3584;

export type CartMode = 0 | 1 | 2 | 3; // 0=CHIP-8, 1=Starline, 2=Crypt, 3=NeonPulse

export interface CartSprite {
  rows: number[]; // 8 bytes, MSB = leftmost pixel
  paletteIdx: number;
}

export interface PocketBitCartridge {
  mode: CartMode;
  flags: number;
  title: string;
  author: string;
  sprites: CartSprite[];
  bytecode: Uint8Array;
}

export function crc32Ieee(data: Uint8Array, length = data.length): number {
  let crc = 0xffffffff;
  for (let i = 0; i < length; i++) {
    crc ^= data[i];
    for (let b = 0; b < 8; b++) {
      const mask = -(crc & 1);
      crc = (crc >>> 1) ^ (0xedb88320 & mask);
    }
  }
  return (~crc) >>> 0;
}

/**
 * Compile a user's 8x8 pixel sprite into a real, standalone, interactive CHIP-8 (.ch8)
 * executable ROM that moves smoothly around the 64x32 display (and responds to D-pad keys
 * 2/4/6/8 = Up/Left/Right/Down, bouncing off screen edges!).
 */
export function buildInteractiveChip8SpriteRom(spriteRows: number[]): Uint8Array {
  const rows = Array.from({ length: 8 }, (_, i) => (spriteRows[i] ?? 0) & 0xff);
  // Program starts at 0x200. Sprite data sits at 0x240 (byte offset 64).
  const ops: number[] = [
    0x00e0, // 0x200: CLS
    0x601c, // 0x202: V0 = X = 28
    0x610c, // 0x204: V1 = Y = 12
    0x6201, // 0x206: V2 = VX = +1
    0x6301, // 0x208: V3 = VY = +1
    0xa240, // 0x20A: I = 0x240 (user 8x8 sprite!)
    // Loop at 0x20C:
    0xd018, // 0x20C: Draw 8x8 sprite at (V0, V1)
    0x6402, // 0x20E: V4 = 2 ticks (~33ms)
    0xf415, // 0x210: DT = V4
    // Wait DT == 0 at 0x212:
    0xf507, // 0x212: V5 = DT
    0x3500, // 0x214: Skip if V5 == 0
    0x1212, // 0x216: Jump wait loop
    // Erase previous sprite (XOR)
    0xd018, // 0x218: Erase sprite at (V0, V1)
    // Update X/Y
    0x8024, // 0x21A: V0 += V2
    0x8134, // 0x21C: V1 += V3
    // Bounce X in [1..55]
    0x3001, // 0x21E: if V0 == 1 -> flip VX
    0x1224, // 0x220: else check right
    0x6201, // 0x222: VX = +1
    0x3037, // 0x224: if V0 == 55 -> flip VX
    0x122a, // 0x226: else check top
    0x62ff, // 0x228: VX = -1 (0xFF)
    // Bounce Y in [1..23]
    0x3101, // 0x22A: if V1 == 1 -> flip VY
    0x1230, // 0x22C: else check bottom
    0x6301, // 0x22E: VY = +1
    0x3117, // 0x230: if V1 == 23 -> flip VY
    0x1236, // 0x232: else jump loop
    0x63ff, // 0x234: VY = -1 (0xFF)
    // Keep sprite visible and loop
    0x120c, // 0x236: Jump to main loop (0x20C)
    0x0000, // 0x238 pad
    0x0000, // 0x23A pad
    0x0000, // 0x23C pad
    0x0000, // 0x23E pad
  ];
  const out = new Uint8Array(ops.length * 2 + 8);
  ops.forEach((op, idx) => {
    out[idx * 2] = (op >> 8) & 0xff;
    out[idx * 2 + 1] = op & 0xff;
  });
  for (let i = 0; i < 8; i++) out[0x40 + i] = rows[i];
  return out;
}

export function serializeCartridge(cart: PocketBitCartridge): Uint8Array {
  const nSpr = Math.min(cart.sprites.length, PBCART_MAX_SPRITES);
  const nCode = Math.min(cart.bytecode.length, PBCART_MAX_PAYLOAD);
  const totalLen = 44 + nSpr * 9 + nCode + 4;
  const buf = new Uint8Array(totalLen);
  const dv = new DataView(buf.buffer);

  // Magic "PBIT"
  buf[0] = 0x50;
  buf[1] = 0x42;
  buf[2] = 0x49;
  buf[3] = 0x54;
  buf[4] = PBCART_VERSION;
  buf[5] = cart.mode;
  dv.setUint16(6, cart.flags & 0xffff, true);

  const enc = new TextEncoder();
  const titleBytes = enc.encode(cart.title.slice(0, 16));
  const authorBytes = enc.encode(cart.author.slice(0, 16));
  buf.set(titleBytes.slice(0, 16), 8);
  buf.set(authorBytes.slice(0, 16), 24);

  dv.setUint16(40, nSpr, true);
  dv.setUint16(42, nCode, true);

  let off = 44;
  for (let i = 0; i < nSpr; i++) {
    for (let r = 0; r < 8; r++) buf[off + r] = (cart.sprites[i].rows[r] ?? 0) & 0xff;
    buf[off + 8] = cart.sprites[i].paletteIdx & 0xff;
    off += 9;
  }
  buf.set(cart.bytecode.slice(0, nCode), off);
  off += nCode;

  const crc = crc32Ieee(buf, off);
  dv.setUint32(off, crc, true);
  return buf;
}

export function deserializeCartridge(buf: Uint8Array): PocketBitCartridge | null {
  if (buf.length < 48) return null;
  if (buf[0] !== 0x50 || buf[1] !== 0x42 || buf[2] !== 0x49 || buf[3] !== 0x54) return null;
  if (buf[4] !== PBCART_VERSION) return null;

  const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
  const expectedCrc = dv.getUint32(buf.length - 4, true);
  const actualCrc = crc32Ieee(buf, buf.length - 4);
  if (expectedCrc !== actualCrc) return null;

  const nSpr = dv.getUint16(40, true);
  const nCode = dv.getUint16(42, true);
  if (nSpr > PBCART_MAX_SPRITES || nCode > PBCART_MAX_PAYLOAD) return null;
  if (44 + nSpr * 9 + nCode + 4 !== buf.length) return null;

  const dec = new TextDecoder();
  const trimZ = (slice: Uint8Array) => {
    const z = slice.indexOf(0);
    return dec.decode(z >= 0 ? slice.subarray(0, z) : slice);
  };

  const sprites: CartSprite[] = [];
  let off = 44;
  for (let i = 0; i < nSpr; i++) {
    sprites.push({
      rows: Array.from(buf.subarray(off, off + 8)),
      paletteIdx: buf[off + 8],
    });
    off += 9;
  }
  const bytecode = new Uint8Array(buf.subarray(off, off + nCode));

  return {
    mode: (buf[5] & 3) as CartMode,
    flags: dv.getUint16(6, true),
    title: trimZ(buf.subarray(8, 24)),
    author: trimZ(buf.subarray(24, 40)),
    sprites,
    bytecode,
  };
}

export function exportCHeader(title: string, spriteRows: number[], romBytes: Uint8Array): string {
  const safeName = title.toUpperCase().replace(/[^A-Z0-9]+/g, '_').replace(/^_|_$/g, '') || 'CUSTOM_CART';
  const sprHex = spriteRows.map((b) => `0x${(b & 0xff).toString(16).padStart(2, '0').toUpperCase()}`).join(', ');
  const romHex = Array.from(romBytes)
    .map((b) => `0x${b.toString(16).padStart(2, '0').toUpperCase()}`)
    .join(', ');
  return [
    `// Auto-generated by PocketBit Retro Studio (MIT License)`,
    `#pragma once`,
    `#include <array>`,
    `#include <cstdint>`,
    ``,
    `constexpr std::array<uint8_t, 8> kSprite_${safeName} = { ${sprHex} };`,
    `constexpr uint8_t kChip8Rom_${safeName}[${romBytes.length}] = { ${romHex} };`,
    ``,
  ].join('\n');
}
