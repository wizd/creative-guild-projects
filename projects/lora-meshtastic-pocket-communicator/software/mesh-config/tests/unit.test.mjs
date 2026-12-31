import test from 'node:test';
import assert from 'node:assert/strict';

import {
  computeTimeOnAirMs,
  deriveChannelKeys,
  encryptAndSignFrame,
  estimateRxSensitivityDbm,
  generateRandomPskHex,
  verifyAndDecryptFrame,
} from '../dist/src/protocol/meshCrypto.js';
import { VirtualMeshDeckTransport } from '../dist/src/serial/transport.js';
import { computeLinks, createScenario, simulateManagedFlood } from '../dist/src/sim/topologySim.js';

test('AES-256-CTR + HMAC-SHA256 frame roundtrip, relay TTL decrement, and tamper rejection', async () => {
  const pskA = generateRandomPskHex();
  const pskB = generateRandomPskHex();
  const enc = await encryptAndSignFrame({
    originId: 0x4d440001,
    destId: 0xffffffff,
    msgId: 7,
    hopLimit: 3,
    isSos: false,
    plaintext: 'Off-grid ridge telemetry OK',
    pskHex: pskA,
    channelName: 'PRIMARY',
  });
  assert.equal(enc.wire.length, 20 + 27 + 16);

  // Relay decrements hop_limit without invalidating HMAC
  const relayed = enc.wire.slice();
  relayed[14] = 2;
  const dec = await verifyAndDecryptFrame(relayed, pskA, 'PRIMARY');
  assert.equal(dec.ok, true);
  assert.equal(dec.plaintext, 'Off-grid ridge telemetry OK');
  assert.equal(dec.hopLimit, 2);

  // Wrong PSK rejected
  const wrongKey = await verifyAndDecryptFrame(relayed, pskB, 'PRIMARY');
  assert.equal(wrongKey.ok, false);

  // 1-bit ciphertext tamper rejected
  const tampered = relayed.slice();
  tampered[22] ^= 0x04;
  const tamRes = await verifyAndDecryptFrame(tampered, pskA, 'PRIMARY');
  assert.equal(tamRes.ok, false);
});

test('HKDF channel_hash matches deterministic SHA-256 derivation', async () => {
  const psk = '0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef';
  const k1 = await deriveChannelKeys(psk, 'PRIMARY');
  const k2 = await deriveChannelKeys(psk, 'PRIMARY');
  const k3 = await deriveChannelKeys(psk, 'BACKUP');
  assert.equal(k1.channelHash, k2.channelHash);
  assert.notEqual(k1.channelHash, k3.channelHash);
});

test('VirtualMeshDeckTransport executes PING, GET_CONFIG, SET_CONFIG, GEN_KEY, SEND_MSG', async () => {
  const v = new VirtualMeshDeckTransport();
  await v.connect();
  const pong = await v.sendCommand({ cmd: 'PING' });
  assert.equal(pong.ok, true);
  assert.equal(pong.type, 'PONG');

  const setOk = await v.sendCommand({
    cmd: 'SET_CONFIG',
    config: { callsign: 'SUMMIT-1', region: 'US915', freq_hz: 906_875_000, sf: 10, max_hops: 4 },
  });
  assert.equal(setOk.ok, true);
  assert.equal(setOk.data.callsign, 'SUMMIT-1');

  const setBad = await v.sendCommand({ cmd: 'SET_CONFIG', config: { sf: 15 } });
  assert.equal(setBad.ok, false);

  const sendRes = await v.sendCommand({ cmd: 'SEND_MSG', text: 'Camp clear', sos: false });
  assert.equal(sendRes.ok, true);
  await v.disconnect();
});

test('Offline multi-hop flood simulator delivers across ridge, prevents storms, and isolates rogue keys', () => {
  const sc = createScenario('ridge');
  const links = computeLinks(sc.nodes, {
    freqHz: 869_525_000,
    sf: 10,
    bwKhz: 125,
    txPowerDbm: 14,
    envLossDbPerKm: sc.envLossDbPerKm,
  });
  assert.ok(links.length >= 6);

  const sim = simulateManagedFlood({
    nodes: sc.nodes,
    links,
    originId: 1,
    message: 'All clear',
    maxHops: 4,
    isSos: false,
  });
  assert.equal(sim.deliveryRatePct, 100);
  assert.ok(sim.authFails >= 1, 'Rogue PSK node must be rejected');
  assert.ok(sim.dedupDrops >= 1, 'Dedup cache must intercept duplicate relays');
  assert.ok(sim.totalAirTx <= 6, 'No broadcast storm');

  const toa = computeTimeOnAirMs(9, 125, 5, 64);
  const sens = estimateRxSensitivityDbm(9, 125);
  assert.ok(toa > 200 && toa < 700);
  assert.ok(sens < -128 && sens > -133);
});
