import * as zlib from "zlib";

export const APWF_MAGIC = Buffer.from("APWF", "ascii");
export const APWF_VERSION = 1;
export const APWF_ENC_RAW = 0;
export const APWF_ENC_RLE = 1;
export const APWF_HEADER_BYTES = 24;
export const APWF_CRC_BYTES = 4;

export const APWF_FLAG_TRIGGERED = 1 << 0;
export const APWF_FLAG_SIMULATOR = 1 << 1;
export const APWF_FLAG_VREF_FAULT = 1 << 2;

export interface ApwfMeta {
  version: number;
  encoding: number;
  channelMask: number;
  flags: number;
  sampleRateHz: number;
  sampleCount: number;
  triggerIndex: number;
  vrefMv: number;
}

export interface ApwfFrame {
  meta: ApwfMeta;
  samples: Uint8Array;
}

export function crc32(buf: Uint8Array): number {
  return zlib.crc32(buf) >>> 0;
}

export function rleEncode(raw: Uint8Array): Uint8Array {
  const out: number[] = [];
  let i = 0;
  while (i < raw.length) {
    const val = raw[i];
    let run = 1;
    while (i + run < raw.length && raw[i + run] === val && run < 255) {
      run++;
    }
    out.push(run, val);
    i += run;
  }
  return Uint8Array.from(out);
}

export function rleDecode(rle: Uint8Array, expectedLen?: number): Uint8Array {
  if ((rle.length & 1) !== 0) {
    throw new Error("Invalid RLE payload length (must be even)");
  }
  let total = 0;
  for (let i = 0; i < rle.length; i += 2) {
    if (rle[i] === 0) throw new Error("Invalid RLE zero run length");
    total += rle[i];
  }
  if (expectedLen !== undefined && total !== expectedLen) {
    throw new Error(`RLE decoded length ${total} != expected ${expectedLen}`);
  }
  const out = new Uint8Array(total);
  let offset = 0;
  for (let i = 0; i < rle.length; i += 2) {
    const run = rle[i];
    const val = rle[i + 1];
    out.fill(val, offset, offset + run);
    offset += run;
  }
  return out;
}

export function packApwfFrame(
  meta: Omit<ApwfMeta, "version" | "encoding" | "sampleCount">,
  rawSamples: Uint8Array,
  preferRle = true
): Buffer {
  let encoding = APWF_ENC_RAW;
  let payload: Uint8Array = rawSamples;

  if (preferRle) {
    const compressed = rleEncode(rawSamples);
    if (compressed.length < rawSamples.length) {
      encoding = APWF_ENC_RLE;
      payload = compressed;
    }
  }

  const bodyLen = APWF_HEADER_BYTES + payload.length;
  const frame = Buffer.allocUnsafe(bodyLen + APWF_CRC_BYTES);
  APWF_MAGIC.copy(frame, 0);
  frame.writeUInt8(APWF_VERSION, 4);
  frame.writeUInt8(encoding, 5);
  frame.writeUInt8(meta.channelMask & 0xff, 6);
  frame.writeUInt8(meta.flags & 0xff, 7);
  frame.writeUInt32LE(meta.sampleRateHz >>> 0, 8);
  frame.writeUInt32LE(rawSamples.length >>> 0, 12);
  frame.writeUInt32LE(meta.triggerIndex >>> 0, 16);
  frame.writeUInt16LE(meta.vrefMv & 0xffff, 20);
  frame.writeUInt16LE(0, 22);
  Buffer.from(payload.buffer, payload.byteOffset, payload.byteLength).copy(frame, APWF_HEADER_BYTES);

  const checksum = crc32(frame.subarray(0, bodyLen));
  frame.writeUInt32LE(checksum, bodyLen);
  return frame;
}

export function unpackApwfFrame(frame: Uint8Array): ApwfFrame {
  const buf = Buffer.from(frame.buffer, frame.byteOffset, frame.byteLength);
  if (buf.length < APWF_HEADER_BYTES + APWF_CRC_BYTES) {
    throw new Error("APWF frame too short");
  }
  if (!buf.subarray(0, 4).equals(APWF_MAGIC)) {
    throw new Error("Invalid APWF magic header");
  }
  const version = buf.readUInt8(4);
  if (version !== APWF_VERSION) {
    throw new Error(`Unsupported APWF version ${version}`);
  }
  const bodyLen = buf.length - APWF_CRC_BYTES;
  const expectedCrc = buf.readUInt32LE(bodyLen);
  const actualCrc = crc32(buf.subarray(0, bodyLen));
  if (expectedCrc !== actualCrc) {
    throw new Error(`APWF CRC32 mismatch: expected 0x${expectedCrc.toString(16)}, got 0x${actualCrc.toString(16)}`);
  }

  const encoding = buf.readUInt8(5);
  const meta: ApwfMeta = {
    version,
    encoding,
    channelMask: buf.readUInt8(6),
    flags: buf.readUInt8(7),
    sampleRateHz: buf.readUInt32LE(8),
    sampleCount: buf.readUInt32LE(12),
    triggerIndex: buf.readUInt32LE(16),
    vrefMv: buf.readUInt16LE(20),
  };

  const payload = buf.subarray(APWF_HEADER_BYTES, bodyLen);
  let samples: Uint8Array;
  if (encoding === APWF_ENC_RAW) {
    if (payload.length !== meta.sampleCount) {
      throw new Error("APWF RAW payload length mismatch");
    }
    samples = new Uint8Array(payload);
  } else if (encoding === APWF_ENC_RLE) {
    samples = rleDecode(payload, meta.sampleCount);
  } else {
    throw new Error(`Unsupported APWF encoding ${encoding}`);
  }

  return { meta, samples };
}
