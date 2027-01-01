#!/usr/bin/env node
/**
 * Playwright E2E Verification for SoundCalm Mini Studio
 * Verifies:
 *  - Zero uncaught page/console errors
 *  - 10 soundscape cards selectable
 *  - WebAudio audition toggle works cleanly
 *  - 5-band EQ sliders & tone cutoff update serialized JSON preset in real time
 *  - Child lock blocks accidental parameter edits
 *  - Export JSON triggers valid downloadable `soundcalm.preset.v1` file
 *  - Captures desktop (1440x900) and mobile (390x844) screenshots into output/screenshots/
 */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const URL = process.env.STUDIO_URL || 'http://127.0.0.1:4173';
const SCREENSHOT_DIR = process.env.SCREENSHOT_DIR || path.resolve(process.cwd(), '../../../output/screenshots');

fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

const browser = await chromium.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-dev-shm-usage', '--autoplay-policy=no-user-gesture-required'],
});

const errors = [];

try {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    acceptDownloads: true,
  });
  const page = await context.newPage();
  page.on('pageerror', (err) => errors.push(`pageerror: ${err.message}`));
  page.on('console', (msg) => {
    if (msg.type() === 'error') errors.push(`console.error: ${msg.text()}`);
  });

  await page.goto(URL, { waitUntil: 'networkidle' });

  // 1. Verify title and 10 soundscapes rendered
  const scCount = await page.locator('.sc-card').count();
  assert.equal(scCount, 10, `Expected 10 soundscapes, got ${scCount}`);

  // 2. Start WebAudio real-time synthesis
  await page.click('#btn-play-toggle');
  await page.waitForTimeout(250);
  const hwStatus = await page.textContent('#hw-status-badge');
  assert.match(hwStatus || '', /PLAYING/, `Expected PLAYING badge, got ${hwStatus}`);

  // 3. Switch to Classic Box Fan (#4) and adjust 60Hz EQ + Tone cutoff + 90m timer
  await page.click('button[data-sc-id="4"]');
  await page.locator('input[data-eq-idx="0"]').fill('4.5');
  await page.locator('input[data-eq-idx="0"]').dispatchEvent('input');
  await page.locator('#input-tone').fill('6400');
  await page.locator('#input-tone').dispatchEvent('input');
  await page.click('button[data-timer="90"]');
  await page.waitForTimeout(200);

  // 4. Verify live JSON preview matches updated state
  const jsonText = await page.locator('#json-preview').inputValue();
  const parsed = JSON.parse(jsonText);
  assert.equal(parsed.schema, 'soundcalm.preset.v1');
  assert.equal(parsed.soundscapeId, 4);
  assert.equal(parsed.soundscapeKey, 'fan_box_med');
  assert.equal(parsed.eqBandsDb[0], 4.5);
  assert.equal(parsed.toneCutoffHz, 6400);
  assert.equal(parsed.timerMinutes, 90);
  assert.equal(parsed.fadeoutMinutes, 15);

  // 5. Verify Export JSON download
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    page.click('#btn-export-json'),
  ]);
  assert.equal(download.suggestedFilename(), 'soundcalm_preset_fan_box_med.json');
  const dlPath = await download.path();
  assert.ok(dlPath, 'Downloaded JSON file path should exist');
  const dlObj = JSON.parse(fs.readFileSync(dlPath, 'utf8'));
  assert.equal(dlObj.soundscapeKey, 'fan_box_med');

  // 6. Desktop visual screenshot
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'studio-desktop.png'), fullPage: true });

  // 7. Verify Child Lock blocks soundscape changes
  await page.click('#hw-btn-lock');
  await page.click('button[data-sc-id="0"]');
  const lockedJson = JSON.parse(await page.locator('#json-preview').inputValue());
  assert.equal(lockedJson.childLock, true);
  assert.equal(lockedJson.soundscapeId, 4, 'Child lock must prevent soundscape switch');

  // 8. Mobile responsive check
  const mobilePage = await browser.newPage({ viewport: { width: 390, height: 844 } });
  mobilePage.on('pageerror', (err) => errors.push(`mobile pageerror: ${err.message}`));
  await mobilePage.goto(URL, { waitUntil: 'networkidle' });
  await mobilePage.click('#btn-play-toggle');
  await mobilePage.waitForTimeout(250);
  await mobilePage.screenshot({ path: path.join(SCREENSHOT_DIR, 'studio-mobile.png'), fullPage: true });

  assert.equal(errors.length, 0, `Unexpected browser errors: ${errors.join('; ')}`);
  console.log(JSON.stringify({
    ok: true,
    soundscapes_verified: scCount,
    exported_file: download.suggestedFilename(),
    screenshots: [
      path.join(SCREENSHOT_DIR, 'studio-desktop.png'),
      path.join(SCREENSHOT_DIR, 'studio-mobile.png'),
    ],
    console_errors: 0,
  }, null, 2));
} finally {
  await browser.close();
}
