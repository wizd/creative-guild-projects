/**
 * MacroDeck 64-Byte WebHID Binary Protocol & Schema (TypeScript)
 * Wire-identical to firmware/src/macrodeck_core.c
 */

export const USB_VID = 0x2e8a;
export const USB_PID = 0x4d44;
export const WEBHID_USAGE_PAGE = 0xff60;
export const WEBHID_USAGE = 0x61;

export const PKT_SIZE = 64;
export const PROTO_MAGIC_REQ = 0x4d; // 'M'
export const PROTO_MAGIC_RESP = 0x44; // 'D'
export const PROTO_VERSION = 0x01;
export const PROTO_MAX_PAYLOAD = 56;

export const NUM_KEYS = 12;
export const NUM_ENCODERS = 2;
export const NUM_LAYERS = 4;
export const NUM_MACROS = 16;
export const MACRO_MAX_LEN = 48;

export const ActionType = {
  NONE: 0,
  KEYCODE: 1,
  CONSUMER: 2,
  MACRO: 3,
  LAYER_SET: 4,
  LAYER_CYCLE: 5,
} as const;

export const ModMask = {
  LCTRL: 0x01,
  LSHIFT: 0x02,
  LALT: 0x04,
  LGUI: 0x08,
} as const;

export const RgbMode = {
  OFF: 0,
  STATIC: 1,
  LAYER_ACCENT: 2,
  BREATHING: 3,
  REACTIVE: 4,
  RAINBOW: 5,
} as const;

export const Cmd = {
  GET_INFO: 0x01,
  GET_KEYMAP: 0x02,
  SET_KEYMAP: 0x03,
  GET_ENCODER: 0x04,
  SET_ENCODER: 0x05,
  GET_RGB: 0x06,
  SET_RGB: 0x07,
  GET_MACRO: 0x08,
  SET_MACRO: 0x09,
  SET_LAYER: 0x0a,
  SAVE_FLASH: 0x0b,
  FACTORY_RESET: 0x0c,
} as const;

export const Status = {
  OK: 0x00,
  ERR_CRC: 0x01,
  ERR_CMD: 0x02,
  ERR_BOUNDS: 0x03,
  ERR_LEN: 0x04,
} as const;

export const CMD_NAMES: Record<number, string> = {
  [Cmd.GET_INFO]: "GET_INFO",
  [Cmd.GET_KEYMAP]: "GET_KEYMAP",
  [Cmd.SET_KEYMAP]: "SET_KEYMAP",
  [Cmd.GET_ENCODER]: "GET_ENCODER",
  [Cmd.SET_ENCODER]: "SET_ENCODER",
  [Cmd.GET_RGB]: "GET_RGB",
  [Cmd.SET_RGB]: "SET_RGB",
  [Cmd.GET_MACRO]: "GET_MACRO",
  [Cmd.SET_MACRO]: "SET_MACRO",
  [Cmd.SET_LAYER]: "SET_LAYER",
  [Cmd.SAVE_FLASH]: "SAVE_FLASH",
  [Cmd.FACTORY_RESET]: "FACTORY_RESET",
};

export interface Action {
  type: number;
  mods: number;
  code: number;
  extra: number;
}

export interface EncoderMap {
  cw: Action;
  ccw: Action;
  press: Action;
}

export interface RgbColor {
  r: number;
  g: number;
  b: number;
}

export interface RgbConfig {
  mode: number;
  brightness: number;
  speed: number;
  hue: number;
  sat: number;
  perKey: RgbColor[];
}

export interface DeviceInfo {
  fwMajor: number;
  fwMinor: number;
  fwPatch: number;
  keyCount: number;
  encoderCount: number;
  layerCount: number;
  activeLayer: number;
  hwRev: number;
}

export interface MacroDeckProfile {
  schema: "macrodeck.profile.v1";
  name: string;
  activeLayer: number;
  keys: Action[][];
  encoders: EncoderMap[][];
  rgb: RgbConfig;
  macros: string[];
}

export interface WebHidFrame {
  magic: number;
  version: number;
  cmd: number;
  seq: number;
  status: number;
  payload: Uint8Array;
}

export const LAYER_META = [
  { id: 0, short: "L0", name: "Video Edit", oled: "L0 VIDEO EDIT", accent: "#00D4FF", rgb: { r: 0, g: 212, b: 255 } },
  { id: 1, short: "L1", name: "Code & Git", oled: "L1 CODE & GIT", accent: "#4ADE80", rgb: { r: 74, g: 222, b: 128 } },
  { id: 2, short: "L2", name: "AI Studio", oled: "L2 AI STUDIO", accent: "#C084FC", rgb: { r: 192, g: 132, b: 252 } },
  { id: 3, short: "L3", name: "Media & Sys", oled: "L3 MEDIA/SYS", accent: "#FB923C", rgb: { r: 251, g: 146, b: 60 } },
];

export const HID_KEYCODES: Array<{ code: number; label: string }> = [
  { code: 0x04, label: "A" }, { code: 0x05, label: "B" }, { code: 0x06, label: "C" },
  { code: 0x07, label: "D" }, { code: 0x08, label: "E" }, { code: 0x09, label: "F" },
  { code: 0x0a, label: "G" }, { code: 0x0b, label: "H" }, { code: 0x0c, label: "I" },
  { code: 0x0d, label: "J" }, { code: 0x0e, label: "K" }, { code: 0x0f, label: "L" },
  { code: 0x10, label: "M" }, { code: 0x11, label: "N" }, { code: 0x12, label: "O" },
  { code: 0x13, label: "P" }, { code: 0x14, label: "Q" }, { code: 0x15, label: "R" },
  { code: 0x16, label: "S" }, { code: 0x17, label: "T" }, { code: 0x18, label: "U" },
  { code: 0x19, label: "V" }, { code: 0x1a, label: "W" }, { code: 0x1b, label: "X" },
  { code: 0x1c, label: "Y" }, { code: 0x1d, label: "Z" },
  { code: 0x27, label: "0" }, { code: 0x28, label: "Enter" }, { code: 0x29, label: "Esc" },
  { code: 0x2b, label: "Tab" }, { code: 0x2c, label: "Space" }, { code: 0x2d, label: "-" },
  { code: 0x2e, label: "=" }, { code: 0x35, label: "`" }, { code: 0x38, label: "/" },
  { code: 0x3e, label: "F5" }, { code: 0x4b, label: "PgUp" }, { code: 0x4e, label: "PgDn" },
  { code: 0x4f, label: "Right" }, { code: 0x50, label: "Left" }, { code: 0x51, label: "Down" },
  { code: 0x52, label: "Up" },
];

export const CONSUMER_USAGES: Array<{ usage: number; label: string }> = [
  { usage: 0x00cd, label: "Play / Pause" },
  { usage: 0x00b5, label: "Next Track" },
  { usage: 0x00b6, label: "Prev Track" },
  { usage: 0x00e2, label: "Mute" },
  { usage: 0x00e9, label: "Vol +" },
  { usage: 0x00ea, label: "Vol -" },
  { usage: 0x006f, label: "Bright +" },
  { usage: 0x0070, label: "Bright -" },
];

/** CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF) matching firmware/src/macrodeck_core.c */
export function crc16Ccitt(data: Uint8Array, len = data.length): number {
  let crc = 0xffff;
  for (let i = 0; i < len; i++) {
    crc ^= (data[i] & 0xff) << 8;
    for (let b = 0; b < 8; b++) {
      if (crc & 0x8000) {
        crc = ((crc << 1) ^ 0x1021) & 0xffff;
      } else {
        crc = (crc << 1) & 0xffff;
      }
    }
  }
  return crc;
}

export function encodeFrame(frame: WebHidFrame): Uint8Array {
  if (frame.payload.length > PROTO_MAX_PAYLOAD) {
    throw new RangeError(`Payload exceeds ${PROTO_MAX_PAYLOAD} bytes`);
  }
  const pkt = new Uint8Array(PKT_SIZE);
  pkt[0] = frame.magic & 0xff;
  pkt[1] = frame.version & 0xff;
  pkt[2] = frame.cmd & 0xff;
  pkt[3] = frame.seq & 0xff;
  pkt[4] = frame.status & 0xff;
  pkt[5] = frame.payload.length & 0xff;
  pkt.set(frame.payload, 6);
  const crc = crc16Ccitt(pkt, PKT_SIZE - 2);
  pkt[62] = (crc >> 8) & 0xff;
  pkt[63] = crc & 0xff;
  return pkt;
}

export function decodeFrame(pkt: Uint8Array): WebHidFrame | null {
  if (pkt.length !== PKT_SIZE) return null;
  const expected = ((pkt[62] << 8) | pkt[63]) & 0xffff;
  const actual = crc16Ccitt(pkt, PKT_SIZE - 2);
  if (expected !== actual) return null;
  if (pkt[1] !== PROTO_VERSION || pkt[5] > PROTO_MAX_PAYLOAD) return null;
  return {
    magic: pkt[0],
    version: pkt[1],
    cmd: pkt[2],
    seq: pkt[3],
    status: pkt[4],
    payload: pkt.slice(6, 6 + pkt[5]),
  };
}

export function formatActionShort(action: Action, macros: string[]): string {
  switch (action.type) {
    case ActionType.NONE:
      return "UNBOUND";
    case ActionType.KEYCODE: {
      const parts: string[] = [];
      if (action.mods & ModMask.LCTRL) parts.push("Ctrl");
      if (action.mods & ModMask.LSHIFT) parts.push("Shf");
      if (action.mods & ModMask.LALT) parts.push("Alt");
      if (action.mods & ModMask.LGUI) parts.push("Win");
      const key = HID_KEYCODES.find((k) => k.code === action.code)?.label ?? `0x${action.code.toString(16).toUpperCase()}`;
      parts.push(key);
      return parts.join("+");
    }
    case ActionType.CONSUMER: {
      const usage = action.code | (action.extra << 8);
      return CONSUMER_USAGES.find((c) => c.usage === usage)?.label ?? `Media 0x${usage.toString(16)}`;
    }
    case ActionType.MACRO: {
      const txt = macros[action.code] ?? "";
      const clean = txt.replace(/\s+/g, " ").trim();
      return clean ? `M${action.code}: ${clean.slice(0, 12)}` : `Macro #${action.code}`;
    }
    case ActionType.LAYER_SET:
      return `Layer ${action.code}`;
    case ActionType.LAYER_CYCLE:
      return "Layer ↻";
    default:
      return "CUSTOM";
  }
}

export function bytesToHex(pkt: Uint8Array, limit = 16): string {
  return Array.from(pkt.slice(0, limit))
    .map((b) => b.toString(16).padStart(2, "0").toUpperCase())
    .join(" ");
}

export function validateProfileJson(raw: unknown): MacroDeckProfile {
  if (!raw || typeof raw !== "object") throw new Error("Invalid JSON root");
  const obj = raw as Record<string, unknown>;
  if (obj.schema !== "macrodeck.profile.v1") throw new Error("Unsupported profile schema");
  if (!Array.isArray(obj.keys) || obj.keys.length !== NUM_LAYERS) throw new Error("Profile keys must have 4 layers");
  for (const layer of obj.keys) {
    if (!Array.isArray(layer) || layer.length !== NUM_KEYS) throw new Error("Each layer must have 12 keys");
  }
  if (!Array.isArray(obj.encoders) || obj.encoders.length !== NUM_LAYERS) throw new Error("Profile encoders invalid");
  if (!Array.isArray(obj.macros) || obj.macros.length !== NUM_MACROS) throw new Error("Profile macros must have 16 slots");
  const rgb = obj.rgb as RgbConfig | undefined;
  if (!rgb || !Array.isArray(rgb.perKey) || rgb.perKey.length !== NUM_KEYS) throw new Error("Profile rgb.perKey invalid");
  return obj as unknown as MacroDeckProfile;
}
