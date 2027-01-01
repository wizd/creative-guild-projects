import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
// Resolve Playwright from workspace or preinstalled /opt/dev-tools
const playwright = (() => {
  try {
    return require('playwright');
  } catch {
    return require('/opt/dev-tools/node_modules/playwright');
  }
})();

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const APP_URL = process.env.APP_URL || 'http://127.0.0.1:4173';
const SCREENSHOT_DIR =
  process.env.SCREENSHOT_DIR ||
  path.resolve(__dirname, '..', '..', '..', '..', '..', 'output', 'screenshots');

fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

const browser = await playwright.chromium.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-dev-shm-usage'],
});

try {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 960 },
    acceptDownloads: true,
  });
  const page = await context.newPage();

  const consoleErrors = [];
  const pageErrors = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => pageErrors.push(String(err)));

  await page.goto(APP_URL, { waitUntil: 'networkidle' });

  // 1. Default L-Shaped Living Room demo should render immediately
  const wallsText = await page.locator('#kpi-walls').textContent();
  const areaText = await page.locator('#kpi-area').textContent();
  assert.equal(wallsText?.trim(), '6', 'Initial demo room should have 6 walls');
  assert.equal(areaText?.trim(), '22.16 m²', 'L-shaped room area should be 22.16 m²');

  // Verify mm dimension annotations exist inside interactive SVG
  const svgHtml = await page.locator('#canvas-host').innerHTML();
  assert.ok(svgHtml.includes('5200 mm'), 'SVG canvas should annotate 5200 mm wall');
  assert.ok(svgHtml.includes('4800 mm'), 'SVG canvas should annotate 4800 mm wall');

  // Capture Desktop screenshot of default L-shaped room sketch
  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, 'lasertape-sketch-desktop.png'),
    fullPage: true,
  });

  // 2. Test clearing, manual datum switch, tilt bubble, and manual capture + auto-close
  await page.click('#btn-clear');
  assert.equal((await page.locator('#kpi-walls').textContent())?.trim(), '0');

  await page.selectOption('#datum-select', 'front');
  await page.locator('#sim-distance').fill('3500');
  await page.locator('#sim-distance').dispatchEvent('input');
  assert.equal((await page.locator('#screen-dist').textContent())?.trim(), '3500 mm');

  await page.selectOption('#datum-select', 'rear');
  assert.equal((await page.locator('#screen-dist').textContent())?.trim(), '3588 mm');

  // Tilt Pitch to 4.5 deg -> bubble badge should switch to TILTED
  await page.locator('#sim-pitch').fill('4.5');
  await page.locator('#sim-pitch').dispatchEvent('input');
  assert.equal((await page.locator('#bubble-lock').textContent())?.trim(), 'TILTED');

  // Return to level -> LEVEL LOCKED
  await page.locator('#sim-pitch').fill('0.1');
  await page.locator('#sim-pitch').dispatchEvent('input');
  assert.ok((await page.locator('#bubble-lock').textContent())?.includes('LEVEL LOCKED'));

  // Capture 3 orthogonal walls and Auto-Close into a 4-wall rectangle
  await page.click('#btn-capture'); // East 3588mm
  await page.locator('#sim-distance').fill('2500');
  await page.locator('#sim-distance').dispatchEvent('input');
  await page.click('#btn-capture'); // South 2588mm
  await page.locator('#sim-distance').fill('3500');
  await page.locator('#sim-distance').dispatchEvent('input');
  await page.click('#btn-capture'); // West 3588mm
  await page.click('#btn-autoclose'); // North 2588mm auto-closed

  assert.equal((await page.locator('#kpi-walls').textContent())?.trim(), '4');
  assert.ok((await page.locator('#kpi-gap').textContent())?.includes('CLOSED'));

  // 3. Reload Master Bedroom preset & verify SVG & CSV exports
  await page.selectOption('#preset-select', 'master-bedroom');
  await page.click('#btn-run-demo');
  assert.equal((await page.locator('#kpi-area').textContent())?.trim(), '15.12 m²');

  await page.click('#btn-export-svg');
  const exportedSvg = await page.locator('#export-preview').inputValue();
  assert.ok(exportedSvg.includes('<svg') && exportedSvg.includes('4200 mm') && exportedSvg.includes('15.12 m²'));

  await page.click('#btn-export-csv');
  const exportedCsv = await page.locator('#export-preview').inputValue();
  assert.ok(exportedCsv.includes('Headboard Wall') && exportedCsv.includes('4200.0'));

  // 4. Mobile responsive viewport screenshot (L-shaped room)
  await page.selectOption('#preset-select', 'l-living-room');
  await page.click('#btn-run-demo');
  await page.setViewportSize({ width: 412, height: 915 });
  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, 'lasertape-sketch-mobile.png'),
    fullPage: true,
  });

  assert.equal(consoleErrors.length, 0, `Console errors detected: ${consoleErrors.join('; ')}`);
  assert.equal(pageErrors.length, 0, `Page errors detected: ${pageErrors.join('; ')}`);
  console.log('Playwright E2E passed: 0 console/page errors, desktop + mobile screenshots saved.');
} finally {
  await browser.close();
}
