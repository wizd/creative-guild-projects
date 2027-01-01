export type PhotoSource = "web" | "email" | "seed";

export interface PhotoRecord {
  id: string;
  filename: string;
  thumbFilename: string;
  senderName: string;
  caption: string;
  source: PhotoSource;
  width: number;
  height: number;
  origOrientation: number;
  fileSize: number;
  isFavorite: boolean;
  heartCount: number;
  lastHeartedAt: string | null;
  createdAt: string;
}

export interface FrameConfig {
  frameName: string;
  slideIntervalSec: number;
  kenBurnsEnabled: boolean;
  showClock: boolean;
  weatherLabel: string;
  nightSleepEnabled: boolean;
  nightStart: string; // HH:MM (24h)
  nightEnd: string; // HH:MM (24h)
  autoBrightnessEnabled: boolean;
  luxSleepThreshold: number;
  uploadToken: string;
}

export interface DeviceState {
  lux: number;
  pwmDutyPercent: number;
  screenBrightness: number; // 0.05..1.0 for CSS overlay
  isDarkSleep: boolean;
  isScheduledNightSleep: boolean;
  isSleeping: boolean;
  sleepReason: "none" | "ambient_dark" | "night_schedule";
  updatedAt: string;
}

export type WsRole = "kiosk" | "uploader" | "admin";

export interface WsEnvelope {
  type:
    | "init"
    | "photo:new"
    | "photo:heart"
    | "photo:updated"
    | "photo:deleted"
    | "config:updated"
    | "device:state"
    | "kiosk:command";
  payload: unknown;
}
