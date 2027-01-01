export type FaceIndex = 0 | 1 | 2 | 3 | 4 | 5;

export interface Vec3 {
  x: number;
  y: number;
  z: number;
}

export type TimerState = 'IDLE' | 'RUNNING' | 'PAUSED' | 'ALERTING' | 'SLEEP';

export type AlertMode = 'SILENT_HAPTIC' | 'SOFT_BUZZER' | 'LED_FLASH';

export interface FaceMeta {
  index: FaceIndex;
  axis: '+Y' | '+X' | '-Y' | '-X' | '+Z' | '-Z';
  normal: Vec3;
  displayRotationDeg: 0 | 90 | 180 | 270;
  labelZh: string;
  labelEn: string;
  cubeRotateCss: string; // CSS 3D orientation showing this face up
}

export const FACE_METAS: readonly FaceMeta[] = [
  {
    index: 0,
    axis: '+Y',
    normal: { x: 0, y: 1, z: 0 },
    displayRotationDeg: 0,
    labelZh: '顶面 (+Y)',
    labelEn: 'Top (+Y)',
    cubeRotateCss: 'rotateX(-18deg) rotateY(-28deg) rotateZ(0deg)',
  },
  {
    index: 1,
    axis: '+X',
    normal: { x: 1, y: 0, z: 0 },
    displayRotationDeg: 270,
    labelZh: '右侧 (+X)',
    labelEn: 'Right (+X)',
    cubeRotateCss: 'rotateX(-18deg) rotateY(-28deg) rotateZ(-90deg)',
  },
  {
    index: 2,
    axis: '-Y',
    normal: { x: 0, y: -1, z: 0 },
    displayRotationDeg: 180,
    labelZh: '底边 (-Y)',
    labelEn: 'Bottom (-Y)',
    cubeRotateCss: 'rotateX(-18deg) rotateY(-28deg) rotateZ(180deg)',
  },
  {
    index: 3,
    axis: '-X',
    normal: { x: -1, y: 0, z: 0 },
    displayRotationDeg: 90,
    labelZh: '左侧 (-X)',
    labelEn: 'Left (-X)',
    cubeRotateCss: 'rotateX(-18deg) rotateY(-28deg) rotateZ(90deg)',
  },
  {
    index: 4,
    axis: '+Z',
    normal: { x: 0, y: 0, z: 1 },
    displayRotationDeg: 0,
    labelZh: '屏幕朝上 (+Z)',
    labelEn: 'Screen Up (+Z)',
    cubeRotateCss: 'rotateX(62deg) rotateY(0deg) rotateZ(-22deg)',
  },
  {
    index: 5,
    axis: '-Z',
    normal: { x: 0, y: 0, z: -1 },
    displayRotationDeg: 0,
    labelZh: '倒扣/背面 (-Z)',
    labelEn: 'Face-Down (-Z)',
    cubeRotateCss: 'rotateX(-118deg) rotateY(18deg) rotateZ(0deg)',
  },
] as const;

export const LOCK_DURATION_MS = 400;

export function classifyGravityVector(accel: Vec3): { face: FaceIndex | null; shockRejected: boolean } {
  const mag = Math.hypot(accel.x, accel.y, accel.z);
  if (!Number.isFinite(mag) || mag < 0.75 || mag > 1.25) {
    return { face: null, shockRejected: true };
  }
  const ux = accel.x / mag;
  const uy = accel.y / mag;
  const uz = accel.z / mag;

  let bestIdx: FaceIndex = 0;
  let bestDot = -2;
  for (const meta of FACE_METAS) {
    const dot = ux * meta.normal.x + uy * meta.normal.y + uz * meta.normal.z;
    if (dot > bestDot) {
      bestDot = dot;
      bestIdx = meta.index;
    }
  }

  const ax = Math.abs(ux);
  const ay = Math.abs(uy);
  const az = Math.abs(uz);
  const secondAxis =
    bestIdx === 0 || bestIdx === 2
      ? Math.max(ax, az)
      : bestIdx === 1 || bestIdx === 3
        ? Math.max(ay, az)
        : Math.max(ax, ay);

  if (bestDot >= 0.866 && secondAxis <= 0.45) {
    return { face: bestIdx, shockRejected: false };
  }
  return { face: null, shockRejected: false };
}

export function clampFaceMinutes(value: number): number {
  if (!Number.isFinite(value)) return 5;
  return Math.max(1, Math.min(180, Math.round(value)));
}

export function buildFirmwareCommands(
  faceMinutes: readonly number[],
  alertMode: AlertMode,
  faceDownPause: boolean,
): string[] {
  const modeNum = alertMode === 'SILENT_HAPTIC' ? 0 : alertMode === 'SOFT_BUZZER' ? 1 : 2;
  return [
    `SET_FACES ${faceMinutes.map(clampFaceMinutes).join(',')}`,
    `SET_MODE ${modeNum}`,
    `SET_FACEDOWN_PAUSE ${faceDownPause ? 1 : 0}`,
  ];
}

export function formatMmSs(totalMs: number): string {
  const clampedSec = Math.max(0, Math.ceil(totalMs / 1000));
  const m = Math.floor(clampedSec / 60);
  const s = clampedSec % 60;
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}
