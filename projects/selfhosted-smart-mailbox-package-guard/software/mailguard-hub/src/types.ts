export type SensorMode = 'vl53l0x_reed' | 'reed_only';
export type FlagState = 'LOWERED' | 'RAISED';
export type EventType =
  | 'DELIVERY'
  | 'PICKUP'
  | 'RESET'
  | 'DOOR_OPEN'
  | 'LOW_BATTERY'
  | 'HEARTBEAT'
  | 'SENSOR_FAULT';

export type NotificationProvider = 'webhook' | 'telegram' | 'feishu' | 'discord';

export interface Mailbox {
  id: number;
  slug: string;
  name: string;
  location: string;
  device_id: string;
  sensor_mode: SensorMode;
  empty_distance_mm: number;
  delivery_threshold_mm: number;
  low_battery_mv: number;
  flag_state: FlagState;
  parcel_count: number;
  battery_mv: number;
  battery_pct: number;
  last_distance_mm: number;
  last_rssi: number;
  last_seen_at: string;
  created_at: string;
}

export interface MailboxEvent {
  id: number;
  mailbox_id: number;
  mailbox_name?: string;
  device_id?: string;
  event_type: EventType;
  distance_mm: number;
  baseline_mm: number;
  reed_open: number;
  battery_mv: number;
  battery_pct: number;
  rssi: number;
  source: string;
  note: string;
  created_at: string;
}

export interface NotificationChannel {
  id: number;
  name: string;
  provider: NotificationProvider;
  target_url: string;
  chat_id: string;
  secret_token: string;
  enabled: number;
  notify_on_delivery: number;
  notify_on_low_battery: number;
  created_at: string;
}

export interface PublicNotificationChannel extends Omit<NotificationChannel, 'secret_token'> {
  has_secret: boolean;
  secret_masked: string;
}

export interface NotificationLog {
  id: number;
  channel_id: number | null;
  channel_name?: string;
  event_id: number | null;
  provider: NotificationProvider;
  status: 'SENT' | 'FAILED' | 'DRY_RUN';
  http_status: number;
  payload_preview: string;
  error_message: string;
  created_at: string;
}

export interface IngestPayload {
  device_id: string;
  event_type: EventType;
  seq?: number;
  distance_mm?: number;
  baseline_mm?: number;
  reed_open?: boolean;
  parcel_present?: boolean;
  battery_mv?: number;
  battery_pct?: number;
  rssi?: number;
  source?: string;
  note?: string;
}
