import * as fs from "fs";
import * as http from "http";
import * as path from "path";
import { decodeI2c } from "./decoders/i2c";
import { decodeSpi } from "./decoders/spi";
import { decodeUartPair } from "./decoders/uart";
import { DecodedEvent } from "./decoders/types";
import { DEFAULT_CHANNEL_NAMES, exportSigrokSr, exportVcd } from "./exporters";
import {
  APWF_FLAG_SIMULATOR,
  APWF_FLAG_TRIGGERED,
  packApwfFrame,
} from "./protocol";
import {
  CaptureRequest,
  CaptureResult,
  generateSimulatedCapture,
  handleSimulatorUartCommand,
  SimScenario,
  TriggerEdge,
} from "./sim-engine";
import { attachWebSocketServer, setWsHandlers, WsClient } from "./ws-server";

const MIME: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
};

export interface WorkbenchState {
  mode: "simulator" | "hardware";
  probeMode: "logic_analyzer" | "swd_jtag";
  deviceHost: string;
  capture: CaptureResult;
  decoded: {
    i2c: DecodedEvent[];
    uart: DecodedEvent[];
    spi: DecodedEvent[];
  };
}

function decodeAll(capture: CaptureResult) {
  return {
    i2c: decodeI2c(capture.samples, capture.sampleRateHz, { sdaCh: 0, sclCh: 1 }),
    uart: decodeUartPair(capture.samples, capture.sampleRateHz, capture.uartBaud, 2, 3),
    spi: decodeSpi(capture.samples, capture.sampleRateHz, {
      csCh: 4,
      sclkCh: 5,
      mosiCh: 6,
      misoCh: 7,
      cpol: 0,
      cpha: 0,
    }),
  };
}

export function createAirProbeServer(publicDir?: string) {
  const staticRoot = publicDir || path.resolve(__dirname, "..", "public");
  const initialCapture = generateSimulatedCapture({ scenario: "mixed" });

  const state: WorkbenchState = {
    mode: process.env.AIRPROBE_MODE === "hardware" ? "hardware" : "simulator",
    probeMode: "logic_analyzer",
    deviceHost: process.env.AIRPROBE_DEVICE_HOST || "airprobe.local",
    capture: initialCapture,
    decoded: decodeAll(initialCapture),
  };

  const clients = new Set<WsClient>();

  function broadcastCapture(cap: CaptureResult): void {
    state.capture = cap;
    state.decoded = decodeAll(cap);
    const flags =
      (cap.triggered ? APWF_FLAG_TRIGGERED : 0) |
      (state.mode === "simulator" ? APWF_FLAG_SIMULATOR : 0);
    const binFrame = packApwfFrame(
      {
        channelMask: 0xff,
        flags,
        sampleRateHz: cap.sampleRateHz,
        triggerIndex: cap.triggerIndex,
        vrefMv: cap.vrefMv,
      },
      cap.samples,
      true
    );

    const metaMsg = JSON.stringify({
      type: "capture_meta",
      mode: state.mode,
      probeMode: state.probeMode,
      scenario: cap.scenario,
      sampleRateHz: cap.sampleRateHz,
      sampleCount: cap.samples.length,
      triggerIndex: cap.triggerIndex,
      triggered: cap.triggered,
      vrefMv: cap.vrefMv,
      uartBaud: cap.uartBaud,
      decoded: state.decoded,
      serialLines: cap.serialTranscript,
      frameBytes: binFrame.length,
    });

    for (const c of clients) {
      if (!c.closed) {
        c.sendText(metaMsg);
        c.sendBinary(binFrame);
      }
    }
  }

  const server = http.createServer((req, res) => {
    const url = new URL(req.url || "/", "http://127.0.0.1");

    if (url.pathname === "/health") {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ ok: true, service: "airprobe-ui", version: "2.0.0", mode: state.mode }));
      return;
    }

    if (url.pathname === "/api/status") {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(
        JSON.stringify({
          version: "2.0.0",
          mode: state.mode,
          probeMode: state.probeMode,
          deviceHost: state.deviceHost,
          vrefMv: state.capture.vrefMv,
          sampleRateHz: state.capture.sampleRateHz,
          sampleCount: state.capture.samples.length,
          scenario: state.capture.scenario,
          counts: {
            i2c: state.decoded.i2c.length,
            uart: state.decoded.uart.length,
            spi: state.decoded.spi.length,
          },
          ports: { openocd: 3333, cmsisDap: 3334, uart0: 4001, uart1: 4002 },
        })
      );
      return;
    }

    if (url.pathname === "/api/decoders") {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify(state.decoded));
      return;
    }

    if (url.pathname === "/api/capture" && req.method === "POST") {
      let body = "";
      req.on("data", (c) => {
        body += c;
      });
      req.on("end", () => {
        try {
          const parsed = body ? (JSON.parse(body) as Partial<CaptureRequest>) : {};
          const cap = generateSimulatedCapture(parsed);
          broadcastCapture(cap);
          res.writeHead(200, { "Content-Type": "application/json" });
          res.end(
            JSON.stringify({
              ok: true,
              sampleCount: cap.samples.length,
              triggerIndex: cap.triggerIndex,
              vrefMv: cap.vrefMv,
              decodedCounts: {
                i2c: state.decoded.i2c.length,
                uart: state.decoded.uart.length,
                spi: state.decoded.spi.length,
              },
            })
          );
        } catch (err) {
          res.writeHead(400, { "Content-Type": "application/json" });
          res.end(JSON.stringify({ ok: false, error: (err as Error).message }));
        }
      });
      return;
    }

    if (url.pathname === "/api/export/vcd") {
      const vcd = exportVcd(state.capture.samples, state.capture.sampleRateHz, DEFAULT_CHANNEL_NAMES);
      res.writeHead(200, {
        "Content-Type": "text/plain; charset=utf-8",
        "Content-Disposition": `attachment; filename="airprobe_${state.capture.scenario}.vcd"`,
      });
      res.end(vcd);
      return;
    }

    if (url.pathname === "/api/export/sr") {
      const sr = exportSigrokSr(state.capture.samples, state.capture.sampleRateHz, DEFAULT_CHANNEL_NAMES);
      res.writeHead(200, {
        "Content-Type": "application/zip",
        "Content-Disposition": `attachment; filename="airprobe_${state.capture.scenario}.sr"`,
      });
      res.end(sr);
      return;
    }

    // Serve static files from publicDir
    let relPath = url.pathname === "/" ? "/index.html" : url.pathname;
    const safePath = path.normalize(relPath).replace(/^(\.\.[/\\])+/, "");
    const fullPath = path.join(staticRoot, safePath);
    if (!fullPath.startsWith(staticRoot) || !fs.existsSync(fullPath) || fs.statSync(fullPath).isDirectory()) {
      res.writeHead(404, { "Content-Type": "text/plain" });
      res.end("Not Found");
      return;
    }
    const ext = path.extname(fullPath);
    res.writeHead(200, { "Content-Type": MIME[ext] || "application/octet-stream" });
    fs.createReadStream(fullPath).pipe(res);
  });

  attachWebSocketServer(server, "/ws", (client) => {
    clients.add(client);
    // Immediately push current state + binary APWF waveform on connect
    const flags =
      (state.capture.triggered ? APWF_FLAG_TRIGGERED : 0) |
      (state.mode === "simulator" ? APWF_FLAG_SIMULATOR : 0);
    const binFrame = packApwfFrame(
      {
        channelMask: 0xff,
        flags,
        sampleRateHz: state.capture.sampleRateHz,
        triggerIndex: state.capture.triggerIndex,
        vrefMv: state.capture.vrefMv,
      },
      state.capture.samples,
      true
    );
    client.sendJson({
      type: "capture_meta",
      mode: state.mode,
      probeMode: state.probeMode,
      scenario: state.capture.scenario,
      sampleRateHz: state.capture.sampleRateHz,
      sampleCount: state.capture.samples.length,
      triggerIndex: state.capture.triggerIndex,
      triggered: state.capture.triggered,
      vrefMv: state.capture.vrefMv,
      uartBaud: state.capture.uartBaud,
      decoded: state.decoded,
      serialLines: state.capture.serialTranscript,
      frameBytes: binFrame.length,
    });
    client.sendBinary(binFrame);

    setWsHandlers(
      client,
      (data, isBinary) => {
        if (isBinary) return;
        try {
          const msg = JSON.parse(data.toString("utf8")) as Record<string, unknown>;
          if (msg.type === "capture") {
            const cap = generateSimulatedCapture({
              scenario: (msg.scenario as SimScenario) || "mixed",
              sampleRateHz: Number(msg.sampleRateHz) || 4_000_000,
              depth: Number(msg.depth) || 8192,
              triggerChannel: Number(msg.triggerChannel ?? 0),
              triggerEdge: (msg.triggerEdge as TriggerEdge) || "falling",
              vrefMv: Number(msg.vrefMv) || 3310,
              uartBaud: Number(msg.uartBaud) || 115200,
            });
            broadcastCapture(cap);
          } else if (msg.type === "uart_tx") {
            const text = String(msg.text || "");
            const reply = handleSimulatorUartCommand(text, state.capture.vrefMv);
            const ts = new Date().toISOString().slice(11, 23);
            client.sendJson({
              type: "uart_rx",
              lines: [`[${ts}] TX> ${text.trim()}`, ...(reply ? [`[${ts}] RX< ${reply}`] : [])],
            });
          } else if (msg.type === "set_probe_mode") {
            const next = msg.probeMode === "swd_jtag" ? "swd_jtag" : "logic_analyzer";
            state.probeMode = next;
            for (const c of clients) {
              if (!c.closed) {
                c.sendJson({ type: "probe_mode", probeMode: state.probeMode });
              }
            }
          }
        } catch {
          // Ignore malformed JSON frames cleanly
        }
      },
      () => {
        clients.delete(client);
      }
    );
  });

  return { server, state };
}

if (require.main === module) {
  const port = Number(process.env.PORT || 8080);
  const host = process.env.HOST || "127.0.0.1";
  const { server } = createAirProbeServer();
  server.listen(port, host, () => {
    console.log(`AirProbe Workbench listening on http://${host}:${port} (WS: /ws)`);
  });
}
