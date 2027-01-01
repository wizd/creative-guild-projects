import { describe, expect, it } from 'vitest';
import {
  FINDTAG_ADV_PAYLOAD_LEN,
  FLAG_LOST_MODE,
  FLAG_LOW_BATTERY,
  bytesToHex,
  cr2032MvToPct,
  deriveEpochIdentity,
  hmacSha256,
  packAdvFrame,
  sha256,
  unpackAdvFrame,
} from '../src/core/protocol';
import { RssiKalmanFilter } from '../src/core/rssi';
import { DualTagSimulator } from '../src/core/simulator';

describe('FindTag BLE Protocol & Crypto (TS mirror of C firmware)', () => {
  it('matches FIPS 180-4 SHA-256 and RFC 4231 HMAC-SHA256 vectors', () => {
    const enc = new TextEncoder();
    expect(bytesToHex(sha256(enc.encode('abc'))).toLowerCase()).toBe(
      'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'
    );
    expect(
      bytesToHex(hmacSha256(enc.encode('Jefe'), enc.encode('what do ya want for nothing?'))).toLowerCase()
    ).toBe('5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843');
  });

  it('rotates BLE RPA MAC and 8-byte adv token across 15-min epochs', () => {
    const key = new Uint8Array(32).fill(0x5a);
    const id0 = deriveEpochIdentity(key, 1998600);
    const id1 = deriveEpochIdentity(key, 1998601);

    expect(id0.macBytes[0] & 0xc0).toBe(0x40);
    expect(id1.macBytes[0] & 0xc0).toBe(0x40);
    expect(id0.macString).not.toBe(id1.macString);
    expect(id0.tagTokenHex).not.toBe(id1.tagTokenHex);
  });

  it('packs & unpacks 27-byte BLE Adv PDU and rejects tampering', () => {
    const key = new Uint8Array(32).fill(0x42);
    const id = deriveEpochIdentity(key, 200015);
    const pdu = packAdvFrame(id, FLAG_LOST_MODE | FLAG_LOW_BATTERY, 14, -59);
    expect(pdu.length).toBe(FINDTAG_ADV_PAYLOAD_LEN);
    expect(pdu.length).toBeLessThanOrEqual(31);

    const parsed = unpackAdvFrame(pdu, id.epochKey);
    expect(parsed).not.toBeNull();
    expect(parsed?.batteryPct).toBe(14);
    expect(parsed?.txPowerDbm).toBe(-59);

    pdu[13] ^= 0x01;
    expect(unpackAdvFrame(pdu, id.epochKey)).toBeNull();
  });

  it('maps CR2032 discharge curve accurately', () => {
    expect(cr2032MvToPct(3000)).toBe(100);
    expect(cr2032MvToPct(2950)).toBe(95);
    expect(cr2032MvToPct(2400)).toBe(15);
    expect(cr2032MvToPct(2000)).toBe(0);
  });
});

describe('RSSI Median+Kalman Filter & Dual-Tag Offline Simulator', () => {
  it('suppresses multipath spikes and estimates calibrated 1m distance', () => {
    const f = new RssiKalmanFilter(-59, 2.2);
    const samples = [-59, -58.5, -96, -59.4, -59.1, -58.9, -97, -59.2, -59.0];
    for (const s of samples) f.update(s);
    expect(Math.abs(f.getFilteredRssi() - -59)).toBeLessThan(1.5);
    expect(f.estimateDistanceMeters()).toBeGreaterThan(0.75);
    expect(f.estimateDistanceMeters()).toBeLessThan(1.25);
  });

  it('supports dual-tag ring, lost mode, low-battery alert, and MAC rotation', () => {
    const sim = new DualTagSimulator(1998600);
    expect(sim.tags.length).toBe(2);
    expect(sim.tags[1].lowBattery).toBe(true);

    const beforeMac = sim.tags[0].identity.macString;
    sim.rotateEpoch('keys-01');
    expect(sim.tags[0].identity.macString).not.toBe(beforeMac);

    expect(sim.toggleRing('keys-01', 10)).toBe(true);
    expect(sim.getTag('keys-01').ringing).toBe(true);

    sim.setLostMode('pack-02', true, 'Call owner');
    expect(sim.getTag('pack-02').lostMode).toBe(true);
    expect(sim.getTag('pack-02').advIntervalMs).toBe(1000);
  });
});
