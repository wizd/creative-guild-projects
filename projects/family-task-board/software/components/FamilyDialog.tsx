"use client";
import { useEffect, useState } from "react";
import type { Member } from "@/lib/types";
import { api, messageOf } from "./api";
import { ConfirmButton } from "./ConfirmButton";
import { Dialog } from "./Dialog";

const AVATARS = ["👨", "👩", "👧", "👦", "👴", "👵", "👶", "🐱", "🐶", "🐰", "🐼", "🦊"];
const COLORS = ["#2f6f9f", "#b4483a", "#2e7d5b", "#8a5a9e", "#a86a12", "#4d5b9b"];

interface Reminders {
  configured: boolean;
  fromHour: number;
  untilHour: number;
  recent: { title: string; nickname: string; status: "sent" | "failed"; error: string | null; updatedAt: string }[];
}

export function FamilyDialog({ members, onClose }: { members: Member[]; onClose: () => void }) {
  const [editing, setEditing] = useState<Member | "new" | null>(members.length ? null : "new");

  return (
    <Dialog title="家庭成员" onClose={onClose}>
      {editing ? (
        <MemberForm
          key={editing === "new" ? "new" : editing.id}
          member={editing === "new" ? null : editing}
          onDone={() => setEditing(null)}
        />
      ) : (
        <>
          <ul className="member-list">
            {members.map((m) => (
              <li key={m.id}>
                <span className="avatar" style={{ background: m.color }}>{m.avatar}</span>
                <span>{m.nickname}</span>
                {m.wechatBound && <small>已绑微信</small>}
                <button type="button" onClick={() => setEditing(m)}>编辑</button>
              </li>
            ))}
          </ul>
          <button type="button" className="primary" onClick={() => setEditing("new")}>添加成员</button>
          <ReminderPanel />
        </>
      )}
    </Dialog>
  );
}

function MemberForm({ member, onDone }: { member: Member | null; onDone: () => void }) {
  const [nickname, setNickname] = useState(member?.nickname ?? "");
  const [avatar, setAvatar] = useState(member?.avatar ?? AVATARS[0]);
  const [color, setColor] = useState(member?.color ?? COLORS[0]);
  const [openid, setOpenid] = useState("");
  const [unbind, setUnbind] = useState(false);
  const [error, setError] = useState("");

  async function run(action: () => Promise<unknown>) {
    try {
      await action();
      onDone();
    } catch (err) {
      setError(messageOf(err));
    }
  }

  const save = () => {
    const body = {
      nickname,
      avatar,
      color,
      ...(openid.trim() ? { wechatOpenid: openid.trim() } : unbind && { wechatOpenid: null }),
    };
    void run(() =>
      member ? api("PATCH", `/api/members/${member.id}`, body) : api("POST", "/api/members", body),
    );
  };

  return (
    <form
      className="stack"
      onSubmit={(e) => {
        e.preventDefault();
        save();
      }}
    >
      <label>
        昵称
        <input value={nickname} maxLength={12} required onChange={(e) => setNickname(e.target.value)} />
      </label>
      <fieldset>
        <legend>头像</legend>
        {AVATARS.map((a) => (
          <button
            key={a}
            type="button"
            className="avatar pick"
            aria-pressed={a === avatar}
            style={{ background: color }}
            onClick={() => setAvatar(a)}
          >
            {a}
          </button>
        ))}
      </fieldset>
      <fieldset>
        <legend>底色</legend>
        {COLORS.map((c) => (
          <button
            key={c}
            type="button"
            className="avatar pick"
            aria-label={`底色 ${c}`}
            aria-pressed={c === color}
            style={{ background: c }}
            onClick={() => setColor(c)}
          />
        ))}
      </fieldset>
      <label>
        微信 openid（选填，用于到期提醒）
        <input
          value={openid}
          placeholder={member?.wechatBound ? "已绑定，填新的可替换" : ""}
          onChange={(e) => setOpenid(e.target.value)}
        />
      </label>
      {member?.wechatBound && (
        <label className="check">
          <input type="checkbox" checked={unbind} onChange={(e) => setUnbind(e.target.checked)} />
          解除微信绑定
        </label>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      <footer>
        {member && (
          <ConfirmButton
            label="删除成员"
            confirm="确认删除，任务会保留"
            onConfirm={() => void run(() => api("DELETE", `/api/members/${member.id}`))}
          />
        )}
        <button type="button" onClick={onDone}>返回</button>
        <button className="primary">保存</button>
      </footer>
    </form>
  );
}

function ReminderPanel() {
  const [info, setInfo] = useState<Reminders | null>(null);
  const [note, setNote] = useState("");
  const load = () => api<Reminders>("GET", "/api/reminders").then(setInfo, (e) => setNote(messageOf(e)));
  useEffect(() => void load(), []);

  async function check() {
    try {
      const r = await api<{ sent: number; failed: number }>("POST", "/api/reminders");
      setNote(`发出 ${r.sent} 条，失败 ${r.failed} 条`);
      await load();
    } catch (err) {
      setNote(messageOf(err));
    }
  }

  return (
    <section className="reminders">
      <h3>微信到期提醒</h3>
      {info && !info.configured && <p>没有配置服务号。填好 .env 里的 WECHAT_ 开头各项后重启即可启用。</p>}
      {info?.configured && (
        <>
          <p>每天 {info.fromHour}:00 到 {info.untilHour}:00 之间，提醒明天、今天到期和昨天逾期的任务。</p>
          <button type="button" onClick={() => void check()}>现在检查一次</button>
          <ul>
            {info.recent.slice(0, 5).map((r, i) => (
              <li key={i}>
                {r.status === "sent" ? "已发给" : "没能发给"}{r.nickname}：{r.title}
                {r.error && <small className="error">{r.error}</small>}
              </li>
            ))}
          </ul>
        </>
      )}
      {note && <p role="status">{note}</p>}
    </section>
  );
}
