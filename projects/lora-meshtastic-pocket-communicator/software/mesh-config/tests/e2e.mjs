import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const BASE_URL = process.env.BASE_URL || 'http://127.0.0.1:4173';
const SHOT_DIR = process.env.SHOT_DIR || path.resolve(process.cwd(), '../../../output/screenshots');
fs.mkdirSync(SHOT_DIR, { recursive: true });

async function run() {
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
  const consoleErrors = [];
  const pageErrors = [];

  try {
    const context = await browser.newContext({ viewport: { width: 1366, height: 860 } });
    const page = await context.newPage();
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(String(err)));

    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    assert.match(await page.title(), /MeshDeck/);

    // 1. Virtual WebSerial connect + config update + crypto tamper verification
    await page.click('#btn-connect-virtual');
    await page.waitForSelector('#conn-pill.online');
    const fwText = await page.textContent('#fw-badge');
    assert.match(fwText || '', /meshdeck-1\.0\.0/);

    await page.fill('#cfg-callsign', 'RIDGE-07');
    await page.selectOption('#cfg-region', 'US915');
    await page.click('#btn-gen-psk');
    await page.click('#btn-save-config');
    await page.waitForFunction(() =>
      (document.getElementById('config-status')?.textContent || '').includes('已写入设备 NVS'),
    );

    await page.click('#btn-encrypt-frame');
    await page.waitForFunction(() =>
      (document.getElementById('lab-verify-out')?.textContent || '').includes('VERIFIED OK'),
    );
    await page.screenshot({ path: path.join(SHOT_DIR, 'mesh_config_webserial.png'), fullPage: true });

    await page.click('#btn-tamper-test');
    await page.waitForFunction(() =>
      (document.getElementById('lab-verify-out')?.textContent || '').includes('TAMPER BLOCKED'),
    );

    // 2. Offline Multi-Hop Map Simulator + SOS Broadcast
    await page.click('button.tab[data-tab="sim"]');
    await page.waitForSelector('#panel-sim.active');
    await page.click('#btn-run-flood');
    const delivery = await page.textContent('#sim-delivery');
    assert.match(delivery || '', /%/);
    const authReject = await page.textContent('#sim-auth-fails');
    assert.match(authReject || '', /Auth Reject: [1-9]/);
    await page.screenshot({ path: path.join(SHOT_DIR, 'mesh_config_topology.png'), fullPage: true });

    // Trigger SOS emergency broadcast
    await page.click('#btn-run-sos');
    const logRows = await page.locator('#sim-log-body tr').count();
    assert.ok(logRows >= 5, `Expected >=5 hop log rows, got ${logRows}`);

    // 3. Hardware E-Ink + 35-Key QWERTY Deck Interaction
    await page.click('button.tab[data-tab="deck"]');
    await page.waitForSelector('#panel-deck.active');
    await page.click('.kbd-key[data-key="H"]');
    await page.click('.kbd-key[data-key="I"]');
    await page.click('.kbd-key[data-key="SPACE"]');
    await page.click('.kbd-key[data-key="O"]');
    await page.click('.kbd-key[data-key="K"]');
    await page.click('.kbd-key[data-key="OK"]');
    const epdBadge = await page.textContent('#epd-refresh-badge');
    assert.match(epdBadge || '', /Partial: [1-9]/);
    await page.screenshot({ path: path.join(SHOT_DIR, 'mesh_config_hardware_deck.png'), fullPage: true });

    // 4. Mobile responsive check
    await page.setViewportSize({ width: 390, height: 844 });
    await page.click('button.tab[data-tab="sim"]');
    await page.screenshot({ path: path.join(SHOT_DIR, 'mesh_config_mobile.png'), fullPage: false });

    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join('; ')}`);
    console.log('Playwright E2E passed: 0 console errors, 0 page errors, 4 screenshots saved.');
  } finally {
    await browser.close();
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
