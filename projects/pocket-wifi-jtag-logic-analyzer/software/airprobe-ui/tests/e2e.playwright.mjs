import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const BASE_URL = process.env.AIRPROBE_URL || "http://127.0.0.1:8080";
const SHOT_DIR = process.env.SCREENSHOT_DIR || path.resolve(process.cwd(), "screenshots");

async function main() {
  fs.mkdirSync(SHOT_DIR, { recursive: true });
  const browser = await chromium.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
  });

  const consoleErrors = [];
  const pageErrors = [];

  try {
    // 1. Desktop E2E verification (1440x900)
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("pageerror", (err) => pageErrors.push(String(err)));

    await page.goto(BASE_URL, { waitUntil: "networkidle" });

    // Wait for WebSocket connection + binary APWF stream + decoded rows
    await page.waitForFunction(() => {
      const stats = document.getElementById("capture-stats")?.textContent || "";
      const rows = document.querySelectorAll("#decoder-tbody tr").length;
      return stats.includes("APWF Binary Stream OK") && rows >= 20;
    }, { timeout: 10000 });

    // Verify Canvas is rendered with multi-color waveform pixels (not blank)
    const canvasMetrics = await page.evaluate(() => {
      const c = document.getElementById("wave-canvas");
      const ctx = c.getContext("2d");
      const img = ctx.getImageData(0, 0, c.width, c.height).data;
      let brightPixels = 0;
      const distinctColors = new Set();
      for (let i = 0; i < img.length; i += 16) {
        const r = img[i], g = img[i + 1], b = img[i + 2];
        if (r > 60 || g > 60 || b > 60) {
          brightPixels++;
          if (distinctColors.size < 64) distinctColors.add(`${r >> 4},${g >> 4},${b >> 4}`);
        }
      }
      return { width: c.width, height: c.height, brightPixels, distinctColors: distinctColors.size };
    });
    assert.ok(canvasMetrics.width > 1000 && canvasMetrics.height > 400, "Canvas sized properly");
    assert.ok(canvasMetrics.brightPixels > 5000, `Canvas should draw waveforms (got ${canvasMetrics.brightPixels})`);
    assert.ok(canvasMetrics.distinctColors >= 8, `Canvas should render multi-channel colors (got ${canvasMetrics.distinctColors})`);

    // Assert I2C, UART, and SPI decoded protocol badges & table contents
    const badges = await page.evaluate(() => ({
      i2c: document.getElementById("badge-i2c").textContent,
      uart: document.getElementById("badge-uart").textContent,
      spi: document.getElementById("badge-spi").textContent,
      tableText: document.getElementById("decoder-tbody").textContent,
      vref: document.getElementById("vref-val").textContent,
      conn: document.getElementById("conn-label").textContent,
    }));
    assert.equal(badges.conn, "WS ONLINE");
    assert.equal(badges.vref, "3.31V");
    assert.match(badges.i2c, /I2C:\s*[1-9]\d*/);
    assert.match(badges.uart, /UART:\s*[1-9]\d*/);
    assert.match(badges.spi, /SPI:\s*[1-9]\d*/);
    assert.ok(badges.tableText.includes("0x76 W ACK"), "I2C BME280 0x76 Write ACK decoded in UI");
    assert.ok(badges.tableText.includes("0x60 NACK"), "I2C BME280 Chip ID 0x60 decoded in UI");
    assert.ok(badges.tableText.includes("'A'") && badges.tableText.includes("'T'"), "UART AT+ID? decoded in UI");
    assert.ok(badges.tableText.includes("0x9F / 0xFF"), "SPI W25Q64 JEDEC cmd 0x9F decoded in UI");

    // Test cursor click measurement & zoom button
    await page.click("#btn-zoom-in");
    const box = await page.locator("#wave-canvas").boundingBox();
    await page.mouse.click(box.x + 420, box.y + 120);
    await page.keyboard.down("Shift");
    await page.mouse.click(box.x + 680, box.y + 120);
    await page.keyboard.up("Shift");
    const hudDt = await page.locator("#hud-dt").textContent();
    assert.ok(hudDt && hudDt !== "--", `Cursor Δt updated: ${hudDt}`);

    // Capture main desktop workbench screenshot
    await page.screenshot({ path: path.join(SHOT_DIR, "workbench_desktop.png") });

    // Test Remote Serial Terminal interactive WebSocket TX/RX
    await page.click('.tab-btn[data-tab="serial"]');
    await page.fill("#serial-input", "i2c scan");
    await page.click('#serial-form button[type="submit"]');
    await page.waitForFunction(() => {
      return (document.getElementById("serial-log")?.textContent || "").includes("BME280 ChipID=0x60");
    }, { timeout: 5000 });
    await page.screenshot({ path: path.join(SHOT_DIR, "workbench_serial.png") });

    // Test Wireless SWD/JTAG tab & mutual exclusion mode toggle
    await page.click('.tab-btn[data-tab="debug"]');
    await page.click("#btn-mode-swd");
    await page.waitForFunction(() => {
      return document.getElementById("btn-mode-swd")?.className.includes("btn-primary");
    }, { timeout: 5000 });
    await page.screenshot({ path: path.join(SHOT_DIR, "workbench_debug.png") });

    // Verify REST export endpoints (.vcd and .sr)
    const vcdRes = await fetch(`${BASE_URL}/api/export/vcd`);
    assert.equal(vcdRes.status, 200);
    const vcdTxt = await vcdRes.text();
    assert.ok(vcdTxt.includes("$timescale") && vcdTxt.includes("CH0_SWDIO"), "VCD export valid");

    const srRes = await fetch(`${BASE_URL}/api/export/sr`);
    assert.equal(srRes.status, 200);
    const srBuf = Buffer.from(await srRes.arrayBuffer());
    assert.equal(srBuf.readUInt32LE(0), 0x04034b50, "SR ZIP magic valid");

    await page.close();

    // 2. Mobile responsive visual check (390x844)
    const mPage = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
    mPage.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    mPage.on("pageerror", (err) => pageErrors.push(String(err)));
    await mPage.goto(BASE_URL, { waitUntil: "networkidle" });
    await mPage.waitForFunction(() => {
      return (document.getElementById("capture-stats")?.textContent || "").includes("APWF Binary Stream OK");
    }, { timeout: 10000 });
    await mPage.screenshot({ path: path.join(SHOT_DIR, "workbench_mobile.png") });
    await mPage.close();

    assert.equal(consoleErrors.length, 0, `Uncaught console errors: ${consoleErrors.join("; ")}`);
    assert.equal(pageErrors.length, 0, `Uncaught page errors: ${pageErrors.join("; ")}`);

    console.log(JSON.stringify({
      ok: true,
      canvasMetrics,
      badges: { i2c: badges.i2c, uart: badges.uart, spi: badges.spi, vref: badges.vref },
      cursorDeltaT: hudDt,
      vcdBytes: vcdTxt.length,
      srBytes: srBuf.length,
      screenshots: ["workbench_desktop.png", "workbench_serial.png", "workbench_debug.png", "workbench_mobile.png"],
    }, null, 2));
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
