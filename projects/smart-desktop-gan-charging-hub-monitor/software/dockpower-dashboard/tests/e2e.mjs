import assert from 'node:assert/strict';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const playwrightPath = process.env.PLAYWRIGHT_MODULE || '/opt/dev-tools/node_modules/playwright';
const { chromium } = require(playwrightPath);

const BASE_URL = process.env.BASE_URL || 'http://127.0.0.1:3100';
const SCREENSHOT_DIR = process.env.SCREENSHOT_DIR || path.resolve(process.cwd(), 'screenshots');
fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

async function run() {
  // Start local mock webhook receiver to verify real browser -> backend -> webhook loop
  const hookEvents = [];
  const hookServer = http.createServer((req, res) => {
    const chunks = [];
    req.on('data', (c) => chunks.push(c));
    req.on('end', () => {
      hookEvents.push(JSON.parse(Buffer.concat(chunks).toString('utf8')));
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end('{"ok":true}');
    });
  });
  await new Promise((resolve) => hookServer.listen(0, '127.0.0.1', resolve));
  const hookPort = hookServer.address().port;
  const hookUrl = `http://127.0.0.1:${hookPort}/webhook`;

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

    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForSelector('[data-testid="port-card-C1"]');
    await page.waitForTimeout(1600);

    // 1. Verify initial 4-port telemetry & SVG charts rendered
    const totalPowerText = await page.locator('[data-testid="total-power"]').innerText();
    assert.ok(Number(totalPowerText) > 50, `Expected initial total power >50W, got ${totalPowerText}`);
    const powerLines = await page.locator('[data-testid="power-chart"] svg polyline').count();
    const thermalLines = await page.locator('[data-testid="thermal-chart"] svg polyline').count();
    assert.equal(powerLines, 6, 'Expected 6 polylines in power chart (budget + C1..C4 + total)');
    assert.equal(thermalLines, 3, 'Expected 3 polylines in thermal chart (fan + NTC AB + NTC CD)');

    // 2. Test 3 allocation modes via UI clicks
    await page.click('[data-testid="mode-night_quiet"]');
    await page.waitForFunction(() =>
      document.querySelector('[data-testid="budget-label"]')?.textContent?.includes('65.0 W'),
    );
    await page.click('[data-testid="mode-single_100w"]');
    await page.waitForFunction(() =>
      document.querySelector('[data-testid="budget-label"]')?.textContent?.includes('140.0 W'),
    );
    await page.click('[data-testid="mode-ai_dynamic"]');

    // 3. Adjust C1 limit slider to 45W and verify SQLite persistence across full reload
    await page.locator('[data-testid="limit-slider-C1"]').evaluate((el) => {
      el.value = '45';
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
    });
    await page.waitForFunction(() =>
      document.querySelector('[data-testid="limit-val-C1"]')?.textContent?.includes('45 W'),
    );
    await page.reload({ waitUntil: 'networkidle' });
    await page.waitForSelector('[data-testid="limit-val-C1"]');
    const persistedLimit = await page.locator('[data-testid="limit-val-C1"]').innerText();
    assert.equal(persistedLimit.trim(), '45 W', 'C1 45W cap should persist in SQLite across reload');

    // Restore C1 to 100W for peak/thermal tests
    await page.locator('[data-testid="limit-slider-C1"]').evaluate((el) => {
      el.value = '100';
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
    });

    // 4. Verify Webhook test notification end-to-end
    await page.fill('[data-testid="webhook-url"]', hookUrl);
    await page.check('[data-testid="webhook-enable"]');
    await page.click('[data-testid="webhook-test"]');
    await page.waitForFunction(() =>
      document.querySelector('[data-testid="webhook-feedback"]')?.textContent?.includes('delivered:200'),
    );
    assert.ok(hookEvents.length >= 1, 'Expected mock webhook server to receive test payload');

    // 5. Verify Thermal Stress preset triggers stepped derating & visible badge
    await page.click('[data-testid="preset-thermal_stress"]');
    await page.waitForFunction(() => {
      const txt = document.querySelector('[data-testid="thermal-stage-pill"]')?.textContent || '';
      return txt.includes('DERATE_STAGE1') || txt.includes('DERATE_STAGE2');
    });
    await page.waitForTimeout(1200);
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, 'dashboard-thermal-derate.png'),
      fullPage: true,
    });

    // 6. Verify Trickle-Full preset triggers full-charge notification in event stream
    await page.click('[data-testid="preset-almost_full"]');
    await page.click('[data-testid="speed-toggle"]'); // 5x
    await page.waitForFunction(
      () => document.querySelector('[data-testid="events-list"]')?.textContent?.includes('已充满进入涓流'),
      { timeout: 10000 },
    );

    // 7. Switch back to crisp 4-device office demo (~108W) & wait a few ticks for rich SVG history curves
    await page.click('[data-testid="preset-office_4dev"]');
    await page.click('[data-testid="mode-ai_dynamic"]');
    await page.waitForTimeout(2500);
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, 'dashboard-desktop-1440x900.png'),
      fullPage: true,
    });

    // 8. Mobile 390x844 responsive check + screenshot
    const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mobilePage = await mobileCtx.newPage();
    mobilePage.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(`[mobile] ${msg.text()}`);
    });
    mobilePage.on('pageerror', (err) => pageErrors.push(`[mobile] ${String(err)}`));
    await mobilePage.goto(BASE_URL, { waitUntil: 'networkidle' });
    await mobilePage.waitForSelector('[data-testid="port-card-C1"]');
    await mobilePage.waitForTimeout(1200);
    // Ensure zero horizontal overflow on mobile
    const overflow = await mobilePage.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    assert.ok(overflow <= 2, `Mobile viewport has horizontal overflow: ${overflow}px`);
    await mobilePage.screenshot({
      path: path.join(SCREENSHOT_DIR, 'dashboard-mobile-390x844.png'),
      fullPage: true,
    });
    await mobileCtx.close();

    assert.equal(consoleErrors.length, 0, `Uncaught console errors: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Uncaught page errors: ${pageErrors.join('; ')}`);

    console.log(
      JSON.stringify(
        {
          ok: true,
          webhookEventsReceived: hookEvents.length,
          screenshots: [
            'dashboard-desktop-1440x900.png',
            'dashboard-thermal-derate.png',
            'dashboard-mobile-390x844.png',
          ],
          consoleErrors: 0,
          pageErrors: 0,
        },
        null,
        2,
      ),
    );
  } finally {
    await browser.close();
    await new Promise((resolve) => hookServer.close(resolve));
  }
}

run().catch((err) => {
  console.error('E2E FAILED:', err);
  process.exit(1);
});
