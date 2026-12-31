import path from 'node:path';
import { MailGuardStore } from './db.js';
import { createMailGuardApp } from './app.js';

const PORT = Number(process.env.PORT ?? 8787);
const HOST = process.env.HOST ?? '127.0.0.1';
const DB_PATH = process.env.MAILGUARD_DB_PATH ?? path.resolve(process.cwd(), 'data', 'mailguard.db');
const SEED_DEMO = process.env.MAILGUARD_SEED_DEMO !== '0';
const ALLOW_LOCAL_WEBHOOKS = process.env.MAILGUARD_ALLOW_LOCAL_WEBHOOKS === '1';

const store = new MailGuardStore(DB_PATH, SEED_DEMO);
const app = createMailGuardApp({ store, allowLocalWebhooks: ALLOW_LOCAL_WEBHOOKS });

app.server.listen(PORT, HOST, () => {
  console.log(
    JSON.stringify({
      event: 'mailguard_hub_started',
      url: `http://${HOST}:${PORT}`,
      db_path: DB_PATH,
      seed_demo: SEED_DEMO,
      allow_local_webhooks: ALLOW_LOCAL_WEBHOOKS,
    }),
  );
});

const shutdown = async () => {
  await app.close();
  store.close();
  process.exit(0);
};

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
