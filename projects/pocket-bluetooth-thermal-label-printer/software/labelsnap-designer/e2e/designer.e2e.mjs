import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const BASE_URL = process.env.E2E_BASE_URL || 'http://127.0.0.1:4173';
const SCREENSHOT_DIR = process.env.E2E_SCREENSHOT_DIR || path.resolve('../../../../output/screenshots');
const PCB_SVG_PATH = process.env.PCB_SVG_PATH || path.resolve('../../hardware/manufacturing/pcb_layout_preview.svg');

fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

async function main() {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    const context = await browser.newContext({
      viewport: { width: 1440, height: 900 },
      acceptDownloads: true,
    });
    const page = await context.newPage();
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(String(err)));

    // 1. Load Studio (Default Studio Kit LS-086 Hero Preset)
    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForSelector('[data-testid="wysiwyg-canvas"]');
    await page.waitForSelector('[data-testid="thermal-preview-canvas"]');

    const initialFill = await page.textContent('[data-testid="metric-fill"]');
    assert.ok(initialFill && initialFill.includes('%'), `Expected fill metric, got: ${initialFill}`);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'studio_desktop_hero_ls086.png'), fullPage: true });
    console.log('[E2E] 1. Loaded Studio Kit LS-086 preset:', initialFill);

    // 2. Test Drag-and-Drop movement on WYSIWYG canvas
    const targetEl = page.locator('[data-testid="canvas-el-el-main"]');
    const beforeBox = await targetEl.boundingBox();
    assert.ok(beforeBox, 'Expected el-main bounding box');
    await page.mouse.move(beforeBox.x + beforeBox.width / 2, beforeBox.y + beforeBox.height / 2);
    await page.mouse.down();
    await page.mouse.move(beforeBox.x + beforeBox.width / 2 + 20, beforeBox.y + beforeBox.height / 2 + 12, { steps: 5 });
    await page.mouse.up();
    const afterBox = await targetEl.boundingBox();
    assert.ok(afterBox && (Math.abs(afterBox.x - beforeBox.x) > 5 || Math.abs(afterBox.y - beforeBox.y) > 3),
      'Drag-and-drop did not move element on canvas');
    console.log('[E2E] 2. Drag-and-drop verified:', { dx: Math.round(afterBox.x - beforeBox.x), dy: Math.round(afterBox.y - beforeBox.y) });

    // 3. Switch to SMD 0603 Bin preset, verify clean render, then add dithered image + all element types
    await page.selectOption('[data-testid="preset-select"]', 'smd-bin-0603');
    await page.waitForTimeout(150);
    await page.click('[data-testid="add-sample-img-btn"]');
    await page.waitForTimeout(250);
    // Move the dithered emblem neatly to top-right inside the label for clean inspection
    await page.fill('input[type="number"] >> nth=1', '264');
    await page.fill('input[type="number"] >> nth=2', '12');
    await page.fill('input[type="number"] >> nth=3', '104');
    await page.fill('input[type="number"] >> nth=4', '92');
    await page.selectOption('[data-testid="inspector-dither-select"]', 'atkinson');
    await page.waitForTimeout(150);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'studio_smd_and_dither.png'), fullPage: true });

    // Stress-test adding remaining element types
    await page.click('[data-testid="add-text-btn"]');
    await page.fill('[data-testid="inspector-text-input"]', '贴片阻容 0603 · LabelSnap');
    await page.click('[data-testid="add-barcode-btn"]');
    await page.click('[data-testid="add-qr-btn"]');
    await page.click('[data-testid="add-smd-btn"]');
    await page.waitForTimeout(150);

    const layerItems = await page.locator('[data-testid="layer-list"] .layer-item').count();
    assert.ok(layerItems >= 8, `Expected >= 8 layers after adding all element types, got ${layerItems}`);
    console.log('[E2E] 3. Added Text, Code128, QR, SMD, and Dithered Image; total layers:', layerItems);

    // 4. Test Media Width switching (15mm -> 58mm -> 50mm)
    await page.click('[data-testid="width-btn-15"]');
    await page.waitForTimeout(100);
    await page.click('[data-testid="width-btn-58"]');
    await page.waitForTimeout(100);
    await page.selectOption('[data-testid="preset-select"]', 'inventory-58mm');
    await page.waitForTimeout(200);

    // 5. Open ESC/POS Export Modal, verify RLE vs GS v 0 hex stream, and download .escpos & .png
    await page.click('[data-testid="open-export-btn"]');
    await page.waitForSelector('[data-testid="export-modal"]');
    const hexRle = await page.textContent('[data-testid="hex-preview"]');
    assert.ok(hexRle && hexRle.includes('1B 40 1B 37') && hexRle.includes('1F 11'),
      `Expected RLE header 1F 11 in hex preview, got: ${hexRle?.slice(0, 80)}`);

    const [escposDownload] = await Promise.all([
      page.waitForEvent('download'),
      page.click('[data-testid="download-escpos-btn"]'),
    ]);
    assert.ok(escposDownload.suggestedFilename().endsWith('.escpos'), 'Expected .escpos download');

    // Switch to standard GS v 0 and verify header
    await page.click('[data-testid="enc-mode-gsv0"]');
    await page.waitForTimeout(100);
    const hexGsv0 = await page.textContent('[data-testid="hex-preview"]');
    assert.ok(hexGsv0 && hexGsv0.includes('1D 76 30 00'),
      `Expected GS v 0 header 1D 76 30 00, got: ${hexGsv0?.slice(0, 80)}`);

    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'studio_export_modal.png'), fullPage: false });
    console.log('[E2E] 4. Verified RLE (0x1F 0x11) & GS v 0 (1D 76 30) streams + offline .escpos download');

    // 6. Mobile responsive layout check (390x844)
    const mobilePage = await browser.newPage({ viewport: { width: 390, height: 844 } });
    mobilePage.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(`[mobile] ${msg.text()}`);
    });
    mobilePage.on('pageerror', (err) => pageErrors.push(`[mobile] ${String(err)}`));
    await mobilePage.goto(BASE_URL, { waitUntil: 'networkidle' });
    await mobilePage.waitForSelector('[data-testid="thermal-preview-canvas"]');
    await mobilePage.screenshot({ path: path.join(SCREENSHOT_DIR, 'studio_mobile_390.png'), fullPage: true });
    await mobilePage.close();
    console.log('[E2E] 5. Mobile 390x844 responsive check passed');

    // 7. Render KiCad PCB layout SVG preview to high-res PNG for visual inspection
    if (fs.existsSync(PCB_SVG_PATH)) {
      const svgContent = fs.readFileSync(PCB_SVG_PATH, 'utf-8');
      const pcbPage = await browser.newPage({ viewport: { width: 1080, height: 520 } });
      await pcbPage.setContent(`<!doctype html><html><body style="margin:0;background:#F6F4EF">${svgContent}</body></html>`);
      await pcbPage.screenshot({ path: path.join(SCREENSHOT_DIR, 'pcb_layout_preview.png'), fullPage: true });
      await pcbPage.close();
      console.log('[E2E] 6. Rendered PCB layout preview PNG');
    }

    assert.equal(consoleErrors.length, 0, `Uncaught console errors: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Uncaught page errors: ${pageErrors.join('; ')}`);
    console.log('ALL PLAYWRIGHT E2E ASSERTIONS PASSED (0 console errors, 0 page errors).');
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error('E2E FAILED:', err);
  process.exit(1);
});
