// 起一个生产构建的服务器，天气和微信指向本地假服务
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import path from "node:path";

export const PASSWORD = "e2e-password";
export const DEVICE_TOKEN = "e2e-device-token-0123";

const listen = (server) =>
  new Promise((r) => server.listen(0, "127.0.0.1", () => r(server.address().port)));

function weatherReply(url) {
  const now = Math.floor(Date.now() / 1000);
  const ids = [802, 500, 500, 804, 800, 601];
  if (url.includes("/weather")) {
    return {
      name: "Shanghai", timezone: 28800,
      main: { temp: 6.4, feels_like: 3.6, humidity: 58 },
      wind: { speed: 3.2 }, weather: [{ id: 802, description: "多云" }],
    };
  }
  return {
    list: Array.from({ length: 40 }, (_, i) => {
      const day = Math.floor(i / 8);
      return {
        dt: now + i * 10800, pop: ids[day] === 500 ? 0.6 : 0.1,
        main: { temp_min: 3 + day, temp_max: 7 + day + (i % 3) },
        weather: [{ id: ids[day], description: "" }],
      };
    }),
  };
}

export async function startStack({ port, host = "127.0.0.1" } = {}) {
  const wechat = [];
  const fake = createServer(async (req, res) => {
    let text = "";
    for await (const c of req) text += c;
    res.setHeader("content-type", "application/json");
    if (req.url.startsWith("/data/2.5/")) return res.end(JSON.stringify(weatherReply(req.url)));
    if (req.url === "/cgi-bin/stable_token") {
      return res.end(JSON.stringify({ access_token: "T", expires_in: 7200 }));
    }
    wechat.push(JSON.parse(text));
    res.end(JSON.stringify({ errcode: 0, errmsg: "ok" }));
  });
  const fakeUrl = `http://127.0.0.1:${await listen(fake)}`;

  if (!port) {
    const probe = createServer();
    port = await listen(probe);
    await new Promise((r) => probe.close(r));
  }
  const dir = mkdtempSync(path.join(tmpdir(), "board-e2e-"));
  const env = {
    PATH: process.env.PATH, HOME: process.env.HOME, NODE_ENV: "production", TZ: "UTC",
    NEXT_TELEMETRY_DISABLED: "1",
    PORT: String(port), HOST: host, DATABASE_PATH: path.join(dir, "board.db"),
    ACCESS_PASSWORD: PASSWORD, DEVICE_TOKEN,
    OPENWEATHER_API_KEY: "k", OPENWEATHER_CITY: "Shanghai", OPENWEATHER_LABEL: "上海",
    OPENWEATHER_BASE_URL: fakeUrl,
    WECHAT_APP_ID: "wx", WECHAT_APP_SECRET: "s", WECHAT_TEMPLATE_ID: "t", WECHAT_BASE_URL: fakeUrl,
  };
  const url = `http://127.0.0.1:${port}`;
  let child;
  let log = "";

  const start = async () => {
    child = spawn("node", ["dist/server.js"], { cwd: path.resolve(import.meta.dirname, "../.."), env });
    for (const s of [child.stdout, child.stderr]) s.on("data", (d) => (log += d));
    for (let i = 0; i < 150; i++) {
      if (child.exitCode !== null) throw new Error(`服务器退出了：\n${log}`);
      if (await fetch(`${url}/api/health`).then((r) => r.ok, () => false)) return;
      await new Promise((r) => setTimeout(r, 200));
    }
    throw new Error(`服务器没有就绪：\n${log}`);
  };
  /** 返回退出码；优雅退出应为 0 */
  const stop = () =>
    new Promise((r) => {
      child.once("exit", r);
      child.kill("SIGTERM");
    });

  await start();
  return {
    url, wechat, env, start, stop, log: () => log,
    async close() {
      if (child.exitCode === null) await stop();
      fake.closeAllConnections();
      fake.close();
      rmSync(dir, { recursive: true });
    },
  };
}

export async function login(url) {
  const res = await fetch(`${url}/api/session`, {
    method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ password: PASSWORD }),
  });
  if (res.status !== 204) throw new Error(`登录失败 ${res.status}`);
  const cookie = res.headers.get("set-cookie").split(";")[0];
  return async (method, path, body, headers = {}) => {
    const r = await fetch(url + path, {
      method, headers: { cookie, "content-type": "application/json", ...headers },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    return { status: r.status, body: r.status === 204 ? null : await r.json() };
  };
}

export const localDay = (offset = 0) =>
  new Date(Date.now() + 8 * 3600_000 + offset * 86_400_000).toISOString().slice(0, 10);

export async function seed(api) {
  const member = async (nickname, avatar, color, wechatOpenid = null) =>
    (await api("POST", "/api/members", { nickname, avatar, color, wechatOpenid })).body.id;
  const dad = await member("爸爸", "👨", "#2f6f9f", "openid_dad_01");
  const mom = await member("妈妈", "👩", "#b4483a");
  const kid = await member("小满", "👧", "#2e7d5b");
  const task = async (title, o = {}) => (await api("POST", "/api/tasks", { title, ...o })).body.id;
  return {
    dad, mom, kid,
    milk: await task("买牛奶和鸡蛋", { assigneeId: dad, dueDate: localDay(), priority: "high" }),
    book: await task("还图书馆的书", { assigneeId: kid, dueDate: localDay(-1) }),
    plant: await task("给阳台的花浇水", { assigneeId: mom, dueDate: localDay(1) }),
    bulb: await task("换走廊灯泡", { priority: "low" }),
    math: await task("数学口算两页", { assigneeId: kid, dueDate: localDay(), status: "doing" }),
    trash: await task("倒垃圾", { assigneeId: dad, status: "done" }),
  };
}
