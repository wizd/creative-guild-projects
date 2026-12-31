import { createServer } from "node:http";
import next from "next";
import { getRuntime } from "./lib/runtime";
import { startScheduler } from "./lib/scheduler";
import { createBoardSocket } from "./lib/ws";

const dev = process.env.NODE_ENV !== "production";

async function main() {
  try {
    process.loadEnvFile(".env");
  } catch (err) {
    if ((err as NodeJS.ErrnoException).code !== "ENOENT") throw err;
  }

  const rt = getRuntime();
  const { config } = rt;
  if (!config.password && !config.allowOpen) {
    throw new Error(
      "没有设置 ACCESS_PASSWORD。请在 .env 里设一个（至少 8 位）；" +
        "确实要让同一网络里的任何人都能改看板，就设 ALLOW_INSECURE_OPEN=1。",
    );
  }
  if (!config.deviceToken) {
    console.warn("没有设置 DEVICE_TOKEN，ESP32 将无法连接");
  }

  const app = next({ dev, hostname: config.host, port: config.port });
  await app.prepare();
  const handle = app.getRequestHandler();
  const nextUpgrade = app.getUpgradeHandler();
  const socket = createBoardSocket(rt);

  const server = createServer((req, res) => {
    // 登录限速按来源 IP 计数，这个头只能由这里写
    req.headers["x-board-ip"] = req.socket.remoteAddress ?? "";
    void handle(req, res);
  });
  server.on("upgrade", (req, sock, head) => {
    const { pathname } = new URL(req.url ?? "/", "http://x");
    if (pathname === "/ws") socket.handleUpgrade(req, sock, head);
    else void nextUpgrade(req, sock, head);
  });

  const stopScheduler = startScheduler(rt);
  server.listen(config.port, config.host, () => {
    console.log(`家庭任务看板：http://${config.host}:${config.port}`);
  });

  let stopping = false;
  const stop = () => {
    if (stopping) return;
    stopping = true;
    stopScheduler();
    socket.close();
    server.close(() => {
      rt.db.close();
      process.exit(0);
    });
    server.closeIdleConnections();
    setTimeout(() => process.exit(1), 5000).unref();
  };
  process.on("SIGTERM", stop);
  process.on("SIGINT", stop);
}

main().catch((err) => {
  console.error(err instanceof Error ? err.message : err);
  process.exit(1);
});
