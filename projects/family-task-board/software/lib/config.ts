import path from "node:path";
import { z } from "zod";

const blankToUndefined = (v: unknown) =>
  typeof v === "string" && v.trim() === "" ? undefined : v;
const optional = z.preprocess(blankToUndefined, z.string().trim().optional());
const num = (min: number, max: number, fallback: number) =>
  z.preprocess(
    blankToUndefined,
    z.coerce.number().min(min).max(max).default(fallback),
  );
const optionalNum = (min: number, max: number) =>
  z.preprocess(blankToUndefined, z.coerce.number().min(min).max(max).optional());

/** 微信模板里每个字段填什么。键是模板的字段名，值是下面这些来源之一。 */
export const TEMPLATE_SOURCES = [
  "title",
  "assignee",
  "due",
  "priority",
  "hint",
] as const;
export type TemplateSource = (typeof TEMPLATE_SOURCES)[number];

const templateFields = z.preprocess(
  (v) => {
    const s = blankToUndefined(v);
    if (typeof s !== "string") {
      return { thing1: "title", thing2: "assignee", time3: "due", thing4: "hint" };
    }
    try {
      return JSON.parse(s);
    } catch {
      return s;
    }
  },
  z.record(z.string(), z.enum(TEMPLATE_SOURCES), {
    error: "必须是 JSON 对象，例如 {\"thing1\":\"title\"}",
  }),
);

const schema = z.object({
  PORT: num(1, 65535, 3000),
  HOST: z.preprocess(blankToUndefined, z.string().default("0.0.0.0")),
  DATABASE_PATH: z.preprocess(
    blankToUndefined,
    z.string().default("./data/board.db"),
  ),
  BOARD_TZ: z.preprocess(
    blankToUndefined,
    z
      .string()
      .default("Asia/Shanghai")
      .refine((tz) => {
        try {
          new Intl.DateTimeFormat("en", { timeZone: tz });
          return true;
        } catch {
          return false;
        }
      }, "不是有效的时区名"),
  ),
  ACCESS_PASSWORD: optional.refine((s) => !s || s.length >= 8, "至少 8 个字符"),
  DEVICE_TOKEN: optional.refine((s) => !s || s.length >= 16, "至少 16 个字符"),
  ALLOW_INSECURE_OPEN: optional,
  COOKIE_SECURE: optional,

  OPENWEATHER_API_KEY: optional,
  OPENWEATHER_LAT: optionalNum(-90, 90),
  OPENWEATHER_LON: optionalNum(-180, 180),
  OPENWEATHER_CITY: optional,
  OPENWEATHER_LABEL: optional,
  OPENWEATHER_BASE_URL: z.preprocess(
    blankToUndefined,
    z.url().default("https://api.openweathermap.org"),
  ),

  WECHAT_APP_ID: optional,
  WECHAT_APP_SECRET: optional,
  WECHAT_TEMPLATE_ID: optional,
  WECHAT_TEMPLATE_FIELDS: templateFields,
  WECHAT_TEMPLATE_URL: optional,
  WECHAT_BASE_URL: z.preprocess(
    blankToUndefined,
    z.url().default("https://api.weixin.qq.com"),
  ),
  REMIND_FROM_HOUR: num(0, 23, 9),
  REMIND_UNTIL_HOUR: num(1, 24, 21),
});

export type Config = ReturnType<typeof loadConfig>;

export function loadConfig(env: Record<string, string | undefined>) {
  const parsed = schema.safeParse(env);
  if (!parsed.success) {
    const lines = parsed.error.issues.map(
      (i) => `  ${i.path.join(".")}: ${i.message}`,
    );
    throw new Error(`环境变量有误：\n${lines.join("\n")}`);
  }
  const e = parsed.data;
  const hasPlace =
    e.OPENWEATHER_CITY !== undefined ||
    (e.OPENWEATHER_LAT !== undefined && e.OPENWEATHER_LON !== undefined);

  return {
    port: e.PORT,
    host: e.HOST,
    databasePath:
      e.DATABASE_PATH === ":memory:" ? ":memory:" : path.resolve(e.DATABASE_PATH),
    tz: e.BOARD_TZ,
    password: e.ACCESS_PASSWORD,
    deviceToken: e.DEVICE_TOKEN,
    /** 没有设密码时，只有显式允许才能开放访问 */
    allowOpen: e.ALLOW_INSECURE_OPEN === "1",
    cookieSecure: e.COOKIE_SECURE === "1",
    weather:
      e.OPENWEATHER_API_KEY && hasPlace
        ? {
            key: e.OPENWEATHER_API_KEY,
            lat: e.OPENWEATHER_LAT,
            lon: e.OPENWEATHER_LON,
            city: e.OPENWEATHER_CITY,
            label: e.OPENWEATHER_LABEL,
            baseUrl: e.OPENWEATHER_BASE_URL,
          }
        : null,
    wechat:
      e.WECHAT_APP_ID && e.WECHAT_APP_SECRET && e.WECHAT_TEMPLATE_ID
        ? {
            appId: e.WECHAT_APP_ID,
            secret: e.WECHAT_APP_SECRET,
            templateId: e.WECHAT_TEMPLATE_ID,
            fields: e.WECHAT_TEMPLATE_FIELDS,
            url: e.WECHAT_TEMPLATE_URL,
            baseUrl: e.WECHAT_BASE_URL,
          }
        : null,
    remindFromHour: e.REMIND_FROM_HOUR,
    remindUntilHour: e.REMIND_UNTIL_HOUR,
  };
}

export type WeatherConfig = NonNullable<Config["weather"]>;
export type WechatConfig = NonNullable<Config["wechat"]>;
