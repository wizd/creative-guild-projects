import type { BoardEvent, Snapshot, Status, Task } from "./types";

/** 返回 null 表示漏了事件，需要重新索取快照 */
export function applyEvent(s: Snapshot, e: BoardEvent): Snapshot | null {
  if (e.t === "weather") return { ...s, weather: e.weather };
  if (e.t === "calendar") return { ...s, calendar: e.calendar, now: e.now, tz: e.tz };

  if (e.rev <= s.rev) return s; // 快照里已经包含
  if (e.rev !== s.rev + 1) return null;
  const next = { ...s, rev: e.rev };
  switch (e.t) {
    case "task.upsert":
      next.tasks = upsert(s.tasks, e.task);
      break;
    case "task.delete":
      next.tasks = s.tasks.filter((t) => t.id !== e.id);
      break;
    case "member.upsert":
      next.members = upsert(s.members, e.member);
      break;
    case "member.delete":
      next.members = s.members.filter((m) => m.id !== e.id);
      next.tasks = s.tasks.map((t) =>
        t.assigneeId === e.id ? { ...t, assigneeId: null } : t,
      );
  }
  return next;
}

function upsert<T extends { id: number }>(list: T[], item: T): T[] {
  return list.some((x) => x.id === item.id)
    ? list.map((x) => (x.id === item.id ? item : x))
    : [...list, item];
}

const RANK = { high: 0, normal: 1, low: 2 };

/** 与服务器的排序一致；已完成的按完成时间倒序 */
export function tasksIn(tasks: Task[], status: Status): Task[] {
  const list = tasks.filter((t) => t.status === status);
  if (status === "done") {
    return list.sort((a, b) => (b.completedAt ?? "").localeCompare(a.completedAt ?? ""));
  }
  return list.sort(
    (a, b) =>
      (a.dueDate ?? "9999").localeCompare(b.dueDate ?? "9999") ||
      RANK[a.priority] - RANK[b.priority] ||
      a.id - b.id,
  );
}

export const WEEKDAYS = ["一", "二", "三", "四", "五", "六", "日"];

export function dueLabel(due: string, today: string) {
  const days = Math.round((Date.parse(due) - Date.parse(today)) / 86_400_000);
  const [y, m, d] = due.split("-").map(Number);
  const text =
    days === 0
      ? "今天"
      : days === 1
        ? "明天"
        : days === -1
          ? "昨天"
          : `${y === Number(today.slice(0, 4)) ? "" : `${y}年`}${m}月${d}日`;
  return { text, tone: days < 0 ? "late" : days === 0 ? "today" : "later" } as const;
}
