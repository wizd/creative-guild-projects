// Full CHIP-8 & Super-CHIP (SCHIP 1.1) Virtual Machine
// Mirrors firmware/components/pb_chip8/chip8.cpp semantics bit-for-bit.
// License: MIT (Copyright 2026 Creative Guild Contributors)

const FONT_4X5 = new Uint8Array([
  0xf0, 0x90, 0x90, 0x90, 0xf0, 0x20, 0x60, 0x20, 0x20, 0x70, 0xf0, 0x10, 0xf0, 0x80, 0xf0,
  0xf0, 0x10, 0xf0, 0x10, 0xf0, 0x90, 0x90, 0xf0, 0x10, 0x10, 0xf0, 0x80, 0xf0, 0x10, 0xf0,
  0xf0, 0x80, 0xf0, 0x90, 0xf0, 0xf0, 0x10, 0x20, 0x40, 0x40, 0xf0, 0x90, 0xf0, 0x90, 0xf0,
  0xf0, 0x90, 0xf0, 0x10, 0xf0, 0xf0, 0x90, 0xf0, 0x90, 0x90, 0xe0, 0x90, 0xe0, 0x90, 0xe0,
  0xf0, 0x80, 0x80, 0x80, 0xf0, 0xe0, 0x90, 0x90, 0x90, 0xe0, 0xf0, 0x80, 0xf0, 0x80, 0xf0,
  0xf0, 0x80, 0xf0, 0x80, 0x80,
]);

const FONT_8X10 = new Uint8Array([
  0x3c, 0x7e, 0xe7, 0xc3, 0xc3, 0xc3, 0xc3, 0xe7, 0x7e, 0x3c,
  0x18, 0x38, 0x58, 0x18, 0x18, 0x18, 0x18, 0x18, 0x18, 0x3c,
  0x3e, 0x7f, 0xc3, 0x06, 0x0c, 0x18, 0x30, 0x60, 0xff, 0xff,
  0x3c, 0x7e, 0xc3, 0x03, 0x0e, 0x0e, 0x03, 0xc3, 0x7e, 0x3c,
  0x06, 0x0e, 0x1e, 0x36, 0x66, 0xc6, 0xff, 0xff, 0x06, 0x06,
  0xff, 0xff, 0xc0, 0xc0, 0xfc, 0xfe, 0x03, 0xc3, 0x7e, 0x3c,
  0x3e, 0x7c, 0xc0, 0xc0, 0xfc, 0xfe, 0xc3, 0xc3, 0x7e, 0x3c,
  0xff, 0xff, 0x03, 0x06, 0x0c, 0x18, 0x30, 0x60, 0x60, 0x60,
  0x3c, 0x7e, 0xc3, 0xc3, 0x7e, 0x7e, 0xc3, 0xc3, 0x7e, 0x3c,
  0x3c, 0x7e, 0xc3, 0xc3, 0x7f, 0x3f, 0x03, 0x03, 0x3e, 0x7c,
]);

export interface Chip8Snapshot {
  pc: number;
  i: number;
  sp: number;
  dt: number;
  st: number;
  highRes: boolean;
  halted: boolean;
  v: number[];
}

export class Chip8VM {
  readonly mem = new Uint8Array(4096);
  readonly v = new Uint8Array(16);
  readonly stack = new Uint16Array(16);
  readonly rpl = new Uint8Array(8);
  readonly vram = new Uint8Array(128 * 64);

  i = 0;
  pc = 0x200;
  sp = 0;
  dt = 0;
  st = 0;
  highRes = false;
  halted = false;

  private keys = 0;
  private prevKeys = 0;
  private waitKeyReg = -1;
  private rng = 0xc0ffee42;

  constructor() {
    this.reset();
  }

  reset(seed = 0xc0ffee42): void {
    this.mem.fill(0);
    this.v.fill(0);
    this.stack.fill(0);
    this.rpl.fill(0);
    this.vram.fill(0);
    this.mem.set(FONT_4X5, 0x000);
    this.mem.set(FONT_8X10, 0x050);
    this.i = 0;
    this.pc = 0x200;
    this.sp = 0;
    this.dt = 0;
    this.st = 0;
    this.keys = 0;
    this.prevKeys = 0;
    this.waitKeyReg = -1;
    this.highRes = false;
    this.halted = false;
    this.rng = seed >>> 0 || 0xc0ffee42;
  }

  loadRom(rom: Uint8Array): boolean {
    if (rom.length === 0 || rom.length > 4096 - 0x200) return false;
    this.reset(this.rng);
    this.mem.set(rom, 0x200);
    return true;
  }

  setKeyMask(mask: number): void {
    this.keys = mask & 0xffff;
  }

  get width(): number {
    return this.highRes ? 128 : 64;
  }

  get height(): number {
    return this.highRes ? 64 : 32;
  }

  getPixel(x: number, y: number): number {
    const w = this.width;
    const h = this.height;
    if (x < 0 || x >= w || y < 0 || y >= h) return 0;
    return this.vram[y * w + x];
  }

  snapshot(): Chip8Snapshot {
    return {
      pc: this.pc,
      i: this.i,
      sp: this.sp,
      dt: this.dt,
      st: this.st,
      highRes: this.highRes,
      halted: this.halted,
      v: Array.from(this.v),
    };
  }

  tickTimers(): void {
    if (this.dt > 0) this.dt--;
    if (this.st > 0) this.st--;
  }

  private nextRand(): number {
    let x = this.rng >>> 0;
    x ^= (x << 13) >>> 0;
    x ^= x >>> 17;
    x ^= (x << 5) >>> 0;
    this.rng = x >>> 0;
    return this.rng & 0xff;
  }

  private scrollDown(n: number): void {
    const w = this.width;
    const h = this.height;
    for (let y = h - 1; y >= 0; y--) {
      for (let x = 0; x < w; x++) {
        this.vram[y * w + x] = y >= n ? this.vram[(y - n) * w + x] : 0;
      }
    }
  }

  private scrollRight(): void {
    const w = this.width;
    const h = this.height;
    for (let y = 0; y < h; y++) {
      for (let x = w - 1; x >= 0; x--) {
        this.vram[y * w + x] = x >= 4 ? this.vram[y * w + (x - 4)] : 0;
      }
    }
  }

  private scrollLeft(): void {
    const w = this.width;
    const h = this.height;
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        this.vram[y * w + x] = x + 4 < w ? this.vram[y * w + (x + 4)] : 0;
      }
    }
  }

  private drawSprite(vx: number, vy: number, n: number): void {
    const w = this.width;
    const h = this.height;
    const sx = vx % w;
    const sy = vy % h;
    this.v[0xf] = 0;

    if (n === 0 && this.highRes) {
      for (let row = 0; row < 16; row++) {
        const py = sy + row;
        if (py >= h) break;
        const addr = (this.i + row * 2) & 0xfff;
        const word = (this.mem[addr] << 8) | this.mem[(addr + 1) & 0xfff];
        for (let col = 0; col < 16; col++) {
          const px = sx + col;
          if (px >= w) break;
          if ((word >> (15 - col)) & 1) {
            const idx = py * w + px;
            if (this.vram[idx]) this.v[0xf] = 1;
            this.vram[idx] ^= 1;
          }
        }
      }
      return;
    }

    const rows = n === 0 ? 16 : n;
    for (let row = 0; row < rows; row++) {
      const py = sy + row;
      if (py >= h) break;
      const bits = this.mem[(this.i + row) & 0xfff];
      for (let col = 0; col < 8; col++) {
        const px = sx + col;
        if (px >= w) break;
        if ((bits >> (7 - col)) & 1) {
          const idx = py * w + px;
          if (this.vram[idx]) this.v[0xf] = 1;
          this.vram[idx] ^= 1;
        }
      }
    }
  }

  step(): boolean {
    if (this.halted) return false;
    if (this.waitKeyReg >= 0) {
      const newly = this.keys & ~this.prevKeys;
      this.prevKeys = this.keys;
      if (newly) {
        for (let k = 0; k < 16; k++) {
          if (newly & (1 << k)) {
            this.v[this.waitKeyReg] = k;
            this.waitKeyReg = -1;
            break;
          }
        }
      }
      return true;
    }
    this.prevKeys = this.keys;

    if (this.pc + 1 >= 4096) {
      this.halted = true;
      return false;
    }

    const op = (this.mem[this.pc] << 8) | this.mem[this.pc + 1];
    this.pc = (this.pc + 2) & 0xfff;

    const nnn = op & 0x0fff;
    const nn = op & 0x00ff;
    const n = op & 0x000f;
    const x = (op >> 8) & 0x0f;
    const y = (op >> 4) & 0x0f;

    switch (op & 0xf000) {
      case 0x0000:
        if ((op & 0xfff0) === 0x00c0) this.scrollDown(n);
        else if (op === 0x00e0) this.vram.fill(0);
        else if (op === 0x00ee) {
          if (this.sp === 0) {
            this.halted = true;
            return false;
          }
          this.pc = this.stack[--this.sp];
        } else if (op === 0x00fb) this.scrollRight();
        else if (op === 0x00fc) this.scrollLeft();
        else if (op === 0x00fd) {
          this.halted = true;
          return false;
        } else if (op === 0x00fe) {
          this.highRes = false;
          this.vram.fill(0);
        } else if (op === 0x00ff) {
          this.highRes = true;
          this.vram.fill(0);
        }
        break;
      case 0x1000:
        this.pc = nnn;
        break;
      case 0x2000:
        if (this.sp >= 16) {
          this.halted = true;
          return false;
        }
        this.stack[this.sp++] = this.pc;
        this.pc = nnn;
        break;
      case 0x3000:
        if (this.v[x] === nn) this.pc = (this.pc + 2) & 0xfff;
        break;
      case 0x4000:
        if (this.v[x] !== nn) this.pc = (this.pc + 2) & 0xfff;
        break;
      case 0x5000:
        if (n === 0 && this.v[x] === this.v[y]) this.pc = (this.pc + 2) & 0xfff;
        break;
      case 0x6000:
        this.v[x] = nn;
        break;
      case 0x7000:
        this.v[x] = (this.v[x] + nn) & 0xff;
        break;
      case 0x8000:
        switch (n) {
          case 0x0: this.v[x] = this.v[y]; break;
          case 0x1: this.v[x] |= this.v[y]; break;
          case 0x2: this.v[x] &= this.v[y]; break;
          case 0x3: this.v[x] ^= this.v[y]; break;
          case 0x4: {
            const sum = this.v[x] + this.v[y];
            this.v[x] = sum & 0xff;
            this.v[0xf] = sum > 0xff ? 1 : 0;
            break;
          }
          case 0x5: {
            const nb = this.v[x] >= this.v[y] ? 1 : 0;
            this.v[x] = (this.v[x] - this.v[y]) & 0xff;
            this.v[0xf] = nb;
            break;
          }
          case 0x6: {
            const lsb = this.v[x] & 1;
            this.v[x] >>= 1;
            this.v[0xf] = lsb;
            break;
          }
          case 0x7: {
            const nb = this.v[y] >= this.v[x] ? 1 : 0;
            this.v[x] = (this.v[y] - this.v[x]) & 0xff;
            this.v[0xf] = nb;
            break;
          }
          case 0xe: {
            const msb = (this.v[x] >> 7) & 1;
            this.v[x] = (this.v[x] << 1) & 0xff;
            this.v[0xf] = msb;
            break;
          }
        }
        break;
      case 0x9000:
        if (n === 0 && this.v[x] !== this.v[y]) this.pc = (this.pc + 2) & 0xfff;
        break;
      case 0xa000:
        this.i = nnn;
        break;
      case 0xb000:
        this.pc = (nnn + this.v[0]) & 0xfff;
        break;
      case 0xc000:
        this.v[x] = this.nextRand() & nn;
        break;
      case 0xd000:
        this.drawSprite(this.v[x], this.v[y], n);
        break;
      case 0xe000:
        if (nn === 0x9e) {
          if (this.keys & (1 << (this.v[x] & 0xf))) this.pc = (this.pc + 2) & 0xfff;
        } else if (nn === 0xa1) {
          if (!(this.keys & (1 << (this.v[x] & 0xf)))) this.pc = (this.pc + 2) & 0xfff;
        }
        break;
      case 0xf000:
        switch (nn) {
          case 0x07: this.v[x] = this.dt; break;
          case 0x0a: this.waitKeyReg = x; break;
          case 0x15: this.dt = this.v[x]; break;
          case 0x18: this.st = this.v[x]; break;
          case 0x1e: this.i = (this.i + this.v[x]) & 0xfff; break;
          case 0x29: this.i = (this.v[x] & 0xf) * 5; break;
          case 0x30: this.i = 0x50 + (this.v[x] % 10) * 10; break;
          case 0x33:
            this.mem[this.i & 0xfff] = Math.floor(this.v[x] / 100);
            this.mem[(this.i + 1) & 0xfff] = Math.floor((this.v[x] / 10) % 10);
            this.mem[(this.i + 2) & 0xfff] = this.v[x] % 10;
            break;
          case 0x55:
            for (let k = 0; k <= x; k++) this.mem[(this.i + k) & 0xfff] = this.v[k];
            break;
          case 0x65:
            for (let k = 0; k <= x; k++) this.v[k] = this.mem[(this.i + k) & 0xfff];
            break;
          case 0x75:
            for (let k = 0; k <= Math.min(x, 7); k++) this.rpl[k] = this.v[k];
            break;
          case 0x85:
            for (let k = 0; k <= Math.min(x, 7); k++) this.v[k] = this.rpl[k];
            break;
        }
        break;
    }
    return true;
  }
}
