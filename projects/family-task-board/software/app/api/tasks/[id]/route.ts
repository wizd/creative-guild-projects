import { taskPatchSchema } from "@/lib/board";
import { body, idParam, route } from "@/lib/http";

type Params = { id: string };

export const GET = route<Params>("read", ({ params, rt }) =>
  rt.board.getTask(idParam(params.id)),
);

export const PATCH = route<Params>("user", async ({ req, params, rt }) =>
  rt.board.updateTask(idParam(params.id), await body(req, taskPatchSchema)),
);

export const DELETE = route<Params>("user", ({ params, rt }) =>
  rt.board.deleteTask(idParam(params.id)),
);
