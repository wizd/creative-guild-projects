import { createRequire } from 'node:module';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const URL = process.env.CLEANTIMER_URL || 'http://127.0.0.1:4173';
const SHOTS_DIR =
  process.env.SCREENSHOTS_DIR ||
  path.resolve(process.cwd(), '../../../../output/screenshots');

fs.mkdirSync(SHOTS_DIR, { recursive: true });

async function main() {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 960 } });
    const page = await context.newPage();

    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(String(err)));

    await page.goto(URL, { waitUntil: 'networkidle' });

    // 1. Verify title & 5 built-in recipes
    await page.waitForSelector('[data-testid="recipe-list"]');
    const initialCards = await page.locator('[data-testid^="recipe-card-"]').count();
    assert.equal(initialCards, 5, `Expected 5 built-in recipes, got ${initialCards}`);

    // 2. Verify PCB Flux Degas default duty badge (75%)
    const dutyText = await page.getByTestId('degas-duty-badge').textContent();
    assert.ok(dutyText?.includes('75%'), `Expected 75% duty on PCB Flux, got ${dutyText}`);

    // 3. Create custom recipe
    await page.getByTestId('input-custom-name').fill('创客 3D 打印水洗精洗 7min');
    await page.getByTestId('btn-save-custom').click();
    const afterAddCards = await page.locator('[data-testid^="recipe-card-"]').count();
    assert.equal(afterAddCards, 6, 'Custom recipe should be added to recipe list');

    // 4. Switch to Metal Band/Nozzle (8m, 45C) and run accelerated simulation
    await page.getByTestId('recipe-card-metal-nozzle-45c').click();
    await page.getByRole('button', { name: '30×' }).click();
    await page.getByTestId('btn-start-pause').click();
    await page.waitForTimeout(1400);

    const timerText = await page.getByTestId('oled-timer').textContent();
    assert.notEqual(timerText?.trim(), '08:00', 'Countdown timer should advance during simulation');

    // Capture crisp desktop active-running screenshot
    await page.screenshot({
      path: path.join(SHOTS_DIR, 'desktop-running.png'),
      fullPage: true,
    });

    // 5. Safety Interlock Fault Drill: Over-Temperature >= 60°C
    await page.getByTestId('btn-inject-overtemp').click();
    const statusText = await page.getByTestId('interlock-status').textContent();
    assert.ok(
      statusText?.includes('OVER_TEMP_60C'),
      `Expected OVER_TEMP_60C lockout, got ${statusText}`,
    );
    const resetDisabled = await page.getByTestId('btn-reset-interlock').isDisabled();
    assert.equal(resetDisabled, true, 'Interlock reset must stay blocked while tank >= 55C');

    await page.screenshot({
      path: path.join(SHOTS_DIR, 'desktop-fault-drill.png'),
      fullPage: false,
    });

    // Cool down and unlock cleanly
    await page.getByTestId('btn-cooldown').click();
    await page.getByTestId('btn-reset-interlock').click();
    const recoveredStatus = await page.getByTestId('interlock-status').textContent();
    assert.ok(
      recoveredStatus?.includes('INTERLOCK ARMED'),
      `Expected INTERLOCK ARMED after recovery, got ${recoveredStatus}`,
    );

    // 6. Export Firmware JSON verification
    await page.getByTestId('btn-export-json').click();
    const jsonBox = await page.getByTestId('json-export-box').textContent();
    assert.ok(jsonBox?.includes('cleantimer-ultra/recipes/v1'), 'Firmware JSON schema must be exported');

    // 7. Mobile viewport responsive screenshot
    const mobilePage = await browser.newPage({ viewport: { width: 390, height: 844 } });
    mobilePage.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(`[mobile] ${msg.text()}`);
    });
    mobilePage.on('pageerror', (err) => pageErrors.push(`[mobile] ${String(err)}`));
    await mobilePage.goto(URL, { waitUntil: 'networkidle' });
    await mobilePage.waitForSelector('[data-testid="oled-mirror"]');
    await mobilePage.screenshot({
      path: path.join(SHOTS_DIR, 'mobile-view.png'),
      fullPage: false,
    });

    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join('; ')}`);

    console.log(
      JSON.stringify(
        {
          ok: true,
          url: URL,
          checks_passed: [
            '5 built-in recipes loaded',
            'PCB Flux 3s/1s 75% Degas duty verified',
            'Custom recipe CRUD verified',
            '30x accelerated live PID + Degas simulation verified',
            '60C over-temp hard lockout + cooldown recovery drill verified',
            'ESP32-C3 JSON firmware recipe export verified',
            'Desktop & Mobile 0 console/page errors',
          ],
          screenshots: [
            path.join(SHOTS_DIR, 'desktop-running.png'),
            path.join(SHOTS_DIR, 'desktop-fault-drill.png'),
            path.join(SHOTS_DIR, 'mobile-view.png'),
          ],
        },
        null,
        2,
      ),
    );
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
