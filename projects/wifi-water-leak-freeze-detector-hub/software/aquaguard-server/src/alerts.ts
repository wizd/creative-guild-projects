import type { AquaGuardDB } from "./db.js";
import type { AlertRow, AlertType, BatteryType, DeviceRecord, LeakSource, PublicDeviceView, TelemetryPayload } from "./types.js";
import type { WebhookDispatcher } from "./webhooks.js";

export function computeBatteryPct(mv: number, type: BatteryType): number {
  const [vMin, vMax] = type === "14500" ? [3200, 4200] : [2000, 3100];
  if (mv <= vMin) return 0;
  if (mv >= vMax) return 100;
  return Math.round(((mv - vMin) * 100) / (vMax - vMin));
}

export function isBatteryLow(mv: number, pct: number, type: BatteryType): boolean {
  if (type === "14500") return pct <= 20 || mv < 3450;
  return pct <= 20 || mv < 2300;
}

export class AlertEngine {
  constructor(
    private readonly db: AquaGuardDB,
    private readonly dispatcher: WebhookDispatcher,
    private readonly onStateChange?: (eventName: string, payload: unknown) => void
  ) {}

  async processTelemetry(
    device: DeviceRecord,
    payload: TelemetryPayload,
    nowSec = Math.floor(Date.now() / 1000)
  ): Promise<{ triggered: AlertRow[]; resolved: AlertRow[]; updatedDevice: DeviceRecord }> {
    const pct = payload.battery_pct ?? computeBatteryPct(payload.battery_mv, device.battery_type);
    const leakSource: LeakSource = payload.leak_detected
      ? payload.leak_source && payload.leak_source !== "none"
        ? payload.leak_source
        : "floor"
      : "none";

    this.db.recordTelemetry({
      device_id: device.id,
      fw_version: payload.fw_version || device.fw_version,
      event_type: payload.event_type || (payload.leak_detected ? "leak_alarm" : "heartbeat"),
      wake_reason: payload.wake_reason || (payload.leak_detected ? "leak_comparator_irq" : "heartbeat_timer"),
      wake_latency_ms: payload.wake_latency_ms ?? 15,
      leak_detected: payload.leak_detected,
      leak_source: leakSource,
      temp_c: payload.temp_c,
      humidity_pct: payload.humidity_pct,
      battery_mv: payload.battery_mv,
      battery_pct: pct,
      rssi_dbm: payload.rssi_dbm ?? -58,
      recorded_at: nowSec,
    });

    const updatedDevice = this.db.getDevice(device.id)!;
    const triggered: AlertRow[] = [];
    const resolved: AlertRow[] = [];

    // 1. Resolve OFFLINE alert if device checked back in
    const openOffline = this.db.getOpenAlert(device.id, "OFFLINE");
    if (openOffline) {
      const r = this.db.resolveAlert(openOffline.id, nowSec);
      if (r) {
        resolved.push(r);
        await this.dispatcher.notifyAlert(r, updatedDevice, true);
      }
    }

    // 2. Evaluate LEAK (Critical)
    const openLeak = this.db.getOpenAlert(device.id, "LEAK");
    if (payload.leak_detected) {
      if (!openLeak) {
        const srcText =
          leakSource === "drip"
            ? "顶部集水斗滴水探针"
            : leakSource === "both"
              ? "底面三探针 + 顶部滴水双路"
              : "底面三枚不锈钢探针";
        const a = this.db.createAlert(
          device.id,
          "LEAK",
          "critical",
          `${updatedDevice.room_label}检测到漏水（${srcText}，唤醒延迟 ${payload.wake_latency_ms ?? 15} ms），请立即关闭水阀检查！`,
          nowSec
        );
        triggered.push(a);
        await this.dispatcher.notifyAlert(a, updatedDevice, false);
      }
    } else if (openLeak) {
      const r = this.db.resolveAlert(openLeak.id, nowSec);
      if (r) {
        resolved.push(r);
        await this.dispatcher.notifyAlert(r, updatedDevice, true);
      }
    }

    // 3. Evaluate FREEZE (< freeze_threshold_c trigger, >= threshold + 1.5 C hysteresis clear)
    const openFreeze = this.db.getOpenAlert(device.id, "FREEZE");
    const freezeThresh = updatedDevice.freeze_threshold_c;
    if (payload.temp_c < freezeThresh) {
      if (!openFreeze) {
        const a = this.db.createAlert(
          device.id,
          "FREEZE",
          "warning",
          `${updatedDevice.room_label}低温防冻预警：当前温度 ${payload.temp_c.toFixed(1)}°C（低于阈值 ${freezeThresh.toFixed(1)}°C），存在水管结冰爆裂风险！`,
          nowSec
        );
        triggered.push(a);
        await this.dispatcher.notifyAlert(a, updatedDevice, false);
      }
    } else if (openFreeze && payload.temp_c >= freezeThresh + 1.5) {
      const r = this.db.resolveAlert(openFreeze.id, nowSec);
      if (r) {
        resolved.push(r);
        await this.dispatcher.notifyAlert(r, updatedDevice, true);
      }
    }

    // 4. Evaluate LOW_BATTERY
    const openBat = this.db.getOpenAlert(device.id, "LOW_BATTERY");
    if (isBatteryLow(payload.battery_mv, pct, updatedDevice.battery_type)) {
      if (!openBat) {
        const a = this.db.createAlert(
          device.id,
          "LOW_BATTERY",
          "warning",
          `${updatedDevice.room_label}电量过低：${pct}%（${payload.battery_mv} mV，${updatedDevice.battery_type}），请尽快更换预接线电池包。`,
          nowSec
        );
        triggered.push(a);
        await this.dispatcher.notifyAlert(a, updatedDevice, false);
      }
    } else if (openBat && pct >= 30) {
      const r = this.db.resolveAlert(openBat.id, nowSec);
      if (r) {
        resolved.push(r);
        await this.dispatcher.notifyAlert(r, updatedDevice, true);
      }
    }

    this.onStateChange?.("telemetry", { device_id: device.id, triggered, resolved });
    return { triggered, resolved, updatedDevice };
  }

  async scanOfflineDevices(nowSec = Math.floor(Date.now() / 1000)): Promise<AlertRow[]> {
    const devices = this.db.listDevices();
    const triggered: AlertRow[] = [];
    for (const d of devices) {
      if (d.last_seen_at === null) continue;
      const age = nowSec - d.last_seen_at;
      if (age > d.offline_threshold_sec) {
        const existing = this.db.getOpenAlert(d.id, "OFFLINE");
        if (!existing) {
          const hrs = (age / 3600).toFixed(1);
          const a = this.db.createAlert(
            d.id,
            "OFFLINE",
            "warning",
            `${d.room_label}探头失联：已连续 ${hrs} 小时未收到心跳报活（阈值 ${(d.offline_threshold_sec / 3600).toFixed(0)}h），请检查 Wi-Fi 或电池。`,
            nowSec
          );
          triggered.push(a);
          await this.dispatcher.notifyAlert(a, d, false);
        }
      }
    }
    if (triggered.length > 0) {
      this.onStateChange?.("alert", { triggered });
    }
    return triggered;
  }

  toPublicDevice(device: DeviceRecord, openAlerts: AlertRow[], nowSec = Math.floor(Date.now() / 1000)): PublicDeviceView {
    const { device_secret: _secret, ...rest } = device;
    void _secret;
    const devAlerts = openAlerts.filter((a) => a.device_id === device.id && a.status !== "resolved");
    const types = devAlerts.map((a) => a.alert_type);
    const online =
      device.last_seen_at !== null &&
      nowSec - device.last_seen_at <= device.offline_threshold_sec &&
      !types.includes("OFFLINE");

    let status_level: PublicDeviceView["status_level"] = "ok";
    if (types.includes("LEAK") || device.leak_state === 1) status_level = "leak";
    else if (types.includes("FREEZE")) status_level = "freeze";
    else if (!online || types.includes("OFFLINE")) status_level = "offline";
    else if (types.includes("LOW_BATTERY")) status_level = "low_battery";

    return {
      ...rest,
      online,
      status_level,
      active_alert_types: types as AlertType[],
    };
  }
}
