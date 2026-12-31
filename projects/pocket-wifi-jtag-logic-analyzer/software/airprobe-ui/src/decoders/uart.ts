import { DecodedEvent } from "./types";

export interface UartConfig {
  channel: number;
  baudRate: number;
  role: "TX" | "RX";
}

export function decodeUartChannel(
  samples: Uint8Array,
  sampleRateHz: number,
  cfg: UartConfig
): DecodedEvent[] {
  const events: DecodedEvent[] = [];
  const mask = 1 << cfg.channel;
  const spb = sampleRateHz / cfg.baudRate; // samples per bit
  if (spb < 3) return events;

  const usPerSample = 1e6 / sampleRateHz;
  let i = 1;
  let nextId = 1;

  while (i < samples.length - Math.ceil(spb * 9.5)) {
    const prev = (samples[i - 1] & mask) !== 0;
    const cur = (samples[i] & mask) !== 0;

    // Falling edge = Start bit
    if (prev && !cur) {
      const startEdge = i;
      const startMid = Math.round(startEdge + spb * 0.5);
      // Confirm start bit is still low at mid-bit
      if (startMid < samples.length && (samples[startMid] & mask) === 0) {
        let byteVal = 0;
        for (let b = 0; b < 8; b++) {
          const samplePos = Math.round(startEdge + spb * (1.5 + b));
          if (samplePos >= samples.length) break;
          if ((samples[samplePos] & mask) !== 0) {
            byteVal |= 1 << b;
          }
        }
        const stopPos = Math.round(startEdge + spb * 9.5);
        const stopOk = stopPos < samples.length && (samples[stopPos] & mask) !== 0;
        const endSample = Math.min(samples.length - 1, Math.round(startEdge + spb * 10));
        const hex = `0x${byteVal.toString(16).toUpperCase().padStart(2, "0")}`;
        let asciiDisp: string;
        if (byteVal === 0x0a) asciiDisp = "\\n";
        else if (byteVal === 0x0d) asciiDisp = "\\r";
        else if (byteVal >= 0x20 && byteVal <= 0x7e) asciiDisp = String.fromCharCode(byteVal);
        else asciiDisp = ".";

        events.push({
          id: nextId++,
          protocol: "UART",
          channel: `CH${cfg.channel} (${cfg.role})`,
          kind: stopOk ? "BYTE" : "FRAME_ERR",
          startSample: startEdge,
          endSample,
          timeUs: Number((startEdge * usPerSample).toFixed(2)),
          label: byteVal >= 0x20 && byteVal <= 0x7e ? `'${asciiDisp}'` : hex,
          detail: `UART ${cfg.role} ${cfg.baudRate}bps · ${hex} (${asciiDisp})${stopOk ? "" : " [FRAME ERR]"}`,
          hex,
          ascii: asciiDisp,
          status: stopOk ? "ok" : "error",
        });

        i = Math.max(startEdge + 1, Math.round(startEdge + spb * 9.6));
        continue;
      }
    }
    i++;
  }

  return events;
}

export function decodeUartPair(
  samples: Uint8Array,
  sampleRateHz: number,
  baudRate = 115200,
  txCh = 2,
  rxCh = 3
): DecodedEvent[] {
  const tx = decodeUartChannel(samples, sampleRateHz, { channel: txCh, baudRate, role: "TX" });
  const rx = decodeUartChannel(samples, sampleRateHz, { channel: rxCh, baudRate, role: "RX" });
  const merged = [...tx, ...rx].sort((a, b) => a.startSample - b.startSample);
  merged.forEach((ev, idx) => {
    ev.id = idx + 1;
  });
  return merged;
}
