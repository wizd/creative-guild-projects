import { startConsoleServer } from './server.js';

const port = Number(process.env.PORT || 3480);
const host = process.env.HOST || '127.0.0.1';

startConsoleServer(port, host)
  .then((running) => {
    console.log(`AirTally OBS Director Console listening on ${running.url}`);
    const shutdown = () => {
      running.close().then(() => process.exit(0));
    };
    process.on('SIGINT', shutdown);
    process.on('SIGTERM', shutdown);
  })
  .catch((err) => {
    console.error('Failed to start AirTally Console:', err);
    process.exit(1);
  });
