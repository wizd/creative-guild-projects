import { z } from "zod";
import { bumpRev, type Db } from "./db";
import { isValidDate } from "./dates";
import { AppError, notFound } from "./errors";
import {
  PRIORITIES,
  STATUSES,
  type BoardEvent,
  type Member,
  type Status,
  type Task,
} from "./types";

const id = z.number().int().positive();
const graphemes = new Intl.Segmenter("zh", { granularity: "grapheme" });

const title = z
  .string()
  .transform((s) => s.replace(/\s+/g, " ").trim())
  .pipe(z.string().min(1, "标题不能为空").max(80, "标题最多 80 个字"));
const dueDate = z.string().refine(isValidDate, "日期格式应为 YYYY-MM-DD").nullable();

export const taskCreateSchema = z.strictObject({
  title,
  status: z.enum(STATUSES).default("todo"),
  priority: z.enum(PRIORITIES).default("normal"),
  assigneeId: id.nullable().default(null),
  dueDate: dueDate.default(null),
});
export const taskPatchSchema = z
  .strictObject({
    title: title.optional(),
    status: z.enum(STATUSES).optional(),
    priority: z.enum(PRIORITIES).optional(),
    assigneeId: id.nullable().optional(),
    dueDate: dueDate.optional(),
  })
  .refine((o) => Object.keys(o).length > 0, "没有要修改的内容");

const nickname = z
  .string()
  .trim()
  .min(1, "昵称不能为空")
  .max(12, "昵称最多 12 个字");
const avatar = z
  .string()
  .trim()
  .max(32)
  .refine((s) => [...graphemes.segment(s)].length === 1, "头像只能是一个字符或表情");
const color = z.string().regex(/^#[0-9a-f]{6}$/i, "颜色格式应为 #rrggbb");
const wechatOpenid = z
  .string()
  .trim()
  .regex(/^[A-Za-z0-9_-]{10,64}$/, "openid 格式不对")
  .nullable();

export const memberCreateSchema = z.strictObject({
  nickname,
  avatar: avatar.default("🙂"),
  color: color.default("#3b7ea1"),
  wechatOpenid: wechatOpenid.default(null),
});
export const memberPatchSchema = z
  .strictObject({
    nickname: nickname.optional(),
    avatar: avatar.optional(),
    color: color.optional(),
    wechatOpenid: wechatOpenid.optional(),
  })
  .refine((o) => Object.keys(o).length > 0, "没有要修改的内容");

export type TaskCreate = z.infer<typeof taskCreateSchema>;
export type TaskPatch = z.infer<typeof taskPatchSchema>;
export type MemberCreate = z.infer<typeof memberCreateSchema>;
export type MemberPatch = z.infer<typeof memberPatchSchema>;

const TASK_COLS = `id, title, status, priority, assignee_id AS assigneeId,
  due_date AS dueDate, completed_at AS completedAt,
  created_at AS createdAt, updated_at AS updatedAt`;
const MEMBER_COLS = `id, nickname, avatar, color, wechat_openid IS NOT NULL AS wechatBound`;
/** 未完成在前；其中逾期/临近的在前，同一天按优先级 */
const TASK_ORDER = `ORDER BY status = 'done', due_date IS NULL, due_date,
  CASE priority WHEN 'high' THEN 0 WHEN 'normal' THEN 1 ELSE 2 END, id`;

const toMember = (row: unknown): Member => {
  const r = row as Omit<Member, "wechatBound"> & { wechatBound: number };
  return { ...r, wechatBound: r.wechatBound === 1 };
};

/** 看板的读写。每次写入恰好加一个版本号并发出一个事件。 */
export class Board {
  constructor(
    private readonly db: Db,
    private readonly emit: (event: BoardEvent) => void,
    private readonly clock: () => Date = () => new Date(),
  ) {}

  listTasks(filter: { status?: Status; assigneeId?: number } = {}): Task[] {
    return this.db
      .prepare(
        `SELECT ${TASK_COLS} FROM tasks
         WHERE (@status IS NULL OR status = @status)
           AND (@assigneeId IS NULL OR assignee_id = @assigneeId) ${TASK_ORDER}`,
      )
      .all({
        status: filter.status ?? null,
        assigneeId: filter.assigneeId ?? null,
      }) as Task[];
  }

  /** 设备屏幕小、内存有限：只给未完成的和 since 之后完成的 */
  listTasksForDevice(since: string, limit: number): Task[] {
    return this.db
      .prepare(
        `SELECT ${TASK_COLS} FROM tasks
         WHERE status <> 'done' OR completed_at >= ? ${TASK_ORDER} LIMIT ?`,
      )
      .all(since, limit) as Task[];
  }

  getTask(taskId: number): Task {
    const row = this.db
      .prepare(`SELECT ${TASK_COLS} FROM tasks WHERE id = ?`)
      .get(taskId);
    if (!row) throw notFound("任务");
    return row as Task;
  }

  createTask(input: TaskCreate): Task {
    const now = this.clock().toISOString();
    return this.write(() => {
      this.checkAssignee(input.assigneeId);
      const { lastInsertRowid } = this.db
        .prepare(
          `INSERT INTO tasks (title, status, priority, assignee_id, due_date, completed_at, created_at, updated_at)
           VALUES (@title, @status, @priority, @assigneeId, @dueDate, @completedAt, @now, @now)`,
        )
        .run({ ...input, completedAt: input.status === "done" ? now : null, now });
      const task = this.getTask(Number(lastInsertRowid));
      return [task, (rev) => ({ t: "task.upsert", rev, task })];
    });
  }

  updateTask(taskId: number, patch: TaskPatch): Task {
    const now = this.clock().toISOString();
    return this.write(() => {
      const before = this.getTask(taskId);
      if (patch.assigneeId !== undefined) this.checkAssignee(patch.assigneeId);
      const next = { ...before, ...patch };
      const completedAt =
        next.status === "done" ? (before.completedAt ?? now) : null;
      this.db
        .prepare(
          `UPDATE tasks SET title = @title, status = @status, priority = @priority,
             assignee_id = @assigneeId, due_date = @dueDate,
             completed_at = @completedAt, updated_at = @now
           WHERE id = @id`,
        )
        .run({
          id: taskId,
          title: next.title,
          status: next.status,
          priority: next.priority,
          assigneeId: next.assigneeId,
          dueDate: next.dueDate,
          completedAt,
          now,
        });
      const task = this.getTask(taskId);
      return [task, (rev) => ({ t: "task.upsert", rev, task })];
    });
  }

  deleteTask(taskId: number) {
    this.write(() => {
      this.getTask(taskId);
      this.db.prepare("DELETE FROM tasks WHERE id = ?").run(taskId);
      return [undefined, (rev) => ({ t: "task.delete", rev, id: taskId })];
    });
  }

  listMembers(): Member[] {
    return this.db
      .prepare(`SELECT ${MEMBER_COLS} FROM members ORDER BY id`)
      .all()
      .map(toMember);
  }

  getMember(memberId: number): Member {
    const row = this.db
      .prepare(`SELECT ${MEMBER_COLS} FROM members WHERE id = ?`)
      .get(memberId);
    if (!row) throw notFound("成员");
    return toMember(row);
  }

  createMember(input: MemberCreate): Member {
    return this.write(() => {
      const { lastInsertRowid } = this.db
        .prepare(
          `INSERT INTO members (nickname, avatar, color, wechat_openid, created_at)
           VALUES (@nickname, @avatar, @color, @wechatOpenid, @now)`,
        )
        .run({ ...input, now: this.clock().toISOString() });
      const member = this.getMember(Number(lastInsertRowid));
      return [member, (rev) => ({ t: "member.upsert", rev, member })];
    });
  }

  updateMember(memberId: number, patch: MemberPatch): Member {
    return this.write(() => {
      const next = { ...this.getMember(memberId), ...patch };
      this.db
        .prepare(
          "UPDATE members SET nickname = ?, avatar = ?, color = ? WHERE id = ?",
        )
        .run(next.nickname, next.avatar, next.color, memberId);
      if (patch.wechatOpenid !== undefined) {
        this.db
          .prepare("UPDATE members SET wechat_openid = ? WHERE id = ?")
          .run(patch.wechatOpenid, memberId);
      }
      const member = this.getMember(memberId);
      return [member, (rev) => ({ t: "member.upsert", rev, member })];
    });
  }

  deleteMember(memberId: number) {
    this.write(() => {
      this.getMember(memberId);
      this.db.prepare("DELETE FROM members WHERE id = ?").run(memberId);
      return [undefined, (rev) => ({ t: "member.delete", rev, id: memberId })];
    });
  }

  private checkAssignee(memberId: number | null) {
    if (memberId === null) return;
    const exists = this.db
      .prepare("SELECT 1 FROM members WHERE id = ?")
      .get(memberId);
    if (!exists) {
      throw new AppError(400, "unknown_assignee", "负责人不存在");
    }
  }

  /** 事件在事务提交后才发出，订阅者看到的一定是已落盘的状态 */
  private write<T>(work: () => [T, (rev: number) => BoardEvent]): T {
    const [result, event] = this.db.transaction(() => {
      const [value, makeEvent] = work();
      return [value, makeEvent(bumpRev(this.db))] as const;
    })();
    this.emit(event);
    return result;
  }
}
