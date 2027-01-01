import assert from 'node:assert/strict';
import { mkdir, readFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const BASE_URL = process.env.BASE_URL || 'http://127.0.0.1:4173';
const SCREENSHOT_DIR =
  process.env.SCREENSHOT_DIR || path.resolve(__dirname, '../../../../../output/screenshots');

async function main() {
  await mkdir(SCREENSHOT_DIR, { recursive: true });

  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    const context = await browser.newContext({
      viewport: { width: 1440, height: 900 },
      acceptDownloads: true,
    });
    const page = await context.newPage();
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => {
      pageErrors.push(String(err));
    });

    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForSelector('[data-testid="kpi-voltage"]');
    await page.waitForTimeout(350);

    // 1. Verify EPR 140W default demo KPIs & PDO table
    const vText = await page.textContent('[data-testid="kpi-voltage"]');
    const pText = await page.textContent('[data-testid="kpi-power"]');
    const pdoRows = await page.locator('[data-testid="pdo-table"] tbody tr').count();
    assert.ok(vText && Number.parseFloat(vText) > 20, `Expected EPR voltage >20V, got: ${vText}`);
    assert.ok(pText && Number.parseFloat(pText) > 50, `Expected EPR power >50W, got: ${pText}`);
    assert.equal(pdoRows, 7, 'Expected 7 SPR+EPR PDO rows');

    // 2. Verify canvas hover crosshair & tooltip
    const canvasBox = await page.locator('canvas.waveform-canvas').boundingBox();
    assert.ok(canvasBox && canvasBox.width > 300 && canvasBox.height > 300, 'Canvas dimensions invalid');
    await page.mouse.move(canvasBox.x + canvasBox.width * 0.65, canvasBox.y + canvasBox.height * 0.5);
    await page.waitForSelector('[data-testid="waveform-tooltip"]');

    // Save desktop dark screenshot (with active hover crosshair + EPR 140W curve)
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, 'desktop-dark-epr140w.png'),
      fullPage: true,
    });
    await page.mouse.move(0, 0);

    // 3. Test CSV one-click export download
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.click('[data-testid="export-csv-btn"]'),
    ]);
    assert.ok(download.suggestedFilename().endsWith('.csv'), 'Downloaded file should be .csv');
    const dlPath = await download.path();
    assert.ok(dlPath, 'Download path missing');
    const csvText = await readFile(dlPath, 'utf8');
    assert.ok(csvText.includes('timestamp_ms,vbus_v,current_a,power_w'), 'CSV header missing');
    assert.ok(csvText.trim().split('\n').length > 200, 'CSV should contain >200 telemetry rows');

    // 4. Test Faulty 3A High-R Cable scenario
    await page.selectOption('[data-testid="scenario-select"]', 'bad-cable');
    await page.waitForTimeout(200);
    const verdict = await page.textContent('[data-testid="cable-verdict-badge"]');
    const rText = await page.textContent('[data-testid="cable-resistance-val"]');
    assert.ok(verdict?.includes('High-R Cable Fault'), `Expected fault verdict, got: ${verdict}`);
    assert.ok(rText?.includes('285 mΩ'), `Expected 285 mΩ, got: ${rText}`);

    // 5. Test Bidirectional Reverse Flow scenario
    await page.selectOption('[data-testid="scenario-select"]', 'reverse-flow');
    await page.waitForTimeout(200);
    const curText = await page.textContent('[data-testid="kpi-current"]');
    assert.ok(curText?.includes('-'), `Expected negative reverse current, got: ${curText}`);

    // 6. Test Ripple Lane + Table View + Light Theme
    await page.selectOption('[data-testid="scenario-select"]', 'epr-140w');
    await page.click('[data-testid="ripple-toggle-btn"]');
    await page.click('[data-testid="theme-toggle-btn"]');
    await page.waitForTimeout(250);
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, 'desktop-light-ripple.png'),
      fullPage: true,
    });

    await page.click('[data-testid="table-view-btn"]');
    await page.waitForSelector('[data-testid="accessible-data-table"]');
    await page.click('[data-testid="table-view-btn"]');

    // 7. Test Mobile Viewport (390x844, zero horizontal overflow)
    await page.click('[data-testid="theme-toggle-btn"]'); // back to dark
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(250);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    assert.ok(overflow <= 2, `Mobile horizontal overflow detected: ${overflow}px`);
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, 'mobile-dark.png'),
      fullPage: true,
    });

    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join('; ')}`);
    console.log('PLAYWRIGHT_E2E_PASS: All 7 E2E checks & 3 visual screenshots verified (0 console/page errors)');
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error('PLAYWRIGHT_E2E_FAIL:', err);
  process.exit(1);
});
