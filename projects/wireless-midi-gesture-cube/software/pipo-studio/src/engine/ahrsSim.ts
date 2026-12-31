import type { GestureDemoId, Quaternion, SensorState } from './types';

const DEG2RAD = Math.PI / 180;
const RAD2DEG = 180 / Math.PI;

export function eulerDegToQuaternion(rollDeg: number, pitchDeg: number, yawDeg: number): Quaternion {
  const hr = rollDeg * DEG2RAD * 0.5;
  const hp = pitchDeg * DEG2RAD * 0.5;
  const hy = yawDeg * DEG2RAD * 0.5;

  const cr = Math.cos(hr);
  const sr = Math.sin(hr);
  const cp = Math.cos(hp);
  const sp = Math.sin(hp);
  const cy = Math.cos(hy);
  const sy = Math.sin(hy);

  // Intrinsic ZYX matches firmware quaternionToEulerDeg
  return {
    w: cr * cp * cy + sr * sp * sy,
    x: sr * cp * cy - cr * sp * sy,
    y: cr * sp * cy + sr * cp * sy,
    z: cr * cp * sy - sr * sp * cy,
  };
}

export function quaternionToEulerDeg(q: Quaternion): { rollDeg: number; pitchDeg: number; yawDeg: number } {
  const sinrCosp = 2 * (q.w * q.x + q.y * q.z);
  const cosrCosp = 1 - 2 * (q.x * q.x + q.y * q.y);
  const roll = Math.atan2(sinrCosp, cosrCosp);

  const sinp = Math.max(-1, Math.min(1, 2 * (q.w * q.y - q.z * q.x)));
  const pitch = Math.asin(sinp);

  const sinyCosp = 2 * (q.w * q.z + q.x * q.y);
  const cosyCosp = 1 - 2 * (q.y * q.y + q.z * q.z);
  const yaw = Math.atan2(sinyCosp, cosyCosp);

  return {
    rollDeg: roll * RAD2DEG,
    pitchDeg: pitch * RAD2DEG,
    yawDeg: yaw * RAD2DEG,
  };
}

export function rotateVec3ByQuat(
  v: [number, number, number],
  q: Quaternion,
): [number, number, number] {
  const [vx, vy, vz] = v;
  const tx = 2 * (q.y * vz - q.z * vy);
  const ty = 2 * (q.z * vx - q.x * vz);
  const tz = 2 * (q.x * vy - q.y * vx);
  return [
    vx + q.w * tx + (q.y * tz - q.z * ty),
    vy + q.w * ty + (q.z * tx - q.x * tz),
    vz + q.w * tz + (q.x * ty - q.y * tx),
  ];
}

export function sampleGesturePreset(preset: GestureDemoId, timeSec: number): SensorState {
  let pitchDeg = 0;
  let rollDeg = 0;
  let yawDeg = 0;
  let shake = 0;
  let fsr = 0;

  switch (preset) {
    case 'wrist-sweep':
      pitchDeg = Math.sin(timeSec * 1.4) * 52;
      rollDeg = Math.cos(timeSec * 0.9) * 62;
      yawDeg = Math.sin(timeSec * 0.55) * 85;
      shake = Math.max(0, Math.sin(timeSec * 2.8) * 0.35);
      fsr = 0.25 + 0.55 * (0.5 + 0.5 * Math.sin(timeSec * 1.1));
      break;
    case 'tilt-vibrato':
      pitchDeg = 22 + Math.sin(timeSec * 0.8) * 28;
      rollDeg = Math.sin(timeSec * 6.5) * 24;
      yawDeg = Math.cos(timeSec * 0.4) * 45;
      shake = 0.15 + 0.15 * Math.abs(Math.sin(timeSec * 6.5));
      fsr = 0.62;
      break;
    case 'shake-arp':
      pitchDeg = Math.sin(timeSec * 3.1) * 35;
      rollDeg = Math.sin(timeSec * 7.2) * 48;
      yawDeg = Math.sin(timeSec * 1.2) * 70;
      shake = 0.35 + 0.65 * Math.pow(Math.abs(Math.sin(timeSec * 4.5)), 1.5);
      fsr = Math.sin(timeSec * 2.2) > 0.2 ? 0.78 : 0.18;
      break;
    case 'fsr-swell':
      pitchDeg = Math.sin(timeSec * 0.7) * 30;
      rollDeg = Math.sin(timeSec * 0.5) * 20;
      yawDeg = Math.sin(timeSec * 0.3) * 35;
      shake = 0.08;
      fsr = Math.pow(0.5 - 0.5 * Math.cos(timeSec * 1.5), 1.3);
      break;
    case 'manual':
    default:
      break;
  }

  return {
    pitchDeg,
    rollDeg,
    yawDeg,
    shake,
    fsr,
    quaternion: eulerDegToQuaternion(rollDeg, pitchDeg, yawDeg),
  };
}
