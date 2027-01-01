import { expect, test } from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';

const SCREENSHOT_DIR =
  process.env.SCREENSHOT_DIR || path.resolve(process.cwd(), '../../../../output/screenshots');

test.describe('StudyFocus Flip Web Companion E2E', () => {
  test('interactive flip simulator, 6-face customizer, history import & responsive visual check', async ({
    page,
  }) => {
    const consoleErrors: string[] = [];
    const pageErrors: string[] = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error') consoleErrors.push(msg.text());
    });
    page.on('pageerror', (err) => pageErrors.push(err.message));

    fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

    // 1. Desktop 1440x900 viewport
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/', { waitUntil: 'networkidle' });

    await expect(page.getByRole('heading', { name: 'StudyFocus Flip' })).toBeVisible();
    await expect(page.getByTestId('heatmap-grid')).toBeVisible();

    // 2. Flip cube to face 3 (-X, 25m), wait > 400ms stability lock
    await page.getByTestId('flip-face-3').click();
    await expect(page.getByTestId('timer-state-badge')).toContainText('RUNNING', { timeout: 2500 });
    await expect(page.getByTestId('screen-rotation-deg')).toContainText('90°');
    await expect(page.getByTestId('oled-countdown')).toContainText(/25:00|24:59/);

    // Capture desktop active running screenshot
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'desktop-1440x900.png'), fullPage: true });

    // 3. Flip face-down (-Z) -> PAUSED
    await page.getByTestId('btn-facedown-pause').click();
    await expect(page.getByTestId('timer-state-badge')).toContainText('PAUSED', { timeout: 2500 });

    // 4. Flip back to face 3 (-X) -> RESUMES RUNNING
    await page.getByTestId('flip-face-3').click();
    await expect(page.getByTestId('timer-state-badge')).toContainText('RUNNING', { timeout: 2500 });

    // 5. Switch to HIIT Workout preset & customize face 0 -> verify firmware commands update
    await page.getByTestId('preset-hiit-workout').click();
    await expect(page.getByTestId('firmware-cmd-preview')).toContainText('SET_FACES 1,2,3,5,10,15');
    await expect(page.getByTestId('firmware-cmd-preview')).toContainText('SET_MODE 1');

    await page.getByTestId('face-input-0').fill('4');
    await expect(page.getByTestId('firmware-cmd-preview')).toContainText('SET_FACES 4,2,3,5,10,15');
    await expect(page.getByTestId('flip-face-0')).toContainText('4m');

    // 6. Import JSON history file -> verify heatmap & KPI update
    const sampleImport = JSON.stringify({
      version: 1,
      sessions: [
        { endEpochSec: 1798632000, elapsedSeconds: 2700, plannedMinutes: 45, faceIndex: 4, completed: true },
        { endEpochSec: 1798718400, elapsedSeconds: 3600, plannedMinutes: 60, faceIndex: 5, completed: true },
      ],
    });
    await page.getByTestId('history-file-input').setInputFiles({
      name: 'flash-export.json',
      mimeType: 'application/json',
      buffer: Buffer.from(sampleImport, 'utf-8'),
    });
    await expect(page.getByTestId('import-feedback')).toContainText('2');
    await expect(page.getByTestId('kpi-session-count')).toContainText('2 / 200');
    await expect(page.getByTestId('kpi-total-minutes')).toContainText('1.8h');

    // 7. Complete a demo session -> session count increments to 3 / 200
    await page.getByTestId('btn-complete-demo').click();
    await expect(page.getByTestId('kpi-session-count')).toContainText('3 / 200');

    // 8. Reload demo dataset & verify mobile 390x844 responsive screenshot
    await page.getByRole('button', { name: '载入示例数据' }).click();
    await page.getByTestId('preset-classic-study').click();
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(200);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, 'mobile-390x844.png'), fullPage: true });

    expect(consoleErrors, `Console errors: ${consoleErrors.join('; ')}`).toEqual([]);
    expect(pageErrors, `Page errors: ${pageErrors.join('; ')}`).toEqual([]);
  });
});
