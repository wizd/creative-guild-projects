import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const BASE_URL = process.env.BASE_URL || 'http://127.0.0.1:4173';
const SCREENSHOT_DIR =
  process.env.SCREENSHOT_DIR ||
  path.resolve(process.cwd(), '../../../../output/screenshots');

fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

async function main() {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const errors = [];
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  page.on('console', (msg) => {
    if (msg.type() === 'error') errors.push(`console.error: ${msg.text()}`);
  });
  page.on('pageerror', (err) => errors.push(`pageerror: ${err.message}`));

  await page.goto(BASE_URL, { waitUntil: 'networkidle' });

  // 1. Initial load & OLED verification
  const freq0 = await page.getByTestId('oled-freq').textContent();
  assert.match(freq0 ?? '', /162\.550 MHz/, `Expected NOAA WX7 initial freq, got: ${freq0}`);

  // 2. Switch region to Beijing and back to Seattle
  await page.selectOption('#select-region', 'cn-beijing');
  const bjFreq = await page.getByTestId('oled-freq').textContent();
  assert.match(bjFreq ?? '', /106\.1 MHz/, `Expected Beijing 106.1 MHz, got: ${bjFreq}`);
  await page.selectOption('#select-region', 'us-seattle');

  // 3. Add custom FM emergency preset
  await page.selectOption('#add-band', 'FM');
  await page.fill('#add-freq', '101.5');
  await page.fill('#add-label', 'Cascade Trail Relay');
  await page.fill('#add-call', 'KCTR');
  await page.click('#form-add-preset button[type="submit"]');
  const customFreq = await page.getByTestId('oled-freq').textContent();
  assert.match(customFreq ?? '', /101\.5 MHz/, `Expected custom 101.5 MHz, got: ${customFreq}`);

  // 4. Auto-scan & RSSI sort
  await page.click('#btn-autoscan');
  const scanText = await page.getByTestId('scan-results').textContent();
  assert.match(scanText ?? '', /dBµV/, 'Expected RSSI-sorted scan results');

  // 5. Goertzel 1050Hz wake & false-alarm rejection
  await page.selectOption('#select-goertzel', 'clean_1050');
  await page.click('#btn-run-goertzel');
  await page.getByTestId('alert-wake-banner').waitFor({ state: 'visible' });

  // Capture desktop screenshot with active 1050Hz wake banner & scan results
  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, 'web-desktop.png'),
    fullPage: true,
  });

  await page.click('#btn-ack-alert');
  await page.selectOption('#select-goertzel', 'false_950');
  await page.click('#btn-run-goertzel');
  const gMetrics = await page.getByTestId('goertzel-metrics').textContent();
  assert.match(gMetrics ?? '', /REJECT/, `Expected 950Hz REJECT, got: ${gMetrics}`);

  // 6. Runtime estimator change & C header export
  const rtBefore = await page.getByTestId('kpi-runtime').textContent();
  await page.selectOption('#select-power-mode', 'reverse_5v_phone');
  const rtAfter = await page.getByTestId('kpi-runtime').textContent();
  assert.notEqual(rtBefore, rtAfter, 'Expected runtime KPI to update when switching power mode');

  await page.click('#btn-export-c');
  const exportCode = await page.getByTestId('export-preview').textContent();
  assert.match(exportCode ?? '', /SOLARALERT_DEFAULT_PRESETS/, 'Expected C header export preview');

  // 7. Mobile viewport screenshot
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(150);
  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, 'web-mobile.png'),
    fullPage: true,
  });

  await browser.close();
  assert.equal(errors.length, 0, `Uncaught browser errors:\n${errors.join('\n')}`);
  console.log(JSON.stringify({ ok: true, testsPassed: 7, consoleErrors: 0, screenshots: ['web-desktop.png', 'web-mobile.png'] }, null, 2));
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
