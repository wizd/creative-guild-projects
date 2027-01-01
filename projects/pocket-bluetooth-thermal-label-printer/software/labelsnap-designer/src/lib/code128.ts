/**
 * Self-contained ISO/IEC 15417 Code128 (Set B) Barcode Encoder.
 * Zero external dependencies, deterministic 1-bit module array output.
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

// 107 standard Code128 bar/space patterns (each sums to 11 modules; Stop = 13 modules)
const CODE128_PATTERNS: readonly string[] = [
  '212222', '222122', '222221', '121223', '121322', '131222', '122213', '122312',
  '132212', '221213', '221312', '231212', '112232', '122132', '122231', '113222',
  '123122', '123221', '223211', '221132', '221231', '213212', '223112', '312131',
  '311222', '321122', '321221', '312212', '322112', '322211', '212123', '212321',
  '232121', '111323', '131123', '131321', '112313', '132113', '132311', '211313',
  '231113', '231311', '112133', '112331', '132131', '113123', '113321', '133121',
  '313121', '211331', '231131', '213113', '213311', '213131', '311123', '311321',
  '331121', '312113', '312311', '332111', '314111', '221411', '431111', '111224',
  '111422', '121124', '121421', '141122', '141221', '112214', '112412', '122114',
  '122411', '142112', '142211', '241211', '221114', '413111', '241112', '134111',
  '111242', '121142', '121241', '114212', '124112', '124211', '411212', '421112',
  '421211', '212141', '214121', '412121', '111143', '111341', '131141', '114113',
  '114311', '411113', '411311', '113141', '114131', '311141', '411131',
  '211412', // 103: Start A
  '211214', // 104: Start B
  '211232', // 105: Start C
  '2331112', // 106: Stop (13 modules)
];

export interface Code128Encoded {
  modules: Uint8Array; // 1 = black bar, 0 = white space (includes 10-module quiet zones)
  checksum: number;
  sanitized: string;
}

export function encodeCode128B(input: string): Code128Encoded {
  const sanitized = (input || 'LS-086')
    .split('')
    .map((ch) => {
      const c = ch.charCodeAt(0);
      return c >= 32 && c <= 126 ? ch : '-';
    })
    .join('');

  const codes: number[] = [104]; // Start Code B
  let checksum = 104;

  for (let i = 0; i < sanitized.length; i++) {
    const val = sanitized.charCodeAt(i) - 32;
    codes.push(val);
    checksum += val * (i + 1);
  }

  checksum %= 103;
  codes.push(checksum);
  codes.push(106); // Stop

  const quiet = 10;
  const bits: number[] = new Array(quiet).fill(0);

  for (const code of codes) {
    const pat = CODE128_PATTERNS[code];
    let isBar = true;
    for (let j = 0; j < pat.length; j++) {
      const width = Number(pat[j]);
      for (let w = 0; w < width; w++) {
        bits.push(isBar ? 1 : 0);
      }
      isBar = !isBar;
    }
  }

  for (let i = 0; i < quiet; i++) bits.push(0);

  return {
    modules: Uint8Array.from(bits),
    checksum,
    sanitized,
  };
}
