import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const JOB_DIR = path.resolve(__dirname, "../../../../..");
const SCREENSHOTS_DIR = path.join(JOB_DIR, "output/screenshots");
const URL = process.env.APP_URL || "http://127.0.0.1:4173/";

fs.mkdirSync(SCREENSHOTS_DIR, { recursive: true });

const browser = await chromium.launch({
  headless: true,
  args: ["--no-sandbox", "--disable-dev-shm-usage", "--autoplay-policy=no-user-gesture-required"],
});

try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, acceptDownloads: true });
  const page = await context.newPage();

  const consoleErrors = [];
  const pageErrors = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => pageErrors.push(err.message));

  await page.goto(URL, { waitUntil: "networkidle" });
  await page.waitForSelector("#sequencer-grid .step-pad");

  // 1. Verify 64 steps rendered (4 tracks x 16 steps)
  const padCount = await page.locator("#sequencer-grid .step-pad").count();
  assert.equal(padCount, 64, "Expected 4 tracks x 16 steps = 64 pads");

  // 2. Toggle a step pad & verify state flips
  const stepPad = page.locator('[data-testid="step-1-1"]');
  const wasActive = await stepPad.evaluate((el) => el.classList.contains("active"));
  await stepPad.click();
  const isNowActive = await stepPad.evaluate((el) => el.classList.contains("active"));
  assert.notEqual(wasActive, isNowActive, "Step pad click should toggle active state");

  // 3. Adjust BPM and Swing controls
  await page.locator("#ctrl-bpm").fill("136");
  await page.locator("#ctrl-bpm").dispatchEvent("input");
  assert.equal(await page.locator("#val-bpm").textContent(), "136 BPM");

  await page.locator("#ctrl-swing").fill("40");
  await page.locator("#ctrl-swing").dispatchEvent("input");
  assert.equal(await page.locator("#val-swing").textContent(), "40%");

  // 4. Start WebAudio playback briefly, verify play state + capture desktop screenshot while live!
  await page.locator("#btn-play").click();
  await page.waitForTimeout(450);
  const playLabel = await page.locator("#btn-play").textContent();
  assert.match(playLabel || "", /STOP/);
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "patch-studio-desktop.png"), fullPage: true });

  // 5. Stop playback
  await page.locator("#btn-play").click();
  assert.match((await page.locator("#btn-play").textContent()) || "", /PLAY/);

  // 6. Verify real .json and .syx downloads
  const [dlJson] = await Promise.all([page.waitForEvent("download"), page.locator("#btn-export-json").click()]);
  const jsonPath = await dlJson.path();
  const jsonObj = JSON.parse(fs.readFileSync(jsonPath, "utf8"));
  assert.equal(jsonObj.bpm, 136);
  assert.equal(jsonObj.swingPct, 40);

  const [dlSyx] = await Promise.all([page.waitForEvent("download"), page.locator("#btn-export-syx").click()]);
  const syxPath = await dlSyx.path();
  const syxBytes = fs.readFileSync(syxPath);
  assert.equal(syxBytes.length, 310, "Exported .syx must be exact 310-byte PocketSynth frame");
  assert.equal(syxBytes[0], 0xf0);
  assert.equal(syxBytes[309], 0xf7);

  // 7. Switch factory preset & capture mobile viewport screenshot
  await page.locator("#preset-select").selectOption("1");
  assert.match((await page.locator("#patch-title").textContent()) || "", /Acid Pocket/);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(200);
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "patch-studio-mobile.png"), fullPage: true });

  assert.deepEqual(consoleErrors, [], `Unexpected console errors: ${consoleErrors.join("; ")}`);
  assert.deepEqual(pageErrors, [], `Unexpected page errors: ${pageErrors.join("; ")}`);

  console.log(
    JSON.stringify(
      {
        e2e: "PASS",
        pads_verified: padCount,
        json_export_bpm: jsonObj.bpm,
        syx_export_bytes: syxBytes.length,
        console_errors: 0,
        page_errors: 0,
        screenshots: ["output/screenshots/patch-studio-desktop.png", "output/screenshots/patch-studio-mobile.png"],
      },
      null,
      2
    )
  );
} finally {
  await browser.close();
}
