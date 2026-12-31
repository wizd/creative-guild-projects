import firmwareSimNight from "./firmware_sim_night.json";
import type { DeviceConfig, DeviceStatus, HistoryNightItem, LastNightPayload } from "../types";

export const DEFAULT_CONFIG: DeviceConfig = {
  radar_model: "HLK-LD2410B",
  breathing: {
    inhale_sec: 4,
    hold_sec: 7,
    exhale_sec: 8,
    duration_min: 15
  },
  sunrise: {
    enabled: true,
    wake_time: "07:00",
    ramp_minutes: 30,
    peak_brightness: 85,
    weekdays_only: false
  },
  nightlight: {
    enabled: true,
    confirm_sec: 8,
    brightness_pct: 2.5,
    return_fade_sec: 45
  }
};

export const DEFAULT_STATUS: DeviceStatus = {
  privacy: {
    local_only: true,
    cloud_uploads: 0,
    has_camera: false
  },
  radar_model: "HLK-LD2410B",
  mode: "amber_manual",
  brightness_pct: 42,
  cct_kelvin: 1900,
  stage: "awake",
  in_bed: false,
  nightlight_active: false,
  ntc_main_c: 29.4,
  ntc_ring_c: 33.8,
  led_ma: 112.5,
  led_w: 0.56,
  thermal_derated: false,
  thermal_cutoff: false,
  pwm_freq_hz: 25000
};

// Direct output from C++17 firmware sim_night executable (100% consistent schema)
export const SIMULATED_LAST_NIGHT: LastNightPayload = firmwareSimNight as LastNightPayload;

export const SIMULATED_HISTORY: HistoryNightItem[] = [
  {
    date: "2026-12-24",
    label: "12/24",
    in_bed_minutes: 456,
    calm_sleep_minutes: 362,
    deep_calm_minutes: 118,
    toss_count: 9,
    night_exit_count: 1,
    sleep_latency_minutes: 16
  },
  {
    date: "2026-12-25",
    label: "12/25",
    in_bed_minutes: 492,
    calm_sleep_minutes: 404,
    deep_calm_minutes: 141,
    toss_count: 6,
    night_exit_count: 0,
    sleep_latency_minutes: 11
  },
  {
    date: "2026-12-26",
    label: "12/26",
    in_bed_minutes: 438,
    calm_sleep_minutes: 334,
    deep_calm_minutes: 96,
    toss_count: 12,
    night_exit_count: 2,
    sleep_latency_minutes: 21
  },
  {
    date: "2026-12-27",
    label: "12/27",
    in_bed_minutes: 468,
    calm_sleep_minutes: 378,
    deep_calm_minutes: 128,
    toss_count: 7,
    night_exit_count: 1,
    sleep_latency_minutes: 14
  },
  {
    date: "2026-12-28",
    label: "12/28",
    in_bed_minutes: 484,
    calm_sleep_minutes: 396,
    deep_calm_minutes: 136,
    toss_count: 5,
    night_exit_count: 0,
    sleep_latency_minutes: 10
  },
  {
    date: "2026-12-29",
    label: "12/29",
    in_bed_minutes: 452,
    calm_sleep_minutes: 358,
    deep_calm_minutes: 114,
    toss_count: 10,
    night_exit_count: 1,
    sleep_latency_minutes: 15
  },
  {
    date: SIMULATED_LAST_NIGHT.summary.date,
    label: "12/30",
    in_bed_minutes: SIMULATED_LAST_NIGHT.summary.in_bed_minutes,
    calm_sleep_minutes: SIMULATED_LAST_NIGHT.summary.calm_sleep_minutes,
    deep_calm_minutes: SIMULATED_LAST_NIGHT.summary.deep_calm_minutes,
    toss_count: SIMULATED_LAST_NIGHT.summary.toss_count,
    night_exit_count: SIMULATED_LAST_NIGHT.summary.night_exit_count,
    sleep_latency_minutes: SIMULATED_LAST_NIGHT.summary.sleep_latency_minutes
  }
];
