#!/usr/bin/env node
import { createRequire } from 'node:module';
import { mkdirSync, readFileSync } from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const BASE_URL = process.env.AQUA_URL || 'http://127.0.0.1:8088';
const OUT_DIR = process.env.SHOTS_DIR || '/workspace/jobs/20261231-f84eee79/output/screenshots';
const REPO_DIR = '/workspace/jobs/20261231-f84eee79/work/repo';

mkdirSync(OUT_DIR, { recursive: true });

async function jsonReq(url, opts = {}) {
  const res = await fetch(`${BASE_URL}${url}`, opts);
  assert.equal(res.status, 200, `Expected HTTP 200 for ${url}, got ${res.status}`);
  return res.json();
}

async function main() {
  // 1. REST API smoke & contract checks
  const health = await jsonReq('/health');
  assert.equal(health.ok, true);

  const st0 = await jsonReq('/api/status');
  assert.equal(st0.sensors.temp_valid, true);
  assert.equal(st0.sensors.ph_valid, true);
  assert.equal(st0.actuators.pump_fault, 'ok');

  const hist = await jsonReq('/api/history');
  assert.ok(hist.count >= 50, `Expected seeded history points, got ${hist.count}`);

  // 2. Launch headless Chromium with Firecracker-safe flags
  const browser = await chromium.launch({
    headless: true,
    executablePath: '/usr/bin/chromium',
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
    page.on('pageerror', (err) => pageErrors.push(String(err)));

    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForSelector('#svg-temp path');
    await page.waitForSelector('#svg-ph path');

    // Verify hover crosshair tooltip works on temperature chart
    const hitBox = await page.locator('#svg-temp-hit').boundingBox();
    assert.ok(hitBox && hitBox.width > 200, 'Temperature chart hit area too small');
    await page.mouse.move(hitBox.x + hitBox.width * 0.65, hitBox.y + hitBox.height * 0.5);
    await page.waitForTimeout(120);
    const tipVisible = await page.locator('#tip-temp').isVisible();
    assert.equal(tipVisible, true, 'Temperature hover tooltip should appear on crosshair hover');
    await page.mouse.move(5, 5);
    await page.waitForTimeout(80);

    // Screenshot 1: Desktop Light Mode
    await page.screenshot({ path: path.join(OUT_DIR, 'dashboard_desktop.png'), fullPage: true });

    // Test Interactive Controls: Manual Feed
    await page.click('#btn-feed-now');
    await page.waitForTimeout(250);
    const feedText = await page.locator('#val-feed').textContent();
    assert.ok(feedText.includes('1'), `Expected feeds_today=1, got "${feedText}"`);

    // Test Interactive Controls: Save Thermal Config
    await page.fill('#in-temp-target', '26.0');
    await page.click('#btn-save-thermal');
    await page.waitForTimeout(250);
    const cfgAfter = await jsonReq('/api/config');
    assert.equal(cfgAfter.temp_target_c, 26.0);

    // Test Table View Toggle
    await page.click('[data-view="table"]');
    await page.waitForTimeout(150);
    assert.equal(await page.locator('#tbl-temp').isVisible(), true);
    await page.click('[data-view="chart"]');
    await page.waitForTimeout(150);

    // Inject Live TEMP_HIGH Anomaly & Switch to Dark Mode
    await jsonReq('/api/sim/fault', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ fault: 'temp_high' }),
    });
    await page.click('#btn-theme');
    await page.waitForTimeout(3300); // wait for next live poll tick
    assert.equal(await page.locator('#alarm-bar').isVisible(), true, 'Alarm banner must be visible on TEMP_HIGH');
    const codes = await page.locator('#alarm-codes').textContent();
    assert.ok(codes.includes('TEMP_HIGH'), `Expected TEMP_HIGH in alarm banner, got "${codes}"`);

    // Screenshot 2: Dark Mode + Live Anomaly Alarm Banner
    await page.screenshot({ path: path.join(OUT_DIR, 'dashboard_alarm_dark.png'), fullPage: true });

    // Acknowledge alarm & restore healthy sensors
    await page.click('#btn-ack-alarm');
    await page.waitForTimeout(250);
    const stAck = await jsonReq('/api/status');
    assert.equal(stAck.alarms.unacked, false, 'Alarm should be acknowledged');

    await jsonReq('/api/sim/fault', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ fault: 'clear' }),
    });
    await page.click('#btn-theme'); // back to light mode
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(3300);

    // Check zero horizontal overflow on mobile
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2);
    assert.equal(overflow, false, 'Mobile viewport has horizontal overflow');

    // Screenshot 3: Mobile Responsive Light Mode
    await page.screenshot({ path: path.join(OUT_DIR, 'dashboard_mobile.png'), fullPage: true });

    // Render Hardware Engineering SVGs -> PNGs for visual inspection
    const svgs = [
      ['hardware/docs/pcb_top_bottom.svg', 'pcb_layout.png'],
      ['hardware/docs/enclosure_fit.svg', 'enclosure_fit.png'],
      ['hardware/docs/schematic_block.svg', 'schematic_block.png'],
    ];
    const svgPage = await browser.newPage({ viewport: { width: 1200, height: 900 } });
    for (const [relSvg, outPng] of svgs) {
      const svgContent = readFileSync(path.join(REPO_DIR, relSvg), 'utf-8');
      await svgPage.setContent(`<!doctype html><html><body style="margin:0;background:#101418;display:inline-block">${svgContent}</body></html>`);
      const el = svgPage.locator('svg').first();
      await el.screenshot({ path: path.join(OUT_DIR, outPng) });
    }

    assert.equal(consoleErrors.length, 0, `Console errors found: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Uncaught page errors found: ${pageErrors.join('; ')}`);

    console.log(JSON.stringify({
      ok: true,
      api_checks: 'PASS',
      ui_flows: ['hover_crosshair', 'manual_feed', 'thermal_config_save', 'table_toggle', 'alarm_inject_and_ack', 'dark_mode', 'mobile_no_overflow'],
      console_errors: 0,
      page_errors: 0,
      screenshots: [
        'dashboard_desktop.png',
        'dashboard_alarm_dark.png',
        'dashboard_mobile.png',
        'pcb_layout.png',
        'enclosure_fit.png',
        'schematic_block.png',
      ],
    }, null, 2));
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
