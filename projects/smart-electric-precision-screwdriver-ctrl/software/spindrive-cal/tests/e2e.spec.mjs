import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { createRequire } from "node:module";
import { resolve } from "node:path";

const req = createRequire("/opt/dev-tools/package.json");
const { chromium } = req("playwright");

const APP_URL = process.env.APP_URL || "http://127.0.0.1:4173";
const SCREENSHOT_DIR = resolve(
  process.env.SCREENSHOT_DIR || "../../../../output/screenshots",
);

mkdirSync(SCREENSHOT_DIR, { recursive: true });

const browser = await chromium.launch({
  headless: true,
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});

try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  const consoleErrors = [];
  const pageErrors = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => pageErrors.push(String(err)));

  await page.goto(APP_URL, { waitUntil: "networkidle" });

  // 1. Verify initial demo trace rendered with 1 initial screw counted
  await page.waitForSelector("#waveformCanvas");
  const initialScrews = await page.textContent("#kpiTotalScrews");
  assert.equal(initialScrews?.trim(), "1", "Initial demo drive cycle should record 1 screw");

  // 2. Test validation guard on invalid non-monotonic thresholds
  await page.fill("#threshInput1", "700");
  await page.dispatchEvent("#threshInput1", "input");
  const applyDisabled = await page.isDisabled("#applyThreshBtn");
  assert.equal(applyDisabled, true, "Apply button must disable on invalid threshold order");

  // 3. Apply valid custom 3-tier calibration thresholds
  await page.fill("#threshInput1", "260");
  await page.dispatchEvent("#threshInput1", "input");
  await page.fill("#threshInput2", "680");
  await page.dispatchEvent("#threshInput2", "input");
  await page.fill("#threshInput3", "1280");
  await page.dispatchEvent("#threshInput3", "input");
  await page.click("#applyThreshBtn");
  const banner1 = await page.textContent("#statusBanner");
  assert.ok(banner1?.includes("T1=260mA"), `Expected confirmation banner, got: ${banner1}`);

  // 4. Switch to Tier 2, pick Laptop M2.0 load, and run FWD tightening cycle
  await page.click("#tierBtn2");
  await page.selectOption("#profileSelect", "laptop_m20");
  await page.click("#driveFwdBtn");
  assert.equal((await page.textContent("#kpiTotalScrews"))?.trim(), "2");
  assert.equal((await page.textContent("#kpiState"))?.trim(), "BRAKE+RELIEF");

  // 5. Switch to Tier 3, pick Chassis M2.5 load, and run FWD tightening cycle
  await page.click("#tierBtn3");
  await page.selectOption("#profileSelect", "chassis_m25");
  await page.click("#driveFwdBtn");
  assert.equal((await page.textContent("#kpiTotalScrews"))?.trim(), "3");

  // 6. Test Seized Fault -> must trip hard overcurrent protection
  await page.selectOption("#profileSelect", "seized_fault");
  await page.click("#driveFwdBtn");
  assert.equal((await page.textContent("#kpiState"))?.trim(), "FAULT_OC");
  assert.equal((await page.textContent("#kpiOcFaults"))?.trim(), "1");

  // 7. Re-run clean Tier 2 Laptop cycle so desktop screenshot displays a crisp torque stall curve
  await page.click("#tierBtn2");
  await page.selectOption("#profileSelect", "laptop_m20");
  await page.click("#driveFwdBtn");
  assert.equal((await page.textContent("#kpiTotalScrews"))?.trim(), "4");

  // Capture desktop 1440x900 screenshot
  await page.screenshot({
    path: resolve(SCREENSHOT_DIR, "spindrive-cal-desktop.png"),
    fullPage: true,
  });

  // Verify canvas actually has non-blank waveform pixels
  const nonZeroCanvas = await page.evaluate(() => {
    const c = document.getElementById("waveformCanvas");
    const ctx = c.getContext("2d");
    const data = ctx.getImageData(0, 0, c.width, c.height).data;
    let bright = 0;
    for (let i = 0; i < data.length; i += 4) {
      if (data[i] > 60 || data[i + 1] > 120 || data[i + 2] > 160) bright++;
    }
    return bright;
  });
  assert.ok(nonZeroCanvas > 2000, `Expected rich rendered waveform pixels, got ${nonZeroCanvas}`);

  // 8. Verify mobile responsive layout (390x844) and capture screenshot
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(150);
  await page.screenshot({
    path: resolve(SCREENSHOT_DIR, "spindrive-cal-mobile.png"),
    fullPage: true,
  });

  // 9. Verify Reset Stats clears counters cleanly
  await page.click("#resetStatsBtn");
  assert.equal((await page.textContent("#kpiTotalScrews"))?.trim(), "0");
  assert.equal((await page.textContent("#kpiStalls"))?.trim(), "0");
  assert.equal((await page.textContent("#kpiOcFaults"))?.trim(), "0");

  assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join("; ")}`);
  assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join("; ")}`);

  console.log("Playwright E2E PASS: 0 console/page errors, all 9 flows verified, desktop+mobile screenshots saved.");
} finally {
  await browser.close();
}
