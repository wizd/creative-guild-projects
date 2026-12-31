import { route } from "@/lib/http";

export const GET = route("read", ({ req, rt }) =>
  rt.snapshot(
    new URL(req.url).searchParams.get("client") === "device" ? "device" : "browser",
  ),
);
