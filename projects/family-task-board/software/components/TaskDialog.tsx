"use client";
import { useState } from "react";
import type { Member, Status, Task } from "@/lib/types";
import { api, messageOf } from "./api";
import { ConfirmButton } from "./ConfirmButton";
import { Dialog } from "./Dialog";
import { TaskFields } from "./TaskFields";

export const STATUS_LABEL: Record<Status, string> = {
  todo: "待办",
  doing: "进行中",
  done: "已完成",
};

export function TaskDialog({
  task,
  members,
  onClose,
}: {
  task: Task;
  members: Member[];
  onClose: () => void;
}) {
  const [draft, setDraft] = useState(task);
  const [error, setError] = useState("");

  async function run(action: () => Promise<unknown>) {
    try {
      await action();
      onClose();
    } catch (err) {
      setError(messageOf(err));
    }
  }

  const save = () => {
    // 只提交改过的字段，避免盖掉别人同时做的修改
    const patch = Object.fromEntries(
      (["title", "status", "priority", "assigneeId", "dueDate"] as const)
        .filter((k) => draft[k] !== task[k])
        .map((k) => [k, draft[k]]),
    );
    if (Object.keys(patch).length === 0) return onClose();
    void run(() => api("PATCH", `/api/tasks/${task.id}`, patch));
  };

  return (
    <Dialog title="编辑任务" onClose={onClose}>
      <form
        className="stack"
        onSubmit={(e) => {
          e.preventDefault();
          save();
        }}
      >
        <label>
          标题
          <input
            value={draft.title}
            maxLength={80}
            required
            onChange={(e) => setDraft({ ...draft, title: e.target.value })}
          />
        </label>
        <label>
          状态
          <select
            value={draft.status}
            onChange={(e) => setDraft({ ...draft, status: e.target.value as Status })}
          >
            {(["todo", "doing", "done"] as const).map((s) => (
              <option key={s} value={s}>{STATUS_LABEL[s]}</option>
            ))}
          </select>
        </label>
        <TaskFields
          draft={draft}
          members={members}
          onChange={(patch) => setDraft({ ...draft, ...patch })}
        />
        {error && <p className="error" role="alert">{error}</p>}
        <footer>
          <ConfirmButton
            label="删除"
            confirm="确认删除"
            onConfirm={() => void run(() => api("DELETE", `/api/tasks/${task.id}`))}
          />
          <button className="primary">保存</button>
        </footer>
      </form>
    </Dialog>
  );
}
