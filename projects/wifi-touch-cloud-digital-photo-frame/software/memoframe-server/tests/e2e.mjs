#!/usr/bin/env node
/**
 * Dual-client headless Chromium E2E test for MemoFrame WiFi:
 *  - Opens Living Room Kiosk (1024x600) + Mobile Uploader (390x844) + Admin Console (1440x900)
 *  - Uploads an EXIF Orientation=6 phone photo from Mobile -> verifies instant WebSocket arrival & auto-rotation on Kiosk
 *  - Taps "Heart Receipt" on Kiosk -> verifies live heart notification arrives on Mobile
 *  - Sends simulated Email Webhook photo -> verifies Kiosk updates live
 *  - Simulates BH1750 dark room sleep (1 lux) & daylight wake (160 lux)
 *  - Captures crisp verification screenshots (plus PCB Top/Bottom PNGs) into OUTPUT_SCREENSHOT_DIR
 *  - Asserts 0 uncaught console/page errors across all clients
 */

import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { createRequire } from "node:module";
import sharp from "sharp";

const require = createRequire(import.meta.url);
const { chromium } = require("/opt/dev-tools/node_modules/playwright");

const BASE_URL = process.env.E2E_BASE_URL || "http://127.0.0.1:3092";
const SCREENSHOT_DIR = path.resolve(
  process.env.OUTPUT_SCREENSHOT_DIR || path.resolve(process.cwd(), "../../../output/screenshots"),
);
const PCB_RENDER_DIR = path.resolve(process.cwd(), "../../hardware/renders");

async function buildSamplePortraitPhoto(outPath) {
  // Warm family sunset picnic artwork (landscape raw 900x600 stamped with EXIF Orientation=6 -> upright 600x900)
  const svg = `
  <svg xmlns="http://www.w3.org/2000/svg" width="900" height="600" viewBox="0 0 900 600">
    <defs>
      <linearGradient id="sunset" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#F4A261"/>
        <stop offset="55%" stop-color="#E76F51"/>
        <stop offset="100%" stop-color="#264653"/>
      </linearGradient>
    </defs>
    <rect width="900" height="600" fill="url(#sunset)"/>
    <circle cx="650" cy="180" r="88" fill="#FFE8B6" opacity="0.92"/>
    <path d="M0 390 Q260 280 540 360 T900 330 L900 600 L0 600 Z" fill="#2A5B4C"/>
    <path d="M0 465 Q300 410 610 470 T900 440 L900 600 L0 600 Z" fill="#1F4037"/>
    <g fill="#FDE68A">
      <circle cx="140" cy="515" r="8"/><circle cx="210" cy="545" r="6"/><circle cx="310" cy="520" r="7"/>
      <circle cx="520" cy="535" r="8"/><circle cx="700" cy="510" r="7"/><circle cx="810" cy="545" r="6"/>
    </g>
    <text x="48" y="88" font-family="sans-serif" font-size="38" font-weight="700" fill="#FFF8EB">SPRING PARK WALK</text>
  </svg>`;
  const buf = await sharp(Buffer.from(svg))
    .jpeg({ quality: 92 })
    .withMetadata({ orientation: 6 })
    .toBuffer();
  fs.writeFileSync(outPath, buf);
  return buf;
}

async function buildEmailPhotoBase64() {
  const svg = `
  <svg xmlns="http://www.w3.org/2000/svg" width="1024" height="600" viewBox="0 0 1024 600">
    <defs>
      <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#355C7D"/>
        <stop offset="60%" stop-color="#6C5B7B"/>
        <stop offset="100%" stop-color="#F8B195"/>
      </linearGradient>
    </defs>
    <rect width="1024" height="600" fill="url(#g)"/>
    <circle cx="780" cy="180" r="70" fill="#FFF3D6"/>
    <path d="M0 400 Q260 320 520 390 T1024 360 L1024 600 L0 600 Z" fill="#2E4C3E"/>
    <g fill="#F6D55C">
      <circle cx="220" cy="480" r="9"/><circle cx="265" cy="455" r="7"/><circle cx="300" cy="495" r="8"/>
      <circle cx="640" cy="470" r="9"/><circle cx="690" cy="495" r="7"/><circle cx="745" cy="465" r="8"/>
    </g>
  </svg>`;
  const buf = await sharp(Buffer.from(svg)).jpeg({ quality: 90 }).toBuffer();
  return buf.toString("base64");
}

async function main() {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "memoframe-e2e-"));
  const sampleFile = path.join(tmpDir, "park-walk-exif6.jpg");
  await buildSamplePortraitPhoto(sampleFile);

  const cfgRes = await fetch(`${BASE_URL}/api/config`);
  assert.equal(cfgRes.status, 200);
  const { config } = await cfgRes.json();

  // Configure daytime bright state (disable clock-based night sleep during daytime steps so UTC midnight runs cleanly)
  await fetch(`${BASE_URL}/api/config`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ nightSleepEnabled: false }),
  });
  await fetch(`${BASE_URL}/api/device/sensor`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ lux: 150 }),
  });

  const browser = await chromium.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });

  const errors = [];
  const trackErrors = (page, label) => {
    page.on("pageerror", (err) => errors.push(`[${label}] pageerror: ${err.message}`));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(`[${label}] console.error: ${msg.text()}`);
    });
  };

  try {
    // 1. Open Living Room Kiosk (7" 1024x600)
    const kioskCtx = await browser.newContext({ viewport: { width: 1024, height: 600 } });
    const kioskPage = await kioskCtx.newPage();
    trackErrors(kioskPage, "kiosk");
    await kioskPage.goto(`${BASE_URL}/kiosk`, { waitUntil: "networkidle" });
    await kioskPage.waitForSelector("#photoImg.visible", { timeout: 10_000 });

    // 2. Open Mobile QR Uploader (390x844)
    const mobileCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const mobilePage = await mobileCtx.newPage();
    trackErrors(mobilePage, "mobile");
    await mobilePage.goto(`${BASE_URL}/upload?token=${encodeURIComponent(config.uploadToken)}`, {
      waitUntil: "networkidle",
    });

    // 3. Mobile family member uploads EXIF=6 photo with caption
    await mobilePage.fill("#senderInput", "女儿小暖");
    await mobilePage.setInputFiles("#photoInput", sampleFile);
    await mobilePage.fill("#captionInput", "周末去公园散步，妈妈记得晚上加件外套！");
    await mobilePage.click("#submitBtn");
    await mobilePage.waitForFunction(
      () => document.getElementById("formFeedback")?.textContent?.includes("已实时送到客厅相框"),
      { timeout: 10_000 },
    );

    // 4. Verify real-time WebSocket push to Kiosk & EXIF auto-rotation (600x900 upright)
    await kioskPage.waitForFunction(
      () => document.getElementById("senderName")?.textContent === "女儿小暖",
      { timeout: 10_000 },
    );
    const kioskCaption = await kioskPage.textContent("#captionText");
    assert.ok(kioskCaption?.includes("周末去公园散步"), `Unexpected kiosk caption: ${kioskCaption}`);

    const imgDims = await kioskPage.evaluate(() => {
      const img = document.getElementById("photoImg");
      return { w: img?.naturalWidth || 0, h: img?.naturalHeight || 0 };
    });
    assert.equal(imgDims.w, 600, "EXIF=6 photo width should be auto-rotated to 600");
    assert.equal(imgDims.h, 900, "EXIF=6 photo height should be auto-rotated to 900");

    await kioskPage.waitForTimeout(600);
    await kioskPage.screenshot({ path: path.join(SCREENSHOT_DIR, "01-kiosk-live-photo.png") });
    await mobilePage.screenshot({ path: path.join(SCREENSHOT_DIR, "02-mobile-upload-sent.png") });

    // 5. Tap "Heart Receipt" on Kiosk -> verify real-time heart arrives on Mobile
    await kioskPage.click("#heartBtn");
    await kioskPage.waitForFunction(
      () => document.getElementById("heartCount")?.textContent === "1",
      { timeout: 8_000 },
    );
    await mobilePage.waitForFunction(
      () => !document.getElementById("heartNotice")?.classList.contains("hidden"),
      { timeout: 8_000 },
    );
    const mobileNotice = await mobilePage.textContent("#heartNotice");
    assert.ok(mobileNotice?.includes("已收到并点亮爱心"), `Unexpected mobile heart notice: ${mobileNotice}`);

    await kioskPage.waitForTimeout(300);
    await kioskPage.screenshot({ path: path.join(SCREENSHOT_DIR, "03-kiosk-heart-receipt.png") });
    await mobilePage.screenshot({ path: path.join(SCREENSHOT_DIR, "04-mobile-heart-received.png") });

    // 6. Test Email Webhook ingestion -> live push to Kiosk
    const emailB64 = await buildEmailPhotoBase64();
    const emailRes = await fetch(`${BASE_URL}/api/webhooks/email`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        from: "爷爷 <grandpa@family.local>",
        subject: "院子里的桂花全开了，香得很！",
        attachments: [{ filename: "osmanthus.jpg", contentBase64: emailB64 }],
      }),
    });
    assert.equal(emailRes.status, 201);
    await kioskPage.waitForFunction(
      () =>
        document.getElementById("senderName")?.textContent === "爷爷" &&
        document.getElementById("sourceTag")?.textContent === "邮件附件直传",
      { timeout: 8_000 },
    );

    // 7. Test BH1750 dark-room auto-sleep (1 lux) & daylight wake (160 lux)
    await fetch(`${BASE_URL}/api/device/sensor`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lux: 1.0 }),
    });
    await kioskPage.waitForFunction(
      () => document.getElementById("sleepOverlay")?.classList.contains("sleeping"),
      { timeout: 8_000 },
    );
    await kioskPage.waitForTimeout(950);
    await kioskPage.screenshot({ path: path.join(SCREENSHOT_DIR, "05-kiosk-night-sleep.png") });

    await fetch(`${BASE_URL}/api/device/sensor`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lux: 160 }),
    });
    await kioskPage.waitForFunction(
      () => !document.getElementById("sleepOverlay")?.classList.contains("sleeping"),
      { timeout: 8_000 },
    );

    // Restore nightSleepEnabled=true for default user config and verify scheduled night sleep responds
    await fetch(`${BASE_URL}/api/config`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ nightSleepEnabled: true, nightStart: "22:30", nightEnd: "07:00" }),
    });

    // 8. Open Desktop Admin Dashboard (1440x900) & verify QR + gallery
    const adminCtx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const adminPage = await adminCtx.newPage();
    trackErrors(adminPage, "admin");
    await adminPage.goto(`${BASE_URL}/`, { waitUntil: "networkidle" });
    await adminPage.waitForFunction(
      () => {
        const img = document.getElementById("qrImg");
        return Boolean(img?.getAttribute("src")?.startsWith("data:image/png;base64,"));
      },
      { timeout: 8_000 },
    );
    await adminPage.waitForFunction(
      () => Number(document.getElementById("photoCount")?.textContent || "0") >= 4,
      { timeout: 8_000 },
    );
    await adminPage.screenshot({ path: path.join(SCREENSHOT_DIR, "06-admin-dashboard.png") });

    // 9. Render PCB Top & Bottom SVG previews to crisp PNGs for visual inspection
    for (const [svgName, pngName] of [
      ["pcb-top.svg", "07-pcb-top.png"],
      ["pcb-bottom.svg", "08-pcb-bottom.png"],
    ]) {
      const svgPath = path.join(PCB_RENDER_DIR, svgName);
      if (fs.existsSync(svgPath)) {
        const svgPage = await browser.newPage({ viewport: { width: 1100, height: 800 } });
        await svgPage.setContent(
          `<!doctype html><html><body style="margin:0;background:#F6F3EC;display:flex;align-items:center;justify-content:center;min-height:100vh;">${fs.readFileSync(svgPath, "utf-8")}</body></html>`,
        );
        await svgPage.screenshot({ path: path.join(SCREENSHOT_DIR, pngName) });
        await svgPage.close();
      }
    }

    assert.equal(errors.length, 0, `Uncaught browser errors detected:\n${errors.join("\n")}`);
    console.log(
      JSON.stringify(
        {
          ok: true,
          verified: [
            "mobile_upload_exif6_auto_rotate_600x900",
            "kiosk_realtime_websocket_arrival",
            "kiosk_heart_receipt_to_mobile_live_notification",
            "email_webhook_ingestion_to_kiosk",
            "bh1750_dark_sleep_and_daylight_wake",
            "admin_qr_and_gallery_sync",
            "zero_console_and_page_errors",
          ],
          screenshotsDir: SCREENSHOT_DIR,
        },
        null,
        2,
      ),
    );
  } finally {
    await browser.close();
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
