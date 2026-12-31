#!/usr/bin/env node
/**
 * Playwright headless Chromium E2E test & visual screenshot capture for Sprout 80 Web UI.
 */
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const BASE_URL = process.env.BASE_URL || "http://127.0.0.1:8089";
const SHOT_DIR = process.env.SHOT_DIR || path.resolve("screenshots");
fs.mkdirSync(SHOT_DIR, { recursive: true });

async function main() {
  const browser = await chromium.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    const context = await browser.newContext({ viewport: { width: 1280, height: 840 } });
    const page = await context.newPage();
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("pageerror", (err) => pageErrors.push(String(err)));

    // 1. Load page & verify live telemetry renders
    await page.goto(BASE_URL, { waitUntil: "networkidle" });
    await page.waitForFunction(() => document.getElementById("soilPct").textContent.includes("%"));
    const soilText = await page.textContent("#soilPct");
    assert.ok(soilText.endsWith("%"), `Expected soil %, got ${soilText}`);
    const tempText = await page.textContent("#tempVal");
    assert.ok(tempText.includes("24.6"), `Expected DHT temp, got ${tempText}`);

    // Desktop screenshot (normal idle state)
    await page.screenshot({ path: path.join(SHOT_DIR, "web_ui_desktop.png"), fullPage: true });

    // 2. Test config update & 60s hard ceiling clamp
    await page.fill("#moisture_threshold_pct", "42");
    await page.fill("#pump_duration_sec", "12");
    await page.fill("#max_continuous_run_sec", "95"); // should clamp to 60!
    await page.click("#btnSave");
    await page.waitForTimeout(300);
    assert.equal(await page.inputValue("#moisture_threshold_pct"), "42");
    assert.equal(await page.inputValue("#pump_duration_sec"), "12");
    assert.equal(await page.inputValue("#max_continuous_run_sec"), "60");

    // 3. Test switching tabs (WiFi, MQTT, HTTP/InfluxDB)
    await page.click('button[data-tab="mqtt"]');
    assert.ok(await page.isVisible("#pane-mqtt"));
    await page.click('button[data-tab="http"]');
    assert.ok(await page.isVisible("#pane-http"));
    await page.selectOption("#http_mode", "1");
    await page.fill("#influx_org", "maker-guild");
    await page.click("#btnSave");
    await page.waitForTimeout(250);
    assert.equal(await page.inputValue("#influx_org"), "maker-guild");

    // 4. Test manual water & stop
    await page.click('button[data-tab="watering"]');
    await page.fill("#manualSec", "6");
    await page.click("#btnWater");
    await page.waitForFunction(
      () => document.getElementById("pumpState").textContent === "RUNNING_MANUAL"
    );
    await page.click("#btnStop");
    await page.waitForFunction(() => document.getElementById("pumpState").textContent === "COOLDOWN");

    // 5. Simulate dry-run 60s lockout, verify alert banner & reset flow
    const lockRes = await page.evaluate(async () => {
      const r = await fetch("/api/test/simulate-lockout", { method: "POST" });
      return r.json();
    });
    assert.equal(lockRes.lockout, true);
    await page.click("#btnSample");
    await page.waitForSelector("#lockoutBanner.show");
    assert.equal(await page.isDisabled("#btnWater"), true);

    // Mobile screenshot showing lockout warning state
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(200);
    await page.screenshot({ path: path.join(SHOT_DIR, "web_ui_mobile_lockout.png"), fullPage: true });

    // Reset lockout via UI button
    await page.click("#btnResetLockout");
    await page.waitForFunction(() => !document.getElementById("lockoutBanner").classList.contains("show"));
    assert.equal(await page.isDisabled("#btnWater"), false);

    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join("; ")}`);
    assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join("; ")}`);
    console.log("Web UI Playwright E2E passed: 0 console errors, 0 page errors, 2 screenshots captured.");
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
