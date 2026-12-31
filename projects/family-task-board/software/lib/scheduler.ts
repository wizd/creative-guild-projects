import type { Runtime } from "./runtime";

const TICK_MS = 60_000;
const REMINDER_EVERY = 10;

/** 每分钟一次：跨天推日历、刷新天气、到点发提醒 */
export function startScheduler(rt: Runtime) {
  let day = rt.today();
  let lastWeather = "";
  let ticks = 0;

  const tick = async () => {
    const today = rt.today();
    if (today !== day) {
      day = today;
      rt.emit(rt.calendarEvent());
    }
    const weather = await rt.weather.get();
    const text = JSON.stringify(weather);
    if (text !== lastWeather) {
      lastWeather = text;
      rt.emit({ t: "weather", weather });
    }
    if (ticks++ % REMINDER_EVERY === 0) await rt.reminders.tick();
  };
  const run = () => tick().catch((err) => console.error("[scheduler]", err));

  void run();
  const timer = setInterval(run, TICK_MS);
  return () => clearInterval(timer);
}
