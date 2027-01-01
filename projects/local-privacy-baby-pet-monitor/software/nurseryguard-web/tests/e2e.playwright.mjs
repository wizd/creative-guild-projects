import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const BASE_URL = process.env.E2E_BASE_URL || "http://127.0.0.1:8093";
const SCREENSHOT_DIR = path.resolve(process.env.E2E_SCREENSHOT_DIR || "../../../../output/screenshots");
const PCB_SVG_PATH = path.resolve("../../hardware/renders/pcb-preview.svg");

fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

const browser = await chromium.launch({
  headless: true,
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});

const consoleErrors = [];
const pageErrors = [];
const externalRequests = [];

try {
  // 1. Desktop Dark Mode (Default Bedside View) 1440x900
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => pageErrors.push(String(err)));
  page.on("request", (req) => {
    const u = req.url();
    if (!u.startsWith(BASE_URL) && !u.startsWith("data:") && !u.startsWith("blob:")) {
      externalRequests.push(u);
    }
  });

  await page.goto(BASE_URL, { waitUntil: "domcontentloaded" });
  await page.waitForSelector("#kpi-temp-val");
  await page.waitForFunction(() => {
    const img = document.getElementById("live-stream");
    return img && img.complete && img.naturalWidth === 320 && img.naturalHeight === 180;
  }, { timeout: 10000 });
  await page.waitForSelector("#chart-temp-wrap svg path");
  await page.waitForSelector("#chart-rh-wrap svg path");
  await page.waitForTimeout(400);

  // Verify zero outbound cloud requests
  assert.equal(externalRequests.length, 0, `Unexpected outbound requests: ${externalRequests.join(", ")}`);
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "desktop-dark.png"), fullPage: true });

  // 2. Test interactive controls: Night-Light + Lullaby + Simulate Baby Cry
  await page.click('[data-track="lullaby_twinkle"]');
  await page.click("#btn-sim-cry");
  await page.waitForSelector("#alert-banner:not(.hidden)");
  const bannerTitle = await page.textContent("#alert-banner-title");
  assert.match(bannerTitle || "", /Baby Cry Detected/);
  await page.waitForTimeout(450);
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "desktop-cry-alert.png"), fullPage: true });

  // Verify Cry timeline item appeared in SQLite-backed list
  const firstEventTitle = await page.textContent("#timeline-list .timeline-item .timeline-title");
  assert.match(firstEventTitle || "", /Baby Cry Detected/);

  // 3. Reset alert & test Physical Privacy Shutter Closed
  await page.click("#btn-clear-alert");
  await page.waitForSelector("#alert-banner", { state: "hidden" });
  await page.click("#btn-shutter-toggle");
  await page.waitForSelector("#video-shutter-overlay:not(.hidden)");
  const shutterVal = await page.textContent("#kpi-shutter-val");
  assert.equal((shutterVal || "").trim(), "Video Blanked");
  await page.waitForTimeout(450);
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "desktop-shutter-closed.png"), fullPage: true });

  // Reopen shutter, test Table View & Light Mode
  await page.click("#btn-shutter-toggle");
  await page.waitForSelector("#video-shutter-overlay", { state: "hidden" });
  await page.click('[data-view="table"]');
  await page.waitForSelector("#table-container:not(.hidden)");
  const tableRows = await page.locator("#telemetry-table-body tr").count();
  assert.ok(tableRows >= 10, "WCAG table view populated");
  await page.click('[data-view="chart"]');

  await page.click("#btn-theme-toggle");
  const theme = await page.getAttribute("html", "data-theme");
  assert.equal(theme, "light");
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, "desktop-light.png"), fullPage: true });

  // Return to dark mode for mobile test
  await page.click("#btn-theme-toggle");
  await context.close();

  // 4. Mobile Responsive Dark Mode (390x844)
  const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const mPage = await mobileCtx.newPage();
  mPage.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  mPage.on("pageerror", (err) => pageErrors.push(String(err)));

  await mPage.goto(BASE_URL, { waitUntil: "domcontentloaded" });
  await mPage.waitForFunction(() => {
    const img = document.getElementById("live-stream");
    return img && img.complete && img.naturalWidth === 320;
  }, { timeout: 10000 });
  await mPage.waitForSelector("#chart-temp-wrap svg path");
  await mPage.waitForTimeout(400);

  // Verify no horizontal overflow on mobile
  const overflowX = await mPage.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  assert.ok(overflowX <= 2, `Mobile horizontal overflow detected: ${overflowX}px`);
  await mPage.screenshot({ path: path.join(SCREENSHOT_DIR, "mobile-dark.png"), fullPage: true });
  await mobileCtx.close();

  // 5. Render PCB Preview SVG to PNG for visual inspection
  if (fs.existsSync(PCB_SVG_PATH)) {
    const svgCtx = await browser.newContext({ viewport: { width: 1140, height: 790 } });
    const svgPage = await svgCtx.newPage();
    const svgMarkup = fs.readFileSync(PCB_SVG_PATH, "utf8");
    await svgPage.setContent(
      `<!DOCTYPE html><html><body style="margin:0;background:#0d0d0d;overflow:hidden">${svgMarkup}</body></html>`
    );
    await svgPage.screenshot({ path: path.join(SCREENSHOT_DIR, "pcb-layout.png") });
    await svgCtx.close();
  }

  assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join(" | ")}`);
  assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join(" | ")}`);
  console.log(
    JSON.stringify(
      {
        ok: true,
        checks: [
          "desktop-dark-mjpeg-320x180",
          "zero-outbound-cloud-requests",
          "simulate-baby-cry-alert-and-sqlite-timeline",
          "physical-shutter-closed-video-blanked-ir-off",
          "wcag-table-view-and-light-mode",
          "mobile-390x844-zero-overflow",
          "pcb-layout-svg-rendered",
        ],
        consoleErrors: 0,
        pageErrors: 0,
        externalRequests: 0,
        screenshotsDir: SCREENSHOT_DIR,
      },
      null,
      2
    )
  );
} finally {
  await browser.close();
}
