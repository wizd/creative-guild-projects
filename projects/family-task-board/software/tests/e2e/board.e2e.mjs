import assert from "node:assert/strict";
import path from "node:path";
import { after, before, test } from "node:test";
import { chromium } from "playwright-core";
import { WebSocket } from "ws";
import { DEVICE_TOKEN, localDay, login, PASSWORD, seed, startStack } from "./harness.mjs";

const SHOTS = process.env.SCREENSHOT_DIR;
let stack, api, ids, browser;

before(async () => {
  stack = await startStack();
  api = await login(stack.url);
  ids = await seed(api);
  browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH ?? "/usr/bin/chromium",
    args: ["--no-sandbox", "--disable-dev-shm-usage"],
  });
});
after(async () => {
  await browser?.close();
  await stack?.close();
});

const device = { authorization: `Bearer ${DEVICE_TOKEN}` };

async function openPage(options = {}) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: "zh-CN", ...options });
  const page = await context.newPage();
  const problems = [];
  page.on("pageerror", (e) => problems.push(e.message));
  page.on("console", (m) => m.type() === "error" && problems.push(m.text()));
  await page.goto(stack.url);
  return { page, context, problems };
}
async function signIn(options) {
  const p = await openPage(options);
  await p.page.getByLabel("家庭密码").fill(PASSWORD);
  await p.page.getByRole("button", { name: "进入" }).click();
  await p.page.getByRole("heading", { name: /待办/ }).waitFor();
  return p;
}
const shot = (page, name) => SHOTS && page.screenshot({ path: path.join(SHOTS, `${name}.png`), fullPage: true });
const column = (page, name) => page.getByRole("region", { name });

test("REST：增删改查与错误码", async () => {
  const made = await api("POST", "/api/tasks", { title: "临时" });
  assert.equal(made.status, 201);
  const url = `/api/tasks/${made.body.id}`;
  assert.equal((await api("PATCH", url, { priority: "high" })).body.priority, "high");
  assert.equal((await api("PATCH", url, { dueDate: "2027-02-30" })).body.error.code, "invalid_input");
  assert.equal((await api("PATCH", url, { assigneeId: 999 })).status, 400);
  assert.equal((await api("DELETE", url)).status, 204);
  assert.equal((await api("GET", url)).status, 404);
  assert.equal((await api("GET", "/api/tasks/abc")).status, 400);
  assert.deepEqual((await api("GET", `/api/tasks?status=doing&assigneeId=${ids.kid}`)).body.map((t) => t.id), [ids.math]);
  assert.equal((await api("GET", "/api/calendar?month=2027-02")).body.month.days[5].l, "春节");
  assert.equal((await api("GET", "/api/calendar?month=2027-13")).status, 400);
  assert.equal((await api("GET", "/api/weather")).body.city, "上海");
});

test("鉴权：未登录、设备只读、跨站写入", async () => {
  assert.equal((await fetch(`${stack.url}/api/board`)).status, 401);
  assert.equal((await fetch(`${stack.url}/api/board`, { headers: device })).status, 200);
  const write = (headers) =>
    fetch(`${stack.url}/api/tasks`, { method: "POST", headers, body: '{"title":"x"}' }).then((r) => r.status);
  assert.equal(await write(device), 403);
  assert.equal((await api("POST", "/api/tasks", { title: "x" }, { origin: "http://evil.example" })).status, 403);
  // 伪造来源头也绕不过登录限速
  const guess = (i) =>
    fetch(`${stack.url}/api/session`, {
      method: "POST", body: '{"password":"wrong"}', headers: { "x-board-ip": `9.9.9.${i}` },
    }).then((r) => r.status);
  const results = [];
  for (let i = 0; i < 11; i++) results.push(await guess(i));
  assert.deepEqual([results[0], results[10]], [401, 429]);
  // 限速是内存里的，重启即清，后面的用例还要登录
  assert.equal(await stack.stop(), 0, "应当优雅退出");
  await stack.start();
  assert.equal((await api("GET", "/api/board")).status, 200, "重启后会话仍有效");
});

test("脚本没加载时提交登录表单，密码不进网址", async () => {
  const { page, context } = await openPage({ javaScriptEnabled: false });
  await page.getByLabel("家庭密码").fill(PASSWORD);
  await page.getByRole("button", { name: "进入" }).click();
  await page.waitForLoadState();
  assert.ok(!page.url().includes(PASSWORD));
  await context.close();
});

test("设备改状态，浏览器无需刷新就看到；反向也一样", async () => {
  const { page, problems, context } = await signIn();
  const ws = new WebSocket(`${stack.url.replace("http", "ws")}/ws?client=device`, { headers: device });
  const got = [];
  ws.on("message", (d) => got.push(JSON.parse(d)));
  const until = async (match) => {
    for (let i = 0; i < 100; i++) {
      const m = got.find(match);
      if (m) return m;
      await new Promise((r) => setTimeout(r, 50));
    }
    assert.fail(`没等到消息，已收到：${got.map((m) => m.t)}`);
  };
  const snap = await until((m) => m.t === "snapshot");
  assert.equal(snap.weather.state, "ok");

  ws.send(JSON.stringify({ t: "task.setStatus", ref: 1, id: ids.bulb, status: "done" }));
  await column(page, "已完成").getByText("换走廊灯泡").waitFor();
  assert.equal((await until((m) => m.t === "ack")).ok, true);

  await page.getByRole("checkbox", { name: "完成：换走廊灯泡" }).click();
  await until((m) => m.t === "task.upsert" && m.task.id === ids.bulb && m.task.status === "todo");
  await column(page, "待办").getByText("换走廊灯泡").waitFor();
  ws.close();
  assert.deepEqual(problems, []);
  await context.close();
});

test("界面：新建、编辑、筛选、成员、日历、删除", async () => {
  const { page, problems, context } = await signIn();
  await shot(page, "desktop");

  await page.getByLabel("要做什么").fill("订周末的餐厅");
  await page.getByLabel("负责人").selectOption({ label: "👩 妈妈" });
  await page.locator(".day", { hasText: /^15/ }).click();
  assert.equal(await page.getByLabel("截止日期").inputValue(), `${localDay().slice(0, 8)}15`);
  await page.getByRole("button", { name: "添加", exact: true }).click();
  const card = column(page, "待办").getByRole("listitem").filter({ hasText: "订周末的餐厅" });
  await card.waitFor();
  await page.waitForFunction(() => document.querySelector("input[name=title]").value === "");

  await card.getByRole("button", { name: "开始做" }).click();
  await column(page, "进行中").getByText("订周末的餐厅").click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("标题").fill("订周日的餐厅");
  await shot(page, "edit-task");
  await dialog.getByRole("button", { name: "保存" }).click();
  await column(page, "进行中").getByText("订周日的餐厅").waitFor();

  await page.getByRole("navigation").getByRole("button", { name: "小满" }).click();
  assert.equal(await page.getByText("订周日的餐厅").count(), 0);
  assert.equal(await column(page, "待办").getByRole("listitem").count(), 1);
  await page.getByRole("button", { name: "全家" }).click();

  await page.getByRole("button", { name: "管理成员" }).click();
  await dialog.getByText("提醒明天、今天到期").waitFor();
  await shot(page, "family");
  await dialog.getByRole("button", { name: "添加成员" }).click();
  await dialog.getByLabel("昵称").fill("奶奶");
  await dialog.getByRole("button", { name: "👵" }).click();
  await dialog.getByRole("button", { name: "保存" }).click();
  await dialog.getByText("奶奶").waitFor();
  await page.keyboard.press("Escape");
  await dialog.waitFor({ state: "detached" });

  await page.getByRole("button", { name: "下个月" }).click();
  const next = new Date(`${localDay().slice(0, 7)}-01T00:00:00Z`);
  next.setUTCMonth(next.getUTCMonth() + 1);
  await page.getByText(`${next.getUTCFullYear()}年${next.getUTCMonth() + 1}月`).waitFor();

  await column(page, "进行中").getByText("订周日的餐厅").click();
  await dialog.getByRole("button", { name: "删除" }).click();
  await dialog.getByRole("button", { name: "确认删除" }).click();
  await dialog.waitFor({ state: "detached" });
  assert.equal(await page.getByText("订周日的餐厅").count(), 0);
  assert.deepEqual(problems, []);
  await context.close();
});

test("手机宽度不横向滚动；深色模式", async () => {
  const { page, context } = await signIn({ viewport: { width: 390, height: 844 }, colorScheme: "dark" });
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  assert.ok(overflow <= 0, `横向溢出 ${overflow}px`);
  await shot(page, "mobile-dark");
  await context.close();
});

test("断线提示，恢复后自动补齐", async () => {
  const { page, context } = await signIn();
  await stack.stop();
  await page.getByText("正在重连").waitFor();
  await stack.start();
  await api("POST", "/api/tasks", { title: "断线期间加的" });
  await column(page, "待办").getByText("断线期间加的").waitFor({ timeout: 20_000 });
  assert.equal(await page.getByText("正在重连").count(), 0);
  await context.close();
});

test("微信提醒走完整链路且不重复", async () => {
  stack.wechat.length = 0;
  const first = await api("POST", "/api/reminders");
  const again = await api("POST", "/api/reminders");
  assert.equal(first.status, 200);
  assert.deepEqual(again.body, { sent: 0, failed: 0 });
  const { recent } = (await api("GET", "/api/reminders")).body;
  assert.deepEqual(recent.map((r) => [r.title, r.status]), [["买牛奶和鸡蛋", "sent"]]);
});
