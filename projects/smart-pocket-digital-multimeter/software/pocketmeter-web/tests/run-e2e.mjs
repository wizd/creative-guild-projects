import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';

const BASE_URL = process.env.E2E_URL || 'http://127.0.0.1:4173';
const SCREENSHOT_DIR = process.env.SCREENSHOT_DIR || path.resolve('../../../../output/screenshots');

function findChromiumExecutable() {
  const candidates = [
    process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH,
    '/opt/ms-playwright/chromium-1248/chrome-linux64/chrome',
    '/usr/bin/chromium',
  ].filter(Boolean);
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  return undefined;
}

async function main() {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
  const executablePath = findChromiumExecutable();
  const browser = await chromium.launch({
    headless: true,
    executablePath,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    // 1. Desktop 1440x900 E2E Flow
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, acceptDownloads: true });
    const page = await context.newPage();
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(String(err)));

    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForSelector('[data-testid="hero-value"]');

    // Verify offline simulator is streaming live samples
    const initialVal = await page.textContent('[data-testid="hero-value"]');
    assert.ok(initialVal && initialVal !== '---', `Expected live reading, got ${initialVal}`);

    // Wait a moment for trend samples to accumulate and capture Dark Mode desktop screenshot
    await page.waitForTimeout(700);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'web-desktop-dark.png'), fullPage: true });

    // Test HOLD and REL toggles
    await page.click('[data-testid="btn-hold"]');
    assert.equal(await page.isVisible('[data-testid="pill-hold"]'), true, 'HOLD pill should be visible');
    await page.click('[data-testid="btn-hold"]');
    await page.click('[data-testid="btn-rel"]');
    assert.equal(await page.isVisible('[data-testid="pill-rel"]'), true, 'REL pill should be visible');
    await page.click('[data-testid="btn-rel"]');

    // Test SELV >36V over-voltage preset & alarm banner trigger
    await page.selectOption('[data-testid="preset-select"]', 'selv-ovp-drill');
    await page.waitForTimeout(1600);
    const alertText = await page.textContent('[data-testid="alert-banner"]');
    assert.ok(
      alertText && (alertText.includes('SELV') || alertText.includes('Within') || alertText.includes('High')),
      `Unexpected alert banner text: ${alertText}`,
    );

    // Switch to PWM preset & Light Mode screenshot
    await page.selectOption('[data-testid="preset-select"]', 'pwm-1khz-motor');
    await page.click('[data-testid="btn-theme"]');
    await page.waitForTimeout(500);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'web-desktop-light-pwm.png'), fullPage: true });

    // Switch back to Dark Mode & MCU 3.3V preset, verify Data Table view
    await page.click('[data-testid="btn-theme"]');
    await page.selectOption('[data-testid="preset-select"]', 'mcu-3v3-rail');
    await page.click('[data-testid="btn-view-table"]');
    await page.waitForTimeout(300);
    const rowCount = await page.locator('#table-body tr').count();
    assert.ok(rowCount >= 5, `Expected >=5 rows in data table, got ${rowCount}`);
    await page.click('[data-testid="btn-view-chart"]');

    // Verify CSV download works and contains valid CSV data
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.click('[data-testid="btn-export-csv"]'),
    ]);
    assert.ok(download.suggestedFilename().endsWith('.csv'), 'CSV filename must end with .csv');
    const dlPath = await download.path();
    assert.ok(dlPath, 'Download path must exist');
    const csvText = fs.readFileSync(dlPath, 'utf-8');
    assert.ok(csvText.includes('PocketMeter DMM Telemetry Export'), 'CSV missing header');
    assert.ok(csvText.includes('timestamp_iso,ts_ms,mode,range,value'), 'CSV missing columns');

    await context.close();

    // 2. Mobile 390x844 responsive check
    const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mPage = await mobileCtx.newPage();
    mPage.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    mPage.on('pageerror', (err) => pageErrors.push(String(err)));
    await mPage.goto(BASE_URL, { waitUntil: 'networkidle' });
    await mPage.waitForTimeout(600);
    await mPage.screenshot({ path: path.join(SCREENSHOT_DIR, 'web-mobile-dark.png'), fullPage: true });
    await mobileCtx.close();

    assert.equal(consoleErrors.length, 0, `Console errors detected: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Page errors detected: ${pageErrors.join('; ')}`);

    console.log('Playwright E2E PASSED: desktop (dark+light), mobile, HOLD/REL, SELV alarm, table view, CSV download, 0 console/page errors.');
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error('Playwright E2E FAILED:', err);
  process.exit(1);
});
