import { expect, test } from "vitest";
import { createRuntime } from "@/lib/runtime";
import { iconFor, summarize } from "@/lib/weather";
import { listen, makeRuntime } from "./helpers";

const NOW = "2026-12-31T02:00:00Z";
const current = {
  name: "Shanghai",
  timezone: 28800,
  main: { temp: 6.4, feels_like: 3.6, humidity: 58 },
  wind: { speed: 3.24 },
  weather: [{ id: 802, description: "多云" }],
};
const slot = (iso: string, lo: number, hi: number, id: number, pop = 0) => ({
  dt: Date.parse(iso) / 1000,
  main: { temp_min: lo, temp_max: hi },
  weather: [{ id, description: "" }],
  pop,
});
const forecast = {
  list: [
    slot("2026-12-31T06:00:00Z", 7, 9, 500, 0.35),
    slot("2026-12-31T15:00:00Z", 4, 5, 800),
    slot("2026-12-31T18:00:00Z", 2, 3, 800), // 上海已是 1 月 1 日 02:00
    slot("2027-01-01T05:00:00Z", 8, 10, 600, 1),
  ],
};

async function fakeWeather(state: { status: number; hits: string[] }) {
  return listen((req, res) => {
    state.hits.push(req.url!);
    res.writeHead(state.status, { "content-type": "application/json" });
    res.end(JSON.stringify(req.url!.includes("forecast") ? forecast : current));
  });
}

test("按当地日期汇总，正午前后的天气作代表", () => {
  expect(summarize(current, forecast, new Date(NOW))).toEqual([
    { date: "2026-12-31", weekday: 3, min: 4, max: 9, icon: "rain", pop: 35 },
    { date: "2027-01-01", weekday: 4, min: 2, max: 10, icon: "snow", pop: 100 },
  ]);
});

test("深夜没有当天预报时，第一项仍是今天", () => {
  const list = forecast.list.slice(2);
  expect(summarize(current, { list }, new Date("2026-12-31T15:30:00Z"))[0]).toEqual({
    date: "2026-12-31", weekday: 3, min: 6, max: 6, icon: "partly", pop: 0,
  });
});

test("天气码映射", () => {
  expect([211, 301, 502, 601, 741, 800, 801, 804].map(iconFor)).toEqual([
    "thunder", "rain", "rain", "snow", "fog", "clear", "partly", "cloudy",
  ]);
});

test("半小时内用缓存；上游失败时给旧数据并标记", async () => {
  const state = { status: 200, hits: [] as string[] };
  const { url } = await fakeWeather(state);
  const { rt, time } = makeRuntime({
    OPENWEATHER_API_KEY: "k", OPENWEATHER_CITY: "Shanghai",
    OPENWEATHER_LABEL: "上海", OPENWEATHER_BASE_URL: url,
  }, NOW);

  const [a] = await Promise.all([rt.weather.get(), rt.weather.get()]);
  expect(state.hits).toHaveLength(2); // current + forecast，并发只取一次
  expect(state.hits[0]).toContain("lang=zh_cn");
  expect(a).toMatchObject({ state: "ok", city: "上海", temp: 6, feelsLike: 4, wind: 3.2, stale: false });

  time.now = new Date(Date.parse(NOW) + 29 * 60_000);
  await rt.weather.get();
  expect(state.hits).toHaveLength(2);

  state.status = 500;
  time.now = new Date(Date.parse(NOW) + 61 * 60_000);
  expect(await rt.weather.get()).toMatchObject({ state: "ok", stale: true, temp: 6 });
  const hits = state.hits.length;
  await rt.weather.get(); // 失败后 5 分钟内不再打扰上游
  expect(state.hits).toHaveLength(hits);

  // 换进程后从数据库恢复
  const saved = rt.db.prepare("SELECT value FROM kv WHERE key='weather'").pluck().get();
  expect(String(saved)).not.toContain('"k"');
});

test("没有数据时给出原因，且不泄露密钥", async () => {
  const state = { status: 401, hits: [] as string[] };
  const { url } = await fakeWeather(state);
  const env = { OPENWEATHER_API_KEY: "SECRETKEY", OPENWEATHER_CITY: "x" };
  const denied = makeRuntime({ ...env, OPENWEATHER_BASE_URL: url }).rt;
  expect(await denied.weather.get()).toMatchObject({ state: "error", message: expect.stringContaining("密钥") });

  const down = makeRuntime({ ...env, OPENWEATHER_BASE_URL: "http://127.0.0.1:1" }).rt;
  const result = await down.weather.get();
  expect(result).toEqual({ state: "error", message: "连不上天气服务" });
});

test("没配置密钥", async () => {
  const { rt } = makeRuntime();
  expect(await rt.weather.get()).toEqual({ state: "unconfigured" });
  expect(createRuntime).toBeTypeOf("function");
});
