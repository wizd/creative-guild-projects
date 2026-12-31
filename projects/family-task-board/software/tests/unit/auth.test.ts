import { expect, test } from "vitest";
import { Auth, sameOrigin, SESSION_COOKIE } from "@/lib/auth";
import { loadConfig } from "@/lib/config";
import { makeRuntime } from "./helpers";

const cookie = (s: string) => ({ cookie: `other=1; ${SESSION_COOKIE}=${s}` });

test("登录换来的会话有效，篡改、过期、改密码后失效", () => {
  const { rt, time } = makeRuntime();
  const session = rt.auth.login("correct horse", "1.1.1.1");
  expect(rt.auth.identify(cookie(session))).toBe("user");
  expect(rt.auth.identify({})).toBeNull();

  const [expires, sig] = session.split(".");
  expect(rt.auth.identify(cookie(`${Number(expires) + 1}.${sig}`))).toBeNull();
  expect(rt.auth.identify(cookie("garbage"))).toBeNull();

  const changed = new Auth(rt.db, { ...rt.config, password: "new password" }, () => time.now);
  expect(changed.identify(cookie(session))).toBeNull();

  time.now = new Date(Number(expires) + 1);
  expect(rt.auth.identify(cookie(session))).toBeNull();
});

test("设备令牌", () => {
  const { rt } = makeRuntime();
  expect(rt.auth.identify({ authorization: "Bearer device-token-0123456789" })).toBe("device");
  expect(rt.auth.identify({ authorization: "Bearer nope" })).toBeNull();
  const none = makeRuntime({ DEVICE_TOKEN: "" }).rt;
  expect(none.auth.identify({ authorization: "Bearer undefined" })).toBeNull();
});

test("按来源 IP 限制试错", () => {
  const { rt, time } = makeRuntime();
  for (let i = 0; i < 10; i++) {
    expect(() => rt.auth.login("x", "1.1.1.1")).toThrow("密码不对");
  }
  expect(() => rt.auth.login("correct horse", "1.1.1.1")).toThrow("试错次数太多");
  expect(rt.auth.login("correct horse", "2.2.2.2")).toBeTruthy();
  time.now = new Date(time.now.getTime() + 10 * 60_000);
  expect(rt.auth.login("correct horse", "1.1.1.1")).toBeTruthy();
});

test("没设密码时，只有显式允许才开放", () => {
  expect(makeRuntime({ ACCESS_PASSWORD: "" }).rt.auth.identify({})).toBeNull();
  const open = makeRuntime({ ACCESS_PASSWORD: "", ALLOW_INSECURE_OPEN: "1" }).rt;
  expect(open.auth.identify({})).toBe("user");
  // 设了密码时，这个开关不起作用
  expect(makeRuntime({ ALLOW_INSECURE_OPEN: "1" }).rt.auth.identify({})).toBeNull();
});

test("同源检查", () => {
  expect(sameOrigin("http://board.lan:3000", "board.lan:3000")).toBe(true);
  expect(sameOrigin("http://evil.example", "board.lan:3000")).toBe(false);
  expect(sameOrigin("null", "board.lan:3000")).toBe(false);
  expect(sameOrigin(null, "board.lan:3000")).toBe(true);
});

test("配置错误会指出是哪一项", () => {
  expect(() => loadConfig({ ACCESS_PASSWORD: "short" })).toThrow(/ACCESS_PASSWORD: 至少 8/);
  expect(() => loadConfig({ BOARD_TZ: "Mars/Base" })).toThrow(/BOARD_TZ/);
  expect(() => loadConfig({ WECHAT_TEMPLATE_FIELDS: '{"thing1":"nope"}' })).toThrow(/WECHAT_TEMPLATE_FIELDS/);
  expect(() => loadConfig({ WECHAT_TEMPLATE_FIELDS: "{oops" })).toThrow(/WECHAT_TEMPLATE_FIELDS/);
  expect(loadConfig({ OPENWEATHER_API_KEY: "k" }).weather).toBeNull();
});
