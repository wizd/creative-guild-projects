import assert from 'node:assert/strict';
import { mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
// Resolve pre-installed playwright from /opt/dev-tools/node_modules or local node_modules
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || '/opt/dev-tools/node_modules/playwright');

const BASE_URL = process.env.BREWFLOW_URL || 'http://127.0.0.1:3100';
const SHOT_DIR = resolve(process.env.SHOT_DIR || '/workspace/jobs/20261231-bb718c6a/output/screenshots');
mkdirSync(SHOT_DIR, { recursive: true });

async function main() {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await context.newPage();

    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(String(err)));

    console.log('1. Loading Live Brew dashboard:', BASE_URL);
    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForSelector('[data-testid="sim-start-btn"]');

    // 2. Run real-time 4:6 Simulator briefly, then Instant Complete Full 4:6 Curve
    console.log('2. Starting 4:6 Simulator live stream & completing curve...');
    await page.click('[data-testid="sim-start-btn"]');
    await page.waitForTimeout(800);
    await page.click('[data-testid="sim-instant-btn"]');
    await page.waitForFunction(() => {
      const el = document.querySelector('[data-testid="kpi-weight"]');
      return el && el.textContent && el.textContent.includes('300.0');
    }, { timeout: 10000 });

    const weightText = await page.textContent('[data-testid="kpi-weight"]');
    const ratioText = await page.textContent('[data-testid="kpi-ratio"]');
    assert.ok(weightText?.includes('300.0'), `Expected 300.0g, got ${weightText}`);
    assert.ok(ratioText?.includes('1:15.0'), `Expected 1:15.0 ratio, got ${ratioText}`);

    // Capture Desktop Light Mode Live Brew Dashboard screenshot
    await page.screenshot({ path: resolve(SHOT_DIR, '01-live-dashboard-desktop-light.png'), fullPage: true });

    // Verify WCAG Table View toggle on telemetry chart
    await page.click('[data-testid="toggle-curve-table"]');
    await page.waitForSelector('[data-testid="curve-data-table"]');
    await page.click('[data-testid="toggle-curve-table"]');

    // 3. Save simulated 4:6 brew into SQLite Journal
    console.log('3. Saving simulated 4:6 brew to SQLite Journal...');
    await page.fill('#brew-title-input', 'E2E Verified 4:6 Yirgacheffe');
    await page.fill('#brew-notes-input', 'Crisp stone fruit and jasmine tea balance');
    await page.click('[data-testid="save-brew-btn"]');
    await page.waitForSelector('[data-testid="save-brew-banner"]');

    // 4. Switch to Journal & Compare view — verify new brew, Flavor Radar & edit score
    console.log('4. Verifying Journal, Flavor Radar & Historical Comparison...');
    await page.click('[data-testid="nav-journal"]');
    await page.waitForSelector('[data-testid="brew-history-table"]');
    const tableText = await page.textContent('[data-testid="brew-history-table"]');
    assert.ok(tableText?.includes('E2E Verified 4:6 Yirgacheffe'), 'Saved brew missing in history table');

    // Edit flavor score on newest brew
    const firstRateBtn = page.locator('[data-testid^="edit-score-"]').first();
    await firstRateBtn.click();
    await page.waitForSelector('[data-testid="score-editor-modal"]');
    await page.fill('#edit-tasting-notes', 'Updated via E2E flavor radar test: silky bergamot');
    await page.click('[data-testid="save-score-submit"]');
    await page.waitForSelector('[data-testid="score-editor-modal"]', { state: 'detached' });
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(150);

    await page.screenshot({ path: resolve(SHOT_DIR, '02-journal-radar-compare-desktop.png'), fullPage: true });

    // 5. Switch to Bean Inventory & add a specialty coffee bag
    console.log('5. Verifying Bean Inventory CRUD...');
    await page.click('[data-testid="nav-beans"]');
    await page.waitForSelector('[data-testid="add-bean-form"]');
    await page.fill('#bean-name', 'Kenya Nyeri Kariru AA');
    await page.fill('#bean-roaster', 'Creative Guild Roasters');
    await page.fill('#bean-origin', 'Kenya · Nyeri 1850m');
    await page.fill('#bean-notes', 'Blackcurrant, hibiscus, cane sugar');
    await page.click('[data-testid="add-bean-submit"]');
    await page.waitForFunction(() => {
      const g = document.querySelector('[data-testid="bean-inventory-grid"]');
      return g && g.textContent && g.textContent.includes('Kenya Nyeri Kariru AA');
    });
    await page.screenshot({ path: resolve(SHOT_DIR, '03-beans-inventory-desktop.png'), fullPage: true });

    // 6. Switch to Recipe Library & create custom recipe, then load into Live Brew
    console.log('6. Verifying Recipe Library CRUD...');
    await page.click('[data-testid="nav-recipes"]');
    await page.waitForSelector('[data-testid="add-recipe-form"]');
    await page.fill('#rec-name', 'Guild Iced Flash Brew');
    await page.fill('#rec-author', 'E2E Barista');
    await page.click('[data-testid="add-recipe-submit"]');
    await page.waitForFunction(() => {
      const g = document.querySelector('[data-testid="recipe-library-grid"]');
      return g && g.textContent && g.textContent.includes('Guild Iced Flash Brew');
    });

    // 7. Toggle Dark Mode & open Hardware Link modal, capture Dark Mode Desktop screenshot
    console.log('7. Testing Dark Mode & Hardware Link modal...');
    await page.click('[data-testid="nav-live"]');
    await page.click('[data-testid="toggle-theme"]');
    await page.waitForTimeout(200);
    await page.screenshot({ path: resolve(SHOT_DIR, '04-live-dashboard-desktop-dark.png'), fullPage: true });

    await page.click('[data-testid="open-hw-modal"]');
    await page.waitForSelector('[aria-label="BrewFlow Hardware Telemetry Specs"]');
    await page.click('button:has-text("Close")');

    // 8. Mobile Responsive Check (390x844)
    console.log('8. Verifying Mobile 390x844 layout...');
    const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mobilePage = await mobileCtx.newPage();
    mobilePage.on('pageerror', (err) => pageErrors.push(String(err)));
    await mobilePage.goto(BASE_URL, { waitUntil: 'networkidle' });
    await mobilePage.waitForSelector('[data-testid="kpi-weight"]');
    await mobilePage.screenshot({ path: resolve(SHOT_DIR, '05-live-dashboard-mobile.png'), fullPage: true });
    await mobileCtx.close();

    assert.equal(consoleErrors.length, 0, `Console errors found: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Page errors found: ${pageErrors.join('; ')}`);
    console.log('ALL PLAYWRIGHT E2E CHECKS PASSED (0 console/page errors, 5 screenshots captured).');
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error('E2E FAILED:', err);
  process.exit(1);
});
