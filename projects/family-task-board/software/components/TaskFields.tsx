import type { Member, Priority, Task } from "@/lib/types";

export const PRIORITY_LABEL: Record<Priority, string> = {
  high: "重要",
  normal: "普通",
  low: "不急",
};

export type Draft = Pick<Task, "assigneeId" | "dueDate" | "priority">;

/** 新建和编辑共用的三个字段 */
export function TaskFields({
  draft,
  members,
  onChange,
}: {
  draft: Draft;
  members: Member[];
  onChange: (patch: Partial<Draft>) => void;
}) {
  return (
    <>
      <label>
        负责人
        <select
          value={draft.assigneeId ?? ""}
          onChange={(e) => onChange({ assigneeId: e.target.value ? Number(e.target.value) : null })}
        >
          <option value="">谁都行</option>
          {members.map((m) => (
            <option key={m.id} value={m.id}>{m.avatar} {m.nickname}</option>
          ))}
        </select>
      </label>
      <label>
        截止日期
        <input
          type="date"
          value={draft.dueDate ?? ""}
          onChange={(e) => onChange({ dueDate: e.target.value || null })}
        />
      </label>
      <label>
        优先级
        <select
          value={draft.priority}
          onChange={(e) => onChange({ priority: e.target.value as Priority })}
        >
          {(["high", "normal", "low"] as const).map((p) => (
            <option key={p} value={p}>{PRIORITY_LABEL[p]}</option>
          ))}
        </select>
      </label>
    </>
  );
}
