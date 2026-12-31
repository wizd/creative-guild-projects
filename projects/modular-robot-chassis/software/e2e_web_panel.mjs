#!/usr/bin/env node
/**
 * End-to-end Playwright headless Chromium verification of the embedded R150 Web Control Panel
 * plus crisp PNG rendering of the KiCad PCB layout, schematic overview, and R150 chassis fit overlay.
 */
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, '..');
const OUT_DIR = process.env.SCREENSHOT_DIR
  ? path.resolve(process.env.SCREENSHOT_DIR)
  : path.resolve(REPO_ROOT, '../../output/screenshots');

fs.mkdirSync(OUT_DIR, { recursive: true });

const require = createRequire(import.meta.url);
let chromium;
try {
  ({ chromium } = require('playwright'));
} catch {
  ({ chromium } = require('/opt/dev-tools/node_modules/playwright'));
}

const PORT = 18082;
const URL = `http://127.0.0.1:${PORT}/`;

function startMockServer() {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [path.join(__dirname, 'mock_robot_server.mjs')], {
      env: { ...process.env, PORT: String(PORT) },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    let errBuf = '';
    const timer = setTimeout(() => {
      child.kill('SIGTERM');
      reject(new Error(`Mock server startup timeout. stderr=${errBuf}`));
    }, 10000);

    child.stdout.on('data', (chunk) => {
      if (chunk.toString().includes('R150_MOCK_READY')) {
        clearTimeout(timer);
        resolve(child);
      }
    });
    child.stderr.on('data', (chunk) => { errBuf += chunk.toString(); });
    child.on('exit', (code) => {
      clearTimeout(timer);
      if (code !== 0) reject(new Error(`Mock server exited ${code}: ${errBuf}`));
    });
  });
}

async function renderSvgToPng(browser, svgPath, pngPath) {
  const svg = fs.readFileSync(svgPath, 'utf8');
  const wMatch = svg.match(/width="(\d+)"/);
  const hMatch = svg.match(/height="(\d+)"/);
  const width = wMatch ? Number(wMatch[1]) : 1000;
  const height = hMatch ? Number(hMatch[1]) : 760;

  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1.5 });
  await page.setContent(`<!doctype html><html><body style="margin:0;background:#0b1120">${svg}</body></html>`);
  await page.screenshot({ path: pngPath, fullPage: true });
  await page.close();
}

async function main() {
  const server = await startMockServer();
  const browser = await chromium.launch({
    headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    // 1. Desktop E2E flow (1280x800)
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(String(err)));

    await page.goto(URL, { waitUntil: 'networkidle' });
    await page.waitForFunction(() => document.getElementById('conn-text')?.textContent?.includes('Connected'), { timeout: 5000 });

    // Verify telemetry stream arrived
    const vbatText = await page.textContent('#vbat-val');
    assert.match(vbatText || '', /^\d+\.\d{2}V$/, `Unexpected battery text: ${vbatText}`);

    // Switch to MANUAL mode and drag virtual joystick forward-right
    await page.click('.mode-btn[data-mode="MANUAL"]');
    await page.waitForFunction(() => document.getElementById('mode-badge')?.textContent === 'MANUAL', { timeout: 3000 });

    const padBox = await page.locator('#joy-pad').boundingBox();
    assert.ok(padBox, 'Joystick pad bounding box missing');
    const cx = padBox.x + padBox.width / 2;
    const cy = padBox.y + padBox.height / 2;
    await page.mouse.move(cx, cy);
    await page.mouse.down();
    await page.mouse.move(cx + 22, cy - 55, { steps: 8 });
    await page.waitForTimeout(700);

    // Confirm odometry & wheel RPM responded
    const odomX = parseFloat((await page.textContent('#odom-x')) || '0');
    const wlRpm = parseFloat((await page.textContent('#wl-rpm')) || '0');
    assert.ok(odomX > 0.05, `Expected robot to move forward (odomX=${odomX})`);
    assert.ok(wlRpm > 10, `Expected positive left wheel RPM (wlRpm=${wlRpm})`);

    // Capture live Desktop screenshot while joystick & trajectory are active
    await page.screenshot({ path: path.join(OUT_DIR, 'web_panel_desktop.png'), fullPage: true });
    await page.mouse.up();

    // Test PID live update
    await page.fill('#pid-kp', '0.012');
    await page.fill('#pid-ki', '0.022');
    await page.fill('#pid-kd', '0.0008');
    await page.click('#btn-pid-apply');
    const pidStatus = await page.textContent('#pid-status');
    assert.match(pidStatus || '', /Applied/, `PID apply status mismatch: ${pidStatus}`);

    // Test autonomous modes
    await page.click('.mode-btn[data-mode="LINE_FOLLOW"]');
    await page.waitForFunction(() => document.getElementById('mode-badge')?.textContent === 'LINE_FOLLOW', { timeout: 3000 });
    await page.waitForTimeout(450);

    // Capture Mobile screenshot (390x844) in LINE_FOLLOW mode showing live line LEDs & trajectory
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(250);
    await page.screenshot({ path: path.join(OUT_DIR, 'web_panel_mobile.png'), fullPage: true });

    // Test OBSTACLE_AVOID & E-STOP
    await page.click('.mode-btn[data-mode="OBSTACLE_AVOID"]');
    await page.waitForFunction(() => document.getElementById('mode-badge')?.textContent === 'OBSTACLE_AVOID', { timeout: 3000 });
    await page.click('#btn-estop');
    await page.waitForFunction(() => document.getElementById('mode-badge')?.textContent === 'IDLE', { timeout: 3000 });

    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join('; ')}`);
    assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join('; ')}`);
    await page.close();

    // 2. Render KiCad SVG previews to PNGs for visual inspection
    const prevDir = path.join(REPO_ROOT, 'hardware/fab/preview');
    await renderSvgToPng(browser, path.join(prevDir, 'pcb_layout.svg'), path.join(OUT_DIR, 'pcb_layout.png'));
    await renderSvgToPng(browser, path.join(prevDir, 'r150_fit_overlay.svg'), path.join(OUT_DIR, 'r150_fit_overlay.png'));
    await renderSvgToPng(browser, path.join(prevDir, 'schematic_overview.svg'), path.join(OUT_DIR, 'schematic_overview.png'));

    console.log(JSON.stringify({
      ok: true,
      console_errors: 0,
      page_errors: 0,
      verified_flows: ['ws_telemetry', 'manual_joystick_odom', 'pid_tuning', 'line_follow', 'obstacle_avoid', 'estop'],
      screenshots: [
        'web_panel_desktop.png',
        'web_panel_mobile.png',
        'pcb_layout.png',
        'r150_fit_overlay.png',
        'schematic_overview.png',
      ],
    }, null, 2));
  } finally {
    await browser.close();
    server.kill('SIGTERM');
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
