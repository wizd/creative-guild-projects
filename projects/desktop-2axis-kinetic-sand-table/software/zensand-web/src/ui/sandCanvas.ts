import { RHO_MAX_MM, FIELD_DIAMETER_MM, type ThrPoint } from '../core/thr.ts';

export interface SandRenderOptions {
  ledBrightness: number; // 0..100
  ledEnabled: boolean;
  showArm: boolean;
  showPath: boolean;
}

/**
 * High-fidelity warm side-lit kinetic sand table Canvas renderer.
 * Draws realistic sand-bed grain, warm-white COB ring glow responding to PWM brightness,
 * embossed dual-ridge ball furrows, reflective 10mm steel ball, and optional polar mechanism overlay.
 */
export class SandTableRenderer {
  private canvas: HTMLCanvasElement;
  private ctx: CanvasRenderingContext2D;
  private sandLayer: HTMLCanvasElement;
  private sandCtx: CanvasRenderingContext2D;
  private size = 640;
  private drawnUpTo = 0;
  private points: ThrPoint[] = [];

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    const ctx = canvas.getContext('2d');
    if (!ctx) throw new Error('2D Canvas context unavailable');
    this.ctx = ctx;

    this.sandLayer = document.createElement('canvas');
    this.sandLayer.width = this.size;
    this.sandLayer.height = this.size;
    const sCtx = this.sandLayer.getContext('2d');
    if (!sCtx) throw new Error('Offscreen 2D Canvas context unavailable');
    this.sandCtx = sCtx;

    this.canvas.width = this.size;
    this.canvas.height = this.size;
    this.resetSandBed();
  }

  public setPattern(points: ThrPoint[]): void {
    this.points = points;
    this.drawnUpTo = 0;
    this.resetSandBed();
  }

  public resetSandBed(): void {
    const s = this.size;
    const c = s / 2;
    const sandR = s * 0.425;
    const ctx = this.sandCtx;
    ctx.clearRect(0, 0, s, s);

    // Base warm quartz sand radial gradient
    const grad = ctx.createRadialGradient(c - sandR * 0.12, c - sandR * 0.18, sandR * 0.05, c, c, sandR);
    grad.addColorStop(0, '#dfc39d');
    grad.addColorStop(0.55, '#cca67a');
    grad.addColorStop(0.88, '#b48a5d');
    grad.addColorStop(1, '#8c6640');

    ctx.save();
    ctx.beginPath();
    ctx.arc(c, c, sandR, 0, Math.PI * 2);
    ctx.fillStyle = grad;
    ctx.fill();
    ctx.clip();

    // Fine deterministic quartz grain speckle (seeded LCG for crisp repeatable texture)
    let seed = 42060;
    const rand = () => {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      return seed / 4294967296;
    };
    for (let i = 0; i < 6500; i++) {
      const a = rand() * Math.PI * 2;
      const r = Math.sqrt(rand()) * sandR;
      const gx = c + Math.cos(a) * r;
      const gy = c + Math.sin(a) * r;
      const bright = rand() > 0.5;
      ctx.fillStyle = bright ? 'rgba(255,244,226,0.14)' : 'rgba(72,46,22,0.13)';
      ctx.fillRect(gx, gy, 1.4, 1.4);
    }

    // Subtle concentric brushed finish
    ctx.strokeStyle = 'rgba(255,245,228,0.05)';
    ctx.lineWidth = 1;
    for (let r = 14; r < sandR; r += 16) {
      ctx.beginPath();
      ctx.arc(c, c, r, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();
    this.drawnUpTo = 0;
  }

  private toCanvasXY(pt: ThrPoint): { x: number; y: number } {
    const c = this.size / 2;
    // Map rho_max (88 mm) inside Ø205 mm net sand field (88 / 102.5 = 0.8585)
    const maxDrawR = this.size * 0.425 * (RHO_MAX_MM / (FIELD_DIAMETER_MM / 2));
    const r = pt.rho * maxDrawR;
    return {
      x: c + Math.cos(pt.theta) * r,
      y: c - Math.sin(pt.theta) * r,
    };
  }

  private stampFurrowSegment(a: ThrPoint, b: ThrPoint): void {
    const p1 = this.toCanvasXY(a);
    const p2 = this.toCanvasXY(b);
    const dx = p2.x - p1.x;
    const dy = p2.y - p1.y;
    const dist = Math.hypot(dx, dy);
    if (dist < 0.05) return;

    const ctx = this.sandCtx;
    const nx = -dy / dist;
    const ny = dx / dist;
    // Side-lighting vector from upper-left (-Y/+X rim light)
    const lightDot = nx * -0.55 + ny * -0.83;
    const ridgeOffset = 3.2;

    ctx.save();
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    // 1. Bright illuminated sand ridge on light-facing shoulder
    const litSign = lightDot >= 0 ? 1 : -1;
    ctx.strokeStyle = 'rgba(255, 241, 214, 0.46)';
    ctx.lineWidth = 3.4;
    ctx.beginPath();
    ctx.moveTo(p1.x + nx * ridgeOffset * litSign, p1.y + ny * ridgeOffset * litSign);
    ctx.lineTo(p2.x + nx * ridgeOffset * litSign, p2.y + ny * ridgeOffset * litSign);
    ctx.stroke();

    // 2. Shadowed opposite ridge
    ctx.strokeStyle = 'rgba(84, 52, 24, 0.40)';
    ctx.lineWidth = 3.2;
    ctx.beginPath();
    ctx.moveTo(p1.x - nx * ridgeOffset * litSign, p1.y - ny * ridgeOffset * litSign);
    ctx.lineTo(p2.x - nx * ridgeOffset * litSign, p2.y - ny * ridgeOffset * litSign);
    ctx.stroke();

    // 3. Central concave trough carved by 10mm steel ball
    ctx.strokeStyle = 'rgba(132, 92, 54, 0.56)';
    ctx.lineWidth = 4.6;
    ctx.beginPath();
    ctx.moveTo(p1.x, p1.y);
    ctx.lineTo(p2.x, p2.y);
    ctx.stroke();

    // 4. Inner trough specular center highlight
    ctx.strokeStyle = 'rgba(232, 198, 152, 0.25)';
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(p1.x, p1.y);
    ctx.lineTo(p2.x, p2.y);
    ctx.stroke();

    ctx.restore();
  }

  public renderAtIndex(targetIndex: number, opts: SandRenderOptions): void {
    const s = this.size;
    const c = s / 2;
    const clampedIdx = Math.max(0, Math.min(this.points.length - 1, targetIndex));

    if (clampedIdx < this.drawnUpTo) {
      this.resetSandBed();
    }
    if (this.points.length > 1) {
      for (let i = Math.max(1, this.drawnUpTo + 1); i <= clampedIdx; i++) {
        this.stampFurrowSegment(this.points[i - 1], this.points[i]);
      }
      this.drawnUpTo = clampedIdx;
    }

    const ctx = this.ctx;
    ctx.clearRect(0, 0, s, s);

    // Outer bamboo drum shadow & matte ivory bezel (matches Phase 1 Ø240 mm)
    const outerR = s * 0.485;
    const bezelInnerR = s * 0.428;
    const lightIntensity = opts.ledEnabled ? opts.ledBrightness / 100 : 0;

    // Soft ambient desk drop shadow
    ctx.save();
    ctx.beginPath();
    ctx.arc(c, c + 6, outerR, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(0, 0, 0, 0.45)';
    ctx.fill();
    ctx.restore();

    // Warm bamboo outer rim ring
    const bambooGrad = ctx.createLinearGradient(0, 0, s, s);
    bambooGrad.addColorStop(0, '#c28a4b');
    bambooGrad.addColorStop(0.5, '#9d6830');
    bambooGrad.addColorStop(1, '#6f461d');
    ctx.beginPath();
    ctx.arc(c, c, outerR, 0, Math.PI * 2);
    ctx.fillStyle = bambooGrad;
    ctx.fill();

    // Matte ivory PETG top bezel (P06)
    const ivoryGrad = ctx.createRadialGradient(c - 70, c - 80, 40, c, c, outerR * 0.96);
    ivoryGrad.addColorStop(0, '#f3efe7');
    ivoryGrad.addColorStop(0.75, '#e2dbd0');
    ivoryGrad.addColorStop(1, '#c8bfb0');
    ctx.beginPath();
    ctx.arc(c, c, outerR * 0.965, 0, Math.PI * 2);
    ctx.fillStyle = ivoryGrad;
    ctx.fill();

    // Sand bed offscreen surface
    ctx.drawImage(this.sandLayer, 0, 0);

    // Dim sand when LED is dimmed or off
    if (lightIntensity < 0.98) {
      ctx.save();
      ctx.beginPath();
      ctx.arc(c, c, bezelInnerR, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(14, 18, 20, ${(1 - lightIntensity) * 0.62})`;
      ctx.fill();
      ctx.restore();
    }

    // Warm-white 2700-3000K COB inner side-light ring glow
    if (lightIntensity > 0.01) {
      ctx.save();
      const glow = ctx.createRadialGradient(c, c, bezelInnerR * 0.72, c, c, bezelInnerR);
      glow.addColorStop(0, 'rgba(255, 224, 170, 0)');
      glow.addColorStop(0.72, `rgba(255, 214, 146, ${0.14 * lightIntensity})`);
      glow.addColorStop(0.95, `rgba(255, 232, 186, ${0.46 * lightIntensity})`);
      glow.addColorStop(1, `rgba(255, 245, 220, ${0.72 * lightIntensity})`);
      ctx.beginPath();
      ctx.arc(c, c, bezelInnerR, 0, Math.PI * 2);
      ctx.fillStyle = glow;
      ctx.fill();
      ctx.restore();
    }

    // Optional path vector overlay
    if (opts.showPath && this.points.length > 1) {
      ctx.save();
      ctx.beginPath();
      const p0 = this.toCanvasXY(this.points[0]);
      ctx.moveTo(p0.x, p0.y);
      const step = Math.max(1, Math.floor(this.points.length / 2500));
      for (let i = step; i < this.points.length; i += step) {
        const p = this.toCanvasXY(this.points[i]);
        ctx.lineTo(p.x, p.y);
      }
      ctx.strokeStyle = 'rgba(72, 209, 186, 0.42)';
      ctx.lineWidth = 1.1;
      ctx.stroke();
      ctx.restore();
    }

    // Current ball pose
    const curPt: ThrPoint = this.points[clampedIdx] ?? { theta: 0, rho: 0 };
    const ballPos = this.toCanvasXY(curPt);

    // Optional polar arm X-ray overlay (Phase 1 rotor rail & rack carriage)
    if (opts.showArm) {
      ctx.save();
      const armR = this.size * 0.425 * (RHO_MAX_MM / (FIELD_DIAMETER_MM / 2));
      const ex = c + Math.cos(curPt.theta) * armR;
      const ey = c - Math.sin(curPt.theta) * armR;
      const bx = c - Math.cos(curPt.theta) * (armR * 0.25);
      const by = c + Math.sin(curPt.theta) * (armR * 0.25);

      ctx.strokeStyle = 'rgba(42, 168, 155, 0.72)';
      ctx.lineWidth = 6;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(bx, by);
      ctx.lineTo(ex, ey);
      ctx.stroke();

      // Center 608ZZ pivot ring
      ctx.beginPath();
      ctx.arc(c, c, 9, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(20, 44, 46, 0.85)';
      ctx.strokeStyle = '#53d1be';
      ctx.lineWidth = 2;
      ctx.fill();
      ctx.stroke();

      // N52 Magnet carriage indicator under ball
      ctx.beginPath();
      ctx.arc(ballPos.x, ballPos.y, 13, 0, Math.PI * 2);
      ctx.strokeStyle = 'rgba(242, 140, 56, 0.85)';
      ctx.lineWidth = 2;
      ctx.setLineDash([4, 3]);
      ctx.stroke();
      ctx.restore();
    }

    // Polished GCr15 Ø10mm chrome steel ball
    const ballR = 10.5;
    ctx.save();
    ctx.beginPath();
    ctx.arc(ballPos.x + 2.2, ballPos.y + 2.8, ballR * 1.05, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(34, 20, 8, 0.5)';
    ctx.fill();

    const metal = ctx.createRadialGradient(
      ballPos.x - ballR * 0.35,
      ballPos.y - ballR * 0.35,
      ballR * 0.08,
      ballPos.x,
      ballPos.y,
      ballR,
    );
    metal.addColorStop(0, '#ffffff');
    metal.addColorStop(0.28, '#e6ecee');
    metal.addColorStop(0.65, '#7e888e');
    metal.addColorStop(1, '#262b2e');
    ctx.beginPath();
    ctx.arc(ballPos.x, ballPos.y, ballR, 0, Math.PI * 2);
    ctx.fillStyle = metal;
    ctx.fill();
    ctx.restore();

    // Subtle PMMA dust-cover bevel rim specular highlight
    ctx.save();
    ctx.beginPath();
    ctx.arc(c, c, bezelInnerR, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.28)';
    ctx.lineWidth = 1.6;
    ctx.stroke();
    ctx.restore();
  }
}

/** Render miniature preview canvas for each pattern card in the 12-pattern library. */
export function drawPatternThumbnail(canvas: HTMLCanvasElement, points: ThrPoint[]): void {
  const ctx = canvas.getContext('2d');
  if (!ctx || points.length < 2) return;
  const w = canvas.width;
  const h = canvas.height;
  const c = w / 2;
  const rMax = w * 0.43;

  ctx.clearRect(0, 0, w, h);
  ctx.beginPath();
  ctx.arc(c, c, w * 0.46, 0, Math.PI * 2);
  ctx.fillStyle = '#241d16';
  ctx.fill();
  ctx.strokeStyle = 'rgba(232, 189, 130, 0.26)';
  ctx.lineWidth = 1.2;
  ctx.stroke();

  ctx.beginPath();
  const stride = Math.max(1, Math.floor(points.length / 600));
  for (let i = 0; i < points.length; i += stride) {
    const p = points[i];
    const x = c + Math.cos(p.theta) * p.rho * rMax;
    const y = c - Math.sin(p.theta) * p.rho * rMax;
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.strokeStyle = '#e8bd82';
  ctx.lineWidth = 1.05;
  ctx.stroke();
}
