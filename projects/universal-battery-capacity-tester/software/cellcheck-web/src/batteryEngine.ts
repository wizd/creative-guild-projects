import type { ChannelTelemetry, Chemistry, ChemistrySpec, HealthGrade } from './types';

/** Validated colorblind-safe 4-channel categorical palette (dataviz validator PASS light & dark) */
export const CHANNEL_COLORS: Record<1 | 2 | 3 | 4, string> = {
  1: '#2563EB', // Blue
  2: '#D97706', // Amber
  3: '#0D9488', // Teal
  4: '#7C3AED', // Violet
};

export const CHEMISTRY_SPECS: Record<Chemistry, ChemistrySpec> = {
  LIION_3V7: {
    chem: 'LIION_3V7',
    labelZh: 'Li-ion 3.7V 锂电',
    labelEn: 'Li-ion 3.7V',
    nominalV: 3.7,
    fullV: 4.19,
    cutoffV: 3.0,
    defaultCurrentA: 0.8,
    defaultNominalMah: 2600,
    irGoodMax: 60,
    irFairMax: 110,
    irWarnMax: 180,
  },
  NIMH_1V2: {
    chem: 'NIMH_1V2',
    labelZh: 'NiMH 1.2V 镍氢',
    labelEn: 'NiMH 1.2V',
    nominalV: 1.2,
    fullV: 1.41,
    cutoffV: 0.9,
    defaultCurrentA: 0.5,
    defaultNominalMah: 2000,
    irGoodMax: 80,
    irFairMax: 150,
    irWarnMax: 260,
  },
  LIFEPO4_3V2: {
    chem: 'LIFEPO4_3V2',
    labelZh: 'LiFePO4 3.2V 铁锂',
    labelEn: 'LiFePO4 3.2V',
    nominalV: 3.2,
    fullV: 3.42,
    cutoffV: 2.5,
    defaultCurrentA: 0.5,
    defaultNominalMah: 1500,
    irGoodMax: 65,
    irFairMax: 120,
    irWarnMax: 200,
  },
  ALKALINE_1V5: {
    chem: 'ALKALINE_1V5',
    labelZh: 'Alkaline 1.5V 碱性',
    labelEn: 'Alkaline 1.5V',
    nominalV: 1.5,
    fullV: 1.56,
    cutoffV: 0.9,
    defaultCurrentA: 0.3,
    defaultNominalMah: 2200,
    irGoodMax: 200,
    irFairMax: 350,
    irWarnMax: 550,
  },
  UNKNOWN: {
    chem: 'UNKNOWN',
    labelZh: '未识别',
    labelEn: 'Unknown',
    nominalV: 0,
    fullV: 0,
    cutoffV: 0.9,
    defaultCurrentA: 0.3,
    defaultNominalMah: 1000,
    irGoodMax: 100,
    irFairMax: 200,
    irWarnMax: 350,
  },
};

export function clampCurrentA(val: number): number {
  return Math.max(0.1, Math.min(1.0, Math.round(val * 20) / 20));
}

export function computeTwoStepDcIrMohm(
  vLowV: number,
  iLowA: number,
  vHighV: number,
  iHighA: number,
  tareMohm = 0,
): number {
  const di = iHighA - iLowA;
  const dv = vLowV - vHighV;
  if (di < 0.05 || dv < 0) return -1;
  return Math.max(0, Number((((dv / di) * 1000) - tareMohm).toFixed(1)));
}

export function evaluateHealthGrade(
  chem: Chemistry,
  measuredMah: number,
  irMohm: number,
  nominalMahOverride?: number,
): HealthGrade {
  if (chem === 'UNKNOWN') return 'PENDING';
  const spec = CHEMISTRY_SPECS[chem];
  const nominal = nominalMahOverride && nominalMahOverride > 10 ? nominalMahOverride : spec.defaultNominalMah;
  const ratio = measuredMah / nominal;
  if (ratio < 0.45 || irMohm > spec.irWarnMax) return 'SCRAP';
  if (ratio >= 0.85 && irMohm <= spec.irGoodMax) return 'A';
  if (ratio >= 0.65 && irMohm <= spec.irFairMax) return 'B';
  return 'C';
}

export function computeFanPwmPercent(maxTempC: number): number {
  if (maxTempC < 35) return 0;
  if (maxTempC >= 55) return 100;
  return Math.round(30 + ((maxTempC - 35) / 20) * 70);
}

interface DemoCellPreset {
  ch: 1 | 2 | 3 | 4;
  label: string;
  cellFormFactor: string;
  chem: Chemistry;
  nominalMah: number;
  trueCapacityMah: number;
  trueIrMohm: number;
  defaultCurrentA: number;
}

export const DEMO_CELL_PRESETS: DemoCellPreset[] = [
  {
    ch: 1,
    label: 'CH1 · 18650 Li-ion',
    cellFormFactor: '18650-2600mAh',
    chem: 'LIION_3V7',
    nominalMah: 2600,
    trueCapacityMah: 2480,
    trueIrMohm: 34.5,
    defaultCurrentA: 0.8,
  },
  {
    ch: 2,
    label: 'CH2 · AA NiMH',
    cellFormFactor: 'AA-2000mAh (Aged)',
    chem: 'NIMH_1V2',
    nominalMah: 2000,
    trueCapacityMah: 1540,
    trueIrMohm: 96.0,
    defaultCurrentA: 0.5,
  },
  {
    ch: 3,
    label: 'CH3 · 18650 LiFePO4',
    cellFormFactor: '18650-1500mAh',
    chem: 'LIFEPO4_3V2',
    nominalMah: 1500,
    trueCapacityMah: 1415,
    trueIrMohm: 47.0,
    defaultCurrentA: 0.5,
  },
  {
    ch: 4,
    label: 'CH4 · AA Alkaline',
    cellFormFactor: 'AA-2200mAh (Worn)',
    chem: 'ALKALINE_1V5',
    nominalMah: 2200,
    trueCapacityMah: 740,
    trueIrMohm: 372.0,
    defaultCurrentA: 0.3,
  },
];

/** Physics-shaped open-circuit voltage curve V_ocv(dod) where dod in [0, 1.05] */
export function modelOpenCircuitVoltage(chem: Chemistry, dod: number): number {
  const x = Math.max(0, Math.min(1.06, dod));
  switch (chem) {
    case 'LIION_3V7': {
      // Classic NMC 18650 curve: 4.19V -> 3.68V gentle slope -> steep knee to 3.00V
      const initialDrop = 0.24 * Math.exp(-x * 16);
      const midSlope = 3.95 - 0.52 * x;
      const knee = x > 0.84 ? Math.pow((x - 0.84) / 0.16, 2.3) * 0.56 : 0;
      return Math.max(2.6, midSlope + initialDrop - knee);
    }
    case 'LIFEPO4_3V2': {
      // Ultra-flat 3.28V plateau -> sharp knee at 92% DoD -> 2.50V
      const top = 0.16 * Math.exp(-x * 24);
      const plateau = 3.31 - 0.12 * x;
      const knee = x > 0.88 ? Math.pow((x - 0.88) / 0.12, 2.6) * 0.72 : 0;
      return Math.max(2.2, plateau + top - knee);
    }
    case 'NIMH_1V2': {
      // Flat 1.24V plateau -> steep end knee to 0.90V
      const top = 0.15 * Math.exp(-x * 18);
      const plateau = 1.27 - 0.14 * x;
      const knee = x > 0.85 ? Math.pow((x - 0.85) / 0.15, 2.2) * 0.30 : 0;
      return Math.max(0.75, plateau + top - knee);
    }
    case 'ALKALINE_1V5': {
      // Continuously sloping alkaline voltage curve
      const slope = 1.56 - 0.52 * Math.pow(x, 0.85);
      const knee = x > 0.82 ? Math.pow((x - 0.82) / 0.18, 2.0) * 0.18 : 0;
      return Math.max(0.7, slope - knee);
    }
    default:
      return 0;
  }
}

export class OfflineBatterySimulator {
  private channels: ChannelTelemetry[] = [];
  private presets = new Map<number, DemoCellPreset>();
  private tickCounter = 0;

  constructor() {
    this.reset();
  }

  public reset(): void {
    this.tickCounter = 0;
    this.presets.clear();
    this.channels = DEMO_CELL_PRESETS.map((p) => {
      this.presets.set(p.ch, { ...p });
      const spec = CHEMISTRY_SPECS[p.chem];
      const ocv = Number(modelOpenCircuitVoltage(p.chem, 0).toFixed(3));
      return {
        ch: p.ch,
        label: p.label,
        cellFormFactor: p.cellFormFactor,
        color: CHANNEL_COLORS[p.ch],
        state: 'DETECTING',
        chem: p.chem,
        grade: 'PENDING',
        voltageV: ocv,
        currentA: 0,
        targetCurrentA: p.defaultCurrentA,
        cutoffV: spec.cutoffV,
        irMohm: 0,
        capacityMah: 0,
        nominalMah: p.nominalMah,
        energyWh: 0,
        tempC: 25.2,
        elapsedSec: 0,
        visible: true,
        curve: [{ tMin: 0, voltageV: ocv, currentA: 0, capacityMah: 0, energyWh: 0, tempC: 25.2 }],
      };
    });
  }

  public getChannels(): ChannelTelemetry[] {
    return this.channels;
  }

  public getMaxTempC(): number {
    return Math.max(...this.channels.map((c) => c.tempC), 25.0);
  }

  public getFanPercent(): number {
    return computeFanPwmPercent(this.getMaxTempC());
  }

  public setChannelCurrent(ch: 1 | 2 | 3 | 4, currentA: number): void {
    const slot = this.channels[ch - 1];
    if (!slot) return;
    slot.targetCurrentA = clampCurrentA(currentA);
  }

  public setChannelChemistry(ch: 1 | 2 | 3 | 4, chem: Chemistry): void {
    const slot = this.channels[ch - 1];
    const preset = this.presets.get(ch);
    if (!slot || !preset || chem === 'UNKNOWN') return;
    const spec = CHEMISTRY_SPECS[chem];
    slot.chem = chem;
    slot.cutoffV = spec.cutoffV;
    slot.nominalMah = spec.defaultNominalMah;
    preset.chem = chem;
    preset.nominalMah = spec.defaultNominalMah;
  }

  public startChannel(ch: 1 | 2 | 3 | 4): void {
    const slot = this.channels[ch - 1];
    const preset = this.presets.get(ch);
    if (!slot || !preset) return;
    if (slot.state === 'DONE' || slot.state === 'EMPTY' || slot.state === 'DETECTING') {
      const ocv = Number(modelOpenCircuitVoltage(slot.chem, 0).toFixed(3));
      slot.capacityMah = 0;
      slot.energyWh = 0;
      slot.elapsedSec = 0;
      slot.grade = 'PENDING';
      slot.irMohm = preset.trueIrMohm;
      slot.voltageV = ocv;
      slot.currentA = slot.targetCurrentA;
      slot.state = 'DISCHARGING';
      slot.curve = [{ tMin: 0, voltageV: ocv, currentA: slot.targetCurrentA, capacityMah: 0, energyWh: 0, tempC: 25.5 }];
    }
  }

  public stopChannel(ch: 1 | 2 | 3 | 4): void {
    const slot = this.channels[ch - 1];
    if (!slot) return;
    if (slot.state === 'DISCHARGING' || slot.state === 'IR_MEASURING') {
      slot.state = 'DONE';
      slot.currentA = 0;
      if (slot.capacityMah > 0) {
        slot.grade = evaluateHealthGrade(slot.chem, slot.capacityMah, slot.irMohm, slot.nominalMah);
      }
    }
  }

  public scanIrChannel(ch: 1 | 2 | 3 | 4): void {
    const slot = this.channels[ch - 1];
    const preset = this.presets.get(ch);
    if (!slot || !preset) return;
    const ocv = modelOpenCircuitVoltage(slot.chem, slot.capacityMah / preset.trueCapacityMah);
    const vLow = ocv - 0.1 * (preset.trueIrMohm / 1000);
    const vHigh = ocv - 0.5 * (preset.trueIrMohm / 1000);
    slot.irMohm = computeTwoStepDcIrMohm(vLow, 0.1, vHigh, 0.5, 0);
  }

  public startAll(): void {
    for (const c of this.channels) {
      if (c.state !== 'DISCHARGING') {
        this.startChannel(c.ch);
      }
    }
  }

  public advance(simSeconds: number): boolean {
    let anyActive = false;
    this.tickCounter++;
    const dtHours = simSeconds / 3600;

    for (const slot of this.channels) {
      const preset = this.presets.get(slot.ch)!;
      if (slot.state !== 'DISCHARGING') {
        // Cool down gently toward 25.2C
        slot.tempC = Number(Math.max(25.2, slot.tempC - 0.12 * (simSeconds / 10)).toFixed(1));
        continue;
      }
      anyActive = true;
      const iA = slot.targetCurrentA;
      slot.currentA = iA;
      // Realistic IR growth near end of discharge
      const dod = slot.capacityMah / preset.trueCapacityMah;
      const dynamicIr = preset.trueIrMohm * (1 + 0.35 * Math.pow(Math.max(0, dod), 3));
      const ocv = modelOpenCircuitVoltage(slot.chem, dod);
      const ripple = Math.sin(this.tickCounter * 0.7 + slot.ch * 1.9) * 0.002;
      const vLoad = Math.max(0.4, ocv - iA * (dynamicIr / 1000) + ripple);

      // Integrate mAh and Wh
      const dMah = iA * 1000 * dtHours;
      const dWh = vLoad * iA * dtHours;
      slot.capacityMah = Number((slot.capacityMah + dMah).toFixed(1));
      slot.energyWh = Number((slot.energyWh + dWh).toFixed(3));
      slot.elapsedSec += simSeconds;
      slot.voltageV = Number(vLoad.toFixed(3));

      // Thermal model: P_resistor = I^2 * 1 Ohm + P_mosfet = I * (V - I*1)
      const heatW = vLoad * iA;
      const eqTemp = 25.5 + heatW * 6.8 + (preset.trueIrMohm > 250 ? 4.5 : 0);
      slot.tempC = Number((slot.tempC + (eqTemp - slot.tempC) * Math.min(1, simSeconds / 90)).toFixed(1));

      // Append curve sample (keep up to ~160 points per channel)
      const lastPt = slot.curve[slot.curve.length - 1];
      if (!lastPt || slot.capacityMah - lastPt.capacityMah >= preset.trueCapacityMah / 95 || vLoad <= slot.cutoffV) {
        slot.curve.push({
          tMin: Number((slot.elapsedSec / 60).toFixed(1)),
          voltageV: slot.voltageV,
          currentA: iA,
          capacityMah: slot.capacityMah,
          energyWh: slot.energyWh,
          tempC: slot.tempC,
        });
      }

      if (vLoad <= slot.cutoffV || slot.capacityMah >= preset.trueCapacityMah * 1.04) {
        slot.voltageV = slot.cutoffV;
        slot.currentA = 0;
        slot.state = 'DONE';
        slot.grade = evaluateHealthGrade(slot.chem, slot.capacityMah, slot.irMohm, slot.nominalMah);
      }
    }
    return anyActive;
  }

  public runToCompletion(): void {
    this.startAll();
    let guard = 0;
    while (this.advance(120) && guard < 400) {
      guard++;
    }
  }
}
