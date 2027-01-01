import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { dirname, extname, join, normalize, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)));
const distDir = resolve(root, "dist");
const port = Number(process.env.PORT || 4173);
const host = process.env.HOST || "127.0.0.1";

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon",
};

const server = createServer(async (req, res) => {
  const rawUrl = (req.url || "/").split("?")[0];
  if (rawUrl === "/health") {
    res.writeHead(200, { "content-type": "application/json" });
    res.end(JSON.stringify({ ok: true, app: "airgauge-app", version: "2.0.0" }));
    return;
  }

  const relPath = rawUrl === "/" ? "index.html" : rawUrl.replace(/^\/+/, "");
  const safePath = resolve(distDir, normalize(relPath));
  if (!safePath.startsWith(distDir)) {
    res.writeHead(403, { "content-type": "text/plain" });
    res.end("Forbidden");
    return;
  }

  try {
    const body = await readFile(safePath);
    const mime = MIME[extname(safePath)] || "application/octet-stream";
    res.writeHead(200, { "content-type": mime, "cache-control": "no-store" });
    res.end(body);
  } catch {
    res.writeHead(404, { "content-type": "text/plain" });
    res.end("Not Found");
  }
});

server.listen(port, host, () => {
  console.log(`AirGauge App serving ${join(distDir)} at http://${host}:${port}`);
});
