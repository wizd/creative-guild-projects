import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { after, before, describe, it } from "node:test";
import sharp from "sharp";
import { createMemoFrameApp, type MemoFrameApp } from "../src/app.js";
import { processAndSaveImage } from "../src/imageProcessor.js";
import { computePwmFromLux, evaluateDeviceState, isWithinNightSchedule } from "../src/lighting.js";
import { DEFAULT_CONFIG } from "../src/db.js";

/**
 * Create a 600x300 asymmetric JPEG whose top-left 120x120 corner is bright red (#FF0000)
 * and remaining area is calm blue (#2060A0), stamped with an explicit EXIF Orientation tag.
 */
async function createOrientedJpeg(orientation: number): Promise<Buffer> {
  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" width="600" height="300">
      <rect width="600" height="300" fill="#2060A0"/>
      <rect x="0" y="0" width="120" height="120" fill="#FF2020"/>
    </svg>`;
  return sharp(Buffer.from(svg))
    .jpeg({ quality: 95 })
    .withMetadata({ orientation })
    .toBuffer();
}

async function samplePixelRgb(filePath: string, x: number, y: number): Promise<[number, number, number]> {
  const { data } = await sharp(filePath)
    .extract({ left: x, top: y, width: 1, height: 1 })
    .removeAlpha()
    .raw()
    .toBuffer({ resolveWithObject: true });
  return [data[0]!, data[1]!, data[2]!];
}

describe("Image EXIF auto-rotation & thumbnail pipeline", () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "memoframe-img-test-"));

  after(() => {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  it("handles EXIF orientation 1, 3, 6, and 8 accurately and generates 480x360 thumbnails", async () => {
    // Orientation 1: unchanged 600x300, red stays top-left (30, 30)
    const r1 = await processAndSaveImage(await createOrientedJpeg(1), tmpDir);
    assert.equal(r1.origOrientation, 1);
    assert.equal(r1.width, 600);
    assert.equal(r1.height, 300);
    const [red1] = await samplePixelRgb(path.join(tmpDir, r1.filename), 30, 30);
    assert.ok(red1 > 200, `Expected red corner at top-left for orientation 1, got R=${red1}`);

    // Orientation 3 (180 deg): stays 600x300, red moves to bottom-right (570, 270)
    const r3 = await processAndSaveImage(await createOrientedJpeg(3), tmpDir);
    assert.equal(r3.origOrientation, 3);
    assert.equal(r3.width, 600);
    assert.equal(r3.height, 300);
    const [red3] = await samplePixelRgb(path.join(tmpDir, r3.filename), 570, 270);
    assert.ok(red3 > 200, `Expected red corner at bottom-right for orientation 3, got R=${red3}`);

    // Orientation 6 (90 deg CW): swaps dimensions to 300x600, red moves to top-right (270, 30)
    const r6 = await processAndSaveImage(await createOrientedJpeg(6), tmpDir);
    assert.equal(r6.origOrientation, 6);
    assert.equal(r6.width, 300);
    assert.equal(r6.height, 600);
    const [red6] = await samplePixelRgb(path.join(tmpDir, r6.filename), 270, 30);
    assert.ok(red6 > 200, `Expected red corner at top-right for orientation 6, got R=${red6}`);

    // Orientation 8 (270 deg CW): swaps dimensions to 300x600, red moves to bottom-left (30, 570)
    const r8 = await processAndSaveImage(await createOrientedJpeg(8), tmpDir);
    assert.equal(r8.origOrientation, 8);
    assert.equal(r8.width, 300);
    assert.equal(r8.height, 600);
    const [red8] = await samplePixelRgb(path.join(tmpDir, r8.filename), 30, 570);
    assert.ok(red8 > 200, `Expected red corner at bottom-left for orientation 8, got R=${red8}`);

    // Verify thumbnail dimensions and metadata stripping
    const thumbMeta = await sharp(path.join(tmpDir, r6.thumbFilename)).metadata();
    assert.equal(thumbMeta.width, 480);
    assert.equal(thumbMeta.height, 360);
    assert.equal(thumbMeta.format, "webp");
    assert.equal(thumbMeta.exif, undefined);
  });

  it("rejects spoofed non-image payloads safely", async () => {
    const malicious = Buffer.from("<script>alert('xss')</script>", "utf-8");
    await assert.rejects(() => processAndSaveImage(malicious, tmpDir), /Unsupported|Disallowed|corrupted/);
  });
});

describe("Night sleep schedule & BH1750 PWM auto-dimming", () => {
  it("evaluates overnight sleep windows accurately", () => {
    assert.equal(isWithinNightSchedule(new Date(2026, 11, 31, 23, 15), "22:30", "07:00"), true);
    assert.equal(isWithinNightSchedule(new Date(2026, 11, 31, 6, 45), "22:30", "07:00"), true);
    assert.equal(isWithinNightSchedule(new Date(2026, 11, 31, 7, 5), "22:30", "07:00"), false);
    assert.equal(isWithinNightSchedule(new Date(2026, 11, 31, 14, 0), "22:30", "07:00"), false);
  });

  it("applies hysteresis to BH1750 dark-room sleep and smooth logarithmic PWM curve", () => {
    const bright = computePwmFromLux(250, 3, false);
    assert.equal(bright.isDarkSleep, false);
    assert.ok(bright.pwmDutyPercent >= 90);

    const dark = computePwmFromLux(1.5, 3, false);
    assert.equal(dark.isDarkSleep, true);
    assert.equal(dark.pwmDutyPercent, 0);

    // Inside hysteresis band (4.0 lux < 5.4 wake threshold): stays asleep to avoid flicker
    const stillDark = computePwmFromLux(4.0, 3, true);
    assert.equal(stillDark.isDarkSleep, true);

    // Above wake threshold: wakes smoothly
    const woke = computePwmFromLux(12.0, 3, true);
    assert.equal(woke.isDarkSleep, false);
    assert.ok(woke.pwmDutyPercent >= 25 && woke.pwmDutyPercent <= 75);

    const nightState = evaluateDeviceState(
      120,
      { ...DEFAULT_CONFIG, nightSleepEnabled: true, nightStart: "22:30", nightEnd: "07:00" },
      false,
      new Date(2026, 11, 31, 23, 0),
    );
    assert.equal(nightState.isSleeping, true);
    assert.equal(nightState.sleepReason, "night_schedule");
    assert.equal(nightState.pwmDutyPercent, 0);
  });
});

describe("HTTP API, SQLite persistence, and Email Webhook HMAC verification", () => {
  const tmpData = fs.mkdtempSync(path.join(os.tmpdir(), "memoframe-api-test-"));
  const webhookSecret = "unit-test-hmac-secret-ephemeral";
  let instance: MemoFrameApp;
  let baseUrl = "";

  before(async () => {
    instance = await createMemoFrameApp({
      dataDir: tmpData,
      uploadToken: "family-demo-token",
      emailWebhookSecret: webhookSecret,
      seedDemo: true,
      clock: () => new Date(2026, 11, 31, 14, 0, 0),
    });
    await new Promise<void>((resolve) => {
      instance.server.listen(0, "127.0.0.1", () => resolve());
    });
    const addr = instance.server.address();
    if (addr && typeof addr === "object") {
      baseUrl = `http://127.0.0.1:${addr.port}`;
    }
  });

  after(async () => {
    await instance.close();
    fs.rmSync(tmpData, { recursive: true, force: true });
  });

  it("serves health, config with QR code, and seeded gallery", async () => {
    const h = await fetch(`${baseUrl}/health`).then((r) => r.json());
    assert.equal(h.ok, true);
    assert.equal(h.photos, 2);

    const cfg = await fetch(`${baseUrl}/api/config`).then((r) => r.json());
    assert.ok(cfg.qrDataUrl.startsWith("data:image/png;base64,"));
    assert.ok(cfg.uploadUrl.includes("token=family-demo-token"));
  });

  it("ingests signed email webhook attachment, rejects invalid signature, records heart receipt, and deletes safely", async () => {
    const imgBuf = await createOrientedJpeg(6);
    const body = JSON.stringify({
      from: "Grandma <grandma@family.local>",
      subject: "Fresh cookies from the oven!",
      attachments: [{ filename: "cookies.jpg", contentBase64: imgBuf.toString("base64") }],
    });

    // Reject missing/invalid signature
    const badRes = await fetch(`${baseUrl}/api/webhooks/email`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-MemoFrame-Signature": "sha256=deadbeef" },
      body,
    });
    assert.equal(badRes.status, 401);

    // Accept valid HMAC-SHA256 signature
    const sig = crypto.createHmac("sha256", webhookSecret).update(body).digest("hex");
    const okRes = await fetch(`${baseUrl}/api/webhooks/email`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-MemoFrame-Signature": `sha256=${sig}` },
      body,
    });
    assert.equal(okRes.status, 201);
    const payload = await okRes.json();
    assert.equal(payload.ingestedCount, 1);
    const photo = payload.photos[0];
    assert.equal(photo.senderName, "Grandma");
    assert.equal(photo.source, "email");
    assert.equal(photo.width, 300);
    assert.equal(photo.height, 600);

    // Heart receipt increments count and marks favorite
    const reactRes = await fetch(`${baseUrl}/api/photos/${photo.id}/react`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ deviceLabel: "Living Room Frame" }),
    });
    assert.equal(reactRes.status, 200);
    const reacted = await reactRes.json();
    assert.equal(reacted.photo.heartCount, 1);
    assert.equal(reacted.photo.isFavorite, true);

    // Delete photo removes DB record and files
    const delRes = await fetch(`${baseUrl}/api/photos/${photo.id}`, { method: "DELETE" });
    assert.equal(delRes.status, 200);
    assert.equal(fs.existsSync(path.join(instance.mediaDir, photo.filename)), false);
  });
});
