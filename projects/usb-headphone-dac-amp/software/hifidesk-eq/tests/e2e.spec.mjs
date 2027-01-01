import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { resolve } from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const BASE_URL = process.env.E2E_URL || "http://127.0.0.1:4173";
const SCREENSHOT_DIR = resolve(process.env.SCREENSHOT_DIR || "../../../output/screenshots");
mkdirSync(SCREENSHOT_DIR, { recursive: true });

async function run() {
  const browser = await chromium.launch({
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    const page = await browser.newPage({ viewport: { width: 1400, height: 920 } });
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("pageerror", (err) => pageErrors.push(String(err)));

    await page.goto(BASE_URL, { waitUntil: "networkidle" });

    // 1. Verify initial Harman Over-Ear 2018 render + 10 draggable nodes + SVG composite curve
    const nodeCount = await page.locator(".eq-node").count();
    assert.equal(nodeCount, 10, `Expected 10 EQ nodes, got ${nodeCount}`);
    const compositeD = await page.locator(".curve-composite-line").getAttribute("d");
    assert.ok(compositeD && compositeD.startsWith("M") && compositeD.length > 200, "Composite curve path missing");

    // Capture primary desktop view (Harman 2018)
    await page.screenshot({ path: resolve(SCREENSHOT_DIR, "01-eq-studio-desktop.png"), fullPage: true });

    // 2. Test interactive preset switching (Vocal Presence Boost)
    await page.locator('button[data-preset="vocal-presence"]').click();
    const activeLabel = await page.locator("#active-preset-label").textContent();
    assert.ok(activeLabel?.includes("Vocal Presence Boost"), `Preset label did not update: ${activeLabel}`);
    const band5Gain = await page.locator('tr[data-band-row="4"] .inp-gain').inputValue();
    assert.equal(band5Gain, "4.2", `Band 5 gain should be 4.2 dB for Vocal preset, got ${band5Gain}`);

    // 3. Test hover crosshair tooltip on plot
    const svgBox = await page.locator(".eq-chart-svg").boundingBox();
    assert.ok(svgBox, "SVG bounding box missing");
    await page.mouse.move(svgBox.x + svgBox.width * 0.55, svgBox.y + svgBox.height * 0.45);
    const ttVisible = await page.locator(".eq-tooltip").isVisible();
    assert.ok(ttVisible, "Crosshair hover tooltip did not appear");

    // 4. Test dragging Band 1 node interactively
    const node0 = page.locator('.eq-node[data-band-index="0"]');
    const nBox = await node0.boundingBox();
    assert.ok(nBox, "Band 1 node box missing");
    await page.mouse.move(nBox.x + nBox.width / 2, nBox.y + nBox.height / 2);
    await page.mouse.down();
    await page.mouse.move(nBox.x + nBox.width / 2 + 40, nBox.y + nBox.height / 2 - 45, { steps: 6 });
    await page.mouse.up();
    const draggedGain = parseFloat(await page.locator('tr[data-band-row="0"] .inp-gain').inputValue());
    assert.ok(draggedGain > 0.5, `Dragging band 1 upward should increase gain > 0.5 dB, got ${draggedGain}`);

    // 5. Test Sample Rate LED & Gain switch & Phase overlay
    await page.locator("#sample-rate-select").selectOption("384000");
    assert.ok((await page.locator("#sr-led-text").textContent())?.includes("384 kHz"));
    await page.locator("#btn-gain-toggle").click();
    assert.ok((await page.locator("#btn-gain-toggle").textContent())?.includes("HIGH (+10 dB"));
    await page.locator("#chk-phase").check();

    // 6. Test AutoEQ Import / Export round-trip via modal
    await page.locator("#btn-autoeq").click();
    const exportedText = await page.locator("#autoeq-textarea").inputValue();
    assert.ok(exportedText.includes("Preamp:") && exportedText.includes("Filter 1:"), "Exported AutoEQ text invalid");

    const customAutoEq = [
      "Preamp: -3.2 dB",
      "Filter 1: ON LSC Fc 90 Hz Gain 3.0 dB Q 0.71",
      "Filter 2: ON PK Fc 1000 Hz Gain -2.5 dB Q 1.80",
      "Filter 3: ON HSC Fc 10000 Hz Gain 2.0 dB Q 0.71",
    ].join("\n");
    await page.locator("#autoeq-textarea").fill(customAutoEq);
    await page.locator("#btn-apply-autoeq").click();
    const modalMsg = await page.locator("#autoeq-msg").textContent();
    assert.ok(modalMsg?.includes("Imported AutoEQ profile successfully"), `AutoEQ import failed: ${modalMsg}`);
    await page.screenshot({ path: resolve(SCREENSHOT_DIR, "02-autoeq-modal.png") });
    await page.locator("#btn-close-modal").click();

    // Verify imported values reflected in band table and hardware sync counter incremented
    assert.equal(await page.locator('tr[data-band-row="1"] .inp-freq').inputValue(), "1000");
    assert.equal(await page.locator('tr[data-band-row="1"] .inp-gain').inputValue(), "-2.5");
    const syncedFrames = parseInt((await page.locator("#tel-frames").textContent()) || "0", 10);
    assert.ok(syncedFrames >= 24, `Expected >= 24 synced CRC-16 frames, got ${syncedFrames}`);

    // 7. Capture mobile responsive screenshot
    await page.setViewportSize({ width: 430, height: 932 });
    await page.locator('button[data-preset="harman-2018"]').click();
    await page.screenshot({ path: resolve(SCREENSHOT_DIR, "03-eq-studio-mobile.png"), fullPage: true });

    assert.equal(consoleErrors.length, 0, `Console errors detected: ${consoleErrors.join("; ")}`);
    assert.equal(pageErrors.length, 0, `Uncaught page errors detected: ${pageErrors.join("; ")}`);

    console.log(
      JSON.stringify(
        {
          ok: true,
          assertions_passed: 12,
          synced_crc16_frames: syncedFrames,
          screenshots: [
            "01-eq-studio-desktop.png",
            "02-autoeq-modal.png",
            "03-eq-studio-mobile.png",
          ],
          console_errors: 0,
          page_errors: 0,
        },
        null,
        2
      )
    );
  } finally {
    await browser.close();
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
