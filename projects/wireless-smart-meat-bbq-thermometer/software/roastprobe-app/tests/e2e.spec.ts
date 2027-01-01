import { expect, test } from '@playwright/test';

const SCREENSHOT_DIR = '/workspace/jobs/20261231-46116174/output/screenshots';

test.describe('RoastProbe BLE Kitchen Dashboard E2E', () => {
  test('runs 60x/180x steak simulation to Carryover 3C alert, validates interactive controls, table view, dark mode & captures screenshots', async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error') errors.push(msg.text());
    });
    page.on('pageerror', (err) => errors.push(err.message));

    await page.goto('/');

    // 1. Initial load: dual-curve SVG chart and KPIs visible
    await expect(page.getByTestId('temp-chart-svg')).toBeVisible();
    await expect(page.getByTestId('kpi-core')).toContainText('°C');
    await expect(page.getByTestId('kpi-ambient')).toContainText('°C');
    await expect(page.getByTestId('kpi-pull')).toContainText('54.0°C');

    // Wait briefly so 60x simulation draws a clear rising curve and computes ETA
    await page.waitForTimeout(1500);
    await expect(page.getByTestId('kpi-eta')).not.toHaveText('--:--');

    // Capture Desktop Light Mode mid-roast screenshot
    await page.screenshot({ path: `${SCREENSHOT_DIR}/dashboard_desktop_light.png`, fullPage: true });

    // 2. Accelerate to 180x so Carryover 3°C Early Alert triggers within ~3 seconds
    await page.locator('[data-speed="180"]').click();
    await expect(page.getByTestId('alert-banner')).toHaveAttribute('data-level', /^(carryover|target)$/, {
      timeout: 12_000,
    });

    // Capture Carryover Alert screenshot in Dark Mode
    await page.getByTestId('btn-theme').click();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    await page.screenshot({ path: `${SCREENSHOT_DIR}/dashboard_desktop_dark_alert.png`, fullPage: true });

    // Switch back to light mode and verify Mute / Unmute toggle
    await page.getByTestId('btn-theme').click();
    const muteBtn = page.getByTestId('btn-mute');
    await muteBtn.click();
    await expect(muteBtn).toContainText('已静音');
    await muteBtn.click();
    await expect(muteBtn).toContainText('开启');

    // 3. Test USDA Preset switching (Roast Chicken -> 74°C target, 71°C pull)
    await page.getByTestId('preset-roast_chicken').click();
    await expect(page.getByTestId('kpi-pull')).toContainText('71.0°C');

    // 4. Test Custom Target Slider
    await page.getByTestId('slider-target').fill('68');
    await page.getByTestId('slider-target').dispatchEvent('input');
    await expect(page.getByTestId('slider-target-val')).toHaveText('68.0°C');
    await expect(page.getByTestId('kpi-pull')).toContainText('65.0°C');

    // 5. Test °C / °F Unit Toggle
    await page.getByTestId('btn-unit').click();
    await expect(page.getByTestId('kpi-core')).toContainText('°F');
    await page.getByTestId('btn-unit').click();
    await expect(page.getByTestId('kpi-core')).toContainText('°C');

    // 6. Test Probe Disconnect Fault Injection & Recovery
    await page.getByTestId('btn-fault').click();
    await expect(page.getByTestId('alert-banner')).toHaveAttribute('data-level', 'fault');
    await expect(page.getByTestId('kpi-core')).toHaveText('ERR');
    await page.getByTestId('btn-fault').click();
    await expect(page.getByTestId('kpi-core')).toContainText('°C');

    // 7. Test Accessible Table View Twin
    await page.getByTestId('btn-view-table').click();
    await expect(page.locator('.data-table tbody tr').first()).toBeVisible();
    await page.getByTestId('btn-view-chart').click();

    // 8. Test Hover Tooltip on SVG Chart
    const svgBox = await page.getByTestId('temp-chart-svg').boundingBox();
    expect(svgBox).not.toBeNull();
    if (svgBox) {
      await page.mouse.move(svgBox.x + svgBox.width * 0.45, svgBox.y + svgBox.height * 0.5);
      await expect(page.getByTestId('chart-tooltip')).toHaveClass(/visible/);
      // Move pointer off chart before capturing clean mobile layout screenshot
      await page.mouse.move(4, 4);
    }

    // 9. Mobile Viewport Check & Screenshot (390x844 iPhone layout)
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(300);
    await page.screenshot({ path: `${SCREENSHOT_DIR}/dashboard_mobile.png`, fullPage: true });

    // Zero uncaught console or page errors
    expect(errors).toEqual([]);
  });
});
