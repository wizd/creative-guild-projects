import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { expect, onTestFinished, test } from "vitest";
import { memberCreateSchema, taskCreateSchema, taskPatchSchema } from "@/lib/board";
import { openDb } from "@/lib/db";
import type { BoardEvent } from "@/lib/types";
import { makeRuntime, newMember, newTask } from "./helpers";

test("每次写入版本号加一，且恰好一个事件", () => {
  const { rt } = makeRuntime();
  const events: BoardEvent[] = [];
  rt.subscribe((e) => events.push(e));

  const dad = rt.board.createMember(newMember);
  const task = rt.board.createTask({ ...newTask, assigneeId: dad.id });
  rt.board.updateTask(task.id, { status: "done" });
  rt.board.deleteMember(dad.id);
  rt.board.deleteTask(task.id);

  expect(events.map((e) => [e.t, "rev" in e && e.rev])).toEqual([
    ["member.upsert", 1],
    ["task.upsert", 2],
    ["task.upsert", 3],
    ["member.delete", 4],
    ["task.delete", 5],
  ]);
});

test("失败的写入不加版本号也不发事件", () => {
  const { rt } = makeRuntime();
  const events: BoardEvent[] = [];
  rt.subscribe((e) => events.push(e));
  expect(() => rt.board.createTask({ ...newTask, assigneeId: 99 })).toThrow("负责人不存在");
  expect(() => rt.board.updateTask(1, { status: "done" })).toThrow("任务不存在");
  expect(events).toEqual([]);
  expect(rt.snapshot("browser").rev).toBe(0);
});

test("完成时间随状态变化，重复完成不改时间", () => {
  const { rt, time } = makeRuntime();
  const { id } = rt.board.createTask(newTask);
  const first = rt.board.updateTask(id, { status: "done" }).completedAt;
  expect(first).toBe("2026-12-31T02:00:00.000Z");
  time.now = new Date("2026-12-31T03:00:00Z");
  expect(rt.board.updateTask(id, { title: "改名", status: "done" }).completedAt).toBe(first);
  expect(rt.board.updateTask(id, { status: "todo" }).completedAt).toBeNull();
});

test("删除成员后任务保留、负责人清空", () => {
  const { rt } = makeRuntime();
  const dad = rt.board.createMember(newMember);
  const { id } = rt.board.createTask({ ...newTask, assigneeId: dad.id });
  rt.board.deleteMember(dad.id);
  expect(rt.board.getTask(id).assigneeId).toBeNull();
});

test("排序：未完成在前，先按日期再按优先级，无日期最后", () => {
  const { rt } = makeRuntime();
  const add = (title: string, o: object) => rt.board.createTask({ ...newTask, title, ...o });
  add("无日期", {});
  add("后天", { dueDate: "2027-01-02" });
  add("今天普通", { dueDate: "2026-12-31" });
  add("今天重要", { dueDate: "2026-12-31", priority: "high" });
  add("已完成", { dueDate: "2026-12-01", status: "done" });
  expect(rt.board.listTasks().map((t) => t.title)).toEqual([
    "今天重要", "今天普通", "后天", "无日期", "已完成",
  ]);
});

test("设备快照只含未完成的和今天（看板时区）完成的，最多 40 条", () => {
  const { rt, time } = makeRuntime({}, "2026-12-30T15:59:00Z"); // 上海 30 日 23:59
  const a = rt.board.createTask({ ...newTask, title: "昨晚完成" });
  rt.board.updateTask(a.id, { status: "done" });
  time.now = new Date("2026-12-30T16:01:00Z"); // 上海 31 日 00:01
  const b = rt.board.createTask({ ...newTask, title: "今天完成" });
  rt.board.updateTask(b.id, { status: "done" });
  expect(rt.snapshot("device").tasks.map((t) => t.title)).toEqual(["今天完成"]);
  expect(rt.snapshot("browser").tasks).toHaveLength(2);

  for (let i = 0; i < 45; i++) rt.board.createTask(newTask);
  expect(rt.snapshot("device").tasks).toHaveLength(40);
});

test("openid 不出现在快照里", () => {
  const { rt } = makeRuntime();
  rt.board.createMember({ ...newMember, wechatOpenid: "oSecretOpenId123" });
  const text = JSON.stringify(rt.snapshot("browser"));
  expect(text).not.toContain("oSecretOpenId123");
  expect(rt.board.listMembers()[0].wechatBound).toBe(true);
});

test("输入校验", () => {
  const bad = (o: object) => taskCreateSchema.safeParse({ title: "x", ...o }).success;
  expect(taskCreateSchema.parse({ title: "  买\n 牛奶 " }).title).toBe("买 牛奶");
  expect(bad({ title: "   " })).toBe(false);
  expect(bad({ title: "长".repeat(81) })).toBe(false);
  expect(bad({ dueDate: "2027-02-29" })).toBe(false);
  expect(bad({ status: "later" })).toBe(false);
  expect(bad({ extra: 1 })).toBe(false);
  expect(taskPatchSchema.safeParse({}).success).toBe(false);
  // 只改一个字段时不能带出其他字段的默认值
  expect(taskPatchSchema.parse({ title: "新" })).toEqual({ title: "新" });
  expect(memberCreateSchema.safeParse({ nickname: "妈", avatar: "👩‍🍳" }).success).toBe(true);
  expect(memberCreateSchema.safeParse({ nickname: "妈", avatar: "ab" }).success).toBe(false);
});

test("数据落盘，重开后仍在；拒绝打开更新版本的数据库", () => {
  const dir = mkdtempSync(path.join(tmpdir(), "board-"));
  onTestFinished(() => rmSync(dir, { recursive: true }));
  const file = path.join(dir, "sub", "board.db");
  const db = openDb(file);
  db.prepare("UPDATE kv SET value = '7' WHERE key = 'rev'").run();
  db.close();

  const again = openDb(file);
  expect(again.prepare("SELECT value FROM kv WHERE key = 'rev'").pluck().get()).toBe("7");
  again.pragma("user_version = 99");
  again.close();
  expect(() => openDb(file)).toThrow("请升级程序");
});
