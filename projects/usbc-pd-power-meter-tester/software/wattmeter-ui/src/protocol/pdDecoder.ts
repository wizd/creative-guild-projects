// USB-PD 3.0 SPR / PD 3.1 EPR PDO & SOP' E-Marker Decoder + Cable Impedance Diagnostics

export type PdoKind = 'FIXED' | 'PPS' | 'EPR_AVS' | 'VARIABLE' | 'BATTERY';

export interface DecodedPdo {
  index: number;
  kind: PdoKind;
  minVoltageV: number;
  maxVoltageV: number;
  maxCurrentA: number;
  maxPowerW: number;
  epr: boolean;
  rawHex: string;
}

export interface CableEMarker {
  present: boolean;
  activeCable: boolean;
  eprCapable: boolean;
  vendorId: string;
  productId: string;
  maxCurrentA: number;
  maxVoltageV: number;
  maxPowerW: number;
  usbSpeedLabel: string;
  lengthEstimate: string;
}

export interface CableImpedanceVerdict {
  resistanceMohm: number;
  dropAt3AV: number;
  dropAt5AV: number;
  copperLossAt5AW: number;
  grade: 'PASS' | 'WARN' | 'FAIL';
  label: string;
  detail: string;
}

export function decodeSourcePdo(raw: number, index: number): DecodedPdo {
  const u = raw >>> 0;
  const rawHex = '0x' + u.toString(16).toUpperCase().padStart(8, '0');
  const supplyType = (u >>> 30) & 0x3;

  if (supplyType === 0) {
    const vMv = ((u >>> 10) & 0x3ff) * 50;
    const iMa = (u & 0x3ff) * 10;
    const eprBit = ((u >>> 23) & 0x1) !== 0;
    return {
      index,
      kind: 'FIXED',
      minVoltageV: vMv / 1000,
      maxVoltageV: vMv / 1000,
      maxCurrentA: iMa / 1000,
      maxPowerW: Number(((vMv * iMa) / 1_000_000).toFixed(1)),
      epr: eprBit || vMv > 20000,
      rawHex,
    };
  }

  if (supplyType === 3) {
    const sub = (u >>> 28) & 0x3;
    if (sub === 0) {
      const maxV = (((u >>> 17) & 0xff) * 100) / 1000;
      const minV = (((u >>> 8) & 0xff) * 100) / 1000;
      const maxA = ((u & 0x7f) * 50) / 1000;
      return {
        index,
        kind: 'PPS',
        minVoltageV: minV,
        maxVoltageV: maxV,
        maxCurrentA: maxA,
        maxPowerW: Number((maxV * maxA).toFixed(1)),
        epr: false,
        rawHex,
      };
    }
    const maxV = (((u >>> 17) & 0x1ff) * 100) / 1000;
    const minV = (((u >>> 8) & 0xff) * 100) / 1000;
    const pdpW = u & 0xff;
    return {
      index,
      kind: 'EPR_AVS',
      minVoltageV: minV,
      maxVoltageV: maxV,
      maxCurrentA: maxV > 0 ? Number((pdpW / maxV).toFixed(2)) : 0,
      maxPowerW: pdpW,
      epr: true,
      rawHex,
    };
  }

  return {
    index,
    kind: supplyType === 1 ? 'BATTERY' : 'VARIABLE',
    minVoltageV: (((u >>> 10) & 0x3ff) * 50) / 1000,
    maxVoltageV: (((u >>> 20) & 0x3ff) * 50) / 1000,
    maxCurrentA: supplyType === 2 ? ((u & 0x3ff) * 10) / 1000 : 0,
    maxPowerW: supplyType === 1 ? ((u & 0x3ff) * 250) / 1000 : 0,
    epr: false,
    rawHex,
  };
}

export function decodeEMarkerVdos(vdos: readonly number[]): CableEMarker {
  if (vdos.length < 5) {
    return {
      present: false,
      activeCable: false,
      eprCapable: false,
      vendorId: 'N/A',
      productId: 'N/A',
      maxCurrentA: 3,
      maxVoltageV: 20,
      maxPowerW: 60,
      usbSpeedLabel: 'USB 2.0 (No E-Marker)',
      lengthEstimate: 'Unknown',
    };
  }
  const vdmHdr = vdos[0] >>> 0;
  const structured = ((vdmHdr >>> 15) & 1) === 1;
  const cmdType = (vdmHdr >>> 6) & 0x3;
  const cmd = vdmHdr & 0x1f;
  const idHdr = vdos[1] >>> 0;
  const prodType = (idHdr >>> 27) & 0x7;
  if (!structured || cmdType !== 1 || cmd !== 1 || (prodType !== 3 && prodType !== 4)) {
    return {
      present: false,
      activeCable: false,
      eprCapable: false,
      vendorId: 'N/A',
      productId: 'N/A',
      maxCurrentA: 3,
      maxVoltageV: 20,
      maxPowerW: 60,
      usbSpeedLabel: 'USB 2.0 (No E-Marker)',
      lengthEstimate: 'Unknown',
    };
  }

  const prodVdo = vdos[3] >>> 0;
  const cableVdo = vdos[4] >>> 0;
  const currCode = (cableVdo >>> 5) & 0x3;
  const maxCurrentA = currCode === 2 ? 5 : 3;
  const voltCode = (cableVdo >>> 9) & 0x3;
  const eprBit = ((cableVdo >>> 11) & 0x1) === 1;

  let maxVoltageV = [20, 28, 36, 48][voltCode] ?? 20;
  const eprCapable = eprBit || maxVoltageV > 20;
  if (eprBit && maxVoltageV < 28) maxVoltageV = 48;

  const speedMap: Record<number, string> = {
    0: 'USB 2.0 Only (480 Mbps)',
    1: 'USB 3.2 Gen 1 (5 Gbps)',
    2: 'USB 3.2 Gen 2 (10 Gbps)',
    3: 'USB4 Gen 3 (40 Gbps)',
    4: 'USB4 Gen 4 (80 Gbps)',
  };
  const latency = (cableVdo >>> 13) & 0xf;
  const lengthMap: Record<number, string> = {
    1: '< 1.0 m',
    2: '1.0 – 2.0 m',
    3: '2.0 – 3.0 m',
    4: '3.0 – 4.0 m',
  };

  return {
    present: true,
    activeCable: prodType === 4,
    eprCapable,
    vendorId: '0x' + (idHdr & 0xffff).toString(16).toUpperCase().padStart(4, '0'),
    productId: '0x' + ((prodVdo >>> 16) & 0xffff).toString(16).toUpperCase().padStart(4, '0'),
    maxCurrentA,
    maxVoltageV,
    maxPowerW: maxVoltageV * maxCurrentA,
    usbSpeedLabel: speedMap[cableVdo & 0x7] ?? 'Unknown Speed',
    lengthEstimate: lengthMap[latency] ?? 'Standard',
  };
}

export function evaluateCableImpedance(
  resistanceMohm: number,
  emarker: CableEMarker
): CableImpedanceVerdict {
  const dropAt3AV = (resistanceMohm / 1000) * 3;
  const dropAt5AV = (resistanceMohm / 1000) * 5;
  const copperLossAt5AW = (resistanceMohm / 1000) * 25;

  // USB-IF Type-C spec max VBUS+GND loop IR drop: 750 mV at rated current (<= 150 mOhm for 5A EPR)
  if (resistanceMohm <= 130 && emarker.present && emarker.maxCurrentA >= 5) {
    return {
      resistanceMohm,
      dropAt3AV,
      dropAt5AV,
      copperLossAt5AW,
      grade: 'PASS',
      label: emarker.eprCapable ? 'EPR 5A Pass' : 'SPR 5A Pass',
      detail: `Low loop impedance (${resistanceMohm} mΩ). Safe for continuous 5A operation (${copperLossAt5AW.toFixed(2)} W I²R loss).`,
    };
  }
  if (resistanceMohm <= 210) {
    return {
      resistanceMohm,
      dropAt3AV,
      dropAt5AV,
      copperLossAt5AW,
      grade: 'WARN',
      label: emarker.present ? 'Elevated R_cable' : '3A Non-E-Marker',
      detail: `Moderate voltage sag (${dropAt3AV.toFixed(2)} V @ 3A). Limit to ≤ 60W (3A) charging.`,
    };
  }
  return {
    resistanceMohm,
    dropAt3AV,
    dropAt5AV,
    copperLossAt5AW,
    grade: 'FAIL',
    label: 'High-R Cable Fault',
    detail: `Excessive resistance (${resistanceMohm} mΩ → ${dropAt5AV.toFixed(2)} V sag @ 5A, ${copperLossAt5AW.toFixed(1)} W heat). Replace cable.`,
  };
}
