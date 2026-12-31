export type RegionCode = 'EU868' | 'US915' | 'CN470' | 'ISM433' | 'AS923';

export interface RegionPreset {
  code: RegionCode;
  label: string;
  defaultFreqHz: number;
  minFreqHz: number;
  maxFreqHz: number;
  maxPowerDbm: number;
  dutyCyclePct: number;
}

export const REGION_PRESETS: Record<RegionCode, RegionPreset> = {
  EU868: {
    code: 'EU868',
    label: 'EU868 (869.525 MHz · Default SMT)',
    defaultFreqHz: 869_525_000,
    minFreqHz: 863_000_000,
    maxFreqHz: 870_000_000,
    maxPowerDbm: 22,
    dutyCyclePct: 10,
  },
  US915: {
    code: 'US915',
    label: 'US915 (906.875 MHz · North America)',
    defaultFreqHz: 906_875_000,
    minFreqHz: 902_000_000,
    maxFreqHz: 928_000_000,
    maxPowerDbm: 22,
    dutyCyclePct: 100,
  },
  CN470: {
    code: 'CN470',
    label: 'CN470 (470.300 MHz · China 470-510)',
    defaultFreqHz: 470_300_000,
    minFreqHz: 470_000_000,
    maxFreqHz: 510_000_000,
    maxPowerDbm: 19,
    dutyCyclePct: 100,
  },
  ISM433: {
    code: 'ISM433',
    label: 'ISM433 (433.920 MHz · 433 MHz Band)',
    defaultFreqHz: 433_920_000,
    minFreqHz: 433_050_000,
    maxFreqHz: 434_790_000,
    maxPowerDbm: 12,
    dutyCyclePct: 10,
  },
  AS923: {
    code: 'AS923',
    label: 'AS923 (923.200 MHz · Asia-Pacific)',
    defaultFreqHz: 923_200_000,
    minFreqHz: 920_000_000,
    maxFreqHz: 925_000_000,
    maxPowerDbm: 16,
    dutyCyclePct: 10,
  },
};

export interface DeviceConfig {
  node_id: number;
  callsign: string;
  region: RegionCode;
  freq_hz: number;
  sf: number;
  bw_khz: 125 | 250 | 500;
  cr: number;
  tx_power_dbm: number;
  max_hops: number;
  beacon_interval_s: number;
  sleep_timeout_s: number;
  channel_name: string;
  channel_hash: number;
  psk_hex: string;
}

export interface DerivedChannelKeys {
  encKey: Uint8Array;
  macKey: Uint8Array;
  channelHash: number;
}

export interface EncryptedFrameResult {
  wire: Uint8Array;
  headerHex: string;
  ciphertextHex: string;
  tagHex: string;
  channelHash: number;
}

const enc = new TextEncoder();
const dec = new TextDecoder();

export function bytesToHex(bytes: Uint8Array): string {
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
}

export function hexToBytes(hex: string): Uint8Array | null {
  const clean = hex.trim().toLowerCase();
  if (clean.length % 2 !== 0 || !/^[0-9a-f]+$/.test(clean)) return null;
  const out = new Uint8Array(clean.length / 2);
  for (let i = 0; i < out.length; i++) {
    out[i] = parseInt(clean.slice(i * 2, i * 2 + 2), 16);
  }
  return out;
}

export function generateRandomPskHex(): string {
  const buf = new Uint8Array(32);
  globalThis.crypto.getRandomValues(buf);
  return bytesToHex(buf);
}

async function hmacSha256(keyBytes: Uint8Array, data: Uint8Array): Promise<Uint8Array> {
  const key = await globalThis.crypto.subtle.importKey(
    'raw',
    keyBytes.slice().buffer,
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign'],
  );
  const sig = await globalThis.crypto.subtle.sign('HMAC', key, data.slice().buffer);
  return new Uint8Array(sig);
}

async function hkdfSha256_32(ikm: Uint8Array, salt: string, info: string): Promise<Uint8Array> {
  const prk = await hmacSha256(enc.encode(salt), ikm);
  const infoBytes = enc.encode(info);
  const input = new Uint8Array(infoBytes.length + 1);
  input.set(infoBytes, 0);
  input[infoBytes.length] = 0x01;
  return hmacSha256(prk, input);
}

export async function deriveChannelKeys(
  pskHex: string,
  channelName: string,
): Promise<DerivedChannelKeys> {
  const psk = hexToBytes(pskHex);
  if (!psk || psk.length !== 32) {
    throw new Error('PSK must be exactly 64 hex chars (256-bit)');
  }
  const encKey = await hkdfSha256_32(psk, channelName, 'meshdeck-enc-v1');
  const macKey = await hkdfSha256_32(psk, channelName, 'meshdeck-mac-v1');

  const nameBytes = enc.encode(channelName);
  const hashInput = new Uint8Array(nameBytes.length + psk.length);
  hashInput.set(nameBytes, 0);
  hashInput.set(psk, nameBytes.length);
  const digest = new Uint8Array(
    await globalThis.crypto.subtle.digest('SHA-256', hashInput.buffer),
  );
  const channelHash = digest[0] | (digest[1] << 8);
  return { encKey, macKey, channelHash };
}

function buildIv(
  originId: number,
  msgId: number,
  channelHash: number,
  msgType: number,
  isSos: boolean,
): Uint8Array {
  const iv = new Uint8Array(16);
  const dv = new DataView(iv.buffer);
  dv.setUint32(0, originId >>> 0, true);
  dv.setUint32(4, msgId >>> 0, true);
  dv.setUint16(8, channelHash & 0xffff, true);
  iv[10] = msgType & 0x03;
  iv[11] = isSos ? 1 : 0;
  return iv;
}

export async function encryptAndSignFrame(opts: {
  originId: number;
  destId: number;
  msgId: number;
  hopLimit: number;
  isSos: boolean;
  plaintext: string;
  pskHex: string;
  channelName: string;
}): Promise<EncryptedFrameResult> {
  const keys = await deriveChannelKeys(opts.pskHex, opts.channelName);
  const ptBytes = enc.encode(opts.plaintext);
  if (ptBytes.length > 200) {
    throw new Error('Plaintext exceeds 200-byte LoRa frame limit');
  }
  const msgType = opts.isSos ? 3 : 0;
  const wire = new Uint8Array(20 + ptBytes.length + 16);
  const dv = new DataView(wire.buffer);

  wire[0] = 0x4d; // 'M'
  wire[1] = (1 << 4) | (opts.isSos ? 0x08 : 0) | (msgType & 0x03);
  dv.setUint32(2, opts.originId >>> 0, true);
  dv.setUint32(6, opts.destId >>> 0, true);
  dv.setUint32(10, opts.msgId >>> 0, true);
  wire[14] = opts.hopLimit & 0x07;
  wire[15] = opts.hopLimit & 0x07;
  dv.setUint16(16, keys.channelHash, true);
  dv.setUint16(18, ptBytes.length, true);

  const iv = buildIv(opts.originId, opts.msgId, keys.channelHash, msgType, opts.isSos);
  const aesKey = await globalThis.crypto.subtle.importKey(
    'raw',
    keys.encKey.slice().buffer,
    { name: 'AES-CTR' },
    false,
    ['encrypt'],
  );
  const ctBuf = await globalThis.crypto.subtle.encrypt(
    { name: 'AES-CTR', counter: iv.slice().buffer, length: 32 },
    aesKey,
    ptBytes.slice().buffer,
  );
  const ctBytes = new Uint8Array(ctBuf);
  wire.set(ctBytes, 20);

  // HMAC over immutable header (excluding hop_limit byte 14) + ciphertext
  const macInput = new Uint8Array(19 + ctBytes.length);
  macInput.set(wire.subarray(0, 14), 0);
  macInput.set(wire.subarray(15, 20 + ctBytes.length), 14);
  const fullMac = await hmacSha256(keys.macKey, macInput);
  const tag = fullMac.subarray(0, 16);
  wire.set(tag, 20 + ctBytes.length);

  return {
    wire,
    headerHex: bytesToHex(wire.subarray(0, 20)),
    ciphertextHex: bytesToHex(ctBytes),
    tagHex: bytesToHex(tag),
    channelHash: keys.channelHash,
  };
}

export async function verifyAndDecryptFrame(
  wire: Uint8Array,
  pskHex: string,
  channelName: string,
): Promise<{ ok: boolean; plaintext?: string; error?: string; hopLimit?: number }> {
  if (wire.length < 36 || wire[0] !== 0x4d) {
    return { ok: false, error: 'Invalid magic or truncated frame' };
  }
  const keys = await deriveChannelKeys(pskHex, channelName);
  const dv = new DataView(wire.buffer, wire.byteOffset, wire.byteLength);
  const originId = dv.getUint32(2, true);
  const msgId = dv.getUint32(10, true);
  const hopLimit = wire[14];
  const channelHash = dv.getUint16(16, true);
  const payloadLen = dv.getUint16(18, true);

  if (channelHash !== keys.channelHash) {
    return { ok: false, error: 'Channel hash mismatch (wrong channel or key)' };
  }
  if (wire.length !== 20 + payloadLen + 16) {
    return { ok: false, error: 'Payload length mismatch' };
  }

  const macInput = new Uint8Array(19 + payloadLen);
  macInput.set(wire.subarray(0, 14), 0);
  macInput.set(wire.subarray(15, 20 + payloadLen), 14);
  const expectedTag = (await hmacSha256(keys.macKey, macInput)).subarray(0, 16);
  const actualTag = wire.subarray(20 + payloadLen, 36 + payloadLen);

  let diff = 0;
  for (let i = 0; i < 16; i++) diff |= expectedTag[i] ^ actualTag[i];
  if (diff !== 0) {
    return { ok: false, error: 'HMAC-SHA256 verification failed (tampered or wrong PSK)' };
  }

  const msgType = wire[1] & 0x03;
  const isSos = (wire[1] & 0x08) !== 0;
  const iv = buildIv(originId, msgId, channelHash, msgType, isSos);
  const aesKey = await globalThis.crypto.subtle.importKey(
    'raw',
    keys.encKey.slice().buffer,
    { name: 'AES-CTR' },
    false,
    ['decrypt'],
  );
  const ptBuf = await globalThis.crypto.subtle.decrypt(
    { name: 'AES-CTR', counter: iv.slice().buffer, length: 32 },
    aesKey,
    wire.slice(20, 20 + payloadLen).buffer,
  );
  return { ok: true, plaintext: dec.decode(ptBuf), hopLimit };
}

export function computeTimeOnAirMs(
  sf: number,
  bwKhz: number,
  cr: number,
  payloadBytes: number,
  preambleLen = 16,
): number {
  const bw = bwKhz * 1000;
  const tSym = Math.pow(2, sf) / bw;
  const lowDrOpt = tSym >= 0.016 ? 2 : 0;
  const tPreamble = (preambleLen + 4.25) * tSym;
  const num = 8 * payloadBytes - 4 * sf + 28 + 16;
  const den = 4 * (sf - lowDrOpt);
  const payloadSyms = 8 + Math.max(Math.ceil(num / den) * cr, 0);
  return Math.round((tPreamble + payloadSyms * tSym) * 1000 * 10) / 10;
}

export function estimateRxSensitivityDbm(sf: number, bwKhz: number): number {
  const snrLimit = [-7.5, -10.0, -12.5, -15.0, -17.5, -20.0][
    Math.max(0, Math.min(5, sf - 7))
  ];
  return Math.round((-174 + 10 * Math.log10(bwKhz * 1000) + 6 + snrLimit) * 10) / 10;
}

export function estimateStandbyDays(capacityMah = 3200, beaconIntervalS = 120): number {
  // Deep sleep + SX1262 RX duty cycle (0.95 mA) + periodic TX + light daily chat
  const txDuty = Math.min(0.05, 0.5 / Math.max(10, beaconIntervalS));
  const avgMa = 0.95 + txDuty * 125 + 0.015 * 42;
  return Math.round((capacityMah / avgMa / 24) * 10) / 10;
}
