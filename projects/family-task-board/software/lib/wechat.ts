import type { TemplateSource, WechatConfig } from "./config";

/** access_token 失效类错误码：换一次新 token 再试 */
const TOKEN_ERRORS = new Set([40001, 40014, 42001]);

/** 模板字段按类型有长度限制，超了整条消息会被拒（47003） */
export function clampField(name: string, value: string): string {
  const limit = name.startsWith("thing")
    ? 20
    : name.startsWith("phrase")
      ? 5
      : name.startsWith("character_string")
        ? 32
        : Infinity;
  const chars = [...value];
  if (chars.length <= limit) return value;
  return limit <= 5
    ? chars.slice(0, limit).join("")
    : `${chars.slice(0, limit - 1).join("")}…`;
}

export class WechatClient {
  private token: { value: string; expiresAt: number } | null = null;

  constructor(
    private readonly config: WechatConfig,
    private readonly clock: () => Date = () => new Date(),
  ) {}

  async sendTemplate(openid: string, values: Record<TemplateSource, string>) {
    const data = Object.fromEntries(
      Object.entries(this.config.fields).map(([name, source]) => [
        name,
        { value: clampField(name, values[source]) },
      ]),
    );
    const body = {
      touser: openid,
      template_id: this.config.templateId,
      ...(this.config.url && { url: this.config.url }),
      data,
    };
    const send = async (refresh: boolean) =>
      this.post(
        `/cgi-bin/message/template/send?access_token=${await this.getToken(refresh)}`,
        body,
      );

    let result = await send(false);
    if (TOKEN_ERRORS.has(result.errcode ?? 0)) result = await send(true);
    if (result.errcode) {
      throw new Error(`微信返回 ${result.errcode}：${result.errmsg}`);
    }
  }

  private async getToken(forceRefresh: boolean): Promise<string> {
    const now = this.clock().getTime();
    if (!forceRefresh && this.token && now < this.token.expiresAt) {
      return this.token.value;
    }
    const res = await this.post("/cgi-bin/stable_token", {
      grant_type: "client_credential",
      appid: this.config.appId,
      secret: this.config.secret,
      force_refresh: forceRefresh,
    });
    if (!res.access_token) {
      throw new Error(`获取微信 token 失败 ${res.errcode}：${res.errmsg}`);
    }
    this.token = {
      value: res.access_token,
      expiresAt: now + ((res.expires_in ?? 7200) - 300) * 1000,
    };
    return this.token.value;
  }

  private async post(path: string, body: unknown) {
    let res: Response;
    try {
      res = await fetch(new URL(path, this.config.baseUrl), {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(body),
        signal: AbortSignal.timeout(10_000),
      });
    } catch {
      throw new Error("连不上微信服务器");
    }
    if (!res.ok) throw new Error(`微信返回 HTTP ${res.status}`);
    return (await res.json()) as {
      errcode?: number;
      errmsg?: string;
      access_token?: string;
      expires_in?: number;
    };
  }
}
