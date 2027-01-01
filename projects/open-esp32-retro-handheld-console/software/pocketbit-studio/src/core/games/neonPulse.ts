// Game 3: Neon Pulse (霓虹脉冲节奏) — 100% Original MIT 4-Lane Synthwave Rhythm Game
// License: MIT (Copyright 2026 Creative Guild Contributors)

import type { RetroAudio } from '../audio';
import { drawSprite8x8Canvas, SPRITE_PRESETS } from '../sprites';
import type { FrameInput, RetroGame } from './types';

export type RhythmGrade = '' | 'PERFECT!' | 'GREAT' | 'GOOD' | 'MISS';

interface Note {
  targetMs: number;
  lane: 0 | 1 | 2 | 3;
  freqHz: number;
  judged: boolean;
}

const LANE_COLORS = ['#38bdf8', '#a29be0', '#5ce8ba', '#f26138'] as const;
const LANE_LABELS = ['◄ / Y', '▼ / B', '▲ / X', '► / A'] as const;
const SCALE = [262, 294, 330, 392, 440, 523, 587, 659];
const PATTERN: (0 | 1 | 2 | 3)[] = [0, 1, 2, 3, 2, 1, 0, 3, 1, 2, 3, 0, 0, 2, 1, 3];

export class NeonPulseGame implements RetroGame {
  readonly id = 'neon' as const;
  readonly name = 'Neon Pulse';
  readonly cnName = '霓虹脉冲节奏';
  readonly tagline = 'Hit 4 Lanes: ◄/Y · ▼/B · ▲/X · ►/A on the Beat';

  songMs = 0;
  score = 0;
  combo = 0;
  maxCombo = 0;
  fever = 0;
  lastGrade: RhythmGrade = '';

  private notes: Note[] = [];
  private gradeFlash = 0;
  private laneFlash = [0, 0, 0, 0];
  private noteSprite: number[] = [...SPRITE_PRESETS[2].rows];
  private customColor: string | null = null;

  constructor() {
    this.reset();
  }

  setCustomSprite(rows: number[], color?: string): void {
    this.noteSprite = [...rows];
    this.customColor = color ?? null;
  }

  reset(): void {
    this.songMs = 0;
    this.score = 0;
    this.combo = 0;
    this.maxCombo = 0;
    this.fever = 0;
    this.lastGrade = '';
    this.gradeFlash = 0;
    this.laneFlash = [0, 0, 0, 0];
    this.notes = [];
    for (let i = 0; i < 64; i++) {
      const lane = PATTERN[i % PATTERN.length];
      this.notes.push({
        targetMs: 1100 + i * 450,
        lane,
        freqHz: SCALE[(i * 3 + lane) % SCALE.length],
        judged: false,
      });
    }
  }

  update(input: FrameInput, dtMs: number, audio: RetroAudio): void {
    this.songMs += dtMs;
    if (this.gradeFlash > 0) this.gradeFlash--;
    for (let i = 0; i < 4; i++) {
      if (this.laneFlash[i] > 0) this.laneFlash[i]--;
    }

    const hits = [
      input.justPressed.has('LEFT') || input.justPressed.has('Y'),
      input.justPressed.has('DOWN') || input.justPressed.has('B'),
      input.justPressed.has('UP') || input.justPressed.has('X'),
      input.justPressed.has('RIGHT') || input.justPressed.has('A'),
    ];

    for (let lane = 0; lane < 4; lane++) {
      if (!hits[lane]) continue;
      this.laneFlash[lane] = 8;
      let best: Note | null = null;
      let bestErr = 9999;
      for (const n of this.notes) {
        if (n.judged || n.lane !== lane) continue;
        const err = Math.abs(this.songMs - n.targetMs);
        if (err <= 145 && err < bestErr) {
          bestErr = err;
          best = n;
        }
      }
      if (best) {
        best.judged = true;
        const mult = this.fever >= 100 ? 2 : 1;
        if (bestErr <= 45) {
          this.lastGrade = 'PERFECT!';
          this.score += 300 * mult;
          this.fever = Math.min(100, this.fever + 15);
        } else if (bestErr <= 85) {
          this.lastGrade = 'GREAT';
          this.score += 150 * mult;
          this.fever = Math.min(100, this.fever + 8);
        } else {
          this.lastGrade = 'GOOD';
          this.score += 75 * mult;
        }
        this.combo++;
        this.maxCombo = Math.max(this.maxCombo, this.combo);
        this.gradeFlash = 24;
        audio.playTone(best.freqHz, 95, 'square');
      }
    }

    for (const n of this.notes) {
      if (!n.judged && this.songMs > n.targetMs + 150) {
        n.judged = true;
        this.combo = 0;
        this.fever = Math.max(0, this.fever - 15);
        this.lastGrade = 'MISS';
        this.gradeFlash = 22;
      }
    }

    // Loop seamlessly after chart finishes
    const lastNote = this.notes[this.notes.length - 1];
    if (lastNote && this.songMs > lastNote.targetMs + 1200) {
      const keepScore = this.score;
      const keepMax = this.maxCombo;
      this.reset();
      this.score = keepScore;
      this.maxCombo = keepMax;
    }
  }

  render(ctx: CanvasRenderingContext2D): void {
    ctx.fillStyle = '#0f142a';
    ctx.fillRect(0, 0, 320, 240);

    const laneW = 60;
    const startX = (320 - laneW * 4) / 2;
    const hitY = 194;

    // Synthwave beat grid lines
    const beatOffset = ((this.songMs % 450) / 450) * 42;
    ctx.strokeStyle = 'rgba(99,102,241,0.22)';
    for (let y = 26 + beatOffset; y < hitY; y += 42) {
      ctx.beginPath();
      ctx.moveTo(startX, y);
      ctx.lineTo(startX + laneW * 4, y);
      ctx.stroke();
    }

    for (let l = 0; l < 4; l++) {
      const lx = startX + l * laneW;
      ctx.fillStyle = this.laneFlash[l] > 0 ? 'rgba(255,255,255,0.12)' : 'rgba(30,27,75,0.55)';
      ctx.fillRect(lx + 2, 24, laneW - 4, hitY - 10);
      ctx.strokeStyle = '#312e81';
      ctx.strokeRect(lx + 2, 24, laneW - 4, hitY - 10);

      // Receptor bar
      ctx.fillStyle = this.laneFlash[l] > 0 ? '#eeeade' : LANE_COLORS[l];
      ctx.fillRect(lx + 5, hitY, laneW - 10, 8);
      ctx.fillStyle = '#94a3b8';
      ctx.font = 'bold 9px monospace';
      ctx.fillText(LANE_LABELS[l], lx + 14, hitY + 22);
    }

    // Falling notes
    for (const n of this.notes) {
      if (n.judged) continue;
      const dt = n.targetMs - this.songMs;
      if (dt < -150 || dt > 1250) continue;
      const ny = hitY - (dt * 165) / 1250;
      const nx = startX + n.lane * laneW + 22;
      drawSprite8x8Canvas(ctx, nx, ny - 8, this.noteSprite, this.customColor ?? LANE_COLORS[n.lane], 2);
    }

    // HUD + Fever gauge
    ctx.fillStyle = 'rgba(15,20,42,0.88)';
    ctx.fillRect(0, 0, 320, 22);
    ctx.fillStyle = '#eeeade';
    ctx.font = 'bold 10px monospace';
    ctx.fillText(`NEON PULSE  SCR:${this.score}  CMB:${this.combo}`, 8, 14);
    ctx.fillStyle = '#334155';
    ctx.fillRect(246, 6, 66, 9);
    ctx.fillStyle = this.fever >= 100 ? '#facc15' : '#5ce8ba';
    ctx.fillRect(246, 6, Math.round((this.fever / 100) * 66), 9);

    if (this.gradeFlash > 0 && this.lastGrade) {
      ctx.font = 'bold 16px monospace';
      ctx.fillStyle = this.lastGrade === 'MISS' ? '#ef4444' : '#facc15';
      ctx.fillText(this.lastGrade, 118, 108);
    }
  }

  getHudSummary(): string {
    return `Score ${this.score} · Combo ${this.combo} (Max ${this.maxCombo}) · Fever ${this.fever}%`;
  }
}
