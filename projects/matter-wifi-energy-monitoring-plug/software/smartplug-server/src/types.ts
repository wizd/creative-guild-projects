export type PortType = "USB-C PD" | "DC 5.5x2.1";
export type FaultState = "NONE" | "OCP" | "OVP" | "UVP" | "OTP" | "STANDBY_CUTOFF";
export type ScheduleAction = "ON" | "OFF" | "TOGGLE";
export type AlertMetric = "power_w" | "current_a" | "voltage_v";
export type AlertOperator = "gt" | "lt";
export type AlertSeverity = "info" | "warning" | "critical";

export interface ChannelRecord {
  id: number;
  code: string;
  name: string;
  port_type: PortType;
  device_label: string;
  is_on: boolean;
  fault_state: FaultState;
  max_current_a: number;
  standby_enabled: boolean;
  standby_threshold_w: number;
  standby_duration_sec: number;
  standby_elapsed_sec: number;
  voltage_v: number;
  current_a: number;
  power_w: number;
  today_wh: number;
  total_wh: number;
  updated_at: string;
}

export interface TariffConfig {
  currency: string;
  mode: "tou" | "flat";
  flat_rate: number;
  peak_rate: number;
  shoulder_rate: number;
  valley_rate: number;
  peak_hours: number[];
  valley_hours: number[];
  updated_at: string;
}

export interface ScheduleRecord {
  id: number;
  channel_id: number;
  name: string;
  cron_expr: string;
  action: ScheduleAction;
  enabled: boolean;
  last_run_at: string | null;
  created_at: string;
}

export interface AlertRuleRecord {
  id: number;
  channel_id: number; // 0 = Total Strip, 1..4 = specific channel
  name: string;
  metric: AlertMetric;
  operator: AlertOperator;
  threshold_value: number;
  auto_cutoff: boolean;
  enabled: boolean;
  last_triggered_at: string | null;
  created_at: string;
}

export interface AlertEventRecord {
  id: number;
  rule_id: number | null;
  channel_id: number;
  severity: AlertSeverity;
  title: string;
  message: string;
  measured_value: number;
  acknowledged: boolean;
  created_at: string;
}

export interface ReportBucket {
  label: string;
  bucket_key: string;
  tier: "peak" | "shoulder" | "valley" | "mixed";
  ch1_kwh: number;
  ch2_kwh: number;
  ch3_kwh: number;
  ch4_kwh: number;
  total_kwh: number;
  cost: number;
}

export interface ReportResponse {
  range: "day" | "week" | "month";
  currency: string;
  total_kwh: number;
  total_cost: number;
  peak_kwh: number;
  shoulder_kwh: number;
  valley_kwh: number;
  buckets: ReportBucket[];
}

export interface LiveTickPoint {
  ts: number;
  label: string;
  total_w: number;
  ch_w: [number, number, number, number];
}
