import { DecodedEvent } from "./types";

export interface SpiConfig {
  csCh: number;
  sclkCh: number;
  mosiCh: number;
  misoCh: number;
  cpol: 0 | 1;
  cpha: 0 | 1;
}

export function decodeSpi(
  samples: Uint8Array,
  sampleRateHz: number,
  cfg: SpiConfig = { csCh: 4, sclkCh: 5, mosiCh: 6, misoCh: 7, cpol: 0, cpha: 0 }
): DecodedEvent[] {
  const events: DecodedEvent[] = [];
  const csMask = 1 << cfg.csCh;
  const clkMask = 1 << cfg.sclkCh;
  const mosiMask = 1 << cfg.mosiCh;
  const misoMask = 1 << cfg.misoCh;
  const usPerSample = 1e6 / sampleRateHz;

  // Sample on rising edge when (cpol === cpha), falling edge when (cpol !== cpha)
  const sampleOnRising = cfg.cpol === cfg.cpha;

  let bitCount = 0;
  let mosiByte = 0;
  let misoByte = 0;
  let byteStart = 0;
  let nextId = 1;

  for (let i = 1; i < samples.length; i++) {
    const csLow = (samples[i] & csMask) === 0;
    if (!csLow) {
      bitCount = 0;
      mosiByte = 0;
      misoByte = 0;
      continue;
    }

    const prevClk = (samples[i - 1] & clkMask) !== 0;
    const curClk = (samples[i] & clkMask) !== 0;
    const isSampleEdge = sampleOnRising ? (!prevClk && curClk) : (prevClk && !curClk);

    if (isSampleEdge) {
      if (bitCount === 0) byteStart = i;
      const mosiBit = (samples[i] & mosiMask) !== 0 ? 1 : 0;
      const misoBit = (samples[i] & misoMask) !== 0 ? 1 : 0;
      mosiByte = (mosiByte << 1) | mosiBit;
      misoByte = (misoByte << 1) | misoBit;
      bitCount++;

      if (bitCount === 8) {
        const mh = `0x${mosiByte.toString(16).toUpperCase().padStart(2, "0")}`;
        const sh = `0x${misoByte.toString(16).toUpperCase().padStart(2, "0")}`;
        events.push({
          id: nextId++,
          protocol: "SPI",
          channel: `CH${cfg.csCh}..CH${cfg.misoCh}`,
          kind: "XFER",
          startSample: byteStart,
          endSample: i,
          timeUs: Number((byteStart * usPerSample).toFixed(2)),
          label: `${mh} / ${sh}`,
          detail: `SPI Mode ${cfg.cpol * 2 + cfg.cpha} · MOSI=${mh} MISO=${sh}`,
          hex: `${mh}/${sh}`,
          status: "ok",
        });
        bitCount = 0;
        mosiByte = 0;
        misoByte = 0;
      }
    }
  }

  return events;
}
