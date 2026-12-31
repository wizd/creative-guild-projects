"use client";
import { useEffect, useState } from "react";
import { WEEKDAYS } from "@/lib/state";
import type { Calendar, CalendarMonth, Task } from "@/lib/types";
import { api } from "./api";

const pad = (n: number) => String(n).padStart(2, "0");

export function MonthView({
  calendar,
  tasks,
  selected,
  onSelect,
}: {
  calendar: Calendar;
  tasks: Task[];
  selected: string | null;
  onSelect: (date: string) => void;
}) {
  const [offset, setOffset] = useState(0);
  const [other, setOther] = useState<CalendarMonth | null>(null);
  const base = calendar.month;
  const target = new Date(Date.UTC(base.year, base.month - 1 + offset, 1)).toISOString().slice(0, 7);

  useEffect(() => {
    if (offset === 0) return;
    let stale = false;
    api<Calendar>("GET", `/api/calendar?month=${target}`).then(
      (c) => !stale && setOther(c.month),
      () => {},
    );
    return () => void (stale = true);
  }, [offset, target]);

  const month = offset === 0 ? base : other;
  const due = new Set(tasks.filter((t) => t.status !== "done").map((t) => t.dueDate));

  return (
    <section className="month" aria-label="日历">
      <header>
        <button type="button" className="quiet" aria-label="上个月" onClick={() => setOffset(offset - 1)}>‹</button>
        <button type="button" className="quiet month-name" onClick={() => setOffset(0)}>
          {Number(target.slice(0, 4))}年{Number(target.slice(5))}月
        </button>
        <button type="button" className="quiet" aria-label="下个月" onClick={() => setOffset(offset + 1)}>›</button>
      </header>
      <div className="grid">
        {WEEKDAYS.map((w) => <span key={w} className="weekday">{w}</span>)}
        {month?.days.map((day) => {
          const date = `${month.year}-${pad(month.month)}-${pad(day.d)}`;
          return (
            <button
              key={date}
              type="button"
              className="day"
              style={day.d === 1 ? { gridColumnStart: month.firstWeekday + 1 } : undefined}
              data-today={date === calendar.today.date || undefined}
              data-festival={day.f}
              data-holiday={day.h}
              aria-pressed={date === selected}
              aria-label={`${month.month}月${day.d}日 ${day.l}${due.has(date) ? "，有任务到期" : ""}`}
              onClick={() => onSelect(date)}
            >
              <b>{day.d}</b>
              <small>{day.l}</small>
              {day.h && <i>{day.h === "off" ? "休" : "班"}</i>}
              {due.has(date) && <em />}
            </button>
          );
        })}
      </div>
    </section>
  );
}
