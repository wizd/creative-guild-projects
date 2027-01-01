import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { resolve } from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const baseUrl = process.env.APP_URL || "http://127.0.0.1:4173";
const screenshotDir = process.env.SCREENSHOT_DIR || resolve(process.cwd(), "../../../../output/screenshots");
mkdirSync(screenshotDir, { recursive: true });

async function main() {
  const browser = await chromium.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    // 1. Desktop E2E Flow (1440x900)
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await context.newPage();
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("pageerror", (err) => pageErrors.push(String(err)));

    await page.goto(baseUrl, { waitUntil: "networkidle" });
    await page.waitForSelector(".preset-card");

    // Verify all 5 factory presets rendered
    const presetCount = await page.locator(".preset-card").count();
    assert.equal(presetCount, 5, "Expected 5 factory presets on initial load");

    // Verify 4-unit conversion toggle (PSI -> BAR -> kPa -> kg/cm² -> PSI)
    for (const unit of ["BAR", "kPa", "kg/cm²", "PSI"]) {
      await page.locator(`[data-action="unit"][data-unit="${unit}"]`).click();
      const kpiText = await page.locator(".kpi-hero").first().textContent();
      assert.ok(kpiText && kpiText.includes(unit), `Expected KPI hero to display ${unit}`);
    }

    // Add a custom family vehicle profile
    await page.fill("#new-preset-name", "Family Model Y");
    await page.fill("#new-preset-target", "42.0");
    await page.fill("#new-preset-rear", "44.0");
    await page.click("#add-preset-form button[type='submit']");
    assert.equal(await page.locator(".preset-card").count(), 6, "Expected 6 presets after adding custom vehicle");

    // Execute 2-point pressure calibration
    await page.fill("#cal-zero-psi", "0.5");
    await page.fill("#cal-ref-true-psi", "50.0");
    await page.fill("#cal-ref-raw-psi", "48.8");
    await page.click("#btn-apply-twopoint");
    const calText = await page.locator("#cal-metrics").textContent();
    assert.ok(calText && calText.includes("0.00%"), "Expected 0.00% calibrated error at reference point");

    // Run offline simulated inflation to auto-shutoff
    const histBefore = await page.locator(".history-row").count();
    await page.click("#btn-start-sim");
    await page.waitForFunction(
      (prev) => document.querySelectorAll(".history-row").length > prev,
      histBefore,
      { timeout: 15000 }
    );
    const statusText = await page.locator(".status-banner").textContent();
    assert.ok(statusText && statusText.includes("Auto-shutoff complete"), `Unexpected banner: ${statusText}`);

    // Capture Desktop Light Mode Screenshot
    await page.screenshot({ path: resolve(screenshotDir, "airgauge-app-desktop-light.png"), fullPage: true });

    // Switch to Table View (WCAG accessibility twin) and verify data rows
    await page.click('[data-action="chart-view"][data-view="table"]');
    const rows = await page.locator(".data-table tbody tr").count();
    assert.ok(rows >= 5, "Expected >= 5 rows in chart Table View");

    // Switch back to Chart + Dark Mode + Test 3S UVLO cutoff
    await page.click('[data-action="chart-view"][data-view="chart"]');
    await page.click('[data-action="toggle-theme"]');
    await page.click("#btn-sim-uvlo");
    await page.waitForFunction(
      () => (document.querySelector(".status-banner")?.textContent || "").includes("UVLO"),
      null,
      { timeout: 10000 }
    );
    await page.screenshot({ path: resolve(screenshotDir, "airgauge-app-desktop-dark.png"), fullPage: true });

    // Test 10-minute overheat timeout simulation
    await page.click("#btn-sim-timeout");
    await page.waitForFunction(
      () => (document.querySelector(".status-banner")?.textContent || "").includes("overheat"),
      null,
      { timeout: 15000 }
    );

    await context.close();

    // 2. Mobile Responsive Check (390x844)
    const mobCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mobPage = await mobCtx.newPage();
    mobPage.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    mobPage.on("pageerror", (err) => pageErrors.push(String(err)));
    await mobPage.goto(baseUrl, { waitUntil: "networkidle" });
    await mobPage.waitForSelector(".curve-svg");
    const overflow = await mobPage.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2);
    assert.equal(overflow, false, "Mobile viewport should have zero horizontal overflow");
    await mobPage.screenshot({ path: resolve(screenshotDir, "airgauge-app-mobile.png"), fullPage: true });
    await mobCtx.close();

    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join("; ")}`);
    assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join("; ")}`);
    console.log("Playwright E2E PASSED (desktop light/dark + mobile + 0 console/page errors)");
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
