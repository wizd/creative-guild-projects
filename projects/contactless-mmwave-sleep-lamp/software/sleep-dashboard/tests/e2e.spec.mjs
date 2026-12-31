#!/usr/bin/env node
/**
 * SleepHalo Local Dashboard — Playwright Headless Chromium E2E Verification.
 * Runs against the live local-bridge.mjs server (started via dev-service.mjs run)
 * and captures desktop (1440x900) and mobile (390x844) screenshots for visual QA.
 */

import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const BASE_URL = process.env.BASE_URL || "http://127.0.0.1:4173";
const SHOT_DIR = process.env.SCREENSHOT_DIR || "/workspace/jobs/20261231-f6d5346e/output/screenshots";

fs.mkdirSync(SHOT_DIR, { recursive: true });

async function main() {
  const browser = await chromium.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage"]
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

    // 1. Load live dashboard
    await page.goto(BASE_URL, { waitUntil: "domcontentloaded" });
    await page.waitForSelector('[data-testid="night-activity-svg"]');
    await page.waitForSelector('[data-testid="weekly-trend-svg"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="source-toggle-btn"]')?.textContent?.includes("本地接口在线"),
      { timeout: 10000 }
    );

    const privacyText = await page.textContent('[data-testid="privacy-badge"]');
    assert.ok(privacyText?.includes("100%") && privacyText?.includes("0"), `Unexpected privacy badge: ${privacyText}`);

    const sourceText = await page.textContent('[data-testid="source-toggle-btn"]');
    assert.ok(sourceText?.includes("本地接口在线"), `Expected live local bridge connection, got: ${sourceText}`);

    // 2. Capture primary Desktop Dark Low-Blue Screenshot (1440x900)
    await page.screenshot({ path: path.join(SHOT_DIR, "dashboard_desktop_night.png"), fullPage: true });

    // 3. Verify hover tooltip on overnight activity SVG
    const svgBox = await page.locator('[data-testid="night-activity-svg"]').boundingBox();
    assert.ok(svgBox && svgBox.width > 300, "Night activity SVG must have positive layout bounds");
    await page.mouse.move(svgBox.x + svgBox.width * 0.45, svgBox.y + svgBox.height * 0.4);
    await page.waitForSelector('[data-testid="night-chart-tooltip"]');

    // 4. Verify accessible table view toggle
    await page.click('[data-testid="toggle-table-view"]');
    await page.waitForSelector('[data-testid="night-data-table"]');
    await page.click('[data-testid="toggle-table-view"]');
    await page.waitForSelector('[data-testid="night-activity-svg"]');

    // 5. Switch lamp mode to 4-7-8 Breathing Guidance
    await page.click('[data-testid="mode-btn-breathing_478"]');
    await page.waitForTimeout(250);
    const haloText = await page.textContent('[data-testid="halo-phase"]');
    assert.ok(
      haloText?.includes("吸气") || haloText?.includes("屏息") || haloText?.includes("呼气"),
      `Expected active breathing phase text, got: ${haloText}`
    );

    // 6. Configure Sunrise Alarm (06:45, 25min ramp) + 4-4-6 Breathing preset -> Save -> Reload & verify persistence
    await page.fill('[data-testid="sunrise-time-input"]', "06:45");
    await page.fill('[data-testid="sunrise-ramp-input"]', "25");
    await page.click('[data-testid="preset-446"]');
    await page.click('[data-testid="save-config-btn"]');
    await page.waitForSelector('[data-testid="save-notice"]');

    await page.reload({ waitUntil: "domcontentloaded" });
    await page.waitForFunction(
      () => document.querySelector('[data-testid="source-toggle-btn"]')?.textContent?.includes("本地接口在线"),
      { timeout: 10000 }
    );
    await page.waitForSelector('[data-testid="sunrise-time-input"]');
    const persistedTime = await page.inputValue('[data-testid="sunrise-time-input"]');
    const persistedRamp = await page.inputValue('[data-testid="sunrise-ramp-input"]');
    const persistedHold = await page.inputValue('[data-testid="breath-hold-input"]');
    assert.equal(persistedTime, "06:45", "Sunrise time must persist across reload");
    assert.equal(persistedRamp, "25", "Sunrise ramp duration must persist across reload");
    assert.equal(persistedHold, "4", "4-4-6 breathing hold_sec must persist across reload");

    // 7. Test bilingual EN + Sunrise Light theme & capture screenshot
    await page.click('[data-testid="lang-toggle-btn"]');
    await page.click('[data-testid="theme-toggle-btn"]');
    await page.waitForTimeout(150);
    const enTitle = await page.textContent("h1");
    assert.ok(enTitle?.includes("Contactless mmWave Sleep Lamp"), `EN toggle failed: ${enTitle}`);
    await page.screenshot({ path: path.join(SHOT_DIR, "dashboard_desktop_sunrise_en.png"), fullPage: true });

    // Switch back to ZH Night Low-Blue and test Offline Preview mode toggle
    await page.click('[data-testid="lang-toggle-btn"]');
    await page.click('[data-testid="theme-toggle-btn"]');
    await page.click('[data-testid="source-toggle-btn"]');
    await page.waitForTimeout(150);
    const offlineText = await page.textContent('[data-testid="source-toggle-btn"]');
    assert.ok(offlineText?.includes("离线模拟预览"), `Offline toggle failed: ${offlineText}`);

    // 8. Mobile viewport (390x844) layout verification & screenshot
    const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mobilePage = await mobileCtx.newPage();
    mobilePage.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    mobilePage.on("pageerror", (err) => pageErrors.push(String(err)));
    await mobilePage.goto(BASE_URL, { waitUntil: "domcontentloaded" });
    await mobilePage.waitForSelector('[data-testid="night-activity-svg"]');
    await mobilePage.waitForTimeout(300);
    // Verify no horizontal overflow on 390px mobile
    const overflow = await mobilePage.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth
    );
    assert.ok(overflow <= 2, `Mobile horizontal overflow detected: ${overflow}px`);
    await mobilePage.screenshot({ path: path.join(SHOT_DIR, "dashboard_mobile_night.png"), fullPage: true });
    await mobileCtx.close();

    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join("; ")}`);
    assert.equal(pageErrors.length, 0, `Uncaught page errors: ${pageErrors.join("; ")}`);
    console.log("[PASS] SleepHalo Dashboard Playwright E2E: all 8 scenarios passed with 0 console/page errors.");
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error("[FAIL] Playwright E2E:", err);
  process.exit(1);
});
