export type Chemistry = 'UNKNOWN' | 'NIMH_1V2' | 'ALKALINE_1V5' | 'LIFEPO4_3V2' | 'LIION_3V7';

export type ChannelState =
  | 'EMPTY'
  | 'REVERSE_POLARITY'
  | 'DETECTING'
  | 'IR_MEASURING'
  | 'DISCHARGING'
  | 'DONE'
  | 'FAULT_OVERTEMP'
  | 'FAULT_OVERCURRENT';

export type HealthGrade = 'PENDING' | 'A' | 'B' | 'C' | 'SCRAP';

export type XAxisMetric = 'mah' | 'wh' | 'min';

export interface CurvePoint {
  tMin: number;
  voltageV: number;
  currentA: number;
  capacityMah: number;
  energyWh: number;
  tempC: number;
}

export interface ChannelTelemetry {
  ch: 1 | 2 | 3 | 4;
  label: string;
  cellFormFactor: string;
  color: string;
  state: ChannelState;
  chem: Chemistry;
  grade: HealthGrade;
  voltageV: number;
  currentA: number;
  targetCurrentA: number;
  cutoffV: number;
  irMohm: number;
  capacityMah: number;
  nominalMah: number;
  energyWh: number;
  tempC: number;
  elapsedSec: number;
  visible: boolean;
  curve: CurvePoint[];
}

export interface TelemetryFrame {
  type: 'telemetry';
  ts_ms: number;
  fan_pct: number;
  channels: Array<{
    ch: number;
    state: ChannelState;
    chem: Chemistry;
    v_mv: number;
    i_ma: number;
    target_ma?: number;
    ir_mohm: number;
    mah: number;
    wh: number;
    temp_c: number;
    elapsed_ms?: number;
    grade: HealthGrade;
  }>;
}

export interface ChemistrySpec {
  chem: Chemistry;
  labelZh: string;
  labelEn: string;
  nominalV: number;
  fullV: number;
  cutoffV: number;
  defaultCurrentA: number;
  defaultNominalMah: number;
  irGoodMax: number;
  irFairMax: number;
  irWarnMax: number;
}
