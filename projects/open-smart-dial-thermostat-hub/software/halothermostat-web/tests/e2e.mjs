import assert from 'node:assert/strict';
import { mkdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const baseUrl = process.env.BASE_URL ?? 'http://127.0.0.1:8080';
const screenshotDir = process.env.SCREENSHOT_DIR ?? resolve('..', '..', '..', '..', 'output', 'screenshots');
mkdirSync(screenshotDir, { recursive: true });

const consoleErrors = [];
const pageErrors = [];

const browser = await chromium.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-dev-shm-usage'],
});

try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => pageErrors.push(String(err)));

  // 1. Load Dashboard & verify initial state
  await page.goto(baseUrl, { waitUntil: 'networkidle' });
  await page.waitForSelector('#dial-target-readout');
  const initialTarget = await page.textContent('#dial-target-readout');
  assert.equal(initialTarget?.trim(), '22.5°', `Expected initial 22.5°, got ${initialTarget}`);

  // Verify 3 single-axis SVG charts rendered
  const chartCount = await page.locator('#charts-mount svg.chart-svg').count();
  assert.equal(chartCount, 3, 'Expected 3 separate single-axis charts');

  // Capture clean Desktop Dark screenshot (default obsidian & champagne view)
  await page.screenshot({ path: resolve(screenshotDir, 'desktop-dark.png'), fullPage: true });

  // 2. Test rotary setpoint +0.5°C step & verify persistence across reload
  await page.click('#btn-temp-up');
  await page.waitForFunction(
    () => document.querySelector('#dial-target-readout')?.textContent?.trim() === '23.0°',
  );
  await page.reload({ waitUntil: 'networkidle' });
  await page.waitForSelector('#dial-target-readout');
  assert.equal((await page.textContent('#dial-target-readout'))?.trim(), '23.0°');

  // 3. Test 5-minute compressor short-cycle protection demo
  await page.click('#btn-short-cycle');
  await page.waitForFunction(() => document.querySelector('#guard-pill')?.classList.contains('locked'));
  const guardText = await page.textContent('#guard-pill');
  assert.ok(guardText?.includes('4:15'), `Expected 4:15 compressor lockout, got ${guardText}`);

  // 4. Test adding a multi-room satellite probe and watching fused temp recompute
  await page.fill('#new-probe-name', 'Sunroom Probe');
  await page.fill('#new-probe-temp', '17.0');
  await page.click('#add-probe-form button[type="submit"]');
  await page.waitForFunction(() => document.querySelectorAll('.probe-card').length === 5);

  // 5. Test 7-day schedule editor save on Tuesday
  await page.click('.day-tab[data-day="1"]');
  await page.click('#btn-add-block');
  await page.waitForFunction(() => document.querySelectorAll('#sched-rows .sched-row').length === 5);

  // 6. Test accessible Table View & Light Warm Stone theme + English switch
  await page.click('#view-table-btn');
  await page.waitForSelector('#table-mount table.data-table');
  await page.click('#view-chart-btn');
  await page.click('#btn-theme');
  await page.click('#btn-lang');
  await page.waitForTimeout(150);
  await page.screenshot({ path: resolve(screenshotDir, 'desktop-light-en.png'), fullPage: true });

  // Switch back to Dark ZH & restore clean 22.5°C Heat view for Mobile capture
  await page.click('#btn-theme');
  await page.click('#btn-lang');
  await page.click('.mode-btn[data-mode="heat"]');
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(150);
  await page.screenshot({ path: resolve(screenshotDir, 'mobile-dark.png'), fullPage: true });

  assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join('; ')}`);
  assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join('; ')}`);
  console.log('Playwright E2E PASSED (0 console errors, 0 page errors, 3 screenshots saved)');
} finally {
  await browser.close();
}
