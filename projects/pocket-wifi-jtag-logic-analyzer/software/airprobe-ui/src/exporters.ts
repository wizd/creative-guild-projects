import * as zlib from "zlib";

export const DEFAULT_CHANNEL_NAMES = [
  "CH0_SWDIO",
  "CH1_SWCLK",
  "CH2_TX",
  "CH3_RX",
  "CH4_TDI",
  "CH5_TDO",
  "CH6_nRST",
  "CH7_AUX",
];

/**
 * Export 8-channel logic capture as standard IEEE 1364 Value Change Dump (.vcd)
 * compatible with GTKWave, PulseView, and Surfer.
 */
export function exportVcd(
  samples: Uint8Array,
  sampleRateHz: number,
  channelNames: string[] = DEFAULT_CHANNEL_NAMES
): string {
  const nsPerSample = Math.max(1, Math.round(1e9 / sampleRateHz));
  const ids = ["!", '"', "#", "$", "%", "&", "'", "("];
  const lines: string[] = [
    "$date",
    `  ${new Date().toISOString()}`,
    "$end",
    "$version",
    "  AirProbe Browser Logic Analyzer v2.0 (Creative Guild MIT)",
    "$end",
    "$timescale",
    `  ${nsPerSample}ns`,
    "$end",
    "$scope module airprobe $end",
  ];

  for (let ch = 0; ch < 8; ch++) {
    const name = (channelNames[ch] || `CH${ch}`).replace(/\s+/g, "_");
    lines.push(`$var wire 1 ${ids[ch]} ${name} $end`);
  }
  lines.push("$upscope $end", "$enddefinitions $end");

  if (samples.length === 0) {
    return lines.join("\n") + "\n";
  }

  lines.push("#0", "$dumpvars");
  let prev = samples[0];
  for (let ch = 0; ch < 8; ch++) {
    lines.push(`${(prev >> ch) & 1}${ids[ch]}`);
  }
  lines.push("$end");

  for (let i = 1; i < samples.length; i++) {
    const cur = samples[i];
    const diff = cur ^ prev;
    if (diff === 0) continue;
    lines.push(`#${i}`);
    for (let ch = 0; ch < 8; ch++) {
      if ((diff >> ch) & 1) {
        lines.push(`${(cur >> ch) & 1}${ids[ch]}`);
      }
    }
    prev = cur;
  }
  lines.push(`#${samples.length}`);
  return lines.join("\n") + "\n";
}

interface ZipEntry {
  name: string;
  data: Buffer;
}

/**
 * Minimal standards-compliant ZIP archive builder (Store method 0, IEEE CRC32)
 * used to emit genuine sigrok / PulseView `.sr` capture archives with zero external deps.
 */
function buildZipStore(entries: ZipEntry[]): Buffer {
  const localParts: Buffer[] = [];
  const centralParts: Buffer[] = [];
  let offset = 0;

  for (const entry of entries) {
    const nameBuf = Buffer.from(entry.name, "utf8");
    const dataBuf = entry.data;
    const crc = zlib.crc32(dataBuf) >>> 0;
    const size = dataBuf.length;

    const lfh = Buffer.alloc(30);
    lfh.writeUInt32LE(0x04034b50, 0); // Local file header signature
    lfh.writeUInt16LE(20, 4);         // Version needed (2.0)
    lfh.writeUInt16LE(0, 6);          // Flags
    lfh.writeUInt16LE(0, 8);          // Compression = Store
    lfh.writeUInt16LE(0, 10);         // Mod time
    lfh.writeUInt16LE(0x5b9f, 12);    // Mod date
    lfh.writeUInt32LE(crc, 14);
    lfh.writeUInt32LE(size, 18);
    lfh.writeUInt32LE(size, 22);
    lfh.writeUInt16LE(nameBuf.length, 26);
    lfh.writeUInt16LE(0, 28);

    localParts.push(lfh, nameBuf, dataBuf);

    const cdh = Buffer.alloc(46);
    cdh.writeUInt32LE(0x02014b50, 0); // Central directory header signature
    cdh.writeUInt16LE(20, 4);         // Version made by
    cdh.writeUInt16LE(20, 6);         // Version needed
    cdh.writeUInt16LE(0, 8);          // Flags
    cdh.writeUInt16LE(0, 10);         // Compression = Store
    cdh.writeUInt16LE(0, 12);         // Mod time
    cdh.writeUInt16LE(0x5b9f, 14);    // Mod date
    cdh.writeUInt32LE(crc, 16);
    cdh.writeUInt32LE(size, 20);
    cdh.writeUInt32LE(size, 24);
    cdh.writeUInt16LE(nameBuf.length, 28);
    cdh.writeUInt16LE(0, 30);
    cdh.writeUInt16LE(0, 32);
    cdh.writeUInt16LE(0, 34);
    cdh.writeUInt16LE(0, 36);
    cdh.writeUInt32LE(0, 38);
    cdh.writeUInt32LE(offset, 42);

    centralParts.push(cdh, nameBuf);
    offset += lfh.length + nameBuf.length + dataBuf.length;
  }

  const centralDir = Buffer.concat(centralParts);
  const eocd = Buffer.alloc(22);
  eocd.writeUInt32LE(0x06054b50, 0);
  eocd.writeUInt16LE(0, 4);
  eocd.writeUInt16LE(0, 6);
  eocd.writeUInt16LE(entries.length, 8);
  eocd.writeUInt16LE(entries.length, 10);
  eocd.writeUInt32LE(centralDir.length, 12);
  eocd.writeUInt32LE(offset, 16);
  eocd.writeUInt16LE(0, 20);

  return Buffer.concat([...localParts, centralDir, eocd]);
}

function formatSigrokRate(hz: number): string {
  if (hz >= 1_000_000 && hz % 1_000_000 === 0) return `${hz / 1_000_000} MHz`;
  if (hz >= 1_000 && hz % 1_000 === 0) return `${hz / 1_000} kHz`;
  return `${hz} Hz`;
}

/**
 * Export 8-channel logic capture as sigrok / PulseView `.sr` ZIP archive
 * (`version`, `metadata`, `logic-1-1`).
 */
export function exportSigrokSr(
  samples: Uint8Array,
  sampleRateHz: number,
  channelNames: string[] = DEFAULT_CHANNEL_NAMES
): Buffer {
  const metaLines = [
    "[global]",
    "sigrok version=0.5.2",
    "",
    "[device 1]",
    "capturefile=logic-1",
    "total probes=8",
    `samplerate=${formatSigrokRate(sampleRateHz)}`,
    "total analog=0",
  ];
  for (let ch = 0; ch < 8; ch++) {
    metaLines.push(`probe${ch + 1}=${channelNames[ch] || `CH${ch}`}`);
  }
  metaLines.push("unitsize=1", "");

  return buildZipStore([
    { name: "version", data: Buffer.from("2", "ascii") },
    { name: "metadata", data: Buffer.from(metaLines.join("\n"), "utf8") },
    { name: "logic-1-1", data: Buffer.from(samples.buffer, samples.byteOffset, samples.byteLength) },
  ]);
}
