import type { WeatherConfig } from "./config";
import { kvGet, kvSet, type Db } from "./db";
import { weekday } from "./dates";
import type { Weather, WeatherDay, WeatherIcon } from "./types";

const TTL_MS = 30 * 60_000;
const RETRY_MS = 5 * 60_000;
const DAYS = 5;

interface Condition {
  id: number;
  description: string;
}
interface Current {
  name: string;
  timezone: number;
  main: { temp: number; feels_like: number; humidity: number };
  wind: { speed: number };
  weather: Condition[];
}
interface Forecast {
  list: {
    dt: number;
    main: { temp_min: number; temp_max: number };
    weather: Condition[];
    pop?: number;
  }[];
}

/** https://openweathermap.org/weather-conditions */
export function iconFor(conditionId: number): WeatherIcon {
  if (conditionId < 300) return "thunder";
  if (conditionId < 600) return "rain";
  if (conditionId < 700) return "snow";
  if (conditionId < 800) return "fog";
  if (conditionId === 800) return "clear";
  if (conditionId <= 802) return "partly";
  return "cloudy";
}

/** 免费接口只有 3 小时粒度的预报，这里按当地日期汇总成每天 */
export function summarize(
  current: Current,
  forecast: Forecast,
  now: Date,
): WeatherDay[] {
  const localIso = (unix: number) =>
    new Date((unix + current.timezone) * 1000).toISOString();
  const today = localIso(now.getTime() / 1000).slice(0, 10);

  const byDate = new Map<string, Forecast["list"]>();
  for (const slot of forecast.list) {
    const date = localIso(slot.dt).slice(0, 10);
    if (date < today) continue;
    byDate.set(date, [...(byDate.get(date) ?? []), slot]);
  }
  // 深夜时当天可能已没有预报时段，仍要保证第一项是今天
  if (!byDate.has(today)) byDate.set(today, []);

  return [...byDate.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .slice(0, DAYS)
    .map(([date, slots]) => {
      const lows = slots.map((s) => s.main.temp_min);
      const highs = slots.map((s) => s.main.temp_max);
      if (date === today) {
        lows.push(current.main.temp);
        highs.push(current.main.temp);
      }
      const hoursFromNoon = (s: Forecast["list"][number]) =>
        Math.abs(Number(localIso(s.dt).slice(11, 13)) - 13);
      const noon = [...slots].sort(
        (a, b) => hoursFromNoon(a) - hoursFromNoon(b),
      )[0];
      return {
        date,
        weekday: weekday(date),
        min: Math.round(Math.min(...lows)),
        max: Math.round(Math.max(...highs)),
        icon: iconFor((noon ?? current).weather[0].id),
        pop: Math.round(Math.max(0, ...slots.map((s) => s.pop ?? 0)) * 100),
      };
    });
}

export class WeatherService {
  private cached: { at: number; weather: Weather & { state: "ok" } } | null = null;
  private nextFetch = 0;
  private lastError = "";
  private inflight: Promise<Weather> | null = null;
  private readonly place: string;

  constructor(
    private readonly db: Db,
    private readonly config: WeatherConfig | null,
    private readonly clock: () => Date = () => new Date(),
  ) {
    this.place = config
      ? JSON.stringify([config.lat, config.lon, config.city, config.label])
      : "";
    const saved = config && kvGet(db, "weather");
    if (saved) {
      const { place, at, weather } = JSON.parse(saved);
      if (place === this.place) {
        this.cached = { at, weather };
        this.nextFetch = at + TTL_MS;
      }
    }
  }

  /** 手头现有的数据，不等网络 */
  peek(): Weather {
    if (!this.config) return { state: "unconfigured" };
    if (this.cached) {
      const stale = this.clock().getTime() - this.cached.at > 2 * TTL_MS;
      return { ...this.cached.weather, stale };
    }
    return { state: "error", message: this.lastError || "正在获取天气" };
  }

  async get(): Promise<Weather> {
    if (!this.config || this.clock().getTime() < this.nextFetch) return this.peek();
    this.inflight ??= this.refresh(this.config).finally(() => {
      this.inflight = null;
    });
    return this.inflight;
  }

  private async refresh(config: WeatherConfig): Promise<Weather> {
    const now = this.clock();
    try {
      const [current, forecast] = await Promise.all([
        this.fetch<Current>(config, "weather"),
        this.fetch<Forecast>(config, "forecast"),
      ]);
      const weather = {
        state: "ok" as const,
        stale: false,
        updatedAt: now.toISOString(),
        city: config.label ?? current.name,
        temp: Math.round(current.main.temp),
        feelsLike: Math.round(current.main.feels_like),
        humidity: Math.round(current.main.humidity),
        wind: Math.round(current.wind.speed * 10) / 10,
        description: current.weather[0].description,
        icon: iconFor(current.weather[0].id),
        days: summarize(current, forecast, now),
      };
      this.cached = { at: now.getTime(), weather };
      this.nextFetch = now.getTime() + TTL_MS;
      this.lastError = "";
      kvSet(
        this.db,
        "weather",
        JSON.stringify({ place: this.place, at: now.getTime(), weather }),
      );
    } catch (err) {
      this.nextFetch = now.getTime() + RETRY_MS;
      this.lastError = err instanceof Error ? err.message : String(err);
      console.warn(`[weather] ${this.lastError}`);
    }
    return this.peek();
  }

  private async fetch<T>(config: WeatherConfig, path: string): Promise<T> {
    const url = new URL(`/data/2.5/${path}`, config.baseUrl);
    if (config.lat !== undefined && config.lon !== undefined) {
      url.searchParams.set("lat", String(config.lat));
      url.searchParams.set("lon", String(config.lon));
    } else {
      url.searchParams.set("q", config.city!);
    }
    url.searchParams.set("units", "metric");
    url.searchParams.set("lang", "zh_cn");
    url.searchParams.set("appid", config.key);

    let res: Response;
    try {
      res = await fetch(url, { signal: AbortSignal.timeout(8000) });
    } catch {
      // 原始错误可能带完整 URL（含密钥），不能外泄
      throw new Error("连不上天气服务");
    }
    if (res.status === 401) {
      throw new Error("天气服务拒绝了密钥（新密钥可能要等几小时才生效）");
    }
    if (res.status === 404) throw new Error("天气服务找不到这个城市");
    if (!res.ok) throw new Error(`天气服务返回 ${res.status}`);
    return (await res.json()) as T;
  }
}
