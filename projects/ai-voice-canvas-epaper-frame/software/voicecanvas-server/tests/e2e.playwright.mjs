import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const BASE_URL = process.env.E2E_BASE_URL || 'http://127.0.0.1:8787';
const SHOT_DIR = process.env.E2E_SHOT_DIR || path.resolve(process.cwd(), 'screenshots');
fs.mkdirSync(SHOT_DIR, { recursive: true });

async function main() {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const errors = [];
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();

  page.on('console', (msg) => {
    if (msg.type() === 'error') errors.push(`console.error: ${msg.text()}`);
  });
  page.on('pageerror', (err) => {
    errors.push(`pageerror: ${err.message}`);
  });

  // 1. Load Studio & verify seeded Walnut Frame preview
  await page.goto(BASE_URL, { waitUntil: 'networkidle' });
  await page.waitForSelector('.walnut-frame img');
  const titleText = await page.textContent('h1');
  if (!titleText?.includes('VoiceCanvas Studio')) {
    throw new Error(`Unexpected H1: ${titleText}`);
  }

  // Generate a new botanical artwork via the composer
  await page.fill('#prompt-input', '幽谷竹林与朱砂果，木版画风格');
  await page.click('button:has-text("植物版画")');
  await page.click('button:has-text("Generate 6-Color Art")');
  await page.waitForSelector('.toast');
  await page.waitForTimeout(350);

  // Switch preview to Split Compare mode & capture Desktop Studio screenshot
  await page.click('button:has-text("Split Compare")');
  await page.waitForTimeout(200);
  await page.screenshot({ path: path.join(SHOT_DIR, 'web-studio-desktop.png'), fullPage: false });

  // Switch back to pure 6-Color E-Ink & test Re-Dither with Atkinson
  await page.click('button:has-text("6-Color E-Ink")');
  await page.selectOption('#dither-algo', 'atkinson');
  await page.click('button:has-text("Re-Dither Current Artwork")');
  await page.waitForTimeout(350);

  // 2. Gallery tab
  await page.click('button.nav-tab:has-text("Gallery")');
  await page.waitForSelector('.gallery-grid .art-card');
  const cardCount = await page.locator('.gallery-grid .art-card').count();
  if (cardCount < 4) throw new Error(`Expected >=4 artworks in gallery, got ${cardCount}`);
  await page.screenshot({ path: path.join(SHOT_DIR, 'web-gallery-desktop.png'), fullPage: false });

  // 3. Playlists tab — create a new playlist
  await page.click('button.nav-tab:has-text("Playlists")');
  await page.fill('#pl-name', 'Evening Ink Rotation');
  await page.fill('#pl-rot', '90');
  await page.click('button:has-text("Create Playlist")');
  await page.waitForSelector('.playlist-card:has-text("Evening Ink Rotation")');

  // 4. Devices tab — register a new ESP32-S3 frame & simulate wake poll
  await page.click('button.nav-tab:has-text("Frames")');
  await page.fill('#dev-name', 'Studio Wall Frame');
  await page.fill('#dev-loc', 'Workshop North Wall');
  await page.click('button:has-text("Register Frame")');
  await page.waitForSelector('.device-card:has-text("Studio Wall Frame")');
  await page.locator('.device-card:has-text("Studio Wall Frame") button:has-text("Simulate ESP32-S3 Wake Poll")').click();
  await page.waitForSelector('.device-card:has-text("88% (4065 mV)")');
  await page.screenshot({ path: path.join(SHOT_DIR, 'web-devices-desktop.png'), fullPage: false });

  // 5. Mobile viewport check (390x844)
  await page.setViewportSize({ width: 390, height: 844 });
  await page.click('button.nav-tab:has-text("Studio")');
  await page.waitForSelector('.walnut-frame img');
  await page.waitForTimeout(250);
  await page.screenshot({ path: path.join(SHOT_DIR, 'web-studio-mobile.png'), fullPage: false });

  await browser.close();

  if (errors.length > 0) {
    console.error('E2E console/page errors:', errors);
    process.exit(1);
  }
  console.log(`E2E PASSED: 0 console/page errors, ${cardCount} artworks verified, 4 screenshots saved to ${SHOT_DIR}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
