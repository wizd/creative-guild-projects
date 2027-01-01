import type { NotificationRecord } from './types.js';

export function validateWebhookUrl(raw: string, allowLocal: boolean): { ok: boolean; reason?: string } {
  const trimmed = raw.trim();
  if (!trimmed) return { ok: false, reason: 'Webhook URL 为空' };
  let parsed: URL;
  try {
    parsed = new URL(trimmed);
  } catch {
    return { ok: false, reason: 'Webhook URL 格式无效' };
  }
  if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
    return { ok: false, reason: '仅支持 http:// 或 https:// 协议' };
  }
  const host = parsed.hostname.toLowerCase();
  // Always block cloud instance metadata endpoints (SSRF defense)
  if (host === '169.254.169.254' || host === 'metadata.google.internal') {
    return { ok: false, reason: '禁止访问云元数据地址' };
  }
  const isLocal = host === 'localhost' || host === '127.0.0.1' || host === '::1' || host === '[::1]';
  if (isLocal && !allowLocal) {
    return { ok: false, reason: '默认禁止环回地址（本地测试请设置 ALLOW_LOCAL_WEBHOOKS=true）' };
  }
  return { ok: true };
}

export async function dispatchWebhook(
  url: string,
  notification: NotificationRecord,
  allowLocal: boolean,
): Promise<string> {
  const check = validateWebhookUrl(url, allowLocal);
  if (!check.ok) {
    return `blocked:${check.reason}`;
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 4000);
  try {
    const res = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'User-Agent': 'DockPower-140-Telemetry/1.0',
        'X-DockPower-Event': notification.eventType,
      },
      body: JSON.stringify({
        project: 'DockPower 140',
        event: notification.eventType,
        level: notification.level,
        portId: notification.portId,
        title: notification.title,
        message: notification.message,
        timestamp: new Date(notification.ts).toISOString(),
      }),
      signal: controller.signal,
    });
    return res.ok ? `delivered:${res.status}` : `http_error:${res.status}`;
  } catch (err) {
    const msg = err instanceof Error ? err.message : 'network_error';
    return `error:${msg.slice(0, 60)}`;
  } finally {
    clearTimeout(timer);
  }
}
