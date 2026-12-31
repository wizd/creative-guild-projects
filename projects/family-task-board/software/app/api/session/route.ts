import { z } from "zod";
import { SESSION_COOKIE, SESSION_DAYS } from "@/lib/auth";
import { body, route } from "@/lib/http";

const cookie = (value: string, maxAge: number, secure: boolean) =>
  `${SESSION_COOKIE}=${value}; Path=/; HttpOnly; SameSite=Strict; Max-Age=${maxAge}${secure ? "; Secure" : ""}`;

export const POST = route("public", async ({ req, rt }) => {
  const { password } = await body(req, z.object({ password: z.string().max(200) }));
  const session = rt.auth.login(password, req.headers.get("x-board-ip") ?? "");
  return new Response(null, {
    status: 204,
    headers: {
      "set-cookie": cookie(session, SESSION_DAYS * 86_400, rt.config.cookieSecure),
    },
  });
});

export const DELETE = route("public", ({ rt }) => {
  return new Response(null, {
    status: 204,
    headers: { "set-cookie": cookie("", 0, rt.config.cookieSecure) },
  });
});
