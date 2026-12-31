import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const BASE_URL = process.env.MAILGUARD_BASE_URL || 'http://127.0.0.1:8787';
const SCREENSHOT_DIR = process.env.MAILGUARD_SCREENSHOT_DIR || path.resolve(process.cwd(), 'screenshots');
fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

const consoleErrors = [];
const pageErrors = [];

const browser = await chromium.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-dev-shm-usage'],
});

try {
  // 1. Desktop E2E flow (1440x900)
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => pageErrors.push(err.message));

  await page.goto(BASE_URL, { waitUntil: 'networkidle' });
  await page.waitForSelector('.mb-card');

  // Verify initial seeded mailboxes & low-battery banner visible
  const initialCards = await page.locator('.mb-card').count();
  assert.equal(initialCards, 3, 'Expected 3 seeded mailbox cards');
  await page.waitForSelector('#lowBatBanner:not(.hidden)');

  // Verify desktop screenshot before interactions (seeded realistic state)
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'hub-desktop-initial.png'), fullPage: true });

  // Test One-Click Simulate Delivery button
  const beforeParcels = await page.locator('#kpiParcelsSub').textContent();
  await page.click('#quickSimBtn');
  await page.waitForTimeout(450);
  const afterParcels = await page.locator('#kpiParcelsSub').textContent();
  assert.notEqual(beforeParcels, afterParcels, 'Quick simulate delivery should increment pending parcels');

  // Verify indoor dock digital twin shows FLAG RAISED & 0 deg
  const dockBadge = await page.locator('#dockFlagBadge').textContent();
  assert.equal(dockBadge?.trim(), 'FLAG RAISED');

  // Add a 4th mailbox via modal
  await page.click('#addMailboxOpenBtn');
  await page.fill('#mbName', '庭院侧门包裹箱 / Side Yard Box');
  await page.fill('#mbDeviceId', 'mg-sideyard-04');
  await page.fill('#mbLoc', '西侧围墙 / West Fence');
  await page.click('#submitMailboxBtn');
  await page.waitForTimeout(400);
  assert.equal(await page.locator('.mb-card').count(), 4, 'Expected 4 mailbox cards after creation');

  // Test Multi-Channel Push Tester: switch to Feishu, preview JSON, then send live test to local sink!
  await page.click('.tab-btn[data-provider="feishu"]');
  await page.fill('#chanUrl', `${BASE_URL}/api/v1/test-sink`);
  await page.click('#sendTestPushBtn');
  await page.waitForSelector('#pushResultBox:not(.hidden)');
  const pushText = await page.locator('#pushResultBox').textContent();
  assert.ok(pushText?.includes('"status": "SENT"'), `Expected SENT status in push result, got: ${pushText}`);
  assert.ok(pushText?.includes('"msg_type": "interactive"'), 'Expected Feishu interactive card payload');

  // Test Telegram & Discord preview tabs
  await page.click('.tab-btn[data-provider="telegram"]');
  await page.fill('#chanChatId', '-100888777');
  await page.click('#previewPushBtn');
  await page.waitForTimeout(250);
  assert.ok((await page.locator('#pushResultBox').textContent())?.includes('"chat_id": "-100888777"'));

  await page.click('.tab-btn[data-provider="discord"]');
  await page.click('#previewPushBtn');
  await page.waitForTimeout(250);
  assert.ok((await page.locator('#pushResultBox').textContent())?.includes('"embeds"'));

  // Test Chart <-> Accessible Table toggle
  await page.click('#toggleChartTableBtn');
  await page.waitForSelector('#batteryTableWrap:not(.hidden)');
  await page.click('#toggleChartTableBtn');
  await page.waitForSelector('#batteryChartWrap:not(.hidden)');

  // Capture desktop post-interaction screenshot cleanly from top without floating toast overlap
  await page.evaluate(() => {
    window.scrollTo(0, 0);
    document.getElementById('toast')?.classList.add('hidden');
  });
  await page.waitForTimeout(150);
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'hub-desktop-active.png'), fullPage: true });

  // Test Dock Top Reset button clears all raised flags
  await page.click('#dockResetAllBtn');
  await page.waitForTimeout(450);
  assert.equal((await page.locator('#dockFlagBadge').textContent())?.trim(), 'LOWERED');

  // Test Language toggle ZH -> EN
  await page.click('#langToggleBtn');
  await page.waitForTimeout(200);
  assert.ok((await page.locator('#quickSimBtn').textContent())?.includes('Simulate Delivery'));
  await page.click('#langToggleBtn');

  await context.close();

  // 2. Mobile responsive verification (390x844)
  const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  const mPage = await mobileCtx.newPage();
  mPage.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  mPage.on('pageerror', (err) => pageErrors.push(err.message));

  await mPage.goto(BASE_URL, { waitUntil: 'networkidle' });
  await mPage.waitForSelector('.mb-card');
  // Re-trigger one delivery so mobile screenshot displays the raised flag cleanly
  await mPage.click('#quickSimBtn');
  await mPage.waitForTimeout(400);

  const overflow = await mPage.evaluate(() => {
    window.scrollTo(0, 0);
    document.getElementById('toast')?.classList.add('hidden');
    return document.documentElement.scrollWidth > window.innerWidth + 2;
  });
  assert.equal(overflow, false, 'Mobile layout must have zero horizontal overflow');
  await mPage.screenshot({ path: path.join(SCREENSHOT_DIR, 'hub-mobile.png'), fullPage: true });
  await mobileCtx.close();

  assert.equal(consoleErrors.length, 0, `Unexpected console errors: ${consoleErrors.join('; ')}`);
  assert.equal(pageErrors.length, 0, `Unexpected page errors: ${pageErrors.join('; ')}`);

  console.log('[PASS] Playwright E2E verified (desktop 1440x900 + mobile 390x844, 0 console/page errors)');
} finally {
  await browser.close();
}
