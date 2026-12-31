#!/usr/bin/env node
/**
 * Playwright headless Chromium E2E test & visual screenshot capture for ZenSand Mini WebUI.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const BASE_URL = process.env.E2E_URL || 'http://127.0.0.1:8787';
const SCREENSHOT_DIR = process.env.SCREENSHOT_DIR || path.resolve(process.cwd(), 'screenshots');
fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

async function run() {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    const context = await browser.newContext({ viewport: { width: 1400, height: 920 } });
    const page = await context.newPage();

    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(String(err)));

    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForSelector('[data-testid="sand-canvas"]');

    // 1. Verify API connected badge & 12 pattern cards rendered
    const badgeText = await page.textContent('[data-testid="device-badge"]');
    assert.ok(badgeText && badgeText.includes('ESP32-C3 API Connected'), `Unexpected badge: ${badgeText}`);

    const cardCount = await page.locator('.pattern-card').count();
    assert.equal(cardCount, 12, 'Expected 12 built-in pattern cards');

    // Render full pattern instantaneously and capture Desktop Hero screenshot
    await page.click('[data-testid="btn-instant"]');
    await page.waitForTimeout(150);
    const canvasDataBefore = await page.evaluate(() => {
      const c = document.getElementById('sand-canvas');
      return c.toDataURL('image/png');
    });
    assert.ok(canvasDataBefore.length > 5000, 'Canvas image unexpectedly empty');
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'webui_desktop_library.png'), fullPage: true });

    // 2. Switch to Golden-Angle Mandala + toggle polar arm overlay & verify Canvas updates
    await page.click('[data-testid="pattern-card-golden_mandala"]');
    await page.click('[data-testid="btn-instant"]');
    await page.check('[data-testid="toggle-arm"]');
    await page.check('[data-testid="toggle-path"]');
    await page.waitForTimeout(150);
    const canvasDataAfter = await page.evaluate(() => document.getElementById('sand-canvas').toDataURL('image/png'));
    assert.notEqual(canvasDataBefore, canvasDataAfter, 'Canvas should visually change when switching pattern');

    // 3. Test custom .thr paste & parse
    await page.fill('[data-testid="thr-paste"]', '# Custom E2E Spiral\n0.0 0.1\n3.14159 0.45\n6.28318 0.85\n9.42477 0.25\n');
    await page.click('[data-testid="btn-parse-thr"]');
    const importMsg = await page.textContent('[data-testid="thr-import-msg"]');
    assert.ok(importMsg && importMsg.includes('4 pts'), `Unexpected import msg: ${importMsg}`);

    // 4. Parametric Creator tab: tweak parameters, export .thr, verify standard .thr output & enqueue
    await page.uncheck('[data-testid="toggle-arm"]');
    await page.uncheck('[data-testid="toggle-path"]');
    await page.click('[data-testid="tab-creator"]');
    await page.fill('[data-testid="creator-name"]', 'Guild Star Bloom');
    await page.selectOption('[data-testid="creator-family"]', 'rose_rhodonea');
    await page.locator('[data-testid="param-turns"]').fill('14');
    await page.locator('[data-testid="param-turns"]').dispatchEvent('input');
    await page.locator('[data-testid="param-lobes"]').fill('9');
    await page.locator('[data-testid="param-lobes"]').dispatchEvent('input');
    await page.waitForTimeout(150);

    await page.click('[data-testid="btn-export-thr"]');
    const exportedThr = await page.evaluate(() => window.__lastExportedThr || '');
    assert.ok(exportedThr.includes('# Title: Guild Star Bloom'), 'Exported .thr missing title header');
    assert.ok(exportedThr.split('\n').length > 1000, 'Exported .thr has too few lines');

    await page.click('[data-testid="btn-save-queue"]');
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'webui_desktop_creator.png'), fullPage: true });

    // 5. Light & Playlist tab: verify queue grew, adjust LED brightness, test Home & API persistence
    await page.click('[data-testid="tab-device"]');
    const queueCount = await page.locator('.playlist-item').count();
    assert.equal(queueCount, 4, 'Playlist should now have 4 items after enqueueing custom pattern');

    await page.locator('[data-testid="led-brightness"]').fill('65');
    await page.locator('[data-testid="led-brightness"]').dispatchEvent('input');
    assert.equal(await page.textContent('[data-testid="led-pct"]'), '65%');

    await page.click('[data-testid="btn-home"]');
    await page.waitForTimeout(600);
    const motionStatus = await page.textContent('[data-testid="motion-status"]');
    assert.ok(motionStatus && (motionStatus.includes('完成') || motionStatus.includes('complete')), `Unexpected homing status: ${motionStatus}`);

    // Verify backend simulator state persisted light change
    const statusRes = await page.evaluate(async () => (await fetch('/api/status')).json());
    assert.equal(statusRes.ledBrightness, 65, 'Mock device server should persist LED brightness=65');

    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'webui_desktop_device.png'), fullPage: true });

    // 6. Test EN language switch & Mobile viewport responsiveness (no horizontal overflow)
    await page.click('[data-testid="lang-toggle"]');
    const tab1Text = await page.textContent('[data-testid="tab-library"]');
    assert.equal(tab1Text, '12 Patterns', 'Language toggle to EN failed');

    await page.setViewportSize({ width: 390, height: 844 });
    await page.click('[data-testid="tab-library"]');
    await page.waitForTimeout(150);
    const overflowPx = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    assert.ok(overflowPx <= 2, `Mobile horizontal overflow detected: ${overflowPx}px`);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'webui_mobile.png'), fullPage: true });

    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Uncaught page errors: ${pageErrors.join('; ')}`);

    console.log('ALL PLAYWRIGHT E2E CHECKS PASSED (0 console errors, 0 page errors, 4 screenshots saved).');
  } finally {
    await browser.close();
  }
}

run().catch((err) => {
  console.error('E2E FAILED:', err);
  process.exit(1);
});
