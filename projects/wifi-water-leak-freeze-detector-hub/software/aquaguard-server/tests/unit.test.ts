import assert from "node:assert/strict";
import test from "node:test";
import { computeBatteryPct, isBatteryLow } from "../src/alerts.js";
import { signHmacSha256, verifyHmacSha256 } from "../src/crypto.js";
import { formatWebhookPayload, validateWebhookUrl, type NotificationEvent } from "../src/webhooks.js";

test("HMAC-SHA256 matches RFC 4231 test vector and rejects tampered payloads", () => {
  const sig = signHmacSha256("Jefe", "what do ya want for nothing?");
  assert.equal(sig, "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843");
  assert.equal(verifyHmacSha256("Jefe", "what do ya want for nothing?", sig), true);
  assert.equal(verifyHmacSha256("Jefe", "tampered", sig), false);
  assert.equal(verifyHmacSha256("Jefe", "what do ya want for nothing?", "deadbeef"), false);
});

test("Battery percentage and low-battery thresholds for 2xAAA and 14500", () => {
  assert.equal(computeBatteryPct(3100, "2xAAA"), 100);
  assert.equal(computeBatteryPct(2550, "2xAAA"), 50);
  assert.equal(isBatteryLow(2250, 23, "2xAAA"), true);
  assert.equal(isBatteryLow(2950, 86, "2xAAA"), false);

  assert.equal(computeBatteryPct(4200, "14500"), 100);
  assert.equal(isBatteryLow(3400, 20, "14500"), true);
  assert.equal(isBatteryLow(4050, 85, "14500"), false);
});

test("Webhook URL SSRF validator blocks file:// and private IPs unless explicitly allowed", () => {
  assert.throws(() => validateWebhookUrl("file:///etc/passwd", true));
  assert.throws(() => validateWebhookUrl("http://127.0.0.1:9999/hook", false));
  assert.throws(() => validateWebhookUrl("http://192.168.1.50/hook", false));
  assert.doesNotThrow(() => validateWebhookUrl("http://127.0.0.1:9999/hook", true));
  assert.doesNotThrow(() => validateWebhookUrl("https://open.feishu.cn/open-apis/bot/v2/hook/demo", false));
});

test("Multi-channel webhook adapters format Feishu, Telegram, Discord, and Email payloads", () => {
  const evt: NotificationEvent = {
    title: "LEAK 告警 / Alert",
    body: "厨房水槽检测到漏水",
    severity: "critical",
    alertType: "LEAK",
    deviceId: "node-kitchen-01",
    deviceName: "厨房水槽下柜探头",
    roomLabel: "厨房水槽 · Kitchen Sink",
    tempC: 20.5,
    humidityPct: 89.0,
    batteryPct: 92,
    timestampIso: "2026-12-31T12:00:00.000Z",
    alertId: 1,
  };

  const feishu = formatWebhookPayload("feishu", evt, "{}");
  assert.equal(feishu.msg_type, "interactive");
  assert.equal((feishu.card as { header: { template: string } }).header.template, "red");

  const tg = formatWebhookPayload("telegram", evt, JSON.stringify({ chat_id: "-10012345" }));
  assert.equal(tg.chat_id, "-10012345");
  assert.equal(tg.parse_mode, "HTML");
  assert.match(String(tg.text), /node-kitchen-01/);

  const discord = formatWebhookPayload("discord", evt, "{}");
  assert.equal(discord.username, "AquaGuard Hub");
  assert.equal((discord.embeds as Array<{ color: number }>)[0].color, 0xef4444);

  const email = formatWebhookPayload("email", evt, JSON.stringify({ to: "family@example.com" }));
  assert.equal(email.to, "family@example.com");
  assert.match(String(email.subject), /CRITICAL/);
});
