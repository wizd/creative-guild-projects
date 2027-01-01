import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire('/opt/dev-tools/package.json');
const { chromium } = require('playwright');

const BASE_URL = process.env.FINDTAG_URL || 'http://127.0.0.1:4173/';
const SCREENSHOT_DIR = path.resolve(process.env.SCREENSHOT_DIR || '../../../../output/screenshots');
fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

function assert(cond, msg) {
  if (!cond) throw new Error(`E2E Assertion Failed: ${msg}`);
}

async function run() {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
    const page = await context.newPage();
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(String(err)));

    await page.goto(BASE_URL, { waitUntil: 'networkidle' });

    // 1. Verify GLB 3D enclosure actually loaded and parsed
    await page.waitForSelector('#glb-canvas[data-glb-loaded="true"]', { timeout: 10000 });
    const glbTris = Number(await page.getAttribute('#glb-canvas', 'data-glb-triangles'));
    assert(glbTris > 5000, `Expected >5000 triangles from real GLB, got ${glbTris}`);

    // 2. Verify dual tags rendered
    await page.waitForSelector('[data-testid="tag-card-keys-01"]');
    await page.waitForSelector('[data-testid="tag-card-pack-02"]');

    // Wait a beat so radar animation & GLB render settle cleanly
    await page.waitForTimeout(450);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'desktop-radar-zh.png'), fullPage: false });

    // 3. Test privacy MAC rotation
    const macBefore = await page.textContent('[data-testid="privacy-box"]');
    await page.click('[data-testid="btn-rotate-mac"]');
    const macAfter = await page.textContent('[data-testid="privacy-box"]');
    assert(macBefore && macAfter && macBefore !== macAfter, 'MAC & rotating token must change on epoch rotation');

    // 4. Test distance slider changes estimated distance
    const distBefore = await page.textContent('[data-testid="kpi-dist"]');
    await page.locator('#dist-slider').fill('8.2');
    await page.locator('#dist-slider').dispatchEvent('input');
    const distAfter = await page.textContent('[data-testid="kpi-dist"]');
    assert(distBefore !== distAfter, `Distance KPI should update after slider input (${distBefore} -> ${distAfter})`);

    // 5. Switch to Tag #2 (low battery), enable Ring + LED + Lost Mode
    await page.click('[data-testid="tag-card-pack-02"]');
    const lowBattVisible = await page.isVisible('#low-batt-warn');
    assert(lowBattVisible, 'Tag #2 (2360mV) should display low battery warning');

    await page.click('[data-testid="btn-ring"]');
    await page.click('[data-testid="btn-led"]');
    await page.click('[data-testid="btn-lost"]');
    const lostVisible = await page.isVisible('[data-testid="lost-panel"]');
    const advInterval = await page.textContent('[data-testid="kpi-adv"]');
    assert(lostVisible, 'Lost mode contact panel should appear');
    assert(advInterval?.includes('1000'), `Lost mode should switch adv interval to 1000 ms, got ${advInterval}`);

    await page.waitForTimeout(450);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'desktop-ring-lost.png'), fullPage: false });

    // 6. Test EN locale switch
    await page.click('#btn-locale');
    const enTitle = await page.textContent('header p');
    assert(enTitle?.includes('Open-Source Low-Power BLE'), 'English locale switch should update UI text');

    // 7. Mobile viewport verification (390x844)
    const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
    const mobilePage = await mobileCtx.newPage();
    mobilePage.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(`mobile:${msg.text()}`);
    });
    mobilePage.on('pageerror', (err) => pageErrors.push(`mobile:${String(err)}`));
    await mobilePage.goto(BASE_URL, { waitUntil: 'networkidle' });
    await mobilePage.waitForSelector('#glb-canvas[data-glb-loaded="true"]', { timeout: 10000 });
    await mobilePage.waitForTimeout(400);
    await mobilePage.screenshot({ path: path.join(SCREENSHOT_DIR, 'mobile-radar.png'), fullPage: false });
    await mobileCtx.close();

    assert(consoleErrors.length === 0, `Console errors encountered: ${consoleErrors.join('; ')}`);
    assert(pageErrors.length === 0, `Page errors encountered: ${pageErrors.join('; ')}`);

    console.log(
      JSON.stringify(
        {
          ok: true,
          glb_triangles: glbTris,
          mac_rotated: `${macBefore?.slice(0, 26)} -> ${macAfter?.slice(0, 26)}`,
          distance_updated: `${distBefore} -> ${distAfter}`,
          lost_mode_interval: advInterval,
          console_errors: 0,
          page_errors: 0,
          screenshots: [
            path.join(SCREENSHOT_DIR, 'desktop-radar-zh.png'),
            path.join(SCREENSHOT_DIR, 'desktop-ring-lost.png'),
            path.join(SCREENSHOT_DIR, 'mobile-radar.png'),
          ],
        },
        null,
        2
      )
    );
  } finally {
    await browser.close();
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
