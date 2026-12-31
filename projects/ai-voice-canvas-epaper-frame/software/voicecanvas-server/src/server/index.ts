import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createApp } from './app.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const port = Number(process.env.PORT || 8787);
const host = process.env.HOST || '127.0.0.1';
const dataDir = path.resolve(process.env.DATA_DIR || path.resolve(process.cwd(), 'data'));
const publicDir = path.resolve(process.env.PUBLIC_DIR || path.resolve(__dirname, '../../public'));

const { app, store } = createApp({ dataDir, publicDir, seed: true });

const server = app.listen(port, host, () => {
  console.log(`VoiceCanvas Studio listening on http://${host}:${port} (data: ${dataDir})`);
});

function shutdown(signal: string): void {
  console.log(`Received ${signal}, shutting down cleanly...`);
  server.close(() => {
    store.close();
    process.exit(0);
  });
}

process.on('SIGINT', () => shutdown('SIGINT'));
process.on('SIGTERM', () => shutdown('SIGTERM'));
