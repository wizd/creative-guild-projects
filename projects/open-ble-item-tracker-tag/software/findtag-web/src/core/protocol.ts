/**
 * FindTag BLE Wire Protocol & Privacy MAC Rotation (TypeScript mirror of firmware/src/findtag_crypto.c & findtag_adv.c).
 * Uses synchronous pure-TS SHA-256 / HMAC-SHA256 / HKDF-SHA256 so unit tests, offline simulator, and WebBluetooth
 * run identically across Node.js, headless Chromium, and mobile browsers without async crypto timing jitter.
 */

export const FINDTAG_PROTO_VERSION = 0x01;
export const FINDTAG_SERVICE_UUID16 = 0xfd7a;
export const FINDTAG_SERVICE_UUID = '7a000001-4649-4e44-5441-470000000001';
export const FINDTAG_CTRL_CHAR_UUID = '7a000002-4649-4e44-5441-470000000001';
export const FINDTAG_STATUS_CHAR_UUID = '7a000003-4649-4e44-5441-470000000001';
export const FINDTAG_CHALLENGE_CHAR_UUID = '7a000004-4649-4e44-5441-470000000001';
export const FINDTAG_EPOCH_SECONDS = 900;
export const FINDTAG_ADV_PAYLOAD_LEN = 27;
export const FINDTAG_DEFAULT_TX_PWR = -59;

export const FLAG_RINGING = 1 << 0;
export const FLAG_LED_BLINK = 1 << 1;
export const FLAG_LOST_MODE = 1 << 2;
export const FLAG_LOW_BATTERY = 1 << 3;
export const FLAG_BUTTON_ALERT = 1 << 4;

export interface EpochIdentity {
  epoch: number;
  macBytes: Uint8Array;
  macString: string;
  tagToken: Uint8Array;
  tagTokenHex: string;
  epochKey: Uint8Array;
}

export interface AdvFrame {
  version: number;
  flags: number;
  batteryPct: number;
  txPowerDbm: number;
  epochLo16: number;
  tagToken: Uint8Array;
  authTag: Uint8Array;
}

const SHA256_K = new Uint32Array([
  0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
  0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
  0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
  0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
  0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
  0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
  0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
  0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
]);

function rotr(x: number, n: number): number {
  return (x >>> n) | (x << (32 - n));
}

export function sha256(data: Uint8Array): Uint8Array {
  const bitLen = BigInt(data.length) * 8n;
  const padLen = ((56 - ((data.length + 1) % 64)) + 64) % 64;
  const buf = new Uint8Array(data.length + 1 + padLen + 8);
  buf.set(data);
  buf[data.length] = 0x80;
  const dv = new DataView(buf.buffer);
  dv.setBigUint64(buf.length - 8, bitLen, false);

  const state = new Uint32Array([
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
  ]);
  const w = new Uint32Array(64);

  for (let off = 0; off < buf.length; off += 64) {
    for (let i = 0; i < 16; i++) {
      w[i] = dv.getUint32(off + i * 4, false);
    }
    for (let i = 16; i < 64; i++) {
      const s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >>> 3);
      const s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >>> 10);
      w[i] = (w[i - 16] + s0 + w[i - 7] + s1) >>> 0;
    }

    let [a, b, c, d, e, f, g, h] = state;
    for (let i = 0; i < 64; i++) {
      const S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
      const ch = (e & f) ^ (~e & g);
      const t1 = (h + S1 + ch + SHA256_K[i] + w[i]) >>> 0;
      const S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
      const maj = (a & b) ^ (a & c) ^ (b & c);
      const t2 = (S0 + maj) >>> 0;

      h = g; g = f; f = e; e = (d + t1) >>> 0;
      d = c; c = b; b = a; a = (t1 + t2) >>> 0;
    }

    state[0] = (state[0] + a) >>> 0;
    state[1] = (state[1] + b) >>> 0;
    state[2] = (state[2] + c) >>> 0;
    state[3] = (state[3] + d) >>> 0;
    state[4] = (state[4] + e) >>> 0;
    state[5] = (state[5] + f) >>> 0;
    state[6] = (state[6] + g) >>> 0;
    state[7] = (state[7] + h) >>> 0;
  }

  const out = new Uint8Array(32);
  const odv = new DataView(out.buffer);
  for (let i = 0; i < 8; i++) {
    odv.setUint32(i * 4, state[i], false);
  }
  return out;
}

export function hmacSha256(key: Uint8Array, msg: Uint8Array): Uint8Array {
  const kBlock = new Uint8Array(64);
  if (key.length > 64) {
    kBlock.set(sha256(key));
  } else {
    kBlock.set(key);
  }
  const ipad = new Uint8Array(64 + msg.length);
  const opad = new Uint8Array(64 + 32);
  for (let i = 0; i < 64; i++) {
    ipad[i] = kBlock[i] ^ 0x36;
    opad[i] = kBlock[i] ^ 0x5c;
  }
  ipad.set(msg, 64);
  opad.set(sha256(ipad), 64);
  return sha256(opad);
}

export function hkdfSha256(
  salt: Uint8Array,
  ikm: Uint8Array,
  info: Uint8Array,
  length: number
): Uint8Array {
  const effectiveSalt = salt.length > 0 ? salt : new Uint8Array(32);
  const prk = hmacSha256(effectiveSalt, ikm);
  const out = new Uint8Array(length);
  let prev: Uint8Array = new Uint8Array(0);
  let written = 0;
  let counter = 1;
  while (written < length) {
    const input = new Uint8Array(prev.length + info.length + 1);
    input.set(prev, 0);
    input.set(info, prev.length);
    input[input.length - 1] = counter++;
    prev = hmacSha256(prk, input);
    const take = Math.min(32, length - written);
    out.set(prev.subarray(0, take), written);
    written += take;
  }
  return out;
}

export function bytesToHex(bytes: Uint8Array): string {
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0').toUpperCase()).join('');
}

export function formatMac(mac: Uint8Array): string {
  return Array.from(mac, (b) => b.toString(16).padStart(2, '0').toUpperCase()).join(':');
}

const enc = new TextEncoder();

export function deriveEpochIdentity(masterKey: Uint8Array, epoch: number): EpochIdentity {
  const salt = new Uint8Array(8);
  new DataView(salt.buffer).setBigUint64(0, BigInt(Math.max(0, Math.floor(epoch))), false);

  const epochKey = hkdfSha256(salt, masterKey, enc.encode('findtag-epoch-key-v1'), 32);
  const macBytes = hkdfSha256(salt, masterKey, enc.encode('findtag-mac-v1'), 6);
  macBytes[0] = (macBytes[0] & 0x3f) | 0x40;
  if ((macBytes[0] & 0x3f) === 0 && macBytes.slice(1).every((b) => b === 0)) {
    macBytes[5] = 1;
  }
  const tagToken = hkdfSha256(salt, masterKey, enc.encode('findtag-adv-v1'), 8);

  return {
    epoch,
    macBytes,
    macString: formatMac(macBytes),
    tagToken,
    tagTokenHex: bytesToHex(tagToken),
    epochKey,
  };
}

export function packAdvFrame(
  id: EpochIdentity,
  flags: number,
  batteryPct: number,
  txPowerDbm: number = FINDTAG_DEFAULT_TX_PWR
): Uint8Array {
  const buf = new Uint8Array(FINDTAG_ADV_PAYLOAD_LEN);
  const pct = Math.max(0, Math.min(100, Math.round(batteryPct)));
  buf[0] = 0x02;
  buf[1] = 0x01;
  buf[2] = 0x06;
  buf[3] = 0x03;
  buf[4] = 0x03;
  buf[5] = FINDTAG_SERVICE_UUID16 & 0xff;
  buf[6] = (FINDTAG_SERVICE_UUID16 >> 8) & 0xff;
  buf[7] = 19;
  buf[8] = 0x16;
  buf[9] = FINDTAG_SERVICE_UUID16 & 0xff;
  buf[10] = (FINDTAG_SERVICE_UUID16 >> 8) & 0xff;

  buf[11] = FINDTAG_PROTO_VERSION;
  buf[12] = flags & 0xff;
  buf[13] = pct;
  buf[14] = txPowerDbm & 0xff;
  buf[15] = id.epoch & 0xff;
  buf[16] = (id.epoch >> 8) & 0xff;
  buf.set(id.tagToken, 17);

  const auth = hmacSha256(id.epochKey, buf.subarray(11, 25));
  buf[25] = auth[0];
  buf[26] = auth[1];
  return buf;
}

export function unpackAdvFrame(buf: Uint8Array, optionalEpochKey?: Uint8Array): AdvFrame | null {
  if (buf.length < FINDTAG_ADV_PAYLOAD_LEN || buf.length > 31) return null;
  if (buf[0] !== 0x02 || buf[1] !== 0x01 || buf[3] !== 0x03 || buf[4] !== 0x03) return null;
  const uuid1 = buf[5] | (buf[6] << 8);
  const uuid2 = buf[9] | (buf[10] << 8);
  if (uuid1 !== FINDTAG_SERVICE_UUID16 || uuid2 !== FINDTAG_SERVICE_UUID16) return null;
  if (buf[7] !== 19 || buf[8] !== 0x16 || buf[11] !== FINDTAG_PROTO_VERSION) return null;
  if (buf[13] > 100) return null;

  const authTag = buf.slice(25, 27);
  if (optionalEpochKey) {
    const exp = hmacSha256(optionalEpochKey, buf.subarray(11, 25));
    if (exp[0] !== authTag[0] || exp[1] !== authTag[1]) return null;
  }

  return {
    version: buf[11],
    flags: buf[12],
    batteryPct: buf[13],
    txPowerDbm: (buf[14] << 24) >> 24,
    epochLo16: buf[15] | (buf[16] << 8),
    tagToken: buf.slice(17, 25),
    authTag,
  };
}

export function cr2032MvToPct(mv: number): number {
  const pts: Array<[number, number]> = [
    [3000, 100],
    [2900, 90],
    [2800, 70],
    [2700, 45],
    [2550, 25],
    [2400, 15],
    [2200, 5],
    [2000, 0],
  ];
  if (mv >= pts[0][0]) return 100;
  if (mv <= pts[pts.length - 1][0]) return 0;
  for (let i = 0; i + 1 < pts.length; i++) {
    const [hiMv, hiPct] = pts[i];
    const [loMv, loPct] = pts[i + 1];
    if (mv <= hiMv && mv >= loMv) {
      return Math.round(loPct + ((mv - loMv) * (hiPct - loPct)) / (hiMv - loMv));
    }
  }
  return 0;
}

export function estimateBatteryDays(intervalMs: number, batteryPct: number, capacityMah = 225): number {
  const sleepUa = 1.5;
  const advChargeUc = 16.5;
  const avgMa = (sleepUa + advChargeUc / (intervalMs / 1000)) / 1000;
  const usableMah = capacityMah * 0.88 * (batteryPct / 100);
  return Math.max(0, Math.round(usableMah / avgMa / 24));
}
