import type { RetroAudio } from '../audio';

export type ButtonName =
  | 'UP'
  | 'DOWN'
  | 'LEFT'
  | 'RIGHT'
  | 'A'
  | 'B'
  | 'X'
  | 'Y'
  | 'SELECT'
  | 'MENU'
  | 'START'
  | 'L1'
  | 'L2'
  | 'R1'
  | 'R2';

export interface FrameInput {
  held: Set<ButtonName>;
  justPressed: Set<ButtonName>;
}

export interface RetroGame {
  readonly id: 'starline' | 'crypt' | 'neon';
  readonly name: string;
  readonly cnName: string;
  readonly tagline: string;
  reset(): void;
  setCustomSprite(rows: number[], color?: string): void;
  update(input: FrameInput, dtMs: number, audio: RetroAudio): void;
  render(ctx: CanvasRenderingContext2D): void;
  getHudSummary(): string;
}
