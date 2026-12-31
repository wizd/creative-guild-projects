"use client";
import { useState } from "react";
import { api, messageOf } from "./api";

export function Login() {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(form: FormData) {
    setBusy(true);
    try {
      await api("POST", "/api/session", { password: form.get("password") });
      location.reload();
    } catch (err) {
      setError(messageOf(err));
      setBusy(false);
    }
  }

  return (
    <main className="login">
      {/* 脚本加载前就提交时，post 能保证密码不进网址 */}
      <form
        method="post"
        onSubmit={(e) => {
          e.preventDefault();
          void submit(new FormData(e.currentTarget));
        }}
      >
        <h1>家庭任务看板</h1>
        <label>
          家庭密码
          <input name="password" type="password" autoComplete="current-password" autoFocus required />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary" disabled={busy}>进入</button>
      </form>
    </main>
  );
}
