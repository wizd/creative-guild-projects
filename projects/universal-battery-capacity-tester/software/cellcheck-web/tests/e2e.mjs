import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';

const BASE_URL = process.env.CELLCHECK_URL || 'http://127.0.0.1:4173';
const SCREENSHOT_DIR = process.env.SCREENSHOT_DIR || path.resolve('../../../../output/screenshots');

fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

async function main() {
  const execPath = fs.existsSync('/usr/bin/chromium') ? '/usr/bin/chromium' : undefined;
  const browser = await chromium.launch({
    headless: true,
    executablePath: execPath,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, acceptDownloads: true });
    const page = await context.newPage();
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(err.message));

    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForSelector('.slot-card');

    // 1. Verify all 4 slot cards & SVG discharge chart render
    const slotCount = await page.locator('.slot-card').count();
    assert.equal(slotCount, 4, 'Expected 4 battery channel cards');
    const polylineCount = await page.locator('svg.discharge-svg polyline').count();
    assert.equal(polylineCount, 4, 'Expected 4 discharge curve polylines');

    // 2. Click Instant Complete so all 4 full curves and grades A/B/A/SCRAP populate
    await page.click('[data-action="instant-complete"]');
    await page.waitForTimeout(250);

    const completedText = await page.locator('.kpi-tile').nth(3).textContent();
    assert.ok(completedText && completedText.includes('4 / 4'), `Expected 4 / 4 completed, got: ${completedText}`);

    // 3. Test crosshair hover on SVG chart
    const hitEl = page.locator('.chart-hit-area');
    await hitEl.scrollIntoViewIfNeeded();
    const hitBox = await hitEl.boundingBox();
    assert.ok(hitBox, 'Expected chart hit area bounding box');
    await page.mouse.move(hitBox.x + hitBox.width * 0.45, hitBox.y + hitBox.height * 0.5);
    await page.waitForTimeout(150);
    const ttOpacity = await page.locator('.chart-tooltip').evaluate((el) => getComputedStyle(el).opacity);
    assert.equal(ttOpacity, '1', 'Expected chart tooltip visible on hover');

    // Save desktop dark screenshot (with active full curves)
    await page.mouse.move(5, 5);
    await page.waitForTimeout(120);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'desktop-dark.png'), fullPage: true });

    // 4. Switch X-axis to Energy (Wh) & switch to accessible Data Table and back
    await page.click('[data-action="x-metric"][data-metric="wh"]');
    await page.waitForTimeout(100);
    await page.click('[data-action="view-mode"][data-view="table"]');
    assert.equal(await page.locator('table.data-table tbody tr').count(), 4, 'Expected 4 rows in accessible data table');
    await page.click('[data-action="view-mode"][data-view="chart"]');
    await page.click('[data-action="x-metric"][data-metric="mah"]');

    // 5. Switch to Light theme + English language and capture screenshot
    await page.click('[data-action="toggle-theme"]');
    await page.click('[data-action="toggle-lang"]');
    await page.waitForTimeout(150);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'desktop-light-en.png'), fullPage: true });

    // Switch back to Dark + Chinese
    await page.click('[data-action="toggle-theme"]');
    await page.click('[data-action="toggle-lang"]');
    await page.waitForTimeout(120);

    // 6. Test Printable Battery Grade Labels Modal
    await page.click('[data-action="open-labels"]');
    await page.waitForSelector('#labels-modal.open');
    assert.equal(await page.locator('.battery-label').count(), 4, 'Expected 4 printable battery grade labels');
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'print-labels-modal.png') });
    await page.click('[data-action="close-labels"]');

    // 7. Test JSON & CSV exports trigger valid downloadable files
    const [csvDl] = await Promise.all([
      page.waitForEvent('download'),
      page.click('[data-action="export-csv"]'),
    ]);
    assert.equal(csvDl.suggestedFilename(), 'cellcheck-pro-curves.csv');
    const csvPath = await csvDl.path();
    assert.ok(csvPath && fs.readFileSync(csvPath, 'utf8').includes('channel,chemistry,grade'), 'CSV content valid');

    const [jsonDl] = await Promise.all([
      page.waitForEvent('download'),
      page.click('[data-action="export-json"]'),
    ]);
    assert.equal(jsonDl.suggestedFilename(), 'cellcheck-pro-session.json');
    const jsonPath = await jsonDl.path();
    const parsedJson = JSON.parse(fs.readFileSync(jsonPath, 'utf8'));
    assert.equal(parsedJson.summary.length, 4, 'JSON export contains 4 channel summaries');

    // 8. Mobile viewport check (390x844)
    const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mobilePage = await mobileCtx.newPage();
    mobilePage.on('pageerror', (err) => pageErrors.push(err.message));
    await mobilePage.goto(BASE_URL, { waitUntil: 'networkidle' });
    await mobilePage.click('[data-action="instant-complete"]');
    await mobilePage.waitForTimeout(200);
    await mobilePage.screenshot({ path: path.join(SCREENSHOT_DIR, 'mobile-dark.png'), fullPage: true });
    await mobileCtx.close();

    assert.equal(consoleErrors.length, 0, `Console errors detected: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Uncaught page errors detected: ${pageErrors.join('; ')}`);

    console.log(JSON.stringify({
      ok: true,
      url: BASE_URL,
      slots_verified: slotCount,
      curves_verified: polylineCount,
      exports_verified: ['cellcheck-pro-curves.csv', 'cellcheck-pro-session.json'],
      screenshots: [
        'desktop-dark.png',
        'desktop-light-en.png',
        'print-labels-modal.png',
        'mobile-dark.png',
      ],
      console_errors: 0,
      page_errors: 0,
    }, null, 2));
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
