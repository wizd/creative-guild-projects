import type { DatumMode, MeasurementFrame, MeasureMode } from './types.js';

export const BLE_SERVICE_UUID = '6e400001-b5a3-f393-e0a9-e50e24dcca9e';
export const BLE_CMD_CHAR_UUID = '6e400002-b5a3-f393-e0a9-e50e24dcca9e';
export const BLE_NOTIFY_CHAR_UUID = '6e400003-b5a3-f393-e0a9-e50e24dcca9e';

export const BLE_FRAME_SIZE = 16;
export const BLE_MAGIC_0 = 0x4c; // 'L'
export const BLE_MAGIC_1 = 0x54; // 'T'

export const BODY_LENGTH_MM = 88.0;
export const TRIPOD_OFFSET_MM = 44.0;

const MODE_TABLE: MeasureMode[] = [
  'single',
  'continuous',
  'area',
  'volume',
  'pythagoras_single',
  'pythagoras_double',
  'level',
];

const DATUM_TABLE: DatumMode[] = ['front', 'rear', 'tripod'];

export function crc8Smbus(bytes: Uint8Array, length = bytes.length): number {
  let crc = 0x00;
  for (let i = 0; i < length; i++) {
    crc ^= bytes[i];
    for (let b = 0; b < 8; b++) {
      crc = crc & 0x80 ? ((crc << 1) ^ 0x07) & 0xff : (crc << 1) & 0xff;
    }
  }
  return crc;
}

export function encodeBleFrame(frame: MeasurementFrame): Uint8Array {
  const buf = new Uint8Array(BLE_FRAME_SIZE);
  const view = new DataView(buf.buffer);
  const modeIdx = Math.max(0, MODE_TABLE.indexOf(frame.mode));
  const datumIdx = Math.max(0, DATUM_TABLE.indexOf(frame.datum));
  const distX10 = Math.max(0, Math.min(65535, Math.round(frame.distanceMm * 10)));
  const pitchX10 = Math.max(-32768, Math.min(32767, Math.round(frame.pitchDeg * 10)));
  const rollX10 = Math.max(-32768, Math.min(32767, Math.round(frame.rollDeg * 10)));
  const flags =
    (frame.levelLocked ? 1 : 0) |
    (frame.laserOn ? 2 : 0) |
    (frame.validRange ? 4 : 0) |
    (frame.mode === 'continuous' ? 8 : 0);

  buf[0] = BLE_MAGIC_0;
  buf[1] = BLE_MAGIC_1;
  view.setUint16(2, frame.seq & 0xffff, true);
  buf[4] = modeIdx;
  buf[5] = datumIdx;
  view.setUint16(6, distX10, true);
  view.setInt16(8, pitchX10, true);
  view.setInt16(10, rollX10, true);
  buf[12] = Math.max(0, Math.min(100, Math.round(frame.batteryPct)));
  buf[13] = flags;
  buf[14] = 1;
  buf[15] = crc8Smbus(buf, 15);
  return buf;
}

export function decodeBleFrame(bytes: Uint8Array): MeasurementFrame | null {
  if (bytes.length < BLE_FRAME_SIZE) {
    return null;
  }
  if (bytes[0] !== BLE_MAGIC_0 || bytes[1] !== BLE_MAGIC_1) {
    return null;
  }
  if (crc8Smbus(bytes, 15) !== bytes[15]) {
    return null;
  }

  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const seq = view.getUint16(2, true);
  const mode = MODE_TABLE[bytes[4]] ?? 'single';
  const datum = DATUM_TABLE[bytes[5]] ?? 'rear';
  const distanceMm = view.getUint16(6, true) / 10.0;
  const pitchDeg = view.getInt16(8, true) / 10.0;
  const rollDeg = view.getInt16(10, true) / 10.0;
  const batteryPct = bytes[12];
  const flags = bytes[13];

  return {
    seq,
    mode,
    datum,
    distanceMm,
    pitchDeg,
    rollDeg,
    batteryPct,
    levelLocked: (flags & 1) !== 0,
    laserOn: (flags & 2) !== 0,
    validRange: (flags & 4) !== 0,
    timestampIso: new Date().toISOString(),
  };
}

export function parseSerialJsonLine(line: string): MeasurementFrame | null {
  const trimmed = line.trim();
  if (!trimmed.startsWith('{') || !trimmed.endsWith('}')) {
    return null;
  }
  try {
    const obj = JSON.parse(trimmed) as Record<string, unknown>;
    if (typeof obj.distance_mm !== 'number' || !Number.isFinite(obj.distance_mm)) {
      return null;
    }
    const modeStr = typeof obj.mode === 'string' ? obj.mode : 'single';
    const datumStr = typeof obj.datum === 'string' ? obj.datum : 'rear';
    const pitch = typeof obj.pitch_deg === 'number' ? obj.pitch_deg : 0;
    const roll = typeof obj.roll_deg === 'number' ? obj.roll_deg : 0;
    const levelLocked =
      typeof obj.level_locked === 'boolean'
        ? obj.level_locked
        : Math.abs(pitch) <= 0.5 && Math.abs(roll) <= 0.5;

    return {
      seq: typeof obj.seq === 'number' ? Math.trunc(obj.seq) : 0,
      mode: MODE_TABLE.includes(modeStr as MeasureMode) ? (modeStr as MeasureMode) : 'single',
      datum: DATUM_TABLE.includes(datumStr as DatumMode) ? (datumStr as DatumMode) : 'rear',
      distanceMm: Math.round(obj.distance_mm * 10) / 10,
      pitchDeg: Math.round(pitch * 10) / 10,
      rollDeg: Math.round(roll * 10) / 10,
      batteryPct: typeof obj.battery_pct === 'number' ? Math.max(0, Math.min(100, obj.battery_pct)) : 100,
      levelLocked,
      laserOn: true,
      validRange: obj.distance_mm >= 10 && obj.distance_mm <= 6088,
      timestampIso: new Date().toISOString(),
    };
  } catch {
    return null;
  }
}

export function applyDatumOffset(rawDistanceMm: number, datum: DatumMode): number {
  if (datum === 'rear') return Math.round((rawDistanceMm + BODY_LENGTH_MM) * 10) / 10;
  if (datum === 'tripod') return Math.round((rawDistanceMm + TRIPOD_OFFSET_MM) * 10) / 10;
  return Math.round(rawDistanceMm * 10) / 10;
}
