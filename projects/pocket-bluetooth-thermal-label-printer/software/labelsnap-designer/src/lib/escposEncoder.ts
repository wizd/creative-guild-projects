/**
 * LabelSnap BT ESC/POS & PackBits RLE Binary Stream Encoder.
 * Wire-format identical to firmware/components/labelsnp_core/src/escpos_parser.c
 * and bitmap_packer.c!
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

export function packBitsEncode(src: Uint8Array): Uint8Array {
  const out: number[] = [];
  let pos = 0;

  while (pos < src.length) {
    let run = 1;
    while (pos + run < src.length && run < 128 && src[pos + run] === src[pos]) {
      run++;
    }
    if (run >= 3) {
      out.push((1 - run) & 0xff);
      out.push(src[pos]);
      pos += run;
    } else {
      const litStart = pos;
      let litLen = 0;
      while (pos < src.length && litLen < 128) {
        if (
          pos + 2 < src.length &&
          src[pos] === src[pos + 1] &&
          src[pos] === src[pos + 2]
        ) {
          break;
        }
        pos++;
        litLen++;
      }
      if (litLen === 0) {
        litLen = 1;
        pos++;
      }
      out.push(litLen - 1);
      for (let i = 0; i < litLen; i++) {
        out.push(src[litStart + i]);
      }
    }
  }

  return Uint8Array.from(out);
}

export function packBitsDecode(src: Uint8Array): Uint8Array {
  const out: number[] = [];
  let pos = 0;
  while (pos < src.length) {
    const rawHdr = src[pos++];
    const hdr = rawHdr > 127 ? rawHdr - 256 : rawHdr;
    if (hdr >= 0) {
      const count = hdr + 1;
      for (let i = 0; i < count && pos < src.length; i++) {
        out.push(src[pos++]);
      }
    } else if (hdr !== -128) {
      const count = 1 - hdr;
      const val = src[pos++];
      for (let i = 0; i < count; i++) {
        out.push(val);
      }
    }
  }
  return Uint8Array.from(out);
}

export interface EscPosBuildOptions {
  widthBytes: number;
  heightDots: number;
  bitmap: Uint8Array;
  darkness: number; // 1..15
  mode: 'gsv0' | 'rle';
  feedAfterDots?: number;
  cutAdvance?: boolean;
}

export interface EscPosStreamResult {
  bytes: Uint8Array;
  rawBitmapBytes: number;
  encodedPayloadBytes: number;
  compressionRatio: number;
}

export function buildEscPosStream(opts: EscPosBuildOptions): EscPosStreamResult {
  const chunks: number[] = [];
  const { widthBytes, heightDots, bitmap, darkness, mode } = opts;

  // 1. ESC @ (Initialize printer)
  chunks.push(0x1b, 0x40);

  // 2. ESC 7 n1 n2 n3 (Configure anti-droop heat settings: max 128 dots, heat time from darkness)
  const maxDotsN1 = 15; // (15 + 1) * 8 = 128 dots/phase
  const heatTimeN2 = Math.max(50, Math.min(150, 55 + darkness * 6)); // 610..1450 us
  const heatIntN3 = 25; // 250 us cooldown
  chunks.push(0x1b, 0x37, maxDotsN1, heatTimeN2, heatIntN3);

  let payloadBytes = bitmap.length;

  if (mode === 'rle') {
    // Chunk RLE blocks into <= 64 rows per strip (<= 3072 B raw) so each packet
    // stays comfortably under firmware LABELSNP_RLE_MAX_PAYLOAD (4096 B) with low BLE latency.
    const maxRowsPerBlock = Math.max(1, Math.min(64, Math.floor(3072 / Math.max(1, widthBytes))));
    let totalRle = 0;
    for (let y0 = 0; y0 < heightDots; y0 += maxRowsPerBlock) {
      const rows = Math.min(maxRowsPerBlock, heightDots - y0);
      const slice = bitmap.subarray(y0 * widthBytes, (y0 + rows) * widthBytes);
      const rle = packBitsEncode(slice);
      if (rle.length <= 4096) {
        chunks.push(
          0x1f,
          0x11,
          widthBytes & 0xff,
          rows & 0xff,
          (rows >> 8) & 0xff,
          rle.length & 0xff,
          (rle.length >> 8) & 0xff,
        );
        for (let i = 0; i < rle.length; i++) chunks.push(rle[i]);
        totalRle += rle.length;
      } else {
        // Fallback to standard GS v 0 if uncompressible noise exceeds single RLE packet buffer
        chunks.push(
          0x1d,
          0x76,
          0x30,
          0x00,
          widthBytes & 0xff,
          (widthBytes >> 8) & 0xff,
          rows & 0xff,
          (rows >> 8) & 0xff,
        );
        for (let i = 0; i < slice.length; i++) chunks.push(slice[i]);
        totalRle += slice.length;
      }
    }
    payloadBytes = totalRle;
  } else {
    // Standard ESC/POS GS v 0 (1D 76 30 m xL xH yL yH d1...dk)
    chunks.push(
      0x1d,
      0x76,
      0x30,
      0x00,
      widthBytes & 0xff,
      (widthBytes >> 8) & 0xff,
      heightDots & 0xff,
      (heightDots >> 8) & 0xff,
    );
    for (let i = 0; i < bitmap.length; i++) {
      chunks.push(bitmap[i]);
    }
  }

  // 3. ESC J n (Feed margin) + GS V 66 0 (Advance to serrated tear bar)
  const feedDots = opts.feedAfterDots ?? 32;
  if (feedDots > 0) {
    chunks.push(0x1b, 0x4a, Math.min(255, feedDots));
  }
  if (opts.cutAdvance !== false) {
    chunks.push(0x1d, 0x56, 66, 0);
  }

  const bytes = Uint8Array.from(chunks);
  return {
    bytes,
    rawBitmapBytes: bitmap.length,
    encodedPayloadBytes: payloadBytes,
    compressionRatio: bitmap.length > 0 ? payloadBytes / bitmap.length : 1,
  };
}

export function formatHexPreview(bytes: Uint8Array, maxBytes = 256): string {
  const limit = Math.min(bytes.length, maxBytes);
  const lines: string[] = [];
  for (let i = 0; i < limit; i += 16) {
    const addr = i.toString(16).padStart(4, '0').toUpperCase();
    const slice = bytes.subarray(i, Math.min(limit, i + 16));
    const hex = Array.from(slice)
      .map((b) => b.toString(16).padStart(2, '0').toUpperCase())
      .join(' ');
    lines.push(`${addr}  ${hex}`);
  }
  if (bytes.length > maxBytes) {
    lines.push(`... (+${bytes.length - maxBytes} more bytes, total ${bytes.length} B)`);
  }
  return lines.join('\n');
}
