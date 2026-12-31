#!/usr/bin/env node
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const baseUrl = process.env.APP_URL || "http://127.0.0.1:4173";
const shotsDir = process.env.SHOTS_DIR || "/workspace/jobs/20261231-9380a901/output/screenshots";
mkdirSync(shotsDir, { recursive: true });

const browser = await chromium.launch({
  headless: true,
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});

const consoleErrors = [];
const pageErrors = [];

try {
  // 1. Desktop 1440x900 E2E flow
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => pageErrors.push(String(err)));

  await page.goto(baseUrl, { waitUntil: "networkidle" });
  await page.waitForSelector("#deck-key-11");

  const statusText = await page.textContent("#conn-pill");
  assert.match(statusText || "", /SIMULATOR/);

  // Switch to Layer 2 (AI Studio)
  await page.click('[data-layer="2"]');
  const k0Legend = await page.textContent("#deck-key-0 .key-legend");
  assert.match(k0Legend || "", /M3:/);

  // Remap Key 8 on Layer 2 to Ctrl+Shift+K
  await page.click("#deck-key-8");
  await page.selectOption("#sel-act-type", "1");
  await page.check("#mod-ctrl");
  await page.check("#mod-shift");
  await page.selectOption("#sel-hid-key", "14"); // K = 0x0E = 14
  await page.click("#btn-apply-binding");
  const k8Legend = await page.textContent("#deck-key-8 .key-legend");
  assert.match(k8Legend || "", /Ctrl\+Shf\+K/);

  // Rotate Encoder 1 CW and press Encoder 2 to populate Live HID Monitor
  await page.click("#enc-0-cw");
  await page.click("#enc-1-press");
  const monitorText = await page.textContent("#hid-event-list");
  assert.match(monitorText || "", /ENC1 CW/);
  assert.match(monitorText || "", /ENC2 PRESS/);

  // Switch to Live Test mode and fire AI Macro Key 0
  await page.click("#mode-test");
  await page.click("#deck-key-0");
  const monitorAfterKey = await page.textContent("#hid-event-list");
  assert.match(monitorAfterKey || "", /MACRO\[3\]/);

  // Capture main Desktop screenshot on Layer 2 (AI Studio) with rich events & glow
  await page.screenshot({ path: path.join(shotsDir, "web-configurator-desktop.png"), fullPage: false });

  // Open RGB Studio tab and switch to Rainbow Wave
  await page.click('[data-tab="rgb"]');
  await page.selectOption("#sel-rgb-mode", "5");
  await page.waitForTimeout(150);
  await page.screenshot({ path: path.join(shotsDir, "web-configurator-rgb.png"), fullPage: false });

  // Open WebHID Hex Packet Inspector and verify TX/RX frames logged
  await page.click('[data-tab="packets"]');
  const pktCount = await page.locator(".pkt-line").count();
  assert.ok(pktCount >= 6, `Expected >=6 WebHID packet logs, got ${pktCount}`);

  // Save to Flash
  await page.click("#btn-save-flash");
  const toastText = await page.textContent("#toast");
  assert.match(toastText || "", /Saved config to RP2040 Flash/);

  // 2. Mobile 390x844 responsive check
  const mobile = await browser.newPage({ viewport: { width: 390, height: 844 } });
  mobile.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(`mobile: ${msg.text()}`);
  });
  mobile.on("pageerror", (err) => pageErrors.push(`mobile: ${String(err)}`));
  await mobile.goto(baseUrl, { waitUntil: "networkidle" });
  await mobile.waitForSelector("#deck-key-0");
  await mobile.screenshot({ path: path.join(shotsDir, "web-configurator-mobile.png"), fullPage: false });

  assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join("; ")}`);
  assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join("; ")}`);

  console.log(JSON.stringify({
    ok: true,
    desktop_e2e: "PASS",
    mobile_responsive: "PASS",
    webhid_packets_logged: pktCount,
    console_errors: 0,
    page_errors: 0,
    screenshots: [
      "web-configurator-desktop.png",
      "web-configurator-rgb.png",
      "web-configurator-mobile.png",
    ],
  }, null, 2));
} finally {
  await browser.close();
}
