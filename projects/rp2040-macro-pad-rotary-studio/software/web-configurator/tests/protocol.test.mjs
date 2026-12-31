import test from "node:test";
import assert from "node:assert/strict";

import {
  ActionType,
  Cmd,
  ModMask,
  PROTO_MAGIC_REQ,
  PROTO_VERSION,
  RgbMode,
  Status,
  crc16Ccitt,
  decodeFrame,
  encodeFrame,
  validateProfileJson,
} from "../dist/js/protocol.js";
import { VirtualMacroDeckDevice, createFactoryProfile } from "../dist/js/simulator.js";
import { MacroDeckClient } from "../dist/js/webhid.js";

test("CRC-16/CCITT-FALSE matches C firmware canonical GET_INFO vector (0x9C68)", () => {
  const pkt = encodeFrame({
    magic: PROTO_MAGIC_REQ,
    version: PROTO_VERSION,
    cmd: Cmd.GET_INFO,
    seq: 0x2a,
    status: Status.OK,
    payload: new Uint8Array(0),
  });
  const crc = ((pkt[62] << 8) | pkt[63]) & 0xffff;
  assert.equal(crc, 0x9c68, `Expected C-firmware CRC 0x9C68, got 0x${crc.toString(16)}`);
  assert.equal(crc16Ccitt(pkt, 62), 0x9c68);
});

test("Simulator rejects corrupted CRC-16 packet with ERR_CRC", () => {
  const dev = new VirtualMacroDeckDevice();
  const pkt = encodeFrame({
    magic: PROTO_MAGIC_REQ,
    version: PROTO_VERSION,
    cmd: Cmd.GET_INFO,
    seq: 9,
    status: Status.OK,
    payload: new Uint8Array(0),
  });
  pkt[15] ^= 0xff;
  const resp = decodeFrame(dev.handlePacket(pkt));
  assert.ok(resp);
  assert.equal(resp.status, Status.ERR_CRC);
});

test("MacroDeckClient full round-trip: keymap, encoder, RGB, AI macro, layer, flash & reset", async () => {
  const client = new MacroDeckClient();
  const info = await client.getInfo();
  assert.equal(info.keyCount, 12);
  assert.equal(info.encoderCount, 2);
  assert.equal(info.layerCount, 4);

  // Remap L1 Key 5 -> Ctrl+Alt+T
  await client.setKeymap(1, 5, {
    type: ActionType.KEYCODE,
    mods: ModMask.LCTRL | ModMask.LALT,
    code: 0x17,
    extra: 0,
  });

  // Update AI Macro slot 12
  await client.setMacro(12, "Audit RP2040 DMA ring buffer:");

  // Switch RGB to Rainbow Wave
  const prof = await client.readFullProfile();
  assert.equal(prof.keys[1][5].code, 0x17);
  assert.equal(prof.macros[12], "Audit RP2040 DMA ring buffer:");

  prof.rgb.mode = RgbMode.RAINBOW;
  prof.rgb.brightness = 220;
  await client.setRgb(prof.rgb);
  await client.setLayer(2);
  const flashTag = await client.saveFlash();
  assert.equal(flashTag.length, 8);

  const prof2 = await client.readFullProfile();
  assert.equal(prof2.activeLayer, 2);
  assert.equal(prof2.rgb.mode, RgbMode.RAINBOW);
  assert.equal(prof2.rgb.brightness, 220);

  // Factory reset restores L0
  await client.factoryReset();
  const resetProf = await client.readFullProfile();
  assert.equal(resetProf.activeLayer, 0);
  assert.equal(resetProf.rgb.mode, RgbMode.LAYER_ACCENT);
});

test("Profile JSON validation accepts valid export and rejects malformed schema", () => {
  const valid = createFactoryProfile();
  assert.equal(validateProfileJson(structuredClone(valid)).keys.length, 4);
  assert.throws(() => validateProfileJson({ schema: "bad" }), /Unsupported profile schema/);
  assert.throws(() => validateProfileJson({ ...valid, keys: [] }), /4 layers/);
});
