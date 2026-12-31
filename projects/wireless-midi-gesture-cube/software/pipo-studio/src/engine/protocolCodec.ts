export function toHex(bytes: Uint8Array): string {
  return Array.from(bytes)
    .map((b) => b.toString(16).toUpperCase().padStart(2, '0'))
    .join(' ');
}

export function encodeBleMidiCc(
  channel1Based: number,
  cc: number,
  value: number,
  timestampMs: number,
): Uint8Array {
  const ts13 = Math.floor(timestampMs) & 0x1fff;
  const header = 0x80 | ((ts13 >> 7) & 0x3f);
  const tsLow = 0x80 | (ts13 & 0x7f);
  const status = 0xb0 | ((channel1Based - 1) & 0x0f);
  return new Uint8Array([header, tsLow, status, cc & 0x7f, value & 0x7f]);
}

export function encodeBleMidiNote(
  channel1Based: number,
  note: number,
  velocity: number,
  isOn: boolean,
  timestampMs: number,
): Uint8Array {
  const ts13 = Math.floor(timestampMs) & 0x1fff;
  const header = 0x80 | ((ts13 >> 7) & 0x3f);
  const tsLow = 0x80 | (ts13 & 0x7f);
  const status = (isOn ? 0x90 : 0x80) | ((channel1Based - 1) & 0x0f);
  return new Uint8Array([header, tsLow, status, note & 0x7f, velocity & 0x7f]);
}

export function encodeUsbMidiCc(
  channel1Based: number,
  cc: number,
  value: number,
  cable = 0,
): Uint8Array {
  const status = 0xb0 | ((channel1Based - 1) & 0x0f);
  const header = ((cable & 0x0f) << 4) | 0x0b;
  return new Uint8Array([header, status, cc & 0x7f, value & 0x7f]);
}

function encodeOscString(str: string): Uint8Array {
  const encoder = new TextEncoder();
  const raw = encoder.encode(str);
  const paddedLen = Math.ceil((raw.length + 1) / 4) * 4;
  const out = new Uint8Array(paddedLen);
  out.set(raw);
  return out;
}

export function encodeOscFloatMessage(address: string, value: number): Uint8Array {
  const addrBytes = encodeOscString(address.startsWith('/') ? address : `/${address}`);
  const tagBytes = encodeOscString(',f');
  const floatBuf = new ArrayBuffer(4);
  new DataView(floatBuf).setFloat32(0, value, false);
  const floatBytes = new Uint8Array(floatBuf);

  const out = new Uint8Array(addrBytes.length + tagBytes.length + 4);
  out.set(addrBytes, 0);
  out.set(tagBytes, addrBytes.length);
  out.set(floatBytes, addrBytes.length + tagBytes.length);
  return out;
}
