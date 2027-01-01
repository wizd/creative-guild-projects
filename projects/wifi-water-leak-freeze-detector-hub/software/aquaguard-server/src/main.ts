import { loadConfig } from "./config.js";
import { createAquaGuardApp } from "./server.js";

const config = loadConfig();
const app = createAquaGuardApp(config);

const info = await app.start();
console.log(
  JSON.stringify({
    service: "aquaguard-server",
    status: "listening",
    url: info.url,
    db_path: config.dbPath,
    allow_private_webhooks: config.allowPrivateWebhooks,
  })
);

const shutdown = async (signal: string) => {
  console.log(`Received ${signal}, shutting down cleanly...`);
  await app.stop();
  process.exit(0);
};

process.on("SIGINT", () => void shutdown("SIGINT"));
process.on("SIGTERM", () => void shutdown("SIGTERM"));
