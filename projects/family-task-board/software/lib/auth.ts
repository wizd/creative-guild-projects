import { createHash, createHmac, randomBytes, timingSafeEqual } from "node:crypto";
import type { Config } from "./config";
import { kvGet, kvSet, type Db } from "./db";
import { AppError } from "./errors";

export const SESSION_COOKIE = "board_session";
export const SESSION_DAYS = 90;
const WINDOW_MS = 10 * 60_000;
const MAX_FAILURES = 10;

export type Principal = "user" | "device";

const digest = (s: string) => createHash("sha256").update(s).digest();
/** 先哈希再比较：长度不同也不会提前返回 */
const safeEqual = (a: string, b: string) => timingSafeEqual(digest(a), digest(b));

export class Auth {
  private readonly key: Buffer;
  private readonly failures = new Map<string, number[]>();

  constructor(
    db: Db,
    private readonly config: Pick<Config, "password" | "deviceToken" | "allowOpen">,
    private readonly clock: () => Date = () => new Date(),
  ) {
    let secret = kvGet(db, "session_secret");
    if (!secret) {
      secret = randomBytes(32).toString("hex");
      kvSet(db, "session_secret", secret);
    }
    // 密码参与派生：改密码后旧会话全部失效
    this.key = createHmac("sha256", secret).update(config.password ?? "").digest();
  }

  get open(): boolean {
    return !this.config.password && this.config.allowOpen;
  }

  login(password: string, ip: string): string {
    const now = this.clock().getTime();
    const recent = (this.failures.get(ip) ?? []).filter((t) => now - t < WINDOW_MS);
    if (recent.length >= MAX_FAILURES) {
      throw new AppError(429, "too_many_attempts", "试错次数太多，10 分钟后再来");
    }
    if (!this.config.password || !safeEqual(password, this.config.password)) {
      if (this.failures.size > 1000) this.failures.clear();
      this.failures.set(ip, [...recent, now]);
      throw new AppError(401, "wrong_password", "密码不对");
    }
    this.failures.delete(ip);
    const expires = String(now + SESSION_DAYS * 86_400_000);
    return `${expires}.${this.sign(expires)}`;
  }

  identify(headers: { cookie?: string; authorization?: string }): Principal | null {
    const bearer = headers.authorization?.match(/^Bearer (.+)$/i)?.[1];
    if (bearer !== undefined) {
      return this.config.deviceToken && safeEqual(bearer, this.config.deviceToken)
        ? "device"
        : null;
    }
    if (this.open) return "user";
    const session = headers.cookie
      ?.split(/;\s*/)
      .find((c) => c.startsWith(`${SESSION_COOKIE}=`))
      ?.slice(SESSION_COOKIE.length + 1);
    return session && this.validSession(session) ? "user" : null;
  }

  private validSession(session: string): boolean {
    const [expires, signature] = session.split(".");
    return (
      !!expires &&
      !!signature &&
      safeEqual(signature, this.sign(expires)) &&
      Number(expires) > this.clock().getTime()
    );
  }

  private sign(expires: string) {
    return createHmac("sha256", this.key).update(expires).digest("base64url");
  }
}

/** 浏览器发来的写请求和 WebSocket 必须来自本站页面 */
export function sameOrigin(origin: string | null | undefined, host: string | null | undefined) {
  if (!origin) return true; // 非浏览器客户端不带 Origin
  try {
    return new URL(origin).host === host;
  } catch {
    return false;
  }
}
