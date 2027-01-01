import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright-core';

const BASE_URL = process.env.E2E_BASE_URL || 'http://127.0.0.1:4173';
const OUT_DIR = process.env.E2E_OUT_DIR || path.resolve(process.cwd(), '../../../../output');
const SHOT_DIR = path.join(OUT_DIR, 'screenshots');

fs.mkdirSync(SHOT_DIR, { recursive: true });

function findChromiumExecutable() {
  const candidates = [
    process.env.CHROMIUM_PATH,
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
  ].filter(Boolean);
  for (const c of candidates) {
    if (fs.existsSync(c)) return c;
  }
  return undefined;
}

async function main() {
  const executablePath = findChromiumExecutable();
  const browser = await chromium.launch({
    headless: true,
    executablePath,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    // 1. Desktop E2E Flow (1440x900)
    const context = await browser.newContext({
      viewport: { width: 1440, height: 900 },
      deviceScaleFactor: 1,
    });
    const page = await context.newPage();
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(err.message));

    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForSelector('[data-testid="dome-visualizer"]');
    await page.waitForSelector('[data-testid="remote-canvas"]');

    // Drag palette widget onto empty cell (3, 4)
    await page.dragAndDrop('[data-testid="palette-ac_eco"]', '[data-testid="cell-3-4"]');
    const droppedText = await page.locator('[data-testid="cell-3-4"]').innerText();
    assert.match(droppedText, /睡眠静音/, 'Dropped palette tile should appear in cell 3-4');

    // Drag existing button to reposition (swap/move)
    await page.dragAndDrop('[data-testid="remote-btn-tv-pwr"]', '[data-testid="cell-0-4"]');
    const movedText = await page.locator('[data-testid="cell-0-4"]').innerText();
    assert.match(movedText, /电源/, 'Dragged remote button should move to cell 0-4');

    // One-click IR Learning modal -> capture AC_RAW -> apply -> test transmit
    await page.click('[data-testid="open-learn-modal-btn"]');
    await page.waitForSelector('[data-testid="learn-modal"]');
    await page.click('[data-testid="sim-capture-ac_raw"]');
    await page.waitForSelector('[data-testid="captured-preview"]');
    await page.click('[data-testid="apply-learned-btn"]');
    await page.click('[data-testid="test-transmit-btn"]');

    const logTextAfterLearn = await page.locator('[data-testid="telemetry-log"]').innerText();
    assert.match(logTextAfterLearn, /测试发射/, 'Telemetry log must record TX test transmit');
    assert.match(logTextAfterLearn, /录码绑定/, 'Telemetry log must record RX learned capture');

    // Capture main studio desktop screenshot
    await page.screenshot({ path: path.join(SHOT_DIR, 'desktop-studio.png'), fullPage: true });

    // Switch to Automation tab -> run timed Movie Night macro -> test SHT40 temperature slider
    await page.click('[data-testid="tab-automation"]');
    await page.waitForSelector('[data-testid="macro-card-movie_night"]');
    await page.click('[data-testid="run-macro-movie_night"]');
    await page.waitForFunction(
      () => {
        const el = document.querySelector('[data-testid="telemetry-log"]');
        return el && el.textContent && el.textContent.includes('关闭氛围灯带');
      },
      null,
      { timeout: 6000 }
    );

    // Raise SHT40 room temperature to 29.0°C to trigger AC auto-cooling
    await page.locator('[data-testid="temp-slider"]').fill('29');
    await page.locator('[data-testid="temp-slider"]').dispatchEvent('input');
    const acState = await page.locator('[data-testid="ac-state-display"]').innerText();
    assert.equal(acState.trim(), '制冷运行', 'SHT40 >= 27.5°C must automatically activate AC cooling');

    await page.screenshot({ path: path.join(SHOT_DIR, 'desktop-automation.png'), fullPage: true });

    // Verify Home Assistant YAML export tab
    await page.click('[data-testid="tab-export"]');
    const yamlText = await page.locator('[data-testid="ha-yaml-output"]').innerText();
    assert.match(yamlText, /irhub\/livingroom01\/sensors/, 'HA YAML must expose SHT40 sensor topic');
    assert.match(yamlText, /macro\/movie_night\/run/, 'HA YAML must expose Movie Night macro topic');

    await context.close();

    // 2. Mobile responsive verification (390x844)
    const mobileCtx = await browser.newContext({
      viewport: { width: 390, height: 844 },
      deviceScaleFactor: 2,
    });
    const mobilePage = await mobileCtx.newPage();
    mobilePage.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    mobilePage.on('pageerror', (err) => pageErrors.push(err.message));

    await mobilePage.goto(BASE_URL, { waitUntil: 'networkidle' });
    await mobilePage.waitForSelector('[data-testid="remote-canvas"]');
    await mobilePage.screenshot({ path: path.join(SHOT_DIR, 'mobile-studio.png'), fullPage: false });
    await mobileCtx.close();

    // 3. Render 1280x720 (16:9) Hero Product Thumbnail (output/thumbnail.png)
    const thumbCtx = await browser.newContext({
      viewport: { width: 1280, height: 720 },
      deviceScaleFactor: 1,
    });
    const thumbPage = await thumbCtx.newPage();
    thumbPage.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    thumbPage.on('pageerror', (err) => pageErrors.push(err.message));

    await thumbPage.goto(`${BASE_URL}/?view=thumbnail`, { waitUntil: 'networkidle' });
    await thumbPage.waitForSelector('[data-testid="thumbnail-stage"]');
    await thumbPage.screenshot({
      path: path.join(OUT_DIR, 'thumbnail.png'),
      clip: { x: 0, y: 0, width: 1280, height: 720 },
    });
    await thumbCtx.close();

    assert.equal(consoleErrors.length, 0, `Console errors detected: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Uncaught page errors detected: ${pageErrors.join('; ')}`);

    console.log(
      JSON.stringify(
        {
          ok: true,
          e2eChecks: [
            'drag_and_drop_palette_to_grid',
            'drag_and_drop_reposition_button',
            'one_click_ir_learn_ac_raw',
            'test_transmit_360_ir',
            'timed_scene_macro_movie_night',
            'sht40_temp_hysteresis_ac_auto_link',
            'home_assistant_mqtt_yaml_export',
            'mobile_responsive_390x844',
            'hero_thumbnail_1280x720',
          ],
          consoleErrors: 0,
          pageErrors: 0,
          thumbnail: path.join(OUT_DIR, 'thumbnail.png'),
          screenshots: [
            path.join(SHOT_DIR, 'desktop-studio.png'),
            path.join(SHOT_DIR, 'desktop-automation.png'),
            path.join(SHOT_DIR, 'mobile-studio.png'),
          ],
        },
        null,
        2
      )
    );
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error('E2E FAILED:', err);
  process.exit(1);
});
