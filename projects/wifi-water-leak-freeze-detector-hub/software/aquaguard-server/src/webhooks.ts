import { createHmac } from "node:crypto";
import type { AquaGuardDB } from "./db.js";
import type { AlertRow, DeviceRecord, WebhookDeliveryRow, WebhookProvider, WebhookRow } from "./types.js";

export interface NotificationEvent {
  title: string;
  body: string;
  severity: "critical" | "warning" | "info";
  alertType: string;
  deviceId: string;
  deviceName: string;
  roomLabel: string;
  tempC: number | null;
  humidityPct: number | null;
  batteryPct: number | null;
  timestampIso: string;
  alertId: number | null;
}

const PRIVATE_HOST_PATTERNS = [
  /^localhost$/i,
  /^127\./,
  /^10\./,
  /^192\.168\./,
  /^172\.(1[6-9]|2\d|3[0-1])\./,
  /^169\.254\./,
  /^::1$/,
  /^\[::1\]$/,
  /^0\.0\.0\.0$/,
];

export function validateWebhookUrl(rawUrl: string, allowPrivate: boolean): URL {
  const parsed = new URL(rawUrl);
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    throw new Error("Webhook URL must use http:// or https://");
  }
  if (!allowPrivate && PRIVATE_HOST_PATTERNS.some((re) => re.test(parsed.hostname))) {
    throw new Error(
      "Private/loopback webhook URLs are blocked by default (set AQUAGUARD_ALLOW_PRIVATE_WEBHOOKS=true for LAN relays)"
    );
  }
  return parsed;
}

export function formatWebhookPayload(
  provider: WebhookProvider,
  event: NotificationEvent,
  configJson: string
): Record<string, unknown> {
  let cfg: Record<string, string> = {};
  try {
    cfg = JSON.parse(configJson || "{}") as Record<string, string>;
  } catch {
    cfg = {};
  }

  const tempStr = event.tempC !== null ? `${event.tempC.toFixed(1)}°C` : "--";
  const humStr = event.humidityPct !== null ? `${event.humidityPct.toFixed(0)}%RH` : "--";
  const batStr = event.batteryPct !== null ? `${event.batteryPct}%` : "--";

  if (provider === "feishu") {
    const template = event.severity === "critical" ? "red" : event.severity === "warning" ? "orange" : "turquoise";
    const payload: Record<string, unknown> = {
      msg_type: "interactive",
      card: {
        header: {
          template,
          title: { tag: "plain_text", content: `AquaGuard · ${event.title}` },
        },
        elements: [
          {
            tag: "markdown",
            content:
              `**区域 / Zone**: ${event.roomLabel}\n` +
              `**设备 / Device**: \`${event.deviceId}\` (${event.deviceName})\n` +
              `**详情 / Detail**: ${event.body}\n` +
              `**环境 / Env**: 温度 ${tempStr} · 湿度 ${humStr} · 电量 ${batStr}\n` +
              `**时间 / Time**: ${event.timestampIso}`,
          },
        ],
      },
    };
    if (cfg.sign_secret) {
      const ts = String(Math.floor(Date.now() / 1000));
      const sign = createHmac("sha256", `${ts}\n${cfg.sign_secret}`).update("").digest("base64");
      payload.timestamp = ts;
      payload.sign = sign;
    }
    return payload;
  }

  if (provider === "telegram") {
    const icon = event.severity === "critical" ? "🚨" : event.severity === "warning" ? "⚠️" : "✅";
    return {
      chat_id: cfg.chat_id || "default-chat",
      parse_mode: "HTML",
      text:
        `${icon} <b>AquaGuard Hub: ${event.title}</b>\n` +
        `Zone: ${event.roomLabel} (<code>${event.deviceId}</code>)\n` +
        `${event.body}\n` +
        `Temp: ${tempStr} | RH: ${humStr} | Bat: ${batStr}\n` +
        `Time: ${event.timestampIso}`,
    };
  }

  if (provider === "discord") {
    const color = event.severity === "critical" ? 0xef4444 : event.severity === "warning" ? 0xf59e0b : 0x0ea5a4;
    return {
      username: "AquaGuard Hub",
      embeds: [
        {
          title: event.title,
          description: event.body,
          color,
          fields: [
            { name: "Zone", value: event.roomLabel, inline: true },
            { name: "Device", value: event.deviceId, inline: true },
            { name: "Telemetry", value: `${tempStr} / ${humStr} / Bat ${batStr}`, inline: false },
          ],
          timestamp: event.timestampIso,
        },
      ],
    };
  }

  if (provider === "email") {
    return {
      from: cfg.from || "aquaguard@localhost.localdomain",
      to: cfg.to || "home-safety@localhost.localdomain",
      subject: `[AquaGuard ${event.severity.toUpperCase()}] ${event.title} — ${event.roomLabel}`,
      text: `${event.title}\nZone: ${event.roomLabel}\nDevice: ${event.deviceId}\n${event.body}\nTemp: ${tempStr}, RH: ${humStr}, Battery: ${batStr}\nTime: ${event.timestampIso}`,
      html: `<h2>AquaGuard Hub — ${event.title}</h2><p><strong>Zone:</strong> ${event.roomLabel}</p><p>${event.body}</p><p>Temp: ${tempStr} | Humidity: ${humStr} | Battery: ${batStr}</p>`,
    };
  }

  return {
    source: "aquaguard-hub",
    event,
  };
}

export class WebhookDispatcher {
  constructor(
    private readonly db: AquaGuardDB,
    private readonly allowPrivateWebhooks: boolean,
    private readonly onDelivery?: (row: WebhookDeliveryRow) => void
  ) {}

  async dispatchToWebhook(webhook: WebhookRow, event: NotificationEvent): Promise<WebhookDeliveryRow> {
    const start = Date.now();
    let statusCode = 0;
    let success = false;
    let excerpt = "";

    try {
      validateWebhookUrl(webhook.url, this.allowPrivateWebhooks);
      const body = JSON.stringify(formatWebhookPayload(webhook.provider, event, webhook.config_json));
      let cfg: Record<string, string> = {};
      try {
        cfg = JSON.parse(webhook.config_json || "{}") as Record<string, string>;
      } catch {
        cfg = {};
      }
      const headers: Record<string, string> = {
        "Content-Type": "application/json",
        "User-Agent": "AquaGuard-Hub/1.0",
      };
      if (cfg.auth_header) {
        headers["Authorization"] = cfg.auth_header;
      }

      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 5000);
      try {
        const resp = await fetch(webhook.url, {
          method: "POST",
          headers,
          body,
          signal: controller.signal,
        });
        statusCode = resp.status;
        success = resp.ok;
        excerpt = (await resp.text()).slice(0, 280);
      } finally {
        clearTimeout(timer);
      }
    } catch (err) {
      excerpt = err instanceof Error ? err.message : String(err);
    }

    const row = this.db.recordDelivery({
      webhook_id: webhook.id,
      alert_id: event.alertId,
      provider: webhook.provider,
      status_code: statusCode,
      success,
      duration_ms: Date.now() - start,
      response_excerpt: excerpt,
      created_at: Math.floor(Date.now() / 1000),
    });
    this.onDelivery?.(row);
    return row;
  }

  async notifyAlert(alert: AlertRow, device: DeviceRecord, resolved = false): Promise<WebhookDeliveryRow[]> {
    const webhooks = this.db.listWebhooks().filter((w) => w.enabled === 1);
    if (webhooks.length === 0) return [];

    const event: NotificationEvent = {
      title: resolved ? `告警解除 / Resolved: ${alert.alert_type}` : `${alert.alert_type} 告警 / Alert`,
      body: resolved ? `[已恢复正常] ${alert.message}` : alert.message,
      severity: resolved ? "info" : alert.severity,
      alertType: alert.alert_type,
      deviceId: device.id,
      deviceName: device.name,
      roomLabel: device.room_label,
      tempC: device.last_temp_c,
      humidityPct: device.last_humidity_pct,
      batteryPct: device.last_battery_pct,
      timestampIso: new Date().toISOString(),
      alertId: alert.id,
    };

    return Promise.all(webhooks.map((w) => this.dispatchToWebhook(w, event)));
  }
}
