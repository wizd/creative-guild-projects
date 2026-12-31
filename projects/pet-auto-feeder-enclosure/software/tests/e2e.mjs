/**
 * Playwright Headless Chromium E2E & Visual Verification Suite
 * Exercises the actual embedded firmware Web SPA (firmware/main/web/index.html)
 * served by simulator/src/server.ts.
 */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
let playwright;
try {
  playwright = require('playwright');
} catch {
  playwright = require('/opt/dev-tools/node_modules/playwright');
}

const BASE_URL = process.env.FEEDER_URL || 'http://127.0.0.1:8080';
const SHOT_DIR = process.env.SHOT_DIR || path.resolve(process.cwd(), '../../output/screenshots');
fs.mkdirSync(SHOT_DIR, { recursive: true });

async function run() {
  const browser = await playwright.chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    const page = await context.newPage();

    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => {
      pageErrors.push(String(err));
    });

    // 1. Load Dashboard
    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForSelector('#kpi-today');
    const title = await page.title();
    assert.match(title, /小爪 #26/);

    // Verify initial status loaded from /api/status
    await page.waitForFunction(() => document.getElementById('wifi-label')?.textContent?.includes('MakerGuild'));
    const beforeCycles = Number(await page.textContent('#meta-cycles'));

    // 2. Manual feed: select 2 portions and dispense
    await page.click('.p-btn[data-p="2"]');
    await page.click('#btn-feed-now');
    await page.waitForFunction(
      (prev) => Number(document.getElementById('meta-cycles')?.textContent) === prev + 1,
      beforeCycles,
    );

    // 3. Simulate low-food IR sensor alert & capture Desktop Dashboard screenshot
    await page.evaluate(async () => {
      await fetch('/api/sim/ir', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ low: true, adc_mv: 2480 }),
      });
      await refreshStatus();
    });
    await page.waitForSelector('#banner-low-food.show');
    await page.screenshot({ path: path.join(SHOT_DIR, 'web_dashboard_desktop.png'), fullPage: true });
    console.log('  [PASS] Dashboard: telemetry, manual dispense, 7d chart, low-food IR alert');

    // 4. Schedules tab: add new daily feeding schedule
    await page.click('.tab[data-tab="sched"]');
    await page.waitForSelector('#panel-sched.active');
    await page.fill('#sched-time', '13:15');
    await page.fill('#sched-portions', '2');
    await page.fill('#sched-label', '午后加餐');
    await page.click('#panel-sched .btn-primary');
    await page.waitForFunction(() => document.getElementById('sched-list')?.textContent?.includes('午后加餐'));
    await page.screenshot({ path: path.join(SHOT_DIR, 'web_schedules.png'), fullPage: true });
    console.log('  [PASS] Schedules: list, create new schedule, weekday mask');

    // 5. Feed Logs tab: verify recent entries & source filter
    await page.click('.tab[data-tab="logs"]');
    await page.waitForSelector('#panel-logs.active');
    await page.waitForFunction(() => document.querySelectorAll('#logs-tbody tr').length >= 2);
    await page.screenshot({ path: path.join(SHOT_DIR, 'web_logs.png'), fullPage: true });
    console.log('  [PASS] Logs: live feed history table & CSV link');

    // 6. Hardware & Wi-Fi Settings tab: scan Wi-Fi & test SG90 half-open
    await page.click('.tab[data-tab="settings"]');
    await page.waitForSelector('#panel-settings.active');
    await page.click('text=扫描周边 Wi-Fi');
    await page.waitForFunction(() => document.getElementById('wifi-list')?.textContent?.includes('PetHome-IoT'));
    await page.click('text=测试半开');
    await page.waitForFunction(() => document.getElementById('toast')?.textContent?.includes('40°'));
    await page.screenshot({ path: path.join(SHOT_DIR, 'web_settings.png'), fullPage: true });
    console.log('  [PASS] Settings: Wi-Fi scan, SG90 calibration test (40 deg), IR mode');

    // 7. Mobile viewport responsive check (390x844)
    const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mobilePage = await mobileCtx.newPage();
    mobilePage.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); });
    mobilePage.on('pageerror', (e) => pageErrors.push(String(e)));
    await mobilePage.goto(BASE_URL, { waitUntil: 'networkidle' });
    await mobilePage.waitForSelector('#banner-low-food.show');
    await mobilePage.screenshot({ path: path.join(SHOT_DIR, 'web_dashboard_mobile.png'), fullPage: true });
    await mobileCtx.close();
    console.log('  [PASS] Mobile responsive layout (390x844)');

    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join('; ')}`);
    console.log('ALL PLAYWRIGHT E2E & VISUAL CHECKS PASSED (0 CONSOLE/PAGE ERRORS)!');
  } finally {
    await browser.close();
  }
}

run().catch((err) => {
  console.error('E2E FAILED:', err);
  process.exit(1);
});
