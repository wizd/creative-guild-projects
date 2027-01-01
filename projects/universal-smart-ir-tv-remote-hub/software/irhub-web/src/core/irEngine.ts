export type IrProtocol = 'NEC' | 'SONY_SIRC' | 'RC5' | 'RC6' | 'SAMSUNG32' | 'AC_RAW';

export interface IrPulsePair {
  markUs: number;
  spaceUs: number;
}

export interface IrCommandSpec {
  protocol: IrProtocol;
  address: number;
  command: number;
  bits?: number;
  carrierHz: number;
  rawCompact?: string;
}

export interface RemoteButton {
  id: string;
  label: string;
  icon: string;
  col: number; // 0..3 grid column
  row: number; // 0..5 grid row
  colSpan?: number;
  accent: 'neutral' | 'crimson' | 'cyan' | 'amber' | 'emerald';
  ir: IrCommandSpec;
}

export interface RemotePanel {
  id: string;
  name: string;
  room: string;
  deviceType: 'tv' | 'ac' | 'audio' | 'custom';
  buttons: RemoteButton[];
}

export interface MacroStep {
  id: string;
  label: string;
  delayAfterMs: number;
  ir: IrCommandSpec;
}

export interface SceneMacro {
  id: string;
  name: string;
  scheduleEnabled: boolean;
  scheduleTime: string; // HH:MM
  steps: MacroStep[];
}

export interface ClimateRule {
  enabled: boolean;
  coolOnTempC: number;
  coolOffTempC: number;
  targetTempC: number;
  acCooling: boolean;
}

export interface TelemetryEvent {
  id: string;
  timestamp: string;
  direction: 'TX' | 'RX' | 'AUTO' | 'MACRO';
  label: string;
  protocol: IrProtocol;
  carrierHz: number;
  hexSummary: string;
  pulses: IrPulsePair[];
}

export function defaultCarrierHz(protocol: IrProtocol): number {
  switch (protocol) {
    case 'SONY_SIRC':
      return 40000;
    case 'RC5':
    case 'RC6':
      return 36000;
    default:
      return 38000;
  }
}

export function formatIrHex(ir: IrCommandSpec): string {
  if (ir.protocol === 'AC_RAW') {
    const count = ir.rawCompact ? ir.rawCompact.split(';').length : 68;
    return `RAW(${count} segs @ ${(ir.carrierHz / 1000).toFixed(0)}kHz)`;
  }
  const addrHex = ir.address.toString(16).toUpperCase().padStart(ir.address > 0xff ? 4 : 2, '0');
  const cmdHex = ir.command.toString(16).toUpperCase().padStart(2, '0');
  return `${ir.protocol} 0x${addrHex}:0x${cmdHex}`;
}

/**
 * Generates authentic protocol pulse timings matching the C++17 ESP-IDF RMT firmware.
 */
export function encodeProtocolPulses(ir: IrCommandSpec): IrPulsePair[] {
  const syms: IrPulsePair[] = [];
  if (ir.protocol === 'NEC' || ir.protocol === 'SAMSUNG32') {
    const isSamsung = ir.protocol === 'SAMSUNG32';
    const addrLo = ir.address & 0xff;
    const addrHi = isSamsung
      ? addrLo
      : ir.address > 0xff
        ? (ir.address >> 8) & 0xff
        : ~addrLo & 0xff;
    const cmd = ir.command & 0xff;
    const cmdInv = ~cmd & 0xff;
    const payload =
      (addrLo | (addrHi << 8) | (cmd << 16) | ((cmdInv << 24) >>> 0)) >>> 0;

    syms.push({ markUs: isSamsung ? 4500 : 9000, spaceUs: 4500 });
    for (let i = 0; i < 32; i++) {
      const bit = (payload >>> i) & 1;
      syms.push({ markUs: 562, spaceUs: bit ? 1687 : 562 });
    }
    syms.push({ markUs: 562, spaceUs: 10000 });
    return syms;
  }

  if (ir.protocol === 'SONY_SIRC') {
    const bits = ir.bits === 15 || ir.bits === 20 ? ir.bits : 12;
    const payload = (ir.command & 0x7f) | ((ir.address & 0x1fff) << 7);
    syms.push({ markUs: 2400, spaceUs: 600 });
    for (let i = 0; i < bits; i++) {
      const bit = (payload >>> i) & 1;
      syms.push({ markUs: bit ? 1200 : 600, spaceUs: i === bits - 1 ? 12000 : 600 });
    }
    return syms;
  }

  if (ir.protocol === 'RC5') {
    const word = (1 << 13) | (1 << 12) | ((ir.address & 0x1f) << 6) | (ir.command & 0x3f);
    for (let b = 13; b >= 0; b--) {
      const bit = (word >>> b) & 1;
      syms.push({ markUs: 889, spaceUs: bit ? 889 : 1778 });
    }
    return syms;
  }

  if (ir.protocol === 'RC6') {
    syms.push({ markUs: 2666, spaceUs: 889 });
    const payload = ((ir.address & 0xff) << 8) | (ir.command & 0xff);
    for (let b = 15; b >= 0; b--) {
      const bit = (payload >>> b) & 1;
      syms.push({ markUs: bit ? 888 : 444, spaceUs: bit ? 444 : 888 });
    }
    return syms;
  }

  // AC_RAW compact decode or synthetic realistic inverter AC frame
  if (ir.rawCompact && ir.rawCompact.startsWith('RAW:')) {
    const parts = ir.rawCompact.split(':');
    if (parts.length >= 3) {
      for (const seg of parts[2].split(';')) {
        const [pairStr, repStr] = seg.split('*');
        const [mStr, sStr] = pairStr.split(',');
        const m = Number(mStr) * 10;
        const s = Number(sStr) * 10;
        const rep = repStr ? Math.min(Number(repStr), 64) : 1;
        if (Number.isFinite(m) && Number.isFinite(s) && m > 0) {
          for (let r = 0; r < rep; r++) {
            syms.push({ markUs: m, spaceUs: s });
          }
        }
      }
      if (syms.length > 0) return syms;
    }
  }

  syms.push({ markUs: 3400, spaceUs: 1700 });
  const seed = (ir.address * 31 + ir.command * 17) & 0xff;
  for (let i = 0; i < 48; i++) {
    const bit = ((seed + i * 7) % 5) < 2;
    syms.push({ markUs: 450, spaceUs: bit ? 1300 : 450 });
  }
  syms.push({ markUs: 450, spaceUs: 20000 });
  return syms;
}

export function evaluateClimateLinkage(
  rule: ClimateRule,
  tempC: number
): { action: 'NONE' | 'COOL_ON' | 'AC_OFF'; nextCooling: boolean } {
  if (!rule.enabled) {
    return { action: 'NONE', nextCooling: rule.acCooling };
  }
  if (!rule.acCooling && tempC >= rule.coolOnTempC) {
    return { action: 'COOL_ON', nextCooling: true };
  }
  if (rule.acCooling && tempC <= rule.coolOffTempC) {
    return { action: 'AC_OFF', nextCooling: false };
  }
  return { action: 'NONE', nextCooling: rule.acCooling };
}

export function moveButtonToCell(
  buttons: RemoteButton[],
  buttonId: string,
  targetCol: number,
  targetRow: number
): RemoteButton[] {
  const moving = buttons.find((b) => b.id === buttonId);
  if (!moving) return buttons;

  const occupant = buttons.find(
    (b) => b.id !== buttonId && b.col === targetCol && b.row === targetRow
  );

  return buttons.map((btn) => {
    if (btn.id === buttonId) {
      return { ...btn, col: targetCol, row: targetRow };
    }
    if (occupant && btn.id === occupant.id) {
      return { ...btn, col: moving.col, row: moving.row };
    }
    return btn;
  });
}
