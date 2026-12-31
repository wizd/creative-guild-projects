// BLE 协议编解码。与 firmware/lib/badge_core/src/protocol.{h,cpp} 对应，说明见 docs/PROTOCOL.md。
export const SERVICE = '7b1e0001-5a3c-4c8e-9d2f-1e6de9f71500';
export const COMMAND = '7b1e0002-5a3c-4c8e-9d2f-1e6de9f71500';
export const STATUS = '7b1e0003-5a3c-4c8e-9d2f-1e6de9f71500';
export const VERSION = 1;
export const PIXELS = 64;
export const TEXT_MAX = 64;
export const MODES = ['心跳', '彩虹', '贪吃蛇', '文字', '重力', '图片'];
export const MODE = { HEART: 0, RAINBOW: 1, SNAKE: 2, TEXT: 3, FLUID: 4, PICTURE: 5 };

const CHUNK = 16; // 每包 16 个像素（50 字节）

export const setMode = (m) => Uint8Array.of(0x01, m);
export const setBrightness = (level) => Uint8Array.of(0x02, level);

/** pixels：64 个 [r, g, b]，从左上角逐行排列。返回依次发送的数据包。 */
export function picture(pixels, save) {
  if (pixels.length !== PIXELS) throw new Error('图片必须是 64 个像素');
  const packets = [];
  for (let i = 0; i < PIXELS; i += CHUNK) {
    packets.push(Uint8Array.from([0x03, i, ...pixels.slice(i, i + CHUNK).flat()]));
  }
  packets.push(Uint8Array.of(0x04, save ? 1 : 0));
  return packets;
}

/** 徽章字库只有可打印 ASCII */
export const unsupportedChars = (s) => [...new Set([...s].filter((c) => c < ' ' || c > '~'))];

export function text(s, [r, g, b]) {
  if (!s || s.length > TEXT_MAX) throw new Error(`文字长度应为 1–${TEXT_MAX}`);
  if (unsupportedChars(s).length) throw new Error('含有徽章字库没有的字符');
  return Uint8Array.from([0x05, r, g, b, ...[...s].map((c) => c.charCodeAt(0))]);
}

/** @param {DataView} v */
export function parseStatus(v) {
  if (v.byteLength < 7) throw new Error('状态数据长度不对');
  return {
    version: v.getUint8(0),
    mode: v.getUint8(1),
    brightness: v.getUint8(2),
    battery: v.getUint8(3),
    millivolts: v.getUint16(4, true),
    dimmed: !!(v.getUint8(6) & 1),
    imuOk: !!(v.getUint8(6) & 2),
  };
}

export const hexToRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
export const rgbToHex = (c) => '#' + c.map((v) => v.toString(16).padStart(2, '0')).join('');
