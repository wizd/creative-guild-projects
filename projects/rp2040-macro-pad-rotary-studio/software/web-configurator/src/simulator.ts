/**
 * Built-In Virtual MacroDeck RP2040 Device Simulator
 * Mirrors firmware/src/macrodeck_core.c command-for-command so users can test
 * remapping, encoders, OLED display, RGB lighting, and 64-byte WebHID packets
 * directly in the browser without physical hardware attached.
 */

import {
  Action,
  ActionType,
  Cmd,
  EncoderMap,
  LAYER_META,
  MACRO_MAX_LEN,
  MacroDeckProfile,
  ModMask,
  NUM_ENCODERS,
  NUM_KEYS,
  NUM_LAYERS,
  NUM_MACROS,
  PROTO_MAGIC_REQ,
  PROTO_MAGIC_RESP,
  PROTO_VERSION,
  RgbMode,
  Status,
  decodeFrame,
  encodeFrame,
} from "./protocol.js";

const enc = new TextEncoder();
const dec = new TextDecoder();

function actKey(mods: number, code: number): Action {
  return { type: ActionType.KEYCODE, mods, code, extra: 0 };
}
function actCons(usage: number): Action {
  return { type: ActionType.CONSUMER, mods: 0, code: usage & 0xff, extra: (usage >> 8) & 0xff };
}
function actMacro(slot: number): Action {
  return { type: ActionType.MACRO, mods: 0, code: slot, extra: 0 };
}
function actCycle(): Action {
  return { type: ActionType.LAYER_CYCLE, mods: 0, code: 0, extra: 0 };
}

export function createFactoryProfile(): MacroDeckProfile {
  const keys: Action[][] = [
    // L0: Video Edit
    [
      actKey(ModMask.LCTRL, 0x05),
      actKey(0, 0x19),
      actKey(0, 0x0c),
      actKey(0, 0x12),
      actKey(ModMask.LCTRL, 0x1d),
      actKey(ModMask.LCTRL | ModMask.LSHIFT, 0x1d),
      actKey(0, 0x0d),
      actKey(0, 0x0e),
      actKey(0, 0x0f),
      actKey(ModMask.LCTRL, 0x16),
      actKey(ModMask.LCTRL, 0x10),
      actCycle(),
    ],
    // L1: Code & Git
    [
      actKey(ModMask.LCTRL | ModMask.LSHIFT, 0x13),
      actKey(ModMask.LCTRL, 0x13),
      actKey(ModMask.LCTRL, 0x35),
      actKey(0, 0x3e),
      actKey(ModMask.LCTRL, 0x38),
      actKey(ModMask.LSHIFT | ModMask.LALT, 0x09),
      actMacro(0),
      actMacro(1),
      actMacro(2),
      actKey(ModMask.LCTRL, 0x06),
      actKey(ModMask.LCTRL, 0x19),
      actCycle(),
    ],
    // L2: AI Prompt Studio
    [
      actMacro(3),
      actMacro(4),
      actMacro(5),
      actMacro(6),
      actMacro(7),
      actMacro(8),
      actMacro(9),
      actMacro(10),
      actKey(ModMask.LCTRL, 0x04),
      actKey(ModMask.LCTRL, 0x06),
      actKey(0, 0x28),
      actCycle(),
    ],
    // L3: Media & Sys
    [
      actCons(0x00b6),
      actCons(0x00cd),
      actCons(0x00b5),
      actCons(0x00e2),
      actCons(0x0070),
      actCons(0x006f),
      actKey(ModMask.LGUI | ModMask.LSHIFT, 0x16),
      actKey(ModMask.LGUI, 0x0f),
      actKey(ModMask.LALT, 0x2b),
      actKey(ModMask.LCTRL | ModMask.LSHIFT, 0x29),
      actKey(ModMask.LGUI, 0x07),
      actCycle(),
    ],
  ];

  const encoders: EncoderMap[][] = [
    [
      { cw: actKey(0, 0x4f), ccw: actKey(0, 0x50), press: actKey(0, 0x2c) },
      { cw: actKey(ModMask.LCTRL, 0x2e), ccw: actKey(ModMask.LCTRL, 0x2d), press: actCons(0x00e2) },
    ],
    [
      { cw: actKey(ModMask.LCTRL, 0x4e), ccw: actKey(ModMask.LCTRL, 0x4b), press: actKey(ModMask.LCTRL, 0x1a) },
      { cw: actKey(ModMask.LCTRL, 0x2e), ccw: actKey(ModMask.LCTRL, 0x2d), press: actKey(ModMask.LCTRL, 0x27) },
    ],
    [
      { cw: actKey(0, 0x51), ccw: actKey(0, 0x52), press: actKey(0, 0x28) },
      { cw: actCons(0x00e9), ccw: actCons(0x00ea), press: actCons(0x00cd) },
    ],
    [
      { cw: actCons(0x00e9), ccw: actCons(0x00ea), press: actCons(0x00e2) },
      { cw: actCons(0x006f), ccw: actCons(0x0070), press: actCons(0x00cd) },
    ],
  ];

  const macros = Array.from({ length: NUM_MACROS }, () => "");
  macros[0] = "git status -sb\n";
  macros[1] = "git diff --stat\n";
  macros[2] = "pnpm test\n";
  macros[3] = "Explain this architecture concisely:";
  macros[4] = "Write deterministic unit tests for edge cases:";
  macros[5] = "Audit this diff for security & race bugs:";
  macros[6] = "Refactor for clarity without behavior change:";
  macros[7] = "Summarize git diff into bullet release notes:";
  macros[8] = "Draft concise PR title, summary & test plan:";
  macros[9] = "Profile hotspots and propose O(N) speedup:";
  macros[10] = "Translate technical README cleanly ZH <-> EN:";

  return {
    schema: "macrodeck.profile.v1",
    name: "MacroDeck Factory Studio",
    activeLayer: 0,
    keys,
    encoders,
    rgb: {
      mode: RgbMode.LAYER_ACCENT,
      brightness: 185,
      speed: 96,
      hue: 136,
      sat: 235,
      perKey: Array.from({ length: NUM_KEYS }, () => ({ ...LAYER_META[0].rgb })),
    },
    macros,
  };
}

export class VirtualMacroDeckDevice {
  private profile: MacroDeckProfile;
  public flashSaves = 0;

  constructor(initial?: MacroDeckProfile) {
    this.profile = initial ? structuredClone(initial) : createFactoryProfile();
  }

  public getSnapshot(): MacroDeckProfile {
    return structuredClone(this.profile);
  }

  public handlePacket(reqPkt: Uint8Array): Uint8Array {
    const req = decodeFrame(reqPkt);
    const makeResp = (cmd: number, seq: number, status: number, payload: Uint8Array = new Uint8Array(0)) =>
      encodeFrame({ magic: PROTO_MAGIC_RESP, version: PROTO_VERSION, cmd, seq, status, payload });

    if (!req || req.magic !== PROTO_MAGIC_REQ) {
      return makeResp(reqPkt[2] ?? 0, reqPkt[3] ?? 0, Status.ERR_CRC);
    }

    const p = req.payload;
    switch (req.cmd) {
      case Cmd.GET_INFO:
        return makeResp(
          req.cmd,
          req.seq,
          Status.OK,
          new Uint8Array([1, 0, 0, NUM_KEYS, NUM_ENCODERS, NUM_LAYERS, this.profile.activeLayer, 1]),
        );

      case Cmd.GET_KEYMAP: {
        if (p.length < 2) return makeResp(req.cmd, req.seq, Status.ERR_LEN);
        const [l, k] = [p[0], p[1]];
        if (l >= NUM_LAYERS || k >= NUM_KEYS) return makeResp(req.cmd, req.seq, Status.ERR_BOUNDS);
        const a = this.profile.keys[l][k];
        return makeResp(req.cmd, req.seq, Status.OK, new Uint8Array([l, k, a.type, a.mods, a.code, a.extra]));
      }

      case Cmd.SET_KEYMAP: {
        if (p.length < 6) return makeResp(req.cmd, req.seq, Status.ERR_LEN);
        const [l, k] = [p[0], p[1]];
        if (l >= NUM_LAYERS || k >= NUM_KEYS) return makeResp(req.cmd, req.seq, Status.ERR_BOUNDS);
        this.profile.keys[l][k] = { type: p[2], mods: p[3], code: p[4], extra: p[5] };
        return makeResp(req.cmd, req.seq, Status.OK, new Uint8Array([l, k]));
      }

      case Cmd.GET_ENCODER: {
        if (p.length < 2) return makeResp(req.cmd, req.seq, Status.ERR_LEN);
        const [l, e] = [p[0], p[1]];
        if (l >= NUM_LAYERS || e >= NUM_ENCODERS) return makeResp(req.cmd, req.seq, Status.ERR_BOUNDS);
        const m = this.profile.encoders[l][e];
        return makeResp(
          req.cmd,
          req.seq,
          Status.OK,
          new Uint8Array([
            l, e,
            m.cw.type, m.cw.mods, m.cw.code, m.cw.extra,
            m.ccw.type, m.ccw.mods, m.ccw.code, m.ccw.extra,
            m.press.type, m.press.mods, m.press.code, m.press.extra,
          ]),
        );
      }

      case Cmd.SET_ENCODER: {
        if (p.length < 14) return makeResp(req.cmd, req.seq, Status.ERR_LEN);
        const [l, e] = [p[0], p[1]];
        if (l >= NUM_LAYERS || e >= NUM_ENCODERS) return makeResp(req.cmd, req.seq, Status.ERR_BOUNDS);
        this.profile.encoders[l][e] = {
          cw: { type: p[2], mods: p[3], code: p[4], extra: p[5] },
          ccw: { type: p[6], mods: p[7], code: p[8], extra: p[9] },
          press: { type: p[10], mods: p[11], code: p[12], extra: p[13] },
        };
        return makeResp(req.cmd, req.seq, Status.OK, new Uint8Array([l, e]));
      }

      case Cmd.GET_RGB: {
        const out = new Uint8Array(5 + NUM_KEYS * 3);
        out[0] = this.profile.rgb.mode;
        out[1] = this.profile.rgb.brightness;
        out[2] = this.profile.rgb.speed;
        out[3] = this.profile.rgb.hue;
        out[4] = this.profile.rgb.sat;
        for (let i = 0; i < NUM_KEYS; i++) {
          const c = this.profile.rgb.perKey[i];
          out[5 + i * 3] = c.r;
          out[5 + i * 3 + 1] = c.g;
          out[5 + i * 3 + 2] = c.b;
        }
        return makeResp(req.cmd, req.seq, Status.OK, out);
      }

      case Cmd.SET_RGB: {
        if (p.length < 5 + NUM_KEYS * 3) return makeResp(req.cmd, req.seq, Status.ERR_LEN);
        if (p[0] > RgbMode.RAINBOW) return makeResp(req.cmd, req.seq, Status.ERR_BOUNDS);
        this.profile.rgb.mode = p[0];
        this.profile.rgb.brightness = p[1];
        this.profile.rgb.speed = p[2];
        this.profile.rgb.hue = p[3];
        this.profile.rgb.sat = p[4];
        for (let i = 0; i < NUM_KEYS; i++) {
          this.profile.rgb.perKey[i] = { r: p[5 + i * 3], g: p[5 + i * 3 + 1], b: p[5 + i * 3 + 2] };
        }
        return makeResp(req.cmd, req.seq, Status.OK);
      }

      case Cmd.GET_MACRO: {
        if (p.length < 1) return makeResp(req.cmd, req.seq, Status.ERR_LEN);
        const slot = p[0];
        if (slot >= NUM_MACROS) return makeResp(req.cmd, req.seq, Status.ERR_BOUNDS);
        const bytes = enc.encode(this.profile.macros[slot]).slice(0, MACRO_MAX_LEN);
        const out = new Uint8Array(2 + bytes.length);
        out[0] = slot;
        out[1] = bytes.length;
        out.set(bytes, 2);
        return makeResp(req.cmd, req.seq, Status.OK, out);
      }

      case Cmd.SET_MACRO: {
        if (p.length < 2) return makeResp(req.cmd, req.seq, Status.ERR_LEN);
        const [slot, len] = [p[0], p[1]];
        if (slot >= NUM_MACROS || len > MACRO_MAX_LEN) return makeResp(req.cmd, req.seq, Status.ERR_BOUNDS);
        if (p.length < 2 + len) return makeResp(req.cmd, req.seq, Status.ERR_LEN);
        this.profile.macros[slot] = dec.decode(p.slice(2, 2 + len));
        return makeResp(req.cmd, req.seq, Status.OK, new Uint8Array([slot, len]));
      }

      case Cmd.SET_LAYER: {
        if (p.length < 1) return makeResp(req.cmd, req.seq, Status.ERR_LEN);
        if (p[0] >= NUM_LAYERS) return makeResp(req.cmd, req.seq, Status.ERR_BOUNDS);
        this.profile.activeLayer = p[0];
        return makeResp(req.cmd, req.seq, Status.OK, new Uint8Array([this.profile.activeLayer]));
      }

      case Cmd.SAVE_FLASH: {
        this.flashSaves++;
        return makeResp(req.cmd, req.seq, Status.OK, new Uint8Array([0x4d, 0x44, 0x4b, this.flashSaves & 0xff]));
      }

      case Cmd.FACTORY_RESET: {
        this.profile = createFactoryProfile();
        return makeResp(req.cmd, req.seq, Status.OK, new Uint8Array([this.profile.activeLayer]));
      }

      default:
        return makeResp(req.cmd, req.seq, Status.ERR_CMD);
    }
  }
}
