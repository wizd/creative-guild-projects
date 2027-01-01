export type HvacMode = 'off' | 'heat' | 'cool' | 'auto' | 'fan_only';
export type HvacAction = 'idle' | 'heating' | 'cooling' | 'fan' | 'locked_out';
export type PresetMode = 'schedule' | 'hold' | 'eco_away';

export interface RelayState {
  w_heat: boolean;
  y_cool: boolean;
  g_fan: boolean;
  ob_reversing: boolean;
}

export interface ThermostatState {
  mode: HvacMode;
  action: HvacAction;
  preset: PresetMode;
  target_temp_c: number;
  heat_target_c: number;
  cool_target_c: number;
  eco_heat_c: number;
  eco_cool_c: number;
  hysteresis_c: number;
  min_compressor_off_s: number;
  lockout_remaining_s: number;
  last_cool_off_epoch_s: number;
  last_heat_off_epoch_s: number;
  sim_epoch_s: number;
  fused_temp_c: number;
  fused_humidity_rh: number;
  local_raw_temp_c: number;
  local_comp_temp_c: number;
  backlight_duty: number;
  proximity_awake: boolean;
  relays: RelayState;
  dock_connected: boolean;
  updated_at: string;
}

export interface ScheduleBlock {
  id?: number;
  day_of_week: number; // 0 = Mon .. 6 = Sun
  start_minute: number; // 0..1439
  label: string;
  heat_c: number;
  cool_c: number;
  eco: boolean;
}

export interface RoomProbe {
  id: number;
  name: string;
  room_key: string;
  is_local: boolean;
  temp_c: number;
  humidity_rh: number;
  weight: number;
  occupied: boolean;
  enabled: boolean;
  battery_pct: number;
  last_seen_epoch_s: number;
}

export interface TelemetryPoint {
  id?: number;
  hour_index: number; // 0..23
  label: string; // "00:00" .. "23:00"
  indoor_temp_c: number;
  target_temp_c: number;
  outdoor_temp_c: number;
  humidity_rh: number;
  heat_minutes: number;
  cool_minutes: number;
  fan_minutes: number;
}

export interface EnergySummary {
  total_heat_min: number;
  total_cool_min: number;
  total_fan_min: number;
  total_hvac_hours: number;
  estimated_kwh: number;
  estimated_cost_cny: number;
  eco_savings_pct: number;
  active_probe_count: number;
  total_probe_count: number;
}

export interface DashboardSnapshot {
  state: ThermostatState;
  schedule: ScheduleBlock[];
  probes: RoomProbe[];
  telemetry: TelemetryPoint[];
  energy: EnergySummary;
  ha_discovery_topic: string;
  ha_discovery_payload: Record<string, unknown>;
}
