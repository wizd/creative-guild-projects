// 用真实的后端代码生成固件测试用的快照：pnpm fixtures
import { mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { loadConfig } from "../lib/config";
import { createRuntime } from "../lib/runtime";

const now = new Date("2026-12-31T02:00:00Z");
const day = (date: string, weekday: number, min: number, max: number, icon: string, pop: number) => ({
  date, weekday, min, max, icon, pop,
});
const env = { OPENWEATHER_API_KEY: "x", OPENWEATHER_CITY: "x", DATABASE_PATH: ":memory:" };
const rt = createRuntime(loadConfig(env), () => now);

const dad = rt.board.createMember({ nickname: "爸爸", avatar: "👨", color: "#2f6f9f", wechatOpenid: null });
const mom = rt.board.createMember({ nickname: "妈妈", avatar: "👩", color: "#b4483a", wechatOpenid: null });
const kid = rt.board.createMember({ nickname: "小满", avatar: "👧", color: "#2e7d5b", wechatOpenid: null });
const add = (title: string, assigneeId: number | null, dueDate: string | null, o = {}) =>
  rt.board.createTask({ title, assigneeId, dueDate, status: "todo", priority: "normal", ...o });
add("买牛奶和鸡蛋", dad.id, "2026-12-31", { priority: "high" });
add("还图书馆的书", kid.id, "2026-12-30");
add("给阳台的花浇水🌱", mom.id, "2027-01-01");
add("把储藏室里去年夏天买的电风扇拆开洗干净再收进箱子", null, "2027-01-03", { priority: "low" });
add("数学口算两页", kid.id, "2026-12-31", { status: "doing" });
add("倒垃圾", dad.id, null, { status: "done" });

const snapshot = {
  ...rt.snapshot("device"),
  weather: {
    state: "ok", stale: false, updatedAt: now.toISOString(), city: "上海",
    temp: 6, feelsLike: 4, humidity: 58, wind: 3.2, description: "多云", icon: "partly",
    days: [
      day("2026-12-31", 3, 4, 9, "partly", 10), day("2027-01-01", 4, 3, 7, "rain", 60),
      day("2027-01-02", 5, -2, 3, "snow", 80), day("2027-01-03", 6, 0, 6, "fog", 20),
      day("2027-01-04", 0, 2, 11, "clear", 0),
    ],
  },
};
const dir = path.resolve(import.meta.dirname, "../../firmware/host_test/fixtures");
mkdirSync(dir, { recursive: true });
writeFileSync(path.join(dir, "snapshot.json"), JSON.stringify(snapshot));
rt.db.close();
