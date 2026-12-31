import { route } from "@/lib/http";

export const GET = route("public", ({ rt }) => {
  rt.db.prepare("SELECT 1").get();
  return { ok: true };
});
