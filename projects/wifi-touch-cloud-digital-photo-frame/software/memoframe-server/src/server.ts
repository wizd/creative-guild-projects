import path from "node:path";
import { createMemoFrameApp } from "./app.js";

const PORT = Number(process.env.PORT ?? 3000);
const HOST = process.env.HOST ?? "0.0.0.0";
const DATA_DIR = path.resolve(process.env.DATA_DIR ?? path.join(process.cwd(), "data"));
const PUBLIC_BASE_URL = process.env.PUBLIC_BASE_URL || undefined;
const UPLOAD_TOKEN = process.env.UPLOAD_TOKEN || undefined;
const EMAIL_WEBHOOK_SECRET = process.env.EMAIL_WEBHOOK_SECRET || undefined;

const instance = await createMemoFrameApp({
  dataDir: DATA_DIR,
  publicBaseUrl: PUBLIC_BASE_URL,
  uploadToken: UPLOAD_TOKEN,
  emailWebhookSecret: EMAIL_WEBHOOK_SECRET,
});

instance.server.listen(PORT, HOST, () => {
  console.log(`[memoframe-server] listening on http://${HOST}:${PORT}`);
  console.log(`[memoframe-server] kiosk:  http://127.0.0.1:${PORT}/kiosk`);
  console.log(`[memoframe-server] upload: http://127.0.0.1:${PORT}/upload`);
  console.log(`[memoframe-server] admin:  http://127.0.0.1:${PORT}/`);
});

async function shutdown(signal: string): Promise<void> {
  console.log(`[memoframe-server] received ${signal}, shutting down...`);
  await instance.close();
  process.exit(0);
}

process.on("SIGINT", () => void shutdown("SIGINT"));
process.on("SIGTERM", () => void shutdown("SIGTERM"));
