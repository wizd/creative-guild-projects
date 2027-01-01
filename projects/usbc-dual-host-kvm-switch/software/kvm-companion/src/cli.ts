#!/usr/bin/env node
import { KvmSimulator } from "./simulator.js";
import { startCompanionServer } from "./server.js";

function parseFlag(args: string[], flag: string, fallback: string): string {
  const idx = args.indexOf(flag);
  if (idx >= 0 && args[idx + 1]) return args[idx + 1];
  return fallback;
}

function stripFlags(args: string[]): string[] {
  const positional: string[] = [];
  for (let i = 0; i < args.length; i++) {
    if (args[i].startsWith("--")) {
      i += 1; // skip paired flag value
      continue;
    }
    positional.push(args[i]);
  }
  return positional;
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function printHelp(): void {
  console.log(`KVM-Switch 2C Companion CLI (MIT License)

Usage:
  kvm-cli serve [--port 4173] [--host 127.0.0.1]   Start WebSerial + Offline Demo UI server
  kvm-cli status [--url http://127.0.0.1:4173]     Query live status from local companion server
  kvm-cli switch <a|b|toggle> [--url ...]          Trigger safe break-before-make host switch
  kvm-cli alias <a|b> <name> [--url ...]           Update custom host alias (e.g. "MacBook 工作")
  kvm-cli cmd "<CDC command>" [--url ...]          Send raw CDC command (PING/STATUS/STATS/RESET)
  kvm-cli demo                                     Run standalone offline dual-host switching demo
  kvm-cli help                                     Show this message`);
}

export async function runCli(argv: string[]): Promise<number> {
  const [cmd = "help", ...rest] = argv;
  const baseUrl = parseFlag(rest, "--url", "http://127.0.0.1:4173");

  if (cmd === "help" || cmd === "--help" || cmd === "-h") {
    printHelp();
    return 0;
  }

  if (cmd === "serve") {
    const port = Number(parseFlag(rest, "--port", "4173"));
    const host = parseFlag(rest, "--host", "127.0.0.1");
    const srv = await startCompanionServer({ port, host });
    console.log(`KVM-Switch 2C Companion running at ${srv.url}`);
    console.log(`Press Ctrl+C to stop.`);
    await new Promise<void>((resolve) => {
      process.on("SIGINT", () => {
        void srv.close().then(resolve);
      });
      process.on("SIGTERM", () => {
        void srv.close().then(resolve);
      });
    });
    return 0;
  }

  if (cmd === "demo") {
    const sim = new KvmSimulator();
    console.log("=== KVM-Switch 2C Offline Dual-Host Safe Switching Demo ===");
    console.log("Initial:", sim.handleCdcCommand("STATUS", "cli"));
    sim.setAlias("A", "MacBook 工作");
    sim.setAlias("B", "台式游戏");
    console.log("Trigger:", sim.handleCdcCommand("SWITCH B", "cli"));
    while (sim.getStatus().state !== "IDLE") {
      const s = sim.getStatus();
      console.log(
        `  [FSM] state=${s.state.padEnd(15)} vbus=${s.signals.vbusEn ? "ON " : "OFF"} ` +
        `muxOE=${s.signals.muxOe ? "ON " : "HI-Z"} sel=HOST_${s.signals.muxSel}`
      );
      await sleep(55);
    }
    console.log("Completed:", sim.handleCdcCommand("STATUS", "cli"));
    sim.destroy();
    return 0;
  }

  if (cmd === "status") {
    const res = await fetch(`${baseUrl}/api/status`);
    const data = await res.json();
    console.log(JSON.stringify(data, null, 2));
    return res.ok ? 0 : 1;
  }

  if (cmd === "switch") {
    const target = (rest[0] ?? "toggle").toUpperCase();
    const res = await fetch(`${baseUrl}/api/switch`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ target, source: "cli" }),
    });
    const data = await res.json();
    console.log(JSON.stringify(data, null, 2));
    return res.ok ? 0 : 1;
  }

  if (cmd === "alias") {
    const pos = stripFlags(rest);
    const host = (pos[0] ?? "").toUpperCase();
    const alias = pos.slice(1).join(" ");
    const res = await fetch(`${baseUrl}/api/alias`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ host, alias }),
    });
    const data = await res.json();
    console.log(JSON.stringify(data, null, 2));
    return res.ok ? 0 : 1;
  }

  if (cmd === "cmd") {
    const command = rest[0] ?? "PING";
    const res = await fetch(`${baseUrl}/api/command`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ command }),
    });
    const data = await res.json();
    console.log(JSON.stringify(data, null, 2));
    return res.ok ? 0 : 1;
  }

  console.error(`Unknown command: ${cmd}`);
  printHelp();
  return 1;
}

const isMain = process.argv[1]?.endsWith("cli.js") || process.argv[1]?.endsWith("cli.ts");
if (isMain) {
  runCli(process.argv.slice(2)).then((code) => {
    process.exitCode = code;
  });
}
