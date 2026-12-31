import { monthCalendar } from "@/lib/calendar";
import { AppError } from "@/lib/errors";
import { route } from "@/lib/http";

export const GET = route("read", ({ req, rt }) => {
  const { calendar } = rt.calendarEvent();
  const month = new URL(req.url).searchParams.get("month");
  if (month === null) return calendar;
  const m = month.match(/^(19\d\d|20\d\d)-(0[1-9]|1[0-2])$/);
  if (!m) {
    throw new AppError(400, "invalid_month", "月份格式应为 YYYY-MM（1900–2099）");
  }
  return { today: calendar.today, month: monthCalendar(Number(m[1]), Number(m[2])) };
});
