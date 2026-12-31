import type { IncomingMessage } from "node:http";
import type { Duplex } from "node:stream";
import { WebSocket, WebSocketServer } from "ws";
import { z } from "zod";
import { sameOrigin } from "./auth";
import { isAppError } from "./errors";
import type { Runtime } from "./runtime";
import { STATUSES, type ServerMessage } from "./types";

const HEARTBEAT_MS = 30_000;

const clientMessage = z.discriminatedUnion("t", [
  z.object({
    t: z.literal("task.setStatus"),
    ref: z.number().int(),
    id: z.number().int().positive(),
    status: z.enum(STATUSES),
  }),
  z.object({ t: z.literal("sync") }),
]);

function reject(socket: Duplex, status: string) {
  socket.end(`HTTP/1.1 ${status}\r\nConnection: close\r\nContent-Length: 0\r\n\r\n`);
}

export function createBoardSocket(rt: Runtime, heartbeatMs = HEARTBEAT_MS) {
  const wss = new WebSocketServer({ noServer: true, maxPayload: 4096 });
  const alive = new WeakSet<WebSocket>();

  const send = (ws: WebSocket, msg: ServerMessage) => {
    if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(msg));
  };

  const unsubscribe = rt.subscribe((event) => {
    const text = JSON.stringify(event);
    for (const ws of wss.clients) {
      if (ws.readyState === WebSocket.OPEN) ws.send(text);
    }
  });

  const heartbeat = setInterval(() => {
    for (const ws of wss.clients) {
      if (!alive.has(ws)) {
        ws.terminate();
        continue;
      }
      alive.delete(ws);
      ws.ping();
    }
  }, heartbeatMs);

  wss.on("connection", (ws: WebSocket, req: IncomingMessage) => {
    const client =
      new URL(req.url!, "http://x").searchParams.get("client") === "device"
        ? "device"
        : "browser";
    alive.add(ws);
    ws.on("pong", () => alive.add(ws));
    ws.on("error", (err) => console.warn(`[ws] ${err.message}`));
    ws.on("message", (data) => {
      let msg: z.infer<typeof clientMessage>;
      try {
        msg = clientMessage.parse(JSON.parse(data.toString()));
      } catch {
        ws.close(1007, "bad message");
        return;
      }
      if (msg.t === "sync") return send(ws, rt.snapshot(client));
      try {
        rt.board.updateTask(msg.id, { status: msg.status });
        send(ws, { t: "ack", ref: msg.ref, ok: true });
      } catch (err) {
        if (!isAppError(err)) console.error("[ws]", err);
        const error = isAppError(err) ? err.message : "服务器内部错误";
        send(ws, { t: "ack", ref: msg.ref, ok: false, error });
      }
    });
    send(ws, rt.snapshot(client));
  });

  return {
    handleUpgrade(req: IncomingMessage, socket: Duplex, head: Buffer) {
      if (!sameOrigin(req.headers.origin, req.headers.host)) {
        return reject(socket, "403 Forbidden");
      }
      if (!rt.auth.identify(req.headers)) return reject(socket, "401 Unauthorized");
      wss.handleUpgrade(req, socket, head, (ws) => wss.emit("connection", ws, req));
    },
    close() {
      clearInterval(heartbeat);
      unsubscribe();
      for (const ws of wss.clients) ws.close(1001, "server shutdown");
      wss.close();
    },
  };
}
