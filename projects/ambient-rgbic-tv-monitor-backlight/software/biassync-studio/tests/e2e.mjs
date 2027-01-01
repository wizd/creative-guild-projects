import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
let playwright;
for (const candidate of [
  'playwright',
  '/opt/dev-tools/node_modules/playwright',
  '/usr/local/lib/node_modules/playwright',
  '/usr/local/lib/node_modules/playwright-core',
  '/opt/node/lib/node_modules/playwright',
]) {
  try {
    playwright = require(candidate);
    break;
  } catch {
    // try next
  }
}
if (!playwright) {
  throw new Error('Could not resolve playwright module');
}

const URL = process.env.BIASSYNC_URL || 'http://127.0.0.1:4173';
const SHOT_DIR = process.env.SHOT_DIR || path.resolve('../../../output/screenshots');
fs.mkdirSync(SHOT_DIR, { recursive: true });

async function run() {
  const browser = await playwright.chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    // 1. Desktop viewport (1440x900)
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
    const page = await context.newPage();
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(String(err)));

    await page.goto(URL, { waitUntil: 'networkidle' });
    await page.waitForSelector('[data-testid="wall-canvas"]');
    await page.waitForTimeout(550);

    // Assert canvas renders non-blank imagery
    const canvasCheck = await page.evaluate(() => {
      const c = document.querySelector('#wall-canvas');
      if (!c) return { ok: false, nonZero: 0 };
      const ctx = c.getContext('2d');
      const data = ctx.getImageData(0, 0, Math.min(c.width, 300), Math.min(c.height, 200)).data;
      let nonZero = 0;
      for (let i = 0; i < data.length; i += 16) {
        if (data[i] + data[i + 1] + data[i + 2] > 40) nonZero++;
      }
      return { ok: c.width > 400 && c.height > 200 && nonZero > 50, nonZero };
    });
    assert.equal(canvasCheck.ok, true, `Wall canvas should render active pixels (got ${canvasCheck.nonZero})`);

    // Assert initial telemetry & Adalight packet header ("41 64 61")
    const hex1 = await page.textContent('[data-testid="packet-hex"]');
    assert.ok(hex1 && hex1.startsWith('41 64 61'), `Expected Adalight header 41 64 61, got: ${hex1}`);

    // Screenshot 1: Desktop Screen Sync (Cyberpunk Neon Rain)
    await page.screenshot({ path: path.join(SHOT_DIR, 'studio-desktop-sync.png'), fullPage: false });

    // 2. Test 4-edge LED configuration + Preset 300 LEDs + Current Limiter trigger
    await page.click('[data-preset="300"]');
    await page.waitForTimeout(300);
    const ledText = await page.textContent('[data-testid="led-pill"]');
    assert.ok(ledText && ledText.includes('300'), `Expected 300 LEDs, got ${ledText}`);

    // Lower total limit slider to 1200 mA and verify safety limiter engages
    await page.fill('[data-testid="slider-brightness"]', '255');
    await page.locator('[data-testid="slider-brightness"]').dispatchEvent('input');
    await page.fill('[data-testid="slider-max-ma"]', '1200');
    await page.locator('[data-testid="slider-max-ma"]').dispatchEvent('input');
    await page.waitForTimeout(350);
    const badgeText = await page.textContent('[data-testid="limit-badge"]');
    assert.ok(badgeText && (badgeText.includes('限流') || badgeText.includes('LIMITED')), `Expected limiter badge active, got: ${badgeText}`);

    // Restore default 55" preset & 3200 mA budget
    await page.click('[data-preset="55"]');
    await page.fill('[data-testid="slider-max-ma"]', '3200');
    await page.locator('[data-testid="slider-max-ma"]').dispatchEvent('input');

    // Switch movie scene to Solar Sunset
    await page.click('[data-scene="sunset"]');
    await page.waitForTimeout(350);

    // 3. Test Custom RGBIC Gradient Segments tab + adding a stop
    await page.click('[data-tab="segments"]');
    await page.waitForTimeout(350);
    await page.click('[data-testid="btn-add-seg"]');
    await page.waitForTimeout(350);
    const segRows = await page.locator('.segment-row').count();
    assert.equal(segRows, 5, 'Should have 5 custom RGBIC segments after adding one');
    await page.screenshot({ path: path.join(SHOT_DIR, 'studio-desktop-segments.png'), fullPage: false });

    // 4. Test 12 Standalone Modes tab (including 6500K Eye-Care Bias & Music Spectrum)
    await page.click('[data-tab="effects"]');
    await page.waitForTimeout(300);
    const effectBtns = await page.locator('[data-effect]').count();
    assert.equal(effectBtns, 12, 'Should display all 12 built-in modes');
    await page.click('[data-testid="effect-9"]'); // Music 3-Band Spectrum
    await page.waitForTimeout(350);
    await page.screenshot({ path: path.join(SHOT_DIR, 'studio-desktop-effects.png'), fullPage: false });

    // Switch protocol inspector to UDP DDP (:4048) and verify 0x41 header
    await page.click('[data-proto="ddp"]');
    await page.waitForTimeout(300);
    const ddpHex = await page.textContent('[data-testid="packet-hex"]');
    assert.ok(ddpHex && ddpHex.startsWith('41 '), `Expected DDP v1+PUSH header 41, got: ${ddpHex}`);

    await context.close();

    // 5. Mobile responsive viewport (390x844)
    const mCtx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
    const mPage = await mCtx.newPage();
    mPage.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    mPage.on('pageerror', (err) => pageErrors.push(String(err)));

    await mPage.goto(URL, { waitUntil: 'networkidle' });
    await mPage.waitForTimeout(450);
    await mPage.screenshot({ path: path.join(SHOT_DIR, 'studio-mobile.png'), fullPage: false });
    await mCtx.close();

    assert.equal(consoleErrors.length, 0, `Console errors found: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Uncaught page errors found: ${pageErrors.join('; ')}`);

    console.log('Playwright E2E PASSED: 0 console errors, 0 page errors, 4 screenshots saved.');
  } finally {
    await browser.close();
  }
}

run().catch((err) => {
  console.error('Playwright E2E FAILED:', err);
  process.exit(1);
});
