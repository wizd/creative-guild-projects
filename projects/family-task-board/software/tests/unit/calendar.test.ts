import { expect, test } from "vitest";
import { calendarFor, monthCalendar } from "@/lib/calendar";
import { addDays, isValidDate, localDate, tzOffsetMinutes, weekday } from "@/lib/dates";

const day = (y: number, m: number, d: number) => monthCalendar(y, m).days[d - 1];

test("已知的节日、节气与调休", () => {
  expect(day(2027, 2, 6)).toEqual({ d: 6, l: "春节", f: true, h: "off" });
  expect(day(2027, 2, 5).l).toBe("除夕");
  expect(day(2026, 12, 22).l).toBe("冬至");
  expect(day(2026, 9, 25).l).toBe("中秋节");
  expect(day(2026, 10, 1)).toEqual({ d: 1, l: "国庆", f: true, h: "off" });
  expect(day(2026, 12, 31)).toEqual({ d: 31, l: "廿三" });
});

test("闰月初一显示闰月名", () => {
  // 2025-07-25 是闰六月初一
  expect(day(2025, 7, 25).l).toBe("闰六月");
});

test("月份天数与首日星期", () => {
  expect(monthCalendar(2028, 2).days).toHaveLength(29);
  expect(monthCalendar(2026, 12).firstWeekday).toBe(1); // 周二
});

test("今天由看板时区决定", () => {
  const now = new Date("2026-12-31T16:30:00Z");
  expect(calendarFor(now, "Asia/Shanghai").today).toMatchObject({
    date: "2027-01-01",
    weekday: 4,
    lunarYear: "丙午马年",
    lunarDate: "冬月廿四",
    labels: ["元旦", "放假"],
  });
  expect(calendarFor(now, "America/New_York").today.date).toBe("2026-12-31");
});

test("日期工具", () => {
  expect(addDays("2026-12-31", 1)).toBe("2027-01-01");
  expect(addDays("2028-03-01", -1)).toBe("2028-02-29");
  expect(weekday("2026-12-31")).toBe(3);
  expect(isValidDate("2026-13-01")).toBe(false);
  expect(localDate(new Date("2026-12-31T16:00:00Z"), "Asia/Shanghai")).toBe("2027-01-01");
  const now = new Date("2026-07-01T00:00:00.500Z");
  expect(tzOffsetMinutes(now, "Asia/Shanghai")).toBe(480);
  expect(tzOffsetMinutes(now, "America/New_York")).toBe(-240);
  expect(tzOffsetMinutes(now, "Asia/Kolkata")).toBe(330);
});
