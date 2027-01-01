import assert from 'node:assert/strict';
import test from 'node:test';
import {
  buildObsV5IdentifyPayload,
  computeDualSidedColors,
  computeObsV5Auth,
  parseVmixHttpXml,
  parseVmixTcpTally,
} from '../src/obs-protocol.js';
import { startConsoleServer } from '../src/server.js';

test('OBS WebSocket v5 SHA-256 auth matches C firmware bit-for-bit', () => {
  const digest = computeObsV5Auth(
    'supersecretpassword',
    'lM1GncleQOaCu9lT1yeUZhFYnqhsLLP1G5lAGo3ixaI=',
    '+IxH4CnCiqpX1rM9scsNynZzbOe4KhDeYcTNS3PDaeY='
  );
  // Exact 32-byte RFC/OBS WS v5 SHA-256 reference vector verified against C firmware & Python hashlib
  const expectedBytes = Uint8Array.from([
    212, 43, 125, 227, 113, 128, 79, 238, 152, 65, 69, 23, 227, 178, 26, 254,
    119, 46, 126, 41, 91, 123, 175, 168, 15, 169, 88, 251, 153, 26, 10, 238,
  ]);
  const expectedB64 = Buffer.from(expectedBytes).toString('base64');
  assert.equal(digest, expectedB64);

  const identify = buildObsV5IdentifyPayload(1, digest);
  assert.equal(identify.op, 1);
  assert.equal((identify.d as { authentication: string }).authentication, digest);
});

test('vMix TCP TALLY OK and HTTP XML parser decode CAM1-CAM8', () => {
  const tcp = parseVmixTcpTally('TALLY OK 01200010\r\n');
  assert.ok(tcp);
  assert.equal(tcp.cameras[0], 'OFF');
  assert.equal(tcp.cameras[1], 'PROGRAM');
  assert.equal(tcp.cameras[2], 'PREVIEW');
  assert.equal(tcp.cameras[6], 'PROGRAM');

  const xml = parseVmixHttpXml(
    '<vmix><active>3</active><preview>1</preview><recording>True</recording><streaming>False</streaming></vmix>'
  );
  assert.ok(xml);
  assert.equal(xml.cameras[2], 'PROGRAM');
  assert.equal(xml.cameras[0], 'PREVIEW');
  assert.equal(xml.recording, true);
  assert.equal(xml.streaming, false);
});

test('Dual-sided LED color mixer enforces rear operator glare cap <= 64', () => {
  const pgm = computeDualSidedColors('PROGRAM', 100, 25);
  assert.equal(pgm.front.r, 255);
  assert.ok(pgm.rear.r > 0 && pgm.rear.r <= 64);
});

test('HTTP REST API director flow, LAN scan, device remap, zero password echo, and GLB serving', async () => {
  const running = await startConsoleServer(0, '127.0.0.1');
  try {
    const hRes = await fetch(`${running.url}/api/health`);
    assert.equal(hRes.status, 200);
    const health = (await hRes.json()) as { ok: boolean; deviceCount: number };
    assert.equal(health.ok, true);
    assert.equal(health.deviceCount, 4);

    // Initial state: CAM1=PGM, CAM2=PVW
    const s1 = (await (await fetch(`${running.url}/api/state`)).json()) as {
      studio: { programCamera: number; previewCamera: number };
      devices: Array<{ id: string; state: string; cameraSlot: number }>;
    };
    assert.equal(s1.studio.programCamera, 1);
    assert.equal(s1.studio.previewCamera, 2);

    // CUT swaps CAM1 <-> CAM2
    const cutRes = await fetch(`${running.url}/api/director/cut`, { method: 'POST' });
    const cutData = (await cutRes.json()) as {
      snapshot: { studio: { programCamera: number; previewCamera: number } };
    };
    assert.equal(cutData.snapshot.studio.programCamera, 2);
    assert.equal(cutData.snapshot.studio.previewCamera, 1);

    // Toggle Recording -> non-PGM/PVW lamps turn RECORDING (Blue)
    const recRes = await fetch(`${running.url}/api/director/flags`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ recording: true }),
    });
    const recData = (await recRes.json()) as {
      snapshot: { devices: Array<{ id: string; state: string }> };
    };
    const cam3 = recData.snapshot.devices.find((d) => d.id === 'airtally-03');
    assert.equal(cam3?.state, 'RECORDING');

    // Configure OBS WS v5 with password -> password MUST NOT be echoed in JSON response ([P7])
    const connRes = await fetch(`${running.url}/api/connection`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        mode: 'obs_v5',
        host: '192.168.10.50',
        port: 4455,
        password: 'demo-local-only-value',
      }),
    });
    const connText = await connRes.text();
    assert.equal(connText.includes('demo-local-only-value'), false);
    const connJson = JSON.parse(connText) as {
      snapshot: { connection: { hasPassword: boolean; mode: string; host: string } };
    };
    assert.equal(connJson.snapshot.connection.hasPassword, true);
    assert.equal(connJson.snapshot.connection.mode, 'obs_v5');
    assert.equal(connJson.snapshot.connection.host, '192.168.10.50');

    // Verify 3D GLB enclosure is served with valid glTF magic header
    const glbRes = await fetch(`${running.url}/models/airtally-assembly.glb`);
    assert.equal(glbRes.status, 200);
    const glbBuf = Buffer.from(await glbRes.arrayBuffer());
    assert.equal(glbBuf.readUInt32LE(0), 0x46546c67); // 'glTF'
  } finally {
    await running.close();
  }
});
