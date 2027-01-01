import { describe, expect, it } from 'vitest';
import {
  buildClicklessMuteCurve,
  butterworthHpfMagnitudeDb,
  clicklessMuteGain,
  computeSoftKneeGrDb,
  dbfsToMeterNorm,
  linToDbfs,
} from '../src/dsp/dspMath';
import {
  DEFAULT_QUADMIC_STATE,
  applyStateFrame,
  decodeDeviceLine,
  encodeSetCommand,
} from '../src/protocol/quadmicProtocol';

describe('QuadMic DSP Math (mirrors C11 firmware)', () => {
  it('computes accurate 2nd-order Butterworth 80 Hz HPF magnitude curve', () => {
    expect(butterworthHpfMagnitudeDb(80, 80)).toBeCloseTo(-3.01, 1);
    expect(butterworthHpfMagnitudeDb(20, 80)).toBeLessThan(-23.5);
    expect(butterworthHpfMagnitudeDb(1000, 80)).toBeGreaterThan(-0.05);
  });

  it('computes soft-knee vocal compressor gain reduction accurately', () => {
    expect(computeSoftKneeGrDb(-30, -18, 3, 6)).toBe(0);
    expect(computeSoftKneeGrDb(-18, -18, 3, 6)).toBeGreaterThan(0.3);
    expect(computeSoftKneeGrDb(0, -18, 3, 6)).toBeCloseTo(12.0, 1);
  });

  it('generates smooth clickless raised-cosine mute ramps', () => {
    const muteCurve = buildClicklessMuteCurve(true, 64);
    expect(muteCurve[0]).toBeCloseTo(1.0, 5);
    expect(muteCurve[63]).toBeCloseTo(0.0, 5);
    // Midpoint is exactly 0.5 and endpoints have near-zero slope
    expect(clicklessMuteGain(0.5, true)).toBeCloseTo(0.5, 5);
    expect(Math.abs(muteCurve[0] - muteCurve[1])).toBeLessThan(0.002);
    expect(Math.abs(muteCurve[62] - muteCurve[63])).toBeLessThan(0.002);
  });

  it('maps dBFS cleanly to meter bar normalization', () => {
    expect(linToDbfs(0)).toBe(-96);
    expect(dbfsToMeterNorm(-60)).toBe(0);
    expect(dbfsToMeterNorm(0)).toBe(1);
    expect(dbfsToMeterNorm(-30)).toBeCloseTo(0.5, 4);
  });
});

describe('QuadMic USB CDC JSON Protocol Codec', () => {
  it('encodes state to firmware-compatible set command and round-trips state frame', () => {
    const cmd = encodeSetCommand({
      ...DEFAULT_QUADMIC_STATE,
      hpfHz: 120,
      gainDb: 12.5,
      polar: 'omni',
      rgb: '#ffe4b5',
      mute: true,
    });
    const parsed = JSON.parse(cmd);
    expect(parsed.cmd).toBe('set');
    expect(parsed.hpf_hz).toBe(120);
    expect(parsed.gain_db).toBe(12.5);
    expect(parsed.polar).toBe('omni');
    expect(parsed.rgb).toBe('#ffe4b5');
    expect(parsed.mute).toBe(1);

    const decoded = decodeDeviceLine(
      '{"type":"state","hpf":1,"hpf_hz":120,"comp":1,"comp_thresh":-20.0,"comp_ratio":4.0,"comp_makeup":5.0,"gate":1,"gate_thresh":-48.0,"polar":"omni","gain_db":12.5,"mute":1,"rgb":"#ffe4b5","mute_led":"amber","bright":90,"mon_mix":60,"hp_vol":70}'
    );
    expect(decoded?.type).toBe('state');
    if (decoded && decoded.type === 'state') {
      const next = applyStateFrame(DEFAULT_QUADMIC_STATE, decoded);
      expect(next.hpfHz).toBe(120);
      expect(next.polar).toBe('omni');
      expect(next.mute).toBe(true);
      expect(next.muteLed).toBe('amber');
      expect(next.rgb).toBe('#ffe4b5');
    }
  });

  it('rejects invalid JSON lines safely', () => {
    expect(decodeDeviceLine('not-json')).toBeNull();
    expect(decodeDeviceLine('{"foo":"bar"}')).toBeNull();
  });
});
