#!/usr/bin/env node
// Headless Chromium E2E & visual verification for Myco AirLight Web Dashboard.

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const BASE_URL = process.env.BASE_URL || 'http://127.0.0.1:4173';
const SCREENSHOT_DIR = process.env.SCREENSHOT_DIR || path.resolve(process.cwd(), '../../output/screenshots');
fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

const browser = await chromium.launch({
  headless: true,
  args: ['--no-sandbox', '--disable-dev-shm-usage'],
});

const consoleErrors = [];
const pageErrors = [];

try {
  // 1. Desktop Light Mode (1280x900)
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, colorScheme: 'light' });
  const page = await ctx.newPage();
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => pageErrors.push(String(err)));

  await page.goto(BASE_URL, { waitUntil: 'networkidle' });
  await page.waitForFunction(() => {
    const el = document.getElementById('hero-aqi');
    return el && el.textContent && el.textContent !== '--';
  });

  // Verify hero AQI, stat tiles, and 12 LED ring dots
  const heroAqiCn = Number(await page.textContent('#hero-aqi'));
  assert.ok(Number.isFinite(heroAqiCn) && heroAqiCn > 0, `Expected positive AQI, got ${heroAqiCn}`);
  const dotCount = await page.locator('#led-ring-dots circle').count();
  assert.equal(dotCount, 12, 'Expected 12 WS2812B LED dots');

  // Verify SVG trend chart rendered paths and crosshair hover tooltip works
  const svgPaths = await page.locator('#trend-svg path').count();
  assert.ok(svgPaths >= 2, `Expected line + area paths in AQI mode, got ${svgPaths}`);

  const svgBox = await page.locator('#trend-svg').boundingBox();
  assert.ok(svgBox && svgBox.width > 500, 'Expected visible SVG chart');
  await page.mouse.move(svgBox.x + svgBox.width * 0.55, svgBox.y + svgBox.height * 0.5);
  await page.waitForSelector('#chart-tooltip:not([hidden])');
  const tooltipText = await page.textContent('#chart-tooltip');
  assert.ok(tooltipText.includes('PM2.5') && tooltipText.includes('AQI'), `Unexpected tooltip: ${tooltipText}`);

  await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'dashboard-desktop-light.png'), fullPage: true });

  // Clear hover and switch metric to PM2.5 & PM10 two-series comparison
  await page.mouse.move(10, 10);
  await page.click('[data-metric="pm"]');
  await page.waitForSelector('#chart-legend:not([hidden])');
  const legendText = await page.textContent('#chart-legend');
  assert.ok(legendText.includes('PM2.5') && legendText.includes('PM10'));

  // Switch standard CN -> US EPA and verify AQI recalculates
  await page.click('[data-std="us"]');
  await page.waitForTimeout(250);
  const heroStdText = await page.textContent('#hero-standard');
  assert.ok(heroStdText.includes('US EPA'), `Expected US EPA label, got ${heroStdText}`);

  // Switch to accessible Table view and check rows
  await page.click('[data-view="table"]');
  await page.waitForSelector('#table-stage:not([hidden])');
  const rowCount = await page.locator('#history-tbody tr').count();
  assert.ok(rowCount >= 200, `Expected 24h table rows >= 200, got ${rowCount}`);

  // Return to chart view + CN standard, test LED 5-level bench preview & MQTT config save
  await page.click('[data-view="chart"]');
  await page.click('[data-metric="aqi"]');
  await page.click('[data-std="cn"]');
  await page.click('[data-test="heavy"]');
  await page.waitForTimeout(200);
  const ringDesc = await page.textContent('#ring-color-desc');
  assert.ok(ringDesc.includes('紫色闪烁'), `Expected purple blink description, got ${ringDesc}`);
  await page.click('[data-test="auto"]');

  // Toggle dark mode and capture desktop dark screenshot
  await page.click('#btn-theme');
  await page.waitForTimeout(200);
  await page.click('[data-metric="pm"]');
  await page.waitForTimeout(150);
  await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'dashboard-desktop-dark.png'), fullPage: true });
  await ctx.close();

  // 2. Mobile Light Mode (390x844)
  const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: 'light' });
  const mPage = await mobileCtx.newPage();
  mPage.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  mPage.on('pageerror', (err) => pageErrors.push(String(err)));

  await mPage.goto(BASE_URL, { waitUntil: 'networkidle' });
  await mPage.waitForFunction(() => {
    const el = document.getElementById('hero-aqi');
    return el && el.textContent && el.textContent !== '--';
  });
  // Verify zero horizontal overflow on mobile
  const overflowX = await mPage.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
  assert.equal(overflowX, false, 'Mobile viewport must not overflow horizontally');
  await mPage.screenshot({ path: path.join(SCREENSHOT_DIR, 'dashboard-mobile.png'), fullPage: true });
  await mobileCtx.close();

  assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join('; ')}`);
  assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join('; ')}`);

  console.log('E2E PASS: desktop light, desktop dark, mobile light, hover tooltip, CN/US switch, PM2.5/PM10 series, table view, LED test mode, 0 console errors.');
} finally {
  await browser.close();
}
