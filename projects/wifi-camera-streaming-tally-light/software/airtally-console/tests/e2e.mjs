import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const BASE_URL = process.env.BASE_URL || 'http://127.0.0.1:3480';
const SCREENSHOT_DIR = process.env.SCREENSHOT_DIR || path.resolve(process.cwd(), '../../../../output/screenshots');

fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

async function run() {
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
    page.on('pageerror', (err) => {
      pageErrors.push(err.message);
    });

    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForSelector('[data-testid="lamp-card-airtally-01"]');

    // 1. Verify initial 4-camera virtual studio state
    const lampCount = await page.textContent('[data-testid="lamp-count"]');
    assert.equal(lampCount?.trim(), '4', 'Expected 4 simulated AirTally lamps');
    assert.equal(await page.getAttribute('[data-testid="lamp-card-airtally-01"]', 'data-state'), 'PROGRAM');
    assert.equal(await page.getAttribute('[data-testid="lamp-card-airtally-02"]', 'data-state'), 'PREVIEW');

    // 2. Click LAN Scan
    await page.click('[data-testid="btn-scan-lan"]');
    await page.waitForTimeout(350);

    // 3. Click CUT -> CAM2 becomes PROGRAM (Red), CAM1 becomes PREVIEW (Green)
    await page.click('[data-testid="btn-cut"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="lamp-card-airtally-02"]')?.getAttribute('data-state') === 'PROGRAM'
    );
    assert.equal(await page.getAttribute('[data-testid="lamp-card-airtally-01"]', 'data-state'), 'PREVIEW');

    // 4. Toggle Recording (Blue) -> standby CAM3/CAM4 transition to RECORDING
    await page.click('[data-testid="btn-flag-rec"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="lamp-card-airtally-03"]')?.getAttribute('data-state') === 'RECORDING'
    );

    // Capture crisp desktop screenshot showing PGM (Red) + PVW (Green) + REC (Blue) + Low-Battery CAM4!
    const desktopShot = path.join(SCREENSHOT_DIR, 'console-desktop.png');
    await page.screenshot({ path: desktopShot, fullPage: true });

    // 5. Turn off Recording and turn on Mic Mute (Amber) -> standby lamps show MUTE_ALERT
    await page.click('[data-testid="btn-flag-rec"]');
    await page.click('[data-testid="btn-flag-mute"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="lamp-card-airtally-03"]')?.getAttribute('data-state') === 'MUTE_ALERT'
    );

    // 6. Remap airtally-04 camera slot from CAM4 -> CAM6
    await page.click('[data-testid="btn-edit-airtally-04"]');
    await page.selectOption('[data-testid="select-slot-airtally-04"]', '6');
    await page.click('[data-testid="btn-save-lamp-airtally-04"]');
    await page.waitForFunction(
      () => document.querySelector('[data-testid="lamp-card-airtally-04"]')?.getAttribute('data-slot') === 'CAM6'
    );

    // 7. Configure OBS WebSocket v5 host & port
    await page.selectOption('[data-testid="cfg-mode"]', 'obs_v5');
    await page.fill('[data-testid="cfg-host"]', '192.168.10.25');
    await page.fill('[data-testid="cfg-port"]', '4455');
    await page.click('[data-testid="btn-save-conn"]');
    await page.waitForFunction(() =>
      (document.querySelector('[data-testid="conn-status-pill"]')?.textContent || '').includes('192.168.10.25:4455')
    );

    // 8. Mobile responsive check (390x844)
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(200);
    const mobileShot = path.join(SCREENSHOT_DIR, 'console-mobile.png');
    await page.screenshot({ path: mobileShot, fullPage: false });

    assert.equal(consoleErrors.length, 0, `Unexpected console errors: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Unexpected page errors: ${pageErrors.join('; ')}`);

    console.log(
      JSON.stringify(
        {
          ok: true,
          baseUrl: BASE_URL,
          assertionsPassed: 8,
          consoleErrors: 0,
          pageErrors: 0,
          screenshots: [desktopShot, mobileShot],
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
  console.error('E2E FAILED:', err);
  process.exit(1);
});
