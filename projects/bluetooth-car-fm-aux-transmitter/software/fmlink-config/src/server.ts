import http, { ServerResponse } from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const APP_ROOT = path.resolve(__dirname, "..");
const PUBLIC_DIR = path.join(APP_ROOT, "public");
const DIST_DIR = path.join(APP_ROOT, "dist");

const MIME: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
};

function sendFile(res: ServerResponse, filePath: string): void {
  if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
    res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
    res.end("Not Found");
    return;
  }
  const ext = path.extname(filePath);
  res.writeHead(200, { "Content-Type": MIME[ext] ?? "application/octet-stream" });
  fs.createReadStream(filePath).pipe(res);
}

const server = http.createServer((req, res) => {
  const urlPath = (req.url ?? "/").split("?")[0];
  if (urlPath === "/favicon.ico") {
    res.writeHead(204);
    res.end();
    return;
  }
  if (urlPath === "/health") {
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ ok: true, service: "fmlink-config", version: "1.0.0" }));
    return;
  }

  if (urlPath.startsWith("/dist/")) {
    const rel = path.normalize(urlPath.slice("/dist/".length));
    if (rel.startsWith("..")) {
      res.writeHead(403);
      res.end("Forbidden");
      return;
    }
    sendFile(res, path.join(DIST_DIR, rel));
    return;
  }

  const target = urlPath === "/" ? "index.html" : path.normalize(urlPath.replace(/^\/+/, ""));
  if (target.startsWith("..")) {
    res.writeHead(403);
    res.end("Forbidden");
    return;
  }
  sendFile(res, path.join(PUBLIC_DIR, target));
});

const PORT = Number(process.env.PORT ?? 4176);
const HOST = process.env.HOST ?? "127.0.0.1";

server.listen(PORT, HOST, () => {
  console.log(`FM-Link Car Configurator listening on http://${HOST}:${PORT}`);
});

for (const sig of ["SIGINT", "SIGTERM"] as const) {
  process.on(sig, () => {
    server.close(() => process.exit(0));
  });
}
