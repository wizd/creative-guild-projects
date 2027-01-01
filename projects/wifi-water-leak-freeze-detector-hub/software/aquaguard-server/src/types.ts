export type BatteryType = "2xAAA" | "14500";
export type LeakSource = "none" | "floor" | "drip" | "both";
export type AlertType = "LEAK" | "FREEZE" | "LOW_BATTERY" | "OFFLINE";
export type AlertSeverity = "critical" | "warning" | "info";
export type AlertStatus = "active" | "acknowledged" | "resolved";
export type WebhookProvider = "feishu" | "telegram" | "discord" | "email" | "custom";

export interface DeviceRecord {
  id: string;
  name: string;
  zone: string;
  room_label: string;
  x_pct: number;
  y_pct: number;
  battery_type: BatteryType;
  device_secret: string;
  fw_version: string;
  heartbeat_interval_sec: number;
  offline_threshold_sec: number;
  freeze_threshold_c: number;
  last_seen_at: number | null;
  last_temp_c: number | null;
  last_humidity_pct: number | null;
  last_battery_mv: number | null;
  last_battery_pct: number | null;
  last_rssi_dbm: number | null;
  leak_state: number;
  leak_source: LeakSource;
  muted_until: number | null;
  created_at: number;
}

export interface PublicDeviceView extends Omit<DeviceRecord, "device_secret"> {
  online: boolean;
  status_level: "ok" | "offline" | "low_battery" | "freeze" | "leak";
  active_alert_types: AlertType[];
}

export interface TelemetryPayload {
  device_id: string;
  fw_version?: string;
  seq?: number;
  event_type?: string;
  wake_reason?: string;
  wake_latency_ms?: number;
  leak_detected: boolean;
  leak_source?: LeakSource;
  temp_c: number;
  humidity_pct: number;
  battery_mv: number;
  battery_pct?: number;
  rssi_dbm?: number;
  muted?: boolean;
}

export interface TelemetryRow {
  id: number;
  device_id: string;
  event_type: string;
  wake_reason: string;
  wake_latency_ms: number;
  leak_detected: number;
  leak_source: LeakSource;
  temp_c: number;
  humidity_pct: number;
  battery_mv: number;
  battery_pct: number;
  rssi_dbm: number;
  recorded_at: number;
}

export interface AlertRow {
  id: number;
  device_id: string;
  device_name?: string;
  zone?: string;
  alert_type: AlertType;
  severity: AlertSeverity;
  status: AlertStatus;
  message: string;
  triggered_at: number;
  acknowledged_at: number | null;
  resolved_at: number | null;
}

export interface WebhookRow {
  id: number;
  name: string;
  provider: WebhookProvider;
  url: string;
  config_json: string;
  enabled: number;
  created_at: number;
}

export interface WebhookDeliveryRow {
  id: number;
  webhook_id: number;
  webhook_name?: string;
  alert_id: number | null;
  provider: WebhookProvider;
  status_code: number;
  success: number;
  duration_ms: number;
  response_excerpt: string;
  created_at: number;
}

export interface AppConfig {
  port: number;
  host: string;
  dbPath: string;
  adminToken: string;
  allowPrivateWebhooks: boolean;
  seedDemo: boolean;
  offlineCheckMs: number;
  requireDeviceSignature: boolean;
}
