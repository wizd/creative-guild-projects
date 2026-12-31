import { memberPatchSchema } from "@/lib/board";
import { body, idParam, route } from "@/lib/http";

type Params = { id: string };

export const PATCH = route<Params>("user", async ({ req, params, rt }) =>
  rt.board.updateMember(idParam(params.id), await body(req, memberPatchSchema)),
);

export const DELETE = route<Params>("user", ({ params, rt }) =>
  rt.board.deleteMember(idParam(params.id)),
);
