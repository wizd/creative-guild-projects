import * as fs from "node:fs";
import * as http from "node:http";
import * as path from "node:path";
import { fileURLToPath, URL } from "node:url";
import { HostId, SwitchLogEntry } from "./protocol.js";
import { KvmSimulator } from "./simulator.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

const MIME_TYPES: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".glb": "model/gltf-binary",
};

function readJsonBody(req: http.IncomingMessage): Promise<Record<string, unknown>> {
  return new Promise((resolve, reject) => {
    const chunks: Uint8Array[] = [];
    let size = 0;
    req.on("data", (c) => {
      size += c.length;
      if (size > 32768) {
        reject(new Error("Payload too large"));
        return;
      }
      chunks.push(c);
    });
    req.on("end", () => {
      const text = Buffer.concat(chunks).toString("utf-8").trim();
      if (!text) {
        resolve({});
        return;
      }
      try {
        resolve(JSON.parse(text) as Record<string, unknown>);
      } catch (err) {
        reject(err);
      }
    });
    req.on("error", reject);
  });
}

function sendJson(res: http.ServerResponse, code: number, payload: unknown): void {
  const body = JSON.stringify(payload);
  res.writeHead(code, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
  });
  res.end(body);
}

export interface CompanionServer {
  server: http.Server;
  simulator: KvmSimulator;
  url: string;
  close(): Promise<void>;
}

export async function startCompanionServer(opts: {
  port?: number;
  host?: string;
  simulator?: KvmSimulator;
} = {}): Promise<CompanionServer> {
  const port = opts.port ?? 4173;
  const host = opts.host ?? "127.0.0.1";
  const simulator = opts.simulator ?? new KvmSimulator();

  // Locate static public dir (works both from dist/src and src)
  const candidatePublic = [
    path.join(__dirname, "public"),
    path.resolve(__dirname, "../../src/public"),
  ];
  const publicDir = candidatePublic.find((d) => fs.existsSync(path.join(d, "index.html"))) ?? candidatePublic[0];

  // Locate enclosure GLB for optional 3D preview download
  const candidateGlb = [
    path.resolve(__dirname, "../../../../enclosure/kvm_switch_2c_assembly.glb"),
    path.resolve(__dirname, "../../../enclosure/kvm_switch_2c_assembly.glb"),
  ];
  const glbPath = candidateGlb.find((p) => fs.existsSync(p)) ?? "";

  const sseClients = new Set<http.ServerResponse>();
  const unsub = simulator.onChange((status) => {
    const frame = `data: ${JSON.stringify(status)}\n\n`;
    for (const client of sseClients) {
      client.write(frame);
    }
  });

  const server = http.createServer(async (req, res) => {
    const method = req.method ?? "GET";
    const parsed = new URL(req.url ?? "/", `http://${host}`);
    const pathname = parsed.pathname;

    try {
      // --- API Endpoints ---
      if (pathname === "/api/health" && method === "GET") {
        sendJson(res, 200, { ok: true, service: "kvm-switch-2c-companion", state: simulator.getStatus().state });
        return;
      }

      if (pathname === "/api/status" && method === "GET") {
        sendJson(res, 200, simulator.getStatus());
        return;
      }

      if (pathname === "/api/events" && method === "GET") {
        res.writeHead(200, {
          "Content-Type": "text/event-stream; charset=utf-8",
          "Cache-Control": "no-cache",
          Connection: "keep-alive",
        });
        res.write(`data: ${JSON.stringify(simulator.getStatus())}\n\n`);
        sseClients.add(res);
        req.on("close", () => {
          sseClients.delete(res);
        });
        return;
      }

      if (pathname === "/api/switch" && method === "POST") {
        const body = await readJsonBody(req);
        const rawTarget = String(body.target ?? "TOGGLE").toUpperCase();
        const source = (String(body.source ?? "ui") as SwitchLogEntry["source"]);
        if (rawTarget !== "A" && rawTarget !== "B" && rawTarget !== "TOGGLE") {
          sendJson(res, 400, { ok: false, error: "target must be A, B, or TOGGLE" });
          return;
        }
        const result = simulator.requestSwitch(rawTarget as HostId | "TOGGLE", source);
        sendJson(res, result.ok ? 200 : 409, { ...result, status: simulator.getStatus() });
        return;
      }

      if (pathname === "/api/alias" && method === "POST") {
        const body = await readJsonBody(req);
        const h = String(body.host ?? "").toUpperCase();
        const name = String(body.alias ?? "");
        if (h !== "A" && h !== "B") {
          sendJson(res, 400, { ok: false, error: "host must be A or B" });
          return;
        }
        const result = simulator.setAlias(h, name);
        if (!result.ok) {
          sendJson(res, 400, { ok: false, error: "invalid alias" });
          return;
        }
        sendJson(res, 200, { ok: true, alias: result.alias, status: simulator.getStatus() });
        return;
      }

      if (pathname === "/api/timing" && method === "POST") {
        const body = await readJsonBody(req);
        const ok = simulator.setTiming({
          vbusOffMs: Number(body.vbusOffMs),
          dischargeMs: Number(body.dischargeMs),
          settleMs: Number(body.settleMs),
          reenumMs: Number(body.reenumMs),
        });
        if (!ok) {
          sendJson(res, 400, { ok: false, error: "timing values must be integers between 20 and 500 ms" });
          return;
        }
        sendJson(res, 200, { ok: true, status: simulator.getStatus() });
        return;
      }

      if (pathname === "/api/command" && method === "POST") {
        const body = await readJsonBody(req);
        const command = String(body.command ?? "");
        const response = simulator.handleCdcCommand(command, "serial");
        sendJson(res, 200, { ok: response.startsWith("OK"), response, status: simulator.getStatus() });
        return;
      }

      if (pathname === "/api/fault" && method === "POST") {
        simulator.triggerOvercurrentFault();
        sendJson(res, 200, { ok: true, status: simulator.getStatus() });
        return;
      }

      if (pathname === "/api/reset" && method === "POST") {
        simulator.resetFault();
        sendJson(res, 200, { ok: true, status: simulator.getStatus() });
        return;
      }

      if (pathname === "/model.glb" && method === "GET" && glbPath && fs.existsSync(glbPath)) {
        res.writeHead(200, { "Content-Type": MIME_TYPES[".glb"] });
        res.end(fs.readFileSync(glbPath));
        return;
      }

      // --- Static Web Assets ---
      if (method === "GET") {
        const rel = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
        const safePath = path.resolve(publicDir, rel);
        if (safePath.startsWith(publicDir) && fs.existsSync(safePath)) {
          const ext = path.extname(safePath);
          res.writeHead(200, { "Content-Type": MIME_TYPES[ext] ?? "application/octet-stream" });
          res.end(fs.readFileSync(safePath));
          return;
        }
      }

      sendJson(res, 404, { ok: false, error: "Not found" });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Internal server error";
      sendJson(res, 500, { ok: false, error: msg });
    }
  });

  await new Promise<void>((resolve) => {
    server.listen(port, host, () => resolve());
  });

  const addr = server.address();
  const actualPort = typeof addr === "object" && addr ? addr.port : port;
  const url = `http://${host}:${actualPort}`;

  return {
    server,
    simulator,
    url,
    async close(): Promise<void> {
      unsub();
      for (const client of sseClients) {
        client.end();
      }
      sseClients.clear();
      simulator.destroy();
      await new Promise<void>((resolve) => server.close(() => resolve()));
    },
  };
}
