export interface ThrPoint {
  theta: number; // radians (unwrapped)
  rho: number;   // normalized [0, 1] -> [0, 88 mm]
}

export interface ThrParseError {
  line: number;
  message: string;
}

export interface ThrStats {
  pointCount: number;
  commentLines: number;
  minTheta: number;
  maxTheta: number;
  minRho: number;
  maxRho: number;
  totalLengthMm: number;
  estimatedDurationSec: number;
}

export interface ThrParseResult {
  ok: boolean;
  points: ThrPoint[];
  errors: ThrParseError[];
  stats: ThrStats;
}

// Phase 1 MECHANICAL_INTERFACE.json constants
export const RHO_MAX_MM = 88.0;
export const FIELD_DIAMETER_MM = 205.0;
export const BALL_DIAMETER_MM = 10.0;
export const NOMINAL_SPEED_MM_S = 6.5 * 0.85;

export function clamp01(v: number): number {
  return Math.max(0, Math.min(1, v));
}

export function polarToCartesianMm(pt: ThrPoint): { x: number; y: number } {
  const r = clamp01(pt.rho) * RHO_MAX_MM;
  return { x: r * Math.cos(pt.theta), y: r * Math.sin(pt.theta) };
}

export function computeThrStats(points: ThrPoint[], commentLines = 0): ThrStats {
  if (points.length === 0) {
    return {
      pointCount: 0,
      commentLines,
      minTheta: 0,
      maxTheta: 0,
      minRho: 0,
      maxRho: 0,
      totalLengthMm: 0,
      estimatedDurationSec: 0,
    };
  }

  let minTheta = points[0].theta;
  let maxTheta = points[0].theta;
  let minRho = points[0].rho;
  let maxRho = points[0].rho;
  let totalLengthMm = 0;

  let prev = polarToCartesianMm(points[0]);
  for (let i = 0; i < points.length; i++) {
    const p = points[i];
    if (p.theta < minTheta) minTheta = p.theta;
    if (p.theta > maxTheta) maxTheta = p.theta;
    if (p.rho < minRho) minRho = p.rho;
    if (p.rho > maxRho) maxRho = p.rho;
    if (i > 0) {
      const cur = polarToCartesianMm(p);
      totalLengthMm += Math.hypot(cur.x - prev.x, cur.y - prev.y);
      prev = cur;
    }
  }

  return {
    pointCount: points.length,
    commentLines,
    minTheta,
    maxTheta,
    minRho,
    maxRho,
    totalLengthMm,
    estimatedDurationSec: totalLengthMm / NOMINAL_SPEED_MM_S,
  };
}

export function parseThr(text: string, rejectOutOfRange = false): ThrParseResult {
  const lines = text.split(/\r?\n/);
  const points: ThrPoint[] = [];
  const errors: ThrParseError[] = [];
  let commentLines = 0;

  for (let i = 0; i < lines.length; i++) {
    const raw = lines[i].trim();
    if (!raw) continue;
    if (raw.startsWith('#')) {
      commentLines++;
      continue;
    }
    const clean = raw.split('#')[0].trim();
    if (!clean) continue;

    const cols = clean.split(/\s+/);
    if (cols.length !== 2) {
      errors.push({ line: i + 1, message: `Expected 2 columns (<theta> <rho>), got ${cols.length}` });
      continue;
    }
    const theta = Number(cols[0]);
    const rhoRaw = Number(cols[1]);
    if (!Number.isFinite(theta) || !Number.isFinite(rhoRaw)) {
      errors.push({ line: i + 1, message: `Invalid numeric value: "${clean}"` });
      continue;
    }
    if ((rhoRaw < 0 || rhoRaw > 1) && rejectOutOfRange) {
      errors.push({ line: i + 1, message: `Rho ${rhoRaw} outside normalized [0, 1]` });
      continue;
    }
    points.push({ theta, rho: clamp01(rhoRaw) });
  }

  return {
    ok: errors.length === 0 && points.length > 0,
    points,
    errors,
    stats: computeThrStats(points, commentLines),
  };
}

export function serializeThr(points: ThrPoint[], title: string, description = ''): string {
  const out: string[] = [
    '# ZenSand Mini Standard Polar Trajectory (.thr)',
    `# Title: ${title}`,
  ];
  if (description) {
    out.push(`# Description: ${description}`);
  }
  out.push('# Format: <theta_rad> <rho_0_to_1>');
  out.push(`# Points: ${points.length}`);
  for (const pt of points) {
    out.push(`${pt.theta.toFixed(6)} ${clamp01(pt.rho).toFixed(6)}`);
  }
  return out.join('\n') + '\n';
}

export function formatDuration(seconds: number): string {
  const s = Math.max(0, Math.round(seconds));
  const mins = Math.floor(s / 60);
  const rem = s % 60;
  return `${mins}m ${String(rem).padStart(2, '0')}s`;
}
