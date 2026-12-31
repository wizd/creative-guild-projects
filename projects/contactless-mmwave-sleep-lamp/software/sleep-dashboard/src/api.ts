import {
  DEFAULT_CONFIG,
  DEFAULT_STATUS,
  SIMULATED_HISTORY,
  SIMULATED_LAST_NIGHT
} from "./data/mockSleepData";
import { estimateLedPower } from "./utils/circadian";
import type {
  DeviceConfig,
  DeviceStatus,
  HistoryNightItem,
  LampMode,
  LastNightPayload
} from "./types";

const LOCAL_CONFIG_KEY = "sleephalo_offline_config_v1";

export type DataSourceMode = "live" | "offline";

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {})
    }
  });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export async function detectDataSource(): Promise<DataSourceMode> {
  try {
    const res = await fetch("/health", { method: "GET" });
    if (res.ok) return "live";
  } catch {
    // Fallback cleanly to offline preview mode
  }
  return "offline";
}

export async function loadDashboardState(source: DataSourceMode): Promise<{
  status: DeviceStatus;
  config: DeviceConfig;
  lastNight: LastNightPayload;
  history: HistoryNightItem[];
}> {
  if (source === "live") {
    const [status, config, lastNight, history] = await Promise.all([
      fetchJson<DeviceStatus>("/api/status"),
      fetchJson<DeviceConfig>("/api/config"),
      fetchJson<LastNightPayload>("/api/sleep/last-night"),
      fetchJson<HistoryNightItem[]>("/api/sleep/history")
    ]);
    return { status, config, lastNight, history };
  }

  let savedConfig = DEFAULT_CONFIG;
  try {
    const raw = localStorage.getItem(LOCAL_CONFIG_KEY);
    if (raw) savedConfig = { ...DEFAULT_CONFIG, ...(JSON.parse(raw) as Partial<DeviceConfig>) };
  } catch {
    savedConfig = DEFAULT_CONFIG;
  }

  return {
    status: { ...DEFAULT_STATUS, radar_model: savedConfig.radar_model },
    config: savedConfig,
    lastNight: SIMULATED_LAST_NIGHT,
    history: SIMULATED_HISTORY
  };
}

export async function saveDeviceConfig(
  source: DataSourceMode,
  config: DeviceConfig
): Promise<DeviceConfig> {
  if (source === "live") {
    return await fetchJson<DeviceConfig>("/api/config", {
      method: "PUT",
      body: JSON.stringify(config)
    });
  }
  try {
    localStorage.setItem(LOCAL_CONFIG_KEY, JSON.stringify(config));
  } catch {
    // Ignore storage quota errors in restricted environments
  }
  return config;
}

export async function updateLampControl(
  source: DataSourceMode,
  payload: { mode: LampMode; brightness_pct: number; cct_kelvin: number },
  currentStatus: DeviceStatus
): Promise<DeviceStatus> {
  if (source === "live") {
    return await fetchJson<DeviceStatus>("/api/mode", {
      method: "POST",
      body: JSON.stringify(payload)
    });
  }
  const pwr = estimateLedPower(payload.mode, payload.brightness_pct, payload.cct_kelvin);
  return {
    ...currentStatus,
    mode: payload.mode,
    brightness_pct: payload.brightness_pct,
    cct_kelvin: payload.cct_kelvin,
    led_ma: pwr.ma,
    led_w: pwr.watts
  };
}
