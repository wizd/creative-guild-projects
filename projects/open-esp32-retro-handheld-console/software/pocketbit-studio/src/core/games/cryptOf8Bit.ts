// Game 2: Crypt of 8-Bit (像素地牢迷宫) — 100% Original MIT Roguelite Dungeon Maze
// License: MIT (Copyright 2026 Creative Guild Contributors)

import type { RetroAudio } from '../audio';
import { drawSprite8x8Canvas, SPRITE_PRESETS } from '../sprites';
import type { FrameInput, RetroGame } from './types';

const MAP_W = 16;
const MAP_H = 12;

const TILE_FLOOR = 0;
const TILE_WALL = 1;
const TILE_KEY = 2;
const TILE_DOOR = 3;
const TILE_STAIRS = 4;
const TILE_CHEST = 5;

const SLIME_SPRITE = [0x00, 0x3c, 0x7e, 0xdb, 0xff, 0xff, 0x7e, 0x00];
const SKELETON_SPRITE = [0x3c, 0x7e, 0x5a, 0x7e, 0x3c, 0x18, 0x7e, 0x24];
const KEY_SPRITE = [0x00, 0x38, 0x44, 0x38, 0x10, 0x10, 0x18, 0x10];

interface Mob {
  x: number;
  y: number;
  hp: number;
  kind: 0 | 1;
  alive: boolean;
}

export class CryptOf8BitGame implements RetroGame {
  readonly id = 'crypt' as const;
  readonly name = 'Crypt of 8-Bit';
  readonly cnName = '像素地牢迷宫';
  readonly tagline = 'D-Pad Explore · A Sword Slash · Find Key -> Stairs';

  floor = 1;
  hp = 6;
  gold = 0;
  hasKey = false;
  px = 1;
  py = 1;

  private dirX = 1;
  private dirY = 0;
  private map: number[][] = [];
  private seen: boolean[][] = [];
  private mobs: Mob[] = [];
  private slashTimer = 0;
  private moveCd = 0;
  private turns = 0;
  private rng = 0x8b17;
  private heroSprite: number[] = [...SPRITE_PRESETS[1].rows];
  private heroColor = '#f26138';

  constructor() {
    this.reset();
  }

  setCustomSprite(rows: number[], color?: string): void {
    this.heroSprite = [...rows];
    if (color) this.heroColor = color;
  }

  private rngNext(): number {
    let x = this.rng >>> 0;
    x ^= (x << 13) >>> 0;
    x ^= x >>> 17;
    x ^= (x << 5) >>> 0;
    this.rng = x >>> 0;
    return this.rng;
  }

  reset(): void {
    this.rng = 0x8b17;
    this.floor = 1;
    this.hp = 6;
    this.gold = 0;
    this.hasKey = false;
    this.turns = 0;
    this.slashTimer = 0;
    this.moveCd = 0;
    this.generateFloor(1);
  }

  private generateFloor(n: number): void {
    this.floor = n;
    this.hasKey = false;
    this.map = Array.from({ length: MAP_H }, (_, y) =>
      Array.from({ length: MAP_W }, (_, x) =>
        x === 0 || y === 0 || x === MAP_W - 1 || y === MAP_H - 1 ? TILE_WALL : TILE_FLOOR,
      ),
    );
    this.seen = Array.from({ length: MAP_H }, () => Array.from({ length: MAP_W }, () => false));

    for (let y = 2; y < MAP_H - 2; y += 2) {
      for (let x = 2; x < MAP_W - 2; x += 2) {
        if ((this.rngNext() & 3) !== 0) this.map[y][x] = TILE_WALL;
      }
    }

    this.px = 1;
    this.py = 1;
    this.map[1][1] = TILE_FLOOR;
    this.map[MAP_H - 2][2] = TILE_KEY;
    this.map[2][MAP_W - 3] = TILE_DOOR;
    this.map[2][MAP_W - 2] = TILE_STAIRS;
    this.map[1][MAP_W - 2] = TILE_WALL;
    this.map[3][MAP_W - 2] = TILE_WALL;
    this.map[MAP_H - 3][MAP_W - 3] = TILE_CHEST;

    this.mobs = [];
    const count = Math.min(5, 2 + n);
    for (let i = 0; i < count; i++) {
      const mx = 4 + ((i * 2) % (MAP_W - 6));
      const my = 3 + ((i * 3) % (MAP_H - 5));
      this.map[my][mx] = TILE_FLOOR;
      this.mobs.push({
        x: mx,
        y: my,
        hp: 2 + Math.floor(n / 2),
        kind: (i & 1) as 0 | 1,
        alive: true,
      });
    }
    this.updateTorch();
  }

  private updateTorch(): void {
    for (let y = 0; y < MAP_H; y++) {
      for (let x = 0; x < MAP_W; x++) {
        if (Math.abs(x - this.px) + Math.abs(y - this.py) <= 4) this.seen[y][x] = true;
      }
    }
  }

  private stepMobs(audio: RetroAudio): void {
    for (const m of this.mobs) {
      if (!m.alive) continue;
      if (Math.abs(this.px - m.x) + Math.abs(this.py - m.y) === 1) {
        this.hp--;
        audio.playTone(140, 80, 'sawtooth');
        continue;
      }
      const ddx = this.px > m.x ? 1 : this.px < m.x ? -1 : 0;
      const ddy = this.py > m.y ? 1 : this.py < m.y ? -1 : 0;
      const nx = m.x + (this.turns % 2 === 1 ? ddx : 0);
      const ny = m.y + (this.turns % 2 === 0 ? ddy : 0);
      if (this.map[ny]?.[nx] === TILE_FLOOR && !(nx === this.px && ny === this.py)) {
        m.x = nx;
        m.y = ny;
      }
    }
  }

  update(input: FrameInput, _dtMs: number, audio: RetroAudio): void {
    if (this.hp <= 0) {
      if (input.justPressed.has('START') || input.justPressed.has('A')) this.reset();
      return;
    }
    if (this.slashTimer > 0) this.slashTimer--;
    if (this.moveCd > 0) this.moveCd--;

    if (input.justPressed.has('A')) {
      this.slashTimer = 10;
      const tx = this.px + this.dirX;
      const ty = this.py + this.dirY;
      audio.playTone(520, 45, 'square');
      for (const m of this.mobs) {
        if (m.alive && m.x === tx && m.y === ty) {
          m.hp--;
          if (m.hp <= 0) {
            m.alive = false;
            this.gold += 25;
            audio.playTone(680, 70, 'triangle');
          }
        }
      }
    }

    let dx = 0;
    let dy = 0;
    if (this.moveCd === 0) {
      if (input.held.has('UP') || input.justPressed.has('UP')) dy = -1;
      else if (input.held.has('DOWN') || input.justPressed.has('DOWN')) dy = 1;
      else if (input.held.has('LEFT') || input.justPressed.has('LEFT')) dx = -1;
      else if (input.held.has('RIGHT') || input.justPressed.has('RIGHT')) dx = 1;
    }

    if (dx !== 0 || dy !== 0) {
      this.dirX = dx;
      this.dirY = dy;
      const nx = this.px + dx;
      const ny = this.py + dy;
      const tile = this.map[ny]?.[nx] ?? TILE_WALL;
      let blocked = tile === TILE_WALL;
      if (tile === TILE_DOOR) {
        if (this.hasKey) {
          this.map[ny][nx] = TILE_FLOOR;
          audio.playTone(880, 90, 'triangle');
        } else {
          blocked = true;
        }
      }
      if (this.mobs.some((m) => m.alive && m.x === nx && m.y === ny)) blocked = true;
      if (!blocked) {
        this.px = nx;
        this.py = ny;
        this.moveCd = 7;
        this.turns++;
        if (tile === TILE_KEY) {
          this.hasKey = true;
          this.map[ny][nx] = TILE_FLOOR;
          audio.playTone(1046, 100, 'triangle');
        } else if (tile === TILE_CHEST) {
          this.gold += 50;
          this.map[ny][nx] = TILE_FLOOR;
          audio.playTone(988, 90, 'square');
        } else if (tile === TILE_STAIRS) {
          this.gold += 100;
          this.generateFloor(this.floor + 1);
          audio.playTone(1318, 120, 'triangle');
          return;
        }
        this.updateTorch();
        this.stepMobs(audio);
      }
    }
  }

  render(ctx: CanvasRenderingContext2D): void {
    ctx.fillStyle = '#0f142a';
    ctx.fillRect(0, 0, 320, 240);

    const T = 16;
    const OX = (320 - MAP_W * T) / 2;
    const OY = 30;

    for (let y = 0; y < MAP_H; y++) {
      for (let x = 0; x < MAP_W; x++) {
        if (!this.seen[y][x]) continue;
        const dist = Math.abs(x - this.px) + Math.abs(y - this.py);
        const lit = dist <= 4;
        const tile = this.map[y][x];
        if (tile === TILE_WALL) ctx.fillStyle = lit ? '#3730a3' : '#1e1b4b';
        else if (tile === TILE_DOOR) ctx.fillStyle = '#f26138';
        else if (tile === TILE_STAIRS) ctx.fillStyle = '#5ce8ba';
        else if (tile === TILE_CHEST) ctx.fillStyle = '#38bdf8';
        else ctx.fillStyle = lit ? '#252c48' : '#171c32';
        ctx.fillRect(OX + x * T, OY + y * T, T - 1, T - 1);

        if (tile === TILE_KEY) {
          drawSprite8x8Canvas(ctx, OX + x * T, OY + y * T, KEY_SPRITE, '#facc15', 2);
        }
      }
    }

    for (const m of this.mobs) {
      if (m.alive && this.seen[m.y][m.x]) {
        drawSprite8x8Canvas(
          ctx,
          OX + m.x * T,
          OY + m.y * T,
          m.kind === 0 ? SLIME_SPRITE : SKELETON_SPRITE,
          m.kind === 0 ? '#4ade80' : '#eeeade',
          2,
        );
      }
    }

    drawSprite8x8Canvas(ctx, OX + this.px * T, OY + this.py * T, this.heroSprite, this.heroColor, 2);
    if (this.slashTimer > 0) {
      ctx.fillStyle = '#facc15';
      ctx.fillRect(OX + (this.px + this.dirX) * T + 3, OY + (this.py + this.dirY) * T + 3, 10, 10);
    }

    ctx.fillStyle = 'rgba(15,20,42,0.85)';
    ctx.fillRect(0, 0, 320, 22);
    ctx.fillStyle = '#eeeade';
    ctx.font = 'bold 10px monospace';
    ctx.fillText(`CRYPT F:${this.floor}  HP:${this.hp}  GOLD:${this.gold}`, 8, 14);
    ctx.fillStyle = this.hasKey ? '#facc15' : '#64748b';
    ctx.fillText(this.hasKey ? 'KEY:OK' : 'KEY:--', 260, 14);

    if (this.hp <= 0) {
      ctx.fillStyle = 'rgba(15,20,42,0.88)';
      ctx.fillRect(60, 88, 200, 66);
      ctx.strokeStyle = '#f26138';
      ctx.strokeRect(60, 88, 200, 66);
      ctx.fillStyle = '#f26138';
      ctx.font = 'bold 16px monospace';
      ctx.fillText('FALLEN IN CRYPT', 86, 116);
      ctx.fillStyle = '#eeeade';
      ctx.font = '10px monospace';
      ctx.fillText('PRESS START OR A TO RETRY', 82, 138);
    }
  }

  getHudSummary(): string {
    return `Floor ${this.floor} · HP ${this.hp} · Gold ${this.gold} · ${this.hasKey ? 'Key Found' : 'Find Key'}`;
  }
}
