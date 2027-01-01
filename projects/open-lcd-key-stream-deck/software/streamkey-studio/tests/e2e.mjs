import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const URL = process.env.STUDIO_URL || 'http://127.0.0.1:4173';
const SHOTS_DIR =
  process.env.SCREENSHOTS_DIR || '/workspace/jobs/20261231-c0fa4f7c/output/screenshots';

fs.mkdirSync(SHOTS_DIR, { recursive: true });

const consoleErrors = [];
const pageErrors = [];

const browser = await chromium.launch({
  args: ['--no-sandbox', '--disable-dev-shm-usage'],
});

try {
  // 1. Desktop E2E flow (1440x900)
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    acceptDownloads: true,
  });
  const page = await context.newPage();
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => pageErrors.push(err.message));

  await page.goto(URL, { waitUntil: 'networkidle' });
  await page.waitForSelector('[data-testid="deck-key-0"]');

  // Verify 6 keys render
  for (let i = 0; i < 6; i++) {
    const vis = await page.locator(`[data-testid="deck-key-${i}"]`).isVisible();
    assert.equal(vis, true, `Key ${i} should be visible`);
  }

  // Screenshot 1: Default Studio Workspace (Desktop)
  await page.screenshot({ path: path.join(SHOTS_DIR, 'studio_desktop_home.png'), fullPage: false });

  // 2. Edit key #3 (index 2): change label + Emoji + OBS target
  await page.click('[data-testid="deck-key-2"]');
  await page.fill('[data-testid="input-key-label"]', 'LIVE CAM');
  await page.click('[data-testid="emoji-📹"]');
  await page.fill('[data-testid="input-obs-target"]', 'Overhead Bench Cam');
  const key2Text = await page.locator('[data-testid="deck-key-2"]').innerText();
  assert.ok(key2Text.includes('LIVE CAM'), 'Edited key label should update live on deck');
  assert.ok(key2Text.includes('📹'), 'Edited emoji should render on deck');

  // 3. Flash all 6 icons via Canvas -> RGB565 -> RLE565 binary frames
  await page.click('[data-testid="btn-sync-icons"]');
  await page.waitForFunction(() => {
    const txt = document.querySelector('[data-testid="protocol-console"]')?.textContent || '';
    return txt.includes('Flashed 6× 72×72 RGB565 Icons') && txt.includes('FRAME: 53 4B 01 03');
  });

  // 4. Enable Simulate Mode and test live key triggers + nested OBS folder navigation
  await page.click('[data-testid="btn-simulate-toggle"]');
  // Trigger key #1 (Mic Mute hotkey Ctrl+Shift+M)
  await page.click('[data-testid="deck-key-1"]');
  await page.waitForFunction(() => {
    const txt = document.querySelector('[data-testid="protocol-console"]')?.textContent || '';
    return txt.includes('HID Keyboard: Ctrl+Shift+M');
  });

  // Trigger key #4 (index 3 -> OBS Scenes folder)
  await page.click('[data-testid="deck-key-3"]');
  await page.waitForFunction(() => {
    const crumb = document.querySelector('[data-testid="folder-breadcrumb"]')?.textContent || '';
    return crumb.includes('OBS Scenes');
  });

  // Trigger key #3 inside OBS folder (index 2 -> Desktop Share)
  await page.click('[data-testid="deck-key-2"]');
  await page.waitForFunction(() => {
    const txt = document.querySelector('[data-testid="protocol-console"]')?.textContent || '';
    return txt.includes('Desktop Share');
  });

  // Screenshot 2: Simulate Mode inside nested OBS Folder + live protocol console
  await page.screenshot({ path: path.join(SHOTS_DIR, 'studio_simulate_folder.png'), fullPage: false });

  // Return to Home via Back key (index 0 in OBS folder)
  await page.click('[data-testid="deck-key-0"]');
  await page.waitForFunction(() => {
    const crumb = document.querySelector('[data-testid="folder-breadcrumb"]')?.textContent || '';
    return !crumb.includes('OBS Scenes') && crumb.includes('Home');
  });

  // 5. Flip to Page 2 using coral bottom Next button, then add Page 3
  await page.click('[data-testid="btn-page-next"]');
  await page.waitForFunction(() => {
    const crumb = document.querySelector('[data-testid="folder-breadcrumb"]')?.textContent || '';
    return crumb.includes('P2');
  });
  await page.click('[data-testid="btn-add-page"]');
  await page.waitForFunction(() => {
    const crumb = document.querySelector('[data-testid="folder-breadcrumb"]')?.textContent || '';
    return crumb.includes('P3');
  });

  // 6. Export JSON profile download verification
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    page.click('[data-testid="btn-export-json"]'),
  ]);
  assert.equal(download.suggestedFilename(), 'streamkey-lcd-profile.json');
  const dlPath = await download.path();
  const exported = JSON.parse(fs.readFileSync(dlPath, 'utf8'));
  assert.equal(exported.project, 'open-lcd-key-stream-deck');
  assert.equal(exported.folders[0].pages.length, 3, 'Exported profile should include newly added page 3');
  assert.equal(exported.folders[0].pages[0].keys[2].visual.label, 'LIVE CAM');

  // 7. Mobile viewport responsive check (390x844)
  const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const mobilePage = await mobileCtx.newPage();
  mobilePage.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  mobilePage.on('pageerror', (err) => pageErrors.push(err.message));
  await mobilePage.goto(URL, { waitUntil: 'networkidle' });
  await mobilePage.waitForSelector('[data-testid="deck-key-0"]');
  await mobilePage.screenshot({ path: path.join(SHOTS_DIR, 'studio_mobile.png'), fullPage: false });
  await mobileCtx.close();

  assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join('; ')}`);
  assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join('; ')}`);

  console.log(
    JSON.stringify(
      {
        ok: true,
        checks: [
          '6-key deck initial render',
          'live icon/emoji/OBS editing',
          'Canvas->RGB565->RLE565 6-key binary protocol flashing',
          'simulate mode HID hotkey & nested folder enter/back',
          'bottom page-next & add-page navigation',
          'JSON profile export & content integrity',
          'mobile 390x844 responsive layout',
        ],
        console_errors: 0,
        page_errors: 0,
        screenshots: ['studio_desktop_home.png', 'studio_simulate_folder.png', 'studio_mobile.png'],
      },
      null,
      2,
    ),
  );
} finally {
  await browser.close();
}
