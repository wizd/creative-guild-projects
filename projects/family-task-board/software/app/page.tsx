import { headers } from "next/headers";
import { BoardApp } from "@/components/BoardApp";
import { Login } from "@/components/Login";
import { getRuntime } from "@/lib/runtime";

export default async function Page() {
  const rt = getRuntime();
  const cookie = (await headers()).get("cookie") ?? undefined;
  if (rt.auth.identify({ cookie }) !== "user") return <Login />;
  return <BoardApp initial={rt.snapshot("browser")} canLogout={!rt.auth.open} />;
}
