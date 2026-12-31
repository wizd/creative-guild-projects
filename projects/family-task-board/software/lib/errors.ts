export class AppError extends Error {
  override readonly name = "AppError";

  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly details?: unknown,
  ) {
    super(message);
  }
}

/** Next 路由与 server.ts 各自打包了一份 AppError，instanceof 跨包不成立，所以看 name */
export const isAppError = (err: unknown): err is AppError =>
  err instanceof Error && err.name === "AppError";

export const notFound = (what: string) =>
  new AppError(404, "not_found", `${what}不存在`);
