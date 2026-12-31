"use client";
import { useEffect, useRef, useState } from "react";
import { applyEvent } from "@/lib/state";
import type { ServerMessage, Snapshot } from "@/lib/types";

const MAX_DELAY_MS = 15_000;

export function useBoard(initial: Snapshot) {
  const [board, setBoard] = useState(initial);
  const [online, setOnline] = useState(true);
  const latest = useRef(initial);

  useEffect(() => {
    let ws: WebSocket;
    let timer: ReturnType<typeof setTimeout>;
    let delay = 1000;
    let disposed = false;

    const commit = (s: Snapshot) => {
      latest.current = s;
      setBoard(s);
    };

    const connect = () => {
      ws = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`);
      ws.onmessage = (e) => {
        const msg = JSON.parse(e.data) as ServerMessage;
        if (msg.t === "ack") return;
        if (msg.t === "snapshot") {
          delay = 1000;
          setOnline(true);
          return commit(msg);
        }
        const next = applyEvent(latest.current, msg);
        if (next) commit(next);
        else ws.send(JSON.stringify({ t: "sync" }));
      };
      ws.onclose = () => {
        if (disposed) return;
        setOnline(false);
        timer = setTimeout(retry, delay);
        delay = Math.min(delay * 2, MAX_DELAY_MS);
      };
    };

    // 浏览器不给出 WebSocket 握手的状态码，重连前先用 REST 看看是不是登录过期
    const retry = async () => {
      const res = await fetch("/api/weather").catch(() => null);
      if (disposed) return;
      if (res?.status === 401) location.reload();
      else connect();
    };

    connect();
    return () => {
      disposed = true;
      clearTimeout(timer);
      ws.close();
    };
  }, []);

  return { board, online };
}
