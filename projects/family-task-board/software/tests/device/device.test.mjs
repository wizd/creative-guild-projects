// 真实固件（QEMU）+ 真实后端。需要：
//   FLASH_IMAGE  build_qemu 合并出的完整闪存镜像（见 firmware/README.md）
//   QEMU_BIN     可选，乐鑫版 qemu-system-xtensa 的路径
import assert from "node:assert/strict";
import path from "node:path";
import { after, before, test } from "node:test";
import { DEVICE_TOKEN, login, seed, startStack } from "../e2e/harness.mjs";
import { startDevice } from "./qemu.mjs";

const SHOTS = process.env.SCREENSHOT_DIR;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let stack, api, ids, device;

const shot = async (name) => {
  await sleep(1500);
  if (SHOTS) await device.screenshot(path.join(SHOTS, `qemu-${name}.ppm`));
};
const until = async (what, check, timeout = 20_000) => {
  for (let t = 0; t < timeout; t += 100) {
    if (await check()) return;
    await sleep(100);
  }
  assert.fail(`${what}。设备日志末尾：\n${device.log().slice(-2000)}`);
};
const status = async (id) => (await api("GET", `/api/tasks/${id}`)).body.status;

before(async () => {
  assert.ok(process.env.FLASH_IMAGE, "请设置 FLASH_IMAGE");
  stack = await startStack();
  api = await login(stack.url);
  ids = await seed(api);
  device = await startDevice(process.env.FLASH_IMAGE);
});
after(async () => {
  await device?.close();
  await stack?.close();
});

const submit = (fields) =>
  fetch(`${device.setupUrl}/save`, { method: "POST", body: new URLSearchParams(fields) });

test("首次开机进入配网，填错不保存，填对后重启并同步", async () => {
  await device.waitLog(/等待配网/);
  await until("设置页打不开", () => fetch(device.setupUrl).then((r) => r.ok, () => false));
  await shot("setup");
  const good = {
    ssid: "家里的 WiFi", password: "",
    server: `http://10.0.2.2:${new URL(stack.url).port}`, token: DEVICE_TOKEN,
  };
  assert.equal((await submit({ ...good, server: "10.0.2.2:3000" })).status, 400);
  assert.equal((await submit({ ...good, password: "short" })).status, 400);
  assert.equal((await submit({ ...good, token: "a\r\nX-Evil: 1" })).status, 400);
  assert.equal((await submit(good)).status, 200);
  const [, count] = await device.waitLog(/首次同步：(\d+) 条任务/);
  assert.equal(Number(count), 6);
  await shot("tasks");
});

test("点任务，服务器状态随之改变；再点一次恢复", async () => {
  // 第一条是昨天到期的“还图书馆的书”
  device.tap(200, 64);
  await until("服务器没收到完成", async () => (await status(ids.book)) === "done");
  await shot("done");
  // 1.5 秒后重新排序，它在末尾；第一条变成“买牛奶和鸡蛋”
  device.tap(200, 64);
  await until("排序后点到的不是预期任务", async () => (await status(ids.milk)) === "done");
});

test("横滑翻页，不会误改任务", async () => {
  const before = (await api("GET", "/api/board")).body.rev;
  device.swipe(400, 150, 80, 150);
  await shot("weather");
  device.swipe(400, 150, 80, 150);
  await shot("calendar");
  device.tap(80, 300);
  await sleep(500);
  assert.equal((await api("GET", "/api/board")).body.rev, before);
});

test("网页上的修改推到设备", async () => {
  await api("PATCH", `/api/tasks/${ids.plant}`, { title: "给所有的花浇水", priority: "high" });
  await api("POST", "/api/tasks", { title: "晚上七点家长会", dueDate: "2020-01-01", assigneeId: ids.mom });
  await shot("pushed");
  // 新任务逾期最久，应当排到第一条
  device.tap(200, 64);
  await until("新任务没出现在第一行", async () => {
    const { body } = await api("GET", "/api/tasks?status=done");
    return body.some((t) => t.title === "晚上七点家长会");
  });
});

test("服务器正常重启后自动重连", async () => {
  await stack.stop();
  await shot("offline");
  await stack.start();
  await until("没有重连", async () => {
    device.tap(200, 64);
    await sleep(1000);
    return (await status(ids.math)) === "done";
  }, 30_000);
});

test("令牌被换掉时提示，换回来后恢复", async () => {
  await stack.stop();
  stack.env.DEVICE_TOKEN = "another-token-0123456789";
  const since = device.log().length;
  await stack.start();
  await device.waitLog(/HTTP 状态 401/, { since });
  await shot("refused");
  await stack.stop();
  stack.env.DEVICE_TOKEN = DEVICE_TOKEN;
  await stack.start();
  const { body: before } = await api("GET", "/api/board");
  await until("没有恢复", async () => {
    device.tap(200, 64);
    await sleep(1000);
    return (await api("GET", "/api/board")).body.rev > before.rev;
  }, 30_000);
});

test("全程没有崩溃重启", () => {
  assert.doesNotMatch(device.log(), /Guru Meditation|abort\(\)|Backtrace|assert failed|ESP_ERROR_CHECK failed/);
});
