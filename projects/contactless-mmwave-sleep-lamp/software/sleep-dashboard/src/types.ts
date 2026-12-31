export type LampMode = "off" | "amber_manual" | "breathing_478" | "night_guard" | "sunrise_preview";

export type SleepStage =
  | "absent"
  | "out_of_bed"
  | "awake"
  | "falling_asleep"
  | "light"
  | "deep"
  | "restless";

export type RadarModel = "HLK-LD2410B" | "MR60BHA1";

export type Lang = "zh" | "en";

export interface PrivacyMeta {
  local_only: boolean;
  cloud_uploads: number;
  has_camera: boolean;
}

export interface TimelineSample {
  m: number; // minute of day 0..1439
  act: number; // 0..100 filtered activity index
  stage: SleepStage;
  toss: boolean;
  nl: boolean; // ultra-dim nightlight active
  bpm?: number; // only populated when 60GHz MR60BHA1 is attached
}

export interface NightSummary {
  date: string;
  bedtime_min: number;
  waketime_min: number;
  in_bed_minutes: number;
  calm_sleep_minutes: number;
  deep_calm_minutes: number;
  sleep_latency_minutes: number;
  toss_count: number;
  night_exit_count: number;
  nightlight_triggers: number;
  avg_activity: number;
  has_respiration: boolean;
  avg_respiration_bpm: number;
}

export interface LastNightPayload {
  privacy: PrivacyMeta;
  radar_model: RadarModel;
  summary: NightSummary;
  timeline: TimelineSample[];
}

export interface HistoryNightItem {
  date: string;
  label: string;
  in_bed_minutes: number;
  calm_sleep_minutes: number;
  deep_calm_minutes: number;
  toss_count: number;
  night_exit_count: number;
  sleep_latency_minutes: number;
}

export interface DeviceConfig {
  radar_model: RadarModel;
  breathing: {
    inhale_sec: number;
    hold_sec: number;
    exhale_sec: number;
    duration_min: number;
  };
  sunrise: {
    enabled: boolean;
    wake_time: string; // "07:00"
    ramp_minutes: number; // 15..45
    peak_brightness: number; // 20..100
    weekdays_only: boolean;
  };
  nightlight: {
    enabled: boolean;
    confirm_sec: number; // 5..20
    brightness_pct: number; // 1..8
    return_fade_sec: number; // 15..90
  };
}

export interface DeviceStatus {
  privacy: PrivacyMeta;
  radar_model: RadarModel;
  mode: LampMode;
  brightness_pct: number;
  cct_kelvin: number;
  stage: SleepStage;
  in_bed: boolean;
  nightlight_active: boolean;
  ntc_main_c: number;
  ntc_ring_c: number;
  led_ma: number;
  led_w: number;
  thermal_derated: boolean;
  thermal_cutoff: boolean;
  pwm_freq_hz: number;
}
