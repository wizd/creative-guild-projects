import { describe, expect, it } from 'vitest';
import { eulerDegToQuaternion, quaternionToEulerDeg, rotateVec3ByQuat } from '../../src/engine/ahrsSim';
import { evaluateCurve, mapToMidiCc } from '../../src/engine/curveMapper';
import {
  encodeBleMidiCc,
  encodeOscFloatMessage,
  encodeUsbMidiCc,
  toHex,
} from '../../src/engine/protocolCodec';
import { DEFAULT_MAPPINGS } from '../../src/engine/types';

describe('PipoStudio AHRS & Quaternion math', () => {
  it('round-trips Euler angles through unit quaternion', () => {
    const q = eulerDegToQuaternion(-25, 32, 68);
    const norm = Math.hypot(q.w, q.x, q.y, q.z);
    expect(norm).toBeCloseTo(1.0, 5);
    const e = quaternionToEulerDeg(q);
    expect(e.rollDeg).toBeCloseTo(-25, 2);
    expect(e.pitchDeg).toBeCloseTo(32, 2);
    expect(e.yawDeg).toBeCloseTo(68, 2);
  });

  it('rotates +X vector 90 deg around Z to +Y', () => {
    const q = eulerDegToQuaternion(0, 0, 90);
    const [x, y, z] = rotateVec3ByQuat([1, 0, 0], q);
    expect(x).toBeCloseTo(0, 4);
    expect(y).toBeCloseTo(1, 4);
    expect(z).toBeCloseTo(0, 4);
  });
});

describe('PipoStudio Curve & Deadzone Mapper (parity with C++ firmware)', () => {
  const pitchCfg = { ...DEFAULT_MAPPINGS[0], shape: 'linear' as const, deadzone: 0.1, inMin: -90, inMax: 90 };

  it('pins bipolar values inside center deadzone to 0.5', () => {
    expect(evaluateCurve(0, pitchCfg)).toBeCloseTo(0.5, 5);
    expect(evaluateCurve(7, pitchCfg)).toBeCloseTo(0.5, 5);
    expect(evaluateCurve(-8, pitchCfg)).toBeCloseTo(0.5, 5);
    expect(evaluateCurve(90, pitchCfg)).toBeCloseTo(1.0, 5);
    expect(evaluateCurve(-90, pitchCfg)).toBeCloseTo(0.0, 5);
  });

  it('shapes unipolar exponential and inverted curves accurately', () => {
    const u = { ...DEFAULT_MAPPINGS[3], deadzone: 0.2, shape: 'exponential' as const, exponent: 2.0, invert: false };
    expect(evaluateCurve(0.15, u)).toBe(0);
    expect(evaluateCurve(0.6, u)).toBeCloseTo(0.25, 5);
    expect(evaluateCurve(0.6, { ...u, invert: true })).toBeCloseTo(0.75, 5);
  });

  it('quantizes stepped curves and maps to MIDI CC 0..127', () => {
    const s = { ...DEFAULT_MAPPINGS[4], deadzone: 0, shape: 'stepped' as const, steps: 5 };
    expect(evaluateCurve(0.24, s)).toBeCloseTo(0.25, 5);
    expect(mapToMidiCc(1.0, s).cc).toBe(127);
    expect(mapToMidiCc(0.0, s).cc).toBe(0);
  });
});

describe('PipoStudio Protocol Codecs (BLE-MIDI, USB-MIDI, OSC 1.0)', () => {
  it('encodes Apple BLE-MIDI 1.0 CC packet with 13-bit timestamp', () => {
    const pkt = encodeBleMidiCc(3, 74, 99, 5432);
    expect(pkt.length).toBe(5);
    expect(pkt[0] & 0xc0).toBe(0x80);
    expect(pkt[1] & 0x80).toBe(0x80);
    expect(pkt[2]).toBe(0xb2);
    expect(pkt[3]).toBe(74);
    expect(pkt[4]).toBe(99);
    expect(toHex(pkt).split(' ')).toHaveLength(5);
  });

  it('encodes 4-byte USB-MIDI CIN packet', () => {
    const pkt = encodeUsbMidiCc(1, 74, 127, 0);
    expect(Array.from(pkt)).toEqual([0x0b, 0xb0, 74, 127]);
  });

  it('encodes 4-byte-aligned OSC 1.0 float32 packet', () => {
    const pkt = encodeOscFloatMessage('/pipo/pitch', 0.5);
    expect(pkt.length % 4).toBe(0);
    // '/pipo/pitch' (11 + 1 NUL = 12) + ',f' (2 + 2 pad = 4) + float32 (4) = 20 bytes
    expect(pkt.length).toBe(20);
    const val = new DataView(pkt.buffer).getFloat32(16, false);
    expect(val).toBeCloseTo(0.5, 5);
  });
});
