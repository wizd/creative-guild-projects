// Byte-identical TypeScript implementation of firmware/components/streamkey_core/protocol.hpp
// Wire format: [0x53, 0x4B, VER(1B)=0x01, CMD(1B), SEQ(1B), LEN_LE(2B), PAYLOAD, CRC16_CCITT_LE(2B)]

import type { HotkeyBinding, MediaCommand } from '../types';

export const FRAME_MAGIC_0 = 0x53; // 'S'
export const FRAME_MAGIC_1 = 0x4b; // 'K'
export const PROTOCOL_VERSION = 0x01;

export const Command = {
  Ping: 0x01,
  SetIconRaw: 0x02,
  SetIconRle565: 0x03,
  SetKeyAction: 0x04,
  SetPage: 0x05,
  SetBrightness: 0x06,
  KeyEvent: 0x10,
  HostActionTrig: 0x11,
  Pong: 0x81,
  Ack: 0x82,
  Nack: 0x83,
} as const;

export type CommandCode = (typeof Command)[keyof typeof Command];

export function crc16Ccitt(data: Uint8Array, start = 0, end = data.length): number {
  let crc = 0xffff;
  for (let i = start; i < end; i++) {
    crc ^= data[i] << 8;
    for (let bit = 0; bit < 8; bit++) {
      if (crc & 0x8000) {
        crc = ((crc << 1) ^ 0x1021) & 0xffff;
      } else {
        crc = (crc << 1) & 0xffff;
      }
    }
  }
  return crc;
}

export function encodeFrame(cmd: CommandCode, seq: number, payload: Uint8Array): Uint8Array {
  const plen = payload.length;
  const out = new Uint8Array(7 + plen + 2);
  out[0] = FRAME_MAGIC_0;
  out[1] = FRAME_MAGIC_1;
  out[2] = PROTOCOL_VERSION;
  out[3] = cmd;
  out[4] = seq & 0xff;
  out[5] = plen & 0xff;
  out[6] = (plen >> 8) & 0xff;
  out.set(payload, 7);
  const crc = crc16Ccitt(out, 2, 7 + plen);
  out[7 + plen] = crc & 0xff;
  out[8 + plen] = (crc >> 8) & 0xff;
  return out;
}

export function rgbaToRgb565(r: number, g: number, b: number): number {
  return ((r & 0xf8) << 8) | ((g & 0xfc) << 3) | (b >> 3);
}

export function encodeRle565(pixels: Uint16Array): Uint8Array {
  const out: number[] = [];
  const n = pixels.length;
  let i = 0;
  while (i < n) {
    let run = 1;
    while (i + run < n && pixels[i + run] === pixels[i] && run < 128) {
      run++;
    }
    if (run >= 3) {
      out.push(0x80 | (run - 1));
      out.push(pixels[i] & 0xff, (pixels[i] >> 8) & 0xff);
      i += run;
    } else {
      const litStart = i;
      let litLen = 0;
      while (i < n && litLen < 128) {
        if (i + 2 < n && pixels[i] === pixels[i + 1] && pixels[i] === pixels[i + 2]) {
          break;
        }
        i++;
        litLen++;
      }
      if (litLen === 0) {
        litLen = 1;
        i++;
      }
      out.push(litLen - 1);
      for (let k = 0; k < litLen; k++) {
        const px = pixels[litStart + k];
        out.push(px & 0xff, (px >> 8) & 0xff);
      }
    }
  }
  return new Uint8Array(out);
}

export function decodeRle565(data: Uint8Array, expectedPixels: number): Uint16Array | null {
  const out = new Uint16Array(expectedPixels);
  let pos = 0;
  let dst = 0;
  while (pos < data.length) {
    const header = data[pos++];
    const count = (header & 0x7f) + 1;
    if (dst + count > expectedPixels) return null;
    if (header & 0x80) {
      if (pos + 2 > data.length) return null;
      const px = data[pos] | (data[pos + 1] << 8);
      pos += 2;
      out.fill(px, dst, dst + count);
      dst += count;
    } else {
      if (pos + count * 2 > data.length) return null;
      for (let k = 0; k < count; k++) {
        out[dst++] = data[pos] | (data[pos + 1] << 8);
        pos += 2;
      }
    }
  }
  return dst === expectedPixels ? out : null;
}

export function buildIconRleFrame(
  pageId: number,
  keyIdx: number,
  width: number,
  height: number,
  pixels: Uint16Array,
  seq: number,
): { frame: Uint8Array; rawBytes: number; compressedBytes: number; savingsPct: number } {
  const rle = encodeRle565(pixels);
  const payload = new Uint8Array(6 + rle.length);
  payload[0] = pageId & 0xff;
  payload[1] = keyIdx & 0xff;
  payload[2] = width & 0xff;
  payload[3] = (width >> 8) & 0xff;
  payload[4] = height & 0xff;
  payload[5] = (height >> 8) & 0xff;
  payload.set(rle, 6);
  const frame = encodeFrame(Command.SetIconRle565, seq, payload);
  const rawBytes = pixels.length * 2;
  const savingsPct = rawBytes > 0 ? Math.max(0, (1 - payload.length / rawBytes) * 100) : 0;
  return { frame, rawBytes, compressedBytes: payload.length, savingsPct };
}

export function bytesToHex(bytes: Uint8Array, maxBytes = 24): string {
  const slice = bytes.subarray(0, Math.min(bytes.length, maxBytes));
  const hex = Array.from(slice, (b) => b.toString(16).padStart(2, '0').toUpperCase()).join(' ');
  return bytes.length > maxBytes ? `${hex} … (+${bytes.length - maxBytes}B)` : hex;
}

export function hotkeyToHidReport(hk: HotkeyBinding): {
  modifiers: number;
  usage: number;
  label: string;
} {
  let modifiers = 0;
  const parts: string[] = [];
  if (hk.ctrl) {
    modifiers |= 0x01;
    parts.push('Ctrl');
  }
  if (hk.shift) {
    modifiers |= 0x02;
    parts.push('Shift');
  }
  if (hk.alt) {
    modifiers |= 0x04;
    parts.push('Alt');
  }
  if (hk.meta) {
    modifiers |= 0x08;
    parts.push('Super');
  }
  parts.push(hk.key);

  let usage = 0x00;
  const k = hk.key.toUpperCase();
  if (k.length === 1 && k >= 'A' && k <= 'Z') {
    usage = 0x04 + (k.charCodeAt(0) - 65);
  } else if (k.length === 1 && k >= '1' && k <= '9') {
    usage = 0x1e + (k.charCodeAt(0) - 49);
  } else if (k === '0') {
    usage = 0x27;
  } else {
    const map: Record<string, number> = {
      ENTER: 0x28,
      ESC: 0x29,
      BACKSPACE: 0x2a,
      TAB: 0x2b,
      SPACE: 0x2c,
      F1: 0x3a,
      F2: 0x3b,
      F3: 0x3c,
      F4: 0x3d,
      F5: 0x3e,
      F6: 0x3f,
      F7: 0x40,
      F8: 0x41,
      F9: 0x42,
      F10: 0x43,
      F11: 0x44,
      F12: 0x45,
      F13: 0x68,
      F14: 0x69,
      F15: 0x6a,
      F16: 0x6b,
    };
    usage = map[k] ?? 0x00;
  }
  return { modifiers, usage, label: parts.join('+') };
}

export const MEDIA_USAGE_MAP: Record<MediaCommand, { usage: number; label: string }> = {
  play_pause: { usage: 0x00cd, label: 'Play / Pause' },
  next_track: { usage: 0x00b5, label: 'Next Track' },
  prev_track: { usage: 0x00b6, label: 'Prev Track' },
  mute: { usage: 0x00e2, label: 'Audio Mute' },
  vol_up: { usage: 0x00e9, label: 'Volume Up' },
  vol_down: { usage: 0x00ea, label: 'Volume Down' },
};
