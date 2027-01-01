import assert from 'node:assert/strict';
import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';

const require = createRequire(import.meta.url);
// Load preinstalled Playwright from sandbox dev-tools (or local node_modules)
const { chromium } = require(
  fs.existsSync('/opt/dev-tools/node_modules/playwright')
    ? '/opt/dev-tools/node_modules/playwright'
    : 'playwright',
);

const BASE_URL = process.env.POCKETBIT_URL || 'http://127.0.0.1:4173/';
const SCREENSHOT_DIR = process.env.POCKETBIT_SCREENSHOT_DIR || path.resolve(process.cwd(), 'screenshots');
fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

function crc32Ieee(buf) {
  let crc = 0xffffffff;
  for (let i = 0; i < buf.length; i++) {
    crc ^= buf[i];
    for (let b = 0; b < 8; b++) {
      crc = (crc >>> 1) ^ (0xedb88320 & -(crc & 1));
    }
  }
  return (~crc) >>> 0;
}

async function run() {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 860 },
    acceptDownloads: true,
  });
  const page = await context.newPage();

  const errors = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') errors.push(`console.error: ${msg.text()}`);
  });
  page.on('pageerror', (err) => errors.push(`pageerror: ${err.message}`));

  await page.goto(BASE_URL, { waitUntil: 'networkidle' });
  await page.waitForSelector('[data-testid="console-canvas"]');
  await page.waitForTimeout(300);

  // 1. Verify canvas renders non-blank pixels & animates on Starline Barrage
  const getCanvasHash = () =>
    page.evaluate(() => {
      const c = document.querySelector('[data-testid="console-canvas"]');
      const ctx = c.getContext('2d');
      const d = ctx.getImageData(0, 0, c.width, c.height).data;
      let sum = 0;
      for (let i = 0; i < d.length; i += 31) sum = (sum + d[i]) % 1000000007;
      return sum;
    });

  const h1 = await getCanvasHash();
  // Press on-screen D-Pad LEFT and A button to move & fire
  await page.locator('[data-testid="btn-LEFT"]').dispatchEvent('pointerdown');
  await page.locator('[data-testid="btn-A"]').dispatchEvent('pointerdown');
  await page.waitForTimeout(400);
  await page.locator('[data-testid="btn-LEFT"]').dispatchEvent('pointerup');
  await page.locator('[data-testid="btn-A"]').dispatchEvent('pointerup');
  const h2 = await getCanvasHash();
  assert.notEqual(h1, h2, 'Starline Barrage canvas must animate and respond to controls');

  // Capture Desktop Hero Screenshot (Starline Barrage + 1:1 Shell + Game Deck)
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'studio_desktop_games.png'), fullPage: false });

  // 2. Switch to Game 2: Crypt of 8-Bit and move hero
  await page.click('[data-testid="select-game-crypt"]');
  await page.waitForTimeout(250);
  const c1 = await getCanvasHash();
  await page.locator('[data-testid="btn-RIGHT"]').dispatchEvent('pointerdown');
  await page.waitForTimeout(250);
  await page.locator('[data-testid="btn-RIGHT"]').dispatchEvent('pointerup');
  const c2 = await getCanvasHash();
  assert.notEqual(c1, c2, 'Crypt of 8-Bit must respond to D-pad movement');

  // 3. Switch to Game 3: Neon Pulse rhythm game
  await page.click('[data-testid="select-game-neon"]');
  await page.waitForTimeout(350);
  const hudNeon = await page.textContent('[data-testid="hud-summary"]');
  assert.ok(hudNeon && hudNeon.includes('Combo'), `Expected Neon Pulse HUD, got: ${hudNeon}`);

  // 4. Open 8x8 Pixel Sprite & Cartridge Studio, paint pixels, export .pbcart and .ch8, and verify binary!
  await page.click('[data-testid="tab-studio"]');
  await page.waitForSelector('[data-testid="pixel-grid"]');
  const hexBefore = await page.textContent('[data-testid="sprite-hex"]');
  await page.click('[data-testid="px-0-0"]');
  await page.click('[data-testid="px-7-0"]');
  const hexAfter = await page.textContent('[data-testid="sprite-hex"]');
  assert.notEqual(hexBefore, hexAfter, 'Painting 8x8 pixels must update sprite bitmap');

  await page.fill('[data-testid="cart-title-input"]', 'E2E HERO');

  // Test .pbcart binary download & verify PBIT magic + IEEE CRC32!
  const [dlPbcart] = await Promise.all([
    page.waitForEvent('download'),
    page.click('[data-testid="btn-export-pbcart"]'),
  ]);
  const pbcartPath = await dlPbcart.path();
  const pbcartBuf = fs.readFileSync(pbcartPath);
  assert.equal(pbcartBuf.subarray(0, 4).toString('ascii'), 'PBIT', 'Exported .pbcart must start with PBIT magic');
  assert.equal(pbcartBuf[4], 1, 'Exported .pbcart format version must be 1');
  const storedCrc = pbcartBuf.readUInt32LE(pbcartBuf.length - 4);
  const calcCrc = crc32Ieee(pbcartBuf.subarray(0, pbcartBuf.length - 4));
  assert.equal(storedCrc, calcCrc, 'Exported .pbcart CRC32 must match');

  // Test standalone .ch8 ROM export
  const [dlCh8] = await Promise.all([
    page.waitForEvent('download'),
    page.click('[data-testid="btn-export-ch8"]'),
  ]);
  const ch8Buf = fs.readFileSync(await dlCh8.path());
  assert.equal(ch8Buf.length, 72, 'Standalone .ch8 sprite cartridge must be 72 bytes');

  // Boot the custom edited 8x8 sprite in the live CHIP-8 VM on the 1:1 console!
  await page.click('[data-testid="btn-run-custom-chip8"]');
  await page.waitForTimeout(350);
  const hudChip8 = await page.textContent('[data-testid="hud-summary"]');
  assert.ok(hudChip8 && hudChip8.includes('CHIP-8'), `Expected CHIP-8 VM running, got: ${hudChip8}`);

  // Capture Desktop Pixel Studio + Live CHIP-8 Console Screenshot
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'studio_desktop_pixel_editor.png'), fullPage: false });

  // 5. Inspect Hardware & VM tab
  await page.click('[data-testid="tab-hardware"]');
  await page.waitForSelector('[data-testid="hardware-inspector"]');

  // 6. Mobile viewport visual check
  await page.setViewportSize({ width: 412, height: 915 });
  await page.click('[data-testid="tab-games"]');
  await page.click('[data-testid="select-game-neon"]');
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'studio_mobile.png'), fullPage: false });

  await browser.close();
  assert.equal(errors.length, 0, `Uncaught browser errors:\n${errors.join('\n')}`);

  console.log(
    JSON.stringify(
      {
        status: 'PASS',
        console_errors: 0,
        verified_games: ['starline', 'crypt', 'neon', 'chip8'],
        pbcart_bytes: pbcartBuf.length,
        pbcart_crc32_hex: `0x${calcCrc.toString(16).padStart(8, '0').toUpperCase()}`,
        ch8_bytes: ch8Buf.length,
        screenshots: [
          'studio_desktop_games.png',
          'studio_desktop_pixel_editor.png',
          'studio_mobile.png',
        ],
      },
      null,
      2,
    ),
  );
}

run().catch((err) => {
  console.error('[E2E FAIL]', err);
  process.exit(1);
});
