import type { AddressInfo } from "node:net";
import { expect, onTestFinished, test } from "vitest";
import { WebSocket } from "ws";
import { createBoardSocket } from "@/lib/ws";
import { listen, makeRuntime, newTask } from "./helpers";

const DEVICE = { authorization: "Bearer device-token-0123456789" };

async function serve(heartbeatMs?: number) {
  const { rt } = makeRuntime();
  const { server } = await listen((_, res) => res.end());
  const socket = createBoardSocket(rt, heartbeatMs);
  server.on("upgrade", socket.handleUpgrade);
  onTestFinished(() => socket.close());
  const { port } = server.address() as AddressInfo;
  return { rt, url: `ws://127.0.0.1:${port}/ws` };
}

function open(url: string, options: object = { headers: DEVICE }) {
  const ws = new WebSocket(url, options);
  const inbox: any[] = [];
  const waiting: ((m: any) => void)[] = [];
  ws.on("message", (d) => {
    const m = JSON.parse(d.toString());
    const w = waiting.shift();
    if (w) w(m);
    else inbox.push(m);
  });
  onTestFinished(() => ws.terminate());
  const next = () =>
    inbox.length ? Promise.resolve(inbox.shift()) : new Promise<any>((r) => waiting.push(r));
  return { ws, next, send: (m: unknown) => ws.send(JSON.stringify(m)) };
}

const refusal = (url: string, options: object) =>
  new Promise<number>((resolve) => {
    const ws = new WebSocket(url, options);
    ws.on("unexpected-response", (_, res) => {
      resolve(res.statusCode!);
      ws.terminate();
    });
    ws.on("error", () => {});
  });

test("连上先收到快照，之后变更推给所有人", async () => {
  const { rt, url } = await serve();
  const a = open(`${url}?client=device`);
  const b = open(url);
  expect(await a.next()).toMatchObject({ t: "snapshot", v: 1, rev: 0, tz: 480, tasks: [] });
  await b.next();
  rt.board.createTask(newTask);
  for (const c of [a, b]) {
    expect(await c.next()).toMatchObject({ t: "task.upsert", rev: 1, task: { title: "倒垃圾" } });
  }
});

test("设备标记完成：先广播再应答，并已写库", async () => {
  const { rt, url } = await serve();
  const { id } = rt.board.createTask(newTask);
  const c = open(url);
  await c.next();
  c.send({ t: "task.setStatus", ref: 7, id, status: "done" });
  expect(await c.next()).toMatchObject({ t: "task.upsert", task: { id, status: "done" } });
  expect(await c.next()).toEqual({ t: "ack", ref: 7, ok: true });
  expect(rt.board.getTask(id).status).toBe("done");

  c.send({ t: "task.setStatus", ref: 8, id: 999, status: "done" });
  expect(await c.next()).toEqual({ t: "ack", ref: 8, ok: false, error: "任务不存在" });
  c.send({ t: "sync" });
  expect(await c.next()).toMatchObject({ t: "snapshot", rev: 2 });
});

test("拒绝无凭据、错误令牌和跨站页面", async () => {
  const { url } = await serve();
  expect(await refusal(url, {})).toBe(401);
  expect(await refusal(url, { headers: { authorization: "Bearer x" } })).toBe(401);
  expect(await refusal(url, { headers: DEVICE, origin: "http://evil.example" })).toBe(403);
});

test("格式不对的消息直接断开", async () => {
  const { url } = await serve();
  const c = open(url);
  await c.next();
  const closed = new Promise((r) => c.ws.on("close", r));
  c.ws.send("not json");
  expect(await closed).toBe(1007);
});

test("不回 pong 的连接会被清掉，正常的保留", async () => {
  const { url } = await serve(500);
  const dead = open(url, { headers: DEVICE, autoPong: false });
  const ok = open(url);
  await Promise.all([dead.next(), ok.next()]);
  await new Promise((r) => dead.ws.on("close", r));
  await new Promise((r) => setTimeout(r, 1500));
  expect(ok.ws.readyState).toBe(WebSocket.OPEN);
});
