/**
 * AutoScan OBD2 — ISO 15765-4 / ELM327 Protocol Parser & Encoder (Pure TypeScript)
 * Mirrors firmware/components/obd2_core/ for 1:1 protocol fidelity.
 */

export interface PidSample {
  timestamp: number;
  rpm: number;          // Mode 01 PID 0C (rpm)
  speedKmh: number;     // Mode 01 PID 0D (km/h)
  coolantC: number;     // Mode 01 PID 05 (°C)
  throttlePct: number;  // Mode 01 PID 11 (%)
  mapKpa: number;       // Mode 01 PID 0B (kPa)
  stftPct: number;      // Mode 01 PID 06 (%)
  engineLoadPct: number;// Mode 01 PID 04 (%)
  iatC: number;         // Mode 01 PID 0F (°C)
  batteryV: number;     // Mode 01 PID 42 / ATRV (V)
}

export interface DecodedPid {
  pid: number;
  value: number;
  unit: string;
}

export function parseHexBytes(raw: string): number[] {
  const cleaned = raw
    .replace(/>/g, ' ')
    .replace(/\r|\n/g, ' ')
    .replace(/SEARCHING\.\.\./gi, ' ')
    .trim();
  if (!cleaned || /NO DATA|ERROR|\?|UNABLE TO CONNECT/i.test(cleaned)) {
    return [];
  }
  const tokens = cleaned.split(/\s+/).filter(Boolean);
  const bytes: number[] = [];
  for (const tok of tokens) {
    // Skip optional 11-bit/29-bit CAN header tokens like 7E8 or 18DAF110
    if (tok.length === 3 || tok.length === 8) {
      if (/^[0-9A-Fa-f]+$/.test(tok)) continue;
    }
    if (/^[0-9A-Fa-f]{2}$/.test(tok)) {
      bytes.push(parseInt(tok, 16));
    } else if (/^[0-9A-Fa-f]+$/.test(tok) && tok.length % 2 === 0) {
      for (let i = 0; i < tok.length; i += 2) {
        bytes.push(parseInt(tok.slice(i, i + 2), 16));
      }
    }
  }
  return bytes;
}

export function decodeMode01Response(raw: string): DecodedPid | null {
  const b = parseHexBytes(raw);
  const idx = b.indexOf(0x41);
  if (idx < 0 || idx + 2 >= b.length) return null;
  const pid = b[idx + 1];
  const a = b[idx + 2];
  const c = idx + 3 < b.length ? b[idx + 3] : 0;

  switch (pid) {
    case 0x04:
      return { pid, value: Number(((a * 100) / 255).toFixed(1)), unit: '%' };
    case 0x05:
      return { pid, value: a - 40, unit: '°C' };
    case 0x06:
      return { pid, value: Number((((a - 128) * 100) / 128).toFixed(1)), unit: '%' };
    case 0x0b:
      return { pid, value: a, unit: 'kPa' };
    case 0x0c:
      if (idx + 3 >= b.length) return null;
      return { pid, value: Math.round(((a << 8) | c) / 4), unit: 'rpm' };
    case 0x0d:
      return { pid, value: a, unit: 'km/h' };
    case 0x0f:
      return { pid, value: a - 40, unit: '°C' };
    case 0x11:
      return { pid, value: Number(((a * 100) / 255).toFixed(1)), unit: '%' };
    case 0x42:
      if (idx + 3 >= b.length) return null;
      return { pid, value: Number((((a << 8) | c) / 1000).toFixed(2)), unit: 'V' };
    default:
      return null;
  }
}

export function formatDtcWord(word: number): string | null {
  if (word === 0) return null;
  const prefixes = ['P', 'C', 'B', 'U'] as const;
  const sys = (word >> 14) & 0x03;
  const d1 = (word >> 12) & 0x03;
  const d2 = ((word >> 8) & 0x0f).toString(16).toUpperCase();
  const d3 = ((word >> 4) & 0x0f).toString(16).toUpperCase();
  const d4 = (word & 0x0f).toString(16).toUpperCase();
  return `${prefixes[sys]}${d1}${d2}${d3}${d4}`;
}

export function decodeMode03Response(raw: string): string[] {
  const b = parseHexBytes(raw);
  const idx = b.indexOf(0x43);
  if (idx < 0) return [];
  const payload = b.slice(idx);
  let offset = 1;
  if (payload.length % 2 === 0) {
    const declared = payload[1];
    if (declared === 0 || 2 + declared * 2 <= payload.length) {
      offset = 2;
    }
  }
  const codes: string[] = [];
  for (let i = offset; i + 1 < payload.length; i += 2) {
    const word = (payload[i] << 8) | payload[i + 1];
    const code = formatDtcWord(word);
    if (code && !codes.includes(code)) {
      codes.push(code);
    }
  }
  return codes;
}

export function encodeDtcWord(code: string): number {
  const m = /^([PCBU])([0-3])([0-9A-F])([0-9A-F])([0-9A-F])$/i.exec(code.trim());
  if (!m) return 0;
  const prefixes: Record<string, number> = { P: 0, C: 1, B: 2, U: 3 };
  const sys = prefixes[m[1].toUpperCase()];
  const d1 = parseInt(m[2], 10);
  const d2 = parseInt(m[3], 16);
  const d3 = parseInt(m[4], 16);
  const d4 = parseInt(m[5], 16);
  return (sys << 14) | (d1 << 12) | (d2 << 8) | (d3 << 4) | d4;
}

export function checkMode04Safety(
  rpm: number,
  speedKmh: number,
  koeoConfirmed: boolean
): { allowed: boolean; reasonZh: string; reasonEn: string } {
  if (speedKmh > 0.5) {
    return {
      allowed: false,
      reasonZh: '车辆正在行驶中，严禁清除故障码！请靠边停车并熄火后再操作。',
      reasonEn: 'Vehicle is moving. Clearing DTCs while driving is blocked for safety.',
    };
  }
  if (rpm > 50) {
    return {
      allowed: false,
      reasonZh: '检测到发动机仍在运转 (RPM > 0)。请先熄火，将钥匙拧至 ON/ACC 通电不启动状态 (KOEO) 后再清码。',
      reasonEn: 'Engine is running (RPM > 0). Turn engine OFF and set Ignition ON (KOEO) before clearing.',
    };
  }
  if (!koeoConfirmed) {
    return {
      allowed: false,
      reasonZh: '请勾选确认「当前为熄火通电状态 (KOEO)」安全提示。',
      reasonEn: 'Please confirm Ignition ON, Engine OFF (KOEO) safety checkbox.',
    };
  }
  return {
    allowed: true,
    reasonZh: '已通过熄火通电 (KOEO) 安全互锁校验。',
    reasonEn: 'KOEO safety interlock verified.',
  };
}
