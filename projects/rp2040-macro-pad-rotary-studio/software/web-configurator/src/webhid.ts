/**
 * Unified WebHID & Virtual Simulator Transport Client
 */

import {
  Action,
  CMD_NAMES,
  Cmd,
  DeviceInfo,
  EncoderMap,
  MACRO_MAX_LEN,
  MacroDeckProfile,
  NUM_ENCODERS,
  NUM_KEYS,
  NUM_LAYERS,
  NUM_MACROS,
  PROTO_MAGIC_REQ,
  PROTO_VERSION,
  RgbConfig,
  Status,
  USB_PID,
  USB_VID,
  WEBHID_USAGE,
  WEBHID_USAGE_PAGE,
  bytesToHex,
  decodeFrame,
  encodeFrame,
} from "./protocol.js";
import { VirtualMacroDeckDevice } from "./simulator.js";

export interface PacketLogEntry {
  ts: string;
  dir: "TX" | "RX";
  cmdName: string;
  seq: number;
  status: number;
  hex: string;
  crcHex: string;
}

interface BrowserHidDevice {
  opened: boolean;
  productName: string;
  open(): Promise<void>;
  close(): Promise<void>;
  sendReport(reportId: number, data: BufferSource): Promise<void>;
  addEventListener(type: string, listener: (evt: { data: DataView }) => void): void;
  removeEventListener(type: string, listener: (evt: { data: DataView }) => void): void;
}

interface NavigatorWithHid {
  hid?: {
    requestDevice(opts: {
      filters: Array<{ vendorId: number; productId: number; usagePage: number; usage: number }>;
    }): Promise<BrowserHidDevice[]>;
  };
}

const textEnc = new TextEncoder();
const textDec = new TextDecoder();

export class MacroDeckClient {
  public mode: "simulator" | "webhid" = "simulator";
  public deviceName = "Virtual MacroDeck RP2040";
  private sim = new VirtualMacroDeckDevice();
  private hidDev: BrowserHidDevice | null = null;
  private seq = 1;
  private onLog?: (entry: PacketLogEntry) => void;

  constructor(onLog?: (entry: PacketLogEntry) => void) {
    this.onLog = onLog;
  }

  public static isWebHidSupported(): boolean {
    return typeof navigator !== "undefined" && Boolean((navigator as unknown as NavigatorWithHid).hid);
  }

  public async connectHardware(): Promise<string> {
    const nav = navigator as unknown as NavigatorWithHid;
    if (!nav.hid) {
      throw new Error("WebHID API requires Chrome / Edge (HTTPS or localhost). Virtual Simulator remains active.");
    }
    const devs = await nav.hid.requestDevice({
      filters: [{ vendorId: USB_VID, productId: USB_PID, usagePage: WEBHID_USAGE_PAGE, usage: WEBHID_USAGE }],
    });
    if (!devs.length) throw new Error("No MacroDeck hardware selected.");
    const dev = devs[0];
    if (!dev.opened) await dev.open();
    this.hidDev = dev;
    this.mode = "webhid";
    this.deviceName = dev.productName || "MacroDeck RP2040 (USB WebHID)";
    return this.deviceName;
  }

  public async switchToSimulator(): Promise<void> {
    if (this.hidDev?.opened) {
      await this.hidDev.close().catch(() => undefined);
    }
    this.hidDev = null;
    this.mode = "simulator";
    this.deviceName = "Virtual MacroDeck RP2040";
  }

  private emitLog(dir: "TX" | "RX", pkt: Uint8Array): void {
    if (!this.onLog) return;
    const now = new Date();
    const ts = now.toTimeString().slice(0, 8);
    const crc = ((pkt[62] << 8) | pkt[63]).toString(16).padStart(4, "0").toUpperCase();
    this.onLog({
      ts,
      dir,
      cmdName: CMD_NAMES[pkt[2]] ?? `0x${pkt[2].toString(16)}`,
      seq: pkt[3],
      status: pkt[4],
      hex: bytesToHex(pkt, 18),
      crcHex: `0x${crc}`,
    });
  }

  public async transact(cmd: number, payload: Uint8Array = new Uint8Array(0)): Promise<Uint8Array> {
    const seq = this.seq++ & 0xff;
    const reqPkt = encodeFrame({
      magic: PROTO_MAGIC_REQ,
      version: PROTO_VERSION,
      cmd,
      seq,
      status: Status.OK,
      payload,
    });
    this.emitLog("TX", reqPkt);

    let respPkt: Uint8Array;
    if (this.mode === "webhid" && this.hidDev) {
      respPkt = await this.transactHid(reqPkt);
    } else {
      respPkt = this.sim.handlePacket(reqPkt);
    }
    this.emitLog("RX", respPkt);

    const frame = decodeFrame(respPkt);
    if (!frame) throw new Error("CRC-16 verification failed on device response");
    if (frame.status !== Status.OK) {
      throw new Error(`Device error status=0x${frame.status.toString(16)} for ${CMD_NAMES[cmd] ?? cmd}`);
    }
    return frame.payload;
  }

  private transactHid(reqPkt: Uint8Array): Promise<Uint8Array> {
    const dev = this.hidDev!;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        dev.removeEventListener("inputreport", handler);
        reject(new Error("WebHID response timeout (1500ms)"));
      }, 1500);
      const handler = (evt: { data: DataView }) => {
        const bytes = new Uint8Array(evt.data.buffer, evt.data.byteOffset, evt.data.byteLength);
        if (bytes.length === 64 && bytes[3] === reqPkt[3]) {
          clearTimeout(timer);
          dev.removeEventListener("inputreport", handler);
          resolve(new Uint8Array(bytes));
        }
      };
      dev.addEventListener("inputreport", handler);
      dev.sendReport(0, reqPkt).catch((err) => {
        clearTimeout(timer);
        dev.removeEventListener("inputreport", handler);
        reject(err);
      });
    });
  }

  public async getInfo(): Promise<DeviceInfo> {
    const p = await this.transact(Cmd.GET_INFO);
    return {
      fwMajor: p[0],
      fwMinor: p[1],
      fwPatch: p[2],
      keyCount: p[3],
      encoderCount: p[4],
      layerCount: p[5],
      activeLayer: p[6],
      hwRev: p[7],
    };
  }

  public async readFullProfile(): Promise<MacroDeckProfile> {
    const info = await this.getInfo();
    const keys: Action[][] = [];
    for (let l = 0; l < NUM_LAYERS; l++) {
      const row: Action[] = [];
      for (let k = 0; k < NUM_KEYS; k++) {
        const p = await this.transact(Cmd.GET_KEYMAP, new Uint8Array([l, k]));
        row.push({ type: p[2], mods: p[3], code: p[4], extra: p[5] });
      }
      keys.push(row);
    }
    const encoders: EncoderMap[][] = [];
    for (let l = 0; l < NUM_LAYERS; l++) {
      const row: EncoderMap[] = [];
      for (let e = 0; e < NUM_ENCODERS; e++) {
        const p = await this.transact(Cmd.GET_ENCODER, new Uint8Array([l, e]));
        row.push({
          cw: { type: p[2], mods: p[3], code: p[4], extra: p[5] },
          ccw: { type: p[6], mods: p[7], code: p[8], extra: p[9] },
          press: { type: p[10], mods: p[11], code: p[12], extra: p[13] },
        });
      }
      encoders.push(row);
    }
    const rp = await this.transact(Cmd.GET_RGB);
    const rgb: RgbConfig = {
      mode: rp[0],
      brightness: rp[1],
      speed: rp[2],
      hue: rp[3],
      sat: rp[4],
      perKey: Array.from({ length: NUM_KEYS }, (_, i) => ({
        r: rp[5 + i * 3],
        g: rp[5 + i * 3 + 1],
        b: rp[5 + i * 3 + 2],
      })),
    };
    const macros: string[] = [];
    for (let m = 0; m < NUM_MACROS; m++) {
      const mp = await this.transact(Cmd.GET_MACRO, new Uint8Array([m]));
      const len = mp[1];
      macros.push(textDec.decode(mp.slice(2, 2 + len)));
    }
    return {
      schema: "macrodeck.profile.v1",
      name: "MacroDeck Studio Profile",
      activeLayer: info.activeLayer,
      keys,
      encoders,
      rgb,
      macros,
    };
  }

  public async setLayer(layer: number): Promise<void> {
    await this.transact(Cmd.SET_LAYER, new Uint8Array([layer]));
  }

  public async setKeymap(layer: number, keyIdx: number, action: Action): Promise<void> {
    await this.transact(
      Cmd.SET_KEYMAP,
      new Uint8Array([layer, keyIdx, action.type, action.mods, action.code, action.extra]),
    );
  }

  public async setEncoder(layer: number, encIdx: number, map: EncoderMap): Promise<void> {
    await this.transact(
      Cmd.SET_ENCODER,
      new Uint8Array([
        layer, encIdx,
        map.cw.type, map.cw.mods, map.cw.code, map.cw.extra,
        map.ccw.type, map.ccw.mods, map.ccw.code, map.ccw.extra,
        map.press.type, map.press.mods, map.press.code, map.press.extra,
      ]),
    );
  }

  public async setRgb(rgb: RgbConfig): Promise<void> {
    const buf = new Uint8Array(5 + NUM_KEYS * 3);
    buf[0] = rgb.mode;
    buf[1] = rgb.brightness;
    buf[2] = rgb.speed;
    buf[3] = rgb.hue;
    buf[4] = rgb.sat;
    for (let i = 0; i < NUM_KEYS; i++) {
      buf[5 + i * 3] = rgb.perKey[i].r;
      buf[5 + i * 3 + 1] = rgb.perKey[i].g;
      buf[5 + i * 3 + 2] = rgb.perKey[i].b;
    }
    await this.transact(Cmd.SET_RGB, buf);
  }

  public async setMacro(slot: number, text: string): Promise<void> {
    const bytes = textEnc.encode(text).slice(0, MACRO_MAX_LEN);
    const buf = new Uint8Array(2 + bytes.length);
    buf[0] = slot;
    buf[1] = bytes.length;
    buf.set(bytes, 2);
    await this.transact(Cmd.SET_MACRO, buf);
  }

  public async saveFlash(): Promise<string> {
    const p = await this.transact(Cmd.SAVE_FLASH);
    return Array.from(p).map((b) => b.toString(16).padStart(2, "0").toUpperCase()).join("");
  }

  public async factoryReset(): Promise<void> {
    await this.transact(Cmd.FACTORY_RESET);
  }

  public async uploadFullProfile(profile: MacroDeckProfile): Promise<void> {
    for (let l = 0; l < NUM_LAYERS; l++) {
      for (let k = 0; k < NUM_KEYS; k++) {
        await this.setKeymap(l, k, profile.keys[l][k]);
      }
      for (let e = 0; e < NUM_ENCODERS; e++) {
        await this.setEncoder(l, e, profile.encoders[l][e]);
      }
    }
    for (let m = 0; m < NUM_MACROS; m++) {
      await this.setMacro(m, profile.macros[m] ?? "");
    }
    await this.setRgb(profile.rgb);
    await this.setLayer(profile.activeLayer);
  }
}
