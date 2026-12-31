import { createMorseDotServer } from "./app.js";

const HOST = process.env.HOST ?? "127.0.0.1";
const PORT = Number(process.env.PORT ?? 3757);

const { server, close } = createMorseDotServer();

server.listen(PORT, HOST, () => {
  console.log(`MorseDot Control & Simulator running at http://${HOST}:${PORT}`);
});

for (const sig of ["SIGINT", "SIGTERM"] as const) {
  process.on(sig, () => {
    close().then(() => process.exit(0));
  });
}
