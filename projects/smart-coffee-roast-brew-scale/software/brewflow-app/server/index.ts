import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { createBrewFlowServer } from './app.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const port = Number(process.env.PORT || 3000);
const host = process.env.HOST || '0.0.0.0';
const dbPath = process.env.BREWFLOW_DB_PATH || resolve(process.cwd(), 'data/brewflow.sqlite');
// When running compiled from dist/server/index.js, client bundle is at ../client
const staticDir = resolve(__dirname, '../client');

const handle = createBrewFlowServer({ dbPath, staticDir });

handle.server.listen(port, host, () => {
  console.log(`BrewFlow server listening on http://${host}:${port} (db=${dbPath})`);
});

const shutdown = async () => {
  await handle.close();
  process.exit(0);
};
process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
