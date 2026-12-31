import { HolidayUtil, Solar } from "lunar-typescript";
import { localDate, weekday } from "./dates";
import type { Calendar, CalendarDay, CalendarMonth } from "./types";

/** 库里的公历节日很全，格子里只放家里会在意的 */
const SOLAR_FESTIVALS: Record<string, string> = {
  元旦节: "元旦",
  妇女节: "妇女节",
  劳动节: "劳动节",
  青年节: "青年节",
  儿童节: "儿童节",
  教师节: "教师节",
  国庆节: "国庆",
};
const LUNAR_FESTIVALS = new Set([
  "春节",
  "元宵节",
  "端午节",
  "七夕节",
  "中元节",
  "中秋节",
  "重阳节",
  "腊八节",
  "除夕",
]);

function describe(y: number, m: number, d: number) {
  const solar = Solar.fromYmd(y, m, d);
  const lunar = solar.getLunar();
  const festivals = [
    ...lunar.getFestivals().filter((f) => LUNAR_FESTIVALS.has(f)),
    ...solar.getFestivals().flatMap((f) => SOLAR_FESTIVALS[f] ?? []),
  ];
  const term = lunar.getJieQi();
  return { lunar, special: term ? [...festivals, term] : festivals };
}

export function monthCalendar(year: number, month: number): CalendarMonth {
  const count = new Date(Date.UTC(year, month, 0)).getUTCDate();
  const days: CalendarDay[] = [];
  for (let d = 1; d <= count; d++) {
    const { lunar, special } = describe(year, month, d);
    const holiday = HolidayUtil.getHoliday(year, month, d);
    days.push({
      d,
      l:
        special[0] ??
        (lunar.getDay() === 1
          ? `${lunar.getMonthInChinese()}月`
          : lunar.getDayInChinese()),
      ...(special.length > 0 && { f: true as const }),
      ...(holiday && { h: holiday.isWork() ? ("work" as const) : ("off" as const) }),
    });
  }
  const first = `${year}-${String(month).padStart(2, "0")}-01`;
  return { year, month, firstWeekday: weekday(first), days };
}

export function calendarFor(now: Date, tz: string): Calendar {
  const date = localDate(now, tz);
  const [y, m, d] = date.split("-").map(Number);
  const { lunar, special } = describe(y, m, d);
  const holiday = HolidayUtil.getHoliday(y, m, d);
  return {
    today: {
      date,
      weekday: weekday(date),
      lunarYear: `${lunar.getYearInGanZhi()}${lunar.getYearShengXiao()}年`,
      lunarDate: `${lunar.getMonthInChinese()}月${lunar.getDayInChinese()}`,
      labels: holiday
        ? [...special, holiday.isWork() ? "调休上班" : "放假"]
        : special,
    },
    month: monthCalendar(y, m),
  };
}
