export type SimScenario = "mixed" | "i2c_bme280" | "spi_flash" | "uart_console" | "swd_jtag";
export type TriggerEdge = "rising" | "falling" | "any" | "none";

export interface CaptureRequest {
  scenario: SimScenario;
  sampleRateHz: number;
  depth: number;
  triggerChannel: number;
  triggerEdge: TriggerEdge;
  vrefMv: number;
  uartBaud: number;
}

export interface CaptureResult {
  samples: Uint8Array;
  sampleRateHz: number;
  triggerIndex: number;
  triggered: boolean;
  vrefMv: number;
  scenario: SimScenario;
  uartBaud: number;
  serialTranscript: string[];
}

function setBitRange(buf: Uint8Array, ch: number, start: number, end: number, val: number): void {
  const mask = 1 << ch;
  const s = Math.max(0, start);
  const e = Math.min(buf.length, end);
  if (val) {
    for (let i = s; i < e; i++) buf[i] |= mask;
  } else {
    const inv = ~mask & 0xff;
    for (let i = s; i < e; i++) buf[i] &= inv;
  }
}

/** Synthesize bit-accurate I2C transaction on (sdaCh, sclCh). */
function renderI2c(
  buf: Uint8Array,
  sampleRateHz: number,
  sdaCh: number,
  sclCh: number,
  startIdx: number,
  i2cHz: number,
  ops: Array<{ type: "START" | "REP_START" | "STOP" } | { type: "BYTE"; byte: number; ack: boolean }>
): number {
  const q = Math.max(2, Math.round(sampleRateHz / (i2cHz * 4))); // quarter clock period
  let t = startIdx;

  // Idle high before start
  setBitRange(buf, sdaCh, 0, t, 1);
  setBitRange(buf, sclCh, 0, t, 1);

  for (const op of ops) {
    if (op.type === "START") {
      setBitRange(buf, sdaCh, t, t + q, 1);
      setBitRange(buf, sclCh, t, t + 2 * q, 1);
      setBitRange(buf, sdaCh, t + q, t + 3 * q, 0);
      setBitRange(buf, sclCh, t + 2 * q, t + 3 * q, 0);
      t += 3 * q;
    } else if (op.type === "REP_START") {
      setBitRange(buf, sdaCh, t, t + 2 * q, 1);
      setBitRange(buf, sclCh, t, t + q, 0);
      setBitRange(buf, sclCh, t + q, t + 3 * q, 1);
      setBitRange(buf, sdaCh, t + 2 * q, t + 4 * q, 0);
      setBitRange(buf, sclCh, t + 3 * q, t + 4 * q, 0);
      t += 4 * q;
    } else if (op.type === "STOP") {
      setBitRange(buf, sdaCh, t, t + 2 * q, 0);
      setBitRange(buf, sclCh, t, t + q, 0);
      setBitRange(buf, sclCh, t + q, t + 4 * q, 1);
      setBitRange(buf, sdaCh, t + 2 * q, t + 4 * q, 1);
      t += 4 * q;
    } else if (op.type === "BYTE") {
      // 8 data bits MSB first + 1 ACK/NACK bit
      for (let b = 7; b >= 0; b--) {
        const bit = (op.byte >> b) & 1;
        setBitRange(buf, sdaCh, t, t + 4 * q, bit);
        setBitRange(buf, sclCh, t, t + q, 0);
        setBitRange(buf, sclCh, t + q, t + 3 * q, 1);
        setBitRange(buf, sclCh, t + 3 * q, t + 4 * q, 0);
        t += 4 * q;
      }
      const ackBit = op.ack ? 0 : 1;
      setBitRange(buf, sdaCh, t, t + 4 * q, ackBit);
      setBitRange(buf, sclCh, t, t + q, 0);
      setBitRange(buf, sclCh, t + q, t + 3 * q, 1);
      setBitRange(buf, sclCh, t + 3 * q, t + 4 * q, 0);
      t += 4 * q;
    }
  }

  // Keep lines idle high after STOP
  setBitRange(buf, sdaCh, t, buf.length, 1);
  setBitRange(buf, sclCh, t, buf.length, 1);
  return t;
}

/** Synthesize bit-accurate 8N1 UART stream on ch. */
function renderUart(
  buf: Uint8Array,
  sampleRateHz: number,
  ch: number,
  startIdx: number,
  baudRate: number,
  text: string
): number {
  const spb = sampleRateHz / baudRate;
  setBitRange(buf, ch, 0, buf.length, 1); // Idle HIGH
  let cursor = startIdx;

  for (let c = 0; c < text.length; c++) {
    const byte = text.charCodeAt(c) & 0xff;
    // Start bit (0)
    setBitRange(buf, ch, Math.round(cursor), Math.round(cursor + spb), 0);
    cursor += spb;
    // 8 data bits LSB first
    for (let b = 0; b < 8; b++) {
      setBitRange(buf, ch, Math.round(cursor), Math.round(cursor + spb), (byte >> b) & 1);
      cursor += spb;
    }
    // Stop bit (1) + 0.5 bit inter-byte gap
    setBitRange(buf, ch, Math.round(cursor), Math.round(cursor + spb * 1.5), 1);
    cursor += spb * 1.5;
  }
  return Math.round(cursor);
}

/** Synthesize bit-accurate SPI Mode 0 full-duplex transfer on (csCh, sclkCh, mosiCh, misoCh). */
function renderSpi(
  buf: Uint8Array,
  sampleRateHz: number,
  csCh: number,
  sclkCh: number,
  mosiCh: number,
  misoCh: number,
  startIdx: number,
  spiHz: number,
  frames: Array<{ mosi: number[]; miso: number[] }>
): number {
  const half = Math.max(2, Math.round(sampleRateHz / (spiHz * 2)));
  setBitRange(buf, csCh, 0, buf.length, 1);
  setBitRange(buf, sclkCh, 0, buf.length, 0);
  setBitRange(buf, mosiCh, 0, buf.length, 0);
  setBitRange(buf, misoCh, 0, buf.length, 0);

  let t = startIdx;
  for (const fr of frames) {
    // Assert CS# low
    setBitRange(buf, csCh, t, t + 2 * half, 0);
    t += 2 * half;
    const len = Math.max(fr.mosi.length, fr.miso.length);
    for (let idx = 0; idx < len; idx++) {
      const mosi = fr.mosi[idx] ?? 0;
      const miso = fr.miso[idx] ?? 0;
      for (let b = 7; b >= 0; b--) {
        const mb = (mosi >> b) & 1;
        const sb = (miso >> b) & 1;
        setBitRange(buf, csCh, t, t + 2 * half, 0);
        setBitRange(buf, mosiCh, t, t + 2 * half, mb);
        setBitRange(buf, misoCh, t, t + 2 * half, sb);
        setBitRange(buf, sclkCh, t, t + half, 0);
        setBitRange(buf, sclkCh, t + half, t + 2 * half, 1);
        t += 2 * half;
      }
      setBitRange(buf, sclkCh, t, t + half, 0);
      setBitRange(buf, csCh, t, t + half, 0);
      t += half;
    }
    // Deassert CS# high + inter-frame gap
    setBitRange(buf, csCh, t, t + 8 * half, 1);
    setBitRange(buf, sclkCh, t, t + 8 * half, 0);
    t += 8 * half;
  }
  return t;
}

function findTriggerIndex(samples: Uint8Array, ch: number, edge: TriggerEdge): { idx: number; triggered: boolean } {
  if (edge === "none") return { idx: Math.floor(samples.length * 0.1), triggered: true };
  const mask = 1 << (ch & 7);
  for (let i = 1; i < samples.length; i++) {
    const prev = (samples[i - 1] & mask) !== 0;
    const cur = (samples[i] & mask) !== 0;
    if (edge === "rising" && !prev && cur) return { idx: i, triggered: true };
    if (edge === "falling" && prev && !cur) return { idx: i, triggered: true };
    if (edge === "any" && prev !== cur) return { idx: i, triggered: true };
  }
  return { idx: Math.floor(samples.length * 0.1), triggered: false };
}

export function generateSimulatedCapture(req: Partial<CaptureRequest> = {}): CaptureResult {
  const scenario: SimScenario = req.scenario ?? "mixed";
  const sampleRateHz = req.sampleRateHz ?? 4_000_000;
  const depth = Math.min(65536, Math.max(2048, req.depth ?? 8192));
  const triggerChannel = req.triggerChannel ?? 0;
  const triggerEdge: TriggerEdge = req.triggerEdge ?? "falling";
  const vrefMv = req.vrefMv ?? 3310;
  const uartBaud = req.uartBaud ?? 115200;

  const samples = new Uint8Array(depth);
  // Default idle highs on I2C (CH0/1), UART (CH2/3), SPI CS# (CH4)
  samples.fill(0x1f);

  const serialTranscript: string[] = [];
  const startOffset = Math.floor(depth * 0.06);

  if (scenario === "mixed") {
    // 1. I2C on CH0 (SDA) / CH1 (SCL): BME280 Chip ID read (0x76 W -> 0xD0 -> Sr -> 0x76 R -> 0x60) + Temp MSB/LSB
    renderI2c(samples, sampleRateHz, 0, 1, startOffset, 200_000, [
      { type: "START" },
      { type: "BYTE", byte: (0x76 << 1) | 0, ack: true },
      { type: "BYTE", byte: 0xd0, ack: true },
      { type: "REP_START" },
      { type: "BYTE", byte: (0x76 << 1) | 1, ack: true },
      { type: "BYTE", byte: 0x60, ack: false },
      { type: "STOP" },
      { type: "START" },
      { type: "BYTE", byte: (0x76 << 1) | 0, ack: true },
      { type: "BYTE", byte: 0xfa, ack: true },
      { type: "REP_START" },
      { type: "BYTE", byte: (0x76 << 1) | 1, ack: true },
      { type: "BYTE", byte: 0x80, ack: true },
      { type: "BYTE", byte: 0x4c, ack: false },
      { type: "STOP" },
    ]);

    // 2. UART on CH2 (TX) & CH3 (RX) at 115200 8N1
    renderUart(samples, sampleRateHz, 2, startOffset + 40, uartBaud, "AT+ID?\r\n");
    renderUart(samples, sampleRateHz, 3, startOffset + Math.round(sampleRateHz / uartBaud * 14), uartBaud, "OK:AP2\r\n");

    // 3. SPI Mode 0 on CH4 (CS#) / CH5 (SCLK) / CH6 (MOSI) / CH7 (MISO): W25Q64 JEDEC ID + Status
    renderSpi(samples, sampleRateHz, 4, 5, 6, 7, startOffset + 120, 500_000, [
      { mosi: [0x9f, 0x00, 0x00, 0x00], miso: [0xff, 0xef, 0x40, 0x17] },
      { mosi: [0x05, 0x00], miso: [0xff, 0x00] },
      { mosi: [0x03, 0x00, 0x00, 0x00, 0x00, 0x00], miso: [0xff, 0xff, 0xff, 0xff, 0x41, 0x50] },
    ]);

    serialTranscript.push(
      "[00:00.010] TX> AT+ID?",
      "[00:00.012] RX< OK:AP2 (AirProbe v2.0.0 · BME280=0x60 · W25Q64=0xEF4017)",
      `[00:00.015] SYS Target VREF=${(vrefMv / 1000).toFixed(2)}V · TXS0108E Auto-Level OK`
    );
  } else if (scenario === "i2c_bme280") {
    renderI2c(samples, sampleRateHz, 0, 1, startOffset, 200_000, [
      { type: "START" },
      { type: "BYTE", byte: (0x76 << 1) | 0, ack: true },
      { type: "BYTE", byte: 0xd0, ack: true },
      { type: "REP_START" },
      { type: "BYTE", byte: (0x76 << 1) | 1, ack: true },
      { type: "BYTE", byte: 0x60, ack: false },
      { type: "STOP" },
      { type: "START" },
      { type: "BYTE", byte: (0x3c << 1) | 0, ack: true },
      { type: "BYTE", byte: 0x00, ack: true },
      { type: "BYTE", byte: 0xae, ack: true },
      { type: "BYTE", byte: 0xaf, ack: true },
      { type: "STOP" },
    ]);
    renderUart(samples, sampleRateHz, 3, startOffset + 60, uartBaud, "I2C:76,3C\r\n");
    serialTranscript.push("[I2C] Found 0x76 (BME280 ID=0x60) and 0x3C (SSD1306 OLED)");
  } else if (scenario === "spi_flash") {
    renderSpi(samples, sampleRateHz, 4, 5, 6, 7, startOffset, 500_000, [
      { mosi: [0x9f, 0x00, 0x00, 0x00], miso: [0xff, 0xef, 0x40, 0x17] },
      { mosi: [0x06], miso: [0xff] },
      { mosi: [0x05, 0x00], miso: [0xff, 0x02] },
      { mosi: [0x03, 0x00, 0x10, 0x00, 0x00, 0x00, 0x00, 0x00], miso: [0xff, 0xff, 0xff, 0xff, 0x41, 0x49, 0x52, 0x50] },
    ]);
    renderUart(samples, sampleRateHz, 3, startOffset + 80, uartBaud, "FLASH:EF4017\r\n");
    serialTranscript.push("[SPI] W25Q64JV JEDEC=0xEF 0x40 0x17 · Read@0x001000='AIRP'");
  } else if (scenario === "uart_console") {
    renderUart(samples, sampleRateHz, 2, startOffset, uartBaud, "status\r\n");
    renderUart(samples, sampleRateHz, 3, startOffset + 20, uartBaud, "BOOT OK v2.0\r\n");
    serialTranscript.push("[UART0] TX: status", "[UART0] RX: BOOT OK v2.0");
  } else if (scenario === "swd_jtag") {
    // SWDIO (CH0) + SWCLK (CH1) JTAG-to-SWD 0xE79E + nRST pulse (CH6)
    setBitRange(samples, 6, 0, startOffset - 20, 1);
    setBitRange(samples, 6, startOffset - 20, startOffset, 0);
    setBitRange(samples, 6, startOffset, depth, 1);
    const half = 8;
    const swdSeq = [1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 1, 0, 0, 1, 0, 1, 0, 0, 1];
    let t = startOffset + 20;
    for (const bit of swdSeq) {
      setBitRange(samples, 0, t, t + 2 * half, bit);
      setBitRange(samples, 1, t, t + half, 0);
      setBitRange(samples, 1, t + half, t + 2 * half, 1);
      t += 2 * half;
    }
    renderUart(samples, sampleRateHz, 3, startOffset + 60, uartBaud, "SWD:2BA01477\r\n");
    serialTranscript.push("[SWD] JTAG->SWD 0xE79E · Cortex-M DPIDR=0x2BA01477");
  }

  const trig = findTriggerIndex(samples, triggerChannel, triggerEdge);
  return {
    samples,
    sampleRateHz,
    triggerIndex: trig.idx,
    triggered: trig.triggered,
    vrefMv,
    scenario,
    uartBaud,
    serialTranscript,
  };
}

/** Interactive virtual target UART responder for simulator console demos. */
export function handleSimulatorUartCommand(cmdRaw: string, vrefMv: number): string {
  const cmd = cmdRaw.trim().toLowerCase();
  if (!cmd) return "";
  if (cmd === "help" || cmd === "?") {
    return "Commands: help | status | vref | i2c scan | spi id | swd id | reboot";
  }
  if (cmd === "status" || cmd === "at+id?") {
    return `AirProbe ESP32-S3 v2.0.0 | Mode=SIMULATOR | WiFi=192.168.4.1 (-42dBm) | VREF=${(vrefMv / 1000).toFixed(2)}V | TXS0108E=ENABLED`;
  }
  if (cmd === "vref") {
    const domain = vrefMv < 2150 ? "1.8V" : vrefMv < 4100 ? "3.3V" : "5.0V";
    return `ADC1_CH0=${(vrefMv / 2).toFixed(0)}mV -> Target VREF=${vrefMv}mV (${domain} logic domain, OE=SAFE)`;
  }
  if (cmd === "i2c scan" || cmd === "scan") {
    return "I2C Scan (CH0=SDA, CH1=SCL): 0x3C (SSD1306 OLED), 0x76 (BME280 ChipID=0x60)";
  }
  if (cmd === "spi id") {
    return "SPI Flash (CH4..CH7): JEDEC 0xEF 0x40 0x17 (Winbond W25Q64JV 8MB)";
  }
  if (cmd === "swd id") {
    return "SWD DPIDR=0x2BA01477 (ARM Cortex-M4 SW-DP) · OpenOCD remote_bitbang :3333 ready";
  }
  if (cmd === "reboot") {
    return "[RST] Target nRST (CH6) pulsed 15ms -> Target reboot complete.";
  }
  return `ECHO> ${cmdRaw.trim()} (type 'help' for AirProbe simulator commands)`;
}
