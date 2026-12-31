"use client";
import { useState } from "react";
import { dueLabel, tasksIn, WEEKDAYS } from "@/lib/state";
import type { CalendarToday, Member, Snapshot, Status, Task, Weather } from "@/lib/types";
import { api, messageOf } from "./api";
import { FamilyDialog } from "./FamilyDialog";
import { MonthView } from "./MonthView";
import { STATUS_LABEL, TaskDialog } from "./TaskDialog";
import { PRIORITY_LABEL, TaskFields, type Draft } from "./TaskFields";
import { useBoard } from "./useBoard";
import { WeatherGlyph } from "./WeatherGlyph";

const DONE_PREVIEW = 8;
const EMPTY: Record<Status, string> = {
  todo: "没有待办。在上面写一件要做的事。",
  doing: "没有正在做的事。",
  done: "还没有完成的任务。",
};
const NEXT: Record<Status, { to: Status; label: string }> = {
  todo: { to: "doing", label: "开始做" },
  doing: { to: "todo", label: "放回待办" },
  done: { to: "todo", label: "重新打开" },
};

export function BoardApp({ initial, canLogout }: { initial: Snapshot; canLogout: boolean }) {
  const { board, online } = useBoard(initial);
  const { members, tasks, calendar, weather } = board;
  const [who, setWho] = useState<number | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [family, setFamily] = useState(false);
  const [showAllDone, setShowAllDone] = useState(false);
  const [draft, setDraft] = useState<Draft>({ assigneeId: null, dueDate: null, priority: "normal" });
  const [error, setError] = useState("");

  const today = calendar.today.date;
  const byId = new Map(members.map((m) => [m.id, m]));
  const filter = who !== null && byId.has(who) ? who : null;
  const visible = filter === null ? tasks : tasks.filter((t) => t.assigneeId === filter);
  const editing = tasks.find((t) => t.id === editingId);

  async function run(action: () => Promise<unknown>) {
    try {
      await action();
      setError("");
      return true;
    } catch (err) {
      setError(messageOf(err));
      return false;
    }
  }
  const move = (task: Task, status: Status) =>
    void run(() => api("PATCH", `/api/tasks/${task.id}`, { status }));

  async function add(form: HTMLFormElement) {
    const title = String(new FormData(form).get("title"));
    const assigneeId = draft.assigneeId !== null && byId.has(draft.assigneeId) ? draft.assigneeId : null;
    if (await run(() => api("POST", "/api/tasks", { ...draft, assigneeId, title }))) {
      form.reset();
      setDraft({ ...draft, dueDate: null, priority: "normal" });
    }
  }

  return (
    <div className="page">
      <header className="top">
        <TodayPanel today={calendar.today} />
        <WeatherPanel weather={weather} />
      </header>

      {!online && <p className="banner" role="status">和服务器断开了，正在重连。显示的是断开前的内容。</p>}
      {error && (
        <p className="banner bad" role="alert">
          {error} <button type="button" className="quiet" onClick={() => setError("")}>知道了</button>
        </p>
      )}

      <div className="layout">
        <main>
          <form
            className="add"
            onSubmit={(e) => {
              e.preventDefault();
              void add(e.currentTarget);
            }}
          >
            <label className="title">
              要做什么
              <input name="title" maxLength={80} required placeholder="例如：给阳台的花浇水" autoComplete="off" />
            </label>
            <TaskFields draft={draft} members={members} onChange={(p) => setDraft({ ...draft, ...p })} />
            <button className="primary">添加</button>
          </form>

          <nav className="people" aria-label="按成员筛选">
            <button type="button" aria-pressed={filter === null} onClick={() => setWho(null)}>全家</button>
            {members.map((m) => (
              <button
                key={m.id}
                type="button"
                aria-pressed={filter === m.id}
                onClick={() => setWho(filter === m.id ? null : m.id)}
              >
                <span className="avatar small" style={{ background: m.color }}>{m.avatar}</span>
                {m.nickname}
              </button>
            ))}
            <button type="button" className="quiet" onClick={() => setFamily(true)}>管理成员</button>
          </nav>

          <div className="columns">
            {(["todo", "doing", "done"] as const).map((status) => {
              const all = tasksIn(visible, status);
              const list = status === "done" && !showAllDone ? all.slice(0, DONE_PREVIEW) : all;
              return (
                <section key={status} className="column" aria-label={STATUS_LABEL[status]}>
                  <h2>{STATUS_LABEL[status]} <span>{all.length}</span></h2>
                  {all.length === 0 && <p className="empty">{EMPTY[status]}</p>}
                  <ul>
                    {list.map((t) => (
                      <TaskCard
                        key={t.id}
                        task={t}
                        today={today}
                        member={t.assigneeId === null ? undefined : byId.get(t.assigneeId)}
                        onMove={(s) => move(t, s)}
                        onEdit={() => setEditingId(t.id)}
                      />
                    ))}
                  </ul>
                  {all.length > list.length && (
                    <button type="button" className="quiet" onClick={() => setShowAllDone(true)}>
                      显示全部 {all.length} 条
                    </button>
                  )}
                </section>
              );
            })}
          </div>
        </main>

        <aside>
          <MonthView
            calendar={calendar}
            tasks={visible}
            selected={draft.dueDate}
            onSelect={(d) => setDraft({ ...draft, dueDate: d === draft.dueDate ? null : d })}
          />
          <p className="hint">点一个日期，就把它设为新任务的截止日期。</p>
          {canLogout && (
            <button
              type="button"
              className="quiet"
              onClick={() => void run(() => api("DELETE", "/api/session")).then((ok) => ok && location.reload())}
            >
              退出登录
            </button>
          )}
        </aside>
      </div>

      {editing && (
        <TaskDialog key={editing.id} task={editing} members={members} onClose={() => setEditingId(null)} />
      )}
      {family && <FamilyDialog members={members} onClose={() => setFamily(false)} />}
    </div>
  );
}

function TodayPanel({ today }: { today: CalendarToday }) {
  const [, m, d] = today.date.split("-").map(Number);
  return (
    <div className="today">
      <h1>{m}月{d}日</h1>
      <p>
        星期{WEEKDAYS[today.weekday]} · {today.lunarYear} {today.lunarDate}
        {today.labels.map((l) => <mark key={l}>{l}</mark>)}
      </p>
    </div>
  );
}

function WeatherPanel({ weather }: { weather: Weather }) {
  if (weather.state !== "ok") {
    return (
      <p className="weather-off">
        {weather.state === "unconfigured" ? "还没配置天气（见 .env.example）" : weather.message}
      </p>
    );
  }
  return (
    <div className="weather">
      <div className="now">
        <WeatherGlyph icon={weather.icon} size={44} />
        <strong>{weather.temp}°</strong>
        <p>
          {weather.city} {weather.description}
          <br />
          体感 {weather.feelsLike}°，湿度 {weather.humidity}%{weather.stale && "（数据较旧）"}
        </p>
      </div>
      <ol>
        {weather.days.slice(1).map((d) => (
          <li key={d.date}>
            周{WEEKDAYS[d.weekday]}
            <WeatherGlyph icon={d.icon} />
            {d.min}° / {d.max}°
          </li>
        ))}
      </ol>
    </div>
  );
}

function TaskCard({
  task,
  today,
  member,
  onMove,
  onEdit,
}: {
  task: Task;
  today: string;
  member?: Member;
  onMove: (s: Status) => void;
  onEdit: () => void;
}) {
  const done = task.status === "done";
  const due = task.dueDate && !done ? dueLabel(task.dueDate, today) : null;
  return (
    <li className="card" data-priority={task.priority} data-done={done || undefined}>
      <button
        type="button"
        className="tick"
        role="checkbox"
        aria-checked={done}
        aria-label={`完成：${task.title}`}
        onClick={() => onMove(done ? "todo" : "done")}
      >
        <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 8.5l3 3 6-7" /></svg>
      </button>
      <div>
        <button type="button" className="name" onClick={onEdit}>{task.title}</button>
        <p className="meta">
          {member && (
            <span>
              <span className="avatar tiny" style={{ background: member.color }}>{member.avatar}</span>
              {member.nickname}
            </span>
          )}
          {due && <span className={due.tone}>{due.tone === "late" ? `${due.text}到期` : due.text}</span>}
          {task.priority !== "normal" && !done && (
            <span className={task.priority}>{PRIORITY_LABEL[task.priority]}</span>
          )}
          {!done && (
            <button type="button" className="quiet" onClick={() => onMove(NEXT[task.status].to)}>
              {NEXT[task.status].label}
            </button>
          )}
        </p>
      </div>
    </li>
  );
}
