import { describe, expect, it } from 'vitest';
import { RetroAudio } from '../src/core/audio';
import {
  buildInteractiveChip8SpriteRom,
  crc32Ieee,
  deserializeCartridge,
  exportCHeader,
  serializeCartridge,
} from '../src/core/cartridge';
import { Chip8VM } from '../src/core/chip8';
import { CryptOf8BitGame } from '../src/core/games/cryptOf8Bit';
import { NeonPulseGame } from '../src/core/games/neonPulse';
import { StarlineBarrageGame } from '../src/core/games/starlineBarrage';
import {
  getSpritePixel,
  invertSprite,
  mirrorSpriteX,
  shiftSprite,
  togglePixel,
} from '../src/core/sprites';

describe('CHIP-8 / Super-CHIP VM (TypeScript)', () => {
  it('executes ALU, Super-CHIP hi-res, scroll, sprite XOR, and RPL flags', () => {
    const vm = new Chip8VM();
    const ops = [
      0x00ff, // SCHIP 128x64
      0x600a, // V0 = 10
      0x6105, // V1 = 5
      0x8014, // V0 = 15, VF = 0
      0x6205, // V2 = 5
      0xf230, // I = big font '5'
      0xd01a, // Draw 8x10 at (15,5)
      0x00c2, // Scroll down 2
      0x63ab, // V3 = 0xAB
      0xf375, // Save RPL
      0x6300, // Clear V3
      0xf385, // Restore RPL -> V3 = 0xAB
    ];
    const rom = new Uint8Array(ops.length * 2);
    ops.forEach((op, idx) => {
      rom[idx * 2] = (op >> 8) & 0xff;
      rom[idx * 2 + 1] = op & 0xff;
    });
    expect(vm.loadRom(rom)).toBe(true);
    for (let i = 0; i < ops.length; i++) expect(vm.step()).toBe(true);
    expect(vm.highRes).toBe(true);
    expect(vm.width).toBe(128);
    expect(vm.v[0]).toBe(15);
    expect(vm.v[3]).toBe(0xab);
    expect(vm.getPixel(15, 7)).toBe(1); // shifted down by 2
  });

  it('compiles and runs an interactive 8x8 custom sprite CHIP-8 ROM', () => {
    const sprite = [0xff, 0x81, 0x81, 0x81, 0x81, 0x81, 0x81, 0xff];
    const rom = buildInteractiveChip8SpriteRom(sprite);
    expect(rom.length).toBe(72);

    const vm = new Chip8VM();
    expect(vm.loadRom(rom)).toBe(true);
    for (let i = 0; i < 12; i++) vm.step();
    // Sprite drawn at initial (28, 12)
    expect(vm.getPixel(28, 12)).toBe(1);
    expect(vm.getPixel(35, 19)).toBe(1);
    expect(vm.getPixel(29, 13)).toBe(0);
  });
});

describe('.pbcart Binary Cartridge & C Header Exporter', () => {
  it('roundtrips .pbcart with exact CRC32 and rejects corruption', () => {
    const sprite = [0x18, 0x3c, 0x7e, 0xff, 0xdb, 0x7e, 0x3c, 0x18];
    const rom = buildInteractiveChip8SpriteRom(sprite);
    const raw = serializeCartridge({
      mode: 0,
      flags: 0,
      title: 'STAR HERO',
      author: 'GUILD84',
      sprites: [{ rows: sprite, paletteIdx: 2 }],
      bytecode: rom,
    });
    expect(raw[0]).toBe(0x50); // 'P'
    expect(raw[1]).toBe(0x42); // 'B'
    expect(raw[2]).toBe(0x49); // 'I'
    expect(raw[3]).toBe(0x54); // 'T'
    expect(crc32Ieee(raw, raw.length - 4)).toBeGreaterThan(0);

    const parsed = deserializeCartridge(raw);
    expect(parsed).not.toBeNull();
    expect(parsed!.title).toBe('STAR HERO');
    expect(parsed!.author).toBe('GUILD84');
    expect(parsed!.sprites[0].rows).toEqual(sprite);
    expect(parsed!.bytecode.length).toBe(rom.length);

    // Flip 1 bit -> CRC must fail
    const bad = new Uint8Array(raw);
    bad[12] ^= 0x04;
    expect(deserializeCartridge(bad)).toBeNull();

    const header = exportCHeader('STAR HERO', sprite, rom);
    expect(header).toContain('kSprite_STAR_HERO');
    expect(header).toContain('kChip8Rom_STAR_HERO');
  });
});

describe('8x8 Sprite Helpers & 3 Built-In Original MIT Games', () => {
  it('manipulates 8x8 sprites accurately', () => {
    let s = [0, 0, 0, 0, 0, 0, 0, 0];
    s = togglePixel(s, 0, 0, true);
    expect(getSpritePixel(s, 0, 0)).toBe(true);
    expect(s[0]).toBe(0x80);
    expect(mirrorSpriteX(s)[0]).toBe(0x01);
    expect(shiftSprite(s, 1, 1)[1]).toBe(0x40);
    expect(invertSprite(s)[0]).toBe(0x7f);
  });

  it('runs Starline Barrage, Crypt of 8-Bit, and Neon Pulse cleanly', () => {
    const audio = new RetroAudio();
    audio.muted = true;

    const g1 = new StarlineBarrageGame();
    const x0 = g1.px;
    g1.update({ held: new Set(['LEFT', 'A']), justPressed: new Set(['A']) }, 16, audio);
    expect(g1.px).toBeLessThan(x0);

    const g2 = new CryptOf8BitGame();
    g2.update({ held: new Set(['RIGHT']), justPressed: new Set(['RIGHT']) }, 16, audio);
    expect(g2.px).toBe(2);

    const g3 = new NeonPulseGame();
    while (g3.songMs + 16 < 1100) {
      g3.update({ held: new Set(), justPressed: new Set() }, 16, audio);
    }
    g3.update({ held: new Set(['LEFT']), justPressed: new Set(['LEFT']) }, 1100 - g3.songMs, audio);
    expect(g3.lastGrade).toBe('PERFECT!');
    expect(g3.score).toBe(300);
  });
});
