import { expect, test } from "vitest";
import { clampField } from "@/lib/wechat";
import { listen, makeRuntime, newMember, newTask, readJson } from "./helpers";

interface FakeWechat {
  tokens: number;
  sent: Record<string, any>[];
  /** 依次作为 send 接口的 errcode，用完后返回 0 */
  errors: number[];
}

async function setup(env: Record<string, string> = {}) {
  const wx: FakeWechat = { tokens: 0, sent: [], errors: [] };
  const { url } = await listen(async (req, res) => {
    const body = await readJson(req);
    res.setHeader("content-type", "application/json");
    if (req.url === "/cgi-bin/stable_token") {
      wx.tokens++;
      return res.end(JSON.stringify({ access_token: `T${wx.tokens}`, expires_in: 7200 }));
    }
    const errcode = wx.errors.shift() ?? 0;
    if (errcode === 0) wx.sent.push({ url: req.url, ...body });
    res.end(JSON.stringify({ errcode, errmsg: errcode ? "bad" : "ok" }));
  });
  const { rt, time } = makeRuntime({
    WECHAT_APP_ID: "wx1", WECHAT_APP_SECRET: "s", WECHAT_TEMPLATE_ID: "tpl",
    WECHAT_BASE_URL: url, ...env,
  });
  const dad = rt.board.createMember({ ...newMember, wechatOpenid: "openid_dad_01" });
  return { wx, rt, time, dad };
}

test("明天、今天、昨天到期的各发一次，其余不发", async () => {
  const { wx, rt, dad } = await setup();
  const mom = rt.board.createMember({ ...newMember, nickname: "妈妈" }); // 没绑微信
  const add = (title: string, dueDate: string | null, o = {}) =>
    rt.board.createTask({ ...newTask, title, dueDate, assigneeId: dad.id, ...o });
  add("明天", "2027-01-01");
  add("今天", "2026-12-31", { priority: "high" });
  add("昨天", "2026-12-30");
  add("前天", "2026-12-29");
  add("后天", "2027-01-02");
  add("没日期", null);
  add("做完了", "2026-12-31", { status: "done" });
  add("没绑定", "2026-12-31", { assigneeId: mom.id });
  add("没负责人", "2026-12-31", { assigneeId: null });

  expect(await rt.reminders.run()).toEqual({ sent: 3, failed: 0 });
  expect(wx.sent.map((m) => m.data.thing1.value)).toEqual(["昨天", "今天", "明天"]);
  expect(wx.sent[1]).toEqual({
    url: "/cgi-bin/message/template/send?access_token=T1",
    touser: "openid_dad_01",
    template_id: "tpl",
    data: {
      thing1: { value: "今天" }, thing2: { value: "爸爸" },
      time3: { value: "2026-12-31" }, thing4: { value: "今天到期" },
    },
  });
  expect(await rt.reminders.run()).toEqual({ sent: 0, failed: 0 });
  expect(wx.tokens).toBe(1);
});

test("改了截止日期会重新提醒；到了当天再提醒一次", async () => {
  const { rt, time, dad } = await setup();
  const { id } = rt.board.createTask({ ...newTask, assigneeId: dad.id, dueDate: "2027-01-01" });
  expect((await rt.reminders.run()).sent).toBe(1);
  time.now = new Date("2027-01-01T02:00:00Z");
  expect((await rt.reminders.run()).sent).toBe(1);
  rt.board.updateTask(id, { dueDate: "2027-01-02" });
  expect((await rt.reminders.run()).sent).toBe(1);
});

test("token 失效时换新重试一次", async () => {
  const { wx, rt, dad } = await setup();
  rt.board.createTask({ ...newTask, assigneeId: dad.id, dueDate: "2026-12-31" });
  wx.errors = [40001];
  expect(await rt.reminders.run()).toEqual({ sent: 1, failed: 0 });
  expect(wx.sent[0].url).toContain("access_token=T2");
});

test("失败会记录原因，最多试 3 次", async () => {
  const { wx, rt, dad } = await setup();
  rt.board.createTask({ ...newTask, assigneeId: dad.id, dueDate: "2026-12-31" });
  wx.errors = [43004, 43004, 43004, 43004];
  for (const failed of [1, 1, 1, 0]) {
    expect(await rt.reminders.run()).toEqual({ sent: 0, failed });
  }
  expect(rt.reminders.status().recent).toMatchObject([
    { status: "failed", attempts: 3, error: "微信返回 43004：bad", nickname: "爸爸" },
  ]);
});

test("并发触发不重复发送", async () => {
  const { wx, rt, dad } = await setup();
  rt.board.createTask({ ...newTask, assigneeId: dad.id, dueDate: "2026-12-31" });
  await Promise.all([rt.reminders.run(), rt.reminders.run()]);
  expect(wx.sent).toHaveLength(1);
});

test("定时任务只在提醒时段发送", async () => {
  const { wx, rt, time, dad } = await setup();
  rt.board.createTask({ ...newTask, assigneeId: dad.id, dueDate: "2026-12-31" });
  time.now = new Date("2026-12-31T00:59:00Z"); // 08:59
  await rt.reminders.tick();
  time.now = new Date("2026-12-31T13:00:00Z"); // 21:00
  await rt.reminders.tick();
  expect(wx.sent).toHaveLength(0);
  time.now = new Date("2026-12-31T01:00:00Z"); // 09:00
  await rt.reminders.tick();
  expect(wx.sent).toHaveLength(1);
});

test("没配置微信时什么都不做", async () => {
  const { rt } = makeRuntime();
  expect(await rt.reminders.run()).toEqual({ sent: 0, failed: 0 });
  expect(rt.reminders.status().configured).toBe(false);
});

test("字段超长截断", () => {
  expect([...clampField("thing1", "长".repeat(30))]).toHaveLength(20);
  expect(clampField("thing1", "短")).toBe("短");
  expect(clampField("phrase2", "一二三四五六")).toBe("一二三四五");
});
