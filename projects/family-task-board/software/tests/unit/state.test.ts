import { expect, test } from "vitest";
import { applyEvent, dueLabel, tasksIn } from "@/lib/state";
import type { BoardEvent, Snapshot } from "@/lib/types";
import { makeRuntime, newMember, newTask } from "./helpers";

test("逐个套用事件后，与服务器快照一致", () => {
  const { rt } = makeRuntime();
  let state: Snapshot | null = rt.snapshot("browser");
  rt.subscribe((e) => (state = applyEvent(state!, e)));

  const dad = rt.board.createMember(newMember);
  const a = rt.board.createTask({ ...newTask, assigneeId: dad.id });
  const b = rt.board.createTask(newTask);
  rt.board.updateTask(a.id, { status: "doing", title: "改名" });
  rt.board.updateMember(dad.id, { nickname: "老爸" });
  rt.board.deleteTask(b.id);
  expect(state).toEqual(rt.snapshot("browser"));
  rt.board.deleteMember(dad.id);
  expect(state).toMatchObject({ members: [], tasks: [{ id: a.id, assigneeId: null }] });
});

test("跳号要求重新同步，重复的事件忽略", () => {
  const { rt } = makeRuntime();
  const s = rt.snapshot("browser");
  const e = (rev: number): BoardEvent => ({ t: "task.delete", rev, id: 1 });
  expect(applyEvent(s, e(2))).toBeNull();
  expect(applyEvent(s, e(0))).toBe(s);
});

test("排序与服务器一致", () => {
  const { rt } = makeRuntime();
  for (const [dueDate, priority] of [
    [null, "high"], ["2027-01-02", "low"], ["2027-01-02", "high"], ["2026-12-01", "low"],
  ] as const) {
    rt.board.createTask({ ...newTask, dueDate, priority });
  }
  const tasks = rt.board.listTasks();
  expect(tasksIn([...tasks].reverse(), "todo")).toEqual(tasks);
});

test("截止日期文字", () => {
  const f = (d: string) => dueLabel(d, "2026-12-31");
  expect(f("2026-12-31")).toEqual({ text: "今天", tone: "today" });
  expect(f("2027-01-01")).toEqual({ text: "明天", tone: "later" });
  expect(f("2027-01-05")).toEqual({ text: "2027年1月5日", tone: "later" });
  expect(f("2026-12-30")).toEqual({ text: "昨天", tone: "late" });
  expect(f("2026-12-08")).toEqual({ text: "12月8日", tone: "late" });
});
