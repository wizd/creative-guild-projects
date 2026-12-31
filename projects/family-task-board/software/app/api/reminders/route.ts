import { AppError } from "@/lib/errors";
import { route } from "@/lib/http";

export const GET = route("user", ({ rt }) => rt.reminders.status());

export const POST = route("user", ({ rt }) => {
  if (!rt.config.wechat) {
    throw new AppError(409, "wechat_unconfigured", "还没有配置微信服务号");
  }
  return rt.reminders.run();
});
