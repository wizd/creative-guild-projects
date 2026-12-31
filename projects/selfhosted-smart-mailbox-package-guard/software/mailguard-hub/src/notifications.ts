import crypto from 'node:crypto';
import type { Mailbox, MailboxEvent, NotificationChannel, NotificationProvider } from './types.js';

export interface NotificationMessageContext {
  mailbox: Mailbox;
  event: MailboxEvent;
  isTest?: boolean;
}

export interface BuiltNotificationPayload {
  url: string;
  headers: Record<string, string>;
  body: Record<string, unknown>;
}

const PRIVATE_HOST_PATTERNS = [
  /^localhost$/i,
  /^127\./,
  /^10\./,
  /^192\.168\./,
  /^172\.(1[6-9]|2\d|3[01])\./,
  /^169\.254\./,
  /^0\.0\.0\.0$/,
  /^::1$/,
  /^\[::1\]$/,
  /\.local$/i,
];

export function validateWebhookUrl(rawUrl: string, allowLocal: boolean): { ok: boolean; reason?: string } {
  let parsed: URL;
  try {
    parsed = new URL(rawUrl);
  } catch {
    return { ok: false, reason: 'Invalid URL format' };
  }
  if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') {
    return { ok: false, reason: 'Only http:// and https:// URLs are supported' };
  }
  if (!allowLocal) {
    const host = parsed.hostname;
    if (PRIVATE_HOST_PATTERNS.some((re) => re.test(host))) {
      return {
        ok: false,
        reason: 'Private/loopback webhook targets blocked by SSRF guard (set MAILGUARD_ALLOW_LOCAL_WEBHOOKS=1 for self-hosted LAN sinks)',
      };
    }
  }
  return { ok: true };
}

function summarizeEvent(ctx: NotificationMessageContext): { title: string; summary: string; colorHex: string; discordColor: number } {
  const { mailbox, event, isTest } = ctx;
  const tag = isTest ? '[TEST] ' : '';
  if (event.event_type === 'LOW_BATTERY') {
    return {
      title: `${tag}Low Battery Alert · ${mailbox.name}`,
      summary: `2x AA battery at ${event.battery_mv} mV (${event.battery_pct}%), below ${mailbox.low_battery_mv} mV threshold.`,
      colorHex: 'red',
      discordColor: 0xd8432e,
    };
  }
  if (event.event_type === 'DELIVERY') {
    return {
      title: `${tag}Parcel Delivered · ${mailbox.name}`,
      summary: `Flag RAISED (${mailbox.parcel_count} pending). Laser distance ${event.baseline_mm}mm → ${event.distance_mm}mm. Battery ${event.battery_mv}mV (${event.battery_pct}%).`,
      colorHex: 'orange',
      discordColor: 0x00897b,
    };
  }
  if (event.event_type === 'PICKUP' || event.event_type === 'RESET') {
    return {
      title: `${tag}Mail Collected · ${mailbox.name}`,
      summary: `Indoor flag lowered & cleared via ${event.source}. Battery ${event.battery_mv}mV (${event.battery_pct}%).`,
      colorHex: 'green',
      discordColor: 0x2e7d32,
    };
  }
  return {
    title: `${tag}${event.event_type} · ${mailbox.name}`,
    summary: `Distance ${event.distance_mm}mm (baseline ${event.baseline_mm}mm), Battery ${event.battery_mv}mV (${event.battery_pct}%), RSSI ${event.rssi} dBm.`,
    colorHex: 'blue',
    discordColor: 0x3367d6,
  };
}

export function buildProviderPayload(
  provider: NotificationProvider,
  targetUrl: string,
  chatId: string,
  secretToken: string,
  ctx: NotificationMessageContext,
): BuiltNotificationPayload {
  const { mailbox, event } = ctx;
  const info = summarizeEvent(ctx);
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    'User-Agent': 'MailGuard-Hub/1.0',
  };

  if (provider === 'telegram') {
    const text = [
      `<b>${info.title}</b>`,
      info.summary,
      `Location: ${mailbox.location || '-'}`,
      `Device: <code>${mailbox.device_id}</code> · Source: <code>${event.source}</code>`,
      `Time: ${event.created_at}`,
    ].join('\n');
    return {
      url: targetUrl,
      headers,
      body: {
        chat_id: chatId || 'YOUR_CHAT_ID',
        text,
        parse_mode: 'HTML',
        disable_web_page_preview: true,
      },
    };
  }

  if (provider === 'feishu') {
    const card: Record<string, unknown> = {
      msg_type: 'interactive',
      card: {
        header: {
          template: info.colorHex,
          title: { tag: 'plain_text', content: info.title },
        },
        elements: [
          { tag: 'markdown', content: info.summary },
          {
            tag: 'note',
            elements: [
              {
                tag: 'plain_text',
                content: `Device: ${mailbox.device_id} | Flag: ${mailbox.flag_state} | Bat: ${event.battery_mv}mV (${event.battery_pct}%) | ${event.created_at}`,
              },
            ],
          },
        ],
      },
    };
    if (secretToken) {
      const ts = Math.floor(Date.now() / 1000).toString();
      const signStr = `${ts}\n${secretToken}`;
      const sign = crypto.createHmac('sha256', signStr).update('').digest('base64');
      card.timestamp = ts;
      card.sign = sign;
    }
    return { url: targetUrl, headers, body: card };
  }

  if (provider === 'discord') {
    return {
      url: targetUrl,
      headers,
      body: {
        username: 'MailGuard Hub',
        embeds: [
          {
            title: info.title,
            description: info.summary,
            color: info.discordColor,
            fields: [
              { name: 'Mailbox', value: mailbox.name, inline: true },
              { name: 'Flag State', value: mailbox.flag_state, inline: true },
              { name: 'Distance', value: `${event.distance_mm} / ${event.baseline_mm} mm`, inline: true },
              { name: 'Battery', value: `${event.battery_mv} mV (${event.battery_pct}%)`, inline: true },
            ],
            footer: { text: `MailGuard Self-Hosted · ${mailbox.device_id}` },
            timestamp: event.created_at,
          },
        ],
      },
    };
  }

  // Generic Webhook
  const body = {
    schema: 'mailguard.event.v1',
    title: info.title,
    summary: info.summary,
    is_test: Boolean(ctx.isTest),
    mailbox: {
      id: mailbox.id,
      name: mailbox.name,
      location: mailbox.location,
      device_id: mailbox.device_id,
      flag_state: mailbox.flag_state,
      parcel_count: mailbox.parcel_count,
    },
    event: {
      id: event.id,
      event_type: event.event_type,
      distance_mm: event.distance_mm,
      baseline_mm: event.baseline_mm,
      reed_open: Boolean(event.reed_open),
      battery_mv: event.battery_mv,
      battery_pct: event.battery_pct,
      rssi: event.rssi,
      source: event.source,
      created_at: event.created_at,
    },
  };
  if (secretToken) {
    const raw = JSON.stringify(body);
    const sig = crypto.createHmac('sha256', secretToken).update(raw).digest('hex');
    headers['X-MailGuard-Signature'] = `sha256=${sig}`;
  }
  return { url: targetUrl, headers, body };
}

export async function dispatchNotification(
  channel: Pick<NotificationChannel, 'provider' | 'target_url' | 'chat_id' | 'secret_token'>,
  ctx: NotificationMessageContext,
  options: { dryRun?: boolean; allowLocal?: boolean; timeoutMs?: number } = {},
): Promise<{
  status: 'SENT' | 'FAILED' | 'DRY_RUN';
  httpStatus: number;
  payload: Record<string, unknown>;
  errorMessage: string;
}> {
  const built = buildProviderPayload(
    channel.provider,
    channel.target_url,
    channel.chat_id,
    channel.secret_token,
    ctx,
  );

  if (options.dryRun) {
    return { status: 'DRY_RUN', httpStatus: 0, payload: built.body, errorMessage: '' };
  }

  const check = validateWebhookUrl(built.url, Boolean(options.allowLocal));
  if (!check.ok) {
    return { status: 'FAILED', httpStatus: 0, payload: built.body, errorMessage: check.reason ?? 'Blocked URL' };
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), options.timeoutMs ?? 5000);
  try {
    const res = await fetch(built.url, {
      method: 'POST',
      headers: built.headers,
      body: JSON.stringify(built.body),
      signal: controller.signal,
    });
    clearTimeout(timer);
    if (res.ok) {
      return { status: 'SENT', httpStatus: res.status, payload: built.body, errorMessage: '' };
    }
    const errText = await res.text().catch(() => '');
    return {
      status: 'FAILED',
      httpStatus: res.status,
      payload: built.body,
      errorMessage: `HTTP ${res.status}: ${errText.slice(0, 180)}`,
    };
  } catch (err) {
    clearTimeout(timer);
    return {
      status: 'FAILED',
      httpStatus: 0,
      payload: built.body,
      errorMessage: err instanceof Error ? err.message : String(err),
    };
  }
}
