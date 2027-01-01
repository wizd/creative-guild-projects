import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { createServer } from "node:http";
import { resolve } from "node:path";

const playwrightMod = await import("/opt/dev-tools/node_modules/playwright/index.mjs");
const { chromium } = playwrightMod;

const BASE_URL = process.env.AQUAGUARD_BASE_URL || "http://127.0.0.1:18080";
const SCREENSHOT_DIR = resolve(process.env.AQUAGUARD_SCREENSHOT_DIR || "../../../../output/screenshots");
mkdirSync(SCREENSHOT_DIR, { recursive: true });

// Local mock receiver so we can test a live Feishu webhook from the browser UI
const mockHits = [];
const mockReceiver = createServer((req, res) => {
  const chunks = [];
  req.on("data", (c) => chunks.push(c));
  req.on("end", () => {
    mockHits.push(JSON.parse(Buffer.concat(chunks).toString("utf8")));
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ code: 0, msg: "ok" }));
  });
});
await new Promise((r) => mockReceiver.listen(0, "127.0.0.1", r));
const mockPort = mockReceiver.address().port;

const browser = await chromium.launch({
  headless: true,
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});

const consoleErrors = [];
const pageErrors = [];

try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => pageErrors.push(String(err)));

  // 1. Load dashboard and verify initial 4 rooms
  await page.goto(BASE_URL, { waitUntil: "networkidle" });
  await page.waitForSelector('[data-card-id="node-kitchen-01"]');
  const initialOnline = await page.textContent("#kpi-online");
  assert.equal(initialOnline?.trim(), "4 / 4");
  await page.screenshot({ path: resolve(SCREENSHOT_DIR, "desktop-normal.png"), fullPage: true });

  // 2. Add a live Feishu webhook through the UI form and click Test Push
  await page.fill('#webhook-form input[name="name"]', "家庭安防飞书告警群");
  await page.selectOption('#webhook-form select[name="provider"]', "feishu");
  await page.fill('#webhook-form input[name="url"]', `http://127.0.0.1:${mockPort}/feishu`);
  await page.click('#webhook-form button[type="submit"]');
  await page.waitForSelector('[data-test-wh]');
  await page.click('[data-test-wh]');
  await page.waitForFunction(() => document.querySelectorAll(".del-row").length >= 1);
  assert.ok(mockHits.length >= 1, "Expected live Feishu test webhook hit");
  assert.equal(mockHits[0].msg_type, "interactive");

  // 3. Trigger One-Click Leak Drill + Freeze Drill
  await page.click('[data-drill="leak_floor"]');
  await page.waitForSelector("#alert-banner:not(.hidden)");
  await page.click('[data-drill="freeze"]');
  await page.waitForFunction(() => document.getElementById("kpi-alerts")?.textContent?.trim() === "2");

  // Inspect kitchen device on floorplan and capture alarm screenshot
  await page.click('[data-card-id="node-kitchen-01"]');
  await page.screenshot({ path: resolve(SCREENSHOT_DIR, "desktop-alarm.png"), fullPage: true });

  // 4. Acknowledge top alert and verify drill reset clears alerts
  await page.click("#btn-banner-ack");
  await page.waitForFunction(() => document.getElementById("kpi-alerts")?.textContent?.trim() === "1");
  await page.click('[data-drill="clear"]');
  await page.waitForFunction(() => document.getElementById("kpi-alerts")?.textContent?.trim() === "0");

  // 5. Mobile responsive layout check (390x844)
  await page.setViewportSize({ width: 390, height: 844 });
  await page.click('[data-drill="leak_drip"]');
  await page.waitForSelector("#alert-banner:not(.hidden)");
  await page.screenshot({ path: resolve(SCREENSHOT_DIR, "mobile-alarm.png"), fullPage: false });
  await page.click('[data-drill="clear"]');
  await page.waitForFunction(() => document.getElementById("kpi-alerts")?.textContent?.trim() === "0");

  assert.equal(consoleErrors.length, 0, `Unexpected console errors: ${consoleErrors.join("; ")}`);
  assert.equal(pageErrors.length, 0, `Unexpected page errors: ${pageErrors.join("; ")}`);

  console.log(
    JSON.stringify({
      ok: true,
      e2e_flows: [
        "dashboard_initial_load_4_rooms",
        "feishu_webhook_create_and_live_test_delivery",
        "one_click_leak_and_freeze_drill",
        "alert_ack_and_drill_clear",
        "mobile_responsive_layout",
      ],
      mock_webhook_deliveries: mockHits.length,
      console_errors: consoleErrors.length,
      page_errors: pageErrors.length,
      screenshots: ["desktop-normal.png", "desktop-alarm.png", "mobile-alarm.png"],
    })
  );
} finally {
  await browser.close();
  await new Promise((r) => mockReceiver.close(r));
}
