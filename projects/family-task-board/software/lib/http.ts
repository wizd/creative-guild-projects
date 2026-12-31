import { z } from "zod";
import { sameOrigin } from "./auth";
import { AppError, isAppError } from "./errors";
import { getRuntime, type Runtime } from "./runtime";

type Handler<P> = (ctx: {
  req: Request;
  params: P;
  rt: Runtime;
}) => unknown | Promise<unknown>;

const errorResponse = (err: unknown) => {
  if (isAppError(err)) {
    const { code, message, details } = err;
    return Response.json({ error: { code, message, details } }, { status: err.status });
  }
  if (err instanceof z.ZodError) {
    return Response.json(
      {
        error: {
          code: "invalid_input",
          message: err.issues[0].message,
          details: err.issues.map((i) => ({
            path: i.path.join("."),
            message: i.message,
          })),
        },
      },
      { status: 400 },
    );
  }
  console.error("[api]", err);
  return Response.json(
    { error: { code: "internal", message: "服务器内部错误" } },
    { status: 500 },
  );
};

/** access：public 免登录；read 登录用户或设备；user 仅登录用户 */
export function route<P = Record<string, never>>(
  access: "public" | "read" | "user",
  handler: Handler<P>,
) {
  return async (req: Request, ctx: { params: Promise<P> }) => {
    try {
      const rt = getRuntime();
      if (
        req.method !== "GET" &&
        !sameOrigin(req.headers.get("origin"), req.headers.get("host"))
      ) {
        throw new AppError(403, "bad_origin", "请求来源不对");
      }
      if (access !== "public") {
        const who = rt.auth.identify({
          cookie: req.headers.get("cookie") ?? undefined,
          authorization: req.headers.get("authorization") ?? undefined,
        });
        if (!who) throw new AppError(401, "unauthorized", "请先登录");
        if (who === "device" && access === "user") {
          throw new AppError(403, "read_only", "设备令牌只能读取");
        }
      }
      const result = await handler({ req, params: await ctx.params, rt });
      if (result instanceof Response) return result;
      return result === undefined
        ? new Response(null, { status: 204 })
        : Response.json(result);
    } catch (err) {
      return errorResponse(err);
    }
  };
}

export async function body<T extends z.ZodType>(
  req: Request,
  schema: T,
): Promise<z.infer<T>> {
  let raw: unknown;
  try {
    raw = await req.json();
  } catch {
    throw new AppError(400, "invalid_json", "请求体不是有效的 JSON");
  }
  return schema.parse(raw);
}

export function idParam(value: string): number {
  if (!/^[1-9]\d{0,9}$/.test(value)) {
    throw new AppError(400, "invalid_id", "编号不对");
  }
  return Number(value);
}
