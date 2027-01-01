export type PortId = 'C1' | 'C2' | 'C3' | 'C4';

export type AllocationMode = 'ai_dynamic' | 'single_100w' | 'night_quiet';

export type ThermalStage = 'NORMAL' | 'DERATE_STAGE1' | 'DERATE_STAGE2' | 'CRITICAL_SHUTDOWN';

export type ChargePhase =
  | 'IDLE'
  | 'NEGOTIATING'
  | 'FAST_CHARGE'
  | 'TAPER'
  | 'TRICKLE_FULL'
  | 'PROTECT_CUTOFF';

export type PdProtocol = 'NONE' | 'USB_5V' | 'QC4+' | 'PD 3.0' | 'PPS';

export type SimPreset = 'office_4dev' | 'peak_140w' | 'almost_full' | 'thermal_stress';

export interface PortPolicy {
  portId: PortId;
  label: string;
  enabled: boolean;
  maxPowerW: number;
  batteryProtectCutoff: boolean;
}

export interface SystemConfig {
  mode: AllocationMode;
  priorityPort: PortId;
  stage1TempC: number;
  stage2TempC: number;
  criticalTempC: number;
  webhookUrl: string;
  webhookEnabled: boolean;
  browserNotifyEnabled: boolean;
  simEnabled: boolean;
  simPreset: SimPreset;
  simSpeed: number;
}

export interface PortTelemetry {
  portId: PortId;
  label: string;
  connected: boolean;
  enabled: boolean;
  voltageV: number;
  currentA: number;
  powerW: number;
  allocatedLimitW: number;
  userMaxW: number;
  requestedMaxW: number;
  protocol: PdProtocol;
  phase: ChargePhase;
  socPct: number | null;
  batteryProtectCutoff: boolean;
  trickleSeconds: number;
}

export interface TelemetrySnapshot {
  ts: number;
  source: 'simulator' | 'esp32s3';
  inputVoltageV: number;
  inputVoltageOk: boolean;
  totalPowerW: number;
  effectiveBudgetW: number;
  mode: AllocationMode;
  priorityPort: PortId;
  tempAbC: number;
  tempCdC: number;
  maxTempC: number;
  fanPwmPct: number;
  fanRpm: number;
  thermalStage: ThermalStage;
  ntcFault: boolean;
  fanStallFault: boolean;
  ports: PortTelemetry[];
}

export interface NotificationRecord {
  id: number;
  ts: number;
  level: 'info' | 'warn' | 'critical';
  portId: PortId | null;
  eventType: 'TRICKLE_FULL' | 'BATTERY_CUTOFF' | 'THERMAL_DERATE' | 'THERMAL_CRITICAL' | 'WEBHOOK_TEST';
  title: string;
  message: string;
  webhookStatus: string;
  acknowledged: boolean;
}
