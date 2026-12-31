import type { Config, TemplateSource } from "./config";
import { addDays, localParts } from "./dates";
import type { Db } from "./db";
import type { Priority } from "./types";

const MAX_ATTEMPTS = 3;
const PRIORITY_TEXT: Record<Priority, string> = {
  low: "不急",
  normal: "普通",
  high: "重要",
};
type Kind = "tomorrow" | "today" | "overdue";
const HINTS: Record<Kind, string> = {
  tomorrow: "明天到期，记得安排",
  today: "今天到期",
  overdue: "昨天就到期了，还没完成",
};

interface Due {
  taskId: number;
  memberId: number;
  title: string;
  priority: Priority;
  dueDate: string;
  nickname: string;
  openid: string;
  kind: Kind;
  attempts: number;
}

export interface Sender {
  sendTemplate(
    openid: string,
    values: Record<TemplateSource, string>,
  ): Promise<void>;
}

/**
 * 明天到期、今天到期、昨天到期（逾期只提醒一次）各发一条。
 * 只发给绑定了 openid 的负责人；失败最多试 3 次。
 */
export class ReminderService {
  private running: Promise<{ sent: number; failed: number }> | null = null;

  constructor(
    private readonly db: Db,
    private readonly config: Pick<
      Config,
      "tz" | "remindFromHour" | "remindUntilHour"
    >,
    private readonly sender: Sender | null,
    private readonly clock: () => Date = () => new Date(),
  ) {}

  /** 定时调用：只在白天的提醒时段内发送 */
  async tick() {
    const { hour } = localParts(this.clock(), this.config.tz);
    if (hour < this.config.remindFromHour || hour >= this.config.remindUntilHour) {
      return { sent: 0, failed: 0 };
    }
    return this.run();
  }

  /** 并发调用共用同一次执行，避免重复发送 */
  run() {
    this.running ??= this.sendDue().finally(() => {
      this.running = null;
    });
    return this.running;
  }

  status() {
    return {
      configured: this.sender !== null,
      fromHour: this.config.remindFromHour,
      untilHour: this.config.remindUntilHour,
      recent: this.db
        .prepare(
          `SELECT r.task_id AS taskId, t.title, m.nickname, r.kind, r.due_date AS dueDate,
                  r.status, r.attempts, r.error, r.updated_at AS updatedAt
           FROM reminders r JOIN tasks t ON t.id = r.task_id JOIN members m ON m.id = r.member_id
           ORDER BY r.updated_at DESC LIMIT 20`,
        )
        .all(),
    };
  }

  private due(): Due[] {
    const { date: today } = localParts(this.clock(), this.config.tz);
    return this.db
      .prepare(
        `WITH due AS (
           SELECT t.id AS taskId, m.id AS memberId, t.title, t.priority, t.due_date AS dueDate,
                  m.nickname, m.wechat_openid AS openid,
                  CASE t.due_date WHEN @tomorrow THEN 'tomorrow' WHEN @today THEN 'today'
                                  ELSE 'overdue' END AS kind
           FROM tasks t JOIN members m ON m.id = t.assignee_id
           WHERE t.status <> 'done' AND m.wechat_openid IS NOT NULL
             AND t.due_date IN (@tomorrow, @today, @yesterday)
         )
         SELECT due.*, COALESCE(r.attempts, 0) AS attempts
         FROM due LEFT JOIN reminders r
           ON r.task_id = due.taskId AND r.member_id = due.memberId
          AND r.kind = due.kind AND r.due_date = due.dueDate
         WHERE r.task_id IS NULL OR (r.status = 'failed' AND r.attempts < @max)
         ORDER BY due.dueDate, due.taskId`,
      )
      .all({
        today,
        tomorrow: addDays(today, 1),
        yesterday: addDays(today, -1),
        max: MAX_ATTEMPTS,
      }) as Due[];
  }

  private async sendDue() {
    let sent = 0;
    let failed = 0;
    if (!this.sender) return { sent, failed };
    for (const d of this.due()) {
      let error: string | null = null;
      try {
        await this.sender.sendTemplate(d.openid, {
          title: d.title,
          assignee: d.nickname,
          due: d.dueDate,
          priority: PRIORITY_TEXT[d.priority],
          hint: HINTS[d.kind],
        });
        sent++;
      } catch (err) {
        error = err instanceof Error ? err.message : String(err);
        failed++;
        console.warn(`[wechat] 任务 ${d.taskId} 提醒失败：${error}`);
      }
      // 发送期间任务或成员可能已被删除，用 SELECT 过滤以免外键报错
      this.db
        .prepare(
          `INSERT INTO reminders
           SELECT t.id, m.id, @kind, @dueDate, @status, @attempts, @error, @now
           FROM tasks t, members m WHERE t.id = @taskId AND m.id = @memberId
           ON CONFLICT DO UPDATE SET status = excluded.status, attempts = excluded.attempts,
             error = excluded.error, updated_at = excluded.updated_at`,
        )
        .run({
          taskId: d.taskId,
          memberId: d.memberId,
          kind: d.kind,
          dueDate: d.dueDate,
          status: error ? "failed" : "sent",
          attempts: d.attempts + 1,
          error,
          now: this.clock().toISOString(),
        });
    }
    return { sent, failed };
  }
}
