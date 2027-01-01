import assert from "node:assert/strict";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const BASE_URL = process.env.E2E_URL || "http://127.0.0.1:4173";
const SCREENSHOT_DIR =
  process.env.SCREENSHOT_DIR ||
  "/workspace/jobs/20261231-0e3a7e44/output/screenshots";

async function run() {
  const browser = await chromium.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    // --- 1. Desktop (1440x900) Full Interactive E2E Flow ---
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("pageerror", (err) => pageErrors.push(String(err)));

    await page.goto(BASE_URL, { waitUntil: "networkidle" });
    await page.waitForSelector('[data-testid="tracking-canvas"]');

    // Wait briefly for offline virtual presenter AI tracking to engage and pan smoothly
    await page.waitForTimeout(900);
    const state1 = await page.textContent('[data-testid="gimbal-state"]');
    assert.equal(state1?.trim(), "TRACKING", `Expected active TRACKING, got ${state1}`);

    // Capture desktop active tracking screenshot
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "web_desktop_tracking.png"),
      fullPage: false,
    });

    // Adjust PID Kp & Deadzone sliders visually
    await page.locator('[data-testid="slider-kp"]').fill("2.1");
    await page.locator('[data-testid="slider-deadzone"]').fill("0.075");
    assert.equal((await page.textContent('[data-testid="val-kp"]'))?.trim(), "2.10");
    assert.equal((await page.textContent('[data-testid="val-deadzone"]'))?.trim(), "7.5%");

    // Click Whiteboard Preset (Preset 2: +45°, +12°) and verify gimbal moves smoothly to target
    await page.click('[data-testid="preset-2"]');
    await page.waitForTimeout(2200);
    const panWb = parseFloat((await page.textContent('[data-testid="readout-pan"]')) || "0");
    const tiltWb = parseFloat((await page.textContent('[data-testid="readout-tilt"]')) || "0");
    assert.ok(Math.abs(panWb - 45) < 2.0, `Whiteboard Pan expected ~45°, got ${panWb}°`);
    assert.ok(Math.abs(tiltWb - 12) < 2.0, `Whiteboard Tilt expected ~12°, got ${tiltWb}°`);

    // Click Desk Top-Down Preset (Preset 3: 0°, -28°)
    await page.click('[data-testid="preset-3"]');
    await page.waitForTimeout(2200);
    const tiltDesk = parseFloat((await page.textContent('[data-testid="readout-tilt"]')) || "0");
    assert.ok(Math.abs(tiltDesk - -28) < 2.0, `Desk Tilt expected ~-28°, got ${tiltDesk}°`);

    // Double-click Hardware Button SW1 to enter Privacy Bow-Down Mode (-90° + Tilt Isolated)
    await page.click('[data-testid="hw-button-sw1"]');
    await page.waitForTimeout(100);
    await page.click('[data-testid="hw-button-sw1"]');
    await page.waitForTimeout(2600);

    const privState = (await page.textContent('[data-testid="gimbal-state"]'))?.trim();
    const tiltPriv = parseFloat((await page.textContent('[data-testid="readout-tilt"]')) || "0");
    assert.equal(privState, "PRIVACY_PARKED", `Expected PRIVACY_PARKED, got ${privState}`);
    assert.ok(Math.abs(tiltPriv - -90) < 1.5, `Expected Privacy Tilt -90°, got ${tiltPriv}°`);
    await page.waitForSelector('[data-testid="privacy-banner"]');

    // Capture desktop Privacy Mode screenshot
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, "web_desktop_privacy.png"),
      fullPage: false,
    });

    // Test WebSerial command console + Bilingual toggle
    await page.fill('[data-testid="serial-input"]', "PING");
    await page.click('[data-testid="serial-send"]');
    const logText = await page.textContent('[data-testid="serial-log"]');
    assert.ok(logText?.includes("PONG TrackCamAI v2.0"), "Expected PONG in serial console");

    // Wake from Privacy via toggle button & switch to EN
    await page.click('[data-testid="privacy-toggle"]');
    await page.click('[data-testid="lang-toggle"]');
    await page.waitForTimeout(600);

    // --- 2. Mobile (390x844) Responsive Verification ---
    const mobilePage = await browser.newPage({ viewport: { width: 390, height: 844 } });
    mobilePage.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(`[mobile] ${msg.text()}`);
    });
    mobilePage.on("pageerror", (err) => pageErrors.push(`[mobile] ${String(err)}`));

    await mobilePage.goto(BASE_URL, { waitUntil: "networkidle" });
    await mobilePage.waitForTimeout(800);
    await mobilePage.screenshot({
      path: path.join(SCREENSHOT_DIR, "web_mobile.png"),
      fullPage: true,
    });

    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join("; ")}`);
    assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join("; ")}`);

    console.log(
      JSON.stringify(
        {
          ok: true,
          whiteboard_deg: { pan: panWb, tilt: tiltWb },
          desk_tilt_deg: tiltDesk,
          privacy_state: privState,
          privacy_tilt_deg: tiltPriv,
          console_errors: 0,
          page_errors: 0,
          screenshots: [
            "web_desktop_tracking.png",
            "web_desktop_privacy.png",
            "web_mobile.png",
          ],
        },
        null,
        2,
      ),
    );
  } finally {
    await browser.close();
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
