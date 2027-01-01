import assert from "node:assert/strict";
import test from "node:test";
import crypto from "node:crypto";

process.env.NG_NO_AUTOSTART = "1";

const { isLanAddress, signSessionToken, verifySessionToken, verifyPinWithGuard } = await import("../dist/auth.js");
const { createNurseryServer } = await import("../dist/server.js");
const { renderSimulatedNurseryFrame } = await import("../dist/mjpeg.js");

test("LAN IPv4/IPv6 filter enforces RFC1918 and blocks public IPs", () => {
  assert.equal(isLanAddress("127.0.0.1"), true);
  assert.equal(isLanAddress("::1"), true);
  assert.equal(isLanAddress("::ffff:192.168.1.44"), true);
  assert.equal(isLanAddress("10.0.0.9"), true);
  assert.equal(isLanAddress("172.16.4.2"), true);
  assert.equal(isLanAddress("172.31.255.1"), true);

  assert.equal(isLanAddress("8.8.8.8"), false);
  assert.equal(isLanAddress("1.1.1.1"), false);
  assert.equal(isLanAddress("172.32.0.1"), false);
  assert.equal(isLanAddress("192.169.1.1"), false);
  assert.equal(isLanAddress(undefined), false);
});

test("HMAC-SHA256 session tokens & PIN lockout guard", () => {
  const secret = crypto.randomBytes(32);
  const now = Math.floor(Date.now() / 1000);
  const tok = signSessionToken(secret, now + 600);
  assert.equal(verifySessionToken(secret, tok, now), true);
  assert.equal(verifySessionToken(secret, tok, now + 1200), false);
  assert.equal(verifySessionToken(secret, tok.slice(0, -1) + (tok.endsWith("a") ? "b" : "a"), now), false);

  const guard = { failedAttempts: 0, lockedUntilMs: 0 };
  for (let i = 0; i < 5; i++) {
    const r = verifyPinWithGuard(guard, "4829", "0000", 1000 + i);
    assert.equal(r.ok, false);
  }
  const locked = verifyPinWithGuard(guard, "4829", "4829", 1010);
  assert.equal(locked.ok, false);
  assert.equal(locked.locked, true);
  const unlocked = verifyPinWithGuard(guard, "4829", "4829", 400_000);
  assert.equal(unlocked.ok, true);
});

test("Pure-TS JPEG encoder emits valid ITU-T T.81 SOI..EOI frames", () => {
  const mockState = {
    mode: "demo",
    deviceEndpoint: "http://192.168.1.93",
    nightLightOn: true,
    nightLightBrightness: 45,
    lullabyTrack: "off",
    lullabyVolume: 35,
    irMode: "auto",
    irJumperVerified: true,
    irActive: true,
    shutterClosed: false,
    tempC: 22.4,
    humidityRh: 49.0,
    ambientLux: 4.0,
    noiseDbfs: -54.0,
    activeAlertKind: "none",
    updatedAt: new Date().toISOString(),
  };
  const openJpeg = renderSimulatedNurseryFrame(mockState, 1);
  assert.equal(openJpeg[0], 0xff);
  assert.equal(openJpeg[1], 0xd8);
  assert.equal(openJpeg[openJpeg.length - 2], 0xff);
  assert.equal(openJpeg[openJpeg.length - 1], 0xd9);
  assert.ok(openJpeg.length > 1500, "JPEG frame has realistic compressed payload");

  const closedJpeg = renderSimulatedNurseryFrame({ ...mockState, shutterClosed: true }, 2);
  assert.equal(closedJpeg[0], 0xff);
  assert.equal(closedJpeg[1], 0xd8);
  assert.equal(closedJpeg[closedJpeg.length - 2], 0xff);
  assert.equal(closedJpeg[closedJpeg.length - 1], 0xd9);
});

test("Full HTTP API, SQLite persistence, privacy interlock, and live MJPEG stream", async () => {
  const { server, closeAll } = createNurseryServer({
    host: "127.0.0.1",
    port: 0,
    dbPath: ":memory:",
    lanOnly: true,
  });

  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const addr = server.address();
  const base = `http://127.0.0.1:${addr.port}`;

  try {
    // 1. Health & status
    const health = await fetch(`${base}/health`).then((r) => r.json());
    assert.equal(health.ok, true);
    assert.equal(health.zeroCloud, true);

    const status0 = await fetch(`${base}/api/status`).then((r) => r.json());
    assert.equal(status0.ok, true);
    assert.equal(status0.privacy.outboundRequests, 0);

    // 2. Telemetry query
    const tel = await fetch(`${base}/api/telemetry?range=6h`).then((r) => r.json());
    assert.equal(tel.ok, true);
    assert.ok(tel.samples.length >= 20, "seeded 6h telemetry samples present");

    // 3. Control night-light, lullaby & physical shutter privacy interlock
    const ctrl1 = await fetch(`${base}/api/control`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        nightLightOn: true,
        nightLightBrightness: 75,
        lullabyTrack: "lullaby_twinkle",
        shutterClosed: true,
      }),
    }).then((r) => r.json());
    assert.equal(ctrl1.ok, true);
    assert.equal(ctrl1.state.nightLightBrightness, 75);
    assert.equal(ctrl1.state.lullabyTrack, "lullaby_twinkle");
    assert.equal(ctrl1.state.shutterClosed, true);
    assert.equal(ctrl1.state.irActive, false, "shutter closed forces 940nm IR OFF");

    // 4. Demo cry trigger + acknowledge
    const cry = await fetch(`${base}/api/demo/trigger`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scenario: "cry" }),
    }).then((r) => r.json());
    assert.equal(cry.ok, true);
    assert.equal(cry.state.activeAlertKind, "cry");
    assert.equal(cry.event.kind, "cry");

    const ack = await fetch(`${base}/api/events/${cry.event.id}/ack`, { method: "POST" }).then((r) => r.json());
    assert.equal(ack.ok, true);

    // 5. Snapshot JPEG & MJPEG stream header check
    const snapRes = await fetch(`${base}/api/snapshot.jpg`);
    assert.equal(snapRes.headers.get("content-type"), "image/jpeg");
    const snapBuf = new Uint8Array(await snapRes.arrayBuffer());
    assert.equal(snapBuf[0], 0xff);
    assert.equal(snapBuf[1], 0xd8);

    const ac = new AbortController();
    const mjpegRes = await fetch(`${base}/api/stream.mjpeg`, { signal: ac.signal });
    assert.match(mjpegRes.headers.get("content-type") || "", /multipart\/x-mixed-replace/);
    const reader = mjpegRes.body.getReader();
    const firstChunk = await reader.read();
    assert.ok(firstChunk.value && firstChunk.value.length > 0);
    ac.abort();
  } finally {
    closeAll();
  }
});
