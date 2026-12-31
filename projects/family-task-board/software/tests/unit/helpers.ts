import { createServer, type IncomingMessage, type RequestListener } from "node:http";
import type { AddressInfo } from "node:net";
import { onTestFinished } from "vitest";
import { loadConfig } from "@/lib/config";
import { createRuntime } from "@/lib/runtime";

export function makeRuntime(
  env: Record<string, string> = {},
  now = "2026-12-31T02:00:00Z", // 上海时间 10:00
) {
  const time = { now: new Date(now) };
  const rt = createRuntime(
    loadConfig({
      DATABASE_PATH: ":memory:",
      ACCESS_PASSWORD: "correct horse",
      DEVICE_TOKEN: "device-token-0123456789",
      ...env,
    }),
    () => time.now,
  );
  onTestFinished(() => void rt.db.close());
  return { rt, time };
}

export async function listen(handler: RequestListener) {
  const server = createServer(handler);
  await new Promise<void>((r) => server.listen(0, "127.0.0.1", r));
  onTestFinished(() => {
    server.closeAllConnections();
    server.close();
  });
  return { server, url: `http://127.0.0.1:${(server.address() as AddressInfo).port}` };
}

export async function readJson(req: IncomingMessage) {
  let text = "";
  for await (const chunk of req) text += chunk;
  return JSON.parse(text);
}

export const newTask = {
  title: "倒垃圾",
  status: "todo",
  priority: "normal",
  assigneeId: null,
  dueDate: null,
} as const;
export const newMember = {
  nickname: "爸爸",
  avatar: "👨",
  color: "#3b7ea1",
  wechatOpenid: null,
};
