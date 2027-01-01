import test from "node:test";
import assert from "node:assert/strict";
import { encodeCommand, parseCdcResponse, sanitizeAlias, validateTiming } from "../src/protocol.js";
import { KvmSimulator } from "../src/simulator.js";
import { startCompanionServer } from "../src/server.js";
import { runCli } from "../src/cli.js";

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

test("protocol helpers sanitize aliases, validate timing, and parse CDC responses", () => {
  assert.equal(sanitizeAlias('MacBook "工作"\\\n'), "MacBook 工作");
  assert.equal(sanitizeAlias("   "), "");
  assert.equal(validateTiming({ vbusOffMs: 80, dischargeMs: 120, settleMs: 40, reenumMs: 60 }), true);
  assert.equal(validateTiming({ vbusOffMs: 10, dischargeMs: 120, settleMs: 40, reenumMs: 60 }), false);
  assert.equal(encodeCommand("STATUS"), "STATUS\n");

  const parsed = parseCdcResponse('OK {"host":"B","switches":3}');
  assert.equal(parsed.ok, true);
  assert.equal(parsed.json?.host, "B");
  assert.equal(parsed.json?.switches, 3);

  const err = parseCdcResponse("ERR BUSY");
  assert.equal(err.ok, false);
  assert.equal(err.payload, "BUSY");
});

test("offline simulator executes break-before-make sequence and overcurrent protection", async () => {
  const sim = new KvmSimulator();
  // Speed up timing for deterministic unit test (minimum valid 20ms each = 80ms total)
  assert.equal(sim.setTiming({ vbusOffMs: 20, dischargeMs: 20, settleMs: 20, reenumMs: 20 }), true);

  assert.equal(sim.handleCdcCommand("PING"), "OK PONG");
  assert.equal(sim.handleCdcCommand("ALIAS A Studio Mac"), "OK ALIAS A Studio Mac");
  assert.equal(sim.handleCdcCommand("ALIAS B Gaming PC"), "OK ALIAS B Gaming PC");

  const sw = sim.requestSwitch("B", "cli");
  assert.equal(sw.ok, true);
  assert.equal(sim.getStatus().state, "DISCONNECT_VBUS");
  assert.equal(sim.getStatus().signals.vbusEn, false);

  // Busy rejection while switching
  assert.equal(sim.requestSwitch("A", "cli").ok, false);

  await sleep(160);
  const done = sim.getStatus();
  assert.equal(done.state, "IDLE");
  assert.equal(done.host, "B");
  assert.equal(done.switches, 1);
  assert.equal(done.toB, 1);
  assert.equal(done.signals.vbusEn, true);
  assert.equal(done.signals.muxOe, true);

  // Fault injection and recovery
  sim.triggerOvercurrentFault();
  assert.equal(sim.getStatus().state, "FAULT");
  assert.equal(sim.getStatus().fault, true);
  assert.equal(sim.requestSwitch("A").ok, false);

  assert.equal(sim.handleCdcCommand("RESET"), "OK RESET");
  assert.equal(sim.getStatus().state, "IDLE");
  assert.equal(sim.getStatus().fault, false);

  sim.destroy();
});

test("HTTP server REST API and Node CLI interoperate end-to-end", async () => {
  const srv = await startCompanionServer({ port: 0, host: "127.0.0.1" });
  try {
    srv.simulator.setTiming({ vbusOffMs: 20, dischargeMs: 20, settleMs: 20, reenumMs: 20 });

    const health = await fetch(`${srv.url}/api/health`).then((r) => r.json()) as { ok: boolean };
    assert.equal(health.ok, true);

    const aliasCode = await runCli(["alias", "A", "MacBook Pro", "--url", srv.url]);
    assert.equal(aliasCode, 0);

    const swCode = await runCli(["switch", "b", "--url", srv.url]);
    assert.equal(swCode, 0);
    await sleep(150);

    const status = await fetch(`${srv.url}/api/status`).then((r) => r.json()) as {
      host: string;
      aliasA: string;
      switches: number;
    };
    assert.equal(status.host, "B");
    assert.equal(status.aliasA, "MacBook Pro");
    assert.equal(status.switches, 1);

    const demoCode = await runCli(["demo"]);
    assert.equal(demoCode, 0);
  } finally {
    await srv.close();
  }
});
