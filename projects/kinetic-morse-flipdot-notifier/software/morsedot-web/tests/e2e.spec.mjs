import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
// Resolve pre-installed Playwright from /opt/dev-tools or local node_modules
let chromium;
try {
  ({ chromium } = require("playwright"));
} catch {
  ({ chromium } = require("/opt/dev-tools/node_modules/playwright"));
}

const BASE_URL = process.env.MORSEDOT_URL || "http://127.0.0.1:3757";
const SCREENSHOT_DIR = process.env.SCREENSHOT_DIR || path.resolve(process.cwd(), "screenshots");
fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

async function main() {
  const browser = await chromium.launch({
    headless: true,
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
    await page.waitForSelector('[data-testid="chassis-faceplate"]');

    // Verify all 7 flip-dots rendered
    const dotCount = await page.locator('[data-testid^="flip-dot-"]').count();
    assert.equal(dotCount, 7, "Expected 7 flip-dot cells in faceplate");

    // 1. Send custom Morse text ("SOS")
    await page.fill('[data-testid="input-morse-text"]', "SOS");
    assert.equal(await page.textContent('[data-testid="live-morse-preview"]'), "... --- ...");
    await page.click('[data-testid="btn-send-morse"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="morse-tape"]')?.textContent?.includes("... --- ..."),
      null,
      { timeout: 5000 },
    );

    // Trigger signature Phase 1 TEST (UP) and capture desktop main screenshot
    await page.click('[data-testid="btn-test-up"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="morse-tape"]')?.textContent?.includes("..- .--."),
      null,
      { timeout: 5000 },
    );
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "web-desktop-morse.png"), fullPage: true });

    // 2. Switch to 7-Dot Progress Bar & Pomodoro tab -> set 72% (5/7 dots)
    await page.click('[data-testid="tab-progress"]');
    await page.click('[data-testid="btn-pct-72"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="progress-val"]')?.textContent === "72%",
      null,
      { timeout: 4000 },
    );
    await page.waitForFunction(
      () => document.querySelectorAll('[data-testid^="flip-dot-"][data-lit="true"]').length === 5,
      null,
      { timeout: 6000 },
    );
    const litAfter72 = await page.locator('[data-testid^="flip-dot-"][data-lit="true"]').count();
    assert.equal(litAfter72, 5, `Expected 5/7 lit dots at 72% progress, got ${litAfter72}`);

    // 3. Switch to Webhook Rules & Simulator tab -> add custom rule + trigger GitHub CI failure
    await page.click('[data-testid="tab-webhooks"]');
    await page.fill('[data-testid="rule-event"]', "release_cut");
    await page.fill('[data-testid="rule-morse"]', "SHIP");
    await page.selectOption('[data-testid="rule-priority"]', "high");
    await page.click('[data-testid="btn-add-rule"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="rules-table"]')?.textContent?.includes("release_cut"),
      null,
      { timeout: 4000 },
    );

    await page.click('[data-testid="btn-wh-gh-fail"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="event-list"]')?.textContent?.includes("workflow_run.failure"),
      null,
      { timeout: 4000 },
    );
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, "web-desktop-webhooks.png"), fullPage: true });

    // 4. Switch to Night DND tab -> Force Night DND -> verify all 7 dots park dark (lit=false)
    await page.click('[data-testid="tab-dnd"]');
    await page.click('[data-testid="btn-force-dnd"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="pill-mode"]')?.textContent?.includes("NIGHT_DND"),
      null,
      { timeout: 4000 },
    );
    await page.waitForFunction(
      () => document.querySelectorAll('[data-testid^="flip-dot-"][data-lit="true"]').length === 0,
      null,
      { timeout: 6000 },
    );
    const litInDnd = await page.locator('[data-testid^="flip-dot-"][data-lit="true"]').count();
    assert.equal(litInDnd, 0, `Expected 0 lit dots in Night DND, got ${litInDnd}`);

    // Wake back up to daytime & UP pose for clean mobile screenshot
    await page.click('[data-testid="btn-wake-day"]');
    await page.click('[data-testid="btn-all-on"]');
    await page.waitForFunction(
      () => document.querySelectorAll('[data-testid^="flip-dot-"][data-lit="true"]').length === 7,
      null,
      { timeout: 6000 },
    );

    // 5. Mobile responsive check (390x844)
    const mobilePage = await browser.newPage({ viewport: { width: 390, height: 844 } });
    mobilePage.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    mobilePage.on("pageerror", (err) => pageErrors.push(String(err)));
    await mobilePage.goto(BASE_URL, { waitUntil: "networkidle" });
    await mobilePage.waitForSelector('[data-testid="chassis-faceplate"]');
    await mobilePage.screenshot({ path: path.join(SCREENSHOT_DIR, "web-mobile.png"), fullPage: true });
    await mobilePage.close();

    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join("; ")}`);
    assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join("; ")}`);
    console.log("PLAYWRIGHT E2E PASS: 7-dot simulator, Morse, Progress 72%, Webhook rule + GitHub CI, Night DND, and Mobile layout verified with 0 errors.");
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error("PLAYWRIGHT E2E FAILED:", err);
  process.exit(1);
});
