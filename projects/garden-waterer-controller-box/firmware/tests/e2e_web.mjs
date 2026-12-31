import { createRequire } from 'node:module';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const BASE_URL = process.env.SIM_URL || 'http://127.0.0.1:18080';
const SHOT_DIR = process.env.SHOT_DIR || '/workspace/jobs/20261231-9b051176/output/screenshots';
fs.mkdirSync(SHOT_DIR, { recursive: true });

async function main() {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage']
  });

  const errors = [];
  const context = await browser.newContext({ viewport: { width: 1280, height: 860 } });
  const page = await context.newPage();
  page.on('console', (msg) => {
    if (msg.type() === 'error') errors.push(`console.error: ${msg.text()}`);
  });
  page.on('pageerror', (err) => errors.push(`pageerror: ${err.message}`));

  await page.goto(BASE_URL, { waitUntil: 'networkidle' });
  await page.waitForSelector('.zone-card[data-zone="4"]');

  // 1. Verify 4 zone cards rendered
  const zoneCount = await page.locator('.zone-card').count();
  assert.equal(zoneCount, 4, 'Expected 4 zone cards');

  // 2. Manual valve open on Zone 1 -> capture live watering desktop screenshot
  await page.click('#btn-mode-manual');
  await page.waitForFunction(() => document.getElementById('btn-mode-manual').classList.contains('active'));

  await page.click('.zone-card[data-zone="1"] .btn-valve-toggle');
  await page.waitForSelector('.zone-card[data-zone="1"].watering');
  await page.screenshot({ path: path.join(SHOT_DIR, 'web_dashboard_desktop.png'), fullPage: true });

  // Wait 1.2s so duration >= 1s, then close valve
  await page.waitForTimeout(1200);
  await page.click('.zone-card[data-zone="1"] .btn-valve-toggle');
  await page.waitForFunction(() => !document.querySelector('.zone-card[data-zone="1"]').classList.contains('watering'));

  // 3. Edit Zone 3 via modal (enable 3rd zone)
  await page.click('.zone-card[data-zone="3"] .btn-zone-config');
  await page.waitForSelector('#zone-modal:not(.hidden)');
  await page.check('#ez-enabled');
  await page.selectOption('#ez-strategy', 'moisture');
  await page.click('#form-zone-edit button[type="submit"]');
  await page.waitForSelector('#zone-modal', { state: 'hidden' });
  await page.waitForFunction(() => !document.querySelector('.zone-card[data-zone="3"]').classList.contains('disabled-card'));

  // 4. Switch to AUTO mode and check History tab (should have >= 3 rows)
  await page.click('#btn-mode-auto');
  await page.click('.tab[data-tab="history"]');
  await page.waitForFunction(() => document.querySelectorAll('#history-tbody tr').length >= 3);
  await page.screenshot({ path: path.join(SHOT_DIR, 'web_history_desktop.png'), fullPage: true });

  // 5. Power & Deep Sleep tab
  await page.click('.tab[data-tab="power"]');
  await page.check('#pwr-sleep-en');
  await page.click('#form-power button[type="submit"]');
  await page.waitForFunction(() => document.getElementById('stat-sleep').textContent.includes('开启'));

  // 6. WiFi & NTP tab
  await page.click('.tab[data-tab="wifi"]');
  await page.waitForSelector('.scan-item');
  await page.click('.scan-item >> nth=0');
  const filledSsid = await page.inputValue('#wifi-ssid');
  assert.ok(filledSsid.length > 0, 'Expected SSID autofill from scan list');

  // 7. Mobile viewport screenshot on Dashboard
  await page.click('.tab[data-tab="zones"]');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(200);
  await page.screenshot({ path: path.join(SHOT_DIR, 'web_dashboard_mobile.png'), fullPage: true });

  await browser.close();
  assert.equal(errors.length, 0, `Browser errors detected: ${errors.join('; ')}`);
  console.log('E2E_WEB_PASS: All UI interactions verified with 0 console/page errors.');
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
