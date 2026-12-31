import { z } from "zod";
import { taskCreateSchema } from "@/lib/board";
import { body, route } from "@/lib/http";
import { STATUSES } from "@/lib/types";

const query = z.object({
  status: z.enum(STATUSES).optional(),
  assigneeId: z.coerce.number().int().positive().optional(),
});

export const GET = route("read", ({ req, rt }) =>
  rt.board.listTasks(
    query.parse(Object.fromEntries(new URL(req.url).searchParams)),
  ),
);

export const POST = route("user", async ({ req, rt }) =>
  Response.json(rt.board.createTask(await body(req, taskCreateSchema)), {
    status: 201,
  }),
);
