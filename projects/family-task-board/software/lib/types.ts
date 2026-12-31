export const STATUSES = ["todo", "doing", "done"] as const;
export const PRIORITIES = ["low", "normal", "high"] as const;
export type Status = (typeof STATUSES)[number];
export type Priority = (typeof PRIORITIES)[number];

export interface Task {
  id: number;
  title: string;
  status: Status;
  priority: Priority;
  assigneeId: number | null;
  dueDate: string | null;
  completedAt: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface Member {
  id: number;
  nickname: string;
  avatar: string;
  color: string;
  wechatBound: boolean;
}

export interface CalendarDay {
  /** 当月第几天 */
  d: number;
  /** 格子里的小字：节日 > 节气 > 初一显示月名 > 农历日 */
  l: string;
  /** l 是节日或节气 */
  f?: true;
  /** 法定调休：off 放假，work 补班 */
  h?: "off" | "work";
}

export interface CalendarMonth {
  year: number;
  month: number;
  /** 1 号是周几，周一为 0 */
  firstWeekday: number;
  days: CalendarDay[];
}

export interface CalendarToday {
  date: string;
  /** 周一为 0 */
  weekday: number;
  /** 例：丙午马年 */
  lunarYear: string;
  /** 例：冬月廿三 */
  lunarDate: string;
  /** 节日、节气、调休名 */
  labels: string[];
}

export interface Calendar {
  today: CalendarToday;
  month: CalendarMonth;
}

export type WeatherIcon =
  | "clear"
  | "partly"
  | "cloudy"
  | "rain"
  | "thunder"
  | "snow"
  | "fog";

export interface WeatherDay {
  date: string;
  /** 周一为 0 */
  weekday: number;
  min: number;
  max: number;
  icon: WeatherIcon;
  /** 降水概率 0-100 */
  pop: number;
}

export type Weather =
  | { state: "unconfigured" }
  | { state: "error"; message: string }
  | {
      state: "ok";
      /** 上游失败，展示的是旧数据 */
      stale: boolean;
      updatedAt: string;
      city: string;
      temp: number;
      feelsLike: number;
      humidity: number;
      /** 米/秒 */
      wind: number;
      description: string;
      icon: WeatherIcon;
      days: WeatherDay[];
    };

export interface Snapshot {
  t: "snapshot";
  v: 1;
  rev: number;
  now: number;
  tz: number;
  members: Member[];
  tasks: Task[];
  calendar: Calendar;
  weather: Weather;
}

export type BoardEvent =
  | { t: "task.upsert"; rev: number; task: Task }
  | { t: "task.delete"; rev: number; id: number }
  | { t: "member.upsert"; rev: number; member: Member }
  | { t: "member.delete"; rev: number; id: number }
  | { t: "weather"; weather: Weather }
  | { t: "calendar"; calendar: Calendar; now: number; tz: number };

export interface Ack {
  t: "ack";
  ref: number;
  ok: boolean;
  error?: string;
}

export type ServerMessage = Snapshot | BoardEvent | Ack;
