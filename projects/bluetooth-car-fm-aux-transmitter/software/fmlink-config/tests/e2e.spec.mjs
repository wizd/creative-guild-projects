import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const BASE_URL = process.env.BASE_URL ?? "http://127.0.0.1:4176";
const SCREENSHOT_DIR = process.env.SCREENSHOT_DIR ?? path.resolve(process.cwd(), "../../../../output/screenshots");
fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

async function run() {
  const browser = await chromium.launch({
    headless: true,
    executablePath: "/usr/bin/chromium",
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

    // 1. Initial offline simulator state check
    assert.equal(await page.locator("#freq-display").textContent(), "88.1");
    assert.equal(await page.locator("#oled-freq").textContent(), "88.1 MHz");
    assert.equal(await page.locator("#qn-ch").textContent(), "242");
    assert.equal(await page.locator("#qn-r04").textContent(), "0x28");

    // Capture clean default desktop screenshot
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "configurator-desktop.png"),
      fullPage: true,
    });

    // 2. Fine-tune +0.1 MHz & verify QN8027 register updates
    await page.click("#btn-freq-up");
    assert.equal(await page.locator("#freq-display").textContent(), "88.2");
    assert.equal(await page.locator("#qn-ch").textContent(), "244");

    // 3. Scan & recommend 3 blank channels in Metro spectrum
    await page.click("#btn-scan-clear");
    const p1 = await page.locator("#preset-freq-0").textContent();
    const p2 = await page.locator("#preset-freq-1").textContent();
    const p3 = await page.locator("#preset-freq-2").textContent();
    assert.ok(p1 && p2 && p3 && p1 !== p2 && p2 !== p3, `Expected 3 distinct presets: ${p1}, ${p2}, ${p3}`);

    // Click Preset P2 and verify active frequency & OLED match
    await page.click("#preset-btn-1");
    assert.equal(await page.locator("#oled-freq").textContent(), p2);

    // 4. Customize RDS PS & RT text and apply
    await page.fill("#rds-ps-input", "MY-CAR");
    await page.fill("#rds-rt-input", "Late Night Synthwave - FM-Link Car");
    await page.click("#btn-apply-rds");
    assert.equal((await page.locator("#rds-ps-preview").textContent()).trim(), "MY-CAR");
    assert.equal(await page.locator("#rds-rt-preview").textContent(), "Late Night Synthwave - FM-Link Car");

    // 5. Bass Boost EQ toggle & +6dB level check (updates KT0803L reg 0x04)
    await page.selectOption("#bass-level-select", "2");
    assert.equal(await page.locator("#eq-status-badge").textContent(), "DEEP (+6 dB)");
    assert.equal(await page.locator("#kt-r04").textContent(), "0x02");

    // Toggle Bass Boost OFF -> reg 0x04 low bits become 0
    await page.uncheck("#bass-boost-toggle");
    assert.equal(await page.locator("#eq-status-badge").textContent(), "OFF (0 dB)");
    assert.equal(await page.locator("#kt-r04").textContent(), "0x00");
    await page.check("#bass-boost-toggle");

    // 6. Plug in 3.5mm isolated AUX -> AUTO_AUX mutes FM and updates OLED
    await page.check("#aux-plugged-toggle");
    assert.equal(await page.locator("#oled-freq").textContent(), "AUX DIRECT");
    assert.match(await page.locator("#audio-route-badge").textContent(), /Zero Ground-Loop/);
    await page.uncheck("#aux-plugged-toggle");

    // 7. Battery Voltage Health Alarms (<11.8V and >14.8V)
    await page.click("#btn-batt-low");
    assert.equal(await page.locator("#batt-voltage-val").textContent(), "11.5 V");
    assert.equal(await page.locator("#batt-state-banner").getAttribute("data-state"), "LOW_ALARM");
    assert.match(await page.locator("#oled-batt").textContent(), /11\.5V ⚠ ALERT/);

    // Capture alarm state screenshot
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "configurator-alarm-state.png"),
      fullPage: true,
    });

    await page.click("#btn-batt-over");
    assert.equal(await page.locator("#batt-voltage-val").textContent(), "15.1 V");
    assert.equal(await page.locator("#batt-state-banner").getAttribute("data-state"), "OVERVOLT_ALARM");

    await page.click("#btn-batt-24v");
    assert.equal(await page.locator("#batt-system-badge").textContent(), "24V SYSTEM");
    assert.equal(await page.locator("#batt-state-banner").getAttribute("data-state"), "CHARGING_OK");

    // 8. Virtual blind-op rotary knob next track
    const trackBefore = await page.locator("#oled-track").textContent();
    await page.click("#knob-next");
    const trackAfter = await page.locator("#oled-track").textContent();
    assert.notEqual(trackBefore, trackAfter, "Rotary double-click should advance AVRCP track");

    // 9. Mobile viewport screenshot (390x844)
    const mobileContext = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mobilePage = await mobileContext.newPage();
    mobilePage.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    mobilePage.on("pageerror", (err) => pageErrors.push(String(err)));
    await mobilePage.goto(BASE_URL, { waitUntil: "networkidle" });
    await mobilePage.screenshot({
      path: path.join(SCREENSHOT_DIR, "configurator-mobile.png"),
      fullPage: true,
    });
    await mobileContext.close();

    assert.deepEqual(consoleErrors, [], `Unexpected console errors: ${consoleErrors.join("; ")}`);
    assert.deepEqual(pageErrors, [], `Unexpected page errors: ${pageErrors.join("; ")}`);
    console.log("Playwright E2E PASS: 9 interactive journeys verified, 0 console/page errors, 3 screenshots saved.");
  } finally {
    await browser.close();
  }
}

run().catch((err) => {
  console.error("Playwright E2E FAILED:", err);
  process.exit(1);
});
