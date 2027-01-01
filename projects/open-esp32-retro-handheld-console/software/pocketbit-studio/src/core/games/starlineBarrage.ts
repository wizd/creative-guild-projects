// Game 1: Starline Barrage (星际弹幕) — 100% Original MIT Space Bullet-Hell Shooter
// License: MIT (Copyright 2026 Creative Guild Contributors)

import type { RetroAudio } from '../audio';
import { drawSprite8x8Canvas, SPRITE_PRESETS } from '../sprites';
import type { FrameInput, RetroGame } from './types';

interface Bullet {
  x: number;
  y: number;
  vx: number;
  vy: number;
  active: boolean;
}

interface Enemy {
  x: number;
  y: number;
  vx: number;
  hp: number;
  maxHp: number;
  boss: boolean;
  fireTimer: number;
  active: boolean;
}

const ENEMY_SPRITE = [0x42, 0x24, 0x7e, 0xdb, 0xff, 0x7e, 0x24, 0x42];
const BOSS_SPRITE = [0x99, 0xbd, 0xff, 0xe7, 0xff, 0xdb, 0x66, 0x24];

export class StarlineBarrageGame implements RetroGame {
  readonly id = 'starline' as const;
  readonly name = 'Starline Barrage';
  readonly cnName = '星际弹幕';
  readonly tagline = 'D-Pad Move · A Fire · B Dash Shield';

  px = 152;
  py = 198;
  lives = 3;
  score = 0;
  wave = 1;
  combo = 0;
  private fireCd = 0;
  private dashCd = 0;
  private invuln = 30;
  private tick = 0;
  private playerSprite: number[] = [...SPRITE_PRESETS[0].rows];
  private playerColor = '#38bdf8';
  private pBullets: Bullet[] = [];
  private eBullets: Bullet[] = [];
  private enemies: Enemy[] = [];

  constructor() {
    this.reset();
  }

  setCustomSprite(rows: number[], color?: string): void {
    this.playerSprite = [...rows];
    if (color) this.playerColor = color;
  }

  reset(): void {
    this.px = 152;
    this.py = 198;
    this.lives = 3;
    this.score = 0;
    this.wave = 1;
    this.combo = 0;
    this.fireCd = 0;
    this.dashCd = 0;
    this.invuln = 35;
    this.tick = 0;
    this.pBullets = [];
    this.eBullets = [];
    this.spawnWave();
  }

  private spawnWave(): void {
    this.enemies = [];
    const count = Math.min(10, 4 + this.wave);
    for (let i = 0; i < count; i++) {
      const boss = this.wave % 3 === 0 && i === 0;
      const maxHp = boss ? 10 + this.wave * 2 : 2 + Math.floor(this.wave / 2);
      this.enemies.push({
        x: 34 + (i % 5) * 58,
        y: 34 + Math.floor(i / 5) * 32,
        vx: (i % 2 === 0 ? 1.15 : -1.15) * (1 + this.wave * 0.08),
        hp: maxHp,
        maxHp,
        boss,
        fireTimer: 22 + ((i * 13) % 45),
        active: true,
      });
    }
  }

  update(input: FrameInput, _dtMs: number, audio: RetroAudio): void {
    if (this.lives <= 0) {
      if (input.justPressed.has('START') || input.justPressed.has('A')) this.reset();
      return;
    }
    this.tick++;
    if (this.fireCd > 0) this.fireCd--;
    if (this.dashCd > 0) this.dashCd--;
    if (this.invuln > 0) this.invuln--;

    let speed = 3.2;
    if (input.justPressed.has('B') && this.dashCd === 0) {
      speed = 14;
      this.dashCd = 45;
      this.invuln = 16;
      audio.playTone(740, 65, 'triangle');
    }
    if (input.held.has('LEFT')) this.px -= speed;
    if (input.held.has('RIGHT')) this.px += speed;
    if (input.held.has('UP')) this.py -= speed;
    if (input.held.has('DOWN')) this.py += speed;
    this.px = Math.max(10, Math.min(294, this.px));
    this.py = Math.max(44, Math.min(216, this.py));

    if ((input.held.has('A') || input.held.has('X')) && this.fireCd === 0) {
      this.pBullets.push({ x: this.px + 7, y: this.py - 4, vx: 0, vy: -7.5, active: true });
      if (this.wave >= 2) {
        this.pBullets.push({ x: this.px + 1, y: this.py, vx: -0.9, vy: -7.2, active: true });
        this.pBullets.push({ x: this.px + 13, y: this.py, vx: 0.9, vy: -7.2, active: true });
      }
      this.fireCd = 7;
      audio.playTone(880, 35, 'square');
    }

    for (const b of this.pBullets) {
      b.x += b.vx;
      b.y += b.vy;
      if (b.y < -10) b.active = false;
    }

    let alive = 0;
    for (const e of this.enemies) {
      if (!e.active) continue;
      alive++;
      e.x += e.vx;
      if (e.x < 14 || e.x > 290) e.vx = -e.vx;
      e.fireTimer--;
      if (e.fireTimer <= 0) {
        e.fireTimer = e.boss ? 34 : 58;
        const shots = e.boss ? 3 : 1;
        for (let s = 0; s < shots; s++) {
          const dx = this.px + 8 - (e.x + 8);
          const dy = this.py + 8 - (e.y + 12);
          const mag = Math.max(1, Math.hypot(dx, dy));
          const spread = (s - Math.floor(shots / 2)) * 0.5;
          this.eBullets.push({
            x: e.x + 8,
            y: e.y + 14,
            vx: (dx / mag) * 2.1 + spread,
            vy: Math.max(1.3, (dy / mag) * 2.1),
            active: true,
          });
        }
      }

      for (const b of this.pBullets) {
        if (!b.active) continue;
        if (Math.abs(b.x - (e.x + 8)) < 11 && Math.abs(b.y - (e.y + 8)) < 11) {
          b.active = false;
          e.hp--;
          if (e.hp <= 0) {
            e.active = false;
            this.combo++;
            this.score += (e.boss ? 500 : 100) + this.combo * 15;
            audio.playTone(220, 75, 'sawtooth');
            break;
          }
        }
      }
    }

    for (const eb of this.eBullets) {
      eb.x += eb.vx;
      eb.y += eb.vy;
      if (eb.x < -8 || eb.x > 328 || eb.y < -8 || eb.y > 248) {
        eb.active = false;
        continue;
      }
      const d = Math.hypot(eb.x - (this.px + 8), eb.y - (this.py + 8));
      if (d < 7 && this.invuln === 0) {
        eb.active = false;
        this.lives--;
        this.combo = 0;
        this.invuln = 60;
        audio.playTone(120, 140, 'sawtooth');
      } else if (d < 16 && d >= 7) {
        this.score += 5; // graze bonus
      }
    }

    this.pBullets = this.pBullets.filter((b) => b.active);
    this.eBullets = this.eBullets.filter((b) => b.active);

    if (alive === 0) {
      this.wave++;
      this.spawnWave();
      audio.playTone(660, 100, 'triangle');
    }
  }

  render(ctx: CanvasRenderingContext2D): void {
    // Deep indigo space backdrop
    ctx.fillStyle = '#0f142a';
    ctx.fillRect(0, 0, 320, 240);

    // Subtle parallax stars
    for (let i = 0; i < 34; i++) {
      const sx = (i * 53 + 17) % 320;
      const sy = (i * 29 + this.tick * (1 + (i & 1))) % 240;
      ctx.fillStyle = i % 3 === 0 ? '#a29be0' : '#475569';
      ctx.fillRect(sx, sy, i % 5 === 0 ? 2 : 1, i % 5 === 0 ? 2 : 1);
    }

    // Enemies
    for (const e of this.enemies) {
      if (!e.active) continue;
      drawSprite8x8Canvas(ctx, e.x, e.y, e.boss ? BOSS_SPRITE : ENEMY_SPRITE, e.boss ? '#facc15' : '#e879f9', 2);
      if (e.boss) {
        ctx.fillStyle = '#334155';
        ctx.fillRect(e.x, e.y - 5, 16, 3);
        ctx.fillStyle = '#f26138';
        ctx.fillRect(e.x, e.y - 5, Math.round((e.hp / e.maxHp) * 16), 3);
      }
    }

    // Player plasma bolts & enemy orbs
    ctx.fillStyle = '#5ce8ba';
    for (const b of this.pBullets) ctx.fillRect(Math.round(b.x), Math.round(b.y), 3, 7);

    for (const eb of this.eBullets) {
      ctx.fillStyle = '#f26138';
      ctx.fillRect(Math.round(eb.x - 2), Math.round(eb.y - 2), 5, 5);
      ctx.fillStyle = '#fef08a';
      ctx.fillRect(Math.round(eb.x - 1), Math.round(eb.y - 1), 3, 3);
    }

    // Player ship (blink while invulnerable)
    if (this.invuln === 0 || Math.floor(this.invuln / 4) % 2 === 0) {
      drawSprite8x8Canvas(ctx, this.px, this.py, this.playerSprite, this.playerColor, 2);
    }

    // HUD
    ctx.fillStyle = 'rgba(15,20,42,0.8)';
    ctx.fillRect(0, 0, 320, 20);
    ctx.fillStyle = '#eeeade';
    ctx.font = 'bold 10px monospace';
    ctx.fillText(`STARLINE  SCR:${this.score}  W:${this.wave}  CMB:${this.combo}`, 8, 13);
    ctx.fillStyle = '#f26138';
    ctx.fillText('♥'.repeat(Math.max(0, this.lives)), 272, 13);

    if (this.lives <= 0) {
      ctx.fillStyle = 'rgba(15,20,42,0.85)';
      ctx.fillRect(60, 88, 200, 66);
      ctx.strokeStyle = '#f26138';
      ctx.strokeRect(60, 88, 200, 66);
      ctx.fillStyle = '#f26138';
      ctx.font = 'bold 16px monospace';
      ctx.fillText('GAME OVER', 112, 116);
      ctx.fillStyle = '#eeeade';
      ctx.font = '10px monospace';
      ctx.fillText('PRESS START OR A TO RETRY', 82, 138);
    }
  }

  getHudSummary(): string {
    return `Score ${this.score} · Wave ${this.wave} · Lives ${this.lives}`;
  }
}
