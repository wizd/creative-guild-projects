import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { createHaloServer } from './app.js';
import { HaloDatabase } from './db.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const port = Number(process.env.PORT ?? 8080);
const host = process.env.HOST ?? '127.0.0.1';
const dbPath = process.env.DB_PATH ?? '/tmp/halothermostat.sqlite';
const topicPrefix = process.env.MQTT_TOPIC_PREFIX ?? 'halothermostat/living_room';
const publicDir = resolve(__dirname, '..', 'public');

const db = new HaloDatabase(dbPath);
const server = createHaloServer(db, publicDir, topicPrefix);

server.listen(port, host, () => {
  console.log(`HaloThermostat Web Hub listening on http://${host}:${port} (SQLite: ${dbPath})`);
});

const shutdown = (): void => {
  server.close(() => {
    db.close();
    process.exit(0);
  });
};

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
