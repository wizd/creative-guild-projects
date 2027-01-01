#!/usr/bin/env node
/**
 * QuadMic USB — Playwright Headless Chromium E2E Verification Suite
 * Runs against the production build served on 127.0.0.1:4173.
 * Captures desktop (1440x900) and mobile (390x844) screenshots for visual QA.
 *
 * MIT License — Copyright (c) 2026 Creative Guild Contributors
 */

import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('/opt/dev-tools/node_modules/playwright');

const URL = process.env.QUADMIC_URL || 'http://127.0.0.1:4173/';
const SHOT_DIR = process.env.QUADMIC_SHOT_DIR || '/workspace/jobs/20261231-d228b37b/output/screenshots';
fs.mkdirSync(SHOT_DIR, { recursive: true });

function assert(cond, msg) {
  if (!cond) {
    throw new Error(`E2E ASSERTION FAILED: ${msg}`);
  }
  console.log(`  [PASS] ${msg}`);
}

async function run() {
  console.log(`=== QuadMic Mixer Playwright E2E (${URL}) ===`);
  const browser = await chromium.launch({
    headless: true,
    args: [
      '--no-sandbox',
      '--disable-dev-shm-usage',
      '--autoplay-policy=no-user-gesture-required',
    ],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(String(err)));

    await page.goto(URL, { waitUntil: 'networkidle' });
    const title = await page.title();
    assert(title.includes('QuadMic USB'), `Page loaded with title "${title}"`);

    // 1. Start built-in studio vocal simulator and verify live WebAudio telemetry moves
    await page.click('#btn-source-sim');
    await page.waitForTimeout(750);
    const liveTelem = await page.evaluate(() => window.__QUADMIC_DEBUG__.getTelemetry());
    assert(liveTelem.running === true, 'Built-in Studio Vocal Simulator is running');
    assert(liveTelem.inRmsDb > -55, `Live Input VU metering active (${liveTelem.inRmsDb.toFixed(1)} dBFS)`);
    assert(liveTelem.outPeakDb > -55 && liveTelem.clipped === false, `Broadcast Out active & zero clip (${liveTelem.outPeakDb.toFixed(1)} dBFS)`);

    // Capture Desktop Live state screenshot
    await page.screenshot({ path: path.join(SHOT_DIR, 'mixer_desktop_live.png'), fullPage: true });

    // 2. Test RGB Ring Color presets -> Warm White (#ffe4b5)
    await page.click('.swatch[data-rgb="#ffe4b5"]');
    await page.waitForTimeout(150);
    const ringColorWarm = await page.getAttribute('#tap-to-mute-crown', 'data-ring-color');
    const led0Fill = await page.getAttribute('circle[data-led-index="0"]', 'fill');
    assert(ringColorWarm === '#ffe4b5' && led0Fill === '#ffe4b5', '12-LED RGB Ring updated to Warm White (#ffe4b5)');

    // 3. Test DSP toggles & Polar Pattern & Gain sync
    await page.click('#btn-polar-omni');
    await page.click('.hpf-hz-btn[data-hz="120"]');
    await page.fill('#slider-gain', '12');
    await page.dispatchEvent('#slider-gain', 'input');
    await page.waitForTimeout(150);
    const stAfterDsp = await page.evaluate(() => window.__QUADMIC_DEBUG__.getState());
    assert(stAfterDsp.polar === 'omni' && stAfterDsp.hpfHz === 120 && stAfterDsp.gainDb === 12, 'Polar=Omni, HPF=120Hz, Gain=+12dB synced');
    const protoText = await page.textContent('#protocol-log');
    assert(protoText.includes('"polar":"omni"') && protoText.includes('"gain_db":12'), 'USB CDC protocol log emitted synced JSON frame');

    // 4. Test Tap-to-Mute Crown -> verify clickless mute & red mute LED & silenced output
    await page.click('#tap-to-mute-crown');
    await page.waitForTimeout(250);
    const muteStateAttr = await page.getAttribute('#tap-to-mute-crown', 'data-mute-state');
    const muteRingColor = await page.getAttribute('#tap-to-mute-crown', 'data-ring-color');
    const mutedTelem = await page.evaluate(() => window.__QUADMIC_DEBUG__.getTelemetry());
    const outKpiMuted = await page.textContent('#kpi-out-peak');
    assert(muteStateAttr === 'muted' && muteRingColor === '#e11d48', 'Tap-to-Mute activated muted state & Red LED ring');
    assert(mutedTelem.outPeakDb <= -80 && outKpiMuted === 'MUTED', 'Broadcast output silenced during mute');

    // Capture Desktop Muted screenshot
    await page.screenshot({ path: path.join(SHOT_DIR, 'mixer_desktop_muted.png'), fullPage: true });

    // Unmute & restore Mint Cyan for mobile viewport capture
    await page.click('#tap-to-mute-crown');
    await page.click('.swatch[data-rgb="#5ef2c8"]');
    await page.click('.hpf-hz-btn[data-hz="80"]');
    await page.click('#btn-polar-cardioid');
    await page.waitForTimeout(300);

    // 5. Mobile responsive layout check (390x844)
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(300);
    const overflowX = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    assert(overflowX <= 2, `Mobile 390px viewport has zero horizontal overflow (delta=${overflowX}px)`);
    await page.screenshot({ path: path.join(SHOT_DIR, 'mixer_mobile_live.png'), fullPage: true });

    assert(consoleErrors.length === 0, `Zero console errors (got ${consoleErrors.length})`);
    assert(pageErrors.length === 0, `Zero uncaught page errors (got ${pageErrors.length})`);

    console.log('\n=== Playwright E2E: ALL CHECKS PASSED ===');
  } finally {
    await browser.close();
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
