import fs from 'node:fs';
import path from 'node:path';
import { expect, test } from '@playwright/test';

const SCREENSHOT_DIR = process.env.PIPO_SCREENSHOT_DIR || '';

test.describe('PipoStudio End-to-End Verification', () => {
  test('interactive 3D cube, curve editor, WebAudio synth & packet monitor with zero console errors', async ({ page }) => {
    const consoleErrors: string[] = [];
    const pageErrors: string[] = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(err.message));

    await page.setViewportSize({ width: 1440, height: 960 });
    await page.goto('/');

    // 1. Core panels render cleanly
    await expect(page.getByRole('heading', { name: /PipoStudio/i })).toBeVisible();
    const canvas = page.getByTestId('cube-3d-canvas');
    await expect(canvas).toBeVisible();

    // 2. Dragging the 3D cube updates live quaternion & Euler HUD
    const beforeHud = await page.getByTestId('quat-readout').textContent();
    const box = await canvas.boundingBox();
    expect(box).not.toBeNull();
    if (box) {
      await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
      await page.mouse.down();
      await page.mouse.move(box.x + box.width / 2 + 80, box.y + box.height / 2 - 45, { steps: 6 });
      await page.mouse.up();
    }
    const afterHud = await page.getByTestId('quat-readout').textContent();
    expect(afterHud).not.toBe(beforeHud);

    // 3. Slider manipulation updates selected CC badge and emits BLE/USB/OSC logs
    await page.getByTestId('slider-pitch').fill('52');
    await page.getByTestId('slider-fsr').fill('68');
    await expect(page.getByTestId('selected-cc-badge')).not.toHaveText('CC 0');
    await expect(page.getByTestId('packet-log-list')).toContainText('BLE-MIDI');
    await expect(page.getByTestId('packet-log-list')).toContainText('WiFi-OSC');

    // Capture desktop studio screenshot while rich telemetry is live
    if (SCREENSHOT_DIR) {
      fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
      await page.screenshot({
        path: path.join(SCREENSHOT_DIR, 'pipo-studio-desktop.png'),
        fullPage: true,
      });
    }

    // 4. Curve editor interaction: switch axis to FSR, change shape to Stepped & Invert
    await page.getByTestId('strip-fsr').click();
    await page.getByTestId('shape-stepped').click();
    await page.getByTestId('btn-invert-curve').click();
    await expect(page.getByTestId('input-steps')).toBeVisible();

    // 5. Built-in WebAudio demo synth controls & gesture preset
    await page.getByTestId('patch-acid-lead').click();
    await page.getByTestId('demo-wrist-sweep').click();
    await page.waitForTimeout(250);
    await page.getByTestId('demo-manual').click();

    // 6. Export JSON preset drawer works
    await page.getByTestId('btn-export-json').click();
    await expect(page.getByTestId('json-export-drawer')).toContainText('pipocube-mapping-v2');

    // 7. Bilingual toggle works
    await page.getByTestId('btn-lang-toggle').click();
    await expect(page.getByRole('heading', { name: /3D Real-Time Attitude Cube/i })).toBeVisible();

    // 8. Mobile responsive check + screenshot
    await page.setViewportSize({ width: 412, height: 915 });
    await page.waitForTimeout(150);
    if (SCREENSHOT_DIR) {
      await page.screenshot({
        path: path.join(SCREENSHOT_DIR, 'pipo-studio-mobile.png'),
        fullPage: true,
      });
    }

    // Zero runtime/console errors
    expect(consoleErrors).toEqual([]);
    expect(pageErrors).toEqual([]);
  });
});
