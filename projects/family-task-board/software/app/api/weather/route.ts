import { route } from "@/lib/http";

export const GET = route("read", ({ rt }) => rt.weather.get());
