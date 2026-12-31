import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { resolve } from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const BASE_URL = process.env.PORTAL_URL || "http://127.0.0.1:3456";
const SCREENSHOT_DIR = process.env.SCREENSHOT_DIR || resolve(process.cwd(), "../../output/screenshots");
mkdirSync(SCREENSHOT_DIR, { recursive: true });

async function run() {
  const browser = await chromium.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    // 1. Desktop (1280x800): Full Captive Portal + WiFi Provisioning + Custom JSON Pack Upload
    const desktopCtx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const page = await desktopCtx.newPage();
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("pageerror", (err) => pageErrors.push(err.message));

    // Verify captive portal probe redirect (/generate_204 -> /)
    const probeResp = await page.request.get(`${BASE_URL}/generate_204`, { maxRedirects: 0 });
    assert.equal(probeResp.status(), 302);

    await page.goto(BASE_URL, { waitUntil: "networkidle" });
    await page.waitForSelector("#epd-canvas");

    // Verify initial noon quote loaded
    const initMeta = await page.textContent("#quote-source-meta");
    assert.ok(initMeta && initMeta.includes("twelve o'clock"), `Unexpected initial meta: ${initMeta}`);

    // Scan WiFi & configure SSID + NTP + Asia/Shanghai timezone
    await page.click("#btn-scan-wifi");
    await page.waitForSelector("#wifi-scan-list .chip");
    await page.click("#wifi-scan-list .chip >> nth=0");
    await page.fill("#wifi-pass", "demo-studio-wifi-pass");
    await page.selectOption("#wifi-tz", "CST-8");
    await page.click('#wifi-form button[type="submit"]');
    await page.waitForFunction(() => document.getElementById("pill-wifi")?.textContent?.includes("Studio_2.4G"));

    // Switch to Chinese & apply settings
    await page.selectOption("#set-lang", "zh");
    await page.selectOption("#set-font", "large");
    await page.click('#settings-form button[type="submit"]');
    await page.waitForFunction(() => document.getElementById("quote-source-meta")?.textContent?.includes("中文") || document.getElementById("quote-source-meta")?.textContent?.includes("公版"));

    // Negative test 1: client-side malformed JSON shows error toast cleanly (0 browser console errors)
    await page.fill("#pack-json", "{invalid-json");
    await page.click("#btn-upload-pack");
    await page.waitForFunction(() => document.getElementById("toast")?.classList.contains("error"));

    // Negative test 2: server-side API rejects invalid schema with 400
    const badApi = await page.request.post(`${BASE_URL}/api/quotes/upload`, {
      data: { pack_name: "Bad", lang: "en", quotes: [] },
    });
    assert.equal(badApi.status(), 400);

    // Load sample custom family quote pack and upload it
    await page.click("#btn-load-sample");
    await page.waitForFunction(() => (document.getElementById("pack-json")?.value || "").includes("sample-family-cinema"));
    await page.click("#btn-upload-pack");
    await page.waitForSelector('[data-pack-id="sample-family-cinema"]');

    // Preview 12:00 now hits the uploaded custom family quote!
    await page.click('.quick-times .chip[data-time="12:00"]');
    await page.waitForFunction(() => document.getElementById("quote-source-meta")?.textContent?.includes("十二点整"));

    // Trigger manual full refresh
    await page.click("#btn-refresh");
    await page.waitForFunction(() => document.getElementById("toast")?.textContent?.includes("全刷"));

    // Capture desktop screenshot with live custom quote rendered on 400x300 canvas
    await page.screenshot({ path: resolve(SCREENSHOT_DIR, "portal_desktop.png"), fullPage: true });

    // 2. Mobile (390x844): Verify phone Captive Portal responsiveness & preview 07:30 custom quote
    const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mPage = await mobileCtx.newPage();
    mPage.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    mPage.on("pageerror", (err) => pageErrors.push(err.message));

    await mPage.goto(BASE_URL, { waitUntil: "networkidle" });
    await mPage.click('.quick-times .chip[data-time="07:30"]');
    await mPage.waitForFunction(() => document.getElementById("quote-source-meta")?.textContent?.includes("七点半"));
    await mPage.screenshot({ path: resolve(SCREENSHOT_DIR, "portal_mobile.png"), fullPage: true });

    // Delete custom pack and verify clean fallback back to built-in Public Domain corpus
    await page.click('[data-pack-id="sample-family-cinema"] button.btn-danger');
    await page.waitForFunction(() => !document.querySelector('[data-pack-id="sample-family-cinema"]'));
    await page.click('.quick-times .chip[data-time="12:00"]');
    await page.waitForFunction(() => document.getElementById("quote-source-meta")?.textContent?.includes("日中"));

    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join("; ")}`);
    assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join("; ")}`);

    console.log("ALL PLAYWRIGHT CAPTIVE PORTAL E2E TESTS PASSED (Desktop 1280x800 + Mobile 390x844, 0 console/page errors).");
  } finally {
    await browser.close();
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
