import { DecodedEvent } from "./types";

export interface I2cConfig {
  sdaCh: number;
  sclCh: number;
}

export function decodeI2c(
  samples: Uint8Array,
  sampleRateHz: number,
  cfg: I2cConfig = { sdaCh: 0, sclCh: 1 }
): DecodedEvent[] {
  const events: DecodedEvent[] = [];
  const sdaMask = 1 << cfg.sdaCh;
  const sclMask = 1 << cfg.sclCh;
  const chLabel = `CH${cfg.sdaCh}/CH${cfg.sclCh}`;
  const usPerSample = 1e6 / sampleRateHz;

  let inFrame = false;
  let expectingAddr = false;
  let bitCount = 0;
  let byteVal = 0;
  let byteStart = 0;
  let nextId = 1;

  for (let i = 1; i < samples.length; i++) {
    const prevSda = (samples[i - 1] & sdaMask) !== 0;
    const prevScl = (samples[i - 1] & sclMask) !== 0;
    const sda = (samples[i] & sdaMask) !== 0;
    const scl = (samples[i] & sclMask) !== 0;

    // START or REPEATED START: SDA falling while SCL is HIGH
    if (prevScl && scl && prevSda && !sda) {
      const kind = inFrame ? "REP_START" : "START";
      events.push({
        id: nextId++,
        protocol: "I2C",
        channel: chLabel,
        kind,
        startSample: i,
        endSample: Math.min(samples.length - 1, i + 2),
        timeUs: Number((i * usPerSample).toFixed(2)),
        label: inFrame ? "Sr" : "S",
        detail: inFrame ? "Repeated START" : "START condition",
        status: "ok",
      });
      inFrame = true;
      expectingAddr = true;
      bitCount = 0;
      byteVal = 0;
      byteStart = i;
      continue;
    }

    // STOP: SDA rising while SCL is HIGH
    if (prevScl && scl && !prevSda && sda && inFrame) {
      events.push({
        id: nextId++,
        protocol: "I2C",
        channel: chLabel,
        kind: "STOP",
        startSample: i,
        endSample: Math.min(samples.length - 1, i + 2),
        timeUs: Number((i * usPerSample).toFixed(2)),
        label: "P",
        detail: "STOP condition",
        status: "ok",
      });
      inFrame = false;
      expectingAddr = false;
      bitCount = 0;
      continue;
    }

    // Sample bit on SCL rising edge
    if (inFrame && !prevScl && scl) {
      if (bitCount === 0) {
        byteStart = i;
      }
      if (bitCount < 8) {
        byteVal = (byteVal << 1) | (sda ? 1 : 0);
        bitCount++;
      } else {
        // 9th clock = ACK (SDA=0) / NACK (SDA=1)
        const isAck = !sda;
        const ackStr = isAck ? "ACK" : "NACK";
        if (expectingAddr) {
          const addr7 = byteVal >> 1;
          const isRead = (byteVal & 1) !== 0;
          const rw = isRead ? "R" : "W";
          const addrHex = `0x${addr7.toString(16).toUpperCase().padStart(2, "0")}`;
          events.push({
            id: nextId++,
            protocol: "I2C",
            channel: chLabel,
            kind: isRead ? "ADDR_R" : "ADDR_W",
            startSample: byteStart,
            endSample: i,
            timeUs: Number((byteStart * usPerSample).toFixed(2)),
            label: `${addrHex} ${rw} ${ackStr}`,
            detail: `Address ${addrHex} (${isRead ? "Read" : "Write"}) · ${ackStr}`,
            hex: `0x${byteVal.toString(16).toUpperCase().padStart(2, "0")}`,
            status: isAck ? "ack" : "nack",
          });
          expectingAddr = false;
        } else {
          const hex = `0x${byteVal.toString(16).toUpperCase().padStart(2, "0")}`;
          const ascii = byteVal >= 0x20 && byteVal <= 0x7e ? String.fromCharCode(byteVal) : undefined;
          events.push({
            id: nextId++,
            protocol: "I2C",
            channel: chLabel,
            kind: "DATA",
            startSample: byteStart,
            endSample: i,
            timeUs: Number((byteStart * usPerSample).toFixed(2)),
            label: `${hex} ${ackStr}`,
            detail: `Data ${hex}${ascii ? ` ('${ascii}')` : ""} · ${ackStr}`,
            hex,
            ascii,
            status: isAck ? "ack" : "nack",
          });
        }
        bitCount = 0;
        byteVal = 0;
      }
    }
  }

  return events;
}
