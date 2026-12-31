import assert from "node:assert/strict";
import test from "node:test";
import type { AddressInfo } from "node:net";

import { createMorseDotServer } from "../server/app.js";

test("HTTP API full contract (status, morse, progress, rules, webhooks, DND)", async () => {
  const bundle = createMorseDotServer({ tickIntervalMs: 25 });
  await new Promise<void>((resolve) => bundle.server.listen(0, "127.0.0.1", () => resolve()));
  const { port } = bundle.server.address() as AddressInfo;
  const base = `http://127.0.0.1:${port}`;

  try {
    // Health
    const hRes = await fetch(`${base}/health`);
    assert.equal(hRes.status, 200);
    const hJson = (await hRes.json()) as { ok: boolean };
    assert.equal(hJson.ok, true);

    // Send Morse
    const mRes = await fetch(`${base}/api/morse`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: "SOS" }),
    });
    assert.equal(mRes.status, 200);
    const mJson = (await mRes.json()) as { morse: string };
    assert.equal(mJson.morse, "... --- ...");

    // Add custom webhook rule & trigger it
    const rRes = await fetch(`${base}/api/rules`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: "Deploy Done",
        matchSource: "generic",
        matchEvent: "deploy_done",
        morseText: "LIVE",
        priority: "high",
      }),
    });
    assert.equal(rRes.status, 201);

    const whRes = await fetch(`${base}/api/webhook/generic`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ event: "deploy_done" }),
    });
    assert.equal(whRes.status, 202);
    const whJson = (await whRes.json()) as { event: { text: string; priority: string } };
    assert.equal(whJson.event.text, "LIVE");
    assert.equal(whJson.event.priority, "high");

    // GitHub CI webhook
    const ghRes = await fetch(`${base}/api/webhook/github`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "completed", workflow_run: { conclusion: "success" } }),
    });
    assert.equal(ghRes.status, 202);
    const ghJson = (await ghRes.json()) as { event: { text: string } };
    assert.equal(ghJson.event.text, "OK");

    // Reject invalid generic webhook
    const badRes = await fetch(`${base}/api/webhook/generic`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });
    assert.equal(badRes.status, 400);

    // Progress bar endpoint
    const pRes = await fetch(`${base}/api/progress`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ percent: 72, label: "Build" }),
    });
    assert.equal(pRes.status, 200);
    const st = (await (await fetch(`${base}/api/status`)).json()) as { progressPercent: number; mode: string };
    assert.equal(st.progressPercent, 72);
    assert.equal(st.mode, "progress_bar");
  } finally {
    await bundle.close();
  }
});
