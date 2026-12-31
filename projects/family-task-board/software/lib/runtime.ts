import { EventEmitter } from "node:events";
import { Auth } from "./auth";
import { Board } from "./board";
import { calendarFor } from "./calendar";
import { loadConfig, type Config } from "./config";
import { localDate, tzOffsetMinutes } from "./dates";
import { currentRev, openDb } from "./db";
import { ReminderService } from "./reminders";
import type { BoardEvent, Snapshot } from "./types";
import { WeatherService } from "./weather";
import { WechatClient } from "./wechat";

const DEVICE_TASK_LIMIT = 40;

export function createRuntime(
  config: Config,
  clock: () => Date = () => new Date(),
) {
  const db = openDb(config.databasePath);
  const bus = new EventEmitter().setMaxListeners(0);
  const emit = (event: BoardEvent) => void bus.emit("event", event);

  const board = new Board(db, emit, clock);
  const weather = new WeatherService(db, config.weather, clock);
  const reminders = new ReminderService(
    db,
    config,
    config.wechat && new WechatClient(config.wechat, clock),
    clock,
  );
  const auth = new Auth(db, config, clock);

  const calendarEvent = () => {
    const now = clock();
    return {
      t: "calendar" as const,
      calendar: calendarFor(now, config.tz),
      now: Math.floor(now.getTime() / 1000),
      tz: tzOffsetMinutes(now, config.tz),
    };
  };

  /** 看板时区里今天零点对应的 UTC 时刻 */
  const startOfToday = () => {
    const now = clock();
    const offset = tzOffsetMinutes(now, config.tz);
    const midnight = Date.parse(`${localDate(now, config.tz)}T00:00:00Z`);
    return new Date(midnight - offset * 60_000).toISOString();
  };

  const snapshot = (client: "browser" | "device"): Snapshot => {
    const { calendar, now, tz } = calendarEvent();
    return {
      t: "snapshot",
      v: 1,
      rev: currentRev(db),
      now,
      tz,
      members: board.listMembers(),
      tasks:
        client === "device"
          ? board.listTasksForDevice(startOfToday(), DEVICE_TASK_LIMIT)
          : board.listTasks(),
      calendar,
      weather: weather.peek(),
    };
  };

  return {
    config,
    db,
    board,
    weather,
    reminders,
    auth,
    snapshot,
    calendarEvent,
    today: () => localDate(clock(), config.tz),
    emit,
    subscribe(listener: (event: BoardEvent) => void) {
      bus.on("event", listener);
      return () => void bus.off("event", listener);
    },
  };
}

export type Runtime = ReturnType<typeof createRuntime>;

/**
 * Next 的路由和 server.ts 是两份独立打包的代码，模块级变量不共享，
 * 所以唯一实例挂在 globalThis 上。
 */
const slot = globalThis as typeof globalThis & { __familyBoard?: Runtime };

export function getRuntime(): Runtime {
  return (slot.__familyBoard ??= createRuntime(loadConfig(process.env)));
}
