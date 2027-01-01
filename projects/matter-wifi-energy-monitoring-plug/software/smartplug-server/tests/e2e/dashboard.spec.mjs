import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const BASE_URL = process.env.BASE_URL || "http://127.0.0.1:3089";
const SCREENSHOT_DIR = process.env.SCREENSHOT_DIR || path.resolve(process.cwd(), "../../../output/screenshots");
fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

async function main() {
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

    await page.goto(BASE_URL, { waitUntil: "networkidle" });
    await page.waitForSelector(".ch-card");

    // 1. Verify 4 channel cards rendered with real live values
    const cardCount = await page.locator(".ch-card").count();
    assert.equal(cardCount, 4, "Expected 4 channel cards");
    const totalPowerText = await page.locator("#kpi-total-power").textContent();
    assert.match(totalPowerText || "", /\d+\.\d\s*W/, "Expected live total power reading");

    // Capture Light Desktop screenshot
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "dashboard-desktop-light.png"), fullPage: true });

    // 2. Toggle Channel 2 OFF and verify button state updates & persists
    const ch2Btn = page.locator('[data-toggle-ch="2"]');
    const beforeState = (await ch2Btn.textContent()).trim();
    assert.equal(beforeState, "ON");
    await ch2Btn.click();
    await page.waitForFunction(() => document.querySelector('[data-toggle-ch="2"]')?.textContent?.trim() === "OFF");
    // Toggle back ON for clean state
    await ch2Btn.click();
    await page.waitForFunction(() => document.querySelector('[data-toggle-ch="2"]')?.textContent?.trim() === "ON");

    // 3. Switch report range Day -> Week -> Month & verify Table view toggle
    await page.locator('[data-range="week"]').click();
    await page.waitForFunction(() => document.querySelectorAll("#report-table-body tr").length === 7);
    await page.locator('[data-range="month"]').click();
    await page.waitForFunction(() => document.querySelectorAll("#report-table-body tr").length === 30);
    await page.locator('[data-view="table"]').click();
    await page.waitForSelector("#report-table-wrap:not(.hidden)");
    await page.locator('[data-view="chart"]').click();
    await page.locator('[data-range="day"]').click();
    await page.waitForFunction(() => document.querySelectorAll("#report-table-body tr").length === 24);

    // 4. Test chart hover tooltip
    const firstBar = page.locator("#report-svg .bar-hit").nth(10);
    await firstBar.hover();
    await page.waitForSelector("#report-tooltip:not(.hidden)");

    // 5. Add a new Cron schedule and verify it appears in list
    await page.fill("#sched-name", "E2E Night Eco Cutoff");
    await page.selectOption("#sched-channel", "4");
    await page.fill("#sched-cron", "45 23 * * *");
    await page.selectOption("#sched-action", "OFF");
    await page.locator('#form-schedule button[type="submit"]').click();
    await page.waitForFunction(() => document.body.innerText.includes("E2E Night Eco Cutoff"));

    // 6. Switch to Alerts tab, create a new alert rule & verify rendered
    await page.locator('[data-tab="alerts"]').click();
    await page.fill("#rule-name", "E2E Thermal Guard");
    await page.selectOption("#rule-channel", "1");
    await page.fill("#rule-threshold", "58");
    await page.locator('#form-alert-rule button[type="submit"]').click();
    await page.waitForFunction(() => document.body.innerText.includes("E2E Thermal Guard"));

    // 7. Switch to Dark mode + English & capture Dark Desktop screenshot
    await page.locator("#btn-theme").click();
    await page.locator("#btn-lang").click();
    await page.waitForFunction(() => document.documentElement.getAttribute("data-theme") === "dark");
    await page.locator('[data-tab="schedules"]').click();
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "dashboard-desktop-dark.png"), fullPage: true });

    // 8. Mobile viewport check (390x844, zero horizontal overflow)
    const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mobilePage = await mobileCtx.newPage();
    mobilePage.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    mobilePage.on("pageerror", (err) => pageErrors.push(String(err)));
    await mobilePage.goto(BASE_URL, { waitUntil: "networkidle" });
    await mobilePage.waitForSelector(".ch-card");
    const overflow = await mobilePage.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1
    );
    assert.equal(overflow, false, "Mobile layout should have zero horizontal overflow");
    await mobilePage.screenshot({ path: path.join(SCREENSHOT_DIR, "dashboard-mobile.png"), fullPage: true });
    await mobileCtx.close();

    assert.equal(consoleErrors.length, 0, `Unexpected console errors: ${consoleErrors.join("; ")}`);
    assert.equal(pageErrors.length, 0, `Unexpected page errors: ${pageErrors.join("; ")}`);

    console.log("PLAYWRIGHT E2E VERIFICATION PASSED (desktop light, desktop dark, mobile, 0 errors)");
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error("E2E FAILED:", err);
  process.exit(1);
});
