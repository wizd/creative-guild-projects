import { memberCreateSchema } from "@/lib/board";
import { body, route } from "@/lib/http";

export const GET = route("read", ({ rt }) => rt.board.listMembers());

export const POST = route("user", async ({ req, rt }) =>
  Response.json(rt.board.createMember(await body(req, memberCreateSchema)), {
    status: 201,
  }),
);
