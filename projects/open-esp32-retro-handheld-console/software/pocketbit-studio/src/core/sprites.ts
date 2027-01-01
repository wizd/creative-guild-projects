// Original MIT 8x8 Pixel Sprite Presets & Manipulation Helpers
// License: MIT (Copyright 2026 Creative Guild Contributors)

export interface SpritePreset {
  id: string;
  name: string;
  cnName: string;
  color: string;
  rows: number[];
}

export const PALETTE_SWATCHES = [
  { name: 'Mint LED', hex: '#5ce8ba' },
  { name: 'Persimmon A', hex: '#f26138' },
  { name: 'Sky Cyan', hex: '#38bdf8' },
  { name: 'Lavender X', hex: '#a29be0' },
  { name: 'Solar Gold', hex: '#facc15' },
  { name: 'Neon Magenta', hex: '#e879f9' },
  { name: 'Warm Cream', hex: '#eeeade' },
];

export const SPRITE_PRESETS: SpritePreset[] = [
  {
    id: 'starfighter',
    name: 'Starfighter',
    cnName: '星际战机',
    color: '#38bdf8',
    rows: [0x18, 0x3c, 0x3c, 0x7e, 0xff, 0xdb, 0x81, 0x24],
  },
  {
    id: 'crypt-hero',
    name: 'Crypt Knight',
    cnName: '地牢骑士',
    color: '#f26138',
    rows: [0x3c, 0x42, 0x5a, 0x42, 0x3c, 0x7e, 0x3c, 0x24],
  },
  {
    id: 'pulse-gem',
    name: 'Pulse Gem',
    cnName: '霓虹晶核',
    color: '#5ce8ba',
    rows: [0x18, 0x3c, 0x7e, 0xff, 0xff, 0x7e, 0x3c, 0x18],
  },
  {
    id: 'cyber-slime',
    name: 'Cyber Slime',
    cnName: '像素史莱姆',
    color: '#4ade80',
    rows: [0x00, 0x3c, 0x7e, 0xdb, 0xff, 0xff, 0x7e, 0x00],
  },
  {
    id: 'pocket-bot',
    name: 'Pocket Bot',
    cnName: '掌机机器人',
    color: '#a29be0',
    rows: [0x18, 0x7e, 0xdb, 0xff, 0x7e, 0x3c, 0x66, 0x42],
  },
  {
    id: 'star-crown',
    name: 'Pixel Crown',
    cnName: '创客王冠',
    color: '#facc15',
    rows: [0x81, 0xc3, 0xe7, 0xff, 0xff, 0x7e, 0x7e, 0x00],
  },
];

export function togglePixel(rows: number[], x: number, y: number, value?: boolean): number[] {
  const next = [...rows];
  const mask = 1 << (7 - x);
  if (value === undefined) next[y] ^= mask;
  else if (value) next[y] |= mask;
  else next[y] &= ~mask;
  next[y] &= 0xff;
  return next;
}

export function getSpritePixel(rows: number[], x: number, y: number): boolean {
  return Boolean(((rows[y] ?? 0) >> (7 - x)) & 1);
}

export function mirrorSpriteX(rows: number[]): number[] {
  return rows.map((row) => {
    let r = 0;
    for (let i = 0; i < 8; i++) {
      if ((row >> i) & 1) r |= 1 << (7 - i);
    }
    return r;
  });
}

export function mirrorSpriteY(rows: number[]): number[] {
  return [...rows].reverse();
}

export function invertSprite(rows: number[]): number[] {
  return rows.map((r) => (~r) & 0xff);
}

export function shiftSprite(rows: number[], dx: number, dy: number): number[] {
  const out = new Array<number>(8).fill(0);
  for (let y = 0; y < 8; y++) {
    const ny = (y + dy + 8) % 8;
    const row = rows[y] ?? 0;
    if (dx === 0) out[ny] = row;
    else if (dx > 0) out[ny] = ((row >> dx) | (row << (8 - dx))) & 0xff;
    else out[ny] = ((row << -dx) | (row >> (8 + dx))) & 0xff;
  }
  return out;
}

export function drawSprite8x8Canvas(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  rows: number[],
  color: string,
  scale = 2,
): void {
  ctx.fillStyle = color;
  for (let sy = 0; sy < 8; sy++) {
    const r = rows[sy] ?? 0;
    if (!r) continue;
    for (let sx = 0; sx < 8; sx++) {
      if ((r >> (7 - sx)) & 1) {
        ctx.fillRect(Math.round(x + sx * scale), Math.round(y + sy * scale), scale, scale);
      }
    }
  }
}
