#!/usr/bin/env node
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { startCompanionServer } from "../dist/src/server.js";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const jobOutputScreenshots = process.env.KVM_SCREENSHOT_DIR
  || path.resolve(__dirname, "../../../../../output/screenshots");
fs.mkdirSync(jobOutputScreenshots, { recursive: true });

async function main() {
  const srv = await startCompanionServer({ port: 0, host: "127.0.0.1" });
  const browser = await chromium.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });

  const errors = [];
  try {
    // 1. Desktop E2E flow (1440x900)
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await context.newPage();
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
    });
    page.on("pageerror", (err) => {
      errors.push(`pageerror: ${err.message}`);
    });

    await page.goto(srv.url, { waitUntil: "networkidle" });
    await page.waitForSelector('[data-testid="card-host-a"]');

    // Verify initial aliases & offline demo pill
    assert.equal(await page.textContent('[data-testid="mode-pill"]'), "离线演示模式");
    assert.equal(await page.inputValue('[data-testid="input-alias-a"]'), "MacBook 工作");
    assert.equal(await page.inputValue('[data-testid="input-alias-b"]'), "台式游戏");

    // Edit Host A alias and save
    await page.fill('[data-testid="input-alias-a"]', "MacBook Pro 办公");
    await page.click('[data-testid="btn-save-alias-a"]');
    await page.waitForTimeout(80);

    // Click center mechanical switch button -> transitions safely to Host B (~300ms)
    await page.click('[data-testid="btn-big-switch"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="stat-total"]')?.textContent === "1",
      null,
      { timeout: 3000 }
    );
    assert.equal(await page.textContent('[data-testid="stat-tob"]'), "1");
    assert.equal(await page.textContent("#badge-b"), "ACTIVE");
    await page.waitForTimeout(260);

    // Screenshot 1: Desktop active on Host B with switch history
    await page.screenshot({
      path: path.join(jobOutputScreenshots, "companion-desktop-host-b.png"),
      fullPage: true,
    });

    // Global hotkey Alt+1 -> switch back to Host A
    await page.keyboard.press("Alt+1");
    await page.waitForFunction(
      () => document.querySelector('[data-testid="stat-total"]')?.textContent === "2",
      null,
      { timeout: 3000 }
    );
    assert.equal(await page.textContent('[data-testid="stat-toa"]'), "1");
    assert.equal(await page.textContent("#badge-a"), "ACTIVE");

    // Test CDC interactive terminal
    await page.fill('[data-testid="cdc-input"]', "PING");
    await page.click('[data-testid="btn-cdc-send"]');
    await page.waitForFunction(
      () => (document.querySelector('[data-testid="cdc-output"]')?.textContent || "").includes("OK PONG"),
      null,
      { timeout: 2000 }
    );

    // Test overcurrent protection injection and reset
    await page.click('[data-testid="btn-sim-fault"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="fsm-state-label"]')?.textContent === "FAULT",
      null,
      { timeout: 2000 }
    );
    assert.equal(await page.textContent('[data-testid="stat-faults"]'), "1");
    await page.click('[data-testid="btn-reset-fault"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="fsm-state-label"]')?.textContent === "IDLE",
      null,
      { timeout: 2000 }
    );
    await page.waitForTimeout(260);

    // Screenshot 2: Desktop back on Host A after full E2E cycle
    await page.screenshot({
      path: path.join(jobOutputScreenshots, "companion-desktop-host-a.png"),
      fullPage: true,
    });
    await context.close();

    // 2. Mobile responsive check (390x844)
    const mCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mPage = await mCtx.newPage();
    mPage.on("pageerror", (err) => errors.push(`mobile pageerror: ${err.message}`));
    await mPage.goto(srv.url, { waitUntil: "networkidle" });
    await mPage.waitForSelector('[data-testid="card-host-a"]');
    await mPage.screenshot({
      path: path.join(jobOutputScreenshots, "companion-mobile.png"),
      fullPage: true,
    });
    await mCtx.close();

    assert.equal(errors.length, 0, `Unexpected browser errors:\n${errors.join("\n")}`);
    console.log(
      JSON.stringify(
        {
          ok: true,
          e2eChecksPassed: [
            "initial_offline_demo_state",
            "custom_alias_save",
            "mechanical_switch_safe_fsm_to_B",
            "hotkey_Alt1_back_to_A",
            "cdc_terminal_PING_PONG",
            "overcurrent_fault_and_reset",
            "desktop_and_mobile_screenshots",
          ],
          consoleErrors: 0,
          screenshotsDir: jobOutputScreenshots,
        },
        null,
        2
      )
    );
  } finally {
    await browser.close();
    await srv.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
