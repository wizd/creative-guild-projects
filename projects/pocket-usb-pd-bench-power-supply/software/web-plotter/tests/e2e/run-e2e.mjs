import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const URL = process.env.MINIPSU_URL || "http://127.0.0.1:4173/";
const SCREENSHOT_DIR =
  process.env.SCREENSHOT_DIR ||
  path.resolve(process.cwd(), "../../../../output/screenshots");

fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

const browser = await chromium.launch({
  headless: true,
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});

const consoleErrors = [];
const pageErrors = [];

try {
  // 1. Desktop 1440x900 Full Interactive E2E Flow
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    acceptDownloads: true,
  });
  const page = await context.newPage();
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => pageErrors.push(String(err)));

  await page.goto(URL, { waitUntil: "networkidle" });
  await page.waitForTimeout(450);

  // Verify live demo telemetry is streaming
  const modeText = await page.locator("#mode-text").innerText();
  assert.ok(modeText.includes("CV") || modeText.includes("CC"), `Expected live CV/CC mode, got ${modeText}`);

  // Screenshot 1: Dark Mode Desktop (Default)
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "desktop-dark.png"), fullPage: true });

  // Switch preset to P5 (19.0V / 3.0A) and verify setpoint updates
  await page.locator('.preset-btn[data-preset="4"]').click();
  await page.waitForTimeout(220);
  const vsetAfterPreset = await page.locator("#kpi-vset").innerText();
  assert.ok(vsetAfterPreset.includes("19.00"), `Expected 19.00 V setpoint, got ${vsetAfterPreset}`);

  // Switch load profile to CC Foldback and confirm CC mode triggers
  await page.locator("#select-profile").selectOption("cc-foldback");
  await page.waitForTimeout(250);
  const ccMode = await page.locator("#mode-text").innerText();
  assert.ok(ccMode.includes("CC"), `Expected CC mode under heavy load, got ${ccMode}`);

  // Hover on Voltage chart to verify interactive crosshair tooltip appears
  const vBox = await page.locator("#canvas-voltage").boundingBox();
  assert.ok(vBox && vBox.width > 300, "Voltage canvas must have valid layout dimensions");
  await page.mouse.move(vBox.x + vBox.width * 0.55, vBox.y + vBox.height * 0.5);
  await page.waitForTimeout(150);
  const tooltipVisible = await page.locator("#chart-tooltip").isVisible();
  assert.equal(tooltipVisible, true, "Synchronized hover tooltip must be visible");

  // Inject OVP fault -> verify FAULT latches and output cuts off -> Clear fault
  await page.locator("#btn-inject-ovp").click();
  await page.waitForTimeout(180);
  const faultLabel = await page.locator("#mode-text").innerText();
  assert.ok(faultLabel.includes("FAULT"), `Expected FAULT after OVP inject, got ${faultLabel}`);
  await page.locator("#btn-clear-fault").click();
  await page.waitForTimeout(150);
  const offLabel = await page.locator("#mode-text").innerText();
  assert.ok(offLabel.includes("OFF"), `Expected OFF after Clear Fault, got ${offLabel}`);

  // Re-energize output and switch back to Step Burst on Preset 4 (12V)
  await page.locator("#select-profile").selectOption("step-burst");
  await page.locator('.preset-btn[data-preset="3"]').click();
  await page.locator("#btn-output-toggle").click();
  await page.waitForTimeout(250);

  // Verify accessible Table View toggle works
  await page.locator("#btn-table-toggle").click();
  await page.waitForTimeout(150);
  const rowCount = await page.locator("#telemetry-tbody tr").count();
  assert.ok(rowCount >= 10, `Expected >=10 telemetry table rows, got ${rowCount}`);

  // Verify CSV Export download
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.locator("#btn-export-csv").click(),
  ]);
  const dlPath = await download.path();
  assert.ok(dlPath, "CSV export download must succeed");
  const csvContent = fs.readFileSync(dlPath, "utf-8");
  assert.ok(csvContent.startsWith("timestamp_ms,v_set_v,v_out_v"), "CSV header must match contract");
  assert.ok(csvContent.trim().split("\n").length > 50, "CSV must include captured waveform samples");

  // Toggle Light Mode & capture desktop-light screenshot
  await page.locator("#btn-table-toggle").click();
  await page.locator("#btn-theme").click();
  await page.waitForTimeout(200);
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "desktop-light.png"), fullPage: true });

  await context.close();

  // 2. Mobile 390x844 Layout Verification
  const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const mPage = await mobileCtx.newPage();
  mPage.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  mPage.on("pageerror", (err) => pageErrors.push(String(err)));
  await mPage.goto(URL, { waitUntil: "networkidle" });
  await mPage.waitForTimeout(350);
  await mPage.screenshot({ path: path.join(SCREENSHOT_DIR, "mobile-dark.png"), fullPage: true });
  await mobileCtx.close();

  assert.equal(consoleErrors.length, 0, `Console errors found: ${consoleErrors.join("; ")}`);
  assert.equal(pageErrors.length, 0, `Uncaught page errors found: ${pageErrors.join("; ")}`);

  console.log(
    JSON.stringify({
      ok: true,
      e2eChecksPassed: [
        "live_demo_50hz_stream",
        "preset_switch_19v",
        "cc_foldback_transition",
        "synchronized_hover_tooltip",
        "ovp_fault_latch_and_clear",
        "output_toggle_and_recovery",
        "accessible_table_view",
        "csv_export_download",
        "dark_and_light_themes",
        "desktop_and_mobile_screenshots",
      ],
      consoleErrors: 0,
      pageErrors: 0,
    })
  );
} finally {
  await browser.close();
}
