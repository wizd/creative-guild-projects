import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { packApwfFrame, unpackApwfFrame, rleEncode, rleDecode, crc32 } = require("../dist/protocol.js");
const { generateSimulatedCapture, handleSimulatorUartCommand } = require("../dist/sim-engine.js");
const { decodeI2c } = require("../dist/decoders/i2c.js");
const { decodeUartPair } = require("../dist/decoders/uart.js");
const { decodeSpi } = require("../dist/decoders/spi.js");
const { exportVcd, exportSigrokSr } = require("../dist/exporters.js");

describe("APWF Binary Protocol & RLE", () => {
  it("matches IEEE 802.3 CRC32 test vector and roundtrips RLE frames", () => {
    assert.equal(crc32(Buffer.from("123456789")), 0xcbf43926);

    const raw = new Uint8Array(1024);
    raw.fill(0xaa, 0, 400);
    raw.fill(0x55, 400, 700);
    for (let i = 700; i < 1024; i++) raw[i] = i & 0xff;

    const rle = rleEncode(raw);
    assert.ok(rle.length < raw.length, "RLE should compress repeated runs");
    assert.deepEqual(rleDecode(rle, raw.length), raw);

    const frame = packApwfFrame(
      { channelMask: 0xff, flags: 3, sampleRateHz: 4000000, triggerIndex: 120, vrefMv: 3310 },
      raw,
      true
    );
    const decoded = unpackApwfFrame(frame);
    assert.equal(decoded.meta.sampleRateHz, 4000000);
    assert.equal(decoded.meta.triggerIndex, 120);
    assert.equal(decoded.meta.vrefMv, 3310);
    assert.deepEqual(decoded.samples, raw);

    // Tamper 1 bit -> must reject
    frame[28] ^= 0x01;
    assert.throws(() => unpackApwfFrame(frame), /CRC32 mismatch/);
  });
});

describe("Protocol Decoders (I2C / UART / SPI)", () => {
  it("simultaneously decodes I2C, UART, and SPI in mixed bench capture", () => {
    const cap = generateSimulatedCapture({ scenario: "mixed", sampleRateHz: 4000000, depth: 8192 });

    // I2C assertions: BME280 0x76 W -> 0xD0 -> Sr -> 0x76 R -> 0x60 NACK
    const i2c = decodeI2c(cap.samples, cap.sampleRateHz, { sdaCh: 0, sclCh: 1 });
    assert.ok(i2c.some((e) => e.kind === "START"), "I2C START detected");
    assert.ok(i2c.some((e) => e.label === "0x76 W ACK"), "I2C 0x76 Write ACK detected");
    assert.ok(i2c.some((e) => e.label === "0xD0 ACK"), "I2C BME280 ID register 0xD0 detected");
    assert.ok(i2c.some((e) => e.label === "0x76 R ACK"), "I2C 0x76 Read ACK detected");
    assert.ok(i2c.some((e) => e.label === "0x60 NACK"), "I2C BME280 Chip ID 0x60 detected");
    assert.ok(i2c.some((e) => e.kind === "STOP"), "I2C STOP detected");

    // UART assertions: TX "AT+ID?\r\n" & RX "OK:AP2\r\n"
    const uart = decodeUartPair(cap.samples, cap.sampleRateHz, 115200, 2, 3);
    const txStr = uart.filter((e) => e.channel.includes("TX")).map((e) => e.ascii).join("");
    const rxStr = uart.filter((e) => e.channel.includes("RX")).map((e) => e.ascii).join("");
    assert.ok(txStr.includes("AT+ID?"), `Expected UART TX to contain AT+ID?, got: ${txStr}`);
    assert.ok(rxStr.includes("OK:AP2"), `Expected UART RX to contain OK:AP2, got: ${rxStr}`);
    assert.equal(uart.filter((e) => e.status === "error").length, 0, "Zero UART framing errors");

    // SPI assertions: W25Q64 JEDEC 0x9F -> 0xEF 0x40 0x17
    const spi = decodeSpi(cap.samples, cap.sampleRateHz);
    const mosiHex = spi.map((e) => e.hex.split("/")[0]);
    const misoHex = spi.map((e) => e.hex.split("/")[1]);
    assert.equal(mosiHex[0], "0x9F");
    assert.deepEqual(misoHex.slice(1, 4), ["0xEF", "0x40", "0x17"]);
  });

  it("handles simulator UART interactive commands", () => {
    assert.match(handleSimulatorUartCommand("vref", 3310), /3310mV/);
    assert.match(handleSimulatorUartCommand("i2c scan", 3310), /0x76/);
    assert.match(handleSimulatorUartCommand("spi id", 3310), /W25Q64/);
  });
});

describe("Waveform Exporters (.vcd & .sr)", () => {
  it("exports valid IEEE 1364 .vcd and sigrok/PulseView .sr ZIP archives", () => {
    const cap = generateSimulatedCapture({ scenario: "mixed", sampleRateHz: 4000000, depth: 2048 });
    const vcd = exportVcd(cap.samples, cap.sampleRateHz);
    assert.match(vcd, /\$timescale\n\s+250ns/);
    assert.match(vcd, /\$var wire 1 ! CH0_SWDIO \$end/);
    assert.match(vcd, /\$dumpvars/);
    assert.match(vcd, /#2048/);

    const sr = exportSigrokSr(cap.samples, cap.sampleRateHz);
    // ZIP Local File Header PK\x03\x04 & End of Central Directory PK\x05\x06
    assert.equal(sr.readUInt32LE(0), 0x04034b50);
    assert.ok(sr.includes(Buffer.from("metadata")), ".sr archive contains metadata");
    assert.ok(sr.includes(Buffer.from("logic-1-1")), ".sr archive contains logic-1-1");
    assert.ok(sr.includes(Buffer.from("samplerate=4 MHz")), ".sr metadata has samplerate");
    assert.equal(sr.readUInt32LE(sr.length - 22), 0x06054b50);
  });
});
